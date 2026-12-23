"""Notification dispatcher — render + send unread alerts.

Channel adapters:
    * **in_app**   — already in ``notification_alerts``; nothing to do.
    * **email**    — sends via Resend if ``RESEND_API_KEY`` is set,
                     otherwise logs the rendered body. Marks
                     ``notification_alerts.email_sent=true`` once delivered.
                     Every email carries an unsubscribe footer and the
                     List-Unsubscribe / List-Unsubscribe-Post headers
                     (EMAIL-1); with no unsubscribe link available it is
                     not sent at all.
    * **whatsapp** — Phase-3 placeholder (logs only).

The dispatcher is **idempotent**: it only picks up rows where
``email_sent=false`` AND the alert type passes the user's preference
filters AND the kill switch is off.
"""
from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from typing import Any

import httpx
from supabase import Client

from app.common.pagination import in_chunks
from app.notifications import delivery_window, unsubscribe


def _looks_like_missing_hold_column(exc: Exception) -> bool:
    text = str(exc)
    return ("email_hold_until" in text or "email_status" in text) and (
        "does not exist" in text
        or "PGRST204" in text
        or "schema cache" in text
        or "42703" in text
    )


def _looks_like_missing_email_sent(exc: Exception) -> bool:
    text = str(exc)
    return "email_sent" in text and (
        "does not exist" in text
        or "PGRST204" in text
        or "schema cache" in text
        or "42703" in text
    )

logger = logging.getLogger("career_copilot.notifications.dispatcher")


# Tracks last observed kill-switch state so we can emit a single INFO on
# the active↔paused transition instead of one per dispatch tick. Lives
# at module scope by design — the scheduler reuses the same process.
_LAST_KILL_STATE: bool | None = None


# ─── Kill switch ────────────────────────────────────────────────────────────


def kill_switch_enabled(supabase: Client) -> bool:
    try:
        rows = (
            supabase.table("admin_settings")
            .select("value")
            .eq("key", "notifications_paused")
            .limit(1)
            .execute()
            .data
            or []
        )
        if not rows:
            return False
        return str(rows[0].get("value")).lower() == "true"
    except Exception as exc:  # noqa: BLE001
        logger.warning("kill_switch_enabled lookup failed: %s", exc)
        return False  # fail-open — better to send than to block forever


