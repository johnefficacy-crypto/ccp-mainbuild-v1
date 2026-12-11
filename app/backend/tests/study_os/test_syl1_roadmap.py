"""SYL-1 — syllabus depth, studied sources, self-mark, % covered.

Runs the loader and endpoints against the in-memory Supabase stub through the
REAL ``load_scoped_coverage_checked``, so scoping is exercised, not mocked.
"""
from __future__ import annotations

from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import study_os as study_os_api
from app.core.auth import get_current_user
from app.exam_intelligence.lookup import invalidate_exam_lookup_cache
from tests.persona_questions._stub import SBStub

EXAM = "11111111-1111-1111-1111-111111111111"
OTHER_EXAM = "22222222-2222-2222-2222-222222222222"
PHASE = "ph-1"

M = "aaaaaaaa-0000-0000-0000-000000000001"     # covered macro
MI = "aaaaaaaa-0000-0000-0000-000000000002"    # covered microtopic under M
C = "aaaaaaaa-0000-0000-0000-000000000003"     # uncovered concept under MI (depth 3)
M2 = "aaaaaaaa-0000-0000-0000-000000000004"    # covered childless macro
OUT = "aaaaaaaa-0000-0000-0000-000000000005"   # active, never covered
OTHER = "aaaaaaaa-0000-0000-0000-000000000006"  # covered for OTHER_EXAM only

BP_PYQ_PAPER = "bp-pyq-paper"
BP_PYQ_TOPIC = "bp-pyq-topic"
BP_MOCK = "bp-mock"


@pytest.fixture(autouse=True)
def _clear_exam_cache():
    invalidate_exam_lookup_cache()
    yield
    invalidate_exam_lookup_cache()


def _cov(cid: str, tid: str, *, exam: str = EXAM) -> dict:
    return {"id": cid, "exam_id": exam, "exam_cycle_id": "cyc", "exam_phase_id": PHASE,
            "section_id": "sec-gs", "topic_id": tid, "exam_priority_score": 70,
            "is_high_yield": False, "reviewer_status": "locked",
            "predictability_band": None}


def _topic(tid: str, name: str, *, parent: str | None = None, level: str = "topic",
           active: bool = True) -> dict:
    return {"id": tid, "name": name, "subject_id": "sub-gs", "is_active": active,
            "parent_topic_id": parent, "level": level}


def _seed(**extra: Any) -> dict:
    seed: dict[str, Any] = {
        "profiles": [{"id": "u-1", "target_exam": EXAM}],
        "exams": [{"id": EXAM, "slug": "nabard", "name": "NABARD", "is_active": True}],
        "exam_phases": [{"id": PHASE, "exam_id": EXAM, "phase_slug": "mains"}],
        "exam_phase_sections": [
            {"id": "sec-gs", "exam_phase_id": PHASE, "subject_id": "sub-gs",
             "section_label": "gs", "selection_kind": "compulsory", "elective_group": None},
        ],
        "subjects": [{"id": "sub-gs", "name": "Reasoning", "slug": "gs", "subject_group": None}],
        "topics": [
            _topic(M, "Puzzles"),
            _topic(MI, "Seating", parent=M, level="microtopic"),
            _topic(C, "Circular seating", parent=MI, level="concept"),
            _topic(M2, "Syllogism"),
            _topic(OUT, "Not covered"),
            _topic(OTHER, "Other exam only"),
        ],
        "exam_topic_coverage": [
            _cov("c-m", M), _cov("c-mi", MI), _cov("c-m2", M2),
            _cov("c-other", OTHER, exam=OTHER_EXAM),
        ],
        "study_plans": [{"id": "plan-1", "user_id": "u-1", "exam_id": EXAM, "status": "active"}],
        "mock_generated_blueprints": [
            {"id": BP_PYQ_PAPER, "source": "pyq_practice_paper"},
            {"id": BP_PYQ_TOPIC, "source": "pyq_practice_topic"},
            {"id": BP_MOCK, "source": "exam_realistic"},
        ],
        "mock_attempts": [],
        "mock_attempt_responses": [],
        "user_topic_mastery": [],
        "user_topic_mastery_audit": [],
        "user_topic_self_marks": [],
        "study_tasks": [],
    }
    seed.update(extra)
    return seed


