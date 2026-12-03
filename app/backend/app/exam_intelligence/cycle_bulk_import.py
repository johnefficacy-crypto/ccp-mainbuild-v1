"""CYC-1 — bulk import of ``public.exam_cycles`` from a reviewed CSV.

Two phases, two admins, one CSV:

* ``commit`` (and its dry-run) — parse + validate + match; refuses if ANY row
  has an error; otherwise creates/updates cycles and lands them
  ``reviewer_status='reviewed'`` AT MOST. New rows carry ``created_by`` = the
  calling admin; ``created_by`` on existing rows is never touched. Commit never
  promotes to ``verified``.
* ``verify`` (and its dry-run) — a SECOND admin posts the same CSV and promotes
  ``reviewed -> verified`` as themselves. It writes no fields: every importable
  value stored must equal the file, so the verifier attests the file they read is
  what is stored. ``review_exam_cycle()``'s reviewer-separation rule applies
  unchanged and is checked at plan time (author unknown or == caller -> row error).

Review state moves ONLY through ``review_exam_cycle()`` (migration 261). No
``exam_cycles`` write in this module carries ``reviewer_status``, including the
rollback.

Atomicity
---------
PostgREST gives no multi-statement transaction and CYC-1 adds no migration, so
"all rows or none" is: (1) the whole file is validated before the first write,
and (2) any failure during apply triggers a compensating rollback (AGENTS.md
pattern 7). Created rows are deleted; updated rows get their field values back
and their status set through the RPC to at most ``reviewed``. A cycle that was
``verified`` before a failed commit therefore ends ``reviewed`` and is listed as
"needs re-verify" — the import cannot and does not restore ``verified`` itself.
Audit rows from a rolled-back run stay (append-only) and a
``…bulk_import.rollback`` row records the reversal.
"""
from __future__ import annotations

import csv
import hashlib
import io
import logging
import re
import uuid
from datetime import date, datetime, timezone
from typing import Any
from urllib.parse import urlsplit

logger = logging.getLogger("career_copilot.exam_intelligence.cycle_bulk_import")

# ── Locked contract (L1) ─────────────────────────────────────────────────────

CSV_COLUMNS: tuple[str, ...] = (
    "cycle_id", "exam_slug", "year", "session", "cycle_name", "status",
    "notification_date", "application_start", "application_end",
    "exam_start", "exam_end", "source_url", "source_note",
    "planner_activation_enabled", "reviewer_note",
)
# Optional 16th column. Commit imports `verified` as `reviewed` (A2).
OPTIONAL_COLUMNS: tuple[str, ...] = ("reviewer_status",)
FILE_REVIEW_STATES = ("", "reviewed", "verified")
MODES = ("commit", "verify")
SESSIONS = ("", "I", "II")
YEAR_MIN, YEAR_MAX = 2020, 2026
MAX_ROWS = 2000
MAX_NOTE_LEN = 500
MAX_REVIEWER_LEN = 200

# Mirrors the exam_cycles.status CHECK (migration 030) and
# admin_exam_intel_cms._CYCLE_STATUSES; a test pins the two together.
CYCLE_STATUSES = ("expected", "open", "active", "closed", "completed", "cancelled")

DATE_FIELDS: tuple[str, ...] = (
    "notification_date", "application_start", "application_end",
    "exam_start", "exam_end",
)

# Reviewed content watched by trg_exam_cycles_block_verified_material_edit
# (migration 261). ``status`` and ``planner_activation_enabled`` are operational
# controls: changing only those does not demote or re-review a verified cycle.
MATERIAL_FIELDS = frozenset({
    "year", "cycle_name", *DATE_FIELDS, "source_url", "metadata",
})

# CSV columns stored inside exam_cycles.metadata (no dedicated column exists).
METADATA_KEYS: tuple[str, ...] = ("session", "source_note")

AUDIT_ACTION = "exam_intel.cms.cycle.bulk_import"
AUDIT_ROLLBACK_ACTION = "exam_intel.cms.cycle.bulk_import.rollback"
AUDIT_NOTES = "cycle_bulk_import"

