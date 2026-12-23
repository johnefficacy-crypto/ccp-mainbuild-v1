"""MOCK-FIX-3 — locked timing blocks for generated mocks (D4, MF3-a..d).

A. the pure block-plan builder (``mock_modes.timing_blocks``);
B. the plan frozen at start through the real pipeline (deploy-order guard);
C. the server-authoritative runtime: advance, lazy expiry on read and save,
   auto-submit after the last block, idempotence and CAS races, the 409 grace;
D. CORR-1 time pressure per block.
"""
from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from app.study_os import mock_engine as engine
from app.study_os import mock_modes as mm
from app.study_os import timing_blocks as tb
from app.study_os.attempt_analytics.service import question_ran_out_of_time
from tests.study_os import test_mock_fix_2_modes as base
from tests.study_os import test_pattern_data_3_paper_time as pt
from tests.study_os.test_mock_engine import _client as engine_client

FULL, SHORT, TOPIC = mm.MODE_FULL, mm.MODE_SHORT, mm.MODE_TOPIC


def _plan(mode, secs, targets, *, phase=None, section_timing="composite", locks_available=True):
    timing = mm.time_limit(mode, secs, targets, phase_duration_mins=phase, has_excluded_sections=False)
    return mm.timing_blocks(mode, secs, targets, timing, section_timing=section_timing,
                            locks_available=locks_available)


def _shape(plan):
    return [(b["kind"], b["label"], b["section_ids"], b["duration_sec"]) for b in plan["blocks"]]


# ── A. block-plan builder ───────────────────────────────────────────────────

def test_composite_phase_without_papers_is_one_unlocked_block():
    secs = base._secs([25, 25], labels={0: "A", 1: "B"}, durs={0: 60, 1: 60})
    plan = _plan(FULL, secs, mm.section_targets(FULL, secs))
    assert plan["locked"] is False and plan["reason"] == "composite"
    assert _shape(plan) == [("phase", "Whole test", ["s0", "s1"], 7200)]


def test_sectional_flag_locks_each_section():
    secs = base._secs([25, 25], labels={0: "A", 1: "B"}, durs={0: 60, 1: 30})
    plan = _plan(FULL, secs, mm.section_targets(FULL, secs), section_timing="sectional")
    assert plan["locked"] is True and plan["section_timing"] == "sectional"
    assert _shape(plan) == [("section", "A", ["s0"], 3600), ("section", "B", ["s1"], 1800)]
    assert [b["block_index"] for b in plan["blocks"]] == [0, 1]


def test_papers_lock_at_the_paper_boundary_with_the_shared_time():
    plan = _plan(FULL, pt.SEBI, mm.section_targets(FULL, pt.SEBI))
    assert plan["locked"] is True
    assert _shape(plan) == [
        ("paper", "Paper 1", ["p1-0", "p1-1", "p1-2", "p1-3"], 3600),
        ("section", "Part 2", ["p2"], 2400),
    ]


@pytest.mark.parametrize("secs, expected", [
    (pt.SEBI, [16 * 60, 11 * 60]),
    (pt.PFRDA, [17 * 60, 11 * 60]),
    (pt.IFSCA, [17 * 60, 16 * 60]),
])
def test_short_mode_scales_each_block_from_the_rounded_up_section_times(secs, expected):
    targets = mm.short_targets(secs)
    plan = _plan(SHORT, secs, targets)
    assert plan["locked"] is True
    assert [b["duration_sec"] for b in plan["blocks"]] == expected
    timing = mm.time_limit(SHORT, secs, targets, phase_duration_mins=None, has_excluded_sections=False)
    assert sum(expected) == timing["time_limit_mins"] * 60


def test_topic_mock_never_locks():
    plan = _plan(TOPIC, pt.SEBI, {"p1-0": 10})
    assert plan["locked"] is False and plan["reason"] == "topic_mock"
    assert len(plan["blocks"]) == 1 and plan["blocks"][0]["kind"] == "phase"


