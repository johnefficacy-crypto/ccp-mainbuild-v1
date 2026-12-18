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
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import mock_engine as mock_engine_api
from app.core.auth import get_current_user
from app.study_os import mock_engine as engine
from app.study_os import sequence_order as so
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


def _unlisted_wrong(q):
    """A permutation that no option names and that is not accepted."""
    import itertools
    frozen = _frozen(q)
    taken = [list(o) for o in frozen["option_orders"].values()] + frozen["accepted_orders"]
    labels = [s["label"] for s in frozen["segments"]]
    return next(list(p) for p in itertools.permutations(labels) if list(p) not in taken)


def _as_pyq(sb, aid, qid):
    """Turn a frozen authored block into a PYQ-shaped one (no ``kind``, no
    ``accepted_orders``) — the FIX1 PYQ path."""
    row = _row(sb, aid, qid)
    seq = {k: v for k, v in row["question_snapshot"]["sequence"].items() if k not in ("kind", "accepted_orders")}
    row["question_snapshot"] = {**row["question_snapshot"], "sequence": seq}


# ── EWP-SW-2-FIX2: authored arrangements resolve only when the answer locks ──

@pytest.mark.parametrize("which", ["key", "wrong_option", "alternative", "unlisted_wrong"])
def test_authored_save_stores_only_the_arrangement_and_never_an_option(which):
    sb, aid, snaps = _launch([ALT])
    orders = snaps[ALT["id"]]["sequence"]["option_orders"]
    arrangement = {
        "key": orders[_correct_id(ALT)],
        "wrong_option": orders[_wrong_option(ALT)],
        "alternative": _alt_order(ALT),
        "unlisted_wrong": _unlisted_wrong(ALT),
    }[which]
    res = engine.save_answer(sb, "u1", aid, ALT["id"], None, False, 1, 7, arrangement=arrangement)
    assert res == {"ok": True, "idempotent": False}
    row = _row(sb, aid, ALT["id"])
    assert row["selected_option_id"] is None
    assert row["autosave_snapshot"] == {"response_meta": {"arrangement": arrangement}}
    again = engine.save_answer(sb, "u1", aid, ALT["id"], None, False, 1, 7, arrangement=arrangement)
    assert again == {"ok": True, "idempotent": True, "status": "already_recorded"}
    r = _client(sb).post(_answer_url(aid), json={"question_id": ALT["id"], "arrangement": arrangement, "client_seq": 2})
    assert r.status_code == 200 and r.json() == {"ok": True, "idempotent": False}
    # Before Check the attempt view carries the arrangement only.
    by = {q["question_id"]: q for q in engine.get_attempt(sb, "u1", aid)["questions"]}
    assert by[ALT["id"]]["arrangement"] == arrangement and by[ALT["id"]]["selected_option_id"] is None
    view = json.dumps(engine.get_attempt(sb, "u1", aid))
    assert "correct_option_id" not in view and "accepted_orders" not in view and "correct_order" not in view


def test_unlisted_wrong_order_saves_then_grades_wrong_at_check():
    sb, aid, _ = _launch([ALT])
    engine.save_answer(sb, "u1", aid, ALT["id"], None, False, 1, 3, arrangement=_unlisted_wrong(ALT))
    checked = engine.check_answer(sb, "u1", aid, ALT["id"])
    assert checked["is_correct"] is False and checked["selected_option_id"] is None
    assert checked["arrangement"] == _unlisted_wrong(ALT)
    assert checked["accepted_orders"] == _record(ALT)["accepted_orders"]
    engine.submit_attempt(sb, "u1", aid)
    q = engine.get_review(sb, "u1", aid)["questions"][0]
    assert q["is_correct"] is False and q["arrangement"] == _unlisted_wrong(ALT)
    assert _row(sb, aid, ALT["id"])["marks_awarded"] <= 0


def test_alternative_resolves_to_the_key_only_after_check():
    sb, aid, _ = _launch([ALT])
    engine.save_answer(sb, "u1", aid, ALT["id"], None, False, 1, 3, arrangement=_alt_order(ALT))
    assert _row(sb, aid, ALT["id"])["selected_option_id"] is None
    checked = engine.check_answer(sb, "u1", aid, ALT["id"])
    assert checked["is_correct"] is True
    assert checked["selected_option_id"] == checked["correct_option_id"] == _correct_id(ALT)
    assert _row(sb, aid, ALT["id"])["selected_option_id"] == _correct_id(ALT)
    # A repeat check (and a later submit) re-resolves nothing.
    assert engine.check_answer(sb, "u1", aid, ALT["id"])["selected_option_id"] == _correct_id(ALT)


