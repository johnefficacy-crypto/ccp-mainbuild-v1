"""MOCK-FIX-1 — pattern-driven marking + snapshot section breakdown (D3, D5).

Generated-mock fixtures mirror the LIVE pattern shapes PATTERN-DATA-1 committed
(exam_phase_sections.negative_marking = signed per-question string;
metadata.answer_mode / metadata.marks_per_question_varies), run through the real
readiness → blueprint → freeze → submit path on the in-memory SBStub.
"""
from __future__ import annotations

import pytest

from app.study_os import generated_mock_attempt as svc
from app.study_os import mock_engine as engine
from app.study_os import pyq_practice
from app.study_os.attempt_analytics.scoring import compute_scoring
from tests.persona_questions._stub import SBStub
from tests.study_os.test_generated_mock_attempt import _client, _question

EXAM = "exam-live"
PHASE = "phase-live"
USER = "user-mf1"


def _section(sid, subj, label, order, *, mode="objective", qc=25, marks=50,
             neg="-0.5000", varies=False) -> dict:
    meta = {"answer_mode": mode}
    if varies:
        meta["marks_per_question_varies"] = True
    return {
        "id": sid, "exam_phase_id": PHASE, "subject_id": subj,
        "section_label": label, "question_count": qc, "marks": marks,
        "duration_mins": None, "negative_marking": neg, "sort_order": order,
        "metadata": meta,
    }


def _sb(sections: list[dict], *, phase: dict | None = None, per_subject: int = 35) -> SBStub:
    bank, options, n = [], [], 0
    for sec in sections:
        for _ in range(per_subject):
            q, opts = _question(n, sec["subject_id"])
            q["exam_id"] = EXAM
            bank.append(q)
            options.extend(opts)
            n += 1
    sb = SBStub()
    sb.db.update({
        "exam_phases": [{
            "id": PHASE, "exam_id": EXAM, "phase_name": "P", "phase_slug": "p",
            "phase_order": 1, "duration_mins": 60, **(phase or {}),
        }],
        "exam_phase_sections": sections,
        "mock_question_bank": bank,
        "mock_question_options": options,
        "exam_topic_coverage": [
            {"id": f"cov-{s['id']}", "exam_id": EXAM, "exam_phase_id": PHASE,
             "section_id": s["id"], "reviewer_status": "locked"}
            for s in sections
        ],
        "mock_generated_blueprints": [],
        "mock_attempts": [],
        "mock_attempt_responses": [],
        "mock_tests": [],
    })
    return sb


def _start(sb):
    return svc.persist_and_start(sb, user_id=USER, exam_id=EXAM, exam_phase_id=PHASE)


def _responses(sb, attempt_id):
    return [r for r in sb.db["mock_attempt_responses"] if r["attempt_id"] == attempt_id]


def _reasons(result) -> dict:
    return {r["section_label"]: r["reasons"] for r in result["section_reasons"]}


SSC_TIER_I = [
    _section("s-reason", "subj-reason", "General Intelligence and Reasoning", 0),
    _section("s-ga", "subj-ga", "General Awareness", 1),
    _section("s-quant", "subj-quant", "Quantitative Aptitude", 2),
    _section("s-eng", "subj-eng", "English Comprehension", 3),
]


# ── SSC CGL tier-i: 4 objective sections, -0.5000 ────────────────────────────

