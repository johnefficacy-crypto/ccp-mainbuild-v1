"""Pure-read diagnostic helpers for operational hygiene.

find_orphan_questions  — pyq_questions with zero pyq_options children.
find_stuck_documents   — document_assets stuck in 'processing' > age_minutes.
find_stuck_text_extract_jobs — document_processing_jobs text_extract rows
                               stuck in 'running' > age_minutes.

Mock content-readiness diagnostics (for mock-generation gating). These are a
pure-read family that report the raw shape of the question corpus so an
operator can decide whether an exam is mock-ready. They never decide which
status value or source signal is authoritative — that vocabulary is
discovered by ``status_value_census`` and PASSED IN to the depth/verdict
helpers, never hardcoded here:

    status_value_census        — distinct reviewer/trust status value→count
                                 maps across the mock + pyq + coverage tables.
    section_structure_completeness — per exam_phase_section authored-structure
                                 completeness (question_count/marks/duration).
    selectable_mcq_depth       — selectable mock_question_bank depth grouped by
                                 subject/topic/difficulty, segmenting current
                                 items OUT of the base pool.
    source_distribution        — counts by the three (possibly disagreeing)
                                 provenance signals.
    verified_pyq_tag_depth     — verified pyq topic-tag depth by topic/role.
    locked_coverage_count      — exam_topic_coverage counts by status & section.
    readiness_verdict          — pure verdict over the above; thresholds are
                                 PARAMETERS, never baked in.

All functions accept a Supabase admin client and return plain dicts.
No writes are performed here; action endpoints live in the API layer.
"""
from __future__ import annotations

import logging
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from app.common.pagination import IN_CHUNK, in_chunks
from app.db.utils import execute_or_raise
from app.exam_intelligence.topic_tree import parent_map, read_active_topics, with_ancestors
from app.exam_intelligence.authored_scope import (
    shared_pool_source,
    apply_authored_filters,
    authored_rows_for_exam,
    is_other_tier_row,
)

logger = logging.getLogger("career_copilot.exam_intelligence.diagnostics")

# Mock question types that count as selectable answerable items for GENERATED
# mocks / readiness. Restricted to MCQ only. 'msq' has no scorer, so admitting
# it would let the selector pick questions the scorer silently mis-scores.
# 'integer' is scored (mock_engine._grade_numeric_response) and served in TOPIC
# practice since IMP-NUM-2 (pyq_practice._AUTHORED_QUESTION_TYPES), but stays
# out of generated mocks on purpose: this tuple sizes every template's readiness
# pool and selector, so admitting it would change the pools, counts and picks of
# existing templates. Both remain authorable enum values (migration 135:
# 'mcq','integer','msq'). See docs/study_os/
# mock-engine-v2-study-os-integration.md §4a / D1.
_SELECTABLE_QUESTION_TYPES = ("mcq",)

# Coverage-lifecycle status that gates the Study OS planner. This is a fixed
# domain enum from migration 030 (exam_topic_coverage.reviewer_status), NOT a
# discovered/assumed value — see AGENTS.md Patterns and Lessons #11 ("only
# `locked` rows feed competition_context"). It indexes raw census output; it is
# not a threshold.
_COVERAGE_LOCKED_STATUS = "locked"

# JSON-safe bucket key for a NULL grouping value (e.g. a coverage row with no
# section_id — phase/topic-level coverage, which the CMS write path allows).
_NULL_BUCKET = "<null>"

# E2E Playwright fixtures (app/supabase/seeds/e2e_fixtures.sql) tag their
# mock_question_bank rows with this source_type. They are deliberately
# 'published' so the E2E fixed-id selector can load them, but they are NOT real
# catalogue content — so the production readiness depth must exclude them by
# construction, never counting a test fixture toward an exam's mock-readiness.
_E2E_FIXTURE_SOURCE_TYPE = "e2e_fixture"


def find_orphan_questions(
    sb, *, exam_id: str | None = None, limit: int = 200
) -> list[dict]:
    """Return pyq_questions rows that have no corresponding pyq_options rows.

    Performs three cheap point-reads rather than a raw SQL NOT EXISTS so the
    logic works with the PostgREST / SBStub query interface.
    """
    paper_q = sb.table("pyq_papers").select("id, exam_id, year, exam_cycle_id")
    if exam_id:
        paper_q = paper_q.eq("exam_id", exam_id)
    papers = paper_q.execute().data or []
    paper_map: dict[str, dict] = {p["id"]: p for p in papers}
    if not paper_map:
        return []

    def _newest_questions():
        return (
            sb.table("pyq_questions")
            .select("id, pyq_paper_id, question_number, created_at")
            .order("created_at", desc=True)
            .limit(limit)
        )

    if exam_id:
        # The newest ``limit`` of each batch, then the newest ``limit`` overall.
        questions = in_chunks(
            paper_map, lambda batch: _newest_questions().in_("pyq_paper_id", batch).execute()
        )
        questions.sort(key=lambda q: str(q.get("created_at") or ""), reverse=True)
        questions = questions[:limit]
    else:
        questions = _newest_questions().execute().data or []
    if not questions:
        return []

    q_ids = [q["id"] for q in questions]
    opts = (
        in_chunks(q_ids, lambda batch: (
            sb.table("pyq_options")
            .select("question_id")
            .in_("question_id", batch)
            .execute()
            .data
        ))
        or []
    )
    has_options = {o["question_id"] for o in opts}

    result = []
    for q in questions:
        if q["id"] not in has_options:
            paper = paper_map.get(q.get("pyq_paper_id") or "", {})
            result.append(
                {
                    "id": q["id"],
                    "pyq_paper_id": q.get("pyq_paper_id"),
                    "question_number": q.get("question_number"),
                    "created_at": q.get("created_at"),
                    "exam_id": paper.get("exam_id"),
                    "year": paper.get("year"),
                    "exam_cycle_id": paper.get("exam_cycle_id"),
                }
            )
    return result


def find_stuck_documents(
    sb, *, age_minutes: int = 30, limit: int = 200
) -> list[dict]:
    """Return document_assets rows in 'processing' status older than age_minutes."""
    cutoff = (
        datetime.now(timezone.utc) - timedelta(minutes=age_minutes)
    ).isoformat()
    return (
        sb.table("document_assets")
        .select("id, status, updated_at, created_at")
        .eq("status", "processing")
        .lt("updated_at", cutoff)
        .limit(limit)
        .execute()
        .data
        or []
    )


def find_stuck_text_extract_jobs(
    sb, *, age_minutes: int = 30, limit: int = 200
) -> list[dict]:
    """Return document_processing_jobs text_extract rows stuck in 'running'."""
    cutoff = (
        datetime.now(timezone.utc) - timedelta(minutes=age_minutes)
    ).isoformat()
    return (
        sb.table("document_processing_jobs")
        .select("id, job_type, status, started_at, document_id, error_code, error_message")
        .eq("job_type", "text_extract")
        .eq("status", "running")
        .lt("started_at", cutoff)
        .limit(limit)
        .execute()
        .data
        or []
    )


