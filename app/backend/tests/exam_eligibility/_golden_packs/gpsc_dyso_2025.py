"""Golden profiles: GPSC Deputy Section Officer (DySO) 2025 (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/gujarat-gpsc-dyso-deputy-mamlatdar/2025.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "gujarat-gpsc-dyso-deputy-mamlatdar/2025"
BA = ed("graduation", "B.A.", "History", pct=50, declared="2015-06-30")


def p(category, dob, *edu, state="GJ", state_category=None, gender="male", profile=None, reservations=None, **kw):
    own = {"domicile_state": state, "gender": gender, **(profile or {})}
    res = {"state_category": state_category or category, **(reservations or {})}
    return person(category, dob, *(edu or (BA,)), profile=own, reservations=res, **kw)


def pw(code):
    return {"pwbd": True, "reservations": {"pwd_type": code}}

GOLDEN = {PACK: {
    1: g("dso-secretariat", "eligible", p("general", "1990-07-10"), cutoff="1990-07-10"),
    2: g("dso-secretariat", "not_eligible", p("general", "1990-07-09")),
    3: g("dso-secretariat", "eligible", p("general", "2005-07-09")),
    4: g("dso-secretariat", "not_eligible", p("general", "2005-07-10")),
    5: g("dso-secretariat", "eligible", p("sc", "1985-07-10"), cutoff="1985-07-10"),
    6: g("dso-secretariat", "eligible", p("st", "1985-07-10"), cutoff="1985-07-10"),
    7: g("dso-secretariat", "eligible", p("ews", "1985-07-10"), cutoff="1985-07-10"),
    8: g("dso-secretariat", "eligible", p("obc", "1985-07-10", state_category="sebc")),
    9: g("dso-secretariat", "not_eligible", p("obc", "1985-07-09", state_category="sebc")),
    10: g("dso-secretariat", "not_eligible", p("sc", "1985-07-09")),
    11: g("dso-secretariat", "not_eligible", p("sc", "1985-07-10", state="RJ")),
    12: g("dso-secretariat", "conditional", p("sc", "1985-07-10", state=None)),
    13: g("dso-secretariat", "eligible", p("general", "1985-07-10", gender="female"), cutoff="1985-07-10"),
    14: g("dso-secretariat", "not_eligible", p("general", "1985-07-09", gender="female")),
    15: g("dso-secretariat", "eligible", p("sc", "1980-07-10", gender="female"), cutoff="1980-07-10"),
    16: g("dso-secretariat", "not_eligible", p("sc", "1980-07-09", gender="female")),
    17: g("dso-secretariat", "eligible", p("general", "1980-07-10", **pw("OL")), cutoff="1980-07-10"),
    18: g("dso-secretariat", "not_eligible", p("general", "1980-07-09", **pw("OL"))),
    19: g("dso-secretariat", "eligible", p("sc", "1980-07-10", **pw("OL"))),
    20: g("dso-secretariat", "not_eligible", p("general", "1980-07-09", gender="female", **pw("OL"))),
    21: g("dso-secretariat", "not_eligible", p("general", "1989-07-10", **pw("ASD(M)"))),
    22: g("dso-secretariat", "conditional",
        p("general", "1981-07-10", esm=True, reservations={"esm_service_years": 15})),
    23: g("dso-secretariat", "conditional",
        p("general", "2002-01-01", ed("graduation", "B.Sc.", "Physics", awaited=True))),
    24: g("dso-secretariat", "not_eligible",
        p("general", "2002-01-01", ed("diploma", "Diploma in Civil Engineering", declared="2021-06-30"))),
    25: g("dso-secretariat", "eligible",
        p("general", "2000-01-01", ed("graduation", "B.Com", declared="2025-07-09"))),
    26: g("dso-secretariat", "eligible",
        p("general", "2000-01-01", profile={"nationality": None, "nationality_status": "tibetan_refugee_pre_1962"})),
    27: g("dso-gpsc", "eligible", p("st", "1985-07-10")),
    28: g("dso-vidhansabha", "eligible", p("general", "1995-01-01")),
}}
