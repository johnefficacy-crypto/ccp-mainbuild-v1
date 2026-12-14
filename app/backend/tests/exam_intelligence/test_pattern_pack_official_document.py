"""COV-WAVES-1-FIX1 — evidence kind ``official_document`` (F3), vulgar-fraction
durations (F2) and the secondary_web pack-field warning (F3).

official_document: a value an official body states in a document other than the
pack's notice (a UPSC question paper). Shape-linted (official https host, pages,
quote holding the value, or an ``item_range`` whose size is the count), never
checked against the staged PDF, listed under OFFICIAL DOCUMENT and confirmed at
review like secondary_web."""
from __future__ import annotations

import copy
import json

import pytest
from pydantic import ValidationError

from app.exam_eligibility.packs.linter import SourceFiles
from app.exam_intelligence.pattern_packs.linter import (
    OFFICIAL_DOCUMENT_LABEL, claim_in_quote, lint_pack)
from app.exam_intelligence.pattern_packs.models import PackEvidence
from tests.exam_intelligence import test_pattern_pack_importer as t
from tests.exam_intelligence.test_pattern_pack_importer import ctx  # noqa: F401 — fixture

_PACK = json.loads(t.PACK_BYTES)
_URL = "https://www.upsc.gov.in/uploads/2026/09/QP-EXAMPLE.pdf"
_SHA = "a" * 64
_OFFICIAL = {"kind": "official_document", "url": _URL, "pdf_sha256": _SHA, "page_start": 2, "page_end": 2,
             "retrieved_on": "2026-12-14", "publisher": "Union Public Service Commission (question paper)"}


def _lint(pack: dict) -> dict:
    return lint_pack(pack, sources=SourceFiles(t.MANIFEST_BYTES, t.TEXT_BYTES, t.SERVER_TEXT_BYTES),
                     phase_slugs=["phase-i", "phase-ii"])


def _count_path() -> str:
    return "phases.0.sections.0.question_count"


def _with_official(**over) -> dict:
    pack = copy.deepcopy(_PACK)
    ev = next(e for e in pack["evidence"] if e["field_path"] == _count_path())
    count = ev["claim_value"]
    for key in ("page_start", "page_end"):
        ev.pop(key, None)
    ev.update(_OFFICIAL, quote=f"This Test Booklet contains {count} items (questions).")
    ev.update(over)
    return pack


def _codes(report: dict) -> list[str]:
    return [e["code"] for e in report["errors"]]


# ── F2: vulgar fractions ────────────────────────────────────────────────────

@pytest.mark.parametrize("quote, minutes", [
    ("Mathematics 01 2½ Hours 300", 150), ("General Ability Test 02 2 ½ hours 600", 150),
    ("Paper III 2¼ hrs", 135), ("Section B ¾ hour", 45), ("Paper 1 3½ Hours", 210),
])
def test_a_vulgar_fraction_of_an_hour_proves_its_minutes(quote, minutes):
    assert claim_in_quote("phases.0.papers.0.duration_mins", minutes, quote)


@pytest.mark.parametrize("quote, minutes", [
    ("Mathematics 01 2½ Hours 300", 120), ("Paper II 3½ hours", 180),
    ("Part ½ marks each", 30), ("2½ Hours", 15),
])
def test_a_vulgar_fraction_proves_nothing_else(quote, minutes):
    assert not claim_in_quote("phases.0.papers.0.duration_mins", minutes, quote)


def test_fractions_never_prove_a_count():
    assert not claim_in_quote("phases.0.sections.0.question_count", 150, "2½ Hours")


# ── F3: official_document ───────────────────────────────────────────────────

def test_official_document_lints_on_shape_and_is_listed():
    report = _lint(_with_official())
    assert report["ok"], report["errors"]
    entries = report["official_documents"]["entries"]
    assert report["official_documents"]["label"] == OFFICIAL_DOCUMENT_LABEL
    assert [(e["field_path"], e["url"], e["pdf_sha256"], e["page_start"]) for e in entries] == [
        (_count_path(), _URL, _SHA, 2)]
    assert "secondary" not in report
    assert "secondary_web_pack_field" not in [w["code"] for w in report["warnings"]]


