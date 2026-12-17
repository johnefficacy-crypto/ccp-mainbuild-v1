"""IPL-9 — EXPO-1 cooldown on recommended practice sets only (IPL-l).

A recommended set (the planner-task launch) drops questions still inside their
cooldown window while fresh ones can fill the set, with the mock rung's windows
and oldest-first refill. Learner-picked launches (topic, topic_rollup,
interactive practice on a chosen topic, paper, section) never read the
seen-set and select exactly as before. History is written relative to the real
clock, because the start path reads ``datetime.now``.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.study_os import mock_exposure
from app.study_os import pyq_practice as svc
from tests.study_os.test_pyq_practice import EXAM, PAPER, TOPIC, _db, _q
from tests.study_os.test_pyq_practice_launch import TASK, _client, _launch, _seed_task

USER = "u1"


def _answered(sb, qid, *, days_ago, correct, user=USER):
    """A submitted attempt `days_ago` (real clock) answering `qid`."""
    aid = f"hist-{qid}-{days_ago}-{correct}-{len(sb.db['mock_attempts'])}"
    sb.db["mock_attempts"].append({
        "id": aid, "user_id": user, "status": "submitted",
        "submitted_at": (datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat(),
    })
    sb.db["mock_attempt_responses"].append({
        "id": f"r-{aid}", "attempt_id": aid, "question_id": qid,
        "selected_option_id": f"opt-{qid}-{2 if correct else 1}", "is_correct": correct,
    })


def _pool():
    # topic order: newest year first → q1 (2024), q2 (2023), q3 (2022), q4 (2021)
    return [_q("q1", year=2024), _q("q2", year=2023), _q("q3", year=2022), _q("q4", year=2021)]


def _recommended(sb, limit):
    res = svc.start_pyq_practice(
        sb, user_id=USER, mode="topic", target_id=TOPIC, exam_id=EXAM, limit=limit,
        exposure_cooldown=True,
    )
    return res, sb.db["mock_generated_blueprints"][-1]


# ── recommended path: windows ────────────────────────────────────────────────

def test_recent_wrong_answer_dropped_within_window():
    sb = _db(_pool())
    _answered(sb, "q1", days_ago=3, correct=False)   # wrong, inside 7 days
    res, bp = _recommended(sb, 3)
    assert res["question_count"] == 3
    assert bp["question_ids"] == ["q2", "q3", "q4"]  # topic order kept
    assert bp["selector_snapshot"]["exposure_cooldown"] is True


def test_windows_match_mocks():
    sb = _db(_pool())
    _answered(sb, "q1", days_ago=8, correct=False)   # wrong, past 7 days → eligible
    _answered(sb, "q2", days_ago=10, correct=True)   # correct, inside 30 days → cooling
    _answered(sb, "q3", days_ago=31, correct=True)   # correct, past 30 days → eligible
    _, bp = _recommended(sb, 3)
    assert bp["question_ids"] == ["q1", "q3", "q4"]


def test_fallback_refills_oldest_first_and_keeps_the_count():
    sb = _db(_pool())
    for qid, days in (("q1", 1), ("q2", 2), ("q3", 3), ("q4", 4)):
        _answered(sb, qid, days_ago=days, correct=False)
    res, bp = _recommended(sb, 2)
    assert res["question_count"] == 2
    # all cooling: the two oldest answers refill, then serve in topic order
    assert bp["question_ids"] == ["q3", "q4"]


def test_wrong_before_correct_on_a_refill_tie():
    seen_at = datetime(2026, 12, 1, tzinfo=timezone.utc)
    seen = {
        "q1": mock_exposure.SeenEntry(seen_at, True),
        "q2": mock_exposure.SeenEntry(seen_at, False),
    }
    rows = [{"id": "q1", "pyq_question_id": "p1", "pyq_year": 2024},
            {"id": "q2", "pyq_question_id": "p2", "pyq_year": 2023}]
    out = svc._cooldown_topic_pool(rows, {}, seen, seen_at + timedelta(days=1))
    assert [r["id"] for r in out] == ["q2", "q1"]


def test_no_cooling_history_selects_exactly_as_topic_mode():
    sb = _db(_pool())
    _answered(sb, "q1", days_ago=60, correct=True)  # long cooled
    _, bp = _recommended(sb, 2)
    sb2 = _db(_pool())
    svc.start_pyq_practice(sb2, user_id=USER, mode="topic", target_id=TOPIC, exam_id=EXAM, limit=2)
    assert bp["question_ids"] == sb2.db["mock_generated_blueprints"][-1]["question_ids"] == ["q1", "q2"]


def test_other_users_history_is_ignored():
    sb = _db(_pool())
    _answered(sb, "q1", days_ago=1, correct=False, user="someone-else")
    _, bp = _recommended(sb, 2)
    assert bp["question_ids"] == ["q1", "q2"]


def test_stimulus_set_moves_as_one_unit():
    pool = _pool()
    stimuli = [
        {"id": f"s-{q}", "mock_question_id": q, "pyq_stimulus_id": "passage-1",
         "stimulus_type": "passage", "content_text": "P", "language": "en", "display_order": 1}
        for q in ("q1", "q2")
    ]
    # one member cooling: the set still has fresh work, so it stays in place
    sb = _db(pool, stimuli=stimuli)
    _answered(sb, "q1", days_ago=1, correct=False)
    _, bp = _recommended(sb, 2)
    assert bp["question_ids"] == ["q1", "q2"]
    # every member cooling: the whole set yields to fresh rows, never split
    sb = _db(_pool(), stimuli=stimuli)
    _answered(sb, "q1", days_ago=1, correct=False)
    _answered(sb, "q2", days_ago=1, correct=False)
    _, bp = _recommended(sb, 2)
    assert bp["question_ids"] == ["q3", "q4"]



def test_recommended_cap_never_splits_a_pyq_stimulus_set():
    # q2 + q3 share a passage; a cap of 2 must not serve q2 without q3 (IPL-4
    # set-safe cap, applied on the cooldown path too).
    stimuli = [
        {"id": f"s-{q}", "mock_question_id": q, "pyq_stimulus_id": "passage-1",
         "stimulus_type": "passage", "content_text": "P", "language": "en", "display_order": 1}
        for q in ("q2", "q3")
    ]
    sb = _db(_pool(), stimuli=stimuli)
    _, bp = _recommended(sb, 2)
    assert bp["question_ids"] == ["q1", "q4"]

# ── learner-picked launches: byte-identical, seen-set never read ─────────────

@pytest.fixture
def no_seen_read(monkeypatch):
    def _boom(*_a, **_k):
        raise AssertionError("learner-picked launch must not read the seen-set")
    monkeypatch.setattr(mock_exposure, "load_seen_set", _boom)


def test_learner_picked_topic_launch_ignores_history(no_seen_read):
    sb = _db(_pool())
    _answered(sb, "q1", days_ago=1, correct=False)
    svc.start_pyq_practice(sb, user_id=USER, mode="topic", target_id=TOPIC, exam_id=EXAM, limit=2)
    bp = sb.db["mock_generated_blueprints"][-1]
    assert bp["question_ids"] == ["q1", "q2"]
    assert bp["selector_snapshot"] == {"mode": "topic", "target_id": TOPIC, "exam_id": EXAM}


def test_interactive_topic_launch_ignores_history(no_seen_read):
    sb = _db(_pool())
    _answered(sb, "q1", days_ago=1, correct=False)
    svc.start_pyq_practice(
        sb, user_id=USER, mode="topic", target_id=TOPIC, exam_id=EXAM, limit=2,
        presentation_mode="learn",
    )
    bp = sb.db["mock_generated_blueprints"][-1]
    assert bp["question_ids"] == ["q1", "q2"]
    assert "exposure_cooldown" not in bp["selector_snapshot"]


def test_learner_picked_topic_payload_identical_with_and_without_history(no_seen_read):
    def _run(with_history):
        sb = _db(_pool())
        if with_history:
            _answered(sb, "q1", days_ago=1, correct=False)
        svc.start_pyq_practice(sb, user_id=USER, mode="topic", target_id=TOPIC, exam_id=EXAM, limit=3)
        bp = dict(sb.db["mock_generated_blueprints"][-1])
        for k in ("id", "created_at", "started_at", "expires_at"):
            bp.pop(k, None)
        return bp
    assert _run(True) == _run(False)


@pytest.mark.parametrize("mode,target", [("paper", PAPER), ("topic_rollup", TOPIC)])
def test_cooldown_refused_outside_topic_mode(mode, target):
    sb = _db(_pool())
    with pytest.raises(svc.PracticeInputError):
        svc.start_pyq_practice(
            sb, user_id=USER, mode=mode, target_id=target, exam_id=EXAM, exposure_cooldown=True,
        )
    assert sb.db["mock_generated_blueprints"] == []


def test_select_rows_refuses_seen_for_paper_mode():
    sb = _db(_pool())
    with pytest.raises(svc.PracticeInputError):
        svc.select_practice_rows(sb, mode="paper", exam_id=EXAM, target_id=PAPER, limit=5, seen={})


# ── the recommended path: planner-task launch ────────────────────────────────

def test_planner_task_launch_applies_the_cooldown():
    sb = _seed_task(_db(_pool()))
    _answered(sb, "q1", days_ago=2, correct=False)
    r = _launch(_client(sb), TASK)
    assert r.status_code == 200
    bp = sb.db["mock_generated_blueprints"][-1]
    assert bp["selector_snapshot"]["exposure_cooldown"] is True
    # pool (4) fits the default limit, so the cooling row refills at the end
    # of selection and the set is served in topic order: same membership.
    assert bp["question_ids"] == ["q1", "q2", "q3", "q4"]
