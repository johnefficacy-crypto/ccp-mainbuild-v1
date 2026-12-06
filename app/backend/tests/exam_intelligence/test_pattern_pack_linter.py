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
    ({"form": "fraction", "value": "1/3"}, 2, 1, "-0.67"),
    ({"form": "fraction", "value": "1/4"}, 1, 1, "-0.25"),
    ({"form": "absolute", "value": "0.50"}, None, None, "-0.50"),
    ({"form": "none"}, None, None, "0"),
    ({"form": "fraction", "value": "1/3"}, 200, 100, "-0.67"),   # 2 marks per question
    ({"form": "fraction", "value": "1/4"}, 25, 20, "-0.31"),     # 1.25 per question, ROUND_HALF_UP
    ({"form": "fraction", "value": "1/4"}, 50, 30, "-0.42"),
    ({"form": "absolute", "value": "1"}, None, None, "-1.00"),
    ({"form": "absolute", "value": "0"}, None, None, "0"),
])
def test_normalisation_table(marking, marks, count, expected):
    assert per_question_penalty(marking, marks, count) == expected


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
    assert [f"{p.parent.name}/{p.name}" for p in _AUTHORED] == [
        "ifsca-grade-a/2025-phase-i.json", "ifsca-grade-a/2025-phase-ii.json",
        "national-nabard-grade-a/2025-phase-i.json", "national-nabard-grade-a/2025-phase-ii.json",
        "national-ssc-combined-graduate-level-cgl/2026-tier-i.json",
        "national-ssc-combined-graduate-level-cgl/2026-tier-ii.json",
        "pfrda-grade-a/2026-phase-i.json", "pfrda-grade-a/2026-phase-ii.json",
        "upsc-cse/2026-mains.json",
    ]


@pytest.mark.parametrize("path", _AUTHORED, ids=lambda p: f"{p.parent.name}/{p.stem}")
def test_authored_pack_lints_clean(path):
    report = lint_file(path, repo_root=REPO_ROOT)
    assert report["ok"], report["errors"]
    pack = Pack.model_validate(json.loads(path.read_text(encoding="utf-8")))
    assert path.parent.name == pack.exam_slug
    assert path.stem == f"{pack.cycle.year}-{pack.phases[0].phase_slug}"


def test_upsc_mains_lists_exactly_one_gs_i_section():
    pack = json.loads((WORKBENCH / "upsc-cse" / "2026-mains.json").read_text(encoding="utf-8"))
    labels = [s["section_label"] for s in pack["phases"][0]["sections"]]
    assert sum(1 for label in labels if label.endswith("General Studies-I")) == 1
    assert len(labels) == len(set(labels))