# ─────────────────────────────────────────────────────────────────────────────
# Mock content-readiness diagnostics
#
# These do grouping / OR-logic / segmentation in Python (like
# find_orphan_questions' NOT-EXISTS) rather than SQL aggregates, so they work
# against the PostgREST / SBStub query interface, which has no GROUP BY or OR.
# ─────────────────────────────────────────────────────────────────────────────


def usable_pool(same_tier: int, other_tier: int, count) -> int:
    """Rows a generated-mock section can actually draw (TIER-1).

    Same-tier rows always count. Other-tier rows only fill the shortfall up to
    the section's required ``count``: ``min(count, same_tier + other_tier)``
    when same-tier alone is short, else ``same_tier``. With no other-tier rows
    (every untiered exam) this is exactly ``same_tier`` — today's pool.
    """
    same_tier = int(same_tier or 0)
    other_tier = int(other_tier or 0)
    try:
        target = int(count) if count not in (None, "") else 0
    except (TypeError, ValueError):
        target = 0
    return same_tier + min(other_tier, max(0, target - same_tier))


def base_pool_rows(sb, *, exam_id: str, statuses, select: str) -> list[dict]:
    """The exam's own bank rows (``exam_id`` = exam), plus — for an exam in
    ``authored_scope.SHARED_POOL_SOURCES`` (SCOPE-UPSC-1: IFoS and CAPF AC) —
    the source exam's rows on the shared subjects, under the same filters.
    Shared by ``selectable_mcq_depth`` and ``mock_blueprint_selection._exam_base_pool``
    so selection ≡ readiness. Every other exam reads exactly its own rows.
    Strict: a failed source read raises, like the authored pool."""
    def own(eid: str, subject_ids: list[str] | None = None) -> list[dict]:
        def make():
            q = (
                sb.table("mock_question_bank")
                .select(select)
                .eq("exam_id", eid)
                .in_("reviewer_status", statuses)
                .in_("question_type", list(_SELECTABLE_QUESTION_TYPES))
                .or_(f"source_type.is.null,source_type.neq.{_E2E_FIXTURE_SOURCE_TYPE}")
            )
            return q.in_("subject_id", subject_ids) if subject_ids is not None else q
        return _fetch_all(make)

    rows = own(exam_id)
    source = shared_pool_source(sb, exam_id, strict=True)
    if source:
        source_exam_id, subject_ids = source
        seen = {r.get("id") for r in rows}
        rows = rows + [r for r in own(source_exam_id, subject_ids) if r.get("id") not in seen]
    return rows


def authored_pool_rows(sb, *, exam_id: str, statuses, include_other_tier: bool = False) -> list[dict]:
    """Multi-exam authored bank rows eligible for ``exam_id`` (REG-CORPUS-02).

    The base pool reads ``.eq("exam_id", exam_id)``; authored rows keep
    ``exam_id`` NULL and are scoped by their primary topic's
    ``metadata.exams`` instead (``authored_scope``). Shared by this depth count
    and ``mock_blueprint_selection._exam_base_pool`` so selection ≡ readiness
    (and the pattern-pack check, which reads that pool). Same status / type /
    fixture filters as the base read; ``[]`` for an exam with no topic-exam key
    and no body-agnostic section (no rows — no read is issued).

    Strict (PATTERN-DATA-1-FIX2): a failed read anywhere in the authored path
    (scope, mapping, pool, topics) RAISES ``DatabaseError``. A silently empty
    authored pool would read as "this exam has no authored questions".
    Body-agnostic eligibility counts every subject a section draws from
    (``exam_phase_section_subjects``, primary and secondary).

    Tier (REG-CORPUS-04, TIER-1): by default only authored rows of the exam's
    own tier (``authored_scope.EXAM_TIERS``) plus untiered rows are returned.
    ``include_other_tier`` (the generated-mock base pool and readiness depth)
    adds the rows of the exam's fallback tier (``authored_scope.TIER_FALLBACK``:
    officer → foundation only), each tagged ``authored_scope.OTHER_TIER_KEY``.
    They only ever fill a section whose same-tier pool is short of its count
    (``mock_blueprint_selection``; ``usable_pool``). A foundation exam gets no
    officer rows either way, so an SSC CGL mock never draws an officer-tier row.
    """
    statuses = list(statuses or [])
    if not statuses:
        return []
    return authored_rows_for_exam(
        sb,
        exam_id,
        lambda: _fetch_all(
            lambda: apply_authored_filters(
                sb.table("mock_question_bank")
                .select(
                    "id, exam_id, subject_id, topic_id, microtopic_id, difficulty, "
                    "question_type, reviewer_status, is_current, is_current_based, "
                    "valid_until, source_type, source_kind, pyq_question_id, metadata"
                )
                .in_("reviewer_status", statuses)
                .in_("question_type", list(_SELECTABLE_QUESTION_TYPES))
                .or_(f"source_type.is.null,source_type.neq.{_E2E_FIXTURE_SOURCE_TYPE}")
            )
        ),
        same_tier_only=not include_other_tier,
        tag_other_tier=include_other_tier,
        strict=True,
    )


def _fetch_all(make_query, *, page_size: int = 1000) -> list[dict]:
    """Page through a PostgREST select so corpus totals are never silently
    capped at the server's default row limit.

    ``make_query`` is a zero-arg factory returning a fresh query (select +
    filters, no range) for each page, so each page is an independent request.
    Pages until a short page (< ``page_size``) is returned. The SBStub ignores
    ``.range()`` and returns all matching rows on the first call, which is
    < page_size for test fixtures, so the loop terminates after one iteration.
    """
    rows: list[dict] = []
    start = 0
    while True:
        page = (
            make_query()
            .range(start, start + page_size - 1)
            .execute()
            .data
            or []
        )
        rows.extend(page)
        if len(page) < page_size:
            break
        start += page_size
    return rows


def section_subject_ids(sb, sections: list[dict]) -> dict:
    """``{section_id: [subject_id, ...]}`` — the subjects each section draws
    from (PATTERN-DATA-1 ``exam_phase_section_subjects``), primary first.

    One paged read for the given sections (callers pass one phase's sections).
    A section with no mapping rows falls back to ``[section.subject_id]``, so an
    unmapped section reads exactly as before the mapping existed. A failed read
    RAISES (``DatabaseError``): a silently empty mapping would narrow every
    mixed section to its primary subject.
    """
    section_ids = sorted({str(s["section_id"]) for s in sections if s.get("section_id")})
    rows: list[dict] = []
    for chunk in _chunked(section_ids):
        rows.extend(execute_or_raise(
            "exam_phase_section_subjects.select",
            lambda chunk=chunk: _fetch_all(
                lambda: sb.table("exam_phase_section_subjects")
                .select("section_id, subject_id, is_primary")
                .in_("section_id", chunk)
            ),
        ))
    mapped: dict = defaultdict(list)
    for r in sorted(rows, key=lambda r: (not r.get("is_primary"), str(r.get("subject_id")))):
        mapped[str(r.get("section_id"))].append(r.get("subject_id"))
    out: dict = {}
    for s in sections:
        sid = s.get("section_id")
        if sid is None:
            continue
        out[sid] = mapped.get(str(sid)) or [s.get("subject_id")]
    return out


