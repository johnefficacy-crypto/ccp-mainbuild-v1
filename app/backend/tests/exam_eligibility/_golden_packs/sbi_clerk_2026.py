"""Golden profiles: SBI Junior Associates (Clerk) 2026 (ELIG-PACK-WAVE, wave 3).

One entry per row of
``workbench/eligibility/packs/national-sbi-clerk-junior-associate/2026.report.md``
"Test profiles". Rows 1-48 are generated: an eligible (earliest DOB) and a
conditional (one day earlier: only the widow relaxation, which
needs the gender, could admit them) General graduate for each State/UT stream, in
the pack's stream order, who knows the State's language where the stream has
one. Rows 49 onward are written out.
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import GRAD, g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-sbi-clerk-junior-associate/2026"
STREAMS = (
    ("andaman-nicobar", None), ("arunachal-pradesh", "english"), ("assam", None), ("chhattisgarh", "hindi"),
    ("goa", "konkani"), ("gujarat", "gujarati"), ("himachal-pradesh", "hindi"), ("jammu-kashmir", None),
    ("karnataka", "kannada"), ("ladakh", None), ("madhya-pradesh", "hindi"), ("maharashtra", "marathi"),
    ("manipur", None), ("meghalaya", None), ("mizoram", None), ("nagaland", "english"),
    ("odisha", "odia"), ("rajasthan", "hindi"), ("sikkim", None), ("tamil-nadu", "tamil"),
    ("telangana", None), ("tripura", None), ("uttar-pradesh", None), ("west-bengal", None),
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
    GOLDEN[PACK][_n] = g(_key, "eligible", _cand("general", "1998-04-02", lang=_lang), cutoff="1998-04-02")
    _n += 1
    GOLDEN[PACK][_n] = g(_key, "conditional", _cand("general", "1998-04-01", lang=_lang))

_PWBD = {"reservations": {"pwd_type": "OL"}}
_H = "hindi"
GOLDEN[PACK].update({
    49: g("rajasthan", "eligible", _cand("general", "2006-04-01", lang=_H)),
    50: g("rajasthan", "not_eligible", _cand("general", "2006-04-02", lang=_H)),
    51: g("rajasthan", "eligible", _cand("obc", "1995-04-02", lang=_H), cutoff="1995-04-02"),
    52: g("rajasthan", "conditional", _cand("obc", "1995-04-01", lang=_H)),
    53: g("rajasthan", "eligible", _cand("sc", "1993-04-02", lang=_H), cutoff="1993-04-02"),
    54: g("rajasthan", "conditional", _cand("st", "1993-04-01", lang=_H)),
    55: g("rajasthan", "conditional", _cand("ews", "1998-04-01", lang=_H)),
    56: g("rajasthan", "eligible", _cand("general", "1988-04-02", lang=_H, pwbd=True, **_PWBD), cutoff="1988-04-02"),
    57: g("rajasthan", "eligible", _cand("obc", "1985-04-02", lang=_H, pwbd=True, **_PWBD), cutoff="1985-04-02"),
    58: g("rajasthan", "eligible", _cand("sc", "1983-04-02", lang=_H, pwbd=True, **_PWBD), cutoff="1983-04-02"),
    59: g("rajasthan", "conditional", _cand("st", "1983-04-01", lang=_H, pwbd=True, **_PWBD)),
    60: g("rajasthan", "conditional", _cand("general", "1988-04-02", lang=_H, pwbd=True)),
    61: g("rajasthan", "conditional", _cand("general", "1992-01-01", lang=_H, esm=True)),
    62: g("rajasthan", "conditional", _cand("general", "1992-01-01", lang=_H, profile={"gender": "female", "marital_status": "widowed"})),
    63: g("rajasthan", "conditional", _cand("general", "2004-01-01", ed(GRAD, "B.Com", "Commerce", awaited=True), lang=_H)),
    64: g("rajasthan", "not_eligible", _cand("general", "2004-01-01", ed(GRAD, "B.Com", "Commerce", declared="2027-01-01"), lang=_H)),
    65: g("rajasthan", "eligible", _cand("general", "2004-01-01", ed(GRAD, "B.Com", "Commerce", declared="2026-12-31"), lang=_H)),
    66: g("rajasthan", "not_eligible", _cand("general", "2005-01-01", ed("12th", "Class 12", pct=88), lang=_H)),
    67: g("maharashtra", "conditional", _cand("general", "2000-01-01")),
    68: g("maharashtra", "not_eligible", person("general", "2000-01-01", BA, languages=_speaks("marathi", write=False))),
    69: g("chhattisgarh", "conditional", _cand("general", "2000-01-01", lang="odia")),
    70: g("rajasthan", "not_eligible", _cand("general", "2000-01-01", lang=_H, profile={"nationality": None, "nationality_status": "nepal"})),
    71: g("rajasthan", "conditional", _cand("general", "2000-01-01", lang=_H, profile={"nationality": None})),
    72: g("rajasthan", "conditional", _cand("obc", "1995-04-02", lang=_H, reservations={"sub_category": "creamy_layer"})),
    73: g("west-bengal", "eligible", _cand("general", "2000-01-01")),
})

# ELIG-AUDIT-1: relaxation stacking pinned at the notice's stated ceilings.
GOLDEN[PACK].update({
    74: g("rajasthan", "conditional", _cand("sc", "1986-04-02", lang=_H, profile={"gender": "female"})),
    75: g("rajasthan", "not_eligible", _cand("sc", "1986-04-01", lang=_H, profile={"gender": "female"})),
    76: g("rajasthan", "conditional", _cand("sc", "1992-04-02", lang=_H, profile={"gender": "male"})),
    77: g("rajasthan", "not_eligible", _cand("sc", "1992-04-01", lang=_H, profile={"gender": "male"})),
})