def test_ssc_tier_i_is_ready_and_a_wrong_answer_deducts_half_a_mark():
    sb = _sb(SSC_TIER_I)
    res = _start(sb)
    assert res["outcome"] == "ready"
    assert res["question_count"] == 100
    rows = _responses(sb, res["attempt_id"])
    assert {(r["question_snapshot"]["marks"], r["question_snapshot"]["negative_marks"]) for r in rows} == {(2.0, 0.5)}

    att = sb.db["mock_attempts"][0]
    snap_sections = att["template_snapshot"]["sections"]
    assert [s["marks_per_wrong"] for s in snap_sections] == [0.5] * 4
    assert "marks_per_wrong" not in att["template_snapshot"]  # no phase-level default

    # One wrong answer, one right answer.
    wrong, right = rows[0]["question_snapshot"], rows[1]["question_snapshot"]
    wrong_opt = next(o["id"] for o in wrong["options"] if o["id"] != wrong["correct_option_id"])
    engine.save_answer(sb, USER, res["attempt_id"], wrong["id"], wrong_opt,
                       is_marked_for_review=False, client_seq=1, time_spent_sec=3)
    engine.save_answer(sb, USER, res["attempt_id"], right["id"], right["correct_option_id"],
                       is_marked_for_review=False, client_seq=2, time_spent_sec=3)
    out = engine.submit_attempt(sb, USER, res["attempt_id"])
    assert out["total_wrong"] == 1 and out["total_correct"] == 1
    assert float(out["score_raw"]) == pytest.approx(2.0 - 0.5)


def test_generated_snapshot_carries_section_index_and_label():
    sb = _sb(SSC_TIER_I)
    res = _start(sb)
    rows = _responses(sb, res["attempt_id"])
    seen = {(r["question_snapshot"]["section_index"], r["question_snapshot"]["section_name"]) for r in rows}
    assert seen == {
        (0, "General Intelligence and Reasoning"), (1, "General Awareness"),
        (2, "Quantitative Aptitude"), (3, "English Comprehension"),
    }


# ── PFRDA phase 2: descriptive Paper 1 + objective Paper 2 ───────────────────

def test_pfrda_phase_2_is_ready_built_from_the_objective_paper_only():
    sections = [
        _section("s-p1", "subj-eng", "Paper 1: English (Descriptive Test)", 0,
                 mode="descriptive", qc=3, marks=100, neg=None),
        {**_section("s-p2", "subj-gen", "Paper 2 (General Stream)", 1,
                    qc=50, marks=100, neg="-0.5000"),
         # MOCK-FIX-2: with a descriptive paper excluded, the phase duration no
         # longer times the mock — the objective paper needs its own duration
         # (without it the full mock is duration_missing: test_mock_fix_2_modes).
         "duration_mins": 120},
    ]
    sb = _sb(sections, phase={"metadata": {"answer_mode": "mixed"}}, per_subject=60)
    res = _start(sb)
    assert res["outcome"] == "ready"
    assert res["question_count"] == 50
    att = sb.db["mock_attempts"][0]
    assert [s["section_label"] for s in att["template_snapshot"]["sections"]] == ["Paper 2 (General Stream)"]
    rows = _responses(sb, res["attempt_id"])
    assert {r["question_snapshot"]["subject_id"] for r in rows} == {"subj-gen"}
    assert {r["question_snapshot"]["negative_marks"] for r in rows} == {0.5}


# ── NABARD phase 2: objective section varies=true + 2 descriptive ────────────

def test_nabard_phase_2_is_not_ready_because_marks_vary():
    sections = [
        _section("s-i", "subj-eng", "Paper I: General English", 0,
                 mode="descriptive", qc=3, marks=100, neg=None),
        _section("s-obj", "subj-esi", "Paper II: ESI & ARD (Objective)", 1,
                 qc=30, marks=50, neg=None, varies=True),
        _section("s-desc", "subj-esi", "Paper II: ESI & ARD (Descriptive)", 2,
                 mode="descriptive", qc=None, marks=50, neg=None),
    ]
    sb = _sb(sections, phase={"negative_marking": "-0.2500"})
    res = _start(sb)
    assert res["outcome"] == "blocked"
    assert _reasons(res) == {"Paper II: ESI & ARD (Objective)": ["marks_per_question_varies"]}
    assert sb.db["mock_attempts"] == [] and sb.db["mock_generated_blueprints"] == []


# ── UPSC mains: all descriptive ──────────────────────────────────────────────