@pytest.mark.parametrize("url", ["http://www.upsc.gov.in/x.pdf", "https://example.org/x.pdf",
                                 "https://upsc.gov.in.example.com/x.pdf"])
def test_official_document_needs_an_official_https_host(url):
    assert "official_url_invalid" in _codes(_lint(_with_official(url=url)))


@pytest.mark.parametrize("missing", ["url", "pdf_sha256", "page_start", "page_end", "retrieved_on", "publisher"])
def test_official_document_needs_every_citation_field(missing):
    ev = {**_OFFICIAL, "field_path": _count_path(), "claim_value": 10, "quote": "contains 10 items"}
    ev.pop(missing)
    with pytest.raises(ValidationError):
        PackEvidence.model_validate(ev)


def test_pdf_sha_and_item_range_belong_to_official_documents_only():
    base = {"field_path": _count_path(), "claim_value": 10, "quote": "contains 10 items",
            "page_start": 1, "page_end": 1}
    for extra in ({"pdf_sha256": _SHA}, {"item_range": [1, 10]}):
        with pytest.raises(ValidationError):
            PackEvidence.model_validate({**base, **extra})


def test_official_document_quote_must_hold_the_value():
    assert "evidence_number_missing" in _codes(_lint(_with_official(quote="This Test Booklet contains items.")))


def test_an_item_range_proves_a_count_read_off_numbered_items():
    pack = _with_official()
    ev = next(e for e in pack["evidence"] if e["field_path"] == _count_path())
    n = int(ev["claim_value"])
    ev.update(item_range=[11, 10 + n], quote=f"PART - B {11}. A bicycle racing track is a level road.")
    assert _lint(pack)["ok"]
    ev.update(item_range=[11, 11 + n])                       # wrong size
    assert "item_range_mismatch" in _codes(_lint(pack))
    ev.update(item_range=[11, 10 + n], quote="PART - B A bicycle racing track is a level road.")
    assert "item_range_mismatch" in _codes(_lint(pack))     # neither end quoted


def test_a_field_with_pdf_and_official_document_evidence_conflicts():
    pack = _with_official()
    original = next(e for e in _PACK["evidence"] if e["field_path"] == _count_path())
    pack["evidence"].append(copy.deepcopy(original))
    assert "evidence_kind_conflict" in _codes(_lint(pack))


def test_a_secondary_web_pack_field_is_warned():
    pack = copy.deepcopy(_PACK)
    ev = next(e for e in pack["evidence"] if e["field_path"] == _count_path())
    for key in ("page_start", "page_end"):
        ev.pop(key)
    ev.update(kind="secondary_web", url="https://example.org/p", retrieved_on="2026-12-14", publisher="Ex",
              quote=f"Reasoning has {ev['claim_value']} questions")
    report = _lint(pack)
    assert report["ok"]
    assert ("secondary_web_pack_field", _count_path()) in [(w["code"], w["path"]) for w in report["warnings"]]


# ── stage / check / review ──────────────────────────────────────────────────

def _official_pack_bytes() -> bytes:
    pack = _with_official()
    pack["phases"][0]["sections"][1].update(replaces_section_label="Quantitative Aptitude")
    return json.dumps(pack).encode()


def test_the_check_skips_official_documents_and_lists_them(ctx):
    import_id = t._ready(ctx, _official_pack_bytes())
    report = t._imp(ctx, import_id)["report"]
    assert report["evidence"]["failures"] == []
    assert report["evidence"]["entries_checked"] == len(_PACK["evidence"]) - 1
    assert [e["field_path"] for e in report["official_documents"]["entries"]] == [_count_path()]


def test_review_needs_confirmation_for_official_document_values(ctx):
    import_id = t._ready(ctx, _official_pack_bytes())
    assert ctx.client.post(f"{t._BASE}/{import_id}/commit").status_code == 200
    refused = ctx.client.post(f"{t._BASE}/{import_id}/review", json={"reason": t.REASON})
    assert refused.status_code == 409
    assert [e["url"] for e in refused.json()["detail"]["entries"]] == [_URL]
    ok = ctx.client.post(f"{t._BASE}/{import_id}/review", json={"reason": t.REASON, "confirm_secondary": True})
    assert ok.status_code == 200, ok.text
    assert ok.json()["review"]["secondary_confirmed"] == [_count_path()]
