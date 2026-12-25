"""JOURNEY-1 — "My preparation" read model.

The formulas are pure and tested on fixtures with the clock fixed. The
composition (strip, focus, shared panel, fail-soft sections, cache) runs with
the module's reads replaced, so each section's failure can be forced alone.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import study_os as study_os_api
from app.core.auth import get_current_user
from app.study_os import journey as J
from app.study_os import roadmap, roadmap_thresholds
from app.study_os.roadmap import RoadmapInputs, derive_roadmap

NOW = datetime(2026, 9, 22, 12, 0, tzinfo=timezone.utc)
TODAY = date(2026, 9, 22)


def _d(days_ago: int) -> date:
    return TODAY - timedelta(days=days_ago)


def _ts(days_ago: int) -> str:
    return (NOW - timedelta(days=days_ago)).isoformat()


@pytest.fixture(autouse=True)
def _fresh_cache():
    J.clear_cache()
    yield
    J.clear_cache()


# ─── pace ───────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "covered,time_used,expected",
    [
        (55.0, 50.0, J.ON_PACE),   # exactly +5
        (45.0, 50.0, J.ON_PACE),   # exactly -5
        (55.1, 50.0, J.AHEAD),
        (44.9, 50.0, J.BEHIND),
        (50.0, 50.0, J.ON_PACE),
    ],
)
def test_pace_label_edges(covered, time_used, expected):
    assert J.pace_label(covered, time_used) == expected


def test_time_used_pct_is_clamped_and_needs_a_span():
    assert J.time_used_pct(_d(50), TODAY + timedelta(days=50), TODAY) == 50.0
    assert J.time_used_pct(_d(10), _d(5), TODAY) == 100.0
    assert J.time_used_pct(TODAY + timedelta(days=3), TODAY + timedelta(days=10), TODAY) == 0.0
    assert J.time_used_pct(TODAY, TODAY, TODAY) is None


# ─── projection ─────────────────────────────────────────────────────────────


def test_projection_from_the_last_28_days():
    # 8 units first studied in the window → 2 a week; 10 left → 5 weeks.
    out = J.project_finish(
        first_study_days=[_d(i) for i in (1, 3, 5, 8, 12, 15, 20, 27)] + [_d(40)],
        total_units=19, covered_units=9, first_activity=_d(40), today=TODAY,
        exam_day=TODAY + timedelta(days=60),
    )
    assert out == {
        "status": "projected", "finish_date": (TODAY + timedelta(days=35)).isoformat(),
        "after_exam": False, "per_week": 2.0, "needed_per_week": None,
    }


def test_projection_ignores_units_studied_before_the_window():
    out = J.project_finish(
        first_study_days=[_d(28), _d(29), _d(60)], total_units=5, covered_units=3,
        first_activity=_d(60), today=TODAY, exam_day=None,
    )
    assert out["status"] == "not_enough_data"


def test_projection_needs_two_weeks_of_activity():
    kwargs = dict(first_study_days=[_d(1), _d(2)], total_units=10, covered_units=2, today=TODAY, exam_day=None)
    assert J.project_finish(first_activity=_d(13), **kwargs)["status"] == "not_enough_data"
    assert J.project_finish(first_activity=_d(14), **kwargs)["status"] == "projected"
    assert J.project_finish(first_activity=None, **kwargs)["status"] == "not_enough_data"


def _slow(exam_day, *, total=20):
    # One unit in 28 days → 0.25 a week.
    return J.project_finish(first_study_days=[_d(2)], total_units=total, covered_units=1,
                            first_activity=_d(30), today=TODAY, exam_day=exam_day)


def test_projection_past_the_exam_gives_the_pace_needed_not_a_date():
    out = _slow(TODAY + timedelta(days=70))
    assert out["status"] == "too_slow" and out["after_exam"] is True and out["finish_date"] is None
    assert out["needed_per_week"] == 2  # 19 left over 10 weeks, rounded up
    assert _slow(TODAY + timedelta(days=2))["needed_per_week"] == 19  # never more than what is left


def test_projection_is_capped_at_24_months():
    # 0.25 a week: 26 units left is exactly 728 days, 27 is 756.
    assert _slow(None, total=27)["finish_date"] == (TODAY + timedelta(days=728)).isoformat()
    capped = _slow(None, total=28)
    assert capped["status"] == "too_slow" and capped["finish_date"] is None
    assert capped["after_exam"] is False and capped["needed_per_week"] is None
    # Finishing before a target that is itself over 2 years away is not "too late".
    far = _slow(TODAY + timedelta(days=1000), total=28)
    assert far["after_exam"] is False and far["finish_date"] is None


def test_projection_done_when_nothing_is_left():
    out = J.project_finish(
        first_study_days=[], total_units=4, covered_units=4, first_activity=_d(30), today=TODAY, exam_day=None
    )
    assert out["status"] == "done"


# ─── revision rounds ────────────────────────────────────────────────────────


def test_gap_constant_lives_in_the_thresholds_module():
    assert roadmap_thresholds.REVISION_GAP_DAYS == 7


def test_days_less_than_seven_apart_count_once():
    first = _d(60)
    # +7 counts, +10 is 3 days after it (no), +14 is 7 after +7 (yes).
    days = [first + timedelta(days=n) for n in (7, 10, 14)]
    assert J.revision_count(first, days) == 2
    assert J.revision_count(first, [first + timedelta(days=6)]) == 0
    assert J.revision_count(first, [first + timedelta(days=7)]) == 1


def test_practice_on_or_before_first_study_does_not_count():
    first = _d(30)
    assert J.revision_count(first, [first - timedelta(days=20), first]) == 0
    assert J.revision_count(None, [_d(3)]) == 0


def test_subject_round_is_the_minimum_over_studied_topics():
    assert J.subject_round([2, 0, 5]) == 1
    assert J.subject_round([2, 1, 5]) == 2
    assert J.subject_round([]) is None
    assert J.round_label(1) == "First reading"
    assert J.round_label(3) == "Revision round 2"
    assert J.round_label(None) == "Not started"


def test_exam_round_is_the_minimum_over_subjects():
    assert J.exam_round([3, 2, 4]) == 2
    assert J.exam_round([3, None]) == 1  # a subject not started holds it at round 1
    assert J.exam_round([None, None]) is None


def _inputs(nodes, *, audit=(), tasks=(), self_marks=None) -> RoadmapInputs:
    return RoadmapInputs(
        nodes={n["id"]: n for n in nodes},
        coverage_by_topic={n["id"]: {"comparable_priority": 50} for n in nodes},
        subject_names={n["subject_id"]: f"Subject {n['subject_id']}" for n in nodes},
        audit_rows=list(audit), task_rows=list(tasks),
        self_marked=set(self_marks or {}), self_marked_at=dict(self_marks or {}),
    )


def _node(tid, subject="s-1", parent=None):
    return {"id": tid, "name": tid.upper(), "subject_id": subject, "parent_topic_id": parent, "level": None}


def _audit(tid, days_ago, attempt=None):
    return {"id": f"a-{tid}-{days_ago}", "topic_id": tid, "attempt_id": attempt or f"att-{tid}-{days_ago}",
            "after_mastery_db": 60.0, "at": _ts(days_ago)}


def _task(tid, days_ago, subject="s-1"):
    return {"id": f"t-{tid}-{days_ago}", "topic_id": tid, "subject_id": subject, "status": "completed",
            "completed_at": _ts(days_ago)}


def test_subject_rows_rounds_last_touched_and_neglected():
    inputs = _inputs(
        [_node("a"), _node("b"), _node("c", subject="s-2"), _node("d", subject="s-3")],
        audit=[_audit("a", 40), _audit("a", 30), _audit("a", 20), _audit("b", 40), _audit("c", 25)],
        tasks=[_task("b", 30)],
    )
    groups = derive_roadmap(inputs, now=NOW)
    days, first = J.topic_events(inputs, [{"topic_id": "b", "completed_at": _ts(2)}])
    rows = {r["name"]: r for r in J.subject_rows(groups, days, first, today=TODAY, first_activity=_d(40))}
    s1, s2, s3 = rows["Subject s-1"], rows["Subject s-2"], rows["Subject s-3"]
    # a: revisions at -30 and -20 → 2; b: -30 and -2 → 2 → round 3.
    assert s1["round"] == 3 and s1["round_label"] == "Revision round 2"
    assert s1["days_since_touched"] == 2 and s1["neglected"] is False
    assert s2["round"] == 1 and s2["days_since_touched"] == 25 and s2["neglected"] is True
    # Never touched, and the learner started 40 days ago.
    assert s3["round"] is None and s3["last_touched"] is None and s3["neglected"] is True
    assert J.exam_round(r["round"] for r in rows.values()) == 1


def test_neglected_edge_at_21_days():
    for days_ago, expected in ((20, False), (21, True)):
        inputs = _inputs([_node("a")], audit=[_audit("a", days_ago)])
        days, first = J.topic_events(inputs, [])
        row = J.subject_rows(derive_roadmap(inputs, now=NOW), days, first, today=TODAY, first_activity=_d(days_ago))[0]
        assert row["neglected"] is expected


def test_an_event_on_a_child_counts_for_its_macro():
    # The macro is studied on its own evidence (the roadmap never pushes a
    # child's signal up); the child's later task is a revision day for it.
    inputs = _inputs([_node("m"), _node("k", parent="m")], audit=[_audit("m", 30)], tasks=[_task("k", 10)])
    days, first = J.topic_events(inputs, [])
    row = J.subject_rows(derive_roadmap(inputs, now=NOW), days, first, today=TODAY, first_activity=_d(30))[0]
    assert row["round"] == 2


def test_unit_first_days_follow_the_roadmap_units():
    inputs = _inputs(
        [_node("m"), _node("k1", parent="m"), _node("k2", parent="m"), _node("solo")],
        tasks=[_task("k1", 5)], audit=[_audit("solo", 9)], self_marks={"k2": _ts(3)},
    )
    dated, covered, total = J.unit_first_days(derive_roadmap(inputs, now=NOW), J.topic_events(inputs, [])[1])
    assert (covered, total) == (3, 3)
    assert sorted(dated) == [_d(9), _d(5), _d(3)]


# ─── shared topics and clashes ──────────────────────────────────────────────


def test_shared_groups_for_two_exams_with_common_topics():
    groups = J.shared_groups(
        {"sbi": {"qre-1", "qre-2", "sbi-only"}, "ibps": {"qre-1", "qre-2", "ibps-only"}},
        exam_names={"sbi": "SBI PO", "ibps": "IBPS PO"},
        states={"qre-1": roadmap.STATE_MASTERED, "qre-2": roadmap.STATE_STUDIED},
        names={"qre-1": "Percentages", "qre-2": "Ratio"},
    )
    assert len(groups) == 1
    g = groups[0]
    assert sorted(g["exams"]) == ["IBPS PO", "SBI PO"]
    assert (g["topic_count"], g["covered"], g["mastered"]) == (2, 2, 1)
    assert (g["pct_covered"], g["pct_mastered"]) == (100.0, 50.0)
    assert g["topics"] == ["Percentages", "Ratio"]


def test_shared_groups_split_by_the_set_of_exams():
    groups = J.shared_groups(
        {"a": {"x", "y"}, "b": {"x", "y"}, "c": {"x"}},
        exam_names={"a": "A", "b": "B", "c": "C"}, states={}, names={},
    )
    assert sorted(tuple(g["exams"]) for g in groups) == [("A", "B"), ("A", "B", "C")]


def _card(name, exam_date):
    return {"name": name, "slug": name.lower(), "exam_date": exam_date}


def test_clash_warning_at_21_days():
    base = date(2026, 11, 1)
    near = (base + timedelta(days=21)).isoformat()
    far = (base + timedelta(days=22)).isoformat()
    assert J.clashes([_card("A", base.isoformat()), _card("B", near)]) == [
        {"exams": ["A", "B"], "slugs": ["a", "b"], "days_apart": 21}
    ]
    assert J.clashes([_card("A", base.isoformat()), _card("B", far)]) == []
    assert J.clashes([_card("A", base.isoformat()), _card("B", None)]) == []


# ─── next actions ───────────────────────────────────────────────────────────


def _subject(name, *, neglected=False, days=None):
    return {"name": name, "group_key": f"g-{name}", "neglected": neglected, "days_since_touched": days}


def test_next_actions_priority_order_and_cap():
    out = J.next_actions(
        due_revisions=4,
        subjects=[_subject("Quant", neglected=True, days=25), _subject("English", neglected=True, days=40)],
        weak_topics=[{"topic_id": "w1", "name": "Ratio", "score": 30.0}],
        next_task={"topic_id": "n1", "name": "Syllogism"},
        days_since_mock=30,
    )
    assert [a["kind"] for a in out] == ["due_revision", "neglected_subject", "weak_topics"]
    assert out[1]["name"] == "English"  # the longest untouched


def test_next_actions_fall_through_to_plan_and_mock():
    out = J.next_actions(due_revisions=0, subjects=[_subject("Quant")], weak_topics=[],
                         next_task={"topic_id": "n1", "name": "Syllogism"}, days_since_mock=None)
    assert [a["kind"] for a in out] == ["next_topic", "take_mock"]
    recent = J.next_actions(due_revisions=0, subjects=[], weak_topics=[], next_task=None, days_since_mock=13)
    assert recent == []
    assert J.next_actions(due_revisions=0, subjects=[], weak_topics=[], next_task=None,
                          days_since_mock=14)[0]["kind"] == "take_mock"


# ─── composition ────────────────────────────────────────────────────────────


EXAMS = [
    {"id": "e-sbi", "slug": "sbi-po", "name": "SBI PO", "is_active": True, "is_primary": True},
    {"id": "e-ibps", "slug": "ibps-po", "name": "IBPS PO", "is_active": True, "is_primary": False},
]


def _roadmap_for(exam_id: str) -> dict[str, Any]:
    own = "sbi-only" if exam_id == "e-sbi" else "ibps-only"
    inputs = _inputs(
        [_node("qre-1"), _node("qre-2"), _node(own, subject="s-2")],
        audit=[_audit("qre-1", 40), _audit("qre-1", 20), _audit("qre-2", 30)],
    )
    groups = derive_roadmap(inputs, now=NOW)
    return {"inputs": inputs, "groups": groups, "rollup": roadmap.exam_rollup(groups)}


def _verdict(sb, user_id, *, today=None, exam=None, target=None):
    return {"status": "not_enough_data", "label": "Not enough data", "next_step": "x", "exam_name": exam["name"],
            "reasons": ["no_cutoff"], "mocks_used": 0, "cutoff": None, "note": "n", "avg_pct": None,
            "cutoff_pct": None, "gap_points": None, "days_left": None, "weakest_subject": None}


@pytest.fixture
def world(monkeypatch):
    """Replace every read; individual tests override one to break it."""
    state: dict[str, Any] = {"exams": list(EXAMS), "ready": {"sbi-po", "ibps-po"}, "roadmap_calls": 0}
    dates = {"e-sbi": TODAY + timedelta(days=60), "e-ibps": TODAY + timedelta(days=75)}

    def availability(sb, slug, *, locked_counts, is_planner_ready):
        return {"exam": {"slug": slug}, "planner_ready": slug in state["ready"],
                "has_pyqs": True, "has_mocks": False, "related_ready": []}

    def exam_roadmap(sb, user_id, exam_id, now):
        state["roadmap_calls"] += 1
        return _roadmap_for(exam_id)

    monkeypatch.setattr(J, "tracked_exams", lambda sb, uid: list(state["exams"]))
    monkeypatch.setattr(J.exam_availability, "build_availability", availability)
    state["source"] = "official"
    state["learner"] = None
    monkeypatch.setattr(J.learner_target, "resolve", lambda sb, uid, eid, *, today: {
        "date": dates[eid], "date_source": state["source"], "days_left": (dates[eid] - today).days,
        "target_phase_slug": None, "learner_date": state["learner"],
    })
    monkeypatch.setattr(J, "_exam_roadmap", exam_roadmap)
    monkeypatch.setattr(J.cutoff_compare, "verdict", _verdict)
    monkeypatch.setattr(J, "_revision_rows", lambda sb, uid: [
        {"id": "r1", "topic_id": "qre-2", "status": "scheduled", "scheduled_for": TODAY.isoformat(), "completed_at": None},
    ])
    monkeypatch.setattr(J, "_active_plan", lambda sb, uid: {"id": "p", "exam_id": "e-sbi", "start_date": _d(60).isoformat()})
    monkeypatch.setattr(J, "_mock_rows", lambda sb, uid: [])
    monkeypatch.setattr(J, "_pending_tasks", lambda sb, uid: [{"id": "t", "topic_id": "sbi-only", "title": "Learn"}])
    monkeypatch.setattr(J, "_locked_topics", lambda sb, eid: (
        {"qre-1", "qre-2", "sbi-only"} if eid == "e-sbi" else {"qre-1", "qre-2", "ibps-only"}
    ))
    monkeypatch.setattr(J.shared_core, "summarize_regulatory_overlap",
                        lambda sb, uid: {"status": "insufficient_regulatory_exams", "exams": []})
    return state


def _build(**kw):
    return J.build_journey(object(), "u-1", locked_counts=lambda *a: {}, is_planner_ready=lambda *a: True,
                           now=NOW, **kw)


def test_strip_lists_every_tracked_exam_primary_first(world):
    out = _build()
    items = out["exams"]["items"]
    assert [c["slug"] for c in items] == ["sbi-po", "ibps-po"]
    assert items[0]["is_primary"] is True and items[0]["days_left"] == 60
    assert items[0]["pct_covered"] == pytest.approx(66.7)
    assert items[0]["verdict"] == {"status": "not_enough_data", "label": "Not enough data"}
    assert all(not k.startswith("_") for c in items for k in c)
    assert out["focus"]["slug"] == "sbi-po"
    assert out["clashes"] == [{"exams": ["SBI PO", "IBPS PO"], "slugs": ["sbi-po", "ibps-po"], "days_apart": 15}]


def test_focus_switches_with_the_exam_parameter(world):
    assert _build(focus_slug="ibps-po")["focus"]["slug"] == "ibps-po"
    assert _build(focus_slug="unknown")["focus"]["slug"] == "sbi-po"


def test_focus_detail_sections(world):
    focus = _build()["focus"]
    pace = focus["pace"]
    # 60 days in of 120 → 50% of time; 66.7% covered → ahead.
    assert pace["pct_time"] == 50.0 and pace["status"] == J.AHEAD and pace["label"] == "Ahead"
    assert pace["projection"]["status"] == "not_enough_data"  # nothing first studied in 28 days
    names = [p["name"] for p in focus["timeline"]["phases"]]
    assert names == ["Foundation", "Coverage", "Revision", "Mock-intensive", "Final sprint"]
    assert sum(1 for p in focus["timeline"]["phases"] if p["current"]) == 1
    assert focus["timeline"]["milestones"] == {
        "mocks_taken": 0, "revision_rounds_completed": 0, "round_label": "First reading",
    }
    assert [a["kind"] for a in focus["actions"]["items"]] == ["due_revision", "neglected_subject", "next_topic"]
    assert focus["verdict"]["available"] is True and focus["verdict"]["exam_name"] == "SBI PO"
    assert focus["trend"] == {"available": True, "mode": "full", "items": []}


def test_the_date_source_reaches_the_card_pace_and_timeline(world):
    world.update(source="estimate", learner=TODAY + timedelta(days=9))
    out = _build()
    card, focus = out["exams"]["items"][0], out["focus"]
    assert card["date_source"] == focus["pace"]["date_source"] == focus["timeline"]["date_source"] == "estimate"
    assert focus["target"] == {"exam_date": card["exam_date"], "days_left": 60, "date_source": "estimate",
                               "learner_date": (TODAY + timedelta(days=9)).isoformat()}
    assert focus["pace"]["status"] and len(focus["timeline"]["phases"]) == 5
    assert out["clashes"] == []


def test_a_non_primary_exam_has_no_plan_phases(world):
    timeline = _build(focus_slug="ibps-po")["focus"]["timeline"]
    assert timeline["phases"] == []
    assert timeline["start"] == _d(40).isoformat()  # first activity, not the plan's start


def test_shared_panel_for_two_exams_and_none_for_one(world):
    shared = _build()["shared"]
    assert shared["available"] is True
    assert [(sorted(g["exams"]), g["topic_count"], g["mastered"]) for g in shared["groups"]] == [
        (["IBPS PO", "SBI PO"], 2, 0)
    ]
    world["exams"] = EXAMS[:1]
    assert _build()["shared"] == {"available": True, "groups": []}


def test_regulatory_pair_uses_shared_core(world, monkeypatch):
    # shared_core says only qre-1 is common coverage; qre-2 is stream-specific
    # for these exams, so the generic overlap must not add it.
    monkeypatch.setattr(J.shared_core, "summarize_regulatory_overlap", lambda sb, uid: {
        "status": "ok",
        "exams": [{"id": "e-sbi"}, {"id": "e-ibps"}],
        "shared_core": ["qre-1"],
        "delta_by_exam": {"e-sbi": ["sbi-only"], "e-ibps": ["ibps-only"]},
    })
    groups = _build()["shared"]["groups"]
    assert [g["topic_count"] for g in groups] == [1] and groups[0]["topics"] == ["QRE-1"]


def test_shared_core_unavailable_fails_only_that_section(world, monkeypatch):
    monkeypatch.setattr(J.shared_core, "summarize_regulatory_overlap",
                        lambda sb, uid: {"status": "unavailable", "reason": "mastery_read_failed"})
    out = _build()
    assert out["shared"] == {"available": False}
    assert out["focus"]["pace"]["available"] is True


def test_a_not_ready_exam_gets_a_card_not_an_error(world):
    world["ready"] = {"sbi-po"}
    out = _build(focus_slug="ibps-po")
    card = out["exams"]["items"][1]
    assert card["planner_ready"] is False and card["pct_covered"] is None and card["has_pyqs"] is True
    focus = out["focus"]
    assert focus["planner_ready"] is False
    assert focus["subjects"] == {"available": False, "reason": "syllabus_coming_soon"}
    assert focus["verdict"]["available"] is True
    assert out["shared"] == {"available": True, "groups": []}


def test_a_failed_section_read_is_unavailable_and_the_rest_render(world, monkeypatch):
    def boom(sb, uid):
        raise RuntimeError("mock read failed")

    monkeypatch.setattr(J, "_mock_rows", boom)
    focus = _build()["focus"]
    assert focus["trend"] == {"available": False}
    assert focus["timeline"] == {"available": False}
    assert focus["actions"] == {"available": False}
    assert focus["pace"]["available"] is True and focus["subjects"]["available"] is True


def test_a_failed_roadmap_keeps_the_card(world, monkeypatch):
    def boom(sb, user_id, exam_id, now):
        raise roadmap.RoadmapReadError("coverage")

    monkeypatch.setattr(J, "_exam_roadmap", boom)
    out = _build()
    assert out["exams"]["items"][0]["pct_covered"] is None
    assert out["focus"]["pace"] == {"available": False}
    assert out["focus"]["verdict"]["available"] is True


def test_cache_is_per_user_and_per_focus(world):
    kw = dict(locked_counts=lambda *a: {}, is_planner_ready=lambda *a: True, now=NOW)
    first = J.get_journey(object(), "u-1", **kw)
    assert J.get_journey(object(), "u-1", **kw) is first
    calls = world["roadmap_calls"]
    assert J.get_journey(object(), "u-2", **kw) is not first
    assert world["roadmap_calls"] == calls + 2
    assert J.get_journey(object(), "u-1", focus_slug="ibps-po", **kw) is not first


def test_add_exam_tile_flag_is_passed_through(world):
    assert _build()["exams"]["add_exam_tile"] is False
    assert _build(add_exam_tile=True)["exams"]["add_exam_tile"] is True


# ─── endpoint ───────────────────────────────────────────────────────────────


def _client(user: dict) -> TestClient:
    app = FastAPI()
    app.include_router(study_os_api.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: user
    return TestClient(app)


def test_endpoint_returns_the_journey_and_gates_the_pro_tile(world, monkeypatch):
    monkeypatch.setattr(study_os_api, "get_supabase_admin", lambda: object())
    monkeypatch.setattr(study_os_api.plan_limits, "subscriptions_enabled", lambda: False)
    client = _client({"id": "u-9"})
    res = client.get("/api/study/journey", params={"exam": "ibps-po"})
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["focus"]["slug"] == "ibps-po" and body["exams"]["add_exam_tile"] is False

    J.clear_cache()
    monkeypatch.setattr(study_os_api.plan_limits, "subscriptions_enabled", lambda: True)
    monkeypatch.setattr(study_os_api.plan_limits, "tier_of", lambda user: "free")
    assert client.get("/api/study/journey").json()["exams"]["add_exam_tile"] is True
    J.clear_cache()
    monkeypatch.setattr(study_os_api.plan_limits, "tier_of", lambda user: "pro")
    assert client.get("/api/study/journey").json()["exams"]["add_exam_tile"] is False


def test_cut_1_verdict_accepts_an_explicit_exam(monkeypatch):
    from app.study_os import cutoff_compare, planner

    def never(sb, uid):
        raise AssertionError("the target exam must not be resolved when one is given")

    monkeypatch.setattr(planner, "_resolve_target_exam", never)
    monkeypatch.setattr(cutoff_compare, "_target", lambda sb, uid, eid, today: {"days_left": 12, "date_source": "official"})
    monkeypatch.setattr(cutoff_compare, "_full_mocks_for_exam", lambda sb, uid, eid: [])
    monkeypatch.setattr(cutoff_compare, "_phase_slugs", lambda sb, ids: {})
    monkeypatch.setattr(cutoff_compare, "learner_category", lambda sb, uid: None)
    monkeypatch.setattr(cutoff_compare, "_published_phase_cutoffs", lambda sb, eid: [])
    out = cutoff_compare.verdict(object(), "u", exam={"id": "e-2", "name": "IBPS PO"})
    assert out["exam_name"] == "IBPS PO" and out["days_left"] == 12 and out["status"] == "not_enough_data"
