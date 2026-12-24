"""CORR-FIX-1 — the three ``study_tasks`` inserts against the real schema.

``POST /api/study/mocks/correction-tasks/{id}/apply`` answered 500 in
production because its insert named a ``metadata`` column the table does not
have; the stub tests passed because the stub accepts any column. These tests
build ``study_tasks`` from the migrations in a real Postgres and insert the
exact rows the code produces for:

  * applying a mock correction        (study_os/mocks.py)
  * adding a task on the planner board (study_os/planner_board.py)
  * the planner's bulk insert          (study_os/planner.py ``_persist``)

Runs when SNAP_LOCK_PG_DSN points at a disposable Postgres superuser database
(CI sets it) and psql is on PATH; skipped otherwise.
"""
from __future__ import annotations

from datetime import datetime, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import study_os as study_os_api
from app.core.auth import get_current_user
from app.study_os import planner_board as board
from app.study_os.planner import apply_plan
from tests.persona_questions._stub import SBStub
from tests.study_os import _study_tasks_schema as real
from tests.study_os.test_planner import _seed
from tests.study_os.test_planner_board import _seed_with_plan

pytestmark = [pytest.mark.shared_postgres, pytest.mark.skipif(
    not (real.DSN and real.PSQL),
    reason="set SNAP_LOCK_PG_DSN to a disposable Postgres superuser DB (and have psql in PATH)",
)]

USER = "11111111-1111-4111-8111-111111111111"
OTHER = "22222222-2222-4222-8222-222222222222"
PLAN = "33333333-3333-4333-8333-333333333333"
MOCK = "44444444-4444-4444-8444-444444444444"
TOPIC = "00ee2e5e-0000-4000-8000-000000000001"
SUBJECT = "55555555-5555-4555-8555-555555555555"
EXAM = "66666666-6666-4666-8666-666666666666"
CORRECTION = "dc627b0a-0000-4000-8000-000000000001"


@pytest.fixture(scope="module")
def schema():
    real.build()
    yield real.columns()
    real.drop()


class RealTasksSB(SBStub):
    """The stub for every table, except that a ``study_tasks`` insert must
    first be accepted by the real table. A refusal raises, as supabase-py
    does on a PostgREST error. Deletes are mirrored."""

    def __init__(self, seed, cols):
        super().__init__(seed)
        self.cols = cols
        self.sent: list[dict] = []      # payloads exactly as the code sent them
        self.stored: list[dict] = []    # rows Postgres stored

    def table(self, name):
        query = super().table(name)
        if name != "study_tasks":
            return query
        stub_insert, stub_delete, sb = query.insert, query.delete, self

        def insert(payload, *args, **kwargs):
            rows = payload if isinstance(payload, list) else [payload]
            accepted = []
            for row in rows:
                sb.sent.append(dict(row))
                stored = real.insert(real.with_real_ids(row, sb.cols))
                sb.stored.append(stored)
                accepted.append({**row, "id": stored["id"]})
            return stub_insert(accepted if isinstance(payload, list) else accepted[0], *args, **kwargs)

        def delete():
            out = stub_delete()
            stub_execute = out.execute

            def execute():
                doomed = [r for r in sb.db.get("study_tasks", []) if out._matches(r)]
                result = stub_execute()
                for row in doomed:
                    if real._is_uuid(row.get("id")):
                        real.delete(row["id"])
                return result

            out.execute = execute
            return out

        query.insert, query.delete = insert, delete
        return query


def _correction_seed(**correction) -> dict:
    return {
        "profiles": [{"id": USER, "target_exam": "ssc-cgl"}],
        "exams": [{"id": EXAM, "slug": "ssc-cgl", "name": "SSC CGL", "is_active": True}],
        "study_plans": [{"id": PLAN, "user_id": USER, "status": "active", "created_at": "2026-12-01T00:00:00Z"}],
        "topics": [{"id": TOPIC, "name": "Percentages", "subject_id": SUBJECT}],
        "subjects": [{"id": SUBJECT, "name": "Quantitative Aptitude"}],
        "study_tasks": [],
        "mock_correction_tasks": [{
            "id": CORRECTION, "user_id": USER, "mock_test_id": MOCK, "category": "concept_gap",
            "title": "Rebuild Percentages from the basics", "topic": TOPIC,
            "source_questions": ["q1", "q2"], "state": "drafted", "study_task_id": None,
            **correction,
        }],
    }


