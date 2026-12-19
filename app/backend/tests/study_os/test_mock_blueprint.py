"""Tests for the exam-realistic generated-mock BLUEPRINT PAYLOAD service (A-PR1).

NON-MUTATING service: it emits a blueprint payload + the diagnostic readiness
verdict and returns. It writes NOTHING to mock_generated_blueprints and starts
NO attempt. These tests pin:

  * the thin_bank canary (SSC CGL Tier 1 shape: authored structure present, base
    MCQ pool ~0) → phase summary thin_bank + per-section shortfall,
  * blocked / no_sections (a phase with no authored sections) → envelope absent,
  * non-mutating for EVERY outcome (no blueprint row, no attempt),
  * readiness reflects AUTHORED sections only (no self-reported official
    completeness),
  * thresholds are caller-supplied (no defaults baked into the service body).

Uses the same in-memory SBStub as the diagnostics tests; no live DB.
"""
from __future__ import annotations

import pytest

from app.study_os.mock_blueprint import build_blueprint_payload
from tests.persona_questions._stub import SBStub

EXAM = "exam-cgl"
PHASE = "phase-tier1"

# Generic thin_bank canary: THREE authored sections, each with its own locked
# coverage row, used to exercise the service's per-section verdict math for an
# arbitrary N. It is a synthetic fixture, NOT the SSC seed shape (the SSC CGL
# Tier 1 demo seed now authors all four real sections — that four-section
# envelope is pinned by test_seeded_four_section_envelope_ga_thin_until_filled).
SECTIONS = [
    ("sec-quant", "subj-quant", "Quantitative Aptitude", 0),
    ("sec-reason", "subj-reason", "General Intelligence & Reasoning", 1),
    ("sec-eng", "subj-eng", "English Comprehension", 2),
]

# SSC CGL Tier 1 real shape after the GA section was authored in the demo seed:
# Quant / English / Reasoning carry a filled bank; General Awareness is authored
# for structural completeness but has no question bank of its own yet.
SEED_SECTIONS = [
    ("sec-quant", "subj-quant", "Quantitative Aptitude", 0),
    ("sec-eng", "subj-eng", "English Comprehension", 1),
    ("sec-reason", "subj-reason", "General Intelligence & Reasoning", 2),
    ("sec-ga", "subj-ga", "General Awareness", 3),
]


def _sb(**tables) -> SBStub:
    sb = SBStub()
    for name, rows in tables.items():
        sb.db[name] = list(rows)
    return sb


def _mcq(idx: int, subject_id: str, **over) -> dict:
    row = {
        "id": f"q-{idx}",
        "exam_id": EXAM,
        "subject_id": subject_id,
        "topic_id": "topic-1",
        "difficulty": "medium",
        "question_type": "mcq",
        "reviewer_status": "published",
        "is_current": False,
        "is_current_based": False,
        "valid_until": None,
        "source_type": "authored",
        "source_kind": "authored",
    }
    row.update(over)
    return row


def _cgl_sb(*, bank=None) -> SBStub:
    """SSC CGL Tier 1: 3 authored complete sections + per-section locked coverage.

    ``bank`` lets a test stock the mock_question_bank; default is empty (the
    live canary state: structure present, base MCQ pool ~0).
    """
    return _sb(
        exam_phases=[
            {"id": PHASE, "exam_id": EXAM, "phase_name": "Tier 1",
             "phase_slug": "tier-1", "phase_order": 1, "duration_mins": 60},
        ],
        exam_phase_sections=[
            {
                "id": sid, "exam_phase_id": PHASE, "subject_id": subj,
                "section_label": label, "question_count": 25, "marks": 50,
                "duration_mins": None, "negative_marking": "-0.50",
                "difficulty_level": "medium", "weightage_percent": 25.0,
                "sort_order": order,
            }
            for sid, subj, label, order in SECTIONS
        ],
        mock_question_bank=list(bank or []),
        exam_topic_coverage=[
            {"id": f"cov-{sid}", "exam_id": EXAM, "exam_phase_id": PHASE,
             "section_id": sid, "reviewer_status": "locked"}
            for sid, _subj, _label, _order in SECTIONS
        ],
    )


_CANARY_THRESHOLDS = dict(
    selectable_statuses=["published"],
    verified_status="verified",
    min_per_section=30,
    min_locked_coverage=1,
)


# ── thin_bank canary (the expected LIVE outcome today) ────────────────────────

