"""Mock Engine — server-authoritative attempt loop (PR1).

Handles: start → answer (idempotent upsert) → submit → result.

Scoring always reads from question_snapshot frozen at attempt start, never
from live mock_question_bank rows — so post-submit edits cannot alter scores.

After submit, a compatibility row is written to mock_tests so the existing
Mocks.jsx analytics list keeps working unchanged.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from app.common.pagination import in_chunks
from app.study_os.mock_trend_mode import attempt_mode
from app.study_os import interaction_meta
from app.study_os import learner_cache
from app.study_os import stimulus_media
from app.study_os.hint_ladders import ladders_for_questions
from app.study_os.sequence_order import (
    authored_record_of,
    freeze_authored_sequence,
    freeze_sequence,
    is_valid_arrangement,
    public_sequence,
    resolve_arrangement,
)
from app.study_os.attempt_events import record_server_event
from app.study_os.solution_strategies import strategies_for_questions, strategies_for_stimuli
from app.study_os.pyq_explanations import (
    explanations_for_mock_questions,
    explanations_for_pyq_questions,
)
from app.study_os.attempt_analytics import service as attempt_analytics
from app.study_os import timing_blocks
from app.study_os.attempt_event_types import (
    ATTEMPT_AUTO_SUBMITTED,
    ATTEMPT_STARTED,
    ATTEMPT_SUBMITTED,
    HINT_SHOWN,
    QUESTION_ANSWERED,
)
from app.utils.safe import safe_required

logger = logging.getLogger("career_copilot.study_os.mock_engine")

# E2E Playwright fixtures seed mock_question_bank rows tagged with this
# source_type (app/supabase/seeds/e2e_fixtures.sql). They are 'published' so the
# fixed-id E2E selector can load them inside the E2E DB, but they must NEVER be
# eligible for production POOL selection — otherwise a test fixture could leak
# into a real generated/criteria-built attempt. The fixed-id path
# (_load_questions_for_template) loads explicit ids and is intentionally NOT
# filtered, so E2E keeps working.
_E2E_FIXTURE_SOURCE_TYPE = "e2e_fixture"



# ── helpers ────────────────────────────────────────────────────────────────────

def _now() -> datetime:
    return datetime.now(timezone.utc)


def _now_iso() -> str:
    return _now().isoformat()


def _safe(call, default=None):
    try:
        return call()
    except Exception as exc:  # noqa: BLE001
        logger.warning("mock_engine supabase call failed: %s", exc)
        return default


def _to_decimal_marks(value: int | float | Decimal) -> Decimal:
    """Normalize mark values without inheriting binary-float artifacts."""
    decimal_value = Decimal(str(value))
    if not decimal_value.is_finite():
        raise ValueError(f"total_marks must be finite, got {value!r}")
    return decimal_value


def _to_integral_marks(value: int | float | Decimal) -> int:
    """Return ``value`` as an int only when it is mathematically integral."""
    decimal_value = _to_decimal_marks(value)
    if decimal_value != decimal_value.to_integral_value():
        raise ValueError(f"total_marks must be integral, got {value!r}")
    return int(decimal_value)


def _require(call, op: str):
    try:
        result = call()
        items = getattr(result, "data", result) or []
        if not items:
            raise RuntimeError(f"{op}: no rows returned")
        return items
    except RuntimeError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(f"{op} failed: {exc}") from exc


# ── question loading ───────────────────────────────────────────────────────────

def _load_questions_for_template(supabase: Any, template: dict) -> list[dict]:
    """Load questions + options for a template, ordered by template config.

    PR2 selector hardening: only published questions that haven't expired are
    eligible for new attempts.  Existing frozen ``question_snapshot`` rows are
    unaffected — scoring always reads from the snapshot, never from this path.
    """
    question_ids: list[str] = (template.get("config") or {}).get("question_ids") or []
    if not question_ids:
        return []

    from datetime import datetime, timezone
    now_iso = datetime.now(timezone.utc).isoformat()

    _SELECTABLE = ["verified", "published", "live"]
    q_exec = in_chunks(question_ids, lambda batch: (
        supabase.table("mock_question_bank")
        .select("*")
        .in_("id", batch)
        .in_("reviewer_status", _SELECTABLE)
        .or_(f"valid_until.is.null,valid_until.gt.{now_iso}")
        .execute()
    ))
    questions = {r["id"]: r for r in q_exec}

    # Active-lineage guard (belt-and-suspenders): exclude PYQ-derived questions
    # whose projection has gone stale or blocked since template creation.
    pyq_ids = [qid for qid, q in questions.items() if q.get("pyq_question_id")]
    if pyq_ids:
        try:
            proj_rows = (
                supabase.table("pyq_mock_question_projections")
                .select("mock_question_id")
                .eq("sync_status", "active")
                .execute()
                .data
            ) or []
            active_mock_ids = {p["mock_question_id"] for p in proj_rows}
            questions = {
                qid: q for qid, q in questions.items()
                if not q.get("pyq_question_id") or qid in active_mock_ids
            }
        except Exception:
            # Fail-closed: exclude all PYQ-derived questions if the guard query fails.
            questions = {
                qid: q for qid, q in questions.items()
                if not q.get("pyq_question_id")
            }

    # Fail-closed: if the template config lists specific question IDs, all of them
    # must survive status/expiry/lineage filtering — a shortened fixed attempt is wrong.
    missing = set(question_ids) - questions.keys()
    if missing:
        raise LookupError(
            f"{len(missing)} question(s) in fixed-template config are "
            f"unavailable (stale, blocked, expired, or not in bank): "
            f"{sorted(missing)}"
        )

    opt_exec = in_chunks(question_ids, lambda batch: (
        supabase.table("mock_question_options")
        .select("*")
        .in_("question_id", batch)
        .order("option_index")
        .execute()
    ))
    opts_by_q: dict[str, list[dict]] = {}
    for o in opt_exec:
        opts_by_q.setdefault(o["question_id"], []).append(o)

    # Fail closed: if any selected question is PYQ-derived, the passage read must
    # succeed — a transient failure must not silently freeze a comprehension PYQ
    # as a standalone question (passage gone) into the immutable snapshot.
    require_stimuli = any(q.get("pyq_question_id") for q in questions.values())
    stim_by_q = _load_stimuli_for_questions(supabase, question_ids, required=require_stimuli)

    out = []
    for qid in question_ids:
        q = questions.get(qid)
        if not q:
            continue
        out.append({**q, "options": opts_by_q.get(qid, []), "stimuli": stim_by_q.get(qid, [])})
    # MEDIA-1: one batched, fail-soft read for the whole template.
    stimulus_media.attach(supabase, out)
    return out


def _load_stimuli_for_questions(
    supabase: Any, question_ids: list[str], *, required: bool = False
) -> dict[str, list[dict]]:
    """Load the projected shared-passage/stimulus snapshots (migration 229's
    ``mock_question_stimuli``) for the given ``mock_question_bank`` ids.

    Ordered by ``display_order`` so a question with multiple passages renders
    them in printed order. Returns ``{mock_question_id: [stimulus, ...]}`` — empty
    for authored questions and any projected question with no verified stimuli.

    ``required``: when True (the selected set contains a PYQ-derived question),
    a read FAILURE fails closed with LookupError rather than returning an empty
    map — a projected comprehension PYQ must never start (and freeze) without its
    passage. An empty *successful* read is always fine (authored / no-stimulus).
    """
    if not question_ids:
        return {}
    try:
        rows = in_chunks(question_ids, lambda batch: (
            supabase.table("mock_question_stimuli")
            .select("*")
            .in_("mock_question_id", batch)
            .order("display_order")
            .execute()
        ))
    except Exception as exc:  # noqa: BLE001 - distinguish read failure from empty
        if required:
            raise LookupError(
                "cannot load projected passage snapshots (mock_question_stimuli): "
                f"{exc!r}; refusing to start a projected-PYQ attempt without its passage"
            ) from exc
        logger.warning("db_op_failed op=mock_engine.load_stimuli err=%r", exc)
        return {}
    by_q: dict[str, list[dict]] = {}
    for s in rows:
        by_q.setdefault(s["mock_question_id"], []).append(s)
    return by_q


def _ordered_options(q: dict) -> list[dict]:
    """Options in projected PRINTED order.

    Migration 229 stores the printed ``display_order`` separately from
    ``option_index`` (which the projection derives from the answer-key label
    order), so the learner-facing order must follow ``display_order``, not
    ``option_index``. Sort by ``display_order`` ascending with NULLs last, then
    ``option_index``, then ``id`` as a stable tiebreak. Authored rows (all
    ``display_order`` NULL) keep their existing ``option_index`` order.
    """
    def _key(o: dict) -> tuple:
        do = o.get("display_order")
        oi = o.get("option_index")
        return (
            do is None,
            do if isinstance(do, (int, float)) else 0,
            oi if isinstance(oi, (int, float)) else 0,
            str(o.get("id") or ""),
        )
    return sorted((q.get("options") or []), key=_key)


def _numeric_answer_spec(q: dict) -> dict | None:
    """Frozen correct numeric-answer spec ``{value, tolerance}`` for an
    integer/numerical question, read from the bank row's ``numeric_answer``
    column (jsonb ``{"value": …, "tolerance": …}`` or a bare number).

    Returns ``None`` when absent or non-numeric — the deterministic scorer then
    fails closed (treats the response as ungradeable → unattempted, never a
    false-positive ``correct``). Frozen into the immutable snapshot so submit
    scores from the value captured at attempt start, never the live bank.
    """
    raw = q.get("numeric_answer")
    if isinstance(raw, bool):  # guard: bool is an int subclass
        return None
    if isinstance(raw, (int, float)):
        return {"value": float(raw), "tolerance": 0.0}
    if not isinstance(raw, dict):
        return None
    try:
        value = float(raw.get("value"))
    except (TypeError, ValueError):
        return None
    tol_raw = raw.get("tolerance")
    try:
        tol = abs(float(tol_raw)) if tol_raw is not None else 0.0
    except (TypeError, ValueError):
        tol = 0.0
    return {"value": value, "tolerance": tol}


def _question_snapshot(
    q: dict,
    *,
    marks_per_correct: float,
    marks_per_wrong: float,
    section_index: int | None = None,
    section_name: str | None = None,
    freeze_interaction: bool = False,
) -> dict:
    """Frozen copy of a question + its options, stored in mock_attempt_responses.

    PR2: marks are template-bound (not question-bound), so they are passed in
    from the template config rather than read from the question row.
    Existing snapshots already have marks frozen; this only affects new attempts.
    MOCK-FIX-1: marks are REQUIRED — there is no default penalty; every caller
    resolves its own (template, live pattern, or a no-negative practice mode).

    ``section_index`` / ``section_name`` (MOCK-FIX-1, D5) drive the result and
    analytics section breakdown. Older snapshots lack them and read "General".

    Migration 183 provenance fields (pyq_year, pyq_question_id, pyq_paper_id,
    exam_id, subject_id, source_kind) are frozen here so mastery write-back and
    diagnostic tooling can re-derive PYQ lineage from the frozen attempt record
    without reading the live bank.

    ``freeze_interaction`` (IPL-4): practice launches pass True to freeze a
    validated ``metadata.interaction`` record (:mod:`interaction_meta`) as
    ``interaction``. Mocks never pass it, so their snapshots stay plain and
    byte-identical; an invalid record leaves the key absent (plain MCQ).
    The same flag freezes an authored row's ``metadata.correct_order``
    (EWP-SW-2) as ``sequence``; without it an authored row's ``sequence``
    stays None.
    """
    snap = {
        "id": q["id"],
        "question_text": q["question_text"],
        "question_type": q["question_type"],
        "marks": marks_per_correct,
        "negative_marks": marks_per_wrong,
        "section_index": section_index,
        "section_name": section_name,
        "correct_option_id": q.get("correct_option_id"),
        # Integer/numerical questions carry no options — the correct answer is a
        # value + tolerance, frozen here for integer type only (NULL otherwise)
        # so the scorer grades from the immutable snapshot, never the live bank.
        "numeric_answer": _numeric_answer_spec(q) if q.get("question_type") == "integer" else None,
        "explanation": q.get("explanation"),
        # Reviewed with the row, frozen like `explanation`, shown in review only.
        "common_trap": q.get("common_trap"),
        # Mastery write-back (PR5) derives deltas straight from the frozen
        # snapshot, so the topic/difficulty/source signals it weights on must be
        # captured here at attempt start — never read back from the live bank.
        "topic_id": q.get("topic_id"),
        "microtopic_id": q.get("microtopic_id"),
        "difficulty": q.get("difficulty") or "medium",
        "source_type": q.get("source_type") or "authored",
        "expected_time_sec": q.get("expected_time_sec"),
        # PYQ provenance — set for projected questions, null for authored.
        "exam_id": q.get("exam_id"),
        "subject_id": q.get("subject_id"),
        "source_kind": q.get("source_kind"),
        "pyq_year": q.get("pyq_year"),
        "pyq_question_id": q.get("pyq_question_id"),
        "pyq_paper_id": q.get("pyq_paper_id"),
        # Provenance of the source paper (official / memory_based / ...), so the
        # attempt and review can label a recalled PYQ as such. Additive: older
        # snapshots have no key and render the year-only label.
        "pyq_source_type": q.get("pyq_source_type"),
        # PR-5/6 render fidelity: the projection (migration 229) carries the
        # source section and the shared passage/stimulus snapshot into the bank;
        # freeze them here so the attempt-taking, review, and result paths can
        # render the passage and printed option labels straight from the frozen
        # snapshot — never re-reading the live bank. Null/empty for authored rows.
        "section_id": q.get("section_id"),
        "stimuli": [
            {
                "id": s.get("id"),
                "pyq_stimulus_id": s.get("pyq_stimulus_id"),
                "stimulus_type": s.get("stimulus_type"),
                "content_text": s.get("content_text"),
                "language": s.get("language"),
                "display_order": s.get("display_order"),
                # MEDIA-1 (MD-b): a reference to the verified image asset, never
                # a URL. Present only for a stimulus that passed the media gate
                # at load, so every other snapshot stays byte-identical.
                **(
                    {stimulus_media.SNAPSHOT_KEY: stimulus_media.frozen(s)}
                    if stimulus_media.frozen(s) else {}
                ),
            }
            for s in (q.get("stimuli") or [])
        ],
        # Frozen in projected printed order (display_order), so the learner sees
        # the PYQ's original option order, not the answer-key label order.
        "options": [
            {
                "id": o["id"],
                "option_text": o["option_text"],
                "option_index": o["option_index"],
                # Printed source label (e.g. "(a)") + printed order, projected by
                # migration 229. Null for authored options.
                "source_label": o.get("source_label"),
                "display_order": o.get("display_order"),
                # Source-option lineage, projected by migration 307. Freezing it
                # here is what lets the review path resolve an explanation's
                # option_rationales by IDENTITY instead of by position — the
                # position can drift after the attempt, the id cannot. Null for
                # authored options and for anything projected before 307, which
                # keeps using the positional fallback.
                "pyq_option_id": o.get("pyq_option_id"),
            }
            for o in _ordered_options(q)
        ],
        # Signed sequence answer for ordering PYQs (parajumbles). Present only
        # when pyq_questions.metadata.correct_order is a verified, digest-valid
        # record that still agrees with THIS answer key; otherwise None and the
        # question stays a plain MCQ. See app/study_os/sequence_order.py.
        "sequence": freeze_sequence(
            q.get("pyq_sequence_record"),
            pyq_question_id=q.get("pyq_question_id"),
            options=_ordered_options(q),
            correct_option_id=q.get("correct_option_id"),
        ) if q.get("pyq_sequence_record") else None,
    }
    # EWP-SW-2 (SW2-c): an authored row's own metadata.correct_order, frozen
    # only by practice launches (like ``interaction``), so mocks and generated
    # mocks stay plain MCQ. An invalid record, or one whose option index
    # disagrees with this frozen key, leaves ``sequence`` None (plain MCQ).
    if freeze_interaction and snap["sequence"] is None:
        record, corpus_id = authored_record_of(q)
        if record is not None:
            snap["sequence"] = freeze_authored_sequence(
                record,
                corpus_id=corpus_id,
                options=_ordered_options(q),
                correct_option_id=q.get("correct_option_id"),
            )
    if freeze_interaction:
        frozen = interaction_meta.freeze(_interaction_record(q), snap)
        if frozen is not None:
            snap["interaction"] = frozen
    return snap


def _interaction_record(q: dict) -> Any:
    """The row's own ``metadata.interaction``; for a projected PYQ without one,
    the source ``pyq_questions.metadata.interaction`` loaded alongside it."""
    meta = q.get("metadata") if isinstance(q.get("metadata"), dict) else {}
    record = meta.get(interaction_meta.METADATA_KEY)
    return record if record is not None else q.get("pyq_interaction_record")


def _criteria_difficulty_targets(mix: dict, total: int) -> dict[str, int]:
    """Apportion ``total`` questions across difficulty buckets by ``mix`` fractions.

    Largest-remainder rounding so the per-bucket targets sum to exactly ``total``
    (plain rounding can over- or under-shoot once fractions are summed).
    """
    if not mix or total <= 0:
        return {}
    raw = {d: float(f or 0) * total for d, f in mix.items()}
    floors = {d: int(v) for d, v in raw.items()}
    remainder = total - sum(floors.values())
    for d in sorted(raw, key=lambda d: raw[d] - floors[d], reverse=True)[:max(remainder, 0)]:
        floors[d] += 1
    return floors


def _select_criteria_question_ids(
    supabase: Any,
    selector: dict,
    question_count: int,
    *,
    active_pyq_mock_ids: frozenset[str] | None = None,
    exclude_ids: frozenset[str] | None = None,
) -> list[str]:
    """Resolve a ``criteria`` section selector to concrete published question ids.

    Honours the bank filters the admin UI can configure (exam_family, subject_id,
    topic_ids) and, when present, the ``difficulty_mix`` distribution. Only
    published, non-expired questions are eligible, and time-bound current-affairs
    items (``is_current`` / ``is_current_based``) are excluded — the same base
    predicate as the generated selector's ``_exam_base_pool``, so a promoted
    ``current_event`` question can never leak into a template-path mock with a
    decaying answer. If a difficulty bucket is short, the deficit is backfilled
    from the rest of the eligible pool so a thin bucket can't silently shrink the
    section below ``question_count``.

    ``active_pyq_mock_ids``: when supplied, PYQ-derived rows (pyq_question_id IS
    NOT NULL) that are NOT in the set are excluded from the pool before
    allocation/backfill.  This prevents stale/blocked projections from being
    selected and then silently dropped by the caller's lineage guard, which would
    produce a shortened attempt without error.

    ``exclude_ids``: question IDs already allocated to prior sections in the same
    template.  Excluded from the pool before selection so the same question cannot
    appear in more than one section of the same attempt (which would violate the
    unique constraint on mock_attempt_responses(attempt_id, question_id)).
    """
    if question_count <= 0:
        return []
    filters = selector.get("filters") or {}
    _SELECTABLE = ["verified", "published", "live"]
    # Exclude E2E fixtures by construction: the criteria pool builds real
    # (generated) attempts, so a fixture row must never be drawn into one even if
    # it is published in this DB. Use is.null OR neq so NULL-provenance rows
    # (e.g. legacy authored questions) are RETAINED — a plain neq would drop them
    # because NULL <> 'e2e_fixture' is NULL in Postgres.
    q = (
        supabase.table("mock_question_bank")
        .select("*")
        .in_("reviewer_status", _SELECTABLE)
        .or_(f"source_type.is.null,source_type.neq.{_E2E_FIXTURE_SOURCE_TYPE}")
    )
    if filters.get("exam_family"):
        q = q.eq("exam_family", filters["exam_family"])
    if filters.get("subject_id"):
        q = q.eq("subject_id", filters["subject_id"])
    if filters.get("topic_ids"):
        q = q.in_("topic_id", list(filters["topic_ids"]))
    now_iso = _now_iso()
    q = q.or_(f"valid_until.is.null,valid_until.gt.{now_iso}")
    rows = _safe(lambda: q.execute(), default=None)
    pool = [
        r for r in (getattr(rows, "data", None) or [])
        if (not r.get("valid_until") or str(r["valid_until"]) > now_iso)
        # Time-bound current-affairs items are segmented OUT of the template pool,
        # mirroring mock_blueprint_selection._exam_base_pool term-for-term: a
        # promoted current_event question (is_current / is_current_based) must
        # never leak into a template-path mock with a decaying answer (GQR-G0).
        and not (bool(r.get("is_current")) or bool(r.get("is_current_based")))
    ]
    # Active-lineage guard applied inside the pool (before allocation/backfill)
    # so that stale PYQ rows cannot be drawn and then silently dropped later.
    if active_pyq_mock_ids is not None:
        pool = [
            r for r in pool
            if not r.get("pyq_question_id") or r["id"] in active_pyq_mock_ids
        ]
    # Cross-section deduplication: remove IDs already allocated to prior sections
    # so the same question cannot appear twice in the same attempt snapshot.
    if exclude_ids:
        pool = [r for r in pool if r["id"] not in exclude_ids]
    # Deterministic ordering so the same template config yields the same set.
    pool.sort(key=lambda r: str(r.get("id")))

    mix = filters.get("difficulty_mix") or {}
    if not mix:
        return [r["id"] for r in pool[:question_count]]

    buckets: dict[str, list[dict]] = {}
    for r in pool:
        buckets.setdefault(r.get("difficulty") or "medium", []).append(r)
    chosen: list[str] = []
    used: set[str] = set()
    for diff, target in _criteria_difficulty_targets(mix, question_count).items():
        for r in buckets.get(diff, [])[:target]:
            chosen.append(r["id"])
            used.add(r["id"])
    if len(chosen) < question_count:
        for r in pool:
            if r["id"] in used:
                continue
            chosen.append(r["id"])
            if len(chosen) >= question_count:
                break
    return chosen[:question_count]


def select_questions_for_template(supabase: Any, template_id: str, user_id: str) -> list[dict]:
    """PR2d selector hook; supports section ``fixed`` and ``criteria`` selectors.

    Fail-closed for fixed sections: if any question in a fixed-mode selector is
    unavailable (wrong status, expired, or lineage-blocked), raises LookupError
    rather than returning a shortened set.  A shortened fixed attempt would give
    a misleadingly different experience and must never start.

    Criteria sections apply active-lineage filtering inside the pool (before
    allocation/backfill) so a stale/blocked PYQ row is never selected and
    cannot cause silent underfill.
    """
    sections = _safe(lambda: supabase.table("mock_template_sections").select("*").eq("template_id", template_id).order("section_index").execute(), default=None)
    sec_rows = getattr(sections, "data", None) or []
    if not sec_rows:
        return []
    ordered: list[str] = []
    fixed_required: set[str] = set()  # IDs that must survive all filters
    # Each entry is (requested_count, frozenset_of_selected_ids) for criteria sections.
    # Used post-filter to fail-closed when a section ends up genuinely underfilled.
    criteria_requirements: list[tuple[int, frozenset[str]]] = []

    # ── Pass 1: collect and validate all fixed IDs upfront ────────────────────
    # Reserved before any criteria allocation so criteria sections can exclude
    # them regardless of their position (criteria→fixed, fixed→fixed, intra-fixed
    # duplicates all produce LookupError here rather than a DB constraint failure).
    all_fixed_ids: set[str] = set()
    for sec in sec_rows:
        selector = sec.get("selector") or {}
        if selector.get("mode") == "fixed":
            ids = list(selector.get("question_ids") or [])
            id_set = set(ids)
            if len(ids) != len(id_set):
                seen: dict[str, int] = {}
                for _i in ids:
                    seen[_i] = seen.get(_i, 0) + 1
                dupes = sorted(k for k, v in seen.items() if v > 1)
                raise LookupError(
                    f"fixed section '{sec.get('name') or sec.get('id', '?')}' "
                    f"contains duplicate question IDs: {dupes}"
                )
            overlap = id_set & all_fixed_ids
            if overlap:
                raise LookupError(
                    f"fixed sections have overlapping question IDs: {sorted(overlap)}"
                )
            all_fixed_ids.update(id_set)

    # Fetch active PYQ mock IDs once; passed to criteria selector so that stale
    # projections are excluded from the pool before allocation, not silently
    # dropped after — which would shorten the section without error.
    try:
        _proj = (
            supabase.table("pyq_mock_question_projections")
            .select("mock_question_id")
            .eq("sync_status", "active")
            .execute()
            .data
        ) or []
        _active_pyq_mock_ids: frozenset[str] = frozenset(p["mock_question_id"] for p in _proj)
    except Exception:
        # Fail-closed: if projection table is inaccessible, treat all PYQ rows
        # as inactive so they cannot enter the criteria pool.
        _active_pyq_mock_ids = frozenset()

    # ── Pass 2: allocate per section ──────────────────────────────────────────
    # Criteria sections exclude all fixed IDs (all_fixed_ids) plus any IDs
    # already allocated by prior criteria sections (criteria_selected), so no
    # question ID can appear in more than one section regardless of order.
    criteria_selected: set[str] = set()
    # D5: the template section (index, name) each selected id belongs to, frozen
    # into the snapshot for the result/analytics section breakdown.
    section_of: dict[str, tuple[int, str]] = {}

    for pos, sec in enumerate(sec_rows):
        selector = sec.get("selector") or {}
        mode = selector.get("mode")
        sec_key = (
            int(sec["section_index"]) if sec.get("section_index") is not None else pos,
            sec.get("name") or "General",
        )
        if mode == "fixed":
            ids = list(selector.get("question_ids") or [])
            ordered.extend(ids)
            fixed_required.update(ids)
            for qid in ids:
                section_of.setdefault(qid, sec_key)
        elif mode == "criteria":
            requested = int(sec.get("question_count") or 0)
            section_ids = _select_criteria_question_ids(
                supabase, selector, requested,
                active_pyq_mock_ids=_active_pyq_mock_ids,
                exclude_ids=frozenset(all_fixed_ids | criteria_selected),
            )
            ordered.extend(section_ids)
            criteria_selected.update(section_ids)
            for qid in section_ids:
                section_of.setdefault(qid, sec_key)
            if requested > 0:
                criteria_requirements.append((requested, frozenset(section_ids)))
    if not ordered:
        # Even with an empty pool, validate criteria section requirements so that
        # a zero-eligible pool raises LookupError rather than returning [] and
        # falling through to the legacy _load_questions_for_template() fallback.
        for requested_count, section_id_set in criteria_requirements:
            if len(section_id_set) < requested_count:
                raise LookupError(
                    f"criteria section requires {requested_count} question(s) but only "
                    f"{len(section_id_set)} are available after status/expiry/lineage filtering; "
                    f"unavailable IDs: []"
                )
        return []

    from datetime import datetime, timezone
    _now_iso = datetime.now(timezone.utc).isoformat()
    _SELECTABLE = ["verified", "published", "live"]
    q_rows = _safe(
        lambda: in_chunks(ordered, lambda batch: (
            supabase.table("mock_question_bank")
            .select("*")
            .in_("id", batch)
            .in_("reviewer_status", _SELECTABLE)
            .or_(f"valid_until.is.null,valid_until.gt.{_now_iso}")
            .execute()
        )),
        default=None,
    )
    by_id = {r["id"]: r for r in (q_rows or [])}

    # Active-lineage guard: exclude PYQ-derived questions with non-active projections.
    pyq_ids = [qid for qid, q in by_id.items() if q.get("pyq_question_id")]
    if pyq_ids:
        try:
            proj_rows = (
                supabase.table("pyq_mock_question_projections")
                .select("mock_question_id")
                .eq("sync_status", "active")
                .execute()
                .data
            ) or []
            active_mock_ids = {p["mock_question_id"] for p in proj_rows}
            by_id = {
                qid: q for qid, q in by_id.items()
                if not q.get("pyq_question_id") or qid in active_mock_ids
            }
        except Exception:
            # Fail-closed: exclude all PYQ-derived questions if guard query fails.
            by_id = {qid: q for qid, q in by_id.items() if not q.get("pyq_question_id")}

    # Fail-closed: abort if any fixed-section question is unavailable after filtering.
    if fixed_required:
        missing = fixed_required - by_id.keys()
        if missing:
            raise LookupError(
                f"{len(missing)} question(s) in fixed-template section(s) are "
                f"unavailable (stale, blocked, expired, or not in bank): "
                f"{sorted(missing)}"
            )

    # Fail-closed: abort if any criteria section ends up genuinely underfilled.
    # Pre-allocation lineage filtering removes stale PYQ rows, but if the eligible
    # pool is genuinely thin the section count will be below the configured target.
    # Starting a shortened attempt would give a misleading experience; fail instead.
    for requested_count, section_id_set in criteria_requirements:
        surviving = [qid for qid in section_id_set if qid in by_id]
        if len(surviving) < requested_count:
            unavailable = sorted(section_id_set - by_id.keys())
            raise LookupError(
                f"criteria section requires {requested_count} question(s) but only "
                f"{len(surviving)} are available after status/expiry/lineage filtering; "
                f"unavailable IDs: {unavailable}"
            )

    # Attach options (ordered by option_index) — without these the frozen
    # snapshot has no options and the attempt renders no answer choices.
    opt_rows = _safe(
        lambda: in_chunks(ordered, lambda batch: (
            supabase.table("mock_question_options")
            .select("*")
            .in_("question_id", batch)
            .order("option_index")
            .execute()
        )),
        default=None,
    )
    opts_by_q: dict[str, list[dict]] = {}
    for o in (opt_rows or []):
        opts_by_q.setdefault(o["question_id"], []).append(o)
    return [
        {
            **by_id[qid],
            "options": opts_by_q.get(qid, []),
            "template_section_index": section_of[qid][0],
            "template_section_name": section_of[qid][1],
        }
        for qid in ordered
        if qid in by_id
    ]


def _legacy_template_sections(template: dict) -> dict[str, tuple[int, str]]:
    """``{question_id: (section_index, section_name)}`` from a legacy template's
    ``config.sections`` (each carrying ``question_ids``). Empty when the template
    has no sections — its questions then form one "General" section."""
    out: dict[str, tuple[int, str]] = {}
    for pos, sec in enumerate((template.get("config") or {}).get("sections") or []):
        if not isinstance(sec, dict):
            continue
        idx = sec.get("section_index")
        key = (
            int(idx) if idx is not None else pos,
            sec.get("name") or sec.get("section_label") or sec.get("label") or "General",
        )
        for qid in sec.get("question_ids") or []:
            out.setdefault(qid, key)
    return out


def _template_marks(template: dict) -> tuple[float, float]:
    """The template's (marks_per_correct, marks_per_wrong), explicit ``is None``
    handling: an authored 0 stays 0. NULL → the template refuses to start."""
    per_correct = template.get("marks_per_correct")
    per_wrong = template.get("marks_per_wrong")
    if per_correct is None or per_wrong is None:
        missing = [
            name for name, v in (("marks_per_correct", per_correct), ("marks_per_wrong", per_wrong))
            if v is None
        ]
        raise LookupError(
            f"template '{template.get('slug')}' has no {', '.join(missing)}; "
            "it cannot start without explicit marking"
        )
    return float(per_correct), float(per_wrong)


# ── public API ─────────────────────────────────────────────────────────────────

def start_attempt(supabase: Any, user_id: str, template_slug: str) -> dict:
    """Create a new in_progress attempt.

    Raises:
        LookupError — template not found or has no questions.
        ConflictError — active attempt already exists.
        RuntimeError — DB insert failed.
    """
    tmpl_rows = _safe(
        lambda: supabase.table("mock_templates")
        .select("*")
        .eq("slug", template_slug)
        .eq("status", "active")
        .limit(1)
        .execute(),
        default=None,
    )
    templates = getattr(tmpl_rows, "data", None) or []
    if not templates:
        raise LookupError(f"template '{template_slug}' not found")
    template = templates[0]

    existing = _safe(
        lambda: supabase.table("mock_attempts")
        .select("id,status,expires_at,started_at")
        .eq("user_id", user_id)
        .eq("template_id", template["id"])
        .eq("status", "in_progress")
        .limit(1)
        .execute(),
        default=None,
    )
    if (getattr(existing, "data", None) or []):
        raise ConflictError("active attempt already exists for this template")

    # Refuse before selection or any write when marking is unset (after the
    # active-attempt check, so an in-progress attempt still answers 409).
    tmpl_marks, tmpl_neg_marks = _template_marks(template)

    questions = select_questions_for_template(supabase, template["id"], user_id)
    if not questions:
        questions = _load_questions_for_template(supabase, template)
    if not questions:
        raise LookupError("template has no available questions")

    now = _now()
    expires_at = now + timedelta(seconds=int(template.get("duration_sec") or 3600))

    template_snapshot = {
        "id": template["id"],
        "slug": template["slug"],
        "name": template["name"],
        "total_questions": template.get("total_questions"),
        "duration_sec": template.get("duration_sec"),
        "negative_marking": template.get("negative_marking"),
        "marks_per_correct": tmpl_marks,
        "marks_per_wrong": tmpl_neg_marks,
        "question_ids": [q["id"] for q in questions],
        "interface_mode": (template.get("config") or {}).get("interface_mode", "simple"),
        "sections": (template.get("config") or {}).get("sections") or [],
        "allow_switching": bool((template.get("config") or {}).get("allow_switching", True)),
    }

    attempt_rows = _require(
        lambda: supabase.table("mock_attempts").insert({
            "user_id": user_id,
            "template_id": template["id"],
            "template_snapshot": template_snapshot,
            "status": "in_progress",
            "started_at": now.isoformat(),
            "expires_at": expires_at.isoformat(),
            "current_section_index": 0,
            "section_locks_enabled": not bool((template.get("config") or {}).get("allow_switching", True)),
        }).execute(),
        op="mock_attempts.insert",
    )
    attempt = attempt_rows[0]
    attempt_id = attempt["id"]

    legacy_sections = _legacy_template_sections(template)

    def _section(q: dict) -> tuple[int, str]:
        if q.get("template_section_index") is not None:
            return int(q["template_section_index"]), q.get("template_section_name") or "General"
        return legacy_sections.get(q["id"], (0, "General"))

    response_rows = [
        {
            "attempt_id": attempt_id,
            "question_id": q["id"],
            "question_snapshot": _question_snapshot(
                q,
                marks_per_correct=tmpl_marks,
                marks_per_wrong=tmpl_neg_marks,
                section_index=_section(q)[0],
                section_name=_section(q)[1],
            ),
            "is_visited": False,
            "is_marked_for_review": False,
            "client_seq": 0,
        }
        for q in questions
    ]
    _require(
        lambda: supabase.table("mock_attempt_responses").insert(response_rows).execute(),
        op="mock_attempt_responses.insert_initial",
    )

    record_server_event(
        supabase, attempt_id, user_id, ATTEMPT_STARTED,
        payload={"template_slug": template_slug},
        occurred_at=now.isoformat(),
    )

    return {
        "attempt_id": attempt_id,
        "expires_at": expires_at.isoformat(),
        "current_section_index": 0,
        "section_locks_enabled": not bool((template.get("config") or {}).get("allow_switching", True)),
        "questions": [
            _serialise_question_for_attempt(
                q, marks_per_correct=tmpl_marks, marks_per_wrong=tmpl_neg_marks
            )
            for q in questions
        ],
    }


def get_attempt(supabase: Any, user_id: str, attempt_id: str) -> dict:
    """Return current attempt state with saved responses and time_remaining_sec.

    MOCK-FIX-3: a locked attempt's timing blocks are expired lazily here (and on
    every save) — a block past its deadline closes and the next one opens; after
    the last block the attempt auto-submits through the sweeper's path.
    """
    attempt = _fetch_attempt(supabase, user_id, attempt_id)
    attempt, block_state = _sync_blocks(supabase, attempt, _now())

    resp_rows = _safe(
        lambda: supabase.table("mock_attempt_responses")
        .select("*")
        .eq("attempt_id", attempt_id)
        .execute(),
        default=None,
    )
    responses = getattr(resp_rows, "data", None) or []

    snapshot = attempt.get("template_snapshot") or {}
    question_ids: list[str] = snapshot.get("question_ids") or []

    resp_by_q = {r["question_id"]: r for r in responses}

    questions_out = []
    for qid in question_ids:
        r = resp_by_q.get(qid)
        snap = (r or {}).get("question_snapshot") or {}
        questions_out.append({
            "question_id": qid,
            "question_text": snap.get("question_text"),
            "question_type": snap.get("question_type"),
            "marks": snap.get("marks"),
            "negative_marks": snap.get("negative_marks"),
            "options": snap.get("options") or [],
            # PR-5/6: shared passage/stimulus + source section, frozen at start,
            # so a projected PYQ renders its passage while the learner attempts it.
            "stimuli": stimulus_media.public_stimuli(snap.get("stimuli")),
            "section_id": snap.get("section_id"),
            # Where the question comes from, for the per-question source label.
            "source_kind": snap.get("source_kind"),
            "pyq_year": snap.get("pyq_year"),
            "pyq_source_type": snap.get("pyq_source_type"),
            # Ordering PYQs: segments + per-option orders only. The correct order
            # stays inside the frozen snapshot until review, like correct_option_id.
            "sequence": public_sequence(snap.get("sequence")),
            "selected_option_id": (r or {}).get("selected_option_id"),
            # Learner's saved numeric answer, so an integer question restores on
            # resume. The correct value/tolerance is NEVER surfaced here — it
            # stays inside the frozen snapshot until review.
            "numeric_answer": (r or {}).get("numeric_answer"),
            "is_marked_for_review": bool((r or {}).get("is_marked_for_review")),
            "is_visited": bool((r or {}).get("is_visited")),
            "time_spent_sec": int((r or {}).get("time_spent_sec") or 0),
            # TIME-1: the stored save sequence, so a resumed player continues
            # above it — a fresh page restarting at 1 would have every save on an
            # already-saved question acknowledged as a duplicate and dropped.
            "client_seq": int((r or {}).get("client_seq") or 0),
            "section_index": _question_section_index(snapshot, qid),
            # IPL-2: the answer was checked (and is locked). The verdict is
            # fetched by calling check again; no key is exposed here.
            "checked": bool((r or {}).get("checked_at")),
            # IPL-3 (IPL-c): questions sharing this key form one set and render
            # under one stimulus. Frozen by interactive practice; None otherwise.
            "stimulus_set_key": snap.get("stimulus_set_key"),
        })
        # IPL-4 (IPL-d): the widget's pre-check view, never its key. Absent for
        # a plain MCQ, so those questions read exactly as before.
        public_interaction = interaction_meta.public(snap.get("interaction"))
        if public_interaction is not None:
            questions_out[-1]["interaction"] = public_interaction
            if public_interaction["kind"] == "text_entry":
                # IPL-5: the learner's own typed answer, for resume.
                questions_out[-1]["text_answer"] = (r or {}).get("text_answer")
        # EWP-SW-2-FIX1: an authored sequence restores the learner's own
        # arrangement (it may be an accepted order no option names). PYQ
        # questions read exactly as before.
        if (questions_out[-1]["sequence"] or {}).get("kind") == "authored":
            meta = ((r or {}).get("autosave_snapshot") or {}).get("response_meta") or {}
            saved = meta.get("arrangement")
            questions_out[-1]["arrangement"] = list(saved) if isinstance(saved, list) else None

    _add_hint_state(supabase, attempt_id, snapshot, questions_out)

    time_remaining = _practice_aware_time_remaining_sec(attempt, snapshot)

    return {
        "attempt_id": attempt_id,
        "status": attempt["status"],
        "expires_at": attempt["expires_at"],
        "time_remaining_sec": time_remaining,
        # TIME-1: the attempt's time limit (0 = untimed practice); the player
        # caps per-question active time at it.
        "duration_sec": int(snapshot.get("duration_sec") or 0),
        "questions": questions_out,
        "current_section_index": int(attempt.get("current_section_index") or 0),
        "section_locks_enabled": bool(attempt.get("section_locks_enabled")),
        "template_interface_mode": snapshot.get("interface_mode") or "simple",
        "template_config": {"interface_mode": snapshot.get("interface_mode"), "allow_switching": snapshot.get("allow_switching")},
        "sections": _get_section_states(supabase, attempt_id),
        # ADAPT-1: the generated mode, and for an adaptive mock the topics it
        # picked and why (frozen at start; read-only here).
        "mode": attempt_mode(snapshot),
        # IPL-3 (IPL-a): learn / practise / timed, frozen at launch for an
        # interactive_practice attempt; None for every other attempt. Check is
        # offered only for learn and practise.
        "presentation_mode": snapshot.get("presentation_mode"),
        "adaptive_plan": snapshot.get("adaptive_plan"),
        # MOCK-FIX-3: timing blocks — plan + server runtime, and the open
        # block's remaining seconds computed from its entered_at.
        **(
            block_state.public(_now())
            if block_state is not None
            else timing_blocks.unlocked_view(snapshot)
        ),
    }




def _question_section_index(snapshot: dict, question_id: str) -> int | None:
    qids = snapshot.get("question_ids") or []
    sections = snapshot.get("sections") or []
    for sec in sections:
        idx = int(sec.get("section_index") or 0)
        for qid in sec.get("question_ids") or []:
            if qid == question_id:
                return idx
    if question_id in qids:
        return 0
    return None


def _get_section_states(supabase: Any, attempt_id: str) -> list[dict]:
    rows = _safe(lambda: supabase.table("mock_attempt_section_state").select("*").eq("attempt_id", attempt_id).order("section_index").execute(), default=None)
    return getattr(rows, "data", None) or []


def enter_section(supabase: Any, user_id: str, attempt_id: str, section_index: int) -> dict:
    attempt = _fetch_attempt(supabase, user_id, attempt_id)
    current = int(attempt.get("current_section_index") or 0)
    locked = bool(attempt.get("section_locks_enabled"))
    if locked and section_index < current:
        raise ValueError("backward section movement is not allowed")
    now = _now_iso()
    _safe(lambda: supabase.table("mock_attempts").update({"current_section_index": section_index}).eq("id", attempt_id).execute(), default=None)
    _safe(lambda: supabase.table("mock_attempt_section_state").upsert({"attempt_id": attempt_id, "section_index": section_index, "entered_at": now}).execute(), default=None)  # safe-write-ok: navigation state; non-critical, not used for scoring
    return {"ok": True, "current_section_index": section_index}

# ── MOCK-FIX-3: timing-block runtime (server-authoritative) ───────────────────

_BLOCK_CAS_RETRIES = 3


class BlockClosedError(Exception):
    """A save for a question whose timing block is closed (→ HTTP 409)."""

    def __init__(self, current_block_index: int | None):
        super().__init__("block_closed")
        self.current_block_index = current_block_index


def _write_blocks(supabase: Any, attempt: dict, state: "timing_blocks.BlockState") -> bool:
    """Compare-and-set the block runtime on ``current_block_index``.

    The UPDATE filters on the index this state was read at (and on
    ``in_progress``), so of two racing writers — two tabs advancing, or an
    advance and an expiry — exactly one moves the attempt; the loser re-reads.
    ``expires_at`` follows the runtime: the open block's deadline plus the full
    time of every later block, so the sweeper and the shared countdown see an
    attempt that an early move made shorter (MF3-b)."""
    patch = {
        "current_block_index": state.current,
        "block_state": state.to_column(),
    }
    final = state.final_deadline()
    if final is not None:
        patch["expires_at"] = final.isoformat()
    try:
        res = (
            supabase.table("mock_attempts")
            .update(patch)
            .eq("id", attempt["id"])
            .eq("status", "in_progress")
            .eq("current_block_index", state.stored_current)
            .execute()
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("block state write failed attempt=%s: %s", attempt.get("id"), exc)
        return False
    return bool(getattr(res, "data", None))


def _refetch(supabase: Any, attempt: dict) -> dict:
    return _fetch_attempt_by_id(supabase, attempt["id"]) or attempt


def _sync_blocks(
    supabase: Any, attempt: dict, cutoff: datetime
) -> tuple[dict, "timing_blocks.BlockState | None"]:
    """Lazy expiry (MF3-a): close every block whose deadline is at or before
    ``cutoff`` and persist it; after the last block, auto-submit (stamped at the
    last deadline, marked ``attempt.auto_submitted`` like any expiry). Returns
    the (possibly re-read) attempt and its block state; ``None`` for an
    unlocked attempt, which is left exactly as before."""
    snapshot = attempt.get("template_snapshot") or {}
    if not timing_blocks.is_locked(snapshot):
        return attempt, None
    plan = timing_blocks.plan_of(snapshot)
    for _ in range(_BLOCK_CAS_RETRIES):
        state = timing_blocks.BlockState(plan, attempt)
        if attempt.get("status") != "in_progress":
            return attempt, state
        if not state.roll(cutoff):
            break
        if _write_blocks(supabase, attempt, state):
            attempt = _refetch(supabase, attempt)
            break
        attempt = _refetch(supabase, attempt)  # lost the race: re-read, re-roll
    state = timing_blocks.BlockState(plan, attempt)
    if state.finished and attempt.get("status") == "in_progress":
        auto_submit_attempt(supabase, attempt["id"])
        attempt = _refetch(supabase, attempt)
        state = timing_blocks.BlockState(plan, attempt)
    return attempt, state


def advance_block(supabase: Any, user_id: str, attempt_id: str, block_index: int) -> dict:
    """Close the open block early and open the next (MF3-b: unused time is lost).

    Idempotent and race-safe: ``block_index`` is the block the caller is leaving.
    When the attempt has already moved past it (a double click, a second tab, or
    an expiry that won the race) nothing changes and the current state is
    returned with ``advanced: false``. Leaving the LAST block returns
    ``submit: true`` — the route then submits through the normal submit path.
    """
    attempt = _fetch_attempt(supabase, user_id, attempt_id)
    snapshot = attempt.get("template_snapshot") or {}
    if not timing_blocks.is_locked(snapshot):
        raise ValueError("attempt has no locked timing blocks")
    if attempt.get("status") != "in_progress":
        return {"ok": True, "advanced": False, "submit": False, "status": attempt.get("status"),
                "current_block_index": None}
    plan = timing_blocks.plan_of(snapshot)
    attempt, state = _sync_blocks(supabase, attempt, _now())
    for _ in range(_BLOCK_CAS_RETRIES):
        if attempt.get("status") != "in_progress" or state.finished or state.current != int(block_index):
            return {
                "ok": True, "advanced": False, "submit": False, "status": attempt.get("status"),
                "current_block_index": None if state.finished else state.current,
            }
        state.advance(_now())
        if _write_blocks(supabase, attempt, state):
            return {
                "ok": True, "advanced": True, "submit": state.finished, "status": "in_progress",
                "current_block_index": None if state.finished else state.current,
            }
        attempt = _refetch(supabase, attempt)
        state = timing_blocks.BlockState(plan, attempt)
    raise RuntimeError("could not advance the timing block (concurrent writes)")


def _close_blocks_for_submit(supabase: Any, attempt: dict) -> dict:
    """Before a user submit of a locked attempt: expire what is past its
    deadline (beyond the save grace) and close the open block as ``submitted``.
    Best effort — CORR-1 re-derives block closes from ``submitted_at`` anyway —
    so a lost race never blocks the submit. Returns the (re-read) attempt."""
    now = _now()
    attempt, state = _sync_blocks(
        supabase, attempt, now - timedelta(seconds=timing_blocks.GRACE_SEC)
    )
    plan = timing_blocks.plan_of(attempt.get("template_snapshot") or {})
    for _ in range(_BLOCK_CAS_RETRIES):
        if state is None or state.finished or attempt.get("status") != "in_progress":
            return attempt
        state.close_for_submit(now)
        if _write_blocks(supabase, attempt, state):
            return _refetch(supabase, attempt)
        attempt = _refetch(supabase, attempt)
        state = timing_blocks.BlockState(plan, attempt)
    return attempt


def save_answer(
    supabase: Any,
    user_id: str,
    attempt_id: str,
    question_id: str,
    selected_option_id: str | None,
    is_marked_for_review: bool,
    client_seq: int,
    time_spent_sec: int,
    numeric_answer: float | None = None,
    text_answer: str | None = None,
    arrangement: list[str] | None = None,
) -> dict:
    """Idempotent upsert for a single answer.

    ``arrangement`` (EWP-SW-2-FIX1, SW2F-b) is a learner's segment order for a
    question whose frozen snapshot carries ``sequence``; it is mutually
    exclusive with ``selected_option_id``. A question without a frozen
    ``sequence`` (every mock question) refuses it. It sits behind the same
    ownership, replay and IPL-b lock checks as any save, and is kept in
    ``autosave_snapshot.response_meta.arrangement``.

    * PYQ sequence (FIX1): resolved now to the option naming that exact order
      and stored as a click would be; an order no option names raises
      ``OrderNotInChoicesError``.
    * Authored sequence (EWP-SW-2-FIX2, SW2F2-a/b): NOT resolved before the
      answer locks, so nothing signals the key early. Any permutation of the
      segment labels saves with ``selected_option_id = None``; a malformed one
      raises ``InvalidArrangementError``. The response never carries an
      option id. :func:`_resolve_authored_arrangement` resolves it at Check
      and at submit/finalise.

    ``text_answer`` (IPL-5) carries a typed answer for a ``text_entry`` item.
    It is written only when the request carries it (``""`` clears it), so an
    MCQ or numeric save writes exactly the columns it always did. The IPL-b
    lock below covers it like every other answer field.

    ``numeric_answer`` carries the learner's typed value for integer/numerical
    questions; it is mutually exclusive with ``selected_option_id`` (MCQ). Both
    are written every save so switching a question's answer clears the other
    modality.

    Rejected (raises ValueError) when:
      - attempt is not in_progress
      - attempt has expired
      - incoming client_seq ≤ stored client_seq (stale/duplicate)

    Raises ``AnswerLockedError`` (IPL-b) when the row was checked
    (``checked_at`` set) — a checked answer is final. The write itself is
    conditional on ``checked_at IS NULL``, so a check that lands between the
    read below and the update cannot be overwritten. An idempotent replay
    (``client_seq`` not newer) still acknowledges as ``already_recorded``.
    """
    attempt = _fetch_attempt(supabase, user_id, attempt_id)
    if attempt["status"] != "in_progress":
        raise ValueError("attempt is not in progress")
    snapshot = attempt.get("template_snapshot") or {}
    if timing_blocks.is_locked(snapshot):
        # MOCK-FIX-3: expire lazily (auto-submitting after the last block), then
        # accept a save only for the open block, or for a block that just
        # expired, within GRACE_SEC of its deadline.
        now = _now()
        attempt, block_state = _sync_blocks(supabase, attempt, now)
        if attempt.get("status") != "in_progress":
            raise ValueError("attempt is not in progress")
        q_block = timing_blocks.block_of_section(
            timing_blocks.plan_of(snapshot), _question_section_index(snapshot, question_id)
        )
        if not block_state.accepts_save(q_block, now):
            raise BlockClosedError(None if block_state.finished else block_state.current)
    if _time_remaining_sec(attempt) <= 0:
        raise ValueError("attempt has expired")
    if bool(attempt.get("section_locks_enabled")):
        expected = _question_section_index(snapshot, question_id)
        if expected is not None and expected != int(attempt.get("current_section_index") or 0):
            raise ValueError("question is outside current section")

    if arrangement is not None and selected_option_id is not None:
        raise ValueError("send either selected_option_id or arrangement, not both")
    existing_columns = "id,client_seq,time_spent_sec,checked_at"
    if arrangement is not None:
        existing_columns += ",question_snapshot"
    existing = _safe(
        lambda: supabase.table("mock_attempt_responses")
        .select(existing_columns)
        .eq("attempt_id", attempt_id)
        .eq("question_id", question_id)
        .limit(1)
        .execute(),
        default=None,
    )
    existing_rows = getattr(existing, "data", None) or []
    resolved_option_id: str | None = None
    authored_arrangement = False
    if arrangement is not None:
        if not existing_rows:
            raise LookupError("question not found in attempt")
        frozen_sequence = (existing_rows[0].get("question_snapshot") or {}).get("sequence")
        if not isinstance(frozen_sequence, dict):
            raise ValueError("arrangement is not accepted for this question")
        authored_arrangement = frozen_sequence.get("kind") == "authored"
        if not authored_arrangement:
            resolved_option_id = resolve_arrangement(frozen_sequence, list(arrangement))
    if existing_rows:
        stored_seq = int(existing_rows[0].get("client_seq") or 0)
        if client_seq <= stored_seq:
            # A client retry after a partial-failure write replays the same
            # client_seq. The row was already written (and the QUESTION_ANSWERED
            # event already emitted) on the first call, so we acknowledge without
            # re-processing — no duplicate row, no duplicate side effect.
            replay = {"ok": True, "idempotent": True, "status": "already_recorded"}
            if arrangement is not None and resolved_option_id is not None:
                replay["selected_option_id"] = resolved_option_id
            return replay
        if existing_rows[0].get("checked_at"):
            # IPL-b: a checked answer is locked.
            raise AnswerLockedError(question_id)
    if authored_arrangement:
        # SW2F2-b: any arrangement of the frozen labels saves, right or wrong;
        # only a malformed one is refused. Unresolved until the answer locks.
        if not is_valid_arrangement(frozen_sequence, list(arrangement)):
            raise InvalidArrangementError(question_id)
        selected_option_id = None
    elif arrangement is not None:
        if resolved_option_id is None:
            raise OrderNotInChoicesError(question_id)
        selected_option_id = resolved_option_id

    # TIME-1: time_spent_sec is the client's cumulative active seconds on the
    # question. Store the latest cumulative value but never let it decrease — a
    # resumed/stale client sending a smaller total must not erase recorded time.
    stored_time = int((existing_rows[0].get("time_spent_sec") if existing_rows else 0) or 0)
    time_spent_sec = max(stored_time, int(time_spent_sec or 0))
    duration_sec = int(snapshot.get("duration_sec") or 0)
    if duration_sec > 0:
        time_spent_sec = min(time_spent_sec, max(duration_sec, stored_time))

    payload = {
        "selected_option_id": selected_option_id,
        "numeric_answer": numeric_answer,
        "is_marked_for_review": is_marked_for_review,
        "is_visited": True,
        "time_spent_sec": time_spent_sec,
        "client_seq": client_seq,
        "updated_at": _now_iso(),
    }
    if text_answer is not None:
        payload["text_answer"] = text_answer.strip()[: interaction_meta.TEXT_ANSWER_MAX] or None
    if arrangement is not None:
        # SW2F-b / SW2F2-a: the submitted order. For a PYQ the option above
        # grades; for an authored item it is resolved when the answer locks.
        # Written only on an arrangement save.
        payload["autosave_snapshot"] = {"response_meta": {"arrangement": list(arrangement)}}

    try:
        result = (
            supabase.table("mock_attempt_responses")
            .update(payload)
            .eq("attempt_id", attempt_id)
            .eq("question_id", question_id)
            # IPL-b: never overwrite a checked (locked) answer, even when the
            # check lands after the read above.
            .is_("checked_at", None)
            .execute()
        )
    except Exception as exc:
        raise AnswerPersistenceError(
            f"DB write rejected for attempt={attempt_id} question={question_id}: {exc}"
        ) from exc
    updated_rows = getattr(result, "data", None) or []
    if not updated_rows:
        if existing_rows and _response_checked_at(supabase, attempt_id, question_id):
            raise AnswerLockedError(question_id)
        raise AnswerPersistenceError(
            f"answer update affected 0 rows: attempt={attempt_id} question={question_id}"
        )

    learner_cache.invalidate_user(user_id)

    # INVARIANT: events are telemetry, not source of truth.
    # mock_attempt_responses.selected_option_id is the only authority for scoring.
    # Never record QUESTION_ANSWERED before the response row update is confirmed.
    # See docs/mock_engine/attempt_save_semantics.md.
    record_server_event(
        supabase, attempt_id, user_id, QUESTION_ANSWERED,
        payload={
            "question_id": question_id,
            "selected_option_id": selected_option_id,
            "numeric_answer": numeric_answer,
            "is_marked_for_review": is_marked_for_review,
            "time_spent_sec": time_spent_sec,
            **({"text_answer": payload["text_answer"]} if "text_answer" in payload else {}),
            **({"arrangement": list(arrangement)} if arrangement is not None else {}),
        },
    )

    if arrangement is not None and not authored_arrangement:
        return {"ok": True, "idempotent": False, "selected_option_id": selected_option_id}
    return {"ok": True, "idempotent": False}


_NUMERIC_EPSILON = 1e-9


def _grade_numeric_response(snap: dict, r: dict) -> tuple[str, bool | None]:
    """Grade one integer/numerical response against its frozen ``numeric_answer``
    spec. Returns ``(bucket, is_correct)`` with bucket ∈ {correct, wrong,
    unattempted}. Fail-closed: a missing answer, an absent/invalid frozen spec,
    or a non-numeric submission all resolve to ``unattempted`` — never a
    false-positive ``correct``."""
    submitted = r.get("numeric_answer")
    if submitted is None:
        return "unattempted", None
    spec = snap.get("numeric_answer")
    if not isinstance(spec, dict):
        logger.warning(
            "mock_engine.grade integer response %s has no frozen numeric_answer spec — scored unattempted",
            r.get("id"),
        )
        return "unattempted", None
    try:
        val = float(submitted)
        target = float(spec.get("value"))
    except (TypeError, ValueError):
        return "unattempted", None
    tol_raw = spec.get("tolerance")
    try:
        tol = abs(float(tol_raw)) if tol_raw is not None else 0.0
    except (TypeError, ValueError):
        tol = 0.0
    # IMP-NUM-2: a small absolute epsilon so a value exactly on the tolerance
    # edge is not lost to float representation (12.45 vs 12.5 ± 0.05 computes
    # 0.05000000000000071). 1e-9 is far below any authored precision, so a
    # tolerance-0 exact match and every clear miss grade as before.
    return ("correct", True) if abs(val - target) <= tol + _NUMERIC_EPSILON else ("wrong", False)


def _grade_response(snap: dict, r: dict) -> tuple[str, bool | None]:
    """Deterministic grade for one response → ``(bucket, is_correct)``.

    Branches on the frozen ``question_type``. Fail-closed by construction: any
    type without an implemented deterministic scorer returns
    ``("unattempted", None)`` so it can never be silently mis-scored as correct
    (unsupported types are additionally blocked upstream at projection/selection;
    this is the last-line guard at the scorer itself).

    IPL-5: a ``text_entry`` item with a typed ``text_answer`` grades on its
    frozen accepted forms (:func:`interaction_meta.text_entry_matches`). Any
    other item, or one with no typed answer, grades exactly as before."""
    if r.get("text_answer"):
        typed_match = interaction_meta.text_entry_matches(snap.get("interaction"), r.get("text_answer"))
        if typed_match is not None:
            return ("correct", True) if typed_match else ("wrong", False)
    qtype = (snap.get("question_type") or "mcq").lower()
    if qtype == "integer":
        return _grade_numeric_response(snap, r)
    if qtype == "mcq":
        selected = r.get("selected_option_id")
        if not selected:
            # EWP-SW-2-FIX2 (SW2F2-c): an authored arrangement that resolved to
            # no option was answered, and is wrong — never skipped.
            if _authored_arrangement(snap, r) is not None:
                return "wrong", False
            return "unattempted", None
        if selected == snap.get("correct_option_id"):
            return "correct", True
        return "wrong", False
    logger.warning(
        "mock_engine.grade unsupported question_type=%s (response %s) — scored unattempted (fail-closed)",
        qtype,
        r.get("id"),
    )
    return "unattempted", None


def _finalize_submission(
    supabase: Any,
    attempt: dict,
    user_id: str,
    *,
    submitted_at: str,
    event_type: str,
) -> tuple[dict, list[dict], list[dict]]:
    """Score an in-progress attempt and flip it to ``submitted``.

    Shared by the user-initiated ``submit_attempt`` and the sweeper's
    ``auto_submit_attempt``. Handles only the deterministic, snapshot-based work
    (scoring, status flip, lifecycle event, Mocks.jsx compat row). Derivation is
    NOT run here — callers decide whether to run it inline or schedule a job.
    """
    attempt_id = attempt["id"]
    resp_rows = _safe(
        lambda: supabase.table("mock_attempt_responses")
        .select("*")
        .eq("attempt_id", attempt_id)
        .execute(),
        default=None,
    )
    responses = getattr(resp_rows, "data", None) or []

    snapshot = attempt.get("template_snapshot") or {}
    neg_marking = bool(snapshot.get("negative_marking", True))

    total_correct = 0
    total_wrong = 0
    total_unattempted = 0
    score_raw = 0.0
    updates = []

    for r in responses:
        # EWP-SW-2-FIX2 (SW2F2-c): submit/finalise locks every answer, so an
        # authored arrangement still unresolved is resolved (and persisted)
        # before it is graded. Idempotent; a no-op for every other row.
        _resolve_authored_arrangement(supabase, r)

    for r in responses:
        snap = r.get("question_snapshot") or {}
        marks = float(snap.get("marks") or 1)
        neg = float(snap.get("negative_marks") or 0)

        bucket, is_correct = _grade_response(snap, r)
        # PACK-SEL-1 (E3): a qualifying section's questions are graded and keep
        # their marks_awarded, but stay out of the attempt's total and counts.
        counted = 0 if _is_qualifying(r) else 1
        if bucket == "correct":
            total_correct += counted
            awarded = marks
            score_raw += marks * counted
        elif bucket == "wrong":
            total_wrong += counted
            if neg_marking:
                awarded = -neg
                score_raw -= neg * counted
            else:
                awarded = 0.0
        else:  # unattempted (incl. fail-closed for ungradeable/unsupported types)
            total_unattempted += counted
            awarded = 0.0

        updates.append({
            "id": r["id"],
            "is_correct": is_correct,
            "marks_awarded": awarded,
        })

    # Per-response score writes are correctness-critical: a silent failure here
    # would flip the attempt to ``submitted`` (below) while individual responses
    # keep null/stale marks. Use safe_required and raise on failure so the
    # attempt is left ``in_progress`` (the safe state) and the caller can retry —
    # re-scoring is idempotent because marks come from the frozen snapshot and
    # these are overwrites, not increments.
    for upd in updates:
        written = safe_required(
            lambda u=upd: supabase.table("mock_attempt_responses")
            .update({"is_correct": u["is_correct"], "marks_awarded": u["marks_awarded"]})
            .eq("id", u["id"])
            .execute(),
            op="mock_engine.finalize_response_score",
            log=logger,
        )
        if written is None:
            raise SubmissionPersistenceError(
                f"response score write failed: attempt={attempt_id} response={upd['id']}"
            )

    scored = [r for r in responses if not _is_qualifying(r)]
    total_q = len(scored)
    max_score = sum(
        (_to_decimal_marks((r.get("question_snapshot") or {}).get("marks") or 1)
         for r in scored),
        Decimal("0"),
    )
    max_score_float = float(max_score)
    pct = round(score_raw / max_score_float * 100, 2) if max_score_float > 0 else 0.0

    # Attempt finalization is correctness-critical: this flip + aggregate scores
    # is the headline result the client reads back. A silent failure must not be
    # reported as a successful submission. Raising here (before the submitted
    # event and the mock_tests compat row below) leaves the attempt
    # ``in_progress`` so a retry re-runs cleanly.
    finalized = safe_required(
        lambda: supabase.table("mock_attempts")
        .update({
            "status": "submitted",
            "submitted_at": submitted_at,
            "score_raw": round(score_raw, 2),
            "score_percentage": pct,
            "total_correct": total_correct,
            "total_wrong": total_wrong,
            "total_unattempted": total_unattempted,
        })
        .eq("id", attempt_id)
        .execute(),
        op="mock_engine.finalize_attempt",
        log=logger,
    )
    if finalized is None:
        raise AttemptFinalizationError(
            f"attempt finalization write failed: attempt={attempt_id}"
        )

    learner_cache.invalidate_user(user_id)

    # Server-authoritative event — written immediately after the status flip.
    record_server_event(
        supabase, attempt_id, user_id, event_type,
        payload={
            "score_raw": round(score_raw, 2),
            "score_percentage": pct,
            "total_correct": total_correct,
            "total_wrong": total_wrong,
            "total_unattempted": total_unattempted,
        },
        occurred_at=submitted_at,
    )

    # Compatibility row for existing Mocks.jsx analytics
    _emit_mock_tests_row(supabase, user_id, attempt, score_raw, max_score,
                         total_correct, total_wrong, total_q, submitted_at)

    updated_attempt = {
        **attempt,
        "status": "submitted",
        "submitted_at": submitted_at,
        "score_raw": round(score_raw, 2),
        "score_percentage": pct,
        "total_correct": total_correct,
        "total_wrong": total_wrong,
        "total_unattempted": total_unattempted,
    }
    return updated_attempt, responses, updates


def _repair_submitted_side_effects(supabase: Any, attempt_id: str) -> None:
    """Idempotently reconcile post-finalize side effects for a submitted attempt.

    Covers the ambiguous case where the ``mock_attempts`` finalization UPDATE
    committed on the server but the client call raised before the submitted
    event, the ``mock_tests`` compat row, or analytics derivation ran — so the
    resubmit fast path would otherwise skip them forever. Self-healing and
    best-effort: when a side effect is missing it schedules the existing retry
    job (the sweeper drains it and both jobs are idempotent). Never raises — a
    repair failure must not break an otherwise-successful resubmit. The
    ATTEMPT_SUBMITTED event is telemetry only (not source of truth) and is
    intentionally not re-emitted here to avoid duplicate events.
    """
    compat = _safe(
        lambda: supabase.table("mock_tests")
        .select("id")
        .eq("mock_attempt_id", attempt_id)
        .limit(1)
        .execute(),
        default=None,
    )
    if not getattr(compat, "data", None):
        schedule_job(supabase, JOB_MOCK_TESTS_RETRY, attempt_id)

    summary = _safe(
        lambda: supabase.table("mock_attempt_summary")
        .select("attempt_id")
        .eq("attempt_id", attempt_id)
        .limit(1)
        .execute(),
        default=None,
    )
    if not getattr(summary, "data", None):
        schedule_job(supabase, JOB_ANALYTICS_RETRY, attempt_id)


def submit_attempt(
    supabase: Any,
    user_id: str,
    attempt_id: str,
    claimed_answered_count: int | None = None,
) -> dict:
    """Score and finalise the attempt. Idempotent — second call returns same result."""
    attempt = _fetch_attempt(supabase, user_id, attempt_id)

    if attempt["status"] == "submitted":
        # Reconcile the ambiguous "finalization UPDATE committed but the client
        # raised before the side effects ran" case: a retry would otherwise take
        # this fast path and never (re)create the mock_tests compat row or
        # analytics, leaving a submitted attempt missing from history/analytics.
        _repair_submitted_side_effects(supabase, attempt_id)
        return _build_result(supabase, attempt)

    if attempt["status"] != "in_progress":
        raise ValueError("attempt is not in progress")

    if timing_blocks.is_locked(attempt.get("template_snapshot") or {}):
        # MOCK-FIX-3: close the open block as submitted (or, past the last
        # deadline and its grace, the expiry auto-submits it first).
        attempt = _close_blocks_for_submit(supabase, attempt)
        if attempt.get("status") == "submitted":
            return _build_result(supabase, attempt)
        if attempt.get("status") != "in_progress":
            raise ValueError("attempt is not in progress")

    if claimed_answered_count is not None:
        resp_rows = _safe(
            lambda: supabase.table("mock_attempt_responses")
            .select("selected_option_id")
            .eq("attempt_id", attempt_id)
            .execute(),
            default=None,
        )
        db_answered = sum(
            1 for r in (getattr(resp_rows, "data", None) or [])
            if r.get("selected_option_id") is not None
        )
        if claimed_answered_count > db_answered:
            raise SubmitConsistencyError(
                f"client claims {claimed_answered_count} answered, "
                f"DB has {db_answered}; refusing to submit"
            )

    now_iso = _now_iso()
    updated_attempt, responses, updates = _finalize_submission(
        supabase, attempt, user_id, submitted_at=now_iso, event_type=ATTEMPT_SUBMITTED,
    )

    try:
        attempt_analytics.compute_and_persist(supabase, attempt_id)
        _complete_job(supabase, JOB_ANALYTICS_RETRY, attempt_id)
    except Exception as exc:  # noqa: BLE001
        logger.error("derivation failed attempt=%s", attempt_id, exc_info=exc)
        schedule_job(supabase, JOB_ANALYTICS_RETRY, attempt_id, last_error=str(exc))

    return _build_result(supabase, updated_attempt, responses=responses, updates=updates)


def auto_submit_attempt(supabase: Any, attempt_id: str) -> dict:
    """Submit an expired in-progress attempt on the user's behalf (sweeper path).

    Idempotent: a no-op once the attempt has left ``in_progress``. Stamps
    ``submitted_at`` with the attempt's ``expires_at`` (the moment the window
    actually closed, not the sweeper's wall clock) and emits
    ``attempt.auto_submitted``. Derivation is scheduled as an ``analytics_retry``
    job rather than run synchronously, so one slow derivation cannot stall the
    sweep batch.
    """
    attempt = _fetch_attempt_by_id(supabase, attempt_id)
    if attempt is None or attempt.get("status") != "in_progress":
        return {"ok": True, "skipped": True}

    submitted_at = attempt.get("expires_at") or _now_iso()
    _finalize_submission(
        supabase, attempt, attempt["user_id"],
        submitted_at=submitted_at, event_type=ATTEMPT_AUTO_SUBMITTED,
    )
    schedule_job(supabase, JOB_ANALYTICS_RETRY, attempt_id)
    # D2 (revised): do NOT eagerly enqueue mastery_retry here. The
    # JOB_ANALYTICS_RETRY handler (D4) is the single resolution point for mastery
    # mode, calling get_or_resolve_pinned_mastery_flag after analytics succeeds.
    # Eager enqueue here would resolve the flag from the current env before
    # analytics runs, racing with any FF or allowlist change between auto-submit
    # and the analytics job, and could create a conflicting live+shadow pair for
    # the same attempt.
    return {"ok": True, "skipped": False, "submitted_at": submitted_at}


def get_result(supabase: Any, user_id: str, attempt_id: str) -> dict:
    attempt = _fetch_attempt(supabase, user_id, attempt_id)
    if attempt["status"] != "submitted":
        raise ValueError("attempt not yet submitted")
    out = _build_result(supabase, attempt)
    # CUT-1: score vs. the last published cutoff — an additive, optional field,
    # present only for a full mock whose exam phase has a published cutoff.
    # Read-only and fail-closed: any miss leaves the result exactly as before.
    try:
        from app.study_os.cutoff_compare import compare_for_attempt

        compare = compare_for_attempt(supabase, user_id, attempt, out.get("score_raw"))
    except Exception as exc:  # noqa: BLE001
        logger.warning("cutoff_compare failed attempt=%s: %s", attempt_id, exc)
        compare = None
    if compare is not None:
        out["cutoff_compare"] = compare
    return out


# ── internal helpers ───────────────────────────────────────────────────────────

def _fetch_attempt(supabase: Any, user_id: str, attempt_id: str) -> dict:
    rows = _safe(
        lambda: supabase.table("mock_attempts")
        .select("*")
        .eq("id", attempt_id)
        .eq("user_id", user_id)
        .limit(1)
        .execute(),
        default=None,
    )
    items = getattr(rows, "data", None) or []
    if not items:
        raise LookupError("attempt not found")
    return items[0]


def _fetch_attempt_by_id(supabase: Any, attempt_id: str) -> dict | None:
    """Fetch an attempt without an owner filter — for system/sweeper paths."""
    rows = _safe(
        lambda: supabase.table("mock_attempts")
        .select("*")
        .eq("id", attempt_id)
        .limit(1)
        .execute(),
        default=None,
    )
    return (getattr(rows, "data", None) or [None])[0]


def _time_remaining_sec(attempt: dict) -> int:
    expires_str = attempt.get("expires_at")
    if not expires_str:
        return 0
    try:
        expires = datetime.fromisoformat(expires_str.replace("Z", "+00:00"))
        delta = (expires - _now()).total_seconds()
        return max(0, int(delta))
    except Exception:  # noqa: BLE001
        return 0


def _practice_aware_time_remaining_sec(attempt: dict, snapshot: dict) -> int | None:
    """Countdown surfaced to the attempt shell.

    The countdown reads the SAME ``expires_at`` deadline that save/submit/auto-submit
    enforce — never a second, display-only clock. The only special case is UNTIMED
    practice: its ``expires_at`` is the long abandonment TTL, which must not read as a
    learner clock, so it surfaces ``None`` (the shell renders ``--`` and never
    auto-submits). Timed practice and real/generated mocks fall through to the shared
    ``expires_at`` remaining.
    """
    if snapshot.get("practice") and int(snapshot.get("duration_sec") or 0) <= 0:
        return None
    return _time_remaining_sec(attempt)


def _serialise_question_for_attempt(q: dict, *, marks_per_correct: float, marks_per_wrong: float) -> dict:
    """Serialise a question for the attempt GET response.

    PR2: marks come from the frozen question_snapshot (which was written at
    attempt-start with template-level marks), not from the live question row.
    Callers should prefer reading from question_snapshot; this helper is used
    when re-hydrating from the snapshot dict directly.
    """
    return {
        "question_id": q["id"],
        "question_text": q["question_text"],
        "question_type": q["question_type"],
        # Explicit ``is None``: a frozen 0 penalty must stay 0 (MOCK-FIX-1).
        "marks": float(q["marks"] if q.get("marks") is not None else marks_per_correct),
        "negative_marks": float(
            q["negative_marks"] if q.get("negative_marks") is not None else marks_per_wrong
        ),
        "stimuli": stimulus_media.public_stimuli(q.get("stimuli")),
        "section_id": q.get("section_id"),
        "options": [
            {
                "id": o["id"],
                "option_text": o["option_text"],
                "option_index": o["option_index"],
                "source_label": o.get("source_label"),
                "display_order": o.get("display_order"),
            }
            for o in _ordered_options(q)
        ],
    }


def _is_qualifying(response: dict) -> bool:
    """PACK-SEL-1 (E3): the response's question was frozen from a qualifying
    section (``question_snapshot.qualifying``, set by the generated start)."""
    return (response.get("question_snapshot") or {}).get("qualifying") is True


def _qualifying_sections(snapshot: dict, responses: list[dict], upd_by_id: dict) -> list[dict]:
    """Per qualifying section: its own score, apart from the attempt's total."""
    out = []
    for sec in snapshot.get("sections") or []:
        if sec.get("selection_kind") != "qualifying":
            continue
        idx = sec.get("section_index")
        row = {"section_index": idx, "section_label": sec.get("section_label"),
               "correct": 0, "wrong": 0, "unattempted": 0, "marks": 0.0, "max_marks": 0.0}
        for r in responses:
            snap = r.get("question_snapshot") or {}
            if snap.get("section_index") != idx or snap.get("qualifying") is not True:
                continue
            upd = upd_by_id.get(r["id"], {})
            is_correct = upd.get("is_correct", r.get("is_correct"))
            row["correct" if is_correct is True else "wrong" if is_correct is False else "unattempted"] += 1
            row["marks"] += float(upd.get("marks_awarded", r.get("marks_awarded")) or 0)
            row["max_marks"] += float(snap.get("marks") or 0)
        row["marks"] = round(row["marks"], 2)
        out.append(row)
    return out


