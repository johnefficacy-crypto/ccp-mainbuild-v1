"""ANS-SHAPE-1 — non-option answers count as attempted after lock.

One predicate (``response_shape.response_answered``) decides answered-ness
for every post-submit reader: evidence, mastery raw counts, exposure,
adaptive signals, attempt derivation, attempt analytics (classifier + dwell
anchors) and the roadmap. Correctness still comes from ``is_correct``.

Shapes per reader: integer correct / wrong, text, an authored arrangement
that resolved to no option (wrong), MCQ-only (unchanged), empty
(unattempted).
"""
from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import NAMESPACE_URL, uuid5

import pytest

from app.study_os import adaptive_signals as asig
from app.study_os import mock_exposure as mx
from app.study_os import roadmap
from app.study_os.attempt_analytics.classifier import classify_response
from app.study_os.attempt_analytics.service import derive_attempt_analytics
from app.study_os.attempt_analytics.time_analytics import _engaged_qids
from app.study_os.attempt_derivation import load_attempt_inputs
from app.study_os.attempt_evidence import load_mock_attempt_evidence
from app.study_os.mastery_writer import MasteryWriter
from app.study_os.response_shape import ANSWER_COLUMNS, response_answered
from tests.persona_questions._stub import SBStub


def _id(label: str) -> str:
    return str(uuid5(NAMESPACE_URL, f"ans-shape-1/{label}"))


USER = _id("user")
EXAM = _id("exam")
AID = _id("attempt")
TOPIC = _id("topic")


def _snap(**extra):
    return {"topic_id": TOPIC, "microtopic_id": None, "difficulty": "medium", **extra}


def _row(qid, *, correct, **answer):
    return {
        "id": f"r-{qid}", "attempt_id": AID, "question_id": _id(qid),
        "selected_option_id": None, "numeric_answer": None, "text_answer": None,
        "autosave_snapshot": {}, "is_correct": correct, "is_visited": True,
        "is_marked_for_review": False, "time_spent_sec": 30,
        "question_snapshot": _snap(),
        **answer,
    }


ARRANGEMENT = {"response_meta": {"arrangement": ["P", "R", "Q", "S"]}}

# question_id -> (row, expected attempted, expected is_correct)
SHAPES = {
    "int-ok": (_row("int-ok", correct=True, numeric_answer=42), True, True),
    "int-bad": (_row("int-bad", correct=False, numeric_answer=7), True, False),
    "int-zero": (_row("int-zero", correct=True, numeric_answer=0), True, True),
    "text": (_row("text", correct=True, text_answer="photosynthesis"), True, True),
    "arr": (_row("arr", correct=False, autosave_snapshot=ARRANGEMENT), True, False),
    "mcq": (_row("mcq", correct=True, selected_option_id="o-1"), True, True),
    "mcq-bad": (_row("mcq-bad", correct=False, selected_option_id="o-2"), True, False),
    "empty": (_row("empty", correct=False), False, False),
}
MCQ_ONLY = ("mcq", "mcq-bad", "empty")


def _rows(keys=None):
    return [dict(SHAPES[k][0]) for k in (keys or SHAPES)]


LABEL = {_id(k): k for k in SHAPES}


def _labels(ids):
    return {LABEL[str(i)] for i in ids}


def _old_answered(row):
    return row.get("selected_option_id") is not None


# ── the predicate ────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "row, expected",
    [
        ({"selected_option_id": "o"}, True),
        ({"numeric_answer": 3}, True),
        ({"numeric_answer": 0}, True),
        ({"numeric_answer": "2.5"}, True),
        ({"text_answer": "abc"}, True),
        ({"text_answer": "  x "}, True),
        ({"autosave_snapshot": ARRANGEMENT}, True),
        ({"snap_arrangement": ["A", "B"]}, True),
        ({}, False),
        (None, False),
        ({"selected_option_id": None, "numeric_answer": None, "text_answer": None}, False),
        ({"text_answer": ""}, False),
        ({"text_answer": "   "}, False),
        ({"autosave_snapshot": {}}, False),
        ({"autosave_snapshot": None}, False),
        ({"autosave_snapshot": {"response_meta": {"arrangement": []}}}, False),
        ({"autosave_snapshot": {"response_meta": None}}, False),
        ({"autosave_snapshot": {"response_meta": {"arrangement": "PQRS"}}}, False),
        ({"snap_arrangement": []}, False),
        ({"answer_text": "descriptive only"}, False),
    ],
)
def test_response_answered_shapes(row, expected):
    assert response_answered(row) is expected


