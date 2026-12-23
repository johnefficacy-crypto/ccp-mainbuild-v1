"""Eligibility runner — Supabase-admin-backed.

Direct port of ``UI-career-copilot/lib/eligibility/runner.ts`` (master).

Differences from the TS reference (intentional, behaviour-equivalent):
    * Uses ``supabase-py`` admin client instead of the cookie-bound JS
      client. ``asyncpg`` is **not** used in this module today because
      the project's direct Postgres hostname is IPv6-only inside this
      runtime; switching to the Supabase pooler DSN later would let us
      drop in asyncpg without touching call-sites.
    * No ``revalidatePath`` (server-action only) — the Python API
      simply returns the result.

The engine itself (`engine.py`) is the single source of truth for
verdicts; this module just shuttles data.
"""
from __future__ import annotations

import logging
import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from supabase import AsyncClient, Client

from app.common.pagination import in_chunks
from app.core.error_utils import log_warning_with_context
from app.core.errors import DatabaseError
from app.db.utils import require_select, safe_select
from .engine import RULES_VERSION, check_eligibility_batch
from app.profile.eligibility_mapper import build_user_eligibility_profile
from .schemas import (
    AgeCriteria,
    AgeRelaxationRule,
    AttemptLimit,
    CertificationCriteria,
    DisabilityRequirement,
    EducationCriteria,
    PostCriteria,
    UserEducation,
    UserExamAttempts,
    UserExamCredential,
    UserCertification,
    UserProfile,
)

logger = logging.getLogger("career_copilot.eligibility")

# Perf note (May 2026):
# - Read helpers now use real async Supabase client awaits when AsyncClient is provided.
# - Recompute path remains sync for write correctness (eligibility_results + alerts writes).
# - Existing batched reads already use `.in_(...)` for post and recruitment-linked criteria.


def _first(value: Any) -> Any:
    """Supabase returns FK joins as either an object or a single-element list."""
    if isinstance(value, list):
        return value[0] if value else None
    return value


def _stable_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)


def _profile_hash(
    mapped_profile: dict[str, Any],
    recruitment_attempts: list[dict[str, Any]] | None = None,
) -> str:
    payload = {
        "identity": mapped_profile.get("identity") or {},
        "reservations": mapped_profile.get("reservations") or {},
        "location": mapped_profile.get("location") or {},
        "education": sorted(mapped_profile.get("education") or [], key=lambda r: _stable_json(r)),
        "certifications": sorted(mapped_profile.get("certifications") or [], key=lambda r: _stable_json(r)),
        # Exam-family attempts (aspirant_exam_attempts), via the mapper.
        "attempts": sorted(mapped_profile.get("attempts") or [], key=lambda r: _stable_json(r)),
        # Recruitment- and post-scoped attempts live in a separate table
        # (aspirant_recruitment_attempts, migration 049). They MUST be in
        # the cache key: otherwise a change to a cycle/post attempt count
        # leaves profile_hash unchanged and the runner skips recompute,
        # serving a stale verdict against scope-aware attempt limits.
        "recruitment_attempts": sorted(
            recruitment_attempts or [], key=lambda r: _stable_json(r)
        ),
        "credentials": sorted(mapped_profile.get("credentials") or [], key=lambda r: _stable_json(r)),
    }
    return hashlib.sha256(_stable_json(payload).encode("utf-8")).hexdigest()


def _deep_sort_lists(value: Any) -> Any:
    """Recursively sort list elements by their stable JSON so hashing is
    insensitive to row order. Dict keys are sorted at serialise time by
    `_stable_json`'s ``sort_keys=True``.
    """
    if isinstance(value, list):
        return sorted((_deep_sort_lists(v) for v in value), key=_stable_json)
    if isinstance(value, dict):
        return {k: _deep_sort_lists(v) for k, v in value.items()}
    return value


def _criteria_hash(pc: PostCriteria) -> str:
    """Hash the rule inputs that define a post's eligibility verdict.

    The post identity (`post_id`, `recruitment_id`) is excluded — those are
    the lookup key for the cache row, not part of the rule definition. Any
    edit to age/education/attempts/disability/cert/language/domicile criteria
    will change the hash and invalidate stale cached results for every user.
    """
    payload = pc.model_dump(exclude={"post_id", "recruitment_id"})
    return hashlib.sha256(_stable_json(_deep_sort_lists(payload)).encode("utf-8")).hexdigest()


