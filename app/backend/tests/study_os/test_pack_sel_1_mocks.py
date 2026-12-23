"""PACK-SEL-1 — elective and qualifying sections in generated mocks (E2, E3, E6).

The real readiness → selection → freeze → scoring path on the in-memory SBStub,
on an SSC JE Paper I shaped phase: two compulsory sections (50 Q each) and three
branch sections (100 Q each) that are one elective group, common 120-minute
timer. A mock serves exactly one branch (full / short / adaptive); the choice is
frozen on the attempt and is the next mock's default; a qualifying section is
in the mock, scored on its own and outside the total. A phase without selection
kinds builds the same payload with or without the elective callback.
"""
from __future__ import annotations

import copy
from datetime import datetime, timedelta, timezone

import pytest

from app.exam_intelligence.diagnostics import section_structure_completeness
from app.study_os import generated_mock_attempt as svc
from app.study_os import mock_engine as engine
from app.study_os import mock_modes as mm
from app.study_os import planner, roadmap
from app.study_os.attempt_analytics.scoring import compute_scoring
from app.study_os.mock_blueprint_selection import build_blueprint_with_selection
from tests.study_os.test_generated_mock_attempt import _client
from tests.study_os.test_mock_fix_2_modes import EXAM, PHASE, SSC_TIER_I, USER, _sb, _section, _start

CYCLE = "cycle-2026"
CIVIL, ELEC, MECH = "s-civil", "s-elec", "s-mech"
BRANCH_LABELS = {
    CIVIL: "Part-A General Engineering (Civil & Structural)",
    ELEC: "Part-B General Engineering (Electrical)",
    MECH: "Part-C General Engineering (Mechanical)",
}
_THRESHOLDS = dict(selectable_statuses=["published"], verified_status="verified",
                   min_per_section=30, min_locked_coverage=1)


def _plain(sid, subj, label, order, qc):
    return _section(sid, subj, label, order, qc=qc, marks=qc, neg="-0.2500", dur=None)


def _branch(sid, order):
    return {**_plain(sid, f"subj-{sid[2:]}", BRANCH_LABELS[sid], order, 100),
            "selection_kind": "elective", "elective_group": "branch",
            "metadata": {"answer_mode": "objective", "elective_choice": "per_mock"}}


JE_PAPER_I = [
    _plain("s-gir", "subj-gir", "General Intelligence and Reasoning", 1, 50),
    _plain("s-ga", "subj-ga", "General Awareness", 2, 50),
    _branch(CIVIL, 3), _branch(ELEC, 4), _branch(MECH, 5),
]


def _je(*, per_subject=150, thin=(), topics=False):
    """SSC JE Paper I; ``thin`` branch sections get a 20-row bank."""
    over = {s["subject_id"]: (lambda i, subj=s["subject_id"]: {"topic_id": f"{subj}-t{i % 10}"})
            for s in JE_PAPER_I} if topics else None
    sb = _sb(copy.deepcopy(JE_PAPER_I), phases=[(PHASE, CYCLE, 120)], per_subject=per_subject, bank_over=over)
    for sid in thin:
        subj, kept = f"subj-{sid[2:]}", 0
        bank = []
        for q in sb.db["mock_question_bank"]:
            if q["subject_id"] == subj:
                kept += 1
                if kept > 20:
                    continue
            bank.append(q)
        sb.db["mock_question_bank"] = bank
    return sb


def _attempt(sb, attempt_id):
    return next(a for a in sb.db["mock_attempts"] if a["id"] == attempt_id)


def _section_ids(sb, attempt_id):
    return [s["section_id"] for s in _attempt(sb, attempt_id)["template_snapshot"]["sections"]]


def _phase_options(sb, user_id=USER):
    (phase,) = svc.build_mode_options(sb, exam_id=EXAM, user_id=user_id)["phases"]
    return phase


@pytest.fixture(autouse=True)
def _no_roadmap(monkeypatch):
    monkeypatch.setattr(roadmap, "build_roadmap", lambda *a, **k: {"subjects": []})


