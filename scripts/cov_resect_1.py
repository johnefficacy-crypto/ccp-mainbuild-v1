#!/usr/bin/env python3
"""COV-RESECT-1 — put locked coverage rows on their paper (phase + section).

Operator script. Talks to the deployed backend's admin API only — no SQL, no
service key, no direct database read. Every write goes through an endpoint the
admin screens use:

  place    PATCH /api/admin/exam-intelligence/topic-coverage/{id}          (phase_id + section_id, in place)
  create   POST  /api/admin/exam-intelligence-cms/exam-topic-coverage      (lands at pending_review)
  status   PATCH /api/admin/exam-intelligence/topic-coverage/{id}/review
  notes    PATCH /api/admin/exam-intelligence/topic-coverage/{id}          (review_notes)

Reads:

  GET {CMS}/exams                                   resolve the six exams by slug
  GET {EI}/exams/{exam_id}/placement-structure      cycles + current cycle, phases, sections
                                                    (answer mode, is_descriptive, sort order,
                                                    mapped subjects, primary first)
  GET {CMS}/exam-topic-coverage?exam_id=            every row, split by status on paging drift
  GET {CMS}/subjects, GET {CMS}/topics              names, subjects, parents

Rules (locked decisions W1 + R1, 2026-12-12):

  scope      LOCKED rows of the six exams with section_id NULL. Placed rows are skipped.
  cycle      the exam's current cycle (work_queue.select_current_cycle, server-side).
             exam_cycle_id is never written.
  candidates per phase of the current cycle: sections whose mapped subjects (primary +
             secondary) include the topic's subject_id.
  descriptive  a descriptive-writing topic (Essay Writing, Précis Writing, Letter and
             Report Writing, Paragraph Writing, Comprehension and Summary, and every
             descendant) goes only to descriptive sections; every other topic only to
             non-descriptive sections. Descriptive = the server's is_descriptive(answer_mode);
             "mixed" counts as non-descriptive. Labels are never matched.
  section    within a phase: a section whose PRIMARY subject is the topic's subject first,
             then lowest sort_order, then section id.
  order      per topic the further-phase rows are created first and the existing row is
             placed last, so a failed create leaves the existing row in scope for a re-run.
  rows       the existing row is placed in place on the EARLIEST candidate phase
             (lowest phase_order, then phase id). Each further candidate phase gets a NEW
             row: CMS create → reviewed → notes → locked, grading fields copied from the
             existing row, source_basis unchanged, review notes REVIEW_NOTES. A phase that
             already holds a row for (exam, phase, topic) is skipped (a row this script
             created and left short of locked is resumed).
  unplaced   no candidate on any phase → row unchanged, reported with subject and reason.

Usage (PowerShell, after `. D:\\GovtExamAgent\\Set-CcpToken.ps1; Set-CcpToken`):

  python scripts/cov_resect_1.py                    # dry run (default): writes the plan
  python scripts/cov_resect_1.py --live --workers 8 # applies the plan last written by a dry run

--live refuses unless the plan rebuilt from live data has the same sha256 as the
latest dry run's plan file. Runbook: docs/runbooks/cov-resect-1-coverage-placement.md
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

TICKET = "COV-RESECT-1"
REVIEW_NOTES = "COV-RESECT-1 R1 2026-12-12"
DEFAULT_BASE = "https://ccp-api-demo.onrender.com"
DEFAULT_OUT = "cov_resect_1_out"
EXAM_SLUGS = (
    "sebi-grade-a",
    "national-nabard-grade-a",
    "ifsca-grade-a",
    "rbi-grade-b",
    "pfrda-grade-a",
    "national-ssc-combined-graduate-level-cgl",
)
# english-language topics whose whole subtree is descriptive writing (W1).
DESCRIPTIVE_ROOTS = {
    "792cfe50-ef16-d458-5bfc-0e9cbd9e341f": "Essay Writing",
    "ae3e8c47-44c6-6d97-d051-e2e45bba3a96": "Précis Writing",
    "67cf777c-c7b2-2f03-13c6-44a679ea490b": "Letter and Report Writing",
    "2662f5b7-1455-6b3d-e1d5-981f733db457": "Paragraph Writing",
    "f1765d54-19fb-56ca-de58-00a1f4fc4f41": "Comprehension and Summary",
}
# Grading fields copied onto a new row (the CMS create accepts each).
GRADING_FIELDS = ("coverage_depth", "expected_difficulty", "exam_priority_score",
                  "is_high_yield", "confidence_score")
COVERAGE_STATUSES = ("draft", "pending_review", "reviewed", "locked", "rejected")

CMS = "/api/admin/exam-intelligence-cms"
EI = "/api/admin/exam-intelligence"


class Stop(Exception):
    """A precondition failed: print the reason and exit without writing."""


# ── HTTP ──────────────────────────────────────────────────────────────────


class Api:
    def __init__(self, base: str, token: str, timeout: float = 90.0) -> None:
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

    def wake(self, attempts: int = 12, pause: float = 10.0, log=print) -> None:
        """Render cold start: poll /api/health until it answers."""
        for i in range(1, attempts + 1):
            try:
                self.get("/api/health")
                return
            except Exception as exc:  # noqa: BLE001
                log(f"  · waking backend ({i}/{attempts}): {exc}")
                time.sleep(pause)
        raise Stop("backend did not answer /api/health")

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
        """Every page, de-duplicated by id; STOP unless the distinct count
        matches the endpoint's total (re-read once as ``split`` scopes on drift)."""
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
            raise Stop(f"{drift}; split re-read found {len(union)} — paging drifted; re-run")
        return list(union.values())


