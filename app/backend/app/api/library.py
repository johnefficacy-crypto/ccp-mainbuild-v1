"""Personal Library — Document Asset Foundation (PR1).

Backend foundation for user file uploads. Storage-only: no parsing, no OCR,
no extraction, no frontend. Two-step upload flow:

    1. POST /library/upload-url       → server mints signed URL + storage_path
    2. (client uploads bytes directly to Supabase Storage)
    3. POST /library/complete-upload  → server verifies + writes metadata row

Auth is mirrored from `notes.py` (Supabase access-token via get_current_user).
RLS in migration 111 is the durable owner-only gate; this module adds a
defense layer that rejects admin scopes from non-admin callers and always
derives `owner_user_id` from the auth dependency.
"""
from __future__ import annotations

import hashlib
import logging
import os
import re
from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.core.rate_limit import limit_user
from app.core.auth import get_current_user
from app.core.config import get_settings
from app.db.supabase_client import get_supabase_admin
from app.library import text_extract as _text_extract

logger = logging.getLogger("career_copilot.api.library")

router = APIRouter(prefix="/library", tags=["library"])


# ── Allow-listed inputs ───────────────────────────────────────────────────

ALLOWED_MIME_TYPES: set[str] = {
    "application/pdf",
    "text/plain",
    "image/png",
    "image/jpeg",
    "image/webp",
}

# Extensions cross-checked against the MIME type. Both must agree.
ALLOWED_EXTENSIONS: dict[str, set[str]] = {
    "application/pdf": {"pdf"},
    "text/plain": {"txt"},
    "image/png": {"png"},
    "image/jpeg": {"jpg", "jpeg"},
    "image/webp": {"webp"},
}

ALLOWED_DOCUMENT_KINDS: set[str] = {
    "note_pdf",
    "image",
    "text_file",
    "pyq_paper",
    "syllabus",
    "notification",
    "corrigendum",
    "answer_key",
    "other",
}

# Document kinds permitted under personal_library. Admin-only kinds are
# rejected at the API layer in addition to the RLS gate.
PERSONAL_LIBRARY_KINDS: set[str] = {
    "note_pdf",
    "image",
    "text_file",
    "other",
}


# ── Helpers ───────────────────────────────────────────────────────────────


def _is_uuid(value: Any) -> bool:
    try:
        UUID(str(value))
        return True
    except (TypeError, ValueError, AttributeError):
        return False


def _extension(filename: str) -> str:
    return (os.path.splitext(filename or "")[1] or "").lstrip(".").lower()


_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def _safe_filename_fragment(filename: str) -> str:
    base = os.path.basename(filename or "")
    cleaned = _SAFE_FILENAME_RE.sub("-", base).strip("-._") or "file"
    return cleaned[:80]


def _max_bytes() -> int:
    return get_settings().LIBRARY_MAX_UPLOAD_MB * 1024 * 1024


def _bucket() -> str:
    return get_settings().LIBRARY_STORAGE_BUCKET


def _shape(row: dict) -> dict:
    return {
        "id": row.get("id"),
        "scope": row.get("scope"),
        "document_kind": row.get("document_kind"),
        "title": row.get("title"),
        "original_filename": row.get("original_filename"),
        "mime_type": row.get("mime_type"),
        "file_size_bytes": row.get("file_size_bytes"),
        "storage_bucket": row.get("storage_bucket"),
        "storage_path": row.get("storage_path"),
        "content_hash": row.get("content_hash"),
        "language_hint": row.get("language_hint"),
        "page_count": row.get("page_count"),
        "processing_policy": row.get("processing_policy"),
        "visibility": row.get("visibility"),
        "status": row.get("status"),
        "metadata": row.get("metadata") or {},
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
    }


def _validate_upload_request(
    filename: str, mime_type: str, size_bytes: int | None
) -> None:
    if not filename or not filename.strip():
        raise HTTPException(status_code=400, detail="filename is required")
    if mime_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400, detail=f"Unsupported mime_type: {mime_type!r}"
        )
    ext = _extension(filename)
    if ext not in ALLOWED_EXTENSIONS[mime_type]:
        raise HTTPException(
            status_code=400,
            detail=f"Extension '.{ext}' does not match mime_type {mime_type!r}",
        )
    if size_bytes is None or size_bytes <= 0:
        raise HTTPException(status_code=400, detail="size_bytes must be > 0")
    if size_bytes > _max_bytes():
        raise HTTPException(
            status_code=400,
            detail={
                "code": "file_too_large",
                "message": f"File exceeds {get_settings().LIBRARY_MAX_UPLOAD_MB} MB limit.",
                "max_bytes": _max_bytes(),
            },
        )


