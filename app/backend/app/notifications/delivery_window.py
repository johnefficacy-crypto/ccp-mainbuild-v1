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

from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Literal
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
DIGEST_HOUR = 8          # 08:00 IST
WEEKLY_DIGEST_WEEKDAY = 0  # Monday
URGENT_PRIORITY = 4

# NOTIF-FIX-1 (D5): an email nobody can use any more is expired, not sent.
STALE_AFTER_HOURS = 72
# Alert types whose email is about the recruitment's apply window; their
# deadline is the end of the apply-end day (India time).
DEADLINE_ALERT_TYPES = frozenset({"new_match", "deadline_3day", "deadline_1day"})

# NOTIF-FIX-1 (D2): why a learner's settings stop an email.
SKIP_EMAIL_OFF = "email_off"
SKIP_EVENT_MUTED = "event_muted"
SKIP_EMAIL_TYPE_OFF = "email_type_off"
SKIP_BELOW_MIN_PRIORITY = "below_min_priority"
EXPIRE_DEADLINE_PASSED = "deadline_passed"
EXPIRE_STALE = "older_than_72h"

_PRIORITY_RANK: dict[str, int] = {"low": 1, "normal": 2, "medium": 2, "high": 3, "critical": 4}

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


def email_skip_reason(prefs: dict[str, Any] | None, alert: dict[str, Any]) -> str | None:
    """Why the learner's settings stop this alert's email, or None to go on.

    No settings row means email is on (D1). An alert is emailed only if its
    type is in neither ``event_types_muted`` (muted on every channel) nor
    ``email_types_disabled`` (the per-type email switches on the settings
    page). Urgency does not bypass any of this.
    """
    p = prefs or {}
    if not p.get("email_enabled", True):
        return SKIP_EMAIL_OFF
    alert_type = alert.get("alert_type")
    if alert_type in (p.get("event_types_muted") or []):
        return SKIP_EVENT_MUTED
    if alert_type in (p.get("email_types_disabled") or []):
        return SKIP_EMAIL_TYPE_OFF
    floor = _PRIORITY_RANK.get(p.get("min_priority_email") or "normal", 2)
    # alert.priority is a smallint where higher = more urgent (1..4 used in repo)
    if int(alert.get("priority") or 1) < floor:
        return SKIP_BELOW_MIN_PRIORITY
    return None


def alert_deadline(alert: dict[str, Any]) -> datetime | None:
    """When the alert stops being useful, or None when it has no deadline.

    An explicit ``metadata.deadline_at`` wins. Otherwise an apply-window alert
    takes the recruitment's apply-end date, which runs to the end of that day.
    """
    meta = alert.get("metadata") if isinstance(alert.get("metadata"), dict) else {}
    explicit = _parse_ts(meta.get("deadline_at"))
    if explicit:
        return explicit
    if alert.get("alert_type") not in DEADLINE_ALERT_TYPES:
        return None
    rec = alert.get("recruitment")
    raw = rec.get("apply_end_date") if isinstance(rec, dict) else None
    if not raw:
        return None
    try:
        day = date.fromisoformat(str(raw)[:10])
    except ValueError:
        return None
    return datetime.combine(day + timedelta(days=1), time(0), tzinfo=IST)


def expiry_reason(alert: dict[str, Any], now: datetime) -> str | None:
    """Why this alert's email is too late to send (D5), or None.

    Too late means its deadline has passed, or it has waited more than 72
    hours. The wait runs from when the alert was created, or from the end of
    its hold when it was held on purpose: an alert held for Monday's weekly
    digest is not thrown away for being four days old.
    """
    deadline = alert_deadline(alert)
    if deadline is not None and deadline <= now:
        return EXPIRE_DEADLINE_PASSED
    since = [t for t in (_parse_ts(alert.get("sent_at")), _parse_ts(alert.get("email_hold_until"))) if t]
    if since and now - max(since) > timedelta(hours=STALE_AFTER_HOURS):
        return EXPIRE_STALE
    return None


def hold_status(alert: dict[str, Any], prefs: dict[str, Any] | None, now: datetime) -> str:
    """``email_status`` for an alert ``decide`` holds: waiting for its digest
    (``digest``) or for quiet hours to end (``held``)."""
    held_until = _parse_ts(alert.get("email_hold_until"))
    released = held_until is not None and held_until <= now
    return "digest" if (not released and digest_mode(prefs)) else "held"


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
