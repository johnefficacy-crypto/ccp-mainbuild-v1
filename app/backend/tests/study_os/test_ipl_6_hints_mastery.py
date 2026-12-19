"""IPL-6 — hint ladders, the ``assisted`` write, mastery exclusion (IPL-f/g, P9).

Covers:
  * ``hint_ladder_validator`` accepts the v1 shape and refuses every deviation;
  * ``hint_ladders`` serves a ladder only when link verified AND card verified
    AND card active AND body valid under ``ccp.hint_ladder/v1``;
  * the hint route's refusals (404 / 409 / 403 / 404 no_hints / 409 exhausted),
    hints in order with ``remaining``, ``assisted`` set only before a check,
    and resume across reloads from server events;
  * ``get_attempt`` carries ``hints_available`` / ``hints_shown`` and never the
    ladder text before it is requested; non-interactive attempts unchanged;
  * ``mastery_counted_responses``: learn → none; assisted rows excluded; every
    other row byte-identical — and both evidence builders follow it.
"""
from __future__ import annotations

import copy
import json

import pytest

from app.api.content_studio import _CARD_TYPES
from app.content import hint_ladder_validator as hv
from app.study_os import attempt_derivation, attempt_evidence, hint_ladders
from app.study_os import mock_engine as svc
from app.study_os.attempt_event_types import (
    HINT_SHOWN,
    KNOWN_CLIENT_EVENTS,
    KNOWN_SERVER_EVENTS,
)
from tests.persona_questions._stub import SBStub
from tests.study_os.test_ipl_2_check_route import (
    INT,
    MCQ,
    SEQ,
    _attempt_row,
    _client,
    _row,
    _save,
    _seed,
)

AID = "00000000-0000-4000-8000-0000000000a1"
UID = "00000000-0000-4000-8000-0000000000b1"
TOPIC = "00000000-0000-4000-8000-0000000000c1"

LADDER = [
    {"text": "Look at the units first.", "cost": 1},
    {"text": "Convert both to metres.", "cost": 2},
    {"text": "Now divide.", "cost": 3},
]


def _card(cid, *, hints=LADDER, status="verified", active=True, schema=hv.SCHEMA_ID,
          ctype="hint_ladder", code=None):
    return {
        "id": cid, "card_code": code or cid, "content_type": ctype, "card_subtype": "ladder",
        "body_schema": schema, "body": {"hints": copy.deepcopy(hints)},
        "reviewer_status": status, "is_active": active,
    }


def _link(cid, qid, *, status="verified", relevance="primary"):
    return {"card_id": cid, "question_id": qid, "relevance": relevance, "reviewer_status": status}


def _with_ladder(sb, qid=MCQ, **card_kw):
    sb.db.setdefault("content_cards", []).append(_card(f"card-{qid}", **card_kw))
    sb.db.setdefault("content_card_links", []).append(_link(f"card-{qid}", qid))
    sb.db.setdefault("mock_attempt_events", [])


def _hint_url(aid, qid):
    return f"/api/study/mocks/attempts/{aid}/questions/{qid}/hint"


def _hint_events(sb, aid):
    return [e for e in sb.db.get("mock_attempt_events", [])
            if e["attempt_id"] == aid and e["event_type"] == HINT_SHOWN]


# ── validator ────────────────────────────────────────────────────────────────

def test_validator_accepts_v1_shape():
    assert hv.validate_hint_ladder({"hints": LADDER}) == []
    assert hv.validate_hint_ladder({"hints": [{"text": "x" * 280, "cost": 1}]}) == []
    assert hv.ladder_hints({"hints": [{"text": "  a  ", "cost": 2}]}) == [{"text": "a", "cost": 2}]


@pytest.mark.parametrize("body", [
    None, [], "hints", {}, {"hints": []}, {"hints": LADDER, "extra": 1},
    {"hints": [{"text": "a", "cost": 1}] * 5},
    {"hints": [{"text": "", "cost": 1}]}, {"hints": [{"text": "   ", "cost": 1}]},
    {"hints": [{"text": "x" * 281, "cost": 1}]}, {"hints": [{"text": 3, "cost": 1}]},
    {"hints": [{"text": "a", "cost": 0}]}, {"hints": [{"text": "a", "cost": 4}]},
    {"hints": [{"text": "a", "cost": True}]}, {"hints": [{"text": "a", "cost": 1.0}]},
    {"hints": [{"text": "a"}]}, {"hints": [{"text": "a", "cost": 1, "answer": "b"}]},
    {"hints": ["a"]},
])
def test_validator_refuses(body):
    assert hv.validate_hint_ladder(body)
    assert hv.ladder_hints(body) is None


