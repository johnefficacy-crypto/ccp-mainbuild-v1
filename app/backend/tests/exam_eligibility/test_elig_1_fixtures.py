"""ELIG-1 §5 fixture catalogue — evaluator semantics.

One test per fixture in docs/architecture/eligibility-notification-semantics.md
§5, named after it and using exactly its values. The marks / CGPA fixtures
(marks_truncation … self_reported_flag) live in the shared
``tests/fixtures/marks_cases.json`` and run in ``tests/eligibility/test_marks.py``.
Fixtures are test data only; nothing here is seeded into a database.
"""
from __future__ import annotations

from app.exam_eligibility.cycle_semantics import evaluate_cycle_stream, merge_cycle_rules
from app.exam_eligibility.evaluator import (
    evaluate_exam_for_user,
    invalidate_eligibility_rules_cache,
    summarize_user_eligibility,
)
from tests.persona_questions._stub import SBStub

_CYCLE = {"notification_date": "2025-08-01", "status": "open", "reviewer_status": "verified"}


def _rule(rule_type, value_json=None, *, scope="all", value_num=None, value_text=None):
    return {
        "scope": scope,
        "rule_type": rule_type,
        "value_num": value_num,
        "value_text": value_text,
        "value_json": value_json,
        "cutoff_date_basis": None,
        "cutoff_date": None,
        "is_knockout": True,
        "reviewer_status": "verified",
    }


def _window(after, before, age_as_on):
    return _rule("dob_window", {"born_on_or_after": after, "born_on_or_before": before,
                                "age_as_on": age_as_on})


def _as_on(d):
    return _rule("qualification_as_on", {"date": d})


def _relax(kind, years, *, category=None, requires_reserved_posts=False,
           cumulative_with_category=False, max_years=None, ceiling_age=None,
           experience_types=None, qualification=None, label=None, method="standard"):
    return _rule("age_relaxation", {
        "kind": kind, "years": years, "category": category,
        "requires_reserved_posts": requires_reserved_posts,
        "cumulative_with_category": cumulative_with_category,
        "max_years": max_years, "ceiling_age": ceiling_age,
        "experience_types": experience_types, "qualification": qualification,
        "label": label, "method": method,
    })


def _reserved(**counts):
    base = {"ur": 0, "ews": 0, "obc": 0, "sc": 0, "st": 0, "pwbd": 0}
    base.update(counts)
    return _rule("reserved_posts", base)


def _judge(rules, profile):
    return evaluate_cycle_stream(rules, profile, cycle=_CYCLE)


def _graduate(**extra):
    return {"level": "graduation", "grading_system": "percentage", "percentage": 70,
            "disciplines": [], "result_declared_date": "2018-06-01", **extra}


# ── age ─────────────────────────────────────────────────────────────────────

_RBI_RULES = [_as_on("2025-09-01"), _window("1995-09-02", "2004-09-01", "2025-09-01")]


def test_rbi_age_boundary():
    general = {"category": "general"}
    assert _judge(_RBI_RULES, {**general, "date_of_birth": "1995-09-01"})["status"] == "not_eligible"
    assert _judge(_RBI_RULES, {**general, "date_of_birth": "1995-09-02"})["status"] == "eligible"


def test_rbi_experience_relaxation():
    rules = _RBI_RULES + [_relax("experience", 1, max_years=3, ceiling_age=33,
                                 experience_types=["lending_credit"])]
    five_years = [{"experience_type": "lending_credit", "role_level": "officer",
                   "organisation_kind": "scb", "employment_basis": "permanent",
                   "start_date": "2020-08-01", "end_date": None}]
    ok = _judge(rules, {"category": "general", "date_of_birth": "1992-10-01",
                        "experience_records": five_years})
    assert ok["status"] == "eligible"
    assert any("capped at 3" in e for e in ok["explanations"])
    over = _judge(rules, {"category": "general", "date_of_birth": "1991-06-01",
                          "experience_records": five_years})
    assert over["status"] == "not_eligible"
    assert any("33" in e for e in over["explanations"])
    # Explanations name the age cut-off date.
    assert any("age counted as on 01 Sep 2025" in e for e in ok["explanations"])
    assert any("must not have attained 33, with age counted as on 01 Sep 2025" in e
               for e in ok["explanations"])


