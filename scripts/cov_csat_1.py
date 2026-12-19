#!/usr/bin/env python3
"""COV-CSAT-1 — UPSC CSAT coverage onto the shared QRE topics, scoped to the CSAT section.

Operator script. Talks to the deployed backend's admin API only — no SQL, no
service key. Every write goes through the same endpoints the admin screens use:

  create   POST  /api/admin/exam-intelligence-cms/exam-topic-coverage      (lands at pending_review)
  status   PATCH /api/admin/exam-intelligence/topic-coverage/{id}/review   (CoveragePanel.jsx setRowStatus)
  notes    PATCH /api/admin/exam-intelligence/topic-coverage/{id}          (the review endpoint ignores notes)

Targets are derived from data (STOP when anything is missing or ambiguous):

  phase    the exam_phase_id carried by UPSC CSE's LOCKED coverage on the Prelims
           "General Studies Paper I" section; cycle-attached phase preferred (COV-PHASE-01).
  section  the CSAT / GS Paper II section of that same phase.
  topics   distinct parents (topics.parent_topic_id) of mock_question_bank.microtopic_id
           for UPSC CSE bank rows whose parent has no LOCKED UPSC coverage (rows this
           script created are discounted, so a re-run sees the same set).
  flat     topics of the CSAT section's subject ("UPSC CSAT") with LOCKED UPSC coverage.

Plan:  22 rows created with section_id = CSAT section → pending_review → reviewed
       (review_notes) → locked;  flat rows locked → reviewed (review_notes) → rejected.

Usage (PowerShell, after `. D:\\GovtExamAgent\\Set-CcpToken.ps1; Set-CcpToken`):

  python scripts/cov_csat_1.py             # dry run (default): prints the full plan
  python scripts/cov_csat_1.py --apply     # executes; idempotent on re-run

Runbook: docs/runbooks/cov-csat-1-csat-shared-topic-coverage.md
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any

TICKET = "COV-CSAT-1"
REVIEW_NOTES = "COV-CSAT-1 C1 2026-12-11"
DEFAULT_BASE = "https://ccp-api-demo.onrender.com"
DEFAULT_EXAM_SLUG = "upsc-cse"
DEFAULT_EXAM_ID_PREFIX = "5466e62f"
EXPECTED_SUBJECTS = {"Quantitative Aptitude", "English Language", "General Intelligence & Reasoning"}

# exam_topic_coverage.reviewer_status CHECK (migration 030).
COVERAGE_STATUSES = ("draft", "pending_review", "reviewed", "locked", "rejected")

CMS = "/api/admin/exam-intelligence-cms"
EI = "/api/admin/exam-intelligence"
MOCKS = "/api/admin/mocks"

# Section-label matching. Live UPSC labels include "General Studies Paper I", "General Studies Paper II / CSAT",
# Mains "General Studies I".."IV (Ethics)", "Essay", "Paper-B: English" and "Optional: <subject> Paper-1/Paper-2".
# An optional paper must never read as GS Paper I or CSAT, or the Mains phase joins the Prelims phase (COV-CSAT-1-FIX1).
_GS_RE = re.compile(r"(general[\s\-]+studies|\bgs\b)", re.IGNORECASE)
_PAPER_I_RE = re.compile(r"\bpaper[\s\-]*(i|1)(?![iv\d])", re.IGNORECASE)
_PAPER_II_RE = re.compile(r"\bpaper[\s\-]*(ii|2)(?![iv\d])", re.IGNORECASE)
_CSAT_WORD_RE = re.compile(r"csat", re.IGNORECASE)
_OPTIONAL_RE = re.compile(r"^\s*optional\b", re.IGNORECASE)


def is_gs1_label(label: str | None) -> bool:
    """GS Paper I: "general studies"/"gs" AND paper I/1; never an Optional paper, never CSAT."""
    label = label or ""
    if _OPTIONAL_RE.search(label) or _CSAT_WORD_RE.search(label):
        return False
    return bool(_GS_RE.search(label) and _PAPER_I_RE.search(label))


def is_csat_label(label: str | None) -> bool:
    """CSAT: contains "csat", OR "general studies"/"gs" AND paper II/2; never an Optional paper."""
    label = label or ""
    if _OPTIONAL_RE.search(label):
        return False
    return bool(_CSAT_WORD_RE.search(label) or (_GS_RE.search(label) and _PAPER_II_RE.search(label)))


class Stop(Exception):
    """A precondition failed: print the reason and exit without writing."""


# ── HTTP ──────────────────────────────────────────────────────────────────


class Api:
    def __init__(self, base: str, token: str, timeout: float = 60.0) -> None:
        self.base = base.rstrip("/")
        self.token = token
        self.timeout = timeout

    def _call(self, method: str, path: str, params: dict | None = None, body: Any = None) -> Any:
        url = self.base + path
        if params:
            url += "?" + urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Authorization", f"Bearer {self.token}")
        req.add_header("Accept", "application/json")
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read()
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:500]
            raise RuntimeError(f"{method} {path} -> HTTP {exc.code}: {detail}") from None
        return json.loads(raw) if raw else None

    def get(self, path: str, params: dict | None = None) -> Any:
        return self._call("GET", path, params)

    def post(self, path: str, body: Any) -> Any:
        return self._call("POST", path, body=body)

    def patch(self, path: str, body: Any) -> Any:
        return self._call("PATCH", path, body=body)

    def _read_pages(self, path: str, params: dict, limit: int) -> tuple[dict[Any, dict], int | None]:
        by_id: dict[Any, dict] = {}
        total = None
        offset = 0
        while True:
            page = self.get(path, {**params, "limit": limit, "offset": offset}) or {}
            items = page.get("items") or []
            if total is None:
                total = page.get("total")
            for r in items:
                by_id.setdefault(r.get("id"), r)
            if len(items) < limit:
                break
            offset += limit
        return by_id, total

    def offset_pages(self, path: str, params: dict | None = None, limit: int = 200,
                     split: list[dict] | None = None, log=None) -> list[dict]:
        """Read every page, de-duplicated by id, and STOP unless the distinct
        count matches the endpoint's own total.

        A list that orders only on non-unique columns can drift under offset
        paging. When it does and ``split`` is given, re-read once as the union
        of the smaller scopes in ``split`` (each a filter the endpoint supports,
        added to ``params``), and re-check that union against the unsplit total
        (COV-CSAT-1-FIX2)."""
        params = dict(params or {})
        by_id, total = self._read_pages(path, params, limit)
        if total is None or len(by_id) == total:
            return list(by_id.values())
        drift = f"{path} {params or ''}: read {len(by_id)} distinct rows but the endpoint reports {total}"
        if not split:
            raise Stop(f"{drift} — paging drifted; re-run")
        if log:
            log(f"  ! {drift} — retrying as {len(split)} split reads")
        union: dict[Any, dict] = {}
        for scope in split:
            part, _ = self._read_pages(path, {**params, **scope}, limit)
            for rid, r in part.items():
                union.setdefault(rid, r)
        if len(union) != total:
            raise Stop(f"{drift}; split re-read ({len(split)} scopes) found {len(union)} — paging drifted; re-run")
        return list(union.values())


# ── Data load ─────────────────────────────────────────────────────────────


@dataclass
class Snapshot:
    exam: dict
    phases: list[dict]
    sections: list[dict]
    coverage: list[dict]                       # every UPSC CSE coverage row, any status
    topics: dict[str, dict]                    # id -> topic
    subjects: dict[str, dict]                  # id -> subject
    bank: list[dict]                           # UPSC CSE bank rows (id, microtopic_id, reviewer_status)


def resolve_exam(api: Api, exam_id: str | None, slug: str, prefix: str) -> dict:
    if exam_id:
        rows = [e for e in api.offset_pages(f"{CMS}/exams") if e.get("id") == exam_id]
    else:
        rows = [e for e in api.offset_pages(f"{CMS}/exams", {"q": "UPSC"}) if e.get("slug") == slug]
    if len(rows) != 1:
        raise Stop(f"exam not resolved uniquely (exam_id={exam_id!r}, slug={slug!r}): {len(rows)} match(es)")
    exam = rows[0]
    if prefix and not str(exam["id"]).startswith(prefix):
        raise Stop(f"exam {exam['id']} does not start with the expected prefix {prefix!r}")
    return exam


def _bank_detail(api: Api, qid: str) -> dict:
    d = api.get(f"{MOCKS}/questions/{qid}")
    return {"id": d.get("id"), "microtopic_id": d.get("microtopic_id"), "reviewer_status": d.get("reviewer_status")}


def load_snapshot(api: Api, exam: dict, workers: int = 8, log=print) -> Snapshot:
    exam_id = exam["id"]
    log(f"· reading phases / sections / coverage for {exam.get('name')} ({exam_id})")
    phases = api.offset_pages(f"{CMS}/exam-phases", {"exam_id": exam_id})
    sections: list[dict] = []
    for ph in phases:
        sections += api.offset_pages(f"{CMS}/exam-phase-sections", {"exam_phase_id": ph["id"]})
    # The coverage list filters only on exam_id and reviewer_status, so the split is per status.
    coverage = api.offset_pages(f"{CMS}/exam-topic-coverage", {"exam_id": exam_id},
                                split=[{"reviewer_status": st} for st in COVERAGE_STATUSES], log=log)
    log("· reading topics and subjects")
    subjects = {s["id"]: s for s in api.offset_pages(f"{CMS}/subjects")}
    topics = {t["id"]: t for t in api.offset_pages(f"{CMS}/topics",
                                                     split=[{"subject_id": sid} for sid in subjects], log=log)}
    log("· reading the UPSC CSE question bank (list, then one detail read per question for microtopic_id)")
    listed_by_id: dict[str, dict] = {}
    page = 1
    while True:
        items = (api.get(f"{MOCKS}/questions", {"exam_id": exam_id, "page": page, "page_size": 200}) or {}).get("items") or []
        for r in items:
            listed_by_id.setdefault(r["id"], r)
        if len(items) < 200:
            break
        page += 1
    listed = list(listed_by_id.values())
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        bank = list(pool.map(lambda r: _bank_detail(api, r["id"]), listed))
    return Snapshot(exam, phases, sections, coverage, topics, subjects, bank)


# ── Planning (pure) ───────────────────────────────────────────────────────


@dataclass
class TopicTarget:
    topic: dict
    subject: str
    question_count: int
    existing: dict | None
    steps: list[str]                            # e.g. ["create", "reviewed", "notes", "locked"]


@dataclass
class FlatTarget:
    row: dict
    topic: dict
    steps: list[str]


@dataclass
class Plan:
    exam: dict
    phase: dict
    section: dict
    flat_subject: dict
    targets: list[TopicTarget]
    flat: list[FlatTarget]
    unresolved_questions: int
    census_before: tuple[int, int]
    notes: list[str] = field(default_factory=list)


def _is_ours(row: dict) -> bool:
    meta = row.get("metadata") if isinstance(row.get("metadata"), dict) else {}
    return meta.get("ticket") == TICKET


def census(bank: list[dict], topics: dict[str, dict], coverage: list[dict], exam_id: str) -> tuple[int, int]:
    """(bank questions whose microtopic's parent has LOCKED coverage for the exam, all bank questions)."""
    locked = {c["topic_id"] for c in coverage if c.get("exam_id") == exam_id and c.get("reviewer_status") == "locked"}
    covered = 0
    for q in bank:
        micro = topics.get(q.get("microtopic_id") or "")
        if micro and micro.get("parent_topic_id") in locked:
            covered += 1
    return covered, len(bank)


def build_plan(
    snap: Snapshot,
    *,
    expect_topics: int = 22,
    expect_questions: int = 315,
    expect_flat_topics: int = 6,
) -> Plan:
    exam_id = snap.exam["id"]
    phases = {p["id"]: p for p in snap.phases}
    sections = {s["id"]: s for s in snap.sections}
    cov = [c for c in snap.coverage if c.get("exam_id") == exam_id]
    locked = [c for c in cov if c.get("reviewer_status") == "locked"]

    # Phase: carried by LOCKED coverage on a GS Paper I section.
    def _gs1(sec: dict | None) -> bool:
        return is_gs1_label((sec or {}).get("section_label"))

    gs1_phase_ids = {c.get("exam_phase_id") for c in locked if _gs1(sections.get(c.get("section_id") or ""))}
    gs1_phase_ids.discard(None)
    if not gs1_phase_ids:
        raise Stop("no LOCKED UPSC coverage on a 'General Studies Paper I' section — phase cannot be derived")
    candidates = [phases[p] for p in gs1_phase_ids if p in phases]
    cycle_attached = [p for p in candidates if p.get("exam_cycle_id")]
    chosen = cycle_attached or candidates
    if len(chosen) != 1:
        desc = ", ".join(f"{p['id']} (slug={p.get('slug')}, cycle={p.get('exam_cycle_id')})" for p in candidates)
        raise Stop(f"GS Paper I coverage spans {len(chosen)} candidate phases — ambiguous: {desc}")
    phase = chosen[0]
    if not phase.get("exam_cycle_id"):
        raise Stop(f"phase {phase['id']} has no exam_cycle_id — not plannable (COV-PHASE-01)")

    # Section: the CSAT / GS Paper II section of that phase.
    csat = [s for s in snap.sections
            if s.get("exam_phase_id") == phase["id"] and is_csat_label(s.get("section_label"))]
    if len(csat) != 1:
        labels = [s.get("section_label") for s in snap.sections if s.get("exam_phase_id") == phase["id"]]
        raise Stop(f"expected exactly one CSAT / GS Paper II section in phase {phase['id']}, found {len(csat)}: {labels}")
    section = csat[0]
    flat_subject_id = section.get("subject_id")
    if not flat_subject_id or flat_subject_id not in snap.subjects:
        raise Stop(f"CSAT section {section['id']} has no resolvable subject_id ({flat_subject_id!r})")
    flat_subject = snap.subjects[flat_subject_id]

    # Topics: parents of bank microtopics with no LOCKED UPSC coverage (our own rows discounted).
    locked_not_ours = {c["topic_id"] for c in locked if not _is_ours(c)}
    per_parent: Counter = Counter()
    unresolved = 0
    for q in snap.bank:
        micro = snap.topics.get(q.get("microtopic_id") or "")
        parent_id = (micro or {}).get("parent_topic_id")
        if not parent_id or parent_id not in snap.topics:
            unresolved += 1
            continue
        if parent_id not in locked_not_ours:
            per_parent[parent_id] += 1

    def _subject_name(t: dict) -> str:
        return (snap.subjects.get(t.get("subject_id") or "") or {}).get("name") or "?"

    target_topics = sorted(per_parent, key=lambda t: (_subject_name(snap.topics[t]), -per_parent[t], snap.topics[t].get("name") or ""))
    q_total = sum(per_parent.values())
    stray_subjects = sorted({_subject_name(snap.topics[t]) for t in target_topics} - EXPECTED_SUBJECTS)
    problems = []
    if stray_subjects:
        problems.append(f"topics outside the Quant / English / Reasoning set: {stray_subjects}")
    if len(target_topics) != expect_topics:
        problems.append(f"{len(target_topics)} topics (expected {expect_topics})")
    if q_total != expect_questions:
        problems.append(f"{q_total} questions (expected {expect_questions})")
    if any(snap.topics[t].get("subject_id") == flat_subject_id for t in target_topics):
        problems.append("a derived topic belongs to the flat CSAT subject itself")

    # Existing rows for (exam, cycle, phase, topic) — create or resume.
    by_key: dict[str, list[dict]] = defaultdict(list)
    for c in cov:
        if c.get("exam_phase_id") == phase["id"] and c.get("exam_cycle_id") == phase["exam_cycle_id"]:
            by_key[c["topic_id"]].append(c)

    targets: list[TopicTarget] = []
    for tid in target_topics:
        rows = by_key.get(tid, [])
        if len(rows) > 1:
            raise Stop(f"topic {tid} holds {len(rows)} coverage rows on the target phase — unique index violated?")
        row = rows[0] if rows else None
        if row is None:
            steps = ["create", "reviewed", "notes", "locked"]
        else:
            if row.get("section_id") != section["id"]:
                raise Stop(
                    f"topic {snap.topics[tid].get('name')} ({tid}) already has row {row['id']} on the target phase "
                    f"with section_id={row.get('section_id')!r}, not the CSAT section — fix it in the CMS first"
                )
            status = row.get("reviewer_status")
            steps = {
                "locked": [],
                "reviewed": ["notes", "locked"],
                "pending_review": ["reviewed", "notes", "locked"],
                "draft": ["pending_review", "reviewed", "notes", "locked"],
            }.get(status)
            if steps is None:
                raise Stop(f"row {row['id']} for topic {tid} is '{status}' — will not resurrect it; decide in the CMS")
        targets.append(TopicTarget(snap.topics[tid], _subject_name(snap.topics[tid]), per_parent[tid], row, steps))

    # Flat CSAT topics: the CSAT subject's topics with LOCKED UPSC coverage.
    flat_topic_ids = {c["topic_id"] for c in locked
                      if (snap.topics.get(c["topic_id"]) or {}).get("subject_id") == flat_subject_id}
    already_done = {c["topic_id"] for c in cov
                    if c.get("reviewer_status") in ("reviewed", "rejected")
                    and (snap.topics.get(c["topic_id"]) or {}).get("subject_id") == flat_subject_id
                    and (c.get("review_notes") or "") == REVIEW_NOTES}
    flat_rows: list[FlatTarget] = []
    for c in cov:
        topic = snap.topics.get(c["topic_id"]) or {}
        if topic.get("subject_id") != flat_subject_id:
            continue
        status = c.get("reviewer_status")
        if status == "locked":
            flat_rows.append(FlatTarget(c, topic, ["reviewed", "notes", "rejected"]))
        elif status == "reviewed" and c["topic_id"] in already_done:
            flat_rows.append(FlatTarget(c, topic, ["rejected"]))       # resumed from a partial run
        elif status == "rejected" and c["topic_id"] in already_done:
            flat_rows.append(FlatTarget(c, topic, []))                 # done
    flat_topics_total = len({f.row["topic_id"] for f in flat_rows})
    if flat_topics_total != expect_flat_topics:
        problems.append(f"{flat_topics_total} flat CSAT topics with coverage to reject (expected {expect_flat_topics}; "
                        f"currently locked: {len(flat_topic_ids)})")

    plan = Plan(
        exam=snap.exam, phase=phase, section=section, flat_subject=flat_subject,
        targets=targets, flat=flat_rows, unresolved_questions=unresolved,
        census_before=census(snap.bank, snap.topics, snap.coverage, exam_id),
        notes=problems,
    )
    return plan


# ── Output ────────────────────────────────────────────────────────────────


def census_sql(exam_id: str, section_id: str) -> str:
    return f"""-- COV-CSAT-1 census (read-only). Expect micro_under_covered_topic ≈ 1,206 of 1,209.
with q as (
  select b.id, m.parent_topic_id as parent_id
  from public.mock_question_bank b
  left join public.topics m on m.id = b.microtopic_id
  where b.exam_id = '{exam_id}'
)
select
  count(*) filter (where exists (
    select 1 from public.exam_topic_coverage c
     where c.exam_id = '{exam_id}' and c.topic_id = q.parent_id and c.reviewer_status = 'locked'
  )) as micro_under_covered_topic,
  count(*) as bank_questions
from q;

-- Every COV-CSAT-1 row carries the CSAT section and is locked (expect 22 rows, 0 bad).
select count(*) as rows,
       count(*) filter (where section_id is distinct from '{section_id}') as wrong_section,
       count(*) filter (where reviewer_status <> 'locked') as not_locked
from public.exam_topic_coverage
where exam_id = '{exam_id}' and metadata->>'ticket' = '{TICKET}';

-- The flat CSAT topics: no locked coverage left, rejected with the C1 notes (expect 6 topics).
select t.name, c.reviewer_status, c.review_notes
from public.exam_topic_coverage c
join public.topics t on t.id = c.topic_id
join public.exam_phase_sections s on s.subject_id = t.subject_id and s.id = '{section_id}'
where c.exam_id = '{exam_id}'
order by t.name;"""


def print_plan(plan: Plan, out=print) -> None:
    ph, sec = plan.phase, plan.section
    out(f"\nCOV-CSAT-1 plan — {plan.exam.get('name')} ({plan.exam['id']})")
    out(f"  phase    {ph['id']}  slug={ph.get('slug')}  name={ph.get('name')}  cycle={ph.get('exam_cycle_id')}")
    out(f"  section  {sec['id']}  '{sec.get('section_label')}'")
    out(f"  flat     subject {plan.flat_subject['id']}  '{plan.flat_subject.get('name')}'")
    out(f"  review endpoint  PATCH {EI}/topic-coverage/{{id}}/review  (the coverage screen's; notes via PATCH {EI}/topic-coverage/{{id}})")
    out(f"\n  Shared QRE topics → UPSC CSE coverage on the CSAT section ({len(plan.targets)} topics, "
        f"{sum(t.question_count for t in plan.targets)} questions):")
    for t in plan.targets:
        state = f"existing {t.existing['id']} [{t.existing.get('reviewer_status')}]" if t.existing else "new"
        out(f"    {t.subject:<36} {t.topic.get('name', '?'):<40} {t.question_count:>4} q  {state:<52} "
            f"{' → '.join(t.steps) or 'already locked — skip'}")
    out(f"\n  Flat CSAT topics → rejected ({len({f.row['topic_id'] for f in plan.flat})} topics, {len(plan.flat)} rows):")
    for f in plan.flat:
        out(f"    {f.topic.get('name', '?'):<40} {f.row['id']}  [{f.row.get('reviewer_status')}]  "
            f"phase={f.row.get('exam_phase_id')}"
            f"{'' if f.row.get('exam_phase_id') == ph['id'] else ' (NOT the target phase)'}  {' → '.join(f.steps) or 'already rejected — skip'}")
    covered, total = plan.census_before
    out(f"\n  bank questions with no resolvable microtopic parent: {plan.unresolved_questions}")
    out(f"  census now: micro_under_covered_topic = {covered} / {total}")


def preflight(plan: Plan) -> None:
    if plan.notes:
        raise Stop("derived set is not the expected Quant / English / Reasoning set: " + "; ".join(plan.notes))


# ── Apply ─────────────────────────────────────────────────────────────────


@dataclass
class Tally:
    created: int = 0
    locked: int = 0
    rejected: int = 0
    skipped: int = 0


def _review(api: Api, row_id: str, status: str) -> None:
    api.patch(f"{EI}/topic-coverage/{row_id}/review", {"reviewer_status": status})


def _notes(api: Api, row_id: str) -> None:
    api.patch(f"{EI}/topic-coverage/{row_id}", {"review_notes": REVIEW_NOTES})


def apply_plan(api: Api, plan: Plan, log=print) -> Tally:
    tally = Tally()
    ph, sec = plan.phase, plan.section
    for t in plan.targets:
        if not t.steps:
            tally.skipped += 1
            continue
        row_id = t.existing["id"] if t.existing else None
        for step in t.steps:
            if step == "create":
                payload = {
                    "exam_id": plan.exam["id"],
                    "exam_cycle_id": ph["exam_cycle_id"],
                    "exam_phase_id": ph["id"],
                    "section_id": sec["id"],
                    "topic_id": t.topic["id"],
                    "source_basis": "admin_review",
                    "metadata": {"ticket": TICKET, "bank_question_count": t.question_count},
                }
                res = api.post(f"{CMS}/exam-topic-coverage",
                               {"reason": f"{TICKET} C1: UPSC CSAT coverage on shared QRE topic", "payload": payload})
                row = (res or {}).get("row") or {}
                row_id = row.get("id")
                if not row_id or row.get("section_id") != sec["id"]:
                    raise RuntimeError(f"create for topic {t.topic['id']} returned no id / wrong section: {row}")
                tally.created += 1
            elif step == "notes":
                _notes(api, row_id)
            else:
                _review(api, row_id, step)
                if step == "locked":
                    tally.locked += 1
        log(f"  ✓ {t.topic.get('name')}: {' → '.join(t.steps)}  ({row_id})")
    for f in plan.flat:
        if not f.steps:
            tally.skipped += 1
            continue
        for step in f.steps:
            if step == "notes":
                _notes(api, f.row["id"])
            else:
                _review(api, f.row["id"], step)
                if step == "rejected":
                    tally.rejected += 1
        log(f"  ✓ {f.topic.get('name')}: {' → '.join(f.steps)}  ({f.row['id']})")
    return tally


# ── Main ──────────────────────────────────────────────────────────────────


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", default=True, help="print the plan only (default)")
    mode.add_argument("--apply", action="store_true", help="execute the plan")
    ap.add_argument("--base", default=os.environ.get("CCP_API_BASE") or DEFAULT_BASE)
    ap.add_argument("--exam-id", default=None, help="full UPSC CSE exam id (default: resolve slug upsc-cse)")
    ap.add_argument("--exam-slug", default=DEFAULT_EXAM_SLUG)
    ap.add_argument("--exam-id-prefix", default=DEFAULT_EXAM_ID_PREFIX)
    ap.add_argument("--expect-topics", type=int, default=22)
    ap.add_argument("--expect-questions", type=int, default=315)
    ap.add_argument("--expect-flat-topics", type=int, default=6)
    ap.add_argument("--workers", type=int, default=8, help="parallel bank detail reads")
    args = ap.parse_args(argv)

    token = os.environ.get("CCP_ADMIN_JWT")
    if not token:
        print("CCP_ADMIN_JWT is not set — run Set-CcpToken first.", file=sys.stderr)
        return 2
    api = Api(args.base, token)
    try:
        exam = resolve_exam(api, args.exam_id, args.exam_slug, args.exam_id_prefix)
        snap = load_snapshot(api, exam, workers=args.workers)
        plan = build_plan(snap, expect_topics=args.expect_topics, expect_questions=args.expect_questions,
                          expect_flat_topics=args.expect_flat_topics)
        print_plan(plan)
        preflight(plan)
    except Stop as exc:
        print(f"\nSTOP: {exc}", file=sys.stderr)
        return 3
    print("\n" + census_sql(exam["id"], plan.section["id"]))

    if not args.apply:
        print("\nDry run — nothing written. Re-run with --apply to execute.")
        return 0

    print("\nApplying …")
    tally = apply_plan(api, plan)
    after = load_snapshot(api, exam, workers=args.workers, log=lambda *_: None)
    ours = [c for c in after.coverage if _is_ours(c)]
    bad_section = [c["id"] for c in ours if c.get("section_id") != plan.section["id"]]
    not_locked = [c["id"] for c in ours if c.get("reviewer_status") != "locked"]
    flat_ids = {f.row["id"] for f in plan.flat}
    flat_after = [c for c in after.coverage if c["id"] in flat_ids]
    covered, total = census(after.bank, after.topics, after.coverage, exam["id"])
    print(f"\nCensus: created {tally.created}, locked {tally.locked}, rejected {tally.rejected}, "
          f"skipped (already in target state) {tally.skipped}")
    print(f"  {TICKET} rows: {len(ours)} (wrong section: {len(bad_section)}, not locked: {len(not_locked)})")
    print(f"  flat rows rejected: {sum(1 for c in flat_after if c.get('reviewer_status') == 'rejected')} / {len(flat_after)}")
    print(f"  micro_under_covered_topic = {covered} / {total}   (expect ≈ 1,206 / 1,209)")
    return 0 if not (bad_section or not_locked) else 4


if __name__ == "__main__":
    sys.exit(main())
