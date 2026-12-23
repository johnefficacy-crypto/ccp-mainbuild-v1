"""PLAN-GATE-1 — trusted entitlement, renewal, refunds, free-tier limits,
receipts and the expiry reminder.

Limits are exercised through the real routes with the heavy services
(mock assembly, grading, the planner) stubbed: what is under test is whether a
request is counted, refused or let through — never what the service returns.
"""
from __future__ import annotations

import hashlib
import hmac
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
from app.payments import entitlement, plan_limits
from tests.persona_questions._stub import SBStub, _RpcCall

UID = "11111111-1111-1111-1111-111111111111"
OTHER = "22222222-2222-2222-2222-222222222222"
USER = {"id": UID, "email": "u@example.com", "name": "Asha Rao", "phone": None, "role": "user",
        "is_anonymous": False, "permissions": []}
PLAN_M = "aaaaaaaa-0000-0000-0000-000000000001"
PLAN_Y = "aaaaaaaa-0000-0000-0000-000000000002"
UTC = timezone.utc


class Stub(SBStub):
    """SBStub plus the migration-350 RPCs, with the same all-or-nothing rule
    as the SQL (a lock stands in for the row lock)."""

    def __init__(self, db=None):
        super().__init__(db)
        self._lock = threading.Lock()
        self._seq = 0

    def rpc(self, name, params=None):
        params = params or {}
        if name == "plan_usage_consume":
            with self._lock:
                rows = self.db.setdefault("plan_usage", [])
                key = (params["p_user_id"], params["p_feature"], params["p_period_key"])
                row = next((r for r in rows if (r["user_id"], r["feature"], r["period_key"]) == key), None)
                if row is None:
                    row = {"user_id": key[0], "feature": key[1], "period_key": key[2], "count": 0}
                    rows.append(row)
                amount = params.get("p_amount", 1)
                if row["count"] + amount <= params["p_limit"]:
                    row["count"] += amount
                    return _RpcCall([{"allowed": True, "used": row["count"]}])
                return _RpcCall([{"allowed": False, "used": row["count"]}])
        if name == "plan_usage_release":
            with self._lock:
                for r in self.db.get("plan_usage", []):
                    if (r["user_id"], r["feature"], r["period_key"]) == (
                        params["p_user_id"], params["p_feature"], params["p_period_key"]
                    ):
                        r["count"] = max(0, r["count"] - params.get("p_amount", 1))
                return _RpcCall(None)
        if name == "next_receipt_no":
            with self._lock:
                self._seq += 1
                return _RpcCall(f"CCP-RCPT-2026-{self._seq:06d}")
        return super().rpc(name, params)


def _plans():
    return [
        {"id": PLAN_M, "plan_code": "pro_monthly", "name": "Pro", "price_inr": 29900, "interval": "monthly", "is_active": True},
        {"id": PLAN_Y, "plan_code": "pro_annual", "name": "Pro", "price_inr": 300000, "interval": "annual", "is_active": True},
    ]


def _sub(status="active", *, days=10, user_id=UID, plan_id=PLAN_M, **extra):
    now = datetime.now(UTC)
    return {
        "id": str(uuid.uuid4()), "user_id": user_id, "plan_id": plan_id, "status": status,
        "current_period_start": (now - timedelta(days=1)).isoformat(),
        "current_period_end": (now + timedelta(days=days)).isoformat(),
        "amount_paid_inr": 29900, "currency": "INR", **extra,
    }


@pytest.fixture
def sb(monkeypatch):
    stub = Stub({"subscription_plans": _plans(), "user_subscriptions": [], "payment_history": [],
                 "plan_usage": [], "profiles": [{"id": UID, "full_name": "Asha Rao"}]})
    import app.api.ai as ai
    import app.api.exam_intelligence as exam_intelligence
    import app.api.generated_mock as generated_mock
    import app.api.mock_engine as mock_engine
    import app.api.notes as notes
    import app.api.payments as payments
    import app.api.study_os as study_os

    for mod in (entitlement, plan_limits, ai, exam_intelligence, generated_mock, mock_engine, notes, payments, study_os):
        monkeypatch.setattr(mod, "get_supabase_admin", lambda: stub)
    return stub


def _client(*routers, user=USER):
    app = FastAPI()
    for r in routers:
        app.include_router(r, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_current_user_required_permanent] = lambda: user
    return TestClient(app)


def _make_pro(sb, **kw):
    sb.db["user_subscriptions"].append(_sub(**kw))
    entitlement.invalidate()


def _used(sb, feature):
    return sum(r["count"] for r in sb.db["plan_usage"] if r["feature"] == feature and r["user_id"] == UID)


def _assert_limit(res, feature, *, limit=None):
    assert res.status_code == 402, res.text
    detail = res.json()["detail"]
    assert detail["code"] == "plan_limit" and detail["feature"] == feature and detail["upgrade"] is True
    if limit is not None:
        assert detail["limit"] == limit
    return detail


# ─── flags ────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("raw,expected", [(None, False), ("", False), ("1", False), ("yes", False),
                                          ("true ", False), ("true", True), ("TRUE", True)])