def _build_result(
    supabase: Any,
    attempt: dict,
    responses: list[dict] | None = None,
    updates: list[dict] | None = None,
) -> dict:
    if responses is None:
        resp_rows = _safe(
            lambda: supabase.table("mock_attempt_responses")
            .select("*")
            .eq("attempt_id", attempt["id"])
            .execute(),
            default=None,
        )
        responses = getattr(resp_rows, "data", None) or []

    upd_by_id = {u["id"]: u for u in (updates or [])}

    per_question = []
    for r in responses:
        snap = r.get("question_snapshot") or {}
        upd = upd_by_id.get(r["id"], {})
        is_correct = upd.get("is_correct", r.get("is_correct"))
        marks_awarded = upd.get("marks_awarded", r.get("marks_awarded"))
        correct_opt = snap.get("correct_option_id")
        num_spec = snap.get("numeric_answer") if isinstance(snap.get("numeric_answer"), dict) else None
        per_question.append({
            "question_id": r["question_id"],
            "question_text": snap.get("question_text"),
            "question_type": snap.get("question_type"),
            "selected_option_id": r.get("selected_option_id"),
            "correct_option_id": correct_opt,
            # Numeric review (integer/numerical): the learner's typed value and,
            # post-submit, the correct value + tolerance from the frozen snapshot.
            "numeric_answer": r.get("numeric_answer"),
            "correct_numeric_answer": num_spec.get("value") if num_spec else None,
            "numeric_tolerance": num_spec.get("tolerance") if num_spec else None,
            "is_correct": is_correct,
            "marks_awarded": marks_awarded,
            "options": snap.get("options") or [],
            "stimuli": stimulus_media.public_stimuli(snap.get("stimuli")),
            "section_id": snap.get("section_id"),
            "explanation": snap.get("explanation"),
            # Per-question client dwell, so the result Time tab can render a real
            # dwell distribution instead of an empty placeholder chart.
            "time_spent_sec": int((r or {}).get("time_spent_sec") or 0),
            # MOCK-SIZE-1: the band frozen at start (a missing tag is medium).
            "difficulty": snap.get("difficulty") or "medium",
        })

    summary_rows = _safe(lambda: supabase.table("mock_attempt_summary").select("*").eq("attempt_id", attempt["id"]).limit(1).execute(), default=None)
    summary = (getattr(summary_rows, "data", None) or [None])[0]
    section_rows = _safe(lambda: supabase.table("mock_attempt_section_breakdown").select("*").eq("attempt_id", attempt["id"]).order("section_index").execute(), default=None)
    # score_raw/score_percentage originate as Decimal and are persisted via
    # model_dump(mode="json"), i.e. as JSON strings. Coerce back to a number so
    # the result contract is numeric regardless of which source (summary vs
    # attempt row) supplies the value.
    def _as_number(v):
        if isinstance(v, str):
            try:
                return float(v)
            except ValueError:
                return v
        return v

    # Timing analytics (PR #942 item 6). The durable source is the per-response
    # `time_spent_sec` (client dwell, persisted by save_answer); prefer a stored
    # summary total when present. `time_remaining_sec` is derived from the frozen
    # template duration; `avg_time_per_q_sec` is dwell / question count.
    question_count = len(per_question)
    dwell_total = sum(int((r or {}).get("time_spent_sec") or 0) for r in responses)
    summary_time = (summary or {}).get("time_used_sec")
    try:
        time_used_sec = int(summary_time) if summary_time is not None else dwell_total
    except (TypeError, ValueError):
        time_used_sec = dwell_total
    snap = attempt.get("template_snapshot") or {}
    duration_sec = int(snap.get("duration_sec") or 0)
    time_remaining_sec = max(0, duration_sec - time_used_sec) if duration_sec else None
    avg_time_per_q_sec = round(time_used_sec / question_count, 1) if question_count else 0
    qualifying = _qualifying_sections(snap, responses, upd_by_id)

    return {
        # PACK-SEL-1 (E3): qualifying sections, scored apart from the total.
        **({"qualifying_sections": qualifying} if qualifying else {}),
        "attempt_id": attempt["id"],
        "status": attempt.get("status"),
        "submitted_at": attempt.get("submitted_at"),
        "score_raw": _as_number((summary or {}).get("score_raw", attempt.get("score_raw"))),
        "score_percentage": _as_number((summary or {}).get("score_percentage", attempt.get("score_percentage"))),
        "total_correct": (summary or {}).get("total_correct", attempt.get("total_correct")),
        "total_wrong": (summary or {}).get("total_wrong", attempt.get("total_wrong")),
        "total_unattempted": (summary or {}).get("total_unattempted", attempt.get("total_unattempted")),
        "time_used_sec": time_used_sec,
        "time_remaining_sec": time_remaining_sec,
        "avg_time_per_q_sec": avg_time_per_q_sec,
        "section_breakdown": getattr(section_rows, "data", None) or [],
        "per_question": per_question,
        # ADAPT-1: mode + "why these topics" for an adaptive mock.
        "mode": attempt_mode(snap),
        "adaptive_plan": snap.get("adaptive_plan"),
        # MOCK-SIZE-1: fixed topic / subject test — kind, mix served, and
        # accuracy per difficulty band (None for every other attempt).
        "test_kind": snap.get("test_kind"),
        "difficulty_mix": snap.get("difficulty_mix"),
        "difficulty_breakdown": _difficulty_breakdown(per_question) if snap.get("test_kind") else None,
    }


