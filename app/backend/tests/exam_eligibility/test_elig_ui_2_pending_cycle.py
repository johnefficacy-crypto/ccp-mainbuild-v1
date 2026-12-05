"""ELIG-UI-2: a newer notification is out but its rules are not verified yet.

B1 detection, B2 payloads (public rules, requirements, summary), B4 summary
bucket, B5 nothing changes without a pending cycle, B6 admin hint. Values are
the RBI Grade B fixtures of ELIG-2 (test data only).
"""
from __future__ import annotations

import copy
from datetime import date

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import admin_exam_eligibility as admin_api
from app.api import exam_intelligence as ei_api
from app.core.auth import get_current_user
from app.exam_eligibility import cycle_selection
from app.exam_eligibility.cycle_selection import pending_newer_cycle
from tests.exam_eligibility.test_elig_2_fixtures import (
    _C2026, _CYCLE_2026, _EXAM, _item, _public, _rbi_world, _summary,
)
from tests.persona_questions._stub import SBStub

_C2027 = "c-rbi-2027"
_TODAY = date(2027, 5, 10)
_NEW = {"id": _C2027, "exam_id": _EXAM, "cycle_name": "RBI Grade B 2027", "year": 2027,
        "notification_date": "2027-05-02", "source_url": "https://opportunities.rbi.org.in/2027.pdf",
        "reviewed_at": None, "reviewer_status": "verified", "status": "open"}
_EXPECTED_VIEW = {"cycle_name": "RBI Grade B 2027", "notification_date": "2027-05-02",
                  "source_url": "https://opportunities.rbi.org.in/2027.pdf"}


@pytest.fixture(autouse=True)
def _fixed_today(monkeypatch):
    monkeypatch.setattr(cycle_selection, "today_ist", lambda: _TODAY)


def _world(new=None, *, status="completed"):
    w = _rbi_world(status=status)
    if new is not None:
        w["exam_cycles"].append(dict(new))
    return w


# ── B1 detection ────────────────────────────────────────────────────────────

def test_newer_notified_unverified_cycle_is_pending():
    assert pending_newer_cycle([_CYCLE_2026, _NEW], _CYCLE_2026, {_C2026})["id"] == _C2027


def test_calendar_only_cycle_is_not_pending():
    future = {**_NEW, "notification_date": "2027-06-01", "status": "expected"}
    assert pending_newer_cycle([_CYCLE_2026, future], _CYCLE_2026, {_C2026}) is None


def test_cycle_notified_today_counts():
    today = {**_NEW, "notification_date": _TODAY.isoformat()}
    assert pending_newer_cycle([_CYCLE_2026, today], _CYCLE_2026, {_C2026})["id"] == _C2027


def test_cycle_with_verified_rules_is_not_pending():
    assert pending_newer_cycle([_CYCLE_2026, _NEW], _CYCLE_2026, {_C2026, _C2027}) is None


def test_older_cycle_is_not_pending():
    older = {**_NEW, "notification_date": "2025-04-01", "year": 2025}
    assert pending_newer_cycle([_CYCLE_2026, older], _CYCLE_2026, {_C2026}) is None


def test_later_year_counts_when_governing_date_missing():
    undated = {**_CYCLE_2026, "notification_date": None}
    assert pending_newer_cycle([undated, _NEW], undated, {_C2026})["id"] == _C2027


def test_undated_cycle_never_counts():
    assert pending_newer_cycle([_CYCLE_2026, {**_NEW, "notification_date": None}], _CYCLE_2026, {_C2026}) is None


def test_unverified_or_closed_cycle_row_does_not_count_for_learners():
    assert pending_newer_cycle([_CYCLE_2026, {**_NEW, "reviewer_status": "draft"}], _CYCLE_2026, {_C2026}) is None
    assert pending_newer_cycle([_CYCLE_2026, {**_NEW, "status": "cancelled"}], _CYCLE_2026, {_C2026}) is None
    # The admin hint counts a cycle row still in review.
    assert pending_newer_cycle([_CYCLE_2026, {**_NEW, "reviewer_status": "draft"}], _CYCLE_2026, {_C2026},
                               require_verified_cycle=False)["id"] == _C2027


def test_no_governing_cycle_no_pending():
    assert pending_newer_cycle([_NEW], None, set()) is None


# ── B2 payloads ─────────────────────────────────────────────────────────────

