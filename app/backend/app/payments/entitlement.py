"""PLAN-GATE-1 — the single source of truth for what a learner has paid for.

Pro means one thing: a ``user_subscriptions`` row with ``status='active'`` and
``current_period_end`` in the future, read with the service client. Nothing
else grants it. In particular entitlement never comes from ``user_metadata``
(client-writable through ``supabase.auth.updateUser``) or ``app_metadata``.

Results are cached per process for 60 seconds. Payment verify, the Razorpay
webhook and refunds call :func:`invalidate` so a purchase or a refund shows
at once in the worker that handled it; other workers catch up within the TTL.
Expiry needs no job: it is a date comparison on every read.
"""
from __future__ import annotations

import logging
import threading
import time
from datetime import datetime, timezone
from typing import Any

from app.db.supabase_client import get_supabase_admin

logger = logging.getLogger("career_copilot.payments.entitlement")

CACHE_TTL_SECONDS = 60.0

FREE: dict[str, Any] = {"tier": "free", "plan_code": None, "period_end": None, "is_trial": False}

_cache: dict[str, tuple[float, dict[str, Any]]] = {}
_lock = threading.Lock()


def parse_ts(value: Any) -> datetime | None:
    """Parse a PostgREST timestamptz. Naive values are taken as UTC."""
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, str) and value:
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _read(user_id: str) -> dict[str, Any]:
    sb = get_supabase_admin()
    rows = (
        sb.table("user_subscriptions")
        .select("*")  # "*" so is_trial is optional until migration 352 is applied
        .eq("user_id", user_id)
        .eq("status", "active")
        .execute()
        .data
        or []
    )
    now = datetime.now(timezone.utc)
    live = [
        (end, r) for r in rows
        if (end := parse_ts(r.get("current_period_end"))) is not None and end > now
    ]
    if not live:
        return dict(FREE)
    end, row = max(live, key=lambda pair: pair[0])
    plan_code = None
    try:
        plans = (
            sb.table("subscription_plans")
            .select("id,plan_code")
            .eq("id", row.get("plan_id"))
            .limit(1)
            .execute()
            .data
            or []
        )
        plan_code = plans[0].get("plan_code") if plans else None
    except Exception as exc:  # noqa: BLE001 — the plan label is cosmetic
        logger.warning("entitlement plan_code lookup failed for %s: %s", user_id, exc)
    return {"tier": "pro", "plan_code": plan_code, "period_end": end.isoformat(),
            "is_trial": bool(row.get("is_trial"))}


def get_entitlement(user_id: str | None) -> dict[str, Any]:
    """``{"tier": "free"|"pro", "plan_code", "period_end"}`` for one user.

    Fails closed: when the subscription read errors the answer is free, and
    that answer is not cached.
    """
    if not user_id:
        return dict(FREE)
    key = str(user_id)
    now = time.monotonic()
    with _lock:
        hit = _cache.get(key)
        if hit and hit[0] > now:
            return dict(hit[1])
    try:
        value = _read(key)
    except Exception as exc:  # noqa: BLE001
        logger.error("entitlement read failed for %s: %s", key, exc)
        return dict(FREE)
    with _lock:
        _cache[key] = (now + CACHE_TTL_SECONDS, value)
    return dict(value)


def is_pro(user_id: str | None) -> bool:
    return get_entitlement(user_id)["tier"] == "pro"


def invalidate(user_id: str | None = None) -> None:
    """Drop one user's cached entitlement, or everyone's when called bare."""
    with _lock:
        if user_id is None:
            _cache.clear()
        else:
            _cache.pop(str(user_id), None)


def pro_user_ids() -> set[str]:
    """Every user with a live Pro period, in one read (admin listings)."""
    try:
        rows = (
            get_supabase_admin()
            .table("user_subscriptions")
            .select("user_id,current_period_end")
            .eq("status", "active")
            .execute()
            .data
            or []
        )
    except Exception as exc:  # noqa: BLE001
        logger.error("pro_user_ids read failed: %s", exc)
        return set()
    now = datetime.now(timezone.utc)
    return {
        str(r["user_id"]) for r in rows
        if r.get("user_id") and (end := parse_ts(r.get("current_period_end"))) and end > now
    }
