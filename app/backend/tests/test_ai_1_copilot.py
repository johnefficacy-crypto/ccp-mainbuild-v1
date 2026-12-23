"""AI-1 — a real model behind the AI copilot, with quota, cost cap and a safe
fallback. The Anthropic SDK is always mocked: no test makes a network call."""
from __future__ import annotations

import json
from pathlib import Path
import logging
import threading
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.ai import copilot_adapter
from app.api import ai
from app.core import rate_limit
from app.core.auth import get_current_user
from app.payments import entitlement, plan_limits
from tests.persona_questions._stub import SBStub, _RpcCall

UTC = timezone.utc
UID = "11111111-1111-1111-1111-111111111111"
OTHER = "22222222-2222-2222-2222-222222222222"
PLAN_M = "aaaaaaaa-0000-0000-0000-000000000001"
PHONE, EMAIL, NAME, DOB = "919876543210", "asha.rao@example.com", "Asha Rao", "1999-04-17"
USER = {"id": UID, "email": EMAIL, "name": NAME, "phone": PHONE, "role": "user",
        "is_anonymous": False, "permissions": []}


class Stub(SBStub):
    def __init__(self, db=None):
        super().__init__(db)
        self._lock = threading.Lock()

    def rpc(self, name, params=None):
        params = params or {}
        if name in ("plan_usage_consume", "plan_usage_release"):
            with self._lock:
                rows = self.db.setdefault("plan_usage", [])
                key = (params["p_user_id"], params["p_feature"], params["p_period_key"])
                row = next((r for r in rows if (r["user_id"], r["feature"], r["period_key"]) == key), None)
                if row is None:
                    row = {"user_id": key[0], "feature": key[1], "period_key": key[2], "count": 0}
                    rows.append(row)
                amount = params.get("p_amount", 1)
                if name == "plan_usage_release":
                    row["count"] = max(0, row["count"] - amount)
                    return _RpcCall(None)
                if row["count"] + amount <= params["p_limit"]:
                    row["count"] += amount
                    return _RpcCall([{"allowed": True, "used": row["count"]}])
                return _RpcCall([{"allowed": False, "used": row["count"]}])
        return super().rpc(name, params)


class FakeClient:
    """Stands in for ``anthropic.Anthropic``: records every request."""

    def __init__(self, text="Start with one Quant topic today.", *, error=None, tokens=(1200, 300),
                 stop_reason="end_turn"):
        self.calls: list[dict] = []
        self.messages = SimpleNamespace(create=self._create)
        self._text, self._error, self._tokens, self._stop = text, error, tokens, stop_reason

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        if self._error:
            raise self._error
        return SimpleNamespace(
            content=[SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text=self._text)],
            usage=SimpleNamespace(input_tokens=self._tokens[0], output_tokens=self._tokens[1]),
            stop_reason=self._stop,
        )


