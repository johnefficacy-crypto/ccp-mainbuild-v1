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


def _window(after, before):
    return _rule("dob_window", {"born_on_or_after": after, "born_on_or_before": before})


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

_RBI_RULES = [_as_on("2025-09-01"), _window("1995-09-02", "2004-09-01")]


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


def test_pfrda_obc_unreserved_synthetic():
    cycle_wide = [_as_on("2025-07-31"), _window("1995-08-01", "2004-07-31"),
                  _relax("category", 3, category="obc", requires_reserved_posts=True)]
    research = merge_cycle_rules(cycle_wide, [_reserved(obc=1)])
    it = merge_cycle_rules(cycle_wide, [_reserved(ur=1)])
    profile = {"category": "obc", "date_of_birth": "1993-05-01"}

    assert _judge(research, profile)["status"] == "eligible"
    out = _judge(it, profile)
    assert out["status"] == "not_eligible"
    assert any("OBC" in r and "no posts are reserved" in r for r in out["reasons"])


def _pwbd_obc_rules():
    return [_as_on("2025-09-01"), _window("1995-09-02", "2004-09-01"),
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
    rules = [_as_on("2025-09-01"), _window("1995-09-02", "2004-09-01"),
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
    base = [_as_on("2025-08-01"), _window("1995-08-02", "2004-08-01")]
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
                "value_json": {"born_on_or_after": after, "born_on_or_before": before},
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
            window(_POST_A, "1998-08-02", "2007-08-01"),
            window(_POST_B, "1993-08-02", "2007-08-01"),
        ],
        "profiles": [{"id": "u1", "date_of_birth": "1995-01-01", "category": "general"}],
        "aspirant_education": [],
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