def _difficulty_breakdown(per_question: list[dict]) -> list[dict]:
    """Per band, in easy / medium / hard order: questions, correct, wrong,
    unattempted and accuracy % over the attempted ones (None when none)."""
    out = []
    for band in ("easy", "medium", "hard"):
        rows = [q for q in per_question if (q.get("difficulty") or "medium") == band]
        correct = sum(1 for q in rows if q.get("is_correct") is True)
        wrong = sum(1 for q in rows if q.get("is_correct") is False)
        attempted = correct + wrong
        out.append({
            "band": band,
            "questions": len(rows),
            "correct": correct,
            "wrong": wrong,
            "unattempted": len(rows) - attempted,
            "accuracy_pct": round(100 * correct / attempted, 1) if attempted else None,
        })
    return out



def get_analytics(supabase: Any, user_id: str, attempt_id: str) -> dict:
    attempt = _fetch_attempt(supabase, user_id, attempt_id)
    if attempt.get("status") != "submitted":
        raise ValueError("attempt not yet submitted")
    topics = _safe(lambda: supabase.table("mock_attempt_topic_breakdown").select("*").eq("attempt_id", attempt_id).execute(), default=None)
    classes = _safe(lambda: supabase.table("mock_attempt_response_classification").select("*").eq("attempt_id", attempt_id).execute(), default=None)
    summary_rows = _safe(lambda: supabase.table("mock_attempt_summary").select("analytics_quality").eq("attempt_id", attempt_id).limit(1).execute(), default=None)
    topic_breakdown = getattr(topics, "data", None) or []
    # Attach a learner-friendly `topic_name` so the result Topic heatmap labels
    # rows with real names instead of raw topic UUIDs. Fail-open: on a read miss
    # the row keeps whatever name is absent and the UI falls back gracefully.
    topic_ids = [t.get("topic_id") for t in topic_breakdown if t.get("topic_id")]
    if topic_ids:
        name_rows = _safe(
            lambda: supabase.table("topics").select("id, name").in_("id", topic_ids).execute(),
            default=None,
        )
        names = {r.get("id"): r.get("name") for r in (getattr(name_rows, "data", None) or [])}
        for t in topic_breakdown:
            t["topic_name"] = names.get(t.get("topic_id"))
    return {
        "attempt_id": attempt_id,
        "topic_breakdown": topic_breakdown,
        "response_classification": getattr(classes, "data", None) or [],
        "analytics_quality": ((getattr(summary_rows, "data", None) or [{}])[0]).get("analytics_quality") or {},
    }


