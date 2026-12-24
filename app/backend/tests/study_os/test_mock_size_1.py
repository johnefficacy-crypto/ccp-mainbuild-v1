"""MOCK-SIZE-1 — fixed-length topic (10) and subject (25) tests.

The pure draw (``mock_fixed_tests``): size, difficulty mix and its fill order,
topic spread, cooldown, tier. Then the real readiness → selection → freeze
path, the options card data, the result breakdown and the readiness report on
the in-memory SBStub. Full / short / adaptive must not move.
"""
from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timedelta, timezone

import pytest

from app.exam_intelligence import diagnostics
from app.study_os import generated_mock_attempt as svc
from app.study_os import mock_engine, mock_fixed_tests as ft, mock_modes as mm
from app.study_os import mock_exposure as mx
from tests.study_os.test_expo_1_exposure_cooldown import _picked, _submit
from tests.study_os.test_generated_mock_attempt import _client
from tests.study_os.test_mock_fix_2_modes import (
    CYCLE, EXAM, PHASE, USER, _options, _post, _sb, _section, _start,
)

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)


def _rows(spec: dict, *, topic="t1", prefix="q", **extra) -> list[dict]:
    """``{band: n}`` → rows; ``None`` as a band key leaves the tag missing."""
    rows = []
    for band, n in spec.items():
        for i in range(n):
            rows.append({"id": f"{prefix}-{topic}-{band}-{i:02d}", "topic_id": topic,
                         "difficulty": band, **extra})
    return rows


def _pick(same, other=(), *, kind="topic_10", **kw):
    ids, rungs, record = ft.select(list(same), list(other), kind=kind, now=NOW, **kw)
    by_id = {r["id"]: r for r in list(same) + list(other)}
    return ids, rungs, record, [by_id[i] for i in ids]


def _seen(days_ago: float, correct: bool) -> mx.SeenEntry:
    return mx.SeenEntry(NOW - timedelta(days=days_ago), correct)


# ── constants (locked decisions) ────────────────────────────────────────────

def test_the_two_tests_their_sizes_and_mixes():
    assert mm.TEST_KINDS == ("topic_10", "subject_25")
    assert mm.TEST_QUESTION_COUNT == {"topic_10": 10, "subject_25": 25}
    assert mm.TEST_DIFFICULTY_MIX == {
        "topic_10": {"easy": 3, "medium": 4, "hard": 3},
        "subject_25": {"easy": 8, "medium": 10, "hard": 7},
    }
    for kind in mm.TEST_KINDS:
        assert sum(mm.TEST_DIFFICULTY_MIX[kind].values()) == mm.TEST_QUESTION_COUNT[kind]
    assert mm.TEST_NEEDS_REASON == {"topic_10": "needs_10", "subject_25": "needs_25"}


# ── size + mix ──────────────────────────────────────────────────────────────

@pytest.mark.parametrize("kind,count,mix", [
    ("topic_10", 10, {"easy": 3, "medium": 4, "hard": 3}),
    ("subject_25", 25, {"easy": 8, "medium": 10, "hard": 7}),
])
def test_full_bands_give_the_exact_count_and_mix(kind, count, mix):
    ids, rungs, record, rows = _pick(_rows({"easy": 30, "medium": 30, "hard": 30}), kind=kind, seed="s1")
    assert len(ids) == len(set(ids)) == count
    assert ft.mix_of(rows) == mix
    assert record["difficulty_mix"] == {"target": mix, "actual": mix}
    assert record["offered"] is True and record["question_count"] == count
    assert next(r for r in rungs if r["rung"] == "difficulty_mix")["relaxed"] is False


@pytest.mark.parametrize("kind,count", [("topic_10", 10), ("subject_25", 25)])
@pytest.mark.parametrize("pool", [
    {"easy": 40}, {"hard": 40}, {"medium": 40},
    {"easy": 1, "medium": 1, "hard": 38}, {"easy": 13, "medium": 12}, {None: 40},
])
def test_any_pool_at_or_above_the_size_gives_exactly_the_size(kind, count, pool):
    ids, _, record, _ = _pick(_rows(pool), kind=kind, seed="s")
    assert len(ids) == count and record["offered"] is True


def test_a_missing_tag_counts_as_medium():
    ids, _, record, rows = _pick(_rows({"easy": 5, None: 6, "hard": 5}), seed="s")
    assert record["difficulty_mix"]["actual"] == {"easy": 3, "medium": 4, "hard": 3}
    assert sum(1 for r in rows if r["difficulty"] is None) == 4
    assert ft.band({"difficulty": "HARD "}) == "hard" and ft.band({"difficulty": "tough"}) == "medium"


