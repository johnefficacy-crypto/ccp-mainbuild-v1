"""Golden profiles: RRB Group D (Level 1) 2025 (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/national-rrb-group-d-level-1/2025.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-rrb-group-d-level-1/2025"
X = ed("10th", "Class 10", pct=60, declared="2023-06-30")
X_ON = ed("10th", "Class 10", pct=60, declared="2026-03-02")
X_LATE = ed("10th", "Class 10", pct=60, declared="2026-03-03")
X_AWAIT = ed("10th", "Class 10", pct=60, awaited=True)


def p(category, dob, *edu, **kw):
    return person(category, dob, *(edu or (X,)), **kw)


def pw(code):
    return {"pwbd": True, "reservations": {"pwd_type": code}}


MALE, FEMALE = {"gender": "male"}, {"gender": "female"}

GOLDEN = {PACK: {
    1: g("tl-ac", "eligible", p("general", "1993-01-02"), cutoff="1993-01-02"),
    2: g("tl-ac", "conditional", p("general", "1993-01-01")),
    3: g("tl-ac", "conditional", p("general", "1986-01-02")),
    4: g("tl-ac", "not_eligible", p("general", "1986-01-01")),
    5: g("tl-ac", "eligible", p("general", "2008-01-01")),
    6: g("tl-ac", "not_eligible", p("general", "2008-01-02")),
    7: g("tl-ac", "eligible", p("ews", "1993-01-02"), cutoff="1993-01-02"),
    8: g("tl-ac", "eligible", p("obc", "1990-01-02"), cutoff="1990-01-02"),
    9: g("tl-ac", "eligible", p("sc", "1988-01-02"), cutoff="1988-01-02"),
    10: g("tl-ac", "eligible", p("st", "1988-01-02"), cutoff="1988-01-02"),
    11: g("tl-ac", "conditional", p("obc", "1990-01-01")),
    12: g("tl-ac", "conditional", p("sc", "1988-01-01")),
    13: g("tl-ac", "conditional", p("sc", "1981-01-02")),
    14: g("tl-ac", "not_eligible", p("sc", "1981-01-01")),
    15: g("tl-ac", "eligible", p("general", "1983-01-02", **pw("HH")), cutoff="1983-01-02"),
    16: g("tl-ac", "eligible", p("obc", "1980-01-02", **pw("HH")), cutoff="1980-01-02"),
    17: g("tl-ac", "eligible", p("sc", "1978-01-02", **pw("HH")), cutoff="1978-01-02"),
    18: g("tl-ac", "conditional", p("general", "1983-01-01", **pw("HH"))),
    19: g("tl-ac", "not_eligible", p("general", "1983-01-02", **pw("B"))),
    20: g("pointsman", "not_eligible", p("general", "1983-01-02", **pw("HH"))),
    21: g("tl-ac", "conditional", p("general", "1984-01-02", esm=True, reservations={"esm_service_years": 15})),
    22: g("tl-ac", "eligible",
        p("general", "2000-01-01", profile={"nationality": None, "nationality_status": "nepal"})),
    23: g("tl-ac", "eligible",
        p("general", "2000-01-01", profile={"nationality": None, "nationality_status": "tibetan_refugee_pre_1962"})),
    24: g("tl-ac", "eligible", p("general", "2000-01-01", X_ON)),
    25: g("tl-ac", "not_eligible", p("general", "2000-01-01", X_LATE)),
    26: g("tl-ac", "not_eligible", p("general", "2000-01-01", X_AWAIT)),
    27: g("trackmaintainer", "eligible", p("general", "1983-01-02", **pw("OL"))),
    28: g("trackmaintainer", "not_eligible", p("general", "1983-01-02", **pw("HH"))),
    29: g("trd", "not_eligible", p("general", "1983-01-02", **pw("LV"))),
    30: g("snt", "eligible", p("general", "1983-01-02", **pw("LV"))),
    31: g("bridge", "eligible", p("sc", "1988-01-02")),
    32: g("cw", "eligible", p("general", "2000-01-01", ed("8th", "Class 8"), certifications=("ITI Welder",))),
    33: g("cw", "conditional", p("general", "2000-01-01", ed("8th", "Class 8"))),
    34: g("pway", "eligible", p("general", "2000-01-01", ed("graduation", "B.Tech", "Civil"))),
}}
