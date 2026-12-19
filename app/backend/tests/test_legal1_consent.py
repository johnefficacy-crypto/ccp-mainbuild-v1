"""LEGAL-1 — Terms / Privacy consent on profiles (migration 349).

POST /api/profile/consent stamps consented_at with the server clock and the
LEGAL_VERSION the client showed; GET /api/auth/me reports the consent state so
the frontend can ask existing learners once. Before the operator applies
migration 349, reads report available=False and writes answer 503.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.auth import get_current_user
from tests.persona_questions._stub import SBStub

PERM = {"id": "user-1", "email": "a@example.com", "name": "A", "role": "user", "is_anonymous": False, "permissions": []}
ANON = {**PERM, "id": "anon-1", "email": None, "is_anonymous": True}

MIGRATION = Path(__file__).resolve().parents[2] / "supabase" / "migrations" / "349_legal_1_consent.sql"


class _PreMigrationSB(SBStub):
    """profiles has no consent columns yet: any query naming them fails."""

    def table(self, name):
        q = super().table(name)
        sb = self

        class _Q:
            def __init__(self, inner):
                self._inner = inner

            def __getattr__(self, attr):
                fn = getattr(self._inner, attr)

                def wrapped(*a, **k):
                    if any("consent" in str(x) for x in list(a) + list(k.values())):
                        raise RuntimeError("column profiles.consent_version does not exist")
                    out = fn(*a, **k)
                    return _Q(out) if out is self._inner else out

                return wrapped

        return _Q(q) if name == "profiles" else q


def _client(sb, user, monkeypatch):
    from app.api import auth, canonical

    monkeypatch.setattr(canonical, "get_supabase_admin", lambda: sb)
    monkeypatch.setattr(auth, "get_supabase_admin", lambda: sb)
    app = FastAPI()
    app.include_router(canonical.router_profile, prefix="/api")
    app.include_router(auth.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: user
    return TestClient(app)


def test_consent_is_recorded_with_server_time_and_version(monkeypatch):
    sb = SBStub()
    sb.db["profiles"] = [{"id": PERM["id"], "full_name": "A"}]
    before = datetime.now(timezone.utc) - timedelta(seconds=1)
    res = _client(sb, PERM, monkeypatch).post("/api/profile/consent", json={"version": "2026-12-19"})
    assert res.status_code == 200
    row = sb.db["profiles"][0]
    assert row["consent_version"] == "2026-12-19"
    stamped = datetime.fromisoformat(row["consented_at"])
    assert before <= stamped <= datetime.now(timezone.utc) + timedelta(seconds=1)
    assert res.json()["consent"]["version"] == "2026-12-19"


def test_client_cannot_choose_consented_at(monkeypatch):
    sb = SBStub()
    sb.db["profiles"] = [{"id": PERM["id"], "full_name": "A"}]
    res = _client(sb, PERM, monkeypatch).post(
        "/api/profile/consent", json={"version": "2026-12-19", "consented_at": "2001-01-01T00:00:00Z"}
    )
    assert res.status_code == 200
    assert not sb.db["profiles"][0]["consented_at"].startswith("2001")


@pytest.mark.parametrize("version", ["", "latest", "2026-12-1", "2026/12/19", "<script>x"])
def test_malformed_version_is_refused(monkeypatch, version):
    sb = SBStub()
    sb.db["profiles"] = [{"id": PERM["id"], "full_name": "A"}]
    res = _client(sb, PERM, monkeypatch).post("/api/profile/consent", json={"version": version})
    assert res.status_code == 422
    assert "consent_version" not in sb.db["profiles"][0]


def test_anonymous_guest_cannot_record_consent(monkeypatch):
    sb = SBStub()
    sb.db["profiles"] = [{"id": ANON["id"], "full_name": "Guest"}]
    res = _client(sb, ANON, monkeypatch).post("/api/profile/consent", json={"version": "2026-12-19"})
    assert res.status_code == 403
    assert "consent_version" not in sb.db["profiles"][0]


def test_me_reports_consent_state(monkeypatch):
    sb = SBStub()
    sb.db["profiles"] = [{"id": PERM["id"], "full_name": "A", "consent_version": None, "consented_at": None}]
    c = _client(sb, PERM, monkeypatch)
    assert c.get("/api/auth/me").json()["user"]["consent"] == {"available": True, "version": None, "consented_at": None}
    c.post("/api/profile/consent", json={"version": "2026-12-19"})
    consent = c.get("/api/auth/me").json()["user"]["consent"]
    assert consent["available"] is True and consent["version"] == "2026-12-19" and consent["consented_at"]


def test_me_reports_no_consent_state_for_guests(monkeypatch):
    sb = SBStub()
    sb.db["profiles"] = [{"id": ANON["id"], "full_name": "Guest"}]
    assert _client(sb, ANON, monkeypatch).get("/api/auth/me").json()["user"]["consent"]["available"] is False


def test_before_migration_349_reads_degrade_and_writes_503(monkeypatch):
    sb = _PreMigrationSB()
    sb.db["profiles"] = [{"id": PERM["id"], "full_name": "A"}]
    c = _client(sb, PERM, monkeypatch)
    assert c.get("/api/auth/me").json()["user"]["consent"]["available"] is False
    res = c.post("/api/profile/consent", json={"version": "2026-12-19"})
    assert res.status_code == 503
    assert res.json()["detail"]["code"] == "consent_unavailable"


def test_migration_349_is_additive_and_idempotent():
    sql = MIGRATION.read_text()
    assert "ADD COLUMN IF NOT EXISTS consented_at timestamptz" in sql
    assert "ADD COLUMN IF NOT EXISTS consent_version text" in sql
    lowered = sql.lower()
    for forbidden in ("drop ", "update public.", "insert into", "set not null", "text not null", "timestamptz not null", " default "):
        assert forbidden not in lowered, forbidden
