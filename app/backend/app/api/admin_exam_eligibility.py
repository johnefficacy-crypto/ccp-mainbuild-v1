"""Admin CRUD for ``exam_eligibility_rules`` (PR-D2).

Endpoint group (all require ``exam_eligibility.manage`` permission):

  GET    /api/admin/exam-eligibility/exams
         List active exams with verified/draft/archived rule counts.
         Pass ``?include_inactive=true`` to also surface inactive
         identities; each item carries ``is_active`` + ``provenance``
         so the authoring flow can target seeded drafts (vs retired).

  GET    /api/admin/exam-eligibility/exams/{exam_id}/streams
         Canonical stream identities (id + stream_key + provenance)
         for one exam, so a stream-scoped rule can be authored without
         a direct DB lookup for the generated stream UUID.

  GET    /api/admin/exam-eligibility/exams/{exam_id}/rules
         All rules (every status) for one exam.

  POST   /api/admin/exam-eligibility/exams/{exam_id}/rules
         Create a new rule. Body is shape-validated by Pydantic; the
         unique (exam_id, scope, rule_type) constraint surfaces 409.

  PUT    /api/admin/exam-eligibility/rules/{rule_id}
         Update value / source / reviewer_status. Moving status to
         ``verified`` stamps ``verified_by`` and ``verified_at``.

  DELETE /api/admin/exam-eligibility/rules/{rule_id}
         Soft-delete via ``reviewer_status = 'archived'`` (the row stays
         for audit). Pass ``?hard=true`` to actually delete the row.

ELIG-1 (migration 315) adds, all audited and draft-at-birth:

  POST   /exams/{exam_id}/streams, PATCH /exams/{exam_id}/streams/{stream_id}
  GET    /exams/{exam_id}/cycle-rules
  POST   /cycles/{cycle_id}/rules
  PUT    /cycle-rules/{rule_id}, DELETE /cycle-rules/{rule_id}
  POST   /cycle-rules/{rule_id}/review   (RPC review_exam_cycle_eligibility_rule)
  GET    /cgpa-formulas, POST /cgpa-formulas
  PUT    /cgpa-formulas/{formula_id}, DELETE /cgpa-formulas/{formula_id}
  POST   /cgpa-formulas/{formula_id}/review (RPC review_cgpa_conversion_formula)

ELIG-2 adds the cycle ↔ stream link (``exam_cycle_streams``), audited:

  GET    /cycles/{cycle_id}/streams
  POST   /cycles/{cycle_id}/streams
  PATCH  /cycles/{cycle_id}/streams/{stream_id}   (availability change demotes
         that stream's verified cycle rules to draft)

The user-facing evaluator (``GET /api/exams/eligibility-summary``)
already filters to ``reviewer_status='verified'`` only, so a rule
moves in/out of the live summary purely by status changes here.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.core.auth import require_permission
from app.db.supabase_client import get_supabase_admin
from app.exam_eligibility.evaluator import invalidate_eligibility_rules_cache
from app.common.pagination import paginate

logger = logging.getLogger("career_copilot.api.admin_exam_eligibility")


def _audit(
    sb,
    admin: dict,
    action: str,
    entity_type: str,
    entity_id: str,
    before_payload=None,
    after_payload=None,
    metadata=None,
) -> None:
    sb.table("admin_audit_logs").insert({
        "action": action,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "actor_id": admin.get("id"),
        "actor_email": admin.get("email"),
        "old_value": before_payload,
        "new_value": after_payload,
        "notes": str(metadata or ""),
    }).execute()

ADMIN_PERM = "exam_eligibility.manage"

router = APIRouter(prefix="/admin/exam-eligibility", tags=["admin-exam-eligibility"])


# ── Validation ───────────────────────────────────────────────────────────


# ELIG-FIX-3 (migration 330): "transgender" scopes a row to third gender candidates.
_ALLOWED_SCOPES = {"all", "general", "obc", "sc", "st", "ews", "pwd", "ex_serviceman", "women",
                   "transgender"}
# Baseline rule_types mirror migration 248's CHECK. experience_min_years is
# cycle-specific (§4) and is NOT a baseline type. stream_id / value_json let a
# rule be stream-scoped and carry a machine-evaluable qualification_combination.
_ALLOWED_RULE_TYPES = {
    "age_min", "age_max", "education_min_level", "nationality", "gender", "attempts_max",
    "discipline", "min_percentage", "certification", "qualification_combination",
    "stream_availability",
}
# As of migration 253 the evaluator interprets every baseline rule_type
# (stream-aware evaluation activated), so the fail-closed verify guard is lifted.
_ALLOWED_REVIEWER_STATUS = {"draft", "verified", "archived"}
_NUMERIC_RULE_TYPES = {"age_min", "age_max", "attempts_max", "min_percentage"}
_TEXT_RULE_TYPES = {
    "education_min_level", "nationality", "gender", "discipline", "certification", "stream_availability"
}
_JSON_RULE_TYPES = {"qualification_combination"}
# Migration 315's rule_types live on exam_cycle_stream_eligibility only.
_CYCLE_ONLY_RULE_TYPES = {
    "dob_window", "age_relaxation", "reserved_posts", "marks_policy", "qualification_as_on",
    "result_awaited_policy", "experience_requirement", "application_limit",
    # Migration 322 (ELIG-SCHEMA-2).
    "marital_status", "subject_requirement", "physical_standard", "medical_standard", "domicile",
    "category_scheme", "language_requirement", "nationality_set", "pwbd_suitability",
    "age_relaxation_policy",
}
_DISPLAY_FIELDS = ("explainer", "clause_ref", "worked_example")

_QC_TEXT_TYPES = {"discipline", "certification", "education_min_level", "nationality"}
# experience_min_years is cycle-only (§4) and is NOT allowed in a baseline combo.
_QC_NUM_TYPES = {"min_percentage"}
_STREAM_AVAILABILITY_VALUES = {"offered", "not_offered", "expected"}


def _qc_extras_ok(node: dict) -> bool:
    """Migration 322's ``_elig_qc_extras_ok``: ``min_duration_years`` (D27) only
    on an education_min_level / discipline leaf, a number in (0, 10];
    ``cross_record`` (D28) only on an AND node, a boolean."""
    if "op" in node:
        if "min_duration_years" in node:
            return False
        return "cross_record" not in node or (
            isinstance(node["cross_record"], bool) and node.get("op") == "and")
    if "cross_record" in node:
        return False
    if "min_duration_years" not in node:
        return True
    years = node["min_duration_years"]
    return (node.get("rule_type") in ("education_min_level", "discipline")
            and isinstance(years, (int, float)) and not isinstance(years, bool) and 0 < years <= 10)


def _valid_qualification_combination(node: Any) -> bool:
    """Mirror of migration 248's is_valid_qualification_combination(), with
    migration 322's optional keys."""
    if not isinstance(node, dict):
        return False
    if not _qc_extras_ok(node):
        return False
    if "op" in node:
        if node.get("op") not in ("and", "or"):
            return False
        clauses = node.get("clauses")
        if not isinstance(clauses, list) or not clauses:
            return False
        return all(_valid_qualification_combination(c) for c in clauses)
    rt = node.get("rule_type")
    if rt in _QC_NUM_TYPES:
        return isinstance(node.get("value_num"), (int, float)) and not isinstance(node.get("value_num"), bool)
    if rt in _QC_TEXT_TYPES:
        return isinstance(node.get("value_text"), str) and bool(node.get("value_text").strip())
    return False


class RuleCreate(BaseModel):
    scope: str = Field(default="all")
    rule_type: str
    stream_id: UUID | None = None
    value_num: float | None = None
    value_text: str | None = None
    value_json: dict | list | None = None
    is_knockout: bool = True
    source_url: str | None = None
    source_notes: str | None = None
    # Reviewed-document provenance (migration 257). Verification is gated on
    # these via the dedicated review endpoint; create always lands ``draft``.
    source_document_id: UUID | None = None
    source_page_start: int | None = None
    source_page_end: int | None = None
    reviewer_status: str = Field(default="draft")
    waiver_reason: str | None = None
    # Aspirant-facing display fields (migration 315), shown with the verified rule.
    explainer: str | None = None
    clause_ref: str | None = None
    worked_example: str | None = None


class RuleUpdate(BaseModel):
    scope: str | None = None
    rule_type: str | None = None
    stream_id: UUID | None = None
    value_num: float | None = None
    value_text: str | None = None
    value_json: dict | list | None = None
    is_knockout: bool | None = None
    source_url: str | None = None
    source_notes: str | None = None
    source_document_id: UUID | None = None
    source_page_start: int | None = None
    source_page_end: int | None = None
    reviewer_status: str | None = None
    waiver_reason: str | None = None
    explainer: str | None = None
    clause_ref: str | None = None
    worked_example: str | None = None


# Provenance columns surfaced in list/detail responses (migration 257).
_RULE_SELECT = (
    "id, exam_id, stream_id, scope, rule_type, value_num, value_text, value_json, "
    "is_knockout, source_url, source_notes, source_document_id, source_page_start, "
    "source_page_end, created_by, reviewer_status, verified_by, verified_at, "
    "created_at, updated_at, explainer, clause_ref, worked_example"
)

# Material fields whose mutation on a verified rule must demote it back to draft
# (mirrors migration 257's DB-level block trigger).
_MATERIAL_FIELDS = {
    "scope", "rule_type", "stream_id", "value_num", "value_text", "value_json",
    "is_knockout", "source_document_id", "source_page_start", "source_page_end",
    # Migration 315: shown to aspirants with the verified rule.
    "explainer", "clause_ref", "worked_example",
}


