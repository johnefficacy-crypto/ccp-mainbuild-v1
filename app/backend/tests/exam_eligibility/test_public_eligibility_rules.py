"""GET /api/exam-intelligence/exams/{slug}/eligibility-rules (ELIG-1 L5).

Verified rows only (baseline + current verified cycle), provenance per row,
and never a coaching/aggregator URL.
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import exam_intelligence as ei_api
from app.core.auth import get_current_user
from app.exam_eligibility import evaluator
from app.exam_eligibility.public_rules import CURRENT_CYCLE_STATUSES, official_url
from tests.persona_questions._stub import SBStub

EXAM = "11111111-1111-1111-1111-111111111111"
CYC_NEW = "c0000000-0000-0000-0000-000000000002"
CYC_OLD = "c0000000-0000-0000-0000-000000000001"
CYC_DRAFT = "c0000000-0000-0000-0000-000000000003"
DOC = "d0000000-0000-0000-0000-000000000001"
S_IT = "50000000-0000-0000-0000-000000000001"
S_LAW = "50000000-0000-0000-0000-000000000002"


def _db():
    return {
        "exams": [{"id": EXAM, "slug": "sidbi-grade-a", "is_active": True}],
        "exam_streams": [
            {"id": S_IT, "exam_id": EXAM, "stream_key": "it", "name": "IT", "is_active": True, "metadata": {"unit": "post"}},
            {"id": S_LAW, "exam_id": EXAM, "stream_key": "legal", "name": "Legal", "is_active": True, "metadata": {"unit": "post"}},
            {"id": "50000000-0000-0000-0000-000000000009", "exam_id": EXAM, "stream_key": "draft", "name": "Draft", "is_active": False, "metadata": {}},
        ],
        "exam_eligibility_rules": [
            {"id": "b1", "exam_id": EXAM, "stream_id": None, "scope": "all", "rule_type": "nationality",
             "value_text": "indian", "is_knockout": True, "reviewer_status": "verified",
             "explainer": "Only Indian citizens may apply.", "clause_ref": "§3(a)", "worked_example": None,
             "source_url": "https://sidbi.in/files/notification.pdf", "source_document_id": DOC,
             "source_page_start": 3, "source_page_end": 3},
            {"id": "b2", "exam_id": EXAM, "stream_id": None, "scope": "all", "rule_type": "attempts_max",
             "value_num": 6, "reviewer_status": "pending"},
        ],
        "exam_cycles": [
            {"id": CYC_OLD, "exam_id": EXAM, "cycle_name": "2025", "year": 2025, "status": "active",
             "notification_date": "2025-01-10", "reviewer_status": "verified", "source_url": "https://sidbi.in/2025.pdf"},
            {"id": CYC_NEW, "exam_id": EXAM, "cycle_name": "2026", "year": 2026, "status": "open",
             "notification_date": "2026-02-10", "reviewer_status": "verified", "source_url": "https://www.sarkariresult.com/sidbi"},
            {"id": CYC_DRAFT, "exam_id": EXAM, "cycle_name": "2027", "year": 2027, "status": "expected",
             "notification_date": "2027-02-10", "reviewer_status": "pending"},
        ],
        "exam_cycle_stream_eligibility": [
            {"id": "r1", "exam_cycle_id": CYC_NEW, "stream_id": None, "scope": "all", "rule_type": "marks_policy",
             "value_json": {"basis": "aggregate_all_semesters", "rounding": "truncate", "university_formula_first": True},
             "reviewer_status": "verified", "source_url": "https://testbook.com/sidbi", "source_document_id": DOC,
             "source_page_start": 5, "source_page_end": 6, "explainer": "Aggregate of all semesters, truncated.",
             "clause_ref": "§4.2", "worked_example": "1234/2100 = 58.76%"},
            {"id": "r2", "exam_cycle_id": CYC_NEW, "stream_id": S_IT, "scope": "all", "rule_type": "dob_window",
             "value_json": {"born_on_or_after": "1995-03-01", "born_on_or_before": "2005-02-28",
                            "age_as_on": "2026-02-28"},
             "cutoff_date": "2026-02-28", "cutoff_date_basis": "notification", "reviewer_status": "verified"},
            {"id": "r3", "exam_cycle_id": CYC_NEW, "stream_id": None, "scope": "all", "rule_type": "qualification_as_on",
             "value_json": {"date": "2026-02-28"}, "reviewer_status": "rejected"},
            {"id": "r4", "exam_cycle_id": CYC_OLD, "stream_id": None, "scope": "all", "rule_type": "qualification_as_on",
             "value_json": {"date": "2025-02-28"}, "reviewer_status": "verified"},
            {"id": "r5", "exam_cycle_id": CYC_DRAFT, "stream_id": None, "scope": "all", "rule_type": "qualification_as_on",
             "value_json": {"date": "2027-02-28"}, "reviewer_status": "verified"},
        ],
        "document_assets": [{"id": DOC, "title": "SIDBI Grade A notification 2026"}],
    }


def _client(sb):
    app = FastAPI()
    app.include_router(ei_api.router, prefix="/api")
    ei_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    app.dependency_overrides[get_current_user] = lambda: {"id": "u1", "role": "user"}
    return TestClient(app)


def _get(db, slug="sidbi-grade-a"):
    r = _client(SBStub(db)).get(f"/api/exam-intelligence/exams/{slug}/eligibility-rules")
    assert r.status_code == 200
    return r.json()


def test_verified_baseline_and_current_cycle_only():
    body = _get(_db())
    assert [r["id"] for r in body["baseline"]] == ["b1"]
    assert body["cycle"]["id"] == CYC_NEW
    assert sorted(r["id"] for r in body["cycle_rules"]) == ["r1", "r2"]
    assert body["has_verified_rules"] is True
    assert body["verified_only"] is True


def test_rows_carry_provenance_and_explainers():
    body = _get(_db())
    b1 = body["baseline"][0]
    assert b1["explainer"] == "Only Indian citizens may apply."
    assert b1["clause_ref"] == "§3(a)"
    assert b1["source"] == {"document_id": DOC, "quote": None,
                            "document_title": "SIDBI Grade A notification 2026", "page_start": 3, "page_end": 3,
                            "url": "https://sidbi.in/files/notification.pdf"}
    r2 = next(r for r in body["cycle_rules"] if r["id"] == "r2")
    assert r2["cutoff_date"] == "2026-02-28"


def test_coaching_and_aggregator_urls_are_never_returned():
    body = _get(_db())
    r1 = next(r for r in body["cycle_rules"] if r["id"] == "r1")
    assert r1["source"]["url"] is None  # testbook rule URL; the cycle's own URL is an aggregator too
    assert body["cycle"]["source_url"] is None
    assert r1["source"]["document_title"] == "SIDBI Grade A notification 2026"
    blob = str(body)
    for bad in ("testbook", "sarkariresult"):
        assert bad not in blob


def test_marks_policy_and_post_unit_streams():
    body = _get(_db())
    assert body["marks_policy"]["rounding"] == "truncate"
    assert body["stream_unit"] == "post"
    assert [s["stream_key"] for s in body["streams"]] == ["it", "legal"]


def test_no_verified_rules_is_an_empty_honest_payload():
    db = _db()
    db["exam_eligibility_rules"] = [r for r in db["exam_eligibility_rules"] if r["reviewer_status"] != "verified"]
    db["exam_cycle_stream_eligibility"] = []
    body = _get(db)
    assert body["has_verified_rules"] is False
    assert body["baseline"] == [] and body["cycle_rules"] == [] and body["marks_policy"] is None


def test_unknown_or_retired_exam():
    assert _get(_db(), slug="nope")["exam_id"] is None
    db = _db()
    db["exams"][0]["is_active"] = False
    assert _get(db)["has_verified_rules"] is False


def test_cycle_statuses_match_the_evaluator():
    assert CURRENT_CYCLE_STATUSES == evaluator._CURRENT_CYCLE_STATUSES  # noqa: SLF001


@pytest.mark.parametrize("url,ok", [
    ("https://upsc.gov.in/a.pdf", True),
    ("https://opportunities.rbi.org.in/x.pdf", True),
    ("https://www.sidbi.in/x", True),
    ("https://sebi.gov.in/x", True),
    ("http://ssc.nic.in/x", True),
    ("https://sarkariresult.com/x", False),
    ("https://www.adda247.com/rbi", False),
    ("https://rbi.org.in.evil.com/x", False),
    ("javascript:alert(1)", False),
    ("ftp://upsc.gov.in/x", False),
    ("", False),
    (None, False),
])
def test_official_url(url, ok):
    assert (official_url(url) is not None) is ok
