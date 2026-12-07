"""MOCK-FIX-1 — study_os.marking: negative-marking parse + section resolution."""
from __future__ import annotations

import pytest

from app.study_os.marking import (
    NegativeMarkingInvalid,
    is_descriptive,
    parse_negative_marking,
    resolve_section_marking,
)


@pytest.mark.parametrize(
    "value, marks, expected",
    [
        (None, 1.0, None),
        ("", 1.0, None),
        ("   ", 1.0, None),
        ("0", 1.0, 0.0),
        ("0.0", 1.0, 0.0),
        ("0.0000", 1.0, 0.0),
        ("nil", 1.0, 0.0),
        ("NIL", 1.0, 0.0),
        ("None", 1.0, 0.0),
        ("no", 1.0, 0.0),
        ("-0.5000", 1.0, 0.5),
        ("-0.3125", 1.0, 0.3125),
        ("0.5", 1.0, 0.5),
        ("1/3", 2.0, 0.6667),
        ("1/4th", 1.0, 0.25),
        ("1/3rd", 1.0, 0.3333),
        ("1/4", 1.25, 0.3125),
    ],
)
def test_parse_negative_marking(value, marks, expected):
    assert parse_negative_marking(value, marks_per_question=marks) == expected


@pytest.mark.parametrize("value", ["abc", "1/0", "-", "0.5 marks", "1/3x", True])
def test_parse_negative_marking_rejects_garbage(value):
    with pytest.raises(NegativeMarkingInvalid):
        parse_negative_marking(value, marks_per_question=1.0)


def test_fraction_without_per_question_marks_is_invalid():
    with pytest.raises(NegativeMarkingInvalid):
        parse_negative_marking("1/4", marks_per_question=None)


def test_is_descriptive():
    assert is_descriptive("descriptive")
    assert is_descriptive(" Descriptive ")
    assert not is_descriptive("objective")
    assert not is_descriptive("mixed")
    assert not is_descriptive(None)


def _sec(**over) -> dict:
    row = {
        "question_count": 25, "marks": 50, "negative_marking": "-0.5000",
        "marks_per_question_varies": False,
        "phase_total_questions": None, "phase_total_marks": None,
        "phase_negative_marking": None,
    }
    row.update(over)
    return row


def test_resolves_section_marks_and_penalty():
    assert resolve_section_marking(_sec()) == {
        "marks_per_correct": 2.0, "marks_per_wrong": 0.5, "reasons": [],
    }


def test_section_negative_null_falls_back_to_phase_value():
    out = resolve_section_marking(_sec(negative_marking=None, phase_negative_marking="-0.2500"))
    assert out == {"marks_per_correct": 2.0, "marks_per_wrong": 0.25, "reasons": []}


def test_both_negative_values_null_is_negative_marking_missing():
    out = resolve_section_marking(_sec(negative_marking=None))
    assert out["reasons"] == ["negative_marking_missing"]
    assert out["marks_per_wrong"] is None


def test_explicit_zero_is_no_deduction_not_missing():
    out = resolve_section_marking(_sec(negative_marking="0", phase_negative_marking="-0.5000"))
    assert out == {"marks_per_correct": 2.0, "marks_per_wrong": 0.0, "reasons": []}


def test_section_marks_missing_falls_back_to_phase_totals():
    out = resolve_section_marking(
        _sec(marks=None, phase_total_marks=200, phase_total_questions=200)
    )
    assert out == {"marks_per_correct": 1.0, "marks_per_wrong": 0.5, "reasons": []}


def test_no_marks_anywhere_is_marks_missing():
    out = resolve_section_marking(_sec(marks=None))
    assert out["reasons"] == ["marks_missing"]
    assert out["marks_per_correct"] is None


def test_varies_is_not_ready_even_with_a_phase_penalty():
    out = resolve_section_marking(
        _sec(marks_per_question_varies=True, negative_marking=None, phase_negative_marking="-0.2500")
    )
    assert out["reasons"] == ["marks_per_question_varies"]
    assert out["marks_per_correct"] is None and out["marks_per_wrong"] is None


def test_unparseable_penalty_is_negative_marking_invalid():
    out = resolve_section_marking(_sec(negative_marking="one quarter"))
    assert out["reasons"] == ["negative_marking_invalid"]


def test_legacy_fraction_scales_by_per_question_marks():
    out = resolve_section_marking(_sec(negative_marking="1/4"))
    assert out == {"marks_per_correct": 2.0, "marks_per_wrong": 0.5, "reasons": []}


def test_a_mixed_section_is_refused():
    out = resolve_section_marking(_sec(answer_mode="mixed"))
    assert out == {"marks_per_correct": None, "marks_per_wrong": None,
                   "reasons": ["mixed_section_unsupported"]}
