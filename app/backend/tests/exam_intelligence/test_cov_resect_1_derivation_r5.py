"""COV-RESECT-1 R5 — an exam-wide derivation treats a topic locked on any phase
as covered; phase-scoped derivation is unchanged."""
from __future__ import annotations

from app.exam_intelligence.coverage_derivation import derive_topic_coverage
from app.exam_intelligence.score_snapshots import MODEL_VERSION
from tests.persona_questions._stub import SBStub


def _snapshot(phase=None, topic="t1"):
    return {"id": f"snap-{topic}-{phase}", "exam_id": "exam-1", "exam_phase_id": phase, "topic_id": topic,
            "status": "locked", "model_version": MODEL_VERSION, "exam_priority_score": 72.5,
            "is_high_yield": True, "confidence_score": 0.81, "evidence_count": 6,
            "computed_at": "2026-01-01T00:00:00Z"}


def _coverage(status="locked", phase="phase-1", topic="t1", cycle=None):
    return {"id": f"cov-{topic}-{phase}-{status}", "exam_id": "exam-1", "exam_cycle_id": cycle,
            "exam_phase_id": phase, "section_id": None, "topic_id": topic, "reviewer_status": status,
            "source_basis": "admin_review", "exam_priority_score": 60.0}


def _phases():
    return [{"id": "phase-1", "exam_id": "exam-1"}, {"id": "phase-2", "exam_id": "exam-1"}]


def test_exam_wide_derivation_skips_a_topic_locked_on_a_phase():
    sb = SBStub({"exam_phases": _phases(), "exam_topic_score_snapshots": [_snapshot(None)],
                 "exam_topic_coverage": [_coverage("locked", "phase-1")]})
    out = derive_topic_coverage(sb, "exam-1")
    assert out["written"] == 0 and out["covered_on_phase"] == 1
    assert [r["exam_phase_id"] for r in sb.db["exam_topic_coverage"]] == ["phase-1"]


def test_lock_on_a_cycle_attached_phase_counts_too():
    sb = SBStub({"exam_phases": _phases(), "exam_topic_score_snapshots": [_snapshot(None)],
                 "exam_topic_coverage": [_coverage("locked", "phase-1", cycle="cyc-1")]})
    out = derive_topic_coverage(sb, "exam-1", dry_run=True)
    assert out["written"] == 0 and out["covered_on_phase"] == 1 and out["proposed"] == []


def test_unlocked_phase_row_does_not_count_as_covered():
    sb = SBStub({"exam_phases": _phases(), "exam_topic_score_snapshots": [_snapshot(None)],
                 "exam_topic_coverage": [_coverage("draft", "phase-1")]})
    out = derive_topic_coverage(sb, "exam-1")
    assert out["written"] == 1 and out["covered_on_phase"] == 0


def test_other_topics_are_still_derived():
    sb = SBStub({"exam_phases": _phases(),
                 "exam_topic_score_snapshots": [_snapshot(None, "t1"), _snapshot(None, "t2")],
                 "exam_topic_coverage": [_coverage("locked", "phase-1", "t1")]})
    out = derive_topic_coverage(sb, "exam-1")
    assert out["written"] == 1 and out["covered_on_phase"] == 1
    assert {(r["topic_id"], r["exam_phase_id"]) for r in sb.db["exam_topic_coverage"]} == {
        ("t1", "phase-1"), ("t2", None)}


def test_phase_scoped_derivation_unchanged():
    """A lock on phase-1 does not stop a phase-2 derivation from writing its row."""
    sb = SBStub({"exam_phases": _phases(), "exam_topic_score_snapshots": [_snapshot("phase-2")],
                 "exam_topic_coverage": [_coverage("locked", "phase-1")]})
    out = derive_topic_coverage(sb, "exam-1", exam_phase_id="phase-2")
    assert out["written"] == 1 and out["covered_on_phase"] == 0


class _FailLockedRead:
    """Fails only the R5 read (the one filtering reviewer_status='locked')."""

    def __init__(self, sb: SBStub):
        self._sb = sb

    def table(self, name):
        q = self._sb.table(name)
        if name != "exam_topic_coverage":
            return q
        eq = q.eq

        def guarded_eq(key, val):
            if key == "reviewer_status" and val == "locked":
                raise RuntimeError("simulated read failure")
            return eq(key, val)

        q.eq = guarded_eq  # type: ignore[method-assign]
        return q


def test_locked_on_phase_read_failure_is_fail_closed():
    sb = SBStub({"exam_phases": _phases(), "exam_topic_score_snapshots": [_snapshot(None)],
                 "exam_topic_coverage": [_coverage("locked", "phase-1")]})
    out = derive_topic_coverage(_FailLockedRead(sb), "exam-1")
    assert out["read_error"] is True and out["written"] == 0
