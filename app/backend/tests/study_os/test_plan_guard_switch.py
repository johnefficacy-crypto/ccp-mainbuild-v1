"""PLAN-GUARD-1 — a target-exam switch is atomic.

Incident (operator-verified 2026-12-19): an account sat with ZERO active study
plans for six days. ``PUT /api/study/target-exam`` archived the old plan, then
regenerated best-effort; the regeneration failed once, transiently, and
``archived`` is terminal with both regen entry points requiring an active plan.

Contract pinned here:

* created            → switch stands, exactly one active plan, for the new exam
* calibration_required → switch stands with no plan (the user can only calibrate
                         for the exam ``profiles.target_exam`` points at)
* anything else      → fully rolled back, HTTP 409 ``plan_regeneration_failed``
* two ``status='active'`` rows never exist for one user, at any step
* the plan read reports ``plan_state: "none"`` for an already-stranded account
"""
from __future__ import annotations

from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import canonical as canonical_api
from app.api import study_os as study_os_api
from app.core.auth import get_current_user
from tests.persona_questions._stub import SBStub
from tests.study_os.test_exam_switch_regenerates import _NEW, _OLD, _seed

_URL = "/api/study/target-exam?confirm_archive=true"


def _client(sb: SBStub) -> TestClient:
    app = FastAPI()
    app.include_router(study_os_api.router, prefix="/api")
    app.include_router(canonical_api.router_study, prefix="/api")
    study_os_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    canonical_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    app.dependency_overrides[get_current_user] = lambda: {"id": "u-1", "role": "user"}
    return TestClient(app, raise_server_exceptions=False)


def _plans(sb: SBStub) -> list[dict[str, Any]]:
    return list(sb.db.get("study_plans") or [])


def _active(sb: SBStub) -> list[dict[str, Any]]:
    return [p for p in _plans(sb) if p.get("status") == "active"]


def _plan(sb: SBStub, plan_id: str) -> dict[str, Any]:
    return [p for p in _plans(sb) if p.get("id") == plan_id][0]


def _watch_active_invariant(sb: SBStub) -> list[str]:
    """Record a violation if >1 active plan exists after ANY database call.

    Recorded rather than asserted in place: the planner wraps its writes in
    ``_safe``, which would swallow an AssertionError raised mid-flight.
    """
    violations: list[str] = []
    original_table = sb.table

    def table(name: str):
        query = original_table(name)
        original_execute = query.execute

        def execute(*a: Any, **k: Any):
            result = original_execute(*a, **k)
            active = _active(sb)
            if len(active) > 1:
                violations.append(f"after {name}: {[p.get('id') for p in active]}")
            return result

        query.execute = execute
        return query

    sb.table = table  # type: ignore[method-assign]
    return violations


def _seed_with_end_date(end_date: str | None = "2099-01-31", **kw: Any) -> dict[str, Any]:
    seed = _seed(with_active_plan=True, **kw)
    seed["study_plans"][0]["end_date"] = end_date
    return seed


def _assert_fully_rolled_back(sb: SBStub, *, end_date: str | None = "2099-01-31") -> None:
    old = _plan(sb, "p-old")
    assert old["status"] == "active"
    assert old.get("end_date") == end_date
    assert str(old.get("exam_id")) == _OLD
    assert [p["id"] for p in _active(sb)] == ["p-old"]
    assert sb.db["profiles"][0]["target_exam"] == _OLD
    assert sb.db["aspirant_preferences"][0]["target_exams"] == ["old-exam"]


# ── the reason classifier ──────────────────────────────────────────────────


def test_commit_list_is_exactly_calibration_required():
    assert study_os_api.SWITCH_COMMIT_REASONS == frozenset({"calibration_required"})