# ── helpers (pure) ──────────────────────────────────────────────────────────

def test_scope_sections_keeps_one_elective_and_leaves_a_plain_phase_alone():
    plain = [{"section_id": "a"}, {"section_id": "b"}]
    assert mm.scope_sections(plain, None) is plain and mm.scope_sections(plain, "a") is plain
    secs = [{"section_id": "a"}, {"section_id": "x", "selection_kind": "elective"},
            {"section_id": "y", "selection_kind": "elective"}, {"section_id": "q", "selection_kind": "qualifying"}]
    assert [s["section_id"] for s in mm.scope_sections(secs, "y")] == ["a", "y", "q"]
    assert [s["section_id"] for s in mm.scope_sections(secs, None)] == ["a", "q"]
    assert [s["section_id"] for s in mm.elective_sections(secs)] == ["x", "y"]


def test_structure_carries_selection_kind_only_where_it_is_not_compulsory():
    sb = _je()
    sb.db["exam_phase_sections"][0]["selection_kind"] = "compulsory"
    by_id = {s["section_id"]: s for s in section_structure_completeness(sb, EXAM)["sections"]}
    assert "selection_kind" not in by_id["s-gir"] and "elective_group" not in by_id["s-ga"]
    assert (by_id[CIVIL]["selection_kind"], by_id[CIVIL]["elective_group"]) == ("elective", "branch")


# ── E2: one branch only ─────────────────────────────────────────────────────

def test_full_mock_serves_the_chosen_branch_only():
    sb = _je()
    res = _start(sb, mode="full", elective_section_id=ELEC)
    assert res["outcome"] == "ready"
    assert res["question_count"] == 200 and res["time_limit_mins"] == 120
    assert _section_ids(sb, res["attempt_id"]) == ["s-gir", "s-ga", ELEC]
    snap = _attempt(sb, res["attempt_id"])["template_snapshot"]
    assert snap["elective"] == {"group": "branch", "section_id": ELEC, "section_label": BRANCH_LABELS[ELEC]}
    assert [s.get("selection_kind") for s in snap["sections"]] == [None, None, "elective"]
    subjects = {r["question_snapshot"]["section_name"] for r in sb.db["mock_attempt_responses"]}
    assert subjects == {"General Intelligence and Reasoning", "General Awareness", BRANCH_LABELS[ELEC]}
    (bp,) = sb.db["mock_generated_blueprints"]
    assert [s["section_id"] for s in bp["section_snapshot"]] == ["s-gir", "s-ga", ELEC]
    assert {s["section_id"] for s in bp["readiness_snapshot"]["verdict"]["sections"]} == {"s-gir", "s-ga", ELEC}


def test_short_mock_is_a_quarter_of_the_paper_one_candidate_sits():
    sb = _je()
    res = _start(sb, mode="short", elective_section_id=CIVIL)
    assert res["outcome"] == "ready"
    assert res["question_count"] == 50 and res["time_limit_mins"] == 30     # 25% of 200 Q / 120 min
    snap = _attempt(sb, res["attempt_id"])["template_snapshot"]
    assert [(s["section_id"], s["question_count"]) for s in snap["sections"]] == [
        ("s-gir", 13), ("s-ga", 12), (CIVIL, 25)]
    assert snap["elective"]["section_id"] == CIVIL


def test_adaptive_mock_serves_the_chosen_branch_only():
    from tests.study_os.test_adapt_1_adaptive_mock import _history

    sb = _je(topics=True)
    _history(sb, 30)
    res = _start(sb, mode="adaptive", elective_section_id=MECH)
    assert res["outcome"] == "ready" and res["mode"] == "adaptive"
    snap = _attempt(sb, res["attempt_id"])["template_snapshot"]
    assert [s["section_id"] for s in snap["sections"]] == ["s-gir", "s-ga", MECH]
    assert [p["section_id"] for p in snap["adaptive_plan"]] == ["s-gir", "s-ga", MECH]
    assert snap["elective"]["section_id"] == MECH and res["question_count"] == 50


