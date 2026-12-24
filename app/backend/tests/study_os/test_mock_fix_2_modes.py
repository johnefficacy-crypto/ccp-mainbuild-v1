"""MOCK-FIX-2 — full / short / topic generated mocks, pattern timing, options.

Pure ``mock_modes`` arithmetic (D2-M2 targets, time limits) plus the real
readiness → selection → freeze path and the two API routes on the in-memory
SBStub, with fixtures in the live pattern shapes (MOCK-FIX-1 conventions).
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone

import pytest

from app.study_os import generated_mock_attempt as svc
from app.study_os import mock_modes as mm
from tests.persona_questions._stub import SBStub
from tests.study_os.test_generated_mock_attempt import _client, _question

EXAM = "exam-live"
PHASE = "phase-live"
CYCLE = "cycle-2026"
USER = "user-mf2"


def _section(sid, subj, label, order, *, phase=PHASE, mode="objective", qc=25, marks=50,
             neg="-0.5000", dur=15) -> dict:
    return {
        "id": sid, "exam_phase_id": phase, "subject_id": subj,
        "section_label": label, "question_count": qc, "marks": marks,
        "duration_mins": dur, "negative_marking": neg, "sort_order": order,
        "metadata": {"answer_mode": mode},
    }


SSC_TIER_I = [
    _section("s-reason", "subj-reason", "General Intelligence and Reasoning", 0),
    _section("s-ga", "subj-ga", "General Awareness", 1),
    _section("s-quant", "subj-quant", "Quantitative Aptitude", 2),
    _section("s-eng", "subj-eng", "English Comprehension", 3),
]

TOPICS = [
    {"id": "t-pct", "subject_id": "subj-quant", "name": "Percentages", "level": "microtopic", "is_active": True},
    {"id": "t-ratio", "subject_id": "subj-quant", "name": "Ratio", "level": "microtopic", "is_active": True},
    {"id": "t-idioms", "subject_id": "subj-eng", "name": "Idioms", "level": "microtopic", "is_active": True},
]


class CountingSB(SBStub):
    """SBStub that counts the queries opened per table."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.reads: Counter = Counter()

    def table(self, name):
        self.reads[name] += 1
        return super().table(name)


def _sb(sections=SSC_TIER_I, *, phases=None, per_subject=35, bank_over=None,
        cycles=None) -> CountingSB:
    """One exam; ``phases`` = [(phase_id, cycle_id, duration_mins)]."""
    phases = phases or [(PHASE, CYCLE, 60)]
    bank, options, n = [], [], 0
    for subj in dict.fromkeys(s["subject_id"] for s in sections):
        for _ in range(per_subject):
            q, opts = _question(n, subj, exam_id=EXAM, **((bank_over or {}).get(subj, lambda i: {})(n)))
            bank.append(q)
            options.extend(opts)
            n += 1
    sb = CountingSB()
    sb.db.update({
        "exam_cycles": cycles if cycles is not None else [
            {"id": CYCLE, "exam_id": EXAM, "status": "active", "year": 2026},
        ],
        "exam_phases": [
            {"id": pid, "exam_id": EXAM, "exam_cycle_id": cid, "phase_name": f"Phase {pid}",
             "phase_slug": pid, "phase_order": i, "duration_mins": dur}
            for i, (pid, cid, dur) in enumerate(phases)
        ],
        "exam_phase_sections": sections,
        "topics": list(TOPICS),
        "mock_question_bank": bank,
        "mock_question_options": options,
        "exam_topic_coverage": [
            {"id": f"cov-{s['id']}", "exam_id": EXAM, "exam_phase_id": s["exam_phase_id"],
             "section_id": s["id"], "reviewer_status": "locked"}
            for s in sections
        ],
        "mock_generated_blueprints": [],
        "mock_attempts": [],
        "mock_attempt_responses": [],
        "mock_tests": [],
    })
    return sb


def _start(sb, **mode):
    return svc.persist_and_start(sb, user_id=USER, exam_id=EXAM, exam_phase_id=PHASE, **mode)


def _minutes_until(expires_at: str) -> float:
    delta = datetime.fromisoformat(expires_at) - datetime.now(timezone.utc)
    return delta.total_seconds() / 60


