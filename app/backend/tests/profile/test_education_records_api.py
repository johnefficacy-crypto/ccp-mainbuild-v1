"""ELIG-1 L2.d — multi-record education CRUD, typed experience, verified CGPA
formulas and the PUT /me education mapping."""
from __future__ import annotations

import asyncio

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.api import canonical
from tests.test_profile_advanced_contract import _SB, _u


class _FormulaQ:
    """Minimal query for cgpa_conversion_formulas (filters eq + ilike)."""

    def __init__(self, rows):
        self.rows, self.f, self.like = rows, {}, None

    def select(self, *a, **k): return self
    def eq(self, k, v): self.f[k] = v; return self
    def ilike(self, k, v): self.like = (k, v.strip("%").lower()); return self
    def order(self, *a, **k): return self
    def limit(self, *a, **k): return self

    def execute(self):
        out = [r for r in self.rows if all(r.get(k) == v for k, v in self.f.items())]
        if self.like:
            out = [r for r in out if self.like[1] in r[self.like[0]].lower()]
        return type("E", (), {"data": out})()


class _SBF(_SB):
    def __init__(self):
        super().__init__()
        self.db["aspirant_education"] = []
        self.formulas = [
            {"id": "f-ok", "university_name": "University of Mumbai", "reviewer_status": "verified",
             "scale_max": 10, "multiplier": 7.1, "offset": 11},
            {"id": "f-draft", "university_name": "Mumbai Draft", "reviewer_status": "draft",
             "scale_max": 10, "multiplier": 9, "offset": 0},
        ]

    def table(self, name):
        if name == "cgpa_conversion_formulas":
            return _FormulaQ(self.formulas)
        return super().table(name)


@pytest.fixture
def sb(monkeypatch):
    s = _SBF()
    monkeypatch.setattr(canonical, "get_supabase_admin", lambda: s)
    return s


def _run(coro):
    return asyncio.run(coro)


def test_education_crud_is_multi_record_and_owner_scoped(sb):
    # The stub's insert().execute() echoes the whole table, so read rows back
    # from the stub store.
    _run(canonical.create_education(canonical.EducationIn(
        level="12th", grading_system="percentage", percentage=80), _u()))
    _run(canonical.create_education(canonical.EducationIn(
        level="graduation", degree="B.Com", grading_system="marks", marks_obtained=1450,
        marks_max=2400, university_name="University of Mumbai"), _u()))
    a, b = sb.db["aspirant_education"]
    assert len(_run(canonical.list_education(_u()))["items"]) == 2
    assert b["grading_system"] == "marks" and b["cgpa"] is None and b["percentage"] is None
    with pytest.raises(HTTPException) as exc:
        _run(canonical.update_education(a["id"], canonical.EducationIn(
            level="12th", grading_system="percentage", percentage=81), _u("u2")))
    assert exc.value.status_code == 404
    with pytest.raises(HTTPException):
        _run(canonical.delete_education(a["id"], _u("u2")))
    assert _run(canonical.delete_education(a["id"], _u())) == {"ok": True}
    # (The stub applies delete() before its .eq() filters, so row-level
    # survival is not observable here.)
    assert all(r["id"] != a["id"] for r in sb.db["aspirant_education"])


def test_awaited_result_maps_to_not_completed(sb):
    _run(canonical.create_education(canonical.EducationIn(
        level="post_graduation", grading_system="percentage", percentage=0,
        result_status="awaited", result_expected_date="2026-06-30"), _u()))
    item = sb.db["aspirant_education"][-1]
    assert item["result_status"] == "awaited" and item["is_completed"] is False


@pytest.mark.parametrize("kwargs", [
    {"grading_system": "marks", "marks_obtained": 10},
    {"grading_system": "marks", "marks_obtained": 600, "marks_max": 500},
    {"grading_system": "cgpa"},
    {"grading_system": "cgpa", "cgpa": 9, "cgpa_basis": 4},
    {"grading_system": "percentage"},
    {"grading_system": "percentage", "percentage": 60, "cgpa_formula_id": "00000000-0000-0000-0000-000000000001"},
    {"grading_system": "percentage", "percentage": 60, "result_status": "awaited", "result_declared_date": "2025-01-01"},
    {"grading_system": "grades"},
])
def test_education_validation_rejects(kwargs):
    with pytest.raises(ValidationError):
        canonical.EducationIn(level="graduation", **kwargs)


def test_cgpa_defaults_to_ten_point_scale():
    assert canonical.EducationIn(level="graduation", grading_system="cgpa", cgpa=8.1).cgpa_basis == 10.0


def test_only_a_verified_formula_can_be_linked(sb):
    sb.formulas[0]["id"] = "00000000-0000-0000-0000-0000000000f1"
    sb.formulas[1]["id"] = "00000000-0000-0000-0000-0000000000f2"
    ok = canonical.EducationIn(level="graduation", grading_system="cgpa", cgpa=6.9,
                               cgpa_formula_id="00000000-0000-0000-0000-0000000000f1")
    assert _run(canonical.create_education(ok, _u()))["item"]["cgpa_formula_id"].endswith("f1")
    bad = canonical.EducationIn(level="graduation", grading_system="cgpa", cgpa=6.9,
                                cgpa_formula_id="00000000-0000-0000-0000-0000000000f2")
    with pytest.raises(HTTPException) as exc:
        _run(canonical.create_education(bad, _u()))
    assert exc.value.status_code == 422


def test_cgpa_formulas_lists_verified_only(sb):
    items = _run(canonical.list_cgpa_formulas(university="mumbai", user=_u()))["items"]
    assert [i["id"] for i in items] == ["f-ok"]


def test_experience_accepts_typed_fields_and_rejects_unknown_values(sb):
    item = _run(canonical.create_experience(canonical.ExperienceIn(
        organization="SBI", start_date="2020-01-01", experience_type="lending_credit",
        role_level="officer", employment_basis="permanent", organisation_kind="scb"), _u()))["item"]
    assert item["experience_type"] == "lending_credit" and item["organisation_kind"] == "scb"
    with pytest.raises(ValidationError):
        canonical.ExperienceIn(experience_type="juggling")
    with pytest.raises(ValidationError):
        canonical.ExperienceIn(organisation_kind="bank")


def test_put_me_still_writes_first_record_with_inferred_grading(sb):
    sb.db["aspirant_education"] = [{"id": "e1", "user_id": "u1", "level": "graduation"}]
    sb.db.update({"aspirant_location": [], "aspirant_reservations": [], "aspirant_preferences": []})
    _run(canonical.update_profile(canonical.ProfileUpdate(cgpa=7.2), _u()))
    assert sb.db["aspirant_education"][0]["grading_system"] == "cgpa"
    _run(canonical.update_profile(canonical.ProfileUpdate(percentage=71), _u()))
    assert sb.db["aspirant_education"][0]["grading_system"] == "percentage"
    assert len(sb.db["aspirant_education"]) == 1