def _storage_path_for(user_id: str, filename: str) -> str:
    today = datetime.now(timezone.utc).strftime("%Y/%m/%d")
    return f"{user_id}/{today}/{uuid4()}/{_safe_filename_fragment(filename)}"


def _try_download_bytes(bucket: str, path: str) -> bytes | None:
    """Best-effort fetch of the freshly-uploaded object so we can verify size
    and compute a server-side sha256. Returns ``None`` if the storage client
    raises (transient network, oversize, missing object) — callers fall back
    to the client-supplied hash with `hash_verified=false`.
    """
    try:
        sb = get_supabase_admin()
        data = sb.storage.from_(bucket).download(path)
    except Exception as exc:  # noqa: BLE001
        logger.warning("storage download failed for %s/%s: %s", bucket, path, exc)
        return None
    return bytes(data) if data is not None else None


def _sha256_hex(data: bytes) -> str:
    h = hashlib.sha256()
    h.update(data)
    return h.hexdigest()


# ── Pydantic schemas ──────────────────────────────────────────────────────


class UploadUrlRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    mime_type: str = Field(min_length=1, max_length=120)
    size_bytes: int = Field(ge=1)
    document_kind: str = Field(default="other", max_length=60)


class UploadUrlResponse(BaseModel):
    storage_bucket: str
    storage_path: str
    upload_url: str
    upload_token: str | None = None
    expires_in: int


class CompleteUploadRequest(BaseModel):
    storage_path: str = Field(min_length=1, max_length=512)
    original_filename: str = Field(min_length=1, max_length=255)
    mime_type: str = Field(min_length=1, max_length=120)
    size_bytes: int = Field(ge=1)
    document_kind: str = Field(default="other", max_length=60)
    title: str | None = Field(default=None, max_length=200)
    client_hash: str | None = Field(default=None, max_length=128)
    language_hint: str | None = Field(default=None, max_length=16)
    # Caller may declare scope explicitly; non-admins are forced to
    # 'personal_library' and rejected on any other value.
    scope: str = Field(default="personal_library", max_length=40)


class DownloadUrlResponse(BaseModel):
    url: str
    expires_in: int


# ── Endpoints ─────────────────────────────────────────────────────────────


@router.post("/upload-url", response_model=UploadUrlResponse, dependencies=[Depends(limit_user("upload"))])
def create_upload_url(
    body: UploadUrlRequest, user: dict = Depends(get_current_user)
) -> UploadUrlResponse:
    """Mint a one-shot signed URL the client uses to PUT bytes into storage.

    Validation: MIME allow-list, extension/MIME agreement, size ≤
    `LIBRARY_MAX_UPLOAD_MB`. `document_kind` is constrained to the personal
    library subset; admin kinds require a separate admin endpoint (later PR).
    """
    _validate_upload_request(body.filename, body.mime_type, body.size_bytes)
    if body.document_kind not in PERSONAL_LIBRARY_KINDS:
        raise HTTPException(
            status_code=400,
            detail=f"document_kind {body.document_kind!r} not allowed for personal library",
        )

    bucket = _bucket()
    path = _storage_path_for(user["id"], body.filename)
    settings = get_settings()

    sb = get_supabase_admin()
    try:
        signed = sb.storage.from_(bucket).create_signed_upload_url(path)
    except Exception as exc:  # noqa: BLE001
        logger.exception("create_signed_upload_url failed")
        raise HTTPException(status_code=502, detail=f"Storage error: {exc}") from exc

    # storage3 returns either {"signed_url": ..., "token": ...} or
    # {"signedUrl": ..., "token": ...} depending on version — normalise.
    upload_url = (
        signed.get("signed_url")
        or signed.get("signedUrl")
        or signed.get("signedURL")
        or ""
    )
    token = signed.get("token")
    if not upload_url:
        raise HTTPException(status_code=502, detail="Storage did not return a signed URL")

    return UploadUrlResponse(
        storage_bucket=bucket,
        storage_path=path,
        upload_url=upload_url,
        upload_token=token,
        expires_in=settings.LIBRARY_UPLOAD_URL_TTL_SECONDS,
    )


