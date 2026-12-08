"""Golden profiles: IBPS Clerk 2026 (CRP CSA-XVI) (ELIG-PACK-WAVE).

One entry per row of ``workbench/eligibility/packs/national-ibps-clerk/2026.report.md``
"Test profiles". Rows 1-74 are generated: an eligible (earliest DOB) and a
conditional (one day earlier: only the widow relaxation, which
needs the gender, could admit them) General graduate for each State/UT stream, in
the pack's stream order, who knows the State's language where the stream has
one. Rows 75 onward are written out.
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import GRAD, g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-ibps-clerk/2026"
STREAMS = (
    ("andaman-nicobar", None), ("andhra-pradesh", None), ("arunachal-pradesh", "english"), ("assam", None),
    ("bihar", None), ("chandigarh", None), ("chhattisgarh", "hindi"), ("dadra-nagar-haveli", "gujarati"),
    ("daman-diu", "gujarati"), ("delhi", "hindi"), ("goa", "konkani"), ("gujarat", "gujarati"),
    ("haryana", None), ("himachal-pradesh", "hindi"), ("jammu-kashmir", None), ("jharkhand", None),
    ("karnataka", "kannada"), ("kerala", "malayalam"), ("ladakh", None), ("lakshadweep", "malayalam"),
    ("madhya-pradesh", "hindi"), ("maharashtra", "marathi"), ("manipur", None), ("meghalaya", None),
    ("mizoram", None), ("nagaland", "english"), ("odisha", "odia"), ("puducherry", "tamil"),
    ("punjab", None), ("rajasthan", "hindi"), ("sikkim", None), ("tamil-nadu", "tamil"),
    ("telangana", None), ("tripura", None), ("uttar-pradesh", None), ("uttarakhand", "hindi"),
    ("west-bengal", None),
)
BA = ed(GRAD, "B.A.", "History", declared="2025-06-30")


def _speaks(lang, *, write=True):
    return ({"language": lang, "can_read": True, "can_write": write, "can_speak": True},) if lang else ()


def _cand(category, dob, *education, lang=None, **kw):
    return person(category, dob, *(education or (BA,)), languages=_speaks(lang), **kw)


GOLDEN: dict = {PACK: {}}
_n = 0
for _key, _lang in STREAMS:
    _n += 1
    GOLDEN[PACK][_n] = g(_key, "eligible", _cand("general", "1998-08-02", lang=_lang), cutoff="1998-08-02")
    _n += 1
    GOLDEN[PACK][_n] = g(_key, "conditional", _cand("general", "1998-08-01", lang=_lang))

_PWBD = {"reservations": {"pwd_type": "OL"}}
GOLDEN[PACK].update({
    75: g("delhi", "eligible", _cand("general", "2006-08-01", lang="hindi")),
    76: g("delhi", "not_eligible", _cand("general", "2006-08-02", lang="hindi")),
    77: g("delhi", "eligible", _cand("obc", "1995-08-02", lang="hindi"), cutoff="1995-08-02"),
    78: g("delhi", "conditional", _cand("obc", "1995-08-01", lang="hindi")),
    79: g("delhi", "eligible", _cand("sc", "1993-08-02", lang="hindi"), cutoff="1993-08-02"),
    80: g("delhi", "conditional", _cand("st", "1993-08-01", lang="hindi")),
    81: g("delhi", "conditional", _cand("ews", "1998-08-01", lang="hindi")),
    82: g("delhi", "eligible", _cand("general", "1988-08-02", lang="hindi", pwbd=True, **_PWBD), cutoff="1988-08-02"),
    83: g("delhi", "eligible", _cand("obc", "1985-08-02", lang="hindi", pwbd=True, **_PWBD), cutoff="1985-08-02"),
    84: g("delhi", "eligible", _cand("sc", "1983-08-02", lang="hindi", pwbd=True, **_PWBD), cutoff="1983-08-02"),
    85: g("delhi", "conditional", _cand("st", "1983-08-01", lang="hindi", pwbd=True, **_PWBD)),
    86: g("delhi", "conditional", _cand("general", "1988-08-02", lang="hindi", pwbd=True)),
    87: g("delhi", "conditional", _cand("general", "1992-01-01", lang="hindi", esm=True)),
    88: g("delhi", "conditional", _cand("general", "1992-01-01", lang="hindi", profile={"gender": "female", "marital_status": "widowed"})),
    89: g("delhi", "not_eligible", _cand("general", "2002-01-01", ed(GRAD, "B.Com", "Commerce", awaited=True), lang="hindi")),
    90: g("delhi", "not_eligible", _cand("general", "2002-01-01", ed(GRAD, "B.Com", "Commerce", declared="2026-08-22"), lang="hindi")),
    91: g("delhi", "eligible", _cand("general", "2002-01-01", ed(GRAD, "B.Com", "Commerce", declared="2026-08-21"), lang="hindi")),
    92: g("delhi", "not_eligible", _cand("general", "2005-01-01", ed("12th", "Class 12", pct=88), lang="hindi")),
    93: g("maharashtra", "conditional", _cand("general", "2000-01-01")),
    94: g("maharashtra", "not_eligible", person("general", "2000-01-01", BA, languages=_speaks("marathi", write=False))),
    95: g("bihar", "eligible", _cand("general", "2000-01-01", profile={"nationality": None, "nationality_status": "bhutan"})),
    96: g("bihar", "conditional", _cand("general", "2000-01-01", profile={"nationality": None})),
})

# ELIG-AUDIT-1: relaxation stacking pinned at the notice's stated ceilings.
GOLDEN[PACK].update({
    97: g("delhi", "conditional", _cand("sc", "1986-08-02", lang="hindi", profile={"gender": "female"})),
    98: g("delhi", "not_eligible", _cand("sc", "1986-08-01", lang="hindi", profile={"gender": "female"})),
    99: g("delhi", "conditional", _cand("obc", "1988-08-02", lang="hindi", profile={"gender": "female"})),
    100: g("delhi", "not_eligible", _cand("obc", "1988-08-01", lang="hindi", profile={"gender": "female"})),
})
