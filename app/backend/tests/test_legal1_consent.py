"""LEGAL-1 — Terms / Privacy consent on profiles (migration 349).

POST /api/profile/consent stamps consented_at with the server clock and accepts
only the server's LEGAL_VERSION (LEGAL-1-FIX1); GET /api/auth/me reports the
consent state and current_version so the frontend can ask existing learners
once. Before the operator applies migration 349, reads report available=False
and writes answer 503.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.auth import get_current_user
from app.profile.consent import LEGAL_VERSION
from tests.persona_questions._stub import SBStub

PERM = {"id": "user-1", "email": "a@example.com", "name": "A", "role": "user", "is_anonymous": False, "permissions": []}
ANON = {**PERM, "id": "anon-1", "email": None, "is_anonymous": True}

APP_ROOT = Path(__file__).resolve().parents[2]
MIGRATION = APP_ROOT / "supabase" / "migrations" / "349_legal_1_consent.sql"
FRONTEND_VERSION_JS = APP_ROOT / "frontend" / "src" / "features" / "legal" / "version.js"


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
    res = _client(sb, PERM, monkeypatch).post("/api/profile/consent", json={"version": LEGAL_VERSION})
    assert res.status_code == 200
    row = sb.db["profiles"][0]
    assert row["consent_version"] == "2026-12-21"
    stamped = datetime.fromisoformat(row["consented_at"])
    assert before <= stamped <= datetime.now(timezone.utc) + timedelta(seconds=1)
    assert res.json()["consent"]["version"] == "2026-12-21"


def test_client_cannot_choose_consented_at(monkeypatch):
    sb = SBStub()
    sb.db["profiles"] = [{"id": PERM["id"], "full_name": "A"}]
    res = _client(sb, PERM, monkeypatch).post(
        "/api/profile/consent", json={"version": LEGAL_VERSION, "consented_at": "2001-01-01T00:00:00Z"}
    )
    assert res.status_code == 200
    assert not sb.db["profiles"][0]["consented_at"].startswith("2001")


@pytest.mark.parametrize(
    "version", ["2099-12-31", "2026-01-01", "2026-12-19", "", "latest", "2026-12-1", "2026/12/19", "<script>x"]
)
def test_only_the_server_legal_version_is_accepted(monkeypatch, version):
    sb = SBStub()
    sb.db["profiles"] = [{"id": PERM["id"], "full_name": "A"}]
    res = _client(sb, PERM, monkeypatch).post("/api/profile/consent", json={"version": version})
    assert res.status_code == 422
    assert res.json()["detail"] == {"code": "consent_version_mismatch", "current": LEGAL_VERSION}
    assert "consent_version" not in sb.db["profiles"][0]


def test_learner_on_2026_12_19_is_stale_and_old_version_is_refused(monkeypatch):
    """LEGAL-VER-2: consent to the previous version (2026-12-19) is out of
    date — /me reports it below current_version, so the sheet shows once —
    and re-posting the old version is a 422 consent_version_mismatch."""
    assert LEGAL_VERSION == "2026-12-21"
    sb = SBStub()
    sb.db["profiles"] = [
        {"id": PERM["id"], "full_name": "A", "consent_version": "2026-12-19",
         "consented_at": "2026-12-19T10:00:00+00:00"}
    ]
    c = _client(sb, PERM, monkeypatch)
    consent = c.get("/api/auth/me").json()["user"]["consent"]
    assert consent["version"] == "2026-12-19"
    assert consent["current_version"] == "2026-12-21"
    assert consent["version"] < consent["current_version"]
    res = c.post("/api/profile/consent", json={"version": "2026-12-19"})
    assert res.status_code == 422
    assert res.json()["detail"] == {"code": "consent_version_mismatch", "current": "2026-12-21"}
    assert sb.db["profiles"][0]["consent_version"] == "2026-12-19"


def test_oversized_version_is_refused_without_a_write(monkeypatch):
    sb = SBStub()
    sb.db["profiles"] = [{"id": PERM["id"], "full_name": "A"}]
    res = _client(sb, PERM, monkeypatch).post("/api/profile/consent", json={"version": "x" * 200})
    assert res.status_code == 422
    assert "consent_version" not in sb.db["profiles"][0]


def test_frontend_and_backend_legal_version_match():
    """A Terms/Privacy version bump must change both constants, or CI fails."""
    js = FRONTEND_VERSION_JS.read_text()
    m = re.search(r'export\s+const\s+LEGAL_VERSION\s*=\s*"([^"]+)"', js)
    assert m, f"LEGAL_VERSION not found in {FRONTEND_VERSION_JS}"
    assert m.group(1) == LEGAL_VERSION


def test_anonymous_guest_cannot_record_consent(monkeypatch):
    sb = SBStub()
    sb.db["profiles"] = [{"id": ANON["id"], "full_name": "Guest"}]
    res = _client(sb, ANON, monkeypatch).post("/api/profile/consent", json={"version": LEGAL_VERSION})
    assert res.status_code == 403
    assert "consent_version" not in sb.db["profiles"][0]


def test_me_reports_consent_state(monkeypatch):
    sb = SBStub()
    sb.db["profiles"] = [{"id": PERM["id"], "full_name": "A", "consent_version": None, "consented_at": None}]
    c = _client(sb, PERM, monkeypatch)
    assert c.get("/api/auth/me").json()["user"]["consent"] == {
        "available": True,
        "version": None,
        "consented_at": None,
        "current_version": LEGAL_VERSION,
    }
    c.post("/api/profile/consent", json={"version": LEGAL_VERSION})
    consent = c.get("/api/auth/me").json()["user"]["consent"]
    assert consent["available"] is True and consent["version"] == LEGAL_VERSION and consent["consented_at"]
    assert consent["current_version"] == LEGAL_VERSION


def test_me_reports_no_consent_state_for_guests(monkeypatch):
    sb = SBStub()
    sb.db["profiles"] = [{"id": ANON["id"], "full_name": "Guest"}]
    consent = _client(sb, ANON, monkeypatch).get("/api/auth/me").json()["user"]["consent"]
    assert consent["available"] is False
    assert consent["current_version"] == LEGAL_VERSION


def test_before_migration_349_reads_degrade_and_writes_503(monkeypatch):
    sb = _PreMigrationSB()
    sb.db["profiles"] = [{"id": PERM["id"], "full_name": "A"}]
    c = _client(sb, PERM, monkeypatch)
    assert c.get("/api/auth/me").json()["user"]["consent"]["available"] is False
    res = c.post("/api/profile/consent", json={"version": LEGAL_VERSION})
    assert res.status_code == 503
    assert res.json()["detail"]["code"] == "consent_unavailable"


def test_migration_349_is_additive_and_idempotent():
    sql = MIGRATION.read_text()
    assert "ADD COLUMN IF NOT EXISTS consented_at timestamptz" in sql
    assert "ADD COLUMN IF NOT EXISTS consent_version text" in sql
    lowered = sql.lower()
    # The only DROP is the idempotent re-create of its own trigger.
    assert re.findall(r"\bdrop\s+\w+", lowered) == ["drop trigger"]
    assert "drop trigger if exists tg_profiles_protect_consent_columns on public.profiles" in lowered
    for forbidden in ("update public.", "insert into", "set not null", "text not null", "timestamptz not null", " default "):
        assert forbidden not in lowered, forbidden
    # Migration 195 and its function stay untouched.
    assert "fn_profiles_protect_privileged_columns" not in lowered


def test_migration_349_protects_consent_columns_from_non_service_role():
    lowered = MIGRATION.read_text().lower()
    assert "create or replace function public.fn_profiles_protect_consent_columns()" in lowered
    assert "security definer" in lowered
    assert "before update on public.profiles" in lowered
    assert "execute function public.fn_profiles_protect_consent_columns()" in lowered
    # Same service_role detection idiom as migration 195.
    assert "coalesce(auth.role(), '') = 'service_role'" in lowered
    assert "current_setting('request.jwt.claims', true))::jsonb ->> 'role'" in lowered
    assert "new.consented_at := old.consented_at;" in lowered
    assert "new.consent_version := old.consent_version;" in lowered
    assert "raise" not in lowered.split("as $fn$")[1].split("$fn$")[0]
    # Inside the to_regclass guard, with a self-check for the trigger.
    guard = lowered.index("if to_regclass('public.profiles') is not null then")
    assert guard < lowered.index("create trigger tg_profiles_protect_consent_columns")
    assert "tgname = 'tg_profiles_protect_consent_columns'" in lowered
