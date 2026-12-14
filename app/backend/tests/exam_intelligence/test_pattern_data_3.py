"""PATTERN-DATA-3 — secondary-source evidence, number words, paper-level time.

Linter and model: a ``secondary_web`` entry is shape-checked only (https url,
2-40 word quote, the value in the quote) and never meets the PDF; a field with
both a pdf and a secondary entry is rejected; number words match counts and
durations; ``papers`` / ``paper`` are checked and their durations need
evidence like any other value. Importer: paper fields ride in the plan (and so
its sha256) only for sections that have a paper; the check lists secondary
values under "SECONDARY (not machine-verified)" and never fails on them; the
review refuses a pack with secondary values unless ``confirm_secondary``.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from app.exam_intelligence.pattern_packs import importer
from app.exam_intelligence.pattern_packs.linter import (
    SECONDARY_LABEL,
    claim_in_quote,
    lint_pack,
    number_word_in,
)
from app.exam_intelligence.pattern_packs.models import Pack
from tests.exam_intelligence import test_pattern_pack_importer as t
from tests.exam_intelligence.test_pattern_pack_importer import ctx  # noqa: F401 — fixture

_REPO = Path(__file__).resolve().parents[4]
_SCRIPT = _REPO / "scripts" / "pattern_pack.ps1"
_PACK = json.loads(t.PACK_BYTES)
_URL = "https://example.org/exam-pattern/"
_SECONDARY = {"kind": "secondary_web", "url": _URL, "retrieved_on": "2026-12-08", "publisher": "Example Publisher"}


def _pack(edit=None) -> dict:
    pack = copy.deepcopy(_PACK)
    if edit:
        edit(pack)
    return pack


def _lint(pack: dict) -> dict:
    from app.exam_eligibility.packs.linter import SourceFiles

    return lint_pack(pack, sources=SourceFiles(t.MANIFEST_BYTES, t.TEXT_BYTES, t.SERVER_TEXT_BYTES),
                     phase_slugs=["phase-i", "phase-ii"])


def _codes(report: dict) -> list[str]:
    return [e["code"] for e in report["errors"]]


def _evidence(pack: dict, field_path: str) -> dict:
    return next(e for e in pack["evidence"] if e["field_path"] == field_path)


def _secondary_count(pack: dict, quote: str = "Reasoning section has 50 questions") -> None:
    """Section 0's question count from a secondary page instead of the PDF."""
    ev = _evidence(pack, "phases.0.sections.0.question_count")
    for key in ("page_start", "page_end"):
        del ev[key]
    ev.update(_SECONDARY, quote=quote)


# ── secondary evidence ──────────────────────────────────────────────────────

def test_the_fixture_pack_lints_clean_unchanged():
    assert _lint(_pack())["ok"]
    assert "secondary" not in _lint(_pack())


def test_a_secondary_value_lints_on_shape_and_is_listed():
    report = _lint(_pack(_secondary_count))
    assert report["ok"], report["errors"]
    assert report["secondary"]["label"] == SECONDARY_LABEL == "SECONDARY (not machine-verified)"
    (entry,) = report["secondary"]["entries"]
    assert entry == {"field_path": "phases.0.sections.0.question_count", "claim_value": 50, "url": _URL,
                     "publisher": "Example Publisher", "retrieved_on": "2026-12-08",
                     "quote": "Reasoning section has 50 questions"}
    assert report["summary"]["secondary_evidence"] == 1


@pytest.mark.parametrize("edit, code", [
    (lambda ev: ev.update(url="http://example.org/exam-pattern/"), "secondary_url_invalid"),
    (lambda ev: ev.update(url="example.org/pattern"), "secondary_url_invalid"),
    (lambda ev: ev.update(quote="Reasoning section has 40 questions"), "evidence_number_missing"),
    (lambda ev: ev.update(quote="fifty"), "evidence_quote_length"),
])
def test_secondary_shape_errors(edit, code):
    def change(pack):
        _secondary_count(pack)
        edit(_evidence(pack, "phases.0.sections.0.question_count"))
    assert code in _codes(_lint(_pack(change)))


@pytest.mark.parametrize("edit", [
    lambda ev: ev.pop("url"),
    lambda ev: ev.pop("retrieved_on"),
    lambda ev: ev.pop("publisher"),
    lambda ev: ev.update(page_start=1, page_end=1),
    lambda ev: ev.update(retrieved_on="yesterday"),
    lambda ev: ev.update(quote=""),
])
def test_secondary_entries_need_their_fields_and_no_pages(edit):
    def change(pack):
        _secondary_count(pack)
        edit(_evidence(pack, "phases.0.sections.0.question_count"))
    assert "schema_invalid" in _codes(_lint(_pack(change)))


