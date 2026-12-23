"""Golden profiles: MPSC Group B 2026 (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/maharashtra-maharashtra-non-gazetted-group-b-services/2026.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "maharashtra-maharashtra-non-gazetted-group-b-services/2026"
MARATHI = {"language": "marathi", "can_read": True, "can_write": True, "can_speak": True}
BA = ed("graduation", "B.A.", "History", pct=50, declared="2012-06-30")


def p(category, dob, *edu, state="MH", state_category=None, gender="male", languages=(MARATHI,), profile=None,
      reservations=None, **kw):
    own = {"domicile_state": state, "gender": gender, **(profile or {})}
    mine = state_category or {"general": "open"}.get(category, category)
    res = {"state_category": mine, **(reservations or {})}
    return person(category, dob, *(edu or (BA,)), profile=own, reservations=res, languages=languages, **kw)


def pw(code):
    return {"pwbd": True, "reservations": {"pwd_type": code}}


GOLDEN = {PACK: {
    1: g("aso", "eligible", p("general", "1988-08-02"), cutoff="1988-08-02"),
    2: g("aso", "conditional", p("general", "1988-08-01")),
    3: g("aso", "conditional", p("general", "1983-08-02")),
    4: g("aso", "not_eligible", p("general", "1983-08-01")),
    5: g("aso", "eligible", p("general", "2008-08-01")),
    6: g("aso", "not_eligible", p("general", "2008-08-02")),
    7: g("sti", "eligible", p("sc", "1983-08-02"), cutoff="1983-08-02"),
    8: g("sti", "eligible", p("st", "1983-08-02"), cutoff="1983-08-02"),
    9: g("sti", "eligible", p("obc", "1983-08-02", state_category="vj_a"), cutoff="1983-08-02"),
    10: g("sti", "eligible", p("obc", "1983-08-02", state_category="nt_b"), cutoff="1983-08-02"),
    11: g("sti", "eligible", p("obc", "1983-08-02", state_category="nt_c"), cutoff="1983-08-02"),
    12: g("sti", "eligible", p("obc", "1983-08-02", state_category="nt_d"), cutoff="1983-08-02"),
    13: g("sti", "eligible", p("obc", "1983-08-02", state_category="sbc"), cutoff="1983-08-02"),
    14: g("sti", "eligible", p("obc", "1983-08-02"), cutoff="1983-08-02"),
    15: g("sti", "eligible", p("general", "1983-08-02", state_category="sebc"), cutoff="1983-08-02"),
    16: g("sti", "eligible", p("ews", "1983-08-02"), cutoff="1983-08-02"),
    17: g("psi", "eligible", p("sc", "1992-08-02"), cutoff="1992-08-02"),
    18: g("psi", "eligible", p("st", "1992-08-02"), cutoff="1992-08-02"),
    19: g("psi", "eligible", p("obc", "1992-08-02", state_category="vj_a"), cutoff="1992-08-02"),
    20: g("psi", "eligible", p("obc", "1992-08-02", state_category="nt_b"), cutoff="1992-08-02"),
    21: g("psi", "eligible", p("obc", "1992-08-02", state_category="nt_c"), cutoff="1992-08-02"),
    22: g("psi", "eligible", p("obc", "1992-08-02", state_category="nt_d"), cutoff="1992-08-02"),
    23: g("psi", "eligible", p("obc", "1992-08-02", state_category="sbc"), cutoff="1992-08-02"),
    24: g("psi", "eligible", p("obc", "1992-08-02"), cutoff="1992-08-02"),
    25: g("psi", "eligible", p("general", "1992-08-02", state_category="sebc"), cutoff="1992-08-02"),
    26: g("psi", "eligible", p("ews", "1992-08-02"), cutoff="1992-08-02"),
    27: g("sti", "not_eligible", p("sc", "1983-08-01")),
    28: g("sti", "not_eligible", p("sc", "1988-08-01", state="KA")),
    29: g("sti", "conditional", p("sc", "1985-01-01", state=None)),
    30: g("sti", "eligible", p("general", "1983-08-02", esm=True)),
    31: g("sti", "not_eligible", p("sc", "1983-08-01", esm=True)),
    32: g("aso", "eligible", p("general", "1981-08-02", **pw("OL")), cutoff="1981-08-02"),
    33: g("sti", "eligible", p("sc", "1981-08-02", **pw("SLD")), cutoff="1981-08-02"),
    34: g("sti", "not_eligible", p("sc", "1981-08-01", **pw("SLD"))),
    35: g("aso", "not_eligible", p("general", "1981-08-02", **pw("ASD(M)"))),
    36: g("psi", "eligible", p("general", "1995-08-02"), cutoff="1995-08-02"),
    37: g("psi", "conditional", p("general", "1995-08-01")),
    38: g("psi", "eligible", p("general", "2007-08-01")),
    39: g("psi", "not_eligible", p("general", "2007-08-02")),
    40: g("psi", "conditional", p("sc", "1992-08-01")),
    41: g("psi", "eligible", p("general", "2000-01-01", **pw("OL"))),
    42: g("psi", "not_eligible", p("sc", "1990-08-01")),
    43: g("psi", "eligible", p("general", "1990-08-02", esm=True), cutoff="1990-08-02"),
    44: g("psi", "not_eligible", p("sc", "1990-08-01", esm=True)),
    45: g("psi", "not_eligible", p("general", "1990-08-01", **pw("OL"))),
    46: g("psi", "eligible",
        p("general", "2000-01-01", physical={"height_cm": 160, "chest_cm": 78, "chest_expanded_cm": 82})),
    47: g("psi", "eligible", p("general", "2000-01-01", gender="female", physical={"height_cm": 158})),
    48: g("sti", "conditional", p("general", "2004-01-01", ed("graduation", "B.Sc.", "Physics", awaited=True))),
    49: g("sti", "not_eligible",
        p("general", "2004-01-01", ed("diploma", "Diploma in Civil Engineering", declared="2023-06-30"))),
    50: g("aso", "conditional", p("general", "2000-01-01", languages=())),
    51: g("aso", "not_eligible", p("general", "2000-01-01", languages=({**MARATHI, "can_read": False},))),
    52: g("aso", "not_eligible",
        p("general", "2000-01-01", profile={"nationality": None, "nationality_status": "nepal"})),
}}
