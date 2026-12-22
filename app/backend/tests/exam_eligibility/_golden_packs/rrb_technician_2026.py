"""Golden profiles: RRB Technician 2026 (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/national-rrb-technician/2026.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-rrb-technician/2026"
X = ed("10th", "Class 10", pct=60, declared="2023-06-30")
X_ON = ed("10th", "Class 10", pct=60, declared="2026-07-29")
X_LATE = ed("10th", "Class 10", pct=60, declared="2026-07-30")
X_AWAIT = ed("10th", "Class 10", pct=60, awaited=True)
ITI = ("ITI Fitter",)
BSC = ed("graduation", "B.Sc.", "Physics", pct=60, declared="2023-06-30")
DIP = ed("diploma", "Diploma in Engineering", "Electronics", duration=3, declared="2023-06-30")
BTECH = ed("graduation", "B.Tech", "Mechanical Engineering", declared="2023-06-30")


def p(category, dob, *edu, **kw):
    kw.setdefault("certifications", ITI)
    return person(category, dob, *(edu or (X,)), **kw)


def pw(code):
    return {"pwbd": True, "reservations": {"pwd_type": code}}


MALE, FEMALE = {"gender": "male"}, {"gender": "female"}

GOLDEN = {PACK: {
    1: g("cw", "eligible", p("general", "1996-07-02"), cutoff="1996-07-02"),
    2: g("cw", "conditional", p("general", "1996-07-01")),
    3: g("cw", "conditional", p("general", "1986-07-02")),
    4: g("cw", "not_eligible", p("general", "1986-07-01")),
    5: g("cw", "eligible", p("general", "2008-07-01")),
    6: g("cw", "not_eligible", p("general", "2008-07-02")),
    7: g("cw", "eligible", p("ews", "1996-07-02"), cutoff="1996-07-02"),
    8: g("cw", "eligible", p("obc", "1993-07-02"), cutoff="1993-07-02"),
    9: g("cw", "eligible", p("sc", "1991-07-02"), cutoff="1991-07-02"),
    10: g("cw", "eligible", p("st", "1991-07-02"), cutoff="1991-07-02"),
    11: g("cw", "conditional", p("obc", "1993-07-01")),
    12: g("cw", "conditional", p("sc", "1991-07-01")),
    13: g("cw", "conditional", p("sc", "1981-07-02")),
    14: g("cw", "not_eligible", p("sc", "1981-07-01")),
    15: g("cw", "eligible", p("general", "1986-07-02", **pw("HH")), cutoff="1986-07-02"),
    16: g("cw", "eligible", p("obc", "1983-07-02", **pw("HH")), cutoff="1983-07-02"),
    17: g("cw", "eligible", p("sc", "1981-07-02", **pw("HH")), cutoff="1981-07-02"),
    18: g("cw", "conditional", p("general", "1986-07-01", **pw("HH"))),
    19: g("cw", "not_eligible", p("general", "1985-07-02", **pw("B"))),
    20: g("bridge", "not_eligible", p("general", "1985-07-02", **pw("HH"))),
    21: g("cw", "conditional", p("general", "1987-07-02", esm=True, reservations={"esm_service_years": 15})),
    22: g("cw", "eligible", p("general", "2000-01-01", profile={"nationality": None, "nationality_status": "nepal"})),
    23: g("cw", "not_eligible",
        p("general", "2000-01-01", profile={"nationality": None, "nationality_status": "tibetan_refugee_pre_1962"})),
    24: g("cw", "eligible", p("general", "2000-01-01", X_ON)),
    25: g("cw", "not_eligible", p("general", "2000-01-01", X_LATE)),
    26: g("cw", "not_eligible", p("general", "2000-01-01", X_AWAIT)),
    27: g("bridge", "conditional", p("ews", "1996-07-01")),
    28: g("gr1-signal", "eligible", p("general", "1993-07-02", BSC), cutoff="1993-07-02"),
    29: g("gr1-signal", "conditional", p("general", "1993-07-01", BSC)),
    30: g("gr1-signal", "not_eligible", p("general", "1986-07-01", BSC)),
    31: g("gr1-signal", "eligible", p("sc", "1988-07-02", BSC), cutoff="1988-07-02"),
    32: g("gr1-signal", "eligible", p("general", "2000-01-01", DIP)),
    33: g("gr1-signal", "not_eligible", p("general", "2000-01-01", BTECH)),
    34: g("gr1-signal", "not_eligible", p("general", "2000-01-01")),
    35: g("cw", "not_eligible", p("general", "2000-01-01", BTECH, certifications=())),
    36: g("cw", "not_eligible", p("general", "2000-01-01", certifications=("ITI Electrician",))),
    37: g("electrical-gs", "eligible", p("general", "2000-01-01", certifications=("ITI Electrician",))),
    38: g("welder-pu-ws", "eligible",
        p("general", "2000-01-01", certifications=("Act Apprenticeship Welder (Gas and Electric)",))),
    39: g("snt", "eligible",
        p("general", "2000-01-01", ed("12th", "Class 12", "Science (PCM)", pct=60), certifications=())),
    40: g("snt", "not_eligible",
        p("general", "2000-01-01", ed("12th", "Class 12", "Commerce", pct=60), certifications=())),
    41: g("snt", "not_eligible", p("general", "1985-06-01", certifications=("ITI Wireman",), **pw("HH"))),
    42: g("fitter-ol", "eligible", p("general", "1986-07-02", **pw("B"))),
    43: g("crane-driver", "eligible", p("general", "2000-01-01", certifications=("ITI Crane Operator",))),
}}
