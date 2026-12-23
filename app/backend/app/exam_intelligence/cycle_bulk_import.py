"""CYC-1 / CYC-2 — bulk import of ``public.exam_cycles`` + their ``exam_phases`` dates.

CSV grain (CYC-2): one row per (cycle, phase). Rows are grouped into cycles by
``(exam_slug, cycle_name)``; cycle-level columns must be identical across a
group. A row with phase_name/phase_start/phase_end all blank is a cycle-only row.

* Cycle ``exam_start`` / ``exam_end`` are DERIVED: min(phase_start) /
  max(phase_end) over ALL of the cycle's phases as they stand after the import
  (stored + file), excluding "PYQ Archive" phases and phases whose status is
  ``cancelled``. They are never read from the CSV. A cycle-only row leaves the
  stored values untouched, and so does a cycle whose own status is ``cancelled``
  (all of its phases are cancelled, so there is nothing to derive from).
* ``application_start`` / ``application_end`` are not accepted and never written.
* ``phase_name`` must match (case/space-insensitive) one of the exam's phases:
  its exam-level phases (``exam_cycle_id`` NULL — for most exams the only ones)
  or a phase on any of its cycles, excluding names containing "PYQ Archive" and
  phases with status ``cancelled``. If the cycle already has a phase of that
  name it is updated; otherwise it is created by copying the structure of the
  latest verified cycle's phase of that name, else the exam-level phase of that
  name. A phase is never created from a typed name.
* A blank ``phase_start`` / ``phase_end`` never overwrites a stored value, and
  phases on the cycle that the file does not mention are left untouched.
* Phase ``status`` is derived from the dates vs today (``cancelled`` when the
  cycle is cancelled).

Two phases, two admins, one CSV:

* ``commit`` (and its dry-run) — parse + validate + match; refuses if ANY row
  has an error; otherwise writes phases + cycle and lands the cycle
  ``reviewer_status='reviewed'`` AT MOST. New cycles carry ``created_by`` = the
  calling admin. On an existing cycle a non-NULL ``created_by`` is never
  overwritten; a NULL one is stamped with the caller only when this commit makes
  a material edit to the cycle (C7), so the cycle has an author a second admin
  can verify against. A rollback puts the NULL back.
* ``verify`` (and its dry-run) — a SECOND admin posts the same CSV and promotes
  ``reviewed -> verified`` as themselves. It writes no fields: every importable
  cycle value AND every phase_start/phase_end stored must equal the file.
  ``review_exam_cycle()``'s reviewer-separation rule applies unchanged.
* ``verify`` with ``single_operator`` (CYC-SINGLE-1, migration 325) — the
  author may verify their own cycle when ELIG_SINGLE_OPERATOR_REVIEW is on (the
  API checks the flag) and the stored source_url is an https URL on the
  official-domain allowlist below. Every other verify check still applies; the
  RPC records ``review_mode='single_operator'`` in the audit row.

Review state moves ONLY through ``review_exam_cycle()`` (migration 261). No
``exam_cycles`` write in this module carries ``reviewer_status``, including the
rollback. ``exam_phases`` has no review lifecycle and no trigger of its own
(030 / 165 / 210; the 261 trigger is on ``exam_cycles`` only), so the importer
applies the cycle's gate to it: a phase date change or phase creation is a
material edit of the cycle — written only while the cycle is ``draft``, after
which the cycle is re-reviewed. A phase ``status``-only refresh is operational
(like the cycle's own ``status``) and does not demote the cycle.

Atomicity
---------
PostgREST gives no multi-statement transaction and this adds no migration, so
"all rows or none" is: (1) the whole file is validated before the first write,
and (2) any failure during apply triggers a compensating rollback (AGENTS.md
pattern 7). Created cycles and phases are deleted; updated cycles and phases
get their field values back and the cycle's status is set through the RPC to at
most ``reviewed``. A cycle that was ``verified`` before a failed commit
therefore ends ``reviewed`` and is listed as "needs re-verify". Audit rows from
a rolled-back run stay (append-only) and a ``…bulk_import.rollback`` row
records the reversal.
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
from zoneinfo import ZoneInfo

from app.common.pagination import in_chunks
from app.exam_intelligence.official_domains import (  # noqa: F401 - re-exported
    OFFICIAL_DOMAINS,
    REVIEW_MODES,
    SINGLE_OPERATOR_MIN_REASON,
    domains_for_organization,
    host_allowed,
    single_operator_source_problem,
    source_host,
)

logger = logging.getLogger("career_copilot.exam_intelligence.cycle_bulk_import")

# ── Locked contract (CYC-2 C1) ───────────────────────────────────────────────

CSV_COLUMNS: tuple[str, ...] = (
    "exam_slug", "cycle_id", "year", "session", "cycle_name", "status",
    "notification_date", "phase_name", "phase_start", "phase_end",
    "source_url", "source_note", "planner_activation_enabled",
)
# CYC-1 columns that are no longer accepted (C2/C3): a header carrying one is refused.
REMOVED_COLUMNS: tuple[str, ...] = (
    "application_start", "application_end", "exam_start", "exam_end",
    "reviewer_note", "reviewer_status",
)
# Must be identical on every row of one (exam_slug, cycle_name) group.
CYCLE_LEVEL_COLUMNS: tuple[str, ...] = (
    "cycle_id", "year", "session", "cycle_name", "status", "notification_date",
    "source_url", "source_note", "planner_activation_enabled",
)
PHASE_COLUMNS: tuple[str, ...] = ("phase_name", "phase_start", "phase_end")
MODES = ("commit", "verify")
SESSIONS = ("", "I", "II")
# Historic cycles back to 2015 are importable (EI-CYC-RANGE-1).
YEAR_MIN = 2015
# The upper bound moves with the calendar: next year's cycles are notified in
# this year (UPSC notifies NDA/CDS (I) in December), so the bound is the current
# Asia/Kolkata calendar year + 1, read at validation time (CYC-YEAR-1).
IST = ZoneInfo("Asia/Kolkata")


def ist_today() -> date:
    """Today's date in Asia/Kolkata (the exams' calendar), not the server's."""
    return datetime.now(IST).date()