@pytest.mark.parametrize(
    "reason,commits",
    [
        ("calibration_required", True),
        ("no_locked_coverage", False),
        ("planner_activation_disabled", False),
        ("error", False),
        ("plan_persist_failed", False),
        ("version_persist_failed", False),
        ("task_persist_failed", False),
        ("all_topics_muted", False),
        ("no_target_exam", False),
        ("target_changed", False),
        ("a_reason_nobody_has_seen_yet", False),
        ("", False),
        (None, False),
    ],
)
def test_switch_commits_without_plan(reason, commits):
    assert study_os_api.switch_commits_without_plan(reason) is commits


# ── created ────────────────────────────────────────────────────────────────


def test_created_switch_lands_on_new_exam_with_one_active_plan():
    sb = SBStub(_seed_with_end_date())
    violations = _watch_active_invariant(sb)
    r = _client(sb).put(_URL, json={"exam_id": _NEW})

    assert r.status_code == 200
    assert r.json()["plan"] == {"created": True, "reason": None}
    assert _plan(sb, "p-old")["status"] == "archived"
    active = _active(sb)
    assert len(active) == 1
    assert str(active[0]["exam_id"]) == _NEW
    assert sb.db["profiles"][0]["target_exam"] == _NEW
    assert sb.db["aspirant_preferences"][0]["target_exams"] == ["new-exam", "old-exam"]
    assert violations == []


# ── rollback path ──────────────────────────────────────────────────────────


def test_not_created_with_a_reason_rolls_back_and_409s_with_it(monkeypatch):
    sb = SBStub(_seed_with_end_date())
    violations = _watch_active_invariant(sb)
    monkeypatch.setattr(
        study_os_api,
        "_apply_plan_envelope",
        lambda *_a, **_k: {"generated": False, "reason": "planner_activation_disabled"},
    )
    r = _client(sb).put(_URL, json={"exam_id": _NEW})

    assert r.status_code == 409
    assert r.json() == {
        "code": "plan_regeneration_failed",
        "reason": "planner_activation_disabled",
        "rolled_back": True,
        "failed_steps": [],
        "target_exam_unchanged": _OLD,
    }
    _assert_fully_rolled_back(sb)
    assert violations == []


def test_no_locked_coverage_rolls_back_through_the_real_planner():
    sb = SBStub(_seed_with_end_date(plannable_new_exam=False))
    violations = _watch_active_invariant(sb)
    r = _client(sb).put(_URL, json={"exam_id": _NEW})

    assert r.status_code == 409
    body = r.json()
    assert body["reason"] == "no_locked_coverage"
    assert body["rolled_back"] is True
    _assert_fully_rolled_back(sb)
    assert violations == []


def test_previous_end_date_of_none_is_restored_as_none():
    sb = SBStub(_seed_with_end_date(end_date=None, plannable_new_exam=False))
    r = _client(sb).put(_URL, json={"exam_id": _NEW})

    assert r.status_code == 409
    _assert_fully_rolled_back(sb, end_date=None)


def test_unrecognised_reason_rolls_back_fail_safe(monkeypatch):
    sb = SBStub(_seed_with_end_date())
    monkeypatch.setattr(
        study_os_api,
        "_apply_plan_envelope",
        lambda *_a, **_k: {"generated": False, "reason": "a_reason_nobody_has_seen_yet"},
    )
    r = _client(sb).put(_URL, json={"exam_id": _NEW})

    assert r.status_code == 409
    assert r.json()["reason"] == "a_reason_nobody_has_seen_yet"
    _assert_fully_rolled_back(sb)


def test_missing_reason_is_reported_as_error(monkeypatch):
    sb = SBStub(_seed_with_end_date())
    monkeypatch.setattr(
        study_os_api, "_apply_plan_envelope", lambda *_a, **_k: {"generated": False}
    )
    r = _client(sb).put(_URL, json={"exam_id": _NEW})

    assert r.status_code == 409
    assert r.json()["reason"] == "error"
    _assert_fully_rolled_back(sb)


