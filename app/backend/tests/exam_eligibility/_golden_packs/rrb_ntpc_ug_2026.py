"""Golden profiles: RRB NTPC (Undergraduate) 2026 (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/national-rrb-ntpc-undergraduate/2026.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-rrb-ntpc-undergraduate/2026"
X = ed("12th", "Class 12", pct=70, declared="2023-06-30")
X_ON = ed("12th", "Class 12", pct=70, declared="2026-11-13")
X_LATE = ed("12th", "Class 12", pct=70, declared="2026-11-14")
X_AWAIT = ed("12th", "Class 12", pct=70, awaited=True)
X50 = ed("12th", "Class 12", pct=50, declared="2023-06-30")
X49 = ed("12th", "Class 12", pct="49.99", declared="2023-06-30")
X42 = ed("12th", "Class 12", pct=42, declared="2023-06-30")
BA45 = ed("graduation", "B.A.", pct=45, declared="2025-06-30")


def p(category, dob, *edu, **kw):
    return person(category, dob, *(edu or (X,)), **kw)


def pw(code):
    return {"pwbd": True, "reservations": {"pwd_type": code}}


MALE, FEMALE = {"gender": "male"}, {"gender": "female"}

GOLDEN = {PACK: {
    1: g("cctc", "eligible", p("general", "1997-01-02"), cutoff="1997-01-02"),
    2: g("cctc", "conditional", p("general", "1997-01-01")),
    3: g("cctc", "conditional", p("general", "1987-01-02")),
    4: g("cctc", "not_eligible", p("general", "1987-01-01")),
    5: g("cctc", "eligible", p("general", "2009-01-01")),
    6: g("cctc", "not_eligible", p("general", "2009-01-02")),
    7: g("cctc", "eligible", p("ews", "1997-01-02"), cutoff="1997-01-02"),
    8: g("cctc", "eligible", p("obc", "1994-01-02"), cutoff="1994-01-02"),
    9: g("cctc", "eligible", p("sc", "1992-01-02"), cutoff="1992-01-02"),
    10: g("cctc", "eligible", p("st", "1992-01-02"), cutoff="1992-01-02"),
    11: g("cctc", "conditional", p("obc", "1994-01-01")),
    12: g("cctc", "conditional", p("sc", "1992-01-01")),
    13: g("cctc", "conditional", p("sc", "1982-01-02")),
    14: g("cctc", "not_eligible", p("sc", "1982-01-01")),
    15: g("cctc", "eligible", p("general", "1987-01-02", **pw("HH")), cutoff="1987-01-02"),
    16: g("cctc", "eligible", p("obc", "1984-01-02", **pw("HH")), cutoff="1984-01-02"),
    17: g("cctc", "eligible", p("sc", "1982-01-02", **pw("HH")), cutoff="1982-01-02"),
    18: g("cctc", "conditional", p("general", "1987-01-01", **pw("HH"))),
    19: g("cctc", "not_eligible", p("general", "1986-01-02", **pw("B"))),
    20: g("cctc", "conditional", p("general", "1988-01-02", esm=True, reservations={"esm_service_years": 15})),
    21: g("cctc", "eligible",
        p("general", "2000-01-01", profile={"nationality": None, "nationality_status": "nepal"})),
    22: g("cctc", "not_eligible",
        p("general", "2000-01-01", profile={"nationality": None, "nationality_status": "tibetan_refugee_pre_1962"})),
    23: g("cctc", "eligible", p("general", "2000-01-01", X_ON)),
    24: g("cctc", "not_eligible", p("general", "2000-01-01", X_LATE)),
    25: g("cctc", "not_eligible", p("general", "2000-01-01", X_AWAIT)),
    26: g("cctc", "eligible", p("general", "2004-01-01", X50), pct="50.00"),
    27: g("cctc", "not_eligible", p("general", "2004-01-01", X49), pct="50.00"),
    28: g("jct", "not_eligible", p("obc", "2004-01-01", X42)),
    29: g("jct", "not_eligible", p("ews", "2004-01-01", X42)),
    30: g("jct", "eligible", p("general", "2004-01-01", X42, BA45)),
    31: g("jct", "eligible", p("sc", "2004-01-01", X42)),
    32: g("act", "eligible", p("st", "2004-01-01", X42)),
    33: g("act", "eligible", p("general", "2004-01-01", X42, **pw("LV"))),
    34: g("tc", "eligible", p("general", "2004-01-01", X42, esm=True)),
    35: g("tc", "not_eligible", p("general", "1986-06-01", **pw("DW"))),
    36: g("cctc", "not_eligible", p("general", "2004-01-01", ed("10th", "Class 10", pct=80))),
}}
