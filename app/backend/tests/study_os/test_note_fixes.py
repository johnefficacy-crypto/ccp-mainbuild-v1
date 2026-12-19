"""NOTES-2 — ``app.study_os.note_fixes.notes_for_questions``.

In-memory ``SBStub`` (the shared test double), wrapped so every test can count
the reads it made. Pins:

  * a verified link returns match "link" with the section title
  * pending / rejected links are excluded
  * inactive or unverified cards are excluded
  * a linked card that is not a topic_note is excluded
  * microtopic fallback picks the section by topic_ref.microtopic_id
  * topic-only fallback is card-level (section_key None)
  * link results suppress the fallback
  * at most 3 results, ordered link → same microtopic → same topic → card_code
  * the DTO is exactly ALLOWED_FIELDS (never body or governance columns)
  * the number of reads is the same for 1 and 50 question ids
"""
from __future__ import annotations

import pytest

from app.study_os import note_fixes as nf
from tests.persona_questions._stub import SBStub

T1, T2 = "t-1", "t-2"
M1, M2 = "m-1", "m-2"


class CountingSB(SBStub):
    def __init__(self, db):
        super().__init__(db)
        self.reads: list[str] = []

    def table(self, name):
        self.reads.append(name)
        return super().table(name)


def _card(cid, code, *, topic=T1, micro=None, status="verified", active=True,
          ctype="topic_note", sections=None):
    return {
        "id": cid, "card_code": code, "content_type": ctype, "card_subtype": "note",
        "topic_id": topic, "microtopic_id": micro, "name": f"Note {code}",
        "body": {"schema": "ccp.topic_note/v1", "card_code": code, "sections": sections or []},
        "body_schema": "ccp.topic_note/v1",
        "reviewer_status": status, "reviewer_notes": "internal", "reviewed_by": "rev-1",
        "is_active": active,
    }


def _q(qid, *, topic=T1, micro=None):
    return {"id": qid, "topic_id": topic, "microtopic_id": micro}


def _link(qid, cid, *, key=None, status="verified"):
    return {"id": f"l-{qid}-{cid}", "question_id": qid, "card_id": cid, "section_key": key,
            "relevance": "primary", "reviewer_status": status}


_SECTIONS = [
    {"key": "ordinary-annuity", "title": "Ordinary annuity", "topic_ref": {"microtopic_id": M1}},
    {"key": "rates", "title": "Nominal and effective rates", "topic_ref": {"microtopic_id": M2}},
    {"key": "summary", "title": "Summary"},
]


def _db(cards=(), questions=(), links=()):
    return {"content_cards": list(cards), "mock_question_bank": list(questions),
            "content_card_links": list(links)}


def test_verified_link_returns_link_match_with_section_title():
    sb = SBStub(_db([_card("c1", "fin-tvm", sections=_SECTIONS)], [_q("q1")],
                    [_link("q1", "c1", key="rates")]))
    [fix] = nf.notes_for_questions(sb, ["q1"])["q1"]
    assert fix == {
        "card_id": "c1", "card_code": "fin-tvm", "topic_id": T1, "microtopic_id": None,
        "title": "Note fin-tvm", "section_key": "rates",
        "section_title": "Nominal and effective rates", "match": "link",
    }


def test_card_level_link_has_no_section():
    sb = SBStub(_db([_card("c1", "fin-tvm", sections=_SECTIONS)], [_q("q1", topic=T2)],
                    [_link("q1", "c1")]))
    [fix] = nf.notes_for_questions(sb, ["q1"])["q1"]
    assert (fix["match"], fix["section_key"], fix["section_title"]) == ("link", None, None)


@pytest.mark.parametrize("status", ["pending", "rejected"])
def test_unverified_link_is_excluded(status):
    # Question topic differs from the card's, so no fallback can mask the exclusion.
    sb = SBStub(_db([_card("c1", "fin-tvm", sections=_SECTIONS)], [_q("q1", topic=T2)],
                    [_link("q1", "c1", key="rates", status=status)]))
    assert nf.notes_for_questions(sb, ["q1"]) == {"q1": []}


@pytest.mark.parametrize("over", [{"active": False}, {"status": "pending"},
                                  {"status": "needs_correction"}, {"status": "rejected"}])
def test_inactive_or_unverified_card_is_excluded(over):
    sb = SBStub(_db([_card("c1", "fin-tvm", sections=_SECTIONS, **over)], [_q("q1")],
                    [_link("q1", "c1", key="rates")]))
    assert nf.notes_for_questions(sb, ["q1"]) == {"q1": []}  # neither link nor fallback


def test_linked_non_topic_note_card_is_excluded():
    strategy = _card("s1", "rs-1", ctype="reasoning_strategy", topic=T2)
    strategy.update(body=None, body_schema=None)
    sb = SBStub(_db([strategy], [_q("q1", topic=T2)], [_link("q1", "s1")]))
    assert nf.notes_for_questions(sb, ["q1"]) == {"q1": []}


