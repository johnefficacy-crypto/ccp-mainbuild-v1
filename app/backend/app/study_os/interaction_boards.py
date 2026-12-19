"""Reasoning boards: interaction kinds for IPL-8 (INV-IPL-01 §Q4 P3, P4/P13, P10, P15–P18).

Each kind is registered in :data:`app.study_os.interaction_meta.KINDS` and
follows its contract (IPL-d): ``shape`` checks the record on its own, ``cross``
checks it against the question's MCQ key, ``freeze`` copies the private block
into the snapshot, ``public`` is the pre-check view (never a solution, verdict
or keyed field) and ``reveal`` the keyed view (after a check, or in review).

Boards are thinking tools: the question still grades on its MCQ key.

* ``board_seating`` (P3) and ``board_grid`` (P10) carry a private ``solution``.
  The learner's board is compared on the server (:func:`board_matches`), which
  answers one boolean: complete and correct, or not. Never which cell, never a
  count. A board belongs to a set: it is frozen once, on the first question of
  the set that carries one (``pyq_practice._freeze_interactive``).
* ``syllogism`` (P4/P13) and ``inequality_chain`` (P15) carry verdicts the
  validator recomputes from the statements; a record whose verdicts disagree
  with the logic is refused.
* ``family_tree`` (P16), ``direction_plot`` (P17) and ``code_map`` (P18)
  carry a private answer the validator checks against the public statements
  where that is machine-checkable, and against the MCQ key when the record
  says which fact the question asks (``asks``).

Stdlib only. No import from :mod:`interaction_meta` (it imports this module).
"""
from __future__ import annotations

import json
import math
import re
from functools import lru_cache
from typing import Any

_WS = re.compile(r"\s+")

NAME_MAX = 40
CLUE_TEXT_MAX = 300
CLUES_MAX = 20


def _norm(text: Any) -> str:
    return _WS.sub(" ", str(text or "")).strip().strip(".,;:!?\"'()[]").strip().casefold()


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _is_num(v: Any) -> bool:
    return (isinstance(v, (int, float)) and not isinstance(v, bool)) and math.isfinite(v)


def _name(v: Any, max_len: int = NAME_MAX) -> bool:
    return isinstance(v, str) and bool(v.strip()) and len(v.strip()) <= max_len


def _unique_names(values: Any, lo: int, hi: int) -> bool:
    if not isinstance(values, list) or not (lo <= len(values) <= hi):
        return False
    if not all(_name(v) for v in values):
        return False
    normed = [_norm(v) for v in values]
    return len(set(normed)) == len(normed)


def _options(q: dict | None) -> list[dict]:
    return [o for o in ((q or {}).get("options") or []) if isinstance(o, dict)]


def _correct_text(q: dict | None) -> str | None:
    cid = (q or {}).get("correct_option_id")
    if cid is None:
        return None
    opt = next((o for o in _options(q) if str(o.get("id")) == str(cid)), None)
    return None if opt is None else str(opt.get("option_text") or "")


_NUM = re.compile(r"(\d+(?:\.\d+)?)\s*(?:√|sqrt\s*)\s*(\d+(?:\.\d+)?)|(\d+(?:\.\d+)?)")


def _first_number(text: str) -> float | None:
    """First number in an option's text; ``5√2`` reads as 5·√2."""
    m = _NUM.search(text or "")
    if not m:
        return None
    if m.group(1):
        return float(m.group(1)) * math.sqrt(float(m.group(2)))
    return float(m.group(3))


def _clues(value: Any, rule_ok) -> bool:
    """A clue list: 1..20 of ``{text, rule?}``; a rule must pass ``rule_ok``."""
    if not isinstance(value, list) or not (1 <= len(value) <= CLUES_MAX):
        return False
    for c in value:
        if not isinstance(c, dict) or not set(c) <= {"text", "rule"} or not _name(c.get("text"), CLUE_TEXT_MAX):
            return False
        if "rule" in c and not (isinstance(c["rule"], dict) and rule_ok(c["rule"])):
            return False
    return True


def _clue_texts(clues: list[dict]) -> list[str]:
    return [c["text"].strip() for c in clues]


def _rules(clues: list[dict]) -> list[dict]:
    return [c["rule"] for c in clues if "rule" in c]


# ════════════════════════════════════════════════════════════ board_seating (P3)

LAYOUTS = ("linear_one_side", "linear_two_side", "circle", "square")
SEATS_MAX = 12
_FACING = {
    "linear_one_side": {"north", "south"},
    "linear_two_side": {"north", "south"},
    "circle": {"in", "out"},
    "square": {"in", "out"},
}
_SEAT_RULE_OPS = {
    "at": {"a", "seat"},
    "adjacent": {"a", "b"},
    "not_adjacent": {"a", "b"},
    "offset": {"a", "b", "by"},
    "opposite": {"a", "b"},
    "end": {"a"},
    "faces": {"a", "dir"},
}


def _seat_count_ok(layout: str, n: Any, entities: int) -> bool:
    if not _is_int(n) or not (max(entities, 2) <= n <= SEATS_MAX):
        return False
    if layout == "linear_two_side":
        return n % 2 == 0
    if layout == "square":
        return n in (4, 8)
    if layout == "circle":
        return n >= 3
    return True


