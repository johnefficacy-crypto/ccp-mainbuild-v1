"""Golden profiles: SSC CHSL 2026 (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/national-ssc-combined-higher-secondary-level-chsl/2026.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-ssc-combined-higher-secondary-level-chsl/2026"
XII = ed("12th", "Class 12", "Arts", pct=70, declared="2025-05-15")
XII_PCM = ed("12th", "Class 12", "Science", pct=75, declared="2025-05-15", subjects=["physics", "chemistry", "mathematics", "english"])
XII_PCB = ed("12th", "Class 12", "Science", pct=75, declared="2025-05-15", subjects=["physics", "chemistry", "biology", "english"])
X = ed("10th", "Class 10", pct=80, declared="2023-05-15")


def p(category, dob, *edu, **kw):
    return person(category, dob, *(edu or (XII,)), **kw)


L, B, D, DS = "ldc-jsa", "ldc-bro", "deo", "deo-science-maths"
_PW = {"reservations": {"pwd_type": "OL"}}
GOLDEN = {PACK: {
    1: g(L, "eligible", p("general", "1999-08-02"), cutoff="1999-08-02"),
    2: g(L, "conditional", p("general", "1999-08-01")),
    3: g(L, "eligible", p("general", "2008-08-01")),
    4: g(L, "not_eligible", p("general", "2008-08-02")),
    5: g(L, "eligible", p("obc", "1996-08-02"), cutoff="1996-08-02"),
    6: g(L, "conditional", p("obc", "1996-08-01")),
    7: g(L, "eligible", p("sc", "1994-08-02"), cutoff="1994-08-02"),
    8: g(L, "conditional", p("st", "1994-08-01")),
    9: g(L, "conditional", p("ews", "1999-08-01")),
    10: g(L, "eligible", p("general", "1989-08-02", pwbd=True, **_PW), cutoff="1989-08-02"),
    11: g(L, "eligible", p("obc", "1986-08-02", pwbd=True, **_PW), cutoff="1986-08-02"),
    12: g(L, "eligible", p("sc", "1984-08-02", pwbd=True, **_PW), cutoff="1984-08-02"),
    13: g(L, "conditional", p("st", "1984-08-01", pwbd=True, **_PW)),
    14: g(L, "eligible", p("general", "1989-08-02", pwbd=True, reservations={"pwd_type": "B"}), cutoff="1989-08-02"),
    15: g(D, "conditional", p("general", "1989-08-02", pwbd=True, reservations={"pwd_type": "B"})),
    16: g(D, "eligible", p("general", "1989-08-02", pwbd=True, reservations={"pwd_type": "LV"}), cutoff="1989-08-02"),
    17: g(L, "conditional", p("general", "1995-01-01", esm=True)),
    18: g(L, "conditional", p("general", "1995-01-01", profile={"gender": "female", "marital_status": "widowed"})),
    19: g(L, "conditional", p("general", "2005-01-01", ed("12th", "Class 12", awaited=True))),
    20: g(L, "not_eligible", p("general", "2005-01-01", ed("12th", "Class 12", declared="2026-10-08"))),
    21: g(L, "eligible", p("general", "2005-01-01", ed("12th", "Class 12", declared="2026-10-07"))),
    22: g(L, "not_eligible", p("general", "2005-01-01", X)),
    23: g(D, "eligible", p("general", "1999-08-02"), cutoff="1999-08-02"),
    24: g(D, "conditional", p("general", "1999-08-01")),
    25: g(DS, "eligible", p("general", "2003-01-01", XII_PCM)),
    26: g(DS, "not_eligible", p("general", "2003-01-01", XII_PCB)),
    27: g(DS, "conditional", p("general", "2003-01-01", XII)),
    28: g(B, "eligible", p("general", "1999-08-02", profile={"gender": "male"}), cutoff="1999-08-02"),
    29: g(B, "conditional", p("general", "1999-08-01", profile={"gender": "male"})),
    30: g(B, "not_eligible", p("general", "2003-01-01", profile={"gender": "female"})),
    31: g(B, "conditional", p("general", "2003-01-01")),
    32: g(L, "eligible", p("general", "2003-01-01", profile={"nationality": None, "nationality_status": "pio_migrated"})),
    33: g(L, "not_eligible", p("general", "2003-01-01", profile={"nationality": None, "nationality_status": "tibetan_refugee_pre_1962"})),
    34: g(L, "conditional", p("general", "2003-01-01", profile={"nationality": None})),
}}

# ELIG-AUDIT-1: relaxation stacking pinned at the notice's stated ceilings.
GOLDEN[PACK].update({
    35: g(L, "conditional", p("sc", "1981-08-02", profile={"gender": "male"})),
    36: g(L, "not_eligible", p("sc", "1981-08-01", profile={"gender": "male"})),
})
