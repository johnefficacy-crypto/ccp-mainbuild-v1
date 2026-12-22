"""Golden profiles: KVS and NVS teaching and non-teaching posts 2025 (ELIG-PACK-WAVE).

One entry per row of
``workbench/eligibility/packs/national-kvs-nvs-teachers/2025.report.md``
"Test profiles".
"""
from __future__ import annotations

from tests.exam_eligibility._pack_golden import g
from tests.exam_eligibility._pack_harness import ed, person

PACK = "national-kvs-nvs-teachers/2025"
ENG = {"language": "english", "can_read": True, "can_write": True, "can_speak": True, "studied_at_level": "class_12"}
HIN = {"language": "hindi", "can_read": True, "can_write": True, "can_speak": True, "studied_at_level": "class_10"}
CT1, CT2, RCI = "CTET Paper I", "CTET Paper II", "RCI registration"
XII = ed("12th", "Class 12", "Science", pct=61, declared="2008-06-30")
BED = ed("graduation", "B.Ed", "Education", pct=61, declared="2016-06-30", duration=2, subjects=[])
BSC = ed("graduation", "B.Sc", "Mathematics", pct=58, declared="2013-06-30",
         subjects=["mathematics", "physics", "chemistry"])
MSC = ed("post_graduation", "M.Sc", "Physics", pct=58, declared="2015-06-30")
BA_HIN = ed("graduation", "B.A.", "Hindi", pct=56, declared="2013-06-30", subjects=["hindi", "history"])
DELED = ed("diploma", "D.El.Ed", "Elementary Education", pct=70, declared="2017-06-30")
BA = ed("graduation", "B.A.", "History", pct=54, declared="2013-06-30", subjects=["history", "economics"])


def p(category, dob, *edu, gender="male", profile=None, **kw):
    kw.setdefault("languages", (ENG, HIN))
    return person(category, dob, *edu, profile={"gender": gender, **(profile or {})}, **kw)


def pw(code):
    return {"pwbd": True, "reservations": {"pwd_type": code}}


def gov(kind, start, role="officer", org="government"):
    return ({"experience_type": kind, "role_level": role, "employment_basis": "regular",
             "organisation_kind": org, "start_date": start, "end_date": None, "years_experience": None},)