def _secs(counts, *, labels=None, durs=None):
    return [
        {"section_id": f"s{i}", "section_label": (labels or {}).get(i), "question_count": c,
         "duration_mins": (durs or {}).get(i)}
        for i, c in enumerate(counts)
    ]


# ── B. targets (pure) ───────────────────────────────────────────────────────

def test_nabard_phase_1_short_is_50_with_the_tie_to_the_larger_section():
    # NABARD Grade A phase 1: 20/30/20/20/10/20/40/40 = 200.
    sections = _secs([20, 30, 20, 20, 10, 20, 40, 40])
    t = mm.short_targets(sections)
    assert sum(t.values()) == 50
    assert t["s1"] == 8   # English Language (30): 7.5 wins the .5 tie
    assert t["s4"] == 2   # Decision Making (10): 2.5 loses it
    assert [t[f"s{i}"] for i in range(8)] == [5, 8, 5, 5, 2, 5, 10, 10]


def test_ssc_tier_i_short_is_25_split_7_6_6_6_in_pattern_order():
    t = mm.short_targets(_secs([25, 25, 25, 25]))
    assert [t[f"s{i}"] for i in range(4)] == [7, 6, 6, 6]


def test_floor_one_keeps_a_tiny_section_in_and_the_total_fixed():
    # 40-question phase: total 10; the 2-question section's quota is 0.5 and
    # loses the tie to the larger section, then the floor gives it 1.
    t = mm.short_targets(_secs([38, 2]))
    assert t == {"s0": 9, "s1": 1}
    assert sum(t.values()) == mm.short_total(40) == 10


def test_full_targets_are_the_pattern_counts_and_topic_is_one_section():
    sections = _secs([20, 30])
    assert mm.section_targets("full", sections) == {"s0": 20, "s1": 30}
    assert mm.section_targets("topic", sections, section_id="s1", test_kind="subject_25") == {"s1": 25}
    assert mm.section_targets("topic", sections, section_id="s1", test_kind="topic_10") == {"s1": 10}


@pytest.mark.parametrize("kw", [
    {"section_id": "s9", "test_kind": "topic_10"},   # not an objective section
    {"section_id": "s0", "test_kind": "topic_15"},   # not a fixed test
    {"section_id": "s0"},                            # no test kind
])
def test_topic_targets_refuse_a_bad_request(kw):
    with pytest.raises(mm.ModeRequestInvalid):
        mm.section_targets("topic", _secs([20, 30]), **kw)


def test_unknown_mode_is_refused():
    with pytest.raises(mm.ModeRequestInvalid):
        mm.section_targets("sprint", _secs([20]))


# ── C. time (pure) ──────────────────────────────────────────────────────────

SSC_SECS = _secs([25, 25, 25, 25], durs={0: 15, 1: 15, 2: 15, 3: 15})


def test_ssc_full_time_is_60_minutes():
    out = mm.time_limit("full", SSC_SECS, mm.section_targets("full", SSC_SECS),
                        phase_duration_mins=60, has_excluded_sections=False)
    assert out["time_limit_mins"] == 60
    assert out["section_time_mins"] == {"s0": 15, "s1": 15, "s2": 15, "s3": 15}


def test_ssc_short_time_is_5_4_4_4_17_minutes():
    # Per section, rounded up: 15 × 7/25 = 4.2 → 5; 15 × 6/25 = 3.6 → 4.
    out = mm.time_limit("short", SSC_SECS, mm.short_targets(SSC_SECS),
                        phase_duration_mins=60, has_excluded_sections=False)
    assert out["section_time_mins"] == {"s0": 5, "s1": 4, "s2": 4, "s3": 4}
    assert out["time_limit_mins"] == 17


def test_non_sectional_phase_uses_the_phase_duration():
    secs = _secs([20, 30, 20, 20, 10, 20, 40, 40])
    full = mm.time_limit("full", secs, mm.section_targets("full", secs),
                         phase_duration_mins=120, has_excluded_sections=False)
    short = mm.time_limit("short", secs, mm.short_targets(secs),
                          phase_duration_mins=120, has_excluded_sections=False)
    assert full["time_limit_mins"] == 120
    assert short["time_limit_mins"] == 30  # 120 × 50/200


