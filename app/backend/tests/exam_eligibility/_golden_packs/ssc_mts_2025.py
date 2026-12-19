"""Golden profiles: SSC MTS (Non-Technical) and Havaldar (CBIC & CBN) 2025 (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/national-ssc-multi-tasking-staff-mts-havaldar/2025.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-ssc-multi-tasking-staff-mts-havaldar/2025"
X = ed("10th", "Class 10", pct=70, declared="2023-05-15")
X_AWAIT = ed("10th", "Class 10", awaited=True)
X_LATE = ed("10th", "Class 10", declared="2025-08-02")
X_ON = ed("10th", "Class 10", declared="2025-08-01")


def p(category, dob, *edu, **kw):
    return person(category, dob, *(edu or (X,)), **kw)


def pw(code):
    return {"pwbd": True, "reservations": {"pwd_type": code}}


M25, M27, H = "mts-18-25", "mts-18-27", "havaldar"
MALE, FEMALE = {"gender": "male"}, {"gender": "female"}
GOLDEN = {PACK: {
    1: g(M25, "eligible", p("general", "2000-08-02"), cutoff="2000-08-02"),
    2: g(M25, "conditional", p("general", "2000-08-01")),
    3: g(M25, "eligible", p("general", "2007-08-01")),
    4: g(M25, "not_eligible", p("general", "2007-08-02")),
    5: g(M25, "eligible", p("obc", "1997-08-02"), cutoff="1997-08-02"),
    6: g(M25, "conditional", p("obc", "1997-08-01")),
    7: g(M25, "eligible", p("sc", "1995-08-02"), cutoff="1995-08-02"),
    8: g(M25, "conditional", p("st", "1995-08-01")),
    9: g(M25, "conditional", p("ews", "2000-08-01")),
    10: g(M25, "eligible", p("general", "1990-08-02", **pw("OL")), cutoff="1990-08-02"),
    11: g(M25, "eligible", p("obc", "1987-08-02", **pw("OL")), cutoff="1987-08-02"),
    12: g(M25, "eligible", p("sc", "1985-08-02", **pw("B")), cutoff="1985-08-02"),
    13: g(M25, "conditional", p("general", "1995-01-01", esm=True)),
    14: g(M25, "not_eligible", p("general", "2005-01-01", X_AWAIT)),
    15: g(M25, "not_eligible", p("general", "2005-01-01", X_LATE)),
    16: g(M25, "eligible", p("general", "2005-01-01", X_ON)),
    17: g(M25, "eligible", p("general", "2003-01-01", profile={"nationality": None, "nationality_status": "bhutan"})),
    18: g(M25, "not_eligible", p("general", "2003-01-01", profile={"nationality": None, "nationality_status": "tibetan_refugee_pre_1962"})),
    19: g(M25, "conditional", p("general", "2003-01-01", profile={"nationality": None})),
    20: g(M27, "eligible", p("general", "1998-08-02"), cutoff="1998-08-02"),
    21: g(M27, "conditional", p("general", "1998-08-01")),
    22: g(M27, "eligible", p("obc", "1995-08-02"), cutoff="1995-08-02"),
    23: g(M27, "eligible", p("sc", "1993-08-02"), cutoff="1993-08-02"),
    24: g(H, "eligible", p("general", "1998-08-02", profile=MALE), cutoff="1998-08-02"),
    25: g(H, "conditional", p("general", "1998-08-01", profile=MALE)),
    26: g(H, "eligible", p("st", "1993-08-02", profile=MALE), cutoff="1993-08-02"),
    27: g(H, "eligible", p("general", "1988-08-02", **pw("OL")), cutoff="1988-08-02"),
    28: g(H, "eligible", p("general", "1988-08-02", **pw("HH")), cutoff="1988-08-02"),
    29: g(H, "conditional", p("general", "1988-08-02", **pw("B"))),
    30: g(H, "conditional", p("general", "1988-08-02", pwbd=True)),
    31: g(H, "conditional", p("general", "1988-08-02", **pw("MD"))),
    32: g(M25, "eligible", p("general", "1990-08-02", **pw("MD")), cutoff="1990-08-02"),
    33: g(M25, "conditional", p("general", "1999-01-01", profile=FEMALE)),
    34: g(H, "eligible", p("general", "1999-01-01", profile=FEMALE)),
    35: g(H, "eligible", p("general", "2000-01-01", profile={**FEMALE, "domicile_state": "BR"}, physical={"height_cm": 150})),
    36: g(H, "eligible", p("st", "2000-01-01", profile={**MALE, "domicile_state": "BR"},
                         physical={"height_cm": 153, "chest_cm": 77, "chest_expanded_cm": 82})),
    37: g(H, "eligible", p("general", "2000-01-01", profile={**MALE, "domicile_state": "AS"},
                         physical={"height_cm": 153, "chest_cm": 77, "chest_expanded_cm": 82})),
}}

# ELIG-AUDIT-1: relaxation stacking pinned at the notice's stated ceilings.
GOLDEN[PACK].update({
    38: g(M25, "conditional", p("sc", "1980-08-02", profile=MALE)),
    39: g(M25, "not_eligible", p("sc", "1980-08-01", profile=MALE)),
    40: g(M25, "conditional", p("general", "1985-08-02", profile=MALE)),
    41: g(M27, "conditional", p("sc", "1980-08-02", profile=MALE)),
    42: g(M27, "not_eligible", p("sc", "1980-08-01", profile=MALE)),
})