# ── Official-domain allowlist (L3) — the ONE place it lives ──────────────────
#
# Keyed by conducting organization. ``names`` are matched case-insensitively
# against ``organizations.name`` for the exam's ``conducting_organization_id``.
# A host is allowed when it equals a listed domain or is a subdomain of one.
# An exam whose organization is absent from this table fails closed.
OFFICIAL_DOMAINS: tuple[dict[str, tuple[str, ...]], ...] = (
    {"names": ("Union Public Service Commission", "UPSC"),
     "domains": ("upsc.gov.in",)},
    {"names": ("Staff Selection Commission", "SSC"),
     "domains": ("ssc.gov.in", "ssc.nic.in")},
    {"names": ("Institute of Banking Personnel Selection", "IBPS"),
     "domains": ("ibps.in",)},
    {"names": ("Reserve Bank of India", "RBI"),
     "domains": ("rbi.org.in", "opportunities.rbi.org.in")},
    {"names": ("Securities and Exchange Board of India", "SEBI"),
     "domains": ("sebi.gov.in",)},
    {"names": ("Pension Fund Regulatory and Development Authority", "PFRDA"),
     "domains": ("pfrda.org.in",)},
    {"names": ("International Financial Services Centres Authority", "IFSCA"),
     "domains": ("ifsca.gov.in",)},
    {"names": ("National Bank for Agriculture and Rural Development", "NABARD"),
     "domains": ("nabard.org",)},
    {"names": ("State Bank of India", "SBI"),
     "domains": ("sbi.co.in", "sbi.bank.in")},
    {"names": ("Life Insurance Corporation of India", "LIC"),
     "domains": ("licindia.in",)},
    {"names": ("Railway Recruitment Boards", "Railway Recruitment Board", "RRB"),
     "domains": (
         "rrbcdg.gov.in", "rrbahmedabad.gov.in", "rrbajmer.gov.in",
         "rrbald.gov.in", "rrbbnc.gov.in", "rrbbhopal.gov.in", "rrbbpl.nic.in",
         "rrbbbs.gov.in", "rrbbilaspur.gov.in", "rrbchennai.gov.in",
         "rrbgkp.gov.in", "rrbguwahati.gov.in", "rrbjammu.nic.in",
         "rrbkolkata.gov.in", "rrbmalda.gov.in", "rrbmumbai.gov.in",
         "rrbmuzaffarpur.gov.in", "rrbpatna.gov.in", "rrbranchi.gov.in",
         "rrbsecunderabad.gov.in", "rrbsecunderabad.nic.in",
         "rrbsiliguri.gov.in", "rrbthiruvananthapuram.gov.in",
         "rrbapply.gov.in", "indianrailways.gov.in",
     )},
    {"names": ("National Testing Agency", "NTA"),
     "domains": ("nta.ac.in", "nta.nic.in")},
    {"names": ("Central Board of Secondary Education", "CBSE"),
     "domains": ("cbse.gov.in", "ctet.nic.in")},
)

_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class CycleImportError(ValueError):
    """File-level problem: nothing can be planned (maps to HTTP 422)."""


class CycleImportApplyError(RuntimeError):
    """Apply failed after validation; carries the rollback outcome (HTTP 500)."""

    def __init__(
        self, message: str, *, rolled_back: bool, rollback_errors: list[str],
        needs_reverify: list[dict[str, Any]],
    ):
        super().__init__(message)
        self.rolled_back = rolled_back
        self.rollback_errors = rollback_errors
        self.needs_reverify = needs_reverify


# ── Small helpers ────────────────────────────────────────────────────────────


def _norm(value: Any) -> str:
    return " ".join(str(value or "").split()).casefold()


def domains_for_organization(org_name: str | None) -> tuple[str, ...] | None:
    key = _norm(org_name)
    if not key:
        return None
    for entry in OFFICIAL_DOMAINS:
        if any(_norm(n) == key for n in entry["names"]):
            return entry["domains"]
    return None


def host_allowed(host: str, domains: tuple[str, ...]) -> bool:
    host = (host or "").lower().rstrip(".")
    return any(host == d or host.endswith("." + d) for d in domains)


def _is_uuid(value: str) -> bool:
    try:
        uuid.UUID(value)
        return True
    except (ValueError, AttributeError, TypeError):
        return False


def _date_str(value: Any) -> str | None:
    """Normalise a DB date/timestamp value to ``YYYY-MM-DD`` (or None)."""
    if value in (None, ""):
        return None
    return str(value)[:10]


def review_reason(reviewer: str) -> str:
    return f"CYC-1 bulk import; CSV reviewed by {reviewer}"


def verify_reason(reviewer: str) -> str:
    return f"CYC-1 bulk verify; CSV reviewed by {reviewer}"


# ── CSV parsing (L1) ─────────────────────────────────────────────────────────


