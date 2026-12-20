"""PRO-OFFER-1 — the 1-month free Pro trial.

A trial is an ordinary ``user_subscriptions`` row (``status='active'``,
``is_trial=true``, 30 days, no payment), so entitlement, renewal and refund
treat it like any other Pro period. This module only decides who may start
one and asks the database to create it.

Rules (locked 2026-12-19):

* the learner starts it; it never starts by itself and nothing is charged;
* a permanent account that never had a trial and never had a paid
  subscription — one trial per account, ever;
* one trial per verified phone number, ever. Only a keyed hash of the number
  is stored (``trial_claims.phone_hash``), keyed with ``TRIAL_PHONE_PEPPER``.

Eligibility is settled inside the ``start_pro_trial`` database function
(migration 352) in one transaction; ``eligibility`` here is the read-only
answer for the UI and is never trusted by ``start``.
"""
from __future__ import annotations

import hashlib
import hmac
import logging
import re
from datetime import datetime, timezone
from typing import Any

from app.core.config import get_settings
from app.db.supabase_client import get_supabase_admin
from app.payments import entitlement
from app.payments.gate import subscriptions_enabled

logger = logging.getLogger(__name__)

TRIAL_DAYS = 30
TRIAL_PLAN_CODE = "pro_monthly"  # user_subscriptions.plan_id is NOT NULL
REASONS = ("used", "paid_before", "phone_used", "anonymous", "disabled")
_UNPAID = ("created", "failed")


class TrialUnavailable(Exception):
    """The trial cannot be offered right now (switched off or not set up)."""


class TrialNotEligible(Exception):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def trial_enabled() -> bool:
    """Subscriptions are on and the phone pepper is set.

    Without the pepper a phone could not be claimed, so the one-per-phone
    rule could not hold: the trial stays off for everyone.
    """
    return subscriptions_enabled() and bool(get_settings().TRIAL_PHONE_PEPPER)


def normalise_phone(raw: Any) -> str | None:
    """E.164 (``+<digits>``) from what Supabase auth holds, or None."""
    digits = re.sub(r"\D", "", str(raw or ""))
    return f"+{digits}" if 8 <= len(digits) <= 15 else None


def phone_hash(raw: Any) -> str | None:
    """HMAC-SHA256 of the E.164 phone keyed with ``TRIAL_PHONE_PEPPER``."""
    phone = normalise_phone(raw)
    pepper = get_settings().TRIAL_PHONE_PEPPER
    if not phone or not pepper:
        return None
    return hmac.new(pepper.encode(), phone.encode(), hashlib.sha256).hexdigest()


def _answer(reason: str | None) -> dict[str, Any]:
    return {"eligible": reason is None, "reason": reason}


def eligibility(user: dict[str, Any]) -> dict[str, Any]:
    """``{"eligible": bool, "reason": None | <one of REASONS>}``."""
    if not trial_enabled():
        return _answer("disabled")
    if user.get("is_anonymous"):
        return _answer("anonymous")
    sb = get_supabase_admin()
    rows = (
        sb.table("user_subscriptions").select("id,status,is_trial").eq("user_id", user["id"]).execute().data
        or []
    )
    if any(r.get("is_trial") for r in rows):
        return _answer("used")
    if any(not r.get("is_trial") and r.get("status") not in _UNPAID for r in rows):
        return _answer("paid_before")
    digest = phone_hash(user.get("phone"))
    if digest:
        claims = sb.table("trial_claims").select("user_id").eq("phone_hash", digest).limit(1).execute().data or []
        if claims and str(claims[0].get("user_id")) != str(user["id"]):
            return _answer("phone_used")
    plans = sb.table("subscription_plans").select("id").eq("plan_code", TRIAL_PLAN_CODE).limit(1).execute().data
    if not plans:
        return _answer("disabled")
    return _answer(None)


def start(user: dict[str, Any]) -> dict[str, Any]:
    """Start the caller's trial, or return the one already running.

    Raises ``TrialUnavailable`` (switched off / not set up) or
    ``TrialNotEligible``. Everything that decides is inside one database
    transaction, so parallel calls create at most one trial.
    """
    if not trial_enabled():
        raise TrialUnavailable("disabled")
    if user.get("is_anonymous"):
        raise TrialNotEligible("anonymous")
    sb = get_supabase_admin()
    data = sb.rpc(
        "start_pro_trial",
        {"p_user_id": user["id"], "p_phone_hash": phone_hash(user.get("phone")), "p_days": TRIAL_DAYS},
    ).execute().data
    row = (data[0] if isinstance(data, list) and data else data) or {}
    outcome = row.get("outcome")
    if outcome == "no_plan":
        logger.error("pro trial: the %s plan row is missing", TRIAL_PLAN_CODE)
        raise TrialUnavailable("no_plan")
    if outcome in ("used", "paid_before", "phone_used"):
        raise TrialNotEligible(outcome)
    if outcome not in ("started", "existing"):
        raise RuntimeError(f"start_pro_trial returned {outcome!r}")
    entitlement.invalidate(user["id"])
    end = entitlement.parse_ts(row.get("period_end"))
    start_ts = entitlement.parse_ts(row.get("period_start"))
    return {
        "started": outcome == "started",
        "is_trial": True,
        "period_start": start_ts.astimezone(timezone.utc).isoformat() if start_ts else None,
        "period_end": end.astimezone(timezone.utc).isoformat() if end else None,
        "active": bool(end and end > datetime.now(timezone.utc)),
    }
