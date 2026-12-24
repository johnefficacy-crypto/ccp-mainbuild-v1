"""Section-wise question SELECTION + relaxation ladder for generated mocks (A-PR2).

NON-MUTATING. This service CONSUMES the A-PR1 blueprint envelope/payload
(``mock_blueprint.build_blueprint_payload``) and fills the two slots A-PR1 left
empty: ``selector_snapshot`` and ``question_ids``. It writes NOTHING — no DB
write, no ``mock_generated_blueprints`` insert (A-PR3), no attempt start, no
personalization (A-PR5), no exposure tracking (A-PR4), no content seeding.

WHAT IT DOES
  1. For each AUTHORED section in the A-PR1 envelope, builds the eligible pool
     using the EXACT readiness base-pool predicate from
     ``diagnostics.selectable_mcq_depth`` — reviewer_status in the caller's
     selectable set, MCQ only (``_SELECTABLE_QUESTION_TYPES``; 'msq'/'integer'
     are NOT generated-selectable while scoring is single-option — §4a / D1),
     is_current/is_current_based EXCLUDED, e2e_fixture excluded (#683) / NULL
     provenance retained, not-expired — scoped to the section's subjects
     (``diagnostics.section_subject_ids``: its exam_phase_section_subjects rows,
     else its own subject_id — the same subjects the verdict sums). The
     selection pool is therefore EQUAL to the pool the A-PR1 verdict was computed
     over (pinned by the pool-match guard test).
  1a. TIER-1: for an officer exam the pool also carries foundation-tier
     authored rows (tagged ``authored_scope.OTHER_TIER_KEY``;
     ``authored_scope.TIER_FALLBACK``). They are drawn only when the section's
     same-tier set is smaller than its ``question_count``, and never more than
     that shortfall; a source-mix policy is applied once to the combined
     selection. Their ids are recorded per section in ``tier_fallback_ids``.
  2. Fills up to the section's AUTHORED ``question_count`` (the structural target,
     NOT ``min_per_section`` which is the readiness threshold), reusing the
     difficulty-apportionment (largest-remainder) + thin-bucket backfill BEHAVIOR
     from ``mock_engine._criteria_difficulty_targets``.
  3. Applies the relaxation ladder ONLY within the structural envelope, in this
     fixed order: exposure-cooldown → personalization → source-mix →
     difficulty-mix. Exposure cooldown is live when the caller passes the
     user's seen-set (EXPO-1, ``mock_exposure``); personalization (A-PR5) does
     not exist yet and stays an explicit INERT no-op rung. Source-mix is enforced ONLY when the
     envelope section carries mix targets (Wave 5); absent targets → no source-mix
     enforcement. Section count, timing, marking, section lock and interface mode
     are NEVER relaxed.
  4. Deterministic ordering: a stable id sort, or — when the caller passes a
     ``seed`` (EXPO-1: the attempt's blueprint id) — a shuffle keyed on a stable
     hash of (seed, id). Same seed → same ``question_ids``; no unseeded
     randomness.
  5. Populates ``selector_snapshot`` honestly (per-section eligible-pool count,
     selected count, shortfall, which rungs relaxed, source_basis) and
     ``question_ids``. When a section's eligible pool < ``question_count`` it
     returns a structured shortfall and PROPAGATES thin_bank — it never silently
     under-fills and reports ready.

PARKED — TEMPLATE-PATH POOL DIVERGENCE (do NOT change here): the template attempt
path ``mock_engine._select_criteria_question_ids`` / ``select_questions_for_template``
build a LOOSER pool than readiness — statuses ['verified','published','live'],
NO question_type filter and NO is_current exclusion. A-PR2 deliberately does NOT
reuse that pool (it would diverge from the verdict). Aligning the template path is
parked for a later PR; this module leaves it byte-identical to main and only
reuses its difficulty-apportionment LOGIC.
"""
from __future__ import annotations

import logging

from app.exam_intelligence.authored_scope import is_other_tier_row
from app.exam_intelligence.diagnostics import (
    authored_pool_rows,
    _E2E_FIXTURE_SOURCE_TYPE,
    _SELECTABLE_QUESTION_TYPES,
    _fetch_all,
    _not_expired,
    section_subject_ids,
    selectable_mcq_depth,  # re-exported for callers/tests that pin pool ≡ readiness
)
from app.study_os import mock_exposure, mock_fixed_tests
from app.study_os.mock_blueprint import build_blueprint_payload
# Reuse the apportionment LOGIC only — NOT the looser criteria pool (see PARKED).
from app.study_os.mock_engine import _criteria_difficulty_targets

logger = logging.getLogger("career_copilot.study_os.mock_blueprint_selection")

# Relaxation ladder, fixed order. Each rung may RELAX a soft constraint to reach
# the structural question_count; the hard envelope (count/timing/marking/lock/
# interface) is never relaxed. Personalization is inert until A-PR5; exposure
# cooldown is live when a seen-set is passed (EXPO-1).
_LADDER = ("exposure_cooldown", "personalization", "source_mix", "difficulty_mix")

# Constraints the ladder must NEVER relax (recorded in selector_snapshot so the
# guarantee is auditable, not just implied).
_NON_RELAXABLE = (
    "section_count",
    "timing",
    "negative_marking",
    "section_lock",
    "interface_mode",
)

