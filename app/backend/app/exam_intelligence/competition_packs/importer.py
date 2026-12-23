"""Competition pack importer (EI-VC-3): stage -> evidence check -> commit -> review.

Trust boundaries:

  * reachable only from ``api/admin_exam_intel_competition_packs.py``, whose
    routes require ``exam_intelligence.review`` (the competition review
    endpoint's permission);
  * metric rows and their evidence are written only by
    ``commit_competition_pack`` (migration 321), in one transaction, as drafts;
  * nothing here writes a metric's status: submit and publish go through
    ``cms_review_competition_metric`` (216 / 319), which runs the evidence and
    vacancy-sum gates;
  * the whole pack is linted (against the active reservation categories)
    before anything is stored, and an import becomes ``ready`` only after
    every evidence quote has been found, with its number, on its cited page(s)
    of the SERVER's extraction of the uploaded PDF.

The only tables this module writes directly are ``competition_pack_imports``
and ``admin_audit_logs``. Every read and write raises on failure: there is no
``_safe()`` default on any path here.

Phase resolution: a metric's ``phase_slug`` resolves among the cycle's own
phases (``exam_phases.exam_id = exam AND exam_cycle_id = cycle AND
phase_slug = slug``). When several match (stream-specific phases), the one
bound to the metric's stream is taken (``stream_id`` NULL for a metric
without a stream). Exactly one must remain, else 422 ``phase_not_resolved``.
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
from app.exam_eligibility.packs.text import WHITESPACE_NORMALISED, quote_match
from app.exam_intelligence.competition_packs.linter import (
    REPO_ROOT,
    SourceFiles,
    lint_pack,
    quote_issues,
    read_sources,
    status_metadata,
)
from app.exam_intelligence.competition_packs.models import Pack

logger = logging.getLogger("career_copilot.exam_intelligence.competition_packs.importer")

TABLE = "competition_pack_imports"
LIVE_STATUSES = ("staged", "awaiting_extraction", "ready", "committed")
UNCOMMITTED_STATUSES = ("staged", "awaiting_extraction", "ready", "failed")
REVIEW_MODES = ("submit", "publish")
RESULT_KINDS = ("cutoff_notice", "final_result", "marks_notice")
#: ``document_assets.document_kind`` for a pack PDF, by the pack's
#: ``source.document_kind``. The 111 CHECK has no result-notice kinds, so result
#: notices are registered as ``other`` (with ``competition_doc_kind`` in the
#: asset metadata); ``other`` is allowed for this registration only, never on
#: the admin upload routes (ADMIN_DOC_KINDS is unchanged). Extraction is not
#: gated by kind. The pack kind also drives the evidence kind (evidence_kind()).
ASSET_DOCUMENT_KINDS = {
    "cutoff_notice": "other", "final_result": "other", "marks_notice": "other",
    "vacancy_notice": "notification", "notification": "notification",
}
_REGISTRABLE_KINDS = frozenset(ASSET_DOCUMENT_KINDS.values())
_IMPORT_SELECT = (
    "id, exam_id, exam_cycle_id, pack_sha256, pdf_sha256, document_id, status, pack, report, "
    "created_by, created_at, updated_at, committed_at"
)
_METRIC_COLS = "id, exam_id, exam_cycle_id, exam_phase_id, stream_id, metric_kind, reviewer_status, " \
               "is_current_published, pack_import_id"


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


def evidence_kind(document_kind: str) -> str:
    """The 216 evidence kind for a pack's source (mirrors migration 321)."""
    return "official_result" if document_kind in RESULT_KINDS else "official_notification"


