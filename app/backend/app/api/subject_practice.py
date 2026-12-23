"""Subject Practice Hub — server-owned practice launch orchestrator.

POST /api/study/subjects/{subject_id}/practice/start dispatches a learner's
"practice this subject" click to the correct governed runtime WITHOUT the browser
choosing a prompt_id or a question set:
  * english_writing -> resolve a verified+active+applicable+runtime-ready writing
    prompt server-side, create a learning session (EWP single-birth path).
  * topic_pyq       -> assemble a verified, actively-projected PYQ practice attempt
    via the existing PYQ practice engine (topic mode).
  * interactive_practice -> the topic_pyq assembly, with a validated
    presentation_mode (learn | practise | timed) frozen into the attempt.
  * calculation_gym -> create a deterministic frozen Quant fluency session with
    server-owned limits and seed.
Exam context is ALWAYS resolved server-side from the caller's target exam — a
client-supplied exam is never trusted (mirrors the planner launch endpoints).
A backend route under the existing /api/study surface — NOT a new sidebar
destination (no-new-surface rule)."""
from __future__ import annotations

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.analytics.events import record as record_event, slug as analytics_slug
from app.core.rate_limit import limit_user
from app.api.writing_practice import create_learning_session
from app.core.auth import get_current_user
from app.current_affairs.attempts import start_weekly_current_affairs_attempt
from app.db.supabase_client import get_supabase_admin
from app.exam_intelligence.lookup import InactiveExamError
from app.payments import plan_limits
from app.study_os.calc_gym import create_session as create_calc_gym_session
from app.study_os.planner import _resolve_target_exam
from app.study_os.pyq_practice import (
    DEFAULT_PRESENTATION_MODE,
    PRESENTATION_MODES,
    PracticeInputError,
    start_pyq_practice,
)
from app.study_os.subject_runtime_policy import (
    MODE_CALCULATION_GYM,
    MODE_ENGLISH_WRITING,
    MODE_INTERACTIVE_PRACTICE,
    MODE_TIMED_PRACTICE,
    MODE_TOPIC_PYQ,
    MODE_WEEKLY_CURRENT_AFFAIRS,
    is_wired_mode,
    policy_for_family,
)
from app.study_os.subjects import locked_topic_ids_for_subject, resolve_subject_family
from app.study_os.writing_practice.subject_launch import resolve_launch_prompt_id

logger = logging.getLogger("career_copilot.api.subject_practice")

router = APIRouter(prefix="/study/subjects", tags=["study"])

_PRACTICE_LIMIT = 100

# Server-owned timed-practice countdown rate (GQR-R10). The attempt freezes
# ``seconds_per_question × frozen_question_count`` as its duration; the browser
# never sets the timer. A reviewed, per-topic target time may replace this flat
# rate later from real attempt data (mirrors the Quant target-time deferral).
_TIMED_SECONDS_PER_QUESTION = 60

# Server-owned v1 gym launch policy. Skill selection/adaptive recommendation is a
# later product slice; the hub launch cannot set limits or a seed.
_CALC_GYM_DEFAULT_SKILL = "tables"
_CALC_GYM_QUESTION_COUNT = 20
_CALC_GYM_DURATION_SEC = 180


class StartSubjectPracticeRequest(BaseModel):
    mode: str
    topic_id: UUID | None = None
    # Topic modes serve authored rows of the learner's exam tier only; True adds
    # the other tier's rows (REG-CORPUS-04). Ignored by non-topic modes.
    include_other_tier: bool = False
    # interactive_practice only (IPL-a): learn | practise | timed, default practise.
    # Validated server-side; ignored by every other mode.
    presentation_mode: str | None = None


