"""Golden profiles: SSC CPO 2026 (Sub-Inspector in Delhi Police and CAPFs) (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/national-ssc-cpo-delhi-police-capf-sub-inspector/2026.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import GRAD, g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-ssc-cpo-delhi-police-capf-sub-inspector/2026"
BA = ed(GRAD, "B.A.", "History", declared="2025-06-30")
BSC_PCM = ed(GRAD, "B.Sc.", "Physics, Chemistry, Mathematics", declared="2025-06-30")
BSC_PCB = ed(GRAD, "B.Sc.", "Physics, Chemistry, Botany", declared="2025-06-30")
DIP_MECH = ed("diploma", "Diploma", "Mechanical Engineering", declared="2025-06-30", duration=3)
DIP_MECH_2 = ed("diploma", "Diploma", "Mechanical Engineering", declared="2025-06-30", duration=2)
DIP_CS = ed("diploma", "Diploma", "Computer Science", declared="2025-06-30", duration=3)


def m(category, dob, *edu, **kw):
    prof = {"gender": "male", **kw.pop("profile", {})}
    return person(category, dob, *(edu or (BA,)), profile=prof, **kw)


def f(category, dob, *edu, **kw):
    prof = {"gender": "female", **kw.pop("profile", {})}
    return person(category, dob, *(edu or (BA,)), profile=prof, **kw)


DPM, DPF, CM, CF, FIRE = "dp-si-male", "dp-si-female", "capf-si-gd-male", "capf-si-gd-female", "cisf-si-fire-male"
GOLDEN = {PACK: {
    1: g(DPM, "eligible", m("general", "2001-08-02"), cutoff="2001-08-02"),
    2: g(DPM, "conditional", m("general", "2001-08-01")),
    3: g(DPM, "eligible", m("general", "2006-08-01")),
    4: g(DPM, "not_eligible", m("general", "2006-08-02")),
    5: g(DPM, "not_eligible", f("general", "2003-01-01")),
    6: g(DPF, "eligible", f("general", "2001-08-02"), cutoff="2001-08-02"),
    7: g(DPF, "conditional", f("general", "2001-08-01")),
    8: g(DPF, "not_eligible", m("general", "2003-01-01")),
    9: g(DPF, "conditional", f("general", "1995-01-01", profile={"marital_status": "widowed"})),
    10: g(CM, "eligible", m("general", "2001-08-02"), cutoff="2001-08-02"),
    11: g(CM, "not_eligible", m("general", "2001-08-01")),
    12: g(CM, "eligible", m("obc", "1998-08-02"), cutoff="1998-08-02"),
    13: g(CM, "not_eligible", m("obc", "1998-08-01")),
    14: g(CM, "eligible", m("sc", "1996-08-02"), cutoff="1996-08-02"),
    15: g(CM, "not_eligible", m("st", "1996-08-01")),
    16: g(CM, "not_eligible", m("ews", "2001-08-01")),
    17: g(CM, "conditional", m("general", "1998-01-01", esm=True)),
    18: g(CM, "not_eligible", m("general", "1998-01-01", pwbd=True, reservations={"pwd_type": "OL"})),
    19: g(CF, "eligible", f("general", "2001-08-02"), cutoff="2001-08-02"),
    20: g(CF, "not_eligible", f("general", "2001-08-01")),
    21: g(CF, "eligible", f("st", "1996-08-02"), cutoff="1996-08-02"),
    22: g(CF, "conditional", person("general", "2003-01-01", BA)),
    23: g(FIRE, "eligible", m("general", "1996-08-02", BSC_PCM), cutoff="1996-08-02"),
    24: g(FIRE, "not_eligible", m("general", "1996-08-01", BSC_PCM)),
    25: g(FIRE, "eligible", m("general", "2008-08-01", DIP_MECH)),
    26: g(FIRE, "not_eligible", m("general", "2008-08-02", DIP_MECH)),
    27: g(FIRE, "eligible", m("obc", "1993-08-02", BSC_PCM), cutoff="1993-08-02"),
    28: g(FIRE, "eligible", m("sc", "1991-08-02", DIP_MECH), cutoff="1991-08-02"),
    29: g(FIRE, "not_eligible", m("general", "2000-01-01", BA)),
    30: g(FIRE, "not_eligible", m("general", "2000-01-01", BSC_PCB)),
    31: g(FIRE, "not_eligible", m("general", "2000-01-01", DIP_MECH_2)),
    32: g(FIRE, "not_eligible", m("general", "2000-01-01", DIP_CS)),
    33: g(FIRE, "not_eligible", f("general", "2000-01-01", BSC_PCM)),
    34: g(CM, "not_eligible", m("general", "2003-01-01", ed(GRAD, "B.Com", "Commerce", awaited=True))),
    35: g(CM, "not_eligible", m("general", "2003-01-01", ed(GRAD, "B.Com", "Commerce", declared="2026-10-01"))),
    36: g(CM, "eligible", m("general", "2003-01-01", ed(GRAD, "B.Com", "Commerce", declared="2026-09-30"))),
    37: g(CM, "not_eligible", m("general", "2005-01-01", ed("12th", "Class 12", pct=80))),
    38: g(CM, "eligible", m("general", "2003-01-01", profile={"nationality": None, "nationality_status": "nepal"})),
    39: g(CM, "not_eligible", m("general", "2003-01-01", profile={"nationality": None, "nationality_status": "tibetan_refugee_pre_1962"})),
    40: g(CM, "conditional", m("general", "2003-01-01", profile={"nationality": None})),
}}

# ELIG-AUDIT-1: relaxation stacking pinned at the notice's stated ceilings.
GOLDEN[PACK].update({
    41: g(DPM, "conditional", m("sc", "1991-08-02")),
    42: g(DPM, "not_eligible", m("sc", "1991-08-01")),
    43: g(DPM, "conditional", m("obc", "1993-08-02")),
    44: g(DPF, "conditional", f("sc", "1986-08-02")),
    45: g(DPF, "not_eligible", f("sc", "1986-08-01")),
})
