"""ELIG-SCHEMA-2 — rule types for wave 2 and state exams (D16–D29).

One pass / fail / missing-data test per branch, and the three worked fixtures
of docs/architecture/eligibility-notification-semantics.md §6 (NDA-style,
SSC GD-style, MPSC-style). Every value is synthetic: these are semantics
tests, not notification facts, and nothing is seeded into a database.
"""
from __future__ import annotations

import pytest

from app.eligibility.marks import meets_min_percentage
from app.exam_eligibility import schema2
from app.exam_eligibility.cycle_semantics import evaluate_cycle_stream, merge_cycle_rules
from app.exam_eligibility.evaluator import (
    _eval_qualification_combination,
    invalidate_eligibility_rules_cache,
    summarize_user_eligibility,
)
from app.exam_eligibility.public_rules import public_eligibility_rules
from tests.persona_questions._stub import SBStub

_CYCLE = {"notification_date": "2026-12-01", "status": "open", "reviewer_status": "verified",
          "cycle_name": "Synthetic 2027"}


def _rule(rule_type, value_json=None, *, scope="all", value_num=None, value_text=None,
          clause="Para 9 (synthetic)", knockout=True):
    return {"scope": scope, "rule_type": rule_type, "value_num": value_num, "value_text": value_text,
            "value_json": value_json, "cutoff_date_basis": None, "cutoff_date": None,
            "is_knockout": knockout, "reviewer_status": "verified", "clause_ref": clause}


WINDOW = _rule("dob_window", {"born_on_or_after": "1997-08-02", "born_on_or_before": "2006-08-01",
                              "age_as_on": "2026-08-01"})


def _relax(kind, years, category=None, **extra):
    return _rule("age_relaxation", {"kind": kind, "years": years, "category": category,
                                    "requires_reserved_posts": False, "cumulative_with_category": False,
                                    "method": "standard", **extra})


def _grad(**extra):
    return {"level": "graduation", "grading_system": "percentage", "percentage": 70, "disciplines": [],
            "result_declared_date": "2020-06-01", **extra}


def _twelfth(**extra):
    return {"level": "12th", "grading_system": "percentage", "percentage": 75, "disciplines": [],
            "result_declared_date": "2017-06-01", **extra}


def _person(**extra):
    base = {"category": "general", "date_of_birth": "2000-01-01", "gender": "male",
            "education_records": [_grad()]}
    base.update(extra)
    return base


def _judge(rules, profile, **kw):
    return evaluate_cycle_stream([WINDOW, *rules], profile, cycle=_CYCLE, **kw)


def _text(verdict) -> str:
    return " ".join(verdict["reasons"] + verdict["explanations"])


# ── D16 marital_status ─────────────────────────────────────────────────────

MARITAL = _rule("marital_status", {"required": "unmarried", "applies_to_genders": ["male"],
                                   "until": "training_completion"})


def test_d16_unmarried_passes_with_the_clause():
    v = _judge([MARITAL], _person(marital_status="unmarried"))
    assert v["status"] == "eligible"
    assert "Unmarried men only, until training is completed (Para 9 (synthetic))." in _text(v)


def test_d16_married_fails():
    v = _judge([MARITAL], _person(marital_status="married"))
    assert v["status"] == "not_eligible"
    assert v["reasons"] == ["Unmarried men only, until training is completed (Para 9 (synthetic)). You are married."]


def test_d16_missing_is_conditional_never_eligible():
    v = _judge([MARITAL], _person())
    assert v["status"] == "conditional"
    assert v["missing_fields"] == ["marital_status"]
    assert v["reasons"] == ["Requires: Unmarried men only, until training is completed (Para 9 (synthetic))."]


def test_d16_rule_for_men_does_not_apply_to_women_and_missing_gender_is_conditional():
    assert _judge([MARITAL], _person(gender="female", marital_status="married"))["status"] == "eligible"
    v = _judge([MARITAL], _person(gender=None, marital_status="unmarried"))
    assert v["status"] == "conditional" and "gender" in v["missing_fields"]


