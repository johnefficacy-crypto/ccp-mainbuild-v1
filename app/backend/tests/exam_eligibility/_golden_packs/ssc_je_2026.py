"""Golden profiles: SSC Junior Engineer 2026 (ELIG-PACK-WAVE, wave 4).

One entry per row of
``workbench/eligibility/packs/national-ssc-junior-engineer-je/2026.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import GRAD, g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-ssc-junior-engineer-je/2026"


def dip(subject, *, years=3, **kw):
    return ed("diploma", "Diploma", subject, duration=years, declared=kw.pop("declared", "2022-06-30"), **kw)


BE_CIVIL = ed(GRAD, "B.E.", "Civil Engineering", declared="2024-06-30")
BE_MECH = ed(GRAD, "B.E.", "Mechanical Engineering", declared="2024-06-30")
BTECH_MECH = ed(GRAD, "B.Tech", "Mechanical Engineering", declared="2024-06-30")
BTECH_ELEC = ed(GRAD, "B.Tech", "Electrical Engineering", declared="2024-06-30")
BTECH_ECE = ed(GRAD, "B.Tech", "Electronics and Communication Engineering", declared="2024-06-30")
BTECH_CIVIL = ed(GRAD, "B.Tech", "Civil Engineering", declared="2024-06-30")
BSC_PHY = ed(GRAD, "B.Sc.", "Physics", declared="2024-06-30")
BCA = ed(GRAD, "BCA", "Computer Applications", declared="2024-06-30")
BSC_CHEM = ed(GRAD, "B.Sc.", "Chemistry", declared="2024-06-30")
DIP_CIVIL = dip("Civil Engineering")
DIP_ELEC = dip("Electrical Engineering")
DIP_MECH = dip("Mechanical Engineering")
DIP_AUTO = dip("Automobile Engineering")
DIP_ECE = dip("Electronics Engineering")
XII = ed("12th", "Class 12", "Science", declared="2020-05-15")
MALE = {"gender": "male"}


def works(start):
    """Engineering works since ``start`` (no fitting experience type: 'other')."""
    return ({"experience_type": "other", "role_level": "other", "employment_basis": "permanent",
             "organisation_kind": "private", "start_date": start, "end_date": None, "years_experience": None},)


def p(category, dob, *edu, **kw):
    return person(category, dob, *(edu or (DIP_CIVIL,)), **kw)


def pw(code):
    return {"pwbd": True, "reservations": {"pwd_type": code}}


BC, BEM, BRA = "bro-je-civil", "bro-je-em", "brahmaputra-je-civil"
CWCM, CWCC, CPE, CPC = "cwc-je-mechanical", "cwc-je-civil", "cpwd-je-electrical", "cpwd-je-civil"
CRC, DQM, DQE = "cwprs-je-civil", "dgqa-naval-je-mechanical", "dgqa-naval-je-electrical"
FAE, MESC, MESEM, NTRO = "farakka-je-electrical", "mes-je-civil", "mes-je-em", "ntro-je-civil"
DLC, DLE, DOT, IMD, FIS = "dgll-je-civil", "dgll-je-electrical", "dot-je-telecom", "imd-scientific-assistant", "fisheries-je-civil"

GOLDEN = {PACK: {
    1: g(BC, "eligible", p("general", "1996-08-02", BE_CIVIL, profile=MALE), cutoff="1996-08-02"),
    2: g(BC, "conditional", p("general", "1996-08-01", BE_CIVIL, profile=MALE)),
    3: g(BC, "eligible", p("general", "2008-08-01", BE_CIVIL, profile=MALE)),
    4: g(BC, "not_eligible", p("general", "2008-08-02", BE_CIVIL, profile=MALE)),
    5: g(BC, "not_eligible", p("general", "2000-01-01", BE_CIVIL, profile={"gender": "female"})),
    6: g(BC, "conditional", p("general", "2000-01-01", BE_CIVIL)),
    7: g(BC, "eligible", p("obc", "1993-08-02", BE_CIVIL, profile=MALE), cutoff="1993-08-02"),
    8: g(BC, "eligible", p("sc", "1991-08-02", BE_CIVIL, profile=MALE), cutoff="1991-08-02"),
    9: g(BC, "not_eligible", p("general", "1990-01-01", BE_CIVIL, profile=MALE, **pw("OL"))),
    10: g(BC, "conditional", p("general", "2000-01-01", DIP_CIVIL, profile=MALE, experience=works("2022-08-01"))),
    11: g(BC, "conditional", p("general", "2000-01-01", DIP_CIVIL, profile=MALE)),
    12: g(BC, "not_eligible", p("general", "2000-01-01", BE_MECH, profile=MALE)),
    13: g(BEM, "eligible", p("general", "2000-01-01", BTECH_MECH, profile=MALE)),
    14: g(BEM, "conditional", p("general", "2000-01-01", DIP_AUTO, profile=MALE, experience=works("2022-08-01"))),
    15: g(CPC, "eligible", p("general", "1994-08-02"), cutoff="1994-08-02"),
    16: g(CPC, "conditional", p("general", "1994-08-01")),
    17: g(CPC, "eligible", p("general", "2000-01-01", BTECH_CIVIL)),
    18: g(CPE, "eligible", p("general", "2000-01-01", DIP_MECH)),
    19: g(CPE, "not_eligible", p("general", "2000-01-01", DIP_CIVIL)),
    20: g(CWCC, "eligible", p("general", "1996-08-02"), cutoff="1996-08-02"),
    21: g(CWCC, "conditional", p("general", "1996-08-01")),
    22: g(CWCM, "eligible", p("general", "2000-01-01", BE_MECH)),
    23: g(BRA, "eligible", p("general", "2000-01-01", DIP_CIVIL)),
    24: g(BRA, "not_eligible", p("general", "2000-01-01", dip("Civil Engineering", years=2))),
    25: g(BRA, "conditional", p("general", "2000-01-01", ed("diploma", "Diploma", "Civil Engineering", declared="2022-06-30"))),
    26: g(DQM, "eligible", p("general", "2000-01-01", BTECH_MECH)),
    27: g(DQE, "conditional", p("general", "2000-01-01", DIP_ELEC, experience=works("2023-07-01"))),
    28: g(MESC, "eligible", p("ews", "1996-08-02", BE_CIVIL), cutoff="1996-08-02"),
    29: g(MESEM, "conditional", p("ews", "1996-08-01", BTECH_ELEC)),
    30: g(DLC, "eligible", p("general", "1994-08-02", BE_CIVIL), cutoff="1994-08-02"),
    31: g(DLE, "conditional", p("general", "2000-01-01", DIP_ELEC, experience=works("2022-07-01"))),
    32: g(DOT, "eligible", p("general", "2000-01-01", BTECH_ECE)),
    33: g(DOT, "not_eligible", p("general", "2000-01-01", DIP_ECE)),
    34: g(DOT, "not_eligible", p("general", "2000-01-01", BTECH_CIVIL)),
    35: g(DOT, "eligible", p("sc", "1981-08-02", BTECH_ECE, **pw("LV")), cutoff="1981-08-02"),
    36: g(CWCC, "not_eligible", p("general", "1986-08-02", **pw("LV"))),
    37: g(CWCC, "eligible", p("general", "1986-08-02", **pw("OL")), cutoff="1986-08-02"),
    38: g(CWCC, "eligible", p("obc", "1983-08-02", **pw("HH")), cutoff="1983-08-02"),
    39: g(CWCC, "conditional", p("st", "1981-08-01", **pw("OL"))),
    40: g(CPC, "eligible", p("sc", "1979-08-02", **pw("OL")), cutoff="1979-08-02"),
    41: g(CWCC, "conditional", p("general", "1986-08-02", pwbd=True)),
    42: g(IMD, "eligible", p("general", "2000-01-01", BSC_PHY)),
    43: g(IMD, "eligible", p("general", "2000-01-01", BCA)),
    44: g(IMD, "not_eligible", p("general", "2000-01-01", BSC_CHEM)),
    45: g(IMD, "not_eligible", p("general", "1986-08-02", BSC_PHY, **pw("HH"))),
    46: g(FIS, "eligible", p("general", "1986-08-02", **pw("HH")), cutoff="1986-08-02"),
    47: g(FIS, "not_eligible", p("general", "1986-08-02", **pw("D"))),
    48: g(DLE, "not_eligible", p("general", "1984-08-02", BTECH_ELEC, **pw("OA"))),
    49: g(DLE, "eligible", p("general", "1984-08-02", BTECH_ELEC, **pw("ASD(M)")), cutoff="1984-08-02"),
    50: g(CPC, "conditional", p("general", "1990-01-01", esm=True)),
    51: g(CPC, "not_eligible", p("general", "2005-01-01", ed("diploma", "Diploma", "Civil Engineering", awaited=True))),
    52: g(CPC, "eligible", p("general", "2005-01-01", dip("Civil Engineering", declared="2026-09-22"))),
    53: g(CPC, "not_eligible", p("general", "2005-01-01", dip("Civil Engineering", declared="2026-09-23"))),
    54: g(FAE, "eligible", p("general", "2000-01-01", DIP_ELEC)),
    55: g(NTRO, "eligible", p("general", "2000-01-01", profile={"nationality": None, "nationality_status": "nepal"})),
    56: g(NTRO, "not_eligible", p("general", "2000-01-01", profile={"nationality": None, "nationality_status": "tibetan_refugee_pre_1962"})),
    57: g(NTRO, "conditional", p("general", "2000-01-01", profile={"nationality": None})),
    58: g(CRC, "not_eligible", p("general", "2000-01-01", XII)),
    59: g(BC, "eligible", p("general", "2000-01-01", BE_CIVIL, profile={"gender": "male", "domicile_state": "RJ"}, physical={"height_cm": 160})),
    60: g(FIS, "eligible", p("general", "2000-01-01", BE_CIVIL)),
}}

# ELIG-AUDIT-1: relaxation stacking pinned at the notice's stated ceilings.
GOLDEN[PACK].update({
    61: g(CWCC, "conditional", p("sc", "1988-08-02", profile=MALE)),
    62: g(CWCC, "not_eligible", p("sc", "1988-08-01", profile=MALE)),
})