def test_topic_mock_never_locks_even_on_a_sectional_phase():
    secs = base._secs([25, 25], durs={0: 30, 1: 30})
    plan = _plan(TOPIC, secs, {"s0": 10}, section_timing="sectional")
    assert plan["locked"] is False and plan["reason"] == "topic_mock"


@pytest.mark.parametrize("mode", [FULL, SHORT])
def test_ssc_cgl_tier_i_15_min_sections_on_a_composite_phase_stay_unlocked(mode):
    secs = base.SSC_SECS
    targets = mm.section_targets(FULL, secs) if mode == FULL else mm.short_targets(secs)
    plan = _plan(mode, secs, targets, phase=60)
    assert plan["locked"] is False
    assert len(plan["blocks"]) == 1 and plan["blocks"][0]["kind"] == "phase"


def test_locks_unavailable_before_the_migration_stay_unlocked():
    plan = _plan(FULL, pt.SEBI, mm.section_targets(FULL, pt.SEBI), locks_available=False)
    assert plan["locked"] is False and plan["reason"] == "locks_unavailable"


def test_a_non_contiguous_paper_is_not_locked():
    secs = [dict(s) for s in pt.SEBI]
    secs.insert(2, secs.pop())   # Paper 2 now splits Paper 1 in two
    plan = _plan(FULL, secs, mm.section_targets(FULL, secs))
    assert plan["locked"] is False and plan["reason"] == "paper_not_contiguous"


# ── B. frozen at start through the pipeline ─────────────────────────────────

def _live(*, flag="composite"):
    sb = pt._sebi_live()
    if flag is not None:
        for ph in sb.db["exam_phases"]:
            ph["section_timing"] = flag
    return sb


def _started(mode="short", flag="composite"):
    sb = _live(flag=flag)
    res = base._start(sb, mode=mode)
    assert res["outcome"] == "ready", res
    return sb, sb.db["mock_attempts"][0]


def test_start_freezes_the_paper_plan_with_frozen_section_indexes():
    _, attempt = _started()
    plan = attempt["template_snapshot"]["timing_blocks"]
    assert plan["locked"] is True
    assert [(b["kind"], b["label"], b["section_indexes"], b["duration_sec"]) for b in plan["blocks"]] == [
        ("paper", "Paper 1", [0, 1, 2, 3], 960),
        ("section", "Paper 2 (General Stream)", [4], 660),
    ]
    # Block durations sum to the time limit: expires_at is unchanged at start.
    assert sum(b["duration_sec"] for b in plan["blocks"]) == 27 * 60


def test_before_migration_342_the_attempt_is_unlocked():
    _, attempt = _started(flag=None)
    plan = attempt["template_snapshot"]["timing_blocks"]
    assert plan["locked"] is False and plan["reason"] == "locks_unavailable"
    assert not tb.is_locked(attempt["template_snapshot"])


def test_topic_mock_freezes_one_unlocked_block():
    sb = _live()
    res = base._start(sb, mode="topic", section_id="s-ga", test_kind="subject_25")
    assert res["outcome"] == "ready", res
    plan = sb.db["mock_attempts"][0]["template_snapshot"]["timing_blocks"]
    assert plan["locked"] is False and len(plan["blocks"]) == 1


# ── C. runtime ──────────────────────────────────────────────────────────────

USER = base.USER


@pytest.fixture
def clock(monkeypatch):
    state = {"now": None}
    monkeypatch.setattr(engine, "_now", lambda: state["now"])
    return state


def _at(attempt, seconds):
    return tb.parse_ts(attempt["started_at"]) + timedelta(seconds=seconds)


def _qid(attempt, section_index):
    sec = next(s for s in attempt["template_snapshot"]["sections"] if s["section_index"] == section_index)
    return sec["question_ids"][0]


def _row(sb):
    return sb.db["mock_attempts"][0]