@router.post("/complete-upload", dependencies=[Depends(limit_user("upload"))])
def complete_upload(
    body: CompleteUploadRequest, user: dict = Depends(get_current_user)
) -> dict:
    """Persist a row for an object the client has finished uploading.

    Server reads the object from storage when possible to compute a verified
    sha256. When the storage client can't return bytes (transient failure or
    network policy), the client-supplied hash is recorded instead and
    `metadata.hash_verified = false` so later jobs can re-verify.
    """
    _validate_upload_request(body.original_filename, body.mime_type, body.size_bytes)
    if body.document_kind not in ALLOWED_DOCUMENT_KINDS:
        raise HTTPException(status_code=400, detail="Invalid document_kind")
    # API-layer defense in depth on top of RLS: a normal caller may only
    # write the personal_library scope. Admin scopes require service-role
    # writes routed through a separate (later-PR) admin endpoint.
    if body.scope != "personal_library":
        raise HTTPException(
            status_code=403,
            detail="Only the 'personal_library' scope is writable through this endpoint",
        )
    if body.document_kind not in PERSONAL_LIBRARY_KINDS:
        raise HTTPException(
            status_code=400,
            detail=f"document_kind {body.document_kind!r} not allowed for personal library",
        )

    bucket = _bucket()
    metadata: dict[str, Any] = {}

    # Server-side hash if the storage client can stream the object back.
    object_bytes = _try_download_bytes(bucket, body.storage_path)
    content_hash: str
    if object_bytes is not None:
        if len(object_bytes) != body.size_bytes:
            # Mismatch is a hard failure: the client lied about size or the
            # object was tampered with between upload and complete.
            raise HTTPException(
                status_code=400,
                detail={
                    "code": "size_mismatch",
                    "expected": body.size_bytes,
                    "actual": len(object_bytes),
                },
            )
        content_hash = _sha256_hex(object_bytes)
        if body.client_hash and body.client_hash.lower() != content_hash:
            metadata["client_hash_mismatch"] = True
            metadata["client_hash"] = body.client_hash
        metadata["hash_verified"] = True
    else:
        if not body.client_hash:
            raise HTTPException(
                status_code=400,
                detail="content_hash unavailable: storage read failed and no client_hash provided",
            )
        content_hash = body.client_hash.lower()
        metadata["hash_verified"] = False

    payload = {
        "owner_user_id": user["id"],
        "uploaded_by": user["id"],
        "scope": "personal_library",
        "document_kind": body.document_kind,
        "title": body.title,
        "original_filename": body.original_filename,
        "mime_type": body.mime_type,
        "file_size_bytes": body.size_bytes,
        "storage_bucket": bucket,
        "storage_path": body.storage_path,
        "content_hash": content_hash,
        "language_hint": body.language_hint,
        "processing_policy": "store_only",
        "visibility": "private",
        "status": "uploaded",
        "metadata": metadata,
    }

    sb = get_supabase_admin()
    inserted = sb.table("document_assets").insert(payload).execute().data
    if not inserted:
        raise HTTPException(status_code=500, detail="Failed to record document asset")
    row = inserted[0]

    # PR2: auto-enqueue text extraction for PDFs in note_pdf/other kinds.
    # Enqueue failures must NOT regress upload success — log and move on.
    if (
        row.get("mime_type") == "application/pdf"
        and row.get("document_kind") in ("note_pdf", "other")
    ):
        try:
            _text_extract.enqueue_text_extract_job(sb, row["id"])
        except Exception:  # noqa: BLE001
            logger.exception("text-extract enqueue failed for doc=%s", row.get("id"))

    return _shape(row)


@router.get("/items")
def list_items(
    include_archived: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=200),
    cursor: str | None = Query(default=None, max_length=40),
    user: dict = Depends(get_current_user),
) -> dict:
    """List the caller's document assets, newest first. Cursor is the
    `created_at` of the last row from the previous page (RFC3339)."""
    sb = get_supabase_admin()
    query = (
        sb.table("document_assets")
        .select("*")
        .eq("owner_user_id", user["id"])
    )
    if not include_archived:
        query = query.neq("status", "archived")
    if cursor:
        query = query.lt("created_at", cursor)
    rows = (
        query.order("created_at", desc=True).limit(limit).execute().data or []
    )
    next_cursor = rows[-1].get("created_at") if len(rows) == limit else None
    return {
        "items": [_shape(r) for r in rows],
        "count": len(rows),
        "next_cursor": next_cursor,
    }