def year_max(today: date | None = None) -> int:
    """Latest accepted cycle year: the current Asia/Kolkata year + 1."""
    return (today or ist_today()).year + 1
MAX_ROWS = 2000
MAX_NOTE_LEN = 500
MAX_REVIEWER_LEN = 200

# Mirrors the exam_cycles.status CHECK (migration 030) and
# admin_exam_intel_cms._CYCLE_STATUSES; a test pins the two together.
CYCLE_STATUSES = ("expected", "open", "active", "closed", "completed", "cancelled")

# Cycle date columns this importer manages. exam_start / exam_end are derived
# from phase rows; application_start / application_end are never touched (C3).
DATE_FIELDS: tuple[str, ...] = ("notification_date", "exam_start", "exam_end")
DERIVED_FIELDS: tuple[str, ...] = ("exam_start", "exam_end")

# exam_phases.status CHECK (migration 030).
PHASE_STATUSES = ("expected", "active", "completed", "cancelled")
PHASE_DATE_FIELDS: tuple[str, ...] = ("phase_start", "phase_end")
# Structure copied when a phase is created on a cycle (C4).
PHASE_COPY_FIELDS: tuple[str, ...] = (
    "phase_name", "phase_slug", "phase_kind", "phase_order", "mode",
    "duration_mins", "total_questions", "total_marks", "negative_marking",
)
TEMPLATE_PHASE_MARKER = "pyq archive"

# Reviewed content watched by trg_exam_cycles_block_verified_material_edit
# (migration 261). ``status`` and ``planner_activation_enabled`` are operational
# controls: changing only those does not demote or re-review a verified cycle.
MATERIAL_FIELDS = frozenset({
    "year", "cycle_name", *DATE_FIELDS, "application_start", "application_end",
    "source_url", "metadata",
})

# CSV columns stored inside exam_cycles.metadata (no dedicated column exists).
METADATA_KEYS: tuple[str, ...] = ("session", "source_note")

AUDIT_ACTION = "exam_intel.cms.cycle.bulk_import"
AUDIT_ROLLBACK_ACTION = "exam_intel.cms.cycle.bulk_import.rollback"
AUDIT_NOTES = "cycle_bulk_import"
AUTHOR_STAMP_NOTE = "no author on record; you become the author of this edit"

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


def single_operator_verify_reason(reviewer: str) -> str:
    return (f"CYC-SINGLE-1 single-operator verify; CSV reviewed by {reviewer}; "
            "source_url checked against the official notice")


def review_reason(reviewer: str) -> str:
    return f"CYC-1 bulk import; CSV reviewed by {reviewer}"


def verify_reason(reviewer: str) -> str:
    return f"CYC-1 bulk verify; CSV reviewed by {reviewer}"


# ── CSV parsing (C1) ─────────────────────────────────────────────────────────


