"""Razorpay payments + subscription plans API.

Endpoints
---------
Public / user:
    GET  /api/plans                   — list active plans (any visitor)
    GET  /api/subscriptions/me        — current user's active subscription
    GET  /api/subscriptions/trial     — may the caller start the free trial?
    POST /api/subscriptions/trial/start — start the 30-day free Pro trial
    GET  /api/payments/me             — current user's payment history
    POST /api/payments/order          — create Razorpay order for a plan
    POST /api/payments/verify         — verify checkout signature, activate sub
    POST /api/payments/webhook        — Razorpay webhook (signed, no auth)
    GET  /api/payments/{id}/receipt   — printable payment receipt (owner only)

Admin:
    GET    /api/admin/plans           — list every plan
    POST   /api/admin/plans           — create plan
    PUT    /api/admin/plans/{id}      — update plan (price, name, etc.)
    DELETE /api/admin/plans/{id}      — soft-disable plan (is_active=false)
    GET    /api/admin/subscriptions   — list all user_subscriptions
    GET    /api/admin/payments        — list all payment_history rows

Notes
-----
* All amounts are stored in **paise** (integer). UI shows ₹ = price_inr/100.
* Razorpay signature verification uses HMAC-SHA256 with `RAZORPAY_KEY_SECRET`
  for checkout and `RAZORPAY_WEBHOOK_SECRET` for webhooks.
* AI is never involved in pricing or activation — it's a deterministic
  signature check + DB write.
* PLAN-GATE-1: order and verify are behind ``SUBSCRIPTIONS_ENABLED``. Plans
  are one-time payments with no auto-renewal. Entitlement is read from
  ``user_subscriptions`` only (``app.payments.entitlement``) and is never
  written to auth metadata.
* Renewal keeps one active row per user: the paid order's row becomes the
  active one, starting at ``max(now, end of the row it replaces)``, and the
  replaced row is marked ``expired``. A refund undoes exactly that.
* PRO-OFFER-1: the free trial is an active row with ``is_trial=true`` and no
  payment, so buying during a trial starts the paid period at the trial's end
  and refunding that payment makes the trial row active again until its end.
"""
from __future__ import annotations

import html
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from app.analytics.events import record as record_event, slug as analytics_slug
from app.core.rate_limit import limit_ip, limit_user
from app.core.auth import (
    get_current_user,
    get_current_user_required_permanent,
    require_admin,
    require_permission,
)
from app.core.config import get_settings
from app.db.supabase_client import get_supabase_admin
from app.payments import razorpay_client
from app.payments import entitlement, plan_limits, trial
from app.payments.gate import (
    SUBSCRIPTIONS_DISABLED_DETAIL,
    require_subscriptions_enabled,
    subscriptions_enabled,
)

logger = logging.getLogger("career_copilot.api.payments")
router = APIRouter()

# ─── Razorpay client ──────────────────────────────────────────────────────────


def _rzp_client():
    return razorpay_client.get_client()


def _verify_checkout_signature(order_id: str, payment_id: str, signature: str) -> bool:
    return razorpay_client.verify_signature(order_id, payment_id, signature)


def _verify_webhook_signature(raw_body: bytes, signature: str) -> bool:
    return razorpay_client.verify_webhook_signature(raw_body, signature)


def _ensure_profile(user: dict) -> None:
    """user_subscriptions.user_id FKs into profiles — bootstrap if missing."""
    sb = get_supabase_admin()
    rows = sb.table("profiles").select("id").eq("id", user["id"]).limit(1).execute().data or []
    if rows:
        return
    sb.table("profiles").insert(
        {
            "id": user["id"],
            "full_name": user.get("name") or (user.get("email") or "").split("@")[0] or "User",
        }
    ).execute()


def _period_for(plan: dict[str, Any] | None) -> timedelta:
    return timedelta(days=365) if (plan or {}).get("interval") == "annual" else timedelta(days=30)