def _chunked(items: list, size: int = IN_CHUNK) -> list[list]:
    """Split an id list into chunks so a large ``in_(...)`` filter does not
    exceed PostgREST's URL length limit. Empty input yields no chunks.
    """
    return [items[i : i + size] for i in range(0, len(items), size)]


def _count_by(rows: list[dict], key: str) -> dict:
    """Return a raw {distinct value → count} map for ``key`` over ``rows``.

    NULLs are reported under the string ``"<null>"`` so the map is
    JSON-serialisable and the absence of a value is visible rather than dropped.
    """
    counter: Counter = Counter()
    for r in rows:
        val = r.get(key)
        counter[_NULL_BUCKET if val is None else val] += 1
    return dict(counter)


def _not_expired(valid_until, now_iso: str) -> bool:
    """Mirror ``valid_until IS NULL OR valid_until > now()`` as a Python guard.

    ISO-8601 date/timestamp strings sort lexically, so a string compare matches
    Postgres ordering for both the ``date`` and ``timestamptz`` shapes that
    migrations 136/159 left on this column.
    """
    if valid_until in (None, ""):
        return True
    return str(valid_until) > now_iso


def status_value_census(sb) -> dict:
    """Discover the ACTUAL status vocabulary before anything downstream gates.

    Returns the raw distinct-value→count map for each status column the
    readiness audit depends on. Does NOT assume 'published'/'verified'/'live' —
    it reports whatever exists so the caller can pass the right values into
    ``selectable_mcq_depth`` / ``verified_pyq_tag_depth``.
    """
    columns = [
        ("mock_question_bank", "reviewer_status"),
        ("pyq_questions", "reviewer_status"),
        ("pyq_question_topic_tags", "reviewer_status"),
        ("pyq_papers", "trust_status"),
        ("exam_topic_coverage", "reviewer_status"),
    ]
    census: dict = {}
    for table, column in columns:
        rows = _fetch_all(lambda t=table, c=column: sb.table(t).select(c))
        census[f"{table}.{column}"] = _count_by(rows, column)
    return census


def list_exam_phases(sb, exam_id: str, *, exam_phase_id: str | None = None) -> list[dict]:
    """Return the exam's phases (or just the one named by ``exam_phase_id``).

    Ordered by phase_order so the report surfaces phases in exam sequence.
    """
    phases = _fetch_all(
        lambda: sb.table("exam_phases")
        .select("id, exam_id, phase_name, phase_slug, phase_order")
        .eq("exam_id", exam_id)
    )
    if exam_phase_id:
        phases = [p for p in phases if p.get("id") == exam_phase_id]
    phases.sort(key=lambda p: (p.get("phase_order") if p.get("phase_order") is not None else 0))
    return phases


def section_structure_completeness(
    sb, exam_id: str, *, exam_phase_id: str | None = None
) -> dict:
    """Per-section authored-structure completeness, scoped to one phase if given.

    Joins exam → exam_phases (exam_id) → exam_phase_sections and flags each
    section that is missing question_count / marks / duration_mins. When
    ``exam_phase_id`` is supplied, only that phase's sections are returned
    (mock structure is phase-level, so the caller scopes per phase).

    Duration uses a phase fallback: a common-timer phase sets
    ``exam_phases.duration_mins`` and leaves the per-section ``duration_mins``
    NULL by design, so a section's duration counts as present when EITHER the
    section or its parent phase carries one (``duration_source`` records which).
    """
    phases = _fetch_all(
        lambda: sb.table("exam_phases")
        .select(
            "id, exam_id, phase_name, phase_slug, duration_mins, "
            "total_questions, total_marks, negative_marking, metadata"
        )
        .eq("exam_id", exam_id)
    )
    if exam_phase_id:
        phases = [p for p in phases if p.get("id") == exam_phase_id]
    phase_ids = [p["id"] for p in phases]
    phase_duration = {p["id"]: p.get("duration_mins") for p in phases}
    phase_by_id = {p["id"]: p for p in phases}
    if not phase_ids:
        return {
            "exam_id": exam_id,
            "exam_phase_id": exam_phase_id,
            "phase_count": 0,
            "section_count": 0,
            "sections": [],
            "sections_missing_structure": 0,
        }

    sections = _fetch_all(
        lambda: sb.table("exam_phase_sections")
        .select(
            "id, exam_phase_id, subject_id, section_label, "
            "question_count, marks, duration_mins, sort_order, "
            "negative_marking, metadata, selection_kind, elective_group"
        )
        .in_("exam_phase_id", phase_ids)
    )

    # Canonical subject metadata (slug / subject_group) for each section's
    # subject, so downstream family resolution (e.g. the bundle-driven GA
    # content exemption in readiness_verdict) reads governed taxonomy, not the
    # display label. Absent when the subjects table is unavailable → the fields
    # stay None and callers fall back to the ungoverned path.
    subject_ids = [s.get("subject_id") for s in sections if s.get("subject_id")]
    subj_by_id: dict = {}
    if subject_ids:
        subj_rows = _fetch_all(
            lambda: sb.table("subjects")
            .select("id, slug, subject_group")
            .in_("id", subject_ids)
        )
        subj_by_id = {r.get("id"): r for r in subj_rows}

    out_sections = []
    missing_total = 0
    for s in sections:
        missing = [
            field
            for field in ("question_count", "marks")
            if s.get(field) is None
        ]
        section_dur = s.get("duration_mins")
        phase_dur = phase_duration.get(s.get("exam_phase_id"))
        # PAPER-TIME-1: a section whose paper's time is stated for the paper
        # (metadata.paper_duration_mins, written by commit_pattern_pack 333)
        # shares that time with the paper's other sections.
        sec_meta = s.get("metadata") if isinstance(s.get("metadata"), dict) else {}
        paper_dur = sec_meta.get("paper_duration_mins")
        if section_dur is not None:
            duration_source = "section"
        elif paper_dur is not None:
            duration_source = "paper"
        elif phase_dur is not None:
            duration_source = "phase"  # common-timer phase covers the section
        else:
            duration_source = None
            missing.append("duration_mins")
        if missing:
            missing_total += 1
        subj = subj_by_id.get(s.get("subject_id")) or {}
        # MOCK-FIX-1: the live pattern's answer mode and marking, with the
        # phase-level fallbacks the marking resolver needs. answer_mode is the
        # section's own (metadata.answer_mode, written by commit_pattern_pack);
        # a section without one inherits the phase's only when the phase is
        # single-mode (objective / descriptive) — a "mixed" phase says nothing
        # about any one section. Absent on legacy rows (treated as objective).
        phase = phase_by_id.get(s.get("exam_phase_id")) or {}
        phase_meta = phase.get("metadata") if isinstance(phase.get("metadata"), dict) else {}
        phase_mode = phase_meta.get("answer_mode")
        if phase_mode not in ("objective", "descriptive"):
            phase_mode = None
        out_sections.append(
            {
                "answer_mode": sec_meta.get("answer_mode") or phase_mode,
                "negative_marking": s.get("negative_marking"),
                "marks_per_question_varies": sec_meta.get("marks_per_question_varies") is True,
                "phase_total_questions": phase.get("total_questions"),
                "phase_total_marks": phase.get("total_marks"),
                "phase_negative_marking": phase.get("negative_marking"),
                "section_id": s.get("id"),
                "exam_phase_id": s.get("exam_phase_id"),
                "subject_id": s.get("subject_id"),
                "subject_slug": subj.get("slug"),
                "subject_group": subj.get("subject_group"),
                "section_label": s.get("section_label"),
                "question_count": s.get("question_count"),
                "marks": s.get("marks"),
                "duration_mins": section_dur,
                "duration_source": duration_source,
                # Only on papered sections: others read exactly as before.
                **({"paper_label": sec_meta.get("paper_label"), "paper_duration_mins": paper_dur}
                   if sec_meta.get("paper_label") is not None else {}),
                # PACK-SEL-1: only on elective / qualifying sections (migrations
                # 287 / 364); a compulsory section reads exactly as before.
                **({"selection_kind": s.get("selection_kind"), "elective_group": s.get("elective_group")}
                   if s.get("selection_kind") in ("elective", "qualifying") else {}),
                "missing": missing,
                "complete": not missing,
            }
        )
    out_sections.sort(key=lambda r: (r.get("section_label") or ""))
    return {
        "exam_id": exam_id,
        "exam_phase_id": exam_phase_id,
        "phase_count": len(phase_ids),
        "section_count": len(out_sections),
        "sections": out_sections,
        "sections_missing_structure": missing_total,
    }


