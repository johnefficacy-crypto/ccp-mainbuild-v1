"""SPINE-1 — mastery_retry outcomes are recorded; topic-less attempts refuse.

Every finished mastery_retry run writes one outcome object onto its
mock_attempt_jobs row (migration 332). Floors are unchanged (SPINE-D1); this
only makes their verdicts visible. Topic-less answered questions are a
terminal refusal on the FIRST run — regression for live attempt ed665628,
which retried until ``failed:max_attempts_exceeded``.

Driven through the real job runners (``run_sweeper`` and the submit route's
claim → process → complete sequence) over the in-memory SBStub.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.study_os import mastery_writer as mw
from app.study_os import mock_engine
from tests.persona_questions._stub import SBStub

ATTEMPT = "55555555-5555-5555-5555-555555555555"
USER = "u-spine"
JOB = "job-spine-1"
NOW = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)


def _response(qid: str, topic_id: str | None, *, answered: bool, correct: bool = True) -> dict:
    snap = {"difficulty": "medium", "source_type": "authored", "expected_time_sec": 60}
    if topic_id:
        snap["topic_id"] = topic_id
    return {
        "attempt_id": ATTEMPT,
        "question_id": qid,
        "selected_option_id": "opt-1" if answered else None,
        "is_correct": correct if answered else False,
        "time_spent_sec": 30,
        "question_snapshot": snap,
    }


def _sb(responses: list[dict], *, classify: bool = True, flag: str = "live", job: bool = True) -> SBStub:
    classifications = []
    if classify:
        for r in responses:
            et = ("correct" if r["is_correct"] else "concept_gap") if r["selected_option_id"] else "time_pressure_unattempted"
            classifications.append({"attempt_id": ATTEMPT, "question_id": r["question_id"], "error_type": et})
    jobs = []
    if job:
        jobs.append({
            "id": JOB,
            "job_kind": "mastery_retry",
            "attempt_id": ATTEMPT,
            "mastery_flag_state": flag,
            "scheduled_for": (NOW - timedelta(minutes=1)).isoformat(),
            "attempts": 0,
            "status": "pending",
            "last_error": None,
        })
    return SBStub({
        "mock_attempts": [{"id": ATTEMPT, "user_id": USER, "status": "submitted"}],
        "mock_tests": [{"id": "mt-1", "mock_attempt_id": ATTEMPT, "trust_level": "platform_verified", "user_id": USER, "source_type": "platform_attempt"}],
        "mock_attempt_responses": responses,
        "mock_attempt_response_classification": classifications,
        "mock_attempt_jobs": jobs,
        "mock_correction_tasks": [],
        "mock_mastery_shadow": [],
        "user_topic_mastery": [],
        "user_topic_mastery_audit": [],
        "user_topic_error_patterns": [],
    })


def _sweep(sb: SBStub) -> dict:
    counts = mock_engine.run_sweeper(sb, now=NOW)
    return counts


def _job(sb: SBStub) -> dict:
    (job,) = [j for j in sb.db["mock_attempt_jobs"] if j["id"] == JOB]
    return job


def setup_function() -> None:
    mw.mastery_gate_metrics.clear()


def test_zero_answered_is_refused_empty_attempt():
    sb = _sb([_response(f"q{i}", "t-a", answered=False) for i in range(3)])
    _sweep(sb)
    job = _job(sb)
    assert job["status"] == "done"
    assert job["outcome"] == {
        "result": "refused", "reason": "empty_attempt", "answered": 0,
        "topics_written": 0, "topics_below_floor": [], "flag_state": "live",
    }


def test_three_answered_is_refused_attempt_floor():
    sb = _sb([_response(f"q{i}", "t-a", answered=True) for i in range(3)])
    _sweep(sb)
    job = _job(sb)
    assert job["status"] == "done"
    assert job["outcome"]["result"] == "refused"
    assert job["outcome"]["reason"] == "attempt_floor"
    assert job["outcome"]["answered"] == 3
    assert job["outcome"]["topics_written"] == 0
    assert sb.db["user_topic_mastery_audit"] == []


def test_eight_answered_one_per_topic_is_refused_topic_floor():
    sb = _sb([_response(f"q{i}", f"t-{i}", answered=True) for i in range(8)])
    _sweep(sb)
    out = _job(sb)["outcome"]
    assert out["result"] == "refused"
    assert out["reason"] == "topic_floor"
    assert out["answered"] == 8
    assert out["topics_written"] == 0
    assert sorted(out["topics_below_floor"]) == [f"t-{i}" for i in range(8)]
    assert sb.db["user_topic_mastery_audit"] == []


@pytest.mark.parametrize("flag", ["live", "shadow"])
def test_eight_answered_two_topics_cleared_is_written_with_skipped_listed(flag):
    responses = (
        [_response("a1", "t-a", answered=True), _response("a2", "t-a", answered=True, correct=False)]
        + [_response("b1", "t-b", answered=True), _response("b2", "t-b", answered=True)]
        + [_response(f"s{i}", f"t-s{i}", answered=True) for i in range(4)]
    )
    sb = _sb(responses, flag=flag)
    _sweep(sb)
    job = _job(sb)
    assert job["status"] == "done"
    out = job["outcome"]
    assert out["result"] == "written"
    assert out["reason"] is None
    assert out["answered"] == 8
    assert out["topics_written"] == 2
    assert len(out["topics_below_floor"]) == 4
    assert sorted(out["topics_below_floor"]) == [f"t-s{i}" for i in range(4)]
    assert out["flag_state"] == flag
    assert {r["topic_id"] for r in sb.db["mock_mastery_shadow"]} == {"t-a", "t-b"}
    if flag == "live":
        assert {r["topic_id"] for r in sb.db["user_topic_mastery_audit"]} == {"t-a", "t-b"}
    else:
        assert sb.db["user_topic_mastery_audit"] == []


def test_topic_less_attempt_is_refused_on_first_run_without_retry():
    """ed665628: 13 answered, no topic_id. No classifications exist either —
    before SPINE-1 the readiness gate re-enqueued analytics and raised
    MasteryClassificationNotReady on every run until max_attempts."""
    sb = _sb([_response(f"q{i}", None, answered=True) for i in range(13)], classify=False)
    counts = _sweep(sb)
    job = _job(sb)
    assert counts["errors"] == 0
    assert job["status"] == "done"
    assert job["attempts"] == 1
    assert job["last_error"] is None
    assert job["outcome"] == {
        "result": "refused", "reason": "no_topics", "answered": 13,
        "topics_written": 0, "topics_below_floor": [], "flag_state": "live",
    }
    # No retry row of any kind: no analytics re-enqueue, no second mastery job.
    assert [j["id"] for j in sb.db["mock_attempt_jobs"]] == [JOB]
    assert mw.mastery_gate_metrics["no_topics_refused"] == 1


def test_topic_less_attempt_refuses_through_submit_claim_path():
    """The submit route's sequence: claim (running) → process → complete."""
    sb = _sb([_response(f"q{i}", None, answered=True) for i in range(13)], classify=False, job=False)
    job_id = mock_engine.claim_mastery_retry_required(sb, ATTEMPT, "live")
    assert job_id
    mw.MasteryWriter(sb, "live").process_attempt_sync(ATTEMPT)  # does not raise
    mock_engine.complete_mastery_retry_required(sb, job_id)
    (job,) = sb.db["mock_attempt_jobs"]
    assert job["status"] == "done"
    assert job["outcome"]["reason"] == "no_topics"