def test_age_ceiling_is_unknown_without_age_as_on_and_never_uses_qualification_as_on():
    """A dob_window without age_as_on cannot pass validation; if one is ever
    read, the ceiling is 'unknown' rather than measured on another date."""
    window = _rule("dob_window", {"born_on_or_after": "1995-09-02", "born_on_or_before": "2004-09-01"})
    rules = [_as_on("2025-09-01"), window,
             _relax("qualification", 5, ceiling_age=33, qualification="phd")]
    profile = {"category": "general", "date_of_birth": "1992-10-01",
               "education_records": [{"level": "phd", "disciplines": []}]}
    out = _judge(rules, profile)
    assert out["status"] == "unknown"
    assert any("age cut-off date isn't published" in r for r in out["reasons"])
    assert not any("01 Sep 2025" in e for e in out["explanations"])


# sidbi_split_cutoffs_synthetic: age is reckoned on 21 Nov 2026, qualification on
# 11 Dec 2026 (§4, SIDBI). Window and relaxation values are synthetic.
_SIDBI_SPLIT = [
    _window("1996-11-22", "2005-11-21", "2026-11-21"),
    _as_on("2026-12-11"),
    _relax("qualification", 5, ceiling_age=33, qualification="phd"),
]


def test_sidbi_split_cutoffs_synthetic():
    def profile(dob):
        return {"category": "general", "date_of_birth": dob, "education_records": [
            _graduate(),
            {"level": "phd", "grading_system": None, "disciplines": [],
             "result_declared_date": "2024-06-01"}]}

    def judge(p):
        return evaluate_cycle_stream(
            _SIDBI_SPLIT, p, cycle=_CYCLE,
            baseline_rules=[_rule("education_min_level", value_text="graduation")])

    # Ceiling 33 on the AGE cut-off: born 22 Nov 1993 is 32 on 21 Nov 2026.
    ok = judge(profile("1993-11-22"))
    assert ok["status"] == "eligible"
    assert any("must not have attained 33, with age counted as on 21 Nov 2026" in e
               for e in ok["explanations"])
    # Born a day earlier has attained 33 on 21 Nov 2026.
    assert judge(profile("1993-11-21"))["status"] == "not_eligible"
    # Measured on the qualification cut-off (11 Dec 2026) the ceiling would sit
    # at 12 Dec 1993 and wrongly refuse 22 Nov 1993.
    assert not any("11 Dec 2026" in e for e in ok["explanations"])


def test_sidbi_split_cutoffs_synthetic_result_declared_uses_qualification_as_on():
    def judge(declared):
        one_degree = {"category": "general", "date_of_birth": "2000-01-01", "education_records": [
            {"level": "12th", "grading_system": "percentage", "percentage": 80, "disciplines": [],
             "result_declared_date": "2018-06-01"},
            _graduate(result_declared_date=declared)]}
        return evaluate_cycle_stream(
            _SIDBI_SPLIT, one_degree, cycle=_CYCLE,
            baseline_rules=[_rule("education_min_level", value_text="graduation")])

    # Declared after the age cut-off (21 Nov) but before the qualification
    # cut-off (11 Dec): it counts.
    assert judge("2026-12-10")["status"] == "eligible"
    late = judge("2026-12-12")
    assert late["status"] == "not_eligible"
    assert late["reasons"] == [_LATE_REASON]


_LATE_REASON = ("Your result was declared on 12 Dec 2026, after the 11 Dec 2026 "
                "qualification cut-off.")
_GRADUATION_REQUIRED = [_rule("education_min_level", value_text="graduation")]


def _judge_records(records, rules=None):
    profile = {"category": "general", "date_of_birth": "2000-01-01", "education_records": records}
    return evaluate_cycle_stream(rules or _SIDBI_SPLIT, profile, cycle=_CYCLE,
                                 baseline_rules=_GRADUATION_REQUIRED)