@router.post("/{subject_id}/practice/start", dependencies=[Depends(limit_user("mock.start"))])
def start_subject_practice(
    subject_id: UUID,
    body: StartSubjectPracticeRequest,
    user: dict = Depends(get_current_user),
) -> dict:
    user_id = user.get("id")
    supabase = get_supabase_admin()
    try:
        target = _resolve_target_exam(supabase, user_id)
    except InactiveExamError as exc:
        # Retired/sandbox target exam. Fail closed with a client-correctable
        # 422 rather than starting practice against do-not-use content.
        logger.info(
            "subject practice: refusing inactive exam user=%s exam_id=%s",
            user_id,
            exc.exam_id,
        )
        raise HTTPException(
            status_code=422, detail="target exam is not active"
        ) from exc
    exam_id = target.get("id") if target else None

    # Registry-driven dispatch (GQR-1): the mode must be a wired runtime mode in the
    # server-owned SubjectRuntimePolicy registry, and it routes through the handler
    # registered here — no ``if mode ==`` ladder. The browser submits only the mode;
    # the server still owns exam, prompt, bundle and question selection.
    handler = _LAUNCH_HANDLERS.get(body.mode) if is_wired_mode(body.mode) else None
    if handler is None:
        raise HTTPException(status_code=422, detail=f"unknown practice mode: {body.mode}")
    if (
        handler is _handle_interactive_practice
        and body.presentation_mode is not None
        and body.presentation_mode not in PRESENTATION_MODES
    ):
        raise HTTPException(
            status_code=422,
            detail=f"unknown presentation_mode: {body.presentation_mode!r}",
        )
    # Subject-family gate (checkpost #960): a wired mode must also be wired for THIS
    # subject's family — the browser is never trusted to only send modes the hub
    # offered. e.g. timed_practice is Reasoning-only in v1; posting it to a Quant
    # subject is rejected here, before any handler runs. Fail CLOSED when the path
    # subject cannot be resolved (missing / not in the exam's locked coverage / read
    # failed): a mode must never proceed for an unresolved subject.
    family, subject_known = resolve_subject_family(
        supabase, user_id, exam_id, str(subject_id)
    )
    if not subject_known:
        raise HTTPException(
            status_code=422, detail="subject not found in your exam's practice scope",
        )
    if body.mode not in policy_for_family(family).wired_runtime_modes:
        raise HTTPException(
            status_code=422,
            detail=f"practice mode {body.mode!r} is not available for this subject",
        )
    # PLAN-GATE-1: the objective practice modes need practice quota left to
    # start (questions count when checked or submitted). Writing, current
    # affairs and the calculation gym are not counted.
    if handler in (_handle_topic_pyq, _handle_timed_practice, _handle_interactive_practice):
        plan_limits.require_remaining(user, plan_limits.PRACTICE_Q)
    extra = {"include_other_tier": body.include_other_tier} if handler in _TOPIC_HANDLERS else {}
    if handler is _handle_interactive_practice:
        extra["presentation_mode"] = body.presentation_mode or DEFAULT_PRESENTATION_MODE
    outcome = handler(
        supabase, user_id=user_id, subject_id=str(subject_id),
        topic_id=str(body.topic_id) if body.topic_id else None, exam_id=exam_id, **extra,
    )
    if isinstance(outcome, dict) and outcome.get("route"):  # something actually started
        record_event(supabase, user_id, "practice_started", {"kind": analytics_slug(body.mode)})
    return outcome


def _handle_english_writing(supabase, *, user_id, subject_id, topic_id, exam_id) -> dict:
    session_id = _launch_english(
        supabase, user_id=user_id, subject_id=subject_id, topic_id=topic_id, exam_id=exam_id,
    )
    return {"kind": "english_writing", "route": f"/app/study/practice/english/{session_id}"}


def _handle_topic_pyq(supabase, *, user_id, subject_id, topic_id, exam_id, include_other_tier=False) -> dict:
    attempt_id = _launch_topic_pyq(
        supabase, user_id=user_id, subject_id=subject_id, topic_id=topic_id, exam_id=exam_id,
        include_other_tier=include_other_tier,
    )
    # ``attempt_id`` is additive: the English drills page drives the attempt in
    # place (answer / submit / review) instead of navigating to ``route``.
    return {
        "kind": "pyq_practice",
        "route": f"/app/study/mocks/attempts/{attempt_id}",
        "attempt_id": attempt_id,
    }


