"""DATA-PLAN-UNIQ-1 — the planner's insert honours the one-active-plan index.

``uq_study_plans_one_active_per_user`` (migration 353) rejects a second
``status='active'`` row with SQLSTATE 23505. ``_persist`` only inserts when
``_active_plan`` reported no active plan, so that rejection means the read was
wrong (a lost read, or a concurrent creation). The contract pinned here: raise
``ActivePlanInvariantError``, log at error with the user id, write nothing else.
"""
from __future__ import annotations

from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import study_os as study_os_api
from app.core.auth import get_current_user
from app.study_os import planner
from app.study_os.planner import (
    ONE_ACTIVE_PLAN_INDEX,
    ActivePlanInvariantError,
    _is_one_active_plan_violation,
    apply_plan,
)
from tests.persona_questions._stub import SBStub
from tests.study_os.test_planner import _seed

_PG_MESSAGE = (
    'duplicate key value violates unique constraint "'
    + ONE_ACTIVE_PLAN_INDEX
    + '"'
)


class _ApiError(Exception):
    """Shape of ``postgrest.APIError``: fields on the object, dict in ``str``."""

    def __init__(self, code: str, message: str, details: str = "") -> None:
        self.code = code
        self.message = message
        self.details = details
        super().__init__({"code": code, "message": message, "details": details})


class _RecordingSB(SBStub):
    """Records every write, and raises *error* on ``study_plans.insert``."""

    def __init__(self, seed: dict[str, Any], error: Exception | None = None) -> None:
        super().__init__(seed)
        self.error = error
        self.writes: list[tuple[str, str]] = []
        self.plan_insert_attempts = 0

    def table(self, name):  # type: ignore[override]
        q = super().table(name)
        original_execute = q.execute

        def _execute(*a: Any, **k: Any):
            kind = None
            if q._pending_insert is not None:
                kind = "insert"
            elif getattr(q, "_pending_upsert", None) is not None:
                kind = "upsert"
            elif q._pending_update == "__delete__":
                kind = "delete"
            elif q._pending_update is not None:
                kind = "update"
            if kind:
                self.writes.append((name, kind))
            if name == "study_plans" and kind == "insert":
                self.plan_insert_attempts += 1
                if self.error is not None:
                    raise self.error
            return original_execute(*a, **k)

        q.execute = _execute  # type: ignore[assignment]
        return q


# ── classifier ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "exc,expected",
    [
        (_ApiError("23505", _PG_MESSAGE), True),
        (RuntimeError('{"code":"23505","message":"' + _PG_MESSAGE.replace('"', '\\"') + '"}'), True),
        # 23505 on some other constraint is not this invariant.
        (_ApiError("23505", 'duplicate key value violates unique constraint "study_plans_pkey"'), False),
        # The index name without the SQLSTATE is not a unique violation.
        (RuntimeError(f"timeout while checking {ONE_ACTIVE_PLAN_INDEX}"), False),
        (_ApiError("23502", 'null value in column "title"'), False),
        (RuntimeError("connection reset"), False),
    ],
)
def test_is_one_active_plan_violation(exc, expected):
    assert _is_one_active_plan_violation(exc) is expected


# ── insert path ────────────────────────────────────────────────────────────


def test_23505_on_the_index_raises_the_named_error_and_logs_the_user(caplog):
    sb = _RecordingSB(_seed(), error=_ApiError("23505", _PG_MESSAGE))

    with caplog.at_level("ERROR", logger=planner.logger.name):
        with pytest.raises(ActivePlanInvariantError) as raised:
            apply_plan(sb, "u-1")

    err = raised.value
    assert err.user_id == "u-1"
    assert "one-active-study-plan-per-user invariant" in str(err)
    assert ONE_ACTIVE_PLAN_INDEX in str(err)
    # The original database error is kept as the cause.
    assert isinstance(err.__cause__, _ApiError)

    errors = [r for r in caplog.records if r.levelname == "ERROR"]
    assert len(errors) == 1
    message = errors[0].getMessage()
    assert "user=u-1" in message
    assert "one-active-plan invariant violated" in message
    assert ONE_ACTIVE_PLAN_INDEX in message