def _save(sb, attempt, section_index, seq):
    return engine.save_answer(sb, USER, attempt["id"], _qid(attempt, section_index),
                              None, False, seq, 5)


def test_state_read_reports_blocks_and_block_remaining(clock):
    sb, attempt = _started()
    clock["now"] = _at(attempt, 100)
    state = engine.get_attempt(sb, USER, attempt["id"])
    assert state["blocks_locked"] is True
    assert state["current_block_index"] == 0
    assert state["current_block_remaining_sec"] == 860
    assert [b["status"] for b in state["blocks"]] == ["current", "upcoming"]


def test_advance_opens_the_next_block_and_unused_time_is_lost(clock):
    sb, attempt = _started()
    clock["now"] = _at(attempt, 300)
    out = engine.advance_block(sb, USER, attempt["id"], 0)
    assert out["advanced"] is True and out["submit"] is False and out["current_block_index"] == 1
    row = _row(sb)
    assert row["current_block_index"] == 1
    # Block 1 keeps its own 660 s; the 660 s left in block 0 are gone.
    assert tb.parse_ts(row["expires_at"]) == _at(attempt, 300 + 660)
    state = engine.get_attempt(sb, USER, attempt["id"])
    assert state["current_block_remaining_sec"] == 660
    assert state["blocks"][0]["status"] == "closed"
    assert state["blocks"][0]["close_reason"] == tb.CLOSE_ADVANCED


def test_double_advance_is_idempotent(clock):
    sb, attempt = _started()
    clock["now"] = _at(attempt, 300)
    engine.advance_block(sb, USER, attempt["id"], 0)
    again = engine.advance_block(sb, USER, attempt["id"], 0)
    assert again["advanced"] is False and again["current_block_index"] == 1
    assert _row(sb)["status"] == "in_progress"


def test_lazy_expiry_on_read_moves_to_the_next_block_at_its_deadline(clock):
    sb, attempt = _started()
    clock["now"] = _at(attempt, 1000)       # block 0 deadline was 960
    state = engine.get_attempt(sb, USER, attempt["id"])
    assert state["current_block_index"] == 1
    assert state["current_block_remaining_sec"] == 960 + 660 - 1000
    assert state["blocks"][0]["close_reason"] == tb.CLOSE_EXPIRED
    assert _row(sb)["block_state"]["blocks"][0]["closed_at"] == _at(attempt, 960).isoformat()


def test_lazy_expiry_on_save_rejects_the_closed_block_beyond_the_grace(clock):
    sb, attempt = _started()
    clock["now"] = _at(attempt, 960 + tb.GRACE_SEC + 1)
    with pytest.raises(engine.BlockClosedError) as exc:
        _save(sb, attempt, 0, 1)
    assert exc.value.current_block_index == 1
    assert _row(sb)["current_block_index"] == 1


def test_a_save_within_the_grace_of_an_expired_block_is_accepted(clock):
    sb, attempt = _started()
    clock["now"] = _at(attempt, 960 + 3)
    _save(sb, attempt, 0, 1)
    assert _row(sb)["current_block_index"] == 1
    # The open block is writable too.
    _save(sb, attempt, 4, 2)


def test_an_advanced_block_has_no_grace(clock):
    sb, attempt = _started()
    clock["now"] = _at(attempt, 300)
    engine.advance_block(sb, USER, attempt["id"], 0)
    clock["now"] = _at(attempt, 301)
    with pytest.raises(engine.BlockClosedError):
        _save(sb, attempt, 0, 1)


def test_a_future_block_is_closed_to_saves(clock):
    sb, attempt = _started()
    clock["now"] = _at(attempt, 10)
    with pytest.raises(engine.BlockClosedError) as exc:
        _save(sb, attempt, 4, 1)
    assert exc.value.current_block_index == 0


