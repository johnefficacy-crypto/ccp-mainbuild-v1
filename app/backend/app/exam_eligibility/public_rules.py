"""Public, verified-only eligibility rules for one exam (ELIG-1 L5).

``GET /api/exam-intelligence/exams/{slug}/eligibility-rules`` reads:

  * the exam's baseline rules (``exam_eligibility_rules``) with
    ``reviewer_status='verified'``;
  * the GOVERNING verified cycle — the same choice the evaluator makes
    (:func:`cycle_selection.select_governing_cycle`): the most recent verified
    cycle in expected/open/active, else the most recent verified ``completed``
    cycle (``basis='latest_notification'``) — and its verified
    ``exam_cycle_stream_eligibility`` rows. Cancelled / closed cycles never
    govern.

ELIG-2: the response names its ``basis`` and ``basis_cycle``, and every cycle
rule carries ``changed_since_previous`` (``null`` when the exam has no previous
verified cycle) with ``previous_value`` when it changed.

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

from app.common.pagination import in_chunks
from app.exam_eligibility import schema2  # noqa: E402
from app.exam_eligibility.cycle_selection import (  # noqa: E402
    CURRENT_CYCLE_STATUSES,
    GOVERNING_CYCLE_STATUSES,
    basis_cycle,
    compare_rules,
    pending_newer_cycle,
    previous_cycle,
    rule_identity,
    rule_value,
    select_governing_cycle,
)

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


def pending_cycle_view(cycle: dict[str, Any] | None) -> dict[str, Any] | None:
    """What the page may say about a newer notification whose rules are not
    verified yet: its name, date and official URL. Never a rule or value."""
    if cycle is None:
        return None
    return {
        "cycle_name": cycle.get("cycle_name") or (str(cycle["year"]) if cycle.get("year") else None),
        "notification_date": _day_str(cycle.get("notification_date")),
        "source_url": official_url(cycle.get("source_url")),
    }


def _day_str(value: Any) -> str | None:
    return str(value)[:10] if value else None


def _rows(fn) -> list[dict[str, Any]]:
    try:
        return fn() or []
    except Exception as exc:  # noqa: BLE001
        logger.warning("eligibility-rules read failed: %s", exc)
        return []


#: Added by migration 318. Read when present; a database that has not had 318
#: applied still serves its verified rules (without quotes).
_QUOTE_COL = ", evidence_quote, pack_import_id"


def _rule_rows(build) -> list[dict[str, Any]]:
    """``build(cols_suffix)`` returns a query; try it with the quote column,
    then without."""
    try:
        return build(_QUOTE_COL).execute().data or []
    except Exception:  # noqa: BLE001
        return _rows(lambda: build("").execute().data)


def source_block(row: dict[str, Any], titles: dict[str, str | None], fallback_url: str | None) -> dict[str, Any]:
    """Where a rule comes from: document, pages, the quoted words and — only on
    an official host — the URL. ``document_id`` + ``page_start`` + ``quote``
    are what the in-app notification viewer opens at (ELIG-UI-1)."""
    doc_id = row.get("source_document_id")
    return {
        "document_id": str(doc_id) if doc_id else None,
        "document_title": titles.get(str(doc_id)) if doc_id else None,
        "page_start": row.get("source_page_start"),
        "page_end": row.get("source_page_end"),
        "quote": row.get("evidence_quote"),
        "url": official_url(row.get("source_url")) or official_url(fallback_url),
    }


def _shape(row: dict[str, Any], titles: dict[str, str | None], fallback_url: str | None) -> dict[str, Any]:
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
        "source": source_block(row, titles, fallback_url),
    }
    if "cutoff_date" in row:
        out["cutoff_date_basis"] = row.get("cutoff_date_basis")
        out["cutoff_date"] = row.get("cutoff_date")
    # ELIG-SCHEMA-2 L5: a plain-language line for migration 322's rule types
    # ("Unmarried men only, until training is completed").
    plain = schema2.plain_text(row)
    if plain is not None:
        out["plain_text"] = plain
    # ELIG-UI-AUDIT U6: course duration (D27) and cross-record (D28) lines.
    notes = schema2.qualification_notes(row)
    if notes:
        out["notes"] = notes
    return out


def _sort_key(row: dict[str, Any]) -> tuple:
    return (row.get("stream_id") is not None, str(row.get("stream_id") or ""), row.get("rule_type") or "", str(row.get("id")))


def load_verified(sb: Any, slug: str) -> dict[str, Any] | None:
    """The verified rows behind the public rules of one exam, unshaped:
    ``{exam, baseline, cycle, basis, cycle_rules, previous, diff, streams,
    titles}``, or ``None`` when the exam does not exist or is retired.

    One read path for the public rules route and the personal-requirements
    route (ELIG-UI-1), so both describe the same governing cycle and rows.
    """
    exams = _rows(lambda: sb.table("exams").select("id, slug, name, is_active").eq("slug", slug).limit(1).execute().data)
    if not exams or exams[0].get("is_active") is False:
        return None
    exam_id = exams[0]["id"]

    baseline = _rule_rows(
        lambda extra: sb.table("exam_eligibility_rules").select(_BASELINE_COLS + extra)
        .eq("exam_id", exam_id).eq("reviewer_status", "verified").limit(500)
    )
    cycles = _rows(
        lambda: sb.table("exam_cycles")
        .select("id, exam_id, cycle_name, year, status, notification_date, source_url, reviewer_status")
        .eq("exam_id", exam_id).eq("reviewer_status", "verified")
        .in_("status", list(GOVERNING_CYCLE_STATUSES)).limit(50).execute().data
    )
    cycles = [c for c in cycles
              if c.get("reviewer_status") == "verified" and c.get("status") in GOVERNING_CYCLE_STATUSES]
    # One read for every candidate cycle's verified rules: it settles which
    # cycle governs AND supplies the previous cycle's rules for the changed
    # flags (same number of round trips as before ELIG-2).
    cycle_ids = [c["id"] for c in cycles]
    all_cycle_rules = _rule_rows(
        lambda extra: sb.table("exam_cycle_stream_eligibility").select(_CYCLE_COLS + extra)
        .in_("exam_cycle_id", cycle_ids).eq("reviewer_status", "verified").limit(5000)
    ) if cycle_ids else []
    rules_by_cycle: dict[Any, list[dict[str, Any]]] = {}
    for r in all_cycle_rules:
        if r.get("exam_cycle_id") in cycle_ids:  # defence in depth
            rules_by_cycle.setdefault(r["exam_cycle_id"], []).append(r)
    # Like the summary, a cycle governs through its verified rules; a verified
    # cycle with none yet only governs when no cycle of the exam has any.
    with_rules = [c for c in cycles if rules_by_cycle.get(c["id"])]
    cycle, basis = select_governing_cycle(with_rules or cycles)
    cycle_rules = rules_by_cycle.get(cycle["id"], []) if cycle else []
    previous = previous_cycle(with_rules, cycle)
    # ELIG-UI-2: a newer notification is out but none of its rules is verified.
    pending = pending_newer_cycle(cycles, cycle, rules_by_cycle) if cycle and cycle_rules else None
    diff = compare_rules(cycle_rules, rules_by_cycle.get(previous["id"], [])) if previous else None

    streams = _rows(
        lambda: sb.table("exam_streams").select("id, stream_key, name, is_active, metadata")
        .eq("exam_id", exam_id).eq("is_active", True).limit(200).execute().data
    )
    streams = [s for s in streams if s.get("is_active") is not False]
    streams.sort(key=lambda s: (s.get("name") or "", str(s.get("id"))))

    doc_ids = sorted({str(r["source_document_id"]) for r in [*baseline, *cycle_rules] if r.get("source_document_id")})
    titles: dict[str, str | None] = {}
    if doc_ids:
        for d in _rows(lambda: in_chunks(
            doc_ids,
            lambda batch: sb.table("document_assets").select("id, title").in_("id", batch).execute().data,
        )):
            titles[str(d.get("id"))] = d.get("title")
    return {"exam": exams[0], "baseline": baseline, "cycle": cycle, "basis": basis,
            "cycle_rules": cycle_rules, "previous": previous, "diff": diff,
            "streams": streams, "titles": titles,
            "also_check": _also_check(sb, cycle, cycle_rules),
            "pending_cycle": pending_cycle_view(pending)}


def _also_check(sb: Any, cycle: dict[str, Any] | None, cycle_rules: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Conditions the notification states that are not rules here, in plain
    words: the ``not_modelled`` list of the committed pack the governing
    cycle's verified rules came from. Empty when the rules were not imported
    from a pack. The pack's own note on why an item is not a rule is internal
    and is not returned."""
    import_ids = sorted({str(r["pack_import_id"]) for r in cycle_rules if r.get("pack_import_id")})
    if not cycle or not import_ids:
        return []
    imports = _rows(
        lambda: sb.table("eligibility_pack_imports")
        .select("id, exam_cycle_id, status, pack, document_id, committed_at")
        .in_("id", import_ids).eq("exam_cycle_id", cycle["id"]).eq("status", "committed")
        .order("committed_at", desc=True).limit(1).execute().data
    )
    if not imports or imports[0].get("status") != "committed":
        return []
    pack = imports[0].get("pack") if isinstance(imports[0].get("pack"), dict) else {}
    doc_id = imports[0].get("document_id")
    out = []
    for item in pack.get("not_modelled") or []:
        if not isinstance(item, dict) or not item.get("summary"):
            continue
        out.append({"clause_ref": item.get("clause_ref"), "page": item.get("page"),
                    "summary": item.get("summary"),
                    "document_id": str(doc_id) if doc_id else None})
    return out