def test_canary_thin_bank_with_per_section_shortfall():
    payload = build_blueprint_payload(
        _cgl_sb(),
        exam_id=EXAM,
        exam_phase_id=PHASE,
        user_id="user-1",
        **_CANARY_THRESHOLDS,
    )
    assert payload["outcome"] == "thin_bank"

    summary = payload["readiness_snapshot"]["summary"]
    # Every authored section is thin (base MCQ pool ~0), none ready/blocked.
    assert summary == {"ready": 0, "thin_bank": 3, "blocked": 0, "structural_only": 0}

    # Verdict is the diagnostic's vocabulary, surfaced verbatim.
    verdict_sections = payload["readiness_snapshot"]["verdict"]["sections"]
    assert {s["verdict"] for s in verdict_sections} == {"thin_bank"}
    assert all(s["reasons"] == ["thin_mcq_pool"] for s in verdict_sections)

    # Per-section shortfall present for every thin section.
    shortfall = payload["section_shortfall"]
    assert len(shortfall) == 3
    assert all(s["shortfall"] == 30 for s in shortfall)  # 30 - 0
    assert {s["section_id"] for s in shortfall} == {sid for sid, *_ in SECTIONS}

    # Envelope present (structure authored) and carries the full realism shape.
    assert payload["structural_envelope"] is not None
    env_sec = payload["section_snapshot"][0]
    assert env_sec["negative_marking"] == "-0.50"
    assert env_sec["weightage_percent"] == 25.0
    assert env_sec["duration_source"] == "phase"  # common-timer phase
    assert env_sec["structure_complete"] is True


def test_canary_flips_to_ready_when_pool_filled_no_code_change():
    # DESIGN INTENT: same code, more data → ready. Stock each subject above
    # min_per_section (30).
    bank = []
    n = 0
    for _sid, subj, _label, _order in SECTIONS:
        for _ in range(35):
            bank.append(_mcq(n, subj))
            n += 1
    payload = build_blueprint_payload(
        _cgl_sb(bank=bank),
        exam_id=EXAM,
        exam_phase_id=PHASE,
        user_id="user-1",
        **_CANARY_THRESHOLDS,
    )
    assert payload["outcome"] == "ready"
    assert payload["readiness_snapshot"]["summary"] == {
        "ready": 3, "thin_bank": 0, "blocked": 0, "structural_only": 0,
    }
    assert payload["section_shortfall"] == []  # no shortfall when ready
    assert payload["structural_envelope"] is not None


# ── SSC CGL Tier 1 four-section envelope (matches the demo seed) ───────────────

# Subject taxonomy for the seed shape: GA carries the general_awareness group
# (→ GA SubjectRuntimePolicy family → content-exempt in readiness); the others
# are ordinary content-gated subjects.
SEED_SUBJECTS = [
    {"id": "subj-quant", "slug": "quantitative-aptitude", "subject_group": "numerical"},
    {"id": "subj-eng", "slug": "english-language", "subject_group": "verbal"},
    {"id": "subj-reason", "slug": "general-intelligence-reasoning", "subject_group": "reasoning"},
    {"id": "subj-ga", "slug": "general-awareness", "subject_group": "general_awareness"},
]


def _cgl_four_section_sb(*, bank):
    """SSC CGL Tier 1 as the demo seed now authors it: FOUR sections + phase-level
    locked coverage + subject taxonomy.

    The seed's ``exam_topic_coverage`` rows are phase-scoped (``section_id`` NULL),
    so locked coverage applies to every section. General Awareness resolves to the
    bundle-driven ``general_awareness`` family, so it is content-EXEMPT: it is
    reported ``structural_only`` (never blocked/thin) even though it has no
    durable question bank of its own.
    """
    return _sb(
        exam_phases=[
            {"id": PHASE, "exam_id": EXAM, "phase_name": "Tier 1",
             "phase_slug": "tier-1", "phase_order": 1, "duration_mins": 60},
        ],
        exam_phase_sections=[
            {
                "id": sid, "exam_phase_id": PHASE, "subject_id": subj,
                "section_label": label, "question_count": 25, "marks": 50,
                "duration_mins": None, "negative_marking": "-0.50",
                "difficulty_level": "medium", "weightage_percent": 25.0,
                "sort_order": order,
            }
            for sid, subj, label, order in SEED_SECTIONS
        ],
        subjects=SEED_SUBJECTS,
        mock_question_bank=list(bank),
        # Phase-level (section_id NULL) locked coverage — mirrors the seed.
        exam_topic_coverage=[
            {"id": "cov-phase", "exam_id": EXAM, "exam_phase_id": PHASE,
             "section_id": None, "reviewer_status": "locked"},
        ],
    )