def parse_csv(content: bytes) -> list[tuple[int, dict[str, str]]]:
    """Return ``[(line_number, {column: stripped value})]``.

    Lines whose first cell starts with ``#`` and blank lines are ignored, so the
    template's commented example rows are inert. The header must be exactly
    ``CSV_COLUMNS`` (names and order), optionally followed by ``reviewer_status``.
    """
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise CycleImportError(f"CSV must be UTF-8: {exc}") from exc

    reader = csv.reader(io.StringIO(text, newline=""))
    header: list[str] | None = None
    rows: list[tuple[int, dict[str, str]]] = []
    try:
        for cells in reader:
            line = reader.line_num
            if not cells or all(not c.strip() for c in cells):
                continue
            if cells[0].lstrip().startswith("#"):
                continue
            if header is None:
                header = [c.strip() for c in cells]
                if tuple(header) not in (CSV_COLUMNS, CSV_COLUMNS + OPTIONAL_COLUMNS):
                    raise CycleImportError(
                        "CSV header must be exactly: " + ",".join(CSV_COLUMNS)
                        + " (optionally followed by reviewer_status)"
                    )
                continue
            if len(cells) != len(header):
                raise CycleImportError(
                    f"line {line}: expected {len(header)} columns, got {len(cells)}"
                )
            row = dict.fromkeys(OPTIONAL_COLUMNS, "")
            row.update({k: v.strip() for k, v in zip(header, cells)})
            rows.append((line, row))
    except csv.Error as exc:
        raise CycleImportError(f"CSV parse failed: {exc}") from exc

    if header is None:
        raise CycleImportError("CSV is empty: header row is required")
    if not rows:
        raise CycleImportError("CSV has no data rows")
    if len(rows) > MAX_ROWS:
        raise CycleImportError(f"CSV has {len(rows)} rows; the limit is {MAX_ROWS}")
    return rows


# ── Row validation (L3, per-row rules) ───────────────────────────────────────


def _parse_row(raw: dict[str, str]) -> tuple[dict[str, Any], list[str]]:
    errors: list[str] = []
    out: dict[str, Any] = {"exam_slug": raw["exam_slug"], "cycle_id": raw["cycle_id"] or None}

    if out["cycle_id"] and not _is_uuid(out["cycle_id"]):
        errors.append("cycle_id: must be a UUID or empty")
    if not raw["exam_slug"]:
        errors.append("exam_slug: required")

    year: int | None = None
    if not re.fullmatch(r"\d{4}", raw["year"]):
        errors.append("year: must be a 4-digit year")
    else:
        year = int(raw["year"])
        if not YEAR_MIN <= year <= YEAR_MAX:
            errors.append(f"year: must be between {YEAR_MIN} and {YEAR_MAX}")
    out["year"] = year

    if raw["session"] not in SESSIONS:
        errors.append('session: must be "", "I" or "II"')
    out["session"] = raw["session"]

    if not raw["cycle_name"]:
        errors.append("cycle_name: required")
    out["cycle_name"] = raw["cycle_name"]

    if raw["status"] not in CYCLE_STATUSES:
        errors.append(f"status: must be one of {list(CYCLE_STATUSES)}")
    out["status"] = raw["status"]

    parsed_dates: dict[str, date | None] = {}
    for field in DATE_FIELDS:
        value = raw[field]
        parsed: date | None = None
        if value:
            if not _ISO_DATE_RE.match(value):
                errors.append(f"{field}: must be ISO YYYY-MM-DD or empty")
            else:
                try:
                    parsed = date.fromisoformat(value)
                except ValueError:
                    errors.append(f"{field}: not a real calendar date")
        parsed_dates[field] = parsed
        out[field] = parsed.isoformat() if parsed else None

    present = [(f, parsed_dates[f]) for f in DATE_FIELDS if parsed_dates[f]]
    for (f1, d1), (f2, d2) in zip(present, present[1:]):
        if d1 > d2:  # type: ignore[operator]
            errors.append(f"date order: {f1} ({d1}) must be on or before {f2} ({d2})")

    exam_start = parsed_dates["exam_start"]
    if exam_start and year is not None and not year - 1 <= exam_start.year <= year + 1:
        errors.append(
            f"exam_start: year {exam_start.year} must be within {year - 1}..{year + 1}"
        )

    url = raw["source_url"]
    host = ""
    if not url:
        errors.append("source_url: required")
    else:
        try:
            parts = urlsplit(url)
            host = (parts.hostname or "").lower()
        except ValueError:
            parts = None
        if parts is None or parts.scheme != "https" or not host:
            errors.append("source_url: must be an https URL")
            host = ""
    out["source_url"] = url or None
    out["_host"] = host

    flag = raw["planner_activation_enabled"].lower()
    if flag not in ("", "true", "false"):
        errors.append('planner_activation_enabled: must be "true", "false" or empty')
    out["planner_activation_enabled"] = flag == "true"

    if raw["reviewer_status"] not in FILE_REVIEW_STATES:
        errors.append('reviewer_status: must be "reviewed", "verified" or empty')
    out["reviewer_status"] = raw["reviewer_status"]

    for field in ("source_note", "reviewer_note"):
        if len(raw[field]) > MAX_NOTE_LEN:
            errors.append(f"{field}: at most {MAX_NOTE_LEN} characters")
        out[field] = raw[field]

    return out, errors


