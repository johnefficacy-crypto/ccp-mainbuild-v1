#!/usr/bin/env python3
r"""Apply corpus ``metadata.interaction`` records to imported bank rows (CNT-IPL-2, CI2-e). Dry run by default.

The QR-REF builders now write a board record (``board_seating``, ``board_grid``,
``syllogism``, ``inequality_chain``, ``family_tree``, ``direction_plot``,
``code_map``) into ``metadata.interaction`` of the items it fits. Rows imported
before that carry no record; this script copies each record onto its live row.

MATCHING. A live ``mock_question_bank`` row is the corpus item whose
``metadata.batch`` and ``metadata.corpus_id`` it carries (both written by
``scripts/reg_corpus_to_import.py``). More than one live row for one key blocks
that key.

GUARD. Each row is fingerprinted as the importer stored it: the question text,
the sorted option texts and the keyed option's text (a type-in row: its
``numeric_answer``). The corpus side is computed with the converter's own
``to_import_row`` and the importer's own ``_parse_row``, so set items compare
on the split stem exactly as imported. A live row whose fingerprint differs
from the corpus is BLOCKED: its content changed after import, and a record built
for the corpus item may not fit it. The record must also pass
``authored_content.check_interaction`` against the live row's own options and
key (the importer's IPL-4 cross-check).

PLAN. One line per corpus item that carries a record:
    update     live row found, guard passes, its metadata.interaction differs
    unchanged  live row already carries exactly this record
    blocked    guard failed / several live rows / record fails the live cross-check
    missing    no live row (the batch is not imported, or the item was held)
The plan sha (sha256 over the sorted plan lines, each row's live state as read
— ``updated_at`` and its current record — and each update's record) is printed. ``--live --plan-sha <sha>`` re-reads, re-plans, refuses unless the
sha matches, and then writes only the update rows.

WRITE. ``metadata`` is merged (every other key kept) with only
``metadata.interaction`` set, and the update is guarded on the row's
``updated_at`` from the plan read, so a row edited in between is not
overwritten. Nothing else is written: not reviewer_status, not explanations,
not options, not the key. No row is created or deleted, and no record is
removed from a row.

    export NEXT_PUBLIC_SUPABASE_URL=... SUPABASE_SERVICE_ROLE_KEY=...
    python scripts/apply_interaction_records.py                      # dry run, all QR-REF batches
    python scripts/apply_interaction_records.py --batch QRE-GIR-REF-ARR
    python scripts/apply_interaction_records.py --live --plan-sha <sha from the dry run>

Exit code 0 = clean plan (written with --live), 1 = blocked rows, plan-sha
mismatch or write errors, 2 = usage / environment error.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "app" / "backend"))

import reg_corpus_to_import as conv  # noqa: E402  (the converter: corpus row -> import row)
from app.admin import authored_content  # noqa: E402  (the importer's IPL-4 cross-check)
from app.admin.mock_import import _parse_row  # noqa: E402  (the importer's own parser)

BANK = "mock_question_bank"
OPTIONS = "mock_question_options"
KEY = "interaction"
DEFAULT_BATCHES = tuple(f"QRE-GIR-REF-{g}" for g in ("ARR", "PUZ", "SYL", "INQ", "BLD", "DIR", "COD"))
PAGE = 500
CHUNK = 100
_DUMMY_SUBJECT = "00000000-0000-4000-8000-000000000001"
_DUMMY_TOPIC = "00000000-0000-4000-8000-000000000002"


class ApplyError(Exception):
    """Operator-facing failure: bad arguments, missing credentials."""


@dataclass
class PlanRow:
    batch: str
    corpus_id: str
    kind: str
    action: str = "missing"  # update | unchanged | blocked | missing
    row_id: str | None = None
    reasons: list[str] = field(default_factory=list)
    _record: dict | None = field(default=None, repr=False)
    _metadata: dict | None = field(default=None, repr=False)
    _updated_at: Any = field(default=None, repr=False)
    _live: str = field(default="", repr=False)  # the live state the plan was read from

    def block(self, reason: str) -> None:
        self.action = "blocked"
        self.reasons.append(reason)

    def line(self) -> str:
        return "\t".join([self.batch, self.corpus_id, self.kind, self.action, self.row_id or "-", "; ".join(self.reasons)])


# ── fingerprints ───────────────────────────────────────────────────────────
def fingerprint(question_text: str, option_texts: list[str], keyed: str | None, numeric: Any = None) -> str:
    body = {"stem": (question_text or "").strip(), "options": sorted((t or "").strip() for t in option_texts),
            "key": (keyed or "").strip() if keyed is not None else None, "numeric": numeric}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def corpus_items(batches: list[str], corpus_dirs=None) -> list[dict]:
    """Every corpus item carrying a record: batch, id, kind, record, and the fingerprint of the row
    the importer would store for it."""
    corpus = conv.load_corpus(corpus_dirs or conv.CORPUS_DIRS, batches)
    out = []
    for batch, questions in corpus.items():
        splits, _ = conv.case_splits(questions)
        for q in questions:
            record = (q.get("metadata") or {}).get(KEY)
            if not record:
                continue
            row = conv.to_import_row(q, subject_id=_DUMMY_SUBJECT, topic_id=_DUMMY_TOPIC,
                                     split=splits.get(q["id"]), batch=batch)
            parsed, errors = _parse_row(row, 2)
            if errors:
                raise ApplyError(f"{q['id']}: the importer rejects the corpus row: {'; '.join(errors)}")
            opts = parsed["options"]
            keyed = next((o["option_text"] for o in opts if o["is_correct"]), None) if opts else None
            out.append({
                "batch": batch, "corpus_id": q["id"], "kind": record.get("kind", "?"), "record": record,
                "fingerprint": fingerprint(parsed["question_text"], [o["option_text"] for o in opts], keyed,
                                           parsed.get("numeric_answer")),
            })
    return out


# ── live reads ─────────────────────────────────────────────────────────────
def _rows(res: Any) -> list[dict]:
    return [r for r in (getattr(res, "data", None) or []) if isinstance(r, dict)]


def live_rows(sb: Any, batch: str) -> list[dict]:
    out: list[dict] = []
    start = 0
    while True:
        page = _rows(sb.table(BANK)
                     .select("id,question_text,metadata,correct_option_id,numeric_answer,updated_at")
                     .contains("metadata", {"batch": batch})
                     .range(start, start + PAGE - 1)
                     .execute())
        out += page
        if len(page) < PAGE:
            return out
        start += PAGE


def live_options(sb: Any, ids: list[str]) -> dict[str, list[dict]]:
    by_q: dict[str, list[dict]] = {i: [] for i in ids}
    for i in range(0, len(ids), CHUNK):
        for o in _rows(sb.table(OPTIONS).select("id,question_id,option_text,option_index,is_correct")
                       .in_("question_id", ids[i:i + CHUNK]).execute()):
            by_q.setdefault(o["question_id"], []).append(o)
    for opts in by_q.values():
        opts.sort(key=lambda o: o.get("option_index") or 0)
    return by_q


def _live_key_index(row: dict, opts: list[dict]) -> int | None:
    cid = row.get("correct_option_id")
    for i, o in enumerate(opts):
        if cid is not None and o.get("id") == cid:
            return i
    flagged = [i for i, o in enumerate(opts) if o.get("is_correct")]
    return flagged[0] if cid is None and len(flagged) == 1 else None


# ── plan ───────────────────────────────────────────────────────────────────
def build_plan(sb: Any, items: list[dict]) -> list[PlanRow]:
    plan: list[PlanRow] = []
    by_batch: dict[str, list[dict]] = {}
    for it in items:
        by_batch.setdefault(it["batch"], []).append(it)
    for batch, its in by_batch.items():
        rows = live_rows(sb, batch)
        by_cid: dict[str, list[dict]] = {}
        for r in rows:
            by_cid.setdefault(str((r.get("metadata") or {}).get("corpus_id")), []).append(r)
        wanted = [r for it in its for r in by_cid.get(it["corpus_id"], [])]
        opts_by_q = live_options(sb, [r["id"] for r in wanted])
        for it in its:
            pr = PlanRow(batch=batch, corpus_id=it["corpus_id"], kind=it["kind"])
            plan.append(pr)
            found = by_cid.get(it["corpus_id"], [])
            if not found:
                continue  # missing
            if len(found) > 1:
                pr.block(f"{len(found)} live rows carry this batch + corpus id")
                continue
            row = found[0]
            pr.row_id = str(row["id"])
            pr._live = json.dumps({"updated_at": row.get("updated_at"),
                                   "interaction": (row.get("metadata") or {}).get(KEY)}, sort_keys=True, default=str)
            opts = opts_by_q.get(row["id"], [])
            ki = _live_key_index(row, opts)
            keyed = opts[ki]["option_text"] if ki is not None else None
            if opts and ki is None:
                pr.block("live row has no single keyed option")
                continue
            live_fp = fingerprint(row.get("question_text") or "", [o.get("option_text") for o in opts], keyed,
                                  row.get("numeric_answer"))
            if live_fp != it["fingerprint"]:
                pr.block("guard: live stem / options / key differ from the corpus item")
                continue
            metadata = dict(row.get("metadata") or {})
            try:
                authored_content.check_interaction(
                    {KEY: it["record"]}, options=[{"option_text": o.get("option_text")} for o in opts],
                    correct_index=ki, stimuli=[])
            except ValueError as exc:
                pr.block(f"record fails the live cross-check: {exc}")
                continue
            if metadata.get(KEY) == it["record"]:
                pr.action = "unchanged"
                continue
            metadata[KEY] = copy.deepcopy(it["record"])
            pr.action, pr._record, pr._metadata, pr._updated_at = "update", it["record"], metadata, row.get("updated_at")
    plan.sort(key=lambda r: (r.batch, r.corpus_id))
    return plan


def plan_sha(plan: list[PlanRow]) -> str:
    h = hashlib.sha256()
    for r in plan:
        h.update(r.line().encode("utf-8"))
        h.update(b"\n")
        h.update(r._live.encode("utf-8"))
        h.update(b"\n")
        if r.action == "update":
            h.update(json.dumps(r._record, sort_keys=True, ensure_ascii=False).encode("utf-8"))
            h.update(b"\n")
    return h.hexdigest()


def counts(plan: list[PlanRow]) -> dict[str, int]:
    return {a: sum(1 for r in plan if r.action == a) for a in ("update", "unchanged", "blocked", "missing")}


# ── write ──────────────────────────────────────────────────────────────────
def write_plan(sb: Any, plan: list[PlanRow]) -> list[str]:
    errors = []
    for r in plan:
        if r.action != "update":
            continue
        q = sb.table(BANK).update({"metadata": r._metadata}).eq("id", r.row_id)
        if r._updated_at is not None:
            q = q.eq("updated_at", r._updated_at)
        if not _rows(q.execute()):
            errors.append(f"{r.batch} {r.corpus_id}: update matched no row (row changed since the plan read)")
    return errors


# ── entry point ────────────────────────────────────────────────────────────
def _admin_client() -> Any:
    try:
        from app.db.supabase_client import get_supabase_admin

        return get_supabase_admin()
    except Exception as exc:  # noqa: BLE001
        raise ApplyError(f"no Supabase admin client: {exc}\nset NEXT_PUBLIC_SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY") from exc


def run(args: argparse.Namespace, supabase: Any = None, corpus_dirs=None) -> int:
    live = bool(args.live)
    if live and not args.plan_sha:
        raise ApplyError("--live needs --plan-sha <sha> from a dry run of the same plan")
    print(f"=== apply_interaction_records — {'LIVE' if live else 'DRY RUN'} ===")
    items = corpus_items(list(args.batch or DEFAULT_BATCHES), corpus_dirs)
    sb = supabase if supabase is not None else _admin_client()
    plan = build_plan(sb, items)
    for r in plan:
        if r.action != "unchanged" or args.verbose:
            print(r.line())
    sha = plan_sha(plan)
    c = counts(plan)
    print(f"\nplan: update {c['update']} · unchanged {c['unchanged']} · blocked {c['blocked']} · missing {c['missing']}")
    print(f"plan sha: {sha}")
    if not live:
        print("\nDRY RUN — nothing was written. Re-run with --live --plan-sha <sha> to write the update rows.")
        return 1 if c["blocked"] else 0
    if args.plan_sha != sha:
        print("\nplan sha mismatch: the live rows or the corpus changed since the dry run. Nothing was written.")
        return 1
    errors = write_plan(sb, plan)
    for e in errors:
        print(f"  ERROR   {e}")
    print(f"\nLIVE — wrote metadata.interaction on {c['update'] - len(errors)} row(s).")
    return 1 if errors or c["blocked"] else 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Apply corpus metadata.interaction records to bank rows. Dry run by default.",
                                formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    p.add_argument("--batch", action="append", default=None,
                   help="corpus batch (repeatable; default: the seven QR-REF reasoning batches)")
    p.add_argument("--live", action="store_true", help="write (default: dry run, reads only)")
    p.add_argument("--plan-sha", default=None, help="the plan sha a dry run printed (required with --live)")
    p.add_argument("--verbose", action="store_true", help="also list unchanged rows")
    return p


def main(argv: list[str] | None = None, supabase: Any = None, corpus_dirs=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return run(args, supabase=supabase, corpus_dirs=corpus_dirs)
    except ApplyError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
