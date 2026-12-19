"""EI-VC-2 — stream-dimensioned competition metrics (CMS write path + read path).

Write path: stream_id/score_basis on create, stream-belongs-to-exam 422,
categories validated against the active DB set (horizontal codes included),
the VC-D5 cutoff value shape, PATCH scope immutability, and the shared
create contract on /bulk-import (VC-D7).

Read path: two streams of one (cycle, phase) stay two series entries and two
cutoff points; vacancies are per stream; a missing year is absent, never 0.
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import admin_exam_intel_cms as cms_api
from app.core.auth import get_current_user
from app.exam_intelligence.competition import (
    competition_series,
    cutoff_series,
    vacancy_series,
)
from tests.persona_questions._stub import SBStub

_BASE = "/api/admin/exam-intelligence-cms"
_WORKING = ("draft", "pending_review")


class _UniqueSB(SBStub):
    """SBStub that enforces ecm_working_phase_cutoff_uq the way Postgres does
    (migration 319): one working row per (exam, cycle, stream, phase)."""

    def table(self, name):
        q = super().table(name)
        if name != "exam_competition_metrics":
            return q
        db = self.db
        original = q.insert

        def insert(payload):
            for row in payload if isinstance(payload, list) else [payload]:
                key = (row.get("exam_id"), row.get("exam_cycle_id"), row.get("stream_id"), row.get("exam_phase_id"))
                for existing in db.get("exam_competition_metrics", []):
                    if (
                        existing.get("metric_kind") == row.get("metric_kind") == "phase_cutoff"
                        and existing.get("reviewer_status") in _WORKING
                        and not existing.get("superseded_at")
                        and (existing.get("exam_id"), existing.get("exam_cycle_id"),
                             existing.get("stream_id"), existing.get("exam_phase_id")) == key
                    ):
                        raise RuntimeError('duplicate key value violates unique constraint "ecm_working_phase_cutoff_uq"')
            return original(payload)

        q.insert = insert
        return q


def _db() -> dict:
    return {
        "exams": [
            {"id": "exam-1", "slug": "rbi-grade-b", "name": "RBI Grade B", "is_active": True},
            {"id": "exam-2", "slug": "sebi-grade-a", "name": "SEBI Grade A", "is_active": True},
        ],
        "exam_streams": [
            {"id": "st-gen", "exam_id": "exam-1", "stream_key": "dr-general", "name": "DR General"},
            {"id": "st-depr", "exam_id": "exam-1", "stream_key": "dr-depr", "name": "DR DEPR"},
            {"id": "st-other", "exam_id": "exam-2", "stream_key": "legal", "name": "Legal"},
        ],
        "reservation_categories": [
            *({"id": f"rc-{c}", "code": c, "is_active": True, "category_axis": "vertical"}
              for c in ("general", "ews", "obc", "sc", "st")),
            *({"id": f"rc-{c}", "code": c, "is_active": True, "category_axis": "horizontal"}
              for c in ("pwbd_1", "pwbd_2", "pwbd_3", "pwbd_4", "pwbd_5", "esm")),
            {"id": "rc-old", "code": "retired_code", "is_active": False, "category_axis": "vertical"},
        ],
        "exam_competition_metrics": [],
        "admin_audit_logs": [],
    }


def _client(sb: SBStub) -> TestClient:
    app = FastAPI()
    app.include_router(cms_api.router, prefix="/api")
    cms_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    app.dependency_overrides[cms_api._flag_enabled] = lambda: None
    app.dependency_overrides[get_current_user] = lambda: {
        "id": "admin-1", "role": "super_admin", "permissions": [cms_api.PERM_CMS],
    }
    return TestClient(app, raise_server_exceptions=False)


def _cutoff_payload(stream_id: str | None = "st-gen", cutoff: dict | None = None, **extra) -> dict:
    payload = {
        "exam_id": "exam-1",
        "exam_cycle_id": "cyc-2024",
        "exam_phase_id": "ph-1",
        "cutoff_by_category": cutoff if cutoff is not None else {"general": {"marks": 60.5, "max_marks": 200}},
        **extra,
    }
    if stream_id is not None:
        payload["stream_id"] = stream_id
    return payload


def _create(client: TestClient, payload: dict):
    return client.post(
        f"{_BASE}/exam-competition-metrics",
        json={"reason": "seeding stream cutoff", "payload": payload},
    )


# ── single create ────────────────────────────────────────────────────────


def test_two_streams_of_one_exam_cycle_phase_are_both_accepted():
    sb = _UniqueSB(_db())
    client = _client(sb)
    assert _create(client, _cutoff_payload("st-gen")).status_code == 200
    assert _create(client, _cutoff_payload("st-depr")).status_code == 200
    rows = sb.db["exam_competition_metrics"]
    assert sorted(r["stream_id"] for r in rows) == ["st-depr", "st-gen"]
    assert {r["metric_kind"] for r in rows} == {"phase_cutoff"}
    assert {r["reviewer_status"] for r in rows} == {"draft"}
    assert {r["source_kind"] for r in rows} == {"manual"}


def test_client_cannot_supply_source_kind():
    sb = _UniqueSB(_db())
    assert _create(_client(sb), {**_cutoff_payload("st-gen"), "source_kind": "auto_extracted"}).status_code == 200
    assert sb.db["exam_competition_metrics"][0]["source_kind"] == "manual"


def test_duplicate_working_row_for_same_stream_is_rejected():
    sb = _UniqueSB(_db())
    client = _client(sb)
    assert _create(client, _cutoff_payload("st-gen")).status_code == 200
    r = _create(client, _cutoff_payload("st-gen"))
    assert r.status_code == 409, r.text
    assert len(sb.db["exam_competition_metrics"]) == 1


def test_stream_of_another_exam_is_422():
    sb = _UniqueSB(_db())
    r = _create(_client(sb), _cutoff_payload("st-other"))
    assert r.status_code == 422, r.text
    assert "stream_id does not belong to exam_id" in r.text
    assert sb.db["exam_competition_metrics"] == []


def test_unknown_stream_is_422():
    r = _create(_client(_UniqueSB(_db())), _cutoff_payload("st-missing"))
    assert r.status_code == 422, r.text


def test_horizontal_category_accepted_unknown_and_inactive_rejected():
    sb = _UniqueSB(_db())
    client = _client(sb)
    ok = _create(client, _cutoff_payload("st-gen", {"general": {"marks": 60}, "pwbd_1": {"marks": 40}, "esm": {"marks": 45}}))
    assert ok.status_code == 200, ok.text
    for code in ("ur_pwd", "retired_code"):
        r = _create(client, _cutoff_payload("st-depr", {code: {"marks": 40}}))
        assert r.status_code == 422, (code, r.text)
        assert "unknown category" in r.text


def test_vacancy_by_category_accepts_horizontal_codes_on_cycle_summary():
    sb = _UniqueSB(_db())
    r = _create(_client(sb), {
        "exam_id": "exam-1", "exam_cycle_id": "cyc-2024", "stream_id": "st-gen",
        "vacancy_total": 10, "vacancy_by_category": {"general": 6, "obc": 4, "pwbd_2": 1},
    })
    assert r.status_code == 200, r.text
    row = sb.db["exam_competition_metrics"][0]
    assert row["metric_kind"] == "cycle_summary" and row["stream_id"] == "st-gen"


def test_full_vc_d5_shape_and_score_basis_accepted():
    sb = _UniqueSB(_db())
    r = _create(_client(sb), _cutoff_payload("st-gen", {
        "general": {"marks": 60.25, "max_marks": 200, "sections": {"English": 12.5, "Reasoning": 15}},
        "sc": {"marks": 33, "qualifying_only": True},
    }, score_basis="normalised"))
    assert r.status_code == 200, r.text
    assert sb.db["exam_competition_metrics"][0]["score_basis"] == "normalised"


@pytest.mark.parametrize("value", [
    70,                                                    # bare value
    {"max_marks": 200},                                    # marks missing
    {"marks": "60"},                                       # non-numeric marks
    {"marks": True},                                       # bool is not a number
    {"marks": -1},                                         # negative
    {"marks": 60, "max_marks": 0},                         # max_marks must be > 0
    {"marks": 60, "stage": "prelims"},                     # unknown key
    {"marks": 60, "score_basis": "raw"},                   # unknown key (row-level field)
    {"marks": 60, "sections": {"English": -2}},            # negative section
    {"marks": 60, "sections": {"English": "12"}},          # non-numeric section
    {"marks": 60, "sections": {}},                         # empty sections
    {"marks": 60, "sections": [12, 15]},                   # sections not an object
    {"marks": 60, "qualifying_only": "yes"},               # non-bool flag
])
def test_vc_d5_shape_violations_rejected(value):
    sb = _UniqueSB(_db())
    r = _create(_client(sb), _cutoff_payload("st-gen", {"general": value}))
    assert r.status_code == 422, (value, r.text)
    assert sb.db["exam_competition_metrics"] == []


def test_invalid_score_basis_rejected():
    r = _create(_client(_UniqueSB(_db())), _cutoff_payload("st-gen", score_basis="scaled"))
    assert r.status_code == 422, r.text


def test_category_lookup_failure_fails_closed_not_silently():
    class _BrokenCategories(_UniqueSB):
        def table(self, name):
            if name == "reservation_categories":
                raise RuntimeError("connection reset")
            return super().table(name)

    sb = _BrokenCategories(_db())
    r = _create(_client(sb), _cutoff_payload("st-gen"))
    assert r.status_code >= 500, r.text
    assert sb.db["exam_competition_metrics"] == []


# ── PATCH ────────────────────────────────────────────────────────────────


def test_patch_cannot_move_stream_and_validates_new_shape():
    sb = _UniqueSB(_db())
    sb.db["exam_competition_metrics"].append({
        "id": "m-1", "exam_id": "exam-1", "exam_cycle_id": "cyc-2024", "exam_phase_id": "ph-1",
        "stream_id": "st-gen", "metric_kind": "phase_cutoff", "reviewer_status": "draft",
        "cutoff_by_category": {"general": {"marks": 60}},
    })
    client = _client(sb)
    r = client.patch(f"{_BASE}/exam-competition-metrics/m-1", json={
        "reason": "correct cutoff value",
        "payload": {"stream_id": "st-depr", "cutoff_by_category": {"general": {"marks": 61, "qualifying_only": False}}},
    })
    assert r.status_code == 200, r.text
    row = sb.db["exam_competition_metrics"][0]
    assert row["stream_id"] == "st-gen"
    assert row["cutoff_by_category"]["general"]["marks"] == 61

    bad = client.patch(f"{_BASE}/exam-competition-metrics/m-1", json={
        "reason": "bad shape attempt",
        "payload": {"cutoff_by_category": {"general": {"marks": 61, "note": "x"}}},
    })
    assert bad.status_code == 422, bad.text


def test_patch_stream_only_payload_has_no_allowed_fields():
    sb = _UniqueSB(_db())
    sb.db["exam_competition_metrics"].append({
        "id": "m-1", "exam_id": "exam-1", "exam_cycle_id": "cyc-2024", "stream_id": "st-gen",
        "metric_kind": "cycle_summary", "reviewer_status": "draft",
    })
    r = _client(sb).patch(f"{_BASE}/exam-competition-metrics/m-1", json={
        "reason": "try to move stream", "payload": {"stream_id": "st-depr"},
    })
    assert r.status_code == 422, r.text


# ── bulk import (VC-D7) ──────────────────────────────────────────────────


def _bulk(client: TestClient, rows: list[dict]):
    return client.post(f"{_BASE}/bulk-import", json={
        "reason": "bulk loading stream cutoffs", "entity": "exam-competition-metrics", "rows": rows,
    })


def test_bulk_rows_get_the_single_create_contract():
    sb = _UniqueSB(_db())
    r = _bulk(_client(sb), [
        {**_cutoff_payload("st-gen"), "reviewer_status": "locked"},
        {**_cutoff_payload("st-depr"), "metric_kind": "cycle_summary", "version_no": 9},
        {"exam_id": "exam-1", "exam_cycle_id": "cyc-2024", "stream_id": "st-gen", "vacancy_total": 50,
         "metadata": {"note": "official notification"}},
    ])
    body = r.json()
    assert r.status_code == 200 and body["ok_count"] == 3, body
    rows = sb.db["exam_competition_metrics"]
    assert [r["metric_kind"] for r in rows] == ["phase_cutoff", "phase_cutoff", "cycle_summary"]
    assert all(r["reviewer_status"] == "draft" and r["version_no"] == 1 for r in rows)
    assert all(r["source_kind"] == "bulk_import" for r in rows)
    assert all("source_kind" not in (r.get("metadata") or {}) for r in rows)
    assert rows[2]["metadata"]["note"] == "official notification"


def test_bulk_rows_get_the_same_validation():
    sb = _UniqueSB(_db())
    r = _bulk(_client(sb), [
        _cutoff_payload("st-gen", {"general": {"marks": "60"}}),          # VC-D5 violation
        _cutoff_payload("st-other"),                                       # stream of another exam
        _cutoff_payload("st-gen", {"nope": {"marks": 60}}),                # unknown category
        {"exam_id": "exam-1", "exam_phase_id": "ph-1",
         "cutoff_by_category": {"general": {"marks": 60}}},               # no cycle anchor
        _cutoff_payload("st-gen"),                                         # valid
    ])
    body = r.json()
    assert body["ok_count"] == 1 and body["error_count"] == 4, body
    assert [res["ok"] for res in body["results"]] == [False, False, False, False, True]


def test_bulk_cutoff_on_cycle_level_row_rejected():
    sb = _UniqueSB(_db())
    row = _cutoff_payload("st-gen")
    row.pop("exam_phase_id")
    body = _bulk(_client(sb), [row]).json()
    assert body["ok_count"] == 0 and body["error_count"] == 1, body
    assert "cycle_summary and cannot carry cutoff" in body["results"][0]["error"]
    assert sb.db["exam_competition_metrics"] == []


# ── read path ────────────────────────────────────────────────────────────


def _read_db() -> dict:
    def phase_cutoff(mid, cycle, stream, cut, **extra):
        return {"id": mid, "exam_id": "exam-1", "exam_cycle_id": cycle, "exam_phase_id": "ph-1",
                "stream_id": stream, "metric_kind": "phase_cutoff", "is_current_published": True,
                "reviewer_status": "reviewed", "cutoff_by_category": cut, **extra}

    def cycle_summary(mid, cycle, stream, total, cats):
        return {"id": mid, "exam_id": "exam-1", "exam_cycle_id": cycle, "exam_phase_id": None,
                "stream_id": stream, "metric_kind": "cycle_summary", "is_current_published": True,
                "reviewer_status": "locked", "vacancy_total": total, "vacancy_by_category": cats}

    return {
        "exam_cycles": [
            {"id": "cy-2022", "exam_id": "exam-1", "year": 2022},
            {"id": "cy-2023", "exam_id": "exam-1", "year": 2023},
            {"id": "cy-2024", "exam_id": "exam-1", "year": 2024},
        ],
        "exam_phases": [
            {"id": "ph-1", "exam_id": "exam-1", "phase_name": "Phase I", "phase_slug": "phase-i", "phase_order": 1},
        ],
        "exam_streams": [
            {"id": "st-gen", "exam_id": "exam-1", "stream_key": "dr-general", "name": "DR General"},
            {"id": "st-depr", "exam_id": "exam-1", "stream_key": "dr-depr", "name": "DR DEPR"},
        ],
        "exam_competition_metrics": [
            phase_cutoff("p1", "cy-2024", "st-gen",
                         {"general": {"marks": 60, "max_marks": 200, "sections": {"English": 10}}},
                         score_basis="raw"),
            phase_cutoff("p2", "cy-2024", "st-depr",
                         {"general": {"marks": 70, "max_marks": 200}, "sc": {"marks": 30, "qualifying_only": True}},
                         score_basis="normalised"),
            # dr-general has 2022 and 2024 only; 2023 missing must stay absent.
            phase_cutoff("p3", "cy-2022", "st-gen", {"general": {"marks": 55, "max_marks": 200}}, score_basis="raw"),
            cycle_summary("v1", "cy-2024", "st-gen", 40, {"general": 20, "pwbd_1": 2}),
            cycle_summary("v2", "cy-2024", "st-depr", 10, {"general": 5}),
            # draft row of a third scope must not leak
            {**phase_cutoff("p4", "cy-2023", "st-gen", {"general": {"marks": 99}}),
             "reviewer_status": "draft", "is_current_published": False},
        ],
    }


def test_two_streams_same_year_phase_are_two_series_entries():
    series = competition_series(SBStub(_read_db()), "exam-1")
    keys = [(e["cycle_year"], e["phase_slug"], e["stream_key"]) for e in series]
    assert (2024, "phase-i", "dr-general") in keys and (2024, "phase-i", "dr-depr") in keys
    gen_2024 = next(e for e in series if e["cycle_year"] == 2024 and e["stream_key"] == "dr-general" and e["phase_slug"])
    depr_2024 = next(e for e in series if e["cycle_year"] == 2024 and e["stream_key"] == "dr-depr" and e["phase_slug"])
    # Sibling inheritance matches the stream: each phase row gets its own stream's vacancies.
    assert gen_2024["vacancy_total"] == 40
    assert depr_2024["vacancy_total"] == 10


def test_cutoff_points_carry_stream_and_value_details_without_overwrite():
    cuts = cutoff_series(competition_series(SBStub(_read_db()), "exam-1"))
    general_2024 = [p for p in cuts["general"] if p["year"] == 2024]
    assert sorted((p["stream_key"], p["marks"]) for p in general_2024) == [("dr-depr", 70.0), ("dr-general", 60.0)]
    gen = next(p for p in general_2024 if p["stream_key"] == "dr-general")
    assert gen["stream_name"] == "DR General" and gen["stream_id"] == "st-gen"
    assert gen["score_basis"] == "raw" and gen["max_marks"] == 200.0
    assert gen["sections"] == {"English": 10.0} and gen["qualifying_only"] is False
    depr_sc = cuts["sc"][0]
    assert depr_sc["qualifying_only"] is True and depr_sc["score_basis"] == "normalised"


def test_missing_year_is_absent_never_zero():
    cuts = cutoff_series(competition_series(SBStub(_read_db()), "exam-1"))
    gen_years = sorted(p["year"] for p in cuts["general"] if p["stream_key"] == "dr-general")
    assert gen_years == [2022, 2024]
    assert all(p["marks"] != 0 for p in cuts["general"])


def test_vacancy_series_is_per_stream():
    vac = vacancy_series(competition_series(SBStub(_read_db()), "exam-1"))
    assert sorted((p["year"], p["stream_key"], p["count"]) for p in vac["total"]) == [
        (2024, "dr-depr", 10), (2024, "dr-general", 40),
    ]
    assert vac["by_category"]["pwbd_1"] == [
        {"year": 2024, "count": 2, "stream_id": "st-gen", "stream_key": "dr-general", "stream_name": "DR General",
         "vacancy_basis": "final"},
    ]