def test_a_branch_that_is_not_ready_does_not_block_another_branch():
    sb = _je(thin=(MECH,))
    assert _start(sb, mode="full", elective_section_id=CIVIL)["outcome"] == "ready"
    refused = _start(sb, mode="full", elective_section_id=MECH)
    assert refused["outcome"] == "thin_bank"
    assert [s["section_id"] for s in refused["section_shortfall"]] == [MECH]


def test_no_choice_and_no_history_is_a_422_and_writes_nothing():
    sb = _je()
    with pytest.raises(mm.ModeRequestInvalid, match=mm.REASON_ELECTIVE_REQUIRED):
        _start(sb, mode="full")
    assert sb.db["mock_attempts"] == [] and sb.db["mock_generated_blueprints"] == []
    r = _client(sb, USER).post("/api/study/mocks/generated/start",
                               json={"exam_id": EXAM, "exam_phase_id": PHASE, "mode": "short"})
    assert r.status_code == 422 and mm.REASON_ELECTIVE_REQUIRED in r.json()["detail"]


@pytest.mark.parametrize("bad", ["s-gir", "s-nope"])
def test_a_section_outside_the_group_is_a_422(bad):
    with pytest.raises(mm.ModeRequestInvalid, match="not an elective section"):
        _start(_je(), mode="full", elective_section_id=bad)


def test_the_choice_is_reused_as_the_default_next_time():
    sb = _je()
    first = _start(sb, mode="short", elective_section_id=ELEC)
    sb.db["mock_attempts"][0].update(
        status="submitted", started_at=(datetime.now(timezone.utc) - timedelta(days=1)).isoformat())
    assert svc.last_elective_choice(sb, USER, EXAM) == ELEC
    assert svc.last_elective_choice(sb, "someone-else", EXAM) is None
    assert svc.last_elective_choice(sb, USER, "another-exam") is None

    r = _client(sb, USER).post("/api/study/mocks/generated/start",
                               json={"exam_id": EXAM, "exam_phase_id": PHASE, "mode": "full"})
    assert r.status_code == 200, r.text
    assert _section_ids(sb, r.json()["attempt_id"]) == ["s-gir", "s-ga", ELEC]
    assert r.json()["attempt_id"] != first["attempt_id"]


def test_the_api_passes_the_choice_through():
    sb = _je()
    r = _client(sb, USER).post("/api/study/mocks/generated/start", json={
        "exam_id": EXAM, "exam_phase_id": PHASE, "mode": "full", "elective_section_id": CIVIL})
    assert r.status_code == 200, r.text
    assert r.json()["question_count"] == 200
    assert _section_ids(sb, r.json()["attempt_id"]) == ["s-gir", "s-ga", CIVIL]


def test_fixed_test_is_one_section_and_stores_no_choice():
    # MOCK-SIZE-1's topic / subject tests on an elective phase: no branch is asked for.
    sb = _je(topics=True)
    sb.db["topics"].append({"id": "subj-mech-t0", "subject_id": "subj-mech", "name": "Thermodynamics",
                            "parent_topic_id": None, "level": "topic", "is_active": True})
    res = _start(sb, mode="topic", section_id=MECH, test_kind="topic_10", topic_id="subj-mech-t0")
    assert res["outcome"] == "ready" and res["question_count"] == 10
    assert res["time_limit_mins"] == 6            # 120 min / 200 Q of the paper with this branch
    snap = _attempt(sb, res["attempt_id"])["template_snapshot"]
    assert [s["section_id"] for s in snap["sections"]] == [MECH] and "elective" not in snap
    assert svc.last_elective_choice(sb, USER, EXAM) is None

    other = _start(sb, mode="topic", section_id="s-gir", test_kind="subject_25")
    assert other["outcome"] == "ready" and (other["question_count"], other["time_limit_mins"]) == (25, 15)


# ── E6: readiness and the picker ────────────────────────────────────────────

