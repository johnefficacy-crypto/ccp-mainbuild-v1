"""Durable community/social runtime routes.

These routes intentionally shadow the older seed-backed community endpoints.
They use the canonical tables that already exist for forum, study groups,
accountability partners, mentor bookings, marketplace mentors, and the
community resource library.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, HttpUrl

from app.core.rate_limit import limit_ip, limit_user, limit_user_or_ip
from app.core.auth import get_current_user, get_optional_user, require_admin
from app.db.supabase_client import get_supabase_admin
from app.privacy.user_data_registry import DELETED_USER_LABEL  # PRIV-1
from app.payments.direct_pay import LISTING_COLUMNS, listing_fields
from app.payments.gate import require_payments_enabled


router = APIRouter(tags=["community-runtime"])


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _is_uuid(value: Any) -> bool:
    try:
        UUID(str(value))
        return True
    except (TypeError, ValueError, AttributeError):
        return False


def _rows(query) -> list[dict[str, Any]]:
    return query.execute().data or []


def _first(query) -> dict[str, Any] | None:
    rows = _rows(query.limit(1))
    return rows[0] if rows else None


def _resolve_channel_id(sb, channel_ref: str) -> str | None:
    """Resolve channel route param to canonical UUID id.

    Supports both UUID ids and slug-based ids used by seeded/demo data.
    Non-UUID refs are looked up against the `id` column first (covers
    seed/demo data whose id is itself slug-shaped) and then against the
    `slug` column (real production data with a UUID id + separate slug).
    """
    if _is_uuid(channel_ref):
        return channel_ref
    row = _safe(
        lambda: _first(sb.table("community_channels").select("id").eq("id", channel_ref))
    )
    if row:
        return row.get("id")
    row = _first(sb.table("community_channels").select("id").eq("slug", channel_ref))
    return row.get("id") if row else None


def _resolve_thread_id(sb, channel_id: str, thread_ref: str) -> str | None:
    """Resolve thread route param to canonical UUID id within a channel.

    Accepts UUID ids directly and falls back to slug/title matching for
    non-UUID route values (ex: ``/threads/f1`` from legacy UI state).
    """
    if _is_uuid(thread_ref):
        return thread_ref
    for key in ("slug", "legacy_key", "thread_code"):
        row = _safe(
            lambda: _first(
                sb.table("community_threads")
                .select("id")
                .eq("channel_id", channel_id)
                .eq(key, thread_ref)
            )
        )
        if row:
            return row.get("id")
    # Last-resort deterministic fallback: oldest visible thread in channel for
    # short legacy ids that are not persisted in DB columns.
    fallback = _first(
        sb.table("community_threads")
        .select("id")
        .eq("channel_id", channel_id)
        .eq("status", "visible")
        .order("created_at")
    )
    return fallback.get("id") if fallback else None


def _safe(call, default=None):
    try:
        return call()
    except Exception:
        return default


def _profile_name(row: dict[str, Any] | None, fallback: str | None = None) -> str | None:
    if not row:
        return fallback
    return row.get("display_name") or row.get("full_name") or fallback


def _audit(sb, actor: dict, action: str, entity_type: str, entity_id: str | None, payload: dict | None = None) -> None:
    _safe(
        lambda: sb.table("admin_audit_logs")
        .insert(
            {
                "actor_id": actor.get("id"),
                "actor_email": actor.get("email"),
                "action": action,
                "entity_type": entity_type,
                "entity_id": entity_id,
                "new_value": payload or {},
                "notes": "community_runtime",
            }
        )
        .execute()
    )


def _event(sb, user_id: str, event_name: str, metadata: dict | None = None) -> None:
    _safe(
        lambda: sb.table("user_events")
        .insert(
            {
                "user_id": user_id,
                "event_name": event_name,
                "event_type": "community",
                "source": "community_runtime",
                "metadata": metadata or {},
            }
        )
        .execute()
    )


def _notify(sb, user_id: str | None, alert_type: str, explanation: dict | None = None) -> None:
    if not user_id:
        return
    _safe(
        lambda: sb.table("notification_alerts")
        .insert(
            {
                "user_id": user_id,
                "alert_type": alert_type,
                "priority": 2,
                "explanation": explanation or {},
            }
        )
        .execute()
    )


def _rpc_inc(sb, fn_name: str, params: dict[str, Any], fallback_table: str, fallback_id: str, fallback_col: str, fallback_delta: int) -> int | None:
    """Call an atomic-increment RPC. Returns the post-update counter value.

    Falls back to a best-effort read-modify-write if the RPC is unavailable
    (e.g. older deployments without migration 089). The fallback is racy by
    construction and only exists so the endpoint doesn't 500 in that case.
    """
    try:
        result = sb.rpc(fn_name, params).execute()
        value = getattr(result, "data", None)
        if isinstance(value, list) and value:
            value = value[0]
        if isinstance(value, dict):
            value = next(iter(value.values()), None)
        if value is not None:
            return int(value)
    except Exception:
        pass
    current = _first(sb.table(fallback_table).select(f"id, {fallback_col}").eq("id", fallback_id))
    if not current:
        return None
    new_val = max(0, (current.get(fallback_col) or 0) + fallback_delta)
    sb.table(fallback_table).update({fallback_col: new_val}).eq("id", fallback_id).execute()
    return new_val


# COMM-1 — learner-created channels and study groups.
#
# Limits locked 2026-12-20: permanent accounts only, at most three channels and
# three groups created per learner in any seven days, names of 3–60 characters,
# descriptions of at most 300, and no two names alike (ignoring case) in one
# space or for one exam. Every refusal carries a machine code the client maps
# to plain words.

CREATE_LIMIT = 3
CREATE_WINDOW_DAYS = 7
NAME_MIN_LEN = 3
NAME_MAX_LEN = 60
DESCRIPTION_MAX_LEN = 300
GROUP_DEFAULT_MAX_MEMBERS = 50
GROUP_MAX_MEMBERS_CAP = 200
GROUP_VISIBILITIES = {"public", "invite"}
_ADMIN_ROLES = {"admin", "super_admin"}


def _coded(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail={"code": code, "message": message})


def _is_admin(user: dict | None) -> bool:
    return (user or {}).get("role") in _ADMIN_ROLES


def _require_permanent_account(user: dict) -> None:
    if user.get("is_anonymous"):
        raise _coded(403, "anonymous_not_allowed", "Create an account to do this. Guest sessions can't create channels or groups.")


def _clean_name(raw: Any) -> str:
    name = " ".join(str(raw or "").split())
    if not (NAME_MIN_LEN <= len(name) <= NAME_MAX_LEN) or not any(ch.isalnum() for ch in name):
        raise _coded(422, "invalid_name", f"Names must be {NAME_MIN_LEN} to {NAME_MAX_LEN} characters long.")
    return name


def _clean_description(raw: Any) -> str | None:
    text = str(raw or "").strip()
    if len(text) > DESCRIPTION_MAX_LEN:
        raise _coded(422, "invalid_description", f"Descriptions can be at most {DESCRIPTION_MAX_LEN} characters long.")
    return text or None


def _enforce_create_limit(sb, table: str, user: dict, noun: str) -> None:
    """At most CREATE_LIMIT rows created by this learner in the rolling window.

    Archived and hidden rows still count, so archiving does not buy a new slot.
    """
    if _is_admin(user):
        return
    since = (datetime.now(timezone.utc) - timedelta(days=CREATE_WINDOW_DAYS)).isoformat()
    recent = _rows(sb.table(table).select("id").eq("created_by", user["id"]).gte("created_at", since).limit(CREATE_LIMIT))
    if len(recent) >= CREATE_LIMIT:
        raise _coded(
            429,
            "rate_limited",
            f"You can create up to {CREATE_LIMIT} {noun} every {CREATE_WINDOW_DAYS} days. Try again later.",
        )


def _same_name_rows(query, name: str) -> list[dict[str, Any]]:
    """Rows whose name equals ``name`` ignoring case. The ILIKE narrows the read;
    the exact comparison here is what decides, so a wildcard cannot over-match."""
    pattern = name.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    wanted = name.casefold()
    return [r for r in _rows(query.ilike("name", pattern)) if " ".join(str(r.get("name") or "").split()).casefold() == wanted]


def _is_duplicate_error(exc: Exception) -> bool:
    text = str(exc).lower()
    return "23505" in text or "duplicate key" in text


def _channel_status(row: dict[str, Any]) -> str:
    return row.get("status") or "active"


def _slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:48].strip("-") or "channel"


def _resolve_space(sb, space_ref: str) -> dict[str, Any] | None:
    key = "id" if _is_uuid(space_ref) else "slug"
    row = _first(sb.table("community_spaces").select("id, is_active").eq(key, space_ref))
    return row if row and row.get("is_active", True) else None


def _open_channel(sb, channel_id: str) -> dict[str, Any] | None:
    """The channel row when learners may still read and post in it."""
    row = _first(sb.table("community_channels").select("*").eq("id", channel_id))
    if not row or row.get("is_active") is False or _channel_status(row) != "active":
        return None
    return row


# Community / forum


def _shape_space(row: dict[str, Any], channels: list[dict[str, Any]], uid: str | None = None) -> dict[str, Any]:
    return {
        "id": row.get("id"),
        "name": row.get("name") or row.get("slug"),
        "label": row.get("name") or row.get("slug"),
        "slug": row.get("slug"),
        "description": row.get("description"),
        "members": row.get("member_count") or 0,
        "online": 0,
        "channels": [_shape_channel(c, uid) for c in channels],
    }


def _shape_channel(row: dict[str, Any], uid: str | None = None) -> dict[str, Any]:
    locked = row.get("locked_admin_write")
    if locked is None:
        locked = row.get("channel_type") in {"official", "admin"}
    return {
        "id": row.get("id"),
        "name": row.get("name") or row.get("slug"),
        "slug": row.get("slug"),
        "purpose": row.get("purpose") or row.get("description") or row.get("channel_type") or "Discussion channel.",
        "description": row.get("description"),
        "status": _channel_status(row),
        "isOwner": bool(uid and row.get("created_by") == uid),
        "lockedAdminWrite": bool(locked),
        "unread": 0,
        "pinned": row.get("pinned_count") or 0,
        "members": row.get("member_count") or 0,
    }


def _shape_thread(row: dict[str, Any], uid: str | None = None, replies: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    author = row.get("profiles") if isinstance(row.get("profiles"), dict) else None
    return {
        "id": row.get("id"),
        "channelId": row.get("channel_id"),
        "title": row.get("title"),
        "body": row.get("body"),
        "author": row.get("author_id"),
        "authorName": _profile_name(author, row.get("author_id") or DELETED_USER_LABEL),
        "flair": row.get("flair") or row.get("tag") or "discussion",
        "upvotes": row.get("vote_count") or 0,
        "downvotes": 0,
        "netVotes": row.get("vote_count") or 0,
        "youVoted": row.get("you_voted") if uid else 0,
        "replies": row.get("reply_count") or len(replies or []),
        "createdAt": row.get("created_at") or row.get("updated_at"),
        "pinned": bool(row.get("is_pinned")),
        "repliesLocked": bool(row.get("is_locked")),
        "topReplies": replies or [],
    }


def _shape_reply(row: dict[str, Any], uid: str | None = None) -> dict[str, Any]:
    author = row.get("profiles") if isinstance(row.get("profiles"), dict) else None
    return {
        "id": row.get("id"),
        "author": row.get("author_id"),
        "authorName": _profile_name(author, row.get("author_id") or DELETED_USER_LABEL),
        "body": row.get("body"),
        "upvotes": row.get("vote_count") or 0,
        "netVotes": row.get("vote_count") or 0,
        "youVoted": row.get("you_voted") if uid else 0,
        "createdAt": row.get("created_at"),
    }


@router.get("/community/spaces", dependencies=[Depends(limit_user_or_ip("public.read.community"))])
async def list_spaces(user: dict | None = Depends(get_optional_user)):
    sb = get_supabase_admin()
    uid = (user or {}).get("id")
    spaces = _rows(
        sb.table("community_spaces")
        .select("id, name, slug, description, is_active, created_at")
        .eq("is_active", True)
        .order("created_at")
    )
    # select("*"): status / description / created_by arrive with migration 354,
    # and naming them here would break this read on a database without it.
    channels = _rows(
        sb.table("community_channels")
        .select("*")
        .eq("is_active", True)
        .order("created_at")
    )
    by_space: dict[str, list[dict[str, Any]]] = {}
    for channel in channels:
        if _channel_status(channel) != "active":
            continue  # archived by its owner, or hidden by an admin
        by_space.setdefault(str(channel.get("space_id")), []).append(channel)
    return {
        "spaces": [_shape_space(s, by_space.get(str(s.get("id")), []), uid) for s in spaces],
        "users": {},
        "threads": {},
        "flairs": {},
        "channel_rules": {},
    }


@router.get("/community/channels/{channel_id}/threads", dependencies=[Depends(limit_user_or_ip("public.read.community"))])
async def list_channel_threads(
    channel_id: str,
    sort: str = Query(default="hot"),
    user: dict | None = Depends(get_optional_user),
):
    sb = get_supabase_admin()
    resolved_channel_id = _resolve_channel_id(sb, channel_id)
    if not resolved_channel_id or not _open_channel(sb, resolved_channel_id):
        raise HTTPException(status_code=404, detail="Channel not found")
    q = (
        sb.table("community_threads")
        .select("id, channel_id, author_id, title, body, status, is_locked, reply_count, vote_count, created_at, updated_at")
        .eq("channel_id", resolved_channel_id)
        .eq("status", "visible")
    )
    if sort == "new":
        q = q.order("created_at", desc=True)
    elif sort == "unanswered":
        q = q.eq("reply_count", 0).order("created_at", desc=True)
    else:
        q = q.order("vote_count", desc=True).order("created_at", desc=True)
    return {"items": [_shape_thread(t, (user or {}).get("id")) for t in _rows(q.limit(50))], "channelId": channel_id}


@router.get("/community/channels/{channel_id}/threads/{thread_id}", dependencies=[Depends(limit_user_or_ip("public.read.community"))])
async def get_channel_thread(channel_id: str, thread_id: str, user: dict | None = Depends(get_optional_user)):
    sb = get_supabase_admin()
    resolved_channel_id = _resolve_channel_id(sb, channel_id)
    if not resolved_channel_id or not _open_channel(sb, resolved_channel_id):
        raise HTTPException(status_code=404, detail="Channel not found")
    resolved_thread_id = _resolve_thread_id(sb, resolved_channel_id, thread_id)
    if not resolved_thread_id:
        raise HTTPException(status_code=404, detail="Thread not found")
    thread = _first(
        sb.table("community_threads")
        .select("id, channel_id, author_id, title, body, status, is_locked, reply_count, vote_count, created_at, updated_at")
        .eq("id", resolved_thread_id)
        .eq("channel_id", resolved_channel_id)
    )
    if not thread or thread.get("status") != "visible":
        raise HTTPException(status_code=404, detail="Thread not found")
    replies = _rows(
        sb.table("community_replies")
        .select("id, thread_id, author_id, body, status, vote_count, created_at")
        .eq("thread_id", resolved_thread_id)
        .eq("status", "visible")
        .order("created_at")
    )
    shaped = [_shape_reply(r, (user or {}).get("id")) for r in replies]
    return {"thread": _shape_thread(thread, (user or {}).get("id"), shaped), "replies": shaped}


class ThreadCreate(BaseModel):
    title: str = Field(min_length=6, max_length=160)
    body: str = Field(min_length=10, max_length=4000)
    flair: str | None = Field(default="discussion", max_length=24)


@router.post("/community/channels/{channel_id}/threads", dependencies=[Depends(limit_user("community.post"))])
async def create_channel_thread(channel_id: str, payload: ThreadCreate, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    resolved_channel_id = _resolve_channel_id(sb, channel_id)
    if not resolved_channel_id:
        raise HTTPException(status_code=404, detail="Channel not found")
    channel = _open_channel(sb, resolved_channel_id)
    if not channel:
        raise HTTPException(status_code=404, detail="Channel not found")
    if channel.get("channel_type") in {"official", "admin"} and user.get("role") not in {"admin", "super_admin"}:
        raise HTTPException(status_code=403, detail="Channel is admin-write only")
    inserted = _rows(
        sb.table("community_threads")
        .insert(
            {
                "space_id": channel.get("space_id"),
                "channel_id": resolved_channel_id,
                "author_id": user["id"],
                "title": payload.title.strip(),
                "body": payload.body.strip(),
                "status": "visible",
            }
        )
    )
    if not inserted:
        raise HTTPException(status_code=500, detail="Could not create thread")
    _event(sb, user["id"], "community.thread.created", {"thread_id": inserted[0]["id"], "channel_id": resolved_channel_id})
    return _shape_thread(inserted[0], user["id"])


class ReplyCreate(BaseModel):
    body: str = Field(min_length=1, max_length=4000)


@router.post("/community/channels/{channel_id}/threads/{thread_id}/replies", dependencies=[Depends(limit_user("community.post"))])
async def create_thread_reply(channel_id: str, thread_id: str, payload: ReplyCreate, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    resolved_channel_id = _resolve_channel_id(sb, channel_id)
    if not resolved_channel_id or not _open_channel(sb, resolved_channel_id):
        raise HTTPException(status_code=404, detail="Channel not found")
    resolved_thread_id = _resolve_thread_id(sb, resolved_channel_id, thread_id)
    if not resolved_thread_id:
        raise HTTPException(status_code=404, detail="Thread not found")
    thread = _first(
        sb.table("community_threads")
        .select("id, author_id, is_locked, reply_count")
        .eq("id", resolved_thread_id)
        .eq("channel_id", resolved_channel_id)
    )
    if not thread:
        raise HTTPException(status_code=404, detail="Thread not found")
    if thread.get("is_locked"):
        raise HTTPException(status_code=423, detail="Replies are locked on this thread")
    inserted = _rows(
        sb.table("community_replies")
        .insert({"thread_id": resolved_thread_id, "author_id": user["id"], "body": payload.body.strip(), "status": "visible"})
    )
    _rpc_inc(
        sb,
        "community_inc_thread_reply_count",
        {"p_thread_id": resolved_thread_id, "p_delta": 1},
        "community_threads", resolved_thread_id, "reply_count", 1,
    )
    _event(sb, user["id"], "community.reply.created", {"thread_id": resolved_thread_id})
    _notify(sb, thread.get("author_id"), "community_reply", {"thread_id": resolved_thread_id})
    return _shape_reply(inserted[0], user["id"]) if inserted else {}


class VotePayload(BaseModel):
    direction: int = Field(default=1)


@router.post("/community/channels/{channel_id}/threads/{thread_id}/vote", dependencies=[Depends(limit_user("community.vote"))])
async def vote_channel_thread(channel_id: str, thread_id: str, payload: VotePayload, user: dict = Depends(get_current_user)):
    if payload.direction not in (-1, 0, 1):
        raise HTTPException(status_code=400, detail="direction must be -1, 0, or 1")
    sb = get_supabase_admin()
    thread = _first(sb.table("community_threads").select("id, vote_count").eq("id", thread_id).eq("channel_id", channel_id))
    if not thread:
        raise HTTPException(status_code=404, detail="Thread not found")
    existing = _first(sb.table("community_votes").select("id, vote").eq("thread_id", thread_id).eq("user_id", user["id"]))
    old_vote = int((existing or {}).get("vote") or 0)
    new_vote = 0 if payload.direction == 0 or old_vote == payload.direction else payload.direction
    if existing and new_vote == 0:
        sb.table("community_votes").delete().eq("id", existing["id"]).execute()
    elif existing:
        sb.table("community_votes").update({"vote": new_vote}).eq("id", existing["id"]).execute()
    elif new_vote:
        sb.table("community_votes").insert({"thread_id": thread_id, "user_id": user["id"], "vote": new_vote}).execute()
    delta = new_vote - old_vote
    net = _rpc_inc(
        sb,
        "community_inc_thread_vote_count",
        {"p_thread_id": thread_id, "p_delta": delta},
        "community_threads", thread_id, "vote_count", delta,
    )
    if net is None:
        net = (thread.get("vote_count") or 0) + delta
    _event(sb, user["id"], "community.thread.voted", {"thread_id": thread_id, "vote": new_vote})
    return {"threadId": thread_id, "yourVote": new_vote, "netVotes": net}


@router.post("/community/channels/{channel_id}/threads/{thread_id}/replies/{reply_id}/vote", dependencies=[Depends(limit_user("community.vote"))])
async def vote_thread_reply(
    channel_id: str,
    thread_id: str,
    reply_id: str,
    payload: VotePayload,
    user: dict = Depends(get_current_user),
):
    if payload.direction not in (-1, 0, 1):
        raise HTTPException(status_code=400, detail="direction must be -1, 0, or 1")
    sb = get_supabase_admin()
    thread = _first(sb.table("community_threads").select("id").eq("id", thread_id).eq("channel_id", channel_id))
    if not thread:
        raise HTTPException(status_code=404, detail="Thread not found")
    reply = _first(sb.table("community_replies").select("id, vote_count").eq("id", reply_id).eq("thread_id", thread_id))
    if not reply:
        raise HTTPException(status_code=404, detail="Reply not found")
    existing = _first(sb.table("community_votes").select("id, vote").eq("reply_id", reply_id).eq("user_id", user["id"]))
    old_vote = int((existing or {}).get("vote") or 0)
    new_vote = 0 if payload.direction == 0 or old_vote == payload.direction else payload.direction
    if existing and new_vote == 0:
        sb.table("community_votes").delete().eq("id", existing["id"]).execute()
    elif existing:
        sb.table("community_votes").update({"vote": new_vote}).eq("id", existing["id"]).execute()
    elif new_vote:
        sb.table("community_votes").insert({"reply_id": reply_id, "user_id": user["id"], "vote": new_vote}).execute()
    delta = new_vote - old_vote
    net = _rpc_inc(
        sb,
        "community_inc_reply_vote_count",
        {"p_reply_id": reply_id, "p_delta": delta},
        "community_replies", reply_id, "vote_count", delta,
    )
    if net is None:
        net = (reply.get("vote_count") or 0) + delta
    _event(sb, user["id"], "community.reply.voted", {"reply_id": reply_id, "thread_id": thread_id, "vote": new_vote})
    return {"replyId": reply_id, "threadId": thread_id, "yourVote": new_vote, "netVotes": net}


class ReportBody(BaseModel):
    reason: str = Field(min_length=3, max_length=300)


@router.post("/community/channels/{channel_id}/threads/{thread_id}/report", dependencies=[Depends(limit_user("community.report"))])
async def report_channel_thread(channel_id: str, thread_id: str, payload: ReportBody, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    if not _first(sb.table("community_threads").select("id").eq("id", thread_id).eq("channel_id", channel_id)):
        raise HTTPException(status_code=404, detail="Thread not found")
    row = _rows(
        sb.table("community_reports").insert(
            {"reporter_id": user["id"], "thread_id": thread_id, "reason": payload.reason.strip(), "status": "pending"}
        )
    )
    _event(sb, user["id"], "community.thread.reported", {"thread_id": thread_id})
    return {"reported": True, "id": (row[0] or {}).get("id") if row else None}


class ChannelCreate(BaseModel):
    # Lengths are checked in the handler so a bad name answers with the
    # ``invalid_name`` code rather than a bare validation error.
    name: str
    description: str | None = None


class OwnedUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    archive: bool | None = None


def _channel_name_taken(sb, space_id: str, name: str, exclude_id: str | None = None) -> bool:
    rows = _same_name_rows(sb.table("community_channels").select("id, name, status").eq("space_id", space_id), name)
    return any(r.get("id") != exclude_id and _channel_status(r) != "archived" for r in rows)


def _free_channel_slug(sb, space_id: str, name: str) -> str:
    base = _slugify(name)
    taken = {r.get("slug") for r in _rows(sb.table("community_channels").select("slug").eq("space_id", space_id).ilike("slug", f"{base}%"))}
    slug, n = base, 1
    while slug in taken:
        n += 1
        slug = f"{base}-{n}"
    return slug


@router.post("/community/spaces/{space_id}/channels")
async def create_channel(space_id: str, payload: ChannelCreate, user: dict = Depends(get_current_user)):
    _require_permanent_account(user)
    name = _clean_name(payload.name)
    description = _clean_description(payload.description)
    sb = get_supabase_admin()
    space = _resolve_space(sb, space_id)
    if not space:
        raise _coded(404, "space_not_found", "This space isn't available.")
    _enforce_create_limit(sb, "community_channels", user, "channels")
    taken = _coded(409, "name_taken", "A channel with this name already exists in this space. Pick a different name.")
    if _channel_name_taken(sb, space["id"], name):
        raise taken
    row = {
        "space_id": space["id"],
        "name": name,
        "slug": _free_channel_slug(sb, space["id"], name),
        "description": description,
        "channel_type": "discussion",
        "is_active": True,
        "status": "active",
        "created_by": user["id"],
        "created_at": _now_iso(),
    }
    try:
        inserted = _rows(sb.table("community_channels").insert(row))
    except Exception as exc:
        # The unique index decides a race two requests both won above.
        if _is_duplicate_error(exc):
            raise taken from exc
        raise
    if not inserted:
        raise HTTPException(status_code=500, detail="Could not create channel")
    _event(sb, user["id"], "community.channel.created", {"channel_id": inserted[0]["id"], "space_id": space["id"]})
    return {"channel": _shape_channel(inserted[0], user["id"])}


def _owned_or_403(row: dict[str, Any], user: dict, noun: str) -> None:
    if not _is_admin(user) and row.get("created_by") != user["id"]:
        raise _coded(403, "not_owner", f"Only the person who created this {noun} can change it.")


@router.patch("/community/channels/{channel_id}", dependencies=[Depends(limit_user("community.member"))])
async def update_channel(channel_id: str, payload: OwnedUpdate, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    resolved = _resolve_channel_id(sb, channel_id)
    channel = _first(sb.table("community_channels").select("*").eq("id", resolved)) if resolved else None
    if not channel:
        raise HTTPException(status_code=404, detail="Channel not found")
    _owned_or_403(channel, user, "channel")
    if _channel_status(channel) != "active" and not _is_admin(user):
        # An owner cannot edit their way out of an admin hide, or revive an archive.
        raise _coded(409, "not_editable", "This channel is no longer open, so it can't be changed.")
    update: dict[str, Any] = {}
    if payload.name is not None:
        name = _clean_name(payload.name)
        if _channel_name_taken(sb, channel["space_id"], name, exclude_id=channel["id"]):
            raise _coded(409, "name_taken", "A channel with this name already exists in this space. Pick a different name.")
        update["name"] = name
    if payload.description is not None:
        update["description"] = _clean_description(payload.description)
    if payload.archive:
        update["status"] = "archived"
    if not update:
        raise _coded(422, "nothing_to_update", "Nothing to change.")
    update["updated_at"] = _now_iso()
    try:
        rows = _rows(sb.table("community_channels").update(update).eq("id", channel["id"]))
    except Exception as exc:
        if _is_duplicate_error(exc):
            raise _coded(409, "name_taken", "A channel with this name already exists in this space. Pick a different name.") from exc
        raise
    if _is_admin(user) and channel.get("created_by") != user["id"]:
        _audit(sb, user, "community.channel.update", "community_channel", channel["id"], update)
    _event(sb, user["id"], "community.channel.archived" if payload.archive else "community.channel.updated", {"channel_id": channel["id"]})
    return {"channel": _shape_channel(rows[0] if rows else {**channel, **update}, user["id"])}


# Study groups


def _shape_group(
    row: dict[str, Any],
    joined: bool = False,
    member_count: int = 0,
    uid: str | None = None,
    exam_labels: dict[str, str] | None = None,
    founder_names: dict[str, str] | None = None,
) -> dict[str, Any]:
    visibility = row.get("visibility", "private")
    exam_id = row.get("exam_id")
    founder_id = row.get("created_by")
    return {
        "id": row.get("id"),
        "name": row.get("name"),
        "description": row.get("description"),
        "exam": row.get("exam_label") or (exam_labels or {}).get(str(exam_id)) or "General",
        "examId": exam_id,
        "visibility": {"public": "open", "invite": "invite-only"}.get(visibility, visibility),
        "status": row.get("status", "active"),
        "members": member_count,
        "maxMembers": row.get("max_members"),
        "capacity": row.get("max_members"),
        "isMine": joined or row.get("joined") or False,
        "isOwner": bool(uid and row.get("created_by") == uid),
        "youRequested": False,
        "nextSession": row.get("next_session"),
        # SOCIAL-FIX-1 (D5): the founder's display name, never a raw id.
        "founder": founder_id,
        "founderName": (founder_names or {}).get(str(founder_id)) if founder_id else None,
    }


def _founder_names(sb, groups: list[dict[str, Any]]) -> dict[str, str]:
    """Display names of the groups' founders. Only ``display_name``: the
    public handle, never ``full_name``. A founder without one, or an erased
    account, shows as "Member" / DELETED_USER_LABEL."""
    ids = sorted({str(g["created_by"]) for g in groups if g.get("created_by")})
    if not ids:
        return {}
    rows = _safe(lambda: _rows(sb.table("profiles").select("id, display_name").in_("id", ids)), default=[]) or []
    names = {str(r.get("id")): (r.get("display_name") or "Member") for r in rows}
    return {i: names.get(i, DELETED_USER_LABEL) for i in ids}


def _exam_labels(sb, groups: list[dict[str, Any]]) -> dict[str, str]:
    ids = sorted({str(g["exam_id"]) for g in groups if g.get("exam_id")})
    if not ids:
        return {}
    rows = _safe(lambda: _rows(sb.table("exams").select("id, name").in_("id", ids)), default=[]) or []
    return {str(r.get("id")): r.get("name") for r in rows if r.get("name")}


@router.get("/community/groups", dependencies=[Depends(limit_user_or_ip("public.read.community"))])
async def list_groups(user: dict | None = Depends(get_optional_user)):
    sb = get_supabase_admin()
    uid = (user or {}).get("id")
    # status='active' drops groups archived by their owner or by an admin.
    groups = _rows(sb.table("study_groups").select("*").eq("status", "active").limit(80))
    memberships = _rows(sb.table("study_group_members").select("group_id, user_id").eq("status", "active"))
    joined = {m["group_id"] for m in memberships if uid and m.get("user_id") == uid}
    counts: dict[str, int] = {}
    for m in memberships:
        counts[str(m.get("group_id"))] = counts.get(str(m.get("group_id")), 0) + 1
    # Invite-link groups are reached by their link, not by browsing.
    groups = [
        g for g in groups
        if g.get("visibility") != "invite" or g.get("id") in joined or (uid and g.get("created_by") == uid)
    ]
    labels = _exam_labels(sb, groups)
    founders = _founder_names(sb, groups)
    return {
        "items": [
            _shape_group(g, g.get("id") in joined, counts.get(str(g.get("id")), 0), uid, labels, founders)
            for g in groups
        ],
        "total": len(groups),
    }


class GroupCreate(BaseModel):
    name: str
    description: str | None = None
    exam: str | None = None  # exam id or slug from the exam list; omit for a general group
    visibility: str = "public"
    max_members: int = GROUP_DEFAULT_MAX_MEMBERS


def _group_name_taken(sb, exam_id: str | None, name: str, exclude_id: str | None = None) -> bool:
    rows = _same_name_rows(sb.table("study_groups").select("id, name, exam_id, status").eq("status", "active"), name)
    return any(r.get("id") != exclude_id and (r.get("exam_id") or None) == (exam_id or None) for r in rows)


_GROUP_NAME_TAKEN = "A group with this name already exists for this exam. Pick a different name."


@router.post("/community/groups")
async def create_group(payload: GroupCreate, user: dict = Depends(get_current_user)):
    _require_permanent_account(user)
    name = _clean_name(payload.name)
    description = _clean_description(payload.description)
    if payload.visibility not in GROUP_VISIBILITIES:
        raise _coded(422, "invalid_visibility", "Choose public or invite link.")
    if not 2 <= payload.max_members <= GROUP_MAX_MEMBERS_CAP:
        raise _coded(422, "invalid_max_members", f"A group can have 2 to {GROUP_MAX_MEMBERS_CAP} members.")
    sb = get_supabase_admin()
    exam = None
    if payload.exam:
        key = "id" if _is_uuid(payload.exam) else "slug"
        exam = _first(sb.table("exams").select("id, name, is_active").eq(key, payload.exam).eq("is_active", True))
        if not exam:
            raise _coded(422, "invalid_exam", "Pick an exam from the list.")
    exam_id = exam["id"] if exam else None
    _enforce_create_limit(sb, "study_groups", user, "groups")
    if _group_name_taken(sb, exam_id, name):
        raise _coded(409, "name_taken", _GROUP_NAME_TAKEN)
    row = {
        "name": name,
        "description": description,
        "group_type": "exam_specific" if exam_id else "behavior",
        "exam_id": exam_id,
        "max_members": payload.max_members,
        "visibility": payload.visibility,
        "created_by": user["id"],
        "status": "active",
        "created_at": _now_iso(),
    }
    try:
        inserted = _rows(sb.table("study_groups").insert(row))
    except Exception as exc:
        if _is_duplicate_error(exc):
            raise _coded(409, "name_taken", _GROUP_NAME_TAKEN) from exc
        raise
    if not inserted:
        raise HTTPException(status_code=500, detail="Could not create group")
    group = inserted[0]
    try:
        # The creator owns the group and is its first member.
        sb.table("study_group_members").insert(
            {"group_id": group["id"], "user_id": user["id"], "role": "owner", "status": "active"}
        ).execute()
    except Exception as exc:
        # A group with no owner-member must not survive: roll the parent back.
        _safe(lambda: sb.table("study_groups").delete().eq("id", group["id"]).execute())
        raise HTTPException(status_code=500, detail="Could not create group") from exc
    _event(sb, user["id"], "study_group.created", {"group_id": group["id"]})
    labels = {str(exam_id): exam.get("name")} if exam and exam.get("name") else {}
    return {"group": _shape_group(group, True, 1, user["id"], labels, _founder_names(sb, [group]))}


@router.patch("/community/groups/{group_id}", dependencies=[Depends(limit_user("community.member"))])
async def update_group(group_id: str, payload: OwnedUpdate, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    group = _first(sb.table("study_groups").select("*").eq("id", group_id)) if _is_uuid(group_id) else None
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    _owned_or_403(group, user, "group")
    if group.get("status") != "active" and not _is_admin(user):
        raise _coded(409, "not_editable", "This group is archived, so it can't be changed.")
    update: dict[str, Any] = {}
    if payload.name is not None:
        name = _clean_name(payload.name)
        if _group_name_taken(sb, group.get("exam_id"), name, exclude_id=group["id"]):
            raise _coded(409, "name_taken", _GROUP_NAME_TAKEN)
        update["name"] = name
    if payload.description is not None:
        update["description"] = _clean_description(payload.description)
    if payload.archive:
        update["status"] = "archived"
    if not update:
        raise _coded(422, "nothing_to_update", "Nothing to change.")
    update["updated_at"] = _now_iso()
    try:
        rows = _rows(sb.table("study_groups").update(update).eq("id", group["id"]))
    except Exception as exc:
        if _is_duplicate_error(exc):
            raise _coded(409, "name_taken", _GROUP_NAME_TAKEN) from exc
        raise
    if _is_admin(user) and group.get("created_by") != user["id"]:
        _audit(sb, user, "community.group.update", "study_group", group["id"], update)
    _event(sb, user["id"], "study_group.archived" if payload.archive else "study_group.updated", {"group_id": group["id"]})
    row = rows[0] if rows else {**group, **update}
    return {"group": _shape_group(row, True, 0, user["id"], _exam_labels(sb, [row]), _founder_names(sb, [row]))}


@router.get("/community/groups/{group_id}", dependencies=[Depends(limit_user_or_ip("public.read.community"))])
async def group_detail(group_id: str, user: dict | None = Depends(get_optional_user)):
    sb = get_supabase_admin()
    uid = (user or {}).get("id")
    group = _first(sb.table("study_groups").select("*").eq("id", group_id))
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    if group.get("status", "active") != "active" and not (_is_admin(user) or (uid and group.get("created_by") == uid)):
        raise HTTPException(status_code=404, detail="Group not found")
    members = _rows(sb.table("study_group_members").select("id, user_id, role, joined_at, status").eq("group_id", group_id).eq("status", "active"))
    checkins = _rows(
        sb.table("user_events")
        .select("id, user_id, metadata, occurred_at, created_at")
        .eq("event_name", "study_group.checkin")
        .order("created_at", desc=True)
        .limit(30)
    )
    return {
        "group": _shape_group(
            group, any(m.get("user_id") == uid for m in members), len(members), uid,
            _exam_labels(sb, [group]), _founder_names(sb, [group]),
        ),
        "members": [{"user": {"id": m.get("user_id"), "name": m.get("user_id")}, "joinedAt": m.get("joined_at"), "role": m.get("role")} for m in members],
        "checkins": [{"id": c.get("id"), "u": c.get("user_id"), **(c.get("metadata") or {}), "at": c.get("created_at")} for c in checkins if (c.get("metadata") or {}).get("group_id") == group_id],
        "sessionLog": [],
        "sharedResources": [],
        "nextSession": group.get("next_session"),
    }


@router.post("/community/groups/{group_id}/join", dependencies=[Depends(limit_user("community.member"))])
async def join_group(group_id: str, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    group = _first(sb.table("study_groups").select("id, max_members, status").eq("id", group_id))
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    if group.get("status") != "active":
        raise HTTPException(status_code=409, detail="Group is not active")
    members = _rows(sb.table("study_group_members").select("user_id, role").eq("group_id", group_id).eq("status", "active"))
    mine = next((m for m in members if m.get("user_id") == user["id"]), None)
    if mine:
        # Re-joining must not reset an owner's role through the upsert below.
        return {"status": "joined", "groupId": group_id, "membership": mine}
    if group.get("max_members") and len(members) >= group["max_members"]:
        raise _coded(409, "group_full", "This group is full.")
    row = _rows(
        sb.table("study_group_members").upsert(
            {"group_id": group_id, "user_id": user["id"], "status": "active"},
            on_conflict="group_id,user_id",
        )
    )
    _event(sb, user["id"], "study_group.joined", {"group_id": group_id})
    return {"status": "joined", "groupId": group_id, "membership": row[0] if row else None}


class GroupCheckin(BaseModel):
    body: str = Field(min_length=1, max_length=400)
    hours: float | None = Field(default=None, ge=0, le=24)


@router.post("/community/groups/{group_id}/checkins", dependencies=[Depends(limit_user("community.member"))])
async def post_group_checkin(group_id: str, payload: GroupCheckin, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    if not _first(sb.table("study_groups").select("id").eq("id", group_id)):
        raise HTTPException(status_code=404, detail="Group not found")
    metadata = {"group_id": group_id, "body": payload.body.strip(), "hours": payload.hours}
    row = _rows(sb.table("user_events").insert({"user_id": user["id"], "event_name": "study_group.checkin", "event_type": "community", "metadata": metadata}))
    _notify(sb, user["id"], "study_group_checkin_recorded", {"group_id": group_id})
    return {"id": (row[0] or {}).get("id") if row else None, "u": user["id"], **metadata, "at": _now_iso()}


@router.get("/community/study-rooms", dependencies=[Depends(limit_user_or_ip("public.read.community"))])
async def list_study_rooms(user: dict | None = Depends(get_optional_user)):
    sb = get_supabase_admin()
    uid = (user or {}).get("id")
    sessions = _rows(
        sb.table("social_study_sessions")
        .select("id, session_type, group_id, started_at, ended_at, planned_minutes")
        .eq("session_type", "group")
        .order("started_at", desc=False)
        .limit(50)
    )
    attendance = _rows(sb.table("social_session_attendance").select("session_id, user_id").eq("user_id", uid)) if uid else []
    mine = {a.get("session_id") for a in attendance}
    return {
        "items": [
            {
                "id": s.get("id"),
                "groupId": s.get("group_id"),
                "at": s.get("started_at"),
                "duration": s.get("planned_minutes"),
                "youRsvpd": s.get("id") in mine,
                "confirmed": 0,
                "maxParticipants": 50,
            }
            for s in sessions
        ],
        "week": "current",
    }


@router.post("/community/study-rooms/{session_id}/rsvp", dependencies=[Depends(limit_user("community.member"))])
async def rsvp_room(session_id: str, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    if not _first(sb.table("social_study_sessions").select("id").eq("id", session_id)):
        raise HTTPException(status_code=404, detail="Session not found")
    existing = _first(sb.table("social_session_attendance").select("id").eq("session_id", session_id).eq("user_id", user["id"]))
    if existing:
        sb.table("social_session_attendance").delete().eq("id", existing["id"]).execute()
        return {"rsvpd": False, "sessionId": session_id}
    sb.table("social_session_attendance").insert({"session_id": session_id, "user_id": user["id"], "attendance_status": "present"}).execute()
    _event(sb, user["id"], "study_room.rsvped", {"session_id": session_id})
    return {"rsvpd": True, "sessionId": session_id}


# Accountability partner


@router.get("/community/partner")
async def partner_state(user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    pair = _first(
        sb.table("accountability_pairs")
        .select("*")
        .eq("status", "active")
        .or_(f"user_a.eq.{user['id']},user_b.eq.{user['id']}")
    )
    partner_id = None
    if pair:
        partner_id = pair.get("user_b") if pair.get("user_a") == user["id"] else pair.get("user_a")
    # Sanitized projection only — never expose the partner's full_name / city
    # (governance doc §7). `published_partner` returns {id, name, exam}.
    from app.study_os.social_sessions import published_partner

    partner_row = _first(sb.table("profiles").select("id, display_name, exam_focus").eq("id", partner_id)) if partner_id else None
    partner = published_partner(partner_row)
    requests = _rows(sb.table("accountability_partner_requests").select("*").eq("requester_id", user["id"]).order("created_at", desc=True).limit(10))
    # SOCIAL-FIX-1: invites waiting for this learner's answer, so the Partners
    # page can accept or decline them (POST .../requests/{id}/respond).
    incoming = _rows(
        sb.table("accountability_partner_requests")
        .select("id, requester_id, created_at, status")
        .eq("partner_id", user["id"])
        .eq("status", "pending")
        .order("created_at", desc=True)
        .limit(10)
    )
    requester_ids = sorted({r["requester_id"] for r in incoming if r.get("requester_id")})
    requester_rows = (
        _rows(sb.table("profiles").select("id, display_name, exam_focus").in_("id", requester_ids)) if requester_ids else []
    )
    requesters = {r.get("id"): published_partner(r) for r in requester_rows}
    me = _first(sb.table("profiles").select("id, display_name, exam_focus").eq("id", user["id"]))
    checkins = _rows(
        sb.table("user_events")
        .select("id, metadata, created_at")
        .eq("user_id", user["id"])
        .eq("event_name", "partner.checkin")
        .order("created_at", desc=True)
        .limit(14)
    )
    return {
        "you": published_partner(me) or {"id": user["id"], "name": "You", "exam": None},
        "partner": partner,
        "partnership": pair,
        "incoming": [
            {"id": r.get("id"), "from": requesters.get(r.get("requester_id")) or {"id": r.get("requester_id"), "name": "Aspirant", "exam": None},
             "at": r.get("created_at")}
            for r in incoming
        ],
        "recentCheckIns": [{"date": c.get("created_at"), **(c.get("metadata") or {})} for c in checkins],
        "candidates": [{"id": r.get("partner_id"), "match": 0, "why": "Pending invite", "invited": True} for r in requests],
        "thisWeek": {},
        "weeklyReviewQ": [],
    }


class PartnerCheckin(BaseModel):
    did_study: bool
    note: str | None = Field(default=None, max_length=400)


@router.post("/community/partner/checkins", dependencies=[Depends(limit_user("community.member"))])
async def post_partner_checkin(payload: PartnerCheckin, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    metadata = {"did_study": payload.did_study, "note": payload.note}
    row = _rows(sb.table("user_events").insert({"user_id": user["id"], "event_name": "partner.checkin", "event_type": "community", "metadata": metadata}))
    return {"id": (row[0] or {}).get("id") if row else None, "self": payload.note, "at": _now_iso(), **metadata}


class PartnerInvite(BaseModel):
    candidate_id: str = Field(min_length=1, max_length=64)
    message: str | None = Field(default=None, max_length=500)
    pairing_goal: str = Field(default="discipline")
    exam_id: str | None = None


@router.post("/community/partner/invite", dependencies=[Depends(limit_user("community.member"))])
async def invite_partner(payload: PartnerInvite, user: dict = Depends(get_current_user)):
    if not _is_uuid(payload.candidate_id) or payload.candidate_id == user["id"]:
        raise HTTPException(status_code=400, detail="Invalid candidate")
    sb = get_supabase_admin()
    # Canonical consent-first path: write a *pending* request. A pair is only
    # created when the recipient accepts (POST .../requests/{id}/respond).
    from app.study_os.social_sessions import request_partner as svc_request

    try:
        request = svc_request(
            sb,
            user["id"],
            payload.candidate_id,
            pairing_goal=payload.pairing_goal,
            exam_id=payload.exam_id,
            message=payload.message,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    _notify(sb, payload.candidate_id, "partner_invite", {"requester_id": user["id"]})
    return {"invited": True, "candidateId": payload.candidate_id, "request": request}


class PartnerRespond(BaseModel):
    action: str = Field(description="accept | decline")


@router.post("/community/partner/requests/{request_id}/respond", dependencies=[Depends(limit_user("community.member"))])
async def respond_partner_request(request_id: str, payload: PartnerRespond, user: dict = Depends(get_current_user)):
    """Recipient accepts or declines a pending partner invite. Accept atomically
    creates the pair with a one-active-pair guard (see migration 193)."""
    sb = get_supabase_admin()
    from app.study_os.social_sessions import respond_partner as svc_respond

    try:
        result = svc_respond(sb, user["id"], request_id, payload.action)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    if result.get("status") == "accepted":
        pair = result.get("pair") or {}
        _notify(sb, pair.get("user_a"), "partner_accepted", {"partner_id": user["id"]})
        _audit(sb, user, "partner.accept", "accountability_pairs", pair.get("id"), {"request_id": request_id})
    return result


@router.post("/community/partner/end", dependencies=[Depends(limit_user("community.member"))])
async def end_partnership(user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    pairs = _rows(sb.table("accountability_pairs").select("id").eq("status", "active").or_(f"user_a.eq.{user['id']},user_b.eq.{user['id']}"))
    for pair in pairs:
        sb.table("accountability_pairs").update({"status": "ended"}).eq("id", pair["id"]).execute()
        _audit(sb, user, "partner.end", "accountability_pairs", pair["id"], {"status": "ended"})
    return {"ended": bool(pairs), "userId": user["id"], "at": _now_iso()}


# SOCIAL-FIX-1 (D3) — partner matching. The wizard's answers live in
# partner_match_preferences (migration 368); only opted-in learners are offered.

PARTNER_STAGES = ("Just starting", "Mid preparation", "Revision", "Final stretch")
PARTNER_CHECKINS = ("Morning", "Evening", "Flexible")
PARTNER_STYLES = ("Gentle nudges", "Strict / no excuses", "Data-driven")
PARTNER_AVAILABILITY = ("Weekday evenings", "Weekday mornings", "Weekends", "Anytime")
PARTNER_LANGUAGES = ("English", "Hindi", "Bilingual")
PARTNER_CANDIDATE_LIMIT = 10
_PARTNER_PREF_COLUMNS = "user_id, exam_id, stage, checkin, style, availability, language, opted_in, updated_at"


class PartnerPreferences(BaseModel):
    exam: str | None = Field(default=None, max_length=120)  # exam slug or id from the exam list
    stage: str | None = None
    checkin: str | None = None
    style: str | None = None
    availability: str | None = None
    language: str | None = None
    opted_in: bool = False


def _choice(value: str | None, allowed: tuple[str, ...], field: str) -> str | None:
    if value in (None, ""):
        return None
    if value not in allowed:
        raise _coded(422, f"invalid_{field}", f"Choose one of: {', '.join(allowed)}.")
    return value


def _active_exam(sb, ref: str | None) -> dict[str, Any] | None:
    if not ref:
        return None
    key = "id" if _is_uuid(ref) else "slug"
    return _first(
        sb.table("exams").select("id, slug, name, exam_family_id").eq(key, ref).eq("is_active", True)
    )


def _shape_preferences(row: dict[str, Any] | None, exam: dict[str, Any] | None) -> dict[str, Any] | None:
    if not row:
        return None
    return {
        "exam": (exam or {}).get("slug"),
        "examName": (exam or {}).get("name"),
        "stage": row.get("stage"),
        "checkin": row.get("checkin"),
        "style": row.get("style"),
        "availability": row.get("availability"),
        "language": row.get("language"),
        "optedIn": bool(row.get("opted_in")),
        "updatedAt": row.get("updated_at"),
    }


def _my_preferences(sb, uid: str) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    row = _first(sb.table("partner_match_preferences").select(_PARTNER_PREF_COLUMNS).eq("user_id", uid))
    exam = _active_exam(sb, row.get("exam_id")) if row and row.get("exam_id") else None
    return row, exam


@router.get("/community/partner/preferences")
async def get_partner_preferences(user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    row, exam = _my_preferences(sb, user["id"])
    return {"preferences": _shape_preferences(row, exam)}


@router.put("/community/partner/preferences", dependencies=[Depends(limit_user("community.member"))])
async def save_partner_preferences(payload: PartnerPreferences, user: dict = Depends(get_current_user)):
    """Save the wizard's answers. ``opted_in=false`` takes the learner out of
    every candidate list at once; the answers are kept for next time."""
    sb = get_supabase_admin()
    exam = _active_exam(sb, (payload.exam or "").strip() or None)
    if payload.exam and not exam:
        raise _coded(422, "unknown_exam", "Pick your target exam from the list.")
    if payload.opted_in:
        _require_permanent_account(user)
        if not exam:
            raise _coded(422, "exam_required", "Pick your target exam so we can match you with someone preparing for it.")
    row = {
        "user_id": user["id"],
        "exam_id": (exam or {}).get("id"),
        "stage": _choice(payload.stage, PARTNER_STAGES, "stage"),
        "checkin": _choice(payload.checkin, PARTNER_CHECKINS, "checkin"),
        "style": _choice(payload.style, PARTNER_STYLES, "style"),
        "availability": _choice(payload.availability, PARTNER_AVAILABILITY, "availability"),
        "language": _choice(payload.language, PARTNER_LANGUAGES, "language"),
        "opted_in": bool(payload.opted_in),
        "updated_at": _now_iso(),
    }
    saved = _rows(sb.table("partner_match_preferences").upsert(row, on_conflict="user_id"))
    _event(sb, user["id"], "partner.preferences_saved", {"opted_in": row["opted_in"]})
    return {"preferences": _shape_preferences(saved[0] if saved else row, exam)}


def _languages_match(a: str | None, b: str | None) -> bool:
    if not a or not b:
        return False
    return a == b or "Bilingual" in (a, b)


@router.get("/community/partner/candidates", dependencies=[Depends(limit_user("community.partner_match"))])
async def partner_candidates(user: dict = Depends(get_current_user)):
    """Up to 10 opted-in learners preparing for the same exam (then the same
    exam family) who have no active partner and are not blocked from pairing
    with this learner. Ranked by same exam, language, check-in time, stage.

    Each item carries only the display name, exam, stage, check-in slot and
    language, plus the opaque id the invite needs. Never a phone number,
    email, full name or city.
    """
    sb = get_supabase_admin()
    uid = user["id"]
    mine, exam = _my_preferences(sb, uid)
    base = {"optedIn": bool(mine and mine.get("opted_in")), "exam": (exam or {}).get("slug"), "examName": (exam or {}).get("name")}
    if not mine or not mine.get("opted_in") or not exam:
        return {**base, "items": []}

    family_id = exam.get("exam_family_id")
    exams = {str(exam["id"]): exam}
    if family_id:
        for e in _rows(sb.table("exams").select("id, slug, name, exam_family_id").eq("exam_family_id", family_id).eq("is_active", True)):
            exams[str(e.get("id"))] = e
    pool = [
        r for r in _rows(
            sb.table("partner_match_preferences")
            .select(_PARTNER_PREF_COLUMNS)
            .eq("opted_in", True)
            .in_("exam_id", sorted(exams))
            .neq("user_id", uid)
            .order("updated_at", desc=True)
            .limit(200)
        )
        if r.get("user_id") and r.get("user_id") != uid
    ]
    ids = sorted({str(r["user_id"]) for r in pool})
    if not ids:
        return {**base, "items": []}

    id_list = ",".join(ids)
    paired: set[str] = set()
    for p in _rows(
        sb.table("accountability_pairs").select("user_a, user_b").eq("status", "active")
        .or_(f"user_a.in.({id_list}),user_b.in.({id_list})")
    ):
        paired.update({str(p.get("user_a")), str(p.get("user_b"))})
    blocked: set[str] = set()
    for b in _rows(sb.table("partner_rematch_blocks").select("user_a, user_b").or_(f"user_a.eq.{uid},user_b.eq.{uid}")):
        blocked.update({str(b.get("user_a")), str(b.get("user_b"))})
    blocked.discard(str(uid))

    eligible = [r for r in pool if str(r["user_id"]) not in paired and str(r["user_id"]) not in blocked]
    if not eligible:
        return {**base, "items": []}
    profiles = {
        str(p.get("id")): p
        for p in _rows(
            sb.table("profiles").select("id, display_name, is_anonymous, deletion_scheduled_at")
            .in_("id", sorted({str(r["user_id"]) for r in eligible}))
        )
    }
    # Guest sessions and accounts waiting for erasure are never offered.
    eligible = [
        r for r in eligible
        if str(r["user_id"]) in profiles
        and not profiles[str(r["user_id"])].get("is_anonymous")
        and not profiles[str(r["user_id"])].get("deletion_scheduled_at")
    ]

    def rank(r: dict[str, Any]) -> tuple[int, int, int, int]:
        return (
            int(str(r.get("exam_id")) == str(exam["id"])),
            int(_languages_match(r.get("language"), mine.get("language"))),
            int(bool(r.get("checkin")) and r.get("checkin") == mine.get("checkin")),
            int(bool(r.get("stage")) and r.get("stage") == mine.get("stage")),
        )

    eligible.sort(key=rank, reverse=True)  # stable: newest update first within a rank
    top = eligible[:PARTNER_CANDIDATE_LIMIT]
    invited = {
        str(r.get("partner_id"))
        for r in _rows(
            sb.table("accountability_partner_requests").select("partner_id")
            .eq("requester_id", uid).eq("status", "pending")
        )
    }
    return {
        **base,
        "items": [
            {
                "id": r["user_id"],
                "name": profiles[str(r["user_id"])].get("display_name") or "Aspirant",
                "exam": (exams.get(str(r.get("exam_id"))) or {}).get("name"),
                "stage": r.get("stage"),
                "checkin": r.get("checkin"),
                "language": r.get("language"),
                "invited": str(r["user_id"]) in invited,
            }
            for r in top
        ],
    }


# Mentors


def _shape_mentor_profile(row: dict[str, Any]) -> dict[str, Any]:
    courses = row.get("courses") or []
    ratings = [c.get("avg_rating") for c in courses if c.get("avg_rating")]
    prices = [c.get("price_inr") for c in courses if c.get("price_inr") is not None]
    return {
        "id": row.get("id"),
        "name": row.get("full_name") or row.get("display_name"),
        "headline": (row.get("instructor_bio") or "")[:120],
        "bio": row.get("instructor_bio"),
        "exams": sorted({tag for c in courses for tag in (c.get("exam_tags") or [])}),
        "price": [min(prices), max(prices)] if prices else [0, 0],
        "price_per_hour": min(prices) if prices else 0,
        "rating": round(sum(ratings) / len(ratings), 2) if ratings else 0,
        "sessions": len(courses),
        "languages": row.get("languages") or ["English"],
        "availability": row.get("availability") or [],
        "topics": sorted({c.get("title") for c in courses if c.get("title")}),
        "user": {"id": row.get("id"), "name": row.get("full_name") or row.get("display_name")},
    }


@router.get("/community/mentors", dependencies=[Depends(limit_ip("public.read.community"))])
async def list_mentors(topic: str | None = None, role: str | None = None, max_price: int | None = None):
    sb = get_supabase_admin()
    rows = _rows(
        sb.table("profiles")
        .select("id, full_name, display_name, instructor_bio, avatar_url, is_instructor, courses!instructor_id ( id, title, exam_tags, price_inr, avg_rating )")
        .eq("is_instructor", True)
        .limit(80)
    )
    items = [_shape_mentor_profile(r) for r in rows]
    if topic:
        items = [m for m in items if any(topic.lower() in str(t).lower() for t in m.get("topics", []))]
    if max_price is not None:
        items = [m for m in items if (m.get("price") or [0])[0] <= max_price]
    return {"items": items, "total": len(items)}


@router.get("/community/mentors/{mentor_id}", dependencies=[Depends(limit_ip("public.read.community"))])
async def mentor_detail(mentor_id: str):
    sb = get_supabase_admin()
    row = _first(
        sb.table("profiles")
        .select("id, full_name, display_name, instructor_bio, avatar_url, is_instructor, courses!instructor_id ( id, title, exam_tags, price_inr, avg_rating, total_enrollments )")
        .eq("id", mentor_id)
    )
    if not row:
        raise HTTPException(status_code=404, detail="Mentor not found")
    mentor = _shape_mentor_profile(row)
    return {"mentor": mentor, "sessions": row.get("courses") or []}


@router.get("/community/mentor-sessions", dependencies=[Depends(limit_user_or_ip("public.read.community"))])
async def list_mentor_sessions(user: dict | None = Depends(get_optional_user)):
    sb = get_supabase_admin()

    def _sessions_query(with_listing: bool):
        listing = f"{LISTING_COLUMNS}, " if with_listing else ""
        return (
            sb.table("courses")
            .select(f"id, instructor_id, title, exam_tags, price_inr, total_enrollments, {listing}profiles!instructor_id ( id, full_name, display_name, instructor_bio )")
            .eq("status", "published")
            .limit(80)
        )

    try:
        courses = _rows(_sessions_query(True))
    except Exception:  # noqa: BLE001 — LIST-1 columns absent until migration 351 is applied
        courses = _rows(_sessions_query(False))
    bookings = _rows(sb.table("mentor_bookings").select("mentor_id, slot, status").eq("user_id", user["id"])) if user else []
    booked_ids = {b.get("mentor_id") for b in bookings}
    items = []
    for course in courses:
        mentor = course.get("profiles") if isinstance(course.get("profiles"), dict) else {}
        items.append(
            {
                "id": course.get("id"),
                "mentorId": course.get("instructor_id"),
                "title": course.get("title"),
                "tags": course.get("exam_tags") or [],
                "at": None,
                "duration": "60m",
                "capacity": 50,
                "booked": course.get("total_enrollments") or 0,
                "price": course.get("price_inr") or 0,
                "platform": "Career Copilot",
                "status": "booking_open",
                "mentor": _shape_mentor_profile({**mentor, "courses": [course]}),
                "youBooked": course.get("instructor_id") in booked_ids,
                # LIST-1: "pay the seller directly" listing (migration 351).
                **listing_fields(course),
            }
        )
    return {"items": items, "total": len(items), "aspirantsBooked": sum(i["booked"] for i in items)}


class MentorBooking(BaseModel):
    payment_token: str | None = Field(default=None, max_length=256)


class MentorDirectBooking(BaseModel):
    mentor_id: str
    slot: str
    agenda: str | None = Field(default=None, max_length=1000)
    duration_minutes: int = Field(default=60, ge=15, le=240)


@router.post("/community/mentor-sessions/{session_id}/book", dependencies=[Depends(limit_user("community.member"))])
async def book_mentor_session(session_id: str, payload: MentorBooking, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    course = _first(sb.table("courses").select("id, instructor_id, title, price_inr").eq("id", session_id).eq("status", "published"))
    if not course:
        raise HTTPException(status_code=404, detail="Session not found")
    # MONEY-1: a paid session cannot be booked while payments are off, so no
    # pending_payment row is ever created. Free sessions book as before.
    if (course.get("price_inr") or 0) > 0:
        require_payments_enabled()
    booking = _rows(
        sb.table("mentor_bookings").insert(
            {
                "user_id": user["id"],
                "mentor_id": course.get("instructor_id"),
                "agenda": course.get("title"),
                "status": "pending_payment" if (course.get("price_inr") or 0) > 0 else "confirmed",
            }
        )
    )
    _event(sb, user["id"], "mentor_session.booked", {"session_id": session_id, "mentor_id": course.get("instructor_id")})
    return {
        "bookingId": (booking[0] or {}).get("id") if booking else None,
        "sessionId": session_id,
        "price": course.get("price_inr") or 0,
        "paymentToken": payload.payment_token,
        "status": (booking[0] or {}).get("status", "pending_payment") if booking else "pending_payment",
    }


@router.post("/community/mentor-sessions/{session_id}/cancel", dependencies=[Depends(limit_user("community.member"))])
async def cancel_mentor_session(session_id: str, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    booking = _first(sb.table("mentor_bookings").select("*").eq("id", session_id).eq("user_id", user["id"]))
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    sb.table("mentor_bookings").update({"status": "cancelled", "updated_at": _now_iso()}).eq("id", booking["id"]).execute()
    _event(sb, user["id"], "mentor_session.cancelled", {"booking_id": booking["id"]})
    return {**booking, "status": "cancelled", "cancelledAt": _now_iso()}


@router.get("/community/mentor-earnings")
async def mentor_earnings(user: dict = Depends(get_current_user)):
    if (user.get("role") or "") not in {"mentor", "admin", "super_admin"}:
        raise HTTPException(status_code=403, detail="Mentor role required")
    sb = get_supabase_admin()
    rows = _rows(sb.table("mentor_bookings").select("*").eq("mentor_id", user["id"]).limit(200))
    return {
        "asMentor": user["id"],
        "kpis": {
            "bookings": len(rows),
            "confirmed": len([r for r in rows if r.get("status") == "confirmed"]),
            "cancelled": len([r for r in rows if r.get("status") == "cancelled"]),
        },
        "payouts": [],
        "trend": [],
    }


# Community resource library


_RESOURCE_TYPES = {
    "pyq_paper", "notes", "strategy_guide", "video_link", "course_link", "book",
    "concept_note", "formula_sheet", "grammar_sheet", "vocabulary_sheet",
    "drill_set", "practice_set", "current_affairs_digest", "scheme_card",
    "pyq_solution", "mindmap", "revision_sheet", "reading_source",
}

# Exam-family key -> the exam slugs it covers. THE single source of truth for
# expansion: profiles store goal_exams as family keys (lib/profileFields.js
# EXAM_FAMILY_OPTIONS), while community_resources.exam stores an exam slug, so
# something has to bridge them and it must not be duplicated on the client.
# Served to the frontend in the list response so the chips come from this map.
#
# ssc-cgl-legacy-sandbox-do-not-use is deliberately absent: it is an inactive
# sandbox exam, and nabard-grade-a is superseded by national-nabard-grade-a.
EXAM_FAMILY_SLUGS: dict[str, list[str]] = {
    "upsc": ["upsc-cse"],
    "banking": ["ibps-po", "sbi-po"],
    "regulatory_bodies": [
        "rbi-grade-b", "sebi-grade-a", "national-nabard-grade-a",
        "pfrda-grade-a", "ifsca-grade-a",
    ],
    "ssc": [
        "national-ssc-combined-graduate-level-cgl",
        "national-ssc-combined-higher-secondary-level-chsl",
        "national-ssc-cpo-delhi-police-capf-sub-inspector",
        "national-ssc-gd-constable",
        "national-ssc-multi-tasking-staff-mts-havaldar",
    ],
}


def exam_family_slugs(value: str | None) -> list[str] | None:
    """Slugs for an exam-family key, or ``None`` when ``value`` is not a family.

    A non-family value is an exam slug and is matched exactly by the caller — so
    an unknown string filters to nothing rather than quietly widening to every
    exam.
    """
    if not value:
        return None
    return EXAM_FAMILY_SLUGS.get(value)

# Resource-library lane for each resource_type. The Resources screen groups types
# into lanes, and until now it filtered on a ``category`` field the API never
# returned — so every lane except "All" rendered empty. Derived here rather than
# stored, because the lane is a presentation grouping of resource_type, not an
# independent fact a contributor could set inconsistently.
_TYPE_CATEGORY: dict[str, str] = {
    "notes": "study_material",
    "concept_note": "study_material",
    "book": "study_material",
    "strategy_guide": "study_material",
    "course_link": "study_material",
    "video_link": "study_material",
    "pyq_paper": "pyq",
    "pyq_solution": "pyq",
    "formula_sheet": "sheets",
    "grammar_sheet": "sheets",
    "vocabulary_sheet": "sheets",
    "revision_sheet": "sheets",
    "mindmap": "sheets",
    "scheme_card": "sheets",
    "drill_set": "practice",
    "practice_set": "practice",
    "current_affairs_digest": "current_affairs",
    "reading_source": "current_affairs",
}


def resource_category(resource_type: str | None) -> str | None:
    """Lane for a resource_type, or ``None`` for a type with no lane.

    ``None`` rather than a catch-all bucket: an unmapped type should be visible
    under "All" and absent from every lane, not silently filed somewhere wrong.
    """
    return _TYPE_CATEGORY.get(resource_type or "")


def _shape_resource(row: dict[str, Any], uid: str | None = None) -> dict[str, Any]:
    return {
        "id": row.get("id"),
        "title": row.get("title"),
        "type": row.get("resource_type"),
        "category": resource_category(row.get("resource_type")),
        "exam": row.get("exam"),
        "examId": row.get("exam_id"),
        "examPhaseId": row.get("exam_phase_id"),
        "subject": row.get("subject"),
        "subjectId": row.get("subject_id"),
        "topicId": row.get("topic_id"),
        "microtopicId": row.get("microtopic_id"),
        "difficulty": row.get("difficulty"),
        "resourceLevel": row.get("resource_level"),
        "contentFormat": row.get("content_format"),
        "sourceKind": row.get("source_kind"),
        "caSourceId": row.get("ca_source_id"),
        "reviewerStatus": row.get("reviewer_status"),
        "validFrom": row.get("valid_from"),
        "validUntil": row.get("valid_until"),
        "usableForMockGeneration": bool(row.get("usable_for_mock_generation")),
        "sourceTrust": row.get("source_trust"),
        "sourceUrl": row.get("source_url"),
        "contributedBy": row.get("contributed_by"),
        "upvotes": row.get("upvote_count") or 0,
        "verifiedByTopper": bool(row.get("verified_by_topper")),
        "createdAt": row.get("created_at"),
        "size": row.get("size_label") or "link",
        "reportCount": row.get("report_count") or 0,
        "status": row.get("status"),
    }


@router.get("/community/resources", dependencies=[Depends(limit_user_or_ip("public.read.community"))])
async def list_resources(
    exam: str | None = None,
    exam_id: str | None = None,
    exam_phase_id: str | None = None,
    subject_id: str | None = None,
    topic_id: str | None = None,
    microtopic_id: str | None = None,
    difficulty: str | None = None,
    resource_level: str | None = None,
    content_format: str | None = None,
    source_kind: str | None = None,
    reviewer_status: str | None = None,
    usable_for_mock_generation: bool | None = None,
    type: str | None = None,
    trust: str | None = None,
    sort: str = "top",
    user: dict | None = Depends(get_optional_user),
):
    sb = get_supabase_admin()
    q = sb.table("community_resources").select("*").eq("status", "approved")
    if exam and exam != "all":
        # A family key (the format profiles store in goal_exams) expands to its
        # exam slugs; anything else is an exam slug and is matched exactly.
        family = exam_family_slugs(exam)
        q = q.in_("exam", family) if family else q.eq("exam", exam)
    if exam_id:
        q = q.eq("exam_id", exam_id)
    if exam_phase_id:
        q = q.eq("exam_phase_id", exam_phase_id)
    if subject_id:
        q = q.eq("subject_id", subject_id)
    if topic_id:
        q = q.eq("topic_id", topic_id)
    if microtopic_id:
        q = q.eq("microtopic_id", microtopic_id)
    if difficulty:
        q = q.eq("difficulty", difficulty)
    if resource_level:
        q = q.eq("resource_level", resource_level)
    if content_format:
        q = q.eq("content_format", content_format)
    if source_kind:
        q = q.eq("source_kind", source_kind)
    if reviewer_status:
        q = q.eq("reviewer_status", reviewer_status)
    if usable_for_mock_generation is not None:
        q = q.eq("usable_for_mock_generation", usable_for_mock_generation)
    if type and type != "all":
        q = q.eq("resource_type", type)
    if trust and trust != "all":
        q = q.eq("source_trust", trust)
    q = q.order("created_at", desc=True) if sort == "new" else q.order("upvote_count", desc=True)
    rows = _rows(q.limit(100))
    return {
        "items": [_shape_resource(r, (user or {}).get("id")) for r in rows],
        "total": len(rows),
        # The client renders one chip per family and sends the key straight back;
        # it never needs the slug list, so expansion stays server-side only.
        "examFamilies": {k: list(v) for k, v in EXAM_FAMILY_SLUGS.items()},
    }


@router.get("/community/resources/{resource_id}", dependencies=[Depends(limit_user_or_ip("public.read.community"))])
async def resource_detail(resource_id: str, user: dict | None = Depends(get_optional_user)):
    sb = get_supabase_admin()
    row = _first(sb.table("community_resources").select("*").eq("id", resource_id))
    if not row or row.get("status") not in {"approved", "pending_review"}:
        raise HTTPException(status_code=404, detail="Resource not found")
    return {"resource": _shape_resource(row, (user or {}).get("id")), "contributor": {"id": row.get("contributed_by")}}


class ResourceContribute(BaseModel):
    title: str = Field(min_length=4, max_length=160)
    type: str = Field(min_length=2, max_length=24)
    exam: str = Field(min_length=2, max_length=64)
    subject: str = Field(default="Meta", max_length=64)
    sourceTrust: str = Field(default="community", max_length=16)
    size: str = Field(default="link", max_length=16)
    sourceUrl: HttpUrl
    # exam-prep classification (all optional)
    examId: str | None = None
    examPhaseId: str | None = None
    subjectId: str | None = None
    topicId: str | None = None
    microtopicId: str | None = None
    difficulty: str | None = Field(default=None, max_length=32)
    resourceLevel: str | None = Field(default=None, max_length=32)
    contentFormat: str | None = Field(default=None, max_length=32)
    sourceKind: str | None = Field(default=None, max_length=32)
    validFrom: str | None = None
    validUntil: str | None = None
    usableForMockGeneration: bool = False


@router.post("/community/resources", dependencies=[Depends(limit_user("upload"))])
async def contribute_resource(payload: ResourceContribute, user: dict = Depends(get_current_user)):
    if payload.sourceTrust not in {"official", "community", "coaching", "unknown"}:
        raise HTTPException(status_code=400, detail="Invalid sourceTrust")
    if payload.type not in _RESOURCE_TYPES:
        raise HTTPException(status_code=400, detail="Invalid resource type")
    sb = get_supabase_admin()
    insert_data: dict[str, Any] = {
        "title": payload.title.strip(),
        "resource_type": payload.type,
        "exam": payload.exam,
        "subject": payload.subject,
        "source_trust": payload.sourceTrust,
        "source_url": str(payload.sourceUrl),
        "contributed_by": user["id"],
        "size_label": payload.size,
        "status": "pending_review",
        "usable_for_mock_generation": payload.usableForMockGeneration,
    }
    # Include nullable classification fields only when provided.
    for src, dst in (
        ("examId", "exam_id"),
        ("examPhaseId", "exam_phase_id"),
        ("subjectId", "subject_id"),
        ("topicId", "topic_id"),
        ("microtopicId", "microtopic_id"),
        ("difficulty", "difficulty"),
        ("resourceLevel", "resource_level"),
        ("contentFormat", "content_format"),
        ("sourceKind", "source_kind"),
        ("validFrom", "valid_from"),
        ("validUntil", "valid_until"),
    ):
        val = getattr(payload, src, None)
        if val is not None:
            insert_data[dst] = val
    row = _rows(sb.table("community_resources").insert(insert_data))
    _event(sb, user["id"], "community_resource.contributed", {"resource_id": (row[0] or {}).get("id") if row else None})
    return _shape_resource(row[0], user["id"]) if row else {}


@router.post("/community/resources/{resource_id}/vote", dependencies=[Depends(limit_user("community.vote"))])
async def vote_resource(resource_id: str, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    resource = _first(sb.table("community_resources").select("id, upvote_count").eq("id", resource_id))
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")
    existing = _first(sb.table("community_resource_votes").select("id").eq("resource_id", resource_id).eq("user_id", user["id"]))
    if existing:
        sb.table("community_resource_votes").delete().eq("id", existing["id"]).execute()
        delta = -1
        voted = False
    else:
        sb.table("community_resource_votes").insert({"resource_id": resource_id, "user_id": user["id"]}).execute()
        delta = 1
        voted = True
    count = _rpc_inc(
        sb,
        "community_inc_resource_upvote_count",
        {"p_resource_id": resource_id, "p_delta": delta},
        "community_resources", resource_id, "upvote_count", delta,
    )
    if count is None:
        count = max(0, (resource.get("upvote_count") or 0) + delta)
    return {"voted": voted, "resourceId": resource_id, "upvotes": count}


@router.post("/community/resources/{resource_id}/report", dependencies=[Depends(limit_user("community.report"))])
async def report_resource(resource_id: str, payload: ReportBody, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    resource = _first(sb.table("community_resources").select("id, report_count").eq("id", resource_id))
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")
    row = _rows(
        sb.table("community_resource_reports").insert(
            {"resource_id": resource_id, "reporter_id": user["id"], "reason": payload.reason.strip(), "status": "open"}
        )
    )
    count = _rpc_inc(
        sb,
        "community_inc_resource_report_count",
        {"p_resource_id": resource_id, "p_delta": 1},
        "community_resources", resource_id, "report_count", 1,
    )
    if count is None:
        count = (resource.get("report_count") or 0) + 1
    return {"reported": True, "resourceId": resource_id, "totalReports": count, "id": (row[0] or {}).get("id") if row else None}


# Admin moderation


@router.get("/admin/community/flags")
async def admin_community_flags(admin: dict = Depends(require_admin)):
    sb = get_supabase_admin()
    forum_reports = _rows(sb.table("forum_reports").select("*").eq("status", "open").order("created_at", desc=True).limit(100))
    community_reports = _rows(sb.table("community_reports").select("*").eq("status", "pending").order("created_at", desc=True).limit(100))
    resource_reports = _rows(sb.table("community_resource_reports").select("*").eq("status", "open").order("created_at", desc=True).limit(100))
    items = []
    for r in forum_reports:
        items.append({"id": r.get("id"), "kind": "forum", "thread": r.get("post_id") or r.get("comment_id"), "reason": r.get("reason"), "raised": r.get("created_at")})
    for r in community_reports:
        items.append({"id": r.get("id"), "kind": "community", "thread": r.get("thread_id") or r.get("reply_id"), "reason": r.get("reason"), "raised": r.get("created_at")})
    for r in resource_reports:
        items.append({"id": r.get("id"), "kind": "resource", "thread": r.get("resource_id"), "reason": r.get("reason"), "raised": r.get("created_at")})
    return {"items": items}


class ModerationAction(BaseModel):
    action: str = Field(pattern="^(dismiss|hide)$")
    notes: str | None = Field(default=None, max_length=500)


@router.post("/admin/community/flags/{flag_id}")
async def admin_resolve_community_flag(flag_id: str, payload: ModerationAction, admin: dict = Depends(require_admin)):
    sb = get_supabase_admin()
    status = "dismissed" if payload.action == "dismiss" else "resolved"
    for table in ("forum_reports", "community_reports", "community_resource_reports"):
        rows = _rows(sb.table(table).select("*").eq("id", flag_id).limit(1))
        if not rows:
            continue
        report = rows[0]
        hidden_targets: dict[str, str] = {}
        if payload.action == "hide":
            hidden_targets = _hide_report_target(sb, table, report)
        sb.table(table).update({"status": status, "moderator_notes": payload.notes, "resolved_at": _now_iso()}).eq("id", flag_id).execute()
        _audit(
            sb,
            admin,
            f"community.flag.{payload.action}",
            table,
            flag_id,
            {"status": status, "notes": payload.notes, "hidden": hidden_targets or None},
        )
        return {"ok": True, "id": flag_id, "status": status, "hidden": hidden_targets}
    raise HTTPException(status_code=404, detail="Flag not found")


def _hide_report_target(sb, report_table: str, report: dict[str, Any]) -> dict[str, str]:
    """Flip the target entity's status to 'hidden' for the entity referenced by the report.

    Returns a map of {entity_type: entity_id} actually hidden. Idempotent — re-hiding
    an already-hidden entity is a no-op but still recorded.
    """
    hidden: dict[str, str] = {}
    now = _now_iso()
    if report_table == "community_reports":
        thread_id = report.get("thread_id")
        reply_id = report.get("reply_id")
        if thread_id:
            sb.table("community_threads").update({"status": "hidden", "updated_at": now}).eq("id", thread_id).execute()
            hidden["community_thread"] = thread_id
        if reply_id:
            sb.table("community_replies").update({"status": "hidden", "updated_at": now}).eq("id", reply_id).execute()
            hidden["community_reply"] = reply_id
    elif report_table == "forum_reports":
        post_id = report.get("post_id")
        comment_id = report.get("comment_id")
        if post_id:
            sb.table("forum_posts").update({"status": "hidden", "updated_at": now}).eq("id", post_id).execute()
            hidden["forum_post"] = post_id
        if comment_id:
            sb.table("forum_comments").update({"status": "hidden", "updated_at": now}).eq("id", comment_id).execute()
            hidden["forum_comment"] = comment_id
    elif report_table == "community_resource_reports":
        resource_id = report.get("resource_id")
        if resource_id:
            sb.table("community_resources").update({"status": "hidden", "updated_at": now}).eq("id", resource_id).execute()
            hidden["community_resource"] = resource_id
    return hidden
