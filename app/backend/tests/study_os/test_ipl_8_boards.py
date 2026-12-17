"""IPL-8 — reasoning boards and the server board check.

Covers, per kind (board_seating, board_grid, syllogism, inequality_chain,
family_tree, direction_plot, code_map):
  * valid records pass; malformed ones and solution/clue and solution/MCQ-key
    cross-check failures are refused (the item stays a plain MCQ);
  * ``public`` carries no solution, verdict, tree, answer or map, proven by
    serialising ``get_attempt``;
  * ``reveal`` only from a check or review.
Board check: answers only the boolean; wrong board → false; ``assisted`` only
before a check (the set's unchecked questions too); timed / mock → 403; never
reads another question's record. Set-level freeze (P1): one board per set.
"""
from __future__ import annotations

import copy
import json

import pytest

from app.study_os import interaction_meta as im
from app.study_os import interaction_boards as ib
from app.study_os import mock_engine as svc
from app.study_os import pyq_practice
from tests.study_os.test_authored_pool_scope import SEBI, SUBJ_COST, T_COST, _authored, _db
from tests.study_os.test_ipl_2_check_route import INT, MCQ, SEQ, _client, _row, _save, _seed

PRIVATE_KEYS = ('"solution"', '"verdicts"', '"tree"', '"answer"', '"map"')


def _q(correct_text: str, others=("W", "X", "Y")) -> dict:
    texts = [correct_text, *others]
    return {"correct_option_id": "o0",
            "options": [{"id": f"o{i}", "option_text": t, "option_index": i} for i, t in enumerate(texts)]}


SEAT = {
    "kind": "board_seating", "layout": "circle", "seat_count": 6,
    "entities": ["A", "B", "C", "D", "E", "F"],
    "clues": [
        {"text": "A sits opposite D.", "rule": {"op": "opposite", "a": "A", "b": "D"}},
        {"text": "B sits immediately clockwise of A.", "rule": {"op": "offset", "a": "B", "b": "A", "by": 1}},
        {"text": "C sits next to B.", "rule": {"op": "adjacent", "a": "C", "b": "B"}},
        {"text": "E sits between D and F."},
    ],
    "solution": {"seats": {"A": 1, "B": 2, "C": 3, "D": 4, "E": 5, "F": 6}},
}
ROW = {
    "kind": "board_seating", "layout": "linear_one_side", "seat_count": 5,
    "entities": ["P", "Q", "R", "S", "T"],
    "clues": [{"text": "P sits at an end.", "rule": {"op": "end", "a": "P"}},
              {"text": "R is two to the right of P.", "rule": {"op": "offset", "a": "R", "b": "P", "by": 2}}],
    "solution": {"seats": {"P": 1, "Q": 2, "R": 3, "S": 4, "T": 5}},
    "asks": {"offset_from": "P", "by": 2},
}
GRID = {
    "kind": "board_grid", "rows": ["Asha", "Bina", "Chetan"],
    "attributes": [{"name": "City", "values": ["Delhi", "Pune", "Agra"], "one_to_one": True},
                   {"name": "Colour", "values": ["Red", "Blue"]}],
    "clues": [
        {"text": "Asha lives in Pune.", "rule": {"op": "is", "row": "Asha", "attr": "City", "value": "Pune"}},
        {"text": "Bina does not like Red.", "rule": {"op": "is_not", "row": "Bina", "attr": "Colour", "value": "Red"}},
        {"text": "Whoever lives in Delhi likes Red.",
         "rule": {"op": "link", "attr": "City", "value": "Delhi", "attr2": "Colour", "value2": "Red"}},
    ],
    "solution": {"Asha": {"City": "Pune", "Colour": "Blue"}, "Bina": {"City": "Agra", "Colour": "Blue"},
                 "Chetan": {"City": "Delhi", "Colour": "Red"}},
    "asks": {"attr": "City", "value": "Delhi"},
}
SYL = {
    "kind": "syllogism",
    "statements": [{"q": "all", "a": "A", "b": "B"}, {"q": "some", "a": "B", "b": "C"}],
    "conclusions": [{"q": "some", "a": "A", "b": "C"}, {"q": "some", "a": "B", "b": "A"},
                    {"q": "no", "a": "A", "b": "C"}],
    "verdicts": ["possible", "follows", "possible"],
}
INEQ = {
    "kind": "inequality_chain",
    "statements": [{"a": "A", "op": ">", "b": "B"}, {"a": "C", "op": "<=", "b": "B"}, {"a": "C", "op": "=", "b": "D"}],
    "conclusions": [{"a": "A", "op": ">", "b": "D"}, {"a": "B", "op": ">", "b": "D"}, {"a": "D", "op": "<=", "b": "B"}],
    "verdicts": ["follows", "does_not_follow", "follows"],
}
FAM = {
    "kind": "family_tree", "persons": ["P", "Q", "R", "S"],
    "statements": ["P is the husband of Q.", "R is the son of P.", "S is the daughter of R."],
    "tree": {"parents": [{"parent": "P", "child": "R"}, {"parent": "R", "child": "S"}],
             "spouses": [["P", "Q"]], "genders": {"P": "M", "Q": "F", "R": "M", "S": "F"}},
    "asks": {"a": "Q", "b": "S"},
}
DIR = {
    "kind": "direction_plot", "start_facing": "N",
    "moves": [{"turn": "none", "distance": 3, "text": "Walks 3 m ahead."},
              {"turn": "right", "distance": 4, "text": "Turns right, walks 4 m."}],
    "answer": {"x": 4, "y": 3, "distance": 5, "direction": "NE"},
    "asks": "distance",
}
CODE_W = {
    "kind": "code_map", "unit": "word",
    "pairs": [{"plain": "sky is blue", "code": "ta na pa"}, {"plain": "blue is good", "code": "na pa ri"}],
    "map": {"sky": "ta", "is": "na", "blue": "pa", "good": "ri"},
    "asks": {"plain": "good"},
}
CODE_L = {"kind": "code_map", "unit": "letter", "pairs": [{"plain": "CAT", "code": "DBU"}],
          "map": {"C": "D", "A": "B", "T": "U"}, "asks": {"plain": "TAC"}}

