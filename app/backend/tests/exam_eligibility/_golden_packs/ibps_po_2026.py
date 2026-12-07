"""Golden profiles: IBPS PO/MT 2026 (CRP PO/MT-XVI) (ELIG-PACK-WAVE).

One entry per row of ``workbench/eligibility/packs/ibps-po/2026.report.md``
"Test profiles". The pack has no streams (one post, cycle-wide rules).
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import GRAD, g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "ibps-po/2026"
BA = ed(GRAD, "B.A.", "History", declared="2025-06-30")


def p(category, dob, *edu, **kw):
    return person(category, dob, *(edu or (BA,)), **kw)


def pw(category, dob, kind="OL", **kw):
    return p(category, dob, pwbd=True, reservations={"pwd_type": kind}, **kw)


def esm(category, dob, years=None, mode="completed_term"):
    detail = {} if years is None else {"esm_service_years": years, "esm_release_mode": mode}
    return p(category, dob, esm=True, reservations=detail)


def bcom(**kw):
    return ed(GRAD, "B.Com", "Commerce", **kw)


GOLDEN = {PACK: {
    1: g(None, "eligible", p("general", "1996-07-02"), cutoff="1996-07-02"),
    2: g(None, "not_eligible", p("general", "1996-07-01")),
    3: g(None, "eligible", p("general", "2006-07-01")),
    4: g(None, "not_eligible", p("general", "2006-07-02")),
    5: g(None, "eligible", p("obc", "1993-07-02"), cutoff="1993-07-02"),
    6: g(None, "not_eligible", p("obc", "1993-07-01")),
    7: g(None, "eligible", p("sc", "1991-07-02"), cutoff="1991-07-02"),
    8: g(None, "not_eligible", p("st", "1991-07-01")),
    9: g(None, "not_eligible", p("ews", "1996-07-01")),
    10: g(None, "not_eligible", p("obc", "1993-07-02", reservations={"sub_category": "creamy_layer"})),
    11: g(None, "eligible", pw("general", "1986-07-02"), cutoff="1986-07-02"),
    12: g(None, "not_eligible", pw("general", "1986-07-01")),
    13: g(None, "eligible", pw("ews", "1986-07-02"), cutoff="1986-07-02"),
    14: g(None, "eligible", pw("obc", "1983-07-02"), cutoff="1983-07-02"),
    15: g(None, "eligible", pw("sc", "1981-07-02"), cutoff="1981-07-02"),
    16: g(None, "not_eligible", pw("st", "1981-07-01")),
    17: g(None, "eligible", pw("general", "1990-01-01", kind="HH")),
    18: g(None, "conditional", p("general", "1986-07-02", pwbd=True)),
    19: g(None, "eligible", esm("general", "1991-07-02", 6), cutoff="1991-07-02"),
    20: g(None, "not_eligible", esm("general", "1991-07-01", 6)),
    21: g(None, "eligible", esm("obc", "1988-07-02", 8), cutoff="1988-07-02"),
    22: g(None, "eligible", esm("sc", "1986-07-02", 10), cutoff="1986-07-02"),
    23: g(None, "not_eligible", esm("general", "1991-07-02", 4)),
    24: g(None, "not_eligible", esm("general", "1991-07-02", 10, "invalidment")),
    25: g(None, "conditional", esm("general", "1991-07-02")),
    26: g(None, "not_eligible", p("general", "2003-01-01", bcom(awaited=True))),
    27: g(None, "not_eligible", p("general", "2003-01-01", bcom(declared="2026-07-22"))),
    28: g(None, "eligible", p("general", "2003-01-01", bcom(declared="2026-07-21"))),
    29: g(None, "eligible", p("general", "2003-01-01", bcom(declared="2026-07-01", pct=45))),
    30: g(None, "not_eligible", p("general", "2005-01-01", ed("12th", "Class 12", pct=88))),
    31: g(None, "not_eligible", p("general", "1996-07-01", profile={"gender": "female", "marital_status": "widowed"})),
    32: g(None, "eligible", p("general", "2000-01-01", profile={"nationality": None, "nationality_status": "bhutan"})),
    33: g(None, "eligible", p("general", "2000-01-01", profile={"nationality": None, "nationality_status": "tibetan_refugee_pre_1962"})),
    34: g(None, "conditional", p("general", "2000-01-01", profile={"nationality": None})),
}}
