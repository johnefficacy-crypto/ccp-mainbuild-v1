from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from fastapi import HTTPException

from app.study_os.attempt_event_types import ATTEMPT_AUTO_SUBMITTED
from app.study_os import timing_blocks

from .classifier import classify_response
from .scoring import compute_scoring
from .schemas import DerivedAttemptAnalytics
from .time_analytics import compute_dwell_times
from .topic_breakdown import compute_topic_breakdown

logger = logging.getLogger("career_copilot.study_os.attempt_analytics")


# CORR-1: share of the time limit that must be used for a manual submit to
# count as running out of time.
RAN_OUT_OF_TIME_SHARE = 0.95


def _parse_ts(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def _time_limit_sec(snapshot: dict) -> int:
    """The attempt's time limit in seconds: the generated-mock pattern limit
    (MOCK-FIX-2 ``time_limit_mins``) or, for template attempts, ``duration_sec``.
    0 when the attempt has no timer (e.g. untimed practice)."""
    mins = snapshot.get("time_limit_mins")
    try:
        if mins is not None and float(mins) > 0:
            return int(float(mins) * 60)
    except (TypeError, ValueError):
        pass
    try:
        return max(0, int(snapshot.get("duration_sec") or 0))
    except (TypeError, ValueError):
        return 0


def ran_out_of_time(attempt: dict, events: list[dict]) -> bool:
    """One attempt-level fact: did this attempt run out of time?

    True when the attempt was auto-submitted at ``expires_at`` (the sweeper's
    ``attempt.auto_submitted`` event, or ``submitted_at`` stamped at/after
    ``expires_at``), or when it was submitted with >= 95% of its time limit
    used. An untimed attempt (no limit) never ran out of time — its
    ``expires_at`` is an abandonment TTL, not a timer.
    """
    snapshot = attempt.get("template_snapshot") or {}
    limit_sec = _time_limit_sec(snapshot)
    if limit_sec <= 0:
        return False
    if any((e or {}).get("event_type") == ATTEMPT_AUTO_SUBMITTED for e in events or []):
        return True
    submitted = _parse_ts(attempt.get("submitted_at"))
    expires = _parse_ts(attempt.get("expires_at"))
    if submitted and expires and submitted >= expires:
        return True
    started = _parse_ts(attempt.get("started_at"))
    if submitted and started:
        used = (submitted - started).total_seconds()
        return used >= RAN_OUT_OF_TIME_SHARE * limit_sec
    return False


def question_ran_out_of_time(attempt: dict, events: list[dict]):
    """``question_snapshot -> bool``: the CORR-1 time-pressure fact per question.

    Unlocked attempts: the attempt-level ``ran_out_of_time`` for every question,
    unchanged. A LOCKED attempt (MOCK-FIX-3 timing blocks): a question is time
    pressured when its block closed as ``expired`` or used >= 95% of its time
    (``timing_blocks.time_pressured_sections``)."""
    by_section = timing_blocks.time_pressured_sections(attempt)
    if by_section is None:
        out_of_time = ran_out_of_time(attempt, events)
        return lambda _snapshot: out_of_time

    def _for(snapshot: dict) -> bool:
        idx = (snapshot or {}).get("section_index")
        try:
            return bool(by_section.get(int(idx))) if idx is not None else False
        except (TypeError, ValueError):
            return False

    return _for


def derive_attempt_analytics(attempt: dict, responses: list[dict], events: list[dict]) -> DerivedAttemptAnalytics:
    dwell_by_q, warnings, quality = compute_dwell_times(responses, events, attempt.get("submitted_at"))
    out_of_time_for = question_ran_out_of_time(attempt, events)
    summary, sections = compute_scoring(attempt, responses, dwell_by_q)
    topics = compute_topic_breakdown(responses, dwell_by_q)

    classifications = []
    stuck, rush = [], []
    for r in responses:
        q = r.get("question_snapshot") or {}
        row = {
            "is_correct": r.get("is_correct"),
            "selected_option_id": r.get("selected_option_id"),
            # ANS-SHAPE-1: the other answer shapes, for ``response_answered``.
            "numeric_answer": r.get("numeric_answer"),
            "text_answer": r.get("text_answer"),
            "autosave_snapshot": r.get("autosave_snapshot"),
            "time_spent_sec": dwell_by_q.get(r["question_id"], 0),
            "expected_time_sec": q.get("expected_time_sec") or 60,
            "is_marked_for_review": r.get("is_marked_for_review"),
            "was_visited": r.get("is_visited"),
            "difficulty": q.get("difficulty") or "medium",
            "subject": q.get("subject") or q.get("subject_name"),
            "option_tags": q.get("option_tags") or {},
            "ran_out_of_time": out_of_time_for(q),
        }
        et, signals = classify_response(row)
        classifications.append({"question_id": r["question_id"], "error_type": et, "signals": signals})
        dwell = int(row["time_spent_sec"])
        expected = int(row["expected_time_sec"] or 1)
        if dwell > 3 * expected:
            stuck.append(r["question_id"])
        if (not bool(r.get("is_correct"))) and dwell < 0.3 * expected:
            rush.append(r["question_id"])

    return DerivedAttemptAnalytics(
        attempt_id=attempt["id"],
        summary=summary,
        section_breakdown=sections,
        topic_breakdown=topics,
        response_classification=classifications,
        stuck_questions=stuck,
        rush_questions=rush,
        warnings=warnings,
        analytics_quality=quality,
    )


def compute_and_persist(supabase: Any, attempt_id: str) -> DerivedAttemptAnalytics:
    attempt = (supabase.table("mock_attempts").select("*").eq("id", attempt_id).limit(1).execute().data or [None])[0]
    if not attempt:
        raise HTTPException(status_code=404, detail="attempt not found")
    if attempt.get("status") != "submitted":
        raise HTTPException(status_code=422, detail="attempt must be submitted")
    responses = supabase.table("mock_attempt_responses").select("*").eq("attempt_id", attempt_id).execute().data or []
    events = []
    try:
        events = supabase.table("mock_attempt_events").select("*").eq("attempt_id", attempt_id).execute().data or []
    except Exception as exc:  # noqa: BLE001
        logger.warning("attempt events unavailable for %s: %s", attempt_id, exc)

    derived = derive_attempt_analytics(attempt, responses, events)
    s = derived.summary.model_dump(mode="json")
    supabase.table("mock_attempt_summary").upsert(
        {"attempt_id": attempt_id, **s, "analytics_quality": derived.analytics_quality},
        on_conflict="attempt_id",
    ).execute()

    for row in derived.section_breakdown:
        payload = row.model_dump(mode="json")
        supabase.table("mock_attempt_section_breakdown").upsert({"attempt_id": attempt_id, **payload}, on_conflict="attempt_id,section_index").execute()
    for row in derived.topic_breakdown:
        payload = row.model_dump(mode="json")
        supabase.table("mock_attempt_topic_breakdown").upsert({"attempt_id": attempt_id, **payload}, on_conflict="attempt_id,topic_id,microtopic_id").execute()
    for row in derived.response_classification:
        payload = row.model_dump(mode="json")
        supabase.table("mock_attempt_response_classification").upsert({"attempt_id": attempt_id, **payload}, on_conflict="attempt_id,question_id").execute()
    return derived
