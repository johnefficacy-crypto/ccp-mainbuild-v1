"""EI-REDESIGN-1 — the learner PYQ read model.

Covers the shared helpers in ``app.exam_intelligence.pyq_learner`` and the three
surfaces built on them: ``/pyq-summary``, ``/pyqs`` and the Competition
"Past papers" list (``verified_pyq_papers``).
"""
from __future__ import annotations

from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import exam_intelligence as ei_api
from app.core.auth import get_current_user
from app.exam_intelligence import pyq_learner
from app.exam_intelligence.pyq_papers import verified_pyq_papers
from tests.persona_questions._stub import SBStub

EXAM = "e1"
SLUG = "sebi-grade-a"


def _client(sb: SBStub) -> TestClient:
    app = FastAPI()
    app.include_router(ei_api.router, prefix="/api")
    ei_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    app.dependency_overrides[get_current_user] = lambda: {"id": "u-1", "role": "user", "permissions": []}
    return TestClient(app)


def _summary(db: dict[str, Any]) -> dict:
    r = _client(SBStub(db)).get(f"/api/exam-intelligence/exams/{SLUG}/pyq-summary")
    assert r.status_code == 200
    return r.json()


def _pyqs(db: dict[str, Any], query: str = "") -> dict:
    r = _client(SBStub(db)).get(f"/api/exam-intelligence/exams/{SLUG}/pyqs?page_size=100{query}")
    assert r.status_code == 200
    return r.json()


def _paper(pid: str, year: int | None, phase: str | None, **extra: Any) -> dict:
    return {
        "id": pid, "exam_id": EXAM, "year": year, "exam_phase_id": phase,
        "trust_status": "verified", "source_type": "memory_based", "paper_date": None,
        "metadata": {}, **extra,
    }


def _question(qid: str, paper: str, **extra: Any) -> dict:
    return {
        "id": qid, "pyq_paper_id": paper, "question_number": 1, "question_text": qid,
        "observed_difficulty": None, "reviewer_status": "verified", **extra,
    }


def _tag(qid: str, topic: str, role: str = "primary", status: str = "verified") -> dict:
    return {
        "id": f"tag-{qid}-{topic}-{role}", "question_id": qid, "topic_id": topic,
        "tag_role": role, "reviewer_status": status,
    }


def _cycles_db(years: tuple[int, ...] = (2020, 2021, 2022, 2023)) -> dict[str, Any]:
    """One exam, one paper per phase per cycle. ``exam_phases`` is per cycle and
    its slug is year-suffixed, exactly the live regulatory-exam shape."""
    phases, papers, questions, tags = [], [], [], []
    for year in years:
        for order, name in ((1, "Phase I"), (2, "Phase II")):
            ph = f"ph-{year}-{order}"
            phases.append({
                "id": ph, "exam_id": EXAM, "phase_order": order, "phase_name": name,
                "phase_slug": f"{SLUG}-phase-{order}-{year}", "stream_id": None,
            })
            pid = f"p-{year}-{order}"
            papers.append(_paper(pid, year, ph))
            qid = f"q-{year}-{order}"
            questions.append(_question(qid, pid))
            tags.append(_tag(qid, "t-micro-a" if order == 1 else "t-solo"))
    return {
        "exams": [{"id": EXAM, "slug": SLUG}],
        "exam_phases": phases,
        "exam_streams": [],
        "pyq_papers": papers,
        "pyq_questions": questions,
        "pyq_question_topic_tags": tags,
        "subjects": [
            {"id": "s-fin", "name": "Finance"},
            {"id": "s-eco", "name": "Economics"},
        ],
        "topics": [
            {"id": "t-parent", "name": "Financial Markets", "subject_id": "s-fin",
             "parent_topic_id": None, "level": "topic", "is_active": True},
            {"id": "t-micro-a", "name": "Primary Markets", "subject_id": "s-fin",
             "parent_topic_id": "t-parent", "level": "microtopic", "is_active": True},
            {"id": "t-micro-b", "name": "Secondary Markets", "subject_id": "s-fin",
             "parent_topic_id": "t-parent", "level": "microtopic", "is_active": True},
            {"id": "t-solo", "name": "Inflation", "subject_id": "s-eco",
             "parent_topic_id": None, "level": "topic", "is_active": True},
        ],
        "pyq_options": [],
    }


# ── L2: phase grouping ──────────────────────────────────────────────────────


