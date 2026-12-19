"""CORR-1 — real speed signal, one open correction per topic+category,
corrections on the mock result.

Covers the contract end to end on the in-memory stub:
  A. unanswered → time_pressure_unattempted only when the attempt ran out of
     time; otherwise "skipped" (no category, no mastery, no source question).
  B. an attempt with < 5 answered questions drafts no corrections.
  C. two attempts drafting the same topic+category share ONE open draft
     holding evidence from both (migration 334 semantics, emulated by SBStub).
  D. GET /api/study/mocks/attempts/{attempt_id}/correction-tasks.
"""
from __future__ import annotations

import asyncio
from decimal import Decimal

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import study_os as study_os_api
from app.core.auth import get_current_user
from app.study_os import mastery_writer as mw
from app.study_os import mocks as mocks_service
from app.study_os.attempt_analytics.classifier import classify_response
from app.study_os.attempt_analytics.service import compute_and_persist, derive_attempt_analytics, ran_out_of_time
from app.study_os.attempt_event_types import ATTEMPT_AUTO_SUBMITTED
from app.study_os.correction_policy import normalize_error_type
from app.study_os.mastery_engine import correction_tasks
from app.study_os.mastery_engine.correction_tasks import derive_correction_tasks
from app.study_os.mastery_engine.schemas import (
    AttemptQuestionAnalytics,
    AttemptTopicAnalytics,
    DerivedAttemptAnalytics,
)
from tests.persona_questions._stub import SBStub

USER = "11111111-1111-1111-1111-0000000000a1"
OTHER = "11111111-1111-1111-1111-0000000000a2"
A1 = "22222222-2222-2222-2222-000000000001"
A2 = "22222222-2222-2222-2222-000000000002"
T = "33333333-3333-3333-3333-000000000001"   # "Percentages"
T_PAD = "33333333-3333-3333-3333-000000000002"
STARTED = "2026-12-01T10:00:00+00:00"


def _at(minutes: float) -> str:
    total = int(minutes * 60)
    return f"2026-12-01T{10 + total // 3600:02d}:{(total % 3600) // 60:02d}:{total % 60:02d}+00:00"


def _attempt(attempt_id: str, *, used_mins: float, limit_mins: int = 60, **extra) -> dict:
    return {
        "id": attempt_id, "user_id": USER, "status": "submitted",
        "started_at": STARTED, "submitted_at": _at(used_mins), "expires_at": _at(limit_mins),
        "template_snapshot": {"duration_sec": limit_mins * 60}, **extra,
    }


def _resp(attempt_id: str, qid: str, topic: str, *, selected=None, correct=False, visited=True) -> dict:
    return {
        "id": f"{attempt_id}-{qid}", "attempt_id": attempt_id, "question_id": qid,
        "selected_option_id": selected, "is_correct": correct, "is_visited": visited,
        "is_marked_for_review": False, "time_spent_sec": 40,
        "question_snapshot": {
            "topic_id": topic, "difficulty": "medium", "source_type": "authored",
            "expected_time_sec": 60, "marks": 1, "negative_marks": 0, "section_index": 0,
        },
    }


def _ten_unvisited_plus_answered(attempt_id: str, answered: int = 5) -> list[dict]:
    rows = [_resp(attempt_id, f"u{i}", T, visited=False) for i in range(10)]
    rows += [_resp(attempt_id, f"a{i}", T_PAD, selected="o", correct=True) for i in range(answered)]
    return rows


# ── A. classifier / analytics input ───────────────────────────────────────────

def test_timeout_attempt_labels_ten_unvisited_time_pressure():
    attempt = _attempt(A1, used_mins=60)  # submitted at expiry
    out = derive_attempt_analytics(attempt, _ten_unvisited_plus_answered(A1), [])
    labels = [c.error_type for c in out.response_classification if c.question_id.startswith("u")]
    assert labels == ["time_pressure_unattempted"] * 10


def test_same_attempt_at_40_percent_labels_ten_skipped():
    attempt = _attempt(A1, used_mins=24)  # 40% of 60 min
    out = derive_attempt_analytics(attempt, _ten_unvisited_plus_answered(A1), [])
    labels = [c.error_type for c in out.response_classification if c.question_id.startswith("u")]
    assert labels == ["skipped"] * 10