def test_d16_accepts_widens_the_rule():
    rule = _rule("marital_status", {"required": "unmarried", "accepts": ["widowed", "divorced"]})
    assert _judge([rule], _person(marital_status="widowed"))["status"] == "eligible"
    assert _judge([rule], _person(marital_status="married"))["status"] == "not_eligible"


# ── D17 subject_requirement ─────────────────────────────────────────────────

PHY_MATHS = _rule("subject_requirement", {"level": "class_12", "all_of": ["physics", "mathematics"],
                                          "any_of": None, "min_percentage_in_subjects": None})


def test_d17_pass_fail_missing():
    ok = _person(education_records=[_twelfth(subjects=["physics", "mathematics", "chemistry"])])
    assert _judge([PHY_MATHS], ok)["status"] == "eligible"
    bad = _person(education_records=[_twelfth(subjects=["biology", "chemistry", "physics"])])
    v = _judge([PHY_MATHS], bad)
    assert v["status"] == "not_eligible"
    assert v["reasons"] == ["Requires Physics and Mathematics in Class 12 (Para 9 (synthetic))."]
    none = _judge([PHY_MATHS], _person(education_records=[_twelfth()]))
    assert none["status"] == "conditional" and none["missing_fields"] == ["subjects"]


def test_d17_any_of_and_subject_marks():
    rule = _rule("subject_requirement", {"level": "graduation", "all_of": [],
                                         "any_of": ["economics", "statistics"],
                                         "min_percentage_in_subjects": 50})
    v = _judge([rule], _person(education_records=[_grad(subjects=["statistics"])]))
    assert v["status"] == "conditional" and v["missing_fields"] == ["subject_marks"]
    assert _judge([rule], _person(education_records=[_grad(subjects=["history"])]))["status"] == "not_eligible"


# ── D18 physical_standard / medical_standard ────────────────────────────────

PST = _rule("physical_standard", {"stage": "PST", "relaxations_text": None, "rows": [
    {"gender": "male", "categories": ["general"], "regions": None, "min_height_cm": 170,
     "min_chest_cm": 80, "chest_expansion_cm": 5, "min_weight_kg": None},
    {"gender": "male", "categories": ["st"], "regions": None, "min_height_cm": 162.5},
    {"gender": "female", "categories": None, "regions": None, "min_height_cm": 157},
]})


def test_d18_nothing_entered_is_advisory_only():
    v = _judge([PST], _person())
    assert v["status"] == "eligible" and v["missing_fields"] == [] and "warnings" not in v
    assert ("Height measured at PST: 170 cm, chest 80 cm (+5 cm expanded) (men, General) "
            "(Para 9 (synthetic)).") in v["explanations"]


def test_d18_below_standard_is_a_blocking_warning_not_a_verdict():
    v = _judge([PST], _person(physical={"height_cm": 165, "chest_cm": 82, "chest_expanded_cm": 86,
                                        "weight_kg": None}))
    assert v["status"] == "eligible"
    assert v["warnings"] == [{
        "rule_type": "physical_standard", "blocking": True, "clause_ref": "Para 9 (synthetic)",
        "text": ("Below the published physical standard (min_height_cm 170, yours 165; "
                 "chest_expansion_cm 5, yours 4) (Para 9 (synthetic))."),
    }]


def test_d18_meets_standard_and_category_row():
    v = _judge([PST], _person(category="st", physical={"height_cm": 163, "chest_cm": None,
                                                       "chest_expanded_cm": None, "weight_kg": None}))
    assert v["status"] == "eligible" and "warnings" not in v
    assert any("meet the published standard" in e and "162.5 cm" in e for e in v["explanations"])