def _looks_like_missing_embed(exc: Exception) -> bool:
    text = str(exc)
    return (
        "PGRST200" in text
        or "Could not find a relationship" in text
        or "schema cache" in text
    )


def _looks_like_missing_relation(exc: Exception) -> bool:
    """True only when the error means the table genuinely does not exist
    in this deployment — as opposed to a transient/unexpected DB failure.

    Used by the criteria-fallback loader to decide whether an empty result
    is *safe* (old deployment without that optional table) or *dangerous*
    (a real table failed to load, and silently dropping its criteria would
    produce a falsely-permissive verdict). Genuine "missing relation" →
    degrade to empty; anything else → re-raise so the recompute fails loud.
    """
    text = str(exc)
    return (
        "PGRST205" in text                       # PostgREST: table not in schema cache
        or "Could not find the table" in text
        or ("relation" in text and "does not exist" in text)  # bare Postgres 42P01
        or "schema cache" in text
    )


def _attach_rows_by_post(posts: list[dict[str, Any]], table: str, rows: list[dict[str, Any]]) -> None:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        post_id = row.get("post_id")
        if post_id:
            grouped.setdefault(post_id, []).append(row)
    for post in posts:
        post[table] = grouped.get(post.get("id"), [])


def _load_certification_criteria(
    supabase: Client, post_ids: list[str]
) -> list[dict[str, Any]]:
    """Flat loader for certification_criteria + a side lookup on certifications.

    The schema (002_core_runtime_schema.sql:41) keys certification_criteria
    to certifications by `certification_name` text, not a foreign key, so a
    PostgREST embed of `certifications(...)` returns PGRST200. Two flat
    selects + a Python join is the only safe shape.

    Columns:
      - `certification_criteria`: post_id, certification_name, required
      - `certifications`: id, name, issuing_body (no `issuer`/`aliases` exist
        in this schema). `issuing_body` is mapped onto the engine's
        `issuer` field; `aliases` is left empty.

    Returns rows shaped like the legacy embed so downstream consumers in
    ``run_eligibility_for_user`` don't need to special-case the flat path:
        {"post_id", "required", "certifications": {"name", "issuer", "aliases"}}
    """
    if not post_ids:
        return []
    try:
        criteria_rows = (
            in_chunks(post_ids, lambda batch: (
                supabase.table("certification_criteria")
                .select("post_id, certification_name, required")
                .in_("post_id", batch)
                .execute()
                .data
            ))
            or []
        )
    except Exception as exc:  # noqa: BLE001
        if not _looks_like_missing_relation(exc):
            raise
        logger.info("eligibility.certification_criteria table absent; treating as no rows: %s", exc)
        return []

    names = sorted({r.get("certification_name") for r in criteria_rows if r.get("certification_name")})
    cert_by_name: dict[str, dict[str, Any]] = {}
    if names:
        try:
            cert_rows = (
                in_chunks(names, lambda batch: (
                    supabase.table("certifications")
                    .select("name, issuing_body")
                    .in_("name", batch)
                    .execute()
                    .data
                ))
                or []
            )
            cert_by_name = {c["name"]: c for c in cert_rows if c.get("name")}
        except Exception as exc:  # noqa: BLE001
            if not _looks_like_missing_relation(exc):
                raise
            logger.info("eligibility.certifications lookup absent; issuer unresolved: %s", exc)

    out: list[dict[str, Any]] = []
    for row in criteria_rows:
        name = row.get("certification_name")
        reg = cert_by_name.get(name) if name else None
        out.append({
            "post_id": row.get("post_id"),
            "required": row.get("required"),
            "certifications": {
                "name": name,
                "issuer": (reg or {}).get("issuing_body"),
                "aliases": [],
            },
        })
    return out