# ── Data load ─────────────────────────────────────────────────────────────


@dataclass
class ExamData:
    exam: dict
    structure: dict             # GET {EI}/exams/{id}/placement-structure
    coverage: list[dict]        # every coverage row of the exam, any status


@dataclass
class World:
    exams: list[ExamData]
    topics: dict[str, dict]
    subjects: dict[str, dict]


def load_world(api: Api, slugs: tuple[str, ...] = EXAM_SLUGS, log=print) -> World:
    log("· resolving exams")
    by_slug: dict[str, list[dict]] = defaultdict(list)
    for e in api.offset_pages(f"{CMS}/exams"):
        by_slug[e.get("slug")].append(e)
    missing = [s for s in slugs if len(by_slug.get(s, [])) != 1]
    if missing:
        raise Stop(f"exam slug(s) not resolved to exactly one exam: {missing}")
    exams: list[ExamData] = []
    for slug in slugs:
        exam = by_slug[slug][0]
        log(f"· reading structure and coverage for {slug} ({exam['id']})")
        structure = api.get(f"{EI}/exams/{exam['id']}/placement-structure") or {}
        coverage = api.offset_pages(f"{CMS}/exam-topic-coverage", {"exam_id": exam["id"]},
                                    split=[{"reviewer_status": st} for st in COVERAGE_STATUSES], log=log)
        exams.append(ExamData(exam, structure, coverage))
    log("· reading subjects and topics")
    subjects = {s["id"]: s for s in api.offset_pages(f"{CMS}/subjects")}
    topics = {t["id"]: t for t in api.offset_pages(f"{CMS}/topics",
                                                     split=[{"subject_id": sid} for sid in subjects], log=log)}
    return World(exams, topics, subjects)


# ── Planning (pure) ───────────────────────────────────────────────────────


@dataclass
class Action:
    """One planned step set for one (exam, topic, phase)."""
    kind: str                  # place | create | resume | done | skip_exists | unplaced
    exam_slug: str
    exam_id: str
    topic_id: str
    source: dict               # the scoped (existing) coverage row
    phase: dict | None = None
    section: dict | None = None
    target: dict | None = None  # existing row on the phase (resume / skip_exists)
    steps: list[str] = field(default_factory=list)
    reason: str = ""

    def key(self) -> dict:
        return {
            "kind": self.kind, "exam_id": self.exam_id, "topic_id": self.topic_id,
            "coverage_id": self.source.get("id"),
            "phase_id": (self.phase or {}).get("id"), "section_id": (self.section or {}).get("section_id"),
            "target_id": (self.target or {}).get("id"), "steps": self.steps, "reason": self.reason,
        }