def test_late_only_record_is_not_eligible_not_missing():
    """The only record that would satisfy the rule was declared after the
    qualification cut-off: not_eligible, not 'conditional' / education missing."""
    out = _judge_records([_graduate(result_declared_date="2026-12-12")])
    assert out["status"] == "not_eligible"
    assert out["reasons"] == [_LATE_REASON]
    assert out["missing_fields"] == []
    # On the cut-off itself it counts.
    assert _judge_records([_graduate(result_declared_date="2026-12-11")])["status"] == "eligible"


def test_declared_record_without_a_date_is_unknown_and_asks_for_it():
    out = _judge_records([_graduate(result_declared_date=None)])
    assert out["status"] == "unknown"
    assert out["missing_fields"] == ["result_declared_date"]
    assert any("Add the date your result was declared" in r and "11 Dec 2026" in r
               for r in out["reasons"])
    # An undated record that could satisfy the rule wins over a late one: it
    # may have been in time.
    both = _judge_records([_graduate(result_declared_date=None),
                           _graduate(result_declared_date="2026-12-12")])
    assert both["status"] == "unknown"


def test_late_record_does_not_override_a_timely_record_still_missing_data():
    """An in-time record that only lacks a detail keeps 'conditional'; a late
    record is not allowed to turn that into not_eligible."""
    rules = _GRADUATION_REQUIRED + [_rule("min_percentage", value_num=60)]
    profile = {"category": "general", "date_of_birth": "2000-01-01", "education_records": [
        {"level": "graduation", "grading_system": None, "disciplines": [],
         "result_declared_date": "2020-06-01"},
        {"level": "post_graduation", "grading_system": "percentage", "percentage": 70,
         "disciplines": [], "result_declared_date": "2026-12-12"}]}
    out = evaluate_cycle_stream(_SIDBI_SPLIT, profile, cycle=_CYCLE, baseline_rules=rules)
    assert out["status"] == "conditional"


def test_no_qualification_cutoff_means_no_date_is_needed():
    rules = [_window("1996-11-22", "2005-11-21", "2026-11-21")]
    out = _judge_records([_graduate(result_declared_date=None)], rules)
    assert out["status"] == "eligible"


def test_pfrda_obc_unreserved_synthetic():
    cycle_wide = [_as_on("2025-07-31"), _window("1995-08-01", "2004-07-31", "2025-07-31"),
                  _relax("category", 3, category="obc", requires_reserved_posts=True)]
    research = merge_cycle_rules(cycle_wide, [_reserved(obc=1)])
    it = merge_cycle_rules(cycle_wide, [_reserved(ur=1)])
    profile = {"category": "obc", "date_of_birth": "1993-05-01"}

    assert _judge(research, profile)["status"] == "eligible"
    out = _judge(it, profile)
    assert out["status"] == "not_eligible"
    assert any("OBC" in r and "no posts are reserved" in r for r in out["reasons"])


def _pwbd_obc_rules():
    return [_as_on("2025-09-01"), _window("1995-09-02", "2004-09-01", "2025-09-01"),
            _relax("category", 3, category="obc"),
            _relax("pwbd", 13, category="obc")]


def test_pwbd_obc_total():
    profile = {"category": "obc", "pwbd_status": "locomotor"}
    # 13 years (total), not 3 + 13 = 16: lower bound 1982-09-02.
    assert _judge(_pwbd_obc_rules(), {**profile, "date_of_birth": "1982-09-02"})["status"] == "eligible"
    out = _judge(_pwbd_obc_rules(), {**profile, "date_of_birth": "1982-09-01"})
    assert out["status"] == "not_eligible"
    assert any("13 years" in r for r in out["reasons"])


def test_sc_esm_cumulative():
    rules = [_as_on("2025-09-01"), _window("1995-09-02", "2004-09-01", "2025-09-01"),
             _relax("category", 5, category="sc"),
             _relax("ex_serviceman", 5, cumulative_with_category=True)]
    profile = {"category": "sc", "ex_serviceman": True}
    # 5 + 5 = 10 years: lower bound 1985-09-02.
    ok = _judge(rules, {**profile, "date_of_birth": "1985-09-02"})
    assert ok["status"] == "eligible"
    assert any("With 10 years of relaxation" in e for e in ok["explanations"])
    assert _judge(rules, {**profile, "date_of_birth": "1985-09-01"})["status"] == "not_eligible"


