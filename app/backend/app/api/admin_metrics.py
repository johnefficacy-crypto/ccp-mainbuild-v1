"""ANALYTICS-1 — admin "Product metrics": funnel, daily counts, retention.

Admin only. Each answer is computed by one SQL function (migration 359) on the
service role and cached for ten minutes (``app.analytics.metrics``).
"""
from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from app.analytics import metrics
from app.core.auth import require_admin
from app.db.supabase_client import get_supabase_admin

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin/metrics", tags=["admin-metrics"])


def _run(name: str, load) -> dict[str, Any]:
    try:
        return load(get_supabase_admin())
    except Exception:  # noqa: BLE001
        logger.exception("product metrics %s failed", name)
        raise HTTPException(status_code=503, detail={"code": "metrics_unavailable"}) from None


@router.get("/funnel")
def get_funnel(days: int = Query(7), user: dict = Depends(require_admin)) -> dict[str, Any]:
    if days not in (7, 30):
        raise HTTPException(status_code=422, detail={"code": "days_must_be_7_or_30"})
    return _run("funnel", lambda sb: metrics.funnel(sb, days))


@router.get("/daily")
def get_daily(days: int = Query(30, ge=1, le=90), user: dict = Depends(require_admin)) -> dict[str, Any]:
    return _run("daily", lambda sb: metrics.daily(sb, days))


@router.get("/retention")
def get_retention(weeks: int = Query(8, ge=1, le=26), user: dict = Depends(require_admin)) -> dict[str, Any]:
    return _run("retention", lambda sb: metrics.retention(sb, weeks))
