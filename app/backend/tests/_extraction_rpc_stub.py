"""In-memory ports of the text-extraction write RPCs, for test stubs.

* ``finalize_document_extraction`` (migration 202): replace-all + finalize.
* ``store_document_extraction_pages`` (migration 320): one batch of a
  resumable extraction — optional replace, upsert by page_number, then either
  finalize or put the job back in the queue.

Only the gates the Python callers depend on are ported; the SQL itself is
proved by ``app/supabase/tests/regression_320_elig_extract_1.sql``.
"""
from __future__ import annotations

from typing import Any
from uuid import uuid4

EXTRACTION_RPCS = ("finalize_document_extraction", "store_document_extraction_pages")


def _locked(db: dict[str, list[dict]], params: dict[str, Any]) -> tuple[dict | None, dict | None]:
    doc_id, job_id = params["p_document_id"], params["p_job_id"]
    doc = next((d for d in db.get("document_assets", []) if str(d.get("id")) == str(doc_id)), None)
    if doc is None:
        return None, {"ok": False, "reason": "document_missing"}
    if doc.get("status") == "archived":
        return None, {"ok": False, "reason": "document_archived"}
    job = next((j for j in db.get("document_processing_jobs", [])
                if str(j.get("id")) == str(job_id) and str(j.get("document_id")) == str(doc_id)
                and j.get("job_type") == "text_extract" and j.get("status") == "running"), None)
    if job is None:
        return None, {"ok": False, "reason": "job_not_found_or_not_running"}
    return job, None


def _write_pages(db: dict[str, list[dict]], params: dict[str, Any], *, replace: bool) -> None:
    doc_id = params["p_document_id"]
    pages = db.setdefault("document_pages", [])
    if replace:
        pages[:] = [p for p in pages if str(p.get("document_id")) != str(doc_id)]
    for row in params.get("p_pages") or []:
        existing = next((p for p in pages if str(p.get("document_id")) == str(doc_id)
                         and p.get("page_number") == row["page_number"]), None)
        values = {
            "text_content": row.get("text_content", ""), "char_count": row.get("char_count", 0),
            "extraction_status": row.get("extraction_status", "extracted"),
            "parser_engine": params.get("p_parser_engine"), "parser_version": params.get("p_parser_version"),
            "metadata": row.get("metadata") or {},
        }
        if existing is not None:
            existing.update(values)
        else:
            pages.append({"id": str(uuid4()), "document_id": doc_id, "page_number": row["page_number"], **values})


def _finalize(db: dict[str, list[dict]], job: dict, params: dict[str, Any]) -> None:
    status = params.get("p_status") or "succeeded"
    job.update({"status": status, "finished_at": "now", "error_code": params.get("p_error_code"),
                "error_message": params.get("p_error_message"), "metrics": params.get("p_metrics") or {}})
    for doc in db.get("document_assets", []):
        if str(doc.get("id")) == str(params["p_document_id"]) and doc.get("status") != "archived":
            doc["status"] = "processed" if status == "succeeded" else "failed"


def extraction_rpc(db: dict[str, list[dict]], name: str, params: dict[str, Any]) -> dict[str, Any]:
    job, refused = _locked(db, params)
    if refused is not None:
        return refused
    if name == "finalize_document_extraction":
        _write_pages(db, params, replace=True)
        _finalize(db, job, params)
        return {"ok": True}
    if name != "store_document_extraction_pages":
        raise KeyError(name)
    _write_pages(db, params, replace=bool(params.get("p_replace")))
    if params.get("p_complete"):
        _finalize(db, job, params)
    else:
        job.update({"status": "queued", "finished_at": None, "error_code": None, "error_message": None,
                    "metrics": params.get("p_metrics") or {}})
    stored = sum(1 for p in db.get("document_pages", [])
                 if str(p.get("document_id")) == str(params["p_document_id"]))
    return {"ok": True, "stored_page_count": stored}