@pytest.mark.parametrize("pool,actual", [
    # easy short by 2 → medium first.
    ({"easy": 1, "medium": 20, "hard": 20}, {"easy": 1, "medium": 6, "hard": 3}),
    # easy short by 3, medium has only 1 spare → medium, then hard.
    ({"easy": 0, "medium": 5, "hard": 20}, {"easy": 0, "medium": 5, "hard": 5}),
    # hard short → medium first, then easy.
    ({"easy": 20, "medium": 20, "hard": 1}, {"easy": 3, "medium": 6, "hard": 1}),
    ({"easy": 20, "medium": 5, "hard": 0}, {"easy": 5, "medium": 5, "hard": 0}),
    # medium short → easy first, then hard.
    ({"easy": 20, "medium": 1, "hard": 20}, {"easy": 6, "medium": 1, "hard": 3}),
    ({"easy": 4, "medium": 0, "hard": 20}, {"easy": 4, "medium": 0, "hard": 6}),
])
def test_fill_order_when_a_band_is_short(pool, actual):
    ids, rungs, record, _ = _pick(_rows(pool), seed="s")
    assert len(ids) == 10
    assert record["difficulty_mix"] == {"target": {"easy": 3, "medium": 4, "hard": 3}, "actual": actual}
    assert next(r for r in rungs if r["rung"] == "difficulty_mix")["relaxed"] is True


# ── not offered (M5) ────────────────────────────────────────────────────────

@pytest.mark.parametrize("kind,n", [("topic_10", 9), ("subject_25", 24), ("topic_10", 0)])
def test_below_the_size_nothing_is_selected(kind, n):
    ids, rungs, record, _ = _pick(_rows({"medium": n}), kind=kind, seed="s")
    assert ids == []
    assert (record["offered"], record["available"]) == (False, n)
    assert record["difficulty_mix"]["actual"] is None


# ── spread across topics (M2) ───────────────────────────────────────────────

def _subject_pool(per_topic: dict) -> list[dict]:
    rows = []
    for topic, n in per_topic.items():
        rows += _rows({"easy": n, "medium": n, "hard": n}, topic=topic)
    return rows


def test_subject_test_round_robins_over_topics_in_coverage_order():
    pool = _subject_pool({"tA": 10, "tB": 10, "tC": 10, "tD": 10, "tE": 10})
    order = ["tC", "tA", "tE", "tB", "tD"]
    ids, _, record, rows = _pick(pool, kind="subject_25", topic_order=order, seed="s")
    assert record["topic_counts"] == {t: 5 for t in order}
    # One row per topic per round, in coverage order.
    assert [r["topic_id"] for r in rows[:10]] == order + order
    assert record["difficulty_mix"]["actual"] == {"easy": 8, "medium": 10, "hard": 7}


def test_subject_test_fills_from_the_topics_that_still_have_questions():
    # tA has 2 questions, tB 3; the rest comes from tC.
    pool = _rows({"medium": 2}, topic="tA") + _rows({"medium": 3}, topic="tB") + _subject_pool({"tC": 12})
    ids, _, record, _ = _pick(pool, kind="subject_25", topic_order=["tA", "tB", "tC"], seed="s")
    assert len(ids) == 25
    assert record["topic_counts"] == {"tA": 2, "tB": 3, "tC": 20}


def test_topics_outside_coverage_come_after_the_covered_ones():
    pool = _subject_pool({"tX": 10, "tA": 10})
    _, _, _, rows = _pick(pool, kind="subject_25", topic_order=["tA"], seed="s")
    assert rows[0]["topic_id"] == "tA" and rows[1]["topic_id"] == "tX"
    assert Counter(r["topic_id"] for r in rows) == {"tA": 13, "tX": 12}


# ── fresh draw + cooldown (M3, EXPO-1) ──────────────────────────────────────

def test_same_seed_same_test_and_another_seed_another_test():
    pool = _rows({"easy": 30, "medium": 30, "hard": 30})
    a = _pick(pool, seed="seed-a")[0]
    assert a == _pick(list(reversed(pool)), seed="seed-a")[0]
    assert a != _pick(pool, seed="seed-b")[0]


def test_cooling_rows_are_held_back_while_fresh_rows_fill_the_test():
    pool = _rows({"easy": 10, "medium": 10, "hard": 10})
    seen = {r["id"]: _seen(3, True) for r in pool[::2]}
    ids, rungs, record, _ = _pick(pool, seen=seen, seed="s")
    assert not set(ids) & set(seen)
    assert rungs[0] == {"rung": "exposure_cooldown", "status": "applied", "relaxed": False,
                        "cooldown_excluded": 15, "cooldown_refill": 0}
    assert record["difficulty_mix"]["actual"] == {"easy": 3, "medium": 4, "hard": 3}