def _validate_page_locator(page_start: int | None, page_end: int | None) -> None:
    """Early-signal validation of the direct page locator (mirrors migration
    256's CHECK constraints). Both fields present together or absent together;
    positive; end >= start."""
    if (page_start is None) != (page_end is None):
        raise HTTPException(
            status_code=422,
            detail="source_page_start and source_page_end must be provided together or both omitted",
        )
    if page_start is not None:
        if page_start < 1 or page_end < 1:
            raise HTTPException(status_code=422, detail="source page numbers must be positive")
        if page_end < page_start:
            raise HTTPException(status_code=422, detail="source_page_end must be >= source_page_start")


def _validate_rule_shape(
    *,
    scope: str,
    rule_type: str,
    value_num: float | None,
    value_text: str | None,
    reviewer_status: str,
    value_json: Any = None,
) -> None:
    if scope not in _ALLOWED_SCOPES:
        raise HTTPException(status_code=400, detail=f"invalid_scope: {scope}")
    if rule_type not in _ALLOWED_RULE_TYPES:
        if rule_type in _CYCLE_ONLY_RULE_TYPES:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"invalid_rule_type: {rule_type} is cycle-only (migration 315); "
                    "author it with POST /cycles/{cycle_id}/rules"
                ),
            )
        raise HTTPException(status_code=400, detail=f"invalid_rule_type: {rule_type}")
    if reviewer_status not in _ALLOWED_REVIEWER_STATUS:
        raise HTTPException(status_code=400, detail=f"invalid_reviewer_status: {reviewer_status}")
    if rule_type == "attempts_max":
        # The evaluator reads value_text 'unlimited' as "no cap" (most lenient
        # row wins); every other attempts row is a whole number.
        unlimited = value_num is None and str(value_text or "").strip().lower() == "unlimited"
        whole = (isinstance(value_num, (int, float)) and not isinstance(value_num, bool)
                 and float(value_num).is_integer())
        if not unlimited and not whole:
            raise HTTPException(
                status_code=400,
                detail="attempts_max requires value_num (a whole number) or value_text 'unlimited'",
            )
    elif rule_type in _NUMERIC_RULE_TYPES:
        if value_num is None:
            raise HTTPException(
                status_code=400,
                detail=f"{rule_type} requires value_num",
            )
    if rule_type in _TEXT_RULE_TYPES:
        if not value_text or not str(value_text).strip():
            raise HTTPException(
                status_code=400,
                detail=f"{rule_type} requires value_text",
            )
    if rule_type == "stream_availability" and value_text is not None:
        if str(value_text).strip().lower() not in _STREAM_AVAILABILITY_VALUES:
            raise HTTPException(
                status_code=400,
                detail="stream_availability value_text must be one of: offered, not_offered, expected",
            )
    if rule_type in _JSON_RULE_TYPES:
        if value_json is None:
            raise HTTPException(
                status_code=400,
                detail=f"{rule_type} requires value_json",
            )
        if not _valid_qualification_combination(value_json):
            raise HTTPException(
                status_code=400,
                detail=(
                    f"{rule_type} value_json must be a valid combination: "
                    '{"op":"and"|"or","clauses":[{"rule_type":...,"value_text"|"value_num":...}, ...]}'
                ),
            )

def _reject_ambiguous_linked_qualification(
    supabase, exam_id, stream_id, scope: str, rule_type: str, reviewer_status: str
) -> None:
    """Forbid the ambiguous two-row representation of a linked qualification
    fact (checkpost P0). A verified `discipline` AND a verified `min_percentage`
    for the same (exam, stream, scope) would let the evaluator satisfy them from
    two UNRELATED education records (LLB@50% + B.Com@75%). Linked facts must be
    authored as a single record-correlated `qualification_combination`.
    """
    if reviewer_status != "verified" or rule_type not in ("discipline", "min_percentage"):
        return
    sibling = "min_percentage" if rule_type == "discipline" else "discipline"
    cands = (
        supabase.table("exam_eligibility_rules")
        .select("id, stream_id")
        .eq("exam_id", str(exam_id))
        .eq("scope", scope)
        .eq("rule_type", sibling)
        .eq("reviewer_status", "verified")
        .limit(50)
        .execute()
        .data
        or []
    )
    target = str(stream_id) if stream_id is not None else None
    if any((c.get("stream_id") or None) == target for c in cands):
        raise HTTPException(
            status_code=422,
            detail=(
                "A verified '" + sibling + "' rule already exists for this "
                "(exam, stream, scope). Linked discipline+percentage requirements "
                "must be one record-correlated 'qualification_combination', not two "
                "separate verified rules (they would be satisfiable by unrelated qualifications)."
            ),
        )


def _require_trust_provenance(source_url: str | None, waiver_reason: str | None) -> None:
    """Setting reviewer_status='verified' or archiving requires a source URL or an explicit waiver."""
    if source_url and str(source_url).strip():
        return
    if waiver_reason and str(waiver_reason).strip():
        return
    raise HTTPException(
        status_code=422,
        detail=(
            "Trust-transition requires either a non-empty source_url "
            "or a waiver_reason explaining why source documentation is unavailable."
        ),
    )


# ── Read endpoints ───────────────────────────────────────────────────────


