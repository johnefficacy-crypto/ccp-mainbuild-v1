"""ANS-SHAPE-1: one rule for "did the learner answer this response row".

A ``mock_attempt_responses`` row is answered when it carries any answer
shape the engine accepts:

* ``selected_option_id`` is not null (MCQ, a resolved sequence arrangement);
* ``numeric_answer`` is not null (integer type-in, migration 250);
* ``text_answer`` is not blank (IPL-5 text type-in, migration 346);
* ``autosave_snapshot.response_meta.arrangement`` is a non-empty list
  (EWP-SW-2 authored arrangement that resolved to no option: graded wrong,
  still attempted).

Answered-ness only. Correctness stays with ``is_correct`` / the grade
bucket; assisted-answer and Learn-mode exclusion stay with
``attempt_evidence.mastery_counted_responses``.

Readers that select a narrow column list add :data:`ANSWER_COLUMNS`, which
reads the arrangement through a JSON-path alias (``snap_arrangement``) rather
than the whole ``autosave_snapshot``. :func:`response_answered` accepts either
form.
"""

from __future__ import annotations

from typing import Any

# PostgREST select fragment carrying every answer shape.
ANSWER_COLUMNS = (
    "selected_option_id, numeric_answer, text_answer, "
    "snap_arrangement:autosave_snapshot->response_meta->arrangement"
)


def _arrangement(row: dict[str, Any]) -> Any:
    aliased = row.get("snap_arrangement")
    if aliased is not None:
        return aliased
    snap = row.get("autosave_snapshot")
    if not isinstance(snap, dict):
        return None
    meta = snap.get("response_meta")
    return meta.get("arrangement") if isinstance(meta, dict) else None


def response_answered(row: dict[str, Any] | None) -> bool:
    """True when the response row carries any answer shape (module docstring)."""
    if not row:
        return False
    if row.get("selected_option_id") is not None:
        return True
    if row.get("numeric_answer") is not None:
        return True
    text = row.get("text_answer")
    if isinstance(text, str) and text.strip():
        return True
    arrangement = _arrangement(row)
    return isinstance(arrangement, list) and len(arrangement) > 0