def test_content_studio_knows_the_card_type():
    assert _CARD_TYPES["hint_ladder"] == frozenset({"ladder"})


def test_hint_shown_is_server_only():
    assert HINT_SHOWN in KNOWN_SERVER_EVENTS
    assert HINT_SHOWN not in KNOWN_CLIENT_EVENTS


# ── reader: verified-only ────────────────────────────────────────────────────

@pytest.mark.parametrize("card_kw,link_status", [
    ({"status": "pending"}, "verified"),
    ({"status": "rejected"}, "verified"),
    ({"active": False}, "verified"),
    ({"schema": "ccp.topic_note/v1"}, "verified"),
    ({"ctype": "topic_note"}, "verified"),
    ({"hints": []}, "verified"),
    ({}, "pending"),
    ({}, "rejected"),
])
def test_reader_never_serves_unreviewed(card_kw, link_status):
    sb = SBStub({"content_cards": [_card("c1", **card_kw)],
                 "content_card_links": [_link("c1", "q1", status=link_status)]})
    assert hint_ladders.ladders_for_questions(sb, ["q1"]) == {}


def test_reader_serves_verified_and_picks_by_relevance():
    sb = SBStub({
        "content_cards": [_card("c-rel", hints=[{"text": "related", "cost": 1}]),
                          _card("c-pri", hints=[{"text": "primary", "cost": 1}], code="z")],
        "content_card_links": [_link("c-rel", "q1", relevance="related"),
                               _link("c-pri", "q1", relevance="primary")],
    })
    assert hint_ladders.ladders_for_questions(sb, ["q1", "q2"]) == {"q1": [{"text": "primary", "cost": 1}]}
    assert hint_ladders.ladder_for_question(sb, "q2") is None


# ── route ────────────────────────────────────────────────────────────────────

def test_hints_in_order_with_remaining_and_events():
    sb, aid = _seed()
    _with_ladder(sb)
    c = _client(sb)
    for i in (1, 2, 3):
        r = c.post(_hint_url(aid, MCQ))
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["index"] == i
        assert body["hint"] == LADDER[i - 1]
        assert body["hints"] == LADDER[:i]
        assert body["remaining"] == 3 - i
    r = c.post(_hint_url(aid, MCQ))
    assert r.status_code == 409 and r.json()["detail"] == {"code": "hints_exhausted"}
    ev = _hint_events(sb, aid)
    assert [e["payload"] for e in ev] == [{"question_id": MCQ, "index": i} for i in (1, 2, 3)]
    assert all(e["source"] == "server" and e["user_id"] == "user-1" for e in ev)


def test_hint_before_check_sets_assisted_on_that_row_only():
    sb, aid = _seed()
    _with_ladder(sb)
    assert _client(sb).post(_hint_url(aid, MCQ)).status_code == 200
    assert _row(sb, aid, MCQ)["assisted"] is True
    assert _row(sb, aid, INT).get("assisted") in (None, False)
    assert _row(sb, aid, SEQ).get("assisted") in (None, False)


def test_hint_after_check_leaves_assisted_unchanged():
    sb, aid = _seed()
    _with_ladder(sb)
    _save(sb, aid, MCQ, f"{MCQ}-o1")
    svc.check_answer(sb, "user-1", aid, MCQ)
    _row(sb, aid, MCQ)["assisted"] = False
    r = _client(sb).post(_hint_url(aid, MCQ))
    assert r.status_code == 200 and r.json()["index"] == 1
    assert _row(sb, aid, MCQ)["assisted"] is False


def test_hint_resumes_across_reload_and_duplicate_events():
    sb, aid = _seed()
    _with_ladder(sb)
    svc.reveal_hint(sb, "user-1", aid, MCQ)
    # A duplicate row (two concurrent requests) must not skip a hint.
    sb.db["mock_attempt_events"].append(copy.deepcopy(_hint_events(sb, aid)[0]))
    out = svc.reveal_hint(sb, "user-1", aid, MCQ)
    assert out["index"] == 2 and out["remaining"] == 1
    assert _row(sb, aid, MCQ)["assisted"] is True