VALID = [
    (SEAT, _q("Option")), (ROW, _q("R")), (GRID, _q("Chetan")), (SYL, _q("x")), (INEQ, _q("x")),
    (FAM, _q("Grandmother")), (DIR, _q("5 m")), (CODE_W, _q("ri")), (CODE_L, _q("UBD")),
]


def _with(rec, **patch):
    out = copy.deepcopy(rec)
    for k, v in patch.items():
        if v is None:
            out.pop(k, None)
        else:
            out[k] = v
    return out


# ── validators ───────────────────────────────────────────────────────────────

@pytest.mark.parametrize("rec,q", VALID, ids=[r["kind"] + str(i) for i, (r, _q2) in enumerate(VALID)])
def test_valid_records_pass(rec, q):
    assert im.shape_error(rec) is None
    assert im.validate(rec, q)
    frozen = im.freeze(rec, q)
    assert frozen and frozen["kind"] == rec["kind"]
    pub = json.dumps(im.public(frozen))
    for key in PRIVATE_KEYS:
        assert key not in pub, (rec["kind"], key)
    assert im.reveal(frozen)["kind"] == rec["kind"]


SHAPE_BAD = [
    _with(SEAT, layout="hexagon"),
    _with(SEAT, seat_count=13),
    _with(SEAT, entities=["A", "a", "C", "D", "E", "F"]),
    _with(SEAT, solution={"seats": {"A": 1, "B": 1, "C": 3, "D": 4, "E": 5, "F": 6}}),
    _with(SEAT, solution={"seats": {"A": 1, "B": 2}}),
    _with(SEAT, solution={"seats": {"A": 1, "B": 2, "C": 3, "D": 4, "E": 5, "F": 7}}),
    _with(SEAT, facing=True),  # facing puzzle without facing in the solution
    _with(SEAT, clues=[{"text": "x", "rule": {"op": "teleport", "a": "A"}}]),
    _with(SEAT, extra=1),
    _with(_with(SEAT, layout="square"), seat_count=6),
    _with(GRID, rows=["Asha"]),
    _with(GRID, attributes=[{"name": "City", "values": ["Delhi"]}]),
    _with(GRID, solution={"Asha": {"City": "Pune", "Colour": "Blue"}}),
    _with(GRID, solution={"Asha": {"City": "Mars", "Colour": "Blue"}, "Bina": {"City": "Agra", "Colour": "Blue"},
                          "Chetan": {"City": "Delhi", "Colour": "Red"}}),
    _with(SYL, verdicts=["follows"]),
    _with(SYL, statements=[{"q": "most", "a": "A", "b": "B"}]),
    _with(SYL, conclusions=[{"q": "some", "a": "A", "b": "Z"}]),
    _with(SYL, statements=[{"q": "all", "a": t, "b": u} for t, u in ("AB", "BC", "CD", "DE")],
          conclusions=[{"q": "all", "a": "A", "b": "E"}], verdicts=["follows"]),  # 5 terms
    _with(INEQ, statements=[{"a": "A", "op": "≠", "b": "B"}]),
    _with(INEQ, verdicts=["maybe", "follows", "follows"]),
    _with(FAM, persons=["P"]),
    _with(FAM, tree={"parents": [{"parent": "P", "child": "Z"}]}),
    _with(FAM, tree={}),
    _with(DIR, start_facing=None),  # a turn with no starting heading
    _with(DIR, moves=[{"dir": "N", "turn": "left", "distance": 3}]),
    _with(DIR, moves=[{"dir": "N", "distance": 0}]),
    _with(CODE_W, unit="sound"),
    _with(CODE_L, map={"CA": "D"}),
]


