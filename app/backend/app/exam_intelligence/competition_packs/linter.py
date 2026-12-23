"""Competition pack linter (EI-VC-3).

``lint_pack`` checks one pack against its source text and returns a
machine-readable report. The CLI (``python -m
app.exam_intelligence.competition_packs.lint``) and the importer's stage route
run exactly this function.

Checks, each with a stable ``code``:

  schema_invalid             not pack v1 (unknown keys included)
  duplicate_stream_key       ``streams[].stream_key`` repeats
  unknown_stream_key         a metric names a stream the pack's streams[] does not list
  duplicate_metric_scope     two metrics share (kind, phase_slug, stream_key)
  invalid_metric             value shape, category codes, score_basis, field
                             ownership or the EI-VC-5 status keys (kind, values,
                             note, phase slugs of the cycle) — the CMS create
                             contract (``_prepare_competition_create``), imported,
                             not copied
  metric_kind_mismatch       ``kind`` differs from the kind that contract derives
  cutoffs_status_conflict    a cycle_summary says cutoffs were not published (for
                             the cycle, or for named phases) while the pack
                             carries a phase_cutoff for that stream and phase
  evidence_missing           a populated value has no evidence entry
  evidence_duplicate         a populated value has more than one evidence entry
  evidence_value_mismatch    the entry's claim_value is not the row's value
  evidence_unclaimed         an entry proves a value the metric does not carry
  source_path_invalid / manifest_missing / manifest_invalid / manifest_mismatch
  text_missing / page_count_mismatch / server_text_missing
  page_out_of_bounds         an evidence page outside the document
  evidence_quote_length      not 2-40 words (table rows are short)
  evidence_number_missing    the claimed number is not a token of the quote
                             (numeric compare: "98.0" == "98"; "1,234" == 1234)
  evidence_quote_not_found   not on the cited pages of the server text

The category label in a quote ("OBC", "Gen") is NOT machine-checked: only the
number is. The reviewer reads the quote.

Two warnings, both for an offline run (no database): ``category_unverified`` —
category codes are checked for shape only, not against the active
``reservation_categories``; ``phase_unverified`` — ``cutoffs_not_published_phases``
slugs are not checked against the cycle's phases (the importer passes them).

EI-VC-5 status keys (``vacancy_basis``, ``cutoffs_status``, ...) are claims
about the document, not values: ``claimed_values`` never lists them, so they
need no evidence entry.
"""
from __future__ import annotations

import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Iterable, Mapping

from pydantic import ValidationError

from app.exam_eligibility.packs.linter import REPO_ROOT, SourceFiles, pack_sha256, read_sources
from app.exam_eligibility.packs.models import Manifest
from app.exam_eligibility.packs.text import normalise, quote_on_pages, split_pages, word_count
from app.exam_intelligence.competition_packs.models import STATUS_KEYS, Pack, PackMetric

__all__ = ["REPO_ROOT", "SourceFiles", "lint_pack", "pack_sha256", "read_sources",
           "claimed_values", "number_in_quote", "metric_create_payload", "status_metadata"]

#: The placeholder cycle id of ``metric_create_payload``.
_PACK_CYCLE = "pack-cycle"
#: Its placeholder exam id when the pack's ``exam_slug`` is not known.
_PACK_EXAM = "pack-exam"

MIN_QUOTE_WORDS = 2
MAX_QUOTE_WORDS = 40

# A number in normalised text: digits with optional thousands separators
# (western 1,234,567 or Indian 1,23,456) and an optional decimal part. The
# separators are dropped before the numeric compare.
_NUMBER = re.compile(r"\d+(?:,\d+)*(?:\.\d+)?")


def _issue(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "path": path, "message": message}


def _decimal(value: Any) -> Decimal | None:
    if isinstance(value, bool):
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def numbers_in(text: str) -> list[Decimal]:
    out: list[Decimal] = []
    for token in _NUMBER.findall(normalise(text)):
        number = _decimal(token.replace(",", ""))
        if number is not None:
            out.append(number)
    return out


def number_in_quote(value: Any, quote: str) -> bool:
    """True when ``value`` occurs as a numeric token of the normalised quote."""
    target = _decimal(value)
    return target is not None and any(n == target for n in numbers_in(quote))


def claimed_values(metric: PackMetric) -> dict[tuple[str, str | None], Any]:
    """``{(claim_field, category_code): value}`` for every populated value of the
    metric — exactly what the review gate (``cms_review_competition_metric``)
    demands evidence for."""
    out: dict[tuple[str, str | None], Any] = {}
    if metric.vacancy_total is not None:
        out[("vacancy_total", None)] = metric.vacancy_total
    for code, count in (metric.vacancy_by_category or {}).items():
        out[("vacancy_by_category", code)] = count
    for code, value in (metric.cutoff_by_category or {}).items():
        out[("cutoff_by_category", code)] = value.get("marks") if isinstance(value, dict) else None
    return out