def test_client_forged_hint_events_are_ignored():
    sb, aid = _seed()
    _with_ladder(sb)
    sb.db["mock_attempt_events"].append({
        "attempt_id": aid, "user_id": "user-1", "event_type": HINT_SHOWN,
        "payload": {"question_id": MCQ, "index": 3}, "source": "client",
    })
    assert svc.reveal_hint(sb, "user-1", aid, MCQ)["index"] == 1


def test_hint_refusals():
    sb, aid = _seed()
    _with_ladder(sb)
    c = _client(sb)
    assert c.post(_hint_url(aid, "q-missing")).status_code == 404
    assert _client(sb, user_id="user-2").post(_hint_url(aid, MCQ)).status_code == 404
    r = c.post(_hint_url(aid, INT))
    assert r.status_code == 404 and r.json()["detail"] == {"code": "no_hints"}
    assert _hint_events(sb, aid) == []
    assert _row(sb, aid, INT).get("assisted") in (None, False)


@pytest.mark.parametrize("runtime,presentation", [
    ("interactive_practice", "timed"),
    (None, None),            # a plain mock
    (None, "practise"),      # presentation without the interactive runtime
])
def test_hint_refused_outside_learn_and_practise(runtime, presentation):
    sb, aid = _seed(runtime_mode=runtime, presentation_mode=presentation)
    _with_ladder(sb)
    r = _client(sb).post(_hint_url(aid, MCQ))
    assert r.status_code == 403 and r.json()["detail"] == {"code": "hints_not_available"}
    assert _row(sb, aid, MCQ).get("assisted") in (None, False)
    assert _hint_events(sb, aid) == []


def test_hint_refused_after_submit():
    sb, aid = _seed()
    _with_ladder(sb)
    svc.submit_attempt(sb, "user-1", aid)
    r = _client(sb).post(_hint_url(aid, MCQ))
    assert r.status_code == 409 and r.json()["detail"] == {"code": "not_in_progress"}


def test_hint_event_write_failure_is_503():
    sb, aid = _seed()
    _with_ladder(sb)
    real = sb.table

    class _Boom:
        def __init__(self, q):
            self._q = q

        def __getattr__(self, k):
            return getattr(self._q, k)

        def insert(self, payload):
            raise RuntimeError("down")

    sb.table = lambda name: _Boom(real(name)) if name == "mock_attempt_events" else real(name)
    assert _client(sb).post(_hint_url(aid, MCQ)).status_code == 503


# ── get_attempt ──────────────────────────────────────────────────────────────

def _q(out, qid):
    return next(q for q in out["questions"] if q["question_id"] == qid)


@pytest.mark.parametrize("presentation", ["learn", "practise"])
def test_get_attempt_flags_and_no_text_before_request(presentation):
    sb, aid = _seed(presentation_mode=presentation)
    _with_ladder(sb)
    out = svc.get_attempt(sb, "user-1", aid)
    blob = json.dumps(out, default=str)
    for h in LADDER:
        assert h["text"] not in blob
    assert _q(out, MCQ)["hints_available"] is True and _q(out, MCQ)["hints_shown"] == 0
    assert "hints" not in _q(out, MCQ)
    assert _q(out, INT)["hints_available"] is False and _q(out, INT)["hints_shown"] == 0

    svc.reveal_hint(sb, "user-1", aid, MCQ)
    out = svc.get_attempt(sb, "user-1", aid)
    q = _q(out, MCQ)
    assert q["hints_shown"] == 1 and q["hints"] == LADDER[:1] and q["hints_remaining"] == 2
    assert LADDER[1]["text"] not in json.dumps(out, default=str)


def test_get_attempt_timed_offers_no_hints():
    sb, aid = _seed(presentation_mode="timed")
    _with_ladder(sb)
    out = svc.get_attempt(sb, "user-1", aid)
    for q in out["questions"]:
        assert q["hints_available"] is False and q["hints_shown"] == 0
    assert LADDER[0]["text"] not in json.dumps(out, default=str)


def test_get_attempt_mock_unchanged():
    sb, aid = _seed(runtime_mode=None, presentation_mode=None)
    before = svc.get_attempt(sb, "user-1", aid)
    _with_ladder(sb)
    after = svc.get_attempt(sb, "user-1", aid)
    for q in after["questions"]:
        assert "hints_available" not in q and "hints_shown" not in q
    before.pop("time_remaining_sec", None)
    after.pop("time_remaining_sec", None)
    assert json.dumps(before, default=str) == json.dumps(after, default=str)