@pytest.mark.parametrize("rec", SHAPE_BAD)
def test_malformed_records_refused(rec):
    assert im.shape_error(rec) is not None
    assert im.freeze(rec, _q("x")) is None


CROSS_BAD = [
    # solution breaks a machine clue
    (_with(SEAT, solution={"seats": {"A": 1, "B": 6, "C": 5, "D": 4, "E": 3, "F": 2}}), _q("x")),
    (_with(ROW, solution={"seats": {"P": 2, "Q": 1, "R": 4, "S": 3, "T": 5}}, asks=None), _q("x")),
    (_with(GRID, solution={"Asha": {"City": "Pune", "Colour": "Blue"}, "Bina": {"City": "Delhi", "Colour": "Blue"},
                           "Chetan": {"City": "Agra", "Colour": "Red"}}, asks=None), _q("x")),
    # solution disagrees with the MCQ key
    (ROW, _q("Q")), (GRID, _q("Asha")), (FAM, _q("Aunt")), (DIR, _q("7 m")),
    (CODE_W, _q("pa")), (CODE_L, _q("UDB")),
    # verdicts disagree with the logic
    (_with(SYL, verdicts=["follows", "follows", "possible"]), _q("x")),
    (_with(INEQ, verdicts=["follows", "follows", "follows"]), _q("x")),
    # inconsistent premises
    (_with(SYL, statements=[{"q": "all", "a": "A", "b": "B"}, {"q": "no", "a": "A", "b": "B"}],
           conclusions=[{"q": "some", "a": "A", "b": "B"}], verdicts=["follows"]), _q("x")),
    (_with(INEQ, statements=[{"a": "A", "op": ">", "b": "B"}, {"a": "B", "op": ">", "b": "A"}],
           conclusions=[{"a": "A", "op": ">", "b": "B"}], verdicts=["follows"]), _q("x")),
    # answer disagrees with the moves / pairs / tree
    (_with(DIR, answer={"x": 3, "y": 4, "distance": 5, "direction": "NE"}, asks=None), _q("x")),
    (_with(CODE_W, map={"sky": "ta", "is": "ri", "blue": "pa", "good": "na"}, asks=None), _q("x")),
    (_with(FAM, tree={"parents": [{"parent": "P", "child": "R"}, {"parent": "R", "child": "P"}]}, asks=None), _q("x")),
]


@pytest.mark.parametrize("rec,q", CROSS_BAD)
def test_cross_check_failures_refused(rec, q):
    assert im.shape_error(rec) is None
    assert not im.validate(rec, q)
    assert im.cross_check_error(rec, q) is not None
    assert im.freeze(rec, q) is None


