"""COV-RESECT-1 W3 — placement edited in place on
``PATCH /api/admin/exam-intelligence/topic-coverage/{id}``, plus the read-only
``GET /exams/{exam_id}/placement-structure`` the operator script reads.
"""
from __future__ import annotations

import uuid

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import admin_exam_intelligence as admin_module
from app.core.auth import get_current_user
from tests.persona_questions._stub import SBStub

EXAM, OTHER_EXAM = "exam-1", "exam-2"
CYCLE = "cycle-1"
P1, P2, P_OTHER = (str(uuid.UUID(int=i)) for i in (1, 2, 3))
S1, S2, S_OTHER = (str(uuid.UUID(int=i)) for i in (11, 12, 13))
MISSING = str(uuid.UUID(int=99))
URL = "/api/admin/exam-intelligence/topic-coverage/cov-1"


def _db(**row_overrides) -> dict:
    row = {
        "id": "cov-1", "exam_id": EXAM, "exam_cycle_id": None, "exam_phase_id": None,
        "section_id": None, "topic_id": "topic-1", "reviewer_status": "locked",
        "exam_priority_score": 70.0, "review_notes": None, "reviewed_by": None, "reviewed_at": None,
    }
    row.update(row_overrides)
    return {
        "exam_topic_coverage": [row],
        "exam_phases": [
            {"id": P1, "exam_id": EXAM, "exam_cycle_id": CYCLE, "phase_name": "Phase I", "phase_order": 1},
            {"id": P2, "exam_id": EXAM, "exam_cycle_id": CYCLE, "phase_name": "Phase II", "phase_order": 2},
            {"id": P_OTHER, "exam_id": OTHER_EXAM, "exam_cycle_id": "c-x", "phase_name": "X", "phase_order": 1},
        ],
        "exam_phase_sections": [
            {"id": S1, "exam_phase_id": P1, "subject_id": "subj-ga", "section_label": "Paper 1", "sort_order": 1},
            {"id": S2, "exam_phase_id": P2, "subject_id": "subj-ga", "section_label": "Paper 2", "sort_order": 1},
            {"id": S_OTHER, "exam_phase_id": P_OTHER, "subject_id": "subj-ga", "section_label": "X", "sort_order": 1},
        ],
        "admin_audit_logs": [],
    }


def _client(sb: SBStub) -> TestClient:
    app = FastAPI()
    app.include_router(admin_module.router, prefix="/api")
    admin_module.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    app.dependency_overrides[get_current_user] = lambda: {
        "id": "admin-1", "email": "a@x", "role": "super_admin", "permissions": [admin_module.ADMIN_PERM],
    }
    return TestClient(app)


def _code(r) -> str:
    return (r.json().get("detail") or {}).get("code")


def test_happy_path_places_row_keeps_lock_and_audits():
    sb = SBStub(_db())
    r = _client(sb).patch(URL, json={"phase_id": P1, "section_id": S1})
    assert r.status_code == 200, r.text
    row = sb.db["exam_topic_coverage"][0]
    assert (row["exam_phase_id"], row["section_id"]) == (P1, S1)
    assert row["reviewer_status"] == "locked"
    assert row["exam_cycle_id"] is None  # never written
    assert row["reviewed_by"] == "admin-1" and row["reviewed_at"]
    audits = [a for a in sb.db["admin_audit_logs"] if a.get("action") == "exam_topic_coverage.placement_edit"]
    assert len(audits) == 1
    assert audits[0]["old_value"] == {"exam_phase_id": None, "section_id": None}
    assert audits[0]["new_value"] == {"exam_phase_id": P1, "section_id": S1}
    assert audits[0]["entity_id"] == "cov-1"


def test_grading_only_edit_writes_no_placement_audit():
    sb = SBStub(_db())
    r = _client(sb).patch(URL, json={"review_notes": "ok"})
    assert r.status_code == 200, r.text
    assert sb.db["admin_audit_logs"] == []


def test_phase_not_found():
    r = _client(SBStub(_db())).patch(URL, json={"phase_id": MISSING, "section_id": S1})
    assert r.status_code == 422 and _code(r) == "phase_not_found", r.text


