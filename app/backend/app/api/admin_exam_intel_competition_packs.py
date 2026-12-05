"""EI-VC-3 — competition packs: stage, check, commit, review.

Every route requires ``exam_intelligence.review`` (the competition-metric
review endpoint's permission) and is audited. No admin page: the operator
drives these with ``scripts/comp_pack.ps1``.

  POST /api/admin/exam-intelligence/competition-packs/stage   multipart: pack, pdf
       [, manifest, source_text, server_text] -> {import_id, status, report, existing}
       Lints the pack against the active reservation categories, requires
       sha256(pdf) to equal the manifest's and the pack's ``pdf_sha256``
       (422 ``pdf_mismatch``), resolves exactly one exam, cycle and phase per
       metric, registers the PDF as an ``official_archive`` document and stores
       the import as ``awaiting_extraction``.
  GET  /api/admin/exam-intelligence/competition-packs              -> {items}
  GET  /api/admin/exam-intelligence/competition-packs/{import_id}  -> status, report, metrics
       Once the server has extracted the PDF, checks every evidence quote and
       its number against the server's pages: all pass -> ``ready``; any
       failure -> ``failed`` with the failing entries.
  POST /api/admin/exam-intelligence/competition-packs/{import_id}/commit
       Only from ``ready``; one transaction (``commit_competition_pack``).
       A target scope with a working or published row -> 409 ``SCOPE_OCCUPIED``.
  POST /api/admin/exam-intelligence/competition-packs/{import_id}/review
       {mode: "submit" | "publish", reason} through ``cms_review_competition_metric``.
"""
from __future__ import annotations

from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, ConfigDict, Field

from app.api.admin_exam_intelligence import ADMIN_PERM
from app.core.auth import require_permission
from app.db.supabase_client import get_supabase_admin
from app.exam_intelligence.competition_packs import importer

router = APIRouter(prefix="/admin/exam-intelligence/competition-packs",
                   tags=["admin-exam-intelligence"])

MAX_PACK_BYTES = 2 * 1024 * 1024
MAX_SOURCE_TEXT_BYTES = 10 * 1024 * 1024


def _http(exc: importer.PackImportError) -> HTTPException:
    return HTTPException(status_code=exc.status, detail=exc.detail)


def _invalidate() -> None:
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
    mode: Literal["submit", "publish"]
    reason: str = Field(..., min_length=8, max_length=500)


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
            pdf_filename=pdf.filename or "notice.pdf", manifest_bytes=manifest_bytes,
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
        imp = importer.refresh(sb, importer._load_import(sb, str(import_id)))
        return importer.detail(sb, imp)
    except importer.PackImportError as exc:
        raise _http(exc) from exc


@router.post("/{import_id}/commit")
def commit_pack(import_id: UUID, admin: dict = Depends(require_permission(ADMIN_PERM))) -> dict[str, Any]:
    try:
        return importer.commit(get_supabase_admin(), admin, str(import_id))
    except importer.PackImportError as exc:
        raise _http(exc) from exc


@router.post("/{import_id}/review")
def review_pack(
    import_id: UUID,
    body: ReviewBody,
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    try:
        out = importer.review(get_supabase_admin(), admin, str(import_id), mode=body.mode, reason=body.reason)
    except importer.PackImportError as exc:
        raise _http(exc) from exc
    _invalidate()
    return out
