"""PACK-SEL-1 — ``selection_kind`` / ``elective_group`` in pattern packs (E1, E4, E5).

Model + linter (kinds, the group rules, the totals of a paper with a choice),
the importer plan (the fields ride in the plan only for a section that names
``selection_kind``) and the commit (the in-memory ``PatternPackSB`` mirrors
migration 359). The SQL itself: ``tests/test_pack_sel_1_migration.py``.
"""
from __future__ import annotations

import copy
import json

import pytest
from pydantic import ValidationError

from app.exam_intelligence.pattern_packs import importer
from app.exam_intelligence.pattern_packs.lint import lint_file
from app.exam_intelligence.pattern_packs.models import Pack, PackSection
from tests.exam_intelligence import test_pattern_pack_importer as t
from tests.exam_intelligence.test_pattern_pack_importer import ctx  # noqa: F401 — fixture
from tests.exam_intelligence.test_pattern_pack_linter import PACK, REPO_ROOT, WORKBENCH, _codes

_TOTALS = ("total_questions", "total_marks", "negative_marking")


def _pack(edit=None) -> dict:
    raw = copy.deepcopy(PACK)
    if edit:
        edit(raw)
    return raw


def _no_phase_totals(pack: dict) -> None:
    """Phase I without its totals (and their evidence): nothing to sum against."""
    for field in _TOTALS:
        pack["phases"][0].pop(field, None)
    pack["evidence"] = [e for e in pack["evidence"]
                        if e["field_path"] not in {f"phases.0.{f}" for f in _TOTALS}]


def _branches(pack: dict, group="branch") -> None:
    """Both Phase I sections become one elective group."""
    _no_phase_totals(pack)
    for section in pack["phases"][0]["sections"]:
        section.update(selection_kind="elective", elective_group=group)


# ── model ───────────────────────────────────────────────────────────────────

def test_a_section_is_compulsory_unless_the_pack_says_otherwise():
    section = Pack.model_validate(PACK).phases[0].sections[0]
    assert (section.selection_kind, section.elective_group, section.names_selection) == ("compulsory", None, False)


@pytest.mark.parametrize("kind", ["compulsory", "elective", "qualifying"])
def test_the_three_kinds_validate(kind):
    raw = _pack(lambda p: p["phases"][0]["sections"][0].update(selection_kind=kind))
    section = Pack.model_validate(raw).phases[0].sections[0]
    assert section.selection_kind == kind and section.names_selection


@pytest.mark.parametrize("edit", [
    lambda s: s.update(selection_kind="optional"),
    lambda s: s.update(selection_kind="elective", elective_group="Branch A"),
    lambda s: s.update(selection_kind="elective", elective_group=""),
])
def test_unknown_kinds_and_bad_group_names_are_schema_errors(edit):
    with pytest.raises(ValidationError):
        Pack.model_validate(_pack(lambda p: edit(p["phases"][0]["sections"][0])))


# ── linter ──────────────────────────────────────────────────────────────────

def test_an_elective_group_of_two_sections_lints_clean():
    assert _codes(_pack(_branches)) == []


def test_an_elective_section_needs_its_group():
    def edit(p):
        _branches(p)
        del p["phases"][0]["sections"][0]["elective_group"]
    assert "elective_group_missing" in _codes(_pack(edit))


@pytest.mark.parametrize("kind", ["compulsory", "qualifying"])
def test_only_an_elective_section_names_a_group(kind):
    edit = lambda p: p["phases"][0]["sections"][0].update(selection_kind=kind, elective_group="branch")  # noqa: E731
    assert "elective_group_unexpected" in _codes(_pack(edit))


def test_a_phase_has_at_most_one_elective_group():
    def edit(p):
        _branches(p)
        p["phases"][0]["sections"][1]["elective_group"] = "language"
    codes = _codes(_pack(edit))
    assert "elective_group_multiple" in codes and codes.count("elective_group_single") == 2


def test_a_group_of_one_is_no_choice():
    def edit(p):
        _no_phase_totals(p)
        p["phases"][0]["sections"][0].update(selection_kind="elective", elective_group="branch")
    assert _codes(_pack(edit)) == ["elective_group_single"]


def test_phase_totals_count_the_elective_group_once():
    # Reasoning 50 + ONE of two 50-question branches = 100 / 200, as the fixture states.
    def edit(p):
        sections = p["phases"][0]["sections"]
        twin = copy.deepcopy(sections[1])
        twin.update(section_label="Branch B", sort_order=3, subjects=[{"subject_id": t.E}])
        sections.append(twin)
        for field in ("question_count", "marks", "negative_marking"):
            ev = next(e for e in p["evidence"] if e["field_path"] == f"phases.0.sections.1.{field}")
            p["evidence"].append({**ev, "field_path": f"phases.0.sections.2.{field}"})
        for s in sections[1:]:
            s.update(selection_kind="elective", elective_group="branch")
    assert _codes(_pack(edit)) == []

    def three_plain(p):
        edit(p)
        for s in p["phases"][0]["sections"]:
            s.pop("selection_kind", None), s.pop("elective_group", None)
    assert set(_codes(_pack(three_plain))) == {"question_count_sum_mismatch", "marks_sum_mismatch"}

    def unequal(p):
        edit(p)
        p["phases"][0]["sections"][2]["question_count"] = 40
        next(e for e in p["evidence"]
             if e["field_path"] == "phases.0.sections.2.question_count")["claim_value"] = 40
    assert "elective_group_unequal" in _codes(_pack(unequal))


