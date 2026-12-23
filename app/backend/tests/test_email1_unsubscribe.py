"""EMAIL-1: unsubscribe tokens, one-click route, and notification-email headers."""
from __future__ import annotations

import base64
import json
import logging
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import notifications as notif_api
from app.core import rate_limit
from app.core.config import get_settings
from app.notifications import dispatcher, unsubscribe

SECRET = "x" * 48
UID = "11111111-2222-3333-4444-555555555555"
EMAIL = "learner@example.test"


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("EMAIL_UNSUB_SECRET", SECRET)
    monkeypatch.setenv("PUBLIC_API_URL", "https://api.example.test/")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://app.example.test")
    monkeypatch.delenv("RENDER_EXTERNAL_URL", raising=False)
    monkeypatch.setattr(get_settings(), "LEGAL_NAME", "Asha Rao", raising=False)
    monkeypatch.setattr(get_settings(), "LEGAL_CITY", "Pune", raising=False)
    monkeypatch.setattr(get_settings(), "LEGAL_EMAIL", "hello@example.test", raising=False)
    rate_limit.reset()
    yield
    rate_limit.reset()


# ─── Token ──────────────────────────────────────────────────────────────────


def test_token_round_trips():
    claims = unsubscribe.verify_token(unsubscribe.make_token(UID))
    assert claims["user_id"] == UID and claims["scope"] == "all"


def test_token_never_carries_the_email_address():
    token = unsubscribe.make_token(UID)
    payload = json.loads(base64.urlsafe_b64decode(token.split(".")[0] + "=="))
    assert set(payload) == {"u", "s", "iat"}
    assert "@" not in token and EMAIL not in json.dumps(payload)


@pytest.mark.parametrize(
    "mangle",
    [
        lambda t: t[:-2] + ("AA" if not t.endswith("AA") else "BB"),  # signature edited
        lambda t: base64.urlsafe_b64encode(  # payload swapped to another user
            json.dumps({"u": "someone-else", "s": "all", "iat": 1}).encode()
        ).rstrip(b"=").decode() + "." + t.split(".")[1],
        lambda t: t.replace(".", ""),
        lambda t: "",
        lambda t: "a.b.c",
    ],
)
def test_tampered_or_malformed_token_is_rejected(mangle):
    with pytest.raises(unsubscribe.InvalidToken):
        unsubscribe.verify_token(mangle(unsubscribe.make_token(UID)))


def test_token_signed_with_another_secret_is_rejected(monkeypatch):
    token = unsubscribe.make_token(UID)
    monkeypatch.setenv("EMAIL_UNSUB_SECRET", "y" * 48)
    with pytest.raises(unsubscribe.InvalidToken):
        unsubscribe.verify_token(token)


def test_token_expires_after_180_days():
    issued = 1_800_000_000
    token = unsubscribe.make_token(UID, now=issued)
    assert unsubscribe.verify_token(token, now=issued + 179 * 86400)["user_id"] == UID
    with pytest.raises(unsubscribe.InvalidToken):
        unsubscribe.verify_token(token, now=issued + 181 * 86400)


def test_no_secret_means_no_token(monkeypatch):
    monkeypatch.delenv("EMAIL_UNSUB_SECRET")
    with pytest.raises(RuntimeError):
        unsubscribe.make_token(UID)
    assert unsubscribe.notification_email_extras(UID) is None


# ─── Routes ─────────────────────────────────────────────────────────────────


class _Query:
    def __init__(self, db, table):
        self.db, self.table, self.op, self.payload, self.filters = db, table, None, None, {}

    def update(self, payload):
        self.op, self.payload = "update", payload
        return self

    def upsert(self, payload, on_conflict=None):
        self.op, self.payload = "upsert", payload
        return self

    def eq(self, col, val):
        self.filters[col] = val
        return self

    def execute(self):
        rows = self.db.prefs
        if self.op == "update":
            hit = [r for r in rows if r["user_id"] == self.filters["user_id"]]
            for r in hit:
                r.update(self.payload)
            return SimpleNamespace(data=hit)
        if self.op == "upsert":
            for r in rows:
                if r["user_id"] == self.payload["user_id"]:
                    r.update(self.payload)
                    return SimpleNamespace(data=[r])
            rows.append(dict(self.payload))
            return SimpleNamespace(data=[self.payload])
        raise AssertionError(self.op)


class _FakeSb:
    def __init__(self, prefs, known_users=()):
        self.prefs = prefs
        known = set(known_users)

        def get_user_by_id(uid):
            if uid not in known:
                raise RuntimeError("User not found")
            return SimpleNamespace(user=SimpleNamespace(id=uid, email=EMAIL))

        self.auth = SimpleNamespace(admin=SimpleNamespace(get_user_by_id=get_user_by_id))

    def table(self, name):
        assert name == "notification_preferences"
        return _Query(self, name)