@pytest.mark.parametrize(
    ("attempt", "events", "expected"),
    [
        (_attempt(A1, used_mins=57), [], True),            # 95% used
        (_attempt(A1, used_mins=56.9), [], False),          # just under 95%
        (_attempt(A1, used_mins=10), [{"event_type": ATTEMPT_AUTO_SUBMITTED}], True),  # sweeper
        ({**_attempt(A1, used_mins=10), "submitted_at": _at(60)}, [], True),  # stamped at expires_at
        # generated mock: MOCK-FIX-2 time_limit_mins wins over duration_sec
        ({**_attempt(A1, used_mins=29), "template_snapshot": {"time_limit_mins": 30, "duration_sec": 3600}}, [], True),
        # untimed practice: expires_at is an abandonment TTL, never a timer
        ({**_attempt(A1, used_mins=10), "template_snapshot": {"practice": True, "duration_sec": 0}},
         [{"event_type": ATTEMPT_AUTO_SUBMITTED}], False),
    ],
)
def test_ran_out_of_time(attempt, events, expected):
    assert ran_out_of_time(attempt, events) is expected


def test_answered_rules_unchanged_and_marked_unanswered_kept():
    base = {"expected_time_sec": 60, "difficulty": "medium", "was_visited": True, "ran_out_of_time": False}
    assert classify_response({**base, "is_correct": True, "selected_option_id": "o"})[0] == "correct"
    assert classify_response({**base, "is_correct": False, "selected_option_id": "o", "time_spent_sec": 10})[0] == "silly_mistake"
    assert classify_response({**base, "is_correct": False, "selected_option_id": "o", "time_spent_sec": 40})[0] == "knowledge_gap"
    assert classify_response({**base, "is_marked_for_review": True, "selected_option_id": None})[0] == "marked_unanswered"


def test_skipped_is_not_an_error():
    assert normalize_error_type("skipped") is None
    q = AttemptQuestionAnalytics(question_id="s", topic_id=T, is_correct=False, attempted=False, error_type="skipped")
    wrong = [AttemptQuestionAnalytics(question_id=f"w{i}", topic_id=T, is_correct=False, error_type="concept_gap")
             for i in range(5)]
    analytics = DerivedAttemptAnalytics(
        attempt_id=A1, user_id=USER, questions=[q, *wrong],
        topics=[AttemptTopicAnalytics(topic_id=T, attempted=5, correct=0, accuracy_pct=Decimal("0"))],
    )
    (draft,) = derive_correction_tasks(analytics, [], set())
    assert draft.category == "concept_gap"
    assert "s" not in draft.evidence.related_question_ids  # never a source question


# ── full pipeline helpers (analytics → MasteryWriter live → corrections) ─────

def _db(*attempts: tuple[dict, list[dict], str]) -> dict:
    db = {
        "mock_attempts": [], "mock_attempt_responses": [], "mock_attempt_events": [],
        "mock_tests": [], "mock_correction_tasks": [], "mock_mastery_shadow": [],
        "user_topic_mastery": [], "user_topic_mastery_audit": [], "user_topic_error_patterns": [],
        "topics": [{"id": T, "name": "Percentages"}, {"id": T_PAD, "name": "Ratio"}],
    }
    for attempt, responses, mock_id in attempts:
        db["mock_attempts"].append(attempt)
        db["mock_attempt_responses"] += responses
        db["mock_tests"].append({
            "id": mock_id, "mock_attempt_id": attempt["id"], "user_id": attempt["user_id"],
            "trust_level": "platform_verified", "source_type": "platform_attempt",
        })
    return db


def _process(sb: SBStub, attempt_id: str) -> None:
    compute_and_persist(sb, attempt_id)
    asyncio.run(mw.MasteryWriter(sb, "live").process_attempt(attempt_id))


def _open(sb: SBStub) -> list[dict]:
    return [r for r in sb.db["mock_correction_tasks"] if r["state"] == "drafted"]


def test_timeout_drafts_speed_issue_but_40_percent_does_not():
    timed_out = SBStub(_db((_attempt(A1, used_mins=60), _ten_unvisited_plus_answered(A1), "mt-1")))
    _process(timed_out, A1)
    assert [(r["category"], r["topic"]) for r in _open(timed_out)] == [("speed_issue", T)]

    early = SBStub(_db((_attempt(A1, used_mins=24), _ten_unvisited_plus_answered(A1), "mt-1")))
    _process(early, A1)
    assert [r for r in _open(early) if r["category"] == "speed_issue"] == []
    assert _open(early) == []


# ── B. thin attempts ──────────────────────────────────────────────────────────

def test_attempt_with_four_answered_drafts_nothing():
    responses = [_resp(A1, f"w{i}", T, selected="x", correct=False) for i in range(4)]
    sb = SBStub(_db((_attempt(A1, used_mins=60), responses, "mt-1")))
    _process(sb, A1)
    assert sb.db["mock_correction_tasks"] == []


def test_correction_floor_matches_spine_d1_attempt_floor():
    assert correction_tasks.MIN_ANSWERED_FOR_CORRECTIONS == mw.MIN_ANSWERED_QUESTIONS_PER_ATTEMPT == 5


