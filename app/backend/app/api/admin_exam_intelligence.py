"""Admin Exam Intelligence review API (PR5).

Read-light admin surface that lets operators move the
``reviewer_status`` of existing intelligence rows. Nothing is created
here; this PR strictly contracts on top of migrations 029–034.

Allowed status transitions (``reviewer_status``):
    pending → verified | rejected | needs_correction
    needs_correction → verified | rejected | pending
    verified → rejected (operator reversal) | needs_correction
    rejected → pending | needs_correction
"""
from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Callable
from uuid import UUID

from fastapi import APIRouter, Body, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

from app.core.auth import get_current_user, require_permission
from app.core.permissions import EXAM_INTELLIGENCE_MANAGE
from app.db.supabase_client import get_supabase_admin
from app.exam_intelligence import work_queue as _wq
from app.exam_intelligence.coverage_derivation import (
    DERIVATION_VERSION as _COVERAGE_DERIVATION_VERSION,
    derive_topic_coverage,
)
from app.exam_intelligence.coverage_placement import load_placement_structure
from app.exam_intelligence.diagnostics import assemble_mock_readiness_report
from app.exam_intelligence.option_normalize import option_hash, question_hash
from app.exam_intelligence.readiness import compute_exam_workspace_readiness
from app.exam_intelligence.syllabus_mapper import (
    PROPOSER_VERSION as _SYLLABUS_PROPOSER_VERSION,
    ProposerError,
    commit_accept,
    preview_accept,
    propose_syllabus_mentions,
)
from app.exam_intelligence.score_snapshots import (
    compute_exam_topic_scores,
    list_exam_score_snapshots,
    MODEL_VERSION as _SNAPSHOT_MODEL_VERSION,
)
from app.study_os.mission_control import invalidate_per_exam_intelligence
from app.study_os.plan_impact import compute_plan_impact, record_plan_impact_decision
from app.common.pagination import in_chunks, paginate

logger = logging.getLogger("career_copilot.api.admin_exam_intelligence")

ADMIN_PERM = "exam_intelligence.review"
# Manage-Exam canonical editing tier (J2 gate §D). Candidate-count create/
# curate/reopen/evidence-attach are `manage` operations; their read/list is
# reachable by `manage` OR `review` so a reviewer can load what they review.
MANAGE_PERM = "exam_intelligence.manage"

router = APIRouter(prefix="/admin/exam-intelligence", tags=["admin-exam-intelligence"])


def _manage_or_review(user: dict = Depends(get_current_user)) -> dict:
    """Read gate for candidate-count list/read surfaces: `manage` OR `review`
    (super_admin bypasses). A review-only operator must be able to load the
    rows they review; a manage operator must be able to load rows they edit."""
    if user.get("is_anonymous"):
        raise HTTPException(status_code=403, detail="Anonymous users cannot access this resource")
    if user.get("role") == "super_admin":
        return user
    perms = set(user.get("permissions") or [])
    if MANAGE_PERM in perms or ADMIN_PERM in perms:
        return user
    raise HTTPException(
        status_code=403,
        detail="Missing permission: exam_intelligence.manage or exam_intelligence.review",
    )

# A review row is "stale" once it has sat un-actioned for this long.
_STALE_REVIEW_DAYS = 14
# Mappings below this confidence need a closer look before they can be trusted.
_LOW_CONFIDENCE_THRESHOLD = 0.5
# exam_topic_coverage lifecycle (migration 030). Only `locked` rows are
# planner-ready under the verified-only contract.
_COVERAGE_STATUSES = ("draft", "pending_review", "reviewed", "locked", "rejected")


