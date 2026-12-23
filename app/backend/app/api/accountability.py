"""Accountability runtime — partners, groups and a learner's own mentor
bookings, backed by Supabase.

CLEAN-1: the sample-mentor order and booking routes, and the hard-coded
mentor catalogue they sold from, are gone. What remains under ``/mentors``
only lists and cancels a learner's existing ``mentor_bookings`` rows. Real mentor sessions live in
``community_runtime``.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app.core.rate_limit import limit_user
from app.core.auth import get_current_user
from app.db.supabase_client import get_supabase_admin


router = APIRouter(prefix="/accountability", tags=["accountability"])


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _is_uuid(v: Any) -> bool:
    try:
        UUID(str(v))
        return True
    except (TypeError, ValueError, AttributeError):
        return False


def _shape_booking(row: dict) -> dict:
    return {
        "id": row.get("id"),
        "mentor_id": row.get("mentor_id"),
        "mentor_slug": row.get("mentor_slug"),
        "mentor_name": row.get("metadata", {}).get("mentor_name"),
        "slot": row.get("slot"),
        "duration_minutes": row.get("duration_minutes") or 60,
        "price_inr": row.get("price_inr"),
        "notes": row.get("notes"),
        "agenda": row.get("agenda"),
        "status": row.get("status"),
        "payment_id": row.get("payment_id"),
        "payment_status": row.get("payment_status"),
        "metadata": row.get("metadata") or {},
        "confirmed_at": row.get("confirmed_at"),
        "cancelled_at": row.get("cancelled_at"),
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
    }


@router.get("/mentors/bookings")
def list_bookings(
    status: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    user: dict = Depends(get_current_user),
) -> dict:
    sb = get_supabase_admin()
    q = sb.table("mentor_bookings").select("*").eq("user_id", user["id"])
    if status:
        q = q.eq("status", status)
    rows = q.order("created_at", desc=True).limit(limit).execute().data or []
    return {"items": [_shape_booking(r) for r in rows]}


class CancelBody(BaseModel):
    reason: str | None = None


@router.post("/mentors/bookings/{booking_id}/cancel", dependencies=[Depends(limit_user("community.member"))])
def cancel_booking(booking_id: str, body: CancelBody, user: dict = Depends(get_current_user)) -> dict:
    if not _is_uuid(booking_id):
        raise HTTPException(status_code=400, detail="Invalid id")
    sb = get_supabase_admin()
    row = (
        sb.table("mentor_bookings")
        .select("status,metadata")
        .eq("id", booking_id)
        .eq("user_id", user["id"])
        .limit(1)
        .execute()
        .data
    )
    if not row:
        raise HTTPException(status_code=404, detail="Booking not found")
    if row[0].get("status") in {"completed", "cancelled", "refunded"}:
        raise HTTPException(status_code=409, detail=f"Cannot cancel a {row[0]['status']} booking")
    updated = (
        sb.table("mentor_bookings")
        .update(
            {
                "status": "cancelled",
                "cancelled_at": _now_iso(),
                "updated_at": _now_iso(),
                "metadata": {**(row[0].get("metadata") or {}), "cancel_reason": body.reason},
            }
        )
        .eq("id", booking_id)
        .execute()
        .data
    )
    return _shape_booking(updated[0]) if updated else {"ok": True, "id": booking_id, "status": "cancelled"}


# ───────────────────────── Partners + Groups ─────────────────────────
# These already use Supabase via app.study_os.social_sessions; lifting the
# placeholder shim here keeps the contract identical for the frontend.


class PartnerReq(BaseModel):
    partner_id: str
    message: str | None = None
    pairing_goal: str = "discipline"


@router.get("/partners")
def list_partners(user: dict = Depends(get_current_user)) -> dict:
    from app.study_os.social_sessions import list_partner_suggestions, list_pairs

    sb = get_supabase_admin()
    pairs = list_pairs(sb, user["id"])
    suggestions = list_partner_suggestions(sb, user["id"], limit=10)
    return {"suggested": suggestions, "pairs": pairs}


@router.post("/partners/request", dependencies=[Depends(limit_user("community.member"))])
def request_partner(body: PartnerReq, user: dict = Depends(get_current_user)) -> dict:
    """Create a *pending* partner request. Consent-first: the pair is created
    only when the recipient accepts via ``/partners/requests/{id}/respond``."""
    from app.study_os.social_sessions import request_partner as svc_request

    try:
        return svc_request(
            get_supabase_admin(),
            user["id"],
            body.partner_id,
            pairing_goal=body.pairing_goal,
            message=body.message,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


class PartnerRespondReq(BaseModel):
    action: str


@router.post("/partners/requests/{request_id}/respond", dependencies=[Depends(limit_user("community.member"))])
def respond_partner_request(request_id: str, body: PartnerRespondReq, user: dict = Depends(get_current_user)) -> dict:
    """Recipient accepts/declines a pending request. Accept atomically creates
    the pair with a one-active-pair guard (migration 193)."""
    from app.study_os.social_sessions import respond_partner as svc_respond

    try:
        return svc_respond(get_supabase_admin(), user["id"], request_id, body.action)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@router.get("/groups")
def list_groups(user: dict = Depends(get_current_user)) -> dict:
    from app.study_os.social_sessions import list_groups as svc_list_groups

    return {"items": svc_list_groups(get_supabase_admin(), user["id"])}


class GroupJoinBody(BaseModel):
    group_id: str


@router.post("/groups/join", dependencies=[Depends(limit_user("community.member"))])
def join_group(body: GroupJoinBody, user: dict = Depends(get_current_user)) -> dict:
    from app.study_os.social_sessions import join_group as svc_join

    try:
        return svc_join(get_supabase_admin(), user["id"], body.group_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