# ── DB reads ─────────────────────────────────────────────────────────────────


def _load_exams(supabase: Any, slugs: set[str]) -> dict[str, dict[str, Any]]:
    if not slugs:
        return {}
    rows = (
        supabase.table("exams")
        .select("id, slug, name, is_active, conducting_organization_id")
        .in_("slug", sorted(slugs))
        .execute()
        .data
    ) or []
    return {r["slug"]: r for r in rows}


def _load_org_names(supabase: Any, org_ids: set[str]) -> dict[str, str]:
    if not org_ids:
        return {}
    rows = (
        supabase.table("organizations")
        .select("id, name")
        .in_("id", sorted(org_ids))
        .execute()
        .data
    ) or []
    return {str(r["id"]): r.get("name") or "" for r in rows}


def _load_cycles(supabase: Any, exam_ids: set[str], cycle_ids: set[str]) -> dict[str, dict[str, Any]]:
    found: dict[str, dict[str, Any]] = {}
    if exam_ids:
        for r in (
            supabase.table("exam_cycles").select("*")
            .in_("exam_id", sorted(exam_ids)).execute().data
        ) or []:
            found[str(r["id"])] = dict(r)
    missing = sorted(c for c in cycle_ids if c not in found)
    if missing:
        for r in (
            supabase.table("exam_cycles").select("*")
            .in_("id", missing).execute().data
        ) or []:
            found[str(r["id"])] = dict(r)
    return found


# ── Planning (L2 matching + L3 cross-row rules) ──────────────────────────────


def _desired_state(parsed: dict[str, Any], existing: dict[str, Any] | None) -> dict[str, Any]:
    metadata = dict((existing or {}).get("metadata") or {})
    for key in METADATA_KEYS:
        if parsed[key]:
            metadata[key] = parsed[key]
        else:
            metadata.pop(key, None)
    state = {
        "year": parsed["year"],
        "cycle_name": parsed["cycle_name"],
        "status": parsed["status"],
        "source_url": parsed["source_url"],
        "planner_activation_enabled": parsed["planner_activation_enabled"],
        "metadata": metadata,
    }
    for field in DATE_FIELDS:
        state[field] = parsed[field]
    return state


def _diff(existing: dict[str, Any], desired: dict[str, Any]) -> dict[str, dict[str, Any]]:
    diffs: dict[str, dict[str, Any]] = {}
    for field, new in desired.items():
        if field == "metadata":
            old_meta = existing.get("metadata") or {}
            for key in METADATA_KEYS:
                if (old_meta.get(key) or None) != (new.get(key) or None):
                    diffs[f"metadata.{key}"] = {"from": old_meta.get(key), "to": new.get(key)}
            continue
        old = existing.get(field)
        if field in DATE_FIELDS:
            old = _date_str(old)
        elif field == "planner_activation_enabled":
            old = bool(old)
        if old != new:
            diffs[field] = {"from": old, "to": new}
    return diffs


def _is_material(diffs: dict[str, Any]) -> bool:
    return any(k.split(".", 1)[0] in MATERIAL_FIELDS for k in diffs)


