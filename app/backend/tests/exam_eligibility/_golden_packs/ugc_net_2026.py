"""Golden profiles: UGC-NET December 2026 (ELIG-PACK-WAVE wave 3).

One entry per row of
``workbench/eligibility/packs/national-ugc-net/2026.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import GRAD, PG, g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-ugc-net/2026"
MA60 = ed(PG, "M.A.", "History", pct=60)
MA52 = ed(PG, "M.A.", "History", pct=52)
MA50 = ed(PG, "M.A.", "History", pct=50)
MA5499 = ed(PG, "M.A.", "History", pct="54.99")
MA_AWAIT = ed(PG, "M.A.", "History", awaited=True)
UG4_78 = ed(GRAD, "B.Sc.", "Physics", pct=78, duration=4)
UG4_73 = ed(GRAD, "B.Sc.", "Physics", pct=73, duration=4)
UG4_72 = ed(GRAD, "B.Sc.", "Physics", pct=72, duration=4)
UG3_80 = ed(GRAD, "B.Sc.", "Physics", pct=80, duration=3)
UG_80 = ed(GRAD, "B.Sc.", "Physics", pct=80)
LLM = ed(PG, "LL.M.", "Law", pct=60)
ESM6 = {"esm_service_years": 6, "esm_release_mode": "completed_term"}


def _research(start):
    return {"experience_type": "research_teaching", "role_level": "other", "employment_basis": "permanent",
            "organisation_kind": "other", "start_date": start, "end_date": None, "years_experience": None}


GOLDEN = {PACK: {
    1: g("jrf", "eligible", person("general", "1995-12-02", MA60), cutoff="1995-12-02"),
    2: g("jrf", "conditional", person("general", "1995-12-01", MA60)),
    3: g("assistant-professor", "eligible", person("general", "1970-01-01", MA60)),
    4: g("phd-only", "eligible", person("general", "1970-01-01", MA60)),
    5: g("jrf", "eligible", person("obc", "1990-12-02", MA52), cutoff="1990-12-02", pct="50.00"),
    6: g("jrf", "not_eligible", person("obc", "1990-12-01", MA52)),
    7: g("jrf", "eligible", person("sc", "1990-12-02", MA52), cutoff="1990-12-02"),
    8: g("jrf", "eligible", person("general", "1990-12-02", MA60, pwbd=True, reservations={"pwd_type": "OL"}),
         cutoff="1990-12-02"),
    9: g("assistant-professor", "not_eligible", person("general", "1990-01-01", MA5499), pct="55.00"),
    10: g("assistant-professor", "not_eligible", person("ews", "1990-01-01", MA52)),
    11: g("assistant-professor", "eligible", person("sc", "1990-01-01", MA50), pct="50.00"),
    12: g("jrf", "conditional", person("general", "2003-01-01", MA_AWAIT)),
    13: g("jrf", "eligible", person("general", "2004-01-01", UG4_78), pct="75.00"),
    14: g("assistant-professor", "not_eligible", person("general", "2004-01-01", UG4_78)),
    15: g("phd-only", "eligible", person("general", "2004-01-01", UG4_78)),
    16: g("jrf", "not_eligible", person("general", "2004-01-01", UG4_73)),
    17: g("jrf", "eligible", person("ews", "2004-01-01", UG4_72), pct="70.00"),
    18: g("jrf", "not_eligible", person("general", "2004-01-01", UG3_80)),
    19: g("jrf", "conditional", person("general", "2004-01-01", UG_80)),
    20: g("jrf", "eligible", person("general", "1993-01-01", MA60, profile={"gender": "female"})),
    21: g("jrf", "eligible", person("general", "1993-06-01", LLM), cutoff="1992-12-02"),
    22: g("jrf", "conditional", person("general", "1992-06-01", LLM)),
    23: g("jrf", "eligible", person("general", "1991-06-01", MA60, esm=True, reservations=ESM6)),
    24: g("jrf", "conditional", person("general", "1991-06-01", MA60, esm=True)),
    25: g("jrf", "eligible", person("general", "1992-01-01", MA60, experience=(_research("2022-11-01"),))),
    26: g("jrf", "not_eligible", person("sc", "1990-12-01", MA52, pwbd=True, reservations={"pwd_type": "OL"})),
    27: g("assistant-professor", "not_eligible", person("general", "1990-01-01", MA60,
                                                     profile={"nationality": None, "nationality_status": "nepal"})),
    28: g("assistant-professor", "conditional", person("general", "1990-01-01", MA60, profile={"nationality": None})),
    29: g("assistant-professor", "not_eligible", person("obc", "1990-01-01", MA52,
                                                     reservations={"sub_category": "creamy_layer"})),
    30: g("assistant-professor", "eligible", person("general", "1990-01-01", MA52,
                                                 profile={"gender": "transgender"}), pct="50.00"),
    # ELIG-FIX-3: gender-keyed relaxations.
    31: g("jrf", "eligible", person("general", "1990-12-02", MA60, profile={"gender": "female"}), cutoff="1990-12-02"),
    32: g("jrf", "not_eligible", person("general", "1990-12-01", MA60, profile={"gender": "female"})),
    33: g("jrf", "eligible", person("general", "1993-01-01", MA60, profile={"gender": "transgender"})),
    34: g("jrf", "not_eligible", person("general", "1993-01-01", MA60, profile={"gender": "male"})),
    35: g("assistant-professor", "not_eligible", person("general", "1990-01-01", ed(PG, "M.A.", "History", pct="49.99"),
                                                     profile={"gender": "transgender"}), pct="50.00"),
}}

# ELIG-AUDIT-1: relaxation stacking pinned at the notice's stated ceilings.
GOLDEN[PACK].update({
    36: g("jrf", "eligible", person("sc", "1990-12-02", MA52, profile={"gender": "female"}), cutoff="1990-12-02"),
    37: g("jrf", "not_eligible", person("sc", "1990-12-01", MA52, profile={"gender": "female"})),
})
