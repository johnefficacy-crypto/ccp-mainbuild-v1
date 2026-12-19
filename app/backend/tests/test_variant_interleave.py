"""VARIANT-SEL-1 — interleave authored template siblings in topic practice.

Authored standalone rows are ordered round-robin across ``metadata.variant_family``
(VS-a): every family's first member, then every second member, and so on, by
family key then id within a round. Nothing is dropped, and a cap takes one member
per family before any second. A row with no family is a family of one (VS-b), so
a family-free pool orders exactly as before. Case sets and PYQ rows are untouched
(VS-c). The rank is computed once per pool and used by every topic-ordered sort:
plain and cooldown launch, rollup, and readiness (VS-d). Deterministic (VS-e).
"""
from __future__ import annotations

import copy
from datetime import datetime, timedelta, timezone

from app.study_os import mock_exposure
from app.study_os import pyq_practice as svc
from tests.study_os.test_authored_pool_scope import SEBI, SUBJ_COST, T_COST, _authored, _db, _pyq


def _fam(qid: str, family: str | None) -> dict:
    row = _authored(qid, T_COST, SUBJ_COST)
    if family:
        row["metadata"] = {**row["metadata"], "variant_family": family}
    return row


def _three_by_four_plus_two() -> list[dict]:
    # Ids are chosen so the old id order puts each family's members back to back.
    rows = []
    for fam in ("F-A", "F-B", "F-C"):
        rows += [_fam(f"{fam.lower()}-{i}", fam) for i in range(1, 5)]
    rows += [_fam("s-1", None), _fam("s-2", None)]
    return rows


def _family_of(rows: list[dict]) -> dict[str, str]:
    return {r["id"]: (r.get("metadata") or {}).get("variant_family") or r["id"] for r in rows}


def _topic(bank, limit=100, **kw):
    return [r["id"] for r in svc.select_practice_rows(
        _db(copy.deepcopy(bank)), mode="topic", exam_id=SEBI, target_id=T_COST, limit=limit, **kw,
    )]


def _old_order(bank) -> list[str]:
    """The pre-interleave order: `_topic_order_key` with no rounds."""
    rows = copy.deepcopy(bank)
    rows.sort(key=lambda r: svc._topic_order_key(r, {}))
    return [r["id"] for r in rows]


_INTERLEAVED = [
    "f-a-1", "f-b-1", "f-c-1", "s-1", "s-2",
    "f-a-2", "f-b-2", "f-c-2",
    "f-a-3", "f-b-3", "f-c-3",
    "f-a-4", "f-b-4", "f-c-4",
]


# ── spread ───────────────────────────────────────────────────────────────────

def test_siblings_are_dealt_round_robin_across_families():
    bank = _three_by_four_plus_two()
    ids = _topic(bank)
    assert ids == _INTERLEAVED
    # The old order served each family back to back.
    assert _old_order(bank)[:4] == ["f-a-1", "f-a-2", "f-a-3", "f-a-4"]
    fam = _family_of(bank)
    assert all(fam[a] != fam[b] for a, b in zip(ids, ids[1:]))
    assert sorted(ids) == sorted(r["id"] for r in bank)  # nothing dropped


def test_cap_takes_one_member_per_family_first():
    bank = _three_by_four_plus_two()
    ids = _topic(bank, limit=5)
    fam = _family_of(bank)
    assert len({fam[i] for i in ids}) == 5


def test_big_family_waits_its_turn():
    bank = [_fam(f"big-{i:02d}", "NS-SERIES") for i in range(32)]
    for fam in ("F-A", "F-B", "F-C"):
        bank += [_fam(f"{fam.lower()}-{i}", fam) for i in range(1, 5)]
    ids = _topic(bank, limit=10)
    fam = _family_of(bank)
    # Rounds 0-2 (12 rows) cover every family before the big family's 4th
    # member: a cap of 10 serves rounds 0 and 1 whole and round 2 in family-key
    # order, and no family has a 4th member yet.
    assert [fam[i] for i in ids] == ["F-A", "F-B", "F-C", "NS-SERIES"] * 2 + ["F-A", "F-B"]
    assert sum(1 for i in ids if fam[i] == "NS-SERIES") == 2
    assert not {"big-03", "f-a-4", "f-b-4", "f-c-4"} & set(ids)


# ── case sets and PYQ rows unchanged ─────────────────────────────────────────

def _with_case_set() -> list[dict]:
    return [
        _pyq("p1", SEBI, T_COST, 2021),
        _pyq("p2", SEBI, T_COST, 2024),
        *_three_by_four_plus_two(),
        *[_authored(f"case-{i}", T_COST, SUBJ_COST, group="CS-1") for i in range(1, 5)],
    ]