def build_plan(
    supabase: Any,
    actor: dict[str, Any],
    content: bytes,
    *,
    reviewer: str,
    mode: str = "commit",
) -> dict[str, Any]:
    """Parse, validate and match every row. Performs reads only."""
    if mode not in MODES:
        raise CycleImportError(f"mode must be one of {list(MODES)}")
    reviewer = (reviewer or "").strip()
    if not reviewer or len(reviewer) > MAX_REVIEWER_LEN:
        raise CycleImportError(f"reviewer is required (1-{MAX_REVIEWER_LEN} characters)")
    actor_id = str(actor.get("id") or "")

    raw_rows = parse_csv(content)
    entries: list[dict[str, Any]] = []
    for line, raw in raw_rows:
        parsed, errors = _parse_row(raw)
        entries.append({"row_num": line, "parsed": parsed, "errors": errors,
                        "existing": None, "exam": None})

    exams = _load_exams(supabase, {e["parsed"]["exam_slug"] for e in entries if e["parsed"]["exam_slug"]})
    org_names = _load_org_names(
        supabase,
        {str(x["conducting_organization_id"]) for x in exams.values()
         if x.get("conducting_organization_id")},
    )
    cycles = _load_cycles(
        supabase,
        {str(x["id"]) for x in exams.values()},
        {e["parsed"]["cycle_id"] for e in entries
         if e["parsed"]["cycle_id"] and _is_uuid(e["parsed"]["cycle_id"])},
    )
    by_exam: dict[str, list[dict[str, Any]]] = {}
    for c in cycles.values():
        by_exam.setdefault(str(c["exam_id"]), []).append(c)

    # exam, source host allowlist, in-file name uniqueness
    seen_names: dict[tuple[str, str], int] = {}
    for e in entries:
        p, errs = e["parsed"], e["errors"]
        slug = p["exam_slug"]
        exam = exams.get(slug) if slug else None
        if slug and exam is None:
            errs.append(f"exam_slug: '{slug}' does not exist")
        elif exam is not None and not exam.get("is_active"):
            errs.append(f"exam_slug: '{slug}' is not active")
            exam = None
        e["exam"] = exam

        if exam is not None and p["_host"]:
            org_id = exam.get("conducting_organization_id")
            org_name = org_names.get(str(org_id)) if org_id else None
            domains = domains_for_organization(org_name)
            if not org_id:
                errs.append("source_url: exam has no conducting organization; cannot check the official-domain allowlist")
            elif domains is None:
                errs.append(f"source_url: no official-domain allowlist for organization '{org_name}'")
            elif not host_allowed(p["_host"], domains):
                errs.append(
                    f"source_url: host '{p['_host']}' is not an official domain for '{org_name}' "
                    f"(allowed: {', '.join(domains)})"
                )

        if slug and p["cycle_name"]:
            key = (slug, _norm(p["cycle_name"]))
            if key in seen_names:
                errs.append(
                    f"cycle_name: duplicate of line {seen_names[key]} for exam '{slug}' in this file"
                )
            else:
                seen_names[key] = e["row_num"]

    # L2 matching
    claimed: dict[str, int] = {}
    for e in entries:
        p, errs, exam = e["parsed"], e["errors"], e["exam"]
        if exam is None:
            continue
        exam_id = str(exam["id"])
        existing: dict[str, Any] | None = None
        if p["cycle_id"]:
            if not _is_uuid(p["cycle_id"]):
                continue
            existing = cycles.get(str(uuid.UUID(p["cycle_id"]))) or cycles.get(p["cycle_id"])
            if existing is None:
                errs.append(f"cycle_id: {p['cycle_id']} does not exist")
                continue
            if str(existing["exam_id"]) != exam_id:
                errs.append(f"cycle_id: {p['cycle_id']} does not belong to exam '{p['exam_slug']}'")
                continue
        elif p["cycle_name"]:
            matches = [c for c in by_exam.get(exam_id, []) if c.get("cycle_name") == p["cycle_name"]]
            if len(matches) > 1:
                errs.append(
                    f"cycle_name: '{p['cycle_name']}' matches {len(matches)} existing cycles "
                    "for this exam; supply cycle_id"
                )
                continue
            existing = matches[0] if matches else None

        if existing is not None:
            cid = str(existing["id"])
            if cid in claimed:
                errs.append(f"row targets the same cycle as line {claimed[cid]}")
                continue
            claimed[cid] = e["row_num"]
            # exam_cycles unique(exam_id, year, cycle_name) — migration 030.
            clash = next(
                (c for c in by_exam.get(exam_id, [])
                 if str(c["id"]) != cid and c.get("year") == p["year"]
                 and c.get("cycle_name") == p["cycle_name"]),
                None,
            )
            if clash is not None:
                errs.append(
                    f"cycle_name: another cycle ({clash['id']}) already holds "
                    f"({p['year']}, '{p['cycle_name']}') for this exam"
                )
        e["existing"] = existing

    # At most one planner_activation_enabled=true per exam (file + DB combined).
    targeted = set(claimed)
    for exam in {str(e["exam"]["id"]): e["exam"] for e in entries if e["exam"]}.values():
        exam_id = str(exam["id"])
        file_true = [e for e in entries
                     if e["exam"] is not None and str(e["exam"]["id"]) == exam_id
                     and e["parsed"]["planner_activation_enabled"]]
        if not file_true:
            continue
        db_true = [c for c in by_exam.get(exam_id, [])
                   if c.get("planner_activation_enabled") and str(c["id"]) not in targeted]
        if len(file_true) + len(db_true) > 1:
            others = [f"line {e['row_num']}" for e in file_true] + [
                f"existing cycle {c['id']} ('{c.get('cycle_name')}')" for c in db_true
            ]
            for e in file_true:
                e["errors"].append(
                    "planner_activation_enabled: at most one cycle per exam may be enabled; "
                    "enabled after this import: " + ", ".join(others)
                )

    # Action + diffs. ``commit`` plans writes up to `reviewed`; ``verify`` plans
    # the second admin's reviewed -> verified promotion and writes no fields.
    report_rows: list[dict[str, Any]] = []
    for e in entries:
        p, errs, exam, existing = e["parsed"], e["errors"], e["exam"], e["existing"]
        diffs: dict[str, Any] = {}
        notes: list[str] = []
        action = "error"
        if not errs and exam is not None:
            desired = _desired_state(p, existing)
            e["desired"] = desired
            if mode == "verify":
                action = _plan_verify_row(existing, desired, actor_id, errs, diffs)
            else:
                action = _plan_commit_row(p, existing, desired, diffs, notes, errs)
        if errs:
            action = "error"
        e["action"], e["diffs"] = action, diffs
        report_rows.append({
            "row_num": e["row_num"],
            "exam_slug": p["exam_slug"],
            "cycle_name": p["cycle_name"],
            "cycle_id": str(existing["id"]) if existing else None,
            "action": action,
            "diffs": diffs if action != "error" else {},
            "notes": notes if action != "error" else [],
            "errors": list(errs),
        })

    actions = ("verify", "skip", "error") if mode == "verify" else ("create", "update", "skip", "error")
    totals = {a: sum(1 for r in report_rows if r["action"] == a) for a in actions}
    totals["rows"] = len(report_rows)
    return {
        "ok": totals["error"] == 0,
        "mode": mode,
        "reviewer": reviewer,
        "file_sha256": hashlib.sha256(content).hexdigest(),
        "totals": totals,
        "rows": report_rows,
        "_entries": entries,
    }