def parse_csv(content: bytes) -> list[tuple[int, dict[str, str]]]:
    """Return ``[(line_number, {column: stripped value})]``.

    Lines whose first cell starts with ``#`` and blank lines are ignored, so the
    template's commented example rows are inert. The header must be exactly
    ``CSV_COLUMNS`` (names and order).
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
                removed = [c for c in REMOVED_COLUMNS if c in header]
                if removed:
                    raise CycleImportError(
                        "CSV header has columns that are no longer accepted: "
                        + ", ".join(removed)
                        + ". application_start/application_end are not imported; "
                        "exam_start/exam_end are derived from phase_start/phase_end. "
                        "Header must be exactly: " + ",".join(CSV_COLUMNS)
                    )
                if tuple(header) != CSV_COLUMNS:
                    raise CycleImportError(
                        "CSV header must be exactly: " + ",".join(CSV_COLUMNS)
                    )
                continue
            if len(cells) != len(header):
                raise CycleImportError(
                    f"line {line}: expected {len(header)} columns, got {len(cells)}"
                )
            rows.append((line, {k: v.strip() for k, v in zip(header, cells)}))
    except csv.Error as exc:
        raise CycleImportError(f"CSV parse failed: {exc}") from exc

    if header is None:
        raise CycleImportError("CSV is empty: header row is required")
    if not rows:
        raise CycleImportError("CSV has no data rows")
    if len(rows) > MAX_ROWS:
        raise CycleImportError(f"CSV has {len(rows)} rows; the limit is {MAX_ROWS}")
    return rows


# ── Row validation (per-row rules) ───────────────────────────────────────────


def _parse_date(raw: str, field: str, errors: list[str]) -> date | None:
    if not raw:
        return None
    if not _ISO_DATE_RE.match(raw):
        errors.append(f"{field}: must be ISO YYYY-MM-DD or empty")
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError:
        errors.append(f"{field}: not a real calendar date")
        return None


def _parse_row(raw: dict[str, str], *, max_year: int) -> tuple[dict[str, Any], list[str]]:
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
        if not YEAR_MIN <= year <= max_year:
            errors.append(f"year: must be between {YEAR_MIN} and {max_year}")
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

    notification = _parse_date(raw["notification_date"], "notification_date", errors)
    out["notification_date"] = notification.isoformat() if notification else None

    # Phase part of the row. All three blank = cycle-only row.
    out["cycle_only"] = not any(raw[c] for c in PHASE_COLUMNS)
    out["phase_name"] = raw["phase_name"]
    start = _parse_date(raw["phase_start"], "phase_start", errors)
    end = _parse_date(raw["phase_end"], "phase_end", errors)
    if not out["cycle_only"] and not raw["phase_name"]:
        errors.append("phase_name: required when phase_start or phase_end is set")
    if raw["phase_end"] and not raw["phase_start"]:
        errors.append("phase_start: required when phase_end is set")
    if start and end and start > end:
        errors.append(f"date order: phase_start ({start}) must be on or before phase_end ({end})")
    out["phase_start"] = start.isoformat() if start else None
    out["phase_end"] = end.isoformat() if end else None
    out["_dates_ok"] = not any(e.startswith(("phase_start:", "phase_end:")) for e in errors)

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
        else:
            host = source_host(url)  # a Wayback copy is checked by its original's host (F1-c)
    out["source_url"] = url or None
    out["_host"] = host

    flag = raw["planner_activation_enabled"].lower()
    if flag not in ("", "true", "false"):
        errors.append('planner_activation_enabled: must be "true", "false" or empty')
    out["planner_activation_enabled"] = flag == "true"

    if len(raw["source_note"]) > MAX_NOTE_LEN:
        errors.append(f"source_note: at most {MAX_NOTE_LEN} characters")
    out["source_note"] = raw["source_note"]

    return out, errors


# ── Grouping rows into cycles (C1) + derived cycle dates (C2) ────────────────


def _phase_key(value: Any) -> str:
    """Case- and space-insensitive phase-name key (C4)."""
    return "".join(str(value or "").split()).casefold()


def _is_archive_phase(phase: dict[str, Any]) -> bool:
    return TEMPLATE_PHASE_MARKER in _norm(phase.get("phase_name"))


def _is_usable_phase(phase: dict[str, Any]) -> bool:
    """A phase whose name may be used / whose structure may be copied (C4)."""
    return not _is_archive_phase(phase) and phase.get("status") != "cancelled"


def _has_errors(group: dict[str, Any]) -> bool:
    return any(r["errors"] for r in group["rows"])


def _group_rows(row_entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """One group per (exam_slug, cycle_name). ``group["errors"]`` is the first
    row's error list, so cycle-level problems are reported on that line."""
    buckets: dict[tuple[Any, Any], list[dict[str, Any]]] = {}
    for r in row_entries:
        p = r["parsed"]
        if p["exam_slug"] and p["cycle_name"]:
            key: tuple[Any, Any] = (p["exam_slug"], _norm(p["cycle_name"]))
        else:
            key = ("", r["row_num"])
        buckets.setdefault(key, []).append(r)

    groups: list[dict[str, Any]] = []
    for rows in buckets.values():
        first = rows[0]
        for r in rows[1:]:
            for col in CYCLE_LEVEL_COLUMNS:
                if r["raw"][col] != first["raw"][col]:
                    r["errors"].append(
                        f"{col}: '{r['raw'][col]}' differs from line {first['row_num']} "
                        f"('{first['raw'][col]}') for the same cycle"
                    )
        cycle_only = [r for r in rows if r["parsed"]["cycle_only"]]
        phase_rows = [r for r in rows if not r["parsed"]["cycle_only"]]
        for r in cycle_only[1:]:
            r["errors"].append(
                f"cycle-only row: allowed once per cycle (already on line {cycle_only[0]['row_num']})"
            )
        if cycle_only and phase_rows:
            for r in cycle_only:
                r["errors"].append(
                    "cycle-only row: not allowed when the cycle has phase rows in this file"
                )
        seen: dict[str, int] = {}
        for r in phase_rows:
            key_ = _phase_key(r["parsed"]["phase_name"])
            if not key_:
                continue
            if key_ in seen:
                r["errors"].append(
                    f"phase_name: duplicate of line {seen[key_]} for the same cycle"
                )
            else:
                seen[key_] = r["row_num"]

        parsed = {k: v for k, v in first["parsed"].items()
                  if k not in ("cycle_only", *PHASE_COLUMNS, "_dates_ok")}
        parsed["_derive"] = bool(phase_rows)
        parsed["exam_start"] = parsed["exam_end"] = None  # set by _derive_cycle_dates
        groups.append({
            "row_num": first["row_num"], "rows": rows, "phase_rows": phase_rows,
            "parsed": parsed, "errors": first["errors"], "notes": [],
            "existing": None, "exam": None, "phase_plan": [], "material": False,
            "stamp_author": False,
        })
    return groups


def phase_status(start: str | None, end: str | None, today: date, *, cancelled: bool) -> str:
    """C6. A phase with a start but no end is treated as a single day."""
    if cancelled:
        return "cancelled"
    if not start:
        return "expected"
    today_s = today.isoformat()
    if (end or start) < today_s:
        return "completed"
    return "active" if start <= today_s else "expected"


# ── DB reads ─────────────────────────────────────────────────────────────────


def _load_exams(supabase: Any, slugs: set[str]) -> dict[str, dict[str, Any]]:
    if not slugs:
        return {}
    rows = (
        in_chunks(sorted(slugs), lambda batch: (
            supabase.table("exams")
            .select("id, slug, name, is_active, conducting_organization_id")
            .in_("slug", batch)
            .execute()
            .data
        ))
    ) or []
    return {r["slug"]: r for r in rows}


def _load_org_names(supabase: Any, org_ids: set[str]) -> dict[str, str]:
    if not org_ids:
        return {}
    rows = (
        in_chunks(sorted(org_ids), lambda batch: (
            supabase.table("organizations")
            .select("id, name")
            .in_("id", batch)
            .execute()
            .data
        ))
    ) or []
    return {str(r["id"]): r.get("name") or "" for r in rows}


def _load_cycles(supabase: Any, exam_ids: set[str], cycle_ids: set[str]) -> dict[str, dict[str, Any]]:
    found: dict[str, dict[str, Any]] = {}
    if exam_ids:
        for r in (
            in_chunks(sorted(exam_ids), lambda batch: (
                supabase.table("exam_cycles").select("*")
                .in_("exam_id", batch).execute().data
            ))
        ) or []:
            found[str(r["id"])] = dict(r)
    missing = sorted(c for c in cycle_ids if c not in found)
    if missing:
        for r in in_chunks(missing, lambda batch: (
            supabase.table("exam_cycles").select("*")
            .in_("id", batch).execute().data
        )):
            found[str(r["id"])] = dict(r)
    return found


