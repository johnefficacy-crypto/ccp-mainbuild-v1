"""EWP-SW-2-FIX1 — Combine accepts every correct order (SW2F-a..e).

Pins:
  * an authored record carries ``accepted_orders`` (includes ``order``; no
    non-key option's order may be in it), and the digest covers it;
  * the server resolves a submitted arrangement: exact option order -> that
    option; accepted order -> the keyed option; otherwise 422
    ``order_not_in_choices`` and nothing written;
  * the resolved option is stored exactly as a click, the arrangement in
    ``autosave_snapshot.response_meta``; grading stays on the option;
  * the IPL-b lock (409) and ownership hold for arrangement saves;
  * the public view never shows ``accepted_orders`` (nor ``correct_order``);
    the check reveals it;
  * PYQ blocks resolve by exact option match only and read as before;
  * mock saves (no frozen ``sequence``) refuse an arrangement and write
    nothing new on an option save.
"""
from __future__ import annotations

import copy
import json

import pytest
from app.api import mock_engine as mock_engine_api
from app.core.auth import get_current_user
from app.study_os import mock_engine as engine
from app.study_os import sequence_order as so
from fastapi import FastAPI
from fastapi.testclient import TestClient
from tests.study_os.test_ewp_sw_2_authored_sequence import (
    COMBINE,
    PRECISE,
    PYQ_GOLDEN_DIGEST,
    PYQ_GOLDEN_FROZEN,
    _correct_id,
    _frozen_options,
    _launch,
    _pyq_record,
    _record,
    _resign,
)

# An item that gained a fronted alternative (SW-121: although).
ALT = next(q for q in COMBINE if len(q["metadata"][so.METADATA_KEY]["accepted_orders"]) > 1)
PLAIN = next(q for q in COMBINE if len(q["metadata"][so.METADATA_KEY]["accepted_orders"]) == 1)
PW = PRECISE[0]


def _alt_order(q):
    rec = q["metadata"][so.METADATA_KEY]
    return next(o for o in rec["accepted_orders"] if o != rec["order"])


def _wrong_option(q):
    return next(o["id"] for o in _frozen_options(q) if o["id"] != _correct_id(q))


def _row(sb, aid, qid):
    return next(r for r in sb.db["mock_attempt_responses"] if r["attempt_id"] == aid and r["question_id"] == qid)