# ── C. one open correction per user × topic × category ────────────────────────

def _five_wrong(attempt_id: str, prefix: str) -> list[dict]:
    # medium difficulty, 40s of 60s expected, wrong → knowledge_gap → concept_gap
    return [_resp(attempt_id, f"{prefix}{i}", T, selected="x", correct=False) for i in range(5)]


def _two_attempt_stub() -> SBStub:
    return SBStub(_db(
        (_attempt(A1, used_mins=30), _five_wrong(A1, "p"), "mt-1"),
        (_attempt(A2, used_mins=30), _five_wrong(A2, "r"), "mt-2"),
    ))


def test_two_attempts_share_one_open_concept_gap_draft():
    sb = _two_attempt_stub()
    _process(sb, A1)
    _process(sb, A2)
    (draft,) = [r for r in _open(sb) if r["category"] == "concept_gap" and r["topic"] == T]
    assert draft["mock_test_id"] == "mt-1"
    assert draft["source_questions"] == sorted([f"p{i}" for i in range(5)] + [f"r{i}" for i in range(5)])
    evidence = draft["metadata"]["evidence"]
    assert [e["mock_test_id"] for e in evidence] == ["mt-1", "mt-2"]
    assert evidence[1]["source_questions"] == [f"r{i}" for i in range(5)]


def test_redraft_is_idempotent_for_merged_draft():
    sb = _two_attempt_stub()
    _process(sb, A1)
    _process(sb, A2)
    mw.MasteryWriter(sb, "live").redraft_corrections(A2)
    (draft,) = [r for r in _open(sb) if r["category"] == "concept_gap"]
    assert [e["mock_test_id"] for e in draft["metadata"]["evidence"]] == ["mt-1", "mt-2"]


# ── D. GET /api/study/mocks/attempts/{attempt_id}/correction-tasks ───────────

def _client(sb: SBStub, user_id: str = USER) -> TestClient:
    app = FastAPI()
    app.include_router(study_os_api.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: {"id": user_id}
    study_os_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    return TestClient(app)


def test_get_returns_drafts_this_attempt_created_or_added_evidence_to():
    sb = _two_attempt_stub()
    _process(sb, A1)
    _process(sb, A2)
    first = _client(sb).get(f"/api/study/mocks/attempts/{A1}/correction-tasks")
    second = _client(sb).get(f"/api/study/mocks/attempts/{A2}/correction-tasks")
    assert first.status_code == second.status_code == 200
    (a,), (b,) = first.json()["items"], second.json()["items"]
    assert a["id"] == b["id"]
    assert (a["category"], a["topic_name"], a["question_count"], a["created_by_attempt"]) == (
        "concept_gap", "Percentages", 5, True)
    assert (b["question_count"], b["created_by_attempt"]) == (5, False)
    assert a["title"] == "Concept drill" and a["state"] == "drafted"


def test_get_other_users_attempt_is_404():
    sb = _two_attempt_stub()
    _process(sb, A1)
    resp = _client(sb, user_id=OTHER).get(f"/api/study/mocks/attempts/{A1}/correction-tasks")
    assert resp.status_code == 404


def test_get_without_compat_row_or_drafts_is_empty():
    sb = SBStub(_db((_attempt(A1, used_mins=30), _five_wrong(A1, "p"), "mt-1")))
    sb.db["mock_tests"] = []
    assert _client(sb).get(f"/api/study/mocks/attempts/{A1}/correction-tasks").json() == {"items": []}
    sb = SBStub(_db((_attempt(A1, used_mins=30), _five_wrong(A1, "p"), "mt-1")))
    assert _client(sb).get(f"/api/study/mocks/attempts/{A1}/correction-tasks").json() == {"items": []}


def test_get_omits_applied_and_never_shows_an_unresolved_topic_id():
    sb = _two_attempt_stub()
    _process(sb, A1)
    sb.db["topics"] = []
    (item,) = _client(sb).get(f"/api/study/mocks/attempts/{A1}/correction-tasks").json()["items"]
    assert item["topic_name"] is None
    mocks_service.apply_correction_task(sb, USER, item["id"])
    assert _client(sb).get(f"/api/study/mocks/attempts/{A1}/correction-tasks").json() == {"items": []}


def test_list_correction_tasks_includes_open_draft_merged_from_another_mock():
    sb = _two_attempt_stub()
    _process(sb, A1)
    _process(sb, A2)
    ids_mt2 = [c["id"] for c in mocks_service.list_correction_tasks(sb, USER, "mt-2")]
    ids_mt1 = [c["id"] for c in mocks_service.list_correction_tasks(sb, USER, "mt-1")]
    assert ids_mt1 == ids_mt2 and len(ids_mt1) == 1
