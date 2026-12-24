"""MOCK-SIZE-2 — parent-topic tests (T1) and the officer easy-band fill (T2).

T1: a topic's 10-question test draws over the topic and every descendant; the
picker lists every topic, and a microtopic only when it alone has 10. The
attempt still names the topic alone (T5). T2: an officer exam's short easy band
is filled from the foundation tier before medium stands in for it. Foundation
exams and the full / short / adaptive mocks do not move (T3).
"""
from __future__ import annotations

from collections import Counter

import pytest

from app.exam_intelligence import diagnostics, topic_tree
from app.study_os import mock_fixed_tests as ft
from app.study_os.mock_blueprint_selection import build_blueprint_with_selection
from tests.study_os import test_tier_1_fallback as tier
from tests.study_os.test_authored_body_agnostic_tier import S_QA, SEBI, SSC, SSC_SLUG, T_QA
from tests.study_os.test_expo_1_exposure_cooldown import _picked, _submit
from tests.study_os.test_mock_fix_2_modes import SSC_TIER_I, _post, _sb, _start
from tests.study_os.test_mock_size_1 import BANDS, _bank, _pick, _quant, _rows, _seen, _snap

MIX = {"easy": 3, "medium": 4, "hard": 3}

# Arithmetic → Percentages → Successive change (three levels); Ratio; Algebra.
TREE = [
    {"id": "arith", "name": "Arithmetic", "level": "topic", "parent_topic_id": None},
    {"id": "t-pct", "name": "Percentages", "level": "microtopic", "parent_topic_id": "arith"},
    {"id": "t-succ", "name": "Successive change", "level": "concept", "parent_topic_id": "t-pct"},
    {"id": "t-ratio", "name": "Ratio", "level": "microtopic", "parent_topic_id": "arith"},
    {"id": "algebra", "name": "Algebra", "level": "topic", "parent_topic_id": None},
]
TREE = [{**t, "subject_id": "subj-quant", "is_active": True} for t in TREE]


def _world(placement: list[tuple], topics=TREE):
    """Quant rows at ``placement`` = [(topic_id, microtopic_id, n)], bands cycling."""
    slots = [(t, m) for t, m, n in placement for _ in range(n)]
    first: dict = {}

    def over(i):
        t, m = slots[i - first.setdefault("i", i)]
        return {"difficulty": BANDS[i % 3], "topic_id": t, "microtopic_id": m}

    sections = [s for s in SSC_TIER_I if s["subject_id"] == "subj-quant"]
    sb = _sb(sections, per_subject=len(slots), bank_over={"subj-quant": over})
    sb.db["topics"] = [dict(t) for t in topics]
    return sb


def _listed(sb):
    return [(t["id"], t["available"], t["ready"]) for t in _quant(sb)["topics"]]


# ── T1: the tree ────────────────────────────────────────────────────────────

def test_ancestors_and_descendants_walk_the_same_edges():
    parents = topic_tree.parent_map(TREE)
    assert topic_tree.with_descendants("arith", parents) == ["arith", "t-pct", "t-ratio", "t-succ"]
    assert topic_tree.with_descendants("t-pct", parents) == ["t-pct", "t-succ"]
    ids = [t["id"] for t in TREE]
    for a in ids:
        for b in ids:
            assert (a in topic_tree.with_ancestors([b], parents)) == (b in topic_tree.with_descendants(a, parents))


def test_links_out_of_the_subject_or_to_an_absent_topic_do_not_count_and_a_cycle_ends():
    rows = [
        {"id": "a", "subject_id": "s1", "parent_topic_id": "gone"},
        {"id": "b", "subject_id": "s1", "parent_topic_id": "c"},
        {"id": "c", "subject_id": "s2", "parent_topic_id": None},
    ]
    assert topic_tree.parent_map(rows) == {}
    loop = {"x": "y", "y": "x"}
    assert topic_tree.with_ancestors(["x"], loop) == {"x", "y"}
    assert topic_tree.with_descendants("x", loop) == ["x", "y"]


