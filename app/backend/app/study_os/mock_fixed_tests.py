"""MOCK-SIZE-1 — the draw for the two fixed tests of the ``topic`` mode.

``topic_10`` (one topic, 10 questions) and ``subject_25`` (one whole section,
25 questions) — ``mock_modes.TEST_KINDS``. Pure: rows in, ids out. The caller
(``mock_blueprint_selection``) hands over the section's pool exactly as every
other mode sees it (readiness base pool, already narrowed to the topic for a
topic test, split by tier), so readiness ≡ selection still holds.

Rules, in the order they bind:

1. SIZE (M5). ``available`` = ``diagnostics.usable_pool(same tier, other tier,
   count)`` — the rows the test may draw, cooled-down rows included. Below the
   count nothing is selected: the test is not offered, never served short.
2. TIER-1, as today. Other-tier rows are used only when the same-tier rows
   are fewer than the count, and never more than that shortfall — except for
   the easy-band fill (rule 4).
3. EXPO-1, as today. Each tier is drawn fresh rows first (seeded order); rows
   still cooling down come in only when the fresh ones cannot reach the count,
   oldest answer first.
4. DIFFICULTY MIX (M4), inside each of those steps. The step wants what the
   mix still lacks. A band that is short is filled from medium, then the other
   band; medium is filled from easy, then hard. A missing tag counts as
   medium. The mix actually served is recorded.
   EASY-BAND FILL (MOCK-SIZE-2, T2): when the step's same-tier easy rows are
   fewer than the easy questions it wants, the gap is taken from the other
   tier's easy rows (fresh rows in the fresh step, cooling rows only in the
   cooling step) BEFORE any band stands in for easy. Medium and hard never
   borrow this way. Only an officer-tier exam has other-tier rows
   (``authored_scope.TIER_FALLBACK``), so a foundation exam is unchanged.
5. SPREAD (M2, subject test). Rows are taken round-robin over topics — covered
   topics in coverage order, then any other topic — one row per topic per
   round, until the topics that still have questions fill the count.

Same seed + same history → the same ids.
"""
from __future__ import annotations

from datetime import datetime, timezone

from app.exam_intelligence.diagnostics import usable_pool
from app.study_os import mock_exposure, mock_modes

BANDS = ("easy", "medium", "hard")
# M4 fill order for a band the pool cannot cover.
_FILL = {"easy": ("medium", "hard"), "medium": ("easy", "hard"), "hard": ("medium", "easy")}
# When a step has fewer slots than the mix still lacks, the lack is cut here
# first (medium is kept longest, then easy — the same preference as the fill).
_TRIM = ("hard", "easy", "medium")


def band(row: dict) -> str:
    """The row's difficulty band; a missing or unknown tag counts as medium."""
    value = str(row.get("difficulty") or "").strip().lower()
    return value if value in BANDS else "medium"


def mix_of(rows: list[dict]) -> dict:
    """``{easy, medium, hard}`` counts over ``rows``."""
    out = {b: 0 for b in BANDS}
    for r in rows:
        out[band(r)] += 1
    return out


def _topic_queues(rows: list[dict], topic_order) -> list[dict]:
    """Per topic ``{band: [rows]}``, covered topics first in coverage order,
    then the rest in the order they first appear in ``rows``."""
    by_topic: dict = {}
    for r in rows:
        by_topic.setdefault(str(r.get("topic_id")), {b: [] for b in BANDS})[band(r)].append(r)
    rank = {str(t): i for i, t in enumerate(topic_order or [])}
    first = {k: i for i, k in enumerate(by_topic)}
    return [by_topic[k] for k in sorted(by_topic, key=lambda k: (rank.get(k, len(rank)), first[k]))]


def _wants(lacking: dict, need: int) -> dict:
    """What the mix still lacks per band, trimmed to ``need`` slots."""
    wants = {b: max(0, int(lacking.get(b, 0))) for b in BANDS}
    for b in _TRIM:
        over = sum(wants.values()) - need
        if over <= 0:
            break
        wants[b] -= min(wants[b], over)
    return wants


def _pick(rows: list[dict], lacking: dict, need: int, topic_order) -> list[dict]:
    """Up to ``need`` of ``rows`` (kept in their order per topic and band):
    the bands the mix still lacks first, then the M4 fill, round-robin over
    topics throughout. Takes every row when there are fewer than ``need``."""
    wants = _wants(lacking, min(need, len(rows)))
    queues = _topic_queues(rows, topic_order)
    picked: list[dict] = []

    # In-band: each round gives every topic one row, from the band still most
    # wanted that the topic can serve.
    progressed = True
    while progressed and sum(wants.values()) > 0:
        progressed = False
        for q in queues:
            open_bands = [b for b in BANDS if wants[b] > 0 and q[b]]
            if not open_bands:
                continue
            b = max(open_bands, key=lambda x: (wants[x], -BANDS.index(x)))
            picked.append(q[b].pop(0))
            wants[b] -= 1
            progressed = True

    # Fill a short band from the next band in the M4 order.
    for short in BANDS:
        for source in _FILL[short]:
            progressed = True
            while progressed and wants[short] > 0:
                progressed = False
                for q in queues:
                    if wants[short] <= 0:
                        break
                    if q[source]:
                        picked.append(q[source].pop(0))
                        wants[short] -= 1
                        progressed = True
    return picked


