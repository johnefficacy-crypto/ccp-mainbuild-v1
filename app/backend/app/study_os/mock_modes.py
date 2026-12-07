"""Generated-mock MODES (MOCK-FIX-2, D2 / D2-M2): per-section targets + timing.

Pure, stdlib-only. Three modes over one phase's OBJECTIVE sections (descriptive
sections are never part of a generated MCQ mock — MOCK-FIX-1, D3):

* ``full``  — every objective section at its pattern ``question_count``.
* ``short`` — total = round(25% × the objective sections' pattern total), split
  across the sections in proportion to their pattern counts by largest
  remainder (ties → the larger section, then pattern order); every section gets
  at least 1. Time = pattern time × (selected ÷ pattern count), PER SECTION
  when every objective section has its own duration (each rounded up, min 1),
  else for the phase. SSC tier-i: 15 × 7/25 = 4.2 → 5, 15 × 6/25 = 3.6 → 4,
  so 5 + 4 + 4 + 4 = 17 min.
* ``topic`` — one objective section, ``question_count`` ∈ {10, 20, 30}, the pool
  optionally narrowed to up to 10 topic / microtopic ids of that section's
  mapped subjects (the narrowing itself lives in ``mock_blueprint_selection``).

Marks and negative marking are the same in every mode (``study_os.marking``);
nothing here touches them.

Rounding (documented choices):
  * short total: half-up (``round(x)`` with .5 → up), so 0.25 × 2 = 0.5 → 1.
  * floor 1 keeps the total fixed: a unit moves from the largest allocation
    (ties → larger pattern count, then pattern order) to the empty section. Only
    when every section already sits at 1 does the total grow.
  * time: every computed minute value is rounded UP to the whole minute
    (exact ``Fraction`` arithmetic, so 60 × 25/100 is 15, never 15.0000001 → 16).
"""
from __future__ import annotations

import math
from fractions import Fraction

MODE_FULL = "full"
MODE_SHORT = "short"
MODE_TOPIC = "topic"
MODES = (MODE_FULL, MODE_SHORT, MODE_TOPIC)

TOPIC_QUESTION_COUNTS = (10, 20, 30)
MAX_TOPIC_IDS = 10
SHORT_SHARE = Fraction(1, 4)

REASON_DURATION_MISSING = "duration_missing"
REASON_POOL_BELOW_TARGET = "pool_below_target"
REASON_SELECTION_BELOW_TARGET = "selection_below_question_count"
REASON_THIN_MCQ_POOL = "thin_mcq_pool"

# Verdict reasons (diagnostics.readiness_verdict) that block a section in EVERY
# mode: structure, locked coverage and marking. ``thin_mcq_pool`` (the ≥30
# depth floor) gates the full mock only; short and topic mocks need the pool to
# cover their own, smaller target.
_STRUCTURAL_BLOCKING = ("no_sections", "no_objective_sections", "missing_structure", "no_locked_coverage")


class ModeRequestInvalid(ValueError):
    """A start request whose mode fields do not fit the phase (→ HTTP 422)."""


def _int(value) -> int:
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        return 0


def _blocking_reasons() -> set[str]:
    from app.study_os.marking import MARKING_REASONS

    return {*_STRUCTURAL_BLOCKING, *MARKING_REASONS}


# ── B. Per-section targets ──────────────────────────────────────────────────


def short_total(pattern_total: int) -> int:
    """round(25% × pattern_total), half up."""
    return math.floor(SHORT_SHARE * _int(pattern_total) + Fraction(1, 2))


def short_targets(sections: list[dict]) -> dict:
    """D2-M2: ``{section_id: count}`` for a short mock over ``sections`` (in order)."""
    counts = [(s.get("section_id"), _int(s.get("question_count"))) for s in sections]
    pattern_total = sum(c for _, c in counts)
    if pattern_total == 0:
        return {sid: 0 for sid, _ in counts}
    total = short_total(pattern_total)

    quotas = [Fraction(total * c, pattern_total) for _, c in counts]
    alloc = [math.floor(q) for q in quotas]
    left = total - sum(alloc)
    # Largest remainder; ties → larger pattern count, then pattern order.
    order = sorted(
        range(len(counts)), key=lambda i: (-(quotas[i] - alloc[i]), -counts[i][1], i)
    )
    for i in order[:left]:
        alloc[i] += 1

    # Floor 1 per section, total kept fixed where possible.
    for i, (_, c) in enumerate(counts):
        if c > 0 and alloc[i] == 0:
            donors = [j for j in range(len(alloc)) if alloc[j] > 1]
            if donors:
                donor = min(donors, key=lambda j: (-alloc[j], -counts[j][1], j))
                alloc[donor] -= 1
            alloc[i] = 1
    return {sid: alloc[i] for i, (sid, _) in enumerate(counts)}


