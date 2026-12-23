"""ANALYTICS-1 — product events are kept 13 months, then deleted."""
from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from app.analytics.events import TABLE

logger = logging.getLogger(__name__)

#: 13 months, counted as 396 days (13 x 30.44, rounded up).
RETENTION_DAYS = 396


def cutoff(now: datetime | None = None) -> datetime:
    return (now or datetime.now(UTC)) - timedelta(days=RETENTION_DAYS)


def purge_old_events(sb: Any, now: datetime | None = None) -> int:
    """Delete events older than the retention period. Returns rows deleted."""
    before = cutoff(now).isoformat()
    res = sb.table(TABLE).delete().lt("created_at", before).execute()
    deleted = len(res.data or [])
    logger.info("product_events purge: deleted=%s before=%s", deleted, before)
    return deleted
