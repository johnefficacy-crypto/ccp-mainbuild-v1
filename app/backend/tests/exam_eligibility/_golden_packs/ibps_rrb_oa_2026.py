"""Golden profiles: IBPS RRB Office Assistant 2026 (CRP RRBs-XV) (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/national-ibps-rrb-office-assistant/2026.report.md``
"Test profiles". Rows 1-56 are generated: an eligible (earliest DOB) and a
conditional (one day earlier: only the widow relaxation, which
needs the gender, could admit them) General graduate for each RRB stream, in the
pack's stream order, who studied the RRB's language where the stream has one.
Rows 57 onward are written out.
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import GRAD, g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-ibps-rrb-office-assistant/2026"
RRBS = (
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


def _cand(category, dob, *education, lang="hindi", **kw):
    return person(category, dob, *(education or (BA,)), languages=_studied(lang), **kw)


GOLDEN: dict = {PACK: {}}
_n = 0
for _key, _lang in RRBS:
    _n += 1
    GOLDEN[PACK][_n] = g(_key, "eligible", _cand("general", "1998-09-02", lang=_lang), cutoff="1998-09-02")
    _n += 1
    GOLDEN[PACK][_n] = g(_key, "conditional", _cand("general", "1998-09-01", lang=_lang))

_PWD = {"reservations": {"pwd_type": "OL"}}
B = "bihar"
GOLDEN[PACK].update({
    57: g(B, "eligible", _cand("general", "2008-09-01")),
    58: g(B, "not_eligible", _cand("general", "2008-09-02")),
    59: g(B, "eligible", _cand("obc", "1995-09-02"), cutoff="1995-09-02"),
    60: g(B, "conditional", _cand("obc", "1995-09-01")),
    61: g(B, "eligible", _cand("sc", "1993-09-02"), cutoff="1993-09-02"),
    62: g(B, "conditional", _cand("st", "1993-09-01")),
    63: g(B, "conditional", _cand("ews", "1998-09-01")),
    64: g(B, "eligible", _cand("general", "1988-09-02", pwbd=True, **_PWD), cutoff="1988-09-02"),
    65: g(B, "eligible", _cand("obc", "1985-09-02", pwbd=True, **_PWD), cutoff="1985-09-02"),
    66: g(B, "eligible", _cand("sc", "1983-09-02", pwbd=True, **_PWD), cutoff="1983-09-02"),
    67: g(B, "conditional", _cand("st", "1983-09-01", pwbd=True, **_PWD)),
    68: g(B, "conditional", _cand("general", "1992-01-01", pwbd=True, reservations={"pwd_type": "OAL"})),
    69: g(B, "conditional", _cand("general", "1988-09-02", pwbd=True)),
    70: g(B, "conditional", _cand("general", "1992-01-01", esm=True)),
    71: g(B, "conditional", _cand("general", "1992-01-01", profile={"gender": "female", "marital_status": "widowed"})),
    72: g(B, "not_eligible", _cand("general", "2002-01-01", ed(GRAD, "B.Com", "Commerce", awaited=True))),
    73: g(B, "not_eligible", _cand("general", "2002-01-01", ed(GRAD, "B.Com", "Commerce", declared="2026-09-22"))),
    74: g(B, "eligible", _cand("general", "2002-01-01", ed(GRAD, "B.Com", "Commerce", declared="2026-09-21"))),
    75: g(B, "not_eligible", _cand("general", "2006-01-01", ed("12th", "Class 12", pct=88))),
    76: g("maharashtra", "conditional", _cand("general", "2000-01-01", lang=None)),
    77: g(B, "eligible", _cand("general", "2000-01-01", profile={"nationality": None, "nationality_status": "nepal"})),
    78: g(B, "conditional", _cand("general", "2000-01-01", profile={"nationality": None})),
})

# ELIG-AUDIT-1: relaxation stacking pinned at the notice's stated ceilings.
GOLDEN[PACK].update({
    79: g(B, "conditional", _cand("sc", "1986-09-02", profile={"gender": "female"})),
    80: g(B, "not_eligible", _cand("sc", "1986-09-01", profile={"gender": "female"})),
})
