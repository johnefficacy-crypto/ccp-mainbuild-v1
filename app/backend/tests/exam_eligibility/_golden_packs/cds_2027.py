"""Golden profiles: UPSC CDS 2027 (I) (ELIG-PACK-WAVE).

One entry per row of ``workbench/eligibility/packs/national-upsc-combined-defence-services-cds/2027.report.md``
"Test profiles". Every candidate is General (the notice has no category
provision), male unless stated, unmarried unless stated, and a graduate.
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import GRAD, g
from tests.exam_eligibility._pack_harness import ed, person


def _xii(*subjects):
    return ed("12th", "Class 12", subjects=list(subjects) if subjects else None, pct=70, declared="2021-06-30")


def _cadet(dob, *education, gender="male", marital="unmarried", **kw):
    prof = {"gender": gender, "marital_status": marital}
    prof.update(kw.pop("profile", {}))
    return person("general", dob, *education, profile=prof, **kw)


BA = ed(GRAD, "B.A.", "History", declared="2025-06-30")
PM = _xii("physics", "chemistry", "mathematics")
COM = _xii("commerce", "economics", "english")

GOLDEN = {"national-upsc-combined-defence-services-cds/2027": {
    1: g("ima", "eligible", _cadet("2004-01-01", BA, COM), cutoff="2004-01-01"),
    2: g("ima", "not_eligible", _cadet("2003-12-31", BA, COM)),
    3: g("ima", "eligible", _cadet("2009-01-01", BA, COM)),
    4: g("ima", "not_eligible", _cadet("2009-01-02", BA, COM)),
    5: g("ima", "not_eligible", _cadet("2005-06-01", BA, COM, gender="female")),
    6: g("ima", "not_eligible", _cadet("2005-06-01", BA, COM, marital="widowed")),
    7: g("ima", "conditional", _cadet("2005-06-01", ed(GRAD, "B.A.", "History", awaited=True), COM)),
    8: g("ina", "eligible", _cadet("2004-01-01", ed(GRAD, "B.Tech", "Mechanical Engineering"), PM), cutoff="2004-01-01"),
    9: g("ina", "not_eligible", _cadet("2005-06-01", ed(GRAD, "B.Com", "Commerce"), COM)),
    10: g("ina", "eligible", _cadet("2005-06-01", ed(GRAD, "B.Sc.", "Physics"), PM)),
    11: g("ina", "not_eligible", _cadet("2005-06-01", ed(GRAD, "B.Tech", "Civil Engineering"), _xii("physics", "chemistry", "biology"))),
    12: g("afa", "eligible", _cadet("2004-01-01", BA, PM), cutoff="2004-01-01"),
    13: g("afa", "not_eligible", _cadet("2008-01-02", BA, PM)),
    14: g("afa", "not_eligible", _cadet("2003-12-31", BA, PM)),
    15: g("afa", "not_eligible", _cadet("2005-06-01", BA, COM)),
    16: g("ota-men", "eligible", _cadet("2003-01-01", BA, COM), cutoff="2003-01-01"),
    17: g("ota-men", "not_eligible", _cadet("2002-12-31", BA, COM)),
    18: g("ota-men", "not_eligible", _cadet("2005-06-01", BA, COM, gender="female")),
    19: g("ota-women", "eligible", _cadet("2003-01-01", BA, COM, gender="female", marital="divorced"), cutoff="2003-01-01"),
    20: g("ota-women", "eligible", _cadet("2005-06-01", BA, COM, gender="female", marital="widowed")),
    21: g("ota-women", "not_eligible", _cadet("2005-06-01", BA, COM, gender="female", marital="married")),
    22: g("ota-women", "not_eligible", _cadet("2005-06-01", BA, COM)),
    23: g("ota-women", "eligible", _cadet("2009-01-01", BA, COM, gender="female")),
    24: g("ota-women", "not_eligible", _cadet("2009-01-02", BA, COM, gender="female")),
    25: g("ima", "eligible", _cadet("2005-06-01", BA, COM, profile={"nationality": None, "nationality_status": "nepal"})),
    26: g("ima", "not_eligible", _cadet("2005-06-01", BA, COM, profile={"nationality": None, "nationality_status": "bhutan"})),
    27: g("ima", "conditional", _cadet("2005-06-01", BA, COM, gender=None)),
    28: g("ina", "conditional", _cadet("2005-06-01", ed(GRAD, "B.Tech", "Electrical Engineering"), _xii())),
}}

BE = ed(GRAD, "B.E.", "Mechanical Engineering", declared="2025-06-30")
CPL = ["Commercial Pilot Licence"]
_AFA_EXTRA = [
    g("afa-engineering", "eligible", _cadet("2005-06-01", BE, COM)),
    g("afa-engineering", "not_eligible", _cadet("2005-06-01", BA, PM)),
    g("afa-engineering", "not_eligible", _cadet("2003-12-31", BE, COM)),
    g("afa-engineering", "not_eligible", _cadet("2005-06-01", BE, COM, marital="married")),
    g("afa-cpl-25", "eligible", _cadet("2002-01-01", BA, PM, certifications=CPL), cutoff="2002-01-01"),
    g("afa-cpl-25", "not_eligible", _cadet("2001-12-31", BA, PM, certifications=CPL)),
    g("afa-cpl-25", "eligible", _cadet("2003-01-01", BA, PM, certifications=CPL, marital="married")),
    g("afa-cpl-25", "not_eligible", _cadet("2003-01-02", BA, PM, certifications=CPL)),
    g("afa-cpl-25", "not_eligible", _cadet("2002-06-01", BA, PM, certifications=[])),
    g("afa-cpl-25", "not_eligible", _cadet("2002-06-01", BA, COM, certifications=CPL)),
    g("afa-cpl-24", "eligible", _cadet("2003-01-02", BA, PM, certifications=CPL), cutoff="2003-01-02"),
    g("afa-cpl-24", "eligible", _cadet("2003-12-31", BA, PM, certifications=CPL)),
    g("afa-cpl-24", "not_eligible", _cadet("2004-01-01", BA, PM, certifications=CPL)),
    g("afa-cpl-24", "not_eligible", _cadet("2003-06-01", BA, PM, certifications=CPL, marital="married")),
    g("afa-cpl-24", "not_eligible", _cadet("2003-06-01", BA, PM, certifications=[])),
]
_G = GOLDEN["national-upsc-combined-defence-services-cds/2027"]
for _i, _e in enumerate(_AFA_EXTRA, start=len(_G) + 1):
    _G[_i] = _e
