"""Golden profiles: RRB Junior Engineer (JE) and DMS 2026 (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/national-rrb-junior-engineer-je/2026.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-rrb-junior-engineer-je/2026"
X = ed("diploma", "Diploma in Electrical Engineering", "Electrical", duration=3, pct=65, declared="2023-06-30")
X_ON = ed("diploma", "Diploma in Electrical Engineering", "Electrical", duration=3, pct=65, declared="2026-09-13")
X_LATE = ed("diploma", "Diploma in Electrical Engineering", "Electrical", duration=3, pct=65, declared="2026-09-14")
X_AWAIT = ed("diploma", "Diploma in Electrical Engineering", "Electrical", duration=3, pct=65, awaited=True)
CIVIL = ed("diploma", "Diploma in Civil Engineering", "Civil", duration=3, declared="2024-06-30")
BT_ME = ed("graduation", "B.Tech", "Mechanical Engineering", declared="2025-06-30")
BT_CS = ed("graduation", "B.Tech", "Computer Science and Engineering", declared="2025-06-30")


def p(category, dob, *edu, **kw):
    return person(category, dob, *(edu or (X,)), **kw)


def pw(code):
    return {"pwbd": True, "reservations": {"pwd_type": code}}


MALE, FEMALE = {"gender": "male"}, {"gender": "female"}

GOLDEN = {PACK: {
    1: g("electrical-gs", "eligible", p("general", "1994-01-02"), cutoff="1994-01-02"),
    2: g("electrical-gs", "conditional", p("general", "1994-01-01")),
    3: g("electrical-gs", "conditional", p("general", "1987-01-02")),
    4: g("electrical-gs", "not_eligible", p("general", "1987-01-01")),
    5: g("electrical-gs", "eligible", p("general", "2009-01-01")),
    6: g("electrical-gs", "not_eligible", p("general", "2009-01-02")),
    7: g("electrical-gs", "eligible", p("ews", "1994-01-02"), cutoff="1994-01-02"),
    8: g("electrical-gs", "eligible", p("obc", "1991-01-02"), cutoff="1991-01-02"),
    9: g("electrical-gs", "eligible", p("sc", "1989-01-02"), cutoff="1989-01-02"),
    10: g("electrical-gs", "eligible", p("st", "1989-01-02"), cutoff="1989-01-02"),
    11: g("electrical-gs", "conditional", p("obc", "1991-01-01")),
    12: g("electrical-gs", "conditional", p("sc", "1989-01-01")),
    13: g("electrical-gs", "conditional", p("sc", "1982-01-02")),
    14: g("electrical-gs", "not_eligible", p("sc", "1982-01-01")),
    15: g("design-electrical", "conditional", p("sc", "1989-01-02")),
    16: g("electrical-gs", "eligible", p("general", "1984-01-02", **pw("HH")), cutoff="1984-01-02"),
    17: g("electrical-gs", "eligible", p("obc", "1981-01-02", **pw("HH")), cutoff="1981-01-02"),
    18: g("electrical-gs", "eligible", p("sc", "1979-01-02", **pw("HH")), cutoff="1979-01-02"),
    19: g("electrical-gs", "conditional", p("general", "1984-01-01", **pw("HH"))),
    20: g("electrical-gs", "not_eligible", p("general", "1984-01-02", **pw("B"))),
    21: g("electrical-trd", "not_eligible", p("general", "1984-01-02", **pw("HH"))),
    22: g("electrical-gs", "conditional",
        p("general", "1985-01-02", esm=True, reservations={"esm_service_years": 15})),
    23: g("electrical-gs", "eligible",
        p("general", "2000-01-01", profile={"nationality": None, "nationality_status": "nepal"})),
    24: g("electrical-gs", "not_eligible",
        p("general", "2000-01-01", profile={"nationality": None, "nationality_status": "tibetan_refugee_pre_1962"})),
    25: g("electrical-gs", "eligible", p("general", "2000-01-01", X_ON)),
    26: g("electrical-gs", "not_eligible", p("general", "2000-01-01", X_LATE)),
    27: g("electrical-gs", "not_eligible", p("general", "2000-01-01", X_AWAIT)),
    28: g("works", "eligible", p("general", "2002-01-01", CIVIL)),
    29: g("works", "not_eligible", p("general", "2002-01-01", X)),
    30: g("works", "eligible",
        p("general", "2002-01-01", ed("graduation", "B.Sc.", "Civil Engineering", duration=3, declared="2024-06-30"))),
    31: g("electrical-gs", "not_eligible", p("general", "2002-01-01", CIVIL)),
    32: g("electrical-gs", "not_eligible",
        p("general", "2002-01-01", ed("diploma", "Diploma in Electrical Engineering", "Electrical", duration=2, declared="2024-06-30"))),
    33: g("electrical-gs", "conditional",
        p("general", "2002-01-01", ed("diploma", "Diploma in Electrical Engineering", "Electrical", declared="2024-06-30"))),
    34: g("mechanical-ws", "eligible", p("general", "2002-01-01", BT_ME)),
    35: g("snt-telecom", "eligible", p("general", "2002-01-01", BT_CS)),
    36: g("mechanical-ws", "not_eligible", p("general", "2002-01-01", BT_CS)),
    37: g("snt-telecom", "not_eligible",
        p("general", "2002-01-01", ed("graduation", "B.Sc.", "Electronics", declared="2024-06-30"))),
    38: g("dms", "eligible",
        p("general", "2002-01-01", ed("diploma", "Diploma in Engineering", "Textile Technology", duration=3, declared="2024-06-30"))),
    39: g("dms", "not_eligible",
        p("general", "2002-01-01", ed("graduation", "B.Sc.", "Physics", declared="2024-06-30"))),
    40: g("diesel-mechanical", "not_eligible", p("general", "1984-01-02", BT_ME, **pw("HH"))),
    41: g("diesel-mechanical", "eligible", p("general", "1984-01-02", BT_ME, **pw("OA"))),
}}