_POOL_PREDICATE_NOTE = (
    "diagnostics.selectable_mcq_depth base pool: reviewer_status in selectable, "
    "MCQ only (msq/integer not generated-selectable while scoring is "
    "single-option), is_current/is_current_based excluded, e2e_fixture excluded "
    "/ NULL provenance retained, not-expired; scoped by section subject_id. "
    "Equals the pool the readiness verdict was computed over."
)

# Scope hierarchy for policy resolution: topic > subject > phase > exam.
# The most specific active policy that matches wins; ties broken by creation order.
_POLICY_SCOPE_PRIORITY = ("topic_id", "subject_id", "exam_phase_id", "exam_id")


def _resolve_source_mix_policy(
    sb,
    *,
    exam_id: str,
    exam_phase_id: str | None = None,
    subject_id: str | None = None,
    topic_id: str | None = None,
) -> tuple[dict | None, dict | None, dict | None]:
    """Return the most-specific active source-mix policy or ``(None, None, None)``.

    Queries ``mock_source_mix_policies`` with the scope hierarchy:
    topic > subject > phase > exam.  Returns a 3-tuple:
    - ``mix``: ``{source_kind: target_ratio}`` suitable for ``_apportion_order``
    - ``constraints``: ``{source_kind: {"min": float, "max": float, "fallback": str}}``
      for enforcement in ``_select_section`` after selection
    - ``policy_meta``: audit dict with ``policy_ids``, ``scope_level``, and scope IDs

    All three are None when no policy applies. ``topic_id`` must be provided by
    the caller for topic-scoped policies to apply; section-level callers pass None
    and only subject/phase/exam-scoped policies match.
    """
    try:
        rows = (
            sb.table("mock_source_mix_policies")
            .select(
                "id, exam_id, exam_phase_id, subject_id, topic_id, "
                "source_kind, target_ratio, minimum_ratio, maximum_ratio, "
                "fallback_policy, is_active"
            )
            .eq("exam_id", exam_id)
            .eq("is_active", True)
            .execute()
            .data
        ) or []
    except Exception as _exc:
        # "relation does not exist" → table not yet deployed → fail-open (backward compat).
        # Any other failure (transient, auth, unexpected) → fail-closed to avoid silently
        # running a blueprint without its configured policy.
        msg = str(_exc).lower()
        if any(kw in msg for kw in ("does not exist", "undefined_table", "42p01")):
            logger.debug("mock_source_mix_policies not deployed; skipping policy resolution")
            return None, None, None
        logger.error("mock_source_mix_policies query failed unexpectedly: %s", _exc)
        raise RuntimeError(f"source_mix_policy query failed: {_exc}") from _exc

    if not rows:
        return None, None, None

    # Filter to rows that match the current scope at each level.
    def _scope_matches(row: dict) -> bool:
        if row.get("topic_id") and row["topic_id"] != topic_id:
            return False
        if row.get("subject_id") and row["subject_id"] != subject_id:
            return False
        if row.get("exam_phase_id") and row["exam_phase_id"] != exam_phase_id:
            return False
        return True

    candidates = [r for r in rows if _scope_matches(r)]
    if not candidates:
        return None, None, None

    # Pick the most-specific scope by priority: topic → subject → phase → exam.
    def _specificity(row: dict) -> int:
        for priority, col in enumerate(_POLICY_SCOPE_PRIORITY):
            if row.get(col):
                return priority  # lowest index = most specific; sort ascending
        return len(_POLICY_SCOPE_PRIORITY)

    candidates.sort(key=_specificity)
    best_specificity = _specificity(candidates[0])
    winning_rows = [r for r in candidates if _specificity(r) == best_specificity]

    # Collapse winning rows into target-ratio and constraints dicts.
    # Duplicate source_kind entries at the same scope level are a configuration
    # error — log a warning and use the first-encountered row only.
    mix: dict[str, float] = {}
    constraints: dict[str, dict] = {}
    for r in winning_rows:
        sk = r.get("source_kind")
        if not sk:
            continue
        if sk in mix:
            logger.warning(
                "duplicate source_kind=%r at same policy scope "
                "(exam=%s phase=%s subject=%s topic=%s); "
                "using first-encountered row, ignoring id=%s",
                sk, exam_id, exam_phase_id, subject_id, topic_id, r.get("id"),
            )
            continue
        mix[sk] = float(r.get("target_ratio") or 0)
        constraints[sk] = {
            "min": float(r.get("minimum_ratio") or 0),
            "max": float(r.get("maximum_ratio") or 1),
            "fallback": r.get("fallback_policy") or "relax_to_available",
        }

    if not mix:
        return None, None, None

    # Determine the scope level that won (for audit trail in selector_snapshot).
    _scope_name_for_col = {
        "topic_id": "topic", "subject_id": "subject",
        "exam_phase_id": "phase", "exam_id": "exam",
    }
    scope_level = next(
        (_scope_name_for_col[col] for col in _POLICY_SCOPE_PRIORITY if candidates[0].get(col)),
        "exam",
    )
    policy_meta = {
        "policy_ids": [r["id"] for r in winning_rows if r.get("id")],
        "scope_level": scope_level,
        "exam_id": exam_id,
        "exam_phase_id": exam_phase_id,
        "subject_id": subject_id,
        "topic_id": topic_id,
    }
    return mix, constraints, policy_meta


