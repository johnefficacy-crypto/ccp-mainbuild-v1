"""MONEY-1 payments switch.

The one place that decides whether a learner may start or complete a
payment. While ``PAYMENTS_ENABLED`` is off every payment entry point
answers 503 ``payments_disabled`` before it touches Razorpay or the
database. Payment code, tables and admin routes stay in place so payments
come back by flipping the flag.
"""
from __future__ import annotations

from fastapi import HTTPException

from app.core.config import get_settings

PAYMENTS_DISABLED_DETAIL = {
    "code": "payments_disabled",
    "message": "Payments are not available yet.",
}


def payments_enabled() -> bool:
    return bool(get_settings().PAYMENTS_ENABLED)


def require_payments_enabled() -> None:
    """Raise 503 ``payments_disabled`` while payments are switched off.

    Usable as a FastAPI dependency (``dependencies=[Depends(...)]``) or a
    plain call inside a handler once it knows the request is a paid one.
    """
    if not payments_enabled():
        raise HTTPException(status_code=503, detail=dict(PAYMENTS_DISABLED_DETAIL))


# ─── PLAN-GATE-1: the Pro subscription switch ────────────────────────────────

SUBSCRIPTIONS_DISABLED_DETAIL = {
    "code": "subscriptions_disabled",
    "message": "Subscriptions are not available yet.",
}


def subscriptions_enabled() -> bool:
    return bool(get_settings().SUBSCRIPTIONS_ENABLED)


def require_subscriptions_enabled() -> None:
    """Raise 503 ``subscriptions_disabled`` while the Pro subscription is off.

    Guards plan order and verify only. Marketplace and mentor payments keep
    ``require_payments_enabled``.
    """
    if not subscriptions_enabled():
        raise HTTPException(status_code=503, detail=dict(SUBSCRIPTIONS_DISABLED_DETAIL))
