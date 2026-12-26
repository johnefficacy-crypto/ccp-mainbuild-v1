"""English Writing Practice — deterministic runtime API (EWP-2).

Practice-runtime endpoints under ``/api/study/practice/english``. Stage-1
(deterministic) evaluation runs synchronously here; the async language/rubric
worker is EWP-2B. These endpoints never create mock attempts (§2) and never
write live mastery (§10 — shadow only, gated).

DB-touching handlers use the service-role client and scope every read/write to
``user.id``; the schema's RLS is a defence-in-depth backstop, not the primary
authorization here.
"""
from __future__ import annotations

import logging
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.analytics.events import record as record_event
from app.core.rate_limit import limit_user
from app.core.auth import get_current_user
from app.db.supabase_client import get_supabase_admin
from app.db.utils import maybe_single
from app.study_os.writing_practice import applicability
from app.study_os.writing_practice import coverage_checker
from app.study_os.writing_practice import learner_text
from app.study_os.writing_practice import deterministic as det
from app.study_os.writing_practice import session_state as st
from app.study_os.writing_practice.constraints import validate_unit_constraints
from app.study_os.writing_practice.content_hash import compute_content_hash
from app.study_os.writing_practice.subject_launch import pick_least_recent

logger = logging.getLogger("career_copilot.api.writing_practice")

router = APIRouter(prefix="/study/practice/english", tags=["writing-practice"])

# EWP-SP3 planner-launch endpoint. A backend route under the existing /api/study
# surface — NOT a new top-level/sidebar destination (respects the serial-delivery
# routing lock; no AdminShell/adminRoutes/nav changes).
tasks_router = APIRouter(prefix="/study/tasks", tags=["writing-practice"])

# Runtime-ready exercise-type allowlist. This is a MIRROR of the server-owned
# SQL function ``cms_writing_runtime_ready_types()`` (migration 224). At runtime
# the DB function is authoritative (``_runtime_ready_types``); the mirror is only
# a fail-safe fallback. ``test_writing_launch_endpoint.py`` asserts the mirror
# stays in parity with the migration's ARRAY definition so the two never drift.
RUNTIME_READY_EXERCISE_TYPES: tuple[str, ...] = ("sentence_construction",)

# Terminal writing-session statuses (see migration 205 CHECK). Any other status
# is a live/in-progress session for idempotent re-launch.
_TERMINAL_SESSION_STATUSES = frozenset({st.SESSION_COMPLETED, st.SESSION_ABANDONED})


# --- request models -------------------------------------------------------

class CreateSessionRequest(BaseModel):
    prompt_id: UUID
    study_task_id: UUID | None = None
    mode: str = Field(default="learning", pattern="^(learning|exam)$")


class LearnerTextLaunchRequest(BaseModel):
    # The learner's text is NEVER sent here: it is prefilled client-side and
    # submitted through the normal unit-submit path.
    exercise_type: str = Field(default="sentence_construction", max_length=64)


class SubmitUnitRequest(BaseModel):
    answer_text: str
    client_word_count: int | None = None
    # Mandatory version CAS token: the version number the caller expects to
    # create (1 for a unit's first submission). Rejects stale/duplicate submits.
    version_number: int = Field(ge=1)


class ReopenUnitRequest(BaseModel):
    expected_latest_version_id: UUID
    reason: str | None = None


# --- helpers --------------------------------------------------------------


def _owned_session(supabase: Any, session_id: str, user_id: str) -> dict:
    row = maybe_single(
        supabase.table("writing_sessions")
        .select("*")
        .eq("id", session_id)
        .eq("user_id", user_id)
        .maybe_single()
    )
    if not row:
        raise HTTPException(status_code=404, detail="writing session not found")
    return row


def _session_prompt(supabase: Any, session: dict) -> dict | None:
    """The prompt view for a session, projected from the IMMUTABLE per-session
    snapshot (migration 221) — never the live writing_prompts row, so a later
    prompt edit cannot retro-change an in-flight or historical session."""
    snap = session.get("prompt_snapshot")
    prompt_id = session.get("prompt_id")
    if not snap or not prompt_id:
        return None
    return {
        "id": prompt_id,
        "exercise_type": snap.get("exercise_type"),
        "prompt_text": snap.get("prompt_text"),
        "source_text": snap.get("source_text"),
        "required_words": snap.get("required_words") or [],
        "required_sentence_count": snap.get("required_sentence_count"),
        "difficulty_level": snap.get("difficulty_level"),
        "min_words": snap.get("min_words"),
        "max_words": snap.get("max_words"),
    }