def _exam_base_pool(sb, *, exam_id: str, selectable_statuses, now_iso: str) -> list[dict]:
    """Eligible BASE pool for the exam, matching selectable_mcq_depth EXACTLY.

    Fetched once for the exam (the bank has no phase column) and partitioned by
    subject_id per section downstream. Mirrors the diagnostic predicate term for
    term so selection ≡ readiness; deterministically ordered by id.
    """
    statuses = list(selectable_statuses or [])
    if not statuses:
        return []
    rows = _fetch_all(
        lambda: sb.table("mock_question_bank")
        .select(
            "id, exam_id, subject_id, topic_id, microtopic_id, difficulty, question_type, "
            "reviewer_status, is_current, is_current_based, valid_until, "
            "source_type, source_kind, pyq_question_id"
        )
        .eq("exam_id", exam_id)
        .in_("reviewer_status", statuses)
        .in_("question_type", list(_SELECTABLE_QUESTION_TYPES))
        .or_(f"source_type.is.null,source_type.neq.{_E2E_FIXTURE_SOURCE_TYPE}")
    )
    # REG-CORPUS-02: multi-exam authored rows (exam_id NULL) whose primary topic
    # carries this exam's topic-exam key. Same predicate as selectable_mcq_depth.
    # TIER-1: both tiers are read; other-tier rows come back tagged
    # (authored_scope.OTHER_TIER_KEY) and only fill a short section.
    rows = rows + authored_pool_rows(sb, exam_id=exam_id, statuses=statuses, include_other_tier=True)

    # Active-lineage guard: pyq-derived questions are only selectable when a
    # corresponding active projection exists. The invalidation trigger already
    # downgrades reviewer_status to 'draft', but this Python-layer check is
    # belt-and-suspenders against trigger failures or manual status overrides.
    pyq_rows = [r for r in rows if r.get("pyq_question_id")]
    active_mock_ids: set[str] = set()
    if pyq_rows:
        try:
            proj_rows = (
                sb.table("pyq_mock_question_projections")
                .select("mock_question_id")
                .eq("sync_status", "active")
                .execute()
                .data
            ) or []
            active_mock_ids = {p["mock_question_id"] for p in proj_rows}
        except Exception:
            logger.warning(
                "pyq_mock_question_projections query failed; "
                "excluding all pyq-derived questions from pool (fail-closed)"
            )

    pool = [
        r
        for r in rows
        if _not_expired(r.get("valid_until"), now_iso)
        # is_current / is_current_based are segmented OUT of the base pool by the
        # diagnostic; the base mock must not draw time-bound items.
        and not (bool(r.get("is_current")) or bool(r.get("is_current_based")))
        # Active-lineage guard: skip pyq questions with no active projection.
        and (not r.get("pyq_question_id") or r.get("id") in active_mock_ids)
    ]
    pool.sort(key=lambda r: str(r.get("id")))  # stable, unseeded ordering
    return pool


def _apportion_order(rows: list[dict], target: int, mix: dict, key: str, *, default=None):
    """Order ``rows`` so a ``mix`` over ``key`` is front-loaded, then backfilled.

    Reuses ``_criteria_difficulty_targets`` (largest-remainder rounding) for the
    per-bucket targets and the thin-bucket backfill pattern from
    ``_select_criteria_question_ids`` — same LOGIC, applied to the readiness pool.
    Returns ``(ordered_rows, relaxed)`` where ``relaxed`` is True when a bucket
    was too thin and the deficit had to be drawn from other buckets.
    """
    buckets: dict = {}
    for r in rows:
        bk = r.get(key)
        if bk is None and default is not None:
            bk = default
        buckets.setdefault(bk, []).append(r)
    chosen: list[dict] = []
    used: set = set()
    for bucket, t in _criteria_difficulty_targets(mix, target).items():
        for r in buckets.get(bucket, [])[:t]:
            chosen.append(r)
            used.add(r["id"])
    relaxed = False
    if len(chosen) < target:
        for r in rows:  # backfill from the rest of the eligible pool (in id order)
            if r["id"] in used:
                continue
            chosen.append(r)
            used.add(r["id"])
            relaxed = True
            if len(chosen) >= target:
                break
    # Append any still-unused rows so ordering is total + deterministic.
    for r in rows:
        if r["id"] not in used:
            chosen.append(r)
            used.add(r["id"])
    return chosen, relaxed


