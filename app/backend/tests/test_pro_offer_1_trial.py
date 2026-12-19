"""PRO-OFFER-1 — the 1-month free Pro trial.

Eligibility, the start endpoint, entitlement during and after the trial,
buying and refunding mid-trial, the trial reminder, and phone privacy. The
stub's ``start_pro_trial`` mirrors migration 351 (a lock stands in for the
transaction); the SQL itself is proven in
``test_pro_offer_1_migration_integration.py``.
"""
from __future__ import annotations

import json
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.auth import get_current_user, get_current_user_required_permanent
from app.core.config import get_settings
from app.payments import entitlement, trial
from tests.persona_questions._stub import SBStub, _RpcCall

UTC = timezone.utc
UID = "11111111-1111-1111-1111-111111111111"
OTHER = "22222222-2222-2222-2222-222222222222"
PLAN_M = "aaaaaaaa-0000-0000-0000-000000000001"
PLAN_Y = "aaaaaaaa-0000-0000-0000-000000000002"
PHONE = "919876543210"  # as Supabase auth stores it: digits, no "+"
PEPPER = "test-pepper-0123456789abcdef"


def _user(uid=UID, *, phone=PHONE, anonymous=False):
    return {"id": uid, "email": None if phone else "g@example.com", "name": "Asha Rao", "phone": phone,
            "role": "user", "is_anonymous": anonymous, "permissions": []}


class Stub(SBStub):
    def __init__(self, db=None):
        super().__init__(db)
        self._lock = threading.Lock()
        self._seq = 0

    def rpc(self, name, params=None):
        params = params or {}
        if name == "next_receipt_no":
            with self._lock:
                self._seq += 1
                return _RpcCall(f"CCP-RCPT-2026-{self._seq:06d}")
        if name == "start_pro_trial":
            with self._lock:
                return _RpcCall([self._start_trial(params)])
        return super().rpc(name, params)

    def _start_trial(self, p):
        uid, digest, now = p["p_user_id"], p.get("p_phone_hash"), datetime.now(UTC)
        none = {"period_start": None, "period_end": None}
        subs = [r for r in self.db["user_subscriptions"] if r["user_id"] == uid]
        mine = next((r for r in subs if r.get("is_trial")), None)
        if mine:
            live = entitlement.parse_ts(mine["current_period_end"]) > now
            return {"outcome": "existing" if live else "used",
                    "period_start": mine["current_period_start"], "period_end": mine["current_period_end"]}
        if any(not r.get("is_trial") and r.get("status") not in ("created", "failed") for r in subs):
            return {"outcome": "paid_before", **none}
        plan = next((r for r in self.db["subscription_plans"] if r["plan_code"] == "pro_monthly"), None)
        if not plan:
            return {"outcome": "no_plan", **none}
        if digest:
            claims = self.db.setdefault("trial_claims", [])
            claim = next((c for c in claims if c["phone_hash"] == digest), None)
            if claim is None:
                claim = {"phone_hash": digest, "user_id": uid, "claimed_at": now.isoformat()}
                claims.append(claim)
            if claim["user_id"] != uid:
                return {"outcome": "phone_used", **none}
        end = now + timedelta(days=p.get("p_days", 30))
        self.db["user_subscriptions"].append({
            "id": str(uuid.uuid4()), "user_id": uid, "plan_id": plan["id"], "status": "active", "is_trial": True,
            "amount_paid_inr": 0, "currency": "INR",
            "current_period_start": now.isoformat(), "current_period_end": end.isoformat()})
        return {"outcome": "started", "period_start": now.isoformat(), "period_end": end.isoformat()}