def _requirements(world):
    app = FastAPI()
    app.include_router(ei_api.router, prefix="/api")
    ei_api.get_supabase_admin = lambda: SBStub(world)  # type: ignore[assignment]
    app.dependency_overrides[get_current_user] = lambda: {"id": "u1", "role": "user"}
    r = TestClient(app).get("/api/exam-intelligence/exams/rbi-grade-b/eligibility/requirements")
    assert r.status_code == 200
    return r.json()


def test_public_rules_carry_pending_cycle_and_no_new_rule():
    body = _public(_world(_NEW))
    assert body["pending_cycle"] == _EXPECTED_VIEW
    # The governing cycle is still the previous notification; nothing from 2027.
    assert body["cycle"]["id"] == _C2026
    assert all(r.get("id", "").startswith(_C2026) for r in body["cycle_rules"])


def test_public_rules_pending_cycle_absent_without_newer_cycle():
    assert _public(_world())["pending_cycle"] is None


def test_requirements_carry_pending_cycle_with_governing_basis():
    body = _requirements(_world(_NEW))
    assert body["pending_cycle"] == _EXPECTED_VIEW
    assert body["basis_cycle"]["id"] == _C2026
    # The verdict is still measured on the governing cycle (B4 wording is the page's).
    assert body["verdict"]["evaluator_status"] == "eligible"
    assert body["age"]["born_on_or_after"] == "1996-04-02"


def test_requirements_pending_cycle_absent_without_newer_cycle():
    assert _requirements(_world())["pending_cycle"] is None


def test_official_url_only():
    body = _public(_world({**_NEW, "source_url": "https://www.sarkariresult.com/rbi"}))
    assert body["pending_cycle"]["source_url"] is None


# ── B4 summary bucket ───────────────────────────────────────────────────────

_NOTE = ("RBI Grade B 2027 notification is out — we're checking it. Until then, this answer is "
         "based on the RBI Grade B 2026 notification.")


def test_summary_never_eligible_while_pending_even_on_a_current_cycle():
    # The governing 2026 cycle is still open (basis current_notification).
    bucket, item = _item(_summary(_world(_NEW, status="open")))
    assert bucket == "conditional"
    assert item["basis"] == "current_notification"
    assert item["pending_cycle"] == _EXPECTED_VIEW
    assert item["reasons"][0] == _NOTE


def test_summary_unchanged_without_pending_cycle():
    for status in ("open", "completed"):
        bucket, item = _item(_summary(_world(status=status)))
        assert bucket == "eligible"
        assert item["pending_cycle"] is None
        assert _NOTE not in item["reasons"]


def test_summary_not_eligible_stays_and_is_explained():
    w = _world(_NEW)
    w["profiles"][0]["date_of_birth"] = "1980-01-01"
    bucket, item = _item(_summary(w))
    assert bucket == "not_eligible"
    assert _NOTE in item["explanations"]


def test_summary_ignores_calendar_only_cycle():
    bucket, item = _item(_summary(_world({**_NEW, "notification_date": "2027-07-01", "status": "expected"})))
    assert bucket == "eligible" and item["pending_cycle"] is None


# ── B6 admin hint ───────────────────────────────────────────────────────────

_EXAM_UUID = "7d5a0f0e-0000-4000-8000-00000000e2b1"


def _admin_rules(world):
    # The admin route takes a UUID exam id.
    for table in ("exams", "exam_cycles", "exam_streams"):
        for row in world[table]:
            for key in ("id", "exam_id"):
                if row.get(key) == _EXAM:
                    row[key] = _EXAM_UUID
    app = FastAPI()
    app.include_router(admin_api.router, prefix="/api")
    admin_api.get_supabase_admin = lambda: SBStub(world)  # type: ignore[assignment]
    app.dependency_overrides[get_current_user] = lambda: {"id": "a1", "role": "super_admin", "permissions": []}
    r = TestClient(app).get(f"/api/admin/exam-eligibility/exams/{_EXAM_UUID}/rules")
    assert r.status_code == 200, r.text
    return r.json()


def test_admin_rules_name_the_pending_cycle_even_in_review():
    body = _admin_rules(_world({**_NEW, "reviewer_status": "draft"}))
    assert body["pending_cycle"]["cycle_name"] == "RBI Grade B 2027"


def test_admin_rules_no_pending_cycle():
    assert _admin_rules(_world())["pending_cycle"] is None
    w = _world(_NEW)
    w["exam_cycle_stream_eligibility"] = w["exam_cycle_stream_eligibility"] + [
        {**copy.deepcopy(w["exam_cycle_stream_eligibility"][0]), "id": "r27", "exam_cycle_id": _C2027}]
    assert _admin_rules(w)["pending_cycle"] is None