def _explanation_for_snapshot(explanation: dict | None, snap: dict) -> dict | None:
    """Fit a verified explanation DTO to one frozen question snapshot.

    ``option_rationales`` is keyed by ``pyq_options.id``, which is what this has
    to resolve to one of the snapshot's options. There are two ways, and the
    order between them is the point of EXPL-OPTID-01:

    1. **By identity.** Migration 307 put ``pyq_option_id`` on
       ``mock_question_options``, and the snapshot is a copy of those rows, so a
       question projected after 307 carries the source option id on every option.
       Matching on it is exact and survives the options being re-ordered,
       re-labelled or re-projected.
    2. **By position**, the pre-307 fallback: the ``option_index`` that
       ``pyq_explanations`` recomputed from the options verified NOW, against the
       ordering the projection used. Correct only while that ordering still holds.
       Used only where the snapshot carries no ``pyq_option_id`` — a question
       projected before 307, or one whose 307 backfill was left NULL because the
       mapping was ambiguous.

    Identity wins wherever it is available, per option rather than per question,
    so a partially backfilled question uses the real id for the options that have
    one. Either way the resolved index must be present among the frozen options;
    anything else is dropped rather than rendered against the wrong option, and so
    is a rationale that resolved to nothing at all. ``pyq_option_id`` is an
    internal join key and is stripped here, so the learner payload is unchanged.
    """
    if not explanation:
        return None
    frozen_options = [o for o in (snap.get("options") or []) if isinstance(o, dict)]
    frozen_indexes = {
        o.get("option_index") for o in frozen_options if o.get("option_index") is not None
    }
    index_by_pyq_option_id = {
        str(o["pyq_option_id"]): o.get("option_index")
        for o in frozen_options
        if o.get("pyq_option_id") and o.get("option_index") is not None
    }

    # Authored explanations key rationales by the bank option id itself, which
    # the snapshot freezes as `id` (REG-CORPUS-02).
    index_by_mock_option_id = {
        str(o["id"]): o.get("option_index")
        for o in frozen_options
        if o.get("id") and o.get("option_index") is not None
    }

    fitted: list[dict] = []
    for rationale in explanation.get("option_rationales") or []:
        if rationale.get("mock_option_id"):
            index = index_by_mock_option_id.get(str(rationale["mock_option_id"]))
        else:
            index = index_by_pyq_option_id.get(str(rationale.get("pyq_option_id")))
        if index is None and not rationale.get("mock_option_id"):
            index = rationale.get("option_index")
        if index not in frozen_indexes:
            continue
        fitted.append({"option_index": index, "rationale": rationale.get("rationale")})
    fitted.sort(key=lambda r: r["option_index"])
    return {**explanation, "option_rationales": fitted}


