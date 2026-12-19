"""LIST-1 — "Pay the seller directly" listings (migration 351).

Admins set ``listing_type`` / ``seller_name`` / ``seller_payment_url`` on a
courses row; learners see them on the catalogue, detail and mentor reads and
reach the seller's own link through the outbound endpoint, which records one
click and returns the stored URL. Career Copilot never collects the payment.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.auth import get_current_user, get_optional_user
from app.payments.direct_pay import SELLER_RIGHTS_CONFIRMATION, is_valid_seller_url
from tests.marketplace._helpers import MktSBStub, client, seed_course

ADMIN = {"id": "admin-1", "email": "admin@example.com", "role": "super_admin"}
USER = {"id": "user-a", "email": "u@example.com", "role": "user"}
MIGRATION = Path(__file__).resolve().parents[3] / "supabase" / "migrations" / "351_list_1_direct_pay.sql"

GOOD_URLS = ["https://rzp.io/l/seller-notes", "upi://pay?pa=seller@okicici&pn=Seller&am=299"]
BAD_URLS = [
    "http://seller.example/pay",
    "javascript:alert(1)",
    "https://",
    "upi://pay",
    "upi://pay?",
    "HTTPS://seller.example",
    "https://seller.example/a b",
    "data:text/html,x",
    "ftp://seller.example",
]


class _PreMigrationSB(MktSBStub):
    """courses has no LIST-1 columns yet: any select naming them fails."""

    missing_column_errors = 0

    def table(self, name):
        stub = self
        q = super().table(name)

        class _Q:
            def __init__(self, inner):
                self._inner = inner

            def __getattr__(self, attr):
                fn = getattr(self._inner, attr)

                def wrapped(*a, **k):
                    if attr == "select" and any("seller_payment_url" in str(x) for x in a):
                        stub.missing_column_errors += 1
                        raise RuntimeError("column courses.seller_payment_url does not exist")
                    out = fn(*a, **k)
                    return _Q(out) if out is self._inner else out

                return wrapped

        return _Q(q) if name in ("courses", "profiles") else q


def _listed(sb, cid="c1", **extra):
    return seed_course(
        sb,
        id=cid,
        title="Polity notes",
        price_inr=299,
        listing_type="notes",
        seller_name="Asha Rao",
        seller_payment_url="https://rzp.io/l/seller-notes",
        **extra,
    )


# ── URL rule (same as the DB constraint) ─────────────────────────────────────


@pytest.mark.parametrize("url", GOOD_URLS)
def test_seller_url_rule_accepts_https_and_upi(url):
    assert is_valid_seller_url(url)


@pytest.mark.parametrize("url", BAD_URLS)
def test_seller_url_rule_rejects_everything_else(url):
    assert not is_valid_seller_url(url)


def test_python_rule_and_migration_constraint_use_the_same_pattern():
    sql = MIGRATION.read_text()
    assert r"'^(https://[^[:space:]]+|upi://pay\?[^[:space:]]+)$'" in sql
    from app.payments.direct_pay import SELLER_URL_RE

    assert SELLER_URL_RE.pattern == r"^(https://\S+|upi://pay\?\S+)$"


# ── Admin writes ─────────────────────────────────────────────────────────────


def test_admin_sets_listing_fields_with_confirmation_and_audit():
    sb = MktSBStub()
    seed_course(sb, id="c1", price_inr=299)
    res = client(sb, user=ADMIN).put(
        "/api/admin/marketplace/courses/c1",
        json={
            "listing_type": "mentor_lecture",
            "seller_name": "  Asha Rao ",
            "seller_payment_url": "upi://pay?pa=asha@okaxis",
            "seller_rights_confirmed": True,
        },
    )
    assert res.status_code == 200, res.text
    row = sb.db["courses"][0]
    assert row["listing_type"] == "mentor_lecture"
    assert row["seller_name"] == "Asha Rao"
    assert row["seller_payment_url"] == "upi://pay?pa=asha@okaxis"
    audit = sb.db["admin_audit_logs"][-1]
    assert audit["action"] == "marketplace.course.update"
    assert audit["new_value"]["seller_rights_confirmed"] is True
    assert audit["new_value"]["seller_rights_confirmation"] == SELLER_RIGHTS_CONFIRMATION
    assert "seller_rights_confirmed" not in row


def test_admin_create_with_seller_fields_records_confirmation():
    sb = MktSBStub()
    res = client(sb, user=ADMIN).post(
        "/api/admin/marketplace/courses",
        json={
            "title": "Quant test series",
            "price_inr": 499,
            "listing_type": "product",
            "seller_name": "Field Notes",
            "seller_payment_url": "https://rzp.io/l/quant",
            "seller_rights_confirmed": True,
        },
    )
    assert res.status_code == 200, res.text
    course = res.json()["course"]
    assert course["listing_type"] == "product" and course["seller_payment_url"] == "https://rzp.io/l/quant"
    assert sb.db["admin_audit_logs"][-1]["new_value"]["seller_rights_confirmed"] is True


def test_seller_fields_require_the_rights_confirmation():
    sb = MktSBStub()
    seed_course(sb, id="c1")
    res = client(sb, user=ADMIN).put(
        "/api/admin/marketplace/courses/c1",
        json={"seller_name": "Asha", "seller_payment_url": "https://rzp.io/l/x"},
    )
    assert res.status_code == 422
    assert res.json()["detail"]["code"] == "seller_rights_unconfirmed"
    assert "seller_payment_url" not in sb.db["courses"][0]


@pytest.mark.parametrize("url", BAD_URLS)
def test_admin_cannot_store_a_bad_seller_url(url):
    sb = MktSBStub()
    seed_course(sb, id="c1")
    res = client(sb, user=ADMIN).put(
        "/api/admin/marketplace/courses/c1",
        json={"seller_payment_url": url, "seller_rights_confirmed": True},
    )
    assert res.status_code == 422
    assert res.json()["detail"]["code"] == "invalid_seller_payment_url"
    assert "seller_payment_url" not in sb.db["courses"][0]


def test_admin_cannot_store_an_unknown_listing_type():
    sb = MktSBStub()
    seed_course(sb, id="c1")
    res = client(sb, user=ADMIN).put("/api/admin/marketplace/courses/c1", json={"listing_type": "webinar"})
    assert res.status_code == 422
    assert res.json()["detail"]["code"] == "invalid_listing_type"


def test_admin_clears_the_seller_link_with_an_empty_string():
    sb = MktSBStub()
    _listed(sb)
    res = client(sb, user=ADMIN).put("/api/admin/marketplace/courses/c1", json={"seller_payment_url": ""})
    assert res.status_code == 200, res.text
    assert sb.db["courses"][0]["seller_payment_url"] is None
    assert sb.db["courses"][0]["seller_name"] == "Asha Rao"


def test_learner_cannot_set_or_alter_the_seller_link():
    sb = MktSBStub()
    _listed(sb)
    learner = client(sb, user=USER)
    put = learner.put(
        "/api/admin/marketplace/courses/c1",
        json={"seller_payment_url": "https://attacker.example/pay", "seller_rights_confirmed": True},
    )
    post = learner.post(
        "/api/admin/marketplace/courses",
        json={"title": "Mine", "seller_payment_url": "https://attacker.example/pay", "seller_rights_confirmed": True},
    )
    assert put.status_code == 403 and post.status_code == 403
    assert sb.db["courses"][0]["seller_payment_url"] == "https://rzp.io/l/seller-notes"
    assert len(sb.db["courses"]) == 1


# ── Learner reads ────────────────────────────────────────────────────────────


def test_catalogue_and_detail_expose_listing_fields():
    sb = MktSBStub()
    _listed(sb)
    seed_course(sb, id="c2", title="Free primer", price_inr=0)
    c = client(sb)
    items = {i["id"]: i for i in c.get("/api/marketplace/resources").json()["items"]}
    assert items["c1"]["listing_type"] == "notes"
    assert items["c1"]["seller_name"] == "Asha Rao"
    assert items["c1"]["seller_payment_url"] == "https://rzp.io/l/seller-notes"
    assert items["c2"]["seller_payment_url"] is None and items["c2"]["listing_type"] is None
    detail = c.get("/api/marketplace/resources/c1").json()
    assert detail["listing_type"] == "notes" and detail["seller_payment_url"] == "https://rzp.io/l/seller-notes"


def test_catalogue_filters_by_listing_type():
    sb = MktSBStub()
    _listed(sb, cid="n1")
    seed_course(sb, id="m1", title="Mains clinic", listing_type="mentor_lecture")
    seed_course(sb, id="p1", title="Test series", listing_type="product")
    c = client(sb)
    ids = [i["id"] for i in c.get("/api/marketplace/resources?listing_type=mentor_lecture").json()["items"]]
    assert ids == ["m1"]
    assert c.get("/api/marketplace/resources?listing_type=webinar").status_code == 422


def test_mentor_detail_exposes_listing_fields():
    sb = MktSBStub()
    sb.db["profiles"] = [
        {"id": "m1", "full_name": "Asha Rao", "instructor_bio": "", "courses": [
            {"id": "c1", "title": "Mains clinic", "price_inr": 299, "status": "published",
             "listing_type": "mentor_lecture", "seller_name": "Asha Rao",
             "seller_payment_url": "https://rzp.io/l/asha"},
            {"id": "c2", "title": "Draft clinic", "price_inr": 299, "status": "draft",
             "listing_type": "mentor_lecture", "seller_name": "Asha Rao",
             "seller_payment_url": "https://rzp.io/l/draft"},
        ]},
    ]
    body = client(sb).get("/api/marketplace/mentors/m1").json()
    assert body["courses"][0]["seller_payment_url"] == "https://rzp.io/l/asha"
    assert body["courses"][0]["listing_type"] == "mentor_lecture"
    assert body["courses"][1]["seller_payment_url"] is None  # drafts never offer a link


def test_community_mentor_sessions_expose_listing_fields(monkeypatch):
    from app.api import community_runtime

    sb = MktSBStub()
    seed_course(sb, id="c1", title="Mains clinic", price_inr=299, listing_type="mentor_lecture",
                seller_name="Asha Rao", seller_payment_url="https://rzp.io/l/asha")
    monkeypatch.setattr(community_runtime, "get_supabase_admin", lambda: sb)
    app = FastAPI()
    app.include_router(community_runtime.router, prefix="/api")
    app.dependency_overrides[get_optional_user] = lambda: None
    item = TestClient(app).get("/api/community/mentor-sessions").json()["items"][0]
    assert item["listing_type"] == "mentor_lecture"
    assert item["seller_name"] == "Asha Rao"
    assert item["seller_payment_url"] == "https://rzp.io/l/asha"


def test_reads_keep_working_before_migration_351():
    sb = _PreMigrationSB()
    seed_course(sb, id="c1", title="Plain course", price_inr=299)
    c = client(sb)
    items = c.get("/api/marketplace/resources").json()["items"]
    assert [i["id"] for i in items] == ["c1"]
    assert items[0]["seller_payment_url"] is None
    assert c.get("/api/marketplace/resources?listing_type=notes").json()["items"] == []
    assert sb.missing_column_errors >= 2  # the new-column select was tried, then fell back


# ── Outbound click ───────────────────────────────────────────────────────────


def test_outbound_records_one_click_and_returns_the_stored_url():
    sb = MktSBStub()
    _listed(sb)
    res = client(sb, user=USER).post("/api/marketplace/listings/courses/c1/outbound", json={"url": "https://evil.example"})
    assert res.status_code == 200
    assert res.json() == {"url": "https://rzp.io/l/seller-notes"}
    clicks = sb.db["listing_outbound_clicks"]
    assert len(clicks) == 1
    assert clicks[0]["listing_table"] == "courses"
    assert clicks[0]["listing_id"] == "c1"
    assert clicks[0]["user_id"] == USER["id"]
    assert set(clicks[0]) <= {"id", "listing_table", "listing_id", "user_id", "clicked_at"}


def test_outbound_works_for_a_logged_out_visitor():
    sb = MktSBStub()
    _listed(sb)
    res = client(sb).post("/api/marketplace/listings/courses/c1/outbound")
    assert res.status_code == 200
    assert sb.db["listing_outbound_clicks"][0]["user_id"] is None


def test_outbound_never_redirects():
    sb = MktSBStub()
    _listed(sb)
    res = client(sb).post("/api/marketplace/listings/courses/c1/outbound", follow_redirects=False)
    assert res.status_code == 200
    assert "location" not in {k.lower() for k in res.headers}


@pytest.mark.parametrize(
    "path, seed",
    [
        ("/api/marketplace/listings/courses/c1/outbound", "no_link"),
        ("/api/marketplace/listings/courses/missing/outbound", "listed"),
        ("/api/marketplace/listings/courses/c1/outbound", "draft"),
        ("/api/marketplace/listings/profiles/c1/outbound", "listed"),
    ],
)
def test_outbound_404s_without_a_published_link(path, seed):
    sb = MktSBStub()
    if seed == "no_link":
        seed_course(sb, id="c1", price_inr=299)
    elif seed == "draft":
        _listed(sb, status="draft")
    else:
        _listed(sb)
    res = client(sb).post(path)
    assert res.status_code == 404
    assert not sb.db.get("listing_outbound_clicks")


# ── Migration 351 text contract ──────────────────────────────────────────────


def test_migration_351_shape():
    lowered = MIGRATION.read_text().lower()
    for col in ("listing_type", "seller_name", "seller_payment_url"):
        assert f"alter table public.courses add column if not exists {col} text;" in lowered
    assert "listing_type in ('notes', 'mentor_lecture', 'product')" in lowered
    # Learner writes pinned like migration 195 / LEGAL-1-FIX1, on INSERT and UPDATE.
    assert "before insert or update on public.courses" in lowered
    assert "coalesce(auth.role(), '') = 'service_role'" in lowered
    assert "current_setting('request.jwt.claims', true))::jsonb ->> 'role'" in lowered
    assert "new.seller_payment_url := old.seller_payment_url;" in lowered
    assert "new.seller_payment_url := null;" in lowered
    assert "raise" not in lowered.split("as $fn$")[1].split("$fn$")[0]
    # Click table: RLS on, service-role only, no IP / user agent.
    assert "create table if not exists public.listing_outbound_clicks" in lowered
    assert "alter table public.listing_outbound_clicks enable row level security;" in lowered
    assert "for all to service_role" in lowered
    table_sql = lowered.split("create table if not exists public.listing_outbound_clicks")[1].split(");")[0]
    assert not re.search(r"\b(ip|ip_address|user_agent)\b", table_sql)
    # No backfill, nothing destructive.
    for forbidden in ("update public.", "insert into", "drop table", "drop column"):
        assert forbidden not in lowered, forbidden
