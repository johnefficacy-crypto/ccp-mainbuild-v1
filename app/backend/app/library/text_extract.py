"""Personal-library PDF text extraction (PR2), resumable (ELIG-EXTRACT-1).

Runs synchronously inside the request handler (admin documents are also
picked up by ``text_extract_worker``). The flow is:

1. `enqueue_text_extract_job(sb, document_id)` is called either at
   `complete-upload` time (for PDFs) or lazily from
   `POST /library/items/{id}/process-text`.  Idempotent: returns the
   existing queued/running job when one exists.
2. `run_text_extract_job(sb, job_id, user_id=...)` atomically claims the
   queued/failed job, downloads the PDF from storage and extracts page text
   (pypdf ``page.extract_text()``, stripped) for at most
   ``EXTRACT_TIMEOUT_SECONDS``.
   * Whole document in that run: the page rows are swapped and the job and
     document finalized in one transaction (``finalize_document_extraction``,
     migration 202) — `processing` → `processed` / `failed`.
   * Out of time part-way: the pages finished so far are upserted
     (``store_document_extraction_pages``, migration 320) and the SAME job
     goes back to ``queued`` with ``metrics.next_page``; the document stays
     ``processing``. The next run claims it, reopens the PDF, starts at the
     first page not yet stored and iterates from there; the run that stores
     the last page finalizes the job and the document.
   * Out of time before one new page: the job fails ``extract_timeout``
     (pages from earlier runs are kept, ``likely_needs_ocr`` is false, no
     OCR hand-off). ``requeue_text_extract`` puts it back in the queue.

Hard rules
----------
* Service re-verifies ownership (defense in depth — API already checks).
* Single active text_extract job per document is enforced by a partial
  unique index (migration 113); we still treat any conflict as 409.
* Page rows are written transactionally per batch (RPCs above) so a parser
  crash mid-batch never leaves a half-written batch.
* Hard per-run wall-clock cap (`EXTRACT_TIMEOUT_SECONDS`) and page cap
  (`MAX_EXTRACT_PAGES`) — both bounded in-process, no threads, no signals.
"""
from __future__ import annotations

import io
import logging
import time
from typing import Any

from fastapi import HTTPException

from app.core.config import get_settings
from app.scraping.fetcher import parse_pdf_pages  # noqa: F401  patch target

logger = logging.getLogger("career_copilot.library.text_extract")

PARSER_ENGINE = "pypdf"
PARSER_VERSION = "app-library-text-extract-v1"
MAX_EXTRACT_PAGES = 500
EXTRACT_TIMEOUT_SECONDS = 30


# ─── Storage download (reuses the PR1 helper, but unwraps the None case) ─────


def _download_object(sb, bucket: str, path: str) -> bytes:
    """Fetch the object or raise. The PR1 `_try_download_bytes` helper
    swallows storage errors and returns ``None``; for extraction we cannot
    proceed without bytes, so we re-raise as a typed error."""
    try:
        data = sb.storage.from_(bucket).download(path)
    except Exception as exc:  # noqa: BLE001
        logger.warning("text-extract storage download failed for %s/%s: %s", bucket, path, exc)
        raise _ExtractError("download_failed", f"storage download failed: {exc}") from exc
    if data is None:
        raise _ExtractError("storage_object_missing", "storage returned no bytes")
    return bytes(data)


# ─── Internal error type ─────────────────────────────────────────────────────


class _ExtractError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class ExtractConflict(Exception):
    """Raised when another process already claimed the job (or no such
    queued job exists). API layer maps this to HTTP 409."""


# ─── Job lifecycle ───────────────────────────────────────────────────────────


def _select_active_job(sb, document_id: str) -> dict | None:
    rows = (
        sb.table("document_processing_jobs")
        .select("*")
        .eq("document_id", document_id)
        .eq("job_type", "text_extract")
        .in_("status", ["queued", "running"])
        .limit(1)
        .execute()
        .data
        or []
    )
    return rows[0] if rows else None