def selectable_mcq_depth(
    sb, exam_id: str, selectable_statuses, *, now: datetime | None = None,
    topic_parents: dict | None = None,
) -> dict:
    """Selectable mock-question depth for one exam, base pool vs current pool.

    ``selectable_statuses`` is supplied by the caller (after reading
    ``status_value_census``) — never hardcoded. A row counts when its
    reviewer_status is in that set, its question_type is MCQ (the only
    generated-selectable type — ``_SELECTABLE_QUESTION_TYPES``; 'msq'/'integer'
    are excluded because the live scoring path is single-option only),
    it is not expired (valid_until NULL or in the future), and it is not an E2E
    test fixture (``source_type = 'e2e_fixture'`` is excluded by construction).

    Current-affairs items (is_current OR is_current_based) are segmented INTO a
    separate ``current_depth`` and kept OUT of ``base_depth`` so the durable
    pool is never inflated by time-bound questions.

    SCOPE: this read is EXAM-level. ``mock_question_bank`` has no phase column
    (only exam_id / subject_id / topic_id), so depth cannot be filtered by
    exam_phase_id directly. Phase/section attribution is INDIRECT: a section's
    pool is the depth of the subject_ids that belong to that phase's
    exam_phase_sections. ``readiness_verdict`` performs that section→subject→
    bank attribution; ``pool_scope`` records that the pool is subject-level.

    ``topic_parents`` (``topic_tree.parent_map``, MOCK-SIZE-2): the per-node
    counts then also credit each row once to every ancestor of its topics, so a
    topic's count is the whole subtree a test on it draws from. Nothing else in
    the result reads it.
    """
    statuses = list(selectable_statuses or [])
    now_iso = (now or datetime.now(timezone.utc)).isoformat()
    base: dict = {
        "exam_id": exam_id,
        "selectable_statuses": statuses,
        "scope": "exam",
        "pool_scope": "subject",
        "attribution": "per-section via subject_id; mock_question_bank has no "
        "phase column",
        "base_depth": [],
        "current_depth": [],
        "base_total": 0,
        "current_total": 0,
    }
    if not statuses:
        return base

    rows = base_pool_rows(
        sb, exam_id=exam_id, statuses=statuses,
        select=(
            "id, exam_id, subject_id, topic_id, microtopic_id, difficulty, "
            "question_type, reviewer_status, is_current, is_current_based, "
            "valid_until, pyq_question_id"
        ),
    )
    rows = rows + authored_pool_rows(sb, exam_id=exam_id, statuses=statuses, include_other_tier=True)

    # Active-lineage guard (belt-and-suspenders): pyq-derived questions must
    # have an active projection even if reviewer_status was not downgraded.
    pyq_rows = [r for r in rows if r.get("pyq_question_id")]
    active_mock_ids: set[str] = set()
    if pyq_rows:
        try:
            proj_rows = (
                sb.table("pyq_mock_question_projections")
                .select("mock_question_id")
                .eq("sync_status", "active")
                .execute()
                .data
            ) or []
            active_mock_ids = {p["mock_question_id"] for p in proj_rows}
        except Exception:
            logger.warning(
                "pyq_mock_question_projections query failed; "
                "excluding all pyq-derived questions from depth count (fail-closed)"
            )

    base_groups: dict = defaultdict(int)
    current_groups: dict = defaultdict(int)
    other_groups: dict = defaultdict(int)
    # MOCK-SIZE-1: base rows per topic NODE — a row counts once for its topic
    # and once for its microtopic — the pool a one-topic test draws from.
    node_groups: dict = defaultdict(lambda: [0, 0])
    # MOCK-SIZE-1-FIX1 (X3): the same per node, split by difficulty band (a
    # missing or unknown tag counts as medium, as the fixed-test draw does).
    node_band_groups: dict = defaultdict(lambda: [0, 0])
    base_total = 0
    current_total = 0
    other_total = 0
    for r in rows:
        if not _not_expired(r.get("valid_until"), now_iso):
            continue
        # Skip pyq-derived questions with no active projection.
        if r.get("pyq_question_id") and r.get("id") not in active_mock_ids:
            continue
        gkey = (r.get("subject_id"), r.get("topic_id"), r.get("difficulty"))
        is_current = bool(r.get("is_current")) or bool(r.get("is_current_based"))
        if not is_current:
            tier = 1 if is_other_tier_row(r) else 0
            row_band = r.get("difficulty") if r.get("difficulty") in _BANDS else "medium"
            nodes = {r.get("topic_id"), r.get("microtopic_id")} - {None}
            if topic_parents:
                nodes = with_ancestors(nodes, topic_parents)
            for node in nodes:
                node_groups[(r.get("subject_id"), node)][tier] += 1
                node_band_groups[(r.get("subject_id"), node, row_band)][tier] += 1
        if is_current:
            current_groups[gkey] += 1
            current_total += 1
        elif is_other_tier_row(r):
            other_groups[gkey] += 1
            other_total += 1
        else:
            base_groups[gkey] += 1
            base_total += 1

    def _emit(groups: dict) -> list[dict]:
        return [
            {
                "subject_id": subject_id,
                "topic_id": topic_id,
                "difficulty": difficulty,
                "count": count,
            }
            for (subject_id, topic_id, difficulty), count in sorted(
                groups.items(), key=lambda kv: (str(kv[0]),)
            )
        ]

    base["base_depth"] = _emit(base_groups)
    base["current_depth"] = _emit(current_groups)
    base["base_total"] = base_total
    base["current_total"] = current_total
    base["base_node_depth"] = [
        {"subject_id": subject_id, "topic_id": node, "same_tier": same, "other_tier": other}
        for (subject_id, node), (same, other) in sorted(
            node_groups.items(), key=lambda kv: (str(kv[0]),)
        )
    ]
    base["base_node_band_depth"] = [
        {"subject_id": subject_id, "topic_id": node, "band": row_band,
         "same_tier": same, "other_tier": other}
        for (subject_id, node, row_band), (same, other) in sorted(
            node_band_groups.items(), key=lambda kv: (str(kv[0]),)
        )
    ]
    if other_total:
        # TIER-1: other-tier authored rows (fallback only), kept OUT of
        # base_depth. Present only when the exam has such rows, so every other
        # exam's depth reads exactly as before.
        base["base_other_tier_depth"] = _emit(other_groups)
        base["base_other_tier_total"] = other_total
    return base


