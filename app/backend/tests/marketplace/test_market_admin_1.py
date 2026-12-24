"""MARKET-ADMIN-1: admin listing CRUD for the four kinds, and add/remove mentor."""
from __future__ import annotations

import pytest

from tests.marketplace._helpers import MktSBStub, client

ADMIN = {"id": "admin-1", "email": "admin@example.com", "role": "admin"}
LEARNER = {"id": "user-a", "email": "u@example.com", "role": "user"}
BASE = "/api/admin/marketplace"

SELLER = {
    "seller_name": "Asha Rao",
    "seller_payment_url": "https://rzp.io/l/asha-notes",
    "seller_rights_confirmed": True,
}
KINDS = {
    "notes": {"title": "Polity notes", "price_inr": 199, "listing_type": "notes", **SELLER},
    "mentor_lecture": {"title": "Essay lecture", "price_inr": 499, "listing_type": "mentor_lecture", **SELLER},
    "product": {"title": "Prelims test series", "price_inr": 999, "listing_type": "product", **SELLER},
    "book": {
        "title": "Indian Polity (7th ed.)", "price_inr": 850, "listing_type": "product",
        "delivery_model": "affiliate_external",
        "external_product_url": "https://store.example.com/indian-polity",
    },
}


def _sb():
    sb = MktSBStub()
    sb.db["profiles"] = [
        {"id": "mentor-1", "email": "mentor@example.com", "phone": "+919800000001", "full_name": "Meera",
         "is_instructor": True, "instructor_bio": "Polity", "avatar_url": None},
        {"id": "user-b", "email": "new@example.com", "phone": "+919800000002", "full_name": "Nikhil",
         "is_instructor": False, "instructor_bio": None, "avatar_url": None},
    ]
    return sb


def _public_ids(sb):
    return [r["id"] for r in client(sb).get("/api/marketplace/resources").json()["items"]]


# ── create → edit → publish → archive, for each kind ──────────────────────────


@pytest.mark.parametrize("kind", sorted(KINDS))
def test_each_kind_can_be_created_edited_published_and_archived(kind):
    sb = _sb()
    admin = client(sb, user=ADMIN)
    res = admin.post(f"{BASE}/courses", json=KINDS[kind])
    assert res.status_code == 200, res.text
    course = res.json()["course"]
    cid = course["id"]
    assert course["status"] == "draft"
    assert course["listing_type"] == KINDS[kind]["listing_type"]
    assert cid not in _public_ids(sb), "a draft is invisible to learners"
    assert client(sb).get(f"/api/marketplace/resources/{cid}").status_code == 404

    edit = admin.put(f"{BASE}/courses/{cid}", json={
        "title": KINDS[kind]["title"] + " (revised)", "short_description": "Updated", "price_inr": 250,
        "original_price_inr": 400, "exam_tags": ["upsc-cse"], "language": "English",
        "instructor_id": "mentor-1",
    })
    assert edit.status_code == 200, edit.text
    edited = edit.json()["course"]
    assert edited["title"].endswith("(revised)") and edited["price_inr"] == 250
    assert edited["exam_tags"] == ["upsc-cse"] and edited["instructor_id"] == "mentor-1"
    assert edited["status"] == "draft"

    assert admin.post(f"{BASE}/courses/{cid}/publish").json()["course"]["status"] == "published"
    assert cid in _public_ids(sb)
    detail = client(sb).get(f"/api/marketplace/resources/{cid}").json()
    if kind == "book":
        assert detail["external_url"] == "https://store.example.com/indian-polity"
        assert detail["seller_payment_url"] is None
    else:
        assert detail["external_url"] is None
        assert detail["seller_payment_url"] == SELLER["seller_payment_url"]
        assert detail["seller_name"] == "Asha Rao"

    assert admin.post(f"{BASE}/courses/{cid}/archive").json()["course"]["status"] == "archived"
    assert cid not in _public_ids(sb)

    actions = [a["action"] for a in sb.db["admin_audit_logs"] if a["entity_id"] == cid]
    assert actions == ["marketplace.course.create", "marketplace.course.update",
                       "marketplace.course.publish", "marketplace.course.archive"]


# ── non-admins ────────────────────────────────────────────────────────────────

ADMIN_CALLS = [
    ("get", "/courses", None),
    ("post", "/courses", KINDS["notes"]),
    ("put", "/courses/c1", {"title": "x"}),
    ("post", "/courses/c1/publish", None),
    ("post", "/courses/c1/archive", None),
    ("get", "/providers", None),
    ("get", "/providers/lookup?email=new@example.com", None),
    ("put", "/providers/user-b", {"full_name": "Nikhil"}),
    ("post", "/providers/user-b/remove", None),
]