# A subscription row may be activated only from these states. Anything else
# (active, expired, refunded, cancelled) has already been settled, which is
# what makes a repeated verify or webhook for the same payment a no-op.
_ACTIVATABLE = ("created", "failed")


def _activate_subscription(sb, sub: dict[str, Any], plan: dict[str, Any] | None, payment_id: str | None) -> bool:
    """Make the paid order's row the user's one active subscription.

    The new period starts at ``max(now, current_period_end of the active row
    it replaces)``, so paying early never loses days; the replaced row is
    marked ``expired`` (the partial unique index allows one active row per
    user). Returns False, changing nothing, when the row was already settled.
    """
    if sub.get("status") not in _ACTIVATABLE:
        return False
    now = datetime.now(timezone.utc)
    user_id = sub["user_id"]
    previous = (
        sb.table("user_subscriptions")
        .select("id,current_period_end")
        .eq("user_id", user_id)
        .in_("status", ["active", "past_due"])
        .neq("id", sub["id"])
        .execute()
        .data
        or []
    )
    start = now
    for row in previous:
        end = entitlement.parse_ts(row.get("current_period_end"))
        if end and end > start:
            start = end
    if previous:
        sb.table("user_subscriptions").update({"status": "expired"}).eq("user_id", user_id).in_(
            "status", ["active", "past_due"]
        ).neq("id", sub["id"]).execute()
    updated = (
        sb.table("user_subscriptions")
        .update(
            {
                "status": "active",
                "razorpay_payment_id": payment_id,
                "current_period_start": start.isoformat(),
                "current_period_end": (start + _period_for(plan)).isoformat(),
            }
        )
        .eq("id", sub["id"])
        .in_("status", list(_ACTIVATABLE))
        .execute()
        .data
        or []
    )
    entitlement.invalidate(user_id)
    if updated:  # verify and the webhook both land here; only the winner updates
        record_event(sb, user_id, "payment_succeeded",
                     {"plan": analytics_slug(_external_plan_id(plan or {}) or sub.get("plan_id"))})
    return bool(updated)


def _refund_subscription(sb, sub: dict[str, Any]) -> bool:
    """End what a refunded payment bought. Idempotent.

    The row becomes ``refunded`` with ``current_period_end = now``, so Pro
    ends at once. Only the days this payment added are removed:

    * it is the active row and it replaced an earlier row whose own period is
      still running → that earlier row is active again until its own end;
    * it was itself replaced by a later payment → the later row moves back by
      this row's length.
    """
    if sub.get("status") == "refunded":
        return False
    now = datetime.now(timezone.utc)
    user_id = sub["user_id"]
    start = entitlement.parse_ts(sub.get("current_period_start"))
    end = entitlement.parse_ts(sub.get("current_period_end"))
    was = sub.get("status")

    sb.table("user_subscriptions").update(
        {"status": "refunded", "current_period_end": now.isoformat(), "cancelled_at": now.isoformat()}
    ).eq("id", sub["id"]).execute()

    if was == "active" and start:
        for row in (
            sb.table("user_subscriptions").select("id,current_period_end")
            .eq("user_id", user_id).eq("status", "expired").execute().data or []
        ):
            prev_end = entitlement.parse_ts(row.get("current_period_end"))
            if prev_end and prev_end == start and prev_end > now:
                sb.table("user_subscriptions").update({"status": "active"}).eq("id", row["id"]).execute()
                break
    elif was == "expired" and start and end and end > start:
        added = end - start
        for row in (
            sb.table("user_subscriptions").select("id,current_period_start,current_period_end")
            .eq("user_id", user_id).eq("status", "active").execute().data or []
        ):
            later_start = entitlement.parse_ts(row.get("current_period_start"))
            later_end = entitlement.parse_ts(row.get("current_period_end"))
            if not later_start or not later_end or later_start < end:
                continue
            sb.table("user_subscriptions").update(
                {
                    "current_period_start": (later_start - added).isoformat(),
                    "current_period_end": max(now, later_end - added).isoformat(),
                }
            ).eq("id", row["id"]).execute()
    entitlement.invalidate(user_id)
    return True


