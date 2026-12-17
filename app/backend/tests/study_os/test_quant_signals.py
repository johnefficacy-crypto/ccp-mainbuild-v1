"""GQR-Q8 — quant performance signal derivation (shadow) + exclusions + labels."""
from __future__ import annotations

import pytest

from app.study_os import quant_signals as qs
from tests.persona_questions._stub import SBStub


def _row(topic="t1", *, correct=True, attempted=True, exp=10, act=10, micro=None):
    return {
        "topic_id": topic, "microtopic_id": micro, "is_correct": correct,
        "attempted": attempted, "expected_time_sec": exp, "actual_time_sec": act,
    }


def _one(analytics):
    out = qs.derive_signals(analytics, attempt_trusted=True, attempt_complete=True)
    assert len(out) == 1
    return out[0]


# ── labels ────────────────────────────────────────────────────────────────────

def test_insufficient_evidence_below_min_samples():
    sig = _one([_row() for _ in range(3)])  # < min_samples (5)
    assert sig["signal_type"] == "insufficient_evidence"


def test_concept_gap_low_accuracy():
    rows = [_row(correct=(i == 0)) for i in range(6)]  # 1/6 correct
    sig = _one(rows)
    assert sig["signal_type"] == "concept_gap"


def test_application_gap_moderate_accuracy():
    rows = [_row(correct=(i < 3)) for i in range(5)]  # 3/5 = 0.6
    sig = _one(rows)
    assert sig["signal_type"] == "application_gap"


def test_speed_gap_accurate_but_slow():
    rows = [_row(correct=True, exp=10, act=15) for _ in range(6)]  # ratio 1.5
    sig = _one(rows)
    assert sig["signal_type"] == "speed_gap"
    assert sig["median_time_ratio"] == 1.5


def test_calculation_gap_accurate_but_very_slow():
    rows = [_row(correct=True, exp=10, act=20) for _ in range(6)]  # ratio 2.0
    sig = _one(rows)
    assert sig["signal_type"] == "calculation_gap"


def test_stable_accurate_and_fast():
    rows = [_row(correct=True, exp=10, act=9) for _ in range(6)]  # ratio 0.9
    sig = _one(rows)
    assert sig["signal_type"] == "stable"


# ── exclusions (§3.3) ─────────────────────────────────────────────────────────

def test_excluded_rows_leave_the_evidence_set_entirely():
    # One eligible set: excluded rows contribute to NOTHING (not sample_count,
    # not accuracy, not the label) — a wrong-but-excluded row cannot pull accuracy
    # down and an excluded row cannot inflate the count.
    rows = [_row(correct=True, exp=10, act=10) for _ in range(5)]  # ratio 1.0, eligible
    rows.append(_row(correct=False, exp=10, act=1000))  # extreme dwell → excluded
    rows.append(_row(correct=False, exp=0, act=10))     # missing expected time → excluded
    rows.append(_row(correct=False, exp=10, act=0))     # zero-duration → excluded
    sig = _one(rows)
    assert sig["sample_count"] == 5           # only the eligible rows
    assert sig["accuracy_pct"] == 100.0       # excluded wrong rows did not count
    assert sig["median_time_ratio"] == 1.0
    assert sig["signal_type"] == "stable"


def test_all_timing_invalid_rows_yield_insufficient_evidence():
    # A topic whose every row is excluded still surfaces (explicitly) with zero
    # usable samples rather than vanishing silently.
    rows = [_row(correct=True, exp=0, act=10) for _ in range(6)]   # all missing expected time
    sig = _one(rows)
    assert sig["sample_count"] == 0
    assert sig["signal_type"] == "insufficient_evidence"
    assert sig["median_time_ratio"] is None


def test_unattempted_not_counted_in_accuracy():
    rows = [_row(correct=True) for _ in range(5)] + [_row(correct=False, attempted=False)]
    sig = _one(rows)
    assert sig["sample_count"] == 5          # the unattempted row is not counted
    assert sig["accuracy_pct"] == 100.0


# ── attempt-level trust / completion gate (fail closed) ───────────────────────