def test_four_cycles_two_phases_give_two_phase_groups():
    body = _summary(_cycles_db())
    assert [(r["phase_name"], r["questions"]) for r in body["by_phase"]] == [
        ("Phase I", 4), ("Phase II", 4),
    ]
    # distinct, stable keys (no duplicate React keys, no per-cycle rows)
    assert len({r["phase_key"] for r in body["by_phase"]}) == 2


def test_single_stream_adds_no_suffix():
    db = _cycles_db()
    db["exam_streams"] = [{"id": "st-gen", "name": "General (provisional)", "stream_key": "general"}]
    for ph in db["exam_phases"]:
        if ph["phase_order"] == 2:
            ph["stream_id"] = "st-gen"
    names = [r["phase_name"] for r in _summary(db)["by_phase"]]
    assert names == ["Phase I", "Phase II"]


def test_two_streams_add_the_stream_name():
    db = _cycles_db()
    db["exam_streams"] = [
        {"id": "st-gen", "name": "General", "stream_key": "general"},
        {"id": "st-legal", "name": "Legal", "stream_key": "legal"},
    ]
    for ph in db["exam_phases"]:
        if ph["phase_order"] == 2:
            ph["stream_id"] = "st-legal" if ph["id"] == "ph-2023-2" else "st-gen"
    by_phase = _summary(db)["by_phase"]
    assert [(r["phase_name"], r["questions"]) for r in by_phase] == [
        ("Phase I", 4),
        ("Phase II — General", 3),
        ("Phase II — Legal", 1),
    ]


def test_paper_without_a_phase_gets_no_phase_bar():
    db = _cycles_db()
    db["pyq_papers"].append(_paper("p-nophase", 2023, None))
    db["pyq_questions"].append(_question("q-nophase", "p-nophase"))
    body = _summary(db)
    assert body["totals"]["questions"] == 9
    assert sum(r["questions"] for r in body["by_phase"]) == 8
    assert all(r["phase_name"] for r in body["by_phase"])


# ── L1: learner paper set ───────────────────────────────────────────────────


def test_paper_with_no_verified_question_is_absent_everywhere():
    db = _cycles_db()
    # Verified paper, but its only question is still pending (a descriptive
    # paper awaiting correction): not part of any learner count or list.
    db["pyq_papers"].append(_paper("p-empty", 2019, "ph-2020-2"))
    db["pyq_questions"].append(_question("q-pending", "p-empty", reviewer_status="pending"))

    body = _summary(db)
    assert body["totals"] == {"papers": 8, "questions": 8}
    assert 2019 not in body["years_available"]
    assert all(r["year"] != 2019 for r in body["by_year"])

    assert _pyqs(db)["total"] == 8
    assert _pyqs(db, "&year=2019")["total"] == 0

    past = verified_pyq_papers(SBStub(db), EXAM)
    assert len(past) == 8 and "p-empty" not in {p["id"] for p in past}


def test_years_available_excludes_null_year():
    db = _cycles_db()
    db["pyq_papers"].append(_paper("p-noyear", None, "ph-2020-1"))
    db["pyq_questions"].append(_question("q-noyear", "p-noyear"))
    body = _summary(db)
    assert body["years_available"] == [2020, 2021, 2022, 2023]
    assert [r["year"] for r in body["by_year"]] == [2023, 2022, 2021, 2020]
    assert body["totals"]["questions"] == 9  # still counted in the total


# ── L3 / L4: subject and topic roll-up ──────────────────────────────────────


def test_multi_primary_question_is_excluded_from_subject_and_topic_counts():
    db = _cycles_db()
    # q-2020-1 gains a second verified primary tag on a DIFFERENT topic.
    db["pyq_question_topic_tags"].append(_tag("q-2020-1", "t-solo"))
    body = _summary(db)
    by_subject = {r["subject_name"]: r["questions"] for r in body["by_subject"]}
    assert by_subject == {"Finance": 3, "Economics": 4}
    by_topic = {r["topic_id"]: r["questions"] for r in body["by_topic"]}
    assert by_topic == {"t-parent": 3, "t-solo": 4}
    assert body["totals"]["questions"] == 8


