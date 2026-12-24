"""Generated-mock ATTEMPT START service (A-PR3, D4 Option-B). MUTATING.

This is the FIRST mutating Track A service. ``persist_and_start`` assembles a
generated-mock blueprint (A-PR1 envelope + A-PR2 selection) using SERVER-SIDE
thresholds, and — ONLY when the readiness outcome is 'ready' — atomically
persists the blueprint and starts an attempt from it via the
``start_attempt_from_blueprint`` plpgsql function (migration 179).

Hardening invariants ("born hardened"):

  * SERVER-SIDE thresholds. The selection thresholds (selectable_statuses,
    verified_status, min_per_section, min_locked_coverage) are fixed here and are
    NEVER taken from the caller. A client cannot loosen the readiness gate.
  * READY-GATE. When the outcome is not 'ready' the service starts NOTHING — it
    returns the verdict and performs zero writes.
  * SINGLE ATOMIC WRITE. The RPC is the only write. It runs in ONE Postgres
    transaction (blueprint + attempt + N response rows + status flip) and rolls
    the whole thing back on any failure — no orphan rows. The write goes through
    ``safe_required`` and RAISES on failure (no ``_safe`` on the write path).
  * LOADER REUSE. Generated attempts reuse ``mock_attempts.template_snapshot``
    and frozen ``question_snapshot`` rows in the SAME shape ``start_attempt``
    produces, so the entire mock_engine read/score path loads them unchanged —
    no FE or loader change, mock_engine stays byte-identical to main.

OUT OF SCOPE: exposure tracking (A-PR4), personalization (A-PR5), descriptive
items (Track B), the parked template-path pool divergence, content seeding, and
the operator live-canary smoke (a separate post-merge step).
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from app.common.pagination import paginate
from app.db.utils import execute_or_raise
from app.exam_intelligence import topic_tree
from app.exam_intelligence.authored_scope import topic_carries_key, topic_key_for_exam_slug
from app.exam_intelligence.diagnostics import section_subject_ids
from app.study_os import adaptive_signals, learner_cache, mock_exposure, mock_modes
from app.study_os.mock_blueprint import PERSONALIZED
from app.study_os.mock_blueprint_selection import build_blueprint_with_selection
from app.study_os import stimulus_media
from app.study_os.mock_engine import _question_snapshot
from app.study_os.interaction_meta import METADATA_KEY as INTERACTION_METADATA_KEY
from app.study_os.sequence_order import METADATA_KEY as SEQUENCE_METADATA_KEY
from app.utils.safe import safe_required

logger = logging.getLogger("career_copilot.study_os.generated_mock_attempt")

# ── SERVER-SIDE thresholds — fixed, never caller-supplied ────────────────────────
# These mirror the diagnostic's production discipline (published-only selectable
# pool, verified depth signal, ≥30 base MCQs/section, ≥1 locked coverage row).
# Holding them here is the readiness gate's teeth: the endpoint ignores any
# client-supplied threshold fields, so a caller cannot weaken the bar.
_SELECTABLE_STATUSES = ["published"]
_VERIFIED_STATUS = "verified"
_MIN_PER_SECTION = 30
_MIN_LOCKED_COVERAGE = 1

# MOCK-FIX-2: a generated attempt's window is its pattern time limit
# (study_os.mock_modes.time_limit), computed server-side per mode and passed to
# the RPC as p_expires_at. The 24h TTL is gone; the auto-submit sweeper closes
# the attempt at expires_at exactly as before.

# max ids per IN() filter (PostgREST URL-length ceiling) — the repo-wide bound
# (`exam_intelligence._BATCH` and friends). An unchunked `.in_()` over a whole
# exam's candidate set overflows the request line and fails the read.
_ID_BATCH = 250
# rows per range page (Supabase `db-max-rows` cap). A chunk of 250 questions can
# yield >1000 option/stimulus rows, so the child reads page rather than trusting
# one response.
_PAGE = 1000

# MOCK-FIX-1: there are NO marking defaults. Per-question marks come from the
# live pattern (study_os.marking.resolve_section_marking, carried on each envelope
# section); the readiness gate refuses a phase whose marking does not resolve, so
# a ready payload always carries both values. They are frozen into every
# question_snapshot and into the snapshot's per-section entry.


def _chunks(items: list, n: int) -> list[list]:
    return [items[i : i + n] for i in range(0, len(items), n)]


def _read_page(build, from_n: int, to_n: int, *, op: str) -> Any:
    """One page: the response (its exact count, when the query asked for one,
    ends the walk without a trailing empty page), or ``None`` on failure."""
    held: list[Any] = []

    def _run() -> Any:
        held.append(build(from_n, to_n).execute())
        return held[0]

    rows = safe_required(_run, op=op, log=logger, allow_empty=True)
    return None if rows is None else held[0]


def _read_paged(build, *, op: str) -> list[dict] | None:
    """Range-paginate one PostgREST read. ``None`` on read failure — never a
    partial page set. ``build(from_n, to_n)`` must carry a stable ``.order(...)``.
    """
    walk = paginate(
        lambda a, b: _read_page(build, a, b, op=op),
        page_size=_PAGE,
        operation=op,
    )
    return walk.rows if walk.complete else None


def _load_paper_source_types(sb, paper_ids: list) -> dict[str, str]:
    """``{pyq_paper_id: source_type}`` for the projected rows' source papers.

    Best-effort and display-only: a failed read returns what it has (possibly
    nothing) rather than blocking the freeze — the attempt then shows the
    year-only source label.
    """
    ids = [p for p in dict.fromkeys(paper_ids) if p]
    out: dict[str, str] = {}
    for chunk in _chunks(ids, _ID_BATCH):
        rows = safe_required(
            lambda c=chunk: sb.table("pyq_papers")
            .select("id,source_type")
            .in_("id", c)
            .execute(),
            op="generated_mock_attempt.load_paper_source_types",
            log=logger,
            allow_empty=True,
        )
        for row in rows or []:
            if row.get("id") and row.get("source_type"):
                out[row["id"]] = row["source_type"]
    return out


def _load_questions(sb, question_ids: list[str]) -> dict[str, dict]:
    """Fetch question rows + ordered options for the selected ids.

    READ path (not a write). The ids come from A-PR2 selection over the readiness
    base pool, so every id resolves; options are attached so the frozen
    ``question_snapshot`` carries answer choices.

    Every ``.in_()`` is chunked at ``_ID_BATCH`` (PostgREST URL-length ceiling) and
    the child reads are range-paginated inside each chunk (``db-max-rows``). Both
    bulk reads now RAISE on a read failure instead of degrading to ``[]``: with
    chunking, a swallowed failure would yield a silently PARTIAL result, and every
    caller already aborts on a missing bank row / optionless snapshot anyway — the
    only caller that did not was ``practice_ready_counts_by_paper``, which turned
    the empty load into a uniform ``practice_ready_count = 0``.
    """
    if not question_ids:
        return {}
    chunks = _chunks(list(question_ids), _ID_BATCH)

    def _bank_rows() -> list[dict]:
        out: list[dict] = []
        for chunk in chunks:
            rows = safe_required(
                lambda c=chunk: sb.table("mock_question_bank")
                .select("*")
                .in_("id", c)
                .execute(),
                op="generated_mock_attempt.load_questions",
                log=logger,
                allow_empty=True,
            )
            if rows is None:
                raise RuntimeError(
                    "generated attempt: mock_question_bank read failed; refusing to "
                    "freeze or report readiness from a partial question set"
                )
            out.extend(rows)
        return out

    def _option_rows() -> list[dict]:
        out: list[dict] = []
        for chunk in chunks:
            page = _read_paged(
                lambda f, t, c=chunk: sb.table("mock_question_options")
                .select("*", count="exact")
                .in_("question_id", c)
                .order("option_index")
                .order("id")
                .range(f, t),
                op="generated_mock_attempt.load_options",
            )
            if page is None:
                raise RuntimeError(
                    "generated attempt: mock_question_options read failed; refusing to "
                    "freeze or report readiness from a partial option set"
                )
            out.extend(page)
        return out

    # PR-5/6 render fidelity: attach the projected shared-passage/stimulus
    # snapshot (migration 229) so a generated attempt over a projected PYQ freezes
    # its passage into question_snapshot alongside options.
    def _stimulus_rows() -> list[dict] | None:
        out: list[dict] = []
        for chunk in chunks:
            page = _read_paged(
                lambda f, t, c=chunk: sb.table("mock_question_stimuli")
                .select("*", count="exact")
                .in_("mock_question_id", c)
                .order("display_order")
                .order("id")
                .range(f, t),
                op="generated_mock_attempt.load_stimuli",
            )
            if page is None:
                # A stimulus read failure is fatal only for a projected PYQ
                # (checked below), not for an authored-only set.
                return None
            out.extend(page)
        return out

    q_rows, opt_rows, stim_data = learner_cache.run_reads(_bank_rows, _option_rows, _stimulus_rows)
    opts_by_q: dict[str, list[dict]] = {}
    for o in opt_rows:
        opts_by_q.setdefault(o["question_id"], []).append(o)
    # Fail closed: safe_required returns None only on read failure (empty success
    # is []). A projected comprehension PYQ must not freeze without its passage.
    # An authored case-set row (metadata.stimulus_group, REG-CORPUS-02) is held
    # to the same rule: its stem is only the question part of the case.
    if stim_data is None and any(
        r.get("pyq_question_id")
        or (isinstance(r.get("metadata"), dict) and r["metadata"].get("stimulus_group"))
        for r in q_rows
    ):
        raise RuntimeError(
            "generated attempt: mock_question_stimuli read failed for a projected "
            "PYQ or an authored case-set row; refusing to freeze an attempt "
            "without its passage snapshot"
        )
    stim_by_q: dict[str, list[dict]] = {}
    for s in (stim_data or []):
        stim_by_q.setdefault(s["mock_question_id"], []).append(s)
    # MEDIA-1: one batched, fail-soft read attaches a media reference to each
    # stimulus whose source row is a verified image/chart/diagram. Every freeze
    # through this loader (generated mock, paper replay, practice) inherits it.
    pyq_meta, paper_source, _ = learner_cache.run_reads(
        lambda: _load_pyq_metadata(sb, [r.get("pyq_question_id") for r in q_rows]),
        lambda: _load_paper_source_types(sb, [r.get("pyq_paper_id") for r in q_rows]),
        lambda: stimulus_media.attach(sb, [{"stimuli": rows} for rows in stim_by_q.values()]),
    )
    seq_by_pyq = _metadata_records(pyq_meta, SEQUENCE_METADATA_KEY)
    interaction_by_pyq = _metadata_records(pyq_meta, INTERACTION_METADATA_KEY)
    return {
        r["id"]: {
            **r,
            "options": opts_by_q.get(r["id"], []),
            "stimuli": stim_by_q.get(r["id"], []),
            # The source paper's provenance (official / memory_based / ...), frozen
            # into the snapshot so the attempt can say a PYQ is a recall. None for
            # authored rows and when the paper read failed.
            "pyq_source_type": paper_source.get(r.get("pyq_paper_id")),
            # Reviewed ordering answer (pyq_questions.metadata.correct_order), for
            # _question_snapshot to validate and freeze. Absent → plain MCQ.
            "pyq_sequence_record": seq_by_pyq.get(str(r.get("pyq_question_id"))),
            # IPL-4: the source PYQ's metadata.interaction, used only when the
            # bank row carries none and only by launches that freeze interaction.
            "pyq_interaction_record": interaction_by_pyq.get(str(r.get("pyq_question_id"))),
        }
        for r in q_rows
    }


def _load_pyq_metadata(sb, pyq_question_ids: list) -> dict[str, dict]:
    """``pyq_question_id -> metadata`` for the projected rows' source PYQs.

    FAIL-SOFT by design, unlike the reads above: the records read from it only
    upgrade a question from MCQ to a richer layout (a drag-to-order parajumble,
    an IPL-4 interaction), and grading never depends on them. A read failure
    therefore degrades every question to MCQ rather than aborting the freeze.
    """
    ids = sorted({str(i) for i in pyq_question_ids if i})
    out: dict[str, dict] = {}
    for chunk in _chunks(ids, _ID_BATCH):
        rows = safe_required(
            lambda c=chunk: sb.table("pyq_questions")
            .select("id,metadata")
            .in_("id", c)
            .execute(),
            op="generated_mock_attempt.load_sequence_records",
            log=logger,
            allow_empty=True,
        )
        if rows is None:
            logger.warning("PYQ metadata unavailable; ordering and interactive PYQs freeze as MCQ")
            return {}
        for row in rows:
            if isinstance(row.get("metadata"), dict):
                out[str(row["id"])] = row["metadata"]
    return out


def _metadata_records(meta_by_pyq: dict[str, dict], key: str) -> dict[str, dict]:
    """The object stored under ``metadata[key]`` for each PYQ that has one."""
    return {
        pid: meta[key]
        for pid, meta in meta_by_pyq.items()
        if isinstance(meta.get(key), dict)
    }


def _load_sequence_records(sb, pyq_question_ids: list) -> dict[str, dict]:
    """``pyq_question_id -> metadata.correct_order`` for projected rows that carry one."""
    return _metadata_records(_load_pyq_metadata(sb, pyq_question_ids), SEQUENCE_METADATA_KEY)


def _build_attempt_payload(
    payload: dict,
    questions_by_id: dict[str, dict],
    *,
    exam_id: str,
    exam_phase_id: str,
    single_section: bool = False,
) -> tuple[dict, list[dict], list[str]]:
    """Build the attempt ``template_snapshot`` + frozen response rows.

    Reuses ``_question_snapshot`` and mirrors the shape ``start_attempt`` writes
    (``question_ids`` / ``sections`` with per-section ``question_ids`` /
    ``interface_mode``), so ``get_attempt`` and the scoring path consume it with
    no special-casing. Per-section ids are recovered from the flat, section-
    ordered ``question_ids`` using the selector's per-section ``selected_count``.

    ``single_section``: a MOCK-SIZE-1 topic / subject test. Its one section IS the
    score, so a qualifying section is not set apart there (E3 is about papers).
    """
    section_meta = {
        s.get("section_id"): s for s in (payload.get("section_snapshot") or [])
    }
    selector_sections = (payload.get("selector_snapshot") or {}).get("sections") or []
    flat_ids = list(payload.get("question_ids") or [])

    snapshot_sections: list[dict] = []
    response_rows: list[dict] = []
    ordered_ids: list[str] = []
    missing_ids: list[str] = []          # selected ids that failed to load a bank row
    bad_snapshot_ids: list[str] = []     # MCQ snapshots missing options/correct_option_id
    cursor = 0

    for idx, sel in enumerate(selector_sections):
        count = int(sel.get("selected_count") or 0)
        sec_ids = flat_ids[cursor : cursor + count]
        cursor += count

        meta = section_meta.get(sel.get("section_id"), {})
        per_q_correct = meta.get("marks_per_correct")
        per_q_wrong = meta.get("marks_per_wrong")
        if per_q_correct is None or per_q_wrong is None:
            # Unreachable behind the readiness gate; fail closed, never default.
            raise RuntimeError(
                "generated attempt freeze aborted: section "
                f"{sel.get('section_label')!r} has unresolved marking "
                f"({meta.get('marking_reasons') or 'marks not resolved'})"
            )
        section_name = sel.get("section_label") or meta.get("section_label") or "General"
        qualifying = mock_modes.is_qualifying(meta) and not single_section
        # TIER-1: ids the selector drew from the other tier to fill a short section.
        tier_fallback = {str(i) for i in (sel.get("tier_fallback_ids") or [])}

        section_ids_loaded: list[str] = []
        for qid in sec_ids:
            q = questions_by_id.get(qid)
            if q is None:
                # FAIL CLOSED: a selected id that does not resolve to a bank row
                # (data drift / race) must NOT silently shrink the attempt. Record
                # it and raise after the loop — never `continue` into a short freeze.
                missing_ids.append(qid)
                continue
            snapshot = _question_snapshot(
                q,
                marks_per_correct=per_q_correct,
                marks_per_wrong=per_q_wrong,
                section_index=idx,
                section_name=section_name,
            )
            # MCQ integrity: a scoreable single-option item needs both options and
            # a correct_option_id frozen, or the scorer cannot mark it.
            if not snapshot.get("options") or not snapshot.get("correct_option_id"):
                bad_snapshot_ids.append(qid)
            if str(qid) in tier_fallback:
                snapshot["tier_fallback"] = True
            if qualifying:
                # PACK-SEL-1 (E3): graded, shown apart, outside the total.
                snapshot["qualifying"] = True
            response_rows.append(
                {
                    "question_id": qid,
                    "question_snapshot": snapshot,
                }
            )
            section_ids_loaded.append(qid)
            ordered_ids.append(qid)

        snapshot_sections.append(
            {
                "section_index": idx,
                "section_id": sel.get("section_id"),
                "section_label": sel.get("section_label"),
                "subject_id": sel.get("subject_id"),
                "question_ids": section_ids_loaded,
                "question_count": len(section_ids_loaded),
                "duration_mins": meta.get("duration_mins"),
                "marks_per_correct": per_q_correct,
                "marks_per_wrong": per_q_wrong,
                # PACK-SEL-1: only on elective / qualifying sections.
                **({"selection_kind": meta.get("selection_kind")}
                   if meta.get("selection_kind") is not None
                   and (qualifying or not mock_modes.is_qualifying(meta)) else {}),
            }
        )

    # FAIL-CLOSED freeze invariant (checked BEFORE the RPC, so a violation writes
    # nothing): every selected question must resolve to a usable MCQ snapshot and
    # the frozen set must equal the selection exactly — a ready 100-question
    # selection can never persist as a 99-question attempt.
    if missing_ids:
        raise RuntimeError(
            "generated attempt freeze aborted: "
            f"{len(missing_ids)} selected question(s) failed to load a bank row "
            f"(e.g. {missing_ids[:5]}); refusing to start a shrunk attempt"
        )
    if bad_snapshot_ids:
        raise RuntimeError(
            "generated attempt freeze aborted: "
            f"{len(bad_snapshot_ids)} MCQ snapshot(s) missing options/"
            f"correct_option_id (e.g. {bad_snapshot_ids[:5]})"
        )
    if len(response_rows) != len(flat_ids):
        raise RuntimeError(
            "generated attempt freeze aborted: frozen response count "
            f"{len(response_rows)} != selected question count {len(flat_ids)}"
        )

    template_snapshot = {
        # Provenance — these mirror the blueprint, NOT a mock_templates row.
        "source": payload.get("source"),
        "exam_id": exam_id,
        "exam_phase_id": exam_phase_id,
        "generated": True,
        # Shape consumed by mock_engine.get_attempt / scoring (same as start_attempt).
        "question_ids": ordered_ids,
        "sections": snapshot_sections,
        "interface_mode": "simple",
        "allow_switching": True,
        # negative_marking governs the scoring path; the resolved per-question
        # marks are frozen per question_snapshot and per section above (a 0
        # penalty deducts nothing). No phase-level default exists, so none is
        # written here. Section locks are off for generated attempts.
        "negative_marking": True,
        "total_questions": len(ordered_ids),
        "section_locks_enabled": False,
    }
    return template_snapshot, response_rows, ordered_ids


def _phase_timing(sb, exam_phase_id: str) -> dict:
    """``{duration_mins, section_timing, locks_available}`` for one phase.

    ``select("*")`` on purpose (MOCK-FIX-3): ``section_timing`` exists only once
    migration 342 is applied, and the same migration adds the attempt columns
    that hold block runtime state. Its presence is therefore the switch for
    locked timing blocks — code deployed ahead of the migration keeps every
    generated attempt unlocked instead of failing the read.
    """
    rows = execute_or_raise(
        "exam_phases.select_timing",
        lambda: sb.table("exam_phases")
        .select("*")
        .eq("id", exam_phase_id)
        .execute()
        .data
        or [],
    )
    row = rows[0] if rows else {}
    return {
        "duration_mins": row.get("duration_mins"),
        "section_timing": row.get("section_timing"),
        "locks_available": "section_timing" in row,
    }


def _freeze_block_plan(plan: dict, snapshot_sections: list[dict]) -> dict:
    """The block plan as frozen into ``template_snapshot.timing_blocks``: each
    block's section ids resolved to the attempt's frozen ``section_index`` (D5).
    Blocks whose sections froze no question are dropped and the rest renumbered;
    a plan left with fewer than two blocks is unlocked."""
    index_by_id = {
        s.get("section_id"): int(s.get("section_index") or 0)
        for s in snapshot_sections
        if s.get("question_ids")
    }
    blocks = []
    for b in plan.get("blocks") or []:
        idxs = [index_by_id[sid] for sid in b.get("section_ids") or [] if sid in index_by_id]
        if not idxs:
            continue
        blocks.append({**b, "block_index": len(blocks), "section_indexes": idxs})
    locked = bool(plan.get("locked")) and len(blocks) > 1
    if not locked and len(blocks) > 1:
        blocks = [{
            "block_index": 0,
            "kind": mock_modes.BLOCK_PHASE,
            "label": "Whole test",
            "section_ids": [sid for b in blocks for sid in b["section_ids"]],
            "section_indexes": [i for b in blocks for i in b["section_indexes"]],
            "duration_sec": sum(int(b.get("duration_sec") or 0) for b in blocks),
        }]
    return {
        "locked": locked,
        "reason": plan.get("reason"),
        "section_timing": plan.get("section_timing"),
        "blocks": blocks,
    }


def _exam_row(sb, exam_id: str) -> dict | None:
    rows = execute_or_raise(
        "exams.select_is_active",
        lambda: sb.table("exams").select("id, slug, is_active").eq("id", exam_id).execute().data or [],
    )
    return rows[0] if rows else None


def _is_retired(exam_row: dict | None) -> bool:
    """``exams.is_active = false`` hides an exam from aspirants (Retire ≠ Archive):
    no generated mock is offered or started for it. An exam row that is absent
    or carries no flag is not treated as retired."""
    return bool(exam_row) and exam_row.get("is_active") is False


def _validate_topic_ids(sb, section: dict, topic_ids: list[str]) -> None:
    """Every topic id must be a topic of the section's mapped subjects (→ 422)."""
    mapped = set(section_subject_ids(sb, [section]).get(section.get("section_id")) or [])
    rows = execute_or_raise(
        "topics.select_for_topic_mock",
        lambda: sb.table("topics").select("id, subject_id").in_("id", topic_ids).execute().data
        or [],
    )
    subject_by_topic = {str(r.get("id")): r.get("subject_id") for r in rows}
    outside = [t for t in topic_ids if subject_by_topic.get(str(t)) not in mapped]
    if outside:
        raise mock_modes.ModeRequestInvalid(
            "topic_ids must belong to the section's subjects "
            f"({len(outside)} do not)"
        )