@router.get("/items/{item_id}")
def get_item(item_id: str, user: dict = Depends(get_current_user)) -> dict:
    if not _is_uuid(item_id):
        raise HTTPException(status_code=400, detail="Invalid id")
    sb = get_supabase_admin()
    rows = (
        sb.table("document_assets")
        .select("*")
        .eq("id", item_id)
        .eq("owner_user_id", user["id"])
        .limit(1)
        .execute()
        .data
        or []
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Document not found")
    return _shape(rows[0])


@router.get("/items/{item_id}/download-url", response_model=DownloadUrlResponse)
def get_download_url(
    item_id: str, user: dict = Depends(get_current_user)
) -> DownloadUrlResponse:
    if not _is_uuid(item_id):
        raise HTTPException(status_code=400, detail="Invalid id")
    sb = get_supabase_admin()
    rows = (
        sb.table("document_assets")
        .select("storage_bucket,storage_path,owner_user_id")
        .eq("id", item_id)
        .eq("owner_user_id", user["id"])
        .limit(1)
        .execute()
        .data
        or []
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Document not found")
    row = rows[0]
    ttl = get_settings().LIBRARY_DOWNLOAD_URL_TTL_SECONDS
    try:
        signed = sb.storage.from_(row["storage_bucket"]).create_signed_url(
            row["storage_path"], ttl
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("create_signed_url failed")
        raise HTTPException(status_code=502, detail=f"Storage error: {exc}") from exc
    url = (
        signed.get("signed_url")
        or signed.get("signedUrl")
        or signed.get("signedURL")
        or ""
    )
    if not url:
        raise HTTPException(status_code=502, detail="Storage did not return a signed URL")
    return DownloadUrlResponse(url=url, expires_in=ttl)


@router.get("/items/{item_id}/jobs")
def list_processing_jobs(
    item_id: str, user: dict = Depends(get_current_user)
) -> dict:
    """Return processing-job rows for a document the caller owns. PR1 never
    writes here; this is a read endpoint for clients that want to render
    processing status once later PRs start enqueuing jobs."""
    if not _is_uuid(item_id):
        raise HTTPException(status_code=400, detail="Invalid id")
    sb = get_supabase_admin()
    owned = (
        sb.table("document_assets")
        .select("id")
        .eq("id", item_id)
        .eq("owner_user_id", user["id"])
        .limit(1)
        .execute()
        .data
        or []
    )
    if not owned:
        raise HTTPException(status_code=404, detail="Document not found")
    rows = (
        sb.table("document_processing_jobs")
        .select("*")
        .eq("document_id", item_id)
        .order("created_at", desc=True)
        .limit(50)
        .execute()
        .data
        or []
    )
    return {"jobs": rows, "count": len(rows)}


@router.post("/items/{item_id}/process-text", dependencies=[Depends(limit_user("compute"))])
def process_text(item_id: str, user: dict = Depends(get_current_user)) -> dict:
    """Synchronously run the text-extraction job for a PDF document.

    No worker — the request blocks until the job finishes (or times out
    at `EXTRACT_TIMEOUT_SECONDS`). Owner-only; non-owners receive 404
    (do not leak existence). Archived → 409. Non-PDF → 400. Atomic-claim
    conflicts (another in-flight job for the same doc) → 409.
    """
    if not _is_uuid(item_id):
        raise HTTPException(status_code=400, detail="Invalid id")
    sb = get_supabase_admin()
    rows = (
        sb.table("document_assets")
        .select("id,mime_type,status,owner_user_id")
        .eq("id", item_id)
        .eq("owner_user_id", user["id"])
        .limit(1)
        .execute()
        .data
        or []
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Document not found")
    doc = rows[0]
    if doc.get("status") == "archived":
        raise HTTPException(status_code=409, detail="Document is archived")
    if doc.get("mime_type") != "application/pdf":
        raise HTTPException(
            status_code=400,
            detail=f"text extraction only supports application/pdf (got {doc.get('mime_type')!r})",
        )
    try:
        result = _text_extract.run_text_extract_for_document(
            sb, item_id, user_id=user["id"],
        )
    except _text_extract.ExtractConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except _text_extract._ExtractError as exc:  # noqa: SLF001
        raise HTTPException(
            status_code=400, detail={"code": exc.code, "message": exc.message},
        ) from exc

    job = result["job"] or {}
    document = result["document"] or {}
    return {
        "job": {
            "id": job.get("id"),
            "status": job.get("status"),
            "job_type": job.get("job_type"),
            "attempt_count": job.get("attempt_count"),
            "metrics": job.get("metrics") or {},
        },
        "document": {
            "id": document.get("id"),
            "status": document.get("status"),
        },
    }


@router.get("/items/{item_id}/pages")
def list_pages(
    item_id: str,
    include_text: bool = Query(default=True),
    limit: int | None = Query(default=None, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    user: dict = Depends(get_current_user),
) -> dict:
    """Return extracted page rows for a document the caller owns.

    Query params (PR3):

    * ``include_text`` (default ``True``) — when ``False``, the ``text_content``
      key is *omitted* from each page object (not nulled). Keeps the
      payload light for "did this page have content?" style UIs.
    * ``limit`` (optional) — cap pages returned. When omitted, behavior
      matches the pre-PR3 default of 100 pages. Hard cap is
      ``LIBRARY_PAGES_MAX_LIMIT`` (500); Pydantic rejects out-of-range
      values with 422 to keep the validation contract consistent with
      the rest of the FastAPI surface (and with PR2's existing test for
      this endpoint, which asserts 422 on `limit=9999`).
    * ``offset`` (default ``0``) — pagination offset, ≥ 0.
    """
    if not _is_uuid(item_id):
        raise HTTPException(status_code=400, detail="Invalid id")

    effective_limit = limit if limit is not None else 100
    sb = get_supabase_admin()
    owned = (
        sb.table("document_assets")
        .select("id")
        .eq("id", item_id)
        .eq("owner_user_id", user["id"])
        .limit(1)
        .execute()
        .data
        or []
    )
    if not owned:
        raise HTTPException(status_code=404, detail="Document not found")
    page_rows = (
        sb.table("document_pages")
        .select("id,page_number,text_content,char_count,extraction_status,metadata")
        .eq("document_id", item_id)
        .order("page_number", desc=False)
        .range(offset, offset + effective_limit - 1)
        .execute()
        .data
        or []
    )
    if not include_text:
        # Omit, do NOT null. A missing key reads as "client opted out of
        # text", whereas an explicit null implies "we have a page with no
        # text" — which we already encode via ``extraction_status='empty'``.
        page_rows = [
            {k: v for k, v in row.items() if k != "text_content"}
            for row in page_rows
        ]
    return {
        "pages": page_rows,
        "count": len(page_rows),
        "limit": effective_limit,
        "offset": offset,
    }


@router.delete("/items/{item_id}", dependencies=[Depends(limit_user("learner.write"))])
def archive_item(item_id: str, user: dict = Depends(get_current_user)) -> dict:
    if not _is_uuid(item_id):
        raise HTTPException(status_code=400, detail="Invalid id")
    from datetime import datetime, timezone
    sb = get_supabase_admin()
    # Verify ownership FIRST — a non-owner must always get 404, not 409.
    owned = (
        sb.table("document_assets")
        .select("id")
        .eq("id", item_id)
        .eq("owner_user_id", user["id"])
        .limit(1)
        .execute()
        .data or []
    )
    if not owned:
        raise HTTPException(status_code=404, detail="Document not found")
    # Block if extraction is actively running — the runner would undo the archive.
    running = (
        sb.table("document_processing_jobs")
        .select("id")
        .eq("document_id", item_id)
        .eq("status", "running")
        .limit(1)
        .execute()
        .data or []
    )
    if running:
        raise HTTPException(
            status_code=409,
            detail="extraction is running; wait for it to finish before deleting",
        )
    updated = (
        sb.table("document_assets")
        .update({"status": "archived"})
        .eq("id", item_id)
        .eq("owner_user_id", user["id"])
        .execute()
        .data
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Document not found")
    # Cancel queued jobs (running was already blocked above).
    sb.table("document_processing_jobs").update({
        "status": "failed",
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "error_code": "document_archived",
        "error_message": "document was archived",
    }).eq("document_id", item_id).eq("status", "queued").execute()
    # Re-check: a queued job may have been claimed between the first running check
    # and the cancel step. If so, the CAS in run_text_extract_job will preserve
    # the archived status, but alert the caller so they know to wait.
    running_after = (
        sb.table("document_processing_jobs")
        .select("id")
        .eq("document_id", item_id)
        .eq("status", "running")
        .limit(1)
        .execute()
        .data or []
    )
    if running_after:
        raise HTTPException(
            status_code=409,
            detail="extraction job was claimed during archive; asset is archived but runner may still be writing pages — retry to confirm",
        )
    return {"ok": True, "id": item_id, "status": "archived"}


# ─── OCR job control surface (PR3) ────────────────────────────────────────
#
# PR3 only wires schema + state machine; with `LIBRARY_OCR_ENGINE='none'`
# (default) every newly enqueued job finalizes synchronously to `skipped`.
# PR4 will replace `_ocr` with a real engine pluggable.


class OcrEnqueueRequest(BaseModel):
    trigger_reason: str = Field(default="manual_request", max_length=40)


def _owner_check_item(sb, item_id: str, user_id: str) -> bool:
    rows = (
        sb.table("document_assets")
        .select("id")
        .eq("id", item_id)
        .eq("owner_user_id", user_id)
        .limit(1)
        .execute()
        .data
        or []
    )
    return bool(rows)


@router.post("/items/{item_id}/ocr", dependencies=[Depends(limit_user("compute"))])
def enqueue_ocr(
    item_id: str,
    body: OcrEnqueueRequest,
    user: dict = Depends(get_current_user),
) -> dict:
    """Manually request an OCR job for an owned item.

    Body: ``{"trigger_reason": "manual_request" | "retry"}``.

    Returns 404 if the item is not owned by the caller. Returns 409 when
    an active job already exists for the item; the response body in that
    case still contains the existing job under ``job`` so clients can
    show its status without a follow-up GET.
    """
    if not _is_uuid(item_id):
        raise HTTPException(status_code=400, detail="Invalid id")
    if body.trigger_reason not in {"manual_request", "retry"}:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "invalid_trigger_reason",
                "message": (
                    "trigger_reason must be 'manual_request' or 'retry' on this endpoint"
                ),
            },
        )

    sb = get_supabase_admin()
    if not _owner_check_item(sb, item_id, user["id"]):
        # 404 (not 403) to avoid leaking item existence to non-owners,
        # matching the rest of the library API's access pattern.
        raise HTTPException(status_code=404, detail="Item not found")

    from app.library.ocr import (
        OcrJobConflict,
        OcrJobError,
        enqueue_ocr_job,
    )

    try:
        job, _ = enqueue_ocr_job(
            sb,
            item_id=item_id,
            user_id=user["id"],
            trigger_reason=body.trigger_reason,
        )
    except OcrJobConflict as exc:
        return {
            "job": exc.existing,
            "enqueued": False,
            "code": exc.code,
            "message": exc.message,
        }
    except OcrJobError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc

    return {"job": job, "enqueued": True}


@router.get("/items/{item_id}/ocr")
def get_latest_ocr(
    item_id: str,
    user: dict = Depends(get_current_user),
) -> dict:
    """Latest OCR job for an owned item. 404 when no job has been
    created — matches the convention used by `/items/{id}/jobs` callers."""
    if not _is_uuid(item_id):
        raise HTTPException(status_code=400, detail="Invalid id")

    sb = get_supabase_admin()
    if not _owner_check_item(sb, item_id, user["id"]):
        raise HTTPException(status_code=404, detail="Item not found")

    from app.library.ocr import OcrJobError, get_latest_job_for_item

    try:
        job = get_latest_job_for_item(sb, item_id, user_id=user["id"])
    except OcrJobError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc
    if job is None:
        raise HTTPException(status_code=404, detail="No OCR job for this item")
    return {"job": job}


@router.get("/ocr/jobs/{job_id}")
def get_ocr_job(
    job_id: str,
    user: dict = Depends(get_current_user),
) -> dict:
    """Owner-scoped single-job read. RLS would also enforce this, but
    the API filters explicitly so the response is consistent regardless
    of which Supabase client wrote the row (service role bypasses RLS)."""
    if not _is_uuid(job_id):
        raise HTTPException(status_code=400, detail="Invalid id")

    sb = get_supabase_admin()

    from app.library.ocr import OcrJobError, get_job_by_id

    try:
        job = get_job_by_id(sb, job_id, user_id=user["id"])
    except OcrJobError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc
    if job is None:
        raise HTTPException(status_code=404, detail="OCR job not found")
    return {"job": job}

