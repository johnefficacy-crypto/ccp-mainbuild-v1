"""EI-REDESIGN-1 A1 (L12) — the additive ``topic_rollup`` practice mode.

A top-level topic plus its active descendants, practised as one set. Level-
preserving ``topic`` mode is untouched (its pinned tests live in
``test_pyq_practice.py``); roll-up composes the same matcher per target id.
"""
from __future__ import annotations

from tests.persona_questions._stub import SBStub
from tests.study_os.test_pyq_practice import (
    EXAM,
    EXAM_B,
    MICRO,
    MICRO_B,
    TOPIC,
    _client,
    _db,
    _q,
)
from tests.study_os.test_authored_pool_scope import (
    SEBI,
    SUBJ_COST,
    T_COST,
    UPSC,
    _authored,
    _db as _authored_db,
)

from app.study_os import mock_engine as engine
from app.study_os import pyq_practice as svc

CONCEPT = "66666666-6666-6666-6666-666666666671"
INACTIVE = "66666666-6666-6666-6666-666666666681"
OTHER_TOPIC = "55555555-5555-5555-5555-555555555556"


def _topics(extra: list[dict] | None = None) -> list[dict]:
    rows = [
        {"id": TOPIC, "level": "topic", "parent_topic_id": None, "is_active": True},
        {"id": MICRO, "level": "microtopic", "parent_topic_id": TOPIC, "is_active": True},
        {"id": MICRO_B, "level": "microtopic", "parent_topic_id": TOPIC, "is_active": True},
        {"id": CONCEPT, "level": "concept", "parent_topic_id": MICRO, "is_active": True},
        {"id": INACTIVE, "level": "microtopic", "parent_topic_id": TOPIC, "is_active": False},
        {"id": OTHER_TOPIC, "level": "topic", "parent_topic_id": None, "is_active": True},
    ]
    return rows + (extra or [])


def _rollup_db(questions: list[dict], **kwargs) -> SBStub:
    sb = _db(questions, **kwargs)
    sb.db["topics"] = _topics()
    return sb


def _served(sb: SBStub, res: dict) -> list[str]:
    state = engine.get_attempt(sb, "u1", res["attempt_id"])
    return [q["question_id"] for q in state["questions"]]


def _rollup(sb: SBStub, target: str = TOPIC, **kwargs) -> dict:
    return svc.start_pyq_practice(
        sb, user_id="u1", mode="topic_rollup", target_id=target, exam_id=EXAM, **kwargs
    )


def test_rollup_serves_rows_tagged_only_at_microtopics():
    # Both row shapes: re-synced (parent in topic_id, microtopic set) and
    # unsynced (microtopic id flattened into topic_id).
    sb = _rollup_db([
        _q("q1", topic=TOPIC, microtopic=MICRO, year=2024),
        _q("q2", topic=MICRO_B, microtopic=None, year=2023),
    ])
    res = _rollup(sb)
    assert res["outcome"] == "ready" and res["question_count"] == 2
    assert _served(sb, res) == ["q1", "q2"]  # newest year first
    # same blueprint source as topic mode (migration 231 CHECK, persona signals)
    assert res["source"] == "pyq_practice_topic"


def test_rollup_includes_rows_tagged_directly_at_the_parent():
    sb = _rollup_db([
        _q("q1", topic=TOPIC, microtopic=None, year=2022),
        _q("q2", topic=TOPIC, microtopic=MICRO, year=2024),
    ])
    assert _served(sb, _rollup(sb)) == ["q2", "q1"]


def test_rollup_walks_down_to_concept_level():
    sb = _rollup_db([_q("q1", topic=CONCEPT, microtopic=None)])
    assert _served(sb, _rollup(sb)) == ["q1"]


def test_rollup_dedupes_a_row_reachable_through_two_ids():
    # A re-synced row matches the parent's id in `topic_id` AND its own
    # microtopic id in `microtopic_id` — both are in the target set, so the
    # two column reads both return it. It must be served once.
    sb = _rollup_db([_q("q1", topic=TOPIC, microtopic=MICRO)])
    res = _rollup(sb)
    assert res["question_count"] == 1
    assert _served(sb, res) == ["q1"]
    rows = svc.select_rollup_practice_rows(sb, exam_id=EXAM, target_id=TOPIC, limit=200)
    assert [r["id"] for r in rows] == ["q1"]


def test_rollup_excludes_an_inactive_descendant():
    sb = _rollup_db([
        _q("q1", topic=TOPIC, microtopic=INACTIVE),
        _q("q2", topic=TOPIC, microtopic=MICRO),
    ])
    assert _served(sb, _rollup(sb)) == ["q2"]
    assert INACTIVE not in svc.rollup_target_sets(sb, [TOPIC])[TOPIC]