def _load_phases(supabase: Any, exam_ids: set[str]) -> dict[str, list[dict[str, Any]]]:
    by_exam: dict[str, list[dict[str, Any]]] = {}
    if exam_ids:
        for r in in_chunks(sorted(exam_ids), lambda batch: (
            supabase.table("exam_phases").select("*")
            .in_("exam_id", batch).execute().data
        )):
            by_exam.setdefault(str(r["exam_id"]), []).append(dict(r))
    return by_exam


# ── Planning ─────────────────────────────────────────────────────────────────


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
        "notification_date": parsed["notification_date"],
        "source_url": parsed["source_url"],
        "planner_activation_enabled": parsed["planner_activation_enabled"],
        "metadata": metadata,
    }
    if parsed["_derive"]:
        # C2: only a file with phase rows for the cycle sets these; the values
        # cover every phase of the cycle after the import (_derive_cycle_dates).
        for field in DERIVED_FIELDS:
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


def _phase_order(phase: dict[str, Any]) -> tuple[Any, str]:
    return (phase.get("phase_order") or 0, str(phase.get("phase_name") or ""))


def _cycle_phases(phases: list[dict[str, Any]], cycle_id: Any) -> list[dict[str, Any]]:
    """Every phase stored on the cycle except "PYQ Archive" ones."""
    own = [p for p in phases
           if p.get("exam_cycle_id") is not None and str(p["exam_cycle_id"]) == str(cycle_id)
           and not _is_archive_phase(p)]
    return sorted(own, key=_phase_order)


def _allowed_phase_names(exam_phases: list[dict[str, Any]]) -> dict[str, str]:
    """``{key: display name}`` over exam-level phases and phases on any cycle (C4)."""
    allowed: dict[str, str] = {}
    for p in sorted((p for p in exam_phases if _is_usable_phase(p)), key=_phase_order):
        allowed.setdefault(_phase_key(p.get("phase_name")), str(p.get("phase_name")))
    return allowed


def _cycle_recency(cycle: dict[str, Any]) -> tuple[Any, str, str]:
    return (cycle.get("year") or 0, _date_str(cycle.get("exam_start")) or "",
            str(cycle.get("created_at") or ""))


def _copy_source(
    key: str, exam_cycles: list[dict[str, Any]], exam_phases: list[dict[str, Any]],
    exclude_cycle_id: str | None,
) -> tuple[dict[str, Any] | None, str]:
    """Where a new phase's structure comes from (C4): the latest verified
    cycle's phase of that name, else the exam-level phase of that name, else
    (name known only on an unverified cycle) the latest cycle carrying it."""
    usable = [p for p in exam_phases if _is_usable_phase(p) and _phase_key(p.get("phase_name")) == key]
    by_cycle = {str(p["exam_cycle_id"]): p for p in usable if p.get("exam_cycle_id") is not None}
    ranked = sorted((c for c in exam_cycles
                     if str(c["id"]) in by_cycle and str(c["id"]) != exclude_cycle_id),
                    key=_cycle_recency, reverse=True)
    for c in ranked:
        if (c.get("reviewer_status") or "draft") == "verified":
            return by_cycle[str(c["id"])], f"verified cycle '{c.get('cycle_name')}' ({c.get('year')})"
    for p in usable:
        if p.get("exam_cycle_id") is None:
            return p, "the exam-level phase"
    for c in ranked:
        return by_cycle[str(c["id"])], f"unverified cycle '{c.get('cycle_name')}' ({c.get('year')})"
    return None, ""


#: A phase_slug ending in a year (1900-2099), e.g. ``sebi-grade-a-phase-1-2025``.
_SLUG_YEAR = re.compile(r"-(?:19|20)\d{2}$")


def copied_phase_slug(source: dict[str, Any], target_year: int | None) -> str | None:
    """The phase_slug a phase created from ``source`` gets on a cycle of
    ``target_year`` (EI-DATA-3-FIX1 F1-b). A slug copied from another cycle's
    phase that ends in ``-YYYY`` gets ``-<target_year>`` in its place, whatever
    the source cycle's year. Unchanged: a copy of the exam-level phase (no
    cycle), a slug with no trailing year, a target cycle with no year."""
    slug = source.get("phase_slug")
    if (not isinstance(slug, str) or source.get("exam_cycle_id") is None
            or target_year is None or not _SLUG_YEAR.search(slug)):
        return slug
    return _SLUG_YEAR.sub(f"-{int(target_year)}", slug)


def _index_phases(phases: list[dict[str, Any]]) -> tuple[dict[str, dict[str, Any]], set[str]]:
    index: dict[str, dict[str, Any]] = {}
    ambiguous: set[str] = set()
    for p in phases:
        key = _phase_key(p.get("phase_name"))
        if key in index:
            ambiguous.add(key)
        index[key] = p
    return index, ambiguous


def _derive_cycle_dates(
    group: dict[str, Any], dates: list[tuple[str | None, str | None, Any]],
) -> None:
    """C2: exam_start / exam_end over ALL of the cycle's phases after the import,
    excluding phases whose status is `cancelled`."""
    parsed = group["parsed"]
    if not parsed["_derive"]:
        return
    starts = [s for s, _e, status in dates if s and status != "cancelled"]
    ends = [e for _s, e, status in dates if e and status != "cancelled"]
    parsed["exam_start"] = min(starts) if starts else None
    parsed["exam_end"] = max(ends) if ends else None
    exam_start, notif, year = parsed["exam_start"], parsed["notification_date"], parsed["year"]
    if exam_start and notif and notif > exam_start:
        group["errors"].append(
            f"date order: notification_date ({notif}) must be on or before the "
            f"earliest phase_start ({exam_start})"
        )
    if exam_start and year is not None and not year - 1 <= int(exam_start[:4]) <= year + 1:
        group["errors"].append(
            f"phase_start: earliest year {exam_start[:4]} must be within {year - 1}..{year + 1}"
        )