def test_pfrda_phase_2_full_is_duration_missing():
    # Descriptive Paper 1 is excluded; objective Paper 2 has no own duration, so
    # the phase total (which includes Paper 1's time) cannot time the mock.
    paper_2 = _secs([50])
    for mode, targets in (("full", {"s0": 50}), ("short", {"s0": 13})):
        out = mm.time_limit(mode, paper_2, targets, phase_duration_mins=120, has_excluded_sections=True)
        assert out == {"time_limit_mins": None, "section_time_mins": {}, "reasons": ["duration_missing"]}
    # MOCK-SIZE-1 (M6): a fixed test with no pattern time runs at 1 min per question.
    for n in (10, 25):
        out = mm.time_limit("topic", paper_2, {"s0": n}, phase_duration_mins=120, has_excluded_sections=True)
        assert out == {"time_limit_mins": n, "section_time_mins": {"s0": n}, "reasons": [],
                       "time_basis": "default_pace"}


def test_topic_time_is_the_sections_time_per_question_times_n():
    tpq = mm.time_per_question(SSC_SECS[2], SSC_SECS, phase_duration_mins=60, has_excluded_sections=False)
    assert mm.time_per_question_secs(tpq) == 36.0
    out = mm.time_limit("topic", SSC_SECS, {"s2": 10}, phase_duration_mins=60, has_excluded_sections=False)
    assert out["time_limit_mins"] == 6 and out["time_basis"] == "pattern"  # 0.6 min × 10
    assert mm.time_limit("topic", SSC_SECS, {"s2": 25}, phase_duration_mins=60,
                         has_excluded_sections=False)["time_limit_mins"] == 15


def test_topic_time_falls_back_to_the_phase_rate():
    secs = _secs([40, 60])  # 100 questions, 120-min phase → 1.2 min/question
    out = mm.time_limit("topic", secs, {"s0": 10}, phase_duration_mins=120, has_excluded_sections=False)
    assert out["time_limit_mins"] == 12


# ── start: modes through the real pipeline ──────────────────────────────────

def test_full_mock_expires_after_the_pattern_time_not_24h():
    sb = _sb()
    res = _start(sb)
    assert res["outcome"] == "ready" and res["question_count"] == 100
    assert res["time_limit_mins"] == 60
    assert 59 < _minutes_until(res["expires_at"]) <= 60
    snap = sb.db["mock_attempts"][0]["template_snapshot"]
    assert snap["mode"] == "full" and snap["time_limit_mins"] == 60
    assert snap["section_targets"] == {"s-reason": 25, "s-ga": 25, "s-quant": 25, "s-eng": 25}
    assert snap["topic_filter"] is None


def test_short_mock_selects_the_targets_and_times_them():
    sb = _sb()
    res = _start(sb, mode="short")
    assert res["outcome"] == "ready" and res["question_count"] == 25
    assert res["time_limit_mins"] == 17
    assert 16 < _minutes_until(res["expires_at"]) <= 17
    snap = sb.db["mock_attempts"][0]["template_snapshot"]
    assert [(s["section_label"], s["question_count"], s["time_limit_mins"]) for s in snap["sections"]] == [
        ("General Intelligence and Reasoning", 7, 5),
        ("General Awareness", 6, 4),
        ("Quantitative Aptitude", 6, 4),
        ("English Comprehension", 6, 4),
    ]
    assert snap["mode"] == "short" and snap["total_questions"] == 25
    # Same marks as the full mock.
    assert {s["marks_per_correct"] for s in snap["sections"]} == {2.0}
    assert {s["marks_per_wrong"] for s in snap["sections"]} == {0.5}


def test_short_mock_is_ready_on_a_pool_too_thin_for_the_full_mock():
    sb = _sb(per_subject=10)  # < 30 per section: full is thin_bank
    assert _start(sb)["outcome"] == "thin_bank"
    assert _start(sb, mode="short")["outcome"] == "ready"