def set_kill_switch(supabase: Client, *, paused: bool, actor_id: str | None) -> None:
    """Idempotent upsert of the global notifications_paused flag."""
    payload = {
        "key": "notifications_paused",
        "value": "true" if paused else "false",
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    if actor_id:
        payload["updated_by"] = actor_id
    supabase.table("admin_settings").upsert(payload, on_conflict="key").execute()


# ─── Preference filters ─────────────────────────────────────────────────────


_PRIORITY_RANK: dict[str, int] = {"low": 1, "normal": 2, "medium": 2, "high": 3, "critical": 4}


def _allowed_for_user(prefs: dict[str, Any] | None, channel: str, alert: dict[str, Any]) -> bool:
    p = prefs or {}
    if channel == "email":
        # NOTIF-FIX-1: one rule for email, shared with the dispatcher loop.
        return delivery_window.email_skip_reason(prefs, alert) is None
    if channel == "in_app":
        if not p.get("in_app_enabled", True):
            return False
        floor = _PRIORITY_RANK.get(p.get("min_priority_in_app") or "low", 1)
    else:
        return False

    # alert.priority is a smallint where higher = more urgent (1..4 used in repo)
    return int(alert.get("priority") or 1) >= floor and (
        alert.get("alert_type") not in (p.get("event_types_muted") or [])
    )


# ─── Template rendering ─────────────────────────────────────────────────────


_SUBJECTS: dict[str, str] = {
    "new_match":      "🎯 New recruitment matches your profile — {recruitment_name}",
    "deadline_3day":  "⏰ Apply window closes in 3 days — {recruitment_name}",
    "deadline_1day":  "🚨 Last day to apply — {recruitment_name}",
    "result_declared": "📣 Result declared — {recruitment_name}",
    "default":        "Career Copilot — {recruitment_name}",
}

_BODIES: dict[str, str] = {
    "new_match": (
        "Hi,\n\n"
        "{recruitment_name} matches your eligibility profile.\n"
        "Apply window: {apply_start} → {apply_end}.\n\n"
        "Open in Career Copilot: {url}\n"
        "— The Career Copilot eligibility engine"
    ),
    "deadline_3day": (
        "Hi,\n\n"
        "Just 3 days left to apply for {recruitment_name}.\n"
        "Closes: {apply_end}.\n\n"
        "Open in Career Copilot: {url}\n"
        "— Career Copilot"
    ),
    "deadline_1day": (
        "Hi,\n\n"
        "Today is the last day to apply for {recruitment_name}.\n"
        "Closes: {apply_end}.\n\n"
        "Apply: {url}\n"
        "— Career Copilot"
    ),
    "default": (
        "Hi,\n\n{recruitment_name} — {alert_type}.\n\n"
        "Open in Career Copilot: {url}"
    ),
}


def _email_context(alert: dict[str, Any]) -> dict[str, Any]:
    rec = alert.get("recruitment") or {}
    org = (rec.get("organization") or {}) if isinstance(rec, dict) else {}
    rec_name = rec.get("name") or "your tracked recruitment"
    org_name = org.get("name") or ""
    if org_name and org_name not in rec_name:
        rec_name = f"{rec_name} · {org_name}"

    ctx = {
        "recruitment_name": rec_name,
        "alert_type": alert.get("alert_type"),
        "apply_start": (rec.get("apply_start_date") if isinstance(rec, dict) else None) or "—",
        "apply_end": (rec.get("apply_end_date") if isinstance(rec, dict) else None) or "—",
        "url": f"{os.environ.get('PUBLIC_APP_URL', '').rstrip('/')}/app/eligibility/recruitments/{alert.get('recruitment_id')}",
    }
    return ctx


def _render_email(alert: dict[str, Any]) -> tuple[str, str]:
    ctx = _email_context(alert)
    alert_type = alert.get("alert_type") or "default"
    subject = _SUBJECTS.get(alert_type, _SUBJECTS["default"]).format(**ctx)
    body = _BODIES.get(alert_type, _BODIES["default"]).format(**ctx)
    return subject, body


def _render_digest(alerts: list[dict[str, Any]], mode: str) -> tuple[str, str]:
    """One email for a learner's held alerts (NOTIF-QUIET-1)."""
    n = len(alerts)
    period = "week" if mode == "weekly" else "day"
    subject = f"Career Copilot — {n} update{'s' if n != 1 else ''} from the last {period}"
    lines = ["Hi,", "", f"Here is your {'weekly' if mode == 'weekly' else 'daily'} summary.", ""]
    for alert in alerts:
        item_subject, _body = _render_email(alert)
        lines.append(f"• {item_subject}")
        lines.append(f"  {_email_context(alert)['url']}")
    lines += ["", "— Career Copilot"]
    return subject, "\n".join(lines)


# ─── Channel adapters ───────────────────────────────────────────────────────


_RESEND_ENDPOINT = "https://api.resend.com/emails"


def _send_email(
    *, to: str, subject: str, body: str, headers: dict[str, str] | None = None
) -> dict[str, Any]:
    """Send via Resend if configured, otherwise log and return a mock id.

    ``headers`` are extra MIME headers (Resend's ``headers`` field). Notification
    emails pass the List-Unsubscribe pair; a transactional email passes none.
    """
    api_key = os.environ.get("RESEND_API_KEY", "").strip()
    from_addr = (
        os.environ.get("RESEND_FROM_EMAIL")
        or os.environ.get("RESEND_FROM")
        or "Career Copilot <onboarding@resend.dev>"
    )

    if not api_key:
        logger.info("[email:LOG-ONLY] to=%s subject=%s body=%r", to, subject, body[:200])
        return {"ok": True, "id": "logged-only", "channel": "email", "delivered": False}

    payload: dict[str, Any] = {"from": from_addr, "to": [to], "subject": subject, "text": body}
    if headers:
        payload["headers"] = dict(headers)
    try:
        resp = httpx.post(
            _RESEND_ENDPOINT,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json=payload,
            timeout=10.0,
        )
        resp.raise_for_status()
        data = resp.json()
        return {"ok": True, "id": data.get("id"), "channel": "email", "delivered": True}
    except Exception as exc:  # noqa: BLE001
        logger.warning("[email:RESEND] failed to %s: %s", to, exc)
        return {"ok": False, "channel": "email", "error": str(exc)}


# ─── Dispatcher entrypoint ──────────────────────────────────────────────────


_ALERT_COLUMNS = (
    "id, user_id, recruitment_id, alert_type, is_read, priority, email_sent, sent_at, "
    "recruitment:recruitments ( name, apply_start_date, apply_end_date, "
    "organization:organizations ( name ) )"
)

# NOTIF-FIX-1 (D7): email_status values. The first three are still open; the
# dispatcher reads only those, so a sent, skipped or expired alert is never
# picked up again.
STATUS_PENDING = "pending"
STATUS_HELD = "held"
STATUS_DIGEST = "digest"
STATUS_SENT = "sent"
STATUS_SKIPPED = "skipped"
STATUS_EXPIRED = "expired"
OPEN_STATUSES = (STATUS_PENDING, STATUS_HELD, STATUS_DIGEST)

# One WARNING per process while the email provider is not configured.
_WARNED_NO_PROVIDER = False


def _pending_rows(supabase: Client, *, limit: int, now: datetime, with_hold: bool) -> list[dict[str, Any]]:
    """Alerts whose email is still open and not held past now.

    ``with_hold=False`` is the pre-migration-362 read: unsent rows only.
    """
    query = supabase.table("notification_alerts").select(
        _ALERT_COLUMNS + (", email_hold_until, email_status, metadata" if with_hold else "")
    )
    if with_hold:
        query = query.in_("email_status", list(OPEN_STATUSES)).or_(
            f"email_hold_until.is.null,email_hold_until.lte.{delivery_window.iso_z(now)}"
        )
    else:
        query = query.eq("email_sent", False)
    return (
        query.order("priority", desc=True)
        .order("sent_at", desc=False, nullsfirst=False)
        .limit(limit)
        .execute()
        .data
        or []
    )


def _settle(supabase: Client, alert: dict[str, Any], status: str, reason: str, now: datetime) -> None:
    """Close an alert's email without sending it; the reason goes in ``metadata.email``."""
    metadata = dict(alert["metadata"]) if isinstance(alert.get("metadata"), dict) else {}
    metadata["email"] = {"status": status, "reason": reason, "at": delivery_window.iso_z(now)}
    try:
        supabase.table("notification_alerts").update(
            {"email_status": status, "metadata": metadata}
        ).eq("id", alert["id"]).execute()
    except Exception as exc:  # noqa: BLE001
        logger.warning("alert email_status update failed for %s: %s", alert.get("id"), exc)


def dispatch_pending_alerts(
    supabase: Client,
    *,
    limit: int = 100,
) -> dict[str, int]:
    """Pick up unread + email-not-yet-sent alerts and send them.

    Returns ``{checked, in_app, emailed, skipped, failed, killed, held, expired}``.

    NOTIF-FIX-1: only alerts whose ``email_status`` is still open are read. A
    learner's settings can skip the email (``skipped``), and an alert whose
    deadline has passed or that has waited over 72 hours is ``expired``;
    both carry the reason in ``metadata.email`` and are never read again.
    ``email_sent`` / ``email_sent_at`` are set only when an email goes out.

    NOTIF-QUIET-1: an email the learner's quiet hours or digest setting defers
    is *held* (``email_hold_until``) and not re-read until that time; a
    learner's released digest alerts go out together in one email.
    """
    global _LAST_KILL_STATE, _WARNED_NO_PROVIDER
    killed_now = kill_switch_enabled(supabase)
    if killed_now != _LAST_KILL_STATE:
        # State transition — surface once at INFO so operators see the
        # active↔paused flip without scanning DEBUG logs.
        logger.info(
            "notification kill switch transition: paused=%s (was %s)",
            killed_now,
            _LAST_KILL_STATE,
        )
        _LAST_KILL_STATE = killed_now
    if killed_now:
        # Repeat skips are routine while paused; keep them at DEBUG so a
        # 5-minute idle window doesn't print ~30 INFO lines.
        logger.debug("notification dispatch skipped: kill_reason=notifications_paused")
        return {"checked": 0, "in_app": 0, "emailed": 0, "skipped": 0, "failed": 0, "killed": 1, "held": 0, "expired": 0}

    now = datetime.now(timezone.utc)
    hold_supported = True
    try:
        try:
            rows = _pending_rows(supabase, limit=limit, now=now, with_hold=True)
        except Exception as exc:  # noqa: BLE001
            if not _looks_like_missing_hold_column(exc):
                raise
            # Migration 362 not applied yet: behave as before (send at once).
            logger.warning(
                "notification_alerts.email_hold_until / email_status is missing; "
                "quiet hours, digests and expiry are not applied"
            )
            hold_supported = False
            rows = _pending_rows(supabase, limit=limit, now=now, with_hold=False)
    except Exception as exc:  # noqa: BLE001
        if not _looks_like_missing_email_sent(exc):
            raise
        logger.warning("notification email dispatch skipped; notification_alerts.email_sent is missing")
        return {"checked": 0, "in_app": 0, "emailed": 0, "skipped": 0, "failed": 0, "killed": 0, "held": 0, "expired": 0}
    if not rows:
        return {"checked": 0, "in_app": 0, "emailed": 0, "skipped": 0, "failed": 0, "killed": 0, "held": 0, "expired": 0}

    user_ids = list({a["user_id"] for a in rows if a.get("user_id")})

    prefs_map: dict[str, dict[str, Any]] = {}
    if user_ids:
        try:
            for p in (
                in_chunks(user_ids, lambda batch: (
                    supabase.table("notification_preferences")
                    .select("*")
                    .in_("user_id", batch)
                    .execute()
                    .data
                ))
                or []
            ):
                prefs_map[p["user_id"]] = p
        except Exception as exc:  # noqa: BLE001
            # Without the settings we cannot tell who opted out or who is in
            # quiet hours, so no email goes out on this run.
            logger.warning("prefs lookup failed; no email sent this run: %s", exc)
            return {"checked": len(rows), "in_app": 0, "emailed": 0, "skipped": len(rows),
                    "failed": 0, "killed": 0, "held": 0, "expired": 0}

    # Resolve user emails via the auth admin API (one call per user).
    emails_map: dict[str, str | None] = {}
    for uid in user_ids:
        try:
            user_resp = supabase.auth.admin.get_user_by_id(uid)
            user_obj = getattr(user_resp, "user", None) or user_resp
            emails_map[uid] = getattr(user_obj, "email", None) if user_obj else None
        except Exception as exc:  # noqa: BLE001
            logger.warning("auth admin lookup failed for %s: %s", uid, exc)
            emails_map[uid] = None

    in_app = emailed = skipped = failed = held = expired = 0
    # With no provider key nothing can go out, so nothing is marked sent: the
    # alert stays open and expires on its own if the key stays unset.
    provider_ready = bool(os.environ.get("RESEND_API_KEY", "").strip())
    if provider_ready:
        _WARNED_NO_PROVIDER = False
    warned_no_unsub = False
    digests: dict[str, list[dict[str, Any]]] = {}

    def _mark_sent(alert_ids: list[str]) -> None:
        patch: dict[str, Any] = {"email_sent": True, "email_sent_at": delivery_window.iso_z(now)}
        if hold_supported:
            patch["email_status"] = STATUS_SENT
        for alert_id in alert_ids:
            try:
                supabase.table("notification_alerts").update(patch).eq("id", alert_id).execute()
            except Exception as exc:  # noqa: BLE001
                logger.warning("mark email_sent failed: %s", exc)

    def _no_provider(count: int) -> None:
        nonlocal skipped
        global _WARNED_NO_PROVIDER
        if not _WARNED_NO_PROVIDER:
            logger.warning("notification email not sent: RESEND_API_KEY is not set")
            _WARNED_NO_PROVIDER = True
        skipped += count

    for alert in rows:
        uid = alert["user_id"]
        prefs = prefs_map.get(uid)

        if not _allowed_for_user(prefs, "in_app", alert):
            skipped += 1
        else:
            in_app += 1  # already in DB; we just count it as "delivered to in-app"

        skip_reason = delivery_window.email_skip_reason(prefs, alert)
        if skip_reason:
            if hold_supported:
                # The learner's settings say no email: settled, never re-read.
                _settle(supabase, alert, STATUS_SKIPPED, skip_reason, now)
            else:
                # Before migration 362 the only way to stop re-checking.
                try:
                    supabase.table("notification_alerts").update(
                        {"email_sent": True}
                    ).eq("id", alert["id"]).execute()
                except Exception:
                    pass
            continue

        if hold_supported:
            expiry = delivery_window.expiry_reason(alert, now)
            if expiry:
                _settle(supabase, alert, STATUS_EXPIRED, expiry, now)
                expired += 1
                continue
            action, until = delivery_window.decide(alert, prefs, now)
            if action == "hold":
                try:
                    supabase.table("notification_alerts").update(
                        {
                            "email_status": delivery_window.hold_status(alert, prefs, now),
                            "email_hold_until": delivery_window.iso_z(until),
                        }
                    ).eq("id", alert["id"]).execute()
                    held += 1
                except Exception as exc:  # noqa: BLE001
                    # Not recorded: leave it unsent; the next tick decides again.
                    logger.warning("email hold failed: %s", exc)
                    skipped += 1
                continue
            if action == "digest":
                digests.setdefault(uid, []).append(alert)
                continue

        if not provider_ready:
            _no_provider(1)
            continue
        to = emails_map.get(uid)
        if not to:
            skipped += 1
            continue
        # EMAIL-1: never send a notification email without a working
        # unsubscribe link. The alert stays email_sent=false, so it goes out
        # once EMAIL_UNSUB_SECRET (and the public API URL) are set.
        extras = unsubscribe.notification_email_extras(uid)
        if extras is None:
            if not warned_no_unsub:
                logger.warning(
                    "notification email not sent: no unsubscribe link "
                    "(set EMAIL_UNSUB_SECRET and PUBLIC_API_URL)"
                )
                warned_no_unsub = True
            skipped += 1
            continue
        subject, body = _render_email(alert)
        result = _send_email(
            to=to,
            subject=subject,
            body=f"{body}\n{extras['footer']}",
            headers=extras["headers"],
        )
        if result.get("ok"):
            _mark_sent([alert["id"]])
            emailed += 1
        else:
            failed += 1

    # One digest email per learner for their released digest alerts.
    for uid, alerts in digests.items():
        if not provider_ready:
            _no_provider(len(alerts))
            continue
        to = emails_map.get(uid)
        extras = unsubscribe.notification_email_extras(uid) if to else None
        if not to or extras is None:
            if to and not warned_no_unsub:
                logger.warning(
                    "notification email not sent: no unsubscribe link "
                    "(set EMAIL_UNSUB_SECRET and PUBLIC_API_URL)"
                )
                warned_no_unsub = True
            skipped += len(alerts)
            continue
        mode = delivery_window.digest_mode(prefs_map.get(uid)) or "daily"
        subject, body = _render_digest(alerts, mode)
        result = _send_email(
            to=to,
            subject=subject,
            body=f"{body}\n{extras['footer']}",
            headers=extras["headers"],
        )
        if result.get("ok"):
            _mark_sent([a["id"] for a in alerts])
            emailed += len(alerts)
        else:
            failed += len(alerts)

    return {
        "checked": len(rows),
        "in_app": in_app,
        "emailed": emailed,
        "skipped": skipped,
        "failed": failed,
        "killed": 0,
        "held": held,
        "expired": expired,
    }
