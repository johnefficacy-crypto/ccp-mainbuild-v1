"""OBS-1: Sentry is off without a DSN, and what it sends is PII-free."""
from __future__ import annotations

import json

import pytest
import sentry_sdk
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sentry_sdk.transport import Transport

from app.core import observability as obs

PHONE = "+91 98765 43210"
EMAIL = "learner@example.com"
TOKEN = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ1LTEifQ.c2lnbmF0dXJl"
OTP = "482913"
PASSWORD = "hunter2-secret"
USER_ID = "8f9c2a1e-0000-4000-8000-000000000001"


class CaptureTransport(Transport):
    def __init__(self, options=None):
        super().__init__(options)
        self.events: list[dict] = []

    def capture_envelope(self, envelope):
        for item in envelope.items:
            if item.type == "event":
                self.events.append(item.payload.json)


@pytest.fixture
def no_sentry_env(monkeypatch):
    for name in ("SENTRY_DSN", "SENTRY_TRACES_SAMPLE_RATE", "SENTRY_ENVIRONMENT", "SENTRY_RELEASE",
                 "RENDER_GIT_COMMIT", "GIT_COMMIT_SHA"):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def sentry_on(no_sentry_env, monkeypatch):
    """Sentry with a capturing transport; torn down so other tests see no client."""
    monkeypatch.setattr(obs, "_initialized", False)
    transport = CaptureTransport()
    assert obs.init_sentry("https://public@o0.ingest.sentry.io/0", transport=transport, traces_sample_rate=0.0)
    try:
        yield transport
    finally:
        sentry_sdk.get_client().close()
        sentry_sdk.get_global_scope().set_client(None)
        sentry_sdk.get_isolation_scope().set_user(None)
        monkeypatch.setattr(obs, "_initialized", False)


def _event_with_pii() -> dict:
    return {
        "message": f"call {PHONE} or mail {EMAIL} with Bearer {TOKEN}",
        "user": {"id": USER_ID, "email": EMAIL, "phone": PHONE, "ip_address": "203.0.113.9", "username": "asha"},
        "request": {
            "method": "POST",
            "url": f"https://api.example.test/api/auth/verify?phone={PHONE}&otp={OTP}",
            "query_string": f"phone={PHONE}&otp={OTP}",
            "cookies": {"sb-access-token": TOKEN},
            "headers": {
                "Authorization": f"Bearer {TOKEN}",
                "Cookie": f"sb={TOKEN}",
                "X-Forwarded-For": "203.0.113.9",
                "User-Agent": "Mozilla/5.0",
                "Content-Type": "application/json",
            },
            "data": {"phone": PHONE, "otp": OTP, "password": PASSWORD},
        },
        "extra": {
            "payload": {"email": EMAIL, "full_name": "Asha Rao", "dob": "2001-04-05", "nested": [{"api_token": TOKEN}]},
            "date_of_birth": "2001-04-05",
            "client_secret": PASSWORD,
            "attempt_id": "a-1",
        },
        "contexts": {"browser": {"name": "Chrome"}, "custom": {"display_name": "Asha", "count": 3}},
        "breadcrumbs": {
            "values": [
                {
                    "category": "httplib",
                    "message": f"GET profiles?phone=eq.{PHONE}",
                    "data": {"url": f"https://db.example.test/rest/v1/profiles?phone=eq.{PHONE}",
                             "http.query": f"phone=eq.{PHONE}", "method": "GET"},
                }
            ]
        },
        "exception": {
            "values": [
                {
                    "type": "ValueError",
                    "value": f"profile for {EMAIL} not found",
                    "stacktrace": {"frames": [{"function": "f", "vars": {"phone": PHONE, "otp": OTP}}]},
                }
            ]
        },
    }


# ── No DSN: no behaviour change ──────────────────────────────────────────


def test_no_dsn_is_a_noop(no_sentry_env, monkeypatch):
    monkeypatch.setattr(obs, "_initialized", False)
    assert obs.init_sentry() is False
    assert obs.init_sentry("   ") is False
    assert obs.is_enabled() is False
    assert sentry_sdk.get_client().is_active() is False
    obs.set_user_id(USER_ID)  # must not raise or start anything
    assert sentry_sdk.get_client().is_active() is False


# ── Scrubber ─────────────────────────────────────────────────────────────


def test_scrubber_removes_pii_and_keeps_user_id_only():
    out = obs.before_send(_event_with_pii(), {})
    dumped = json.dumps(out)
    for secret in (PHONE, EMAIL, TOKEN, OTP, PASSWORD, "Asha", "2001-04-05", "203.0.113.9", "98765"):
        assert secret not in dumped, secret
    assert out["user"] == {"id": USER_ID}
    req = out["request"]
    assert req["url"] == "https://api.example.test/api/auth/verify"
    assert set(req) == {"method", "url", "headers"}  # no data, cookies or query_string
    assert {k.lower() for k in req["headers"]} == {"user-agent", "content-type"}
    assert out["extra"]["client_secret"] == obs.FILTERED
    assert out["extra"]["date_of_birth"] == obs.FILTERED
    assert out["extra"]["attempt_id"] == "a-1"  # technical data survives
    assert out["contexts"]["browser"] == {"name": "Chrome"}  # platform context untouched
    assert out["contexts"]["custom"] == {"display_name": obs.FILTERED, "count": 3}
    crumb = out["breadcrumbs"]["values"][0]
    assert "http.query" not in crumb["data"]
    assert crumb["data"]["url"] == "https://db.example.test/rest/v1/profiles"
    assert "vars" not in out["exception"]["values"][0]["stacktrace"]["frames"][0]