@router.get("/exams")
def list_exams_with_rule_counts(
    include_inactive: bool = Query(
        default=False,
        description=(
            "Admin-only: also list exams with is_active=false. Seeded regulator "
            "identities (e.g. PFRDA Grade A / IRDAI AM, migration 244) land inactive, "
            "so the eligibility-authoring flow needs this to discover and resolve their "
            "exam ids. `is_active` alone only tells active from inactive — an inactive "
            "row may be a seeded draft OR an intentionally retired exam — so each item "
            "also carries `provenance` (from `exams.metadata.provenance`, e.g. 'draft') "
            "so the caller can target draft identities without a direct DB lookup."
        ),
    ),
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    supabase = get_supabase_admin()
    query = supabase.table("exams").select(
        "id, slug, name, is_active, exam_family_id, metadata"
    )
    if not include_inactive:
        query = query.eq("is_active", True)
    exams = (
        query
        .order("name")
        .limit(500)
        .execute()
        .data
        or []
    )
    # .limit(5000) meant "all of them" and delivered db-max-rows.
    rules = paginate(
        lambda a, b: (
            supabase.table("exam_eligibility_rules")
            .select("exam_id, reviewer_status")
            .order("id")
            .range(a, b)
            .execute()
            .data
            or []
        ),
        table="exam_eligibility_rules",
    ).rows
    counts: dict[str, dict[str, int]] = {}
    for r in rules:
        bucket = counts.setdefault(
            r["exam_id"], {"draft": 0, "verified": 0, "archived": 0}
        )
        status = r.get("reviewer_status") or "draft"
        bucket[status] = bucket.get(status, 0) + 1
    items = []
    for e in exams:
        c = counts.get(e["id"], {"draft": 0, "verified": 0, "archived": 0})
        meta = e.get("metadata") or {}
        # Surface the governed lifecycle marker so callers distinguish a seeded
        # draft from a retired identity — `is_active=false` cannot tell them apart.
        provenance = meta.get("provenance") if isinstance(meta, dict) else None
        item = {k: v for k, v in e.items() if k != "metadata"}
        items.append({
            **item,
            "provenance": provenance,
            "rule_counts": c,
            "total_rules": sum(c.values()),
        })
    return {"items": items}


@router.get("/exams/{exam_id}/streams")
def list_streams_for_exam(
    exam_id: UUID,
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Canonical stream identities for one exam.

    ``exam_streams`` (migration 242/244) generate non-deterministic UUIDs, but
    ``RuleCreate.stream_id`` needs the exact stream UUID to author a
    stream-scoped rule. This returns each stream's ``id`` + ``stream_key`` (and
    its governed ``provenance``) so the audited authoring flow can resolve a
    stream-scoped rule target without a direct DB lookup.
    """
    supabase = get_supabase_admin()
    exam_row = (
        supabase.table("exams")
        .select("id, slug, name, is_active")
        .eq("id", str(exam_id))
        .limit(1)
        .execute()
        .data
        or []
    )
    if not exam_row:
        raise HTTPException(status_code=404, detail="exam_not_found")
    streams = (
        supabase.table("exam_streams")
        .select("id, exam_id, stream_key, name, metadata")
        .eq("exam_id", str(exam_id))
        .order("stream_key")
        .limit(500)
        .execute()
        .data
        or []
    )
    items = []
    for s in streams:
        meta = s.get("metadata") or {}
        provenance = meta.get("provenance") if isinstance(meta, dict) else None
        item = {k: v for k, v in s.items() if k != "metadata"}
        items.append({**item, "provenance": provenance})
    return {"exam": exam_row[0], "streams": items}


@router.get("/exams/{exam_id}/rules")
def list_rules_for_exam(
    exam_id: UUID,
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    supabase = get_supabase_admin()
    exam_row = (
        supabase.table("exams")
        .select("id, slug, name")
        .eq("id", str(exam_id))
        .limit(1)
        .execute()
        .data
        or []
    )
    if not exam_row:
        raise HTTPException(status_code=404, detail="exam_not_found")
    rules = (
        supabase.table("exam_eligibility_rules")
        .select(_RULE_SELECT)
        .eq("exam_id", str(exam_id))
        .order("rule_type")
        .order("scope")
        .limit(500)
        .execute()
        .data
        or []
    )
    return {"exam": exam_row[0], "rules": rules,
            "pending_cycle": _admin_pending_cycle(supabase, str(exam_id))}


def _admin_pending_cycle(supabase: Any, exam_id: str) -> dict[str, Any] | None:
    """ELIG-UI-2 (B6): a newer notified cycle whose eligibility rules are not
    verified, relative to the cycle that governs the aspirant page. Unlike the
    learner payloads, a cycle row still in review counts here: the operator
    needs to import its pack either way. Best-effort — never fails the page."""
    from app.exam_eligibility.cycle_selection import (
        GOVERNING_CYCLE_STATUSES, pending_newer_cycle, select_governing_cycle,
    )

    try:
        cycles = (
            supabase.table("exam_cycles")
            .select("id, exam_id, cycle_name, year, status, notification_date, reviewer_status")
            .eq("exam_id", exam_id).in_("status", list(GOVERNING_CYCLE_STATUSES))
            .limit(50).execute().data
        ) or []
        ids = [c["id"] for c in cycles]
        rules = (
            supabase.table("exam_cycle_stream_eligibility").select("exam_cycle_id")
            .in_("exam_cycle_id", ids).eq("reviewer_status", "verified")
            .limit(5000).execute().data
        ) or [] if ids else []
    except Exception:  # noqa: BLE001
        logger.warning("admin pending-cycle read failed for %s", exam_id, exc_info=True)
        return None
    with_rules = {r.get("exam_cycle_id") for r in rules}
    governing, _ = select_governing_cycle(c for c in cycles if c["id"] in with_rules)
    pending = pending_newer_cycle(cycles, governing, with_rules, require_verified_cycle=False)
    if pending is None:
        return None
    return {"id": pending["id"], "cycle_name": pending.get("cycle_name"),
            "notification_date": pending.get("notification_date"),
            "reviewer_status": pending.get("reviewer_status")}


# ── Write endpoints ──────────────────────────────────────────────────────


@router.post("/exams/{exam_id}/rules")
def create_rule(
    exam_id: UUID,
    body: RuleCreate,
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    # Create is draft-only. Verification is a separate, reviewer-gated transition
    # (migration 257) and archiving is a lifecycle action on an existing row —
    # neither is a legitimate birth state, so any non-draft create status is
    # rejected rather than silently persisted.
    if body.reviewer_status != "draft":
        raise HTTPException(
            status_code=422,
            detail=(
                f"Rules must be created as 'draft' (got '{body.reviewer_status}'). "
                "Attach the reviewed source document + page locator, then promote "
                "via POST /rules/{rule_id}/review; archive an existing rule via DELETE."
            ),
        )
    _validate_rule_shape(
        scope=body.scope,
        rule_type=body.rule_type,
        value_num=body.value_num,
        value_text=body.value_text,
        reviewer_status=body.reviewer_status,
        value_json=body.value_json,
    )
    _validate_page_locator(body.source_page_start, body.source_page_end)
    supabase = get_supabase_admin()
    if not (
        supabase.table("exams").select("id").eq("id", str(exam_id)).limit(1).execute().data
    ):
        raise HTTPException(status_code=404, detail="exam_not_found")

    # Pre-empt the unique constraint to give a clean 409. The identity is
    # (exam_id, stream_id, scope, rule_type) per migration 248 — a common rule
    # (stream_id NULL) and a stream-specific rule for the same scope/type
    # legitimately coexist, so the stream_id must be part of this check.
    # Filtered in Python (not `.is_`) so NULL matching is driver-agnostic.
    candidates = (
        supabase.table("exam_eligibility_rules")
        .select("id, stream_id")
        .eq("exam_id", str(exam_id))
        .eq("scope", body.scope)
        .eq("rule_type", body.rule_type)
        .limit(50)
        .execute()
        .data
        or []
    )
    target_stream = str(body.stream_id) if body.stream_id is not None else None
    existing = [c for c in candidates if (c.get("stream_id") or None) == target_stream]
    if existing:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "RULE_ALREADY_EXISTS",
                "rule_id": existing[0]["id"],
                "message": "A rule with this (stream, scope, rule_type) already exists. Edit the existing row.",
            },
        )

    payload: dict[str, Any] = {
        "exam_id": str(exam_id),
        "stream_id": str(body.stream_id) if body.stream_id is not None else None,
        "scope": body.scope,
        "rule_type": body.rule_type,
        "value_num": body.value_num,
        "value_text": body.value_text,
        "value_json": body.value_json,
        "is_knockout": body.is_knockout,
        "source_url": body.source_url,
        "source_notes": body.source_notes,
        "source_document_id": str(body.source_document_id) if body.source_document_id is not None else None,
        "source_page_start": body.source_page_start,
        "source_page_end": body.source_page_end,
        # Provenance ledger: the author is stamped at create time so the reviewer
        # separation (created_by != verifier) can be enforced at verify time.
        "created_by": admin.get("id"),
        "reviewer_status": body.reviewer_status,
        **{f: getattr(body, f) for f in _DISPLAY_FIELDS},
    }
    inserted = (
        supabase.table("exam_eligibility_rules")
        .insert(payload)
        .execute()
        .data
        or []
    )
    row = inserted[0] if inserted else None
    _audit(
        supabase,
        admin,
        "eligibility_rule.create",
        "exam_eligibility_rule",
        str(row["id"]) if row else "unknown",
        after_payload=row,
        metadata=body.waiver_reason,
    )
    invalidate_eligibility_rules_cache()
    return {"rule": row}


@router.put("/rules/{rule_id}")
def update_rule(
    rule_id: UUID,
    body: RuleUpdate,
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    supabase = get_supabase_admin()
    existing = (
        supabase.table("exam_eligibility_rules")
        .select(_RULE_SELECT)
        .eq("id", str(rule_id))
        .limit(1)
        .execute()
        .data
        or []
    )
    if not existing:
        raise HTTPException(status_code=404, detail="rule_not_found")
    current = existing[0]

    # The generic update path can never PROMOTE a rule to verified — that
    # transition is document-gated and reviewer-separated, so it must go through
    # POST /rules/{rule_id}/review (migration 257). Demotion away from verified
    # is still allowed here (and also happens implicitly on a material edit).
    if body.reviewer_status == "verified" and current.get("reviewer_status") != "verified":
        raise HTTPException(
            status_code=422,
            detail=(
                "Promotion to 'verified' is not allowed via update. Use "
                "POST /rules/{rule_id}/review, which enforces the reviewed-document "
                "trust gate and reviewer separation."
            ),
        )

    merged_scope = body.scope if body.scope is not None else current["scope"]
    merged_type = body.rule_type if body.rule_type is not None else current["rule_type"]
    merged_value_num = body.value_num if body.value_num is not None else current.get("value_num")
    merged_value_text = (
        body.value_text if body.value_text is not None else current.get("value_text")
    )
    merged_value_json = (
        body.value_json if body.value_json is not None else current.get("value_json")
    )
    merged_status = (
        body.reviewer_status if body.reviewer_status is not None else current["reviewer_status"]
    )
    _validate_rule_shape(
        scope=merged_scope,
        rule_type=merged_type,
        value_num=merged_value_num,
        value_text=merged_value_text,
        reviewer_status=merged_status,
        value_json=merged_value_json,
    )
    merged_stream = (
        body.stream_id if "stream_id" in body.model_fields_set else current.get("stream_id")
    )
    merged_page_start = (
        body.source_page_start if "source_page_start" in body.model_fields_set
        else current.get("source_page_start")
    )
    merged_page_end = (
        body.source_page_end if "source_page_end" in body.model_fields_set
        else current.get("source_page_end")
    )
    _validate_page_locator(merged_page_start, merged_page_end)
    _reject_ambiguous_linked_qualification(
        supabase, current["exam_id"], merged_stream, merged_scope, merged_type, merged_status
    )

    patch: dict[str, Any] = {}
    if body.scope is not None:
        patch["scope"] = body.scope
    if body.rule_type is not None:
        patch["rule_type"] = body.rule_type
    # stream_id uses presence-in-payload (not non-null) so an operator can CLEAR
    # a stream assignment (set null) to return a rule to common scope.
    if "stream_id" in body.model_fields_set:
        patch["stream_id"] = str(body.stream_id) if body.stream_id is not None else None
    if body.value_num is not None:
        patch["value_num"] = body.value_num
    if body.value_text is not None:
        patch["value_text"] = body.value_text
    if body.value_json is not None:
        patch["value_json"] = body.value_json
    if body.is_knockout is not None:
        patch["is_knockout"] = body.is_knockout
    if body.source_url is not None:
        patch["source_url"] = body.source_url
    if body.source_notes is not None:
        patch["source_notes"] = body.source_notes
    if "source_document_id" in body.model_fields_set:
        patch["source_document_id"] = (
            str(body.source_document_id) if body.source_document_id is not None else None
        )
    if "source_page_start" in body.model_fields_set:
        patch["source_page_start"] = body.source_page_start
    if "source_page_end" in body.model_fields_set:
        patch["source_page_end"] = body.source_page_end
    for f in _DISPLAY_FIELDS:
        if f in body.model_fields_set:
            patch[f] = getattr(body, f)

    # A material edit to a currently-verified rule silently demotes it to draft
    # and clears the verification stamp: trusted content may not drift while the
    # row still claims to be verified (migration 257 enforces this at the DB too).
    def _is_material_change() -> bool:
        for f in _MATERIAL_FIELDS:
            if f in patch and patch[f] != current.get(f):
                return True
        return False

    demoted_by_material_edit = False
    currently_verified = current.get("reviewer_status") == "verified"
    if currently_verified and _is_material_change():
        # A material edit to a verified rule ALWAYS demotes it to draft and clears
        # the stamp — even if the body re-asserts reviewer_status='verified' (a
        # no-op that would otherwise leave trusted content drifting). Migration
        # 256's DB trigger is the backstop for this rule.
        patch["reviewer_status"] = "draft"
        patch["verified_by"] = None
        patch["verified_at"] = None
        demoted_by_material_edit = True
    elif body.reviewer_status is not None:
        # Explicit status change on the generic path is only ever a demotion
        # (promotion to verified was rejected above). Clear the stamp when
        # leaving verified.
        patch["reviewer_status"] = body.reviewer_status
        if body.reviewer_status != "verified":
            patch["verified_by"] = None
            patch["verified_at"] = None
    patch["updated_at"] = datetime.now(timezone.utc).isoformat()

    updated = (
        supabase.table("exam_eligibility_rules")
        .update(patch)
        .eq("id", str(rule_id))
        .execute()
        .data
        or []
    )
    audit_action = "eligibility_rule.demote" if demoted_by_material_edit else "eligibility_rule.update"
    _audit(
        supabase,
        admin,
        audit_action,
        "exam_eligibility_rule",
        str(rule_id),
        before_payload=current,
        after_payload=updated[0] if updated else patch,
        metadata=body.waiver_reason,
    )
    invalidate_eligibility_rules_cache()
    return {"rule": updated[0] if updated else None}


# ── Review endpoint (document-gated trust transition) ─────────────────────


# Allowed reviewer_status transitions for exam_eligibility_rules (migration 257).
_RULE_ALLOWED_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "draft": ("verified", "archived"),
    "verified": ("draft", "archived"),
    "archived": ("draft",),
}
_RULE_ALL_TARGET_STATUSES = frozenset(
    s for targets in _RULE_ALLOWED_TRANSITIONS.values() for s in targets
)


class RuleReview(BaseModel):
    status: str = Field(..., description="Target reviewer_status: 'verified', 'draft', or 'archived'")
    reason: str = Field(..., min_length=8, max_length=500)


@router.post("/rules/{rule_id}/review")
def review_rule(
    rule_id: UUID,
    body: RuleReview,
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Document-gated trust transition for an eligibility rule.

    Promotion to ``verified`` is authoritative inside the
    ``review_exam_eligibility_rule`` RPC (migration 257): it runs under a row
    lock and requires a direct page locator into a VERIFIED syllabus document
    backed by an authoritative, processed, page-extracted ``document_assets``
    row, with the reviewer distinct from the rule's ``created_by``. There is no
    URL-only or waiver-based verification through this path.
    """
    if body.status not in _RULE_ALL_TARGET_STATUSES:
        raise HTTPException(
            status_code=422,
            detail=f"status must be one of {sorted(_RULE_ALL_TARGET_STATUSES)}",
        )
    supabase = get_supabase_admin()
    existing = (
        supabase.table("exam_eligibility_rules")
        .select(_RULE_SELECT)
        .eq("id", str(rule_id))
        .limit(1)
        .execute()
        .data
        or []
    )
    if not existing:
        raise HTTPException(status_code=404, detail="rule_not_found")
    from_status = existing[0].get("reviewer_status", "draft")
    allowed = _RULE_ALLOWED_TRANSITIONS.get(from_status, ())
    if body.status not in allowed:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Transition '{from_status}' → '{body.status}' is not allowed. "
                f"Allowed targets from '{from_status}': {list(allowed)}"
            ),
        )
    # ELIG-1: age is cycle-only. Migration 315 forbids a verified baseline
    # age_min/age_max (CHECK); say so before the RPC would fail.
    if body.status == "verified" and existing[0].get("rule_type") in ("age_min", "age_max"):
        raise HTTPException(
            status_code=422,
            detail={
                "error": "baseline_age_not_verifiable",
                "message": (
                    "Baseline age_min/age_max rules can no longer be verified: age is "
                    "evaluated per cycle. Author a dob_window (and age_relaxation rows) on "
                    "the cycle with POST /cycles/{cycle_id}/rules."
                ),
            },
        )

    try:
        result = supabase.rpc(
            "review_exam_eligibility_rule",
            {
                "p_rule_id": str(rule_id),
                "p_expected_status": from_status,
                "p_target_status": body.status,
                "p_reason": body.reason,
                "p_actor_id": admin.get("id"),
                "p_actor_email": admin.get("email"),
            },
        ).execute()
    except Exception as exc:  # noqa: BLE001
        raise _map_rpc_error(exc) from exc

    invalidate_eligibility_rules_cache()
    data = result.data
    return {"ok": True, "audit_id": data["audit_id"], "rule": data["row"]}