def _client(sb, user_id="u1"):
    app = FastAPI()
    app.include_router(mock_engine_api.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: {"id": user_id, "sub": user_id}
    mock_engine_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    return TestClient(app)


@pytest.fixture(autouse=True)
def _restore_admin(monkeypatch):
    monkeypatch.setattr(mock_engine_api, "get_supabase_admin", mock_engine_api.get_supabase_admin)


def _answer_url(aid):
    return f"/api/study/mocks/attempts/{aid}/answer"


# ── the record ───────────────────────────────────────────────────────────────

def test_accepted_orders_include_order_and_are_covered_by_the_digest():
    rec = _record(ALT)
    assert rec["order"] in rec["accepted_orders"] and len(rec["accepted_orders"]) == 2
    assert so.validate_authored_record(rec, ALT["id"])
    dropped = {**rec, "accepted_orders": [rec["order"]]}  # unsigned change
    assert not so.validate_authored_record(dropped, ALT["id"])
    missing = {k: v for k, v in rec.items() if k != "accepted_orders"}
    assert not so.validate_authored_record(_resign(missing, ALT["id"]), ALT["id"])


@pytest.mark.parametrize("mutate", [
    lambda r: r["accepted_orders"].remove(r["order"]),                       # order must be accepted
    lambda r: r["accepted_orders"].append(list(reversed(r["order"]))[:-1]),  # not a permutation
    lambda r: r["accepted_orders"].append(list(r["order"])),                 # duplicate
])
def test_malformed_accepted_orders_never_validate(mutate):
    rec = _record(ALT)
    mutate(rec)
    assert not so.validate_authored_record(_resign(rec, ALT["id"]), ALT["id"])


def test_a_non_key_option_may_never_be_an_accepted_order():
    """SW2F-d: an option cannot be a second correct answer."""
    rec = _record(ALT)
    other = next(k for k in rec["option_orders"] if k != str(rec["correct_option_index"]))
    rec["accepted_orders"].append(rec["option_orders"][other])
    assert not so.validate_authored_record(_resign(rec, ALT["id"]), ALT["id"])


def test_every_corpus_record_keeps_options_out_of_accepted_orders():
    for q in COMBINE:
        rec = q["metadata"][so.METADATA_KEY]
        for k, o in rec["option_orders"].items():
            assert (o in rec["accepted_orders"]) == (k == str(rec["correct_option_index"])), q["id"]


# ── resolution ───────────────────────────────────────────────────────────────

def _frozen(q):
    return so.freeze_authored_sequence(_record(q), corpus_id=q["id"], options=_frozen_options(q),
                                       correct_option_id=_correct_id(q))


def test_resolve_exact_option_order_alternative_and_unknown():
    frozen = _frozen(ALT)
    for oid, order in frozen["option_orders"].items():
        assert so.resolve_arrangement(frozen, list(order)) == oid
    assert so.resolve_arrangement(frozen, _alt_order(ALT)) == _correct_id(ALT)
    taken = [list(o) for o in frozen["option_orders"].values()] + frozen["accepted_orders"]
    labels = [s["label"] for s in frozen["segments"]]
    import itertools
    unknown = next(list(p) for p in itertools.permutations(labels) if list(p) not in taken)
    assert so.resolve_arrangement(frozen, unknown) is None
    assert so.resolve_arrangement(frozen, labels[:-1]) is None
    assert so.resolve_arrangement(frozen, [*labels[:-1], "Z"]) is None
    assert so.resolve_arrangement(frozen, [1, 2, 3]) is None
    assert so.resolve_arrangement(None, labels) is None


def test_pyq_block_resolves_by_exact_option_match_only_and_is_unchanged():
    opts = [{"id": f"b-{k}", "pyq_option_id": f"pyq-{k}", "option_index": i} for i, k in enumerate("abcd")]
    frozen = so.freeze_sequence(_pyq_record(), pyq_question_id="pyq-q-1", options=opts, correct_option_id="b-a")
    assert json.dumps(frozen, sort_keys=True) == PYQ_GOLDEN_FROZEN
    assert so.validate_record(_pyq_record(), "pyq-q-1") and _pyq_record()["digest"] == PYQ_GOLDEN_DIGEST
    assert so.resolve_arrangement(frozen, ["Q", "P", "R"]) == "b-b"
    assert so.resolve_arrangement(frozen, ["Q", "R", "P"]) is None  # no option names it
    public = so.public_sequence(frozen)
    assert set(public) == {"lead", "tail", "segments", "option_orders"}  # no `kind` on a PYQ


# ── save, check, grade ───────────────────────────────────────────────────────

def test_public_view_hides_accepted_orders_and_marks_the_block_authored():
    sb, aid, snaps = _launch([ALT, PW])
    assert snaps[ALT["id"]]["sequence"]["accepted_orders"] == _record(ALT)["accepted_orders"]
    out = engine.get_attempt(sb, "u1", aid)
    by = {q["question_id"]: q for q in out["questions"]}
    assert by[ALT["id"]]["sequence"]["kind"] == "authored"
    assert by[ALT["id"]]["arrangement"] is None
    assert "accepted_orders" not in json.dumps(out) and "correct_order" not in json.dumps(out)
    assert "arrangement" not in by[PW["id"]]


def test_alternative_order_saves_as_the_keyed_option_and_grades_correct():
    sb, aid, _ = _launch([ALT, PW], presentation_mode=None)
    alt = _alt_order(ALT)
    res = engine.save_answer(sb, "u1", aid, ALT["id"], None, False, 1, 7, arrangement=alt)
    assert res == {"ok": True, "idempotent": False, "selected_option_id": _correct_id(ALT)}
    row = _row(sb, aid, ALT["id"])
    assert row["selected_option_id"] == _correct_id(ALT)
    assert row["autosave_snapshot"] == {"response_meta": {"arrangement": alt}}
    # Resume restores the learner's own arrangement, not the keyed order.
    by = {q["question_id"]: q for q in engine.get_attempt(sb, "u1", aid)["questions"]}
    assert by[ALT["id"]]["arrangement"] == alt and by[ALT["id"]]["selected_option_id"] == _correct_id(ALT)
    # A replay of the same save acknowledges with the same option.
    again = engine.save_answer(sb, "u1", aid, ALT["id"], None, False, 1, 7, arrangement=alt)
    assert again["status"] == "already_recorded" and again["selected_option_id"] == _correct_id(ALT)
    engine.submit_attempt(sb, "u1", aid)
    review = {q["question_id"]: q for q in engine.get_review(sb, "u1", aid)["questions"]}
    assert review[ALT["id"]]["is_correct"] is True


def test_an_options_exact_order_maps_to_that_option_and_grades_by_the_key():
    sb, aid, snaps = _launch([ALT], presentation_mode=None)
    wrong = _wrong_option(ALT)
    order = snaps[ALT["id"]]["sequence"]["option_orders"][wrong]
    res = engine.save_answer(sb, "u1", aid, ALT["id"], None, False, 1, 3, arrangement=order)
    assert res["selected_option_id"] == wrong
    engine.submit_attempt(sb, "u1", aid)
    assert engine.get_review(sb, "u1", aid)["questions"][0]["is_correct"] is False


def test_unknown_order_is_422_and_writes_nothing():
    sb, aid, _ = _launch([PLAIN])
    labels = [s["label"] for s in _record(PLAIN)["segments"]]
    frozen = _frozen(PLAIN)
    import itertools
    unknown = next(list(p) for p in itertools.permutations(labels)
                   if list(p) not in [list(o) for o in frozen["option_orders"].values()])
    before = copy.deepcopy(_row(sb, aid, PLAIN["id"]))
    with pytest.raises(engine.OrderNotInChoicesError):
        engine.save_answer(sb, "u1", aid, PLAIN["id"], None, False, 1, 3, arrangement=unknown)
    assert _row(sb, aid, PLAIN["id"]) == before
    r = _client(sb).post(_answer_url(aid), json={"question_id": PLAIN["id"], "arrangement": unknown, "client_seq": 2})
    assert r.status_code == 422 and r.json()["detail"] == {"code": "order_not_in_choices"}
    assert _row(sb, aid, PLAIN["id"]) == before


def test_route_resolves_an_alternative_and_refuses_both_fields():
    sb, aid, _ = _launch([ALT])
    c = _client(sb)
    r = c.post(_answer_url(aid), json={"question_id": ALT["id"], "arrangement": _alt_order(ALT), "client_seq": 1})
    assert r.status_code == 200 and r.json()["selected_option_id"] == _correct_id(ALT)
    both = c.post(_answer_url(aid), json={"question_id": ALT["id"], "arrangement": _alt_order(ALT),
                                          "selected_option_id": _correct_id(ALT), "client_seq": 2})
    assert both.status_code == 422


def test_save_after_check_is_409_and_check_reveals_accepted_orders():
    sb, aid, _ = _launch([ALT])
    engine.save_answer(sb, "u1", aid, ALT["id"], None, False, 1, 3, arrangement=_alt_order(ALT))
    checked = engine.check_answer(sb, "u1", aid, ALT["id"])
    assert checked["is_correct"] is True
    assert checked["accepted_orders"] == _record(ALT)["accepted_orders"]
    assert checked["correct_order"] == _record(ALT)["order"]
    with pytest.raises(engine.AnswerLockedError):
        engine.save_answer(sb, "u1", aid, ALT["id"], None, False, 2, 3, arrangement=_record(ALT)["order"])
    wrong_order = _frozen(ALT)["option_orders"][_wrong_option(ALT)]
    r = _client(sb).post(_answer_url(aid), json={"question_id": ALT["id"], "arrangement": wrong_order, "client_seq": 3})
    assert r.status_code == 409 and r.json()["detail"] == {"code": "answer_locked"}
    assert _row(sb, aid, ALT["id"])["selected_option_id"] == _correct_id(ALT)


def test_arrangement_save_is_owner_only():
    sb, aid, _ = _launch([ALT])
    r = _client(sb, user_id="someone-else").post(
        _answer_url(aid), json={"question_id": ALT["id"], "arrangement": _alt_order(ALT), "client_seq": 1})
    assert r.status_code == 404
    assert _row(sb, aid, ALT["id"]).get("selected_option_id") is None


def test_question_without_a_frozen_sequence_refuses_an_arrangement():
    """Mocks never freeze ``sequence``; nor does a Precise word item."""
    sb, aid, _ = _launch([PW, ALT])
    with pytest.raises(ValueError):
        engine.save_answer(sb, "u1", aid, PW["id"], None, False, 1, 3, arrangement=["P", "Q", "R"])
    assert _row(sb, aid, PW["id"]).get("selected_option_id") is None


def test_option_saves_write_exactly_what_they_did():
    """A click (and every mock save) never touches autosave_snapshot."""
    sb, aid, _ = _launch([ALT, PW])
    seen = []
    table = sb.table

    def spy(name):
        t = table(name)
        if name == "mock_attempt_responses":
            orig = t.update

            def update(payload):
                seen.append(dict(payload))
                return orig(payload)
            t.update = update
        return t
    sb.table = spy
    engine.save_answer(sb, "u1", aid, PW["id"], _correct_id(PW), False, 1, 3)
    engine.save_answer(sb, "u1", aid, ALT["id"], _wrong_option(ALT), False, 1, 3)
    assert seen and all(set(p) == {"selected_option_id", "numeric_answer", "is_marked_for_review", "is_visited",
                                   "time_spent_sec", "client_seq", "updated_at"} for p in seen)
