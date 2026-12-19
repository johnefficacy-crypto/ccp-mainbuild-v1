"""Tests for the learner PYQ summary endpoint + /pyqs phase/subject enrichment
(PR #942 P1 — items 8 & 9)."""
from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import exam_intelligence as ei_api
from app.core.auth import get_current_user
from app.exam_intelligence import pyq_papers
from app.study_os.pyq_practice import clear_practiceable_cache
from tests.exam_intelligence._capping_stub import CappingSB
from tests.persona_questions._stub import SBStub


def _large_pyq_db(n: int) -> dict[str, Any]:
    """One verified paper carrying ``n`` verified questions, each primary-tagged
    to one subject. Zero-padded ids give a stable ``.order('id')`` window."""
    return {
        "exams": [{"id": "e1", "slug": "upsc-cse"}],
        "pyq_papers": [{"id": "p1", "exam_id": "e1", "year": 2024, "exam_phase_id": None, "trust_status": "verified"}],
        "subjects": [{"id": "s1", "name": "General Studies", "is_active": True}],
        "topics": [{"id": "t1", "subject_id": "s1", "is_active": True}],
        "pyq_questions": [
            {"id": f"q{i:06d}", "pyq_paper_id": "p1", "observed_difficulty": "medium", "reviewer_status": "verified"}
            for i in range(n)
        ],
        "pyq_question_topic_tags": [
            {"question_id": f"q{i:06d}", "topic_id": "t1", "tag_role": "primary", "reviewer_status": "verified"}
            for i in range(n)
        ],
    }


def _build_app(sb: SBStub):
    app = FastAPI()
    app.include_router(ei_api.router, prefix="/api")
    ei_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    app.dependency_overrides[get_current_user] = lambda: {"id": "u-1", "role": "user", "permissions": []}
    return app


def _seed() -> dict[str, Any]:
    return {
        "exams": [{"id": "e1", "slug": "upsc-cse"}],
        "exam_phases": [{"id": "ph1", "phase_slug": "prelims", "phase_name": "Prelims"}],
        "subjects": [{"id": "s1", "name": "General Studies"}],
        "topics": [{"id": "t1", "subject_id": "s1", "name": "Polity"}],
        "pyq_papers": [
            {"id": "p1", "exam_id": "e1", "year": 2024, "exam_phase_id": "ph1", "trust_status": "verified"},
            {"id": "p2", "exam_id": "e1", "year": 2023, "exam_phase_id": "ph1", "trust_status": "verified"},
            # unverified paper — must be excluded
            {"id": "p3", "exam_id": "e1", "year": 2022, "exam_phase_id": "ph1", "trust_status": "pending"},
        ],
        "pyq_questions": [
            {"id": "q1", "pyq_paper_id": "p1", "question_number": 1, "question_text": "Q1", "observed_difficulty": "medium", "reviewer_status": "verified"},
            {"id": "q2", "pyq_paper_id": "p1", "question_number": 2, "question_text": "Q2", "observed_difficulty": "hard", "reviewer_status": "verified"},
            {"id": "q3", "pyq_paper_id": "p2", "question_number": 1, "question_text": "Q3", "observed_difficulty": "medium", "reviewer_status": "verified"},
            # unverified / paper-excluded questions
            {"id": "q4", "pyq_paper_id": "p2", "question_number": 2, "question_text": "Q4", "observed_difficulty": "easy", "reviewer_status": "pending"},
            {"id": "q5", "pyq_paper_id": "p3", "question_number": 1, "question_text": "Q5", "observed_difficulty": "easy", "reviewer_status": "verified"},
        ],
        "pyq_question_topic_tags": [
            {"question_id": "q1", "topic_id": "t1", "tag_role": "primary", "reviewer_status": "verified"},
            {"question_id": "q2", "topic_id": "t1", "tag_role": "primary", "reviewer_status": "verified"},
            {"question_id": "q3", "topic_id": "t1", "tag_role": "primary", "reviewer_status": "verified"},
        ],
        "pyq_options": [
            {"id": "o1", "question_id": "q1", "option_label": "A", "option_text": "one", "is_correct": True},
        ],
        # Projected bank rows; practice-ready requires an ACTIVE projection AND a
        # snapshot-ready row (options + correct_option_id).
        "mock_question_bank": [
            {"id": "b1", "exam_id": "e1", "pyq_paper_id": "p1", "pyq_question_id": "q1", "reviewer_status": "verified", "valid_until": None, "question_text": "Q1", "question_type": "mcq", "correct_option_id": "mo1a"},
            {"id": "b2", "exam_id": "e1", "pyq_paper_id": "p1", "pyq_question_id": "q2", "reviewer_status": "verified", "valid_until": None, "question_text": "Q2", "question_type": "mcq", "correct_option_id": "mo2a"},
            {"id": "b3", "exam_id": "e1", "pyq_paper_id": "p2", "pyq_question_id": "q3", "reviewer_status": "verified", "valid_until": None, "question_text": "Q3", "question_type": "mcq", "correct_option_id": "mo3a"},
        ],
        "mock_question_options": [
            {"id": "mo1a", "question_id": "b1", "option_index": 0, "option_text": "one", "is_correct": True},
            {"id": "mo1b", "question_id": "b1", "option_index": 1, "option_text": "two", "is_correct": False},
            {"id": "mo2a", "question_id": "b2", "option_index": 0, "option_text": "one", "is_correct": True},
            {"id": "mo2b", "question_id": "b2", "option_index": 1, "option_text": "two", "is_correct": False},
            {"id": "mo3a", "question_id": "b3", "option_index": 0, "option_text": "one", "is_correct": True},
            {"id": "mo3b", "question_id": "b3", "option_index": 1, "option_text": "two", "is_correct": False},
        ],
        "pyq_mock_question_projections": [
            {"mock_question_id": "b1", "sync_status": "active"},
            {"mock_question_id": "b2", "sync_status": "active"},
            # b3 projection is NOT active → p2 has 0 practice-ready
            {"mock_question_id": "b3", "sync_status": "inactive"},
        ],
    }


