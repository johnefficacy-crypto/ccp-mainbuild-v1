"""PATTERN-DATA-1 — pack format v1, negative-marking normalisation and the linter."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.exam_intelligence.pattern_packs.lint import lint_file, main
from app.exam_intelligence.pattern_packs.linter import REPO_ROOT, claim_in_quote, lint_pack
from app.exam_intelligence.pattern_packs.models import Pack, pack_json_schema
from app.exam_intelligence.pattern_packs.normalise import NotNormalisable, per_question_penalty

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "pattern_packs"
PACK = json.loads((FIXTURES / "synthetic-pattern-2026.json").read_text(encoding="utf-8"))
WORKBENCH = REPO_ROOT / "workbench" / "pattern" / "packs"


def _pack(edit=None) -> dict:
    raw = copy.deepcopy(PACK)
    if edit:
        edit(raw)
    return raw


def _codes(raw, **kw) -> list[str]:
    return [e["code"] for e in lint_pack(raw, repo_root=REPO_ROOT, **kw)["errors"]]


# ── normalisation table (§C) ───────────────────────────────────────────────

@pytest.mark.parametrize("marking, marks, count, expected", [
    ({"form": "fraction", "value": "1/3"}, 2, 1, "-0.6667"),
    ({"form": "fraction", "value": "1/4"}, 1, 1, "-0.2500"),
    ({"form": "absolute", "value": "0.50"}, None, None, "-0.5000"),
    ({"form": "none"}, None, None, "0"),
    ({"form": "fraction", "value": "1/3"}, 200, 100, "-0.6667"),  # 2 marks per question
    ({"form": "fraction", "value": "1/4"}, 25, 20, "-0.3125"),    # 1.25 per question: exact at 4 dp
    ({"form": "fraction", "value": "1/4"}, 25, 30, "-0.2083"),
    ({"form": "fraction", "value": "1/4"}, 50, 30, "-0.4167"),
    ({"form": "absolute", "value": "0.12345"}, None, None, "-0.1235"),  # ROUND_HALF_UP, not to even
    ({"form": "absolute", "value": "1"}, None, None, "-1.0000"),
    ({"form": "absolute", "value": "0"}, None, None, "0"),
])
def test_normalisation_table(marking, marks, count, expected):
    assert per_question_penalty(marking, marks, count) == expected


@pytest.mark.parametrize("marking, marks, count", [
    ({"form": "fraction", "value": "1/4"}, 50, 30),
    ({"form": "fraction", "value": "1/4"}, None, None),   # no marks needed: nothing is computed
    ({"form": "none"}, None, None),
])
def test_varying_marks_per_question_give_no_penalty_number(marking, marks, count):
    assert per_question_penalty(marking, marks, count, varies=True) is None


@pytest.mark.parametrize("marks, count", [(None, 10), (20, None), (None, None)])
def test_fraction_without_marks_or_count_is_an_error(marks, count):
    with pytest.raises(NotNormalisable):
        per_question_penalty({"form": "fraction", "value": "1/3"}, marks, count)


# ── models (§A) ────────────────────────────────────────────────────────────

def test_fixture_is_a_valid_pack():
    pack = Pack.model_validate(PACK)
    assert [p.phase_slug for p in pack.phases] == ["phase-i", "phase-ii"]
    assert pack.phases[0].sections[1].subjects[1].key() == "slug:data-interpretation"


@pytest.mark.parametrize("edit", [
    lambda p: p.update(unexpected=1),
    lambda p: p["phases"][0]["sections"][0].update(weightage=10),
    lambda p: p["phases"][0]["sections"][0].update(subjects=[]),
    lambda p: p["phases"][0]["sections"][0]["subjects"][0].update(subject_slug="x"),   # both set
    lambda p: p["phases"][0]["sections"][0].update(subjects=[{}]),                    # neither
    lambda p: p["phases"][0].update(negative_marking={"form": "fraction", "value": "one third"}),
    lambda p: p["phases"][0].update(negative_marking={"form": "absolute", "value": "-0.5"}),
    lambda p: p["phases"][0].update(negative_marking={"form": "percent", "value": "25"}),
    lambda p: p["phases"][0].update(answer_mode="written"),
    lambda p: p.update(pack_version=2),
    lambda p: p["evidence"][0].update(field_path="phases.x.total_marks"),
])
def test_strict_model_rejects(edit):
    with pytest.raises(ValidationError):
        Pack.model_validate(_pack(edit))


def test_json_schema_names_the_format():
    schema = pack_json_schema()
    assert schema["$id"] == "pattern-pack.schema.json"
    assert schema["title"] == "Exam pattern pack v1"


# ── linter (§B) ────────────────────────────────────────────────────────────

def test_fixture_lints_clean_with_a_phase_warning_offline():
    report = lint_pack(PACK, repo_root=REPO_ROOT)
    assert report["ok"] and report["errors"] == []
    assert [w["code"] for w in report["warnings"]] == ["phase_unverified"]
    assert report["summary"]["sections"] == 3


def test_live_phase_slugs_turn_the_check_on():
    assert _codes(PACK, phase_slugs=["phase-i", "phase-ii"]) == []
    assert _codes(PACK, phase_slugs=["prelims"]) == ["unknown_phase_slug", "unknown_phase_slug"]
    assert lint_pack(PACK, repo_root=REPO_ROOT, phase_slugs=["phase-i", "phase-ii"])["warnings"] == []


def test_schema_errors_are_reported_not_raised():
    assert set(_codes(_pack(lambda p: p.update(unexpected=1)))) == {"schema_invalid"}


def test_question_count_sum_mismatch():
    def edit(p):
        p["phases"][0]["total_questions"] = 90
        p["evidence"][0]["claim_value"] = 90
    assert "question_count_sum_mismatch" in _codes(_pack(edit))


def test_marks_sum_mismatch():
    def edit(p):
        p["phases"][0]["sections"][0]["marks"] = 90
        p["evidence"][5]["claim_value"] = 90
    assert "marks_sum_mismatch" in _codes(_pack(edit))


def test_fraction_out_of_range():
    def edit(p):
        p["phases"][0]["sections"][0]["negative_marking"]["value"] = "4/3"
        p["evidence"][6]["claim_value"] = "4/3"
    assert "negative_marking_invalid" in _codes(_pack(edit))


def test_fraction_without_count_is_unnormalisable():
    def edit(p):
        del p["phases"][0]["sections"][0]["question_count"]
        del p["evidence"][4]
    assert "negative_marking_unnormalisable" in _codes(_pack(edit))


def test_varying_marks_with_an_absolute_penalty_is_an_error():
    def edit(p):
        p["phases"][0]["sections"][0]["marks_per_question_varies"] = True
        p["phases"][0]["sections"][0]["negative_marking"] = {"form": "absolute", "value": "0.25"}
        p["evidence"][6]["claim_value"] = "0.25"
    assert "marks_varies_absolute" in _codes(_pack(edit))


def test_varying_marks_with_a_fraction_needs_no_per_question_marks():
    def edit(p):
        p["phases"][0]["sections"][0]["marks_per_question_varies"] = True
        del p["phases"][0]["sections"][0]["question_count"]
        del p["evidence"][4]
    codes = _codes(_pack(edit))
    assert "negative_marking_unnormalisable" not in codes
    assert "marks_varies_absolute" not in codes


def test_two_sections_may_not_replace_the_same_live_section():
    def edit(p):
        for section in p["phases"][0]["sections"]:
            section["replaces_section_label"] = "Old Paper"
    assert "duplicate_replace_target" in _codes(_pack(edit))
    one = _pack(lambda p: p["phases"][0]["sections"][0].update(replaces_section_label="Old Paper"))
    assert "duplicate_replace_target" not in _codes(one)


def test_replaces_section_label_must_not_be_blank():
    with pytest.raises(ValidationError):
        Pack.model_validate(_pack(lambda p: p["phases"][0]["sections"][0].update(replaces_section_label="")))


def test_objective_section_needs_negative_marking():
    def edit(p):
        del p["phases"][0]["sections"][0]["negative_marking"]
        del p["evidence"][6]
    assert "negative_marking_missing" in _codes(_pack(edit))


def test_answer_mode_conflict():
    assert "answer_mode_conflict" in _codes(
        _pack(lambda p: p["phases"][1]["sections"][0].update(answer_mode="objective")))


def test_duplicates():
    def dup_phase(p):
        p["phases"][1]["phase_slug"] = "phase-i"
    def dup_section(p):
        p["phases"][0]["sections"][1]["subjects"][0] = dict(p["phases"][0]["sections"][0]["subjects"][0])
        p["phases"][0]["sections"][1]["section_label"] = "REASONING"
    def dup_subject(p):
        p["phases"][0]["sections"][1]["subjects"].append(dict(p["phases"][0]["sections"][1]["subjects"][0]))
    assert "duplicate_phase" in _codes(_pack(dup_phase))
    assert "duplicate_section" in _codes(_pack(dup_section))
    assert "duplicate_subject" in _codes(_pack(dup_subject))


def test_evidence_coverage():
    assert "evidence_missing" in _codes(_pack(lambda p: p["evidence"].pop(0)))
    assert "evidence_duplicate" in _codes(_pack(lambda p: p["evidence"].append(dict(p["evidence"][0]))))
    assert "evidence_value_mismatch" in _codes(_pack(lambda p: p["evidence"][0].update(claim_value=99)))
    assert "evidence_unclaimed" in _codes(
        _pack(lambda p: p["evidence"].append({**p["evidence"][0], "field_path": "phases.1.total_marks"})))


def test_quotes_are_checked_against_the_server_text():
    assert "evidence_quote_not_found" in _codes(
        _pack(lambda p: p["evidence"][0].update(quote="Total 100 200 Time: 180 minutes 120")))
    assert "evidence_number_missing" in _codes(
        _pack(lambda p: p["evidence"][4].update(quote="Reasoning 40 100")))
    assert "evidence_quote_length" in _codes(_pack(lambda p: p["evidence"][4].update(quote="Reasoning")))
    assert "page_out_of_bounds" in _codes(_pack(lambda p: p["evidence"][4].update(page_start=3, page_end=3)))


@pytest.mark.parametrize("path, value, quote, ok", [
    ("phases.0.negative_marking", "1/3", "one-third of the marks", True),
    ("phases.0.negative_marking", "1/4", "1/4th of marks assigned", True),
    ("phases.0.negative_marking", "1/4", "one-third of the marks", False),
    # A fraction is matched whole, never inside another number (PR #1306 review).
    ("phases.0.negative_marking", "1/3", "deduction of 11/30 marks", False),
    ("phases.0.negative_marking", "1/4", "deduction of 11/40 marks", False),
    ("phases.0.negative_marking", "1/3", "deduction of 1/30 marks", False),
    ("phases.0.negative_marking", "1/3", "a penalty of 1/3.5 marks", False),
    ("phases.0.negative_marking", "1/3", "a penalty of (1/3) of the marks.", True),
    ("phases.0.negative_marking", "1/3", "1/3rd marks will be deducted", True),
    ("phases.0.negative_marking", "none", "There is no negative marking", True),
    ("phases.0.negative_marking", "0.50", "negative marking of 0.50 marks", True),
    ("phases.0.duration_mins", 120, "Total 200 2 hours", True),
    ("phases.0.duration_mins", 60, "will get one hour to complete", True),
    ("phases.0.duration_mins", 90, "Total 200 2 hours", False),
])
def test_claim_in_quote(path, value, quote, ok):
    assert claim_in_quote(path, value, quote) is ok


def test_missing_sources():
    def edit(p):
        p["source"]["manifest_path"] = "workbench/nowhere.manifest.json"
    assert "manifest_missing" in _codes(_pack(edit))
    assert "source_path_invalid" in _codes(_pack(lambda p: p["source"].update(text_path="../../etc/passwd")))


def test_cli(capsys, tmp_path):
    assert main([str(FIXTURES / "synthetic-pattern-2026.json"), "--repo-root", str(REPO_ROOT)]) == 0
    assert json.loads(capsys.readouterr().out)["ok"] is True
    bad = tmp_path / "bad.json"
    bad.write_text("{", encoding="utf-8")
    assert main([str(bad)]) == 1
    schema = tmp_path / "schema.json"
    assert main(["--write-schema", str(schema)]) == 0
    assert json.loads(schema.read_text(encoding="utf-8"))["$id"] == "pattern-pack.schema.json"


# ── the authored packs (§F) ────────────────────────────────────────────────

_AUTHORED = sorted(WORKBENCH.glob("*/*.json"))


def test_the_authored_packs_are_the_expected_set():
    assert [f"{p.parent.name}/{p.name}" for p in _AUTHORED] == sorted([
        "ifsca-grade-a/2025-phase-i.json", "ifsca-grade-a/2025-phase-ii.json",
        "national-nabard-grade-a/2025-phase-i.json", "national-nabard-grade-a/2025-phase-ii.json",
        "national-ssc-combined-graduate-level-cgl/2026-tier-i.json",
        "national-ssc-combined-graduate-level-cgl/2026-tier-ii.json",
        "national-ssc-combined-higher-secondary-level-chsl/2026-tier-i.json",
        "national-ssc-combined-higher-secondary-level-chsl/2026-tier-ii.json",
        "national-ssc-cpo-delhi-police-capf-sub-inspector/2026-paper-i.json",
        "national-ssc-cpo-delhi-police-capf-sub-inspector/2026-paper-ii.json",
        "national-ssc-gd-constable/2026-cbt.json",
        "national-ssc-multi-tasking-staff-mts-havaldar/2025-cbt.json",
        "pfrda-grade-a/2026-phase-i.json", "pfrda-grade-a/2026-phase-ii.json",
        "sebi-grade-a/2025-phase-i.json", "sebi-grade-a/2025-phase-ii.json",
        "upsc-cse/2026-mains.json", "upsc-cse/2026-prelims.json",
    ] + _PATTERN_DATA_5 + _PACK_SEL_1)


#: PATTERN-DATA-5 (2026-12-14): notices with a local official PDF and a structure the format can state.
_PATTERN_DATA_5 = [
    "ibps-po/2026-mains.json", "ibps-po/2026-prelims.json",
    "national-ibps-clerk/2026-mains.json", "national-ibps-clerk/2026-prelims.json",
    "national-ibps-rrb-office-assistant/2026-mains.json", "national-ibps-rrb-office-assistant/2026-prelims.json",
    "national-ibps-rrb-officer-scale-i-ii-iii/2026-mains.json",
    "national-ibps-rrb-officer-scale-i-ii-iii/2026-prelims.json",
    "national-rbi-assistant/2025-mains.json", "national-rbi-assistant/2025-prelims.json",
    "national-sbi-clerk-junior-associate/2026-mains.json", "national-sbi-clerk-junior-associate/2026-prelims.json",
    "sbi-po/2026-mains.json",
    # COV-WAVES-1 D9 (owner, 2026-12-14): prelims section marks = questions, 1 mark each (the notice gives
    # only "Total Maximum Marks 100").
    "sbi-po/2026-prelims.json",
    # COV-WAVES-1 D4: question counts from UPSC's own question papers (secondary_web, upsc.gov.in).
    "national-upsc-combined-defence-services-cds/2027-written-exam.json",
    "national-upsc-national-defence-academy-naval-academy-nda-na/2027-written-exam.json",
    # COV-WAVES-1 D5: the 2026 notice's pattern carried to the 2027 cycle (cycle.pattern_from_year).
    "national-upsc-capf-assistant-commandant/2027-written.json",
    "national-upsc-indian-forest-service/2027-cse-prelims.json",
    # COV-WAVES-1-FIX1 F5: the D7 hold lifts; CAT-WAVES-1 defines teaching-research-aptitude from the UGC Paper-I
    # syllabus (workbench/eligibility/sources/national-ugc-net/paper-i-syllabus.*).
    "national-ugc-net/2026-cbt.json",
]

#: PACK-SEL-1 (E5): the D2 hold lifts; the Civil / Electrical / Mechanical sections are electives, group "branch".
_PACK_SEL_1 = [
    "national-ssc-junior-engineer-je/2026-paper-i.json", "national-ssc-junior-engineer-je/2026-paper-ii.json",
]

#: Held out of staging (workbench/pattern/held, see its README). Nothing is held now: UGC NET's D7 hold lifted
#: in COV-WAVES-1-FIX1 and SSC JE's D2 hold in PACK-SEL-1. A held pack must still lint clean.
_HELD = sorted(WORKBENCH.parent.glob("held/*/*.json"))


@pytest.mark.parametrize("path", _AUTHORED, ids=lambda p: f"{p.parent.name}/{p.stem}")
def test_authored_pack_lints_clean(path):
    report = lint_file(path, repo_root=REPO_ROOT)
    assert report["ok"], report["errors"]
    pack = Pack.model_validate(json.loads(path.read_text(encoding="utf-8")))
    assert path.parent.name == pack.exam_slug
    assert pack.phases[0].phase_slug == _LIVE_PHASE_SLUGS.get(f"{path.parent.name}/{path.name}", path.stem.split("-", 1)[1])
    assert path.stem.startswith(f"{pack.cycle.year}-")


#: Packs whose live phase slug differs from the file name (operator-confirmed live values).
_LIVE_PHASE_SLUGS = {
    "pfrda-grade-a/2026-phase-i.json": "pfrda-grade-a-phase-1-2025",
    "pfrda-grade-a/2026-phase-ii.json": "pfrda-grade-a-phase-2-2025",
    "ifsca-grade-a/2025-phase-i.json": "ifsca-grade-a-phase-1-2025",
    "ifsca-grade-a/2025-phase-ii.json": "ifsca-grade-a-phase-2-2025",
    "national-nabard-grade-a/2025-phase-i.json": "phase-1",
    "national-nabard-grade-a/2025-phase-ii.json": "phase-2",
    "sebi-grade-a/2025-phase-i.json": "sebi-grade-a-phase-1-2025",
    "sebi-grade-a/2025-phase-ii.json": "sebi-grade-a-phase-2-2025",
}


def _authored(name: str) -> dict:
    return json.loads((WORKBENCH / name).read_text(encoding="utf-8"))


def test_upsc_mains_lists_exactly_one_gs_i_section():
    pack = _authored("upsc-cse/2026-mains.json")
    labels = [s["section_label"] for s in pack["phases"][0]["sections"]]
    assert labels.count("General Studies I") == 1
    assert len(labels) == len(set(labels))


def test_upsc_mains_papers_map_to_their_own_subjects():
    pack = _authored("upsc-cse/2026-mains.json")
    subjects = {s["section_label"]: [ref.get("subject_id") for ref in s["subjects"]]
                for s in pack["phases"][0]["sections"]}
    assert subjects["Essay"] == ["cb2e0c7a-3bd9-498f-b7bd-2ac8f83b4f2a"]
    assert subjects["General Studies I"] == ["eb068a46-a983-43d6-8ca7-73f640007681"]
    assert subjects["General Studies II"] == ["da0d2e05-d3d2-4af6-bb09-4d0b7b46b3ce"]
    assert subjects["General Studies III"] == ["7375df42-408e-4d2a-b7db-6de493fa106a"]
    assert subjects["General Studies IV (Ethics)"] == ["dad98c7b-e20d-4ebf-aa27-2969286675ea"]
    text = json.dumps(pack)
    assert "09db7afb" not in text and "subject_slug" not in text


def test_ssc_tier_ii_has_no_statistics_paper_and_no_phase_totals():
    pack = _authored("national-ssc-combined-graduate-level-cgl/2026-tier-ii.json")
    phase = pack["phases"][0]
    assert not any("statistics" in s["section_label"].lower() for s in phase["sections"])
    assert not any("statistics" in e["quote"].lower() for e in pack["evidence"])
    assert phase.get("total_questions") is None and phase.get("total_marks") is None


def test_nabard_phase_ii_objective_paper_is_never_averaged():
    pack = _authored("national-nabard-grade-a/2025-phase-ii.json")
    objective = next(s for s in pack["phases"][0]["sections"] if s["answer_mode"] == "objective")
    assert objective["section_label"] == "Paper II: ESI & ARD (Objective)"
    assert objective["marks_per_question_varies"] is True
    assert per_question_penalty(objective["negative_marking"], objective["marks"], objective["question_count"],
                                varies=True) is None
    varying = [s["section_label"] for p in (_authored(f"{a.parent.name}/{a.name}") for a in _AUTHORED)
               for ph in p["phases"] for s in ph["sections"] if s.get("marks_per_question_varies")]
    assert varying == ["Paper II: ESI & ARD (Objective)"]


#: Subjects CAT-WAVES-1 creates (not live when PATTERN-DATA-5 was written): a pack may name only these by
#: slug, and the importer resolves them at stage time (422 subject_not_resolved until CAT-WAVES-1 has run).
#: PACK-SEL-1: the SSC JE branch subjects (also resolved by slug at stage time) joined them when its hold lifted.
_SLUG_SUBJECTS_ALLOWED = {"mathematics-senior-secondary", "teaching-research-aptitude",
                          "civil-engineering", "mechanical-engineering", "electrical-engineering"}
_HELD_SLUG_SUBJECTS_ALLOWED: set[str] = set()


def test_no_authored_pack_names_a_subject_by_slug():
    for path in _AUTHORED:
        pack = json.loads(path.read_text(encoding="utf-8"))
        slugs = {s["subject_slug"] for ph in pack["phases"] for sec in ph["sections"] for s in sec["subjects"]
                 if "subject_slug" in s}
        assert slugs <= _SLUG_SUBJECTS_ALLOWED, (path.name, slugs - _SLUG_SUBJECTS_ALLOWED)
    for path in _HELD:
        pack = json.loads(path.read_text(encoding="utf-8"))
        slugs = {s["subject_slug"] for ph in pack["phases"] for sec in ph["sections"] for s in sec["subjects"]
                 if "subject_slug" in s}
        assert slugs <= _HELD_SLUG_SUBJECTS_ALLOWED, (path.name, slugs - _HELD_SLUG_SUBJECTS_ALLOWED)


def test_held_packs_are_the_expected_set_and_lint_clean():
    assert [f"{p.parent.name}/{p.name}" for p in _HELD] == []
    for path in _HELD:
        report = lint_file(path, repo_root=REPO_ROOT)
        assert report["ok"], (path.name, report["errors"])


def test_carried_forward_packs_cite_the_earlier_notice():
    for name, year, notice in [("national-upsc-capf-assistant-commandant/2027-written.json", 2027, 2026),
                               ("national-upsc-indian-forest-service/2027-cse-prelims.json", 2027, 2026)]:
        pack = Pack.model_validate(_authored(name))
        assert (pack.cycle.year, pack.cycle.pattern_from_year) == (year, notice)
        assert pack.source.manifest_path.endswith(f"/{notice}.manifest.json")
        assert pack.cycle.pattern_note() == f"pattern from {notice} notice"
        report = lint_file(WORKBENCH / name, repo_root=REPO_ROOT)
        assert "pattern_carried_forward" in [w["code"] for w in report["warnings"]]


_UPSC_2027 = ["national-upsc-combined-defence-services-cds/2027-written-exam.json",
              "national-upsc-national-defence-academy-naval-academy-nda-na/2027-written-exam.json",
              "national-upsc-capf-assistant-commandant/2027-written.json",
              "national-upsc-indian-forest-service/2027-cse-prelims.json"]


def test_upsc_question_counts_cite_upsc_question_papers_as_official_documents():
    """F3: the counts the notices do not state come from UPSC's own question papers, cited as
    official_document (url, sha256, page), never secondary_web."""
    for name in _UPSC_2027:
        pack = _authored(name)
        external = [ev for ev in pack["evidence"] if ev.get("kind", "pdf") != "pdf"]
        assert external and all(ev["kind"] == "official_document" for ev in external), name
        for ev in external:
            assert ev["url"].startswith("https://www.upsc.gov.in/uploads/"), (name, ev["url"])
        counts = {ev["field_path"] for ev in external if ev["field_path"].endswith(".question_count")}
        sections = {f"phases.0.sections.{j}.question_count" for j, sec in enumerate(pack["phases"][0]["sections"])
                    if sec.get("question_count") is not None}
        assert counts == sections, name


#: The source rule (F3, locked 2026-12-14): secondary_web never proves a pack field. The one pack that
#: predates it keeps its two question counts until it is re-authored; no other pack may carry one.
_SECONDARY_WEB_GRANDFATHERED = {"upsc-cse/2026-prelims.json"}


def test_no_new_pack_proves_a_field_with_secondary_web():
    for path in _AUTHORED + _HELD:
        name = f"{path.parent.name}/{path.name}"
        kinds = {ev.get("kind", "pdf") for ev in json.loads(path.read_text(encoding="utf-8"))["evidence"]}
        if name in _SECONDARY_WEB_GRANDFATHERED:
            continue
        assert "secondary_web" not in kinds, name


def test_nda_general_ability_test_is_two_parts_of_one_paper():
    pack = _authored("national-upsc-national-defence-academy-naval-academy-nda-na/2027-written-exam.json")
    phase = pack["phases"][0]
    assert [(p["label"], p["duration_mins"]) for p in phase["papers"]] == [
        ("Paper I: Mathematics", 150), ("Paper II: General Ability Test", 150)]
    rows = [(s["section_label"], s["question_count"], s["marks"], s["paper"],
             [r.get("subject_id") or r.get("subject_slug") for r in s["subjects"]]) for s in phase["sections"]]
    assert rows == [
        ("Mathematics", 120, 300, "Paper I: Mathematics", ["mathematics-senior-secondary"]),
        ("Part A — English", 50, 200, "Paper II: General Ability Test", ["55555555-5555-5555-5555-555555555552"]),
        ("Part B — General Knowledge", 100, 400, "Paper II: General Ability Test",
         ["cf18392b-3ee8-4046-b6bf-8a0b415bf209"])]
    ranges = {ev["field_path"]: ev.get("item_range") for ev in pack["evidence"]
              if ev.get("kind") == "official_document"}
    assert ranges["phases.0.sections.1.question_count"] == [1, 50]
    assert ranges["phases.0.sections.2.question_count"] == [51, 150]


def test_sbi_po_prelims_marks_are_one_per_question_by_owner_decision_d9():
    """D9: the SBI PO 2026 notice states the prelims counts (40/30/30) and "Total Maximum Marks 100", not
    per-section marks. The owner set 1 mark per question; the sections must add up to the stated total."""
    pack = _authored("sbi-po/2026-prelims.json")
    phase = pack["phases"][0]
    assert [(s["section_label"], s["question_count"], s["marks"]) for s in phase["sections"]] == [
        ("English Language", 40, 40), ("Quantitative Aptitude", 30, 30), ("Reasoning Ability", 30, 30)]
    assert sum(s["marks"] for s in phase["sections"]) == phase["total_marks"] == 100
    assert all(s["negative_marking"] == {"form": "fraction", "value": "1/4"} for s in phase["sections"])
