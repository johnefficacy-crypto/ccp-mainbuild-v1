"""Golden profiles: RRB NTPC (Graduate) 2026 (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/rrb-ntpc/2026.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "rrb-ntpc/2026"
X = ed("graduation", "B.A.", declared="2023-06-30")
X_ON = ed("graduation", "B.A.", declared="2026-11-06")
X_LATE = ed("graduation", "B.A.", declared="2026-11-07")
X_AWAIT = ed("graduation", "B.A.", awaited=True)
X12 = ed("12th", "Class 12", pct=85, declared="2019-05-15")


def p(category, dob, *edu, **kw):
    return person(category, dob, *(edu or (X,)), **kw)


def pw(code):
    return {"pwbd": True, "reservations": {"pwd_type": code}}


MALE, FEMALE = {"gender": "male"}, {"gender": "female"}

GOLDEN = {PACK: {
    1: g("ccts", "eligible", p("general", "1994-01-02"), cutoff="1994-01-02"),
    2: g("ccts", "conditional", p("general", "1994-01-01")),
    3: g("ccts", "conditional", p("general", "1987-01-02")),
    4: g("ccts", "not_eligible", p("general", "1987-01-01")),
    5: g("ccts", "eligible", p("general", "2009-01-01")),
    6: g("ccts", "not_eligible", p("general", "2009-01-02")),
    7: g("ccts", "eligible", p("ews", "1994-01-02"), cutoff="1994-01-02"),
    8: g("ccts", "eligible", p("obc", "1991-01-02"), cutoff="1991-01-02"),
    9: g("ccts", "eligible", p("sc", "1989-01-02"), cutoff="1989-01-02"),
    10: g("ccts", "eligible", p("st", "1989-01-02"), cutoff="1989-01-02"),
    11: g("ccts", "conditional", p("obc", "1991-01-01")),
    12: g("ccts", "conditional", p("sc", "1989-01-01")),
    13: g("ccts", "conditional", p("sc", "1982-01-02")),
    14: g("ccts", "not_eligible", p("sc", "1982-01-01")),
    15: g("ccts", "eligible", p("general", "1984-01-02", **pw("HH")), cutoff="1984-01-02"),
    16: g("ccts", "eligible", p("obc", "1981-01-02", **pw("HH")), cutoff="1981-01-02"),
    17: g("ccts", "eligible", p("sc", "1979-01-02", **pw("HH")), cutoff="1979-01-02"),
    18: g("ccts", "conditional", p("general", "1984-01-01", **pw("HH"))),
    19: g("ccts", "not_eligible", p("general", "1984-01-02", **pw("B"))),
    20: g("gtm", "not_eligible", p("general", "1984-01-02", **pw("HH"))),
    21: g("ccts", "conditional", p("general", "1985-01-02", esm=True, reservations={"esm_service_years": 15})),
    22: g("ccts", "eligible",
        p("general", "2000-01-01", profile={"nationality": None, "nationality_status": "nepal"})),
    23: g("ccts", "not_eligible",
        p("general", "2000-01-01", profile={"nationality": None, "nationality_status": "tibetan_refugee_pre_1962"})),
    24: g("ccts", "eligible", p("general", "2000-01-01", X_ON)),
    25: g("ccts", "not_eligible", p("general", "2000-01-01", X_LATE)),
    26: g("ccts", "not_eligible", p("general", "2000-01-01", X_AWAIT)),
    27: g("sct", "eligible", p("general", "1984-01-02", **pw("B"))),
    28: g("jaat", "eligible", p("general", "1984-01-02", **pw("LV"))),
    29: g("jaat", "not_eligible", p("general", "1984-01-02", **pw("B"))),
    30: g("gtm", "eligible", p("obc", "1991-01-02")),
    31: g("ccts", "not_eligible", p("general", "2000-01-01", X12)),
    32: g("sct", "eligible", p("general", "2000-01-01", ed("post_graduation", "M.Com", declared="2025-06-30"))),
}}
