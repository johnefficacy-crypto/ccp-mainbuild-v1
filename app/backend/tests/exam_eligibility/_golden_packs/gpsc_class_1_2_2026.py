"""Golden profiles: GPSC Class 1-2 2026 (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/gujarat-gpsc-class-1-2/2026.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "gujarat-gpsc-class-1-2/2026"
BA = ed("graduation", "B.A.", "History", pct=50, declared="2015-06-30")


def p(category, dob, *edu, state="GJ", state_category=None, gender="male", profile=None, reservations=None, **kw):
    own = {"domicile_state": state, "gender": gender, **(profile or {})}
    res = {"state_category": state_category or category, **(reservations or {})}
    return person(category, dob, *(edu or (BA,)), profile=own, reservations=res, **kw)


def pw(code):
    return {"pwbd": True, "reservations": {"pwd_type": code}}

GOLDEN = {PACK: {
    1: g("govt-labour-officer", "eligible", p("general", "1991-04-17"), cutoff="1991-04-17"),
    2: g("govt-labour-officer", "not_eligible", p("general", "1991-04-16")),
    3: g("govt-labour-officer", "eligible", p("general", "2006-04-16")),
    4: g("govt-labour-officer", "not_eligible", p("general", "2006-04-17")),
    5: g("govt-labour-officer", "eligible", p("sc", "1986-04-17"), cutoff="1986-04-17"),
    6: g("govt-labour-officer", "eligible", p("st", "1986-04-17"), cutoff="1986-04-17"),
    7: g("govt-labour-officer", "eligible", p("ews", "1986-04-17"), cutoff="1986-04-17"),
    8: g("govt-labour-officer", "eligible", p("obc", "1986-04-17", state_category="sebc")),
    9: g("govt-labour-officer", "not_eligible", p("obc", "1986-04-16", state_category="sebc")),
    10: g("govt-labour-officer", "not_eligible", p("sc", "1986-04-16")),
    11: g("govt-labour-officer", "not_eligible", p("sc", "1986-04-17", state="RJ")),
    12: g("govt-labour-officer", "conditional", p("sc", "1986-04-17", state=None)),
    13: g("govt-labour-officer", "eligible", p("general", "1986-04-17", gender="female"), cutoff="1986-04-17"),
    14: g("govt-labour-officer", "not_eligible", p("general", "1986-04-16", gender="female")),
    15: g("govt-labour-officer", "eligible", p("sc", "1981-04-17", gender="female"), cutoff="1981-04-17"),
    16: g("govt-labour-officer", "not_eligible", p("sc", "1981-04-16", gender="female")),
    17: g("govt-labour-officer", "eligible", p("general", "1981-04-17", **pw("OL")), cutoff="1981-04-17"),
    18: g("govt-labour-officer", "not_eligible", p("general", "1981-04-16", **pw("OL"))),
    19: g("govt-labour-officer", "eligible", p("sc", "1981-04-17", **pw("OL"))),
    20: g("govt-labour-officer", "not_eligible", p("general", "1981-04-16", gender="female", **pw("OL"))),
    21: g("govt-labour-officer", "not_eligible", p("general", "1990-04-17", **pw("B"))),
    22: g("govt-labour-officer", "conditional",
        p("general", "1982-04-17", esm=True, reservations={"esm_service_years": 15})),
    23: g("govt-labour-officer", "conditional",
        p("general", "2002-01-01", ed("graduation", "B.Sc.", "Physics", awaited=True))),
    24: g("govt-labour-officer", "not_eligible",
        p("general", "2002-01-01", ed("diploma", "Diploma in Civil Engineering", declared="2021-06-30"))),
    25: g("govt-labour-officer", "eligible",
        p("general", "2000-01-01", ed("graduation", "B.Com", declared="2026-04-16"))),
    26: g("govt-labour-officer", "eligible",
        p("general", "2000-01-01", profile={"nationality": None, "nationality_status": "tibetan_refugee_pre_1962"})),
    27: g("gas", "not_eligible", p("sc", "1986-04-17")),
    28: g("gas", "eligible", p("ews", "1986-04-17")),
    29: g("asst-district-registrar", "not_eligible", p("ews", "1986-04-17")),
    30: g("dysp", "not_eligible", p("general", "1990-04-17", **pw("OL"))),
}}
