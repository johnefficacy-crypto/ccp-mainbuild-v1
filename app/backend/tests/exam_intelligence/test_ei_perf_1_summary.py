"""EI-PERF-1: the exam summary's call budget, cache and Server-Timing header.

* On an exam with 10 000 verified questions, ~1 000 topics and locked coverage
  rows, the summary makes at most 15 database calls, none of them a read of
  questions or tags (the aggregates do that in Postgres).
* A second request within the TTL makes no database call; two exams never
  share an entry; an expired entry, an invalidation, or a failed section
  means a fresh read.
* The route sends ``Server-Timing`` with one entry per section plus
  ``cache;desc="miss"`` / ``"hit"``.
"""
from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import exam_intelligence as read_api
from app.core.auth import get_current_user
from app.exam_intelligence import status
from app.exam_intelligence.status import exam_intelligence_summary, invalidate_summary_cache
from tests.persona_questions._stub import SBStub

EXAM_A = "aaaaaaaa-0000-4000-8000-000000000001"
EXAM_B = "bbbbbbbb-0000-4000-8000-000000000002"

# What each aggregate returns for EXAM_A in these tests (shape as from Postgres).
_CANNED: dict[str, Any] = {
    "exam_intel_locked_coverage_count": 1000,
    "exam_intel_pyq_topic_counts": {"counts": {"t0": 10, "t1": 4}, "ambiguous": 0},
    "exam_intel_learner_paper_rows": [
        {"id": "p1", "year": 2024, "paper_date": "2024-05-26", "shift": None, "paper_code": "GS1",
         "source_url": "https://example.invalid/p1", "source_type": "official", "exam_phase_id": "ph1",
         "metadata": {}, "phase_name": "Prelims", "phase_slug": "prelims", "subject_name": "Polity"},
    ],
    "exam_intel_difficulty_cells": {
        "verified_question_count": 10_000,
        "cells": [{"subject_id": "s1", "subject_name": "Polity", "subject_slug": "polity",
                   "observed_difficulty": "easy", "n": 9000, "first_chunk": 0, "first_question_id": "q0"}],
    },
}


class _CountingStub(SBStub):
    """SBStub that records every table read and RPC, answering the summary
    aggregates with canned Postgres-shaped values (``None`` = the call failed)."""

    def __init__(self, db: dict, canned: dict[str, Any] | None = None) -> None:
        super().__init__(db)
        self.calls: list[tuple[str, str]] = []
        self.canned = dict(_CANNED if canned is None else canned)

    def table(self, name: str):
        self.calls.append(("table", name))
        return super().table(name)

    def rpc(self, name: str, params: dict | None = None):
        self.calls.append(("rpc", name))
        if name in self.canned:
            value = self.canned[name]
            if value is None:
                raise RuntimeError(f"{name} failed")

            class _Exec:
                data = value

            class _Call:
                @staticmethod
                def execute():
                    return _Exec

            return _Call
        return super().rpc(name, params)


def _big_db() -> dict[str, list[dict]]:
    """10 000 verified questions on 200 papers, 1 000 topics, 1 000 locked coverage rows."""
    subjects = [{"id": f"s{i}", "slug": f"s{i}", "name": f"S{i}", "is_active": True} for i in range(10)]
    topics = [{"id": f"t{i}", "slug": f"t{i}", "name": f"T{i}", "level": "topic",
               "is_active": True, "subject_id": f"s{i % 10}"} for i in range(1000)]
    papers = [{"id": f"p{i}", "exam_id": EXAM_A, "trust_status": "verified", "year": 2000 + i % 25,
               "metadata": {}} for i in range(200)]
    questions = [{"id": f"q{i}", "pyq_paper_id": f"p{i % 200}", "reviewer_status": "verified",
                  "observed_difficulty": "easy"} for i in range(10_000)]
    tags = [{"id": f"g{i}", "question_id": f"q{i}", "topic_id": f"t{i % 1000}", "tag_role": "primary",
             "reviewer_status": "verified"} for i in range(10_000)]
    coverage = [{"id": f"c{i}", "exam_id": EXAM_A, "topic_id": f"t{i}", "reviewer_status": "locked",
                 "exam_priority_score": 50} for i in range(1000)]
    return {
        "exams": [
            {"id": EXAM_A, "slug": "upsc-cse", "name": "UPSC CSE", "exam_type": "x", "is_active": True},
            {"id": EXAM_B, "slug": "rbi-grade-b", "name": "RBI Grade B", "exam_type": "x", "is_active": True},
        ],
        "subjects": subjects, "topics": topics, "pyq_papers": papers, "pyq_questions": questions,
        "pyq_question_topic_tags": tags, "exam_topic_coverage": coverage,
        "syllabus_topic_mentions": [{"id": f"m{i}", "exam_id": EXAM_A, "reviewer_status": "verified"}
                                    for i in range(1500)],
    }


def test_summary_on_10k_questions_makes_at_most_15_calls():
    sb = _CountingStub(_big_db())
    out = exam_intelligence_summary(sb, "upsc-cse")
    assert len(sb.calls) <= 15, sb.calls
    tables = {name for kind, name in sb.calls if kind == "table"}
    assert not tables & {"pyq_questions", "pyq_question_topic_tags", "topics", "exam_topic_coverage"}
    assert {name for kind, name in sb.calls if kind == "rpc"} == set(_CANNED)
    # The aggregates' answers reach the payload unchanged in meaning.
    assert out["available"] is True
    assert out["verified_syllabus_mentions"] == 1500  # exact count, not a capped len()
    assert out["difficulty_heatmap"]["verified_question_count"] == 10_000
    assert out["difficulty_heatmap"]["rows"][0]["counts"]["easy"] == 9000
    assert out["pyq_papers"][0]["phase_id"] == "ph1" and out["pyq_papers"][0]["subject_name"] == "Polity"
    assert "topics" not in out and "verified_pyq_counts" not in out