def enqueue_text_extract_job(sb, document_id: str) -> dict[str, Any]:
    """Insert a queued text_extract job for the document, or return the
    existing active job if one is already queued/running.

    Returns ``{"job": <row>, "enqueued": bool}``.

    Concurrent callers can both see "no active job" and both attempt the
    insert; the partial unique index in migration 113 then raises a
    unique-violation on the losing side. We catch that and re-query so
    the loser sees the winner's row instead of bubbling a 500.
    """
    existing = _select_active_job(sb, document_id)
    if existing:
        return {"job": existing, "enqueued": False}

    payload = {
        "document_id": document_id,
        "job_type": "text_extract",
        "status": "queued",
        "attempt_count": 0,
        "parser_engine": PARSER_ENGINE,
        "parser_version": PARSER_VERSION,
        "metrics": {},
    }
    try:
        inserted = sb.table("document_processing_jobs").insert(payload).execute().data or []
    except Exception as exc:  # noqa: BLE001
        # supabase-py surfaces the unique-violation as APIError; rather
        # than couple to that import, refetch and only re-raise if the
        # losing-race assumption is wrong.
        raced = _select_active_job(sb, document_id)
        if raced is not None:
            return {"job": raced, "enqueued": False}
        logger.exception("text-extract enqueue failed for doc=%s", document_id)
        raise _ExtractError("enqueue_failed", str(exc)) from exc
    if not inserted:
        raise _ExtractError("enqueue_failed", "could not enqueue text_extract job")
    return {"job": inserted[0], "enqueued": True}


def _claim_job(sb, job_id: str) -> dict | None:
    """Atomic claim. Translates to:
       UPDATE document_processing_jobs
          SET status='running', started_at=now(), attempt_count = attempt_count + 1
        WHERE id = $1 AND status IN ('queued','failed')
       RETURNING *;
    via PostgREST. Returns ``None`` if no row matched (someone else won
    the race, or the job is already running/succeeded)."""
    # PostgREST does not expose `attempt_count = attempt_count + 1`
    # arithmetic, so we read first to get the current attempt, then
    # perform a conditional update keyed on (id, status). The status
    # predicate makes the increment race-safe — only one writer can win
    # the transition out of 'queued'/'failed'.
    current = (
        sb.table("document_processing_jobs")
        .select("attempt_count")
        .eq("id", job_id)
        .limit(1)
        .execute()
        .data
        or []
    )
    if not current:
        return None
    next_attempt = int(current[0].get("attempt_count") or 0) + 1
    claimed = (
        sb.table("document_processing_jobs")
        .update({
            "status": "running",
            "attempt_count": next_attempt,
            "started_at": _now_iso(),
        })
        .eq("id", job_id)
        .in_("status", ["queued", "failed"])
        .execute()
        .data
        or []
    )
    return claimed[0] if claimed else None


def _now_iso() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat()


# ─── Page extraction ─────────────────────────────────────────────────────────


def _monotonic() -> float:
    """The wall clock the per-run budget is measured on (patched by tests)."""
    return time.monotonic()


def _count_pdf_pages(raw_bytes: bytes) -> int:
    """Cheap raw page count; doesn't extract text. Used on the fallback path
    so we can compute `empty_page_count = page_count - extracted_page_count`
    when the text-only parser drops empty pages."""
    try:
        from pypdf import PdfReader  # type: ignore
    except Exception:  # noqa: BLE001
        return 0
    try:
        return len(PdfReader(io.BytesIO(raw_bytes)).pages)
    except Exception as exc:  # noqa: BLE001
        logger.warning("text-extract pdf open failed: %s", exc)
        return 0


def _open_pdf_pages(raw_bytes: bytes):
    """The PDF's page sequence (``PdfReader.pages``, indexable, parsed
    lazily), or ``None`` when pypdf cannot open the bytes. ``None`` sends the
    run down the single-shot ``parse_pdf_pages`` fallback (test fixtures that
    are not real PDFs)."""
    try:
        from pypdf import PdfReader  # type: ignore

        return PdfReader(io.BytesIO(raw_bytes)).pages
    except Exception:  # noqa: BLE001
        return None