def test_scrubber_matches_keys_case_insensitively():
    out = obs.scrub_value({"Phone_Number": PHONE, "EMAIL": EMAIL, "OTP_code": OTP, "Name": "x", "ok": 1})
    assert out == {"Phone_Number": obs.FILTERED, "EMAIL": obs.FILTERED, "OTP_code": obs.FILTERED,
                   "Name": obs.FILTERED, "ok": 1}


def test_scrubber_keeps_dates_and_ids_in_messages():
    text = "attempt 3f2c-11 failed at 2026-12-20 10:15 after 1234567 ms"
    assert obs.scrub_value(text) == text


def test_transaction_spans_lose_query_strings():
    out = obs.before_send_transaction(
        {
            "transaction": "/api/study/on-track",
            "user": {"id": USER_ID, "email": EMAIL},
            "request": {"url": f"https://api.example.test/api/x?email={EMAIL}", "data": {"otp": OTP}},
            "spans": [
                {
                    "op": "http.client",
                    "description": "GET https://db.example.test/rest/v1/profiles?phone=eq.%2B919876543210",
                    "data": {"url": "https://db.example.test/rest/v1/profiles",
                             "http.query": "phone=eq.%2B919876543210", "http.method": "GET"},
                }
            ],
        },
        {},
    )
    dumped = json.dumps(out)
    for secret in (EMAIL, OTP, "9876543210", "phone=eq"):
        assert secret not in dumped, secret
    assert out["user"] == {"id": USER_ID}
    assert out["spans"][0]["description"] == "GET https://db.example.test/rest/v1/profiles"
    assert out["spans"][0]["data"] == {"url": "https://db.example.test/rest/v1/profiles", "http.method": "GET"}


def test_user_without_id_is_dropped():
    out = obs.before_send({"user": {"email": EMAIL}}, {})
    assert "user" not in out


def test_expected_4xx_is_dropped_and_5xx_kept():
    def hint(exc):
        return {"exc_info": (type(exc), exc, None)}

    assert obs.before_send({"message": "x"}, hint(HTTPException(status_code=404))) is None
    assert obs.before_send({"message": "x"}, hint(HTTPException(status_code=422))) is None
    assert obs.before_send({"message": "x"}, hint(HTTPException(status_code=503))) is not None
    assert obs.before_send({"message": "x"}, hint(RuntimeError("boom"))) is not None


@pytest.mark.parametrize(
    "raw,expected",
    [("", 0.05), ("0.2", 0.2), ("1", 1.0), ("0", 0.0), ("abc", 0.05), ("1.5", 0.05), ("-1", 0.05), ("nan", 0.05)],
)
def test_traces_sample_rate(no_sentry_env, monkeypatch, raw, expected):
    monkeypatch.setenv("SENTRY_TRACES_SAMPLE_RATE", raw)
    assert obs.traces_sample_rate() == expected


def test_release_prefers_explicit_then_render_sha(no_sentry_env, monkeypatch):
    assert obs.release() is None
    monkeypatch.setenv("RENDER_GIT_COMMIT", "abc123")
    assert obs.release() == "abc123"
    monkeypatch.setenv("SENTRY_RELEASE", "v9")
    assert obs.release() == "v9"


# ── End to end through FastAPI, mocked transport ─────────────────────────


def _app() -> FastAPI:
    # The real catch-all handler from server.py, on a throwaway app so no
    # test route is added to the production router.
    from server import unhandled_exception_handler

    app = FastAPI()
    app.add_exception_handler(Exception, unhandled_exception_handler)

    @app.get("/boom")
    def boom():
        obs.set_user_id(USER_ID)
        raise RuntimeError(f"crash for {EMAIL}")

    @app.get("/missing")
    def missing():
        raise HTTPException(status_code=404, detail="not found")

    return app


def test_route_exception_is_sent_scrubbed(sentry_on):
    client = TestClient(_app(), raise_server_exceptions=False)
    res = client.get(f"/boom?phone={PHONE}", headers={"Authorization": f"Bearer {TOKEN}"})
    assert res.status_code == 500
    assert res.json() == {"detail": "Internal server error"}  # existing response unchanged
    sentry_sdk.flush()
    assert len(sentry_on.events) == 1
    event = sentry_on.events[0]
    assert event["exception"]["values"][-1]["type"] == "RuntimeError"
    assert event["user"] == {"id": USER_ID}
    assert event["environment"] == "production"
    dumped = json.dumps(event)
    for secret in (EMAIL, TOKEN, "98765", "Authorization", "authorization"):
        assert secret not in dumped, secret


def test_404_http_exception_is_not_sent(sentry_on):
    client = TestClient(_app(), raise_server_exceptions=False)
    assert client.get("/missing").status_code == 404
    sentry_sdk.flush()
    assert sentry_on.events == []


def test_server_calls_init_sentry():
    import inspect

    import server

    assert "init_sentry()" in inspect.getsource(server)