def _attempt(aid: str, blueprint: str | None, answers: list[tuple[str | None, str | None]],
             *, user: str = "u-1", template: str | None = None) -> tuple[dict, list[dict]]:
    """An attempt plus responses: each (topic_id, selected_option_id).

    Mirrors migration 175's XOR: exactly one of template_id / blueprint is set.
    """
    attempt = {"id": aid, "user_id": user, "generated_blueprint_id": blueprint,
               "template_id": template, "status": "submitted"}
    responses = [
        {"id": f"{aid}-r{i}", "attempt_id": aid, "selected_option_id": opt,
         "numeric_answer": None, "answer_text": None, "is_visited": True,
         "question_snapshot": {"topic_id": tid, "microtopic_id": None}}
        for i, (tid, opt) in enumerate(answers)
    ]
    return attempt, responses


def _with_attempts(*attempts: tuple[dict, list[dict]], **extra: Any) -> dict:
    return _seed(
        mock_attempts=[a for a, _ in attempts],
        mock_attempt_responses=[r for _, rs in attempts for r in rs],
        **extra,
    )


def _client(sb: SBStub) -> TestClient:
    app = FastAPI()
    app.include_router(study_os_api.router, prefix="/api")
    study_os_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    app.dependency_overrides[get_current_user] = lambda: {"id": "u-1", "role": "user"}
    return TestClient(app, raise_server_exceptions=False)


def _roadmap(sb: SBStub) -> dict:
    res = _client(sb).get(f"/api/study/progress/roadmap?exam_id={EXAM}")
    assert res.status_code == 200, res.text
    return res.json()


def _nodes(body: dict) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for s in body["subjects"]:
        stack = list(s["macros"])
        while stack:
            n = stack.pop()
            out[n["topic_id"]] = n
            stack.extend(n["children"])
    return out


# ─── S3 depth ───────────────────────────────────────────────────────────────


def test_recursive_tree_at_depth_three():
    body = _roadmap(SBStub(_seed()))
    [subj] = body["subjects"]
    macro = next(m for m in subj["macros"] if m["topic_id"] == M)
    [micro] = macro["children"]
    [concept] = micro["children"]
    assert (micro["topic_id"], micro["level"]) == (MI, "microtopic")
    # The concept has no coverage row of its own: it is a descendant of a
    # covered node, so it is on the roadmap (L1).
    assert (concept["topic_id"], concept["level"], concept["children"]) == (C, "concept", [])
    # Deeper nodes carry studied fields only — no score/attempts/flags.
    assert "score" not in concept and "weak" not in concept
    assert {"studied", "studied_sources", "self_marked"} <= set(concept)
    # Macro keeps its ROADMAP-01 fields.
    assert {"score", "attempts", "weak", "revise", "history"} <= set(macro)


def test_uncovered_and_other_exam_topics_are_not_in_the_tree():
    ids = set(_nodes(_roadmap(SBStub(_seed()))))
    assert ids == {M, MI, C, M2}


def test_inactive_descendant_is_excluded():
    seed = _seed()
    seed["topics"] = [t if t["id"] != C else {**t, "is_active": False} for t in seed["topics"]]
    assert C not in _nodes(_roadmap(SBStub(seed)))


# ─── S2 studied sources ─────────────────────────────────────────────────────


def test_studied_from_a_completed_task():
    seed = _seed(study_tasks=[{"id": "k1", "user_id": "u-1", "topic_id": MI,
                               "subject_id": "sub-gs", "status": "completed"}])
    n = _nodes(_roadmap(SBStub(seed)))[MI]
    assert (n["studied"], n["studied_sources"], n["state"]) == (True, ["task"], "studied")


@pytest.mark.parametrize("status", ["carried_forward", "skipped", "planned", "missed"])
def test_non_completed_tasks_do_not_count(status):
    seed = _seed(study_tasks=[{"id": "k1", "user_id": "u-1", "topic_id": MI,
                               "subject_id": "sub-gs", "status": status}])
    n = _nodes(_roadmap(SBStub(seed)))[MI]
    assert n["studied"] is False and n["studied_sources"] == []


@pytest.mark.parametrize("blueprint", [BP_PYQ_PAPER, BP_PYQ_TOPIC])
def test_studied_from_pyq_practice_paper_and_topic_mode(blueprint):
    seed = _with_attempts(_attempt("att-1", blueprint, [(C, "opt-1")]))
    n = _nodes(_roadmap(SBStub(seed)))[C]
    assert (n["studied"], n["studied_sources"]) == (True, ["pyq"])


