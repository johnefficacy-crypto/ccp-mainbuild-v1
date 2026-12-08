"""Golden profiles: SSC Constable (GD) 2026 (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/national-ssc-gd-constable/2026.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-ssc-gd-constable/2026"
X = ed("10th", "Class 10", declared="2023-05-30")
X_LATE = ed("10th", "Class 10", declared="2026-01-02")
X_ON = ed("10th", "Class 10", declared="2026-01-01")
X_AWAIT = ed("10th", "Class 10", awaited=True)


def m(category, dob, *edu, **kw):
    prof = {"gender": "male", "domicile_state": "BR", **kw.pop("profile", {})}
    return person(category, dob, *(edu or (X,)), profile=prof, **kw)


def f(category, dob, *edu, **kw):
    prof = {"gender": "female", "domicile_state": "BR", **kw.pop("profile", {})}
    return person(category, dob, *(edu or (X,)), profile=prof, **kw)


GOLDEN = {PACK: {
    1: g("male", "eligible", m("general", "2003-01-02"), cutoff="2003-01-02"),
    2: g("male", "conditional", m("general", "2003-01-01")),
    3: g("male", "eligible", m("general", "2008-01-01")),
    4: g("male", "not_eligible", m("general", "2008-01-02")),
    5: g("male", "conditional", m("ews", "2003-01-01")),
    6: g("male", "eligible", m("obc", "2000-01-02"), cutoff="2000-01-02"),
    7: g("male", "conditional", m("obc", "2000-01-01")),
    8: g("male", "eligible", m("sc", "1998-01-02"), cutoff="1998-01-02"),
    9: g("male", "conditional", m("sc", "1998-01-01")),
    10: g("male", "eligible", m("st", "1998-01-02"), cutoff="1998-01-02"),
    11: g("male", "conditional", m("st", "1998-01-01")),
    12: g("male", "conditional", m("general", "2000-01-01", esm=True)),
    13: g("male", "conditional", m("general", "2002-06-01", pwbd=True, reservations={"pwd_type": "OL"})),
    14: g("male", "not_eligible", f("general", "2005-01-01")),
    15: g("male", "conditional", person("general", "2005-01-01", X, profile={"domicile_state": "BR"})),
    16: g("male", "eligible", m("general", "2005-01-01", profile={"domicile_state": None})),
    17: g("male", "eligible", m("st", "2005-01-01", profile={"domicile_state": "SK", "height_cm": 158})),
    18: g("male", "not_eligible", m("general", "2005-01-01", profile={"nationality_status": "nepal"})),
    19: g("male", "not_eligible", m("general", "2005-01-01", X_LATE)),
    20: g("male", "eligible", m("general", "2005-01-01", X_ON)),
    21: g("male", "not_eligible", m("general", "2005-01-01", X_AWAIT)),
    22: g("female", "eligible", f("general", "2003-01-02"), cutoff="2003-01-02"),
    23: g("female", "conditional", f("general", "2003-01-01")),
    24: g("female", "eligible", f("general", "2008-01-01")),
    25: g("female", "not_eligible", f("general", "2008-01-02")),
    26: g("female", "eligible", f("obc", "2000-01-02"), cutoff="2000-01-02"),
    27: g("female", "eligible", f("sc", "1998-01-02"), cutoff="1998-01-02"),
    28: g("female", "eligible", f("st", "1998-01-02"), cutoff="1998-01-02"),
    29: g("female", "conditional", f("st", "1998-01-01")),
    30: g("female", "not_eligible", m("general", "2005-01-01")),
    31: g("female", "eligible", f("general", "2005-01-01", profile={"domicile_state": "HP", "height_cm": 156})),
}}
GOLDEN[PACK][32] = g("male", "eligible", m("st", "2005-01-01", profile={"domicile_state": "HP"},
                                          physical={"height_cm": 163, "chest_cm": 77}))
GOLDEN[PACK][33] = g("female", "eligible", f("st", "2005-01-01", profile={"domicile_state": "HP"},
                                            physical={"height_cm": 151}))

# ELIG-AUDIT-1: relaxation stacking pinned at the notice's stated ceilings.
GOLDEN[PACK].update({
    34: g("male", "conditional", m("sc", "1993-01-02")),
    35: g("male", "not_eligible", m("sc", "1993-01-01")),
    36: g("male", "conditional", m("obc", "1995-01-02")),
    37: g("male", "not_eligible", m("obc", "1995-01-01")),
})
