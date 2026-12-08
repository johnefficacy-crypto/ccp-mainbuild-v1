"""PATTERN-DATA-1 — exam pattern packs: stage, check, commit, review.

Every route requires ``exam_intelligence.review`` (the competition packs'
permission) and is audited. No admin page: the operator drives these with
``scripts/pattern_pack.ps1``.

  POST /api/admin/exam-intelligence/pattern-packs/stage   multipart: pack, pdf
       [, manifest, source_text, server_text] -> {import_id, status, report, existing}
       Lints the pack against the cycle's live phase slugs, requires sha256(pdf)
       to equal the manifest's and the pack's ``pdf_sha256`` (422
       ``pdf_mismatch``), resolves the exam, the cycle, every phase and every
       subject, registers the PDF as an ``official_archive`` notification and
       stores the import as ``awaiting_extraction``.
  GET  /api/admin/exam-intelligence/pattern-packs              -> {items}
  GET  /api/admin/exam-intelligence/pattern-packs/{import_id}  -> status, report
       Once the server has extracted the PDF, checks every evidence quote and
       its value against the server's pages: all pass -> ``ready`` with the plan
       built and stored (``plan_sha256``) and the live resolution report (phase
       ids, subject names, per-section live pool size, sections to delete,
       orphan_referenced, orphan_elective and the per-phase ``blocking`` list);
       any failure -> ``failed`` with the failing entries. On a ``ready`` import
       every call rebuilds and re-stores the plan.
  POST /api/admin/exam-intelligence/pattern-packs/{import_id}/commit
       Only from ``ready``; 409 ``plan_missing`` / ``plan_drift`` (the rebuilt
       plan's sha256 differs from the stored one: re-run the GET) /
       ``commit_blocked``; one transaction (``commit_pattern_pack``) applying
       the stored plan.
  POST /api/admin/exam-intelligence/pattern-packs/{import_id}/review   {reason, confirm_secondary}
       Records the operator's check of a committed import (committed -> reviewed).
       A pack with secondary_web values (PATTERN-DATA-3) needs
       ``confirm_secondary: true`` (409 ``secondary_unconfirmed`` otherwise).
"""
from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, ConfigDict, Field

from app.api.admin_exam_intelligence import ADMIN_PERM
from app.core.auth import require_permission
from app.db.supabase_client import get_supabase_admin
from app.exam_intelligence.pattern_packs import importer

router = APIRouter(prefix="/admin/exam-intelligence/pattern-packs", tags=["admin-exam-intelligence"])

MAX_PACK_BYTES = 2 * 1024 * 1024
MAX_SOURCE_TEXT_BYTES = 10 * 1024 * 1024


def _http(exc: importer.PackImportError) -> HTTPException:
    return HTTPException(status_code=exc.status, detail=exc.detail)


def _invalidate() -> None:
    """A commit rewrites phase and section patterns: drop the cached exam
    summaries (``exam_pattern``) and per-exam intelligence, as competition
    packs do, so learners never read the previous pattern for up to the TTL."""
    from app.study_os.mission_control import invalidate_per_exam_intelligence

    invalidate_per_exam_intelligence()


async def _read(upload: UploadFile | None, limit: int, name: str) -> bytes | None:
    if upload is None:
        return None
    data = await upload.read()
    if len(data) > limit:
        raise HTTPException(status_code=413, detail={"error": "file_too_large", "part": name,
                                                     "max_bytes": limit})
    return data


class ReviewBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field(..., min_length=8, max_length=500)
    #: Required (true) when the pack carries secondary_web evidence: the operator
    #: confirms they checked the values that were not machine-verified.
    confirm_secondary: bool = False


@router.post("/stage")
async def stage_pack(
    pack: UploadFile = File(...),
    pdf: UploadFile = File(...),
    manifest: UploadFile | None = File(default=None),
    source_text: UploadFile | None = File(default=None),
    server_text: UploadFile | None = File(default=None),
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    from app.api.admin_exam_intel_documents import _max_bytes

    pack_bytes = await _read(pack, MAX_PACK_BYTES, "pack")
    pdf_bytes = await _read(pdf, _max_bytes(), "pdf")
    manifest_bytes = await _read(manifest, MAX_PACK_BYTES, "manifest")
    text_bytes = await _read(source_text, MAX_SOURCE_TEXT_BYTES, "source_text")
    server_text_bytes = await _read(server_text, MAX_SOURCE_TEXT_BYTES, "server_text")
    if not pack_bytes or not pdf_bytes:
        raise HTTPException(status_code=422, detail="pack and pdf must not be empty")
    try:
        return importer.stage(
            get_supabase_admin(), admin, pack_bytes=pack_bytes, pdf_bytes=pdf_bytes,
            pdf_filename=pdf.filename or "notification.pdf", manifest_bytes=manifest_bytes,
            text_bytes=text_bytes, server_text_bytes=server_text_bytes)
    except importer.PackImportError as exc:
        raise _http(exc) from exc


@router.get("")
def list_packs(_admin: dict = Depends(require_permission(ADMIN_PERM))) -> dict[str, Any]:
    return {"items": importer.list_imports(get_supabase_admin())}


@router.get("/{import_id}")
def get_pack(import_id: UUID, _admin: dict = Depends(require_permission(ADMIN_PERM))) -> dict[str, Any]:
    sb = get_supabase_admin()
    try:
        return importer.view(importer.refresh(sb, importer._load_import(sb, str(import_id))))
    except importer.PackImportError as exc:
        raise _http(exc) from exc


@router.post("/{import_id}/commit")
def commit_pack(import_id: UUID, admin: dict = Depends(require_permission(ADMIN_PERM))) -> dict[str, Any]:
    try:
        result = importer.commit(get_supabase_admin(), admin, str(import_id))
    except importer.PackImportError as exc:
        raise _http(exc) from exc
    _invalidate()
    return result


@router.post("/{import_id}/review")
def review_pack(
    import_id: UUID,
    body: ReviewBody,
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    try:
        return importer.review(get_supabase_admin(), admin, str(import_id), reason=body.reason,
                               confirm_secondary=body.confirm_secondary)
    except importer.PackImportError as exc:
        raise _http(exc) from exc
