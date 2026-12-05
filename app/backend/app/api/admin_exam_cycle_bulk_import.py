"""CYC-1 / CYC-2 — admin bulk import of exam cycles and their phase dates:
commit by one admin, verify by another.

POST /api/admin/exam-intelligence-cms/exam-cycles/bulk-import
     ?mode=dry_run|commit|verify_dry_run|verify&reviewer=<name>[&single_operator=true]
     Content-Type: text/csv   (raw CSV bytes, like the PYQ bulk preflight)

CSV grain: one row per (cycle, phase); the cycle's exam_start / exam_end are
derived from the phase rows (CYC-2).

* ``dry_run`` / ``commit`` — create/update cycles and their phases; cycles land
  ``reviewed`` at most.
* ``verify_dry_run`` / ``verify`` — a second admin posts the same CSV and
  promotes ``reviewed -> verified`` as themselves; stored cycle values and phase
  dates must equal the file.
* ``single_operator=true`` (verify modes only, CYC-SINGLE-1) — the author may
  verify their own cycles when ELIG_SINGLE_OPERATOR_REVIEW is on (else 403) and
  each stored source_url is an https URL on the official-domain allowlist. The
  dry-run reports, per cycle, whether it qualifies and why not.

Auth: every mode requires BOTH ``exam_intelligence.cms`` and
``exam_intelligence.review`` (``super_admin`` bypasses). Commit needs both
because it writes fields and calls ``review_exam_cycle()``. Verify only calls
the RPC, but the route keeps both: the trust-guard allowlist for the service
module is pinned on this route carrying both permissions
(tests/exam_intelligence/test_registry_actions.py).

There is no ``author_id``: authorship is always the calling admin. A request
that still sends it is rejected rather than silently reinterpreted.

All logic lives in ``app.exam_intelligence.cycle_bulk_import``.
"""
from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.api.admin_exam_intel_cms import PERM_CMS, PERM_REVIEW, _flag_enabled
from app.core.auth import require_permission
from app.core.config import get_settings
from app.db.supabase_client import get_supabase_admin
from app.exam_intelligence import cycle_bulk_import as svc

router = APIRouter(prefix="/admin/exam-intelligence-cms", tags=["admin-exam-intelligence-cms"])


@router.post("/exam-cycles/bulk-import")
async def bulk_import_exam_cycles(
    request: Request,
    mode: Literal["dry_run", "commit", "verify_dry_run", "verify"] = Query(...),
    reviewer: str = Query(..., min_length=1, max_length=svc.MAX_REVIEWER_LEN,
                          description="Who reviewed the CSV; recorded in every review reason."),
    single_operator: bool = Query(
        False, description="verify modes only: one operator verifies their own cycles "
                           "(needs ELIG_SINGLE_OPERATOR_REVIEW and an official https source_url)"),
    admin: dict = Depends(require_permission(PERM_CMS)),
    _reviewer: dict = Depends(require_permission(PERM_REVIEW)),
    __: None = Depends(_flag_enabled),
) -> dict[str, Any]:
    if "author_id" in request.query_params:
        raise HTTPException(
            status_code=422,
            detail="author_id is not supported: authorship is the calling admin; "
                   "a second admin verifies with mode=verify",
        )
    body = await request.body()
    if not body:
        raise HTTPException(status_code=422, detail="request body is empty")

    phase = "verify" if mode.startswith("verify") else "commit"
    if single_operator:
        if phase != "verify":
            raise HTTPException(status_code=422,
                                detail="single_operator applies to verify and verify_dry_run only")
        if not get_settings().ELIG_SINGLE_OPERATOR_REVIEW:
            raise HTTPException(status_code=403, detail={
                "code": "SINGLE_OPERATOR_REVIEW_DISABLED",
                "message": "single-operator review is off (ELIG_SINGLE_OPERATOR_REVIEW)",
            })
    supabase = get_supabase_admin()
    try:
        plan = svc.build_plan(supabase, admin, body, reviewer=reviewer, mode=phase,
                              single_operator=single_operator)
    except svc.CycleImportError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if mode in ("dry_run", "verify_dry_run"):
        return svc.public_report(plan, mode=mode, committed=False)

    if not plan["ok"]:
        # Refuses if ANY row fails; the body is the same per-row report.
        raise HTTPException(
            status_code=422,
            detail={
                "message": f"{mode} refused: the file has rows with errors; nothing was written",
                "report": svc.public_report(plan, mode=mode, committed=False),
            },
        )
    try:
        if phase == "verify":
            return svc.apply_verify_plan(supabase, admin, plan)
        return svc.apply_plan(supabase, admin, plan)
    except svc.CycleImportApplyError as exc:
        raise HTTPException(
            status_code=500,
            detail={
                "message": str(exc),
                "rolled_back": exc.rolled_back,
                "rollback_errors": exc.rollback_errors,
                "needs_reverify": exc.needs_reverify,
            },
        ) from exc