def _summary(sb: SBStub) -> dict:
    client = TestClient(_build_app(sb))
    r = client.get("/api/exam-intelligence/exams/upsc-cse/pyq-summary")
    assert r.status_code == 200
    return r.json()


def test_pyq_summary_verified_only():
    body = _summary(SBStub(_seed()))
    # p3 (pending paper) and q4 (pending question) / q5 (on pending paper) excluded.
    assert body["totals"] == {"papers": 2, "questions": 3}
    assert body["years_available"] == [2023, 2024]


def test_pyq_summary_counts_by_year_phase_subject():
    body = _summary(SBStub(_seed()))
    by_year = {row["year"]: row for row in body["by_year"]}
    assert by_year[2024]["questions"] == 2 and by_year[2024]["papers"] == 1
    assert by_year[2023]["questions"] == 1 and by_year[2023]["papers"] == 1

    assert [(r["phase_name"], r["questions"]) for r in body["by_phase"]] == [("Prelims", 3)]
    assert body["by_phase"][0]["phase_key"]

    assert body["by_subject"] == [
        {"subject_id": "s1", "subject_name": "General Studies", "questions": 3}
    ]


def test_pyq_summary_carries_no_internal_state():
    """EI-REDESIGN-1 L5: projection/practice-ready counts, per-paper cards and
    the difficulty split are gone from the learner payload."""
    body = _summary(SBStub(_seed()))
    assert set(body) == {
        "exam_id", "verified_only", "totals", "years_available", "recall_basis",
        "by_year", "by_phase", "by_subject", "by_topic",
    }
    assert set(body["totals"]) == {"papers", "questions"}


def test_by_subject_has_no_bucket_for_questions_without_a_primary_tag():
    """A verified question with no primary tag is counted in the total but gets
    no subject row — there is no 'Untagged' bucket on the learner surface."""
    seed = _seed()
    seed["pyq_question_topic_tags"] = [t for t in seed["pyq_question_topic_tags"] if t["question_id"] != "q3"]
    body = _summary(SBStub(seed))
    assert body["totals"]["questions"] == 3
    assert [(r["subject_name"], r["questions"]) for r in body["by_subject"]] == [("General Studies", 2)]
    assert all(r["subject_id"] for r in body["by_subject"])


def test_by_topic_practice_enabled_follows_the_active_projection():
    """`practice_enabled` mirrors what topic-mode launch would assemble: b1/b2
    are actively projected on topic t1, so its row can launch."""
    seed = _seed()
    for row in seed["mock_question_bank"]:
        row["topic_id"] = "t1"
    body = _summary(SBStub(seed))
    (row,) = body["by_topic"]
    assert row["topic_id"] == "t1" and row["questions"] == 3
    assert row["practice_mode"] == "topic"
    assert row["practice_enabled"] is True

    # No active projection at all -> nothing to launch -> no Practice button.
    # PERF-SUBJ-1: readiness is cached 300 s per (exam, topics, limit); this
    # changes the data under the same key, so drop the cached answer first.
    seed["pyq_mock_question_projections"] = []
    clear_practiceable_cache()
    (row,) = _summary(SBStub(seed))["by_topic"]
    assert row["practice_enabled"] is False


