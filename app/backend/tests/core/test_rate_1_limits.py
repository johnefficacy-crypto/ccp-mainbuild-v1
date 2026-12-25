"""RATE-1: the limiter itself, and one route per limit group."""
from __future__ import annotations

import inspect

import pytest
from fastapi import HTTPException
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from starlette.requests import Request

from app.core import rate_limit
from app.core.auth import get_current_user

USER = {"id": "11111111-1111-4111-8111-111111111111", "role": "user", "is_anonymous": False}


class Clock:
    def __init__(self, now: float = 1_000_000.0) -> None:
        self.now = now

    def time(self) -> float:
        return self.now

    def tick(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def clock(monkeypatch) -> Clock:
    c = Clock()
    monkeypatch.setattr(rate_limit.time, "time", c.time)
    return c


def _request(headers: dict[str, str] | None = None, peer: str | None = "10.0.0.9") -> Request:
    raw = [(k.lower().encode(), v.encode()) for k, v in (headers or {}).items()]
    scope = {"type": "http", "method": "GET", "path": "/", "headers": raw, "query_string": b""}
    if peer:
        scope["client"] = (peer, 5555)
    return Request(scope)


def _limited(call) -> HTTPException:
    with pytest.raises(HTTPException) as exc:
        call()
    return exc.value


# ── the limiter ──────────────────────────────────────────────────────────────

def test_bucket_allows_the_burst_then_refuses_then_refills(clock):
    rate_limit.configure("t.refill", per_minute=6)  # one token every 10 s
    for _ in range(6):
        rate_limit.enforce("u1", "t.refill")
    assert _limited(lambda: rate_limit.enforce("u1", "t.refill")).status_code == 429

    clock.tick(9.0)  # not yet a whole token
    _limited(lambda: rate_limit.enforce("u1", "t.refill"))
    clock.tick(1.5)
    rate_limit.enforce("u1", "t.refill")  # exactly one came back
    _limited(lambda: rate_limit.enforce("u1", "t.refill"))

    clock.tick(600.0)  # a long wait never banks more than the burst
    for _ in range(6):
        rate_limit.enforce("u1", "t.refill")
    _limited(lambda: rate_limit.enforce("u1", "t.refill"))


def test_burst_can_differ_from_the_rate(clock):
    rate_limit.configure("t.burst", per_minute=60, burst=2)
    rate_limit.enforce("u1", "t.burst")
    rate_limit.enforce("u1", "t.burst")
    _limited(lambda: rate_limit.enforce("u1", "t.burst"))
    clock.tick(1.0)
    rate_limit.enforce("u1", "t.burst")


def test_users_and_routes_have_separate_buckets(clock):
    rate_limit.configure("t.a", per_minute=1)
    rate_limit.configure("t.b", per_minute=1)
    rate_limit.enforce("u1", "t.a")
    rate_limit.enforce("u2", "t.a")
    rate_limit.enforce("u1", "t.b")
    _limited(lambda: rate_limit.enforce("u1", "t.a"))


def test_429_has_the_one_shape_and_a_retry_after_header(clock):
    rate_limit.configure("t.shape", per_minute=6)
    for _ in range(6):
        rate_limit.enforce("u1", "t.shape")
    err = _limited(lambda: rate_limit.enforce("u1", "t.shape"))
    assert err.status_code == 429
    assert err.detail == {"code": "rate_limited", "retry_after_s": 10}
    assert err.headers == {"Retry-After": "10"}

    clock.tick(7.2)  # 2.8 s left: rounded up, never 0
    err = _limited(lambda: rate_limit.enforce("u1", "t.shape"))
    assert err.detail["retry_after_s"] == 3 and err.headers["Retry-After"] == "3"


def test_unknown_route_or_missing_user_is_not_limited(clock):
    for _ in range(500):
        rate_limit.enforce("u1", "t.not_configured")
        rate_limit.enforce("", "ai.chat")


def test_two_true_client_ips_get_separate_buckets(clock):
    rate_limit.configure("t.ip", per_minute=2)
    a = {"True-Client-IP": "203.0.113.7"}
    rate_limit.enforce_ip(_request(a, peer="10.0.0.1"), "t.ip")
    rate_limit.enforce_ip(_request(a, peer="10.0.0.2"), "t.ip")  # another proxy, same client
    err = _limited(lambda: rate_limit.enforce_ip(_request(a), "t.ip"))
    assert err.detail["code"] == "rate_limited" and "Retry-After" in err.headers
    # Another client behind the same proxy is not affected.
    rate_limit.enforce_ip(_request({"True-Client-IP": "198.51.100.4"}), "t.ip")


def test_a_faked_x_forwarded_for_does_not_change_the_bucket(clock):
    rate_limit.configure("t.spoof", per_minute=2)
    real = {"True-Client-IP": "203.0.113.7"}
    for i in range(2):
        rate_limit.enforce_ip(_request({**real, "X-Forwarded-For": f"192.0.2.{i}, 104.22.17.40"}), "t.spoof")
    _limited(lambda: rate_limit.enforce_ip(_request({**real, "X-Forwarded-For": "192.0.2.99"}), "t.spoof"))

    # Nor when it is the only header: the socket peer is the key.
    for i in range(2):
        rate_limit.enforce_ip(_request({"X-Forwarded-For": f"192.0.2.{i}"}), "t.spoof")
    _limited(lambda: rate_limit.enforce_ip(_request({"X-Forwarded-For": "192.0.2.99"}), "t.spoof"))


def test_client_ip_order_is_true_client_ip_then_cf_connecting_ip_then_peer(clock):
    both = {"True-Client-IP": "203.0.113.7", "CF-Connecting-IP": "203.0.113.8"}
    assert rate_limit.client_ip(_request(both)) == "203.0.113.7"
    assert rate_limit.client_ip(_request({"CF-Connecting-IP": "203.0.113.8"})) == "203.0.113.8"
    assert rate_limit.client_ip(_request({"True-Client-IP": " "}, peer="192.0.2.5")) == "192.0.2.5"
    rate_limit.configure("t.peer", per_minute=1)
    rate_limit.enforce_ip(_request(peer="192.0.2.5"), "t.peer")
    _limited(lambda: rate_limit.enforce_ip(_request(peer="192.0.2.5"), "t.peer"))
    rate_limit.enforce_ip(_request(peer="192.0.2.6"), "t.peer")
    # No address at all: nothing to key on, so not limited (and no crash).
    rate_limit.enforce_ip(_request(peer=None), "t.peer")
    rate_limit.enforce_ip(_request(peer=None), "t.peer")


def test_a_user_id_and_an_ip_never_share_a_bucket(clock):
    rate_limit.configure("t.mix", per_minute=1)
    rate_limit.enforce("203.0.113.7", "t.mix")
    rate_limit.enforce_ip(_request({"True-Client-IP": "203.0.113.7"}), "t.mix")


def test_idle_buckets_are_evicted_on_a_lazy_sweep(clock):
    rate_limit.configure("t.evict", per_minute=5)
    for i in range(200):
        rate_limit.enforce(f"u{i}", "t.evict")
    assert rate_limit.bucket_count() == 200

    clock.tick(rate_limit.IDLE_EVICT_S - 30)
    rate_limit.enforce("busy", "t.evict")  # sweeps; nothing is idle long enough yet
    assert rate_limit.bucket_count() == 201

    clock.tick(120)
    rate_limit.enforce("busy", "t.evict")  # the 200 idle ones go, the busy one stays
    assert rate_limit.bucket_count() == 1

    # An evicted caller simply starts with a full bucket again.
    for _ in range(5):
        rate_limit.enforce("u0", "t.evict")
    _limited(lambda: rate_limit.enforce("u0", "t.evict"))


def test_locked_limits():
    cfg = rate_limit._ROUTE_CONFIG
    expected = {
        "community.post": 10, "community.vote": 10, "community.report": 10,
        "mock.start": 10, "mock.answer": 120, "mock.submit": 10, "ai.chat": 10,
        "study.write": 60, "upload": 10, "profile.write": 30,
        "eligibility.recompute": 10, "onboarding.guest": 20, "public.read.catalog": 60,
        "public.read.community": 60, "public.read.marketplace": 60,
    }
    for route, per_minute in expected.items():
        assert cfg[route] == (per_minute, per_minute), route
    # Unchanged by RATE-1.
    assert cfg["reminders.write"] == (30, 30) and cfg["essay_blocks.write"] == (60, 60)


def test_autosave_every_two_seconds_is_never_limited(clock):
    for _ in range(1800):  # an hour of saves
        rate_limit.enforce("u1", "mock.answer")
        clock.tick(2.0)


# ── routes ───────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def app():
    import server

    return server.app


@pytest.fixture
def client(app, clock):
    app.dependency_overrides[get_current_user] = lambda: dict(USER)
    try:
        # raise_server_exceptions=False: with no database behind it an allowed
        # call may fail in the handler; what matters is that it was let through.
        yield TestClient(app, raise_server_exceptions=False)
    finally:
        app.dependency_overrides.pop(get_current_user, None)


ID = "22222222-2222-4222-8222-222222222222"
BAD = {"__not_a_field__": 1}

# (group, limit, method, path, json) — one route per limit group. Bodies are
# deliberately invalid where the route has one, so an allowed call stops at
# validation (422) and never reaches the database.
GROUP_ROUTES = [
    ("community.post", 10, "POST", f"/api/community/channels/{ID}/threads", BAD),
    ("community.vote", 10, "POST", f"/api/community/channels/{ID}/threads/{ID}/vote", BAD),
    ("community.report", 10, "POST", f"/api/community/channels/{ID}/threads/{ID}/report", BAD),
    ("community.member", 10, "POST", "/api/community/partner/invite", BAD),
    ("community.member", 10, "PUT", "/api/community/partner/preferences", BAD),
    ("community.partner_match", 30, "GET", "/api/community/partner/candidates", None),
    ("mock.start", 10, "POST", "/api/study/mocks/attempts/start", BAD),
    ("mock.answer", 120, "POST", f"/api/study/mocks/attempts/{ID}/answer", BAD),
    ("mock.submit", 10, "POST", f"/api/study/current-affairs/attempts/{ID}/submit", BAD),
    ("ai.chat", 10, "POST", "/api/ai/chat", BAD),
    ("study.write", 60, "POST", "/api/notes", {"title": 5, "body": []}),
    ("upload", 10, "POST", "/api/library/upload-url", BAD),
    ("profile.write", 30, "POST", "/api/profile/certifications", BAD),
    ("eligibility.recompute", 10, "POST", "/api/profile/recompute-eligibility", None),
    ("compute", 10, "POST", "/api/reports", BAD),
    ("payments.write", 10, "POST", f"/api/marketplace/resources/{ID}/refund-request", BAD),
    ("account.write", 10, "POST", "/api/me/delete", BAD),
    ("learner.write", 60, "POST", "/api/tracker", BAD),
]


@pytest.mark.parametrize("group,limit,method,path,body", GROUP_ROUTES, ids=[g[0] for g in GROUP_ROUTES])
def test_the_call_after_the_limit_is_refused(client, group, limit, method, path, body):
    assert rate_limit._ROUTE_CONFIG[group][0] == limit
    for i in range(limit):
        res = client.request(method, path, json=body)
        assert res.status_code != 429, f"call {i + 1} of {limit} was limited"
    res = client.request(method, path, json=body)
    assert res.status_code == 429
    detail = res.json()["detail"]
    assert set(detail) == {"code", "retry_after_s"} and detail["code"] == "rate_limited"
    assert detail["retry_after_s"] >= 1
    assert res.headers["Retry-After"] == str(detail["retry_after_s"])


IP_ROUTES = [
    ("onboarding.guest", 20, "POST", "/api/profile/onboarding-answer", BAD),
    ("public.write", 20, "POST", "/api/copyright/submit", BAD),
    ("public.write", 20, "POST", "/api/account/deletion/reauth", {"phone": 5, "email": 5}),
    ("public.read.community", 60, "GET", "/api/community/threads?limit=not-a-number", None),
    ("public.read.marketplace", 60, "GET", "/api/marketplace/resources?limit=not-a-number", None),
    ("public.read.catalog", 60, "GET", "/api/blogs?limit=not-a-number", None),
]


@pytest.mark.parametrize("group,limit,method,path,body", IP_ROUTES, ids=[f"{g[0]}:{g[3].split('?')[0]}" for g in IP_ROUTES])
def test_signed_out_routes_are_limited_per_ip(app, clock, group, limit, method, path, body):
    anon = TestClient(app, raise_server_exceptions=False)
    mine = {"True-Client-IP": "203.0.113.50"}
    for i in range(limit):
        assert anon.request(method, path, json=body, headers=mine).status_code != 429, i
    res = anon.request(method, path, json=body, headers=mine)
    assert res.status_code == 429
    assert res.json()["detail"]["code"] == "rate_limited" and res.headers["Retry-After"]
    # Someone else, behind the same proxy, is not affected.
    other = {"True-Client-IP": "198.51.100.77"}
    assert anon.request(method, path, json=body, headers=other).status_code != 429


def test_per_user_limits_do_not_cross_users(app, clock):
    client = TestClient(app, raise_server_exceptions=False)
    try:
        app.dependency_overrides[get_current_user] = lambda: {**USER, "id": "user-a"}
        for _ in range(10):
            assert client.post("/api/ai/chat", json=BAD).status_code != 429
        assert client.post("/api/ai/chat", json=BAD).status_code == 429
        app.dependency_overrides[get_current_user] = lambda: {**USER, "id": "user-b"}
        assert client.post("/api/ai/chat", json=BAD).status_code != 429
    finally:
        app.dependency_overrides.pop(get_current_user, None)


def test_autosave_route_at_one_save_every_two_seconds_is_never_limited(client, clock):
    path = f"/api/study/mocks/attempts/{ID}/answer"
    for _ in range(300):  # ten minutes of autosave
        assert client.post(path, json=BAD).status_code != 429
        clock.tick(2.0)


def test_eligibility_recompute_limits_learners_only(client, clock, monkeypatch):
    from app.api import eligibility

    monkeypatch.setattr(eligibility, "get_current_user", lambda creds: dict(USER))
    monkeypatch.setattr(eligibility, "_is_service_role", lambda token: token == "service")
    learner = {"Authorization": "Bearer learner"}
    for _ in range(10):
        assert client.post("/api/eligibility/recompute", json={}, headers=learner).status_code != 429
    assert client.post("/api/eligibility/recompute", json={}, headers=learner).status_code == 429
    # The service-role path (the cron worker) is not limited.
    for _ in range(15):
        res = client.post("/api/eligibility/recompute", json={"user_id": USER["id"]}, headers={"Authorization": "Bearer service"})
        assert res.status_code != 429


# ── inventory: no learner write or signed-out route without a decision ───────

# Routes with no limiter dependency, each for a stated reason.
EXEMPT = {
    ("GET", "/"): "monitoring probe, no database",
    ("GET", "/api/health"): "monitoring probe, no database",
    ("POST", "/api/payments/webhook"): "Razorpay server-to-server, signature-verified",
    ("POST", "/api/marketplace/webhook"): "Razorpay server-to-server, signature-verified",
    ("POST", "/api/exam-intelligence/exams/{slug}/trap-drill/attempts"): "retired, always 410",
    ("POST", "/api/community/spaces/{space_id}/channels"): "3 per 7 days (COMM-1)",
    ("POST", "/api/community/groups"): "3 per 7 days (COMM-1)",
    ("POST", "/api/notifications/unsubscribe"): "own per-IP guard, 120/min (EMAIL-1)",
    ("GET", "/api/notifications/unsubscribe"): "own per-IP guard, 120/min (EMAIL-1)",
    ("POST", "/api/eligibility/recompute"): "enforce() inline, after the service-role branch",
    ("POST", "/api/essay-brainstorm-blocks"): "enforce() inline (essay_blocks.write)",
    ("PATCH", "/api/essay-brainstorm-blocks/{block_id}"): "enforce() inline (essay_blocks.write)",
    ("DELETE", "/api/essay-brainstorm-blocks/{block_id}"): "enforce() inline (essay_blocks.write)",
    ("POST", "/api/reminders"): "enforce() inline (reminders.write)",
    ("PUT", "/api/reminders/{reminder_id}"): "enforce() inline (reminders.write)",
    ("DELETE", "/api/reminders/{reminder_id}"): "enforce() inline (reminders.write)",
}
INLINE = {k for k, why in EXEMPT.items() if why.startswith("enforce() inline")}


def _dependency_names(dependant, out: list) -> list:
    for sub in dependant.dependencies:
        out.append(sub.call)
        _dependency_names(sub, out)
    return out


def _is_admin(route: APIRoute, calls: list) -> bool:
    names = {getattr(c, "__name__", "") for c in calls}
    module = inspect.unwrap(route.endpoint).__module__
    if route.path == "/api/copyright/submit":
        return False  # the one public route in an admin module
    return "/admin" in route.path or "admin" in module or bool(names & {"require_admin", "require_super_admin"})


def _limit_of(calls: list):
    found = [c.rate_limit for c in calls if getattr(c, "__module__", "") == rate_limit.__name__ and hasattr(c, "rate_limit")]
    return found[0] if found else None


def test_every_learner_write_and_signed_out_route_has_a_limit_or_a_reason(app):
    undecided, stale = [], set(EXEMPT)
    for route in app.routes:
        if not isinstance(route, APIRoute):
            continue
        calls = _dependency_names(route.dependant, [])
        if _is_admin(route, calls):
            assert _limit_of(calls) is None, f"admin route is limited: {route.path}"
            continue
        signed_in = get_current_user in calls
        for method in route.methods - {"HEAD", "OPTIONS"}:
            if method == "GET" and signed_in:
                continue  # signed-in reads are out of scope
            key = (method, route.path)
            limit = _limit_of(calls)
            if key in EXEMPT:
                stale.discard(key)
                assert limit is None, f"{key} is exempt but also limited"
                if key in INLINE:
                    src = inspect.getsource(inspect.unwrap(route.endpoint))
                    assert "rate_limit_enforce(" in src, key
                continue
            if limit is None:
                undecided.append(key)
                continue
            kind, group = limit
            assert group in rate_limit._ROUTE_CONFIG, (key, group)
            if not signed_in:
                assert kind in {"ip", "user_or_ip"}, f"{key}: a signed-out route needs a per-IP limit"
    assert not undecided, f"add a limit (app.core.rate_limit) or an EXEMPT reason for: {undecided}"
    assert not stale, f"EXEMPT lists routes that no longer exist: {stale}"
