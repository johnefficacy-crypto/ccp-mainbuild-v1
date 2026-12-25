"""ROADMAP-01 — the aspirant's syllabus roadmap, derived at read time.

Answers "where am I across my syllabus": every topic the user is scoped to for
one exam, grouped paper → (subject →) macro topic → microtopic, each with a
state derived from evidence that already exists. Nothing here writes; no state
is stored.

GROUPING (SYL-GROUP-1, rules in ``paper_groups``)
    Each macro sits under its canonical coverage row's exam paper (section
    label, phase-prefixed when the coverage spans phases), else under its
    subject. A paper with >1 subject carries ``subject_groups``. Rollups at
    paper, subject-group and exam level; the exam level counts each macro once.

NODE UNIVERSE (the denominator)
    The user's scoped LOCKED coverage for the exam
    (``planner.load_scoped_coverage_checked`` — elective scoping and phase
    canonicalisation included), plus the macro parents of those topics
    (``topics.parent_topic_id``). Inactive topics are excluded. Nothing outside
    this set appears, even when the user has mastery on it.

    Every read is bounded by that universe: parents are read by id AND the
    coverage subjects; ``study_tasks`` by topic id AND subject id. The mastery
    and audit tables carry no subject column, so they are bounded by the topic
    ids of the (subject-scoped) universe. ``user_topic_mastery.exam_id`` is NOT
    filtered: a topic shared across exams is the same skill, and mastery earned
    through another exam counts.

DEFINITIONS (ROADMAP-01 §2, locked)
    attempts(topic)        COUNT(DISTINCT attempt_id) in user_topic_mastery_audit
    last_practiced(topic)  MAX(user_topic_mastery_audit.at)
    score(topic)           user_topic_mastery.mastery_score
    completed_tasks(topic) study_tasks with that topic_id and status 'completed'

    Macro state   mastered | studied | not_started
    Macro flags   weak, revise (independent booleans)
    Micro state   studied | not_started — no score, attempts or flags.

SYL-1 (L1, L3, L4)
    Depth      The tree is recursive: every active descendant of a covered
               node (``topics.parent_topic_id``, any depth — topic, microtopic,
               concept) and every ancestor needed to reach the macro. Mastery
               stays at the macro; deeper nodes carry studied fields only.
    Studied    A node is studied when ANY source tags it (nothing stored):
                 task  a ``completed`` study_task on the node;
                 pyq   >=1 ANSWERED response in a PYQ-practice attempt
                       (``mock_generated_blueprints.source`` pyq_practice_*);
                 mock  >=1 ANSWERED response in a generated-mock attempt
                       (source exam_realistic | personalized) or a
                       template-mock attempt (template_id, no blueprint), or a
                       logged mock review (mock_tests manual_log |
                       imported_result) whose mock_topic_breakdowns row has
                       correct + wrong >= 1;
                 self  a ``user_topic_self_marks`` row.
               Answered = the response carries an answer (option, numeric or
               text), so an empty attempt marks nothing. Independent of the
               SPINE-1 mastery floors. A signal counts only for the node it is
               tagged to (frozen ``question_snapshot.topic_id`` /
               ``microtopic_id``) — no push-down, no push-up. Self-marks never
               affect mastered/weak/revise.
    Covered    Unit = each leaf under a macro (the macro itself when it has no
               children). pct_covered = units studied-or-mastered / units.

READS (PERF-1)
    The syllabus structure (coverage, topics, sections) is one read per table
    for the whole exam, shared by every learner through the exam cache.
    The learner's evidence is one read per table for the whole user, whatever
    the exam, kept 60 s and dropped by every write to it. The tree is derived
    from both on every request.

FAILURE
    Any read that fails raises :class:`RoadmapReadError`; the endpoint answers
    503. A partial tree is never rendered as complete.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Iterable

from app.common.pagination import paginate
from app.study_os import learner_cache
from app.study_os import paper_groups as PG
from app.study_os import roadmap_thresholds as T
from app.study_os.planner import load_scoped_coverage_checked
from app.study_os.response_shape import ANSWER_COLUMNS, response_answered

# The study_tasks status value that means done (api/canonical.py TASK_STATES).
TASK_COMPLETED = "completed"

STATE_MASTERED = "mastered"
STATE_STUDIED = "studied"
STATE_NOT_STARTED = "not_started"

# ``.in_()`` with thousands of ids overflows the PostgREST URL.
_IN_CHUNK = 300

# Hops walked up (ancestors) or down (descendants) from covered nodes. The
# schema allows topic → microtopic → concept; the bound is a cycle guard.
_MAX_DEPTH = 10

# Studied sources, in display order.
SOURCE_TASK = "task"
SOURCE_PYQ = "pyq"
SOURCE_MOCK = "mock"
SOURCE_SELF = "self"
STUDIED_SOURCES = (SOURCE_TASK, SOURCE_PYQ, SOURCE_MOCK, SOURCE_SELF)

# mock_tests.source_type values that are user-logged reviews (migration 148);
# 'platform_attempt' rows are excluded — counted from their responses instead.
LOGGED_MOCK_SOURCE_TYPES = ("manual_log", "imported_result")

# mock_generated_blueprints.source → studied source (migrations 174, 231).
# A template attempt (template_id set, no blueprint — migration 175's XOR
# check) is a mock too: SOURCE_MOCK (SYL-1-FIX1, T1).
_BLUEPRINT_SOURCE = {
    "pyq_practice_paper": SOURCE_PYQ,
    "pyq_practice_section": SOURCE_PYQ,
    "pyq_practice_topic": SOURCE_PYQ,
    "exam_realistic": SOURCE_MOCK,
    "personalized": SOURCE_MOCK,
}


class RoadmapReadError(RuntimeError):
    """A read behind the roadmap failed; the tree would be partial."""


@dataclass
class RoadmapInputs:
    """Everything the pure derivation needs, already bounded to the universe."""

    nodes: dict[str, dict[str, Any]]
    coverage_by_topic: dict[str, dict[str, Any]]
    subject_names: dict[str, str]
    mastery_rows: list[dict[str, Any]] = field(default_factory=list)
    audit_rows: list[dict[str, Any]] = field(default_factory=list)
    task_rows: list[dict[str, Any]] = field(default_factory=list)
    # SYL-1: per-topic studied signals other than tasks, already bounded to
    # the universe: {topic_id: {"pyq", "mock"}} and the self-marked ids.
    practice_sources: dict[str, set[str]] = field(default_factory=dict)
    self_marked: set[str] = field(default_factory=set)
    # JOURNEY-1: when each self-mark was made ({topic_id: marked_at}).
    self_marked_at: dict[str, Any] = field(default_factory=dict)
    # SYL-GROUP-1: section_id → paper label / phase, for the covered rows.
    sections: dict[str, PG.SectionInfo] = field(default_factory=dict)


# ─── loader ─────────────────────────────────────────────────────────────────


def _chunks(items: list[str]) -> list[list[str]]:
    return [items[i : i + _IN_CHUNK] for i in range(0, len(items), _IN_CHUNK)]


def _read_all(build: Callable[[int, int], Any], *, op: str) -> list[dict[str, Any]]:
    """Paginate one read; any failure or prefix raises."""

    def _fetch(a: int, b: int) -> Any:
        try:
            return build(a, b)
        except Exception:  # noqa: BLE001 — classified as a failed page below.
            return None

    walk = paginate(_fetch, operation=op)
    if not walk.complete:
        raise RoadmapReadError(op)
    return walk.rows


def _priority_key(row: dict[str, Any]) -> float:
    value = row.get("comparable_priority")
    return float(value) if isinstance(value, (int, float)) else float("-inf")


def load_roadmap_inputs(supabase: Any, user_id: str, exam_id: str) -> RoadmapInputs:
    """Read the node universe and the user's evidence on it. Raises on any failure."""
    universe, evidence = learner_cache.run_reads(
        lambda: _load_universe(supabase, exam_id=exam_id, user_id=user_id),
        lambda: user_evidence(supabase, user_id),
    )
    return _with_evidence(universe, evidence, set(universe.nodes))


