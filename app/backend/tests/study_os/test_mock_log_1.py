"""MOCK-LOG-1: the manual mock log writes integers to integer columns,
validates totals with a 422, and never 500s on a data refusal.

Live evidence (2026-12-11): POST /api/study/mocks with max_score 200 sent
``total_marks = 200.0`` → PostgREST 22P02 → RuntimeError → 500.
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import canonical as canonical_api
from app.api import study_os as study_os_api
from app.core.auth import get_current_user
from app.study_os import mocks as mocks_service
from tests.persona_questions._stub import SBStub

# The live form that 500'd.
LIVE_FORM = {
    "name": "Test Mock 1",
    "exam_slug": "ssc-cgl-2026",
    "score": 140,
    "max_score": 200,
    "duration_min": 60,
    "attempted": 45,
    "correct": 36,
    "weak_topics": ["Polity", "Modern History"],
    "error_patterns": {"concept": 7, "calc": 3, "time": 7, "misread": 6, "guess": 7},
}

INT_COLUMNS = ("total_marks", "duration_mins", "correct_answers",
               "wrong_answers", "questions_attempted")


def _client(sb) -> TestClient:
    app = FastAPI()
    app.include_router(study_os_api.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: {"id": "user-1"}
    study_os_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    return TestClient(app, raise_server_exceptions=False)


def _assert_int_columns(row: dict) -> None:
    for col in INT_COLUMNS:
        value = row[col]
        assert type(value) is int, f"{col}={value!r} is {type(value).__name__}"
    for v in row["error_patterns"].values():
        assert type(v) is int


# ─────────────────────────── integer coercion ───────────────────────────────
@pytest.mark.parametrize("max_score", [200, 200.0])
def test_service_writes_integral_max_score_as_int(max_score):
    sb = SBStub({})
    payload = {**LIVE_FORM, "max_score": max_score, "duration_min": 60.0,
               "attempted": 45.0, "correct": 36.0,
               "error_patterns": {"concept": 7.0, "calc": 3}}
    mocks_service.create_mock(sb, "user-1", payload)
    row = sb.db["mock_tests"][0]
    assert row["total_marks"] == 200
    assert row["wrong_answers"] == 9
    _assert_int_columns(row)


@pytest.mark.parametrize("max_score", [200, 200.0])
def test_api_live_form_writes_ints(max_score):
    sb = SBStub({})
    r = _client(sb).post("/api/study/mocks", json={**LIVE_FORM, "max_score": max_score})
    assert r.status_code == 200, r.text
    row = sb.db["mock_tests"][0]
    assert row["total_marks"] == 200
    assert row["scored_marks"] == 140
    _assert_int_columns(row)


def test_fractional_score_is_kept_for_numeric_column():
    sb = SBStub({})
    r = _client(sb).post("/api/study/mocks", json={**LIVE_FORM, "score": 139.33})
    assert r.status_code == 200, r.text
    assert sb.db["mock_tests"][0]["scored_marks"] == 139.33


# ─────────────────────────── 422 validation ─────────────────────────────────
@pytest.mark.parametrize("field,value", [
    ("max_score", 200.5),
    ("duration_min", 60.5),
    ("attempted", 45.5),
    ("correct", 36.2),
    ("max_score", -1),
    ("score", -0.5),
])
def test_api_rejects_non_integral_or_negative_with_422(field, value):
    sb = SBStub({})
    r = _client(sb).post("/api/study/mocks", json={**LIVE_FORM, field: value})
    assert r.status_code == 422, r.text
    assert field in r.text
    assert sb.db.get("mock_tests", []) == []


def test_api_rejects_fractional_error_pattern_count():
    sb = SBStub({})
    r = _client(sb).post(
        "/api/study/mocks",
        json={**LIVE_FORM, "error_patterns": {"concept": 2.5}},
    )
    assert r.status_code == 422
    assert sb.db.get("mock_tests", []) == []


def test_service_rejects_fractional_max_score():
    with pytest.raises(mocks_service.MockValidationError) as ei:
        mocks_service.create_mock(SBStub({}), "user-1", {**LIVE_FORM, "max_score": 200.5})
    assert ei.value.field == "max_score"


def test_score_above_max_score_is_422():
    sb = SBStub({})
    r = _client(sb).post("/api/study/mocks", json={**LIVE_FORM, "score": 201})
    assert r.status_code == 422
    assert "score can't exceed max_score" in r.text
    assert sb.db.get("mock_tests", []) == []
    with pytest.raises(mocks_service.MockValidationError):
        mocks_service.create_mock(SBStub({}), "user-1", {**LIVE_FORM, "score": 201})


def test_correct_above_attempted_is_422():
    sb = SBStub({})
    r = _client(sb).post("/api/study/mocks", json={**LIVE_FORM, "correct": 46})
    assert r.status_code == 422
    assert "correct can't exceed attempted" in r.text
    assert sb.db.get("mock_tests", []) == []
    with pytest.raises(mocks_service.MockValidationError):
        mocks_service.create_mock(SBStub({}), "user-1", {**LIVE_FORM, "correct": 46})


# ─────────────────────────── weak topics free text ──────────────────────────
def test_weird_weak_topics_text_is_saved_not_500():
    sb = SBStub({})
    weird = [
        "  Polity  ", "", "   ", "Modern\x00 History", "polity",
        "Ūrdu → ঝড় 🌪️ \"quotes\" ' ; DROP TABLE x; --", "x" * 500,
        "tab\tand\nnewline",
    ] + [f"t{i}" for i in range(40)]
    r = _client(sb).post("/api/study/mocks", json={**LIVE_FORM, "weak_topics": weird})
    assert r.status_code == 200, r.text
    saved = sb.db["mock_tests"][0]["weak_topics"]
    assert saved[0] == "Polity"
    assert "Modern History" in saved
    assert "polity" not in saved  # case-insensitive duplicate dropped
    assert all(s and len(s) <= mocks_service.WEAK_TOPIC_MAX_LEN for s in saved)
    assert len(saved) == mocks_service.WEAK_TOPIC_MAX_ITEMS
    assert all("\x00" not in s and "\n" not in s for s in saved)


def test_weak_topics_accepts_comma_separated_string():
    sb = SBStub({})
    r = _client(sb).post(
        "/api/study/mocks", json={**LIVE_FORM, "weak_topics": "Polity, , Geography ,"}
    )
    assert r.status_code == 200, r.text
    assert sb.db["mock_tests"][0]["weak_topics"] == ["Polity", "Geography"]


# ─────────────────────────── DB refusal → 422 ───────────────────────────────
class _APIError(Exception):
    """Shape of postgrest.exceptions.APIError (code/message/details/hint)."""

    def __init__(self, code, message, details=None, hint=None):
        super().__init__(message)
        self.code, self.message, self.details, self.hint = code, message, details, hint


class _RaisingSB:
    def __init__(self, exc):
        self.exc = exc

    def table(self, _name):
        return self

    def insert(self, _row):
        return self

    def execute(self):
        raise self.exc


def test_db_type_error_is_422_with_field_not_500():
    exc = _APIError("22P02", 'invalid input syntax for type integer: "200"')
    r = _client(_RaisingSB(exc)).post("/api/study/mocks", json=LIVE_FORM)
    assert r.status_code == 422, r.text
    body = r.json()["detail"]
    assert body["error"] == "invalid_mock"
    assert body["field"] == "total_marks"


def test_db_not_null_error_names_the_column():
    exc = _APIError("23502", 'null value in column "title" of relation "mock_tests" violates not-null constraint')
    r = _client(_RaisingSB(exc)).post("/api/study/mocks", json=LIVE_FORM)
    assert r.status_code == 422
    assert r.json()["detail"]["field"] == "title"


def test_unexpected_db_failure_stays_500():
    r = _client(_RaisingSB(_APIError("08006", "connection failure"))).post(
        "/api/study/mocks", json=LIVE_FORM
    )
    assert r.status_code == 500
    r = _client(_RaisingSB(ConnectionError("boom"))).post("/api/study/mocks", json=LIVE_FORM)
    assert r.status_code == 500


# ─────────────────────────── review path ────────────────────────────────────
def test_review_topic_breakdowns_integral_floats_are_stored_as_ints():
    sb = SBStub({
        "mock_tests": [{"id": "m1", "user_id": "u-1", "test_name": "M1",
                        "source_type": "manual_log"}],
        "topics": [{"id": "t1", "name": "Percentage", "subject_id": "s1"}],
        "profiles": [{"id": "u-1"}],
    })
    app = FastAPI()
    app.include_router(canonical_api.router, prefix="/api")
    canonical_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    app.dependency_overrides[get_current_user] = lambda: {"id": "u-1", "role": "user"}
    r = TestClient(app).post(
        "/api/study/mocks/m1/review",
        json={
            "review_status": "reviewed",
            "correct_answers": 8.0,
            "topic_breakdowns": [{
                "topic_id": "t1", "total_questions": 10.0, "correct_answers": 8.0,
                "wrong_answers": 2.0, "skipped_questions": 0.0,
                "error_types": {"concept_gap": 2.0},
            }],
        },
    )
    assert r.status_code == 200, r.text
    assert type(sb.db["mock_tests"][0]["correct_answers"]) is int
    bd = sb.db["mock_topic_breakdowns"][0]
    for col in ("total_questions", "correct_answers", "wrong_answers", "skipped_questions"):
        assert type(bd[col]) is int, f"{col}={bd[col]!r}"
    assert bd["error_types"] == {"concept_gap": 2}
    assert type(bd["error_types"]["concept_gap"]) is int
    assert sb.db["mock_tests"][0]["error_types"] == {"concept_gap": 2}