def test_save_api_returns_409_block_closed(clock):
    sb, attempt = _started()
    clock["now"] = _at(attempt, 960 + 30)
    r = engine_client(sb, USER).post(
        f"/api/study/mocks/attempts/{attempt['id']}/answer",
        json={"question_id": _qid(attempt, 0), "selected_option_id": None,
              "is_marked_for_review": False, "client_seq": 1, "time_spent_sec": 5},
    )
    assert r.status_code == 409, r.text
    assert r.json()["detail"] == {"code": "block_closed", "current_block_index": 1}


def test_after_the_last_block_the_attempt_auto_submits_at_its_deadline(clock):
    sb, attempt = _started()
    clock["now"] = _at(attempt, 2000)       # both deadlines (960, 1620) passed
    state = engine.get_attempt(sb, USER, attempt["id"])
    assert state["status"] == "submitted"
    row = _row(sb)
    assert row["status"] == "submitted"
    assert tb.parse_ts(row["submitted_at"]) == _at(attempt, 1620)


def test_a_save_after_the_last_deadline_auto_submits_and_is_refused(clock):
    sb, attempt = _started()
    clock["now"] = _at(attempt, 2000)
    with pytest.raises(ValueError):
        _save(sb, attempt, 4, 1)
    assert _row(sb)["status"] == "submitted"


def test_advance_from_the_last_block_via_api_submits(clock):
    sb, attempt = _started()
    clock["now"] = _at(attempt, 100)
    engine.advance_block(sb, USER, attempt["id"], 0)
    clock["now"] = _at(attempt, 200)
    r = engine_client(sb, USER).post(f"/api/study/mocks/attempts/{attempt['id']}/blocks/advance",
                                     json={"block_index": 1})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "submitted"
    row = _row(sb)
    assert row["status"] == "submitted"
    assert row["block_state"]["blocks"][1]["close_reason"] == tb.CLOSE_SUBMITTED


def test_advance_racing_expiry_is_a_no_op_for_the_loser(clock):
    sb, attempt = _started()
    # The deadline passed before the click reached the server: the read-side
    # expiry wins, the advance for block 0 is a no-op, block 1 keeps all 660 s.
    clock["now"] = _at(attempt, 961)
    out = engine.advance_block(sb, USER, attempt["id"], 0)
    assert out["advanced"] is False and out["current_block_index"] == 1
    assert _row(sb)["block_state"]["blocks"][0]["close_reason"] == tb.CLOSE_EXPIRED
    assert tb.parse_ts(_row(sb)["expires_at"]) == _at(attempt, 1620)


def test_a_cas_loser_re_reads_and_does_not_double_advance(clock, monkeypatch):
    sb, attempt = _started()
    clock["now"] = _at(attempt, 300)
    real_write = engine._write_blocks
    raced = {"done": False}

    def racing_write(supabase, att, state):
        if not raced["done"]:
            raced["done"] = True
            # Another request advanced first.
            real = tb.BlockState(tb.plan_of(att["template_snapshot"]), att)
            real.advance(clock["now"])
            assert real_write(supabase, att, real)
        return real_write(supabase, att, state)

    monkeypatch.setattr(engine, "_write_blocks", racing_write)
    out = engine.advance_block(sb, USER, attempt["id"], 0)
    assert out["advanced"] is False
    row = _row(sb)
    assert row["current_block_index"] == 1 and row["status"] == "in_progress"


def test_submit_closes_the_open_block_as_submitted(clock):
    sb, attempt = _started()
    clock["now"] = _at(attempt, 100)
    engine.submit_attempt(sb, USER, attempt["id"])
    row = _row(sb)
    assert row["status"] == "submitted"
    assert row["block_state"]["blocks"][0]["close_reason"] == tb.CLOSE_SUBMITTED