def load_topic_inputs(
    supabase: Any, user_id: str, exam_id: str, topic_id: str
) -> RoadmapInputs | None:
    """NOTES-3 single-topic loader: the same universe as :func:`load_roadmap_inputs`
    (so the coverage gate and the macro/child split are identical), but the
    user's evidence is kept only for ``topic_id`` and its descendants.

    ``None`` when the topic is not in the user's scoped locked-coverage universe
    (the route answers 404). :func:`derive_roadmap` over the result yields the
    same entry for ``topic_id`` as the full roadmap: a node's state reads only
    its own evidence and its descendants'. Raises :class:`RoadmapReadError`.
    """
    universe, evidence = learner_cache.run_reads(
        lambda: _load_universe(supabase, exam_id=exam_id, user_id=user_id),
        lambda: user_evidence(supabase, user_id),
    )
    if topic_id not in universe.nodes:
        return None
    return _with_evidence(universe, evidence, set(subtree_ids(universe.nodes, topic_id)))


def subtree_ids(nodes: dict[str, dict[str, Any]], topic_id: str) -> list[str]:
    """``topic_id`` plus every descendant inside ``nodes``, sorted. Pure."""
    kids: dict[str, list[str]] = {}
    for tid, node in nodes.items():
        parent = node.get("parent_topic_id")
        if parent and parent in nodes and parent != tid:
            kids.setdefault(parent, []).append(tid)
    seen: set[str] = set()
    stack = [topic_id]
    while stack:
        cur = stack.pop()
        if cur in seen:
            continue
        seen.add(cur)
        stack.extend(kids.get(cur, []))
    return sorted(seen)


def find_entry(
    groups: list[dict[str, Any]], topic_id: str
) -> tuple[dict[str, Any], bool] | None:
    """``(entry, is_macro)`` for ``topic_id`` in a :func:`derive_roadmap` tree. Pure."""
    for g in groups:
        for macro in g.get("macros") or []:
            if macro.get("topic_id") == topic_id:
                return macro, True
            stack = list(macro.get("children") or [])
            while stack:
                node = stack.pop()
                if node.get("topic_id") == topic_id:
                    return node, False
                stack.extend(node.get("children") or [])
    return None