# ── result awaited ──────────────────────────────────────────────────────────

_PG_REQUIRED = [_rule("education_min_level", value_text="post_graduation")]


def test_sebi_result_awaited():
    rules = [_rule("result_awaited_policy", {"allowed": True, "proof_by": "before_phase_3"})]
    profile = {"all_education_records": [
        _graduate(),
        {"level": "post_graduation", "grading_system": None, "disciplines": [], "awaited": True},
    ]}
    out = evaluate_cycle_stream(rules, profile, cycle=_CYCLE, baseline_rules=_PG_REQUIRED)
    assert out["status"] == "conditional"
    assert any("before Phase III" in r for r in out["reasons"])


def test_rbi_result_awaited():
    rules = [_rule("result_awaited_policy", {"allowed": False}), _as_on("2025-09-01")]
    profile = {"all_education_records": [
        {"level": "12th", "grading_system": "percentage", "percentage": 80, "disciplines": []},
        {"level": "graduation", "grading_system": None, "disciplines": [], "awaited": True},
    ]}
    out = evaluate_cycle_stream(
        rules, profile, cycle=_CYCLE,
        baseline_rules=[_rule("education_min_level", value_text="graduation")])
    assert out["status"] == "not_eligible"
    assert any("01 Sep 2025" in r for r in out["reasons"])


# ── experience ──────────────────────────────────────────────────────────────

def _sidbi_requirement(**extra):
    return _rule("experience_requirement", {
        "kind": "knockout", "min_years": 2, "experience_types": ["lending_credit"],
        "role_levels": ["officer"], "reckoned_on": "2025-08-01", **extra})


def test_sidbi_ca_waiver():
    rules = [_sidbi_requirement(waived_by=[{"rule_type": "certification", "value_text": "ca"}])]
    out = _judge(rules, {"certifications": ["CA"], "experience_records": []})
    assert out["status"] == "eligible"
    assert any("waived" in e for e in out["explanations"])


def test_sidbi_retail_lending_excluded():
    rules = [_sidbi_requirement(experience_types=["lending_credit", "retail_lending_only"],
                                excluded_types=["retail_lending_only"])]
    records = [{"experience_type": "retail_lending_only", "role_level": "officer",
                "organisation_kind": "scb", "employment_basis": "permanent",
                "start_date": "2022-07-01", "end_date": None}]
    out = _judge(rules, {"experience_records": records})
    assert out["status"] == "not_eligible"
    assert any("retail lending only" in r for r in out["reasons"])


def test_sebi_desirable_experience():
    desirable = _rule("experience_requirement", {
        "kind": "desirable", "min_years": 2, "experience_types": ["advocate_practice"],
        "reckoned_on": "2025-08-01"})
    records = [{"experience_type": "advocate_practice", "role_level": "other",
                "organisation_kind": "court_tribunal", "employment_basis": "self_employed",
                "start_date": "2023-07-01", "end_date": None}]
    profile = {"category": "general", "date_of_birth": "2000-01-01", "experience_records": records}
    base = [_as_on("2025-08-01"), _window("1995-08-02", "2004-08-01", "2025-08-01")]
    without = _judge(base, profile)
    with_desirable = _judge(base + [desirable], profile)
    assert with_desirable["status"] == without["status"] == "eligible"
    assert with_desirable["advantages"] and "desirable" in with_desirable["advantages"][0]


# ── baseline ────────────────────────────────────────────────────────────────

_UPSC_ATTEMPTS = [
    _rule("attempts_max", scope="general", value_num=6),
    _rule("attempts_max", scope="ews", value_num=6),
    _rule("attempts_max", scope="obc", value_num=9),
    _rule("attempts_max", scope="sc", value_text="unlimited"),
    _rule("attempts_max", scope="st", value_text="unlimited"),
    _rule("attempts_max", scope="pwd", value_num=9),
]