GOLDEN = {PACK: {
    1: g("kvs-pgt-physics", "eligible", p("general", "1985-12-05", MSC, BSC, BED), cutoff="1985-12-05"),
    2: g("kvs-pgt-physics", "conditional", p("general", "1985-12-04", MSC, BSC, BED)),
    3: g("kvs-pgt-physics", "conditional", p("general", "1980-12-05", MSC, BSC, BED)),
    4: g("kvs-pgt-physics", "not_eligible", p("general", "1980-12-04", MSC, BSC, BED)),
    5: g("kvs-pgt-physics", "eligible", p("general", "2003-01-01", MSC, BSC, BED)),
    6: g("kvs-pgt-physics", "eligible", p("obc", "1982-12-05", MSC, BSC, BED), cutoff="1982-12-05"),
    7: g("kvs-pgt-physics", "conditional", p("obc", "1982-12-04", MSC, BSC, BED)),
    8: g("kvs-pgt-physics", "conditional", p("obc", "1977-12-05", MSC, BSC, BED)),
    9: g("kvs-pgt-physics", "not_eligible", p("obc", "1977-12-04", MSC, BSC, BED)),
    10: g("kvs-pgt-physics", "eligible", p("sc", "1980-12-05", MSC, BSC, BED), cutoff="1980-12-05"),
    11: g("kvs-pgt-physics", "eligible", p("st", "1980-12-05", MSC, BSC, BED), cutoff="1980-12-05"),
    12: g("kvs-pgt-physics", "not_eligible", p("sc", "1975-12-04", MSC, BSC, BED)),
    13: g("kvs-pgt-physics", "eligible",
        p("general", "1975-12-05", MSC, BSC, BED, gender="female"), cutoff="1975-12-05"),
    14: g("kvs-pgt-physics", "not_eligible", p("general", "1975-12-04", MSC, BSC, BED, gender="female")),
    15: g("kvs-pgt-physics", "eligible", p("sc", "1975-12-05", MSC, BSC, BED, gender="female"), cutoff="1975-12-05"),
    16: g("kvs-pgt-physics", "not_eligible", p("sc", "1975-12-04", MSC, BSC, BED, gender="female")),
    17: g("kvs-pgt-physics", "eligible", p("general", "1975-12-05", MSC, BSC, BED, **pw("HH")), cutoff="1975-12-05"),
    18: g("kvs-pgt-physics", "eligible", p("ews", "1975-12-05", MSC, BSC, BED, **pw("HH")), cutoff="1975-12-05"),
    19: g("kvs-pgt-physics", "eligible", p("obc", "1972-12-05", MSC, BSC, BED, **pw("HH")), cutoff="1972-12-05"),
    20: g("kvs-pgt-physics", "eligible", p("sc", "1970-12-05", MSC, BSC, BED, **pw("HH")), cutoff="1970-12-05"),
    21: g("kvs-pgt-physics", "conditional", p("general", "1975-12-04", MSC, BSC, BED, **pw("HH"))),
    22: g("kvs-librarian", "conditional",
        p("general", "1985-12-05", ed("graduation", "B.Lib", "Library Science", pct=62), **pw("LV"))),
    23: g("kvs-pgt-physics", "conditional",
        p("general", "1976-12-05", MSC, BSC, BED, esm=True, reservations={"esm_service_years": 15})),
    24: g("kvs-principal", "eligible",
        p("general", "1970-12-05", ed("post_graduation", "M.A.", "History", pct=60), BA, BED, esm=True, reservations={"esm_service_years": 15}), cutoff="1970-12-05"),
    25: g("kvs-principal", "not_eligible",
        p("general", "1990-12-05", ed("post_graduation", "M.A.", "History", pct=60), BA, BED)),
    26: g("kvs-principal", "eligible",
        p("general", "1990-12-04", ed("post_graduation", "M.A.", "History", pct=60), BA, BED)),
    27: g("kvs-pgt-physics", "not_eligible",
        p("general", "1995-01-01", ed("post_graduation", "M.Sc", "Physics", pct=48), BSC, BED)),
    28: g("kvs-pgt-physics", "not_eligible", p("general", "1995-01-01", MSC, BSC)),
    29: g("kvs-pgt-physics", "not_eligible",
        p("general", "1995-01-01", ed("post_graduation", "M.Sc", "Chemistry", pct=58), BSC, BED)),
    30: g("kvs-pgt-physics", "eligible",
        p("general", "1995-01-01", ed("post_graduation", "Integrated M.Sc.Ed", "Physics", pct=62, duration=6, subjects=[]), BSC)),
    31: g("kvs-pgt-physics", "conditional", p("general", "1995-01-01", MSC, BSC, BED, languages=())),
    32: g("kvs-pgt-physics", "not_eligible",
        p("general", "1995-01-01", MSC, BSC, ed("graduation", "B.Ed", "Education", awaited=True, subjects=[]))),
    33: g("kvs-pgt-physics", "not_eligible",
        p("general", "1995-01-01", MSC, BSC, ed("graduation", "B.Ed", "Education", pct=61, declared="2025-12-05", subjects=[]))),
    34: g("kvs-pgt-physics", "eligible",
        p("general", "1995-01-01", MSC, BSC, ed("graduation", "B.Ed", "Education", pct=61, declared="2025-12-04", subjects=[]))),
    35: g("kvs-pgt-physics", "not_eligible",
        p("general", "1995-01-01", MSC, BSC, BED, profile={"nationality": None, "nationality_status": "nepal"})),
    36: g("kvs-pgt-english", "not_eligible",
        p("general", "1995-01-01", ed("post_graduation", "M.A.", "English", pct=58), ed("graduation", "B.A.", "History", pct=54, declared="2013-06-30", subjects=["history"]), BED)),
    37: g("nvs-pgt-english", "eligible",
        p("general", "1995-01-01", ed("post_graduation", "M.A.", "English", pct=58), ed("graduation", "B.A.", "History", pct=54, declared="2013-06-30", subjects=["history"]), BED)),
    38: g("nvs-pgt-computer-science", "eligible",
        p("general", "1995-01-01", ed("post_graduation", "MCA", "Computer Applications", pct=66), ed("graduation", "BCA", pct=60), BED, languages=())),
    39: g("nvs-pgt-physical-education", "eligible",
        p("general", "1995-01-01", ed("post_graduation", "M.P.Ed", "Physical Education", pct=64), languages=())),
    40: g("nvs-pgt-telugu", "eligible",
        p("general", "1995-01-01", ed("post_graduation", "M.A.", "Telugu", pct=58), BA, BED, languages=())),
    41: g("kvs-tgt-mathematics", "conditional", p("general", "1995-01-01", BSC, BED, certifications=(CT2,))),
    42: g("kvs-tgt-mathematics", "not_eligible", p("general", "1995-01-01", BSC, BED)),
    43: g("kvs-tgt-mathematics", "not_eligible", p("general", "1995-01-01", BSC, BED, certifications=(CT1,))),
    44: g("kvs-tgt-mathematics", "not_eligible",
        p("general", "1995-01-01", ed("graduation", "B.Sc", "Mathematics", pct=46, declared="2013-06-30", subjects=["mathematics", "physics", "chemistry"]), BED, certifications=(CT2,))),
    45: g("nvs-tgt-mathematics", "conditional",
        p("general", "1995-01-01", ed("graduation", "B.Sc", "Mathematics", pct=46, declared="2013-06-30", subjects=["mathematics", "physics", "chemistry"]), ed("post_graduation", "M.Sc", "Mathematics", pct=57), ed("post_graduation", "Integrated B.Ed.-M.Ed", "Education", pct=60, duration=3), certifications=(CT2,))),
    46: g("kvs-tgt-mathematics", "not_eligible",
        p("general", "1995-01-01", ed("graduation", "B.Sc", "Mathematics", pct=46, declared="2013-06-30", subjects=["mathematics", "physics", "chemistry"]), ed("post_graduation", "M.Sc", "Mathematics", pct=57), ed("post_graduation", "Integrated B.Ed.-M.Ed", "Education", pct=60, duration=3), certifications=(CT2,))),
    47: g("kvs-tgt-hindi", "conditional", p("general", "1995-01-01", BA_HIN, BED, certifications=(CT2,))),
    48: g("nvs-tgt-tamil", "eligible",
        p("general", "1995-01-01", BA, BED, certifications=(CT2,), languages=(ENG, HIN, {"language": "tamil", "can_read": True, "can_write": True, "can_speak": True, "studied_at_level": "graduation"}))),
    49: g("nvs-tgt-tamil", "not_eligible",
        p("general", "1995-01-01", BA, BED, certifications=(CT2,), languages=(ENG, HIN, {"language": "tamil", "can_read": True, "can_write": True, "can_speak": True, "studied_at_level": "class_10"}))),
    50: g("nvs-tgt-computer-science", "eligible",
        p("general", "1995-01-01", ed("graduation", "BCA", pct=71), BED, certifications=(CT2,), languages=())),
    51: g("nvs-tgt-physical-education-male", "eligible",
        p("general", "1995-01-01", ed("graduation", "B.P.E.S", "Physical Education", pct=61, duration=3), ed("graduation", "B.P.Ed", "Physical Education", pct=64, duration=2, declared="2016-06-30"), languages=())),
    52: g("nvs-tgt-physical-education-male", "not_eligible",
        p("general", "1995-01-01", ed("graduation", "B.P.E.S", "Physical Education", pct=61, duration=3), ed("graduation", "B.P.Ed", "Physical Education", pct=64, duration=2, declared="2016-06-30"), gender="female")),
    53: g("nvs-tgt-music", "eligible",
        p("general", "1995-01-01", ed("graduation", "B.A.", "Music", pct=64), BED, languages=())),
    54: g("kvs-tgt-special-educator", "eligible",
        p("general", "1995-01-01", BA, ed("graduation", "B.Ed", "Special Education", pct=63, declared="2016-06-30"), certifications=(CT2, RCI))),
    55: g("kvs-tgt-special-educator", "not_eligible",
        p("general", "1995-01-01", BA, ed("graduation", "B.Ed", "Special Education", pct=63, declared="2016-06-30"), certifications=(CT2,))),
    56: g("kvs-tgt-special-educator", "not_eligible", p("general", "1995-01-01", BA, BED, certifications=(CT2, RCI))),
    57: g("kvs-prt", "eligible", p("general", "1995-12-05", XII, DELED, certifications=(CT1,)), cutoff="1995-12-05"),
    58: g("kvs-prt", "not_eligible", p("general", "1990-12-04", XII, DELED, certifications=(CT1,))),
    59: g("kvs-prt", "not_eligible", p("general", "1998-01-01", XII, BA, BED, certifications=(CT1,))),
    60: g("kvs-prt", "not_eligible",
        p("general", "1998-01-01", ed("12th", "Class 12", "Arts", pct=47), ed("diploma", "D.El.Ed", "Elementary Education", pct=48), certifications=(CT1,))),
    61: g("kvs-assistant-section-officer", "eligible",
        p("general", "1995-01-01", BA, experience=gov("other", "2021-06-01", "clerical"))),
    62: g("kvs-assistant-section-officer", "not_eligible",
        p("general", "1995-01-01", BA, experience=gov("other", "2023-06-01", "clerical"))),
    63: g("kvs-assistant-section-officer", "not_eligible", p("general", "1995-01-01", BA)),
    64: g("kvs-finance-officer", "eligible",
        p("general", "1995-01-01", ed("graduation", "B.Com", "Commerce", pct=57, declared="2017-06-30"), experience=gov("audit_compliance", "2019-01-01", "officer"))),
    65: g("kvs-junior-translator", "eligible",
        p("general", "1996-01-01", ed("post_graduation", "M.A.", "Hindi", pct=58), certifications=("Postgraduate Diploma in Translation",), languages=())),
    66: g("kvs-junior-translator", "not_eligible",
        p("general", "1996-01-01", ed("post_graduation", "M.A.", "Hindi", pct=58), languages=())),
    67: g("nvs-junior-secretariat-assistant-jnv", "eligible",
        p("general", "1998-12-05", XII, languages=()), cutoff="1998-12-05"),
    68: g("nvs-junior-secretariat-assistant-jnv", "conditional",
        p("general", "1998-12-04", XII, languages=(), gender="female")),
    69: g("nvs-lab-attendant", "eligible", p("general", "1998-01-01", XII, languages=())),
    70: g("nvs-lab-attendant", "not_eligible",
        p("general", "1998-01-01", ed("12th", "Class 12", "Arts", pct=70), languages=())),
    71: g("nvs-multi-tasking-staff", "eligible",
        p("general", "2007-12-04", ed("10th", "Class 10", pct=60, declared="2023-06-30"), languages=())),
    72: g("nvs-multi-tasking-staff", "not_eligible",
        p("general", "2007-12-05", ed("10th", "Class 10", pct=60, declared="2023-06-30"), languages=())),
}}