def _enforce_source_mix_constraints(
    chosen_ids: list[str],
    pool: list[dict],
    target: int,
    source_mix_constraints: dict | None,
    rungs: list[dict],
    *,
    limited_ids: set | None = None,
    limit: int = 0,
) -> list[str] | None:
    """Apply a policy's max/min source ratios to ``chosen_ids`` (drawn from
    ``pool``). Appends constraint rungs to ``rungs``. Returns the adjusted ids,
    or None when a minimum with ``fallback_policy='block'`` is unmet.

    ``limited_ids`` / ``limit`` (TIER-1): the max-cap backfill may add at most
    ``limit`` rows from ``limited_ids`` in total, so a combined same-tier +
    fallback selection never takes more other-tier rows than the shortfall.
    """
    # ── min/max constraint enforcement ────────────────────────────────────────
    if source_mix_constraints and chosen_ids and target > 0:
        pool_by_id = {r["id"]: r for r in pool}
        chosen_rows = [pool_by_id[qid] for qid in chosen_ids if qid in pool_by_id]
        n = len(chosen_rows)

        def _src(r: dict) -> str | None:
            return r.get("source_kind") or r.get("source_type") or None

        # ── combined maximum-ratio enforcement (single pass, all caps at once) ─
        # Max caps run BEFORE min checks: the max pass may rebalance chosen_rows
        # (e.g. trim excess pyq and backfill authored), which can lift a source's
        # ratio above its minimum threshold.  Evaluating mins on the pre-rebalance
        # selection would block valid configurations.
        active_caps: dict[str, int] = {
            sk: int(c.get("max", 1.0) * n)
            for sk, c in source_mix_constraints.items()
            if c.get("max", 1.0) < 1.0
        }
        if active_caps:
            pre_counts: dict[str, int] = {}
            for r in chosen_rows:
                sk2 = _src(r)
                if sk2:
                    pre_counts[sk2] = pre_counts.get(sk2, 0) + 1
            pre_n = n

            violated = {sk2 for sk2, cap in active_caps.items()
                        if pre_counts.get(sk2, 0) > cap}
            if violated:
                caps_left = dict(active_caps)
                new_chosen: list[str] = []
                for qid in chosen_ids:
                    r = pool_by_id.get(qid)
                    sk2 = _src(r) if r else None
                    if sk2 in caps_left and caps_left[sk2] <= 0:
                        continue  # over this source's cap
                    new_chosen.append(qid)
                    if sk2 in caps_left:
                        caps_left[sk2] -= 1
                # Backfill: only add rows that fit within all remaining caps.
                already = set(new_chosen)
                for r in pool:
                    if len(new_chosen) >= target:
                        break
                    if r["id"] in already:
                        continue
                    if (
                        limited_ids is not None
                        and r["id"] in limited_ids
                        and sum(1 for q in new_chosen if q in limited_ids) >= limit
                    ):
                        continue  # TIER-1: never more fallback rows than allowed
                    sk2 = _src(r)
                    if sk2 in active_caps and caps_left.get(sk2, 0) <= 0:
                        continue  # would exceed this source's cap
                    new_chosen.append(r["id"])
                    already.add(r["id"])
                    if sk2 in active_caps:
                        caps_left[sk2] -= 1
                chosen_ids = new_chosen
                chosen_rows = [pool_by_id[qid] for qid in chosen_ids if qid in pool_by_id]
                n = len(chosen_rows)
                for sk2 in sorted(violated):
                    cap = active_caps[sk2]
                    pre_count = pre_counts.get(sk2, 0)
                    final_count = sum(1 for r in chosen_rows if _src(r) == sk2)
                    final_ratio = final_count / n if n > 0 else 0.0
                    max_ratio_val = source_mix_constraints[sk2].get("max", 1.0)
                    status = (
                        "enforced_max_ratio"
                        if final_ratio <= max_ratio_val + 1e-9
                        else "enforced_max_ratio_partial"
                    )
                    rungs.append({
                        "rung": "source_mix_max_constraint",
                        "status": status,
                        "source_kind": sk2,
                        "actual_ratio": round(pre_count / pre_n if pre_n > 0 else 0.0, 4),
                        "final_ratio": round(final_ratio, 4),
                        "maximum_ratio": max_ratio_val,
                        "was_count": pre_count,
                        "capped_to": cap,
                        "relaxed": True,
                    })

        # ── per-source minimum-ratio check (evaluated on post-max chosen_rows) ─
        # Runs after max enforcement so that rebalancing that lifts a source above
        # its minimum threshold is not falsely blocked by the pre-rebalance ratio.
        for sk, c in source_mix_constraints.items():
            sk_count = sum(1 for r in chosen_rows if _src(r) == sk)
            actual_ratio = sk_count / n if n > 0 else 0.0
            min_ratio = c.get("min", 0.0)
            fallback = c.get("fallback", "relax_to_available")
            if actual_ratio < min_ratio:
                if fallback == "block":
                    logger.warning(
                        "source_mix minimum_ratio constraint blocked selection: "
                        "source_kind=%r actual=%.3f min=%.3f target=%d",
                        sk, actual_ratio, min_ratio, target,
                    )
                    rungs.append({
                        "rung": "source_mix_min_constraint",
                        "status": "blocked_min_ratio_unmet",
                        "source_kind": sk,
                        "actual_ratio": round(actual_ratio, 4),
                        "minimum_ratio": min_ratio,
                        "relaxed": False,
                    })
                    return None
                else:
                    logger.warning(
                        "source_mix minimum_ratio not met but fallback=relax_to_available: "
                        "source_kind=%r actual=%.3f min=%.3f; proceeding with available",
                        sk, actual_ratio, min_ratio,
                    )

    return chosen_ids


