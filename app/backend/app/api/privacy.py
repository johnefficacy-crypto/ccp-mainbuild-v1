"""PRIV-1 — a learner's own data: download it, delete the account.

    GET  /api/me/export          ZIP of JSON files, streamed; once per 24 hours
    GET  /api/me/delete          deletion status (and whether Pro is active)
    POST /api/me/delete          {"confirm": "DELETE"} — disable now, erase in 7 days
    POST /api/me/delete/cancel   restore the account
    POST /api/me/delete/relock   keep the deletion after signing in to look
    POST /api/account/deletion/reauth   public; opens a 15-minute sign-in window

Every read and write is scoped to the caller's own id and goes through the
service role (SEC-FIX-1). The four ``/me/delete*`` routes are the only ones
the auth gate lets through while a deletion is scheduled.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.core.rate_limit import limit_ip, limit_user
from app.core.auth import get_current_user
from app.db.supabase_client import get_supabase_admin
from app.privacy import deletion, export

router = APIRouter(tags=["privacy"])


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _token(request: Request) -> str | None:
    header = request.headers.get("authorization") or ""
    return header[7:].strip() if header.lower().startswith("bearer ") else None


def _raise(exc: deletion.DeletionError) -> None:
    raise HTTPException(status_code=exc.status, detail={"code": exc.code, "message": exc.message})


class DeleteRequest(BaseModel):
    confirm: str = Field(default="", max_length=32)


class ReauthRequest(BaseModel):
    phone: str | None = Field(default=None, max_length=32)
    email: str | None = Field(default=None, max_length=320)


@router.get("/me/export")
def export_my_data(user: dict[str, Any] = Depends(get_current_user)) -> StreamingResponse:
    if user.get("is_anonymous"):
        raise HTTPException(status_code=403, detail={"code": "anonymous_account", "message": "Sign in to download your data."})
    sb = get_supabase_admin()
    now = _now()
    try:
        export.check_rate_limit(sb, user["id"], now)
    except export.ExportTooSoon as exc:
        raise HTTPException(
            status_code=429,
            detail={
                "code": "export_rate_limited",
                "message": "You can download your data once every 24 hours.",
                "next_allowed_at": exc.next_allowed_at.isoformat(),
            },
            headers={"Retry-After": str(exc.retry_after_seconds)},
        )
    spool = export.build_archive(sb, user, now)
    export.mark_exported(sb, user["id"], now)
    filename = f"career-copilot-data-{now.strftime('%Y-%m-%d')}.zip"
    return StreamingResponse(
        export.stream(spool),
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


@router.get("/me/delete")
def deletion_status(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return deletion.status(get_supabase_admin(), user)


@router.post("/me/delete", dependencies=[Depends(limit_user("account.write"))])
def request_deletion(
    body: DeleteRequest, request: Request, user: dict[str, Any] = Depends(get_current_user)
) -> dict[str, Any]:
    try:
        return deletion.request_deletion(get_supabase_admin(), user, _token(request), body.confirm, _now())
    except deletion.DeletionError as exc:
        _raise(exc)


@router.post("/me/delete/cancel", dependencies=[Depends(limit_user("account.write"))])
def cancel_deletion(request: Request, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    try:
        return deletion.cancel_deletion(get_supabase_admin(), user, _token(request), _now())
    except deletion.DeletionError as exc:
        _raise(exc)


@router.post("/me/delete/relock", dependencies=[Depends(limit_user("account.write"))])
def keep_deletion(request: Request, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    try:
        deletion.relock(get_supabase_admin(), user, _token(request))
    except deletion.DeletionError as exc:
        _raise(exc)
    return {"ok": True}


@router.post("/account/deletion/reauth", dependencies=[Depends(limit_ip("public.write"))])
def open_reauth_window(body: ReauthRequest) -> dict[str, Any]:
    """Public. Always answers the same, so it can't be used to learn whether a
    phone number or email has an account, or a pending deletion."""
    try:
        deletion.open_reauth_window(get_supabase_admin(), body.phone, body.email, _now())
    except Exception:  # noqa: BLE001
        pass
    return {"ok": True}
