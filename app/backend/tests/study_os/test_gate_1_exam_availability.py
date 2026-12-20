"""GATE-1 — GET /api/study/exams/{slug}/availability (read-only, fail-soft)."""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import study_os as study_os_api
from app.core.auth import get_current_user
from app.study_os import exam_availability as svc
from tests.persona_questions._stub import SBStub

SOFT = {
    "exam": None,
    "planner_ready": False,
    "has_pyqs": False,
    "has_mocks": False,
    "related_ready": [],
}


def _exam(eid, slug, name, *, family=None, etype=None, active=True):
    return {
        "id": eid, "slug": slug, "name": name, "exam_family_id": family,
        "exam_type": etype, "is_active": active,
    }


def _db():
    return {
        "exams": [
            _exam("e-target", "rrb-ntpc", "RRB NTPC", family="f-rail", etype="railway"),
            _exam("e-fam", "rrb-group-d", "RRB Group D", family="f-rail", etype="railway"),
            _exam("e-cat", "rrb-alp", "RRB ALP", family="f-other", etype="railway"),
            _exam("e-pop", "ssc-cgl", "SSC CGL", family="f-ssc", etype="ssc"),
            _exam("e-pop2", "ibps-po", "IBPS PO", family="f-bank", etype="banking"),
            _exam("e-notready", "upsc-cse", "UPSC CSE", family="f-rail", etype="railway"),
            _exam("e-retired", "old-exam", "Old Exam", family="f-rail", active=False),
        ],
        "exam_topic_coverage": [
            {"exam_id": e, "reviewer_status": "locked"}
            for e in ("e-fam", "e-cat", "e-pop", "e-pop2", "e-retired")
        ] + [{"exam_id": "e-notready", "reviewer_status": "pending"}],
        "profiles": [
            {"id": "u-1", "target_exam": "e-pop2"},
            {"id": "u-2", "target_exam": "e-pop"},
            {"id": "u-3", "target_exam": "e-pop"},
        ],
    }


@pytest.fixture()
def client(monkeypatch):
    sb = SBStub(_db())
    monkeypatch.setattr(study_os_api, "get_supabase_admin", lambda: sb)
    monkeypatch.setattr(svc, "_has_pyqs", lambda _sb, _eid: True)
    monkeypatch.setattr(svc, "_has_mocks", lambda _sb, _eid: False)
    app = FastAPI()
    app.include_router(study_os_api.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: {"id": "u-1", "role": "user"}
    return TestClient(app), sb


def test_not_ready_exam_reports_facts_and_related_ready(client):
    c, _ = client
    body = c.get("/api/study/exams/rrb-ntpc/availability").json()
    assert body["exam"] == {"id": "e-target", "slug": "rrb-ntpc", "name": "RRB NTPC"}
    assert body["planner_ready"] is False
    assert body["has_pyqs"] is True
    assert body["has_mocks"] is False
    # Same family first, then same category, then the most-targeted ready exam.
    # Never the exam itself, a not-ready exam or a retired one.
    assert [r["slug"] for r in body["related_ready"]] == ["rrb-group-d", "rrb-alp", "ssc-cgl"]
    assert set(body["related_ready"][0]) == {"id", "slug", "name"}


def test_ready_exam_is_planner_ready(client):
    c, _ = client
    body = c.get("/api/study/exams/ssc-cgl/availability").json()
    assert body["planner_ready"] is True
    assert "ssc-cgl" not in [r["slug"] for r in body["related_ready"]]
    assert len(body["related_ready"]) <= svc.RELATED_LIMIT


@pytest.mark.parametrize("slug", ["no-such-exam", "old-exam"])
def test_unknown_or_retired_exam_returns_soft_defaults(client, slug):
    c, _ = client
    r = c.get(f"/api/study/exams/{slug}/availability")
    assert r.status_code == 200
    assert r.json() == SOFT


def test_each_fact_fails_soft_when_its_read_raises(client, monkeypatch):
    c, _ = client

    def boom(*_a, **_k):
        raise RuntimeError("read failed")

    monkeypatch.setattr(svc, "_has_pyqs", boom)
    monkeypatch.setattr(svc, "_has_mocks", boom)
    monkeypatch.setattr(svc, "_related_ready", boom)
    r = c.get("/api/study/exams/rrb-ntpc/availability")
    assert r.status_code == 200
    body = r.json()
    assert body["exam"]["slug"] == "rrb-ntpc"
    assert (body["has_pyqs"], body["has_mocks"], body["related_ready"]) == (False, False, [])


def test_coverage_read_failure_fails_closed(client, monkeypatch):
    c, _ = client
    monkeypatch.setattr(study_os_api, "_locked_coverage_counts", lambda _sb, _ids: None)
    body = c.get("/api/study/exams/ssc-cgl/availability").json()
    assert body["planner_ready"] is False
    assert body["related_ready"] == []


def test_exam_read_failure_returns_soft_defaults(monkeypatch):
    class Broken:
        def table(self, _name):
            raise RuntimeError("db down")

    monkeypatch.setattr(study_os_api, "get_supabase_admin", lambda: Broken())
    app = FastAPI()
    app.include_router(study_os_api.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: {"id": "u-1", "role": "user"}
    r = TestClient(app).get("/api/study/exams/rrb-ntpc/availability")
    assert r.status_code == 200
    assert r.json() == SOFT


def test_popularity_failure_still_ranks_by_family_and_category(client, monkeypatch):
    c, _ = client
    monkeypatch.setattr(svc, "_popularity", lambda *_a, **_k: (_ for _ in ()).throw(RuntimeError()))
    body = c.get("/api/study/exams/rrb-ntpc/availability").json()
    assert [r["slug"] for r in body["related_ready"]][:2] == ["rrb-group-d", "rrb-alp"]


def test_has_mocks_reads_the_mock_options_shape(monkeypatch):
    from app.study_os import generated_mock_attempt as gma

    def options(ready_mode=False, ready_topic=False):
        return {"phases": [{
            "modes": {"full": {"ready": False}, "short": {"ready": ready_mode}},
            "topic_sections": [{"ready": ready_topic}],
        }]}

    for kw, expected in (({}, False), ({"ready_mode": True}, True), ({"ready_topic": True}, True)):
        monkeypatch.setattr(gma, "build_mode_options", lambda _sb, exam_id, _kw=kw: options(**_kw))
        assert svc._has_mocks(object(), "e-1") is expected


def test_availability_writes_nothing(client):
    c, sb = client
    before = {k: [dict(r) for r in v] for k, v in sb.db.items()}
    c.get("/api/study/exams/rrb-ntpc/availability")
    assert sb.db == before