def _handle_timed_practice(supabase, *, user_id, subject_id, topic_id, exam_id, include_other_tier=False) -> dict:
    # GQR-R10: identical server-owned topic assembly + scope gate as topic_pyq, plus a
    # server-owned countdown. Lands in the same objective attempt shell (which already
    # renders a timer when the frozen template carries duration_sec).
    attempt_id = _launch_topic_pyq(
        supabase, user_id=user_id, subject_id=subject_id, topic_id=topic_id, exam_id=exam_id,
        seconds_per_question=_TIMED_SECONDS_PER_QUESTION, include_other_tier=include_other_tier,
    )
    return {"kind": "pyq_practice", "route": f"/app/study/mocks/attempts/{attempt_id}"}


def _handle_interactive_practice(
    supabase, *, user_id, subject_id, topic_id, exam_id, include_other_tier=False,
    presentation_mode=DEFAULT_PRESENTATION_MODE,
) -> dict:
    # IPL-1: the topic_pyq assembly and scope gate, unchanged; the attempt also
    # freezes the runtime marker, the presentation mode and per-question
    # stimulus_set_key. Grading, submit, timer and review are untouched — timed
    # only records the value here.
    attempt_id = _launch_topic_pyq(
        supabase, user_id=user_id, subject_id=subject_id, topic_id=topic_id, exam_id=exam_id,
        include_other_tier=include_other_tier, presentation_mode=presentation_mode,
    )
    return {
        "kind": "pyq_practice",
        "route": f"/app/study/mocks/attempts/{attempt_id}",
        "attempt_id": attempt_id,
        "presentation_mode": presentation_mode,
    }


def _handle_weekly_current_affairs(supabase, *, user_id, subject_id, topic_id, exam_id) -> dict:
    # GQR-G5: GA current-affairs is bundle-driven — no topic_id, no PYQ engine. The
    # server resolves the eligible weekly bundle and freezes its still-eligible
    # questions (mock_engine snapshot + §10 provenance envelope) on its OWN tables;
    # the browser only later submits answers. no_bundle / empty_bundle / bundle_degraded
    # are surfaced to the hub as an outcome (no route) rather than a hard error, so the
    # card shows a calm inline note instead of a toast. ``ready``/``reused`` (resume)
    # both navigate into the attempt shell.
    try:
        result = start_weekly_current_affairs_attempt(supabase, user_id=user_id, exam_id=exam_id)
    except ValueError as exc:
        # ONLY the expected completed-cycle state is a calm learner availability outcome.
        # Every other domain ValueError — bundle_set_mismatch, snapshot_answer_mismatch,
        # snapshot_options_mismatch, etc. — signals an authority race or a corrupted
        # freeze; it must stay observable as a 409 conflict, never be masked as a 200
        # "unavailable" success. (LookupError / PermissionError / infra RuntimeError from
        # the service layer propagate unchanged → 404 / 500, also observable.)
        if "already_submitted" in str(exc):
            return {"kind": "current_affairs", "outcome": "already_submitted"}
        # A STRUCTURED code so the hub can tell an integrity/authority conflict apart from
        # an expected empty-pool 409 (which it renders as a calm "no practice" note) and
        # surface it as a real error instead of masking it as availability.
        raise HTTPException(
            status_code=409,
            detail={"code": "ca_integrity_conflict", "message": str(exc)},
        )
    outcome = (result or {}).get("outcome")
    if outcome in ("ready", "reused"):
        attempt_id = result.get("attempt_id")
        return {
            "kind": "current_affairs",
            "outcome": outcome,
            "route": f"/app/study/current-affairs/attempts/{attempt_id}",
        }
    # no_bundle / empty_bundle / bundle_degraded — nothing runnable this cycle.
    return {"kind": "current_affairs", "outcome": outcome or "no_bundle"}