def test_unlocked_attempt_is_unchanged_and_cannot_advance(clock):
    sb = base._sb()                         # SSC Tier I, no section_timing column
    res = base._start(sb)
    assert res["outcome"] == "ready"
    attempt = sb.db["mock_attempts"][0]
    clock["now"] = _at(attempt, 10)
    state = engine.get_attempt(sb, USER, attempt["id"])
    assert state["blocks_locked"] is False
    assert state["current_block_remaining_sec"] is None
    _save(sb, attempt, 3, 1)                # any section, any time
    with pytest.raises(ValueError):
        engine.advance_block(sb, USER, attempt["id"], 0)
    r = engine_client(sb, USER).post(f"/api/study/mocks/attempts/{attempt['id']}/blocks/advance",
                                     json={"block_index": 0})
    assert r.status_code == 422


def test_ssc_composite_flag_stays_unlocked_after_the_migration(clock):
    sb = base._sb()
    for ph in sb.db["exam_phases"]:
        ph["section_timing"] = "composite"
    base._start(sb)
    assert not tb.is_locked(sb.db["mock_attempts"][0]["template_snapshot"])


# ── D. CORR-1 per block ─────────────────────────────────────────────────────

def _locked_attempt(runtime, *, submitted_at, current):
    started = datetime.fromisoformat("2026-12-12T10:00:00+00:00")
    plan = {"locked": True, "blocks": [
        {"block_index": 0, "kind": "paper", "label": "Paper 1", "section_indexes": [0, 1], "duration_sec": 1000},
        {"block_index": 1, "kind": "section", "label": "Paper 2", "section_indexes": [2], "duration_sec": 1000},
    ]}
    blocks = [
        {"block_index": i, "entered_at": (started + timedelta(seconds=e)).isoformat() if e is not None else None,
         "closed_at": (started + timedelta(seconds=c)).isoformat() if c is not None else None,
         "close_reason": r}
        for i, (e, c, r) in enumerate(runtime)
    ]
    return {
        "started_at": started.isoformat(),
        "submitted_at": (started + timedelta(seconds=submitted_at)).isoformat(),
        "expires_at": (started + timedelta(seconds=2000)).isoformat(),
        "current_block_index": current,
        "block_state": {"blocks": blocks},
        "template_snapshot": {"timing_blocks": plan, "time_limit_mins": 34},
    }


def test_an_expired_block_is_time_pressured_and_an_early_one_is_not():
    att = _locked_attempt([(0, 1000, tb.CLOSE_EXPIRED), (1000, 1200, tb.CLOSE_SUBMITTED)],
                          submitted_at=1200, current=2)
    assert tb.time_pressured_sections(att) == {0: True, 1: True, 2: False}
    f = question_ran_out_of_time(att, [])
    assert f({"section_index": 0}) is True and f({"section_index": 2}) is False


def test_95_percent_of_a_block_used_is_time_pressured():
    att = _locked_attempt([(0, 960, tb.CLOSE_ADVANCED), (960, 1100, tb.CLOSE_SUBMITTED)],
                          submitted_at=1100, current=2)
    assert tb.time_pressured_sections(att)[0] is True    # 960 / 1000 ≥ 0.95
    att = _locked_attempt([(0, 900, tb.CLOSE_ADVANCED), (900, 1000, tb.CLOSE_SUBMITTED)],
                          submitted_at=1000, current=2)
    assert tb.time_pressured_sections(att)[0] is False   # 900 / 1000 < 0.95


def test_a_block_never_entered_is_not_time_pressured():
    att = _locked_attempt([(0, None, None), (None, None, None)], submitted_at=100, current=0)
    assert tb.time_pressured_sections(att) == {0: False, 1: False, 2: False}


def test_unlocked_attempts_keep_the_attempt_level_rule():
    att = {"started_at": "2026-12-12T10:00:00+00:00", "submitted_at": "2026-12-12T10:10:00+00:00",
           "expires_at": "2026-12-12T11:00:00+00:00", "template_snapshot": {"time_limit_mins": 60}}
    assert tb.time_pressured_sections(att) is None
    f = question_ran_out_of_time(att, [{"event_type": "attempt.auto_submitted"}])
    assert f({"section_index": 0}) is True
    assert question_ran_out_of_time(att, [])({"section_index": 0}) is False
