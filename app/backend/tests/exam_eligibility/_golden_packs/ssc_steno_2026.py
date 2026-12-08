"""Golden profiles: SSC Stenographer Grade 'C' & 'D' 2026 (ELIG-PACK-WAVE, wave 4).

One entry per row of
``workbench/eligibility/packs/national-ssc-stenographer-grade-c-d/2026.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-ssc-stenographer-grade-c-d/2026"
XII = ed("12th", "Class 12", pct=70, declared="2025-05-15")
XII_AWAIT = ed("12th", "Class 12", awaited=True)
XII_LATE = ed("12th", "Class 12", declared="2026-08-02")
XII_ON = ed("12th", "Class 12", declared="2026-08-01")
X = ed("10th", "Class 10", pct=80, declared="2023-05-15")


def p(category, dob, *edu, **kw):
    return person(category, dob, *(edu or (XII,)), **kw)


def pw(code):
    return {"pwbd": True, "reservations": {"pwd_type": code}}


C, D = "grade-c", "grade-d"
MALE, FEMALE = {"gender": "male"}, {"gender": "female"}
GOLDEN = {PACK: {
    1: g(C, "eligible", p("general", "1996-08-02"), cutoff="1996-08-02"),
    2: g(C, "conditional", p("general", "1996-08-01")),
    3: g(C, "eligible", p("general", "2008-08-01")),
    4: g(C, "not_eligible", p("general", "2008-08-02")),
    5: g(D, "eligible", p("general", "1999-08-02"), cutoff="1999-08-02"),
    6: g(D, "conditional", p("general", "1999-08-01")),
    7: g(D, "eligible", p("general", "2008-08-01")),
    8: g(D, "not_eligible", p("general", "2008-08-02")),
    9: g(C, "eligible", p("obc", "1993-08-02"), cutoff="1993-08-02"),
    10: g(C, "conditional", p("obc", "1993-08-01")),
    11: g(D, "eligible", p("sc", "1994-08-02"), cutoff="1994-08-02"),
    12: g(D, "conditional", p("st", "1994-08-01")),
    13: g(C, "conditional", p("ews", "1996-08-01")),
    14: g(C, "eligible", p("general", "1986-08-02", **pw("OL")), cutoff="1986-08-02"),
    15: g(D, "eligible", p("obc", "1986-08-02", **pw("OL")), cutoff="1986-08-02"),
    16: g(D, "eligible", p("sc", "1984-08-02", **pw("OL")), cutoff="1984-08-02"),
    17: g(C, "eligible", p("st", "1981-08-02", **pw("OL")), cutoff="1981-08-02"),
    18: g(C, "eligible", p("general", "1990-01-01", **pw("D"))),
    19: g(D, "conditional", p("general", "1990-01-01", **pw("D"))),
    20: g(D, "eligible", p("general", "1990-01-01", **pw("HH"))),
    21: g(D, "conditional", p("general", "1990-01-01", pwbd=True)),
    22: g(C, "eligible", p("general", "1987-01-01", **pw("B"))),
    23: g(C, "not_eligible", p("general", "1993-01-01", profile=FEMALE)),
    24: g(D, "conditional", p("general", "1993-01-01", profile=FEMALE)),
    25: g(D, "not_eligible", p("general", "1980-01-01", profile=MALE)),
    26: g(C, "not_eligible", p("general", "1980-01-01")),
    27: g(C, "conditional", p("general", "1990-01-01", esm=True)),
    28: g(C, "not_eligible", p("general", "2005-01-01", XII_AWAIT)),
    29: g(C, "not_eligible", p("general", "2005-01-01", XII_LATE)),
    30: g(C, "eligible", p("general", "2005-01-01", XII_ON)),
    31: g(D, "not_eligible", p("general", "2005-01-01", XII_AWAIT)),
    32: g(D, "eligible", p("general", "2005-01-01", XII_ON)),
    33: g(D, "not_eligible", p("general", "2005-01-01", X)),
    34: g(C, "eligible", p("general", "2003-01-01", profile={"nationality": None, "nationality_status": "nepal"})),
    35: g(C, "not_eligible", p("general", "2003-01-01", profile={"nationality": None, "nationality_status": "tibetan_refugee_pre_1962"})),
    36: g(D, "conditional", p("general", "2003-01-01", profile={"nationality": None})),
    37: g(C, "conditional", p("sc", "1990-01-01")),
    38: g(C, "not_eligible", p("sc", "1987-01-01")),
    39: g(D, "conditional", p("sc", "1982-01-01", profile=FEMALE)),
    40: g(D, "not_eligible", p("sc", "1980-01-01", profile=FEMALE)),
}}

# ELIG-AUDIT-1: relaxation stacking pinned at the notice's stated ceilings.
GOLDEN[PACK].update({
    41: g(D, "conditional", p("sc", "1981-08-02", profile=MALE)),
    42: g(D, "not_eligible", p("sc", "1981-08-01", profile=MALE)),
})