def test_a_pdf_entry_cannot_carry_secondary_fields_or_lose_its_pages():
    for edit in (lambda ev: ev.update(url=_URL), lambda ev: ev.update(publisher="X"), lambda ev: ev.pop("page_end")):
        pack = _pack(lambda p, e=edit: e(_evidence(p, "phases.0.sections.0.marks")))
        assert "schema_invalid" in _codes(_lint(pack))


def test_a_pdf_and_a_secondary_value_for_one_field_are_rejected():
    def both(pack):
        pack["evidence"].append({"field_path": "phases.0.sections.0.question_count", "claim_value": 50,
                                 **_SECONDARY, "quote": "Reasoning section has 50 questions"})
    report = _lint(_pack(both))
    assert "evidence_kind_conflict" in _codes(report)
    assert "evidence_duplicate" not in _codes(report)


def test_the_evidence_kind_defaults_to_pdf():
    pack = Pack.model_validate(_pack())
    assert {ev.kind for ev in pack.evidence} == {"pdf"}
    assert not any(ev.is_secondary for ev in pack.evidence)


# ── number words ────────────────────────────────────────────────────────────

@pytest.mark.parametrize("quote, minutes", [
    ("Paper I - (200 marks) Duration: Two hours", 120),
    ("(ii) Each paper will be of three hours duration.", 180),
    ("The test will last half an hour only.", 30),
    ("The duration is sixty minutes in all.", 60),
    ("The test lasts one hour in all.", 60),
    ("Duration: 2 hours for the paper", 120),
])
def test_durations_match_their_written_form(quote, minutes):
    assert claim_in_quote("phases.0.sections.0.duration_mins", minutes, quote)
    assert claim_in_quote("phases.0.papers.0.duration_mins", minutes, quote)


@pytest.mark.parametrize("quote, minutes", [
    ("Paper I - (200 marks) Duration: Two hours", 180),
    ("The test will last half an hour only.", 60),
    ("(ii) Each paper will be of three hours duration.", 120),
])
def test_a_wrong_written_duration_does_not_match(quote, minutes):
    assert not claim_in_quote("phases.0.sections.0.duration_mins", minutes, quote)


@pytest.mark.parametrize("value, quote, ok", [
    (3, "Three descriptive questions of 10 marks each", True),
    (20, "twenty questions on English", True),
    (80, "eighty questions in the paper", True),
    (100, "one hundred questions in all", True),
    (100, "hundred questions in all", True),
    (200, "two hundred questions in all", True),
    (2, "two hundred questions in all", False),
    (100, "two hundred questions in all", False),
    (1, "one-third of the marks", False),
    (12, "twelve questions", True),
])
def test_counts_match_their_written_form(value, quote, ok):
    assert claim_in_quote("phases.0.sections.0.question_count", value, quote) is ok
    assert claim_in_quote("phases.0.total_questions", value, quote) is ok


def test_number_words_are_not_used_for_marks():
    assert not claim_in_quote("phases.0.sections.0.marks", 3, "Three marks each")
    assert number_word_in(3, "three marks each")


# ── papers (PAPER-TIME-1) ───────────────────────────────────────────────────

def _papered(pack: dict, *, evidence: bool = True) -> None:
    phase = pack["phases"][0]
    phase["papers"] = [{"label": "Paper 1", "duration_mins": 120}]
    for section in phase["sections"]:
        section["paper"] = "Paper 1"
    if evidence:
        pack["evidence"].append({"field_path": "phases.0.papers.0.duration_mins", "claim_value": 120,
                                 "page_start": 1, "page_end": 1, "quote": "Total 100 200 Time: 120 minutes"})


def test_a_paper_grouping_lints_with_its_duration_evidenced():
    report = _lint(_pack(_papered))
    assert report["ok"], report["errors"]


def test_a_paper_duration_needs_evidence():
    report = _lint(_pack(lambda p: _papered(p, evidence=False)))
    assert any(e["code"] == "evidence_missing" and "papers.0.duration_mins" in e["message"]
               for e in report["errors"])


@pytest.mark.parametrize("edit, code", [
    (lambda p: p["phases"][0]["sections"][0].update(paper="Paper 9"), "paper_unknown"),
    (lambda p: p["phases"][0]["papers"].append({"label": "Paper 2"}), "paper_unused"),
    (lambda p: p["phases"][0]["papers"].append({"label": "paper 1"}), "duplicate_paper"),
])
def test_paper_structure_errors(edit, code):
    def change(pack):
        _papered(pack)
        edit(pack)
    assert code in _codes(_lint(_pack(change)))


