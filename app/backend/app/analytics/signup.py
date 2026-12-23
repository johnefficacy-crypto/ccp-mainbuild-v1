"""ANALYTICS-1 — ``signed_up`` (and the guest marker it depends on).

Sign-up happens inside Supabase Auth; the first thing the backend sees is the
``GET /api/auth/me`` the app makes after every sign-in. ``note_session`` is
called there and works out, once per account, whether this is a new account:

* a guest session            -> ``guest_started`` (once)
* a permanent account with no ``signed_up`` yet:
    - it has a ``guest_started``            -> ``signed_up`` method=guest_converted
      (linking an identity keeps the same user id, so nothing else marks it)
    - its profile was created just now, or within the last day by another
      route that got there first             -> ``signed_up`` method=phone|google
    - otherwise it is an account older than this feature: nothing is recorded,
      so the day this ships does not look like a sign-up spike.

The check costs one indexed read per account per process (a bounded set
remembers who was checked). It never raises.
"""
from __future__ import annotations

import logging
import threading
from datetime import UTC, datetime, timedelta
from typing import Any

from app.analytics.events import TABLE, record

logger = logging.getLogger(__name__)

_MAX_SEEN = 50_000
_seen: set[str] = set()
_lock = threading.Lock()
_NEW_PROFILE_WINDOW = timedelta(days=1)


def reset() -> None:
    with _lock:
        _seen.clear()


def _first_time(key: str) -> bool:
    with _lock:
        if key in _seen:
            return False
        if len(_seen) >= _MAX_SEEN:
            _seen.clear()
        _seen.add(key)
        return True


def signup_method(user: dict) -> str:
    """phone | google, from the token's provider; phone number as a fallback."""
    claims = user.get("claims") or {}
    provider = str(((claims.get("app_metadata") or {}).get("provider")) or "").lower()
    if provider in {"phone", "sms"}:
        return "phone"
    if provider == "google":
        return "google"
    return "phone" if user.get("phone") else "google"


def _is_recent(created_at: Any, now: datetime) -> bool:
    try:
        at = datetime.fromisoformat(str(created_at).replace("Z", "+00:00"))
        if at.tzinfo is None:
            at = at.replace(tzinfo=UTC)
        return now - at <= _NEW_PROFILE_WINDOW
    except (TypeError, ValueError):
        return False


def note_session(sb: Any, user: dict, *, profile_created: bool, profile_created_at: Any = None,
                 now: datetime | None = None) -> str | None:
    """Record ``guest_started`` or ``signed_up`` if due. Returns the event recorded."""
    try:
        user_id = str(user.get("id") or "")
        if not user_id or sb is None:
            return None
        guest = bool(user.get("is_anonymous"))
        if not _first_time(("g:" if guest else "p:") + user_id):
            return None
        rows = (
            sb.table(TABLE).select("event").eq("user_id", user_id)
            .in_("event", ["signed_up", "guest_started"]).limit(10).execute().data
            or []
        )
        have = {r.get("event") for r in rows}
        if guest:
            if "guest_started" in have:
                return None
            record(sb, user_id, "guest_started")
            return "guest_started"
        if "signed_up" in have:
            return None
        if "guest_started" in have:
            method = "guest_converted"
        elif profile_created or _is_recent(profile_created_at, now or datetime.now(UTC)):
            method = signup_method(user)
        else:
            return None
        record(sb, user_id, "signed_up", {"method": method})
        return "signed_up"
    except Exception as exc:  # noqa: BLE001 — analytics never fails sign-in
        logger.warning("signup analytics skipped: %s", type(exc).__name__)
        return None
