"""EI-VC-3 — competition pack format and linter (offline, no database)."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from app.exam_intelligence.competition_packs import linter
from app.exam_intelligence.competition_packs.importer import PackImportError, evidence_kind, resolve_phase
from app.exam_intelligence.competition_packs.lint import main as lint_main
from app.exam_intelligence.competition_packs.linter import lint_pack, number_in_quote
from app.exam_intelligence.competition_packs.models import pack_json_schema

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "competition_packs"
PACK_PATH = FIXTURES / "synthetic-officers-2026.json"
PACK = json.loads(PACK_PATH.read_text(encoding="utf-8"))
CODES = ("general", "ews", "obc", "sc", "st")


def _lint(pack=None, codes=CODES):
    return lint_pack(pack if pack is not None else PACK, category_codes=codes)


def _codes(report) -> list[str]:
    return [e["code"] for e in report["errors"]]


def _pack(**changes):
    pack = copy.deepcopy(PACK)
    for fn in changes.values():
        fn(pack)
    return pack


# ── fixture ─────────────────────────────────────────────────────────────────

def test_synthetic_fixture_lints_clean():
    report = _lint()
    assert report["ok"] is True, report["errors"]
    assert report["warnings"] == []
    assert report["summary"] == {"metrics": 3, "cycle_summary": 2, "phase_cutoff": 1,
                                 "evidence": 8, "streams": 2, "page_count": 2}


def test_fixture_is_marked_synthetic_and_not_in_the_workbench():
    assert "SYNTHETIC" in PACK["source"]["title"]
    assert "SYNTHETIC" in (FIXTURES / "README.md").read_text(encoding="utf-8")
    workbench = Path(__file__).resolve().parents[4] / "workbench" / "competition" / "packs"
    assert not [p for p in workbench.rglob("*.json") if "synthetic" in p.name.lower()]


def test_offline_lint_warns_that_categories_are_unverified():
    report = lint_pack(PACK)
    assert report["ok"] is True
    assert [w["code"] for w in report["warnings"]] == ["category_unverified"]


def test_cli_lints_and_writes_schema(tmp_path, capsys):
    assert lint_main([str(PACK_PATH), "--categories", ",".join(CODES)]) == 0
    assert json.loads(capsys.readouterr().out)["ok"] is True
    out = tmp_path / "schema.json"
    assert lint_main(["--write-schema", str(out)]) == 0
    assert json.loads(out.read_text())["title"] == "Competition pack v1"
    assert pack_json_schema()["$id"] == "competition-pack.schema.json"


# ── coverage rule ───────────────────────────────────────────────────────────

def test_a_populated_value_without_evidence_is_refused():
    pack = _pack(drop=lambda p: p["metrics"][0]["evidence"].pop(4))  # st
    report = _lint(pack)
    assert _codes(report) == ["evidence_missing"]
    assert "vacancy_by_category[st]" in report["errors"][0]["message"]


def test_two_entries_for_one_value_are_refused():
    pack = _pack(dup=lambda p: p["metrics"][0]["evidence"].append(copy.deepcopy(p["metrics"][0]["evidence"][0])))
    assert _codes(_lint(pack)) == ["evidence_duplicate"]


def test_claim_value_must_equal_the_row_value():
    def edit(p):
        p["metrics"][2]["cutoff_by_category"]["general"]["marks"] = 99
    report = _lint(_pack(edit=edit))
    assert "evidence_value_mismatch" in _codes(report)


def test_evidence_for_a_value_the_row_does_not_carry_is_refused():
    def edit(p):
        p["metrics"][1]["evidence"].append({"claim_field": "vacancy_by_category", "category_code": "sc",
                                            "claim_value": 18, "page_start": 1, "page_end": 1,
                                            "quote": "SC 18, ST"})
    assert _codes(_lint(_pack(edit=edit))) == ["evidence_unclaimed"]


def test_vacancy_total_evidence_must_not_name_a_category():
    def edit(p):
        p["metrics"][1]["evidence"][0]["category_code"] = "general"
    assert _codes(_lint(_pack(edit=edit))) == ["schema_invalid"]


# ── number in quote ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("value, quote, expected", [
    (98.5, "UR 98.50", True),
    (98, "General 98.00", True),
    (1234, "total 1,234 posts", True),
    (123456, "total 1,23,456 posts", True),
    (9, "General 98", False),
    (60, "UR sixty", False),
])
def test_number_in_quote(value, quote, expected):
    assert number_in_quote(value, quote) is expected


def test_quote_without_the_claimed_number_is_refused():
    def edit(p):
        p["metrics"][0]["evidence"][0]["quote"] = "Total vacancies:"
    report = _lint(_pack(edit=edit))
    assert _codes(report) == ["evidence_number_missing"]


def test_quote_not_on_the_cited_page_is_refused():
    def edit(p):
        p["metrics"][2]["evidence"][0].update(page_start=1, page_end=1)
    assert _codes(_lint(_pack(edit=edit))) == ["evidence_quote_not_found"]


def test_page_outside_the_document_is_refused():
    def edit(p):
        p["metrics"][2]["evidence"][0].update(page_start=3, page_end=3)
    assert "page_out_of_bounds" in _codes(_lint(_pack(edit=edit)))


# ── word bounds ─────────────────────────────────────────────────────────────

def test_one_word_quote_is_too_short():
    def edit(p):
        p["metrics"][0]["evidence"][0]["quote"] = "120"
    assert _codes(_lint(_pack(edit=edit))) == ["evidence_quote_length"]


def test_forty_one_word_quote_is_too_long():
    def edit(p):
        p["metrics"][0]["evidence"][0]["quote"] = " ".join(["word"] * 40 + ["120"])
    assert _codes(_lint(_pack(edit=edit))) == ["evidence_quote_length"]


# ── VC-D5 and the CMS create contract (imported, not copied) ───────────────

def test_bare_cutoff_number_fails_the_vc_d5_shape():
    def edit(p):
        p["metrics"][2]["cutoff_by_category"]["general"] = 98.5
    report = _lint(_pack(edit=edit))
    assert "invalid_metric" in _codes(report)


def test_unknown_category_code_fails_against_the_active_codes():
    report = _lint(codes=("general", "obc", "sc"))  # st inactive
    assert _codes(report) == ["invalid_metric"]
    assert "st" in report["errors"][0]["message"]


def test_metric_values_go_through_prepare_competition_create(monkeypatch):
    from app.api import admin_exam_intel_cms as cms

    calls = []
    real = cms._prepare_competition_create

    def spy(*args, **kwargs):
        calls.append(kwargs.get("source_kind"))
        return real(*args, **kwargs)
    monkeypatch.setattr(cms, "_prepare_competition_create", spy)
    assert _lint()["ok"] is True
    assert calls == ["bulk_import"] * 3


def test_kind_must_match_the_kind_the_values_make():
    """The CMS contract's field ownership refuses a kind/value mismatch."""
    def edit(p):
        p["metrics"][1].update(kind="phase_cutoff", phase_slug="prelims")
    report = _lint(_pack(edit=edit))
    assert _codes(report) == ["invalid_metric"]
    assert "cannot carry vacancy" in report["errors"][0]["message"]


