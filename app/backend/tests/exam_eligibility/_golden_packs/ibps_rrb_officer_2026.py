"""Golden profiles: IBPS RRB Officer 2026 (CRP RRBs-XV) (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/national-ibps-rrb-officer-scale-i-ii-iii/2026.report.md``
"Test profiles". Rows 1-56 are generated: an eligible (earliest DOB) and a
not-eligible (one day earlier) General graduate for each Officer Scale I
stream, in the pack's stream order, who studied the RRB's language where the
stream has one. Rows 57 onward are written out.
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import GRAD, PG, g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-ibps-rrb-officer-scale-i-ii-iii/2026"
SCALE_1 = (
    ("andhra-pradesh", "telugu"), ("arunachal-pradesh", "english"), ("assam", None), ("bihar", "hindi"),
    ("chhattisgarh", "hindi"), ("gujarat", "gujarati"), ("haryana", "hindi"), ("himachal-pradesh", "hindi"),
    ("jammu-kashmir", None), ("jharkhand", "hindi"), ("karnataka", "kannada"), ("kerala", "malayalam"),
    ("madhya-pradesh", "hindi"), ("maharashtra", "marathi"), ("manipur", "manipuri"), ("meghalaya", None),
    ("mizoram", None), ("nagaland", "english"), ("odisha", "odia"), ("puducherry", None),
    ("punjab", "punjabi"), ("rajasthan", "hindi"), ("tamil-nadu", "tamil"), ("telangana", None),
    ("tripura", None), ("uttar-pradesh", None), ("uttarakhand", None), ("west-bengal", None),
)
BA = ed(GRAD, "B.A.", "History", declared="2025-06-30")


def _studied(lang):
    return ({"language": lang, "studied_at_level": "class_10"},) if lang else ()


def _s1(category, dob, *education, lang="hindi", **kw):
    return person(category, dob, *(education or (BA,)), languages=_studied(lang), **kw)


def _job(etype, start, *, role="officer", org="scb", end=None):
    return {"experience_type": etype, "role_level": role, "employment_basis": "permanent",
            "organisation_kind": org, "start_date": start, "end_date": end, "years_experience": None}


BCOM60 = ed(GRAD, "B.Com", "Commerce", pct=60, declared="2018-06-30")
BANKER = (_job("lending_credit", "2019-01-01"),)

GOLDEN: dict = {PACK: {}}
_n = 0
for _key, _lang in SCALE_1:
    _n += 1
    GOLDEN[PACK][_n] = g(f"scale-1-{_key}", "eligible", _s1("general", "1996-09-02", lang=_lang), cutoff="1996-09-02")
    _n += 1
    GOLDEN[PACK][_n] = g(f"scale-1-{_key}", "not_eligible", _s1("general", "1996-09-01", lang=_lang))

_LV = {"reservations": {"pwd_type": "LV"}}
B = "scale-1-bihar"
GOLDEN[PACK].update({
    57: g(B, "eligible", _s1("general", "2008-09-01")),
    58: g(B, "not_eligible", _s1("general", "2008-09-02")),
    59: g(B, "eligible", _s1("obc", "1993-09-02"), cutoff="1993-09-02"),
    60: g(B, "not_eligible", _s1("obc", "1993-09-01")),
    61: g(B, "eligible", _s1("sc", "1991-09-02"), cutoff="1991-09-02"),
    62: g(B, "not_eligible", _s1("st", "1991-09-01")),
    63: g(B, "not_eligible", _s1("ews", "1996-09-01")),
    64: g(B, "eligible", _s1("general", "1986-09-02", pwbd=True, **_LV), cutoff="1986-09-02"),
    65: g(B, "eligible", _s1("obc", "1983-09-02", pwbd=True, **_LV), cutoff="1983-09-02"),
    66: g(B, "eligible", _s1("sc", "1981-09-02", pwbd=True, **_LV), cutoff="1981-09-02"),
    67: g(B, "not_eligible", _s1("st", "1981-09-01", pwbd=True, **_LV)),
    68: g(B, "not_eligible", _s1("general", "1990-01-01", pwbd=True, reservations={"pwd_type": "D"})),
    69: g(B, "eligible", _s1("general", "1991-09-02", esm=True,
                             reservations={"esm_service_years": 6, "esm_release_mode": "completed_term"}),
          cutoff="1991-09-02"),
    70: g(B, "not_eligible", _s1("general", "1991-09-02", esm=True,
                                 reservations={"esm_service_years": 6, "esm_release_mode": "medical"})),
    71: g(B, "not_eligible", _s1("general", "2002-01-01", ed(GRAD, "B.Com", "Commerce", awaited=True))),
    72: g(B, "not_eligible", _s1("general", "2002-01-01", ed(GRAD, "B.Com", "Commerce", declared="2026-09-22"))),
    73: g(B, "eligible", _s1("general", "2002-01-01", ed(GRAD, "B.Com", "Commerce", declared="2026-09-21"))),
    74: g(B, "not_eligible", _s1("general", "2006-01-01", ed("12th", "Class 12", pct=88))),
    75: g("scale-1-maharashtra", "conditional", _s1("general", "2000-01-01", lang=None)),
    76: g(B, "eligible", _s1("general", "2000-01-01", profile={"nationality": None, "nationality_status": "bhutan"})),
    77: g(B, "conditional", _s1("general", "2000-01-01", profile={"nationality": None})),
    # Scale II General Banking Officer
    78: g("scale-2-gbo", "eligible", person("general", "1994-09-02", BCOM60, experience=BANKER), cutoff="1994-09-02"),
    79: g("scale-2-gbo", "not_eligible", person("general", "1994-09-01", BCOM60, experience=BANKER)),
    80: g("scale-2-gbo", "eligible", person("obc", "1991-09-02", BCOM60, experience=BANKER), cutoff="1991-09-02"),
    81: g("scale-2-gbo", "not_eligible", person("general", "1998-01-01", ed(GRAD, "B.Com", "Commerce", pct=49, declared="2018-06-30"), experience=BANKER)),
    82: g("scale-2-gbo", "not_eligible", person("general", "1998-01-01", BCOM60, experience=(_job("lending_credit", "2019-01-01", role="clerical"),))),
    83: g("scale-2-gbo", "not_eligible", person("general", "1998-01-01", BCOM60, experience=(_job("lending_credit", "2025-03-01"),))),
    84: g("scale-2-gbo", "not_eligible", person("general", "1998-01-01", BCOM60)),
    # Scale II specialists
    85: g("scale-2-it", "eligible", person("general", "1998-01-01", ed(GRAD, "B.Tech", "Computer Science", pct=70, declared="2020-06-30"),
                                           experience=(_job("web_app_dev", "2020-08-01", org="private"),))),
    86: g("scale-2-it", "not_eligible", person("general", "1998-01-01", BCOM60, experience=(_job("web_app_dev", "2020-08-01", org="private"),))),
    87: g("scale-2-it", "not_eligible", person("general", "1998-01-01", ed(GRAD, "B.Tech", "Computer Science", pct=70, declared="2020-06-30"))),
    88: g("scale-2-ca", "eligible", person("ews", "1997-01-01", BCOM60, certifications=("CA",))),
    89: g("scale-2-ca", "not_eligible", person("ews", "1997-01-01", BCOM60, certifications=("CFA",))),
    90: g("scale-2-law", "eligible", person("obc", "1996-01-01", ed(GRAD, "LL.B.", "Law", pct=61, declared="2020-06-30"),
                                            experience=(_job("advocate_practice", "2021-01-01", role="other", org="court_tribunal"),))),
    91: g("scale-2-law", "eligible", person("obc", "1996-01-01", ed(GRAD, "LL.B.", "Law", pct=61, declared="2020-06-30"),
                                            experience=(_job("legal_law_officer", "2022-01-01"),))),
    92: g("scale-2-law", "not_eligible", person("obc", "1996-01-01", ed(GRAD, "LL.B.", "Law", pct=45, declared="2020-06-30"),
                                                experience=(_job("advocate_practice", "2021-01-01", role="other", org="court_tribunal"),))),
    93: g("scale-2-treasury", "eligible", person("general", "1996-01-01", BCOM60, ed(PG, "MBA", "Finance", pct=65, declared="2022-06-30"),
                                                 experience=(_job("treasury", "2023-01-01"),))),
    94: g("scale-2-treasury", "eligible", person("general", "1996-01-01", BCOM60, certifications=("CA",),
                                                 experience=(_job("treasury", "2023-01-01"),))),
    95: g("scale-2-treasury", "not_eligible", person("general", "1996-01-01", BCOM60, ed(PG, "MBA", "Marketing", pct=65, declared="2022-06-30"),
                                                     experience=(_job("treasury", "2023-01-01"),))),
    96: g("scale-2-marketing", "eligible", person("st", "1996-01-01", BCOM60, ed(PG, "MBA", "Marketing", pct=65, declared="2022-06-30"))),
    97: g("scale-2-marketing", "not_eligible", person("st", "1996-01-01", BCOM60, ed(PG, "MBA", "Finance", pct=65, declared="2022-06-30"))),
    98: g("scale-2-agriculture", "eligible", person("sc", "1996-01-01", ed(GRAD, "B.Sc.", "Agriculture", pct=58, declared="2020-06-30"))),
    99: g("scale-2-agriculture", "not_eligible", person("sc", "1996-01-01", ed(GRAD, "B.Sc.", "Physics", pct=58, declared="2020-06-30"))),
    # Scale III
    100: g("scale-3", "eligible", person("general", "1986-09-02", BCOM60, experience=(_job("lending_credit", "2020-08-01"),)), cutoff="1986-09-02"),
    101: g("scale-3", "not_eligible", person("general", "1986-09-01", BCOM60, experience=(_job("lending_credit", "2020-08-01"),))),
    102: g("scale-3", "eligible", person("general", "2005-09-01", BCOM60, experience=(_job("lending_credit", "2020-08-01"),))),
    103: g("scale-3", "not_eligible", person("general", "2005-09-02", BCOM60, experience=(_job("lending_credit", "2020-08-01"),))),
    104: g("scale-3", "not_eligible", person("general", "1990-01-01", BCOM60, experience=(_job("lending_credit", "2022-01-01"),))),
    105: g(B, "conditional", _s1("general", "1990-01-01", pwbd=True, reservations={"pwd_type": "c"})),
    106: g(B, "eligible", _s1("general", "1990-01-01", pwbd=True, reservations={"pwd_type": "OL"})),
})