@pytest.mark.parametrize("method,path,body", ADMIN_CALLS)
def test_a_learner_gets_403_on_every_admin_route(method, path, body):
    sb = _sb()
    res = getattr(client(sb, user=LEARNER), method)(BASE + path, **({"json": body} if body is not None else {}))
    assert res.status_code == 403, res.text
    assert not sb.db.get("courses") and not sb.db.get("admin_audit_logs")
    assert sb.db["profiles"][1]["is_instructor"] is False


@pytest.mark.parametrize("method,path,body", ADMIN_CALLS)
def test_no_token_is_refused_on_every_admin_route(method, path, body):
    res = getattr(client(_sb()), method)(BASE + path, **({"json": body} if body is not None else {}))
    assert res.status_code in (401, 403)


# ── URL validation ────────────────────────────────────────────────────────────

BAD_URLS = ["javascript:alert(1)", "http://example.com/pay", "data:text/html,x", "//example.com", "ftp://example.com/x",
            "https://exa mple.com"]


@pytest.mark.parametrize("url", BAD_URLS)
def test_a_bad_seller_payment_link_is_rejected(url):
    res = client(_sb(), user=ADMIN).post(f"{BASE}/courses", json={**KINDS["notes"], "seller_payment_url": url})
    assert res.status_code == 422, res.text


@pytest.mark.parametrize("field", ["thumbnail_url", "preview_video_url"])
@pytest.mark.parametrize("url", BAD_URLS[:5])
def test_a_bad_thumbnail_or_preview_link_is_rejected_on_create_and_edit(field, url):
    sb = _sb()
    admin = client(sb, user=ADMIN)
    res = admin.post(f"{BASE}/courses", json={**KINDS["notes"], field: url})
    assert res.status_code == 422 and res.json()["detail"]["field"] == field
    cid = admin.post(f"{BASE}/courses", json=KINDS["notes"]).json()["course"]["id"]
    res = admin.put(f"{BASE}/courses/{cid}", json={field: url})
    assert res.status_code == 422 and res.json()["detail"]["field"] == field


@pytest.mark.parametrize("url", BAD_URLS[:5])
def test_a_bad_book_link_is_rejected(url):
    res = client(_sb(), user=ADMIN).post(f"{BASE}/courses", json={**KINDS["book"], "external_product_url": url})
    assert res.status_code == 422, res.text


def test_upi_and_https_payment_links_are_accepted():
    admin = client(_sb(), user=ADMIN)
    for url in ("upi://pay?pa=asha@upi&pn=Asha", "https://pages.razorpay.com/asha"):
        res = admin.post(f"{BASE}/courses", json={**KINDS["notes"], "seller_payment_url": url})
        assert res.status_code == 200, res.text


# ── rights confirmation ───────────────────────────────────────────────────────


@pytest.mark.parametrize("kind", ["notes", "mentor_lecture", "product"])
def test_a_seller_listing_cannot_be_created_without_the_rights_confirmation(kind):
    sb = _sb()
    payload = {**KINDS[kind], "seller_rights_confirmed": False}
    res = client(sb, user=ADMIN).post(f"{BASE}/courses", json=payload)
    assert res.status_code == 422
    assert res.json()["detail"]["code"] == "seller_rights_unconfirmed"
    assert not sb.db.get("courses")
    # also when no seller fields are sent at all
    bare = {"title": "Bare", "price_inr": 0, "listing_type": kind}
    assert client(sb, user=ADMIN).post(f"{BASE}/courses", json=bare).status_code == 422


def test_the_confirmation_is_recorded_in_the_audit_row():
    sb = _sb()
    client(sb, user=ADMIN).post(f"{BASE}/courses", json=KINDS["notes"])
    audit = sb.db["admin_audit_logs"][-1]
    assert audit["new_value"]["seller_rights_confirmed"] is True
    assert audit["actor_id"] == "admin-1"


# ── books ─────────────────────────────────────────────────────────────────────


def test_a_book_needs_its_external_link():
    payload = {k: v for k, v in KINDS["book"].items() if k != "external_product_url"}
    res = client(_sb(), user=ADMIN).post(f"{BASE}/courses", json=payload)
    assert res.status_code == 400 and "external_product_url" in res.json()["detail"]


