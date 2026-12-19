"""IPL-5 — backend for practice primitives A.

Covers:
  * text type-in grading: normalisation, wrong text, text on a non-text_entry
    item ignored, no text grades exactly as before;
  * ``save_answer`` writes ``text_answer`` only when sent, the IPL-b lock
    refuses a text save after a check, ``get_attempt`` returns it for resume;
  * check and submit share the text branch;
  * the ``elimination_reason`` / ``evidence_pinned`` event types: accepted with
    valid payloads, rejected otherwise;
  * readiness caps a straddling PYQ set exactly as launch does.
"""
from __future__ import annotations

import pytest

from app.api.mock_engine import AnswerBody
from app.study_os import attempt_events as events
from app.study_os import interaction_meta as im
from app.study_os import mock_engine as engine
from app.study_os import pyq_practice as svc
from app.study_os.attempt_event_types import ELIMINATION_REASON, EVIDENCE_PINNED, KNOWN_CLIENT_EVENTS
from tests.persona_questions._stub import SBStub
from tests.study_os.test_authored_pool_scope import SEBI, T_COST, _db
from tests.study_os.test_ipl_4_interaction_meta import _launch, _projected

TEXT_SNAP = {
    "question_type": "mcq", "correct_option_id": "o1",
    "interaction": {"kind": "text_entry", "accept": ["Abate", "let up"], "max_len": 20},
}


# ── grading ──────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("typed", [
    "abate", "ABATE", "  Abate  ", "abate.", "Abate!", "\"abate\"", "let   up", "Let up?", "let\tup",
])
def test_text_answer_matching_any_accepted_form_is_correct(typed):
    assert engine._grade_response(TEXT_SNAP, {"text_answer": typed}) == ("correct", True)


@pytest.mark.parametrize("typed", ["abates", "let-up", "a bate", "letup", "abated."])
def test_a_wrong_text_is_wrong(typed):
    assert engine._grade_response(TEXT_SNAP, {"text_answer": typed}) == ("wrong", False)


def test_text_answer_wins_over_a_selected_option_on_a_text_item():
    row = {"text_answer": "abate", "selected_option_id": "o3"}
    assert engine._grade_response(TEXT_SNAP, row) == ("correct", True)


@pytest.mark.parametrize("snap", [
    {"question_type": "mcq", "correct_option_id": "o1"},
    {"question_type": "mcq", "correct_option_id": "o1",
     "interaction": {"kind": "token_select", "tokens": ["a", "b"], "error_index": 0}},
    {"question_type": "mcq", "correct_option_id": "o1", "interaction": {"kind": "text_entry"}},
])
def test_text_on_a_non_text_entry_item_is_ignored(snap):
    assert engine._grade_response(snap, {"text_answer": "o1"}) == ("unattempted", None)
    assert engine._grade_response(snap, {"text_answer": "x", "selected_option_id": "o1"}) == ("correct", True)


@pytest.mark.parametrize("row", [
    {}, {"selected_option_id": "o1"}, {"selected_option_id": "o2"},
    {"selected_option_id": "o1", "text_answer": None}, {"selected_option_id": "o2", "text_answer": ""},
    {"text_answer": "   "},
])
def test_rows_without_a_typed_answer_grade_exactly_as_before(row):
    mcq = {"question_type": "mcq", "correct_option_id": "o1"}
    legacy = {k: v for k, v in row.items() if k != "text_answer"}
    assert engine._grade_response(mcq, row) == engine._grade_response(mcq, legacy)
    # A text item without a typed answer also falls through to the MCQ key.
    assert engine._grade_response(TEXT_SNAP, row) == engine._grade_response(mcq, legacy)


def test_normaliser_is_the_documented_one():
    assert im.normalise_text_answer("  Let   UP!  ") == "let up"
    assert im.text_entry_matches({"kind": "text_entry", "accept": ["x"]}, "") is None
    assert im.text_entry_matches({"kind": "token_select"}, "x") is None


# ── save / lock / resume / check / submit ────────────────────────────────────

