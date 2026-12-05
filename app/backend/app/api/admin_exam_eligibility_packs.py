"""ELIG-3 — eligibility rule packs: stage, check, commit, review.

Every route requires ``exam_eligibility.manage`` and is audited.

  POST /api/admin/exam-eligibility/packs/stage        multipart: pack, pdf
       [, manifest, source_text, server_text] -> {import_id, status, report, existing}
       Lints the pack with the repository linter, requires sha256(pdf) to equal
       the manifest's ``pdf_sha256`` (422 ``pdf_mismatch``), resolves exactly one
       exam and cycle, registers the PDF as an ``official_archive`` document and
       stores the import as ``awaiting_extraction``. ``manifest``,
       ``source_text`` and ``server_text`` carry the files the pack cites (the
       last is the manifest's ``server_text_path``, the text quotes are linted
       against); without them the server reads the paths under
       ELIG_PACK_SOURCES_ROOT.
  GET  /api/admin/exam-eligibility/packs              -> {items}
  GET  /api/admin/exam-eligibility/packs/{import_id}  -> status, report, rules, pages
       While the PDF is being extracted, runs one more resumable extraction
       step and reports ``report.extraction.progress`` (pages_stored /
       page_count). Once the server has extracted the PDF, checks every
       evidence quote against the server's own pages: all found -> ``ready``;
       any missing -> ``failed`` with the rule keys and pages. A failed
       extraction -> ``failed`` with failures [{reason: "extraction_failed",
       error_code, error_message}].
  POST /api/admin/exam-eligibility/packs/{import_id}/retry-extraction
       Re-queues the extraction of an import that failed on extraction or is
       stalled in ``awaiting_extraction``; a failed job resumes where it
       stopped. -> the import, after one extraction step. 409
       ``IMPORT_NOT_RETRYABLE`` for any other import.
  POST /api/admin/exam-eligibility/packs/{import_id}/commit   {supersede}
       Only from ``ready``; one transaction (``commit_eligibility_pack``). Rules
       land as drafts authored by the caller. Verified rules in the way ->
       409 ``VERIFIED_RULES_EXIST`` unless ``supersede`` is true.
  POST /api/admin/exam-eligibility/packs/{import_id}/review
       {status: "verified", reason, mode: "single_operator" | "two_person"}
       Document -> cycle -> stream activation -> every rule, through the review
       RPCs. ``single_operator`` needs ELIG_SINGLE_OPERATOR_REVIEW (else 403).
  POST /api/admin/exam-eligibility/packs/{import_id}/rules/{rule_id}/reject {reason}
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, ConfigDict, Field

from app.api.admin_exam_eligibility import ADMIN_PERM
from app.core.auth import require_permission
from app.core.config import get_settings
from app.db.supabase_client import get_supabase_admin
from app.exam_eligibility.evaluator import invalidate_eligibility_rules_cache
from app.exam_eligibility.packs import importer

router = APIRouter(prefix="/admin/exam-eligibility/packs", tags=["admin-exam-eligibility"])

MAX_PACK_BYTES = 2 * 1024 * 1024
MAX_SOURCE_TEXT_BYTES = 10 * 1024 * 1024


def _http(exc: importer.PackImportError) -> HTTPException:
    return HTTPException(status_code=exc.status, detail=exc.detail)


def _single_operator_enabled() -> bool:
    return bool(get_settings().ELIG_SINGLE_OPERATOR_REVIEW)


def _sources_root() -> Path | None:
    root = get_settings().ELIG_PACK_SOURCES_ROOT
    return Path(root) if root else None


async def _read(upload: UploadFile | None, limit: int, name: str) -> bytes | None:
    if upload is None:
        return None
    data = await upload.read()
    if len(data) > limit:
        raise HTTPException(status_code=413, detail={"error": "file_too_large", "part": name,
                                                     "max_bytes": limit})
    return data


class CommitBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    supersede: bool = False


class ReviewBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["verified"]
    reason: str = Field(..., min_length=8, max_length=500)
    mode: Literal["single_operator", "two_person"]


class RejectBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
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
            pdf_filename=pdf.filename or "notification.pdf", manifest_bytes=manifest_bytes,
            text_bytes=text_bytes, server_text_bytes=server_text_bytes,
            sources_root=_sources_root())
    except importer.PackImportError as exc:
        raise _http(exc) from exc


@router.get("")
def list_packs(_admin: dict = Depends(require_permission(ADMIN_PERM))) -> dict[str, Any]:
    return {"items": importer.list_imports(get_supabase_admin()),
            "single_operator_enabled": _single_operator_enabled()}


@router.get("/{import_id}")
def get_pack(import_id: UUID, _admin: dict = Depends(require_permission(ADMIN_PERM))) -> dict[str, Any]:
    sb = get_supabase_admin()
    try:
        imp = importer.refresh(sb, importer._load_import(sb, str(import_id)))
        return importer.detail(sb, imp, single_operator_enabled=_single_operator_enabled())
    except importer.PackImportError as exc:
        raise _http(exc) from exc


@router.post("/{import_id}/retry-extraction")
def retry_pack_extraction(
    import_id: UUID,
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    sb = get_supabase_admin()
    try:
        imp = importer.retry_extraction(sb, admin, str(import_id))
        return importer.detail(sb, imp, single_operator_enabled=_single_operator_enabled())
    except importer.PackImportError as exc:
        raise _http(exc) from exc


@router.post("/{import_id}/commit")
def commit_pack(
    import_id: UUID,
    body: CommitBody,
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    try:
        out = importer.commit(get_supabase_admin(), admin, str(import_id), supersede=body.supersede)
    except importer.PackImportError as exc:
        raise _http(exc) from exc
    invalidate_eligibility_rules_cache()
    return out


@router.post("/{import_id}/review")
def review_pack(
    import_id: UUID,
    body: ReviewBody,
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    try:
        out = importer.review(get_supabase_admin(), admin, str(import_id), reason=body.reason,
                              mode=body.mode, single_operator_enabled=_single_operator_enabled())
    except importer.PackImportError as exc:
        raise _http(exc) from exc
    invalidate_eligibility_rules_cache()
    return out


@router.post("/{import_id}/rules/{rule_id}/reject")
def reject_pack_rule(
    import_id: UUID,
    rule_id: UUID,
    body: RejectBody,
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    try:
        out = importer.reject_rule(get_supabase_admin(), admin, str(import_id), str(rule_id),
                                   reason=body.reason)
    except importer.PackImportError as exc:
        raise _http(exc) from exc
    invalidate_eligibility_rules_cache()
    return out
