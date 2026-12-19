"""LEGAL-1 — Terms / Privacy Policy consent on ``public.profiles``.

Two nullable columns (migration 349): ``consented_at`` (stamped by the server,
never taken from the client) and ``consent_version`` (the frontend's
``LEGAL_VERSION``, an ISO date such as ``2026-12-19``).

Writes go through FastAPI on the service role only (SEC-FIX-1). Until the
operator applies migration 349 the columns do not exist: reads then report
``available: False`` so the frontend never nags for a consent it cannot
record, and writes answer 503 ``consent_unavailable``.
"""
from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException

logger = logging.getLogger("career_copilot.profile.consent")

CONSENT_VERSION_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def read_consent(sb, user_id: str) -> dict[str, Any]:
    """Return ``{"available", "version", "consented_at"}`` for a profile."""
    try:
        rows = (
            sb.table("profiles")
            .select("consented_at, consent_version")
            .eq("id", user_id)
            .limit(1)
            .execute()
            .data
            or []
        )
    except Exception:  # noqa: BLE001 — column missing before migration 349, or DB down
        logger.warning("consent.read.unavailable user_id=%s", user_id)
        return {"available": False, "version": None, "consented_at": None}
    row = rows[0] if rows else {}
    return {
        "available": True,
        "version": row.get("consent_version"),
        "consented_at": row.get("consented_at"),
    }


def record_consent(sb, user_id: str, version: str) -> dict[str, Any]:
    """Stamp consent for ``user_id`` at ``version``; server time is authoritative."""
    if not isinstance(version, str) or not CONSENT_VERSION_RE.match(version):
        raise HTTPException(status_code=422, detail={"code": "invalid_consent_version"})
    consented_at = datetime.now(timezone.utc).isoformat()
    try:
        sb.table("profiles").update(
            {"consented_at": consented_at, "consent_version": version}
        ).eq("id", user_id).execute()
    except Exception as exc:  # noqa: BLE001
        logger.warning("consent.write.unavailable user_id=%s err=%s", user_id, exc)
        raise HTTPException(
            status_code=503,
            detail={"code": "consent_unavailable", "message": "Consent could not be recorded yet."},
        ) from exc
    return {"available": True, "version": version, "consented_at": consented_at}