def test_options_offer_only_ready_branches_and_the_group_is_ready_with_one():
    sb = _je(thin=(MECH,))
    phase = _phase_options(sb)
    block = phase["elective"]
    assert block["group"] == "branch"
    assert [(s["section_id"], s["label"]) for s in block["sections"]] == [
        (CIVIL, BRANCH_LABELS[CIVIL]), (ELEC, BRANCH_LABELS[ELEC])]
    assert block["default_section_id"] == CIVIL            # no history: the first ready branch
    full = phase["modes"]["full"]
    assert (full["ready"], full["question_count"], full["time_limit_mins"]) == (True, 200, 120)
    assert [s["section_id"] for s in full["sections"]] == ["s-gir", "s-ga", CIVIL]
    assert (phase["modes"]["short"]["question_count"], phase["modes"]["short"]["time_limit_mins"]) == (50, 30)
    for s in block["sections"]:
        assert s["modes"]["full"]["ready"] and s["modes"]["full"]["question_count"] == 200
    # The fixed tests still list every objective section, each timed in its own paper.
    assert [t["section_id"] for t in phase["topic_sections"]] == ["s-gir", "s-ga", CIVIL, ELEC, MECH]
    assert {t["subject_test"]["time_limit_mins"] for t in phase["topic_sections"]} == {15}


def test_options_default_to_the_last_chosen_branch_when_it_is_still_ready():
    sb = _je()
    _start(sb, mode="short", elective_section_id=MECH)
    sb.db["mock_attempts"][0]["status"] = "submitted"
    assert _phase_options(sb)["elective"]["default_section_id"] == MECH
    assert [s["section_id"] for s in _phase_options(sb)["modes"]["full"]["sections"]][-1] == MECH

    thin = _je(thin=(MECH,))
    thin.db["mock_attempts"] = copy.deepcopy(sb.db["mock_attempts"])
    assert _phase_options(thin)["elective"]["default_section_id"] == CIVIL


def test_options_with_no_ready_branch_offer_no_picker_and_no_mock():
    sb = _je(thin=(CIVIL, ELEC, MECH))
    phase = _phase_options(sb)
    assert phase["elective"] == {"group": "branch", "default_section_id": None, "sections": []}
    assert not phase["modes"]["full"]["ready"]
    # Short needs 25 of the branch: a 20-row bank is below it too.
    assert not phase["modes"]["short"]["ready"]


def test_a_branch_ready_for_short_only_is_offered_for_short_only():
    sb = _je(per_subject=60)                         # every branch: 60 rows < 100, >= 25
    phase = _phase_options(sb)
    assert [s["section_id"] for s in phase["elective"]["sections"]] == [CIVIL, ELEC, MECH]
    assert not phase["modes"]["full"]["ready"] and phase["modes"]["short"]["ready"]


def test_options_and_start_agree_on_a_ready_card():
    sb = _je(thin=(MECH,))
    phase = _phase_options(sb)
    for s in phase["elective"]["sections"]:
        res = _start(sb, mode="full", elective_section_id=s["section_id"])
        assert res["outcome"] == "ready"
        assert (res["question_count"], res["time_limit_mins"]) == (
            s["modes"]["full"]["question_count"], s["modes"]["full"]["time_limit_mins"])
        sb.db["mock_attempts"][-1]["status"] = "submitted"


# ── E6: roadmap scope is unchanged ──────────────────────────────────────────

def test_per_mock_electives_stay_in_study_scope_and_study_choice_electives_still_scope():
    sb = _je()
    phases = [{"id": PHASE}]
    assert planner._in_scope_section_ids(sb, USER, EXAM, phases) is None     # as a phase with no elective
    # A 287 study-choice elective (no per-mock marker) still switches scoping on,
    # and the per-mock branches stay in scope beside the compulsory sections.
    sb.db["exam_phase_sections"].append({
        **_plain("s-opt", "subj-opt", "Optional Paper", 9, 50),
        "selection_kind": "elective", "elective_group": "upsc-cse-optional"})
    sb.db["user_exam_electives"] = []
    assert planner._in_scope_section_ids(sb, USER, EXAM, phases) == {"s-gir", "s-ga", CIVIL, ELEC, MECH}


