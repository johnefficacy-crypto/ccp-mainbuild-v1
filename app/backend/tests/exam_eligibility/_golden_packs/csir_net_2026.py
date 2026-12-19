"""Golden profiles: Joint CSIR-UGC NET December 2026 (ELIG-PACK-WAVE, wave 3).

One entry per row of
``workbench/eligibility/packs/national-csir-ugc-net/2026.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import GRAD, PG, g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-csir-ugc-net/2026"
MSC = ed(PG, "M.Sc.", "Chemistry", pct=60, declared="2025-06-30")
BS4 = ed(GRAD, "B.S.", "Physics", pct=80, declared="2025-06-30", duration=4)


def p(category, dob, *edu, **kw):
    return person(category, dob, *(edu or (MSC,)), **kw)


def _research(start, end):
    return {"experience_type": "research_teaching", "role_level": "other", "employment_basis": "direct_contract",
            "organisation_kind": "government", "start_date": start, "end_date": end, "years_experience": None}


GOLDEN = {PACK: {
    1: g("jrf", "eligible", p("general", "1995-12-02"), cutoff="1995-12-02"),
    2: g("jrf", "conditional", p("general", "1995-12-01")),
    3: g("jrf", "eligible", p("obc", "1990-12-02"), cutoff="1990-12-02"),
    4: g("jrf", "not_eligible", p("obc", "1990-12-01")),
    5: g("jrf", "eligible", p("sc", "1990-12-02", ed(PG, "M.Sc.", "Physics", pct=50)), cutoff="1990-12-02", pct="50.00"),
    6: g("jrf", "eligible", p("general", "1990-12-02", pwbd=True), cutoff="1990-12-02"),
    7: g("jrf", "not_eligible", p("sc", "1988-01-01", pwbd=True)),
    8: g("jrf", "eligible", p("general", "1993-12-01", experience=(_research("2023-06-01", "2026-11-30"),)), cutoff="1992-12-02"),
    9: g("jrf", "conditional", p("general", "1993-01-01", esm=True)),
    10: g("assistant-professor", "eligible", p("general", "1960-01-01")),
    11: g("phd-admission", "eligible", p("general", "1960-01-01")),
    12: g("jrf", "eligible", p("general", "2000-01-01", BS4), pct="75.00"),
    13: g("phd-admission", "eligible", p("general", "2000-01-01", BS4), pct="75.00"),
    14: g("assistant-professor", "not_eligible", p("general", "2000-01-01", BS4)),
    15: g("jrf", "not_eligible", p("general", "2000-01-01", ed(GRAD, "B.S.", "Physics", pct=74, duration=4))),
    16: g("jrf", "eligible", p("ews", "2000-01-01", ed(GRAD, "B.S.", "Physics", pct=70, duration=4)), pct="70.00"),
    17: g("jrf", "not_eligible", p("ews", "2000-01-01", ed(PG, "M.Sc.", "Physics", pct=52)), pct="55.00"),
    18: g("assistant-professor", "not_eligible", p("general", "2000-01-01", ed(PG, "M.Sc.", "Physics", pct="54.99")), pct="55.00"),
    19: g("assistant-professor", "eligible", p("obc", "2000-01-01", ed(PG, "M.Sc.", "Physics", pct=50)), pct="50.00"),
    20: g("jrf", "not_eligible", p("general", "2000-01-01", ed(GRAD, "B.Sc.", "Physics", pct=80, duration=3))),
    21: g("jrf", "conditional", p("general", "2000-01-01", ed(GRAD, "B.Sc.", "Physics", pct=80))),
    22: g("jrf", "conditional", p("general", "2002-01-01", ed(PG, "M.Sc.", "Physics", awaited=True))),
    23: g("phd-admission", "conditional", p("general", "2002-01-01", ed(GRAD, "B.S.", "Physics", awaited=True, duration=4))),
    24: g("assistant-professor", "conditional", p("general", "2000-01-01", ed(PG, "M.Sc.", "Physics", cgpa="7.0"))),
    25: g("jrf", "not_eligible", p("general", "2000-01-01", profile={"nationality": None, "nationality_status": "nepal"})),
    26: g("jrf", "conditional", p("general", "2000-01-01", profile={"nationality": None})),
    # ELIG-FIX-3: gender-keyed relaxations.
    27: g("jrf", "eligible", p("general", "1993-01-01", profile={"gender": "female"})),
    28: g("jrf", "conditional", p("general", "1993-01-01", profile={"gender": "male"})),
    29: g("assistant-professor", "eligible", p("general", "2000-01-01", ed(PG, "M.Sc.", "Physics", pct=50),
                                              profile={"gender": "transgender"}), pct="50.00"),
    30: g("jrf", "eligible", p("general", "1993-01-01", profile={"gender": "transgender"})),
}}