def _plan_commit_row(
    parsed: dict[str, Any],
    existing: dict[str, Any] | None,
    desired: dict[str, Any],
    diffs: dict[str, Any],
    notes: list[str],
    errs: list[str],
) -> str:
    """Commit never goes past `reviewed` (A2)."""
    if parsed["reviewer_status"] == "verified":
        notes.append(
            "file says reviewer_status=verified; imported as reviewed — "
            "a second admin must run verify mode"
        )
    if existing is None:
        diffs.update({k: {"from": None, "to": v} for k, v in desired.items()
                      if k != "metadata" and v not in (None, False)})
        for key in METADATA_KEYS:
            if desired["metadata"].get(key):
                diffs[f"metadata.{key}"] = {"from": None, "to": desired["metadata"][key]}
        diffs["reviewer_status"] = {"from": None, "to": "reviewed"}
        return "create"

    diffs.update(_diff(existing, desired))
    current = existing.get("reviewer_status") or "draft"
    if current == "draft":
        diffs["reviewer_status"] = {"from": "draft", "to": "reviewed"}
    elif current == "verified" and _is_material(diffs):
        if not existing.get("created_by"):
            # created_by is never stamped on existing rows (A1), and
            # review_exam_cycle() refuses -> verified without an author. Demoting
            # this live cycle would leave no path back to verified.
            errs.append(
                "cycle is verified and has no author (created_by); a material edit "
                "would demote it with no way to re-verify it"
            )
            return "error"
        diffs["reviewer_status"] = {"from": "verified", "to": "reviewed"}
        notes.append(
            "cycle is verified; this edit demotes it to reviewed and hides it from "
            "aspirants until a second admin runs verify mode"
        )
    if not diffs:
        if current == "reviewed":
            notes.append("already imported; awaiting verify mode by a second admin")
        return "skip"
    return "update"


def _plan_verify_row(
    existing: dict[str, Any] | None,
    desired: dict[str, Any],
    actor_id: str,
    errs: list[str],
    diffs: dict[str, Any],
) -> str:
    """Verify writes no fields: the verifier attests the file equals what is stored (A3)."""
    if existing is None:
        errs.append("cycle does not exist; run commit mode first")
        return "error"
    for field in _diff(existing, desired):
        errs.append(f"stored value differs from file: {field}")
    current = existing.get("reviewer_status") or "draft"
    if current == "verified":
        return "error" if errs else "skip"
    if current != "reviewed":
        errs.append(f"cycle is '{current}', not 'reviewed'; run commit mode first")
    creator = existing.get("created_by")
    if not creator:
        errs.append(
            "reviewer_separation: cycle has no author (created_by); it cannot be "
            "verified through the import"
        )
    elif str(creator) == actor_id:
        errs.append(
            "reviewer_separation: you authored this cycle; a different admin must verify it"
        )
    if errs:
        return "error"
    diffs["reviewer_status"] = {"from": "reviewed", "to": "verified"}
    return "verify"


def public_report(plan: dict[str, Any], *, mode: str, committed: bool) -> dict[str, Any]:
    return {
        "ok": plan["ok"],
        "mode": mode,
        "committed": committed,
        "reviewer": plan["reviewer"],
        "file_sha256": plan["file_sha256"],
        "totals": plan["totals"],
        "rows": plan["rows"],
    }


# ── Apply ────────────────────────────────────────────────────────────────────


