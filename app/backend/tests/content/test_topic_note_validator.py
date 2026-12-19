"""Tests for the topic-note validator (SUBJ-SCHEMA-2, moved by NOTES-1).

The implementation is ``app.content.topic_note_validator`` (decision Q1); the
repo-root ``scripts/validate_topic_note.py`` is a thin CLI over it, smoke-tested
at the bottom of this file.
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import pytest

from app.content import topic_note_validator as vtn

HERE = Path(__file__).resolve().parent
REPO_ROOT = Path(__file__).resolve().parents[4]
FIXTURE = HERE / "fixtures" / "topic_note" / "fin-tvm-annuities.json"

TODAY = dt.date(2026, 12, 1)


@pytest.fixture
def note() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def errs(rep) -> str:
    return "\n".join(rep.errors)


def test_schema_file_is_valid_draft_2020_12():
    vtn.Draft202012Validator.check_schema(vtn.load_schema())


def test_fixture_passes(note):
    rep = vtn.validate_note(note, today=TODAY)
    assert rep.ok, errs(rep)
    assert rep.info["section_keys"] == ["ordinary-annuity", "annuity-due", "perpetuity", "rates"]


def test_fixture_is_flagged_thin_not_failed(note):
    rep = vtn.validate_note(note, today=TODAY)
    assert any("too thin" in w for w in rep.warnings)


# ---- structural -----------------------------------------------------------

def test_wrong_schema_id_fails(note):
    note["schema"] = "ccp.topic_note/v0"
    assert not vtn.validate_note(note, today=TODAY).ok


def test_unknown_exam_slug_fails(note):
    note["exams"] = ["ssc-cgl"]
    assert "exams" in errs(vtn.validate_note(note, today=TODAY))


def test_unknown_top_level_field_fails(note):
    note["extras"] = {}
    assert not vtn.validate_note(note, today=TODAY).ok


@pytest.mark.parametrize("bad", ["Annuity-Due", "1st", "a", "has space", "under_score"])
def test_section_key_format(note, bad):
    note["sections"][0]["key"] = bad
    assert not vtn.validate_note(note, today=TODAY).ok


def test_remember_needs_prompt_and_answer(note):
    del note["remember"][0]["answer"]
    assert not vtn.validate_note(note, today=TODAY).ok


def test_remember_bounds(note):
    note["remember"] = note["remember"][:2]
    assert not vtn.validate_note(note, today=TODAY).ok


def test_unknown_block_type_fails(note):
    note["sections"][0]["blocks"].append({"type": "html", "text": "<b>x</b>"})
    assert not vtn.validate_note(note, today=TODAY).ok


def test_block_extra_property_fails(note):
    note["sections"][0]["blocks"][0]["html"] = "<b>x</b>"
    assert not vtn.validate_note(note, today=TODAY).ok


def test_subsection_cannot_nest(note):
    note["sections"][0]["blocks"].append(
        {"type": "subsection", "title": "Outer", "blocks": [
            {"type": "subsection", "title": "Inner", "blocks": [{"type": "paragraph", "text": "x"}]}]}
    )
    assert not vtn.validate_note(note, today=TODAY).ok


def test_subsection_with_leaf_blocks_passes(note):
    note["sections"][0]["blocks"].append(
        {"type": "subsection", "title": "Outer", "blocks": [{"type": "paragraph", "text": "Nested text."}]}
    )
    assert vtn.validate_note(note, today=TODAY).ok


# ---- keys (N1, N2) --------------------------------------------------------

def test_duplicate_section_key(note):
    note["sections"][1]["key"] = "ordinary-annuity"
    assert "duplicate section key" in errs(vtn.validate_note(note, today=TODAY))


def test_duplicate_remember_key(note):
    note["remember"][1]["key"] = note["remember"][0]["key"]
    assert "duplicate key" in errs(vtn.validate_note(note, today=TODAY))


def test_remember_section_key_must_resolve(note):
    note["remember"][0]["section_key"] = "missing-section"
    assert "does not match any section" in errs(vtn.validate_note(note, today=TODAY))


def test_replaces_cannot_name_live_key(note):
    note["sections"][1]["replaces"] = ["ordinary-annuity"]
    assert "still a live section key" in errs(vtn.validate_note(note, today=TODAY))


def test_duplicate_figure_key(note):
    note["sections"][3]["blocks"].append(
        {"type": "svg_figure", "key": "repo-rate", "alt": "duplicate key svg",
         "svg": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><line x1="0" y1="0" x2="10" y2="10" stroke="black"/></svg>'}
    )
    assert "duplicate key 'repo-rate'" in errs(vtn.validate_note(note, today=TODAY))


# ---- immutability against previous ---------------------------------------

def test_removed_key_without_replaces_fails(note):
    prev = copy.deepcopy(note)
    note["sections"][2]["key"] = "perpetuities"
    assert "removed without a replaces" in errs(vtn.validate_note(note, today=TODAY, previous=prev))


def test_renamed_key_with_replaces_passes(note):
    prev = copy.deepcopy(note)
    note["sections"][2]["key"] = "perpetuities"
    note["sections"][2]["replaces"] = ["perpetuity"]
    note["remember"][2]["section_key"] = "perpetuities"
    rep = vtn.validate_note(note, today=TODAY, previous=prev)
    assert rep.ok, errs(rep)


def test_card_code_change_fails(note):
    prev = copy.deepcopy(note)
    note["card_code"] = "fin-tvm-annuities-v2"
    assert "card_code changed" in errs(vtn.validate_note(note, today=TODAY, previous=prev))


def test_removed_remember_key_warns(note):
    prev = copy.deepcopy(note)
    note["remember"].pop()
    rep = vtn.validate_note(note, today=TODAY, previous=prev)
    assert rep.ok and any("remember keys removed" in w for w in rep.warnings)


# ---- caps, length, est_minutes -------------------------------------------

def test_one_line_word_cap(note):
    note["one_line"] = " ".join(["word"] * 36)
    assert "exceeds cap 35" in errs(vtn.validate_note(note, today=TODAY))


def test_confusion_difference_cap(note):
    note["sections"][1]["blocks"][2]["difference"] = " ".join(["x"] * 21)
    assert "exceeds cap 20" in errs(vtn.validate_note(note, today=TODAY))


def test_est_minutes_out_of_tolerance(note):
    note["est_minutes"] = 30
    assert "outside 25%" in errs(vtn.validate_note(note, today=TODAY))


def test_est_minutes_absent_warns(note):
    del note["est_minutes"]
    rep = vtn.validate_note(note, today=TODAY)
    assert rep.ok and any("est_minutes absent" in w for w in rep.warnings)


def test_over_max_words_fails(note):
    note["sections"][0]["blocks"].extend(
        {"type": "paragraph", "text": " ".join(["word"] * 600)} for _ in range(12)
    )
    note["est_minutes"] = None
    del note["est_minutes"]
    assert "Split it" in errs(vtn.validate_note(note, today=TODAY))


def test_table_row_width(note):
    note["sections"][2]["blocks"][1]["rows"].append(["only one cell", "two"])
    assert "expected 3" in errs(vtn.validate_note(note, today=TODAY))


# ---- figures --------------------------------------------------------------

def test_stale_figure_warns_not_fails(note):
    rep = vtn.validate_note(note, today=dt.date(2026, 12, 9))
    assert rep.ok and any("re-check" in w for w in rep.warnings)


def test_stale_by_before_as_of_fails(note):
    note["sections"][3]["blocks"][1]["items"][0]["stale_by"] = "2026-09-01"
    assert "before as_of" in errs(vtn.validate_note(note, today=TODAY))


def test_figure_needs_revised_at(note):
    del note["sections"][3]["blocks"][1]["items"][0]["revised_at"]
    assert not vtn.validate_note(note, today=TODAY).ok


# ---- svg --------------------------------------------------------------------

def _with_svg(note, svg):
    note["sections"][3]["blocks"].append({"type": "svg_figure", "key": "fig-1", "alt": "test figure", "svg": svg})
    return vtn.validate_note(note, today=TODAY)


def test_svg_allowed(note):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 40">'
           '<defs><marker id="arr" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
           '<path d="M0,0 L10,5 L0,10 z"/></marker></defs>'
           '<rect x="1" y="1" width="30" height="20" fill="none" stroke="black"/>'
           '<line x1="31" y1="11" x2="70" y2="11" stroke="black" marker-end="url(#arr)"/>'
           '<text x="72" y="14" font-size="8">PV</text></svg>')
    rep = _with_svg(note, svg)
    assert rep.ok, errs(rep)


@pytest.mark.parametrize("svg,needle", [
    ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><script>alert(1)</script></svg>', "<script"),
    ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><rect onclick="x()" width="1" height="1"/></svg>', "event attribute"),
    ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><a href="https://x.y"><rect width="1" height="1"/></a></svg>', "<a>"),
    ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><rect style="fill:red" width="1" height="1"/></svg>', "'style'"),
    ('<svg xmlns="http://www.w3.org/2000/svg"><rect width="1" height="1"/></svg>', "viewBox"),
    ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><rect fill="url(https://x.y/a)" width="1" height="1"/></svg>', "url(#id)"),
    ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><rect width="1"', "well-formed"),
])
def test_svg_rejected(note, svg, needle):
    assert needle in errs(_with_svg(note, svg))


# ---- MCQ source_note (N4-c) ----------------------------------------------

def _mcqs(**source_note):
    return {"questions": [{"external_id": "pfrda-fin-tvm-001", "metadata": {"source_note": source_note}}]}


def test_mcq_source_note_resolves(note):
    rep = vtn.validate_mcqs(_mcqs(card_code="fin-tvm-annuities", section_key="annuity-due"), {note["card_code"]: note})
    assert rep.ok, errs(rep)


def test_mcq_source_note_bad_section(note):
    rep = vtn.validate_mcqs(_mcqs(card_code="fin-tvm-annuities", section_key="nope"), {note["card_code"]: note})
    assert "not in note" in errs(rep)


def test_mcq_source_note_unknown_card(note):
    rep = vtn.validate_mcqs(_mcqs(card_code="other", section_key="annuity-due"), {note["card_code"]: note})
    assert "not among validated notes" in errs(rep)


def test_mcq_source_note_extra_keys(note):
    rep = vtn.validate_mcqs(_mcqs(card_code="fin-tvm-annuities", section_key="annuity-due", x=1), {note["card_code"]: note})
    assert "exactly" in errs(rep)


def test_mcq_without_source_note_warns(note):
    rep = vtn.validate_mcqs({"questions": [{"external_id": "q1", "metadata": {}}]}, {note["card_code"]: note})
    assert rep.ok and rep.warnings


# ---- CLI ------------------------------------------------------------------

def test_cli_ok_and_mcq_ref_resolution(tmp_path, note, capsys):
    (tmp_path / "n.json").write_text(json.dumps(note), encoding="utf-8")
    m = tmp_path / "m.json"
    m.write_text(json.dumps(_mcqs(card_code="fin-tvm-annuities", section_key="annuity-due")), encoding="utf-8")
    assert vtn.main([str(tmp_path / "n.json"), "--mcqs", str(m), "--today", "2026-12-01"]) == 0
    assert "not found" not in capsys.readouterr().out


def test_cli_fails_on_error(tmp_path, note):
    note["sections"][1]["key"] = "ordinary-annuity"
    (tmp_path / "n.json").write_text(json.dumps(note), encoding="utf-8")
    assert vtn.main([str(tmp_path / "n.json"), "--today", "2026-12-01"]) == 1


def test_cli_skips_non_note_json(tmp_path, note):
    (tmp_path / "n.json").write_text(json.dumps(note), encoding="utf-8")
    (tmp_path / "subject.json").write_text(json.dumps({"schema": "ccp.subject/v1"}), encoding="utf-8")
    assert vtn.main([str(tmp_path), "--today", "2026-12-01"]) == 0


def test_cli_duplicate_card_code_across_files(tmp_path, note):
    (tmp_path / "a.json").write_text(json.dumps(note), encoding="utf-8")
    (tmp_path / "b.json").write_text(json.dumps(note), encoding="utf-8")
    assert vtn.main([str(tmp_path), "--today", "2026-12-01"]) == 1


# ---- repo-root CLI (NOTES-1) ----------------------------------------------

def test_repo_root_cli_smoke_on_fixture():
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "validate_topic_note.py"),
         str(FIXTURE), "--today", "2026-12-01"],
        capture_output=True, text=True, encoding="utf-8",
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "[OK]" in proc.stdout
