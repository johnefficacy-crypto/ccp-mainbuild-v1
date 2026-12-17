"""CAT-ENG-3 (CE3-b) — ``authored_count`` on ``GET /api/study/topics``.

The count is the number of authored bank rows the topic-practice launch would
serve for the learner's exam and tier, computed by the launch's own read
(``pyq_practice.authored_topic_counts`` → ``_authored_rows_for_targets``). It is
additive: every existing field keeps its value. A failed read counts 0.
"""
from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import study_os as study_os_api
from app.core.auth import get_current_user
from app.study_os import pyq_practice as svc
from tests.persona_questions._stub import SBStub
from tests.study_os.test_authored_body_agnostic_tier import (
    S_COST,
    S_HIST,
    S_QA,
    SEBI,
    SSC,
    SSC_SLUG,
    T_HIST,
    T_IFSCA,
    T_QA,
    T_QA_SEBI,
    _authored,
    _seed,
)

_EXISTING_KEYS = {
    "subject_id", "subject", "topic_id", "topic", "parent_topic_id", "topic_level",
    "mastery_score", "exam_priority_score", "is_high_yield", "verified_pyq_count",
    "revision_due", "error_pattern_count", "next_action", "evidence_count", "trust_status",
}


def _db(bank=None, *, exam=SSC) -> SBStub:
    seed = _seed(bank)
    names = {SSC: SSC_SLUG, SEBI: "sebi-grade-a"}
    for e in seed["exams"]:
        e.update({"name": e["slug"], "exam_type": "recruitment", "is_active": True})
    seed["profiles"] = [{"id": "u-1", "target_exam": names[exam]}]
    topic_names = {T_QA: "Quantifiers", T_QA_SEBI: "Keyed SEBI", T_IFSCA: "Keyed IFSCA", T_HIST: "History"}
    for t in seed["topics"]:
        t.update({"name": topic_names.get(t["id"], t["id"]), "is_active": True})
    for s in seed["subjects"]:
        s["name"] = s["slug"]
    seed["exam_topic_coverage"] = [
        {"id": f"cov-{i}", "exam_id": exam, "topic_id": tid, "exam_priority_score": 50,
         "is_high_yield": False, "confidence_score": 0.8, "reviewer_status": "locked"}
        for i, tid in enumerate((T_QA, T_QA_SEBI, T_IFSCA, T_HIST))
    ]
    seed["user_topic_mastery"] = []
    return SBStub(seed)


def _items(sb, exam=SSC) -> dict[str, dict]:
    app = FastAPI()
    app.include_router(study_os_api.router, prefix="/api")
    study_os_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    app.dependency_overrides[get_current_user] = lambda: {"id": "u-1", "role": "user"}
    r = TestClient(app).get(f"/api/study/topics?exam_id={exam}")
    assert r.status_code == 200
    return {it["topic_id"]: it for it in r.json()["items"]}


def test_authored_only_topic_counts_above_zero():
    by_id = _items(_db())
    assert by_id[T_QA]["verified_pyq_count"] == 0
    assert by_id[T_QA]["authored_count"] == 2  # foundation + untiered (SSC is foundation)


def test_keyed_topic_for_another_exam_counts_zero():
    by_id = _items(_db())
    assert by_id[T_IFSCA]["authored_count"] == 0  # keyed [ifsca], learner is SSC
    assert by_id[T_QA_SEBI]["authored_count"] == 0  # keyed [sebi]
    assert by_id[T_HIST]["authored_count"] == 0  # not body-agnostic for SSC


def test_tier_rule_matches_the_launch():
    for exam in (SSC, SEBI):
        sb = _db(exam=exam)
        launch = svc.select_practice_rows(sb, mode="topic", exam_id=exam, target_id=T_QA, limit=100)
        assert _items(sb, exam)[T_QA]["authored_count"] == len(launch) == 2
    # SEBI (officer) gets its own tier + untiered; the keyed SEBI topic counts too.
    by_id = _items(_db(exam=SEBI), SEBI)
    assert by_id[T_QA_SEBI]["authored_count"] == 1


def test_unpublished_rows_are_not_counted():
    bank = [
        _authored("qa-f", T_QA, S_QA, "foundation"),
        {**_authored("qa-draft", T_QA, S_QA, "foundation"), "reviewer_status": "draft"},
        {**_authored("qa-pending", T_QA, S_QA, "foundation"), "reviewer_status": "pending"},
        {**_authored("qa-expired", T_QA, S_QA, "foundation"), "valid_until": "2001-01-01T00:00:00+00:00"},
        _authored("cost", T_IFSCA, S_COST, "officer"),
        _authored("hist", T_HIST, S_HIST, "foundation"),
    ]
    assert _items(_db(bank))[T_QA]["authored_count"] == 1


def test_failed_bank_read_fails_closed_and_logs(caplog):
    sb = _db()
    real = sb.table

    def table(name):
        if name == "mock_question_bank":
            raise RuntimeError("boom")
        return real(name)

    sb.table = table  # type: ignore[method-assign]
    with caplog.at_level(logging.WARNING):
        by_id = _items(sb)
    assert set(by_id) == {T_QA, T_QA_SEBI, T_IFSCA, T_HIST}
    assert all(it["authored_count"] == 0 for it in by_id.values())
    assert any("read failed" in r.getMessage() for r in caplog.records)


def test_helper_failure_is_caught_and_logged(monkeypatch, caplog):
    def boom(*_a, **_k):
        raise RuntimeError("boom")

    monkeypatch.setattr(svc, "_authored_rows_for_targets", boom)
    with caplog.at_level(logging.WARNING):
        assert svc.authored_topic_counts(_db(), exam_id=SSC, topic_ids=[T_QA]) == {}
    assert any("authored topic counts read failed" in r.getMessage() for r in caplog.records)


def test_existing_fields_are_unchanged(monkeypatch):
    with_count = _items(_db())
    monkeypatch.setattr(svc, "authored_topic_counts", lambda *a, **k: {})
    without = _items(_db())
    for tid, item in with_count.items():
        assert set(item) == _EXISTING_KEYS | {"authored_count"}
        assert {k: v for k, v in item.items() if k != "authored_count"} == {
            k: v for k, v in without[tid].items() if k != "authored_count"
        }


def test_count_is_one_batched_read_not_per_topic():
    sb = _db()
    calls = []
    real = sb.table

    def table(name):
        if name == "mock_question_bank":
            calls.append(name)
        return real(name)

    sb.table = table  # type: ignore[method-assign]
    svc.authored_topic_counts(sb, exam_id=SSC, topic_ids=[T_QA, T_QA_SEBI, T_IFSCA, T_HIST])
    # one read per level column (topic_id, microtopic_id) for the whole batch
    assert len(calls) == 2
