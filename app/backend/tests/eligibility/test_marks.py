"""ELIG-1 L2 — app/eligibility/marks.py against the shared calculator fixture.

``tests/fixtures/marks_cases.json`` is also read by the frontend suite
(``marksMath.test.js``), so the Python module and the client calculator agree
case for case. Fixture names follow the semantics doc §5.
"""
from __future__ import annotations

import json
import pathlib
from decimal import Decimal

import pytest

from app.eligibility import marks

_CASES = json.loads(
    (pathlib.Path(__file__).resolve().parents[1] / "fixtures" / "marks_cases.json").read_text()
)["cases"]
_BY_NAME = {c["name"]: c for c in _CASES}

#: Every marks / CGPA / float_trap row of the semantics doc §5.
SECTION_5_ROWS = (
    "marks_truncation", "cgpa_equivalence_hit", "cgpa_equivalence_miss", "cgpa_scale_normalise",
    "university_formula_mumbai_synthetic", "float_trap_marks", "float_trap_formula_synthetic",
    "self_reported_flag",
)


def _run(case):
    out = marks.meets_min_percentage(
        case["record"], case["required"], case.get("marks_policy"), case.get("formula")
    )
    return marks.as_json(out)


def test_fixture_has_at_least_15_cases_and_every_section_5_row():
    assert len(_CASES) >= 15
    assert len(_BY_NAME) == len(_CASES), "duplicate case names"
    for name in SECTION_5_ROWS:
        assert name in _BY_NAME, name


@pytest.mark.parametrize("case", _CASES, ids=[c["name"] for c in _CASES])
def test_shared_fixture(case):
    got = _run(case)
    for key, want in case["expect"].items():
        assert got[key] == want, (key, got)
    assert got["explanation"]


# ── §5 fixtures, one named test each ───────────────────────────────────────

def test_marks_truncation():
    out = marks.meets_min_percentage({"grading_system": "marks", "marks_obtained": 5999.5, "marks_max": 10000}, 60)
    assert out["pct"] == Decimal("59.99") and out["result"] == "fail" and out["gap"] == Decimal("0.01")
    assert "0.01 below" in out["explanation"] and "truncated" in out["explanation"]


def test_cgpa_equivalence_hit():
    policy = {"cgpa_equivalence": {"scale": 10, "points": [[6.75, 60]]}}
    out = marks.meets_min_percentage({"grading_system": "cgpa", "cgpa": 6.80, "cgpa_basis": 10}, 60, policy)
    assert out["result"] == "pass" and out["method"] == "cgpa_equivalence"


def test_cgpa_equivalence_miss():
    policy = {"cgpa_equivalence": {"scale": 10, "points": [[6.75, 60], [6.25, 55], [5.75, 50]]}}
    out = marks.meets_min_percentage({"grading_system": "cgpa", "cgpa": 7.0, "cgpa_basis": 10}, 65, policy)
    assert out["result"] == "missing" and out["needs"] == "university_conversion_certificate"


def test_cgpa_scale_normalise():
    policy = {"cgpa_equivalence": {"scale": 10, "points": [[6.75, 60]]}}
    rec = {"grading_system": "cgpa", "cgpa": 2.70, "cgpa_basis": 4}
    assert marks.normalised_cgpa(rec) == Decimal("6.75")
    assert marks.meets_min_percentage(rec, 60, policy)["result"] == "pass"


def test_university_formula_mumbai_synthetic():
    formula = {"reviewer_status": "verified", "scale_max": 10, "multiplier": 7.1, "offset": 11}
    rec = {"grading_system": "cgpa", "cgpa": 6.9, "cgpa_basis": 10}
    assert marks.record_percentage(rec, formula) == {
        "pct": Decimal("59.99"), "source": "university_formula", "needs": None}
    assert marks.meets_min_percentage(rec, 60, None, formula)["result"] == "fail"


def test_float_trap_marks():
    # 29 / 50 * 100 in floats is 57.99999…, which would truncate to 57.99.
    assert 29 / 50 * 100 < 58
    out = marks.meets_min_percentage({"grading_system": "marks", "marks_obtained": 29, "marks_max": 50}, 58)
    assert out["pct"] == Decimal("58.00") and out["result"] == "pass"


def test_float_trap_formula_synthetic():
    assert int((5.1 * 7.1 + 11) * 100) / 100 == 47.2  # the float bug the module avoids
    formula = {"reviewer_status": "verified", "scale_max": 10, "multiplier": 7.1, "offset": 11}
    rp = marks.record_percentage({"grading_system": "cgpa", "cgpa": 5.1, "cgpa_basis": 10}, formula)
    assert rp["pct"] == Decimal("47.21")


def test_self_reported_flag():
    out = marks.meets_min_percentage({"grading_system": "percentage", "percentage": 62}, 60)
    assert out["result"] == "pass" and out["source"] == "self_reported"


def test_record_formula_attached_by_loader_is_used():
    rec = {"grading_system": "cgpa", "cgpa": 6.9, "cgpa_basis": 10,
           "cgpa_formula": {"reviewer_status": "verified", "scale_max": 10, "multiplier": 7.1, "offset": 11}}
    assert marks.meets_min_percentage(rec, 59)["result"] == "pass"


def test_no_minimum_passes():
    assert marks.meets_min_percentage({}, None)["result"] == "pass"