def test_regen_exception_rolls_back_with_reason_error_and_logs(monkeypatch, caplog):
    sb = SBStub(_seed_with_end_date())
    violations = _watch_active_invariant(sb)

    def _boom(*_a: Any, **_k: Any) -> dict[str, Any]:
        raise RuntimeError("transient blip")

    monkeypatch.setattr(study_os_api, "_apply_plan_envelope", _boom)
    with caplog.at_level("ERROR"):
        r = _client(sb).put(_URL, json={"exam_id": _NEW})

    assert r.status_code == 409
    body = r.json()
    assert body["reason"] == "error"
    assert body["rolled_back"] is True
    assert body["target_exam_unchanged"] == _OLD
    _assert_fully_rolled_back(sb)
    assert violations == []
    # Still logged, with the reason, so a blip is distinguishable from a gate.
    assert "plan regeneration failed" in caplog.text
    assert "reason=error" in caplog.text
    assert "transient blip" in caplog.text


def test_no_active_plan_and_regen_fails_leaves_no_orphan_state(monkeypatch):
    sb = SBStub(_seed(with_active_plan=False))
    violations = _watch_active_invariant(sb)
    monkeypatch.setattr(
        study_os_api,
        "_apply_plan_envelope",
        lambda *_a, **_k: {"generated": False, "reason": "no_locked_coverage"},
    )
    r = _client(sb).put(_URL, json={"exam_id": _NEW})

    assert r.status_code == 409
    assert r.json()["rolled_back"] is True
    assert _plans(sb) == []
    assert sb.db["profiles"][0]["target_exam"] == _OLD
    assert sb.db["aspirant_preferences"][0]["target_exams"] == ["old-exam"]
    assert violations == []


def test_rollback_removes_a_preferences_row_the_switch_created(monkeypatch):
    seed = _seed(with_active_plan=False)
    seed["aspirant_preferences"] = []
    sb = SBStub(seed)
    monkeypatch.setattr(
        study_os_api,
        "_apply_plan_envelope",
        lambda *_a, **_k: {"generated": False, "reason": "error"},
    )
    r = _client(sb).put(_URL, json={"exam_id": _NEW})

    assert r.status_code == 409
    assert sb.db["aspirant_preferences"] == []
    assert sb.db["profiles"][0]["target_exam"] == _OLD


def test_rollback_never_resurrects_old_plan_beside_another_active_row(monkeypatch):
    """If regeneration left an active row behind yet reported failure, the old
    plan stays archived and the response says the rollback was not clean."""
    sb = SBStub(_seed_with_end_date())
    violations = _watch_active_invariant(sb)

    def _leaves_a_row(*_a: Any, **_k: Any) -> dict[str, Any]:
        sb.db["study_plans"].append(
            {"id": "p-stray", "user_id": "u-1", "status": "active", "exam_id": _NEW}
        )
        return {"generated": False, "reason": "task_persist_failed"}

    monkeypatch.setattr(study_os_api, "_apply_plan_envelope", _leaves_a_row)
    r = _client(sb).put(_URL, json={"exam_id": _NEW})

    assert r.status_code == 409
    assert r.json()["rolled_back"] is False
    assert r.json()["failed_steps"] == ["study_plans.restore"]
    assert [p["id"] for p in _active(sb)] == ["p-stray"]
    assert violations == []


# ── a compensating step itself fails ───────────────────────────────────────


def _fail_writes(sb: SBStub, table_name: str, should_fail) -> None:
    """Make ``update`` on *table_name* raise at execute when should_fail(patch)."""
    original_table = sb.table

    def table(name: str):
        query = original_table(name)
        if name == table_name:
            original_update = query.update

            def update(patch: Any):
                if isinstance(patch, dict) and should_fail(patch):
                    def _raise(*_a: Any, **_k: Any):
                        raise RuntimeError(f"{table_name} write failed")

                    query.execute = _raise
                    return query
                return original_update(patch)

            query.update = update
        return query

    sb.table = table  # type: ignore[method-assign]