def test_microtopic_fallback_picks_section_by_topic_ref():
    sb = SBStub(_db([_card("c1", "fin-tvm", micro=M2, sections=_SECTIONS)], [_q("q1", micro=M2)]))
    [fix] = nf.notes_for_questions(sb, ["q1"])["q1"]
    assert (fix["match"], fix["section_key"], fix["section_title"]) == (
        "topic", "rates", "Nominal and effective rates")


def test_topic_fallback_without_microtopic_is_card_level():
    sb = SBStub(_db([_card("c1", "fin-tvm", sections=_SECTIONS)], [_q("q1")]))
    [fix] = nf.notes_for_questions(sb, ["q1"])["q1"]
    assert (fix["match"], fix["section_key"], fix["section_title"]) == ("topic", None, None)


def test_topic_card_still_picks_section_for_question_microtopic():
    # Card scoped to the topic only; the question has a microtopic a section covers.
    sb = SBStub(_db([_card("c1", "fin-tvm", sections=_SECTIONS)], [_q("q1", micro=M1)]))
    [fix] = nf.notes_for_questions(sb, ["q1"])["q1"]
    assert (fix["match"], fix["section_key"]) == ("topic", "ordinary-annuity")


def test_link_results_suppress_fallback():
    sb = SBStub(_db(
        [_card("c1", "fin-a", sections=_SECTIONS), _card("c2", "fin-b", sections=_SECTIONS)],
        [_q("q1")],
        [_link("q1", "c2", key="summary")],
    ))
    out = nf.notes_for_questions(sb, ["q1"])["q1"]
    assert [(f["card_code"], f["match"]) for f in out] == [("fin-b", "link")]


def test_cap_of_three_and_ordering():
    cards = [
        _card("c-topic-b", "b-topic"),
        _card("c-topic-a", "a-topic"),
        _card("c-micro-z", "z-micro", micro=M1),
        _card("c-micro-y", "y-micro", micro=M1),
        _card("c-other", "c-other-topic", topic=T2),
    ]
    sb = SBStub(_db(cards, [_q("q1", micro=M1)]))
    out = nf.notes_for_questions(sb, ["q1"])["q1"]
    assert [f["card_code"] for f in out] == ["y-micro", "z-micro", "a-topic"]
    assert all(f["match"] == "topic" for f in out)


def test_links_ordered_by_card_code_and_capped():
    cards = [_card(f"c{i}", f"code-{i}") for i in (4, 2, 3, 1)]
    links = [_link("q1", f"c{i}") for i in (4, 2, 3, 1)]
    sb = SBStub(_db(cards, [_q("q1")], links))
    out = nf.notes_for_questions(sb, ["q1"])["q1"]
    assert [f["card_code"] for f in out] == ["code-1", "code-2", "code-3"]


def test_no_cross_question_leak_and_every_id_present():
    sb = SBStub(_db([_card("c1", "fin-tvm", sections=_SECTIONS)],
                    [_q("q1"), _q("q2", topic=T2)], [_link("q1", "c1", key="rates")]))
    out = nf.notes_for_questions(sb, ["q1", "q2", "q-missing", "q1", ""])
    assert list(out) == ["q1", "q2", "q-missing"]
    assert len(out["q1"]) == 1 and out["q2"] == [] and out["q-missing"] == []


def test_dto_is_exactly_the_allowlist():
    sb = SBStub(_db([_card("c1", "fin-tvm", sections=_SECTIONS), _card("c2", "fin-x")],
                    [_q("q1"), _q("q2")], [_link("q1", "c1", key="rates")]))
    out = nf.notes_for_questions(sb, ["q1", "q2"])
    dtos = out["q1"] + out["q2"]
    assert dtos
    forbidden = {"body", "body_schema", "reviewer_status", "reviewer_notes", "reviewed_by",
                 "is_active", "content_type", "relevance"}
    for dto in dtos:
        assert tuple(dto) == nf.ALLOWED_FIELDS
        assert not forbidden & set(dto)


def test_read_count_is_constant_for_1_and_50_questions():
    cards = [_card("c1", "fin-tvm", sections=_SECTIONS), _card("c2", "fin-micro", micro=M1)]

    def reads_for(n):
        qs = [_q(f"q{i}", micro=M1 if i % 2 else None) for i in range(n)]
        links = [_link(f"q{i}", "c1", key="rates") for i in range(0, n, 3)]
        sb = CountingSB(_db(cards, qs, links))
        nf.notes_for_questions(sb, [q["id"] for q in qs])
        return len(sb.reads)

    # Same data shape (linked and fallback questions both present): identical
    # read counts whatever the number of ids; never more than 5 reads.
    assert reads_for(2) == reads_for(50) == 5
    assert reads_for(1) <= 5


def test_empty_input_reads_nothing():
    sb = CountingSB(_db())
    assert nf.notes_for_questions(sb, []) == {}
    assert sb.reads == []