def test_answer_columns_name_every_shape():
    for col in ("selected_option_id", "numeric_answer", "text_answer",
                "snap_arrangement:autosave_snapshot->response_meta->arrangement"):
        assert col in ANSWER_COLUMNS


def _or_admits(or_filter, row):
    """Evaluate a ``col.not.is.null`` PostgREST or-group, JSON paths included."""
    for cond in or_filter.split(","):
        col, _, rest = cond.partition(".")
        assert rest == "not.is.null", cond
        value = row
        for part in col.split("->"):
            value = value.get(part) if isinstance(value, dict) else None
        if value is not None:
            return True
    return False


@pytest.mark.parametrize("or_filter", [mx._ANSWERED_OR, asig._ANSWERED_OR])
def test_db_prefilter_admits_every_answered_row(or_filter):
    for qid, (row, attempted, _c) in SHAPES.items():
        if attempted:
            assert _or_admits(or_filter, row), qid
    assert not _or_admits(or_filter, SHAPES["empty"][0])


# ── attempt_evidence ─────────────────────────────────────────────────────────


def _attempt_sb(rows):
    return SBStub({
        "mock_attempts": [{
            "id": AID, "user_id": USER, "status": "submitted",
            "submitted_at": "2026-12-01T00:00:00+00:00", "template_id": None,
            "template_snapshot": {"exam_id": EXAM, "mode": "short"},
        }],
        "mock_attempt_responses": rows,
        "mock_attempt_response_classification": [],
        "mock_tests": [],
    })


def test_evidence_counts_every_shape_and_keeps_correctness():
    out = load_mock_attempt_evidence(_attempt_sb(_rows()), AID)
    by_q = {LABEL[str(q.question_id)]: q for q in out.questions}
    for qid, (_r, attempted, correct) in SHAPES.items():
        assert by_q[qid].attempted is attempted, qid
        assert by_q[qid].is_correct is correct, qid
    (topic,) = out.topics
    assert topic.attempted == 7
    assert topic.correct == 4


def test_evidence_mcq_only_unchanged():
    rows = _rows(MCQ_ONLY)
    out = load_mock_attempt_evidence(_attempt_sb(rows), AID)
    assert [q.attempted for q in out.questions] == [_old_answered(r) for r in rows]
    (topic,) = out.topics
    assert (topic.attempted, topic.correct) == (2, 1)


# ── mastery_writer raw counts ────────────────────────────────────────────────


def _raw_counts(rows):
    return MasteryWriter._raw_answered_counts(SimpleNamespace(supabase=_attempt_sb(rows)), AID)


def test_mastery_raw_counts_every_shape():
    assert _raw_counts(_rows()) == (7, 7)


def test_mastery_raw_counts_mcq_only_unchanged():
    rows = _rows(MCQ_ONLY)
    old = sum(1 for r in rows if _old_answered(r))
    assert _raw_counts(rows) == (old, old) == (2, 2)


# ── attempt_derivation ───────────────────────────────────────────────────────


def test_derivation_counts_every_shape():
    inputs = load_attempt_inputs(_attempt_sb(_rows()), AID)
    assert inputs.response_counts.selected == 7
    assert inputs.response_counts.visited_unanswered == 1
    by_q = {LABEL[str(q.question_id)]: q for q in inputs.analytics.questions}
    for qid, (_r, attempted, correct) in SHAPES.items():
        assert by_q[qid].attempted is attempted, qid
        assert by_q[qid].is_correct is correct, qid
    (topic,) = inputs.analytics.topics
    assert (topic.attempted, topic.correct) == (7, 4)


def test_derivation_mcq_only_unchanged():
    rows = _rows(MCQ_ONLY)
    inputs = load_attempt_inputs(_attempt_sb(rows), AID)
    assert inputs.response_counts.selected == 2
    assert [q.attempted for q in inputs.analytics.questions] == [_old_answered(r) for r in rows]


# ── mock_exposure ────────────────────────────────────────────────────────────


def test_exposure_seen_set_every_shape():
    seen = mx.load_seen_set(_attempt_sb(_rows()), USER)
    assert _labels(seen) == {q for q, (_r, attempted, _c) in SHAPES.items() if attempted}
    for qid, entry in seen.items():
        assert entry.last_correct is SHAPES[LABEL[qid]][2], qid
        assert entry.last_answered_at == datetime(2026, 12, 1, tzinfo=timezone.utc)


def test_exposure_mcq_only_unchanged():
    seen = mx.load_seen_set(_attempt_sb(_rows(MCQ_ONLY)), USER)
    assert _labels(seen) == {"mcq", "mcq-bad"}
    assert seen[_id("mcq")].last_correct is True and seen[_id("mcq-bad")].last_correct is False