def _ladder_select(candidates: list[dict], target: int, *, source_mix, difficulty_mix, rungs) -> list[str]:
    """Source-mix + difficulty-mix rungs over ``candidates`` (in their order)."""
    # ── source-mix rung — only when the envelope carries mix targets (Wave 5) ──
    if source_mix:
        candidates, src_relaxed = _apportion_order(candidates, target, source_mix, "source_kind")
        rungs.append({"rung": "source_mix", "status": "applied", "relaxed": src_relaxed})
    else:
        rungs.append({"rung": "source_mix", "status": "not_applicable_no_targets", "relaxed": False})

    # ── difficulty-mix rung — apportion when configured, else straight fill ──
    if difficulty_mix:
        ordered, diff_relaxed = _apportion_order(
            candidates, target, difficulty_mix, "difficulty", default="medium"
        )
        rungs.append({"rung": "difficulty_mix", "status": "applied", "relaxed": diff_relaxed})
        return [r["id"] for r in ordered[:target]]
    rungs.append({"rung": "difficulty_mix", "status": "applied_no_mix", "relaxed": False})
    return [r["id"] for r in candidates[:target]]


def _select_section(
    pool: list[dict],
    target: int,
    *,
    source_mix: dict | None,
    source_mix_constraints: dict | None = None,
    difficulty_mix: dict | None,
    seen: dict | None = None,
    seed: str | None = None,
    now=None,
):
    """Run the relaxation ladder over one section's eligible pool.

    Returns ``(question_ids, rungs)``. ``rungs`` lists every ladder rung in fixed
    order with its status + whether it relaxed — so the snapshot reflects exactly
    what happened, including the inert A-PR5 personalization rung.

    ``source_mix_constraints`` is ``{source_kind: {"min": float, "max": float,
    "fallback": str}}`` from ``_resolve_source_mix_policy``. When provided,
    minimum_ratio is enforced after apportionment: if the selected proportion of
    a source_kind is below its minimum and fallback_policy is 'block', the
    section returns no questions and a blocking rung status.

    EXPO-1: ``seed`` replaces the id order with ``mock_exposure.seeded_order``.
    ``seen`` (``{question_id: SeenEntry}``) activates the exposure-cooldown rung:
    the ladder runs over the rows outside their cooldown first; a shortfall is
    refilled from the cooling rows, oldest answer first (wrong before correct on
    a tie). The section never gets fewer questions than without a cooldown. The
    rung records ``cooldown_excluded`` (pool rows held back) and
    ``cooldown_refill`` (of those, drawn back in).
    """
    if seed is not None:
        pool = mock_exposure.seeded_order(pool, seed)

    if seen is None:
        cooldown = {"rung": "exposure_cooldown", "status": "inert_a_pr4_not_implemented", "relaxed": False}
        fresh, cooling = list(pool), []
    else:
        from datetime import datetime, timezone

        now = now or datetime.now(timezone.utc)
        fresh = [r for r in pool if not mock_exposure.is_cooling(seen.get(str(r["id"])), now)]
        cooling = sorted(
            (r for r in pool if mock_exposure.is_cooling(seen.get(str(r["id"])), now)),
            key=lambda r: mock_exposure.refill_key(seen[str(r["id"])], str(r["id"])),
        )
        cooldown = {
            "rung": "exposure_cooldown",
            "status": "applied",
            "relaxed": False,
            "cooldown_excluded": len(cooling),
            "cooldown_refill": 0,
        }
    rungs: list[dict] = [
        cooldown,
        {"rung": "personalization", "status": "inert_a_pr5_not_implemented", "relaxed": False},
    ]

    if target <= 0:
        rungs.append({"rung": "source_mix", "status": "skipped_zero_target", "relaxed": False})
        rungs.append({"rung": "difficulty_mix", "status": "skipped_zero_target", "relaxed": False})
        return [], rungs

    chosen_ids = _ladder_select(
        fresh, target, source_mix=source_mix, difficulty_mix=difficulty_mix, rungs=rungs
    )
    if cooling and len(chosen_ids) < target:
        refill = [r["id"] for r in cooling[: target - len(chosen_ids)]]
        chosen_ids = chosen_ids + refill
        cooldown["cooldown_refill"] = len(refill)
        cooldown["relaxed"] = True

    # Source-mix caps backfill from the fresh rows before the cooling ones.
    chosen_ids = _enforce_source_mix_constraints(
        chosen_ids, fresh + cooling, target, source_mix_constraints, rungs
    )
    if chosen_ids is None:
        return [], rungs
    return chosen_ids, rungs


def _not_adaptable(rungs: list[dict], detail: str) -> dict:
    from app.study_os.adaptive_mix import REASON_SECTION_NOT_ADAPTABLE

    for r in rungs:
        if r.get("rung") == "personalization":
            r.update({"status": "not_adaptable", "detail": detail})
    return {
        "eligible": False,
        "reason": REASON_SECTION_NOT_ADAPTABLE,
        "detail": detail,
        "topics": [],
        "exploration_count": 0,
        "shortfall_filled": 0,
    }