def test_logic_helpers():
    assert ib._syllogism_verdicts(ib._syllogism_key(SYL)) == ("possible", "follows", "possible")
    assert ib.ineq_chain(INEQ["statements"]) == ["A", ">", "B", ">=", "C", "=", "D"]
    assert ib.plot("N", DIR["moves"]) == (4.0, 3.0)
    assert ib.bearing(0, -2) == "S" and ib.bearing(0, 0) is None
    fam = ib._Family(FAM["tree"], FAM["persons"])
    assert fam.relation("P", "S") == "grandfather"
    assert fam.relation("S", "Q") == "granddaughter"
    assert fam.relation("Q", "R") == "mother"


# ── board compare ────────────────────────────────────────────────────────────

def _frozen(rec):
    return im.freeze(rec, _q("Chetan" if rec["kind"] == "board_grid" else "R"))


def test_seating_board_compare():
    f = _frozen(SEAT)
    exact = {"seats": {str(s): e for e, s in SEAT["solution"]["seats"].items()}}
    rotated = {"seats": {str((s + 1) % 6 + 1): e for e, s in SEAT["solution"]["seats"].items()}}
    mirrored = {"seats": {str((-s) % 6 + 1): e for e, s in SEAT["solution"]["seats"].items()}}
    assert im.board_check(f, exact) is True
    assert im.board_check(f, rotated) is True          # an unanchored circle
    assert im.board_check(f, mirrored) is False
    assert im.board_check(f, {"seats": {"1": "A"}}) is False  # incomplete
    assert im.board_check(f, {"seats": {"1": "A", "2": "A"}}) is None
    assert im.board_check(f, {"seats": {"9": "A"}}) is None
    assert im.board_check(f, ["A"]) is None
    row = _frozen(ROW)
    shifted = {"seats": {str(s % 5 + 1): e for e, s in ROW["solution"]["seats"].items()}}
    assert im.board_check(row, shifted) is False         # a row is anchored


def test_seating_facing_compare():
    rec = _with(SEAT, facing=True, solution={"seats": SEAT["solution"]["seats"],
                                             "facing": {e: "in" for e in "ABCDEF"} | {"F": "out"}})
    f = im.freeze(rec, _q("x"))
    seats = {str(s): e for e, s in SEAT["solution"]["seats"].items()}
    good = {"seats": seats, "facing": {e: "in" for e in "ABCDEF"} | {"F": "out"}}
    assert im.board_check(f, good) is True
    assert im.board_check(f, {"seats": seats, "facing": {e: "in" for e in "ABCDEF"}}) is False
    assert im.public(f)["facing_values"] == ["in", "out"]


def test_grid_board_compare():
    f = _frozen(GRID)
    full = {row: {a: {v: "yes"} for a, v in cells.items()} for row, cells in GRID["solution"].items()}
    assert im.board_check(f, full) is True
    crossed = copy.deepcopy(full)
    crossed["Asha"]["City"]["Delhi"] = "no"
    assert im.board_check(f, crossed) is True
    wrong = copy.deepcopy(full)
    wrong["Asha"]["City"] = {"Agra": "yes"}
    assert im.board_check(f, wrong) is False
    two = copy.deepcopy(full)
    two["Asha"]["City"]["Agra"] = "yes"
    assert im.board_check(f, two) is False
    partial = {"Asha": full["Asha"]}
    assert im.board_check(f, partial) is False
    assert im.board_check(f, {"Zed": {}}) is None
    assert im.board_check(f, {"Asha": {"City": {"Pune": "maybe"}}}) is None


def test_board_check_only_for_board_kinds():
    assert im.board_check(im.freeze(SYL, _q("x")), {}) is None
    assert im.board_check(None, {}) is None


# ── service + route ──────────────────────────────────────────────────────────

def _install(sb, aid, qid, rec, set_key=None):
    row = _row(sb, aid, qid)
    snap = row["question_snapshot"]
    frozen = im.freeze(rec, {"correct_option_id": None, "options": []} if rec.get("asks") is None else snap)
    assert frozen is not None
    snap["interaction"] = frozen
    if set_key:
        snap["stimulus_set_key"] = set_key


def _set_seed(presentation_mode="practise", runtime_mode="interactive_practice"):
    sb, aid = _seed(presentation_mode=presentation_mode, runtime_mode=runtime_mode)
    _install(sb, aid, MCQ, SEAT, set_key="stimulus_group:S")
    _row(sb, aid, INT)["question_snapshot"]["stimulus_set_key"] = "stimulus_group:S"
    return sb, aid