# ── T1: picker ──────────────────────────────────────────────────────────────

def test_picker_lists_every_topic_and_only_the_microtopics_with_ten():
    sb = _world([("arith", None, 2), ("arith", "t-pct", 10), ("arith", "t-ratio", 9)])
    # Algebra has no questions yet: listed, not startable. Ratio (9) is not listed.
    assert _listed(sb) == [("algebra", 0, False), ("arith", 21, True), ("t-pct", 10, True)]
    algebra = _quant(sb)["topics"][0]
    assert algebra["reasons"] == ["needs_10"]


def test_a_row_counts_once_per_topic_however_deep_it_is_tagged():
    # A concept under a microtopic, and a row whose topic_id is itself a microtopic.
    sb = _world([("arith", "t-succ", 6), ("t-pct", None, 4)])
    assert _listed(sb) == [("algebra", 0, False), ("arith", 10, True), ("t-pct", 10, True)]


def test_an_empty_topic_reserved_for_other_exams_is_not_listed():
    reserved = [{**t, "metadata": {"exams": ["sebi"]}} if t["id"] == "algebra" else t for t in TREE]
    assert [i for i, _, _ in _listed(_world([("arith", None, 12)], reserved))] == ["arith"]
    # With questions of this exam it is a topic of the exam like any other.
    assert ("algebra", 3, False) in _listed(_world([("algebra", None, 3)], reserved))


# ── T1 / T5: the draw and what is stored ────────────────────────────────────

def test_parent_topic_test_draws_from_its_descendants_and_stores_the_parent():
    # No microtopic has 10 and nothing sits on the parent itself.
    sb = _world([("arith", "t-pct", 5), ("arith", "t-ratio", 4), ("t-succ", None, 6), ("algebra", None, 9)])
    res = _start(sb, mode="topic", section_id="s-quant", test_kind="topic_10", topic_id="arith")
    assert (res["outcome"], res["question_count"]) == ("ready", 10)
    assert res["difficulty_mix"] == {"target": MIX, "actual": MIX}
    bank = _bank(sb)
    drawn = Counter(bank[q]["microtopic_id"] or bank[q]["topic_id"] for q in _picked(sb, res["attempt_id"]))
    assert set(drawn) <= {"t-pct", "t-ratio", "t-succ"} and "algebra" not in drawn
    assert _snap(sb, res["attempt_id"])["topic_filter"] == {"section_id": "s-quant", "topic_ids": ["arith"]}
    # The score comes back on the parent's row.
    _submit(sb, res["attempt_id"], correct=True)
    next(a for a in sb.db["mock_attempts"] if a["id"] == res["attempt_id"])["score_percentage"] = 70.0
    arith = next(t for t in _quant(sb)["topics"] if t["id"] == "arith")
    assert [s["score_pct"] for s in arith["recent_scores"]] == [70.0]


@pytest.mark.parametrize("n", [9, 10])
def test_a_listed_topic_is_ready_exactly_when_its_test_starts(n):
    sb = _world([("arith", "t-succ", n)])
    listed = {i: (a, r) for i, a, r in _listed(sb)}
    r = _post(sb, mode="topic", section_id="s-quant", test_kind="topic_10", topic_id="arith")
    assert listed["arith"] == (n, n == 10)
    assert r.status_code == (200 if n == 10 else 409)


def test_an_old_body_with_a_microtopic_id_still_starts():
    sb = _world([("arith", "t-pct", 12), ("arith", "t-ratio", 12)])
    r = _post(sb, mode="topic", section_id="s-quant", topic_ids=["t-pct"])
    assert r.status_code == 200
    bank = _bank(sb)
    assert {bank[q]["microtopic_id"] for q in _picked(sb, r.json()["attempt_id"])} == {"t-pct"}