def _page_row(page_number: int, text: str | None) -> dict[str, Any]:
    """One ``document_pages`` row: ``page.extract_text()``, stripped — the
    same text ``packs/server_text.py`` writes to ``<year>.server.txt``."""
    cleaned = (text or "").strip()
    if not cleaned:
        return {"page_number": page_number, "text_content": "", "char_count": 0,
                "extraction_status": "empty", "metadata": {}}
    return {"page_number": page_number, "text_content": cleaned, "char_count": len(cleaned),
            "extraction_status": "extracted", "metadata": {}}


def _extract_pages(pages, *, start_page: int, last_page: int, deadline: float) -> tuple[list[dict[str, Any]], bool]:
    """Extract pages ``start_page..last_page`` (1-based) in order, opening
    each page by index so a resumed run never re-parses earlier pages.
    Returns ``(rows, out_of_time)``: ``out_of_time`` is True when the budget
    ran out before ``last_page``; every page finished before that is kept.

    The deadline is checked between pages; a page that blocks
    ``extract_text()`` can still overrun by one page's worth of work (no
    threads, no signals)."""
    rows: list[dict[str, Any]] = []
    for number in range(start_page, last_page + 1):
        if _monotonic() > deadline:
            return rows, True
        try:
            text = pages[number - 1].extract_text() or ""
        except Exception as exc:  # noqa: BLE001
            logger.warning("text-extract pdf page %s extract failed: %s", number, exc)
            text = ""
        rows.append(_page_row(number, text))
    return rows, False


def _stored_pages(sb, document_id: str) -> list[dict[str, Any]]:
    return (
        sb.table("document_pages")
        .select("page_number, extraction_status, char_count")
        .eq("document_id", document_id)
        .limit(10000)
        .execute()
        .data
        or []
    )


def _resume_point(sb, document_id: str, job: dict[str, Any]) -> tuple[int, list[dict[str, Any]]]:
    """``(start_page, stored_rows)`` for this run.

    A job that an earlier run left part-way carries ``metrics.next_page``;
    that run's pages are in ``document_pages`` (written in the same
    transaction as the metrics). The run continues from the first page not
    yet stored, counting from page 1 — the table, not the marker, decides.
    Any other job (new upload, re-extract, failed job with no progress)
    starts at page 1 and replaces the document's pages."""
    marker = (job.get("metrics") or {}).get("next_page")
    if not isinstance(marker, int) or marker <= 1:
        return 1, []
    stored = _stored_pages(sb, document_id)
    numbers = {int(r["page_number"]) for r in stored}
    start = 1
    while start in numbers:
        start += 1
    if start == 1:
        return 1, []
    return start, [r for r in stored if int(r["page_number"]) < start]


def _page_counts(rows: list[dict[str, Any]]) -> dict[str, int]:
    return {
        "stored": len(rows),
        "extracted": sum(1 for r in rows if r.get("extraction_status") == "extracted"),
        "empty": sum(1 for r in rows if r.get("extraction_status") == "empty"),
        "chars": sum(int(r.get("char_count") or 0) for r in rows),
    }


def _carry_progress(job: dict[str, Any]) -> dict[str, Any]:
    """The resume marker of a job an earlier run left part-way, if any."""
    metrics = job.get("metrics") or {}
    marker = metrics.get("next_page")
    if isinstance(marker, int) and marker > 1:
        return {"next_page": marker, "runs": int(metrics.get("runs") or 1)}
    return {}


def _ocr_signal(counts: dict[str, int]) -> bool:
    """Mostly-empty pages among the pages actually read. Never true when no
    page was read (a timeout before the first page says nothing about OCR)."""
    return bool(counts["stored"] > 0 and counts["empty"] / counts["stored"] >= 0.5)