def test_untrusted_or_incomplete_attempt_yields_no_signal():
    rows = [_row(correct=True) for _ in range(6)]
    assert qs.derive_signals(rows) == []                                   # nothing asserted → fail closed
    assert qs.derive_signals(rows, attempt_trusted=True) == []             # trust alone → still no signal
    assert qs.derive_signals(rows, attempt_complete=True) == []            # completeness alone → no signal
    assert qs.derive_signals(rows, attempt_trusted=True, attempt_complete=False) == []
    assert len(qs.derive_signals(rows, attempt_trusted=True, attempt_complete=True)) == 1  # both → signal


# ── p75 nearest-rank, valid for small samples ─────────────────────────────────

def test_p75_within_observed_range_for_small_samples():
    assert qs._p75([1.0]) == 1.0
    assert qs._p75([1.0, 2.0]) == 2.0          # not 2.25 (exclusive-method extrapolation)
    assert qs._p75([1.0, 2.0, 3.0]) == 3.0
    assert qs._p75([1.0, 2.0, 3.0, 4.0]) == 3.0
    assert qs._p75([]) is None


def test_groups_by_topic_and_microtopic():
    rows = (
        [_row(topic="t1", micro="m1") for _ in range(5)]
        + [_row(topic="t1", micro="m2") for _ in range(5)]
        + [_row(topic="t2") for _ in range(5)]
    )
    out = qs.derive_signals(rows, attempt_trusted=True, attempt_complete=True)
    keys = {(s["topic_id"], s["microtopic_id"]) for s in out}
    assert keys == {("t1", "m1"), ("t1", "m2"), ("t2", None)}


# ── shadow persistence — never a mastery writer ───────────────────────────────

def test_persist_upserts_and_touches_no_mastery():
    sb = SBStub({"quant_performance_signals": [], "user_topic_mastery": []})
    signals = qs.derive_signals([_row() for _ in range(6)], attempt_trusted=True, attempt_complete=True)
    n = qs.persist_signals(sb, user_id="u1", signals=signals, exam_id="e1")
    assert n == 1
    assert len(sb.db["quant_performance_signals"]) == 1
    # a recompute for the same scope upserts (no duplicate row)
    qs.persist_signals(sb, user_id="u1", signals=signals, exam_id="e1")
    assert len(sb.db["quant_performance_signals"]) == 1
    # the sibling signal must never write mastery
    assert sb.db["user_topic_mastery"] == []


# ── IPL-9: families (IPL-i) — quant byte-identical, Reasoning shadow ─────────

# Golden output computed with the pre-IPL-9 module (origin/main 0f760b05):
# the family parameter must not move a single quant byte.
_GOLDEN_ROWS = (
    [{"topic_id": "t1", "microtopic_id": None, "is_correct": i != 0, "attempted": True,
      "expected_time_sec": 10, "actual_time_sec": 10 + i * 2} for i in range(7)]
    + [{"topic_id": "t2", "microtopic_id": "m2", "is_correct": True, "attempted": True,
        "expected_time_sec": 20, "actual_time_sec": 45} for _ in range(6)]
)
_GOLDEN_QUANT = [
    {"topic_id": "t1", "microtopic_id": None, "signal_type": "speed_gap", "sample_count": 7,
     "accuracy_pct": 85.71, "median_time_ratio": 1.6, "p75_time_ratio": 2.0, "confidence": 0.35,
     "policy_version": "qsp_v1",
     "input_fingerprint": "d18528876e36924e04798bfed3d2b4f73e8bf6384eaefece9f984838e705a729"},
    {"topic_id": "t2", "microtopic_id": "m2", "signal_type": "calculation_gap", "sample_count": 6,
     "accuracy_pct": 100.0, "median_time_ratio": 2.25, "p75_time_ratio": 2.25, "confidence": 0.3,
     "policy_version": "qsp_v1",
     "input_fingerprint": "a00bea256cf524e5808a498705ab9e4636fdccc64587ba6e7e37a281864e0a33"},
]