@dataclass
class ExamPlan:
    exam: dict
    cycle: dict | None
    actions: list[Action]


@dataclass
class Plan:
    exams: list[ExamPlan]

    @property
    def actions(self) -> list[Action]:
        return [a for e in self.exams for a in e.actions]

    def sha256(self) -> str:
        payload = json.dumps([a.key() for a in self.actions], sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode()).hexdigest()


def descriptive_topic_ids(topics: dict[str, dict]) -> set[str]:
    """The five descriptive-writing roots and every descendant."""
    children: dict[str, list[str]] = defaultdict(list)
    for tid, t in topics.items():
        parent = t.get("parent_topic_id")
        if parent:
            children[str(parent)].append(str(tid))
    out: set[str] = set()
    stack = list(DESCRIPTIVE_ROOTS)
    while stack:
        cur = stack.pop()
        if cur in out:
            continue
        out.add(cur)
        stack.extend(children.get(cur, []))
    return out


def _order(value: Any) -> int:
    return value if isinstance(value, int) else 0


def choose_section(sections: list[dict], subject_id: str, descriptive: bool) -> dict | None:
    """W1 within one phase: matching mode, subject mapped (primary or secondary);
    primary-subject section first, then sort_order, then section id."""
    candidates = [
        s for s in sections
        if subject_id in [str(x) for x in (s.get("subject_ids") or [])]
        and bool(s.get("is_descriptive")) == descriptive
    ]
    if not candidates:
        return None
    return min(candidates, key=lambda s: (
        0 if str(s.get("primary_subject_id")) == subject_id else 1,
        _order(s.get("sort_order")),
        str(s.get("section_id")),
    ))


def _unplaced_reason(phases: list[dict], subject_id: str, descriptive: bool) -> str:
    mapped = [s for p in phases for s in p.get("sections") or []
              if subject_id in [str(x) for x in (s.get("subject_ids") or [])]]
    if not mapped:
        return "subject is mapped to no section of the current cycle"
    if descriptive:
        return "descriptive topic: the subject is mapped only to non-descriptive sections"
    return "the subject is mapped only to descriptive sections"


def _is_ours(row: dict) -> bool:
    meta = row.get("metadata") if isinstance(row.get("metadata"), dict) else {}
    return meta.get("ticket") == TICKET


_RESUME_STEPS = {
    "locked": [],
    "reviewed": ["notes", "locked"],
    "pending_review": ["reviewed", "notes", "locked"],
    "draft": ["pending_review", "reviewed", "notes", "locked"],
}


