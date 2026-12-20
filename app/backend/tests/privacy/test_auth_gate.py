"""PRIV-1 — an account in its deletion grace period is disabled at the API."""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.core import auth


def _client(monkeypatch, app_metadata):
    user = SimpleNamespace(id="u-1", email=None, phone="919000000001", user_metadata={}, app_metadata=app_metadata)
    admin = SimpleNamespace(auth=SimpleNamespace(get_user=lambda _t: SimpleNamespace(user=user)))
    monkeypatch.setattr(auth, "get_supabase_admin", lambda: admin)
    auth._token_cache.clear()
    app = FastAPI()

    def ok(user: dict = Depends(auth.get_current_user)):
        return {"id": user["id"]}

    for path in ("/api/me/delete", "/api/me/delete/cancel", "/api/me/delete/relock",
                 "/api/me/export", "/api/study/mission-control"):
        app.add_api_route(path, ok, methods=["GET"])
    return TestClient(app, headers={"Authorization": "Bearer tok"})


def test_normal_accounts_pass(monkeypatch):
    client = _client(monkeypatch, {"role": "user"})
    assert client.get("/api/study/mission-control").status_code == 200


@pytest.mark.parametrize("path", ["/api/study/mission-control", "/api/me/export"])
def test_scheduled_accounts_are_refused_everywhere_else(monkeypatch, path):
    client = _client(monkeypatch, {"role": "user", "deletion_scheduled_at": "2026-12-27T10:00:00+00:00"})
    # Twice: the second answer comes from the token cache and must match.
    for _ in range(2):
        resp = client.get(path)
        assert resp.status_code == 403
        assert resp.json()["detail"] == {
            "code": "account_deletion_scheduled",
            "message": "This account is scheduled for deletion.",
            "scheduled_for": "2026-12-27T10:00:00+00:00",
        }


@pytest.mark.parametrize("path", ["/api/me/delete", "/api/me/delete/cancel", "/api/me/delete/relock"])
def test_scheduled_accounts_can_reach_status_cancel_and_relock(monkeypatch, path):
    client = _client(monkeypatch, {"role": "user", "deletion_scheduled_at": "2026-12-27T10:00:00+00:00"})
    assert client.get(path).status_code == 200


def test_the_marker_cannot_come_from_client_writable_metadata(monkeypatch):
    user = SimpleNamespace(id="u-1", user_metadata={"deletion_scheduled_at": "x"}, app_metadata={})
    assert auth._serialize_user(user)["deletion_scheduled_at"] is None
