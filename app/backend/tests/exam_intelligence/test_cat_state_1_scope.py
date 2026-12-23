"""CAT-STATE-1 — state-scoped reservation categories, app layer.

* CMS validator (CS-c/CS-d): a state code is a 422 unless the exam's
  conducting organization is in that state; national codes pass everywhere.
  Covered through ``_prepare_competition_create``, the /bulk-import path and
  PATCH.
* Pack lint: ``metric_value_errors`` reports ``invalid_metric`` for a scoped
  code on the wrong exam when scopes are passed, and skips the check when
  they are not.
* Aspirant summary (CS-e): ``category_labels`` carries the label of every
  code in the series and nothing else.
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
from app.exam_intelligence import status as status_mod
from app.exam_intelligence.competition_packs.linter import lint_pack, metric_value_errors
from app.exam_intelligence.competition_packs.models import PackMetric
from tests.persona_questions._stub import SBStub

_BASE = "/api/admin/exam-intelligence-cms"
_STATE = {"central_equivalent": "obc", "added_by": "CAT-STATE-1"}


def _db() -> dict:
    return {
        "organizations": [
            {"id": "org-br", "name": "Bihar Public Service Commission", "state": "Bihar"},
            {"id": "org-ka", "name": "Karnataka Public Service Commission", "state": "Karnataka"},
            {"id": "org-ssc", "name": "Staff Selection Commission", "state": None},
        ],
        "exams": [
            {"id": "ex-br", "slug": "bpsc-cce", "name": "BPSC CCE", "conducting_organization_id": "org-br"},
            {"id": "ex-ka", "slug": "kpsc-kas", "name": "KPSC KAS", "conducting_organization_id": "org-ka"},
            {"id": "ex-ssc", "slug": "ssc-cgl", "name": "SSC CGL", "conducting_organization_id": "org-ssc"},
            {"id": "ex-orphan", "slug": "orphan", "name": "No organization", "conducting_organization_id": None},
        ],
        "reservation_categories": [
            *({"id": f"rc-{c}", "code": c, "label": c.upper(), "is_active": True,
               "category_axis": "vertical", "metadata": {}}
              for c in ("general", "ews", "obc", "sc", "st")),
            {"id": "rc-br_ebc", "code": "br_ebc", "label": "EBC (Bihar)", "is_active": True,
             "category_axis": "vertical", "metadata": {"state": "Bihar", **_STATE}},
            {"id": "rc-ka_2a", "code": "ka_2a", "label": "Category 2A (Karnataka)", "is_active": True,
             "category_axis": "vertical", "metadata": {"state": "Karnataka", **_STATE}},
        ],
        "exam_streams": [],
        "exam_competition_metrics": [],
        "admin_audit_logs": [],
    }


def _cutoff_row(exam: str, code: str) -> dict:
    return {"exam_id": exam, "exam_cycle_id": f"cy-{exam}", "exam_phase_id": f"ph-{exam}",
            "cutoff_by_category": {code: {"marks": 100}}}


def _vacancy_row(exam: str, code: str) -> dict:
    return {"exam_id": exam, "exam_cycle_id": f"cy-{exam}", "vacancy_by_category": {code: 5}}


def _msg(code: str, state: str, exam: str, org_state: str) -> str:
    return f"category {code} is scoped to {state}; exam {exam} is conducted by an organization in {org_state}"


# ── validator: _prepare_competition_create ──────────────────────────────────


@pytest.mark.parametrize("row", [_cutoff_row("ex-br", "br_ebc"), _vacancy_row("ex-br", "br_ebc")])
def test_state_code_on_its_own_state_passes(row):
    prepared = cms_api._prepare_competition_create(SBStub(_db()), row, {})
    assert prepared["reviewer_status"] == "draft"


@pytest.mark.parametrize("exam, org_state", [("ex-ssc", "no state"), ("ex-orphan", "no state"),
                                             ("ex-ka", "Karnataka")])
@pytest.mark.parametrize("make", [_cutoff_row, _vacancy_row])
def test_state_code_on_another_or_no_state_is_422(exam, org_state, make):
    with pytest.raises(HTTPException) as exc:
        cms_api._prepare_competition_create(SBStub(_db()), make(exam, "br_ebc"), {})
    assert exc.value.status_code == 422
    assert exc.value.detail == _msg("br_ebc", "Bihar", exam, org_state)


@pytest.mark.parametrize("exam", ["ex-br", "ex-ka", "ex-ssc", "ex-orphan"])
def test_national_code_passes_on_every_exam(exam):
    cms_api._prepare_competition_create(SBStub(_db()), _cutoff_row(exam, "general"), {})


def test_scope_and_exam_state_are_cached():
    cache: dict = {}
    cms_api._prepare_competition_create(SBStub(_db()), _cutoff_row("ex-ka", "ka_2a"), cache)
    assert cache["_reservation_category_states"] == {"br_ebc": "Bihar", "ka_2a": "Karnataka"}
    assert cache["_exam_org_state:ex-ka"] == "Karnataka"


def test_national_only_row_never_reads_the_exam_state():
    cache: dict = {}
    cms_api._prepare_competition_create(SBStub(_db()), _cutoff_row("ex-ka", "general"), cache)
    assert "_exam_org_state:ex-ka" not in cache


def test_offline_without_cache_entries_skips_only_the_state_check():
    cache = {"_reservation_category_codes": {"general", "br_ebc"}}
    prepared = cms_api._prepare_competition_create(None, _cutoff_row("ex-ssc", "br_ebc"), cache)
    assert prepared["metric_kind"] == "phase_cutoff"


# ── validator: /bulk-import and PATCH ───────────────────────────────────────


def _client(sb: SBStub) -> TestClient:
    app = FastAPI()
    app.include_router(cms_api.router, prefix="/api")
    cms_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    app.dependency_overrides[cms_api._flag_enabled] = lambda: None
    app.dependency_overrides[get_current_user] = lambda: {
        "id": "admin-1", "role": "super_admin", "permissions": [cms_api.PERM_CMS],
    }
    return TestClient(app, raise_server_exceptions=False)


def test_bulk_path_applies_the_same_four_cases():
    sb = SBStub(_db())
    r = _client(sb).post(f"{_BASE}/bulk-import", json={
        "reason": "loading state psc cutoffs", "entity": "exam-competition-metrics",
        "rows": [
            _cutoff_row("ex-br", "br_ebc"),   # own state
            _cutoff_row("ex-ssc", "br_ebc"),  # no state
            _cutoff_row("ex-ka", "br_ebc"),   # other state
            _cutoff_row("ex-ssc", "general"),  # national
        ],
    })
    body = r.json()
    assert r.status_code == 200, body
    assert [res["ok"] for res in body["results"]] == [True, False, False, True], body
    errors = [json.dumps(res) for res in body["results"] if not res["ok"]]
    assert _msg("br_ebc", "Bihar", "ex-ssc", "no state") in errors[0]
    assert _msg("br_ebc", "Bihar", "ex-ka", "Karnataka") in errors[1]


def test_patch_checks_against_the_existing_rows_exam():
    db = _db()
    db["exam_competition_metrics"].append({
        "id": "m-1", "exam_id": "ex-ka", "exam_cycle_id": "cy-ex-ka", "exam_phase_id": "ph-ex-ka",
        "metric_kind": "phase_cutoff", "reviewer_status": "draft",
        "cutoff_by_category": {"ka_2a": {"marks": 10}},
    })
    client = _client(SBStub(db))
    bad = client.patch(f"{_BASE}/exam-competition-metrics/m-1", json={
        "reason": "correcting category", "payload": {"cutoff_by_category": {"br_ebc": {"marks": 10}}},
    })
    assert bad.status_code == 422
    assert bad.json()["detail"] == _msg("br_ebc", "Bihar", "ex-ka", "Karnataka")


# ── pack lint ───────────────────────────────────────────────────────────────

_PACK = json.loads((Path(__file__).resolve().parents[1] / "fixtures" / "competition_packs"
                    / "synthetic-officers-2026.json").read_text(encoding="utf-8"))


def _cutoff_metric(code: str) -> PackMetric:
    raw = copy.deepcopy(next(m for m in _PACK["metrics"] if m["kind"] == "phase_cutoff"))
    old = next(iter(raw["cutoff_by_category"]))
    raw["cutoff_by_category"] = {code: raw["cutoff_by_category"][old]}
    for ev in raw["evidence"]:
        if ev.get("category_code") == old:
            ev["category_code"] = code
    return PackMetric.model_validate(raw)


_CODES = ("general", "ews", "obc", "sc", "st", "br_ebc", "ka_2a")
_SCOPES = {"br_ebc": "Bihar", "ka_2a": "Karnataka"}


def test_pack_scoped_code_on_the_wrong_exam_is_invalid_metric():
    errors = metric_value_errors(_cutoff_metric("br_ebc"), _CODES,
                                 category_states=_SCOPES, exam_org_state="Karnataka")
    assert [e["code"] for e in errors] == ["invalid_metric"]
    assert "category br_ebc is scoped to Bihar" in errors[0]["message"]
    assert "organization in Karnataka" in errors[0]["message"]
    no_state = metric_value_errors(_cutoff_metric("br_ebc"), _CODES,
                                   category_states=_SCOPES, exam_org_state=None)
    assert "organization in no state" in no_state[0]["message"]


def test_pack_scoped_code_on_its_own_state_passes():
    assert metric_value_errors(_cutoff_metric("br_ebc"), _CODES,
                               category_states=_SCOPES, exam_org_state="Bihar") == []


def test_pack_without_scopes_skips_the_state_check():
    assert metric_value_errors(_cutoff_metric("br_ebc"), _CODES) == []


def test_lint_pack_forwards_the_scopes():
    pack = copy.deepcopy(_PACK)
    idx = next(i for i, m in enumerate(pack["metrics"]) if m["kind"] == "phase_cutoff")
    pack["metrics"][idx] = json.loads(_cutoff_metric("ka_2a").model_dump_json(exclude_none=True))
    bad = lint_pack(pack, category_codes=_CODES, category_states=_SCOPES, exam_org_state="Bihar")
    assert "invalid_metric" in [e["code"] for e in bad["errors"]]
    good = lint_pack(pack, category_codes=_CODES, category_states=_SCOPES, exam_org_state="Karnataka")
    assert "invalid_metric" not in [e["code"] for e in good["errors"]]


def test_lint_pack_wrong_state_message_names_the_exam_slug():
    pack = copy.deepcopy(_PACK)
    idx = next(i for i, m in enumerate(pack["metrics"]) if m["kind"] == "phase_cutoff")
    pack["metrics"][idx] = json.loads(_cutoff_metric("ka_2a").model_dump_json(exclude_none=True))
    report = lint_pack(pack, category_codes=_CODES, category_states=_SCOPES, exam_org_state="Bihar")
    [err] = [e for e in report["errors"] if e["code"] == "invalid_metric"]
    assert pack["exam_slug"] and f"exam {pack['exam_slug']} " in err["message"]
    assert "pack-exam" not in err["message"]


# ── aspirant summary: category_labels ───────────────────────────────────────


def _summary_db() -> dict:
    db = _db()
    db["exam_cycles"] = [{"id": "cy-ka-2024", "exam_id": "ex-ka", "year": 2024}]
    db["exam_phases"] = [{"id": "ph-ka", "exam_id": "ex-ka", "exam_cycle_id": "cy-ka-2024",
                          "phase_name": "Prelims", "phase_slug": "prelims", "phase_order": 1}]
    db["exam_competition_metrics"] = [{
        "id": "m-ka", "exam_id": "ex-ka", "exam_cycle_id": "cy-ka-2024", "exam_phase_id": "ph-ka",
        "metric_kind": "phase_cutoff", "is_current_published": True, "reviewer_status": "reviewed",
        "score_basis": "raw",
        "cutoff_by_category": {"general": {"marks": 120}, "ka_2a": {"marks": 110}},
    }]
    return db


def test_summary_carries_labels_for_series_codes_only():
    status_mod._summary_by_exam.clear()
    status_mod._exam_by_key.clear()
    payload = status_mod.exam_intelligence_summary(SBStub(_summary_db()), "kpsc-kas")
    assert set(payload["cutoff_series"]) == {"general", "ka_2a"}
    labels = payload["category_labels"]
    assert labels["ka_2a"] == {"label": "Category 2A (Karnataka)", "axis": "vertical"}
    assert labels["general"]["label"] == "GENERAL"
    assert "br_ebc" not in labels and "obc" not in labels
    assert set(labels) == {"general", "ka_2a"}


def test_summary_without_series_has_empty_labels():
    assert status_mod.category_labels(SBStub(_db()), set()) == {}