def test_classification_pending_still_raises_and_retries_unchanged():
    """MasteryClassificationNotReady keeps its real cause: topic'd answers
    whose classifications have not landed yet."""
    sb = _sb([_response(f"q{i}", "t-a", answered=True) for i in range(6)], classify=False)
    with pytest.raises(mw.MasteryClassificationNotReady):
        mw.MasteryWriter(sb, "live").process_attempt_sync(ATTEMPT)
    # Unchanged retry path: analytics is re-enqueued, no outcome is recorded.
    kinds = sorted(j["job_kind"] for j in sb.db["mock_attempt_jobs"])
    assert kinds == ["analytics_retry", "mastery_retry"]
    assert _job(sb).get("outcome") is None


def test_outcome_write_failure_raises_so_the_job_is_not_completed():
    sb = _sb([_response(f"q{i}", None, answered=True) for i in range(13)], classify=False)
    real_table = sb.table

    class _Boom:
        def __init__(self, q):
            self._q = q

        def __getattr__(self, name):
            attr = getattr(self._q, name)
            if name == "update":
                def update(*a, **k):
                    raise RuntimeError("outcome write failed")
                return update
            return attr

    sb.table = lambda name: _Boom(real_table(name)) if name == "mock_attempt_jobs" else real_table(name)  # type: ignore[assignment]
    with pytest.raises(Exception):
        mw.MasteryWriter(sb, "live").process_attempt_sync(ATTEMPT)
