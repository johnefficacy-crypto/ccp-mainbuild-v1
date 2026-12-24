"""Canonical Supabase-backed routers (Phase 2 · Session ii).

Replaces the in-memory placeholders for: recruitments, profile, tracker,
community/forum, marketplace (courses), study OS. Each router queries
canonical tables only — no Mongo, no in-memory state.

Surfaces still served by ``app/api/placeholders.py``:
    - accountability (no canonical partner/group tables exist yet)
    - ai (scripted; Phase 2 session for real AI)
    - admin (uses canonical KPIs but still partly static)

All endpoints expose the same paths and response shapes the React app
already consumes, so no frontend page rewrites are required.
"""
from __future__ import annotations

import asyncio
import logging
import re
from datetime import date, datetime, timezone
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from supabase import Client

from app.analytics.events import record as record_event
from app.core.rate_limit import limit_ip, limit_user, limit_user_or_ip
from app.api.community_seed import (
    COMMUNITY_CHANNEL_RULES as _COMMUNITY_CHANNEL_RULES_SNAPSHOT,
    COMMUNITY_FLAIRS as _COMMUNITY_FLAIRS_SNAPSHOT,
    COMMUNITY_SPACES as _COMMUNITY_SPACES_SNAPSHOT,
    COMMUNITY_THREADS as _COMMUNITY_THREADS_SNAPSHOT,
    COMMUNITY_USERS as _COMMUNITY_USERS_SNAPSHOT,
)
from app.common.pagination import in_chunks
from app.core.auth import get_current_user, get_current_user_required_permanent, get_optional_user
from app.core.errors import DatabaseError
from app.db.supabase_client import get_supabase_admin
from app.payments.entitlement import get_entitlement
from app.db.utils import execute_or_raise
from app.utils.safe import SchemaDriftError, detect_schema_drift, safe_required
from app.study_os import learner_cache
from app.eligibility.recompute_queue import enqueue_eligibility_recompute
from app.profile.eligibility_mapper import build_user_eligibility_profile
from app.profile.consent import record_consent
from app.eligibility.experience import (
    CATEGORY_CODE_PATTERN,
    ESM_RELEASE_MODES,
    LANGUAGE_LEVELS,
    LANGUAGES,
    MARITAL_STATUSES,
    NATIONALITY_STATUSES,
    PWBD_CATEGORY_OF,
    PWBD_CODES,
    STATE_NAMES,
    SUBJECTS,
)

logger = logging.getLogger("career_copilot.canonical")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _slug(s: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")[:60]
    return base or "post"


def _safe(call, default=None, *, treat_error_as_default: bool = True):
    """Wrap a Supabase call; on error return default (or re-raise).

    Identity-critical reads — those that drive a "does this row exist"
    decision before an insert — must pass ``treat_error_as_default=False``
    so a transient supabase error can't be mistaken for "row missing"
    and produce a duplicate insert.

    Schema drift (missing column / relation / RPC) is detected and logged
    at WARNING level with the missing identifier so an operator can spot
    the gap in their migration state. The fallback to ``default`` is
    preserved for backward compatibility with read endpoints that prefer
    to surface an empty payload to the UI rather than 500. Persisting
    callers must continue to use ``treat_error_as_default=False`` so a
    drift surfaces before a downstream write happens on stale data.
    """
    try:
        return call()
    except Exception as exc:  # noqa: BLE001
        is_drift, code, missing = detect_schema_drift(exc)
        if is_drift:
            logger.warning(
                "supabase schema drift code=%s missing=%s: %s",
                code,
                missing,
                exc,
            )
        else:
            logger.warning("supabase call failed: %s", exc)
        if not treat_error_as_default:
            if is_drift:
                raise SchemaDriftError(
                    str(exc), code=code or "schema_drift", missing=missing
                ) from exc
            raise
        return default


# ════════════════════════════════════════════════════════════════════════════
#  RECRUITMENTS
# ════════════════════════════════════════════════════════════════════════════

router_recruitments = APIRouter(prefix="/recruitments", tags=["recruitments"])


_REC_SELECT = (
    "id, slug, name, year, status, publish_status, "
    "notification_date, apply_start_date, apply_end_date, "
    "total_vacancies, official_notification_url, exam_id, "
    "organizations ( id, name, type, state )"
)


def _shape_recruitment(row: dict[str, Any], saved_ids: set[str]) -> dict[str, Any]:
    """Coerce a Supabase recruitment row into the shape the UI expects."""
    org = row.get("organizations") or {}
    if isinstance(org, list):
        org = org[0] if org else {}
    slug = row.get("slug") or f"{_slug(row.get('name') or '')}-{(row.get('id') or '')[:8]}"
    return {
        "id": row.get("id"),
        "slug": slug,
        "name": row.get("name"),
        "year": row.get("year"),
        "organization": org.get("name"),
        "organization_code": (org.get("name") or "").split()[0][:6].upper() if org.get("name") else None,
        "type": org.get("type"),
        "state": org.get("state"),
        "stage": row.get("status") or "notification",
        "status": row.get("status") or "notification",
        "publish_status": row.get("publish_status"),
        "apply_window": {
            "open": str(row.get("apply_start_date")) if row.get("apply_start_date") else None,
            "close": str(row.get("apply_end_date")) if row.get("apply_end_date") else None,
        },
        "vacancies": row.get("total_vacancies"),
        "notification_url": row.get("official_notification_url"),
        # Surface the parent exam id on list rows so the frontend can map an
        # exam slug to its recruitment without a second per-row request.
        "exam_id": row.get("exam_id"),
        "saved": row.get("id") in saved_ids,
    }


def _eligibility_summary(supabase: Client, user_id: str) -> dict[str, dict[str, Any]]:
    """Map recruitment_id → {eligible: bool, conditional: bool, fail_reasons: [...]}."""
    rows = _safe(
        lambda: supabase.table("eligibility_results")
        .select("recruitment_id, is_eligible, is_conditional, fail_reasons, computed_at")
        .eq("user_id", user_id)
        .execute()
        .data,
        default=[],
    )
    by_rec: dict[str, dict[str, Any]] = {}
    for r in rows or []:
        rid = r["recruitment_id"]
        cur = by_rec.get(rid, {"eligible": False, "conditional": False, "fail_reasons": []})
        if r["is_eligible"]:
            cur["eligible"] = True
        elif r["is_conditional"]:
            cur["conditional"] = True
        if r.get("fail_reasons"):
            cur["fail_reasons"] = r["fail_reasons"]
        cur["computed_at"] = r.get("computed_at")
        by_rec[rid] = cur
    return by_rec


@router_recruitments.get("", dependencies=[Depends(limit_user_or_ip("public.read.catalog"))])
async def list_recruitments(
    status: str | None = None,
    q: str | None = None,
    user: dict | None = Depends(get_optional_user),
):
    supabase = get_supabase_admin()
    query = supabase.table("recruitments").select(_REC_SELECT).in_(
        "publish_status", ["published"]
    )
    if status and status != "all":
        # Map UI status (eligible/urgent/conditional) to recruitment lifecycle.
        # The UI's "eligible/urgent/conditional" maps from eligibility_results,
        # not from recruitments.status. We filter client-side after eligibility merge.
        pass
    if isinstance(q, str) and q.strip():
        query = query.ilike("name", f"%{q.strip()}%")
    rows = _safe(lambda: query.order("apply_end_date", desc=False).execute().data, default=[]) or []

    saved_ids: set[str] = set()
    elig: dict[str, dict[str, Any]] = {}
    if user is not None:
        saved_rows = _safe(
            lambda: supabase.table("tracked_recruitments")
            .select("recruitment_id")
            .eq("user_id", user["id"])
            .execute()
            .data,
            default=[],
        )
        saved_ids = {r["recruitment_id"] for r in saved_rows or []}
        elig = _eligibility_summary(supabase, user["id"])

    items: list[dict[str, Any]] = []
    for r in rows:
        item = _shape_recruitment(r, saved_ids)
        e = elig.get(item["id"], {})
        # Derive UI status pill from eligibility verdict + apply-window urgency.
        from datetime import date

        close = r.get("apply_end_date")
        is_urgent = False
        if close:
            try:
                days_left = (date.fromisoformat(str(close)) - date.today()).days
                is_urgent = 0 <= days_left <= 7
            except Exception:
                pass
        if e.get("eligible"):
            item["status"] = "urgent" if is_urgent else "eligible"
        elif e.get("conditional"):
            item["status"] = "conditional"
        else:
            item["status"] = "urgent" if is_urgent else (r.get("status") or "notification")
        item["eligibility"] = {
            "eligible": e.get("eligible", False),
            "conditional": e.get("conditional", False),
            "fail_reasons": e.get("fail_reasons", []),
        }
        items.append(item)

    if status and status != "all":
        items = [it for it in items if it["status"] == status]

    counts = {
        "all": len(items),
        "eligible": sum(1 for x in items if x["status"] == "eligible"),
        "urgent": sum(1 for x in items if x["status"] == "urgent"),
        "conditional": sum(1 for x in items if x["status"] == "conditional"),
    }
    return {"items": items, "counts": counts}


@router_recruitments.get("/saved")
async def saved_recruitments(user: dict = Depends(get_current_user)):
    supabase = get_supabase_admin()
    saved_rows = _safe(
        lambda: supabase.table("tracked_recruitments")
        .select("recruitment_id, created_at")
        .eq("user_id", user["id"])
        .order("created_at", desc=True)
        .execute()
        .data,
        default=[],
    ) or []
    if not saved_rows:
        return {"items": []}
    rec_ids = [r["recruitment_id"] for r in saved_rows]
    rows = _safe(
        lambda: in_chunks(rec_ids, lambda batch: (
            supabase.table("recruitments")
            .select(_REC_SELECT)
            .in_("id", batch)
            .execute()
            .data
        )),
        default=[],
    ) or []
    saved_ids = set(rec_ids)
    elig = _eligibility_summary(supabase, user["id"])
    items = []
    for r in rows:
        it = _shape_recruitment(r, saved_ids)
        it["eligibility"] = elig.get(it["id"], {"eligible": False, "conditional": False, "fail_reasons": []})
        items.append(it)
    return {"items": items}


@router_recruitments.post("/{rec_ref}/save", dependencies=[Depends(limit_user("learner.write"))])
async def toggle_save(rec_ref: str, user: dict = Depends(get_current_user)):
    """Toggle save by recruitment id OR slug ending in -<8-char-id>."""
    supabase = get_supabase_admin()
    rec_id = _resolve_rec_id(supabase, rec_ref)
    existing = _safe(
        lambda: supabase.table("tracked_recruitments")
        .select("id")
        .eq("user_id", user["id"])
        .eq("recruitment_id", rec_id)
        .execute()
        .data,
        default=[],
    ) or []
    if existing:
        supabase.table("tracked_recruitments").delete().eq("user_id", user["id"]).eq(
            "recruitment_id", rec_id
        ).execute()
        return {"saved": False}
    # `tracked_recruitments.created_at` has `DEFAULT now()` (migration 002)
    # and the unique index `uq_tracked_recruitments_user_recruitment`
    # (migration 005) keeps a concurrent double-save from inserting twice.
    supabase.table("tracked_recruitments").insert(
        {"user_id": user["id"], "recruitment_id": rec_id}
    ).execute()
    return {"saved": True}


def _resolve_rec_id(supabase: Client, ref: str) -> str:
    """Resolve recruitment deterministically: UUID->id, otherwise exact slug."""
    is_uuid = False
    try:
        UUID(str(ref))
        is_uuid = True
    except Exception:
        is_uuid = False

    if is_uuid:
        rows = _safe(lambda: supabase.table("recruitments").select("id").eq("id", ref).limit(1).execute().data, default=[]) or []
        if rows:
            return rows[0]["id"]
        raise HTTPException(status_code=404, detail="Recruitment not found")

    rows = _safe(lambda: supabase.table("recruitments").select("id").eq("slug", ref).limit(1).execute().data, default=[]) or []
    if rows:
        return rows[0]["id"]
    raise HTTPException(status_code=404, detail="Recruitment not found")


_ALLOWED_SOURCE_TRUST = {"low", "medium", "high", "official"}
_OFFICIAL_DOMAIN_SUFFIXES = (".gov.in", ".nic.in", ".gov", ".nic")


def _normalize_source_trust(raw: Any, fallback: str) -> str:
    """Coerce stored trust value to the published Literal set.

    Out-of-set values fall back to ``"low"`` and the caller logs a warning
    once so admin can spot drift. Never expose the raw value to the client.
    """
    if isinstance(raw, str) and raw in _ALLOWED_SOURCE_TRUST:
        return raw
    if raw not in (None, ""):
        logger.warning("source_trust out-of-set value coerced to low: %r", raw)
    return fallback


def _derive_source_trust(notification_url: str | None, stored: Any) -> str:
    if isinstance(stored, str) and stored in _ALLOWED_SOURCE_TRUST:
        return stored
    if stored not in (None, ""):
        logger.warning("source_trust out-of-set value coerced: %r", stored)
    url = (notification_url or "").lower()
    if url:
        for suffix in _OFFICIAL_DOMAIN_SUFFIXES:
            # Match host suffix only — substring match is enough since the
            # raw URL is admin-curated; coerce conservatively to "low" when
            # the suffix isn't present so we never over-trust a scrape.
            if suffix in url:
                return "official"
    return "low"


@router_recruitments.get("/{rec_ref}")
async def get_recruitment(rec_ref: str, user: dict = Depends(get_current_user)):
    supabase = get_supabase_admin()
    rec_id = _resolve_rec_id(supabase, rec_ref)
    rows = _safe(
        lambda: supabase.table("recruitments")
        .select(
            _REC_SELECT
            + ", recruitment_units ( id, organization_id, unit_code, unit_name, location_state, location_city, preference_order, organizations ( id, name, type, state ) )"
            + ", posts ( id, post_name, post_code, group_type, pay_level, job_type, recruitment_unit_id, language_requirements, exam_patterns ( id, stage_name, section_name, question_count, marks, duration_minutes, negative_marking, sort_order ), skill_tests ( id, test_type, speed_requirement, duration_minutes, evaluation_formula ) )"
        )
         .eq("id", rec_id)
        .in_("publish_status", ["published"])
        .limit(1)
        .execute()
        .data,
        default=[],
    ) or []
    if not rows:
        # 404 over leak: unpublished, draft, and not-found all collapse here.
        raise HTTPException(status_code=404, detail="Recruitment not found")
    row = rows[0]
    saved_ids: set[str] = set()
    elig: dict[str, Any] = {}
    saved_rows = _safe(
        lambda: supabase.table("tracked_recruitments")
        .select("recruitment_id")
        .eq("user_id", user["id"])
        .eq("recruitment_id", rec_id)
        .execute()
        .data,
        default=[],
    ) or []
    if saved_rows:
        saved_ids.add(rec_id)
    elig = _eligibility_summary(supabase, user["id"]).get(rec_id, {})

    out = _shape_recruitment(row, saved_ids)
    posts = row.get("posts") or []
    out["posts"] = posts
    out["units"] = row.get("recruitment_units") or []
    exam_id = row.get("exam_id")
    exam_slug = None
    if exam_id:
        exam_rows = _safe(
            lambda: supabase.table("exams")
            .select("id, slug, name")
            .eq("id", exam_id)
            .limit(1)
            .execute()
            .data,
            default=[],
        ) or []
        if exam_rows:
            exam_slug = exam_rows[0].get("slug")
            out["exam"] = {
                "id": exam_rows[0].get("id"),
                "slug": exam_slug,
                "name": exam_rows[0].get("name"),
            }
    out["exam_id"] = exam_id
    out["exam_slug"] = exam_slug
    out["eligibility_preview"] = {
        "verdict": (
            "eligible"
            if elig.get("eligible")
            else "conditional"
            if elig.get("conditional")
            else "pending"
        ),
        "matched_posts": sum(1 for _ in posts),
        "total_posts": len(posts),
        "fail_reasons": elig.get("fail_reasons", []),
        "computed_at": elig.get("computed_at"),
        "source": "deterministic-engine",
    }

    # ── PR2 secure detail overlay (camelCase out, snake_case in DB) ─────
    state = (
        "eligible" if elig.get("eligible")
        else "conditional" if elig.get("conditional")
        else "not_yet"
    )
    out["title"] = row.get("name")
    out["sourceUrl"] = row.get("official_notification_url")
    out["sourceTrust"] = _derive_source_trust(
        row.get("official_notification_url"), row.get("source_trust")
    )
    out["posts"] = [
        {
            "name": p.get("post_name"),
            "vacancies": p.get("vacancies"),
            "payScale": p.get("pay_level") or p.get("pay_scale"),
        }
        for p in posts
    ]
    out["eligibility"] = {
        "state": state,
        "criteria": [],
        "userMatch": {
            "eligible": bool(elig.get("eligible")),
            "conditional": bool(elig.get("conditional")),
        },
    }
    out["missingFields"] = elig.get("fail_reasons", []) or []
    out["documentsRequired"] = []
    out["applyWindow"] = {
        "start": str(row.get("apply_start_date")) if row.get("apply_start_date") else None,
        "end": str(row.get("apply_end_date")) if row.get("apply_end_date") else None,
    }
    out["cta"] = {
        "url": row.get("official_notification_url"),
        "label": "Apply on official portal" if row.get("official_notification_url") else None,
    }
    # Never expose admin-only fields. The select list above already omits
    # reviewer_notes / raw_html / extracted_data — these explicit pops are
    # defensive in case a future select grows.
    for hidden in ("reviewer_notes", "raw_html", "extracted_data", "raw_snapshot_url", "raw_snapshot_hash", "field_evidence"):
        out.pop(hidden, None)
    return out


# ════════════════════════════════════════════════════════════════════════════
#  PROFILE
# ════════════════════════════════════════════════════════════════════════════

router_profile = APIRouter(prefix="/profile", tags=["profile"])


_PROFILE_COLS = (
    "id, full_name, phone, gender, category, pwbd_status, domicile_state, "
    "nationality, ex_serviceman, govt_employee, dob, date_of_birth, "
    "service_years, graduation_year, target_type, target_exam, "
    "career_stage, career_goal, onboarding_step, onboarding_completed, "
    "is_admin, plan_id, avatar_url"
)

_PROFILE_IDENTITY_FIELDS = {
    "full_name",
    "phone",
    "gender",
    "category",
    "pwbd_status",
    "domicile_state",
    "nationality",
    "ex_serviceman",
    "service_years",
    "govt_employee",
    "date_of_birth",
    "dob",
    "career_stage",
    "career_goal",
    "target_type",
    "target_exam",
    "onboarding_step",
    "onboarding_completed",
    "avatar_url",
}


class ProfileUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=120)
    full_name: str | None = Field(default=None, max_length=120)
    state: str | None = None
    phone: str | None = Field(default=None, max_length=20)
    gender: str | None = None
    category: str | None = None
    # ELIG-UI-1 L5: category sub-category (OBC creamy / non-creamy layer).
    # "" clears it. Stored on aspirant_reservations only.
    sub_category: Literal["", "ncl", "creamy_layer"] | None = None
    pwbd_status: str | None = None
    domicile_state: str | None = None
    nationality: str | None = None
    ex_serviceman: bool | None = None
    service_years: int | None = Field(default=None, ge=0, le=40)
    govt_employee: bool | None = None
    date_of_birth: str | None = None
    dob: str | None = None
    graduation_year: int | None = Field(default=None, ge=1990, le=2035)
    qualification_year: int | None = Field(default=None, ge=1990, le=2035)
    qualification: str | None = None
    education_level: str | None = None
    stream: str | None = None
    percentage: float | None = Field(default=None, ge=0, le=100)
    cgpa: float | None = Field(default=None, ge=0, le=10)
    weekly_hours_goal: int | None = Field(default=None, ge=0, le=120)
    goal_exams: list[str] | None = None
    career_stage: str | None = None
    career_goal: str | None = None
    target_type: str | None = None
    target_exam: str | None = None
    onboarding_step: str | None = None
    onboarding_completed: bool | None = None
    onboarded: bool | None = None
    avatar_url: str | None = None
    preferred_states: list[str] | None = None
    preferred_sectors: list[str] | None = None
    willing_to_relocate: bool | None = None
    study_mode: str | None = None
    study_hours_per_day: float | None = Field(default=None, ge=0, le=24)