def test_a_qualifying_section_may_sit_inside_or_outside_the_phase_total():
    inside = lambda p: p["phases"][0]["sections"][1].update(selection_kind="qualifying")  # noqa: E731
    assert _codes(_pack(inside)) == []

    def outside(p):
        inside(p)
        p["phases"][0].update(total_questions=50, total_marks=100)
        for field, value in (("total_questions", 50), ("total_marks", 100)):
            next(e for e in p["evidence"] if e["field_path"] == f"phases.0.{field}")["claim_value"] = value
    codes = _codes(_pack(outside))
    assert "question_count_sum_mismatch" not in codes and "marks_sum_mismatch" not in codes

    def neither(p):
        outside(p)
        p["phases"][0]["total_questions"] = 70
    assert "question_count_sum_mismatch" in _codes(_pack(neither))


# ── importer: plan + commit ─────────────────────────────────────────────────

def _sections(ctx, import_id):
    return t._imp(ctx, import_id)["plan"]["phases"][0]["sections"]


def _summary(ctx, import_id):
    """The dry-run report's sections (what scripts/pattern_pack.ps1 prints)."""
    return ctx.client.get(f"{t._BASE}/{import_id}").json()["report"]["plan"]["phases"][0]["sections"]


def test_selection_fields_are_absent_for_a_section_that_does_not_name_them():
    plain = PackSection.model_validate(PACK["phases"][0]["sections"][0])
    assert importer._selection_fields(plain) == {}
    named = PackSection.model_validate({**PACK["phases"][0]["sections"][0], "selection_kind": "compulsory"})
    assert importer._selection_fields(named) == {"selection_kind": "compulsory", "elective_group": None}


def test_a_pack_without_selection_kinds_plans_exactly_as_before(ctx):
    import_id = t._ready(ctx, t.REPLACE_PACK)
    for section in _sections(ctx, import_id):
        assert "selection_kind" not in section and "elective_group" not in section
    for section in _summary(ctx, import_id):
        assert "selection_kind" not in section and "elective_group" not in section


def test_selection_fields_ride_in_the_plan_and_the_commit_writes_them(ctx):
    pack = json.loads(t.REPLACE_PACK)
    pack["phases"][0]["sections"][1]["selection_kind"] = "qualifying"
    import_id = t._ready(ctx, json.dumps(pack).encode())
    first, second = _sections(ctx, import_id)
    assert "selection_kind" not in first
    assert (second["selection_kind"], second["elective_group"]) == ("qualifying", None)
    imp = t._imp(ctx, import_id)
    assert imp["plan_sha256"] == importer.plan_sha256(imp["plan"])
    assert [s.get("selection_kind") for s in _summary(ctx, import_id)] == [None, "qualifying"]

    r = ctx.client.post(f"{t._BASE}/{import_id}/commit")
    assert r.status_code == 200, r.text
    assert t._section(ctx, t.S_REF)["selection_kind"] == "qualifying"
    assert t._section(ctx, t.S_KEEP)["selection_kind"] == "compulsory"   # not named: untouched
    assert t._section(ctx, t.S_ELEC)["selection_kind"] == "elective"     # 287 elective, absent: kept


def test_an_elective_group_commits_with_its_group_and_the_per_mock_marker(ctx):
    pack = json.loads(t.REPLACE_PACK)
    _branches(pack)
    import_id = t._ready(ctx, json.dumps(pack).encode())
    assert [(s["selection_kind"], s["elective_group"]) for s in _sections(ctx, import_id)] == [
        ("elective", "branch"), ("elective", "branch")]
    r = ctx.client.post(f"{t._BASE}/{import_id}/commit")
    assert r.status_code == 200, r.text
    for sid in (t.S_KEEP, t.S_REF):
        row = t._section(ctx, sid)
        assert (row["selection_kind"], row["elective_group"]) == ("elective", "branch")
        assert row["metadata"]["elective_choice"] == "per_mock"
    # The 287 study-choice elective the pack does not list keeps no per-mock marker.
    assert "elective_choice" not in (t._section(ctx, t.S_ELEC).get("metadata") or {})


# ── SSC JE (E5) ─────────────────────────────────────────────────────────────

@pytest.mark.parametrize("name, compulsory", [
    ("2026-paper-i.json", ["General Intelligence and Reasoning", "General Awareness"]),
    ("2026-paper-ii.json", []),
])
def test_ssc_je_branch_sections_are_one_elective_group(name, compulsory):
    path = WORKBENCH / "national-ssc-junior-engineer-je" / name
    report = lint_file(path, repo_root=REPO_ROOT)
    assert report["ok"], report["errors"]
    (phase,) = Pack.model_validate(json.loads(path.read_text(encoding="utf-8"))).phases
    assert [s.section_label for s in phase.sections if s.selection_kind == "compulsory"] == compulsory
    branches = [s for s in phase.sections if s.selection_kind == "elective"]
    assert [s.section_label for s in branches] == [
        "Part-A General Engineering (Civil & Structural)",
        "Part-B General Engineering (Electrical)",
        "Part-C General Engineering (Mechanical)",
    ]
    assert {s.elective_group for s in branches} == {"branch"}
    assert not any(s.selection_kind == "qualifying" for s in phase.sections)


def test_no_other_authored_pack_names_a_selection_kind():
    """Every pack that predates PACK-SEL-1 is byte-unchanged: none carries the new fields."""
    for path in sorted(WORKBENCH.glob("*/*.json")):
        if path.parent.name == "national-ssc-junior-engineer-je":
            continue
        text = path.read_text(encoding="utf-8")
        assert "selection_kind" not in text and "elective_group" not in text, path.name