def _calibrate(sb: SBStub, exam_id: str) -> None:
    sb.db.setdefault("user_exam_calibration", []).append(
        {
            "id": f"cal-{exam_id[:4]}",
            "user_id": "u-1",
            "exam_id": exam_id,
            "status": "completed",
            "required_subject_set_hash": None,
            "attempts_used": 1,
        }
    )


def test_archive_restore_fails_then_plan_state_none_and_generate_recovers(
    monkeypatch, caplog
):
    """Worst reachable outcome of a failed unwind: old exam, zero active plans.

    The response must not claim a clean rollback, the plan read must report
    ``plan_state: "none"`` so the banner appears, and Generate must work.
    """
    sb = SBStub(_seed_with_end_date())
    violations = _watch_active_invariant(sb)
    _fail_writes(sb, "study_plans", lambda patch: patch.get("status") == "active")
    real_envelope = study_os_api._apply_plan_envelope
    monkeypatch.setattr(
        study_os_api,
        "_apply_plan_envelope",
        lambda *_a, **_k: {"generated": False, "reason": "error"},
    )
    client = _client(sb)
    with caplog.at_level("ERROR"):
        r = client.put(_URL, json={"exam_id": _NEW})

    assert r.status_code == 409
    assert r.json() == {
        "code": "plan_regeneration_failed",
        "reason": "error",
        "rolled_back": False,
        "failed_steps": ["study_plans.restore"],
        # The exam itself WAS put back.
        "target_exam_unchanged": _OLD,
    }
    # What the user is left with: old exam, old plan still archived, no plan.
    assert sb.db["profiles"][0]["target_exam"] == _OLD
    assert sb.db["aspirant_preferences"][0]["target_exams"] == ["old-exam"]
    assert _plan(sb, "p-old")["status"] == "archived"
    assert _active(sb) == []
    # Logged at error with the user id and the failed step.
    failures = [
        rec for rec in caplog.records
        if rec.levelname == "ERROR" and "rollback step failed" in rec.getMessage()
    ]
    assert len(failures) == 1
    assert "user=u-1" in failures[0].getMessage()
    assert "step=study_plans.restore" in failures[0].getMessage()
    assert "failed_steps=study_plans.restore" in caplog.text

    # §2D still fires, so the banner recovers them …
    assert client.get("/api/study/plan").json()["plan_state"] == "none"

    # … and Generate (the existing apply path) produces exactly one active plan.
    monkeypatch.setattr(study_os_api, "_apply_plan_envelope", real_envelope)
    _calibrate(sb, _OLD)
    applied = client.post("/api/study/plan/apply", json={})
    assert applied.status_code == 200
    active = _active(sb)
    assert len(active) == 1
    assert str(active[0]["exam_id"]) == _OLD
    assert client.get("/api/study/plan").json()["plan_state"] == "active"
    assert violations == []


def test_profile_restore_fails_leaves_new_exam_with_no_plan_not_a_mismatched_one(
    monkeypatch, caplog
):
    """If the profile cannot be put back, the old plan is NOT reactivated.

    New exam + the old exam's plan active would be silently refilled with the
    new exam's tasks. New exam + zero plans is the state the banner recovers.
    """
    sb = SBStub(_seed_with_end_date())
    violations = _watch_active_invariant(sb)
    _fail_writes(sb, "profiles", lambda patch: patch.get("target_exam") == _OLD)
    real_envelope = study_os_api._apply_plan_envelope
    monkeypatch.setattr(
        study_os_api,
        "_apply_plan_envelope",
        lambda *_a, **_k: {"generated": False, "reason": "error"},
    )
    client = _client(sb)
    with caplog.at_level("ERROR"):
        r = client.put(_URL, json={"exam_id": _NEW})

    assert r.status_code == 409
    body = r.json()
    assert body["rolled_back"] is False
    assert body["failed_steps"] == ["profiles.restore", "study_plans.restore"]
    # Not unchanged, so not claimed.
    assert body["target_exam_unchanged"] is None
    assert sb.db["profiles"][0]["target_exam"] == _NEW
    assert _plan(sb, "p-old")["status"] == "archived"
    assert _active(sb) == []
    assert "user=u-1 step=profiles.restore" in caplog.text
    assert "user=u-1 step=study_plans.restore" in caplog.text

    assert client.get("/api/study/plan").json()["plan_state"] == "none"

    monkeypatch.setattr(study_os_api, "_apply_plan_envelope", real_envelope)
    applied = client.post("/api/study/plan/apply", json={})
    assert applied.status_code == 200
    active = _active(sb)
    assert len(active) == 1
    assert str(active[0]["exam_id"]) == _NEW
    assert violations == []