def test_d18_medical_standard_is_informational():
    rule = _rule("medical_standard", {"stage": "medical", "categories": [
        {"code": "SHAPE-1", "label": "Fit for all duties", "vision_text": "6/6"}]})
    v = _judge([rule], _person())
    assert v["status"] == "eligible"
    assert ("Medical standard at the medical examination: Fit for all duties (6/6) "
            "(Para 9 (synthetic)).") in v["explanations"]


# ── D19 domicile ───────────────────────────────────────────────────────────

def test_d19_required_pass_fail_missing_and_location_fallback():
    rule = _rule("domicile", {"mode": "required", "states": ["MH"], "proof": "domicile_certificate"})
    assert _judge([rule], _person(domicile_state="Maharashtra"))["status"] == "eligible"
    assert _judge([rule], _person(location_state="MH"))["status"] == "eligible"
    v = _judge([rule], _person(domicile_state="Karnataka"))
    assert v["status"] == "not_eligible"
    assert v["reasons"] == ["Only candidates domiciled in Maharashtra can apply; you are domiciled in "
                            "Karnataka (Para 9 (synthetic))."]
    missing = _judge([rule], _person())
    assert missing["status"] == "conditional" and missing["missing_fields"] == ["domicile_state"]


def test_d19_vacancy_by_domicile_is_never_a_knockout():
    rules = [_rule("domicile", {"mode": "vacancy_by_domicile", "states": None, "proof": None}),
             _rule("reserved_posts", {"ur": 10, "ews": 2, "obc": 5, "sc": 3, "st": 1, "pwbd": 1,
                                      "region": "BR"})]
    v = _judge(rules, _person(domicile_state="Bihar"))
    assert v["status"] == "eligible"
    assert "You compete for Bihar vacancies: 21 posts (Para 9 (synthetic))." in v["explanations"]
    unknown = _judge(rules, _person())
    assert unknown["status"] == "eligible" and unknown["missing_fields"] == []


# ── D20 category_scheme ─────────────────────────────────────────────────────

MH_SCHEME = _rule("category_scheme", {"scheme": "state", "state_code": "MH", "non_domicile_category": "open",
                                      "categories": ["sc", "st", "vj_a", "nt_b", "nt_c", "nt_d", "sbc",
                                                     "obc", "sebc", "ews", "open"]})
OLD = "1994-01-01"  # needs a relaxation of at least 4 years


def test_d20_non_domicile_is_evaluated_as_open():
    rules = [MH_SCHEME, _relax("category", 5, "obc")]
    v = _judge(rules, _person(category="obc", state_category="obc", domicile_state="Karnataka",
                              date_of_birth=OLD))
    assert v["status"] == "not_eligible"
    assert any("treated as Open" in e for e in v["explanations"])


def test_d20_domiciled_state_category_gets_the_relaxation():
    rules = [MH_SCHEME, _relax("category", 5, "nt_b")]
    v = _judge(rules, _person(category="obc", state_category="nt_b", domicile_state="MH", date_of_birth=OLD))
    assert v["status"] == "eligible"
    assert any("NT(B) age relaxation of 5 years applied." in e for e in v["explanations"])


def test_d20_missing_state_category_or_domicile_makes_the_relaxation_conditional():
    rules = [MH_SCHEME, _relax("category", 5, "nt_b")]
    v = _judge(rules, _person(domicile_state="MH", date_of_birth=OLD))
    assert v["status"] == "conditional" and v["missing_fields"] == ["state_category"]
    w = _judge(rules, _person(state_category="nt_b", date_of_birth=OLD))
    assert w["status"] == "conditional" and w["missing_fields"] == ["domicile_state"]


def test_d20_explicit_central_scheme_is_todays_behaviour():
    central = _rule("category_scheme", {"scheme": "central", "state_code": None,
                                        "categories": ["sc", "st", "obc", "ews", "general"],
                                        "non_domicile_category": "general"})
    who = _person(category="obc", date_of_birth=OLD)
    assert _judge([central, _relax("category", 5, "obc")], who) == _judge([_relax("category", 5, "obc")], who)