def _review(supabase: Any, actor: dict, cycle_id: str, expected: str, target: str, reason: str) -> None:
    supabase.rpc(
        "review_exam_cycle",
        {
            "p_cycle_id": cycle_id,
            "p_expected_status": expected,
            "p_target_status": target,
            "p_reason": reason,
            "p_actor_id": actor.get("id"),
            "p_actor_email": actor.get("email"),
        },
    ).execute()


def _audit(supabase: Any, actor: dict, action: str, entity_id: str | None, new_value: dict) -> None:
    """Audit insert that RAISES — a bulk-import write without its audit row rolls back."""
    supabase.table("admin_audit_logs").insert({
        "actor_id": actor.get("id"),
        "actor_email": actor.get("email"),
        "action": action,
        "entity_type": "exam_cycle",
        "entity_id": entity_id,
        "new_value": new_value,
        "notes": AUDIT_NOTES,
    }).execute()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# Field values put back by a rollback. Review-state columns (reviewer_status,
# reviewed_by, reviewed_at) are deliberately absent: review state moves only
# through review_exam_cycle().
_SNAPSHOT_FIELDS = (
    "year", "cycle_name", "status", *DATE_FIELDS, "source_url", "metadata",
    "planner_activation_enabled", "updated_at",
)


def _current_status(supabase: Any, cycle_id: str) -> str:
    rows = (
        supabase.table("exam_cycles").select("id, reviewer_status")
        .eq("id", cycle_id).limit(1).execute().data
    ) or []
    if not rows:
        raise RuntimeError("cycle no longer exists")
    return rows[0].get("reviewer_status") or "draft"


def _rollback(
    supabase: Any, actor: dict, undo: list[dict[str, Any]], reason: str,
) -> tuple[list[str], list[dict[str, Any]]]:
    """Undo applied steps in reverse. Returns ``(errors, needs_reverify)``.

    Review state is restored ONLY through review_exam_cycle() and never past
    `reviewed`: a cycle that was `verified` before the run ends `reviewed` and is
    returned in ``needs_reverify`` for a second admin to verify again.
    """
    errors: list[str] = []
    needs_reverify: list[dict[str, Any]] = []
    for step in reversed(undo):
        cycle_id = step["id"]
        try:
            if step["kind"] == "created":
                supabase.table("exam_cycles").delete().eq("id", cycle_id).execute()
                continue
            if step["kind"] == "verified":
                if _current_status(supabase, cycle_id) == "verified":
                    _review(supabase, actor, cycle_id, "verified", "reviewed", reason)
                continue
            snap = step["snapshot"]
            prior = snap.get("reviewer_status") or "draft"
            current = _current_status(supabase, cycle_id)
            if step["material"] and current != "draft":
                # The 261 trigger admits a material restore only on a draft row.
                _review(supabase, actor, cycle_id, current, "draft", reason)
                current = "draft"
            supabase.table("exam_cycles").update(
                {f: snap.get(f) for f in _SNAPSHOT_FIELDS}
            ).eq("id", cycle_id).execute()
            if current == "draft" and prior in ("reviewed", "verified"):
                _review(supabase, actor, cycle_id, "draft", "reviewed", reason)
                current = "reviewed"
            elif prior == "draft" and current != "draft":
                _review(supabase, actor, cycle_id, current, "draft", reason)
            if prior == "verified" and current != "verified":
                needs_reverify.append({
                    "cycle_id": cycle_id,
                    "exam_slug": step["exam_slug"],
                    "year": snap.get("year"),
                    "cycle_name": snap.get("cycle_name"),
                })
        except Exception as exc:  # noqa: BLE001
            logger.exception("cycle bulk import rollback failed for %s", cycle_id)
            errors.append(f"{cycle_id}: {exc}")
    return errors, needs_reverify


def _fail(
    supabase: Any, actor: dict, plan: dict[str, Any], undo: list[dict[str, Any]],
    current_row: int | None, exc: Exception,
) -> CycleImportApplyError:
    logger.exception("cycle bulk %s failed at line %s; rolling back", plan["mode"], current_row)
    reason = f"CYC-1 bulk {plan['mode']} rollback; CSV reviewed by {plan['reviewer']}"
    rollback_errors, needs_reverify = _rollback(supabase, actor, undo, reason)
    try:
        _audit(supabase, actor, AUDIT_ROLLBACK_ACTION, None, {
            "mode": plan["mode"],
            "caller_id": actor.get("id"),
            "file_sha256": plan["file_sha256"],
            "failed_row_num": current_row,
            "error": str(exc),
            "rolled_back_cycle_ids": [s["id"] for s in undo],
            "rollback_errors": rollback_errors,
            "needs_reverify": needs_reverify,
        })
    except Exception:  # noqa: BLE001
        logger.exception("cycle bulk import rollback audit failed")
    return CycleImportApplyError(
        f"{plan['mode']} failed at line {current_row}: {exc}",
        rolled_back=not rollback_errors,
        rollback_errors=rollback_errors,
        needs_reverify=needs_reverify,
    )