def _fallback_batch(raw_bytes: bytes, deadline: float) -> dict[str, Any]:
    """pypdf cannot open the bytes: one ``parse_pdf_pages`` call, all or
    nothing, as before resumption. ``parse_pdf_pages`` drops empty pages, so
    the empty count comes from the raw page count."""
    page_count = _count_pdf_pages(raw_bytes)
    texts = list(parse_pdf_pages(raw_bytes) or [])
    timed_out = _monotonic() > deadline
    truncated = not timed_out and len(texts) > MAX_EXTRACT_PAGES
    rows = [] if timed_out else [_page_row(n, t) for n, t in enumerate(texts[:MAX_EXTRACT_PAGES], start=1)]
    counts = _page_counts(rows)
    empty = max(page_count - counts["extracted"], 0) if page_count else counts["empty"]
    return {
        "rows": rows, "single_run": True, "complete": True, "timed_out": timed_out,
        "stalled": False, "start_page": 1,
        "metrics": {
            "page_count": page_count,
            "stored_page_count": counts["stored"],
            "extracted_page_count": counts["extracted"],
            "empty_page_count": empty,
            "char_count": counts["chars"],
            "likely_needs_ocr": bool(not timed_out and page_count > 0 and empty / page_count >= 0.5),
            "truncated": truncated,
            "page_cap": MAX_EXTRACT_PAGES,
            "timed_out": timed_out,
        },
    }


def _resumable_batch(sb, document_id: str, job: dict[str, Any], pdf_pages, deadline: float) -> dict[str, Any]:
    """One run of a resumable extraction: from the first page not yet stored
    to the last page (``page_count``, or ``MAX_EXTRACT_PAGES`` — truncated as
    before), until the budget runs out.

    ``complete``: every page up to the last one is stored after this batch.
    ``single_run``: complete and started at page 1 — the golden path, finalized
    by replace-all. ``stalled``: out of time before one new page."""
    page_count = len(pdf_pages)
    last_page = min(page_count, MAX_EXTRACT_PAGES)
    start, before = _resume_point(sb, document_id, job)
    rows, out_of_time = _extract_pages(pdf_pages, start_page=start, last_page=last_page, deadline=deadline)
    counts = _page_counts(before + rows)
    complete = not out_of_time
    metrics: dict[str, Any] = {
        "page_count": page_count,
        "stored_page_count": counts["stored"],
        "extracted_page_count": counts["extracted"],
        "empty_page_count": counts["empty"],
        "char_count": counts["chars"],
        "likely_needs_ocr": _ocr_signal(counts),
        "truncated": page_count > MAX_EXTRACT_PAGES,
        "page_cap": MAX_EXTRACT_PAGES,
        "timed_out": False,
    }
    single_run = complete and start == 1
    stalled = out_of_time and not rows
    if not single_run:
        metrics.update({
            "runs": int(_carry_progress(job).get("runs") or 0) + 1,
            "run_start_page": start,
            "run_stored_page_count": len(rows),
        })
        if not complete:
            metrics["next_page"] = start + len(rows)
    if stalled:
        metrics["timed_out"] = True
        metrics["likely_needs_ocr"] = False
        if start == 1:
            metrics.pop("next_page", None)
            metrics.pop("runs", None)
    return {"rows": rows, "single_run": single_run, "complete": complete, "timed_out": False,
            "stalled": stalled, "start_page": start, "metrics": metrics}


def _update_job(sb, job_id: str, patch: dict[str, Any], *, guard_running: bool = False) -> None:
    # guard_running=True mirrors the RPC's own `status='running' FOR UPDATE` guard so
    # a duplicate/concurrent finalize can't clobber an already-terminal job to 'failed'.
    q = sb.table("document_processing_jobs").update(patch).eq("id", job_id)
    if guard_running:
        q = q.eq("status", "running")
    q.execute()


def _update_doc(sb, document_id: str, status: str) -> None:
    # Conditional write: never overwrite 'archived' with a runner terminal state.
    # An archived document must stay archived even if the runner finishes later.
    sb.table("document_assets").update({"status": status}).eq(
        "id", document_id
    ).neq("status", "archived").execute()


def _fail(sb, *, job_id: str, document_id: str, code: str, message: str,
          metrics: dict | None = None) -> None:
    _update_job(sb, job_id, {
        "status": "failed",
        "finished_at": _now_iso(),
        "error_code": code,
        "error_message": message,
        "metrics": metrics or {},
    }, guard_running=True)
    _update_doc(sb, document_id, "failed")


