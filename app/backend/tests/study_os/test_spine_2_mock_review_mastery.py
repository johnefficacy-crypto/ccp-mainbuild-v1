"""SPINE-2 — a self-reported mock review moves mastery only through MasteryWriter.

POST /api/study/mocks/{mock_id}/review on a manual_log mock hands its per-topic
totals to ``MasteryWriter.process_review``: same flag + allowlist resolution,
floors, ±15 cap and self_reported trust weight (≤ 4.5 db per topic) as an
attempt; audit / shadow rows keyed on mock_test_id; outcome recorded on
mock_tests.analysis_payload.mastery_outcome; first review per topic wins.
"""
from __future__ import annotations

from decimal import Decimal

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import canonical as canonical_api
from app.core.auth import get_current_user
from app.study_os import mastery_writer as mw
from app.study_os.mastery_engine.mastery_delta import derive_mastery_deltas_from_totals
from tests.persona_questions._stub import SBStub

USER = "u-1"
MOCK = "m1"
# self_reported weight (0.3) × the ±0.15 unit cap, in db.
SELF_REPORTED_MAX_DB = float(mw._CAP_UNIT * mw.TRUST_WEIGHT["self_reported"] * 100)


def _db() -> dict:
    return {
        "mock_tests": [{
            "id": MOCK, "user_id": USER, "test_name": "Logged mock", "source_type": "manual_log",
            "trust_level": "self_reported", "analysis_payload": {"note": "keep me"},
        }],
        "study_plans": [{"id": "p1", "user_id": USER, "status": "active"}],
        "topics": [{"id": "t1", "name": "Percentage"}, {"id": "t2", "name": "Ratio"}],
        "profiles": [{"id": USER}],
    }


def _client(sb: SBStub) -> TestClient:
    app = FastAPI()
    app.include_router(canonical_api.router, prefix="/api")
    canonical_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    app.dependency_overrides[get_current_user] = lambda: {"id": USER, "role": "user"}
    return TestClient(app)


def _review(sb, breakdowns, **extra):
    body = {"review_status": "reviewed", **extra}
    if breakdowns is not None:
        body["topic_breakdowns"] = breakdowns
    return _client(sb).post(f"/api/study/mocks/{MOCK}/review", json=body)


def _outcome(sb):
    return (sb.db["mock_tests"][0].get("analysis_payload") or {}).get("mastery_outcome")


@pytest.fixture
def live(monkeypatch):
    monkeypatch.setenv("FF_MOCK_MASTERY_WRITES", "live")
    monkeypatch.setenv("FF_MOCK_MASTERY_LIVE_USER_IDS", USER)


@pytest.fixture
def live_not_allowlisted(monkeypatch):
    monkeypatch.setenv("FF_MOCK_MASTERY_WRITES", "live")
    monkeypatch.setenv("FF_MOCK_MASTERY_LIVE_USER_IDS", "someone-else")


# ── engine ──────────────────────────────────────────────────────────────────


def test_totals_delta_matches_engine_formula():
    (d,) = derive_mastery_deltas_from_totals(USER, {"t1": (8, 2)}, {})
    # current 0.5 → expected 0.60; observed 0.8; volume min(1, 10/5) = 1.
    assert d.expected_accuracy == Decimal("0.60")
    assert d.observed_accuracy == Decimal("0.8")
    assert d.raw_delta == Decimal("0.20")
    assert d.capped_delta == Decimal("0.15")
    assert d.attempted == 10
    (small,) = derive_mastery_deltas_from_totals(USER, {"t1": (2, 0)}, {})
    assert small.raw_delta == (Decimal(1) - Decimal("0.60")) * Decimal("0.4")  # volume 2/5
    assert derive_mastery_deltas_from_totals(USER, {"t1": (0, 0)}, {}) == []


# ── review route ────────────────────────────────────────────────────────────


def test_allowlisted_review_writes_audit_row_with_capped_self_reported_delta(live):
    sb = SBStub(_db())
    r = _review(sb, [{"topic_id": "t1", "correct_answers": 9, "wrong_answers": 1}])
    assert r.status_code == 200, r.text

    (audit,) = sb.db["user_topic_mastery_audit"]
    assert audit["mock_test_id"] == MOCK and audit["attempt_id"] is None
    assert audit["reason"] == "mock_review"
    assert 0 < audit["delta_applied_db"] <= SELF_REPORTED_MAX_DB == 4.5
    (mastery,) = sb.db["user_topic_mastery"]
    assert mastery["mastery_score"] == 50.0 + audit["delta_applied_db"]

    (shadow,) = sb.db["mock_mastery_shadow"]
    assert shadow["mock_test_id"] == MOCK and "attempt_id" not in shadow
    assert shadow["flag_state"] == "live" and shadow["trust_level"] == "self_reported"

    out = _outcome(sb)
    assert out == {
        "result": "written", "reason": None, "answered": 10, "topics_written": 1,
        "topics_below_floor": [], "flag_state": "live", "topics_already_applied": 0,
        "source": "mock_review",
    }
    # The outcome is merged into analysis_payload, never replacing it.
    assert sb.db["mock_tests"][0]["analysis_payload"]["note"] == "keep me"


def test_non_allowlisted_review_writes_shadow_only(live_not_allowlisted):
    sb = SBStub(_db())
    r = _review(sb, [{"topic_id": "t1", "correct_answers": 2, "wrong_answers": 8}])
    assert r.status_code == 200, r.text

    (shadow,) = sb.db["mock_mastery_shadow"]
    assert shadow["mock_test_id"] == MOCK and shadow["flag_state"] == "shadow"
    assert float(shadow["proposed_delta_db"]) < 0
    assert not sb.db.get("user_topic_mastery")
    assert not sb.db.get("user_topic_mastery_audit")
    assert _outcome(sb)["flag_state"] == "shadow"


