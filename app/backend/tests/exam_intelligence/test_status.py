"""Tests for exam_intelligence status + summary helpers (PR5)."""
from __future__ import annotations

from app.exam_intelligence.coverage import (
    locked_topic_coverage,
    locked_topic_coverage_summary,
)
from app.exam_intelligence.status import (
    exam_intelligence_status,
    exam_intelligence_summary,
    invalidate_summary_cache,
)
from tests.persona_questions._stub import SBStub


def test_locked_topic_coverage_excludes_non_locked_rows():
    sb = SBStub({
        "exam_topic_coverage": [
            {"id": "c1", "exam_id": "exam-1", "topic_id": "t1",
             "exam_priority_score": 84, "is_high_yield": True,
             "confidence_score": 0.78, "reviewer_status": "locked"},
            {"id": "c2", "exam_id": "exam-1", "topic_id": "t2",
             "exam_priority_score": 95, "is_high_yield": True,
             "confidence_score": 0.9, "reviewer_status": "reviewed"},
            {"id": "c3", "exam_id": "exam-1", "topic_id": "t3",
             "exam_priority_score": 50, "is_high_yield": False,
             "confidence_score": 0.4, "reviewer_status": "draft"},
        ],
        "topics": [
            {"id": "t1", "name": "Percentage", "slug": "pct", "is_active": True},
            {"id": "t2", "name": "Ratios", "slug": "ratios", "is_active": True},
            {"id": "t3", "name": "Algebra", "slug": "alg", "is_active": True},
        ],
    })
    rows = locked_topic_coverage(sb, "exam-1")
    assert [r["topic"] for r in rows] == ["Percentage"]
    assert rows[0]["status"] == "locked"
    assert rows[0]["priority_score"] == 84


def test_locked_topic_coverage_empty_when_no_exam():
    assert locked_topic_coverage(SBStub({}), "") == []


_EXAM = {
    "id": "exam-1",
    "slug": "ssc-cgl",
    "name": "SSC CGL",
    "exam_type": "recruitment",
    "is_active": True,
}


def _seed_empty():
    return {"exams": [_EXAM]}


def _seed_verified():
    return {
        "exams": [_EXAM],
        "exam_topic_coverage": [
            {"exam_id": "exam-1", "topic_id": "t1",
             "exam_priority_score": 84, "is_high_yield": True,
             "confidence_score": 0.78, "reviewer_status": "locked"},
            {"exam_id": "exam-1", "topic_id": "t2",
             "exam_priority_score": 60, "is_high_yield": False,
             "confidence_score": 0.55, "reviewer_status": "locked"},
            {"exam_id": "exam-1", "topic_id": "t3",
             "exam_priority_score": 95, "is_high_yield": True,
             "confidence_score": 0.9, "reviewer_status": "reviewed"},
            {"exam_id": "exam-1", "topic_id": "t4",
             "exam_priority_score": 50, "is_high_yield": False,
             "confidence_score": 0.4, "reviewer_status": "draft"},
        ],
        "topics": [
            {"id": "t1", "slug": "percentages", "name": "Percentages", "level": "topic", "is_active": True, "subject_id": "subj-quant"},
            {"id": "t2", "slug": "ratios", "name": "Ratios", "level": "topic", "is_active": True, "subject_id": "subj-quant"},
            {"id": "t3", "slug": "algebra", "name": "Algebra", "level": "topic", "is_active": True, "subject_id": "subj-quant"},
            {"id": "t4", "slug": "geometry", "name": "Geometry", "level": "topic", "is_active": True, "subject_id": "subj-quant"},
        ],
        "subjects": [
            {"id": "subj-quant", "slug": "quant", "name": "Quant", "is_active": True},
        ],
        "pyq_papers": [{"id": "paper-1", "exam_id": "exam-1", "trust_status": "verified"}],
        "pyq_questions": [
            {"id": "q1", "pyq_paper_id": "paper-1", "reviewer_status": "verified"},
            {"id": "q2", "pyq_paper_id": "paper-1", "reviewer_status": "verified"},
            {"id": "q3", "pyq_paper_id": "paper-1", "reviewer_status": "pending"},
        ],
        "pyq_question_topic_tags": [
            {"question_id": "q1", "topic_id": "t1", "reviewer_status": "verified", "tag_role": "primary"},
            {"question_id": "q2", "topic_id": "t1", "reviewer_status": "verified", "tag_role": "primary"},
            {"question_id": "q3", "topic_id": "t2", "reviewer_status": "verified", "tag_role": "primary"},  # tag verified but question wasn't, so excluded
        ],
        "syllabus_topic_mentions": [
            {"id": "m1", "exam_id": "exam-1", "reviewer_status": "verified"},
            {"id": "m2", "exam_id": "exam-1", "reviewer_status": "pending"},
        ],
    }


