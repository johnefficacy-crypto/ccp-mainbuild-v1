"""Golden profiles: UPSC Engineering Services (Preliminary) Examination 2027 (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/national-upsc-engineering-services/2027.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import GRAD, g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-upsc-engineering-services/2027"
BE_CIVIL = ed(GRAD, "B.E.", "Civil Engineering", declared="2025-06-30")
BTECH_MECH = ed(GRAD, "B.Tech.", "Mechanical Engineering", declared="2025-06-30")
BTECH_EE = ed(GRAD, "B.Tech.", "Electrical Engineering", declared="2025-06-30")
BTECH_ECE = ed(GRAD, "B.Tech.", "Electronics and Communication Engineering", declared="2025-06-30")
BSC = ed(GRAD, "B.Sc.", "Physics", declared="2025-06-30")
DIP_CIVIL = ed("diploma", "Diploma", "Civil Engineering", declared="2015-06-30", duration=3)
MSC_RADIO = ed("post_graduation", "M.Sc.", "Radio Physics", declared="2025-06-30")
MSC_CHEM = ed("post_graduation", "M.Sc.", "Chemistry", declared="2025-06-30")
FINAL_YEAR = ed(GRAD, "B.Tech.", "Civil Engineering", awaited=True)


def p(category, dob, *edu, **kw):
    return person(category, dob, *(edu or (BE_CIVIL,)), **kw)


def pw(category, dob, kind="LV", *edu):
    return p(category, dob, *edu, pwbd=True, reservations={"pwd_type": kind})


def esm(category, dob, years, mode="completed_term"):
    return p(category, dob, esm=True, reservations={"esm_service_years": years, "esm_release_mode": mode})


C, M, E, T = "civil", "mechanical", "electrical", "electronics-telecom"
GOLDEN = {PACK: {
    1: g(C, "eligible", p("general", "1997-01-02"), cutoff="1997-01-02"),
    2: g(C, "not_eligible", p("general", "1997-01-01")),
    3: g(C, "eligible", p("general", "2006-01-01")),
    4: g(C, "not_eligible", p("general", "2006-01-02")),
    5: g(C, "not_eligible", p("general", "2000-01-01", BSC)),
    6: g(C, "eligible", p("general", "2000-01-01", DIP_CIVIL, certifications=["AMIE"])),
    7: g(C, "not_eligible", p("general", "2000-01-01", DIP_CIVIL, certifications=[])),
    8: g(C, "conditional", p("general", "2003-01-01", FINAL_YEAR)),
    9: g(C, "not_eligible", p("ews", "1997-01-01")),
    10: g(C, "eligible", p("obc", "1994-01-02"), cutoff="1994-01-02"),
    11: g(C, "not_eligible", p("obc", "1994-01-01")),
    12: g(C, "eligible", p("sc", "1992-01-02"), cutoff="1992-01-02"),
    13: g(C, "not_eligible", p("sc", "1992-01-01")),
    14: g(C, "eligible", p("st", "1992-01-02"), cutoff="1992-01-02"),
    15: g(C, "not_eligible", p("st", "1992-01-01")),
    16: g(C, "eligible", pw("general", "1987-01-02"), cutoff="1987-01-02"),
    17: g(C, "not_eligible", pw("general", "1987-01-01")),
    18: g(C, "eligible", pw("ews", "1987-01-02", "c"), cutoff="1987-01-02"),
    19: g(C, "eligible", pw("obc", "1984-01-02", "SLD"), cutoff="1984-01-02"),
    20: g(C, "not_eligible", pw("obc", "1984-01-01", "SLD")),
    21: g(C, "eligible", pw("sc", "1982-01-02", "MI"), cutoff="1982-01-02"),
    22: g(C, "eligible", pw("st", "1982-01-02", "b"), cutoff="1982-01-02"),
    23: g(C, "not_eligible", pw("st", "1982-01-01", "b")),
    24: g(C, "not_eligible", pw("general", "1987-01-02", "B")),
    25: g(C, "conditional", p("general", "1987-01-02", pwbd=True)),
    26: g(C, "eligible", esm("general", "1992-01-02", 6), cutoff="1992-01-02"),
    27: g(C, "not_eligible", esm("general", "1992-01-01", 6)),
    28: g(C, "not_eligible", esm("general", "1992-01-02", 3)),
    29: g(M, "eligible", p("general", "2000-01-01", BTECH_MECH)),
    30: g(M, "not_eligible", p("general", "1996-06-01", BTECH_MECH)),
    31: g(E, "eligible", p("obc", "1999-01-01", BTECH_EE)),
    32: g(E, "not_eligible", p("general", "2001-01-01", MSC_RADIO)),
    33: g(T, "eligible", p("general", "1998-01-01", BTECH_ECE)),
    34: g(T, "eligible", p("sc", "1995-01-01", BSC, MSC_RADIO)),
    35: g(T, "not_eligible", p("general", "1998-01-01", BSC, MSC_CHEM)),
    36: g(T, "eligible", p("general", "2000-01-01", BSC, certifications=["Graduate Membership of IETE"])),
}}
GOLDEN[PACK][37] = g(T, "eligible", p("obc", "1999-01-01", BSC, ed("post_graduation", "M.Sc.", "Electronics", declared="2025-06-30")))
GOLDEN[PACK][38] = g(M, "not_eligible", p("general", "1999-01-01", BSC, ed("post_graduation", "M.Sc.", "Electronics", declared="2025-06-30")))
_PW_ESM = {"pwd_type": "LV", "esm_service_years": 6, "esm_release_mode": "completed_term"}
GOLDEN[PACK][39] = g(C, "not_eligible", p("ews", "1982-01-02", pwbd=True, esm=True, reservations=_PW_ESM))
GOLDEN[PACK][40] = g(C, "eligible", p("ews", "1987-01-02", pwbd=True, esm=True, reservations=_PW_ESM))
GOLDEN[PACK][41] = g(C, "eligible", esm("sc", "1987-01-02", 6), cutoff="1987-01-02")
GOLDEN[PACK][42] = g(C, "not_eligible", esm("sc", "1987-01-01", 6))
GOLDEN[PACK][43] = g(C, "eligible", esm("obc", "1989-01-02", 6), cutoff="1989-01-02")
