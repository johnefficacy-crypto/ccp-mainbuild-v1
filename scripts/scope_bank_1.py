#!/usr/bin/env python3
"""SCOPE-BANK-1 — append the "bank" topic key to the Banking and Financial Awareness topics.

Operator script (OPS-SCOPE-BANK-1). Talks to the deployed backend's admin API
only — no SQL, no service key, no migration. It reuses the HTTP client of
``scripts/cat_wave1_1.py`` and writes through the CMS topic PATCH:

  read   GET   /api/admin/exam-intelligence-cms/subjects
         GET   /api/admin/exam-intelligence-cms/topics?subject_id=…   (every level, paged)
  write  PATCH /api/admin/exam-intelligence-cms/topics/{id}   payload {"metadata": …}

Rule (K3, locked 2026-12-17): every ACTIVE topic of the subjects ``banking`` and
``financial-awareness`` — topic level and below — whose ``metadata.exams``
contains "ifsca" gains "bank", appended. Nothing is removed and no other key or
column is sent: the PATCH carries the topic's metadata exactly as read, with
only ``exams`` extended (the route replaces the metadata column, so the whole
object is sent back unchanged apart from that list). The route stamps
``updated_at`` itself.

Plan kinds:
  append        active, exams contains "ifsca", lacks "bank"
  done          already carries "bank" (a re-run after a live run: 0 to append)
  skip_no_ifsca active but exams lacks "ifsca" (or has no exams list)
  skip_inactive is_active false

The plan's sha256 covers each topic's id and a hash of the metadata it was read
with, so ``--live`` refuses if anything changed since the reviewed dry run.

Usage (PowerShell, after `. D:\\GovtExamAgent\\Set-CcpToken.ps1; Set-CcpToken`):

  python scripts/scope_bank_1.py                          # dry run (default)
  python scripts/scope_bank_1.py --live --plan-sha <sha>  # appends, then re-reads

Runbook: docs/runbooks/scope-bank-1.md
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cat_wave1_1 as cw  # noqa: E402  (shared HTTP client, paging, wake)

TICKET = "SCOPE-BANK-1"
REASON = f"{TICKET}: banking exams draw Banking / Financial Awareness topics (append topic key 'bank')"
SUBJECTS = ("banking", "financial-awareness")
FROM_KEY = "ifsca"
NEW_KEY = "bank"
DEFAULT_BASE = cw.DEFAULT_BASE
CMS = cw.CMS
Stop = cw.Stop


class Api(cw.Api):
    def patch(self, path: str, body: Any) -> Any:
        return self._call("PATCH", path, body=body)


# ── Planning (pure) ───────────────────────────────────────────────────────


@dataclass
class Step:
    kind: str                 # append | done | skip_no_ifsca | skip_inactive
    subject: str
    topic: dict
    level: str                # topic | microtopic | concept (parent_topic_id NULL -> topic)

    def key(self) -> dict:
        meta = self.topic.get("metadata")
        digest = hashlib.sha256(json.dumps(meta, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        return {"kind": self.kind, "topic_id": str(self.topic.get("id")), "metadata_sha": digest}


@dataclass
class Plan:
    steps: list[Step] = field(default_factory=list)

    @property
    def sha(self) -> str:
        payload = json.dumps(sorted((s.key() for s in self.steps), key=lambda k: k["topic_id"]),
                             sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode()).hexdigest()

    def of(self, kind: str) -> list[Step]:
        return [s for s in self.steps if s.kind == kind]


def _exams(topic: dict) -> list | None:
    meta = topic.get("metadata")
    exams = meta.get("exams") if isinstance(meta, dict) else None
    return exams if isinstance(exams, list) else None


def _level(topic: dict) -> str:
    return "topic" if not topic.get("parent_topic_id") else (topic.get("level") or "microtopic")


def classify(subject: str, topic: dict) -> Step:
    exams = _exams(topic) or []
    if topic.get("is_active") is False:
        kind = "skip_inactive"
    elif NEW_KEY in exams:
        kind = "done"
    elif FROM_KEY in exams:
        kind = "append"
    else:
        kind = "skip_no_ifsca"
    return Step(kind, subject, topic, _level(topic))


def build_plan(subjects: dict[str, dict], topics: dict[str, list[dict]]) -> Plan:
    missing = [s for s in SUBJECTS if s not in subjects]
    if missing:
        raise Stop(f"subject(s) not found live: {', '.join(missing)}")
    plan = Plan()
    for slug in SUBJECTS:
        sid = subjects[slug]["id"]
        for t in sorted(topics.get(sid, []), key=lambda r: str(r.get("id"))):
            if str(t.get("subject_id")) != str(sid):
                raise Stop(f"topic {t.get('id')} listed under {slug} has subject_id {t.get('subject_id')}")
            plan.steps.append(classify(slug, t))
    return plan


def appended_metadata(topic: dict) -> dict:
    """The topic's metadata as read, with NEW_KEY appended to ``exams``. Nothing else changes."""
    meta = copy.deepcopy(topic.get("metadata"))
    exams = meta.get("exams") if isinstance(meta, dict) else None
    if not isinstance(exams, list) or FROM_KEY not in exams:
        raise Stop(f"topic {topic.get('id')}: metadata.exams has no {FROM_KEY!r} — not appended")
    if NEW_KEY not in exams:
        meta["exams"] = [*exams, NEW_KEY]
    return meta


