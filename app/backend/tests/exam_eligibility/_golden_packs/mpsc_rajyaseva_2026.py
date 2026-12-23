"""Golden profiles: MPSC Rajyaseva 2026 (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/maharashtra-mpsc-rajyaseva-maharashtra-civil-services/2026.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "maharashtra-mpsc-rajyaseva-maharashtra-civil-services/2026"
MARATHI = {"language": "marathi", "can_read": True, "can_write": True, "can_speak": True}
BA = ed("graduation", "B.A.", "History", pct=50, declared="2012-06-30")


def p(category, dob, *edu, state="MH", state_category=None, gender="male", languages=(MARATHI,), profile=None,
      reservations=None, **kw):
    own = {"domicile_state": state, "gender": gender, **(profile or {})}
    mine = state_category or {"general": "open"}.get(category, category)
    res = {"state_category": mine, **(reservations or {})}
    return person(category, dob, *(edu or (BA,)), profile=own, reservations=res, languages=languages, **kw)


def pw(code):
    return {"pwbd": True, "reservations": {"pwd_type": code}}


GOLDEN = {PACK: {
    1: g("dy-ceo-bdo", "eligible", p("general", "1988-04-02"), cutoff="1988-04-02"),
    2: g("dy-ceo-bdo", "conditional", p("general", "1988-04-01")),
    3: g("dy-ceo-bdo", "conditional", p("general", "1983-04-02")),
    4: g("dy-ceo-bdo", "not_eligible", p("general", "1983-04-01")),
    5: g("dy-ceo-bdo", "eligible", p("general", "2008-04-01")),
    6: g("dy-ceo-bdo", "not_eligible", p("general", "2008-04-02")),
    7: g("asst-bdo", "eligible", p("sc", "1983-04-02"), cutoff="1983-04-02"),
    8: g("asst-bdo", "eligible", p("st", "1983-04-02"), cutoff="1983-04-02"),
    9: g("asst-bdo", "eligible", p("obc", "1983-04-02", state_category="vj_a"), cutoff="1983-04-02"),
    10: g("asst-bdo", "eligible", p("obc", "1983-04-02", state_category="nt_b"), cutoff="1983-04-02"),
    11: g("asst-bdo", "eligible", p("obc", "1983-04-02", state_category="nt_c"), cutoff="1983-04-02"),
    12: g("asst-bdo", "eligible", p("obc", "1983-04-02", state_category="nt_d"), cutoff="1983-04-02"),
    13: g("asst-bdo", "eligible", p("obc", "1983-04-02", state_category="sbc"), cutoff="1983-04-02"),
    14: g("asst-bdo", "eligible", p("obc", "1983-04-02"), cutoff="1983-04-02"),
    15: g("asst-bdo", "eligible", p("general", "1983-04-02", state_category="sebc"), cutoff="1983-04-02"),
    16: g("asst-bdo", "eligible", p("ews", "1983-04-02"), cutoff="1983-04-02"),
    17: g("asst-bdo", "not_eligible", p("sc", "1983-04-01")),
    18: g("asst-bdo", "not_eligible", p("obc", "1983-04-01")),
    19: g("dy-ceo-bdo", "not_eligible", p("sc", "1988-04-01", state="KA")),
    20: g("dy-ceo-bdo", "eligible", p("sc", "1988-04-02", state="KA")),
    21: g("dy-ceo-bdo", "conditional", p("sc", "1985-01-01", state=None)),
    22: g("dy-ceo-bdo", "eligible", p("general", "1983-04-02", esm=True), cutoff="1983-04-02"),
    23: g("dy-ceo-bdo", "not_eligible", p("general", "1983-04-01", esm=True)),
    24: g("dy-ceo-bdo", "not_eligible", p("sc", "1983-04-01", esm=True)),
    25: g("dy-ceo-bdo", "eligible", p("general", "1981-04-02", **pw("OL")), cutoff="1981-04-02"),
    26: g("dy-ceo-bdo", "not_eligible", p("general", "1981-04-01", **pw("OL"))),
    27: g("dy-ceo-bdo", "not_eligible", p("sc", "1981-04-01", **pw("OL"))),
    28: g("dy-ceo-bdo", "conditional", p("general", "1981-04-02", pwbd=True)),
    29: g("dy-ceo-bdo", "not_eligible", p("general", "1981-04-02", state="GA", **pw("OL"))),
    30: g("dy-ceo-bdo", "conditional", p("general", "2004-01-01", ed("graduation", "B.A.", "History", awaited=True))),
    31: g("dy-ceo-bdo", "not_eligible", p("general", "2004-01-01", ed("12th", "HSC", "Arts", declared="2021-06-30"))),
    32: g("dy-ceo-bdo", "conditional", p("general", "2000-01-01", languages=())),
    33: g("dy-ceo-bdo", "not_eligible", p("general", "2000-01-01", languages=({**MARATHI, "can_write": False},))),
    34: g("dy-ceo-bdo", "not_eligible",
        p("general", "2000-01-01", profile={"nationality": None, "nationality_status": "nepal"})),
    35: g("asst-director-mfas", "eligible",
        p("general", "1998-01-01", ed("graduation", "B.Com", "Commerce", pct=55)), pct="55.00"),
    36: g("asst-director-mfas", "not_eligible",
        p("general", "1998-01-01", ed("graduation", "B.Com", "Commerce", pct="54.99"))),
    37: g("asst-director-mfas", "eligible", p("general", "1998-01-01", BA, certifications=("CA",))),
    38: g("asst-director-mfas", "eligible", p("general", "1998-01-01", BA, certifications=("CMA",))),
    39: g("asst-director-mfas", "eligible",
        p("general", "1998-01-01", ed("graduation", "B.Com", "Commerce", pct=50), ed("post_graduation", "M.Com", "Commerce", pct=50))),
    40: g("asst-director-mfas", "eligible",
        p("general", "1998-01-01", BA, ed("post_graduation", "MBA", "Finance", pct=60))),
    41: g("asst-director-mfas", "not_eligible",
        p("general", "1998-01-01", BA, ed("post_graduation", "MBA", "Marketing", pct=60))),
    42: g("asst-director-mfas", "not_eligible", p("general", "1998-01-01")),
    43: g("udyog-adhikari-technical", "eligible",
        p("general", "1988-01-21", ed("graduation", "B.E.", "Mechanical Engineering", pct=60)), cutoff="1988-01-21"),
    44: g("udyog-adhikari-technical", "conditional",
        p("general", "1988-01-20", ed("graduation", "B.E.", "Mechanical Engineering", pct=60))),
    45: g("udyog-adhikari-technical", "eligible",
        p("sc", "1983-01-21", ed("graduation", "B.E.", "Mechanical Engineering", pct=60)), cutoff="1983-01-21"),
    46: g("udyog-adhikari-technical", "eligible",
        p("general", "1998-01-01", ed("graduation", "B.Sc.", "Physics", pct=50))),
    47: g("udyog-adhikari-technical", "not_eligible",
        p("general", "1998-01-01", ed("graduation", "B.E.", "Civil Engineering", pct=70))),
    48: g("udyog-adhikari-technical", "not_eligible",
        p("general", "1998-01-01", ed("graduation", "B.A.", "Political Science", pct=70))),
    49: g("veterinary-officer", "eligible",
        p("general", "1996-01-01", ed("graduation", "B.V.Sc. & A.H.", "Veterinary Science", pct=60), certifications=("Maharashtra State Veterinary Council registration",))),
    50: g("veterinary-officer", "not_eligible",
        p("general", "1996-01-01", ed("graduation", "B.V.Sc. & A.H.", "Veterinary Science", pct=60))),
    51: g("veterinary-officer", "not_eligible",
        p("general", "1996-01-01", BA, certifications=("Maharashtra State Veterinary Council registration",))),
    52: g("veterinary-officer", "eligible",
        p("general", "1981-01-21", ed("graduation", "B.V.Sc. & A.H.", "Veterinary Science", pct=60), certifications=("Maharashtra State Veterinary Council registration",), **pw("DW"))),
    53: g("veterinary-officer", "not_eligible",
        p("general", "1981-01-21", ed("graduation", "B.V.Sc. & A.H.", "Veterinary Science", pct=60), certifications=("Maharashtra State Veterinary Council registration",), **pw("OL"))),
}}