def test_studied_from_a_generated_mock():
    seed = _with_attempts(_attempt("att-1", BP_MOCK, [(M2, "opt-1")]))
    n = _nodes(_roadmap(SBStub(seed)))[M2]
    assert (n["studied"], n["studied_sources"], n["state"]) == (True, ["mock"], "studied")


def test_studied_from_a_self_mark():
    seed = _seed(user_topic_self_marks=[{"user_id": "u-1", "topic_id": C}])
    n = _nodes(_roadmap(SBStub(seed)))[C]
    assert (n["studied"], n["studied_sources"], n["self_marked"]) == (True, ["self"], True)


def test_all_sources_are_listed_in_fixed_order():
    seed = _with_attempts(
        _attempt("att-p", BP_PYQ_PAPER, [(MI, "o")]),
        _attempt("att-m", BP_MOCK, [(MI, "o")]),
        study_tasks=[{"id": "k", "user_id": "u-1", "topic_id": MI, "subject_id": "sub-gs",
                      "status": "completed"}],
        user_topic_self_marks=[{"user_id": "u-1", "topic_id": MI}],
    )
    assert _nodes(_roadmap(SBStub(seed)))[MI]["studied_sources"] == ["task", "pyq", "mock", "self"]


def test_numeric_and_text_answers_count_as_answered():
    a1, r1 = _attempt("att-n", BP_MOCK, [(M2, None)])
    r1[0]["numeric_answer"] = 42
    a2, r2 = _attempt("att-t", BP_PYQ_PAPER, [(C, None)])
    r2[0]["answer_text"] = "An answer"
    nodes = _nodes(_roadmap(SBStub(_with_attempts((a1, r1), (a2, r2)))))
    assert nodes[M2]["studied_sources"] == ["mock"]
    assert nodes[C]["studied_sources"] == ["pyq"]


def test_microtopic_tag_on_the_snapshot_counts_for_that_node():
    a, rs = _attempt("att-1", BP_PYQ_TOPIC, [(None, "opt")])
    rs[0]["question_snapshot"] = {"topic_id": None, "microtopic_id": MI}
    assert _nodes(_roadmap(SBStub(_with_attempts((a, rs)))))[MI]["studied"] is True


def test_empty_attempt_marks_nothing():
    # Visited, unanswered rows: an attempt row exists but zero answers.
    seed = _with_attempts(_attempt("att-1", BP_MOCK, [(M2, None), (C, None), (MI, None)]))
    nodes = _nodes(_roadmap(SBStub(seed)))
    assert not any(n["studied"] for n in nodes.values())
    assert nodes[M2]["state"] == "not_started"


def test_blank_text_answer_is_not_answered():
    a, rs = _attempt("att-1", BP_PYQ_PAPER, [(C, None)])
    rs[0]["answer_text"] = "   "
    assert _nodes(_roadmap(SBStub(_with_attempts((a, rs)))))[C]["studied"] is False


def test_below_floor_attempt_marks_studied_and_writes_no_mastery():
    # 3 answered < SPINE-1's 5-per-attempt floor: no mastery, still studied.
    seed = _with_attempts(_attempt("att-1", BP_MOCK, [(M2, "a"), (M2, "b"), (C, "c")]))
    sb = SBStub(seed)
    nodes = _nodes(_roadmap(sb))
    assert nodes[M2]["studied"] is True and nodes[C]["studied"] is True
    assert nodes[M2]["state"] == "studied" and nodes[M2]["score"] is None
    assert sb.db["user_topic_mastery"] == [] and sb.db["user_topic_mastery_audit"] == []


def test_another_users_attempt_does_not_count():
    seed = _with_attempts(_attempt("att-1", BP_MOCK, [(M2, "a")], user="u-2"))
    assert _nodes(_roadmap(SBStub(seed)))[M2]["studied"] is False


def test_template_mock_answer_counts_as_mock():
    # SYL-1-FIX1 (T1): a template attempt (template_id, no blueprint) is a mock.
    seed = _with_attempts(_attempt("att-1", None, [(M2, "a"), (C, None)], template="tpl-1"))
    nodes = _nodes(_roadmap(SBStub(seed)))
    assert (nodes[M2]["studied"], nodes[M2]["studied_sources"]) == (True, ["mock"])
    assert nodes[M2]["state"] == "studied"
    assert nodes[C]["studied"] is False  # unanswered row on C marks nothing