def _url(aid, qid):
    return f"/api/study/mocks/attempts/{aid}/questions/{qid}/board-check"


EXACT = {"seats": {str(s): e for e, s in SEAT["solution"]["seats"].items()}}


def test_board_check_answers_only_the_boolean():
    sb, aid = _set_seed()
    c = _client(sb)
    r = c.post(_url(aid, MCQ), json={"board": EXACT})
    assert r.status_code == 200 and r.json() == {"complete_and_correct": True}
    wrong = {"seats": {"1": "B", "2": "A", "3": "C", "4": "D", "5": "E", "6": "F"}}
    r = c.post(_url(aid, MCQ), json={"board": wrong})
    assert r.status_code == 200 and r.json() == {"complete_and_correct": False}


def test_board_check_sets_assisted_on_the_set_before_check_only():
    sb, aid = _set_seed()
    _save(sb, aid, INT, numeric=42)
    svc.check_answer(sb, "user-1", aid, INT)
    _row(sb, aid, INT)["assisted"] = False
    assert _client(sb).post(_url(aid, MCQ), json={"board": EXACT}).status_code == 200
    assert _row(sb, aid, MCQ)["assisted"] is True        # the board's question, unchecked
    assert _row(sb, aid, INT)["assisted"] is False       # same set, already checked
    assert _row(sb, aid, SEQ).get("assisted") in (None, False)  # not in the set


def test_board_check_after_check_leaves_assisted():
    sb, aid = _set_seed()
    _save(sb, aid, MCQ, f"{MCQ}-o1")
    svc.check_answer(sb, "user-1", aid, MCQ)
    _row(sb, aid, MCQ)["assisted"] = False
    _row(sb, aid, INT)["checked_at"] = "2026-12-17T00:00:00Z"
    assert _client(sb).post(_url(aid, MCQ), json={"board": EXACT}).json() == {"complete_and_correct": True}
    assert _row(sb, aid, MCQ)["assisted"] is False


@pytest.mark.parametrize("runtime,presentation", [
    ("interactive_practice", "timed"), (None, None), (None, "practise"),
])
def test_board_check_refused_outside_learn_and_practise(runtime, presentation):
    sb, aid = _set_seed(presentation_mode=presentation, runtime_mode=runtime)
    r = _client(sb).post(_url(aid, MCQ), json={"board": EXACT})
    assert r.status_code == 403 and r.json()["detail"] == {"code": "board_check_not_available"}
    assert _row(sb, aid, MCQ).get("assisted") in (None, False)


def test_board_check_refusals():
    sb, aid = _set_seed()
    c = _client(sb)
    assert c.post(_url(aid, "q-missing"), json={"board": EXACT}).status_code == 404
    assert _client(sb, user_id="user-2").post(_url(aid, MCQ), json={"board": EXACT}).status_code == 404
    r = c.post(_url(aid, SEQ), json={"board": EXACT})
    assert r.status_code == 404 and r.json()["detail"] == {"code": "no_board"}
    r = c.post(_url(aid, MCQ), json={"board": {"seats": {"1": "Zed"}}})
    assert r.status_code == 422 and r.json()["detail"] == {"code": "invalid_board"}
    assert _row(sb, aid, MCQ).get("assisted") in (None, False)
    svc.submit_attempt(sb, "user-1", aid)
    r = c.post(_url(aid, MCQ), json={"board": EXACT})
    assert r.status_code == 409 and r.json()["detail"] == {"code": "not_in_progress"}


def test_board_check_never_reads_another_questions_record():
    sb, aid = _set_seed()
    _install(sb, aid, SEQ, SYL)  # another record, elsewhere in the attempt
    reads: list[tuple] = []
    real = sb.table

    def spy(name):
        q = real(name)
        if name != "mock_attempt_responses":
            return q
        orig_select, orig_exec = q.select, q.execute

        def select(*a, **k):
            q._cols = a[0] if a else "*"
            return orig_select(*a, **k)

        def execute():
            if getattr(q, "_pending_update", None) is None:
                reads.append((getattr(q, "_cols", "*"), list(q.filters)))
            return orig_exec()

        q.select, q.execute = select, execute
        return q

    sb.table = spy
    svc.board_check(sb, "user-1", aid, MCQ, EXACT)
    assert reads
    for cols, filters in reads:
        own = ("question_id", "eq", MCQ) in filters
        assert own or ("question_snapshot" not in cols and cols != "*"), (cols, filters)