def test_phase_wrong_exam():
    r = _client(SBStub(_db())).patch(URL, json={"phase_id": P_OTHER, "section_id": S_OTHER})
    assert r.status_code == 422 and _code(r) == "phase_wrong_exam", r.text


def test_section_not_found():
    r = _client(SBStub(_db())).patch(URL, json={"phase_id": P1, "section_id": MISSING})
    assert r.status_code == 422 and _code(r) == "section_not_found", r.text


def test_section_wrong_phase():
    r = _client(SBStub(_db())).patch(URL, json={"phase_id": P1, "section_id": S2})
    assert r.status_code == 422 and _code(r) == "section_wrong_phase", r.text


def test_phase_required_when_row_has_no_phase():
    r = _client(SBStub(_db())).patch(URL, json={"section_id": S1})
    assert r.status_code == 422 and _code(r) == "phase_required", r.text


def test_phase_required_when_section_is_on_another_phase():
    r = _client(SBStub(_db(exam_phase_id=P1))).patch(URL, json={"section_id": S2})
    assert r.status_code == 422 and _code(r) == "phase_required", r.text


def test_section_alone_allowed_on_rows_current_phase():
    sb = SBStub(_db(exam_phase_id=P1))
    r = _client(sb).patch(URL, json={"section_id": S1})
    assert r.status_code == 200, r.text
    assert sb.db["exam_topic_coverage"][0]["section_id"] == S1


def test_phase_move_without_section_refused_when_current_section_is_elsewhere():
    r = _client(SBStub(_db(exam_phase_id=P1, section_id=S1))).patch(URL, json={"phase_id": P2})
    assert r.status_code == 422 and _code(r) == "section_wrong_phase", r.text


def test_move_onto_taken_slot_is_409():
    db = _db()
    db["exam_topic_coverage"].append({
        "id": "cov-2", "exam_id": EXAM, "exam_cycle_id": None, "exam_phase_id": P1,
        "section_id": S1, "topic_id": "topic-1", "reviewer_status": "locked",
    })
    r = _client(SBStub(db)).patch(URL, json={"phase_id": P1, "section_id": S1})
    assert r.status_code == 409 and _code(r) == "placement_conflict", r.text


def test_same_placement_is_idempotent_without_audit():
    sb = SBStub(_db(exam_phase_id=P1, section_id=S1))
    r = _client(sb).patch(URL, json={"phase_id": P1, "section_id": S1})
    assert r.status_code == 200, r.text
    assert sb.db["admin_audit_logs"] == []


def test_unknown_field_still_422():
    r = _client(SBStub(_db())).patch(URL, json={"exam_phase_id": P1})
    assert r.status_code == 422, r.text
    r = _client(SBStub(_db())).patch(URL, json={"exam_cycle_id": CYCLE})
    assert r.status_code == 422, r.text


def test_placement_structure_read():
    db = _db()
    db["exams"] = [{"id": EXAM, "name": "E", "slug": "e"}]
    db["exam_cycles"] = [
        {"id": "c-old", "exam_id": EXAM, "status": "completed", "year": 2024},
        {"id": CYCLE, "exam_id": EXAM, "status": "active", "year": 2025},
    ]
    db["exam_phases"][1]["metadata"] = {"answer_mode": "mixed"}
    db["exam_phase_sections"][1]["metadata"] = {"answer_mode": "descriptive"}
    db["exam_phase_section_subjects"] = [
        {"section_id": S1, "subject_id": "subj-ga", "is_primary": True},
        {"section_id": S1, "subject_id": "subj-acts", "is_primary": False},
    ]
    db["subjects"] = [{"id": "subj-ga", "slug": "ga", "subject_group": None}]
    r = _client(SBStub(db)).get(f"/api/admin/exam-intelligence/exams/{EXAM}/placement-structure")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["current_cycle"]["id"] == CYCLE
    assert [p["id"] for p in body["phases"]] == [P1, P2]
    s1 = body["phases"][0]["sections"][0]
    assert s1["subject_ids"] == ["subj-ga", "subj-acts"] and s1["primary_subject_id"] == "subj-ga"
    assert s1["is_descriptive"] is False
    s2 = body["phases"][1]["sections"][0]
    assert s2["answer_mode"] == "descriptive" and s2["is_descriptive"] is True
    assert s2["subject_ids"] == ["subj-ga"]  # unmapped section falls back to its primary