@pytest.fixture
def sb(monkeypatch, subscriptions_on):
    stub = Stub({
        "subscription_plans": [
            {"id": PLAN_M, "plan_code": "pro_monthly", "name": "Pro", "price_inr": 29900, "interval": "monthly", "is_active": True},
            {"id": PLAN_Y, "plan_code": "pro_annual", "name": "Pro", "price_inr": 300000, "interval": "annual", "is_active": True},
        ],
        "user_subscriptions": [], "payment_history": [], "trial_claims": [], "notification_alerts": [],
        "plan_usage": [], "profiles": [{"id": UID, "full_name": "Asha Rao"}],
    })
    import app.api.payments as payments
    from app.payments import plan_limits

    for mod in (entitlement, plan_limits, payments, trial):
        monkeypatch.setattr(mod, "get_supabase_admin", lambda: stub)
    monkeypatch.setattr(get_settings(), "TRIAL_PHONE_PEPPER", PEPPER)
    return stub


def _client(user=None):
    from app.api import payments

    user = user or _user()
    app = FastAPI()
    app.include_router(payments.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_current_user_required_permanent] = lambda: user
    return TestClient(app)


def _eligibility(user=None):
    res = _client(user).get("/api/subscriptions/trial")
    assert res.status_code == 200, res.text
    return res.json()


def _start(user=None):
    return _client(user).post("/api/subscriptions/trial/start")


def _trial_row(sb, uid=UID):
    rows = [r for r in sb.db["user_subscriptions"] if r["user_id"] == uid and r.get("is_trial")]
    assert len(rows) == 1
    return rows[0]


def _end(row):
    return entitlement.parse_ts(row["current_period_end"])


def _expire_trial(sb, uid=UID):
    row = _trial_row(sb, uid)
    row["current_period_start"] = (datetime.now(UTC) - timedelta(days=31)).isoformat()
    row["current_period_end"] = (datetime.now(UTC) - timedelta(days=1)).isoformat()
    entitlement.invalidate()
    return row


# ─── eligibility and start ────────────────────────────────────────────────────


def test_new_account_is_eligible_and_starts_a_30_day_trial_with_no_payment(sb):
    assert _eligibility() == {"eligible": True, "reason": None}
    res = _start()
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["started"] is True and body["is_trial"] is True and body["active"] is True
    row = _trial_row(sb)
    assert row["status"] == "active" and row["plan_id"] == PLAN_M and row["amount_paid_inr"] == 0
    assert not row.get("razorpay_order_id") and not row.get("razorpay_payment_id")
    assert timedelta(days=29, hours=23) < _end(row) - datetime.now(UTC) <= timedelta(days=30)
    assert sb.db["payment_history"] == []  # no payment row, no receipt
    assert _eligibility() == {"eligible": False, "reason": "used"}


def test_second_start_is_idempotent_and_returns_the_same_period(sb):
    first = _start().json()
    again = _start()
    assert again.status_code == 200
    assert again.json()["started"] is False
    assert again.json()["period_end"] == first["period_end"]
    assert len([r for r in sb.db["user_subscriptions"] if r.get("is_trial")]) == 1


def test_no_new_trial_after_the_first_one_ended(sb):
    _start()
    _expire_trial(sb)
    assert _eligibility() == {"eligible": False, "reason": "used"}
    res = _start()
    assert res.status_code == 409
    assert res.json()["detail"]["code"] == "trial_not_eligible" and res.json()["detail"]["reason"] == "used"
    assert len(sb.db["user_subscriptions"]) == 1


@pytest.mark.parametrize("status", ["active", "expired", "refunded", "cancelled", "past_due"])
def test_an_account_that_paid_before_gets_no_trial(sb, status):
    sb.db["user_subscriptions"].append({
        "id": str(uuid.uuid4()), "user_id": UID, "plan_id": PLAN_M, "status": status,
        "razorpay_payment_id": "pay_old",
        "current_period_start": (datetime.now(UTC) - timedelta(days=60)).isoformat(),
        "current_period_end": (datetime.now(UTC) - timedelta(days=30)).isoformat()})
    assert _eligibility() == {"eligible": False, "reason": "paid_before"}
    res = _start()
    assert res.status_code == 409 and res.json()["detail"]["reason"] == "paid_before"
    assert not any(r.get("is_trial") for r in sb.db["user_subscriptions"])


