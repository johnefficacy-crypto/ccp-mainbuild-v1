"""Public, verified-only eligibility rules for one exam (ELIG-1 L5).

``GET /api/exam-intelligence/exams/{slug}/eligibility-rules`` reads:

  * the exam's baseline rules (``exam_eligibility_rules``) with
    ``reviewer_status='verified'``;
  * the CURRENT verified cycle — the most recent ``exam_cycles`` row with
    ``reviewer_status='verified'`` and status in expected/open/active, the
    same choice the evaluator makes — and its verified
    ``exam_cycle_stream_eligibility`` rows.

Nothing pending, rejected or archived is ever returned. Each row carries its
explainer, clause reference, worked example and a source block (document
title, page range, URL). A URL is published only when its host is an official
one (government suffix or a named regulator/recruiter domain); anything else
— a coaching site, an aggregator, a typo — is dropped to ``null`` and the row
still shows its document title and pages.
"""
from __future__ import annotations

import logging
from typing import Any
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

CURRENT_CYCLE_STATUSES: tuple[str, ...] = ("expected", "open", "active")

_OFFICIAL_SUFFIXES: tuple[str, ...] = (".gov.in", ".nic.in", ".gov", ".ac.in", ".edu.in")
#: Official hosts outside the government suffixes (exact host or a subdomain).
_OFFICIAL_HOSTS: frozenset[str] = frozenset({
    "rbi.org.in", "pfrda.org.in", "sidbi.in", "nabard.org", "ibps.in", "nhb.org.in",
    "eximbankindia.in", "lic.co.in", "newindia.co.in", "nationalinsurance.nic.co.in",
    "uiic.co.in", "orientalinsurance.org.in", "gicre.in", "sbi.co.in", "bank.sbi",
})
_AGGREGATOR_HINTS: tuple[str, ...] = (
    "sarkariresult", "freejobalert", "naukri", "rojgar", "indgovtjobs", "jobriya",
    "govtjobcafe", "adda247", "testbook", "oliveboard", "gradeup", "byjus", "unacademy",
    "jagranjosh", "careerpower", "bankersadda", "ixambee", "affairscloud",
)

_BASELINE_COLS = (
    "id, stream_id, scope, rule_type, value_num, value_text, value_json, is_knockout, "
    "source_url, source_document_id, source_page_start, source_page_end, "
    "explainer, clause_ref, worked_example, verified_at"
)
_CYCLE_COLS = (
    "id, exam_cycle_id, stream_id, scope, rule_type, value_num, value_text, value_json, "
    "cutoff_date_basis, cutoff_date, is_knockout, source_url, source_document_id, "
    "source_page_start, source_page_end, explainer, clause_ref, worked_example, verified_at"
)


def official_url(url: Any) -> str | None:
    """``url`` when it is an http(s) URL on an official host, else ``None``."""
    if not isinstance(url, str) or not url.strip():
        return None
    try:
        parsed = urlparse(url.strip())
    except ValueError:
        return None
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in ("http", "https") or not host:
        return None
    if any(h in host for h in _AGGREGATOR_HINTS):
        return None
    if host.endswith(_OFFICIAL_SUFFIXES):
        return url.strip()
    if any(host == h or host.endswith("." + h) for h in _OFFICIAL_HOSTS):
        return url.strip()
    return None


def _rows(fn) -> list[dict[str, Any]]:
    try:
        return fn() or []
    except Exception as exc:  # noqa: BLE001
        logger.warning("eligibility-rules read failed: %s", exc)
        return []


def _shape(row: dict[str, Any], titles: dict[str, str | None], fallback_url: str | None) -> dict[str, Any]:
    url = official_url(row.get("source_url")) or official_url(fallback_url)
    out = {
        "id": row.get("id"),
        "stream_id": row.get("stream_id"),
        "scope": row.get("scope"),
        "rule_type": row.get("rule_type"),
        "value_num": row.get("value_num"),
        "value_text": row.get("value_text"),
        "value_json": row.get("value_json"),
        "is_knockout": bool(row.get("is_knockout")),
        "explainer": row.get("explainer"),
        "clause_ref": row.get("clause_ref"),
        "worked_example": row.get("worked_example"),
        "source": {
            "document_title": titles.get(str(row.get("source_document_id"))) if row.get("source_document_id") else None,
            "page_start": row.get("source_page_start"),
            "page_end": row.get("source_page_end"),
            "url": url,
        },
    }
    if "cutoff_date" in row:
        out["cutoff_date_basis"] = row.get("cutoff_date_basis")
        out["cutoff_date"] = row.get("cutoff_date")
    return out