def test_a_non_ready_mode_lists_target_and_usable_per_section():
    sb = _sb(per_subject=6)  # short needs 7 reasoning questions
    res = _start(sb, mode="short")
    assert res["outcome"] == "thin_bank"
    by_id = {s["section_id"]: s for s in res["sections"]}
    assert by_id["s-reason"] == {"section_id": "s-reason", "target": 7, "usable": 6,
                                 "reasons": ["pool_below_target"]}
    assert by_id["s-quant"]["reasons"] == []
    assert not sb.db["mock_attempts"]
    # The shortfall is the mode's (target 7), not the full mock's ≥30 floor.
    assert res["section_shortfall"] == [{
        "section_id": "s-reason", "section_label": "General Intelligence and Reasoning",
        "target": 7, "usable": 6, "selected_count": 6, "shortfall": 1,
        "reasons": ["pool_below_target"],
    }]
    assert res["readiness"]["mode"]["outcome"] == "thin_bank"
    assert res["readiness"]["mode"]["sections"] == res["sections"]


def test_a_started_short_mock_persists_the_verdict_it_started_on():
    sb = _sb(per_subject=10)  # full verdict: thin_bank; short: ready
    res = _start(sb, mode="short")
    assert res["outcome"] == "ready"
    (bp,) = sb.db["mock_generated_blueprints"]
    mode = bp["readiness_snapshot"]["mode"]
    assert mode["mode"] == "short" and mode["outcome"] == "ready"
    assert mode["time_limit_mins"] == 17 and mode["time_reasons"] == []
    assert [s["target"] for s in mode["sections"]] == [7, 6, 6, 6]
    assert all(s["reasons"] == [] for s in mode["sections"])


def test_topic_mock_draws_only_from_the_chosen_topics():
    # 12 quant questions on Percentages, the rest on other topics.
    sb = _sb(bank_over={"subj-quant": lambda i: {"microtopic_id": "t-pct"} if i % 35 < 12 else {}})
    res = _start(sb, mode="topic", section_id="s-quant", test_kind="topic_10", topic_id="t-pct")
    assert res["outcome"] == "ready" and res["question_count"] == 10
    assert res["time_limit_mins"] == 6
    rows = sb.db["mock_attempt_responses"]
    picked = {r["question_id"] for r in rows}
    bank = {q["id"]: q for q in sb.db["mock_question_bank"]}
    assert {bank[q]["microtopic_id"] for q in picked} == {"t-pct"}
    snap = sb.db["mock_attempts"][0]["template_snapshot"]
    assert snap["mode"] == "topic"
    assert snap["topic_filter"] == {"section_id": "s-quant", "topic_ids": ["t-pct"]}
    assert [s["section_label"] for s in snap["sections"]] == ["Quantitative Aptitude"]


def test_topic_test_larger_than_the_topic_pool_is_not_offered():
    sb = _sb(bank_over={"subj-quant": lambda i: {"microtopic_id": "t-pct"} if i % 35 < 9 else {}})
    res = _start(sb, mode="topic", section_id="s-quant", test_kind="topic_10", topic_id="t-pct")
    assert res["outcome"] == "thin_bank"
    assert res["sections"] == [{"section_id": "s-quant", "target": 10, "usable": 9,
                                "reasons": ["needs_10"]}]
    assert res["test"] == {"kind": "topic_10", "needs": 10, "available": 9}
    assert not sb.db["mock_attempts"]


def test_subject_test_on_a_whole_section():
    sb = _sb()
    res = _start(sb, mode="topic", section_id="s-eng", test_kind="subject_25")
    assert res["outcome"] == "ready" and res["question_count"] == 25
    assert res["time_limit_mins"] == 15


def test_pfrda_phase_2_full_mock_is_not_offered_duration_missing():
    sections = [
        _section("s-p1", "subj-eng", "Paper 1: English (Descriptive Test)", 0,
                 mode="descriptive", qc=3, marks=100, neg=None, dur=None),
        _section("s-p2", "subj-gen", "Paper 2 (General Stream)", 1,
                 qc=50, marks=100, neg="-0.5000", dur=None),
    ]
    sb = _sb(sections, phases=[(PHASE, CYCLE, 120)], per_subject=60)
    res = _start(sb)
    assert res["outcome"] == "blocked"
    assert res["time_reasons"] == ["duration_missing"]
    assert not sb.db["mock_attempts"]


# ── start validation (API) ──────────────────────────────────────────────────