def plan_exam(data: ExamData, topics: dict[str, dict], descriptive_ids: set[str]) -> ExamPlan:
    exam = data.exam
    slug = exam.get("slug") or exam["id"]
    cycle = (data.structure or {}).get("current_cycle")
    phases = [p for p in (data.structure or {}).get("phases") or []
              if cycle and p.get("exam_cycle_id") == cycle.get("id")]
    phases.sort(key=lambda p: (_order(p.get("phase_order")), str(p.get("id"))))

    scoped = [c for c in data.coverage
              if c.get("exam_id") == exam["id"] and c.get("reviewer_status") == "locked"
              and not c.get("section_id")]
    per_topic = Counter(c.get("topic_id") for c in scoped)
    dupes = sorted(t for t, n in per_topic.items() if n > 1)
    if dupes:
        raise Stop(f"{slug}: {len(dupes)} topic(s) hold more than one locked row with no section "
                   f"(e.g. {dupes[:3]}) — resolve in the CMS first")

    by_phase_topic: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for c in data.coverage:
        if c.get("exam_phase_id"):
            by_phase_topic[(str(c["exam_phase_id"]), str(c.get("topic_id")))].append(c)

    actions: list[Action] = []
    for row in sorted(scoped, key=lambda c: (str(c.get("topic_id")), str(c.get("id")))):
        tid = str(row.get("topic_id"))
        base = dict(exam_slug=slug, exam_id=exam["id"], topic_id=tid, source=row)
        topic = topics.get(tid)
        if cycle is None:
            actions.append(Action("unplaced", **base, reason="exam has no current cycle"))
            continue
        if topic is None or not topic.get("subject_id"):
            actions.append(Action("unplaced", **base, reason="topic not found or has no subject"))
            continue
        subject_id = str(topic["subject_id"])
        descriptive = tid in descriptive_ids
        targets = [(p, s) for p in phases
                   if (s := choose_section(p.get("sections") or [], subject_id, descriptive))]
        if not targets:
            actions.append(Action("unplaced", **base, reason=_unplaced_reason(phases, subject_id, descriptive)))
            continue
        first_phase, first_section = targets[0]
        clash = [c for c in by_phase_topic.get((str(first_phase["id"]), tid), []) if c.get("id") != row.get("id")]
        if clash:
            actions.append(Action("unplaced", **base, phase=first_phase, section=first_section, target=clash[0],
                                  reason=f"row {clash[0].get('id')} already holds this topic on the earliest phase"))
        else:
            actions.append(Action("place", **base, phase=first_phase, section=first_section, steps=["place"]))
        for phase, section in targets[1:]:
            held = by_phase_topic.get((str(phase["id"]), tid), [])
            if not held:
                actions.append(Action("create", **base, phase=phase, section=section,
                                      steps=["create", "reviewed", "notes", "locked"]))
                continue
            row_on_phase = held[0]
            steps = _RESUME_STEPS.get(row_on_phase.get("reviewer_status"))
            if _is_ours(row_on_phase) and steps is not None:
                actions.append(Action("resume" if steps else "done", **base, phase=phase, section=section,
                                      target=row_on_phase, steps=steps))
            else:
                actions.append(Action("skip_exists", **base, phase=phase, section=section, target=row_on_phase,
                                      reason=f"row {row_on_phase.get('id')} [{row_on_phase.get('reviewer_status')}]"
                                             " already exists for (exam, phase, topic)"))
    return ExamPlan(exam, cycle, actions)


def build_plan(world: World) -> Plan:
    descriptive_ids = descriptive_topic_ids(world.topics)
    return Plan([plan_exam(d, world.topics, descriptive_ids) for d in world.exams])


# ── Output ────────────────────────────────────────────────────────────────


def _label(a: Action) -> str:
    return f"{(a.phase or {}).get('phase_name') or '?'} · {(a.section or {}).get('section_label') or '?'}"


def _subject_name(world: World, topic_id: str) -> str:
    t = world.topics.get(topic_id) or {}
    return (world.subjects.get(t.get("subject_id") or "") or {}).get("name") or t.get("subject_id") or "?"


def plan_lines(plan: Plan, world: World) -> list[str]:
    out = [f"COV-RESECT-1 plan — sha256 {plan.sha256()}"]
    for ep in plan.exams:
        cyc = ep.cycle or {}
        kinds = Counter(a.kind for a in ep.actions)
        out.append(f"\n{ep.exam.get('slug')} ({ep.exam['id']})")
        out.append(f"  current cycle  {cyc.get('id')}  year={cyc.get('year')}  status={cyc.get('status')}")
        out.append(f"  rows in scope (locked, no section): {sum(1 for a in ep.actions if a.kind in ('place', 'unplaced'))}")
        out.append(f"  placed in place: {kinds['place']}   to create: {kinds['create']}   "
                   f"to resume: {kinds['resume']}   already done: {kinds['done']}   "
                   f"skipped (row exists): {kinds['skip_exists']}   unplaced: {kinds['unplaced']}")
        for kind, title in (("place", "placed in place"), ("create", "rows to create"), ("resume", "rows to resume")):
            counts = Counter(_label(a) for a in ep.actions if a.kind == kind)
            if counts:
                out.append(f"  {title} per phase · section:")
                for label, n in sorted(counts.items()):
                    out.append(f"    {n:>5}  {label}")
        unplaced = [a for a in ep.actions if a.kind == "unplaced"]
        if unplaced:
            out.append("  UNPLACED by subject:")
            groups = Counter((_subject_name(world, a.topic_id), a.reason) for a in unplaced)
            for (subject, reason), n in sorted(groups.items()):
                out.append(f"    {n:>5}  {subject} — {reason}")
    return out