def _select_adaptive_section(
    pool: list[dict],
    target: int,
    *,
    adaptive,
    source_mix,
    source_mix_constraints,
    difficulty_mix,
    seen,
    seed,
    now,
):
    """ADAPT-1 personalization rung for one section → ``(ids, rungs, record)``.

    Without ``adaptive`` this is exactly ``_select_section`` (record None). A
    section that fails A10 selects exactly as SHORT (same seed, same history)
    with the rung marked ``not_adaptable``. An eligible section takes the
    adaptive picks (``adaptive_mix.plan_section``) and fills any shortfall with
    the SHORT ladder over the rest of the pool (no duplicates); a source-mix
    policy is applied once to the combined selection.
    """
    kw = dict(source_mix=source_mix, difficulty_mix=difficulty_mix, seen=seen, seed=seed, now=now)
    if adaptive is None:
        ids, rungs = _select_section(pool, target, source_mix_constraints=source_mix_constraints, **kw)
        return ids, rungs, None

    from app.study_os import adaptive_mix

    verdict = adaptive_mix.section_eligibility(pool, adaptive)
    if not verdict["eligible"] or target <= 0:
        ids, rungs = _select_section(pool, target, source_mix_constraints=source_mix_constraints, **kw)
        record = _not_adaptable(rungs, "topic_depth" if target > 0 else "zero_target")
        record.update(topics_in_section=verdict["topics"], topics_deep=verdict["topics_deep"])
        return ids, rungs, record

    from datetime import datetime, timezone

    now = now or datetime.now(timezone.utc)
    picked, plan, exploration = adaptive_mix.plan_section(
        pool, target, signals=adaptive, seen=seen, seed=seed, now=now,
    )
    picked_set = set(picked)
    rest = [r for r in pool if r["id"] not in picked_set]
    fill_ids, rungs = _select_section(rest, target - len(picked), source_mix_constraints=None, **kw)
    if seed is not None:
        ordered_pool = mock_exposure.seeded_order(pool, seed)
    else:
        ordered_pool = list(pool)
    chosen = _enforce_source_mix_constraints(
        picked + fill_ids, ordered_pool, target, source_mix_constraints, rungs
    )
    if chosen is None:
        return [], rungs, _not_adaptable(rungs, "source_mix_blocked")
    final = set(chosen)
    kept = [i for i in picked if i in final]
    if len(kept) != len(picked):
        # A source-mix cap trimmed adaptive picks: recount the plan honestly.
        by_id = {r["id"]: r for r in pool}
        counts: dict = {}
        for i in kept:
            node = adaptive_mix.row_node(by_id[i], adaptive)
            counts[node] = counts.get(node, 0) + 1
        plan = [dict(p, count=counts.get(p["topic_id"], 0)) for p in plan if counts.get(p["topic_id"])]
    for r in rungs:
        if r.get("rung") == "exposure_cooldown" and seen is not None:
            r["cooldown_excluded"] = sum(
                1 for row in pool if mock_exposure.is_cooling(seen.get(str(row["id"])), now)
            )
        if r.get("rung") == "personalization":
            r.update({
                "status": "applied_adaptive",
                "relaxed": len(kept) < target,
                "adaptive_picks": len(kept),
                "shortfall_filled": len(chosen) - len(kept),
            })
    record = {
        "eligible": True,
        "topics": plan,
        "exploration_count": min(exploration, len(kept)),
        "adaptive_count": len(kept),
        "shortfall_filled": len(chosen) - len(kept),
        "topics_in_section": verdict["topics"],
        "topics_deep": verdict["topics_deep"],
    }
    return chosen, rungs, record


