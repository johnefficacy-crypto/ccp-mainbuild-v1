"""Regression tests for the auth/authorization hardening in this branch.

Covers the security fixes landed alongside
``docs/audits/2026-06-25-auth-rbac-security-review.md``:

  * #3 — mentor-booking payment forgery: the API-layer tests left with the
    sample-mentor order and booking routes (removed by CLEAN-1; see
    ``tests/test_clean_1.py``). The DB-layer fix
    (migrations 195 + 196: no INSERT-capable client policy on
    ``mentor_bookings``) is unchanged.
  * #6 — study-task / focus-session IDOR (service-role queries must scope by
          user_id) and the end_session participation gate

The auth-role-resolution fix (#1) has its own suite in
``tests/test_auth_role_resolution.py``. Partner-request consent moved to the
partner-consent-lifecycle change (``tests/study_os/test_partner_consent_lifecycle.py``).
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.auth import get_current_user
from tests.persona_questions._stub import SBStub

# ─── Helpers ────────────────────────────────────────────────────────────────


PERM_A = {"id": "user-A", "email": "a@x.com", "role": "user", "is_anonymous": False, "permissions": []}


# ════════════════════════ #6 — study-task IDOR ══════════════════════════════


def _study_app(sb, user, monkeypatch):
    from app.api import canonical

    monkeypatch.setattr(canonical, "get_supabase_admin", lambda: sb)
    app = FastAPI()
    app.include_router(canonical.router_study)
    app.dependency_overrides[get_current_user] = lambda: user
    return TestClient(app)


def _seed_tasks():
    return SBStub({
        "study_tasks": [
            {"id": "t-A", "user_id": "user-A", "status": "planned", "plan_id": "p"},
            {"id": "t-B", "user_id": "user-B", "status": "planned", "plan_id": "p"},
        ],
        "study_sessions": [
            {"id": "s-B", "user_id": "user-B", "started_at": None, "ended_at": None},
        ],
    })


def test_update_task_cannot_touch_another_users_task(monkeypatch):
    sb = _seed_tasks()
    client = _study_app(sb, PERM_A, monkeypatch)
    r = client.put("/study/tasks/t-B", json={"status": "completed"})
    assert r.status_code == 404, r.text
    victim = next(t for t in sb.db["study_tasks"] if t["id"] == "t-B")
    assert victim["status"] == "planned", "victim task must be unchanged"


def test_update_task_allows_own_task(monkeypatch):
    sb = _seed_tasks()
    client = _study_app(sb, PERM_A, monkeypatch)
    r = client.put("/study/tasks/t-A", json={"status": "completed"})
    assert r.status_code == 200, r.text
    own = next(t for t in sb.db["study_tasks"] if t["id"] == "t-A")
    assert own["status"] == "completed"


def test_toggle_task_cannot_touch_another_users_task(monkeypatch):
    sb = _seed_tasks()
    client = _study_app(sb, PERM_A, monkeypatch)
    r = client.post("/study/plan/toggle", json={"task_id": "t-B"})
    assert r.status_code == 404, r.text
    victim = next(t for t in sb.db["study_tasks"] if t["id"] == "t-B")
    assert victim["status"] == "planned"


def test_focus_stop_cannot_end_another_users_session(monkeypatch):
    sb = _seed_tasks()
    client = _study_app(sb, PERM_A, monkeypatch)
    r = client.post("/study/focus/stop", json={"session_id": "s-B", "notes": "pwned"})
    assert r.status_code == 404, r.text
    victim = next(s for s in sb.db["study_sessions"] if s["id"] == "s-B")
    assert victim["ended_at"] is None and victim.get("notes") != "pwned"


# ════════════════════════ #6 — social: membership gate ══════════════════════
# Partner-request consent (request -> recipient accept/decline) is owned by the
# partner-consent-lifecycle change (migration 193 + test_partner_consent_lifecycle.py);
# this suite keeps only the session-membership gate, which is distinct.


def test_end_session_requires_participation():
    from app.study_os.social_sessions import end_session

    sb = SBStub({
        "social_session_attendance": [
            {"id": "att", "session_id": "sess", "user_id": "user-A"},
        ],
        "social_study_sessions": [
            {"id": "sess", "started_at": None, "ended_at": None,
             "verified_presence_minutes": None, "verified_focus_minutes": None},
        ],
    })
    # Non-participant cannot end the session.
    with pytest.raises(LookupError):
        end_session(sb, "user-Z", "sess")
    sess = sb.db["social_study_sessions"][0]
    assert sess["ended_at"] is None, "session must not be ended by a non-member"

    # Participant can.
    end_session(sb, "user-A", "sess")
    assert sb.db["social_study_sessions"][0]["ended_at"] is not None