def _map_rpc_error(exc: Exception, not_found_detail: str = "rule_not_found") -> HTTPException:
    """Map a review RPC failure to a stable HTTP status.

    ``provenance_incomplete`` is matched first: its blocking fields can contain
    ``*_not_found`` (``cycle_not_found``, ``source_document_id_not_found``),
    which are 422 trust-gate failures, not a missing row."""
    msg = str(exc)
    low = msg.lower()
    if "provenance_incomplete" in low:
        blocking: list[str] = []
        if "blocking_fields=" in low:
            fields_raw = low.split("blocking_fields=", 1)[1].split()[0].rstrip(".,'\"}")
            blocking = [f for f in fields_raw.split(",") if f]
        return HTTPException(
            status_code=422,
            detail={"error": "provenance_incomplete", "blocking_fields": blocking},
        )
    if "concurrent_modification" in low:
        return HTTPException(
            status_code=409,
            detail="Concurrent modification: rule status changed since read. Re-fetch and retry.",
        )
    if "not_found" in low:
        return HTTPException(status_code=404, detail=not_found_detail)
    if any(tok in low for tok in (
        "transition_not_allowed", "invalid_reason", "invalid_target_status",
        "reviewer_is_creator", "creator_missing", "ambiguous_linked_qualification",
    )):
        return HTTPException(status_code=422, detail=msg)
    logger.exception("review_exam_eligibility_rule RPC failed; no status change recorded")
    return HTTPException(status_code=500, detail="Review transaction failed; no status change recorded.")


