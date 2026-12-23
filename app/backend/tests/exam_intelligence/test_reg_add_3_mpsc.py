"""REG-ADD-3 — MPSC official domains and the CYC-DATA-6 cycle files."""
from __future__ import annotations

import csv
from pathlib import Path

import pytest

from app.exam_intelligence import cycle_bulk_import as importer
from app.exam_intelligence.official_domains import domains_for_organization, single_operator_source_problem

REPO = Path(__file__).resolve().parents[4]
CYCLES_DIR = REPO / "workbench" / "cycles"
MAIN = CYCLES_DIR / "CYC-DATA-6_cycles.csv"
HELD = CYCLES_DIR / "CYC-DATA-6_held_phases.csv"
ORG = "Maharashtra Public Service Commission"
URL = "https://mpsc.gov.in/web/api/v1/downloadFile/english/"
RAJYASEVA = "maharashtra-mpsc-rajyaseva-maharashtra-civil-services"
GROUP_B = "maharashtra-maharashtra-non-gazetted-group-b-services"


def _rows(path):
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def test_allowlist_uses_the_production_organization_name():
    guard = (REPO / "app/supabase/migrations/312_reg_fix_1_registry_data.sql").read_text(encoding="utf-8")
    assert f"('be687a2e-0de0-40c3-8554-60f50db56410'::uuid, '{ORG}')" in guard
    assert domains_for_organization(ORG) == ("mpsc.gov.in", "mpsconline.gov.in")
    assert domains_for_organization("MPSC") == domains_for_organization(ORG)


@pytest.mark.parametrize("url,ok", [
    (URL + "12414", True),
    ("https://mpsconline.gov.in/candidate", True),
    ("https://www.mpsc.gov.in/x", True),
    ("http://mpsc.gov.in/x", False),
    ("https://mpsc.gov.in.example.com/x", False),
    ("https://notmpsc.gov.in/x", False),
])
def test_only_official_https_sources_qualify(url, ok):
    assert (single_operator_source_problem(url, ORG) is None) == ok


@pytest.mark.parametrize("name", [
    "Manipur Public Service Commission", "Meghalaya Public Service Commission", "Mizoram Public Service Commission"])
def test_other_mpsc_commissions_do_not_inherit_the_entry(name):
    assert domains_for_organization(name) is None


def test_cycles_file_holds_the_two_cycles_without_phases():
    got = {(r["exam_slug"], r["year"], r["cycle_name"], r["status"], r["notification_date"], r["source_url"])
           for r in _rows(MAIN)}
    assert got == {
        (RAJYASEVA, "2026", "MPSC Rajyaseva 2026", "completed", "2025-12-24", URL + "12414"),
        (GROUP_B, "2026", "MPSC Group B 2026", "completed", "2026-04-09", URL + "13068"),
    }
    assert not any(r[c] for r in _rows(MAIN) for c in importer.PHASE_COLUMNS)


def test_held_file_adds_only_the_stated_phase_dates():
    held = _rows(HELD)
    assert {(r["exam_slug"], r["phase_start"], r["phase_end"]) for r in held} == {
        (RAJYASEVA, "2026-05-31", "2026-05-31"), (GROUP_B, "2026-06-14", "2026-06-14")}
    main = {r["exam_slug"]: r for r in _rows(MAIN)}
    for row in held:
        assert {c: row[c] for c in importer.CYCLE_LEVEL_COLUMNS} == {
            c: main[row["exam_slug"]][c] for c in importer.CYCLE_LEVEL_COLUMNS}


@pytest.mark.parametrize("path", [MAIN, HELD], ids=lambda p: p.stem)
def test_importer_accepts_every_row(path):
    rows = importer.parse_csv(path.read_bytes())
    assert len(rows) == 2
    for line, raw in rows:
        parsed, errors = importer._parse_row(raw, max_year=importer.year_max())  # noqa: SLF001
        assert errors == [], (line, errors)
        assert single_operator_source_problem(parsed["source_url"], ORG) is None


def test_no_cycle_name_clash_with_other_files():
    mine = {(r["exam_slug"], r["cycle_name"]) for r in _rows(MAIN)}
    for path in CYCLES_DIR.glob("*.csv"):
        if path not in (MAIN, HELD):
            assert not mine & {(r.get("exam_slug"), r.get("cycle_name")) for r in _rows(path)}, path.name
