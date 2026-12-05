"""CYC-UX-1 — shared cycle timeline payload (phases[], target, U1a, B2)."""
from __future__ import annotations

from datetime import date, timedelta

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import exams as exams_api
from app.study_os import plan_timeline as service
from tests.persona_questions._stub import SBStub

TODAY = date.today()


def d(days: int) -> str:
    return (TODAY + timedelta(days=days)).isoformat()


def _seed(phases, *, cycle_extra=None, reviewer_status="verified"):
    cycle = {
        "id": "cyc-1", "exam_id": "exam-1", "reviewer_status": reviewer_status,
        "cycle_name": "UPSC CSE 2026", "status": "active", "year": 2026,
        "notification_date": d(-200), "source_url": "https://upsc.gov.in/notice.pdf",
        "exam_start": d(-100),
    }
    cycle.update(cycle_extra or {})
    rows = []
    for i, p in enumerate(phases, start=1):
        rows.append({
            "id": f"ph-{i}", "exam_id": "exam-1", "exam_cycle_id": "cyc-1",
            "phase_slug": p["name"].lower().replace(" ", "-"), "phase_order": i,
            "phase_name": p["name"], "status": p.get("status", "active"),
            "phase_start": p.get("start"), "phase_end": p.get("end"),
            "phase_kind": p.get("kind"),
        })
    return {
        "profiles": [{"id": "u-1", "target_exam": "upsc-cse"}],
        "exams": [{"id": "exam-1", "slug": "upsc-cse", "name": "UPSC CSE",
                   "exam_type": "recruitment", "is_active": True}],
        "exam_cycles": [cycle],
        "exam_phases": rows,
    }


CSE = [
    {"name": "Prelims", "start": d(-100), "end": d(-100), "status": "completed"},
    {"name": "Mains", "start": d(-40), "end": d(-30), "status": "completed"},
    {"name": "Personality Test", "start": d(4), "end": d(60)},
    {"name": "PYQ Archive"},
    {"name": "Reserve list", "start": d(70), "end": d(70), "status": "cancelled"},
]


def test_phases_shape_order_and_exclusions():
    out = service.get_plan_timeline(SBStub(_seed(CSE)), "u-1")
    names = [p["name"] for p in out["phases"]]
    assert names == ["Prelims", "Mains", "Personality Test"]
    first = out["phases"][0]
    assert set(first) == {"id", "name", "kind", "start", "end", "status", "is_target", "order"}
    assert [p["order"] for p in out["phases"]] == [1, 2, 3]
    assert [p["status"] for p in out["phases"]] == ["done", "done", "upcoming"]
    assert out["source_url"] == "https://upsc.gov.in/notice.pdf"
    assert out["cycle_status"] == "active"
    assert out["notification_date"] == d(-200)


def test_target_is_next_phase_start_not_first_phase():
    out = service.get_plan_timeline(SBStub(_seed(CSE)), "u-1")
    t = out["target"]
    assert t["phase"] == "Personality Test"
    assert t["date"] == d(4) and t["kind"] == "start" and t["days"] == 4
    assert t["phase_kind"] == "interview"  # recognised by name (U4)
    assert [p["is_target"] for p in out["phases"]] == [False, False, True]
    exam = [m for m in out["milestones"] if m["kind"] == "exam"]
    assert exam == [{"kind": "exam", "label": "Personality Test", "date": d(4), "status": "upcoming"}]
    # U2: phase markers are labelled with the phase name, never "Phase".
    labels = [m["label"] for m in out["milestones"] if m["kind"] == "phase"]
    assert labels == ["Prelims", "Mains", "Personality Test"]


def test_target_is_ongoing_phase_end():
    phases = [
        {"name": "Prelims", "start": d(-60), "end": d(-60), "status": "completed"},
        {"name": "Mains", "start": d(-2), "end": d(5)},
        {"name": "Interview", "start": d(40), "end": d(50)},
    ]
    out = service.get_plan_timeline(SBStub(_seed(phases)), "u-1")
    assert out["target"]["phase"] == "Mains"
    assert out["target"]["kind"] == "end" and out["target"]["date"] == d(5)
    assert [p["status"] for p in out["phases"]] == ["done", "ongoing", "upcoming"]