# ── IO ────────────────────────────────────────────────────────────────────


def load(api: cw.Api, log=print) -> tuple[dict[str, dict], dict[str, list[dict]]]:
    log("· reading subjects")
    subjects = {s.get("slug"): s for s in api.offset_pages(f"{CMS}/subjects") if s.get("slug") in SUBJECTS}
    topics: dict[str, list[dict]] = {}
    for slug in SUBJECTS:
        if slug in subjects:
            log(f"· reading topics of {slug}")
            topics[subjects[slug]["id"]] = api.offset_pages(f"{CMS}/topics", {"subject_id": subjects[slug]["id"]})
    return subjects, topics


def plan_lines(plan: Plan) -> list[str]:
    out = [f"{TICKET} plan — sha256 {plan.sha}"]
    counts = Counter((s.subject, s.level, s.kind) for s in plan.steps)
    for slug in SUBJECTS:
        for level in ("topic", "microtopic", "concept"):
            row = {k: counts[(slug, level, k)] for k in ("append", "done", "skip_no_ifsca", "skip_inactive")}
            if any(row.values()):
                out.append(f"  {slug:<20} {level:<10} to append {row['append']:>3}   already 'bank' {row['done']:>3}   "
                           f"no 'ifsca' {row['skip_no_ifsca']:>3}   inactive {row['skip_inactive']:>3}")
    total = Counter(s.kind for s in plan.steps)
    out.append(f"TOTAL  to append {total['append']}   already 'bank' {total['done']}   "
               f"no 'ifsca' {total['skip_no_ifsca']}   inactive {total['skip_inactive']}")
    return out


def apply_plan(api: Api, plan: Plan, log=print) -> list[tuple[Step, str]]:
    failed: list[tuple[Step, str]] = []
    for s in plan.of("append"):
        try:
            res = api.patch(f"{CMS}/topics/{s.topic['id']}",
                            {"reason": REASON, "payload": {"metadata": appended_metadata(s.topic)}}) or {}
            got = _exams(res.get("row") or {}) or []
            if NEW_KEY not in got or FROM_KEY not in got:
                raise RuntimeError(f"row returned without {NEW_KEY!r}/{FROM_KEY!r}: {got}")
        except Exception as exc:  # noqa: BLE001
            failed.append((s, str(exc)))
            log(f"  ✗ {s.subject} {s.topic.get('name')!r} ({s.topic.get('id')}): {exc}")
    return failed


def verify(before: Plan, after: Plan) -> list[str]:
    """After a live run: nothing left to append, and every topic that carried 'ifsca' still does."""
    problems = [f"{s.subject} {s.topic.get('name')!r} ({s.topic.get('id')}): still lacks {NEW_KEY!r}"
                for s in after.of("append")]
    had = {str(s.topic["id"]) for s in before.steps if FROM_KEY in (_exams(s.topic) or [])}
    now = {str(s.topic["id"]): s for s in after.steps}
    for tid in sorted(had):
        s = now.get(tid)
        if s is None or FROM_KEY not in (_exams(s.topic) or []):
            problems.append(f"topic {tid}: lost {FROM_KEY!r}")
    return problems


# ── Main ──────────────────────────────────────────────────────────────────


def main(argv: list[str] | None = None, api: Api | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--live", action="store_true", help="append the key (default: dry run)")
    ap.add_argument("--plan-sha", default=None, help="required with --live: the sha the reviewed dry run printed")
    ap.add_argument("--base", default=os.environ.get("CCP_API_BASE") or DEFAULT_BASE)
    ap.add_argument("--no-wake", action="store_true", help="skip the /api/health wake-up poll")
    args = ap.parse_args(argv)

    if args.live and not args.plan_sha:
        print("--live needs --plan-sha <sha> from a reviewed dry run.", file=sys.stderr)
        return 2
    if api is None:
        token = os.environ.get("CCP_ADMIN_JWT")
        if not token:
            print("CCP_ADMIN_JWT is not set — run Set-CcpToken first.", file=sys.stderr)
            return 2
        api = Api(args.base, token)
    try:
        if not args.no_wake:
            api.wake()
        plan = build_plan(*load(api))
        print("\n".join(plan_lines(plan)))
        if args.live and plan.sha != args.plan_sha:
            raise Stop(f"plan sha {plan.sha} differs from the reviewed dry run's {args.plan_sha} — "
                       "the live catalogue changed; dry-run again and review")
    except Stop as exc:
        print(f"\nSTOP: {exc}", file=sys.stderr)
        return 3

    if not args.live:
        print(f"\nDry run — nothing written. To apply:  python scripts/scope_bank_1.py --live --plan-sha {plan.sha}")
        return 0

    print(f"\nAppending {NEW_KEY!r} to {len(plan.of('append'))} topic(s) …")
    failed = apply_plan(api, plan)
    try:
        after = build_plan(*load(api, log=lambda *_: None))
    except Stop as exc:
        print(f"\nRe-read STOP: {exc}", file=sys.stderr)
        return 4
    problems = verify(plan, after)
    print(f"\nAppended {len(plan.of('append')) - len(failed)}, failed {len(failed)}.")
    print(f"Re-read: to append {len(after.of('append'))}   already 'bank' {len(after.of('done'))}")
    for p in problems:
        print(f"  ✗ {p}")
    return 0 if not failed and not problems else 4


if __name__ == "__main__":
    sys.exit(main())
