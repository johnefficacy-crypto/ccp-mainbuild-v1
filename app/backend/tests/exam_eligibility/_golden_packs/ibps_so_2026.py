"""Golden profiles: IBPS SO 2026 (CRP SPL-XVI) (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/national-ibps-specialist-officer-so/2026.report.md``
"Test profiles". Rows 1-29 test each post's qualification and the General age
window; rows 30-47 the relaxations (on the Law Officer post, whose qualification
is one LL.B record); rows 48-53 the result-awaited cut-off, nationality and the
zero-vacancy Marketing Officer post.
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import GRAD, PG, g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-ibps-specialist-officer-so/2026"
IT, AFO, RAJ, LAW, HR, MKT = ("it-officer", "agricultural-field-officer", "rajbhasha-adhikari",
                              "law-officer", "hr-personnel-officer", "marketing-officer")

BTECH_CS = ed(GRAD, "B.Tech", "Computer Science", duration=4)
BSC_HORT = ed(GRAD, "B.Sc.", "Horticulture", duration=4)
BA_EN_HI = ed(GRAD, "B.A.", "Hindi", subjects=["english", "hindi"])
MA_HINDI = ed(PG, "M.A.", "Hindi", duration=2)
LLB = ed(GRAD, "LLB", "Law", duration=3)
MBA_HR = ed(PG, "MBA", "HR", duration=2)
PGDM_MKT = ed(PG, "PGDM", "Marketing", duration=2)
_LV, _OL, _HH = ({"reservations": {"pwd_type": c}} for c in ("LV", "OL", "HH"))


def _esm(years, mode):
    return {"esm": True, "reservations": {"esm_service_years": years, "esm_release_mode": mode}}


GOLDEN = {PACK: {
    # IT Officer
    1: g(IT, "eligible", person("general", "1996-07-02", BTECH_CS), cutoff="1996-07-02"),
    2: g(IT, "not_eligible", person("general", "1996-07-01", BTECH_CS)),
    3: g(IT, "eligible", person("general", "2006-07-01", BTECH_CS)),
    4: g(IT, "not_eligible", person("general", "2006-07-02", BTECH_CS)),
    5: g(IT, "conditional", person("general", "2000-01-01", ed(GRAD, "B.Tech", "Computer Science"))),
    6: g(IT, "not_eligible", person("general", "2000-01-01", ed(GRAD, "B.Sc.", "Computer Science", duration=3))),
    7: g(IT, "eligible", person("general", "2000-01-01", ed(GRAD, "B.Sc.", "Mathematics", duration=3),
                                ed(PG, "MCA", "Computer Applications", duration=2))),
    8: g(IT, "eligible", person("general", "2000-01-01", ed(GRAD, "B.A.", "History", duration=3),
                                certifications=("DOEACC B Level",))),
    # Agricultural Field Officer
    9: g(AFO, "eligible", person("general", "1996-07-02", BSC_HORT), cutoff="1996-07-02"),
    10: g(AFO, "not_eligible", person("general", "1996-07-01", BSC_HORT)),
    11: g(AFO, "eligible", person("general", "2000-01-01", ed(GRAD, "B.Tech", "Biotechnology", duration=4))),
    12: g(AFO, "not_eligible", person("general", "2000-01-01", ed(GRAD, "B.Sc.", "Biotechnology", duration=4))),
    13: g(AFO, "not_eligible", person("general", "2000-01-01", ed(GRAD, "B.Sc.", "Agriculture", duration=3))),
    # Rajbhasha Adhikari
    14: g(RAJ, "eligible", person("general", "1996-07-02", BA_EN_HI, MA_HINDI), cutoff="1996-07-02"),
    15: g(RAJ, "not_eligible", person("general", "1996-07-01", BA_EN_HI, MA_HINDI)),
    16: g(RAJ, "conditional", person("general", "2000-01-01", ed(GRAD, "B.A.", "Hindi"), MA_HINDI)),
    17: g(RAJ, "not_eligible", person("general", "2000-01-01", ed(GRAD, "B.A.", "Hindi", subjects=["hindi", "history"]),
                                      MA_HINDI)),
    18: g(RAJ, "eligible", person("general", "2000-01-01", ed(GRAD, "B.A.", "Sanskrit", subjects=["english", "hindi"]),
                                  ed(PG, "M.A.", "Sanskrit", duration=2))),
    19: g(RAJ, "not_eligible", person("general", "2000-01-01", BA_EN_HI)),
    # Law Officer
    20: g(LAW, "eligible", person("general", "1996-07-02", LLB), cutoff="1996-07-02"),
    21: g(LAW, "not_eligible", person("general", "1996-07-01", LLB)),
    22: g(LAW, "not_eligible", person("general", "2000-01-01", ed(GRAD, "B.Com", "Commerce", duration=3))),
    # HR/Personnel Officer
    23: g(HR, "eligible", person("general", "1996-07-02", MBA_HR), cutoff="1996-07-02"),
    24: g(HR, "not_eligible", person("general", "1996-07-01", MBA_HR)),
    25: g(HR, "not_eligible", person("general", "2000-01-01", ed(PG, "MBA", "Finance", duration=2))),
    26: g(HR, "not_eligible", person("general", "2000-01-01", ed(PG, "PG Diploma", "Human Resource Management", duration=1))),
    # Marketing Officer
    27: g(MKT, "eligible", person("general", "1996-07-02", PGDM_MKT), cutoff="1996-07-02"),
    28: g(MKT, "not_eligible", person("general", "1996-07-01", PGDM_MKT)),
    29: g(MKT, "not_eligible", person("general", "2000-01-01", ed(GRAD, "B.Com", "Marketing", duration=3))),
    # Relaxations (Law Officer)
    30: g(LAW, "eligible", person("obc", "1993-07-02", LLB), cutoff="1993-07-02"),
    31: g(LAW, "not_eligible", person("obc", "1993-07-01", LLB)),
    32: g(LAW, "eligible", person("sc", "1991-07-02", LLB), cutoff="1991-07-02"),
    33: g(LAW, "not_eligible", person("st", "1991-07-01", LLB)),
    34: g(LAW, "not_eligible", person("ews", "1996-07-01", LLB)),
    35: g(LAW, "eligible", person("general", "1986-07-02", LLB, pwbd=True, **_LV), cutoff="1986-07-02"),
    36: g(LAW, "not_eligible", person("general", "1986-07-01", LLB, pwbd=True, **_LV)),
    37: g(LAW, "eligible", person("obc", "1983-07-02", LLB, pwbd=True, **_OL), cutoff="1983-07-02"),
    38: g(LAW, "eligible", person("sc", "1981-07-02", LLB, pwbd=True, **_HH), cutoff="1981-07-02"),
    39: g(LAW, "not_eligible", person("st", "1981-07-01", LLB, pwbd=True, **_OL)),
    40: g(LAW, "conditional", person("obc", "1983-07-02", LLB, pwbd=True)),
    41: g(LAW, "eligible", person("general", "1991-07-02", LLB, **_esm(6, "completed_term")), cutoff="1991-07-02"),
    42: g(LAW, "not_eligible", person("general", "1991-07-01", LLB, **_esm(6, "completed_term"))),
    43: g(LAW, "not_eligible", person("general", "1991-07-02", LLB, **_esm(4, "completed_term"))),
    44: g(LAW, "not_eligible", person("general", "1991-07-02", LLB, **_esm(6, "medical"))),
    45: g(LAW, "conditional", person("general", "1991-07-02", LLB, esm=True)),
    46: g(LAW, "eligible", person("sc", "1986-07-02", LLB, **_esm(6, "completed_term")), cutoff="1986-07-02"),
    47: g(LAW, "not_eligible", person("obc", "1993-07-02", LLB, reservations={"sub_category": "creamy_layer"})),
    # Result awaited, nationality, zero-vacancy post
    48: g(LAW, "not_eligible", person("general", "2002-01-01", ed(GRAD, "LLB", "Law", awaited=True))),
    49: g(LAW, "not_eligible", person("general", "2002-01-01", ed(GRAD, "LLB", "Law", declared="2026-07-22"))),
    50: g(LAW, "eligible", person("general", "2002-01-01", ed(GRAD, "LLB", "Law", declared="2026-07-21"))),
    51: g(LAW, "eligible", person("general", "2000-01-01", LLB, profile={"nationality": None, "nationality_status": "bhutan"})),
    52: g(LAW, "conditional", person("general", "2000-01-01", LLB, profile={"nationality": None})),
    53: g(MKT, "eligible", person("sc", "1991-07-02", PGDM_MKT), cutoff="1991-07-02"),
}}