def test_preferences_restore_failure_is_named_and_does_not_block_the_rest(monkeypatch):
    sb = SBStub(_seed_with_end_date())
    _fail_writes(
        sb, "aspirant_preferences", lambda patch: patch.get("target_exams") == ["old-exam"]
    )
    monkeypatch.setattr(
        study_os_api,
        "_apply_plan_envelope",
        lambda *_a, **_k: {"generated": False, "reason": "error"},
    )
    r = _client(sb).put(_URL, json={"exam_id": _NEW})

    body = r.json()
    assert body["rolled_back"] is False
    assert body["failed_steps"] == ["aspirant_preferences.restore"]
    assert body["target_exam_unchanged"] == _OLD
    # Exam and plan are back; only the preferences array kept the new slug.
    assert sb.db["profiles"][0]["target_exam"] == _OLD
    assert [p["id"] for p in _active(sb)] == ["p-old"]
    assert sb.db["aspirant_preferences"][0]["target_exams"] == ["new-exam", "old-exam"]


# ── same exam ──────────────────────────────────────────────────────────────


def test_same_exam_never_archives_even_when_regen_fails(monkeypatch):
    sb = SBStub(_seed_with_end_date())
    updates: list[dict[str, Any]] = []
    original_table = sb.table

    def table(name: str):
        query = original_table(name)
        if name == "study_plans":
            original_update = query.update

            def update(patch: dict[str, Any]):
                updates.append(patch)
                return original_update(patch)

            query.update = update
        return query

    sb.table = table  # type: ignore[method-assign]
    monkeypatch.setattr(
        study_os_api,
        "_apply_plan_envelope",
        lambda *_a, **_k: {"generated": False, "reason": "error"},
    )
    r = _client(sb).put("/api/study/target-exam", json={"exam_id": _OLD})

    assert r.status_code == 409
    assert updates == []  # no archive, so no restore either
    _assert_fully_rolled_back(sb)


def test_same_exam_success_keeps_the_plan_active():
    sb = SBStub(_seed_with_end_date())
    r = _client(sb).put("/api/study/target-exam", json={"exam_id": _OLD})

    assert r.status_code == 200
    assert [p["id"] for p in _active(sb)] == ["p-old"]
    assert _plan(sb, "p-old").get("end_date") == "2099-01-31"


# ── commit path: calibration_required ──────────────────────────────────────


def test_uncalibrated_exam_commits_the_switch_without_a_plan():
    sb = SBStub(_seed_with_end_date(calibrated_for_new=False))
    violations = _watch_active_invariant(sb)
    restores: list[dict[str, Any]] = []
    original_table = sb.table

    def table(name: str):
        query = original_table(name)
        if name == "study_plans":
            original_update = query.update

            def update(patch: dict[str, Any]):
                if patch.get("status") == "active":
                    restores.append(patch)
                return original_update(patch)

            query.update = update
        return query

    sb.table = table  # type: ignore[method-assign]
    r = _client(sb).put(_URL, json={"exam_id": _NEW})

    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["selected_exam"]["id"] == _NEW
    assert body["plan"] == {
        "created": False,
        "reason": "calibration_required",
        "next": "calibrate",
    }
    assert sb.db["profiles"][0]["target_exam"] == _NEW
    assert sb.db["aspirant_preferences"][0]["target_exams"] == ["new-exam", "old-exam"]
    assert _plan(sb, "p-old")["status"] == "archived"
    assert _active(sb) == []
    assert restores == []  # no rollback ran
    assert violations == []


