"""Topic page payload (NOTES-3, decision N4-i).

``build_topic_page(supabase, user_id, exam_id, topic_id)`` assembles
``GET /api/study/topics/{topic_id}/note`` for the user's target exam:

* ``topic`` — id, name, level, parent, subject and direct children, from the
  roadmap universe (the user's scoped LOCKED coverage + ancestors/descendants).
* ``state`` — the topic's own roadmap entry, from :func:`roadmap.derive_roadmap`
  over :func:`roadmap.load_topic_inputs`. Macro: state, weak, revise, score,
  attempts, last_practiced. Micro: state, completed_tasks.
* ``notes`` — :func:`topic_notes.notes_for_topic` over the topic and its
  descendants, ordered by the exam's verified primary PYQ counts (N4-g, the
  learner-safe ``exam_intel_pyq_topic_counts`` source behind ``pyq-summary``).
* ``views_available`` — ``["learn"]`` when there is at least one note, else ``[]``.
* ``practice`` — exactly one of (NOTES-3-FIX):
  ``{"kind": "topic_mock", "start": {...}}`` — body for
  ``POST /api/study/mocks/generated/start`` (mode ``topic``), when a coverage row
  names a section and phase;
  ``{"kind": "pyq_topic", "launch": {...}}`` — body for
  ``POST /api/study/mocks/practice/start`` (the PYQ Explorer topic launcher),
  when there is no topic mock but the topic (a macro: it or any descendant) has
  at least one verified primary PYQ for the exam;
  ``{"kind": "none", "reason": "no_section_mapping"}`` otherwise.
  Never carries a count.

``None`` when the topic is not in the universe (the route answers 404).
Read-only: reading a note never writes mastery, tasks or progress.
"""
from __future__ import annotations

import datetime as dt
import logging
from typing import Any

from app.exam_intelligence.coverage import verified_pyq_topic_counts_agg
from app.study_os import roadmap as R
from app.study_os import topic_notes

logger = logging.getLogger(__name__)

VIEW_LEARN = "learn"
VIEWS = (VIEW_LEARN,)
PRACTICE_QUESTION_COUNT = 10
PYQ_PRACTICE_LIMIT = 200  # PyqExplorerSection TOPIC_PRACTICE_LIMIT
PRACTICE_TOPIC_MOCK = "topic_mock"
PRACTICE_PYQ_TOPIC = "pyq_topic"
PRACTICE_NONE = "none"
REASON_NO_SECTION_MAPPING = "no_section_mapping"
MACRO_STATE_FIELDS = ("state", "weak", "revise", "score", "attempts", "last_practiced")
MICRO_STATE_FIELDS = ("state", "completed_tasks")


def state_payload(entry: dict[str, Any], is_macro: bool) -> dict[str, Any]:
    fields = MACRO_STATE_FIELDS if is_macro else MICRO_STATE_FIELDS
    return {"kind": "macro" if is_macro else "micro", **{k: entry.get(k) for k in fields}}


def topic_mock_start(
    inputs: R.RoadmapInputs, exam_id: str, topic_id: str
) -> dict[str, Any] | None:
    """Topic-mock launch body from the nearest coverage row that names a section:
    the topic's own row, else its closest covered ancestor's, else its
    highest-priority covered descendant's."""
    nodes, cov = inputs.nodes, inputs.coverage_by_topic

    def usable(tid: str) -> dict[str, Any] | None:
        row = cov.get(tid)
        return row if row and row.get("section_id") and row.get("exam_phase_id") else None

    row = None
    cur: str | None = topic_id
    seen: set[str] = set()
    while cur and cur in nodes and cur not in seen and row is None:
        seen.add(cur)
        row = usable(cur)
        cur = nodes[cur].get("parent_topic_id")
    if row is None:
        below = [t for t in R.subtree_ids(nodes, topic_id) if usable(t)]
        if below:
            best = max(below, key=lambda t: (R._priority_key(cov[t]), t))
            row = cov[best]
    if row is None:
        return None
    return {
        "exam_id": exam_id,
        "exam_phase_id": str(row["exam_phase_id"]),
        "mode": "topic",
        "section_id": str(row["section_id"]),
        "topic_ids": [topic_id],
        "question_count": PRACTICE_QUESTION_COUNT,
    }


