"""CLEAN-1 — the sample-mentor payment routes are gone; the rest of the
accountability surface still answers."""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import accountability
from app.core.auth import get_current_user
from tests.persona_questions._stub import SBStub

USER = {"id": "user-A", "email": "a@x.com", "role": "user", "is_anonymous": False, "permissions": []}
BOOKING = "00000000-0000-0000-0000-0000000000b1"
MENTORS_PREFIX = "/api/accountability/mentors"


@pytest.fixture
def sb(monkeypatch):
    stub = SBStub({"mentor_bookings": [
        {"id": BOOKING, "user_id": "user-A", "status": "awaiting_mentor", "metadata": {}},
        {"id": "other", "user_id": "user-B", "status": "awaiting_mentor", "metadata": {}},
    ]})
    monkeypatch.setattr(accountability, "get_supabase_admin", lambda: stub)
    return stub


@pytest.fixture
def client(sb):
    app = FastAPI()
    app.include_router(accountability.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: USER
    return TestClient(app)


@pytest.mark.parametrize("payments", ["payments_on", "payments_off"])
@pytest.mark.parametrize("leaf", ["order", "book"])
def test_sample_mentor_payment_routes_are_gone(client, request, payments, leaf):
    request.getfixturevalue(payments)
    body = {"mentor_id": "rohan-iyer", "duration_minutes": 60, "razorpay_order_id": "o",
            "razorpay_payment_id": "p", "razorpay_signature": "s"}
    assert client.post(f"{MENTORS_PREFIX}/{leaf}", json=body).status_code == 404


def test_no_sample_mentor_catalogue_or_payment_code_left():
    from app.api import placeholders

    assert not hasattr(placeholders, "MENTORS")
    assert not hasattr(accountability, "MENTORS")
    assert not hasattr(accountability, "razorpay_client")
    paths = {r.path for r in accountability.router.routes}
    assert paths == {
        "/accountability/mentors/bookings",
        "/accountability/mentors/bookings/{booking_id}/cancel",
        "/accountability/partners",
        "/accountability/partners/request",
        "/accountability/partners/requests/{request_id}/respond",
        "/accountability/groups",
        "/accountability/groups/join",
    }


def test_own_bookings_still_list_and_cancel(client, sb):
    items = client.get(f"{MENTORS_PREFIX}/bookings").json()["items"]
    assert [i["id"] for i in items] == [BOOKING]
    res = client.post(f"{MENTORS_PREFIX}/bookings/{BOOKING}/cancel", json={"reason": "busy"})
    assert res.status_code == 200 and res.json()["status"] == "cancelled"
    assert sb.db["mentor_bookings"][1]["status"] == "awaiting_mentor"


def test_partners_and_groups_still_answer(client, monkeypatch):
    from app.study_os import social_sessions

    monkeypatch.setattr(social_sessions, "list_pairs", lambda sb, uid: [{"id": "pair-1"}])
    monkeypatch.setattr(social_sessions, "list_partner_suggestions", lambda sb, uid, limit=10: [])
    monkeypatch.setattr(social_sessions, "list_groups", lambda sb, uid: [{"id": "g-1"}])
    assert client.get("/api/accountability/partners").json() == {"suggested": [], "pairs": [{"id": "pair-1"}]}
    assert client.get("/api/accountability/groups").json() == {"items": [{"id": "g-1"}]}