def _topic_test_scope(sb, topic_id: str) -> list[str]:
    """MOCK-SIZE-2 (T1): the topic a topic test names, then its descendants.

    An unknown topic scopes to itself; ``_validate_topic_ids`` answers it.
    """
    rows = execute_or_raise(
        "topics.select_for_topic_test",
        lambda: sb.table("topics").select("id, subject_id").eq("id", topic_id).execute().data or [],
    )
    subject_id = rows[0].get("subject_id") if rows else None
    if not subject_id:
        return [topic_id]
    tree = execute_or_raise(
        "topics.select_tree_for_topic_test",
        lambda: topic_tree.read_active_topics(sb, [subject_id]),
    )
    return topic_tree.with_descendants(topic_id, topic_tree.parent_map(tree))


def _coverage_topic_order(sb, *, exam_id: str, exam_phase_id: str, section_id) -> list[str]:
    """MOCK-SIZE-1 (M2): the section's covered topics in coverage order.

    Locked ``exam_topic_coverage`` rows of the phase that name this section (or
    no section: phase-level coverage), highest ``exam_priority_score`` first,
    then topic id. A covered microtopic stands for its parent topic, because
    the subject test spreads over the bank's ``topic_id`` (top-level since
    migration 270). Topics outside coverage are not listed; the draw puts
    them after these.
    """
    rows = execute_or_raise(
        "exam_topic_coverage.select_for_subject_test",
        lambda: _fetch_rows(
            lambda: sb.table("exam_topic_coverage")
            .select("id, section_id, topic_id, exam_priority_score, reviewer_status")
            .eq("exam_id", exam_id)
            .eq("exam_phase_id", exam_phase_id)
        ),
    )
    rows = [
        r for r in rows
        if r.get("reviewer_status") == "locked"
        and r.get("topic_id")
        and r.get("section_id") in (None, section_id)
    ]
    rows.sort(key=lambda r: (-float(r.get("exam_priority_score") or 0), str(r.get("topic_id"))))
    ids = list(dict.fromkeys(str(r["topic_id"]) for r in rows))
    parent: dict[str, str] = {}
    for chunk in _chunks(ids, _ID_BATCH):
        topic_rows = execute_or_raise(
            "topics.select_parents_for_subject_test",
            lambda c=chunk: sb.table("topics").select("id, parent_topic_id").in_("id", c).execute().data
            or [],
        )
        for t in topic_rows:
            if t.get("parent_topic_id"):
                parent[str(t.get("id"))] = str(t["parent_topic_id"])
    return list(dict.fromkeys(parent.get(i, i) for i in ids))