def _segment_source_distribution(sb, rows: list[dict]) -> dict:
    """Compute the three provenance signal maps over one segment of bank rows."""
    seg = {
        "by_bank_source_type": _count_by(rows, "source_type"),
        "by_bank_source_kind": _count_by(rows, "source_kind"),
        "by_sources_table_source_kind": {},
    }
    question_ids = [r["id"] for r in rows if r.get("id")]
    source_counts: Counter = Counter()
    for chunk in _chunked(question_ids):
        source_rows = _fetch_all(
            lambda c=chunk: sb.table("mock_question_sources")
            .select("question_id, source_kind")
            .in_("question_id", c)
        )
        source_counts.update(_count_by(source_rows, "source_kind"))
    seg["by_sources_table_source_kind"] = dict(source_counts)
    return seg


def source_distribution(
    sb, exam_id: str, selectable_statuses, *, now: datetime | None = None
) -> dict:
    """Provenance-signal counts over the SAME eligible pool as
    ``selectable_mcq_depth``, segmented into base and current.

    The eligible-pool filter is identical to ``selectable_mcq_depth``:
    reviewer_status IN ``selectable_statuses`` (passed in, never hardcoded),
    MCQ question_type only (``_SELECTABLE_QUESTION_TYPES``), and not expired
    (valid_until NULL or future).
    Current-affairs items (is_current OR is_current_based) are reported in
    ``current_source_distribution`` and kept OUT of
    ``base_source_distribution``.

    Each segment reports all THREE signals independently (they may disagree;
    authority is the caller's call):
      - mock_question_bank.source_type
      - mock_question_bank.source_kind  (in-row, added migration 161)
      - mock_question_sources.source_kind (join table, migration 136)
    """
    statuses = list(selectable_statuses or [])
    empty = {
        "by_bank_source_type": {},
        "by_bank_source_kind": {},
        "by_sources_table_source_kind": {},
    }
    out = {
        "exam_id": exam_id,
        "selectable_statuses": statuses,
        "base_source_distribution": dict(empty),
        "current_source_distribution": dict(empty),
    }
    if not statuses:
        return out

    now_iso = (now or datetime.now(timezone.utc)).isoformat()
    rows = _fetch_all(
        lambda: sb.table("mock_question_bank")
        .select(
            "id, source_type, source_kind, question_type, "
            "is_current, is_current_based, valid_until"
        )
        .eq("exam_id", exam_id)
        .in_("reviewer_status", statuses)
        .in_("question_type", list(_SELECTABLE_QUESTION_TYPES))
        .or_(f"source_type.is.null,source_type.neq.{_E2E_FIXTURE_SOURCE_TYPE}")
    )

    base_rows: list[dict] = []
    current_rows: list[dict] = []
    for r in rows:
        if not _not_expired(r.get("valid_until"), now_iso):
            continue
        if bool(r.get("is_current")) or bool(r.get("is_current_based")):
            current_rows.append(r)
        else:
            base_rows.append(r)

    out["base_source_distribution"] = _segment_source_distribution(sb, base_rows)
    out["current_source_distribution"] = _segment_source_distribution(sb, current_rows)
    return out


def verified_pyq_tag_depth(
    sb, exam_id: str, verified_status: str, *, exam_phase_id: str | None = None
) -> dict:
    """Verified pyq topic-tag depth, grouped by topic + tag role.

    All three lifecycle gates (pyq_papers.trust_status,
    pyq_questions.reviewer_status, pyq_question_topic_tags.reviewer_status) are
    filtered to ``verified_status`` — the verified-equivalent value surfaced by
    ``status_value_census``, PASSED IN, never hardcoded. When ``exam_phase_id``
    is supplied, papers are scoped via pyq_papers.exam_phase_id (pyq is
    phase-level).
    """
    out = {
        "exam_id": exam_id,
        "exam_phase_id": exam_phase_id,
        "verified_status": verified_status,
        "depth": [],
        "total": 0,
    }
    if not verified_status:
        return out

    def _papers_query():
        q = (
            sb.table("pyq_papers")
            .select("id, exam_id, exam_phase_id, trust_status")
            .eq("exam_id", exam_id)
            .eq("trust_status", verified_status)
        )
        if exam_phase_id:
            q = q.eq("exam_phase_id", exam_phase_id)
        return q

    papers = _fetch_all(_papers_query)
    paper_ids = [p["id"] for p in papers]
    if not paper_ids:
        return out

    questions: list[dict] = []
    for chunk in _chunked(paper_ids):
        questions += _fetch_all(
            lambda c=chunk: sb.table("pyq_questions")
            .select("id, pyq_paper_id, reviewer_status")
            .in_("pyq_paper_id", c)
            .eq("reviewer_status", verified_status)
        )
    question_ids = [q["id"] for q in questions]
    if not question_ids:
        return out

    groups: dict = defaultdict(int)
    for chunk in _chunked(question_ids):
        tags = _fetch_all(
            lambda c=chunk: sb.table("pyq_question_topic_tags")
            .select("question_id, topic_id, tag_role, reviewer_status")
            .in_("question_id", c)
            .eq("reviewer_status", verified_status)
        )
        for t in tags:
            groups[(t.get("topic_id"), t.get("tag_role"))] += 1

    out["depth"] = [
        {"topic_id": topic_id, "tag_role": tag_role, "count": count}
        for (topic_id, tag_role), count in sorted(
            groups.items(), key=lambda kv: (str(kv[0][0]), str(kv[0][1]))
        )
    ]
    out["total"] = sum(groups.values())
    return out