def _review_explanation_lookup(supabase: Any, snaps_by_qid: dict[str, dict]):
    """``qid -> fitted verified explanation | None`` for the given questions.

    Verified-only structured PYQ explanations (EXPL-READ-01), read ONCE for the
    whole set: a LIVE read, NOT frozen into question_snapshot, so an explanation
    later unverified disappears from subsequent reads and a newly verified one
    reaches attempts already taken. Keyed on pyq_questions.id, so bank ids are
    mapped through the snapshot's frozen pyq_question_id. REG-CORPUS-02:
    authored rows (no PYQ lineage) carry theirs keyed by the bank id itself —
    same table, same verified-only gate, same DTO. Fail-soft inside the readers.
    Shared by ``get_review`` (all questions) and ``check_answer`` (one)."""
    pyq_id_by_qid = {qid: snap.get("pyq_question_id") for qid, snap in snaps_by_qid.items()}
    explanations_by_pyq_id = explanations_for_pyq_questions(
        supabase, [pid for pid in pyq_id_by_qid.values() if pid]
    )
    explanations_by_mock_id = explanations_for_mock_questions(
        supabase, [qid for qid, pid in pyq_id_by_qid.items() if not pid]
    )

    def lookup(qid: str) -> dict | None:
        return _explanation_for_snapshot(
            explanations_by_pyq_id.get(pyq_id_by_qid.get(qid))
            or explanations_by_mock_id.get(qid),
            snaps_by_qid.get(qid) or {},
        )

    return lookup


