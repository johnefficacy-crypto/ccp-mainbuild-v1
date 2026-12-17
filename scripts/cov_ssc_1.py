#!/usr/bin/env python3
"""COV-SSC-1 — topic-level syllabus coverage for the SSC family on their papers.

Operator script. Talks to the deployed backend's admin API only — no SQL, no
service key, no direct database read. It reuses ``scripts/cov_resect_1.py``
(HTTP client, paging, world load, W1 section choice) and writes through the
same endpoints:

  create   POST  /api/admin/exam-intelligence-cms/exam-topic-coverage      (lands at pending_review)
  status   PATCH /api/admin/exam-intelligence/topic-coverage/{id}/review   (reviewed, locked, rejected)
  notes    PATCH /api/admin/exam-intelligence/topic-coverage/{id}          (review_notes)

Topic lists: ``workbench/catalogs/cov_ssc_1_topics.json`` (per exam, subject
slug -> exact live topic names). Each name resolves by (subject slug, exact
name, parent_topic_id IS NULL); any miss, duplicate or inactive match STOPs.

Rules (COV-SSC-1 locked decisions, 2026-12-13):

  cycle      the exam's current cycle (work_queue.select_current_cycle, read from
             GET {EI}/exams/{id}/placement-structure). No current cycle, or no
             section on any of its phases -> every listed topic is UNPLACED.
  R1         a topic gets one locked row per phase of the current cycle that has a
             section mapping its subject; section = W1 within the phase (primary-subject
             section, then sort_order, then id; objective sections only).
             No candidate -> UNPLACED, nothing created.
  rows       CMS create (exam_id, exam_phase_id, section_id, topic_id,
             source_basis official_syllabus, metadata.ticket) -> reviewed -> notes -> locked.
             exam_cycle_id is not written (as COV-RESECT-1).
  existing   any row already on (exam, phase, topic) -> skipped (a row of this ticket short
             of locked is resumed). A rejected row is never resurrected.
  CGL        after the creates, every LOCKED CGL row on a microtopic is rejected when its
             top-level topic now has a locked row on the SAME phase ("superseded"), or when
             that topic belongs to a listed subject but is in no CGL list ("excluded", e.g.
             Puzzles, Seating Arrangement, Inequalities, Workplace and Interpersonal
             Communication). Any other microtopic row STOPs the plan and is listed.

Usage (PowerShell, after `. D:\\GovtExamAgent\\Set-CcpToken.ps1; Set-CcpToken`):

  python scripts/cov_ssc_1.py                    # dry run (default): writes the plan
  python scripts/cov_ssc_1.py --live --workers 8 # applies the plan last written by a dry run

--live refuses unless the plan rebuilt from live data has the same sha256 as the
latest dry run's plan file.

Other batches (COV-WAVES-1) pass their own data file with --data (alias of
--topics) and their own --out-dir. The file's "ticket" (default COV-SSC-1) is
written to metadata.ticket and decides which rows a re-run resumes; "reason" is
the create's audit reason. A topic under cov_resect_1.DESCRIPTIVE_ROOTS is
placed only on descriptive sections (W1); every other topic only on objective
ones. The SSC default file lists no descriptive topic, so its plan is unchanged. Runbook: docs/runbooks/cov-ssc-1-ssc-coverage.md

Rule values (COV-BANK-1). A subject's value (or a topic_sets entry) may be an object
instead of a list; it is expanded against LIVE top-level topics before resolution:

  {"names": [...],               exact names, resolved as a list is
   "all_top_level": true,        every active top-level topic of the subject
   "name_contains": ["Static"],  every active top-level topic whose name contains one of these
   "except": [...],              dropped from the rule-derived names; each must exist live
   "exclude_descriptive": true}  rule-derived names under DESCRIPTIVE_ROOTS dropped

A rule that yields no topic, or an "except" name with no live top-level topic, STOPs.
Optional top-level "metadata_source" is written to metadata.source on each create.
List and set-name values behave exactly as before.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cov_resect_1 as cr  # noqa: E402  (shared client, paging, world load, W1 section choice)

TICKET = "COV-SSC-1"
DEFAULT_BASE = "https://ccp-api-demo.onrender.com"
DEFAULT_OUT = "cov_ssc_1_out"
DEFAULT_TOPICS = Path(__file__).resolve().parents[1] / "workbench" / "catalogs" / "cov_ssc_1_topics.json"
SOURCE_BASIS = "official_syllabus"
CREATE_REASON = f"{TICKET}: SSC syllabus coverage on the paper's section"

Api = cr.Api
Stop = cr.Stop
CMS, EI = cr.CMS, cr.EI

_RESUME_STEPS = {
    "locked": [],
    "reviewed": ["notes", "locked"],
    "pending_review": ["reviewed", "notes", "locked"],
    "draft": ["pending_review", "reviewed", "notes", "locked"],
}
CREATE_STEPS = ["create", "reviewed", "notes", "locked"]
REJECT_STEPS = ["notes", "rejected"]


# ── Catalogue ─────────────────────────────────────────────────────────────


@dataclass
class ExamSpec:
    slug: str
    label: str
    topics: dict[str, list[str]]          # subject slug -> topic names
    reject_microtopics: bool = False
    rules: dict[str, dict] = field(default_factory=dict)   # subject slug -> rule (expanded live)


@dataclass
class Catalogue:
    review_notes: str
    reject_notes: dict[str, str]
    subjects: dict[str, str | None]       # subject slug -> expected id (None: not checked)
    exams: list[ExamSpec]
    ticket: str = TICKET                  # metadata.ticket of the rows this file creates
    reason: str = CREATE_REASON           # audit reason of every create
    metadata_source: str | None = None    # metadata.source of every create (None: not written)


RULE_KEYS = {"names", "all_top_level", "name_contains", "except", "exclude_descriptive"}


def _check_rule(where: str, rule: dict) -> dict:
    unknown = set(rule) - RULE_KEYS
    if unknown:
        raise Stop(f"{where}: unknown rule key(s) {sorted(unknown)}")
    for key in ("names", "name_contains", "except"):
        val = rule.get(key, [])
        if not isinstance(val, list) or not all(isinstance(x, str) and x for x in val):
            raise Stop(f"{where}: rule {key!r} must be a list of names")
        if len(set(val)) != len(val):
            raise Stop(f"{where}: duplicate name in rule {key!r}")
    if not (rule.get("names") or rule.get("all_top_level") or rule.get("name_contains")):
        raise Stop(f"{where}: rule selects nothing (give names, all_top_level or name_contains)")
    return dict(rule)


def load_catalogue(path: Path = DEFAULT_TOPICS) -> Catalogue:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    sets = raw.get("topic_sets") or {}
    exams = []
    for e in raw["exams"]:
        topics: dict[str, list[str]] = {}
        rules: dict[str, dict] = {}
        for subject, names in e["topics"].items():
            if isinstance(names, str):
                if names not in sets:
                    raise Stop(f"{e['slug']}: unknown topic set {names!r}")
                names = sets[names]
            if subject not in raw["subjects"]:
                raise Stop(f"{e['slug']}: subject {subject!r} is not declared under 'subjects'")
            if isinstance(names, dict):
                rules[subject] = _check_rule(f"{e['slug']} › {subject}", names)
                topics[subject] = list(names.get("names") or [])   # rule-derived names added live
                continue
            if len(set(names)) != len(names):
                raise Stop(f"{e['slug']}: duplicate topic name in {subject}")
            topics[subject] = list(names)
        exams.append(ExamSpec(e["slug"], e.get("label") or e["slug"], topics,
                              bool(e.get("reject_superseded_microtopics")), rules))
    ticket = raw.get("ticket") or TICKET
    reason = CREATE_REASON if ticket == TICKET else (raw.get("reason") or f"{ticket}: syllabus coverage")
    return Catalogue(raw["review_notes"], raw.get("reject_notes") or {}, raw["subjects"], exams, ticket, reason,
                     raw.get("metadata_source") or None)


def expand_rules(cat: Catalogue, topics: dict[str, dict], subj: dict[str, dict]) -> list[str]:
    """Expand every exam's rule values into concrete names on spec.topics (idempotent:
    always rebuilt from the rule). Returns the problems found; resolution STOPs on them."""
    problems: list[str] = []
    descriptive_ids = cr.descriptive_topic_ids(topics)
    for spec in cat.exams:
        for slug, rule in spec.rules.items():
            if slug not in subj:
                continue
            sid = str(subj[slug]["id"])
            roots = sorted((t for t in topics.values()
                            if not t.get("parent_topic_id") and str(t.get("subject_id")) == sid),
                           key=lambda t: (str(t.get("name")), str(t.get("id"))))
            live_names = {t.get("name") for t in roots}
            where = f"{spec.slug} › {slug}"
            for name in rule.get("except") or []:
                if name not in live_names:
                    problems.append(f"{where}: except {name!r} has no live top-level topic")
            contains = rule.get("name_contains") or []
            derived: list[str] = []
            for t in roots:
                if t.get("is_active") is False:
                    continue
                name = t.get("name")
                if not (rule.get("all_top_level") or any(c in name for c in contains)):
                    continue
                if name in (rule.get("except") or []):
                    continue
                if rule.get("exclude_descriptive") and str(t["id"]) in descriptive_ids:
                    continue
                if name not in derived:
                    derived.append(name)
            if (rule.get("all_top_level") or contains) and not derived:
                problems.append(f"{where}: rule yields no live top-level topic")
            names = list(rule.get("names") or [])
            spec.topics[slug] = names + [n for n in derived if n not in names]
    return problems


def resolve_topics(cat: Catalogue, topics: dict[str, dict], subjects: dict[str, dict]
                   ) -> tuple[dict[str, dict], dict[tuple[str, str], dict]]:
    """(subject slug -> live subject, (subject slug, name) -> live topic). STOP on any miss,
    duplicate, inactive match or expected-id mismatch, listing every problem at once."""
    problems: list[str] = []
    by_slug: dict[str, list[dict]] = defaultdict(list)
    for s in subjects.values():
        by_slug[str(s.get("slug") or "")].append(s)
    subj: dict[str, dict] = {}
    for slug, expected in cat.subjects.items():
        rows = by_slug.get(slug, [])
        if len(rows) != 1:
            problems.append(f"subject {slug!r}: {len(rows)} live match(es)")
            continue
        if expected and str(rows[0]["id"]) != expected:
            problems.append(f"subject {slug!r}: live id {rows[0]['id']} is not the expected {expected}")
            continue
        subj[slug] = rows[0]
    problems += expand_rules(cat, topics, subj)
    roots: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for t in topics.values():
        if not t.get("parent_topic_id"):
            roots[(str(t.get("subject_id")), t.get("name"))].append(t)
    resolved: dict[tuple[str, str], dict] = {}
    wanted = sorted({(s, n) for e in cat.exams for s, names in e.topics.items() for n in names})
    for slug, name in wanted:
        if slug not in subj:
            continue
        rows = roots.get((str(subj[slug]["id"]), name), [])
        if not rows:
            problems.append(f"topic {slug} › {name!r}: no live top-level topic")
        elif len(rows) > 1:
            problems.append(f"topic {slug} › {name!r}: {len(rows)} live top-level topics "
                            f"({', '.join(str(r['id']) for r in rows)})")
        elif rows[0].get("is_active") is False:
            problems.append(f"topic {slug} › {name!r}: live topic {rows[0]['id']} is inactive")
        else:
            resolved[(slug, name)] = rows[0]
    if problems:
        raise Stop("topic resolution failed:\n  " + "\n  ".join(problems))
    return subj, resolved


# ── Planning (pure) ───────────────────────────────────────────────────────


@dataclass
class Action:
    kind: str           # create | resume | done | skip_exists | unplaced | reject | rejected_done
    exam_slug: str
    exam_id: str
    topic_id: str
    subject: str = ""
    phase: dict | None = None
    section: dict | None = None
    target: dict | None = None
    parent_id: str | None = None      # reject: the top-level topic the microtopic sits under
    steps: list[str] = field(default_factory=list)
    reason: str = ""

    def key(self) -> dict:
        return {
            "kind": self.kind, "exam_id": self.exam_id, "topic_id": self.topic_id,
            "phase_id": (self.phase or {}).get("id"), "section_id": (self.section or {}).get("section_id"),
            "target_id": (self.target or {}).get("id"), "parent_id": self.parent_id,
            "steps": self.steps, "reason": self.reason,
        }


@dataclass
class ExamPlan:
    spec: ExamSpec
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


def _is_ours(row: dict, ticket: str = TICKET) -> bool:
    meta = row.get("metadata") if isinstance(row.get("metadata"), dict) else {}
    return meta.get("ticket") == ticket


def current_phases(structure: dict) -> tuple[dict | None, list[dict]]:
    cycle = (structure or {}).get("current_cycle")
    phases = [p for p in (structure or {}).get("phases") or []
              if cycle and p.get("exam_cycle_id") == cycle.get("id")]
    phases.sort(key=lambda p: (cr._order(p.get("phase_order")), str(p.get("id"))))
    return cycle, phases


def _root(topic_id: str, topics: dict[str, dict]) -> dict | None:
    seen: set[str] = set()
    cur = topics.get(topic_id)
    while cur is not None and cur.get("parent_topic_id"):
        if cur["id"] in seen:
            return None
        seen.add(cur["id"])
        cur = topics.get(str(cur["parent_topic_id"]))
    return cur


def plan_exam(spec: ExamSpec, data: cr.ExamData, subj: dict[str, dict],
              resolved: dict[tuple[str, str], dict], topics: dict[str, dict],
              cat: Catalogue) -> ExamPlan:
    exam = data.exam
    base = dict(exam_slug=spec.slug, exam_id=exam["id"])
    cycle, phases = current_phases(data.structure)
    has_sections = any(p.get("sections") for p in phases)
    # W1: a descriptive-writing topic (cov_resect_1.DESCRIPTIVE_ROOTS and descendants) goes only to
    # descriptive sections, every other topic only to objective ones.
    descriptive_ids = cr.descriptive_topic_ids(topics)

    by_phase_topic: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for c in data.coverage:
        if c.get("exam_phase_id"):
            by_phase_topic[(str(c["exam_phase_id"]), str(c.get("topic_id")))].append(c)

    actions: list[Action] = []
    covered: set[tuple[str, str]] = set()       # (phase, topic) locked after this plan runs
    for slug, names in spec.topics.items():
        subject_id = str(subj[slug]["id"])
        for name in names:
            topic = resolved[(slug, name)]
            tid = str(topic["id"])
            t_base = dict(base, topic_id=tid, subject=slug)
            if cycle is None:
                actions.append(Action("unplaced", **t_base, reason="exam has no current cycle"))
                continue
            if not has_sections:
                actions.append(Action("unplaced", **t_base, reason="current cycle has no sections"))
                continue
            descriptive = tid in descriptive_ids
            targets = [(p, s) for p in phases
                       if (s := cr.choose_section(p.get("sections") or [], subject_id, descriptive))]
            if not targets:
                kind = "descriptive" if descriptive else "objective"
                actions.append(Action("unplaced", **t_base,
                                      reason=f"subject is mapped to no {kind} section of the current cycle"))
                continue
            for phase, section in targets:
                held = by_phase_topic.get((str(phase["id"]), tid), [])
                if not held:
                    actions.append(Action("create", **t_base, phase=phase, section=section, steps=list(CREATE_STEPS)))
                    covered.add((str(phase["id"]), tid))
                    continue
                locked = [r for r in held if r.get("reviewer_status") == "locked"]
                row = locked[0] if locked else held[0]
                steps = _RESUME_STEPS.get(row.get("reviewer_status"))
                if _is_ours(row, cat.ticket) and steps is not None:
                    actions.append(Action("resume" if steps else "done", **t_base, phase=phase, section=section,
                                          target=row, steps=steps))
                    covered.add((str(phase["id"]), tid))
                    continue
                note = ""
                if row.get("section_id") != section["section_id"]:
                    note = f" on section {row.get('section_id')} (W1 picks {section['section_id']})"
                actions.append(Action("skip_exists", **t_base, phase=phase, section=section, target=row,
                                      reason=f"row {row.get('id')} [{row.get('reviewer_status')}] already holds "
                                             f"(exam, phase, topic){note}"))
                if row.get("reviewer_status") == "locked":
                    covered.add((str(phase["id"]), tid))

    if spec.reject_microtopics:
        actions += plan_rejects(spec, data, subj, resolved, topics, cat, covered)
    return ExamPlan(spec, exam, cycle, actions)


def plan_rejects(spec: ExamSpec, data: cr.ExamData, subj: dict[str, dict],
                 resolved: dict[tuple[str, str], dict], topics: dict[str, dict], cat: Catalogue,
                 covered: set[tuple[str, str]]) -> list[Action]:
    """The CGL microtopic rows: superseded (parent locked on the same phase) or excluded
    (parent in a listed subject but in no list) -> reject; anything else STOPs."""
    listed = {str(resolved[(s, n)]["id"]) for s, names in spec.topics.items() for n in names}
    subject_ids = {str(s["id"]): slug for slug, s in subj.items()}
    out: list[Action] = []
    undecided: list[str] = []
    for row in sorted(data.coverage, key=lambda c: str(c.get("id"))):
        topic = topics.get(str(row.get("topic_id")))
        status = row.get("reviewer_status")
        if topic is None:
            if status == "locked":
                undecided.append(f"row {row.get('id')}: topic {row.get('topic_id')} not found")
            continue
        if not topic.get("parent_topic_id"):
            continue                                       # topic-level row: not a microtopic row
        notes = row.get("review_notes") or ""
        if status == "rejected" and notes in cat.reject_notes.values():
            out.append(Action("rejected_done", spec.slug, data.exam["id"], str(topic["id"]), target=row,
                              reason="already rejected by this ticket"))
            continue
        if status != "locked":
            continue
        root = _root(str(topic["id"]), topics)
        phase_id = str(row.get("exam_phase_id") or "")
        desc = (f"row {row.get('id')} ({topic.get('name')!r} under "
                f"{(root or {}).get('name')!r}, phase {phase_id or 'none'})")
        if root is None:
            undecided.append(f"{desc}: parent chain does not reach a top-level topic")
            continue
        rid = str(root["id"])
        base = dict(exam_slug=spec.slug, exam_id=data.exam["id"], topic_id=str(topic["id"]),
                    subject=subject_ids.get(str(root.get("subject_id")), str(root.get("subject_id"))),
                    target=row, parent_id=rid, steps=list(REJECT_STEPS))
        phase = {"id": phase_id} if phase_id else None
        if rid in listed:
            if phase_id and (phase_id, rid) in covered:
                out.append(Action("reject", **base, phase=phase, reason="superseded"))
            else:
                undecided.append(f"{desc}: parent is covered but has no locked topic row on this phase")
        elif str(root.get("subject_id")) in subject_ids:
            out.append(Action("reject", **base, phase=phase, reason="excluded"))
        else:
            undecided.append(f"{desc}: parent subject {root.get('subject_id')} is not an SSC subject of this batch")
    if undecided:
        raise Stop(f"{spec.slug}: {len(undecided)} microtopic row(s) are neither superseded nor excluded — "
                   "decide in the CMS first:\n  " + "\n  ".join(undecided))
    return out


def build_plan(world: cr.World, cat: Catalogue) -> Plan:
    subj, resolved = resolve_topics(cat, world.topics, world.subjects)
    by_slug = {d.exam.get("slug"): d for d in world.exams}
    return Plan([plan_exam(spec, by_slug[spec.slug], subj, resolved, world.topics, cat) for spec in cat.exams])


def load_world(api: Api, cat: Catalogue, log=print) -> cr.World:
    return cr.load_world(api, slugs=tuple(e.slug for e in cat.exams), log=log)


# ── Output ────────────────────────────────────────────────────────────────


def _label(a: Action) -> str:
    return f"{(a.phase or {}).get('phase_name') or (a.phase or {}).get('id') or '?'} · " \
           f"{(a.section or {}).get('section_label') or '?'}"


def _name(world: cr.World, topic_id: str | None) -> str:
    return (world.topics.get(topic_id or "") or {}).get("name") or (topic_id or "")


def plan_lines(plan: Plan, world: cr.World, ticket: str = TICKET) -> list[str]:
    out = [f"{ticket} plan — sha256 {plan.sha256()}"]
    totals: Counter = Counter()
    for ep in plan.exams:
        cyc = ep.cycle or {}
        kinds = Counter(a.kind for a in ep.actions)
        totals.update(kinds)
        out.append(f"\n{ep.spec.label} — {ep.exam.get('slug')} ({ep.exam['id']})")
        out.append(f"  current cycle  {cyc.get('id')}  year={cyc.get('year')}  status={cyc.get('status')}")
        out.append(f"  to create: {kinds['create']}   to resume: {kinds['resume']}   already done: {kinds['done']}   "
                   f"skipped (row exists): {kinds['skip_exists']}   unplaced: {kinds['unplaced']}")
        rows = Counter(_label(a) for a in ep.actions if a.kind in ("create", "resume", "done"))
        if rows:
            out.append("  rows of this ticket per phase · section (create + resume + done):")
            for label, n in sorted(rows.items()):
                out.append(f"    {n:>5}  {label}")
        skipped = [a for a in ep.actions if a.kind == "skip_exists"]
        if skipped:
            out.append("  skipped:")
            for a in skipped:
                out.append(f"    {_label(a)}  {_name(world, a.topic_id)} — {a.reason}")
        unplaced = Counter((a.subject, a.reason) for a in ep.actions if a.kind == "unplaced")
        if unplaced:
            out.append("  UNPLACED by subject:")
            for (subject, reason), n in sorted(unplaced.items()):
                out.append(f"    {n:>5}  {subject} — {reason}")
        rejects = [a for a in ep.actions if a.kind == "reject"]
        if rejects or kinds["rejected_done"]:
            out.append(f"  microtopic rows to reject: {len(rejects)}   already rejected: {kinds['rejected_done']}")
            for (reason, parent), n in sorted(Counter((a.reason, _name(world, a.parent_id)) for a in rejects).items()):
                out.append(f"    {n:>5}  {reason:<10} {parent}")
    out.append(f"\nTOTAL  to create {totals['create']}   to resume {totals['resume']}   done {totals['done']}   "
               f"skipped {totals['skip_exists']}   unplaced {totals['unplaced']}   to reject {totals['reject']}")
    return out


CSV_COLUMNS = ("exam_slug", "action", "coverage_id", "topic_id", "topic_name", "subject", "parent_topic",
               "phase_id", "phase", "section_id", "section", "steps", "reason")


def write_outputs(plan: Plan, world: cr.World, out_dir: Path, ticket: str = TICKET) -> tuple[Path, Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    plan_path, csv_path, txt_path = out_dir / "plan.json", out_dir / "plan.csv", out_dir / "plan.txt"
    plan_path.write_text(json.dumps({"ticket": ticket, "sha256": plan.sha256(),
                                     "actions": [a.key() for a in plan.actions]}, indent=1, sort_keys=True))
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=CSV_COLUMNS)
        w.writeheader()
        for a in plan.actions:
            w.writerow({
                "exam_slug": a.exam_slug, "action": a.kind, "coverage_id": (a.target or {}).get("id") or "",
                "topic_id": a.topic_id, "topic_name": _name(world, a.topic_id), "subject": a.subject,
                "parent_topic": _name(world, a.parent_id) if a.parent_id else "",
                "phase_id": (a.phase or {}).get("id") or "", "phase": (a.phase or {}).get("phase_name") or "",
                "section_id": (a.section or {}).get("section_id") or "",
                "section": (a.section or {}).get("section_label") or "",
                "steps": " → ".join(a.steps), "reason": a.reason,
            })
    txt_path.write_text("\n".join(plan_lines(plan, world, ticket)) + "\n", encoding="utf-8")
    return plan_path, csv_path, txt_path


# ── Apply ─────────────────────────────────────────────────────────────────


def apply_create(api: Api, a: Action, review_notes: str, ticket: str = TICKET,
                 reason: str = CREATE_REASON, metadata_source: str | None = None) -> str:
    row_id = (a.target or {}).get("id")
    for step in a.steps:
        if step == "create":
            payload = {
                "exam_id": a.exam_id,
                "exam_phase_id": a.phase["id"],
                "section_id": a.section["section_id"],
                "topic_id": a.topic_id,
                "source_basis": SOURCE_BASIS,
                "metadata": {"ticket": ticket, **({"source": metadata_source} if metadata_source else {})},
            }
            res = api.post(f"{CMS}/exam-topic-coverage", {"reason": reason, "payload": payload}) or {}
            row = res.get("row") or {}
            row_id = row.get("id")
            if not row_id or row.get("section_id") != a.section["section_id"]:
                raise RuntimeError(f"create for topic {a.topic_id} returned no id / wrong section: {row}")
        elif step == "notes":
            api.patch(f"{EI}/topic-coverage/{row_id}", {"review_notes": review_notes})
        else:
            api.patch(f"{EI}/topic-coverage/{row_id}/review", {"reviewer_status": step})
    return row_id


def apply_reject(api: Api, a: Action, notes: str) -> None:
    row_id = a.target["id"]
    api.patch(f"{EI}/topic-coverage/{row_id}", {"review_notes": notes})
    api.patch(f"{EI}/topic-coverage/{row_id}/review", {"reviewer_status": "rejected"})


@dataclass
class Tally:
    done: Counter = field(default_factory=Counter)
    failed: list[tuple[Action, str]] = field(default_factory=list)


def _locked_on_phase(api: Api, exam_id: str) -> set[tuple[str, str]]:
    rows = api.offset_pages(f"{CMS}/exam-topic-coverage", {"exam_id": exam_id, "reviewer_status": "locked"})
    return {(str(r.get("exam_phase_id")), str(r.get("topic_id"))) for r in rows if r.get("exam_phase_id")}


def apply_plan(api: Api, plan: Plan, cat: Catalogue, workers: int = 4, log=print) -> Tally:
    """Creates and resumes first (in parallel); then, per exam, the locked rows are read
    again and a superseded microtopic row is rejected only if its parent's topic row is
    now locked on the same phase. Excluded rows are rejected regardless."""
    tally = Tally()

    def run_create(a: Action) -> None:
        try:
            apply_create(api, a, cat.review_notes, cat.ticket, cat.reason, cat.metadata_source)
            tally.done[a.kind] += 1
        except Exception as exc:  # noqa: BLE001
            tally.failed.append((a, str(exc)))
            log(f"  ✗ {a.exam_slug} {a.topic_id} {a.kind} {_label(a)}: {exc}")

    creates = [a for a in plan.actions if a.kind in ("create", "resume") and a.steps]
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        list(pool.map(run_create, creates))

    rejects = [a for a in plan.actions if a.kind == "reject"]
    locked: dict[str, set[tuple[str, str]]] = {}
    for exam_id in sorted({a.exam_id for a in rejects if a.reason == "superseded"}):
        locked[exam_id] = _locked_on_phase(api, exam_id)

    def run_reject(a: Action) -> None:
        if a.reason == "superseded" and ((a.phase or {}).get("id"), a.parent_id) not in locked.get(a.exam_id, set()):
            tally.failed.append((a, "not rejected: the parent's topic row is not locked on this phase"))
            return
        try:
            apply_reject(api, a, cat.reject_notes[a.reason])
            tally.done["reject"] += 1
        except Exception as exc:  # noqa: BLE001
            tally.failed.append((a, str(exc)))
            log(f"  ✗ {a.exam_slug} reject {a.target.get('id')}: {exc}")

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        list(pool.map(run_reject, rejects))
    return tally


# ── Main ──────────────────────────────────────────────────────────────────


def main(argv: list[str] | None = None, api: Api | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--live", action="store_true", help="apply the plan (default: dry run)")
    ap.add_argument("--base", default=os.environ.get("CCP_API_BASE") or DEFAULT_BASE)
    ap.add_argument("--out-dir", default=DEFAULT_OUT, help="where plan.json / plan.csv / plan.txt go")
    ap.add_argument("--topics", "--data", dest="topics", default=str(DEFAULT_TOPICS),
                    help="the topic-list data file (COV-WAVES-1: workbench/catalogs/cov_waves_1_topics.json)")
    ap.add_argument("--workers", type=int, default=4, help="rows applied in parallel (--live)")
    args = ap.parse_args(argv)

    if api is None:
        token = os.environ.get("CCP_ADMIN_JWT")
        if not token:
            print("CCP_ADMIN_JWT is not set — run Set-CcpToken first.", file=sys.stderr)
            return 2
        api = Api(args.base, token)
    out_dir = Path(args.out_dir)
    try:
        cat = load_catalogue(Path(args.topics))
        api.wake()
        world = load_world(api, cat)
        plan = build_plan(world, cat)
    except Stop as exc:
        print(f"\nSTOP: {exc}", file=sys.stderr)
        return 3
    print("\n".join(plan_lines(plan, world, cat.ticket)))

    if not args.live:
        paths = write_outputs(plan, world, out_dir, cat.ticket)
        print(f"\nDry run — nothing written to the backend. Plan: {', '.join(str(p) for p in paths)}")
        print("Review plan.txt / plan.csv against the runbook's expected shape, then re-run with --live.")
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
    tally = apply_plan(api, plan, cat, workers=args.workers)
    print(f"\nDone: created {tally.done['create']}, resumed {tally.done['resume']}, "
          f"rejected {tally.done['reject']}, failed {len(tally.failed)}")
    for a, err in tally.failed:
        print(f"  ✗ {a.exam_slug} {a.kind} {_name(world, a.topic_id)} {_label(a)}: {err}")
    try:
        after = build_plan(load_world(api, cat, log=lambda *_: None), cat)
    except Stop as exc:
        print(f"\nRe-read STOP: {exc}", file=sys.stderr)
        return 4
    left = Counter(a.kind for a in after.actions)
    print(f"Re-read: still to create {left['create']}, to resume {left['resume']}, to reject {left['reject']}, "
          f"unplaced {left['unplaced']}")
    return 0 if not tally.failed and not (left["create"] or left["resume"] or left["reject"]) else 4


if __name__ == "__main__":
    sys.exit(main())