def _load_active_posts_with_criteria(supabase: Client) -> list[dict[str, Any]]:
    """Load active post criteria, falling back when criteria embeds are unavailable."""
    # certification_criteria is loaded flat (no PostgREST embed): the table
    # has no FK to `certifications`, so an embed returns PGRST200.
    embedded_select = """
                id,
                recruitment_id,
                language_requirements,
                requires_domicile,
                recruitments!inner ( status, publish_status, exam_id, organizations ( state ) ),
                age_criteria ( min_age, max_age, cutoff_date ),
                age_relaxation_rules ( reservation_category, condition_key, additional_years, max_age_cap, cumulative, source_note ),
                education_criteria ( min_qualification_level, min_percentage, allowed_disciplines, allow_higher_qualification, accepted_equivalent_qualifications, raw_requirement_text ),
                post_disability_requirements ( disability_code, physical_requirement_code, suitable, source_note ),
                attempt_limits ( category, max_attempts, attempt_scope )
                """
    try:
        posts = (
            supabase.table("posts")
            .select(embedded_select)
            .in_("recruitments.status", ["open", "upcoming"])
            .in_("recruitments.publish_status", ["verified", "published"])
            .execute()
            .data
            or []
        )
    except Exception as exc:  # noqa: BLE001
        if not _looks_like_missing_embed(exc):
            raise
        logger.warning("eligibility.posts_fetch_embed_unavailable; using criteria fallback: %s", exc)
        posts = (
            supabase.table("posts")
            .select("id, recruitment_id, language_requirements, requires_domicile, recruitments!inner ( status, publish_status, exam_id, organizations ( state ) )")
            .in_("recruitments.status", ["open", "upcoming"])
            .in_("recruitments.publish_status", ["verified", "published"])
            .execute()
            .data
            or []
        )
        post_ids_inner = [p["id"] for p in posts if p.get("id")]
        if post_ids_inner:
            for table, select_cols in (
                ("age_criteria", "post_id, min_age, max_age, cutoff_date"),
                ("age_relaxation_rules", "post_id, reservation_category, condition_key, additional_years, max_age_cap, cumulative, source_note"),
                ("education_criteria", "post_id, min_qualification_level, min_percentage, allowed_disciplines, allow_higher_qualification, accepted_equivalent_qualifications, raw_requirement_text"),
                ("post_disability_requirements", "post_id, disability_code, physical_requirement_code, suitable, source_note"),
                ("attempt_limits", "post_id, category, max_attempts, attempt_scope"),
            ):
                try:
                    rows = in_chunks(
                        post_ids_inner,
                        lambda batch: supabase.table(table).select(select_cols).in_("post_id", batch).execute().data,
                    ) or []
                except Exception as inner_exc:  # noqa: BLE001
                    # Fail closed: only treat a *genuinely missing table* as
                    # "no criteria". A transient failure must re-raise —
                    # silently dropping e.g. attempt_limits would produce
                    # an overly-permissive verdict.
                    if not _looks_like_missing_relation(inner_exc):
                        raise
                    logger.info("eligibility.%s table absent; treating as no rows: %s", table, inner_exc)
                    rows = []
                _attach_rows_by_post(posts, table, rows)

    post_ids = [p["id"] for p in posts if p.get("id")]
    cert_rows = _load_certification_criteria(supabase, post_ids)
    _attach_rows_by_post(posts, "certification_criteria", cert_rows)
    return posts