def _resume_unit_state(supabase: Any, session: dict, unit_ids: list[str]) -> dict[str, dict]:
    """Per-unit resume state: latest version + latest evaluation.

    Returns ``{unit_id: {"latest_version": {...}|None, "previous_version": {...}|None,
    "latest_evaluation": {...}|None}}``.
    Feedback-bearing evaluation fields (``language_result``, ``dimension_scores``)
    are included only when feedback is released for the session (§13 rule 13 —
    learning mode is always released; exam mode gates on ``feedback_released_at``).
    The evaluation id + statuses are always present so the client can poll.
    """
    out: dict[str, dict] = {
        uid: {"latest_version": None, "previous_version": None, "latest_evaluation": None}
        for uid in unit_ids
    }
    if not unit_ids:
        return out

    versions = (
        supabase.table("writing_unit_versions")
        .select("id,unit_id,version_number,answer_text,server_word_count")
        .in_("unit_id", unit_ids)
        .order("version_number", desc=True)
        .execute()
    ).data or []
    # First row per unit is its latest version (query is version_number desc);
    # the second row (if any) is the version immediately before it. The prior
    # version powers the accepted before->after diff on a resumed ready/completed
    # unit (EWP-3) — it is the aspirant's own submission, so it is NOT feedback-gated.
    latest_by_unit: dict[str, dict] = {}
    previous_by_unit: dict[str, dict] = {}
    for v in versions:
        uid = v["unit_id"]
        if uid not in latest_by_unit:
            latest_by_unit[uid] = v
        elif uid not in previous_by_unit:
            previous_by_unit[uid] = v

    released = _feedback_released(session)
    version_ids = [v["id"] for v in latest_by_unit.values()]
    evals_by_version: dict[str, dict] = {}
    if version_ids:
        evals = (
            supabase.table("writing_evaluations")
            .select(
                "id,unit_version_id,evaluation_revision,overall_status,"
                "deterministic_status,language_status,language_result,dimension_scores"
            )
            .in_("unit_version_id", version_ids)
            .order("evaluation_revision", desc=True)
            .execute()
        ).data or []
        for e in evals:
            evals_by_version.setdefault(e["unit_version_id"], e)

    for uid in unit_ids:
        latest = latest_by_unit.get(uid)
        if not latest:
            continue
        out[uid]["latest_version"] = {
            "id": latest["id"],
            "version_number": latest["version_number"],
            "answer_text": latest["answer_text"],
            "server_word_count": latest.get("server_word_count"),
        }
        prev = previous_by_unit.get(uid)
        if prev:
            out[uid]["previous_version"] = {
                "id": prev["id"],
                "version_number": prev["version_number"],
                "answer_text": prev["answer_text"],
            }
        ev = evals_by_version.get(latest["id"])
        if ev:
            projected = {
                "id": ev["id"],
                "overall_status": ev.get("overall_status"),
                "deterministic_status": ev.get("deterministic_status"),
                "language_status": ev.get("language_status"),
            }
            if released:
                projected["language_result"] = ev.get("language_result")
                projected["dimension_scores"] = ev.get("dimension_scores")
            out[uid]["latest_evaluation"] = projected
    return out


def _session_payload(supabase: Any, session: dict) -> dict:
    units = (
        supabase.table("writing_session_units")
        .select("id,unit_number,status,practice_microtopic_id,unit_constraints")
        .eq("session_id", session["id"])
        .order("unit_number")
        .execute()
    ).data or []
    resume = _resume_unit_state(supabase, session, [u["id"] for u in units])
    for u in units:
        state = resume.get(u["id"], {})
        u["latest_version"] = state.get("latest_version")
        u["previous_version"] = state.get("previous_version")
        u["latest_evaluation"] = state.get("latest_evaluation")
    return {
        "session": session,
        "prompt": _session_prompt(supabase, session),
        "units": units,
        "feedback_released": _feedback_released(session),
    }


# --- endpoints ------------------------------------------------------------