def test_microtopic_rolls_up_and_a_parentless_topic_stands_alone():
    db = _cycles_db()
    # one Phase I question moves to the second microtopic, in 2023 only
    for t in db["pyq_question_topic_tags"]:
        if t["question_id"] == "q-2023-1":
            t["topic_id"] = "t-micro-b"
    body = _summary(db)
    rows = {r["topic_id"]: r for r in body["by_topic"]}

    parent = rows["t-parent"]
    assert parent["topic_name"] == "Financial Markets"
    assert parent["subject_id"] == "s-fin"
    assert parent["questions"] == 4
    assert parent["share_of_subject_pct"] == 100.0
    assert parent["years"] == [2020, 2021, 2022, 2023]
    assert parent["practice_mode"] == "topic_rollup"
    assert [(m["topic_id"], m["questions"], m["years"]) for m in parent["microtopics"]] == [
        ("t-micro-a", 3, [2020, 2021, 2022]),
        ("t-micro-b", 1, [2023]),
    ]
    assert all(m["practice_mode"] == "topic" for m in parent["microtopics"])

    solo = rows["t-solo"]
    assert solo["microtopics"] == []
    assert solo["practice_mode"] == "topic"
    assert solo["questions"] == 4
    # microtopics never appear as top-level rows
    assert set(rows) == {"t-parent", "t-solo"}


def test_by_topic_sorted_by_questions_then_name_and_share_has_one_decimal():
    db = _cycles_db()
    db["topics"].append({"id": "t-solo-2", "name": "Banking", "subject_id": "s-eco",
                         "parent_topic_id": None, "level": "topic", "is_active": True})
    for t in db["pyq_question_topic_tags"]:
        if t["question_id"] == "q-2020-2":
            t["topic_id"] = "t-solo-2"
    body = _summary(db)
    assert [r["topic_id"] for r in body["by_topic"]] == ["t-parent", "t-solo", "t-solo-2"]
    shares = {r["topic_id"]: r["share_of_subject_pct"] for r in body["by_topic"]}
    assert shares["t-solo"] == 75.0 and shares["t-solo-2"] == 25.0
    db["pyq_questions"].append(_question("q-extra", "p-2021-2"))
    db["pyq_question_topic_tags"].append(_tag("q-extra", "t-solo"))
    db["pyq_questions"].append(_question("q-extra-2", "p-2021-2"))
    db["pyq_question_topic_tags"].append(_tag("q-extra-2", "t-solo"))
    shares = {r["topic_id"]: r["share_of_subject_pct"] for r in _summary(db)["by_topic"]}
    assert shares["t-solo-2"] == 16.7  # 1 of 6


def test_subject_rows_sorted_by_question_count():
    db = _cycles_db()
    db["pyq_questions"].append(_question("q-more", "p-2023-2"))
    db["pyq_question_topic_tags"].append(_tag("q-more", "t-solo"))
    body = _summary(db)
    assert [(r["subject_name"], r["questions"]) for r in body["by_subject"]] == [
        ("Economics", 5), ("Finance", 4),
    ]


def test_single_primary_topics_ignores_other_roles_and_unverified_tags():
    tags = [
        _tag("q1", "t1"), _tag("q1", "t2", role="secondary"),
        _tag("q2", "t1"), _tag("q2", "t2", status="pending"),
        _tag("q3", "t1"), _tag("q3", "t1"),            # same topic twice: still one topic
        _tag("q4", "t1"), _tag("q4", "t2"),            # ambiguous: excluded
    ]
    assert pyq_learner.single_primary_topics(tags) == {"q1": "t1", "q2": "t1", "q3": "t1"}


# ── L6: recall basis ────────────────────────────────────────────────────────


def test_recall_basis_values():
    assert _summary(_cycles_db())["recall_basis"] == "memory_based"

    official = _cycles_db()
    for p in official["pyq_papers"]:
        p["source_type"] = "official"
    assert _summary(official)["recall_basis"] == "official"

    mixed = _cycles_db()
    mixed["pyq_papers"][0]["source_type"] = "official"
    assert _summary(mixed)["recall_basis"] == "mixed"

    assert pyq_learner.recall_basis([]) is None
    assert pyq_learner.recall_basis([{"source_type": "coaching"}]) == "mixed"
    assert pyq_learner.recall_basis([{"source_type": None}]) == "mixed"


# ── /pyqs ───────────────────────────────────────────────────────────────────


def test_pyqs_subject_filter_is_primary_only():
    db = _cycles_db()
    # A Phase II (Economics) question also carries a SECONDARY Finance tag. The
    # summary counts it under Economics only, so the Finance filter must too.
    db["pyq_question_topic_tags"].append(_tag("q-2020-2", "t-micro-a", role="secondary"))
    finance = _pyqs(db, "&subject_id=s-fin")
    assert finance["total"] == 4
    assert "q-2020-2" not in {it["id"] for it in finance["items"]}
    by_subject = {r["subject_id"]: r["questions"] for r in _summary(db)["by_subject"]}
    assert finance["total"] == by_subject["s-fin"]
    assert _pyqs(db, "&subject_id=s-eco")["total"] == by_subject["s-eco"]