def _client(sb, user_id=USER) -> TestClient:
    app = FastAPI()
    app.include_router(study_os_api.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: {"id": user_id, "role": "user"}
    study_os_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    return TestClient(app)


APPLY = f"/api/study/mocks/correction-tasks/{CORRECTION}/apply"


# ── the table itself ──────────────────────────────────────────────────────────


def test_the_table_is_built_from_the_migrations_and_has_no_metadata_column(schema):
    assert {"why_this_task", "launch_type", "launch_entity_id", "launch_context", "topic_id", "subject_id",
            "exam_id", "scheduled_date", "source", "planned_minutes", "day_label", "day_ordinal"} <= set(schema)
    assert "metadata" not in schema
    assert schema["topic_id"] == "uuid" and schema["why_this_task"] == "jsonb" and schema["scheduled_date"] == "date"


def test_the_old_payload_is_refused_by_the_real_table(schema):
    """The production failure, reproduced: this is the row the code used to send."""
    old = {"user_id": USER, "plan_id": PLAN, "title": "t", "task_type": "mock_correction", "topic": TOPIC,
           "status": "planned", "metadata": {"source": "mock_correction"}}
    with pytest.raises(real.InsertRejected, match="metadata"):
        real.insert(old)


@pytest.mark.parametrize("bad,match", [
    ({"source": "mock"}, "study_tasks_source_check"),
    ({"topic_id": "not-a-uuid"}, "uuid"),
    ({"title": None}, "null value"),
])
def test_the_real_table_enforces_checks_types_and_not_null(schema, bad, match):
    row = {"user_id": USER, "title": "t", "status": "planned", **bad}
    with pytest.raises(real.InsertRejected, match=match):
        real.insert(row)


# ── apply a correction ────────────────────────────────────────────────────────


def test_apply_creates_a_real_task_for_today_and_marks_the_correction_applied(schema):
    sb = RealTasksSB(_correction_seed(), schema)
    res = _client(sb).post(APPLY)
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["state"] == "applied" and body["study_task_id"]

    (sent,) = sb.sent
    assert set(sent) <= set(schema), f"unknown columns: {set(sent) - set(schema)}"
    task = real.fetch(body["study_task_id"])
    today = datetime.now(timezone.utc).date().isoformat()
    assert task["topic_id"] == TOPIC and task["topic"] == "Percentages"
    assert task["subject_id"] == SUBJECT and task["subject"] == "Quantitative Aptitude"
    assert task["exam_id"] == EXAM
    assert task["scheduled_date"] == today and task["day_label"] == "Today"
    assert task["launch_type"] == "mock_correction" and task["launch_entity_id"] == MOCK
    assert task["task_type"] == "mock_correction" and task["status"] == "planned" and task["source"] == "user"
    assert task["plan_id"] == PLAN and task["user_id"] == USER
    assert task["planned_minutes"] and task["planned_minutes"] > 0
    context = {"source": "mock_correction", "mock_test_id": MOCK, "category": "concept_gap", "source_questions": ["q1", "q2"]}
    assert task["launch_context"] == context and task["why_this_task"] == context

    correction = sb.db["mock_correction_tasks"][0]
    assert correction["state"] == "applied" and correction["study_task_id"] == body["study_task_id"]
    assert correction["applied_at"]


def test_a_second_apply_is_idempotent(schema):
    sb = RealTasksSB(_correction_seed(), schema)
    client = _client(sb)
    first = client.post(APPLY).json()
    second = client.post(APPLY)
    assert second.status_code == 200
    assert second.json()["study_task_id"] == first["study_task_id"]
    assert len(sb.sent) == 1 and len(sb.db["study_tasks"]) == 1


def test_another_user_gets_404_and_nothing_is_written(schema):
    sb = RealTasksSB(_correction_seed(), schema)
    res = _client(sb, OTHER).post(APPLY)
    assert res.status_code == 404
    assert sb.sent == [] and sb.db["mock_correction_tasks"][0]["state"] == "drafted"


def test_a_typed_label_or_unknown_topic_id_never_reaches_topic_id(schema):
    """A manual mock's topic is the learner's own label; a deleted topic has no row."""
    sb = RealTasksSB(_correction_seed(topic="Polity"), schema)
    body = _client(sb).post(APPLY).json()
    task = real.fetch(body["study_task_id"])
    assert task["topic"] == "Polity" and task["topic_id"] is None and task["subject_id"] is None

    seed = _correction_seed()
    seed["topics"] = []
    sb = RealTasksSB(seed, schema)
    body = _client(sb).post(APPLY).json()
    task = real.fetch(body["study_task_id"])
    assert task["topic_id"] is None and task["topic"] is None


def test_apply_works_without_a_plan_or_a_target_exam(schema):
    seed = _correction_seed()
    seed["study_plans"], seed["profiles"] = [], [{"id": USER, "target_exam": None}]
    sb = RealTasksSB(seed, schema)
    res = _client(sb).post(APPLY)
    assert res.status_code == 200, res.text
    task = real.fetch(res.json()["study_task_id"])
    assert task["plan_id"] is None and task["exam_id"] is None


def test_no_orphan_task_when_the_correction_cannot_be_marked_applied(schema):
    class LinkFails(RealTasksSB):
        def table(self, name):
            query = super().table(name)
            if name == "mock_correction_tasks":
                def update(*_a, **_k):
                    raise RuntimeError("connection reset")
                query.update = update
            return query

    sb = LinkFails(_correction_seed(), schema)
    res = _client(sb).post(APPLY)
    assert res.status_code == 500
    (stored,) = sb.stored
    assert real.fetch(stored["id"]) is None, "the task must be removed"
    assert sb.db["study_tasks"] == [] and sb.db["mock_correction_tasks"][0]["state"] == "drafted"


def test_losing_a_concurrent_apply_returns_the_winner_and_keeps_one_task(schema):
    class Raced(RealTasksSB):
        """Another request marks the correction applied just after our task insert."""

        def table(self, name):
            query = super().table(name)
            if name == "study_tasks":
                real_insert, sb = query.insert, self

                def insert(payload, *a, **k):
                    out = real_insert(payload, *a, **k)
                    sb.db["mock_correction_tasks"][0].update(state="applied", study_task_id="winner-task")
                    return out

                query.insert = insert
            return query

    sb = Raced(_correction_seed(), schema)
    res = _client(sb).post(APPLY)
    assert res.status_code == 200, res.text
    assert res.json()["study_task_id"] == "winner-task"
    assert real.fetch(sb.stored[0]["id"]) is None and sb.db["study_tasks"] == []


# ── the other two inserts ─────────────────────────────────────────────────────


def test_the_planner_board_insert_fits_the_real_table(schema):
    sb = RealTasksSB(_seed_with_plan().db, schema)
    card = board.create_user_task(sb, "u-1", topic_id="t3", scheduled_date=board.window_dates()[0])
    (sent,) = sb.sent
    assert set(sent) <= set(schema), f"unknown columns: {set(sent) - set(schema)}"
    stored = real.fetch(card["id"])
    assert stored["source"] == "user" and stored["status"] == "planned"
    assert stored["scheduled_date"] == board.window_dates()[0]
    assert stored["why_this_task"]["placed_by"] == "user"


def test_the_planner_bulk_insert_fits_the_real_table(schema):
    sb = RealTasksSB(_seed(), schema)
    out = apply_plan(sb, "u-1")
    assert out["generated"] is True and out.get("applied") is True, out
    assert sb.sent, "the planner inserted no tasks"
    for row in sb.sent:
        assert set(row) <= set(schema), f"unknown columns: {set(row) - set(schema)}"
    assert len(sb.stored) == len(sb.sent) == len(sb.db["study_tasks"])
    assert all(r["source"] == "planner" and r["plan_version_id"] for r in sb.stored)
