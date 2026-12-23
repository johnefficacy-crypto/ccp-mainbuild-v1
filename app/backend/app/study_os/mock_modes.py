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
* ``topic`` — MOCK-SIZE-1: one of two fixed tests over one objective section
  (``TEST_KINDS``). ``topic_10``: exactly one topic of the section's mapped
  subjects, 10 questions. ``subject_25``: the whole section, 25 questions
  spread across its topics. Both carry a fixed difficulty mix
  (``TEST_DIFFICULTY_MIX``; the draw itself lives in ``mock_fixed_tests``) and
  are never served short: below the size the test is not offered
  (``TEST_NEEDS_REASON``). Time = the section's pattern time per question ×
  count, rounded up; with no pattern time, 1 minute per question.
* ``adaptive`` (ADAPT-1) — the SHORT shell exactly (targets, time, marking,
  section order, readiness); only the topic mix inside each adaptable section
  differs (``adaptive_mix``, via the selection's personalization rung).

Time sources, in order (PAPER-TIME-1, PATTERN-DATA-3), per objective section:
  1. the section's own ``duration_mins``;
  2. its paper's time (``paper_duration_mins``, ``paper_label``: a paper whose
     time is stated for the paper, e.g. SEBI Phase I Paper 1, 60 min for four
     20-question tests). The paper's time is shared across that paper's
     objective sections in proportion to their pattern counts: full → the
     paper's whole time, once; short → each section's share × (selected ÷
     pattern count), i.e. paper time × selected ÷ the paper's pattern total,
     rounded up per section; topic → paper time ÷ the paper's pattern total
     per question;
  3. the phase duration (only when no section was excluded and some section
     resolves neither of the above).
SEBI Phase I: Paper 1 (4 × 20 q, 60 min) + Paper 2 (50 q, 40 min) → full
100 min; short (5, 5, 5, 5 + 13) → 4 + 4 + 4 + 4 + 11 = 27 min.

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
# ADAPT-1: the SHORT shell (targets, time, marking, section order, readiness)
# with a per-aspirant topic mix inside each adaptable section.
MODE_ADAPTIVE = "adaptive"
MODES = (MODE_FULL, MODE_SHORT, MODE_TOPIC, MODE_ADAPTIVE)

# MOCK-SIZE-1: the two fixed tests of the ``topic`` mode. The kind is stored
# on the attempt (``template_snapshot.test_kind``).
TEST_TOPIC = "topic_10"
TEST_SUBJECT = "subject_25"
TEST_KINDS = (TEST_TOPIC, TEST_SUBJECT)
TEST_QUESTION_COUNT = {TEST_TOPIC: 10, TEST_SUBJECT: 25}
# Fixed difficulty mix per test (M4). A missing tag counts as medium.
TEST_DIFFICULTY_MIX = {
    TEST_TOPIC: {"easy": 3, "medium": 4, "hard": 3},
    TEST_SUBJECT: {"easy": 8, "medium": 10, "hard": 7},
}
# Not offered below the size (M5 / M8): the reason carries the size.
TEST_NEEDS_REASON = {TEST_TOPIC: "needs_10", TEST_SUBJECT: "needs_25"}
# M6: pace when the pattern states no time for the section.
TEST_DEFAULT_MINS_PER_QUESTION = 1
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


# ── A. Selection kinds (PACK-SEL-1, E1–E3) ──────────────────────────────────
#
# ``exam_phase_sections.selection_kind`` (migrations 287 / 363), carried on a
# section dict only when it is not ``compulsory``:
#   * ``elective``   — the candidate sits ONE section of the phase's elective
#                      group. A full / short / adaptive mock serves exactly one,
#                      chosen at mock start; a topic mock is one section anyway.
#                      v1: every elective section of a phase is one group.
#   * ``qualifying`` — sat by everyone, so it is in every mode like any other
#                      section; its marks are kept out of the attempt's total
#                      (``mock_engine`` / ``attempt_analytics.scoring``).

KIND_ELECTIVE = "elective"
KIND_QUALIFYING = "qualifying"
REASON_ELECTIVE_REQUIRED = "elective_section_required"


def is_elective(section: dict) -> bool:
    return (section or {}).get("selection_kind") == KIND_ELECTIVE


def is_qualifying(section: dict) -> bool:
    return (section or {}).get("selection_kind") == KIND_QUALIFYING