def test_pyqs_unknown_difficulty_matches_null():
    db = _cycles_db()
    db["pyq_questions"][0]["observed_difficulty"] = "easy"
    assert _pyqs(db, "&difficulty=unknown")["total"] == 7
    assert _pyqs(db, "&difficulty=easy")["total"] == 1


def test_pyqs_topic_pairs_stay_aligned_when_a_topic_fails_to_resolve():
    db = _cycles_db()
    # q-2020-1: first tag points at a topic row that no longer resolves.
    db["pyq_question_topic_tags"].insert(0, _tag("q-2020-1", "t-gone", role="secondary"))
    items = {it["id"]: it for it in _pyqs(db)["items"]}
    assert items["q-2020-1"]["topics"] == [{"id": "t-micro-a", "name": "Primary Markets"}]
    assert items["q-2020-1"]["subject_name"] == "Finance"


def test_pyqs_items_carry_no_source_type_and_use_group_phase_labels():
    db = _cycles_db()
    body = _pyqs(db)
    assert all("source_type" not in it for it in body["items"])
    assert {it["phase_name"] for it in body["items"]} == {"Phase I", "Phase II"}
    key = _summary(db)["by_phase"][1]["phase_key"]
    phase_two = _pyqs(db, f"&phase_key={key}")
    assert phase_two["total"] == 4
    assert {it["phase_name"] for it in phase_two["items"]} == {"Phase II"}


def test_pyqs_parent_topic_filter_includes_its_microtopics():
    db = _cycles_db()
    assert _pyqs(db, "&topic_id=t-parent")["total"] == 4
    assert _pyqs(db, "&topic_id=t-micro-a")["total"] == 4
    assert _pyqs(db, "&topic_id=t-micro-b")["total"] == 0


def test_pyqs_excludes_thematic_and_retired_papers():
    db = _cycles_db()
    db["pyq_papers"].append(_paper("p-thematic", 2023, "ph-2023-1", metadata={"corpus_half": "thematic"}))
    db["pyq_questions"].append(_question("q-thematic", "p-thematic"))
    db["pyq_papers"].append(_paper("p-retired", 2023, "ph-2023-1", metadata={"retired": True}))
    db["pyq_questions"].append(_question("q-retired", "p-retired"))
    assert _pyqs(db)["total"] == 8


# ── Competition "Past papers" ───────────────────────────────────────────────


def test_past_papers_carry_the_dominant_subject_name():
    db = _cycles_db()
    past = {p["id"]: p for p in verified_pyq_papers(SBStub(db), EXAM)}
    assert past["p-2023-1"]["subject_name"] == "Finance"
    assert past["p-2023-2"]["subject_name"] == "Economics"
    assert past["p-2023-1"]["phase_name"] == "Phase I"
    assert past["p-2023-1"]["paper_date"] is None


# ── fail-closed reads ───────────────────────────────────────────────────────


class _TruncatingSB(SBStub):
    """Reports the true exact count but returns one row short on ``table`` —
    a read the server silently truncated."""

    def __init__(self, db: dict[str, Any], table: str):
        super().__init__(db)
        self._short_table = table

    def table(self, name: str):
        query = super().table(name)
        if name == self._short_table:
            real_execute = query.execute

            def execute():
                res = real_execute()
                res.data = list(res.data)[:-1]
                return res

            query.execute = execute  # type: ignore[method-assign]
        return query


@pytest.mark.parametrize("table", ["pyq_papers", "pyq_questions"])
def test_incomplete_walk_raises_from_load_learner_paper_set(table):
    sb = _TruncatingSB(_cycles_db(), table)
    with pytest.raises(pyq_learner.IncompleteReadError):
        pyq_learner.load_learner_paper_set(sb, EXAM)


def test_incomplete_read_fails_closed_on_every_surface():
    db = _cycles_db()
    summary = _client(_TruncatingSB(db, "pyq_questions")).get(
        f"/api/exam-intelligence/exams/{SLUG}/pyq-summary"
    ).json()
    assert summary["totals"] == {"papers": 0, "questions": 0}
    assert summary["by_topic"] == [] and "error" in summary
    assert verified_pyq_papers(_TruncatingSB(db, "pyq_questions"), EXAM) == []