def status_metadata(metric: PackMetric) -> dict[str, Any]:
    """The EI-VC-5 status keys the metric carries — what commit copies into
    the row's ``metadata`` (absent keys are not written)."""
    return {k: getattr(metric, k) for k in STATUS_KEYS if getattr(metric, k) is not None}


def metric_create_payload(metric: PackMetric, exam_ref: str | None = None) -> dict[str, Any]:
    """The metric's values as a CMS create payload (scope ids are placeholders;
    the exam's is ``exam_ref``, the pack's ``exam_slug``, so validator messages
    name the exam)."""
    payload: dict[str, Any] = {"exam_id": exam_ref or _PACK_EXAM, "exam_cycle_id": _PACK_CYCLE,
                               "score_basis": metric.score_basis}
    if metric.kind == "phase_cutoff":
        payload["exam_phase_id"] = "pack-phase"
    for field in ("vacancy_total", "vacancy_by_category", "breakdown_complete", "cutoff_by_category"):
        value = getattr(metric, field)
        if value is not None:
            payload[field] = value
    meta = status_metadata(metric)
    if meta:
        payload["metadata"] = meta
    return payload


def metric_value_errors(
    metric: PackMetric, category_codes: Iterable[str], phase_slugs: Iterable[str] | None = None,
    *, category_states: Mapping[str, str] | None = None, exam_org_state: str | None = None,
    exam_ref: str | None = None,
) -> list[dict[str, str]]:
    """The CMS create contract on the metric's values (VC-D5 shape, category
    codes, score_basis, field ownership, status keys, derived metric_kind).
    ``phase_slugs`` (the cycle's phases) checks ``cutoffs_not_published_phases``;
    None leaves them unchecked. ``category_states`` (``{code: state}`` of the
    state-scoped codes) with ``exam_org_state`` (the pack exam's organization
    state, None = no state) turns the CAT-STATE-1 state-scope check on; None
    leaves it to the database trigger at commit. ``exam_ref`` (the pack's
    ``exam_slug``) names the exam in messages."""
    from fastapi import HTTPException

    from app.api.admin_exam_intel_cms import _prepare_competition_create

    cache = {"_reservation_category_codes": set(category_codes),
             f"_cycle_phase_slugs:{_PACK_CYCLE}": set(phase_slugs) if phase_slugs is not None else None}
    exam_ref = exam_ref or _PACK_EXAM
    if category_states is not None:
        cache["_reservation_category_states"] = dict(category_states)
        cache[f"_exam_org_state:{exam_ref}"] = exam_org_state
    try:
        prepared = _prepare_competition_create(None, metric_create_payload(metric, exam_ref), cache,
                                               source_kind="bulk_import")
    except HTTPException as exc:
        detail = exc.detail
        return [_issue("invalid_metric", "", detail if isinstance(detail, str) else json.dumps(detail))]
    if prepared["metric_kind"] != metric.kind:
        return [_issue("metric_kind_mismatch", "kind",
                       f"the values make this a {prepared['metric_kind']} row")]
    return []


def _schema_errors(exc: ValidationError) -> list[dict[str, str]]:
    out = []
    for err in exc.errors(include_url=False):
        loc = [str(p) for p in err.get("loc", ()) if not str(p).startswith("function-")]
        out.append(_issue("schema_invalid", ".".join(loc), err.get("msg", "invalid")))
    return out


def _metric_scope(metric: PackMetric) -> tuple:
    return (metric.kind, metric.phase_slug, metric.stream_key)


def _cutoffs_status_conflicts(pack: Pack, i: int, metric: PackMetric) -> list[dict[str, str]]:
    """A "cutoffs not published" claim and a cutoff for the same stream and
    phase cannot both be true of one document."""
    if metric.cutoffs_status is None:
        return []
    limited = set(metric.cutoffs_not_published_phases or ())
    out = []
    for j, other in enumerate(pack.metrics):
        if other.kind != "phase_cutoff" or other.stream_key != metric.stream_key:
            continue
        if not limited or other.phase_slug in limited:
            out.append(_issue("cutoffs_status_conflict", f"metrics.{i}.cutoffs_status",
                              f"metrics.{j} carries the {other.phase_slug} cutoff this metric says "
                              "was not published"))
    return out


