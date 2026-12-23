"""EXPO-1 — exposure cooldown + seeded question order for generated mocks.

The seen-set loader, the cooldown rung (windows, oldest-first refill, count
unchanged), the seeded order (replay-safe), readiness independence, and the
real start path for short / topic mocks on the in-memory SBStub.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.study_os import mock_exposure as mx
from app.study_os.mock_blueprint_selection import _select_section, build_blueprint_with_selection
from tests.study_os.test_mock_fix_2_modes import EXAM, PHASE, USER, _sb, _start

NOW = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)

_THRESHOLDS = dict(
    selectable_statuses=["published"],
    verified_status="verified",
    min_per_section=30,
    min_locked_coverage=1,
)


def _rows(*ids):
    return [{"id": i, "difficulty": "medium", "source_kind": "authored"} for i in ids]


def _seen(days_ago: float, correct: bool) -> mx.SeenEntry:
    return mx.SeenEntry(NOW - timedelta(days=days_ago), correct)


def _submit(sb, attempt_id, *, days_ago=0.0, correct=True):
    """Mark an attempt submitted with every response answered."""
    at = (datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat()
    for a in sb.db["mock_attempts"]:
        if a["id"] == attempt_id:
            a["status"], a["submitted_at"] = "submitted", at
    for r in sb.db["mock_attempt_responses"]:
        if r["attempt_id"] == attempt_id:
            r["selected_option_id"] = f"opt-{r['question_id']}-2"
            r["is_correct"] = correct


def _picked(sb, attempt_id):
    return {r["question_id"] for r in sb.db["mock_attempt_responses"] if r["attempt_id"] == attempt_id}


def _build(sb, *, seen=None, seed=None, **kw):
    return build_blueprint_with_selection(
        sb, exam_id=EXAM, exam_phase_id=PHASE, user_id=USER, seen=seen, seed=seed,
        **_THRESHOLDS, **kw,
    )


# ── constants ───────────────────────────────────────────────────────────────

def test_cooldown_windows():
    assert (mx.COOLDOWN_CORRECT_DAYS, mx.COOLDOWN_WRONG_DAYS) == (30, 7)


# ── cooldown windows ────────────────────────────────────────────────────────

def test_correct_10_days_ago_excluded_31_days_ago_eligible():
    seen = {"a": _seen(10, True), "b": _seen(31, True)}
    ids, rungs = _select_section(
        _rows("a", "b", "c"), 2, source_mix=None, difficulty_mix=None, seen=seen, now=NOW,
    )
    assert set(ids) == {"b", "c"}
    assert rungs[0] == {
        "rung": "exposure_cooldown", "status": "applied", "relaxed": False,
        "cooldown_excluded": 1, "cooldown_refill": 0,
    }


def test_wrong_3_days_ago_excluded_8_days_ago_eligible():
    seen = {"a": _seen(3, False), "b": _seen(8, False)}
    ids, _ = _select_section(
        _rows("a", "b", "c"), 2, source_mix=None, difficulty_mix=None, seen=seen, now=NOW,
    )
    assert set(ids) == {"b", "c"}


def test_exhausted_pool_refills_oldest_first_and_keeps_the_count():
    pool = _rows("fresh", "c5", "w5", "c20", "w2")
    seen = {
        "c20": _seen(20, True),
        "w2": _seen(2, False),
        # same answer time: wrong refills before correct
        "c5": _seen(5, True),
        "w5": _seen(5, False),
    }
    without, _ = _select_section(pool, 4, source_mix=None, difficulty_mix=None)
    ids, rungs = _select_section(pool, 4, source_mix=None, difficulty_mix=None, seen=seen, now=NOW)
    assert len(ids) == len(without) == 4
    assert ids == ["fresh", "c20", "w5", "c5"]
    assert rungs[0]["cooldown_excluded"] == 4
    assert rungs[0]["cooldown_refill"] == 3
    assert rungs[0]["relaxed"] is True


def test_cooldown_refill_respects_difficulty_ladder_on_fresh_rows_first():
    pool = [
        {"id": "e1", "difficulty": "easy"}, {"id": "e2", "difficulty": "easy"},
        {"id": "h1", "difficulty": "hard"}, {"id": "h2", "difficulty": "hard"},
    ]
    seen = {"e1": _seen(1, True)}
    ids, _ = _select_section(
        pool, 3, source_mix=None, difficulty_mix={"easy": 0.5, "hard": 0.5}, seen=seen, now=NOW,
    )
    assert "e1" not in ids and len(ids) == 3


def test_without_a_seen_set_the_rung_stays_inert():
    _, rungs = _select_section(_rows("a"), 1, source_mix=None, difficulty_mix=None)
    assert rungs[0]["status"] == "inert_a_pr4_not_implemented"


# ── seeded order ────────────────────────────────────────────────────────────

def test_same_seed_same_order_whatever_the_input_order():
    rows = _rows(*[f"q{i}" for i in range(30)])
    a = mx.seeded_order(rows, "attempt-1")
    b = mx.seeded_order(list(reversed(rows)), "attempt-1")
    c = mx.seeded_order(rows, "attempt-2")
    assert a == b
    assert a != c
    assert a != rows


def test_same_seed_yields_identical_selection():
    sb = _sb()
    seen = {"q-0001": _seen(1, True)}
    one = _build(sb, seen=seen, seed="bp-1")
    two = _build(sb, seen=seen, seed="bp-1")
    other = _build(sb, seen=seen, seed="bp-2")
    assert one["question_ids"] == two["question_ids"]
    assert one["question_ids"] != other["question_ids"]
    assert len(one["question_ids"]) == len(other["question_ids"]) == 100


# ── readiness ───────────────────────────────────────────────────────────────

def test_readiness_is_identical_with_and_without_history():
    sb = _sb()
    bank = [q["id"] for q in sb.db["mock_question_bank"]]
    # build_blueprint_with_selection reads the wall clock (no `now` parameter),
    # so history must be relative to real time, not the fixed NOW, or wrong
    # answers stop cooling 7 days after NOW (EXPO-FIX-1).
    real_now = datetime.now(timezone.utc)
    heavy = {qid: mx.SeenEntry(real_now - timedelta(days=1), i % 2 == 0)
             for i, qid in enumerate(bank)}  # everything cooling
    plain = _build(sb, seen={}, seed="bp-x")
    hist = _build(sb, seen=heavy, seed="bp-x")
    assert hist["readiness_snapshot"] == plain["readiness_snapshot"]
    assert hist["outcome"] == plain["outcome"] == "ready"

    def counts(p):
        return [
            (s["section_id"], s["eligible_pool_count"], s["selected_count"], s["shortfall"])
            for s in p["selector_snapshot"]["sections"]
        ]

    assert counts(hist) == counts(plain)
    assert all(s["cooldown_refill"] == 25 for s in hist["selector_snapshot"]["sections"])
    assert all(s["cooldown_excluded"] == 35 for s in hist["selector_snapshot"]["sections"])


def test_short_mock_readiness_is_unchanged_by_history():
    fresh = _sb()
    r1 = _start(fresh, mode="short")
    used = _sb()
    first = _start(used, mode="short")
    _submit(used, first["attempt_id"])
    r2 = _start(used, mode="short")
    rs1 = fresh.db["mock_generated_blueprints"][0]["readiness_snapshot"]
    rs2 = used.db["mock_generated_blueprints"][1]["readiness_snapshot"]
    assert rs1["mode"] == rs2["mode"]
    assert r1["question_count"] == r2["question_count"] == 25


# ── start path ──────────────────────────────────────────────────────────────

def test_two_consecutive_short_mocks_get_different_questions():
    sb = _sb()
    first = _start(sb, mode="short")
    _submit(sb, first["attempt_id"], correct=True)
    second = _start(sb, mode="short")
    assert first["outcome"] == second["outcome"] == "ready"
    a, b = _picked(sb, first["attempt_id"]), _picked(sb, second["attempt_id"])
    assert len(a) == len(b) == 25
    assert a.isdisjoint(b)
    snap = next(x for x in sb.db["mock_attempts"] if x["id"] == second["attempt_id"])["template_snapshot"]
    assert [(s["cooldown_excluded"], s["cooldown_refill"]) for s in snap["sections"]] == [
        (7, 0), (6, 0), (6, 0), (6, 0),
    ]


def test_the_blueprint_id_is_the_seed_and_is_persisted():
    sb = _sb()
    res = _start(sb, mode="short")
    bp = sb.db["mock_generated_blueprints"][0]
    assert bp["id"] == res["blueprint_id"]
    replay = _build(sb, seen={}, seed=res["blueprint_id"], targets_for=_short_targets)
    assert replay["question_ids"] == list(bp["question_ids"])


def _short_targets(sections):
    from app.study_os import mock_modes

    return mock_modes.section_targets("short", sections)


def test_an_old_correct_answer_is_back_in_the_pool():
    sb = _sb()
    first = _start(sb, mode="short")
    _submit(sb, first["attempt_id"], days_ago=31, correct=True)
    _ = _start(sb, mode="short")
    snap = sb.db["mock_attempts"][1]["template_snapshot"]
    assert all(s["cooldown_excluded"] == 0 for s in snap["sections"])


def test_topic_mode_honours_cooldown():
    sb = _sb(bank_over={"subj-quant": lambda i: {"microtopic_id": "t-pct"} if i % 35 < 25 else {}})
    kw = dict(mode="topic", section_id="s-quant", test_kind="topic_10", topic_id="t-pct")
    first = _start(sb, **kw)
    _submit(sb, first["attempt_id"], correct=False)
    second = _start(sb, **kw)
    a, b = _picked(sb, first["attempt_id"]), _picked(sb, second["attempt_id"])
    assert len(a) == len(b) == 10
    assert a.isdisjoint(b)
    # Third: 5 fresh t-pct rows left → 5 refilled from the cooling ones, still 10.
    _submit(sb, second["attempt_id"], correct=False)
    third = _start(sb, **kw)
    assert third["outcome"] == "ready" and third["question_count"] == 10
    snap = next(x for x in sb.db["mock_attempts"] if x["id"] == third["attempt_id"])["template_snapshot"]
    assert [(s["cooldown_excluded"], s["cooldown_refill"]) for s in snap["sections"]] == [(20, 5)]


# ── seen-set loader ─────────────────────────────────────────────────────────

def _history_sb():
    sb = _sb()
    sb.db["mock_attempts"] = [
        # generated mock
        {"id": "a-gen", "user_id": USER, "status": "submitted", "submitted_at": "2026-12-01T00:00:00+00:00",
         "generated_blueprint_id": "bp-1", "template_id": None},
        # template mock
        {"id": "a-tpl", "user_id": USER, "status": "submitted", "submitted_at": "2026-12-05T00:00:00+00:00",
         "generated_blueprint_id": None, "template_id": "tpl-1"},
        # PYQ practice (also a blueprint attempt over projected bank rows)
        {"id": "a-pyq", "user_id": USER, "status": "submitted", "submitted_at": "2026-11-20T00:00:00+00:00",
         "generated_blueprint_id": "bp-pyq", "template_id": None},
        {"id": "a-open", "user_id": USER, "status": "in_progress", "submitted_at": None},
        {"id": "a-other", "user_id": "someone-else", "status": "submitted",
         "submitted_at": "2026-12-06T00:00:00+00:00"},
    ]
    sb.db["mock_attempt_responses"] = [
        {"attempt_id": "a-gen", "question_id": "q-1", "selected_option_id": "o", "is_correct": True},
        {"attempt_id": "a-tpl", "question_id": "q-1", "selected_option_id": "o", "is_correct": False},
        {"attempt_id": "a-gen", "question_id": "q-2", "selected_option_id": None, "is_correct": None},
        {"attempt_id": "a-pyq", "question_id": "q-3", "selected_option_id": "o", "is_correct": True},
        {"attempt_id": "a-open", "question_id": "q-4", "selected_option_id": "o", "is_correct": True},
        {"attempt_id": "a-other", "question_id": "q-5", "selected_option_id": "o", "is_correct": True},
    ]
    return sb


def test_loader_maps_every_store_and_keeps_the_latest_answer():
    seen = mx.load_seen_set(_history_sb(), USER)
    assert set(seen) == {"q-1", "q-3"}
    assert seen["q-1"] == mx.SeenEntry(datetime(2026, 12, 5, tzinfo=timezone.utc), False)
    assert seen["q-3"].last_correct is True


def test_loader_issues_at_most_one_query_per_store():
    sb = _history_sb()
    sb.reads.clear()
    mx.load_seen_set(sb, USER)
    assert sb.reads["mock_attempts"] == 1
    assert sb.reads["mock_attempt_responses"] == 1
    assert set(sb.reads) == {"mock_attempts", "mock_attempt_responses"}


def test_loader_with_no_history_reads_responses_never():
    sb = _sb()
    sb.reads.clear()
    assert mx.load_seen_set(sb, USER) == {}
    assert sb.reads["mock_attempt_responses"] == 0
