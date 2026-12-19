#!/usr/bin/env python3
r"""Create pending question → note-section links (NOTES-2, decision N4-c). Dry run by default.

An authored MCQ names the note section that teaches it in
``mock_question_bank.metadata.source_note = {"card_code": ..., "section_key": ...}``.
This script turns each one into a ``content_card_links`` row with
``relevance='primary'``, ``reviewer_status='pending'`` and that ``section_key``.

PHASES
------
1. Read (reads only): every bank question with ``metadata->source_note``; the
   ``content_cards`` rows their card codes name; their existing links.
2. Plan one row per question:
     insert     no link yet for (question, card)
     update     an existing PENDING link with a different section_key
     unchanged  the link already carries this section_key
     blocked    card not found / card is not a topic_note / section key not in
                the card body / malformed source_note / an existing VERIFIED or
                REJECTED link with a different section_key (a reviewed link is
                never silently changed) / an existing card-level link
                (section_key null), which this script never touches
3. ``--live`` only, and only when no row is blocked: insert new links, update
   pending ones. The (question_id, card_id) uniqueness is a PARTIAL unique index
   (migration 292), which PostgREST's on_conflict cannot target, so the upsert
   is an explicit insert-or-guarded-update keyed on (question_id, card_id).

WHAT IT NEVER DOES
------------------
Verify or reject a link (that is ``POST /admin/content-studio/content-card-links
/{id}/review``), touch a link whose section_key is null, or write content_cards.
The database guard trigger (migration 341) independently refuses a section_key
that is not a section of a topic_note card.

    export NEXT_PUBLIC_SUPABASE_URL=... SUPABASE_SERVICE_ROLE_KEY=...
    python scripts/link_topic_note_questions.py            # dry run (reads only)
    python scripts/link_topic_note_questions.py --json     # + plan report
    python scripts/link_topic_note_questions.py --live     # write

Exit code 0 = plan clean (and written with --live), 1 = a blocked row or a
write error, 2 = environment error.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app" / "backend"))

QUESTIONS = "mock_question_bank"
CARDS = "content_cards"
LINKS = "content_card_links"
CONTENT_TYPE = "topic_note"
KEY_RE = re.compile(r"^[a-z][a-z0-9-]{1,63}$")
PAGE = 1000   # PostgREST default max rows per response
CHUNK = 200   # ids per IN (...) filter, to keep request URLs short
REPORT_DIR = ROOT / "workbench" / "reports"


class LinkError(Exception):
    """Operator-facing failure: missing credentials."""


@dataclass
class PlanRow:
    question_id: str
    card_code: str | None = None
    section_key: str | None = None
    action: str = "blocked"  # insert | update | unchanged | blocked
    reasons: list[str] = field(default_factory=list)
    card_id: str | None = None
    link_id: str | None = None

    def block(self, reason: str) -> None:
        self.action = "blocked"
        self.reasons.append(reason)


def _rows(res: Any) -> list[dict]:
    return [r for r in (getattr(res, "data", None) or []) if isinstance(r, dict)]


def _chunks(values: list[str], n: int = CHUNK):
    for i in range(0, len(values), n):
        yield values[i : i + n]


# ── phase 1: read ───────────────────────────────────────────────────────────
def read_source_questions(sb: Any) -> list[dict]:
    """Every bank question whose metadata carries a source_note (paged)."""
    out: list[dict] = []
    start = 0
    while True:
        res = (
            sb.table(QUESTIONS)
            .select("id,metadata", count="exact")
            .not_.is_("metadata->source_note", None)
            .order("id")
            .range(start, start + PAGE - 1)
            .execute()
        )
        page = _rows(res)
        out.extend(
            r for r in page
            if isinstance(r.get("metadata"), dict) and r["metadata"].get("source_note") is not None
        )
        if len(page) < PAGE:
            return out
        start += PAGE


def _section_keys(card: dict) -> set[str]:
    body = card.get("body")
    secs = body.get("sections") if isinstance(body, dict) else None
    return {s.get("key") for s in (secs or []) if isinstance(s, dict) and s.get("key")}


# ── phase 2: plan ───────────────────────────────────────────────────────────
def build_plan(sb: Any, questions: list[dict]) -> list[PlanRow]:
    plan: list[PlanRow] = []
    wanted: list[PlanRow] = []
    for q in questions:
        row = PlanRow(question_id=str(q["id"]))
        plan.append(row)
        note = q["metadata"].get("source_note")
        code = note.get("card_code") if isinstance(note, dict) else None
        key = note.get("section_key") if isinstance(note, dict) else None
        row.card_code = code if isinstance(code, str) else None
        row.section_key = key if isinstance(key, str) else None
        if not row.card_code or not row.section_key or not KEY_RE.match(row.section_key):
            row.block("malformed source_note: needs {card_code, section_key} with a valid section key")
            continue
        wanted.append(row)

    codes = sorted({r.card_code for r in wanted})
    cards: dict[str, dict] = {}
    for chunk in _chunks(codes):
        for c in _rows(
            sb.table(CARDS).select("id,card_code,content_type,body").in_("card_code", chunk).execute()
        ):
            cards[c["card_code"]] = c

    qids = sorted({r.question_id for r in wanted})
    links: dict[tuple[str, str], dict] = {}
    for chunk in _chunks(qids):
        for l in _rows(
            sb.table(LINKS)
            .select("id,question_id,card_id,section_key,reviewer_status")
            .in_("question_id", chunk)
            .execute()
        ):
            links[(str(l.get("question_id")), str(l.get("card_id")))] = l

    for row in wanted:
        card = cards.get(row.card_code)
        if card is None:
            row.block(f"card {row.card_code!r} not found")
            continue
        row.card_id = str(card["id"])
        if card.get("content_type") != CONTENT_TYPE:
            row.block(f"card {row.card_code!r} is a {card.get('content_type')!r}, not a topic_note")
            continue
        if row.section_key not in _section_keys(card):
            row.block(f"section key {row.section_key!r} is not a section of {row.card_code!r}")
            continue
        existing = links.get((row.question_id, row.card_id))
        if existing is None:
            row.action = "insert"
            continue
        row.link_id = existing.get("id")
        current = existing.get("section_key")
        if current is None:
            row.block("an existing card-level link (section_key null) is never changed by this script")
        elif current == row.section_key:
            row.action = "unchanged"
        elif existing.get("reviewer_status") == "pending":
            row.action = "update"
        else:
            row.block(
                f"existing {existing.get('reviewer_status')} link has section_key {current!r}; "
                "a reviewed link is never changed"
            )
    return plan


# ── phase 3: write ──────────────────────────────────────────────────────────
def write_plan(sb: Any, plan: list[PlanRow]) -> list[str]:
    if any(r.action == "blocked" for r in plan):
        raise LinkError("refusing to write: the plan has blocked rows")
    errors: list[str] = []
    for r in plan:
        if r.action == "insert":
            got = _rows(sb.table(LINKS).insert({
                "card_id": r.card_id,
                "question_id": r.question_id,
                "section_key": r.section_key,
                "relevance": "primary",
                "reviewer_status": "pending",
            }).execute())
            if not got:
                errors.append(f"{r.question_id}: insert returned no row")
            else:
                r.link_id = got[0].get("id")
        elif r.action == "update":
            # Guarded: only a still-pending link that still has a section_key.
            got = _rows(
                sb.table(LINKS)
                .update({"section_key": r.section_key})
                .eq("id", r.link_id)
                .eq("reviewer_status", "pending")
                .not_.is_("section_key", None)
                .execute()
            )
            if not got:
                errors.append(f"{r.question_id}: update matched no row (link changed since plan)")
    return errors


# ── reporting ───────────────────────────────────────────────────────────────
def format_plan(plan: list[PlanRow]) -> str:
    cols = ("question_id", "card_code", "section_key", "action")
    rows = [[str(getattr(r, c) if getattr(r, c) is not None else "-") for c in cols] for r in plan]
    widths = [max([len(c)] + [len(x[i]) for x in rows]) for i, c in enumerate(cols)]
    line = lambda vals: "  ".join(v.ljust(w) for v, w in zip(vals, widths))  # noqa: E731
    out = [line(cols), line(["-" * w for w in widths])]
    for r, vals in zip(plan, rows):
        out.append(line(vals))
        for reason in r.reasons:
            out.append(f"    blocked: {reason}")
    return "\n".join(out)


def write_report(plan: list[PlanRow], live: bool, now: dt.datetime | None = None) -> Path:
    now = now or dt.datetime.now(dt.timezone.utc)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    path = REPORT_DIR / f"link_topic_note_questions_{now.strftime('%Y%m%dT%H%M%SZ')}.json"
    path.write_text(
        json.dumps({"generated_at": now.isoformat(), "live": live, "plan": [asdict(r) for r in plan]},
                   indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return path


# ── entry point ─────────────────────────────────────────────────────────────
def _admin_client() -> Any:
    try:
        from app.db.supabase_client import get_supabase_admin

        return get_supabase_admin()
    except Exception as exc:  # noqa: BLE001
        raise LinkError(
            f"no Supabase admin client: {exc}\n"
            "set NEXT_PUBLIC_SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY"
        ) from exc


def run(args: argparse.Namespace, supabase: Any = None) -> int:
    live = bool(args.live)
    print(f"=== link_topic_note_questions — {'LIVE' if live else 'DRY RUN'} ===")
    sb = supabase if supabase is not None else _admin_client()
    plan = build_plan(sb, read_source_questions(sb))
    print(format_plan(plan) if plan else "no questions carry metadata.source_note — 0 rows planned")
    if args.json:
        print(f"\nplan report: {write_report(plan, live)}")

    blocked = [r for r in plan if r.action == "blocked"]
    if blocked:
        print(f"\n{len(blocked)} blocked row(s). Nothing was written.")
        return 1
    if not live:
        print("\nDRY RUN — nothing was written. Re-run with --live to write.")
        return 0
    errors = write_plan(sb, plan)
    for e in errors:
        print(f"  ERROR   {e}")
    counts = {a: sum(1 for r in plan if r.action == a) for a in ("insert", "update", "unchanged")}
    print(f"\nLIVE — inserted {counts['insert']}, updated {counts['update']}, unchanged {counts['unchanged']}."
          " Links are pending; review them in Content Studio.")
    return 1 if errors else 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Create pending question → note-section links from metadata.source_note. Dry run by default.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("--live", action="store_true", help="write (default: dry run, reads only)")
    p.add_argument("--json", action="store_true",
                   help="also write the plan to workbench/reports/link_topic_note_questions_<UTC>.json")
    return p


def main(argv: list[str] | None = None, supabase: Any = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return run(args, supabase=supabase)
    except LinkError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