def test_template_mock_with_zero_answered_marks_nothing():
    seed = _with_attempts(_attempt("att-1", None, [(M2, None), (MI, None)], template="tpl-1"))
    nodes = _nodes(_roadmap(SBStub(seed)))
    assert not any(n["studied"] for n in nodes.values())


def test_template_and_generated_mocks_share_the_mock_source():
    seed = _with_attempts(
        _attempt("att-t", None, [(MI, "a")], template="tpl-1"),
        _attempt("att-g", BP_MOCK, [(MI, "b")]),
        _attempt("att-p", BP_PYQ_PAPER, [(MI, "c")]),
    )
    assert _nodes(_roadmap(SBStub(seed)))[MI]["studied_sources"] == ["pyq", "mock"]


def test_attempt_with_neither_template_nor_blueprint_is_not_a_source():
    # Impossible under migration 175's XOR check; defensive, never guessed.
    seed = _with_attempts(_attempt("att-1", None, [(M2, "a")]))
    assert _nodes(_roadmap(SBStub(seed)))[M2]["studied"] is False


def test_another_users_template_mock_does_not_count():
    seed = _with_attempts(_attempt("att-1", None, [(M2, "a")], user="u-2", template="tpl-1"))
    assert _nodes(_roadmap(SBStub(seed)))[M2]["studied"] is False


def test_no_push_down_from_macro_to_children():
    seed = _seed(user_topic_self_marks=[{"user_id": "u-1", "topic_id": M}])
    nodes = _nodes(_roadmap(SBStub(seed)))
    assert nodes[M]["studied"] is True and nodes[M]["state"] == "studied"
    assert nodes[MI]["studied"] is False and nodes[C]["studied"] is False


def test_no_push_up_from_concept_to_ancestors():
    seed = _seed(user_topic_self_marks=[{"user_id": "u-1", "topic_id": C}])
    nodes = _nodes(_roadmap(SBStub(seed)))
    assert nodes[C]["studied"] is True
    assert nodes[MI]["studied"] is False
    assert nodes[M]["studied"] is False and nodes[M]["state"] == "not_started"


def test_self_mark_never_makes_a_macro_mastered():
    seed = _seed(user_topic_self_marks=[{"user_id": "u-1", "topic_id": M2}])
    n = _nodes(_roadmap(SBStub(seed)))[M2]
    assert n["state"] == "studied" and n["weak"] is False and n["revise"] is False


# ─── S4 % covered ───────────────────────────────────────────────────────────


def test_pct_covered_on_a_subject_with_mixed_depth():
    # Units: C (deepest under M) and M2 (childless macro) → 2 units.
    seed = _seed(user_topic_self_marks=[{"user_id": "u-1", "topic_id": C}])
    body = _roadmap(SBStub(seed))
    [subj] = body["subjects"]
    assert subj["rollup"]["pct_covered"] == 50.0
    assert subj["rollup"]["pct_mastered"] == 0.0
    assert body["rollup"] == {"pct_covered": 50.0, "pct_mastered": 0.0}


def test_studied_intermediate_node_is_not_a_unit():
    # MI has a child, so MI is not countable; only its leaf C is.
    seed = _seed(user_topic_self_marks=[{"user_id": "u-1", "topic_id": MI}])
    assert _roadmap(SBStub(seed))["rollup"]["pct_covered"] == 0.0


def test_mastered_childless_macro_counts_as_covered():
    seed = _seed(
        user_topic_mastery=[{"id": "m", "user_id": "u-1", "topic_id": M2, "exam_id": EXAM,
                             "mastery_score": 90, "updated_at": "2026-12-01T00:00:00+00:00"}],
        user_topic_mastery_audit=[
            {"id": f"a{i}", "user_id": "u-1", "topic_id": M2, "attempt_id": f"att-{i}",
             "after_mastery_db": 90, "at": "2026-12-01T00:00:00+00:00"} for i in range(2)
        ],
    )
    body = _roadmap(SBStub(seed))
    assert _nodes(body)[M2]["state"] == "mastered"
    assert body["rollup"] == {"pct_covered": 50.0, "pct_mastered": 50.0}


# ─── S1 self-mark endpoints ─────────────────────────────────────────────────


def _url(tid: str) -> str:
    return f"/api/study/roadmap/topics/{tid}/self-mark"