# ── D21 language_requirement ────────────────────────────────────────────────

MARATHI = _rule("language_requirement", {"language": "marathi", "mode": "read_write_speak", "level": None})


def test_d21_pass_fail_missing():
    lang = {"language": "marathi", "can_read": True, "can_write": True, "can_speak": True,
            "studied_at_level": None}
    assert _judge([MARATHI], _person(languages=[lang]))["status"] == "eligible"
    assert _judge([MARATHI], _person(languages=[{**lang, "can_write": False}]))["status"] == "not_eligible"
    v = _judge([MARATHI], _person())
    assert v["status"] == "conditional" and v["missing_fields"] == ["languages"]
    assert v["reasons"] == ["Requires: Must read, write and speak Marathi (Para 9 (synthetic))."]


def test_d21_studied_as_subject_level():
    rule = _rule("language_requirement", {"language": "marathi", "mode": "studied_as_subject",
                                          "level": "class_10"})
    row = {"language": "marathi", "can_read": None, "can_write": None, "can_speak": None}
    assert _judge([rule], _person(languages=[{**row, "studied_at_level": "class_12"}]))["status"] == "eligible"
    assert _judge([rule], _person(languages=[{**row, "studied_at_level": None}]))["status"] == "conditional"


# ── D22 nationality_set ─────────────────────────────────────────────────────

NATIONALITY = _rule("nationality_set", {"allowed": ["indian_citizen", "nepal", "bhutan"]})


def test_d22_pass_fail_missing_and_certificate_advisory():
    assert _judge([NATIONALITY], _person(nationality="Indian"))["status"] == "eligible"
    nepal = _judge([NATIONALITY], _person(nationality_status="nepal"))
    assert nepal["status"] == "eligible"
    assert any("certificate of eligibility" in e for e in nepal["explanations"])
    assert _judge([NATIONALITY], _person(nationality_status="pio_migrated"))["status"] == "not_eligible"
    missing = _judge([NATIONALITY], _person())
    assert missing["status"] == "conditional" and missing["missing_fields"] == ["nationality_status"]


# ── D23 PwBD suitability ────────────────────────────────────────────────────

PWBD_RULES = [_relax("pwbd", 10), _rule("pwbd_suitability", {"suitable": ["OA", "OL", "LV"]})]


def test_d23_suitable_unsuitable_missing():
    who = _person(pwbd_status="yes", date_of_birth="1990-01-01")
    assert _judge(PWBD_RULES, {**who, "pwd_type": "one leg"})["status"] == "eligible"
    unsuitable = _judge(PWBD_RULES, {**who, "pwd_type": "HH"})
    assert unsuitable["status"] == "not_eligible"
    assert any("not among those identified as suitable" in r for r in unsuitable["reasons"])
    missing = _judge(PWBD_RULES, who)
    assert missing["status"] == "conditional" and missing["missing_fields"] == ["pwd_type"]


def test_d23_pwd_type_normalisation():
    assert [schema2.pwbd_code(x) for x in ("OA", "oa", "Low Vision", "ASD(M)", "b", "B", "blind", "xyz")] == \
        ["OA", "OA", "LV", "ASD(M)", "b", "B", "B", None]


# ── D24 ex-servicemen detail ────────────────────────────────────────────────

ESM = [_relax("ex_serviceman", 5, cumulative_with_category=True, min_service_years=5,
              release_modes=["completed_term", "medical"])]


def test_d24_pass_fail_missing():
    who = _person(ex_serviceman=True, date_of_birth="1993-01-01")
    ok = _judge(ESM, {**who, "esm_service_years": 6, "esm_release_mode": "completed_term"})
    assert ok["status"] == "eligible"
    own = _judge(ESM, {**who, "esm_service_years": 6, "esm_release_mode": "own_request"})
    assert own["status"] == "not_eligible"
    assert any("released on completing the term of engagement or on medical grounds" in r for r in own["reasons"])
    short = _judge(ESM, {**who, "esm_service_years": 3, "esm_release_mode": "completed_term"})
    assert short["status"] == "not_eligible"
    missing = _judge(ESM, who)
    assert missing["status"] == "conditional" and missing["missing_fields"] == ["esm_service_details"]