def _subject_topics(
    supabase: Any, exam_id: str, subject_ids: list[str]
) -> list[dict[str, Any]]:
    """Every ``topics`` row under ``subject_ids``, by id; cached with the exam's
    structure. Raises on any failure."""

    def _load() -> tuple[list[dict[str, Any]], bool]:
        rows: list[dict[str, Any]] = []
        for chunk in _chunks(subject_ids):
            rows += _read_all(
                lambda a, b, ids=chunk: (
                    supabase.table("topics")
                    .select("id, name, subject_id, parent_topic_id, level, is_active", count="exact")
                    .in_("subject_id", ids)
                    .order("id")
                    .range(a, b)
                    .execute()
                ),
                op="roadmap.subject_topics",
            )
        return rows, True

    if not subject_ids:
        return []
    return learner_cache.exam_value(exam_id, ("topics", *subject_ids), supabase, _load)


def _section_info(
    supabase: Any, exam_id: str, section_ids: Iterable[Any]
) -> dict[str, PG.SectionInfo]:
    """:func:`paper_groups.load_section_info`, cached with the exam's structure."""
    ids = sorted({str(s) for s in section_ids if s})
    return learner_cache.exam_value(
        exam_id, ("sections", *ids), supabase,
        lambda: (PG.load_section_info(_read_all, supabase, ids), True),
    )


def _load_universe(supabase: Any, *, exam_id: str, user_id: str) -> RoadmapInputs:
    """Coverage + structure only (no evidence). Raises on any failure."""
    try:
        coverage, ok = load_scoped_coverage_checked(supabase, user_id, exam_id)
    except Exception as exc:  # noqa: BLE001
        raise RoadmapReadError("coverage") from exc
    if not ok:
        raise RoadmapReadError("coverage")

    # One coverage row per topic. ``load_scoped_coverage_checked`` already
    # applied the canonical rule (COV-PHASE-01 + COV-RESECT-1 R3: cycle-attached
    # first, earliest phase_order, then coverage_id), so a topic placed on
    # several phases shows once, on its earliest phase's paper. Keep that row
    # whole — priority, band, high-yield and section come from the same row.
    # A topic with rows of equal canonical standing cannot reach here.
    coverage_by_topic: dict[str, dict[str, Any]] = {}
    for row in coverage:
        tid = row.get("topic_id")
        if not tid:
            continue
        coverage_by_topic.setdefault(str(tid), row)

    nodes: dict[str, dict[str, Any]] = {}
    subject_names: dict[str, str] = {}
    for tid, row in coverage_by_topic.items():
        sid = row.get("subject_id")
        if not sid:
            continue
        nodes[tid] = {
            "id": tid,
            "name": row.get("topic_name"),
            "subject_id": str(sid),
            "parent_topic_id": str(row["parent_topic_id"]) if row.get("parent_topic_id") else None,
            "level": row.get("topic_level"),
        }
        subject_names.setdefault(str(sid), row.get("subject_name") or "")

    subject_ids = sorted(subject_names)

    def _add_topic(t: dict[str, Any]) -> bool:
        if t.get("is_active") is False or not t.get("id"):
            return False
        tid = str(t["id"])
        if tid in nodes:
            return False
        nodes[tid] = {
            "id": tid,
            "name": t.get("name"),
            "subject_id": str(t.get("subject_id")),
            "parent_topic_id": str(t["parent_topic_id"]) if t.get("parent_topic_id") else None,
            "level": t.get("level"),
        }
        return True

    topic_rows, sections = learner_cache.run_reads(
        lambda: _subject_topics(supabase, exam_id, subject_ids),
        lambda: _section_info(
            supabase, exam_id, (r.get("section_id") for r in coverage_by_topic.values())
        ),
    )
    by_id = {str(t["id"]): t for t in topic_rows if t.get("id")}
    children_of: dict[str, list[str]] = {}
    for tid, t in by_id.items():
        if t.get("parent_topic_id"):
            children_of.setdefault(str(t["parent_topic_id"]), []).append(tid)

    # Ancestors: walk up until every parent is in the universe (or inactive).
    for _ in range(_MAX_DEPTH):
        parent_ids = sorted(
            {n["parent_topic_id"] for n in nodes.values() if n["parent_topic_id"]} - set(nodes)
        )
        if not any([_add_topic(by_id[pid]) for pid in parent_ids if pid in by_id]):
            break

    # Descendants of covered nodes, any depth (SYL-1 L1). Only below covered
    # nodes: an uncovered ancestor's other children stay out.
    frontier = sorted(coverage_by_topic.keys() & nodes.keys())
    for _ in range(_MAX_DEPTH):
        if not frontier:
            break
        found = {c for tid in frontier for c in children_of.get(tid, ())}
        frontier = [cid for cid in sorted(found) if _add_topic(by_id[cid])]

    return RoadmapInputs(
        nodes=nodes,
        coverage_by_topic=coverage_by_topic,
        subject_names=subject_names,
        sections=sections,
    )


