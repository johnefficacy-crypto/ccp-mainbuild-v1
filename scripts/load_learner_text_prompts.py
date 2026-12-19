#!/usr/bin/env python3
r"""Load the EWP learner-text system prompts (EWP-SW-3, decision IPL-k). Dry run by default.

Learner-authored text (an Essay Builder block) enters English Writing Practice
through one governed system prompt per exercise type. This loader writes those
prompt rows; it never verifies or activates anything.

WHAT IT WRITES (insert-only, idempotent on metadata.external_key)
-----------------------------------------------------------------
* ``sentence_construction`` learner-text prompt (SW3-a): 15–80 words, one to
  three sentences, one unit; plus ONE active GLOBAL ``writing_prompt_targets``
  row (activation needs an active target, migration 226:159-165).
* ``paragraph_writing``, ``precis_practice``, ``summary_writing`` learner-text
  prompts, inactive, each noted "awaiting paragraph_release". No target row:
  they cannot activate while the paragraph gate is closed (226:188-194), and
  opening it is a separate owner-gated migration.
* One précis rubric row in ``writing_rubrics`` (P3: the table has no create
  endpoint, so the loader seeds it instead of a migration). The precis and
  summary prompts reference it.

Every prompt is inserted ``reviewer_status='pending'``, ``is_active=false``.
Publishing = verify + activate the sentence_construction prompt in Content
Studio (``cms_activate_writing_prompt``). A row that already exists (same
``metadata.external_key`` under the English subject) is reported and left as it
is — the loader never updates or deletes, so an operator's review is never
overwritten.

PHASES
------
1. Resolve (reads only): the ``english-language`` subject, each prompt's topic
   by slug (active, level='topic', same subject), existing prompts by
   external_key, their targets, and the rubric by (name, version).
2. Plan: one row per prompt / target / rubric — insert | exists | blocked.
   The plan has a sha (sha256 of its canonical JSON).
3. ``--live --plan-sha <sha>`` only, only when no row is blocked and the sha
   still matches the reviewed dry run.

    export NEXT_PUBLIC_SUPABASE_URL=... SUPABASE_SERVICE_ROLE_KEY=...
    python scripts/load_learner_text_prompts.py                       # dry run
    python scripts/load_learner_text_prompts.py --live --plan-sha <sha>

Exit code 0 = plan clean (and written with --live), 1 = blocked row / write
error / sha mismatch, 2 = usage or environment error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app" / "backend"))

SUBJECT_SLUG = "english-language"
SOURCE = "learner_text"
KEY_PREFIX = "ewp-sw-3:learner-text:"
PARAGRAPH_NOTE = (
    "awaiting paragraph_release: paragraph-length learner text needs the "
    "paragraph gate (separate owner-gated migration). Leave inactive."
)

RUBRIC = {
    "name": "Précis — learner text (EWP-SW-3)",
    "version": 1,
    # Deterministic mock dimensions only (rubric_evaluator.py). No key-point
    # coverage dimension: that needs semantic evaluation (Track B).
    "dimensions": [
        {"key": "concision", "label": "Concision", "weight": 0.4, "max_score": 5},
        {"key": "clarity", "label": "Clarity", "weight": 0.3, "max_score": 5},
        {"key": "coherence", "label": "Coherence", "weight": 0.3, "max_score": 5},
    ],
}

# One spec per exercise type. ``target`` = insert the active global target.
PROMPTS: tuple[dict[str, Any], ...] = (
    {
        "exercise_type": "sentence_construction",
        "topic_slug": "sentence-construction",
        "prompt_text": (
            "Polish your own sentences: one to three sentences, 15–80 words. "
            "Revise them using the feedback."
        ),
        "min_words": 15,
        "max_words": 80,
        "difficulty_level": 3,
        "target": True,
        "rubric": False,
        "metadata": {"max_sentences": 3, "entry": "essay_builder_block"},
    },
    {
        "exercise_type": "paragraph_writing",
        "topic_slug": "paragraph-writing",
        "prompt_text": "Polish your own paragraph using the feedback.",
        "min_words": 60,
        "max_words": 250,
        "difficulty_level": 5,
        "target": False,
        "rubric": False,
        "metadata": {"note": PARAGRAPH_NOTE},
    },
    {
        "exercise_type": "precis_practice",
        "topic_slug": "precis-writing",
        "prompt_text": "Compress your own passage into a précis.",
        "min_words": None,
        "max_words": None,
        "difficulty_level": 6,
        "target": False,
        "rubric": True,
        "metadata": {"note": PARAGRAPH_NOTE, "compression_band": [0.30, 0.40]},
    },
    {
        "exercise_type": "summary_writing",
        "topic_slug": "comprehension-summary",
        "prompt_text": "Summarise your own passage.",
        "min_words": None,
        "max_words": None,
        "difficulty_level": 5,
        "target": False,
        "rubric": True,
        "metadata": {"note": PARAGRAPH_NOTE, "compression_band": [0.30, 0.40]},
    },
)


class LoadError(Exception):
    """Operator-facing failure: bad arguments, missing credentials."""


@dataclass
class PlanRow:
    kind: str  # rubric | prompt | target
    key: str
    action: str = "blocked"  # insert | exists | blocked
    reasons: list[str] = field(default_factory=list)
    existing_id: str | None = None
    _write: dict[str, Any] | None = field(default=None, repr=False)

    def block(self, reason: str) -> None:
        self.action = "blocked"
        self.reasons.append(reason)

    def public(self) -> dict[str, Any]:
        return {
            "kind": self.kind, "key": self.key, "action": self.action,
            "reasons": list(self.reasons), "existing_id": self.existing_id,
            "write": self._write,
        }


@dataclass
class Plan:
    rows: list[PlanRow]

    @property
    def sha(self) -> str:
        payload = json.dumps([r.public() for r in self.rows], sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]

    @property
    def blocked(self) -> list[PlanRow]:
        return [r for r in self.rows if r.action == "blocked"]


def _rows(res: Any) -> list[dict]:
    return [r for r in (getattr(res, "data", None) or []) if isinstance(r, dict)]


def external_key(exercise_type: str) -> str:
    return f"{KEY_PREFIX}{exercise_type}"


# ── phases 1–2: resolve + plan (reads only) ─────────────────────────────────
def build_plan(sb: Any) -> Plan:
    rows: list[PlanRow] = []

    subjects = [r for r in _rows(sb.table("subjects").select("id,slug,is_active").execute())
                if r.get("slug") == SUBJECT_SLUG]
    rubric_row = PlanRow("rubric", f"{RUBRIC['name']} v{RUBRIC['version']}")
    rows.append(rubric_row)
    if len(subjects) != 1 or subjects[0].get("is_active") is False:
        rubric_row.block(f"subject {SUBJECT_SLUG!r} not found exactly once / inactive")
        for spec in PROMPTS:
            r = PlanRow("prompt", external_key(spec["exercise_type"]))
            r.block("no English subject")
            rows.append(r)
        return Plan(rows)
    subject_id = str(subjects[0]["id"])

    existing_rubric = [
        r for r in _rows(sb.table("writing_rubrics").select("id,name,version")
                         .eq("name", RUBRIC["name"]).execute())
        if r.get("version") == RUBRIC["version"]
    ]
    if existing_rubric:
        rubric_row.action = "exists"
        rubric_row.existing_id = str(existing_rubric[0]["id"])
    else:
        rubric_row.action = "insert"
        rubric_row._write = dict(RUBRIC)

    topics = _rows(sb.table("topics").select("id,slug,subject_id,level,is_active")
                   .eq("subject_id", subject_id).execute())
    existing_prompts = _rows(
        sb.table("writing_prompts").select("id,exercise_type,metadata,reviewer_status,is_active")
        .eq("subject_id", subject_id).execute()
    )
    by_key: dict[str, dict] = {}
    for p in existing_prompts:
        meta = p.get("metadata") if isinstance(p.get("metadata"), dict) else {}
        k = meta.get("external_key")
        if isinstance(k, str) and k.startswith(KEY_PREFIX):
            by_key[k] = p

    for spec in PROMPTS:
        key = external_key(spec["exercise_type"])
        row = PlanRow("prompt", key)
        rows.append(row)
        existing = by_key.get(key)
        if existing is not None:
            row.action = "exists"
            row.existing_id = str(existing["id"])
            meta = existing.get("metadata") if isinstance(existing.get("metadata"), dict) else {}
            if meta.get("source") != SOURCE or existing.get("exercise_type") != spec["exercise_type"]:
                row.block("existing row under this external_key is not the expected learner-text prompt")
        else:
            matches = [t for t in topics if t.get("slug") == spec["topic_slug"]]
            if len(matches) != 1:
                row.block(f"topic {spec['topic_slug']!r} not found exactly once under {SUBJECT_SLUG}")
            elif matches[0].get("level") != "topic" or matches[0].get("is_active") is False:
                row.block(f"topic {spec['topic_slug']!r} must be an active level=topic topic")
            else:
                metadata = {"source": SOURCE, "external_key": key, "loader": "load_learner_text_prompts"}
                metadata.update(spec["metadata"])
                row.action = "insert"
                row._write = {
                    "subject_id": subject_id,
                    "topic_id": str(matches[0]["id"]),
                    "microtopic_id": None,
                    "exercise_type": spec["exercise_type"],
                    "prompt_text": spec["prompt_text"],
                    "source_text": None,
                    "required_words": None,
                    "required_sentence_count": 1,
                    "difficulty_level": spec["difficulty_level"],
                    "min_words": spec["min_words"],
                    "max_words": spec["max_words"],
                    "metadata": metadata,
                    # D7-style: never rely on DB defaults for review state.
                    "reviewer_status": "pending",
                    "is_active": False,
                    "rubric_id": None,  # filled at write time for rubric prompts
                    "_rubric": bool(spec["rubric"]),
                }

        if spec["target"]:
            trow = PlanRow("target", f"{key}#global")
            rows.append(trow)
            if row.action == "blocked":
                trow.block("prompt row is blocked")
            elif row.action == "exists":
                targets = _rows(sb.table("writing_prompt_targets")
                                .select("id,is_global,applicability_status")
                                .eq("prompt_id", row.existing_id).execute())
                globals_ = [t for t in targets if t.get("is_global")]
                if globals_:
                    trow.action = "exists"
                    trow.existing_id = str(globals_[0]["id"])
                else:
                    trow.action = "insert"
                    trow._write = {"prompt_id": row.existing_id}
            else:
                trow.action = "insert"
                trow._write = {"prompt_id": None}  # the prompt inserted above
    return Plan(rows)


# ── phase 3: write ──────────────────────────────────────────────────────────
def _target_payload(prompt_id: str) -> dict[str, Any]:
    return {
        "prompt_id": prompt_id,
        "is_global": True,
        "exam_family_id": None,
        "exam_id": None,
        "exam_phase_id": None,
        "applicability_status": "active",
        "source_basis": "operator",
        "metadata": {"loader": "load_learner_text_prompts", "source": SOURCE},
    }


def write_plan(sb: Any, plan: Plan) -> list[str]:
    if plan.blocked:
        raise LoadError("refusing to write: the plan has blocked rows")
    errors: list[str] = []
    rubric_id: str | None = None
    last_prompt_id: str | None = None
    for r in plan.rows:
        if r.kind == "rubric":
            if r.action == "exists":
                rubric_id = r.existing_id
            elif r.action == "insert":
                got = _rows(sb.table("writing_rubrics").insert(r._write).execute())
                if not got:
                    errors.append(f"{r.key}: rubric insert returned no row")
                    return errors
                rubric_id = str(got[0]["id"])
        elif r.kind == "prompt":
            if r.action == "exists":
                last_prompt_id = r.existing_id
                continue
            payload = {k: v for k, v in (r._write or {}).items() if not k.startswith("_")}
            if (r._write or {}).get("_rubric"):
                payload["rubric_id"] = rubric_id
            got = _rows(sb.table("writing_prompts").insert(payload).execute())
            if not got:
                errors.append(f"{r.key}: prompt insert returned no row")
                last_prompt_id = None
                continue
            last_prompt_id = str(got[0]["id"])
            r.existing_id = last_prompt_id
        elif r.kind == "target" and r.action == "insert":
            pid = (r._write or {}).get("prompt_id") or last_prompt_id
            if not pid:
                errors.append(f"{r.key}: no prompt id for the target")
                continue
            if not _rows(sb.table("writing_prompt_targets").insert(_target_payload(pid)).execute()):
                errors.append(f"{r.key}: target insert returned no row")
    return errors


# ── reporting / entry point ─────────────────────────────────────────────────
def format_plan(plan: Plan) -> str:
    out = []
    for r in plan.rows:
        out.append(f"{r.kind:<7} {r.action:<8} {r.key}" + (f"  ({r.existing_id})" if r.existing_id else ""))
        for reason in r.reasons:
            out.append(f"    blocked: {reason}")
    return "\n".join(out)


def _admin_client() -> Any:
    try:
        from app.db.supabase_client import get_supabase_admin

        return get_supabase_admin()
    except Exception as exc:  # noqa: BLE001
        raise LoadError(
            f"no Supabase admin client: {exc}\n"
            "set NEXT_PUBLIC_SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY"
        ) from exc


def run(args: argparse.Namespace, supabase: Any = None) -> int:
    live = bool(args.live)
    if live and not args.plan_sha:
        print("--live needs --plan-sha <sha> from a reviewed dry run.", file=sys.stderr)
        return 2
    print(f"=== load_learner_text_prompts — {'LIVE' if live else 'DRY RUN'} ===")
    sb = supabase if supabase is not None else _admin_client()
    plan = build_plan(sb)
    print(format_plan(plan))
    print(f"\nplan sha: {plan.sha}")
    if plan.blocked:
        print(f"\n{len(plan.blocked)} blocked row(s). Nothing was written.")
        return 1
    if not live:
        print("\nDRY RUN — nothing was written. To apply:\n"
              f"  python scripts/load_learner_text_prompts.py --live --plan-sha {plan.sha}")
        return 0
    if plan.sha != args.plan_sha:
        print(f"\nplan sha {plan.sha} differs from the reviewed {args.plan_sha}. Nothing was written.")
        return 1
    errors = write_plan(sb, plan)
    for e in errors:
        print(f"  ERROR   {e}")
    n = sum(1 for r in plan.rows if r.action == "insert")
    print(f"\nLIVE — inserted {n} row(s). Prompts are pending and inactive; verify and activate the "
          "sentence_construction prompt in Content Studio. Leave the paragraph prompts inactive.")
    return 1 if errors else 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Load the EWP learner-text system prompts. Dry run by default.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("--live", action="store_true", help="write (needs --plan-sha)")
    p.add_argument("--plan-sha", default=None, help="the sha the reviewed dry run printed")
    return p


def main(argv: list[str] | None = None, supabase: Any = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return run(args, supabase=supabase)
    except LoadError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