def elective_sections(sections: list[dict]) -> list[dict]:
    """The phase's elective sections, in the order given."""
    return [s for s in sections or [] if is_elective(s)]


def scope_sections(sections: list[dict], elective_section_id) -> list[dict]:
    """``sections`` as one candidate sits them: every non-elective section plus
    the chosen elective. The SAME list object when the phase has no elective
    section, so a phase without electives is untouched. With electives and no
    (or an unknown) choice, no elective section is kept."""
    if not any(is_elective(s) for s in sections or []):
        return sections
    chosen = None if elective_section_id is None else str(elective_section_id)
    return [s for s in sections if not is_elective(s) or str(s.get("section_id")) == chosen]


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
    test_kind: str | None = None,
) -> dict:
    """``{section_id: target}`` for one mode over a phase's objective ``sections``.

    Raises ``ModeRequestInvalid`` for an unknown mode, a topic ``section_id``
    that is not one of ``sections`` or a ``test_kind`` outside ``TEST_KINDS``.
    """
    if mode == MODE_FULL:
        return {s.get("section_id"): _int(s.get("question_count")) for s in sections}
    if mode in (MODE_SHORT, MODE_ADAPTIVE):
        return short_targets(sections)
    if mode == MODE_TOPIC:
        if test_kind not in TEST_KINDS:
            raise ModeRequestInvalid(f"test_kind must be one of {list(TEST_KINDS)}")
        if not any(str(s.get("section_id")) == str(section_id) for s in sections):
            raise ModeRequestInvalid("section_id is not an objective section of this phase")
        match = next(s for s in sections if str(s.get("section_id")) == str(section_id))
        return {match.get("section_id"): TEST_QUESTION_COUNT[test_kind]}
    raise ModeRequestInvalid(f"unknown mode {mode!r}; expected one of {list(MODES)}")


# ── C. Time limit ───────────────────────────────────────────────────────────


def _ceil_mins(value: Fraction) -> int:
    return max(1, math.ceil(value))


def _paper_key(section: dict):
    label = section.get("paper_label")
    return str(label).strip().lower() if label else ("section", section.get("section_id"))


def _paper_totals(sections: list[dict]) -> dict:
    """Pattern question total per paper, over the sections timed by their paper."""
    totals: dict = {}
    for s in sections:
        if s.get("duration_mins") is None and s.get("paper_duration_mins") is not None:
            key = _paper_key(s)
            totals[key] = totals.get(key, 0) + _int(s.get("question_count"))
    return totals


def _paper_rate(section: dict, sections: list[dict]) -> Fraction | None:
    """Minutes per question of a section timed by its paper, else ``None``."""
    if section.get("duration_mins") is not None or section.get("paper_duration_mins") is None:
        return None
    total = _paper_totals(sections).get(_paper_key(section))
    if not total:
        return None
    return Fraction(_int(section.get("paper_duration_mins")), total)


def _section_share(section: dict, sections: list[dict]) -> Fraction | None:
    """The section's own minutes, or its share of its paper's time."""
    if section.get("duration_mins") is not None:
        return Fraction(_int(section.get("duration_mins")))
    rate = _paper_rate(section, sections)
    return None if rate is None else rate * _int(section.get("question_count"))