def test_exposure_read_uses_the_answer_prefilter():
    sb = _attempt_sb(_rows())
    seen_filters = []
    real_table = sb.table

    def spy(name):
        q = real_table(name)
        if name == "mock_attempt_responses":
            real_or = q.or_

            def or_(arg, *a, **k):
                seen_filters.append(arg)
                return real_or(arg, *a, **k)

            q.or_ = or_
        return q

    sb.table = spy
    mx.load_seen_set(sb, USER)
    assert seen_filters == [mx._ANSWERED_OR]


# ── adaptive_signals ─────────────────────────────────────────────────────────


@pytest.fixture
def _no_roadmap(monkeypatch):
    monkeypatch.setattr(roadmap, "build_roadmap", lambda *a, **k: {"subjects": []})


def test_adaptive_signals_every_shape(_no_roadmap):
    sig = asig.load_signals(_attempt_sb(_rows()), USER, EXAM)
    assert sig.total_answered_on_exam == 7
    assert sig.answered == {TOPIC: 7}
    assert sig.correct == {TOPIC: 4}


def test_adaptive_signals_mcq_only_unchanged(_no_roadmap):
    sig = asig.load_signals(_attempt_sb(_rows(MCQ_ONLY)), USER, EXAM)
    assert sig.total_answered_on_exam == 2
    assert sig.answered == {TOPIC: 2}
    assert sig.correct == {TOPIC: 1}


# ── attempt analytics: classifier + dwell anchors ────────────────────────────


def _classify(row):
    base = {
        "is_correct": row["is_correct"], "selected_option_id": row["selected_option_id"],
        "numeric_answer": row["numeric_answer"], "text_answer": row["text_answer"],
        "autosave_snapshot": row["autosave_snapshot"], "time_spent_sec": 30,
        "expected_time_sec": 60, "is_marked_for_review": False, "was_visited": True,
        "difficulty": "hard", "subject": "GS", "option_tags": {}, "ran_out_of_time": False,
    }
    return classify_response(base)[0]


def test_classifier_every_shape():
    labels = {qid: _classify(row) for qid, (row, _a, _c) in SHAPES.items()}
    assert labels == {
        "int-ok": "correct", "int-bad": "knowledge_gap", "int-zero": "correct",
        "text": "correct", "arr": "knowledge_gap",
        "mcq": "correct", "mcq-bad": "knowledge_gap", "empty": "skipped",
    }


def test_classifier_marked_non_option_answer_is_not_marked_unanswered():
    base = {"is_correct": False, "numeric_answer": 7, "is_marked_for_review": True,
            "was_visited": True, "difficulty": "hard", "time_spent_sec": 30, "expected_time_sec": 60}
    assert classify_response(base)[0] == "knowledge_gap"
    # MCQ-shaped: marked and empty stays marked_unanswered.
    assert classify_response({**base, "numeric_answer": None})[0] == "marked_unanswered"


def test_analytics_service_passes_answer_shapes_to_the_classifier():
    attempt = {"id": AID, "user_id": USER, "status": "submitted", "submitted_at": None,
               "template_snapshot": {}}
    out = derive_attempt_analytics(attempt, _rows(), [])
    labels = {LABEL[str(c.question_id)]: c.error_type for c in out.response_classification}
    assert labels["int-bad"] == "knowledge_gap"
    assert labels["arr"] == "knowledge_gap"
    assert labels["empty"] == "skipped"


def test_analytics_mcq_only_unchanged():
    attempt = {"id": AID, "user_id": USER, "status": "submitted", "submitted_at": None,
               "template_snapshot": {}}
    out = derive_attempt_analytics(attempt, _rows(MCQ_ONLY), [])
    labels = {LABEL[str(c.question_id)]: c.error_type for c in out.response_classification}
    assert labels == {"mcq": "correct", "mcq-bad": "knowledge_gap", "empty": "skipped"}


def test_dwell_engaged_questions_every_shape():
    assert _labels(_engaged_qids(_rows())) == {q for q, (_r, a, _c) in SHAPES.items() if a}
    assert _labels(_engaged_qids(_rows(MCQ_ONLY))) == {"mcq", "mcq-bad"}


# ── roadmap ──────────────────────────────────────────────────────────────────


def test_roadmap_answered_counts_text_answer_and_keeps_descriptive():
    for qid, (row, attempted, _c) in SHAPES.items():
        assert roadmap._answered(row) is attempted, qid
    assert roadmap._answered({"answer_text": "an essay"}) is True
    assert roadmap._answered({"answer_text": "  "}) is False
    assert roadmap._answered({"snap_arrangement": ["A", "B"]}) is True