def _fetch_rows(make_query) -> list[dict]:
    from app.exam_intelligence.diagnostics import _fetch_all

    return _fetch_all(make_query)


def _json_key(row: dict, key: str):
    """``template_snapshot->key`` selected as ``key``; tolerate a client that
    returns the whole jsonb column instead of the projected alias."""
    if key in row:
        return row.get(key)
    blob = row.get("template_snapshot")
    return blob.get(key) if isinstance(blob, dict) else None


RECENT_TEST_SCORES = 3


def recent_test_scores(sb, *, user_id: str | None, exam_id: str) -> dict:
    """MOCK-SIZE-1 (M7): the aspirant's last scores per fixed test.

    ``{(test_kind, section_id, topic_id | None): [{attempt_id, score_pct,
    submitted_at}]}``, newest first, at most ``RECENT_TEST_SCORES`` each. One
    read of the user's submitted attempts; display-only, so a failed read
    yields ``{}`` (the card then shows no history) rather than failing options.
    """
    if not user_id:
        return {}
    try:
        rows = _fetch_rows(
            lambda: sb.table("mock_attempts")
            .select(
                "id, submitted_at, score_percentage, "
                "exam_id:template_snapshot->>exam_id, "
                "test_kind:template_snapshot->>test_kind, "
                "topic_filter:template_snapshot->topic_filter"
            )
            .eq("user_id", user_id)
            .eq("status", "submitted")
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("recent test scores unavailable user=%s exam=%s: %s", user_id, exam_id, exc)
        return {}
    out: dict = {}
    rows = [r for r in rows if r.get("submitted_at")]
    for r in sorted(rows, key=lambda r: str(r.get("submitted_at")), reverse=True):
        kind = _json_key(r, "test_kind")
        if kind not in mock_modes.TEST_KINDS or str(_json_key(r, "exam_id")) != str(exam_id):
            continue
        scope = _json_key(r, "topic_filter")
        scope = scope if isinstance(scope, dict) else {}
        topic_ids = scope.get("topic_ids") or []
        key = (kind, scope.get("section_id"), str(topic_ids[0]) if topic_ids else None)
        bucket = out.setdefault(key, [])
        if len(bucket) < RECENT_TEST_SCORES:
            try:
                score = float(r.get("score_percentage")) if r.get("score_percentage") is not None else None
            except (TypeError, ValueError):
                score = None
            bucket.append({
                "attempt_id": r.get("id"),
                "score_pct": score,
                "submitted_at": r.get("submitted_at"),
            })
    return out


# ADAPT-1 non-ready reasons (409 / options), learner wording in the FE.
REASON_ADAPTIVE_COLD_START = "adaptive_cold_start"
REASON_ADAPTIVE_NO_ELIGIBLE_SECTION = "adaptive_no_eligible_section"
_ADAPTIVE_MESSAGES = {
    REASON_ADAPTIVE_NO_ELIGIBLE_SECTION: "Not enough questions per topic for this exam yet",
}


def adaptive_message(reason: str, answers_needed: int = 0) -> str:
    if reason == REASON_ADAPTIVE_COLD_START:
        return f"Answer {answers_needed} more questions on this exam (a Short mock is a good start)"
    return _ADAPTIVE_MESSAGES.get(reason, "")


def _adaptive_not_offered(reason: str, *, answers_needed: int = 0) -> dict:
    """A refused adaptive start: nothing selected or written (→ 409)."""
    return {
        "outcome": "blocked",
        "mode": mock_modes.MODE_ADAPTIVE,
        "reasons": [reason],
        "answers_needed": answers_needed,
        "message": adaptive_message(reason, answers_needed),
        "sections": [],
        "section_reasons": [],
        "section_shortfall": [],
        "time_reasons": [],
    }


def _adaptive_plan(sb, selector_sections: list[dict], signals) -> list[dict]:
    """``template_snapshot.adaptive_plan``: one record per targeted section.

    Topic names come from the roadmap; any it does not name are read in one
    batch from ``topics`` (fail-open: a missing name stays None).
    """
    plan = []
    for sel in selector_sections:
        rec = dict(sel.get("adaptive") or {"eligible": False, "topics": []})
        rec["section_id"] = sel.get("section_id")
        rec["section_label"] = sel.get("section_label")
        plan.append(rec)
    missing = sorted({t["topic_id"] for p in plan for t in p.get("topics") or [] if not t.get("topic_name")})
    if missing:
        try:
            rows = sb.table("topics").select("id, name").in_("id", missing).execute().data or []
        except Exception as exc:  # noqa: BLE001
            logger.warning("adaptive plan topic names unavailable: %s", exc)
            rows = []
        names = {str(r.get("id")): r.get("name") for r in rows}
        for p in plan:
            for t in p.get("topics") or []:
                if not t.get("topic_name"):
                    t["topic_name"] = names.get(str(t["topic_id"]))
    return plan


def last_elective_choice(sb, user_id: str | None, exam_id: str) -> str | None:
    """PACK-SEL-1 (E2): the elective section the user's latest full / short /
    adaptive mock on this exam was started with (``template_snapshot.elective``),
    or None. It is only a default for the picker, so a failed read is None."""
    if not user_id:
        return None
    try:
        rows = (
            sb.table("mock_attempts")
            .select("elective:template_snapshot->elective, started_at")
            .eq("user_id", user_id)
            .eq("template_snapshot->>exam_id", str(exam_id))
            .not_.is_("template_snapshot->elective", "null")
            .order("started_at", desc=True)
            .limit(20)
            .execute()
            .data
            or []
        )
    except Exception as exc:  # noqa: BLE001 — a default, never a gate
        logger.warning("last elective choice unavailable user=%s exam=%s: %s", user_id, exam_id, exc)
        return None
    for row in rows:
        chosen = row.get("elective")
        if not isinstance(chosen, dict):
            snap = row.get("template_snapshot")
            chosen = snap.get("elective") if isinstance(snap, dict) else None
        if isinstance(chosen, dict) and chosen.get("section_id"):
            return str(chosen["section_id"])
    return None


def _resolve_elective(
    sb, *, user_id: str, exam_id: str, mode: str, group: list[dict],
    requested: str | None, topic_section_id: str | None,
) -> dict:
    """The one elective section of ``group`` this mock serves (E2).

    full / short / adaptive: the request's ``elective_section_id``, else the
    user's last choice on this exam; neither → ``ModeRequestInvalid`` (422).
    topic: the mock is one section, so nothing is asked — the topic section
    itself when it is elective, else the requested or first section of the
    group (it only sets the paper the pace is read from).
    """
    by_id = {str(s.get("section_id")): s for s in group}
    if mode == mock_modes.MODE_TOPIC:
        for candidate in (topic_section_id, requested):
            if candidate is not None and str(candidate) in by_id:
                return by_id[str(candidate)]
        return group[0]
    if requested is not None:
        if str(requested) not in by_id:
            raise mock_modes.ModeRequestInvalid(
                "elective_section_id is not an elective section of this phase"
            )
        return by_id[str(requested)]
    last = last_elective_choice(sb, user_id, exam_id)
    if last not in by_id:
        raise mock_modes.ModeRequestInvalid(
            f"{mock_modes.REASON_ELECTIVE_REQUIRED}: this paper has a choice of sections; "
            "send elective_section_id"
        )
    return by_id[last]


def persist_and_start(
    sb,
    *,
    user_id: str,
    exam_id: str,
    exam_phase_id: str,
    source: str = "exam_realistic",
    mode: str = mock_modes.MODE_FULL,
    section_id: str | None = None,
    test_kind: str | None = None,
    topic_id: str | None = None,
    elective_section_id: str | None = None,
) -> dict:
    """Build a generated blueprint and atomically start an attempt from it.

    PACK-SEL-1 (E2): on a phase with an elective group, a full / short /
    adaptive mock serves exactly one of its sections — ``elective_section_id``,
    else the user's last choice on this exam, else a 422. The choice is frozen
    as ``template_snapshot.elective``. Ignored on a phase without electives.

    ``mode`` (MOCK-FIX-2): ``full`` (every objective section at its pattern
    count), ``short`` (D2-M2 25% split) or ``topic`` — MOCK-SIZE-1: one
    objective ``section_id`` and a ``test_kind``: ``topic_10`` (exactly one
    ``topic_id``, 10 questions) or ``subject_25`` (the whole section, 25
    questions, no ``topic_id``), each with its fixed difficulty mix and never
    served short. Request fields that do not fit the phase raise
    ``mock_modes.ModeRequestInvalid`` (a ``ValueError`` → 422) before anything
    is selected.

    Returns a dict carrying ``outcome``:
      * ready    → {outcome:'ready', blueprint_id, attempt_id, question_count,
        expires_at, time_limit_mins, mode, selector_snapshot}; a fixed test
        adds test_kind and difficulty_mix ({target, actual}).
      * non-ready (thin_bank / blocked) → {outcome, mode, readiness,
        section_shortfall, thresholds, section_reasons, sections} and performs
        ZERO writes (the endpoint maps this to 409). ``sections`` is
        ``[{section_id, target, usable, reasons}]`` per targeted section; a
        fixed test below its size adds ``test`` = {kind, needs, available}
        with reason ``needs_10`` / ``needs_25``.

    Raises RuntimeError if the readiness was 'ready' but the atomic RPC write
    failed (the transaction rolled back, so nothing was persisted).
    """
    if mode not in mock_modes.MODES:
        raise mock_modes.ModeRequestInvalid(f"unknown mode {mode!r}")
    if _is_retired(_exam_row(sb, exam_id)):
        raise mock_modes.ModeRequestInvalid("this exam is retired; no generated mock can start")
    # ADAPT-1: the adaptive mock is the only 'personalized' blueprint; the
    # source is set here, never taken from the caller for any other mode.
    if mode == mock_modes.MODE_ADAPTIVE:
        source = PERSONALIZED
    elif source == PERSONALIZED:
        raise mock_modes.ModeRequestInvalid("source 'personalized' is only the adaptive mock")
    # MOCK-SIZE-1: the topic mode is one of two fixed tests.
    topic_ids: list[str] = []
    if mode == mock_modes.MODE_TOPIC:
        if test_kind not in mock_modes.TEST_KINDS:
            raise mock_modes.ModeRequestInvalid(
                f"test_kind must be one of {list(mock_modes.TEST_KINDS)}"
            )
        if test_kind == mock_modes.TEST_TOPIC:
            if not topic_id:
                raise mock_modes.ModeRequestInvalid("a topic test needs exactly one topic_id")
            topic_ids = [str(topic_id)]
        elif topic_id:
            raise mock_modes.ModeRequestInvalid("a subject test takes no topic_id")
    else:
        test_kind = None

    objective: dict = {}

    def _targets_for(sections: list[dict]) -> dict:
        objective["sections"] = list(sections)
        targets = mock_modes.section_targets(
            mode, sections, section_id=section_id, test_kind=test_kind
        )
        if topic_ids:
            (sid,) = targets
            _validate_topic_ids(
                sb, next(s for s in sections if s.get("section_id") == sid), topic_ids
            )
        return targets

    elective: dict = {}

    def _elective_for(group: list[dict]):
        chosen = _resolve_elective(
            sb, user_id=user_id, exam_id=exam_id, mode=mode, group=group,
            requested=elective_section_id, topic_section_id=section_id,
        )
        if mode != mock_modes.MODE_TOPIC:
            elective.update({
                "group": chosen.get("elective_group"),
                "section_id": chosen.get("section_id"),
                "section_label": chosen.get("section_label"),
            })
        return chosen.get("section_id")

    # EXPO-1: the blueprint id is minted HERE (not by the RPC) so it can seed the
    # question order before selection. A blueprint backs exactly one attempt
    # (the RPC returns the existing in_progress attempt for a reused id), so it
    # is the attempt's seed: same id → same selection. The seen-set (every
    # submitted answer across generated / template mocks and PYQ practice) is
    # read once per start and drives the exposure-cooldown rung.
    blueprint_id = str(uuid.uuid4())
    seen = mock_exposure.load_seen_set(sb, user_id)

    # ADAPT-1: the aspirant's signals, read once. A5 cold start → not offered
    # (nothing selected, nothing written; the caller is pointed at the short mock).
    signals = None
    if mode == mock_modes.MODE_ADAPTIVE:
        signals = adaptive_signals.load_signals(sb, user_id, exam_id)
        if signals.cold_start:
            return _adaptive_not_offered(
                REASON_ADAPTIVE_COLD_START, answers_needed=signals.answers_needed,
            )

    # 1. Assemble the blueprint with SERVER-SIDE thresholds. Non-mutating. The
    #    full mock keeps the authored counts (no targets callback).
    payload = build_blueprint_with_selection(
        sb,
        exam_id=exam_id,
        exam_phase_id=exam_phase_id,
        user_id=user_id,
        source=source,
        selectable_statuses=_SELECTABLE_STATUSES,
        verified_status=_VERIFIED_STATUS,
        min_per_section=_MIN_PER_SECTION,
        min_locked_coverage=_MIN_LOCKED_COVERAGE,
        targets_for=None if mode == mock_modes.MODE_FULL else _targets_for,
        # T1 / T5: the pool is the topic's subtree; the attempt stores the topic.
        topic_ids=_topic_test_scope(sb, topic_ids[0]) if topic_ids else None,
        seen=seen,
        seed=blueprint_id,
        adaptive=signals,
        elective_for=_elective_for,
        fixed_test=(
            {
                "kind": test_kind,
                # M2: only the subject test spreads across topics.
                "topic_order": (
                    _coverage_topic_order(
                        sb, exam_id=exam_id, exam_phase_id=exam_phase_id, section_id=section_id
                    )
                    if test_kind == mock_modes.TEST_SUBJECT
                    else None
                ),
            }
            if test_kind
            else None
        ),
    )
    objective_sections = objective.get("sections")
    if objective_sections is None:
        objective_sections = list(payload.get("section_snapshot") or [])
    selector_sections = (payload.get("selector_snapshot") or {}).get("sections") or []
    targets = {s.get("section_id"): int(s.get("question_count") or 0) for s in selector_sections}

    # 2. Time limit (C) and per-mode readiness (E).
    has_excluded = bool(
        (payload.get("structural_envelope") or {}).get("excluded_descriptive_sections")
    )
    phase_timing = _phase_timing(sb, exam_phase_id)
    timing = (
        mock_modes.time_limit(
            mode, objective_sections, targets,
            phase_duration_mins=phase_timing["duration_mins"],
            has_excluded_sections=has_excluded,
        )
        if targets
        else {"time_limit_mins": None, "section_time_mins": {}, "reasons": []}
    )
    verdict_by_section = {
        vs.get("section_id"): vs
        for vs in ((payload.get("readiness_snapshot") or {}).get("verdict") or {}).get("sections") or []
    }
    statuses = []
    for sel in selector_sections:
        status = mock_modes.section_status(
            verdict_by_section.get(sel.get("section_id")),
            mode=mode,
            target=sel.get("question_count"),
            same_tier=sel.get("eligible_pool_count"),
            other_tier=sel.get("other_tier_pool_count", 0),
            selected=sel.get("selected_count"),
            test_kind=test_kind,
        )
        status["section_id"] = sel.get("section_id")
        status["section_label"] = sel.get("section_label")
        statuses.append(status)
    outcome = (
        mock_modes.outcome_for(statuses, timing["reasons"])
        if selector_sections
        else payload.get("outcome")
    )
    section_list = [
        {k: st[k] for k in ("section_id", "target", "usable", "reasons")} for st in statuses
    ]
    # The verdict this attempt starts (or is refused) on. Persisted with the
    # blueprint's readiness_snapshot next to the full-pattern verdict, which for
    # a short / topic mock is context only (its ≥30/section floor does not apply).
    readiness = dict(payload.get("readiness_snapshot") or {})
    readiness["mode"] = {
        "mode": mode,
        "outcome": outcome,
        "sections": section_list,
        "time_limit_mins": timing["time_limit_mins"],
        "time_reasons": timing["reasons"],
    }
    payload["readiness_snapshot"] = readiness
    if mode == mock_modes.MODE_FULL:
        section_shortfall = payload.get("section_shortfall") or []
    else:
        # The mode's own shortfall: target vs the usable pool / selection.
        by_id = {s.get("section_id"): s for s in selector_sections}
        section_shortfall = [
            {
                "section_id": st["section_id"],
                "section_label": st["section_label"],
                "target": st["target"],
                "usable": st["usable"],
                "selected_count": by_id.get(st["section_id"], {}).get("selected_count", 0),
                "shortfall": max(
                    0, st["target"] - by_id.get(st["section_id"], {}).get("selected_count", 0)
                ),
                "reasons": st["reasons"],
            }
            for st in statuses
            if st["target"] > by_id.get(st["section_id"], {}).get("selected_count", 0)
        ]

    adaptive_plan = None
    if signals is not None:
        adaptive_plan = _adaptive_plan(sb, selector_sections, signals)
        if outcome == "ready" and not any(p["eligible"] for p in adaptive_plan):
            return _adaptive_not_offered(REASON_ADAPTIVE_NO_ELIGIBLE_SECTION)

    # MOCK-SIZE-1: the fixed test's record (kind, available, difficulty mix).
    fixed_record = next(
        (s.get("fixed_test") for s in selector_sections if s.get("fixed_test")), None
    )

    if outcome != "ready":
        # READY-GATE: start nothing, write nothing. Surface the verdict.
        not_ready = {}
        if fixed_record is not None:
            not_ready["test"] = {
                "kind": fixed_record["kind"],
                "needs": fixed_record["question_count"],
                "available": fixed_record["available"],
            }
        return {
            **not_ready,
            "outcome": outcome,
            "mode": mode,
            # readiness_snapshot.mode is this mode's verdict; .verdict / .summary
            # are the full-pattern diagnostic it was derived from.
            "readiness": readiness,
            "section_shortfall": section_shortfall,
            "thresholds": payload.get("thresholds"),
            # MOCK-FIX-1: per-section reason codes (marking / answer mode /
            # coverage / pool) for every section that is not ready.
            "section_reasons": (
                payload.get("section_reasons") or []
                if mode == mock_modes.MODE_FULL
                else [
                    {
                        "section_id": st["section_id"],
                        "section_label": st["section_label"],
                        "verdict": "blocked" if mock_modes.outcome_for([st], []) == "blocked" else "thin_bank",
                        "reasons": st["reasons"],
                    }
                    for st in statuses
                    if st["reasons"]
                ]
            ),
            # MOCK-FIX-2: every targeted section's target vs usable pool.
            "sections": section_list,
            "time_reasons": timing["reasons"],
        }

    # 2. Load the selected questions + options and freeze the attempt payload.
    flat_ids = list(payload.get("question_ids") or [])
    questions_by_id = _load_questions(sb, flat_ids)
    template_snapshot, response_rows, ordered_ids = _build_attempt_payload(
        payload, questions_by_id, exam_id=exam_id, exam_phase_id=exam_phase_id,
        single_section=mode == mock_modes.MODE_TOPIC,
    )
    # G. The mode, its per-section targets, the time limit and the topic filter.
    time_limit_mins = timing["time_limit_mins"]
    mode_record = {
        "mode": mode,
        "section_targets": {str(k): v for k, v in targets.items()},
        "time_limit_mins": time_limit_mins,
        "topic_filter": (
            {"section_id": section_id, "topic_ids": topic_ids}
            if mode == mock_modes.MODE_TOPIC
            else None
        ),
    }
    if adaptive_plan is not None:
        # ADAPT-1: per section, the topics picked and why (A6 chips).
        mode_record["adaptive_plan"] = adaptive_plan
    if elective:
        # PACK-SEL-1 (E2): the section of the elective group this mock serves;
        # the default for the user's next mock on this exam.
        mode_record["elective"] = dict(elective)
    if fixed_record is not None:
        # MOCK-SIZE-1 (M7): the test kind and the mix served, on the attempt.
        # The topic / section is ``topic_filter`` above.
        mode_record["test_kind"] = fixed_record["kind"]
        mode_record["difficulty_mix"] = fixed_record["difficulty_mix"]
    template_snapshot.update(mode_record)
    cooldown_by_section = {
        s.get("section_id"): {
            "cooldown_excluded": s.get("cooldown_excluded", 0),
            "cooldown_refill": s.get("cooldown_refill", 0),
        }
        for s in selector_sections
    }
    for sec in template_snapshot.get("sections") or []:
        sec["target"] = targets.get(sec.get("section_id"))
        sec["time_limit_mins"] = timing["section_time_mins"].get(sec.get("section_id"))
        # EXPO-1: rows held back by the exposure cooldown / drawn back to fill.
        sec.update(cooldown_by_section.get(sec.get("section_id"), {}))
    # MOCK-FIX-3: the timing-block plan, frozen next to the D5 question snapshot
    # and never recomputed during the attempt. Its blocks add up to the time
    # limit, so expires_at (start + limit) is start + the sum of block times.
    template_snapshot["timing_blocks"] = _freeze_block_plan(
        mock_modes.timing_blocks(
            mode, objective_sections, targets, timing,
            section_timing=phase_timing["section_timing"],
            locks_available=phase_timing["locks_available"],
        ),
        template_snapshot.get("sections") or [],
    )
    if isinstance(payload.get("template_snapshot"), dict):
        payload["template_snapshot"].update(mode_record)

    # 3. The blueprint content columns the RPC persists into mock_generated_blueprints.
    blueprint_for_rpc = {
        "id": blueprint_id,
        "source": payload.get("source"),
        "template_snapshot": payload.get("template_snapshot"),
        "section_snapshot": payload.get("section_snapshot"),
        "selector_snapshot": payload.get("selector_snapshot"),
        "question_ids": ordered_ids,
        "readiness_snapshot": payload.get("readiness_snapshot"),
    }

    expires_at = (datetime.now(timezone.utc) + timedelta(minutes=time_limit_mins)).isoformat()

    # 4. THE ONLY WRITE — one atomic transaction. safe_required surfaces failure
    #    as None (logged), and we RAISE so a partial/rolled-back write never looks
    #    like success. No _safe on this path.
    rows = safe_required(
        lambda: sb.rpc(
            "start_attempt_from_blueprint",
            {
                "p_user": user_id,
                "p_exam": exam_id,
                "p_exam_phase": exam_phase_id,
                "p_blueprint": blueprint_for_rpc,
                "p_template_snapshot": template_snapshot,
                "p_response_rows": response_rows,
                "p_expires_at": expires_at,
            },
        ).execute(),
        op="generated_mock_attempt.start_attempt_from_blueprint",
        log=logger,
    )
    if not rows:
        raise RuntimeError(
            "start_attempt_from_blueprint returned no row (atomic write failed; "
            "nothing was persisted)"
        )

    row = rows[0]
    return {
        "outcome": "ready",
        "blueprint_id": row.get("blueprint_id"),
        "attempt_id": row.get("attempt_id"),
        "question_count": len(ordered_ids),
        # Surfaced to the caller: the pattern time limit (server-set, MOCK-FIX-2)
        # and the honest per-section selector snapshot (eligible/selected/relaxed).
        "expires_at": expires_at,
        "time_limit_mins": time_limit_mins,
        "mode": mode,
        "selector_snapshot": payload.get("selector_snapshot"),
        **(
            {"test_kind": fixed_record["kind"], "difficulty_mix": fixed_record["difficulty_mix"]}
            if fixed_record is not None
            else {}
        ),
    }


# ── F. Mode options (read-only) ─────────────────────────────────────────────


def _coverage_by_phase(rows: list[dict]) -> dict:
    """``{phase_id: {"by_section": {section_id|"<null>": {status: n}}}}`` — the
    shape ``diagnostics.locked_coverage_count`` gives for one phase, built from
    ONE exam-wide read."""
    from collections import defaultdict

    from app.exam_intelligence.diagnostics import _NULL_BUCKET

    out: dict = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
    for r in rows:
        sid = r.get("section_id")
        status = r.get("reviewer_status")
        out[r.get("exam_phase_id")][_NULL_BUCKET if sid is None else sid][
            _NULL_BUCKET if status is None else status
        ] += 1
    return {
        pid: {"by_section": {sid: dict(c) for sid, c in secs.items()}}
        for pid, secs in out.items()
    }


def _pool_counts(vs: dict | None) -> tuple[int, int]:
    """(same_tier, other_tier) for one verdict section (TIER-1 keys when the
    exam has other-tier rows, else ``base_pool`` is the same-tier pool)."""
    vs = vs or {}
    if "same_tier" in vs:
        return int(vs.get("same_tier") or 0), int(vs.get("other_tier") or 0)
    return int(vs.get("base_pool") or 0), 0


def _mode_option(mode, objective, verdict_by_section, *, phase_duration_mins, has_excluded):
    targets = mock_modes.section_targets(mode, objective)
    statuses = []
    for s in objective:
        same, other = _pool_counts(verdict_by_section.get(s.get("section_id")))
        st = mock_modes.section_status(
            verdict_by_section.get(s.get("section_id")),
            mode=mode, target=targets.get(s.get("section_id"), 0),
            same_tier=same, other_tier=other,
        )
        st["section_id"] = s.get("section_id")
        st["section_label"] = s.get("section_label")
        statuses.append(st)
    timing = mock_modes.time_limit(
        mode, objective, targets,
        phase_duration_mins=phase_duration_mins, has_excluded_sections=has_excluded,
    ) if objective else {"time_limit_mins": None, "section_time_mins": {}, "reasons": []}
    outcome = mock_modes.outcome_for(statuses, timing["reasons"])
    reasons: list[str] = []
    for r in [r for st in statuses for r in st["reasons"]] + timing["reasons"]:
        if r not in reasons:
            reasons.append(r)
    if not objective:
        reasons = ["no_objective_sections"]
    return {
        "ready": outcome == "ready",
        "question_count": sum(targets.values()),
        "time_limit_mins": timing["time_limit_mins"],
        "reasons": reasons,
        "sections": statuses,
    }


def _adaptive_option(short_option: dict, *, signals, section_pools: dict) -> dict:
    """ADAPT-1 S5: offered when the short mock is ready, the user has answered
    ≥ ADAPT_COLD_START_MIN_ANSWERED questions on the exam and ≥ 1 section passes
    A10. Otherwise ``ready`` is False with one plain reason."""
    from app.study_os import adaptive_mix

    opt = dict(short_option)
    opt["sections"] = [dict(s) for s in short_option.get("sections") or []]
    opt["answers_needed"] = signals.answers_needed if signals is not None else adaptive_signals.ADAPT_COLD_START_MIN_ANSWERED
    opt["message"] = ""
    if not short_option.get("ready"):
        return opt
    reason = None
    if signals is None or signals.cold_start:
        reason = REASON_ADAPTIVE_COLD_START
    else:
        for st in opt["sections"]:
            st["adaptable"] = adaptive_mix.section_eligibility(
                section_pools.get(st.get("section_id")) or [], signals
            )["eligible"]
        if not any(st.get("adaptable") for st in opt["sections"]):
            reason = REASON_ADAPTIVE_NO_ELIGIBLE_SECTION
    if reason:
        opt["ready"] = False
        opt["reasons"] = [reason]
        opt["message"] = adaptive_message(reason, opt["answers_needed"])
    return opt


_EMPTY_TOPIC_POOL = {
    "available": 0, "ready": False, "reasons": [mock_modes.TEST_NEEDS_REASON[mock_modes.TEST_TOPIC]],
}


def _in_picker(topic: dict, pool: dict | None, exam_key: str | None) -> bool:
    """MOCK-SIZE-2 (T1): is this topic a row of the topic-test picker?

    Every topic-level topic of the section's subjects is, except one with no
    questions that ``metadata.exams`` reserves for other exams (the subject is
    shared; the topic is not this exam's). A microtopic is only when it can
    fill a test on its own.
    """
    if not topic_tree.is_topic_level(topic):
        return bool(pool and pool.get("ready"))
    if pool:
        return True
    meta = topic.get("metadata")
    reserved = isinstance(meta, dict) and "exams" in meta
    return not reserved or topic_carries_key(meta, exam_key)


def legacy_section_keys(subject_test: dict, topics: list[dict]) -> dict:
    """The old ``topic_sections`` keys (usable, question_counts,
    time_limit_mins_by_count) derived from the fixed tests (MOCK-SIZE-1-FIX1)."""
    topic_mins = next((t.get("time_limit_mins") for t in topics), None)
    by_count = {}
    if topics:
        by_count[str(mock_modes.TEST_QUESTION_COUNT[mock_modes.TEST_TOPIC])] = topic_mins
    by_count[str(mock_modes.TEST_QUESTION_COUNT[mock_modes.TEST_SUBJECT])] = subject_test.get("time_limit_mins")
    counts = []
    if any(t.get("ready") for t in topics):
        counts.append(mock_modes.TEST_QUESTION_COUNT[mock_modes.TEST_TOPIC])
    if subject_test.get("ready"):
        counts.append(mock_modes.TEST_QUESTION_COUNT[mock_modes.TEST_SUBJECT])
    return {
        "usable": int(subject_test.get("available") or 0),
        "question_counts": counts,
        "time_limit_mins_by_count": by_count,
    }


def build_mode_options(sb, *, exam_id: str, user_id: str | None = None) -> dict:
    """Per phase of the exam's current cycle, which generated-mock modes can
    start and with what size / time (MOCK-FIX-2, F). READ-ONLY.

    Uses the same server-side thresholds, readiness verdict, targets and timing
    as ``persist_and_start``, so a ready card starts (barring a source-mix
    minimum or a topic narrowing that the pool cannot cover — both surface as
    the start's 409). Every table is read a constant number of times,
    independent of the number of phases and sections (no per-section loops).

    MOCK-SIZE-1: ``topic_sections`` carries, per objective section, the
    ``subject_test`` (25 questions) and one entry per row
    of the picker (the 10-question topic test: every topic, over its whole
    subtree, and each microtopic that alone has 10 — MOCK-SIZE-2), each ``{kind, question_count,
    time_limit_mins, available, ready, reasons, recent_scores}`` — reasons
    ``needs_25`` / ``needs_10`` below the size, ``recent_scores`` the user's
    last three results for that test.
    """
    from app.exam_intelligence.diagnostics import (
        _fetch_all,
        fixed_test_readiness,
        readiness_verdict,
        section_structure_completeness,
        selectable_mcq_depth,
    )
    from app.exam_intelligence.work_queue import select_current_cycle
    from app.study_os.marking import is_descriptive

    def is_descriptive_section(s: dict) -> bool:
        return is_descriptive(s.get("answer_mode"))

    cycles = execute_or_raise(
        "exam_cycles.select_for_mock_options",
        lambda: _fetch_all(
            lambda: sb.table("exam_cycles").select("id, exam_id, status, year").eq("exam_id", exam_id)
        ),
    )
    cycle = select_current_cycle(cycles)
    phase_rows = execute_or_raise(
        "exam_phases.select_for_mock_options",
        lambda: _fetch_all(
            lambda: sb.table("exam_phases")
            .select("id, exam_id, exam_cycle_id, phase_name, phase_order, duration_mins")
            .eq("exam_id", exam_id)
        ),
    )
    if cycle is not None:
        phase_rows = [p for p in phase_rows if p.get("exam_cycle_id") == cycle.get("id")]
    phase_rows.sort(key=lambda p: (p.get("phase_order") if p.get("phase_order") is not None else 0, str(p.get("id"))))
    out = {
        "exam_id": exam_id,
        "cycle_id": (cycle or {}).get("id"),
        "phases": [],
    }
    exam_row = _exam_row(sb, exam_id)
    if _is_retired(exam_row):
        # Retire ≠ Archive: a retired exam offers no mocks at all.
        out["retired"] = True
        return out
    if not phase_rows:
        return out
    phase_ids = [p["id"] for p in phase_rows]

    structure = execute_or_raise(
        "section_structure_completeness",
        lambda: section_structure_completeness(sb, exam_id),
    )
    all_sections = [s for s in structure.get("sections") or [] if s.get("exam_phase_id") in phase_ids]
    order_rows = execute_or_raise(
        "exam_phase_sections.select_sort_order",
        lambda: _fetch_all(
            lambda: sb.table("exam_phase_sections").select("id, sort_order").in_("exam_phase_id", phase_ids)
        ),
    )
    sort_order = {r.get("id"): r.get("sort_order") for r in order_rows}
    coverage_rows = execute_or_raise(
        "exam_topic_coverage.select_for_mock_options",
        lambda: _fetch_all(
            lambda: sb.table("exam_topic_coverage")
            .select("id, exam_phase_id, section_id, reviewer_status")
            .eq("exam_id", exam_id)
        ),
    )
    coverage = _coverage_by_phase(coverage_rows)
    subjects = section_subject_ids(sb, all_sections) if all_sections else {}
    subject_ids = sorted({str(sid) for ids in subjects.values() for sid in ids if sid})
    topic_rows = execute_or_raise(
        "topics.select_for_mock_options",
        lambda: topic_tree.read_active_topics(sb, subject_ids),
    )
    mcq_depth = execute_or_raise(
        "selectable_mcq_depth",
        lambda: selectable_mcq_depth(
            sb, exam_id, _SELECTABLE_STATUSES, topic_parents=topic_tree.parent_map(topic_rows)
        ),
    )
    exam_key = topic_key_for_exam_slug((exam_row or {}).get("slug"))
    # The picker's order: each topic followed by its microtopics, by name.
    topic_names = {str(t.get("id")): str(t.get("name") or "") for t in topic_rows}

    def _topic_sort(t: dict):
        parent = str(t.get("parent_topic_id")) if t.get("parent_topic_id") else None
        name = str(t.get("name") or "")
        return (topic_names.get(parent, name) if parent else name, bool(parent), name, str(t.get("id")))

    topics_by_subject: dict = {}
    for t in sorted(topic_rows, key=_topic_sort):
        topics_by_subject.setdefault(str(t.get("subject_id")), []).append(t)
    recent = recent_test_scores(sb, user_id=user_id, exam_id=exam_id)

    # ADAPT-1: the user's signals (no roadmap: options only needs the answered
    # count, and topic nodes are the bank's top-level topic_id since migration
    # 270) and the exam's selection pool — each read at most once, lazily, and
    # only when some phase's short mock is ready.
    cache: dict = {}

    def _signals():
        if "signals" not in cache:
            cache["signals"] = (
                adaptive_signals.load_signals(sb, user_id, exam_id, with_roadmap=False)
                if user_id else None
            )
        return cache["signals"]

    def _pools(objective_sections: list[dict]) -> dict:
        sig = _signals()
        if sig is None or sig.cold_start:
            return {}
        if "pool" not in cache:
            from app.exam_intelligence.authored_scope import is_other_tier_row
            from app.study_os.mock_blueprint_selection import _exam_base_pool

            pool = _exam_base_pool(
                sb, exam_id=exam_id, selectable_statuses=_SELECTABLE_STATUSES,
                now_iso=datetime.now(timezone.utc).isoformat(),
            )
            cache["pool"] = [r for r in pool if not is_other_tier_row(r)]
        return {
            s.get("section_id"): [
                r for r in cache["pool"]
                if r.get("subject_id") in set(subjects.get(s.get("section_id")) or [s.get("subject_id")])
            ]
            for s in objective_sections
        }

    adaptive_state = {"signals": _signals, "pools": _pools}

    def _last_choice():
        if "last_elective" not in cache:
            cache["last_elective"] = last_elective_choice(sb, user_id, exam_id)
        return cache["last_elective"]

    for ph in phase_rows:
        pid = ph["id"]
        sections = [s for s in all_sections if s.get("exam_phase_id") == pid]
        has_excluded = any(is_descriptive_section(s) for s in sections)
        objective = sorted(
            [s for s in sections if not is_descriptive_section(s)],
            key=lambda s: (sort_order.get(s.get("section_id")) if sort_order.get(s.get("section_id")) is not None else 0),
        )
        verdict = readiness_verdict(
            {"exam_id": exam_id, "exam_phase_id": pid, "sections": sections},
            mcq_depth,
            coverage.get(pid) or {"by_section": {}},
            min_per_section=_MIN_PER_SECTION,
            min_locked_coverage=_MIN_LOCKED_COVERAGE,
            section_subjects=subjects,
        )
        verdict_by_section = {vs.get("section_id"): vs for vs in verdict.get("sections") or []}
        kw = {"phase_duration_mins": ph.get("duration_mins"), "has_excluded": has_excluded}

        def _modes(paper: list[dict]) -> dict:
            """full / short / adaptive over the sections one candidate sits."""
            short_option = _mode_option(mock_modes.MODE_SHORT, paper, verdict_by_section, **kw)
            short_ready = bool(short_option.get("ready"))
            return {
                mock_modes.MODE_FULL: _mode_option(mock_modes.MODE_FULL, paper, verdict_by_section, **kw),
                mock_modes.MODE_SHORT: short_option,
                mock_modes.MODE_ADAPTIVE: _adaptive_option(
                    _mode_option(mock_modes.MODE_ADAPTIVE, paper, verdict_by_section, **kw),
                    signals=adaptive_state["signals"]() if short_ready else None,
                    section_pools=adaptive_state["pools"](paper) if short_ready else {},
                ),
            }

        # PACK-SEL-1 (E2 / E6): a phase with an elective group is offered once
        # per section of the group; the picker lists the sections some mode is
        # ready for, and the phase's own cards are the default section's.
        group = mock_modes.elective_sections(objective)
        elective_block = None
        default_elective = None
        if group:
            per_section = [
                (e, _modes(mock_modes.scope_sections(objective, e.get("section_id")))) for e in group
            ]
            offered = [(e, m) for e, m in per_section if any(o.get("ready") for o in m.values())]
            last = _last_choice() if offered else None
            default_elective, modes = next(
                ((e, m) for e, m in offered if str(e.get("section_id")) == last),
                (offered or per_section)[0],
            )
            elective_block = {
                "group": default_elective.get("elective_group"),
                "default_section_id": default_elective.get("section_id") if offered else None,
                "sections": [
                    {"section_id": e.get("section_id"), "label": e.get("section_label"), "modes": m}
                    for e, m in offered
                ],
            }
        else:
            modes = _modes(objective)

        # MOCK-SIZE-1: per objective section, the subject test (25) and the
        # topic test (10) for each topic of the picker.
        fixed_by_section = {
            f["section_id"]: f
            for f in fixed_test_readiness(
                {"sections": sections}, mcq_depth, section_subjects=subjects
            )
        }
        topic_sections = []
        for s in objective:
            sid = s.get("section_id")
            # Structure, coverage and marking block both tests (D3); the pool
            # floor is each test's own size, not the full mock's.
            blocked = mock_modes.section_status(
                verdict_by_section.get(sid), mode=mock_modes.MODE_TOPIC,
                target=0, same_tier=0,
            )["reasons"]
            # The paper this section is timed in: with an elective group, the
            # section's own branch (or the default one for a compulsory section).
            paper = objective if not group else mock_modes.scope_sections(
                objective,
                sid if mock_modes.is_elective(s) else default_elective.get("section_id"),
            )
            tpq = mock_modes.time_per_question(
                s, paper, phase_duration_mins=kw["phase_duration_mins"],
                has_excluded_sections=has_excluded,
            )

            def _mins(kind: str, section=s, paper=paper) -> int:
                return mock_modes.time_limit(
                    mock_modes.MODE_TOPIC, paper,
                    {section.get("section_id"): mock_modes.TEST_QUESTION_COUNT[kind]},
                    phase_duration_mins=kw["phase_duration_mins"],
                    has_excluded_sections=has_excluded,
                )["time_limit_mins"]

            def _offer(kind: str, pool: dict, topic_id=None, section_id=sid) -> dict:
                reasons = list(blocked) + list(pool.get("reasons") or [])
                return {
                    "kind": kind,
                    "question_count": mock_modes.TEST_QUESTION_COUNT[kind],
                    "time_limit_mins": _mins(kind),
                    "available": int(pool.get("available") or 0),
                    "ready": not reasons,
                    "reasons": reasons,
                    "recent_scores": recent.get(
                        (kind, section_id, str(topic_id) if topic_id else None), []
                    ),
                }

            fixed = fixed_by_section.get(sid) or {}
            subject_ids_s = list(subjects.get(sid) or [s.get("subject_id")])
            node_pool = {str(n["topic_id"]): n for n in fixed.get(mock_modes.TEST_TOPIC) or []}
            subject_test = _offer(
                mock_modes.TEST_SUBJECT,
                fixed.get(mock_modes.TEST_SUBJECT)
                or {"available": 0, "reasons": [mock_modes.TEST_NEEDS_REASON[mock_modes.TEST_SUBJECT]]},
            )
            topics = [
                {
                    "id": t["id"], "name": t.get("name"),
                    **_offer(
                        mock_modes.TEST_TOPIC, node_pool.get(str(t["id"])) or _EMPTY_TOPIC_POOL,
                        topic_id=t["id"],
                    ),
                }
                for subj in subject_ids_s
                for t in topics_by_subject.get(str(subj), [])
                if _in_picker(t, node_pool.get(str(t["id"])), exam_key)
            ]
            topic_sections.append({
                "section_id": sid,
                "label": s.get("section_label"),
                "subject_ids": subject_ids_s,
                "time_per_question_secs": mock_modes.time_per_question_secs(
                    tpq if tpq is not None else mock_modes.TEST_DEFAULT_MINS_PER_QUESTION
                ),
                "subject_test": subject_test,
                "topics": topics,
                # Some fixed test of this section can start.
                "ready": subject_test["ready"] or any(t["ready"] for t in topics),
                "reasons": list(blocked),
                # MOCK-SIZE-1-FIX1 (X2): the pre-MOCK-SIZE-1 keys, kept for a
                # cached launcher. Its start body maps onto the fixed tests
                # (one topic -> 10, none -> 25), so it is offered exactly those
                # sizes, with their times; ``usable`` is the section's pool.
                **legacy_section_keys(subject_test, topics),
            })

        out["phases"].append({
            "phase_id": pid,
            "phase_name": ph.get("phase_name"),
            "modes": modes,
            "topic_sections": topic_sections,
            **({"elective": elective_block} if elective_block is not None else {}),
        })
    return out
