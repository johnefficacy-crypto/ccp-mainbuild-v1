"""MOCKS-UX-1 — backend half of GAP-07, GAP-08 and GAP-10.

GAP-07: each mock carries its exam's name, never only the slug.
GAP-08: the trend and its stat row are the target exam's mocks, computed here.
GAP-10: a correction task's topic id is resolved to a name in one read.
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import study_os as study_os_api
from app.core.auth import get_current_user
from app.exam_intelligence import lookup
from app.study_os import mocks as mocks_service
from tests.persona_questions._stub import SBStub

USER = "u-1"
EXAM_A = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
EXAM_B = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
TOPIC_1 = "11111111-2222-4333-8444-555555555555"
TOPIC_2 = "66666666-7777-4888-8999-000000000000"
TOPIC_GONE = "99999999-9999-4999-8999-999999999999"


def _mock(mid, pct, day, **extra):
    return {
        "id": mid, "user_id": USER, "test_name": mid, "title": mid,
        "scored_marks": pct, "total_marks": 100,
        "attempted_at": f"2026-12-{day:02d}T06:00:00+00:00",
        "review_state": "unreviewed", "mode": None, **extra,
    }


def _sb(mocks, *, target=EXAM_A, corrections=None):
    return SBStub({
        "mock_tests": mocks,
        "mock_subject_breakdowns": [],
        "mock_attempts": [
            {"id": "att-a", "template_snapshot": {"exam_id": EXAM_A, "mode": "full"}},
            {"id": "att-b", "template_snapshot": {"exam_id": EXAM_B, "mode": "full"}},
        ],
        "exams": [
            {"id": EXAM_A, "slug": "rbi-grade-b", "name": "RBI Grade B", "is_active": True},
            {"id": EXAM_B, "slug": "ssc-cgl", "name": "SSC CGL", "is_active": True},
        ],
        "recruitments": [
            {"slug": "rbi-grade-b-2026", "name": "RBI Grade B 2026", "exam_id": EXAM_A},
            {"slug": "state-psc-2026", "name": "State PSC 2026", "exam_id": None},
        ],
        "profiles": [{"id": USER, "target_exam": target}] if target else [],
        "aspirant_preferences": [],
        "topics": [
            {"id": TOPIC_1, "name": "Monetary policy"},
            {"id": TOPIC_2, "name": "Data interpretation"},
        ],
        "mock_correction_tasks": corrections or [],
    })


@pytest.fixture(autouse=True)
def _fresh_exam_cache():
    lookup._EXAM_CACHE.clear()
    yield
    lookup._EXAM_CACHE.clear()


@pytest.fixture
def client(monkeypatch):
    state: dict = {}
    app = FastAPI()
    app.include_router(study_os_api.router, prefix="/api")
    monkeypatch.setattr(study_os_api, "get_supabase_admin", lambda: state["sb"])
    app.dependency_overrides[get_current_user] = lambda: {"id": USER, "role": "user"}
    return TestClient(app), state


MIXED = [
    _mock("plat-a", 40, 1, mock_attempt_id="att-a", source_type="platform_attempt"),
    _mock("log-a", 50, 2, exam_name="rbi-grade-b-2026"),          # recruitment slug
    _mock("slug-a", 70, 3, exam_name="rbi-grade-b"),              # exam-master slug
    _mock("plat-b", 95, 4, mock_attempt_id="att-b", source_type="platform_attempt"),
    _mock("log-psc", 99, 5, exam_name="state-psc-2026"),          # recruitment, no exam
    _mock("log-none", 98, 6, exam_name="typed-anything"),
    _mock("short-a", 5, 7, exam_id=EXAM_A, mode="short"),
]


# ── GAP-07 ──────────────────────────────────────────────────────────────────
def test_gap07_each_mock_carries_its_exam_name_not_the_slug():
    by_id = {m["id"]: m for m in mocks_service.list_mocks(_sb(MIXED), USER)}
    assert by_id["plat-a"]["exam_name"] == "RBI Grade B"
    assert by_id["log-a"]["exam_name"] == "RBI Grade B"
    assert by_id["slug-a"]["exam_name"] == "RBI Grade B"
    assert by_id["plat-b"]["exam_name"] == "SSC CGL"
    # A recruitment with no exam still has a name of its own.
    assert by_id["log-psc"]["exam_name"] == "State PSC 2026"
    assert by_id["log-psc"]["exam_id"] is None
    # Nothing resolves: no name, and the slug is not promoted to one.
    assert by_id["log-none"]["exam_name"] is None
    assert by_id["plat-a"]["source_type"] == "platform_attempt"
    assert by_id["log-a"]["source_type"] == "manual_log"


def test_gap07_exam_lookup_is_batched_not_per_mock():
    sb = _sb(MIXED * 1)
    calls: list[str] = []
    table = sb.table
    sb.table = lambda name: (calls.append(name), table(name))[1]
    mocks_service.list_mocks(sb, USER)
    for name in ("mock_attempts", "exams", "recruitments"):
        assert calls.count(name) <= 2, calls


# ── GAP-08 ──────────────────────────────────────────────────────────────────
def test_gap08_trend_is_the_target_exams_full_mocks_platform_and_logged(client):
    c, state = client
    state["sb"] = _sb(MIXED)
    body = c.get("/api/study/mocks").json()
    assert len(body["items"]) == len(MIXED)  # the log is still every mock
    assert [p["id"] for p in body["trend"]] == ["plat-a", "log-a", "slug-a"]
    assert body["stats"] == {
        "kind": "full",
        "exam_name": "RBI Grade B",
        "count": 3,
        "average": 53,
        "best": 70,
        "change_since_first": 30,
    }


def test_gap08_change_since_first_needs_three_mocks(client):
    c, state = client
    state["sb"] = _sb(MIXED[:2])
    summary = c.get("/api/study/mocks").json()["stats"]
    assert summary["count"] == 2
    assert summary["average"] == 45
    assert summary["change_since_first"] is None


def test_gap08_no_target_exam_mocks_means_no_trend_and_no_summary(client):
    c, state = client
    state["sb"] = _sb([MIXED[3], MIXED[4]])
    body = c.get("/api/study/mocks").json()
    assert len(body["items"]) == 2
    assert body["trend"] == []
    assert body["stats"] is None


def test_gap08_no_target_exam_means_no_trend(client):
    c, state = client
    state["sb"] = _sb(MIXED, target=None)
    body = c.get("/api/study/mocks").json()
    assert body["trend"] == []
    assert body["stats"] is None


def test_gap08_mock_trend_without_an_exam_keeps_every_exam():
    items = mocks_service.list_mocks(_sb(MIXED), USER)
    assert len(mocks_service.mock_trend(items)) == 6  # all full-mode mocks
    assert mocks_service.mock_trend(items, exam_id=None) == []
    assert mocks_service.stat_row([], EXAM_A, "RBI Grade B") is None


def _part(mid, day, mode, correct, wrong, **extra):
    # Score is deliberately far from accuracy, so using the wrong one shows.
    return _mock(mid, 5, day, mode=mode, exam_id=EXAM_A,
                 correct_answers=correct, wrong_answers=wrong, **extra)


PARTS = [
    _part("topic-1", 1, "topic", 4, 6),
    _part("short-1", 2, "short", 6, 4),
    _part("topic-2", 3, "topic", 8, 2),
]


def test_gap08_no_full_mocks_falls_back_to_accuracy_of_part_paper_tests(client):
    c, state = client
    state["sb"] = _sb([
        *PARTS,
        _part("blank", 4, "topic", 0, 0),       # nothing attempted: no accuracy
        {**_part("other", 5, "topic", 10, 0), "exam_id": EXAM_B},
        MIXED[3],                               # another exam's full mock
    ])
    body = c.get("/api/study/mocks").json()
    assert body["stats"] == {
        "kind": "practice",
        "exam_name": "RBI Grade B",
        "count": 3,
        "average": 60,
        "best": 80,
        "change_since_first": 40,
    }
    assert body["trend"] == []  # the chart stays full mocks only


def test_gap08_one_full_mock_keeps_the_row_on_full_mocks(client):
    c, state = client
    state["sb"] = _sb([*PARTS, _mock("full-1", 48, 9, exam_id=EXAM_A, mode="full")])
    for url in ("/api/study/mocks", "/api/study/mocks?mode=topic"):
        stats = c.get(url).json()["stats"]
        assert (stats["kind"], stats["count"], stats["average"]) == ("full", 1, 48)


# ── GAP-10 ──────────────────────────────────────────────────────────────────
def _correction(cid, topic, **extra):
    return {
        "id": cid, "user_id": USER, "mock_test_id": "plat-a", "category": "concept_gap",
        "title": "Close the concept gap", "topic": topic, "state": "drafted",
        "created_at": f"2026-12-01T00:00:0{cid[-1]}+00:00", "metadata": {}, **extra,
    }


def test_gap10_analysis_resolves_topic_names_in_one_read():
    sb = _sb(MIXED, corrections=[
        _correction("c1", TOPIC_1),
        _correction("c2", TOPIC_2),
        _correction("c3", TOPIC_GONE),
        _correction("c4", "Polity"),   # a self-logged mock's typed label
        _correction("c5", None),
    ])
    calls: list[str] = []
    table = sb.table
    sb.table = lambda name: (calls.append(name), table(name))[1]

    bundle = mocks_service.get_mock_analysis(sb, USER, "plat-a")

    names = {c["id"]: c["topic_name"] for c in bundle["correction_tasks"]}
    assert names == {
        "c1": "Monetary policy",
        "c2": "Data interpretation",
        "c3": None,       # unresolved id: no name, so nothing to show
        "c4": "Polity",
        "c5": None,
    }
    own = {c["id"]: c["topic_is_own_label"] for c in bundle["correction_tasks"]}
    assert own == {"c1": False, "c2": False, "c3": False, "c4": True, "c5": False}
    assert calls.count("topics") == 1
    for value in names.values():
        assert not mocks_service._looks_like_uuid(value)


def test_gap10_no_topic_ids_means_no_topics_read():
    sb = _sb(MIXED, corrections=[_correction("c1", "Polity")])
    calls: list[str] = []
    table = sb.table
    sb.table = lambda name: (calls.append(name), table(name))[1]
    bundle = mocks_service.get_mock_analysis(sb, USER, "plat-a")
    assert bundle["correction_tasks"][0]["topic_name"] == "Polity"
    assert "topics" not in calls
