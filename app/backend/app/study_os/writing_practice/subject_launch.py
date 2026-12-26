"""English writing practice — server-owned prompt resolution for subject launches.

Resolves ONE launchable writing prompt (verified + active + runtime-ready +
DEFAULT-DENY applicable) for a subject/topic/exam context WITHOUT letting the
browser pick a prompt_id. Shared by the subject-practice orchestrator
(app.api.subject_practice) and the /api/study/subjects readiness computation so
both use one gate. Pure resolution only — session creation stays in the api
layer's single-birth path (writing_practice.create_learning_session)."""
from __future__ import annotations

import logging
from typing import Any

from app.study_os.writing_practice import applicability

logger = logging.getLogger("career_copilot.study_os.writing_practice.subject_launch")

# Mirror of cms_writing_runtime_ready_types() (migration 226). DB is authoritative;
# this is only a fail-safe fallback.
RUNTIME_READY_EXERCISE_TYPES: tuple[str, ...] = ("sentence_construction",)


def runtime_ready_types(supabase: Any) -> list[str]:
    try:
        data = (supabase.rpc("cms_writing_runtime_ready_types", {}).execute()).data
    except Exception:  # noqa: BLE001 — fall back to the mirrored constant
        data = None
    if isinstance(data, (list, tuple)) and data and all(isinstance(x, str) for x in data):
        return [str(x) for x in data]
    return list(RUNTIME_READY_EXERCISE_TYPES)


def _verified_active_prompts(supabase: Any, *, subject_ids: list[str], topic_id: str | None = None) -> list[dict]:
    query = (
        supabase.table("writing_prompts")
        .select("id,exercise_type,subject_id,topic_id,metadata")
        .eq("reviewer_status", "verified")
        .eq("is_active", True)
        .in_("subject_id", list(subject_ids))
    )
    if topic_id:
        query = query.eq("topic_id", topic_id)
    # EWP-SW-3: learner-text system prompts carry no task of their own and are
    # launched only from the Essay Builder link (learner_text.py).
    return [r for r in (query.execute().data or []) if not _is_learner_text(r)]


def _is_learner_text(row: dict) -> bool:
    meta = (row or {}).get("metadata")
    return isinstance(meta, dict) and meta.get("source") == "learner_text"


def _applicable(supabase: Any, prompt_ids: list[str], *, exam_id, exam_phase_id) -> set[str]:
    try:
        return applicability.resolve_applicable_prompt_ids(
            supabase, prompt_ids, exam_id=exam_id, exam_phase_id=exam_phase_id
        )
    except Exception:  # noqa: BLE001 — fail-closed: unresolved applicability => not launchable
        logger.warning("applicability resolve failed; treating as none applicable", exc_info=True)
        return set()


def pick_least_recent(supabase: Any, prompt_ids: list[str], *, user_id: str | None) -> str | None:
    """WRITE-BULK-1: choose which of the surviving prompts to launch next.

    One writing session holds one prompt (``ewp_create_writing_session``), so a
    run of practice is a run of sessions. Picking the smallest id every time
    served the same prompt on every launch however many were live. Instead:
    a prompt the learner has never started comes first, then the one they
    started longest ago; ties go to the smallest id, so the choice stays
    deterministic. Successive launches therefore walk through every live
    prompt before any repeats. Without a user (or if the history read fails)
    this falls back to the smallest id, the old behaviour.
    """
    ids = sorted({str(p) for p in prompt_ids if p})
    if not ids:
        return None
    if not user_id or len(ids) == 1:
        return ids[0]
    last_started: dict[str, str] = {}
    try:
        rows = (
            supabase.table("writing_sessions")
            .select("prompt_id,started_at")
            .eq("user_id", str(user_id))
            .in_("prompt_id", ids)
            .execute()
        ).data or []
    except Exception:  # noqa: BLE001 — history is a preference, never a gate
        logger.warning("writing_sessions history read failed; using smallest prompt id")
        return ids[0]
    for row in rows:
        pid, started = str(row.get("prompt_id") or ""), str(row.get("started_at") or "")
        if pid in ids and started > last_started.get(pid, ""):
            last_started[pid] = started
    # "" sorts before any timestamp, so never-started prompts come first.
    return min(ids, key=lambda pid: (last_started.get(pid, ""), pid))


def resolve_launch_prompt_id(
    supabase: Any, *, subject_id: str | None, topic_id: str | None, exam_id: str | None,
    exam_phase_id: str | None, user_id: str | None = None,
) -> str | None:
    """Select ONE launchable prompt for a subject (+optional topic) in the given
    exam context, or None. verified+active by subject_id -> runtime-ready
    allowlist -> DEFAULT-DENY applicability -> the learner's least-recently
    started prompt (``pick_least_recent``; smallest id without a user)."""
    if not subject_id:
        return None
    rows = _verified_active_prompts(supabase, subject_ids=[str(subject_id)], topic_id=topic_id)
    ready = set(runtime_ready_types(supabase))
    ready_ids = [str(r["id"]) for r in rows if r.get("exercise_type") in ready]
    if not ready_ids:
        return None
    eligible = _applicable(supabase, ready_ids, exam_id=exam_id, exam_phase_id=exam_phase_id)
    surviving = [pid for pid in ready_ids if pid in eligible]
    return pick_least_recent(supabase, surviving, user_id=user_id)


def available_writing_subject_ids(
    supabase: Any, subject_ids: list[str], *, exam_id: str | None, exam_phase_id: str | None = None
) -> set[str]:
    """Subset of ``subject_ids`` that have >=1 launchable writing prompt (same gate
    as ``resolve_launch_prompt_id``). Batched for the subjects readiness surface."""
    ids = [str(s) for s in dict.fromkeys(subject_ids) if s]
    if not ids:
        return set()
    rows = _verified_active_prompts(supabase, subject_ids=ids)
    ready = set(runtime_ready_types(supabase))
    ready_rows = [r for r in rows if r.get("exercise_type") in ready]
    ready_ids = [str(r["id"]) for r in ready_rows]
    if not ready_ids:
        return set()
    eligible = _applicable(supabase, ready_ids, exam_id=exam_id, exam_phase_id=exam_phase_id)
    return {str(r["subject_id"]) for r in ready_rows if str(r["id"]) in eligible and r.get("subject_id")}
