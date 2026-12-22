"""Golden profiles: Gujarat Civil Judge 2025 (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/gujarat-civil-judge/2025.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "gujarat-civil-judge/2025"
LLB = ed("graduation", "LL.B.", "Law", pct=60, declared="2022-06-30")
CCC = ("CCC",)


def p(category, dob, *edu, state="GJ", state_category=None, profile=None, reservations=None, **kw):
    kw.setdefault("certifications", CCC)
    own = {"domicile_state": state, **(profile or {})}
    res = {"state_category": state_category or category, **(reservations or {})}
    return person(category, dob, *(edu or (LLB,)), profile=own, reservations=res, **kw)


def pw(code):
    return {"pwbd": True, "reservations": {"pwd_type": code}}

GOLDEN = {PACK: {
    1: g("civil-judge", "eligible", p("general", "1990-03-02"), cutoff="1990-03-02"),
    2: g("civil-judge", "conditional", p("general", "1990-03-01")),
    3: g("civil-judge", "conditional", p("general", "1985-03-02")),
    4: g("civil-judge", "not_eligible", p("general", "1985-03-01")),
    5: g("civil-judge", "eligible", p("sc", "1987-03-02"), cutoff="1987-03-02"),
    6: g("civil-judge", "eligible", p("st", "1987-03-02"), cutoff="1987-03-02"),
    7: g("civil-judge", "eligible", p("obc", "1987-03-02", state_category="sebc")),
    8: g("civil-judge", "eligible", p("ews", "1987-03-02"), cutoff="1987-03-02"),
    9: g("civil-judge", "conditional", p("sc", "1987-03-01")),
    10: g("civil-judge", "conditional", p("sc", "1985-03-02")),
    11: g("civil-judge", "not_eligible", p("sc", "1985-03-01")),
    12: g("civil-judge", "conditional", p("sc", "1987-03-02", state="RJ")),
    13: g("civil-judge", "eligible", p("sc", "1995-01-01", state="RJ")),
    14: g("civil-judge", "eligible", p("general", "1987-03-02", **pw("HH")), cutoff="1987-03-02"),
    15: g("civil-judge", "conditional", p("general", "1987-03-02", **pw("CP"))),
    16: g("civil-judge", "conditional", p("sc", "1987-03-01", **pw("OL"))),
    17: g("civil-judge", "not_eligible",
        p("general", "1995-01-01", ed("graduation", "B.Com", declared="2020-06-30"))),
    18: g("civil-judge", "eligible",
        p("general", "1995-01-01", ed("graduation", "B.A. LL.B.", declared="2020-06-30"))),
    19: g("civil-judge", "not_eligible", p("general", "1995-01-01", certifications=())),
    20: g("civil-judge", "eligible", p("general", "1995-01-01", certifications=("Basic Computer Course",))),
    21: g("civil-judge", "not_eligible", p("general", "1999-01-01", ed("graduation", "LL.B.", awaited=True))),
    22: g("civil-judge", "not_eligible",
        p("general", "1999-01-01", ed("graduation", "LL.B.", declared="2025-03-02"))),
    23: g("civil-judge", "eligible", p("general", "1999-01-01", ed("graduation", "LL.B.", declared="2025-03-01"))),
    24: g("civil-judge", "not_eligible",
        p("general", "1995-01-01", profile={"nationality": None, "nationality_status": "nepal"})),
}}