def test_seeded_four_section_envelope_ga_structural_only():
    # Stock the three non-GA subjects above min_per_section (30); GA gets none.
    bank, n = [], 0
    for _sid, subj, _label, _order in SEED_SECTIONS[:3]:
        for _ in range(35):
            bank.append(_mcq(n, subj))
            n += 1
    payload = build_blueprint_payload(
        _cgl_four_section_sb(bank=bank),
        exam_id=EXAM,
        exam_phase_id=PHASE,
        user_id="user-1",
        **_CANARY_THRESHOLDS,
    )
    # All FOUR authored SSC sections are reported — no fabricated completeness,
    # and the four-section envelope is present (proves the missing GA section is
    # now authored).
    assert payload["authored_structure_scope"] is True
    assert payload["template_snapshot"]["authored_section_count"] == 4
    assert len(payload["section_snapshot"]) == 4
    labels = {s["section_label"] for s in payload["section_snapshot"]}
    assert "General Awareness" in labels

    # GA is content-EXEMPT: the three content-backed sections are ready, GA is
    # structural_only (bundle-sourced) — NOT blocked, NOT thin. The phase is
    # therefore ready; authoring the GA section did not regress the phase.
    assert payload["readiness_snapshot"]["summary"] == {
        "ready": 3, "thin_bank": 0, "blocked": 0, "structural_only": 1,
    }
    assert payload["outcome"] == "ready"
    ga_verdict = next(
        s for s in payload["readiness_snapshot"]["verdict"]["sections"]
        if s["section_label"] == "General Awareness"
    )
    assert ga_verdict["verdict"] == "structural_only"
    assert ga_verdict["reasons"] == ["content_bundle_sourced"]
    # Exempt from both durable gates — never blocked, never thin.
    all_sections = payload["readiness_snapshot"]["verdict"]["sections"]
    assert all("no_locked_coverage" not in s["reasons"] for s in all_sections)
    assert all("thin_mcq_pool" not in (s["reasons"]) for s in all_sections)
    assert all(s["verdict"] != "blocked" for s in all_sections)
    # GA is content-exempt, so it is NOT listed as a thin-bank shortfall.
    assert all(s["section_id"] != "sec-ga" for s in payload["section_shortfall"])


def test_seeded_four_section_ga_still_blocks_on_missing_structure():
    # A GA section that is structurally incomplete (no question_count/marks) is
    # still blocked — the exemption covers CONTENT, never structure.
    sb = _cgl_four_section_sb(bank=[])
    for row in sb.db["exam_phase_sections"]:
        if row["id"] == "sec-ga":
            row["question_count"] = None
            row["marks"] = None
    payload = build_blueprint_payload(
        sb, exam_id=EXAM, exam_phase_id=PHASE, user_id="user-1",
        **_CANARY_THRESHOLDS,
    )
    ga_verdict = next(
        s for s in payload["readiness_snapshot"]["verdict"]["sections"]
        if s["section_label"] == "General Awareness"
    )
    assert ga_verdict["verdict"] == "blocked"
    assert "missing_structure" in ga_verdict["reasons"]


# ── blocked / no_sections ─────────────────────────────────────────────────────

def test_blocked_no_sections_envelope_absent():
    sb = _sb(
        exam_phases=[{"id": PHASE, "exam_id": EXAM, "phase_name": "Tier 1",
                      "phase_slug": "tier-1", "phase_order": 1}],
        exam_phase_sections=[],   # phase exists, no authored sections
        mock_question_bank=[],
        exam_topic_coverage=[],
    )
    payload = build_blueprint_payload(
        sb,
        exam_id=EXAM,
        exam_phase_id=PHASE,
        user_id="user-1",
        **_CANARY_THRESHOLDS,
    )
    assert payload["outcome"] == "blocked"
    verdict_sec = payload["readiness_snapshot"]["verdict"]["sections"][0]
    assert verdict_sec["verdict"] == "blocked"
    assert verdict_sec["reasons"] == ["no_sections"]
    # Envelope absent for blocked/no_sections.
    assert payload["structural_envelope"] is None
    assert payload["section_snapshot"] == []
    assert payload["template_snapshot"]["envelope_present"] is False
    assert payload["section_shortfall"] == []


# ── non-mutating for EVERY outcome ────────────────────────────────────────────

@pytest.mark.parametrize(
    "make_sb",
    [
        lambda: _cgl_sb(),                                   # thin_bank
        lambda: _sb(exam_phases=[{"id": PHASE, "exam_id": EXAM}],
                    exam_phase_sections=[], mock_question_bank=[],
                    exam_topic_coverage=[]),                 # blocked
    ],
)
def test_non_mutating_writes_no_blueprint_and_starts_no_attempt(make_sb):
    sb = make_sb()
    payload = build_blueprint_payload(
        sb,
        exam_id=EXAM,
        exam_phase_id=PHASE,
        user_id="user-1",
        **_CANARY_THRESHOLDS,
    )
    assert payload["persisted"] is False
    # No blueprint row, no attempt — for any outcome.
    assert sb.db.get("mock_generated_blueprints", []) == []
    assert sb.db.get("mock_attempts", []) == []
    # user_id is carried but written nowhere.
    assert payload["user_id"] == "user-1"


