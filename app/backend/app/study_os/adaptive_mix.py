"""ADAPT-1 — per-section topic mix for the adaptive mock (pure, deterministic).

Inputs per section: the section's same-tier pool (after TIER-1), its SHORT
target ``n``, the aspirant's ``AdaptiveSignals``, the EXPO-1 seen-set and the
attempt seed. Nothing here reads or writes the database.

A10 eligibility: a section adapts only when ≥ ``ADAPT_SECTION_ELIGIBLE_SHARE``
of the topic nodes in its pool have ≥ ``ADAPT_MIN_TOPIC_POOL`` usable rows.

S4 allocation (topics with ≥ 1 usable row only):
  1. exploration quota = floor(ADAPT_EXPLORATION_SHARE × n), from 'new' topics
     in seeded topic order, round-robin, ≤ ADAPT_MAX_PER_TOPIC per topic;
  2. the remaining slots walk weak (accuracy ascending) → due for revision →
     not yet tested, round-robin across a bucket's topics, ≤ 3 per topic;
  3. the caller fills any shortfall with SHORT selection over the rest of the
     pool (no duplicates).

Within one topic (A11 + EXPO-1): only rows outside their cooldown are adaptive
picks (cooling rows stay for the SHORT fill, which refills them oldest-first),
in seeded order; for a weak topic easy/medium rows come first and hard rows only
once no easy/medium row remains (a missing difficulty counts as medium).
"""
from __future__ import annotations

from app.study_os import mock_exposure
from app.study_os.adaptive_signals import (
    ADAPT_EXPLORATION_SHARE,
    ADAPT_MAX_PER_TOPIC,
    ADAPT_MIN_TOPIC_POOL,
    ADAPT_SECTION_ELIGIBLE_SHARE,
    BUCKET_ORDER,
    REASON_NEW,
    REASON_WEAK,
    AdaptiveSignals,
)

REASON_SECTION_NOT_ADAPTABLE = "section_not_adaptable"


def row_node(row: dict, signals: AdaptiveSignals) -> str | None:
    return signals.node_for(row.get("topic_id"), row.get("microtopic_id"))


def group_by_node(rows: list[dict], signals: AdaptiveSignals) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for r in rows:
        node = row_node(r, signals)
        if node:
            out.setdefault(node, []).append(r)
    return out


def section_eligibility(rows: list[dict], signals: AdaptiveSignals) -> dict:
    """A10 verdict for one section's same-tier pool."""
    groups = group_by_node(rows, signals)
    deep = sum(1 for g in groups.values() if len(g) >= ADAPT_MIN_TOPIC_POOL)
    total = len(groups)
    return {
        "eligible": bool(total) and deep / total >= ADAPT_SECTION_ELIGIBLE_SHARE,
        "topics": total,
        "topics_deep": deep,
    }


def _seeded_ids(ids, seed: str | None) -> list[str]:
    rows = [{"id": i} for i in sorted(ids)]
    return [r["id"] for r in (mock_exposure.seeded_order(rows, seed) if seed else rows)]


def _candidates(rows: list[dict], *, weak: bool, seen, now) -> list[dict]:
    fresh = [r for r in rows if not mock_exposure.is_cooling((seen or {}).get(str(r["id"])), now)]
    if not weak:
        return fresh
    easy_medium = [r for r in fresh if (r.get("difficulty") or "medium") != "hard"]
    hard = [r for r in fresh if (r.get("difficulty") or "medium") == "hard"]
    return easy_medium + hard


def plan_section(
    rows: list[dict],
    target: int,
    *,
    signals: AdaptiveSignals,
    seen=None,
    seed: str | None = None,
    now=None,
) -> tuple[list[str], list[dict], int]:
    """``(picked_ids, plan, exploration_count)`` for one eligible section.

    ``rows`` is the section's same-tier pool; ``plan`` is
    ``[{topic_id, topic_name, reason, count}]`` in pick-priority order. Fewer
    than ``target`` ids means the caller fills the rest with SHORT selection.
    """
    if seed:
        rows = mock_exposure.seeded_order(rows, seed)
    groups = group_by_node(rows, signals)
    reason = {node: signals.bucket(node) for node in groups}
    cands = {
        node: _candidates(g, weak=reason[node] == REASON_WEAK, seen=seen, now=now)
        for node, g in groups.items()
    }
    taken: dict[str, int] = {}
    picked: list[str] = []

    def round_robin(nodes: list[str], limit: int) -> None:
        while len(picked) < limit:
            progressed = False
            for node in nodes:
                if len(picked) >= limit:
                    return
                if taken.get(node, 0) >= ADAPT_MAX_PER_TOPIC or not cands[node]:
                    continue
                picked.append(cands[node].pop(0)["id"])
                taken[node] = taken.get(node, 0) + 1
                progressed = True
            if not progressed:
                return

    order = _seeded_ids(groups, seed)
    quota = int(ADAPT_EXPLORATION_SHARE * target)
    round_robin([n for n in order if reason[n] == REASON_NEW], quota)
    exploration = len(picked)

    for bucket in BUCKET_ORDER:
        nodes = [n for n in order if reason[n] == bucket]
        if bucket == REASON_WEAK:
            rank = {n: i for i, n in enumerate(order)}
            nodes.sort(key=lambda n: (signals.accuracy(n), -signals.answered.get(n, 0), rank[n]))
        round_robin(nodes, target)

    plan = []
    for bucket in (REASON_NEW, *BUCKET_ORDER):
        for node in order:
            if reason[node] == bucket and taken.get(node):
                plan.append({"topic_id": node, "topic_name": signals.names.get(node), "reason": bucket, "count": taken[node]})
    plan.sort(key=lambda p: (BUCKET_ORDER + (REASON_NEW,)).index(p["reason"]))
    return picked, plan, exploration