def _review_question_block(
    r: dict,
    snap: dict,
    *,
    error_type: str | None,
    solution_strategies: list,
    pyq_explanation: dict | None,
) -> dict:
    """The per-question review fields, in review order. One builder for
    ``get_review`` and ``check_answer`` so the two cannot drift. Reads only
    this question's own response row and frozen snapshot.

    IPL-4: the frozen ``interaction`` block is private (e.g. every accepted
    type-in spelling), so it never leaves inside ``question_snapshot``; its
    keyed view is the sibling ``interaction_reveal``, present only when the
    question froze one.

    MEDIA-1: a frozen ``stimulus_media`` reference (asset id) is private too;
    the stimuli leave through :func:`stimulus_media.public_stimuli`."""
    frozen_interaction = snap.get("interaction")
    # TRAP-1: a trap drill freezes per-option insights privately; they leave
    # only as the sibling ``trap_insights`` below, like ``interaction``.
    frozen_trap_insights = snap.get("trap_insights")
    if "interaction" in snap or "trap_insights" in snap:
        snap = {k: v for k, v in snap.items() if k not in ("interaction", "trap_insights")}
    snap = stimulus_media.public_snapshot(snap)
    block = {
        "question_snapshot": snap,
        "selected_option_id": r.get("selected_option_id"),
        # EWP-SW-2-FIX2: the learner's own arrangement for an authored sequence
        # item (after lock; the resolved option is selected_option_id above).
        **({"arrangement": _authored_arrangement(snap, r)}
           if isinstance(snap.get("sequence"), dict) and snap["sequence"].get("kind") == "authored" else {}),
        # Learner's numeric answer for integer/numerical review; the correct
        # value + tolerance are available to the UI from question_snapshot.numeric_answer.
        "numeric_answer": r.get("numeric_answer"),
        "is_correct": r.get("is_correct"),
        "error_type": error_type,
        "explanation": snap.get("explanation"),
        "common_trap": snap.get("common_trap"),
        # Sibling of question_snapshot (never merged into it — it's a live read).
        "solution_strategies": solution_strategies,
        # Same contract: a live, verified-only sibling. None when the question
        # is authored, has no PYQ lineage, or has no verified explanation —
        # in which case nothing about this row changes from before.
        "pyq_explanation": pyq_explanation,
        "time_spent_sec": int(r.get("time_spent_sec") or 0),
    }
    revealed = interaction_meta.reveal(frozen_interaction)
    if revealed is not None:
        block["interaction_reveal"] = revealed
    if isinstance(frozen_trap_insights, list):
        block["trap_insights"] = frozen_trap_insights
    return block


def get_review(supabase: Any, user_id: str, attempt_id: str) -> dict:
    attempt = _fetch_attempt(supabase, user_id, attempt_id)
    if attempt.get("status") != "submitted":
        raise ValueError("attempt not yet submitted")
    resp_rows = _safe(lambda: supabase.table("mock_attempt_responses").select("*").eq("attempt_id", attempt_id).execute(), default=None)
    cls_rows = _safe(lambda: supabase.table("mock_attempt_response_classification").select("question_id,error_type").eq("attempt_id", attempt_id).execute(), default=None)
    cls = {r.get("question_id"): r.get("error_type") for r in (getattr(cls_rows, "data", None) or [])}

    # Response-row order from PostgREST is not guaranteed. Drive the review
    # order — and the immutable 1-based `attempt_order` the UI numbers by — from
    # the attempt order frozen at start in `template_snapshot.question_ids`
    # (the same source `get_attempt` iterates). Any response row missing from
    # the snapshot is appended in row order as a defensive fallback.
    by_qid = {r.get("question_id"): r for r in (getattr(resp_rows, "data", None) or []) if r.get("question_id")}
    snapshot = attempt.get("template_snapshot") or {}
    ordered_ids = [qid for qid in (snapshot.get("question_ids") or []) if qid in by_qid]
    seen = set(ordered_ids)
    for r in (getattr(resp_rows, "data", None) or []):
        qid = r.get("question_id")
        if qid and qid not in seen:
            ordered_ids.append(qid)
            seen.add(qid)

    # Verified-only "Solution Strategy" projection (GQR-S1), read ONCE for the
    # whole attempt (batched, no N+1). A LIVE read — deliberately NOT frozen into
    # question_snapshot — so a strategy later unverified/inactive disappears from
    # subsequent review reads. Fail-soft inside strategies_for_questions: a source
    # error yields [] and never breaks the review response.
    strategies = strategies_for_questions(supabase, ordered_ids)

    # Verified-only structured PYQ explanations (EXPL-READ-01), read ONCE for the
    # whole attempt on the same terms as the strategies above: a LIVE read, NOT
    # frozen into question_snapshot, so an explanation later unverified disappears
    # from subsequent review reads and a newly verified one reaches attempts
    # already taken. Keyed on pyq_questions.id, so bank ids are mapped through the
    # snapshot's frozen pyq_question_id; authored questions carry none and are
    # simply absent. Fail-soft inside explanations_for_pyq_questions.
    pyq_explanation_for = _review_explanation_lookup(
        supabase,
        {qid: by_qid[qid].get("question_snapshot") or {} for qid in ordered_ids},
    )

    # Set-aware strategies are keyed by canonical pyq_stimuli.id retained in each
    # frozen question snapshot. Keep one payload entry per shared stimulus instead
    # of copying the same strategy onto every question.
    stimulus_groups: dict[str, dict] = {}
    for i, qid in enumerate(ordered_ids):
        snap = by_qid[qid].get("question_snapshot") or {}
        for stimulus in (snap.get("stimuli") or []):
            stimulus_id = stimulus.get("pyq_stimulus_id") if isinstance(stimulus, dict) else None
            if not stimulus_id:
                continue
            group = stimulus_groups.setdefault(
                stimulus_id,
                {
                    "pyq_stimulus_id": stimulus_id,
                    "question_ids": [],
                    "first_attempt_order": i + 1,
                    "scopes": [],
                },
            )
            if qid not in group["question_ids"]:
                group["question_ids"].append(qid)
                group["scopes"].append(
                    {
                        "topic_id": snap.get("topic_id"),
                        "microtopic_id": snap.get("microtopic_id"),
                    }
                )

    stimulus_strategies = strategies_for_stimuli(
        supabase,
        {stimulus_id: group["scopes"] for stimulus_id, group in stimulus_groups.items()},
    )

    questions = []
    for i, qid in enumerate(ordered_ids):
        r = by_qid[qid]
        snap = r.get("question_snapshot") or {}
        questions.append({
            "question_id": qid,
            "attempt_order": i + 1,
            **_review_question_block(
                r, snap,
                error_type=cls.get(qid),
                solution_strategies=strategies.get(qid, []),
                pyq_explanation=pyq_explanation_for(qid),
            ),
        })
    strategy_groups = [
        {
            "pyq_stimulus_id": group["pyq_stimulus_id"],
            "question_ids": group["question_ids"],
            "first_attempt_order": group["first_attempt_order"],
            "strategies": stimulus_strategies.get(stimulus_id, []),
        }
        for stimulus_id, group in stimulus_groups.items()
        if stimulus_strategies.get(stimulus_id)
    ]
    strategy_groups.sort(key=lambda group: group["first_attempt_order"])
    return {
        "attempt_id": attempt_id,
        "questions": questions,
        "stimulus_solution_strategies": strategy_groups,
    }

# ── MEDIA-1: stimulus media ──────────────────────────────────────────────────


def get_stimulus_media(
    supabase: Any, user_id: str, attempt_id: str, stimulus_ref: str, *, ttl_seconds: int
) -> dict:
    """A short-lived signed URL for media frozen into the caller's own attempt
    (MD-c): ``{url, expires_in, alt_text}``.

    ``stimulus_ref`` is looked up only inside this attempt's frozen snapshots;
    no asset id is ever accepted. ``LookupError`` (404) for a missing/foreign
    attempt, an unknown ref, or a source that no longer passes the media gate.
    """
    _fetch_attempt(supabase, user_id, attempt_id)
    rows = safe_required(
        lambda: supabase.table("mock_attempt_responses")
        .select("question_snapshot")
        .eq("attempt_id", attempt_id)
        .execute(),
        op="mock_engine.stimulus_media.read_snapshots",
        log=logger,
        allow_empty=True,
    )
    if rows is None:
        raise stimulus_media.MediaReadError("attempt snapshots read failed")
    stimulus = stimulus_media.find_frozen(
        (r.get("question_snapshot") for r in rows if isinstance(r, dict)), stimulus_ref
    )
    if stimulus is None:
        raise LookupError("media not found")
    return stimulus_media.signed_media(supabase, stimulus, ttl_seconds=ttl_seconds)


# ── IPL-2: practice check ─────────────────────────────────────────────────────

# Presentation modes in which a learner may check one answer before submit
# (IPL-a). Never ``timed``; never a non-interactive attempt or a mock.
_CHECKABLE_PRESENTATION_MODES = frozenset({"learn", "practise"})
_INTERACTIVE_PRACTICE_RUNTIME = "interactive_practice"
# The check reads every column of its one row: IPL-5's ``text_answer`` is
# graded here, and naming it would fail the read on a database where
# migration 346 has not yet been applied.
_CHECK_ROW_COLUMNS = "*"


def _response_checked_at(supabase: Any, attempt_id: str, question_id: str) -> str | None:
    """``checked_at`` of one response row (None when unset or unreadable)."""
    res = _safe(
        lambda: supabase.table("mock_attempt_responses")
        .select("checked_at")
        .eq("attempt_id", attempt_id)
        .eq("question_id", question_id)
        .limit(1)
        .execute(),
        default=None,
    )
    rows = getattr(res, "data", None) or []
    return rows[0].get("checked_at") if rows else None


def _read_check_row(supabase: Any, attempt_id: str, question_id: str) -> dict | None:
    """The single response row ``(attempt_id, question_id)``. Never reads any
    other question's row."""
    try:
        res = (
            supabase.table("mock_attempt_responses")
            .select(_CHECK_ROW_COLUMNS)
            .eq("attempt_id", attempt_id)
            .eq("question_id", question_id)
            .limit(1)
            .execute()
        )
    except Exception as exc:  # noqa: BLE001 — a read failure is not "no row"
        raise RuntimeError(f"mock_engine.check_answer.read_row failed: {exc}") from exc
    rows = getattr(res, "data", None) or []
    return rows[0] if rows else None


def _has_answer(row: dict) -> bool:
    return (
        row.get("selected_option_id") is not None
        or row.get("numeric_answer") is not None
        or bool(row.get("text_answer"))
        # EWP-SW-2-FIX2: an authored arrangement is an answer before it resolves.
        or _authored_arrangement(row.get("question_snapshot") or {}, row) is not None
    )


def _authored_arrangement(snap: dict, row: dict) -> list[str] | None:
    """The learner's saved arrangement for an AUTHORED sequence item, or None
    (PYQ sequences, plain questions, rows without one)."""
    seq = snap.get("sequence") if isinstance(snap, dict) else None
    if not isinstance(seq, dict) or seq.get("kind") != "authored":
        return None
    meta = (row.get("autosave_snapshot") or {}).get("response_meta") or {}
    saved = meta.get("arrangement")
    return list(saved) if isinstance(saved, list) else None


def _resolve_authored_arrangement(supabase: Any, row: dict) -> None:
    """EWP-SW-2-FIX2 (SW2F2-c): resolve a locked authored arrangement.

    Called at every lock/grade point (IPL-2 Check after ``checked_at`` is set;
    ``_finalize_submission`` for submit, sweeper auto-submit and timed-block
    expiry) before grading. Maps the stored arrangement with
    :func:`sequence_order.resolve_arrangement` — the option naming it, the key
    for an accepted alternative, or None (graded wrong by
    :func:`_grade_response`) — and persists it as ``selected_option_id`` so
    every later reader sees an option-shaped response. Idempotent: a row that
    already holds an option, or holds no authored arrangement, is left as is;
    the write is conditional on ``selected_option_id IS NULL``. Updates
    ``row`` in place."""
    if row.get("selected_option_id") is not None:
        return
    snap = row.get("question_snapshot") or {}
    arrangement = _authored_arrangement(snap, row)
    if arrangement is None:
        return
    option_id = resolve_arrangement(snap.get("sequence"), arrangement)
    if option_id is None:
        return
    try:
        (
            supabase.table("mock_attempt_responses")
            .update({"selected_option_id": option_id})
            .eq("id", row["id"])
            .is_("selected_option_id", None)
            .execute()
        )
    except Exception as exc:
        raise AnswerPersistenceError(
            f"arrangement resolution not recorded: response={row.get('id')}: {exc}"
        ) from exc
    row["selected_option_id"] = option_id