def locked_coverage_count(
    sb, exam_id: str, *, exam_phase_id: str | None = None
) -> dict:
    """exam_topic_coverage counts, by status and per section.

    Reports the raw breakdown (locked vs reviewed vs pending vs …) so the
    caller decides what "locked enough" means. ``by_section`` is a nested
    {section_id → {status → count}} map so ``readiness_verdict`` can resolve
    locked depth per section. When ``exam_phase_id`` is supplied, coverage is
    scoped via exam_topic_coverage.exam_phase_id (coverage is phase-level).
    """
    def _coverage_query():
        q = (
            sb.table("exam_topic_coverage")
            .select("id, exam_id, exam_phase_id, section_id, reviewer_status")
            .eq("exam_id", exam_id)
        )
        if exam_phase_id:
            q = q.eq("exam_phase_id", exam_phase_id)
        return q

    rows = _fetch_all(_coverage_query)
    by_status = _count_by(rows, "reviewer_status")
    by_section: dict = defaultdict(lambda: defaultdict(int))
    for r in rows:
        section_id = r.get("section_id")
        skey = _NULL_BUCKET if section_id is None else section_id
        status = r.get("reviewer_status")
        by_section[skey][_NULL_BUCKET if status is None else status] += 1
    return {
        "exam_id": exam_id,
        "exam_phase_id": exam_phase_id,
        "by_status": by_status,
        "by_section": {sid: dict(counts) for sid, counts in by_section.items()},
        "total": len(rows),
    }


def readiness_verdict(
    structure: dict,
    mcq_depth: dict,
    coverage: dict,
    *,
    min_per_section: int,
    min_locked_coverage: int,
    section_subjects: dict | None = None,
) -> dict:
    """Pure verdict over the structure/depth/coverage signals.

    Thresholds are PARAMETERS — there is deliberately no default in the body.
    Emits one verdict per (exam, section):
      - blocked: no_sections | no_objective_sections | missing_structure |
        duration_missing | no_locked_coverage | mixed_section_unsupported | marks_missing |
        negative_marking_missing | marks_per_question_varies |
        negative_marking_invalid
        (MOCK-FIX-1: descriptive sections are EXCLUDED — they are never part of
        a generated MCQ mock, so they emit no verdict at all. The marking codes
        come from ``study_os.marking.resolve_section_marking`` over the live
        pattern; there is no default penalty.)
      - thin_bank: thin_mcq_pool (structure + coverage OK, pool too shallow)
      - structural_only: a bundle-driven General Awareness section (the
        ``general_awareness`` SubjectRuntimePolicy family). GA content is sourced
        from current-affairs BUNDLES, not the durable ``mock_question_bank`` or
        locked ``exam_topic_coverage``, so the durable coverage/base-pool gates
        do not apply — the section is EXEMPT from ``no_locked_coverage`` /
        ``thin_mcq_pool`` and only genuine ``missing_structure`` can still block
        it. Tracked in ``summary.structural_only`` (a distinct bucket, so it
        never inflates ready/thin/blocked). Bundle availability is judged on the
        current-affairs path, not here.
      - ready: none of the above

    Pool depth is attributed to a section by its subjects — the
    ``section_subjects`` mapping (``section_subject_ids``: a section drawing
    from several subjects sums their depth) or, for a section the mapping does
    not name, its own subject_id — using the BASE pool —
    current-affairs items are excluded from the durable readiness check. The
    emitted ``pool_scope: "subject"`` records that the base pool is subject-
    level, NOT section-selector level (the bank has no phase/section column).

    TIER-1: per section ``same_tier`` (today's pool: exam-owned rows, untiered
    and same-tier authored rows), ``other_tier`` (the other tier's authored
    rows) and ``usable`` = ``usable_pool(same_tier, other_tier, question_count)``.
    ``base_pool`` is ``usable``, and the thin check runs on it. The three keys
    are emitted when the depth carries ``base_other_tier_depth`` (the exam has
    other-tier rows); otherwise ``base_pool`` is today's pool unchanged.

    Locked coverage is counted as section-attributed rows PLUS phase-level
    (section_id NULL) rows: phase/topic-level coverage applies to every section
    in the phase, so a section is not blocked for ``no_locked_coverage`` when
    the phase carries locked coverage without a concrete section_id. ``coverage``
    is expected to be phase-scoped (as the assembler provides), so its NULL
    bucket is this phase's phase-level coverage.
    """
    # Local import (leaf module, stdlib-only), same pattern as the GA policy below.
    from app.study_os.mock_modes import REASON_DURATION_MISSING
    from app.study_os.marking import (
        REASON_NO_OBJECTIVE_SECTIONS,
        MARKING_REASONS,
        is_descriptive,
        resolve_section_marking,
    )

    exam_id = structure.get("exam_id")
    exam_phase_id = structure.get("exam_phase_id")
    all_sections = structure.get("sections") or []
    # Descriptive sections never enter a generated MCQ mock: excluded here and
    # from every marking check.
    sections = [s for s in all_sections if not is_descriptive(s.get("answer_mode"))]

    if not sections:
        return {
            "exam_id": exam_id,
            "exam_phase_id": exam_phase_id,
            "pool_scope": "subject",
            "thresholds": {
                "min_per_section": min_per_section,
                "min_locked_coverage": min_locked_coverage,
            },
            "sections": [
                {
                    "section_id": None,
                    "subject_id": None,
                    "section_label": None,
                    "verdict": "blocked",
                    "reasons": [
                        REASON_NO_OBJECTIVE_SECTIONS if all_sections else "no_sections"
                    ],
                    "base_pool": 0,
                    "locked_coverage": 0,
                }
            ],
            "summary": {"ready": 0, "thin_bank": 0, "blocked": 1, "structural_only": 0},
        }

    # Base pool per subject (durable pool only; current items excluded upstream).
    pool_by_subject: dict = defaultdict(int)
    for grp in mcq_depth.get("base_depth") or []:
        pool_by_subject[grp.get("subject_id")] += grp.get("count", 0)
    # TIER-1: other-tier authored rows fill only a short section (usable_pool).
    other_by_subject: dict = defaultdict(int)
    for grp in mcq_depth.get("base_other_tier_depth") or []:
        other_by_subject[grp.get("subject_id")] += grp.get("count", 0)
    report_tiers = "base_other_tier_depth" in mcq_depth

    coverage_by_section = coverage.get("by_section") or {}
    # Phase-level (section_id NULL) locked coverage applies to every section.
    phase_level_locked = (coverage_by_section.get(_NULL_BUCKET) or {}).get(
        _COVERAGE_LOCKED_STATUS, 0
    )

    # Local import (leaf module, stdlib-only) — avoids importing the study_os
    # package machinery at diagnostics import time while keeping the GA-family
    # taxonomy authority in one place.
    from app.study_os.subject_runtime_policy import (
        FAMILY_GENERAL_AWARENESS,
        family_for_subject,
    )

    results = []
    summary = {"ready": 0, "thin_bank": 0, "blocked": 0, "structural_only": 0}
    for s in sections:
        section_id = s.get("section_id")
        subject_id = s.get("subject_id")
        mapped_subjects = (section_subjects or {}).get(section_id) or [subject_id]
        same_tier = sum(pool_by_subject.get(sid, 0) for sid in mapped_subjects)
        other_tier = sum(other_by_subject.get(sid, 0) for sid in mapped_subjects)
        base_pool = usable_pool(same_tier, other_tier, s.get("question_count"))
        locked = (coverage_by_section.get(section_id) or {}).get(
            _COVERAGE_LOCKED_STATUS, 0
        ) + phase_level_locked

        # Bundle-driven GA sections are content-exempt: their questions come from
        # current-affairs bundles, not the durable bank/coverage this verdict
        # gates on. Exempt them from no_locked_coverage / thin_mcq_pool; only a
        # genuine structural gap (missing_structure) can still block them.
        is_bundle_ga = (
            family_for_subject(
                slug=s.get("subject_slug"), subject_group=s.get("subject_group")
            )
            == FAMILY_GENERAL_AWARENESS
        )

        reasons = []
        # Section marks have a phase fallback (resolve_section_marking), so a
        # missing section ``marks`` is judged there (marks_missing), not here.
        # INV-MOCK-READY-01 D5: a section with no time on itself, its paper or
        # its phase is ``duration_missing`` (the learner's timing message), not
        # ``missing_structure`` too; the structure report still lists it.
        missing = s.get("missing") or []
        if [f for f in missing if f not in ("marks", "duration_mins")]:
            reasons.append("missing_structure")
        if "duration_mins" in missing:
            reasons.append(REASON_DURATION_MISSING)
        marking = resolve_section_marking(s)
        reasons.extend(marking["reasons"])
        if not is_bundle_ga:
            if locked < min_locked_coverage:
                reasons.append("no_locked_coverage")
            if base_pool < min_per_section:
                reasons.append("thin_mcq_pool")

        blocking = {"missing_structure", REASON_DURATION_MISSING, "no_locked_coverage", *MARKING_REASONS}
        if blocking & set(reasons):
            verdict = "blocked"
        elif "thin_mcq_pool" in reasons:
            verdict = "thin_bank"
        elif is_bundle_ga:
            verdict = "structural_only"
            reasons.append("content_bundle_sourced")
        else:
            verdict = "ready"
        summary[verdict] += 1

        entry = {
            "section_id": section_id,
            "subject_id": subject_id,
            "section_label": s.get("section_label"),
            "verdict": verdict,
            "reasons": reasons,
            "base_pool": base_pool,
            "locked_coverage": locked,
            "marks_per_correct": marking["marks_per_correct"],
            "marks_per_wrong": marking["marks_per_wrong"],
        }
        if report_tiers:
            entry.update({"same_tier": same_tier, "other_tier": other_tier, "usable": base_pool})
        results.append(entry)

    return {
        "exam_id": exam_id,
        "exam_phase_id": exam_phase_id,
        "pool_scope": "subject",
        "thresholds": {
            "min_per_section": min_per_section,
            "min_locked_coverage": min_locked_coverage,
        },
        "sections": results,
        "summary": summary,
    }


