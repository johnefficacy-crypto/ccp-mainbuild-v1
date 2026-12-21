"""DESC-RBI-1 — essay containers are not served; split options carry their instruction.

RBI Grade B Phase II English has, per year, a Q1 essay container ("write an
essay ... on any one of the following topics", then the list) and Q301-Q304,
the same options split out as their own rows. `metadata.serve = false` on the
container keeps the row (and its review status) but takes it off every list.
"""
from __future__ import annotations

from typing import Any

import pytest

from tests.persona_questions._stub import SBStub

from app.study_os import descriptive as d

EXAM = "exam-rbi-grade-b"
USER = "user-a"
PAPER = "paper-eng-2024"

CONTAINER_TEXT = (
    "Write an essay of about 600-620 words on any one of the following topics: "
    "(a) Green finance (b) Digital public infrastructure (c) Gig economy (d) Ageing India"
)
INSTRUCTION = "Write an essay of about 600-620 words on this topic."


@pytest.fixture(autouse=True)
def _fresh_cache():
    d.reset_caches()
    yield
    d.reset_caches()


def _q(qid: str, number: int, text: str, **meta: Any) -> dict[str, Any]:
    return {
        "id": qid,
        "pyq_paper_id": PAPER,
        "question_number": number,
        "question_text": text,
        "question_type": "descriptive",
        "reviewer_status": "verified",
        "metadata": meta,
    }


def _seed(**container_meta: Any) -> dict[str, Any]:
    return {
        "pyq_papers": [{
            "id": PAPER, "exam_id": EXAM, "year": 2024,
            "paper_code": "RBI-GB-2024-P2-ENG", "trust_status": "pending",
            "metadata": {},
        }],
        "pyq_questions": [
            _q("q1", 1, CONTAINER_TEXT, word_limit=620, **container_meta),
            _q("q2", 2, "Write a précis of the following passage in 180-200 words. ...",
               word_limit=200),
            _q("q301", 301, "Green finance", word_limit=620, instruction=INSTRUCTION),
            _q("q302", 302, "Digital public infrastructure", word_limit=620,
               instruction=INSTRUCTION),
        ],
        "pyq_question_topic_tags": [],
        "topics": [],
        "descriptive_attempts": [],
    }


def _ids(out: dict[str, Any]) -> set[str]:
    return {i["id"] for i in out["items"]}


def _catalog_count(out: dict[str, Any]) -> int:
    return out["total_questions"]


# ── D1: the container is not served ──────────────────────────────────────


def test_a_container_with_serve_false_is_not_in_the_question_list():
    sb = SBStub(_seed(serve=False, container_of=["q301", "q302"]))
    out = d.list_questions(sb, USER, exam_id=EXAM, paper_id=PAPER)

    assert _ids(out) == {"q2", "q301", "q302"}


def test_a_container_with_serve_false_is_not_counted_in_the_catalogue():
    sb = SBStub(_seed(serve=False))
    assert _catalog_count(d.get_catalog(sb, EXAM)) == 3


def test_without_the_flag_the_container_is_still_served():
    # Absent `serve` is the common case across 12k rows and means "serve".
    sb = SBStub(_seed())
    assert "q1" in _ids(d.list_questions(sb, USER, exam_id=EXAM, paper_id=PAPER))
    assert _catalog_count(d.get_catalog(SBStub(_seed()), EXAM)) == 4


@pytest.mark.parametrize("raw, unserved", [
    (False, True), ("false", True), ("FALSE", True), (0, True),
    (True, False), ("true", False), (None, False), ("", False),
])
def test_only_an_explicit_false_unserves(raw, unserved):
    meta = {} if raw is None else {"serve": raw}
    assert d.is_unserved({"metadata": meta}) is unserved


def test_the_container_row_itself_is_untouched():
    # Excluded from lists, not rewritten: review status stays the reviewer's.
    seed = _seed(serve=False)
    d.list_questions(SBStub(seed), USER, exam_id=EXAM, paper_id=PAPER)
    q1 = next(q for q in seed["pyq_questions"] if q["id"] == "q1")
    assert q1["reviewer_status"] == "verified"
    assert q1["metadata"]["serve"] is False


# ── D2: a split option carries its container's instruction ───────────────


def test_an_option_carries_its_instruction_in_the_payload():
    out = d.list_questions(SBStub(_seed(serve=False)), USER, exam_id=EXAM, paper_id=PAPER)
    opt = next(i for i in out["items"] if i["id"] == "q301")

    assert opt["instruction"] == INSTRUCTION
    assert opt["text"] == "Green finance"
    assert opt["word_limit"] == 620


def test_a_question_without_an_instruction_has_none():
    out = d.list_questions(SBStub(_seed(serve=False)), USER, exam_id=EXAM, paper_id=PAPER)
    precis = next(i for i in out["items"] if i["id"] == "q2")
    assert precis["instruction"] is None


@pytest.mark.parametrize("raw", ["", "   ", 7, ["x"], {"a": 1}])
def test_a_blank_or_non_string_instruction_is_none(raw):
    assert d.question_payload({"id": "x", "metadata": {"instruction": raw}})["instruction"] is None