@pytest.mark.parametrize("status", ["created", "failed"])
def test_an_unpaid_order_does_not_block_the_trial(sb, status):
    sb.db["user_subscriptions"].append({"id": str(uuid.uuid4()), "user_id": UID, "plan_id": PLAN_M,
                                        "status": status, "razorpay_order_id": "order_x"})
    assert _eligibility()["eligible"] is True
    assert _start().status_code == 200


def test_anonymous_account_is_refused(sb):
    anon = _user(phone=None, anonymous=True)
    assert _eligibility(anon) == {"eligible": False, "reason": "anonymous"}
    res = _start(anon)
    assert res.status_code == 409 and res.json()["detail"]["reason"] == "anonymous"
    assert sb.db["user_subscriptions"] == []


def test_another_account_with_the_same_phone_is_refused(sb):
    assert _start().status_code == 200
    # The first account is deleted and the phone signs up again as a new one;
    # "+91 98765 43210" is the same number in another spelling.
    sb.db["user_subscriptions"].clear()
    again = _user(OTHER, phone="+91 98765 43210")
    assert _eligibility(again) == {"eligible": False, "reason": "phone_used"}
    res = _start(again)
    assert res.status_code == 409 and res.json()["detail"]["reason"] == "phone_used"
    assert sb.db["user_subscriptions"] == []
    assert entitlement.get_entitlement(OTHER)["tier"] == "free"


def test_google_account_without_a_phone_is_eligible_once_per_account(sb):
    google = _user(phone=None)
    assert _eligibility(google)["eligible"] is True
    assert _start(google).status_code == 200
    assert sb.db["trial_claims"] == []  # nothing to claim without a phone
    # A second Google account is its own account: also eligible, once.
    other = _user(OTHER, phone=None)
    assert _eligibility(other)["eligible"] is True
    assert _start(other).status_code == 200
    _expire_trial(sb, OTHER)
    assert _start(other).status_code == 409


def test_flag_off_is_disabled_and_503(sb, monkeypatch):
    monkeypatch.setattr(get_settings(), "SUBSCRIPTIONS_ENABLED", False)
    assert _eligibility() == {"eligible": False, "reason": "disabled"}
    res = _start()
    assert res.status_code == 503 and res.json()["detail"]["code"] == "subscriptions_disabled"
    assert sb.db["user_subscriptions"] == []


def test_without_the_pepper_the_trial_is_not_offered(sb, monkeypatch):
    monkeypatch.setattr(get_settings(), "TRIAL_PHONE_PEPPER", "")
    assert _eligibility() == {"eligible": False, "reason": "disabled"}
    assert _start().status_code == 503
    assert sb.db["user_subscriptions"] == [] and sb.db["trial_claims"] == []


def test_without_the_monthly_plan_row_the_trial_is_not_offered(sb):
    sb.db["subscription_plans"] = [p for p in sb.db["subscription_plans"] if p["plan_code"] != "pro_monthly"]
    assert _eligibility() == {"eligible": False, "reason": "disabled"}
    assert _start().status_code == 503
    assert sb.db["user_subscriptions"] == []


def test_eligibility_read_failure_answers_disabled(sb, monkeypatch):
    def boom():
        raise RuntimeError("column is_trial does not exist")

    monkeypatch.setattr(trial, "get_supabase_admin", boom)
    assert _eligibility() == {"eligible": False, "reason": "disabled"}


def test_five_parallel_starts_create_exactly_one_trial(sb):
    client = _client()
    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(lambda _: client.post("/api/subscriptions/trial/start"), range(5)))
    assert [r.status_code for r in results] == [200] * 5
    assert sum(r.json()["started"] for r in results) == 1
    assert len({r.json()["period_end"] for r in results}) == 1
    assert len(sb.db["user_subscriptions"]) == 1 and len(sb.db["trial_claims"]) == 1


# ─── entitlement ──────────────────────────────────────────────────────────────


