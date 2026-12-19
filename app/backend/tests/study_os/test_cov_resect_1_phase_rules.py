"""COV-RESECT-1 R2 / R3 — which coverage rows a phase plan and an exam-wide read use.

R2  A plan targeting a phase uses the rows on that phase plus rows with no
    phase; with no row on the target phase it falls back to every row.
R3  Exam-wide reads keep one row per topic: among cycle-attached rows the
    lowest phase_order wins (then coverage_id), so a topic placed on Phase I
    and Phase II shows once, on Phase I. The UPSC template-vs-cycle rule
    (COV-PHASE-01) is unchanged.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import pytest

from app.exam_intelligence.lookup import invalidate_exam_lookup_cache
from app.study_os.planner import (
    _canonical_coverage_rows,
    coverage_for_target_phase,
    generate_plan,
    load_scoped_coverage,
)
from app.study_os.roadmap import load_roadmap_inputs
from tests.persona_questions._stub import SBStub

P1, P2, TEMPLATE = "ph-1", "ph-2", "ph-template"


@pytest.fixture(autouse=True)
def _clear_exam_cache():
    invalidate_exam_lookup_cache()
    yield
    invalidate_exam_lookup_cache()


def _row(cov_id: str, topic: str, phase: str | None, score: float = 70) -> dict[str, Any]:
    return {"id": cov_id, "exam_id": "exam-1", "exam_cycle_id": None, "exam_phase_id": phase,
            "section_id": None, "topic_id": topic, "exam_priority_score": score,
            "is_high_yield": False, "confidence_score": 0.8, "reviewer_status": "locked"}


def _phases(today: date) -> list[dict[str, Any]]:
    # Phase I is stale, Phase II is next: the resolver targets Phase II.
    return [
        {"id": P1, "exam_id": "exam-1", "exam_cycle_id": "cyc-1", "phase_name": "Phase I",
         "phase_slug": "phase-i", "phase_order": 1, "status": "active",
         "phase_start": (today - timedelta(days=60)).isoformat(),
         "phase_end": (today - timedelta(days=10)).isoformat()},
        {"id": P2, "exam_id": "exam-1", "exam_cycle_id": "cyc-1", "phase_name": "Phase II",
         "phase_slug": "phase-ii", "phase_order": 2, "status": "expected",
         "phase_start": (today + timedelta(days=30)).isoformat(), "phase_end": None},
    ]


def _seed(coverage: list[dict[str, Any]], topics: list[str]) -> dict[str, Any]:
    today = date.today()
    return {
        "profiles": [{"id": "u-1", "target_exam": "sebi-grade-a"}],
        "exams": [{"id": "exam-1", "slug": "sebi-grade-a", "name": "SEBI Grade A",
                   "exam_type": "recruitment", "is_active": True}],
        "exam_cycles": [{"id": "cyc-1", "exam_id": "exam-1", "reviewer_status": "verified",
                         "cycle_name": "2026", "status": "active",
                         "exam_start": (today - timedelta(days=5)).isoformat(),
                         "year": 2026, "created_at": "2026-01-01T00:00:00Z"}],
        "exam_phases": _phases(today),
        "exam_topic_coverage": coverage,
        "topics": [{"id": t, "name": f"Topic {t}", "slug": t, "subject_id": "s1", "is_active": True}
                   for t in topics],
        "subjects": [{"id": "s1", "name": "Commerce"}],
        "topic_prerequisites": [], "user_topic_mastery": [], "user_topic_error_patterns": [],
        "aspirant_persona_snapshots": [
            {"user_id": "u-1", "computed_at": "2026-05-01T00:00:00+00:00",
             "study_policy": {"max_tasks_per_day": 6, "preferred_task_size": "small"}},
        ],
        "pyq_papers": [], "pyq_questions": [], "pyq_question_topic_tags": [],
    }


def _plan_topics(sb: SBStub) -> set[str]:
    out = generate_plan(sb, "u-1")
    assert out["generated"] is True, out
    assert sb.db["study_plans"][0]["active_phase_id"] == P2
    return {t["topic_id"] for t in sb.db["study_tasks"]}


# ── R2: phase-targeted plan ─────────────────────────────────────────────────


def test_r2_target_phase_only():
    sb = SBStub(_seed([_row("c1", "t1", P1), _row("c2", "t2", P1), _row("c3", "t3", P2)],
                      ["t1", "t2", "t3"]))
    assert _plan_topics(sb) == {"t3"}


def test_r2_target_phase_plus_unplaced_rows():
    sb = SBStub(_seed([_row("c1", "t1", P1), _row("c3", "t3", P2), _row("c4", "t4", None)],
                      ["t1", "t3", "t4"]))
    assert _plan_topics(sb) == {"t3", "t4"}


def test_r2_falls_back_to_every_row_when_none_is_on_the_target_phase():
    sb = SBStub(_seed([_row("c1", "t1", P1), _row("c4", "t4", None)], ["t1", "t4"]))
    assert _plan_topics(sb) == {"t1", "t4"}


def test_r2_topic_on_both_phases_stays_in_the_later_phase_plan():
    """R3 keeps the Phase I row exam-wide; the Phase II plan must still get the
    topic through its Phase II row (narrowed before the one-row rule)."""
    sb = SBStub(_seed([_row("a-p1", "t1", P1), _row("z-p2", "t1", P2), _row("c3", "t3", P2)],
                      ["t1", "t3"]))
    assert _plan_topics(sb) == {"t1", "t3"}


def test_coverage_for_target_phase_pure():
    rows = [_row("a", "t1", P1), _row("b", "t2", P2), _row("c", "t3", None)]
    assert [r["id"] for r in coverage_for_target_phase(rows, P2)] == ["b", "c"]
    assert [r["id"] for r in coverage_for_target_phase(rows, "ph-x")] == ["a", "b", "c"]
    assert coverage_for_target_phase(rows, None) is rows


# ── R3: exam-wide one-row-per-topic ─────────────────────────────────────────


def _phase_rows() -> list[dict[str, Any]]:
    return [
        {"id": P1, "exam_cycle_id": "cyc-1", "phase_order": 1},
        {"id": P2, "exam_cycle_id": "cyc-1", "phase_order": 2},
        {"id": TEMPLATE, "exam_cycle_id": None, "phase_order": 0},
    ]


def _cov(cov_id: str, topic: str, phase: str | None) -> dict[str, Any]:
    return {"coverage_id": cov_id, "topic_id": topic, "exam_phase_id": phase}


def test_r3_earliest_phase_wins_even_with_a_higher_coverage_id():
    rows = [_cov("a-phase2", "t1", P2), _cov("z-phase1", "t1", P1)]
    assert [r["coverage_id"] for r in _canonical_coverage_rows(rows, _phase_rows())] == ["z-phase1"]
    assert [r["coverage_id"] for r in _canonical_coverage_rows(rows[::-1], _phase_rows())] == ["z-phase1"]


def test_r3_same_phase_breaks_on_coverage_id():
    rows = [_cov("b", "t1", P1), _cov("a", "t1", P1)]
    assert [r["coverage_id"] for r in _canonical_coverage_rows(rows, _phase_rows())] == ["a"]


def test_r3_upsc_template_vs_cycle_unchanged():
    """The template phase has the lower phase_order but is not cycle-attached:
    the cycle phase still wins, and the exam-wide row still beats the template."""
    rows = [_cov("a", "t1", TEMPLATE), _cov("b", "t1", P2)]
    assert [r["exam_phase_id"] for r in _canonical_coverage_rows(rows, _phase_rows())] == [P2]
    rows = [_cov("a", "t2", TEMPLATE), _cov("b", "t2", None)]
    assert [r["exam_phase_id"] for r in _canonical_coverage_rows(rows, _phase_rows())] == [None]
    rows = [_cov("a", "t3", None), _cov("b", "t3", P2)]
    assert [r["exam_phase_id"] for r in _canonical_coverage_rows(rows, _phase_rows())] == [P2]


def test_r3_exam_wide_read_offers_a_dual_phase_topic_once_on_phase_one():
    sb = SBStub(_seed([_row("a-p2", "t1", P2, score=90), _row("z-p1", "t1", P1, score=10)], ["t1"]))
    rows = load_scoped_coverage(sb, "u-1", "exam-1")
    assert [(r["coverage_id"], r["exam_phase_id"]) for r in rows] == [("z-p1", P1)]


def test_r3_roadmap_keeps_the_earliest_phase_row_not_the_highest_priority():
    sb = SBStub(_seed([_row("a-p2", "t1", P2, score=90), _row("z-p1", "t1", P1, score=10)], ["t1"]))
    inputs = load_roadmap_inputs(sb, "u-1", "exam-1")
    assert set(inputs.coverage_by_topic) == {"t1"}
    assert inputs.coverage_by_topic["t1"]["exam_phase_id"] == P1