# ── D25 exclusive groups ────────────────────────────────────────────────────

def test_d25_exclusive_groups_are_shown_never_a_knockout():
    limit = _rule("application_limit", {"max_streams": 2, "exclusive_groups": [["depr", "dsim"]]})
    v = _judge([limit], _person())
    assert v["status"] == "eligible"
    assert "Apply for only one of: DEPR, DSIM (Para 9 (synthetic))." in v["explanations"]


# ── D26 per-stream relaxation cancel ────────────────────────────────────────

def test_d26_stream_policy_drops_every_cycle_wide_relaxation():
    wide = [WINDOW, _relax("category", 3, "obc"), _relax("pwbd", 10)]
    policy = {**_rule("age_relaxation_policy", {"none": True, "clause": "Note 2"}), "stream_id": "s-legal"}
    merged = merge_cycle_rules(wide, [policy])
    assert [r["rule_type"] for r in merged] == ["dob_window", "age_relaxation_policy"]
    who = _person(category="obc", date_of_birth="1996-01-01")
    plain = evaluate_cycle_stream(merge_cycle_rules(wide, []), who, cycle=_CYCLE)
    cancelled = evaluate_cycle_stream(merged, who, cycle=_CYCLE, stream_name="Legal")
    assert plain["status"] == "eligible" and cancelled["status"] == "not_eligible"
    assert "No age relaxation applies to Legal (Para 9 (synthetic))." in cancelled["explanations"]


def test_d26_a_streams_own_relaxation_still_applies():
    policy = _rule("age_relaxation_policy", {"none": True})
    own = _relax("category", 3, "obc")
    merged = merge_cycle_rules([WINDOW, _relax("category", 5, "sc")], [policy, own])
    assert [r["value_json"].get("category") for r in merged if r["rule_type"] == "age_relaxation"] == ["obc"]


# ── D27 course duration / D28 cross-record AND ──────────────────────────────

def _records(*recs):
    return {"education_records": [{"disciplines": r.get("disciplines", []), "level": r["level"],
                                   "percentage": r.get("percentage"), **r} for r in recs]}


def test_d27_min_duration_years():
    node = {"op": "and", "clauses": [{"rule_type": "education_min_level", "value_text": "graduation",
                                      "min_duration_years": 4}]}
    assert _eval_qualification_combination(node, _records({"level": "graduation", "duration_years": 4})) == "pass"
    assert _eval_qualification_combination(node, _records({"level": "graduation", "duration_years": 3})) == "fail"
    assert _eval_qualification_combination(node, _records({"level": "graduation"})) == "missing"
    plain = {"op": "and", "clauses": [{"rule_type": "education_min_level", "value_text": "graduation"}]}
    assert _eval_qualification_combination(plain, _records({"level": "graduation"})) == "pass"


def test_d28_cross_record_and():
    clauses = [{"rule_type": "discipline", "value_text": "Mathematics"},
               {"rule_type": "discipline", "value_text": "Statistics"}]
    who = _records({"level": "post_graduation", "disciplines": ["M.Sc.", "Mathematics"]},
                   {"level": "diploma", "disciplines": ["PG Diploma", "Statistics"]})
    assert _eval_qualification_combination({"op": "and", "clauses": clauses}, who) == "fail"
    assert _eval_qualification_combination({"op": "and", "cross_record": True, "clauses": clauses}, who) == "pass"
    one = _records({"level": "post_graduation", "disciplines": ["Mathematics"]})
    assert _eval_qualification_combination({"op": "and", "cross_record": True, "clauses": clauses}, one) == "fail"