def test_pro_during_the_trial_and_free_after_it_ends(sb):
    assert entitlement.get_entitlement(UID) == {"tier": "free", "plan_code": None, "period_end": None, "is_trial": False}
    _start()
    ent = entitlement.get_entitlement(UID)
    assert ent["tier"] == "pro" and ent["is_trial"] is True and ent["plan_code"] == "pro_monthly"
    me = _client().get("/api/subscriptions/me").json()
    assert me["tier"] == "pro" and me["is_trial"] is True

    _expire_trial(sb)
    ent = entitlement.get_entitlement(UID)
    assert ent["tier"] == "free" and ent["is_trial"] is False
    assert _client().get("/api/subscriptions/me").json()["is_trial"] is False


def test_entitlement_still_works_before_migration_351_adds_the_column(sb):
    sb.db["user_subscriptions"].append({
        "id": str(uuid.uuid4()), "user_id": UID, "plan_id": PLAN_M, "status": "active",
        "current_period_end": (datetime.now(UTC) + timedelta(days=5)).isoformat()})
    ent = entitlement.get_entitlement(UID)
    assert ent["tier"] == "pro" and ent["is_trial"] is False


# ─── buying and refunding during a trial ──────────────────────────────────────


@pytest.fixture
def pay(sb, monkeypatch):
    from app.api import payments

    monkeypatch.setattr(payments, "_verify_checkout_signature", lambda *a: True)
    monkeypatch.setattr(payments, "_verify_webhook_signature", lambda *a: True)
    client = _client()

    def verify(order_id, payment_id):
        return client.post("/api/payments/verify", json={
            "razorpay_order_id": order_id, "razorpay_payment_id": payment_id, "razorpay_signature": "sig"})

    def webhook(event, order_id, payment_id):
        return client.post("/api/payments/webhook", json={
            "event": event, "payload": {"payment": {"entity": {"id": payment_id, "order_id": order_id, "amount": 29900}}}})

    client.verify, client.webhook = verify, webhook
    return client


def _order(sb, order_id):
    row = {"id": str(uuid.uuid4()), "user_id": UID, "plan_id": PLAN_M, "status": "created",
           "razorpay_order_id": order_id, "amount_paid_inr": 29900, "currency": "INR"}
    sb.db["user_subscriptions"].append(row)
    return row


def test_buying_during_the_trial_starts_the_paid_period_at_the_trial_end(sb, pay):
    _start()
    trial_row = _trial_row(sb)
    trial_end = _end(trial_row)
    paid = _order(sb, "order_1")
    assert pay.verify("order_1", "pay_1").status_code == 200

    assert paid["status"] == "active" and not paid.get("is_trial")
    assert entitlement.parse_ts(paid["current_period_start"]) == trial_end
    assert _end(paid) == trial_end + timedelta(days=30)
    # The trial row is kept for history and is no longer the active row.
    assert trial_row["status"] == "expired" and trial_row["is_trial"] is True and _end(trial_row) == trial_end
    assert [r["id"] for r in sb.db["user_subscriptions"] if r["status"] == "active"] == [paid["id"]]
    ent = entitlement.get_entitlement(UID)
    assert ent["tier"] == "pro" and ent["is_trial"] is False
    assert entitlement.parse_ts(ent["period_end"]) == trial_end + timedelta(days=30)
    assert _eligibility() == {"eligible": False, "reason": "used"}


def test_refund_of_that_payment_keeps_pro_until_the_trial_ends(sb, pay):
    _start()
    trial_row = _trial_row(sb)
    trial_end = _end(trial_row)
    paid = _order(sb, "order_1")
    pay.verify("order_1", "pay_1")

    assert pay.webhook("refund.processed", "order_1", "pay_1").status_code == 200
    assert paid["status"] == "refunded" and _end(paid) <= datetime.now(UTC)
    # Only the payment's days are gone: the trial runs to its own end.
    assert trial_row["status"] == "active" and _end(trial_row) == trial_end
    ent = entitlement.get_entitlement(UID)
    assert ent["tier"] == "pro" and ent["is_trial"] is True
    assert entitlement.parse_ts(ent["period_end"]) == trial_end
    assert len([r for r in sb.db["user_subscriptions"] if r["status"] == "active"]) == 1