class _Seats:
    """Seat arithmetic for one layout. Seats are 1..n: a row left to right; two
    rows of n/2 (seat i faces seat i + n/2); a circle or square clockwise."""

    def __init__(self, layout: str, n: int):
        self.layout, self.n = layout, n
        self.wrap = layout in ("circle", "square")

    def row(self, s: int) -> int:
        return 0 if self.layout != "linear_two_side" or s <= self.n // 2 else 1

    def index(self, s: int) -> int:
        return s - 1 if self.row(s) == 0 else s - 1 - self.n // 2

    def row_len(self) -> int:
        return self.n // 2 if self.layout == "linear_two_side" else self.n

    def offset(self, a: int, b: int) -> int | None:
        """``a - b`` along the row / around the ring, or None across rows."""
        if self.row(a) != self.row(b):
            return None
        d = self.index(a) - self.index(b)
        return d % self.n if self.wrap else d

    def adjacent(self, a: int, b: int) -> bool:
        d = self.offset(a, b)
        if d is None:
            return False
        return d in (1, self.n - 1) if self.wrap else abs(d) == 1

    def opposite(self, a: int, b: int) -> bool | None:
        if self.layout == "linear_one_side":
            return None
        if self.layout == "linear_two_side":
            half = self.n // 2
            return abs(a - b) == half
        return self.n % 2 == 0 and (a - b) % self.n == self.n // 2

    def is_end(self, s: int) -> bool | None:
        if self.wrap:
            return None
        return self.index(s) in (0, self.row_len() - 1)

    def shift(self, s: int, by: int) -> int | None:
        """The seat ``by`` places from ``s`` in its row/ring, or None off the end."""
        if self.wrap:
            return (s - 1 + by) % self.n + 1
        i = self.index(s) + by
        if not (0 <= i < self.row_len()):
            return None
        return i + 1 + (self.n // 2 if self.row(s) == 1 else 0)


def _seating_rule_shape(rule: dict) -> bool:
    op = rule.get("op")
    want = _SEAT_RULE_OPS.get(op) if isinstance(op, str) else None
    if want is None or set(rule) != want | {"op"}:
        return False
    if not _name(rule["a"]) or ("b" in want and not _name(rule["b"])):
        return False
    if op == "at":
        return _is_int(rule["seat"])
    if op == "offset":
        return _is_int(rule["by"]) and rule["by"] != 0
    if op == "faces":
        return isinstance(rule["dir"], str)
    return True


def _entity_lookup(entities: list[str]) -> dict[str, str]:
    return {_norm(e): e.strip() for e in entities}


def _seating_shape(r: dict) -> bool:
    layout = r.get("layout")
    if layout not in LAYOUTS:
        return False
    ents = r.get("entities")
    if not _unique_names(ents, 2, SEATS_MAX):
        return False
    n = r.get("seat_count")
    if not _seat_count_ok(layout, n, len(ents)):
        return False
    for flag in ("facing", "anchored"):
        if flag in r and not isinstance(r[flag], bool):
            return False
    if not _clues(r.get("clues"), _seating_rule_shape):
        return False
    sol = r.get("solution")
    if not isinstance(sol, dict) or not set(sol) <= {"seats", "facing"} or not isinstance(sol.get("seats"), dict):
        return False
    look = _entity_lookup(ents)
    seats = {}
    for e, s in sol["seats"].items():
        if _norm(e) not in look or not _is_int(s) or not (1 <= s <= n):
            return False
        seats[look[_norm(e)]] = s
    if len(seats) != len(ents) or len(set(seats.values())) != len(ents):
        return False
    if r.get("facing"):
        fac = sol.get("facing")
        if not isinstance(fac, dict) or {_norm(e) for e in fac} != set(look):
            return False
        if not all(v in _FACING[layout] for v in fac.values()):
            return False
    elif "facing" in sol:
        return False
    if "asks" in r:
        a = r["asks"]
        if not isinstance(a, dict) or len(a) not in (1, 2):
            return False
        if set(a) == {"seat_of"}:
            return _norm(a["seat_of"]) in look
        if set(a) == {"at_seat"}:
            return _is_int(a["at_seat"]) and 1 <= a["at_seat"] <= n
        if set(a) == {"offset_from", "by"}:
            return _norm(a["offset_from"]) in look and _is_int(a["by"]) and a["by"] != 0
        return False
    return True


def _seating_solution(r: dict) -> tuple[dict[str, int], dict[str, str]]:
    look = _entity_lookup(r["entities"])
    seats = {look[_norm(e)]: s for e, s in r["solution"]["seats"].items()}
    facing = {look[_norm(e)]: v for e, v in (r["solution"].get("facing") or {}).items()}
    return seats, facing


def _seating_rule_holds(rule: dict, geo: _Seats, seats: dict[str, int], facing: dict[str, str], look) -> bool:
    a = look.get(_norm(rule["a"]))
    b = look.get(_norm(rule.get("b"))) if "b" in rule else None
    if a is None or ("b" in rule and (b is None or a == b)):
        return False
    op = rule["op"]
    if op == "at":
        return seats[a] == rule["seat"]
    if op == "adjacent":
        return geo.adjacent(seats[a], seats[b])
    if op == "not_adjacent":
        return not geo.adjacent(seats[a], seats[b])
    if op == "offset":
        d = geo.offset(seats[a], seats[b])
        return d is not None and d == (rule["by"] % geo.n if geo.wrap else rule["by"])
    if op == "opposite":
        return geo.opposite(seats[a], seats[b]) is True
    if op == "end":
        return geo.is_end(seats[a]) is True
    if op == "faces":
        return facing.get(a) == rule["dir"]
    return False


def _seating_cross(r: dict, q: dict) -> bool:
    geo = _Seats(r["layout"], r["seat_count"])
    seats, facing = _seating_solution(r)
    look = _entity_lookup(r["entities"])
    if not all(_seating_rule_holds(rule, geo, seats, facing, look) for rule in _rules(r["clues"])):
        return False
    asks = r.get("asks")
    if not asks:
        return True
    correct = _correct_text(q)
    if correct is None:
        return False
    by_seat = {s: e for e, s in seats.items()}
    if "seat_of" in asks:
        num = _first_number(correct)
        return num is not None and num == seats[look[_norm(asks["seat_of"])]]
    if "at_seat" in asks:
        who = by_seat.get(asks["at_seat"])
        return who is not None and _norm(who) == _norm(correct)
    target = geo.shift(seats[look[_norm(asks["offset_from"])]], asks["by"])
    who = by_seat.get(target) if target is not None else None
    return who is not None and _norm(who) == _norm(correct)


def _seating_freeze(r: dict, q: dict) -> dict:
    seats, facing = _seating_solution(r)
    out = {
        "kind": "board_seating",
        "layout": r["layout"],
        "seat_count": r["seat_count"],
        "entities": [e.strip() for e in r["entities"]],
        "clues": _clue_texts(r["clues"]),
        "facing": bool(r.get("facing")),
        "anchored": bool(r.get("anchored")) or r["layout"] not in ("circle", "square"),
        "solution": {"seats": seats, **({"facing": facing} if r.get("facing") else {})},
    }
    return out


def _seating_public(f: dict) -> dict:
    return {
        "kind": "board_seating",
        "layout": f["layout"],
        "seat_count": f["seat_count"],
        "entities": list(f["entities"]),
        "clues": list(f["clues"]),
        "facing": bool(f["facing"]),
        "facing_values": sorted(_FACING[f["layout"]]) if f["facing"] else [],
    }


def _seating_reveal(f: dict) -> dict:
    sol = f["solution"]
    return {
        **_seating_public(f),
        "solution": {"seats": dict(sol["seats"]), **({"facing": dict(sol["facing"])} if "facing" in sol else {})},
    }


def _seating_board_matches(f: dict, board: Any) -> bool | None:
    """True iff the learner placed every entity (and facing, when the puzzle
    has it) as the solution does. A circle or square that is not anchored
    accepts any rotation (a square by whole sides). None: malformed board."""
    if not isinstance(board, dict) or not set(board) <= {"seats", "facing"}:
        return None
    raw = board.get("seats")
    if not isinstance(raw, dict) or len(raw) > f["seat_count"]:
        return None
    look = _entity_lookup(f["entities"])
    placed: dict[str, int] = {}
    for s, e in raw.items():
        try:
            seat = int(s)
        except (TypeError, ValueError):
            return None
        if not (1 <= seat <= f["seat_count"]) or not isinstance(e, str) or _norm(e) not in look:
            return None
        ent = look[_norm(e)]
        if ent in placed:
            return None
        placed[ent] = seat
    facing_in = board.get("facing") or {}
    if not isinstance(facing_in, dict) or len(facing_in) > len(look):
        return None
    facing: dict[str, str] = {}
    for e, v in facing_in.items():
        if not isinstance(e, str) or _norm(e) not in look or not isinstance(v, str):
            return None
        facing[look[_norm(e)]] = v

    sol = f["solution"]["seats"]
    if set(placed) != set(sol):
        return False
    if f["facing"] and facing != f["solution"].get("facing", {}):
        return False
    n = f["seat_count"]
    if f["anchored"]:
        return placed == sol
    step = n // 4 if f["layout"] == "square" else 1
    return any(
        all((sol[e] - 1 + k) % n + 1 == placed[e] for e in sol)
        for k in range(0, n, step)
    )


# ═══════════════════════════════════════════════════════════════ board_grid (P10)

GRID_ROWS_MAX = 6
GRID_VALUES_MAX = 6
GRID_ATTRS_MAX = 3
_GRID_RULE_OPS = {
    "is": {"row", "attr", "value"},
    "is_not": {"row", "attr", "value"},
    "same": {"a", "b", "attr"},
    "different": {"a", "b", "attr"},
    "link": {"attr", "value", "attr2", "value2"},
}


def _grid_rule_shape(rule: dict) -> bool:
    op = rule.get("op")
    want = _GRID_RULE_OPS.get(op) if isinstance(op, str) else None
    return want is not None and set(rule) == want | {"op"} and all(_name(rule[k]) for k in want)


class _Grid:
    def __init__(self, r: dict):
        self.rows = {_norm(x): x.strip() for x in r["rows"]}
        self.attrs = {}
        for a in r["attributes"]:
            self.attrs[_norm(a["name"])] = (a["name"].strip(), {_norm(v): v.strip() for v in a["values"]})

    def row(self, x: Any) -> str | None:
        return self.rows.get(_norm(x))

    def attr(self, x: Any) -> str | None:
        hit = self.attrs.get(_norm(x))
        return hit[0] if hit else None

    def value(self, attr: Any, v: Any) -> str | None:
        hit = self.attrs.get(_norm(attr))
        return hit[1].get(_norm(v)) if hit else None


def _grid_shape(r: dict) -> bool:
    if not _unique_names(r.get("rows"), 2, GRID_ROWS_MAX):
        return False
    attrs = r.get("attributes")
    if not isinstance(attrs, list) or not (1 <= len(attrs) <= GRID_ATTRS_MAX):
        return False
    for a in attrs:
        if not isinstance(a, dict) or not set(a) <= {"name", "values", "one_to_one"} or not _name(a.get("name")):
            return False
        if not _unique_names(a.get("values"), 2, GRID_VALUES_MAX):
            return False
        if "one_to_one" in a and not isinstance(a["one_to_one"], bool):
            return False
    if len({_norm(a["name"]) for a in attrs}) != len(attrs):
        return False
    if not _clues(r.get("clues"), _grid_rule_shape):
        return False
    g = _Grid(r)
    sol = r.get("solution")
    if not isinstance(sol, dict) or {_norm(k) for k in sol} != set(g.rows) or len(sol) != len(g.rows):
        return False
    for row, cells in sol.items():
        if not isinstance(cells, dict) or {_norm(k) for k in cells} != set(g.attrs) or len(cells) != len(g.attrs):
            return False
        if not all(g.value(a, v) is not None for a, v in cells.items()):
            return False
    for a in attrs:
        if a.get("one_to_one"):
            used = [_norm(next(v for k, v in cells.items() if _norm(k) == _norm(a["name"]))) for cells in sol.values()]
            if len(set(used)) != len(used):
                return False
    if "asks" in r:
        a = r["asks"]
        if not isinstance(a, dict):
            return False
        if set(a) == {"row", "attr"}:
            return g.row(a["row"]) is not None and g.attr(a["attr"]) is not None
        if set(a) == {"attr", "value"}:
            return g.value(a["attr"], a["value"]) is not None
        return False
    return True


def _grid_solution(r: dict) -> dict[str, dict[str, str]]:
    g = _Grid(r)
    return {
        g.row(row): {g.attr(a): g.value(a, v) for a, v in cells.items()}
        for row, cells in r["solution"].items()
    }


def _grid_rule_holds(rule: dict, g: _Grid, sol: dict) -> bool:
    op = rule["op"]
    if op in ("is", "is_not"):
        row, attr, val = g.row(rule["row"]), g.attr(rule["attr"]), g.value(rule["attr"], rule["value"])
        if None in (row, attr, val):
            return False
        return (sol[row][attr] == val) == (op == "is")
    if op in ("same", "different"):
        a, b, attr = g.row(rule["a"]), g.row(rule["b"]), g.attr(rule["attr"])
        if None in (a, b, attr) or a == b:
            return False
        return (sol[a][attr] == sol[b][attr]) == (op == "same")
    attr, val = g.attr(rule["attr"]), g.value(rule["attr"], rule["value"])
    attr2, val2 = g.attr(rule["attr2"]), g.value(rule["attr2"], rule["value2"])
    if None in (attr, val, attr2, val2) or attr == attr2:
        return False
    holders = [row for row, cells in sol.items() if cells[attr] == val]
    return bool(holders) and all(sol[row][attr2] == val2 for row in holders)


def _grid_cross(r: dict, q: dict) -> bool:
    g = _Grid(r)
    sol = _grid_solution(r)
    if not all(_grid_rule_holds(rule, g, sol) for rule in _rules(r["clues"])):
        return False
    asks = r.get("asks")
    if not asks:
        return True
    correct = _correct_text(q)
    if correct is None:
        return False
    if "row" in asks:
        return _norm(sol[g.row(asks["row"])][g.attr(asks["attr"])]) == _norm(correct)
    attr, val = g.attr(asks["attr"]), g.value(asks["attr"], asks["value"])
    holders = [row for row, cells in sol.items() if cells[attr] == val]
    return len(holders) == 1 and _norm(holders[0]) == _norm(correct)


def _grid_freeze(r: dict, q: dict) -> dict:
    return {
        "kind": "board_grid",
        "rows": [x.strip() for x in r["rows"]],
        "attributes": [
            {"name": a["name"].strip(), "values": [v.strip() for v in a["values"]], "one_to_one": bool(a.get("one_to_one"))}
            for a in r["attributes"]
        ],
        "clues": _clue_texts(r["clues"]),
        "solution": _grid_solution(r),
    }


def _grid_public(f: dict) -> dict:
    return {
        "kind": "board_grid",
        "rows": list(f["rows"]),
        "attributes": [dict(a, values=list(a["values"])) for a in f["attributes"]],
        "clues": list(f["clues"]),
    }


def _grid_reveal(f: dict) -> dict:
    return {**_grid_public(f), "solution": {row: dict(cells) for row, cells in f["solution"].items()}}


def _grid_board_matches(f: dict, board: Any) -> bool | None:
    """``board`` is ``{row: {attr: {value: "yes"|"no"}}}`` (blank = absent).
    Complete and correct iff, for every row and attribute, the only "yes" is
    the solution's value. None: malformed board."""
    if not isinstance(board, dict) or len(board) > len(f["rows"]):
        return None
    g = _Grid({"rows": f["rows"], "attributes": f["attributes"]})
    yes: dict[tuple[str, str], set[str]] = {}
    for row, attrs in board.items():
        r = g.row(row)
        if r is None or not isinstance(attrs, dict) or len(attrs) > len(f["attributes"]):
            return None
        for attr, cells in attrs.items():
            a = g.attr(attr)
            if a is None or not isinstance(cells, dict) or len(cells) > GRID_VALUES_MAX:
                return None
            for v, mark in cells.items():
                val = g.value(attr, v)
                if val is None or mark not in ("yes", "no"):
                    return None
                if mark == "yes":
                    yes.setdefault((r, a), set()).add(val)
    sol = f["solution"]
    return all(yes.get((r, a)) == {v} for r, cells in sol.items() for a, v in cells.items())


# ═════════════════════════════════════════════════════════════ syllogism (P4/P13)

QUANTIFIERS = ("all", "some", "no", "some_not")
VERDICTS = ("follows", "does_not_follow", "possible")
SYLLOGISM_TERMS_MAX = 4
TERM_MAX = 30


def _prop_shape(p: Any) -> bool:
    return (
        isinstance(p, dict)
        and set(p) == {"q", "a", "b"}
        and p["q"] in QUANTIFIERS
        and _name(p["a"], TERM_MAX)
        and _name(p["b"], TERM_MAX)
        and _norm(p["a"]) != _norm(p["b"])
    )


@lru_cache(maxsize=256)
def _syllogism_verdicts(key: str) -> tuple[str, ...] | None:
    """Verdict per conclusion over every Venn world consistent with the
    statements (each term non-empty). None: the statements are inconsistent."""
    data = json.loads(key)
    terms = sorted({_norm(t) for p in data["statements"] for t in (p["a"], p["b"])})
    idx = {t: i for i, t in enumerate(terms)}
    k = len(terms)
    regions = range(1 << k)

    def mask(pred) -> int:
        return sum(1 << r for r in regions if pred(r))

    def prop_masks(p) -> tuple[str, int]:
        a, b = idx[_norm(p["a"])], idx[_norm(p["b"])]
        both = mask(lambda r: r >> a & 1 and r >> b & 1)
        a_not_b = mask(lambda r: r >> a & 1 and not r >> b & 1)
        return {"all": ("empty", a_not_b), "no": ("empty", both),
                "some": ("hit", both), "some_not": ("hit", a_not_b)}[p["q"]]

    def holds(world: int, m: tuple[str, int]) -> bool:
        return (world & m[1] == 0) if m[0] == "empty" else (world & m[1] != 0)

    stmts = [prop_masks(p) for p in data["statements"]]
    concl = [prop_masks(p) for p in data["conclusions"]]
    nonempty = [mask(lambda r, i=i: r >> i & 1) for i in range(k)]
    seen_true = [False] * len(concl)
    seen_false = [False] * len(concl)
    any_world = False
    for world in range(1 << (1 << k)):
        if world & 1:  # region 0 (outside every term) does not matter
            continue
        if not all(world & m for m in nonempty) or not all(holds(world, m) for m in stmts):
            continue
        any_world = True
        for i, m in enumerate(concl):
            if holds(world, m):
                seen_true[i] = True
            else:
                seen_false[i] = True
    if not any_world:
        return None
    return tuple(
        "follows" if t and not f else "does_not_follow" if f and not t else "possible"
        for t, f in zip(seen_true, seen_false)
    )


def _syllogism_key(r: dict) -> str:
    pick = lambda ps: [{"q": p["q"], "a": p["a"], "b": p["b"]} for p in ps]  # noqa: E731
    return json.dumps({"statements": pick(r["statements"]), "conclusions": pick(r["conclusions"])}, sort_keys=True)


def _syllogism_shape(r: dict) -> bool:
    st, co, ve = r.get("statements"), r.get("conclusions"), r.get("verdicts")
    if not isinstance(st, list) or not (1 <= len(st) <= 4) or not all(_prop_shape(p) for p in st):
        return False
    if not isinstance(co, list) or not (1 <= len(co) <= 4) or not all(_prop_shape(p) for p in co):
        return False
    terms = {_norm(t) for p in st for t in (p["a"], p["b"])}
    if len(terms) > SYLLOGISM_TERMS_MAX or not all(_norm(t) in terms for p in co for t in (p["a"], p["b"])):
        return False
    return isinstance(ve, list) and len(ve) == len(co) and all(v in VERDICTS for v in ve)


def _syllogism_cross(r: dict, q: dict) -> bool:
    return _syllogism_verdicts(_syllogism_key(r)) == tuple(r["verdicts"])


def _props(ps: list[dict]) -> list[dict]:
    return [{"q": p["q"], "a": p["a"].strip(), "b": p["b"].strip()} for p in ps]


def _syllogism_freeze(r: dict, q: dict) -> dict:
    return {"kind": "syllogism", "statements": _props(r["statements"]),
            "conclusions": _props(r["conclusions"]), "verdicts": list(r["verdicts"])}


# ═══════════════════════════════════════════════════════════ inequality_chain (P15)

INEQ_OPS = (">", ">=", "=", "<", "<=")
INEQ_VERDICTS = ("follows", "does_not_follow")
INEQ_TERMS_MAX = 8


def _rel_shape(p: Any) -> bool:
    return (
        isinstance(p, dict) and set(p) == {"a", "op", "b"} and p["op"] in INEQ_OPS
        and _name(p["a"], TERM_MAX) and _name(p["b"], TERM_MAX) and _norm(p["a"]) != _norm(p["b"])
    )


def _ineq_closure(statements: list[dict]) -> tuple[list[str], list[list[int]]] | None:
    """Strongest known relation ``rel[i][j]``: 0 unknown, 1 ``i >= j``,
    2 ``i > j``. None when the statements contradict (a strict cycle)."""
    terms = sorted({_norm(t) for p in statements for t in (p["a"], p["b"])})
    idx = {t: i for i, t in enumerate(terms)}
    n = len(terms)
    rel = [[1 if i == j else 0 for j in range(n)] for i in range(n)]

    def put(a: int, b: int, level: int) -> None:
        rel[a][b] = max(rel[a][b], level)

    for p in statements:
        a, b, op = idx[_norm(p["a"])], idx[_norm(p["b"])], p["op"]
        if op in (">", ">="):
            put(a, b, 2 if op == ">" else 1)
        elif op in ("<", "<="):
            put(b, a, 2 if op == "<" else 1)
        else:
            put(a, b, 1)
            put(b, a, 1)
    for m in range(n):
        for i in range(n):
            if rel[i][m]:
                for j in range(n):
                    if rel[m][j]:
                        put(i, j, max(rel[i][m], rel[m][j]))
    if any(rel[i][i] == 2 for i in range(n)):
        return None
    return terms, rel


def _ineq_follows(closure, p: dict) -> bool:
    terms, rel = closure
    idx = {t: i for i, t in enumerate(terms)}
    a, b = idx[_norm(p["a"])], idx[_norm(p["b"])]
    op = p["op"]
    if op == ">":
        return rel[a][b] == 2
    if op == ">=":
        return rel[a][b] >= 1
    if op == "<":
        return rel[b][a] == 2
    if op == "<=":
        return rel[b][a] >= 1
    return rel[a][b] == 1 and rel[b][a] == 1


def _ineq_shape(r: dict) -> bool:
    st, co, ve = r.get("statements"), r.get("conclusions"), r.get("verdicts")
    if not isinstance(st, list) or not (1 <= len(st) <= 6) or not all(_rel_shape(p) for p in st):
        return False
    if not isinstance(co, list) or not (1 <= len(co) <= 4) or not all(_rel_shape(p) for p in co):
        return False
    terms = {_norm(t) for p in st for t in (p["a"], p["b"])}
    if len(terms) > INEQ_TERMS_MAX or not all(_norm(t) in terms for p in co for t in (p["a"], p["b"])):
        return False
    return isinstance(ve, list) and len(ve) == len(co) and all(v in INEQ_VERDICTS for v in ve)


def _ineq_cross(r: dict, q: dict) -> bool:
    closure = _ineq_closure(r["statements"])
    if closure is None:
        return False
    computed = ["follows" if _ineq_follows(closure, p) else "does_not_follow" for p in r["conclusions"]]
    return computed == list(r["verdicts"])


_FLIP = {">": "<", ">=": "<=", "=": "=", "<": ">", "<=": ">="}


def ineq_chain(statements: list[dict]) -> list[str] | None:
    """The statements read as one chain (``["A", ">", "B", ">=", "C"]``) when
    they link end to end, each used once; else None."""
    edges = [(p["a"].strip(), p["op"], p["b"].strip()) for p in statements]

    def walk(path: list[str], used: frozenset[int]) -> list[str] | None:
        if len(used) == len(edges):
            return path
        last = _norm(path[-1])
        for i, (a, op, b) in enumerate(edges):
            if i in used:
                continue
            if _norm(a) == last:
                out = walk(path + [op, b], used | {i})
            elif _norm(b) == last:
                out = walk(path + [_FLIP[op], a], used | {i})
            else:
                continue
            if out:
                return out
        return None

    starts = {t for a, _o, b in edges for t in (a, b)}
    for s in sorted(starts):
        hit = walk([s], frozenset())
        if hit:
            return hit
    return None


def _rels(ps: list[dict]) -> list[dict]:
    return [{"a": p["a"].strip(), "op": p["op"], "b": p["b"].strip()} for p in ps]


def _ineq_freeze(r: dict, q: dict) -> dict:
    return {"kind": "inequality_chain", "statements": _rels(r["statements"]),
            "conclusions": _rels(r["conclusions"]), "verdicts": list(r["verdicts"])}


# ═══════════════════════════════════════════════════════════════ family_tree (P16)

FAMILY_PERSONS_MAX = 12
GENDERS = ("M", "F")


def _family_shape(r: dict) -> bool:
    persons = r.get("persons")
    if not _unique_names(persons, 2, FAMILY_PERSONS_MAX):
        return False
    st = r.get("statements")
    if not isinstance(st, list) or not (1 <= len(st) <= CLUES_MAX) or not all(_name(s, CLUE_TEXT_MAX) for s in st):
        return False
    tree = r.get("tree")
    if not isinstance(tree, dict) or not set(tree) <= {"parents", "spouses", "genders"}:
        return False
    look = _entity_lookup(persons)
    parents = tree.get("parents", [])
    spouses = tree.get("spouses", [])
    genders = tree.get("genders", {})
    if not isinstance(parents, list) or not isinstance(spouses, list) or not isinstance(genders, dict):
        return False
    for e in parents:
        if not (isinstance(e, dict) and set(e) == {"parent", "child"}):
            return False
        if _norm(e["parent"]) not in look or _norm(e["child"]) not in look or _norm(e["parent"]) == _norm(e["child"]):
            return False
    for s in spouses:
        if not (isinstance(s, list) and len(s) == 2 and all(isinstance(x, str) and _norm(x) in look for x in s)):
            return False
        if _norm(s[0]) == _norm(s[1]):
            return False
    if not all(isinstance(k, str) and _norm(k) in look and v in GENDERS for k, v in genders.items()):
        return False
    if not parents and not spouses:
        return False
    if "asks" in r:
        a = r["asks"]
        return isinstance(a, dict) and set(a) == {"a", "b"} and _norm(a["a"]) in look and _norm(a["b"]) in look \
            and _norm(a["a"]) != _norm(a["b"])
    return True


class _Family:
    def __init__(self, tree: dict, persons: list[str]):
        look = _entity_lookup(persons)
        self.g = {look[_norm(k)]: v for k, v in (tree.get("genders") or {}).items()}
        self.parents_of: dict[str, set[str]] = {p: set() for p in look.values()}
        for e in tree.get("parents") or []:
            self.parents_of[look[_norm(e["child"])]].add(look[_norm(e["parent"])])
        self.spouse: dict[str, str] = {}
        self.ok = True
        for a, b in tree.get("spouses") or []:
            a, b = look[_norm(a)], look[_norm(b)]
            if a in self.spouse or b in self.spouse:
                self.ok = False
            self.spouse[a], self.spouse[b] = b, a
        # A child of one recorded parent is also the child of that parent's spouse.
        self.full: dict[str, set[str]] = {
            c: ps | {self.spouse[p] for p in ps if p in self.spouse} for c, ps in self.parents_of.items()
        }

    def valid(self) -> bool:
        if not self.ok or any(len(ps) > 2 for ps in self.parents_of.values()):
            return False
        for c, ps in self.full.items():
            if len(ps) > 2 or c in ps or (c in self.spouse and self.spouse[c] in ps):
                return False
            gs = [self.g.get(p) for p in ps]
            if len(gs) == 2 and None not in gs and gs[0] == gs[1]:
                return False
        seen: dict[str, int] = {}

        def acyclic(x: str) -> bool:
            if seen.get(x) == 1:
                return False
            if seen.get(x) == 2:
                return True
            seen[x] = 1
            ok = all(acyclic(p) for p in self.full[x])
            seen[x] = 2
            return ok

        return all(acyclic(p) for p in self.full)

    def children(self, x: str) -> set[str]:
        return {c for c, ps in self.full.items() if x in ps}

    def siblings(self, x: str) -> set[str]:
        return {s for s, ps in self.full.items() if s != x and ps & self.full[x]}

    def relation(self, a: str, b: str) -> str | None:
        """What ``a`` is to ``b`` ("A is B's ___"), from a fixed vocabulary;
        None when the relation is not one of them or ``a``'s gender is unknown."""
        g = self.g.get(a)

        def word(m: str, f: str) -> str | None:
            return {"M": m, "F": f}.get(g)

        sp_b = self.spouse.get(b)
        if a == sp_b:
            return word("husband", "wife")
        if a in self.full[b]:
            return word("father", "mother")
        if b in self.full[a]:
            return word("son", "daughter")
        if a in self.siblings(b):
            return word("brother", "sister")
        if any(a in self.full[p] for p in self.full[b]):
            return word("grandfather", "grandmother")
        if any(b in self.full[p] for p in self.full[a]):
            return word("grandson", "granddaughter")
        uncles = {s for p in self.full[b] for s in self.siblings(p)}
        if a in uncles or (a in self.spouse and self.spouse[a] in uncles):
            return word("uncle", "aunt")
        if any(b in self.siblings(p) or (b in self.spouse and p in self.siblings(self.spouse[b]))
               for p in self.full[a]):
            return word("nephew", "niece")
        if any(p in self.siblings(pb) for p in self.full[a] for pb in self.full[b]):
            return "cousin"
        if sp_b and a in self.full[sp_b]:
            return word("father-in-law", "mother-in-law")
        if a in self.spouse and self.spouse[a] in self.children(b):
            return word("son-in-law", "daughter-in-law")
        if (sp_b and a in self.siblings(sp_b)) or (a in self.spouse and self.spouse[a] in self.siblings(b)):
            return word("brother-in-law", "sister-in-law")
        return None


def _family_cross(r: dict, q: dict) -> bool:
    fam = _Family(r["tree"], r["persons"])
    if not fam.valid():
        return False
    asks = r.get("asks")
    if not asks:
        return True
    look = _entity_lookup(r["persons"])
    rel = fam.relation(look[_norm(asks["a"])], look[_norm(asks["b"])])
    correct = _correct_text(q)
    return rel is not None and correct is not None and _norm(correct).replace(" ", "-") == rel


def _family_freeze(r: dict, q: dict) -> dict:
    look = _entity_lookup(r["persons"])
    tree = r["tree"]
    return {
        "kind": "family_tree",
        "persons": [p.strip() for p in r["persons"]],
        "statements": [s.strip() for s in r["statements"]],
        "tree": {
            "parents": [{"parent": look[_norm(e["parent"])], "child": look[_norm(e["child"])]}
                        for e in tree.get("parents") or []],
            "spouses": [[look[_norm(a)], look[_norm(b)]] for a, b in tree.get("spouses") or []],
            "genders": {look[_norm(k)]: v for k, v in (tree.get("genders") or {}).items()},
        },
    }


# ════════════════════════════════════════════════════════════ direction_plot (P17)

DIRS = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
TURNS = {"left": -2, "right": 2, "back": 4, "none": 0}
MOVES_MAX = 10
DIST_MAX = 1000
_UNIT = {d: (round(math.sin(i * math.pi / 4), 12), round(math.cos(i * math.pi / 4), 12)) for i, d in enumerate(DIRS)}
_DIR_WORDS = {
    "N": {"n", "north"}, "S": {"s", "south"}, "E": {"e", "east"}, "W": {"w", "west"},
    "NE": {"ne", "north-east", "north east", "northeast"}, "NW": {"nw", "north-west", "north west", "northwest"},
    "SE": {"se", "south-east", "south east", "southeast"}, "SW": {"sw", "south-west", "south west", "southwest"},
}


def _move_shape(m: Any) -> bool:
    if not isinstance(m, dict) or not set(m) <= {"turn", "dir", "distance", "text"}:
        return False
    if ("turn" in m) == ("dir" in m):
        return False
    if "turn" in m and m["turn"] not in TURNS:
        return False
    if "dir" in m and m["dir"] not in DIRS:
        return False
    if "text" in m and not _name(m["text"], CLUE_TEXT_MAX):
        return False
    return _is_num(m.get("distance")) and 0 < m["distance"] <= DIST_MAX


def plot(start_facing: str | None, moves: list[dict]) -> tuple[float, float]:
    x = y = 0.0
    heading = DIRS.index(start_facing) if start_facing else None
    for m in moves:
        heading = DIRS.index(m["dir"]) if "dir" in m else (heading + TURNS[m["turn"]]) % 8
        dx, dy = _UNIT[DIRS[heading]]
        x += dx * m["distance"]
        y += dy * m["distance"]
    return round(x, 6), round(y, 6)


def bearing(x: float, y: float) -> str | None:
    """8-way direction of (x, y) from the start; a point off both axes is in
    its quadrant (NE/NW/SE/SW), as the exams read it. None at the start."""
    ex, ey = abs(x) > 1e-6, abs(y) > 1e-6
    if not ex and not ey:
        return None
    ns = "" if not ey else ("N" if y > 0 else "S")
    ew = "" if not ex else ("E" if x > 0 else "W")
    return ns + ew


def _direction_shape(r: dict) -> bool:
    moves = r.get("moves")
    if not isinstance(moves, list) or not (1 <= len(moves) <= MOVES_MAX) or not all(_move_shape(m) for m in moves):
        return False
    sf = r.get("start_facing")
    if sf is not None and sf not in DIRS:
        return False
    if moves[0].get("turn") is not None and sf is None:
        return False
    ans = r.get("answer")
    if not isinstance(ans, dict) or set(ans) != {"x", "y", "distance", "direction"}:
        return False
    if not all(_is_num(ans[k]) for k in ("x", "y", "distance")) or not (ans["direction"] is None or ans["direction"] in DIRS):
        return False
    if "asks" in r:
        return r["asks"] in ("distance", "direction")
    return True


def _direction_cross(r: dict, q: dict) -> bool:
    x, y = plot(r.get("start_facing"), r["moves"])
    ans = r["answer"]
    dist = math.hypot(x, y)
    if abs(ans["x"] - x) > 0.01 or abs(ans["y"] - y) > 0.01 or abs(ans["distance"] - dist) > 0.01:
        return False
    if ans["direction"] != bearing(x, y):
        return False
    asks = r.get("asks")
    if not asks:
        return True
    correct = _correct_text(q)
    if correct is None:
        return False
    if asks == "distance":
        num = _first_number(correct)
        return num is not None and abs(num - dist) <= 0.01
    return ans["direction"] is not None and _norm(correct) in _DIR_WORDS[ans["direction"]]


def _direction_freeze(r: dict, q: dict) -> dict:
    x, y = plot(r.get("start_facing"), r["moves"])
    return {
        "kind": "direction_plot",
        "start_facing": r.get("start_facing"),
        "moves": [dict(m) for m in r["moves"]],
        "answer": {"x": x, "y": y, "distance": round(math.hypot(x, y), 6), "direction": bearing(x, y)},
    }


# ══════════════════════════════════════════════════════════════════ code_map (P18)

CODE_UNITS = ("word", "letter")
PAIRS_MAX = 8
MAP_MAX = 40
PLAIN_MAX = 60


def _code_tokens(unit: str, text: str) -> list[str]:
    s = _WS.sub(" ", text.strip()).casefold()
    return s.split(" ") if unit == "word" else list(s.replace(" ", ""))


def _code_shape(r: dict) -> bool:
    unit = r.get("unit")
    if unit not in CODE_UNITS:
        return False
    pairs = r.get("pairs")
    if not isinstance(pairs, list) or not (1 <= len(pairs) <= PAIRS_MAX):
        return False
    for p in pairs:
        if not (isinstance(p, dict) and set(p) == {"plain", "code"} and _name(p["plain"], PLAIN_MAX) and _name(p["code"], PLAIN_MAX)):
            return False
    m = r.get("map")
    if not isinstance(m, dict) or not (1 <= len(m) <= MAP_MAX):
        return False
    for k, v in m.items():
        if not (isinstance(k, str) and isinstance(v, str) and k.strip() and v.strip()):
            return False
        if unit == "letter" and (len(k.strip()) != 1 or len(v.strip()) != 1):
            return False
        if unit == "word" and (" " in k.strip() or " " in v.strip()):
            return False
    if len({k.strip().casefold() for k in m}) != len(m):
        return False
    if "asks" in r:
        a = r["asks"]
        return isinstance(a, dict) and set(a) == {"plain"} and _name(a["plain"], PLAIN_MAX)
    return True


def _code_map(r: dict) -> dict[str, str]:
    return {k.strip().casefold(): v.strip().casefold() for k, v in r["map"].items()}


def encode(unit: str, cmap: dict[str, str], plain: str) -> list[str] | None:
    toks = _code_tokens(unit, plain)
    if not all(t in cmap for t in toks):
        return None
    return [cmap[t] for t in toks]


def _code_cross(r: dict, q: dict) -> bool:
    unit, cmap = r["unit"], _code_map(r)
    for p in r["pairs"]:
        enc = encode(unit, cmap, p["plain"])
        code = _code_tokens(unit, p["code"])
        if enc is None:
            return False
        # Word codes may be shuffled in the message; letter codes are positional.
        if (sorted(enc) if unit == "word" else enc) != (sorted(code) if unit == "word" else code):
            return False
    asks = r.get("asks")
    if not asks:
        return True
    enc = encode(unit, cmap, asks["plain"])
    correct = _correct_text(q)
    if enc is None or correct is None:
        return False
    given = _code_tokens(unit, correct)
    return (sorted(given) == sorted(enc)) if unit == "word" else given == enc


def _code_freeze(r: dict, q: dict) -> dict:
    return {
        "kind": "code_map",
        "unit": r["unit"],
        "pairs": [{"plain": p["plain"].strip(), "code": p["code"].strip()} for p in r["pairs"]],
        "map": {k.strip(): v.strip() for k, v in r["map"].items()},
    }


# ══════════════════════════════════════════════════════════════════ registry

#: Kinds whose solution is checked on the server ("Check my board").
BOARD_CHECK_KINDS = frozenset({"board_seating", "board_grid"})
#: Kinds frozen once per set (on the first question of the set carrying one).
SET_LEVEL_KINDS = BOARD_CHECK_KINDS


def kind_specs() -> dict[str, dict]:
    """``{kind: {keys, shape, cross, freeze, public, reveal}}`` for
    :mod:`interaction_meta` to wrap."""
    return {
        "board_seating": dict(
            keys=frozenset({"kind", "layout", "seat_count", "entities", "clues", "solution", "facing", "anchored", "asks"}),
            shape=_seating_shape, cross=_seating_cross, freeze=_seating_freeze,
            public=_seating_public, reveal=_seating_reveal,
        ),
        "board_grid": dict(
            keys=frozenset({"kind", "rows", "attributes", "clues", "solution", "asks"}),
            shape=_grid_shape, cross=_grid_cross, freeze=_grid_freeze,
            public=_grid_public, reveal=_grid_reveal,
        ),
        "syllogism": dict(
            keys=frozenset({"kind", "statements", "conclusions", "verdicts"}),
            shape=_syllogism_shape, cross=_syllogism_cross, freeze=_syllogism_freeze,
            public=lambda f: {"kind": "syllogism", "statements": _props(f["statements"]),
                              "conclusions": _props(f["conclusions"]), "verdict_values": list(VERDICTS)},
            reveal=lambda f: {"kind": "syllogism", "statements": _props(f["statements"]),
                              "conclusions": _props(f["conclusions"]), "verdict_values": list(VERDICTS),
                              "verdicts": list(f["verdicts"])},
        ),
        "inequality_chain": dict(
            keys=frozenset({"kind", "statements", "conclusions", "verdicts"}),
            shape=_ineq_shape, cross=_ineq_cross, freeze=_ineq_freeze,
            public=lambda f: {"kind": "inequality_chain", "statements": _rels(f["statements"]),
                              "conclusions": _rels(f["conclusions"])},
            reveal=lambda f: {"kind": "inequality_chain", "statements": _rels(f["statements"]),
                              "conclusions": _rels(f["conclusions"]), "verdicts": list(f["verdicts"]),
                              "chain": ineq_chain(f["statements"])},
        ),
        "family_tree": dict(
            keys=frozenset({"kind", "persons", "statements", "tree", "asks"}),
            shape=_family_shape, cross=_family_cross, freeze=_family_freeze,
            public=lambda f: {"kind": "family_tree", "persons": list(f["persons"]), "statements": list(f["statements"])},
            reveal=lambda f: {"kind": "family_tree", "persons": list(f["persons"]), "statements": list(f["statements"]),
                              "tree": json.loads(json.dumps(f["tree"]))},
        ),
        "direction_plot": dict(
            keys=frozenset({"kind", "start_facing", "moves", "answer", "asks"}),
            shape=_direction_shape, cross=_direction_cross, freeze=_direction_freeze,
            public=lambda f: {"kind": "direction_plot", "start_facing": f["start_facing"],
                              "moves": [dict(m) for m in f["moves"]]},
            reveal=lambda f: {"kind": "direction_plot", "start_facing": f["start_facing"],
                              "moves": [dict(m) for m in f["moves"]], "answer": dict(f["answer"])},
        ),
        "code_map": dict(
            keys=frozenset({"kind", "unit", "pairs", "map", "asks"}),
            shape=_code_shape, cross=_code_cross, freeze=_code_freeze,
            public=lambda f: {"kind": "code_map", "unit": f["unit"], "pairs": [dict(p) for p in f["pairs"]]},
            reveal=lambda f: {"kind": "code_map", "unit": f["unit"], "pairs": [dict(p) for p in f["pairs"]],
                              "map": dict(f["map"])},
        ),
    }


def board_matches(frozen: Any, board: Any) -> bool | None:
    """Server compare for "Check my board". True / False, or None when the
    frozen block is not a board or the learner's board is malformed."""
    if not isinstance(frozen, dict):
        return None
    try:
        if frozen.get("kind") == "board_seating":
            return _seating_board_matches(frozen, board)
        if frozen.get("kind") == "board_grid":
            return _grid_board_matches(frozen, board)
    except (KeyError, TypeError, ValueError, AttributeError):
        return None
    return None