# ─── status ────────────────────────────────────────────────────────────────
def test_status_returns_not_available_when_nothing_verified():
    sb = SBStub(_seed_empty())
    out = exam_intelligence_status(sb, "ssc-cgl")
    assert out["available"] is False
    assert out["exam_id"] == "exam-1"
    assert out["verified_topics"] == 0
    assert out["verified_pyq_tags"] == 0
    assert out["verified_syllabus_mentions"] == 0


def test_status_returns_available_when_verified_data_exists():
    sb = SBStub(_seed_verified())
    out = exam_intelligence_status(sb, "ssc-cgl")
    assert out["available"] is True
    assert out["verified_topics"] == 2
    # Only q1 + q2 are verified questions; q3 (whose tag was verified) is excluded.
    assert out["verified_pyq_tags"] == 2
    assert out["verified_syllabus_mentions"] == 1


def test_status_handles_unknown_exam_slug():
    sb = SBStub(_seed_empty())
    out = exam_intelligence_status(sb, "no-such-exam")
    assert out["available"] is False
    assert out["exam_id"] is None
    assert out["exam_slug"] == "no-such-exam"


def test_status_handles_none_input():
    sb = SBStub(_seed_empty())
    out = exam_intelligence_status(sb, None)
    assert out["available"] is False


def test_status_safe_when_tables_missing():
    class _Broken:
        def table(self, name):
            raise RuntimeError(f"{name} not deployed")

    out = exam_intelligence_status(_Broken(), "ssc-cgl")
    assert out["available"] is False


def test_safe_logs_undefined_column_at_error_level(caplog):
    """A 42703 (undefined_column) must surface as ERROR with structured fields."""
    class _Pg42703(Exception):
        code = "42703"

    class _BrokenColumn:
        def table(self, name):
            raise _Pg42703("column reviewer_status does not exist")

    with caplog.at_level("WARNING", logger="career_copilot.exam_intelligence.coverage"):
        rows = locked_topic_coverage_summary(_BrokenColumn(), "exam-1")
    # `None`, not `[]`. A failed read must not be indistinguishable from "this
    # exam has no locked coverage" — that equivalence is what let a truncated
    # read reach the planner as a plausible-looking answer. Callers that want
    # to degrade still spell it `or []` at the call site, where the choice is
    # visible.
    assert rows is None
    matching = [r for r in caplog.records if r.name == "career_copilot.exam_intelligence.coverage"]
    assert matching, "expected at least one log record"
    rec = matching[0]
    assert rec.levelname == "ERROR"
    assert getattr(rec, "error_code", None) == "42703"
    assert getattr(rec, "table", None) == "exam_topic_coverage"
    assert getattr(rec, "operation", None)
    assert "reviewer_status" in getattr(rec, "error_message", "")


# ─── summary ───────────────────────────────────────────────────────────────
def test_summary_is_available_from_verified_coverage_and_pyq_counts():
    sb = SBStub(_seed_verified())
    out = exam_intelligence_summary(sb, "ssc-cgl")
    assert out["exam"]["slug"] == "ssc-cgl"
    assert out["available"] is True
    assert out["verified_only"] is True
    # EI-PERF-1: the per-topic lists no consumer read are no longer sent; the
    # same coverage and PYQ evidence still decides `available`.
    assert "topics" not in out and "verified_pyq_counts" not in out


def test_summary_available_from_locked_coverage_alone():
    db = _seed_verified()
    for table in ("pyq_papers", "pyq_questions", "pyq_question_topic_tags", "syllabus_topic_mentions"):
        db[table] = []
    assert exam_intelligence_summary(SBStub(db), "ssc-cgl")["available"] is True
    invalidate_summary_cache()
    db["exam_topic_coverage"] = [r for r in db["exam_topic_coverage"] if r["reviewer_status"] != "locked"]
    assert exam_intelligence_summary(SBStub(db), "ssc-cgl")["available"] is False


def test_summary_does_not_invent_intelligence_for_unknown_exam():
    sb = SBStub({"exams": []})
    out = exam_intelligence_summary(sb, "ghost-exam")
    assert out["exam"] is None
    assert "topics" not in out
    assert out["available"] is False
    assert out["verified_only"] is True
