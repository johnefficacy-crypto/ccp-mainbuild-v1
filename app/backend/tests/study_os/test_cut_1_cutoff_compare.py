"""CUT-1 — score vs. the last published cutoff, and one "on track?" verdict.

Covers the brief's validation list: matching cutoff with the same max, a
different max scaled and labelled, no cutoff → no field, unpublished /
unverified cutoffs ignored, category fallback labelled, the exact verdict
boundaries, fewer than 2 mocks / no target date → "Not enough data" with a
reason, and the next step naming the weakest subject.
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import study_os as study_os_api
from app.core.auth import get_current_user
from app.study_os import cutoff_compare as cc
from app.study_os import exam_target_window
from app.study_os import mock_engine as engine
from app.study_os import planner
from tests.persona_questions._stub import SBStub

USER = "u-1"
EXAM = "exam-1"
CYCLE_23, CYCLE_24, CYCLE_25 = "cy-2023", "cy-2024", "cy-2025"
PH_PRE_24, PH_PRE_25, PH_MAINS_24 = "ph-pre-24", "ph-pre-25", "ph-mains-24"


def _cutoff_row(rid, cycle, phase, by_cat, **over):
    row = {
        "id": rid, "exam_id": EXAM, "exam_cycle_id": cycle, "exam_phase_id": phase,
        "stream_id": None, "score_basis": "raw", "metric_kind": "phase_cutoff",
        "is_current_published": True, "reviewer_status": "locked",
        "cutoff_by_category": by_cat, "cutoff_trend": {}, "metadata": {},
    }
    row.update(over)
    return row


def _db(*, metrics=None, category="obc", attempts=None, responses=None, sections=None, phases_total=None):
    return {
        "exam_cycles": [
            {"id": CYCLE_23, "exam_id": EXAM, "year": 2023},
            {"id": CYCLE_24, "exam_id": EXAM, "year": 2024},
            {"id": CYCLE_25, "exam_id": EXAM, "year": 2025},
        ],
        "exam_phases": [
            {"id": PH_PRE_24, "exam_id": EXAM, "exam_cycle_id": CYCLE_24, "phase_slug": "prelims",
             "phase_name": "Prelims", "phase_order": 1, "total_marks": phases_total},
            {"id": PH_MAINS_24, "exam_id": EXAM, "exam_cycle_id": CYCLE_24, "phase_slug": "mains",
             "phase_name": "Mains", "phase_order": 2, "total_marks": None},
            {"id": PH_PRE_25, "exam_id": EXAM, "exam_cycle_id": CYCLE_25, "phase_slug": "prelims",
             "phase_name": "Prelims", "phase_order": 1, "total_marks": None},
        ],
        "exam_streams": [],
        "exam_competition_metrics": metrics if metrics is not None else [
            _cutoff_row("m-24", CYCLE_24, PH_PRE_24,
                        {"general": {"marks": 120, "max_marks": 200}, "obc": {"marks": 110, "max_marks": 200}}),
        ],
        "profiles": [{"id": USER, "category": category}],
        "aspirant_reservations": [],
        "mock_attempts": attempts or [],
        "mock_attempt_responses": responses or [],
        "mock_attempt_section_breakdown": sections or [],
    }


def _attempt(aid, *, pct=None, minutes_ago=0, phase=PH_PRE_25, **snap_over):
    snap = {"source": "exam_realistic", "exam_id": EXAM, "exam_phase_id": phase, "generated": True}
    snap.update(snap_over)
    return {
        "id": aid, "user_id": USER, "status": "submitted",
        "submitted_at": f"2026-12-{20 - minutes_ago:02d}T10:00:00+00:00",
        "score_percentage": pct, "template_snapshot": snap,
    }


def _responses(aid, n, marks=2):
    return [{"attempt_id": aid, "question_snapshot": {"marks": marks}} for _ in range(n)]


# ── cutoff_for / compare_for_attempt ────────────────────────────────────────


def test_matching_cutoff_same_max_gives_the_gap():
    sb = SBStub(_db(attempts=[_attempt("a1")], responses=_responses("a1", 100)))  # max 200
    out = cc.compare_for_attempt(sb, USER, sb.db["mock_attempts"][0], 124.5)
    assert out["max_marks"] == 200
    assert out["cutoff"]["marks"] == 110 and out["cutoff"]["max_marks"] == 200
    assert out["cutoff"]["year"] == 2024 and out["cutoff"]["category_used"] == "obc"
    assert out["cutoff"]["scaled"] is False and out["cutoff"]["category_fallback"] is False
    assert out["gap_marks"] == 14.5 and out["direction"] == "above"
    below = cc.compare_for_attempt(sb, USER, sb.db["mock_attempts"][0], 100)
    assert below["gap_marks"] == -10 and below["direction"] == "below"
    assert out["note"] == "Based on last year's cutoff; this year's may differ."


def test_different_max_is_scaled_and_labelled():
    sb = SBStub(_db(attempts=[_attempt("a1")], responses=_responses("a1", 50)))  # max 100
    out = cc.compare_for_attempt(sb, USER, sb.db["mock_attempts"][0], 60)
    c = out["cutoff"]
    assert c["scaled"] is True
    assert (c["marks"], c["max_marks"]) == (55, 100)
    assert (c["original_marks"], c["original_max_marks"]) == (110, 200)
    assert out["gap_marks"] == 5


def test_cutoff_max_falls_back_to_the_phase_total_marks():
    metrics = [_cutoff_row("m-24", CYCLE_24, PH_PRE_24, {"obc": {"marks": 110}})]
    sb = SBStub(_db(metrics=metrics, phases_total=200, attempts=[_attempt("a1")], responses=_responses("a1", 100)))
    out = cc.compare_for_attempt(sb, USER, sb.db["mock_attempts"][0], 120)
    assert out["cutoff"]["max_marks"] == 200 and out["gap_marks"] == 10


def test_cutoff_without_any_max_is_not_shown():
    metrics = [_cutoff_row("m-24", CYCLE_24, PH_PRE_24, {"obc": {"marks": 110}})]
    sb = SBStub(_db(metrics=metrics, attempts=[_attempt("a1")], responses=_responses("a1", 100)))
    assert cc.compare_for_attempt(sb, USER, sb.db["mock_attempts"][0], 120) is None


def test_no_cutoff_gives_no_field(monkeypatch):
    sb = SBStub(_db(metrics=[], attempts=[_attempt("a1")], responses=_responses("a1", 100)))
    assert cc.compare_for_attempt(sb, USER, sb.db["mock_attempts"][0], 120) is None
    monkeypatch.setattr(engine, "_build_result", lambda _sb, _a: {"attempt_id": "a1", "score_raw": 120})
    assert "cutoff_compare" not in engine.get_result(sb, USER, "a1")


def test_result_payload_carries_cutoff_compare_when_matched(monkeypatch):
    sb = SBStub(_db(attempts=[_attempt("a1")], responses=_responses("a1", 100)))
    monkeypatch.setattr(engine, "_build_result", lambda _sb, _a: {"attempt_id": "a1", "score_raw": 130})
    out = engine.get_result(sb, USER, "a1")
    assert out["cutoff_compare"]["gap_marks"] == 20


@pytest.mark.parametrize("over", [
    {"is_current_published": False, "reviewer_status": "reviewed"},
    {"is_current_published": False, "reviewer_status": "pending_review"},
    {"is_current_published": False, "reviewer_status": "draft"},
    {"is_current_published": False, "reviewer_status": "rejected"},
    {"stream_id": "stream-x"},
    {"score_basis": "normalised"},
])
def test_unpublished_unverified_or_non_comparable_cutoff_is_ignored(over):
    metrics = [_cutoff_row("m-24", CYCLE_24, PH_PRE_24, {"obc": {"marks": 110, "max_marks": 200}}, **over)]
    sb = SBStub(_db(metrics=metrics, attempts=[_attempt("a1")], responses=_responses("a1", 100)))
    assert cc.compare_for_attempt(sb, USER, sb.db["mock_attempts"][0], 120) is None


def test_category_fallback_is_labelled():
    metrics = [_cutoff_row("m-24", CYCLE_24, PH_PRE_24, {"general": {"marks": 120, "max_marks": 200}})]
    sb = SBStub(_db(metrics=metrics, category="SC", attempts=[_attempt("a1")], responses=_responses("a1", 100)))
    c = cc.compare_for_attempt(sb, USER, sb.db["mock_attempts"][0], 120)["cutoff"]
    assert c["category_used"] == "general" and c["category_label"] == "UR/General"
    assert c["category_fallback"] is True and c["fallback_reason"] == "category_not_published"
    sb.db["profiles"][0]["category"] = None
    c = cc.compare_for_attempt(sb, USER, sb.db["mock_attempts"][0], 120)["cutoff"]
    assert c["category_fallback"] is True and c["fallback_reason"] == "no_category"
    sb.db["profiles"][0]["category"] = "UR"
    c = cc.compare_for_attempt(sb, USER, sb.db["mock_attempts"][0], 120)["cutoff"]
    assert c["category_used"] == "general" and c["category_fallback"] is False


def test_latest_year_wins_and_phases_match_by_slug():
    metrics = [
        _cutoff_row("m-23", CYCLE_23, PH_PRE_24, {"obc": {"marks": 90, "max_marks": 200}}),
        _cutoff_row("m-24", CYCLE_24, PH_PRE_24, {"obc": {"marks": 110, "max_marks": 200}}),
        _cutoff_row("m-mains", CYCLE_24, PH_MAINS_24, {"obc": {"marks": 300, "max_marks": 600}}),
    ]
    # The mock is on the 2025 prelims phase (a different exam_phases row).
    sb = SBStub(_db(metrics=metrics, attempts=[_attempt("a1")], responses=_responses("a1", 100)))
    c = cc.compare_for_attempt(sb, USER, sb.db["mock_attempts"][0], 120)["cutoff"]
    assert (c["year"], c["marks"], c["phase_slug"]) == (2024, 110, "prelims")


@pytest.mark.parametrize("snap_over", [
    {"practice": True, "source": "pyq_practice_paper"},
    {"mode": "short"},
    {"mode": "topic"},
    {"source": "pyq_practice_section"},
    {"exam_phase_id": None},
])
def test_only_full_scored_phase_mocks_compare(snap_over):
    sb = SBStub(_db(attempts=[_attempt("a1", **snap_over)], responses=_responses("a1", 100)))
    assert cc.compare_for_attempt(sb, USER, sb.db["mock_attempts"][0], 120) is None


# ── verdict ─────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(("avg", "cutoff", "status"), [
    (60.0, 55.0, "on_track"),   # exactly +5 → on track
    (59.99, 55.0, "close"),     # just under +5 → close
    (55.0, 55.0, "close"),
    (50.0, 55.0, "close"),      # exactly −5 → close (within ±5)
    (49.99, 55.0, "behind"),    # just under −5 → behind
])
def test_verdict_boundaries_are_exact(avg, cutoff, status):
    assert cc.classify(avg, cutoff)[0] == status


def _wire_target(monkeypatch, *, days=64, phase_slug="prelims"):
    monkeypatch.setattr(planner, "_resolve_target_exam", lambda _sb, _u: {"id": EXAM, "name": "SSC CGL"})
    monkeypatch.setattr(
        exam_target_window, "resolve_exam_target_window",
        lambda _sb, **_k: {"days_remaining": days, "target_phase_slug": phase_slug},
    )


def _three_mocks(pcts):
    return [_attempt(f"a{i}", pct=p, minutes_ago=i) for i, p in enumerate(pcts)]


def test_verdict_behind_names_the_weakest_subject(monkeypatch):
    _wire_target(monkeypatch)
    sections = [
        {"attempt_id": "a0", "section_name": "Quant", "accuracy_pct": 40},
        {"attempt_id": "a0", "section_name": "English", "accuracy_pct": 80},
        {"attempt_id": "a1", "section_name": "Quant", "accuracy_pct": 44},
        {"attempt_id": "a1", "section_name": "English", "accuracy_pct": 70},
    ]
    sb = SBStub(_db(attempts=_three_mocks([45, 47, 49]), sections=sections))
    v = cc.verdict(sb, USER)
    # cutoff 110/200 = 55%; avg 47 → 8 points below.
    assert (v["status"], v["avg_pct"], v["cutoff_pct"], v["gap_points"]) == ("behind", 47, 55, -8)
    assert v["weakest_subject"] == "Quant" and v["mocks_used"] == 3 and v["days_left"] == 64
    assert v["next_step"] == (
        "Behind: about 8 points below the last cutoff with 64 days left — "
        "take 2 sectional mocks this week in your weakest subject (Quant)."
    )
    assert v["note"] == "Based on last year's cutoff; this year's may differ."
    assert v["label"] == "Behind"


def test_verdict_uses_only_the_last_three_full_mocks(monkeypatch):
    _wire_target(monkeypatch)
    attempts = _three_mocks([70, 70, 70]) + [_attempt("old", pct=10, minutes_ago=9)]
    attempts.append(_attempt("short", pct=5, minutes_ago=0, mode="short"))
    sb = SBStub(_db(attempts=attempts))
    v = cc.verdict(sb, USER)
    assert (v["status"], v["avg_pct"], v["mocks_used"]) == ("on_track", 70, 3)
    assert v["next_step"].startswith("On track: about 15 points above the last cutoff with 64 days left")


def test_close_verdict_without_subject_analytics(monkeypatch):
    _wire_target(monkeypatch)
    sb = SBStub(_db(attempts=_three_mocks([56, 58])))
    v = cc.verdict(sb, USER)
    assert v["status"] == "close" and v["weakest_subject"] is None
    assert "in your weakest subject." in v["next_step"]


def test_fewer_than_two_mocks_is_not_enough_data(monkeypatch):
    _wire_target(monkeypatch)
    sb = SBStub(_db(attempts=_three_mocks([70])))
    v = cc.verdict(sb, USER)
    assert v["status"] == "not_enough_data" and v["label"] == "Not enough data"
    assert v["reasons"] == ["fewer_than_2_full_mocks"]
    assert v["next_step"] == "Not enough data: take 1 more full mock for this exam to get a verdict."


def test_no_target_date_is_not_enough_data_with_a_reason(monkeypatch):
    _wire_target(monkeypatch, days=None)
    sb = SBStub(_db(attempts=_three_mocks([70, 70, 70])))
    v = cc.verdict(sb, USER)
    assert v["status"] == "not_enough_data"
    assert "no_target_date" in v["reasons"] and v["days_left"] is None
    assert "no upcoming date" in v["next_step"]


def test_no_cutoff_is_not_enough_data(monkeypatch):
    _wire_target(monkeypatch)
    sb = SBStub(_db(metrics=[], attempts=_three_mocks([70, 70, 70])))
    v = cc.verdict(sb, USER)
    assert v["status"] == "not_enough_data" and v["reasons"] == ["no_cutoff"]
    assert v["cutoff_pct"] is None and v["gap_points"] is None


def test_no_target_exam_is_not_enough_data(monkeypatch):
    monkeypatch.setattr(planner, "_resolve_target_exam", lambda _sb, _u: None)
    v = cc.verdict(SBStub(_db()), USER)
    assert v["status"] == "not_enough_data" and v["reasons"] == ["no_target_exam"]


def test_on_track_route_returns_the_verdict(monkeypatch):
    _wire_target(monkeypatch)
    sb = SBStub(_db(attempts=_three_mocks([45, 47, 49])))
    monkeypatch.setattr(study_os_api, "get_supabase_admin", lambda: sb)
    app = FastAPI()
    app.include_router(study_os_api.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: {"id": USER}
    res = TestClient(app).get("/api/study/on-track")
    assert res.status_code == 200
    assert res.json()["status"] == "behind"
