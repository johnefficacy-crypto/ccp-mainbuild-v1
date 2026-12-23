"""Pack importer (ELIG-3 L3): stage -> evidence check -> commit -> review.

Trust boundaries (pinned by tests/exam_intelligence/test_registry_actions.py):

  * reachable only from ``api/admin_exam_eligibility_packs.py``, whose routes
    require ``exam_eligibility.manage``; no scraper / runner / gateway imports it;
  * nothing here promotes anything by writing a status: every rule, cycle and
    document reaches ``verified`` only through the four review RPCs
    (migrations 257 / 261 / 315, re-created with ``p_review_mode`` in 318);
  * a pack's rules are written only by ``commit_eligibility_pack`` (318), in one
    transaction, as drafts authored by the caller;
  * the whole pack is linted before anything is stored, and an import becomes
    ``ready`` only after every evidence quote has been found on its cited
    page(s) of the SERVER's extraction of the uploaded PDF. The repository text
    is never a fallback for that check.
"""
from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from pydantic import ValidationError

from app.common.pagination import in_chunks
from app.exam_eligibility.packs.linter import REPO_ROOT, SourceFiles, lint_pack, read_sources
from app.exam_eligibility.packs.models import Pack
from app.exam_eligibility.packs.text import WHITESPACE_NORMALISED, quote_match, quote_on_pages
from app.exam_eligibility.value_json import rule_discriminator

logger = logging.getLogger("career_copilot.exam_eligibility.packs.importer")

TABLE = "eligibility_pack_imports"
LIVE_STATUSES = ("staged", "awaiting_extraction", "ready", "committed")
UNCOMMITTED_STATUSES = ("staged", "awaiting_extraction", "ready", "failed")
REVIEW_MODES = ("single_operator", "two_person")
# Extraction job errors that are a stall, not a failed extraction: a timeout
# before one new page (retry resumes it) and the worker's transient codes.
STALL_ERROR_CODES = ("extract_timeout",)
_IMPORT_SELECT = (
    "id, exam_id, exam_cycle_id, pack_sha256, pdf_sha256, document_id, status, pack, report, "
    "created_by, created_at, updated_at, committed_at"
)
_CYCLE_RULE_COLS = (
    "id, exam_cycle_id, stream_id, scope, rule_type, value_num, value_text, value_json, "
    "is_knockout, reviewer_status, pack_import_id, evidence_quote, evidence_verified_at, "
    "source_page_start, source_page_end, created_by, verified_by"
)
_BASELINE_RULE_COLS = _CYCLE_RULE_COLS.replace("exam_cycle_id", "exam_id")
_RULE_TABLE = {"cycle": "exam_cycle_stream_eligibility", "baseline": "exam_eligibility_rules"}
_RULE_RPC = {"cycle": "review_exam_cycle_eligibility_rule", "baseline": "review_exam_eligibility_rule"}
_RULE_ENTITY = {"cycle": "exam_cycle_stream_eligibility", "baseline": "exam_eligibility_rule"}


class PackImportError(Exception):
    """A refusal the route turns into an HTTP error (``status``, ``detail``)."""

    def __init__(self, status: int, detail: Any):
        super().__init__(str(detail))
        self.status = status
        self.detail = detail


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _audit(sb, admin: dict, action: str, entity_type: str, entity_id: str, *,
           before: Any = None, after: Any = None) -> None:
    sb.table("admin_audit_logs").insert({
        "action": action, "entity_type": entity_type, "entity_id": entity_id,
        "actor_id": admin.get("id"), "actor_email": admin.get("email"),
        "old_value": before, "new_value": after, "notes": "admin_exam_eligibility",
    }).execute()


def _rows(query) -> list[dict[str, Any]]:
    return query.execute().data or []


def _load_import(sb, import_id: str) -> dict[str, Any]:
    rows = _rows(sb.table(TABLE).select(_IMPORT_SELECT).eq("id", import_id).limit(1))
    if not rows:
        raise PackImportError(404, "pack_import_not_found")
    return rows[0]


