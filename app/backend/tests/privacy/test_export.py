"""PRIV-1 — GET /api/me/export."""
from __future__ import annotations

import io
import json
import zipfile
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import privacy as privacy_api
from app.core.auth import get_current_user
from app.privacy import export
from app.privacy.user_data_registry import AREAS, NOT_PERSONAL, REGISTRY, _walk
from tests.privacy._seed import U1, U2, PrivacyStub, seeded_db, users

NOW = datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc)


@pytest.fixture()
def ctx(monkeypatch):
    sb = PrivacyStub(seeded_db(), users())
    monkeypatch.setattr(privacy_api, "get_supabase_admin", lambda: sb)
    clock = {"now": NOW}
    monkeypatch.setattr(privacy_api, "_now", lambda: clock["now"])
    app = FastAPI()
    app.include_router(privacy_api.router, prefix="/api")
    who = {"user": {"id": U1, "role": "user", "phone": "919000000001", "email": None}}
    app.dependency_overrides[get_current_user] = lambda: who["user"]
    return TestClient(app), sb, clock, who


def _unzip(resp) -> dict[str, object]:
    archive = zipfile.ZipFile(io.BytesIO(resp.content))
    return {name: archive.read(name).decode() for name in archive.namelist()}


def test_export_is_a_zip_with_one_json_file_per_area(ctx):
    client, _sb, _clock, _who = ctx
    resp = client.get("/api/me/export")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/zip"
    assert "attachment" in resp.headers["content-disposition"]
    assert resp.headers["cache-control"] == "no-store"
    files = _unzip(resp)
    assert set(files) == {f"{a}.json" for a in AREAS} | {"README.txt", "account.json", "manifest.json"}
    account = json.loads(files["account.json"])
    assert account["user_id"] == U1
    assert account["consent"] == {"consented_at": "2026-12-19T00:00:00+00:00", "consent_version": "2026-12-19"}


def test_export_has_the_callers_rows_from_every_registry_table_and_nobody_elses(ctx):
    client, _sb, _clock, _who = ctx
    files = _unzip(client.get("/api/me/export"))
    exported: dict[str, list[dict]] = {}
    for area in AREAS:
        exported.update(json.loads(files[f"{area}.json"]))

    for entry in REGISTRY:
        if entry.policy == NOT_PERSONAL:
            continue
        rows = exported.get(entry.table)
        assert rows, f"{entry.table} missing from the export"
        assert len(rows) == len(entry.columns), entry.table
        for dropped in entry.export_drop:
            assert all(dropped not in row for row in rows), f"{entry.table}.{dropped} leaked"
        for child in _walk(entry.children):
            if child.export:
                assert exported.get(child.table), f"{child.table} missing from the export"
            else:
                assert child.table not in exported

    # Nothing of the other learner anywhere in the archive.
    blob = "\n".join(files.values())
    assert U2 not in blob
    assert "u2@example.test" not in blob
    assert ":u2" not in blob and "-u2" not in blob


def test_second_export_within_24_hours_is_refused_then_allowed(ctx):
    client, sb, clock, _who = ctx
    assert client.get("/api/me/export").status_code == 200
    assert sb.db["profiles"][0]["data_exported_at"] == NOW.isoformat()

    clock["now"] = NOW + timedelta(hours=23, minutes=59)
    resp = client.get("/api/me/export")
    assert resp.status_code == 429
    assert resp.json()["detail"]["code"] == "export_rate_limited"
    assert int(resp.headers["retry-after"]) == 60

    clock["now"] = NOW + timedelta(hours=24, seconds=1)
    assert client.get("/api/me/export").status_code == 200


def test_the_limit_is_per_learner(ctx):
    client, _sb, _clock, who = ctx
    assert client.get("/api/me/export").status_code == 200
    who["user"] = {"id": U2, "role": "user"}
    resp = client.get("/api/me/export")
    assert resp.status_code == 200
    assert U1 not in "\n".join(_unzip(resp).values())


def test_guest_sessions_cannot_export(ctx):
    client, _sb, _clock, who = ctx
    who["user"] = {"id": U1, "role": "user", "is_anonymous": True}
    assert client.get("/api/me/export").status_code == 403


def test_a_table_missing_from_the_database_is_skipped(monkeypatch):
    sb = PrivacyStub(seeded_db(), users())
    real = sb.table

    def table(name):
        if name == "partner_rematch_blocks":
            raise RuntimeError("PGRST205: Could not find the table 'public.partner_rematch_blocks' in the schema cache")
        return real(name)

    monkeypatch.setattr(sb, "table", table)
    areas = export.collect(sb, {"id": U1})
    assert "partner_rematch_blocks" not in areas["community"]
    assert areas["community"]["community_threads"]


def test_nothing_is_stored_by_an_export(ctx):
    client, sb, _clock, _who = ctx
    before = {t: len(rows) for t, rows in sb.db.items()}
    client.get("/api/me/export")
    assert {t: len(rows) for t, rows in sb.db.items()} == before