CSV_COLUMNS = ("exam_slug", "action", "coverage_id", "source_coverage_id", "topic_id", "topic_name",
               "subject", "phase", "section", "steps", "reason")


def write_outputs(plan: Plan, world: World, out_dir: Path) -> tuple[Path, Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    plan_path, csv_path, txt_path = out_dir / "plan.json", out_dir / "plan.csv", out_dir / "plan.txt"
    plan_path.write_text(json.dumps({"ticket": TICKET, "sha256": plan.sha256(),
                                     "actions": [a.key() for a in plan.actions]}, indent=1, sort_keys=True))
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=CSV_COLUMNS)
        w.writeheader()
        for a in plan.actions:
            topic = world.topics.get(a.topic_id) or {}
            w.writerow({
                "exam_slug": a.exam_slug, "action": a.kind,
                "coverage_id": (a.target or {}).get("id") if a.kind in ("resume", "done", "skip_exists") else (
                    "" if a.kind == "create" else a.source.get("id")),
                "source_coverage_id": a.source.get("id"),
                "topic_id": a.topic_id, "topic_name": topic.get("name") or "",
                "subject": _subject_name(world, a.topic_id),
                "phase": (a.phase or {}).get("phase_name") or "",
                "section": (a.section or {}).get("section_label") or "",
                "steps": " → ".join(a.steps), "reason": a.reason,
            })
    txt_path.write_text("\n".join(plan_lines(plan, world)) + "\n", encoding="utf-8")
    return plan_path, csv_path, txt_path


# ── Apply ─────────────────────────────────────────────────────────────────


def _review(api: Api, row_id: str, status: str) -> None:
    api.patch(f"{EI}/topic-coverage/{row_id}/review", {"reviewer_status": status})


def _notes(api: Api, row_id: str) -> None:
    api.patch(f"{EI}/topic-coverage/{row_id}", {"review_notes": REVIEW_NOTES})


def apply_action(api: Api, a: Action) -> str:
    if a.kind == "place":
        res = api.patch(f"{EI}/topic-coverage/{a.source['id']}",
                        {"phase_id": a.phase["id"], "section_id": a.section["section_id"]}) or {}
        if res.get("section_id") != a.section["section_id"] or res.get("reviewer_status") != "locked":
            raise RuntimeError(f"place {a.source['id']} returned {res}")
        return a.source["id"]
    row_id = (a.target or {}).get("id")
    for step in a.steps:
        if step == "create":
            payload = {
                "exam_id": a.exam_id,
                "exam_phase_id": a.phase["id"],
                "section_id": a.section["section_id"],
                "topic_id": a.topic_id,
                "source_basis": a.source.get("source_basis"),
                "metadata": {"ticket": TICKET, "source_coverage_id": a.source.get("id")},
                **{f: a.source.get(f) for f in GRADING_FIELDS if a.source.get(f) is not None},
            }
            res = api.post(f"{CMS}/exam-topic-coverage",
                           {"reason": f"{TICKET} R1: coverage on a further phase of the current cycle",
                            "payload": payload}) or {}
            row = res.get("row") or {}
            row_id = row.get("id")
            if not row_id or row.get("section_id") != a.section["section_id"]:
                raise RuntimeError(f"create for topic {a.topic_id} returned no id / wrong section: {row}")
        elif step == "notes":
            _notes(api, row_id)
        else:
            _review(api, row_id, step)
    return row_id