def _row(sb, aid, qid):
    return next(r for r in sb.db["mock_attempt_responses"] if r["attempt_id"] == aid and r["question_id"] == qid)


def test_save_writes_text_answer_only_when_sent():
    sb, aid = _launch("practise")
    engine.save_answer(sb, "u1", aid, "i-plain", "opt-i-plain-1", False, 1, 5)
    assert "text_answer" not in _row(sb, aid, "i-plain")
    engine.save_answer(sb, "u1", aid, "i-text", None, False, 1, 5, text_answer="  option one ")
    assert _row(sb, aid, "i-text")["text_answer"] == "option one"
    engine.save_answer(sb, "u1", aid, "i-text", None, False, 2, 6, text_answer="")
    assert _row(sb, aid, "i-text")["text_answer"] is None


def test_get_attempt_returns_text_answer_for_text_items_only():
    sb, aid = _launch("practise")
    engine.save_answer(sb, "u1", aid, "i-text", None, False, 1, 5, text_answer="Option 1")
    by = {q["question_id"]: q for q in engine.get_attempt(sb, "u1", aid)["questions"]}
    assert by["i-text"]["text_answer"] == "Option 1"
    assert all("text_answer" not in q for qid, q in by.items() if qid != "i-text")
    assert '"accept"' not in str(by["i-text"])


def test_check_grades_the_typed_answer_and_the_lock_refuses_a_later_text_save():
    sb, aid = _launch("practise")
    engine.save_answer(sb, "u1", aid, "i-text", None, False, 1, 5, text_answer="option ONE.")
    out = engine.check_answer(sb, "u1", aid, "i-text")
    assert out["is_correct"] is True
    assert out["interaction_reveal"]["answer"] == "Option 1"
    with pytest.raises(engine.AnswerLockedError):
        engine.save_answer(sb, "u1", aid, "i-text", None, False, 2, 6, text_answer="wrong")
    assert _row(sb, aid, "i-text")["text_answer"] == "option ONE."


def test_check_refuses_an_empty_text_answer_as_no_answer():
    sb, aid = _launch("practise")
    engine.save_answer(sb, "u1", aid, "i-text", None, False, 1, 5, text_answer="   ")
    with pytest.raises(engine.CheckNotAllowedError) as exc:
        engine.check_answer(sb, "u1", aid, "i-text")
    assert exc.value.code == "no_answer"


def test_submit_grades_the_typed_answer_like_check():
    sb, aid = _launch(None)
    engine.save_answer(sb, "u1", aid, "i-text", None, False, 1, 5, text_answer="nope")
    engine.save_answer(sb, "u1", aid, "i-plain", "opt-i-plain-1", False, 1, 5)
    engine.submit_attempt(sb, "u1", aid)
    by = {q["question_id"]: q for q in engine.get_review(sb, "u1", aid)["questions"]}
    assert by["i-text"]["is_correct"] is False
    assert by["i-plain"]["is_correct"] is True


def test_answer_body_trims_and_caps_text_answer():
    assert AnswerBody(question_id="q", client_seq=1, text_answer="  hi  ").text_answer == "hi"
    assert AnswerBody(question_id="q", client_seq=1, text_answer=" " * 300 + "x").text_answer == "x"
    assert AnswerBody(question_id="q", client_seq=1).text_answer is None
    with pytest.raises(ValueError):
        AnswerBody(question_id="q", client_seq=1, text_answer="x" * 201)


# ── events ───────────────────────────────────────────────────────────────────

def _ingest(event_type, payload):
    sb = SBStub({"mock_attempt_events": []})
    out = events.ingest_client_events(sb, "att-1", "u1", [
        {"event_type": event_type, "sequence_no": None, "occurred_at": "2026-12-17T00:00:00Z", "payload": payload},
    ])
    return out, sb.db["mock_attempt_events"]


def test_both_types_are_registered_client_events():
    assert {ELIMINATION_REASON, EVIDENCE_PINNED} <= KNOWN_CLIENT_EVENTS
    assert (ELIMINATION_REASON, EVIDENCE_PINNED) == ("elimination_reason", "evidence_pinned")


