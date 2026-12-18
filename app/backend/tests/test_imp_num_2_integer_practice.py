"""IMP-NUM-2 — authored integer (type-in) questions in topic practice.

  * a topic launch over MCQ and integer authored rows serves both; the integer
    snapshot freezes ``numeric_answer`` and no options, and ``get_attempt``
    withholds the key;
  * an integer row with a missing or invalid ``numeric_answer`` is skipped by
    selection, readiness and the topic count, and never served;
  * a PYQ-keyed integer row stays unservable;
  * MCQ-only launches are unchanged;
  * grading takes a value exactly on the tolerance edge as correct
    (12.45 against 12.5 ± 0.05), with tolerance 0 still an exact match;
  * the IPL-2 check route grades an integer question and returns its spec;
  * generated mocks stay MCQ-only.
"""
from __future__ import annotations

import copy
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import mock_engine as mock_engine_api
from app.core.auth import get_current_user
from app.exam_intelligence.diagnostics import _SELECTABLE_QUESTION_TYPES
from app.study_os import mock_engine as engine
from app.study_os import pyq_practice as svc
from app.study_os.mock_blueprint_selection import _exam_base_pool
from tests.study_os.test_authored_pool_scope import SEBI, SUBJ_COST, T_COST, T_CA, SUBJ_CA, _authored, _db, _pyq

SPEC = {"value": 12.5, "tolerance": 0.05}


def _int(qid: str, numeric_answer=SPEC, topic=T_COST, subject=SUBJ_COST, **over) -> dict:
    return _authored(
        qid, topic, subject, question_type="integer", correct_option_id=None,
        numeric_answer=copy.deepcopy(numeric_answer), **over,
    )


def _mixed() -> list[dict]:
    return [
        _authored("a-mcq-1", T_COST, SUBJ_COST),
        _int("a-int-1"),
        _authored("a-mcq-2", T_COST, SUBJ_COST),
        _int("a-int-2", {"value": 42, "tolerance": 0}),
    ]


def _sb(bank):
    sb = _db(copy.deepcopy(bank))
    # Integer rows carry no options (IMP-NUM-1 import shape).
    sb.db["mock_question_options"] = [
        o for o in sb.db["mock_question_options"]
        if not o["question_id"].startswith("a-int") and not o["question_id"].startswith("bad")
    ]
    return sb


def _response(sb, attempt_id, qid):
    return next(
        r for r in sb.db["mock_attempt_responses"]
        if r["attempt_id"] == attempt_id and r["question_id"] == qid
    )


# ── serving ──────────────────────────────────────────────────────────────────

def test_topic_launch_serves_mcq_and_integer_rows():
    sb = _sb(_mixed())
    res = svc.start_pyq_practice(sb, user_id="u1", mode="topic", target_id=T_COST, exam_id=SEBI)
    assert res["outcome"] == "ready" and res["question_count"] == 4

    snap = _response(sb, res["attempt_id"], "a-int-1")["question_snapshot"]
    assert snap["question_type"] == "integer"
    assert snap["numeric_answer"] == {"value": 12.5, "tolerance": 0.05}
    assert not snap.get("options")
    assert snap["correct_option_id"] is None
    mcq = _response(sb, res["attempt_id"], "a-mcq-1")["question_snapshot"]
    assert mcq["options"] and mcq["correct_option_id"] == "opt-a-mcq-1-1"
    assert mcq["numeric_answer"] is None


def test_get_attempt_withholds_the_integer_key():
    sb = _sb(_mixed())
    res = svc.start_pyq_practice(sb, user_id="u1", mode="topic", target_id=T_COST, exam_id=SEBI)
    state = engine.get_attempt(sb, "u1", res["attempt_id"])
    q = next(x for x in state["questions"] if x["question_id"] == "a-int-1")
    assert q["question_type"] == "integer"
    assert q["options"] == []
    assert q["numeric_answer"] is None  # the learner's own (unsaved) answer
    blob = json.dumps(q)
    assert "12.5" not in blob and "tolerance" not in blob and "correct" not in blob