# ─── Public API ──────────────────────────────────────────────────────────────


def run_text_extract_job(
    sb, job_id: str, *, user_id: str | None, admin_scope: str | None = None
) -> dict[str, Any]:
    """Claim and execute a queued/failed text_extract job. Returns the
    final job + document rows. Raises ``ExtractConflict`` if another
    runner already claimed it.

    Pass ``admin_scope='admin_exam_intelligence'`` for service-owned documents
    (``owner_user_id IS NULL``). In that case ownership is verified by
    ``scope`` rather than ``owner_user_id``.
    """
    claimed = _claim_job(sb, job_id)
    if not claimed:
        raise ExtractConflict("job is already running or not claimable")

    document_id = claimed["document_id"]

    # Re-verify ownership at the service layer (defense in depth).
    doc_rows = (
        sb.table("document_assets")
        .select("*")
        .eq("id", document_id)
        .limit(1)
        .execute()
        .data
        or []
    )
    if not doc_rows:
        _fail(sb, job_id=job_id, document_id=document_id,
              code="document_missing", message="document_assets row missing")
        raise _ExtractError("document_missing", "document not found")
    doc = doc_rows[0]
    if admin_scope:
        # Admin-scope execution: validate by scope, not owner.
        if doc.get("scope") != admin_scope:
            _fail(sb, job_id=job_id, document_id=document_id,
                  code="scope_mismatch",
                  message=f"expected scope={admin_scope!r} but got {doc.get('scope')!r}")
            raise _ExtractError("scope_mismatch", "scope check failed")
    else:
        if doc.get("owner_user_id") != user_id:
            _fail(sb, job_id=job_id, document_id=document_id,
                  code="ownership_mismatch", message="document not owned by caller")
            raise _ExtractError("ownership_mismatch", "ownership check failed")
    if doc.get("mime_type") != "application/pdf":
        _fail(sb, job_id=job_id, document_id=document_id,
              code="unsupported_mime", message=f"mime_type={doc.get('mime_type')}")
        raise _ExtractError("unsupported_mime", "only PDFs are supported")
    if doc.get("status") == "archived":
        _fail(sb, job_id=job_id, document_id=document_id,
              code="archived", message="document is archived")
        raise _ExtractError("archived", "document is archived")

    # Size recheck (defends against the row being updated post-upload).
    max_bytes = get_settings().LIBRARY_MAX_UPLOAD_MB * 1024 * 1024
    if (doc.get("file_size_bytes") or 0) > max_bytes:
        _fail(sb, job_id=job_id, document_id=document_id,
              code="file_too_large_for_extract",
              message=f"file_size_bytes={doc.get('file_size_bytes')} exceeds cap")
        raise _ExtractError("file_too_large_for_extract", "file too large for extraction")

    _update_doc(sb, document_id, "processing")

    t0 = _monotonic()
    deadline = t0 + EXTRACT_TIMEOUT_SECONDS
    # Progress an earlier run of this job left behind; kept on every failure
    # below so a retry of the same job resumes instead of starting over.
    carry = _carry_progress(claimed)
    try:
        raw_bytes = _download_object(sb, doc["storage_bucket"], doc["storage_path"])
    except _ExtractError as exc:
        _fail(sb, job_id=job_id, document_id=document_id,
              code=exc.code, message=exc.message,
              metrics={"duration_ms": int((_monotonic() - t0) * 1000), **carry})
        raise

    bytes_processed = len(raw_bytes)

    try:
        pdf_pages = _open_pdf_pages(raw_bytes)
        if pdf_pages is None:
            batch = _fallback_batch(raw_bytes, deadline)
        else:
            batch = _resumable_batch(sb, document_id, claimed, pdf_pages, deadline)
    except Exception as exc:  # noqa: BLE001  defensive: pypdf can raise
        logger.exception("text-extract parser crashed")
        _fail(sb, job_id=job_id, document_id=document_id,
              code="parser_crash", message=str(exc),
              metrics={
                  "duration_ms": int((_monotonic() - t0) * 1000),
                  "bytes_processed": bytes_processed,
                  **carry,
              })
        raise _ExtractError("parser_crash", str(exc)) from exc

    rows = batch["rows"]
    duration_ms = int((_monotonic() - t0) * 1000)
    metrics = {**batch["metrics"], "bytes_processed": bytes_processed, "duration_ms": duration_ms}
    page_count = metrics.get("page_count", 0)
    likely_needs_ocr = bool(metrics.get("likely_needs_ocr"))

    if batch["stalled"]:
        # Out of time before finishing a single new page: a failure, but not
        # evidence that the PDF has no text — likely_needs_ocr stays false
        # and nothing is handed to OCR. Pages from earlier runs are kept.
        _fail(sb, job_id=job_id, document_id=document_id,
              code="extract_timeout",
              message=(f"exceeded {EXTRACT_TIMEOUT_SECONDS}s wall-clock cap before finishing "
                       f"page {batch['start_page']}"),
              metrics=metrics)
        return _final_rows(sb, job_id, document_id)

    terminal_status = "failed" if batch["timed_out"] else "succeeded"
    error_code = "extract_timeout" if batch["timed_out"] else None
    error_message = f"exceeded {EXTRACT_TIMEOUT_SECONDS}s wall-clock cap" if batch["timed_out"] else None

    if batch["single_run"]:
        # The whole document in one run: atomic replace-all finalization via
        # the migration-202 RPC (page swap + job update + document status
        # flip in one transaction), exactly as before resumption existed.
        rpc_name = "finalize_document_extraction"
        rpc_params = {
            "p_job_id": job_id,
            "p_document_id": document_id,
            "p_pages": rows,
            "p_status": terminal_status,
            "p_error_code": error_code,
            "p_error_message": error_message,
            "p_metrics": metrics,
            "p_parser_engine": PARSER_ENGINE,
            "p_parser_version": PARSER_VERSION,
        }
    else:
        # A run of a multi-run document (migration 320): upsert this batch,
        # replacing old pages only when the run started at page 1; requeue the
        # job with its progress, or finalize it on the last batch.
        rpc_name = "store_document_extraction_pages"
        rpc_params = {
            "p_job_id": job_id,
            "p_document_id": document_id,
            "p_pages": rows,
            "p_replace": batch["start_page"] == 1,
            "p_complete": batch["complete"],
            "p_status": "succeeded",
            "p_error_code": None,
            "p_error_message": None,
            "p_metrics": metrics,
            "p_parser_engine": PARSER_ENGINE,
            "p_parser_version": PARSER_VERSION,
        }
    _fail_metrics = {"duration_ms": duration_ms, "bytes_processed": bytes_processed,
                     "page_count": page_count, **carry}
    try:
        result = sb.rpc(rpc_name, rpc_params).execute()
    except Exception as exc:  # noqa: BLE001
        logger.exception("text-extract %s RPC failed", rpc_name)
        _fail(sb, job_id=job_id, document_id=document_id,
              code="page_write_failed", message=str(exc), metrics=_fail_metrics)
        raise _ExtractError("page_write_failed", str(exc)) from exc

    rpc_data = result.data or {}
    if not rpc_data.get("ok"):
        reason = rpc_data.get("reason", "unknown")
        if reason == "document_archived":
            _fail(sb, job_id=job_id, document_id=document_id,
                  code="document_archived",
                  message="document was archived while extraction was running",
                  metrics=_fail_metrics)
            raise _ExtractError("document_archived",
                                 "document was archived while extraction was running")
        _fail(sb, job_id=job_id, document_id=document_id,
              code="finalize_failed",
              message=f"{rpc_name} returned: {rpc_data}",
              metrics=_fail_metrics)
        raise _ExtractError("finalize_failed", f"{rpc_name} returned: {rpc_data}")

    # PR3: if pypdf produced mostly-empty pages, hand the item off to
    # the OCR control surface — only once the document is complete and
    # succeeded, never for a partial run or a timeout. Best-effort: a failure
    # here must never rewrite the text-extract outcome above. The OCR module's
    # `auto_enqueue_from_text_extract` swallows ocr-side errors and
    # returns ``None``; we still wrap in a try/except for paranoia.
    if batch["complete"] and terminal_status == "succeeded" and likely_needs_ocr and user_id is not None:
        try:
            from app.library.ocr import auto_enqueue_from_text_extract

            auto_enqueue_from_text_extract(sb, item_id=document_id, user_id=user_id)
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "ocr auto-enqueue raised after text-extract success: %s", exc
            )

    return _final_rows(sb, job_id, document_id)