def _sectional(sections: list[dict]) -> bool:
    """Every objective section has its own time or its paper's."""
    return bool(sections) and all(_section_share(s, sections) is not None for s in sections)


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
        own = sum(_int(s.get("duration_mins")) for s in sections if s.get("duration_mins") is not None)
        papers = {}
        for s in sections:
            if s.get("duration_mins") is None:
                papers[_paper_key(s)] = _int(s.get("paper_duration_mins"))
        return own + sum(papers.values())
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
    rate = _paper_rate(section, sections)
    if rate is not None:
        return rate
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
    duration or its paper's), else ``{}``; a section timed by its paper shows its
    share of the paper's time, rounded up (the full mock's total counts the
    paper's time once, exactly). ``time_limit_mins`` is ``None`` with reason
    ``duration_missing`` when no time resolves.
    """
    unresolved = {"time_limit_mins": None, "section_time_mins": {}, "reasons": [REASON_DURATION_MISSING]}
    if mode == MODE_ADAPTIVE:
        mode = MODE_SHORT  # ADAPT-1 A2: the short mock's scaled time, exactly.
    if mode == MODE_FULL:
        mins = full_time_limit(
            sections, phase_duration_mins=phase_duration_mins,
            has_excluded_sections=has_excluded_sections,
        )
        if mins is None:
            return unresolved
        per = (
            {s.get("section_id"): _ceil_mins(_section_share(s, sections)) for s in sections}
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
                    per[s.get("section_id")] = _ceil_mins(_section_share(s, sections) * sel / count)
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
        # MOCK-SIZE-1 (M6): no pattern time → 1 minute per question; a fixed
        # test is never refused for a missing duration.
        default_pace = tpq is None
        if default_pace:
            tpq = Fraction(TEST_DEFAULT_MINS_PER_QUESTION)
        mins = _ceil_mins(tpq * _int(n))
        return {
            "time_limit_mins": mins,
            "section_time_mins": {section_id: mins},
            "reasons": [],
            "time_basis": "default_pace" if default_pace else "pattern",
        }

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
    test_kind: str | None = None,
) -> dict:
    """``{section_id, target, usable, reasons}`` for one targeted section.

    Reasons come from the section's readiness verdict — structure, locked
    coverage and marking block every mode; the full mock also keeps the
    ≥``min_per_section`` depth floor (``thin_mcq_pool``) — plus
    ``pool_below_target`` when the usable pool (same tier, then the fallback
    tier up to the shortfall — ``diagnostics.usable_pool``) is below the target,
    and ``selection_below_question_count`` when a pool that covers the target
    still selected fewer (a blocking source-mix minimum).

    MOCK-SIZE-1: for a fixed test (``test_kind``) a pool below the size reads
    ``needs_10`` / ``needs_25`` (``TEST_NEEDS_REASON``) instead of
    ``pool_below_target``; ``usable`` is the available count.
    """
    from app.exam_intelligence.diagnostics import usable_pool

    vs = verdict_section or {}
    keep = _blocking_reasons()
    if mode == MODE_FULL:
        keep = keep | {REASON_THIN_MCQ_POOL}
    reasons = [r for r in (vs.get("reasons") or []) if r in keep]
    usable = usable_pool(_int(same_tier), _int(other_tier), _int(target))
    if usable < _int(target):
        reasons.append(TEST_NEEDS_REASON.get(test_kind, REASON_POOL_BELOW_TARGET))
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


# ── D. Timing blocks (MOCK-FIX-3, D4 / MF3-a..d) ────────────────────────────
#
# A timing block is the unit a locked attempt's clock runs on:
#   * ``paper``   — the sections sharing a ``paper_label`` timed by the paper's
#                   ``paper_duration_mins`` (PAPER-TIME-1). Always locked at the
#                   paper boundary.
#   * ``section`` — one section, when the phase is flagged ``sectional``; in a
#                   composite phase that has a paper block, a single section
#                   outside every paper is its own block too.
#   * ``phase``   — the whole phase (composite, no locks), or the run of
#                   non-paper sections between paper blocks.
#
# MF3-d: locks come from an explicit flag (``exam_phases.section_timing``), never
# from per-section durations — SSC CGL Tier I stores 15 min per section yet is one
# composite sitting. MF3-c: a topic mock never locks.
#
# Block time is the share of the mode's ``time_limit_mins`` that belongs to the
# block, so the blocks always add up to the attempt's limit: full → a paper's
# whole time once (or a section's own time); short / adaptive → the sum of the
# block's per-section scaled times, each rounded up exactly as MOCK-FIX-2 rounds
# them (SEBI Phase I short: Paper 1 = 4 + 4 + 4 + 4 = 16, Paper 2 = 11).

SECTION_TIMING_COMPOSITE = "composite"
SECTION_TIMING_SECTIONAL = "sectional"
SECTION_TIMINGS = (SECTION_TIMING_COMPOSITE, SECTION_TIMING_SECTIONAL)

BLOCK_PAPER = "paper"
BLOCK_SECTION = "section"
BLOCK_PHASE = "phase"


def _timed_by_paper(section: dict) -> bool:
    return section.get("duration_mins") is None and section.get("paper_duration_mins") is not None


def _unlocked_plan(time_limit_mins, section_ids: list, *, reason: str, section_timing: str) -> dict:
    return {
        "locked": False,
        "reason": reason,
        "section_timing": section_timing,
        "blocks": [{
            "block_index": 0,
            "kind": BLOCK_PHASE,
            "label": "Whole test",
            "section_ids": list(section_ids),
            "duration_sec": _int(time_limit_mins) * 60,
        }],
    }


def timing_blocks(
    mode: str,
    sections: list[dict],
    targets: dict,
    timing: dict,
    *,
    section_timing: str | None = SECTION_TIMING_COMPOSITE,
    locks_available: bool = True,
) -> dict:
    """The ordered timing-block plan for one mode, frozen at attempt start.

    ``sections`` are the phase's objective sections in pattern order (the order
    the attempt freezes them in); ``targets`` the mode's per-section counts;
    ``timing`` the matching ``time_limit(...)`` result. Returns
    ``{"locked", "reason", "section_timing", "blocks": [{block_index, kind,
    label, section_ids, duration_sec}]}``. An unlocked plan is one ``phase``
    block over every targeted section with the whole limit.

    ``locks_available`` is False when the database cannot hold block runtime
    state yet (migration not applied): every plan is then unlocked.
    """
    flag = section_timing if section_timing in SECTION_TIMINGS else SECTION_TIMING_COMPOSITE
    targeted = [s for s in sections if _int(targets.get(s.get("section_id")))]
    ids = [s.get("section_id") for s in targeted]
    limit = timing.get("time_limit_mins")

    if mode == MODE_TOPIC:
        return _unlocked_plan(limit, ids, reason="topic_mock", section_timing=flag)
    if not locks_available:
        return _unlocked_plan(limit, ids, reason="locks_unavailable", section_timing=flag)
    if limit is None or not _sectional(sections):
        return _unlocked_plan(limit, ids, reason="no_per_unit_time", section_timing=flag)

    # Units in pattern order: consecutive sections of one paper, else one section.
    units: list[dict] = []
    for s in targeted:
        if _timed_by_paper(s):
            key = _paper_key(s)
            if units and units[-1]["kind"] == BLOCK_PAPER and units[-1]["key"] == key:
                units[-1]["sections"].append(s)
                continue
            units.append({"kind": BLOCK_PAPER, "key": key, "label": str(s.get("paper_label")), "sections": [s]})
        else:
            units.append({"kind": BLOCK_SECTION, "key": None, "label": s.get("section_label"), "sections": [s]})
    paper_keys = [u["key"] for u in units if u["kind"] == BLOCK_PAPER]
    if len(paper_keys) != len(set(paper_keys)):
        # A paper split by another section cannot be one block: never lock it.
        return _unlocked_plan(limit, ids, reason="paper_not_contiguous", section_timing=flag)

    if flag == SECTION_TIMING_SECTIONAL:
        grouped = units
    elif paper_keys:
        # Composite with paper(s): lock at each paper boundary; the sections
        # between papers run as one block (a lone section keeps its own name).
        grouped = []
        for u in units:
            if u["kind"] == BLOCK_PAPER or not grouped or grouped[-1]["kind"] == BLOCK_PAPER:
                grouped.append({**u, "sections": list(u["sections"])})
            else:
                grouped[-1]["sections"].extend(u["sections"])
                grouped[-1]["kind"] = BLOCK_PHASE
                grouped[-1]["label"] = "Remaining sections"
    else:
        return _unlocked_plan(limit, ids, reason="composite", section_timing=flag)
    if len(grouped) < 2:
        return _unlocked_plan(limit, ids, reason="single_block", section_timing=flag)

    per_section = timing.get("section_time_mins") or {}
    blocks = []
    for i, u in enumerate(grouped):
        if mode == MODE_FULL:
            if u["kind"] == BLOCK_PAPER:
                mins = _int(u["sections"][0].get("paper_duration_mins"))
            else:
                mins = sum(
                    _int(s.get("duration_mins")) if not _timed_by_paper(s)
                    else _int(per_section.get(s.get("section_id")))
                    for s in u["sections"]
                )
        else:  # short / adaptive: the per-section scaled times, already rounded up
            mins = sum(_int(per_section.get(s.get("section_id"))) for s in u["sections"])
        blocks.append({
            "block_index": i,
            "kind": u["kind"],
            "label": u["label"] or f"Part {i + 1}",
            "section_ids": [s.get("section_id") for s in u["sections"]],
            "duration_sec": mins * 60,
        })
    if sum(b["duration_sec"] for b in blocks) != _int(limit) * 60 or any(b["duration_sec"] <= 0 for b in blocks):
        # Defensive: block times must add up to the attempt's limit exactly.
        return _unlocked_plan(limit, ids, reason="time_mismatch", section_timing=flag)
    return {"locked": True, "reason": flag, "section_timing": flag, "blocks": blocks}
