"""ANALYTICS-1 — the writer, the browser endpoint, sign-up detection, the
admin metrics routes, the purge job and the PRIV-1 registry entry."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.analytics import events, metrics, purge, signup
from app.analytics.events import CLIENT_EVENTS, EVENTS, clean_props, record, record_daily
from app.core import rate_limit
from app.core.auth import get_current_user, get_optional_user, require_admin

UID = "11111111-1111-4111-8111-111111111111"


class _Query:
    def __init__(self, db: "FakeSB", table: str) -> None:
        self.db, self.table, self.op, self.payload, self.filters = db, table, "select", None, []

    def insert(self, payload):
        self.op, self.payload = "insert", payload
        return self

    def select(self, *_a, **_k):
        return self

    def delete(self):
        self.op = "delete"
        return self

    def eq(self, col, val):
        self.filters.append(lambda r: r.get(col) == val)
        return self

    def in_(self, col, vals):
        self.filters.append(lambda r: r.get(col) in vals)
        return self

    def lt(self, col, val):
        self.filters.append(lambda r: r.get(col) < val)
        return self

    def limit(self, _n):
        return self

    def execute(self):
        if self.db.fail:
            raise RuntimeError("database is down")
        rows = self.db.rows.setdefault(self.table, [])
        if self.op == "insert":
            rows.append({"created_at": datetime.now(UTC).isoformat(), **self.payload})
            return type("R", (), {"data": [self.payload]})()
        hit = [r for r in rows if all(f(r) for f in self.filters)]
        if self.op == "delete":
            self.db.rows[self.table] = [r for r in rows if r not in hit]
        return type("R", (), {"data": hit})()


class FakeSB:
    def __init__(self) -> None:
        self.rows: dict[str, list[dict]] = {}
        self.fail = False
        self.rpc_calls: list[tuple[str, dict]] = []
        self.rpc_data: dict[str, list[dict]] = {}

    def table(self, name: str) -> _Query:
        return _Query(self, name)

    def rpc(self, name: str, params: dict):
        self.rpc_calls.append((name, params))
        if self.fail:
            raise RuntimeError("database is down")
        return type("Q", (), {"execute": lambda _s: type("R", (), {"data": self.rpc_data.get(name, [])})()})()

    @property
    def events(self) -> list[dict]:
        return self.rows.get("product_events", [])


@pytest.fixture
def sb():
    return FakeSB()


@pytest.fixture(autouse=True)
def _clean_state():
    signup.reset()
    events.reset_daily()
    metrics.clear_cache()
    rate_limit._state.clear()
    yield
    rate_limit._state.clear()


# ── record ───────────────────────────────────────────────────────────────────

def test_record_stores_user_event_and_props_only(sb):
    assert record(sb, UID, "mock_started", {"kind": "full"}) is True
    assert [{k: v for k, v in r.items() if k != "created_at"} for r in sb.events] == [
        {"user_id": UID, "event": "mock_started", "props": {"kind": "full"}}
    ]
    assert record(sb, None, "signup_started", {"method": "phone"}) is True
    assert sb.events[1]["user_id"] is None


def test_record_never_raises_when_the_database_fails(sb):
    sb.fail = True
    assert record(sb, UID, "today_opened") is False

    class Exploding:
        def table(self, _name):
            raise ConnectionError("no route to host")

    assert record(Exploding(), UID, "today_opened") is False
    assert record(object(), UID, "today_opened") is False  # not even a client
    assert record(None, UID, "today_opened") is False


def test_record_drops_unknown_events_and_bad_props_without_raising(sb):
    assert record(sb, UID, "something_else") is False
    assert record(sb, UID, "mock_started", {"kind": "Full Mock!"}) is False
    assert record(sb, UID, "today_opened", {"note": "hello"}) is False
    assert record(sb, UID, "today_opened", "not a dict") is False
    assert sb.events == []


@pytest.mark.parametrize("key", ["phone", "email", "name", "full_name", "answer", "message", "otp", "ip"])
def test_props_reject_pii_keys_on_every_event(key):
    for event in EVENTS:
        with pytest.raises(ValueError):
            clean_props(event, {key: "x"})


@pytest.mark.parametrize("value", [
    "I could not log in", "a@b.co", "+919876543210", "9876543210 ", "x" * 41, "", "Phone", 5, True, ["a"], {"a": 1},
])
def test_props_reject_free_text_and_non_strings(value):
    with pytest.raises(ValueError):
        clean_props("onboarding_step_viewed", {"step": value})
    with pytest.raises(ValueError):
        clean_props("signed_up", {"method": value})


def test_props_accept_only_listed_keys_and_values():
    assert clean_props("signed_up", {"method": "guest_converted"}) == {"method": "guest_converted"}
    assert clean_props("onboarding_step_viewed", {"step": "target_exam"}) == {"step": "target_exam"}
    assert clean_props("otp_failed", {"reason": "invalid_code"}) == {"reason": "invalid_code"}
    assert clean_props("today_opened", None) == {}
    assert clean_props("today_opened", {"x": None}) == {}
    with pytest.raises(ValueError):
        clean_props("otp_failed", {"reason": "the code was wrong"})
    with pytest.raises(ValueError):
        clean_props("ai_message_sent", {"mode": "model", "prompt": "hi"})
    with pytest.raises(ValueError):
        clean_props("not_an_event", {})


def test_the_locked_event_names_exist_and_are_snake_case():
    locked = {
        "signed_up", "consent_accepted", "onboarding_step_viewed", "onboarding_completed",
        "target_exam_set", "plan_generated", "today_opened", "practice_started", "mock_started",
        "mock_submitted", "answer_submitted", "ai_message_sent", "trial_started",
        "upgrade_prompt_shown", "checkout_started", "payment_succeeded",
        "account_deletion_requested", "otp_requested", "otp_verified", "otp_failed",
    }
    assert locked <= set(EVENTS)
    assert all(name == name.lower() and " " not in name for name in EVENTS)
    assert CLIENT_EVENTS <= set(EVENTS)
    # What the server records itself can never be sent by the browser.
    assert not CLIENT_EVENTS & {"signed_up", "payment_succeeded", "mock_submitted", "trial_started",
                                "consent_accepted", "onboarding_completed", "ai_message_sent"}


def test_slug_squeezes_server_labels_into_shape():
    assert events.slug("Pro Monthly") == "pro_monthly"
    assert events.slug(None) == "other" and events.slug("!!!", "full") == "full"
    assert clean_props("mock_started", {"kind": events.slug("pyq_Section")}) == {"kind": "pyq_section"}


def test_record_daily_writes_once_per_user_per_day(sb):
    assert record_daily(sb, UID, "today_opened") is True
    assert record_daily(sb, UID, "today_opened") is False
    assert record_daily(sb, "someone-else", "today_opened") is True
    assert record_daily(sb, None, "today_opened") is False
    assert len(sb.events) == 2


# ── POST /api/events ─────────────────────────────────────────────────────────

@pytest.fixture
def client(sb, monkeypatch):
    from app.api import events as events_api

    monkeypatch.setattr(events_api, "get_supabase_admin", lambda: sb)
    app = FastAPI()
    app.include_router(events_api.router, prefix="/api")
    app.dependency_overrides[get_optional_user] = lambda: None
    return TestClient(app)


def test_signed_out_ui_event_is_stored_without_a_user(client, sb):
    res = client.post("/api/events", json={"event": "signup_started", "props": {"method": "phone"}})
    assert res.status_code == 204 and res.content == b""
    assert sb.events[0]["user_id"] is None and sb.events[0]["props"] == {"method": "phone"}


def test_signed_in_ui_event_carries_the_token_user_never_a_body_user(client, sb):
    client.app.dependency_overrides[get_optional_user] = lambda: {"id": UID}
    res = client.post("/api/events", json={"event": "onboarding_step_viewed", "props": {"step": "category"},
                                           "user_id": "someone-else"})
    assert res.status_code == 204 and sb.events[0]["user_id"] == UID


@pytest.mark.parametrize("event", ["signed_up", "payment_succeeded", "mock_submitted", "made_up_event", "today_opened"])
def test_allowlist_rejects_server_side_and_unknown_names(client, sb, event):
    res = client.post("/api/events", json={"event": event})
    assert res.status_code == 422 and res.json()["detail"] == {"code": "event_not_allowed"}
    assert sb.events == []


def test_bad_props_are_rejected(client, sb):
    for props in ({"step": "what is this step?"}, {"phone": "9876543210"}, {"step": "a", "extra": "b"}):
        res = client.post("/api/events", json={"event": "onboarding_step_viewed", "props": props})
        assert res.status_code == 422 and res.json()["detail"] == {"code": "props_not_allowed"}
    assert sb.events == []


def test_the_endpoint_is_rate_limited_per_caller(client, sb, monkeypatch):
    # The bucket refills one token a second, so on a slow runner 60 real requests
    # can earn a 61st. Hold the limiter's clock still while they are spent.
    monkeypatch.setattr(rate_limit, "time", SimpleNamespace(time=lambda: 1_000.0))
    for _ in range(60):
        assert client.post("/api/events", json={"event": "otp_requested"}).status_code == 204
    assert client.post("/api/events", json={"event": "otp_requested"}).status_code == 429
    # A faked X-Forwarded-For does not get a fresh allowance (RATE-1's shared client IP) ...
    faked = client.post("/api/events", json={"event": "otp_requested"}, headers={"X-Forwarded-For": "203.0.113.9"})
    assert faked.status_code == 429
    # ... another real address does.
    ok = client.post("/api/events", json={"event": "otp_requested"}, headers={"True-Client-IP": "203.0.113.9"})
    assert ok.status_code == 204


def test_a_database_failure_is_still_a_204(client, sb):
    sb.fail = True
    assert client.post("/api/events", json={"event": "otp_verified"}).status_code == 204


# ── sign-up detection ────────────────────────────────────────────────────────

def _user(**kw):
    return {"id": UID, "is_anonymous": False, "phone": "+910000000000",
            "claims": {"app_metadata": {"provider": "phone"}}, **kw}


def test_new_phone_and_google_accounts_are_recorded_once(sb):
    assert signup.note_session(sb, _user(), profile_created=True) == "signed_up"
    assert sb.events[0]["props"] == {"method": "phone"}
    assert signup.note_session(sb, _user(), profile_created=False) is None  # remembered in process
    signup.reset()                                                           # another worker / a restart
    assert signup.note_session(sb, _user(), profile_created=False) is None  # the stored row says done
    assert len(sb.events) == 1

    google = _user(id="g-1", phone=None, claims={"app_metadata": {"provider": "google"}})
    signup.note_session(sb, google, profile_created=True)
    assert sb.events[-1]["props"] == {"method": "google"}
    assert signup.signup_method({"phone": None, "claims": {}}) == "google"
    assert signup.signup_method({"phone": "+91", "claims": {}}) == "phone"


def test_a_guest_who_links_an_identity_is_guest_converted(sb):
    guest = _user(is_anonymous=True, phone=None, claims={})
    assert signup.note_session(sb, guest, profile_created=True) == "guest_started"
    assert signup.note_session(sb, guest, profile_created=False) is None
    signup.reset()
    assert signup.note_session(sb, guest, profile_created=False) is None     # still one guest_started
    # Same user id, now permanent; the profile already exists.
    assert signup.note_session(sb, _user(), profile_created=False) == "signed_up"
    assert [(e["event"], e["props"]) for e in sb.events] == [
        ("guest_started", {}), ("signed_up", {"method": "guest_converted"}),
    ]


def test_an_account_older_than_the_feature_is_not_a_sign_up(sb):
    old = (datetime.now(UTC) - timedelta(days=200)).isoformat()
    assert signup.note_session(sb, _user(), profile_created=False, profile_created_at=old) is None
    assert sb.events == []


def test_a_profile_another_route_created_moments_ago_still_counts(sb):
    recent = (datetime.now(UTC) - timedelta(minutes=2)).isoformat().replace("+00:00", "Z")
    assert signup.note_session(sb, _user(), profile_created=False, profile_created_at=recent) == "signed_up"


def test_sign_up_detection_never_raises(sb):
    sb.fail = True
    assert signup.note_session(sb, _user(), profile_created=True) is None
    assert signup.note_session(None, _user(), profile_created=True) is None
    assert signup.note_session(sb, {}, profile_created=True) is None


# ── admin metrics ────────────────────────────────────────────────────────────

@pytest.fixture
def admin(sb, monkeypatch):
    from app.api import admin_metrics

    monkeypatch.setattr(admin_metrics, "get_supabase_admin", lambda: sb)
    app = FastAPI()
    app.include_router(admin_metrics.router, prefix="/api")
    app.dependency_overrides[require_admin] = lambda: {"id": "admin", "role": "admin"}
    return TestClient(app)


def test_funnel_adds_shares_of_sign_ups_and_is_cached_for_ten_minutes(admin, sb, monkeypatch):
    sb.rpc_data["product_metrics_funnel"] = [
        {"step": "signed_up", "step_order": 2, "total": 40},
        {"step": "signup_started", "step_order": 1, "total": 100},
        {"step": "consent_accepted", "step_order": 3, "total": 30},
        {"step": "first_practice_or_mock", "step_order": 7, "total": 10},
    ]
    body = admin.get("/api/admin/metrics/funnel?days=7").json()
    assert body["days"] == 7 and body["computed_at"]
    assert body["rows"] == [
        {"step": "signup_started", "total": 100, "share_of_signups": None},
        {"step": "signed_up", "total": 40, "share_of_signups": 1.0},
        {"step": "consent_accepted", "total": 30, "share_of_signups": 0.75},
        {"step": "first_practice_or_mock", "total": 10, "share_of_signups": 0.25},
    ]
    admin.get("/api/admin/metrics/funnel?days=7")
    assert sb.rpc_calls == [("product_metrics_funnel", {"p_days": 7})]          # second read came from cache
    admin.get("/api/admin/metrics/funnel?days=30")
    assert sb.rpc_calls[-1] == ("product_metrics_funnel", {"p_days": 30})      # a different window is its own entry

    clock = metrics.time.time()
    monkeypatch.setattr(metrics.time, "time", lambda: clock + metrics.CACHE_TTL_S + 1)
    admin.get("/api/admin/metrics/funnel?days=7")
    assert len(sb.rpc_calls) == 3
    assert metrics.CACHE_TTL_S == 600


def test_funnel_accepts_only_7_or_30_days(admin):
    assert admin.get("/api/admin/metrics/funnel?days=14").status_code == 422


def test_daily_and_retention_shapes(admin, sb):
    sb.rpc_data["product_metrics_daily"] = [{"day": "2026-12-22", "signups": 3, "otp_requested": None}]
    sb.rpc_data["product_metrics_retention"] = [
        {"cohort_week": "2026-12-14", "signups": 10, "d1_due": 10, "d1_active": 4, "d7_due": 5, "d7_active": 1,
         "d30_due": 0, "d30_active": 0},
    ]
    daily = admin.get("/api/admin/metrics/daily?days=30").json()
    assert daily["rows"] == [{"day": "2026-12-22", "signups": 3, "otp_requested": 0}]
    row = admin.get("/api/admin/metrics/retention").json()["rows"][0]
    assert (row["d1_share"], row["d7_share"], row["d30_share"]) == (0.4, 0.2, None)  # not due yet is not 0%
    assert sb.rpc_calls[-1] == ("product_metrics_retention", {"p_weeks": 8})


def test_a_failing_query_is_a_503_and_is_not_cached(admin, sb):
    sb.fail = True
    res = admin.get("/api/admin/metrics/daily")
    assert res.status_code == 503 and res.json()["detail"] == {"code": "metrics_unavailable"}
    sb.fail = False
    assert admin.get("/api/admin/metrics/daily").status_code == 200


def test_metrics_routes_refuse_learners_and_signed_out_callers():
    import server

    client = TestClient(server.app)
    for path in ("/api/admin/metrics/funnel", "/api/admin/metrics/daily", "/api/admin/metrics/retention"):
        assert client.get(path).status_code in (401, 403)
    server.app.dependency_overrides[get_current_user] = lambda: {"id": UID, "role": "user"}
    try:
        for path in ("/api/admin/metrics/funnel", "/api/admin/metrics/daily", "/api/admin/metrics/retention"):
            assert client.get(path).status_code == 403
    finally:
        server.app.dependency_overrides.pop(get_current_user, None)


# ── purge ────────────────────────────────────────────────────────────────────

def test_purge_deletes_rows_older_than_13_months_and_keeps_the_rest(sb):
    now = datetime(2026, 12, 23, tzinfo=UTC)
    ages = {"fresh": 1, "a_year": 365, "just_inside": purge.RETENTION_DAYS - 1, "just_past": purge.RETENTION_DAYS + 1,
            "two_years": 730}
    sb.rows["product_events"] = [
        {"event": name, "created_at": (now - timedelta(days=days)).isoformat()} for name, days in ages.items()
    ]
    assert purge.purge_old_events(sb, now) == 2
    assert {r["event"] for r in sb.events} == {"fresh", "a_year", "just_inside"}
    assert 395 <= purge.RETENTION_DAYS <= 400   # 13 months


def test_purge_is_a_scheduled_daily_job():
    from app.notifications import scheduler

    assert "analytics:product_events_purge" in scheduler.JOBS


# ── PRIV-1 ───────────────────────────────────────────────────────────────────

def test_product_events_are_exported_and_erased_with_the_account():
    from app.privacy.user_data_registry import DELETE, REGISTRY

    entry = next(e for e in REGISTRY if e.table == "product_events")
    assert entry.columns == ("user_id",) and entry.policy == DELETE