# ── importer: plan, check, review ──────────────────────────────────────────

def _section_plan(ctx, import_id):
    return t._imp(ctx, import_id)["plan"]["phases"][0]["sections"]


def test_paper_fields_ride_in_the_plan_only_where_a_section_has_a_paper(ctx):
    pack = _pack(lambda p: (_papered(p), p["phases"][0]["sections"][1].pop("paper"),
                            p["phases"][0]["sections"][1].update(replaces_section_label="Quantitative Aptitude")))
    import_id = t._ready(ctx, json.dumps(pack).encode())
    first, second = _section_plan(ctx, import_id)
    assert (first["paper_label"], first["paper_duration_mins"]) == ("Paper 1", 120)
    assert "paper_label" not in second and "paper_duration_mins" not in second
    imp = t._imp(ctx, import_id)
    assert imp["plan_sha256"] == importer.plan_sha256(imp["plan"])


def test_a_pack_without_papers_plans_exactly_as_before(ctx):
    import_id = t._ready(ctx, t.REPLACE_PACK)
    for section in _section_plan(ctx, import_id):
        assert "paper_label" not in section and "paper_duration_mins" not in section


def _secondary_pack() -> bytes:
    return json.dumps(_pack(lambda p: (
        _secondary_count(p),
        p["phases"][0]["sections"][1].update(replaces_section_label="Quantitative Aptitude")))).encode()


def test_the_check_skips_secondary_entries_and_lists_them(ctx):
    staged = t._stage(ctx, _secondary_pack())
    assert staged.status_code == 200, staged.text
    import_id = staged.json()["import_id"]
    assert t._imp(ctx, import_id)["report"]["secondary"]["label"] == SECONDARY_LABEL
    t._extract(ctx, import_id)
    body = ctx.client.get(f"{t._BASE}/{import_id}").json()
    assert body["status"] == "ready", body
    report = body["report"]
    assert report["evidence"]["failures"] == []
    assert report["evidence"]["entries_checked"] == len(_PACK["evidence"]) - 1
    assert [e["field_path"] for e in report["secondary"]["entries"]] == ["phases.0.sections.0.question_count"]


def test_review_refuses_secondary_values_until_confirmed(ctx):
    import_id = t._ready(ctx, _secondary_pack())
    assert ctx.client.post(f"{t._BASE}/{import_id}/commit").status_code == 200
    refused = ctx.client.post(f"{t._BASE}/{import_id}/review", json={"reason": t.REASON})
    assert refused.status_code == 409
    detail = refused.json()["detail"]
    assert detail["code"] == "secondary_unconfirmed" and detail["label"] == SECONDARY_LABEL
    assert [e["url"] for e in detail["entries"]] == [_URL]
    assert t._imp(ctx, import_id)["status"] == "committed"
    explicit_no = ctx.client.post(f"{t._BASE}/{import_id}/review",
                                  json={"reason": t.REASON, "confirm_secondary": False})
    assert explicit_no.status_code == 409
    ok = ctx.client.post(f"{t._BASE}/{import_id}/review", json={"reason": t.REASON, "confirm_secondary": True})
    assert ok.status_code == 200, ok.text
    assert ok.json()["status"] == "reviewed"
    assert ok.json()["review"]["secondary_confirmed"] == ["phases.0.sections.0.question_count"]


def test_review_of_a_pdf_only_pack_needs_no_confirmation(ctx):
    import_id = t._ready(ctx, t.REPLACE_PACK)
    assert ctx.client.post(f"{t._BASE}/{import_id}/commit").status_code == 200
    r = ctx.client.post(f"{t._BASE}/{import_id}/review", json={"reason": t.REASON})
    assert r.status_code == 200 and "secondary_confirmed" not in r.json()["review"]


def test_the_script_sends_confirm_secondary_only_from_its_switch():
    """pattern_pack.ps1 (PowerShell is not installed where this runs in CI, so
    the rendering tests skip): review posts ``confirm_secondary`` from the
    ``-ConfirmSecondary`` switch only, and prints the SECONDARY block."""
    src = _SCRIPT.read_text(encoding="utf-8")
    assert "[switch]$ConfirmSecondary" in src
    assert "confirm_secondary = [bool]$ConfirmSecondary" in src
    assert src.count("confirm_secondary") == 1
    assert "'secondary_unconfirmed'" in src and "Write-Secondary (Get-Prop $report 'secondary')" in src


# ── the authored packs ──────────────────────────────────────────────────────

_PACKS = _REPO / "workbench" / "pattern" / "packs"


