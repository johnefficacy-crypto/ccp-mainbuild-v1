"""ELIG-1 L2 — app/eligibility/experience.py."""
from __future__ import annotations

from datetime import date

from app.eligibility import experience as ex

REQ = {
    "kind": "knockout", "min_years": 2, "experience_types": ["lending_credit", "risk_management"],
    "role_levels": ["officer"], "organisation_kinds": ["scb", "aifi"], "employment_bases": None,
    "post_qualification": False, "reckoned_on": "2026-12-11", "excluded_types": ["retail_lending_only"],
}


def _rec(**kw):
    base = {"experience_type": "lending_credit", "role_level": "officer", "organisation_kind": "scb",
            "employment_basis": "permanent", "start_date": "2021-12-11", "end_date": None}
    base.update(kw)
    return base


def test_vocabulary_matches_migration_315():
    assert len(ex.EXPERIENCE_TYPES) == 19 and "retail_lending_only" in ex.EXPERIENCE_TYPES


def test_completed_years_to_reckoning_date():
    assert ex.years_of([_rec()], REQ) == 5


def test_only_matching_records_count():
    recs = [_rec(role_level="clerical"), _rec(organisation_kind="private"), _rec(experience_type="treasury")]
    assert ex.years_of(recs, REQ) == 0


def test_excluded_types_never_count():
    req = {**REQ, "experience_types": ["lending_credit", "retail_lending_only"]}
    assert ex.years_of([_rec(experience_type="retail_lending_only")], req) == 0


def test_overlapping_records_are_not_double_counted():
    recs = [_rec(start_date="2020-01-01", end_date="2022-12-31"),
            _rec(experience_type="risk_management", start_date="2022-01-01", end_date="2023-12-31")]
    assert ex.years_of(recs, {**REQ, "reckoned_on": "2026-01-01"}) == 4


def test_post_qualification_counts_after_result_date_only():
    req = {**REQ, "post_qualification": True}
    assert ex.years_of([_rec(start_date="2020-01-01")], req, date(2024, 12, 11)) == 2
    assert ex.years_of([_rec(start_date="2020-01-01")], req, None) == "missing"


def test_unknown_attributes_are_missing_unless_already_enough():
    recs = [_rec(role_level=None)]
    assert ex.years_of(recs, REQ) == "missing"
    assert ex.years_of(recs + [_rec(start_date="2020-01-01")], REQ, min_years=2) == 6


def test_no_reckoning_date_is_missing_never_today():
    assert ex.years_of([_rec()], {**REQ, "reckoned_on": None}) == "missing"
