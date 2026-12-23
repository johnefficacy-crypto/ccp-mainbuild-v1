"""Mock Engine API — PR1 vertical slice.

Routes (all under /api/study/mocks):
  POST /attempts/start          -> start or 409 active conflict
  GET  /attempts/:id            -> current attempt state
  POST /attempts/:id/answer     -> idempotent upsert, reject if expired;
                                   409 answer_locked once checked (IPL-2)
  POST /attempts/:id/questions/:qid/check
                                -> interactive practice only (IPL-2): lock the
                                   answer, return this question's verdict and
                                   review fields
  POST /attempts/:id/submit     -> score + finalise, idempotent
  GET  /attempts/:id/result     -> score summary + per-question breakdown
  POST /attempts/:id/blocks/advance -> close the open timing block early and
                                       open the next (MOCK-FIX-3); on the last
                                       block, submit
"""
from __future__ import annotations

import logging
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from app.analytics.events import record as record_event, slug as analytics_slug
from app.core.rate_limit import limit_user
from app.core.auth import get_current_user
from app.db.supabase_client import get_supabase_admin
from app.payments import plan_limits
from app.study_os.pyq_practice import (
    RollupTargetError,
    diagnose_empty_pool,
    start_pyq_practice,
)
from app.study_os.interaction_meta import TEXT_ANSWER_MAX
from app.study_os.mistake_loop import record_attempt_mistakes
from app.study_os.mastery_writer import (
    MasteryClassificationNotReady,
    MasteryWriter,
)
from app.study_os.mock_engine import (
    AnswerLockedError,
    OrderNotInChoicesError,
    InvalidArrangementError,
    AnswerPersistenceError,
    CheckNotAllowedError,
    BoardCheckNotAllowedError,
    HintNotAllowedError,
    board_check,
    check_answer,
    reveal_hint,
    AttemptFinalizationError,
    BlockClosedError,
    advance_block,
    ConflictError,
    SubmissionPersistenceError,
    SubmitConsistencyError,
    claim_mastery_retry_required,
    complete_mastery_retry_required,
    get_or_resolve_pinned_mastery_flag,
    mark_mastery_retry_pending_required,
    mastery_retry_done,
    get_attempt,
    get_result,
    get_review,
    get_analytics,
    get_stimulus_media,
    save_answer,
    start_attempt,
    submit_attempt,
    enter_section,
)

from app.study_os.stimulus_media import MediaReadError, MediaStorageError

logger = logging.getLogger("career_copilot.api.mock_engine")

router = APIRouter(prefix="/study/mocks", tags=["mock-engine"])


# ── request bodies ─────────────────────────────────────────────────────────────

class BoardCheckBody(BaseModel):
    # The learner's board, shaped per kind (interaction_boards). Validated by
    # the service; a malformed board is a 422 and writes nothing.
    board: dict[str, Any]


class StartAttemptBody(BaseModel):
    template_slug: str


class EnterSectionBody(BaseModel):
    section_index: int = Field(ge=0)