def test_get_attempt_fails_soft_on_ladder_read_error():
    sb, aid = _seed()
    _with_ladder(sb)
    real = sb.table
    sb.table = lambda name: (_ for _ in ()).throw(RuntimeError("x")) if name == "content_card_links" else real(name)
    out = svc.get_attempt(sb, "user-1", aid)
    assert all(q["hints_available"] is False for q in out["questions"])


# ── mastery exclusion ────────────────────────────────────────────────────────

def _resp(qid, *, topic=TOPIC, correct=True, assisted=None, answered=True):
    r = {
        "attempt_id": AID, "question_id": qid,
        "selected_option_id": f"{qid}-o1" if answered else None,
        "is_correct": correct, "is_marked_for_review": False, "is_visited": True,
        "time_spent_sec": 12,
        "question_snapshot": {"topic_id": topic, "difficulty": "easy", "source_type": "authored"},
    }
    if assisted is not None:
        r["assisted"] = assisted
    return r


def test_counted_responses_rule():
    rows = [_resp("q1"), _resp("q2", assisted=True), _resp("q3", assisted=False), _resp("q4")]
    snap = lambda m: {"template_snapshot": {"presentation_mode": m}} if m else {"template_snapshot": {}}
    assert attempt_evidence.mastery_counted_responses(snap("learn"), rows) == []
    for mode in ("practise", "timed", None):
        kept = attempt_evidence.mastery_counted_responses(snap(mode), rows)
        assert [r["question_id"] for r in kept] == ["q1", "q3", "q4"]
        assert all(k is r for k, r in zip(kept, [rows[0], rows[2], rows[3]]))
    assert attempt_evidence.mastery_counted_responses(None, rows) == [rows[0], rows[2], rows[3]]
    # pre-345 rows (no column) all count
    plain = [_resp("q1"), _resp("q2")]
    assert attempt_evidence.mastery_counted_responses({}, plain) == plain


def _evidence_db(presentation, responses):
    snapshot = {"presentation_mode": presentation} if presentation else {}
    return SBStub({
        "mock_attempts": [{"id": AID, "user_id": UID, "template_snapshot": snapshot}],
        "mock_attempt_responses": copy.deepcopy(responses),
        "mock_attempt_response_classification": [],
        "mock_tests": [],
    })


def _ev(sb):
    ev = attempt_evidence.load_mock_attempt_evidence(sb, AID)
    return ev.model_dump() if hasattr(ev, "model_dump") else ev.__dict__


def _derived(sb):
    inputs = attempt_derivation.load_attempt_inputs(sb, AID)
    a = inputs.analytics
    return a.model_dump() if hasattr(a, "model_dump") else a.__dict__


@pytest.mark.parametrize("loader", [_ev, _derived])
def test_learn_attempt_yields_no_evidence(loader):
    out = loader(_evidence_db("learn", [_resp("q1"), _resp("q2", correct=False)]))
    assert out["questions"] == [] and out["topics"] == []


@pytest.mark.parametrize("loader", [_ev, _derived])
def test_practise_assisted_row_excluded_others_counted(loader):
    rows = [_resp("q1"), _resp("q2", assisted=True), _resp("q3", correct=False, assisted=False)]
    out = loader(_evidence_db("practise", rows))
    assert [q["question_id"] for q in out["questions"]] == ["q1", "q3"]
    (topic,) = out["topics"]
    assert topic["attempted"] == 2 and topic["correct"] == 1


@pytest.mark.parametrize("loader", [_ev, _derived])
@pytest.mark.parametrize("presentation", ["timed", None])
def test_timed_and_mock_byte_identical(loader, presentation):
    """Without assisted rows, the output is exactly what it was with no
    ``assisted`` column and no presentation mode at all (pre-IPL)."""
    legacy = [_resp("q1"), _resp("q2", correct=False), _resp("q3", answered=False)]
    migrated = [dict(r, assisted=False) for r in legacy]
    base = json.dumps(loader(_evidence_db(None, legacy)), default=str)
    assert json.dumps(loader(_evidence_db(presentation, migrated)), default=str) == base


def test_derivation_response_counts_cover_every_row():
    rows = [_resp("q1"), _resp("q2", assisted=True), _resp("q3", answered=False)]
    inputs = attempt_derivation.load_attempt_inputs(_evidence_db("practise", rows), AID)
    c = inputs.response_counts
    assert c.selected == 2 and c.visited_unanswered == 1