@dataclass(frozen=True)
class UserEvidence:
    """One learner's study evidence across every exam. Shared by concurrent
    requests through the user cache: never mutate it."""

    mastery_rows: list[dict[str, Any]]
    audit_rows: list[dict[str, Any]]
    task_rows: list[dict[str, Any]]
    self_rows: list[dict[str, Any]]
    practice_sources: dict[str, set[str]]


def user_evidence(supabase: Any, user_id: str) -> UserEvidence:
    """The learner's evidence, one read per table, kept 60 s and dropped by
    :func:`learner_cache.invalidate_user`. Raises on any failure."""
    return learner_cache.user_value(
        user_id, "evidence", supabase, lambda: (_load_evidence(supabase, user_id), True)
    )


def _load_evidence(supabase: Any, user_id: str) -> UserEvidence:
    mastery, audit, tasks, self_marks, answered, logged = learner_cache.run_reads(
        lambda: _read_all(
            lambda a, b: (
                supabase.table("user_topic_mastery")
                .select("id, topic_id, exam_id, mastery_score, updated_at", count="exact")
                .eq("user_id", user_id)
                .order("id")
                .range(a, b)
                .execute()
            ),
            op="roadmap.user_topic_mastery",
        ),
        lambda: _read_all(
            lambda a, b: (
                supabase.table("user_topic_mastery_audit")
                .select("id, topic_id, attempt_id, after_mastery_db, at", count="exact")
                .eq("user_id", user_id)
                .order("id")
                .range(a, b)
                .execute()
            ),
            op="roadmap.user_topic_mastery_audit",
        ),
        lambda: _read_all(
            lambda a, b: (
                supabase.table("study_tasks")
                .select("id, topic_id, subject_id, status, completed_at", count="exact")
                .eq("user_id", user_id)
                .eq("status", TASK_COMPLETED)
                .order("id")
                .range(a, b)
                .execute()
            ),
            op="roadmap.study_tasks",
        ),
        lambda: _read_all(
            lambda a, b: (
                supabase.table("user_topic_self_marks")
                .select("topic_id, marked_at", count="exact")
                .eq("user_id", user_id)
                .order("topic_id")
                .range(a, b)
                .execute()
            ),
            op="roadmap.user_topic_self_marks",
        ),
        lambda: _answered_topics(supabase, user_id),
        lambda: _logged_mock_topics(supabase, user_id),
    )
    sources = {tid: set(kinds) for tid, kinds in answered.items()}
    for tid in logged:
        sources.setdefault(tid, set()).add(SOURCE_MOCK)
    return UserEvidence(mastery, audit, tasks, self_marks, sources)


