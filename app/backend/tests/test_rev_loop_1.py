"""REV-LOOP-1 — wrong mock / practice answers feed the mistake book and the
revision queue.

The fan-out is exercised directly and through the real submit route with the
scorer stubbed: what is under test is what a scored attempt writes, that it is
idempotent, and that it can never change or fail a submit.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import mistakes as mistakes_api
from app.api import mock_engine as api
from app.api import revision as revision_api
from app.core.auth import get_current_user
from app.payments import plan_limits
from app.study_os import mistake_loop
from tests.persona_questions._stub import SBStub

UID = "11111111-1111-1111-1111-111111111111"
USER = {"id": UID, "email": "u@example.com", "role": "user", "is_anonymous": False, "permissions": []}
EXAM = "eeeeeeee-0000-0000-0000-000000000001"
SUBJECT = "55555555-0000-0000-0000-000000000001"
TOPIC = "77777777-0000-0000-0000-000000000001"
MOCK_SNAP = {"generated": True}
PRACTICE_SNAP = {"practice": True, "practice_mode": "topic"}


def _qid(i: int) -> str:
    return str(uuid.UUID(int=0x9000 + i))


def _response(attempt_id: str, i: int, outcome: str) -> dict:
    """outcome: wrong | right | blank — as the scorer leaves the row."""
    qid = _qid(i)
    right, other = f"opt-{i}-a", f"opt-{i}-b"
    return {
        "id": f"{attempt_id}-r{i}", "attempt_id": attempt_id, "question_id": qid,
        "selected_option_id": {"wrong": other, "right": right, "blank": None}[outcome],
        "is_correct": {"wrong": False, "right": True, "blank": None}[outcome],
        "checked_at": None, "numeric_answer": None, "text_answer": None,
        "question_snapshot": {
            "id": qid, "question_text": f"Stem {i}?", "question_type": "mcq",
            "correct_option_id": right, "topic_id": TOPIC, "subject_id": SUBJECT, "exam_id": EXAM,
            "options": [{"id": right, "option_text": f"Right {i}"}, {"id": other, "option_text": f"Other {i}"}],
        },
    }


def _attempt(sb, attempt_id: str, outcomes: list[str], *, snap=MOCK_SNAP, status="submitted", start=0) -> None:
    sb.db.setdefault("mock_attempts", []).append(
        {"id": attempt_id, "user_id": UID, "status": status, "template_snapshot": snap})
    sb.db.setdefault("mock_attempt_responses", []).extend(
        _response(attempt_id, start + i, o) for i, o in enumerate(outcomes))


@pytest.fixture
def sb(monkeypatch):
    stub = SBStub({"exams": [{"id": EXAM, "slug": "ssc-cgl"}], "mistake_entries": [], "revision_items": [],
                   "mock_attempts": [], "mock_attempt_responses": []})
    for mod in (api, mistakes_api, revision_api, plan_limits):
        monkeypatch.setattr(mod, "get_supabase_admin", lambda: stub)
    return stub


@pytest.fixture
def client(sb, monkeypatch):
    """The real submit route; the scorer is stubbed to flip the attempt to
    submitted (its rows are already graded) and mastery write-back is off."""
    def fake_submit_attempt(_sb, user_id, attempt_id, claimed=None):
        att = next(a for a in sb.db["mock_attempts"] if a["id"] == attempt_id)
        att["status"] = "submitted"
        return {"attempt_id": attempt_id, "status": "submitted", "total_wrong": 3}

    monkeypatch.setattr(api, "submit_attempt", fake_submit_attempt)
    monkeypatch.setattr(api, "get_or_resolve_pinned_mastery_flag", lambda *a, **k: "off")
    app = FastAPI()
    for r in (api.router, mistakes_api.router, revision_api.router):
        app.include_router(r, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: USER
    return TestClient(app)


def _submit(client, attempt_id="att-1"):
    return client.post(f"/api/study/mocks/attempts/{attempt_id}/submit", json={})


# ─── the fan-out ──────────────────────────────────────────────────────────────


def test_three_wrong_two_right_one_blank_gives_three_mistakes_and_three_revisions(sb):
    _attempt(sb, "att-1", ["wrong", "wrong", "wrong", "right", "right", "blank"])
    out = mistake_loop.record_attempt_mistakes(sb, UID, "att-1")
    assert out == {"created": 3, "updated": 0, "revision_scheduled": 3}

    rows = sb.db["mistake_entries"]
    assert sorted(r["source_id"] for r in rows) == [_qid(0), _qid(1), _qid(2)]
    m = next(r for r in rows if r["source_id"] == _qid(0))
    assert (m["source_kind"], m["root_cause"], m["status"]) == ("mock", "unknown", "open")
    assert (m["question_text"], m["correct_answer"], m["my_answer"]) == ("Stem 0?", "Right 0", "Other 0")
    assert (m["topic_id"], m["subject_id"], m["exam_slug"]) == (TOPIC, SUBJECT, "ssc-cgl")
    assert (m["seen_count"], m["last_attempt_id"]) == (1, "att-1")

    tomorrow = (datetime.now(timezone.utc) + timedelta(days=1)).date().isoformat()
    items = sb.db["revision_items"]
    assert sorted(i["source_id"] for i in items) == sorted(r["id"] for r in rows)
    assert all((i["source_kind"], i["status"], i["scheduled_for"]) == ("mistake", "scheduled", tomorrow)
               for i in items)
    # SM-2 fields are left to the column defaults (interval 1, ease 2.50, reps 0).
    assert all(not ({"interval_days", "ease", "repetitions"} & set(i)) for i in items)


def test_resubmitting_the_same_attempt_creates_nothing_new(sb):
    _attempt(sb, "att-1", ["wrong", "wrong", "right"])
    mistake_loop.record_attempt_mistakes(sb, UID, "att-1")
    before = [dict(r) for r in sb.db["mistake_entries"]]
    out = mistake_loop.record_attempt_mistakes(sb, UID, "att-1")
    assert out == {"created": 0, "updated": 0, "revision_scheduled": 0}
    assert sb.db["mistake_entries"] == before
    assert len(sb.db["revision_items"]) == 2


def test_same_question_wrong_in_a_second_attempt_updates_one_row(sb):
    _attempt(sb, "att-1", ["wrong"])
    mistake_loop.record_attempt_mistakes(sb, UID, "att-1")
    sb.db["mistake_entries"][0]["next_review_at"] = "2099-01-01T00:00:00+00:00"
    _attempt(sb, "att-2", ["wrong"])
    out = mistake_loop.record_attempt_mistakes(sb, UID, "att-2")
    assert out == {"created": 0, "updated": 1, "revision_scheduled": 0}
    (m,) = sb.db["mistake_entries"]
    assert (m["seen_count"], m["last_attempt_id"]) == (2, "att-2")
    assert m["next_review_at"] < "2099"  # reset to now
    assert len([i for i in sb.db["revision_items"] if i["status"] == "scheduled"]) == 1


def test_wrong_again_after_the_revision_was_completed_queues_one_new_item(sb):
    _attempt(sb, "att-1", ["wrong"])
    mistake_loop.record_attempt_mistakes(sb, UID, "att-1")
    sb.db["revision_items"][0]["status"] = "completed"
    sb.db["mistake_entries"][0]["status"] = "mastered"
    _attempt(sb, "att-2", ["wrong"])
    out = mistake_loop.record_attempt_mistakes(sb, UID, "att-2")
    assert out == {"created": 0, "updated": 1, "revision_scheduled": 1}
    assert sb.db["mistake_entries"][0]["status"] == "open"  # wrong again is not mastered
    assert [i["status"] for i in sb.db["revision_items"]].count("scheduled") == 1


def test_a_later_correct_answer_does_not_master_the_mistake(sb):
    _attempt(sb, "att-1", ["wrong"])
    mistake_loop.record_attempt_mistakes(sb, UID, "att-1")
    _attempt(sb, "att-2", ["right"])
    assert mistake_loop.record_attempt_mistakes(sb, UID, "att-2") == {
        "created": 0, "updated": 0, "revision_scheduled": 0}
    assert sb.db["mistake_entries"][0]["status"] == "open"


def test_archived_mistake_is_counted_but_not_requeued(sb):
    _attempt(sb, "att-1", ["wrong"])
    mistake_loop.record_attempt_mistakes(sb, UID, "att-1")
    sb.db["mistake_entries"][0]["status"] = "archived"
    sb.db["revision_items"].clear()
    _attempt(sb, "att-2", ["wrong"])
    assert mistake_loop.record_attempt_mistakes(sb, UID, "att-2") == {
        "created": 0, "updated": 1, "revision_scheduled": 0}
    assert sb.db["mistake_entries"][0]["status"] == "archived"


def test_practice_attempts_get_source_kind_practice(sb):
    _attempt(sb, "att-1", ["wrong", "right"], snap=PRACTICE_SNAP)
    mistake_loop.record_attempt_mistakes(sb, UID, "att-1")
    assert [r["source_kind"] for r in sb.db["mistake_entries"]] == ["practice"]


def test_whole_paper_practice_is_a_mock(sb):
    _attempt(sb, "att-1", ["wrong"], snap={"practice": True, "practice_mode": "paper"})
    mistake_loop.record_attempt_mistakes(sb, UID, "att-1")
    assert sb.db["mistake_entries"][0]["source_kind"] == "mock"


def test_one_row_per_user_and_question_across_mock_and_practice(sb):
    _attempt(sb, "att-1", ["wrong"])
    mistake_loop.record_attempt_mistakes(sb, UID, "att-1")
    _attempt(sb, "att-2", ["wrong"], snap=PRACTICE_SNAP)
    assert mistake_loop.record_attempt_mistakes(sb, UID, "att-2")["updated"] == 1
    assert len(sb.db["mistake_entries"]) == 1


def test_cap_of_100_wrong_answers_per_attempt(sb):
    _attempt(sb, "att-1", ["wrong"] * 130)
    out = mistake_loop.record_attempt_mistakes(sb, UID, "att-1")
    assert out == {"created": 100, "updated": 0, "revision_scheduled": 100}
    assert len(sb.db["mistake_entries"]) == 100


def test_unsubmitted_or_foreign_attempt_writes_nothing(sb):
    _attempt(sb, "att-1", ["wrong"], status="in_progress")
    assert mistake_loop.record_attempt_mistakes(sb, UID, "att-1")["created"] == 0
    assert mistake_loop.record_attempt_mistakes(sb, "someone-else", "att-1")["created"] == 0
    assert sb.db["mistake_entries"] == []


def test_one_bad_row_does_not_stop_the_rest(sb, monkeypatch):
    _attempt(sb, "att-1", ["wrong", "wrong", "wrong"])
    real = mistake_loop._my_answer

    def flaky(snap, r):
        if snap["id"] == _qid(1):
            raise RuntimeError("boom")
        return real(snap, r)

    monkeypatch.setattr(mistake_loop, "_my_answer", flaky)
    assert mistake_loop.record_attempt_mistakes(sb, UID, "att-1")["created"] == 2


# ─── submit: the fan-out runs after scoring and can never fail it ─────────────


def test_submit_route_fans_out_after_scoring(sb, client):
    _attempt(sb, "att-1", ["wrong", "wrong", "wrong", "right", "right", "blank"], status="in_progress")
    res = _submit(client)
    assert res.status_code == 200
    assert len(sb.db["mistake_entries"]) == 3 and len(sb.db["revision_items"]) == 3
    assert _submit(client).status_code == 200  # re-submit
    assert len(sb.db["mistake_entries"]) == 3 and len(sb.db["revision_items"]) == 3


def test_fanout_exception_still_returns_an_identical_successful_submit(sb, client, monkeypatch):
    _attempt(sb, "att-1", ["wrong", "right"], status="in_progress")
    _attempt(sb, "att-2", ["wrong", "right"], status="in_progress", start=10)
    ok = _submit(client, "att-1")

    def boom(*a, **k):
        raise RuntimeError("mistake book is down")

    monkeypatch.setattr(api, "record_attempt_mistakes", boom)
    failed = _submit(client, "att-2")
    assert (ok.status_code, failed.status_code) == (200, 200)
    assert {**failed.json(), "attempt_id": "att-1"} == ok.json()


def test_plan_gate_1_practice_quota_counting_is_unchanged(sb, client, monkeypatch):
    """The submit still counts exactly the answered-but-unchecked practice
    answers — the fan-out adds, removes and reorders nothing."""
    _attempt(sb, "att-1", ["wrong", "right", "blank"], snap=PRACTICE_SNAP, status="in_progress")
    sb.db["mock_attempt_responses"][0]["checked_at"] = "now"
    counted = []
    monkeypatch.setattr(plan_limits, "enforced_for", lambda user: True)
    monkeypatch.setattr(plan_limits, "consume_capped", lambda user, feature, n: counted.append((feature, n)))
    assert _submit(client).status_code == 200
    assert counted == [(plan_limits.PRACTICE_Q, 1)]
    assert _submit(client).status_code == 200
    assert counted == [(plan_limits.PRACTICE_Q, 1)]  # a repeat submit counts nothing


# ─── the mistake book API ─────────────────────────────────────────────────────


def test_list_filters_by_source_and_status(sb, client):
    _attempt(sb, "att-1", ["wrong"])
    _attempt(sb, "att-2", ["wrong"], snap=PRACTICE_SNAP, start=5)
    mistake_loop.record_attempt_mistakes(sb, UID, "att-1")
    mistake_loop.record_attempt_mistakes(sb, UID, "att-2")
    client.post("/api/mistakes", json={"question_text": "Typed by hand"})

    def kinds(qs=""):
        return sorted(m["source_kind"] for m in client.get(f"/api/mistakes{qs}").json()["mistakes"])

    assert kinds() == ["manual", "mock", "practice"]
    assert kinds("?source_kind=mock") == ["mock"]
    assert kinds("?source_kind=practice") == ["practice"]
    assert kinds("?source_kind=manual") == ["manual"]
    assert kinds("?status=mastered") == []
    row = client.get("/api/mistakes?source_kind=mock").json()["mistakes"][0]
    assert (row["seen_count"], row["root_cause"], row["topic_id"]) == (1, "unknown", TOPIC)


def test_learner_changes_root_cause_and_marks_mastered(sb, client):
    _attempt(sb, "att-1", ["wrong"])
    mistake_loop.record_attempt_mistakes(sb, UID, "att-1")
    mid = sb.db["mistake_entries"][0]["id"]
    assert client.patch(f"/api/mistakes/{mid}", json={"root_cause": "silly"}).json()["root_cause"] == "silly"
    done = client.patch(f"/api/mistakes/{mid}", json={"status": "mastered"}).json()
    assert done["status"] == "mastered" and done["mastered_at"]
    assert client.patch(f"/api/mistakes/{mid}", json={"status": "nope"}).status_code == 400


def test_manual_duplicates_return_the_existing_row(sb, client):
    body = {"question_text": "Q", "source_kind": "pyq", "source_id": _qid(1)}
    first = client.post("/api/mistakes", json=body).json()
    assert client.post("/api/mistakes", json=body).json()["id"] == first["id"]
    assert len(sb.db["mistake_entries"]) == 1

    rev = {"source_kind": "mistake", "source_id": first["id"], "title": "Revise", "scheduled_for": "2026-12-25"}
    a = client.post("/api/revision", json=rev).json()
    sb.db["revision_items"][0]["status"] = "scheduled"  # the column default; the stub has none
    assert client.post("/api/revision", json=rev).json()["id"] == a["id"]
    assert len(sb.db["revision_items"]) == 1