# ── streams and phases ──────────────────────────────────────────────────────

def test_unknown_stream_key_needs_the_streams_block():
    def edit(p):
        p["streams"] = [s for s in p["streams"] if s["stream_key"] != "technical"]
    report = _lint(_pack(edit=edit))
    assert _codes(report) == ["unknown_stream_key"]
    assert "list it there" in report["errors"][0]["message"]


def test_duplicate_stream_key_and_scope_are_refused():
    def edit(p):
        p["streams"].append({"stream_key": "general", "name": "Again"})
        p["metrics"].append(copy.deepcopy(p["metrics"][1]))
    codes = _codes(_lint(_pack(edit=edit)))
    assert "duplicate_stream_key" in codes and "duplicate_metric_scope" in codes


def test_phase_slug_required_iff_phase_cutoff():
    def no_phase(p):
        p["metrics"][2].pop("phase_slug")

    def stray_phase(p):
        p["metrics"][0]["phase_slug"] = "prelims"
    assert _codes(_lint(_pack(edit=no_phase))) == ["schema_invalid"]
    assert _codes(_lint(_pack(edit=stray_phase))) == ["schema_invalid"]


def test_pack_and_manifest_must_name_the_same_pdf():
    def edit(p):
        p["source"]["pdf_sha256"] = "0" * 64
    report = _lint(_pack(edit=edit))
    assert _codes(report) == ["manifest_mismatch"]


_PHASES = [
    {"id": "p-single", "phase_slug": "mains", "stream_id": None},
    {"id": "p-gen", "phase_slug": "prelims", "stream_id": "s-gen"},
    {"id": "p-tech", "phase_slug": "prelims", "stream_id": "s-tech"},
]


def test_phase_resolution_single_match():
    assert resolve_phase(_PHASES, "mains", "s-gen") == "p-single"


def test_phase_resolution_filters_by_stream_when_several_match():
    assert resolve_phase(_PHASES, "prelims", "s-tech") == "p-tech"


@pytest.mark.parametrize("slug, stream", [("interview", None), ("prelims", None), ("prelims", "s-other")])
def test_phase_resolution_refuses_none_or_ambiguous(slug, stream):
    with pytest.raises(PackImportError) as exc:
        resolve_phase(_PHASES, slug, stream)
    assert exc.value.status == 422 and exc.value.detail["error"] == "phase_not_resolved"


@pytest.mark.parametrize("kind, expected", [
    ("cutoff_notice", "official_result"), ("final_result", "official_result"),
    ("marks_notice", "official_result"), ("vacancy_notice", "official_notification"),
    ("notification", "official_notification"),
])
def test_evidence_kind_by_document_kind(kind, expected):
    assert evidence_kind(kind) == expected


def test_linter_reuses_the_eligibility_text_helpers():
    from app.exam_eligibility.packs import text

    assert linter.quote_on_pages is text.quote_on_pages
    assert linter.normalise is text.normalise