def test_rollup_excludes_other_topics_and_other_exams():
    sb = _rollup_db([
        _q("q1", topic=TOPIC, microtopic=MICRO),
        _q("q2", topic=OTHER_TOPIC, microtopic=None),
        _q("q3", topic=TOPIC, microtopic=MICRO, exam=EXAM_B),
    ])
    assert _served(sb, _rollup(sb)) == ["q1"]


def test_rollup_orders_newest_year_first_and_honours_the_limit():
    sb = _rollup_db([
        _q("q1", topic=TOPIC, microtopic=MICRO, year=2020),
        _q("q2", topic=TOPIC, microtopic=MICRO_B, year=2024),
        _q("q3", topic=TOPIC, microtopic=None, year=2022),
    ])
    assert _served(sb, _rollup(sb, limit=2)) == ["q2", "q3"]


def test_rollup_requires_exam_id():
    sb = _rollup_db([_q("q1")])
    try:
        svc.start_pyq_practice(sb, user_id="u1", mode="topic_rollup", target_id=TOPIC)
        raise AssertionError("expected PracticeInputError without exam_id")
    except svc.PracticeInputError:
        pass


def test_rollup_empty_pool_writes_nothing():
    sb = _rollup_db([_q("q1", topic=OTHER_TOPIC, microtopic=None)])
    res = _rollup(sb)
    assert res == {"outcome": "empty_pool", "question_count": 0}
    assert sb.db["mock_attempts"] == []


def test_rollup_target_that_is_not_a_top_level_topic_is_rejected():
    sb = _rollup_db([_q("q1", topic=TOPIC, microtopic=MICRO)])
    for target in (MICRO, CONCEPT, "99999999-9999-9999-9999-999999999999"):
        try:
            _rollup(sb, target=target)
            raise AssertionError("expected RollupTargetError")
        except svc.RollupTargetError as exc:
            assert exc.code == "rollup_target_not_topic"
    assert sb.db["mock_attempts"] == []


def test_api_rollup_ready_and_422_code_for_a_microtopic_target():
    sb = _rollup_db([_q("q1", topic=TOPIC, microtopic=MICRO)], pyq_order={"q1": 1})
    client = _client(sb)
    ok = client.post(
        "/api/study/mocks/practice/start",
        json={"mode": "topic_rollup", "target_id": TOPIC, "exam_id": EXAM, "limit": 200},
    )
    assert ok.status_code == 200 and ok.json()["question_count"] == 1
    bad = client.post(
        "/api/study/mocks/practice/start",
        json={"mode": "topic_rollup", "target_id": MICRO, "exam_id": EXAM},
    )
    assert bad.status_code == 422
    assert bad.json()["detail"]["code"] == "rollup_target_not_topic"
    missing_exam = client.post(
        "/api/study/mocks/practice/start", json={"mode": "topic_rollup", "target_id": TOPIC},
    )
    assert missing_exam.status_code == 422


def test_rollup_attempt_is_marked_like_topic_practice():
    sb = _rollup_db([_q("q1", topic=TOPIC, microtopic=MICRO)])
    res = _rollup(sb)
    attempt = next(a for a in sb.db["mock_attempts"] if a["id"] == res["attempt_id"])
    snap = attempt["template_snapshot"]
    assert snap["practice"] is True
    assert snap["practice_mode"] == "topic_rollup"
    assert snap["source"] == "pyq_practice_topic"
    assert snap["negative_marking"] is False
    assert snap["marks_per_correct"] == 1.0 and snap["marks_per_wrong"] == 0.0
    # untimed: the same 24h abandonment TTL as topic practice
    assert engine._time_remaining_sec(attempt) > 3600


def test_topic_mode_for_the_same_parent_is_unchanged():
    # The parent in plain `topic` mode still serves ONLY its own rows.
    questions = [
        _q("q1", topic=TOPIC, microtopic=None),
        _q("q2", topic=TOPIC, microtopic=MICRO),
        _q("q3", topic=MICRO_B, microtopic=None),
    ]
    sb = _rollup_db(questions)
    res = svc.start_pyq_practice(sb, user_id="u1", mode="topic", target_id=TOPIC, exam_id=EXAM)
    assert _served(sb, res) == ["q1"]
    # ...and an all-children parent still has nothing in topic mode.
    sb2 = _rollup_db([_q("q2", topic=TOPIC, microtopic=MICRO)])
    res2 = svc.start_pyq_practice(sb2, user_id="u1", mode="topic", target_id=TOPIC, exam_id=EXAM)
    assert res2["outcome"] == "empty_pool"
    assert _rollup(sb2)["outcome"] == "ready"