def lint_pack(
    raw: Any,
    *,
    repo_root: Path | None = None,
    sources: SourceFiles | None = None,
    category_codes: Iterable[str] | None = None,
    phase_slugs: Iterable[str] | None = None,
    category_states: Mapping[str, str] | None = None,
    exam_org_state: str | None = None,
) -> dict[str, Any]:
    """Lint one decoded pack. ``sources`` overrides reading the manifest, the
    layout text and the server text from ``repo_root``; ``category_codes`` (the
    active ``reservation_categories`` codes) turns the category check on;
    ``phase_slugs`` (the phase slugs of the pack's cycle) turns the
    ``cutoffs_not_published_phases`` check on; ``category_states`` with
    ``exam_org_state`` turns the CAT-STATE-1 state-scope check on."""
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    report: dict[str, Any] = {"ok": False, "pack_version": None, "exam_slug": None,
                              "cycle": None, "summary": {}, "errors": errors, "warnings": warnings}
    try:
        pack = Pack.model_validate(raw)
    except ValidationError as exc:
        errors.extend(_schema_errors(exc))
        return report
    report.update(pack_version=pack.pack_version, exam_slug=pack.exam_slug,
                  cycle=pack.cycle.model_dump())

    # ── streams and scopes ──────────────────────────────────────────────────
    stream_keys: set[str] = set()
    for i, stream in enumerate(pack.streams):
        if stream.stream_key in stream_keys:
            errors.append(_issue("duplicate_stream_key", f"streams.{i}.stream_key",
                                 f"'{stream.stream_key}' is listed twice"))
        stream_keys.add(stream.stream_key)

    if category_codes is None:
        warnings.append(_issue("category_unverified", "metrics",
                               "category codes were not checked against the database"))
    if phase_slugs is not None:
        phase_slugs = set(phase_slugs)
    elif any(m.cutoffs_not_published_phases for m in pack.metrics):
        warnings.append(_issue("phase_unverified", "metrics",
                               "cutoffs_not_published_phases were not checked against the cycle's phases"))
    scopes: dict[tuple, int] = {}
    for i, metric in enumerate(pack.metrics):
        base = f"metrics.{i}"
        if metric.stream_key is not None and metric.stream_key not in stream_keys:
            errors.append(_issue("unknown_stream_key", f"{base}.stream_key",
                                 f"'{metric.stream_key}' is not in streams[]; list it there "
                                 "(an existing stream_key is reused, a new one is created)"))
        scope = _metric_scope(metric)
        if scope in scopes:
            errors.append(_issue("duplicate_metric_scope", base,
                                 f"same kind, phase and stream as metrics.{scopes[scope]}"))
        else:
            scopes[scope] = i
        codes = category_codes if category_codes is not None else {
            *(metric.vacancy_by_category or {}), *(metric.cutoff_by_category or {})}
        for err in metric_value_errors(metric, codes, phase_slugs,
                                       category_states=category_states, exam_org_state=exam_org_state,
                                       exam_ref=pack.exam_slug):
            path = f"{base}.{err['path']}" if err["path"] else base
            errors.append(_issue(err["code"], path, err["message"]))
        errors.extend(_cutoffs_status_conflicts(pack, i, metric))

        # ── evidence coverage: one entry per populated value, same value ────
        claims = claimed_values(metric)
        entries: dict[tuple[str, str | None], list[int]] = {}
        for j, ev in enumerate(metric.evidence):
            entries.setdefault((ev.claim_field, ev.category_code), []).append(j)
        for key, value in claims.items():
            label = key[0] if key[1] is None else f"{key[0]}[{key[1]}]"
            found = entries.get(key, [])
            if not found:
                errors.append(_issue("evidence_missing", f"{base}.evidence", f"{label} has no evidence entry"))
            elif len(found) > 1:
                errors.append(_issue("evidence_duplicate", f"{base}.evidence",
                                     f"{label} has {len(found)} evidence entries; give exactly one"))
            elif _decimal(metric.evidence[found[0]].claim_value) != _decimal(value):
                errors.append(_issue("evidence_value_mismatch", f"{base}.evidence.{found[0]}.claim_value",
                                     f"{label} is {value} on the row, "
                                     f"{metric.evidence[found[0]].claim_value} in the evidence"))
        for key, found in entries.items():
            if key not in claims:
                label = key[0] if key[1] is None else f"{key[0]}[{key[1]}]"
                for j in found:
                    errors.append(_issue("evidence_unclaimed", f"{base}.evidence.{j}",
                                         f"{label} is not a value of this metric"))

    # ── source: manifest, text, pages, evidence ─────────────────────────────
    if sources is None:
        sources, path_errors = read_sources(pack, repo_root or REPO_ROOT)
        errors.extend(path_errors)
    manifest: Manifest | None = None
    if sources.manifest is None:
        errors.append(_issue("manifest_missing", "source.manifest_path", "manifest file not found"))
    else:
        try:
            manifest = Manifest.model_validate(json.loads(sources.manifest.decode("utf-8-sig")))
        except (ValueError, ValidationError) as exc:
            errors.append(_issue("manifest_invalid", "source.manifest_path", str(exc).splitlines()[0]))
    if manifest is not None:
        report["manifest"] = {"pdf_sha256": manifest.pdf_sha256.lower(), "page_count": manifest.page_count,
                              "pdf_filename": manifest.pdf_filename, "official_url": manifest.official_url}
        if manifest.exam_slug != pack.exam_slug:
            errors.append(_issue("manifest_mismatch", "exam_slug", f"manifest is for '{manifest.exam_slug}'"))
        if manifest.cycle_year != pack.cycle.year:
            errors.append(_issue("manifest_mismatch", "cycle.year", f"manifest is for {manifest.cycle_year}"))
        if manifest.pdf_sha256.lower() != pack.source.pdf_sha256.lower():
            errors.append(_issue("manifest_mismatch", "source.pdf_sha256",
                                 "the pack and the manifest name different PDFs"))

    pages: list[str] | None = None
    if sources.text is None:
        errors.append(_issue("text_missing", "source.text_path", "source text file not found"))
    else:
        pages = split_pages(sources.text.decode("utf-8-sig", errors="replace"))
        if manifest is not None and len(pages) != manifest.page_count:
            errors.append(_issue("page_count_mismatch", "source.text_path",
                                 f"text has {len(pages)} pages, manifest says {manifest.page_count}"))

    # Quotes are checked against the text the server will extract (pypdf), never
    # the layout text — as for eligibility packs.
    server_pages: list[str] | None = None
    if manifest is not None and not (manifest.server_text_path or "").strip():
        errors.append(_issue("server_text_missing", "manifest.server_text_path",
                             "the manifest names no server text (<year>.server.txt)"))
    elif sources.server_text is None:
        if manifest is not None:
            errors.append(_issue("server_text_missing", "manifest.server_text_path",
                                 "server text file not found"))
    else:
        server_pages = split_pages(sources.server_text.decode("utf-8-sig", errors="replace"))
        if manifest is not None and len(server_pages) != manifest.page_count:
            errors.append(_issue("page_count_mismatch", "manifest.server_text_path",
                                 f"server text has {len(server_pages)} pages, "
                                 f"manifest says {manifest.page_count}"))

    page_count = len(pages) if pages is not None else (manifest.page_count if manifest else None)
    evidence_count = 0
    for i, metric in enumerate(pack.metrics):
        for j, ev in enumerate(metric.evidence):
            evidence_count += 1
            base = f"metrics.{i}.evidence.{j}"
            for issue in quote_issues(ev, server_pages, page_count):
                errors.append(_issue(issue["code"], f"{base}.{issue['path']}", issue["message"]))

    report["summary"] = {
        "metrics": len(pack.metrics),
        "cycle_summary": sum(1 for m in pack.metrics if m.kind == "cycle_summary"),
        "phase_cutoff": sum(1 for m in pack.metrics if m.kind == "phase_cutoff"),
        "evidence": evidence_count,
        "streams": len(pack.streams),
        "page_count": page_count,
    }
    report["ok"] = not errors
    return report