class CertificationIn(BaseModel):
    certification_name: str = Field(min_length=1, max_length=120)
    issuing_body: str | None = Field(default=None, max_length=120)
    year_completed: int | None = Field(default=None, ge=1950, le=2100)
    is_active: bool = True


ExperienceType = Literal[
    "lending_credit", "risk_management", "treasury", "audit_compliance", "vc_pe_debt",
    "retail_lending_only", "legal_law_officer", "advocate_practice", "recovery",
    "contract_management", "translation_rajbhasha", "it_systems", "ai_ml", "web_app_dev",
    "rdbms_sql", "it_security", "it_infra_network", "research_teaching", "other",
]
RoleLevel = Literal["officer", "clerical", "other"]
EmploymentBasis = Literal["permanent", "direct_contract", "third_party", "self_employed"]
OrganisationKind = Literal[
    "scb", "aifi", "rbi", "sebi", "psu_insurer", "nbfc", "fintech", "mfi", "cpse",
    "government", "court_tribunal", "private", "startup_dpiit", "other",
]


class ExperienceIn(BaseModel):
    sector: str | None = None
    role: str | None = None
    organization: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    years_experience: float | None = Field(default=None, ge=0, le=80)
    # ELIG-1 (migration 315): typed experience, vocabularies mirror its CHECKs.
    experience_type: ExperienceType | None = None
    role_level: RoleLevel | None = None
    employment_basis: EmploymentBasis | None = None
    organisation_kind: OrganisationKind | None = None


_ISO_DATE = r"^\d{4}-\d{2}-\d{2}$"


_Subject = Literal[SUBJECTS]  # type: ignore[valid-type]


class EducationIn(BaseModel):
    """One education record (ELIG-1, D1/D4). Only the fields for the chosen
    grading system are stored; the others are cleared."""

    model_config = ConfigDict(extra="forbid")

    level: str = Field(min_length=1, max_length=40)
    degree: str | None = Field(default=None, max_length=120)
    stream: str | None = Field(default=None, max_length=120)
    institution: str | None = Field(default=None, max_length=200)
    university_name: str | None = Field(default=None, max_length=200)
    graduation_year: int | None = Field(default=None, ge=1950, le=2100)
    grading_system: Literal["marks", "cgpa", "percentage"]
    marks_obtained: float | None = Field(default=None, ge=0)
    marks_max: float | None = Field(default=None, gt=0)
    cgpa: float | None = Field(default=None, ge=0)
    cgpa_basis: float | None = Field(default=None, gt=0, le=100)
    cgpa_formula_id: UUID | None = None
    percentage: float | None = Field(default=None, ge=0, le=100)
    result_status: Literal["declared", "awaited"] = "declared"
    result_expected_date: str | None = Field(default=None, pattern=_ISO_DATE)
    result_declared_date: str | None = Field(default=None, pattern=_ISO_DATE)
    # ELIG-SCHEMA-2 (D17, D27). Written only when sent, so an update that
    # leaves them out keeps what PUT /education/{id}/subjects stored.
    subjects: list[_Subject] | None = Field(default=None, max_length=12)
    duration_years: float | None = Field(default=None, gt=0, le=10)

    @model_validator(mode="after")
    def _grading_fields(self) -> "EducationIn":
        gs = self.grading_system
        if gs == "marks":
            if self.marks_obtained is None or self.marks_max is None:
                raise ValueError("marks_obtained and marks_max are required for grading_system=marks")
            if self.marks_obtained > self.marks_max:
                raise ValueError("marks_obtained cannot exceed marks_max")
        elif gs == "cgpa":
            if self.cgpa is None:
                raise ValueError("cgpa is required for grading_system=cgpa")
            if self.cgpa_basis is None:
                self.cgpa_basis = 10.0
            if self.cgpa > self.cgpa_basis:
                raise ValueError("cgpa cannot exceed cgpa_basis")
        elif self.percentage is None:
            raise ValueError("percentage is required for grading_system=percentage")
        if self.cgpa_formula_id is not None and gs != "cgpa":
            raise ValueError("cgpa_formula_id applies only to grading_system=cgpa")
        if self.result_status == "awaited" and self.result_declared_date is not None:
            raise ValueError("result_declared_date is set only when result_status=declared")
        if self.result_status == "declared" and self.result_expected_date is not None:
            raise ValueError("result_expected_date is set only when result_status=awaited")
        return self

    def to_row(self) -> dict[str, Any]:
        row = self.model_dump(mode="json")
        for key in ("subjects", "duration_years"):
            if key not in self.model_fields_set:
                row.pop(key)
        if row.get("subjects") is not None:
            row["subjects"] = sorted(set(row["subjects"]))
        gs = self.grading_system
        if gs != "marks":
            row["marks_obtained"] = row["marks_max"] = None
        if gs != "cgpa":
            row["cgpa"] = row["cgpa_basis"] = row["cgpa_formula_id"] = None
        if gs != "percentage":
            row["percentage"] = None
        # Legacy readers still use is_completed.
        row["is_completed"] = self.result_status == "declared"
        return row


class ExamAttemptIn(BaseModel):
    exam_id: str
    attempts_used: int = Field(default=0, ge=0)


def _get_primary_education(supabase: Client, user_id: str) -> dict[str, Any]:
    rows = _safe(
        lambda: supabase.table("aspirant_education")
        .select("id, level, degree, stream, graduation_year, percentage, cgpa, is_completed")
        .eq("user_id", user_id)
        .order("is_completed", desc=True)
        .order("graduation_year", desc=True)
        .limit(1)
        .execute()
        .data,
        default=[],
    ) or []
    return rows[0] if rows else {}


def _get_preferences(supabase: Client, user_id: str) -> dict[str, Any]:
    rows = _safe(
        lambda: supabase.table("aspirant_preferences")
        .select("target_exams, preferred_states, preferred_sectors, willing_to_relocate, study_mode, study_hours_per_day, languages_known, preferred_language")
        .eq("user_id", user_id)
        .limit(1)
        .execute()
        .data,
        default=[],
    ) or []
    return rows[0] if rows else {}


def _get_location(supabase: Client, user_id: str) -> dict[str, Any]:
    rows = _safe(
        lambda: supabase.table("aspirant_location")
        .select("state, district, is_rural, domicile_certificate")
        .eq("user_id", user_id)
        .limit(1)
        .execute()
        .data,
        default=[],
    ) or []
    return rows[0] if rows else {}


def _get_reservations(supabase: Client, user_id: str) -> dict[str, Any]:
    rows = _safe(
        lambda: supabase.table("aspirant_reservations")
        .select(
            "category, sub_category, is_pwd, pwd_type, disability_code, is_ex_serviceman, "
            "family_income_annual, ews_assets, ews_certificate_available"
        )
        .eq("user_id", user_id)
        .limit(1)
        .execute()
        .data,
        default=[],
    ) or []
    return rows[0] if rows else {}


def _count_certifications(supabase: Client, user_id: str) -> list[dict[str, Any]]:
    return _safe(
        lambda: supabase.table("aspirant_certifications")
        .select("id")
        .eq("user_id", user_id)
        .eq("is_active", True)
        .execute()
        .data,
        default=[],
    ) or []


def _count_experience(supabase: Client, user_id: str) -> list[dict[str, Any]]:
    return _safe(
        lambda: supabase.table("aspirant_experience")
        .select("id")
        .eq("user_id", user_id)
        .execute()
        .data,
        default=[],
    ) or []


def _count_exam_attempts(supabase: Client, user_id: str) -> list[dict[str, Any]]:
    return _safe(
        lambda: supabase.table("aspirant_exam_attempts")
        .select("id")
        .eq("user_id", user_id)
        .execute()
        .data,
        default=[],
    ) or []


def _upsert_user_scoped_row(supabase: Client, table: str, user_id: str, payload: dict[str, Any]) -> None:
    # Identity-critical: existence check drives insert-vs-update. Do not
    # mask a transient error as "row missing".
    existing = _safe(
        lambda: supabase.table(table).select("user_id").eq("user_id", user_id).limit(1).execute().data,
        default=[],
        treat_error_as_default=False,
    ) or []
    row = {"user_id": user_id, **payload}
    if existing:
        supabase.table(table).update(row).eq("user_id", user_id).execute()
    else:
        supabase.table(table).insert(row).execute()


def _assemble_profile_payload(
    profile: dict[str, Any],
    edu: dict[str, Any],
    prefs: dict[str, Any],
    location: dict[str, Any] | None = None,
    reservations: dict[str, Any] | None = None,
) -> dict[str, Any]:
    location = location or {}
    reservations = reservations or {}
    assembled = {k: v for k, v in profile.items() if k not in {"id"}}
    assembled["date_of_birth"] = assembled.get("date_of_birth") or assembled.get("dob")
    assembled["domicile_state"] = location.get("state") or assembled.get("domicile_state")
    assembled["state"] = assembled.get("domicile_state")
    assembled["category"] = reservations.get("category") or assembled.get("category")
    assembled["sub_category"] = reservations.get("sub_category")
    assembled["pwbd_status"] = (
        reservations.get("pwd_type")
        or reservations.get("disability_code")
        or assembled.get("pwbd_status")
    )
    if reservations.get("disability_code"):
        assembled["disability_code"] = reservations.get("disability_code")
    if reservations.get("is_ex_serviceman") is not None:
        assembled["ex_serviceman"] = reservations.get("is_ex_serviceman")
    if reservations.get("family_income_annual") is not None:
        assembled["family_income_annual"] = reservations.get("family_income_annual")
    if reservations.get("ews_assets") is not None:
        assembled["ews_assets"] = reservations.get("ews_assets")
    if reservations.get("ews_certificate_available") is not None:
        assembled["ews_certificate_available"] = reservations.get("ews_certificate_available")
    if not assembled.get("graduation_year"):
        assembled["graduation_year"] = edu.get("graduation_year")
    assembled["qualification"] = edu.get("degree") or edu.get("level") or assembled.get("qualification")
    # Progressive profile compatibility: expose normalized education row fields.
    assembled["education_level"] = edu.get("level") or assembled.get("education_level")
    assembled["stream"] = edu.get("stream") or assembled.get("stream")
    assembled["qualification_year"] = edu.get("graduation_year") or assembled.get("qualification_year")
    assembled["percentage"] = edu.get("percentage") if edu.get("percentage") is not None else assembled.get("percentage")
    assembled["cgpa"] = edu.get("cgpa") if edu.get("cgpa") is not None else assembled.get("cgpa")
    assembled["goal_exams"] = prefs.get("target_exams") or assembled.get("goal_exams") or []
    if prefs.get("study_hours_per_day") is not None:
        assembled["weekly_hours_goal"] = int(round(float(prefs.get("study_hours_per_day")) * 7))
    assembled["preferred_states"] = prefs.get("preferred_states") or []
    assembled["preferred_sectors"] = prefs.get("preferred_sectors") or []
    if prefs.get("willing_to_relocate") is not None:
        assembled["willing_to_relocate"] = prefs.get("willing_to_relocate")
    if prefs.get("study_mode"):
        assembled["study_mode"] = prefs.get("study_mode")
    assembled["languages_known"] = prefs.get("languages_known") or []
    if prefs.get("preferred_language"):
        assembled["preferred_language"] = prefs.get("preferred_language")
    return assembled


