"""Golden profiles: UPSC CAPF (Assistant Commandants) 2026 (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/national-upsc-capf-assistant-commandant/2026.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import GRAD, g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-upsc-capf-assistant-commandant/2026"
BA = ed(GRAD, "B.A.", declared="2024-06-30")
AWAIT = ed(GRAD, "B.Sc.", awaited=True)
XII = ed("12th", "Class 12", declared="2021-05-30")


def p(category, dob, *edu, **kw):
    return person(category, dob, *(edu or (BA,)), **kw)


GOLDEN = {PACK: {
    1: g(None, "eligible", p("general", "2001-08-02"), cutoff="2001-08-02"),
    2: g(None, "conditional", p("general", "2001-08-01")),
    3: g(None, "eligible", p("general", "2006-08-01")),
    4: g(None, "not_eligible", p("general", "2006-08-02")),
    5: g(None, "conditional", p("ews", "2001-08-01")),
    6: g(None, "eligible", p("obc", "1998-08-02"), cutoff="1998-08-02"),
    7: g(None, "conditional", p("obc", "1998-08-01")),
    8: g(None, "eligible", p("sc", "1996-08-02"), cutoff="1996-08-02"),
    9: g(None, "conditional", p("sc", "1996-08-01")),
    10: g(None, "eligible", p("st", "1996-08-02"), cutoff="1996-08-02"),
    11: g(None, "conditional", p("st", "1996-08-01")),
    12: g(None, "eligible", p("general", "1996-08-02", esm=True), cutoff="1996-08-02"),
    13: g(None, "not_eligible", p("general", "1996-08-01", esm=True)),
    14: g(None, "eligible", p("sc", "1991-08-02", esm=True), cutoff="1991-08-02"),
    15: g(None, "not_eligible", p("sc", "1991-08-01", esm=True)),
    16: g(None, "eligible", p("obc", "1993-08-02", esm=True), cutoff="1993-08-02"),
    17: g(None, "conditional", p("general", "2000-01-01", pwbd=True, reservations={"pwd_type": "OL"})),
    18: g(None, "not_eligible", p("general", "2003-01-01", XII)),
    19: g(None, "conditional", p("general", "2004-01-01", AWAIT)),
    20: g(None, "eligible", p("general", "2003-01-01", profile={"nationality": None, "nationality_status": "nepal"})),
    21: g(None, "not_eligible", p("general", "2003-01-01", profile={"nationality": None, "nationality_status": "tibetan_refugee_pre_1962"})),
    22: g(None, "conditional", p("general", "2003-01-01", profile={"nationality": None})),
    23: g(None, "eligible", p("general", "2003-01-01", profile={"gender": "female"}, physical={"height_cm": 150})),
    24: g(None, "eligible", p("general", "2003-01-01", profile={"gender": "male"},
                             physical={"height_cm": 166, "chest_cm": 82, "chest_expanded_cm": 87, "weight_kg": 60})),
    25: g(None, "eligible", p("general", "2003-01-01", profile={"gender": "male"})),
    # ELIG-FIX-3: a Central Government servant (a fact the profile can't hold).
    26: g(None, "conditional", p("general", "1999-01-01")),
    27: g(None, "not_eligible", p("general", "1996-08-01")),
}}

# ELIG-AUDIT-1: relaxation stacking pinned at the notice's stated ceilings.
GOLDEN[PACK].update({
    28: g(None, "conditional", p("sc", "1991-08-02")),
    29: g(None, "not_eligible", p("sc", "1991-08-01")),
})