def test_put_is_idempotent_and_writes_only_the_ledger():
    sb = SBStub(_seed())
    client = _client(sb)
    for _ in range(2):
        res = client.put(_url(MI))
        assert res.status_code == 200, res.text
        assert res.json() == {"topic_id": MI, "self_marked": True}
    assert [(r["user_id"], r["topic_id"]) for r in sb.db["user_topic_self_marks"]] == [("u-1", MI)]
    assert sb.db["user_topic_mastery"] == [] and sb.db["user_topic_mastery_audit"] == []


def test_delete_is_idempotent():
    sb = SBStub(_seed(user_topic_self_marks=[{"user_id": "u-1", "topic_id": MI},
                                             {"user_id": "u-2", "topic_id": MI}]))
    client = _client(sb)
    for _ in range(2):
        res = client.delete(_url(MI))
        assert res.status_code == 200, res.text
        assert res.json() == {"topic_id": MI, "self_marked": False}
    # Only the caller's mark went; another user's stays.
    assert sb.db["user_topic_self_marks"] == [{"user_id": "u-2", "topic_id": MI}]
    assert sb.db["user_topic_mastery"] == []


def test_put_then_roadmap_shows_self_marked():
    sb = SBStub(_seed())
    client = _client(sb)
    assert client.put(_url(C)).status_code == 200
    assert _nodes(_roadmap(sb))[C]["self_marked"] is True
    assert client.delete(_url(C)).status_code == 200
    assert _nodes(_roadmap(sb))[C]["self_marked"] is False


def test_descendant_of_covered_node_can_be_marked():
    # C has no coverage row itself; its ancestors do.
    assert _client(SBStub(_seed())).put(_url(C)).status_code == 200


@pytest.mark.parametrize("tid", [OUT, OTHER, "aaaaaaaa-0000-0000-0000-0000000000ff"])
def test_404_outside_plan_coverage(tid):
    sb = SBStub(_seed())
    for method in ("put", "delete"):
        res = getattr(_client(sb), method)(_url(tid))
        assert res.status_code == 404
        assert res.json()["detail"] == {"reason": "topic_not_in_plan_coverage"}
    assert sb.db["user_topic_self_marks"] == []


def test_404_without_an_active_plan():
    sb = SBStub(_seed(study_plans=[{"id": "p", "user_id": "u-1", "exam_id": EXAM,
                                    "status": "archived"}]))
    assert _client(sb).put(_url(MI)).status_code == 404
    assert sb.db["user_topic_self_marks"] == []


def test_404_for_draft_coverage():
    seed = _seed()
    seed["exam_topic_coverage"] = [{**c, "reviewer_status": "draft"} for c in seed["exam_topic_coverage"]]
    assert _client(SBStub(seed)).put(_url(MI)).status_code == 404


def test_404_for_inactive_topic():
    seed = _seed()
    seed["topics"] = [t if t["id"] != M2 else {**t, "is_active": False} for t in seed["topics"]]
    assert _client(SBStub(seed)).put(_url(M2)).status_code == 404


def test_plan_on_another_exam_opens_only_that_exam():
    seed = _seed(study_plans=[{"id": "p", "user_id": "u-1", "exam_id": OTHER_EXAM,
                               "status": "active"}])
    client = _client(SBStub(seed))
    assert client.put(_url(OTHER)).status_code == 200
    assert client.put(_url(MI)).status_code == 404


def test_scope_read_failure_is_503():
    sb = SBStub(_seed())
    real_table = sb.table

    def table(name):
        if name == "study_plans":
            raise RuntimeError("boom")
        return real_table(name)

    sb.table = table  # type: ignore[assignment]
    assert _client(sb).put(_url(MI)).status_code == 503


def test_invalid_topic_id_is_422():
    assert _client(SBStub(_seed())).put(_url("not-a-uuid")).status_code == 422


# ─── SYL-1-FIX2: logged mock reviews ────────────────────────────────────────


def _logged(mid: str, source_type: str, breakdowns: list[dict], *, user: str = "u-1") -> dict:
    return {
        "mock_tests": [{"id": mid, "user_id": user, "source_type": source_type}],
        "mock_topic_breakdowns": [
            {"id": f"{mid}-b{i}", "mock_test_id": mid, **b} for i, b in enumerate(breakdowns)
        ],
    }


def _merge(*parts: dict) -> dict:
    out: dict = {"mock_tests": [], "mock_topic_breakdowns": []}
    for p in parts:
        for k, v in p.items():
            out[k] = out.get(k, []) + v
    return out


