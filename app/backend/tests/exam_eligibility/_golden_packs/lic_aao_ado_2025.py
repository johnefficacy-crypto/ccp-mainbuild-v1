"""Golden profiles: LIC AAO (Generalist) 2025, 32nd Batch (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/national-lic-aao-ado/2025.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import GRAD, g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-lic-aao-ado/2025"
S = "aao-generalist"
BA = ed(GRAD, "B.A.", "History", declared="2024-06-30")
LATE = ed(GRAD, "B.A.", "History", declared="2025-08-02")
ON = ed(GRAD, "B.A.", "History", declared="2025-08-01")
AWAIT = ed(GRAD, "B.A.", "History", awaited=True)
XII = ed("12th", "Class 12", declared="2021-05-30")


def p(category, dob, *edu, **kw):
    return person(category, dob, *(edu or (BA,)), **kw)


def pw(category, dob, kind=None):
    return p(category, dob, pwbd=True, reservations=None if kind is None else {"pwd_type": kind})


def esm(category, dob, years=None, mode=None):
    detail = {} if years is None else {"esm_service_years": years, "esm_release_mode": mode}
    return p(category, dob, esm=True, reservations=detail)


GOLDEN = {PACK: {
    1: g(S, "eligible", p("general", "1995-08-02"), cutoff="1995-08-02"),
    2: g(S, "conditional", p("general", "1995-08-01")),
    3: g(S, "eligible", p("general", "2004-08-01")),
    4: g(S, "not_eligible", p("general", "2004-08-02")),
    5: g(S, "conditional", p("ews", "1995-08-01")),
    6: g(S, "eligible", p("obc", "1992-08-02"), cutoff="1992-08-02"),
    7: g(S, "conditional", p("obc", "1992-08-01")),
    8: g(S, "eligible", p("sc", "1990-08-02"), cutoff="1990-08-02"),
    9: g(S, "conditional", p("st", "1990-08-01")),
    10: g(S, "conditional", p("obc", "1992-08-02", reservations={"sub_category": "creamy_layer"})),
    11: g(S, "eligible", pw("general", "1985-08-02", "OL"), cutoff="1985-08-02"),
    12: g(S, "eligible", pw("ews", "1985-08-02", "OL"), cutoff="1985-08-02"),
    13: g(S, "eligible", pw("obc", "1982-08-02", "HH"), cutoff="1982-08-02"),
    14: g(S, "eligible", pw("sc", "1980-08-02", "LV"), cutoff="1980-08-02"),
    15: g(S, "conditional", pw("sc", "1980-08-01", "LV")),
    16: g(S, "conditional", pw("general", "1990-01-01")),
    17: g(S, "not_eligible", pw("general", "1990-01-01", "SLD")),
    18: g(S, "eligible", pw("general", "1990-01-01", "MI")),
    19: g(S, "eligible", esm("general", "1990-08-02", 6, "completed_term"), cutoff="1990-08-02"),
    20: g(S, "eligible", esm("obc", "1987-08-02", 8, "completed_term"), cutoff="1987-08-02"),
    21: g(S, "eligible", esm("sc", "1985-08-02", 10, "completed_term"), cutoff="1985-08-02"),
    22: g(S, "conditional", esm("general", "1990-08-02", 4, "completed_term")),
    23: g(S, "conditional", esm("general", "1990-08-02", 10, "invalidment")),
    24: g(S, "conditional", esm("general", "1990-08-02")),
    25: g(S, "eligible", p("general", "2000-01-01", ON)),
    26: g(S, "not_eligible", p("general", "2000-01-01", LATE)),
    27: g(S, "not_eligible", p("general", "2003-01-01", AWAIT)),
    28: g(S, "not_eligible", p("general", "2003-01-01", XII)),
    29: g(S, "not_eligible", p("general", "2000-01-01", profile={"nationality": None, "nationality_status": "nepal"})),
    30: g(S, "conditional", p("general", "2000-01-01", profile={"nationality": None})),
    31: g(S, "not_eligible", p("general", "1990-08-01")),
}}

# ELIG-AUDIT-1: relaxation stacking pinned at the notice's stated ceilings.
GOLDEN[PACK].update({
    32: g(S, "conditional", p("obc", "1987-08-02")),
    33: g(S, "not_eligible", p("obc", "1987-08-01")),
})