def test_upsc_mains_is_not_ready_with_no_objective_sections():
    sections = [
        _section(f"s-{i}", f"subj-{i}", label, i, mode="descriptive", qc=None, marks=250, neg=None)
        for i, label in enumerate(["Essay", "General Studies I", "General Studies II"])
    ]
    sb = _sb(sections, phase={"metadata": {"answer_mode": "descriptive"}})
    res = _start(sb)
    assert res["outcome"] == "blocked"
    assert [r["reasons"] for r in res["section_reasons"]] == [["no_objective_sections"]]
    assert sb.db["mock_attempts"] == []


def test_not_ready_reasons_ride_the_existing_409():
    sections = [
        _section("s-0", "subj-0", "Essay", 0, mode="descriptive", qc=None, marks=250, neg=None),
    ]
    client = _client(_sb(sections))
    r = client.post("/api/study/mocks/generated/start",
                    json={"exam_id": EXAM, "exam_phase_id": PHASE})
    assert r.status_code == 409
    detail = r.json()["detail"]
    assert detail["outcome"] == "blocked"
    assert detail["section_reasons"][0]["reasons"] == ["no_objective_sections"]


# ── Section NULL / phase fallback / explicit 0 ───────────────────────────────

def test_section_negative_null_uses_the_phase_value():
    sections = [_section("s-a", "subj-a", "A", 0, neg=None)]
    sb = _sb(sections, phase={"negative_marking": "-0.2500"})
    res = _start(sb)
    assert res["outcome"] == "ready"
    assert {r["question_snapshot"]["negative_marks"] for r in _responses(sb, res["attempt_id"])} == {0.25}


def test_both_negative_values_null_is_not_ready():
    sections = [_section("s-a", "subj-a", "A", 0, neg=None)]
    res = _start(_sb(sections))
    assert res["outcome"] == "blocked"
    assert _reasons(res) == {"A": ["negative_marking_missing"]}


def test_unparseable_negative_marking_is_not_ready():
    sections = [_section("s-a", "subj-a", "A", 0, neg="a quarter")]
    res = _start(_sb(sections))
    assert _reasons(res) == {"A": ["negative_marking_invalid"]}


def test_marks_missing_everywhere_is_not_ready():
    sections = [_section("s-a", "subj-a", "A", 0, marks=None)]
    res = _start(_sb(sections))
    assert _reasons(res) == {"A": ["marks_missing"]}


def test_section_marks_missing_uses_phase_totals():
    sections = [_section("s-a", "subj-a", "A", 0, marks=None)]
    sb = _sb(sections, phase={"total_marks": 75, "total_questions": 25})
    res = _start(sb)
    assert res["outcome"] == "ready"
    assert {r["question_snapshot"]["marks"] for r in _responses(sb, res["attempt_id"])} == {3.0}


def test_explicit_zero_negative_marking_deducts_nothing():
    sections = [_section("s-a", "subj-a", "A", 0, neg="0")]
    sb = _sb(sections, phase={"negative_marking": "-0.5000"})
    res = _start(sb)
    assert res["outcome"] == "ready"
    rows = _responses(sb, res["attempt_id"])
    snap = rows[0]["question_snapshot"]
    assert snap["negative_marks"] == 0.0
    wrong_opt = next(o["id"] for o in snap["options"] if o["id"] != snap["correct_option_id"])
    engine.save_answer(sb, USER, res["attempt_id"], snap["id"], wrong_opt,
                       is_marked_for_review=False, client_seq=1, time_spent_sec=3)
    out = engine.submit_attempt(sb, USER, res["attempt_id"])
    assert out["total_wrong"] == 1
    assert float(out["score_raw"]) == 0.0


# ── Template path (mock_engine.start_attempt) ────────────────────────────────

def _template_sb(**template_over) -> tuple[SBStub, list[dict]]:
    questions, options = [], []
    for i in range(2):
        q, opts = _question(500 + i, "subj-x")
        questions.append(q)
        options.extend(opts)
    template = {
        "id": "tmpl-1", "slug": "tmpl", "name": "Template", "status": "active",
        "total_questions": 2, "duration_sec": 600, "negative_marking": True,
        "marks_per_correct": 1, "marks_per_wrong": 0,
        "config": {"question_ids": [q["id"] for q in questions]},
    }
    template.update(template_over)
    sb = SBStub()
    sb.db.update({
        "mock_templates": [template],
        "mock_question_bank": questions,
        "mock_question_options": options,
        "mock_attempts": [],
        "mock_attempt_responses": [],
        "mock_template_sections": [],
    })
    return sb, questions