def test_upsc_attempts_lenient():
    assert evaluate_exam_for_user(_UPSC_ATTEMPTS, {"category": "sc", "attempts_used": 12})[
        "status"] == "eligible"
    assert evaluate_exam_for_user(
        _UPSC_ATTEMPTS, {"category": "general", "pwbd_status": "locomotor", "attempts_used": 7}
    )["status"] == "eligible"
    assert evaluate_exam_for_user(_UPSC_ATTEMPTS, {"category": "general", "attempts_used": 6})[
        "status"] == "not_eligible"


def test_standalone_pct_highest_record():
    rules = [_rule("min_percentage", value_num=60)]
    profile = {"education_records": [
        {"level": "12th", "grading_system": "percentage", "percentage": 80},
        {"level": "graduation", "grading_system": "percentage", "percentage": 55},
    ]}
    out = evaluate_exam_for_user(rules, profile)
    assert out["status"] == "not_eligible"


# ── summary: posts ──────────────────────────────────────────────────────────

_EXAM, _CYC = "e-ssc", "c-ssc"
_POST_A, _POST_B = "s-post-a", "s-post-b"


def _ssc_world():
    def window(stream_id, after, before):
        return {"exam_cycle_id": _CYC, "stream_id": stream_id, "scope": "all",
                "rule_type": "dob_window", "value_num": None, "value_text": None,
                "value_json": {"born_on_or_after": after, "born_on_or_before": before,
                               "age_as_on": "2025-08-01"},
                "cutoff_date_basis": None, "cutoff_date": None, "is_knockout": True,
                "reviewer_status": "verified", "source_url": None, "verified_at": None}

    return {
        "exams": [{"id": _EXAM, "slug": "ssc-cgl", "name": "SSC CGL", "is_active": True,
                   "exam_family_id": None}],
        "exam_streams": [
            {"id": _POST_A, "exam_id": _EXAM, "stream_key": "post_a", "name": "Post A",
             "is_active": True, "metadata": {"unit": "post"}},
            {"id": _POST_B, "exam_id": _EXAM, "stream_key": "post_b", "name": "Post B",
             "is_active": True, "metadata": {"unit": "post"}},
        ],
        "exam_cycles": [{"id": _CYC, "exam_id": _EXAM, "cycle_name": "2025", "year": 2025,
                         "notification_date": "2025-06-01", "source_url": None,
                         "reviewed_at": None, "reviewer_status": "verified", "status": "open"}],
        "exam_eligibility_rules": [],
        "exam_cycle_stream_eligibility": [
            {"exam_cycle_id": _CYC, "stream_id": None, "scope": "all",
             "rule_type": "qualification_as_on", "value_num": None, "value_text": None,
             "value_json": {"date": "2025-08-01"}, "cutoff_date_basis": None,
             "cutoff_date": None, "is_knockout": True, "reviewer_status": "verified",
             "source_url": None, "verified_at": None},
            # Cycle-wide qualification, as in the SSC CGL notification: every post
            # inherits it through the stream_id NULL fallback (ELIG-FIX-2).
            {"exam_cycle_id": _CYC, "stream_id": None, "scope": "all",
             "rule_type": "education_min_level", "value_num": None, "value_text": "graduation",
             "value_json": None, "cutoff_date_basis": None, "cutoff_date": None,
             "is_knockout": True, "reviewer_status": "verified", "source_url": None,
             "verified_at": None},
            window(_POST_A, "1998-08-02", "2007-08-01"),
            window(_POST_B, "1993-08-02", "2007-08-01"),
        ],
        "profiles": [{"id": "u1", "date_of_birth": "1995-01-01", "category": "general"}],
        "aspirant_education": [{"user_id": "u1", "level": "graduation", "degree": "B.A.",
                                "result_status": "declared", "result_declared_date": "2017-06-30",
                                "is_completed": True}],
    }