def build_blueprint_with_selection(
    sb,
    *,
    exam_id: str,
    exam_phase_id: str,
    user_id: str,
    source: str = "exam_realistic",
    selectable_statuses,
    verified_status,
    min_per_section,
    min_locked_coverage,
    targets_for=None,
    topic_ids=None,
    seen=None,
    seed: str | None = None,
    adaptive=None,
    elective_for=None,
    fixed_test: dict | None = None,
) -> dict:
    """A-PR1 envelope + A-PR2 section-wise selection, non-mutating.

    Builds the A-PR1 payload (envelope + computed readiness verdict), then for
    every authored section selects question ids from the readiness base pool and
    fills ``selector_snapshot`` + ``question_ids``. Threshold/vocabulary inputs
    are forwarded to A-PR1 unchanged (no defaults baked here — A-PR1 hard-validates
    them). Returns the enriched payload; nothing is written.

    Outcome handling: a section whose eligible pool < its authored question_count
    yields a structured selection shortfall and downgrades a ready phase to
    thin_bank — selection never under-fills and still reports ready. thin_bank /
    blocked outcomes from A-PR1 are preserved.

    MOCK-FIX-2 (modes): ``targets_for`` — called with the phase's objective
    envelope sections — returns ``{section_id: target}``; only those sections are
    selected (and kept in ``section_snapshot``), each at its target instead of
    the authored count. ``topic_ids`` narrows the targeted sections' pool to rows
    whose ``topic_id`` or ``microtopic_id`` is one of them. Without either, the
    selection is exactly the full-pattern one. Tier-first + fallback, the
    difficulty / source-mix ladder and the deterministic ordering are unchanged.

    EXPO-1: ``seed`` (the attempt's pre-minted blueprint id) orders each pool
    with ``mock_exposure.seeded_order`` — same seed, same selection. ``seen``
    (``mock_exposure.load_seen_set``) activates the exposure-cooldown rung. Each
    section records ``cooldown_excluded`` / ``cooldown_refill``. Neither touches
    the readiness verdict (built above, before selection) or the section counts.

    ADAPT-1: ``adaptive`` (``adaptive_signals.AdaptiveSignals``) fills the
    personalization rung for each section that does not need the TIER-1
    fallback and passes A10 (``_select_adaptive_section``); every other section,
    and every call without ``adaptive``, selects exactly as before.

    MOCK-SIZE-1: ``fixed_test`` (``{"kind": "topic_10" | "subject_25",
    "topic_order": [...]}``, topic mode only) hands the targeted section to
    ``mock_fixed_tests.select``: exactly the test's count with its fixed
    difficulty mix, or nothing when fewer are available. Cooldown and tier
    order are as above; source-mix ratios do not apply to a fixed test. The
    section records it under ``fixed_test``. Without it nothing changes. For a
    topic test the caller passes the topic's whole subtree as ``topic_ids``
    (MOCK-SIZE-2).
    """
    from datetime import datetime, timezone

    # A-PR1 builds the envelope + verdict and hard-validates the readiness inputs.
    payload = build_blueprint_payload(
        sb,
        exam_id=exam_id,
        exam_phase_id=exam_phase_id,
        user_id=user_id,
        source=source,
        selectable_statuses=selectable_statuses,
        verified_status=verified_status,
        min_per_section=min_per_section,
        min_locked_coverage=min_locked_coverage,
        # PACK-SEL-1 (E2): the one elective section this mock serves; the
        # envelope and the verdict come back without the others.
        elective_for=elective_for,
    )

    sections = payload.get("section_snapshot") or []
    targets = targets_for(sections) if targets_for is not None else None
    if targets is not None:
        sections = [s for s in sections if s.get("section_id") in targets]
        payload["section_snapshot"] = sections
    topic_filter = {str(t) for t in (topic_ids or [])}
    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()

    selector_sections: list[dict] = []
    all_question_ids: list[str] = []
    any_selection_shortfall = False

    # No authored sections (blocked / no_sections): leave selector empty, keep
    # A-PR1's blocked semantics intact.
    base_pool = (
        _exam_base_pool(sb, exam_id=exam_id, selectable_statuses=selectable_statuses, now_iso=now_iso)
        if sections
        else []
    )

    # TIER-1: tier keys appear in the selector snapshot only when the exam's
    # pool holds other-tier rows, so every other exam's snapshot is unchanged.
    report_tiers = any(is_other_tier_row(r) for r in base_pool)

    # The subjects each section draws from: one read of the mapping per phase.
    subjects_by_section = section_subject_ids(sb, sections) if sections else {}

    for sec in sections:
        subject_id = sec.get("subject_id")
        target_raw = sec.get("question_count")
        pattern_count = int(target_raw) if target_raw not in (None, "") else 0
        target = int(targets[sec.get("section_id")]) if targets is not None else pattern_count

        mapped_subjects = set(subjects_by_section.get(sec.get("section_id")) or [subject_id])
        eligible = [r for r in base_pool if r.get("subject_id") in mapped_subjects]
        if topic_filter:
            # MOCK-FIX-2 topic mock: only the chosen topics / microtopics.
            eligible = [
                r for r in eligible
                if str(r.get("topic_id")) in topic_filter
                or str(r.get("microtopic_id")) in topic_filter
            ]

        # Resolve source-mix: envelope wins if explicitly set, else DB policy.
        # topic_id is None here because sections are subject-scoped and may span
        # multiple topics; topic-level policies must be resolved at topic granularity
        # by callers that have a single topic_id in scope.
        envelope_mix = sec.get("source_mix")
        if envelope_mix:
            resolved_mix = envelope_mix
            resolved_constraints = None  # envelope carries target ratios only
            policy_meta: dict | None = None
            mix_source = "envelope"
        else:
            # topic_id is None here: sections span multiple topics and topic-level
            # policy resolution must be done at topic granularity by callers that
            # hold a single topic_id.  Topic-context policies are deferred to PR-7.
            resolved_mix, resolved_constraints, policy_meta = _resolve_source_mix_policy(
                sb,
                exam_id=exam_id,
                exam_phase_id=exam_phase_id,
                subject_id=subject_id,
                topic_id=None,
            )
            mix_source = "db_policy" if resolved_mix else "none"
        if fixed_test is not None:
            # MOCK-SIZE-1: a fixed test has its own mix; no source-mix ratios.
            resolved_mix, resolved_constraints, policy_meta = None, None, None
            mix_source = "not_applied_fixed_test"

        # TIER-1. Step 1: today's eligible set — exam-owned rows, untiered and
        # same-tier authored rows. Step 2, only when that set is smaller than the
        # section's count: fill exactly the shortfall from the other tier's rows
        # of the same subjects (officer exams only — authored_scope.TIER_FALLBACK),
        # through the same ladder (difficulty/source mix).
        same_tier = [r for r in eligible if not is_other_tier_row(r)]
        other_tier = [r for r in eligible if is_other_tier_row(r)]
        tier_fallback_ids: list[str] = []
        fixed_record = None
        if fixed_test is not None:
            # MOCK-SIZE-1: fixed count + fixed difficulty mix (+ topic spread).
            chosen_ids, rungs, fixed_record = mock_fixed_tests.select(
                same_tier, other_tier, kind=fixed_test["kind"],
                topic_order=fixed_test.get("topic_order"),
                seen=seen, seed=seed, now=now,
            )
            tier_fallback_ids = fixed_record["tier_fallback_ids"]
            fallback_rungs, adaptive_record = [], None
        elif len(same_tier) < target and other_tier:
            # Source-mix ratios are a property of the whole section, so each
            # step runs the ladder without them and the policy's caps/minimums
            # are applied once, to the combined selection.
            step1_ids, rungs = _select_section(
                same_tier, target, source_mix=resolved_mix,
                source_mix_constraints=None, difficulty_mix=sec.get("difficulty_mix"),
                seen=seen, seed=seed, now=now,
            )
            allowed = target - len(same_tier)
            step2_ids, fallback_rungs = _select_section(
                other_tier, target - len(step1_ids), source_mix=resolved_mix,
                source_mix_constraints=None, difficulty_mix=sec.get("difficulty_mix"),
                seen=seen, seed=seed, now=now,
            )
            other_ids = {r["id"] for r in other_tier}
            combined = _enforce_source_mix_constraints(
                step1_ids + step2_ids[:allowed], same_tier + other_tier, target,
                resolved_constraints, rungs, limited_ids=other_ids, limit=allowed,
            )
            if combined is None:
                chosen_ids, status = [], "blocked_min_ratio_unmet"
            else:
                chosen_ids = combined
                tier_fallback_ids = [i for i in chosen_ids if i in other_ids]
                status = "applied" if tier_fallback_ids else "no_rows"
            rungs.append({
                "rung": "tier_fallback",
                "status": status,
                "relaxed": bool(tier_fallback_ids),
                "rungs": fallback_rungs,
            })
        else:
            chosen_ids, rungs, adaptive_record = _select_adaptive_section(
                same_tier,
                target,
                adaptive=adaptive,
                source_mix=resolved_mix,
                source_mix_constraints=resolved_constraints,
                difficulty_mix=sec.get("difficulty_mix"),
                seen=seen, seed=seed, now=now,
            )
            fallback_rungs = []
        if adaptive is not None and len(same_tier) < target and other_tier:
            adaptive_record = _not_adaptable(rungs, "tier_fallback")
        selected_count = len(chosen_ids)
        shortfall = max(0, target - selected_count)
        if shortfall > 0:
            any_selection_shortfall = True

        # Count actual selected questions per source_kind for the audit trail.
        eligible_by_id = {r["id"]: r for r in eligible}
        actual_source_counts: dict[str, int] = {}
        for qid in chosen_ids:
            sk = (eligible_by_id.get(qid) or {}).get("source_kind", "unknown")
            actual_source_counts[sk] = actual_source_counts.get(sk, 0) + 1

        relaxed_rungs = [r["rung"] for r in rungs if r.get("relaxed")]
        selector_sections.append(
            {
                "section_id": sec.get("section_id"),
                "subject_id": subject_id,
                "section_label": sec.get("section_label"),
                "question_count": target,           # authored count, or the mode's target
                "eligible_pool_count": len(same_tier),  # == readiness base_depth(subject)
                "selected_count": selected_count,
                "shortfall": shortfall,
                "relaxed_rungs": relaxed_rungs,
                "rungs": rungs,
                "source_basis": "readiness_base_pool",
                # Source-mix provenance and actual allocation for audit trail.
                "source_mix_resolved": resolved_mix,
                "source_mix_constraints": resolved_constraints,
                "source_mix_actual_counts": actual_source_counts,
                "source_mix_source": mix_source,
                "source_mix_policy_meta": policy_meta,
            }
        )
        if targets is not None:
            selector_sections[-1]["pattern_question_count"] = pattern_count
        if adaptive is not None:
            selector_sections[-1]["adaptive"] = adaptive_record
        if fixed_record is not None:
            selector_sections[-1]["fixed_test"] = fixed_record
        if seen is not None:
            # EXPO-1: same-tier + fallback-tier rows held back / drawn back.
            cd = [r for r in rungs + fallback_rungs if r.get("rung") == "exposure_cooldown"]
            selector_sections[-1]["cooldown_excluded"] = sum(r.get("cooldown_excluded", 0) for r in cd)
            selector_sections[-1]["cooldown_refill"] = sum(r.get("cooldown_refill", 0) for r in cd)
        if report_tiers:
            # TIER-1: other-tier rows available / drawn (fallback only).
            selector_sections[-1]["other_tier_pool_count"] = len(other_tier)
            selector_sections[-1]["tier_fallback_ids"] = tier_fallback_ids
        all_question_ids.extend(chosen_ids)

    # Fill the two A-PR1 slots.
    payload["selector_snapshot"] = {
        "ladder": list(_LADDER),
        "non_relaxable": list(_NON_RELAXABLE),
        "pool_predicate": _POOL_PREDICATE_NOTE,
        "sections": selector_sections,
        "any_shortfall": any_selection_shortfall,
    }
    payload["question_ids"] = all_question_ids

    # Propagate thin_bank when selection cannot fill an otherwise-ready section's
    # structural count — never silently under-fill and keep reporting ready.
    if payload.get("outcome") == "ready" and any_selection_shortfall:
        payload["outcome"] = "thin_bank"
        payload["selection_downgraded_ready_to_thin_bank"] = True
        payload["section_shortfall"] = [
            {
                "section_id": s["section_id"],
                "subject_id": s["subject_id"],
                "section_label": s["section_label"],
                "question_count": s["question_count"],
                "selected_count": s["selected_count"],
                "shortfall": s["shortfall"],
                "reasons": ["selection_below_question_count"],
            }
            for s in selector_sections
            if s["shortfall"] > 0
        ]

    return payload