def _owned_task(supabase: Any, user_id: str, study_task_id: str) -> dict:
    """The caller-owned ``study_tasks`` row, or 404.

    The task is the SOLE authoritative source of exam context for applicability
    enforcement (§17 content-scoping): study_tasks carry the exam_id /
    exam_phase_id the task was scheduled under (migration 034), plus the
    subject/topic scope used to derive candidate prompts. A client-supplied exam
    is NEVER trusted — everything downstream reads the pinned columns here.
    """
    task = maybe_single(
        supabase.table("study_tasks")
        .select("id,user_id,exam_id,exam_phase_id,subject_id,topic_id,launch_context")
        .eq("id", str(study_task_id))
        .maybe_single()
    )
    if not task or task.get("user_id") != user_id:
        raise HTTPException(status_code=404, detail="study task not found")
    return task


def _create_learning_session(
    supabase: Any,
    *,
    user_id: str,
    prompt_id: str,
    study_task_id: str | None,
    exam_id: str | None,
    exam_phase_id: str | None,
) -> dict:
    """Shared session-creation path — the SINGLE place a writing session is born.

    Both ``POST /sessions`` (browser-supplied prompt) and the planner launch
    endpoint (server-resolved prompt) funnel through here so the verified/active
    gate, the DEFAULT-DENY applicability re-check, and the atomic snapshot-taking
    create RPC (migrations 214/221/222) always run — no bypass path exists.
    Returns the raw session row from the RPC.
    """
    prompt = maybe_single(
        supabase.table("writing_prompts")
        .select("*")
        .eq("id", str(prompt_id))
        .eq("reviewer_status", "verified")
        .eq("is_active", True)
        .maybe_single()
    )
    if not prompt:
        raise HTTPException(status_code=404, detail="prompt not found or not verified/active")

    # DEFAULT-DENY applicability (migration 214): the prompt must have an ACTIVE
    # matching target for the authoritative exam context — otherwise it is not
    # launchable, regardless of its verified/active content state. With no task
    # (hence no exam context) only an explicit active GLOBAL target passes; a
    # scoped prompt is denied fail-closed. This is the SOLE launch authority now
    # that migration 214 removed the exam-scope columns from writing_prompts and
    # the raw public-read policy is being locked down (migration 218).
    if not applicability.is_prompt_applicable(
        supabase, str(prompt_id), exam_id=exam_id, exam_phase_id=exam_phase_id
    ):
        raise HTTPException(
            status_code=403,
            detail="prompt is not applicable for this exam context",
        )

    constraints = validate_unit_constraints({"schema_version": 1})
    # Atomic: session + all units in one transaction (§8.0). Learning-mode
    # feedback is immediate.
    return (
        supabase.rpc("ewp_create_writing_session", {
            "p_user": user_id,
            "p_prompt": str(prompt_id),
            "p_study_task": str(study_task_id) if study_task_id else None,
            "p_mode": "learning",
            "p_projection_revision": _current_projection_revision(),
            "p_policy": "immediate",
            "p_delay": None,
            "p_unit_count": prompt.get("required_sentence_count") or 1,
            "p_microtopic": prompt.get("microtopic_id"),
            "p_constraints": constraints,
        }).execute()
    ).data


# Public alias for the single session-birth path. Reused by the subject-practice
# orchestrator (app.api.subject_practice) so subject launches funnel through the
# same verified/active + DEFAULT-DENY applicability gate. Do not add a second
# session-creation path.
create_learning_session = _create_learning_session


@router.post("/sessions", dependencies=[Depends(limit_user("mock.start"))])
def create_session(body: CreateSessionRequest, user: dict = Depends(get_current_user)) -> dict:
    user_id = user.get("id")
    # EWP-2 ships learning mode only; the exam-session runtime (§9.2/§9.3 —
    # answer locking, blank versions, feedback release) is a later slice.
    if body.mode != "learning":
        raise HTTPException(status_code=400, detail="exam mode is not available in EWP-2")

    supabase = get_supabase_admin()
    # A supplied study_task must belong to the caller (launch-identity check) and
    # is the authoritative exam-context source; no task => no exam context
    # (fail-closed, only an explicit active global target can pass downstream).
    exam_id: str | None = None
    exam_phase_id: str | None = None
    if body.study_task_id is not None:
        task = _owned_task(supabase, user_id, str(body.study_task_id))
        exam_id = task.get("exam_id")
        exam_phase_id = task.get("exam_phase_id")

    session = _create_learning_session(
        supabase,
        user_id=user_id,
        prompt_id=str(body.prompt_id),
        study_task_id=str(body.study_task_id) if body.study_task_id else None,
        exam_id=exam_id,
        exam_phase_id=exam_phase_id,
    )
    return _session_payload(supabase, session)


