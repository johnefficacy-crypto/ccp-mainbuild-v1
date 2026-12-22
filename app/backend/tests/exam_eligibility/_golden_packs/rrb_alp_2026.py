"""Golden profiles: RRB Assistant Loco Pilot (ALP) 2026 (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/national-rrb-assistant-loco-pilot-alp/2026.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-rrb-assistant-loco-pilot-alp/2026"
X = ed("10th", "Class 10", pct=60, declared="2023-06-30")
X_ON = ed("10th", "Class 10", pct=60, declared="2026-06-14")
X_LATE = ed("10th", "Class 10", pct=60, declared="2026-06-15")
X_AWAIT = ed("10th", "Class 10", pct=60, awaited=True)
ITI = ("ITI Fitter",)


def p(category, dob, *edu, **kw):
    kw.setdefault("certifications", ITI)
    return person(category, dob, *(edu or (X,)), **kw)


def pw(code):
    return {"pwbd": True, "reservations": {"pwd_type": code}}


MALE, FEMALE = {"gender": "male"}, {"gender": "female"}

GOLDEN = {PACK: {
    1: g("alp", "eligible", p("general", "1996-07-02"), cutoff="1996-07-02"),
    2: g("alp", "conditional", p("general", "1996-07-01")),
    3: g("alp", "conditional", p("general", "1986-07-02")),
    4: g("alp", "not_eligible", p("general", "1986-07-01")),
    5: g("alp", "eligible", p("general", "2008-07-01")),
    6: g("alp", "not_eligible", p("general", "2008-07-02")),
    7: g("alp", "eligible", p("ews", "1996-07-02"), cutoff="1996-07-02"),
    8: g("alp", "eligible", p("obc", "1993-07-02"), cutoff="1993-07-02"),
    9: g("alp", "eligible", p("sc", "1991-07-02"), cutoff="1991-07-02"),
    10: g("alp", "eligible", p("st", "1991-07-02"), cutoff="1991-07-02"),
    11: g("alp", "conditional", p("obc", "1993-07-01")),
    12: g("alp", "conditional", p("sc", "1991-07-01")),
    13: g("alp", "conditional", p("sc", "1981-07-02")),
    14: g("alp", "not_eligible", p("sc", "1981-07-01")),
    15: g("alp", "not_eligible", p("general", "1985-07-02", **pw("HH"))),
    16: g("alp", "conditional", p("general", "1987-07-02", esm=True, reservations={"esm_service_years": 15})),
    17: g("alp", "eligible",
        p("general", "2000-01-01", profile={"nationality": None, "nationality_status": "nepal"})),
    18: g("alp", "eligible",
        p("general", "2000-01-01", profile={"nationality": None, "nationality_status": "tibetan_refugee_pre_1962"})),
    19: g("alp", "eligible", p("general", "2000-01-01", X_ON)),
    20: g("alp", "not_eligible", p("general", "2000-01-01", X_LATE)),
    21: g("alp", "not_eligible", p("general", "2000-01-01", X_AWAIT)),
    22: g("alp", "not_eligible", p("general", "2002-01-01", X, certifications=())),
    23: g("alp", "not_eligible", p("general", "2002-01-01", X, certifications=("ITI Carpenter",))),
    24: g("alp", "not_eligible", p("general", "2002-01-01", X, certifications=("Fitter short course",))),
    25: g("alp", "eligible", p("general", "2002-01-01", X, certifications=("Act Apprenticeship Electrician",))),
    26: g("alp", "eligible", p("general", "2002-01-01", X, certifications=("ITI Mechanic Diesel",))),
    27: g("alp", "eligible",
        p("general", "2002-01-01", ed("diploma", "Diploma in Mechanical Engineering", "Mechanical", declared="2024-06-30", duration=3), certifications=())),
    28: g("alp", "not_eligible",
        p("general", "2002-01-01", ed("diploma", "Diploma in Mechanical Engineering", "Mechanical", declared="2024-06-30", duration=2), certifications=())),
    29: g("alp", "conditional",
        p("general", "2002-01-01", ed("diploma", "Diploma in Electrical Engineering", "Electrical", declared="2024-06-30"), certifications=())),
    30: g("alp", "not_eligible",
        p("general", "2002-01-01", ed("diploma", "Diploma in Civil Engineering", "Civil", declared="2024-06-30", duration=3), certifications=())),
    31: g("alp", "eligible",
        p("general", "2002-01-01", ed("graduation", "B.Tech", "Electrical Engineering", declared="2024-06-30"), certifications=())),
    32: g("alp", "not_eligible",
        p("general", "2002-01-01", ed("graduation", "B.Sc.", "Electronics", declared="2024-06-30"), certifications=())),
}}