def test_an_unknown_topic_is_still_refused():
    sb = _world([("arith", None, 12)])
    assert _post(sb, mode="topic", section_id="s-quant", test_kind="topic_10", topic_id="nope").status_code == 422


# ── T2: the draw ────────────────────────────────────────────────────────────

@pytest.mark.parametrize("kind,easy", [("topic_10", 3), ("subject_25", 8)])
def test_short_easy_band_is_filled_from_the_other_tier_before_medium(kind, easy):
    same = _rows({"easy": 1, "medium": 30, "hard": 30}, prefix="o")
    other = _rows({"easy": 30, "medium": 30, "hard": 30}, prefix="f")
    _, rungs, record, rows = _pick(same, other, kind=kind, seed="s")
    assert record["difficulty_mix"]["actual"] == record["difficulty_mix"]["target"]
    borrowed = [r for r in rows if r["id"].startswith("f-")]
    assert len(borrowed) == easy - 1 and {r["difficulty"] for r in borrowed} == {"easy"}
    assert record["tier_fallback_ids"] == [r["id"] for r in borrowed]
    assert rungs[-1] == {"rung": "tier_fallback", "status": "applied", "relaxed": True, "rungs": []}


def test_medium_stands_in_only_for_what_neither_tier_has():
    _, _, record, _ = _pick(_rows({"medium": 30, "hard": 30}, prefix="o"), _rows({"easy": 1}, prefix="f"), seed="s")
    assert record["difficulty_mix"]["actual"] == {"easy": 1, "medium": 6, "hard": 3}


def test_medium_and_hard_never_borrow_while_the_same_tier_covers_the_size():
    same = _rows({"easy": 20}, prefix="o")
    _, _, record, _ = _pick(same, _rows({"medium": 20, "hard": 20}, prefix="f"), seed="s")
    assert record["difficulty_mix"]["actual"] == {"easy": 10, "medium": 0, "hard": 0}
    assert record["tier_fallback_ids"] == []


def test_enough_same_tier_easy_or_no_other_tier_draws_as_before():
    same = _rows({"easy": 3, "medium": 20, "hard": 20}, prefix="o")
    alone = _pick(same, seed="s")
    assert _pick(same, _rows({"easy": 20}, prefix="f"), seed="s")[:3] == alone[:3]
    # Foundation exam: no other tier, so medium fills as in MOCK-SIZE-1.
    _, _, record, _ = _pick(_rows({"easy": 1, "medium": 20, "hard": 20}), seed="s")
    assert record["difficulty_mix"]["actual"] == {"easy": 1, "medium": 6, "hard": 3}


def test_borrowing_does_not_change_the_size_rule():
    ids, _, record, _ = _pick(_rows({"medium": 4}, prefix="o"), _rows({"easy": 5}, prefix="f"), seed="s")
    assert ids == [] and (record["available"], record["offered"]) == (9, False)


def test_a_cooling_foundation_easy_does_not_displace_a_fresh_question():
    same = _rows({"medium": 20, "hard": 20}, prefix="o")
    other = _rows({"easy": 4}, prefix="f")
    ids, rungs, _, _ = _pick(same, other, seen={r["id"]: _seen(1, True) for r in other}, seed="s")
    assert len(ids) == 10 and not any(i.startswith("f-") for i in ids)
    assert rungs[0]["cooldown_refill"] == 0


@pytest.mark.parametrize("seen_every", [1, 2, 3])
def test_the_size_holds_and_no_question_repeats_under_cooldown(seen_every):
    same = _rows({"easy": 1, "medium": 5, "hard": 3}, prefix="o")
    other = _rows({"easy": 6, "medium": 6}, prefix="f")
    seen = {r["id"]: _seen(2, True) for r in (same + other)[::seen_every]}
    ids, rungs, record, _ = _pick(same, other, seen=seen, seed="s")
    assert len(ids) == len(set(ids)) == 10
    assert record["difficulty_mix"]["actual"]["easy"] >= 3
    assert rungs[0]["cooldown_refill"] <= rungs[0]["cooldown_excluded"]


