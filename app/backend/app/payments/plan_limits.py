"""PLAN-GATE-1 — free-tier limits and the one helper that enforces them.

Every limit is enforced only while ``SUBSCRIPTIONS_ENABLED`` is on. With the
flag off each function here is a no-op and no usage is recorded.

Counters live in ``public.plan_usage`` (migration 350) and move only through
the ``plan_usage_consume`` / ``plan_usage_release`` RPCs, which increment and
check in one statement so parallel requests cannot overshoot a limit. Periods
are IST: a daily feature is keyed ``YYYY-MM-DD``, a monthly one ``YYYY-MM``.

A refusal is HTTP 402 with::

    {"detail": {"code": "plan_limit", "feature": ..., "limit": ..., "used": ...,
                "resets_at": <ISO IST>, "upgrade": true}}
"""
from __future__ import annotations

import logging
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Any, Iterator

from fastapi import HTTPException

from app.db.supabase_client import get_supabase_admin
from app.payments.entitlement import get_entitlement
from app.payments.gate import subscriptions_enabled  # noqa: F401 — re-exported

logger = logging.getLogger("career_copilot.payments.plan_limits")

IST = timezone(timedelta(hours=5, minutes=30))

PRACTICE_Q = "practice_q"
MOCK_FULL = "mock_full"
MOCK_SHORT = "mock_short"
AI_MSG = "ai_msg"

DAILY_FEATURES = frozenset({PRACTICE_Q, AI_MSG})
MONTHLY_FEATURES = frozenset({MOCK_FULL, MOCK_SHORT})

# A missing feature means "not limited for this tier".
LIMITS: dict[str, dict[str, int]] = {
    # MOCK-SIZE-1-FIX1 X1: 25 a day, so a free user can take one 25-question
    # subject test a day.
    "free": {PRACTICE_Q: 25, MOCK_FULL: 2, MOCK_SHORT: 4, AI_MSG: 5},
    "pro": {AI_MSG: 50},
}

TRACKED_EXAMS_CAP = {"free": 1, "pro": 3}

# Features that are not counters: Pro has them, free does not.
MOCK_ADAPTIVE = "mock_adaptive"
ANALYSIS_HISTORY = "analysis_history"
TRACKED_EXAMS = "tracked_exams"
PLAN_MANUAL_OVERRIDE = "plan_manual_override"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def period_key(feature: str, now: datetime | None = None) -> str:
    local = (now or _now()).astimezone(IST)
    return local.strftime("%Y-%m" if feature in MONTHLY_FEATURES else "%Y-%m-%d")


def resets_at(feature: str, now: datetime | None = None) -> str:
    """ISO timestamp (IST) of the moment the feature's counter starts over."""
    local = (now or _now()).astimezone(IST)
    midnight = local.replace(hour=0, minute=0, second=0, microsecond=0)
    if feature in MONTHLY_FEATURES:
        first = midnight.replace(day=1)
        nxt = first.replace(year=first.year + 1, month=1) if first.month == 12 else first.replace(month=first.month + 1)
    else:
        nxt = midnight + timedelta(days=1)
    return nxt.isoformat()


def tier_of(user: dict | None) -> str:
    return get_entitlement((user or {}).get("id"))["tier"]


def limit_for(tier: str, feature: str) -> int | None:
    return LIMITS.get(tier, LIMITS["free"]).get(feature)


def enforced_for(user: dict | None) -> bool:
    """True when free-tier restrictions apply to this user right now."""
    return subscriptions_enabled() and tier_of(user) != "pro"


def _raise_limit(feature: str, limit: int, used: int, *, resets: str | None) -> None:
    raise HTTPException(
        status_code=402,
        detail={
            "code": "plan_limit",
            "feature": feature,
            "limit": limit,
            "used": used,
            "resets_at": resets,
            "upgrade": True,
        },
    )


