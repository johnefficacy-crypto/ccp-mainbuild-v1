"""The pack reports' test profiles as aspirant rows (ELIG-UI-1 golden tests).

One entry per row of each ``<year>.report.md`` "Test profiles" table, keyed by
its number. ``stream`` and ``expected`` repeat the report (the test checks they
still match it); ``cutoff`` (earliest date of birth) and ``pct`` (required
percentage) are set only where the report's own "why" states them.

Where the report leaves a fact unstated (a date of birth for an attempts-only
row, the date a result was declared) the entry uses a value that does not bear
on the row's point.
"""
from __future__ import annotations

from tests.exam_eligibility._pack_harness import ed, person

GRAD, PG = "graduation", "post_graduation"


def g(stream, expected, who, *, cutoff=None, pct=None):
    return {"stream": stream, "expected": expected, "who": who, "cutoff": cutoff, "pct": pct}


def _officer(start):
    return {"experience_type": "lending_credit", "role_level": "officer", "employment_basis": "regular",
            "organisation_kind": "scheduled_commercial_bank", "start_date": start, "end_date": None,
            "years_experience": None}



def _govt_officer(start, end):
    return {"experience_type": "other", "role_level": "officer", "employment_basis": "regular",
            "organisation_kind": "government", "start_date": start, "end_date": end, "years_experience": None}