def section_targets(
    mode: str,
    sections: list[dict],
    *,
    section_id: str | None = None,
    question_count: int | None = None,
) -> dict:
    """``{section_id: target}`` for one mode over a phase's objective ``sections``.

    Raises ``ModeRequestInvalid`` for an unknown mode, a topic ``section_id``
    that is not one of ``sections`` or a topic count outside 10/20/30.
    """
    if mode == MODE_FULL:
        return {s.get("section_id"): _int(s.get("question_count")) for s in sections}
    if mode == MODE_SHORT:
        return short_targets(sections)
    if mode == MODE_TOPIC:
        if question_count not in TOPIC_QUESTION_COUNTS:
            raise ModeRequestInvalid(
                f"question_count must be one of {list(TOPIC_QUESTION_COUNTS)} for a topic mock"
            )
        if not any(str(s.get("section_id")) == str(section_id) for s in sections):
            raise ModeRequestInvalid("section_id is not an objective section of this phase")
        match = next(s for s in sections if str(s.get("section_id")) == str(section_id))
        return {match.get("section_id"): int(question_count)}
    raise ModeRequestInvalid(f"unknown mode {mode!r}; expected one of {list(MODES)}")


# ── C. Time limit ───────────────────────────────────────────────────────────


def _ceil_mins(value: Fraction) -> int:
    return max(1, math.ceil(value))


def _sectional(sections: list[dict]) -> bool:
    return bool(sections) and all(s.get("duration_mins") is not None for s in sections)


def _phase_base(phase_duration_mins, has_excluded_sections: bool):
    """The phase duration, usable ONLY when no section was excluded from the
    mock (a descriptive paper's time is inside the phase's total)."""
    if phase_duration_mins is None or has_excluded_sections:
        return None
    return Fraction(_int(phase_duration_mins))


def full_time_limit(sections, *, phase_duration_mins, has_excluded_sections) -> int | None:
    """Sum of the objective sections' durations, else the phase duration (only
    when nothing was excluded), else ``None`` (``duration_missing``)."""
    if _sectional(sections):
        return sum(_int(s.get("duration_mins")) for s in sections)
    base = _phase_base(phase_duration_mins, has_excluded_sections)
    return int(base) if base else None


def time_per_question(section, sections, *, phase_duration_mins, has_excluded_sections):
    """Minutes per question for one section as a ``Fraction``, or ``None``.

    The section's own duration ÷ its pattern count; else the phase duration ÷
    the phase's objective pattern count (same exclusion rule as the full mock).
    """
    count = _int(section.get("question_count"))
    if section.get("duration_mins") is not None and count:
        return Fraction(_int(section.get("duration_mins")), count)
    base = _phase_base(phase_duration_mins, has_excluded_sections)
    objective_total = sum(_int(s.get("question_count")) for s in sections)
    if base and objective_total:
        return base / objective_total
    return None