def _ensure_receipt(sb, payment_id: str | None) -> str | None:
    """Give the captured payment its receipt number, once.

    ``CCP-RCPT-<YYYY>-<6-digit sequence>`` from the database sequence. A
    payment that already has a receipt keeps it; a unique index on
    ``razorpay_payment_id`` (where ``receipt_no`` is set) backs that up.
    """
    if not payment_id:
        return None
    rows = (
        sb.table("payment_history")
        .select("id,receipt_no,created_at")
        .eq("razorpay_payment_id", payment_id)
        .eq("status", "captured")
        .order("created_at")
        .execute()
        .data
        or []
    )
    if not rows:
        return None
    existing = next((r["receipt_no"] for r in rows if r.get("receipt_no")), None)
    if existing:
        return existing
    try:
        receipt_no = sb.rpc("next_receipt_no", {}).execute().data
        if isinstance(receipt_no, list):
            receipt_no = receipt_no[0] if receipt_no else None
        if isinstance(receipt_no, dict):
            receipt_no = receipt_no.get("next_receipt_no")
        if not receipt_no:
            return None
        sb.table("payment_history").update({"receipt_no": receipt_no}).eq("id", rows[0]["id"]).execute()
        return receipt_no
    except Exception as exc:  # noqa: BLE001 — a receipt must not fail a captured payment
        logger.error("receipt assignment failed for payment %s: %s", payment_id, exc)
        return None


# ─── Schemas ──────────────────────────────────────────────────────────────────


class PlanIn(BaseModel):
    id: str = Field(..., min_length=2, max_length=64)
    name: str
    description: str | None = None
    price_inr: int = Field(..., ge=0)  # paise
    interval: str = "monthly"
    features: list[str] | dict | None = None
    is_active: bool = True
    sort_order: int = 0


class PlanPatch(BaseModel):
    name: str | None = None
    description: str | None = None
    price_inr: int | None = Field(default=None, ge=0)
    interval: str | None = None
    features: list[str] | dict | None = None
    is_active: bool | None = None
    sort_order: int | None = None


class OrderIn(BaseModel):
    plan_id: str