# ── E3: qualifying sections ─────────────────────────────────────────────────

QUALIFYING = [
    _section("s-reason", "subj-reason", "Reasoning", 0),
    _section("s-quant", "subj-quant", "Quantitative Aptitude", 1),
    {**_section("s-ck", "subj-ck", "Computer Knowledge", 2), "selection_kind": "qualifying"},
]


def _answer(sb, attempt_id, snap, *, right, seq):
    option = snap["correct_option_id"] if right else next(
        o["id"] for o in snap["options"] if o["id"] != snap["correct_option_id"])
    engine.save_answer(sb, USER, attempt_id, snap["id"], option,
                       is_marked_for_review=False, client_seq=seq, time_spent_sec=3)


def test_a_qualifying_section_is_in_the_mock_and_outside_the_total():
    sb = _sb(QUALIFYING)
    res = _start(sb, mode="full")
    assert res["outcome"] == "ready" and res["question_count"] == 75
    snap = _attempt(sb, res["attempt_id"])["template_snapshot"]
    assert [s.get("selection_kind") for s in snap["sections"]] == [None, None, "qualifying"]
    assert "elective" not in snap
    rows = [r["question_snapshot"] for r in sb.db["mock_attempt_responses"]]
    by_section = {}
    for q in rows:
        by_section.setdefault(q["section_name"], []).append(q)
    assert all(q.get("qualifying") is True for q in by_section["Computer Knowledge"])
    assert not any("qualifying" in q for q in by_section["Reasoning"] + by_section["Quantitative Aptitude"])

    # Scored sections: 1 right, 1 wrong. Qualifying: 2 right, 1 wrong.
    _answer(sb, res["attempt_id"], by_section["Reasoning"][0], right=True, seq=1)
    _answer(sb, res["attempt_id"], by_section["Quantitative Aptitude"][0], right=False, seq=2)
    for i, right in enumerate((True, True, False)):
        _answer(sb, res["attempt_id"], by_section["Computer Knowledge"][i], right=right, seq=3 + i)
    out = engine.submit_attempt(sb, USER, res["attempt_id"])

    assert (out["total_correct"], out["total_wrong"], out["total_unattempted"]) == (1, 1, 48)
    assert float(out["score_raw"]) == pytest.approx(2.0 - 0.5)
    # The summary's percentage (analytics: score per scored question) counts the 50
    # scored questions, not all 75; the attempt row's is score over the 100 scored marks.
    assert float(out["score_percentage"]) == pytest.approx(1.5 / 50 * 100)
    assert float(_attempt(sb, res["attempt_id"])["score_percentage"]) == pytest.approx(1.5)
    assert out["qualifying_sections"] == [{
        "section_index": 2, "section_label": "Computer Knowledge",
        "correct": 2, "wrong": 1, "unattempted": 22, "marks": 3.5, "max_marks": 50.0}]
    # Every response keeps its own grade and marks, qualifying ones included.
    graded = [r for r in sb.db["mock_attempt_responses"] if r.get("is_correct") is not None]
    assert sorted(float(r["marks_awarded"]) for r in graded) == [-0.5, -0.5, 2.0, 2.0, 2.0]
    (compat,) = sb.db["mock_tests"]
    assert (compat["correct_answers"], compat["wrong_answers"], compat["total_marks"]) == (1, 1, 100)