def test_after_calibration_generate_creates_exactly_one_active_plan():
    sb = SBStub(_seed_with_end_date(calibrated_for_new=False))
    violations = _watch_active_invariant(sb)
    client = _client(sb)
    assert client.put(_URL, json={"exam_id": _NEW}).status_code == 200
    assert _active(sb) == []
    # The stranded-but-routable state is visible to the Plan page.
    assert client.get("/api/study/plan").json()["plan_state"] == "none"

    sb.db.setdefault("user_exam_calibration", []).append(
        {
            "id": "cal-new",
            "user_id": "u-1",
            "exam_id": _NEW,
            "status": "completed",
            "required_subject_set_hash": None,
            "attempts_used": 1,
        }
    )
    r = client.post("/api/study/plan/apply", json={})

    assert r.status_code == 200
    active = _active(sb)
    assert len(active) == 1
    assert str(active[0]["exam_id"]) == _NEW
    assert _plan(sb, "p-old")["status"] == "archived"
    assert client.get("/api/study/plan").json()["plan_state"] == "active"
    assert violations == []


def test_brand_new_user_can_pick_a_first_exam(caplog):
    seed = _seed(with_active_plan=False, calibrated_for_new=False)
    seed["profiles"] = [{"id": "u-1", "target_exam": None}]
    seed["aspirant_preferences"] = []
    sb = SBStub(seed)
    with caplog.at_level("ERROR"):
        r = _client(sb).put("/api/study/target-exam", json={"exam_id": _NEW})

    assert r.status_code == 200
    assert r.json()["plan"] == {
        "created": False,
        "reason": "calibration_required",
        "next": "calibrate",
    }
    assert sb.db["profiles"][0]["target_exam"] == _NEW
    assert sb.db["aspirant_preferences"][0]["target_exams"] == ["new-exam"]
    assert _plans(sb) == []
    # No error path taken.
    assert "plan regeneration failed" not in caplog.text
    assert "rolled back" not in caplog.text


# ── plan read: plan_state ──────────────────────────────────────────────────


def test_plan_read_reports_none_for_a_stranded_account_and_writes_nothing():
    seed = _seed(with_active_plan=True)
    seed["study_plans"][0]["status"] = "archived"
    sb = SBStub(seed)
    before = [dict(p) for p in _plans(sb)]
    body = _client(sb).get("/api/study/plan").json()

    assert body["plan"] is None
    assert body["tasks"] == []
    assert body["plan_state"] == "none"
    assert _plans(sb) == before  # no write, no auto-generate


def test_plan_read_reports_active_when_a_plan_exists():
    sb = SBStub(_seed(with_active_plan=True))
    body = _client(sb).get("/api/study/plan").json()

    assert body["plan"]["id"] == "p-old"
    assert body["plan_state"] == "active"


def test_plan_read_reports_no_target_before_an_exam_is_chosen():
    seed = _seed(with_active_plan=False)
    seed["profiles"] = [{"id": "u-1", "target_exam": None}]
    body = _client(SBStub(seed)).get("/api/study/plan").json()

    assert body["plan_state"] == "no_target"


def test_plan_read_never_reports_none_on_a_failed_read():
    """A read blip must not look like a stranded account."""
    sb = SBStub(_seed(with_active_plan=True))
    original_table = sb.table

    def table(name: str):
        if name == "study_plans":
            raise RuntimeError("db down")
        return original_table(name)

    sb.table = table  # type: ignore[method-assign]
    body = _client(sb).get("/api/study/plan").json()

    assert body["plan"] is None
    assert body["plan_state"] == "unknown"