def test_alternatives_10th_plus_iti_or_nac_need_no_new_shape():
    node = {"op": "and", "clauses": [
        {"rule_type": "education_min_level", "value_text": "10th"},
        {"op": "or", "clauses": [{"rule_type": "certification", "value_text": "ITI"},
                                 {"rule_type": "certification", "value_text": "NAC"}]}]}
    tenth = _records({"level": "10th"})
    assert _eval_qualification_combination(node, {**tenth, "certifications": ["NAC"]}) == "pass"
    assert _eval_qualification_combination(node, {**tenth, "certifications": []}) == "fail"


# ── D29 non-10 CGPA scales ──────────────────────────────────────────────────

def test_d29_normalise_to_10_truncates_before_the_equivalence_point():
    record = {"grading_system": "cgpa", "cgpa": "2.703", "cgpa_basis": 4}
    policy = {"basis": "not_stated", "rounding": "truncate", "university_formula_first": True,
              "cgpa_equivalence": {"scale": 10, "points": [[6.755, 60]]}}
    exact = meets_min_percentage(record, 60, policy)
    assert exact["result"] == "pass"  # 6.7575 without the flag (today's behaviour)
    truncated = meets_min_percentage(record, 60, {**policy, "normalise_to_10": True})
    assert truncated["result"] == "fail"  # 6.75 after truncation
    assert "truncated to two decimals" in truncated["explanation"]


# ── gender per stream (verify only) ─────────────────────────────────────────

def test_gender_per_stream_uses_the_existing_gender_rule():
    army = [_rule("gender", value_text="male"), _rule("education_min_level", value_text="12th")]
    assert _judge(army, _person(gender="female"))["status"] == "not_eligible"
    assert _judge(army, _person(gender="male"))["status"] == "eligible"


# ── worked fixtures (semantics doc §6) ──────────────────────────────────────

NDA_WINDOW = _rule("dob_window", {"born_on_or_after": "2008-07-02", "born_on_or_before": "2011-07-01",
                                  "age_as_on": "2027-07-01"})
NDA_WIDE = [NDA_WINDOW, _rule("gender", value_text="male"),
            _rule("marital_status", {"required": "unmarried", "applies_to_genders": None,
                                     "until": "training_completion"})]
NDA_ARMY = [_rule("education_min_level", value_text="12th")]
NDA_AIR_FORCE = [_rule("education_min_level", value_text="12th"),
                 _rule("subject_requirement", {"level": "class_12", "all_of": ["physics", "mathematics"],
                                               "any_of": None, "min_percentage_in_subjects": None},
                       clause="Para 3(c)(ii)")]


def test_fixture_nda_2027_style():
    who = {"category": "general", "date_of_birth": "2009-05-01", "gender": "male",
           "marital_status": "unmarried", "education_records": [_twelfth(result_declared_date="2026-05-20")]}
    army = evaluate_cycle_stream(merge_cycle_rules(NDA_WIDE, NDA_ARMY), who, cycle=_CYCLE, stream_scoped=True)
    air = evaluate_cycle_stream(merge_cycle_rules(NDA_WIDE, NDA_AIR_FORCE), who, cycle=_CYCLE, stream_scoped=True)
    assert army["status"] == "eligible"
    assert air["status"] == "conditional"
    assert air["missing_fields"] == ["subjects"]
    assert air["reasons"] == ["Add your Class 12 subjects: requires Physics and Mathematics in Class 12 "
                              "(Para 3(c)(ii))."]
    married = evaluate_cycle_stream(merge_cycle_rules(NDA_WIDE, NDA_ARMY), {**who, "marital_status": "married"},
                                    cycle=_CYCLE, stream_scoped=True)
    assert married["status"] == "not_eligible"