def test_template_marks_per_wrong_zero_deducts_nothing():
    sb, _questions = _template_sb(marks_per_wrong=0)
    out = engine.start_attempt(sb, USER, "tmpl")
    assert {q["negative_marks"] for q in out["questions"]} == {0.0}
    rows = _responses(sb, out["attempt_id"])
    assert {r["question_snapshot"]["negative_marks"] for r in rows} == {0.0}
    assert sb.db["mock_attempts"][0]["template_snapshot"]["marks_per_wrong"] == 0.0
    snap = rows[0]["question_snapshot"]
    wrong_opt = next(o["id"] for o in snap["options"] if o["id"] != snap["correct_option_id"])
    engine.save_answer(sb, USER, out["attempt_id"], snap["id"], wrong_opt,
                       is_marked_for_review=False, client_seq=1, time_spent_sec=3)
    res = engine.submit_attempt(sb, USER, out["attempt_id"])
    assert res["total_wrong"] == 1
    assert float(res["score_raw"]) == 0.0


def test_template_null_marks_per_wrong_refuses_to_start():
    sb, _questions = _template_sb(marks_per_wrong=None)
    with pytest.raises(LookupError, match="marks_per_wrong"):
        engine.start_attempt(sb, USER, "tmpl")
    assert sb.db["mock_attempts"] == []
    assert sb.db["mock_attempt_responses"] == []


def test_template_sections_are_frozen_into_the_snapshot():
    sb, questions = _template_sb()
    sb.db["mock_template_sections"] = [
        {"id": "ts-0", "template_id": "tmpl-1", "section_index": 0, "name": "Reasoning",
         "question_count": 1, "selector": {"mode": "fixed", "question_ids": [questions[0]["id"]]}},
        {"id": "ts-1", "template_id": "tmpl-1", "section_index": 1, "name": "Quant",
         "question_count": 1, "selector": {"mode": "fixed", "question_ids": [questions[1]["id"]]}},
    ]
    for q in questions:
        q["reviewer_status"] = "published"
    sb.db["pyq_mock_question_projections"] = []
    out = engine.start_attempt(sb, USER, "tmpl")
    by_q = {r["question_id"]: r["question_snapshot"] for r in _responses(sb, out["attempt_id"])}
    assert (by_q[questions[0]["id"]]["section_index"], by_q[questions[0]["id"]]["section_name"]) == (0, "Reasoning")
    assert (by_q[questions[1]["id"]]["section_index"], by_q[questions[1]["id"]]["section_name"]) == (1, "Quant")


# ── Section breakdown (D5) ───────────────────────────────────────────────────

def _q(qid: str, subject_id: str | None) -> dict:
    return {
        "id": qid, "question_text": "t", "question_type": "mcq", "subject_id": subject_id,
        "correct_option_id": f"{qid}-a",
        "options": [{"id": f"{qid}-a", "option_text": "a", "option_index": 1},
                    {"id": f"{qid}-b", "option_text": "b", "option_index": 2}],
    }


def test_pyq_practice_over_two_subjects_shows_two_named_sections():
    qs = {"q1": _q("q1", "subj-hist"), "q2": _q("q2", "subj-geo"), "q3": _q("q3", "subj-hist")}
    _tmpl, rows, _ids = pyq_practice._build_practice_payload(
        ["q1", "q2", "q3"], qs, exam_id=EXAM, exam_phase_id=None, source="pyq_practice",
        mode="paper", target_id="paper-1",
        subject_names={"subj-hist": "History", "subj-geo": "Geography"},
    )
    assert [(r["question_snapshot"]["section_index"], r["question_snapshot"]["section_name"]) for r in rows] == [
        (0, "History"), (1, "Geography"), (0, "History"),
    ]
    assert {r["question_snapshot"]["negative_marks"] for r in rows} == {0.0}  # practice: no negative
    responses = [{**r, "is_correct": True} for r in rows]
    _summary, sections = compute_scoring({"template_snapshot": {}}, responses, {})
    assert [(s["section_index"], s["section_name"], s["correct"]) for s in sections] == [
        (0, "History", 2), (1, "Geography", 1),
    ]


