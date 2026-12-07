"""Golden profiles: SBI Probationary Officers 2026 (ELIG-PACK-WAVE, wave 4).

One entry per row of ``workbench/eligibility/packs/sbi-po/2026.report.md``
"Test profiles". The pack has one stream, ``probationary-officer``.
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import GRAD, g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "sbi-po/2026"
S = "probationary-officer"
BA = ed(GRAD, "B.A.", "History", declared="2025-06-30")
_OL = {"pwd_type": "OL"}


def _c(category, dob, *education, **kw):
    return person(category, dob, *(education or (BA,)), **kw)


def _esm(years, mode="completed_term"):
    return {"esm_service_years": years, "esm_release_mode": mode}


GOLDEN: dict = {PACK: {
    1: g(S, "eligible", _c("general", "1996-04-02"), cutoff="1996-04-02"),
    2: g(S, "not_eligible", _c("general", "1996-04-01")),
    3: g(S, "eligible", _c("general", "2005-04-01")),
    4: g(S, "not_eligible", _c("general", "2005-04-02")),
    5: g(S, "eligible", _c("obc", "1993-04-02"), cutoff="1993-04-02"),
    6: g(S, "not_eligible", _c("obc", "1993-04-01")),
    7: g(S, "eligible", _c("sc", "1991-04-02"), cutoff="1991-04-02"),
    8: g(S, "not_eligible", _c("st", "1991-04-01")),
    9: g(S, "not_eligible", _c("ews", "1996-04-01")),
    10: g(S, "eligible", _c("general", "1986-04-02", pwbd=True, reservations=_OL), cutoff="1986-04-02"),
    11: g(S, "not_eligible", _c("general", "1986-04-01", pwbd=True, reservations=_OL)),
    12: g(S, "eligible", _c("ews", "1986-04-02", pwbd=True, reservations=_OL), cutoff="1986-04-02"),
    13: g(S, "eligible", _c("obc", "1983-04-02", pwbd=True, reservations=_OL), cutoff="1983-04-02"),
    14: g(S, "not_eligible", _c("obc", "1983-04-01", pwbd=True, reservations=_OL)),
    15: g(S, "eligible", _c("sc", "1981-04-02", pwbd=True, reservations=_OL), cutoff="1981-04-02"),
    16: g(S, "not_eligible", _c("st", "1981-04-01", pwbd=True, reservations=_OL)),
    17: g(S, "conditional", _c("general", "1986-04-02", pwbd=True)),
    18: g(S, "not_eligible", _c("general", "1986-04-02", pwbd=True, reservations={"pwd_type": "D"})),
    19: g(S, "eligible", _c("general", "1986-04-02", pwbd=True, reservations={"pwd_type": "HH"})),
    20: g(S, "eligible", _c("general", "1991-04-02", esm=True, reservations=_esm(6)), cutoff="1991-04-02"),
    21: g(S, "not_eligible", _c("general", "1991-04-01", esm=True, reservations=_esm(6))),
    22: g(S, "not_eligible", _c("general", "1991-04-02", esm=True, reservations=_esm(4))),
    23: g(S, "not_eligible", _c("general", "1991-04-02", esm=True, reservations=_esm(6, "invalidment"))),
    24: g(S, "conditional", _c("general", "1991-04-02", esm=True)),
    25: g(S, "not_eligible", _c("sc", "1991-04-01", esm=True, reservations=_esm(6))),
    26: g(S, "eligible", _c("obc", "1991-04-02", esm=True, reservations=_esm(6))),
    27: g(S, "conditional", _c("general", "2004-01-01", ed(GRAD, "B.Com", "Commerce", awaited=True))),
    28: g(S, "eligible", _c("general", "2004-01-01", ed(GRAD, "B.Com", "Commerce", declared="2026-09-30"))),
    29: g(S, "not_eligible", _c("general", "2004-01-01", ed(GRAD, "B.Com", "Commerce", declared="2026-10-01"))),
    30: g(S, "not_eligible", _c("general", "2004-01-01", ed("12th", "Class 12", pct=88))),
    31: g(S, "eligible", _c("general", "2000-01-01", attempts=5)),
    32: g(S, "not_eligible", _c("general", "2000-01-01", attempts=6)),
    33: g(S, "not_eligible", _c("ews", "2000-01-01", attempts=6)),
    34: g(S, "eligible", _c("obc", "2000-01-01", attempts=8)),
    35: g(S, "not_eligible", _c("obc", "2000-01-01", attempts=9)),
    36: g(S, "eligible", _c("general", "2000-01-01", pwbd=True, reservations=_OL, attempts=8)),
    37: g(S, "not_eligible", _c("general", "2000-01-01", pwbd=True, reservations=_OL, attempts=9)),
    38: g(S, "eligible", _c("sc", "2000-01-01", attempts=20)),
    39: g(S, "eligible", _c("st", "2000-01-01", pwbd=True, reservations=_OL, attempts=20)),
    40: g(S, "not_eligible", _c("general", "2000-01-01", profile={"nationality": None, "nationality_status": "nepal"})),
    41: g(S, "conditional", _c("general", "2000-01-01", profile={"nationality": None})),
    42: g(S, "not_eligible", _c("obc", "1993-04-02", reservations={"sub_category": "creamy_layer"})),
    43: g(S, "not_eligible", _c("general", "1996-04-01", profile={"gender": "female", "marital_status": "widowed"})),
}}