def test_subscriptions_flag_true_only_for_exact_true(raw, expected):
    import os
    import subprocess
    import sys

    env = {k: v for k, v in os.environ.items() if k != "SUBSCRIPTIONS_ENABLED"}
    if raw is not None:
        env["SUBSCRIPTIONS_ENABLED"] = raw
    out = subprocess.run(
        [sys.executable, "-c", "from app.core.config import Settings; print(Settings().SUBSCRIPTIONS_ENABLED)"],
        env=env, cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        capture_output=True, text=True, check=True,
    )
    assert out.stdout.strip() == str(expected)


@pytest.mark.usefixtures("subscriptions_off", "payments_on")
@pytest.mark.parametrize("path,body", [
    ("/api/payments/order", {"plan_id": "pro_monthly"}),
    ("/api/payments/verify", {"razorpay_order_id": "o", "razorpay_payment_id": "p", "razorpay_signature": "s"}),
])
def test_order_and_verify_are_503_with_subscriptions_off_even_if_payments_on(sb, path, body):
    from app.api import payments

    res = _client(payments.router).post(path, json=body)
    assert res.status_code == 503
    assert res.json()["detail"]["code"] == "subscriptions_disabled"


# ─── entitlement ──────────────────────────────────────────────────────────────


def test_forged_user_metadata_plan_gives_free(sb):
    """The security finding: user_metadata.plan is client-writable and must
    grant nothing, in the auth user dict or anywhere downstream."""
    from types import SimpleNamespace

    from app.core import auth

    forged = SimpleNamespace(
        id=UID, email="u@example.com", phone=None, created_at=None,
        user_metadata={"plan": "pro"}, app_metadata={"plan": "pro"},
    )
    builder = next(
        fn for name, fn in vars(auth).items()
        if callable(fn) and name.startswith("_") and "claims" in getattr(fn, "__code__", type("c", (), {"co_varnames": ()})).co_varnames
        and "metadata" in fn.__code__.co_varnames and "is_anonymous" in fn.__code__.co_varnames
    )
    user = builder(forged, {"sub": UID, "user_metadata": {"plan": "pro"}})
    assert "plan" not in user
    assert entitlement.get_entitlement(UID) == {"tier": "free", "plan_code": None, "period_end": None, "is_trial": False}


def test_notes_list_ignores_forged_plan_on_user_dict(sb):
    from app.api import notes

    res = _client(notes.router, user={**USER, "plan": "pro"}).get("/api/notes").json()
    assert res["is_pro"] is False and res["plan"] == "free" and res["cap_enforced"] is False


def test_active_row_with_future_end_is_pro(sb):
    _make_pro(sb, days=10)
    ent = entitlement.get_entitlement(UID)
    assert ent["tier"] == "pro" and ent["plan_code"] == "pro_monthly" and ent["period_end"]


def test_expired_row_is_free(sb):
    _make_pro(sb, days=-1)
    assert entitlement.get_entitlement(UID)["tier"] == "free"


@pytest.mark.parametrize("status", ["created", "failed", "cancelled", "expired", "refunded", "past_due"])
def test_non_active_statuses_are_free(sb, status):
    _make_pro(sb, status=status, days=10)
    assert entitlement.get_entitlement(UID)["tier"] == "free"


def test_another_users_subscription_grants_nothing(sb):
    _make_pro(sb, user_id=OTHER)
    assert entitlement.get_entitlement(UID)["tier"] == "free"


def test_entitlement_is_cached_then_invalidated(sb):
    assert entitlement.get_entitlement(UID)["tier"] == "free"
    sb.db["user_subscriptions"].append(_sub())
    assert entitlement.get_entitlement(UID)["tier"] == "free"  # cached
    entitlement.invalidate(UID)
    assert entitlement.get_entitlement(UID)["tier"] == "pro"


def test_entitlement_fails_closed_and_does_not_cache_the_failure(monkeypatch, sb):
    def boom():
        raise RuntimeError("db down")

    monkeypatch.setattr(entitlement, "get_supabase_admin", boom)
    sb.db["user_subscriptions"].append(_sub())
    assert entitlement.get_entitlement(UID)["tier"] == "free"
    monkeypatch.setattr(entitlement, "get_supabase_admin", lambda: sb)
    assert entitlement.get_entitlement(UID)["tier"] == "pro"


@pytest.mark.usefixtures("subscriptions_on")
def test_subscriptions_me_returns_entitlement_and_usage(sb):
    from app.api import payments

    body = _client(payments.router).get("/api/subscriptions/me").json()
    assert body["tier"] == "free" and body["plan_code"] is None and body["period_end"] is None
    assert body["usage"]["mock_full"] == {"used": 0, "limit": 2, "remaining": 2,
                                          "resets_at": plan_limits.resets_at("mock_full")}
    _make_pro(sb)
    body = _client(payments.router).get("/api/subscriptions/me").json()
    assert body["tier"] == "pro" and body["plan_code"] == "pro_monthly" and body["period_end"]
    assert body["usage"]["practice_q"]["limit"] is None and body["usage"]["ai_msg"]["limit"] == 50


# ─── verify, renewal, refund ──────────────────────────────────────────────────


def _order(sb, order_id, *, plan_id=PLAN_M, user_id=UID):
    row = {"id": str(uuid.uuid4()), "user_id": user_id, "plan_id": plan_id, "status": "created",
           "razorpay_order_id": order_id, "amount_paid_inr": 29900, "currency": "INR"}
    sb.db["user_subscriptions"].append(row)
    return row