def time_limit(
    mode: str,
    sections: list[dict],
    targets: dict,
    *,
    phase_duration_mins,
    has_excluded_sections: bool,
) -> dict:
    """``{"time_limit_mins", "section_time_mins", "reasons"}`` for one mode.

    ``sections`` are ALL the phase's objective sections (pattern order);
    ``targets`` the mode's per-section counts. ``section_time_mins`` is per
    section id when the phase is sectional (every objective section has its own
    duration), else ``{}``. ``time_limit_mins`` is ``None`` with reason
    ``duration_missing`` when no time resolves.
    """
    unresolved = {"time_limit_mins": None, "section_time_mins": {}, "reasons": [REASON_DURATION_MISSING]}
    if mode == MODE_FULL:
        mins = full_time_limit(
            sections, phase_duration_mins=phase_duration_mins,
            has_excluded_sections=has_excluded_sections,
        )
        if mins is None:
            return unresolved
        per = (
            {s.get("section_id"): _int(s.get("duration_mins")) for s in sections}
            if _sectional(sections) else {}
        )
        return {"time_limit_mins": mins, "section_time_mins": per, "reasons": []}

    if mode == MODE_SHORT:
        # Sectional phase: each section's duration × (its selected ÷ its
        # pattern count), rounded up per section, min 1 min. Otherwise the
        # phase base × (selected ÷ pattern total), rounded up.
        pattern_total = sum(_int(s.get("question_count")) for s in sections)
        selected = sum(_int(v) for v in targets.values())
        if not pattern_total:
            return unresolved
        if _sectional(sections):
            per = {}
            for s in sections:
                count = _int(s.get("question_count"))
                sel = _int(targets.get(s.get("section_id")))
                if count and sel:
                    per[s.get("section_id")] = _ceil_mins(
                        Fraction(_int(s.get("duration_mins"))) * sel / count
                    )
            return {"time_limit_mins": sum(per.values()), "section_time_mins": per, "reasons": []}
        base = _phase_base(phase_duration_mins, has_excluded_sections)
        if not base:
            return unresolved
        return {
            "time_limit_mins": _ceil_mins(base * Fraction(selected, pattern_total)),
            "section_time_mins": {},
            "reasons": [],
        }

    if mode == MODE_TOPIC:
        ((section_id, n),) = targets.items()
        section = next(s for s in sections if s.get("section_id") == section_id)
        tpq = time_per_question(
            section, sections, phase_duration_mins=phase_duration_mins,
            has_excluded_sections=has_excluded_sections,
        )
        if tpq is None:
            return unresolved
        mins = _ceil_mins(tpq * _int(n))
        return {"time_limit_mins": mins, "section_time_mins": {section_id: mins}, "reasons": []}

    raise ModeRequestInvalid(f"unknown mode {mode!r}")


def time_per_question_secs(tpq: Fraction | None) -> float | None:
    return None if tpq is None else round(float(tpq * 60), 1)


# ── E. Per-mode section readiness ───────────────────────────────────────────


def section_status(
    verdict_section: dict | None,
    *,
    mode: str,
    target: int,
    same_tier: int,
    other_tier: int = 0,
    selected: int | None = None,
) -> dict:
    """``{section_id, target, usable, reasons}`` for one targeted section.

    Reasons come from the section's readiness verdict — structure, locked
    coverage and marking block every mode; the full mock also keeps the
    ≥``min_per_section`` depth floor (``thin_mcq_pool``) — plus
    ``pool_below_target`` when the usable pool (same tier, then the fallback
    tier up to the shortfall — ``diagnostics.usable_pool``) is below the target,
    and ``selection_below_question_count`` when a pool that covers the target
    still selected fewer (a blocking source-mix minimum).
    """
    from app.exam_intelligence.diagnostics import usable_pool

    vs = verdict_section or {}
    keep = _blocking_reasons()
    if mode == MODE_FULL:
        keep = keep | {REASON_THIN_MCQ_POOL}
    reasons = [r for r in (vs.get("reasons") or []) if r in keep]
    usable = usable_pool(_int(same_tier), _int(other_tier), _int(target))
    if usable < _int(target):
        reasons.append(REASON_POOL_BELOW_TARGET)
    elif selected is not None and selected < _int(target):
        reasons.append(REASON_SELECTION_BELOW_TARGET)
    return {
        "section_id": vs.get("section_id"),
        "target": _int(target),
        "usable": usable,
        "reasons": reasons,
    }


def outcome_for(statuses: list[dict], time_reasons: list[str]) -> str:
    """``blocked`` when any section has a blocking reason or the time does not
    resolve; ``thin_bank`` when only pool reasons remain; else ``ready``."""
    blocking = _blocking_reasons() | {REASON_DURATION_MISSING}
    all_reasons = [r for s in statuses for r in s.get("reasons") or []] + list(time_reasons)
    if not statuses or blocking & set(all_reasons):
        return "blocked"
    if all_reasons:
        return "thin_bank"
    return "ready"