# ── T2: officer and foundation exams on the real path ───────────────────────

def _tier_sb(exam, slug, spec):
    """``spec`` = {tier: {band: n}} on one micro-topic under T_QA."""
    bank = []
    for t, bands in spec.items():
        for b, n in bands.items():
            rows = tier._rows(t, n, f"{t[0]}-{b}")
            bank += [{**r, "difficulty": b, "microtopic_id": "mt"} for r in rows]
    sb = tier._sb(exam, slug, bank)
    sb.db["topics"] = [
        {"id": T_QA, "subject_id": S_QA, "name": "QA", "level": "topic", "is_active": True, "metadata": {}},
        {"id": "mt", "subject_id": S_QA, "name": "Mt", "level": "microtopic", "parent_topic_id": T_QA,
         "is_active": True, "metadata": {}},
    ]
    return sb


def _topic_blueprint(sb, exam):
    return build_blueprint_with_selection(
        sb, exam_id=exam, exam_phase_id=tier.PHASE, user_id="u", **tier._ARGS,
        targets_for=lambda ss: {ss[0]["section_id"]: 10}, topic_ids=[T_QA, "mt"], seed="s",
        fixed_test={"kind": "topic_10", "topic_order": None},
    )


SPEC = {"officer": {"medium": 20, "hard": 20}, "foundation": {"easy": 20, "medium": 20}}


def test_officer_exam_easy_band_comes_from_foundation():
    payload = _topic_blueprint(_tier_sb(SEBI, "sebi-grade-a", SPEC), SEBI)
    (sec,) = payload["selector_snapshot"]["sections"]
    assert sec["fixed_test"]["difficulty_mix"]["actual"] == MIX
    assert len(sec["tier_fallback_ids"]) == 3
    assert all(i.startswith("f-easy") for i in sec["tier_fallback_ids"])


def test_foundation_exam_never_borrows():
    spec = {"foundation": {"medium": 20, "hard": 20}, "officer": {"easy": 20}}
    payload = _topic_blueprint(_tier_sb(SSC, SSC_SLUG, spec), SSC)
    (sec,) = payload["selector_snapshot"]["sections"]
    assert sec["fixed_test"]["difficulty_mix"]["actual"] == {"easy": 0, "medium": 7, "hard": 3}
    assert sec["fixed_test"]["tier_fallback_ids"] == []


def test_readiness_report_opens_only_the_easy_band_and_names_the_topics():
    sb = _tier_sb(SEBI, "sebi-grade-a", SPEC)
    report = diagnostics.assemble_mock_readiness_report(sb, exam_id=SEBI, exam_phase_id=tier.PHASE, **tier._ARGS)
    (fixed,) = report["phases"][0]["fixed_tests"]
    assert fixed["subject_25"]["by_band"] == {"easy": 20, "medium": 20, "hard": 20}
    assert {t["topic_id"]: (t["available"], t["by_band"]["easy"]) for t in fixed["topic_10"]} == {
        T_QA: (40, 20), "mt": (40, 20),
    }
    assert report["fixed_test_topics"]["mt"] == {"name": "Mt", "level": "microtopic"}


# ── T3: the other modes never read any of it ────────────────────────────────

@pytest.mark.parametrize("mode", ["full", "short"])
def test_other_modes_read_no_topic_tree(monkeypatch, mode):
    def boom(*a, **kw):
        raise AssertionError("topic tree / fixed draw used outside the topic mode")

    for target, name in ((topic_tree, "read_active_topics"), (diagnostics, "read_active_topics"),
                         (diagnostics, "fixed_test_readiness"), (ft, "select")):
        monkeypatch.setattr(target, name, boom)
    assert _start(_sb(), mode=mode)["outcome"] == "ready"
