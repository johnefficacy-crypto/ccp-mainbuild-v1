"""Generated-mock attempt API (A-PR3, clean redo).

POST /api/study/mocks/generated/start
  Authed. Body: exam_id, exam_phase_id, source, and the MOCK-FIX-2 mode fields —
  mode ("full" | "short" | "topic" | "adaptive", default "full"; adaptive is
  the short shell with a per-aspirant topic mix, ADAPT-1), and for the topic
  mode (MOCK-SIZE-1) section_id plus test_kind: "topic_10" (one topic_id, 10
  questions) or "subject_25" (the whole section, 25 questions). Any other field
  (e.g. client-supplied thresholds) is ignored (the service fixes them
  server-side). MOCK-SIZE-1-FIX1: the old topic body still works —
  topic_ids with one id is a topic test, empty/absent is the subject test,
  two or more is 422; question_count is ignored (legacy_topic_request). A mode request that does not fit the phase is 422. On a ready
  outcome it returns {blueprint_id, attempt_id, question_count, outcome, mode,
  time_limit_mins, expires_at, selector_snapshot} (a fixed test adds test_kind
  and difficulty_mix); on a non-ready readiness verdict it returns 409 with the
  verdict payload (plus a per-section {section_id, target, usable, reasons}
  list; a fixed test below its size adds test = {kind, needs, available} with
  reason needs_10 / needs_25) and writes nothing. A fixed test is never
  served short.

GET /api/study/mocks/generated/options?exam_id=...
  Authed, read-only. Per phase of the exam's current cycle: the full / short /
  adaptive modes (ready, question_count, time_limit_mins, reasons; adaptive
  adds answers_needed and a plain message, per user) and, per objective
  section, the subject test and the topic tests it can serve — each with
  available, ready, reasons and the user's last three scores.

  Lives under the same /study/mocks/* family as the existing mock-engine routes
  (mock_engine.router), so submit/answer/result/review for a generated attempt go
  through the EXISTING engine endpoints unchanged.
"""
from __future__ import annotations

import logging
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app.analytics.events import record as record_event, slug as analytics_slug
from app.core.rate_limit import limit_user
from app.core.auth import get_current_user
from app.db.supabase_client import get_supabase_admin
from app.payments import plan_limits
from app.study_os.generated_mock_attempt import build_mode_options, persist_and_start
from app.study_os.mock_modes import TEST_KINDS, TEST_QUESTION_COUNT

logger = logging.getLogger("career_copilot.api.generated_mock")

router = APIRouter(prefix="/study/mocks/generated", tags=["generated-mock"])


class GeneratedStartBody(BaseModel):
    exam_id: str
    exam_phase_id: str
    source: str = "exam_realistic"
    # MOCK-FIX-2 (D2): which generated mock. An unknown mode is a 422.
    mode: Literal["full", "short", "topic", "adaptive"] = "full"
    # Topic mode only (ignored otherwise), MOCK-SIZE-1: a fixed test over one
    # objective section — "topic_10" (one topic_id) or "subject_25" (no
    # topic_id). Validated against the phase in the service.
    section_id: str | None = None
    test_kind: str | None = None
    topic_id: str | None = None
    # MOCK-SIZE-1-FIX1 (X2): the pre-MOCK-SIZE-1 topic body, still accepted so
    # a cached launcher keeps working. ``topic_ids`` maps onto the new shape
    # (see legacy_topic_request); ``question_count`` is ignored.
    topic_ids: list[str] | None = None
    question_count: int | None = None
    # PACK-SEL-1 (E2): the section of the phase's elective group this mock
    # serves (full / short / adaptive). Omitted → the user's last choice on
    # this exam; ignored on a phase without electives.
    elective_section_id: str | None = None
    # Extra fields (e.g. client-supplied thresholds) are ignored by default —
    # thresholds are fixed server-side in persist_and_start and cannot be
    # weakened by the caller.


LEGACY_MULTI_TOPIC_MESSAGE = (
    "A topic test covers one topic. Choose one topic, or none for the whole-subject test."
)