def test_ssc_two_posts_synthetic():
    invalidate_eligibility_rules_cache()
    out = summarize_user_eligibility(SBStub(_ssc_world()), "u1")
    invalidate_eligibility_rules_cache()

    assert out["coverage"] == {"verified_exam_count": 1}
    items = [i for bucket in ("eligible", "conditional", "not_eligible", "unknown")
             for i in out[bucket] if i["slug"] == "ssc-cgl"]
    assert len(items) == 1
    item = items[0]
    assert item["stream_unit"] == "post"
    assert (item["eligible_stream_count"], item["total_stream_count"]) == (1, 2)
    by_key = {s["stream_key"]: s for s in item["cycle"]["cycles"][0]["streams"]}
    assert by_key["post_a"]["status"] == "not_eligible"
    assert by_key["post_b"]["status"] == "eligible"
    for st in by_key.values():
        assert {"status", "reasons", "missing_fields", "explanations", "advantages"} <= set(st)


def test_post_without_any_qualification_rule_is_unknown_not_eligible():
    """ELIG-FIX-2: with the cycle-wide qualification rule removed, neither post
    has an education rule after the fallback. Post B (DOB inside its window)
    is ``unknown`` with the not-checked reason, never eligible; Post A's known
    age failure stands."""
    world = _ssc_world()
    world["exam_cycle_stream_eligibility"] = [
        r for r in world["exam_cycle_stream_eligibility"] if r["rule_type"] != "education_min_level"]
    invalidate_eligibility_rules_cache()
    out = summarize_user_eligibility(SBStub(world), "u1")
    invalidate_eligibility_rules_cache()
    item = next(i for b in ("eligible", "conditional", "not_eligible", "unknown")
                for i in out[b] if i["slug"] == "ssc-cgl")
    by_key = {s["stream_key"]: s for s in item["cycle"]["cycles"][0]["streams"]}
    assert by_key["post_a"]["status"] == "not_eligible"
    assert by_key["post_b"]["status"] == "unknown"
    assert by_key["post_b"]["reasons"] == [
        "This post's qualification isn't checked by Career Copilot yet — see the notification."]
    assert item["eligible_stream_count"] == 0


# ── stream-less exams: exam-level cycle evaluation ──────────────────────────

_UPSC, _UPSC_CYC = "e-upsc", "c-upsc"


def _wide(cycle_id, rule_type, value_json):
    return {"exam_cycle_id": cycle_id, "stream_id": None, "scope": "all",
            "rule_type": rule_type, "value_num": None, "value_text": None,
            "value_json": value_json, "cutoff_date_basis": None, "cutoff_date": None,
            "is_knockout": True, "reviewer_status": "verified",
            "source_url": None, "verified_at": None}


def _upsc_world(dob):
    """UPSC CSE 2026 (§4): born 02 Aug 1994 – 01 Aug 2005, cut-off 01 Aug 2026;
    OBC +3. Stream-less: zero exam_streams rows."""
    return {
        "exams": [{"id": _UPSC, "slug": "upsc-cse", "name": "UPSC CSE", "is_active": True,
                   "exam_family_id": None}],
        "exam_streams": [],
        "exam_cycles": [{"id": _UPSC_CYC, "exam_id": _UPSC, "cycle_name": "CSE 2026",
                         "year": 2026, "notification_date": "2026-02-04", "source_url": None,
                         "reviewed_at": None, "reviewer_status": "verified", "status": "open"}],
        "exam_eligibility_rules": [],
        "exam_cycle_stream_eligibility": [
            _wide(_UPSC_CYC, "qualification_as_on", {"date": "2026-08-01"}),
            _wide(_UPSC_CYC, "dob_window",
                  {"born_on_or_after": "1994-08-02", "born_on_or_before": "2005-08-01",
                   "age_as_on": "2026-08-01"}),
            _wide(_UPSC_CYC, "age_relaxation", {
                "kind": "category", "years": 3, "category": "obc",
                "requires_reserved_posts": False, "cumulative_with_category": False,
                "max_years": None, "ceiling_age": None, "experience_types": None,
                "qualification": None, "label": None, "method": "standard"}),
        ],
        "profiles": [{"id": "u1", "date_of_birth": dob, "category": "obc"}],
        "aspirant_education": [],
    }


def _item(out, slug):
    found = [(bucket, i) for bucket in ("eligible", "conditional", "not_eligible", "unknown")
             for i in out[bucket] if i["slug"] == slug]
    assert len(found) == 1, found
    return found[0]


