"""Pack linter (ELIG-3 L1).

``lint_pack`` checks one pack against its source text and returns a
machine-readable report. The CLI (``python -m app.exam_eligibility.packs.lint``)
and the importer's stage route run exactly this function.

Checks, each with a stable ``code``:

  schema_invalid                 the pack is not pack v1 (unknown keys included)
  duplicate_rule_key             ``rules[].key`` repeats
  duplicate_stream_key           ``streams[].stream_key`` repeats
  invalid_rule                   scope / rule_type / value shape (admin validators)
  invalid_value_json             cycle-only ``value_json`` (value_json.py models)
  cycle_only_on_baseline         a migration-315 rule type on the baseline layer
  baseline_age_rule              baseline ``age_min`` / ``age_max`` (age is cycle-only)
  duplicate_rule_identity        two rules the database's unique keys would refuse
  rule_placement                 a cycle-wide-only rule on a stream (category_scheme) or
                                 a per-stream-only rule without one (age_relaxation_policy)
  category_not_in_scheme         an age_relaxation / reserved_posts / physical_standard
                                 category code outside the cycle's category_scheme (D20)
  source_path_invalid            a source path that leaves the repository
  manifest_missing / manifest_invalid / manifest_mismatch
  text_missing / page_count_mismatch
  server_text_missing            the manifest names no ``server_text_path``, or the
                                 file is absent — never a fallback to the layout text
  page_out_of_bounds             a rule or not-modelled page outside the document
  evidence_quote_length          not 6-40 words
  evidence_quote_not_found       not on the cited pages of the server text
                                 (``<year>.server.txt``) after normalisation
  unknown_stream_key             a rule names a stream the pack does not list
  stream_unresolved              a listed stream neither exists nor has create_if_missing
  not_modelled_reason_missing    a not-modelled clause without a reason

One warning: ``stream_unverified`` — offline, a stream without
``create_if_missing`` cannot be checked against the database.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Iterable

from pydantic import ValidationError

from app.exam_eligibility.packs.models import Manifest, Pack, PackRule
from app.exam_eligibility.value_json import rule_discriminator, scheme_errors, scope_errors
from app.exam_eligibility.packs.text import (
    MAX_QUOTE_WORDS,
    MIN_QUOTE_WORDS,
    quote_on_pages,
    split_pages,
    word_count,
)

#: Repository root (…/app/backend/app/exam_eligibility/packs/linter.py).
REPO_ROOT = Path(__file__).resolve().parents[5]

_BASELINE_AGE_TYPES = frozenset({"age_min", "age_max"})


@dataclass(frozen=True)
class SourceFiles:
    """The manifest, the layout text a pack cites and the server text the
    manifest names, as bytes (``None`` = absent)."""

    manifest: bytes | None
    text: bytes | None
    server_text: bytes | None = None


def _issue(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "path": path, "message": message}


def safe_repo_path(root: Path, relative: str) -> Path | None:
    """``root / relative`` when ``relative`` is a plain repo-relative path that
    stays inside ``root``; ``None`` otherwise."""
    rel = PurePosixPath(str(relative).replace("\\", "/"))
    if rel.is_absolute() or ".." in rel.parts or not rel.parts:
        return None
    candidate = (root / Path(*rel.parts)).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        return None
    return candidate


def read_sources(pack: Pack, root: Path) -> tuple[SourceFiles, list[dict[str, str]]]:
    errors: list[dict[str, str]] = []
    out: dict[str, bytes | None] = {"manifest": None, "text": None}
    for name, field in (("manifest", "manifest_path"), ("text", "text_path")):
        relative = getattr(pack.source, field)
        path = safe_repo_path(root, relative)
        if path is None:
            errors.append(_issue("source_path_invalid", f"source.{field}",
                                 "must be a relative path inside the repository"))
        elif path.is_file():
            out[name] = path.read_bytes()
    server_text = None
    relative = manifest_server_text_path(out["manifest"])
    if relative:
        path = safe_repo_path(root, relative)
        if path is None:
            errors.append(_issue("source_path_invalid", "manifest.server_text_path",
                                 "must be a relative path inside the repository"))
        elif path.is_file():
            server_text = path.read_bytes()
    return SourceFiles(server_text=server_text, **out), errors


def manifest_server_text_path(manifest: bytes | None) -> str | None:
    """``server_text_path`` of a manifest, or ``None`` (absent, blank, unreadable)."""
    if manifest is None:
        return None
    try:
        value = json.loads(manifest.decode("utf-8-sig")).get("server_text_path")
    except (ValueError, AttributeError):
        return None
    return value.strip() or None if isinstance(value, str) else None


def rule_shape_errors(rule: PackRule) -> list[dict[str, str]]:
    """Scope / rule_type / value checks, by the validators the admin writer uses."""
    from fastapi import HTTPException

    from app.api import admin_exam_eligibility as admin

    if rule.layer == "baseline":
        if rule.rule_type in admin._CYCLE_ONLY_RULE_TYPES:
            return [_issue("cycle_only_on_baseline", "rule_type",
                           f"{rule.rule_type} is a cycle-only rule type")]
        if rule.rule_type in _BASELINE_AGE_TYPES:
            return [_issue("baseline_age_rule", "rule_type",
                           "age is cycle-only: author a cycle dob_window instead")]
    try:
        if rule.layer == "baseline":
            admin._validate_rule_shape(
                scope=rule.scope, rule_type=rule.rule_type, value_num=rule.value_num,
                value_text=rule.value_text, reviewer_status="draft", value_json=rule.value_json)
        else:
            admin._validate_cycle_rule(
                scope=rule.scope, rule_type=rule.rule_type, value_num=rule.value_num,
                value_text=rule.value_text, value_json=rule.value_json,
                cutoff_date_basis=None, cutoff_date=None, reviewer_status="draft")
    except HTTPException as exc:
        detail = exc.detail
        if isinstance(detail, dict) and detail.get("error") == "invalid_value_json":
            return [_issue("invalid_value_json", e.get("path", "value_json"), e.get("message", "invalid"))
                    for e in detail.get("errors", [])]
        return [_issue("invalid_rule", "", detail if isinstance(detail, str) else json.dumps(detail))]
    return []


def rule_identity(rule: PackRule) -> tuple:
    """The database's unique key for the rule (315's two cycle indexes; 248's
    baseline index), with the stream as its ``stream_key``."""
    if rule.layer == "cycle" and rule.rule_type == "age_relaxation":
        v = rule.value_json or {}
        return ("cycle", rule.stream_key, "age_relaxation", v.get("kind"), v.get("category"),
                v.get("qualification"), v.get("label"), v.get("region"))
    # Migration 322: the discriminator (reserved_posts region, a standard's
    # stage, a language, a subject level) is part of a cycle rule's identity.
    disc = rule_discriminator(rule.rule_type, rule.value_json) if rule.layer == "cycle" else ""
    return (rule.layer, rule.stream_key, rule.scope, rule.rule_type, disc)


def _schema_errors(exc: ValidationError) -> list[dict[str, str]]:
    out = []
    for err in exc.errors(include_url=False):
        loc = [str(p) for p in err.get("loc", ()) if not str(p).startswith("function-")]
        out.append(_issue("schema_invalid", ".".join(loc), err.get("msg", "invalid")))
    return out


def pack_sha256(raw_bytes: bytes) -> str:
    return hashlib.sha256(raw_bytes).hexdigest()


def lint_pack(
    raw: Any,
    *,
    repo_root: Path | None = None,
    sources: SourceFiles | None = None,
    known_stream_keys: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Lint one decoded pack. ``sources`` overrides reading the manifest, the
    layout text and the server text from ``repo_root``; ``known_stream_keys`` (the exam's existing streams)
    turns the stream check from a warning into an error."""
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

    # ── keys, streams ───────────────────────────────────────────────────────
    seen: set[str] = set()
    for i, rule in enumerate(pack.rules):
        if rule.key in seen:
            errors.append(_issue("duplicate_rule_key", f"rules.{i}.key", f"'{rule.key}' is used twice"))
        seen.add(rule.key)
    stream_keys: set[str] = set()
    known = None if known_stream_keys is None else set(known_stream_keys)
    for i, stream in enumerate(pack.streams):
        if stream.stream_key in stream_keys:
            errors.append(_issue("duplicate_stream_key", f"streams.{i}.stream_key",
                                 f"'{stream.stream_key}' is listed twice"))
        stream_keys.add(stream.stream_key)
        if stream.create_if_missing is None:
            if known is None:
                warnings.append(_issue("stream_unverified", f"streams.{i}.stream_key",
                                       f"'{stream.stream_key}' must already exist for the exam"))
            elif stream.stream_key not in known:
                errors.append(_issue("stream_unresolved", f"streams.{i}.stream_key",
                                     f"'{stream.stream_key}' does not exist for the exam and has no create_if_missing"))

    # ── rules: shape, layer, identity, streams ──────────────────────────────
    identities: dict[tuple, str] = {}
    for i, rule in enumerate(pack.rules):
        base = f"rules.{i}"
        for err in rule_shape_errors(rule):
            path = f"{base}.{err['path']}" if err["path"] else base
            errors.append(_issue(err["code"], path, err["message"]))
        if rule.stream_key is not None and rule.stream_key not in stream_keys:
            errors.append(_issue("unknown_stream_key", f"{base}.stream_key",
                                 f"'{rule.stream_key}' is not in streams[]"))
        identity = rule_identity(rule)
        if identity in identities:
            errors.append(_issue("duplicate_rule_identity", base,
                                 f"same {rule.layer} rule as '{identities[identity]}' "
                                 "(stream, scope and rule type; for an age relaxation its kind, "
                                 "category, qualification and label)"))
        else:
            identities[identity] = rule.key

    # ── ELIG-SCHEMA-2: placement and category scheme ───────────────────────
    cycle_rules = []
    for i, rule in enumerate(pack.rules):
        if rule.layer != "cycle":
            continue
        for err in scope_errors(rule.rule_type, rule.scope, cycle_wide=rule.stream_key is None):
            if err["path"] != "scope":  # the shape check reports scope
                errors.append(_issue("rule_placement", f"rules.{i}.stream_key", err["message"]))
        cycle_rules.append({"rule_type": rule.rule_type, "value_json": rule.value_json, "index": i})
    for err in scheme_errors(cycle_rules):
        errors.append(_issue("category_not_in_scheme", f"rules.{err['index']}.{err['path']}", err["message"]))

    for i, clause in enumerate(pack.not_modelled):
        if not clause.reason.strip():
            errors.append(_issue("not_modelled_reason_missing", f"not_modelled.{i}.reason",
                                 "every clause left out needs a reason"))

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
            errors.append(_issue("manifest_mismatch", "exam_slug",
                                 f"manifest is for '{manifest.exam_slug}'"))
        if manifest.cycle_year != pack.cycle.year:
            errors.append(_issue("manifest_mismatch", "cycle.year",
                                 f"manifest is for {manifest.cycle_year}"))

    pages: list[str] | None = None
    if sources.text is None:
        errors.append(_issue("text_missing", "source.text_path", "source text file not found"))
    else:
        pages = split_pages(sources.text.decode("utf-8-sig", errors="replace"))
        if manifest is not None and len(pages) != manifest.page_count:
            errors.append(_issue("page_count_mismatch", "source.text_path",
                                 f"text has {len(pages)} pages, manifest says {manifest.page_count}"))

    # Evidence is checked against the text the server will extract from the
    # PDF (pypdf), never the layout text: the two differ in tables and columns,
    # and a quote the server cannot find fails the import.
    server_pages: list[str] | None = None
    if manifest is not None and not (manifest.server_text_path or "").strip():
        errors.append(_issue("server_text_missing", "manifest.server_text_path",
                             "the manifest names no server text (<year>.server.txt); "
                             "quotes are not checked against the layout text"))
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
    for i, rule in enumerate(pack.rules):
        base = f"rules.{i}"
        in_bounds = rule.page_end >= rule.page_start and (page_count is None or rule.page_end <= page_count)
        if not in_bounds:
            errors.append(_issue("page_out_of_bounds", f"{base}.page_start",
                                 f"pages {rule.page_start}-{rule.page_end} are not within 1-{page_count}"
                                 if page_count else "page_end is before page_start"))
        words = word_count(rule.evidence_quote)
        if not MIN_QUOTE_WORDS <= words <= MAX_QUOTE_WORDS:
            errors.append(_issue("evidence_quote_length", f"{base}.evidence_quote",
                                 f"{words} words; must be {MIN_QUOTE_WORDS}-{MAX_QUOTE_WORDS}"))
        elif server_pages is not None and in_bounds and not quote_on_pages(
                rule.evidence_quote, server_pages, rule.page_start, rule.page_end):
            errors.append(_issue("evidence_quote_not_found", f"{base}.evidence_quote",
                                 f"not found on page(s) {rule.page_start}-{rule.page_end} "
                                 "of the server text"))
    for i, clause in enumerate(pack.not_modelled):
        if page_count is not None and clause.page > page_count:
            errors.append(_issue("page_out_of_bounds", f"not_modelled.{i}.page",
                                 f"page {clause.page} is not within 1-{page_count}"))

    report["summary"] = {
        "rules": len(pack.rules),
        "cycle_rules": sum(1 for r in pack.rules if r.layer == "cycle"),
        "baseline_rules": sum(1 for r in pack.rules if r.layer == "baseline"),
        "streams": len(pack.streams),
        "streams_to_create_if_missing": sum(1 for s in pack.streams if s.create_if_missing),
        "not_modelled": len(pack.not_modelled),
        "page_count": page_count,
    }
    report["ok"] = not errors
    return report