def _final_rows(sb, job_id: str, document_id: str) -> dict[str, Any]:
    final_job = (
        sb.table("document_processing_jobs")
        .select("*")
        .eq("id", job_id)
        .limit(1)
        .execute()
        .data
        or [None]
    )[0]
    final_doc = (
        sb.table("document_assets")
        .select("*")
        .eq("id", document_id)
        .limit(1)
        .execute()
        .data
        or [None]
    )[0]
    return {"job": final_job, "document": final_doc}


def run_text_extract_for_document(sb, document_id: str, *, user_id: str | None, admin_scope: str | None = None) -> dict[str, Any]:
    """Find the latest queued/failed text_extract job for the document
    (or lazily enqueue one if no active job exists), then delegate to
    ``run_text_extract_job``. This handles PR1-era uploads that never
    had a job auto-enqueued."""
    active = (
        sb.table("document_processing_jobs")
        .select("*")
        .eq("document_id", document_id)
        .eq("job_type", "text_extract")
        .in_("status", ["queued", "running"])
        .order("created_at", desc=True)
        .limit(1)
        .execute()
        .data
        or []
    )
    if active:
        job = active[0]
        if job.get("status") == "running":
            raise ExtractConflict("a text_extract job is already running")
    else:
        job = enqueue_text_extract_job(sb, document_id)["job"]
    return run_text_extract_job(sb, job["id"], user_id=user_id, admin_scope=admin_scope)