def linked_document(sb: Any, document_id: str) -> dict[str, Any] | None:
    """``{title, original_url}`` when ``document_id`` is the source of at least
    one VERIFIED eligibility rule (baseline or cycle), else ``None``.

    The gate for the in-app notification viewer (ELIG-UI-1 L2): a document no
    verified rule cites is never served.
    """
    def verified(table: str, extra: str = "") -> list[dict[str, Any]]:
        return [r for r in _rows(
            lambda: sb.table(table).select("id, source_url, reviewer_status, source_document_id" + extra)
            .eq("source_document_id", document_id).eq("reviewer_status", "verified").limit(200).execute().data
        ) if r.get("reviewer_status") == "verified" and str(r.get("source_document_id")) == str(document_id)]

    cycle_rows = verified("exam_cycle_stream_eligibility", ", exam_cycle_id")
    rows = cycle_rows + verified("exam_eligibility_rules")
    if not rows:
        return None
    url = next((u for u in (official_url(r.get("source_url")) for r in rows) if u), None)
    if url is None and cycle_rows:
        cycle_ids = sorted({str(r["exam_cycle_id"]) for r in cycle_rows if r.get("exam_cycle_id")})
        for c in _rows(lambda: in_chunks(cycle_ids, lambda batch: (
            sb.table("exam_cycles").select("id, source_url, reviewer_status")
            .in_("id", batch).eq("reviewer_status", "verified").execute().data
        ))):
            url = url or official_url(c.get("source_url"))
    return {"original_url": url}