def test_a_short_fresh_set_is_refilled_oldest_first_and_stays_at_the_size():
    pool = _rows({"medium": 12})
    fresh, cooling = pool[:6], pool[6:]
    # correct within 30 days and wrong within 7 are cooling; older ones are not.
    seen = {r["id"]: _seen(1 + i, True) for i, r in enumerate(cooling)}
    seen[fresh[0]["id"]] = _seen(31, True)
    seen[fresh[1]["id"]] = _seen(8, False)
    ids, rungs, _, _ = _pick(pool, seen=seen, seed="s")
    assert len(ids) == 10 and {r["id"] for r in fresh} <= set(ids)
    assert set(ids) - {r["id"] for r in fresh} == {r["id"] for r in cooling[-4:]}  # the 4 oldest
    assert (rungs[0]["cooldown_excluded"], rungs[0]["cooldown_refill"], rungs[0]["relaxed"]) == (6, 4, True)


def test_the_refill_repairs_the_mix_the_fresh_rows_left_short():
    fresh = _rows({"medium": 6}, prefix="f")
    cooling = _rows({"easy": 5, "medium": 5, "hard": 5}, prefix="c")
    seen = {r["id"]: _seen(2, True) for r in cooling}
    ids, _, record, rows = _pick(fresh + cooling, seen=seen, seed="s")
    assert {r["id"] for r in fresh} <= set(ids)
    # 6 medium are in; the 4 open slots go to the bands still short.
    assert ft.mix_of(rows) == {"easy": 3, "medium": 6, "hard": 1}
    assert all(r["difficulty"] != "medium" for r in rows if r["id"].startswith("c"))


def test_cooldown_never_makes_a_test_unavailable():
    pool = _rows({"medium": 10})
    ids, _, record, _ = _pick(pool, seen={r["id"]: _seen(1, True) for r in pool}, seed="s")
    assert len(ids) == 10 and record["available"] == 10


# ── tier (TIER-1) ───────────────────────────────────────────────────────────

def test_other_tier_rows_are_not_touched_while_the_same_tier_covers_the_test():
    # MOCK-SIZE-2 (T2): "covers" includes the easy band; medium and hard never borrow.
    same = _rows({"easy": 3, "medium": 7}, prefix="same")
    other = _rows({"easy": 10, "hard": 10}, prefix="other")
    ids, rungs, record, _ = _pick(same, other, seed="s")
    assert set(ids) == {r["id"] for r in same}
    assert record["tier_fallback_ids"] == [] and not any(r["rung"] == "tier_fallback" for r in rungs)


def test_other_tier_fills_exactly_the_shortfall():
    same = _rows({"medium": 7}, prefix="same")
    other = _rows({"easy": 10, "hard": 10}, prefix="other")
    ids, rungs, record, rows = _pick(same, other, seed="s")
    assert len(ids) == 10 and {r["id"] for r in same} <= set(ids)
    assert len(record["tier_fallback_ids"]) == 3 and record["available"] == 10
    assert rungs[-1]["rung"] == "tier_fallback" and rungs[-1]["status"] == "applied"


def test_both_tiers_together_below_the_size_is_not_offered():
    ids, _, record, _ = _pick(_rows({"medium": 4}, prefix="a"), _rows({"medium": 5}, prefix="b"), seed="s")
    assert ids == [] and record["available"] == 9


# ── time + readiness reasons (M6, M8) ───────────────────────────────────────

def test_time_is_pattern_pace_times_count_rounded_up():
    # 20 questions in 15 min → 0.75 min each: 10 → 7.5 → 8; 25 → 18.75 → 19.
    secs = [{"section_id": "s0", "question_count": 20, "duration_mins": 15}]
    kw = dict(phase_duration_mins=None, has_excluded_sections=False)
    assert mm.time_limit("topic", secs, {"s0": 10}, **kw)["time_limit_mins"] == 8
    assert mm.time_limit("topic", secs, {"s0": 25}, **kw)["time_limit_mins"] == 19


def test_no_pattern_time_is_one_minute_per_question():
    secs = [{"section_id": "s0", "question_count": 20, "duration_mins": None}]
    for n in (10, 25):
        out = mm.time_limit("topic", secs, {"s0": n}, phase_duration_mins=None, has_excluded_sections=False)
        assert (out["time_limit_mins"], out["reasons"], out["time_basis"]) == (n, [], "default_pace")