def test_case_set_stays_contiguous_and_pyq_rows_lead():
    ids = _topic(_with_case_set())
    # PYQ first, newest year first; the case set is one round-0 unit at its
    # group key ("CS-1" sorts before the family keys), contiguous and whole.
    assert ids == ["p2", "p1", "case-1", "case-2", "case-3", "case-4", *_INTERLEAVED]


def test_case_set_is_never_split_by_the_cap():
    # 2 PYQ + the 4-row set + one first member per family.
    assert _topic(_with_case_set(), limit=9) == [
        "p2", "p1", "case-1", "case-2", "case-3", "case-4", "f-a-1", "f-b-1", "f-c-1",
    ]
    # A cap that would cut the set skips it whole; later rows fill the slots.
    assert _topic(_with_case_set(), limit=5) == ["p2", "p1", "f-a-1", "f-b-1", "f-c-1"]


def test_first_set_bigger_than_the_cap_is_served_whole():
    """IPL-4 behaviour, unchanged: passes before and after."""
    only_case = [_authored(f"case-{i}", T_COST, SUBJ_COST, group="CS-1") for i in range(1, 5)]
    assert _topic(only_case, limit=3) == ["case-1", "case-2", "case-3", "case-4"]


# ── no-family pool: byte-identical (passes before and after) ─────────────────

def test_pool_without_families_orders_exactly_as_before():
    """VS-b: passes before and after."""
    bank = [
        _pyq("p1", SEBI, T_COST, 2020),
        _pyq("p2", SEBI, T_COST, 2023),
        _authored("a-z", T_COST, SUBJ_COST),
        _authored("a-case-2", T_COST, SUBJ_COST, group="CST-CASE-PROC"),
        _authored("a-b", T_COST, SUBJ_COST),
        _authored("a-case-1", T_COST, SUBJ_COST, group="CST-CASE-PROC"),
        _authored("a-m", T_COST, SUBJ_COST),
    ]
    assert _topic(bank) == ["p2", "p1", "a-case-1", "a-case-2", "a-b", "a-m", "a-z"]
    assert _topic(bank) == _old_order(bank)


def test_rank_without_families_gives_the_old_key():
    rows = [
        _authored("a-z", T_COST, SUBJ_COST),
        _authored("a-case-1", T_COST, SUBJ_COST, group="CST-CASE-PROC"),
        _authored("a-b", T_COST, SUBJ_COST),
    ]
    rounds = svc._authored_rounds(rows)
    assert [svc._topic_order_key(r, {}, rounds) for r in rows] == [svc._topic_order_key(r, {}) for r in rows]


def test_order_is_deterministic():
    """VS-e: same input, same order (passes before and after)."""
    bank = _three_by_four_plus_two()
    assert _topic(bank) == _topic(list(reversed(bank)))


# ── every topic-ordered path ─────────────────────────────────────────────────

def test_cooldown_path_keeps_the_interleave():
    bank = _three_by_four_plus_two()
    now = datetime(2026, 12, 18, tzinfo=timezone.utc)
    # f-a-1 was just answered, so it cools and is held back.
    seen = {"f-a-1": mock_exposure.SeenEntry(now - timedelta(hours=1), True)}
    ids = _topic(bank, limit=6, seen=seen, now=now)
    fam = _family_of(bank)
    assert "f-a-1" not in ids
    assert ids == ["f-b-1", "f-c-1", "s-1", "s-2", "f-a-2", "f-b-2"]
    assert all(fam[a] != fam[b] for a, b in zip(ids, ids[1:]))


def test_rollup_uses_the_same_order():
    bank = _three_by_four_plus_two()
    sb = _db(copy.deepcopy(bank))
    for t in sb.db["topics"]:
        t.setdefault("level", "topic")
        t.setdefault("is_active", True)
        t.setdefault("parent_topic_id", None)
    rolled = [r["id"] for r in svc.select_rollup_practice_rows(sb, exam_id=SEBI, target_id=T_COST, limit=100)]
    assert rolled == _INTERLEAVED


def test_practiceable_topic_ids_judges_the_interleaved_slice(monkeypatch):
    bank = _three_by_four_plus_two()
    judged: list[list[str]] = []
    real = svc._readiness_probe

    def spy(sb, ids, **kw):  # PERF-SUBJ-1: readiness is judged by the narrow probe
        judged.append(list(ids))
        return real(sb, ids, **kw)

    monkeypatch.setattr(svc, "_readiness_probe", spy)
    assert svc.practiceable_topic_ids(_db(copy.deepcopy(bank)), exam_id=SEBI, topic_ids=[T_COST], limit=5) == {T_COST}
    assert judged == [_INTERLEAVED[:5]]
