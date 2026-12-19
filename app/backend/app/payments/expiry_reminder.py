"""PLAN-GATE-1 — "your Pro plan ends soon" in-app reminder.

Run daily at 09:00 IST by the scheduler (``subscriptions:expiry_reminder``).
Each active Pro subscription whose period ends within the next 3 days gets one
``subscription_expiring`` row in ``notification_alerts``. The dedupe key is the
subscription id plus its period end, so a period is reminded at most once and
a renewed period (a new end date) is reminded again in its own time.

Expiry itself needs no job: entitlement is a date check on every read.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from app.payments.entitlement import parse_ts
from app.payments.gate import subscriptions_enabled
from app.payments.plan_limits import IST

logger = logging.getLogger("career_copilot.payments.expiry_reminder")

ALERT_TYPE = "subscription_expiring"
WINDOW = timedelta(days=3)
LINK = "/app/pricing"
TRIAL_TITLE = "Your free trial ends in 3 days"


def send_expiry_reminders(sb: Any, now: datetime | None = None) -> dict[str, Any]:
    if not subscriptions_enabled():
        return {"created": 0, "skipped": 0, "reason": "subscriptions_disabled"}
    now = now or datetime.now(timezone.utc)
    rows = (
        sb.table("user_subscriptions")
        .select("*")
        .eq("status", "active")
        .gt("current_period_end", now.isoformat())
        .lte("current_period_end", (now + WINDOW).isoformat())
        .execute()
        .data
        or []
    )
    created = skipped = 0
    for row in rows:
        end = parse_ts(row.get("current_period_end"))
        # Re-checked here: the window must hold whatever the query layer did.
        if not end or not (now < end <= now + WINDOW) or not row.get("user_id"):
            skipped += 1
            continue
        dedupe_key = f"{row['user_id']}:{ALERT_TYPE}:{row['id']}:{end.date().isoformat()}"
        existing = (
            sb.table("notification_alerts").select("id").eq("dedupe_key", dedupe_key).limit(1).execute().data
            or []
        )
        if existing:
            skipped += 1
            continue
        stamp = now.isoformat()
        ends_on = end.astimezone(IST).strftime('%d %b %Y')
        if row.get("is_trial"):
            # PRO-OFFER-1: the trial row's end never moves, so this fires once.
            title = TRIAL_TITLE
            body = (
                f"Your free Pro trial ends on {ends_on}. Nothing is charged. "
                "Choose a plan to keep Pro; the days left on your trial are kept."
            )
        else:
            title = "Your Pro plan ends soon"
            body = (
                f"Pro ends on {ends_on}. "
                "Renew to keep unlimited practice and mocks; renewing early adds to your remaining days."
            )
        sb.table("notification_alerts").upsert(
            {
                "user_id": row["user_id"],
                "alert_type": ALERT_TYPE,
                "priority": 2,
                "is_read": False,
                "sent_at": stamp,
                "generated_at": stamp,
                "title": title,
                "body": body,
                "source": "subscriptions",
                "source_stage": ALERT_TYPE,
                "dedupe_key": dedupe_key,
                "metadata": {"link": LINK, "period_end": end.isoformat()},
            },
            on_conflict="dedupe_key",
        ).execute()
        created += 1
    return {"created": created, "skipped": skipped}