# --- planner task -> writing-session launch (EWP-SP3) ----------------------

def _launch_response(session_id: Any) -> dict:
    return {
        "session_id": str(session_id),
        "practice_route": f"/app/study/practice/english/{session_id}",
    }


def _runtime_ready_types(supabase: Any) -> list[str]:
    """The server-owned runtime-ready exercise-type allowlist.

    The DB function ``cms_writing_runtime_ready_types()`` (migration 224) is
    authoritative; ``RUNTIME_READY_EXERCISE_TYPES`` is only a fail-safe fallback
    kept in parity by test. Reading the allowlist from the DB means a future
    migration widening the runtime-ready set needs no code change here.
    """
    try:
        data = (supabase.rpc("cms_writing_runtime_ready_types", {}).execute()).data
    except Exception:  # noqa: BLE001 — fall back to the mirrored constant
        data = None
    if isinstance(data, (list, tuple)) and data and all(isinstance(x, str) for x in data):
        return [str(x) for x in data]
    return list(RUNTIME_READY_EXERCISE_TYPES)


def _english_subject_id(supabase: Any, task: dict) -> str | None:
    """The canonical English-language subject id (writing content is subject-scoped).

    Resolved from the ``english-language`` subject slug (migration 205 seed);
    falls back to the task's own ``subject_id`` if the slug can't be resolved.
    """
    row = maybe_single(
        supabase.table("subjects").select("id").eq("slug", "english-language")
        .maybe_single()
    )
    if row and row.get("id"):
        return str(row["id"])
    return task.get("subject_id")


def _select_launch_prompt(
    supabase: Any, task: dict, *, exam_id: str | None, exam_phase_id: str | None,
    user_id: str | None = None,
) -> str | None:
    """Deterministically select ONE launchable prompt for a task, or None.

    Candidate set = verified + active + English-subject writing prompts, narrowed
    to the task's topic scope (when the task pins a ``topic_id``). Candidates then
    pass BOTH gates (defense in depth): the runtime-readiness allowlist AND the
    DEFAULT-DENY applicability resolver for the task's pinned exam context. From
    the surviving set the learner's least-recently started prompt is chosen
    (``subject_launch.pick_least_recent``: never-started first, then oldest, ties
    to the smallest id), so successive tasks rotate through every live prompt.
    Re-launching the SAME task stays stable: ``launch_writing`` reuses the task's
    live session before ever calling this. NO arbitrary fallback: an empty
    surviving set returns None.
    """
    query = (
        supabase.table("writing_prompts")
        .select("id,exercise_type,subject_id,topic_id,metadata")
        .eq("reviewer_status", "verified")
        .eq("is_active", True)
    )
    subject_id = _english_subject_id(supabase, task)
    if subject_id:
        query = query.eq("subject_id", subject_id)
    if task.get("topic_id"):
        query = query.eq("topic_id", task["topic_id"])
    # EWP-SW-3: learner-text system prompts are launched only from the Essay
    # Builder link; a planner task must never land on one.
    rows = [r for r in (query.execute().data or []) if not learner_text.is_learner_text(r)]

    ready_types = set(_runtime_ready_types(supabase))
    # Honor the task's pinned exercise type when present: a planner-generated task
    # stamps ``launch_context.exercise_type`` (e.g. sentence_construction), and the
    # launched prompt's type MUST match the stamped type — otherwise, once the
    # runtime-ready allowlist widens, a topic carrying both a sentence and a (newly
    # ready) vocabulary prompt could launch the vocabulary prompt for a task the
    # learner sees as "sentence practice". No pin (legacy/None) preserves prior
    # behaviour: any runtime-ready type is eligible.
    launch_context = task.get("launch_context")
    pinned_type = (
        launch_context.get("exercise_type") if isinstance(launch_context, dict) else None
    )
    ready_ids = [
        str(r["id"])
        for r in rows
        if r.get("exercise_type") in ready_types
        and (pinned_type is None or r.get("exercise_type") == pinned_type)
    ]
    if not ready_ids:
        return None

    eligible = applicability.resolve_applicable_prompt_ids(
        supabase, ready_ids, exam_id=exam_id, exam_phase_id=exam_phase_id
    )
    surviving = [pid for pid in ready_ids if pid in eligible]
    if not surviving:
        return None
    return pick_least_recent(supabase, surviving, user_id=user_id)