def _read_profile_row(supabase: Client, user_id: str) -> dict[str, Any]:
    """Read-only profile lookup. Returns ``{}`` when the row is absent."""
    rows = (
        supabase.table("profiles")
        .select(_PROFILE_COLS)
        .eq("id", user_id)
        .limit(1)
        .execute()
        .data
        or []
    )
    return rows[0] if rows else {}


def _ensure_profile_row(supabase: Client, user_id: str, email: str | None) -> dict[str, Any]:
    # Identity-critical: do NOT mask the select. A transient error must
    # not be confused with "row missing" — that path would race into a
    # duplicate insert against profiles_pkey.
    rows = (
        supabase.table("profiles")
        .select(_PROFILE_COLS)
        .eq("id", user_id)
        .limit(1)
        .execute()
        .data
        or []
    )
    if rows:
        return rows[0]
    payload = {"id": user_id, "full_name": (email or "").split("@")[0] or "Aspirant"}
    try:
        supabase.table("profiles").upsert(payload, on_conflict="id").execute()
    except Exception as exc:  # noqa: BLE001
        msg = str(exc)
        if "23505" not in msg:
            raise
        logger.warning("profile upsert lost race for user=%s; refetching", user_id)
    rows = (
        supabase.table("profiles")
        .select(_PROFILE_COLS)
        .eq("id", user_id)
        .limit(1)
        .execute()
        .data
        or []
    )
    return rows[0] if rows else {"id": user_id}


@router_profile.get("/me")
async def get_profile(user: dict = Depends(get_current_user)):
    supabase = get_supabase_admin()
    profile = _ensure_profile_row(supabase, user["id"], user.get("email"))
    education = _get_primary_education(supabase, user["id"])
    prefs = _get_preferences(supabase, user["id"])
    location = _get_location(supabase, user["id"])
    reservations = _get_reservations(supabase, user["id"])
    assembled = _assemble_profile_payload(profile, education, prefs, location, reservations)
    return {
        "id": user["id"],
        "email": user.get("email"),
        "name": profile.get("full_name") or user.get("name"),
        "role": user.get("role"),
        "onboarded": bool(profile.get("onboarding_completed")),
        "plan": get_entitlement(user["id"])["tier"],
        "avatar": profile.get("avatar_url"),
        "profile": assembled,
    }


class ConsentIn(BaseModel):
    # Any string up to 32 chars reaches record_consent, which accepts only the
    # server's LEGAL_VERSION (422 consent_version_mismatch otherwise).
    version: str = Field(max_length=32)


@router_profile.post("/consent", dependencies=[Depends(limit_user("profile.write"))])
async def record_profile_consent(body: ConsentIn, user: dict = Depends(get_current_user_required_permanent)):
    """LEGAL-1: record Terms + Privacy consent for a permanent account.

    The client sends the LEGAL_VERSION it showed; the server accepts only its
    own current LEGAL_VERSION and stamps ``consented_at`` with its clock. Anonymous (guest) sessions are refused with 403: consent is
    taken when the account becomes permanent.
    """
    supabase = get_supabase_admin()
    _ensure_profile_row(supabase, user["id"], user.get("email"))
    consent = record_consent(supabase, user["id"], body.version)
    record_event(supabase, user["id"], "consent_accepted")
    return {"consent": consent}


@router_profile.put("/me", dependencies=[Depends(limit_user("profile.write"))])
async def update_profile(body: ProfileUpdate, user: dict = Depends(get_current_user)):
    supabase = get_supabase_admin()
    _ensure_profile_row(supabase, user["id"], user.get("email"))
    patch = {k: v for k, v in body.model_dump(exclude_none=True).items()}
    if "name" in patch and "full_name" not in patch:
        patch["full_name"] = patch.pop("name")
    if "state" in patch and "domicile_state" not in patch:
        patch["domicile_state"] = patch.pop("state")
    if "onboarded" in patch and "onboarding_completed" not in patch:
        patch["onboarding_completed"] = patch.pop("onboarded")
    if "dob" in patch and "date_of_birth" not in patch:
        patch["date_of_birth"] = patch.pop("dob")
    else:
        patch.pop("dob", None)

    identity_patch = {k: v for k, v in patch.items() if k in _PROFILE_IDENTITY_FIELDS}
    if identity_patch:
        identity_patch.pop("dob", None)
        supabase.table("profiles").update(identity_patch).eq("id", user["id"]).execute()

    location_payload = {}
    if patch.get("domicile_state") is not None:
        location_payload["state"] = patch.get("domicile_state")
    if location_payload:
        _upsert_user_scoped_row(supabase, "aspirant_location", user["id"], location_payload)

    reservations_payload = {}
    if patch.get("category") is not None:
        reservations_payload["category"] = patch.get("category")
    if "sub_category" in patch:
        reservations_payload["sub_category"] = patch.get("sub_category") or None
    if patch.get("pwbd_status") is not None:
        pwbd_status = patch.get("pwbd_status")
        is_pwd = bool(pwbd_status and pwbd_status != "none")
        reservations_payload["pwd_type"] = pwbd_status
        reservations_payload["is_pwd"] = is_pwd
        if not is_pwd:
            # Not PwBD: no disability type is kept (migration 324 column).
            reservations_payload["pwbd_disability_type"] = None
    if patch.get("ex_serviceman") is not None:
        reservations_payload["is_ex_serviceman"] = patch.get("ex_serviceman")
    if reservations_payload:
        _upsert_user_scoped_row(supabase, "aspirant_reservations", user["id"], reservations_payload)

    education_payload = {}
    if patch.get("qualification"):
        education_payload["degree"] = patch.get("qualification")
    if patch.get("education_level") is not None:
        education_payload["level"] = str(patch.get("education_level"))
    elif patch.get("qualification") and "level" not in education_payload:
        education_payload["level"] = str(patch.get("qualification"))
    if patch.get("stream") is not None:
        education_payload["stream"] = patch.get("stream")
    if patch.get("qualification_year") is not None:
        education_payload["graduation_year"] = patch.get("qualification_year")
    if patch.get("percentage") is not None:
        education_payload["percentage"] = patch.get("percentage")
    if patch.get("cgpa") is not None:
        education_payload["cgpa"] = patch.get("cgpa")
    # ELIG-1: PUT /me still writes the first education record; its grading
    # system is inferred from the value sent (a typed % wins).
    if patch.get("percentage") is not None:
        education_payload["grading_system"] = "percentage"
    elif patch.get("cgpa") is not None:
        education_payload["grading_system"] = "cgpa"
    if education_payload:
        education_payload["user_id"] = user["id"]
        education_payload.setdefault("is_completed", True)
        existing = _safe(
            lambda: supabase.table("aspirant_education")
            .select("id")
            .eq("user_id", user["id"])
            .order("graduation_year", desc=True)
            .limit(1)
            .execute()
            .data,
            default=[],
        ) or []
        if existing:
            supabase.table("aspirant_education").update(education_payload).eq("id", existing[0]["id"]).execute()
        else:
            supabase.table("aspirant_education").insert(education_payload).execute()

    preferences_payload = {}
    if patch.get("goal_exams") is not None:
        preferences_payload["target_exams"] = patch.get("goal_exams")
    if patch.get("preferred_states") is not None:
        preferences_payload["preferred_states"] = patch.get("preferred_states")
    if patch.get("preferred_sectors") is not None:
        preferences_payload["preferred_sectors"] = patch.get("preferred_sectors")
    if patch.get("willing_to_relocate") is not None:
        preferences_payload["willing_to_relocate"] = patch.get("willing_to_relocate")
    if patch.get("study_mode") is not None:
        preferences_payload["study_mode"] = patch.get("study_mode")
    if patch.get("study_hours_per_day") is not None:
        preferences_payload["study_hours_per_day"] = patch.get("study_hours_per_day")
    elif patch.get("weekly_hours_goal") is not None:
        preferences_payload["study_hours_per_day"] = round(float(patch.get("weekly_hours_goal")) / 7.0, 2)
    if preferences_payload:
        preferences_payload["user_id"] = user["id"]
        supabase.table("aspirant_preferences").upsert(preferences_payload, on_conflict="user_id").execute()
    changed_reasons: list[str] = []
    if any(k in patch for k in {"date_of_birth", "category", "sub_category", "pwbd_status", "domicile_state", "nationality", "ex_serviceman", "service_years", "govt_employee"}):
        changed_reasons.append("profile.identity_updated")
    if education_payload:
        changed_reasons.append("profile.education_updated")
    if preferences_payload:
        changed_reasons.append("profile.preferences_updated")
    if changed_reasons:
        enqueue_eligibility_recompute(supabase, user["id"], changed_reasons[-1], metadata={"reasons": changed_reasons})
    return await get_profile(user)


@router_profile.get("/completion")
async def profile_completion(user: dict = Depends(get_current_user)):
    supabase = get_supabase_admin()
    # /completion is read-only — no bootstrap insert here. When the profile
    # row is missing we return a zeroed payload; the bootstrap lives on the
    # /me handler and the first-auth onboarding path.
    #
    # Sequence the identity read before fanning out optional reads to keep
    # the supabase-py sync client from racing eight concurrent requests
    # over a shared httpx connection (we were seeing "Server disconnected"
    # warnings ahead of the 500 when gather drove all eight in parallel).
    uid = user["id"]
    profile = await asyncio.to_thread(_read_profile_row, supabase, uid)
    (
        education,
        prefs,
        location,
        reservations,
        certs,
        exp,
        attempts,
    ) = await asyncio.gather(
        asyncio.to_thread(_get_primary_education, supabase, uid),
        asyncio.to_thread(_get_preferences, supabase, uid),
        asyncio.to_thread(_get_location, supabase, uid),
        asyncio.to_thread(_get_reservations, supabase, uid),
        asyncio.to_thread(_count_certifications, supabase, uid),
        asyncio.to_thread(_count_experience, supabase, uid),
        asyncio.to_thread(_count_exam_attempts, supabase, uid),
    )
    checks = {
        "identity_profile": {
            "fields": ["full_name", "phone", "date_of_birth", "category", "domicile_state"],
            "why_it_matters": "Identity and reservation context drives deterministic eligibility checks.",
            "next_action": "Add your personal and reservation basics.",
        },
        "education_profile": {
            "fields": ["qualification", "qualification_year"],
            "why_it_matters": "Education criteria is required for most post-level matching.",
            "next_action": "Add your highest completed qualification details.",
        },
        "preferences_profile": {
            "fields": ["goal_exams", "preferred_states"],
            "why_it_matters": "Preferences improve ranking and relevance of recommendations.",
            "next_action": "Select target exams and preferred states.",
        },
        "study_profile": {
            "fields": ["weekly_hours_goal"],
            "why_it_matters": "Study rhythm powers planning and backlog risk signals.",
            "next_action": "Set study rhythm and target outcome.",
        },
        "application_profile": {
            "fields": ["nationality", "govt_employee"],
            "why_it_matters": "Application-readiness fields reduce submission friction.",
            "next_action": "Complete application-readiness metadata.",
        },
    }
    assembled = _assemble_profile_payload(profile, education, prefs, location, reservations)
    out = {}
    for k, meta in checks.items():
        fields = meta["fields"]
        missing = [f for f in fields if assembled.get(f) in (None, "")]
        out[k] = {
            "missing_fields": missing,
            "completion_pct": int(round(((len(fields) - len(missing)) / len(fields)) * 100)),
            "why_it_matters": meta["why_it_matters"],
            "next_action": meta["next_action"],
        }
    if (assembled.get("category") or "").lower() == "ews":
        missing_ews = []
        if reservations.get("family_income_annual") is None:
            missing_ews.append("family_income_annual")
        if reservations.get("ews_certificate_available") is None:
            missing_ews.append("ews_certificate_available")
        out["ews_profile"] = {
            "missing_fields": missing_ews,
            "completion_pct": 100 if not missing_ews else 0,
            "why_it_matters": "EWS details help distinguish declared category from verifiable EWS eligibility.",
            "next_action": "Complete EWS details." if missing_ews else "EWS details complete.",
            "warning": "EWS details incomplete" if missing_ews else None,
        }
    # Backward compatibility for next-actions engine.
    out["eligibility_profile"] = out["identity_profile"]
    out["certification_profile"] = {
        "completion_pct": 100 if certs else 0,
        "missing_fields": [] if certs else ["certification_name"],
        "why_it_matters": "Some recruitments require or prioritize certifications.",
        "next_action": "Add at least one active certification if applicable.",
    }
    out["experience_profile"] = {
        "completion_pct": 100 if exp else 0,
        "missing_fields": [] if exp else ["organization", "role"],
        "why_it_matters": "Experience can unlock role-specific eligibility filters.",
        "next_action": "Add a work experience row if you have relevant experience.",
    }
    out["attempts_profile"] = {
        "completion_pct": 100 if attempts else 0,
        "missing_fields": [] if attempts else ["exam_id", "attempts_used"],
        "why_it_matters": "Attempts help the engine enforce attempt-limit criteria.",
        "next_action": "Add exam attempts where limits are applicable.",
    }
    return out


