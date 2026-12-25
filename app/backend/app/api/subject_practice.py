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
    PRACTICE-1: optional question_count (10/20/40) and band, and
    scope="subject" (topic_id null) for a whole-section set. ENG-HUB-1:
    scope="topics" (topic_ids) for a set across several topics — an English
    group or alias row — and scope="daily_mix" (English only) for the Daily
    mix recipe.
  * calculation_gym -> create a deterministic frozen Quant fluency session with
    server-owned limits and seed.
Exam context is ALWAYS resolved server-side from the caller's target exam — a
client-supplied exam is never trusted (mirrors the planner launch endpoints).
A backend route under the existing /api/study surface — NOT a new sidebar
destination (no-new-surface rule)."""
from __future__ import annotations

import logging
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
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
from app.study_os.descriptive import has_verified_english_descriptive
from app.study_os.english_daily_mix import build_daily_mix, daily_seed, learner_day
from app.study_os.planner import _resolve_target_exam
from app.study_os.pyq_practice import (
    DEFAULT_PRESENTATION_MODE,
    PRACTICE_BANDS,
    PRESENTATION_MODES,
    PracticeInputError,
    select_subject_practice_rows,
    start_practice_from_rows,
    start_pyq_practice,
    topic_unit_queues,
)
from app.study_os.subject_runtime_policy import (
    FAMILY_ENGLISH,
    MODE_CALCULATION_GYM,
    MODE_ENGLISH_WRITING,
    MODE_INTERACTIVE_PRACTICE,
    MODE_TIMED_PRACTICE,
    MODE_TOPIC_PYQ,
    MODE_WEEKLY_CURRENT_AFFAIRS,
    is_wired_mode,
    policy_for_family,
)
from app.study_os.subjects import (
    locked_topic_ids_for_subject,
    resolve_subject_family,
    subject_practice_availability,
)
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

# PRACTICE-1: the setup sheet's set sizes, and a whole-section set's size when
# the request names none. A topic set with no count keeps _PRACTICE_LIMIT.
QUESTION_COUNTS = (10, 20, 40)
_SECTION_DEFAULT_COUNT = 20
SCOPES = ("topic", "subject", "topics", "daily_mix")
# ENG-HUB-1: the most topic ids one multi-topic set may name (an English group
# holds at most 12; the cap only bounds a hostile request).
_MAX_SET_TOPICS = 60


class StartSubjectPracticeRequest(BaseModel):
    mode: str
    topic_id: UUID | None = None
    # Topic modes serve authored rows of the learner's exam tier only; True adds
    # the other tier's rows (REG-CORPUS-04). Ignored by non-topic modes.
    include_other_tier: bool = False
    # interactive_practice only (IPL-a): learn | practise | timed, default practise.
    # Validated server-side; ignored by every other mode.
    presentation_mode: str | None = None
    # interactive_practice only (PRACTICE-1); any other mode refuses them (422).
    # question_count: 10 | 20 | 40; None keeps today's cap (_PRACTICE_LIMIT).
    # band: foundation | officer | stretch; None is mixed (today's selection).
    # scope: "topic" (default; topic_id required) | "subject" (topic_id null:
    # a set across the subject's practicable topics) | "topics" (topic_ids:
    # a set across those topics, ENG-HUB-1) | "daily_mix" (English only; no
    # topic, count or band: the server owns the recipe).
    question_count: int | None = None
    band: str | None = None
    scope: str | None = None
    topic_ids: list[UUID] | None = None


@router.post("/{subject_id}/practice/start", dependencies=[Depends(limit_user("mock.start"))])
def start_subject_practice(
    subject_id: UUID,
    body: StartSubjectPracticeRequest,
    background: BackgroundTasks,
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
    _validate_set_options(body, interactive=handler is _handle_interactive_practice)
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
    if body.scope == "daily_mix" and family != FAMILY_ENGLISH:
        raise HTTPException(status_code=422, detail="the daily mix is for English only")
    # PLAN-GATE-1: the objective practice modes need practice quota left to
    # start (questions count when checked or submitted). Writing, current
    # affairs and the calculation gym are not counted.
    if handler in (_handle_topic_pyq, _handle_timed_practice, _handle_interactive_practice):
        plan_limits.require_remaining(user, plan_limits.PRACTICE_Q)
    extra = {"include_other_tier": body.include_other_tier} if handler in _TOPIC_HANDLERS else {}
    if handler is _handle_interactive_practice:
        extra["presentation_mode"] = body.presentation_mode or DEFAULT_PRESENTATION_MODE
        extra["question_count"] = body.question_count
        extra["band"] = body.band
        extra["scope"] = body.scope or "topic"
        extra["topic_ids"] = [str(t) for t in body.topic_ids] if body.topic_ids else None
    outcome = handler(
        supabase, user_id=user_id, subject_id=str(subject_id),
        topic_id=str(body.topic_id) if body.topic_id else None, exam_id=exam_id, **extra,
    )
    if isinstance(outcome, dict) and outcome.get("route"):  # something actually started
        # After the response (PERF-1): the learner never waits for analytics.
        background.add_task(
            record_event, supabase, user_id, "practice_started", {"kind": analytics_slug(body.mode)}
        )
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


def _validate_set_options(body: StartSubjectPracticeRequest, *, interactive: bool) -> None:
    """PRACTICE-1: question_count / band / scope belong to interactive_practice
    alone and take only their listed values; topic scope needs a topic, subject
    scope takes none. Every refusal is a 422 before any read."""
    sent = (
        body.question_count is not None or body.band is not None
        or body.scope is not None or body.topic_ids is not None
    )
    if sent and not interactive:
        raise HTTPException(
            status_code=422,
            detail="question_count, band, scope and topic_ids apply only to interactive_practice",
        )
    if body.question_count is not None and body.question_count not in QUESTION_COUNTS:
        raise HTTPException(status_code=422, detail=f"unknown question_count: {body.question_count!r}")
    if body.band is not None and body.band not in PRACTICE_BANDS:
        raise HTTPException(status_code=422, detail=f"unknown band: {body.band!r}")
    if body.scope is not None and body.scope not in SCOPES:
        raise HTTPException(status_code=422, detail=f"unknown scope: {body.scope!r}")
    if body.scope == "subject" and body.topic_id is not None:
        raise HTTPException(status_code=422, detail="a whole-section set takes no topic_id")
    if body.topic_ids is not None and body.scope != "topics":
        raise HTTPException(status_code=422, detail="topic_ids apply only to scope 'topics'")
    if body.scope == "topics":
        if body.topic_id is not None:
            raise HTTPException(status_code=422, detail="a multi-topic set takes topic_ids, not topic_id")
        if not body.topic_ids or len(body.topic_ids) > _MAX_SET_TOPICS:
            raise HTTPException(
                status_code=422, detail=f"a multi-topic set takes 1 to {_MAX_SET_TOPICS} topic_ids",
            )
    if body.scope == "daily_mix" and (
        body.topic_id is not None or body.question_count is not None or body.band is not None
    ):
        raise HTTPException(
            status_code=422, detail="the daily mix takes no topic, question_count or band",
        )


def _handle_interactive_practice(
    supabase, *, user_id, subject_id, topic_id, exam_id, include_other_tier=False,
    presentation_mode=DEFAULT_PRESENTATION_MODE, question_count=None, band=None, scope="topic",
    topic_ids=None,
) -> dict:
    # IPL-1: the topic_pyq assembly and scope gate, unchanged; the attempt also
    # freezes the runtime marker, the presentation mode and per-question
    # stimulus_set_key. Grading, submit, timer and review are untouched — timed
    # only records the value here. PRACTICE-1: question_count caps the set
    # (None keeps _PRACTICE_LIMIT), band filters it (None = mixed), and
    # scope="subject" assembles a whole-section set instead of a topic one.
    if scope == "daily_mix":
        # E4: the Daily mix is always presented in Practise.
        presentation_mode = DEFAULT_PRESENTATION_MODE
        attempt_id = _launch_daily_mix(
            supabase, user_id=user_id, subject_id=subject_id, exam_id=exam_id,
            include_other_tier=include_other_tier,
        )
    elif scope in ("subject", "topics"):
        attempt_id = _launch_subject_set(
            supabase, user_id=user_id, subject_id=subject_id, exam_id=exam_id,
            include_other_tier=include_other_tier, presentation_mode=presentation_mode,
            question_count=question_count, band=band,
            topic_ids=topic_ids if scope == "topics" else None,
        )
    else:
        attempt_id = _launch_topic_pyq(
            supabase, user_id=user_id, subject_id=subject_id, topic_id=topic_id, exam_id=exam_id,
            include_other_tier=include_other_tier, presentation_mode=presentation_mode,
            limit=question_count or _PRACTICE_LIMIT, band=band,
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
                      include_other_tier=False, presentation_mode=None, limit=_PRACTICE_LIMIT, band=None):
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
            exam_id=exam_id, limit=limit,
            seconds_per_question=seconds_per_question,
            include_other_tier=include_other_tier,
            **({"presentation_mode": presentation_mode} if presentation_mode is not None else {}),
            **({"band": band} if band is not None else {}),
        )
    except PracticeInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except RuntimeError:
        logger.exception("subject topic practice failed user=%s topic=%s", user_id, topic_id)
        raise HTTPException(status_code=500, detail="Could not create practice attempt.")
    if result.get("outcome") == "empty_pool":
        raise HTTPException(status_code=409, detail="No verified practice set yet for this topic.")
    return result.get("attempt_id")


def _launch_subject_set(supabase, *, user_id, subject_id, exam_id, include_other_tier,
                        presentation_mode, question_count, band, topic_ids=None):
    """A whole-section set (PRACTICE-1): rows spread across the subject's
    practicable topics, weakest first, from the slices the readiness probe
    judged (for a band, only topics that can serve it). Frozen as an
    interactive attempt through the TRAP-1 explicit-rows path, labelled
    ``subject`` with the subject as its target.

    ENG-HUB-1: with ``topic_ids`` (scope "topics") the set is narrowed to
    those topics — an English group or alias row. Every id must be in the
    subject's locked coverage (else 422); the ones that are not practicable
    are dropped, exactly as the section set drops them. Labelled
    ``topic_set``."""
    if not exam_id:
        raise HTTPException(status_code=409, detail="no target exam resolved for topic practice")
    avail = subject_practice_availability(supabase, user_id, exam_id, subject_id)
    if not avail:
        raise HTTPException(status_code=422, detail="subject not found in your exam's practice scope")
    wanted = None
    if topic_ids is not None:
        locked = {t["topic_id"] for t in avail["topics"]}
        if any(t not in locked for t in topic_ids):
            raise HTTPException(status_code=422, detail="topic_ids do not all belong to this subject")
        wanted = set(topic_ids)
    banded = {t["topic_id"] for t in avail["topics"] if band in t["bands"]} if band else None
    chosen = [
        t for t in avail["order"]
        if (banded is None or t in banded) and (wanted is None or t in wanted)
    ]
    if not chosen:
        raise HTTPException(status_code=409, detail="No verified practice set yet for this section.")
    try:
        rows = select_subject_practice_rows(
            supabase, exam_id=exam_id, topic_ids=chosen,
            limit=question_count or _SECTION_DEFAULT_COUNT,
            include_other_tier=include_other_tier, band=band,
        )
        result = start_practice_from_rows(
            supabase, user_id=user_id, rows=rows, exam_id=exam_id,
            practice_mode="subject" if wanted is None else "topic_set", target_id=subject_id,
            presentation_mode=presentation_mode,
        )
    except PracticeInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except RuntimeError:
        logger.exception("subject section practice failed user=%s subject=%s", user_id, subject_id)
        raise HTTPException(status_code=500, detail="Could not create practice attempt.")
    if result.get("outcome") == "empty_pool":
        raise HTTPException(status_code=409, detail="No verified practice set yet for this section.")
    return result.get("attempt_id")


def _launch_daily_mix(supabase, *, user_id, subject_id, exam_id, include_other_tier):
    """The English Daily mix (ENG-HUB-1 E4): ten questions in the recipe of
    :mod:`app.study_os.english_daily_mix`, over the subject's practicable
    topics (PRACTICE-1 availability), seeded by the user and the learner's
    day. Frozen as an interactive Practise attempt labelled ``daily_mix``."""
    if not exam_id:
        raise HTTPException(status_code=409, detail="no target exam resolved for topic practice")
    avail = subject_practice_availability(supabase, user_id, exam_id, subject_id)
    if not avail:
        raise HTTPException(status_code=422, detail="subject not found in your exam's practice scope")
    if not avail["order"]:
        raise HTTPException(status_code=409, detail="No verified practice set yet for the daily mix.")
    try:
        mix = build_daily_mix(
            order=avail["order"],
            load_units=lambda ids: topic_unit_queues(
                supabase, exam_id=exam_id, topic_ids=ids, include_other_tier=include_other_tier,
            ),
            seed=daily_seed(str(user_id), learner_day()),
        )
        result = start_practice_from_rows(
            supabase, user_id=user_id, rows=mix["rows"], exam_id=exam_id,
            practice_mode="daily_mix", target_id=subject_id,
            presentation_mode=DEFAULT_PRESENTATION_MODE,
        )
    except PracticeInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except RuntimeError:
        logger.exception("daily mix failed user=%s subject=%s", user_id, subject_id)
        raise HTTPException(status_code=500, detail="Could not create practice attempt.")
    if result.get("outcome") == "empty_pool":
        raise HTTPException(status_code=409, detail="No verified practice set yet for the daily mix.")
    logger.info("daily mix user=%s slices=%s", user_id, mix["slices"])
    return result.get("attempt_id")


@router.get("/{subject_id}/practice/topics")
def subject_practice_topics(
    subject_id: UUID,
    user: dict = Depends(get_current_user),
) -> dict:
    """Which of a subject's topics start practice, and at which difficulty
    bands (PRACTICE-1 L4). Batched over the subject's topics in one readiness
    probe (PERF-SUBJ-1 cache); never question counts. ``suggested``: up to
    three practicable topics, weakest first. 404 for a subject outside the
    caller's scoped coverage, 422 for an inactive target exam. For an English
    subject, ``answer_writing`` says whether the exam has verified descriptive
    English questions (ENG-HUB-1; a presence flag, never a count)."""
    user_id = user.get("id")
    supabase = get_supabase_admin()
    try:
        target = _resolve_target_exam(supabase, user_id)
    except InactiveExamError as exc:
        raise HTTPException(status_code=422, detail="target exam is not active") from exc
    exam_id = target.get("id") if target else None
    avail = subject_practice_availability(supabase, user_id, exam_id, str(subject_id))
    if avail is None:
        raise HTTPException(status_code=404, detail="Subject not found in your practice scope.")
    out = {
        "subject_id": str(subject_id),
        "topics": avail["topics"],
        "section": avail["section"],
        "suggested": avail["suggested"],
    }
    # ENG-HUB-1 (E5): the English tab's Writing section shows Answer writing
    # only when the exam has verified descriptive English questions — a cached
    # presence check, never a count. Other subjects carry no such key.
    family, _ = resolve_subject_family(supabase, user_id, exam_id, str(subject_id))
    if family == FAMILY_ENGLISH:
        out["answer_writing"] = has_verified_english_descriptive(supabase, exam_id)
    return out