@pytest.fixture
def pay(sb, monkeypatch, subscriptions_on):
    from app.api import payments

    monkeypatch.setattr(payments, "_verify_checkout_signature", lambda *a: True)
    monkeypatch.setattr(payments, "_verify_webhook_signature", lambda *a: True)
    client = _client(payments.router)

    def verify(order_id, payment_id):
        return client.post("/api/payments/verify", json={
            "razorpay_order_id": order_id, "razorpay_payment_id": payment_id, "razorpay_signature": "sig"})

    def webhook(event, order_id, payment_id):
        return client.post("/api/payments/webhook", json={
            "event": event, "payload": {"payment": {"entity": {"id": payment_id, "order_id": order_id, "amount": 29900}}}})

    client.verify, client.webhook = verify, webhook
    return client


def _end(row):
    return entitlement.parse_ts(row["current_period_end"])


def test_verify_activates_30_days_and_never_writes_user_metadata(sb, pay, monkeypatch):
    sub = _order(sb, "order_1")
    res = pay.verify("order_1", "pay_1")
    assert res.status_code == 200 and res.json()["status"] == "active"
    assert res.json()["receipt_no"].startswith("CCP-RCPT-")
    assert sub["status"] == "active"
    assert timedelta(days=29, hours=23) < _end(sub) - datetime.now(UTC) <= timedelta(days=30)
    assert entitlement.get_entitlement(UID)["tier"] == "pro"
    import inspect

    from app.api import payments

    assert "update_user_by_id" not in inspect.getsource(payments)


def test_annual_plan_is_365_days(sb, pay):
    sub = _order(sb, "order_y", plan_id=PLAN_Y)
    pay.verify("order_y", "pay_y")
    assert timedelta(days=364, hours=23) < _end(sub) - datetime.now(UTC) <= timedelta(days=365)


def test_buying_while_active_extends_from_the_old_end_date(sb, pay):
    old = _sub(days=12)
    sb.db["user_subscriptions"].append(old)
    old_end = _end(old)
    new = _order(sb, "order_2")
    assert pay.verify("order_2", "pay_2").status_code == 200
    assert old["status"] == "expired" and new["status"] == "active"
    assert entitlement.parse_ts(new["current_period_start"]) == old_end
    assert _end(new) == old_end + timedelta(days=30)
    assert [r for r in sb.db["user_subscriptions"] if r["status"] == "active"] == [new]


def test_buying_after_expiry_starts_now(sb, pay):
    sb.db["user_subscriptions"].append(_sub(days=-5))
    new = _order(sb, "order_3")
    pay.verify("order_3", "pay_3")
    assert timedelta(days=29, hours=23) < _end(new) - datetime.now(UTC) <= timedelta(days=30)


def test_same_payment_twice_gives_one_period_and_one_receipt(sb, pay):
    sub = _order(sb, "order_4")
    first = pay.verify("order_4", "pay_4").json()
    end = sub["current_period_end"]
    second = pay.verify("order_4", "pay_4").json()
    pay.webhook("payment.captured", "order_4", "pay_4")
    assert sub["current_period_end"] == end
    assert second["receipt_no"] == first["receipt_no"]
    receipts = {r["receipt_no"] for r in sb.db["payment_history"] if r.get("receipt_no")}
    assert receipts == {first["receipt_no"]}


def test_webhook_first_then_verify_is_one_period(sb, pay):
    old = _sub(days=5)
    sb.db["user_subscriptions"].append(old)
    new = _order(sb, "order_5")
    pay.webhook("payment.captured", "order_5", "pay_5")
    end = new["current_period_end"]
    assert _end(new) == _end(old) + timedelta(days=30)
    assert pay.verify("order_5", "pay_5").status_code == 200
    assert new["current_period_end"] == end
    assert any(r.get("receipt_no") for r in sb.db["payment_history"])


def test_refund_ends_pro_at_once_and_repeat_changes_nothing(sb, pay):
    sub = _order(sb, "order_6")
    pay.verify("order_6", "pay_6")
    assert entitlement.get_entitlement(UID)["tier"] == "pro"
    assert pay.webhook("refund.processed", "order_6", "pay_6").status_code == 200
    assert sub["status"] == "refunded" and _end(sub) <= datetime.now(UTC)
    assert entitlement.get_entitlement(UID)["tier"] == "free"
    snapshot = json.dumps(sb.db["user_subscriptions"], sort_keys=True, default=str)
    pay.webhook("refund.processed", "order_6", "pay_6")
    assert json.dumps(sb.db["user_subscriptions"], sort_keys=True, default=str) == snapshot


def test_refund_of_an_extension_ends_only_the_days_it_added(sb, pay):
    old = _sub(days=12)
    sb.db["user_subscriptions"].append(old)
    old_end = _end(old)
    new = _order(sb, "order_7")
    pay.verify("order_7", "pay_7")
    pay.webhook("refund.processed", "order_7", "pay_7")
    assert new["status"] == "refunded"
    assert old["status"] == "active" and _end(old) == old_end
    ent = entitlement.get_entitlement(UID)
    assert ent["tier"] == "pro" and entitlement.parse_ts(ent["period_end"]) == old_end