def _audit_row(plan: dict[str, Any], actor: dict, e: dict[str, Any], reason: str) -> dict[str, Any]:
    return {
        "mode": plan["mode"],
        "caller_id": actor.get("id"),
        "file_sha256": plan["file_sha256"],
        "action": e["action"],
        "row_num": e["row_num"],
        "exam_slug": e["parsed"]["exam_slug"],
        "diffs": e["diffs"],
        "reason": reason,
        "reviewer": plan["reviewer"],
        "reviewer_note": e["parsed"]["reviewer_note"] or None,
        "previous": e["existing"],
    }


def apply_plan(supabase: Any, actor: dict[str, Any], plan: dict[str, Any]) -> dict[str, Any]:
    """Apply a fully valid COMMIT plan: rows land `reviewed` at most. Raises
    ``CycleImportError`` if any row has an error (nothing written) and
    ``CycleImportApplyError`` after a rollback."""
    if not plan["ok"]:
        raise CycleImportError("commit refused: the file has rows with errors")
    if plan["mode"] != "commit":
        raise CycleImportError("apply_plan takes a commit plan")

    reason = review_reason(plan["reviewer"])
    report_by_row = {r["row_num"]: r for r in plan["rows"]}
    undo: list[dict[str, Any]] = []
    current_row: int | None = None
    try:
        for e in plan["_entries"]:
            if e["action"] not in ("create", "update"):
                continue
            current_row = e["row_num"]
            desired, existing = e["desired"], e["existing"]

            if e["action"] == "create":
                inserted = (
                    supabase.table("exam_cycles")
                    .insert({**desired, "exam_id": e["exam"]["id"], "created_by": actor.get("id")})
                    .execute().data
                ) or []
                if not inserted or not inserted[0].get("id"):
                    raise RuntimeError("insert returned no row")
                cycle_id = str(inserted[0]["id"])
                undo.append({"kind": "created", "id": cycle_id})
                _review(supabase, actor, cycle_id, "draft", "reviewed", reason)
                report_by_row[e["row_num"]]["cycle_id"] = cycle_id
            else:
                cycle_id = str(existing["id"])
                material = _is_material(e["diffs"])
                undo.append({"kind": "updated", "id": cycle_id, "snapshot": dict(existing),
                             "material": material, "exam_slug": e["parsed"]["exam_slug"]})
                current = existing.get("reviewer_status") or "draft"
                changed = {k.split(".", 1)[0] for k in e["diffs"]} - {"reviewer_status"}
                if current != "draft" and material:
                    # Allowed path: verified|reviewed -> draft through the RPC.
                    _review(supabase, actor, cycle_id, current, "draft", reason)
                    current = "draft"
                patch = {f: desired[f] for f in changed}
                if patch:
                    patch["updated_at"] = _now_iso()
                    supabase.table("exam_cycles").update(patch).eq("id", cycle_id).execute()
                if current == "draft":
                    _review(supabase, actor, cycle_id, "draft", "reviewed", reason)

            _audit(supabase, actor, AUDIT_ACTION, cycle_id, _audit_row(plan, actor, e, reason))
    except Exception as exc:  # noqa: BLE001
        raise _fail(supabase, actor, plan, undo, current_row, exc) from exc

    return public_report(plan, mode="commit", committed=True)


def apply_verify_plan(supabase: Any, actor: dict[str, Any], plan: dict[str, Any]) -> dict[str, Any]:
    """Apply a fully valid VERIFY plan: reviewed -> verified through the RPC, as
    the calling admin. Writes no cycle fields. A failure demotes every cycle this
    run promoted back to `reviewed`."""
    if not plan["ok"]:
        raise CycleImportError("verify refused: the file has rows with errors")
    if plan["mode"] != "verify":
        raise CycleImportError("apply_verify_plan takes a verify plan")

    reason = verify_reason(plan["reviewer"])
    undo: list[dict[str, Any]] = []
    current_row: int | None = None
    try:
        for e in plan["_entries"]:
            if e["action"] != "verify":
                continue
            current_row = e["row_num"]
            cycle_id = str(e["existing"]["id"])
            undo.append({"kind": "verified", "id": cycle_id})
            _review(supabase, actor, cycle_id, "reviewed", "verified", reason)
            _audit(supabase, actor, AUDIT_ACTION, cycle_id, _audit_row(plan, actor, e, reason))
    except Exception as exc:  # noqa: BLE001
        raise _fail(supabase, actor, plan, undo, current_row, exc) from exc

    return public_report(plan, mode="verify", committed=True)