_BANDS = ("easy", "medium", "hard")


def _band_of(value) -> str:
    return value if value in _BANDS else "medium"


def fixed_test_readiness(
    structure: dict, mcq_depth: dict, *, section_subjects: dict | None = None
) -> list[dict]:
    """MOCK-SIZE-1 (M8): can each objective section serve the two fixed tests?

    Pure, over the same depth the verdict reads. Per section:
    ``subject_25`` — ``{needs, available, ready, reasons}`` over the section's
    whole pool; ``topic_10`` — one such entry per topic node that has at least
    one question (``topic_id`` is a topic or a microtopic id; a topic's entry
    covers its descendants when the depth was read with ``topic_parents``).
    ``available`` is
    ``usable_pool`` (same tier, then the other tier up to the shortfall).
    Below the size the reason is ``needs_25`` / ``needs_10``. Structure,
    coverage and marking are judged by ``readiness_verdict``, not here.
    """
    from app.study_os.marking import is_descriptive
    from app.study_os.mock_modes import (
        TEST_DIFFICULTY_MIX,
        TEST_NEEDS_REASON,
        TEST_QUESTION_COUNT,
        TEST_SUBJECT,
        TEST_TOPIC,
    )

    same_by_subject: dict = defaultdict(int)
    for grp in mcq_depth.get("base_depth") or []:
        same_by_subject[grp.get("subject_id")] += grp.get("count", 0)
    other_by_subject: dict = defaultdict(int)
    for grp in mcq_depth.get("base_other_tier_depth") or []:
        other_by_subject[grp.get("subject_id")] += grp.get("count", 0)
    nodes_by_subject: dict = defaultdict(list)
    for grp in mcq_depth.get("base_node_depth") or []:
        nodes_by_subject[grp.get("subject_id")].append(grp)
    # MOCK-SIZE-1-FIX1 (X3): band splits, per subject and per topic node.
    subject_bands: dict = defaultdict(lambda: [0, 0])
    for grp in mcq_depth.get("base_depth") or []:
        subject_bands[(grp.get("subject_id"), _band_of(grp.get("difficulty")))][0] += grp.get("count", 0)
    for grp in mcq_depth.get("base_other_tier_depth") or []:
        subject_bands[(grp.get("subject_id"), _band_of(grp.get("difficulty")))][1] += grp.get("count", 0)
    node_bands: dict = defaultdict(lambda: [0, 0])
    for grp in mcq_depth.get("base_node_band_depth") or []:
        key = (grp.get("subject_id"), grp.get("topic_id"), grp.get("band"))
        node_bands[key][0] += grp.get("same_tier", 0)
        node_bands[key][1] += grp.get("other_tier", 0)

    def entry(kind: str, same: int, other: int, bands: dict | None = None) -> dict:
        needs = TEST_QUESTION_COUNT[kind]
        available = usable_pool(same, other, needs)
        out = {
            "needs": needs,
            "available": available,
            "ready": available >= needs,
            "reasons": [] if available >= needs else [TEST_NEEDS_REASON[kind]],
        }
        if bands is not None:
            # Rows per band the draw may choose from after TIER-1: the same
            # tier only while it covers the size, else both tiers (the other
            # tier then fills up to the size, picked by the mix). MOCK-SIZE-2
            # (T2): the easy band also opens to the other tier whenever the
            # same tier's easy rows alone miss the easy target. Before
            # cooldown, which never removes a row from the pool.
            use_other = same < needs
            easy_short = bands.get("easy", [0, 0])[0] < TEST_DIFFICULTY_MIX[kind]["easy"]
            out["by_band"] = {
                b: bands.get(b, [0, 0])[0]
                + (bands.get(b, [0, 0])[1] if use_other or (b == "easy" and easy_short) else 0)
                for b in _BANDS
            }
        return out

    out = []
    for s in structure.get("sections") or []:
        if is_descriptive(s.get("answer_mode")):
            continue
        section_id = s.get("section_id")
        mapped = (section_subjects or {}).get(section_id) or [s.get("subject_id")]
        nodes: dict = defaultdict(lambda: [0, 0])
        for sid in mapped:
            for grp in nodes_by_subject.get(sid, []):
                nodes[grp.get("topic_id")][0] += grp.get("same_tier", 0)
                nodes[grp.get("topic_id")][1] += grp.get("other_tier", 0)

        def bands_for(node=None) -> dict:
            out_b: dict = {}
            for b in _BANDS:
                pair = [0, 0]
                for sid in mapped:
                    src = subject_bands.get((sid, b)) if node is None else node_bands.get((sid, node, b))
                    if src:
                        pair[0] += src[0]
                        pair[1] += src[1]
                out_b[b] = pair
            return out_b

        out.append({
            "section_id": section_id,
            "section_label": s.get("section_label"),
            TEST_SUBJECT: entry(
                TEST_SUBJECT,
                sum(same_by_subject.get(sid, 0) for sid in mapped),
                sum(other_by_subject.get(sid, 0) for sid in mapped),
                bands_for(),
            ),
            TEST_TOPIC: [
                {"topic_id": node, **entry(TEST_TOPIC, same, other, bands_for(node))}
                for node, (same, other) in sorted(nodes.items(), key=lambda kv: str(kv[0]))
            ],
        })
    return out


