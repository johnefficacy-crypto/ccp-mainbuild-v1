"""ANALYTICS-1 — the event list and the one writer.

``record(sb, user_id, event, props)`` is called from the route where the thing
happens, on the service-role client. It never raises: analytics must not be
able to fail a sign-up, a mock or a payment. A bad event name or bad props is
logged and dropped.

What may be stored is decided here and nowhere else:

* the event must be in ``EVENTS``;
* every prop key must be listed for that event, and its value must be one of
  the listed values (or, for a ``SLUG`` prop, a short lower-case identifier).

So there is no way to put free text, a phone number, an email, a name or an
answer into ``product_events.props``: nothing accepts them.
"""
from __future__ import annotations

import logging
import re
import threading
from datetime import datetime, timedelta, timezone
from typing import Any, Mapping

logger = logging.getLogger(__name__)

TABLE = "product_events"

#: A prop that takes a short identifier (an onboarding step id, a plan code).
SLUG = "slug"
_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_\-]{0,39}$")

#: Keys that are never accepted, whatever an event lists. Belt and braces: the
#: per-event allowlist already excludes them.
PII_KEYS: frozenset[str] = frozenset({
    "phone", "mobile", "email", "name", "full_name", "first_name", "last_name",
    "address", "dob", "date_of_birth", "answer", "answer_text", "message",
    "text", "query", "otp", "token", "ip",
})

OTP_FAIL_REASONS = frozenset({
    "invalid_code", "expired_code", "rate_limited", "invalid_phone",
    "sms_send_failed", "network", "other",
})

#: event -> {prop: allowed values | SLUG}. An event with no props maps to {}.
EVENTS: dict[str, dict[str, Any]] = {
    # sign-up and onboarding
    "landing_cta_clicked": {"cta": SLUG},
    "signup_started": {"method": frozenset({"phone", "google", "guest"})},
    "guest_started": {},
    "signed_up": {"method": frozenset({"phone", "google", "guest_converted"})},
    "consent_accepted": {},
    "onboarding_step_viewed": {"step": SLUG},
    "onboarding_completed": {},
    "target_exam_set": {},
    "plan_generated": {},
    # study
    "today_opened": {},
    "practice_started": {"kind": SLUG},
    "mock_started": {"kind": SLUG},
    "mock_submitted": {"kind": SLUG},
    "answer_submitted": {"kind": SLUG},
    "ai_message_sent": {"mode": frozenset({"model", "limited"})},
    # Pro
    "trial_started": {},
    "upgrade_prompt_shown": {"reason": SLUG},
    "checkout_started": {"plan": SLUG},
    "payment_succeeded": {"plan": SLUG},
    # account
    "account_deletion_requested": {},
    # OTP health (what the app sees; delivery is in Supabase Auth's own logs)
    "otp_requested": {},
    "otp_verified": {},
    "otp_failed": {"reason": OTP_FAIL_REASONS},
}

#: The only events the browser may send through POST /api/events: UI-only
#: steps that have no server-side moment. Everything else is recorded by the
#: route that performs the action.
CLIENT_EVENTS: frozenset[str] = frozenset({
    "landing_cta_clicked", "signup_started", "onboarding_step_viewed",
    "upgrade_prompt_shown", "otp_requested", "otp_verified", "otp_failed",
})


def clean_props(event: str, props: Mapping[str, Any] | None) -> dict[str, str]:
    """Validated props for ``event``. Raises ``ValueError`` on anything else."""
    spec = EVENTS.get(event)
    if spec is None:
        raise ValueError(f"unknown event: {event!r}")
    if props is None:
        return {}
    if not isinstance(props, Mapping):
        raise ValueError("props must be an object")
    out: dict[str, str] = {}
    for key, value in props.items():
        if value is None:
            continue
        if not isinstance(key, str) or key.lower() in PII_KEYS or key not in spec:
            raise ValueError(f"prop not allowed for {event}: {key!r}")
        if not isinstance(value, str):
            raise ValueError(f"prop {key!r} must be a string")
        allowed = spec[key]
        if allowed is SLUG:
            if not _SLUG_RE.fullmatch(value):
                raise ValueError(f"prop {key!r} must be a short identifier")
        elif value not in allowed:
            raise ValueError(f"prop {key!r} has a value that is not allowed")
        out[key] = value
    return out


def slug(value: Any, default: str = "other") -> str:
    """A server-side label squeezed into the SLUG shape (never raises)."""
    text = re.sub(r"[^a-z0-9_\-]+", "_", str(value or "").strip().lower()).strip("_")[:40]
    return text if text and _SLUG_RE.fullmatch(text) else default


def record(sb: Any, user_id: Any, event: str, props: Mapping[str, Any] | None = None) -> bool:
    """Store one event. Returns whether it was stored. Never raises."""
    try:
        row = {
            "user_id": str(user_id) if user_id else None,
            "event": event,
            "props": clean_props(event, props),
        }
        if sb is None:
            return False
        sb.table(TABLE).insert(row).execute()
        return True
    except Exception as exc:  # noqa: BLE001 — analytics never fails the caller
        logger.warning("product event dropped: event=%s error=%s", event, type(exc).__name__)
        return False


_IST = timezone(timedelta(hours=5, minutes=30))
_daily_lock = threading.Lock()
_daily_seen: set[tuple[str, str, str]] = set()
_DAILY_MAX = 100_000


def reset_daily() -> None:
    with _daily_lock:
        _daily_seen.clear()


def record_daily(sb: Any, user_id: Any, event: str, props: Mapping[str, Any] | None = None) -> bool:
    """``record`` at most once per user per India day (per process).

    For events on hot read paths (the Today page loads many times a day): one
    row a day is all the metrics need, and the rest never touch the database.
    """
    if not user_id:
        return False
    key = (datetime.now(_IST).date().isoformat(), str(user_id), event)
    with _daily_lock:
        if key in _daily_seen:
            return False
        if len(_daily_seen) >= _DAILY_MAX:
            _daily_seen.clear()
        _daily_seen.add(key)
    return record(sb, user_id, event, props)
