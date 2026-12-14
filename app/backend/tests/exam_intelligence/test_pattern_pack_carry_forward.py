"""COV-WAVES-1 D5 — ``cycle.pattern_from_year``: a pack that carries an earlier
notice's pattern forward to a later cycle (CAPF (AC) / IFoS 2027 from the 2026
notices). The manifest is checked against the notice's year, the lint warns
``pattern_carried_forward`` and staging notes "pattern from <year> notice" on the
source document and the import report. Packs without the field are unchanged."""
from __future__ import annotations

import copy
import json

import pytest
from pydantic import ValidationError

from app.exam_eligibility.packs.text import split_pages  # noqa: F401 — same text helpers as the importer tests
from app.exam_intelligence.pattern_packs.linter import SourceFiles, lint_pack
from app.exam_intelligence.pattern_packs.models import Pack, PackCycle
from tests.exam_intelligence import test_pattern_pack_importer as imp_tests
from tests.exam_intelligence.test_pattern_pack_importer import (  # noqa: F401 — fixture
    CYCLE, EXAM, MANIFEST_BYTES, PACK_BYTES, SERVER_TEXT_BYTES, TEXT_BYTES, ctx)

PACK = json.loads(PACK_BYTES)
SOURCES = SourceFiles(MANIFEST_BYTES, TEXT_BYTES, SERVER_TEXT_BYTES)
CYCLE_2027 = "c1c1c1c1-0000-4000-8000-0000000002f7"


def _carried(**cycle) -> dict:
    pack = copy.deepcopy(PACK)
    pack["cycle"] = {"year": 2027, "pattern_from_year": 2026, **cycle}
    return pack


def test_model_needs_an_earlier_notice_year():
    assert PackCycle(year=2027, pattern_from_year=2026).notice_year == 2026
    assert PackCycle(year=2027).notice_year == 2027 and PackCycle(year=2027).pattern_note() is None
    assert PackCycle(year=2027, pattern_from_year=2026).pattern_note() == "pattern from 2026 notice"
    for bad in (2027, 2028):
        with pytest.raises(ValidationError):
            PackCycle(year=2027, pattern_from_year=bad)


def test_lint_checks_the_manifest_against_the_notice_year_and_warns():
    report = lint_pack(_carried(), sources=SOURCES)
    assert report["ok"], report["errors"]
    assert [w["code"] for w in report["warnings"]] == ["phase_unverified", "pattern_carried_forward"]
    assert report["cycle"]["pattern_from_year"] == 2026


def test_lint_names_the_notice_year_field_on_a_mismatch():
    report = lint_pack(_carried(pattern_from_year=2025), sources=SOURCES)
    assert ("manifest_mismatch", "cycle.pattern_from_year") in [(e["code"], e["path"]) for e in report["errors"]]
    # Without the field a later cycle year is still a plain mismatch on cycle.year.
    plain = copy.deepcopy(PACK)
    plain["cycle"] = {"year": 2027}
    report = lint_pack(plain, sources=SOURCES)
    assert ("manifest_mismatch", "cycle.year") in [(e["code"], e["path"]) for e in report["errors"]]


def test_packs_without_the_field_report_exactly_as_before():
    report = lint_pack(copy.deepcopy(PACK), sources=SOURCES)
    assert report["ok"] and "pattern_from_year" not in report["cycle"]
    assert [w["code"] for w in report["warnings"]] == ["phase_unverified"]


def test_stage_writes_to_the_later_cycle_and_notes_the_pattern_source(ctx):
    world = ctx.sb.db
    world["exam_cycles"].append({"id": CYCLE_2027, "exam_id": EXAM, "cycle_name": "Synthetic Pattern 2027",
                                 "year": 2027, "status": "expected"})
    for ph in list(world["exam_phases"]):
        world["exam_phases"].append({**ph, "id": ph["id"][:-2] + "27", "exam_cycle_id": CYCLE_2027})
    r = imp_tests._stage(ctx, json.dumps(_carried()).encode())
    assert r.status_code == 200, r.text
    body = r.json()
    row = next(i for i in world["pattern_pack_imports"] if i["id"] == body["import_id"])
    assert row["exam_cycle_id"] == CYCLE_2027 != CYCLE
    assert row["report"]["pattern_note"] == "pattern from 2026 notice"
    (doc,) = world["document_assets"]
    assert doc["metadata"]["exam_cycle_id"] == CYCLE_2027
    assert doc["metadata"]["pattern_note"] == "pattern from 2026 notice"


def test_stage_of_an_ordinary_pack_adds_no_note(ctx):
    r = imp_tests._stage(ctx)
    assert r.status_code == 200, r.text
    row = next(i for i in ctx.sb.db["pattern_pack_imports"] if i["id"] == r.json()["import_id"])
    assert "pattern_note" not in row["report"]
    (doc,) = ctx.sb.db["document_assets"]
    assert "pattern_note" not in (doc.get("metadata") or {})