@pytest.mark.parametrize("kind,target,reason", [("topic_10", 10, "needs_10"), ("subject_25", 25, "needs_25")])
def test_section_status_reports_the_size_reason_with_the_available_count(kind, target, reason):
    st = mm.section_status({"section_id": "s", "reasons": ["thin_mcq_pool"]}, mode="topic",
                           target=target, same_tier=target - 1, test_kind=kind)
    assert st == {"section_id": "s", "target": target, "usable": target - 1, "reasons": [reason]}
    assert mm.outcome_for([st], []) == "thin_bank"
    ok = mm.section_status({"section_id": "s", "reasons": []}, mode="topic",
                           target=target, same_tier=target, test_kind=kind)
    assert ok["reasons"] == []


def test_diagnostics_fixed_test_readiness():
    structure = {"sections": [
        {"section_id": "s1", "subject_id": "subjA", "section_label": "A"},
        {"section_id": "s2", "subject_id": "subjB", "section_label": "B"},
        {"section_id": "s3", "subject_id": "subjA", "section_label": "Essay", "answer_mode": "descriptive"},
    ]}
    depth = {
        "base_depth": [{"subject_id": "subjA", "topic_id": "t1", "difficulty": "easy", "count": 24},
                       {"subject_id": "subjB", "topic_id": "t2", "difficulty": "easy", "count": 20}],
        "base_other_tier_depth": [{"subject_id": "subjB", "topic_id": "t2", "difficulty": "hard", "count": 9}],
        "base_node_depth": [
            {"subject_id": "subjA", "topic_id": "t1", "same_tier": 24, "other_tier": 0},
            {"subject_id": "subjA", "topic_id": "m1", "same_tier": 9, "other_tier": 0},
            {"subject_id": "subjB", "topic_id": "t2", "same_tier": 20, "other_tier": 9},
        ],
    }
    depth["base_node_band_depth"] = [
        {"subject_id": "subjA", "topic_id": "t1", "band": "easy", "same_tier": 24, "other_tier": 0},
        {"subject_id": "subjA", "topic_id": "m1", "band": "easy", "same_tier": 9, "other_tier": 0},
        {"subject_id": "subjB", "topic_id": "t2", "band": "easy", "same_tier": 20, "other_tier": 0},
        {"subject_id": "subjB", "topic_id": "t2", "band": "hard", "same_tier": 0, "other_tier": 9},
    ]
    a, b = diagnostics.fixed_test_readiness(structure, depth)
    assert a["subject_25"] == {"needs": 25, "available": 24, "ready": False, "reasons": ["needs_25"],
                               "by_band": {"easy": 24, "medium": 0, "hard": 0}}
    assert a["topic_10"] == [
        {"topic_id": "m1", "needs": 10, "available": 9, "ready": False, "reasons": ["needs_10"],
         "by_band": {"easy": 9, "medium": 0, "hard": 0}},
        {"topic_id": "t1", "needs": 10, "available": 24, "ready": True, "reasons": [],
         "by_band": {"easy": 24, "medium": 0, "hard": 0}},
    ]
    # Other tier fills the shortfall only: 20 + min(9, 5) = 25. Its rows are
    # all choosable, so the band split counts them (X3).
    assert b["subject_25"] == {"needs": 25, "available": 25, "ready": True, "reasons": [],
                               "by_band": {"easy": 20, "medium": 0, "hard": 9}}
    # The topic test is covered by the same tier (20 >= 10): the other tier is not used.
    assert b["topic_10"][0]["available"] == 20
    assert b["topic_10"][0]["by_band"] == {"easy": 20, "medium": 0, "hard": 0}


# ── the real path: start ────────────────────────────────────────────────────

BANDS = ("easy", "medium", "hard")