# ── get_attempt / check / review ─────────────────────────────────────────────

ALL_RECORDS = [SEAT, GRID, SYL, INEQ, FAM, DIR, CODE_W]


@pytest.mark.parametrize("rec", ALL_RECORDS, ids=lambda r: r["kind"])
def test_get_attempt_never_serialises_private_keys(rec):
    sb, aid = _seed()
    _install(sb, aid, MCQ, _with(rec, asks=None))
    out = svc.get_attempt(sb, "user-1", aid)
    blob = json.dumps(out, default=str)
    for key in PRIVATE_KEYS:
        assert key not in blob, key
    q = next(x for x in out["questions"] if x["question_id"] == MCQ)
    assert q["interaction"]["kind"] == rec["kind"]


@pytest.mark.parametrize("rec", [SYL, INEQ, FAM, DIR, CODE_W], ids=lambda r: r["kind"])
def test_item_tool_reveal_after_check_and_in_review(rec):
    sb, aid = _seed()
    _install(sb, aid, MCQ, _with(rec, asks=None))
    _save(sb, aid, MCQ, f"{MCQ}-o2")
    out = svc.check_answer(sb, "user-1", aid, MCQ)
    assert out["interaction_reveal"]["kind"] == rec["kind"]
    assert "interaction" not in out["question_snapshot"]
    svc.submit_attempt(sb, "user-1", aid)
    review = svc.get_review(sb, "user-1", aid)
    rq = next(x for x in review["questions"] if x["question_id"] == MCQ)
    assert rq["interaction_reveal"]["kind"] == rec["kind"]


def test_set_board_reveal_waits_for_the_whole_set():
    sb, aid = _set_seed()
    _save(sb, aid, MCQ, f"{MCQ}-o1")
    first = svc.check_answer(sb, "user-1", aid, MCQ)
    assert "interaction_reveal" not in first
    assert '"solution"' not in json.dumps(first, default=str)
    _save(sb, aid, INT, numeric=42, seq=2)
    svc.check_answer(sb, "user-1", aid, INT)
    again = svc.check_answer(sb, "user-1", aid, MCQ)
    assert again["interaction_reveal"]["solution"]["seats"]["A"] == 1


def test_unknown_or_invalid_record_is_plain_mcq():
    sb, aid = _seed()
    _row(sb, aid, MCQ)["question_snapshot"]["interaction"] = {"kind": "board_cube", "x": 1}
    q = next(x for x in svc.get_attempt(sb, "user-1", aid)["questions"] if x["question_id"] == MCQ)
    assert "interaction" not in q


# ── P1: one board per set at launch ──────────────────────────────────────────

def test_launch_freezes_one_board_per_set():
    rec = _with(SEAT, asks=None)
    bank = [
        _authored("a-case-1", T_COST, SUBJ_COST, group="CASE", metadata={"stimulus_group": "CASE", "interaction": rec}),
        _authored("a-case-2", T_COST, SUBJ_COST, group="CASE", metadata={"stimulus_group": "CASE", "interaction": rec}),
        _authored("a-solo", T_COST, SUBJ_COST, metadata={"interaction": _with(SYL)}),
    ]
    sb = _db(bank)
    res = pyq_practice.start_pyq_practice(sb, user_id="u1", mode="topic", target_id=T_COST, exam_id=SEBI,
                                          presentation_mode="practise")
    assert res["outcome"] == "ready"
    aid = res["attempt_id"]
    rows = {r["question_id"]: r for r in sb.db["mock_attempt_responses"] if r["attempt_id"] == aid}
    boards = [q for q, r in rows.items() if (r["question_snapshot"].get("interaction") or {}).get("kind") == "board_seating"]
    assert len(boards) == 1
    lead = boards[0]
    assert rows[lead]["question_snapshot"]["stimulus_set_key"] == "stimulus_group:CASE"
    assert rows["a-solo"]["question_snapshot"]["interaction"]["kind"] == "syllogism"
    blob = json.dumps(svc.get_attempt(sb, "u1", aid), default=str)
    for key in PRIVATE_KEYS:
        assert key not in blob