# ── availability ────────────────────────────────────────────────────────────


def test_practiceable_rollup_true_when_only_children_are_practiceable():
    sb = _rollup_db([_q("q1", topic=TOPIC, microtopic=MICRO)])
    # topic mode says the parent is NOT practiceable (level-preserving, unchanged)
    assert svc.practiceable_topic_ids(sb, exam_id=EXAM, topic_ids=[TOPIC]) == set()
    assert svc.practiceable_rollup_topic_ids(sb, exam_id=EXAM, parent_ids=[TOPIC]) == {TOPIC}


def test_practiceable_rollup_only_returns_top_level_topics_with_a_pool():
    sb = _rollup_db([_q("q1", topic=TOPIC, microtopic=MICRO)])
    ready = svc.practiceable_rollup_topic_ids(
        sb, exam_id=EXAM, parent_ids=[TOPIC, MICRO, OTHER_TOPIC, CONCEPT]
    )
    assert ready == {TOPIC}  # MICRO/CONCEPT are not parents; OTHER_TOPIC has no pool
    assert svc.practiceable_rollup_topic_ids(sb, exam_id=None, parent_ids=[TOPIC]) == set()
    assert svc.practiceable_rollup_topic_ids(sb, exam_id=EXAM, parent_ids=[]) == set()


def test_practiceable_rollup_false_when_only_an_inactive_child_has_rows():
    sb = _rollup_db([_q("q1", topic=TOPIC, microtopic=INACTIVE)])
    assert svc.practiceable_rollup_topic_ids(sb, exam_id=EXAM, parent_ids=[TOPIC]) == set()


# ── authored rows (keyed regulatory exam) ───────────────────────────────────


AUTH_PARENT = "c0510000-0000-0000-0000-0000000000bb"


def _authored_rollup_db() -> SBStub:
    # T_COST is a microtopic tagged for the regulators; give it a top-level parent.
    sb = _authored_db([_authored("a-cost", T_COST, SUBJ_COST)])
    for row in sb.db["topics"]:
        row.setdefault("level", "topic")
        row.setdefault("parent_topic_id", None)
        row.setdefault("is_active", True)
        if row["id"] == T_COST:
            row.update(level="microtopic", parent_topic_id=AUTH_PARENT)
    sb.db["topics"].append({
        "id": AUTH_PARENT, "subject_id": SUBJ_COST, "metadata": {"exams": ["sebi"]},
        "level": "topic", "parent_topic_id": None, "is_active": True,
    })
    return sb


def test_rollup_includes_authored_rows_of_descendants_for_a_keyed_exam():
    sb = _authored_rollup_db()
    # plain topic mode on the parent: level-preserving, so the child's row is out
    plain = svc.start_pyq_practice(sb, user_id="u1", mode="topic", target_id=AUTH_PARENT, exam_id=SEBI)
    assert plain["outcome"] == "empty_pool"

    res = svc.start_pyq_practice(
        sb, user_id="u1", mode="topic_rollup", target_id=AUTH_PARENT, exam_id=SEBI
    )
    assert res["outcome"] == "ready" and res["question_count"] == 1
    state = engine.get_attempt(sb, "u1", res["attempt_id"])
    assert [q["question_id"] for q in state["questions"]] == ["a-cost"]
    assert state["questions"][0]["source_kind"] == "authored"
    assert svc.practiceable_rollup_topic_ids(sb, exam_id=SEBI, parent_ids=[AUTH_PARENT]) == {AUTH_PARENT}


def test_rollup_adds_no_authored_rows_for_an_unkeyed_exam():
    sb = _authored_rollup_db()
    res = svc.start_pyq_practice(
        sb, user_id="u1", mode="topic_rollup", target_id=AUTH_PARENT, exam_id=UPSC
    )
    assert res["outcome"] == "empty_pool"


def test_rollup_keeps_a_shared_stimulus_set_contiguous():
    # IPL-3: roll-up orders exactly as topic mode, set anchors included.
    sb = _rollup_db([
        _q("q1", topic=TOPIC, microtopic=MICRO, year=2024),
        _q("q2", topic=TOPIC, microtopic=MICRO_B, year=2024),
        _q("q3", topic=TOPIC, microtopic=MICRO, year=2024),
    ])
    sb.db["mock_question_stimuli"] = [
        {"id": f"s-{q}", "mock_question_id": q, "pyq_stimulus_id": "pst-1", "display_order": 1}
        for q in ("q1", "q3")
    ]
    rows = svc.select_rollup_practice_rows(sb, exam_id=EXAM, target_id=TOPIC, limit=10)
    assert [r["id"] for r in rows] == ["q1", "q3", "q2"]
