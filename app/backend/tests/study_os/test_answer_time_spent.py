"""TIME-1 — per-question active time (``time_spent_sec``) persistence.

The client sends cumulative active seconds on every answer save. The server
stores the latest cumulative value monotonically (never decreasing), caps it at
the attempt's time limit, exposes the stored save sequence so a resumed player
is not silently dropped by the idempotency guard, and submit never zeroes it.
"""
from __future__ import annotations

from app.study_os import mock_engine as svc

from tests.study_os.test_mock_engine import _seeded_db


def _row(sb, attempt_id, question_id):
    return next(
        r for r in sb.db["mock_attempt_responses"]
        if r["attempt_id"] == attempt_id and r["question_id"] == question_id
    )


def _start():
    sb, _, questions = _seeded_db()
    attempt_id = svc.start_attempt(sb, "user-1", "test-mock-1")["attempt_id"]
    return sb, attempt_id, questions


def _save(sb, attempt_id, q, seq, secs, opt=None):
    return svc.save_answer(
        sb, "user-1", attempt_id, q["id"], opt,
        is_marked_for_review=False, client_seq=seq, time_spent_sec=secs,
    )


def test_save_stores_time_spent():
    sb, attempt_id, questions = _start()
    q = questions[0]
    _save(sb, attempt_id, q, 1, 12, q["correct_option_id"])
    assert _row(sb, attempt_id, q["id"])["time_spent_sec"] == 12


def test_later_cumulative_value_replaces_earlier():
    sb, attempt_id, questions = _start()
    q = questions[0]
    _save(sb, attempt_id, q, 1, 12)
    _save(sb, attempt_id, q, 2, 30, q["correct_option_id"])
    assert _row(sb, attempt_id, q["id"])["time_spent_sec"] == 30


def test_lower_value_never_overwrites_higher():
    sb, attempt_id, questions = _start()
    q = questions[0]
    _save(sb, attempt_id, q, 1, 40, q["correct_option_id"])
    out = _save(sb, attempt_id, q, 2, 3, q["correct_option_id"])
    assert out["idempotent"] is False
    assert _row(sb, attempt_id, q["id"])["time_spent_sec"] == 40
    # A zero (e.g. a shell that does not track time) never erases it either.
    _save(sb, attempt_id, q, 3, 0, q["correct_option_id"])
    assert _row(sb, attempt_id, q["id"])["time_spent_sec"] == 40


def test_time_capped_at_attempt_time_limit():
    sb, attempt_id, questions = _start()
    attempt = next(a for a in sb.db["mock_attempts"] if a["id"] == attempt_id)
    limit = int((attempt.get("template_snapshot") or {}).get("duration_sec") or 0)
    assert limit > 0
    q = questions[0]
    _save(sb, attempt_id, q, 1, limit + 500)
    assert _row(sb, attempt_id, q["id"])["time_spent_sec"] == limit


def test_get_attempt_exposes_time_seq_and_duration():
    sb, attempt_id, questions = _start()
    q = questions[0]
    _save(sb, attempt_id, q, 9, 21, q["correct_option_id"])
    state = svc.get_attempt(sb, "user-1", attempt_id)
    qq = next(x for x in state["questions"] if x["question_id"] == q["id"])
    assert qq["time_spent_sec"] == 21
    assert qq["client_seq"] == 9
    assert state["duration_sec"] > 0


def test_submit_does_not_zero_time_spent():
    sb, attempt_id, questions = _start()
    q0, q1 = questions[0], questions[1]
    _save(sb, attempt_id, q0, 1, 17, q0["correct_option_id"])
    _save(sb, attempt_id, q1, 2, 8)
    svc.submit_attempt(sb, "user-1", attempt_id)
    assert _row(sb, attempt_id, q0["id"])["time_spent_sec"] == 17
    assert _row(sb, attempt_id, q1["id"])["time_spent_sec"] == 8