def _record_trap_drill_check(
    supabase: Any, user_id: str, attempt_id: str, template: dict, row: dict, snap: dict, is_correct: bool | None
) -> None:
    """TRAP-1: a checked trap-drill question writes its drill-attempt row with
    the server's verdict. Best-effort — the verdict is returned even if the
    write fails; a later check of the same question retries it (idempotent)."""
    from app.exam_intelligence.trap_drill import record_checked_answer

    try:
        record_checked_answer(
            supabase, user_id=user_id, attempt_id=attempt_id, template=template,
            row=row, snap=snap, is_correct=is_correct,
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("trap_drill check record failed attempt=%s: %s", attempt_id, exc)


def check_answer(supabase: Any, user_id: str, attempt_id: str, question_id: str) -> dict:
    """Check one answer of an interactive practice attempt (IPL-b).

    Locks the answer (``checked_at``, conditional on it being unset) and
    returns this question's verdict and review fields only. Writes no score:
    submit re-grades every row from the frozen snapshot. A repeat check
    returns the same payload and leaves ``checked_at`` unchanged.

    Raises ``LookupError`` (404) for a missing/foreign attempt or a question
    not in it; ``CheckNotAllowedError`` for every other refusal.
    """
    attempt = _fetch_attempt(supabase, user_id, attempt_id)
    if attempt.get("status") != "in_progress" or _time_remaining_sec(attempt) <= 0:
        raise CheckNotAllowedError("not_in_progress", 409)
    snapshot = attempt.get("template_snapshot") or {}
    if (
        snapshot.get("runtime_mode") != _INTERACTIVE_PRACTICE_RUNTIME
        or snapshot.get("presentation_mode") not in _CHECKABLE_PRESENTATION_MODES
    ):
        raise CheckNotAllowedError("check_not_available", 403)

    row = _read_check_row(supabase, attempt_id, question_id)
    if row is None:
        raise LookupError("question not found in attempt")
    if not _has_answer(row):
        # A check must never reveal the key for free.
        raise CheckNotAllowedError("no_answer", 422)

    if not row.get("checked_at"):
        try:
            res = (
                supabase.table("mock_attempt_responses")
                .update({"checked_at": _now_iso()})
                .eq("attempt_id", attempt_id)
                .eq("question_id", question_id)
                .is_("checked_at", None)
                .execute()
            )
        except Exception as exc:
            raise AnswerPersistenceError(
                f"check lock rejected for attempt={attempt_id} question={question_id}: {exc}"
            ) from exc
        # Grade what is now locked: a save landing between the read above and
        # this update changed the answer, so re-read the row whichever way the
        # conditional update went (a concurrent check may have won it).
        row = _read_check_row(supabase, attempt_id, question_id) or row
        if not row.get("checked_at"):
            raise AnswerPersistenceError(
                f"check lock not recorded: attempt={attempt_id} question={question_id} "
                f"(updated={len(getattr(res, 'data', None) or [])})"
            )

    # EWP-SW-2-FIX2 (SW2F2-c): the answer is locked now; resolve an authored
    # arrangement before it is graded or revealed.
    _resolve_authored_arrangement(supabase, row)
    snap = row.get("question_snapshot") or {}
    _bucket, is_correct = _grade_response(snap, row)
    block = _review_question_block(
        row, snap,
        error_type=None,
        solution_strategies=strategies_for_questions(supabase, [question_id]).get(question_id, []),
        pyq_explanation=_review_explanation_lookup(supabase, {question_id: snap})(question_id),
    )
    # Not classified until submit; the verdict comes from the frozen snapshot.
    block.pop("error_type")
    block["is_correct"] = is_correct
    if snapshot.get("trap_drill") is True:
        _record_trap_drill_check(supabase, user_id, attempt_id, snapshot, row, snap, is_correct)

    # Set-aware strategies for this question's OWN stimuli only, scoped to its
    # own topic — never another question's.
    stimulus_ids = [
        s["pyq_stimulus_id"]
        for s in (snap.get("stimuli") or [])
        if isinstance(s, dict) and s.get("pyq_stimulus_id")
    ]
    scope = {"topic_id": snap.get("topic_id"), "microtopic_id": snap.get("microtopic_id")}
    by_stimulus = (
        strategies_for_stimuli(supabase, {sid: [scope] for sid in dict.fromkeys(stimulus_ids)})
        if stimulus_ids else {}
    )
    _gate_set_board_reveal(supabase, attempt_id, snap, block)
    sequence = snap.get("sequence") if isinstance(snap.get("sequence"), dict) else None
    return {
        "attempt_id": attempt_id,
        "question_id": question_id,
        "checked": True,
        "checked_at": row.get("checked_at"),
        "correct_option_id": snap.get("correct_option_id"),
        "numeric_answer_spec": snap.get("numeric_answer"),
        "correct_order": sequence.get("correct_order") if sequence else None,
        # EWP-SW-2-FIX1: after the lock, every order that grades correct.
        # Authored blocks only, so a PYQ check reads exactly as before.
        **({"accepted_orders": sequence["accepted_orders"]}
           if sequence and isinstance(sequence.get("accepted_orders"), list) else {}),
        **block,
        "stimulus_solution_strategies": [
            {"pyq_stimulus_id": sid, "strategies": by_stimulus.get(sid, [])}
            for sid in dict.fromkeys(stimulus_ids)
            if by_stimulus.get(sid)
        ],
    }


def _set_member_rows(supabase: Any, attempt_id: str, set_key: str, columns: str) -> list[dict]:
    """``columns`` of the response rows in one set of an attempt, by the frozen
    ``stimulus_set_key``. Never the snapshot: no other question's record is
    read (raises on failure)."""
    res = (
        supabase.table("mock_attempt_responses")
        .select(columns)
        .eq("attempt_id", attempt_id)
        .eq("question_snapshot->>stimulus_set_key", set_key)
        .execute()
    )
    return getattr(res, "data", None) or []


def _gate_set_board_reveal(supabase: Any, attempt_id: str, snap: dict, block: dict) -> None:
    """IPL-8: a set's board solution answers every question in the set, so a
    check reveals it only once every question of the set is checked. Until
    then ``interaction_reveal`` is withheld (review always shows it). Fails
    closed: an unreadable set withholds it."""
    revealed = block.get("interaction_reveal")
    if not isinstance(revealed, dict) or revealed.get("kind") not in interaction_meta.SET_LEVEL_KINDS:
        return
    key = snap.get("stimulus_set_key")
    if not key:
        return
    rows = _safe(lambda: _set_member_rows(supabase, attempt_id, key, "question_id,checked_at"), default=None)
    if not rows or any(not r.get("checked_at") for r in rows):
        block.pop("interaction_reveal", None)


# ── IPL-8: "Check my board" ───────────────────────────────────────────────────


class BoardCheckNotAllowedError(Exception):
    """IPL-8: a refused board check. ``code`` and ``status`` map 1:1 to the
    route's HTTP response."""

    def __init__(self, code: str, status: int):
        super().__init__(code)
        self.code = code
        self.status = status


def board_check(supabase: Any, user_id: str, attempt_id: str, question_id: str, board: Any) -> dict:
    """Compare the learner's board with the frozen solution (IPL-8).

    Answers only ``{"complete_and_correct": bool}``: never which cell is
    wrong, never a count. Reads only this question's own snapshot.

    A board is a pre-check aid (IPL-f/g): before the question is checked,
    ``assisted`` is set through :func:`mark_assisted_before_check`. A set's
    board serves every question of the set, so each unchecked question of the
    set is marked; checked ones are left as they are (the helper is
    conditional on ``checked_at IS NULL``).

    Refusals: ``LookupError`` (404) missing / foreign attempt or question;
    ``BoardCheckNotAllowedError`` 409 ``not_in_progress``, 403
    ``board_check_not_available`` (timed, mocks, non-interactive), 404
    ``no_board``, 422 ``invalid_board`` (malformed; no flag is written).
    """
    attempt = _fetch_attempt(supabase, user_id, attempt_id)
    if attempt.get("status") != "in_progress" or _time_remaining_sec(attempt) <= 0:
        raise BoardCheckNotAllowedError("not_in_progress", 409)
    if not _hints_enabled(attempt.get("template_snapshot") or {}):
        raise BoardCheckNotAllowedError("board_check_not_available", 403)
    row = _read_check_row(supabase, attempt_id, question_id)
    if row is None:
        raise LookupError("question not found in attempt")
    snap = row.get("question_snapshot") or {}
    frozen = snap.get("interaction")
    if not isinstance(frozen, dict) or frozen.get("kind") not in interaction_meta.BOARD_CHECK_KINDS:
        raise BoardCheckNotAllowedError("no_board", 404)
    result = interaction_meta.board_check(frozen, board)
    if result is None:
        raise BoardCheckNotAllowedError("invalid_board", 422)

    targets = [question_id]
    key = snap.get("stimulus_set_key")
    if key:
        try:
            members = _set_member_rows(supabase, attempt_id, key, "question_id")
        except Exception as exc:
            raise AnswerPersistenceError(f"board check set read failed: attempt={attempt_id}: {exc}") from exc
        targets += [m["question_id"] for m in members if m.get("question_id") and m["question_id"] != question_id]
    for qid in targets:
        mark_assisted_before_check(supabase, attempt_id, qid)
    return {"complete_and_correct": bool(result)}


# ── IPL-6: hint ladder ────────────────────────────────────────────────────────


class HintNotAllowedError(Exception):
    """IPL-6: a refused hint request. ``code`` and ``status`` map 1:1 to the
    route's HTTP response."""

    def __init__(self, code: str, status: int):
        super().__init__(code)
        self.code = code
        self.status = status


def _hints_enabled(snapshot: dict) -> bool:
    """Hints exist only where Check does: an interactive practice attempt in
    learn or practise (IPL-f: timed offers none; mocks never)."""
    return (
        snapshot.get("runtime_mode") == _INTERACTIVE_PRACTICE_RUNTIME
        and snapshot.get("presentation_mode") in _CHECKABLE_PRESENTATION_MODES
    )


def _hint_shown_counts(rows: list[dict]) -> dict[str, int]:
    """``{question_id: highest index shown}`` from ``hint_shown`` event rows.
    The highest index, not the row count, so a duplicate row from two
    concurrent requests never skips a hint."""
    out: dict[str, int] = {}
    for r in rows:
        p = r.get("payload") if isinstance(r, dict) else None
        if not isinstance(p, dict):
            continue
        qid, idx = p.get("question_id"), p.get("index")
        if isinstance(qid, str) and isinstance(idx, int) and not isinstance(idx, bool) and idx > 0:
            out[qid] = max(out.get(qid, 0), idx)
    return out


def _hint_event_rows(supabase: Any, attempt_id: str) -> list[dict]:
    """Server-written ``hint_shown`` rows of one attempt (raises on failure)."""
    res = (
        supabase.table("mock_attempt_events")
        .select("payload")
        .eq("attempt_id", attempt_id)
        .eq("event_type", HINT_SHOWN)
        .eq("source", "server")
        .execute()
    )
    return getattr(res, "data", None) or []


def _add_hint_state(supabase: Any, attempt_id: str, snapshot: dict, questions_out: list[dict]) -> None:
    """IPL-6 learner fields on ``get_attempt``, interactive practice only.

    ``hints_available`` (a bool, never a count) and ``hints_shown``. The ladder
    text is never sent before it is requested: only hints already revealed
    come back (``hints``, with ``hints_remaining``) so a reload resumes.
    Every other attempt is left exactly as before. Fail-soft: a read failure
    shows no hints rather than breaking the attempt.
    """
    if snapshot.get("runtime_mode") != _INTERACTIVE_PRACTICE_RUNTIME:
        return
    ladders: dict[str, list[dict]] = {}
    shown: dict[str, int] = {}
    if _hints_enabled(snapshot):
        qids = [q["question_id"] for q in questions_out]
        ladders = _safe(lambda: ladders_for_questions(supabase, qids), default={}) or {}
        if ladders:
            shown = _hint_shown_counts(_safe(lambda: _hint_event_rows(supabase, attempt_id), default=[]) or [])
    for q in questions_out:
        ladder = ladders.get(q["question_id"])
        n = min(shown.get(q["question_id"], 0), len(ladder)) if ladder else 0
        q["hints_available"] = bool(ladder)
        q["hints_shown"] = n
        if n:
            q["hints"] = ladder[:n]
            q["hints_remaining"] = len(ladder) - n


def mark_assisted_before_check(supabase: Any, attempt_id: str, question_id: str) -> None:
    """Set ``mock_attempt_responses.assisted`` for one question (IPL-f/g).

    The single writer of the flag mastery reads. Conditional on
    ``checked_at IS NULL``: idempotent, and a no-op once the answer is checked,
    so an aid used after a check never marks the item. Shared by every
    pre-check aid (IPL-6 hints, IPL-8 board check). A write failure raises
    ``AnswerPersistenceError`` (the routes answer 503) rather than serving the
    aid unrecorded.
    """
    try:
        (
            supabase.table("mock_attempt_responses")
            .update({"assisted": True})
            .eq("attempt_id", attempt_id)
            .eq("question_id", question_id)
            .is_("checked_at", None)
            .execute()
        )
    except Exception as exc:
        raise AnswerPersistenceError(
            f"assisted flag not recorded: attempt={attempt_id} question={question_id}: {exc}"
        ) from exc


def reveal_hint(supabase: Any, user_id: str, attempt_id: str, question_id: str) -> dict:
    """Reveal the next hint of one question's reviewed ladder (IPL-6, IPL-f/g).

    Refusals mirror the check route: ``LookupError`` (404) for a missing or
    foreign attempt or a question not in it; ``HintNotAllowedError`` 409
    ``not_in_progress``, 403 ``hints_not_available`` (timed, or not an
    interactive practice attempt), 404 ``no_hints`` (no verified ladder),
    409 ``hints_exhausted``.

    Before the question is checked, ``assisted`` is set on its response row
    (conditional on ``checked_at IS NULL``, so idempotent and never after a
    check) — that is the flag mastery reads (IPL-f). A hint after a check is
    allowed and leaves ``assisted`` as it was. The next index is derived from
    the server's ``hint_shown`` events, so a reload resumes; the event is
    written before the hint is returned.
    """
    attempt = _fetch_attempt(supabase, user_id, attempt_id)
    if attempt.get("status") != "in_progress" or _time_remaining_sec(attempt) <= 0:
        raise HintNotAllowedError("not_in_progress", 409)
    snapshot = attempt.get("template_snapshot") or {}
    if not _hints_enabled(snapshot):
        raise HintNotAllowedError("hints_not_available", 403)
    row = _read_check_row(supabase, attempt_id, question_id)
    if row is None:
        raise LookupError("question not found in attempt")

    ladder = ladders_for_questions(supabase, [question_id]).get(question_id)
    if not ladder:
        raise HintNotAllowedError("no_hints", 404)
    shown = min(_hint_shown_counts(_hint_event_rows(supabase, attempt_id)).get(question_id, 0), len(ladder))
    if shown >= len(ladder):
        raise HintNotAllowedError("hints_exhausted", 409)
    index = shown + 1

    if not row.get("checked_at"):
        mark_assisted_before_check(supabase, attempt_id, question_id)
    try:
        supabase.table("mock_attempt_events").insert({
            "attempt_id": attempt_id,
            "user_id": user_id,
            "event_type": HINT_SHOWN,
            "payload": {"question_id": question_id, "index": index},
            "source": "server",
            "occurred_at": _now_iso(),
        }).execute()
    except Exception as exc:
        raise AnswerPersistenceError(
            f"hint_shown not recorded: attempt={attempt_id} question={question_id}: {exc}"
        ) from exc

    return {
        "attempt_id": attempt_id,
        "question_id": question_id,
        "index": index,
        "hint": ladder[index - 1],
        "hints": ladder[:index],
        "remaining": len(ladder) - index,
    }


def _emit_mock_tests_row(
    supabase: Any,
    user_id: str,
    attempt: dict,
    score_raw: float,
    max_score: float,
    total_correct: int,
    total_wrong: int,
    total_q: int,
    submitted_at: str,
) -> None:
    """Write a mock_tests row compatible with the existing Mocks.jsx schema."""
    snap = attempt.get("template_snapshot") or {}
    duration_sec = int(snap.get("duration_sec") or 0)
    duration_mins = round(duration_sec / 60) if duration_sec else None

    try:
        total_marks = _to_integral_marks(max_score)
        supabase.table("mock_tests").insert({
            "user_id": user_id,
            "test_name": snap.get("name") or "Mock",
            "title": snap.get("name") or "Mock",
            "exam_name": snap.get("exam_family") or snap.get("slug") or "",
            "scored_marks": round(score_raw, 2),
            "total_marks": total_marks,
            "duration_mins": duration_mins,
            "correct_answers": total_correct,
            "wrong_answers": total_wrong,
            "questions_attempted": total_correct + total_wrong,
            "review_state": "unreviewed",
            "attempted_at": submitted_at,
            "source_type": "platform_attempt",
            "trust_level": "platform_verified",
            "mock_attempt_id": attempt["id"],
            "analysis_payload": {"mock_attempt_id": attempt["id"]},
            "mode": attempt_mode(snap),
        }).execute()
    except Exception as exc:  # noqa: BLE001
        logger.error(
            "mock_tests insert failed attempt=%s, scheduling retry: %s",
            attempt.get("id"), exc,
        )
        schedule_job(supabase, JOB_MOCK_TESTS_RETRY, attempt["id"], last_error=str(exc))


def _retry_emit_mock_tests_row(supabase: Any, attempt_id: str) -> None:
    """Idempotent re-emit of a mock_tests compat row. Called by the sweeper."""
    existing = _safe(
        lambda: supabase.table("mock_tests")
        .select("id")
        .eq("mock_attempt_id", attempt_id)
        .limit(1)
        .execute(),
        default=None,
    )
    if getattr(existing, "data", None):
        return  # already present — idempotent no-op

    attempt = _fetch_attempt_by_id(supabase, attempt_id)
    if attempt is None:
        raise RuntimeError(f"attempt {attempt_id} not found for mock_tests_retry")

    resp_rows = _safe(
        lambda: supabase.table("mock_attempt_responses")
        .select("question_snapshot")
        .eq("attempt_id", attempt_id)
        .execute(),
        default=None,
    )
    responses = getattr(resp_rows, "data", None) or []
    max_score = sum(
        (_to_decimal_marks((r.get("question_snapshot") or {}).get("marks") or 1)
         for r in responses if not _is_qualifying(r)),
        Decimal("0"),
    )

    snap = attempt.get("template_snapshot") or {}
    duration_sec = int(snap.get("duration_sec") or 0)
    duration_mins = round(duration_sec / 60) if duration_sec else None
    score_raw = float(attempt.get("score_raw") or 0)
    total_correct = int(attempt.get("total_correct") or 0)
    total_wrong = int(attempt.get("total_wrong") or 0)
    submitted_at = attempt.get("submitted_at") or _now_iso()

    total_marks = _to_integral_marks(max_score)

    # Propagate exceptions so the sweeper's retry/backoff loop handles them.
    supabase.table("mock_tests").insert({
        "user_id": attempt["user_id"],
        "test_name": snap.get("name") or "Mock",
        "title": snap.get("name") or "Mock",
        "exam_name": snap.get("exam_family") or snap.get("slug") or "",
        "scored_marks": round(score_raw, 2),
        "total_marks": total_marks,
        "duration_mins": duration_mins,
        "correct_answers": total_correct,
        "wrong_answers": total_wrong,
        "questions_attempted": total_correct + total_wrong,
        "review_state": "unreviewed",
        "attempted_at": submitted_at,
        "source_type": "platform_attempt",
        "trust_level": "platform_verified",
        "mock_attempt_id": attempt_id,
        "analysis_payload": {"mock_attempt_id": attempt_id},
        "mode": attempt_mode(snap),
    }).execute()


class ConflictError(Exception):
    pass


class CheckNotAllowedError(Exception):
    """IPL-2: a refused practice check. ``code`` and ``status`` map 1:1 to the
    route's HTTP response."""

    def __init__(self, code: str, status: int):
        super().__init__(code)
        self.code = code
        self.status = status


class InvalidArrangementError(ValueError):
    """EWP-SW-2-FIX2 (SW2F2-b): an authored arrangement that is not a
    permutation of the frozen segment labels (wrong labels, duplicates or
    length). Mapped to 422 ``{"code": "invalid_arrangement"}``; nothing is
    written."""

    def __init__(self, question_id: str):
        super().__init__(f"arrangement is malformed: question={question_id}")
        self.question_id = question_id


class OrderNotInChoicesError(ValueError):
    """EWP-SW-2-FIX1 (SW2F-b): a submitted arrangement matches no option's
    order and no accepted order. Mapped to 422 ``{"code":
    "order_not_in_choices"}`` by the answer route; nothing is written."""

    def __init__(self, question_id: str):
        super().__init__(f"arrangement is not one of the choices: question={question_id}")
        self.question_id = question_id


class AnswerLockedError(Exception):
    """IPL-b: the answer was checked in interactive practice and is final.

    Mapped to 409 ``{"code": "answer_locked"}`` by the answer route. Not a
    ``ValueError``, so it can never fall into the route's 422 branch."""

    def __init__(self, question_id: str):
        super().__init__(f"answer is locked after check: question={question_id}")
        self.question_id = question_id


class AnswerPersistenceError(RuntimeError):
    pass


class SubmissionPersistenceError(RuntimeError):
    """A per-response score write failed during finalization.

    Raised before the attempt is flipped to ``submitted``, so the attempt is
    left ``in_progress`` and the submission is safely re-runnable.
    """


class AttemptFinalizationError(RuntimeError):
    """The attempt status/score finalization write failed.

    Raised before the submitted event and mock_tests compat row are emitted, so
    the attempt is left ``in_progress`` and the submission is safely re-runnable.
    """


class SubmitConsistencyError(RuntimeError):
    pass


# ── consolidated background jobs (PR-fix-3) ─────────────────────────────────────
#
# A single sweeper drains ``mock_attempt_jobs`` and dispatches by ``job_kind``.
# Running two cron loops over the same DB would compete on locks and split
# observability, so auto-submit and derivation retry share one loop. A new job
# kind (e.g. ``mastery_retry``) only needs a branch in ``_run_job``.

JOB_AUTO_SUBMIT = "auto_submit"
JOB_ANALYTICS_RETRY = "analytics_retry"
JOB_MASTERY_RETRY = "mastery_retry"
JOB_MOCK_TESTS_RETRY = "mock_tests_retry"
_JOB_LEASE_SECONDS = 60

_ACTIVE_JOB_STATUSES = ["pending", "running"]


def get_or_resolve_pinned_mastery_flag(sb: Any, attempt_id: str, user_id: str) -> str:
    """Return the single pinned mastery mode for this attempt.

    - If one mastery_retry job exists (non-cancelled/non-permanently-failed) → return its mode
    - If both 'live' and 'shadow' jobs exist → log loudly, return 'shadow' (fail closed)
    - If no mastery job exists → resolve from env + allowlist

    This prevents the race where the global FF or allowlist changes between the
    synchronous submit and a later analytics_retry / correction-recovery run,
    causing the same attempt to accumulate BOTH a live and a shadow mastery job.
    """
    rows = (
        sb.table("mock_attempt_jobs")
        .select("mastery_flag_state")
        .eq("attempt_id", attempt_id)
        .eq("job_kind", JOB_MASTERY_RETRY)
        .not_.in_("status", ["cancelled", "failed_permanent"])
        .execute()
        .data
        or []
    )
    modes = {r["mastery_flag_state"] for r in rows if r.get("mastery_flag_state")}
    if len(modes) == 1:
        return modes.pop()
    if len(modes) > 1:
        logger.error(
            "MASTERY_MODE_CONFLICT: attempt %s has both %s mastery jobs — failing closed to shadow",
            attempt_id,
            modes,
        )
        return "shadow"
    # No existing job — resolve from environment
    from app.study_os.mastery_writer import get_mastery_write_flag, resolve_effective_mastery_flag  # noqa: PLC0415
    return resolve_effective_mastery_flag(get_mastery_write_flag(), user_id)


def _backoff_seconds(attempts: int) -> int:
    return min(2 ** max(attempts, 1), 300)


def schedule_job(
    supabase: Any,
    job_kind: str,
    attempt_id: str,
    *,
    scheduled_for: str | None = None,
    last_error: str | None = None,
) -> None:
    """Enqueue (or reschedule) an active job for an attempt.

    Idempotent against the partial unique index on (job_kind, attempt_id) for
    pending/running rows: if an active job already exists it is reset to pending
    with a fresh schedule rather than duplicated.
    """
    existing = _safe(
        lambda: supabase.table("mock_attempt_jobs")
        .select("id,attempts")
        .eq("job_kind", job_kind)
        .eq("attempt_id", attempt_id)
        .in_("status", _ACTIVE_JOB_STATUSES)
        .limit(1)
        .execute(),
        default=None,
    )
    item = (getattr(existing, "data", None) or [None])[0]
    now_iso = scheduled_for or _now_iso()
    if item:
        patch = {"status": "pending", "scheduled_for": now_iso, "updated_at": _now_iso()}
        if last_error is not None:
            patch["last_error"] = last_error[:500]
        _safe(lambda: supabase.table("mock_attempt_jobs").update(patch).eq("id", item["id"]).execute(), default=None)
    else:
        payload = {
            "job_kind": job_kind,
            "attempt_id": attempt_id,
            "scheduled_for": now_iso,
            "attempts": 0,
            "status": "pending",
            "last_error": last_error[:500] if last_error else None,
        }
        _safe(lambda: supabase.table("mock_attempt_jobs").insert(payload).execute(), default=None)  # safe-write-ok: fire-and-forget job scheduling; sweeper re-enqueues missed auto-submit jobs




def _validate_mastery_retry_flag(flag_state: str | None) -> None:
    if flag_state not in {"shadow", "live"}:
        raise ValueError("mastery retry flag_state must be shadow or live")


def _mastery_lease_until() -> str:
    return (_now() + timedelta(seconds=_JOB_LEASE_SECONDS)).isoformat()


def _mastery_retry_done(supabase: Any, attempt_id: str, flag_state: str) -> bool:
    _validate_mastery_retry_flag(flag_state)
    rows = (
        supabase.table("mock_attempt_jobs")
        .select("id")
        .eq("job_kind", JOB_MASTERY_RETRY)
        .eq("attempt_id", attempt_id)
        .eq("mastery_flag_state", flag_state)
        .eq("status", "done")
        .limit(1)
        .execute()
        .data
        or []
    )
    return bool(rows)


def mastery_retry_done(supabase: Any, attempt_id: str, flag_state: str) -> bool:
    return _mastery_retry_done(supabase, attempt_id, flag_state)


def claim_mastery_retry_required(supabase: Any, attempt_id: str, flag_state: str) -> str | None:
    _validate_mastery_retry_flag(flag_state)
    rows = (
        supabase.rpc(
            "claim_mock_mastery_retry",
            {
                "p_attempt_id": attempt_id,
                "p_flag_state": flag_state,
                "p_lease_until": _mastery_lease_until(),
            },
        )
        .execute()
        .data
        or []
    )
    if not rows:
        return None
    row = rows[0]
    return row.get("id") if row.get("claimed") else None


def enqueue_mastery_retry_required(
    supabase: Any,
    attempt_id: str,
    flag_state: str,
    *,
    last_error: str | None = None,
    scheduled_for: str | None = None,
) -> None:
    _validate_mastery_retry_flag(flag_state)
    rows = (
        supabase.table("mock_attempt_jobs")
        .select("id,attempts,mastery_flag_state")
        .eq("job_kind", JOB_MASTERY_RETRY)
        .eq("attempt_id", attempt_id)
        .eq("mastery_flag_state", flag_state)
        .in_("status", _ACTIVE_JOB_STATUSES)
        .limit(1)
        .execute()
        .data
        or []
    )
    now_iso = scheduled_for or _now_iso()
    if rows:
        patch = {"status": "pending", "scheduled_for": now_iso, "updated_at": _now_iso()}
        if last_error is not None:
            patch["last_error"] = last_error[:500]
        supabase.table("mock_attempt_jobs").update(patch).eq("id", rows[0]["id"]).execute()
        return
    payload = {
        "job_kind": JOB_MASTERY_RETRY,
        "attempt_id": attempt_id,
        "mastery_flag_state": flag_state,
        "scheduled_for": now_iso,
        "attempts": 0,
        "status": "pending",
        "last_error": last_error[:500] if last_error else None,
    }
    supabase.table("mock_attempt_jobs").insert(payload).execute()


def mark_mastery_retry_pending_required(supabase: Any, job_id: str, last_error: str) -> None:
    supabase.table("mock_attempt_jobs").update({
        "status": "pending",
        "scheduled_for": _now_iso(),
        "last_error": last_error[:500],
        "updated_at": _now_iso(),
    }).eq("id", job_id).execute()


def complete_mastery_retry_required(supabase: Any, job_id: str) -> None:
    supabase.rpc("complete_mock_mastery_retry", {"p_job_id": job_id}).execute()


def _complete_job(supabase: Any, job_kind: str, attempt_id: str) -> None:
    """Mark any active job for (job_kind, attempt) done — keeps the row for audit."""
    _safe(
        lambda: supabase.table("mock_attempt_jobs")
        .update({"status": "done", "last_error": None, "updated_at": _now_iso()})
        .eq("job_kind", job_kind)
        .eq("attempt_id", attempt_id)
        .in_("status", _ACTIVE_JOB_STATUSES)
        .execute(),
        default=None,
    )


def _mark_running(supabase: Any, job: dict, now: datetime) -> int:
    """Claim a job: bump attempts (bounds crash loops) and flag it running."""
    attempts = int(job.get("attempts") or 0) + 1
    _safe(
        lambda: supabase.table("mock_attempt_jobs")
        .update({"status": "running", "attempts": attempts, "scheduled_for": (now + timedelta(seconds=_JOB_LEASE_SECONDS)).isoformat(), "updated_at": now.isoformat()})
        .eq("id", job["id"])
        .execute(),
        default=None,
    )
    return attempts


def _reschedule_job(supabase: Any, job: dict, attempts: int, last_error: str, now: datetime) -> None:
    next_at = (now + timedelta(seconds=_backoff_seconds(attempts))).isoformat()
    _safe(
        lambda: supabase.table("mock_attempt_jobs")
        .update({"status": "pending", "scheduled_for": next_at, "last_error": last_error[:500], "updated_at": now.isoformat()})
        .eq("id", job["id"])
        .execute(),
        default=None,
    )


def _fail_job(supabase: Any, job: dict, last_error: str, now: datetime) -> None:
    _safe(
        lambda: supabase.table("mock_attempt_jobs")
        .update({"status": "failed", "last_error": last_error[:500], "updated_at": now.isoformat()})
        .eq("id", job["id"])
        .execute(),
        default=None,
    )


def _run_job(supabase: Any, job: dict) -> None:
    """Dispatch a single job by kind. Raises on failure so the sweeper retries."""
    kind = job.get("job_kind")
    attempt_id = job.get("attempt_id")
    if kind == JOB_AUTO_SUBMIT:
        auto_submit_attempt(supabase, attempt_id)
    elif kind == JOB_ANALYTICS_RETRY:
        attempt_analytics.compute_and_persist(supabase, attempt_id)
        # D4: after analytics succeeds, hand off to mastery if FF is not off.
        # Use get_or_resolve_pinned_mastery_flag so the mode is pinned to any
        # existing mastery_retry job rather than re-resolved from the current env.
        # This prevents a FF or allowlist change between submit and analytics_retry
        # from producing conflicting live+shadow jobs for the same attempt.
        _attempt = _fetch_attempt_by_id(supabase, attempt_id)
        _attempt_user_id = (_attempt or {}).get("user_id", "")
        _analytics_retry_flag = get_or_resolve_pinned_mastery_flag(supabase, attempt_id, _attempt_user_id)
        if _analytics_retry_flag != "off":
            enqueue_mastery_retry_required(supabase, attempt_id, _analytics_retry_flag)
    elif kind == JOB_MOCK_TESTS_RETRY:
        _retry_emit_mock_tests_row(supabase, attempt_id)
        _recover_corrections_after_mock_tests(supabase, attempt_id)
    elif kind == JOB_MASTERY_RETRY:
        from app.study_os.mastery_writer import MasteryWriter

        flag_state = job.get("mastery_flag_state")
        _validate_mastery_retry_flag(flag_state)
        MasteryWriter(supabase, flag_state).process_attempt_sync(attempt_id)
    else:
        raise RuntimeError(f"unknown job_kind {kind!r}")


def _recover_corrections_after_mock_tests(supabase: Any, attempt_id: str) -> None:
    """Recovery hook (decision doc §4b): once the mock_tests compat row is
    (re-)emitted, re-run correction drafting so a transient missing-row miss in
    MasteryWriter is recovered rather than silently lost.

    Failures INTENTIONALLY propagate: this runs inside ``_run_job`` (after
    ``_retry_emit_mock_tests_row``), so an exception here flows up to
    ``run_sweeper``, which reschedules the JOB_MOCK_TESTS_RETRY job with backoff
    and preserves ``last_error``. The job is therefore marked done only after
    BOTH the compat-row recovery AND the correction recovery succeed — a failed
    correction can no longer be swallowed and mismarked as success.

    Serial-retry safe: ``_retry_emit_mock_tests_row`` is idempotent (reuses the
    existing compat row, never recreates it) and ``redraft_corrections`` is
    serial-retry idempotent (best-effort read-before-insert dedup), so retrying
    the whole job inserts the correction exactly once across serial retries. It
    only drafts at FF=live and adds NO new mock_tests creation path.

    Pinned-mode: we call ``get_or_resolve_pinned_mastery_flag`` instead of
    ``get_mastery_write_flag()`` directly.  That function returns the mode from
    any existing non-cancelled mastery_retry job for this attempt; if the
    operator changes the global FF between submission and this recovery path, the
    original per-attempt pinned flag is honoured.  If conflicting modes are
    detected (MASTERY_MODE_CONFLICT), it returns "shadow" (fail closed), so
    no live correction drafts are written.
    """
    from app.study_os.mastery_writer import MasteryWriter  # noqa: PLC0415

    # Use get_or_resolve_pinned_mastery_flag to pin the mode to any existing
    # mastery_retry job rather than re-resolving from the current env. This
    # prevents corrections being silently skipped when the operator flips the
    # global FF back to shadow after a live run. If conflicting modes are
    # detected (MASTERY_MODE_CONFLICT), the function returns "shadow" (fail
    # closed), so we skip live correction drafts rather than risk a double-write.
    _attempt = _fetch_attempt_by_id(supabase, attempt_id)
    _attempt_user_id = (_attempt or {}).get("user_id", "")
    _effective_flag = get_or_resolve_pinned_mastery_flag(supabase, attempt_id, _attempt_user_id)
    MasteryWriter(supabase, _effective_flag).redraft_corrections(attempt_id)


def run_sweeper(
    supabase: Any,
    *,
    now: datetime | None = None,
    batch: int = 50,
    max_attempts: int = 5,
) -> dict:
    """Single background loop for the mock engine.

    Phase A enqueues auto-submit jobs for attempts whose window closed more than
    60s ago. Phase B claims due jobs and dispatches them by kind. A crash between
    claim and completion leaves the job ``running`` with ``scheduled_for`` in the
    past, so the next cycle reclaims it; both job kinds are idempotent, so
    reprocessing is safe and no orphan rows are produced.
    """
    now = now or _now()
    counts = {"enqueued": 0, "auto_submitted": 0, "derivations": 0, "failed": 0, "errors": 0}

    # Phase A — detect expired in-progress attempts, enqueue auto-submit jobs.
    threshold = (now - timedelta(seconds=60)).isoformat()
    expired = _safe(
        lambda: supabase.table("mock_attempts")
        .select("id")
        .eq("status", "in_progress")
        .lt("expires_at", threshold)
        .limit(batch)
        .execute(),
        default=None,
    )
    for row in (getattr(expired, "data", None) or []):
        schedule_job(supabase, JOB_AUTO_SUBMIT, row["id"], scheduled_for=now.isoformat())
        counts["enqueued"] += 1

    # Phase B — claim and run due jobs.
    due = _safe(
        lambda: supabase.table("mock_attempt_jobs")
        .select("*")
        .in_("status", _ACTIVE_JOB_STATUSES)
        .lte("scheduled_for", now.isoformat())
        .order("scheduled_for", desc=False)
        .limit(batch)
        .execute(),
        default=None,
    )
    for job in (getattr(due, "data", None) or []):
        if int(job.get("attempts") or 0) >= max_attempts:
            _fail_job(supabase, job, "max_attempts_exceeded", now)
            counts["failed"] += 1
            continue
        attempts = _mark_running(supabase, job, now)
        kind = job.get("job_kind")
        try:
            _run_job(supabase, job)
            if kind == JOB_MASTERY_RETRY:
                complete_mastery_retry_required(supabase, job["id"])
            else:
                _complete_job(supabase, kind, job.get("attempt_id"))
            if kind == JOB_AUTO_SUBMIT:
                counts["auto_submitted"] += 1
            elif kind == JOB_ANALYTICS_RETRY:
                counts["derivations"] += 1
        except Exception as exc:  # noqa: BLE001
            logger.warning("sweeper job failed kind=%s attempt=%s: %s", kind, job.get("attempt_id"), exc)
            _reschedule_job(supabase, job, attempts, str(exc), now)
            counts["errors"] += 1

    return counts