def test_readiness_and_counts_include_valid_integer_rows():
    sb = _sb(_mixed())
    assert svc.practiceable_topic_ids(sb, exam_id=SEBI, topic_ids=[T_COST]) == {T_COST}
    assert svc.authored_topic_counts(sb, exam_id=SEBI, topic_ids=[T_COST]) == {T_COST: 4}


_BAD = [
    ("bad-none", None),
    ("bad-text", "twelve"),
    ("bad-value", {"value": "x", "tolerance": 0}),
    ("bad-missing", {"tolerance": 0.1}),
    ("bad-bool", True),
    ("bad-inf", {"value": "inf", "tolerance": 0}),
    ("bad-nan", {"value": "nan", "tolerance": 0}),
    ("bad-list", [12.5]),
]


def test_integer_rows_without_a_valid_numeric_answer_are_skipped(caplog):
    bank = _mixed() + [_int(qid, na) for qid, na in _BAD]
    sb = _sb(bank)
    with caplog.at_level("WARNING", logger=svc.logger.name):
        ids = [r["id"] for r in svc.select_practice_rows(
            sb, mode="topic", exam_id=SEBI, target_id=T_COST, limit=50)]
    assert sorted(ids) == ["a-int-1", "a-int-2", "a-mcq-1", "a-mcq-2"]
    assert any(f"skipped {len(_BAD)} authored integer row(s)" in m for m in caplog.messages)

    # Readiness and the topic count judge the same servable pool...
    assert svc.practiceable_topic_ids(sb, exam_id=SEBI, topic_ids=[T_COST]) == {T_COST}
    assert svc.authored_topic_counts(sb, exam_id=SEBI, topic_ids=[T_COST]) == {T_COST: 4}
    # ...and the launch freezes only servable rows.
    res = svc.start_pyq_practice(sb, user_id="u1", mode="topic", target_id=T_COST, exam_id=SEBI)
    assert res["question_count"] == 4


def test_topic_of_only_invalid_integer_rows_is_empty():
    sb = _sb([_int(qid, na) for qid, na in _BAD])
    assert svc.practiceable_topic_ids(sb, exam_id=SEBI, topic_ids=[T_COST]) == set()
    assert svc.authored_topic_counts(sb, exam_id=SEBI, topic_ids=[T_COST]) == {}
    res = svc.start_pyq_practice(sb, user_id="u1", mode="topic", target_id=T_COST, exam_id=SEBI)
    assert res["outcome"] == "empty_pool"


def test_freeze_still_aborts_on_an_integer_row_with_no_spec():
    # Selection drops such a row; the freeze stays the last-line guard.
    q = _int("bad-none", None)
    with pytest.raises(RuntimeError, match="freeze aborted: 1 snapshot"):
        svc._build_practice_payload(
            ["bad-none"], {"bad-none": q}, exam_id=SEBI, exam_phase_id=None,
            source="pyq_practice", mode="topic", target_id=T_COST,
        )


def test_pyq_integer_row_stays_unservable():
    row = {**_pyq("p-int", SEBI, T_COST), "question_type": "integer",
           "correct_option_id": None, "numeric_answer": SPEC}
    assert svc._snapshot_ready(row) is False
    assert svc._snapshot_ready(_int("a-int-1")) is True


# ── MCQ unchanged ────────────────────────────────────────────────────────────

def _frozen(sb, attempt_id):
    return {
        r["question_id"]: r["question_snapshot"]
        for r in sb.db["mock_attempt_responses"] if r["attempt_id"] == attempt_id
    }