def test_submit_without_check_resolves_and_grades():
    sb, aid, snaps = _launch([ALT, PLAIN, PW], presentation_mode=None)
    wrong = snaps[PLAIN["id"]]["sequence"]["option_orders"][_wrong_option(PLAIN)]
    engine.save_answer(sb, "u1", aid, ALT["id"], None, False, 1, 3, arrangement=_alt_order(ALT))
    engine.save_answer(sb, "u1", aid, PLAIN["id"], None, False, 1, 3, arrangement=wrong)
    engine.submit_attempt(sb, "u1", aid)
    assert _row(sb, aid, ALT["id"])["selected_option_id"] == _correct_id(ALT)
    assert _row(sb, aid, PLAIN["id"])["selected_option_id"] == _wrong_option(PLAIN)
    by = {q["question_id"]: q for q in engine.get_review(sb, "u1", aid)["questions"]}
    assert by[ALT["id"]]["is_correct"] is True and by[ALT["id"]]["arrangement"] == _alt_order(ALT)
    assert by[PLAIN["id"]]["is_correct"] is False
    assert by[PW["id"]]["is_correct"] is None  # unanswered stays skipped


def test_auto_submit_resolves_like_submit():
    sb, aid, _ = _launch([ALT], presentation_mode=None)
    engine.save_answer(sb, "u1", aid, ALT["id"], None, False, 1, 3, arrangement=_alt_order(ALT))
    engine.auto_submit_attempt(sb, aid)
    row = _row(sb, aid, ALT["id"])
    assert row["selected_option_id"] == _correct_id(ALT) and row["is_correct"] is True


def test_resolution_is_idempotent():
    sb, aid, _ = _launch([ALT])
    engine.save_answer(sb, "u1", aid, ALT["id"], None, False, 1, 3, arrangement=_alt_order(ALT))
    row = _row(sb, aid, ALT["id"])
    engine._resolve_authored_arrangement(sb, row)
    assert row["selected_option_id"] == _correct_id(ALT)
    # Already resolved: nothing is re-derived, even if the stored arrangement changed.
    row["autosave_snapshot"] = {"response_meta": {"arrangement": _unlisted_wrong(ALT)}}
    engine._resolve_authored_arrangement(sb, row)
    assert row["selected_option_id"] == _correct_id(ALT)
    # A PYQ / plain row is never touched.
    plain = {"id": "x", "selected_option_id": None, "question_snapshot": {"sequence": None},
             "autosave_snapshot": {"response_meta": {"arrangement": ["P"]}}}
    engine._resolve_authored_arrangement(sb, plain)
    assert plain["selected_option_id"] is None


@pytest.mark.parametrize("bad", [["P", "Q"], ["P", "P", "Q"], ["P", "Q", "Z"], ["P", "Q", "R", "S"]])
def test_malformed_authored_arrangement_is_422_invalid_arrangement(bad):
    sb, aid, _ = _launch([ALT])
    before = copy.deepcopy(_row(sb, aid, ALT["id"]))
    with pytest.raises(engine.InvalidArrangementError):
        engine.save_answer(sb, "u1", aid, ALT["id"], None, False, 1, 3, arrangement=bad)
    r = _client(sb).post(_answer_url(aid), json={"question_id": ALT["id"], "arrangement": bad, "client_seq": 2})
    assert r.status_code == 422 and r.json()["detail"] == {"code": "invalid_arrangement"}
    assert _row(sb, aid, ALT["id"]) == before


def test_pyq_sequence_keeps_fix1_behaviour():
    """A PYQ block resolves at save: exact option order -> that option (returned),
    any other order -> 422 order_not_in_choices; nothing deferred."""
    sb, aid, snaps = _launch([PLAIN])
    _as_pyq(sb, aid, PLAIN["id"])
    orders = snaps[PLAIN["id"]]["sequence"]["option_orders"]
    wrong = _wrong_option(PLAIN)
    res = engine.save_answer(sb, "u1", aid, PLAIN["id"], None, False, 1, 3, arrangement=orders[wrong])
    assert res == {"ok": True, "idempotent": False, "selected_option_id": wrong}
    assert _row(sb, aid, PLAIN["id"])["selected_option_id"] == wrong
    before = copy.deepcopy(_row(sb, aid, PLAIN["id"]))
    r = _client(sb).post(_answer_url(aid), json={"question_id": PLAIN["id"], "arrangement": _unlisted_wrong(PLAIN),
                                                 "client_seq": 2})
    assert r.status_code == 422 and r.json()["detail"] == {"code": "order_not_in_choices"}
    assert _row(sb, aid, PLAIN["id"]) == before
    out = {q["question_id"]: q for q in engine.get_attempt(sb, "u1", aid)["questions"]}
    assert "kind" not in out[PLAIN["id"]]["sequence"] and "arrangement" not in out[PLAIN["id"]]


def test_route_refuses_both_fields():
    sb, aid, _ = _launch([ALT])
    both = _client(sb).post(_answer_url(aid), json={"question_id": ALT["id"], "arrangement": _alt_order(ALT),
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


def test_roadmap_counts_a_saved_arrangement_as_answered():
    """P2 (EWP-SW-2-FIX2): an authored item holds only its arrangement until it
    locks, and one resolving to no option stays option-less; both count as
    practised on the roadmap, like any answered response."""
    from app.study_os.roadmap import _answered

    assert _answered({"selected_option_id": None, "snap_arrangement": ["Q", "P", "R"]})
    assert _answered({"selected_option_id": None,
                      "autosave_snapshot": {"response_meta": {"arrangement": ["Q", "P", "R"]}}})
    assert not _answered({"selected_option_id": None, "autosave_snapshot": {}})
    assert not _answered({"selected_option_id": None, "snap_arrangement": None})
