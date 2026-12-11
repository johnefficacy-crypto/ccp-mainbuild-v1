"""SPINE-1 — review-route recompute raises; topic-recovery reads real columns."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import canonical as canonical_api
from app.api import study_os as study_os_api
from app.core.auth import get_current_user
from app.study_os import mastery as mastery_mod
from tests.persona_questions._stub import SBStub


def _canonical_client(sb: SBStub) -> TestClient:
    app = FastAPI()
    app.include_router(canonical_api.router, prefix="/api")
    canonical_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    app.dependency_overrides[get_current_user] = lambda: {"id": "u-1", "role": "user"}
    return TestClient(app)


def _review_db() -> dict:
    return {
        "mock_tests": [{"id": "m1", "user_id": "u-1", "exam_id": "exam-1", "test_name": "M1", "source_type": "manual_log"}],
        "study_plans": [{"id": "p1", "user_id": "u-1", "status": "active"}],
        "topics": [{"id": "t1", "name": "Percentage", "subject_id": "s1"}],
        "profiles": [{"id": "u-1"}],
    }


def test_review_returns_error_when_mastery_recompute_fails(monkeypatch):
    def _boom(_sb, _uid):
        raise RuntimeError("recompute exploded")

    monkeypatch.setattr(mastery_mod, "recompute_topic_error_patterns", _boom)
    sb = SBStub(_review_db())
    r = _canonical_client(sb).post(
        "/api/study/mocks/m1/review",
        json={"review_status": "reviewed", "topic_breakdowns": [{"topic_id": "t1", "wrong_answers": 2}]},
    )
    assert r.status_code == 503
    assert r.json()["detail"]["error"] == "mastery_recompute_failed"


def test_review_succeeds_when_recompute_succeeds():
    sb = SBStub(_review_db())
    r = _canonical_client(sb).post(
        "/api/study/mocks/m1/review",
        json={"review_status": "reviewed", "topic_breakdowns": [{"topic_id": "t1", "wrong_answers": 2}]},
    )
    assert r.status_code == 200


def test_topic_recovery_returns_names_and_after_values():
    sb = SBStub({
        "topics": [
            {"id": "t-a", "name": "Percentage"},
            {"id": "t-b", "name": "Profit and Loss"},
            {"id": "t-other", "name": "Unrelated"},
        ],
        "user_topic_mastery_audit": [
            {"id": "1", "user_id": "u-1", "topic_id": "t-a", "at": "2026-12-01T10:00:00+00:00",
             "before_mastery_db": 50, "after_mastery_db": 58.5, "delta_applied_db": 8.5, "reason": "mock_submit"},
            {"id": "2", "user_id": "u-1", "topic_id": "t-b", "at": "2026-12-02T10:00:00+00:00",
             "before_mastery_db": 50, "after_mastery_db": 44.0, "delta_applied_db": -6, "reason": "mock_submit"},
            {"id": "3", "user_id": "u-1", "topic_id": "t-a", "at": "2026-12-03T10:00:00+00:00",
             "before_mastery_db": 58.5, "after_mastery_db": 64.0, "delta_applied_db": 5.5, "reason": "mock_submit"},
            {"id": "4", "user_id": "u-2", "topic_id": "t-other", "at": "2026-12-03T10:00:00+00:00",
             "before_mastery_db": 50, "after_mastery_db": 10.0, "delta_applied_db": -40, "reason": "mock_submit"},
        ],
    })
    app = FastAPI()
    app.include_router(study_os_api.router, prefix="/api")
    study_os_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    app.dependency_overrides[get_current_user] = lambda: {"id": "u-1", "role": "user"}
    r = TestClient(app).get("/api/study/reports/topic-recovery")
    assert r.status_code == 200
    items = {i["topic_id"]: i for i in r.json()["items"]}
    assert set(items) == {"t-a", "t-b"}
    assert items["t-a"]["name"] == "Percentage"
    assert items["t-b"]["name"] == "Profit and Loss"
    assert items["t-a"]["mastery_history"] == [
        {"at": "2026-12-01T10:00:00+00:00", "mastery_db": 58.5},
        {"at": "2026-12-03T10:00:00+00:00", "mastery_db": 64.0},
    ]
    assert items["t-b"]["mastery_history"] == [{"at": "2026-12-02T10:00:00+00:00", "mastery_db": 44.0}]