GOLDEN = {
    "rbi-grade-b/2026": {
        1: g("general", "eligible", person("general", "1996-04-02", ed(GRAD, "B.Com", pct=65, declared="2025-06-30"), attempts=0), cutoff="1996-04-02"),
        2: g("general", "conditional", person("general", "1996-04-01", ed(GRAD, "B.Com", pct=65))),
        3: g("dsim", "conditional", person("st", "1992-06-01", ed(PG, "M.Sc.", "Statistics", pct=60))),
        4: g("general", "eligible", person("st", "1992-06-01", ed(GRAD, "B.A.", pct=55)), cutoff="1991-04-02", pct="50.00"),
        5: g("general", "eligible", person("general", "2000-01-01", ed(GRAD, "B.Tech", cgpa="6.80")), pct="60.00"),
        6: g("general", "not_eligible", person("general", "2000-01-01", ed(GRAD, "B.Tech", cgpa="6.70")), pct="60.00"),
        7: g("general", "not_eligible", person("general", "2003-05-05", ed(GRAD, "B.Sc.", awaited=True))),
        8: g("general", "eligible", person("general", "1993-04-02", ed(GRAD, "B.Com", pct=62), experience=(_officer("2023-03-01"),)), cutoff="1993-04-02"),
        9: g("depr", "not_eligible", person("obc", "1994-01-01", ed(PG, "M.A.", "Economics", pct=52)), pct="55.00"),
        10: g("depr", "eligible", person("sc", "1994-01-01", ed(PG, "M.A.", "Economics", pct=52)), pct="50.00"),
        11: g("general", "not_eligible", person("general", "2000-01-01", ed(GRAD, "B.Com", pct=65), attempts=6)),
        12: g("depr", "not_eligible", person("general", "2000-01-01", ed(PG, "M.A.", "Economics", pct=60), pwbd=True, attempts=7)),
        # ELIG-PACK-REFRESH (D16–D29)
        13: g("general", "eligible", person("general", "2000-01-01", ed(GRAD, "B.Com", pct=65), profile={"nationality": None, "nationality_status": "bhutan"})),
        14: g("general", "conditional", person("general", "2000-01-01", ed(GRAD, "B.Com", pct=65), profile={"nationality": None})),
        15: g("depr", "eligible", person("sc", "1994-01-01", ed(PG, "M.A.", "Economics", pct=52)), pct="50.00"),
        16: g("general", "eligible", person("obc", "1984-01-01", ed(GRAD, "B.Com", pct=65), pwbd=True, reservations={"pwd_type": "OL"})),
        17: g("general", "not_eligible", person("obc", "1984-01-01", ed(GRAD, "B.Com", pct=65), pwbd=True, reservations={"pwd_type": "D"})),
        18: g("general", "conditional", person("obc", "1984-01-01", ed(GRAD, "B.Com", pct=65), pwbd=True)),
        # ELIG-AUDIT-1: relaxation stacking
        19: g("general", "not_eligible", person("sc", "1991-04-01", ed(GRAD, "B.A.", pct=55))),
        20: g("general", "conditional", person("general", "1991-04-02", ed(GRAD, "B.Com", pct=65))),
    },
    "ifsca-grade-a/2025": {
        1: g("general", "eligible", person("general", "1995-09-26", ed(PG, "M.A.", "Economics", pct=65)), cutoff="1995-09-26"),
        2: g("general", "not_eligible", person("general", "1995-09-25", ed(PG, "M.A.", "Economics", pct=65))),
        3: g("legal", "not_eligible", person("st", "1991-01-01", ed(GRAD, "LLB", "Law", pct=62))),
        4: g("general", "eligible", person("st", "1991-01-01", ed(GRAD, "LLB", "Law", pct=62)), cutoff="1990-09-26"),
        5: g("general", "eligible", person("sc", "1998-01-01", ed(GRAD, "B.Tech", "Computer Science", cgpa="6.30")), pct="55.00"),
        6: g("information-technology", "not_eligible", person("sc", "1998-01-01", ed(GRAD, "B.Tech", "Computer Science", cgpa="6.30")), pct="60.00"),
        7: g("general", "eligible", person("general", "2001-01-01", ed(GRAD, "B.Com", "Commerce", cgpa="6.80"), certifications=("CA",)), pct="60.00"),
        8: g("legal", "conditional", person("general", "2002-05-01", ed(GRAD, "LLB", "Law", awaited=True))),
        9: g("information-technology", "eligible", person("general", "1986-01-01", ed(PG, "MCA", "Computer Applications", pct=70), pwbd=True), cutoff="1985-09-26"),
        10: g("general", "not_eligible", person("general", "1999-01-01", ed(PG, "MBA", "HR", pct=75))),
        # ELIG-PACK-REFRESH (D16–D29)
        11: g("general", "not_eligible", person("general", "2000-01-01", ed(PG, "M.A.", "Economics", pct=65), profile={"nationality": None, "nationality_status": "nepal"})),
        12: g("general", "conditional", person("general", "2000-01-01", ed(PG, "M.A.", "Economics", pct=65), profile={"nationality": None})),
    },
    "national-nabard-grade-a/2025": {
        1: g("rdbs-general", "eligible", person("general", "1995-11-02", ed(GRAD, "B.A.", pct=62)), cutoff="1995-11-02"),
        2: g("rdbs-general", "conditional", person("general", "1995-11-01", ed(GRAD, "B.A.", pct=62))),
        3: g("rdbs-electrical-engineering", "conditional", person("sc", "1991-06-01", ed(GRAD, "B.E.", "Electrical Engineering", pct=70))),
        4: g("rdbs-civil-engineering", "eligible", person("sc", "1991-06-01", ed(GRAD, "B.E.", "Civil Engineering", pct=56)), cutoff="1990-11-02", pct="55.00"),
        5: g("rdbs-general", "eligible", person("general", "2000-01-01", ed(GRAD, "B.Com", cgpa="6.80")), pct="60.00"),
        6: g("rdbs-general", "not_eligible", person("general", "2000-01-01", ed(GRAD, "B.Com", pct="59.99")), pct="60.00"),
        7: g("rdbs-general", "not_eligible", person("general", "2003-01-01", ed(GRAD, "B.Sc.", awaited=True))),
        8: g("protocol-security", "not_eligible", person("obc", "1984-01-01", ed(GRAD, "B.A.", pct=60), esm=True, experience=(
            {"experience_type": "defence", "role_level": "officer", "employment_basis": "regular",
             "organisation_kind": "armed_forces", "start_date": "2006-01-01", "end_date": "2021-01-01",
             "years_experience": 15},))),
        # ELIG-PACK-REFRESH: 9 and 10 carry a suitable disability type (OL) since pwbd_suitability (D23) reads it.
        9: g("legal", "eligible", person("general", "1990-01-01", ed(GRAD, "LLB", "Law", pct=65), pwbd=True, reservations={"pwd_type": "OL"})),
        10: g("rdbs-economics", "eligible", person("general", "1995-01-01", ed(PG, "M.A.", "Applied Economics", pct=52), pwbd=True, reservations={"pwd_type": "OL"}), pct="50.00"),
        11: g("rdbs-general", "not_eligible", person("general", "2000-01-01", ed(GRAD, "B.A.", pct=62), profile={"nationality": None, "nationality_status": "nepal"})),
        12: g("rdbs-general", "conditional", person("general", "2000-01-01", ed(GRAD, "B.A.", pct=62), profile={"nationality": None})),
        13: g("protocol-security", "not_eligible", person("sc", "1983-01-01", ed(GRAD, "B.A.", pct=60), pwbd=True, reservations={"pwd_type": "OL"}, experience=(_govt_officer("2006-01-01", "2021-01-01"),)), cutoff="1985-11-02"),
        14: g("legal", "eligible", person("sc", "1983-01-01", ed(GRAD, "LLB", "Law", pct=60), pwbd=True, reservations={"pwd_type": "OL"})),
        15: g("rdbs-general", "eligible", person("obc", "1984-01-01", ed(GRAD, "B.A.", pct=62), pwbd=True, reservations={"pwd_type": "OL"})),
        16: g("rdbs-general", "not_eligible", person("obc", "1984-01-01", ed(GRAD, "B.A.", pct=62), pwbd=True, reservations={"pwd_type": "D"})),
        17: g("rdbs-general", "conditional", person("obc", "1984-01-01", ed(GRAD, "B.A.", pct=62), pwbd=True)),
        18: g("legal", "not_eligible", person("general", "1990-01-01", ed(GRAD, "LLB", "Law", pct=65), pwbd=True, reservations={"pwd_type": "CP"})),
        19: g("protocol-security", "unknown", person("general", "1990-01-01", ed(GRAD, "B.A.", pct=60), pwbd=True, reservations={"pwd_type": "LV"}, experience=(_govt_officer("2006-01-01", "2021-01-01"),))),
        20: g("protocol-security", "unknown", person("general", "1990-01-01", ed(GRAD, "B.A.", pct=60), pwbd=True, experience=(_govt_officer("2006-01-01", "2021-01-01"),))),
        # ELIG-AUDIT-1: relaxation stacking
        21: g("rdbs-general", "not_eligible", person("sc", "1990-11-01", ed(GRAD, "B.A.", pct=62))),
    },
    "national-ssc-combined-graduate-level-cgl/2026": {
        1: g("auditor-cag", "eligible", person("general", "1999-08-02", ed(GRAD, "B.Com", declared="2025-06-01")), cutoff="1999-08-02"),
        # The report names the whole 18-27 band; auditor-cag is one of its posts.
        2: g("auditor-cag", "conditional", person("general", "1999-08-01", ed(GRAD, "B.Com"))),
        3: g("jso-mospi", "eligible", person("general", "1994-08-02", ed(GRAD, "B.Sc.", "Statistics")), cutoff="1994-08-02"),
        4: g("aso-css", "eligible", person("obc", "1993-08-02", ed(GRAD, "B.A.")), cutoff="1993-08-02"),
        5: g("tax-assistant-cbic", "eligible", person("general", "2004-01-01", ed(GRAD, "B.Com", cgpa="5.1"))),
        6: g("inspector-income-tax", "conditional", person("general", "2004-01-01", ed(GRAD, "B.Sc.", awaited=True))),
        7: g("inspector-income-tax", "not_eligible", person("general", "2004-01-01", ed(GRAD, "B.Sc.", declared="2026-08-05"))),
        8: g("aso-css", "not_eligible", person("general", "2007-01-01", ed(GRAD, "B.A."))),
        # ELIG-PACK-REFRESH (D16–D29). Physical standards never change a verdict (D18).
        9: g("auditor-cag", "eligible", person("general", "2000-01-01", ed(GRAD, "B.Com"), profile={"nationality": None, "nationality_status": "bhutan"})),
        10: g("auditor-cag", "not_eligible", person("general", "2000-01-01", ed(GRAD, "B.Com"), profile={"nationality": None, "nationality_status": "tibetan_refugee_pre_1962"})),
        11: g("auditor-cag", "conditional", person("general", "2000-01-01", ed(GRAD, "B.Com"), profile={"nationality": None})),
        12: g("inspector-central-excise", "eligible", person("general", "2000-01-01", ed(GRAD, "B.Com"), profile={"gender": "male"}, physical={"height_cm": 156})),
        13: g("inspector-central-excise", "eligible", person("st", "2000-01-01", ed(GRAD, "B.Com"), profile={"gender": "male"}, physical={"height_cm": 154, "chest_cm": 80, "chest_expanded_cm": 85})),
        14: g("si-cbi", "eligible", person("general", "2000-01-01", ed(GRAD, "B.Sc."), profile={"gender": "female"})),
        # ELIG-AUDIT-1: relaxation stacking
        15: g("auditor-cag", "conditional", person("general", "1996-08-02", ed(GRAD, "B.Com"))),
        16: g("auditor-cag", "not_eligible", person("general", "1996-08-01", ed(GRAD, "B.Com"))),
        17: g("auditor-cag", "conditional", person("sc", "1991-08-02", ed(GRAD, "B.Com"))),
        18: g("auditor-cag", "not_eligible", person("sc", "1991-08-01", ed(GRAD, "B.Com"))),
    },
    "pfrda-grade-a/2026": {
        1: g("general", "eligible", person("general", "1996-08-01", ed(PG, "M.Com", "Commerce")), cutoff="1996-08-01"),
        2: g("general", "not_eligible", person("general", "1996-07-31", ed(PG, "M.Com", "Commerce"))),
        3: g("research-economics-statistics", "not_eligible", person("obc", "1994-01-01", ed(PG, "M.A.", "Economics"))),
        4: g("general", "eligible", person("obc", "1994-01-01", ed(PG, "M.A.", "Economics")), cutoff="1993-08-01"),
        5: g("general", "eligible", person("general", "2000-01-01", ed(GRAD, "B.Tech", "Engineering", cgpa="5.9"))),
        6: g("research-economics-statistics", "conditional", person("general", "2001-01-01", ed(PG, "M.A.", "Economics", awaited=True))),
        7: g("actuarial", "unknown", person("general", "1999-01-01", ed(GRAD, "B.Sc."))),
        8: g("general", "eligible", person("sc", "1982-01-01", ed(PG, "M.Com", "Commerce"), pwbd=True), cutoff="1981-08-01"),
        # ELIG-PACK-REFRESH (D16–D29)
        9: g("general", "not_eligible", person("general", "2000-01-01", ed(PG, "M.Com", "Commerce"), profile={"nationality": None, "nationality_status": "nepal"})),
        10: g("general", "conditional", person("general", "2000-01-01", ed(PG, "M.Com", "Commerce"), profile={"nationality": None})),
    },
    "sebi-grade-a/2025": {
        1: g("general", "eligible", person("general", "1995-10-01", ed(PG, "M.Com", "Commerce")), cutoff="1995-10-01"),
        2: g("general", "not_eligible", person("general", "1995-09-30", ed(PG, "M.Com", "Commerce"))),
        3: g("civil-engineering", "not_eligible", person("sc", "1991-01-01", ed(GRAD, "B.E.", "Civil Engineering"))),
        4: g("general", "eligible", person("sc", "1991-01-01", ed(PG, "M.A.", "Economics")), cutoff="1990-10-01"),
        5: g("general", "not_eligible", person("general", "2000-01-01", ed(GRAD, "B.Com", "Commerce"))),
        6: g("legal", "conditional", person("general", "2002-02-02", ed(GRAD, "LLB", "Law", awaited=True))),
        7: g("research", "eligible", person("general", "2000-01-01", ed(PG, "M.Sc.", "Statistics", cgpa="6.1"))),
        # ELIG-PACK-REFRESH: 8 and 9 carry a suitable disability type (OL) since pwbd_suitability (D23) reads it.
        8: g("official-language", "not_eligible", person("obc", "1983-01-01", ed(PG, "M.A.", "Hindi"), pwbd=True, reservations={"pwd_type": "OL"}), cutoff="1985-10-01"),
        9: g("general", "eligible", person("obc", "1983-01-01", ed(PG, "M.Com", "Commerce"), pwbd=True, reservations={"pwd_type": "OL"}), cutoff="1982-10-01"),
        10: g("general", "not_eligible", person("general", "2000-01-01", ed(PG, "M.Com", "Commerce"), profile={"nationality": None, "nationality_status": "nepal"})),
        11: g("general", "conditional", person("general", "2000-01-01", ed(PG, "M.Com", "Commerce"), profile={"nationality": None})),
        12: g("general", "eligible", person("obc", "1983-01-01", ed(PG, "M.Com", "Commerce"), pwbd=True, reservations={"pwd_type": "SLD"}), cutoff="1982-10-01"),
        13: g("general", "conditional", person("obc", "1983-01-01", ed(PG, "M.Com", "Commerce"), pwbd=True, reservations={"pwd_type": "c"})),
        14: g("civil-engineering", "eligible", person("sc", "1987-01-01", ed(GRAD, "B.E.", "Civil Engineering"), pwbd=True, reservations={"pwd_type": "HH"}), cutoff="1985-10-01"),
        15: g("civil-engineering", "not_eligible", person("sc", "1987-01-01", ed(GRAD, "B.E.", "Civil Engineering"), pwbd=True, reservations={"pwd_type": "D"})),
        16: g("general", "conditional", person("obc", "1983-01-01", ed(PG, "M.Com", "Commerce"), pwbd=True)),
    },
    "upsc-cse/2026": {
        1: g(None, "eligible", person("general", "1994-08-02", ed(GRAD, "B.A."), attempts=0), cutoff="1994-08-02"),
        2: g(None, "conditional", person("general", "1994-08-01", ed(GRAD, "B.A."))),
        3: g(None, "eligible", person("obc", "1991-08-02", ed(GRAD, "B.Sc."), attempts=8), cutoff="1991-08-02"),
        4: g(None, "eligible", person("sc", "1990-01-01", ed(GRAD, "B.Com"), attempts=12)),
        5: g(None, "eligible", person("general", "1990-01-01", ed(GRAD, "B.Tech"), pwbd=True, attempts=7)),
        6: g(None, "eligible", person("general", "2000-01-01", ed(GRAD, "B.Tech", cgpa="5.2"))),
        7: g(None, "conditional", person("general", "2004-03-03", ed(GRAD, "B.Sc.", awaited=True))),
        8: g(None, "not_eligible", person("general", "2000-01-01", ed(GRAD, "B.A."), attempts=6)),
        9: g(None, "eligible", person("sc", "1984-08-02", ed(GRAD, "B.A."), esm=True), cutoff="1984-08-02"),
        # ELIG-PACK-REFRESH (D16–D29)
        10: g(None, "eligible", person("general", "2000-01-01", ed(GRAD, "B.A."), profile={"nationality": None, "nationality_status": "nepal"})),
        11: g(None, "conditional", person("general", "2000-01-01", ed(GRAD, "B.A."), profile={"nationality": None})),
    },
}


def _load_wave_packs() -> None:
    """Merge the per-pack modules under ``_golden_packs/`` (ELIG-PACK-WAVE)."""
    import importlib
    import pkgutil

    from tests.exam_eligibility import _golden_packs

    for mod in sorted(pkgutil.iter_modules(_golden_packs.__path__), key=lambda m: m.name):
        GOLDEN.update(importlib.import_module(f"{_golden_packs.__name__}.{mod.name}").GOLDEN)


#: The packs pinned by the ELIG-SCHEMA-2 golden snapshot (``_golden_snapshot``);
#: wave packs are pinned by their own golden profiles.
CORE_PACKS = frozenset(GOLDEN)
_load_wave_packs()