def _post(sb, **body):
    return _client(sb).post(
        "/api/study/mocks/generated/start",
        json={"exam_id": EXAM, "exam_phase_id": PHASE, **body},
    )


def test_unknown_mode_is_422():
    assert _post(_sb(), mode="sprint").status_code == 422


def test_topic_ids_outside_the_sections_subjects_are_422():
    # t-idioms belongs to English, not Quantitative Aptitude.
    r = _post(_sb(), mode="topic", section_id="s-quant", test_kind="topic_10", topic_id="t-idioms")
    assert r.status_code == 422
    r = _post(_sb(), mode="topic", section_id="s-quant", test_kind="topic_10", topic_id="t-nope")
    assert r.status_code == 422


def test_a_descriptive_section_id_is_422():
    sections = SSC_TIER_I + [
        _section("s-essay", "subj-eng", "Essay (Descriptive)", 4, mode="descriptive", qc=1, neg=None),
    ]
    r = _post(_sb(sections), mode="topic", section_id="s-essay", test_kind="subject_25")
    assert r.status_code == 422


def test_a_topic_mode_start_that_is_not_one_of_the_two_fixed_tests_is_422():
    # The free-form length (10/20/30) and the multi-topic picker are gone. (An old
    # body with topic_ids maps onto the fixed tests: test_mock_size_1, X2.)
    assert _post(_sb(), mode="topic", section_id="s-quant", test_kind="topic_20").status_code == 422
    # A topic test needs its one topic; a subject test takes none.
    assert _post(_sb(), mode="topic", section_id="s-quant", test_kind="topic_10").status_code == 422
    r = _post(_sb(), mode="topic", section_id="s-quant", test_kind="subject_25", topic_id="t-pct")
    assert r.status_code == 422


def test_short_start_via_api_returns_mode_and_time():
    r = _post(_sb(), mode="short")
    assert r.status_code == 200
    body = r.json()
    assert body["mode"] == "short" and body["question_count"] == 25 and body["time_limit_mins"] == 17


def test_non_ready_via_api_is_409_with_the_section_list():
    r = _post(_sb(per_subject=6), mode="short")
    assert r.status_code == 409
    detail = r.json()["detail"]
    assert detail["outcome"] == "thin_bank"
    assert {s["section_id"] for s in detail["sections"]} == {"s-reason", "s-ga", "s-quant", "s-eng"}


# ── F. options ──────────────────────────────────────────────────────────────

def _options(sb):
    r = _client(sb).get("/api/study/mocks/generated/options", params={"exam_id": EXAM})
    assert r.status_code == 200
    return r.json()


def test_options_shape_for_a_ready_phase():
    out = _options(_sb())
    assert out["cycle_id"] == CYCLE
    (phase,) = out["phases"]
    assert phase["phase_id"] == PHASE and phase["phase_name"] == f"Phase {PHASE}"
    full, short = phase["modes"]["full"], phase["modes"]["short"]
    assert (full["ready"], full["question_count"], full["time_limit_mins"], full["reasons"]) == (True, 100, 60, [])
    assert (short["ready"], short["question_count"], short["time_limit_mins"], short["reasons"]) == (True, 25, 17, [])
    labels = [s["label"] for s in phase["topic_sections"]]
    assert labels == ["General Intelligence and Reasoning", "General Awareness",
                      "Quantitative Aptitude", "English Comprehension"]
    quant = phase["topic_sections"][2]
    assert quant == {
        "section_id": "s-quant", "label": "Quantitative Aptitude", "subject_ids": ["subj-quant"],
        "time_per_question_secs": 36.0,
        "subject_test": {
            "kind": "subject_25", "question_count": 25, "time_limit_mins": 15,
            "available": 35, "ready": True, "reasons": [], "recent_scores": [],
        },
        # Only topics that have questions are listed (the bank rows here carry
        # no microtopic, so neither Percentages nor Ratio has any).
        "topics": [],
        "ready": True, "reasons": [],
        # MOCK-SIZE-1-FIX1 (X2): the old keys, for a cached launcher.
        "usable": 35, "question_counts": [25], "time_limit_mins_by_count": {"25": 15},
    }