@pytest.fixture
def sb(monkeypatch, subscriptions_on):
    stub = Stub({
        "ai_conversations": [], "ai_messages": [], "plan_usage": [], "user_subscriptions": [],
        "subscription_plans": [{"id": PLAN_M, "plan_code": "pro_monthly"}],
        "profiles": [
            {"id": UID, "full_name": NAME, "phone": PHONE, "email": EMAIL, "date_of_birth": DOB,
             "category": "OBC", "target_exam": "e1"},
            {"id": OTHER, "full_name": "Other Person", "phone": "910000000000", "date_of_birth": "1990-01-01",
             "category": "SC"},
        ],
        "aspirant_preferences": [{"user_id": UID, "target_exams": ["ssc-cgl", "rbi-grade-b"]},
                                 {"user_id": OTHER, "target_exams": ["upsc-cse"]}],
        "aspirant_reservations": [{"user_id": UID, "category": "OBC-NCL"}],
        "aspirant_education": [{"user_id": UID, "level": "Graduate", "is_completed": True},
                               {"user_id": UID, "level": "12th", "is_completed": True},
                               {"user_id": OTHER, "level": "Post Graduate", "is_completed": True}],
        "exams": [{"slug": "ssc-cgl", "name": "SSC CGL"}, {"slug": "rbi-grade-b", "name": "RBI Grade B"},
                  {"slug": "upsc-cse", "name": "UPSC CSE"}],
    })
    for mod in (ai, entitlement, plan_limits):
        monkeypatch.setattr(mod, "get_supabase_admin", lambda: stub)
    monkeypatch.setattr(ai, "get_all_eligibility_results", lambda uid, _sb: [
        {"is_eligible": True, "is_conditional": False, "fail_reasons": [],
         "posts": {"post_name": "Assistant Section Officer",
                   "recruitments": {"name": "SSC CGL", "year": 2026, "organizations": {"name": "SSC"}}}},
        {"is_eligible": False, "is_conditional": False,
         "fail_reasons": ["Age above the upper limit", f"Born {DOB}, after the cut-off"],
         "posts": {"post_name": "Officer Grade B",
                   "recruitments": {"name": "RBI Grade B", "year": 2026, "organizations": {"name": "RBI"}}}},
    ] if uid == UID else [])
    for var in ("AI_MODEL", "AI_MAX_TOKENS", "AI_DAILY_MSG_CAP", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(var, raising=False)
    return stub


@pytest.fixture
def model(monkeypatch):
    """A configured key and a fake SDK client; returns the client."""
    client = FakeClient()
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-not-real")
    monkeypatch.setattr(copilot_adapter, "_default_client", lambda: client)
    return client


def _client(user=USER):
    app = FastAPI()
    app.include_router(ai.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: user
    return TestClient(app)


def _send(message="How should I plan this week?", **body):
    return _client().post("/api/ai/chat", json={"message": message, **body})


def _used(sb):
    return sum(r["count"] for r in sb.db["plan_usage"] if r["feature"] == "ai_msg" and r["user_id"] == UID)


# ─── model reply ──────────────────────────────────────────────────────────────


def test_model_reply_is_stored_with_the_same_response_shape(sb, model):
    res = _send()
    assert res.status_code == 200, res.text
    body = res.json()
    assert set(body) == {"conversation_id", "reply", "user_message"}
    assert set(body["reply"]) == {"id", "conversation_id", "role", "content", "model", "confidence", "is_flagged",
                                  "flag_reason", "prompt_id", "metadata", "created_at"}
    assert body["reply"]["content"] == "Start with one Quant topic today."
    assert body["reply"]["model"] == "claude-haiku-5-5" and body["reply"]["role"] == "assistant"
    assert body["user_message"]["content"] == "How should I plan this week?"
    assert [m["role"] for m in sb.db["ai_messages"]] == ["user", "assistant"]
    assert sb.db["ai_conversations"][0]["message_count"] == 2
    assert _used(sb) == 1


def test_request_uses_env_model_max_tokens_and_a_20s_timeout(sb, model, monkeypatch):
    _send()
    call = model.calls[0]
    assert call["model"] == "claude-haiku-5-5" and call["max_tokens"] == 800 and call["timeout"] == 20.0
    assert "stream" not in call and "temperature" not in call and "tools" not in call
    assert call["system"][0]["text"] == copilot_adapter.SYSTEM_PROMPT

    monkeypatch.setenv("AI_MODEL", "claude-sonnet-5-5")
    monkeypatch.setenv("AI_MAX_TOKENS", "400")
    res = _send()
    assert model.calls[1]["model"] == "claude-sonnet-5-5" and model.calls[1]["max_tokens"] == 400
    assert "thinking" not in model.calls[1]
    assert res.json()["reply"]["model"] == "claude-sonnet-5-5"


def test_telemetry_is_stored_on_the_message_and_logged(sb, model, caplog):
    with caplog.at_level(logging.INFO, logger="career_copilot.api.ai"):
        llm = _send().json()["reply"]["metadata"]["llm"]
    assert llm["provider"] == "anthropic" and llm["model"] == "claude-haiku-5-5"
    assert llm["prompt_version"] == "ai-1.0" and llm["status"] == "ok"
    assert llm["tokens_in"] == 1200 and llm["tokens_out"] == 300
    assert llm["cost_usd"] == pytest.approx(1200 * 0.10 / 1e6 + 300 * 0.50 / 1e6)
    assert isinstance(llm["latency_ms"], int) and "text" not in llm
    line = next(r.getMessage() for r in caplog.records if "ai_chat_reply" in r.getMessage())
    for part in ("provider=anthropic", "model=claude-haiku-5-5", "tokens_in=1200", "tokens_out=300",
                 "cost_usd=", "latency_ms=", "status=ok"):
        assert part in line
    assert "How should I plan" not in line  # no message text in logs


def test_price_table_and_unknown_model_cost():
    assert copilot_adapter.estimate_cost_usd("claude-haiku-5-5", 1_000_000, 1_000_000) == pytest.approx(0.60)
    assert copilot_adapter.estimate_cost_usd("claude-sonnet-5-5", 1_000_000, 0) == pytest.approx(2.00)
    # An unlisted model is costed at the dearest listed rate, never as free.
    assert copilot_adapter.estimate_cost_usd("some-future-model", 1_000_000, 1_000_000) == pytest.approx(24.00)


# ─── context: only what the reply needs ───────────────────────────────────────


def test_exam_links_point_to_exam_intelligence_route(sb, model):
    """AI-1-FIX1: /app/exams/:slug redirects to a recruitment page, which has
    nothing for an exam slug. The exam page is the Exam Intelligence detail
    route, and that route must still exist in the frontend route table."""
    _send()
    context = json.loads(model.calls[0]["system"][1]["text"].split("\n")[1])
    paths = [exam["app_path"] for exam in context["target_exams"]]
    assert paths == ["/app/exam-intelligence/exams/ssc-cgl", "/app/exam-intelligence/exams/rbi-grade-b"]
    assert not any(p.startswith("/app/exams/") for p in paths)

    routes = Path(__file__).resolve().parents[2] / "frontend" / "src" / "routes" / "appRoutes.jsx"
    assert '<Route path="/app/exam-intelligence/exams/:slug"' in routes.read_text(encoding="utf-8")


def test_context_has_the_allowed_facts_and_no_personal_identifiers(sb, model):
    _send()
    payload = json.dumps(model.calls[0], ensure_ascii=False, default=str)
    context = json.loads(model.calls[0]["system"][1]["text"].split("\n")[1])
    assert set(context) == {"target_exams", "category", "age_band", "education_level", "eligibility", "plan"}
    assert context["target_exams"] == [
        {"name": "SSC CGL", "app_path": "/app/exam-intelligence/exams/ssc-cgl"},
        {"name": "RBI Grade B", "app_path": "/app/exam-intelligence/exams/rbi-grade-b"},
    ]
    assert context["category"] == "OBC-NCL" and context["plan"] == "free"
    assert context["age_band"] == "27-29" and context["education_level"]
    assert [v["verdict"] for v in context["eligibility"]] == ["eligible", "not eligible"]
    assert context["eligibility"][1]["reasons"] == ["Age above the upper limit"]

    for secret in (PHONE, PHONE[2:], EMAIL, NAME, "Asha", "Rao", DOB, "1999", UID):
        assert secret not in payload
    # Nothing of any other learner.
    for other in ("Other Person", "910000000000", "UPSC CSE", "1990-01-01", OTHER):
        assert other not in payload


def test_adapter_drops_context_keys_that_are_not_allow_listed():
    client = FakeClient()
    copilot_adapter.generate_reply(
        {"plan": "pro", "phone": PHONE, "email": EMAIL, "full_name": NAME, "date_of_birth": DOB},
        [], "hi", client_factory=lambda: client)
    payload = json.dumps(client.calls[0], default=str)
    assert json.loads(client.calls[0]["system"][1]["text"].split("\n")[1]) == {"plan": "pro"}
    for secret in (PHONE, EMAIL, NAME, DOB, "full_name", "date_of_birth"):
        assert secret not in payload


@pytest.mark.parametrize("tier,is_trial,expected", [("pro", True, "trial"), ("pro", False, "pro")])
def test_plan_state_is_trial_or_pro(sb, model, tier, is_trial, expected):
    sb.db["user_subscriptions"].append({
        "id": "s1", "user_id": UID, "plan_id": PLAN_M, "status": "active", "is_trial": is_trial,
        "current_period_end": (datetime.now(UTC) + timedelta(days=5)).isoformat()})
    entitlement.invalidate()
    _send()
    assert json.loads(model.calls[0]["system"][1]["text"].split("\n")[1])["plan"] == expected


@pytest.mark.parametrize("dob,band", [("2010-01-01", "under 18"), ("2004-01-01", "21-23"),
                                      ("1970-01-01", "over 40"), (None, None), ("not a date", None)])
def test_age_is_only_ever_a_band(dob, band, monkeypatch):
    monkeypatch.setattr(ai, "datetime", type("D", (), {"now": staticmethod(lambda tz=None: datetime(2026, 12, 20, tzinfo=tz))}))
    assert ai._age_band(dob) == band


# ─── history ──────────────────────────────────────────────────────────────────


def test_at_most_ten_previous_messages_of_this_conversation_are_sent(sb, model):
    conv = {"id": "33333333-3333-3333-3333-333333333333", "user_id": UID, "message_count": 14}
    other_conv = {"id": "44444444-4444-4444-4444-444444444444", "user_id": UID, "message_count": 1}
    sb.db["ai_conversations"] += [conv, other_conv]
    base = datetime(2026, 12, 20, 6, 0, tzinfo=UTC)
    for i in range(14):
        sb.db["ai_messages"].append({
            "id": f"m{i}", "conversation_id": conv["id"], "user_id": UID,
            "role": "user" if i % 2 == 0 else "assistant", "content": f"turn-{i}",
            "model": None if i % 2 == 0 else "claude-haiku-5-5",
            "created_at": (base + timedelta(minutes=i)).isoformat()})
    sb.db["ai_messages"].append({"id": "x", "conversation_id": other_conv["id"], "user_id": UID, "role": "user",
                                 "content": "another-conversation", "created_at": base.isoformat()})

    assert _send("newest question", conversation_id=conv["id"]).status_code == 200
    messages = model.calls[0]["messages"]
    assert messages[-1] == {"role": "user", "content": "newest question"}
    previous = messages[:-1]
    assert len(previous) == 10
    assert [m["content"] for m in previous] == [f"turn-{i}" for i in range(4, 14)]
    assert previous[0]["role"] == "user"
    assert "another-conversation" not in json.dumps(messages)


def test_history_never_starts_with_an_assistant_turn():
    history = [{"role": "assistant", "content": "a"}, {"role": "user", "content": "b"},
               {"role": "system", "content": "ignored"}, {"role": "assistant", "content": ""}]
    assert copilot_adapter.build_messages(history, "c") == [
        {"role": "user", "content": "b"}, {"role": "user", "content": "c"}]


# ─── fallbacks ────────────────────────────────────────────────────────────────


def _assert_scripted(res, sb, reason):
    assert res.status_code == 200, res.text
    reply = res.json()["reply"]
    assert reply["model"] == "scripted-v1"
    assert reply["metadata"]["fallback_reason"] == reason
    assert any(text in reply["content"] for text in ai.SCRIPTED_REPLIES)
    assert _used(sb) == 0  # the learner's quota was given back
    return reply


def test_no_key_gives_the_scripted_reply_and_releases_the_quota(sb, monkeypatch):
    called = []
    monkeypatch.setattr(copilot_adapter, "_default_client", lambda: called.append(1))
    reply = _assert_scripted(_send(), sb, "no_key")
    assert reply["content"] == ai.SCRIPTED_REPLIES[0] and not called
    assert [m["role"] for m in sb.db["ai_messages"]] == ["user", "assistant"]
    # Not counted, so more than the free five can be sent in limited mode.
    for _ in range(6):
        assert _send().status_code == 200
    assert _used(sb) == 0


@pytest.mark.parametrize("error,reason", [(RuntimeError("boom"), "provider_error"),
                                          (TimeoutError("slow"), "timeout")])
def test_sdk_error_or_timeout_gives_the_scripted_reply_and_releases_the_quota(sb, model, error, reason):
    model._error = error
    reply = _assert_scripted(_send(), sb, reason)
    assert reply["metadata"]["llm"]["status"] == reason and reply["metadata"]["llm"]["tokens_in"] is None
    assert len(model.calls) == 1  # one attempt, no retry loop


def test_the_sdk_timeout_error_is_reported_as_timeout(sb, model):
    import anthropic
    import httpx

    model._error = anthropic.APITimeoutError(request=httpx.Request("POST", "https://api.anthropic.com/v1/messages"))
    _assert_scripted(_send(), sb, "timeout")


@pytest.mark.parametrize("kwargs,reason", [({"text": "   "}, "empty"), ({"stop_reason": "refusal"}, "refused")])
def test_empty_or_refused_answer_falls_back(sb, monkeypatch, kwargs, reason):
    client = FakeClient(**kwargs)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-not-real")
    monkeypatch.setattr(copilot_adapter, "_default_client", lambda: client)
    _assert_scripted(_send(), sb, reason)


def test_generate_reply_never_raises_without_a_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    result = copilot_adapter.generate_reply({}, [], "hi")
    assert result.status == "no_key" and result.text == "" and not result.ok


# ─── global daily cap ─────────────────────────────────────────────────────────


def _model_replies_today(sb, n, *, when=None, model_name="claude-haiku-5-5"):
    when = when or datetime.now(UTC)
    sb.db["ai_conversations"].append({"id": "55555555-5555-5555-5555-555555555555", "user_id": OTHER})
    for i in range(n):
        sb.db["ai_messages"].append({"id": f"cap{i}", "conversation_id": "55555555-5555-5555-5555-555555555555",
                                     "user_id": OTHER, "role": "assistant", "content": "x", "model": model_name,
                                     "created_at": when.isoformat()})


def test_at_the_daily_cap_the_busy_message_is_returned_and_quota_is_unchanged(sb, model, monkeypatch):
    monkeypatch.setenv("AI_DAILY_MSG_CAP", "3")
    _model_replies_today(sb, 2)
    assert _send().json()["reply"]["model"] == "claude-haiku-5-5"  # third of three
    assert _used(sb) == 1 and len(model.calls) == 1
    # The stub has no column defaults; the database stamps created_at itself.
    for row in sb.db["ai_messages"]:
        row.setdefault("created_at", datetime.now(UTC).isoformat())

    res = _send()
    reply = res.json()["reply"]
    assert reply["model"] == "scripted-v1" and reply["metadata"]["fallback_reason"] == "daily_cap"
    assert reply["content"].startswith("The copilot is busy right now — try again tomorrow.")
    assert any(text in reply["content"] for text in ai.SCRIPTED_REPLIES)
    assert _used(sb) == 1 and len(model.calls) == 1  # no model call, nothing counted


@pytest.mark.parametrize("hour,minute", [(18, 29), (18, 31), (23, 59), (0, 1), (12, 0)])
def test_the_cap_holds_at_any_hour(sb, monkeypatch, hour, minute):
    """The IST day starts at 18:30 UTC; the boundary is sent in UTC, the form
    created_at is stored in, so the evening hours count too."""
    now = datetime(2026, 12, 23, hour, minute, tzinfo=UTC)

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return now.astimezone(tz)

    monkeypatch.setattr(ai, "datetime", Clock)
    monkeypatch.setenv("AI_DAILY_MSG_CAP", "3")
    _model_replies_today(sb, 3, when=now)
    assert ai._cap_reached(sb) is True
    sb.db["ai_messages"].clear()
    _model_replies_today(sb, 3, when=now - timedelta(days=1))
    assert ai._cap_reached(sb) is False


def test_the_cap_counts_only_todays_model_replies(sb, model, monkeypatch):
    monkeypatch.setenv("AI_DAILY_MSG_CAP", "3")
    _model_replies_today(sb, 5, when=datetime.now(UTC) - timedelta(days=2))
    _model_replies_today(sb, 5, model_name="scripted-v1")
    assert _send().json()["reply"]["model"] == "claude-haiku-5-5"


@pytest.mark.parametrize("now", [
    "2026-12-23T12:00:00+00:00",  # 17:30 IST, same UTC and IST date
    "2026-12-23T18:34:00+00:00",  # 00:04 IST, already the next IST date
    "2026-12-23T23:59:00+00:00",
])
def test_the_cap_day_starts_at_ist_midnight_at_any_hour(sb, monkeypatch, now):
    at = datetime.fromisoformat(now)

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return at.astimezone(tz)

    monkeypatch.setattr(ai, "datetime", Frozen)
    monkeypatch.setenv("AI_DAILY_MSG_CAP", "1")
    ist_midnight = at.astimezone(ai.plan_limits.IST).replace(hour=0, minute=0, second=0, microsecond=0)
    _model_replies_today(sb, 1, when=(ist_midnight - timedelta(minutes=1)).astimezone(UTC))
    assert ai._cap_reached(sb) is False  # yesterday in IST
    _model_replies_today(sb, 1, when=(ist_midnight + timedelta(minutes=1)).astimezone(UTC))
    assert ai._cap_reached(sb) is True


def test_default_cap_is_2000(monkeypatch):
    monkeypatch.delenv("AI_DAILY_MSG_CAP", raising=False)
    assert ai._daily_cap() == 2000
    monkeypatch.setenv("AI_DAILY_MSG_CAP", "junk")
    assert ai._daily_cap() == 2000


# ─── quota (PLAN-GATE-1, unchanged) ───────────────────────────────────────────


def test_sixth_message_is_402_for_free_and_fifty_is_the_pro_limit(sb, model):
    for _ in range(5):
        assert _send().status_code == 200
    rate_limit.reset()  # RATE-1: these are a day's messages, not a minute's
    res = _send()
    assert res.status_code == 402
    detail = res.json()["detail"]
    assert detail["code"] == "plan_limit" and detail["feature"] == "ai_msg" and detail["limit"] == 5
    assert _used(sb) == 5 and len(model.calls) == 5

    sb.db["user_subscriptions"].append({
        "id": "s1", "user_id": UID, "plan_id": PLAN_M, "status": "active",
        "current_period_end": (datetime.now(UTC) + timedelta(days=5)).isoformat()})
    entitlement.invalidate()
    for _ in range(45):
        rate_limit.reset()
        assert _send().status_code == 200
    rate_limit.reset()
    res = _send()
    assert res.status_code == 402 and res.json()["detail"]["limit"] == 50
    assert _used(sb) == 50


def test_unknown_conversation_is_404_and_not_counted(sb, model):
    res = _send(conversation_id="99999999-9999-9999-9999-999999999999")
    assert res.status_code == 404 and _used(sb) == 0 and not model.calls


# ─── prompt ───────────────────────────────────────────────────────────────────


def test_system_prompt_is_versioned_and_encodes_the_scope_rules():
    prompt = copilot_adapter.SYSTEM_PROMPT
    assert copilot_adapter.PROMPT_VERSION == "ai-1.0"
    for needle in ("official notification", "legal, medical or financial advice", "cheat",
                   "Hindi or another Indian language", "Never work out or guess whether the learner is eligible"):
        assert needle in prompt


def test_guidance_is_untouched_by_the_model(sb, model):
    res = _client().get("/api/ai/guidance")
    assert res.status_code == 200 and not model.calls