def _save_import(sb, imp: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    patch = {**patch, "updated_at": _now()}
    sb.table(TABLE).update(patch).eq("id", imp["id"]).execute()
    return {**imp, **patch}


def _pack_of(imp: dict[str, Any]) -> Pack:
    return Pack.model_validate(imp["pack"])


def _relaxation_identity(value_json: Any) -> tuple:
    v = value_json if isinstance(value_json, dict) else {}
    return (v.get("kind"), v.get("category"), v.get("qualification"), v.get("label"), v.get("region"))


def _row_identity(layer: str, row: dict[str, Any]) -> tuple:
    """The database's unique key for an existing rule row (stream by id).
    Migration 322 adds a relaxation's region and a cycle rule's discriminator."""
    stream = str(row["stream_id"]) if row.get("stream_id") else None
    if layer == "cycle" and row.get("rule_type") == "age_relaxation":
        return (stream, "age_relaxation", *_relaxation_identity(row.get("value_json")))
    disc = rule_discriminator(row.get("rule_type"), row.get("value_json")) if layer == "cycle" else ""
    return (stream, row.get("scope"), row.get("rule_type"), disc)


def _rule_brief(layer: str, row: dict[str, Any], action: str | None = None) -> dict[str, Any]:
    out = {"layer": layer, "id": str(row["id"]), "stream_id": row.get("stream_id"),
           "scope": row.get("scope"), "rule_type": row.get("rule_type"),
           "reviewer_status": row.get("reviewer_status")}
    if action:
        out["action"] = action
    return out


# ── stage ───────────────────────────────────────────────────────────────────

def _resolve_exam_and_cycle(sb, pack: Pack) -> tuple[dict[str, Any], dict[str, Any]]:
    exams = _rows(sb.table("exams").select("id, slug, name").eq("slug", pack.exam_slug).limit(5))
    if len(exams) != 1:
        raise PackImportError(422, {"error": "exam_not_resolved", "exam_slug": pack.exam_slug,
                                    "matches": len(exams)})
    exam = exams[0]
    cycles = _rows(
        sb.table("exam_cycles")
        .select("id, exam_id, cycle_name, year, status, reviewer_status, notification_date")
        .eq("exam_id", str(exam["id"])).eq("year", pack.cycle.year)
        .eq("cycle_name", pack.cycle.cycle_name).limit(5))
    if len(cycles) != 1:
        raise PackImportError(422, {"error": "cycle_not_resolved", "exam_slug": pack.exam_slug,
                                    "year": pack.cycle.year, "cycle_name": pack.cycle.cycle_name,
                                    "matches": len(cycles)})
    cycle = cycles[0]
    notified = str(cycle.get("notification_date") or "")[:10]
    if notified != pack.cycle.expected_notification_date:
        raise PackImportError(422, {
            "error": "notification_date_mismatch",
            "expected": pack.cycle.expected_notification_date, "cycle_has": notified or None,
            "message": "the cycle's notification_date must match the pack before it is imported"})
    return exam, cycle


def _exam_streams(sb, exam_id: str) -> dict[str, dict[str, Any]]:
    rows = _rows(sb.table("exam_streams").select("id, exam_id, stream_key, name, is_active, metadata")
                 .eq("exam_id", exam_id).limit(500))
    return {r["stream_key"]: r for r in rows}


def _find_document(sb, exam_id: str, cycle_id: str, pdf_sha256: str, document_kind: str) -> dict | None:
    rows = _rows(sb.table("document_assets")
                 .select("id, scope, status, content_hash, document_kind, source_kind, metadata")
                 .eq("content_hash", pdf_sha256).eq("scope", "admin_exam_intelligence").limit(20))
    for row in rows:
        meta = row.get("metadata") or {}
        if (row.get("status") != "archived" and row.get("document_kind") == document_kind
                and row.get("source_kind") == "official_archive"
                and str(meta.get("exam_id")) == exam_id and str(meta.get("exam_cycle_id")) == cycle_id):
            return row
    return None


def stage(
    sb,
    admin: dict,
    *,
    pack_bytes: bytes,
    pdf_bytes: bytes,
    pdf_filename: str,
    manifest_bytes: bytes | None = None,
    text_bytes: bytes | None = None,
    server_text_bytes: bytes | None = None,
    sources_root: Path | None = None,
) -> dict[str, Any]:
    """Lint, match the PDF to the manifest, register the PDF and store the
    import as ``awaiting_extraction``. Nothing reaches a rule table here."""
    from app.api.admin_exam_intel_documents import register_server_upload

    try:
        raw = json.loads(pack_bytes.decode("utf-8-sig"))
    except ValueError as exc:
        raise PackImportError(422, {"error": "pack_not_json", "message": str(exc)}) from exc
    try:
        pack = Pack.model_validate(raw)
    except ValidationError:
        report = lint_pack(raw, sources=SourceFiles(manifest_bytes, text_bytes, server_text_bytes))
        raise PackImportError(422, {"error": "pack_lint_failed", "report": report}) from None

    exam, cycle = _resolve_exam_and_cycle(sb, pack)
    exam_id, cycle_id = str(exam["id"]), str(cycle["id"])
    streams = _exam_streams(sb, exam_id)

    if manifest_bytes is None or text_bytes is None or server_text_bytes is None:
        on_disk, _ = read_sources(pack, sources_root or REPO_ROOT)
        # The server text on disk belongs to the manifest on disk: only use it
        # with that manifest, never beside an uploaded one.
        if server_text_bytes is None and manifest_bytes is None:
            server_text_bytes = on_disk.server_text
        manifest_bytes = manifest_bytes if manifest_bytes is not None else on_disk.manifest
        text_bytes = text_bytes if text_bytes is not None else on_disk.text
    lint = lint_pack(raw, sources=SourceFiles(manifest_bytes, text_bytes, server_text_bytes),
                     known_stream_keys=streams.keys())
    if not lint["ok"]:
        raise PackImportError(422, {"error": "pack_lint_failed", "report": lint})

    pdf_sha = _sha256(pdf_bytes)
    if pdf_sha != lint["manifest"]["pdf_sha256"]:
        raise PackImportError(422, {"error": "pdf_mismatch", "expected": lint["manifest"]["pdf_sha256"],
                                    "got": pdf_sha})

    pack_sha = _sha256(pack_bytes)
    same = _rows(sb.table(TABLE).select(_IMPORT_SELECT).eq("exam_cycle_id", cycle_id)
                 .eq("pack_sha256", pack_sha).in_("status", list(LIVE_STATUSES)).limit(1))
    if same:
        return {**view(same[0]), "existing": True}

    older = _rows(sb.table(TABLE).select("id, status").eq("exam_cycle_id", cycle_id)
                  .in_("status", list(UNCOMMITTED_STATUSES)).limit(200))
    for row in older:
        sb.table(TABLE).update({"status": "superseded", "updated_at": _now()}).eq("id", row["id"]).execute()

    document = _find_document(sb, exam_id, cycle_id, pdf_sha, pack.source.document_kind)
    if document is None:
        document = register_server_upload(
            sb, admin, exam_id=exam_id, exam_cycle_id=cycle_id,
            document_kind=pack.source.document_kind, title=pack.source.title,
            filename=pdf_filename or "notification.pdf", data=pdf_bytes,
            source_kind="official_archive")

    row = {
        "exam_id": exam_id, "exam_cycle_id": cycle_id, "pack_sha256": pack_sha,
        "pdf_sha256": pdf_sha, "document_id": str(document["id"]),
        "status": "awaiting_extraction", "pack": raw, "created_by": admin.get("id"),
        "report": {"lint": lint, "superseded_imports": [str(r["id"]) for r in older]},
    }
    inserted = _rows(sb.table(TABLE).insert(row))
    imp = inserted[0] if inserted else row
    _, summary = build_plan(sb, imp)
    imp = _save_import(sb, imp, {"report": {**imp["report"], "plan": summary}})
    _audit(sb, admin, "eligibility_pack.stage", "eligibility_pack_import", str(imp["id"]),
           after={"exam_id": exam_id, "exam_cycle_id": cycle_id, "pack_sha256": pack_sha,
                  "pdf_sha256": pdf_sha, "document_id": str(document["id"])})
    return {**view(imp), "existing": False}


# ── plan (dry run) ──────────────────────────────────────────────────────────

def build_plan(sb, imp: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """``(plan, summary)`` against the live rows: ``plan`` is what
    ``commit_eligibility_pack`` applies; ``summary`` is the dry-run report."""
    pack = _pack_of(imp)
    exam_id, cycle_id = str(imp["exam_id"]), str(imp["exam_cycle_id"])
    streams = _exam_streams(sb, exam_id)
    linked = {str(r["stream_id"]) for r in _rows(
        sb.table("exam_cycle_streams").select("exam_cycle_id, stream_id")
        .eq("exam_cycle_id", cycle_id).limit(500))}

    stream_ids: dict[str, str] = {}
    streams_create: list[dict[str, Any]] = []
    cycle_streams: list[dict[str, Any]] = []
    stream_summary: list[dict[str, Any]] = []
    for stream in pack.streams:
        existing = streams.get(stream.stream_key)
        if existing is not None:
            stream_ids[stream.stream_key] = str(existing["id"])
        elif stream.create_if_missing is not None:
            stream_ids[stream.stream_key] = str(uuid4())
            streams_create.append({"id": stream_ids[stream.stream_key], "stream_key": stream.stream_key,
                                   "name": stream.create_if_missing.name,
                                   "unit": stream.create_if_missing.unit})
        else:
            raise PackImportError(409, {"code": "STALE_IMPORT", "message":
                                        f"stream '{stream.stream_key}' no longer exists; stage the pack again"})
        cycle_streams.append({"stream_id": stream_ids[stream.stream_key],
                              "availability": stream.availability, "vacancy_count": stream.vacancy_count})
        stream_summary.append({
            "stream_key": stream.stream_key, "availability": stream.availability,
            "vacancy_count": stream.vacancy_count, "create": existing is None,
            "already_linked": existing is not None and str(existing["id"]) in linked})

    existing_rows = {
        "cycle": _rows(sb.table("exam_cycle_stream_eligibility").select(_CYCLE_RULE_COLS)
                       .eq("exam_cycle_id", cycle_id).limit(5000)),
        "baseline": _rows(sb.table("exam_eligibility_rules").select(_BASELINE_RULE_COLS)
                          .eq("exam_id", exam_id).limit(5000)),
    }
    by_identity = {layer: {_row_identity(layer, r): r for r in rows}
                   for layer, rows in existing_rows.items()}

    rules: list[dict[str, Any]] = []
    to_create: list[dict[str, Any]] = []
    to_replace: list[dict[str, Any]] = []
    superseded: list[dict[str, Any]] = []
    matched: set[str] = set()
    for rule in pack.rules:
        stream_id = stream_ids.get(rule.stream_key) if rule.stream_key else None
        probe = {"stream_id": stream_id, "scope": rule.scope, "rule_type": rule.rule_type,
                 "value_json": rule.value_json}
        old = by_identity[rule.layer].get(_row_identity(rule.layer, probe))
        brief = {"key": rule.key, "layer": rule.layer, "stream_key": rule.stream_key,
                 "scope": rule.scope, "rule_type": rule.rule_type}
        if old is None:
            to_create.append(brief)
        else:
            matched.add(str(old["id"]))
            to_replace.append({**brief, "id": str(old["id"]), "reviewer_status": old.get("reviewer_status")})
            if old.get("reviewer_status") == "verified":
                superseded.append({**_rule_brief(rule.layer, old, "replaced"), "key": rule.key})
        rules.append({
            "key": rule.key, "layer": rule.layer, "replace_id": str(old["id"]) if old else None,
            "stream_id": stream_id, "scope": rule.scope, "rule_type": rule.rule_type,
            "value_num": rule.value_num, "value_text": rule.value_text, "value_json": rule.value_json,
            "is_knockout": rule.is_knockout, "page_start": rule.page_start, "page_end": rule.page_end,
            "evidence_quote": rule.evidence_quote, "clause_ref": rule.clause_ref,
            "explainer": rule.explainer, "worked_example": rule.worked_example,
        })

    # Every verified rule of the cycle the pack does not carry is archived: after
    # a commit the cycle's verified rules are the pack's, once reviewed.
    archive = [{"layer": "cycle", "id": str(r["id"])} for r in existing_rows["cycle"]
               if r.get("reviewer_status") == "verified" and str(r["id"]) not in matched]
    superseded.extend(_rule_brief("cycle", r, "archived") for r in existing_rows["cycle"]
                      if r.get("reviewer_status") == "verified" and str(r["id"]) not in matched)

    plan = {
        "syllabus_document": {"document_type": pack.source.document_kind, "title": pack.source.title},
        "streams_create": streams_create, "cycle_streams": cycle_streams,
        "archive": archive, "rules": rules,
    }
    summary = {
        "rules_to_create": to_create, "rules_to_replace": to_replace,
        "streams": stream_summary, "verified_rules_superseded": superseded,
    }
    return plan, summary


# ── evidence check ──────────────────────────────────────────────────────────

def _document(sb, document_id: str) -> dict[str, Any] | None:
    rows = _rows(sb.table("document_assets")
                 .select("id, status, scope, title, original_filename, content_hash, page_count")
                 .eq("id", document_id).limit(1))
    return rows[0] if rows else None


def _server_pages(sb, document_id: str, numbers: set[int] | None = None) -> dict[int, str]:
    rows = _rows(sb.table("document_pages")
                 .select("page_number, text_content, extraction_status")
                 .eq("document_id", document_id).eq("extraction_status", "extracted").limit(10000))
    return {int(r["page_number"]): r.get("text_content") or "" for r in rows
            if numbers is None or int(r["page_number"]) in numbers}


def _latest_extract_job(sb, document_id: str) -> dict[str, Any] | None:
    rows = _rows(sb.table("document_processing_jobs")
                 .select("id, status, error_code, error_message, attempt_count, metrics, created_at")
                 .eq("document_id", document_id).eq("job_type", "text_extract")
                 .order("created_at", desc=True).limit(1))
    return rows[0] if rows else None


def check_evidence(pack: Pack, pages: dict[int, str]) -> list[dict[str, Any]]:
    """Rules whose quote is not on their cited page(s) of the server's pages."""
    failures: list[dict[str, Any]] = []
    for rule in pack.rules:
        missing = [n for n in range(rule.page_start, rule.page_end + 1) if n not in pages]
        if missing:
            failures.append({"key": rule.key, "page_start": rule.page_start, "page_end": rule.page_end,
                             "reason": "page_not_extracted", "pages": missing})
        elif not quote_on_pages(rule.evidence_quote, pages, rule.page_start, rule.page_end):
            failures.append({"key": rule.key, "page_start": rule.page_start, "page_end": rule.page_end,
                             "reason": "quote_not_found"})
    return failures


def whitespace_matches(pack: Pack, pages: dict[int, str]) -> list[dict[str, Any]]:
    """Rules whose quote is on its page(s) only once whitespace is ignored."""
    return [{"key": r.key, "page_start": r.page_start, "page_end": r.page_end, "match": WHITESPACE_NORMALISED}
            for r in pack.rules
            if quote_match(r.evidence_quote, pages, r.page_start, r.page_end) == WHITESPACE_NORMALISED]


def _progress(job: dict[str, Any] | None) -> dict[str, Any] | None:
    """Pages stored so far out of the PDF's page count, from the job's metrics."""
    metrics = (job or {}).get("metrics") or {}
    if "page_count" not in metrics:
        return None
    return {"pages_stored": int(metrics.get("stored_page_count") or 0),
            "page_count": int(metrics.get("page_count") or 0)}


def _extraction_failed(document: dict[str, Any] | None, job: dict[str, Any] | None) -> bool:
    """The server's extraction genuinely failed (parse error, unsupported or
    unreadable file, write failure): not pending, and not a timeout — a
    timeout is a stall the operator retries, never a reason to fail the pack."""
    from app.library.text_extract_worker import _TRANSIENT_ERROR_CODES

    if document is None or document.get("status") == "processing":
        return False
    stalls = (*STALL_ERROR_CODES, *_TRANSIENT_ERROR_CODES)
    return bool(job and job.get("status") == "failed" and job.get("error_code") not in stalls)


def refresh(sb, imp: dict[str, Any]) -> dict[str, Any]:
    """Move ``awaiting_extraction`` on once the server has extracted the PDF:
    every quote found -> ``ready``; any missing -> ``failed`` with the rule keys
    and pages; extraction itself failed -> ``failed`` with ``extraction_failed``.

    While the document is ``processing`` each read runs one more resumable
    extraction step (at most ``EXTRACT_TIMEOUT_SECONDS``) and reports progress
    (pages stored / page count). A FAILED extraction is not retried on a read:
    it is reported, and ``retry_extraction`` re-queues it."""
    if imp.get("status") != "awaiting_extraction":
        return imp
    from app.library import text_extract

    document_id = str(imp["document_id"])
    document = _document(sb, document_id)
    if document is not None and document.get("status") == "processing":
        try:
            text_extract.run_text_extract_for_document(
                sb, document_id, user_id=None, admin_scope="admin_exam_intelligence")
        except Exception as exc:  # noqa: BLE001 — extraction stays pending; reported below
            logger.info("pack import %s: extraction not complete: %s", imp["id"], exc)
        document = _document(sb, document_id)
    report = dict(imp.get("report") or {})
    if document is None or document.get("status") != "processed":
        job = _latest_extract_job(sb, document_id)
        report["extraction"] = {"document_status": (document or {}).get("status"), "checked_at": _now(),
                                "job": job, "progress": _progress(job)}
        if _extraction_failed(document, job):
            report["failures"] = [{"reason": "extraction_failed", "error_code": job.get("error_code"),
                                   "error_message": job.get("error_message")}]
            return _save_import(sb, imp, {"status": "failed", "report": report})
        return _save_import(sb, imp, {"report": report})

    pack = _pack_of(imp)
    pages = _server_pages(sb, document_id)
    failures = check_evidence(pack, pages)
    job = _latest_extract_job(sb, document_id)
    report["extraction"] = {"document_status": "processed", "checked_at": _now(), "progress": _progress(job)}
    report["evidence"] = {"ok": not failures, "checked_at": _now(), "rules_checked": len(pack.rules),
                          "source": "server_extraction", "failures": failures}
    if matches := whitespace_matches(pack, pages):
        report["evidence"]["matches"] = matches
    return _save_import(sb, imp, {"status": "failed" if failures else "ready", "report": report})


def retry_extraction(sb, admin: dict, import_id: str) -> dict[str, Any]:
    """Re-queue the server's extraction for an import that failed on
    ``extraction_failed`` or is stalled in ``awaiting_extraction`` (a failed or
    timed-out job). A failed job is re-queued as the same job, so it resumes
    from the first page not yet stored. The import goes back to
    ``awaiting_extraction`` and one extraction step runs at once."""
    from app.library import text_extract

    imp = _load_import(sb, import_id)
    report = dict(imp.get("report") or {})
    status = imp.get("status")
    extraction_failure = any(f.get("reason") == "extraction_failed" for f in report.get("failures") or [])
    if not (status == "awaiting_extraction" or (status == "failed" and extraction_failure)):
        raise PackImportError(409, {
            "code": "IMPORT_NOT_RETRYABLE", "status": status,
            "message": "Only an import waiting for extraction, or one whose extraction failed, can be retried."})
    document_id = str(imp["document_id"])
    document = _document(sb, document_id)
    if document is None or document.get("status") == "archived":
        raise PackImportError(409, {"code": "DOCUMENT_UNAVAILABLE",
                                    "document_status": (document or {}).get("status"),
                                    "message": "The import's PDF is archived or missing; stage the pack again."})
    if document.get("status") == "processed":
        # Nothing to re-extract: the next read runs the evidence check.
        queued = {"job": _latest_extract_job(sb, document_id), "requeued": False}
    else:
        queued = text_extract.requeue_text_extract(sb, document_id)
    report.pop("failures", None)
    report["extraction"] = {**(report.get("extraction") or {}), "retry_requested_at": _now()}
    imp = _save_import(sb, imp, {"status": "awaiting_extraction", "report": report})
    job = queued.get("job") or {}
    _audit(sb, admin, "eligibility_pack.retry_extraction", "eligibility_pack_import", str(imp["id"]),
           before={"status": status}, after={"status": "awaiting_extraction", "document_id": document_id,
                                             "job_id": job.get("id"), "requeued": queued.get("requeued")})
    return refresh(sb, imp)


# ── read ────────────────────────────────────────────────────────────────────

def view(imp: dict[str, Any]) -> dict[str, Any]:
    return {
        "import_id": str(imp.get("id")), "status": imp.get("status"), "report": imp.get("report") or {},
        "exam_id": imp.get("exam_id"), "exam_cycle_id": imp.get("exam_cycle_id"),
        "pack_sha256": imp.get("pack_sha256"), "pdf_sha256": imp.get("pdf_sha256"),
        "document_id": imp.get("document_id"), "created_by": imp.get("created_by"),
        "created_at": imp.get("created_at"), "committed_at": imp.get("committed_at"),
    }


def _committed_rules(imp: dict[str, Any]) -> list[dict[str, Any]]:
    return list(((imp.get("report") or {}).get("commit") or {}).get("rules") or [])


def _live_rules(sb, imp: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """``{key: live row}`` for the rules this import committed."""
    by_layer: dict[str, dict[str, str]] = {"cycle": {}, "baseline": {}}
    for entry in _committed_rules(imp):
        by_layer[entry["layer"]][str(entry["id"])] = entry["key"]
    out: dict[str, dict[str, Any]] = {}
    for layer, ids in by_layer.items():
        if not ids:
            continue
        cols = _CYCLE_RULE_COLS if layer == "cycle" else _BASELINE_RULE_COLS
        for row in in_chunks(
            ids,
            lambda batch: _rows(sb.table(_RULE_TABLE[layer]).select(cols).in_("id", batch).limit(5000)),
        ):
            out[ids[str(row["id"])]] = row
    return out


def detail(sb, imp: dict[str, Any], *, single_operator_enabled: bool) -> dict[str, Any]:
    """Everything the review screen shows for one import."""
    pack = _pack_of(imp)
    exam = (_rows(sb.table("exams").select("id, slug, name").eq("id", str(imp["exam_id"])).limit(1))
            or [None])[0]
    cycle = (_rows(sb.table("exam_cycles")
                   .select("id, cycle_name, year, status, reviewer_status, notification_date")
                   .eq("id", str(imp["exam_cycle_id"])).limit(1)) or [None])[0]
    cited = {n for r in pack.rules for n in range(r.page_start, r.page_end + 1)}
    pages = _server_pages(sb, str(imp["document_id"]), cited) if imp.get("document_id") else {}
    live = _live_rules(sb, imp)
    rules = []
    for rule in pack.rules:
        row = live.get(rule.key) or {}
        rules.append({
            **rule.model_dump(),
            "rule_id": str(row["id"]) if row.get("id") else None,
            "reviewer_status": row.get("reviewer_status"),
            "evidence_verified_at": row.get("evidence_verified_at"),
        })
    return {
        **view(imp),
        "exam": exam, "cycle": cycle, "document": _document(sb, str(imp["document_id"])),
        "source": pack.source.model_dump(), "authoring": pack.authoring.model_dump(),
        "streams": [s.model_dump() for s in pack.streams],
        "rules": rules, "not_modelled": [c.model_dump() for c in pack.not_modelled],
        "pages": {str(n): pages[n] for n in sorted(pages)},
        "single_operator_enabled": single_operator_enabled,
    }


def list_imports(sb, *, limit: int = 100) -> list[dict[str, Any]]:
    rows = _rows(sb.table(TABLE)
                 .select("id, exam_id, exam_cycle_id, pack_sha256, status, pack, created_at, committed_at")
                 .order("created_at", desc=True).limit(limit))
    exam_ids = sorted({str(r["exam_id"]) for r in rows})
    exams = {str(e["id"]): e for e in _rows(
        sb.table("exams").select("id, slug, name").in_("id", exam_ids).limit(500))} if exam_ids else {}
    out = []
    for row in rows:
        pack = row.get("pack") or {}
        exam = exams.get(str(row["exam_id"])) or {}
        out.append({
            "import_id": str(row["id"]), "status": row.get("status"),
            "exam_id": row.get("exam_id"), "exam_name": exam.get("name"),
            "exam_slug": pack.get("exam_slug") or exam.get("slug"),
            "exam_cycle_id": row.get("exam_cycle_id"),
            "cycle_name": (pack.get("cycle") or {}).get("cycle_name"),
            "year": (pack.get("cycle") or {}).get("year"),
            "rule_count": len(pack.get("rules") or []),
            "pack_sha256": row.get("pack_sha256"),
            "created_at": row.get("created_at"), "committed_at": row.get("committed_at"),
        })
    return out


# ── commit ──────────────────────────────────────────────────────────────────

def _commit_error(exc: Exception) -> PackImportError:
    text = str(exc)
    low = text.lower()
    if "verified_rules_exist" in low:
        return PackImportError(409, {"code": "VERIFIED_RULES_EXIST", "rules": [],
                                     "message": "Verified rules changed since the dry run; open the import again."})
    if "import_not_ready" in low:
        return PackImportError(409, {"code": "IMPORT_NOT_READY", "message": text})
    if "stale_plan" in low or "23505" in low or "duplicate key" in low:
        return PackImportError(409, {"code": "STALE_PLAN",
                                     "message": "Rules or streams changed since the dry run; try again."})
    if "phases depend" in low:
        return PackImportError(409, {"code": "CYCLE_STREAM_HAS_DEPENDENTS",
                                     "message": "Phases of this cycle are bound to a stream the pack marks not offered."})
    if "not_found" in low:
        return PackImportError(404, "pack_import_not_found")
    logger.exception("commit_eligibility_pack RPC failed; nothing was written")
    return PackImportError(500, "Commit transaction failed; nothing was written.")


def commit(sb, admin: dict, import_id: str, *, supersede: bool) -> dict[str, Any]:
    imp = _load_import(sb, import_id)
    if imp.get("status") != "ready":
        raise PackImportError(409, {"code": "IMPORT_NOT_READY", "status": imp.get("status"),
                                    "message": "Only an import whose evidence check passed can be committed."})
    plan, summary = build_plan(sb, imp)
    if summary["verified_rules_superseded"] and not supersede:
        raise PackImportError(409, {
            "code": "VERIFIED_RULES_EXIST", "rules": summary["verified_rules_superseded"],
            "message": "Verified rules exist for this cycle or these baseline keys. "
                       "Commit with supersede=true to replace or archive them."})
    try:
        result = sb.rpc("commit_eligibility_pack", {
            "p_import_id": str(imp["id"]), "p_plan": plan, "p_supersede": bool(supersede),
            "p_reason": f"Eligibility pack import {imp['id']}",
            "p_actor_id": admin.get("id"), "p_actor_email": admin.get("email"),
        }).execute()
    except Exception as exc:  # noqa: BLE001
        raise _commit_error(exc) from exc
    after = _load_import(sb, import_id)
    return {**view(after), "commit": (result.data or {}).get("commit")}


# ── review ──────────────────────────────────────────────────────────────────

def _rpc_message(exc: Exception) -> str:
    text = str(exc)
    for token in ("provenance_incomplete", "reviewer_is_creator", "reviewer_is_uploader",
                  "single_operator_not_allowed", "creator_missing", "uploader_missing",
                  "invalid_reason", "invalid_review_mode", "transition_not_allowed",
                  "concurrent_modification", "ambiguous_linked_qualification", "not_found"):
        at = text.find(token)
        if at >= 0:
            return text[at:].split("'")[0].split('"')[0].strip().rstrip(".,}")
    return "review transaction failed"


def _review_call(sb, admin: dict, rpc: str, id_param: str, row_id: str,
                 expected: str, target: str, reason: str, mode: str) -> None:
    sb.rpc(rpc, {
        id_param: row_id, "p_expected_status": expected, "p_target_status": target,
        "p_reason": reason, "p_actor_id": admin.get("id"), "p_actor_email": admin.get("email"),
        "p_review_mode": mode,
    }).execute()


def review(sb, admin: dict, import_id: str, *, reason: str, mode: str,
           single_operator_enabled: bool) -> dict[str, Any]:
    """Verify a committed import in order — document, cycle, stream activation,
    every rule — through the review RPCs. Stops at the first refusal; what was
    verified before it stays verified."""
    if mode not in REVIEW_MODES:
        raise PackImportError(422, {"error": "invalid_mode", "allowed": list(REVIEW_MODES)})
    if mode == "single_operator" and not single_operator_enabled:
        raise PackImportError(403, {"code": "SINGLE_OPERATOR_REVIEW_DISABLED",
                                    "message": "Single-operator review is switched off; a second admin verifies."})
    if mode == "single_operator" and len(reason.strip()) < 20:
        raise PackImportError(422, {"error": "invalid_reason",
                                    "message": "single_operator review needs a reason of at least 20 characters"})
    imp = _load_import(sb, import_id)
    if imp.get("status") != "committed":
        raise PackImportError(409, {"code": "IMPORT_NOT_COMMITTED", "status": imp.get("status")})
    committed = (imp.get("report") or {}).get("commit") or {}
    steps: list[dict[str, Any]] = []

    def attempt(step: str, target_id: str, fn) -> bool:
        try:
            outcome = fn()
        except PackImportError:
            raise
        except Exception as exc:  # noqa: BLE001 — a refused review stops the run
            steps.append({"step": step, "id": target_id, "ok": False, "error": _rpc_message(exc)})
            return False
        steps.append({"step": step, "id": target_id, "ok": True, "result": outcome})
        return True

    def run() -> bool:
        # 1. Syllabus document.
        syl_id = str(committed.get("syllabus_document_id") or "")
        docs = _rows(sb.table("syllabus_documents").select("id, trust_status").eq("id", syl_id).limit(1))
        if not docs:
            steps.append({"step": "syllabus_document", "id": syl_id, "ok": False,
                          "error": "syllabus_document_not_found"})
            return False
        doc_status = docs[0].get("trust_status")

        def verify_document():
            if doc_status == "verified":
                return "already_verified"
            _review_call(sb, admin, "review_syllabus_document", "p_document_id", syl_id,
                         doc_status, "verified", reason, mode)
            return "verified"
        if not attempt("syllabus_document", syl_id, verify_document):
            return False

        # 2. Cycle: draft -> reviewed -> verified (two steps; one actor only in
        #    single_operator mode — the RPC decides).
        cycle_id = str(imp["exam_cycle_id"])
        cycles = _rows(sb.table("exam_cycles").select("id, reviewer_status").eq("id", cycle_id).limit(1))
        cycle_status = cycles[0].get("reviewer_status") if cycles else None

        def verify_cycle():
            status = cycle_status
            if status == "verified":
                return "already_verified"
            if status == "draft":
                _review_call(sb, admin, "review_exam_cycle", "p_cycle_id", cycle_id,
                             "draft", "reviewed", reason, mode)
                status = "reviewed"
            _review_call(sb, admin, "review_exam_cycle", "p_cycle_id", cycle_id,
                         status, "verified", reason, mode)
            return "verified"
        if not attempt("cycle", cycle_id, verify_cycle):
            return False

        # 3. Streams this import created become active.
        for stream_id in committed.get("created_stream_ids") or []:
            def activate(stream_id=str(stream_id)):
                rows = _rows(sb.table("exam_streams")
                             .select("id, exam_id, stream_key, name, is_active, metadata")
                             .eq("id", stream_id).limit(1))
                if not rows:
                    raise RuntimeError("not_found: stream")
                if rows[0].get("is_active"):
                    return "already_active"
                before = dict(rows[0])
                sb.table("exam_streams").update({"is_active": True, "updated_at": _now()}) \
                    .eq("id", stream_id).execute()
                _audit(sb, admin, "exam_stream.update", "exam_stream", stream_id,
                       before=before, after={**before, "is_active": True, "pack_import_id": str(imp["id"])})
                return "activated"
            if not attempt("stream", str(stream_id), activate):
                return False

        # 4. Rules.
        live = _live_rules(sb, imp)
        for entry in _committed_rules(imp):
            layer, rule_id = entry["layer"], str(entry["id"])
            status = (live.get(entry["key"]) or {}).get("reviewer_status")

            def verify_rule(layer=layer, rule_id=rule_id, status=status):
                if status == "verified":
                    return "already_verified"
                if status == "archived":
                    return "skipped_rejected"
                if status != "draft":
                    raise RuntimeError("not_found: rule")
                _review_call(sb, admin, _RULE_RPC[layer], "p_rule_id", rule_id,
                             "draft", "verified", reason, mode)
                return "verified"
            if not attempt(f"rule:{entry['key']}", rule_id, verify_rule):
                return False
        return True

    ok = run()
    outcome = {"ok": ok, "mode": mode, "reviewed_by": admin.get("id"), "reviewed_at": _now(),
               "reason": reason, "steps": steps}
    report = dict(imp.get("report") or {})
    report["reviews"] = [*(report.get("reviews") or []), outcome]
    imp = _save_import(sb, imp, {"report": report})
    _audit(sb, admin, "eligibility_pack.review", "eligibility_pack_import", str(imp["id"]),
           after={"mode": mode, "ok": ok, "reason": reason,
                  "failed_step": next((s for s in steps if not s["ok"]), None)})
    return {**view(imp), "review": outcome}


def reject_rule(sb, admin: dict, import_id: str, rule_id: str, *, reason: str) -> dict[str, Any]:
    """Take one rule of a committed import out: a verified rule is demoted to
    draft, a draft is archived. Both go through the rule's review RPC."""
    imp = _load_import(sb, import_id)
    entry = next((e for e in _committed_rules(imp) if str(e["id"]) == str(rule_id)), None)
    if entry is None:
        raise PackImportError(404, "rule_not_in_import")
    layer = entry["layer"]
    rows = _rows(sb.table(_RULE_TABLE[layer]).select("id, reviewer_status").eq("id", str(rule_id)).limit(1))
    if not rows:
        raise PackImportError(404, "rule_not_found")
    status = rows[0].get("reviewer_status")
    target = {"verified": "draft", "draft": "archived"}.get(status)
    if target is None:
        raise PackImportError(409, {"code": "RULE_ALREADY_REJECTED", "reviewer_status": status})
    try:
        _review_call(sb, admin, _RULE_RPC[layer], "p_rule_id", str(rule_id), status, target,
                     reason, "two_person")
    except Exception as exc:  # noqa: BLE001
        raise PackImportError(422, {"error": "review_refused", "message": _rpc_message(exc)}) from exc
    _audit(sb, admin, "eligibility_pack.reject_rule", _RULE_ENTITY[layer], str(rule_id),
           after={"pack_import_id": str(imp["id"]), "key": entry["key"], "from_status": status,
                  "to_status": target, "reason": reason})
    return {"ok": True, "rule_id": str(rule_id), "key": entry["key"], "layer": layer,
            "from_status": status, "reviewer_status": target}