def _plan_phases(
    group: dict[str, Any], mode: str, exam_cycles: list[dict[str, Any]],
    exam_phases: list[dict[str, Any]], today: date,
) -> None:
    """Match the group's phase rows to phases (C4), plan their writes (C5/C6/C8)
    and derive the cycle dates (C2). In verify mode nothing is planned: every
    date the file carries must equal the stored one."""
    existing, phase_rows = group["existing"], group["phase_rows"]
    if not phase_rows or not all(r["parsed"]["_dates_ok"] for r in phase_rows):
        return
    own = _cycle_phases(exam_phases, existing["id"]) if existing is not None else []
    index, ambiguous = _index_phases(own)
    # Effective dates of every phase of the cycle after the import, by phase id
    # (stored phases) or row number (phases to be created).
    effective: dict[str, tuple[str | None, str | None, Any]] = {
        str(p["id"]): (_date_str(p.get("phase_start")), _date_str(p.get("phase_end")), p.get("status"))
        for p in own
    }
    cancelled = group["parsed"]["status"] == "cancelled"
    if cancelled:
        # Every phase of a cancelled cycle is cancelled: nothing to derive from,
        # so the stored exam_start / exam_end are left as they are.
        group["parsed"]["_derive"] = False

    if mode == "verify":
        if existing is None:
            return
        for r in phase_rows:
            name = r["parsed"]["phase_name"]
            stored = index.get(_phase_key(name))
            if stored is None or _phase_key(name) in ambiguous:
                r["errors"].append(f"stored value differs from file: phase '{name}' is not on the cycle")
                continue
            r["phase_id"] = str(stored["id"])
            for field in PHASE_DATE_FIELDS:
                # C8: a blank in the file asserts nothing about the stored value.
                if r["parsed"][field] and _date_str(stored.get(field)) != r["parsed"][field]:
                    r["errors"].append(f"stored value differs from file: phase '{name}' {field}")
        _derive_cycle_dates(group, list(effective.values()))
        return

    allowed = _allowed_phase_names(exam_phases)
    own_slugs = {p.get("phase_slug") for p in own}
    target_year = group["parsed"].get("year")
    if target_year is None and existing is not None:
        target_year = existing.get("year")
    exclude = str(existing["id"]) if existing is not None else None
    for r in phase_rows:
        name = r["parsed"]["phase_name"]
        key = _phase_key(name)
        if not key:
            continue
        file_start, file_end = r["parsed"]["phase_start"], r["parsed"]["phase_end"]
        if key in ambiguous:
            r["errors"].append(f"phase_name: '{name}' matches more than one phase of the cycle")
            continue
        stored = index.get(key)
        if stored is not None:
            old = effective[str(stored["id"])][:2]
            # C8: a blank never overwrites a stored date.
            start, end = file_start or old[0], file_end or old[1]
            if start and end and start > end:
                r["errors"].append(
                    f"date order: phase_start ({start}) must be on or before phase_end ({end}) "
                    "after keeping the stored value for the blank column"
                )
                continue
            desired = {"phase_start": start, "phase_end": end,
                       "status": phase_status(start, end, today, cancelled=cancelled)}
            before = {"phase_start": old[0], "phase_end": old[1], "status": stored.get("status")}
            diffs = {f: {"from": before[f], "to": desired[f]} for f in desired if before[f] != desired[f]}
            item = {"action": "update" if diffs else "skip", "phase_name": stored.get("phase_name"),
                    "phase_id": str(stored["id"]), "existing": dict(stored),
                    "patch": {f: desired[f] for f in diffs},
                    "material": any(f in diffs for f in PHASE_DATE_FIELDS), "diffs": diffs}
            effective[str(stored["id"])] = (start, end, desired["status"])
        elif key not in allowed:
            if allowed:
                r["errors"].append(
                    f"phase_name: '{name}' is not a phase of this exam; allowed: "
                    + ", ".join(allowed.values())
                )
            else:
                r["errors"].append(
                    f"phase_name: '{name}' — this exam has no phases; create them in the CMS first"
                )
            continue
        else:
            source, origin = _copy_source(key, exam_cycles, exam_phases, exclude)
            if source is None:  # the name exists only on this cycle's own cancelled/ambiguous rows
                r["errors"].append(f"phase_name: '{name}' has no phase to copy its structure from")
                continue
            slug = copied_phase_slug(source, target_year)
            if slug in own_slugs:
                r["errors"].append(
                    f"phase_name: '{name}' would reuse phase_slug '{slug}', "
                    "which another phase of this cycle already holds"
                )
                continue
            own_slugs.add(slug)
            payload = {f: source.get(f) for f in PHASE_COPY_FIELDS}
            payload.update({
                "phase_slug": slug,
                "exam_id": group["exam"]["id"], "phase_start": file_start, "phase_end": file_end,
                "status": phase_status(file_start, file_end, today, cancelled=cancelled),
            })
            item = {"action": "create", "phase_name": source.get("phase_name"), "phase_id": None,
                    "payload": payload, "material": True,
                    "diffs": {f: {"from": None, "to": payload[f]}
                              for f in (*PHASE_DATE_FIELDS, "status") if payload[f] is not None}}
            renamed = (f"; slug '{source.get('phase_slug')}' → '{slug}'"
                       if slug != source.get("phase_slug") else "")
            group["notes"].append(
                f"phase '{source.get('phase_name')}' created; structure copied from {origin}{renamed}")
            effective[f"row-{r['row_num']}"] = (file_start, file_end, payload["status"])
        item["row_num"] = r["row_num"]
        item["row"] = r
        r["action"], r["diffs"], r["phase_id"] = item["action"], item["diffs"], item["phase_id"]
        group["phase_plan"].append(item)
    if not _has_errors(group):
        _derive_cycle_dates(group, list(effective.values()))


