"""ANALYTICS-1 — POST /api/events: the browser's only way to record an event.

For UI-only steps that have no server-side moment (a landing button, an
onboarding step coming into view, an upgrade prompt, the OTP calls the app
makes straight to Supabase Auth). Everything else is recorded by the route
that performs the action, and is refused here so the browser cannot forge it.

Works signed out (a sign-up start has no account yet). Always answers 204 for
an accepted name, whether or not the row was stored.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from app.analytics.events import CLIENT_EVENTS, clean_props, record
from app.core import rate_limit
from app.core.auth import get_optional_user
from app.db.supabase_client import get_supabase_admin

router = APIRouter(prefix="/events", tags=["events"])

RATE_ROUTE = "events.track"
rate_limit.configure(RATE_ROUTE, per_minute=60)


class EventBody(BaseModel):
    event: str = Field(min_length=2, max_length=48)
    props: dict[str, Any] | None = None


def _caller_key(request: Request, user: dict | None) -> str:
    if user and user.get("id"):
        return f"u:{user['id']}"
    forwarded = (request.headers.get("x-forwarded-for") or "").split(",")[0].strip()
    return "ip:" + (forwarded or (request.client.host if request.client else "") or "unknown")[:64]


@router.post("", status_code=204)
def track(body: EventBody, request: Request, user: dict | None = Depends(get_optional_user)) -> Response:
    rate_limit.enforce(_caller_key(request, user), RATE_ROUTE)
    if body.event not in CLIENT_EVENTS:
        raise HTTPException(status_code=422, detail={"code": "event_not_allowed"})
    try:
        props = clean_props(body.event, body.props)
    except ValueError:
        raise HTTPException(status_code=422, detail={"code": "props_not_allowed"}) from None
    try:
        sb = get_supabase_admin()
    except Exception:  # noqa: BLE001 — no database, no event; still a 204
        sb = None
    record(sb, (user or {}).get("id"), body.event, props)
    return Response(status_code=204)