@pytest.mark.parametrize("event_type, payload", [
    (ELIMINATION_REASON, {"question_id": "q1", "option_id": "o2", "reason_code": "too_broad"}),
    (EVIDENCE_PINNED, {"question_id": "q1", "start": 0, "end": 12}),
])
def test_valid_payloads_are_accepted(event_type, payload):
    out, stored = _ingest(event_type, payload)
    assert out["accepted"] == 1 and out["rejected"] == []
    assert stored[0]["payload"] == payload and stored[0]["source"] == "client"


@pytest.mark.parametrize("event_type, payload", [
    (ELIMINATION_REASON, {}),
    (ELIMINATION_REASON, {"question_id": "q1", "option_id": "o2", "reason_code": "because"}),
    (ELIMINATION_REASON, {"question_id": "q1", "option_id": "", "reason_code": "too_broad"}),
    (ELIMINATION_REASON, {"question_id": "q1", "option_id": "o2", "reason_code": "too_broad", "x": 1}),
    (ELIMINATION_REASON, {"question_id": 5, "option_id": "o2", "reason_code": "too_broad"}),
    (EVIDENCE_PINNED, {"question_id": "q1", "start": 5, "end": 5}),
    (EVIDENCE_PINNED, {"question_id": "q1", "start": -1, "end": 3}),
    (EVIDENCE_PINNED, {"question_id": "q1", "start": 0, "end": "9"}),
    (EVIDENCE_PINNED, {"question_id": "q1", "start": True, "end": 3}),
    (EVIDENCE_PINNED, {"question_id": "", "start": 0, "end": 3}),
    (EVIDENCE_PINNED, {"question_id": "q1", "start": 0}),
])
def test_invalid_payloads_are_rejected(event_type, payload):
    out, stored = _ingest(event_type, payload)
    assert out["accepted"] == 0 and stored == []
    assert out["rejected"][0]["reason"].startswith(f"invalid {event_type} payload")


def test_other_event_types_keep_free_form_payloads():
    out, _ = _ingest("question.visited", {"anything": [1, 2]})
    assert out["accepted"] == 1


# ── readiness = launch ───────────────────────────────────────────────────────

def _straddle_bank():
    bank = [_projected("p-new", 2025), *[_projected(f"p-s{i}", 2024) for i in range(4)], _projected("p-old", 2020)]
    stimuli = [{"id": f"s-{i}", "mock_question_id": f"p-s{i}", "pyq_stimulus_id": "pst-A",
                "stimulus_type": "passage", "content_text": "Passage.", "language": "en", "display_order": 1}
               for i in range(4)]
    return bank, stimuli


def test_readiness_caps_a_straddling_pyq_set_exactly_as_launch(monkeypatch):
    bank, stimuli = _straddle_bank()
    launched = [r["id"] for r in svc.select_practice_rows(
        _db(bank, stimuli=stimuli), mode="topic", exam_id=SEBI, target_id=T_COST, limit=3)]
    assert launched == ["p-new", "p-old"]

    judged: list[list[str]] = []
    real = svc._readiness_probe  # PERF-SUBJ-1: readiness is judged by the narrow probe
    monkeypatch.setattr(svc, "_readiness_probe", lambda sb, ids, **kw: (judged.append(list(ids)), real(sb, ids, **kw))[1])
    ready = svc.practiceable_topic_ids(_db(bank, stimuli=stimuli), exam_id=SEBI, topic_ids=[T_COST], limit=3)
    assert ready == {T_COST}
    assert judged == [launched]


def test_readiness_fails_closed_when_the_stimulus_read_fails(monkeypatch):
    bank, stimuli = _straddle_bank()

    def boom(*_a, **_k):
        raise RuntimeError("read failed")

    monkeypatch.setattr(svc, "_pyq_first_stimuli", boom)
    assert svc.practiceable_topic_ids(_db(bank, stimuli=stimuli), exam_id=SEBI, topic_ids=[T_COST], limit=3) == set()
