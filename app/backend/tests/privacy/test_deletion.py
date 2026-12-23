"""PRIV-1 — delete my account: request, cancel, erase."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import community_runtime
from app.api import privacy as privacy_api
from app.core.auth import get_current_user
from app.privacy import deletion
from app.privacy.user_data_registry import (
    ANONYMISE,
    DELETE,
    DELETED_USER_LABEL,
    NOT_PERSONAL,
    REGISTRY,
    _walk,
)
from tests.privacy._seed import U1, U2, PrivacyStub, seeded_db, users

NOW = datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc)
DUE = NOW + timedelta(days=7)
TOKEN = "tok-u1"


@pytest.fixture()
def ctx(monkeypatch):
    sb = PrivacyStub(seeded_db(), users())
    monkeypatch.setattr(privacy_api, "get_supabase_admin", lambda: sb)
    monkeypatch.setattr(deletion, "_pro", lambda _uid: {"active_pro": False, "pro_period_end": None})
    clock = {"now": NOW}
    monkeypatch.setattr(privacy_api, "_now", lambda: clock["now"])
    app = FastAPI()
    app.include_router(privacy_api.router, prefix="/api")
    who = {"user": {"id": U1, "role": "user"}}
    app.dependency_overrides[get_current_user] = lambda: who["user"]
    client = TestClient(app, headers={"Authorization": f"Bearer {TOKEN}"})
    return client, sb, clock, who


def _profile(sb, uid):
    return next((p for p in sb.db["profiles"] if p["id"] == uid), None)


def _log(sb):
    return sb.db.get("account_deletion_log", [])


# ── request ────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("typed", ["", "delete", "DELETE MY ACCOUNT", "yes"])
def test_request_needs_the_typed_confirmation(ctx, typed):
    client, sb, _clock, _who = ctx
    resp = client.post("/api/me/delete", json={"confirm": typed})
    assert resp.status_code == 400
    assert resp.json()["detail"]["code"] == "confirmation_required"
    assert _log(sb) == [] and sb.auth.admin.calls == []


def test_request_bans_signs_out_everywhere_and_sets_the_date(ctx):
    client, sb, _clock, _who = ctx
    resp = client.post("/api/me/delete", json={"confirm": "DELETE"})
    assert resp.status_code == 200
    assert resp.json()["scheduled"] is True
    assert resp.json()["scheduled_for"] == DUE.isoformat()
    assert resp.json()["grace_days"] == 7

    assert _profile(sb, U1)["deletion_scheduled_at"] == DUE.isoformat()
    admin = sb.auth.admin
    assert admin.users[U1]["banned"] is True
    assert admin.users[U1]["app_metadata"]["deletion_scheduled_at"] == DUE.isoformat()
    assert ("update_user_by_id", U1, {"ban_duration": "876000h",
                                      "app_metadata": {"deletion_scheduled_at": DUE.isoformat()}}) in admin.calls
    assert ("sign_out", TOKEN, "global") in admin.calls

    (row,) = _log(sb)
    assert row["user_id"] == U1 and row["scheduled_for"] == DUE.isoformat()
    # Audit row: id, timestamps, counts — no personal data.
    assert set(row) <= {"id", "user_id", "requested_at", "scheduled_for", "counts",
                        "reauth_until", "cancelled_at", "erased_at", "last_attempt_at"}
    # Nothing is removed during the grace period.
    assert any(r["author_id"] == U1 for r in sb.db["community_threads"])
    assert any(r["user_id"] == U1 for r in sb.db["study_plans"])
    # The other learner is untouched.
    assert "banned" not in admin.users[U2]


def test_request_is_idempotent(ctx):
    client, sb, clock, _who = ctx
    client.post("/api/me/delete", json={"confirm": "DELETE"})
    clock["now"] = NOW + timedelta(days=2)
    resp = client.post("/api/me/delete", json={"confirm": "DELETE"})
    assert resp.status_code == 200
    assert resp.json()["scheduled_for"] == DUE.isoformat()
    assert len(_log(sb)) == 1


def test_request_is_undone_when_the_account_cannot_be_disabled(ctx):
    client, sb, _clock, _who = ctx
    sb.auth.admin.fail.add("update_user_by_id")
    resp = client.post("/api/me/delete", json={"confirm": "DELETE"})
    assert resp.status_code == 503
    assert _profile(sb, U1).get("deletion_scheduled_at") is None
    assert deletion.open_request(sb, U1) is None


@pytest.mark.parametrize("user", [
    {"id": U1, "role": "admin"},
    {"id": U1, "role": "super_admin"},
])
def test_staff_accounts_are_refused(ctx, user):
    client, sb, _clock, who = ctx
    who["user"] = user
    resp = client.post("/api/me/delete", json={"confirm": "DELETE"})
    assert resp.status_code == 409 and resp.json()["detail"]["code"] == "staff_account"
    assert _log(sb) == []


def test_instructors_and_mentors_are_refused(ctx):
    client, sb, _clock, _who = ctx
    _profile(sb, U1)["is_mentor"] = True
    assert client.post("/api/me/delete", json={"confirm": "DELETE"}).status_code == 409


def test_status_reports_active_pro(ctx, monkeypatch):
    client, _sb, _clock, _who = ctx
    assert client.get("/api/me/delete").json() == {
        "scheduled": False, "requested_at": None, "scheduled_for": None, "grace_days": 7,
        "active_pro": False, "pro_period_end": None,
    }
    monkeypatch.setattr(deletion, "_pro", lambda _uid: {"active_pro": True, "pro_period_end": "2027-01-30T00:00:00+00:00"})
    body = client.get("/api/me/delete").json()
    assert body["active_pro"] is True and body["pro_period_end"] == "2027-01-30T00:00:00+00:00"


def test_a_free_trial_is_not_paid_pro(monkeypatch):
    from app.payments import entitlement

    monkeypatch.setattr(entitlement, "get_entitlement", lambda _uid: {"tier": "pro", "plan_code": "pro_monthly", "period_end": "x", "is_trial": True})
    assert deletion._pro(U1)["active_pro"] is False
    monkeypatch.setattr(entitlement, "get_entitlement", lambda _uid: {"tier": "pro", "plan_code": "pro_monthly", "period_end": "x", "is_trial": False})
    assert deletion._pro(U1) == {"active_pro": True, "pro_period_end": "x"}
    monkeypatch.setattr(entitlement, "get_entitlement", lambda _uid: {"tier": "free", "plan_code": None, "period_end": None})
    assert deletion._pro(U1) == {"active_pro": False, "pro_period_end": None}


# ── cancel ─────────────────────────────────────────────────────────────────

def test_cancel_within_seven_days_restores_and_unbans(ctx):
    client, sb, clock, _who = ctx
    before = {t: list(map(dict, rows)) for t, rows in sb.db.items() if t not in ("profiles", "account_deletion_log", "product_events")}
    events_before = len(sb.db.get("product_events", []))
    client.post("/api/me/delete", json={"confirm": "DELETE"})
    clock["now"] = NOW + timedelta(days=6, hours=23)
    resp = client.post("/api/me/delete/cancel")
    assert resp.status_code == 200 and resp.json()["scheduled"] is False

    assert _profile(sb, U1)["deletion_scheduled_at"] is None
    assert sb.auth.admin.users[U1]["banned"] is False
    assert "deletion_scheduled_at" not in sb.auth.admin.users[U1]["app_metadata"]
    (row,) = _log(sb)
    assert row["cancelled_at"] == clock["now"].isoformat() and row.get("erased_at") is None
    # Fully restored: every row is exactly as it was.
    assert {t: rows for t, rows in sb.db.items() if t in before} == before
    # ANALYTICS-1: the request itself is the one new row (an event, no content).
    new_events = sb.db.get("product_events", [])[events_before:]
    assert [(e["event"], e["user_id"], e["props"]) for e in new_events] == [("account_deletion_requested", U1, {})]

    # A cancelled request is never erased.
    assert deletion.erase_due_accounts(sb, NOW + timedelta(days=30))["due"] == 0
    assert _profile(sb, U1) is not None


def test_cancel_without_a_request_is_refused(ctx):
    client, _sb, _clock, _who = ctx
    resp = client.post("/api/me/delete/cancel")
    assert resp.status_code == 409 and resp.json()["detail"]["code"] == "nothing_to_cancel"


def test_a_new_request_can_follow_a_cancel(ctx):
    client, sb, clock, _who = ctx
    client.post("/api/me/delete", json={"confirm": "DELETE"})
    client.post("/api/me/delete/cancel")
    clock["now"] = NOW + timedelta(days=1)
    resp = client.post("/api/me/delete", json={"confirm": "DELETE"})
    assert resp.json()["scheduled_for"] == (NOW + timedelta(days=8)).isoformat()
    assert len(_log(sb)) == 2


# ── signing in to cancel ───────────────────────────────────────────────────

def test_reauth_opens_a_short_window_only_for_a_pending_deletion(ctx):
    client, sb, clock, _who = ctx
    admin = sb.auth.admin
    # No pending deletion: same answer, nothing changes.
    assert client.post("/api/account/deletion/reauth", json={"phone": "+91 90000 00001"}).json() == {"ok": True}
    assert admin.calls == []

    client.post("/api/me/delete", json={"confirm": "DELETE"})
    assert admin.users[U1]["banned"] is True
    # Somebody else's number: same answer, nothing changes.
    assert client.post("/api/account/deletion/reauth", json={"phone": "+919000000002"}).json() == {"ok": True}
    assert admin.users[U1]["banned"] is True

    clock["now"] = NOW + timedelta(days=1)
    assert client.post("/api/account/deletion/reauth", json={"phone": "+91 90000 00001"}).json() == {"ok": True}
    assert admin.users[U1]["banned"] is False
    # Still marked: the API gate keeps the account disabled.
    assert admin.users[U1]["app_metadata"]["deletion_scheduled_at"] == DUE.isoformat()
    assert _log(sb)[0]["reauth_until"] == (clock["now"] + timedelta(minutes=15)).isoformat()

    # Unused window: the job bans again.
    assert deletion.relock_lapsed_windows(sb, clock["now"] + timedelta(minutes=14)) == {"relocked": 0}
    assert deletion.relock_lapsed_windows(sb, clock["now"] + timedelta(minutes=16)) == {"relocked": 1}
    assert admin.users[U1]["banned"] is True and _log(sb)[0]["reauth_until"] is None


def test_reauth_matches_email_too(ctx):
    client, sb, _clock, who = ctx
    who["user"] = {"id": U2, "role": "user"}
    client.post("/api/me/delete", json={"confirm": "DELETE"})
    client.post("/api/account/deletion/reauth", json={"email": "U2@Example.test "})
    assert sb.auth.admin.users[U2]["banned"] is False


def test_keeping_the_deletion_bans_again(ctx):
    client, sb, _clock, _who = ctx
    client.post("/api/me/delete", json={"confirm": "DELETE"})
    client.post("/api/account/deletion/reauth", json={"phone": "919000000001"})
    assert client.post("/api/me/delete/relock").json() == {"ok": True}
    assert sb.auth.admin.users[U1]["banned"] is True
    assert _log(sb)[0]["reauth_until"] is None
    assert deletion.open_request(sb, U1) is not None


# ── erasure ────────────────────────────────────────────────────────────────

def _request(client):
    assert client.post("/api/me/delete", json={"confirm": "DELETE"}).status_code == 200


def test_erasure_runs_only_after_seven_days(ctx):
    client, sb, _clock, _who = ctx
    _request(client)
    result = deletion.erase_due_accounts(sb, DUE - timedelta(seconds=1))
    assert result["due"] == 0 and result["erased"] == 0
    assert _profile(sb, U1) is not None and U1 in sb.auth.admin.users
    assert _log(sb)[0].get("last_attempt_at") is None

    result = deletion.erase_due_accounts(sb, DUE)
    assert result["due"] == 1 and result["erased"] == 1 and result["failed"] == 0
    assert _profile(sb, U1) is None


def test_erasure_deletes_own_rows_anonymises_kept_rows_and_deletes_the_auth_user(ctx):
    client, sb, _clock, _who = ctx
    u2_before = {
        t: [dict(r) for r in rows if U2 in r.values() or str(r.get("id", "")).endswith("u2")]
        for t, rows in sb.db.items()
    }
    _request(client)
    deletion.erase_due_accounts(sb, DUE)

    for entry in REGISTRY:
        rows = sb.db.get(entry.table, [])
        if entry.policy == NOT_PERSONAL:
            continue
        for column in entry.columns:
            assert not [r for r in rows if r.get(column) == U1], f"{entry.table}.{column} still links the learner"
        mine = [r for r in rows if str(r.get("id", "")).endswith("-u1")]
        if entry.policy == DELETE:
            assert mine == [], f"{entry.table} rows were not deleted"
            # Writing history is erased by the database routine; its child
            # tables are proven in test_priv_1_migration_integration.py.
            for child in ([] if entry.erase_via else _walk(entry.children)):
                left = [r for r in sb.db.get(child.table, []) if str(r.get("id", "")).endswith("-u1")]
                assert left == [], f"{child.table} rows were not deleted"
        if entry.policy == ANONYMISE:
            assert len(mine) == len(entry.columns), f"{entry.table} rows should be kept"
            for row in mine:
                assert row["payload"] == f"{entry.table}:u1"  # content stays
                for column, value in entry.scrub:
                    assert row[column] == value

    # Profile fields — name, phone, email — are gone with the row.
    assert _profile(sb, U1) is None
    # Stored files of handwritten answers are removed.
    assert sb.removed_files and all("u1" in path for path in sb.removed_files)
    # English-writing history goes through the database routine.
    assert sb.rpc_calls == [("privacy_erase_writing_history", {"p_user": U1})]
    # Auth user deleted through the admin API.
    assert ("delete_user", U1) in sb.auth.admin.calls and U1 not in sb.auth.admin.users

    # The other learner lost nothing.
    assert U2 in sb.auth.admin.users
    for table, before in u2_before.items():
        now_rows = [r for r in sb.db.get(table, []) if U2 in r.values() or str(r.get("id", "")).endswith("u2")]
        assert now_rows == before, table

    (row,) = _log(sb)
    assert row["erased_at"] == DUE.isoformat()
    counts = row["counts"]
    assert counts["auth_user"] == 1 and counts["profiles"] == 1
    assert counts["community_threads"] == 1 and counts["payment_history"] == 1
    assert counts["accountability_pairs"] == 2
    assert all(isinstance(v, int) for v in counts.values())
    assert "example.test" not in str(row) and "Name u1" not in str(row) and "+91" not in str(row)


def test_erased_authors_show_as_deleted_user(ctx):
    client, sb, _clock, _who = ctx
    _request(client)
    deletion.erase_due_accounts(sb, DUE)
    thread = next(r for r in sb.db["community_threads"] if r["id"].endswith("-u1"))
    assert thread["author_id"] is None
    assert community_runtime._profile_name(None, thread.get("author_id") or DELETED_USER_LABEL) == "Deleted user"
    assert DELETED_USER_LABEL == "Deleted user"


def test_erasure_is_idempotent(ctx):
    client, sb, _clock, _who = ctx
    _request(client)
    deletion.erase_due_accounts(sb, DUE)
    snapshot = {t: [dict(r) for r in rows] for t, rows in sb.db.items()}

    # The job has nothing left to do…
    assert deletion.erase_due_accounts(sb, DUE + timedelta(days=1))["due"] == 0
    # …and erasing the same account again changes nothing and counts zero.
    counts = deletion.erase_account(sb, U1)
    assert sum(counts.values()) == 0
    assert {t: rows for t, rows in sb.db.items()} == snapshot


def test_a_failed_run_is_retried_and_can_no_longer_be_cancelled(ctx):
    client, sb, clock, _who = ctx
    _request(client)
    sb.auth.admin.fail.add("delete_user")
    result = deletion.erase_due_accounts(sb, DUE)
    assert result == {"due": 1, "erased": 0, "failed": 1, "relocked": 0}
    (row,) = _log(sb)
    assert row.get("erased_at") is None and row["last_attempt_at"] == DUE.isoformat()
    # The profile row is already gone; the log still drives the retry.
    assert _profile(sb, U1) is None

    clock["now"] = DUE + timedelta(hours=1)
    assert client.post("/api/me/delete/cancel").json()["detail"]["code"] == "erasure_started"

    sb.auth.admin.fail.clear()
    result = deletion.erase_due_accounts(sb, DUE + timedelta(days=1))
    assert result["erased"] == 1 and U1 not in sb.auth.admin.users
    assert _log(sb)[0]["erased_at"] == (DUE + timedelta(days=1)).isoformat()


def test_a_table_missing_from_the_database_does_not_stop_the_erasure(ctx, monkeypatch):
    client, sb, _clock, _who = ctx
    _request(client)
    real = sb.table

    def table(name):
        if name == "subject_mastery_snapshots":
            raise RuntimeError("PGRST205: Could not find the table 'public.subject_mastery_snapshots'")
        return real(name)

    monkeypatch.setattr(sb, "table", table)
    assert deletion.erase_due_accounts(sb, DUE)["erased"] == 1
    assert "subject_mastery_snapshots" not in _log(sb)[0]["counts"]


def test_an_unexpected_error_stops_that_account_and_nothing_after_it(ctx, monkeypatch):
    client, sb, _clock, _who = ctx
    _request(client)
    real = sb.table

    def table(name):
        if name == "study_tasks":
            raise RuntimeError("connection reset")
        return real(name)

    monkeypatch.setattr(sb, "table", table)
    assert deletion.erase_due_accounts(sb, DUE)["failed"] == 1
    assert _profile(sb, U1) is not None and U1 in sb.auth.admin.users


def test_scheduler_registers_the_daily_job():
    from app.notifications import scheduler

    assert "privacy:erase_due_accounts" in scheduler.JOBS
    assert "privacy:relock" in scheduler.JOBS