def test_pyq_practice_unknown_subject_name_reads_general():
    qs = {"q1": _q("q1", None), "q2": _q("q2", "subj-x")}
    _tmpl, rows, _ids = pyq_practice._build_practice_payload(
        ["q1", "q2"], qs, exam_id=EXAM, exam_phase_id=None, source="pyq_practice",
        mode="paper", target_id="paper-1",
    )
    assert [r["question_snapshot"]["section_name"] for r in rows] == ["General", "General"]


def test_old_snapshot_without_section_fields_still_reads_general():
    responses = [
        {"question_id": "q1", "is_correct": True, "question_snapshot": {"marks": 1, "negative_marks": 0.25}},
        {"question_id": "q2", "is_correct": False, "question_snapshot": {"marks": 1, "negative_marks": 0.25}},
    ]
    summary, sections = compute_scoring({"template_snapshot": {}}, responses, {})
    assert [(s["section_index"], s["section_name"]) for s in sections] == [(0, "General")]
    assert float(summary["score_raw"]) == pytest.approx(0.75)


def test_analytics_zero_penalty_does_not_fall_through_to_template_value():
    responses = [{"question_id": "q1", "is_correct": False,
                  "question_snapshot": {"marks": 2, "negative_marks": 0.0}}]
    summary, _sections = compute_scoring(
        {"template_snapshot": {"marks_per_wrong": 0.25}}, responses, {}
    )
    assert float(summary["score_raw"]) == 0.0


# ── Checkpost follow-ups ─────────────────────────────────────────────────────

def test_a_section_level_mixed_answer_mode_is_not_ready():
    sections = [_section("s-a", "subj-a", "Paper II (mixed)", 0, mode="mixed")]
    sb = _sb(sections)
    res = _start(sb)
    assert res["outcome"] == "blocked"
    assert _reasons(res) == {"Paper II (mixed)": ["mixed_section_unsupported"]}
    assert sb.db["mock_attempts"] == [] and sb.db["mock_generated_blueprints"] == []


def test_a_mixed_phase_does_not_make_its_unlabelled_sections_mixed():
    section = _section("s-a", "subj-a", "A", 0)
    section["metadata"] = {}  # no section-level answer mode
    sb = _sb([section], phase={"metadata": {"answer_mode": "mixed"}})
    assert _start(sb)["outcome"] == "ready"


def test_envelope_counts_only_objective_structural_gaps():
    from app.study_os.mock_blueprint import _structural_envelope

    sections = [
        _section("s-desc", "subj-eng", "Paper 1: English (Descriptive Test)", 0,
                 mode="descriptive", qc=None, marks=100, neg=None),
        _section("s-obj", "subj-gen", "Paper 2", 1, marks=None),
    ]
    sb = _sb(sections, phase={"total_marks": 50, "total_questions": 25})
    env = _structural_envelope(sb, exam_id=EXAM, exam_phase_id=PHASE)
    assert env["authored_sections_missing_structure"] == 2
    assert env["sections_missing_structure"] == 0
    (obj,) = env["sections"]
    assert obj["missing"] == [] and obj["structure_complete"] is True
    assert obj["marks_per_correct"] == 2.0


def test_template_null_marking_with_an_active_attempt_still_answers_conflict():
    sb, _questions = _template_sb(marks_per_wrong=None)
    sb.db["mock_attempts"].append({
        "id": "att-live", "user_id": USER, "template_id": "tmpl-1",
        "status": "in_progress", "expires_at": "2999-01-01T00:00:00+00:00",
    })
    with pytest.raises(engine.ConflictError):
        engine.start_attempt(sb, USER, "tmpl")