def build_plan(
    supabase: Any,
    actor: dict[str, Any],
    content: bytes,
    *,
    reviewer: str,
    mode: str = "commit",
    today: date | None = None,
    single_operator: bool = False,
) -> dict[str, Any]:
    """Parse, validate, group and match every row. Performs reads only.

    ``single_operator`` (verify only) lets the caller verify cycles they
    authored when the stored source_url is official; the caller (the API)
    has already checked ELIG_SINGLE_OPERATOR_REVIEW."""
    if mode not in MODES:
        raise CycleImportError(f"mode must be one of {list(MODES)}")
    if single_operator and mode != "verify":
        raise CycleImportError("single_operator applies to verify mode only")
    reviewer = (reviewer or "").strip()
    if not reviewer or len(reviewer) > MAX_REVIEWER_LEN:
        raise CycleImportError(f"reviewer is required (1-{MAX_REVIEWER_LEN} characters)")
    actor_id = str(actor.get("id") or "")
    # The year bound follows the Asia/Kolkata calendar unless a caller pins today.
    max_year = year_max(today)
    today = today or date.today()

    row_entries: list[dict[str, Any]] = []
    for line, raw in parse_csv(content):
        parsed, errors = _parse_row(raw, max_year=max_year)
        row_entries.append({"row_num": line, "raw": raw, "parsed": parsed, "errors": errors,
                            "action": "cycle" if parsed["cycle_only"] else "skip",
                            "diffs": {}, "phase_id": None})
    entries = _group_rows(row_entries)

    exams = _load_exams(supabase, {e["parsed"]["exam_slug"] for e in entries if e["parsed"]["exam_slug"]})
    org_names = _load_org_names(
        supabase,
        {str(x["conducting_organization_id"]) for x in exams.values()
         if x.get("conducting_organization_id")},
    )
    exam_ids = {str(x["id"]) for x in exams.values()}
    cycles = _load_cycles(
        supabase, exam_ids,
        {e["parsed"]["cycle_id"] for e in entries
         if e["parsed"]["cycle_id"] and _is_uuid(e["parsed"]["cycle_id"])},
    )
    phases_by_exam = _load_phases(supabase, exam_ids)
    by_exam: dict[str, list[dict[str, Any]]] = {}
    for c in cycles.values():
        by_exam.setdefault(str(c["exam_id"]), []).append(c)

    # exam + source host allowlist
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

        if exam is not None:
            org_id = exam.get("conducting_organization_id")
            e["org_name"] = org_names.get(str(org_id)) if org_id else None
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

    # Cycle matching: cycle_id, else (exam_id, cycle_name).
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

    # Phase plan, then cycle action + diffs. ``commit`` plans writes up to
    # `reviewed`; ``verify`` plans the second admin's reviewed -> verified
    # promotion and writes no fields.
    cycle_reports: list[dict[str, Any]] = []
    for e in entries:
        p, errs, exam, existing = e["parsed"], e["errors"], e["exam"], e["existing"]
        diffs: dict[str, Any] = {}
        action = "error"
        if exam is not None:
            exam_id = str(exam["id"])
            _plan_phases(e, mode, by_exam.get(exam_id, []), phases_by_exam.get(exam_id, []), today)
        if not _has_errors(e) and exam is not None:
            desired = _desired_state(p, existing)
            e["desired"] = desired
            if mode == "verify":
                action = _plan_verify_row(existing, desired, actor_id, errs, diffs,
                                          single_operator=single_operator,
                                          org_name=e.get("org_name"))
            else:
                action = _plan_commit_row(e, desired, diffs, errs)
        if _has_errors(e):
            action = "error"
        e["action"], e["diffs"] = action, diffs
        ok = action != "error"
        report = {
            "row_nums": [r["row_num"] for r in e["rows"]],
            "exam_slug": p["exam_slug"],
            "cycle_name": p["cycle_name"],
            "cycle_id": str(existing["id"]) if existing else None,
            "action": action,
            "diffs": diffs if ok else {},
            "notes": list(e["notes"]) if ok else [],
            "phases": [
                {"phase_name": i["phase_name"], "phase_id": i["phase_id"], "row_num": i["row_num"],
                 "action": i["action"], "diffs": i["diffs"]}
                for i in e["phase_plan"]
            ] if ok else [],
        }
        if single_operator:
            # Which cycles qualify for single-operator verify, and why not.
            why_not = [err for r in e["rows"] for err in r["errors"]]
            report["single_operator"] = {
                "qualifies": action == "verify",
                "already_verified": action == "skip",
                "why_not": why_not,
            }
        e["report"] = report
        cycle_reports.append(report)
        for r in e["rows"]:
            if r["errors"]:
                r["action"] = "error"
            elif not ok:
                r["action"] = "blocked"  # another row of the same cycle has an error
            elif mode == "verify" and not r["parsed"]["cycle_only"]:
                r["action"] = "verify" if action == "verify" else "skip"

    report_rows: list[dict[str, Any]] = []
    for r in sorted(row_entries, key=lambda x: x["row_num"]):
        row_report = {
            "row_num": r["row_num"],
            "exam_slug": r["parsed"]["exam_slug"],
            "cycle_name": r["parsed"]["cycle_name"],
            "phase_name": r["parsed"]["phase_name"] or None,
            "phase_id": r["phase_id"],
            "action": r["action"],
            "diffs": r["diffs"] if r["action"] not in ("error", "blocked") else {},
            "errors": list(r["errors"]),
        }
        r["report"] = row_report
        report_rows.append(row_report)

    cycle_actions = ("verify", "skip", "error") if mode == "verify" else ("create", "update", "skip", "error")
    totals: dict[str, int] = {"rows": len(report_rows),
                              "error": sum(1 for r in report_rows if r["action"] == "error")}
    for a in cycle_actions:
        totals[f"cycle_{a}"] = sum(1 for c in cycle_reports if c["action"] == a)
    if mode == "commit":
        for a in ("create", "update", "skip"):
            totals[f"phase_{a}"] = sum(
                1 for c in cycle_reports for ph in c["phases"] if ph["action"] == a)
    return {
        "ok": totals["error"] == 0,
        "mode": mode,
        "review_mode": "single_operator" if single_operator else "two_person",
        "reviewer": reviewer,
        "file_sha256": hashlib.sha256(content).hexdigest(),
        "today": today.isoformat(),
        "totals": totals,
        "cycles": cycle_reports,
        "rows": report_rows,
        "_entries": entries,
    }