def test_second_call_within_ttl_makes_no_db_call():
    sb = _CountingStub(_big_db())
    first = exam_intelligence_summary(sb, "upsc-cse")
    sb.calls.clear()
    timings: dict = {}
    second = exam_intelligence_summary(sb, "upsc-cse", timings=timings)
    assert sb.calls == []
    assert second == first and timings["cache"] == "hit"
    # A caller mutating its copy cannot change what the next caller gets.
    second["pyq_papers"].clear()
    assert exam_intelligence_summary(sb, "upsc-cse")["pyq_papers"] == first["pyq_papers"]
    # The same exam asked for by id is the same entry.
    sb.calls.clear()
    assert exam_intelligence_summary(sb, EXAM_A) == first and sb.calls == []


def test_different_exams_do_not_share_an_entry():
    sb = _CountingStub(_big_db())
    a = exam_intelligence_summary(sb, "upsc-cse")
    sb.canned.update({
        "exam_intel_locked_coverage_count": 0,
        "exam_intel_pyq_topic_counts": {"counts": {}, "ambiguous": 0},
        "exam_intel_learner_paper_rows": [],
        "exam_intel_difficulty_cells": {"verified_question_count": 0, "cells": []},
    })
    sb.calls.clear()
    b = exam_intelligence_summary(sb, "rbi-grade-b")
    assert sb.calls, "exam B must be read, not served from exam A's entry"
    assert b["exam"]["slug"] == "rbi-grade-b" and a["exam"]["slug"] == "upsc-cse"
    assert b["pyq_papers"] == [] and a["pyq_papers"]
    sb.calls.clear()
    assert exam_intelligence_summary(sb, "upsc-cse") == a and sb.calls == []


def test_expiry_and_invalidation_force_a_fresh_read(monkeypatch):
    sb = _CountingStub(_big_db())
    clock = [1000.0]
    monkeypatch.setattr(status.time, "monotonic", lambda: clock[0])
    exam_intelligence_summary(sb, "upsc-cse")
    clock[0] += status.SUMMARY_TTL_S - 1
    sb.calls.clear()
    exam_intelligence_summary(sb, "upsc-cse")
    assert sb.calls == []
    clock[0] += 2
    exam_intelligence_summary(sb, "upsc-cse")
    assert sb.calls
    sb.calls.clear()
    invalidate_summary_cache("upsc-cse")
    exam_intelligence_summary(sb, "upsc-cse")
    assert sb.calls


def test_a_summary_with_a_failed_section_is_not_cached():
    canned = dict(_CANNED, exam_intel_difficulty_cells=None)
    sb = _CountingStub(_big_db(), canned)
    out = exam_intelligence_summary(sb, "upsc-cse")
    assert out["difficulty_heatmap"]["rows"] == []  # degraded, not an error
    sb.calls.clear()
    exam_intelligence_summary(sb, "upsc-cse")
    assert sb.calls, "a degraded summary must not be served for the next 5 minutes"


def test_unknown_exam_is_not_cached():
    # (The exam lookup keeps its own cache; the summary stores nothing.)
    sb = _CountingStub(_big_db())
    assert exam_intelligence_summary(sb, "no-such-exam")["exam"] is None
    assert "no-such-exam" not in status._exam_by_key and not status._summary_by_exam


def _client(sb) -> TestClient:
    app = FastAPI()
    app.include_router(read_api.router, prefix="/api")
    read_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    app.dependency_overrides[get_current_user] = lambda: {"id": "u1"}
    return TestClient(app)


def test_route_sends_server_timing_per_section_and_cache_state(caplog):
    client = _client(_CountingStub(_big_db()))
    with caplog.at_level("INFO", logger="career_copilot.exam_intelligence.status"):
        first = client.get("/api/exam-intelligence/exams/upsc-cse")
    header = first.headers["Server-Timing"]
    names = [part.split(";")[0] for part in header.split(", ")]
    assert names == ["resolve", "coverage", "pyq_counts", "syllabus", "competition",
                     "papers", "heatmap", "pattern", "total", "cache"]
    assert 'cache;desc="miss"' in header
    logged = [r.getMessage() for r in caplog.records if "exam_intelligence summary" in r.getMessage()]
    assert len(logged) == 1 and "cache=miss" in logged[0] and "heatmap=" in logged[0]

    second = client.get("/api/exam-intelligence/exams/upsc-cse")
    assert second.json() == first.json()
    assert second.headers["Server-Timing"].startswith("total;dur=")
    assert second.headers["Server-Timing"].endswith('cache;desc="hit"')


def test_route_payload_keeps_every_key_the_exam_page_reads():
    body = _client(_CountingStub(_big_db())).get("/api/exam-intelligence/exams/upsc-cse").json()
    # ExamIntelligenceTab.jsx / ExamDetail.jsx read exactly these.
    for key in ("available", "cutoff_series", "vacancy_series", "difficulty_heatmap", "pattern", "pyq_papers"):
        assert key in body
    assert set(body["difficulty_heatmap"]) == {"buckets", "rows", "verified_question_count"}
    assert set(body["vacancy_series"]) >= {"total", "by_category"}
    assert set(body["pyq_papers"][0]) == {"id", "year", "paper_date", "shift", "paper_code", "source_url",
                                          "source_type", "phase_id", "phase_name", "phase_slug", "subject_name"}
