"""Golden profiles: RBI Assistant - Panel Year 2025 (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/national-rbi-assistant/2025.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import GRAD, g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-rbi-assistant/2025"
BCOM = ed(GRAD, "B.Com.", "Commerce", pct=55, declared="2025-06-30")
LANG = {"ahmedabad": "gujarati", "bengaluru": "kannada", "bhopal": "hindi", "bhubaneswar": "odia",
        "chennai": "tamil", "hyderabad": "telugu", "jaipur": "hindi", "kanpur-lucknow": "hindi",
        "new-delhi": "hindi", "thiruvananthapuram": "malayalam"}
OFFICES = ["ahmedabad", "bengaluru", "bhopal", "bhubaneswar", "chandigarh", "chennai", "guwahati", "hyderabad",
           "jaipur", "jammu", "kanpur-lucknow", "kolkata", "mumbai", "nagpur", "new-delhi", "patna",
           "thiruvananthapuram"]


def speaks(*langs):
    return [{"language": x, "can_read": True, "can_write": True, "can_speak": True} for x in langs]


def p(category, dob, *edu, **kw):
    return person(category, dob, *(edu or (BCOM,)), **kw)


def pw(category, dob, kind="LV", *edu):
    return p(category, dob, *edu, pwbd=True, reservations={"pwd_type": kind})


def b(pct):
    return ed(GRAD, "B.A.", "History", pct=pct, declared="2025-06-30")


MU = "mumbai"
_BASE = [
    g(MU, "eligible", p("general", "1998-02-02"), cutoff="1998-02-02"),
    g(MU, "conditional", p("general", "1998-02-01")),
    g(MU, "eligible", p("general", "2006-02-01")),
    g(MU, "not_eligible", p("general", "2006-02-02")),
    g(MU, "conditional", p("ews", "1998-02-01")),
    g(MU, "eligible", p("obc", "1995-02-02"), cutoff="1995-02-02"),
    g(MU, "conditional", p("obc", "1995-02-01")),
    g(MU, "eligible", p("sc", "1993-02-02"), cutoff="1993-02-02"),
    g(MU, "conditional", p("st", "1993-02-01")),
    g("ahmedabad", "conditional", p("sc", "1993-02-02", languages=speaks("gujarati"))),
    g("chandigarh", "conditional", p("st", "1993-02-02")),
    g(MU, "eligible", pw("general", "1988-02-02"), cutoff="1988-02-02"),
    g(MU, "conditional", pw("general", "1988-02-01")),
    g(MU, "eligible", pw("ews", "1988-02-02", "OL"), cutoff="1988-02-02"),
    g(MU, "eligible", pw("obc", "1985-02-02", "SLD"), cutoff="1985-02-02"),
    g(MU, "eligible", pw("sc", "1983-02-02", "HH"), cutoff="1983-02-02"),
    g(MU, "conditional", pw("st", "1983-02-01", "B")),
    g("jammu", "not_eligible", pw("general", "1988-02-02")),
    g(MU, "conditional", p("general", "1988-02-02", pwbd=True)),
    g(MU, "conditional", p("general", "1990-01-01", esm=True)),
    g(MU, "not_eligible", p("general", "2000-01-01", b(49.99))),
    g(MU, "eligible", p("general", "2000-01-01", b(50))),
    g(MU, "eligible", p("sc", "2000-01-01", b(45))),
    g("ahmedabad", "not_eligible", p("sc", "2000-01-01", b(45), languages=speaks("gujarati"))),
    g(MU, "eligible", pw("general", "2000-01-01", "LV", b(45))),
    g("jammu", "not_eligible", pw("general", "2000-01-01", "LV", b(45))),
    g(MU, "not_eligible", p("general", "2000-01-01", ed("12th", "Class 12", declared="2019-05-30"))),
    g("ahmedabad", "conditional", p("general", "2000-01-01", languages=speaks("hindi"))),
    g("ahmedabad", "conditional", p("general", "2000-01-01")),
    g(MU, "eligible", p("general", "2000-01-01", profile={"nationality_status": "nepal"})),
    g(MU, "not_eligible", p("general", "2000-01-01", ed(GRAD, "B.Com.", "Commerce", awaited=True))),
    g(MU, "not_eligible", p("general", "2000-01-01", ed(GRAD, "B.Com.", "Commerce", pct=60, declared="2026-02-02"))),
]
_PER_OFFICE = []
for _o in OFFICES:
    _l = speaks(LANG[_o]) if _o in LANG else None
    _PER_OFFICE.append(g(_o, "eligible", p("general", "2002-01-01", languages=_l)))
    _PER_OFFICE.append(g(_o, "conditional", p("general", "1997-01-01", languages=_l)))
GOLDEN = {PACK: dict(enumerate(_BASE + _PER_OFFICE, start=1))}
GOLDEN[PACK][67] = g(MU, "not_eligible", p("general", "2000-01-01", ed("10th", "Class 10", declared="2005-03-30"), esm=True,
                                           reservations={"esm_service_years": 17, "esm_release_mode": "completed_term"}))
GOLDEN[PACK][68] = g(MU, "eligible", p("general", "2000-01-01", ed(GRAD, "B.A.", "History", pct=42, declared="2024-06-30"), esm=True,
                                       reservations={"esm_service_years": 17, "esm_release_mode": "completed_term"}))

# ELIG-AUDIT-1: relaxation stacking pinned at the notice's stated ceilings.
GOLDEN[PACK].update({
    69: g(MU, "conditional", p("sc", "1986-02-02", profile={"gender": "female"})),
    70: g(MU, "not_eligible", p("sc", "1986-02-01", profile={"gender": "female"})),
})