def _plan_commit_row(
    group: dict[str, Any],
    desired: dict[str, Any],
    diffs: dict[str, Any],
    errs: list[str],
) -> str:
    """Commit never goes past `reviewed`. A phase date change or phase creation
    is a material edit of the cycle (C5). A material edit of a cycle with no
    author stamps the caller as its author (C7)."""
    existing, notes = group["existing"], group["notes"]
    changed_phases = [i for i in group["phase_plan"] if i["action"] != "skip"]
    phase_material = any(i["material"] for i in changed_phases)
    if existing is None:
        diffs.update({k: {"from": None, "to": v} for k, v in desired.items()
                      if k != "metadata" and v not in (None, False)})
        for key in METADATA_KEYS:
            if desired["metadata"].get(key):
                diffs[f"metadata.{key}"] = {"from": None, "to": desired["metadata"][key]}
        diffs["reviewer_status"] = {"from": None, "to": "reviewed"}
        group["material"] = True
        return "create"

    diffs.update(_diff(existing, desired))
    material = _is_material(diffs) or phase_material
    group["material"] = material
    current = existing.get("reviewer_status") or "draft"
    if material and not existing.get("created_by"):
        # C7: review_exam_cycle() refuses -> verified without an author, so the
        # admin making the material edit becomes the author. Only when NULL.
        group["stamp_author"] = True
        notes.append(AUTHOR_STAMP_NOTE)
    if current == "draft":
        diffs["reviewer_status"] = {"from": "draft", "to": "reviewed"}
    elif current == "verified" and material:
        diffs["reviewer_status"] = {"from": "verified", "to": "reviewed"}
        notes.append(
            "cycle is verified; this edit demotes it to reviewed and hides it from "
            "aspirants until a second admin runs verify mode"
        )
    if not diffs and not changed_phases:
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
    *,
    single_operator: bool = False,
    org_name: str | None = None,
) -> str:
    """Verify writes no fields: the verifier attests the file equals what is stored.

    In ``single_operator`` mode the author may verify, but only when the stored
    source_url is an https URL on the official-domain allowlist."""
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
    elif single_operator:
        problem = single_operator_source_problem(existing.get("source_url"), org_name)
        if problem:
            errs.append(problem)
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
        "review_mode": plan.get("review_mode", "two_person"),
        "committed": committed,
        "reviewer": plan["reviewer"],
        "file_sha256": plan["file_sha256"],
        "today": plan["today"],
        "totals": plan["totals"],
        "cycles": plan["cycles"],
        "rows": plan["rows"],
    }


# ── Apply ────────────────────────────────────────────────────────────────────


def _review(supabase: Any, actor: dict, cycle_id: str, expected: str, target: str, reason: str,
            *, review_mode: str = "two_person") -> None:
    params = {
        "p_cycle_id": cycle_id,
        "p_expected_status": expected,
        "p_target_status": target,
        "p_reason": reason,
        "p_actor_id": actor.get("id"),
        "p_actor_email": actor.get("email"),
    }
    if review_mode != "two_person":
        params["p_review_mode"] = review_mode
    supabase.rpc("review_exam_cycle", params).execute()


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
# through review_exam_cycle(). application_* are absent because they are never
# written. created_by is restored only when this run stamped it (C7).
_SNAPSHOT_FIELDS = (
    "year", "cycle_name", "status", *DATE_FIELDS, "source_url", "metadata",
    "planner_activation_enabled", "updated_at",
)
_PHASE_SNAPSHOT_FIELDS = (*PHASE_DATE_FIELDS, "status", "updated_at")


def _current_status(supabase: Any, cycle_id: str) -> str:
    rows = (
        supabase.table("exam_cycles").select("id, reviewer_status")
        .eq("id", cycle_id).limit(1).execute().data
    ) or []
    if not rows:
        raise RuntimeError("cycle no longer exists")
    return rows[0].get("reviewer_status") or "draft"


def _write_phases(supabase: Any, group: dict[str, Any], cycle_id: str, step: dict[str, Any]) -> None:
    """Apply the group's phase plan, recording each write in ``step`` first-hand
    so a failure part-way is undone exactly."""
    for item in group["phase_plan"]:
        if item["action"] == "create":
            inserted = (
                supabase.table("exam_phases")
                .insert({**item["payload"], "exam_cycle_id": cycle_id}).execute().data
            ) or []
            if not inserted or not inserted[0].get("id"):
                raise RuntimeError(f"phase insert returned no row ({item['phase_name']})")
            item["phase_id"] = str(inserted[0]["id"])
            step["phases_created"].append(item["phase_id"])
        elif item["action"] == "update":
            step["phases_updated"].append(dict(item["existing"]))
            supabase.table("exam_phases").update(
                {**item["patch"], "updated_at": _now_iso()}
            ).eq("id", item["phase_id"]).execute()
    for item, report in zip(group["phase_plan"], group["report"]["phases"]):
        report["phase_id"] = item["phase_id"]
        if item["row"] is not None:
            item["row"]["report"]["phase_id"] = item["phase_id"]