def _used(user_id: str, feature: str, key: str) -> int:
    rows = (
        get_supabase_admin()
        .table("plan_usage")
        .select("count")
        .eq("user_id", user_id)
        .eq("feature", feature)
        .eq("period_key", key)
        .limit(1)
        .execute()
        .data
        or []
    )
    return int(rows[0].get("count") or 0) if rows else 0


def remaining(user: dict, feature: str) -> int | None:
    """Units left this period; ``None`` when the user is not limited."""
    if not subscriptions_enabled():
        return None
    limit = limit_for(tier_of(user), feature)
    if limit is None:
        return None
    try:
        return max(0, limit - _used(user["id"], feature, period_key(feature)))
    except Exception as exc:  # noqa: BLE001
        logger.error("plan_usage read failed (%s/%s): %s", user.get("id"), feature, exc)
        return None


def require_remaining(user: dict, feature: str, amount: int = 1) -> None:
    """402 unless at least ``amount`` units are left. Consumes nothing."""
    if not subscriptions_enabled():
        return
    limit = limit_for(tier_of(user), feature)
    if limit is None:
        return
    try:
        used = _used(user["id"], feature, period_key(feature))
    except Exception as exc:  # noqa: BLE001
        logger.error("plan_usage read failed (%s/%s): %s", user.get("id"), feature, exc)
        return
    if used + max(1, amount) > limit:
        _raise_limit(feature, limit, used, resets=resets_at(feature))


def consume_or_402(user: dict, feature: str, amount: int = 1) -> int:
    """Take ``amount`` units of ``feature`` or raise 402 ``plan_limit``.

    All-or-nothing and atomic in the database. Returns the units taken (0 when
    nothing is enforced), which is what :func:`release` gives back. A failing
    counter must not lock learners out, so a database error is logged and the
    request is allowed.
    """
    if amount <= 0 or not subscriptions_enabled():
        return 0
    limit = limit_for(tier_of(user), feature)
    if limit is None:
        return 0
    key = period_key(feature)
    try:
        data = (
            get_supabase_admin()
            .rpc(
                "plan_usage_consume",
                {
                    "p_user_id": user["id"],
                    "p_feature": feature,
                    "p_period_key": key,
                    "p_limit": limit,
                    "p_amount": amount,
                },
            )
            .execute()
            .data
        )
    except Exception as exc:  # noqa: BLE001
        logger.error("plan_usage_consume failed (%s/%s): %s", user.get("id"), feature, exc)
        return 0
    row = (data[0] if isinstance(data, list) and data else data) or {}
    if not row.get("allowed"):
        _raise_limit(feature, limit, int(row.get("used") or 0), resets=resets_at(feature))
    return amount


def consume_capped(user: dict, feature: str, amount: int) -> int:
    """Take up to ``amount`` units, never refusing. Returns the units taken.

    For work that is already done when it is counted (answers graded at
    submit): the count is recorded as far as the limit allows.
    """
    left = remaining(user, feature)
    if left is None or amount <= 0:
        return 0
    take = min(amount, left)
    if take <= 0:
        return 0
    try:
        return consume_or_402(user, feature, take)
    except HTTPException:
        return 0  # a parallel request took the last units


def release(user: dict, feature: str, amount: int) -> None:
    """Give back units taken by :func:`consume_or_402` for a request that failed."""
    if amount <= 0:
        return
    try:
        get_supabase_admin().rpc(
            "plan_usage_release",
            {
                "p_user_id": user["id"],
                "p_feature": feature,
                "p_period_key": period_key(feature),
                "p_amount": amount,
            },
        ).execute()
    except Exception as exc:  # noqa: BLE001
        logger.error("plan_usage_release failed (%s/%s): %s", user.get("id"), feature, exc)