GD_RULES = [
    _rule("dob_window", {"born_on_or_after": "2003-01-02", "born_on_or_before": "2008-01-01",
                         "age_as_on": "2026-01-01"}),
    _rule("education_min_level", value_text="10th"),
    _rule("domicile", {"mode": "vacancy_by_domicile", "states": None, "proof": "domicile_certificate"},
          clause="Para 6"),
    _rule("reserved_posts", {"ur": 900, "ews": 220, "obc": 590, "sc": 330, "st": 22, "pwbd": 0,
                             "region": "BR"}),
    _rule("reserved_posts", {"ur": 1500, "ews": 380, "obc": 1000, "sc": 780, "st": 40, "pwbd": 0,
                             "region": "UP"}),
    _rule("physical_standard", {"stage": "PST", "relaxations_text": None, "rows": [
        {"gender": "male", "categories": None, "regions": None, "min_height_cm": 170,
         "min_chest_cm": 80, "chest_expansion_cm": 5},
        {"gender": "female", "categories": None, "regions": None, "min_height_cm": 157}]},
        clause="Para 11"),
]


def test_fixture_ssc_gd_style():
    who = {"category": "general", "date_of_birth": "2005-03-03", "gender": "male", "domicile_state": "Bihar",
           "education_records": [{"level": "10th", "grading_system": "percentage", "percentage": 61,
                                  "disciplines": [], "result_declared_date": "2021-05-01"}]}
    v = evaluate_cycle_stream(GD_RULES, who, cycle=_CYCLE, stream_scoped=True)
    assert v["status"] == "eligible"
    assert v["missing_fields"] == [] and "warnings" not in v
    assert ("You compete for Bihar vacancies: 2062 posts (Para 6). Keep your domicile certificate ready."
            in v["explanations"])
    assert ("Height measured at PST: 170 cm, chest 80 cm (+5 cm expanded) (men) (Para 11)."
            in v["explanations"])


MPSC_RULES = [
    _rule("dob_window", {"born_on_or_after": "1988-01-02", "born_on_or_before": "2007-01-01",
                         "age_as_on": "2026-01-01"}),
    _rule("education_min_level", value_text="graduation"),
    MH_SCHEME,
    _relax("category", 5, "obc"),
    _rule("language_requirement", {"language": "marathi", "mode": "read_write_speak", "level": None},
          clause="Para 5.4"),
]


def test_fixture_mpsc_style():
    who = {"category": "obc", "state_category": "obc", "date_of_birth": "1995-06-01", "gender": "female",
           "domicile_state": "Karnataka", "education_records": [_grad()]}
    v = evaluate_cycle_stream(MPSC_RULES, who, cycle=_CYCLE, stream_scoped=True)
    assert v["status"] == "conditional"
    assert v["missing_fields"] == ["languages"]
    assert v["reasons"] == ["Requires: Must read, write and speak Marathi (Para 5.4)."]
    assert any("not domiciled in Maharashtra, so you are treated as Open" in e for e in v["explanations"])
    older = evaluate_cycle_stream(MPSC_RULES, {**who, "date_of_birth": "1986-06-01"}, cycle=_CYCLE,
                                  stream_scoped=True)
    assert older["status"] == "not_eligible"  # evaluated as Open: no OBC relaxation
    domiciled = evaluate_cycle_stream(MPSC_RULES, {**who, "date_of_birth": "1986-06-01", "domicile_state": "MH"},
                                      cycle=_CYCLE, stream_scoped=True)
    assert domiciled["status"] == "conditional"  # OBC relaxation applies; Marathi still missing


# ── through the summary and the public route ────────────────────────────────

EXAM = "e0000000-0000-0000-0000-00000000e222"
CYCLE_ID = "c0000000-0000-0000-0000-00000000c222"
USER = "00000000-0000-0000-0000-0000000000b2"