def test_an_affiliate_book_needs_a_disclosure_and_shows_it():
    sb = _sb()
    admin = client(sb, user=ADMIN)
    res = admin.post(f"{BASE}/courses", json={**KINDS["book"], "is_affiliate": True})
    assert res.status_code == 400
    res = admin.post(f"{BASE}/courses", json={
        **KINDS["book"], "is_affiliate": True, "affiliate_disclosure": "We earn a small commission if you buy this."})
    assert res.status_code == 200, res.text
    cid = res.json()["course"]["id"]
    admin.post(f"{BASE}/courses/{cid}/publish")
    detail = client(sb).get(f"/api/marketplace/resources/{cid}").json()
    assert detail["is_affiliate"] is True
    assert detail["affiliate_disclosure"].startswith("We earn")
    assert detail["delivery_model"] == "affiliate_external"


def test_a_non_external_listing_never_exposes_an_external_link():
    sb = _sb()
    sb.db["courses"] = [{"id": "c9", "title": "Odd row", "status": "published", "price_inr": 10,
                         "delivery_model": "platform_course", "external_product_url": "https://x.example.com"},
                        {"id": "c10", "title": "Old bad row", "status": "published", "price_inr": 10,
                         "delivery_model": "affiliate_external", "external_product_url": "javascript:alert(1)"}]
    items = {r["id"]: r for r in client(sb).get("/api/marketplace/resources").json()["items"]}
    assert items["c9"]["external_url"] is None and items["c10"]["external_url"] is None


# ── edit: clearing fields, instructor ─────────────────────────────────────────


def test_edit_can_clear_optional_fields_and_the_instructor():
    sb = _sb()
    admin = client(sb, user=ADMIN)
    cid = admin.post(f"{BASE}/courses", json={
        **KINDS["notes"], "thumbnail_url": "https://cdn.example.com/t.png", "instructor_id": "mentor-1",
        "original_price_inr": 300, "short_description": "Short"}).json()["course"]["id"]
    res = admin.put(f"{BASE}/courses/{cid}", json={
        "thumbnail_url": "", "instructor_id": "", "original_price_inr": 0, "short_description": ""})
    assert res.status_code == 200, res.text
    course = res.json()["course"]
    assert course["thumbnail_url"] is None and course["instructor_id"] is None
    assert course["original_price_inr"] is None and course["short_description"] is None


def test_the_instructor_must_be_a_mentor_or_seller():
    sb = _sb()
    admin = client(sb, user=ADMIN)
    for who in ("user-b", "nobody"):
        res = admin.post(f"{BASE}/courses", json={**KINDS["notes"], "instructor_id": who})
        assert res.status_code == 422 and res.json()["detail"]["code"] == "instructor_not_provider"


def test_editing_a_missing_listing_is_404():
    assert client(_sb(), user=ADMIN).put(f"{BASE}/courses/nope", json={"title": "x y"}).status_code == 404


# ── add / remove mentor ───────────────────────────────────────────────────────


def test_lookup_finds_one_user_by_exact_email_or_phone():
    admin = client(_sb(), user=ADMIN)
    by_email = admin.get(f"{BASE}/providers/lookup", params={"email": " New@Example.com "})
    assert by_email.status_code == 200 and by_email.json()["user"]["id"] == "user-b"
    by_phone = admin.get(f"{BASE}/providers/lookup", params={"phone": "+91 98000-00002"})
    assert by_phone.status_code == 200 and by_phone.json()["user"]["id"] == "user-b"
    assert set(by_email.json()["user"]) == {
        "id", "full_name", "email", "instructor_bio", "avatar_url", "is_instructor", "instructor_topics"}


@pytest.mark.parametrize("params,status", [
    ({}, 422),
    ({"email": "new@example.com", "phone": "+919800000002"}, 422),
    ({"email": "new"}, 422),
    ({"email": "%@example.com"}, 422),
    ({"phone": "98"}, 422),
    ({"phone": "abc"}, 422),
    ({"email": "ghost@example.com"}, 404),
    ({"email": "new@example"}, 404),
])
def test_lookup_is_exact_and_never_a_list(params, status):
    res = client(_sb(), user=ADMIN).get(f"{BASE}/providers/lookup", params=params)
    assert res.status_code == status, res.text
    assert "items" not in res.json()


