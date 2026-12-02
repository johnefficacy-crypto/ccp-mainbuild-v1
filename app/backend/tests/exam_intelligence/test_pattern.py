"""EI-UI-1 — aspirant-facing exam pattern shaper."""
from __future__ import annotations

import json

from app.exam_intelligence.pattern import exam_pattern
from app.exam_intelligence.status import exam_intelligence_summary
from tests.persona_questions._stub import SBStub

EXAM = "exam-upsc"


def _cycle(cid, name, year, status="expected", reviewer_status="verified"):
    return {"id": cid, "exam_id": EXAM, "cycle_name": name, "year": year,
            "status": status, "reviewer_status": reviewer_status}


def _phase(pid, slug, name, order, cycle_id=None, **fields):
    return {"id": pid, "exam_id": EXAM, "exam_cycle_id": cycle_id, "phase_slug": slug,
            "phase_name": name, "phase_order": order, "status": "active",
            "duration_mins": None, "total_questions": None, "total_marks": None,
            "negative_marking": None, **fields}


def _section(sid, phase_id, label, sort_order=0, **fields):
    return {"id": sid, "exam_phase_id": phase_id, "section_label": label,
            "sort_order": sort_order, "question_count": None, "marks": None,
            "duration_mins": None, "negative_marking": None, **fields}


def _upsc_db():
    """Cycle-bound UPSC CSE 2026 pattern plus a template pattern that must
    NOT leak into the response while the cycle has data."""
    return {
        "exams": [{"id": EXAM, "slug": "upsc-cse", "name": "UPSC CSE", "is_active": True}],
        "exam_cycles": [
            _cycle("cy-2025", "CSE 2025", 2025, status="completed"),
            _cycle("cy-2026", "CSE 2026", 2026, status="active"),
            # Higher year but DRAFT: not aspirant-readable, must not be chosen.
            _cycle("cy-2027", "CSE 2027", 2027, status="active", reviewer_status="draft"),
        ],
        "exam_phases": [
            _phase("ph-pre", "prelims", "Prelims", 1, "cy-2026"),
            _phase("ph-mains", "mains", "Mains", 2, "cy-2026",
                   total_marks="1750.00", negative_marking="  "),
            _phase("ph-int", "interview", "Interview", 3, "cy-2026", total_marks=275),
            # Cycle phase with nothing to show -> omitted.
            _phase("ph-med", "medical", "Medical", 4, "cy-2026"),
            # Template phases for the same exam.
            _phase("tp-pre", "prelims", "Prelims (typical)", 1, None,
                   total_questions=180, duration_mins=240),
            # Draft-cycle phase.
            _phase("ph-27", "prelims", "Prelims 2027", 1, "cy-2027", total_questions=999),
        ],
        "exam_phase_sections": [
            _section("s2", "ph-pre", "CSAT (Paper II)", 2, question_count=80, marks=200,
                     duration_mins=120, negative_marking="1/3rd of marks per wrong answer"),
            _section("s1", "ph-pre", "General Studies (Paper I)", 1, question_count=100,
                     marks=200.0, duration_mins=120,
                     negative_marking="1/3rd of marks per wrong answer"),
            # A section with no data is omitted.
            _section("s3", "ph-pre", "Empty section", 3),
            _section("s9", "tp-pre", "Typical GS", 1, question_count=100),
        ],
    }


def test_cycle_source_wins_over_template_and_never_mixes():
    pattern = exam_pattern(SBStub(_upsc_db()), EXAM)
    assert pattern["source"] == "cycle"
    assert pattern["cycle_name"] == "CSE 2026"
    assert [p["phase_name"] for p in pattern["phases"]] == ["Prelims", "Mains", "Interview"]
    names = json.dumps(pattern)
    assert "typical" not in names.lower()      # no template phase/section
    assert "Prelims 2027" not in names          # no draft-cycle phase