def requeue_text_extract(sb, document_id: str) -> dict[str, Any]:
    """Queue the document's extraction again (ELIG-EXTRACT-1 retry).

    * an active (queued/running) job is returned unchanged;
    * a latest job that FAILED goes back to ``queued`` as the same job — its
      ``metrics.next_page`` marker is kept, so the next run resumes from the
      first page not yet stored instead of page 1;
    * otherwise (no job, or the latest succeeded) a new job is enqueued.

    The document goes back to ``processing`` (never out of ``archived``) so
    readers that drive extraction see it as pending.
    Returns ``{"job": <row>, "requeued": bool}``."""
    active = _select_active_job(sb, document_id)
    if active is not None:
        job, requeued = active, False
    else:
        latest = (
            sb.table("document_processing_jobs")
            .select("*")
            .eq("document_id", document_id)
            .eq("job_type", "text_extract")
            .order("created_at", desc=True)
            .limit(1)
            .execute()
            .data
            or []
        )
        job = None
        if latest and latest[0].get("status") == "failed":
            updated = (
                sb.table("document_processing_jobs")
                .update({"status": "queued", "finished_at": None,
                         "error_code": None, "error_message": None})
                .eq("id", latest[0]["id"])
                .eq("status", "failed")
                .execute()
                .data
                or []
            )
            job = updated[0] if updated else None
        if job is None:
            job = enqueue_text_extract_job(sb, document_id)["job"]
        requeued = True
    sb.table("document_assets").update({"status": "processing"}).eq(
        "id", document_id
    ).neq("status", "archived").execute()
    return {"job": job, "requeued": requeued}


# ─── HTTPException translation (used by API layer) ───────────────────────────


def extract_error_to_http(exc: Exception) -> HTTPException:
    if isinstance(exc, ExtractConflict):
        return HTTPException(status_code=409, detail=str(exc))
    if isinstance(exc, _ExtractError):
        return HTTPException(status_code=400, detail={"code": exc.code, "message": exc.message})
    return HTTPException(status_code=500, detail="text extraction failed")
