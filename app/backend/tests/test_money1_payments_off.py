"""MONEY-1 — every learner payment entry point is refused while PAYMENTS_ENABLED is off.

With the flag off each paid endpoint answers 503 ``payments_disabled`` before
it touches Razorpay or the database; free paths (free marketplace enrolment,
free mentor sessions) and the Razorpay webhook keep working; the notes cap is
not enforced. With the flag on, the existing suites (marketplace checkout,
mentor-booking hardening) cover behaviour unchanged from main.
"""
from __future__ import annotations

import hashlib
import hmac
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.auth import get_current_user, get_current_user_required_permanent
from app.core.config import get_settings
from app.payments import razorpay_client
from tests.persona_questions._stub import SBStub

USER = {"id": "user-1", "email": "u@example.com", "name": "U", "role": "user", "is_anonymous": False, "permissions": []}

DISABLED = {"detail": {"code": "payments_disabled", "message": "Payments are not available yet."}}


class _Boom:
    """Stands in for Razorpay and Supabase: any use fails the test."""

    def __init__(self, label: str):
        self.label = label

    def __call__(self, *args, **kwargs):
        raise AssertionError(f"{self.label} must not be called while payments are off")

    def __getattr__(self, name):
        raise AssertionError(f"{self.label}.{name} must not be touched while payments are off")


@pytest.fixture
def no_razorpay(monkeypatch):
    for name in ("get_client", "create_order", "verify_signature", "refund"):
        monkeypatch.setattr(razorpay_client, name, _Boom(f"razorpay_client.{name}"))
    yield


def _app(*routers, prefix="/api"):
    app = FastAPI()
    for r in routers:
        app.include_router(r, prefix=prefix)
    app.dependency_overrides[get_current_user] = lambda: USER
    app.dependency_overrides[get_current_user_required_permanent] = lambda: USER
    return TestClient(app)


# ─── flag parsing ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "raw,expected",
    [(None, False), ("", False), ("false", False), ("1", False), ("yes", False), ("true ", False), ("true", True), ("TRUE", True), ("True", True)],
)
def test_flag_true_only_for_exact_true(raw, expected):
    # Settings reads the env at import time, so check it in a fresh interpreter
    # rather than reloading the module under the rest of the suite.
    import os
    import subprocess
    import sys

    env = {k: v for k, v in os.environ.items() if k != "PAYMENTS_ENABLED"}
    if raw is not None:
        env["PAYMENTS_ENABLED"] = raw
    out = subprocess.run(
        [sys.executable, "-c", "from app.core.config import Settings; print(Settings().PAYMENTS_ENABLED)"],
        env=env,
        cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        capture_output=True,
        text=True,
        check=True,
    )
    assert out.stdout.strip() == str(expected)


# ─── subscriptions: /api/payments/order + /verify ────────────────────────────


# PLAN-GATE-1 moved plan order/verify from PAYMENTS_ENABLED to
# SUBSCRIPTIONS_ENABLED: with that flag off they answer 503
# ``subscriptions_disabled`` whatever PAYMENTS_ENABLED says.
SUBSCRIPTIONS_DISABLED = {
    "detail": {"code": "subscriptions_disabled", "message": "Subscriptions are not available yet."}
}


@pytest.mark.usefixtures("payments_off", "subscriptions_off", "no_razorpay")
@pytest.mark.parametrize(
    "path,body",
    [
        ("/api/payments/order", {"plan_id": "pro"}),
        ("/api/payments/verify", {"razorpay_order_id": "o", "razorpay_payment_id": "p", "razorpay_signature": "s"}),
    ],
)
def test_subscription_endpoints_refused(monkeypatch, path, body):
    from app.api import payments

    monkeypatch.setattr(payments, "get_supabase_admin", _Boom("get_supabase_admin"))
    monkeypatch.setattr(payments, "_rzp_client", _Boom("_rzp_client"))
    res = _app(payments.router).post(path, json=body)
    assert res.status_code == 503
    assert res.json() == SUBSCRIPTIONS_DISABLED


def _signed(secret: str, payload: dict) -> tuple[bytes, str]:
    raw = json.dumps(payload).encode()
    return raw, hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()


@pytest.mark.usefixtures("payments_off")
def test_webhook_still_verifies_signature_with_flag_off(monkeypatch):
    from app.api import payments

    monkeypatch.setattr(get_settings(), "RAZORPAY_WEBHOOK_SECRET", "whsec")
    monkeypatch.setattr(payments, "get_supabase_admin", lambda: SBStub())
    c = _app(payments.router)
    payload = {"event": "payment.captured", "payload": {"payment": {"entity": {"id": "pay_1", "order_id": "order_x"}}}}

    raw, sig = _signed("whsec", payload)
    ok = c.post("/api/payments/webhook", content=raw, headers={"X-Razorpay-Signature": sig, "Content-Type": "application/json"})
    assert ok.status_code == 200
    assert ok.json() == {"ok": True, "event": "payment.captured"}

    bad = c.post("/api/payments/webhook", content=raw, headers={"X-Razorpay-Signature": "forged", "Content-Type": "application/json"})
    assert bad.status_code == 400


# ─── marketplace: /resources/{id}/order + /verify ─────────────────────────────


@pytest.mark.usefixtures("payments_off", "no_razorpay")
def test_marketplace_paid_order_refused_before_any_order_write():
    from tests.marketplace._helpers import MktSBStub, client, seed_course

    sb = MktSBStub()
    sb.db["profiles"] = [{"id": USER["id"], "full_name": "U"}]
    seed_course(sb, id="c1", price_inr=1500)
    res = client(sb, user=USER).post("/api/marketplace/resources/c1/order", json={"idempotency_key": "k1"})
    assert res.status_code == 503
    assert res.json() == DISABLED
    assert sb.db.get("marketplace_orders", []) == []
    assert sb.db.get("enrollments", []) == []