def assemble_mock_readiness_report(
    sb,
    *,
    exam_id: str,
    exam_phase_id: str | None = None,
    selectable_statuses=None,
    verified_status: str | None = None,
    min_per_section: int | None = None,
    min_locked_coverage: int | None = None,
    include_fixed_tests: bool = True,
) -> dict:
    """Assemble the content-readiness report, GROUPED BY PHASE.

    Mocks are phase-level, so structure / coverage / verified-pyq depth / the
    verdict are computed PER phase and never merged across phases. When
    ``exam_phase_id`` is given only that phase is reported; otherwise every
    phase of the exam gets its own block.

    Census and the bank-level views (selectable_mcq_depth, source_distribution)
    are EXAM-level — the bank has no phase column — and live at the top level;
    per-phase verdicts attribute that depth to sections by subject_id.

    Status-dependent blocks are only computed when the caller supplies the
    discovered vocabulary / thresholds; otherwise they are reported as skipped
    so nothing is silently assumed.

    ``include_fixed_tests=False`` leaves out each phase's ``fixed_tests`` and
    the topic-tree reads behind them; the mock blueprint uses it, because it
    reads the verdict only.
    """
    report: dict = {
        "exam_id": exam_id,
        "exam_phase_id": exam_phase_id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status_value_census": status_value_census(sb),
        "phases": [],
        "skipped": [],
    }

    want_fixed = bool(
        include_fixed_tests
        and selectable_statuses
        and min_per_section is not None
        and min_locked_coverage is not None
    )
    topic_rows: list[dict] = []
    if want_fixed:
        exam_sections = section_structure_completeness(
            sb, exam_id, exam_phase_id=exam_phase_id
        ).get("sections") or []
        mapped = section_subject_ids(sb, exam_sections) if exam_sections else {}
        topic_rows = read_active_topics(sb, (sid for ids in mapped.values() for sid in ids))
        # MOCK-SIZE-2 (T4): what the fixed-test topic ids below stand for.
        if topic_rows:
            report["fixed_test_topics"] = {
                str(t["id"]): {"name": t.get("name"), "level": t.get("level")} for t in topic_rows
            }

    mcq_depth = None
    if selectable_statuses:
        mcq_depth = selectable_mcq_depth(
            sb, exam_id, selectable_statuses, topic_parents=parent_map(topic_rows)
        )
        report["selectable_mcq_depth"] = mcq_depth
        report["source_distribution"] = source_distribution(
            sb, exam_id, selectable_statuses
        )
    else:
        report["skipped"].append(
            "selectable_mcq_depth/source_distribution: pass --selectable-status "
            "after reading census"
        )
    if not verified_status:
        report["skipped"].append(
            "verified_pyq_tag_depth: pass --verified-status after reading census"
        )
    can_verdict = (
        mcq_depth is not None
        and min_per_section is not None
        and min_locked_coverage is not None
    )
    if not can_verdict:
        report["skipped"].append(
            "readiness_verdict: pass --selectable-status, --min-per-section, "
            "--min-locked-coverage"
        )

    phases = list_exam_phases(sb, exam_id, exam_phase_id=exam_phase_id)
    if not phases:
        report["skipped"].append(
            "phases: exam has no exam_phases rows (nothing to scope per phase)"
        )

    for ph in phases:
        pid = ph["id"]
        block: dict = {
            "exam_phase_id": pid,
            "phase_slug": ph.get("phase_slug"),
            "phase_name": ph.get("phase_name"),
            "section_structure": section_structure_completeness(
                sb, exam_id, exam_phase_id=pid
            ),
            "locked_coverage": locked_coverage_count(sb, exam_id, exam_phase_id=pid),
        }
        if verified_status:
            block["verified_pyq_tag_depth"] = verified_pyq_tag_depth(
                sb, exam_id, verified_status, exam_phase_id=pid
            )
        if can_verdict:
            subjects_by_section = section_subject_ids(
                sb, block["section_structure"].get("sections") or []
            )
            block["readiness_verdict"] = readiness_verdict(
                block["section_structure"],
                mcq_depth,
                block["locked_coverage"],
                min_per_section=min_per_section,
                min_locked_coverage=min_locked_coverage,
                section_subjects=subjects_by_section,
            )
            # MOCK-SIZE-1: the fixed topic (10) / subject (25) tests.
            if want_fixed:
                block["fixed_tests"] = fixed_test_readiness(
                    block["section_structure"], mcq_depth,
                    section_subjects=subjects_by_section,
                )
        report["phases"].append(block)

    return report