def _sort_key(row: dict[str, Any]) -> tuple:
    return (row.get("stream_id") is not None, str(row.get("stream_id") or ""), row.get("rule_type") or "", str(row.get("id")))


def public_eligibility_rules(sb: Any, slug: str) -> dict[str, Any]:
    empty = {
        "exam_id": None, "slug": slug, "verified_only": True, "cycle": None,
        "streams": [], "stream_unit": "stream", "baseline": [], "cycle_rules": [],
        "marks_policy": None, "has_verified_rules": False,
    }
    exams = _rows(lambda: sb.table("exams").select("id, slug, is_active").eq("slug", slug).limit(1).execute().data)
    if not exams or exams[0].get("is_active") is False:
        return empty
    exam_id = exams[0]["id"]

    baseline = _rows(
        lambda: sb.table("exam_eligibility_rules").select(_BASELINE_COLS)
        .eq("exam_id", exam_id).eq("reviewer_status", "verified").limit(500).execute().data
    )
    cycles = _rows(
        lambda: sb.table("exam_cycles")
        .select("id, exam_id, cycle_name, year, status, notification_date, source_url, reviewer_status")
        .eq("exam_id", exam_id).eq("reviewer_status", "verified")
        .in_("status", list(CURRENT_CYCLE_STATUSES)).limit(50).execute().data
    )
    cycles = [c for c in cycles if c.get("reviewer_status") == "verified" and c.get("status") in CURRENT_CYCLE_STATUSES]
    cycle = max(cycles, key=lambda c: (c.get("notification_date") or "", str(c.get("id")))) if cycles else None
    cycle_rules = _rows(
        lambda: sb.table("exam_cycle_stream_eligibility").select(_CYCLE_COLS)
        .eq("exam_cycle_id", cycle["id"]).eq("reviewer_status", "verified").limit(1000).execute().data
    ) if cycle else []
    # Defense in depth: the stub/DB filter above, and again here.
    cycle_rules = [r for r in cycle_rules if r.get("exam_cycle_id") == (cycle or {}).get("id")]

    streams = _rows(
        lambda: sb.table("exam_streams").select("id, stream_key, name, is_active, metadata")
        .eq("exam_id", exam_id).eq("is_active", True).limit(200).execute().data
    )
    streams = [s for s in streams if s.get("is_active") is not False]

    doc_ids = sorted({str(r["source_document_id"]) for r in [*baseline, *cycle_rules] if r.get("source_document_id")})
    titles: dict[str, str | None] = {}
    if doc_ids:
        for d in _rows(lambda: sb.table("document_assets").select("id, title").in_("id", doc_ids).execute().data):
            titles[str(d.get("id"))] = d.get("title")

    cycle_url = (cycle or {}).get("source_url")
    shaped_cycle = sorted((_shape(r, titles, cycle_url) for r in cycle_rules), key=_sort_key)
    marks_policy = next(
        (r["value_json"] for r in shaped_cycle if r["rule_type"] == "marks_policy" and isinstance(r.get("value_json"), dict)),
        None,
    )
    unit = "post" if any(((s.get("metadata") or {}).get("unit") == "post") for s in streams) else "stream"
    shaped_baseline = sorted((_shape(r, titles, None) for r in baseline), key=_sort_key)
    return {
        "exam_id": exam_id,
        "slug": slug,
        "verified_only": True,
        "cycle": {
            "id": cycle["id"], "cycle_name": cycle.get("cycle_name"), "year": cycle.get("year"),
            "status": cycle.get("status"), "notification_date": cycle.get("notification_date"),
            "source_url": official_url(cycle.get("source_url")),
        } if cycle else None,
        "streams": [
            {"id": s["id"], "stream_key": s.get("stream_key"), "name": s.get("name"),
             "unit": (s.get("metadata") or {}).get("unit") or "stream"}
            for s in sorted(streams, key=lambda s: (s.get("name") or "", str(s.get("id"))))
        ],
        "stream_unit": unit,
        "baseline": shaped_baseline,
        "cycle_rules": shaped_cycle,
        "marks_policy": marks_policy,
        "has_verified_rules": bool(shaped_baseline or shaped_cycle),
    }