@pytest.mark.usefixtures("payments_off", "no_razorpay")
def test_marketplace_free_enrolment_still_works():
    from tests.marketplace._helpers import MktSBStub, client, seed_course

    sb = MktSBStub()
    sb.db["profiles"] = [{"id": USER["id"], "full_name": "U"}]
    seed_course(sb, id="free1", price_inr=0)
    res = client(sb, user=USER).post("/api/marketplace/resources/free1/order", json={})
    assert res.status_code == 200
    assert res.json()["free"] is True
    assert res.json()["enrollment"]["status"] == "active"


@pytest.mark.usefixtures("payments_off", "no_razorpay")
def test_marketplace_verify_refused(monkeypatch):
    from app.api import marketplace

    monkeypatch.setattr(marketplace, "get_supabase_admin", _Boom("get_supabase_admin"))
    res = _app(marketplace.router).post(
        "/api/marketplace/resources/c1/verify",
        json={"razorpay_order_id": "o", "razorpay_payment_id": "p", "razorpay_signature": "s"},
    )
    assert res.status_code == 503
    assert res.json() == DISABLED


# ─── accountability mentors: /mentors/order + /mentors/book ──────────────────


@pytest.mark.usefixtures("payments_off", "no_razorpay")
@pytest.mark.parametrize(
    "path,body",
    [
        ("/api/accountability/mentors/order", {"mentor_id": "rohan-iyer", "duration_minutes": 60}),
        (
            "/api/accountability/mentors/book",
            {"mentor_id": "rohan-iyer", "duration_minutes": 60, "razorpay_order_id": "o", "razorpay_payment_id": "p", "razorpay_signature": "s"},
        ),
    ],
)
def test_accountability_mentor_payment_refused(monkeypatch, path, body):
    from app.api import accountability

    monkeypatch.setattr(accountability, "get_supabase_admin", _Boom("get_supabase_admin"))
    res = _app(accountability.router).post(path, json=body)
    assert res.status_code == 503
    assert res.json() == DISABLED


# ─── community mentor sessions: /community/mentor-sessions/{id}/book ─────────


def _community(sb, monkeypatch):
    from app.api import community_runtime

    monkeypatch.setattr(community_runtime, "get_supabase_admin", lambda: sb)
    return _app(community_runtime.router)


@pytest.mark.usefixtures("payments_off", "no_razorpay")
def test_paid_community_session_refused_without_pending_payment_row(monkeypatch):
    sb = SBStub()
    sb.db["courses"] = [{"id": "s-paid", "instructor_id": "m1", "title": "Paid", "price_inr": 499, "status": "published"}]
    res = _community(sb, monkeypatch).post("/api/community/mentor-sessions/s-paid/book", json={})
    assert res.status_code == 503
    assert res.json() == DISABLED
    assert sb.db.get("mentor_bookings", []) == []


@pytest.mark.usefixtures("payments_off", "no_razorpay")
def test_free_community_session_books_confirmed(monkeypatch):
    sb = SBStub()
    sb.db["courses"] = [{"id": "s-free", "instructor_id": "m1", "title": "Free", "price_inr": 0, "status": "published"}]
    res = _community(sb, monkeypatch).post("/api/community/mentor-sessions/s-free/book", json={})
    assert res.status_code == 200
    assert res.json()["status"] == "confirmed"
    rows = sb.db.get("mentor_bookings", [])
    assert [r["status"] for r in rows] == ["confirmed"]


@pytest.mark.usefixtures("payments_on")
def test_paid_community_session_with_flag_on_is_pending_payment_as_on_main(monkeypatch):
    sb = SBStub()
    sb.db["courses"] = [{"id": "s-paid", "instructor_id": "m1", "title": "Paid", "price_inr": 499, "status": "published"}]
    res = _community(sb, monkeypatch).post("/api/community/mentor-sessions/s-paid/book", json={})
    assert res.status_code == 200
    assert res.json()["status"] == "pending_payment"


# ─── notes cap ───────────────────────────────────────────────────────────────


def _notes(sb, monkeypatch):
    from app.api import notes

    monkeypatch.setattr(notes, "get_supabase_admin", lambda: sb)
    return _app(notes.router)


def _seed_notes(sb, n):
    sb.db["personal_notes"] = [
        {"id": f"00000000-0000-0000-0000-{i:012d}", "user_id": USER["id"], "title": f"n{i}", "is_archived": False}
        for i in range(n)
    ]


@pytest.mark.usefixtures("payments_off")
def test_notes_cap_not_enforced_with_flag_off(monkeypatch):
    from app.api.notes import NOTES_FREE_LIMIT

    sb = SBStub()
    _seed_notes(sb, NOTES_FREE_LIMIT)
    c = _notes(sb, monkeypatch)
    listed = c.get("/api/notes").json()
    assert listed["cap_enforced"] is False
    assert listed["free_limit"] == NOTES_FREE_LIMIT  # existing fields kept
    res = c.post("/api/notes", json={"title": "26th"})
    assert res.status_code == 200


@pytest.mark.usefixtures("payments_on", "subscriptions_on")
def test_notes_are_unlimited_with_flags_on(monkeypatch):
    # PLAN-GATE-1: notes are free and unlimited on every plan; the cap is gone.
    from app.api.notes import NOTES_FREE_LIMIT

    sb = SBStub()
    _seed_notes(sb, NOTES_FREE_LIMIT)
    c = _notes(sb, monkeypatch)
    assert c.get("/api/notes").json()["cap_enforced"] is False
    res = c.post("/api/notes", json={"title": "26th"})
    assert res.status_code == 200