def _authored(name: str) -> dict:
    return json.loads((_PACKS / name).read_text(encoding="utf-8"))


def test_only_upsc_prelims_carries_secondary_values_and_only_the_question_counts():
    carrying = {}
    for path in sorted(_PACKS.glob("*/*.json")):
        pack = json.loads(path.read_text(encoding="utf-8"))
        secondary = [e for e in pack["evidence"] if e.get("kind") == "secondary_web"]
        if secondary:
            carrying[f"{path.parent.name}/{path.name}"] = sorted(
                (e["field_path"], e["claim_value"], e["url"]) for e in secondary)
    url = "https://vajiramandravi.com/upsc-exam/upsc-exam-pattern/"
    qp = "https://www.upsc.gov.in/uploads/"
    # COV-WAVES-1 D4/D5: UPSC's own question papers (upsc.gov.in) for the question counts the
    # CDS / NDA / CAPF / IFoS notices do not state, and CAPF Paper I's time (the notice gives clock times).
    capf = qp + "2026/07/QP-CAPF-Exam-2026-GENERAL-ABILITY-AND-INTELLIGENCE-200726.pdf"
    assert carrying == {
        "upsc-cse/2026-prelims.json": [
            ("phases.0.sections.0.question_count", 100, url),
            ("phases.0.sections.1.question_count", 80, url)],
        "national-upsc-combined-defence-services-cds/2027-written-exam.json": [
            ("phases.0.sections.0.question_count", 120, qp + "2026/09/QP-CDSE-II-26-ENGLISH-140926.pdf"),
            ("phases.0.sections.1.question_count", 120, qp + "2026/09/QP-CDSE-II-26-GENERAL-KNOWLEDGE-140926.pdf"),
            ("phases.0.sections.2.question_count", 100,
             qp + "2026/09/QP-CDSE-II-26-ELEMENTARY-MATHEMATICS-140926.pdf")],
        "national-upsc-national-defence-academy-naval-academy-nda-na/2027-written-exam.json": [
            ("phases.0.sections.0.question_count", 120, qp + "2026/09/QP-NDANA-II-26-MATHEMATICS-140926.pdf"),
            ("phases.0.sections.1.question_count", 150,
             qp + "2026/09/QP-NDANA-II-26-GENERAL-ABILITY-TEST-140926.pdf")],
        "national-upsc-capf-assistant-commandant/2027-written.json": [
            ("phases.0.sections.0.duration_mins", 120, capf),
            ("phases.0.sections.0.question_count", 125, capf)],
        "national-upsc-indian-forest-service/2027-cse-prelims.json": [
            ("phases.0.sections.0.question_count", 100,
             qp + "2026/07/QP_CSP_2026_GENERAL_STUDIES_PAPER-I_25052026.pdf"),
            ("phases.0.sections.1.question_count", 80,
             qp + "2026/07/QP_CSP_2026_GENERAL_STUDIES_PAPER-II_25052026.pdf")],
    }


def test_upsc_prelims_official_values_come_from_the_notification():
    pack = _authored("upsc-cse/2026-prelims.json")
    pdf = {e["field_path"]: e for e in pack["evidence"] if e.get("kind", "pdf") == "pdf"}
    for j in (0, 1):
        for field in ("marks", "duration_mins", "negative_marking"):
            assert f"phases.0.sections.{j}.{field}" in pdf
    assert pdf["phases.0.sections.0.duration_mins"]["quote"] == "Paper I - (200 marks) Duration: Two hours"
    sections = pack["phases"][0]["sections"]
    assert [(s["section_label"], s["question_count"], s["marks"], s["duration_mins"]) for s in sections] == [
        ("General Studies Paper I", 100, 200, 120), ("General Studies Paper II / CSAT", 80, 200, 120)]


@pytest.mark.parametrize("name, minutes", [
    ("sebi-grade-a/2025-phase-i.json", 60),
    ("pfrda-grade-a/2026-phase-i.json", 60),
    ("ifsca-grade-a/2025-phase-i.json", 60),
])
def test_paper_1_grouping_of_the_phase_i_packs(name, minutes):
    phase = _authored(name)["phases"][0]
    assert phase["papers"] == [{"label": "Paper 1", "duration_mins": minutes}]
    grouped = [s["section_label"] for s in phase["sections"] if s.get("paper") == "Paper 1"]
    assert grouped == [s["section_label"] for s in phase["sections"] if s["section_label"].startswith("Paper 1:")]
    assert len(grouped) == 4
    assert all(s.get("duration_mins") is None for s in phase["sections"] if s.get("paper"))
