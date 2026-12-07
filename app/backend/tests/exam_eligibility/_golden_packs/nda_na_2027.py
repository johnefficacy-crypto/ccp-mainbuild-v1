"""Golden profiles: UPSC NDA & NA 2027 (I) (ELIG-PACK-WAVE).

One entry per row of ``workbench/eligibility/packs/national-upsc-national-defence-academy-naval-academy-nda-na/2027.report.md``
"Test profiles". Every candidate is General (the notice has no category
provision), male unless stated, and unmarried unless stated.
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import g
from tests.exam_eligibility._pack_harness import ed, person

TWELFTH = "12th"


def _xii(*subjects, awaited=False):
    return ed(TWELFTH, "Class 12", subjects=list(subjects) if subjects else None, pct=70, awaited=awaited)


def _cadet(dob, *education, gender="male", marital="unmarried", **kw):
    prof = {"gender": gender, "marital_status": marital}
    prof.update(kw.pop("profile", {}))
    return person("general", dob, *education, profile=prof, **kw)


PCM = ("physics", "chemistry", "mathematics")
PCB = ("physics", "chemistry", "biology")

GOLDEN = {"national-upsc-national-defence-academy-naval-academy-nda-na/2027": {
    1: g("army", "eligible", _cadet("2008-07-01", _xii("commerce", "economics", "english")), cutoff="2008-07-01"),
    2: g("army", "not_eligible", _cadet("2008-06-30", _xii("commerce", "economics", "english"))),
    3: g("army", "eligible", _cadet("2011-07-01", _xii("history", "english"))),
    4: g("army", "not_eligible", _cadet("2011-07-02", _xii("history", "english"))),
    5: g("army", "not_eligible", _cadet("2009-05-01", _xii("history", "english"), marital="married")),
    6: g("army", "conditional", _cadet("2009-05-01", _xii("history", "english"), marital=None)),
    7: g("army", "eligible", _cadet("2009-05-01", _xii("history", "english"), gender="female")),
    8: g("army", "conditional", _cadet("2009-05-01", _xii(awaited=True))),
    9: g("navy", "eligible", _cadet("2009-05-01", _xii(*PCM))),
    10: g("navy", "not_eligible", _cadet("2009-05-01", _xii(*PCB))),
    11: g("navy", "conditional", _cadet("2009-05-01", _xii())),
    12: g("air-force-flying", "eligible", _cadet("2009-05-01", _xii(*PCM), gender="female")),
    13: g("air-force-flying", "not_eligible", _cadet("2009-05-01", _xii("physics", "mathematics", "english"))),
    14: g("air-force-ground-tech", "eligible", _cadet("2009-05-01", _xii(*PCM))),
    15: g("air-force-ground-tech", "not_eligible", _cadet("2009-05-01", _xii(*PCB))),
    16: g("air-force-ground-non-tech", "eligible", _cadet("2009-05-01", _xii(*PCM))),
    17: g("air-force-ground-non-tech", "not_eligible", _cadet("2009-05-01", _xii("commerce", "mathematics", "english"))),
    18: g("naval-academy", "eligible", _cadet("2009-05-01", _xii(*PCM))),
    19: g("naval-academy", "not_eligible", _cadet("2009-05-01", _xii(*PCB))),
    20: g("army", "eligible", _cadet("2009-05-01", _xii("history", "english"), profile={"nationality": None, "nationality_status": "nepal"})),
    21: g("army", "not_eligible", _cadet("2009-05-01", _xii("history", "english"), profile={"nationality": None, "nationality_status": "bhutan"})),
    22: g("army", "conditional", _cadet("2009-05-01", _xii("history", "english"), profile={"nationality": None})),
    23: g("army", "not_eligible", _cadet("2009-05-01", ed("10th", "Class 10", pct=80))),
}}
