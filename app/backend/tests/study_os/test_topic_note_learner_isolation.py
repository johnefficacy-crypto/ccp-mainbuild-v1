"""NOTES-1 — a topic_note card never reaches the Solution Strategy feeds.

``content_card_links`` carries no card type (migration 292), so a topic_note
card linked to a question or stimulus is visible to the link read. Isolation
rests on the card read in each learner reader filtering
``content_type`` to its own type. These tests pin that filter: the note is
verified, active, in scope and linked by a verified link, i.e. it would pass
every other gate, and the positive-control card in the same fixture does
appear.
"""
from __future__ import annotations

from app.study_os import quant_heuristics, reasoning_strategies, solution_strategies as ss
from tests.persona_questions._stub import SBStub
from tests.study_os.test_reasoning_strategies_delivery import (
    _link as _r_link,
    _stimulus_link,
    _strat,
)
from tests.study_os.test_solution_strategies import _heur, _link as _q_link


def _topic_note(cid):
    """The quant positive control's row shape, re-typed as a topic_note."""
    base = _heur(cid)
    base.update(
        content_type="topic_note",
        card_subtype="note",
        name="Annuities note",
        body={"schema": "ccp.topic_note/v1", "card_code": cid, "sections": []},
        body_schema="ccp.topic_note/v1",
        reviewer_status="verified",
        is_active=True,
    )
    return base


def test_quant_reader_excludes_linked_topic_note():
    sb = SBStub({
        "content_card_links": [_q_link("q1", "h-quant"), _q_link("q1", "note-1")],
        "content_cards": [_heur("h-quant"), _topic_note("note-1")],
    })
    out = quant_heuristics.heuristics_for_questions(sb, ["q1"])
    assert [h["id"] for h in out["q1"]] == ["h-quant"]


def test_reasoning_reader_excludes_linked_topic_note():
    note = _strat("note-r")
    note.update(content_type="topic_note", card_subtype="note",
                body={"schema": "ccp.topic_note/v1"}, body_schema="ccp.topic_note/v1")
    sb = SBStub({
        "content_card_links": [_r_link("q1", "s-ok"), _r_link("q1", "note-r")],
        "content_cards": [_strat("s-ok"), note],
    })
    out = reasoning_strategies.strategies_for_questions(sb, ["q1"])
    assert [s["id"] for s in out["q1"]] == ["s-ok"]


def test_reasoning_stimulus_reader_excludes_linked_topic_note():
    note = _strat("note-s")
    note.update(content_type="topic_note", card_subtype="note",
                body={"schema": "ccp.topic_note/v1"}, body_schema="ccp.topic_note/v1")
    sb = SBStub({
        "content_card_links": [_stimulus_link("stim-1", "s-set"), _stimulus_link("stim-1", "note-s")],
        "content_cards": [_strat("s-set"), note],
    })
    out = reasoning_strategies.strategies_for_stimuli(
        sb, {"stim-1": [{"topic_id": "rt1", "microtopic_id": None}]}
    )
    assert [s["id"] for s in out["stim-1"]] == ["s-set"]


def test_solution_strategies_payload_has_no_topic_note_and_no_body():
    sb = SBStub({
        "content_card_links": [_q_link("q1", "h-quant"), _q_link("q1", "note-1")],
        "content_cards": [_heur("h-quant"), _topic_note("note-1")],
    })
    out = ss.strategies_for_questions(sb, ["q1"], subjects=("quant",))
    assert [s["id"] for s in out["q1"]] == ["h-quant"]
    for dto in out["q1"]:
        assert "body" not in dto and "body_schema" not in dto


# ── NOTES-2: a section_key link changes nothing for the strategy feeds ──────

def _section_link(link, key="rates"):
    return {**link, "section_key": key}


def test_quant_and_combined_payloads_exclude_topic_note_with_section_key_link():
    note = _topic_note("note-1")
    note["body"]["sections"] = [{"key": "rates", "title": "Rates"}]
    sb = SBStub({
        "content_card_links": [_q_link("q1", "h-quant"), _section_link(_q_link("q1", "note-1"))],
        "content_cards": [_heur("h-quant"), note],
    })
    assert [h["id"] for h in quant_heuristics.heuristics_for_questions(sb, ["q1"])["q1"]] == ["h-quant"]
    out = ss.strategies_for_questions(sb, ["q1"], subjects=("quant",))
    assert [s["id"] for s in out["q1"]] == ["h-quant"]
    for dto in out["q1"]:
        assert "section_key" not in dto and "body" not in dto


def test_reasoning_payload_excludes_topic_note_with_section_key_link():
    note = _strat("note-r")
    note.update(content_type="topic_note", card_subtype="note",
                body={"schema": "ccp.topic_note/v1", "sections": [{"key": "rates"}]},
                body_schema="ccp.topic_note/v1")
    sb = SBStub({
        "content_card_links": [_r_link("q1", "s-ok"), _section_link(_r_link("q1", "note-r"))],
        "content_cards": [_strat("s-ok"), note],
    })
    out = reasoning_strategies.strategies_for_questions(sb, ["q1"])
    assert [s["id"] for s in out["q1"]] == ["s-ok"]