def _restore_phases(supabase: Any, step: dict[str, Any]) -> None:
    for phase_id in reversed(step.get("phases_created", [])):
        supabase.table("exam_phases").delete().eq("id", phase_id).execute()
    for snap in reversed(step.get("phases_updated", [])):
        supabase.table("exam_phases").update(
            {f: snap.get(f) for f in _PHASE_SNAPSHOT_FIELDS}
        ).eq("id", snap["id"]).execute()


def _rollback(
    supabase: Any, actor: dict, undo: list[dict[str, Any]], reason: str,
) -> tuple[list[str], list[dict[str, Any]]]:
    """Undo applied steps in reverse. Returns ``(errors, needs_reverify)``.

    Phases are restored too (created ones deleted, updated ones get their dates
    and status back). Review state is restored ONLY through review_exam_cycle()
    and never past `reviewed`: a cycle that was `verified` before the run ends
    `reviewed` and is returned in ``needs_reverify``.
    """
    errors: list[str] = []
    needs_reverify: list[dict[str, Any]] = []
    for step in reversed(undo):
        cycle_id = step["id"]
        try:
            if step["kind"] == "created":
                _restore_phases(supabase, step)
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
            _restore_phases(supabase, step)
            restore = {f: snap.get(f) for f in _SNAPSHOT_FIELDS}
            if step.get("author_stamped"):
                # C7: the stamp is undone with the edit — back to no author.
                restore["created_by"] = snap.get("created_by")
            supabase.table("exam_cycles").update(restore).eq("id", cycle_id).execute()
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
            "rolled_back_phase_ids": [
                pid for s in undo
                for pid in [*s.get("phases_created", []), *[p["id"] for p in s.get("phases_updated", [])]]
            ],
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
        "review_mode": plan.get("review_mode", "two_person"),
        "caller_id": actor.get("id"),
        "file_sha256": plan["file_sha256"],
        "action": e["action"],
        "row_num": e["row_num"],
        "row_nums": [r["row_num"] for r in e["rows"]],
        "exam_slug": e["parsed"]["exam_slug"],
        "diffs": e["diffs"],
        "phases": [
            {"phase_name": i["phase_name"], "phase_id": i["phase_id"], "action": i["action"],
             "diffs": i["diffs"],
             "previous": {f: i["existing"].get(f) for f in (*PHASE_DATE_FIELDS, "status")}
             if i.get("existing") else None}
            for i in e["phase_plan"]
        ] if plan["mode"] == "commit" else [
            {"phase_name": r["parsed"]["phase_name"], "phase_id": r["phase_id"],
             "phase_start": r["parsed"]["phase_start"], "phase_end": r["parsed"]["phase_end"]}
            for r in e["phase_rows"]
        ],
        "reason": reason,
        "reviewer": plan["reviewer"],
        "author_stamped": bool(e.get("stamp_author")),
        "previous": e["existing"],
    }


def apply_plan(supabase: Any, actor: dict[str, Any], plan: dict[str, Any]) -> dict[str, Any]:
    """Apply a fully valid COMMIT plan: cycles land `reviewed` at most. Raises
    ``CycleImportError`` if any row has an error (nothing written) and
    ``CycleImportApplyError`` after a rollback."""
    if not plan["ok"]:
        raise CycleImportError("commit refused: the file has rows with errors")
    if plan["mode"] != "commit":
        raise CycleImportError("apply_plan takes a commit plan")

    reason = review_reason(plan["reviewer"])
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
                step: dict[str, Any] = {"kind": "created", "id": cycle_id,
                                        "phases_created": [], "phases_updated": []}
                undo.append(step)
                # The new cycle is draft here: phases are written before review.
                _write_phases(supabase, e, cycle_id, step)
                _review(supabase, actor, cycle_id, "draft", "reviewed", reason)
                e["report"]["cycle_id"] = cycle_id
            else:
                cycle_id = str(existing["id"])
                material = e["material"]
                step = {"kind": "updated", "id": cycle_id, "snapshot": dict(existing),
                        "material": material, "exam_slug": e["parsed"]["exam_slug"],
                        "phases_created": [], "phases_updated": []}
                undo.append(step)
                current = existing.get("reviewer_status") or "draft"
                changed = {k.split(".", 1)[0] for k in e["diffs"]} - {"reviewer_status"}
                if e["stamp_author"]:
                    # C7: only where created_by IS NULL — never overwrites an author.
                    step["author_stamped"] = True
                    supabase.table("exam_cycles").update(
                        {"created_by": actor.get("id")}
                    ).eq("id", cycle_id).is_("created_by", None).execute()
                if current != "draft" and material:
                    # Allowed path: verified|reviewed -> draft through the RPC.
                    _review(supabase, actor, cycle_id, current, "draft", reason)
                    current = "draft"
                _write_phases(supabase, e, cycle_id, step)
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
    the calling admin. Writes no cycle or phase fields. A failure demotes every
    cycle this run promoted back to `reviewed`."""
    if not plan["ok"]:
        raise CycleImportError("verify refused: the file has rows with errors")
    if plan["mode"] != "verify":
        raise CycleImportError("apply_verify_plan takes a verify plan")

    review_mode = plan.get("review_mode", "two_person")
    reason = (single_operator_verify_reason(plan["reviewer"]) if review_mode == "single_operator"
              else verify_reason(plan["reviewer"]))
    undo: list[dict[str, Any]] = []
    current_row: int | None = None
    try:
        for e in plan["_entries"]:
            if e["action"] != "verify":
                continue
            current_row = e["row_num"]
            cycle_id = str(e["existing"]["id"])
            undo.append({"kind": "verified", "id": cycle_id})
            _review(supabase, actor, cycle_id, "reviewed", "verified", reason,
                    review_mode=review_mode)
            _audit(supabase, actor, AUDIT_ACTION, cycle_id, _audit_row(plan, actor, e, reason))
    except Exception as exc:  # noqa: BLE001
        raise _fail(supabase, actor, plan, undo, current_row, exc) from exc

    return public_report(plan, mode="verify", committed=True)
