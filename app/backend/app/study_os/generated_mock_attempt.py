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
from datetime import datetime, timedelta, timezone

from app.study_os.sequence_order import METADATA_KEY as SEQUENCE_METADATA_KEY
from app.study_os.mock_blueprint_selection import build_blueprint_with_selection
from app.study_os.mock_engine import _question_snapshot
from app.utils.safe import safe_required
from app.common.pagination import paginate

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

# Generated attempts get a 24h window (mirrors start_attempt's expires_at idea;
# the value is computed server-side and passed to the RPC as p_expires_at).
_ATTEMPT_TTL = timedelta(hours=24)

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


def _read_paged(build, *, op: str) -> list[dict] | None:
    """Range-paginate one PostgREST read. ``None`` on read failure — never a
    partial page set. ``build(from_n, to_n)`` must carry a stable ``.order(...)``.
    """
    walk = paginate(
        lambda a, b: safe_required(
            lambda: build(a, b).execute(), op=op, log=logger, allow_empty=True
        ),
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
    q_rows: list[dict] = []
    for chunk in _chunks(list(question_ids), _ID_BATCH):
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
        q_rows.extend(rows)
    opt_rows: list[dict] = []
    for chunk in _chunks(list(question_ids), _ID_BATCH):
        page = _read_paged(
            lambda f, t, c=chunk: sb.table("mock_question_options")
            .select("*")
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
        opt_rows.extend(page)
    opts_by_q: dict[str, list[dict]] = {}
    for o in opt_rows:
        opts_by_q.setdefault(o["question_id"], []).append(o)
    # PR-5/6 render fidelity: attach the projected shared-passage/stimulus
    # snapshot (migration 229) so a generated attempt over a projected PYQ freezes
    # its passage into question_snapshot alongside options.
    stim_data: list[dict] | None = []
    for chunk in _chunks(list(question_ids), _ID_BATCH):
        page = _read_paged(
            lambda f, t, c=chunk: sb.table("mock_question_stimuli")
            .select("*")
            .in_("mock_question_id", c)
            .order("display_order")
            .order("id")
            .range(f, t),
            op="generated_mock_attempt.load_stimuli",
        )
        if page is None:
            # Preserve the original posture: a stimulus read failure is fatal only
            # for a projected PYQ (checked below), not for an authored-only set.
            stim_data = None
            break
        stim_data.extend(page)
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
    seq_by_pyq = _load_sequence_records(sb, [r.get("pyq_question_id") for r in q_rows])
    paper_source = _load_paper_source_types(sb, [r.get("pyq_paper_id") for r in q_rows])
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
        }
        for r in q_rows
    }


def _load_sequence_records(sb, pyq_question_ids: list) -> dict[str, dict]:
    """``pyq_question_id -> metadata.correct_order`` for projected rows that carry one.

    FAIL-SOFT by design, unlike the reads above: the record only upgrades a
    parajumble from MCQ to a drag-to-order layout, and grading never depends on
    it (the learner's arrangement is submitted as the option naming that order,
    scored by ``correct_option_id``). A read failure therefore degrades every
    question to MCQ rather than aborting the freeze.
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
            logger.warning("sequence records unavailable; ordering PYQs freeze as MCQ")
            return {}
        for row in rows:
            rec = (row.get("metadata") or {}).get(SEQUENCE_METADATA_KEY) if isinstance(row.get("metadata"), dict) else None
            if isinstance(rec, dict):
                out[str(row["id"])] = rec
    return out


def _build_attempt_payload(
    payload: dict,
    questions_by_id: dict[str, dict],
    *,
    exam_id: str,
    exam_phase_id: str,
) -> tuple[dict, list[dict], list[str]]:
    """Build the attempt ``template_snapshot`` + frozen response rows.

    Reuses ``_question_snapshot`` and mirrors the shape ``start_attempt`` writes
    (``question_ids`` / ``sections`` with per-section ``question_ids`` /
    ``interface_mode``), so ``get_attempt`` and the scoring path consume it with
    no special-casing. Per-section ids are recovered from the flat, section-
    ordered ``question_ids`` using the selector's per-section ``selected_count``.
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


def persist_and_start(
    sb,
    *,
    user_id: str,
    exam_id: str,
    exam_phase_id: str,
    source: str = "exam_realistic",
) -> dict:
    """Build a generated blueprint and atomically start an attempt from it.

    Returns a dict carrying ``outcome``:
      * ready    → {outcome:'ready', blueprint_id, attempt_id, question_count,
        expires_at, selector_snapshot}.
      * non-ready (thin_bank / blocked) → {outcome, readiness, section_shortfall,
        thresholds} and performs ZERO writes (the endpoint maps this to 409).

    Raises RuntimeError if the readiness was 'ready' but the atomic RPC write
    failed (the transaction rolled back, so nothing was persisted).
    """
    # 1. Assemble the blueprint with SERVER-SIDE thresholds. Non-mutating.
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
    )

    outcome = payload.get("outcome")
    if outcome != "ready":
        # READY-GATE: start nothing, write nothing. Surface the verdict.
        return {
            "outcome": outcome,
            "readiness": payload.get("readiness_snapshot"),
            "section_shortfall": payload.get("section_shortfall") or [],
            "thresholds": payload.get("thresholds"),
            # MOCK-FIX-1: per-section reason codes (marking / answer mode /
            # coverage / pool) for every section that is not ready.
            "section_reasons": payload.get("section_reasons") or [],
        }

    # 2. Load the selected questions + options and freeze the attempt payload.
    flat_ids = list(payload.get("question_ids") or [])
    questions_by_id = _load_questions(sb, flat_ids)
    template_snapshot, response_rows, ordered_ids = _build_attempt_payload(
        payload, questions_by_id, exam_id=exam_id, exam_phase_id=exam_phase_id
    )

    # 3. The blueprint content columns the RPC persists into mock_generated_blueprints.
    blueprint_for_rpc = {
        "source": payload.get("source"),
        "template_snapshot": payload.get("template_snapshot"),
        "section_snapshot": payload.get("section_snapshot"),
        "selector_snapshot": payload.get("selector_snapshot"),
        "question_ids": ordered_ids,
        "readiness_snapshot": payload.get("readiness_snapshot"),
    }

    expires_at = (datetime.now(timezone.utc) + _ATTEMPT_TTL).isoformat()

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
        # Surfaced to the caller: the 24h blueprint validity window (server-set)
        # and the honest per-section selector snapshot (eligible/selected/relaxed).
        "expires_at": expires_at,
        "selector_snapshot": payload.get("selector_snapshot"),
    }
