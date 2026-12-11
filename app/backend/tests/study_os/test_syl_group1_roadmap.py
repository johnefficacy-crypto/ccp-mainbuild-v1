"""SYL-GROUP-1 — roadmap grouped by exam paper (section), subject as sub-heading.

Pure derivation with fixed sections, plus the endpoint through the in-memory
stub so the real loader reads exam_phase_sections / exam_phases.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import study_os as study_os_api
from app.core.auth import get_current_user
from app.exam_intelligence.lookup import invalidate_exam_lookup_cache
from app.study_os.paper_groups import SectionInfo, group_for, spans_phases
from app.study_os.roadmap import RoadmapInputs, derive_roadmap, exam_rollup
from tests.persona_questions._stub import SBStub

NOW = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)
CSAT = "General Studies Paper II / CSAT"


@pytest.fixture(autouse=True)
def _clear_exam_cache():
    invalidate_exam_lookup_cache()
    yield
    invalidate_exam_lookup_cache()


def _node(tid: str, subject: str, *, parent: str | None = None) -> dict:
    return {"id": tid, "name": tid, "subject_id": subject, "parent_topic_id": parent, "level": None}


def _derive(nodes, coverage, sections, *, self_marked=()) -> list[dict]:
    inputs = RoadmapInputs(
        nodes={n["id"]: n for n in nodes},
        coverage_by_topic=coverage,
        subject_names={"s-quant": "Quantitative Aptitude", "s-reason": "Reasoning",
                       "s-comp": "Comprehension", "s-hist": "History", "s-pol": "Polity"},
        sections=sections,
        self_marked=set(self_marked),
    )
    return derive_roadmap(inputs, now=NOW)


def _cov(section: str | None, prio: float = 50) -> dict:
    return {"comparable_priority": prio, "section_id": section}


PRELIMS = SectionInfo(label=CSAT, phase_name="Prelims", phase_order=1, sort_order=2)
PRELIMS_GS = SectionInfo(label="General Studies Paper I", phase_name="Prelims",
                         phase_order=1, sort_order=1)
MAINS_GS1 = SectionInfo(label="General Studies I", phase_name="Mains", phase_order=2, sort_order=1)


def test_topic_with_section_coverage_sits_under_the_section_label():
    out = _derive([_node("t-h", "s-hist")], {"t-h": _cov("sec-gs1")}, {"sec-gs1": PRELIMS_GS})
    [g] = out
    assert (g["group_type"], g["group_label"], g["name"]) == (
        "section", "General Studies Paper I", "General Studies Paper I")
    assert [m["topic_id"] for m in g["macros"]] == ["t-h"]


def test_single_subject_section_has_no_subject_level():
    out = _derive([_node("a", "s-hist"), _node("b", "s-hist")],
                  {"a": _cov("sec-gs1"), "b": _cov("sec-gs1")}, {"sec-gs1": PRELIMS_GS})
    [g] = out
    assert "subject_groups" not in g
    assert g["subject_id"] == "s-hist"
    assert sorted(m["topic_id"] for m in g["macros"]) == ["a", "b"]


def test_csat_with_three_shared_subjects_is_one_group_with_subject_subheadings():
    # Shared QRE topics: three subjects, three section rows sharing one label.
    nodes = [_node("q1", "s-quant"), _node("r1", "s-reason"), _node("c1", "s-comp"),
             _node("q2", "s-quant")]
    cov = {"q1": _cov("sec-csat-q"), "r1": _cov("sec-csat-r"), "c1": _cov("sec-csat-c"),
           "q2": _cov("sec-csat-q")}
    sections = {"sec-csat-q": PRELIMS, "sec-csat-r": PRELIMS, "sec-csat-c": PRELIMS}
    [g] = _derive(nodes, cov, sections, self_marked={"q1"})
    assert (g["group_type"], g["group_label"]) == ("section", CSAT)
    assert g["subject_id"] is None
    subs = g["subject_groups"]
    assert [s["name"] for s in subs] == ["Comprehension", "Quantitative Aptitude", "Reasoning"]
    quant = next(s for s in subs if s["subject_id"] == "s-quant")
    assert sorted(m["topic_id"] for m in quant["macros"]) == ["q1", "q2"]
    # Rollups at paper and subject level.
    assert quant["rollup"]["pct_covered"] == 50.0 and quant["rollup"]["studied"] == 1
    assert g["rollup"]["pct_covered"] == 25.0 and g["rollup"]["not_started"] == 3
    assert len(g["macros"]) == 4  # flat list kept for back-compat


def test_no_section_keeps_subject_grouping():
    out = _derive([_node("a", "s-quant"), _node("b", "s-reason")],
                  {"a": _cov(None), "b": _cov(None)}, {})
    assert [(g["group_type"], g["group_label"], g["subject_id"]) for g in out] == [
        ("subject", "Quantitative Aptitude", "s-quant"),
        ("subject", "Reasoning", "s-reason"),
    ]
    assert all("subject_groups" not in g for g in out)


def test_unknown_section_id_falls_back_to_the_subject():
    [g] = _derive([_node("a", "s-quant")], {"a": _cov("sec-missing")}, {})
    assert (g["group_type"], g["group_label"]) == ("subject", "Quantitative Aptitude")


def test_two_phases_prefix_every_section_heading_with_the_phase_name():
    nodes = [_node("p", "s-hist"), _node("m", "s-hist")]
    cov = {"p": _cov("sec-pre"), "m": _cov("sec-main")}
    out = _derive(nodes, cov, {"sec-pre": PRELIMS_GS, "sec-main": MAINS_GS1})
    assert [g["group_label"] for g in out] == [
        "Prelims · General Studies Paper I",
        "Mains · General Studies I",
    ]


def test_one_phase_uses_the_plain_label():
    assert not spans_phases([{"section_id": "a"}, {"section_id": "b"}],
                            {"a": PRELIMS_GS, "b": PRELIMS})


def test_template_and_cycle_twins_with_the_same_phase_name_read_as_one_paper():
    twin = SectionInfo(label="General Studies I", phase_name="Mains", phase_order=2, sort_order=1)
    nodes = [_node("a", "s-hist"), _node("b", "s-hist")]
    out = _derive(nodes, {"a": _cov("sec-cycle"), "b": _cov("sec-template")},
                  {"sec-cycle": MAINS_GS1, "sec-template": twin})
    [g] = out
    assert g["group_label"] == "General Studies I"  # one phase name → no prefix
    assert sorted(m["topic_id"] for m in g["macros"]) == ["a", "b"]


def test_uncovered_macro_takes_its_covered_descendants_paper():
    nodes = [_node("mac", "s-pol"), _node("mic", "s-pol", parent="mac")]
    [g] = _derive(nodes, {"mic": _cov("sec-gs1")}, {"sec-gs1": PRELIMS_GS})
    assert g["group_label"] == "General Studies Paper I"
    assert [m["topic_id"] for m in g["macros"]] == ["mac"]


def test_a_topic_appears_once_and_the_exam_rollup_counts_each_leaf_once():
    # Canonical coverage (COV-PHASE-01): one row per topic → one paper.
    nodes = [_node("a", "s-hist"), _node("b", "s-pol")]
    cov = {"a": _cov("sec-pre"), "b": _cov("sec-main")}
    out = _derive(nodes, cov, {"sec-pre": PRELIMS_GS, "sec-main": MAINS_GS1}, self_marked={"a"})
    seen = [m["topic_id"] for g in out for m in g["macros"]]
    assert sorted(seen) == ["a", "b"]
    assert exam_rollup(out) == {"pct_covered": 50.0, "pct_mastered": 0.0}
    # Defensive: even a payload listing a macro twice counts it once.
    doubled = out + [{**out[0]}]
    assert exam_rollup(doubled) == {"pct_covered": 50.0, "pct_mastered": 0.0}


def test_group_for_without_a_row_is_the_subject():
    g = group_for(None, subject_id="s-x", subject_name="X", sections={}, prefix_phase=True)
    assert (g.type, g.label, g.key) == ("subject", "X", "subject:s-x")


# ─── endpoint: UPSC-shaped two-phase exam through the real loader ────────────

EXAM = "33333333-3333-3333-3333-333333333333"
PH_PRE, PH_MAIN = "ph-pre", "ph-main"


def _sec(sid: str, phase: str, subject: str, label: str, order: int) -> dict:
    return {"id": sid, "exam_phase_id": phase, "subject_id": subject, "section_label": label,
            "selection_kind": "compulsory", "elective_group": None, "sort_order": order}


def _ecov(cid: str, tid: str, phase: str, section: str) -> dict:
    return {"id": cid, "exam_id": EXAM, "exam_cycle_id": "cyc", "exam_phase_id": phase,
            "section_id": section, "topic_id": tid, "exam_priority_score": 70,
            "is_high_yield": False, "reviewer_status": "locked", "predictability_band": None}


def _topic(tid: str, name: str, subject: str) -> dict:
    return {"id": tid, "name": name, "subject_id": subject, "is_active": True,
            "parent_topic_id": None, "level": "topic"}


def _upsc_seed(**extra: Any) -> dict:
    seed: dict[str, Any] = {
        "profiles": [{"id": "u-1", "target_exam": EXAM}],
        "exams": [{"id": EXAM, "slug": "upsc-cse", "name": "UPSC CSE", "is_active": True}],
        "exam_cycles": [{"id": "cyc", "exam_id": EXAM}],
        "exam_phases": [
            {"id": PH_PRE, "exam_id": EXAM, "exam_cycle_id": "cyc", "phase_slug": "prelims",
             "phase_name": "Prelims", "phase_order": 1},
            {"id": PH_MAIN, "exam_id": EXAM, "exam_cycle_id": "cyc", "phase_slug": "mains",
             "phase_name": "Mains", "phase_order": 2},
        ],
        "exam_phase_sections": [
            _sec("s-pre-gs", PH_PRE, "sub-hist", "General Studies Paper I", 1),
            _sec("s-csat-q", PH_PRE, "sub-quant", CSAT, 2),
            _sec("s-csat-r", PH_PRE, "sub-reason", CSAT, 2),
            _sec("s-main-gs1", PH_MAIN, "sub-hist", "General Studies I", 1),
        ],
        "subjects": [
            {"id": "sub-hist", "name": "History", "slug": "history", "subject_group": None},
            {"id": "sub-quant", "name": "Quantitative Aptitude", "slug": "quant", "subject_group": None},
            {"id": "sub-reason", "name": "Reasoning", "slug": "reasoning", "subject_group": None},
        ],
        "topics": [
            _topic("t-anc", "Ancient India", "sub-hist"),
            _topic("t-num", "Number system", "sub-quant"),
            _topic("t-puz", "Puzzles", "sub-reason"),
            _topic("t-mod", "Modern India", "sub-hist"),
        ],
        "exam_topic_coverage": [
            _ecov("c1", "t-anc", PH_PRE, "s-pre-gs"),
            _ecov("c2", "t-num", PH_PRE, "s-csat-q"),
            _ecov("c3", "t-puz", PH_PRE, "s-csat-r"),
            _ecov("c4", "t-mod", PH_MAIN, "s-main-gs1"),
        ],
        "study_plans": [{"id": "plan-1", "user_id": "u-1", "exam_id": EXAM, "status": "active"}],
        "mock_generated_blueprints": [], "mock_attempts": [], "mock_attempt_responses": [],
        "user_topic_mastery": [], "user_topic_mastery_audit": [], "user_topic_self_marks": [],
        "study_tasks": [], "mock_tests": [], "mock_topic_breakdowns": [],
    }
    seed.update(extra)
    return seed


def _client(sb: SBStub) -> TestClient:
    app = FastAPI()
    app.include_router(study_os_api.router, prefix="/api")
    study_os_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    app.dependency_overrides[get_current_user] = lambda: {"id": "u-1", "role": "user"}
    return TestClient(app, raise_server_exceptions=False)


def test_upsc_two_phase_roadmap_prefixes_the_phase_and_groups_csat():
    res = _client(SBStub(_upsc_seed())).get(f"/api/study/progress/roadmap?exam_id={EXAM}")
    assert res.status_code == 200, res.text
    groups = res.json()["subjects"]
    assert [g["group_label"] for g in groups] == [
        "Prelims · General Studies Paper I",
        f"Prelims · {CSAT}",
        "Mains · General Studies I",
    ]
    csat = groups[1]
    assert [s["name"] for s in csat["subject_groups"]] == ["Quantitative Aptitude", "Reasoning"]
    assert "subject_groups" not in groups[0] and "subject_groups" not in groups[2]


@pytest.mark.parametrize("table,columns", [
    ("exam_phase_sections", "id, exam_phase_id, section_label, sort_order"),
    ("exam_phases", "id, phase_name, phase_order"),
])
def test_paper_read_failure_is_503(table, columns):
    # Fail ONLY the paper-label read (its exact column list), so the coverage
    # scoping reads of the same tables still succeed.
    sb = SBStub(_upsc_seed())
    real_table = sb.table

    class _Failing:
        def __init__(self, inner):
            self._inner = inner

        def select(self, cols, *a, **k):
            if cols == columns:
                raise RuntimeError("boom")
            return self._inner.select(cols, *a, **k)

        def __getattr__(self, name):
            return getattr(self._inner, name)

    sb.table = lambda name: _Failing(real_table(name)) if name == table else real_table(name)  # type: ignore[assignment]
    res = _client(sb).get(f"/api/study/progress/roadmap?exam_id={EXAM}")
    assert res.status_code == 503, res.text


# ─── Subject Hub list: same grouping ─────────────────────────────────────────

from app.study_os import subjects as subjects_service  # noqa: E402


def _hub(seed: dict) -> list[dict]:
    return [r for r in subjects_service.list_subjects(SBStub(seed), "u-1")
            if r.get("kind") != "current_affairs"]


def test_subject_hub_groups_cards_by_paper_with_the_phase_prefix():
    rows = _hub(_upsc_seed())
    assert [(r["group_label"], r["subject"]) for r in rows] == [
        ("Prelims · General Studies Paper I", "History"),
        (f"Prelims · {CSAT}", "Quantitative Aptitude"),
        (f"Prelims · {CSAT}", "Reasoning"),
        ("Mains · General Studies I", "History"),
    ]
    assert all(r["group_type"] == "section" for r in rows)
    assert all("_group_order" not in r for r in rows)


def test_subject_hub_without_sections_keeps_subject_cards():
    seed = _upsc_seed()
    for c in seed["exam_topic_coverage"]:
        c["section_id"] = None
    rows = _hub(seed)
    assert sorted((r["group_type"], r["group_label"]) for r in rows) == [
        ("subject", "History"), ("subject", "Quantitative Aptitude"), ("subject", "Reasoning"),
    ]
    history = next(r for r in rows if r["subject"] == "History")
    assert history["locked_topics"] == 2  # one card, as before


def test_subject_hub_paper_read_failure_degrades_to_subjects():
    seed = _upsc_seed()
    sb = SBStub(seed)
    real_table = sb.table

    class _Failing:
        def __init__(self, inner):
            self._inner = inner

        def select(self, cols, *a, **k):
            if cols == "id, phase_name, phase_order":
                raise RuntimeError("boom")
            return self._inner.select(cols, *a, **k)

        def __getattr__(self, name):
            return getattr(self._inner, name)

    sb.table = lambda name: _Failing(real_table(name)) if name == "exam_phases" else real_table(name)  # type: ignore[assignment]
    rows = [r for r in subjects_service.list_subjects(sb, "u-1") if r.get("kind") != "current_affairs"]
    assert rows and all(r["group_type"] == "subject" for r in rows)