def _audit(sb, admin: dict, action: str, entity_id: str, *, after: Any = None) -> None:
    sb.table("admin_audit_logs").insert({
        "action": action, "entity_type": "competition_pack_import", "entity_id": entity_id,
        "actor_id": admin.get("id"), "actor_email": admin.get("email"),
        "old_value": None, "new_value": after, "notes": "admin_exam_intelligence",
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


def _active_codes(sb) -> set[str]:
    from app.api.admin_exam_intel_cms import _active_category_codes

    return set(_active_category_codes(sb))


def _category_scope(sb, exam_id: str) -> tuple[dict[str, str], str | None]:
    """CAT-STATE-1: the state-scoped codes and the exam's organization state,
    handed to the linter the same way as the active codes."""
    from app.api.admin_exam_intel_cms import _category_state_scopes, _exam_org_state

    return dict(_category_state_scopes(sb) or {}), _exam_org_state(sb, exam_id)


# ── resolution ──────────────────────────────────────────────────────────────

def _resolve_exam_and_cycle(sb, pack: Pack) -> tuple[dict[str, Any], dict[str, Any]]:
    exams = _rows(sb.table("exams").select("id, slug, name").eq("slug", pack.exam_slug).limit(5))
    if len(exams) != 1:
        raise PackImportError(422, {"error": "exam_not_resolved", "exam_slug": pack.exam_slug,
                                    "matches": len(exams)})
    exam = exams[0]
    query = (sb.table("exam_cycles").select("id, exam_id, cycle_name, year, status")
             .eq("exam_id", str(exam["id"])).eq("year", pack.cycle.year))
    if pack.cycle.cycle_name is not None:
        query = query.eq("cycle_name", pack.cycle.cycle_name)
    cycles = _rows(query.limit(5))
    if len(cycles) != 1:
        raise PackImportError(422, {"error": "cycle_not_resolved", "exam_slug": pack.exam_slug,
                                    "year": pack.cycle.year, "cycle_name": pack.cycle.cycle_name,
                                    "matches": len(cycles),
                                    "message": "give cycle.cycle_name when the year has several cycles"
                                    if len(cycles) > 1 else "no cycle for that year"})
    return exam, cycles[0]


def _exam_streams(sb, exam_id: str) -> dict[str, dict[str, Any]]:
    rows = _rows(sb.table("exam_streams").select("id, exam_id, stream_key, name, is_active")
                 .eq("exam_id", exam_id).limit(500))
    return {r["stream_key"]: r for r in rows}


def _cycle_phases(sb, exam_id: str, cycle_id: str) -> list[dict[str, Any]]:
    return _rows(sb.table("exam_phases").select("id, exam_id, exam_cycle_id, phase_slug, stream_id")
                 .eq("exam_id", exam_id).eq("exam_cycle_id", cycle_id).limit(500))


def resolve_phase(phases: list[dict[str, Any]], phase_slug: str, stream_id: str | None) -> str:
    """The cycle phase a metric's ``phase_slug`` names (see the module rule)."""
    matches = [p for p in phases if p.get("phase_slug") == phase_slug]
    if len(matches) > 1:
        matches = [p for p in matches
                   if (str(p["stream_id"]) if p.get("stream_id") else None) == stream_id]
    if len(matches) != 1:
        raise PackImportError(422, {"error": "phase_not_resolved", "phase_slug": phase_slug,
                                    "stream_id": stream_id, "matches": len(matches),
                                    "message": "phase_slug must name exactly one phase of this cycle"
                                               " (for this stream when phases are per stream)"})
    return str(matches[0]["id"])


def asset_document_kind(document_kind: str) -> str:
    return ASSET_DOCUMENT_KINDS[document_kind]


def _find_document(sb, exam_id: str, cycle_id: str, pdf_sha256: str) -> dict | None:
    """An already registered copy of this PDF for the exam cycle, whatever its
    document_kind: it is reused as is (its kind is never changed)."""
    rows = _rows(sb.table("document_assets")
                 .select("id, scope, status, content_hash, document_kind, source_kind, metadata")
                 .eq("content_hash", pdf_sha256).eq("scope", "admin_exam_intelligence").limit(20))
    for row in rows:
        meta = row.get("metadata") or {}
        if (row.get("status") != "archived" and row.get("source_kind") == "official_archive"
                and str(meta.get("exam_id")) == exam_id and str(meta.get("exam_cycle_id")) == cycle_id):
            return row
    return None


# ── stage ───────────────────────────────────────────────────────────────────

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
    """Lint, match the PDF to the manifest and the pack, register the PDF and
    store the import as ``awaiting_extraction``. No metric is written here."""
    from app.api.admin_exam_intel_documents import register_server_upload

    try:
        raw = json.loads(pack_bytes.decode("utf-8-sig"))
    except ValueError as exc:
        raise PackImportError(422, {"error": "pack_not_json", "message": str(exc)}) from exc
    try:
        pack = Pack.model_validate(raw)
    except ValidationError:
        report = lint_pack(raw, sources=SourceFiles(manifest_bytes, text_bytes, server_text_bytes),
                           category_codes=())
        raise PackImportError(422, {"error": "pack_lint_failed", "report": report}) from None

    exam, cycle = _resolve_exam_and_cycle(sb, pack)
    exam_id, cycle_id = str(exam["id"]), str(cycle["id"])

    if manifest_bytes is None or text_bytes is None or server_text_bytes is None:
        on_disk, _ = read_sources(pack, sources_root or REPO_ROOT)
        # The server text on disk belongs to the manifest on disk only.
        if server_text_bytes is None and manifest_bytes is None:
            server_text_bytes = on_disk.server_text
        manifest_bytes = manifest_bytes if manifest_bytes is not None else on_disk.manifest
        text_bytes = text_bytes if text_bytes is not None else on_disk.text
    category_states, exam_org_state = _category_scope(sb, exam_id)
    lint = lint_pack(raw, sources=SourceFiles(manifest_bytes, text_bytes, server_text_bytes),
                     category_codes=_active_codes(sb),
                     category_states=category_states, exam_org_state=exam_org_state,
                     phase_slugs={p["phase_slug"] for p in _cycle_phases(sb, exam_id, cycle_id)
                                  if p.get("phase_slug")})
    if not lint["ok"]:
        raise PackImportError(422, {"error": "pack_lint_failed", "report": lint})

    pdf_sha = _sha256(pdf_bytes)
    if pdf_sha != lint["manifest"]["pdf_sha256"] or pdf_sha != pack.source.pdf_sha256.lower():
        raise PackImportError(422, {"error": "pdf_mismatch", "expected": pack.source.pdf_sha256.lower(),
                                    "got": pdf_sha})

    pack_sha = _sha256(pack_bytes)
    same = _rows(sb.table(TABLE).select(_IMPORT_SELECT).eq("exam_cycle_id", cycle_id)
                 .eq("pack_sha256", pack_sha).in_("status", list(LIVE_STATUSES)).limit(1))
    if same:
        return {**view(same[0]), "existing": True}

    # An earlier uncommitted import of the same PDF for this cycle is replaced.
    older = _rows(sb.table(TABLE).select("id, status").eq("exam_cycle_id", cycle_id)
                  .eq("pdf_sha256", pdf_sha).in_("status", list(UNCOMMITTED_STATUSES)).limit(200))
    for row in older:
        sb.table(TABLE).update({"status": "superseded", "updated_at": _now()}).eq("id", row["id"]).execute()

    # Resolve every phase before anything is stored.
    plan, summary = _plan(sb, pack, exam_id, cycle_id)

    # The import id is fixed up front so the registered asset can name it.
    import_id = str(uuid4())
    wanted_kind = asset_document_kind(pack.source.document_kind)
    document = _find_document(sb, exam_id, cycle_id, pdf_sha)
    if document is None:
        meta = {"pack_import_id": import_id}
        if wanted_kind == "other":
            meta["competition_doc_kind"] = pack.source.document_kind
        document = register_server_upload(
            sb, admin, exam_id=exam_id, exam_cycle_id=cycle_id,
            document_kind=wanted_kind, title=pack.source.title,
            filename=pdf_filename or "notice.pdf", data=pdf_bytes,
            source_kind="official_archive", allowed_kinds=_REGISTRABLE_KINDS,
            extra_metadata=meta)
        doc_report = {"document_id": str(document["id"]), "reused": False, "document_kind": wanted_kind}
    else:
        doc_report = {"document_id": str(document["id"]), "reused": True,
                      "document_kind": document.get("document_kind"), "pack_kind_would_register_as": wanted_kind}

    row = {
        "id": import_id, "exam_id": exam_id, "exam_cycle_id": cycle_id, "pack_sha256": pack_sha,
        "pdf_sha256": pdf_sha, "document_id": str(document["id"]),
        "status": "awaiting_extraction", "pack": raw, "created_by": admin.get("id"),
        "report": {"lint": lint, "plan": summary, "document": doc_report,
                   "superseded_imports": [str(r["id"]) for r in older]},
    }
    inserted = _rows(sb.table(TABLE).insert(row))
    imp = inserted[0] if inserted else row
    _audit(sb, admin, "competition_pack.stage", str(imp["id"]),
           after={"exam_id": exam_id, "exam_cycle_id": cycle_id, "pack_sha256": pack_sha,
                  "pdf_sha256": pdf_sha, "document_id": str(document["id"]),
                  "metrics": len(plan["metrics"])})
    return {**view(imp), "existing": False}


# ── plan (dry run) ──────────────────────────────────────────────────────────

def _metric_key(metric) -> str:
    return ":".join([metric.kind, metric.phase_slug or "-", metric.stream_key or "-"])


def _json_number(value: float) -> int | float:
    return int(value) if float(value).is_integer() else value


def _occupied(sb, exam_id: str, cycle_id: str, metrics: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = _rows(sb.table("exam_competition_metrics").select(_METRIC_COLS)
                 .eq("exam_id", exam_id).eq("exam_cycle_id", cycle_id).limit(5000))
    live = [r for r in rows
            if r.get("reviewer_status") in ("draft", "pending_review") or r.get("is_current_published")]
    out = []
    for m in metrics:
        for r in live:
            same = (str(r.get("exam_phase_id") or "") == str(m["exam_phase_id"] or "")
                    and str(r.get("stream_id") or "") == str(m["stream_id"] or "")
                    and r.get("metric_kind") == m["metric_kind"])
            if same:
                out.append({"key": m["key"], "metric_id": str(r["id"]),
                            "reviewer_status": r.get("reviewer_status"),
                            "is_current_published": bool(r.get("is_current_published"))})
    return out


def _plan(sb, pack: Pack, exam_id: str, cycle_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
    streams = _exam_streams(sb, exam_id)
    stream_ids: dict[str, str] = {}
    streams_create: list[dict[str, Any]] = []
    stream_summary: list[dict[str, Any]] = []
    for stream in pack.streams:
        existing = streams.get(stream.stream_key)
        if existing is not None:
            stream_ids[stream.stream_key] = str(existing["id"])
        else:
            stream_ids[stream.stream_key] = str(uuid4())
            streams_create.append({"id": stream_ids[stream.stream_key], "stream_key": stream.stream_key,
                                   "name": stream.name})
        stream_summary.append({"stream_key": stream.stream_key, "create": existing is None,
                               "stream_id": str(existing["id"]) if existing is not None else None})

    phases = _cycle_phases(sb, exam_id, cycle_id) if any(m.phase_slug for m in pack.metrics) else []
    created = {s["id"] for s in streams_create}
    metrics: list[dict[str, Any]] = []
    for metric in pack.metrics:
        stream_id = stream_ids[metric.stream_key] if metric.stream_key else None
        phase_id = None
        if metric.phase_slug:
            # A stream created by this pack has no phases yet: resolve as "no stream".
            phase_id = resolve_phase(phases, metric.phase_slug,
                                     None if stream_id in created else stream_id)
        metrics.append({
            "key": _metric_key(metric), "metric_kind": metric.kind,
            "exam_phase_id": phase_id, "stream_id": stream_id, "score_basis": metric.score_basis,
            "vacancy_total": metric.vacancy_total, "vacancy_by_category": metric.vacancy_by_category,
            "breakdown_complete": metric.breakdown_complete,
            "cutoff_by_category": metric.cutoff_by_category,
            # EI-VC-5: the status keys the metric carries; commit (328) copies
            # each into the row's metadata by name.
            **status_metadata(metric),
            "evidence": [{"claim_field": ev.claim_field, "category_code": ev.category_code,
                          "claim_value": _json_number(ev.claim_value),
                          "page_start": ev.page_start, "page_end": ev.page_end, "quote": ev.quote}
                         for ev in metric.evidence],
        })
    plan = {"streams_create": streams_create, "metrics": metrics}
    summary = {
        "streams": stream_summary,
        "metrics": [{"key": m["key"], "metric_kind": m["metric_kind"], "exam_phase_id": m["exam_phase_id"],
                     "stream_id": m["stream_id"], "evidence": len(m["evidence"])} for m in metrics],
        "evidence_kind": evidence_kind(pack.source.document_kind),
        "occupied_scopes": _occupied(sb, exam_id, cycle_id, [m for m in metrics
                                                             if m["stream_id"] not in created]),
    }
    return plan, summary


def build_plan(sb, imp: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """``(plan, summary)`` against the live rows: ``plan`` is what
    ``commit_competition_pack`` applies; ``summary`` is the dry-run report."""
    return _plan(sb, _pack_of(imp), str(imp["exam_id"]), str(imp["exam_cycle_id"]))


# ── evidence check ──────────────────────────────────────────────────────────

def _document(sb, document_id: str) -> dict[str, Any] | None:
    rows = _rows(sb.table("document_assets")
                 .select("id, status, scope, title, original_filename, content_hash, page_count")
                 .eq("id", document_id).limit(1))
    return rows[0] if rows else None


def _server_pages(sb, document_id: str) -> dict[int, str]:
    rows = _rows(sb.table("document_pages")
                 .select("page_number, text_content, extraction_status")
                 .eq("document_id", document_id).eq("extraction_status", "extracted").limit(10000))
    return {int(r["page_number"]): r.get("text_content") or "" for r in rows}


def _latest_extract_job(sb, document_id: str) -> dict[str, Any] | None:
    rows = _rows(sb.table("document_processing_jobs")
                 .select("id, status, error_code, error_message, created_at")
                 .eq("document_id", document_id).eq("job_type", "text_extract")
                 .order("created_at", desc=True).limit(1))
    return rows[0] if rows else None


def check_evidence(pack: Pack, pages: dict[int, str]) -> list[dict[str, Any]]:
    """Evidence entries whose quote (with its number) is not on their cited
    page(s) of the server's pages, or whose pages were not extracted."""
    failures: list[dict[str, Any]] = []
    for i, metric in enumerate(pack.metrics):
        for j, ev in enumerate(metric.evidence):
            where = {"metric": _metric_key(metric), "path": f"metrics.{i}.evidence.{j}",
                     "claim_field": ev.claim_field, "category_code": ev.category_code,
                     "page_start": ev.page_start, "page_end": ev.page_end}
            missing = [n for n in range(ev.page_start, ev.page_end + 1) if n not in pages]
            if missing:
                failures.append({**where, "reason": "page_not_extracted", "pages": missing})
                continue
            for issue in quote_issues(ev, pages, None):
                failures.append({**where, "reason": issue["code"], "message": issue["message"]})
    return failures


def whitespace_matches(pack: Pack, pages: dict[int, str]) -> list[dict[str, Any]]:
    """Entries whose quote is on its page(s) only once whitespace is ignored."""
    return [{"metric": _metric_key(metric), "path": f"metrics.{i}.evidence.{j}", "page_start": ev.page_start,
             "page_end": ev.page_end, "match": WHITESPACE_NORMALISED}
            for i, metric in enumerate(pack.metrics) for j, ev in enumerate(metric.evidence)
            if quote_match(ev.quote, pages, ev.page_start, ev.page_end) == WHITESPACE_NORMALISED]


def refresh(sb, imp: dict[str, Any]) -> dict[str, Any]:
    """Move ``awaiting_extraction`` on once the server has extracted the PDF:
    every quote found -> ``ready``; any failure -> ``failed`` with the entries.
    While extraction is not complete the import stays where it is."""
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
            logger.info("competition pack import %s: extraction not complete: %s", imp["id"], exc)
        document = _document(sb, document_id)
    report = dict(imp.get("report") or {})
    if document is None or document.get("status") != "processed":
        report["extraction"] = {"document_status": (document or {}).get("status"), "checked_at": _now(),
                                "job": _latest_extract_job(sb, document_id)}
        return _save_import(sb, imp, {"report": report})

    pack = _pack_of(imp)
    pages = _server_pages(sb, document_id)
    failures = check_evidence(pack, pages)
    report["extraction"] = {"document_status": "processed", "checked_at": _now()}
    report["evidence"] = {"ok": not failures, "checked_at": _now(), "source": "server_extraction",
                          "entries_checked": sum(len(m.evidence) for m in pack.metrics),
                          "failures": failures}
    if matches := whitespace_matches(pack, pages):
        report["evidence"]["matches"] = matches
    return _save_import(sb, imp, {"status": "failed" if failures else "ready", "report": report})


# ── read ────────────────────────────────────────────────────────────────────

def view(imp: dict[str, Any]) -> dict[str, Any]:
    return {
        "import_id": str(imp.get("id")), "status": imp.get("status"), "report": imp.get("report") or {},
        "exam_id": imp.get("exam_id"), "exam_cycle_id": imp.get("exam_cycle_id"),
        "pack_sha256": imp.get("pack_sha256"), "pdf_sha256": imp.get("pdf_sha256"),
        "document_id": imp.get("document_id"), "created_by": imp.get("created_by"),
        "created_at": imp.get("created_at"), "committed_at": imp.get("committed_at"),
    }


def _committed_metrics(imp: dict[str, Any]) -> list[dict[str, Any]]:
    return list(((imp.get("report") or {}).get("commit") or {}).get("metrics") or [])


def _live_metrics(sb, imp: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """``{metric_id: live row}`` for the metrics this import committed."""
    ids = [str(e["id"]) for e in _committed_metrics(imp)]
    if not ids:
        return {}
    return {str(r["id"]): r for r in in_chunks(
        ids,
        lambda batch: _rows(
            sb.table("exam_competition_metrics").select(_METRIC_COLS).in_("id", batch).limit(5000)),
    )}


def detail(sb, imp: dict[str, Any]) -> dict[str, Any]:
    live = _live_metrics(sb, imp)
    metrics = [{**entry, "reviewer_status": (live.get(str(entry["id"])) or {}).get("reviewer_status")}
               for entry in _committed_metrics(imp)]
    return {**view(imp), "metrics": metrics}


def list_imports(sb, *, limit: int = 100) -> list[dict[str, Any]]:
    rows = _rows(sb.table(TABLE)
                 .select("id, exam_id, exam_cycle_id, pack_sha256, status, pack, created_at, committed_at")
                 .order("created_at", desc=True).limit(limit))
    out = []
    for row in rows:
        pack = row.get("pack") or {}
        out.append({
            "import_id": str(row["id"]), "status": row.get("status"),
            "exam_id": row.get("exam_id"), "exam_slug": pack.get("exam_slug"),
            "exam_cycle_id": row.get("exam_cycle_id"), "year": (pack.get("cycle") or {}).get("year"),
            "document_kind": (pack.get("source") or {}).get("document_kind"),
            "metric_count": len(pack.get("metrics") or []),
            "pack_sha256": row.get("pack_sha256"),
            "created_at": row.get("created_at"), "committed_at": row.get("committed_at"),
        })
    return out


# ── commit ──────────────────────────────────────────────────────────────────

def _commit_error(exc: Exception) -> PackImportError:
    text = str(exc)
    low = text.lower()
    if "scope_occupied" in low:
        return PackImportError(409, {"code": "SCOPE_OCCUPIED", "message": text[low.find("scope_occupied"):]})
    if "import_not_ready" in low:
        return PackImportError(409, {"code": "IMPORT_NOT_READY", "message": text})
    if "unknown_category" in low:
        return PackImportError(422, {"code": "UNKNOWN_CATEGORY", "message": text[low.find("unknown_category"):]})
    if "23505" in low or "duplicate key" in low:
        return PackImportError(409, {"code": "STALE_PLAN",
                                     "message": "Metrics or streams changed since the dry run; try again."})
    if "not_found" in low:
        return PackImportError(404, "pack_import_not_found")
    logger.exception("commit_competition_pack RPC failed; nothing was written")
    return PackImportError(500, "Commit transaction failed; nothing was written.")


def commit(sb, admin: dict, import_id: str) -> dict[str, Any]:
    imp = _load_import(sb, import_id)
    if imp.get("status") != "ready":
        raise PackImportError(409, {"code": "IMPORT_NOT_READY", "status": imp.get("status"),
                                    "message": "Only an import whose evidence check passed can be committed."})
    plan, summary = build_plan(sb, imp)
    if summary["occupied_scopes"]:
        raise PackImportError(409, {
            "code": "SCOPE_OCCUPIED", "scopes": summary["occupied_scopes"],
            "message": "A working or published metric already holds these scopes; "
                       "supersede is not supported by packs."})
    try:
        result = sb.rpc("commit_competition_pack", {
            "p_import_id": str(imp["id"]), "p_plan": plan,
            "p_reason": f"Competition pack import {imp['id']}",
            "p_actor_id": admin.get("id"), "p_actor_email": admin.get("email"),
        }).execute()
    except Exception as exc:  # noqa: BLE001
        raise _commit_error(exc) from exc
    after = _load_import(sb, import_id)
    return {**view(after), "commit": (result.data or {}).get("commit")}


# ── review ──────────────────────────────────────────────────────────────────

_RPC_TOKENS = ("concurrent_modification", "transition_not_allowed", "invalid_target_status",
               "invalid_reviewer_notes", "missing_actor_id", "missing_or_stale_evidence",
               "missing_evidence", "vacancy_sum_exceeds_total", "vacancy_sum_incomplete",
               "stream_", "not_found")


def _rpc_message(exc: Exception) -> str:
    text = str(exc)
    for token in _RPC_TOKENS:
        at = text.find(token)
        if at >= 0:
            return text[at:].split("'")[0].split('"')[0].strip().rstrip(".,}")
    return "review transaction failed"


_TRANSITION = {"submit": ("draft", "pending_review"), "publish": ("pending_review", "reviewed")}


def review(sb, admin: dict, import_id: str, *, mode: str, reason: str) -> dict[str, Any]:
    """``submit``: every pack metric draft -> pending_review. ``publish``:
    pending_review -> reviewed. Each step through ``cms_review_competition_metric``;
    stops at the first refusal and reports it (VC-D14: one operator may do both)."""
    if mode not in REVIEW_MODES:
        raise PackImportError(422, {"error": "invalid_mode", "allowed": list(REVIEW_MODES)})
    imp = _load_import(sb, import_id)
    if imp.get("status") != "committed":
        raise PackImportError(409, {"code": "IMPORT_NOT_COMMITTED", "status": imp.get("status")})
    expected, target = _TRANSITION[mode]
    live = _live_metrics(sb, imp)
    steps: list[dict[str, Any]] = []
    ok = True
    for entry in _committed_metrics(imp):
        metric_id = str(entry["id"])
        status = (live.get(metric_id) or {}).get("reviewer_status")
        step = {"key": entry.get("key"), "metric_id": metric_id, "from_status": status}
        if status == target:
            steps.append({**step, "ok": True, "result": "already_" + target})
            continue
        if status != expected:
            steps.append({**step, "ok": False,
                          "error": f"transition_not_allowed: {status} is not {expected}"})
            ok = False
            break
        try:
            sb.rpc("cms_review_competition_metric", {
                "p_metric_id": metric_id, "p_expected_status": expected, "p_new_status": target,
                "p_reviewer_notes": reason, "p_actor_user_id": admin.get("id"),
                "p_actor_email": admin.get("email"),
            }).execute()
        except Exception as exc:  # noqa: BLE001 — a refused review stops the run
            steps.append({**step, "ok": False, "error": _rpc_message(exc)})
            ok = False
            break
        steps.append({**step, "ok": True, "result": target})

    outcome = {"ok": ok, "mode": mode, "reviewed_by": admin.get("id"), "reviewed_at": _now(),
               "reason": reason, "steps": steps}
    report = dict(imp.get("report") or {})
    report["reviews"] = [*(report.get("reviews") or []), outcome]
    imp = _save_import(sb, imp, {"report": report})
    _audit(sb, admin, "competition_pack.review", str(imp["id"]),
           after={"mode": mode, "ok": ok, "reason": reason,
                  "failed_step": next((s for s in steps if not s["ok"]), None)})
    return {**view(imp), "review": outcome}