@router_profile.get("/certifications")
async def list_certifications(user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    rows = _safe(lambda: sb.table("aspirant_certifications").select("*").eq("user_id", user["id"]).order("year_completed", desc=True).execute().data, default=[]) or []
    return {"items": rows}


@router_profile.post("/certifications", dependencies=[Depends(limit_user("profile.write"))])
async def create_certification(body: CertificationIn, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    payload = {**body.model_dump(), "user_id": user["id"]}
    row = sb.table("aspirant_certifications").insert(payload).execute().data
    enqueue_eligibility_recompute(sb, user["id"], "profile.certification_created")
    return {"item": (row or [payload])[0]}


@router_profile.put("/certifications/{cid}", dependencies=[Depends(limit_user("profile.write"))])
async def update_certification(cid: str, body: CertificationIn, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    existing = _safe(lambda: sb.table("aspirant_certifications").select("id").eq("id", cid).eq("user_id", user["id"]).limit(1).execute().data, default=[]) or []
    if not existing:
        raise HTTPException(status_code=404, detail="Certification not found")
    row = sb.table("aspirant_certifications").update(body.model_dump()).eq("id", cid).eq("user_id", user["id"]).execute().data
    enqueue_eligibility_recompute(sb, user["id"], "profile.certification_updated")
    return {"item": (row or [{}])[0]}


@router_profile.delete("/certifications/{cid}", dependencies=[Depends(limit_user("profile.write"))])
async def delete_certification(cid: str, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    existing = _safe(lambda: sb.table("aspirant_certifications").select("id").eq("id", cid).eq("user_id", user["id"]).limit(1).execute().data, default=[]) or []
    if not existing:
        raise HTTPException(status_code=404, detail="Certification not found")
    sb.table("aspirant_certifications").update({"is_active": False}).eq("id", cid).eq("user_id", user["id"]).execute()
    enqueue_eligibility_recompute(sb, user["id"], "profile.certification_removed")
    return {"ok": True}


def _validate_date_order(start_date: str | None, end_date: str | None):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(status_code=422, detail="end_date must be on/after start_date")


@router_profile.get("/experience")
async def list_experience(user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    rows = _safe(lambda: sb.table("aspirant_experience").select("*").eq("user_id", user["id"]).order("start_date", desc=True).execute().data, default=[]) or []
    return {"items": rows}


@router_profile.post("/experience", dependencies=[Depends(limit_user("profile.write"))])
async def create_experience(body: ExperienceIn, user: dict = Depends(get_current_user)):
    _validate_date_order(body.start_date, body.end_date)
    sb = get_supabase_admin()
    payload = {**body.model_dump(), "user_id": user["id"]}
    row = sb.table("aspirant_experience").insert(payload).execute().data
    enqueue_eligibility_recompute(sb, user["id"], "profile.experience_created")
    return {"item": (row or [payload])[0]}


@router_profile.put("/experience/{eid}", dependencies=[Depends(limit_user("profile.write"))])
async def update_experience(eid: str, body: ExperienceIn, user: dict = Depends(get_current_user)):
    _validate_date_order(body.start_date, body.end_date)
    sb = get_supabase_admin()
    existing = _safe(lambda: sb.table("aspirant_experience").select("id").eq("id", eid).eq("user_id", user["id"]).limit(1).execute().data, default=[]) or []
    if not existing:
        raise HTTPException(status_code=404, detail="Experience not found")
    row = sb.table("aspirant_experience").update(body.model_dump()).eq("id", eid).eq("user_id", user["id"]).execute().data
    enqueue_eligibility_recompute(sb, user["id"], "profile.experience_updated")
    return {"item": (row or [{}])[0]}


@router_profile.delete("/experience/{eid}", dependencies=[Depends(limit_user("profile.write"))])
async def delete_experience(eid: str, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    existing = _safe(lambda: sb.table("aspirant_experience").select("id").eq("id", eid).eq("user_id", user["id"]).limit(1).execute().data, default=[]) or []
    if not existing:
        raise HTTPException(status_code=404, detail="Experience not found")
    sb.table("aspirant_experience").delete().eq("id", eid).eq("user_id", user["id"]).execute()
    enqueue_eligibility_recompute(sb, user["id"], "profile.experience_removed")
    return {"ok": True}


_EDUCATION_COLUMNS = (
    "id, level, degree, stream, institution, university, university_name, graduation_year, "
    "grading_system, marks_obtained, marks_max, cgpa, cgpa_basis, cgpa_formula_id, percentage, "
    "result_status, result_expected_date, result_declared_date, is_completed, subjects, duration_years"
)


def _check_formula(sb: Client, formula_id: Any) -> None:
    if formula_id is None:
        return
    rows = _safe(
        lambda: sb.table("cgpa_conversion_formulas").select("id")
        .eq("id", str(formula_id)).eq("reviewer_status", "verified").limit(1).execute().data,
        default=[],
    ) or []
    if not rows:
        raise HTTPException(status_code=422, detail="cgpa_formula_id must name a verified university formula")


@router_profile.get("/education")
async def list_education(user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    rows = _safe(
        lambda: sb.table("aspirant_education").select(_EDUCATION_COLUMNS)
        .eq("user_id", user["id"]).order("graduation_year", desc=True).execute().data,
        default=[],
    ) or []
    return {"items": rows}


@router_profile.post("/education", dependencies=[Depends(limit_user("profile.write"))])
async def create_education(body: EducationIn, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    _check_formula(sb, body.cgpa_formula_id)
    payload = {**body.to_row(), "user_id": user["id"]}
    row = sb.table("aspirant_education").insert(payload).execute().data
    enqueue_eligibility_recompute(sb, user["id"], "profile.education_created")
    return {"item": (row or [payload])[0]}


@router_profile.put("/education/{edu_id}", dependencies=[Depends(limit_user("profile.write"))])
async def update_education(edu_id: str, body: EducationIn, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    existing = _safe(lambda: sb.table("aspirant_education").select("id").eq("id", edu_id).eq("user_id", user["id"]).limit(1).execute().data, default=[]) or []
    if not existing:
        raise HTTPException(status_code=404, detail="Education record not found")
    _check_formula(sb, body.cgpa_formula_id)
    row = sb.table("aspirant_education").update(body.to_row()).eq("id", edu_id).eq("user_id", user["id"]).execute().data
    enqueue_eligibility_recompute(sb, user["id"], "profile.education_updated")
    return {"item": (row or [{}])[0]}


@router_profile.delete("/education/{edu_id}", dependencies=[Depends(limit_user("profile.write"))])
async def delete_education(edu_id: str, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    existing = _safe(lambda: sb.table("aspirant_education").select("id").eq("id", edu_id).eq("user_id", user["id"]).limit(1).execute().data, default=[]) or []
    if not existing:
        raise HTTPException(status_code=404, detail="Education record not found")
    sb.table("aspirant_education").delete().eq("id", edu_id).eq("user_id", user["id"]).execute()
    enqueue_eligibility_recompute(sb, user["id"], "profile.education_removed")
    return {"ok": True}


# ── ELIG-SCHEMA-2 L6: the profile facts the new rule types read ─────────────
# Validation mirrors migration 322's CHECKs. Aspirant data is written only
# here, on the service role (SEC-FIX-1); aspirant_physical and
# aspirant_languages have no client access, so the GET routes are the only read.

_Marital = Literal[MARITAL_STATUSES]  # type: ignore[valid-type]
_NationalityStatus = Literal[NATIONALITY_STATUSES]  # type: ignore[valid-type]
_ReleaseMode = Literal[ESM_RELEASE_MODES]  # type: ignore[valid-type]
_Language = Literal[LANGUAGES]  # type: ignore[valid-type]
_LanguageLevel = Literal[LANGUAGE_LEVELS]  # type: ignore[valid-type]


class EligibilityDetailsIn(BaseModel):
    """Only the fields sent are written; ``null`` clears one."""

    model_config = ConfigDict(extra="forbid")

    marital_status: _Marital | None = None
    nationality_status: _NationalityStatus | None = None
    esm_service_years: float | None = Field(default=None, ge=0, le=60)
    esm_release_mode: _ReleaseMode | None = None
    pwd_type: str | None = Field(default=None, max_length=40)

    @field_validator("pwd_type")
    @classmethod
    def _pwd_code(cls, v: str | None) -> str | None:
        from app.exam_eligibility.schema2 import pwbd_code

        if v is None:
            return None
        code = pwbd_code(v)
        if code is None:
            raise ValueError("pwd_type must be an RPwD Act category (a–e) or sub-code "
                             "(B, LV, D, HH, OA, OL, OAL, BL, CP, LC, DW, AAV, ASD(M), SLD, MI, MD)")
        return code

    # ELIG-UI-AUDIT L1. Domicile is an ISO 3166-2:IN code (D19); the state
    # reservation category is stored in aspirant_reservations.sub_category
    # (D20, migration 322's column comment).
    domicile_state: str | None = Field(default=None, max_length=60)
    state_category: str | None = Field(default=None, pattern=CATEGORY_CODE_PATTERN)

    @field_validator("domicile_state")
    @classmethod
    def _state(cls, v: str | None) -> str | None:
        if v is None:
            return None
        code = _state_code(v)
        if code is None:
            raise ValueError("domicile_state must be an Indian state or union territory code")
        return code

    @field_validator("state_category")
    @classmethod
    def _state_cat(cls, v: str | None) -> str | None:
        if v in _CENTRAL_SUB_CATEGORIES:
            raise ValueError("state_category must be a state reservation category, not an OBC sub-category")
        return v


#: The central OBC sub-category values (aspirant_reservations.sub_category,
#: PUT /me); never a state reservation category.
_CENTRAL_SUB_CATEGORIES = ("ncl", "creamy_layer")
_DETAIL_PROFILE_FIELDS = ("marital_status", "nationality_status")
#: API field → aspirant_reservations column. Migration 324 gave the D20 state
#: category and the D23 disability type their own columns, so sub_category and
#: pwd_type keep their PUT /me meanings (OBC sub-category, PwBD status).
_DETAIL_RESERVATION_COLUMNS = {
    "esm_service_years": "esm_service_years", "esm_release_mode": "esm_release_mode",
    "pwd_type": "pwbd_disability_type", "state_category": "state_category",
}


def _state_code(value: Any) -> str | None:
    """ISO code from a code, a name, or the legacy snake_case name the old
    profile select stored ("uttar_pradesh")."""
    from app.exam_eligibility.schema2 import state_code

    return state_code(str(value).replace("_", " ")) if value is not None else None


@router_profile.get("/eligibility-details")
async def get_eligibility_details(user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    prof = _safe(lambda: sb.table("profiles").select("marital_status, nationality_status, domicile_state")
                 .eq("id", user["id"]).limit(1).execute().data, default=[]) or [{}]
    res = _safe(lambda: sb.table("aspirant_reservations").select(", ".join(_DETAIL_RESERVATION_COLUMNS.values()))
                .eq("user_id", user["id"]).limit(1).execute().data, default=[]) or [{}]
    loc = _safe(lambda: sb.table("aspirant_location").select("state").eq("user_id", user["id"])
                .limit(1).execute().data, default=[]) or [{}]
    item = {**{k: prof[0].get(k) for k in _DETAIL_PROFILE_FIELDS},
            **{k: res[0].get(col) for k, col in _DETAIL_RESERVATION_COLUMNS.items()}}
    item["domicile_state"] = _state_code(loc[0].get("state") or prof[0].get("domicile_state"))
    return {"item": item}


@router_profile.put("/eligibility-details", dependencies=[Depends(limit_user("profile.write"))])
async def update_eligibility_details(body: EligibilityDetailsIn, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    data = body.model_dump(mode="json")
    sent = body.model_fields_set
    prof = {k: data[k] for k in _DETAIL_PROFILE_FIELDS if k in sent}
    res = {col: data[k] for k, col in _DETAIL_RESERVATION_COLUMNS.items() if k in sent}
    if "domicile_state" in sent:
        prof["domicile_state"] = data["domicile_state"]
    if res:
        # aspirant_reservations.category is NOT NULL: a first row takes the
        # profile's category; with none recorded there is nothing to attach to.
        has_row = _safe(lambda: sb.table("aspirant_reservations").select("user_id").eq("user_id", user["id"])
                        .limit(1).execute().data, default=[], treat_error_as_default=False) or []
        if not has_row:
            cat = (_safe(lambda: sb.table("profiles").select("category").eq("id", user["id"]).limit(1)
                         .execute().data, default=[]) or [{}])[0].get("category")
            if not cat:
                raise HTTPException(status_code=422, detail={
                    "error": "category_required",
                    "message": "Save your category before ex-servicemen or PwBD details."})
            res = {"category": cat, **res}
    if prof:
        _ensure_profile_row(sb, user["id"], user.get("email"))
        sb.table("profiles").update(prof).eq("id", user["id"]).execute()
    if "domicile_state" in prof:
        # D19 reads aspirant_location.state first: keep both in step.
        _upsert_user_scoped_row(sb, "aspirant_location", user["id"], {"state": prof["domicile_state"]})
    if res:
        _upsert_user_scoped_row(sb, "aspirant_reservations", user["id"], res)
    if prof or res:
        enqueue_eligibility_recompute(sb, user["id"], "profile.eligibility_details_updated")
    return {"item": {**prof, **{k: data[k] for k in _DETAIL_RESERVATION_COLUMNS if k in sent}}}


# ── ELIG-UI-AUDIT U2: the controlled lists the profile forms offer ──────────
# Values come from app.eligibility.experience (the lists migration 322's
# CHECKs and the schema-2 evaluator use); the client keeps no copy.

_MARITAL_LABEL = {"unmarried": "Unmarried", "married": "Married", "widowed": "Widowed",
                  "divorced": "Divorced", "separated": "Judicially separated"}
_NATIONALITY_LABEL = {
    "indian_citizen": "Citizen of India", "nepal": "Subject of Nepal", "bhutan": "Subject of Bhutan",
    "tibetan_refugee_pre_1962": "Tibetan refugee who came to India before 1 January 1962",
    "pio_migrated": "Person of Indian origin who migrated to settle in India",
}
_RELEASE_LABEL = {"completed_term": "Completed the term of engagement", "own_request": "Released at own request",
                  "medical": "Released on medical grounds", "invalidment": "Invalided out",
                  "other": "Other"}
_PWBD_LABEL = {
    "a": "Blindness and low vision", "b": "Deaf and hard of hearing", "c": "Locomotor disability",
    "d": "Autism, intellectual disability, specific learning disability and mental illness",
    "e": "Multiple disabilities",
    "B": "Blindness", "LV": "Low vision", "D": "Deaf", "HH": "Hard of hearing", "OA": "One arm",
    "OL": "One leg", "OAL": "One arm and one leg", "BL": "Both legs", "CP": "Cerebral palsy",
    "LC": "Leprosy cured", "DW": "Dwarfism", "AAV": "Acid attack victim",
    "ASD(M)": "Autism spectrum disorder (mild)", "SLD": "Specific learning disability",
    "MI": "Mental illness", "MD": "Multiple disabilities",
}
_LEVEL_LABEL = {"class_10": "Class 10", "class_12": "Class 12", "graduation": "Graduation"}


def _titled(value: str) -> str:
    return value.replace("_", " ").capitalize()


def _state_schemes(sb: Any) -> dict[str, list[dict[str, str]]]:
    """State code → the categories of its scheme, from VERIFIED category_scheme
    rules only (U5: the state category is asked only where it matters)."""
    from app.exam_eligibility.schema2 import category_label

    rows = _safe(lambda: sb.table("exam_cycle_stream_eligibility").select("value_json")
                 .eq("rule_type", "category_scheme").eq("reviewer_status", "verified")
                 .limit(500).execute().data, default=[]) or []
    out: dict[str, list[str]] = {}
    for row in rows:
        v = row.get("value_json") if isinstance(row.get("value_json"), dict) else {}
        state = v.get("state_code")
        if v.get("scheme") != "state" or state not in STATE_NAMES:
            continue
        cats = out.setdefault(state, [])
        cats.extend(c for c in v.get("categories") or [] if isinstance(c, str) and c not in cats)
    return {s: [{"value": c, "label": category_label(c)} for c in cats] for s, cats in sorted(out.items())}


@router_profile.get("/eligibility-options")
async def get_eligibility_options(user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    return {
        "marital_statuses": [{"value": v, "label": _MARITAL_LABEL[v]} for v in MARITAL_STATUSES],
        "nationality_statuses": [{"value": v, "label": _NATIONALITY_LABEL[v]} for v in NATIONALITY_STATUSES],
        "esm_release_modes": [{"value": v, "label": _RELEASE_LABEL[v]} for v in ESM_RELEASE_MODES],
        "pwbd_types": [{"value": v, "label": _PWBD_LABEL[v], "category": PWBD_CATEGORY_OF.get(v, v)}
                       for v in PWBD_CODES],
        "states": [{"value": code, "label": name} for code, name in sorted(STATE_NAMES.items(), key=lambda x: x[1])],
        "subjects": [{"value": v, "label": _titled(v)} for v in SUBJECTS],
        "languages": [{"value": v, "label": _titled(v)} for v in LANGUAGES],
        "language_levels": [{"value": v, "label": _LEVEL_LABEL[v]} for v in LANGUAGE_LEVELS],
        "state_schemes": _state_schemes(sb),
    }


class SubjectsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subjects: list[_Subject] = Field(max_length=12)
    duration_years: float | None = Field(default=None, gt=0, le=10)


@router_profile.put("/education/{edu_id}/subjects", dependencies=[Depends(limit_user("profile.write"))])
async def update_education_subjects(edu_id: str, body: SubjectsIn, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    existing = _safe(lambda: sb.table("aspirant_education").select("id").eq("id", edu_id)
                     .eq("user_id", user["id"]).limit(1).execute().data, default=[]) or []
    if not existing:
        raise HTTPException(status_code=404, detail="Education record not found")
    patch: dict[str, Any] = {"subjects": sorted(set(body.subjects))}
    if "duration_years" in body.model_fields_set:
        patch["duration_years"] = body.duration_years
    row = sb.table("aspirant_education").update(patch).eq("id", edu_id).eq("user_id", user["id"]).execute().data
    enqueue_eligibility_recompute(sb, user["id"], "profile.education_subjects_updated")
    return {"item": (row or [{}])[0]}


class PhysicalIn(BaseModel):
    """D18. Body measurements only; nothing else about health is stored."""

    model_config = ConfigDict(extra="forbid")

    height_cm: float | None = Field(default=None, gt=0, le=250)
    chest_cm: float | None = Field(default=None, gt=0, le=200)
    chest_expanded_cm: float | None = Field(default=None, gt=0, le=220)
    weight_kg: float | None = Field(default=None, gt=0, le=300)

    @model_validator(mode="after")
    def _chest(self) -> "PhysicalIn":
        if (self.chest_cm is not None and self.chest_expanded_cm is not None
                and self.chest_expanded_cm < self.chest_cm):
            raise ValueError("chest_expanded_cm cannot be less than chest_cm")
        return self


_PHYSICAL_COLUMNS = "height_cm, chest_cm, chest_expanded_cm, weight_kg, updated_at"


@router_profile.get("/physical")
async def get_physical(user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    rows = _safe(lambda: sb.table("aspirant_physical").select(_PHYSICAL_COLUMNS)
                 .eq("user_id", user["id"]).limit(1).execute().data, default=[]) or []
    return {"item": rows[0] if rows else None}


@router_profile.put("/physical", dependencies=[Depends(limit_user("profile.write"))])
async def update_physical(body: PhysicalIn, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    payload = {**body.model_dump(), "updated_at": datetime.now(timezone.utc).isoformat()}
    _upsert_user_scoped_row(sb, "aspirant_physical", user["id"], payload)
    enqueue_eligibility_recompute(sb, user["id"], "profile.physical_updated")
    return {"item": payload}


class LanguageIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: _Language
    can_read: bool | None = None
    can_write: bool | None = None
    can_speak: bool | None = None
    studied_at_level: _LanguageLevel | None = None


class LanguagesIn(BaseModel):
    """D21. The full list: languages left out are removed."""

    model_config = ConfigDict(extra="forbid")

    items: list[LanguageIn] = Field(max_length=23)

    @model_validator(mode="after")
    def _unique(self) -> "LanguagesIn":
        names = [i.language for i in self.items]
        if len(names) != len(set(names)):
            raise ValueError("each language may appear once")
        return self


_LANGUAGE_COLUMNS = "language, can_read, can_write, can_speak, studied_at_level"


@router_profile.get("/languages")
async def list_languages(user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    rows = _safe(lambda: sb.table("aspirant_languages").select(_LANGUAGE_COLUMNS)
                 .eq("user_id", user["id"]).order("language").execute().data, default=[]) or []
    return {"items": rows}


@router_profile.put("/languages", dependencies=[Depends(limit_user("profile.write"))])
async def replace_languages(body: LanguagesIn, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    now = datetime.now(timezone.utc).isoformat()
    rows = [{**i.model_dump(), "user_id": user["id"], "updated_at": now} for i in body.items]
    keep = [r["language"] for r in rows]
    if rows:
        sb.table("aspirant_languages").upsert(rows, on_conflict="user_id,language").execute()
    stale = _safe(lambda: sb.table("aspirant_languages").select("language")
                  .eq("user_id", user["id"]).execute().data, default=[]) or []
    gone = [r["language"] for r in stale if r.get("language") not in keep]
    if gone:
        sb.table("aspirant_languages").delete().eq("user_id", user["id"]).in_("language", gone).execute()
    enqueue_eligibility_recompute(sb, user["id"], "profile.languages_updated")
    return {"items": [{k: r[k] for k in ("language", "can_read", "can_write", "can_speak", "studied_at_level")}
                      for r in rows]}


@router_profile.get("/cgpa-formulas")
async def list_cgpa_formulas(
    university: str | None = Query(default=None, max_length=200),
    user: dict = Depends(get_current_user),
):
    """Verified university CGPA formulas only (ELIG-1, D2)."""
    sb = get_supabase_admin()

    def _q():
        q = (
            sb.table("cgpa_conversion_formulas")
            .select("id, university_name, applies_to, scale_max, multiplier, offset, source_url, "
                    "source_page_start, source_page_end, verified_at")
            .eq("reviewer_status", "verified")
        )
        if university:
            q = q.ilike("university_name", f"%{university.strip()}%")
        return q.order("university_name").limit(50).execute().data

    return {"items": _safe(_q, default=[]) or []}


@router_profile.get("/exam-attempts")
async def list_exam_attempts(user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    rows = _safe(lambda: sb.table("aspirant_exam_attempts").select("*").eq("user_id", user["id"]).order("attempts_used", desc=True).execute().data, default=[]) or []
    return {"items": rows}


def _resolve_exam_ref_id(supabase: Client, raw: Any) -> str | None:
    """Resolve an inbound exam identifier (slug or uuid) to ``exams.id``.

    The Profile UI used to write whatever free-form text the user typed
    into the legacy ``aspirant_exam_attempts.exam_id`` column. The
    eligibility engine matches on ``exam_ref_id`` (uuid FK to
    ``exams.id``), so unresolved text never participated and DB inserts
    that looked like UUIDs but weren't crashed with 500s. Resolve up
    front: accept either a UUID we can confirm in ``exams`` or a slug
    we can look up, otherwise return ``None`` so the caller can 422.
    """
    if not isinstance(raw, str):
        return None
    candidate = raw.strip()
    if not candidate:
        return None
    try:
        UUID(candidate)
    except (ValueError, AttributeError, TypeError):
        rows = _safe(
            lambda: supabase.table("exams").select("id").eq("slug", candidate).limit(1).execute().data,
            default=[],
        ) or []
        return rows[0]["id"] if rows else None
    rows = _safe(
        lambda: supabase.table("exams").select("id").eq("id", candidate).limit(1).execute().data,
        default=[],
    ) or []
    return rows[0]["id"] if rows else None


@router_profile.post("/exam-attempts", dependencies=[Depends(limit_user("profile.write"))])
async def create_exam_attempt(body: ExamAttemptIn, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    exam_ref_id = _resolve_exam_ref_id(sb, body.exam_id)
    if not exam_ref_id:
        raise HTTPException(status_code=422, detail=f"Unknown exam: {body.exam_id!r}")
    payload = {
        "user_id": user["id"],
        "exam_ref_id": exam_ref_id,
        "attempts_used": body.attempts_used,
    }
    row = sb.table("aspirant_exam_attempts").insert(payload).execute().data
    enqueue_eligibility_recompute(sb, user["id"], "profile.attempt_created")
    return {"item": (row or [payload])[0]}


@router_profile.put("/exam-attempts/{aid}", dependencies=[Depends(limit_user("profile.write"))])
async def update_exam_attempt(aid: str, body: ExamAttemptIn, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    existing = _safe(lambda: sb.table("aspirant_exam_attempts").select("id").eq("id", aid).eq("user_id", user["id"]).limit(1).execute().data, default=[]) or []
    if not existing:
        raise HTTPException(status_code=404, detail="Exam attempt not found")
    exam_ref_id = _resolve_exam_ref_id(sb, body.exam_id)
    if not exam_ref_id:
        raise HTTPException(status_code=422, detail=f"Unknown exam: {body.exam_id!r}")
    update_payload = {"exam_ref_id": exam_ref_id, "attempts_used": body.attempts_used}
    row = sb.table("aspirant_exam_attempts").update(update_payload).eq("id", aid).eq("user_id", user["id"]).execute().data
    enqueue_eligibility_recompute(sb, user["id"], "profile.attempt_updated")
    return {"item": (row or [{}])[0]}


@router_profile.delete("/exam-attempts/{aid}", dependencies=[Depends(limit_user("profile.write"))])
async def delete_exam_attempt(aid: str, user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    existing = _safe(lambda: sb.table("aspirant_exam_attempts").select("id").eq("id", aid).eq("user_id", user["id"]).limit(1).execute().data, default=[]) or []
    if not existing:
        raise HTTPException(status_code=404, detail="Exam attempt not found")
    sb.table("aspirant_exam_attempts").delete().eq("id", aid).eq("user_id", user["id"]).execute()
    enqueue_eligibility_recompute(sb, user["id"], "profile.attempt_removed")
    return {"ok": True}


@router_profile.post("/recompute-eligibility", dependencies=[Depends(limit_user("eligibility.recompute"))])
async def enqueue_recompute(user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    row = enqueue_eligibility_recompute(sb, user["id"], "manual.profile_recompute")
    return {"item": row, "status": row.get("status", "pending")}


@router_profile.get("/eligibility-input/me")
async def eligibility_input_me(user: dict = Depends(get_current_user)):
    sb = get_supabase_admin()
    return build_user_eligibility_profile(sb, user["id"]).model_dump()


# ════════════════════════════════════════════════════════════════════════════
#  TRACKER (user_recruitment_applications)
# ════════════════════════════════════════════════════════════════════════════

router_tracker = APIRouter(prefix="/tracker", tags=["tracker"])


class TrackerCreate(BaseModel):
    recruitment_id: str | None = None
    recruitment_slug: str | None = None
    stage: str = "saved"  # → maps to application_status enum
    note: str | None = None


class ApplicationUpsert(BaseModel):
    status: str | None = None
    application_number: str | None = None
    fee_paid: bool | None = None
    fee_amount: float | None = Field(default=None, ge=0)
    documents_pending: list[str] | None = None
    notes: str | None = None
    submitted_at: str | None = None
    clicked_apply_at: str | None = None

    @field_validator("status")
    @classmethod
    def validate_status(cls, v):
        if v is None:
            return v
        allowed = {"not_started", "opened", "in_progress", "submitted", "skipped", "not_applicable"}
        if v not in allowed:
            raise ValueError("Invalid status")
        return v


_STAGE_TO_STATUS: dict[str, str] = {
    # UI stage label  →  application_status enum (migration 031).
    "saved": "not_started",
    "interested": "not_started",
    "opened": "opened",
    "started": "in_progress",
    "in_progress": "in_progress",
    "applied": "submitted",
    "submitted": "submitted",
    "skipped": "skipped",
    "not_applicable": "not_applicable",
}


_STATUS_TO_STAGE = {
    "not_started": "saved",
    "opened": "opened",
    "in_progress": "started",
    "submitted": "applied",
    "skipped": "skipped",
    "not_applicable": "not_applicable",
}


def _shape_tracker(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row.get("id"),
        "recruitment_id": row.get("recruitment_id"),
        "stage": _STATUS_TO_STAGE.get(row.get("status") or "", row.get("status") or "saved"),
        "fee_paid": row.get("fee_paid"),
        "application_number": row.get("application_number"),
        "note": row.get("notes"),
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
        "submitted_at": row.get("submitted_at"),
    }


@router_tracker.get("")
async def list_tracker(user: dict = Depends(get_current_user)):
    supabase = get_supabase_admin()
    rows = _safe(
        lambda: supabase.table("user_recruitment_applications")
        .select("*")
        .eq("user_id", user["id"])
        .order("created_at", desc=True)
        .execute()
        .data,
        default=[],
    ) or []
    return {"items": [_shape_tracker(r) for r in rows]}


@router_tracker.post("", dependencies=[Depends(limit_user("learner.write"))])
async def add_tracker(body: TrackerCreate, user: dict = Depends(get_current_user)):
    supabase = get_supabase_admin()
    rec_id = body.recruitment_id or (
        _resolve_rec_id(supabase, body.recruitment_slug) if body.recruitment_slug else None
    )
    if not rec_id:
        raise HTTPException(status_code=400, detail="recruitment_id or recruitment_slug required")
    payload = {
        "user_id": user["id"],
        "recruitment_id": rec_id,
        "status": _STAGE_TO_STATUS.get(body.stage, "not_started"),
        "notes": body.note,
    }
    inserted = (
        supabase.table("user_recruitment_applications").insert(payload).execute().data or []
    )
    return _shape_tracker(inserted[0]) if inserted else payload


@router_tracker.put("/{item_id}", dependencies=[Depends(limit_user("learner.write"))])
async def update_tracker(
    item_id: str, body: TrackerCreate, user: dict = Depends(get_current_user)
):
    supabase = get_supabase_admin()
    patch: dict[str, Any] = {"updated_at": _now_iso()}
    if body.stage:
        patch["status"] = _STAGE_TO_STATUS.get(body.stage, "not_started")
    if body.note is not None:
        patch["notes"] = body.note
    res = (
        supabase.table("user_recruitment_applications")
        .update(patch)
        .eq("id", item_id)
        .eq("user_id", user["id"])
        .execute()
        .data
        or []
    )
    if not res:
        raise HTTPException(status_code=404, detail="Tracker item not found")
    return _shape_tracker(res[0])


@router_tracker.delete("/{item_id}", dependencies=[Depends(limit_user("learner.write"))])
async def delete_tracker(item_id: str, user: dict = Depends(get_current_user)):
    supabase = get_supabase_admin()
    supabase.table("user_recruitment_applications").delete().eq("id", item_id).eq(
        "user_id", user["id"]
    ).execute()
    return {"ok": True}


router_applications = APIRouter(prefix="/applications", tags=["applications"])


@router_applications.get("/me")
async def my_applications(user: dict = Depends(get_current_user)):
    supabase = get_supabase_admin()
    rows = _safe(
        lambda: supabase.table("user_recruitment_applications")
        .select("id,recruitment_id,status,application_number,fee_paid,fee_amount,documents_pending,notes,submitted_at,clicked_apply_at,updated_at,recruitment:recruitments(id,slug,name,apply_end_date,official_notification_url,organizations(id,name,type,state))")
        .eq("user_id", user["id"])
        .order("updated_at", desc=True)
        .execute()
        .data,
        default=[],
    ) or []
    items = []
    for row in rows:
        rec = row.get("recruitment") or {}
        org = rec.get("organizations") or {}
        if isinstance(org, list):
            org = org[0] if org else {}
        rec["organization"] = org.get("name")
        rec["organization_code"] = (org.get("name") or "").split()[0][:6].upper() if org.get("name") else None
        rec["notification_url"] = rec.get("official_notification_url")
        row["recruitment"] = rec
        items.append(row)
    return {"items": items}


@router_applications.put("/{recruitment_id}", dependencies=[Depends(limit_user("learner.write"))])
async def upsert_application(recruitment_id: str, body: ApplicationUpsert, user: dict = Depends(get_current_user)):
    supabase = get_supabase_admin()
    payload = {k: v for k, v in body.model_dump(exclude_none=True).items()}
    if body.status:
        payload["status"] = body.status
    payload["updated_at"] = _now_iso()
    existing = _safe(lambda: supabase.table("user_recruitment_applications").select("id").eq("user_id", user["id"]).eq("recruitment_id", recruitment_id).limit(1).execute().data, default=[]) or []
    if existing:
        rows = supabase.table("user_recruitment_applications").update(payload).eq("id", existing[0]["id"]).eq("user_id", user["id"]).execute().data or []
    else:
        rows = supabase.table("user_recruitment_applications").insert({"user_id": user["id"], "recruitment_id": recruitment_id, "status": body.status or "not_started", **payload}).execute().data or []
    return rows[0] if rows else {"ok": True}


@router_applications.post("/{recruitment_id}/clicked-apply", dependencies=[Depends(limit_user("learner.write"))])
async def clicked_apply(recruitment_id: str, user: dict = Depends(get_current_user)):
    return await upsert_application(
        recruitment_id,
        ApplicationUpsert(clicked_apply_at=_now_iso()),
        user,
    )


router_recommendations = APIRouter(prefix="/recommendations", tags=["recommendations"])


def _days_until(d: str | None) -> int | None:
    if not d:
        return None
    try:
        return (date.fromisoformat(str(d)) - date.today()).days
    except Exception:
        return None


def _profile_gaps(profile: dict[str, Any]) -> list[str]:
    return [k for k in ("date_of_birth", "category", "graduation_year") if not profile.get(k)]


def _rank_recruitment(
    recruitment: dict[str, Any],
    profile: dict[str, Any],
    eligibility: dict[str, Any],
    application: dict[str, Any] | None,
    backlog_high: bool,
) -> dict[str, Any]:
    # TODO(P1.5-B): add PwBD readiness scoring once normalized backend fields are available.
    # TODO(P1.5-B): add education readiness scoring parity with full eligibility profile readiness.
    # TODO(P1.5-B): add weekly_hours_goal capacity parity (currently backlog risk only).
    # TODO(P1.5-B): tighten preferred sector/state normalization parity with frontend fallback heuristics.
    score = 0
    reasons: list[str] = []
    risks: list[str] = []
    missing = _profile_gaps(profile)
    deadline_days = _days_until(recruitment.get("apply_end_date"))
    start_days = _days_until(recruitment.get("apply_start_date"))
    window_closed = deadline_days is not None and deadline_days < 0
    window_not_started = start_days is not None and start_days > 0
    deadline_near = deadline_days is not None and 0 <= deadline_days <= 3
    submitted = bool(application and application.get("submitted_at"))
    clicked = bool(application and application.get("clicked_apply_at"))
    app_status = (application or {}).get("status") or "not_started"
    has_eligibility = bool(eligibility.get("eligible"))
    conditional = bool(eligibility.get("conditional"))

    if has_eligibility:
        score += 30
        reasons.append("Deterministic eligibility confirmed")
    elif conditional:
        score += 10
        reasons.append("Eligibility has conditional checks")
        risks.append("Eligibility is conditional")
    else:
        risks.append("Eligibility not confirmed yet")
    if missing:
        score -= 20
        risks.append(f"Missing profile fields: {', '.join(missing[:2])}")
    if recruitment.get("saved") or application:
        score += 6
        reasons.append("Already saved/tracked")
    if not submitted and deadline_near:
        score += 10
        reasons.append("Deadline approaching")
        risks.append("Deadline is near")
    if window_closed and not submitted:
        score -= 40
        risks.append("Application window closed")
    if clicked and not submitted:
        score += 8
        reasons.append("Application started")
    if submitted:
        score += 12
        reasons.append("Application submitted")
    if backlog_high:
        score -= 8
        risks.append("High study backlog risk")

    stage = "check_eligibility"
    next_action = "Verify deterministic eligibility status before applying."
    if window_closed and not submitted:
        stage = "closed"
        next_action = "Application window closed. Track future cycles."
    elif missing:
        stage = "complete_profile"
        next_action = f"Complete profile fields: {', '.join(missing)}."
    elif not has_eligibility:
        stage = "check_eligibility"
    elif submitted:
        if window_closed:
            stage = "monitor_result"
            next_action = "Recover backlog while monitoring result notifications." if backlog_high else "Monitor result updates and keep revision steady."
        else:
            stage = "prepare_after_submission"
            next_action = "Recover backlog first, then continue exam preparation." if backlog_high else "Shift from application to preparation strategy."
    elif clicked:
        stage = "continue_application"
        next_action = "Complete or update your application status."
    elif app_status == "in_progress":
        stage = "submit_form"
        next_action = "Submit form now — deadline is near." if deadline_near else "Complete and submit your form early."
    elif window_not_started:
        stage = "low_priority"
        next_action = "Application window not open yet. Set a reminder for start date."
    else:
        stage = "apply_now"
        next_action = "Apply now — deadline is near." if deadline_near else "Proceed to application and submit early."

    return {
        "recruitment_id": recruitment.get("id"),
        "slug": recruitment.get("slug"),
        "name": recruitment.get("name"),
        "organization": recruitment.get("organization"),
        "apply_start_date": recruitment.get("apply_window", {}).get("open"),
        "apply_end_date": recruitment.get("apply_window", {}).get("close"),
        "match_score": max(0, min(100, score)),
        "match_reasons": reasons,
        "risk_flags": risks,
        "next_action": next_action,
        "recommendation_stage": stage,
    }


@router_recommendations.get("/me")
async def my_recommendations(user: dict = Depends(get_current_user)):
    supabase = get_supabase_admin()
    # All five top-level reads are independent — fire them concurrently.
    # The two async helpers (`list_recruitments`, `get_profile`,
    # `weekly_review`) compose multiple supabase reads each, and the two
    # sync helpers are pushed onto worker threads so they overlap with
    # the async helpers' own I/O. Result shape unchanged.
    rec_data, profile, eligibility, app_rows, review = await asyncio.gather(
        list_recruitments(user=user),
        get_profile(user),
        asyncio.to_thread(_eligibility_summary, supabase, user["id"]),
        asyncio.to_thread(
            lambda: _safe(
                lambda: supabase.table("user_recruitment_applications")
                .select("recruitment_id,status,submitted_at,clicked_apply_at")
                .eq("user_id", user["id"])
                .execute()
                .data,
                default=[],
            )
            or []
        ),
        weekly_review(user),
    )
    rec_items = rec_data.get("items", [])
    app_by_rec = {a["recruitment_id"]: a for a in app_rows}
    backlog_high = (review.get("backlog_count", 0) or 0) > 3 or (review.get("missed_tasks", 0) or 0) > 3

    ranked = [
        _rank_recruitment(
            recruitment=r,
            profile=profile,
            eligibility=eligibility.get(r.get("id"), {"eligible": False, "conditional": False}),
            application=app_by_rec.get(r.get("id")),
            backlog_high=backlog_high,
        )
        for r in rec_items
    ]
    ranked.sort(key=lambda x: x["match_score"], reverse=True)
    stage_counts = {
        "apply_now": 0,
        "continue_application": 0,
        "prepare_after_submission": 0,
        "complete_profile": 0,
        "check_eligibility": 0,
        "closed": 0,
        "low_priority": 0,
    }
    for r in ranked:
        if r["recommendation_stage"] in stage_counts:
            stage_counts[r["recommendation_stage"]] += 1
    return {"items": ranked, "counts": stage_counts}


# ════════════════════════════════════════════════════════════════════════════
#  COMMUNITY / FORUM (forum_categories + forum_posts + forum_comments)
# ════════════════════════════════════════════════════════════════════════════

router_community = APIRouter(prefix="/community", tags=["community"])


@router_community.get("/categories", dependencies=[Depends(limit_ip("public.read.community"))])
async def categories():
    supabase = get_supabase_admin()
    rows = _safe(
        lambda: supabase.table("forum_categories")
        .select("id, slug, name, description, exam_tag, post_count, icon, color")
        .eq("is_active", True)
        .order("order_index")
        .execute()
        .data,
        default=[],
    ) or []
    return {
        "items": [
            {
                "id": r.get("slug") or r.get("id"),
                "label": r.get("name"),
                "description": r.get("description"),
                "exam_tag": r.get("exam_tag"),
                "count": r.get("post_count") or 0,
                "icon": r.get("icon"),
                "color": r.get("color"),
            }
            for r in rows
        ]
    }


# NOTE: GET /community/spaces previously lived here as a reference-snapshot
# fallback. The real DB-backed handler in ``app/api/community_runtime.py``
# wins at runtime via router precedence; this duplicate has been removed
# in the Phase 5 follow-up cleanup. The snapshot data still lives in
# ``frontend/src/features/community/data.js`` so the UI degrades
# gracefully if the runtime endpoint is unavailable.


def _shape_thread(row: dict[str, Any], with_body: bool = False) -> dict[str, Any]:
    body = row.get("body") or ""
    out = {
        "id": row.get("id"),
        "slug": row.get("id"),  # forum_posts uses uuid as routing key
        "category": (row.get("forum_categories") or {}).get("slug")
        if isinstance(row.get("forum_categories"), dict)
        else None,
        "title": row.get("title"),
        "author": (row.get("profiles") or {}).get("full_name")
        if isinstance(row.get("profiles"), dict)
        else None,
        "pinned": bool(row.get("is_pinned")),
        "votes": row.get("upvote_count") or 0,
        "replies_count": row.get("reply_count") or 0,
        "tag": (row.get("exam_tags") or [None])[0],
        "created_at": row.get("created_at"),
    }
    if with_body:
        out["body"] = body
    else:
        out["excerpt"] = body if len(body) < 200 else body[:200] + "…"
    return out


@router_community.get("/threads", dependencies=[Depends(limit_ip("public.read.community"))])
async def list_threads(
    category: str | None = Query(default=None),
    sort: str = Query(default="hot"),
):
    supabase = get_supabase_admin()
    cat_id: str | None = None
    if category:
        cat_rows = _safe(
            lambda: supabase.table("forum_categories")
            .select("id")
            .eq("slug", category)
            .limit(1)
            .execute()
            .data,
            default=[],
        ) or []
        if cat_rows:
            cat_id = cat_rows[0]["id"]

    q = supabase.table("forum_posts").select(
        "id, title, body, exam_tags, is_pinned, upvote_count, reply_count, created_at, "
        "forum_categories ( slug, name ), profiles!forum_posts_user_id_fkey ( full_name )"
    )
    if cat_id:
        q = q.eq("category_id", cat_id)
    if sort == "unanswered":
        q = q.eq("reply_count", 0)
    if sort == "new":
        q = q.order("is_pinned", desc=True).order("created_at", desc=True)
    else:  # hot / default
        q = q.order("is_pinned", desc=True).order("upvote_count", desc=True)

    rows = _safe(lambda: q.limit(50).execute().data, default=[]) or []
    return {"items": [_shape_thread(r) for r in rows]}


@router_community.get("/threads/{post_id}", dependencies=[Depends(limit_ip("public.read.community"))])
async def thread_detail(post_id: str):
    supabase = get_supabase_admin()
    rows = _safe(
        lambda: supabase.table("forum_posts")
        .select(
            "id, title, body, exam_tags, is_pinned, upvote_count, reply_count, created_at, "
            "forum_categories ( slug, name ), profiles!forum_posts_user_id_fkey ( full_name )"
        )
        .eq("id", post_id)
        .limit(1)
        .execute()
        .data,
        default=[],
    ) or []
    if not rows:
        raise HTTPException(status_code=404, detail="Thread not found")
    thread = _shape_thread(rows[0], with_body=True)

    posts = _safe(
        lambda: supabase.table("forum_comments")
        .select("id, body, upvote_count, is_accepted, created_at, profiles!forum_comments_user_id_fkey ( full_name )")
        .eq("post_id", post_id)
        .order("created_at")
        .execute()
        .data,
        default=[],
    ) or []
    return {
        "thread": thread,
        "posts": [
            {
                "id": p["id"],
                "author": (p.get("profiles") or {}).get("full_name") if isinstance(p.get("profiles"), dict) else None,
                "body": p.get("body"),
                "votes": p.get("upvote_count") or 0,
                "accepted": bool(p.get("is_accepted")),
                "created_at": p.get("created_at"),
            }
            for p in posts
        ],
    }


class ThreadCreate(BaseModel):
    title: str = Field(min_length=6, max_length=160)
    category: str
    body: str = Field(min_length=10, max_length=4000)
    tag: str | None = Field(default=None, max_length=24)


@router_community.post("/threads", dependencies=[Depends(limit_user("community.post"))])
async def create_thread(body: ThreadCreate, user: dict = Depends(get_current_user)):
    supabase = get_supabase_admin()
    cat_rows = _safe(
        lambda: supabase.table("forum_categories")
        .select("id")
        .eq("slug", body.category)
        .limit(1)
        .execute()
        .data,
        default=[],
    ) or []
    if not cat_rows:
        raise HTTPException(status_code=400, detail="Invalid category")
    inserted = (
        supabase.table("forum_posts")
        .insert(
            {
                "user_id": user["id"],
                "category_id": cat_rows[0]["id"],
                "title": body.title.strip(),
                "body": body.body,
                "exam_tags": [body.tag] if body.tag else [],
            }
        )
        .execute()
        .data
        or []
    )
    return _shape_thread(inserted[0], with_body=True) if inserted else {}


class PostCreate(BaseModel):
    body: str = Field(min_length=1, max_length=4000)


@router_community.post("/threads/{post_id}/posts", dependencies=[Depends(limit_user("community.post"))])
async def add_comment(post_id: str, body: PostCreate, user: dict = Depends(get_current_user)):
    supabase = get_supabase_admin()
    inserted = (
        supabase.table("forum_comments")
        .insert({"post_id": post_id, "user_id": user["id"], "body": body.body})
        .execute()
        .data
        or []
    )
    if inserted:
        # Best-effort reply_count increment.
        _safe(
            lambda: supabase.rpc(
                "increment_forum_post_reply_count", {"post_id": post_id}
            ).execute(),
            default=None,
        )
    p = inserted[0] if inserted else {}
    return {
        "id": p.get("id"),
        "author": user.get("name") or user.get("email"),
        "body": p.get("body"),
        "votes": 0,
        "created_at": p.get("created_at"),
    }


@router_community.post("/threads/{post_id}/vote", dependencies=[Depends(limit_user("community.vote"))])
async def vote_thread(post_id: str, user: dict = Depends(get_current_user)):
    supabase = get_supabase_admin()
    existing = _safe(
        lambda: supabase.table("forum_post_upvotes")
        .select("post_id")
        .eq("post_id", post_id)
        .eq("user_id", user["id"])
        .limit(1)
        .execute()
        .data,
        default=[],
    ) or []
    if existing:
        supabase.table("forum_post_upvotes").delete().eq("post_id", post_id).eq(
            "user_id", user["id"]
        ).execute()
        return {"voted": False}
    _safe(
        lambda: supabase.table("forum_post_upvotes")
        .insert({"post_id": post_id, "user_id": user["id"]})
        .execute(),
        default=None,
    )
    return {"voted": True}


# ════════════════════════════════════════════════════════════════════════════
#  MARKETPLACE (courses)
# ════════════════════════════════════════════════════════════════════════════

# Marketplace routes moved to app/api/marketplace.py (PR1).
# Keep the helper around if other modules ever imported it; nothing here mounts.



# ════════════════════════════════════════════════════════════════════════════
#  STUDY OS (study_plans + study_tasks + study_sessions + mock_tests)
# ════════════════════════════════════════════════════════════════════════════

router_study = APIRouter(prefix="/study", tags=["study"])
router_metadata = APIRouter(prefix="/metadata", tags=["metadata"])


def _ensure_active_plan(supabase: Client, user_id: str) -> str | None:
    row = _active_plan_row(supabase, user_id)
    return row["id"] if row else None


def _active_plan_row(supabase: Client, user_id: str) -> dict[str, Any] | None:
    """The user's active plan row, including ``start_date``.

    ``start_date`` is what supplies the "Day N" heading. It is written on every
    plan at creation (``planner._persist``) but was never selected here, which
    is why the heading interpolated a hardcoded ``None``.
    """
    rows = _safe(
        lambda: supabase.table("study_plans")
        .select("id, start_date")
        .eq("user_id", user_id)
        .eq("status", "active")
        .limit(1)
        .execute()
        .data,
        default=[],
    ) or []
    return rows[0] if rows else None


def _plan_day_number(start_date: Any, today: date) -> int | None:
    """1-based day of the plan, or ``None`` when it cannot be known.

    ``None`` is a real answer — a plan with no parseable ``start_date``, or one
    dated in the future, has no day number — and callers must omit the segment
    rather than render the absence.
    """
    if not start_date:
        return None
    try:
        started = date.fromisoformat(str(start_date)[:10])
    except (TypeError, ValueError):
        return None
    delta = (today - started).days
    return delta + 1 if delta >= 0 else None


# PLAN-UX-01. The nightly sweep and a user's own regeneration are
# INDISTINGUISHABLE by event_type: regen.py passes
# ``event_type="manual_regeneration"`` for the sweep too, so
# ``study_os._derive_plan_trigger`` reports the sweep as {"type": "manual"}.
# What does separate them is the reason string the sweep sets —
# ``reason="scheduled_stale_refresh"`` (regen.py) — which ``generate_plan``
# persists verbatim onto ``study_plan_versions.reason``. Read-only, derived
# from a column that already exists; no migration, no new endpoint.
_SWEEP_REASON = "scheduled_stale_refresh"


def _plan_last_refresh(supabase, plan_id: str) -> dict | None:
    """``{trigger, at}`` for the plan's newest version row, or None.

    ``trigger`` is ``"scheduled"`` for the nightly sweep and ``"manual"`` for
    every other producer. ``at`` is when that version became active. Returns
    None when the plan has no version row — a real state for a plan created
    before versions were written, and never guessed at from the plan's own
    timestamps.
    """
    rows = _safe(
        lambda: supabase.table("study_plan_versions")
        .select("reason, activated_at, created_at")
        .eq("plan_id", plan_id)
        .order("version_number", desc=True)
        .limit(1)
        .execute()
        .data,
        default=None,
    )
    if not rows:
        return None
    row = rows[0]
    at = row.get("activated_at") or row.get("created_at")
    if not at:
        return None
    return {
        "trigger": "scheduled" if row.get("reason") == _SWEEP_REASON else "manual",
        "at": at,
    }


def _plan_state_without_plan(supabase: Client, user_id: str) -> str:
    """PLAN-GUARD-1 self-heal signal for a plan read that found no active plan.

    ``"none"`` — the user has a target exam and ZERO active plans: the stranded
    state. Nothing regenerates a plan for such an account on its own (both regen
    entry points require an active plan), so the Plan page must be told in a
    machine-readable way and offer the route back. ``"no_target"`` — no exam
    chosen yet, the ordinary first-run state. ``"unknown"`` — a read failed, so
    this must NOT be reported as "none" (``_active_plan_row`` swallows read
    errors; a blip would otherwise look like a stranded account).

    Read-only by contract: no write, no auto-generate.
    """
    try:
        active = (
            supabase.table("study_plans")
            .select("id")
            .eq("user_id", user_id)
            .eq("status", "active")
            .limit(1)
            .execute()
            .data
            or []
        )
        if active:
            return "unknown"
        profile = (
            supabase.table("profiles")
            .select("target_exam")
            .eq("id", user_id)
            .limit(1)
            .execute()
            .data
            or []
        )
    except Exception:  # noqa: BLE001 — unknown, never a false "none"
        logger.exception("plan_state read failed for %s", user_id)
        return "unknown"
    return "none" if profile and profile[0].get("target_exam") else "no_target"


@router_study.get("/plan")
async def get_plan(user: dict = Depends(get_current_user)):
    supabase = get_supabase_admin()
    today = datetime.now(timezone.utc).date().isoformat()
    plan_row = _active_plan_row(supabase, user["id"])
    if not plan_row:
        return {
            "date": today,
            "plan": None,
            "tasks": [],
            "plan_state": _plan_state_without_plan(supabase, user["id"]),
        }
    plan_id = plan_row["id"]
    # Pull the planner's reasoning columns (added in migration 034) alongside
    # the display fields so the StudyPlan task list can show the deterministic
    # one-liner without a second round-trip per row. The full reasoning_trace
    # + evidence still live behind /api/study/task-reasoning/{task_id}, fetched
    # lazily by the frontend on expand.
    tasks = _safe(
        lambda: supabase.table("study_tasks")
        .select(
            "id, day_label, subject, topic, microtopic, task_type, title, "
            "duration_mins, planned_minutes, status, completed_at, "
            "priority_score, why_this_task, "
            "topic_id, exam_topic_coverage_id, subject_id"
        )
        .eq("plan_id", plan_id)
        .order("day_label")
        .execute()
        .data,
        default=[],
    ) or []
    from app.study_os.task_reasoning import _detail_safe_copy as _safe_copy
    out_tasks = []
    for t in tasks:
        task_type = (t.get("task_type") or "").lower()
        out_tasks.append({
            "id": t.get("id"),
            "title": t.get("title") or t.get("topic") or t.get("subject"),
            "time": t.get("day_label") or "Today",
            "duration": t.get("duration_mins"),
            "done": t.get("status") == "completed",
            "status": t.get("status") or "planned",
            "subject": t.get("subject"),
            "topic": t.get("topic"),
            "task_type": t.get("task_type"),
            "planned_minutes": t.get("planned_minutes") or t.get("duration_mins"),
            "priority_score": t.get("priority_score"),
            "why_this_task": t.get("why_this_task"),
            "topic_id": t.get("topic_id"),
            "exam_topic_coverage_id": t.get("exam_topic_coverage_id"),
            "subject_id": t.get("subject_id"),
            # Deterministic one-liner. Computed server-side from the same
            # builder the standalone /task-reasoning endpoint uses, so the
            # frontend never derives copy itself.
            "why_this_task_summary": _safe_copy(t, None, task_type),
        })
    return {
        "date": today,
        "plan": {
            "id": plan_id,
            "theme": "Adaptive weekly plan",
            "target": "Complete planned blocks",
            # Real value when the plan's start_date supports one; None when it
            # genuinely cannot be known. Never a placeholder the UI would print.
            "day": _plan_day_number(
                plan_row.get("start_date"), datetime.now(timezone.utc).date()
            ),
            # PLAN-UX-01: what last produced this plan, so the page can say
            # "auto-refreshed today" truthfully instead of implying nothing
            # moves without an explicit apply. None when unknowable.
            "last_refresh": _plan_last_refresh(supabase, plan_id),
        },
        "tasks": out_tasks,
        "plan_state": "active",
    }


class PlanToggle(BaseModel):
    task_id: str
    status: str | None = None


TASK_STATES = {"planned", "in_progress", "completed", "skipped", "missed", "rescheduled", "carried_forward"}


@router_study.post("/plan/toggle", dependencies=[Depends(limit_user("learner.write"))])
async def toggle_task(body: PlanToggle, user: dict = Depends(get_current_user)):
    supabase = get_supabase_admin()
    # Scope by user_id: the service-role client bypasses RLS, so ownership
    # MUST be enforced here or any user could toggle another user's task by id.
    rows = _safe(
        lambda: supabase.table("study_tasks").select("status").eq("id", body.task_id).eq("user_id", user["id"]).limit(1).execute().data,
        default=[],
    ) or []
    if not rows:
        raise HTTPException(status_code=404, detail="Task not found")
    new_status = "completed" if rows[0].get("status") != "completed" else "pending"
    patch = {"status": new_status, "completed_at": _now_iso() if new_status == "completed" else None}
    supabase.table("study_tasks").update(patch).eq("id", body.task_id).eq("user_id", user["id"]).execute()
    learner_cache.invalidate_user(user["id"])
    return {"id": body.task_id, "done": new_status == "completed"}


class TaskPatch(BaseModel):
    status: str | None = None
    scheduled_date: str | None = None
    day_label: str | None = None


@router_study.put("/tasks/{task_id}", dependencies=[Depends(limit_user("learner.write"))])
async def update_task(task_id: str, body: TaskPatch, user: dict = Depends(get_current_user)):
    supabase = get_supabase_admin()
    patch = {k: v for k, v in body.model_dump(exclude_none=True).items()}
    if patch.get("status") and patch["status"] not in TASK_STATES:
        raise HTTPException(status_code=400, detail="Invalid task status")
    if patch.get("status") == "completed":
        patch["completed_at"] = _now_iso()
    patch["updated_at"] = _now_iso()
    # Scope by user_id (service-role bypasses RLS) so a user can only mutate
    # their own task; a non-owner id matches no row and 404s.
    rows = supabase.table("study_tasks").update(patch).eq("id", task_id).eq("user_id", user["id"]).execute().data or []
    if not rows:
        raise HTTPException(status_code=404, detail="Task not found")
    learner_cache.invalidate_user(user["id"])
    return rows[0]


@router_study.post("/tasks/{task_id}/complete", dependencies=[Depends(limit_user("learner.write"))])
async def complete_task(task_id: str, user: dict = Depends(get_current_user)):
    return await update_task(task_id, TaskPatch(status="completed"), user)


@router_study.post("/tasks/{task_id}/skip", dependencies=[Depends(limit_user("learner.write"))])
async def skip_task(task_id: str, user: dict = Depends(get_current_user)):
    return await update_task(task_id, TaskPatch(status="skipped"), user)


class RescheduleBody(BaseModel):
    scheduled_date: str | None = None
    day_label: str | None = None


@router_study.post("/tasks/{task_id}/reschedule", dependencies=[Depends(limit_user("learner.write"))])
async def reschedule_task(task_id: str, body: RescheduleBody, user: dict = Depends(get_current_user)):
    return await update_task(task_id, TaskPatch(status="rescheduled", scheduled_date=body.scheduled_date, day_label=body.day_label), user)


@router_study.post("/tasks/carry-forward", dependencies=[Depends(limit_user("learner.write"))])
async def carry_forward_tasks(user: dict = Depends(get_current_user)):
    supabase = get_supabase_admin()
    today = datetime.now(timezone.utc).date().isoformat()
    plan_id = _ensure_active_plan(supabase, user["id"])
    if not plan_id:
        return {"updated": 0}
    rows = supabase.table("study_tasks").select("id").eq("plan_id", plan_id).lt("scheduled_date", today).in_("status", ["planned", "in_progress", "missed"]).execute().data or []
    updated = 0
    for r in rows:
        supabase.table("study_tasks").update({"status": "carried_forward", "scheduled_date": today, "day_label": "Today", "updated_at": _now_iso()}).eq("id", r["id"]).execute()
        updated += 1
    return {"updated": updated}


class FocusStart(BaseModel):
    duration_minutes: int = Field(default=25, ge=5, le=180)
    subject: str | None = None
    topic: str | None = None


@router_study.post("/focus/start", dependencies=[Depends(limit_user("learner.write"))])
async def focus_start(body: FocusStart, user: dict = Depends(get_current_user)):
    supabase = get_supabase_admin()
    inserted = (
        supabase.table("study_sessions")
        .insert(
            {
                "user_id": user["id"],
                "session_type": "focus",
                "subject": body.subject,
                "topic": body.topic,
                "duration_mins": body.duration_minutes,
                "started_at": _now_iso(),
            }
        )
        .execute()
        .data
        or []
    )
    return inserted[0] if inserted else {}


class FocusStop(BaseModel):
    session_id: str | None = None
    notes: str | None = None


@router_study.post("/focus/stop", dependencies=[Depends(limit_user("learner.write"))])
async def focus_stop(body: FocusStop = FocusStop(), user: dict = Depends(get_current_user)):
    supabase = get_supabase_admin()
    if body.session_id:
        sid = body.session_id
    else:
        rows = _safe(
            lambda: supabase.table("study_sessions")
            .select("id")
            .eq("user_id", user["id"])
            .is_("ended_at", "null")
            .order("started_at", desc=True)
            .limit(1)
            .execute()
            .data,
            default=[],
        ) or []
        if not rows:
            raise HTTPException(status_code=400, detail="No active focus session")
        sid = rows[0]["id"]
    # Scope by user_id (service-role bypasses RLS): a client-supplied
    # session_id must belong to the caller, else any user could end another
    # user's focus session and overwrite its notes.
    res = (
        supabase.table("study_sessions")
        .update({"ended_at": _now_iso(), "notes": body.notes})
        .eq("id", sid)
        .eq("user_id", user["id"])
        .execute()
        .data
        or []
    )
    if not res and body.session_id:
        raise HTTPException(status_code=404, detail="Focus session not found")
    return res[0] if res else {"id": sid, "ended_at": _now_iso()}


@router_study.get("/focus/summary")
async def focus_summary(user: dict = Depends(get_current_user)):
    supabase = get_supabase_admin()
    sessions = _safe(
        lambda: supabase.table("study_sessions")
        .select("id, subject, topic, duration_mins, started_at, ended_at")
        .eq("user_id", user["id"])
        .order("started_at", desc=True)
        .limit(50)
        .execute()
        .data,
        default=[],
    ) or []
    completed = [s for s in sessions if s.get("ended_at")]
    active = next((s for s in sessions if not s.get("ended_at")), None)
    total_minutes = sum((s.get("duration_mins") or 0) for s in completed)
    from datetime import timedelta
    today = datetime.now(timezone.utc).date()
    week = []
    for i in range(6,-1,-1):
        d = today - timedelta(days=i)
        mins = sum((s.get("duration_mins") or 0) for s in completed if str(s.get("started_at", "")).startswith(d.isoformat()))
        week.append({"date": d.isoformat(), "minutes": mins})
    return {
        "active": active,
        "completed": completed[:10],
        "total_minutes": total_minutes,
        "streak_days": min(7, len({s.get("started_at", "")[:10] for s in completed})),
        "total_hours_7d": round(sum(x["minutes"] for x in week)/60, 2),
        "week": week,
    }


class MockTopicBreakdown(BaseModel):
    topic_id: str
    subject_id: str | None = None
    total_questions: int | None = None
    correct_answers: int | None = None
    wrong_answers: int | None = None
    skipped_questions: int | None = None
    marks: float | None = None
    avg_time_sec: float | None = None
    # {error_type: count}, e.g. {"careless": 2, "concept_gap": 1}
    error_types: dict[str, int] | None = None


# NOTE: GET/POST /mocks and the MockEntry body model previously lived here
# but were duplicated by app/api/study_os.py with different semantics.
# study_os.py won at runtime via router precedence in server.py. Phase 5
# of the admin Study OS ops layer removes the duplicates from canonical.py
# so the single owner is study_os.py. ``_mock_breakdown_row`` is kept —
# review_mock below still uses it.


def _mock_breakdown_row(mock_test_id: str, b: "MockTopicBreakdown") -> dict[str, Any]:
    correct = b.correct_answers
    wrong = b.wrong_answers
    accuracy = None
    if correct is not None and wrong is not None and (correct + wrong) > 0:
        accuracy = round(correct / (correct + wrong) * 100, 2)
    row: dict[str, Any] = {
        "mock_test_id": mock_test_id,
        "topic_id": b.topic_id,
        "subject_id": b.subject_id,
        "total_questions": b.total_questions,
        "correct_answers": correct,
        "wrong_answers": wrong,
        "skipped_questions": b.skipped_questions,
        "marks": b.marks,
        "accuracy": accuracy,
        "avg_time_sec": b.avg_time_sec,
        "error_types": b.error_types or {},
    }
    return {k: v for k, v in row.items() if v is not None}


# NOTE: POST /mocks previously lived here but was a duplicate of
# app/api/study_os.py. study_os.py won at runtime via router precedence
# in server.py. Phase 5 removes the canonical.py duplicate; study_os.py
# is the single owner.


# Fields that the reviewer is allowed to supply for a platform_attempt mock.
# Everything else is server-owned (MasteryWriter / platform pipeline).
# Allowlist beats denylist: new fields added to MockReviewBody are rejected by
# default for platform mocks, not silently accepted.
_PLATFORM_REVIEW_ALLOWED: frozenset[str] = frozenset({"review_status", "notes"})


class MockReviewBody(BaseModel):
    """Server-backed mock-review state with optional per-topic results.

    The fields mirror the prototype mock-review surface — a reviewer can
    log overall totals, per-topic accuracy, error-type tags and free-form
    notes in one call. ``review_status`` moves a mock through
    ``unreviewed → reviewed → correction``.
    """

    model_config = ConfigDict(extra="forbid")

    # No default: omitting review_status must NOT silently overwrite the DB value.
    # API field; maps to DB column review_state on write (schema has review_state, not review_status).
    review_status: str | None = Field(default=None, pattern="^(scheduled|unreviewed|reviewed|correction_drafted)$")
    total_questions: int | None = None
    correct_answers: int | None = None
    wrong_answers: int | None = None
    skipped_questions: int | None = None
    avg_time_sec: float | None = None
    error_types: dict[str, int] | None = None
    notes: str | None = None
    topic_breakdowns: list[MockTopicBreakdown] | None = None


def _aggregate_error_types(breakdowns: list[MockTopicBreakdown] | None) -> dict[str, int]:
    out: dict[str, int] = {}
    for b in breakdowns or []:
        for k, v in (b.error_types or {}).items():
            try:
                out[k] = out.get(k, 0) + int(v)
            except (TypeError, ValueError):
                continue
    return out


def _scoped_update_diagnostic(
    supabase: Any, mock_id: str, user_id: str, source_type: str
) -> None:
    """Raise a specific HTTPException after a zero-row scoped UPDATE.

    Queries the row again to distinguish: deleted (404), owner race (404),
    source_type changed (409), or unexplained persistence failure (503).
    Always raises; never returns.
    """
    try:
        diag_res = (
            supabase.table("mock_tests")
            .select("id,user_id,source_type")
            .eq("id", mock_id)
            .limit(1)
            .execute()
        )
        diag = diag_res.data or []
    except Exception:
        raise HTTPException(
            status_code=503,
            detail={"error": "mock_review_persist_failed",
                    "detail": "Could not persist mock review."},
        )
    if not diag:
        raise HTTPException(status_code=404, detail="Mock not found")
    row = diag[0]
    if row.get("user_id") != user_id:
        raise HTTPException(status_code=404, detail="Mock not found")
    if row.get("source_type") != source_type:
        raise HTTPException(
            status_code=409,
            detail={"error": "mock_source_type_changed",
                    "detail": "Mock source_type changed since ownership check."},
        )
    raise HTTPException(
        status_code=503,
        detail={"error": "mock_review_persist_failed",
                "detail": "Could not persist mock review."},
    )


@router_study.post("/mocks/{mock_id}/review", dependencies=[Depends(limit_user("learner.write"))])
async def review_mock(
    mock_id: str,
    body: MockReviewBody,
    user: dict = Depends(get_current_user),
):
    """Persist a server-backed mock review.

    Writes the review state and aggregated error-type tags onto the mock
    row, replaces any prior per-topic breakdowns for this mock with the
    submitted set, recomputes the user's topic error patterns, hands the
    per-topic totals to MasteryWriter (SPINE-2), and fires a best-effort
    plan regeneration so the next study day reflects the review.
    Idempotent — calling it twice with the same body produces the same
    final state (the first review's mastery delta per topic wins).
    """
    supabase = get_supabase_admin()

    if not body.model_fields_set:
        raise HTTPException(
            status_code=422,
            detail={"error": "mock_review_empty_payload",
                    "detail": "At least one field must be supplied."},
        )

    # Ownership check — DB failure → 503; wrong owner or missing row → 404.
    try:
        _ownership_resp = (
            supabase.table("mock_tests")
            .select("id,user_id,source_type")
            .eq("id", mock_id)
            .limit(1)
            .execute()
        )
        existing = _ownership_resp.data or []
    except Exception as exc:
        logger.exception(
            "mock review ownership lookup failed mock_id=%s user_id=%s",
            mock_id, user["id"],
        )
        raise HTTPException(
            status_code=503,
            detail={"error": "mock_review_lookup_failed",
                    "detail": "Could not verify mock ownership."},
        )
    if not existing or existing[0].get("user_id") != user["id"]:
        raise HTTPException(status_code=404, detail="Mock not found")

    source_type = existing[0].get("source_type") or "manual_log"
    supplied = body.model_fields_set

    # ── Platform-attempt path (authority guard) ────────────────────────────
    # MasteryWriter owns scores, timing, classification, and breakdown writes
    # for platform_attempt rows. Only the allowlisted metadata fields may be
    # supplied by the reviewer. This path is fully isolated: aggregated error
    # type derivation and breakdown/mastery/regen writes never execute here.
    if source_type == "platform_attempt":
        forbidden = supplied - _PLATFORM_REVIEW_ALLOWED
        if forbidden:
            raise HTTPException(
                status_code=409,
                detail={
                    "error": "platform_attempt_authoritative_fields_rejected",
                    "fields": sorted(forbidden),
                    "detail": (
                        "Platform-generated scores, classifications and topic "
                        "breakdowns are server-owned."
                    ),
                },
            )
        platform_patch: dict[str, Any] = {"updated_at": _now_iso()}
        if "notes" in supplied:
            platform_patch["notes"] = body.notes
        if "review_status" in supplied and body.review_status is not None:
            platform_patch["review_state"] = body.review_status
        try:
            up = (
                supabase.table("mock_tests")
                .update(platform_patch)
                .eq("id", mock_id)
                .eq("user_id", user["id"])
                .eq("source_type", source_type)
                .execute()
            )
            platform_updated = up.data
        except Exception as exc:
            logger.exception(
                "mock review update failed mock_id=%s user_id=%s", mock_id, user["id"]
            )
            raise HTTPException(
                status_code=503,
                detail={"error": "mock_review_update_failed",
                        "detail": "Could not persist mock review."},
            )
        if not platform_updated:
            _scoped_update_diagnostic(supabase, mock_id, user["id"], source_type)
        return platform_updated[0]

    # ── Manual / imported path ─────────────────────────────────────────────
    # Aggregate error types from explicit field or from breakdown error tags.
    # This block intentionally runs only on this path (FIX-5: BUG-C isolation).
    aggregated_error_types: dict[str, int] | None = None
    if "error_types" in supplied:
        aggregated_error_types = body.error_types
    elif "topic_breakdowns" in supplied:
        aggregated_error_types = _aggregate_error_types(body.topic_breakdowns) or None

    # Build patch from model_fields_set only so omitted fields are never
    # overwritten (FIX-2: BUG-A). Explicit null values are preserved (notes,
    # error_types) so callers can clear those fields.
    patch: dict[str, Any] = {"updated_at": _now_iso()}
    if "review_status" in supplied and body.review_status is not None:
        patch["review_state"] = body.review_status
    for field in ("total_questions", "correct_answers", "wrong_answers",
                  "skipped_questions", "avg_time_sec"):
        if field in supplied:
            patch[field] = getattr(body, field)
    if "notes" in supplied:
        patch["notes"] = body.notes  # null persists (clears existing note)
    if aggregated_error_types is not None:
        patch["error_types"] = aggregated_error_types
    elif "error_types" in supplied:
        patch["error_types"] = None  # explicit null clears existing error_types

    # Correctness-critical: a silent update failure must not fall through into
    # breakdown / mastery / regeneration writes and must not return 200.
    # Scoped predicate (id + user_id + source_type) closes the TOCTOU race
    # (FIX-4: BUG-B) and enables zero-row diagnostic branching.
    try:
        up = (
            supabase.table("mock_tests")
            .update(patch)
            .eq("id", mock_id)
            .eq("user_id", user["id"])
            .eq("source_type", source_type)
            .execute()
        )
        updated = up.data
    except Exception as exc:
        logger.exception(
            "mock review update failed mock_id=%s user_id=%s", mock_id, user["id"]
        )
        raise HTTPException(
            status_code=503,
            detail={"error": "mock_review_update_failed",
                    "detail": "Could not persist mock review."},
        )
    if not updated:
        _scoped_update_diagnostic(supabase, mock_id, user["id"], source_type)

    if body.topic_breakdowns:
        # Idempotency: clear any previous breakdowns for this mock first.
        _safe(
            lambda: supabase.table("mock_topic_breakdowns")
            .delete()
            .eq("mock_test_id", mock_id)
            .execute()
        )
        rows = [_mock_breakdown_row(mock_id, b) for b in body.topic_breakdowns]
        if rows:
            _safe(
                lambda: supabase.table("mock_topic_breakdowns").insert(rows).execute()
            )  # safe-write-ok: analytics cache; recomputed on next breakdown request
        learner_cache.invalidate_user(user["id"])
        from app.study_os.mastery import recompute_topic_error_patterns
        from app.study_os.mastery_writer import (
            MasteryWriter,
            get_mastery_write_flag,
            resolve_effective_mastery_flag,
        )
        # SPINE-1: mastery is correctness-critical — a reviewed mock whose
        # mastery or error patterns silently failed must not return 200.
        # SPINE-2: MasteryWriter is the only writer of user_topic_mastery; the
        # review's per-topic totals go through the same flag + allowlist,
        # floors, cap, self_reported trust weight and recorded outcome as an
        # attempt (MasteryWriter.process_review). Error patterns are still
        # recomputed here from the breakdowns.
        try:
            execute_or_raise(
                "mock_review.recompute_topic_error_patterns",
                lambda: recompute_topic_error_patterns(supabase, user["id"]),
            )
            flag = resolve_effective_mastery_flag(get_mastery_write_flag(), user["id"])
            MasteryWriter(supabase, flag).process_review(
                user["id"],
                mock_id,
                [
                    {
                        "topic_id": b.topic_id,
                        "correct_answers": b.correct_answers,
                        "wrong_answers": b.wrong_answers,
                    }
                    for b in body.topic_breakdowns
                ],
            )
        except DatabaseError as exc:
            logger.error(
                "mock review mastery recompute failed mock_id=%s user_id=%s",
                mock_id, user["id"],
            )
            raise HTTPException(
                status_code=503,
                detail={"error": "mastery_recompute_failed",
                        "detail": "Mock review saved but mastery could not be recomputed."},
            ) from exc
        from app.study_os.regen import regenerate_on_signal
        _safe(
            lambda: regenerate_on_signal(
                supabase, user["id"], event_type="mock_reviewed", reason="mock_reviewed"
            )
        )

    return updated[0]


# NOTE: MockCorrectionTasksBody + POST /mocks/{mock_id}/correction-tasks
# previously lived here but were duplicates of app/api/study_os.py with
# diverging behavior (different weak-topic heuristics). study_os.py won
# at runtime via router precedence in server.py. Phase 5 of the admin
# Study OS ops layer removes this duplicate so the single owner is
# study_os.py.


# NOTE: GET /subjects and GET /weekly-review previously lived here but
# were duplicates of app/api/study_os.py with diverging response shapes.
# study_os.py won at runtime via router precedence in server.py. Phase 5
# of the admin Study OS ops layer removes these duplicates so the single
# owner is study_os.py.

# Backwards-compat alias for in-process callers that imported
# ``canonical.weekly_review`` directly (notifications.next_actions,
# my_recommendations below, and tests that monkeypatch this attribute).
# This is a thin re-export — not a duplicate route registration.
from app.api.study_os import weekly_review_read as weekly_review  # noqa: E402


@router_metadata.get("/certifications", dependencies=[Depends(limit_ip("public.read.catalog"))])
async def metadata_certifications():
    # Schema audit (2026-05-19): the ``certifications`` table has only the
    # five baseline columns ``id, name, issuing_body, is_active, created_at``.
    # The previous select for ``aliases / exam_families / sectors /
    # qualification_levels / certification_type`` failed with PG 42703 and
    # was silently swallowed by ``_safe`` — shipping ``{items: []}`` to the
    # UI. The frontend only consumes ``name`` and ``issuer``
    # (CertificationsSection.jsx — line 7), so dropping the extra columns
    # is the right shape. Add a migration if/when product wants the rich
    # metadata back; do not re-add the select first.
    sb = get_supabase_admin()
    rows = _safe(
        lambda: sb.table("certifications")
        .select("id,name,issuing_body,is_active")
        .eq("is_active", True)
        .execute()
        .data,
        default=[],
    ) or []
    shaped = []
    for r in rows:
        row = dict(r)
        # Expose ``issuer`` for the UI (it has always shipped that key);
        # keep ``issuing_body`` too for callers that already read it.
        row.setdefault("issuer", row.get("issuing_body"))
        shaped.append(row)
    return {"items": shaped}


# ─── Aggregate router ───────────────────────────────────────────────────────

router = APIRouter()
router.include_router(router_recruitments)
router.include_router(router_profile)
router.include_router(router_tracker)
router.include_router(router_applications)
router.include_router(router_recommendations)
router.include_router(router_community)
router.include_router(router_study)
router.include_router(router_metadata)