# ── readiness reflects AUTHORED sections only ─────────────────────────────────

def test_readiness_is_over_authored_sections_only():
    payload = build_blueprint_payload(
        _cgl_sb(),
        exam_id=EXAM,
        exam_phase_id=PHASE,
        user_id="user-1",
        **_CANARY_THRESHOLDS,
    )
    # This synthetic fixture authors 3 sections, so the service reports 3 — it
    # counts AUTHORED rows and never self-reports official N-section
    # completeness. (The seeded SSC four-section shape is pinned separately by
    # test_seeded_four_section_envelope_ga_thin_until_filled.)
    assert payload["authored_structure_scope"] is True
    assert payload["template_snapshot"]["authored_section_count"] == 3
    assert len(payload["section_snapshot"]) == 3
    assert "official" in payload["scope_note"].lower()
    # No field self-reports completeness.
    assert "officially_complete" not in payload
    assert "official_completeness" not in payload


# ── thresholds are caller-supplied (no baked-in defaults) ─────────────────────

def test_thresholds_are_required_no_defaults():
    sb = _cgl_sb()
    with pytest.raises(TypeError):
        build_blueprint_payload(
            sb, exam_id=EXAM, exam_phase_id=PHASE, user_id="user-1"
        )  # missing thresholds → no defaults to fall back on


def test_threshold_values_drive_outcome_not_service_body():
    # 5 questions per subject; lenient threshold → ready, strict → thin_bank.
    bank, n = [], 0
    for _sid, subj, _label, _order in SECTIONS:
        for _ in range(5):
            bank.append(_mcq(n, subj))
            n += 1

    lenient = build_blueprint_payload(
        _cgl_sb(bank=bank), exam_id=EXAM, exam_phase_id=PHASE, user_id="u",
        selectable_statuses=["published"], verified_status="verified",
        min_per_section=3, min_locked_coverage=1,
    )
    strict = build_blueprint_payload(
        _cgl_sb(bank=bank), exam_id=EXAM, exam_phase_id=PHASE, user_id="u",
        selectable_statuses=["published"], verified_status="verified",
        min_per_section=10, min_locked_coverage=1,
    )
    assert lenient["outcome"] == "ready"
    assert strict["outcome"] == "thin_bank"


def test_rejects_an_unknown_source():
    with pytest.raises(ValueError):
        build_blueprint_payload(
            _cgl_sb(), exam_id=EXAM, exam_phase_id=PHASE, user_id="u",
            source="bogus", **_CANARY_THRESHOLDS,
        )


def test_accepts_personalized_source_for_the_adaptive_mock():
    # ADAPT-1: 'personalized' is the adaptive mock's source (DB CHECK allows it).
    payload = build_blueprint_payload(
        _cgl_sb(), exam_id=EXAM, exam_phase_id=PHASE, user_id="u",
        source="personalized", **_CANARY_THRESHOLDS,
    )
    assert payload["source"] == "personalized"


# ── hard-validation of readiness inputs (a skipped verdict must not pass as a
#    real 'blocked/no_sections' outcome) ──────────────────────────────────────

@pytest.mark.parametrize(
    "override",
    [
        {"selectable_statuses": []},        # falsy → diagnostic would SKIP verdict
        {"selectable_statuses": None},      # falsy → diagnostic would SKIP verdict
        {"min_per_section": None},          # None → diagnostic would SKIP verdict
        {"min_locked_coverage": None},      # None → diagnostic would SKIP verdict
        {"verified_status": None},          # validated for caller consistency
        {"verified_status": ""},            # validated for caller consistency
    ],
)
def test_readiness_inputs_are_hard_validated(override):
    kwargs = dict(_CANARY_THRESHOLDS)
    kwargs.update(override)
    with pytest.raises(ValueError):
        build_blueprint_payload(
            _cgl_sb(), exam_id=EXAM, exam_phase_id=PHASE, user_id="u", **kwargs
        )


def test_valid_call_still_returns_outcome_after_validation_guard():
    # Regression: the guard must not break the happy path — canary stays thin_bank.
    payload = build_blueprint_payload(
        _cgl_sb(), exam_id=EXAM, exam_phase_id=PHASE, user_id="u",
        **_CANARY_THRESHOLDS,
    )
    assert payload["outcome"] == "thin_bank"