def run_eligibility_for_user(
    user_id: str,
    supabase: Client,
) -> dict[str, Any]:
    """Run the engine for one user and persist results to ``eligibility_results``.

    Returns a summary mirroring the TS runner:
        ``{processed, eligible, conditional, alerts_inserted, errors}``
    """
    errors: list[str] = []

    # ── 1. Load user data ──────────────────────────────────────────────────
    mapped_model = build_user_eligibility_profile(supabase, user_id)
    mapped = mapped_model.model_dump()
    # Read recruitment/post-scoped attempts up front: they're a second
    # attempt source the mapper doesn't cover, and they have to be folded
    # into the cache key *before* the skip decision below.
    recruitment_attempt_rows = safe_select(
        supabase,
        "aspirant_recruitment_attempts",
        "recruitment_id, post_id, attempts_used",
        user_id=user_id,
    )
    profile_hash = _profile_hash(mapped, recruitment_attempt_rows)
    if not mapped.get("identity"):
        return {
            "processed": 0,
            "eligible": 0,
            "conditional": 0,
            "alerts_inserted": 0,
            "errors": ["Profile not found"],
        }
    profile_rows = require_select(supabase, "profiles", "*", id=user_id)
    profile_payload = profile_rows[0] if profile_rows else {"id": user_id}
    reservations_view = mapped.get("reservations") or {}
    # The engine needs `pwbd_status` to be a truthy non-"none" value for the
    # PwBD relaxation paths. The mapper's Reservations is the reconciled view
    # across `profiles` and `aspirant_reservations`; derive the engine-shaped
    # pwbd_status from it so a user who set is_pwd in aspirant_reservations
    # but never touched legacy `profiles.pwbd_status` still gets relaxation.
    if reservations_view.get("is_pwd"):
        pwbd_status = (
            reservations_view.get("pwd_type")
            or reservations_view.get("disability_code")
            or profile_payload.get("pwbd_status")
            or "yes"
        )
    else:
        pwbd_status = profile_payload.get("pwbd_status")
    profile_payload = {
        **profile_payload,
        "category": profile_payload.get("category") or reservations_view.get("category"),
        "domicile_state": profile_payload.get("domicile_state") or mapped.get("location", {}).get("state"),
        "date_of_birth": profile_payload.get("date_of_birth") or mapped.get("identity", {}).get("dob"),
        "nationality": profile_payload.get("nationality") or mapped.get("identity", {}).get("nationality"),
        "pwbd_status": pwbd_status,
        "ex_serviceman": bool(
            reservations_view.get("is_ex_serviceman") or profile_payload.get("ex_serviceman")
        ),
        "service_years": (
            reservations_view.get("service_years")
            if reservations_view.get("service_years") is not None
            else profile_payload.get("service_years")
        ),
        "disability_code": reservations_view.get("disability_code"),
        "languages_known": mapped.get("preferences", {}).get("languages_known") or [],
        "family_income_annual": reservations_view.get("family_income_annual"),
        "ews_certificate_available": reservations_view.get("ews_certificate_available"),
    }
    profile = UserProfile(**profile_payload)

    education = [UserEducation(**row) for row in (mapped.get("education") or [])]

    # Attempts come from two tables (migration 049):
    #   * aspirant_exam_attempts — exam-family scope (career-wide, e.g.
    #     SSC-CGL). The mapper already reads this. exam_ref_id is the
    #     canonical FK to public.exams; legacy exam_id is the fallback.
    #   * aspirant_recruitment_attempts — recruitment/post scope. Already
    #     fetched above (recruitment_attempt_rows) so it can feed the
    #     cache key; reused here to build the engine-shaped records.
    exam_attempts: list[UserExamAttempts] = []
    for row in mapped.get("attempts") or []:
        exam_attempts.append(
            UserExamAttempts(
                attempt_scope="exam_family",
                exam_id=row.get("exam_ref_id") or row.get("exam_id") or None,
                attempts_used=row.get("attempts_used") or 0,
            )
        )
    # Recruitment- and post-scoped counts.
    for row in recruitment_attempt_rows:
        rec_id = row.get("recruitment_id")
        if not rec_id:
            continue
        post_id = row.get("post_id")
        exam_attempts.append(
            UserExamAttempts(
                attempt_scope="post" if post_id else "recruitment",
                recruitment_id=rec_id,
                post_id=post_id,
                attempts_used=row.get("attempts_used") or 0,
            )
        )
    exam_credentials = [
        UserExamCredential(**row)
        for row in safe_select(
            supabase, "aspirant_exam_credentials", "exam_key", user_id=user_id
        )
    ]
    user_certifications = [UserCertification(**row) for row in safe_select(supabase, "aspirant_certifications", "certification_name,issuing_body,is_active", user_id=user_id) if row.get("is_active", True)]
    tracked_set = {
        row["recruitment_id"]
        for row in safe_select(
            supabase, "tracked_recruitments", "recruitment_id", user_id=user_id
        )
    }

    # ── 2. Load active posts + their criteria + recruiting org state ───────
    # The reference repo filtered by `recruitments.ingestion_trust_status` —
    # this Supabase project has migrated to `publish_status` (per migration
    # 033). Trust gate is `verified` or `published`; lifecycle gate is
    # `open` or `upcoming`.
    try:
        posts = _load_active_posts_with_criteria(supabase)
    except Exception as exc:  # noqa: BLE001
        log_warning_with_context(logger, "eligibility.posts_fetch_required", exc, user_id=user_id)
        raise DatabaseError("Failed required select on posts") from exc

    # ── 3. Map to PostCriteria ─────────────────────────────────────────────
    post_criteria_list: list[PostCriteria] = []
    for row in posts:
        recruitment = _first(row.get("recruitments"))
        org = _first((recruitment or {}).get("organizations")) if recruitment else None
        ac = _first(row.get("age_criteria"))
        ec = _first(row.get("education_criteria"))
        attempts = row.get("attempt_limits") or []
        age_rules = row.get("age_relaxation_rules") or []
        disability_rows = row.get("post_disability_requirements") or []
        cert_rows = row.get("certification_criteria") or []
        cert_criteria = []
        for c in cert_rows:
            reg = _first(c.get("certifications"))
            # Migration column is `required`; default True to match the
            # database default. Engine field stays named `mandatory`.
            mandatory_val = c.get("required", c.get("mandatory", True))
            cert_criteria.append(CertificationCriteria(
                mandatory=bool(mandatory_val) if mandatory_val is not None else True,
                name=(reg or {}).get("name") or c.get("certification_name"),
                issuer=(reg or {}).get("issuer"),
                aliases=(reg or {}).get("aliases") or [],
            ))

        post_criteria_list.append(
            PostCriteria(
                post_id=row["id"],
                recruitment_id=row["recruitment_id"],
                # recruitments.exam_id (migration 050) is the back-link the
                # engine uses to route exam-family-scoped attempt caps.
                # Nullable for recruitments that haven't been linked yet.
                recruitment_exam_id=(recruitment or {}).get("exam_id"),
                age_criteria=AgeCriteria(**ac) if ac else None,
                education_criteria=EducationCriteria(**ec) if ec else None,
                attempt_limits=[AttemptLimit(**a) for a in attempts],
                age_relaxation_rules=[AgeRelaxationRule(**a) for a in age_rules],
                disability_requirements=[DisabilityRequirement(**d) for d in disability_rows],
                certification_criteria=cert_criteria,
                language_requirements=row.get("language_requirements") or [],
                org_state=(org or {}).get("state") if org else None,
                # bool() guards against None from older posts that pre-date
                # migration 042 — those rows return null until backfilled.
                requires_domicile=bool(row.get("requires_domicile")),
            )
        )

    # ── 4. Required exam credentials per recruitment (optional table) ──────
    rec_ids = list({pc.recruitment_id for pc in post_criteria_list})
    required_map: dict[str, list[str]] = {}
    if rec_ids:
        try:
            req_rows = (
                in_chunks(rec_ids, lambda batch: (
                    supabase.table("recruitment_required_exam_credentials")
                    .select("recruitment_id, exam_key")
                    .in_("recruitment_id", batch)
                    .execute()
                    .data
                ))
                or []
            )
            for r in req_rows:
                required_map.setdefault(r["recruitment_id"], []).append(r["exam_key"])
        except Exception as exc:  # noqa: BLE001
            # Table is optional in some deployments — log and continue.
            logger.info("recruitment_required_exam_credentials skipped: %s", exc)

    for pc in post_criteria_list:
        pc.required_exam_keys = required_map.get(pc.recruitment_id, [])

    # ── 5. Run batch engine ────────────────────────────────────────────────
    existing_rows = (
        supabase.table("eligibility_results")
        .select("post_id, recruitment_id, profile_hash, criteria_hash, rules_version, computed_at")
        .eq("user_id", user_id)
        .execute()
        .data
        or []
    )
    existing_by_post = {row.get("post_id"): row for row in existing_rows if row.get("post_id")}
    # Pre-compute per-post criteria hashes so the skip check and the upsert
    # write below agree exactly. The skip cache is a 3-way match: profile,
    # criteria, and engine rules version must all be identical to the row we
    # wrote last time. Any mismatch — including legacy NULL columns from
    # rows written before this migration — forces a recompute.
    criteria_hash_by_post = {pc.post_id: _criteria_hash(pc) for pc in post_criteria_list}
    skip_ids = {
        pc.post_id
        for pc in post_criteria_list
        if (
            (existing_by_post.get(pc.post_id) or {}).get("profile_hash") == profile_hash
            and (existing_by_post.get(pc.post_id) or {}).get("criteria_hash") == criteria_hash_by_post[pc.post_id]
            and (existing_by_post.get(pc.post_id) or {}).get("rules_version") == RULES_VERSION
        )
    }
    to_compute = [pc for pc in post_criteria_list if pc.post_id not in skip_ids]
    results = check_eligibility_batch(
        profile,
        education,
        exam_attempts,
        exam_credentials,
        to_compute,
        user_certifications=user_certifications,
    )

    # ── 6. Upsert into eligibility_results ─────────────────────────────────
    now = datetime.now(timezone.utc).isoformat()
    upsert_rows = [
        {
            "user_id": user_id,
            "post_id": r.post_id,
            "recruitment_id": r.recruitment_id,
            "is_eligible": r.result.is_eligible,
            "is_conditional": r.result.is_conditional,
            "fail_reasons": r.result.fail_reasons,
            # Full rule-by-rule verdict, JSONB. Lets admins audit *why* a
            # candidate fell into eligible / conditional / ineligible without
            # re-running the engine.
            "checks": [c.model_dump() for c in r.result.checks],
            "computed_at": now,
            "profile_hash": profile_hash,
            "criteria_hash": criteria_hash_by_post[r.post_id],
            "rules_version": RULES_VERSION,
        }
        for r in results
    ]
    if upsert_rows:
        try:
            supabase.table("eligibility_results").upsert(
                upsert_rows, on_conflict="user_id,post_id"
            ).execute()
        except Exception as exc:  # noqa: BLE001
            errors.append(f"Cache write failed: {exc}")

    # ── 7. Emit notification_alerts for matched recruitments ───────────────
    eligible_by_rec: dict[str, bool] = {}  # True = eligible, False = conditional only
    for r in results:
        if r.result.is_eligible:
            eligible_by_rec[r.recruitment_id] = True
        elif r.result.is_conditional and r.recruitment_id not in eligible_by_rec:
            eligible_by_rec[r.recruitment_id] = False

    alerts_inserted = 0
    if eligible_by_rec:
        prefs_rows = safe_select(
            supabase,
            "aspirant_preferences",
            "target_exams, preferred_sectors",
            user_id=user_id,
        )
        prefs = prefs_rows[0] if prefs_rows else {}
        target_exams = [str(x).lower() for x in (prefs.get("target_exams") or [])]
        preferred_sectors = [str(x).lower() for x in (prefs.get("preferred_sectors") or [])]

        rec_meta_rows: list[dict[str, Any]] = []
        try:
            rec_meta_rows = (
                in_chunks(eligible_by_rec.keys(), lambda batch: (
                    supabase.table("recruitments")
                    .select("id, name, organizations(type)")
                    .in_("id", batch)
                    .execute()
                    .data
                ))
                or []
            )
        except Exception as exc:  # noqa: BLE001
            log_warning_with_context(
                logger,
                "eligibility.recruitment_meta_fetch",
                exc,
                user_id=user_id,
                recruitment_count=len(eligible_by_rec),
            )

        meta_map = {row["id"]: row for row in rec_meta_rows}

        alert_rows = []
        for rec_id, strict_eligible in eligible_by_rec.items():
            meta = meta_map.get(rec_id, {})
            org_obj = _first(meta.get("organizations")) or {}
            name = str(meta.get("name") or "").lower()
            org_type = str(org_obj.get("type") or "").lower()
            alert_rows.append(
                {
                    "user_id": user_id,
                    "recruitment_id": rec_id,
                    "alert_type": "new_match",
                    "is_read": False,
                    "priority": 3,
                    "sent_at": now,
                    "alert_event_id": None,
                    "explanation": {
                        "is_tracked": rec_id in tracked_set,
                        "is_eligible": strict_eligible is True,
                        "matched_exam": any(t in name for t in target_exams),
                        "matched_sector": org_type in preferred_sectors,
                        "matched_type": False,
                    },
                }
            )

        try:
            inserted = (
                supabase.table("notification_alerts")
                .upsert(alert_rows, on_conflict="user_id,recruitment_id,alert_type")
                .execute()
            )
            alerts_inserted = len(inserted.data or [])
        except Exception as exc:  # noqa: BLE001
            errors.append(f"Alert write failed: {exc}")

    eligible = sum(1 for r in results if r.result.is_eligible)
    conditional = sum(1 for r in results if r.result.is_conditional)

    return {
        "processed": len(results),
        "skipped": len(skip_ids),
        "eligible": eligible,
        "conditional": conditional,
        "alerts_inserted": alerts_inserted,
        "errors": errors,
    }