def public_eligibility_rules(sb: Any, slug: str) -> dict[str, Any]:
    empty = {
        "exam_id": None, "slug": slug, "verified_only": True, "cycle": None,
        "streams": [], "stream_unit": "stream", "baseline": [], "cycle_rules": [],
        "marks_policy": None, "has_verified_rules": False,
        "basis": None, "basis_cycle": None, "previous_cycle": None,
        "removed_since_previous": [], "also_check": [], "pending_cycle": None,
    }
    data = load_verified(sb, slug)
    if data is None:
        return empty
    exam_id = data["exam"]["id"]
    baseline, cycle, basis = data["baseline"], data["cycle"], data["basis"]
    cycle_rules, previous, diff = data["cycle_rules"], data["previous"], data["diff"]
    streams, titles = data["streams"], data["titles"]

    cycle_url = (cycle or {}).get("source_url")
    shaped_cycle = []
    for r in cycle_rules:
        shaped = _shape(r, titles, cycle_url)
        if diff is None:
            shaped["changed_since_previous"] = None
        else:
            key = rule_identity(r)
            shaped["changed_since_previous"] = key in diff["changed"]
            if key in diff["changed"]:
                old = diff["changed"][key]
                shaped["previous_value"] = rule_value(old) if old is not None else None
        shaped_cycle.append(shaped)
    shaped_cycle.sort(key=_sort_key)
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
        "basis": basis,
        "basis_cycle": basis_cycle(cycle),
        "previous_cycle": basis_cycle(previous),
        "also_check": data["also_check"],
        "pending_cycle": data.get("pending_cycle"),
        "removed_since_previous": [
            {"stream_id": r.get("stream_id"), "scope": r.get("scope"),
             "rule_type": r.get("rule_type"), "previous_value": rule_value(r)}
            for r in (diff["removed"] if diff else [])
        ],
    }
