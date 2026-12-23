"""Generated-mock attempt API (A-PR3, clean redo).

POST /api/study/mocks/generated/start
  Authed. Body: exam_id, exam_phase_id, source, and the MOCK-FIX-2 mode fields —
  mode ("full" | "short" | "topic" | "adaptive", default "full"; adaptive is
  the short shell with a per-aspirant topic mix, ADAPT-1), and for a topic mock
  section_id, topic_ids (0-10) and question_count (10 | 20 | 30). Any other field
  (e.g. client-supplied thresholds) is ignored (the service fixes them
  server-side). A mode request that does not fit the phase is 422. On a ready
  outcome it returns {blueprint_id, attempt_id, question_count, outcome, mode,
  time_limit_mins, expires_at, selector_snapshot}; on a non-ready readiness
  verdict it returns 409 with the verdict payload (plus a per-section
  {section_id, target, usable, reasons} list) and writes nothing.

GET /api/study/mocks/generated/options?exam_id=...
  Authed, read-only. Per phase of the exam's current cycle: the full / short /
  adaptive modes (ready, question_count, time_limit_mins, reasons; adaptive
  adds answers_needed and a plain message, per user) and the sections a
  topic mock can draw from.

  Lives under the same /study/mocks/* family as the existing mock-engine routes
  (mock_engine.router), so submit/answer/result/review for a generated attempt go
  through the EXISTING engine endpoints unchanged.
"""
from __future__ import annotations

import logging
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.core.auth import get_current_user
from app.db.supabase_client import get_supabase_admin
from app.payments import plan_limits
from app.study_os.generated_mock_attempt import build_mode_options, persist_and_start
from app.study_os.mock_modes import MAX_TOPIC_IDS, TOPIC_QUESTION_COUNTS

logger = logging.getLogger("career_copilot.api.generated_mock")

router = APIRouter(prefix="/study/mocks/generated", tags=["generated-mock"])


class GeneratedStartBody(BaseModel):
    exam_id: str
    exam_phase_id: str
    source: str = "exam_realistic"
    # MOCK-FIX-2 (D2): which generated mock. An unknown mode is a 422.
    mode: Literal["full", "short", "topic", "adaptive"] = "full"
    # Topic mock only (ignored otherwise); validated against the phase in the
    # service (objective section, topics of its mapped subjects, 10/20/30).
    section_id: str | None = None
    topic_ids: list[str] = Field(default_factory=list, max_length=MAX_TOPIC_IDS)
    question_count: int | None = None
    # PACK-SEL-1 (E2): the section of the phase's elective group this mock
    # serves (full / short / adaptive). Omitted → the user's last choice on
    # this exam; ignored on a phase without electives.
    elective_section_id: str | None = None
    # Extra fields (e.g. client-supplied thresholds) are ignored by default —
    # thresholds are fixed server-side in persist_and_start and cannot be
    # weakened by the caller.


@router.post("/start")
async def start_generated(
    body: GeneratedStartBody,
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    # PLAN-GATE-1 (free tier): full and short mocks count against the monthly
    # quota at attempt creation; a topic mock needs its whole question count
    # left in today's practice quota and takes it; the adaptive mock is Pro.
    # Anything that stops the start below (422, 409, 500) gives the units back.
    if body.mode == "adaptive":
        plan_limits.require_pro(user, plan_limits.MOCK_ADAPTIVE)
    feature, amount = {
        "full": (plan_limits.MOCK_FULL, 1),
        "short": (plan_limits.MOCK_SHORT, 1),
        "topic": (plan_limits.PRACTICE_Q, body.question_count or 0),
    }.get(body.mode, (None, 0))
    if body.mode == "topic" and body.question_count not in TOPIC_QUESTION_COUNTS:
        feature = None  # invalid count: let the service answer 422, count nothing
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
            topic_ids=body.topic_ids,
            question_count=body.question_count,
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

    return {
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