def _client(monkeypatch, sb):
    monkeypatch.setattr(notif_api, "get_supabase_admin", lambda: sb)
    app = FastAPI()
    app.include_router(notif_api.router, prefix="/api")
    return TestClient(app)


def test_one_click_post_turns_email_off_and_is_idempotent(monkeypatch):
    sb = _FakeSb([{"user_id": UID, "email_enabled": True}], known_users=[UID])
    client = _client(monkeypatch, sb)
    token = unsubscribe.make_token(UID)
    for _ in range(2):
        resp = client.post(
            "/api/notifications/unsubscribe",
            params={"t": token},
            data={"List-Unsubscribe": "One-Click"},
        )
        assert resp.status_code == 200
        assert resp.content == b""
    assert sb.prefs == [{"user_id": UID, "email_enabled": False, "updated_at": sb.prefs[0]["updated_at"]}]


def test_one_click_post_creates_the_preference_row_when_missing(monkeypatch):
    sb = _FakeSb([], known_users=[UID])
    resp = _client(monkeypatch, sb).post(
        "/api/notifications/unsubscribe", params={"t": unsubscribe.make_token(UID)}
    )
    assert resp.status_code == 200
    assert sb.prefs[0]["user_id"] == UID and sb.prefs[0]["email_enabled"] is False


def test_one_click_post_for_a_deleted_user_writes_nothing(monkeypatch):
    sb = _FakeSb([], known_users=[])
    resp = _client(monkeypatch, sb).post(
        "/api/notifications/unsubscribe", params={"t": unsubscribe.make_token(UID)}
    )
    assert resp.status_code == 200
    assert sb.prefs == []


def test_tampered_token_gets_400_and_changes_nothing(monkeypatch):
    sb = _FakeSb([{"user_id": UID, "email_enabled": True}], known_users=[UID])
    token = unsubscribe.make_token(UID)
    resp = _client(monkeypatch, sb).post(
        "/api/notifications/unsubscribe", params={"t": token[:-3] + "abc"}
    )
    assert resp.status_code == 400
    assert resp.json()["detail"]["code"] == "invalid_unsubscribe_token"
    assert sb.prefs[0]["email_enabled"] is True


def test_expired_token_gets_400(monkeypatch):
    sb = _FakeSb([{"user_id": UID, "email_enabled": True}], known_users=[UID])
    old = unsubscribe.make_token(UID, now=1_000_000_000)
    resp = _client(monkeypatch, sb).post("/api/notifications/unsubscribe", params={"t": old})
    assert resp.status_code == 400
    assert sb.prefs[0]["email_enabled"] is True


def test_route_without_secret_is_503(monkeypatch):
    sb = _FakeSb([{"user_id": UID, "email_enabled": True}], known_users=[UID])
    token = unsubscribe.make_token(UID)
    monkeypatch.delenv("EMAIL_UNSUB_SECRET")
    resp = _client(monkeypatch, sb).post("/api/notifications/unsubscribe", params={"t": token})
    assert resp.status_code == 503
    assert sb.prefs[0]["email_enabled"] is True


def test_get_redirects_to_the_public_page_and_changes_nothing(monkeypatch):
    sb = _FakeSb([{"user_id": UID, "email_enabled": True}], known_users=[UID])
    token = unsubscribe.make_token(UID)
    resp = _client(monkeypatch, sb).get(
        "/api/notifications/unsubscribe", params={"t": token}, follow_redirects=False
    )
    assert resp.status_code == 303
    assert resp.headers["location"] == f"https://app.example.test/unsubscribe?t={token}"
    assert sb.prefs[0]["email_enabled"] is True


def test_routes_are_rate_limited_per_ip(monkeypatch):
    # True-Client-IP decides; a different X-Forwarded-For each time does not help.
    rate_limit.configure("notifications.unsubscribe", per_minute=2, burst=2)
    try:
        sb = _FakeSb([], known_users=[])
        client = _client(monkeypatch, sb)
        codes = [
            client.post(
                "/api/notifications/unsubscribe",
                params={"t": "bad"},
                headers={"True-Client-IP": "203.0.113.7", "X-Forwarded-For": f"192.0.2.{i}"},
            ).status_code
            for i in range(3)
        ]
        assert codes == [400, 400, 429]
        other = client.post(
            "/api/notifications/unsubscribe",
            params={"t": "bad"},
            headers={"True-Client-IP": "203.0.113.8"},
        )
        assert other.status_code == 400
    finally:
        rate_limit.configure("notifications.unsubscribe", per_minute=120, burst=120)


