"""NOTIF-QUIET-1 (T-NT-10): when a notification email may go out.

Two learner preferences on ``notification_preferences`` decide it:

* ``quiet_hours_start`` / ``quiet_hours_end`` (hours 0–23, India time). Inside
  the window a non-urgent email is held until the window ends. The window may
  wrap midnight (22 → 7). Start == end, or either unset, means no quiet hours.
* ``digest_preference`` (``off`` | ``daily`` | ``weekly``). With a digest, a
  non-urgent email is held to the next digest time (08:00 IST every day, or
  08:00 IST on Mondays) and then sent together with the others in one email.

An urgent alert (``priority >= URGENT_PRIORITY``: today the last-day-to-apply
reminder) ignores both and goes out at once.

All times are Asia/Kolkata: the product serves Indian aspirants and the
settings page asks for plain hours, so the hours are read as India time.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Literal
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
DIGEST_HOUR = 8          # 08:00 IST
WEEKLY_DIGEST_WEEKDAY = 0  # Monday
URGENT_PRIORITY = 4

Decision = tuple[Literal["send", "hold", "digest"], datetime | None]


def _hour(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        h = int(value)
    except (TypeError, ValueError):
        return None
    return h if 0 <= h <= 23 else None


def quiet_window(prefs: dict[str, Any] | None) -> tuple[int, int] | None:
    p = prefs or {}
    start, end = _hour(p.get("quiet_hours_start")), _hour(p.get("quiet_hours_end"))
    if start is None or end is None or start == end:
        return None
    return start, end


def in_quiet_hours(prefs: dict[str, Any] | None, now: datetime) -> bool:
    window = quiet_window(prefs)
    if not window:
        return False
    start, end = window
    h = now.astimezone(IST).hour
    if start < end:
        return start <= h < end
    return h >= start or h < end  # wraps midnight


def _next_at_hour(now: datetime, hour: int) -> datetime:
    local = now.astimezone(IST)
    candidate = local.replace(hour=hour, minute=0, second=0, microsecond=0)
    if candidate <= local:
        candidate += timedelta(days=1)
    return candidate.astimezone(timezone.utc)


def quiet_ends_at(prefs: dict[str, Any] | None, now: datetime) -> datetime:
    """The next time the quiet window ends (call only inside the window)."""
    window = quiet_window(prefs)
    assert window, "quiet_ends_at needs quiet hours"
    return _next_at_hour(now, window[1])


def digest_mode(prefs: dict[str, Any] | None) -> str | None:
    mode = str((prefs or {}).get("digest_preference") or "off").lower()
    return mode if mode in ("daily", "weekly") else None


def next_digest_at(mode: str, now: datetime) -> datetime:
    """The next digest time strictly after ``now`` (UTC)."""
    slot = _next_at_hour(now, DIGEST_HOUR)
    if mode == "weekly":
        while slot.astimezone(IST).weekday() != WEEKLY_DIGEST_WEEKDAY:
            slot += timedelta(days=1)
    return slot


def _parse_ts(value: Any) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def is_urgent(alert: dict[str, Any]) -> bool:
    try:
        return int(alert.get("priority") or 0) >= URGENT_PRIORITY
    except (TypeError, ValueError):
        return False


def decide(alert: dict[str, Any], prefs: dict[str, Any] | None, now: datetime) -> Decision:
    """What to do with an alert whose email the learner wants.

    ``("send", None)``    send it on its own now;
    ``("hold", until)``   set ``email_hold_until = until`` and leave it unsent;
    ``("digest", None)``  send it now, inside this learner's digest email.
    """
    if is_urgent(alert):
        return "send", None

    held_until = _parse_ts(alert.get("email_hold_until"))
    released = held_until is not None and held_until <= now
    mode = digest_mode(prefs)

    if not released and mode:
        # A fresh alert waits for the next digest.
        return "hold", next_digest_at(mode, now)
    if in_quiet_hours(prefs, now):
        return "hold", quiet_ends_at(prefs, now)
    if mode:
        return "digest", None
    return "send", None


def iso_z(ts: datetime) -> str:
    """UTC timestamp without a '+' (safe inside a PostgREST filter value)."""
    return ts.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