class VerifyIn(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str


def _slugify(value: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
    return s[:64] or "plan"


_UUID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
    re.IGNORECASE,
)


def _is_uuid_like(value: str | None) -> bool:
    return bool(value and _UUID_RE.match(str(value)))


def _external_plan_id(row: dict[str, Any] | None) -> str | None:
    if not row:
        return None
    return row.get("plan_code") or (str(row.get("id")) if row.get("id") else None)


def _normalise_plan_row(row: dict[str, Any]) -> dict[str, Any]:
    out = dict(row)
    db_id = str(out["id"]) if out.get("id") is not None else None
    out["db_id"] = db_id
    out["id"] = _external_plan_id(out) or db_id
    if out.get("price_inr") is None:
        legacy_price = out.get("price")
        out["price_inr"] = int(float(legacy_price or 0) * 100)
    out.setdefault("currency", "INR")
    out["interval"] = out.get("interval") or out.get("billing_period") or "monthly"
    out.setdefault("features", [])
    out.setdefault("sort_order", 0)
    out.setdefault("description", None)
    return out


def _find_plan(sb, plan_id: str, *, active_only: bool = False) -> dict[str, Any] | None:
    q = sb.table("subscription_plans").select("*").eq("plan_code", plan_id)
    if active_only:
        q = q.eq("is_active", True)
    try:
        rows = q.limit(1).execute().data or []
    except Exception as exc:  # noqa: BLE001
        logger.warning("subscription_plans lookup by plan_code failed: %s", exc)
        rows = []
    if rows:
        return _normalise_plan_row(rows[0])

    if not _is_uuid_like(plan_id):
        return None

    q = sb.table("subscription_plans").select("*").eq("id", plan_id)
    if active_only:
        q = q.eq("is_active", True)
    rows = q.limit(1).execute().data or []
    return _normalise_plan_row(rows[0]) if rows else None


def _list_subscription_plans(sb, *, active_only: bool) -> list[dict[str, Any]]:
    try:
        q = sb.table("subscription_plans").select("*").order("sort_order")
        if active_only:
            q = q.eq("is_active", True)
        rows = q.execute().data or []
    except Exception as exc:  # noqa: BLE001
        logger.warning("subscription_plans rich query unavailable, falling back to legacy shape: %s", exc)
        q = sb.table("subscription_plans").select("*")
        if active_only:
            q = q.eq("is_active", True)
        rows = q.execute().data or []
    return sorted((_normalise_plan_row(r) for r in rows), key=lambda r: r.get("sort_order") or 0)


def _normalise_subscription_row(row: dict[str, Any], plan_by_db_id: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    out = dict(row)
    plan = out.get("plan")
    if isinstance(plan, dict):
        normalised_plan = _normalise_plan_row(plan)
        out["plan"] = normalised_plan
        out["plan_id"] = normalised_plan["id"]
    elif plan_by_db_id and out.get("plan_id"):
        plan_row = plan_by_db_id.get(str(out.get("plan_id")))
        if plan_row:
            out["plan_id"] = plan_row["id"]
    return out


# ─── Public — plans ───────────────────────────────────────────────────────────


@router.get("/plans", dependencies=[Depends(limit_ip("public.read.catalog"))])
def list_plans_public():
    sb = get_supabase_admin()
    return {"plans": _list_subscription_plans(sb, active_only=True)}


# ─── Admin — plan CRUD ────────────────────────────────────────────────────────


@router.get("/admin/plans")
def admin_list_plans(_: dict = Depends(require_admin)):
    sb = get_supabase_admin()
    return {"plans": _list_subscription_plans(sb, active_only=False)}


@router.post("/admin/plans")
def admin_create_plan(payload: PlanIn, _: dict = Depends(require_permission("payments.manage"))):
    sb = get_supabase_admin()
    plan_id = _slugify(payload.id)
    record = {
        "plan_code": plan_id,
        "name": payload.name,
        "description": payload.description,
        "price_inr": payload.price_inr,
        "interval": payload.interval,
        "features": payload.features or [],
        "is_active": payload.is_active,
        "sort_order": payload.sort_order,
    }
    try:
        rows = sb.table("subscription_plans").insert(record).execute().data or []
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"Could not create plan: {exc}")
    return {"plan": _normalise_plan_row(rows[0]) if rows else {**record, "id": plan_id}}


@router.put("/admin/plans/{plan_id}")
def admin_update_plan(plan_id: str, patch: PlanPatch, _: dict = Depends(require_permission("payments.manage"))):
    sb = get_supabase_admin()
    plan = _find_plan(sb, plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    update = {k: v for k, v in patch.model_dump(exclude_none=True).items()}
    if not update:
        raise HTTPException(status_code=400, detail="No fields to update")
    rows = (
        sb.table("subscription_plans")
        .update(update)
        .eq("id", plan["db_id"])
        .execute()
        .data
        or []
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Plan not found")
    return {"plan": _normalise_plan_row(rows[0])}


@router.delete("/admin/plans/{plan_id}")
def admin_disable_plan(plan_id: str, _: dict = Depends(require_permission("payments.manage"))):
    sb = get_supabase_admin()
    plan = _find_plan(sb, plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    rows = (
        sb.table("subscription_plans")
        .update({"is_active": False})
        .eq("id", plan["db_id"])
        .execute()
        .data
        or []
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Plan not found")
    return {"plan": _normalise_plan_row(rows[0])}


# ─── User — subscription + payments ───────────────────────────────────────────


@router.get("/subscriptions/me")
def my_subscription(user: dict = Depends(get_current_user)):
    """The caller's entitlement, plus quota usage while subscriptions are on."""
    sb = get_supabase_admin()
    rows = (
        sb.table("user_subscriptions")
        .select("*, plan:subscription_plans(id,plan_code,name,price_inr,interval,features)")
        .eq("user_id", user["id"])
        .order("created_at", desc=True)
        .limit(5)
        .execute()
        .data
        or []
    )
    rows = [_normalise_subscription_row(r) for r in rows]
    ent = entitlement.get_entitlement(user["id"])
    active = next((r for r in rows if r.get("status") == "active"), None) if ent["tier"] == "pro" else None
    enabled = subscriptions_enabled()
    return {
        "tier": ent["tier"],
        "plan_code": ent["plan_code"],
        "period_end": ent["period_end"],
        "is_trial": bool(ent.get("is_trial")),
        "enabled": enabled,
        "usage": plan_limits.usage_summary(user) if enabled else None,
        "tracked_exams_limit": plan_limits.TRACKED_EXAMS_CAP[ent["tier"]] if enabled else None,
        "active": active,
        "history": rows,
    }


@router.get("/subscriptions/trial")
def trial_eligibility(user: dict = Depends(get_current_user)):
    """``{"eligible", "reason"}`` — whether the caller may start the free trial."""
    try:
        return trial.eligibility(user)
    except Exception as exc:  # noqa: BLE001 — e.g. migration 352 not applied yet
        logger.error("trial eligibility read failed for %s: %s", user.get("id"), exc)
        return {"eligible": False, "reason": "disabled"}


@router.post("/subscriptions/trial/start", dependencies=[Depends(limit_user("payments.write"))])
def trial_start(user: dict = Depends(get_current_user)):
    """Start the caller's 30-day free Pro trial. No payment, nothing charged.

    Idempotent: a repeat call while the trial runs returns the same period.
    503 ``subscriptions_disabled`` when switched off; 409
    ``trial_not_eligible`` with the reason otherwise.
    """
    require_subscriptions_enabled()
    try:
        started = trial.start(user)
        if isinstance(started, dict) and started.get("started"):
            record_event(get_supabase_admin(), user["id"], "trial_started")
        return started
    except trial.TrialUnavailable:
        raise HTTPException(status_code=503, detail=dict(SUBSCRIPTIONS_DISABLED_DETAIL))
    except trial.TrialNotEligible as exc:
        raise HTTPException(
            status_code=409,
            detail={"code": "trial_not_eligible", "reason": exc.reason,
                    "message": "A free trial is not available for this account."},
        )


@router.get("/payments/me")
def my_payments(user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    rows = (
        sb.table("payment_history")
        .select("*")
        .eq("user_id", user["id"])
        .order("created_at", desc=True)
        .limit(50)
        .execute()
        .data
        or []
    )
    return {"payments": rows}


# ─── User — order + verify ────────────────────────────────────────────────────


@router.post("/payments/order", dependencies=[Depends(require_subscriptions_enabled), Depends(limit_user("payments.write"))])
def create_order(body: OrderIn, user: dict = Depends(get_current_user_required_permanent)):
    _ensure_profile(user)
    sb = get_supabase_admin()
    plan = _find_plan(sb, body.plan_id, active_only=True)
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found or inactive")
    if (plan.get("price_inr") or 0) <= 0:
        raise HTTPException(status_code=400, detail="Free plan does not require payment")

    rzp = _rzp_client()
    receipt = f"cc_{user['id'][:8]}_{int(datetime.now(timezone.utc).timestamp())}"
    try:
        rzp_order = rzp.order.create(
            {
                "amount": int(plan["price_inr"]),
                "currency": plan.get("currency") or "INR",
                "receipt": receipt[:40],
                "notes": {"user_id": user["id"], "plan_id": plan["id"]},
            }
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("Razorpay order.create failed")
        raise HTTPException(status_code=502, detail=f"Razorpay error: {exc}")

    sub_record = {
        "user_id": user["id"],
        "plan_id": plan["db_id"],
        "status": "created",
        "razorpay_order_id": rzp_order["id"],
        "amount_paid_inr": int(plan["price_inr"]),
        "currency": plan.get("currency") or "INR",
    }
    sub = sb.table("user_subscriptions").insert(sub_record).execute().data
    sub_id = (sub[0]["id"] if sub else None)

    sb.table("payment_history").insert(
        {
            "user_id": user["id"],
            "subscription_id": sub_id,
            "plan_id": plan["id"],
            "razorpay_order_id": rzp_order["id"],
            "amount_inr": int(plan["price_inr"]),
            "currency": plan.get("currency") or "INR",
            "status": "created",
            "source": "checkout",
            "raw_event": {"order": rzp_order},
        }
    ).execute()
    record_event(sb, user["id"], "checkout_started", {"plan": analytics_slug(_external_plan_id(plan) or plan["id"])})

    settings = get_settings()
    return {
        "order": {
            "id": rzp_order["id"],
            "amount": rzp_order["amount"],
            "currency": rzp_order["currency"],
            "receipt": rzp_order.get("receipt"),
        },
        "key_id": settings.NEXT_PUBLIC_RAZORPAY_KEY_ID or settings.RAZORPAY_KEY_ID,
        "plan": {
            "id": plan["id"],
            "name": plan["name"],
            "price_inr": plan["price_inr"],
            "interval": plan["interval"],
        },
        "user": {"email": user.get("email"), "name": user.get("name")},
    }


@router.post("/payments/verify", dependencies=[Depends(require_subscriptions_enabled), Depends(limit_user("payments.write"))])
def verify_payment(body: VerifyIn, user: dict = Depends(get_current_user_required_permanent)):
    if not _verify_checkout_signature(
        body.razorpay_order_id, body.razorpay_payment_id, body.razorpay_signature
    ):
        raise HTTPException(status_code=400, detail="Invalid payment signature")

    sb = get_supabase_admin()
    sub_rows = (
        sb.table("user_subscriptions")
        .select("*")
        .eq("razorpay_order_id", body.razorpay_order_id)
        .eq("user_id", user["id"])
        .limit(1)
        .execute()
        .data
        or []
    )
    if not sub_rows:
        raise HTTPException(status_code=404, detail="Order not found for this user")
    sub = sub_rows[0]

    plan = _find_plan(sb, sub["plan_id"]) or {}
    external_plan_id = _external_plan_id(plan) or sub["plan_id"]

    # Idempotent: a row the webhook (or an earlier verify) already settled is
    # left alone, so the same payment never buys a second period.
    if _activate_subscription(sb, sub, plan, body.razorpay_payment_id):
        sb.table("payment_history").insert(
            {
                "user_id": user["id"],
                "subscription_id": sub["id"],
                "plan_id": external_plan_id,
                "razorpay_order_id": body.razorpay_order_id,
                "razorpay_payment_id": body.razorpay_payment_id,
                "amount_inr": sub.get("amount_paid_inr") or 0,
                "currency": sub.get("currency") or "INR",
                "status": "captured",
                "source": "checkout",
                "event": "checkout.captured",
            }
        ).execute()
    receipt_no = _ensure_receipt(sb, body.razorpay_payment_id)
    entitlement.invalidate(user["id"])
    ent = entitlement.get_entitlement(user["id"])

    return {
        "status": "active" if ent["tier"] == "pro" else sub.get("status"),
        "plan_id": external_plan_id,
        "subscription_id": sub["id"],
        "period_end": ent["period_end"],
        "receipt_no": receipt_no,
    }


# ─── Webhook ──────────────────────────────────────────────────────────────────


@router.post("/payments/webhook")
async def razorpay_webhook(request: Request):
    raw = await request.body()
    signature = request.headers.get("X-Razorpay-Signature", "")
    if not _verify_webhook_signature(raw, signature):
        raise HTTPException(status_code=400, detail="Invalid webhook signature")

    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON body")

    event = payload.get("event") or "unknown"
    payment_entity = (
        ((payload.get("payload") or {}).get("payment") or {}).get("entity") or {}
    )
    order_id = payment_entity.get("order_id")
    payment_id = payment_entity.get("id")

    sb = get_supabase_admin()

    sub_rows = (
        sb.table("user_subscriptions")
        .select("*")
        .eq("razorpay_order_id", order_id)
        .limit(1)
        .execute()
        .data
        or []
    ) if order_id else []
    sub = sub_rows[0] if sub_rows else None

    status_map = {
        "payment.authorized": "attempted",
        "payment.captured": "captured",
        "payment.failed": "failed",
        "refund.created": "refunded",
        "refund.processed": "refunded",
    }
    ph_status = status_map.get(event, "attempted")
    plan = _find_plan(sb, sub["plan_id"]) if sub else None
    external_plan_id = _external_plan_id(plan) if plan else None

    sb.table("payment_history").insert(
        {
            "user_id": sub["user_id"] if sub else None,
            "subscription_id": sub["id"] if sub else None,
            "plan_id": external_plan_id or (sub["plan_id"] if sub else None),
            "razorpay_order_id": order_id,
            "razorpay_payment_id": payment_id,
            "amount_inr": payment_entity.get("amount") or 0,
            "currency": payment_entity.get("currency") or "INR",
            "status": ph_status,
            "method": payment_entity.get("method"),
            "source": "webhook",
            "event": event,
            "raw_event": payload,
        }
    ).execute() if sub else None
    if not sub:
        logger.warning("Webhook %s referenced unknown order_id=%s — skipping insert", event, order_id)

    if sub and event == "payment.captured":
        _activate_subscription(sb, sub, plan, payment_id)
        _ensure_receipt(sb, payment_id)
    elif sub and event == "payment.failed":
        if sub.get("status") in _ACTIVATABLE:
            sb.table("user_subscriptions").update({"status": "failed"}).eq("id", sub["id"]).execute()
    elif sub and event == "refund.processed":
        # Refunds are issued by hand from the Razorpay dashboard; the webhook
        # is what ends Pro. ``refund.created`` is recorded above but changes
        # nothing until the refund is processed.
        _refund_subscription(sb, sub)
    if sub:
        entitlement.invalidate(sub["user_id"])

    return {"ok": True, "event": event}


# ─── Receipt ──────────────────────────────────────────────────────────────────

_IST = plan_limits.IST


def _ist_date(value: Any) -> str:
    dt = entitlement.parse_ts(value)
    return dt.astimezone(_IST).strftime("%d %b %Y") if dt else "—"


def _rupees(paise: Any) -> str:
    amount = int(paise or 0)
    whole, frac = divmod(amount, 100)
    return f"₹{whole:,}" + (f".{frac:02d}" if frac else "")


def render_receipt_html(*, payment: dict, sub: dict | None, plan: dict | None, buyer: dict, seller: dict) -> str:
    """A printable receipt. The seller is not registered under GST, so this is
    a payment receipt: it carries no tax line and is not called an invoice."""
    e = html.escape
    period = "—"
    if sub and sub.get("current_period_start") and sub.get("current_period_end"):
        period = f"{_ist_date(sub['current_period_start'])} to {_ist_date(sub['current_period_end'])}"
    plan_name = (plan or {}).get("name") or payment.get("plan_id") or "Pro"
    rows = [
        ("Receipt no.", payment.get("receipt_no") or "—"),
        ("Date (IST)", _ist_date(payment.get("created_at"))),
        ("Plan", plan_name),
        ("Period", period),
        ("Amount paid", _rupees(payment.get("amount_inr"))),
        ("Razorpay payment id", payment.get("razorpay_payment_id") or "—"),
    ]
    body_rows = "".join(f"<tr><th>{e(str(k))}</th><td>{e(str(v))}</td></tr>" for k, v in rows)
    buyer_contact = buyer.get("phone") or buyer.get("email") or ""
    seller_lines = "<br>".join(e(str(v)) for v in (seller.get("name"), seller.get("email"), seller.get("city")) if v)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Payment Receipt {e(str(payment.get("receipt_no") or ""))}</title>
<style>
body{{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:#1b1b1b;max-width:640px;margin:32px auto;padding:0 20px;line-height:1.5}}
h1{{font-size:22px;margin:0 0 20px}}
.parties{{display:flex;gap:32px;flex-wrap:wrap;margin-bottom:20px}}
.parties div{{flex:1;min-width:200px}}
.label{{font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:#666}}
table{{width:100%;border-collapse:collapse;margin:8px 0 20px}}
th,td{{text-align:left;padding:9px 0;border-bottom:1px solid #ddd;font-size:15px}}
th{{font-weight:500;color:#555;width:45%}}
.note{{font-size:13px;color:#555}}
button{{font:inherit;padding:8px 16px;border:1px solid #888;border-radius:6px;background:#fff;cursor:pointer}}
@media print{{button{{display:none}}body{{margin:0}}}}
</style></head><body>
<h1>Payment Receipt</h1>
<div class="parties">
<div><div class="label">Received by</div>{seller_lines}</div>
<div><div class="label">Received from</div>{e(str(buyer.get("name") or "Learner"))}<br>{e(str(buyer_contact))}</div>
</div>
<table>{body_rows}</table>
<p class="note">Supplier not registered under GST; no GST charged.</p>
<p><button type="button" onclick="window.print()">Print</button></p>
</body></html>"""


@router.get("/payments/{payment_id}/receipt", response_class=HTMLResponse)
def payment_receipt(payment_id: str, user: dict = Depends(get_current_user)):
    """Printable receipt for one of the caller's own captured payments.
    Anything else — another user's payment, an unknown id, a payment with no
    receipt — is a 404."""
    if not _is_uuid_like(payment_id):
        raise HTTPException(status_code=404, detail="Receipt not found")
    sb = get_supabase_admin()
    rows = (
        sb.table("payment_history")
        .select("*")
        .eq("id", payment_id)
        .eq("user_id", user["id"])
        .limit(1)
        .execute()
        .data
        or []
    )
    payment = rows[0] if rows else None
    if not payment or not payment.get("receipt_no"):
        raise HTTPException(status_code=404, detail="Receipt not found")
    sub = None
    if payment.get("subscription_id"):
        sub_rows = (
            sb.table("user_subscriptions").select("*")
            .eq("id", payment["subscription_id"]).eq("user_id", user["id"]).limit(1).execute().data
            or []
        )
        sub = sub_rows[0] if sub_rows else None
    plan = _find_plan(sb, payment.get("plan_id")) if payment.get("plan_id") else None
    name = user.get("name")
    if not name:
        prof = sb.table("profiles").select("full_name").eq("id", user["id"]).limit(1).execute().data or []
        name = (prof[0].get("full_name") if prof else None)
    settings = get_settings()
    return HTMLResponse(
        render_receipt_html(
            payment=payment,
            sub=sub,
            plan=plan,
            buyer={"name": name, "phone": user.get("phone"), "email": user.get("email")},
            seller={"name": settings.LEGAL_NAME, "email": settings.LEGAL_EMAIL, "city": settings.LEGAL_CITY},
        )
    )


# ─── Admin — read-only views ──────────────────────────────────────────────────


@router.get("/admin/subscriptions")
def admin_subs(_: dict = Depends(require_admin), limit: int = 100):
    sb = get_supabase_admin()
    rows = (
        sb.table("user_subscriptions")
        .select("*")
        .order("created_at", desc=True)
        .limit(min(limit, 500))
        .execute()
        .data
        or []
    )
    plans = _list_subscription_plans(sb, active_only=False)
    plan_by_db_id = {str(p["db_id"]): p for p in plans if p.get("db_id")}
    rows = [_normalise_subscription_row(r, plan_by_db_id) for r in rows]
    return {"subscriptions": rows}


@router.get("/admin/payments")
def admin_payments(_: dict = Depends(require_admin), limit: int = 100):
    sb = get_supabase_admin()
    rows = (
        sb.table("payment_history")
        .select("*")
        .order("created_at", desc=True)
        .limit(min(limit, 500))
        .execute()
        .data
        or []
    )
    return {"payments": rows}