def test_pyq_summary_totals_survive_server_row_cap(monkeypatch):
    """The exam's true verified-question total exceeds one server page. A single
    unordered ``.limit()`` read truncates to the cap (~1000); deterministic
    ``.order('id').range()`` pagination reports the exact total."""
    cap = ei_api._PAGE
    n = cap + 300  # > one page → forces a second range() page
    sb = CappingSB(_large_pyq_db(n), server_cap=cap)
    monkeypatch.setattr(ei_api, "get_supabase_admin", lambda: sb)

    body = ei_api.get_exam_pyq_summary("upsc-cse", _user={"id": "u"})
    assert body["totals"]["questions"] == n  # not truncated to `cap`
    assert body["totals"]["papers"] == 1
    # every question is primary-tagged here, so by_subject sums to the total.
    assert sum(row["questions"] for row in body["by_subject"]) == n


def test_all_three_sources_agree_on_verified_count(monkeypatch):
    """The bug was three endpoints reporting three different verified counts for
    one exam. On a corpus larger than one server page, the heatmap count and the
    summary total must now be identical, and the heatmap breakdown must be
    non-empty and sum to that same number."""
    cap = ei_api._PAGE
    assert cap == pyq_papers._PAGE  # both modules page at the same size
    n = cap + 300
    db = _large_pyq_db(n)

    heatmap = pyq_papers.difficulty_heatmap(CappingSB(db, server_cap=cap), "e1")

    sb = CappingSB(db, server_cap=cap)
    monkeypatch.setattr(ei_api, "get_supabase_admin", lambda: sb)
    summary = ei_api.get_exam_pyq_summary("upsc-cse", _user={"id": "u"})

    assert heatmap["verified_question_count"] == n
    assert summary["totals"]["questions"] == n
    assert heatmap["verified_question_count"] == summary["totals"]["questions"]
    assert heatmap["rows"], "breakdown non-empty whenever the count is > 0"
    assert sum(r["total"] for r in heatmap["rows"]) == n


def test_pyq_list_includes_phase_and_subject_metadata():
    client = TestClient(_build_app(SBStub(_seed())))
    r = client.get("/api/exam-intelligence/exams/upsc-cse/pyqs?page=1&page_size=20")
    assert r.status_code == 200
    items = {it["id"]: it for it in r.json()["items"]}
    q1 = items["q1"]
    assert q1["phase_slug"] == "prelims"
    assert q1["phase_name"] == "Prelims"
    assert q1["subject_name"] == "General Studies"
    assert q1["topics"] == [{"id": "t1", "name": "Polity"}]
    assert "topic_names" not in q1 and "topic_tags" not in q1
    assert "source_type" not in q1


# ── learner paper set: structural exclusions ───────────────────────────────

def test_thematic_and_retired_papers_are_not_counted():
    """A thematic collection is not a paper and a retired row is superseded
    lineage; neither is counted, charted or listed."""
    seed = _seed()
    seed["pyq_papers"] = [
        {"id": "p1", "exam_id": "e1", "year": 2024, "exam_phase_id": "ph1",
         "trust_status": "verified", "metadata": {}},
        {"id": "pd", "exam_id": "e1", "year": 2019, "exam_phase_id": "ph1",
         "trust_status": "verified", "metadata": {"paper_kind": "optional"}},
        {"id": "pt", "exam_id": "e1", "year": 2018, "exam_phase_id": "ph1",
         "trust_status": "verified", "metadata": {"corpus_half": "thematic"}},
        {"id": "pr", "exam_id": "e1", "year": 2017, "exam_phase_id": "ph1",
         "trust_status": "verified", "metadata": {"retired": True}},
    ]
    seed["pyq_questions"] = [
        {"id": "q1", "pyq_paper_id": "p1", "question_number": 1, "question_text": "Q1",
         "observed_difficulty": "medium", "reviewer_status": "verified"},
        {"id": "qd", "pyq_paper_id": "pd", "question_number": 101, "question_text": "Essay",
         "observed_difficulty": "hard", "reviewer_status": "verified"},
        {"id": "qt", "pyq_paper_id": "pt", "question_number": None, "question_text": "Thematic",
         "observed_difficulty": "hard", "reviewer_status": "verified"},
        {"id": "qr", "pyq_paper_id": "pr", "question_number": 1, "question_text": "Retired",
         "observed_difficulty": "easy", "reviewer_status": "verified"},
    ]
    body = _summary(SBStub(seed))
    assert body["totals"] == {"papers": 2, "questions": 2}  # p1 + pd
    assert body["years_available"] == [2019, 2024]