def test_options_explain_a_non_ready_mode():
    out = _options(_sb(per_subject=12))
    phase = out["phases"][0]
    assert phase["modes"]["full"]["ready"] is False
    assert "thin_mcq_pool" in phase["modes"]["full"]["reasons"]
    assert phase["modes"]["short"]["ready"] is True
    # 12 questions: the 25-question subject test is not offered, with the count.
    subject = phase["topic_sections"][0]["subject_test"]
    assert (subject["ready"], subject["reasons"], subject["available"]) == (False, ["needs_25"], 12)
    assert phase["topic_sections"][0]["ready"] is False


def test_options_pfrda_phase_2_full_and_short_are_duration_missing():
    sections = [
        _section("s-p1", "subj-eng", "Paper 1: English (Descriptive Test)", 0,
                 mode="descriptive", qc=3, marks=100, neg=None, dur=None),
        _section("s-p2", "subj-gen", "Paper 2 (General Stream)", 1,
                 qc=50, marks=100, neg="-0.5000", dur=None),
    ]
    phase = _options(_sb(sections, phases=[(PHASE, CYCLE, 120)], per_subject=60))["phases"][0]
    assert phase["modes"]["full"] == {
        "ready": False, "question_count": 50, "time_limit_mins": None,
        "reasons": ["duration_missing"], "sections": phase["modes"]["full"]["sections"],
    }
    assert phase["modes"]["short"]["reasons"] == ["duration_missing"]
    # MOCK-SIZE-1 (M6): the fixed tests run at 1 min per question instead.
    (paper_2,) = phase["topic_sections"]
    assert paper_2["ready"] is True and paper_2["reasons"] == []
    assert paper_2["subject_test"]["time_limit_mins"] == 25
    assert paper_2["time_per_question_secs"] == 60.0


def test_options_report_only_the_current_cycles_phases():
    old = [dict(s, id=f"old-{s['id']}", exam_phase_id="phase-old") for s in SSC_TIER_I]
    sb = _sb(SSC_TIER_I + old,
             phases=[(PHASE, CYCLE, 60), ("phase-old", "cycle-2024", 60)],
             cycles=[{"id": CYCLE, "exam_id": EXAM, "status": "active", "year": 2026},
                     {"id": "cycle-2024", "exam_id": EXAM, "status": "completed", "year": 2024}])
    assert [p["phase_id"] for p in _options(sb)["phases"]] == [PHASE]


def _two_phase_world(n_phases: int) -> CountingSB:
    sections, phases = [], []
    for p in range(n_phases):
        pid = f"phase-{p}"
        phases.append((pid, CYCLE, 60))
        sections += [dict(s, id=f"{pid}-{s['id']}", exam_phase_id=pid) for s in SSC_TIER_I]
    return _sb(sections, phases=phases)


def test_options_query_count_does_not_grow_with_phases_or_sections():
    one = _two_phase_world(1)
    three = _two_phase_world(3)
    svc.build_mode_options(one, exam_id=EXAM)
    svc.build_mode_options(three, exam_id=EXAM)
    assert one.reads == three.reads
    # Shared helpers re-read exam_phases / exam_phase_sections once each; every
    # other table is read once, except ``exams``: the options read, the authored
    # scope's slug read and SCOPE-UPSC-1's shared-pool slug read (constant).
    reads = dict(three.reads)
    assert reads.pop("exams") <= 3
    assert max(reads.values()) <= 2


# ── Retire ≠ Archive ─────────────────────────────────────────────────────────

def _retired(sb):
    sb.db["exams"] = [{"id": EXAM, "slug": "ssc-cgl", "name": "SSC CGL", "is_active": False}]
    return sb


def test_a_retired_exam_offers_no_mocks():
    out = _options(_retired(_sb()))
    assert out["phases"] == [] and out["retired"] is True


def test_a_retired_exam_cannot_start_a_mock():
    sb = _retired(_sb())
    with pytest.raises(mm.ModeRequestInvalid):
        _start(sb)
    assert _post(sb, mode="short").status_code == 422
    assert not sb.db["mock_attempts"]


def test_an_active_exam_row_still_starts():
    sb = _sb()
    sb.db["exams"] = [{"id": EXAM, "slug": "ssc-cgl", "name": "SSC CGL", "is_active": True}]
    assert _start(sb)["outcome"] == "ready"