def test_undated_phase_is_tba_and_no_target_when_dated_phases_done():
    phases = [
        {"name": "Phase I", "start": d(-90), "end": d(-90), "status": "completed"},
        {"name": "Phase II", "start": d(-50), "end": d(-50), "status": "completed"},
        {"name": "Interview"},
    ]
    out = service.get_plan_timeline(SBStub(_seed(phases)), "u-1")
    assert [p["status"] for p in out["phases"]] == ["done", "done", "tba"]
    tba = out["phases"][2]
    assert tba["start"] is None and tba["end"] is None and tba["kind"] == "interview"
    assert out["target"] is None


def test_phase_kind_kept_when_classified():
    phases = [{"name": "Tier 1", "start": d(10), "end": d(12), "kind": "objective_written"}]
    out = service.get_plan_timeline(SBStub(_seed(phases)), "u-1")
    assert out["phases"][0]["kind"] == "objective_written"


# ── U1a ──────────────────────────────────────────────────────────────────
PH = [{"name": "Prelims", "start": d(30), "end": d(30)}]


def _apps(out):
    return [m["kind"] for m in out["milestones"] if m["kind"].startswith("application")]


def test_application_window_shown_when_consistent():
    seed = _seed(PH, cycle_extra={"notification_date": d(-20), "application_start": d(-20),
                                  "application_end": d(-5)})
    out = service.get_plan_timeline(SBStub(seed), "u-1")
    assert out["application_window"] == {"start": d(-20), "end": d(-5)}
    assert _apps(out) == ["application_start", "application_end"]
    labels = [m["label"] for m in out["milestones"] if m["kind"].startswith("application")]
    assert labels == ["Apps open", "Apps close"]


def test_application_window_hidden_when_it_starts_before_notification():
    seed = _seed(PH, cycle_extra={"notification_date": d(-20), "application_start": d(-400),
                                  "application_end": d(-380)})
    out = service.get_plan_timeline(SBStub(seed), "u-1")
    assert out["application_window"] is None
    assert _apps(out) == []


def test_application_window_hidden_when_it_ends_on_or_after_first_phase():
    seed = _seed(PH, cycle_extra={"notification_date": d(-20), "application_start": d(-10),
                                  "application_end": d(30)})
    out = service.get_plan_timeline(SBStub(seed), "u-1")
    assert out["application_window"] is None
    assert _apps(out) == []


def test_application_window_unit_rules():
    phases = [{"phase_start": d(30)}]
    ok = {"notification_date": d(-20), "application_start": d(-20), "application_end": d(29)}
    assert service._application_window(ok, phases) == {"start": d(-20), "end": d(29)}
    assert service._application_window({**ok, "application_end": None}, phases) is None
    assert service._application_window({**ok, "application_end": d(-30)}, phases) is None
    # No dated phase and no notification: only start ≤ end is required.
    assert service._application_window(
        {"application_start": d(1), "application_end": d(5)}, []
    ) == {"start": d(1), "end": d(5)}


# ── B2: public exam timeline ─────────────────────────────────────────────
def _exam_client(sb, monkeypatch):
    app = FastAPI()
    app.include_router(exams_api.router, prefix="/api")
    monkeypatch.setattr(exams_api, "get_supabase_admin", lambda: sb)
    return TestClient(app)


def test_exam_timeline_endpoint_needs_no_login(monkeypatch):
    body = _exam_client(SBStub(_seed(CSE)), monkeypatch).get("/api/exams/upsc-cse/timeline")
    assert body.status_code == 200
    data = body.json()
    assert data["exam"]["slug"] == "upsc-cse"
    assert [p["name"] for p in data["phases"]] == ["Prelims", "Mains", "Personality Test"]
    assert data["target"]["phase"] == "Personality Test"
    assert "milestones" not in data and "subjects" not in data


def test_exam_timeline_endpoint_reads_verified_cycles_only(monkeypatch):
    data = _exam_client(SBStub(_seed(CSE, reviewer_status="reviewed")), monkeypatch).get(
        "/api/exams/upsc-cse/timeline"
    ).json()
    assert data["phases"] == [] and data["target"] is None and data["cycle_id"] is None


def test_exam_timeline_endpoint_404_for_unknown_exam(monkeypatch):
    resp = _exam_client(SBStub(_seed(CSE)), monkeypatch).get("/api/exams/nope/timeline")
    assert resp.status_code == 404