@pytest.mark.parametrize("source_type", ["manual_log", "imported_result"])
def test_logged_mock_with_answers_marks_topic_studied(source_type):
    seed = _seed(**_logged("mt-1", source_type, [
        {"topic_id": M2, "correct_answers": 2, "wrong_answers": 1, "skipped_questions": 0},
    ]))
    n = _nodes(_roadmap(SBStub(seed)))[M2]
    assert (n["studied"], n["studied_sources"], n["state"]) == (True, ["mock"], "studied")


def test_logged_mock_skipped_only_marks_nothing():
    seed = _seed(**_logged("mt-1", "manual_log", [
        {"topic_id": M2, "correct_answers": 0, "wrong_answers": 0, "skipped_questions": 5},
        {"topic_id": C, "correct_answers": None, "wrong_answers": None, "skipped_questions": 3},
    ]))
    nodes = _nodes(_roadmap(SBStub(seed)))
    assert nodes[M2]["studied"] is False and nodes[C]["studied"] is False


def test_one_wrong_answer_is_enough():
    seed = _seed(**_logged("mt-1", "manual_log", [
        {"topic_id": C, "correct_answers": 0, "wrong_answers": 1},
    ]))
    assert _nodes(_roadmap(SBStub(seed)))[C]["studied_sources"] == ["mock"]


def test_another_users_logged_mock_is_not_counted():
    seed = _seed(**_logged("mt-1", "manual_log", [
        {"topic_id": M2, "correct_answers": 3, "wrong_answers": 0},
    ], user="u-2"))
    assert _nodes(_roadmap(SBStub(seed)))[M2]["studied"] is False


def test_platform_attempt_mock_tests_row_is_ignored():
    # Its breakdown alone never marks studied: platform attempts are counted
    # from their responses only.
    seed = _seed(**_logged("mt-p", "platform_attempt", [
        {"topic_id": M2, "correct_answers": 3, "wrong_answers": 1},
    ]))
    assert _nodes(_roadmap(SBStub(seed)))[M2]["studied"] is False


def test_platform_attempt_is_not_double_counted():
    # The attempt marks M2 via its responses; the mirrored platform_attempt
    # mock_tests row adds nothing, and a logged review shares the same source.
    a, rs = _attempt("att-1", BP_MOCK, [(M2, "a")])
    seed = _with_attempts((a, rs), **_merge(
        _logged("mt-p", "platform_attempt", [{"topic_id": MI, "correct_answers": 4, "wrong_answers": 0}]),
        _logged("mt-l", "manual_log", [{"topic_id": M2, "correct_answers": 1, "wrong_answers": 0}]),
    ))
    nodes = _nodes(_roadmap(SBStub(seed)))
    assert nodes[M2]["studied_sources"] == ["mock"]
    assert nodes[MI]["studied"] is False


def test_logged_mock_outside_the_universe_is_dropped():
    seed = _seed(**_logged("mt-1", "manual_log", [
        {"topic_id": OUT, "correct_answers": 3, "wrong_answers": 0},
    ]))
    assert OUT not in _nodes(_roadmap(SBStub(seed)))


def test_logged_mock_read_failure_is_503():
    sb = SBStub(_seed())
    real_table = sb.table

    def table(name):
        if name == "mock_topic_breakdowns":
            raise RuntimeError("boom")
        return real_table(name)

    sb.table = table  # type: ignore[assignment]
    seed_ok = _seed(**_logged("mt-1", "manual_log", [{"topic_id": M2, "correct_answers": 1}]))
    sb.db.update({k: seed_ok[k] for k in ("mock_tests", "mock_topic_breakdowns")})
    res = _client(sb).get(f"/api/study/progress/roadmap?exam_id={EXAM}")
    assert res.status_code == 503


# ─── SYL-FIX-3: practice credits the deepest tagged node ─────────────────────

M3 = "aaaaaaaa-0000-0000-0000-000000000007"   # covered macro with a leaf microtopic
LEAF = "aaaaaaaa-0000-0000-0000-000000000008"  # microtopic under M3, no children
STRAY = "aaaaaaaa-0000-0000-0000-000000000009"  # microtopic outside the roadmap tree