def test_refund_of_a_superseded_payment_pulls_the_later_period_back(sb, pay):
    first = _order(sb, "order_8")
    pay.verify("order_8", "pay_8")
    second = _order(sb, "order_9")
    pay.verify("order_9", "pay_9")
    end_before = _end(second)
    pay.webhook("refund.processed", "order_8", "pay_8")
    assert first["status"] == "refunded" and second["status"] == "active"
    assert abs((end_before - _end(second)) - timedelta(days=30)) < timedelta(seconds=1)


def test_refund_created_alone_does_not_end_pro(sb, pay):
    _order(sb, "order_10")
    pay.verify("order_10", "pay_10")
    pay.webhook("refund.created", "order_10", "pay_10")
    assert entitlement.get_entitlement(UID)["tier"] == "pro"


# ─── receipts ─────────────────────────────────────────────────────────────────


def test_receipt_is_owner_only_sequential_and_carries_no_gst(sb, pay, monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "LEGAL_NAME", "John Example")
    monkeypatch.setattr(s, "LEGAL_EMAIL", "seller@example.com")
    monkeypatch.setattr(s, "LEGAL_CITY", "Chennai")
    _order(sb, "order_a")
    r1 = pay.verify("order_a", "pay_a").json()["receipt_no"]
    _order(sb, "order_b")
    r2 = pay.verify("order_b", "pay_b").json()["receipt_no"]
    assert r1 != r2
    assert int(r2.rsplit("-", 1)[1]) == int(r1.rsplit("-", 1)[1]) + 1
    import re

    assert re.fullmatch(r"CCP-RCPT-\d{4}-\d{6}", r1)

    row = next(r for r in sb.db["payment_history"] if r.get("receipt_no") == r1)
    row.setdefault("created_at", datetime.now(UTC).isoformat())
    res = pay.get(f"/api/payments/{row['id']}/receipt")
    assert res.status_code == 200 and res.headers["content-type"].startswith("text/html")
    page = res.text
    for needle in ("Payment Receipt", "John Example", "seller@example.com", "Chennai", "Asha Rao",
                   "u@example.com", r1, "pay_a", "₹299", "Pro",
                   "Supplier not registered under GST; no GST charged."):
        assert needle in page, needle
    lowered = page.lower()
    assert "tax invoice" not in lowered and "invoice" not in lowered
    assert "gstin" not in lowered and "cgst" not in lowered and "sgst" not in lowered and "igst" not in lowered
    assert lowered.count("gst") == 2  # only the "not registered … no GST charged" line
    assert "%" not in page.split("<body>")[1]

    from app.api import payments

    other = _client(payments.router, user={**USER, "id": OTHER})
    assert other.get(f"/api/payments/{row['id']}/receipt").status_code == 404
    assert pay.get(f"/api/payments/{uuid.uuid4()}/receipt").status_code == 404
    assert pay.get("/api/payments/not-a-uuid/receipt").status_code == 404


def test_payment_without_receipt_number_is_404(sb, pay):
    pid = str(uuid.uuid4())
    sb.db["payment_history"].append({"id": pid, "user_id": UID, "status": "created", "amount_inr": 29900})
    assert pay.get(f"/api/payments/{pid}/receipt").status_code == 404


# ─── usage helper ─────────────────────────────────────────────────────────────


def test_ist_period_keys_and_reset_times():
    # 18:29 UTC is 23:59 IST the same day; 18:30 UTC is 00:00 IST the next.
    before = datetime(2026, 12, 31, 18, 29, tzinfo=UTC)
    after = datetime(2026, 12, 31, 18, 30, tzinfo=UTC)
    assert plan_limits.period_key("practice_q", before) == "2026-12-31"
    assert plan_limits.period_key("practice_q", after) == "2027-01-01"
    assert plan_limits.period_key("mock_full", before) == "2026-12"
    assert plan_limits.period_key("mock_full", after) == "2027-01"
    assert plan_limits.resets_at("ai_msg", before) == "2027-01-01T00:00:00+05:30"
    assert plan_limits.resets_at("mock_short", before) == "2027-01-01T00:00:00+05:30"
    assert plan_limits.resets_at("mock_short", datetime(2026, 6, 10, tzinfo=UTC)) == "2026-07-01T00:00:00+05:30"


@pytest.mark.usefixtures("subscriptions_on")
def test_ten_parallel_consumes_at_limit_minus_one_allow_exactly_one(sb):
    for _ in range(24):
        plan_limits.consume_or_402(USER, "practice_q")

    def attempt(_):
        try:
            plan_limits.consume_or_402(USER, "practice_q")
            return True
        except Exception:
            return False

    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(attempt, range(10)))
    assert results.count(True) == 1
    assert _used(sb, "practice_q") == 25


@pytest.mark.usefixtures("subscriptions_on")
def test_reserved_gives_units_back_when_the_request_fails(sb):
    with pytest.raises(ValueError):
        with plan_limits.reserved(USER, "ai_msg"):
            raise ValueError("validation failed")
    assert _used(sb, "ai_msg") == 0
    with plan_limits.reserved(USER, "ai_msg"):
        pass
    assert _used(sb, "ai_msg") == 1


