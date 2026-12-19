"""Leaf-topic resolution for a question-bank row (IPL-p).

``mock_question_bank`` carries an item's topic in two shapes that coexist:

  * authored rows, and PYQ rows projected before migration 270, hold the leaf in
    ``topic_id`` with ``microtopic_id`` NULL;
  * PYQ rows projected or re-synced after 270 hold the leaf in ``microtopic_id``
    and its PARENT in ``topic_id``.

Every runtime READ that needs "which leaf does this item practise" resolves it as
``coalesce(microtopic_id, topic_id)``. The same rule applies to a frozen
``question_snapshot``, which copies both columns.

This is a read helper only. Mastery write paths still key on the snapshot's
``topic_id`` (the parent for a post-270 row); moving them is IPL-6.
"""
from __future__ import annotations

from typing import Any, Mapping


def resolve_leaf_topic_id(row: Mapping[str, Any] | None) -> str | None:
    """``coalesce(microtopic_id, topic_id)`` as a string, or ``None``.

    Works on a bank row or a frozen question snapshot. Never both levels: a row
    is practised at exactly one leaf.
    """
    if not row:
        return None
    microtopic_id = row.get("microtopic_id")
    if microtopic_id:
        return str(microtopic_id)
    topic_id = row.get("topic_id")
    return str(topic_id) if topic_id else None
