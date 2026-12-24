"""The topic tree the one-topic tests read (MOCK-SIZE-2, T1).

Source: ``topics.parent_topic_id`` over the ACTIVE topics of a subject. A link
counts only when both ends are active and in the same subject, so the readiness
counts (ancestors of a row's topics) and the draw (descendants of the chosen
topic) walk exactly the same edges.
"""
from __future__ import annotations

from typing import Any, Iterable

TOPIC_LEVEL = "topic"


def read_active_topics(sb: Any, subject_ids: Iterable[str]) -> list[dict]:
    """Every active topic row of ``subject_ids``. Raises on a failed read."""
    # Lazy: diagnostics imports this module.
    from app.exam_intelligence.diagnostics import _fetch_all

    ids = sorted({str(s) for s in subject_ids if s})
    if not ids:
        return []
    return _fetch_all(
        lambda: sb.table("topics")
        .select("id, subject_id, parent_topic_id, name, level, is_active, metadata")
        .in_("subject_id", ids)
        .eq("is_active", True)
    )


def parent_map(rows: list[dict]) -> dict[str, str]:
    """``{topic id: parent topic id}`` over ``rows``, same-subject links only."""
    subject = {str(t.get("id")): t.get("subject_id") for t in rows}
    return {
        str(t["id"]): str(t["parent_topic_id"])
        for t in rows
        if t.get("parent_topic_id")
        and str(t["parent_topic_id"]) in subject
        and subject[str(t["parent_topic_id"])] == t.get("subject_id")
    }


def with_ancestors(ids: Iterable[str], parents: dict[str, str]) -> set[str]:
    """``ids`` plus every ancestor of each. A cycle ends the walk."""
    out: set[str] = set()
    for i in ids:
        cur: str | None = str(i)
        while cur and cur not in out:
            out.add(cur)
            cur = parents.get(cur)
    return out


def with_descendants(topic_id: str, parents: dict[str, str]) -> list[str]:
    """``topic_id`` first, then every descendant (sorted)."""
    root = str(topic_id)
    return [root] + sorted(t for t in parents if t != root and root in with_ancestors([t], parents))


def is_topic_level(topic: dict) -> bool:
    """A topic, not a microtopic / concept. Without a level: a root row."""
    level = topic.get("level")
    return level == TOPIC_LEVEL if level else not topic.get("parent_topic_id")
