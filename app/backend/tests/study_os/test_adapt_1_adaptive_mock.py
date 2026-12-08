"""ADAPT-1 — adaptive mock mode (per-aspirant topic mix on the short-mock shell).

Signals (cold start, accuracy, roadmap buckets), A10 section eligibility, the
S4 allocation (exploration, buckets, ≤3 per topic, shortfall fill), the A11
difficulty guard, EXPO-1 inside adaptive picks, the start path, options, and
A8 (adaptive never feeds full-mock trends). In-memory SBStub; no live DB.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.study_os import adaptive_mix as amix
from app.study_os import adaptive_signals as asig
from app.study_os import generated_mock_attempt as svc
from app.study_os import mock_exposure as mx
from app.study_os import mock_modes as mm
from app.study_os import mock_trend_mode as mtm
from app.study_os import roadmap
from app.study_os.mock_blueprint_selection import build_blueprint_with_selection
from tests.study_os.test_mock_fix_2_modes import EXAM, PHASE, USER, _sb

NOW = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
TOPICS_PER_SUBJECT = 10
SUBJECTS = ["subj-reason", "subj-ga", "subj-quant", "subj-eng"]

_THRESHOLDS = dict(
    selectable_statuses=["published"], verified_status="verified",
    min_per_section=30, min_locked_coverage=1,
)


def _topic(subj: str, k: int) -> str:
    return f"{subj}-t{k}"


def _topic_sb(*, deep_topics: int = TOPICS_PER_SUBJECT, per_subject: int = 100):
    """SSC tier-i world; each subject's bank spread over 10 topics.

    ``deep_topics`` topics get 15 rows each; the rest share what is left (≤ 8
    each), so exactly ``deep_topics`` of 10 topics clear ADAPT_MIN_TOPIC_POOL.
    """

    def over(subj):
        def f(i):
            j = i % per_subject
            if j < deep_topics * 15:
                k = j // 15
            else:
                rest = TOPICS_PER_SUBJECT - deep_topics
                k = deep_topics + (j - deep_topics * 15) % max(rest, 1)
            return {"topic_id": _topic(subj, k)}
        return f

    sb = _sb(per_subject=per_subject, bank_over={s: over(s) for s in SUBJECTS})
    if deep_topics < TOPICS_PER_SUBJECT:
        # Cap the shallow topics at 8 rows each.
        keep, seen = [], {}
        for q in sb.db["mock_question_bank"]:
            t = q["topic_id"]
            idx = int(t.rsplit("t", 1)[1])
            seen[t] = seen.get(t, 0) + 1
            if idx >= deep_topics and seen[t] > 8:
                continue
            keep.append(q)
        sb.db["mock_question_bank"] = keep
    return sb


def _history(sb, n_answered: int, *, exam_id=EXAM, topic_id="hist-topic", correct=True, at_days=60):
    """One submitted generated attempt on ``exam_id`` with ``n_answered`` answers."""
    aid = f"hist-{exam_id}-{len(sb.db['mock_attempts'])}"
    sb.db["mock_attempts"].append({
        "id": aid, "user_id": USER, "status": "submitted",
        "submitted_at": (datetime.now(timezone.utc) - timedelta(days=at_days)).isoformat(),
        "template_id": None, "generated_blueprint_id": "bp-hist",
        "template_snapshot": {"exam_id": exam_id, "mode": "short"},
    })
    for i in range(n_answered):
        sb.db["mock_attempt_responses"].append({
            "attempt_id": aid, "question_id": f"hq-{aid}-{i}",
            "selected_option_id": "o", "is_correct": correct,
            "question_snapshot": {"topic_id": topic_id, "microtopic_id": None},
        })
    return aid


@pytest.fixture(autouse=True)
def _no_roadmap(monkeypatch):
    """build_roadmap is exercised in its own tests; here it is a fixed input."""
    calls = []

    def fake(sb, user_id, exam_id, *, now=None):
        calls.append((user_id, exam_id))
        return {"subjects": []}

    monkeypatch.setattr(roadmap, "build_roadmap", fake)
    return calls


def _signals(**kw) -> asig.AdaptiveSignals:
    sig = asig.AdaptiveSignals(total_answered_on_exam=100)
    for k, v in kw.items():
        setattr(sig, k, v)
    return sig


def _rows(topic, n, *, difficulty="medium", prefix=None):
    return [
        {"id": f"{prefix or topic}-{i:02d}", "topic_id": topic, "difficulty": difficulty, "source_kind": "authored"}
        for i in range(n)
    ]


def _short_targets(sections):
    return mm.section_targets(mm.MODE_SHORT, sections)


def _build(sb, **kw):
    return build_blueprint_with_selection(
        sb, exam_id=EXAM, exam_phase_id=PHASE, user_id=USER,
        targets_for=_short_targets, **_THRESHOLDS, **kw,
    )


# ── mode registration ───────────────────────────────────────────────────────

def test_adaptive_uses_the_short_targets_and_time_exactly():
    secs = [
        {"section_id": f"s{i}", "question_count": 25, "duration_mins": 15} for i in range(4)
    ]
    assert mm.MODE_ADAPTIVE in mm.MODES
    assert mm.section_targets("adaptive", secs) == mm.section_targets("short", secs)
    t = mm.section_targets("short", secs)
    kw = dict(phase_duration_mins=60, has_excluded_sections=False)
    assert mm.time_limit("adaptive", secs, t, **kw) == mm.time_limit("short", secs, t, **kw)


def test_personalized_source_is_refused_for_other_modes():
    with pytest.raises(mm.ModeRequestInvalid):
        svc.persist_and_start(_topic_sb(), user_id=USER, exam_id=EXAM, exam_phase_id=PHASE,
                              mode="short", source="personalized")


# ── signals + cold start ────────────────────────────────────────────────────

def test_cold_start_29_answered_is_not_offered():
    sb = _topic_sb()
    _history(sb, 29)
    before = (len(sb.db["mock_attempts"]), len(sb.db["mock_generated_blueprints"]))
    res = svc.persist_and_start(sb, user_id=USER, exam_id=EXAM, exam_phase_id=PHASE, mode="adaptive")
    assert res["outcome"] == "blocked"
    assert res["reasons"] == ["adaptive_cold_start"] and res["answers_needed"] == 1
    assert res["message"] == "Answer 1 more questions on this exam (a Short mock is a good start)"
    assert (len(sb.db["mock_attempts"]), len(sb.db["mock_generated_blueprints"])) == before


def test_answers_on_another_exam_do_not_count_for_cold_start():
    sb = _topic_sb()
    _history(sb, 50, exam_id="other-exam")
    sig = asig.load_signals(sb, USER, EXAM)
    assert sig.total_answered_on_exam == 0 and sig.cold_start
    assert sig.answered["hist-topic"] == 50  # accuracy still counts every exam


def test_30_answered_is_offered_and_starts():
    sb = _topic_sb()
    _history(sb, 30)
    res = svc.persist_and_start(sb, user_id=USER, exam_id=EXAM, exam_phase_id=PHASE, mode="adaptive")
    assert res["outcome"] == "ready" and res["mode"] == "adaptive"
    assert res["question_count"] == 25
    att = next(a for a in sb.db["mock_attempts"] if a["id"] == res["attempt_id"])
    snap = att["template_snapshot"]
    assert snap["mode"] == "adaptive"
    assert [s["question_count"] for s in snap["sections"]] == [7, 6, 6, 6]
    assert snap["time_limit_mins"] == 17
    bp = next(b for b in sb.db["mock_generated_blueprints"] if b["id"] == res["blueprint_id"])
    assert bp["source"] == "personalized"
    plan = snap["adaptive_plan"]
    assert [p["section_id"] for p in plan] == ["s-reason", "s-ga", "s-quant", "s-eng"]
    assert all(p["eligible"] for p in plan)
    for p, n in zip(plan, [7, 6, 6, 6]):
        # every topic is 'new' (no answers on them, not studied)
        assert {t["reason"] for t in p["topics"]} == {"new"}
        assert sum(t["count"] for t in p["topics"]) + p["shortfall_filled"] == n
        assert p["exploration_count"] == int(0.2 * n)
    assert mtm.attempt_mode(snap) == "adaptive"


def test_template_attempts_count_through_their_template_exam():
    sb = _topic_sb()
    sb.db["mock_templates"] = [{"id": "tpl-1", "exam_id": EXAM}]
    sb.db["mock_attempts"].append({
        "id": "a-tpl", "user_id": USER, "status": "submitted", "template_id": "tpl-1",
        "submitted_at": "2026-11-01T00:00:00+00:00", "template_snapshot": {"name": "Tpl"},
    })
    for i in range(30):
        sb.db["mock_attempt_responses"].append({
            "attempt_id": "a-tpl", "question_id": f"tq-{i}", "selected_option_id": "o",
            "is_correct": False, "question_snapshot": {"topic_id": "t-x"},
        })
    sig = asig.load_signals(sb, USER, EXAM)
    assert sig.total_answered_on_exam == 30
    assert (sig.answered["t-x"], sig.correct.get("t-x", 0)) == (30, 0)


def test_signal_loader_reads_each_store_once_and_roadmap_once(_no_roadmap):
    sb = _topic_sb()
    sb.db["mock_templates"] = [{"id": "tpl-1", "exam_id": EXAM}]
    _history(sb, 10)
    _history(sb, 10)
    sb.db["mock_attempts"].append({
        "id": "a-tpl", "user_id": USER, "status": "submitted", "template_id": "tpl-1",
        "submitted_at": "2026-11-01T00:00:00+00:00", "template_snapshot": {},
    })
    sb.reads.clear()
    asig.load_signals(sb, USER, EXAM)
    assert sb.reads["mock_attempts"] == 1
    assert sb.reads["mock_templates"] == 1
    assert sb.reads["mock_attempt_responses"] == 1
    assert _no_roadmap == [(USER, EXAM)]


def test_microtopic_rolls_up_to_its_roadmap_macro(monkeypatch):
    monkeypatch.setattr(roadmap, "build_roadmap", lambda *a, **k: {"subjects": [{"macros": [
        {"topic_id": "macro", "name": "Macro", "state": "studied", "weak": False, "revise": True,
         "micros": [{"topic_id": "micro", "name": "Micro"}]},
    ]}]})
    sb = _topic_sb()
    aid = _history(sb, 0)
    sb.db["mock_attempt_responses"] += [
        {"attempt_id": aid, "question_id": "x1", "selected_option_id": "o", "is_correct": True,
         "question_snapshot": {"topic_id": "micro", "microtopic_id": None}},
        {"attempt_id": aid, "question_id": "x2", "selected_option_id": "o", "is_correct": False,
         "question_snapshot": {"topic_id": None, "microtopic_id": "micro"}},
    ]
    sig = asig.load_signals(sb, USER, EXAM)
    assert sig.answered == {"macro": 2} and sig.correct == {"macro": 1}
    assert sig.node_for("micro") == "macro" and sig.names["macro"] == "Macro"
    assert sig.bucket("macro") == asig.REASON_REVISE


# ── A10 section eligibility ─────────────────────────────────────────────────

def test_section_with_5_of_10_deep_topics_is_not_adaptable_and_equals_short():
    sb = _topic_sb(deep_topics=5)
    sig = _signals()
    adaptive = _build(sb, seen={}, seed="bp-1", adaptive=sig)
    short = _build(sb, seen={}, seed="bp-1")
    assert adaptive["question_ids"] == short["question_ids"]
    for s in adaptive["selector_snapshot"]["sections"]:
        assert s["adaptive"]["eligible"] is False
        assert s["adaptive"]["reason"] == "section_not_adaptable"
        assert (s["adaptive"]["topics_in_section"], s["adaptive"]["topics_deep"]) == (10, 5)


def test_section_with_7_of_10_deep_topics_is_adaptable():
    sb = _topic_sb(deep_topics=7)
    out = _build(sb, seen={}, seed="bp-1", adaptive=_signals())
    for s in out["selector_snapshot"]["sections"]:
        assert s["adaptive"]["eligible"] is True
        assert s["adaptive"]["topics_deep"] == 7


def test_no_adaptable_section_refuses_the_start():
    sb = _topic_sb(deep_topics=5)
    _history(sb, 40)
    res = svc.persist_and_start(sb, user_id=USER, exam_id=EXAM, exam_phase_id=PHASE, mode="adaptive")
    assert res["outcome"] == "blocked"
    assert res["reasons"] == ["adaptive_no_eligible_section"]
    assert res["message"] == "Not enough questions per topic for this exam yet"
    assert not sb.db["mock_generated_blueprints"]


# ── S4 allocation ───────────────────────────────────────────────────────────

def _pool(*topics, n=9):
    return [r for t in topics for r in _rows(t, n)]


def test_weak_topic_is_picked_before_a_revise_topic():
    sig = _signals(
        answered={"weak": 5}, correct={"weak": 2},
        roadmap={"rev": {"state": "mastered", "revise": True}},
    )
    picked, plan, _ = amix.plan_section(_pool("weak", "rev"), 4, signals=sig, seed="s", now=NOW)
    assert [p["reason"] for p in plan] == ["weak", "due_for_revision"]
    assert [p["count"] for p in plan] == [3, 1]
    assert all(i.startswith("weak") for i in picked[:3])


def test_40_percent_over_2_answered_is_not_weak():
    sig = _signals(
        answered={"weak": 2}, correct={"weak": 0},
        roadmap={"rev": {"state": "mastered", "revise": True}},
    )
    assert not sig.is_weak("weak") and sig.bucket("weak") is None
    _, plan, _ = amix.plan_section(_pool("weak", "rev"), 4, signals=sig, seed="s", now=NOW)
    assert [(p["topic_id"], p["reason"], p["count"]) for p in plan] == [("rev", "due_for_revision", 3)]


def test_studied_but_untested_and_new_buckets():
    sig = _signals(roadmap={"read": {"state": "studied"}})
    assert sig.bucket("read") == "not_yet_tested"
    assert sig.bucket("fresh") == "new"


def test_exploration_quota_cap_per_topic_and_total():
    sig = _signals(
        answered={"w1": 6, "w2": 6}, correct={"w1": 1, "w2": 2},
    )
    pool = _pool("w1", "w2", "n1", "n2", "n3", "n4")
    picked, plan, exploration = amix.plan_section(pool, 10, signals=sig, seed="s", now=NOW)
    assert exploration == 2  # floor(0.2 × 10)
    counts = {p["topic_id"]: p["count"] for p in plan}
    assert max(counts.values()) <= 3
    assert sum(counts.get(t, 0) for t in ("n1", "n2", "n3", "n4")) == 2
    assert counts["w1"] == 3 and counts["w2"] == 3  # weak, lowest accuracy first
    assert len(picked) == 8 and len(set(picked)) == 8
    # Exploration quota with no 'new' topic returns its slots to the buckets.
    _, _, none_new = amix.plan_section(_pool("w1", "w2"), 10, signals=sig, seed="s", now=NOW)
    assert none_new == 0


def test_shortfall_is_filled_by_short_selection_without_duplicates():
    sb = _topic_sb(deep_topics=10)
    # Every topic answered well except one weak topic per subject → 3 adaptive
    # picks per section, the rest is SHORT fill.
    answered = {_topic(s, k): 10 for s in SUBJECTS for k in range(TOPICS_PER_SUBJECT)}
    correct = dict(answered)
    for s in SUBJECTS:
        correct[_topic(s, 0)] = 2
    sig = _signals(answered=answered, correct=correct)
    out = _build(sb, seen={}, seed="bp-9", adaptive=sig)
    ids = out["question_ids"]
    assert len(ids) == len(set(ids)) == 25
    for s in out["selector_snapshot"]["sections"]:
        a = s["adaptive"]
        assert a["eligible"] and a["adaptive_count"] == 3
        assert a["shortfall_filled"] == s["question_count"] - 3
        assert s["selected_count"] == s["question_count"]
        assert a["topics"] == [{"topic_id": _topic(s["subject_id"], 0), "topic_name": None,
                                "reason": "weak", "count": 3}]


def test_every_eligible_section_hits_the_short_target_exactly():
    sb = _topic_sb(deep_topics=7)
    out = _build(sb, seen={}, seed="bp-2", adaptive=_signals())
    short = _build(sb, seen={}, seed="bp-2")
    assert [s["selected_count"] for s in out["selector_snapshot"]["sections"]] == \
        [s["selected_count"] for s in short["selector_snapshot"]["sections"]] == [7, 6, 6, 6]


# ── A11 difficulty guard ────────────────────────────────────────────────────

def test_weak_topic_gets_easy_medium_before_hard():
    sig = _signals(answered={"w": 5}, correct={"w": 1})
    pool = _rows("w", 1, difficulty="easy", prefix="we") + _rows("w", 1, difficulty=None, prefix="wn") \
        + _rows("w", 8, difficulty="hard", prefix="wh")
    picked, _, _ = amix.plan_section(pool, 3, signals=sig, seed="s", now=NOW)
    assert {p[:2] for p in picked[:2]} == {"we", "wn"}
    assert picked[2].startswith("wh")


def test_weak_topic_with_only_hard_gets_hard():
    sig = _signals(answered={"w": 5}, correct={"w": 1})
    picked, plan, _ = amix.plan_section(_rows("w", 9, difficulty="hard"), 3, signals=sig, seed="s", now=NOW)
    assert len(picked) == 3 and plan[0]["reason"] == "weak"


# ── EXPO-1 inside adaptive picks ────────────────────────────────────────────

def test_cooling_rows_are_not_adaptive_picks_and_seed_is_replay_safe():
    sig = _signals(answered={"w": 5}, correct={"w": 1})
    pool = _rows("w", 9)
    seen = {r["id"]: mx.SeenEntry(NOW - timedelta(days=1), True) for r in pool[:7]}
    picked, plan, _ = amix.plan_section(pool, 3, signals=sig, seen=seen, seed="s", now=NOW)
    assert set(picked) == {"w-07", "w-08"} and plan[0]["count"] == 2
    again, _, _ = amix.plan_section(list(reversed(pool)), 3, signals=sig, seen=seen, seed="s", now=NOW)
    assert again == picked


def test_same_seed_identical_adaptive_selection_end_to_end():
    sb = _topic_sb(deep_topics=7)
    sig = _signals(answered={_topic("subj-quant", 1): 5}, correct={})
    a = _build(sb, seen={}, seed="bp-7", adaptive=sig)
    b = _build(sb, seen={}, seed="bp-7", adaptive=sig)
    c = _build(sb, seen={}, seed="bp-8", adaptive=sig)
    assert a["question_ids"] == b["question_ids"] != c["question_ids"]


def test_adaptive_start_respects_cooldown_from_the_previous_attempt():
    sb = _topic_sb()
    _history(sb, 30)
    first = svc.persist_and_start(sb, user_id=USER, exam_id=EXAM, exam_phase_id=PHASE, mode="adaptive")
    for a in sb.db["mock_attempts"]:
        if a["id"] == first["attempt_id"]:
            a["status"], a["submitted_at"] = "submitted", datetime.now(timezone.utc).isoformat()
    for r in sb.db["mock_attempt_responses"]:
        if r["attempt_id"] == first["attempt_id"]:
            r["selected_option_id"], r["is_correct"] = "o", True
    second = svc.persist_and_start(sb, user_id=USER, exam_id=EXAM, exam_phase_id=PHASE, mode="adaptive")
    pick = lambda aid: {r["question_id"] for r in sb.db["mock_attempt_responses"] if r["attempt_id"] == aid}  # noqa: E731
    assert pick(first["attempt_id"]).isdisjoint(pick(second["attempt_id"]))


# ── shipped modes unchanged ─────────────────────────────────────────────────

def test_short_selection_without_adaptive_has_no_adaptive_record():
    sb = _topic_sb()
    out = _build(sb, seen={}, seed="bp-1")
    for s in out["selector_snapshot"]["sections"]:
        assert "adaptive" not in s
        pers = next(r for r in s["rungs"] if r["rung"] == "personalization")
        assert pers["status"] == "inert_a_pr5_not_implemented"


def test_short_start_is_unaffected_by_history_that_would_drive_adaptive():
    sb1, sb2 = _topic_sb(), _topic_sb()
    _history(sb2, 40, topic_id=_topic("subj-quant", 1), correct=False)
    seed = "fixed"
    a = _build(sb1, seen={}, seed=seed)
    b = _build(sb2, seen={}, seed=seed)
    assert a["question_ids"] == b["question_ids"]


# ── options ─────────────────────────────────────────────────────────────────

def _adaptive_option(sb):
    out = svc.build_mode_options(sb, exam_id=EXAM, user_id=USER)
    return out["phases"][0]["modes"]["adaptive"]


def test_options_adaptive_cold_start():
    sb = _topic_sb()
    _history(sb, 12)
    opt = _adaptive_option(sb)
    assert opt["ready"] is False and opt["reasons"] == ["adaptive_cold_start"]
    assert opt["answers_needed"] == 18
    assert opt["message"] == "Answer 18 more questions on this exam (a Short mock is a good start)"
    assert (opt["question_count"], opt["time_limit_mins"]) == (25, 17)


def test_options_adaptive_ready_and_no_eligible_section():
    sb = _topic_sb()
    _history(sb, 30)
    opt = _adaptive_option(sb)
    assert opt["ready"] is True and opt["reasons"] == [] and opt["answers_needed"] == 0
    assert all(s["adaptable"] for s in opt["sections"])
    thin = _topic_sb(deep_topics=5)
    _history(thin, 30)
    opt = _adaptive_option(thin)
    assert opt["ready"] is False and opt["reasons"] == ["adaptive_no_eligible_section"]
    assert opt["message"] == "Not enough questions per topic for this exam yet"


def test_options_adaptive_not_ready_when_short_is_not():
    sb = _sb(per_subject=3)
    _history(sb, 30)
    out = svc.build_mode_options(sb, exam_id=EXAM, user_id=USER)
    modes = out["phases"][0]["modes"]
    assert modes["short"]["ready"] is False
    assert modes["adaptive"]["ready"] is False
    assert modes["adaptive"]["reasons"] == modes["short"]["reasons"]


# ── A8: adaptive never feeds full-mock trends or drift ─────────────────────

def test_effective_mode_adaptive_is_excluded_from_full_trends():
    snap = {"mode": "adaptive", "source": "personalized"}
    assert mtm.attempt_mode(snap) == "adaptive"
    assert mtm.effective_mode({"mode": "adaptive"}) == "adaptive"
    assert mtm.effective_mode({"mode": None, "mock_attempt_id": "a"}, snap) == "adaptive"
    rows = [{"id": "m1", "mode": "adaptive"}, {"id": "m2", "mode": "full"}]
    assert [r["id"] for r in mtm.only_mode(None, rows, mtm.MODE_FULL)] == ["m2"]


def test_attempt_and_result_expose_the_adaptive_plan():
    from app.study_os import mock_engine as engine

    sb = _topic_sb()
    _history(sb, 30)
    res = svc.persist_and_start(sb, user_id=USER, exam_id=EXAM, exam_phase_id=PHASE, mode="adaptive")
    att = engine.get_attempt(sb, USER, res["attempt_id"])
    assert att["mode"] == "adaptive"
    assert att["adaptive_plan"][0]["topics"][0]["reason"] == "new"