def _handle_calculation_gym(supabase, *, user_id, subject_id, topic_id, exam_id) -> dict:
    try:
        session = create_calc_gym_session(
            supabase,
            user_id=user_id,
            exam_id=exam_id,
            skill=_CALC_GYM_DEFAULT_SKILL,
            question_count=_CALC_GYM_QUESTION_COUNT,
            duration_sec=_CALC_GYM_DURATION_SEC,
        )
    except (ValueError, RuntimeError) as exc:
        logger.exception("calculation gym launch failed user=%s exam=%s", user_id, exam_id)
        raise HTTPException(status_code=500, detail="Could not start Calculation Gym.") from exc
    session_id = session.get("session_id")
    return {
        "kind": "calculation_gym",
        "route": f"/app/study/calculation-gym/sessions/{session_id}",
    }


# Launch-handler dispatch table, keyed by wired runtime mode. Registering a new
# runtime = one entry here + one policy in subject_runtime_policy, not an if-ladder.
_LAUNCH_HANDLERS = {
    MODE_ENGLISH_WRITING: _handle_english_writing,
    MODE_TOPIC_PYQ: _handle_topic_pyq,
    MODE_TIMED_PRACTICE: _handle_timed_practice,
    MODE_WEEKLY_CURRENT_AFFAIRS: _handle_weekly_current_affairs,
    MODE_CALCULATION_GYM: _handle_calculation_gym,
    MODE_INTERACTIVE_PRACTICE: _handle_interactive_practice,
}
# Handlers that launch topic practice and so take ``include_other_tier``.
_TOPIC_HANDLERS = (_handle_topic_pyq, _handle_timed_practice, _handle_interactive_practice)


def _launch_english(supabase, *, user_id, subject_id, topic_id, exam_id):
    prompt_id = resolve_launch_prompt_id(
        supabase, subject_id=subject_id, topic_id=topic_id, exam_id=exam_id, exam_phase_id=None
    )
    if prompt_id is None:
        raise HTTPException(status_code=409, detail="no_eligible_prompt")
    session = create_learning_session(
        supabase, user_id=user_id, prompt_id=prompt_id, study_task_id=None,
        exam_id=exam_id, exam_phase_id=None,
    )
    return session.get("id")


def _launch_topic_pyq(supabase, *, user_id, subject_id, topic_id, exam_id, seconds_per_question=None,
                      include_other_tier=False, presentation_mode=None):
    if not topic_id:
        raise HTTPException(status_code=422, detail="topic_id is required for topic practice")
    if not exam_id:
        raise HTTPException(status_code=409, detail="no target exam resolved for topic practice")
    # Server-owned subject scope: the topic must belong to the PATH subject in the
    # caller's resolved exam. Never trust the browser-supplied topic_id to match
    # the path subject_id — reject a cross-subject topic (e.g. a Quant topic posted
    # to the English subject's launch path).
    if topic_id not in locked_topic_ids_for_subject(
        supabase, user_id, exam_id, subject_id
    ):
        raise HTTPException(status_code=422, detail="topic_id does not belong to this subject")
    try:
        result = start_pyq_practice(
            supabase, user_id=user_id, mode="topic", target_id=topic_id,
            exam_id=exam_id, limit=_PRACTICE_LIMIT,
            seconds_per_question=seconds_per_question,
            include_other_tier=include_other_tier,
            **({"presentation_mode": presentation_mode} if presentation_mode is not None else {}),
        )
    except PracticeInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except RuntimeError:
        logger.exception("subject topic practice failed user=%s topic=%s", user_id, topic_id)
        raise HTTPException(status_code=500, detail="Could not create practice attempt.")
    if result.get("outcome") == "empty_pool":
        raise HTTPException(status_code=409, detail="No verified practice set yet for this topic.")
    return result.get("attempt_id")