@dataclass
class Tally:
    done: Counter = field(default_factory=Counter)
    failed: list[tuple[Action, str]] = field(default_factory=list)


def apply_plan(api: Api, plan: Plan, workers: int = 4, log=print) -> Tally:
    tally = Tally()
    todo = [a for a in plan.actions if a.kind in ("place", "create", "resume") and a.steps]
    # One topic's actions run in order (place before create); topics run in parallel.
    by_topic: dict[tuple[str, str], list[Action]] = defaultdict(list)
    for a in todo:
        by_topic[(a.exam_id, a.topic_id)].append(a)

    def run(group: list[Action]) -> None:
        # Creates first, the in-place move last: if a create fails the existing
        # row stays unplaced, so the next dry run plans this topic again.
        failed = False
        for a in sorted(group, key=lambda a: a.kind == "place"):
            if a.kind == "place" and failed:
                tally.failed.append((a, "not placed: a create for this topic failed"))
                continue
            try:
                apply_action(api, a)
                tally.done[a.kind] += 1
            except Exception as exc:  # noqa: BLE001
                failed = True
                tally.failed.append((a, str(exc)))
                log(f"  ✗ {a.exam_slug} {a.topic_id} {a.kind} {_label(a)}: {exc}")

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        list(pool.map(run, by_topic.values()))
    return tally


# ── Main ──────────────────────────────────────────────────────────────────


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--live", action="store_true", help="apply the plan (default: dry run)")
    ap.add_argument("--base", default=os.environ.get("CCP_API_BASE") or DEFAULT_BASE)
    ap.add_argument("--out-dir", default=DEFAULT_OUT, help="where plan.json / plan.csv / plan.txt go")
    ap.add_argument("--workers", type=int, default=4, help="topics applied in parallel (--live)")
    args = ap.parse_args(argv)

    token = os.environ.get("CCP_ADMIN_JWT")
    if not token:
        print("CCP_ADMIN_JWT is not set — run Set-CcpToken first.", file=sys.stderr)
        return 2
    api = Api(args.base, token)
    out_dir = Path(args.out_dir)
    try:
        api.wake()
        world = load_world(api)
        plan = build_plan(world)
    except Stop as exc:
        print(f"\nSTOP: {exc}", file=sys.stderr)
        return 3
    print("\n".join(plan_lines(plan, world)))

    if not args.live:
        paths = write_outputs(plan, world, out_dir)
        print(f"\nDry run — nothing written to the backend. Plan: {', '.join(str(p) for p in paths)}")
        print("Review plan.txt / plan.csv, then re-run with --live.")
        return 0

    plan_file = out_dir / "plan.json"
    if not plan_file.exists():
        print(f"\nSTOP: no dry-run plan at {plan_file} — run a dry run first.", file=sys.stderr)
        return 3
    reviewed_sha = json.loads(plan_file.read_text()).get("sha256")
    if reviewed_sha != plan.sha256():
        print(f"\nSTOP: the live plan (sha256 {plan.sha256()}) differs from the latest dry run "
              f"({reviewed_sha}) — run a dry run again and review it.", file=sys.stderr)
        return 3

    print(f"\nApplying plan {plan.sha256()} with {args.workers} worker(s) …")
    tally = apply_plan(api, plan, workers=args.workers)
    print(f"\nDone: placed {tally.done['place']}, created {tally.done['create']}, "
          f"resumed {tally.done['resume']}, failed {len(tally.failed)}")
    after = build_plan(load_world(api, log=lambda *_: None))
    left = Counter(a.kind for a in after.actions)
    print(f"Re-read: still to place {left['place']}, to create {left['create']}, to resume {left['resume']}, "
          f"unplaced {left['unplaced']}")
    return 0 if not tally.failed and not (left["place"] or left["create"] or left["resume"]) else 4


if __name__ == "__main__":
    sys.exit(main())
