"""LEGAL-1 — Terms / Privacy Policy consent on ``public.profiles``.

Two nullable columns (migration 349): ``consented_at`` (stamped by the server,
never taken from the client) and ``consent_version`` (``LEGAL_VERSION`` below).

The server decides which version can be accepted (LEGAL-1-FIX1): a client may
only record consent to the current ``LEGAL_VERSION``. The frontend constant in
``app/frontend/src/features/legal/version.js`` must equal it — pinned by
``tests/test_legal1_consent.py::test_frontend_and_backend_legal_version_match``.
Migration 349's trigger ``tg_profiles_protect_consent_columns`` keeps direct
(non-service_role) PostgREST updates from writing either column.

Writes go through FastAPI on the service role only (SEC-FIX-1). Until the
operator applies migration 349 the columns do not exist: reads then report
``available: False`` so the frontend never nags for a consent it cannot
record, and writes answer 503 ``consent_unavailable``.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException

logger = logging.getLogger("career_copilot.profile.consent")

# Bump together with LEGAL_VERSION in app/frontend/src/features/legal/version.js
# whenever the Terms or Privacy Policy change; a test fails if they differ.
LEGAL_VERSION = "2026-12-21"


def read_consent(sb, user_id: str) -> dict[str, Any]:
    """Return ``{"available", "version", "consented_at", "current_version"}``."""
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
        return unavailable_consent()
    row = rows[0] if rows else {}
    return {
        "available": True,
        "version": row.get("consent_version"),
        "consented_at": row.get("consented_at"),
        "current_version": LEGAL_VERSION,
    }


def unavailable_consent() -> dict[str, Any]:
    """Consent state when it cannot be read (guest, or migration 349 not applied)."""
    return {
        "available": False,
        "version": None,
        "consented_at": None,
        "current_version": LEGAL_VERSION,
    }


def record_consent(sb, user_id: str, version: str) -> dict[str, Any]:
    """Stamp consent for ``user_id``; only the current ``LEGAL_VERSION`` is accepted.

    Server time is authoritative for ``consented_at``.
    """
    if version != LEGAL_VERSION:
        raise HTTPException(
            status_code=422,
            detail={"code": "consent_version_mismatch", "current": LEGAL_VERSION},
        )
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
    return {
        "available": True,
        "version": version,
        "consented_at": consented_at,
        "current_version": LEGAL_VERSION,
    }