def legacy_topic_request(body: GeneratedStartBody) -> GeneratedStartBody:
    """Map the old topic-mode body (``topic_ids`` + ``question_count``) onto
    ``test_kind`` + ``topic_id``. A body that names ``test_kind`` is the new
    shape and passes through unchanged.

    * exactly one id in ``topic_ids`` -> ``topic_10`` on that topic;
    * ``topic_ids`` empty or absent   -> ``subject_25``;
    * two or more ids                 -> 422 (a test covers one topic);
    * ``question_count`` is ignored: the kind fixes the length.
    """
    if body.mode != "topic" or body.test_kind is not None:
        return body
    ids = [str(t) for t in (body.topic_ids or []) if str(t).strip()]
    if body.topic_id and not ids:
        ids = [str(body.topic_id)]
    if len(ids) > 1:
        raise HTTPException(status_code=422, detail=LEGACY_MULTI_TOPIC_MESSAGE)
    if ids:
        return body.model_copy(update={"test_kind": "topic_10", "topic_id": ids[0]})
    return body.model_copy(update={"test_kind": "subject_25", "topic_id": None})


@router.post("/start", dependencies=[Depends(limit_user("mock.start"))])
async def start_generated(
    body: GeneratedStartBody,
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    # PLAN-GATE-1 (free tier): full and short mocks count against the monthly
    # quota at attempt creation; a topic / subject test needs its whole question
    # count left in today's practice quota and takes it; the adaptive mock is Pro.
    # Anything that stops the start below (422, 409, 500) gives the units back.
    body = legacy_topic_request(body)  # before the quota, so a 422 counts nothing
    if body.mode == "adaptive":
        plan_limits.require_pro(user, plan_limits.MOCK_ADAPTIVE)
    feature, amount = {
        "full": (plan_limits.MOCK_FULL, 1),
        "short": (plan_limits.MOCK_SHORT, 1),
        "topic": (plan_limits.PRACTICE_Q, TEST_QUESTION_COUNT.get(body.test_kind, 0)),
    }.get(body.mode, (None, 0))
    if body.mode == "topic" and body.test_kind not in TEST_KINDS:
        feature = None  # invalid kind: let the service answer 422, count nothing
    with plan_limits.reserved(user, feature, amount):
        return _start_generated(body, user)


def _start_generated(body: GeneratedStartBody, user: dict) -> dict[str, Any]:
    user_id = user["id"]
    try:
        result = persist_and_start(
            get_supabase_admin(),
            user_id=user_id,
            exam_id=body.exam_id,
            exam_phase_id=body.exam_phase_id,
            source=body.source,
            mode=body.mode,
            section_id=body.section_id,
            test_kind=body.test_kind,
            topic_id=body.topic_id,
            elective_section_id=body.elective_section_id,
        )
    except ValueError as exc:
        # Unsupported source (e.g. 'personalized' is A-PR5), or mode fields that
        # do not fit the phase (mock_modes.ModeRequestInvalid).
        raise HTTPException(status_code=422, detail=str(exc))
    except RuntimeError:
        logger.exception(
            "generated start failed user=%s exam=%s phase=%s",
            user_id, body.exam_id, body.exam_phase_id,
        )
        raise HTTPException(status_code=500, detail="Could not start generated attempt.")

    if result.get("outcome") != "ready":
        # READY-GATE: nothing was started; surface the verdict to the caller.
        raise HTTPException(status_code=409, detail=result)

    record_event(get_supabase_admin(), user_id, "mock_started", {"kind": analytics_slug(result.get("mode"), "full")})
    return {
        # MOCK-SIZE-1: a fixed test also returns its kind and difficulty mix.
        **{k: result[k] for k in ("test_kind", "difficulty_mix") if k in result},
        "blueprint_id": result["blueprint_id"],
        "attempt_id": result["attempt_id"],
        "question_count": result["question_count"],
        "outcome": result["outcome"],
        "mode": result["mode"],
        "time_limit_mins": result["time_limit_mins"],
        "expires_at": result["expires_at"],
        "selector_snapshot": result["selector_snapshot"],
    }


@router.get("/options")
async def generated_options(
    exam_id: str = Query(..., min_length=1),
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """Which generated mocks each phase of the exam's current cycle can start."""
    return build_mode_options(get_supabase_admin(), exam_id=exam_id, user_id=user["id"])