def test_response_shape_null_fields_omitted_and_sections_ordered():
    pattern = exam_pattern(SBStub(_upsc_db()), EXAM)
    assert pattern == {
        "source": "cycle",
        "cycle_name": "CSE 2026",
        "phases": [
            {
                "phase_slug": "prelims", "phase_name": "Prelims", "phase_order": 1,
                "sections": [
                    {"name": "General Studies (Paper I)", "question_count": 100, "marks": 200,
                     "duration_mins": 120, "negative_marking": "1/3rd of marks per wrong answer"},
                    {"name": "CSAT (Paper II)", "question_count": 80, "marks": 200,
                     "duration_mins": 120, "negative_marking": "1/3rd of marks per wrong answer"},
                ],
            },
            # numeric string -> number; blank negative_marking omitted; no sections.
            {"phase_slug": "mains", "phase_name": "Mains", "phase_order": 2,
             "total_marks": 1750, "sections": []},
            {"phase_slug": "interview", "phase_name": "Interview", "phase_order": 3,
             "total_marks": 275, "sections": []},
        ],
    }


def test_template_fallback_when_current_cycle_has_no_pattern_data():
    db = _upsc_db()
    # Strip every pattern value from the 2026 cycle's phases and sections.
    for phase in db["exam_phases"]:
        if phase["exam_cycle_id"] == "cy-2026":
            phase.update(duration_mins=None, total_questions=None, total_marks=None,
                         negative_marking=None)
    db["exam_phase_sections"] = [s for s in db["exam_phase_sections"] if s["exam_phase_id"] == "tp-pre"]
    pattern = exam_pattern(SBStub(db), EXAM)
    assert pattern == {
        "source": "template",
        "cycle_name": None,
        "phases": [
            {"phase_slug": "prelims", "phase_name": "Prelims (typical)", "phase_order": 1,
             "duration_mins": 240, "total_questions": 180,
             "sections": [{"name": "Typical GS", "question_count": 100}]},
        ],
    }


def test_template_used_when_exam_has_no_verified_cycle():
    db = _upsc_db()
    for cycle in db["exam_cycles"]:
        cycle["reviewer_status"] = "draft"
    pattern = exam_pattern(SBStub(db), EXAM)
    assert pattern["source"] == "template"
    assert [p["phase_name"] for p in pattern["phases"]] == ["Prelims (typical)"]


def test_older_cycle_phases_are_not_borrowed():
    """Only the CURRENT cycle or the template may supply phases."""
    db = _upsc_db()
    db["exam_phases"] = [
        _phase("old", "prelims", "Prelims 2025", 1, "cy-2025", total_questions=100),
    ]
    db["exam_phase_sections"] = []
    assert exam_pattern(SBStub(db), EXAM) is None


def test_pattern_is_none_when_nothing_has_data():
    db = _upsc_db()
    db["exam_phases"] = [
        _phase("a", "prelims", "Prelims", 1, "cy-2026"),
        _phase("b", "prelims", "Prelims", 1, None),
    ]
    db["exam_phase_sections"] = [_section("s", "a", "GS", 1)]
    assert exam_pattern(SBStub(db), EXAM) is None
    assert exam_pattern(SBStub({}), EXAM) is None
    assert exam_pattern(SBStub(_upsc_db()), None) is None


def test_cancelled_phase_is_not_part_of_the_pattern():
    db = _upsc_db()
    for phase in db["exam_phases"]:
        if phase["id"] == "ph-int":
            phase["status"] = "cancelled"
    pattern = exam_pattern(SBStub(db), EXAM)
    assert [p["phase_slug"] for p in pattern["phases"]] == ["prelims", "mains"]


def test_negative_marking_text_is_passed_through_verbatim():
    db = _upsc_db()
    db["exam_phases"] = [
        _phase("t", "tier-1", "Tier I", 1, None, negative_marking=" 0.50 for each wrong answer "),
    ]
    db["exam_phase_sections"] = []
    pattern = exam_pattern(SBStub(db), EXAM)
    assert pattern["phases"][0]["negative_marking"] == "0.50 for each wrong answer"


def test_summary_payload_carries_pattern_additively():
    summary = exam_intelligence_summary(SBStub(_upsc_db()), "upsc-cse")
    assert summary["pattern"]["source"] == "cycle"
    # Existing keys are all still present.
    for key in ("exam", "available", "topics", "verified_pyq_counts", "competition_series",
                "cutoff_series", "vacancy_series", "pyq_papers", "difficulty_heatmap",
                "verified_only"):
        assert key in summary
    # Pattern alone does not flip `available`.
    assert summary["available"] is False


def test_summary_pattern_is_none_for_unknown_exam():
    summary = exam_intelligence_summary(SBStub({}), "no-such-exam")
    assert summary["pattern"] is None