class AnswerBody(BaseModel):
    question_id: str
    selected_option_id: str | None = None
    # Learner's typed value for integer/numerical questions (mutually exclusive
    # with selected_option_id). None for MCQ.
    numeric_answer: float | None = None
    # IPL-5: a typed answer for a text_entry item; "" clears it. Absent for
    # every other item, whose save writes exactly what it always did.
    text_answer: str | None = None
    # EWP-SW-2-FIX1 (SW2F-b): a segment order for a question whose frozen
    # snapshot carries ``sequence``. The server resolves it to an option;
    # mutually exclusive with selected_option_id.
    arrangement: list[str] | None = Field(default=None, max_length=12)
    is_marked_for_review: bool = False
    client_seq: int = Field(ge=0)
    time_spent_sec: int = Field(default=0, ge=0)

    @field_validator("text_answer")
    @classmethod
    def _trim_text_answer(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = v.strip()
        if len(v) > TEXT_ANSWER_MAX:
            raise ValueError(f"text_answer must be at most {TEXT_ANSWER_MAX} characters")
        return v


class SubmitBody(BaseModel):
    claimed_answered_count: int | None = None


class AdvanceBlockBody(BaseModel):
    # The timing block the caller is leaving. A block the attempt has already
    # left (double click, second tab, expiry) makes the call a no-op.
    block_index: int = Field(ge=0)


class StartPracticeBody(BaseModel):
    # "topic_rollup": a top-level topic plus its active descendants as one set.
    mode: Literal["paper", "section", "topic", "topic_rollup"]
    target_id: str = Field(min_length=1)
    exam_id: str | None = None
    limit: int = Field(default=100, ge=1, le=200)
    # Topic mode serves authored rows of the learner's exam tier only; True
    # adds the other tier's rows (REG-CORPUS-04).
    include_other_tier: bool = False


# ── routes ─────────────────────────────────────────────────────────────────────


@router.post("/practice/start", dependencies=[Depends(limit_user("mock.start"))])
async def start_practice(
    body: StartPracticeBody,
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """Start a learner PYQ practice attempt over projected PYQs (by paper /
    section / topic). Reuses the generated-attempt blueprint path; the resulting
    attempt is served by the existing /attempts/{id} answer/submit/result/review
    routes. 409 when no eligible projected PYQ matches (zero writes)."""
    # PLAN-GATE-1 (free tier): a whole PYQ paper is a full mock and counts
    # against the monthly quota when the attempt is created. Section / topic
    # practice needs practice quota left to start; its questions are counted
    # when they are checked or submitted.
    if body.mode != "paper":
        plan_limits.require_remaining(user, plan_limits.PRACTICE_Q)
    with plan_limits.reserved(user, plan_limits.MOCK_FULL if body.mode == "paper" else None):
        return _start_practice(body, user)


def _start_practice(body: StartPracticeBody, user: dict) -> dict[str, Any]:
    user_id = user["id"]
    try:
        result = start_pyq_practice(
            get_supabase_admin(),
            user_id=user_id,
            mode=body.mode,
            target_id=body.target_id,
            exam_id=body.exam_id,
            limit=body.limit,
            include_other_tier=body.include_other_tier,
        )
    except RollupTargetError as exc:
        raise HTTPException(status_code=422, detail={"detail": str(exc), "code": exc.code})
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except RuntimeError:
        logger.exception(
            "start_pyq_practice failed user=%s mode=%s target=%s",
            user_id, body.mode, body.target_id,
        )
        raise HTTPException(status_code=500, detail="Could not create practice attempt.")
    if result.get("outcome") == "empty_pool":
        # Still a 409 with zero writes — the selection genuinely has no pool. But
        # diagnose it first: a learner who picked a UPSC Mains optional paper
        # deserves "descriptive, not available yet", not a generic dead end.
        # Best-effort by construction; a probe failure degrades to the original
        # message rather than turning a clean 409 into a 500.
        code, detail = diagnose_empty_pool(
            get_supabase_admin(), mode=body.mode, target_id=body.target_id
        )
        raise HTTPException(status_code=409, detail={"detail": detail, "code": code})
    if body.mode == "paper":  # a whole PYQ paper is a mock
        record_event(get_supabase_admin(), user_id, "mock_started", {"kind": "pyq_paper"})
    else:
        record_event(get_supabase_admin(), user_id, "practice_started", {"kind": analytics_slug(f"pyq_{body.mode}")})
    return result

@router.post("/attempts/start", dependencies=[Depends(limit_user("mock.start"))])
async def start(
    body: StartAttemptBody,
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = user["id"]
    # PLAN-GATE-1: a template mock is a full mock (monthly quota, free tier).
    with plan_limits.reserved(user, plan_limits.MOCK_FULL):
        return _start_template_attempt(user_id, body.template_slug)


def _start_template_attempt(user_id: str, template_slug: str) -> dict[str, Any]:
    try:
        result = start_attempt(get_supabase_admin(), user_id, template_slug)
        record_event(get_supabase_admin(), user_id, "mock_started", {"kind": "template"})
        return result
    except ConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except RuntimeError:
        logger.exception("start_attempt failed for user=%s slug=%s", user_id, template_slug)
        raise HTTPException(status_code=500, detail="Could not create attempt.")


@router.get("/attempts/{attempt_id}")
async def read_attempt(
    attempt_id: str,
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = user["id"]
    try:
        return get_attempt(get_supabase_admin(), user_id, attempt_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/attempts/{attempt_id}/enter-section", dependencies=[Depends(limit_user("mock.answer"))])
async def enter_section_route(
    attempt_id: str,
    body: EnterSectionBody,
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = user["id"]
    try:
        return enter_section(get_supabase_admin(), user_id, attempt_id, body.section_index)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.post("/attempts/{attempt_id}/answer", dependencies=[Depends(limit_user("mock.answer"))])
async def answer(
    attempt_id: str,
    body: AnswerBody,
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = user["id"]
    try:
        return save_answer(
            get_supabase_admin(),
            user_id,
            attempt_id,
            body.question_id,
            body.selected_option_id,
            body.is_marked_for_review,
            body.client_seq,
            body.time_spent_sec,
            numeric_answer=body.numeric_answer,
            text_answer=body.text_answer,
            arrangement=body.arrangement,
        )
    except OrderNotInChoicesError:
        raise HTTPException(status_code=422, detail={"code": "order_not_in_choices"})
    except InvalidArrangementError:
        raise HTTPException(status_code=422, detail={"code": "invalid_arrangement"})
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except BlockClosedError as exc:
        # MOCK-FIX-3: the question's timing block is closed (or its deadline
        # passed beyond the grace). The client re-fetches state and moves on.
        raise HTTPException(
            status_code=409,
            detail={"code": "block_closed", "current_block_index": exc.current_block_index},
        )
    except AnswerLockedError:
        # IPL-b: the answer was checked in interactive practice and is final.
        raise HTTPException(status_code=409, detail={"code": "answer_locked"})
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except AnswerPersistenceError as exc:
        logger.error("answer persistence failed attempt=%s", attempt_id, exc_info=exc)
        raise HTTPException(
            status_code=503,
            detail={"error": "persistence_failed", "detail": str(exc)},
            headers={"Retry-After": "1"},
        )


@router.post("/attempts/{attempt_id}/questions/{question_id}/check", dependencies=[Depends(limit_user("mock.answer"))])
async def check(
    attempt_id: str,
    question_id: str,
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """IPL-2: check one answer of an interactive practice attempt (learn /
    practise). Locks the answer and returns this question's verdict and review
    fields only. 404 not the owner / no such question; 409 not_in_progress;
    403 check_not_available; 422 no_answer."""
    # PLAN-GATE-1: a practice question counts once, on its first check. A
    # repeat check is free, and a check that fails below is not counted.
    first = _is_first_check(user, attempt_id, question_id)
    with plan_limits.reserved(user, plan_limits.PRACTICE_Q if first else None):
        return _check(user, attempt_id, question_id)


def _is_first_check(user: dict, attempt_id: str, question_id: str) -> bool:
    if not plan_limits.enforced_for(user):
        return False
    try:
        rows = (
            get_supabase_admin().table("mock_attempt_responses")
            .select("checked_at")
            .eq("attempt_id", attempt_id)
            .eq("question_id", question_id)
            .limit(1)
            .execute()
            .data
            or []
        )
    except Exception:  # noqa: BLE001 — the check itself reports a bad id
        return False
    return bool(rows) and not rows[0].get("checked_at")


def _unchecked_practice_answers(user: dict, attempt_id: str) -> int:
    """Answered-but-unchecked questions of the caller's in-progress practice
    attempt: what a submit is about to grade for the first time. 0 for mocks,
    for anything already submitted, and whenever nothing is enforced."""
    if not plan_limits.enforced_for(user):
        return 0
    try:
        sb = get_supabase_admin()
        attempts = (
            sb.table("mock_attempts").select("id,status,template_snapshot")
            .eq("id", attempt_id).eq("user_id", user["id"]).limit(1).execute().data
            or []
        )
        if not attempts or attempts[0].get("status") != "in_progress":
            return 0
        if not plan_limits.is_practice_attempt(attempts[0].get("template_snapshot")):
            return 0
        rows = (
            sb.table("mock_attempt_responses")
            .select("selected_option_id,numeric_answer,text_answer,checked_at")
            .eq("attempt_id", attempt_id).execute().data
            or []
        )
    except Exception:  # noqa: BLE001 — counting must never block a submit
        logger.exception("practice usage pre-read failed attempt=%s", attempt_id)
        return 0
    return sum(
        1 for r in rows
        if not r.get("checked_at")
        and (
            r.get("selected_option_id") is not None
            or r.get("numeric_answer") is not None
            or bool(r.get("text_answer"))
        )
    )


def _check(user: dict, attempt_id: str, question_id: str) -> dict[str, Any]:
    try:
        return check_answer(get_supabase_admin(), user["id"], attempt_id, question_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except CheckNotAllowedError as exc:
        raise HTTPException(status_code=exc.status, detail={"code": exc.code})
    except AnswerPersistenceError as exc:
        logger.error("check persistence failed attempt=%s", attempt_id, exc_info=exc)
        raise HTTPException(
            status_code=503,
            detail={"error": "persistence_failed", "detail": str(exc)},
            headers={"Retry-After": "1"},
        )


@router.post("/attempts/{attempt_id}/questions/{question_id}/hint", dependencies=[Depends(limit_user("mock.answer"))])
async def hint(
    attempt_id: str,
    question_id: str,
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """IPL-6: reveal the next hint of a question's reviewed ladder (learn /
    practise only). Before the question is checked this marks the answer
    assisted, so it does not count toward mastery (IPL-f). 404 not the owner /
    no such question / no_hints; 409 not_in_progress / hints_exhausted;
    403 hints_not_available."""
    try:
        return reveal_hint(get_supabase_admin(), user["id"], attempt_id, question_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except HintNotAllowedError as exc:
        raise HTTPException(status_code=exc.status, detail={"code": exc.code})
    except AnswerPersistenceError as exc:
        logger.error("hint persistence failed attempt=%s", attempt_id, exc_info=exc)
        raise HTTPException(
            status_code=503,
            detail={"error": "persistence_failed", "detail": str(exc)},
            headers={"Retry-After": "1"},
        )


@router.post("/attempts/{attempt_id}/questions/{question_id}/board-check", dependencies=[Depends(limit_user("mock.answer"))])
async def board_check_route(
    attempt_id: str,
    question_id: str,
    body: BoardCheckBody,
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """IPL-8 "Check my board": ``{"complete_and_correct": bool}`` and nothing
    else. Learn / practise only. Before a check this marks the set's unchecked
    answers assisted (IPL-f). 404 not the owner / no such question / no_board;
    409 not_in_progress; 403 board_check_not_available; 422 invalid_board."""
    try:
        return board_check(get_supabase_admin(), user["id"], attempt_id, question_id, body.board)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except BoardCheckNotAllowedError as exc:
        raise HTTPException(status_code=exc.status, detail={"code": exc.code})
    except AnswerPersistenceError as exc:
        logger.error("board check persistence failed attempt=%s", attempt_id, exc_info=exc)
        raise HTTPException(
            status_code=503,
            detail={"error": "persistence_failed", "detail": str(exc)},
            headers={"Retry-After": "1"},
        )


def _record_mock_submitted(sb: Any, user_id: str, attempt_id: str, result: Any) -> None:
    """ANALYTICS-1: ``mock_submitted`` for a mock, not for a practice attempt
    (both submit through this route). Never raises."""
    try:
        rows = (
            sb.table("mock_attempts").select("template_snapshot").eq("id", attempt_id)
            .limit(1).execute().data or []
        )
        snapshot = (rows[0].get("template_snapshot") if rows else None) or {}
        if plan_limits.is_practice_attempt(snapshot):
            return
        mode = result.get("mode") if isinstance(result, dict) else None
        record_event(sb, user_id, "mock_submitted", {"kind": analytics_slug(mode, "full")})
    except Exception:  # noqa: BLE001
        logger.warning("mock_submitted analytics skipped attempt=%s", attempt_id)


def _attempt_status(sb: Any, attempt_id: str) -> str | None:
    rows = (
        sb.table("mock_attempts")
        .select("status")
        .eq("id", attempt_id)
        .limit(1)
        .execute()
        .data
        or []
    )
    return rows[0].get("status") if rows else None


@router.post("/attempts/{attempt_id}/submit", dependencies=[Depends(limit_user("mock.submit"))])
async def submit(
    attempt_id: str,
    body: SubmitBody = SubmitBody(),
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    # PLAN-GATE-1: answers a practice attempt grades for the first time at
    # submit count against today's practice quota, as far as it stretches. A
    # submit is never refused — the work is already done.
    to_count = _unchecked_practice_answers(user, attempt_id)
    out = await _submit(attempt_id, body, user)
    if to_count:
        plan_limits.consume_capped(user, plan_limits.PRACTICE_Q, to_count)
    return out


def _record_mistakes(sb: Any, user_id: str, attempt_id: str) -> None:
    try:
        record_attempt_mistakes(sb, user_id, attempt_id)
    except Exception:  # noqa: BLE001 — the fan-out must never fail a submit
        logger.exception("mistake fan-out failed attempt=%s user=%s", attempt_id, user_id)


async def _submit(attempt_id: str, body: SubmitBody, user: dict) -> dict[str, Any]:
    user_id = user["id"]
    try:
        sb = get_supabase_admin()
        # submit_attempt already scores, flips status, and runs derivation with
        # its own retry queue — no second compute_and_persist here. The mastery
        # writer derives inline from the persisted raw responses (implementation
        # B; see mastery_writer.process_attempt), so it runs independently and a
        # derivation failure cannot silently suppress the write-back.
        was_submitted = _attempt_status(sb, attempt_id) == "submitted"
        result = submit_attempt(sb, user_id, attempt_id, body.claimed_answered_count)
        # REV-LOOP-1: wrong answers → mistake book + revision queue. After
        # scoring, never part of the response, never able to fail the submit.
        _record_mistakes(sb, user_id, attempt_id)
        if not was_submitted:
            _record_mock_submitted(sb, user_id, attempt_id, result)
        # Resolve the per-user effective flag, pinned to any existing mastery job
        # so a global FF or allowlist change between submit and a later
        # analytics_retry cannot produce BOTH a live and a shadow mastery job for
        # the same attempt. On first submit there is no existing job, so this
        # also enforces the per-user allowlist (live → shadow for non-listed users).
        flag_state = get_or_resolve_pinned_mastery_flag(sb, attempt_id, user_id)
        if flag_state != "off" and not (was_submitted and mastery_retry_done(sb, attempt_id, flag_state)):
            try:
                claimed_job_id = claim_mastery_retry_required(sb, attempt_id, flag_state)
            except Exception as claim_exc:  # noqa: BLE001
                logger.exception("mastery retry claim failed attempt=%s user=%s", attempt_id, user_id)
                raise HTTPException(
                    status_code=503,
                    detail={"error": "mastery_retry_claim_failed", "detail": str(claim_exc)},
                    headers={"Retry-After": "1"},
                ) from claim_exc
            if claimed_job_id:
                try:
                    writer = MasteryWriter(sb, flag_state)
                    await writer.process_attempt(attempt_id)
                    complete_mastery_retry_required(sb, claimed_job_id)
                except Exception as exc:  # noqa: BLE001
                    try:
                        mark_mastery_retry_pending_required(sb, claimed_job_id, str(exc))
                    except Exception as retry_exc:  # noqa: BLE001
                        logger.exception(
                            "mastery retry reschedule failed attempt=%s user=%s",
                            attempt_id,
                            user_id,
                        )
                        raise HTTPException(
                            status_code=503,
                            detail={"error": "mastery_retry_enqueue_failed", "detail": str(retry_exc)},
                            headers={"Retry-After": "1"},
                        ) from retry_exc
                    if isinstance(exc, MasteryClassificationNotReady):
                        logger.warning(
                            "mastery write-back deferred (classifications pending) attempt=%s user=%s: %s",
                            attempt_id, user_id, exc,
                        )
                    else:
                        logger.exception("mastery write-back failed attempt=%s user=%s", attempt_id, user_id)
        return result
    except SubmitConsistencyError as exc:
        logger.warning("submit consistency mismatch attempt=%s: %s", attempt_id, exc)
        raise HTTPException(status_code=409, detail={"error": "client_server_mismatch", "detail": str(exc)})
    except (SubmissionPersistenceError, AttemptFinalizationError) as exc:
        # A correctness-critical write failed mid-finalization. The attempt is
        # left in_progress (no silent 200), so signal a retryable 503 rather
        # than a generic 500 — submit is idempotent and safe to re-run.
        logger.error("submit persistence failed attempt=%s user=%s", attempt_id, user_id, exc_info=exc)
        raise HTTPException(
            status_code=503,
            detail={"error": "submit_persist_failed", "detail": str(exc)},
            headers={"Retry-After": "1"},
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except RuntimeError:
        logger.exception("submit_attempt failed attempt=%s user=%s", attempt_id, user_id)
        raise HTTPException(status_code=500, detail="Could not submit attempt.")


@router.post("/attempts/{attempt_id}/blocks/advance", dependencies=[Depends(limit_user("mock.answer"))])
async def advance_block_route(
    attempt_id: str,
    body: AdvanceBlockBody,
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """MOCK-FIX-3: leave the open timing block early (unused time is lost)."""
    user_id = user["id"]
    try:
        out = advance_block(get_supabase_admin(), user_id, attempt_id, body.block_index)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except RuntimeError:
        logger.exception("advance_block failed attempt=%s user=%s", attempt_id, user_id)
        raise HTTPException(status_code=503, detail="Could not move to the next block.", headers={"Retry-After": "1"})
    if out.get("submit"):
        # The last block: submit through the normal path (scoring, analytics,
        # mastery write-back) exactly as the Submit button does.
        result = await submit(attempt_id, SubmitBody(), user)
        return {**out, "status": "submitted", "result": result}
    return out


@router.get("/attempts/{attempt_id}/result")
async def result(
    attempt_id: str,
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = user["id"]
    try:
        return get_result(get_supabase_admin(), user_id, attempt_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/attempts/{attempt_id}/review")
async def review(
    attempt_id: str,
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = user["id"]
    try:
        return get_review(get_supabase_admin(), user_id, attempt_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/attempts/{attempt_id}/stimuli/{stimulus_ref}/media")
async def stimulus_media_url(
    attempt_id: str,
    stimulus_ref: str,
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """A short-lived signed URL for an image, chart or diagram stimulus frozen
    into the caller's own attempt (MEDIA-1, MD-c).

    ``stimulus_ref`` is the attempt-local ``media.ref`` the attempt, check and
    review payloads carry. 404 for a foreign attempt, an unknown ref, or a
    stimulus that is no longer verified media; the file is never public.
    """
    from app.core.config import get_settings

    try:
        return get_stimulus_media(
            get_supabase_admin(), user["id"], attempt_id, stimulus_ref,
            ttl_seconds=int(get_settings().LIBRARY_DOWNLOAD_URL_TTL_SECONDS),
        )
    except LookupError:
        raise HTTPException(status_code=404, detail="Media not found")
    except MediaReadError:
        raise HTTPException(status_code=503, detail="Media is unavailable right now")
    except MediaStorageError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/attempts/{attempt_id}/analytics")
async def analytics(
    attempt_id: str,
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = user["id"]
    try:
        out = get_analytics(get_supabase_admin(), user_id, attempt_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    # PLAN-GATE-1: mistake categories are deep analysis — free tier gets them
    # on its most recent submitted mock only. The topic breakdown stays.
    if not plan_limits.deep_analysis_allowed(get_supabase_admin(), user, attempt_id):
        out = {**out, "response_classification": [], "analysis_locked": True}
    return out