@contextmanager
def reserved(user: dict, feature: str | None, amount: int = 1) -> Iterator[None]:
    """Count a request only if it succeeds.

    Takes the units up front (402 when they are not there) and gives them back
    if the body raises — a validation error, a 404, a 409 — so a request that
    fails is never counted. ``feature=None`` is a no-op.
    """
    taken = consume_or_402(user, feature, amount) if feature else 0
    try:
        yield
    except BaseException:
        if taken:
            release(user, feature, taken)
        raise


def require_pro(user: dict, feature: str) -> None:
    """402 ``plan_limit`` with ``limit: 0`` for a Pro-only feature."""
    if enforced_for(user):
        _raise_limit(feature, 0, 0, resets=None)


# ─── attempt kinds ────────────────────────────────────────────────────────────


def is_practice_attempt(template_snapshot: dict | None) -> bool:
    """True for a practice attempt whose questions count against ``practice_q``:
    PYQ practice by section / topic, interactive practice, drills. A whole
    PYQ paper is a mock, and generated mocks are never practice."""
    snap = template_snapshot or {}
    return bool(snap.get("practice")) and snap.get("practice_mode") != "paper"


def latest_submitted_mock_id(sb: Any, user_id: str) -> str | None:
    rows = (
        sb.table("mock_attempts")
        .select("id,template_snapshot,submitted_at")
        .eq("user_id", user_id)
        .eq("status", "submitted")
        .order("submitted_at", desc=True)
        .limit(30)
        .execute()
        .data
        or []
    )
    for row in rows:
        if not is_practice_attempt(row.get("template_snapshot")):
            return str(row.get("id"))
    return None


def deep_analysis_allowed(sb: Any, user: dict, attempt_id: str) -> bool:
    """Free tier gets deep analysis on its most recent submitted mock only.

    Practice attempts are not mocks and are never locked. Fails open on a read
    error: a learner is not refused their own analysis over a database blip.
    """
    if not enforced_for(user):
        return True
    try:
        own = (
            sb.table("mock_attempts")
            .select("id,template_snapshot")
            .eq("id", attempt_id)
            .eq("user_id", user["id"])
            .limit(1)
            .execute()
            .data
            or []
        )
        if own and is_practice_attempt(own[0].get("template_snapshot")):
            return True
        latest = latest_submitted_mock_id(sb, user["id"])
    except Exception as exc:  # noqa: BLE001
        logger.error("deep-analysis gate read failed for %s: %s", user.get("id"), exc)
        return True
    return latest is None or latest == str(attempt_id)


def require_deep_analysis(sb: Any, user: dict, attempt_id: str) -> None:
    if not deep_analysis_allowed(sb, user, attempt_id):
        _raise_limit(ANALYSIS_HISTORY, 0, 0, resets=None)


# ─── usage summary for the UI ─────────────────────────────────────────────────


def usage_summary(user: dict) -> dict[str, Any]:
    """Per-feature ``{used, limit, remaining, resets_at}`` for quota hints.
    ``limit``/``remaining`` are ``None`` where the tier is not limited."""
    tier = tier_of(user)
    out: dict[str, Any] = {}
    counts: dict[tuple[str, str], int] = {}
    keys = {f: period_key(f) for f in (PRACTICE_Q, MOCK_FULL, MOCK_SHORT, AI_MSG)}
    try:
        rows = (
            get_supabase_admin()
            .table("plan_usage")
            .select("feature,period_key,count")
            .eq("user_id", user["id"])
            .in_("period_key", sorted(set(keys.values())))
            .execute()
            .data
            or []
        )
        counts = {(r.get("feature"), r.get("period_key")): int(r.get("count") or 0) for r in rows}
    except Exception as exc:  # noqa: BLE001
        logger.error("plan_usage summary read failed for %s: %s", user.get("id"), exc)
    for feature, key in keys.items():
        limit = limit_for(tier, feature)
        used = counts.get((feature, key), 0)
        out[feature] = {
            "used": used,
            "limit": limit,
            "remaining": None if limit is None else max(0, limit - used),
            "resets_at": resets_at(feature),
        }
    return out