def _mark_task_started(supabase: Any, study_task_id: str, user_id: str) -> None:
    """Move a launched planner task off ``status='planned'`` -> ``in_progress``.

    Once a launch creates (or reuses) a ``writing_sessions`` row, that row's
    ``study_task_id`` FK references this task with **NO ACTION** on delete
    (migration 205 — unlike the PYQ/mock backlink's ``ON DELETE SET NULL``). Plan
    regeneration's `_persist` deletes today's ``status='planned'`` tasks, so a
    launched task left ``planned`` would make that delete fail on the FK and abort
    regeneration for the whole user. Transitioning it to ``in_progress`` takes it
    out of the delete set (and marks it as an existing/open writing task for the
    planner's dedup). Guarded to the ``planned -> in_progress`` edge only so a
    terminal/other status is never clobbered. Best-effort: a failure here must not
    fail the launch, but is logged.
    """
    try:
        (
            supabase.table("study_tasks")
            .update({"status": "in_progress"})
            .eq("id", study_task_id)
            .eq("user_id", user_id)
            .eq("status", "planned")
            .execute()
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("failed to mark launched writing task in_progress: %s", exc)


@tasks_router.post("/{study_task_id}/launch-writing", dependencies=[Depends(limit_user("mock.start"))])
def launch_writing(study_task_id: UUID, user: dict = Depends(get_current_user)) -> dict:
    """Server-owned planner task -> writing-session launch (EWP-SP3).

    The browser never picks a ``prompt_id``: the server verifies task ownership,
    reads the pinned exam context, resolves + gates candidate prompts, selects one
    deterministically, and creates the session through the shared enforcement path.
    Idempotent — a task with a live (non-terminal) writing session re-launches
    into it rather than spawning a duplicate.
    """
    supabase = get_supabase_admin()
    user_id = user.get("id")
    task = _owned_task(supabase, user_id, str(study_task_id))
    exam_id = task.get("exam_id")
    exam_phase_id = task.get("exam_phase_id")

    # Idempotency: reuse an existing non-terminal session for this task
    # (writing_sessions.study_task_id, migration 205). Deterministic pick of the
    # smallest id keeps re-launch stable if more than one somehow exists.
    existing = (
        supabase.table("writing_sessions")
        .select("id,status")
        .eq("study_task_id", str(study_task_id))
        .eq("user_id", user_id)
        .execute()
    ).data or []
    live = [s for s in existing if s.get("status") not in _TERMINAL_SESSION_STATUSES]
    if live:
        chosen = min(live, key=lambda s: str(s.get("id")))
        _mark_task_started(supabase, str(study_task_id), user_id)
        return _launch_response(chosen.get("id"))

    prompt_id = _select_launch_prompt(
        supabase, task, exam_id=exam_id, exam_phase_id=exam_phase_id, user_id=user_id
    )
    if prompt_id is None:
        # No verified+active+applicable+runtime-ready prompt for this task's
        # scope. Fail loudly — never fall back to an arbitrary prompt.
        raise HTTPException(status_code=409, detail="no_eligible_prompt")

    session = _create_learning_session(
        supabase,
        user_id=user_id,
        prompt_id=prompt_id,
        study_task_id=str(study_task_id),
        exam_id=exam_id,
        exam_phase_id=exam_phase_id,
    )
    _mark_task_started(supabase, str(study_task_id), user_id)
    return _launch_response(session.get("id"))


@router.post("/learner-text/launch", dependencies=[Depends(limit_user("mock.start"))])
def launch_learner_text(
    body: LearnerTextLaunchRequest, user: dict = Depends(get_current_user)
) -> dict:
    """Start a learning session on the learner-text system prompt (EWP-SW-3).

    The browser never picks a ``prompt_id``: the server resolves the verified,
    active, globally-targeted ``metadata.source='learner_text'`` prompt for the
    exercise type (``learner_text.resolve_learner_text_prompt_id``) and creates
    the session through the single birth path. No study task, so no exam
    context: only the global target can pass (DEFAULT-DENY). Every call starts a
    fresh session — the learner brings new text each time.

    409 ``no_learner_text_prompt`` until an operator verifies and activates the
    prompt in Content Studio; that is an expected state, not an error.
    """
    supabase = get_supabase_admin()
    prompt_id = learner_text.resolve_learner_text_prompt_id(supabase, body.exercise_type)
    if prompt_id is None:
        raise HTTPException(status_code=409, detail="no_learner_text_prompt")
    session = _create_learning_session(
        supabase,
        user_id=user.get("id"),
        prompt_id=prompt_id,
        study_task_id=None,
        exam_id=None,
        exam_phase_id=None,
    )
    return _launch_response(session.get("id"))


@router.get("/sessions/{session_id}")
def get_session(session_id: UUID, user: dict = Depends(get_current_user)) -> dict:
    supabase = get_supabase_admin()
    session = _owned_session(supabase, str(session_id), user.get("id"))
    return _session_payload(supabase, session)


@router.post("/sessions/{session_id}/units/{unit_number}/submit", dependencies=[Depends(limit_user("mock.answer"))])
def submit_unit(
    session_id: UUID, unit_number: int, body: SubmitUnitRequest,
    user: dict = Depends(get_current_user),
) -> dict:
    supabase = get_supabase_admin()
    session = _owned_session(supabase, str(session_id), user.get("id"))
    if session["status"] in (st.SESSION_COMPLETED, st.SESSION_ABANDONED):
        raise HTTPException(status_code=409, detail="session is not open for submission")

    unit = maybe_single(
        supabase.table("writing_session_units")
        .select("*")
        .eq("session_id", str(session_id))
        .eq("unit_number", unit_number)
        .maybe_single()
    )
    if not unit:
        raise HTTPException(status_code=404, detail="unit not found")

    # Read from the session's IMMUTABLE prompt snapshot (migration 221), not the
    # live writing_prompts row — a prompt edit after session creation must not
    # change word-limit/required-word validation for an already-created session.
    snap = session.get("prompt_snapshot") or {}
    required_words = snap.get("required_words") or []
    constraints = unit.get("unit_constraints") or {}

    # Per-unit bounds override prompt-level bounds when present (§4.4a).
    min_words = constraints.get("min_words", snap.get("min_words"))
    max_words = constraints.get("max_words", snap.get("max_words"))

    # Deterministic Stage-1 (pure) — computed before the atomic write.
    siblings = _sibling_latest_texts(supabase, str(session_id), exclude_unit_id=unit["id"])
    result = det.evaluate_unit(
        body.answer_text,
        min_words=min_words,
        max_words=max_words,
        required_words=constraints.get("hint_words"),
        other_unit_texts=siblings,
    )

    # Atomic submit: locks (session -> all units ascending), version CAS,
    # version + evaluation + job insert, unit transition — one transaction (§8.0).
    try:
        submit = (
            supabase.rpc("ewp_submit_writing_unit", {
                "p_user": user.get("id"),
                "p_session": str(session_id),
                "p_unit_number": unit_number,
                "p_answer": body.answer_text,
                "p_client_wc": body.client_word_count,
                "p_server_wc": result.server_word_count,
                "p_content_hash": compute_content_hash(body.answer_text),
                "p_expected_version": body.version_number,
                "p_det_result": result.to_dict(),
                "p_det_version": result.evaluator_version,
            }).execute()
        ).data
    except Exception as exc:  # PostgREST surfaces the RAISE message
        raise _rpc_error(exc)
    record_event(supabase, user.get("id"), "answer_submitted", {"kind": "writing"})

    # The submission (version + evaluation + job + unit transition) has already
    # committed atomically AND rolled the session up in-transaction inside the
    # RPC, so session status is already consistent here. Writing the authoritative
    # coverage row + re-finalizing under the completion gate (§4.7a, §8.0) is a
    # best-effort REFRESH: both are idempotent and pinned to the version_set_hash,
    # so a failure here is recomputed on the next submit/finalize/read. It must
    # NOT surface as an error — that would leave the client unable to resubmit an
    # already-committed version (duplicate submit is rejected by design).
    coverage: dict | None = None
    try:
        coverage = coverage_checker.run_coverage_check(supabase, str(session_id), required_words)
        supabase.rpc("ewp_finalize_writing_session", {
            "p_user": user.get("id"),
            "p_session": str(session_id),
        }).execute()
    except Exception:  # noqa: BLE001 — submission is durable; refresh is retryable
        logger.warning(
            "post-submit coverage/finalize refresh failed for session %s (submission committed; "
            "status already rolled up in-transaction, refresh is idempotent)",
            session_id, exc_info=True,
        )
    return {
        "evaluation": (submit or {}).get("evaluation"),
        "version_number": (submit or {}).get("version_number"),
        "deterministic_result": result.to_dict(),
        "coverage": coverage,
        "coverage_refresh_deferred": coverage is None,
    }


@router.post("/sessions/{session_id}/units/{unit_id}/reopen", dependencies=[Depends(limit_user("mock.answer"))])
def reopen_unit(
    session_id: UUID, unit_id: UUID, body: ReopenUnitRequest,
    user: dict = Depends(get_current_user),
) -> dict:
    supabase = get_supabase_admin()
    # Atomic: locks session + all units, validates learning-mode/status/ready +
    # optimistic latest-version, transitions ready -> draft (§7.3, §8.0).
    try:
        out = (
            supabase.rpc("ewp_reopen_writing_unit", {
                "p_user": user.get("id"),
                "p_session": str(session_id),
                "p_unit": str(unit_id),
                "p_expected_latest_version": str(body.expected_latest_version_id),
            }).execute()
        ).data
    except Exception as exc:
        raise _rpc_error(exc)

    # Reopen rolls the session up in the same transaction (ready -> draft ->
    # rollup, §8.0), so no separate finalize call is needed here.
    return out or {"unit_id": str(unit_id), "status": st.UNIT_DRAFT}


def _feedback_released(session: dict) -> bool:
    """Whether feedback is visible for a session (learning=always; exam=gated)."""
    if session.get("mode") == "learning":
        return True
    released = session.get("feedback_released_at")
    if not released:
        return False
    from datetime import datetime, timezone

    try:
        ts = datetime.fromisoformat(str(released).replace("Z", "+00:00"))
    except ValueError:
        return False
    return ts <= datetime.now(timezone.utc)


@router.get("/sessions/{session_id}/evaluations/{evaluation_id}")
def get_evaluation(
    session_id: UUID, evaluation_id: UUID, user: dict = Depends(get_current_user),
) -> dict:
    supabase = get_supabase_admin()
    session = _owned_session(supabase, str(session_id), user.get("id"))

    # Prove the evaluation belongs to THIS owned session: evaluation -> version
    # -> unit -> session. A globally-fetched evaluation is not sufficient.
    evaluation = maybe_single(
        supabase.table("writing_evaluations").select("*").eq("id", str(evaluation_id)).maybe_single()
    )
    if not evaluation:
        raise HTTPException(status_code=404, detail="evaluation not found")
    version = maybe_single(
        supabase.table("writing_unit_versions").select("unit_id")
        .eq("id", evaluation["unit_version_id"]).maybe_single()
    )
    unit = version and maybe_single(
        supabase.table("writing_session_units").select("session_id")
        .eq("id", version["unit_id"]).maybe_single()
    )
    if not unit or unit["session_id"] != str(session_id):
        raise HTTPException(status_code=404, detail="evaluation not found")

    # Exam-mode feedback is gated on release; before release, hide the body.
    if not _feedback_released(session):
        raise HTTPException(status_code=409, detail="feedback not yet released")
    return {"evaluation": evaluation}


def _error_lab_rows(supabase: Any, user_id: str) -> list[dict]:
    """Current-state Error Lab issue rows for the caller, from the SQL read model.

    Delegates the whole session -> unit -> version -> evaluation -> issue walk,
    the effective-review-decision fold (§4.10a), the reclassification remap, and
    the canonical-topic join to ``public.ewp_error_lab`` (migration 213) in a
    SINGLE owner-scoped round-trip — no progressive ``IN (...)`` fan-out. The RPC
    already returns only owner-scoped, feedback-released, ``affects_current_state``
    issues with effective invalidation excluded and effective reclassification
    applied (corrected issue_type + remapped active canonical microtopic), each
    joined to its microtopic name/slug. Read-only; no pending/rejected/stale/
    invalidated leakage.
    """
    if not user_id:
        return []
    rows = (supabase.rpc("ewp_error_lab", {"p_user": user_id}).execute()).data or []
    return rows


@router.get("/error-summary")
def error_summary(user: dict = Depends(get_current_user)) -> dict:
    """Recurring writing issues for the CALLER, grouped by microtopic.

    Counts the caller's current-state issues from the ``ewp_error_lab`` read
    model (owner-scoped, feedback-released, `affects_current_state=true`,
    effective-invalidation aware and reclassification-remapped — §4.8/§4.10a).
    Withdrawn false positives are excluded and reclassified issues are counted
    under their CORRECTED microtopic.
    """
    supabase = get_supabase_admin()
    rows = _error_lab_rows(supabase, user.get("id"))
    counts: dict[str, int] = {}
    for r in rows:
        key = r.get("microtopic_id") or "unmapped"
        counts[key] = counts.get(key, 0) + 1
    return {"by_microtopic": counts}


@router.get("/error-lab")
def error_lab(user: dict = Depends(get_current_user)) -> dict:
    """Error Lab drill-down: the caller's current-state issues by microtopic (EWP-4).

    Reads the ``ewp_error_lab`` server-side model (§4.8/§4.10a gating, effective
    reclassification applied) and shapes it into per-microtopic groups the Error
    Lab renders: issue_type (corrected when reclassified), severity, quoted_text/
    explanation, the UTF-16 span, and the human ``microtopic_name`` +
    ``microtopic_slug`` (never a bare UUID). Ordered busiest-microtopic-first and
    most-recent-first within a group. Read-only; never leaks pending/rejected/
    stale/invalidated findings.

    Response: ``{"items": [{microtopic_id, microtopic_name, microtopic_slug,
    issue_count, issues: [...]}, ...]}`` — ``items`` matches the frontend
    ``useApiCollection`` contract; ``microtopic_id`` is kept only as an internal
    grouping key.
    """
    supabase = get_supabase_admin()
    rows = _error_lab_rows(supabase, user.get("id"))

    groups: dict[str, dict] = {}
    for r in rows:
        mid = r.get("microtopic_id")
        key = mid or "unmapped"
        grp = groups.get(key)
        if grp is None:
            grp = {
                "microtopic_id": mid,
                "microtopic_name": r.get("microtopic_name"),
                "microtopic_slug": r.get("microtopic_slug"),
                "issues": [],
            }
            groups[key] = grp
        grp["issues"].append({
            "id": r.get("id"),
            "issue_type": r.get("issue_type"),
            "severity": r.get("severity"),
            "quoted_text": r.get("quoted_text"),
            "explanation": r.get("explanation"),
            "suggested_text": r.get("suggested_text"),
            "span_start_utf16": r.get("span_start_utf16"),
            "span_end_utf16": r.get("span_end_utf16"),
            "microtopic_id": mid,
            "created_at": r.get("created_at"),
        })

    items = []
    for grp in groups.values():
        issues = grp["issues"]
        issues.sort(key=lambda i: str(i.get("created_at") or ""), reverse=True)
        items.append({
            "microtopic_id": grp["microtopic_id"],
            "microtopic_name": grp["microtopic_name"],
            "microtopic_slug": grp["microtopic_slug"],
            "issue_count": len(issues),
            "issues": issues,
        })
    # Busiest microtopic first; deterministic tiebreak on the group key.
    items.sort(key=lambda g: (-g["issue_count"], str(g["microtopic_id"] or "")))
    return {"items": items}


# --- internals ------------------------------------------------------------

def _current_projection_revision() -> int:
    """Code-defined projection revision pinned at session creation (§4.11)."""
    return 1


# Map the RPC RAISE prefixes to HTTP status codes.
_RPC_STATUS = {
    "ewp_not_found": 404,
    "ewp_stale_version": 409,
    "ewp_not_submittable": 409,
    "ewp_session_closed": 409,
    "ewp_reopen_forbidden": 409,
    "ewp_mode_unsupported": 400,
}


def _rpc_error(exc: Exception) -> HTTPException:
    msg = str(getattr(exc, "message", None) or exc)
    for prefix, code in _RPC_STATUS.items():
        if prefix in msg:
            return HTTPException(status_code=code, detail=msg.split("\n", 1)[0])
    logger.exception("writing-practice RPC failed")
    return HTTPException(status_code=500, detail="writing practice operation failed")


def _sibling_latest_texts(supabase: Any, session_id: str, *, exclude_unit_id: str) -> dict[int, str]:
    units = (
        supabase.table("writing_session_units").select("id,unit_number")
        .eq("session_id", session_id).execute()
    ).data or []
    out: dict[int, str] = {}
    for u in units:
        if u["id"] == exclude_unit_id:
            continue
        latest = (
            supabase.table("writing_unit_versions").select("answer_text,version_number")
            .eq("unit_id", u["id"]).order("version_number", desc=True).limit(1).execute()
        ).data or []
        if latest:
            out[u["unit_number"]] = latest[0]["answer_text"]
    return out