def test_analytics_scoring_keeps_the_qualifying_section_row_out_of_the_summary():
    def resp(i, section, name, ok, qualifying=False):
        snap = {"section_index": section, "section_name": name, "marks": 2, "negative_marks": 0.5}
        if qualifying:
            snap["qualifying"] = True
        return {"question_id": f"q{i}", "is_correct": ok, "question_snapshot": snap}

    responses = [resp(0, 0, "Reasoning", True), resp(1, 0, "Reasoning", False), resp(2, 0, "Reasoning", None),
                 resp(3, 1, "Computer Knowledge", True, True), resp(4, 1, "Computer Knowledge", False, True)]
    summary, sections = compute_scoring({"template_snapshot": {}}, responses, {})
    assert (summary["total_correct"], summary["total_wrong"], summary["total_unattempted"]) == (1, 1, 1)
    assert float(summary["score_raw"]) == 1.5 and float(summary["net_marks"]) == 1.5
    assert float(summary["score_percentage"]) == pytest.approx(1.5 / 3 * 100)
    assert [(s["section_name"], s["correct"], s["wrong"], float(s["marks"])) for s in sections] == [
        ("Reasoning", 1, 1, 1.5), ("Computer Knowledge", 1, 1, 1.5)]

    plain = [{**r, "question_snapshot": {k: v for k, v in r["question_snapshot"].items() if k != "qualifying"}}
             for r in responses]
    all_in, _ = compute_scoring({"template_snapshot": {}}, plain, {})
    assert (all_in["total_correct"], all_in["total_wrong"], float(all_in["score_raw"])) == (2, 2, 3.0)


def test_short_mock_includes_the_qualifying_section():
    sb = _sb(QUALIFYING)
    res = _start(sb, mode="short")
    assert res["outcome"] == "ready"
    snap = _attempt(sb, res["attempt_id"])["template_snapshot"]
    assert [s["section_id"] for s in snap["sections"]] == ["s-reason", "s-quant", "s-ck"]


def test_a_subject_test_on_a_qualifying_section_is_scored_as_itself():
    """MOCK-SIZE-1 × E3: the one section of a fixed test is the score, not set apart."""
    sb = _sb(QUALIFYING)
    res = _start(sb, mode="topic", section_id="s-ck", test_kind="subject_25")
    assert res["outcome"] == "ready" and res["question_count"] == 25
    rows = [r["question_snapshot"] for r in sb.db["mock_attempt_responses"]]
    assert len(rows) == 25 and not any("qualifying" in q for q in rows)
    _answer(sb, res["attempt_id"], rows[0], right=True, seq=1)
    out = engine.submit_attempt(sb, USER, res["attempt_id"])
    assert (out["total_correct"], out["total_unattempted"], float(out["score_raw"])) == (1, 24, 2.0)
    assert "qualifying_sections" not in out and out["test_kind"] == "subject_25"


# ── packs without selection kinds: identical blueprints ─────────────────────

def _strip(payload: dict) -> dict:
    out = copy.deepcopy(payload)
    out.pop("user_id", None)
    return out


def test_a_phase_without_selection_kinds_builds_the_same_payload_with_or_without_the_callback():
    def build(**kw):
        return build_blueprint_with_selection(
            _sb(SSC_TIER_I), exam_id=EXAM, exam_phase_id=PHASE, user_id=USER, seed="seed-1",
            **_THRESHOLDS, **kw)

    def never(_group):
        raise AssertionError("no elective section: the callback must not be called")

    before, after = build(), build(elective_for=never)
    assert _strip(before) == _strip(after)
    assert before["question_ids"] == after["question_ids"] and len(before["question_ids"]) == 100
    text = repr(after)
    for key in ("selection_kind", "elective_group", "excluded_elective_sections", "qualifying"):
        assert key not in text


def test_a_plain_phase_attempt_and_options_carry_no_selection_keys():
    sb = _sb(SSC_TIER_I)
    res = _start(sb, mode="full", elective_section_id="ignored-on-a-plain-phase")
    assert res["outcome"] == "ready" and res["question_count"] == 100
    snap = sb.db["mock_attempts"][0]["template_snapshot"]
    assert "elective" not in snap and not any("selection_kind" in s for s in snap["sections"])
    assert not any("qualifying" in r["question_snapshot"] for r in sb.db["mock_attempt_responses"])
    assert "elective" not in _phase_options(sb)