def test_refund_after_the_trial_would_have_ended_leaves_the_learner_free(sb, pay):
    _start()
    paid = _order(sb, "order_1")
    pay.verify("order_1", "pay_1")
    # 31 days later: the trial's own days are over.
    for row in sb.db["user_subscriptions"]:
        for key in ("current_period_start", "current_period_end"):
            row[key] = (entitlement.parse_ts(row[key]) - timedelta(days=31)).isoformat()
    entitlement.invalidate()
    assert entitlement.get_entitlement(UID)["tier"] == "pro"

    pay.webhook("refund.processed", "order_1", "pay_1")
    assert paid["status"] == "refunded" and _trial_row(sb)["status"] == "expired"
    assert entitlement.get_entitlement(UID)["tier"] == "free"


# ─── reminder ─────────────────────────────────────────────────────────────────


def test_trial_reminder_fires_once_with_the_trial_wording(sb):
    from app.payments.expiry_reminder import send_expiry_reminders

    _start()
    end = _end(_trial_row(sb))
    assert send_expiry_reminders(sb, end - timedelta(days=10))["created"] == 0
    assert send_expiry_reminders(sb, end - timedelta(days=2, hours=12))["created"] == 1
    assert send_expiry_reminders(sb, end - timedelta(days=1, hours=12))["created"] == 0
    assert send_expiry_reminders(sb, end - timedelta(hours=2))["created"] == 0
    alerts = sb.db["notification_alerts"]
    assert len(alerts) == 1
    assert alerts[0]["title"] == "Your free trial ends in 3 days"
    assert alerts[0]["metadata"]["link"] == "/app/pricing" and alerts[0]["user_id"] == UID
    assert "charged" in alerts[0]["body"] and "Renew" not in alerts[0]["body"]


def test_paid_reminder_wording_is_unchanged(sb):
    from app.payments.expiry_reminder import send_expiry_reminders

    now = datetime.now(UTC)
    sb.db["user_subscriptions"].append({"id": str(uuid.uuid4()), "user_id": UID, "plan_id": PLAN_M,
                                        "status": "active", "is_trial": False,
                                        "current_period_end": (now + timedelta(days=2)).isoformat()})
    assert send_expiry_reminders(sb, now)["created"] == 1
    assert sb.db["notification_alerts"][0]["title"] == "Your Pro plan ends soon"


# ─── phone privacy ────────────────────────────────────────────────────────────


def test_only_a_peppered_hash_of_the_phone_is_stored(sb):
    assert _start().status_code == 200
    claims = sb.db["trial_claims"]
    assert len(claims) == 1 and set(claims[0]) == {"phone_hash", "user_id", "claimed_at"}
    digest = claims[0]["phone_hash"]
    assert len(digest) == 64 and int(digest, 16) >= 0
    assert digest == trial.phone_hash("+919876543210") == trial.phone_hash("91 98765-43210")

    import hashlib

    # Not a bare hash of the number: without the pepper it cannot be rebuilt.
    assert digest not in {hashlib.sha256(v.encode()).hexdigest() for v in (PHONE, "+" + PHONE, PHONE[2:])}
    dump = json.dumps({"claims": claims, "subs": sb.db["user_subscriptions"]})
    for raw in (PHONE, PHONE[2:], PEPPER):
        assert raw not in dump


def test_the_hash_depends_on_the_pepper(sb, monkeypatch):
    first = trial.phone_hash(PHONE)
    monkeypatch.setattr(get_settings(), "TRIAL_PHONE_PEPPER", "another-pepper")
    assert trial.phone_hash(PHONE) != first


@pytest.mark.parametrize("raw", [None, "", "abc", "12345"])
def test_no_usable_phone_gives_no_hash(sb, raw):
    assert trial.phone_hash(raw) is None