# ─── Dispatcher ─────────────────────────────────────────────────────────────


class _Resp:
    def raise_for_status(self):
        return None

    def json(self):
        return {"id": "re_1"}


def _capture_resend(monkeypatch):
    sent = []
    monkeypatch.setenv("RESEND_API_KEY", "re_test")
    monkeypatch.setattr(
        dispatcher.httpx, "post", lambda url, **kw: sent.append(kw["json"]) or _Resp()
    )
    return sent


class _DispatchTable:
    def __init__(self, db, name):
        self.db, self.name = db, name

    def __getattr__(self, attr):
        def chain(*a, **k):
            if attr == "update":
                self.db.updates.append((self.name, a[0]))
            return self
        return chain

    def execute(self):
        if self.name == "admin_settings":
            return SimpleNamespace(data=[])
        if self.name == "notification_alerts":
            return SimpleNamespace(data=self.db.alerts)
        if self.name == "notification_preferences":
            return SimpleNamespace(data=[{"user_id": UID, "email_enabled": True}])
        return SimpleNamespace(data=[])


class _DispatchSb:
    def __init__(self):
        self.updates = []
        self.alerts = [
            {
                "id": "a1",
                "user_id": UID,
                "recruitment_id": "rid-1",
                "alert_type": "new_match",
                "priority": 3,
                "email_sent": False,
                "recruitment": {"name": "CGL 2026", "organization": {"name": "SSC"}},
            }
        ]
        self.auth = SimpleNamespace(
            admin=SimpleNamespace(
                get_user_by_id=lambda uid: SimpleNamespace(user=SimpleNamespace(email=EMAIL))
            )
        )

    def table(self, name):
        return _DispatchTable(self, name)


def _sent_updates(sb):
    return [u for name, u in sb.updates if name == "notification_alerts" and u.get("email_sent") is True]


def test_notification_email_carries_footer_and_both_headers(monkeypatch):
    sent = _capture_resend(monkeypatch)
    sb = _DispatchSb()
    out = dispatcher.dispatch_pending_alerts(sb)
    assert out["emailed"] == 1
    (payload,) = sent
    headers = payload["headers"]
    assert headers["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    https_part, mailto_part = headers["List-Unsubscribe"].split(", ")
    assert https_part.startswith("<https://api.example.test/api/notifications/unsubscribe?t=")
    assert mailto_part == "<mailto:hello@example.test?subject=unsubscribe>"
    token = https_part[len("<https://api.example.test/api/notifications/unsubscribe?t="):-1]
    assert unsubscribe.verify_token(token)["user_id"] == UID
    body = payload["text"]
    assert "You're getting this because email alerts are on for your Career Copilot account." in body
    assert "Manage email alerts: https://app.example.test/app/notifications/preferences" in body
    assert f"Unsubscribe from all emails: {https_part[1:-1]}" in body
    assert "Career Copilot · Asha Rao, Pune" in body
    assert EMAIL not in https_part
    assert _sent_updates(sb)


def test_transactional_send_has_no_unsubscribe_header_or_footer(monkeypatch):
    sent = _capture_resend(monkeypatch)
    result = dispatcher._send_email(to=EMAIL, subject="Receipt", body="Paid ₹99.")
    assert result["ok"]
    (payload,) = sent
    assert "headers" not in payload
    assert payload["text"] == "Paid ₹99."


def test_missing_secret_skips_the_notification_email_and_warns(monkeypatch, caplog):
    sent = _capture_resend(monkeypatch)
    monkeypatch.delenv("EMAIL_UNSUB_SECRET")
    sb = _DispatchSb()
    with caplog.at_level(logging.WARNING, logger="career_copilot.notifications.dispatcher"):
        out = dispatcher.dispatch_pending_alerts(sb)
    assert sent == []
    assert out["emailed"] == 0 and out["skipped"] >= 1
    assert not _sent_updates(sb)
    assert any("EMAIL_UNSUB_SECRET" in r.getMessage() for r in caplog.records)


def test_missing_public_api_url_also_skips_the_send(monkeypatch):
    sent = _capture_resend(monkeypatch)
    monkeypatch.delenv("PUBLIC_API_URL")
    out = dispatcher.dispatch_pending_alerts(_DispatchSb())
    assert sent == [] and out["emailed"] == 0


def test_render_external_url_is_the_fallback_api_base(monkeypatch):
    monkeypatch.delenv("PUBLIC_API_URL")
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://ccp-api.onrender.com")
    extras = unsubscribe.notification_email_extras(UID)
    assert extras["url"].startswith("https://ccp-api.onrender.com/api/notifications/unsubscribe?t=")