def _with_evidence(
    universe: RoadmapInputs, evidence: UserEvidence, topic_ids: set[str]
) -> RoadmapInputs:
    """``universe`` plus the user's evidence on ``topic_ids``. Pure."""

    def _mine(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [r for r in rows if str(r.get("topic_id") or "") in topic_ids]

    self_rows = _mine(evidence.self_rows)
    return replace(
        universe,
        mastery_rows=_mine(evidence.mastery_rows),
        audit_rows=_mine(evidence.audit_rows),
        # A task counts only under the subject the roadmap shows its topic in.
        task_rows=[
            r for r in _mine(evidence.task_rows)
            if str(r.get("subject_id") or "") in universe.subject_names
        ],
        practice_sources={
            tid: kinds for tid, kinds in evidence.practice_sources.items() if tid in topic_ids
        },
        self_marked={str(r["topic_id"]) for r in self_rows},
        self_marked_at={str(r["topic_id"]): r.get("marked_at") for r in self_rows},
    )


def _answered(row: dict[str, Any]) -> bool:
    """A response carries an answer: any shape ``response_shape.response_answered``
    counts (option, number, IPL-5 ``text_answer``, or an EWP-SW-2 authored
    arrangement — ANS-SHAPE-1), or a non-blank descriptive ``answer_text``."""
    if response_answered(row):
        return True
    text = row.get("answer_text")
    return isinstance(text, str) and bool(text.strip())


def _response_topic_ids(row: dict[str, Any]) -> set[str]:
    """Topics a response is tagged to, from the FROZEN question snapshot."""
    snap = row.get("question_snapshot") if isinstance(row.get("question_snapshot"), dict) else {}
    out = set()
    for alias, key in (("snap_topic_id", "topic_id"), ("snap_microtopic_id", "microtopic_id")):
        value = row.get(alias) or snap.get(key)
        if value:
            out.add(str(value))
    return out


def _answered_topics(supabase: Any, user_id: str) -> dict[str, set[str]]:
    """``{topic_id: {"pyq"|"mock"}}`` from the user's answered responses.

    Reads attempts, then together their blueprint source (the mode column) and
    their responses. Only answered responses count.
    Raises :class:`RoadmapReadError` on any failed read.
    """
    attempts = _read_all(
        lambda a, b: (
            supabase.table("mock_attempts")
            .select("id, template_id, generated_blueprint_id", count="exact")
            .eq("user_id", user_id)
            .order("id")
            .range(a, b)
            .execute()
        ),
        op="roadmap.mock_attempts",
    )
    blueprint_ids = sorted(
        {str(r["generated_blueprint_id"]) for r in attempts if r.get("generated_blueprint_id")}
    )
    attempt_ids = sorted(
        str(r["id"]) for r in attempts
        if r.get("id") and (r.get("generated_blueprint_id") or r.get("template_id"))
    )

    def _blueprints(ids: list[str]) -> list[dict[str, Any]]:
        return _read_all(
            lambda a, b: (
                supabase.table("mock_generated_blueprints")
                .select("id, source", count="exact")
                .in_("id", ids)
                .order("id")
                .range(a, b)
                .execute()
            ),
            op="roadmap.mock_generated_blueprints",
        )

    def _responses(ids: list[str]) -> list[dict[str, Any]]:
        return _read_all(
            lambda a, b: (
                supabase.table("mock_attempt_responses")
                .select(
                    f"id, attempt_id, {ANSWER_COLUMNS}, answer_text, "
                    "snap_topic_id:question_snapshot->>topic_id, "
                    "snap_microtopic_id:question_snapshot->>microtopic_id",
                    count="exact",
                )
                .in_("attempt_id", ids)
                .order("id")
                .range(a, b)
                .execute()
            ),
            op="roadmap.mock_attempt_responses",
        )

    blueprint_chunks = _chunks(blueprint_ids)
    parts = learner_cache.run_reads(
        *(lambda c=c: _blueprints(c) for c in blueprint_chunks),
        *(lambda c=c: _responses(c) for c in _chunks(attempt_ids)),
    )
    source_of_blueprint: dict[str, str] = {}
    for r in (r for part in parts[: len(blueprint_chunks)] for r in part):
        kind = _BLUEPRINT_SOURCE.get(str(r.get("source") or ""))
        if kind and r.get("id"):
            source_of_blueprint[str(r["id"])] = kind

    source_of_attempt: dict[str, str] = {}
    for r in attempts:
        if not r.get("id"):
            continue
        blueprint = r.get("generated_blueprint_id")
        if blueprint:
            kind = source_of_blueprint.get(str(blueprint))
            if kind:
                source_of_attempt[str(r["id"])] = kind
        elif r.get("template_id"):
            source_of_attempt[str(r["id"])] = SOURCE_MOCK
    out: dict[str, set[str]] = {}
    for r in (r for part in parts[len(blueprint_chunks) :] for r in part):
        kind = source_of_attempt.get(str(r.get("attempt_id")))
        if not kind or not _answered(r):
            continue
        for tid in _response_topic_ids(r):
            out.setdefault(tid, set()).add(kind)
    return out


def _num_or_zero(value: Any) -> float:
    n = _num(value)
    return n if n is not None else 0.0


def _logged_mock_topics(supabase: Any, user_id: str) -> set[str]:
    """Topics with >=1 answered question in the user's LOGGED mock reviews.

    SYL-1-FIX2. Logged mocks are ``mock_tests`` rows the user entered by hand
    (``manual_log``) or imported (``imported_result``); their per-topic counts
    live in ``mock_topic_breakdowns`` (``mock_test_id`` → ``mock_tests.id``).
    A topic counts when ``correct_answers + wrong_answers >= 1``; a
    skipped-only entry marks nothing. ``platform_attempt`` rows are ignored —
    those attempts are already counted from their responses.

    One read for the user's logged mocks, then their breakdowns in id chunks.
    Raises :class:`RoadmapReadError` on any failed read.
    """
    mocks = _read_all(
        lambda a, b: (
            supabase.table("mock_tests")
            .select("id", count="exact")
            .eq("user_id", user_id)
            .in_("source_type", list(LOGGED_MOCK_SOURCE_TYPES))
            .order("id")
            .range(a, b)
            .execute()
        ),
        op="roadmap.logged_mock_tests",
    )
    mock_ids = sorted({str(m["id"]) for m in mocks if m.get("id")})
    out: set[str] = set()
    for chunk in _chunks(mock_ids):
        rows = _read_all(
            lambda a, b, ids=chunk: (
                supabase.table("mock_topic_breakdowns")
                .select("id, mock_test_id, topic_id, correct_answers, wrong_answers", count="exact")
                .in_("mock_test_id", ids)
                .order("id")
                .range(a, b)
                .execute()
            ),
            op="roadmap.mock_topic_breakdowns",
        )
        for r in rows:
            tid = str(r.get("topic_id") or "")
            if tid and _num_or_zero(r.get("correct_answers")) + _num_or_zero(r.get("wrong_answers")) >= 1:
                out.add(tid)
    return out


# ─── pure derivation ────────────────────────────────────────────────────────


def _parse_ts(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _num(value: Any) -> float | None:
    try:
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return None


def macro_state(score: float | None, attempts: int, completed_tasks: int) -> str:
    if score is not None and score >= T.MASTERED_AT and attempts >= T.MIN_ATTEMPTS:
        return STATE_MASTERED
    if completed_tasks >= 1 or attempts >= 1:
        return STATE_STUDIED
    return STATE_NOT_STARTED


def is_weak(score: float | None, attempts: int) -> bool:
    return score is not None and score < T.WEAK_BELOW and attempts >= T.MIN_ATTEMPTS


def is_revise(state: str, last_practiced: datetime | None, now: datetime) -> bool:
    if state != STATE_MASTERED or last_practiced is None:
        return False
    return (now - last_practiced) > timedelta(days=T.REVISE_AFTER_DAYS)


def micro_state(completed_tasks: int) -> str:
    return STATE_STUDIED if completed_tasks >= 1 else STATE_NOT_STARTED


def _latest_mastery(rows: list[dict[str, Any]]) -> dict[str, float]:
    """One score per topic. A topic can hold a row per exam/phase; the most
    recently updated row is the current reading of that skill."""
    best: dict[str, tuple[datetime, str, float]] = {}
    floor = datetime.min.replace(tzinfo=timezone.utc)
    for r in rows:
        tid, score = r.get("topic_id"), _num(r.get("mastery_score"))
        if not tid or score is None:
            continue
        key = (_parse_ts(r.get("updated_at")) or floor, str(r.get("id") or ""), score)
        if str(tid) not in best or key[:2] > best[str(tid)][:2]:
            best[str(tid)] = key
    return {tid: v[2] for tid, v in best.items()}


def _audit_stats(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        if r.get("topic_id"):
            grouped.setdefault(str(r["topic_id"]), []).append(r)
    out: dict[str, dict[str, Any]] = {}
    for tid, items in grouped.items():
        # COUNT(DISTINCT attempt_id): NULL attempt ids are not attempts.
        attempts = len({str(r["attempt_id"]) for r in items if r.get("attempt_id")})
        dated = sorted(
            ((ts, r) for r in items if (ts := _parse_ts(r.get("at"))) is not None),
            key=lambda p: p[0],
        )
        history = [
            {"at": ts.isoformat(), "score": _num(r.get("after_mastery_db"))}
            for ts, r in dated[-T.HISTORY_POINTS:]
        ]
        out[tid] = {
            "attempts": attempts,
            "last_practiced": dated[-1][0] if dated else None,
            "history": history,
        }
    return out


def _root_of(tid: str, nodes: dict[str, dict[str, Any]]) -> str:
    """The top-most ancestor of ``tid`` still inside the universe."""
    seen = {tid}
    cur = tid
    while True:
        parent = nodes[cur].get("parent_topic_id")
        if not parent or parent not in nodes or parent in seen:
            return cur
        seen.add(parent)
        cur = parent


def derive_roadmap(inputs: RoadmapInputs, *, now: datetime) -> list[dict[str, Any]]:
    """Build the subject → macro → recursive children tree. Pure: no reads, no clock."""
    nodes = inputs.nodes
    cov = inputs.coverage_by_topic
    scores = _latest_mastery(inputs.mastery_rows)
    stats = _audit_stats(inputs.audit_rows)
    tasks: dict[str, int] = {}
    for r in inputs.task_rows:
        if r.get("topic_id"):
            tasks[str(r["topic_id"])] = tasks.get(str(r["topic_id"]), 0) + 1

    def sources_of(tid: str) -> list[str]:
        have = set(inputs.practice_sources.get(tid, ()))
        if tasks.get(tid, 0) >= 1:
            have.add(SOURCE_TASK)
        if tid in inputs.self_marked:
            have.add(SOURCE_SELF)
        return [s for s in STUDIED_SOURCES if s in have]

    # A node is a macro when its parent is outside the universe. Children are
    # the nodes whose parent is in the universe — a recursive tree (SYL-1 L1).
    children_of: dict[str, list[str]] = {}
    macros: list[str] = []
    for tid, node in nodes.items():
        parent = node.get("parent_topic_id")
        if parent and parent in nodes and _root_of(tid, nodes) != tid:
            children_of.setdefault(parent, []).append(tid)
        else:
            macros.append(tid)

    def descendants(tid: str) -> list[str]:
        out: list[str] = []
        stack, seen = list(children_of.get(tid, [])), {tid}
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            out.append(cur)
            stack.extend(children_of.get(cur, []))
        return out

    def priority(tid: str) -> float:
        row = cov.get(tid)
        return _priority_key(row) if row else float("-inf")

    def macro_priority(tid: str) -> float:
        return max([priority(tid)] + [priority(m) for m in descendants(tid)])

    def order(ids: list[str], key: Callable[[str], float]) -> list[str]:
        return sorted(ids, key=lambda t: (-key(t), (nodes[t].get("name") or "").casefold(), t))

    def studied_fields(tid: str) -> dict[str, Any]:
        sources = sources_of(tid)
        return {
            "studied": bool(sources),
            "studied_sources": sources,
            "self_marked": SOURCE_SELF in sources,
        }

    def child_node(tid: str, seen: frozenset[str]) -> dict[str, Any]:
        fields = studied_fields(tid)
        seen = seen | {tid}
        return {
            "topic_id": tid,
            "name": nodes[tid].get("name"),
            "level": nodes[tid].get("level"),
            "state": micro_state(1 if fields["studied"] else 0),
            **fields,
            "completed_tasks": tasks.get(tid, 0),
            "is_high_yield": bool((cov.get(tid) or {}).get("is_high_yield")),
            "predictability_band": (cov.get(tid) or {}).get("predictability_band"),
            "children": [
                child_node(c, seen)
                for c in order(children_of.get(tid, []), priority)
                if c not in seen
            ],
        }

    # SYL-GROUP-1: the paper a macro is shown under comes from its own
    # canonical coverage row, else its highest-priority covered descendant's.
    prefix_phase = PG.spans_phases(cov.values(), inputs.sections)

    def group_of(tid: str) -> PG.Group:
        candidates = [t for t in [tid, *descendants(tid)] if t in cov]
        row = max(candidates, key=lambda t: (priority(t), t), default=None)
        sid = nodes[tid]["subject_id"]
        return PG.group_for(
            cov.get(row) if row else None,
            subject_id=sid,
            subject_name=inputs.subject_names.get(sid) or "",
            sections=inputs.sections,
            prefix_phase=prefix_phase,
        )

    groups: dict[str, PG.Group] = {}
    grouped: dict[str, list[dict[str, Any]]] = {}  # group key → macros
    for tid in order(macros, macro_priority):
        node = nodes[tid]
        s = stats.get(tid, {})
        attempts = int(s.get("attempts", 0))
        last_practiced = s.get("last_practiced")
        completed = tasks.get(tid, 0)
        fields = studied_fields(tid)

        # Score source: own row → attempts-weighted mean of descendant rows → null.
        score = scores.get(tid)
        if score is None:
            weighted = [
                (scores[m], stats.get(m, {}).get("attempts", 0))
                for m in descendants(tid)
                if m in scores
            ]
            weight = sum(w for _, w in weighted)
            if weight > 0:
                score = sum(v * w for v, w in weighted) / weight

        # Any studied source makes a macro studied; only the score + audited
        # attempts make it mastered (a self-mark never does).
        state = macro_state(score, attempts, 1 if fields["studied"] else 0)
        children = [child_node(c, frozenset({tid})) for c in order(children_of.get(tid, []), priority)]
        macro = {
            "topic_id": tid,
            "name": node.get("name"),
            "level": node.get("level"),
            "state": state,
            **fields,
            "score": round(score, 2) if score is not None else None,
            "attempts": attempts,
            "last_practiced": last_practiced.isoformat() if last_practiced else None,
            "weak": is_weak(score, attempts),
            "revise": is_revise(state, last_practiced, now),
            "history": list(s.get("history", [])),
            "completed_tasks": completed,
            "children": children,
        }
        macro["subject_id"] = node["subject_id"]
        group = group_of(tid)
        groups.setdefault(group.key, group)
        grouped.setdefault(group.key, []).append(macro)

    out: list[dict[str, Any]] = []
    for key, macro_rows in grouped.items():
        group = groups[key]
        by_subject: dict[str, list[dict[str, Any]]] = {}
        for m in macro_rows:
            by_subject.setdefault(m["subject_id"], []).append(m)
        entry: dict[str, Any] = {
            "group_key": key,
            "group_type": group.type,
            "group_label": group.label,
            # Back-compat: one subject → its id; a multi-subject paper has none.
            "subject_id": next(iter(by_subject)) if len(by_subject) == 1 else None,
            "name": group.label,
            "rollup": macro_rollup(macro_rows),
            "macros": macro_rows,
        }
        # >1 subject inside a paper → a subject sub-heading level; one subject
        # (or a subject group) → topics directly, no extra level.
        if len(by_subject) > 1:
            entry["subject_groups"] = sorted(
                (
                    {
                        "subject_id": sid,
                        "name": inputs.subject_names.get(sid) or "",
                        "rollup": macro_rollup(rows),
                        "macros": rows,
                    }
                    for sid, rows in by_subject.items()
                ),
                key=lambda g: (g["name"].casefold(), g["subject_id"]),
            )
        out.append(entry)
    out.sort(key=lambda g: (groups[g["group_key"]].order, g["group_key"]))
    return out


def macro_units(macro: dict[str, Any]) -> tuple[int, int]:
    """L4 countable units (covered, total): the deepest nodes, else the macro."""
    if not macro["children"]:
        return (1 if macro["state"] != STATE_NOT_STARTED else 0), 1
    covered = total = 0
    stack = list(macro["children"])
    while stack:
        n = stack.pop()
        if n["children"]:
            stack.extend(n["children"])
        else:
            total += 1
            covered += 1 if n["studied"] else 0
    return covered, total


def macro_rollup(macro_rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Counts + Covered / Mastered over a list of macros (a paper or subject)."""
    counts = {STATE_NOT_STARTED: 0, STATE_STUDIED: 0, STATE_MASTERED: 0}
    covered_units = total_units = 0
    for m in macro_rows:
        counts[m["state"]] += 1
        c, t = macro_units(m)
        covered_units += c
        total_units += t
    return {
        **counts,
        "weak_count": sum(1 for m in macro_rows if m["weak"]),
        "revise_count": sum(1 for m in macro_rows if m["revise"]),
        # Percentage (0-100) of macro topics mastered.
        "pct_mastered": _pct(counts[STATE_MASTERED], len(macro_rows)),
        # Percentage (0-100) of countable units studied or mastered.
        "pct_covered": _pct(covered_units, total_units),
    }


def _pct(part: int, whole: int) -> float:
    return round(100.0 * part / whole, 1) if whole else 0.0


def exam_rollup(groups: list[dict[str, Any]]) -> dict[str, float]:
    """Exam-level Covered / Mastered. Each macro counted once (by topic_id),
    so a topic is never double-counted however the groups are drawn."""
    unique: dict[str, dict[str, Any]] = {}
    for g in groups:
        for m in g["macros"]:
            unique.setdefault(m["topic_id"], m)
    rollup = macro_rollup(list(unique.values()))
    return {"pct_covered": rollup["pct_covered"], "pct_mastered": rollup["pct_mastered"]}


def thresholds_payload() -> dict[str, Any]:
    return {
        "weak_below": T.WEAK_BELOW,
        "mastered_at": T.MASTERED_AT,
        "min_attempts": T.MIN_ATTEMPTS,
        "revise_after_days": T.REVISE_AFTER_DAYS,
    }


def build_roadmap(supabase: Any, user_id: str, exam_id: str, *, now: datetime | None = None) -> dict[str, Any]:
    """Loader + derivation. Raises :class:`RoadmapReadError` on any failed read."""
    now = now or datetime.now(timezone.utc)
    inputs = load_roadmap_inputs(supabase, user_id, exam_id)
    subjects = derive_roadmap(inputs, now=now)
    return {
        "exam_id": exam_id,
        "generated_at": now.isoformat(),
        "thresholds": thresholds_payload(),
        "rollup": exam_rollup(subjects),
        "subjects": subjects,
    }


# ─── self-mark (SYL-1 L2) ───────────────────────────────────────────────────
#
# The ONLY writer of ``user_topic_self_marks``. Service role via FastAPI; never
# touches ``user_topic_mastery`` or its audit.


def active_plan_exam_ids(supabase: Any, user_id: str) -> set[str]:
    """Exam ids of the user's ``status='active'`` study plans. Raises on failure."""
    rows = _read_all(
        lambda a, b: (
            supabase.table("study_plans")
            .select("id, exam_id", count="exact")
            .eq("user_id", user_id)
            .eq("status", "active")
            .order("id")
            .range(a, b)
            .execute()
        ),
        op="roadmap.active_study_plans",
    )
    return {str(r["exam_id"]) for r in rows if r.get("exam_id")}


def _topic_and_ancestors(supabase: Any, topic_id: str) -> list[str] | None:
    """``[topic_id, parent, grandparent, …]`` over active topics; ``None`` when
    the topic does not exist or is inactive."""
    chain: list[str] = []
    cur: str | None = topic_id
    for _ in range(_MAX_DEPTH + 1):
        if not cur or cur in chain:
            break
        rows = _read_all(
            lambda a, b, tid=cur: (
                supabase.table("topics")
                .select("id, parent_topic_id, is_active")
                .eq("id", tid)
                .order("id")
                .range(a, b)
                .execute()
            ),
            op="roadmap.self_mark_topic",
        )
        if not rows or rows[0].get("is_active") is False:
            return None if not chain else chain
        chain.append(cur)
        parent = rows[0].get("parent_topic_id")
        cur = str(parent) if parent else None
    return chain or None


def self_mark_in_scope(supabase: Any, user_id: str, topic_id: str) -> bool:
    """May this user self-mark ``topic_id``?

    True when the topic is active and it — or an ancestor, since the roadmap
    lists every descendant of a covered node (L1) — has a LOCKED
    ``exam_topic_coverage`` row for an exam on one of the user's active study
    plans. Raises :class:`RoadmapReadError` on any failed read.
    """
    exam_ids = sorted(active_plan_exam_ids(supabase, user_id))
    if not exam_ids:
        return False
    chain = _topic_and_ancestors(supabase, topic_id)
    if not chain:
        return False
    rows = _read_all(
        lambda a, b: (
            supabase.table("exam_topic_coverage")
            .select("id")
            .eq("reviewer_status", "locked")
            .in_("exam_id", exam_ids)
            .in_("topic_id", chain)
            .order("id")
            .range(a, b)
            .execute()
        ),
        op="roadmap.self_mark_coverage",
    )
    return bool(rows)


def set_self_mark(supabase: Any, user_id: str, topic_id: str) -> None:
    """Idempotent: an existing mark is kept as-is (``marked_at`` unchanged)."""
    try:
        supabase.table("user_topic_self_marks").upsert(
            {"user_id": user_id, "topic_id": topic_id},
            on_conflict="user_id,topic_id",
            ignore_duplicates=True,
        ).execute()
    except Exception as exc:  # noqa: BLE001
        raise RoadmapReadError("self_mark.upsert") from exc
    finally:
        learner_cache.invalidate_user(user_id)


def clear_self_mark(supabase: Any, user_id: str, topic_id: str) -> None:
    """Idempotent: deleting an absent mark is a no-op."""
    try:
        (
            supabase.table("user_topic_self_marks")
            .delete()
            .eq("user_id", user_id)
            .eq("topic_id", topic_id)
            .execute()
        )
    except Exception as exc:  # noqa: BLE001
        raise RoadmapReadError("self_mark.delete") from exc
    finally:
        learner_cache.invalidate_user(user_id)
