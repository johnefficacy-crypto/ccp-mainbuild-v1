"""TREND-1 — mock mode on mock_tests; score trends and planner drift read full mocks.

Covers: effective_mode for every blueprint source incl. NULL-mode legacy rows;
the compat-row writer stamps the mode of each generated mode; the planner drift
trigger ignores low-scoring short / topic mocks; the weekly-review trend and
both trend endpoints default to full, and ``mode=short`` returns only short.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import study_os as study_os_api
from app.core.auth import get_current_user
from app.study_os import mock_engine as engine
from app.study_os import mock_trend_mode as mtm
from app.study_os import mocks as mocks_service
from app.study_os import planner
from app.study_os import weekly_review
from tests.persona_questions._stub import SBStub

USER = "u-1"


def _ts(minutes_ago: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)).isoformat()


def _mock(mid, pct, minutes_ago, *, mode=None, attempt_id=None, name=None):
    return {
        "id": mid,
        "user_id": USER,
        "test_name": name or mid,
        "title": name or mid,
        "scored_marks": pct,
        "total_marks": 100,
        "attempted_at": _ts(minutes_ago),
        "mode": mode,
        "mock_attempt_id": attempt_id,
        "review_state": "unreviewed",
    }


# ── effective_mode ──────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("exam_realistic", "full"),
        ("pyq_practice_paper", "full"),
        ("pyq_practice_section", "topic"),
        ("pyq_practice_topic", "topic"),
        ("personalized", "full"),
        ("something_new", "full"),
        (None, "full"),
        (42, "full"),
    ],
)
def test_mode_for_source(source, expected):
    assert mtm.mode_for_source(source) == expected


@pytest.mark.parametrize("mode", ["full", "short", "topic", "adaptive"])
def test_effective_mode_prefers_stored_column(mode):
    snap = {"mode": "topic", "source": "pyq_practice_topic"}
    assert mtm.effective_mode({"mode": mode}, snap) == mode


@pytest.mark.parametrize(
    ("snapshot", "expected"),
    [
        ({"source": "exam_realistic", "mode": "short"}, "short"),  # MOCK-FIX-2 record
        ({"source": "exam_realistic", "mode": "topic"}, "topic"),
        ({"source": "exam_realistic"}, "full"),
        ({"source": "pyq_practice_paper"}, "full"),
        ({"source": "pyq_practice_topic"}, "topic"),
        ({"source": "pyq_practice_section"}, "topic"),
        ({"slug": "manual-template", "name": "Template mock"}, "full"),  # template mock
        ({"source": "exam_realistic", "mode": "bogus"}, "full"),
        ({}, "full"),
    ],
)
def test_effective_mode_null_legacy_row_derives_from_attempt(snapshot, expected):
    row = {"id": "m", "mode": None, "mock_attempt_id": "a"}
    assert mtm.effective_mode(row, snapshot) == expected


def test_effective_mode_reads_mock_attempts_row_snapshot():
    assert mtm.effective_mode({"template_snapshot": {"source": "pyq_practice_topic"}}) == "topic"
    assert mtm.effective_mode({"template_snapshot": {"mode": "short"}}) == "short"


def test_effective_mode_manual_log_and_unknown_is_full():
    assert mtm.effective_mode({"mode": None, "source_type": "manual_log"}) == "full"
    assert mtm.effective_mode({}) == "full"
    assert mtm.effective_mode(None) == "full"
    assert mtm.effective_mode({"mode": "nonsense"}) == "full"


def test_parse_trend_mode():
    assert mtm.parse_trend_mode(None) == "full"
    assert mtm.parse_trend_mode("") == "full"
    assert mtm.parse_trend_mode("short") == "short"
    with pytest.raises(ValueError):
        mtm.parse_trend_mode("weekly")


def test_with_effective_modes_batches_legacy_rows_from_attempts():
    sb = SBStub({
        "mock_attempts": [
            {"id": "a-short", "template_snapshot": {"source": "exam_realistic", "mode": "short"}},
            {"id": "a-topic", "template_snapshot": {"source": "pyq_practice_topic"}},
        ],
    })
    rows = [
        {"id": "m1", "mode": None, "mock_attempt_id": "a-short"},
        {"id": "m2", "mode": None, "mock_attempt_id": "a-topic"},
        {"id": "m3", "mode": None, "mock_attempt_id": None},  # manual log
        {"id": "m4", "mode": "full", "mock_attempt_id": "a-short"},  # column wins
    ]
    out = mtm.with_effective_modes(sb, rows)
    assert [r["effective_mode"] for r in out] == ["short", "topic", "full", "full"]


def test_with_effective_modes_read_failure_falls_back_to_full():
    class _Boom:
        def table(self, _name):
            raise RuntimeError("db down")

    out = mtm.with_effective_modes(_Boom(), [{"id": "m1", "mock_attempt_id": "a"}])
    assert out[0]["effective_mode"] == "full"


# ── compat writer ───────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("snapshot", "expected"),
    [
        ({"name": "G", "source": "exam_realistic", "mode": "full", "generated": True}, "full"),
        ({"name": "G", "source": "exam_realistic", "mode": "short", "generated": True}, "short"),
        ({"name": "G", "source": "exam_realistic", "mode": "topic", "generated": True}, "topic"),
        ({"name": "P", "source": "pyq_practice_paper"}, "full"),
        ({"name": "P", "source": "pyq_practice_topic"}, "topic"),
        ({"name": "T", "slug": "tmpl", "duration_sec": 600}, "full"),
    ],
)
def test_compat_writer_sets_mode(snapshot, expected):
    sb = SBStub({"mock_tests": [], "mock_attempt_jobs": []})
    attempt = {"id": "att-1", "template_snapshot": snapshot}
    engine._emit_mock_tests_row(
        sb, USER, attempt, score_raw=10, max_score=20, total_correct=10,
        total_wrong=0, total_q=20, submitted_at=_ts(0),
    )
    (row,) = sb.db["mock_tests"]
    assert row["mode"] == expected


@pytest.mark.parametrize("mode", ["full", "short", "topic"])
def test_retry_compat_writer_sets_mode(mode):
    sb = SBStub({
        "mock_tests": [],
        "mock_attempt_jobs": [],
        "mock_attempt_responses": [{"attempt_id": "att-9", "question_snapshot": {"marks": 2}}],
        "mock_attempts": [{
            "id": "att-9", "user_id": USER, "status": "submitted", "score_raw": 2,
            "total_correct": 1, "total_wrong": 0, "submitted_at": _ts(0),
            "template_snapshot": {"name": "G", "source": "exam_realistic", "mode": mode},
        }],
    })
    engine._retry_emit_mock_tests_row(sb, "att-9")
    (row,) = sb.db["mock_tests"]
    assert row["mode"] == mode


# ── planner drift trigger ───────────────────────────────────────────────────


def test_drift_trigger_ignores_low_scoring_short_and_topic_mocks():
    # Four steady full mocks (~70%) and, most recently, two disastrous short /
    # topic mocks — one with the column, one legacy row resolved via its attempt.
    sb = SBStub({
        "mock_tests": [
            _mock("s1", 10, 1, mode="short"),
            _mock("t1", 12, 2, mode=None, attempt_id="a-topic"),
            _mock("f1", 71, 3, mode="full"),
            _mock("f2", 70, 4, mode="full"),
            _mock("f3", 70, 5, mode=None),  # manual log → full
            _mock("f4", 71, 6, mode=None, attempt_id="a-full"),
        ],
        "mock_attempts": [
            {"id": "a-topic", "template_snapshot": {"source": "pyq_practice_topic"}},
            {"id": "a-full", "template_snapshot": {"source": "exam_realistic"}},
        ],
    })
    assert planner._mock_drift_trigger(sb, USER) is None


def test_drift_trigger_still_fires_on_full_mock_drop():
    sb = SBStub({
        "mock_tests": [
            _mock("s1", 95, 1, mode="short"),  # a great short mock does not mask it
            _mock("f1", 40, 2, mode="full"),
            _mock("f2", 42, 3, mode="full"),
            _mock("f3", 75, 4, mode="full"),
            _mock("f4", 76, 5, mode="full"),
        ],
    })
    trig = planner._mock_drift_trigger(sb, USER)
    assert trig is not None and trig["code"] == "mock_score_drift"
    assert trig["evidence"]["recent_avg_pct"] == 41.0
    assert trig["evidence"]["prior_avg_pct"] == 75.5


def test_drift_trigger_needs_four_full_mocks():
    sb = SBStub({
        "mock_tests": [
            _mock("s1", 10, 1, mode="short"),
            _mock("s2", 10, 2, mode="topic"),
            _mock("f1", 80, 3, mode="full"),
            _mock("f2", 80, 4, mode="full"),
            _mock("f3", 80, 5, mode="full"),
        ],
    })
    assert planner._mock_drift_trigger(sb, USER) is None


# ── weekly review trend ─────────────────────────────────────────────────────


def test_weekly_review_trend_default_excludes_short_and_topic():
    sb = SBStub({
        "mock_tests": [
            _mock("f1", 60, 30, mode="full"),
            _mock("s1", 20, 20, mode="short"),
            _mock("t1", 25, 10, mode=None, attempt_id="a-topic"),
            _mock("f2", 70, 5, mode="full"),
        ],
        "mock_attempts": [
            {"id": "a-topic", "template_snapshot": {"source": "pyq_practice_section"}},
        ],
    })
    trend = weekly_review._mock_trend_history(sb, USER, date.today(), weeks=6)
    assert [p["id"] for p in trend] == ["f1", "f2"]


# ── trend endpoints ─────────────────────────────────────────────────────────


@pytest.fixture
def client(monkeypatch):
    state: dict = {}
    app = FastAPI()
    app.include_router(study_os_api.router, prefix="/api")
    monkeypatch.setattr(study_os_api, "get_supabase_admin", lambda: state["sb"])
    app.dependency_overrides[get_current_user] = lambda: {"id": USER, "role": "user"}
    return TestClient(app), state


def _attempt(aid, pct, minutes_ago, snapshot):
    return {
        "id": aid, "user_id": USER, "status": "submitted", "submitted_at": _ts(minutes_ago),
        "score_percentage": pct, "total_correct": 1, "total_wrong": 1,
        "template_snapshot": snapshot,
    }


def _attempts_sb():
    return SBStub({"mock_attempts": [
        _attempt("full-1", 70, 40, {"source": "exam_realistic", "mode": "full"}),
        _attempt("short-1", 20, 30, {"source": "exam_realistic", "mode": "short"}),
        _attempt("topic-1", 30, 20, {"source": "pyq_practice_topic"}),
        _attempt("tmpl-1", 65, 10, {"slug": "tmpl"}),
    ]})


def test_reports_mock_trend_defaults_to_full(client):
    c, state = client
    state["sb"] = _attempts_sb()
    body = c.get("/api/study/reports/mock-trend?days=90").json()
    assert body["mode"] == "full"
    assert [i["attempt_id"] for i in body["items"]] == ["full-1", "tmpl-1"]
    assert {i["mode"] for i in body["items"]} == {"full"}


def test_reports_mock_trend_mode_short_returns_only_short(client):
    c, state = client
    state["sb"] = _attempts_sb()
    body = c.get("/api/study/reports/mock-trend?mode=short").json()
    assert [i["attempt_id"] for i in body["items"]] == ["short-1"]
    assert body["items"][0]["mode"] == "short"


def test_reports_mock_trend_rejects_unknown_mode(client):
    c, state = client
    state["sb"] = _attempts_sb()
    assert c.get("/api/study/reports/mock-trend?mode=weekly").status_code == 422


TARGET_EXAM = "11111111-1111-4111-8111-111111111111"


def _mock_tests_sb():
    # MOCKS-UX-1: the list route's trend is the target exam's mocks, so every
    # row here belongs to it; the mode split below is what this file tests.
    rows = [
        _mock("f1", 60, 40, mode="full"),
        _mock("s1", 20, 30, mode="short"),
        _mock("t1", 30, 20, mode=None, attempt_id="a-topic"),
        _mock("m1", 65, 10, mode=None),  # manual log
    ]
    return SBStub({
        "mock_tests": [{**r, "exam_id": TARGET_EXAM} for r in rows],
        "profiles": [{"id": USER, "target_exam": TARGET_EXAM}],
        "exams": [{"id": TARGET_EXAM, "slug": "exam-a", "name": "Exam A", "is_active": True}],
        "mock_attempts": [{"id": "a-topic", "template_snapshot": {"source": "pyq_practice_topic"}}],
        "mock_subject_breakdowns": [],
    })


def test_mocks_list_trend_defaults_to_full_items_unfiltered(client):
    c, state = client
    state["sb"] = _mock_tests_sb()
    body = c.get("/api/study/mocks").json()
    assert body["trend_mode"] == "full"
    assert len(body["items"]) == 4  # the log itself is every mock
    assert {i["id"]: i["mode"] for i in body["items"]} == {
        "f1": "full", "s1": "short", "t1": "topic", "m1": "full",
    }
    assert [p["id"] for p in body["trend"]] == ["f1", "m1"]
    assert {p["mode"] for p in body["trend"]} == {"full"}


def test_mocks_list_trend_mode_short_and_topic(client):
    c, state = client
    state["sb"] = _mock_tests_sb()
    assert [p["id"] for p in c.get("/api/study/mocks?mode=short").json()["trend"]] == ["s1"]
    assert [p["id"] for p in c.get("/api/study/mocks?mode=topic").json()["trend"]] == ["t1"]
    assert c.get("/api/study/mocks?mode=bad").status_code == 422


def test_mock_trend_default_is_full():
    items = [
        {"id": "b", "name": "B", "percentage": 50, "mode": "short"},
        {"id": "a", "name": "A", "percentage": 60, "mode": None},
    ]
    assert mocks_service.mock_trend(items) == [
        {"id": "a", "name": "A", "percentage": 60, "mode": "full"},
    ]


# ── migration ───────────────────────────────────────────────────────────────


def test_migration_335_shape():
    sql = (
        Path(__file__).resolve().parents[3]
        / "supabase" / "migrations" / "335_trend_1_mock_tests_mode.sql"
    ).read_text()
    assert "add column if not exists mode text null" in sql
    assert "check (mode in ('full', 'short', 'topic', 'adaptive') or mode is null)" in sql
    lowered = sql.lower()
    # No backfill, no RLS / grant changes.
    assert "update public.mock_tests" not in lowered
    assert "policy" not in lowered.replace("rls policies and grants on mock_tests", "")
    assert "grant " not in lowered and "revoke " not in lowered
