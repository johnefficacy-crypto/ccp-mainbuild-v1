"""CYC-1 — admin bulk import of exam cycles (dry-run / commit).

POST /api/admin/exam-intelligence-cms/exam-cycles/bulk-import
     ?mode=dry_run|commit&reviewer=<name>[&author_id=<admin uuid>]
     Content-Type: text/csv   (raw CSV bytes, like the PYQ bulk preflight)

Auth: the caller needs BOTH ``exam_intelligence.cms`` (the permission the CMS
cycle create/edit endpoints require) and ``exam_intelligence.review`` (the
permission the CMS cycle review endpoint requires), because a commit both
writes cycle fields and promotes them through ``review_exam_cycle()``.
``super_admin`` bypasses both, as everywhere else.

All logic lives in ``app.exam_intelligence.cycle_bulk_import``.
"""
from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.api.admin_exam_intel_cms import PERM_CMS, PERM_REVIEW, _flag_enabled
from app.core.auth import require_permission
from app.db.supabase_client import get_supabase_admin
from app.exam_intelligence import cycle_bulk_import as svc

router = APIRouter(prefix="/admin/exam-intelligence-cms", tags=["admin-exam-intelligence-cms"])

_ADMIN_ROLES = ("admin", "super_admin")


def _author_is_admin(supabase: Any, author_id: str) -> bool:
    """True when ``author_id`` is a real admin account (auth app metadata)."""
    try:
        resp = supabase.auth.admin.get_user_by_id(author_id)
    except Exception:  # noqa: BLE001
        return False
    user_obj = getattr(resp, "user", None) or resp
    app_meta = getattr(user_obj, "app_metadata", None) or {}
    return isinstance(app_meta, dict) and app_meta.get("role") in _ADMIN_ROLES


@router.post("/exam-cycles/bulk-import")
async def bulk_import_exam_cycles(
    request: Request,
    mode: Literal["dry_run", "commit"] = Query(...),
    reviewer: str = Query(..., min_length=1, max_length=svc.MAX_REVIEWER_LEN,
                          description="Who reviewed the CSV; recorded in every review reason."),
    author_id: str | None = Query(
        default=None,
        description="Admin who prepared the CSV. Stamped as created_by on created "
                    "cycles and on cycles with no author; must differ from the caller.",
    ),
    admin: dict = Depends(require_permission(PERM_CMS)),
    _reviewer: dict = Depends(require_permission(PERM_REVIEW)),
    __: None = Depends(_flag_enabled),
) -> dict[str, Any]:
    body = await request.body()
    if not body:
        raise HTTPException(status_code=422, detail="request body is empty")

    supabase = get_supabase_admin()
    if author_id and not _author_is_admin(supabase, author_id):
        raise HTTPException(status_code=422, detail="author_id does not resolve to an admin account")

    try:
        plan = svc.build_plan(supabase, admin, body, reviewer=reviewer, author_id=author_id)
    except svc.CycleImportError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if mode == "dry_run":
        return svc.public_report(plan, mode="dry_run", committed=False)

    if not plan["ok"]:
        # Commit refuses if ANY row fails; the body is the same per-row report.
        raise HTTPException(
            status_code=422,
            detail={
                "message": "commit refused: the file has rows with errors; nothing was written",
                "report": svc.public_report(plan, mode="commit", committed=False),
            },
        )
    try:
        return svc.apply_plan(supabase, admin, plan)
    except svc.CycleImportApplyError as exc:
        raise HTTPException(
            status_code=500,
            detail={
                "message": str(exc),
                "rolled_back": exc.rolled_back,
                "rollback_errors": exc.rollback_errors,
            },
        ) from exc