def test_violation_is_not_retried_and_falls_back_to_no_write():
    sb = _RecordingSB(_seed(), error=_ApiError("23505", _PG_MESSAGE))

    with pytest.raises(ActivePlanInvariantError):
        apply_plan(sb, "u-1")

    # One attempt, and it is the only write of any kind: no retry, nothing
    # archived or updated to make room, no version / task / audit row.
    assert sb.plan_insert_attempts == 1
    assert sb.writes == [("study_plans", "insert")]
    assert sb.db.get("study_plans", []) == []
    assert sb.db.get("study_plan_versions", []) == []
    assert sb.db.get("study_tasks", []) == []
    assert sb.db.get("study_adaptation_events", []) == []


def test_existing_plans_are_untouched_by_a_violation():
    """A lost ``_active_plan`` read: the active plan exists but was not seen."""
    seed = _seed()
    seed["study_plans"] = [
        {"id": "p-live", "user_id": "u-1", "status": "active", "title": "Live"},
        {"id": "p-old", "user_id": "u-1", "status": "archived", "title": "Old"},
    ]
    sb = _RecordingSB(seed, error=_ApiError("23505", _PG_MESSAGE))
    before = [dict(p) for p in sb.db["study_plans"]]
    original = planner._active_plan
    planner._active_plan = lambda *_a, **_k: None  # type: ignore[assignment]
    try:
        with pytest.raises(ActivePlanInvariantError):
            apply_plan(sb, "u-1")
    finally:
        planner._active_plan = original  # type: ignore[assignment]

    assert sb.db["study_plans"] == before
    assert ("study_plans", "update") not in sb.writes
    assert ("study_plans", "delete") not in sb.writes


def test_other_insert_failures_keep_the_existing_fail_closed_envelope():
    """Only this index raises; a 23502 is still ``plan_persist_failed``."""
    sb = _RecordingSB(_seed(), error=_ApiError("23502", 'null value in column "title"'))
    out = apply_plan(sb, "u-1")

    assert out["generated"] is False
    assert out["reason"] == "plan_persist_failed"


def test_normal_insert_creates_exactly_one_active_plan_row():
    sb = _RecordingSB(_seed())
    out = apply_plan(sb, "u-1")

    assert out["generated"] is True
    assert sb.plan_insert_attempts == 1
    plans = sb.db["study_plans"]
    assert len(plans) == 1
    assert plans[0]["status"] == "active"
    assert plans[0]["user_id"] == "u-1"

    # A second apply reuses the active plan instead of inserting another.
    again = apply_plan(sb, "u-1")
    assert again["generated"] is True
    assert sb.plan_insert_attempts == 1
    assert len([p for p in sb.db["study_plans"] if p["status"] == "active"]) == 1


# ── how it surfaces to a caller ────────────────────────────────────────────


def test_apply_route_reports_a_plan_failure_not_an_empty_success(caplog):
    seed = _seed()
    # Unlock the onboarding-calibration gate so the request reaches the insert.
    seed["user_exam_calibration"] = [
        {"id": "cal-route", "user_id": "u-1", "exam_id": "exam-1", "status": "skipped"}
    ]
    sb = _RecordingSB(seed, error=_ApiError("23505", _PG_MESSAGE))
    app = FastAPI()
    app.include_router(study_os_api.router, prefix="/api")
    study_os_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    app.dependency_overrides[get_current_user] = lambda: {"id": "u-1", "role": "user"}

    with caplog.at_level("ERROR"):
        r = TestClient(app, raise_server_exceptions=False).post("/api/study/plan/apply", json={})

    assert r.status_code == 500
    assert sb.plan_insert_attempts == 1
    assert "one-active-plan invariant violated user=u-1" in caplog.text
    assert "ActivePlanInvariantError" in caplog.text