async def run_eligibility_for_user_async(
    user_id: str,
    supabase: Client,
) -> dict[str, Any]:
    """Compatibility async API for FastAPI endpoints.

    Note: recompute path intentionally remains sync for write-path safety and
    deterministic behavior across eligibility_results + alert upserts.
    This is an async compatibility wrapper, not true async DB I/O.
    """
    return run_eligibility_for_user(user_id, supabase)


# ─── Read helpers (used by /api/eligibility/results/me[/all]) ────────────────


# The `checks` JSONB column is persisted on every recompute (see #129) — it
# carries the full rule-by-rule verdict including `is_unverifiable` per
# rule. Surfacing it here unlocks admin/audit UI without changing endpoint
# code: the API handlers just return whatever these helpers produce.
_RESULT_SELECT = (
    "post_id, recruitment_id, is_eligible, is_conditional, fail_reasons, checks, computed_at, "
    "posts ( "
    "post_name, group_type, pay_level, "
    "salary_details ( pay_level, basic_pay_min, basic_pay_max, in_hand_estimate ), "
    "vacancies ( category, vacancy_count ), "
    "recruitments ( "
    "name, year, notification_date, apply_start_date, apply_end_date, status, "
    "organizations ( name, type ) ) )"
)

_RESULT_SELECT_ALL = (
    "post_id, recruitment_id, is_eligible, is_conditional, fail_reasons, checks, computed_at, "
    "posts ( "
    "post_name, group_type, pay_level, "
    "recruitments ( name, year, apply_end_date, status, organizations ( name, type ) ) )"
)