def test_quant_output_byte_identical_default_and_explicit_family():
    kw = {"attempt_trusted": True, "attempt_complete": True}
    assert qs.derive_signals(_GOLDEN_ROWS, **kw) == _GOLDEN_QUANT
    assert qs.derive_signals(_GOLDEN_ROWS, family="quant", **kw) == _GOLDEN_QUANT
    assert qs.QUANT_SIGNAL_POLICY["version"] == "qsp_v1"


def test_reasoning_has_its_own_version_and_fingerprint():
    out = qs.derive_signals(_GOLDEN_ROWS, family="reasoning", attempt_trusted=True, attempt_complete=True)
    assert {s["policy_version"] for s in out} == {"rsp_v1"}
    assert qs.REASONING_SIGNAL_POLICY["version"] != qs.QUANT_SIGNAL_POLICY["version"]
    q_fps = {s["input_fingerprint"] for s in _GOLDEN_QUANT}
    assert not q_fps & {s["input_fingerprint"] for s in out}


def test_reasoning_labels_slow_accurate_as_speed_gap_never_calculation_gap():
    # ratio 2.25 is calculation_gap for quant; Reasoning has no arithmetic band.
    rows = [_row(correct=True, exp=20, act=45) for _ in range(6)]
    sig = qs.derive_signals(rows, family="reasoning", attempt_trusted=True, attempt_complete=True)[0]
    assert sig["signal_type"] == "speed_gap"
    # Reasoning's own speed threshold (1.25) labels a ratio quant calls stable-adjacent.
    rows = [_row(correct=True, exp=100, act=127) for _ in range(6)]
    r = qs.derive_signals(rows, family="reasoning", attempt_trusted=True, attempt_complete=True)[0]
    q = qs.derive_signals(rows, family="quant", attempt_trusted=True, attempt_complete=True)[0]
    assert (r["signal_type"], q["signal_type"]) == ("speed_gap", "stable")


def test_reasoning_concept_and_application_gaps_and_gates():
    kw = {"family": "reasoning", "attempt_trusted": True, "attempt_complete": True}
    assert qs.derive_signals([_row(correct=(i == 0)) for i in range(6)], **kw)[0]["signal_type"] == "concept_gap"
    assert qs.derive_signals([_row(correct=(i < 3)) for i in range(5)], **kw)[0]["signal_type"] == "application_gap"
    assert qs.derive_signals([_row() for _ in range(3)], **kw)[0]["signal_type"] == "insufficient_evidence"
    assert qs.derive_signals([_row()] * 6, family="reasoning", attempt_trusted=True) == []


def test_unknown_family_refused():
    with pytest.raises(ValueError):
        qs.derive_signals([_row()], family="english", attempt_trusted=True, attempt_complete=True)
    with pytest.raises(ValueError):
        qs.persist_signals(SBStub({"quant_performance_signals": []}), user_id="u1", signals=[], family="gk")


def test_persist_reasoning_writes_shadow_rows_only():
    sb = SBStub({"quant_performance_signals": [], "user_topic_mastery": []})
    rows = [_row(correct=True, exp=20, act=45) for _ in range(6)]
    signals = qs.derive_signals(rows, family="reasoning", attempt_trusted=True, attempt_complete=True)
    n = qs.persist_signals(sb, user_id="u1", signals=signals, exam_id="e1", family="reasoning")
    assert n == 1
    stored = sb.db["quant_performance_signals"]
    assert [(r["policy_version"], r["signal_type"]) for r in stored] == [("rsp_v1", "speed_gap")]
    assert sb.db["user_topic_mastery"] == []
    assert set(sb.db) == {"quant_performance_signals", "user_topic_mastery"}


def test_persist_refuses_cross_family_signals():
    sb = SBStub({"quant_performance_signals": []})
    quant = qs.derive_signals([_row()] * 6, attempt_trusted=True, attempt_complete=True)
    with pytest.raises(ValueError):
        qs.persist_signals(sb, user_id="u1", signals=quant, family="reasoning")
    assert sb.db["quant_performance_signals"] == []
