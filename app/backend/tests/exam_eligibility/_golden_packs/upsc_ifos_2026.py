"""Golden profiles: UPSC Indian Forest Service Examination 2026 (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/national-upsc-indian-forest-service/2026.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import GRAD, g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-upsc-indian-forest-service/2026"
PHY = ed(GRAD, "B.Sc.", "Physics", declared="2025-06-30")


def p(category, dob, *edu, **kw):
    return person(category, dob, *(edu or (PHY,)), **kw)


def pw(category, dob, kind="LV", **kw):
    return p(category, dob, pwbd=True, reservations={"pwd_type": kind}, **kw)


def esm(category, dob, years, mode="completed_term"):
    return p(category, dob, esm=True, reservations={"esm_service_years": years, "esm_release_mode": mode})


def deg(degree, subject):
    return ed(GRAD, degree, subject, declared="2025-06-30")


GOLDEN = {PACK: {
    1: g(None, "eligible", p("general", "1994-08-02"), cutoff="1994-08-02"),
    2: g(None, "not_eligible", p("general", "1994-08-01")),
    3: g(None, "eligible", p("general", "2005-08-01")),
    4: g(None, "not_eligible", p("general", "2005-08-02")),
    5: g(None, "eligible", p("general", "2000-01-01", deg("B.Sc.", "Geology"))),
    6: g(None, "eligible", p("general", "2000-01-01", deg("B.Sc.", "Zoology"))),
    7: g(None, "eligible", p("general", "2000-01-01", deg("B.V.Sc. & A.H.", "Veterinary Science and Animal Husbandry"))),
    8: g(None, "eligible", p("general", "2000-01-01", deg("B.Sc. (Hons.)", "Agriculture"))),
    9: g(None, "eligible", p("general", "2000-01-01", deg("B.Sc.", "Forestry"))),
    10: g(None, "eligible", p("general", "2000-01-01", deg("B.Tech.", "Computer Science"))),
    11: g(None, "not_eligible", p("general", "2000-01-01", deg("B.A.", "Economics"))),
    12: g(None, "not_eligible", p("general", "2000-01-01", deg("B.Com", "Commerce"))),
    13: g(None, "conditional", p("general", "2004-03-03", ed(GRAD, "B.Sc.", "Physics", awaited=True))),
    14: g(None, "not_eligible", p("ews", "1994-08-01")),
    15: g(None, "eligible", p("obc", "1991-08-02"), cutoff="1991-08-02"),
    16: g(None, "not_eligible", p("obc", "1991-08-01")),
    17: g(None, "eligible", p("sc", "1989-08-02"), cutoff="1989-08-02"),
    18: g(None, "not_eligible", p("sc", "1989-08-01")),
    19: g(None, "eligible", p("st", "1989-08-02"), cutoff="1989-08-02"),
    20: g(None, "eligible", pw("general", "1984-08-02"), cutoff="1984-08-02"),
    21: g(None, "not_eligible", pw("general", "1984-08-01")),
    22: g(None, "eligible", pw("obc", "1981-08-02", "HH"), cutoff="1981-08-02"),
    23: g(None, "eligible", pw("sc", "1979-08-02", "LC"), cutoff="1979-08-02"),
    24: g(None, "not_eligible", pw("st", "1979-08-01", "AAV")),
    25: g(None, "not_eligible", pw("general", "1986-01-01", "OL")),
    26: g(None, "not_eligible", pw("general", "1986-01-01", "D")),
    27: g(None, "not_eligible", pw("general", "1986-01-01", "B")),
    28: g(None, "conditional", p("general", "1986-01-01", pwbd=True)),
    29: g(None, "eligible", esm("general", "1989-08-02", 6), cutoff="1989-08-02"),
    30: g(None, "not_eligible", esm("general", "1989-08-01", 6)),
    31: g(None, "not_eligible", esm("general", "1989-08-02", 3)),
    32: g(None, "eligible", esm("sc", "1984-08-02", 6), cutoff="1984-08-02"),
    33: g(None, "eligible", esm("obc", "1986-08-02", 6), cutoff="1986-08-02"),
    34: g(None, "not_eligible", p("general", "2000-01-01", attempts=6)),
    35: g(None, "eligible", p("general", "2000-01-01", attempts=5)),
    36: g(None, "eligible", p("obc", "2000-01-01", attempts=8)),
    37: g(None, "not_eligible", p("obc", "2000-01-01", attempts=9)),
    38: g(None, "eligible", p("sc", "2000-01-01", attempts=12)),
    39: g(None, "eligible", pw("general", "2000-01-01", attempts=8)),
    40: g(None, "eligible", p("general", "2000-01-01", profile={"nationality": None, "nationality_status": "bhutan"})),
    41: g(None, "conditional", p("general", "2000-01-01", profile={"nationality": None})),
}}