def test_mcq_only_launch_is_unchanged_by_integer_rows_elsewhere():
    mcq_only = [_authored("a-mcq-1", T_COST, SUBJ_COST), _authored("a-mcq-2", T_COST, SUBJ_COST)]
    plain = _sb(mcq_only)
    with_int = _sb(mcq_only + [_int("a-int-ca", topic=T_CA, subject=SUBJ_CA)])
    a = svc.start_pyq_practice(plain, user_id="u1", mode="topic", target_id=T_COST, exam_id=SEBI)
    b = svc.start_pyq_practice(with_int, user_id="u1", mode="topic", target_id=T_COST, exam_id=SEBI)
    assert _frozen(plain, a["attempt_id"]) == _frozen(with_int, b["attempt_id"])
    snap = _frozen(plain, a["attempt_id"])["a-mcq-1"]
    assert snap == engine._question_snapshot(
        {**mcq_only[0], "options": snap["options"]},
        marks_per_correct=svc._MARKS_PER_CORRECT, marks_per_wrong=svc._MARKS_PER_WRONG,
        section_index=0, section_name=snap["section_name"], freeze_interaction=True,
    )


def test_mcq_freeze_rule_is_unchanged():
    assert svc._snap_servable({"question_type": "mcq", "options": [{"id": "o"}], "correct_option_id": "o"})
    assert not svc._snap_servable({"question_type": "mcq", "options": [], "correct_option_id": "o"})
    assert not svc._snap_servable({"question_type": "mcq", "options": [{"id": "o"}], "correct_option_id": None})
    # An integer type never passes on options alone.
    assert not svc._snap_servable({"question_type": "integer", "options": [{"id": "o"}],
                                   "correct_option_id": "o", "numeric_answer": None})


# ── grading ──────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("value,spec,expected", [
    (12.45, {"value": 12.5, "tolerance": 0.05}, "correct"),
    (12.55, {"value": 12.5, "tolerance": 0.05}, "correct"),
    (12.44, {"value": 12.5, "tolerance": 0.05}, "wrong"),
    (12.56, {"value": 12.5, "tolerance": 0.05}, "wrong"),
    (42, {"value": 42.0, "tolerance": 0.0}, "correct"),
    (42.0, {"value": 42.0, "tolerance": 0.0}, "correct"),
    (43, {"value": 42.0, "tolerance": 0.0}, "wrong"),
    (42.0000001, {"value": 42.0, "tolerance": 0.0}, "wrong"),
    (0.3, {"value": 0.1 + 0.2, "tolerance": 0.0}, "correct"),
])
def test_integer_grading_tolerance_edge(value, spec, expected):
    snap = {"question_type": "integer", "numeric_answer": spec}
    bucket, _ = engine._grade_response(snap, {"numeric_answer": value})
    assert bucket == expected


def test_float_edge_was_lost_without_the_epsilon():
    # The case this PR fixes: the raw comparison misses by float error.
    assert not abs(12.45 - 12.5) <= 0.05


# ── IPL-2 check route ────────────────────────────────────────────────────────

def _client(sb):
    app = FastAPI()
    app.include_router(mock_engine_api.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: {"id": "u1", "sub": "u1"}
    mock_engine_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    return TestClient(app)


@pytest.mark.parametrize("typed,verdict", [(12.45, True), (12.44, False)])
def test_check_route_grades_an_integer_question(typed, verdict):
    sb = _sb(_mixed())
    res = svc.start_pyq_practice(
        sb, user_id="u1", mode="topic", target_id=T_COST, exam_id=SEBI, presentation_mode="practise",
    )
    aid = res["attempt_id"]
    engine.save_answer(sb, "u1", aid, "a-int-1", None, False, 1, 10, numeric_answer=typed)
    resp = _client(sb).post(f"/api/study/mocks/attempts/{aid}/questions/a-int-1/check")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["is_correct"] is verdict
    assert body["numeric_answer_spec"] == {"value": 12.5, "tolerance": 0.05}
    assert body["correct_option_id"] is None


# ── generated mocks: MCQ-only (P3) ───────────────────────────────────────────

def test_generated_mocks_stay_mcq_only():
    assert _SELECTABLE_QUESTION_TYPES == ("mcq",)
    pool = _exam_base_pool(
        _sb(_mixed()), exam_id=SEBI, selectable_statuses=["verified", "published", "live"],
        now_iso="2026-12-18T00:00:00+00:00",
    )
    assert sorted(r["id"] for r in pool) == ["a-mcq-1", "a-mcq-2"]