def quote_issues(ev, pages, page_count: int | None) -> list[dict[str, str]]:
    """Page bounds, word bounds, number-in-quote and quote-on-page for one
    evidence entry. ``pages`` is the server text (list, 1-based by position, or
    ``{page_number: text}``); ``None`` skips the on-page check."""
    out: list[dict[str, str]] = []
    in_bounds = ev.page_end >= ev.page_start and (page_count is None or ev.page_end <= page_count)
    if not in_bounds:
        out.append(_issue("page_out_of_bounds", "page_start",
                          f"pages {ev.page_start}-{ev.page_end} are not within 1-{page_count}"
                          if page_count else "page_end is before page_start"))
    words = word_count(ev.quote)
    if not MIN_QUOTE_WORDS <= words <= MAX_QUOTE_WORDS:
        out.append(_issue("evidence_quote_length", "quote",
                          f"{words} words; must be {MIN_QUOTE_WORDS}-{MAX_QUOTE_WORDS}"))
        return out
    if not number_in_quote(ev.claim_value, ev.quote):
        out.append(_issue("evidence_number_missing", "quote",
                          f"the claimed number {ev.claim_value} is not in the quote"))
    if pages is not None and in_bounds and not quote_on_pages(ev.quote, pages, ev.page_start, ev.page_end):
        out.append(_issue("evidence_quote_not_found", "quote",
                          f"not found on page(s) {ev.page_start}-{ev.page_end} of the server text"))
    return out