def pyq_topic_launch(
    inputs: R.RoadmapInputs, exam_id: str, topic_id: str, heat: dict[str, int]
) -> dict[str, Any] | None:
    """PYQ topic practice launch body, or ``None`` with no verified primary PYQ.

    Mirrors the PYQ Explorer's choice of mode: a ``level='topic'`` node with
    descendants practises as ``topic_rollup`` (itself + every descendant);
    anything else as ``topic`` (that id only)."""
    nodes = inputs.nodes
    subtree = R.subtree_ids(nodes, topic_id)
    rollup = nodes[topic_id].get("level") == "topic" and len(subtree) > 1
    ids = subtree if rollup else [topic_id]
    if not any(int(heat.get(t, 0) or 0) > 0 for t in ids):
        return None
    return {
        "mode": "topic_rollup" if rollup else "topic",
        "target_id": topic_id,
        "exam_id": exam_id,
        "limit": PYQ_PRACTICE_LIMIT,
    }


def practice_payload(
    inputs: R.RoadmapInputs, exam_id: str, topic_id: str, heat: dict[str, int]
) -> dict[str, Any]:
    start = topic_mock_start(inputs, exam_id, topic_id)
    if start is not None:
        return {"kind": PRACTICE_TOPIC_MOCK, "start": start}
    launch = pyq_topic_launch(inputs, exam_id, topic_id, heat)
    if launch is not None:
        return {"kind": PRACTICE_PYQ_TOPIC, "launch": launch}
    return {"kind": PRACTICE_NONE, "reason": REASON_NO_SECTION_MAPPING}


def topic_payload(inputs: R.RoadmapInputs, topic_id: str) -> dict[str, Any]:
    nodes = inputs.nodes
    node = nodes[topic_id]
    parent_id = node.get("parent_topic_id")
    parent = (
        {"id": parent_id, "name": nodes[parent_id].get("name")}
        if parent_id and parent_id in nodes
        else None
    )
    sid = node.get("subject_id")
    children = sorted(
        (
            {"id": tid, "name": n.get("name"), "level": n.get("level")}
            for tid, n in nodes.items()
            if n.get("parent_topic_id") == topic_id and tid != topic_id
        ),
        key=lambda c: ((c["name"] or "").casefold(), c["id"]),
    )
    return {
        "id": topic_id,
        "name": node.get("name"),
        "level": node.get("level"),
        "parent": parent,
        "subject": {"id": sid, "name": inputs.subject_names.get(sid) or None} if sid else None,
        "children": children,
    }


def build_topic_page(
    supabase: Any,
    user_id: str,
    exam_id: str,
    topic_id: str,
    *,
    now: dt.datetime | None = None,
) -> dict[str, Any] | None:
    """Raises :class:`roadmap.RoadmapReadError` on a failed roadmap read."""
    now = now or dt.datetime.now(dt.timezone.utc)
    inputs = R.load_topic_inputs(supabase, user_id, exam_id, topic_id)
    if inputs is None:
        return None
    found = R.find_entry(R.derive_roadmap(inputs, now=now), topic_id)
    if found is None:  # unreachable for a node in the universe; fail closed
        return None
    entry, is_macro = found

    try:
        heat = verified_pyq_topic_counts_agg(supabase, exam_id)
    except Exception:  # noqa: BLE001 — order degrades to authored, never fails the page
        heat = None
    if heat is None:
        logger.warning("topic page: PYQ counts unavailable for exam %s; authored order", exam_id)
        heat = {}

    notes = topic_notes.notes_for_topic(
        supabase, R.subtree_ids(inputs.nodes, topic_id), heat, now.date()
    )
    return {
        "exam_id": exam_id,
        "topic": topic_payload(inputs, topic_id),
        "state": state_payload(entry, is_macro),
        "view": VIEW_LEARN,
        "views_available": [VIEW_LEARN] if notes else [],
        "notes": notes,
        "practice": practice_payload(inputs, exam_id, topic_id, heat),
    }
