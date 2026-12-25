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
* ``practice`` — exactly one of (TOPIC-ROUTE-1):
  ``{"kind": "pyq_topic", "launch": {...}}`` — body for
  ``POST /api/study/mocks/practice/start`` (interactive topic practice, the PYQ
  Explorer's launcher), when the topic is practicable: a leaf in ``topic`` mode
  per :func:`pyq_practice.practiceable_topic_ids`; a ``level='topic'`` node with
  descendants in ``topic_rollup`` mode per
  :func:`pyq_practice.practiceable_rollup_topic_ids` (the Explorer's rule).
  Verified PYQ and published authored rows both count;
  ``{"kind": "none", "reason": "not_practicable"}`` otherwise, and on a failed
  readiness read (fail closed).
  The page never offers a generated topic mock (``topic_mock``); the Mocks page
  is the one place to start one. Never carries a count.

``None`` when the topic is not in the universe (the route answers 404).
Read-only: reading a note never writes mastery, tasks or progress.
"""
from __future__ import annotations

import datetime as dt
import logging
from typing import Any

from app.exam_intelligence.coverage import verified_pyq_topic_counts_agg
from app.study_os import learner_cache
from app.study_os import roadmap as R
from app.study_os import topic_notes
from app.study_os.pyq_practice import practiceable_rollup_topic_ids, practiceable_topic_ids

logger = logging.getLogger(__name__)

VIEW_LEARN = "learn"
VIEWS = (VIEW_LEARN,)
PYQ_PRACTICE_LIMIT = 200  # PyqExplorerSection TOPIC_PRACTICE_LIMIT
PRACTICE_PYQ_TOPIC = "pyq_topic"
PRACTICE_NONE = "none"
REASON_NOT_PRACTICABLE = "not_practicable"
MACRO_STATE_FIELDS = ("state", "weak", "revise", "score", "attempts", "last_practiced")
MICRO_STATE_FIELDS = ("state", "completed_tasks")


def state_payload(entry: dict[str, Any], is_macro: bool) -> dict[str, Any]:
    fields = MACRO_STATE_FIELDS if is_macro else MICRO_STATE_FIELDS
    return {"kind": "macro" if is_macro else "micro", **{k: entry.get(k) for k in fields}}


def practice_launch(
    supabase: Any, inputs: R.RoadmapInputs, exam_id: str, topic_id: str
) -> dict[str, Any] | None:
    """Interactive topic-practice launch body, or ``None`` when nothing would start.

    Mirrors the PYQ Explorer: a ``level='topic'`` node with descendants practises
    as ``topic_rollup`` (itself + every active descendant), anything else as
    ``topic`` (that id only). Readiness is one cached ``practiceable_topic_ids``
    call (directly, or through ``practiceable_rollup_topic_ids``) over the same
    ``limit`` the launch uses. Fail closed: a failed read means ``None``."""
    nodes = inputs.nodes
    rollup = nodes[topic_id].get("level") == "topic" and len(R.subtree_ids(nodes, topic_id)) > 1
    try:
        if rollup:
            ready = practiceable_rollup_topic_ids(
                supabase, exam_id=exam_id, parent_ids=[topic_id], limit=PYQ_PRACTICE_LIMIT
            )
        else:
            ready = practiceable_topic_ids(
                supabase, exam_id=exam_id, topic_ids=[topic_id], limit=PYQ_PRACTICE_LIMIT
            )
    except Exception:  # noqa: BLE001 — fail closed: no practice offered, page still renders
        logger.warning("topic page: practice readiness unavailable for %s", topic_id, exc_info=True)
        return None
    if str(topic_id) not in {str(t) for t in ready}:
        return None
    return {
        "mode": "topic_rollup" if rollup else "topic",
        "target_id": topic_id,
        "exam_id": exam_id,
        "limit": PYQ_PRACTICE_LIMIT,
    }


def practice_payload(
    supabase: Any, inputs: R.RoadmapInputs, exam_id: str, topic_id: str
) -> dict[str, Any]:
    launch = practice_launch(supabase, inputs, exam_id, topic_id)
    if launch is not None:
        return {"kind": PRACTICE_PYQ_TOPIC, "launch": launch}
    return {"kind": PRACTICE_NONE, "reason": REASON_NOT_PRACTICABLE}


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


def _exam_heat(supabase: Any, exam_id: str) -> dict[str, int]:
    """Verified PYQ count per topic, cached with the exam's structure. A failed
    read degrades to authored order and is not cached; it never fails the page."""

    def _load() -> tuple[dict[str, int], bool]:
        try:
            counts = verified_pyq_topic_counts_agg(supabase, exam_id)
        except Exception:  # noqa: BLE001
            counts = None
        if counts is None:
            logger.warning("topic page: PYQ counts unavailable for exam %s; authored order", exam_id)
            return {}, False
        return counts, True

    return learner_cache.exam_value(exam_id, "pyq_counts", supabase, _load)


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

    # Independent reads, run together (PERF-1).
    heat, cards, practice = learner_cache.run_reads(
        lambda: _exam_heat(supabase, exam_id),
        lambda: topic_notes.eligible_cards(supabase, R.subtree_ids(inputs.nodes, topic_id)),
        lambda: practice_payload(supabase, inputs, exam_id, topic_id),
    )
    notes = topic_notes.note_dtos(cards, heat, now.date())
    return {
        "exam_id": exam_id,
        "topic": topic_payload(inputs, topic_id),
        "state": state_payload(entry, is_macro),
        "view": VIEW_LEARN,
        "views_available": [VIEW_LEARN] if notes else [],
        "notes": notes,
        "practice": practice,
    }