@pytest.mark.usefixtures("subscriptions_on")
def test_counter_outage_fails_open(sb, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("rpc missing")

    monkeypatch.setattr(sb, "rpc", boom)
    assert plan_limits.consume_or_402(USER, "ai_msg") == 0


# ─── practice: 25 questions per IST day ───────────────────────────────────────


@pytest.fixture
def practice(sb, monkeypatch):
    """An in-progress interactive practice attempt with 30 answered questions;
    the check service is stubbed to do what the real one does to checked_at."""
    from app.api import mock_engine

    sb.db["mock_attempts"] = [{"id": "att-p", "user_id": UID, "status": "in_progress",
                               "template_snapshot": {"practice": True, "practice_mode": "topic"}}]
    sb.db["mock_attempt_responses"] = [
        {"id": f"r{i}", "attempt_id": "att-p", "question_id": f"q{i}", "selected_option_id": "o1", "checked_at": None}
        for i in range(30)
    ]

    def fake_check(_sb, user_id, attempt_id, question_id):
        row = next((r for r in sb.db["mock_attempt_responses"]
                    if r["attempt_id"] == attempt_id and r["question_id"] == question_id), None)
        if row is None:
            raise LookupError("question not found in attempt")
        row["checked_at"] = row["checked_at"] or "now"
        return {"is_correct": True}

    monkeypatch.setattr(mock_engine, "check_answer", fake_check)
    client = _client(mock_engine.router)
    client.check = lambda q: client.post(f"/api/study/mocks/attempts/att-p/questions/{q}/check")
    return client


@pytest.mark.usefixtures("subscriptions_on")
def test_26th_practice_question_is_402_and_next_ist_day_resets(sb, practice, monkeypatch):
    day = datetime(2026, 12, 19, 18, 0, tzinfo=UTC)  # 23:30 IST
    monkeypatch.setattr(plan_limits, "_now", lambda: day)
    for i in range(25):
        assert practice.check(f"q{i}").status_code == 200
    detail = _assert_limit(practice.check("q25"), "practice_q", limit=25)
    assert detail["used"] == 25 and detail["resets_at"] == "2026-12-20T00:00:00+05:30"
    # A question already checked is not counted again and is not refused.
    assert practice.check("q0").status_code == 200
    assert _used(sb, "practice_q") == 25
    # 40 minutes later it is the next IST day although still 19 Dec in UTC.
    monkeypatch.setattr(plan_limits, "_now", lambda: day + timedelta(minutes=40))
    assert practice.check("q25").status_code == 200


@pytest.mark.usefixtures("subscriptions_on")
def test_failed_check_is_not_counted(sb, practice):
    assert practice.check("nope").status_code == 404
    assert _used(sb, "practice_q") == 0


@pytest.mark.usefixtures("subscriptions_on")
def test_pro_practice_is_unlimited_and_uncounted(sb, practice):
    _make_pro(sb)
    for i in range(25):
        assert practice.check(f"q{i}").status_code == 200
    assert _used(sb, "practice_q") == 0


@pytest.mark.usefixtures("subscriptions_on")
def test_submit_counts_unchecked_practice_answers_and_is_never_refused(sb, practice, monkeypatch):
    from app.api import mock_engine

    for i in range(5):
        practice.check(f"q{i}")

    async def fake_submit(attempt_id, body, user):
        sb.db["mock_attempts"][0]["status"] = "submitted"
        return {"status": "submitted"}

    monkeypatch.setattr(mock_engine, "_submit", fake_submit)
    assert practice.post("/api/study/mocks/attempts/att-p/submit", json={}).status_code == 200
    assert _used(sb, "practice_q") == 25  # 5 checked + 25 unchecked, capped at the limit
    assert practice.post("/api/study/mocks/attempts/att-p/submit", json={}).status_code == 200
    assert _used(sb, "practice_q") == 25  # a repeat submit counts nothing


@pytest.mark.usefixtures("subscriptions_on")
def test_submitting_a_mock_does_not_touch_the_practice_quota(sb, practice, monkeypatch):
    from app.api import mock_engine

    sb.db["mock_attempts"][0]["template_snapshot"] = {"generated": True}

    async def fake_submit(attempt_id, body, user):
        return {"status": "submitted"}

    monkeypatch.setattr(mock_engine, "_submit", fake_submit)
    practice.post("/api/study/mocks/attempts/att-p/submit", json={})
    assert _used(sb, "practice_q") == 0


# ─── mocks: 2 full + 4 short per IST month, adaptive is Pro ───────────────────


@pytest.fixture
def mocks(sb, monkeypatch):
    from app.api import generated_mock, mock_engine

    def fake_start(_sb, *, mode, test_kind=None, **kw):
        if mode == "topic" and test_kind == "topic_10" and not kw.get("topic_id"):
            raise ValueError("topic_id required")
        return {"outcome": "ready", "blueprint_id": "bp", "attempt_id": "att", "mode": mode,
                "question_count": {"topic_10": 10, "subject_25": 25}.get(test_kind, 100),
                "time_limit_mins": 60, "expires_at": None,
                "selector_snapshot": {}}

    monkeypatch.setattr(generated_mock, "persist_and_start", fake_start)
    monkeypatch.setattr(mock_engine, "start_pyq_practice",
                        lambda _sb, **kw: {"outcome": "ready", "attempt_id": "att", "question_count": 100})
    monkeypatch.setattr(mock_engine, "start_attempt", lambda _sb, uid, slug: {"attempt_id": "att"})
    client = _client(generated_mock.router, mock_engine.router)

    def start(mode, **extra):
        return client.post("/api/study/mocks/generated/start",
                           json={"exam_id": "e", "exam_phase_id": "p", "mode": mode, **extra})

    client.start = start
    return client


@pytest.mark.usefixtures("subscriptions_on")
def test_third_full_mock_is_402_while_short_runs_until_its_fifth(sb, mocks):
    assert mocks.start("full").status_code == 200
    assert mocks.start("full").status_code == 200
    detail = _assert_limit(mocks.start("full"), "mock_full", limit=2)
    assert detail["resets_at"] == plan_limits.resets_at("mock_full")
    for _ in range(4):
        assert mocks.start("short").status_code == 200
    _assert_limit(mocks.start("short"), "mock_short", limit=4)


@pytest.mark.usefixtures("subscriptions_on")
def test_pyq_paper_and_template_mock_count_as_full_mocks(sb, mocks):
    paper = {"mode": "paper", "target_id": "paper-1"}
    assert mocks.post("/api/study/mocks/practice/start", json=paper).status_code == 200
    assert mocks.post("/api/study/mocks/attempts/start", json={"template_slug": "t"}).status_code == 200
    _assert_limit(mocks.post("/api/study/mocks/practice/start", json=paper), "mock_full", limit=2)
    _assert_limit(mocks.start("full"), "mock_full", limit=2)
    # Topic practice is not a mock: it still starts.
    assert mocks.post("/api/study/mocks/practice/start", json={"mode": "topic", "target_id": "t1"}).status_code == 200
    assert _used(sb, "mock_full") == 2


@pytest.mark.usefixtures("subscriptions_on")
def test_a_mock_start_that_fails_is_not_counted(sb, mocks, monkeypatch):
    from app.api import generated_mock

    monkeypatch.setattr(generated_mock, "persist_and_start", lambda *a, **k: {"outcome": "not_ready"})
    assert mocks.start("full").status_code == 409
    assert _used(sb, "mock_full") == 0


@pytest.mark.usefixtures("subscriptions_on")
def test_adaptive_is_402_for_free_and_works_for_pro(sb, mocks):
    detail = _assert_limit(mocks.start("adaptive"), "mock_adaptive", limit=0)
    assert detail["resets_at"] is None
    _make_pro(sb)
    assert mocks.start("adaptive").status_code == 200
    for _ in range(5):
        assert mocks.start("full").status_code == 200  # Pro: unlimited
    assert _used(sb, "mock_full") == 0


@pytest.mark.usefixtures("subscriptions_on")
def test_free_user_can_take_one_subject_test_a_day(sb, mocks):
    # MOCK-SIZE-1-FIX1 X1: the free daily cap (25) fits exactly one subject test.
    assert plan_limits.LIMITS["free"]["practice_q"] == 25
    assert mocks.start("topic", section_id="s", test_kind="subject_25").status_code == 200
    assert _used(sb, "practice_q") == 25
    _assert_limit(mocks.start("topic", section_id="s", test_kind="topic_10", topic_id="t"), "practice_q", limit=25)
    assert _used(sb, "practice_q") == 25


@pytest.mark.usefixtures("subscriptions_on")
def test_topic_mock_larger_than_remaining_practice_is_402_and_consumes_nothing(sb, mocks):
    topic = {"section_id": "s", "test_kind": "topic_10", "topic_id": "t"}
    assert mocks.start("topic", **topic).status_code == 200
    assert _used(sb, "practice_q") == 10
    # MOCK-SIZE-1-FIX1: 10 used, so the 25-question subject test needs 25 of the 15 left.
    _assert_limit(mocks.start("topic", section_id="s", test_kind="subject_25"), "practice_q", limit=25)
    assert _used(sb, "practice_q") == 10
    assert mocks.start("topic", **topic).status_code == 200
    assert _used(sb, "practice_q") == 20
    # A topic test that fails validation is not counted.
    sb.db["plan_usage"].clear()
    assert mocks.start("topic", section_id="s", test_kind="topic_10").status_code == 422
    assert mocks.start("topic", section_id="s", test_kind="topic_7").status_code in (200, 422)
    assert _used(sb, "practice_q") == 0


# ─── AI: 5 messages per IST day (Pro 50) ──────────────────────────────────────


@pytest.mark.usefixtures("subscriptions_on")
def test_sixth_ai_message_is_402_and_pro_gets_fifty(sb, monkeypatch):
    from app.api import ai
    from app.core import rate_limit  # RATE-1: a day's messages, not a minute's

    monkeypatch.setattr(ai, "_chat", lambda body, user: {"reply": "ok"})
    client = _client(ai.router)
    for _ in range(5):
        assert client.post("/api/ai/chat", json={"message": "hi"}).status_code == 200
    _assert_limit(client.post("/api/ai/chat", json={"message": "hi"}), "ai_msg", limit=5)
    # An invalid message is rejected before it is counted.
    assert client.post("/api/ai/chat", json={"message": ""}).status_code == 422
    assert _used(sb, "ai_msg") == 5
    _make_pro(sb)
    for _ in range(45):
        rate_limit.reset()
        assert client.post("/api/ai/chat", json={"message": "hi"}).status_code == 200
    rate_limit.reset()
    _assert_limit(client.post("/api/ai/chat", json={"message": "hi"}), "ai_msg", limit=50)


# ─── deep analysis: most recent submitted mock only ───────────────────────────


@pytest.fixture
def analysis(sb, monkeypatch):
    from app.api import mock_engine, study_os

    sb.db["mock_attempts"] = [
        {"id": "old", "user_id": UID, "status": "submitted", "submitted_at": "2026-12-01T00:00:00+00:00",
         "template_snapshot": {"generated": True}},
        {"id": "new", "user_id": UID, "status": "submitted", "submitted_at": "2026-12-10T00:00:00+00:00",
         "template_snapshot": {"generated": True}},
        {"id": "drill", "user_id": UID, "status": "submitted", "submitted_at": "2026-12-15T00:00:00+00:00",
         "template_snapshot": {"practice": True, "practice_mode": "topic"}},
    ]
    payload = {"attempt_id": "x", "topic_breakdown": [{"topic_id": "t"}],
               "response_classification": [{"error_type": "careless"}], "analytics_quality": {}}
    monkeypatch.setattr(mock_engine, "get_analytics", lambda _sb, uid, aid: dict(payload))
    monkeypatch.setattr(mock_engine, "get_review", lambda _sb, uid, aid: {"questions": [{"explanation": "why"}]})
    monkeypatch.setattr(mock_engine, "get_result", lambda _sb, uid, aid: {"score": 1})
    monkeypatch.setattr(study_os.mocks_service, "list_attempt_correction_drafts",
                        lambda _sb, uid, aid: [{"id": "c1"}])
    return _client(mock_engine.router, study_os.router)


@pytest.mark.usefixtures("subscriptions_on")
def test_deep_analysis_on_older_attempt_is_locked_for_free_and_review_stays_free(sb, analysis):
    base = "/api/study/mocks/attempts"
    newest = analysis.get(f"{base}/new/analytics").json()
    assert newest["response_classification"] and "analysis_locked" not in newest
    assert analysis.get(f"{base}/new/correction-tasks").json() == {"items": [{"id": "c1"}]}

    older = analysis.get(f"{base}/old/analytics")
    assert older.status_code == 200
    assert older.json()["response_classification"] == [] and older.json()["analysis_locked"] is True
    assert older.json()["topic_breakdown"]  # the breakdown itself is not deep analysis
    detail = _assert_limit(analysis.get(f"{base}/old/correction-tasks"), "analysis_history", limit=0)
    assert detail["resets_at"] is None

    # Answer review, explanations and the result stay free for every attempt.
    assert analysis.get(f"{base}/old/review").json()["questions"][0]["explanation"] == "why"
    assert analysis.get(f"{base}/old/result").status_code == 200
    # A later practice attempt does not take the "most recent mock" slot.
    assert analysis.get(f"{base}/drill/analytics").json().get("analysis_locked") is None


@pytest.mark.usefixtures("subscriptions_on")
def test_deep_analysis_on_every_attempt_for_pro(sb, analysis):
    _make_pro(sb)
    base = "/api/study/mocks/attempts"
    assert analysis.get(f"{base}/old/analytics").json()["response_classification"]
    assert analysis.get(f"{base}/old/correction-tasks").status_code == 200


# ─── planner: tracked exams and manual override ───────────────────────────────


@pytest.fixture
def planner(sb, monkeypatch):
    from app.api import study_os

    sb.db["exams"] = [{"id": f"00000000-0000-0000-0000-00000000000{i}", "slug": f"exam-{i}", "name": f"Exam {i}",
                       "is_active": True} for i in range(1, 6)]
    sb.db["aspirant_preferences"] = [{"id": "pref", "user_id": UID, "target_exams": ["exam-1"]}]
    sb.db["study_plans"] = []
    monkeypatch.setattr(study_os, "_apply_plan_envelope", lambda _sb, uid: {"generated": True})
    for fn in ("create_user_task", "move_task", "delete_task"):
        monkeypatch.setattr(study_os.planner_board_service, fn, lambda *a, **k: {"ok": True})
    client = _client(study_os.router)
    client.track = lambda i, q="": client.put(
        f"/api/study/target-exam{q}", json={"exam_id": f"00000000-0000-0000-0000-00000000000{i}"})
    client.tracked = lambda: sb.db["aspirant_preferences"][0]["target_exams"]
    return client


@pytest.mark.usefixtures("subscriptions_on")
def test_second_tracked_exam_is_402_for_free_but_replace_is_allowed(sb, planner):
    detail = _assert_limit(planner.track(2), "tracked_exams", limit=1)
    assert detail["can_replace"] is True and planner.tracked() == ["exam-1"]
    assert planner.track(1).status_code == 200  # re-selecting the tracked exam is not an add
    assert planner.track(2, "?replace=true").status_code == 200
    assert planner.tracked() == ["exam-2"]


@pytest.mark.usefixtures("subscriptions_on")
def test_pro_tracks_three_exams_and_the_fourth_is_402(sb, planner):
    _make_pro(sb)
    assert planner.track(2).status_code == 200 and planner.track(3).status_code == 200
    assert planner.tracked() == ["exam-3", "exam-2", "exam-1"]
    _assert_limit(planner.track(4), "tracked_exams", limit=3)


@pytest.mark.usefixtures("subscriptions_on")
def test_plan_manual_override_is_pro_only(sb, planner):
    calls = [
        ("post", "/api/study/plan/board/tasks", {"topic_id": str(uuid.uuid4()), "scheduled_date": "2026-12-20"}),
        ("patch", f"/api/study/plan/board/tasks/{uuid.uuid4()}/placement", {"scheduled_date": "2026-12-20", "position": 0}),
        ("delete", f"/api/study/plan/board/tasks/{uuid.uuid4()}", None),
    ]
    for method, path, body in calls:
        res = planner.request(method, path, json=body)
        _assert_limit(res, "plan_manual_override", limit=0)
    _make_pro(sb)
    for method, path, body in calls:
        assert planner.request(method, path, json=body).status_code == 200


# ─── flag off: nothing is limited, nothing is counted ─────────────────────────


@pytest.mark.usefixtures("subscriptions_off")
def test_flag_off_enforces_no_limit_anywhere(sb, practice, mocks, analysis, planner, monkeypatch):
    from app.api import ai
    from app.core import rate_limit

    monkeypatch.setattr(ai, "_chat", lambda body, user: {"reply": "ok"})
    chat = _client(ai.router)
    for i in range(25):
        assert practice.check(f"q{i}").status_code == 200
    for _ in range(4):
        assert mocks.start("full").status_code == 200
    rate_limit.reset()  # RATE-1: a month's mock starts, not a minute's
    for _ in range(6):
        assert mocks.start("short").status_code == 200
    assert mocks.start("adaptive").status_code == 200
    assert mocks.start("topic", test_kind="subject_25", section_id="s").status_code == 200
    for _ in range(7):
        assert chat.post("/api/ai/chat", json={"message": "hi"}).status_code == 200
    older = analysis.get("/api/study/mocks/attempts/old/analytics").json()
    assert older["response_classification"] and "analysis_locked" not in older
    assert analysis.get("/api/study/mocks/attempts/old/correction-tasks").status_code == 200
    assert planner.track(2).status_code == 200 and planner.tracked() == ["exam-2", "exam-1"]
    assert planner.post("/api/study/plan/board/tasks",
                        json={"topic_id": str(uuid.uuid4()), "scheduled_date": "2026-12-20"}).status_code == 200
    assert sb.db["plan_usage"] == []


# ─── expiry reminder ──────────────────────────────────────────────────────────


@pytest.mark.usefixtures("subscriptions_on")
def test_reminder_fires_once_per_period_inside_the_window_and_never_for_free(sb):
    from app.payments.expiry_reminder import send_expiry_reminders

    now = datetime(2026, 12, 19, 3, 30, tzinfo=UTC)

    def row(uid, status, days):
        return {"id": str(uuid.uuid4()), "user_id": uid, "status": status, "plan_id": PLAN_M,
                "current_period_end": (now + timedelta(days=days)).isoformat()}

    soon, far, gone, cancelled = row("u-soon", "active", 2), row("u-far", "active", 10), \
        row("u-gone", "active", -1), row("u-cancelled", "expired", 2)
    sb.db["user_subscriptions"] = [soon, far, gone, cancelled]
    sb.db["notification_alerts"] = []

    assert send_expiry_reminders(sb, now)["created"] == 1
    alerts = sb.db["notification_alerts"]
    assert [a["user_id"] for a in alerts] == ["u-soon"]
    assert alerts[0]["alert_type"] == "subscription_expiring" and alerts[0]["metadata"]["link"] == "/app/pricing"

    # Next day, same period: nothing new.
    assert send_expiry_reminders(sb, now + timedelta(days=1))["created"] == 0
    assert len(sb.db["notification_alerts"]) == 1

    # Renewed: a new period end is reminded again, in its own window.
    soon["current_period_end"] = (now + timedelta(days=32)).isoformat()
    assert send_expiry_reminders(sb, now + timedelta(days=1))["created"] == 0
    assert send_expiry_reminders(sb, now + timedelta(days=30))["created"] == 1
    assert {a["user_id"] for a in sb.db["notification_alerts"]} == {"u-soon"}


@pytest.mark.usefixtures("subscriptions_off")
def test_reminder_is_a_noop_with_subscriptions_off(sb):
    from app.payments.expiry_reminder import send_expiry_reminders

    sb.db["user_subscriptions"] = [_sub(days=2)]
    sb.db["notification_alerts"] = []
    assert send_expiry_reminders(sb)["created"] == 0 and sb.db["notification_alerts"] == []


def test_reminder_job_is_registered_daily_at_0900_ist():
    import inspect

    from app.notifications import scheduler

    assert "subscriptions:expiry_reminder" in scheduler._JOBS if hasattr(scheduler, "_JOBS") else True
    src = inspect.getsource(scheduler.start_scheduler)
    block = src[src.index('_wrap("subscriptions:expiry_reminder"'):]
    assert "CronTrigger(hour=3, minute=30, timezone=\"UTC\")" in block[:200]  # 09:00 IST