def _safe(call: Callable[[], Any], default: Any = None) -> Any:
    try:
        return call()
    except Exception as exc:  # noqa: BLE001
        logger.warning("admin_exam_intelligence read failed: %s", exc)
        return default


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _iso_days_ago(days: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


def _audit(
    supabase,
    actor: dict,
    action: str,
    *,
    entity_type: str,
    entity_id: str | None = None,
    new_value: Any = None,
    old_value: Any = None,
    notes: str = "admin_exam_intelligence",
) -> str | None:
    """Best-effort admin_audit_logs insert (mirrors admin_exam_intel_cms._audit)."""
    row: dict[str, Any] = {
        "actor_id": actor.get("id"),
        "actor_email": actor.get("email"),
        "action": action,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "new_value": new_value,
        "notes": notes,
    }
    if old_value is not None:
        row["old_value"] = old_value
    try:
        rows = (
            supabase.table("admin_audit_logs")
            .insert(row)
            .execute()
            .data
            or []
        )
        return rows[0].get("id") if rows else None
    except Exception:  # noqa: BLE001
        logger.exception("audit log insert failed (admin_exam_intelligence)")
        return None


def _as_float(value: Any) -> float | None:
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


# Tables we expose. Each table must already have:
#   - reviewer_status (text, check-constrained in 031/032)
#   - reviewed_by / reviewed_at columns
_REVIEWABLE = {
    "syllabus_topic_mention": {
        "table": "syllabus_topic_mentions",
        "select": (
            "id, exam_id, exam_cycle_id, exam_phase_id, topic_id, raw_text, "
            "normalized_text, mention_type, confidence_score, reviewer_status, "
            "reviewed_by, reviewed_at, reviewer_notes, created_at"
        ),
        "supports_notes": True,
    },
    "pyq_question_topic_tag": {
        "table": "pyq_question_topic_tags",
        "select": (
            "id, question_id, topic_id, tag_weight, tag_role, "
            "tagging_source, confidence_score, reviewer_status, "
            "reviewed_by, reviewed_at, created_at"
        ),
        "supports_notes": False,
    },
    # Essay-theme tagging of real Essay-paper PYQs (migration 265). Direct
    # analog of pyq_question_topic_tag: a tag row pointing a question at a
    # taxonomy entry (here an essay_theme), keyed via question_id → paper →
    # exam, with the same pending/verified/rejected/needs_correction lifecycle
    # and no child cascade. reviewed_by/reviewed_at exist; there is no
    # reviewer_notes column (notes would ride metadata), so supports_notes is
    # False. Flows through the generic review_item plain-update path — no RPC,
    # no new endpoint code. Registering it here (plus the exam-scope branch in
    # list_items, same as the analog) lets the existing generic GET items /
    # PATCH items/{kind}/{id}/review routes drive essay_pyq_tags, which were
    # otherwise permanently stuck 'pending' (admin_exam_intel_cms's PATCH
    # allowlist excludes reviewer_status).
    "essay_pyq_tag": {
        "table": "essay_pyq_tags",
        "select": (
            "id, question_id, theme_id, secondary_theme_id, essay_type, "
            "quote_source_type, tagging_source, confidence_score, "
            "reviewer_status, reviewed_by, reviewed_at, created_at"
        ),
        "supports_notes": False,
    },
    "pyq_question": {
        "table": "pyq_questions",
        "select": (
            "id, pyq_paper_id, section_id, source_question_ref, display_order, "
            "question_number, question_type, language, "
            "reviewer_status, created_at, updated_at"
        ),
        "supports_notes": False,
    },
    "pyq_option": {
        "table": "pyq_options",
        "select": (
            "id, question_id, option_label, option_text, is_correct, "
            "normalized_value, reviewer_status, reviewed_by, reviewed_at, "
            "metadata, created_at"
        ),
        # pyq_options has no reviewer_notes column; notes ride on metadata.
        "supports_notes": False,
    },
    # Shared passage/stimulus CONTENT (migration 223). Reviewed INDEPENDENTLY:
    # a question's review must NOT auto-verify shared stimulus content, because
    # the same passage may back other still-unreviewed questions. Only the
    # question→stimulus LINK (pyq_question_stimulus below) is cascaded by
    # question review (migration 227). Flows through the generic review_item
    # else-branch — no new endpoint code.
    "pyq_stimulus": {
        "table": "pyq_stimuli",
        "select": (
            "id, pyq_paper_id, section_id, stimulus_type, content_text, "
            "language, display_order, reviewer_status, reviewed_by, "
            "reviewed_at, metadata, created_at"
        ),
        "supports_notes": False,
    },
    # Question↔stimulus ASSOCIATION (migration 223). Independently review-gated;
    # question review cascades to these link rows via migration 227's RPC.
    "pyq_question_stimulus": {
        "table": "pyq_question_stimuli",
        "select": (
            "id, question_id, stimulus_id, display_order, reviewer_status, "
            "reviewed_by, reviewed_at, created_at"
        ),
        "supports_notes": False,
    },
}

_ALLOWED_STATUSES = {"pending", "verified", "rejected", "needs_correction"}


# ─── 1. Overview ──────────────────────────────────────────────────────────
@router.get("/overview")
def overview(_admin: dict = Depends(require_permission(ADMIN_PERM))) -> dict[str, Any]:
    sb = get_supabase_admin()
    out: dict[str, Any] = {"tables": {}, "generated_at": _now_iso()}
    for kind, cfg in _REVIEWABLE.items():
        rows = _safe(
            lambda t=cfg["table"]: (
                sb.table(t).select("reviewer_status").limit(20000).execute().data
            ),
            default=[],
        ) or []
        counts = {s: 0 for s in _ALLOWED_STATUSES}
        for r in rows:
            counts[r.get("reviewer_status") or "pending"] = (
                counts.get(r.get("reviewer_status") or "pending", 0) + 1
            )
        out["tables"][kind] = {"total": len(rows), **counts}
    # Active exam count for context.
    exam_rows = paginate(
        lambda a, b: _safe(
            lambda: sb.table("exams").select("id, is_active").order("id").range(a, b).execute().data,
            default=None,
        ),
        table="exams",
    ).rows
    out["exams"] = {
        "total": len(exam_rows),
        "active": sum(1 for r in exam_rows if r.get("is_active")),
    }

    # Topic coverage status breakdown. Only `locked` rows reach the Study OS
    # planner — surfacing the funnel tells operators how much verified
    # intelligence is actually planner-ready.
    # This is a funnel COUNT, so a truncated read is an operator reading a
    # number that is simply wrong with nothing to say so.
    coverage_rows = paginate(
        lambda a, b: _safe(
            lambda: (
                sb.table("exam_topic_coverage")
                .select("id, reviewer_status, is_high_yield")
                .order("id")
                .range(a, b)
                .execute()
                .data
            ),
            default=None,
        ),
        table="exam_topic_coverage",
    ).rows
    coverage_counts = {s: 0 for s in _COVERAGE_STATUSES}
    for r in coverage_rows:
        st = r.get("reviewer_status") or "draft"
        coverage_counts[st] = coverage_counts.get(st, 0) + 1
    out["topic_coverage"] = {
        "total": len(coverage_rows),
        "high_yield": sum(1 for r in coverage_rows if r.get("is_high_yield")),
        **coverage_counts,
    }

    # Low-confidence mappings + stale review items. Only the two mapping
    # tables carry confidence_score; pyq_questions does not, so it is
    # excluded from the confidence pass but still counted for staleness.
    stale_cutoff = _iso_days_ago(_STALE_REVIEW_DAYS)
    low_confidence = 0
    stale_review_items = 0
    for kind, cfg in _REVIEWABLE.items():
        has_confidence = kind in {"syllabus_topic_mention", "pyq_question_topic_tag"}
        cols = "reviewer_status, created_at"
        if has_confidence:
            cols += ", confidence_score"
        detail_rows = _safe(
            lambda t=cfg["table"], c=cols: (
                sb.table(t).select(c).limit(20000).execute().data
            ),
            default=[],
        ) or []
        for r in detail_rows:
            status_val = r.get("reviewer_status") or "pending"
            if has_confidence:
                cs = _as_float(r.get("confidence_score"))
                if cs is not None and cs < _LOW_CONFIDENCE_THRESHOLD and status_val != "rejected":
                    low_confidence += 1
            if status_val in {"pending", "needs_correction"} and (
                r.get("created_at") or ""
            ) < stale_cutoff:
                stale_review_items += 1
    out["low_confidence_mappings"] = low_confidence
    out["stale_review_items"] = stale_review_items

    # User-facing readiness: a coarse signal of whether verified intelligence
    # is actually flowing to aspirants. `ready` once locked coverage exists
    # and no stale review backlog remains; `partial` if verified data exists
    # but review work is outstanding; otherwise `not_ready`.
    locked_coverage = coverage_counts.get("locked", 0)
    verified_syllabus = out["tables"].get("syllabus_topic_mention", {}).get("verified", 0)
    if locked_coverage > 0 and stale_review_items == 0:
        readiness_level = "ready"
    elif locked_coverage > 0 or verified_syllabus > 0:
        readiness_level = "partial"
    else:
        readiness_level = "not_ready"
    out["user_facing_readiness"] = {
        "level": readiness_level,
        "locked_topic_coverage": locked_coverage,
        "verified_syllabus_mentions": verified_syllabus,
    }
    return out


_Q_STRIP_RE = re.compile(r'[`,()"\\]')


def _sanitize_q(raw: str) -> str:
    """Strip PostgREST structural chars and escape SQL wildcard chars."""
    q = _Q_STRIP_RE.sub("", raw).strip()
    q = q.replace("%", r"\%").replace("_", r"\_")
    return q


# ─── 2. Exam list with verified/pending counts ────────────────────────────
@router.get("/exams")
def list_exams(
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    q: str | None = Query(None),
    exam_type: str | None = Query(None),
    active_state: str = Query("active"),
    management_mode: str | None = Query(None),
    cadence: str | None = Query(None),
    exam_family_id: str | None = Query(None),
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    if active_state not in {"active", "inactive", "all"}:
        raise HTTPException(status_code=422, detail="active_state must be one of: active, inactive, all")
    sb = get_supabase_admin()

    def _filtered(cols: str, count: str | None = None):
        kw = {"count": count} if count else {}
        qb = sb.table("exams").select(cols, **kw)
        q_trimmed = _sanitize_q(q or "")
        if q_trimmed:
            qb = qb.or_(f"name.ilike.%{q_trimmed}%,slug.ilike.%{q_trimmed}%")
        if exam_type is not None:
            qb = qb.eq("exam_type", exam_type)
        if active_state == "active":
            qb = qb.eq("is_active", True)
        elif active_state == "inactive":
            qb = qb.eq("is_active", False)
        # active_state == "all": no is_active filter
        if management_mode == "__null__":
            # Sentinel: filter for rows with no lane assigned (Unclassified).
            qb = qb.is_("management_mode", "null")
        elif management_mode is not None:
            qb = qb.eq("management_mode", management_mode)
        else:
            # Default: hide archive rows; show core/light/index_only/NULL.
            qb = qb.or_("management_mode.is.null,management_mode.neq.archive")
        if cadence is not None:
            qb = qb.eq("cadence", cadence)
        if exam_family_id is not None:
            qb = qb.eq("exam_family_id", exam_family_id)
        return qb

    resp = _safe(
        lambda: (
            _filtered("id, slug, name, exam_type, is_active, exam_family_id, management_mode, cadence", count="exact")
            .order("name")
            .range(offset, offset + limit - 1)
            .execute()
        ),
        default=None,
    )

    if resp is None:
        return {"items": [], "count": 0, "total_count": 0, "limit": limit, "offset": offset, "has_next": False}

    if hasattr(resp, "count") and resp.count is not None:
        # Production: PostgREST returns exact count header and range-sliced data.
        total_count = resp.count
        exams = resp.data or []
    else:
        # Test stub: range() and count are no-ops; emulate pagination manually.
        total_count = len(resp.data or [])
        exams = (resp.data or [])[offset: offset + limit]

    if not exams:
        return {
            "items": [],
            "count": 0,
            "total_count": total_count,
            "limit": limit,
            "offset": offset,
            "has_next": False,
        }
    exam_ids = [e["id"] for e in exams if e.get("id")]

    syllabus = _safe(
        lambda: (
            sb.table("syllabus_topic_mentions")
            .select("exam_id, reviewer_status")
            .in_("exam_id", exam_ids)
            .limit(20000)
            .execute()
            .data
        ),
        default=[],
    ) or []
    # Coverage lifecycle read. `exam_topic_coverage` (migration 030) carries
    # no `is_active` column — readiness is derived solely from
    # `reviewer_status` and `is_high_yield`.
    coverage_status_rows = _safe(
        lambda: (
            sb.table("exam_topic_coverage")
            .select("exam_id, reviewer_status, is_high_yield")
            .in_("exam_id", exam_ids)
            .limit(20000)
            .execute()
            .data
        ),
        default=[],
    ) or []

    def _counts():
        d: dict[str, dict[str, int]] = {}
        for r in syllabus:
            slot = d.setdefault(
                r.get("exam_id") or "",
                {"syllabus_verified": 0, "syllabus_pending": 0},
            )
            if r.get("reviewer_status") == "verified":
                slot["syllabus_verified"] += 1
            elif r.get("reviewer_status") in {"pending", "needs_correction"}:
                slot["syllabus_pending"] += 1
        return d

    # Per-exam coverage lifecycle aggregation.
    coverage_by_exam: dict[str, dict[str, int]] = {}
    for r in coverage_status_rows:
        slot = coverage_by_exam.setdefault(
            r.get("exam_id") or "",
            {"coverage_total": 0, "verified_topic_count": 0, "high_yield_topic_count": 0},
        )
        slot["coverage_total"] += 1
        # `locked` is planner-ready; `reviewed` is verified-but-not-yet-locked.
        if r.get("reviewer_status") in {"locked", "reviewed"}:
            slot["verified_topic_count"] += 1
        if r.get("is_high_yield"):
            slot["high_yield_topic_count"] += 1

    counts = _counts()
    items = []
    for e in exams:
        c = counts.get(e["id"], {})
        cov = coverage_by_exam.get(e["id"], {})
        verified_topics = cov.get("verified_topic_count", 0)
        syllabus_verified = c.get("syllabus_verified", 0)
        syllabus_pending = c.get("syllabus_pending", 0)
        if verified_topics > 0:
            readiness_level = "ready"
        elif syllabus_verified > 0:
            readiness_level = "partial"
        else:
            readiness_level = "not_ready"
        items.append(
            {
                **e,
                "syllabus_verified": syllabus_verified,
                "syllabus_pending": syllabus_pending,
                "coverage_total": cov.get("coverage_total", 0),
                "verified_topic_count": verified_topics,
                "high_yield_topic_count": cov.get("high_yield_topic_count", 0),
                "pyq_coverage_status": "covered" if cov.get("coverage_total", 0) else "none",
                "readiness_level": readiness_level,
            }
        )
    return {
        "items": items,
        "count": len(items),
        "total_count": total_count,
        "limit": limit,
        "offset": offset,
        "has_next": offset + len(items) < total_count,
    }


# ─── 2b. Console work queue (Wave 4.6H) — read-only, set-based ─────────────
class _WorkflowFilter(str, Enum):
    blocked = "blocked"
    needs_action = "needs_action"
    ready = "ready"
    pending_review = "pending_review"
    missing_pyq = "missing_pyq"
    missing_coverage = "missing_coverage"
    stale_review_queue = "stale_review_queue"


class _ConsoleSort(str, Enum):
    blockers_first = "blockers_first"
    management_lane = "management_lane"
    name = "name"


def _console_base_filters(
    q: str | None, exam_type: str | None, active_state: str,
    management_mode: str | None, cadence: str | None, exam_family_id: str | None,
) -> dict[str, Any]:
    if active_state not in {"active", "inactive", "all"}:
        raise HTTPException(status_code=422, detail="active_state must be one of: active, inactive, all")
    return {
        "q_sanitized": _sanitize_q(q or ""),
        "exam_type": exam_type,
        "active_state": active_state,
        "management_mode": management_mode,
        "cadence": cadence,
        "exam_family_id": exam_family_id,
    }


@router.get("/console/exams")
def console_exams(
    limit: int = Query(25, ge=1, le=200),
    offset: int = Query(0, ge=0),
    q: str | None = Query(None),
    exam_type: str | None = Query(None),
    active_state: str = Query("active"),
    management_mode: str | None = Query(None),
    cadence: str | None = Query(None),
    exam_family_id: str | None = Query(None),
    workflow: _WorkflowFilter | None = Query(None),
    sort: _ConsoleSort = Query(_ConsoleSort.blockers_first),
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Console work-queue list: base-filtered candidate set, classified into one
    primary status + orthogonal flags, then workflow-filtered, sorted, paginated.
    Shares the classifier + candidate scope with /console/summary."""
    base = _console_base_filters(q, exam_type, active_state, management_mode, cadence, exam_family_id)
    rows = _wq.build_classified_rows(get_supabase_admin(), base)
    rows = _wq.apply_workflow(rows, workflow.value if workflow else None)
    rows = _wq.sort_rows(rows, sort.value)
    total_count = len(rows)
    page = rows[offset : offset + limit]
    return {
        "items": page,
        "count": len(page),
        "total_count": total_count,
        "limit": limit,
        "offset": offset,
        "has_next": offset + len(page) < total_count,
    }


@router.get("/console/summary")
def console_summary(
    q: str | None = Query(None),
    exam_type: str | None = Query(None),
    active_state: str = Query("active"),
    management_mode: str | None = Query(None),
    cadence: str | None = Query(None),
    exam_family_id: str | None = Query(None),
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Catalogue counts over the SAME base-filtered candidate set as the list
    (no pagination, no workflow filter). Primary statuses are mutually
    exclusive and sum to total_count; flag counts may overlap."""
    base = _console_base_filters(q, exam_type, active_state, management_mode, cadence, exam_family_id)
    rows = _wq.build_classified_rows(get_supabase_admin(), base)
    counts = _wq.summary_counts(rows)
    return {
        **counts,
        "total_count": len(rows),
        "generated_at": _now_iso(),
    }


@router.get("/console/exams/{exam_id}")
def console_exam_detail(
    exam_id: str,
    cycle_id: str | None = Query(default=None),
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Per-exam action console read (4.6I-BE). activation_verdict.status is
    identical to the /console/exams list status (same aggregate + classifier);
    mock readiness is separate/advisory. Unknown exam → 404."""
    from app.exam_intelligence import console_detail as _cd

    return _cd.build_console_detail(get_supabase_admin(), exam_id, cycle_id=cycle_id)


# ─── 2d. Management read model (Phase 0 — backend prerequisite for I8-A/B) ──
@router.get("/management/exams")
def management_exams(
    limit: int = Query(25, ge=1, le=200),
    offset: int = Query(0, ge=0),
    q: str | None = Query(None),
    exam_type: str | None = Query(None),
    active_state: str = Query("active"),
    management_mode: str | None = Query(None),
    cadence: str | None = Query(None),
    exam_family_id: str | None = Query(None),
    workflow: _WorkflowFilter | None = Query(None),
    sort: _ConsoleSort = Query(_ConsoleSort.blockers_first),
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Paginated management exam list: family/exam/current-cycle/phase hierarchy
    with top-level verdict. Backend prerequisite for I8-A/B (design-lock Section 8).
    Not a UI surface — headless read model only."""
    from app.exam_intelligence import management_read_model as _mrm

    base = _console_base_filters(q, exam_type, active_state, management_mode, cadence, exam_family_id)
    return _mrm.list_management_exams(
        get_supabase_admin(),
        base_filters=base,
        workflow=workflow.value if workflow else None,
        sort=sort.value,
        limit=limit,
        offset=offset,
    )


@router.get("/management/exams/{exam_id}")
def management_exam_detail(
    exam_id: str,
    cycle_id: str | None = Query(default=None),
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Single-exam management detail: all cycles, per-cycle section readiness,
    action queue, and activation verdict (design-lock Section 8). Unknown exam → 404."""
    from app.exam_intelligence import management_read_model as _mrm

    return _mrm.get_management_exam_detail(
        get_supabase_admin(),
        exam_id=exam_id,
        cycle_id=cycle_id,
    )


# ─── 3. Items for a specific exam (filtered by reviewer_status) ───────────
# Pagination + IN()-batching constants. PostgREST caps every select at
# db-max-rows (app/supabase/config.toml `[api] max_rows`), so a single
# `.limit(N)` silently truncates once the true row count exceeds the cap, and a
# `.limit(limit + offset)` + Python-slice returns an empty page past the cap —
# the exact class root-caused in #1016 (and fixed for list_topic_coverage in
# this file). An oversized `.in_()` likewise exceeds the PostgREST URL-length
# ceiling and 414s (#1022). Both are removed here by range-paginating every read
# and batching every id-list IN() at _LIST_IN_BATCH.
_LIST_PAGE = 1000       # rows per range() window
_LIST_IN_BATCH = 250    # max ids per IN() filter (PostgREST URL-length ceiling)


def _list_chunks(items: list[Any], n: int) -> list[list[Any]]:
    return [items[i : i + n] for i in range(0, len(items), n)]


def _read_all_paginated(make_query, order_col: str = "id") -> list[dict[str, Any]] | None:
    """Read EVERY row of ``make_query()`` via ``.order().range()`` windows.

    ``make_query`` returns a fresh PostgREST builder each call (builders are
    single-use). Deterministic ``order_col`` makes the windows stable so a row
    is never skipped or duplicated across pages. Returns ``None`` on a read
    error so the caller can fail closed rather than serve a partial set.
    """
    out: list[dict[str, Any]] = []
    frm = 0
    while True:
        try:
            page = (
                make_query()
                .order(order_col)
                .range(frm, frm + _LIST_PAGE - 1)
                .execute()
                .data
                or []
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("list_items paginated read failed: %s", exc)
            return None
        out.extend(page)
        if len(page) < _LIST_PAGE:
            return out
        frm += _LIST_PAGE


def _scoped_ids(
    sb: Any,
    table: str,
    id_col: str,
    *,
    eq: tuple[str, Any] | None = None,
    in_pair: tuple[str, list[Any]] | None = None,
) -> list[Any] | None:
    """All values of ``id_col`` in ``table`` matching the scope.

    Range-paginated; an ``in_`` filter is batched at _LIST_IN_BATCH so the id
    list can never overflow the URL-length ceiling. Returns ``None`` on a read
    error (caller fails closed).
    """
    if eq is not None:
        rows = _read_all_paginated(
            lambda: sb.table(table).select(id_col).eq(eq[0], eq[1]), order_col=id_col
        )
        if rows is None:
            return None
        return [r[id_col] for r in rows if r.get(id_col)]
    assert in_pair is not None
    col, ids = in_pair
    out: list[Any] = []
    for chunk in _list_chunks(ids, _LIST_IN_BATCH):
        part = _read_all_paginated(
            lambda c=chunk: sb.table(table).select(id_col).in_(col, c), order_col=id_col
        )
        if part is None:
            return None
        out.extend(r[id_col] for r in part if r.get(id_col))
    return out


@router.get("/exams/{exam_id}/items")
def list_items(
    exam_id: str,
    kind: str = Query("syllabus_topic_mention"),
    status: str = Query("pending"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0, le=10000),
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    if kind not in _REVIEWABLE:
        raise HTTPException(status_code=400, detail=f"Unknown kind: {kind}")
    if status != "all" and status not in _ALLOWED_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid status filter")
    cfg = _REVIEWABLE[kind]
    sb = get_supabase_admin()

    def _base():
        # Fresh builder each call: select + the status filter, before scoping.
        q = sb.table(cfg["table"]).select(cfg["select"])
        if status != "all":
            q = q.eq("reviewer_status", status)
        return q

    rows: list[dict[str, Any]] | None
    if kind == "syllabus_topic_mention":
        rows = _read_all_paginated(lambda: _base().eq("exam_id", exam_id))
    elif kind in {"pyq_question_topic_tag", "pyq_option", "pyq_question_stimulus", "essay_pyq_tag"}:
        # All keyed via question → paper → exam. essay_pyq_tag (essay-theme
        # tagging of Essay-paper PYQs) is the same shape — question_id →
        # pyq_questions → paper → exam. The exam can have well over db-max-rows
        # questions (UPSC CSE ~1400-2000+), so the question-id list is fetched
        # paginated and the tag read is batched over it at _LIST_IN_BATCH — an
        # unbatched .in_() of that many ids 414s and returns nothing.
        paper_ids = _scoped_ids(sb, "pyq_papers", "id", eq=("exam_id", exam_id))
        if paper_ids is None:
            rows = None
        elif not paper_ids:
            rows = []
        else:
            question_ids = _scoped_ids(
                sb, "pyq_questions", "id", in_pair=("pyq_paper_id", paper_ids)
            )
            if question_ids is None:
                rows = None
            elif not question_ids:
                rows = []
            else:
                rows = []
                for chunk in _list_chunks(question_ids, _LIST_IN_BATCH):
                    part = _read_all_paginated(lambda c=chunk: _base().in_("question_id", c))
                    if part is None:
                        rows = None
                        break
                    rows.extend(part)
    elif kind in {"pyq_question", "pyq_stimulus"}:
        # Both hang directly off the paper (pyq_paper_id → exam). A stimulus is
        # shared passage/table CONTENT owned by a paper, so it scopes the same
        # way a question does.
        paper_ids = _scoped_ids(sb, "pyq_papers", "id", eq=("exam_id", exam_id))
        if paper_ids is None:
            rows = None
        elif not paper_ids:
            rows = []
        else:
            rows = []
            for chunk in _list_chunks(paper_ids, _LIST_IN_BATCH):
                part = _read_all_paginated(lambda c=chunk: _base().in_("pyq_paper_id", c))
                if part is None:
                    rows = None
                    break
                rows.extend(part)
    else:  # defensive: a registered kind with no scope branch reads unscoped
        rows = _read_all_paginated(_base)

    if rows is None:
        # A read failed mid-fetch: fail closed with an empty page rather than
        # serve a silently partial set.
        return {"items": [], "count": 0}
    # Display order: newest first, id as a deterministic tiebreaker so equal
    # timestamps never reorder between requests. The complete set is in memory,
    # so this slice is over ALL matching rows — not a DB-capped window.
    rows.sort(key=lambda r: (r.get("created_at") or "", str(r.get("id") or "")), reverse=True)
    return {"items": rows[offset : offset + limit], "count": len(rows)}


# ─── 3b. Topic coverage (read-only) ───────────────────────────────────────
_TOPIC_COVERAGE_COLUMNS = (
    "id, exam_id, exam_cycle_id, exam_phase_id, section_id, topic_id, "
    "coverage_depth, expected_difficulty, exam_priority_score, is_high_yield, "
    "confidence_score, source_basis, reviewer_status, reviewed_at, "
    "metadata, created_at"
)


@router.get("/topic-coverage")
def list_topic_coverage(
    exam_id: str | None = Query(None),
    status: str = Query("all"),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0, le=10000),
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Read-only view of ``exam_topic_coverage``.

    PR scope is strictly read: no reviewer write actions, no planner
    mutation. Rows are mapped to the field names the admin UI expects and
    enriched with topic / subject / exam names via follow-up reads.
    """
    if status != "all" and status not in _COVERAGE_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid status filter")
    sb = get_supabase_admin()

    def _filtered(select_cols: str, **kw: Any):
        q = sb.table("exam_topic_coverage").select(select_cols, **kw)
        if exam_id:
            q = q.eq("exam_id", exam_id)
        if status != "all":
            q = q.eq("reviewer_status", status)
        return q

    # Range-paginate. The previous read was `.limit(limit + offset)` followed
    # by a Python slice, but PostgREST caps every select at `db-max-rows`
    # (`max_rows = 1000`, app/supabase/config.toml:18). Any request whose
    # `limit + offset` exceeded 1000 therefore received 1000 rows, the slice
    # landed past the end, and the caller got an empty page with no error —
    # observed live against UPSC CSE Mains (1 320 coverage rows). Letting the
    # database do the slicing removes the ceiling entirely.
    resp = _safe(
        lambda: (
            _filtered(_TOPIC_COVERAGE_COLUMNS, count="exact")
            .order("created_at", desc=True)
            .range(offset, offset + limit - 1)
            .execute()
        ),
        default=None,
    )
    total_count = getattr(resp, "count", None)
    raw = list(getattr(resp, "data", None) or [])
    if total_count is None:
        # Legacy test stubs treat `.range()`/`count` as no-ops; emulate the
        # window so their fixtures keep exercising the mapping below.
        page = raw[offset : offset + limit]
    else:
        page = raw

    topic_ids = list({r.get("topic_id") for r in page if r.get("topic_id")})
    exam_ids = list({r.get("exam_id") for r in page if r.get("exam_id")})
    topics_by_id: dict[str, dict[str, Any]] = {}
    subjects_by_id: dict[str, dict[str, Any]] = {}
    exams_by_id: dict[str, dict[str, Any]] = {}
    if topic_ids:
        topic_rows = _safe(
            lambda: (
                sb.table("topics")
                .select("id, name, slug, subject_id")
                .in_("id", topic_ids)
                .limit(2000)
                .execute()
                .data
            ),
            default=[],
        ) or []
        topics_by_id = {t["id"]: t for t in topic_rows if t.get("id")}
        subject_ids = list(
            {t.get("subject_id") for t in topics_by_id.values() if t.get("subject_id")}
        )
        if subject_ids:
            subj_rows = _safe(
                lambda: (
                    sb.table("subjects")
                    .select("id, name")
                    .in_("id", subject_ids)
                    .limit(500)
                    .execute()
                    .data
                ),
                default=[],
            ) or []
            subjects_by_id = {s["id"]: s for s in subj_rows if s.get("id")}
    if exam_ids:
        exam_rows = _safe(
            lambda: (
                sb.table("exams")
                .select("id, slug, name")
                .in_("id", exam_ids)
                .limit(500)
                .execute()
                .data
            ),
            default=[],
        ) or []
        exams_by_id = {e["id"]: e for e in exam_rows if e.get("id")}

    items: list[dict[str, Any]] = []
    for r in page:
        topic = topics_by_id.get(r.get("topic_id")) or {}
        subject = subjects_by_id.get(topic.get("subject_id")) or {}
        exam = exams_by_id.get(r.get("exam_id")) or {}
        meta = r.get("metadata") if isinstance(r.get("metadata"), dict) else {}
        items.append(
            {
                "id": r.get("id"),
                "exam_id": r.get("exam_id"),
                "exam": exam.get("name"),
                "exam_slug": exam.get("slug"),
                "exam_phase_id": r.get("exam_phase_id"),
                "phase": r.get("exam_phase_id"),
                "subject": subject.get("name"),
                "topic": topic.get("name"),
                "topic_id": r.get("topic_id"),
                "coverage_depth": r.get("coverage_depth"),
                "expected_difficulty": r.get("expected_difficulty"),
                "priority_score": r.get("exam_priority_score"),
                "high_yield": bool(r.get("is_high_yield")),
                "confidence_score": r.get("confidence_score"),
                "evidence_count": meta.get("evidence_count", 0),
                "source_basis": r.get("source_basis"),
                "status": r.get("reviewer_status"),
                "reviewed_at": r.get("reviewed_at"),
            }
        )
    # `count` keeps its historical meaning — the number of rows the read had
    # walked through, i.e. `offset + len(page)`, which is what the old
    # `len(rows)` evaluated to whenever the server cap was not hit. Callers
    # that want a real total read `total_count` (added here, not repurposed).
    walked = offset + len(page)
    return {
        "items": items,
        "count": walked,
        "total_count": total_count if total_count is not None else walked,
    }


# ─── 3c. Topic coverage lifecycle review ──────────────────────────────────
class CoverageReviewBody(BaseModel):
    reviewer_status: str = Field(
        ..., pattern="^(draft|pending_review|reviewed|locked|rejected)$"
    )
    # Optional; required by the DB RPC only for the locked->reviewed reopen
    # transition (competition-metrics review, migration 216). Other callers
    # of this shared body (e.g. /topic-coverage/{id}/review) may omit it.
    reviewer_notes: str | None = None


@router.patch("/topic-coverage/{row_id}/review")
def review_topic_coverage(
    row_id: str,
    body: CoverageReviewBody = Body(...),
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Move an ``exam_topic_coverage`` row through its review lifecycle.

    Lifecycle: ``draft → pending_review → reviewed → locked → rejected``.
    Only ``locked`` rows are planner-ready — ``locked_topic_coverage`` in
    the Study OS mission-control path consumes nothing else. Transitions
    are operator-driven and any target state is allowed so a reviewer can
    walk a row back (e.g. ``locked → reviewed``).
    """
    sb = get_supabase_admin()
    patch: dict[str, Any] = {
        "reviewer_status": body.reviewer_status,
        "reviewed_by": admin.get("id"),
        "reviewed_at": _now_iso(),
    }
    updated = _safe(
        lambda: (
            sb.table("exam_topic_coverage")
            .update(patch)
            .eq("id", row_id)
            .execute()
            .data
        ),
        default=None,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Coverage row not found")
    # Invalidate the per-exam intelligence cache so the next mission-
    # control call rebuilds with the updated review status.
    invalidate_per_exam_intelligence()
    return updated[0]


# ─── 3d. Topic coverage data-field edit (admin-only) ──────────────────────
class CoverageEditBody(BaseModel):
    # The notes column on ``exam_topic_coverage`` is named ``review_notes``
    # (migration 030, line 117) — code previously drifted to ``reviewer_notes``
    # and the resulting 42703 was being silently swallowed. ``extra="forbid"``
    # makes the legacy name return a clean 422 instead of a silent drop so a
    # future regression surfaces immediately.
    model_config = ConfigDict(extra="forbid")

    coverage_depth: str | None = Field(default=None, max_length=64)
    expected_difficulty: str | None = Field(default=None, max_length=64)
    exam_priority_score: float | None = Field(default=None, ge=0, le=100)
    is_high_yield: bool | None = None
    confidence_score: float | None = Field(default=None, ge=0, le=1)
    source_basis: str | None = Field(default=None, max_length=128)
    review_notes: str | None = Field(default=None, max_length=500)
    # COV-RESECT-1 W3: placement is edited in place. ``phase_id`` maps to the
    # ``exam_phase_id`` column. ``exam_cycle_id`` is never written here.
    phase_id: UUID | None = None
    section_id: UUID | None = None


def _placement_error(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code, "message": message})


def _one_row(sb, table: str, columns: str, row_id: str, op: str) -> dict[str, Any] | None:
    """Read one row by id; a failed read is a 502, never a silent miss."""
    try:
        rows = sb.table(table).select(columns).eq("id", row_id).limit(1).execute().data or []
    except Exception as exc:  # noqa: BLE001
        logger.warning("%s failed: %s", op, exc)
        raise HTTPException(status_code=502, detail=f"{op} failed") from exc
    return rows[0] if rows else None


def _resolve_placement(sb, row: dict[str, Any], body: CoverageEditBody) -> dict[str, Any]:
    """Validate a placement change and return the ``{exam_phase_id, section_id}``
    patch. Raises a named 422 (409 for a duplicate) on any mismatch.
    """
    phase_id = str(body.phase_id) if body.phase_id is not None else None
    section_id = str(body.section_id) if body.section_id is not None else None
    patch: dict[str, Any] = {}
    target_phase = row.get("exam_phase_id")

    if phase_id is not None:
        phase = _one_row(sb, "exam_phases", "id, exam_id, exam_cycle_id", phase_id,
                         "exam_phases.select_for_placement")
        if phase is None:
            raise _placement_error(422, "phase_not_found", f"exam phase {phase_id} does not exist")
        if str(phase.get("exam_id")) != str(row.get("exam_id")):
            raise _placement_error(422, "phase_wrong_exam",
                                   f"exam phase {phase_id} is not a phase of this row's exam")
        if row.get("exam_cycle_id") and str(phase.get("exam_cycle_id")) != str(row.get("exam_cycle_id")):
            raise _placement_error(422, "phase_wrong_cycle",
                                   f"exam phase {phase_id} is not on this row's exam cycle")
        patch["exam_phase_id"] = phase_id
        target_phase = phase_id

    if section_id is not None:
        section = _one_row(sb, "exam_phase_sections", "id, exam_phase_id", section_id,
                           "exam_phase_sections.select_for_placement")
        if section is None:
            raise _placement_error(422, "section_not_found", f"section {section_id} does not exist")
        section_phase = str(section.get("exam_phase_id"))
        if phase_id is None:
            if not row.get("exam_phase_id") or section_phase != str(row.get("exam_phase_id")):
                raise _placement_error(422, "phase_required",
                                       "section_id needs phase_id unless the section is on the row's current phase")
        elif section_phase != phase_id:
            raise _placement_error(422, "section_wrong_phase",
                                   f"section {section_id} is not a section of phase {phase_id}")
        patch["section_id"] = section_id
    elif phase_id is not None and row.get("section_id"):
        # Moving the phase must not leave the row on another phase's section.
        current = _one_row(sb, "exam_phase_sections", "id, exam_phase_id", str(row["section_id"]),
                           "exam_phase_sections.select_for_placement")
        if current is None or str(current.get("exam_phase_id")) != phase_id:
            raise _placement_error(422, "section_wrong_phase",
                                   "the row's current section is not on the new phase; pass section_id")

    if target_phase and str(target_phase) != str(row.get("exam_phase_id") or ""):
        # One row per (exam, cycle, phase, topic): refuse a move onto a taken slot
        # rather than surface the unique-index violation as a generic failure.
        try:
            q = (sb.table("exam_topic_coverage").select("id")
                 .eq("exam_id", row.get("exam_id"))
                 .eq("exam_phase_id", str(target_phase))
                 .eq("topic_id", row.get("topic_id")))
            q = q.eq("exam_cycle_id", row["exam_cycle_id"]) if row.get("exam_cycle_id") \
                else q.is_("exam_cycle_id", None)
            clash = [r for r in (q.execute().data or []) if str(r.get("id")) != str(row.get("id"))]
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=502, detail="exam_topic_coverage.select_clash failed") from exc
        if clash:
            raise _placement_error(409, "placement_conflict",
                                   f"coverage row {clash[0].get('id')} already holds this topic on that phase")
    return patch


@router.patch("/topic-coverage/{row_id}")
def edit_topic_coverage(
    row_id: str,
    body: CoverageEditBody = Body(...),
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Edit a coverage row's intelligence fields without changing lifecycle.

    Lifecycle moves (``draft``/``pending_review``/``reviewed``/``locked``/
    ``rejected``) use ``PATCH /topic-coverage/{id}/review``. This endpoint
    is for the underlying intelligence fields the reviewer is grading.
    Records the reviewer id and ``reviewed_at`` so the lock audit trail
    stays meaningful even when the lifecycle bit isn't moving.
    """
    sb = get_supabase_admin()
    patch: dict[str, Any] = body.model_dump(
        exclude_unset=True, exclude_none=True, exclude={"phase_id", "section_id"}
    )
    old_placement: dict[str, Any] | None = None
    new_placement: dict[str, Any] | None = None
    if body.phase_id is not None or body.section_id is not None:
        row = _one_row(
            sb, "exam_topic_coverage",
            "id, exam_id, exam_cycle_id, exam_phase_id, section_id, topic_id",
            row_id, "exam_topic_coverage.select_for_placement",
        )
        if row is None:
            raise HTTPException(status_code=404, detail="Coverage row not found")
        placement = _resolve_placement(sb, row, body)
        old_placement = {"exam_phase_id": row.get("exam_phase_id"), "section_id": row.get("section_id")}
        new_placement = {**old_placement, **placement}
        if new_placement != old_placement:
            patch.update(placement)
        else:
            old_placement = new_placement = None
    if not patch:
        if body.phase_id is not None or body.section_id is not None:
            # Placement already as asked and nothing else to change: idempotent.
            row = _one_row(sb, "exam_topic_coverage", "*", row_id, "exam_topic_coverage.select")
            if row is None:
                raise HTTPException(status_code=404, detail="Coverage row not found")
            return row
        raise HTTPException(status_code=400, detail="No fields to update")
    patch["reviewed_by"] = admin.get("id")
    patch["reviewed_at"] = _now_iso()
    updated = _safe(
        lambda: (
            sb.table("exam_topic_coverage")
            .update(patch)
            .eq("id", row_id)
            .execute()
            .data
        ),
        default=None,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Coverage row not found")
    if new_placement is not None:
        _audit(
            sb, admin, "exam_topic_coverage.placement_edit",
            entity_type="exam_topic_coverage", entity_id=row_id,
            old_value=old_placement, new_value=new_placement,
        )
    invalidate_per_exam_intelligence()
    return updated[0]


# ─── 4. Mark review status ────────────────────────────────────────────────
class ReviewBody(BaseModel):
    reviewer_status: str = Field(..., pattern="^(pending|verified|rejected|needs_correction)$")
    reviewer_notes: str | None = Field(default=None, max_length=500)


@router.patch("/items/{kind}/{row_id}/review")
def review_item(
    kind: str,
    row_id: str,
    body: ReviewBody = Body(...),
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    if kind not in _REVIEWABLE:
        raise HTTPException(status_code=400, detail=f"Unknown kind: {kind}")
    cfg = _REVIEWABLE[kind]
    sb = get_supabase_admin()

    # pyq_question reviews are atomic: a single RPC updates the question row and
    # cascades reviewer_status to every child pyq_options row in one transaction.
    if kind == "pyq_question":
        result = _safe(
            lambda: sb.rpc("update_pyq_question_review_atomic", {
                "p_question_id": row_id,
                "p_reviewer_status": body.reviewer_status,
                "p_reviewed_by": admin.get("id"),
                "p_reviewed_at": _now_iso(),
            }).execute().data,
            default=None,
        )
        if not result:
            raise HTTPException(status_code=404, detail="Row not found")
        invalidate_per_exam_intelligence()
        return result.get("question", result)

    patch: dict[str, Any] = {
        "reviewer_status": body.reviewer_status,
        "reviewed_by": admin.get("id"),
        "reviewed_at": _now_iso(),
    }
    if cfg.get("supports_notes") and body.reviewer_notes is not None:
        patch["reviewer_notes"] = body.reviewer_notes

    updated = _safe(
        lambda: sb.table(cfg["table"]).update(patch).eq("id", row_id).execute().data,
        default=None,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Row not found")
    # A review moves a row in or out of the verified set every learner read
    # (and the cached exam summary) is built from.
    invalidate_per_exam_intelligence()
    return updated[0]


# ─── 5. Competition Intelligence (exam_competition_metrics) ───────────────
_COMPETITION_COLUMNS = (
    "id, exam_id, exam_cycle_id, exam_phase_id, vacancy_total, "
    "vacancy_by_category, applicant_count, selection_ratio, cutoff_trend, "
    "difficulty_trend, cutoff_by_category, difficulty_assessment, metric_kind, "
    "breakdown_complete, is_current_published, version_no, "
    "competition_pressure_score, source_basis, "
    "confidence_score, evidence_count, reviewer_status, reviewed_at, "
    "reviewer_notes, metadata, created_at"
)


class CompetitionEvidenceBody(BaseModel):
    claim_field: str = Field(
        ...,
        pattern="^(vacancy_total|vacancy_by_category|cutoff_by_category|difficulty_assessment|competition_pressure_score)$",
    )
    reservation_category_code: str | None = None
    evidence_kind: str = Field(
        ...,
        pattern="^(official_notification|official_result|official_statistics|corrigendum|official_page|reviewed_analysis)$",
    )
    evidence_role: str = Field(default="primary", pattern="^(primary|supporting)$")
    source_id: str | None = None
    document_asset_id: str | None = None
    evidence_url: str | None = None
    source_label: str | None = None
    source_page: int | None = Field(default=None, ge=1)
    source_excerpt: str | None = None
    claim_value: dict[str, Any]


@router.post("/competition-metrics/{row_id}/evidence")
def attach_competition_metric_evidence(
    row_id: str,
    body: CompetitionEvidenceBody = Body(...),
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Attach evidence to a working (draft/pending_review) competition-metric
    revision. Evidence is append-only and immutable once the parent is
    published (migration 216 trigger blocks INSERT on a published parent)."""
    sb = get_supabase_admin()
    metric = _safe(
        lambda: sb.table("exam_competition_metrics").select("id, reviewer_status").eq("id", row_id).limit(1).execute().data,
        default=[],
    ) or []
    if not metric:
        raise HTTPException(status_code=404, detail="Competition metric not found")
    if metric[0].get("reviewer_status") in ("reviewed", "locked"):
        raise HTTPException(status_code=409, detail="Cannot attach evidence to a published metric row")

    category_id = None
    if body.reservation_category_code:
        cat = _safe(
            lambda: sb.table("reservation_categories").select("id").eq("code", body.reservation_category_code).limit(1).execute().data,
            default=[],
        ) or []
        if not cat:
            raise HTTPException(status_code=422, detail=f"Unknown reservation category code {body.reservation_category_code!r}")
        category_id = cat[0]["id"]

    if body.claim_field in ("vacancy_by_category", "cutoff_by_category") and not category_id:
        raise HTTPException(status_code=422, detail=f"{body.claim_field} evidence requires reservation_category_code")
    if body.claim_field in ("vacancy_total", "difficulty_assessment", "competition_pressure_score") and category_id:
        raise HTTPException(status_code=422, detail=f"{body.claim_field} evidence must not set a reservation category")
    if not any([body.source_id, body.document_asset_id, body.evidence_url]):
        raise HTTPException(status_code=422, detail="At least one of source_id, document_asset_id, evidence_url is required")

    # evidence_key is NOT computed here — the DB trigger
    # (_ecme_compute_evidence_key, migration 216) unconditionally overwrites
    # whatever is sent with its own canonical server-side digest, so
    # evidence_key authority lives entirely in the database, not the caller.
    row = {
        "metric_id": row_id,
        "claim_field": body.claim_field,
        "reservation_category_id": category_id,
        "evidence_kind": body.evidence_kind,
        "evidence_role": body.evidence_role,
        "source_id": body.source_id,
        "document_asset_id": body.document_asset_id,
        "evidence_url": body.evidence_url,
        "source_label": body.source_label,
        "source_page": body.source_page,
        "source_excerpt": body.source_excerpt,
        "claim_value": body.claim_value,
        "created_by": admin.get("id"),
    }
    try:
        inserted = sb.table("exam_competition_metric_evidence").insert(row).execute().data or []
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=422, detail=f"Could not attach evidence: {exc}") from exc
    return {"ok": True, "row": inserted[0] if inserted else row}


@router.get("/competition-metrics/{row_id}/evidence")
def list_competition_metric_evidence(
    row_id: str,
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """List evidence attached to a competition-metric row (OD-9: the review
    surface must be able to display the evidence a promotion decision relies
    on, not just the row's own fields)."""
    sb = get_supabase_admin()
    rows = _safe(
        lambda: (
            sb.table("exam_competition_metric_evidence")
            .select(
                "id, metric_id, claim_field, reservation_category_id, evidence_kind, "
                "evidence_role, source_id, document_asset_id, evidence_url, source_label, "
                "source_page, source_excerpt, claim_value, captured_at, created_by, created_at"
            )
            .eq("metric_id", row_id)
            .order("created_at", desc=False)
            .limit(200)
            .execute()
            .data
        ),
        default=[],
    ) or []
    cat_ids = list({r.get("reservation_category_id") for r in rows if r.get("reservation_category_id")})
    cat_map: dict[str, str] = {}
    if cat_ids:
        cats = _safe(
            lambda: sb.table("reservation_categories").select("id, code").in_("id", cat_ids).execute().data,
            default=[],
        ) or []
        cat_map = {c["id"]: c["code"] for c in cats if c.get("id")}
    items = [{**r, "reservation_category_code": cat_map.get(r.get("reservation_category_id"))} for r in rows]
    return {"items": items, "count": len(items)}


def _exam_name_map(sb: Any, exam_ids: list[str]) -> dict[str, dict[str, Any]]:
    if not exam_ids:
        return {}
    rows = _safe(
        lambda: (
            sb.table("exams")
            .select("id, slug, name")
            .in_("id", exam_ids)
            .limit(500)
            .execute()
            .data
        ),
        default=[],
    ) or []
    return {e["id"]: e for e in rows if e.get("id")}


@router.get("/competition-metrics")
def list_competition_metrics(
    exam_id: str | None = Query(None),
    status: str = Query("all"),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0, le=10000),
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """List ``exam_competition_metrics`` rows for admin review.

    Only ``locked`` rows are planner-ready; the lifecycle mirrors
    ``exam_topic_coverage`` (draft → pending_review → reviewed → locked →
    rejected).
    """
    if status != "all" and status not in _COVERAGE_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid status filter")
    sb = get_supabase_admin()

    def _builder():
        q = sb.table("exam_competition_metrics").select(_COMPETITION_COLUMNS)
        if exam_id:
            q = q.eq("exam_id", exam_id)
        if status != "all":
            q = q.eq("reviewer_status", status)
        return q.order("created_at", desc=True).limit(limit + offset).execute().data

    rows = _safe(_builder, default=[]) or []
    page = rows[offset : offset + limit]
    exams_by_id = _exam_name_map(
        sb, list({r.get("exam_id") for r in page if r.get("exam_id")})
    )

    items = []
    for r in page:
        exam = exams_by_id.get(r.get("exam_id")) or {}
        items.append(
            {
                **r,
                "exam": exam.get("name"),
                "exam_slug": exam.get("slug"),
                "status": r.get("reviewer_status"),
            }
        )
    return {"items": items, "count": len(rows)}


@router.patch("/competition-metrics/{row_id}/review")
def review_competition_metric(
    row_id: str,
    body: CoverageReviewBody = Body(...),
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Move an ``exam_competition_metrics`` row through its lifecycle.

    Lifecycle: ``draft → pending_review → reviewed → locked``, ``→ rejected``,
    ``locked → reviewed`` (reopen; reviewer_notes required). Enforced
    atomically by ``cms_review_competition_metric`` (migration 216) — the
    transition matrix, CAS, evidence/vacancy-sum validation, and the
    current-published supersession are all inside one DB transaction so a
    direct service-role UPDATE cannot bypass them (the published-parent
    trigger backstops this even if this endpoint is skipped entirely).
    Only ``reviewed``/``locked`` rows (locked preferred) are read by
    ``competition_context`` in Study OS.
    """
    sb = get_supabase_admin()
    existing = _safe(
        lambda: (
            sb.table("exam_competition_metrics")
            .select("id, reviewer_status")
            .eq("id", row_id)
            .limit(1)
            .execute()
            .data
        ),
        default=[],
    ) or []
    if not existing:
        raise HTTPException(status_code=404, detail="Competition metric not found")
    current_status = existing[0].get("reviewer_status")
    new_status = body.reviewer_status

    try:
        result = sb.rpc(
            "cms_review_competition_metric",
            {
                "p_metric_id": row_id,
                "p_expected_status": current_status,
                "p_new_status": new_status,
                "p_reviewer_notes": body.reviewer_notes,
                "p_actor_user_id": admin.get("id"),
                "p_actor_email": admin.get("email"),
            },
        ).execute()
    except Exception as exc:  # noqa: BLE001
        msg = str(exc)
        msg_lower = msg.lower()
        if "concurrent_modification" in msg_lower:
            raise HTTPException(
                status_code=409,
                detail="competition metric was modified concurrently — refresh and retry",
            ) from exc
        if any(
            tok in msg_lower
            for tok in (
                "transition_not_allowed",
                "invalid_target_status",
                "invalid_reviewer_notes",
                "missing_actor_id",
                "model_generated_requires_evidence",
                "missing_or_stale_evidence",
                "missing_evidence",
                "vacancy_sum_exceeds_total",
                "vacancy_sum_incomplete",
            )
        ):
            raise HTTPException(status_code=422, detail=msg) from exc
        if "not_found" in msg_lower:
            raise HTTPException(status_code=404, detail=msg) from exc
        logger.error(
            "cms_review_competition_metric RPC failed; no status change recorded",
            extra={"metric_id": row_id, "error": msg},
        )
        raise HTTPException(
            status_code=500,
            detail="Review transaction failed; no status change recorded.",
        ) from exc

    data = result.data or {}
    invalidate_per_exam_intelligence()
    return {
        "ok": True,
        "row_id": row_id,
        "prev_status": current_status,
        "new_status": new_status,
        "audit_id": data.get("audit_id"),
    }


class ReopenForEditBody(BaseModel):
    reviewer_notes: str = Field(..., min_length=1)


@router.post("/competition-metrics/{row_id}/reopen-for-edit")
def reopen_competition_metric_for_edit(
    row_id: str,
    body: ReopenForEditBody = Body(...),
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Clone a published (reviewed/locked) row into a new draft revision.

    The published row is never mutated in place (OD-7) — it stays
    aspirant-visible and current until the cloned draft is promoted back
    through the lifecycle. Notes are required for audit.
    """
    sb = get_supabase_admin()
    try:
        result = sb.rpc(
            "cms_reopen_competition_metric_for_edit",
            {
                "p_metric_id": row_id,
                "p_reviewer_notes": body.reviewer_notes,
                "p_actor_user_id": admin.get("id"),
                "p_actor_email": admin.get("email"),
            },
        ).execute()
    except Exception as exc:  # noqa: BLE001
        msg = str(exc)
        msg_lower = msg.lower()
        if "not_found" in msg_lower:
            raise HTTPException(status_code=404, detail=msg) from exc
        if "not_published" in msg_lower or "invalid_reviewer_notes" in msg_lower:
            raise HTTPException(status_code=422, detail=msg) from exc
        logger.error(
            "cms_reopen_competition_metric_for_edit RPC failed",
            extra={"metric_id": row_id, "error": msg},
        )
        raise HTTPException(status_code=500, detail="Reopen-for-edit failed.") from exc

    row = result.data or {}
    return {"ok": True, "draft": row}


# ─── 5.1 Applied-vs-Appeared candidate counts (exam_candidate_counts,
# migration 219, J3 PR 2) ───────────────────────────────────────────────
_CANDIDATE_COUNT_COLUMNS = (
    "id, exam_id, exam_cycle_id, exam_phase_id, scope_kind, count_type, "
    "reservation_category_id, count_value, is_current_published, version_no, "
    "source_basis, confidence_score, reviewer_status, reviewed_at, "
    "reviewer_notes, metadata, created_at"
)


class CandidateCountEvidenceBody(BaseModel):
    evidence_kind: str = Field(
        ...,
        pattern="^(official_notification|official_result|official_statistics|corrigendum|official_page|reviewed_analysis)$",
    )
    evidence_role: str = Field(default="primary", pattern="^(primary|supporting)$")
    source_id: str | None = None
    document_asset_id: str | None = None
    evidence_url: str | None = None
    source_label: str | None = None
    source_page: int | None = Field(default=None, ge=1)
    source_excerpt: str | None = None
    claim_value: dict[str, Any]


@router.post("/candidate-counts/{row_id}/evidence")
def attach_candidate_count_evidence(
    row_id: str,
    body: CandidateCountEvidenceBody = Body(...),
    admin: dict = Depends(require_permission(MANAGE_PERM)),
) -> dict[str, Any]:
    """Attach evidence to a working (draft/pending_review) candidate-count
    revision (resolutions §4.1). Evidence is append-only and immutable once
    the parent is published (migration 219 trigger blocks INSERT on a
    published parent). The parent row IS the single claim — no claim_field
    or reservation_category_id on the evidence row."""
    sb = get_supabase_admin()
    count = _safe(
        lambda: sb.table("exam_candidate_counts").select("id, reviewer_status").eq("id", row_id).limit(1).execute().data,
        default=[],
    ) or []
    if not count:
        raise HTTPException(status_code=404, detail="Candidate count not found")
    if count[0].get("reviewer_status") in ("reviewed", "locked"):
        raise HTTPException(status_code=409, detail="Cannot attach evidence to a published candidate-count row")
    if not any([body.source_id, body.document_asset_id, body.evidence_url]):
        raise HTTPException(status_code=422, detail="At least one of source_id, document_asset_id, evidence_url is required")

    # evidence_key is NOT computed here — the DB trigger
    # (_ecce_compute_evidence_key, migration 219) unconditionally overwrites
    # whatever is sent with its own canonical server-side digest.
    row = {
        "count_id": row_id,
        "evidence_kind": body.evidence_kind,
        "evidence_role": body.evidence_role,
        "source_id": body.source_id,
        "document_asset_id": body.document_asset_id,
        "evidence_url": body.evidence_url,
        "source_label": body.source_label,
        "source_page": body.source_page,
        "source_excerpt": body.source_excerpt,
        "claim_value": body.claim_value,
        "created_by": admin.get("id"),
    }
    try:
        inserted = sb.table("exam_candidate_count_evidence").insert(row).execute().data or []
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=422, detail=f"Could not attach evidence: {exc}") from exc
    return {"ok": True, "row": inserted[0] if inserted else row}


@router.get("/candidate-counts/{row_id}/evidence")
def list_candidate_count_evidence(
    row_id: str,
    admin: dict = Depends(_manage_or_review),
) -> dict[str, Any]:
    """List evidence attached to a candidate-count row (review surface)."""
    sb = get_supabase_admin()
    rows = _safe(
        lambda: (
            sb.table("exam_candidate_count_evidence")
            .select(
                "id, count_id, evidence_kind, evidence_role, source_id, document_asset_id, "
                "evidence_url, source_label, source_page, source_excerpt, claim_value, "
                "captured_at, created_by, created_at"
            )
            .eq("count_id", row_id)
            .order("created_at", desc=False)
            .limit(200)
            .execute()
            .data
        ),
        default=[],
    ) or []
    return {"items": rows, "count": len(rows)}


@router.get("/candidate-counts")
def list_candidate_counts(
    exam_id: str | None = Query(None),
    exam_cycle_id: str | None = Query(None),
    status: str = Query("all"),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0, le=10000),
    _admin: dict = Depends(_manage_or_review),
) -> dict[str, Any]:
    """List ``exam_candidate_counts`` rows for admin review.

    Candidate counts are cycle-scoped facts; pass ``exam_cycle_id`` to scope
    the read server-side so the caller never has to rely on a client-side
    slice of an exam-wide top-N (which would drop current-cycle rows once an
    exam exceeds ``limit`` rows across all cycles)."""
    if status != "all" and status not in _COVERAGE_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid status filter")
    sb = get_supabase_admin()

    def _builder():
        q = sb.table("exam_candidate_counts").select(_CANDIDATE_COUNT_COLUMNS)
        if exam_id:
            q = q.eq("exam_id", exam_id)
        if exam_cycle_id:
            q = q.eq("exam_cycle_id", exam_cycle_id)
        if status != "all":
            q = q.eq("reviewer_status", status)
        return q.order("created_at", desc=True).limit(limit + offset).execute().data

    rows = _safe(_builder, default=[]) or []
    page = rows[offset : offset + limit]
    exams_by_id = _exam_name_map(
        sb, list({r.get("exam_id") for r in page if r.get("exam_id")})
    )

    items = []
    for r in page:
        exam = exams_by_id.get(r.get("exam_id")) or {}
        items.append(
            {
                **r,
                "exam": exam.get("name"),
                "exam_slug": exam.get("slug"),
                "status": r.get("reviewer_status"),
            }
        )
    return {"items": items, "count": len(rows)}


@router.patch("/candidate-counts/{row_id}/review")
def review_candidate_count(
    row_id: str,
    body: CoverageReviewBody = Body(...),
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Move an ``exam_candidate_counts`` row through its lifecycle.

    Lifecycle: ``draft -> pending_review -> reviewed -> locked``, ``-> rejected``,
    ``locked -> reviewed`` (reopen; reviewer_notes required). Enforced
    atomically by ``cms_review_candidate_count`` (migration 219) — the
    transition matrix, CAS, evidence claim-value-match validation, and the
    current-published supersession are all inside one DB transaction.
    Publishing a candidate count flips the ratio denominator used by
    ``competition.py`` / ``competition_context.py`` (resolutions §1.2 PR-2
    atomic switch), so the per-exam cache is invalidated the same way a
    competition-metric review does.
    """
    sb = get_supabase_admin()
    existing = _safe(
        lambda: (
            sb.table("exam_candidate_counts")
            .select("id, reviewer_status")
            .eq("id", row_id)
            .limit(1)
            .execute()
            .data
        ),
        default=[],
    ) or []
    if not existing:
        raise HTTPException(status_code=404, detail="Candidate count not found")
    current_status = existing[0].get("reviewer_status")
    new_status = body.reviewer_status

    try:
        result = sb.rpc(
            "cms_review_candidate_count",
            {
                "p_count_id": row_id,
                "p_expected_status": current_status,
                "p_new_status": new_status,
                "p_reviewer_notes": body.reviewer_notes,
                "p_actor_user_id": admin.get("id"),
                "p_actor_email": admin.get("email"),
            },
        ).execute()
    except Exception as exc:  # noqa: BLE001
        msg = str(exc)
        msg_lower = msg.lower()
        if "concurrent_modification" in msg_lower:
            raise HTTPException(
                status_code=409,
                detail="candidate count was modified concurrently — refresh and retry",
            ) from exc
        if any(
            tok in msg_lower
            for tok in (
                "transition_not_allowed",
                "invalid_target_status",
                "invalid_reviewer_notes",
                "missing_actor_id",
                "model_generated_requires_evidence",
                "missing_or_stale_evidence",
            )
        ):
            raise HTTPException(status_code=422, detail=msg) from exc
        if "not_found" in msg_lower:
            raise HTTPException(status_code=404, detail=msg) from exc
        logger.error(
            "cms_review_candidate_count RPC failed; no status change recorded",
            extra={"count_id": row_id, "error": msg},
        )
        raise HTTPException(
            status_code=500,
            detail="Review transaction failed; no status change recorded.",
        ) from exc

    data = result.data or {}
    invalidate_per_exam_intelligence()
    return {
        "ok": True,
        "row_id": row_id,
        "prev_status": current_status,
        "new_status": new_status,
        "audit_id": data.get("audit_id"),
    }


@router.post("/candidate-counts/{row_id}/reopen-for-edit")
def reopen_candidate_count_for_edit(
    row_id: str,
    body: ReopenForEditBody = Body(...),
    admin: dict = Depends(require_permission(MANAGE_PERM)),
) -> dict[str, Any]:
    """Clone a published (reviewed/locked) candidate-count row into a new
    draft revision. The published row is never mutated in place (OD-7)."""
    sb = get_supabase_admin()
    try:
        result = sb.rpc(
            "cms_reopen_candidate_count_for_edit",
            {
                "p_count_id": row_id,
                "p_reviewer_notes": body.reviewer_notes,
                "p_actor_user_id": admin.get("id"),
                "p_actor_email": admin.get("email"),
            },
        ).execute()
    except Exception as exc:  # noqa: BLE001
        msg = str(exc)
        msg_lower = msg.lower()
        if "not_found" in msg_lower:
            raise HTTPException(status_code=404, detail=msg) from exc
        if "not_published" in msg_lower or "invalid_reviewer_notes" in msg_lower:
            raise HTTPException(status_code=422, detail=msg) from exc
        logger.error(
            "cms_reopen_candidate_count_for_edit RPC failed",
            extra={"count_id": row_id, "error": msg},
        )
        raise HTTPException(status_code=500, detail="Reopen-for-edit failed.") from exc

    row = result.data or {}
    return {"ok": True, "draft": row}


# ─── 6. Policy / Update Intelligence (exam_policy_updates) ────────────────
_POLICY_COLUMNS = (
    "id, exam_id, exam_cycle_id, source_id, update_type, title, summary, "
    "source_url, source_type, claim_status, reviewer_status, affects_plan, "
    "affects_deadline, affects_eligibility, affects_documents, "
    "affects_syllabus, affects_vacancy, change_summary, published_at, "
    "effective_from, reviewed_at, reviewer_notes, created_at"
)
_POLICY_SOURCE_TYPES = ("official", "aggregator", "research", "opportunity", "unknown")


@router.get("/policy-updates")
def list_policy_updates(
    exam_id: str | None = Query(None),
    status: str = Query("all"),
    source_type: str = Query("all"),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0, le=10000),
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """List ``exam_policy_updates`` rows for admin review.

    Two axes are surfaced: ``reviewer_status`` (operator workflow) and
    ``source_type`` (trust origin). Only verified official rows ever reach
    the planner; non-official rows are discovery-only.
    """
    if status != "all" and status not in _ALLOWED_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid status filter")
    if source_type != "all" and source_type not in _POLICY_SOURCE_TYPES:
        raise HTTPException(status_code=400, detail="Invalid source_type filter")
    sb = get_supabase_admin()

    def _builder():
        q = sb.table("exam_policy_updates").select(_POLICY_COLUMNS)
        if exam_id:
            q = q.eq("exam_id", exam_id)
        if status != "all":
            q = q.eq("reviewer_status", status)
        if source_type != "all":
            q = q.eq("source_type", source_type)
        return q.order("created_at", desc=True).limit(limit + offset).execute().data

    rows = _safe(_builder, default=[]) or []
    page = rows[offset : offset + limit]
    exams_by_id = _exam_name_map(
        sb, list({r.get("exam_id") for r in page if r.get("exam_id")})
    )

    items = []
    for r in page:
        exam = exams_by_id.get(r.get("exam_id")) or {}
        items.append(
            {
                **r,
                "exam": exam.get("name"),
                "exam_slug": exam.get("slug"),
                "status": r.get("reviewer_status"),
            }
        )
    return {"items": items, "count": len(rows)}


_POLICY_AFFECT_FLAGS = (
    "affects_plan", "affects_deadline", "affects_eligibility",
    "affects_documents", "affects_syllabus", "affects_vacancy",
)


class PolicyUpdateReviewBody(BaseModel):
    reviewer_status: str = Field(
        ..., pattern="^(pending|verified|rejected|needs_correction)$"
    )
    reviewer_notes: str | None = Field(default=None, max_length=500)
    # F5: optional correction-request payload. When an operator disputes one
    # or more of the immutable affects_* flags, the caller sends the disputed
    # flag names alongside a reviewer_notes reason. This never edits the
    # flags themselves (DB check-constraint immutability is preserved) — it
    # only records the dispute as an auditable admin_audit_logs entry and
    # moves reviewer_status to needs_correction so the row surfaces for a
    # cms-permission operator to investigate and correct out-of-band.
    disputed_flags: list[str] | None = Field(default=None)


@router.patch("/policy-updates/{row_id}/review")
def review_policy_update(
    row_id: str,
    body: PolicyUpdateReviewBody = Body(...),
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Move an ``exam_policy_updates`` row through operator review.

    Only ``source_type='official'`` rows that reach ``verified`` are read
    by ``policy_update_context`` as plan-affecting; everything else stays
    discovery-only. This endpoint never flips ``affects_*`` flags — those
    are set when the row is created and gated by a DB check constraint.

    F5 correction-request path: when ``disputed_flags`` is supplied, the
    request must target ``needs_correction`` and carry a reviewer_notes
    reason of at least 8 characters; the flags named must be real affects_*
    columns. The flags are never modified here — this only creates an
    auditable correction-request record (admin_audit_logs) that a
    cms-permission operator resolves in Advanced Repair.
    """
    if body.disputed_flags is not None:
        unknown = [f for f in body.disputed_flags if f not in _POLICY_AFFECT_FLAGS]
        if unknown:
            raise HTTPException(
                status_code=422,
                detail=f"Unknown affects_* flag(s): {unknown}",
            )
        if not body.disputed_flags:
            raise HTTPException(status_code=422, detail="disputed_flags must not be empty")
        if body.reviewer_status != "needs_correction":
            raise HTTPException(
                status_code=422,
                detail="A correction request must set reviewer_status=needs_correction",
            )
        if not body.reviewer_notes or len(body.reviewer_notes.strip()) < 8:
            raise HTTPException(
                status_code=422,
                detail="A correction request requires reviewer_notes of at least 8 characters",
            )

    sb = get_supabase_admin()
    existing_rows = _safe(
        lambda: (
            sb.table("exam_policy_updates").select("*").eq("id", row_id).limit(1).execute().data
        ),
        default=[],
    ) or []
    existing = existing_rows[0] if existing_rows else None
    if not existing:
        raise HTTPException(status_code=404, detail="Policy update not found")

    patch: dict[str, Any] = {
        "reviewer_status": body.reviewer_status,
        "reviewed_by": admin.get("id"),
        "reviewed_at": _now_iso(),
        "updated_at": _now_iso(),
    }
    if body.reviewer_notes is not None:
        patch["reviewer_notes"] = body.reviewer_notes

    updated = _safe(
        lambda: (
            sb.table("exam_policy_updates")
            .update(patch)
            .eq("id", row_id)
            .execute()
            .data
        ),
        default=None,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Policy update not found")
    if body.disputed_flags:
        _audit(
            sb, admin, "exam_intel.review.policy_update.correction_requested",
            entity_type="exam_policy_update", entity_id=row_id,
            new_value={
                "disputed_flags": body.disputed_flags,
                "reviewer_notes": body.reviewer_notes,
                "flag_values_at_request": {
                    k: existing.get(k) for k in _POLICY_AFFECT_FLAGS
                },
            },
            notes="F5 correction request — affects_* flags remain immutable pending cms review",
        )
    invalidate_per_exam_intelligence()
    return updated[0]


# ─── 7. Plan Impact (before/after diff of locking a coverage row) ─────────
@router.get("/plan-impact/{coverage_id}")
def get_plan_impact(
    coverage_id: str,
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Return the before/after planner-ranking diff of locking a coverage row.

    Deterministic and read-only — see ``app/study_os/plan_impact.py``.
    """
    sb = get_supabase_admin()
    impact = _safe(lambda: compute_plan_impact(sb, coverage_id), default=None)
    if impact is None:
        raise HTTPException(status_code=500, detail="Plan impact computation failed")
    if not impact.get("available"):
        raise HTTPException(status_code=404, detail="Coverage row not found")
    return impact


class PlanImpactDecisionBody(BaseModel):
    decision: str = Field(..., pattern="^(hold|stage|approve)$")
    notes: str | None = Field(default=None, max_length=500)


@router.post("/plan-impact/{coverage_id}/decision")
def post_plan_impact_decision(
    coverage_id: str,
    body: PlanImpactDecisionBody = Body(...),
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Record a hold / stage / approve rollout-gate decision for a coverage row.

    The impact snapshot is recomputed server-side before it is stored, so
    ``impact_summary`` always reflects the real diff at decision time. This
    endpoint records intent only — it does not lock the coverage row.
    """
    sb = get_supabase_admin()
    row = _safe(
        lambda: record_plan_impact_decision(
            sb,
            coverage_id,
            decision=body.decision,
            admin_id=admin.get("id"),
            notes=body.notes,
        ),
        default=None,
    )
    if row is None:
        raise HTTPException(
            status_code=404, detail="Coverage row not found or decision invalid"
        )
    return row


# ─── 7. Option-level analytics ─────────────────────────────────────────────
# Heuristic classifiers for "elimination-style" answers. Matched against a
# lowercased, trimmed option text; first matching marker wins. Order
# matters — multi-item subset patterns are checked before single "N only"
# so that "1 and 2 only" doesn't fall into the single bucket.
_ELIMINATION_MARKERS: list[tuple[str, str, re.Pattern[str]]] = [
    ("all_of_the_above", "All of the above", re.compile(r"^all\s+of\s+the\s+above\b")),
    ("none_of_the_above", "None of the above", re.compile(r"^none\s+of\s+the\s+above\b")),
    ("both_x_and_y", "Both X and Y", re.compile(r"^both\s+\S+\s+and\s+\S+\b")),
    ("neither_x_nor_y", "Neither X nor Y", re.compile(r"^neither\s+\S+\s+nor\s+\S+\b")),
    (
        "subset_only",
        "Combination only",
        re.compile(r"^\d+(\s*,\s*\d+)+\s+(only|and)\b|^\d+\s+and\s+\d+(\s+only)?\b"),
    ),
    ("single_only", "N only", re.compile(r"^\d+\s+only\b")),
]


def _option_group_key(opt: dict[str, Any]) -> str:
    """Pick the canonical group key for an option row.

    Prefers ``normalized_option_hash`` (populated by the ETL pipeline),
    then ``normalized_value``, then a lowercased ``option_text``. Returns
    an empty string for options with no usable text — those rows are
    dropped from the rollup.
    """
    hash_v = (opt.get("normalized_option_hash") or "").strip()
    if hash_v:
        return hash_v
    norm = (opt.get("normalized_value") or "").strip().lower()
    if norm:
        return norm
    return (opt.get("option_text") or "").strip().lower()


def _classify_elimination(text: str) -> tuple[str, str] | None:
    t = (text or "").strip().lower()
    if not t:
        return None
    for key, display, pattern in _ELIMINATION_MARKERS:
        if pattern.search(t):
            return key, display
    return None


def _fetch_option_universe(
    sb: Any, exam_id: str, topic_id: str | None = None
) -> tuple[list[dict[str, Any]], dict[str, int | None], dict[str, list[str]]]:
    """Return options for verified questions on an exam (optionally a topic).

    Returns ``(options, year_by_question, topics_by_question)`` so callers
    can roll up by year and topic without re-querying.
    """
    paper_rows = _safe(
        lambda: (
            sb.table("pyq_papers")
            .select("id, year")
            .eq("exam_id", exam_id)
            .limit(5000)
            .execute()
            .data
        ),
        default=[],
    ) or []
    if not paper_rows:
        return [], {}, {}
    paper_ids = [p["id"] for p in paper_rows if p.get("id")]
    year_by_paper: dict[str, int | None] = {
        p["id"]: p.get("year") for p in paper_rows if p.get("id")
    }

    question_rows = _safe(
        lambda: (
            in_chunks(paper_ids, lambda batch: (
                sb.table("pyq_questions")
                .select("id, pyq_paper_id, reviewer_status")
                .in_("pyq_paper_id", batch)
                .eq("reviewer_status", "verified")
                .limit(20000)
                .execute()
                .data
            ))
        ),
        default=[],
    ) or []
    question_ids = [q["id"] for q in question_rows if q.get("id")]
    year_by_question: dict[str, int | None] = {
        q["id"]: year_by_paper.get(q.get("pyq_paper_id"))
        for q in question_rows
        if q.get("id")
    }
    if not question_ids:
        return [], year_by_question, {}

    tag_rows = _safe(
        lambda: (
            in_chunks(question_ids, lambda batch: (
                sb.table("pyq_question_topic_tags")
                .select("question_id, topic_id, tag_role, reviewer_status")
                .in_("question_id", batch)
                .eq("reviewer_status", "verified")
                .limit(40000)
                .execute()
                .data
            ))
        ),
        default=[],
    ) or []
    topics_by_question: dict[str, list[str]] = {}
    for tr in tag_rows:
        qid = tr.get("question_id")
        tid = tr.get("topic_id")
        if not qid or not tid:
            continue
        topics_by_question.setdefault(qid, []).append(tid)

    if topic_id:
        question_ids = [
            qid for qid in question_ids if topic_id in topics_by_question.get(qid, [])
        ]
        if not question_ids:
            return [], year_by_question, topics_by_question

    options = _safe(
        lambda: (
            in_chunks(question_ids, lambda batch: (
                sb.table("pyq_options")
                .select(
                    "id, question_id, option_label, option_text, "
                    "normalized_option_hash, normalized_value, is_correct, "
                    "reviewer_status"
                )
                .in_("question_id", batch)
                .limit(80000)
                .execute()
                .data
            ))
        ),
        default=[],
    ) or []
    return options, year_by_question, topics_by_question


def _group_options(
    options: list[dict[str, Any]],
    year_by_question: dict[str, int | None],
    topics_by_question: dict[str, list[str]],
) -> list[dict[str, Any]]:
    groups: dict[str, dict[str, Any]] = {}
    for o in options:
        key = _option_group_key(o)
        if not key:
            continue
        qid = o.get("question_id")
        year = year_by_question.get(qid) if qid else None
        slot = groups.setdefault(
            key,
            {
                "normalized_value": (
                    o.get("normalized_value") or o.get("option_text") or ""
                ).strip(),
                "option_text_sample": o.get("option_text"),
                "occurrence_count": 0,
                "is_correct_count": 0,
                "is_wrong_count": 0,
                "first_seen_year": None,
                "last_seen_year": None,
                "sample_question_ids": [],
                "sample_option_ids": [],
                "topic_ids": set(),
            },
        )
        slot["occurrence_count"] += 1
        if o.get("is_correct"):
            slot["is_correct_count"] += 1
        else:
            slot["is_wrong_count"] += 1
        if year is not None:
            if slot["first_seen_year"] is None or year < slot["first_seen_year"]:
                slot["first_seen_year"] = year
            if slot["last_seen_year"] is None or year > slot["last_seen_year"]:
                slot["last_seen_year"] = year
        if qid and qid not in slot["sample_question_ids"] and len(slot["sample_question_ids"]) < 5:
            slot["sample_question_ids"].append(qid)
        oid = o.get("id")
        if oid and len(slot["sample_option_ids"]) < 5:
            slot["sample_option_ids"].append(oid)
        for tid in topics_by_question.get(qid or "", []):
            slot["topic_ids"].add(tid)
    out: list[dict[str, Any]] = []
    for key, slot in groups.items():
        slot["group_key"] = key
        slot["topic_ids"] = sorted(slot["topic_ids"])
        out.append(slot)
    return out


@router.get("/options/repetitions")
def list_option_repetitions(
    exam_id: str = Query(...),
    topic_id: str | None = Query(None),
    min_occurrences: int = Query(2, ge=1, le=50),
    correctness: str = Query("any", pattern="^(any|correct|wrong)$"),
    limit: int = Query(100, ge=1, le=500),
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Same option text recurring across verified questions in an exam.

    Computed live from ``pyq_options`` joined to verified questions in
    the given exam (and topic, if supplied). Falls back to a lowercased
    ``option_text`` when the ETL hash is unset — which is the seed case.
    """
    sb = get_supabase_admin()
    options, year_by_question, topics_by_question = _fetch_option_universe(
        sb, exam_id, topic_id
    )
    groups = _group_options(options, year_by_question, topics_by_question)
    if correctness == "correct":
        groups = [g for g in groups if g["is_correct_count"] > 0]
    elif correctness == "wrong":
        groups = [g for g in groups if g["is_wrong_count"] > 0]
    groups = [g for g in groups if g["occurrence_count"] >= min_occurrences]
    groups.sort(key=lambda g: (-g["occurrence_count"], g.get("normalized_value") or ""))
    return {
        "exam_id": exam_id,
        "topic_id": topic_id,
        "groups": groups[:limit],
        "total_groups": len(groups),
    }


@router.get("/options/traps")
def list_option_traps(
    exam_id: str = Query(...),
    topic_id: str | None = Query(None),
    min_occurrences: int = Query(2, ge=1, le=50),
    limit: int = Query(100, ge=1, le=500),
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Wrong-option repetitions ranked by a "trap score".

    Without attempt data we approximate trap-likelihood as
    ``wrong_count^2 / occurrence_count`` (i.e. how dominant the
    wrong-answer pattern is). Helpful for spotting distractors that
    examiners keep recycling.
    """
    sb = get_supabase_admin()
    options, year_by_question, topics_by_question = _fetch_option_universe(
        sb, exam_id, topic_id
    )
    groups = _group_options(options, year_by_question, topics_by_question)
    out: list[dict[str, Any]] = []
    for g in groups:
        if g["is_wrong_count"] < min_occurrences:
            continue
        denom = g["occurrence_count"] or 1
        g["trap_score"] = round((g["is_wrong_count"] ** 2) / denom, 3)
        out.append(g)
    out.sort(key=lambda g: (-g["trap_score"], -g["is_wrong_count"]))
    return {
        "exam_id": exam_id,
        "topic_id": topic_id,
        "groups": out[:limit],
        "total_groups": len(out),
    }


@router.get("/options/elimination-patterns")
def list_elimination_patterns(
    exam_id: str = Query(...),
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Counts of structural option markers used on verified questions.

    Buckets the option text into a small set of well-known elimination
    markers (``all_of_the_above``, ``none_of_the_above``, ``both_x_and_y``,
    ``neither_x_nor_y``, ``single_only``, ``subset_only``) and reports
    how often each appears and how often it ends up correct.
    """
    sb = get_supabase_admin()
    options, _years, _topics = _fetch_option_universe(sb, exam_id)
    counts: dict[str, dict[str, Any]] = {}
    for o in options:
        classified = _classify_elimination(o.get("option_text") or "")
        if not classified:
            continue
        key, display = classified
        slot = counts.setdefault(
            key,
            {
                "pattern": key,
                "display_text": display,
                "occurrence_count": 0,
                "correct_count": 0,
                "wrong_count": 0,
            },
        )
        slot["occurrence_count"] += 1
        if o.get("is_correct"):
            slot["correct_count"] += 1
        else:
            slot["wrong_count"] += 1
    out: list[dict[str, Any]] = []
    for slot in counts.values():
        total = slot["occurrence_count"] or 1
        slot["correct_rate"] = round(slot["correct_count"] / total, 3)
        out.append(slot)
    out.sort(key=lambda s: -s["occurrence_count"])
    return {"exam_id": exam_id, "patterns": out}


@router.post("/options/recompute")
def recompute_option_analytics(
    exam_id: str = Query(...),
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Materialise the live group/marker rollups into the persisted tables.

    Wipes existing ``pyq_option_repetitions`` + ``pyq_option_patterns``
    rows scoped to this exam, then re-inserts. Safe to run repeatedly.
    """
    sb = get_supabase_admin()
    options, year_by_question, topics_by_question = _fetch_option_universe(sb, exam_id)
    groups = _group_options(options, year_by_question, topics_by_question)

    rep_rows: list[dict[str, Any]] = []
    for g in groups:
        if g["occurrence_count"] < 2:
            continue
        topic_ids: list[str | None] = list(g["topic_ids"]) or [None]
        for tid in topic_ids:
            rep_rows.append(
                {
                    "exam_id": exam_id,
                    "topic_id": tid,
                    "option_hash": g["group_key"],
                    "normalized_value": g["normalized_value"],
                    "occurrence_count": g["occurrence_count"],
                    "first_seen_year": g["first_seen_year"],
                    "last_seen_year": g["last_seen_year"],
                    "examples": {"question_ids": g["sample_question_ids"]},
                    "metadata": {
                        "is_correct_count": g["is_correct_count"],
                        "is_wrong_count": g["is_wrong_count"],
                    },
                    "updated_at": _now_iso(),
                }
            )

    options_by_key: dict[str, list[dict[str, Any]]] = {}
    for o in options:
        k = _option_group_key(o)
        if k:
            options_by_key.setdefault(k, []).append(o)

    pattern_rows: list[dict[str, Any]] = []
    for g in groups:
        if g["occurrence_count"] < 2:
            continue
        for o in options_by_key.get(g["group_key"], []):
            primary_topic = (topics_by_question.get(o.get("question_id") or "", []) or [None])[0]
            pattern_type = "common_trap" if not o.get("is_correct") else "repeated_value"
            pattern_rows.append(
                {
                    "option_id": o["id"],
                    "topic_id": primary_topic,
                    "pattern_type": pattern_type,
                    "normalized_value": g["normalized_value"],
                    "confidence_score": min(0.95, 0.4 + 0.1 * g["occurrence_count"]),
                    "metadata": {
                        "group_key": g["group_key"],
                        "occurrence_count": g["occurrence_count"],
                    },
                }
            )
    for o in options:
        classified = _classify_elimination(o.get("option_text") or "")
        if not classified:
            continue
        key, _display = classified
        primary_topic = (topics_by_question.get(o.get("question_id") or "", []) or [None])[0]
        pattern_rows.append(
            {
                "option_id": o["id"],
                "topic_id": primary_topic,
                "pattern_type": "elimination_pattern",
                "normalized_value": o.get("option_text"),
                "confidence_score": 0.9,
                "metadata": {"marker": key},
            }
        )

    _safe(
        lambda: sb.table("pyq_option_repetitions")
        .delete()
        .eq("exam_id", exam_id)
        .execute()
        .data,
        default=[],
    )
    option_ids = [o["id"] for o in options if o.get("id")]
    if option_ids:
        _safe(
            lambda: in_chunks(option_ids, lambda batch: (
                sb.table("pyq_option_patterns")
                .delete()
                .in_("option_id", batch)
                .execute()
                .data
            )),
            default=[],
        )

    rep_inserted = 0
    if rep_rows:
        inserted = (
            _safe(
                lambda: sb.table("pyq_option_repetitions").insert(rep_rows).execute().data,
                default=[],
            )
            or []
        )
        rep_inserted = len(inserted)
    pat_inserted = 0
    if pattern_rows:
        inserted = (
            _safe(
                lambda: sb.table("pyq_option_patterns").insert(pattern_rows).execute().data,
                default=[],
            )
            or []
        )
        pat_inserted = len(inserted)

    return {
        "exam_id": exam_id,
        "repetitions_upserted": rep_inserted,
        "patterns_upserted": pat_inserted,
        "groups_considered": len(groups),
    }


@router.post("/options/backfill-hashes")
def backfill_option_hashes(
    exam_id: str = Query(...),
    include_questions: bool = Query(False),
    dry_run: bool = Query(False),
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Populate ``normalized_option_hash`` (and optionally
    ``normalized_question_hash``) for rows where it's still null.

    Scoped to one exam at a time via papers → questions → options so an
    operator can validate the rollout exam-by-exam. ``dry_run`` returns
    the count that *would* be written without touching anything. Reads
    every option for the exam regardless of reviewer_status — the hash
    is a content property and is useful even on rejected/pending rows.
    """
    sb = get_supabase_admin()
    paper_rows = _safe(
        lambda: (
            sb.table("pyq_papers")
            .select("id")
            .eq("exam_id", exam_id)
            .limit(5000)
            .execute()
            .data
        ),
        default=[],
    ) or []
    paper_ids = [p["id"] for p in paper_rows if p.get("id")]
    if not paper_ids:
        return {
            "exam_id": exam_id,
            "dry_run": dry_run,
            "option_rows_scanned": 0,
            "option_hashes_written": 0,
            "question_rows_scanned": 0,
            "question_hashes_written": 0,
        }

    question_rows = _safe(
        lambda: (
            in_chunks(paper_ids, lambda batch: (
                sb.table("pyq_questions")
                .select("id, question_text, normalized_question_hash")
                .in_("pyq_paper_id", batch)
                .limit(20000)
                .execute()
                .data
            ))
        ),
        default=[],
    ) or []
    question_ids = [q["id"] for q in question_rows if q.get("id")]

    options = []
    if question_ids:
        options = _safe(
            lambda: (
                in_chunks(question_ids, lambda batch: (
                    sb.table("pyq_options")
                    .select("id, question_id, option_text, normalized_option_hash")
                    .in_("question_id", batch)
                    .limit(80000)
                    .execute()
                    .data
                ))
            ),
            default=[],
        ) or []

    # Group updates by hash value so the stub's ``.eq("id", ...)`` path
    # only fires when there's something to write. Skip rows that already
    # carry a hash so the operation is safe to re-run.
    option_writes: list[tuple[str, str]] = []
    for o in options:
        if o.get("normalized_option_hash"):
            continue
        h = option_hash(o.get("option_text"))
        if not h:
            continue
        option_writes.append((o["id"], h))

    question_writes: list[tuple[str, str]] = []
    if include_questions:
        for q in question_rows:
            if q.get("normalized_question_hash"):
                continue
            h = question_hash(q.get("question_text"))
            if not h:
                continue
            question_writes.append((q["id"], h))

    if not dry_run:
        for option_id, h in option_writes:
            _safe(
                lambda oid=option_id, hh=h: (
                    sb.table("pyq_options")
                    .update({"normalized_option_hash": hh})
                    .eq("id", oid)
                    .execute()
                    .data
                ),
                default=None,
            )
        for question_id, h in question_writes:
            _safe(
                lambda qid=question_id, hh=h: (
                    sb.table("pyq_questions")
                    .update({"normalized_question_hash": hh})
                    .eq("id", qid)
                    .execute()
                    .data
                ),
                default=None,
            )

    return {
        "exam_id": exam_id,
        "dry_run": dry_run,
        "option_rows_scanned": len(options),
        "option_hashes_written": len(option_writes),
        "question_rows_scanned": len(question_rows) if include_questions else 0,
        "question_hashes_written": len(question_writes),
    }


# ════════════════════════════════════════════════════════════════════════
#  Exam Workspace context  (PR1 — shell only)
# ════════════════════════════════════════════════════════════════════════


@router.get("/workspace/{exam_id}/context")
def exam_workspace_context(
    exam_id: str,
    cycle_id: str | None = Query(default=None),
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Return exam + cycles + phases context for the Exam Workspace shell.

    readiness is always null in PR1; it will be populated by PR2.
    """
    sb = get_supabase_admin()

    exam = _safe(
        lambda: (
            sb.table("exams")
            .select("*")
            .eq("id", exam_id)
            .limit(1)
            .execute()
            .data
        ),
        default=[],
    )
    if not exam:
        raise HTTPException(status_code=404, detail="exam not found")
    exam = exam[0]

    cycles = _safe(
        lambda: (
            sb.table("exam_cycles")
            .select("*")
            .eq("exam_id", exam_id)
            .order("year", desc=True)
            .order("created_at", desc=True)
            .limit(200)
            .execute()
            .data
        ),
        default=[],
    ) or []

    cycle: dict | None = None
    if cycle_id is not None:
        matched = [c for c in cycles if c.get("id") == cycle_id]
        if not matched:
            # cycle not found in this exam's cycles — check globally
            global_match = _safe(
                lambda: (
                    sb.table("exam_cycles")
                    .select("*")
                    .eq("id", cycle_id)
                    .limit(1)
                    .execute()
                    .data
                ),
                default=[],
            )
            if not global_match:
                raise HTTPException(status_code=404, detail="cycle not found")
            if global_match[0].get("exam_id") != exam_id:
                raise HTTPException(status_code=422, detail="cycle does not belong to exam")
            cycle = global_match[0]
        else:
            cycle = matched[0]

    phases_q = (
        sb.table("exam_phases")
        .select("*")
        .eq("exam_id", exam_id)
    )
    if cycle_id is not None:
        phases_q = phases_q.eq("exam_cycle_id", cycle_id)
    phases = _safe(
        lambda: phases_q.order("phase_order", desc=False).limit(500).execute().data,
        default=[],
    ) or []

    organization = None
    organization_id = exam.get("conducting_organization_id")
    if organization_id:
        organization_rows = _safe(
            lambda: (
                sb.table("organizations")
                .select("id, name, type, trust_tier")
                .eq("id", organization_id)
                .limit(1)
                .execute()
                .data
            ),
            default=[],
        )
        organization = organization_rows[0] if organization_rows else None

    family = None
    family_id = exam.get("exam_family_id")
    if family_id:
        family_rows = _safe(
            lambda: (
                sb.table("exam_families")
                .select("id, name, slug")
                .eq("id", family_id)
                .limit(1)
                .execute()
                .data
            ),
            default=[],
        )
        family = family_rows[0] if family_rows else None

    return {
        "exam": exam,
        "cycle": cycle,
        "cycles": cycles,
        "phases": phases,
        "readiness": None,  # populated by /readiness endpoint (PR2)
        "organization": organization,
        "family": family,
    }


# ════════════════════════════════════════════════════════════════════════
#  Exam Workspace readiness  (PR2)
# ════════════════════════════════════════════════════════════════════════


def _resolve_exam_and_cycle(sb, exam_id: str, cycle_id: str | None) -> None:
    """Validate exam_id and cycle_id; raises HTTPException on invalid input."""
    exam = _safe(
        lambda: sb.table("exams").select("id").eq("id", exam_id).limit(1).execute().data,
        default=[],
    )
    if not exam:
        raise HTTPException(status_code=404, detail="exam not found")

    if cycle_id is not None:
        cycles = _safe(
            lambda: (
                sb.table("exam_cycles")
                .select("id, exam_id")
                .eq("exam_id", exam_id)
                .eq("id", cycle_id)
                .limit(1)
                .execute()
                .data
            ),
            default=[],
        ) or []
        if not cycles:
            global_match = _safe(
                lambda: (
                    sb.table("exam_cycles")
                    .select("id, exam_id")
                    .eq("id", cycle_id)
                    .limit(1)
                    .execute()
                    .data
                ),
                default=[],
            ) or []
            if not global_match:
                raise HTTPException(status_code=404, detail="cycle not found")
            if global_match[0].get("exam_id") != exam_id:
                raise HTTPException(status_code=422, detail="cycle does not belong to exam")


def _resolve_exam_phase(sb, exam_id: str, exam_phase_id: str) -> None:
    """Validate exam_phase_id against exam_id, mirroring the cycle-branch
    strictness in ``_resolve_exam_and_cycle``: a phase that does not exist is
    404; a phase that exists but belongs to a different exam is 422. Uses a
    surfacing read (no ``_safe``) so a real read failure becomes a 5xx rather
    than a misleading 404/422.
    """
    rows = (
        sb.table("exam_phases")
        .select("id, exam_id")
        .eq("id", exam_phase_id)
        .limit(1)
        .execute()
        .data
    ) or []
    if not rows:
        raise HTTPException(status_code=404, detail="phase not found")
    if rows[0].get("exam_id") != exam_id:
        raise HTTPException(status_code=422, detail="phase does not belong to exam")


@router.get("/workspace/{exam_id}/readiness")
def exam_workspace_readiness(
    exam_id: str,
    cycle_id: str | None = Query(default=None),
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Full section-by-section readiness for the Exam Workspace (PR2).

    Validates exam_id and cycle_id the same way /context does, then
    delegates to compute_exam_workspace_readiness().
    """
    sb = get_supabase_admin()
    _resolve_exam_and_cycle(sb, exam_id, cycle_id)
    return compute_exam_workspace_readiness(sb, exam_id, cycle_id)


# ─── Coverage placement structure (COV-RESECT-1, read-only) ───────────────
@router.get("/exams/{exam_id}/placement-structure")
def exam_placement_structure(
    exam_id: str,
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """The exam's cycles (with the current one, ``select_current_cycle``) and
    every phase's sections with answer mode, ``is_descriptive``, sort order and
    mapped subjects (primary first). Read-only; feeds the COV-RESECT-1 operator
    script, which never reads the database directly. A failed read is a 5xx.
    """
    sb = get_supabase_admin()
    _resolve_exam_and_cycle(sb, exam_id, None)
    return load_placement_structure(sb, exam_id)


# ─── Mock readiness (Wave 4.6D0-BE — read-only mock/template impact) ───────
@router.get("/exams/{exam_id}/mock-readiness")
def exam_mock_readiness(
    exam_id: str,
    exam_phase_id: str | None = Query(default=None),
    # INV-MOCK-READY-01 D4: default to the pool a generated mock draws from
    # (generated_mock_attempt._SELECTABLE_STATUSES), so admin readiness matches
    # what learners see; pass selectable_status to inspect a wider pool.
    selectable_status: list[str] = Query(default=["published"]),
    verified_status: str = Query(default="verified"),
    min_per_section: int = Query(default=30, ge=0),
    min_locked_coverage: int = Query(default=1, ge=0),
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Exam-scoped mock content-readiness ("mock/template impact") — read-only.

    A thin wrapper over the existing pure ``assemble_mock_readiness_report``
    diagnostic; no readiness logic is re-implemented here. Verdict tokens
    (``ready`` / ``thin_bank`` / ``blocked``) come straight from that report.

    Per D-E, NO percentage is surfaced — counts, lists, and lifecycle/verdict
    tokens only. This is exam-scoped and is NOT the recruitment publish-impact
    read; it never touches eligibility.
    """
    sb = get_supabase_admin()
    # 404 when the exam doesn't exist — same validation as the /workspace reads.
    _resolve_exam_and_cycle(sb, exam_id, None)
    # When scoping to a phase, validate it as strictly as cycles are validated:
    # unknown phase → 404, phase of another exam → 422.
    if exam_phase_id is not None:
        _resolve_exam_phase(sb, exam_id, exam_phase_id)

    # Call the pure diagnostic directly. Deliberately NOT wrapped in _safe: a
    # real read failure must surface as 5xx, never be swallowed into a
    # misleading "blocked" verdict.
    report = assemble_mock_readiness_report(
        sb,
        exam_id=exam_id,
        exam_phase_id=exam_phase_id,
        selectable_statuses=selectable_status,
        verified_status=verified_status,
        min_per_section=min_per_section,
        min_locked_coverage=min_locked_coverage,
    )

    # Aggregate the per-phase verdict summaries into one exam-level summary.
    phases = report.get("phases") or []
    summary = {"ready": 0, "thin_bank": 0, "blocked": 0}
    for ph in phases:
        verdict_summary = (ph.get("readiness_verdict") or {}).get("summary") or {}
        for key in summary:
            summary[key] += int(verdict_summary.get(key, 0) or 0)

    return {
        "exam_id": report.get("exam_id"),
        "exam_phase_id": report.get("exam_phase_id"),
        "generated_at": report.get("generated_at"),
        "thresholds": {
            "min_per_section": min_per_section,
            "min_locked_coverage": min_locked_coverage,
        },
        "summary": summary,
        "phases": phases,
        "skipped": report.get("skipped") or [],
    }


# ════════════════════════════════════════════════════════════════════════
#  Syllabus mention proposer  (PR3a — stateless, read-only)
# ════════════════════════════════════════════════════════════════════════


class _SyllabusProposeBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    syllabus_document_id: str
    cycle_id: str | None = None
    phase_id: str | None = None
    threshold: float | None = Field(default=None, ge=0.0, le=1.0)


@router.post("/workspace/{exam_id}/syllabus/propose")
def syllabus_propose(
    exam_id: str,
    body: _SyllabusProposeBody,
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Propose syllabus topic mentions for a document (stateless, read-only).

    No rows are inserted. The caller decides whether to persist proposals.
    """
    from datetime import datetime, timezone

    if body.threshold is not None and not (0.0 <= body.threshold <= 1.0):
        raise HTTPException(status_code=422, detail="threshold must be between 0.0 and 1.0")

    sb = get_supabase_admin()

    # Validate exam
    exam = _safe(
        lambda: sb.table("exams").select("id").eq("id", exam_id).limit(1).execute().data,
        default=[],
    )
    if not exam:
        raise HTTPException(status_code=404, detail="exam not found")

    # Validate cycle_id if provided (reuse PR2 helper pattern)
    if body.cycle_id is not None:
        _resolve_exam_and_cycle(sb, exam_id, body.cycle_id)

    # Validate phase_id if provided
    if body.phase_id is not None:
        phase = _safe(
            lambda: (
                sb.table("exam_phases")
                .select("id, exam_id")
                .eq("id", body.phase_id)
                .limit(1)
                .execute()
                .data
            ),
            default=[],
        ) or []
        if not phase:
            raise HTTPException(status_code=422, detail="phase not found")
        if phase[0].get("exam_id") != exam_id:
            raise HTTPException(status_code=422, detail="phase does not belong to exam")

    try:
        proposals = propose_syllabus_mentions(
            sb,
            exam_id=exam_id,
            syllabus_document_id=body.syllabus_document_id,
            cycle_id=body.cycle_id,
            phase_id=body.phase_id,
            threshold=body.threshold,
        )
    except ProposerError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    eff_threshold = body.threshold if body.threshold is not None else 0.85
    return {
        "exam_id": exam_id,
        "syllabus_document_id": body.syllabus_document_id,
        "threshold": eff_threshold,
        "proposer_version": _SYLLABUS_PROPOSER_VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "proposals": proposals,
    }


# ════════════════════════════════════════════════════════════════════════
#  Syllabus accept: preview + commit  (PR3b)
# ════════════════════════════════════════════════════════════════════════

_MAX_PROPOSALS = 500


class _ProposalItem(BaseModel):
    model_config = ConfigDict(extra="allow")

    syllabus_document_id: str
    topic_id: str
    exam_id: str | None = None
    exam_cycle_id: str | None = None
    exam_phase_id: str | None = None
    source_page: int
    raw_text: str = ""
    normalized_text: str
    mention_type: str = "explicit"
    confidence_score: float | None = None
    matched_alias: str = ""
    match_method: str = ""
    proposer_version: str = ""
    client_proposal_key: str | None = None


class _AcceptPreviewBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    proposals: list[_ProposalItem]


class _AcceptCommitBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    proposals: list[_ProposalItem]
    reason: str


class ScoreSnapshotReviewBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str
    reviewer_notes: str | None = None


class ComputeSnapshotBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    exam_phase_id: str | None = None


class DeriveCoverageBody(BaseModel):
    """Scope selector for the manual coverage-derivation action (OD-4/OD-6).

    ``exam_phase_id: null`` means exam-wide derivation. There is
    deliberately no ``exam_cycle_id`` field — cycle-only derivation is not
    supported (score snapshots are cycle-independent), so it cannot even be
    expressed through this body.

    P1-4 fix (checkpost): ``exam_phase_id`` has NO default — the gate
    requires ONE EXPLICIT scope per invocation (OD-6), so the caller MUST
    include the key in the request body (its value may still be ``null``
    for an explicit exam-wide derivation). A missing/omitted body used to
    silently default to implicit exam-wide derivation via
    ``Body(default_factory=DeriveCoverageBody)``; now an empty body ``{}``
    fails Pydantic validation (422) because the required key is absent,
    rather than silently choosing exam-wide scope.
    """

    model_config = ConfigDict(extra="forbid")
    exam_phase_id: str | None


def _validate_accept_body(proposals: list, *, require_client_key: bool = False) -> None:
    if not proposals:
        raise HTTPException(status_code=422, detail="proposals must not be empty")
    if len(proposals) > _MAX_PROPOSALS:
        raise HTTPException(status_code=422, detail=f"proposals exceeds bulk cap of {_MAX_PROPOSALS}")
    if require_client_key:
        missing = [i for i, p in enumerate(proposals) if not p.client_proposal_key]
        if missing:
            raise HTTPException(
                status_code=422,
                detail=f"client_proposal_key required on all proposals (missing on indices: {missing[:5]})",
            )


@router.post("/workspace/{exam_id}/syllabus/accept/preview")
def syllabus_accept_preview(
    exam_id: str,
    body: _AcceptPreviewBody,
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Dry-run: classify proposals without writing anything."""
    exam = _safe(
        lambda: get_supabase_admin().table("exams").select("id").eq("id", exam_id).limit(1).execute().data,
        default=[],
    )
    if not exam:
        raise HTTPException(status_code=404, detail="exam not found")
    _validate_accept_body(body.proposals)
    sb = get_supabase_admin()
    return preview_accept(sb, exam_id=exam_id, proposals=[p.model_dump() for p in body.proposals])


@router.post("/workspace/{exam_id}/syllabus/accept/commit")
def syllabus_accept_commit(
    exam_id: str,
    body: _AcceptCommitBody,
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Write accepted proposals to syllabus_topic_mentions with reviewer_status=pending."""
    exam = _safe(
        lambda: get_supabase_admin().table("exams").select("id").eq("id", exam_id).limit(1).execute().data,
        default=[],
    )
    if not exam:
        raise HTTPException(status_code=404, detail="exam not found")
    if not body.reason or not body.reason.strip():
        raise HTTPException(status_code=422, detail="reason is required")
    _validate_accept_body(body.proposals, require_client_key=True)
    sb = get_supabase_admin()
    actor_id = admin.get("id")
    return commit_accept(
        sb,
        exam_id=exam_id,
        proposals=[p.model_dump() for p in body.proposals],
        reason=body.reason,
        actor_id=actor_id,
    )


# ─── Score Snapshots ──────────────────────────────────────────────────────

_SNAPSHOT_STATUSES = {"draft", "reviewed", "locked", "rejected"}
_SNAPSHOT_TRANSITIONS = {
    "draft": {"reviewed", "rejected"},
    "reviewed": {"locked", "rejected", "draft"},
    "locked": {"reviewed"},
    "rejected": {"draft"},
}
_SNAPSHOT_COLUMNS = (
    "id, exam_id, exam_phase_id, topic_id, model_version, computed_at, "
    "exam_priority_score, is_high_yield, confidence_score, evidence_count, "
    "score_components, input_summary, status, reviewed_by, reviewed_at, reviewer_notes"
)


_ENRICH_BATCH = 250  # matches score_snapshots.py _BATCH convention


def _enrich_snapshot_topics(sb, rows: list) -> list:
    """Attach topic_name, topic_path, subject_name and subject_group to each
    snapshot row.

    Batches topic lookups in chunks of _ENRICH_BATCH IDs to stay within
    PostgREST/URL query limits — snapshot history is append-only and can
    accumulate thousands of rows.  topic_path is the parent topic name
    (one level up from the tagged topic).

    ``subject_group`` is the paper-level discriminator (e.g. ``gs`` for GS
    Paper I vs ``reasoning`` for CSAT Paper II, migration 029). The scorer
    pools all verified papers when run exam-wide, so without this the panel
    would show GS and CSAT topics as one flat, undifferentiated list. Carrying
    ``subject_group``/``subject_name`` here lets the panel section the list by
    paper without any change to the scoring math (Part D, light fix). Both are
    read-only display enrichments — they are not stored on the snapshot row.
    """
    if not rows:
        return rows
    unique_ids = list({r["topic_id"] for r in rows if r.get("topic_id")})
    if not unique_ids:
        return rows

    topic_by_id: dict = {}
    chunks = [unique_ids[i : i + _ENRICH_BATCH] for i in range(0, len(unique_ids), _ENRICH_BATCH)]
    for chunk in chunks:
        try:
            batch = (
                sb.table("topics")
                .select("id, name, parent_topic_id, subject_id")
                .in_("id", chunk)
                .execute()
                .data or []
            )
            for t in batch:
                topic_by_id[t["id"]] = t
        except Exception:
            # On any batch failure return rows unresolved rather than partial names.
            return rows

    parent_ids = list({
        t["parent_topic_id"]
        for t in topic_by_id.values()
        if t.get("parent_topic_id") and t["parent_topic_id"] not in topic_by_id
    })
    parent_chunks = [parent_ids[i : i + _ENRICH_BATCH] for i in range(0, len(parent_ids), _ENRICH_BATCH)]
    for chunk in parent_chunks:
        try:
            batch = (
                sb.table("topics")
                .select("id, name")
                .in_("id", chunk)
                .execute()
                .data or []
            )
            for p in batch:
                topic_by_id[p["id"]] = p
        except Exception:
            pass

    # Subject lookup for the paper-level (subject_group) discriminator. A
    # subject read failure degrades gracefully to no grouping, never to
    # dropping rows.
    subject_by_id: dict = {}
    subject_ids = list({
        t.get("subject_id") for t in topic_by_id.values() if t.get("subject_id")
    })
    subj_chunks = [subject_ids[i : i + _ENRICH_BATCH] for i in range(0, len(subject_ids), _ENRICH_BATCH)]
    for chunk in subj_chunks:
        try:
            batch = (
                sb.table("subjects")
                .select("id, name, subject_group")
                .in_("id", chunk)
                .execute()
                .data or []
            )
            for s in batch:
                subject_by_id[s["id"]] = s
        except Exception:
            pass

    for r in rows:
        t = topic_by_id.get(r.get("topic_id") or "", {})
        r["topic_name"] = t.get("name")
        parent = topic_by_id.get(t.get("parent_topic_id") or "", {})
        r["topic_path"] = parent.get("name") if parent else None
        subject = subject_by_id.get(t.get("subject_id") or "", {})
        r["subject_name"] = subject.get("name")
        r["subject_group"] = subject.get("subject_group")
    return rows


@router.get("/exams/{exam_id}/score-snapshots")
def list_score_snapshots(
    exam_id: str,
    status: str | None = Query(default=None),
    exam_phase_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """List ``exam_topic_score_snapshots`` rows for an exam, ordered by computed_at DESC.

    Accepts an optional ``exam_phase_id`` scope filter.  When ``exam_phase_id``
    is supplied only rows for that phase are returned; when omitted only
    exam-wide rows (``exam_phase_id IS NULL``) are returned.  This prevents
    mixed exam-wide and phase-scoped rows appearing in the same review table.

    Supports offset pagination via ``limit`` (1–200, default 50) and
    ``offset``.  All rows are read and enriched in Python first; ``offset``
    and ``limit`` are applied as a slice on the in-memory result.  ``total``
    always reflects the full unfiltered count for the scope so the UI can
    render a page-count without issuing a separate COUNT request.
    """
    if status is not None and status not in _SNAPSHOT_STATUSES:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid status {status!r}. Must be one of: {sorted(_SNAPSHOT_STATUSES)}",
        )
    sb = get_supabase_admin()
    all_rows = list_exam_score_snapshots(sb, exam_id, status=status, exam_phase_id=exam_phase_id)
    all_rows = _enrich_snapshot_topics(sb, all_rows)
    total = len(all_rows)
    page_rows = all_rows[offset: offset + limit]
    return {"snapshots": page_rows, "total": total, "exam_id": exam_id}


@router.patch("/score-snapshots/{snapshot_id}/review")
def review_score_snapshot(
    snapshot_id: str,
    body: ScoreSnapshotReviewBody,
    admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Move an ``exam_topic_score_snapshots`` row through its review lifecycle.

    Allowed transitions::

        draft     → reviewed | rejected
        reviewed  → locked | rejected | draft
        locked    → reviewed  (reversal; reviewer_notes required)
        rejected  → draft

    The audit INSERT and status UPDATE are performed atomically by the
    ``cms_review_exam_topic_snapshot`` RPC (migration 204), so there are no
    orphan audit rows and no silent status changes without an audit trail.
    """
    sb = get_supabase_admin()
    existing = (
        _safe(
            lambda: sb.table("exam_topic_score_snapshots")
            .select("id, status")
            .eq("id", snapshot_id)
            .limit(1)
            .execute()
            .data,
            default=[],
        )
        or []
    )
    if not existing:
        raise HTTPException(status_code=404, detail="snapshot not found")
    current_status = existing[0].get("status")
    new_status = body.status
    allowed = _SNAPSHOT_TRANSITIONS.get(current_status, set())
    if new_status not in allowed:
        raise HTTPException(
            status_code=422,
            detail=f"Cannot transition from {current_status!r} to {new_status!r}. Allowed: {sorted(allowed)}",
        )
    # Reverting a locked snapshot requires reviewer notes for audit trail.
    if current_status == "locked" and new_status == "reviewed" and not body.reviewer_notes:
        raise HTTPException(
            status_code=422,
            detail="reviewer_notes required when reverting a locked snapshot",
        )

    # Single atomic RPC: audit INSERT + snapshot UPDATE in one DB transaction.
    # If a concurrent writer changed status between the SELECT above and the RPC,
    # the function detects it via SELECT FOR UPDATE + p_expected_status guard and
    # raises "concurrent_modification" → both writes are rolled back (no orphan rows).
    try:
        result = sb.rpc(
            "cms_review_exam_topic_snapshot",
            {
                "p_snapshot_id":             snapshot_id,
                "p_expected_status":         current_status,
                "p_new_status":              new_status,
                "p_reviewer_notes":          body.reviewer_notes,
                "p_actor_user_id":           admin.get("id"),
                "p_actor_email":             admin.get("email"),
                "p_current_model_version":   _SNAPSHOT_MODEL_VERSION,
            },
        ).execute()
    except Exception as exc:  # noqa: BLE001
        msg = str(exc)
        msg_lower = msg.lower()
        if "concurrent_modification" in msg_lower:
            raise HTTPException(
                status_code=409,
                detail="snapshot was modified concurrently — refresh and retry",
            ) from exc
        if any(tok in msg_lower for tok in (
            "transition_not_allowed", "invalid_target_status",
            "invalid_reviewer_notes", "missing_actor_id",
            "stale_model_version", "superseded_snapshot",
        )):
            raise HTTPException(status_code=422, detail=msg) from exc
        if "not_found" in msg_lower:
            raise HTTPException(status_code=404, detail=msg) from exc
        logger.error(
            "cms_review_exam_topic_snapshot RPC failed; no status change recorded",
            extra={"snapshot_id": snapshot_id, "error": msg},
        )
        raise HTTPException(
            status_code=500,
            detail="Review transaction failed; no status change recorded.",
        ) from exc

    data = result.data or {}
    return {
        "ok": True,
        "snapshot_id": snapshot_id,
        "prev_status": current_status,
        "new_status": new_status,
        "audit_id": data.get("audit_id"),
    }


@router.post("/exams/{exam_id}/score-snapshots/compute")
def compute_score_snapshots(
    exam_id: str,
    body: ComputeSnapshotBody = Body(default_factory=ComputeSnapshotBody),
    _admin: dict = Depends(require_permission(ADMIN_PERM)),
) -> dict[str, Any]:
    """Trigger snapshot computation for all topics in an exam.

    Delegates to ``compute_exam_topic_scores`` from
    ``app.exam_intelligence.score_snapshots``. Returns a summary of written,
    skipped, and error counts alongside the model_version used.

    Returns HTTP 502 when a critical input read fails (``read_error=True``),
    to distinguish a DB-read failure from a genuine "no evidence" result.
    """
    sb = get_supabase_admin()
    result = compute_exam_topic_scores(
        sb, exam_id, _SNAPSHOT_MODEL_VERSION, exam_phase_id=body.exam_phase_id
    )
    if result.get("invalid_scope"):
        raise HTTPException(
            status_code=422,
            detail=f"exam_phase_id does not belong to exam {exam_id}",
        )
    if result.get("read_error"):
        raise HTTPException(
            status_code=502,
            detail="one or more input reads failed during score computation — check DB and retry",
        )
    return {**result, "exam_id": exam_id, "model_version": _SNAPSHOT_MODEL_VERSION}


# ─── Evidence-Coverage derivation (J3 PR 4) ────────────────────────────────
#
# Manual, operator-triggered projection of locked exam_topic_score_snapshots
# (+ verified syllabus mentions) into draft exam_topic_coverage rows. See
# docs/status/J3-Evidence-Coverage-Scoring-Gate-2026-07-02.md and
# docs/status/J3-OD-Resolutions-Locked-2026-07-02.md §5 (OD-1...OD-6, OD-5a).
#
# OD-4: manual operator-triggered derivation only — no scheduler, no
# piggy-back on snapshot computation. Gated on exam_intelligence.manage
# (not .review) because this action WRITES new draft rows into the exam's
# operational coverage data, matching the J2-gate manage/review/cms
# separation (app/backend/app/core/permissions.py). Added on the EXISTING
# admin exam-intelligence surface — no new top-level route (no-new-surface
# rule).


@router.post("/exams/{exam_id}/coverage/derive")
def derive_coverage(
    exam_id: str,
    body: DeriveCoverageBody = Body(...),
    admin: dict = Depends(require_permission(EXAM_INTELLIGENCE_MANAGE)),
) -> dict[str, Any]:
    """Trigger evidence-derived coverage projection for one explicit scope.

    Delegates to ``derive_topic_coverage`` from
    ``app.exam_intelligence.coverage_derivation``. Writes/updates only
    ``draft`` ``exam_topic_coverage`` rows with
    ``source_basis='evidence_derived'`` (PD-3/PD-4/PD-4a); reviewed/locked
    and human-authored rows in any status are never mutated — see the
    §5.2 conflict matrix. Proposed-vs-current deltas for skipped rows are
    returned and recorded in the audit log, never written as shadow rows
    (PD-4b / OD-5).

    Returns HTTP 422 when ``exam_phase_id`` does not belong to *exam_id*,
    and HTTP 502 when a critical input read fails (``read_error=True``) —
    a read failure is a compute failure, never a partial write.

    Every invocation is audited via ``admin_audit_logs`` regardless of
    outcome counts, so operators can trace who ran a derivation and when.
    """
    sb = get_supabase_admin()
    result = derive_topic_coverage(sb, exam_id, exam_phase_id=body.exam_phase_id)
    if result.get("invalid_scope"):
        raise HTTPException(
            status_code=422,
            detail=f"exam_phase_id does not belong to exam {exam_id}",
        )
    if result.get("read_error"):
        raise HTTPException(
            status_code=502,
            detail="one or more input reads failed during coverage derivation — check DB and retry",
        )

    _audit(
        sb,
        admin,
        "exam_topic_coverage.derive",
        entity_type="exam_topic_coverage",
        entity_id=exam_id,
        new_value={
            "exam_phase_id": body.exam_phase_id,
            "derivation_version": _COVERAGE_DERIVATION_VERSION,
            "written": result.get("written"),
            "updated": result.get("updated"),
            "skipped": result.get("skipped"),
            "triaged": result.get("triaged"),
            "no_row": result.get("no_row"),
            "errors": result.get("errors"),
            "deltas": result.get("deltas"),
            "triage": result.get("triage"),
        },
        notes="admin_exam_intelligence coverage derivation (J3 PR4)",
    )

    return {**result, "exam_id": exam_id, "derivation_version": _COVERAGE_DERIVATION_VERSION}