def _summary(world):
    invalidate_eligibility_rules_cache()
    try:
        return summarize_user_eligibility(SBStub(world), "u1")
    finally:
        invalidate_eligibility_rules_cache()


def test_upsc_cse_streamless_obc_relaxation():
    # OBC +3 moves the earliest DOB from 02 Aug 1994 to 02 Aug 1991: born
    # 02 Aug 1991 is 34 on 01 Aug 2026 (inside 35); born 01 Aug 1991 has
    # attained 35 on the cut-off and is outside, as 1995-09-01 is in
    # rbi_age_boundary.
    bucket, item = _item(_summary(_upsc_world("1991-08-02")), "upsc-cse")
    ev = item["cycle_evaluation"]
    assert ev is not None and ev["status"] == "eligible" and bucket == "eligible"
    assert set(ev) == {"status", "reasons", "missing_fields", "explanations", "advantages",
                       "basis", "basis_cycle", "eligible_until", "eligible_from"}
    assert any("OBC age relaxation of 3 years" in e for e in ev["explanations"])
    assert item["cycle"] is None and item["streams"] == []
    assert (item["stream_unit"], item["eligible_stream_count"], item["total_stream_count"]) == (
        "stream", 0, 0)

    for dob in ("1991-08-01", "1991-07-31"):
        bucket, item = _item(_summary(_upsc_world(dob)), "upsc-cse")
        assert item["cycle_evaluation"]["status"] == "not_eligible", dob
        assert bucket == "not_eligible"
        assert any("born on or after 02 Aug 1991" in r for r in item["reasons"])


def test_upsc_cse_streamless_unverified_cycle_gives_no_evaluation():
    world = _upsc_world("1991-08-02")
    world["exam_cycles"][0]["reviewer_status"] = "draft"
    out = _summary(world)
    assert all(i["slug"] != "upsc-cse" for b in ("eligible", "conditional", "not_eligible",
                                                  "unknown") for i in out[b])
    assert out["coverage"] == {"verified_exam_count": 0}


def test_streamed_and_streamless_exams_resolve_in_one_summary_without_extra_reads():
    world = _ssc_world()
    upsc = _upsc_world("1995-01-01")
    for table in ("exams", "exam_cycles", "exam_cycle_stream_eligibility"):
        world[table] = world[table] + upsc[table]

    reads: list[str] = []
    sb = SBStub(world)
    real = sb.table

    def counted(name):
        reads.append(name)
        return real(name)

    sb.table = counted  # type: ignore[assignment]
    invalidate_eligibility_rules_cache()
    out = summarize_user_eligibility(sb, "u1")
    invalidate_eligibility_rules_cache()

    _, ssc = _item(out, "ssc-cgl")
    assert (ssc["eligible_stream_count"], ssc["total_stream_count"]) == (1, 2)
    assert ssc["cycle_evaluation"] is None
    _, upsc_item = _item(out, "upsc-cse")
    assert upsc_item["cycle_evaluation"]["status"] == "eligible"
    assert out["coverage"] == {"verified_exam_count": 2}

    # One cycle-rule read carries both exams' rules and their cycles; the
    # cycle trust gate is embedded. exam_cycles is read once, concurrently,
    # only to spot a newer notification with no verified rules (ELIG-UI-2).
    assert reads.count("exam_cycle_stream_eligibility") == 1
    assert reads.count("exam_cycles") == 1
    # ``exams`` (the shared active-exams lookup, TTL-cached across tests, plus
    # the rules loader's family lookup) predates ELIG-1; every other table is
    # read exactly once.
    others = [r for r in reads if r != "exams"]
    assert sorted(others) == sorted([
        "exam_eligibility_rules", "exam_streams", "exam_cycle_stream_eligibility", "exam_cycles",
        "profiles", "aspirant_education", "aspirant_experience", "aspirant_certifications",
        # ELIG-SCHEMA-2: one query per profile table the new rule types read.
        "aspirant_reservations", "aspirant_location", "aspirant_physical", "aspirant_languages",
    ])