def test_add_mentor_sets_the_flag_and_profile_and_is_audited():
    sb = _sb()
    admin = client(sb, user=ADMIN)
    res = admin.put(f"{BASE}/providers/user-b", json={
        "full_name": " Nikhil Verma ", "instructor_bio": "CSAT mentor", "avatar_url": "https://cdn.example.com/n.png"})
    assert res.status_code == 200, res.text
    assert res.json()["provider"]["is_instructor"] is True
    row = sb.db["profiles"][1]
    assert row["is_instructor"] is True and row["full_name"] == "Nikhil Verma" and row["instructor_bio"] == "CSAT mentor"
    assert "user-b" in [p["id"] for p in admin.get(f"{BASE}/providers").json()["items"]]
    audit = sb.db["admin_audit_logs"][-1]
    assert audit["action"] == "marketplace.provider.update" and audit["entity_id"] == "user-b"
    assert audit["actor_id"] == "admin-1"


def test_add_mentor_rejects_a_bad_avatar_link_and_an_unknown_user():
    admin = client(_sb(), user=ADMIN)
    bad = admin.put(f"{BASE}/providers/user-b", json={"full_name": "Nikhil", "avatar_url": "javascript:alert(1)"})
    assert bad.status_code == 422
    assert admin.put(f"{BASE}/providers/ghost", json={"full_name": "Ghost"}).status_code == 404


def test_remove_mentor_is_soft_and_unlinks_their_listings():
    sb = _sb()
    admin = client(sb, user=ADMIN)
    cid = admin.post(f"{BASE}/courses", json={**KINDS["notes"], "instructor_id": "mentor-1"}).json()["course"]["id"]
    admin.post(f"{BASE}/courses/{cid}/publish")
    res = admin.post(f"{BASE}/providers/mentor-1/remove")
    assert res.status_code == 200, res.text
    assert res.json() == {"provider_id": "mentor-1", "is_instructor": False, "listings_unlinked": 1}
    profile = sb.db["profiles"][0]
    assert profile["is_instructor"] is False and profile["instructor_bio"] == "Polity", "nothing is deleted"
    course = next(c for c in sb.db["courses"] if c["id"] == cid)
    assert course["instructor_id"] is None and course["status"] == "published", "the listing stays"
    assert "mentor-1" not in [p["id"] for p in admin.get(f"{BASE}/providers").json()["items"]]
    audit = sb.db["admin_audit_logs"][-1]
    assert audit["action"] == "marketplace.provider.remove" and audit["new_value"]["listings_unlinked"] == [cid]
    assert admin.post(f"{BASE}/providers/ghost/remove").status_code == 404


# ── topics (migration 367) ────────────────────────────────────────────────────


def test_topics_are_cleaned_saved_and_shown_to_learners():
    sb = _sb()
    admin = client(sb, user=ADMIN)
    res = admin.put(f"{BASE}/providers/mentor-1", json={
        "full_name": "Meera", "instructor_topics": [" Polity ", "polity", "", "Essay   writing"]})
    assert res.status_code == 200, res.text
    assert res.json()["provider"]["instructor_topics"] == ["Polity", "Essay writing"]
    assert sb.db["profiles"][0]["instructor_topics"] == ["Polity", "Essay writing"]
    assert sb.db["admin_audit_logs"][-1]["new_value"]["instructor_topics"] == ["Polity", "Essay writing"]
    listed = admin.get(f"{BASE}/providers").json()["items"][0]
    assert listed["instructor_topics"] == ["Polity", "Essay writing"]

    cid = admin.post(f"{BASE}/courses", json={**KINDS["notes"], "instructor_id": "mentor-1"}).json()["course"]["id"]
    admin.post(f"{BASE}/courses/{cid}/publish")
    sb.db["profiles"][0]["courses"] = [c for c in sb.db["courses"] if c["id"] == cid]
    public = client(sb).get("/api/marketplace/providers").json()["items"]
    assert public[0]["topics"] == ["Polity", "Essay writing"]


def test_omitting_topics_leaves_them_and_an_empty_list_clears_them():
    sb = _sb()
    sb.db["profiles"][0]["instructor_topics"] = ["Polity"]
    admin = client(sb, user=ADMIN)
    admin.put(f"{BASE}/providers/mentor-1", json={"full_name": "Meera"})
    assert sb.db["profiles"][0]["instructor_topics"] == ["Polity"]
    admin.put(f"{BASE}/providers/mentor-1", json={"full_name": "Meera", "instructor_topics": []})
    assert sb.db["profiles"][0]["instructor_topics"] == []


@pytest.mark.parametrize("topics", [["x" * 41], [f"t{i}" for i in range(13)]])
def test_too_long_or_too_many_topics_are_rejected(topics):
    res = client(_sb(), user=ADMIN).put(f"{BASE}/providers/mentor-1", json={"full_name": "Meera", "instructor_topics": topics})
    assert res.status_code == 422