def select(
    same_tier: list[dict],
    other_tier: list[dict],
    *,
    kind: str,
    topic_order=None,
    seen: dict | None = None,
    seed: str | None = None,
    now: datetime | None = None,
) -> tuple[list[str], list[dict], dict]:
    """One fixed test over a section's pool → ``(question_ids, rungs, record)``.

    ``question_ids`` is exactly the test's count, or ``[]`` when fewer are
    available (not offered). ``rungs`` mirrors the ladder's shape so the
    selector snapshot reads the same for every mode. ``record`` is the audit
    and attempt metadata: kind, count, available, the target and actual
    difficulty mix, questions per topic and the other-tier ids drawn.
    """
    count = mock_modes.TEST_QUESTION_COUNT[kind]
    mix = mock_modes.TEST_DIFFICULTY_MIX[kind]
    available = usable_pool(len(same_tier), len(other_tier), count)
    use_other = len(same_tier) < count and bool(other_tier)
    now = now or datetime.now(timezone.utc)

    def split(rows: list[dict]) -> tuple[list[dict], list[dict]]:
        if seed is not None:
            rows = mock_exposure.seeded_order(rows, seed)
        if seen is None:
            return list(rows), []
        fresh = [r for r in rows if not mock_exposure.is_cooling(seen.get(str(r["id"])), now)]
        cooling = sorted(
            (r for r in rows if mock_exposure.is_cooling(seen.get(str(r["id"])), now)),
            key=lambda r: mock_exposure.refill_key(seen[str(r["id"])], str(r["id"])),
        )
        return fresh, cooling

    same_fresh, same_cooling = split(same_tier)
    other_fresh, other_cooling = split(other_tier)
    other_ids = {r["id"] for r in other_tier}
    # (rows, the other tier's rows whose easy ones may fill the easy band, cooling)
    stages = [(same_fresh, other_fresh, False), (same_cooling, other_cooling, True)]
    cooling_total = len(same_cooling)
    if use_other:
        stages += [(other_fresh, [], False), (other_cooling, [], True)]
        cooling_total += len(other_cooling)

    chosen: list[dict] = []
    refill = 0
    if available >= count:
        for stage_rows, lenders, is_cooling in stages:
            need = count - len(chosen)
            if need <= 0:
                break
            have = mix_of(chosen)
            lacking = {b: mix[b] - have[b] for b in BANDS}
            taken = {r["id"] for r in chosen}
            rows = [r for r in stage_rows if r["id"] not in taken]
            # T2: borrow exactly the easy gap, so every borrowed row is in-band.
            gap = _wants(lacking, need)["easy"] - mix_of(rows)["easy"]
            if gap > 0:
                easy = [r for r in lenders if band(r) == "easy"]
                if is_cooling and not use_other:
                    cooling_total += len(easy)
                rows = rows + _pick(easy, {"easy": gap}, gap, topic_order)
            got = _pick(rows, lacking, need, topic_order)
            chosen.extend(got)
            if is_cooling:
                refill += len(got)

    actual = mix_of(chosen) if chosen else None
    tier_fallback_ids = [r["id"] for r in chosen if r["id"] in other_ids]
    topic_counts: dict = {}
    for r in chosen:
        key = str(r.get("topic_id"))
        topic_counts[key] = topic_counts.get(key, 0) + 1

    not_applicable = {"status": "not_applicable_fixed_test", "relaxed": False}
    rungs: list[dict] = [
        {
            "rung": "exposure_cooldown",
            "status": "applied" if seen is not None else "not_applied_no_seen_set",
            "relaxed": refill > 0,
            "cooldown_excluded": cooling_total,
            "cooldown_refill": refill,
        },
        {"rung": "personalization", **not_applicable},
        {"rung": "source_mix", **not_applicable},
        {
            "rung": "difficulty_mix",
            "status": "applied_fixed_mix" if chosen else "not_offered",
            "relaxed": bool(chosen) and actual != dict(mix),
        },
    ]
    if use_other or tier_fallback_ids:
        rungs.append({
            "rung": "tier_fallback",
            "status": "applied" if tier_fallback_ids else "no_rows",
            "relaxed": bool(tier_fallback_ids),
            "rungs": [],
        })
    record = {
        "kind": kind,
        "question_count": count,
        "available": available,
        "offered": available >= count,
        "difficulty_mix": {"target": dict(mix), "actual": actual},
        "topic_counts": topic_counts,
        "tier_fallback_ids": tier_fallback_ids,
    }
    return [r["id"] for r in chosen], rungs, record
