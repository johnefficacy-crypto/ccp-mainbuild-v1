"""EI-REDESIGN-1 L6 — the attempt snapshot carries where a question came from.

``pyq_source_type`` (the source paper's provenance) is frozen next to
``source_kind`` and ``pyq_year`` so the attempt and review screens can label a
recalled PYQ. The key is additive: a paper that cannot be read, and every
authored row, freezes ``None``.
"""
from __future__ import annotations

from tests.study_os.test_pyq_practice import EXAM, PAPER, TOPIC, _db, _q

from app.study_os import mock_engine as engine
from app.study_os import pyq_practice as svc


def _start(sb):
    return svc.start_pyq_practice(sb, user_id="u1", mode="topic", target_id=TOPIC, exam_id=EXAM)


def _frozen(sb, attempt_id: str) -> dict:
    row = next(r for r in sb.db["mock_attempt_responses"] if r["attempt_id"] == attempt_id)
    return row["question_snapshot"]


def test_snapshot_carries_pyq_source_type_from_the_paper():
    q = _q("q1")
    q["source_kind"] = "pyq"
    sb = _db([q])
    sb.db["pyq_papers"] = [{"id": PAPER, "source_type": "memory_based"}]
    res = _start(sb)
    snap = _frozen(sb, res["attempt_id"])
    assert snap["pyq_source_type"] == "memory_based"
    assert snap["source_kind"] == "pyq" and snap["pyq_year"] == 2024

    # ...and the attempt payload exposes exactly the three label inputs.
    served = engine.get_attempt(sb, "u1", res["attempt_id"])["questions"][0]
    assert served["source_kind"] == "pyq"
    assert served["pyq_year"] == 2024
    assert served["pyq_source_type"] == "memory_based"


def test_snapshot_source_type_is_none_when_the_paper_is_unreadable():
    sb = _db([_q("q1")])  # no pyq_papers table rows at all
    res = _start(sb)
    assert res["outcome"] == "ready"
    assert _frozen(sb, res["attempt_id"])["pyq_source_type"] is None


def test_question_snapshot_key_is_additive_for_rows_without_it():
    snap = engine._question_snapshot(
        {"id": "x", "question_text": "t", "question_type": "mcq", "options": []},
        marks_per_correct=1.0,
        marks_per_wrong=0.0,
    )
    assert "pyq_source_type" in snap and snap["pyq_source_type"] is None