def get_eligible_recruitments(user_id: str, supabase: Client) -> list[dict[str, Any]]:
    """Eligible + conditional rows, eligible first."""
    try:
        return (
            supabase.table("eligibility_results")
            .select(_RESULT_SELECT)
            .eq("user_id", user_id)
            .or_("is_eligible.eq.true,is_conditional.eq.true")
            .order("is_eligible", desc=True)
            .order("computed_at", desc=True)
            .execute()
            .data
            or []
        )
    except Exception as exc:  # noqa: BLE001
        log_warning_with_context(logger, "eligibility.get_eligible_recruitments", exc, user_id=user_id)
        return []


async def get_eligible_recruitments_async(
    user_id: str, supabase: AsyncClient | Client
) -> list[dict[str, Any]]:
    if isinstance(supabase, Client):
        # Compatibility path for sync client.
        return get_eligible_recruitments(user_id, supabase)
    try:
        out = await (
            supabase.table("eligibility_results")
            .select(_RESULT_SELECT)
            .eq("user_id", user_id)
            .or_("is_eligible.eq.true,is_conditional.eq.true")
            .order("is_eligible", desc=True)
            .order("computed_at", desc=True)
            .execute()
        )
        return out.data or []
    except Exception as exc:  # noqa: BLE001
        log_warning_with_context(logger, "eligibility.get_eligible_recruitments_async", exc, user_id=user_id)
        return []




def get_all_eligibility_results(user_id: str, supabase: Client) -> list[dict[str, Any]]:
    """Every row, eligible first then conditional then ineligible."""
    try:
        return (
            supabase.table("eligibility_results")
            .select(_RESULT_SELECT_ALL)
            .eq("user_id", user_id)
            .order("is_eligible", desc=True)
            .order("is_conditional", desc=True)
            .execute()
            .data
            or []
        )
    except Exception as exc:  # noqa: BLE001
        log_warning_with_context(logger, "eligibility.get_all_results", exc, user_id=user_id)
        return []


async def get_all_eligibility_results_async(
    user_id: str, supabase: AsyncClient | Client
) -> list[dict[str, Any]]:
    if isinstance(supabase, Client):
        return get_all_eligibility_results(user_id, supabase)
    try:
        out = await (
            supabase.table("eligibility_results")
            .select(_RESULT_SELECT_ALL)
            .eq("user_id", user_id)
            .order("is_eligible", desc=True)
            .order("is_conditional", desc=True)
            .execute()
        )
        return out.data or []
    except Exception as exc:  # noqa: BLE001
        log_warning_with_context(logger, "eligibility.get_all_results_async", exc, user_id=user_id)
        return []