@router.delete("/rules/{rule_id}")
def delete_rule(
    rule_id: UUID,
    hard: bool = Query(default=False),
    waiver_reason: str | None = Query(default=None),
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    supabase = get_supabase_admin()
    existing = (
        supabase.table("exam_eligibility_rules")
        .select(
            "id, exam_id, scope, rule_type, value_num, value_text, "
            "is_knockout, source_url, source_notes, reviewer_status, "
            "verified_by, verified_at, created_at, updated_at"
        )
        .eq("id", str(rule_id))
        .limit(1)
        .execute()
        .data
        or []
    )
    if not existing:
        raise HTTPException(status_code=404, detail="rule_not_found")
    current = existing[0]

    if hard:
        supabase.table("exam_eligibility_rules").delete().eq("id", str(rule_id)).execute()
        _audit(
            supabase,
            admin,
            "eligibility_rule.delete",
            "exam_eligibility_rule",
            str(rule_id),
            before_payload=current,
            metadata=waiver_reason,
        )
        invalidate_eligibility_rules_cache()
        return {"deleted": True, "hard": True}

    _require_trust_provenance(current.get("source_url"), waiver_reason)
    archive_patch = {
        "reviewer_status": "archived",
        "verified_by": None,
        "verified_at": None,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    supabase.table("exam_eligibility_rules").update(archive_patch).eq("id", str(rule_id)).execute()
    _audit(
        supabase,
        admin,
        "eligibility_rule.archive",
        "exam_eligibility_rule",
        str(rule_id),
        before_payload=current,
        after_payload={**current, **archive_patch},
        metadata=waiver_reason,
    )
    invalidate_eligibility_rules_cache()
    return {"deleted": True, "hard": False, "archived_by": admin.get("id")}


# ═════════════════════════════════════════════════════════════════════════
# ELIG-1 (migration 315): exam streams, cycle rules, CGPA formulas
# ═════════════════════════════════════════════════════════════════════════

import re as _re  # noqa: E402
from decimal import Decimal  # noqa: E402

from pydantic import ConfigDict  # noqa: E402

from app.exam_eligibility.value_json import (  # noqa: E402
    SCOPE_ALL_ONLY,
    rule_discriminator,
    scheme_errors,
    scope_errors,
    value_json_errors,
)

_STREAM_KEY_RE = _re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
_STREAM_UNITS = {"post", "stream"}


def _validate_stream_metadata(metadata: dict[str, Any] | None) -> None:
    if metadata is None:
        return
    if "provenance" in metadata:
        raise HTTPException(
            status_code=422,
            detail={"error": "invalid_metadata", "errors": [{
                "path": "metadata.provenance",
                "message": "provenance is governed (streams are created 'draft') and cannot be set here",
            }]},
        )
    unit = metadata.get("unit")
    if unit is not None and unit not in _STREAM_UNITS:
        raise HTTPException(
            status_code=422,
            detail={"error": "invalid_metadata", "errors": [{
                "path": "metadata.unit", "message": "unit must be 'post' or 'stream'",
            }]},
        )


class StreamCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    stream_key: str
    name: str = Field(..., min_length=1, max_length=200)
    description: str | None = None
    metadata: dict[str, Any] | None = None


class StreamPatch(BaseModel):
    """Only name, is_active and metadata are editable; ``stream_key`` is the
    identity rules and cycles hang off, so it never changes."""
    model_config = ConfigDict(extra="forbid")
    name: str | None = Field(default=None, min_length=1, max_length=200)
    is_active: bool | None = None
    metadata: dict[str, Any] | None = None


_STREAM_SELECT = "id, exam_id, stream_key, name, description, is_active, metadata, created_at, updated_at"


@router.post("/exams/{exam_id}/streams")
def create_stream(
    exam_id: UUID,
    body: StreamCreate,
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Create one exam stream / post. Lands with ``metadata.provenance='draft'``
    and ``is_active=false``: it reaches aspirants only once an admin activates
    it with PATCH. Posts are never seeded here."""
    if not _STREAM_KEY_RE.match(body.stream_key or ""):
        raise HTTPException(
            status_code=422,
            detail={"error": "invalid_stream_key", "errors": [{
                "path": "stream_key",
                "message": "lowercase letters, digits, '_' or '-', starting with a letter or digit (max 64)",
            }]},
        )
    _validate_stream_metadata(body.metadata)
    supabase = get_supabase_admin()
    if not supabase.table("exams").select("id").eq("id", str(exam_id)).limit(1).execute().data:
        raise HTTPException(status_code=404, detail="exam_not_found")
    dup = (
        supabase.table("exam_streams").select("id")
        .eq("exam_id", str(exam_id)).eq("stream_key", body.stream_key)
        .limit(1).execute().data
        or []
    )
    if dup:
        raise HTTPException(
            status_code=409,
            detail={"code": "STREAM_ALREADY_EXISTS", "stream_id": dup[0]["id"],
                    "message": "A stream with this stream_key already exists for the exam."},
        )
    payload = {
        "exam_id": str(exam_id),
        "stream_key": body.stream_key,
        "name": body.name,
        "description": body.description,
        "is_active": False,
        "metadata": {**(body.metadata or {}), "provenance": "draft"},
    }
    row = (supabase.table("exam_streams").insert(payload).execute().data or [None])[0]
    _audit(supabase, admin, "exam_stream.create", "exam_stream",
           str(row["id"]) if row else "unknown", after_payload=row)
    invalidate_eligibility_rules_cache()
    return {"stream": row}


@router.patch("/exams/{exam_id}/streams/{stream_id}")
def update_stream(
    exam_id: UUID,
    stream_id: UUID,
    body: StreamPatch,
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    _validate_stream_metadata(body.metadata)
    supabase = get_supabase_admin()
    current = (
        supabase.table("exam_streams").select(_STREAM_SELECT)
        .eq("id", str(stream_id)).eq("exam_id", str(exam_id))
        .limit(1).execute().data
        or []
    )
    if not current:
        raise HTTPException(status_code=404, detail="stream_not_found")
    before = current[0]
    patch: dict[str, Any] = {}
    if body.name is not None:
        patch["name"] = body.name
    if body.is_active is not None:
        patch["is_active"] = body.is_active
    if body.metadata is not None:
        # Shallow merge; the governed provenance marker is preserved.
        old_meta = before.get("metadata") if isinstance(before.get("metadata"), dict) else {}
        patch["metadata"] = {**old_meta, **body.metadata,
                             **({"provenance": old_meta["provenance"]} if "provenance" in old_meta else {})}
    if not patch:
        raise HTTPException(status_code=422, detail="no editable field supplied (name, is_active, metadata)")
    patch["updated_at"] = datetime.now(timezone.utc).isoformat()
    updated = (
        supabase.table("exam_streams").update(patch)
        .eq("id", str(stream_id)).eq("exam_id", str(exam_id))
        .execute().data
        or []
    )
    after = next((r for r in updated if str(r.get("id")) == str(stream_id)), None) or {**before, **patch}
    _audit(supabase, admin, "exam_stream.update", "exam_stream", str(stream_id),
           before_payload=before, after_payload=after)
    invalidate_eligibility_rules_cache()
    return {"stream": after}


# ── cycle rules (exam_cycle_stream_eligibility) ─────────────────────────────

_CYCLE_LEGACY_RULE_TYPES = _ALLOWED_RULE_TYPES | {"experience_min_years"}
_CYCLE_RULE_TYPES = _CYCLE_LEGACY_RULE_TYPES | _CYCLE_ONLY_RULE_TYPES
_CUTOFF_BASES = {"cycle_notification", "fixed_date"}

_CYCLE_RULE_SELECT = (
    "id, exam_cycle_id, stream_id, scope, rule_type, value_num, value_text, value_json, "
    "cutoff_date_basis, cutoff_date, is_knockout, source_url, source_notes, "
    "source_document_id, source_page_start, source_page_end, created_by, reviewer_status, "
    "verified_by, verified_at, created_at, updated_at, explainer, clause_ref, worked_example"
)
# Mirrors trg_ecse_block_verified_material_edit (migration 315).
_CYCLE_MATERIAL_FIELDS = {
    "scope", "rule_type", "stream_id", "value_num", "value_text", "value_json",
    "is_knockout", "cutoff_date_basis", "cutoff_date", "source_document_id",
    "source_page_start", "source_page_end", "explainer", "clause_ref", "worked_example",
}


class CycleRuleCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    stream_id: UUID | None = None  # NULL = cycle-wide (stream-less exams, shared rules)
    scope: str = Field(default="all")
    rule_type: str
    value_num: float | None = None
    value_text: str | None = None
    value_json: dict | list | None = None
    cutoff_date_basis: str | None = None
    cutoff_date: str | None = None
    is_knockout: bool = True
    source_url: str | None = None
    source_notes: str | None = None
    source_document_id: UUID | None = None
    source_page_start: int | None = None
    source_page_end: int | None = None
    explainer: str | None = None
    clause_ref: str | None = None
    worked_example: str | None = None
    reviewer_status: str = Field(default="draft")


class CycleRuleUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    stream_id: UUID | None = None
    scope: str | None = None
    rule_type: str | None = None
    value_num: float | None = None
    value_text: str | None = None
    value_json: dict | list | None = None
    cutoff_date_basis: str | None = None
    cutoff_date: str | None = None
    is_knockout: bool | None = None
    source_url: str | None = None
    source_notes: str | None = None
    source_document_id: UUID | None = None
    source_page_start: int | None = None
    source_page_end: int | None = None
    explainer: str | None = None
    clause_ref: str | None = None
    worked_example: str | None = None
    reviewer_status: str | None = None


def _validate_cycle_rule(
    *, scope: str, rule_type: str, value_num, value_text, value_json,
    cutoff_date_basis, cutoff_date, reviewer_status: str,
) -> None:
    if rule_type not in _CYCLE_RULE_TYPES:
        raise HTTPException(status_code=400, detail=f"invalid_rule_type: {rule_type}")
    if scope not in _ALLOWED_SCOPES:
        raise HTTPException(status_code=400, detail=f"invalid_scope: {scope}")
    if reviewer_status not in _ALLOWED_REVIEWER_STATUS:
        raise HTTPException(status_code=400, detail=f"invalid_reviewer_status: {reviewer_status}")
    if cutoff_date_basis is not None and cutoff_date_basis not in _CUTOFF_BASES:
        raise HTTPException(status_code=422, detail={"error": "invalid_cutoff", "errors": [{
            "path": "cutoff_date_basis", "message": "must be 'cycle_notification' or 'fixed_date'"}]})
    if cutoff_date is not None:
        try:
            datetime.strptime(cutoff_date, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(status_code=422, detail={"error": "invalid_cutoff", "errors": [{
                "path": "cutoff_date", "message": "must be a YYYY-MM-DD date"}]}) from None
    if rule_type in _CYCLE_ONLY_RULE_TYPES:
        errors = value_json_errors(rule_type, value_json)
        if rule_type in SCOPE_ALL_ONLY and scope != "all":
            errors.insert(0, {"path": "scope", "message": f"{rule_type} rows must have scope 'all'"})
        if errors:
            raise HTTPException(status_code=422, detail={
                "error": "invalid_value_json", "rule_type": rule_type, "errors": errors})
        return
    if rule_type == "experience_min_years":
        if value_num is None:
            raise HTTPException(status_code=400, detail="experience_min_years requires value_num")
        return
    _validate_rule_shape(scope=scope, rule_type=rule_type, value_num=value_num,
                         value_text=value_text, reviewer_status=reviewer_status,
                         value_json=value_json)


def _load_cycle(supabase, cycle_id: str) -> dict[str, Any]:
    rows = (
        supabase.table("exam_cycles").select("id, exam_id, cycle_name, reviewer_status, status")
        .eq("id", cycle_id).limit(1).execute().data
        or []
    )
    if not rows:
        raise HTTPException(status_code=404, detail="cycle_not_found")
    return rows[0]


def _check_stream_in_cycle(supabase, cycle: dict[str, Any], stream_id: str | None) -> None:
    """A stream row needs the stream to belong to the cycle's exam and to be
    linked to the cycle (composite FK to exam_cycle_streams, migration 248)."""
    if stream_id is None:
        return
    stream = (
        supabase.table("exam_streams").select("id, exam_id")
        .eq("id", stream_id).limit(1).execute().data
        or []
    )
    if not stream or str(stream[0].get("exam_id")) != str(cycle.get("exam_id")):
        raise HTTPException(status_code=422, detail={"error": "stream_not_in_exam", "errors": [{
            "path": "stream_id", "message": "stream does not belong to this cycle's exam"}]})
    link = (
        supabase.table("exam_cycle_streams").select("exam_cycle_id")
        .eq("exam_cycle_id", str(cycle["id"])).eq("stream_id", stream_id)
        .limit(1).execute().data
        or []
    )
    if not link:
        raise HTTPException(status_code=422, detail={"error": "stream_not_in_cycle", "errors": [{
            "path": "stream_id", "message": "stream is not linked to this cycle (exam_cycle_streams)"}]})


def _relaxation_identity(value_json: Any) -> tuple:
    v = value_json if isinstance(value_json, dict) else {}
    identity: tuple = (v.get("kind"), v.get("category"), v.get("qualification"), v.get("label"))
    # Migration 322: a regional relaxation is a different rule.
    return identity + (v["region"],) if v.get("region") is not None else identity


def _cycle_rule_conflict(
    supabase, cycle_id: str, stream_id: str | None, scope: str, rule_type: str,
    value_json: Any, exclude_id: str | None = None,
) -> str | None:
    """Pre-empt 315's unique indexes (NULLS NOT DISTINCT) with a clean 409."""
    cands = (
        supabase.table("exam_cycle_stream_eligibility")
        .select("id, stream_id, scope, rule_type, value_json")
        .eq("exam_cycle_id", cycle_id).eq("rule_type", rule_type)
        .limit(500).execute().data
        or []
    )
    for c in cands:
        if exclude_id is not None and str(c["id"]) == exclude_id:
            continue
        if (str(c["stream_id"]) if c.get("stream_id") else None) != stream_id:
            continue
        if rule_type == "age_relaxation":
            if _relaxation_identity(c.get("value_json")) == _relaxation_identity(value_json):
                return str(c["id"])
        elif c.get("scope") == scope and (
                rule_discriminator(rule_type, c.get("value_json"))
                == rule_discriminator(rule_type, value_json)):
            # Migration 322: per-region posts, per-stage standards, per-language
            # and per-level requirements are separate rows.
            return str(c["id"])
    return None


def _check_cycle_rule_context(
    supabase, cycle_id: str, stream_id: str | None, rule_type: str, scope: str,
    value_json: Any, exclude_id: str | None = None,
) -> None:
    """ELIG-SCHEMA-2: stream placement (category_scheme is cycle-wide,
    age_relaxation_policy per stream) and category codes against the cycle's
    category_scheme (D20). 422 ``invalid_value_json`` like the shape check."""
    errors = scope_errors(rule_type, scope, cycle_wide=stream_id is None)
    errors = [e for e in errors if e["path"] != "scope"]  # reported by the shape check
    if rule_type in ("category_scheme", "age_relaxation", "reserved_posts", "physical_standard"):
        rows = (
            supabase.table("exam_cycle_stream_eligibility")
            .select("id, rule_type, value_json")
            .eq("exam_cycle_id", cycle_id)
            .in_("rule_type", ["category_scheme", "age_relaxation", "reserved_posts", "physical_standard"])
            .limit(5000).execute().data
            or []
        )
        rows = [r for r in rows if exclude_id is None or str(r.get("id")) != exclude_id]
        rows.append({"rule_type": rule_type, "value_json": value_json, "index": "new"})
        if rule_type == "category_scheme":
            # Re-check every existing row against the new scheme.
            rows = [{**r, "index": r.get("index", "existing")} for r in rows]
        errors += [{"path": e["path"], "message": e["message"]} for e in scheme_errors(rows)
                   if e.get("index") in ("new", "existing")]
    if errors:
        raise HTTPException(status_code=422, detail={
            "error": "invalid_value_json", "rule_type": rule_type, "errors": errors})


@router.get("/exams/{exam_id}/cycle-rules")
def list_cycle_rules_for_exam(
    exam_id: UUID,
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Every cycle of the exam with all its rules (every status), cycle-wide
    rows (``stream_id`` null) included."""
    supabase = get_supabase_admin()
    if not supabase.table("exams").select("id").eq("id", str(exam_id)).limit(1).execute().data:
        raise HTTPException(status_code=404, detail="exam_not_found")
    cycles = (
        supabase.table("exam_cycles")
        .select("id, exam_id, cycle_name, year, status, reviewer_status, notification_date")
        .eq("exam_id", str(exam_id)).limit(200).execute().data
        or []
    )
    ids = [c["id"] for c in cycles]
    rules = (
        supabase.table("exam_cycle_stream_eligibility").select(_CYCLE_RULE_SELECT)
        .in_("exam_cycle_id", ids).limit(5000).execute().data
        or []
    ) if ids else []
    by_cycle: dict[str, list[dict[str, Any]]] = {}
    for r in rules:
        by_cycle.setdefault(str(r["exam_cycle_id"]), []).append(r)
    return {"cycles": [{**c, "rules": by_cycle.get(str(c["id"]), [])} for c in cycles]}


@router.post("/cycles/{cycle_id}/rules")
def create_cycle_rule(
    cycle_id: UUID,
    body: CycleRuleCreate,
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    if body.reviewer_status != "draft":
        raise HTTPException(
            status_code=422,
            detail=(
                f"Cycle rules must be created as 'draft' (got '{body.reviewer_status}'). "
                "Promote via POST /cycle-rules/{rule_id}/review."
            ),
        )
    _validate_cycle_rule(
        scope=body.scope, rule_type=body.rule_type, value_num=body.value_num,
        value_text=body.value_text, value_json=body.value_json,
        cutoff_date_basis=body.cutoff_date_basis, cutoff_date=body.cutoff_date,
        reviewer_status=body.reviewer_status,
    )
    _validate_page_locator(body.source_page_start, body.source_page_end)
    supabase = get_supabase_admin()
    cycle = _load_cycle(supabase, str(cycle_id))
    stream_id = str(body.stream_id) if body.stream_id is not None else None
    _check_stream_in_cycle(supabase, cycle, stream_id)
    _check_cycle_rule_context(supabase, str(cycle_id), stream_id, body.rule_type, body.scope,
                              body.value_json)
    dup = _cycle_rule_conflict(supabase, str(cycle_id), stream_id, body.scope,
                               body.rule_type, body.value_json)
    if dup:
        raise HTTPException(status_code=409, detail={
            "code": "RULE_ALREADY_EXISTS", "rule_id": dup,
            "message": "This cycle already has that rule for the stream/scope. Edit the existing row."})
    payload: dict[str, Any] = {
        "exam_cycle_id": str(cycle_id),
        "stream_id": stream_id,
        "scope": body.scope,
        "rule_type": body.rule_type,
        "value_num": body.value_num,
        "value_text": body.value_text,
        "value_json": body.value_json,
        "cutoff_date_basis": body.cutoff_date_basis,
        "cutoff_date": body.cutoff_date,
        "is_knockout": body.is_knockout,
        "source_url": body.source_url,
        "source_notes": body.source_notes,
        "source_document_id": str(body.source_document_id) if body.source_document_id else None,
        "source_page_start": body.source_page_start,
        "source_page_end": body.source_page_end,
        "explainer": body.explainer,
        "clause_ref": body.clause_ref,
        "worked_example": body.worked_example,
        "created_by": admin.get("id"),
        "reviewer_status": "draft",
    }
    row = (supabase.table("exam_cycle_stream_eligibility").insert(payload).execute().data or [None])[0]
    _audit(supabase, admin, "eligibility_cycle_rule.create", "exam_cycle_stream_eligibility",
           str(row["id"]) if row else "unknown", after_payload=row)
    invalidate_eligibility_rules_cache()
    return {"rule": row}


@router.put("/cycle-rules/{rule_id}")
def update_cycle_rule(
    rule_id: UUID,
    body: CycleRuleUpdate,
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    supabase = get_supabase_admin()
    existing = (
        supabase.table("exam_cycle_stream_eligibility").select(_CYCLE_RULE_SELECT)
        .eq("id", str(rule_id)).limit(1).execute().data
        or []
    )
    if not existing:
        raise HTTPException(status_code=404, detail="rule_not_found")
    current = existing[0]
    if body.reviewer_status == "verified" and current.get("reviewer_status") != "verified":
        raise HTTPException(
            status_code=422,
            detail=("Promotion to 'verified' is not allowed via update. Use "
                    "POST /cycle-rules/{rule_id}/review (document-gated)."),
        )
    fields = body.model_fields_set

    def merged(name: str):
        return getattr(body, name) if name in fields else current.get(name)

    _validate_cycle_rule(
        scope=merged("scope"), rule_type=merged("rule_type"), value_num=merged("value_num"),
        value_text=merged("value_text"), value_json=merged("value_json"),
        cutoff_date_basis=merged("cutoff_date_basis"), cutoff_date=merged("cutoff_date"),
        reviewer_status=merged("reviewer_status"),
    )
    _validate_page_locator(merged("source_page_start"), merged("source_page_end"))
    cycle = _load_cycle(supabase, str(current["exam_cycle_id"]))
    new_stream = (str(body.stream_id) if body.stream_id is not None else None) if "stream_id" in fields \
        else (str(current["stream_id"]) if current.get("stream_id") else None)
    if "stream_id" in fields:
        _check_stream_in_cycle(supabase, cycle, new_stream)
    _check_cycle_rule_context(supabase, str(current["exam_cycle_id"]), new_stream, merged("rule_type"),
                              merged("scope"), merged("value_json"), exclude_id=str(rule_id))
    dup = _cycle_rule_conflict(supabase, str(current["exam_cycle_id"]), new_stream,
                               merged("scope"), merged("rule_type"), merged("value_json"),
                               exclude_id=str(rule_id))
    if dup:
        raise HTTPException(status_code=409, detail={
            "code": "RULE_ALREADY_EXISTS", "rule_id": dup,
            "message": "This cycle already has that rule for the stream/scope."})

    patch: dict[str, Any] = {}
    for name in fields:
        if name == "reviewer_status":
            continue
        value = getattr(body, name)
        if isinstance(value, UUID):
            value = str(value)
        patch[name] = value
    currently_verified = current.get("reviewer_status") == "verified"
    material = any(f in patch and patch[f] != current.get(f) for f in _CYCLE_MATERIAL_FIELDS)
    demoted = False
    if currently_verified and material:
        patch.update(reviewer_status="draft", verified_by=None, verified_at=None)
        demoted = True
    elif body.reviewer_status is not None:
        patch["reviewer_status"] = body.reviewer_status
        if body.reviewer_status != "verified":
            patch.update(verified_by=None, verified_at=None)
    patch["updated_at"] = datetime.now(timezone.utc).isoformat()
    updated = (
        supabase.table("exam_cycle_stream_eligibility").update(patch)
        .eq("id", str(rule_id)).execute().data
        or []
    )
    after = next((r for r in updated if str(r.get("id")) == str(rule_id)), None) or {**current, **patch}
    _audit(supabase, admin,
           "eligibility_cycle_rule.demote" if demoted else "eligibility_cycle_rule.update",
           "exam_cycle_stream_eligibility", str(rule_id), before_payload=current, after_payload=after)
    invalidate_eligibility_rules_cache()
    return {"rule": after}


@router.post("/cycle-rules/{rule_id}/review")
def review_cycle_rule(
    rule_id: UUID,
    body: RuleReview,
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Document-gated trust transition for a cycle rule (RPC
    ``review_exam_cycle_eligibility_rule``, migration 315): verified cycle,
    reviewed document on that cycle with a page locator, reviewer ≠ creator."""
    if body.status not in _RULE_ALL_TARGET_STATUSES:
        raise HTTPException(status_code=422,
                            detail=f"status must be one of {sorted(_RULE_ALL_TARGET_STATUSES)}")
    supabase = get_supabase_admin()
    existing = (
        supabase.table("exam_cycle_stream_eligibility").select("id, reviewer_status")
        .eq("id", str(rule_id)).limit(1).execute().data
        or []
    )
    if not existing:
        raise HTTPException(status_code=404, detail="rule_not_found")
    from_status = existing[0].get("reviewer_status", "draft")
    allowed = _RULE_ALLOWED_TRANSITIONS.get(from_status, ())
    if body.status not in allowed:
        raise HTTPException(status_code=422, detail=(
            f"Transition '{from_status}' → '{body.status}' is not allowed. "
            f"Allowed targets from '{from_status}': {list(allowed)}"))
    try:
        result = supabase.rpc("review_exam_cycle_eligibility_rule", {
            "p_rule_id": str(rule_id),
            "p_expected_status": from_status,
            "p_target_status": body.status,
            "p_reason": body.reason,
            "p_actor_id": admin.get("id"),
            "p_actor_email": admin.get("email"),
        }).execute()
    except Exception as exc:  # noqa: BLE001
        raise _map_rpc_error(exc) from exc
    invalidate_eligibility_rules_cache()
    data = result.data
    return {"ok": True, "audit_id": data["audit_id"], "rule": data["row"]}


@router.delete("/cycle-rules/{rule_id}")
def delete_cycle_rule(
    rule_id: UUID,
    hard: bool = Query(default=False),
    waiver_reason: str | None = Query(default=None),
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    supabase = get_supabase_admin()
    existing = (
        supabase.table("exam_cycle_stream_eligibility").select(_CYCLE_RULE_SELECT)
        .eq("id", str(rule_id)).limit(1).execute().data
        or []
    )
    if not existing:
        raise HTTPException(status_code=404, detail="rule_not_found")
    current = existing[0]
    if hard:
        supabase.table("exam_cycle_stream_eligibility").delete().eq("id", str(rule_id)).execute()
        _audit(supabase, admin, "eligibility_cycle_rule.delete", "exam_cycle_stream_eligibility",
               str(rule_id), before_payload=current, metadata=waiver_reason)
        invalidate_eligibility_rules_cache()
        return {"deleted": True, "hard": True}
    _require_trust_provenance(current.get("source_url"), waiver_reason)
    archive_patch = {"reviewer_status": "archived", "verified_by": None, "verified_at": None,
                     "updated_at": datetime.now(timezone.utc).isoformat()}
    supabase.table("exam_cycle_stream_eligibility").update(archive_patch).eq("id", str(rule_id)).execute()
    _audit(supabase, admin, "eligibility_cycle_rule.archive", "exam_cycle_stream_eligibility",
           str(rule_id), before_payload=current, after_payload={**current, **archive_patch},
           metadata=waiver_reason)
    invalidate_eligibility_rules_cache()
    return {"deleted": True, "hard": False, "archived_by": admin.get("id")}


# ── cycle ↔ stream links (exam_cycle_streams) — ELIG-2 L4 ───────────────────

_CYCLE_STREAM_SELECT = (
    "id, exam_cycle_id, stream_id, availability, vacancy_count, status, metadata, "
    "created_at, updated_at"
)


class CycleStreamCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    stream_id: UUID
    availability: str
    vacancy_count: int | None = Field(default=None, ge=0)
    metadata: dict[str, Any] | None = None


class CycleStreamPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    availability: str | None = None
    vacancy_count: int | None = Field(default=None, ge=0)
    metadata: dict[str, Any] | None = None


def _validate_availability(value: str | None) -> None:
    if value is not None and value not in _STREAM_AVAILABILITY_VALUES:
        raise HTTPException(status_code=422, detail={"error": "invalid_availability", "errors": [{
            "path": "availability",
            "message": "must be 'offered', 'not_offered' or 'expected'"}]})


def _cycle_stream_write_error(exc: Exception) -> HTTPException:
    """Map the 242 guards (P0422 trigger, unique pair) to clean responses."""
    text = str(exc)
    if "belong to different exams" in text:
        return HTTPException(status_code=422, detail={"error": "stream_not_in_exam", "errors": [{
            "path": "stream_id", "message": "stream does not belong to this cycle's exam"}]})
    if "phases depend" in text:
        return HTTPException(status_code=409, detail={
            "code": "CYCLE_STREAM_HAS_DEPENDENTS",
            "message": "Phases of this cycle are bound to the stream; it must stay offered or expected."})
    if "23505" in text or "duplicate key" in text:
        return HTTPException(status_code=409, detail={
            "code": "CYCLE_STREAM_EXISTS",
            "message": "This stream is already linked to the cycle. Edit the existing link."})
    return HTTPException(status_code=500, detail="cycle_stream_write_failed")


@router.get("/cycles/{cycle_id}/streams")
def list_cycle_streams(
    cycle_id: UUID,
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Every stream linked to the cycle, whatever its availability."""
    supabase = get_supabase_admin()
    _load_cycle(supabase, str(cycle_id))
    rows = (
        supabase.table("exam_cycle_streams").select(_CYCLE_STREAM_SELECT)
        .eq("exam_cycle_id", str(cycle_id)).limit(500).execute().data
        or []
    )
    return {"items": sorted(rows, key=lambda r: str(r.get("stream_id")))}


@router.post("/cycles/{cycle_id}/streams")
def create_cycle_stream(
    cycle_id: UUID,
    body: CycleStreamCreate,
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Link one of the exam's streams to a cycle. There is no DELETE: a stream
    the cycle does not offer is linked with ``availability='not_offered'``."""
    _validate_availability(body.availability)
    supabase = get_supabase_admin()
    cycle = _load_cycle(supabase, str(cycle_id))
    stream_id = str(body.stream_id)
    stream = (
        supabase.table("exam_streams").select("id, exam_id")
        .eq("id", stream_id).limit(1).execute().data
        or []
    )
    if not stream or str(stream[0].get("exam_id")) != str(cycle.get("exam_id")):
        raise HTTPException(status_code=422, detail={"error": "stream_not_in_exam", "errors": [{
            "path": "stream_id", "message": "stream does not belong to this cycle's exam"}]})
    dup = (
        supabase.table("exam_cycle_streams").select("id, exam_cycle_id, stream_id")
        .eq("exam_cycle_id", str(cycle_id)).eq("stream_id", stream_id)
        .limit(1).execute().data
        or []
    )
    if dup:
        raise HTTPException(status_code=409, detail={
            "code": "CYCLE_STREAM_EXISTS", "cycle_stream_id": dup[0].get("id"),
            "message": "This stream is already linked to the cycle. Edit the existing link."})
    payload = {
        "exam_cycle_id": str(cycle_id),
        "stream_id": stream_id,
        "availability": body.availability,
        "vacancy_count": body.vacancy_count,
        "metadata": body.metadata or {},
    }
    try:
        row = (supabase.table("exam_cycle_streams").insert(payload).execute().data or [None])[0]
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise _cycle_stream_write_error(exc) from exc
    row = row or payload
    _audit(supabase, admin, "exam_cycle_stream.create", "exam_cycle_stream",
           str(row.get("id") or f"{cycle_id}:{stream_id}"), after_payload=row)
    invalidate_eligibility_rules_cache()
    return {"cycle_stream": row}


@router.patch("/cycles/{cycle_id}/streams/{stream_id}")
def update_cycle_stream(
    cycle_id: UUID,
    stream_id: UUID,
    body: CycleStreamPatch,
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Edit a link's availability, vacancy count or metadata.

    Changing ``availability`` changes what the cycle offers, so every VERIFIED
    eligibility rule of that (cycle, stream) is demoted to ``draft`` — the same
    demotion a material edit of the rule itself causes — each with its own
    audit row. They return to aspirants only through the document-gated review.
    """
    _validate_availability(body.availability)
    fields = body.model_fields_set
    supabase = get_supabase_admin()
    _load_cycle(supabase, str(cycle_id))
    current = (
        supabase.table("exam_cycle_streams").select(_CYCLE_STREAM_SELECT)
        .eq("exam_cycle_id", str(cycle_id)).eq("stream_id", str(stream_id))
        .limit(1).execute().data
        or []
    )
    if not current:
        raise HTTPException(status_code=404, detail="cycle_stream_not_found")
    before = current[0]
    patch: dict[str, Any] = {}
    if "availability" in fields and body.availability is not None:
        patch["availability"] = body.availability
    if "vacancy_count" in fields:
        patch["vacancy_count"] = body.vacancy_count
    if "metadata" in fields and body.metadata is not None:
        patch["metadata"] = body.metadata
    if not patch:
        raise HTTPException(
            status_code=422,
            detail="no editable field supplied (availability, vacancy_count, metadata)")
    availability_changed = (
        "availability" in patch and patch["availability"] != before.get("availability")
    )
    now = datetime.now(timezone.utc).isoformat()
    patch["updated_at"] = now
    try:
        updated = (
            supabase.table("exam_cycle_streams").update(patch)
            .eq("exam_cycle_id", str(cycle_id)).eq("stream_id", str(stream_id))
            .execute().data
            or []
        )
    except Exception as exc:  # noqa: BLE001
        raise _cycle_stream_write_error(exc) from exc
    after = updated[0] if updated else {**before, **patch}
    _audit(supabase, admin, "exam_cycle_stream.update", "exam_cycle_stream",
           str(before.get("id") or f"{cycle_id}:{stream_id}"),
           before_payload=before, after_payload=after)

    demoted: list[str] = []
    if availability_changed:
        verified = (
            supabase.table("exam_cycle_stream_eligibility").select(_CYCLE_RULE_SELECT)
            .eq("exam_cycle_id", str(cycle_id)).eq("stream_id", str(stream_id))
            .eq("reviewer_status", "verified").limit(1000).execute().data
            or []
        )
        demotion = {"reviewer_status": "draft", "verified_by": None, "verified_at": None,
                    "updated_at": now}
        for rule in verified:
            rule = dict(rule)  # snapshot: the audit's "before" must not follow the write
            supabase.table("exam_cycle_stream_eligibility").update(demotion) \
                .eq("id", str(rule["id"])).execute()
            _audit(supabase, admin, "eligibility_cycle_rule.demote",
                   "exam_cycle_stream_eligibility", str(rule["id"]),
                   before_payload=rule, after_payload={**rule, **demotion},
                   metadata=(f"cycle stream availability changed: "
                             f"{before.get('availability')} -> {patch['availability']}"))
            demoted.append(str(rule["id"]))
    invalidate_eligibility_rules_cache()
    return {"cycle_stream": after, "demoted_rule_ids": demoted}


# ── CGPA conversion formulas ────────────────────────────────────────────────

_FORMULA_SELECT = (
    'id, university_name, applies_to, scale_max, multiplier, "offset", source_document_id, '
    "source_url, source_page_start, source_page_end, reviewer_status, created_by, "
    "verified_by, verified_at, created_at, updated_at"
)
# Mirrors trg_cgpa_formulas_block_verified_material_edit (migration 315).
_FORMULA_MATERIAL_FIELDS = {
    "university_name", "applies_to", "scale_max", "multiplier", "offset",
    "source_document_id", "source_page_start", "source_page_end",
}


class FormulaCreate(BaseModel):
    """percentage = cgpa × multiplier + offset, for CGPA on ``scale_max``.
    Numbers are decimals (sent as strings to keep every digit)."""
    model_config = ConfigDict(extra="forbid")
    university_name: str = Field(..., min_length=2, max_length=300)
    applies_to: str | None = None
    scale_max: Decimal = Field(..., gt=0)
    multiplier: Decimal
    offset: Decimal = Decimal(0)
    source_document_id: UUID | None = None
    source_url: str | None = None
    source_page_start: int | None = None
    source_page_end: int | None = None
    reviewer_status: str = Field(default="draft")


class FormulaUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    university_name: str | None = Field(default=None, min_length=2, max_length=300)
    applies_to: str | None = None
    scale_max: Decimal | None = Field(default=None, gt=0)
    multiplier: Decimal | None = None
    offset: Decimal | None = None
    source_document_id: UUID | None = None
    source_url: str | None = None
    source_page_start: int | None = None
    source_page_end: int | None = None
    reviewer_status: str | None = None


def _formula_value(value: Any) -> Any:
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, UUID):
        return str(value)
    return value


def _same_number(a: Any, b: Any) -> bool:
    try:
        return Decimal(str(a)) == Decimal(str(b))
    except Exception:  # noqa: BLE001
        return a == b


@router.get("/cgpa-formulas")
def list_cgpa_formulas(
    status: str | None = Query(default=None),
    university: str | None = Query(default=None, max_length=200),
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    supabase = get_supabase_admin()
    q = supabase.table("cgpa_conversion_formulas").select(_FORMULA_SELECT)
    if status is not None:
        if status not in _ALLOWED_REVIEWER_STATUS:
            raise HTTPException(status_code=422, detail=f"invalid status: {status}")
        q = q.eq("reviewer_status", status)
    if university:
        q = q.ilike("university_name", f"%{university.strip()}%")
    return {"formulas": q.order("university_name").limit(500).execute().data or []}


@router.post("/cgpa-formulas")
def create_cgpa_formula(
    body: FormulaCreate,
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    if body.reviewer_status != "draft":
        raise HTTPException(status_code=422, detail=(
            f"Formulas must be created as 'draft' (got '{body.reviewer_status}'). "
            "Promote via POST /cgpa-formulas/{formula_id}/review."))
    _validate_page_locator(body.source_page_start, body.source_page_end)
    supabase = get_supabase_admin()
    payload = {k: _formula_value(v) for k, v in body.model_dump().items()}
    payload.update(reviewer_status="draft", created_by=admin.get("id"))
    row = (supabase.table("cgpa_conversion_formulas").insert(payload).execute().data or [None])[0]
    _audit(supabase, admin, "cgpa_formula.create", "cgpa_conversion_formula",
           str(row["id"]) if row else "unknown", after_payload=row)
    invalidate_eligibility_rules_cache()
    return {"formula": row}


@router.put("/cgpa-formulas/{formula_id}")
def update_cgpa_formula(
    formula_id: UUID,
    body: FormulaUpdate,
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    supabase = get_supabase_admin()
    existing = (
        supabase.table("cgpa_conversion_formulas").select(_FORMULA_SELECT)
        .eq("id", str(formula_id)).limit(1).execute().data
        or []
    )
    if not existing:
        raise HTTPException(status_code=404, detail="formula_not_found")
    current = existing[0]
    if body.reviewer_status == "verified" and current.get("reviewer_status") != "verified":
        raise HTTPException(status_code=422, detail=(
            "Promotion to 'verified' is not allowed via update. Use "
            "POST /cgpa-formulas/{formula_id}/review (document-gated)."))
    if body.reviewer_status is not None and body.reviewer_status not in _ALLOWED_REVIEWER_STATUS:
        raise HTTPException(status_code=422, detail=f"invalid reviewer_status: {body.reviewer_status}")
    fields = body.model_fields_set
    for name in ("university_name", "scale_max", "multiplier"):
        if name in fields and getattr(body, name) is None:
            raise HTTPException(status_code=422, detail={"error": "invalid_formula", "errors": [{
                "path": name, "message": "may not be null"}]})
    _validate_page_locator(
        body.source_page_start if "source_page_start" in fields else current.get("source_page_start"),
        body.source_page_end if "source_page_end" in fields else current.get("source_page_end"),
    )
    patch = {k: _formula_value(getattr(body, k)) for k in fields if k != "reviewer_status"}
    if "offset" in patch and patch["offset"] is None:
        patch["offset"] = "0"
    material = any(
        f in patch and not (
            _same_number(patch[f], current.get(f)) if f in ("scale_max", "multiplier", "offset")
            else patch[f] == current.get(f)
        )
        for f in _FORMULA_MATERIAL_FIELDS
    )
    demoted = False
    if current.get("reviewer_status") == "verified" and material:
        patch.update(reviewer_status="draft", verified_by=None, verified_at=None)
        demoted = True
    elif body.reviewer_status is not None:
        patch["reviewer_status"] = body.reviewer_status
        if body.reviewer_status != "verified":
            patch.update(verified_by=None, verified_at=None)
    patch["updated_at"] = datetime.now(timezone.utc).isoformat()
    updated = (
        supabase.table("cgpa_conversion_formulas").update(patch)
        .eq("id", str(formula_id)).execute().data
        or []
    )
    after = next((r for r in updated if str(r.get("id")) == str(formula_id)), None) or {**current, **patch}
    _audit(supabase, admin, "cgpa_formula.demote" if demoted else "cgpa_formula.update",
           "cgpa_conversion_formula", str(formula_id), before_payload=current, after_payload=after)
    invalidate_eligibility_rules_cache()
    return {"formula": after}


@router.post("/cgpa-formulas/{formula_id}/review")
def review_cgpa_formula(
    formula_id: UUID,
    body: RuleReview,
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Document-gated trust transition (RPC ``review_cgpa_conversion_formula``,
    migration 315): reviewed document + page locator, reviewer ≠ creator."""
    if body.status not in _RULE_ALL_TARGET_STATUSES:
        raise HTTPException(status_code=422,
                            detail=f"status must be one of {sorted(_RULE_ALL_TARGET_STATUSES)}")
    supabase = get_supabase_admin()
    existing = (
        supabase.table("cgpa_conversion_formulas").select("id, reviewer_status")
        .eq("id", str(formula_id)).limit(1).execute().data
        or []
    )
    if not existing:
        raise HTTPException(status_code=404, detail="formula_not_found")
    from_status = existing[0].get("reviewer_status", "draft")
    allowed = _RULE_ALLOWED_TRANSITIONS.get(from_status, ())
    if body.status not in allowed:
        raise HTTPException(status_code=422, detail=(
            f"Transition '{from_status}' → '{body.status}' is not allowed. "
            f"Allowed targets from '{from_status}': {list(allowed)}"))
    try:
        result = supabase.rpc("review_cgpa_conversion_formula", {
            "p_formula_id": str(formula_id),
            "p_expected_status": from_status,
            "p_target_status": body.status,
            "p_reason": body.reason,
            "p_actor_id": admin.get("id"),
            "p_actor_email": admin.get("email"),
        }).execute()
    except Exception as exc:  # noqa: BLE001
        raise _map_rpc_error(exc, not_found_detail="formula_not_found") from exc
    invalidate_eligibility_rules_cache()
    data = result.data
    return {"ok": True, "audit_id": data["audit_id"], "formula": data["row"]}


@router.delete("/cgpa-formulas/{formula_id}")
def delete_cgpa_formula(
    formula_id: UUID,
    hard: bool = Query(default=False),
    waiver_reason: str | None = Query(default=None),
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    supabase = get_supabase_admin()
    existing = (
        supabase.table("cgpa_conversion_formulas").select(_FORMULA_SELECT)
        .eq("id", str(formula_id)).limit(1).execute().data
        or []
    )
    if not existing:
        raise HTTPException(status_code=404, detail="formula_not_found")
    current = existing[0]
    if hard:
        # aspirant_education.cgpa_formula_id references it; the FK decides.
        supabase.table("cgpa_conversion_formulas").delete().eq("id", str(formula_id)).execute()
        _audit(supabase, admin, "cgpa_formula.delete", "cgpa_conversion_formula",
               str(formula_id), before_payload=current, metadata=waiver_reason)
        invalidate_eligibility_rules_cache()
        return {"deleted": True, "hard": True}
    _require_trust_provenance(current.get("source_url"), waiver_reason)
    archive_patch = {"reviewer_status": "archived", "verified_by": None, "verified_at": None,
                     "updated_at": datetime.now(timezone.utc).isoformat()}
    supabase.table("cgpa_conversion_formulas").update(archive_patch).eq("id", str(formula_id)).execute()
    _audit(supabase, admin, "cgpa_formula.archive", "cgpa_conversion_formula", str(formula_id),
           before_payload=current, after_payload={**current, **archive_patch}, metadata=waiver_reason)
    invalidate_eligibility_rules_cache()
    return {"deleted": True, "hard": False, "archived_by": admin.get("id")}