def test_review_below_attempt_floor_is_refused_and_writes_nothing(live):
    sb = SBStub(_db())
    r = _review(sb, [
        {"topic_id": "t1", "correct_answers": 2, "wrong_answers": 0},
        {"topic_id": "t2", "correct_answers": 1, "wrong_answers": 1},
    ])  # Σ answered = 4 < 5
    assert r.status_code == 200, r.text
    out = _outcome(sb)
    assert out["result"] == "refused" and out["reason"] == "attempt_floor"
    assert out["answered"] == 4 and out["topics_written"] == 0
    assert not sb.db.get("user_topic_mastery")
    assert not sb.db.get("user_topic_mastery_audit")
    assert not sb.db.get("mock_mastery_shadow")


def test_review_with_nothing_answered_is_refused_as_empty(live):
    sb = SBStub(_db())
    r = _review(sb, [{"topic_id": "t1", "total_questions": 10, "skipped_questions": 10}])
    assert r.status_code == 200, r.text
    assert _outcome(sb)["reason"] == "empty_attempt"
    assert not sb.db.get("user_topic_mastery_audit")


def test_topic_below_topic_floor_is_skipped(live):
    sb = SBStub(_db())
    r = _review(sb, [
        {"topic_id": "t1", "correct_answers": 6, "wrong_answers": 2},
        {"topic_id": "t2", "correct_answers": 1, "wrong_answers": 0},  # 1 answered < 2
    ])
    assert r.status_code == 200, r.text
    assert {a["topic_id"] for a in sb.db["user_topic_mastery_audit"]} == {"t1"}
    out = _outcome(sb)
    assert out["result"] == "written" and out["topics_below_floor"] == ["t2"]


def test_repeat_review_applies_no_second_delta(live):
    sb = SBStub(_db())
    breakdowns = [{"topic_id": "t1", "correct_answers": 9, "wrong_answers": 1}]
    assert _review(sb, breakdowns).status_code == 200
    after_first = sb.db["user_topic_mastery"][0]["mastery_score"]

    # Same review, then a changed one: the first delta per topic stands.
    assert _review(sb, breakdowns).status_code == 200
    assert _review(sb, [{"topic_id": "t1", "correct_answers": 0, "wrong_answers": 10}]).status_code == 200

    assert len(sb.db["user_topic_mastery_audit"]) == 1
    assert sb.db["user_topic_mastery"][0]["mastery_score"] == after_first
    assert len(sb.db["mock_mastery_shadow"]) == 1
    assert _outcome(sb)["topics_already_applied"] == 1


def test_review_without_topic_breakdowns_never_calls_the_writer(live, monkeypatch):
    calls = []
    monkeypatch.setattr(mw.MasteryWriter, "process_review", lambda self, *a: calls.append(a))
    sb = SBStub(_db())
    r = _review(sb, None, correct_answers=50, wrong_answers=30)
    assert r.status_code == 200, r.text
    assert calls == []
    assert not sb.db.get("user_topic_mastery_audit")


def test_rpc_failure_returns_503(live, monkeypatch):
    real_rpc = SBStub.rpc

    def _rpc(self, name, params=None):
        if name == "apply_mock_review_mastery_delta":
            raise RuntimeError("rpc down")
        return real_rpc(self, name, params)

    monkeypatch.setattr(SBStub, "rpc", _rpc)
    sb = SBStub(_db())
    r = _review(sb, [{"topic_id": "t1", "correct_answers": 9, "wrong_answers": 1}])
    assert r.status_code == 503
    assert r.json()["detail"]["error"] == "mastery_recompute_failed"
    assert not sb.db.get("user_topic_mastery")


def test_review_still_writes_error_patterns(live):
    sb = SBStub(_db())
    r = _review(sb, [{
        "topic_id": "t1", "correct_answers": 3, "wrong_answers": 7,
        "error_types": {"careless": 2, "concept_gap": 4},
    }])
    assert r.status_code == 200, r.text
    patterns = {p["error_type"]: p["frequency_count"] for p in sb.db["user_topic_error_patterns"]}
    assert patterns == {"careless": 2, "concept_gap": 4}


def test_flag_off_writes_no_mastery_but_still_error_patterns(monkeypatch):
    monkeypatch.setenv("FF_MOCK_MASTERY_WRITES", "off")
    sb = SBStub(_db())
    r = _review(sb, [{"topic_id": "t1", "correct_answers": 9, "wrong_answers": 1,
                      "error_types": {"careless": 1}}])
    assert r.status_code == 200, r.text
    assert not sb.db.get("user_topic_mastery")
    assert not sb.db.get("mock_mastery_shadow")
    assert _outcome(sb) is None
    assert sb.db["user_topic_error_patterns"]


# ── SPINE-2-FIX1: no write without its source link ─────────────────────────


@pytest.mark.parametrize("method,args", [
    ("_write_review_shadow", (None, [])),
    ("_apply_review_mastery", ("", [])),
    ("_write_shadow", (None, [], "shadow")),
    ("_apply_mastery", (None, [])),
])
def test_writer_refuses_a_write_without_its_link(method, args):
    sb = SBStub(_db())
    with pytest.raises(ValueError, match="is required"):
        getattr(mw.MasteryWriter(sb, "live"), method)(*args)
    assert not sb.db.get("mock_mastery_shadow")
    assert not sb.db.get("user_topic_mastery_audit")