def _db(**over):
    db = {
        "exams": [{"id": EXAM, "slug": "synthetic-gd", "name": "Synthetic GD", "is_active": True}],
        "exam_streams": [],
        "exam_cycles": [{"id": CYCLE_ID, "exam_id": EXAM, "cycle_name": "Synthetic GD 2026", "year": 2026,
                         "status": "open", "notification_date": "2025-12-01", "reviewer_status": "verified",
                         "source_url": None}],
        "exam_cycle_stream_eligibility": [
            {**r, "id": f"r{i}", "exam_cycle_id": CYCLE_ID, "stream_id": None, "source_url": None,
             "source_document_id": None, "explainer": "x", "worked_example": None}
            for i, r in enumerate(GD_RULES)],
        "exam_eligibility_rules": [],
        "profiles": [{"id": USER, "date_of_birth": "2005-03-03", "category": "general", "gender": "male",
                      "nationality": "indian", "domicile_state": "Bihar", "pwbd_status": None,
                      "ex_serviceman": False}],
        "aspirant_education": [{"user_id": USER, "level": "10th", "grading_system": "percentage",
                                "percentage": 61, "result_status": "declared",
                                "result_declared_date": "2021-05-01", "is_completed": True}],
        "aspirant_physical": [{"user_id": USER, "height_cm": 165, "chest_cm": 81, "chest_expanded_cm": 87,
                               "weight_kg": 60}],
    }
    db.update(over)
    return db


def test_summary_loads_the_new_profile_fields_and_carries_the_warning():
    invalidate_eligibility_rules_cache()
    out = summarize_user_eligibility(SBStub(_db()), USER)
    invalidate_eligibility_rules_cache()
    item = next(i for i in out["eligible"] + out["conditional"] + out["not_eligible"] + out["unknown"]
                if i.get("exam_id") == EXAM)
    cyc = item["cycle_evaluation"]
    assert cyc["status"] == "eligible"
    assert cyc["warnings"][0]["text"].startswith("Below the published physical standard (min_height_cm 170")


def test_public_route_renders_plain_language():
    invalidate_eligibility_rules_cache()
    out = public_eligibility_rules(SBStub(_db()), "synthetic-gd")
    invalidate_eligibility_rules_cache()
    by_type = {r["rule_type"]: r.get("plain_text") for r in out["cycle_rules"]}
    assert by_type["physical_standard"] == ("Height measured at PST: 170 cm, chest 80 cm (+5 cm expanded) (men); "
                                            "Height measured at PST: 157 cm (women)")
    assert by_type["domicile"].startswith("Vacancies are allotted by state of domicile")
    assert by_type["dob_window"] is None


@pytest.mark.parametrize("rule,text", [
    ({"rule_type": "marital_status", "value_json": {"required": "unmarried", "applies_to_genders": ["male"],
                                                     "until": "training_completion"}},
     "Unmarried men only, until training is completed"),
    ({"rule_type": "subject_requirement", "value_json": {"level": "class_12", "all_of": ["physics", "mathematics"]}},
     "Physics and Mathematics in Class 12"),
    ({"rule_type": "category_scheme", "value_json": {"scheme": "state", "state_code": "MH", "categories": ["open"],
                                                      "non_domicile_category": "open"}},
     "Only Maharashtra-domiciled candidates can claim reserved posts and category age relaxation (Open); "
     "others are treated as Open"),
    ({"rule_type": "domicile", "value_json": {"mode": "required", "states": ["MH"]}},
     "Only Maharashtra-domiciled candidates can apply"),
    ({"rule_type": "language_requirement", "value_json": {"language": "marathi", "mode": "studied_as_subject",
                                                           "level": "class_10"}},
     "Marathi studied as a subject up to at least Class 10"),
    ({"rule_type": "nationality_set", "value_json": {"allowed": ["indian_citizen", "nepal"]}},
     "Open to citizens of India or subjects of Nepal"),
    ({"rule_type": "age_relaxation_policy", "value_json": {"none": True}}, "No age relaxation applies to this stream"),
])
def test_plain_text(rule, text):
    assert schema2.plain_text(rule) == text