def _leaf_seed(*attempts: tuple[dict, list[dict]]) -> dict:
    seed = _with_attempts(*attempts)
    seed["topics"] = seed["topics"] + [
        _topic(M3, "Coding-decoding"),
        _topic(LEAF, "Letter shift", parent=M3, level="microtopic"),
        {**_topic(STRAY, "Elsewhere", parent=OUT, level="microtopic"), "subject_id": "sub-x"},
    ]
    seed["exam_topic_coverage"] = seed["exam_topic_coverage"] + [_cov("c-m3", M3)]
    return seed


def _tagged(aid: str, blueprint: str | None, topic: str | None, micro: str | None,
            *, opt: str | None = "opt", template: str | None = None):
    a, rs = _attempt(aid, blueprint, [(topic, opt)], template=template)
    rs[0]["question_snapshot"] = {"topic_id": topic, "microtopic_id": micro}
    return a, rs


def test_pyq_answer_with_microtopic_credits_the_microtopic_only():
    nodes = _nodes(_roadmap(SBStub(_leaf_seed(_tagged("att-1", BP_PYQ_TOPIC, M3, LEAF)))))
    assert (nodes[LEAF]["studied"], nodes[LEAF]["studied_sources"]) == (True, ["pyq"])
    # No push-up: the macro is not credited from the same response.
    assert nodes[M3]["studied"] is False and nodes[M3]["studied_sources"] == []
    assert nodes[M3]["state"] == "not_started"


def test_microtopic_credit_raises_pct_covered():
    before = _roadmap(SBStub(_leaf_seed()))["rollup"]["pct_covered"]
    after = _roadmap(
        SBStub(_leaf_seed(_tagged("att-1", BP_PYQ_PAPER, M3, LEAF)))
    )["rollup"]["pct_covered"]
    assert after > before


def test_macro_only_tagged_question_credits_the_macro():
    nodes = _nodes(_roadmap(SBStub(_leaf_seed(_tagged("att-1", BP_PYQ_PAPER, M3, None)))))
    assert (nodes[M3]["studied"], nodes[M3]["studied_sources"]) == (True, ["pyq"])
    assert nodes[LEAF]["studied"] is False


def test_microtopic_outside_the_tree_falls_back_to_the_macro():
    nodes = _nodes(_roadmap(SBStub(_leaf_seed(_tagged("att-1", BP_PYQ_PAPER, M3, STRAY)))))
    assert STRAY not in nodes
    assert (nodes[M3]["studied"], nodes[M3]["studied_sources"]) == (True, ["pyq"])
    assert nodes[LEAF]["studied"] is False


def test_neither_tag_in_the_tree_credits_nothing():
    nodes = _nodes(_roadmap(SBStub(_leaf_seed(_tagged("att-1", BP_PYQ_PAPER, OUT, STRAY)))))
    assert not any(n["studied"] for n in nodes.values())


def test_unanswered_microtopic_response_credits_nothing():
    nodes = _nodes(_roadmap(SBStub(_leaf_seed(_tagged("att-1", BP_PYQ_PAPER, M3, LEAF, opt=None)))))
    assert not any(n["studied"] for n in nodes.values())


@pytest.mark.parametrize("blueprint,template", [(BP_MOCK, None), (None, "tpl-1")])
def test_generated_and_template_mocks_follow_the_same_rule(blueprint, template):
    seed = _leaf_seed(
        _tagged("att-1", blueprint, M3, LEAF, template=template),
        _tagged("att-2", blueprint, M3, STRAY, template=template),
    )
    nodes = _nodes(_roadmap(SBStub(seed)))
    assert nodes[LEAF]["studied_sources"] == ["mock"]
    assert nodes[M3]["studied_sources"] == ["mock"]  # only via the STRAY fallback


def test_template_mock_micro_answer_does_not_credit_the_macro():
    seed = _leaf_seed(_tagged("att-1", None, M3, LEAF, template="tpl-1"))
    nodes = _nodes(_roadmap(SBStub(seed)))
    assert nodes[LEAF]["studied_sources"] == ["mock"]
    assert nodes[M3]["studied"] is False


def test_logged_mock_breakdown_still_credits_the_topic_it_names():
    seed = _merge(
        _leaf_seed(),
        _logged("mt-1", "manual_log",
                [{"id": "b1", "topic_id": M3, "correct_answers": 1, "wrong_answers": 0}]),
    )
    nodes = _nodes(_roadmap(SBStub(seed)))
    assert nodes[M3]["studied_sources"] == ["mock"]
    assert nodes[LEAF]["studied"] is False
