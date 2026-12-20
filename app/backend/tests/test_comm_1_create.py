"""COMM-1 — learners create channels and study groups, with limits and owner controls."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import admin_community_governance, admin_moderation, community_runtime
from tests.persona_questions._stub import SBStub

USER = {"id": "11111111-1111-1111-1111-111111111111", "email": "u@example.com", "role": "user"}
OTHER = {"id": "33333333-3333-3333-3333-333333333333", "email": "o@example.com", "role": "user"}
ADMIN = {"id": "22222222-2222-2222-2222-222222222222", "email": "admin@example.com", "role": "admin"}
GUEST = {"id": "44444444-4444-4444-4444-444444444444", "role": "user", "is_anonymous": True}
SPACE = "aaaaaaaa-0000-0000-0000-000000000001"
EXAM = "eeeeeeee-0000-0000-0000-000000000001"


def _db() -> SBStub:
    return SBStub(
        {
            "community_spaces": [{"id": SPACE, "name": "UPSC", "slug": "upsc", "is_active": True}],
            "community_channels": [
                {"id": "chan-seed", "space_id": SPACE, "name": "Prelims Prep", "slug": "prelims-prep",
                 "channel_type": "discussion", "is_active": True}
            ],
            "community_threads": [],
            "study_groups": [],
            "study_group_members": [],
            "exams": [{"id": EXAM, "slug": "upsc-cse", "name": "UPSC CSE", "is_active": True}],
            "profiles": [{"id": USER["id"], "email": "u@example.com", "full_name": "Asha Learner"}],
            "moderation_items": [],
            "moderation_events": [],
            "moderation_severity_rubric": [{"version": "v1", "is_active": True}],
            "admin_audit_logs": [],
            "user_events": [],
        }
    )


def _client(sb: SBStub, user: dict = USER) -> TestClient:
    app = FastAPI()
    app.include_router(community_runtime.router, prefix="/api")
    app.include_router(admin_community_governance.router, prefix="/api")
    app.include_router(admin_moderation.router, prefix="/api")
    for dep in (community_runtime.get_current_user, community_runtime.get_optional_user,
                admin_community_governance.get_current_user, admin_moderation.get_current_user):
        app.dependency_overrides[dep] = lambda: user
    return TestClient(app)


@pytest.fixture
def sb(monkeypatch) -> SBStub:
    stub = _db()
    for module in (community_runtime, admin_community_governance, admin_moderation):
        monkeypatch.setattr(module, "get_supabase_admin", lambda: stub)
    return stub


def _code(resp) -> str:
    return resp.json()["detail"]["code"]


def _channel_names(client: TestClient) -> list[str]:
    spaces = client.get("/api/community/spaces").json()["spaces"]
    return [c["name"] for c in spaces[0]["channels"]]


def _group_names(client: TestClient) -> list[str]:
    return [g["name"] for g in client.get("/api/community/groups").json()["items"]]


# ── Channels ────────────────────────────────────────────────────────────────


def test_learner_creates_a_channel_that_is_live_and_theirs(sb):
    client = _client(sb)
    resp = client.post(f"/api/community/spaces/{SPACE}/channels",
                       json={"name": "  Mains   Answer Writing ", "description": "Daily answers."})
    assert resp.status_code == 200, resp.text
    channel = resp.json()["channel"]
    assert channel["name"] == "Mains Answer Writing"
    assert channel["slug"] == "mains-answer-writing"
    assert channel["isOwner"] is True and channel["status"] == "active"
    row = sb.db["community_channels"][-1]
    assert row["created_by"] == USER["id"] and row["description"] == "Daily answers."
    assert "Mains Answer Writing" in _channel_names(client)
    # Another learner sees it, but not as its owner.
    theirs = _client(sb, OTHER).get("/api/community/spaces").json()["spaces"][0]["channels"]
    assert [c["isOwner"] for c in theirs if c["name"] == "Mains Answer Writing"] == [False]


def test_space_can_be_addressed_by_slug_and_unknown_space_is_404(sb):
    client = _client(sb)
    assert client.post("/api/community/spaces/upsc/channels", json={"name": "Optional"}).status_code == 200
    missing = client.post("/api/community/spaces/nope/channels", json={"name": "Optional two"})
    assert missing.status_code == 404 and _code(missing) == "space_not_found"


def test_anonymous_account_cannot_create(sb):
    client = _client(sb, GUEST)
    channel = client.post(f"/api/community/spaces/{SPACE}/channels", json={"name": "Guest channel"})
    group = client.post("/api/community/groups", json={"name": "Guest group"})
    for resp in (channel, group):
        assert resp.status_code == 403 and _code(resp) == "anonymous_not_allowed"
    assert len(sb.db["community_channels"]) == 1 and sb.db["study_groups"] == []


def test_fourth_channel_in_seven_days_is_rate_limited_but_an_old_one_does_not_count(sb):
    client = _client(sb)
    for i in range(3):
        assert client.post(f"/api/community/spaces/{SPACE}/channels", json={"name": f"Channel {i}"}).status_code == 200
    fourth = client.post(f"/api/community/spaces/{SPACE}/channels", json={"name": "Channel 3"})
    assert fourth.status_code == 429 and _code(fourth) == "rate_limited"
    # Archiving one does not free a slot.
    first = sb.db["community_channels"][1]
    assert client.patch(f"/api/community/channels/{first['id']}", json={"archive": True}).status_code == 200
    assert client.post(f"/api/community/spaces/{SPACE}/channels", json={"name": "Channel 4"}).status_code == 429
    # Once it is older than the window, it does.
    first["created_at"] = (datetime.now(timezone.utc) - timedelta(days=8)).isoformat()
    assert client.post(f"/api/community/spaces/{SPACE}/channels", json={"name": "Channel 5"}).status_code == 200
    # The limit is per learner.
    assert _client(sb, OTHER).post(f"/api/community/spaces/{SPACE}/channels", json={"name": "Other's"}).status_code == 200


def test_duplicate_channel_name_is_rejected_case_insensitively(sb):
    client = _client(sb)
    dup = client.post(f"/api/community/spaces/{SPACE}/channels", json={"name": "prelims PREP"})
    assert dup.status_code == 409 and _code(dup) == "name_taken"


@pytest.mark.parametrize("name", ["ab", "x" * 61, "   ", "---"])
def test_channel_and_group_names_outside_3_to_60_are_rejected(sb, name):
    client = _client(sb)
    for resp in (client.post(f"/api/community/spaces/{SPACE}/channels", json={"name": name}),
                 client.post("/api/community/groups", json={"name": name})):
        assert resp.status_code == 422 and _code(resp) == "invalid_name"


def test_name_bounds_are_inclusive_and_long_description_is_rejected(sb):
    client = _client(sb)
    assert client.post(f"/api/community/spaces/{SPACE}/channels", json={"name": "abc"}).status_code == 200
    assert client.post(f"/api/community/spaces/{SPACE}/channels", json={"name": "y" * 60}).status_code == 200
    long = client.post("/api/community/groups", json={"name": "Okay name", "description": "d" * 301})
    assert long.status_code == 422 and _code(long) == "invalid_description"


def test_only_the_owner_or_an_admin_can_patch_a_channel(sb):
    cid = _client(sb).post(f"/api/community/spaces/{SPACE}/channels", json={"name": "Essay club"}).json()["channel"]["id"]
    stranger = _client(sb, OTHER).patch(f"/api/community/channels/{cid}", json={"name": "Hijacked"})
    assert stranger.status_code == 403 and _code(stranger) == "not_owner"
    owner = _client(sb).patch(f"/api/community/channels/{cid}", json={"name": "Essay circle", "description": "Weekly."})
    assert owner.status_code == 200 and owner.json()["channel"]["name"] == "Essay circle"
    taken = _client(sb).patch(f"/api/community/channels/{cid}", json={"name": "Prelims prep"})
    assert taken.status_code == 409 and _code(taken) == "name_taken"
    assert _client(sb, ADMIN).patch(f"/api/community/channels/{cid}", json={"description": "Admin edit."}).status_code == 200
    assert sb.db["admin_audit_logs"][-1]["action"] == "community.channel.update"
    # A learner cannot patch a seeded channel nobody owns.
    assert _client(sb).patch("/api/community/channels/chan-seed", json={"name": "Mine now"}).status_code == 403


def test_archived_channel_leaves_the_list_and_closes_to_threads(sb):
    client = _client(sb)
    cid = client.post(f"/api/community/spaces/{SPACE}/channels", json={"name": "Essay club"}).json()["channel"]["id"]
    tid = client.post(f"/api/community/channels/{cid}/threads",
                      json={"title": "First essay", "body": "A thread from before the archive."}).json()["id"]
    assert client.get(f"/api/community/channels/{cid}/threads/{tid}").status_code == 200
    assert client.patch(f"/api/community/channels/{cid}", json={"archive": True}).status_code == 200
    assert "Essay club" not in _channel_names(client)
    assert client.get(f"/api/community/channels/{cid}/threads/{tid}").status_code == 404
    reply = client.post(f"/api/community/channels/{cid}/threads/{tid}/replies", json={"body": "Too late to reply."})
    assert reply.status_code == 404
    assert client.get(f"/api/community/channels/{cid}/threads").status_code == 404
    post = client.post(f"/api/community/channels/{cid}/threads",
                       json={"title": "Still open?", "body": "This should not be accepted."})
    assert post.status_code == 404
    # The owner cannot revive it, and the name is free again.
    again = client.patch(f"/api/community/channels/{cid}", json={"name": "Essay club 2"})
    assert again.status_code == 409 and _code(again) == "not_editable"
    assert _client(sb, OTHER).post(f"/api/community/spaces/{SPACE}/channels", json={"name": "Essay club"}).status_code == 200


def test_admin_hide_removes_a_channel_from_learners_and_shows_its_creator_to_admins(sb):
    client = _client(sb)
    cid = client.post(f"/api/community/spaces/{SPACE}/channels", json={"name": "Spam corner"}).json()["channel"]["id"]
    admin = _client(sb, ADMIN)
    assert _client(sb).post(f"/api/admin/community/channels/{cid}/hide", json={"reason": "spam links"}).status_code == 403
    hidden = admin.post(f"/api/admin/community/channels/{cid}/hide", json={"reason": "spam links posted"})
    assert hidden.status_code == 200 and hidden.json()["status"] == "hidden"
    assert sb.db["admin_audit_logs"][-1]["action"] == "admin.channel.hide"
    assert "Spam corner" not in _channel_names(client)
    assert client.get(f"/api/community/channels/{cid}/threads").status_code == 404
    # The owner cannot edit their way out, and the name stays taken while hidden.
    assert _code(client.patch(f"/api/community/channels/{cid}", json={"name": "Clean corner"})) == "not_editable"
    assert _code(_client(sb, OTHER).post(f"/api/community/spaces/{SPACE}/channels", json={"name": "spam corner"})) == "name_taken"
    listed = admin.get("/api/admin/community/channels?status=hidden").json()
    assert [(c["name"], c["created_by_name"], c["space_name"]) for c in listed["items"]] == [("Spam corner", "Asha Learner", "UPSC")]
    assert admin.post(f"/api/admin/community/channels/{cid}/hide", json={"reason": "spam links posted"}).status_code == 409
    restored = admin.post(f"/api/admin/community/channels/{cid}/hide",
                          json={"reason": "appeal accepted", "payload": {"unhide": True}})
    assert restored.status_code == 200 and "Spam corner" in _channel_names(client)


# ── Study groups ────────────────────────────────────────────────────────────


def test_learner_creates_a_group_and_joins_it_as_owner(sb):
    client = _client(sb)
    resp = client.post("/api/community/groups", json={"name": "Polity sprint", "description": "Two chapters a day.",
                                                      "exam": "upsc-cse", "visibility": "public"})
    assert resp.status_code == 200, resp.text
    group = resp.json()["group"]
    assert group["exam"] == "UPSC CSE" and group["examId"] == EXAM
    assert group["isMine"] is True and group["isOwner"] is True
    assert group["capacity"] == 50 and group["members"] == 1 and group["visibility"] == "open"
    row = sb.db["study_groups"][0]
    assert row["created_by"] == USER["id"] and row["group_type"] == "exam_specific" and row["exam_id"] == EXAM
    assert sb.db["study_group_members"] == [
        {"group_id": row["id"], "user_id": USER["id"], "role": "owner", "status": "active",
         "id": sb.db["study_group_members"][0]["id"]}
    ]
    listed = _client(sb, OTHER).get("/api/community/groups").json()["items"]
    assert [(g["name"], g["isMine"], g["isOwner"], g["exam"]) for g in listed] == [("Polity sprint", False, False, "UPSC CSE")]


def test_group_without_an_exam_is_a_general_group(sb):
    group = _client(sb).post("/api/community/groups", json={"name": "Early risers", "max_members": 200}).json()["group"]
    assert group["exam"] == "General" and group["capacity"] == 200
    assert sb.db["study_groups"][0]["group_type"] == "behavior"


@pytest.mark.parametrize(
    "body, code",
    [
        ({"name": "Big group", "max_members": 201}, "invalid_max_members"),
        ({"name": "Tiny group", "max_members": 1}, "invalid_max_members"),
        ({"name": "Secret group", "visibility": "private"}, "invalid_visibility"),
        ({"name": "Ghost exam", "exam": "not-an-exam"}, "invalid_exam"),
    ],
)
def test_group_field_limits(sb, body, code):
    resp = _client(sb).post("/api/community/groups", json=body)
    assert resp.status_code == 422 and _code(resp) == code
    assert sb.db["study_groups"] == []


def test_fourth_group_in_seven_days_is_rate_limited(sb):
    client = _client(sb)
    for i in range(3):
        assert client.post("/api/community/groups", json={"name": f"Group {i}"}).status_code == 200
    fourth = client.post("/api/community/groups", json={"name": "Group 3"})
    assert fourth.status_code == 429 and _code(fourth) == "rate_limited"
    # Channels and groups are counted separately.
    assert client.post(f"/api/community/spaces/{SPACE}/channels", json={"name": "Still allowed"}).status_code == 200


def test_duplicate_group_name_is_rejected_within_an_exam_only(sb):
    client = _client(sb)
    assert client.post("/api/community/groups", json={"name": "Polity sprint", "exam": EXAM}).status_code == 200
    dup = _client(sb, OTHER).post("/api/community/groups", json={"name": "POLITY Sprint", "exam": "upsc-cse"})
    assert dup.status_code == 409 and _code(dup) == "name_taken"
    # Same name with no exam is a different bucket.
    assert _client(sb, OTHER).post("/api/community/groups", json={"name": "Polity sprint"}).status_code == 200
    assert _code(client.post("/api/community/groups", json={"name": "polity sprint"})) == "name_taken"


def test_only_the_owner_or_an_admin_can_patch_a_group(sb):
    gid = _client(sb).post("/api/community/groups", json={"name": "Polity sprint"}).json()["group"]["id"]
    stranger = _client(sb, OTHER).patch(f"/api/community/groups/{gid}", json={"archive": True})
    assert stranger.status_code == 403 and _code(stranger) == "not_owner"
    owner = _client(sb).patch(f"/api/community/groups/{gid}", json={"name": "Polity marathon", "description": "Longer."})
    assert owner.status_code == 200 and owner.json()["group"]["name"] == "Polity marathon"
    assert _code(_client(sb).patch(f"/api/community/groups/{gid}", json={})) == "nothing_to_update"
    assert _client(sb, ADMIN).patch(f"/api/community/groups/{gid}", json={"description": "Admin edit."}).status_code == 200


def test_group_archived_by_owner_is_hidden_from_learners(sb):
    client = _client(sb)
    gid = client.post("/api/community/groups", json={"name": "Polity sprint"}).json()["group"]["id"]
    assert client.patch(f"/api/community/groups/{gid}", json={"archive": True}).status_code == 200
    assert _group_names(client) == []
    assert _client(sb, OTHER).get(f"/api/community/groups/{gid}").status_code == 404
    assert _client(sb, OTHER).post(f"/api/community/groups/{gid}/join").status_code == 409
    assert client.get(f"/api/community/groups/{gid}").status_code == 200  # its owner still can open it
    assert _code(client.patch(f"/api/community/groups/{gid}", json={"name": "Back again"})) == "not_editable"


def test_group_archived_by_admin_is_hidden_from_learners_and_listed_with_its_creator(sb):
    client = _client(sb)
    gid = client.post("/api/community/groups", json={"name": "Paid leaks"}).json()["group"]["id"]
    admin = _client(sb, ADMIN)
    assert admin.post(f"/api/admin/community/groups/{gid}/archive", json={"reason": "selling leaked papers"}).status_code == 200
    assert _group_names(_client(sb, OTHER)) == []
    assert _client(sb, OTHER).get(f"/api/community/groups/{gid}").status_code == 404
    listed = admin.get("/api/admin/community/groups?status=archived").json()["items"]
    assert [(g["name"], g["created_by_name"]) for g in listed] == [("Paid leaks", "Asha Learner")]


def test_invite_link_group_is_not_browsable_but_opens_and_joins_by_id(sb):
    gid = _client(sb).post("/api/community/groups", json={"name": "Batch of six", "visibility": "invite"}).json()["group"]["id"]
    other = _client(sb, OTHER)
    assert _group_names(other) == []
    assert _group_names(_client(sb)) == ["Batch of six"]
    assert other.get(f"/api/community/groups/{gid}").json()["group"]["visibility"] == "invite-only"
    assert other.post(f"/api/community/groups/{gid}/join").status_code == 200
    assert _group_names(other) == ["Batch of six"]


def test_join_respects_max_members_and_keeps_the_owner_role(sb):
    client = _client(sb)
    gid = client.post("/api/community/groups", json={"name": "Pair up", "max_members": 2}).json()["group"]["id"]
    assert client.post(f"/api/community/groups/{gid}/join").status_code == 200
    assert sb.db["study_group_members"][0]["role"] == "owner"
    assert _client(sb, OTHER).post(f"/api/community/groups/{gid}/join").status_code == 200
    full = _client(sb, ADMIN).post(f"/api/community/groups/{gid}/join")
    assert full.status_code == 409 and _code(full) == "group_full"


def test_failed_owner_membership_rolls_the_group_back(sb, monkeypatch):
    real_table = sb.table

    def table(name):
        if name == "study_group_members":
            raise RuntimeError("members table down")
        return real_table(name)

    monkeypatch.setattr(sb, "table", table)
    resp = TestClient(_client(sb).app, raise_server_exceptions=False).post("/api/community/groups", json={"name": "Orphan"})
    assert resp.status_code == 500
    assert sb.db["study_groups"] == []


# ── Reporting ───────────────────────────────────────────────────────────────


@pytest.mark.parametrize("entity_type", ["community_channel", "study_group"])
def test_channels_and_groups_can_be_reported_into_the_moderation_queue(sb, entity_type):
    resp = _client(sb, OTHER).post("/api/moderation/report",
                                   json={"entity_type": entity_type, "entity_id": "some-id", "reason": "spam links"})
    assert resp.status_code == 200, resp.text
    assert sb.db["moderation_items"][0]["entity_type"] == entity_type
    assert sb.db["moderation_items"][0]["reporter_id"] == OTHER["id"]
