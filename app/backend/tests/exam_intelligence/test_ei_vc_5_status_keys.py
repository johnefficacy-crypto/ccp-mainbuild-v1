"""EI-VC-5 — advertised vacancies and "cutoffs not published" (VC-D29, VC-D30).

Pack model + linter, the CMS create/PATCH contract, the importer plan and
stage, and the read path. The SQL copy into metadata and the real review gate
are in ``test_ei_vc_5_migration_integration.py``.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.api import admin_exam_intel_cms as cms_api
from app.core.auth import get_current_user
from app.exam_intelligence.competition import competition_series, cutoff_series, vacancy_series
from app.exam_intelligence.competition_packs.linter import claimed_values, lint_pack, status_metadata
from app.exam_intelligence.competition_packs.models import PackMetric
from tests.persona_questions._stub import SBStub

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "competition_packs"
PACK = json.loads((FIXTURES / "synthetic-officers-2026.json").read_text(encoding="utf-8"))
CODES = ("general", "ews", "obc", "sc", "st")
NOTE = "Searched the board's results page and notices archive; no cutoff notice issued."


def _status_only(stream_key: str | None = "technical", **extra) -> dict:
    metric = {"kind": "cycle_summary", "cutoffs_status": "not_published", "cutoffs_status_note": NOTE, **extra}
    if stream_key is not None:
        metric["stream_key"] = stream_key
    return metric


def _vc5_pack(**edits) -> dict:
    """Fixture pack: exam-wide vacancies advertised; the technical stream
    records only that its Prelims cutoff was not published."""
    pack = copy.deepcopy(PACK)
    pack["metrics"][0]["vacancy_basis"] = "advertised"
    pack["metrics"][1] = _status_only(cutoffs_not_published_phases=["prelims"])
    for fn in edits.values():
        fn(pack)
    return pack


def _lint(pack, phase_slugs=("prelims",)):
    return lint_pack(pack, category_codes=CODES, phase_slugs=phase_slugs)


def _codes(report) -> list[str]:
    return [e["code"] for e in report["errors"]]


# ── pack model + linter ────────────────────────────────────────────────────

def test_a_pack_with_status_keys_lints_clean():
    report = _lint(_vc5_pack())
    assert report["ok"] is True, report["errors"]
    assert report["warnings"] == []
    assert report["summary"]["evidence"] == 7  # the status-only metric has none


def test_status_keys_need_no_evidence_and_are_not_claimed_values():
    metric = PackMetric.model_validate(_status_only(cutoffs_not_published_phases=["prelims"]))
    assert metric.evidence == [] and claimed_values(metric) == {}
    assert status_metadata(metric) == {"cutoffs_status": "not_published", "cutoffs_status_note": NOTE,
                                       "cutoffs_not_published_phases": ["prelims"]}
    advertised = PackMetric.model_validate(_vc5_pack()["metrics"][0])
    assert status_metadata(advertised) == {"vacancy_basis": "advertised"}
    assert set(claimed_values(advertised)) == {("vacancy_total", None), *(("vacancy_by_category", c)
                                                                         for c in ("general", "obc", "sc", "st"))}


def test_offline_lint_warns_that_phases_are_unverified():
    report = lint_pack(_vc5_pack(), category_codes=CODES)
    assert report["ok"] is True
    assert [w["code"] for w in report["warnings"]] == ["phase_unverified"]


def test_a_phase_of_another_cycle_is_refused():
    report = _lint(_vc5_pack(), phase_slugs=("mains",))
    assert _codes(report) == ["invalid_metric"]
    assert report["errors"][0]["path"] == "metrics.1"
    assert "['prelims'] are not phases of this cycle" in report["errors"][0]["message"]


@pytest.mark.parametrize("edit", [
    pytest.param(lambda p: p["metrics"][2].update(vacancy_basis="final"), id="vacancy_basis-on-phase_cutoff"),
    pytest.param(lambda p: p["metrics"][2].update(cutoffs_status="not_published", cutoffs_status_note=NOTE),
                 id="cutoffs_status-on-phase_cutoff"),
    pytest.param(lambda p: p["metrics"][1].pop("cutoffs_status_note"), id="status-without-note"),
    pytest.param(lambda p: p["metrics"][1].update(cutoffs_status_note="x" * 301), id="note-over-300"),
    pytest.param(lambda p: p["metrics"][1].update(cutoffs_status_note=""), id="empty-note"),
    pytest.param(lambda p: p["metrics"][1].update(cutoffs_status="delayed"), id="unknown-status"),
    pytest.param(lambda p: p["metrics"][1].pop("cutoffs_status"), id="note-without-status"),
    pytest.param(lambda p: p["metrics"][1].update(cutoffs_not_published_phases=[]), id="empty-phase-list"),
    pytest.param(lambda p: p["metrics"][1].update(cutoffs_not_published_phases=["prelims", "prelims"]),
                 id="phase-twice"),
    pytest.param(lambda p: p["metrics"][0].update(vacancy_basis="provisional"), id="unknown-basis"),
    pytest.param(lambda p: p["metrics"][1].update(vacancy_basis="advertised"), id="basis-without-vacancies"),
    pytest.param(lambda p: p["metrics"].append({"kind": "cycle_summary", "stream_key": "general"}),
                 id="metric-with-nothing"),
])
def test_status_key_shape_violations_are_schema_errors(edit):
    assert _codes(_lint(_vc5_pack(edit=edit))) == ["schema_invalid"]


def test_a_note_of_exactly_300_characters_is_accepted():
    assert _lint(_vc5_pack(edit=lambda p: p["metrics"][1].update(cutoffs_status_note="x" * 300)))["ok"] is True


def test_not_published_for_the_cycle_conflicts_with_a_cutoff_of_the_same_stream():
    def whole_cycle_general(p):
        p["metrics"][1] = _status_only("general")
    report = _lint(_vc5_pack(edit=whole_cycle_general))
    assert _codes(report) == ["cutoffs_status_conflict"]
    assert report["errors"][0]["path"] == "metrics.1.cutoffs_status"

    def prelims_general(p):
        p["metrics"][1] = _status_only("general", cutoffs_not_published_phases=["prelims"])
    assert _codes(_lint(_vc5_pack(edit=prelims_general))) == ["cutoffs_status_conflict"]


def test_no_conflict_for_another_phase_or_another_stream():
    def mains_general(p):
        p["metrics"][1] = _status_only("general", cutoffs_not_published_phases=["mains"])
    assert _lint(_vc5_pack(edit=mains_general), phase_slugs=("prelims", "mains"))["ok"] is True
    # The default variant: technical stream, general carries the cutoff.
    assert _lint(_vc5_pack())["ok"] is True


def test_evidence_rules_for_vacancies_are_unchanged_by_vacancy_basis():
    report = _lint(_vc5_pack(edit=lambda p: p["metrics"][0]["evidence"].pop(0)))
    assert _codes(report) == ["evidence_missing"]


# ── CMS create / PATCH contract ────────────────────────────────────────────

_BASE = "/api/admin/exam-intelligence-cms"


def _db() -> dict:
    return {
        "exams": [{"id": "exam-1", "slug": "ibps-po", "name": "IBPS PO", "is_active": True}],
        "exam_phases": [
            {"id": "ph-1", "exam_id": "exam-1", "exam_cycle_id": "cyc-2025", "phase_slug": "phase-i"},
            {"id": "ph-2", "exam_id": "exam-1", "exam_cycle_id": "cyc-2025", "phase_slug": "phase-ii"},
            {"id": "ph-9", "exam_id": "exam-1", "exam_cycle_id": "cyc-2024", "phase_slug": "interview"},
        ],
        "reservation_categories": [{"id": f"rc-{c}", "code": c, "is_active": True, "category_axis": "vertical"}
                                   for c in CODES],
        "exam_competition_metrics": [],
        "admin_audit_logs": [],
    }


@pytest.fixture
def client_sb(monkeypatch):
    sb = SBStub(_db())
    monkeypatch.setattr(cms_api, "get_supabase_admin", lambda: sb)
    app = FastAPI()
    app.include_router(cms_api.router, prefix="/api")
    app.dependency_overrides[cms_api._flag_enabled] = lambda: None
    app.dependency_overrides[get_current_user] = lambda: {
        "id": "admin-1", "role": "super_admin", "permissions": [cms_api.PERM_CMS]}
    return TestClient(app, raise_server_exceptions=False), sb


def _summary(**extra) -> dict:
    return {"exam_id": "exam-1", "exam_cycle_id": "cyc-2025", **extra}


def _create(client, payload):
    return client.post(f"{_BASE}/exam-competition-metrics", json={"reason": "seed status keys", "payload": payload})


def test_create_accepts_advertised_vacancies_and_a_status_only_summary(client_sb):
    client, sb = client_sb
    r = _create(client, _summary(vacancy_total=1056, metadata={"vacancy_basis": "advertised"}))
    assert r.status_code == 200, r.text
    meta = {"cutoffs_status": "not_published", "cutoffs_status_note": NOTE,
            "cutoffs_not_published_phases": ["phase-i"]}
    sb.db["exam_competition_metrics"].clear()
    r = _create(client, _summary(metadata=meta))
    assert r.status_code == 200, r.text
    row = sb.db["exam_competition_metrics"][0]
    assert row["metric_kind"] == "cycle_summary" and row.get("vacancy_total") is None
    assert row["metadata"] == meta and row["reviewer_status"] == "draft"


@pytest.mark.parametrize("payload, message", [
    (_summary(exam_phase_id="ph-1", cutoff_by_category={"general": {"marks": 60}},
              metadata={"cutoffs_status": "not_published", "cutoffs_status_note": NOTE}),
     "belongs to a cycle_summary row"),
    (_summary(exam_phase_id="ph-1", cutoff_by_category={"general": {"marks": 60}},
              metadata={"vacancy_basis": "final"}), "belongs to a cycle_summary row"),
    (_summary(metadata={"vacancy_basis": "advertised"}), "the row carries none"),
    (_summary(vacancy_total=10, metadata={"vacancy_basis": "notified"}), "vacancy_basis must be one of"),
    (_summary(metadata={"cutoffs_status": "not_published"}), "cutoffs_status_note is required"),
    (_summary(metadata={"cutoffs_status": "not_published", "cutoffs_status_note": "y" * 301}),
     "cutoffs_status_note is required"),
    (_summary(metadata={"cutoffs_status": "pending", "cutoffs_status_note": NOTE}), "cutoffs_status must be one of"),
    (_summary(metadata={"cutoffs_status_note": NOTE}), "need metadata.cutoffs_status"),
    (_summary(metadata={"cutoffs_status": "not_published", "cutoffs_status_note": NOTE,
                        "cutoffs_not_published_phases": "phase-i"}), "non-empty list of phase slugs"),
    (_summary(metadata={"cutoffs_status": "not_published", "cutoffs_status_note": NOTE,
                        "cutoffs_not_published_phases": ["phase-i", "phase-i"]}), "lists a phase twice"),
    (_summary(metadata={"cutoffs_status": "not_published", "cutoffs_status_note": NOTE,
                        "cutoffs_not_published_phases": ["interview"]}),
     "['interview'] are not phases of this cycle"),
    (_summary(vacancy_total=10, metadata="advertised"), "metadata must be an object"),
])
def test_create_refuses_invalid_status_keys(client_sb, payload, message):
    client, sb = client_sb
    r = _create(client, payload)
    assert r.status_code == 422, r.text
    assert message in r.json()["detail"]
    assert sb.db["exam_competition_metrics"] == []


def test_other_metadata_keys_are_untouched(client_sb):
    client, sb = client_sb
    r = _create(client, _summary(vacancy_total=10, metadata={"source_url": "https://example.invalid/n.pdf"}))
    assert r.status_code == 200, r.text
    assert sb.db["exam_competition_metrics"][0]["metadata"] == {"source_url": "https://example.invalid/n.pdf"}


def _patch(client, payload):
    return client.patch(f"{_BASE}/exam-competition-metrics/m-1",
                        json={"reason": "record status keys", "payload": payload})


def _seed(sb, **row):
    sb.db["exam_competition_metrics"].append({
        "id": "m-1", "exam_id": "exam-1", "exam_cycle_id": "cyc-2025", "exam_phase_id": None,
        "metric_kind": "cycle_summary", "reviewer_status": "draft", "vacancy_total": 1056,
        "vacancy_by_category": {}, "metadata": {"pack_import_id": "imp-1"}, **row})


def test_patch_validates_status_keys_on_the_merged_row(client_sb):
    client, sb = client_sb
    _seed(sb)
    ok = _patch(client, {"metadata": {"pack_import_id": "imp-1", "vacancy_basis": "advertised",
                                      "cutoffs_status": "not_published", "cutoffs_status_note": NOTE,
                                      "cutoffs_not_published_phases": ["phase-ii"]}})
    assert ok.status_code == 200, ok.text
    assert sb.db["exam_competition_metrics"][0]["metadata"]["vacancy_basis"] == "advertised"

    # Clearing the vacancy figure would leave a vacancy_basis describing nothing.
    r = _patch(client, {"vacancy_total": None})
    assert r.status_code == 422 and "the row carries none" in r.json()["detail"]
    r = _patch(client, {"metadata": {"cutoffs_status": "not_published", "cutoffs_status_note": NOTE,
                                     "cutoffs_not_published_phases": ["interview"]}})
    assert r.status_code == 422 and "not phases of this cycle" in r.json()["detail"]


def test_patch_refuses_status_keys_on_a_phase_cutoff(client_sb):
    client, sb = client_sb
    _seed(sb, exam_phase_id="ph-1", metric_kind="phase_cutoff", vacancy_total=None,
          cutoff_by_category={"general": {"marks": 60}})
    r = _patch(client, {"metadata": {"cutoffs_status": "not_published", "cutoffs_status_note": NOTE}})
    assert r.status_code == 422 and "belongs to a cycle_summary row" in r.json()["detail"]


def test_bulk_create_contract_caches_phase_slugs_per_cycle():
    sb = SBStub(_db())
    cache: dict = {}
    meta = {"cutoffs_status": "not_published", "cutoffs_status_note": NOTE}
    cms_api._prepare_competition_create(
        sb, _summary(metadata={**meta, "cutoffs_not_published_phases": ["phase-ii"]}), cache)
    with pytest.raises(HTTPException) as exc:
        cms_api._prepare_competition_create(
            sb, _summary(exam_cycle_id="cyc-2024", metadata={**meta, "cutoffs_not_published_phases": ["phase-ii"]}),
            cache)
    assert "not phases of this cycle" in exc.value.detail
    assert cache["_cycle_phase_slugs:cyc-2025"] == {"phase-i", "phase-ii"}
    assert cache["_cycle_phase_slugs:cyc-2024"] == {"interview"}


# ── read path ──────────────────────────────────────────────────────────────

def _read_db() -> dict:
    return {
        "exams": [{"id": "exam-1", "conducting_organization_id": "org-ibps"}],
        "organizations": [{"id": "org-ibps", "name": "Institute of Banking Personnel Selection",
                           "short_name": "IBPS"}],
        "exam_cycles": [{"id": f"cy-{y}", "exam_id": "exam-1", "year": y, "cycle_name": f"PO {y}"}
                        for y in (2023, 2024, 2025)],
        "exam_phases": [
            *({"id": f"ph-1-{y}", "exam_id": "exam-1", "exam_cycle_id": f"cy-{y}", "phase_slug": "phase-i",
               "phase_name": "Phase I", "phase_order": 1} for y in (2023, 2024, 2025)),
            *({"id": f"ph-2-{y}", "exam_id": "exam-1", "exam_cycle_id": f"cy-{y}", "phase_slug": "phase-ii",
               "phase_name": "Phase II", "phase_order": 2} for y in (2023, 2024, 2025)),
        ],
        "exam_streams": [],
        "exam_competition_metrics": [
            # 2023: final figure, no basis key (legacy) -> final.
            {"id": "m-23", "exam_id": "exam-1", "exam_cycle_id": "cy-2023", "exam_phase_id": None,
             "metric_kind": "cycle_summary", "is_current_published": True, "reviewer_status": "locked",
             "vacancy_total": 3049, "vacancy_by_category": {"general": 1200}, "metadata": {}},
            {"id": "c-23", "exam_id": "exam-1", "exam_cycle_id": "cy-2023", "exam_phase_id": "ph-2-2023",
             "metric_kind": "phase_cutoff", "is_current_published": True, "reviewer_status": "locked",
             "cutoff_by_category": {"general": {"marks": 80}}},
            # 2024: advertised figure; Phase I cutoff not published.
            {"id": "m-24", "exam_id": "exam-1", "exam_cycle_id": "cy-2024", "exam_phase_id": None,
             "metric_kind": "cycle_summary", "is_current_published": True, "reviewer_status": "reviewed",
             "vacancy_total": 4455, "vacancy_by_category": {"general": 1800},
             "metadata": {"pack_import_id": "imp-2", "vacancy_basis": "advertised",
                          "cutoffs_status": "not_published", "cutoffs_status_note": NOTE,
                          "cutoffs_not_published_phases": ["phase-i"]}},
            {"id": "c-24", "exam_id": "exam-1", "exam_cycle_id": "cy-2024", "exam_phase_id": "ph-2-2024",
             "metric_kind": "phase_cutoff", "is_current_published": True, "reviewer_status": "reviewed",
             "cutoff_by_category": {"general": {"marks": 82}}},
            # 2025: nothing but "cutoffs not published" for the whole cycle.
            {"id": "m-25", "exam_id": "exam-1", "exam_cycle_id": "cy-2025", "exam_phase_id": None,
             "metric_kind": "cycle_summary", "is_current_published": True, "reviewer_status": "reviewed",
             "vacancy_total": None, "vacancy_by_category": {},
             "metadata": {"cutoffs_status": "not_published", "cutoffs_status_note": NOTE}},
            # A draft saying otherwise never reaches the read path.
            {"id": "d-25", "exam_id": "exam-1", "exam_cycle_id": "cy-2025", "exam_phase_id": None,
             "metric_kind": "cycle_summary", "is_current_published": False, "reviewer_status": "draft",
             "vacancy_total": 9, "metadata": {"vacancy_basis": "advertised"}},
        ],
    }


def _by_cycle(series):
    return {(e["cycle_year"], e["phase_slug"]): e for e in series}


def test_series_entries_carry_vacancy_basis_and_cutoffs_status():
    entries = _by_cycle(competition_series(SBStub(_read_db()), "exam-1"))
    assert entries[(2023, None)]["vacancy_basis"] == "final"
    assert entries[(2023, None)]["cutoffs_status"] is None
    assert entries[(2024, None)]["vacancy_basis"] == "advertised"
    assert entries[(2024, "phase-ii")]["vacancy_basis"] == "advertised"  # projected with the figure
    assert entries[(2024, None)]["cutoffs_status"] == {
        "status": "not_published", "note": NOTE,
        "phases": [{"phase_slug": "phase-i", "phase_name": "Phase I"}], "conducting_body": "IBPS"}
    assert entries[(2025, None)]["vacancy_total"] is None and entries[(2025, None)]["vacancy_basis"] is None
    assert entries[(2025, None)]["cutoffs_status"] == {
        "status": "not_published", "note": NOTE, "phases": [], "conducting_body": "IBPS"}


def test_vacancy_points_carry_their_basis_and_a_status_only_cycle_has_no_point():
    vac = vacancy_series(competition_series(SBStub(_read_db()), "exam-1"))
    assert [(p["year"], p["count"], p["vacancy_basis"]) for p in vac["total"]] == [
        (2023, 3049, "final"), (2024, 4455, "advertised")]
    assert [(p["year"], p["vacancy_basis"]) for p in vac["by_category"]["general"]] == [
        (2023, "final"), (2024, "advertised")]


def test_cutoff_series_keys_stay_categories():
    cuts = cutoff_series(competition_series(SBStub(_read_db()), "exam-1"))
    assert sorted(cuts) == ["general"]
    assert [(p["year"], p["phase_slug"], p["marks"]) for p in cuts["general"]] == [
        (2023, "phase-ii", 80.0), (2024, "phase-ii", 82.0)]


def test_conducting_body_falls_back_to_the_name_then_none():
    db = _read_db()
    db["organizations"][0]["short_name"] = None
    entries = _by_cycle(competition_series(SBStub(db), "exam-1"))
    assert entries[(2025, None)]["cutoffs_status"]["conducting_body"] == "Institute of Banking Personnel Selection"
    db["exams"][0]["conducting_organization_id"] = None
    entries = _by_cycle(competition_series(SBStub(db), "exam-1"))
    assert entries[(2025, None)]["cutoffs_status"]["conducting_body"] is None


class _RecordingSB(SBStub):
    def __init__(self, db):
        super().__init__(db)
        self.tables: list[str] = []

    def table(self, name):
        self.tables.append(name)
        return super().table(name)


def test_no_body_lookup_without_a_not_published_cycle():
    db = _read_db()
    db["exam_competition_metrics"] = [m for m in db["exam_competition_metrics"] if m["id"] in ("m-23", "c-23")]
    sb = _RecordingSB(db)
    series = competition_series(sb, "exam-1")
    assert all(e["cutoffs_status"] is None for e in series)
    assert "organizations" not in sb.tables and "exams" not in sb.tables