def _banded(topics=("top-a", "top-b", "top-c"), micro="t-pct", micro_every=3):
    """Quant rows spread over topics and bands; every third row on Percentages."""
    def over(i):
        row = {"difficulty": BANDS[i % 3], "topic_id": topics[(i // 3) % len(topics)]}
        if i % micro_every == 0:
            row["microtopic_id"] = micro
        return row
    return {"subj-quant": over}


TOP_A = {"id": "top-a", "subject_id": "subj-quant", "name": "Arithmetic", "level": "topic", "is_active": True}


def _snap(sb, attempt_id):
    return next(a for a in sb.db["mock_attempts"] if a["id"] == attempt_id)["template_snapshot"]


def _bank(sb):
    return {q["id"]: q for q in sb.db["mock_question_bank"]}


def test_topic_test_starts_with_10_questions_of_one_topic_and_the_fixed_mix():
    sb = _sb(per_subject=90, bank_over=_banded(micro_every=1))
    res = _start(sb, mode="topic", section_id="s-quant", test_kind="topic_10", topic_id="t-pct")
    assert (res["outcome"], res["question_count"], res["mode"]) == ("ready", 10, "topic")
    assert res["test_kind"] == "topic_10"
    mix = {"target": {"easy": 3, "medium": 4, "hard": 3}, "actual": {"easy": 3, "medium": 4, "hard": 3}}
    assert res["difficulty_mix"] == mix
    bank, picked = _bank(sb), _picked(sb, res["attempt_id"])
    assert len(picked) == 10 and {bank[q]["microtopic_id"] for q in picked} == {"t-pct"}
    assert Counter(bank[q]["difficulty"] for q in picked) == mix["actual"]
    snap = _snap(sb, res["attempt_id"])
    # M7: kind, scope and the mix served are on the attempt.
    assert (snap["mode"], snap["test_kind"], snap["difficulty_mix"]) == ("topic", "topic_10", mix)
    assert snap["topic_filter"] == {"section_id": "s-quant", "topic_ids": ["t-pct"]}
    assert snap["total_questions"] == 10 and snap["time_limit_mins"] == 6
    # Marking is the section's pattern marking, frozen per question.
    assert {(s["marks_per_correct"], s["marks_per_wrong"]) for s in snap["sections"]} == {(2.0, 0.5)}


def test_subject_test_starts_with_25_questions_spread_in_coverage_order():
    sb = _sb(per_subject=90, bank_over=_banded())
    sb.db["topics"] += [{"id": t, "subject_id": "subj-quant", "name": t, "level": "topic", "is_active": True}
                        for t in ("top-a", "top-b", "top-c")]
    sb.db["exam_topic_coverage"] += [
        {"id": f"cov-{t}", "exam_id": EXAM, "exam_phase_id": PHASE, "section_id": "s-quant",
         "topic_id": t, "reviewer_status": status, "exam_priority_score": score}
        for t, score, status in (("top-c", 90, "locked"), ("top-a", 50, "locked"), ("top-b", 99, "draft"))
    ]
    res = _start(sb, mode="topic", section_id="s-quant", test_kind="subject_25")
    assert (res["outcome"], res["question_count"], res["time_limit_mins"]) == ("ready", 25, 15)
    assert res["difficulty_mix"]["actual"] == {"easy": 8, "medium": 10, "hard": 7}
    snap, bank = _snap(sb, res["attempt_id"]), _bank(sb)
    assert snap["test_kind"] == "subject_25"
    assert snap["topic_filter"] == {"section_id": "s-quant", "topic_ids": []}
    order = [bank[q]["topic_id"] for q in snap["question_ids"]]
    # Locked coverage by priority (top-c, top-a), then the topic outside it.
    assert order[:6] == ["top-c", "top-a", "top-b"] * 2
    assert Counter(order) == {"top-c": 9, "top-a": 8, "top-b": 8}
    assert {bank[q]["subject_id"] for q in snap["question_ids"]} == {"subj-quant"}


def test_every_start_is_a_fresh_draw_and_cooldown_still_applies():
    sb = _sb(per_subject=90, bank_over=_banded())
    kw = dict(mode="topic", section_id="s-quant", test_kind="subject_25")
    first = _start(sb, **kw)
    _submit(sb, first["attempt_id"], correct=True)
    second = _start(sb, **kw)
    a, b = _picked(sb, first["attempt_id"]), _picked(sb, second["attempt_id"])
    assert len(a) == len(b) == 25 and a.isdisjoint(b)
    sec = _snap(sb, second["attempt_id"])["sections"][0]
    assert (sec["cooldown_excluded"], sec["cooldown_refill"]) == (25, 0)


@pytest.mark.parametrize("kind,extra,per_subject,reason,needs", [
    ("subject_25", {}, 24, "needs_25", 25),
    ("topic_10", {"topic_id": "t-pct"}, 27, "needs_10", 10),   # 9 rows on Percentages
])
def test_below_the_size_the_test_is_not_offered_and_nothing_is_written(kind, extra, per_subject, reason, needs):
    sb = _sb(per_subject=per_subject, bank_over=_banded())
    r = _post(sb, mode="topic", section_id="s-quant", test_kind=kind, **extra)
    assert r.status_code == 409
    detail = r.json()["detail"]
    assert detail["outcome"] == "thin_bank"
    available = per_subject if kind == "subject_25" else 9
    assert detail["test"] == {"kind": kind, "needs": needs, "available": available}
    assert detail["sections"] == [{"section_id": "s-quant", "target": needs, "usable": available,
                                   "reasons": [reason]}]
    assert not sb.db["mock_attempts"] and not sb.db["mock_generated_blueprints"]


def test_no_pattern_time_starts_at_one_minute_per_question():
    sections = [
        _section("s-p1", "subj-eng", "Paper 1 (Descriptive)", 0, mode="descriptive", qc=3, neg=None, dur=None),
        _section("s-p2", "subj-gen", "Paper 2", 1, qc=50, marks=100, dur=None),
    ]
    sb = _sb(sections, phases=[(PHASE, CYCLE, 120)], per_subject=60)
    res = _start(sb, mode="topic", section_id="s-p2", test_kind="subject_25")
    assert (res["outcome"], res["time_limit_mins"]) == ("ready", 25)


def test_missing_negative_marking_is_still_not_offered():
    sections = [_section("s-quant", "subj-quant", "Quantitative Aptitude", 0, neg=None)]
    sb = _sb(sections, per_subject=60)
    res = _start(sb, mode="topic", section_id="s-quant", test_kind="subject_25")
    assert res["outcome"] == "blocked"
    assert "negative_marking_missing" in res["sections"][0]["reasons"]
    assert not sb.db["mock_attempts"]
    section = _options(sb)["phases"][0]["topic_sections"][0]
    assert section["ready"] is False and section["subject_test"]["ready"] is False
    assert "negative_marking_missing" in section["subject_test"]["reasons"]


# ── full / short / adaptive are untouched (M1) ──────────────────────────────

def test_other_modes_never_reach_the_fixed_draw_and_carry_no_test_keys(monkeypatch):
    def boom(*a, **kw):
        raise AssertionError("fixed-test draw used outside the topic mode")

    monkeypatch.setattr(ft, "select", boom)
    for mode in ("full", "short"):
        sb = _sb()
        res = _start(sb, mode=mode)
        assert res["outcome"] == "ready"
        assert "test_kind" not in res and "difficulty_mix" not in res
        snap = sb.db["mock_attempts"][0]["template_snapshot"]
        assert "test_kind" not in snap and "difficulty_mix" not in snap
        blueprint = sb.db["mock_generated_blueprints"][0]
        assert "fixed_test" not in json.dumps(blueprint, default=str)
        assert all(s["source_mix_source"] == "none" for s in blueprint["selector_snapshot"]["sections"])


# ── options: the card's data ────────────────────────────────────────────────

def _sections(sb):
    # The options route as the user the attempts in these tests belong to.
    r = _client(sb, USER).get("/api/study/mocks/generated/options", params={"exam_id": EXAM})
    assert r.status_code == 200
    return r.json()["phases"][0]["topic_sections"]


def _quant(sb):
    return next(s for s in _sections(sb) if s["section_id"] == "s-quant")


def test_options_offer_the_subject_test_and_each_topic_with_questions():
    sb = _sb(per_subject=90, bank_over=_banded())
    sb.db["topics"] += [
        {"id": "top-a", "subject_id": "subj-quant", "name": "Arithmetic", "level": "topic", "is_active": True},
        {"id": "top-b", "subject_id": "subj-quant", "name": "Algebra", "level": "topic", "is_active": True},
    ]
    # Copies: the fixture's topic dicts are shared between tests.
    sb.db["topics"] = [{**t, "parent_topic_id": "top-a"} if t["id"] == "t-pct" else t for t in sb.db["topics"]]
    quant = _quant(sb)
    assert quant["subject_test"] == {
        "kind": "subject_25", "question_count": 25, "time_limit_mins": 15,
        "available": 90, "ready": True, "reasons": [], "recent_scores": [],
    }
    # A topic, then its microtopic; Ratio has no questions and is not listed.
    assert [(t["id"], t["name"], t["available"], t["ready"]) for t in quant["topics"]] == [
        ("top-b", "Algebra", 30, True),
        # MOCK-SIZE-2 (T1): its own 30 plus the 20 other Percentages questions.
        ("top-a", "Arithmetic", 50, True),
        ("t-pct", "Percentages", 30, True),
    ]
    assert all((t["kind"], t["question_count"], t["time_limit_mins"]) == ("topic_10", 10, 6)
               for t in quant["topics"])
    assert quant["ready"] is True


def test_options_say_how_many_are_available_when_a_test_is_not_offered():
    sb = _sb(per_subject=24, bank_over=_banded())
    sb.db["topics"].append(TOP_A)
    quant = _quant(sb)
    subject = quant["subject_test"]
    assert (subject["ready"], subject["reasons"], subject["available"]) == (False, ["needs_25"], 24)
    # MOCK-SIZE-2 (T1): a topic says so too; Percentages (8, a microtopic) is not a row.
    top = next(t for t in quant["topics"] if t["id"] == "top-a")
    assert (top["ready"], top["reasons"], top["available"]) == (False, ["needs_10"], 6)
    assert [t["id"] for t in quant["topics"]] == ["top-a"]
    assert quant["ready"] is False


def test_options_carry_the_last_three_scores_per_test():
    sb = _sb(per_subject=90, bank_over=_banded(micro_every=1))
    kinds = [
        dict(test_kind="subject_25"),
        dict(test_kind="topic_10", topic_id="t-pct"),
    ]
    for i, score in enumerate((40.0, 55.5, 61.0, 72.0)):
        for kw in kinds:
            res = _start(sb, mode="topic", section_id="s-quant", **kw)
            _submit(sb, res["attempt_id"], days_ago=40 - i, correct=True)
            next(a for a in sb.db["mock_attempts"] if a["id"] == res["attempt_id"])["score_percentage"] = score
    # Other attempts never show up: a short mock, an unsubmitted test, another user's.
    _submit(sb, _start(sb, mode="short")["attempt_id"], days_ago=1)
    _start(sb, mode="topic", section_id="s-quant", test_kind="subject_25")
    other = svc.persist_and_start(sb, user_id="someone-else", exam_id=EXAM, exam_phase_id=PHASE,
                                  mode="topic", section_id="s-quant", test_kind="subject_25")
    _submit(sb, other["attempt_id"])

    quant = _quant(sb)
    assert [s["score_pct"] for s in quant["subject_test"]["recent_scores"]] == [72.0, 61.0, 55.5]
    pct = next(t for t in quant["topics"] if t["id"] == "t-pct")
    assert [s["score_pct"] for s in pct["recent_scores"]] == [72.0, 61.0, 55.5]
    assert set(pct["recent_scores"][0]) == {"attempt_id", "score_pct", "submitted_at"}
    eng = next(s for s in _sections(sb) if s["section_id"] == "s-eng")
    assert eng["subject_test"]["recent_scores"] == []


def test_options_without_a_user_have_no_history():
    assert svc.recent_test_scores(_sb(), user_id=None, exam_id=EXAM) == {}


# ── readiness report (M8) ───────────────────────────────────────────────────

def test_readiness_report_carries_the_fixed_test_reasons():
    sb = _sb(per_subject=24, bank_over=_banded())
    report = diagnostics.assemble_mock_readiness_report(
        sb, exam_id=EXAM, exam_phase_id=PHASE, selectable_statuses=["published"],
        verified_status="verified", min_per_section=30, min_locked_coverage=1,
    )
    fixed = {f["section_id"]: f for f in report["phases"][0]["fixed_tests"]}
    assert fixed["s-quant"]["subject_25"] == {
        "needs": 25, "available": 24, "ready": False, "reasons": ["needs_25"],
        "by_band": {"easy": 8, "medium": 8, "hard": 8},
    }
    by_topic = {t["topic_id"]: t for t in fixed["s-quant"]["topic_10"]}
    pct_bands = Counter(q.get("difficulty") for q in sb.db["mock_question_bank"]
                        if q["subject_id"] == "subj-quant" and q.get("microtopic_id") == "t-pct")
    assert by_topic["t-pct"] == {"topic_id": "t-pct", "needs": 10, "available": 8,
                                 "ready": False, "reasons": ["needs_10"],
                                 "by_band": {b: pct_bands.get(b, 0) for b in BANDS}}
    on_top_a = sum(1 for q in sb.db["mock_question_bank"]
                   if q["subject_id"] == "subj-quant" and q["topic_id"] == "top-a")
    assert 0 < on_top_a < 10 and by_topic["top-a"]["available"] == on_top_a


# ── result: accuracy per difficulty band ────────────────────────────────────

def test_difficulty_breakdown_per_band():
    per_question = (
        [{"difficulty": "easy", "is_correct": True}] * 2 + [{"difficulty": "easy", "is_correct": False}]
        + [{"difficulty": "medium", "is_correct": None}] * 4
        + [{"difficulty": None, "is_correct": True}]
        + [{"difficulty": "hard", "is_correct": False}] * 2
    )
    assert mock_engine._difficulty_breakdown(per_question) == [
        {"band": "easy", "questions": 3, "correct": 2, "wrong": 1, "unattempted": 0, "accuracy_pct": 66.7},
        {"band": "medium", "questions": 5, "correct": 1, "wrong": 0, "unattempted": 4, "accuracy_pct": 100.0},
        {"band": "hard", "questions": 2, "correct": 0, "wrong": 2, "unattempted": 0, "accuracy_pct": 0.0},
    ]


def test_result_reports_the_test_kind_mix_and_band_accuracy():
    sb = _sb(per_subject=90, bank_over=_banded(micro_every=1))
    sb.db.setdefault("mock_attempt_summary", [])
    sb.db.setdefault("mock_attempt_section_breakdown", [])
    res = _start(sb, mode="topic", section_id="s-quant", test_kind="topic_10", topic_id="t-pct")
    _submit(sb, res["attempt_id"], correct=True)
    result = mock_engine.get_result(sb, USER, res["attempt_id"])
    assert (result["mode"], result["test_kind"]) == ("topic", "topic_10")
    assert result["difficulty_mix"]["actual"] == {"easy": 3, "medium": 4, "hard": 3}
    assert [(b["band"], b["questions"], b["accuracy_pct"]) for b in result["difficulty_breakdown"]] == [
        ("easy", 3, 100.0), ("medium", 4, 100.0), ("hard", 3, 100.0),
    ]
    # Every other attempt: no band breakdown.
    short = _start(sb, mode="short")
    _submit(sb, short["attempt_id"])
    other = mock_engine.get_result(sb, USER, short["attempt_id"])
    assert (other["test_kind"], other["difficulty_mix"], other["difficulty_breakdown"]) == (None, None, None)


# ── MOCK-SIZE-1-FIX1 X2: the pre-MOCK-SIZE-1 body and options keys still work ──


def test_old_body_with_one_topic_id_starts_the_topic_test():
    sb = _sb(per_subject=90, bank_over=_banded(micro_every=1))
    r = _post(sb, mode="topic", section_id="s-quant", topic_ids=["t-pct"], question_count=30)
    assert r.status_code == 200, r.text
    res = r.json()
    # question_count is ignored: the kind fixes the length.
    assert (res["test_kind"], res["question_count"]) == ("topic_10", 10)
    assert _snap(sb, res["attempt_id"])["topic_filter"] == {"section_id": "s-quant", "topic_ids": ["t-pct"]}


@pytest.mark.parametrize("extra", [{}, {"topic_ids": []}, {"topic_ids": None}, {"question_count": 10}])
def test_old_body_with_no_topic_ids_starts_the_subject_test(extra):
    sb = _sb(per_subject=90, bank_over=_banded())
    r = _post(sb, mode="topic", section_id="s-quant", **extra)
    assert r.status_code == 200, r.text
    assert (r.json()["test_kind"], r.json()["question_count"]) == ("subject_25", 25)


def test_old_body_with_two_or_more_topic_ids_is_422_with_a_clear_message():
    sb = _sb(per_subject=90, bank_over=_banded())
    before = len(sb.db.get("mock_attempts") or [])
    r = _post(sb, mode="topic", section_id="s-quant", topic_ids=["top-a", "t-pct"], question_count=10)
    assert r.status_code == 422
    assert r.json()["detail"] == (
        "A topic test covers one topic. Choose one topic, or none for the whole-subject test."
    )
    assert len(sb.db.get("mock_attempts") or []) == before


def test_new_body_wins_over_old_keys_and_other_modes_ignore_them():
    sb = _sb(per_subject=90, bank_over=_banded(micro_every=1))
    r = _post(sb, mode="topic", section_id="s-quant", test_kind="subject_25", topic_ids=["x", "y"])
    assert r.status_code == 200 and r.json()["test_kind"] == "subject_25"
    r = _post(sb, mode="short", topic_ids=["x", "y"], question_count=7)
    assert r.status_code == 200 and "test_kind" not in r.json()


def test_options_keep_the_old_topic_section_keys():
    sb = _sb(per_subject=90, bank_over=_banded())
    quant = _quant(sb)
    assert quant["usable"] == quant["subject_test"]["available"] == 90
    assert quant["question_counts"] == [10, 25]
    assert quant["time_limit_mins_by_count"] == {"10": 6, "25": 15}
    assert all({"id", "name"} <= set(t) for t in quant["topics"])
    thin_sb = _sb(per_subject=24, bank_over=_banded())
    thin_sb.db["topics"].append(TOP_A)
    thin = _quant(thin_sb)
    assert thin["usable"] == 24
    # Neither the subject test (24 of 25) nor Arithmetic (6 of 10) can start.
    assert thin["question_counts"] == []
    assert thin["time_limit_mins_by_count"] == {"10": 6, "25": 15}

