"""SCOPE-BANK-1 — banking exams draw Banking, Financial Awareness and CK topics.

K1: computer-knowledge is body-agnostic, so an exam draws CK topics only when one
of its sections maps the subject (primary or secondary). K2: the 7 banking slugs
hold topic key "bank". K3 (operator, scripts/scope_bank_1.py) appends "bank" to
the Banking / Financial Awareness topics that carry "ifsca". K5: IFSCA, SEBI,
PFRDA and NABARD resolve exactly as before (RBI Grade B joined in SCOPE-RBIB-1).
"""
from __future__ import annotations

import pytest

from app.exam_intelligence import authored_scope as scope
from tests.persona_questions._stub import SBStub

BANKING_SLUGS = (
    "ibps-po", "national-ibps-clerk", "national-ibps-rrb-office-assistant",
    "national-ibps-rrb-officer-scale-i-ii-iii", "national-rbi-assistant",
    "national-sbi-clerk-junior-associate", "sbi-po",
)
S_QA, S_GK, S_BANK, S_FA, S_CK, S_COST = "s-qa", "s-gk", "s-bank", "s-fa", "s-ck", "s-cost"
SUBJECTS = [
    {"id": S_QA, "slug": "quantitative-aptitude"}, {"id": S_GK, "slug": "general-knowledge"},
    {"id": S_BANK, "slug": "banking"}, {"id": S_FA, "slug": "financial-awareness"},
    {"id": S_CK, "slug": "computer-knowledge"}, {"id": S_COST, "slug": "costing"},
]
# Topics as they stand AFTER OPS-SCOPE-BANK-1 (K3): "bank" appended next to "ifsca".
T_BANK = {"id": "t-bank", "subject_id": S_BANK, "metadata": {"exams": ["ifsca", "bank"]}}
T_FA = {"id": "t-fa", "subject_id": S_FA, "metadata": {"exams": ["ifsca", "bank"]}}
T_BANK_OLD = {"id": "t-bank-old", "subject_id": S_BANK, "metadata": {"exams": ["ifsca"]}}   # before K3
T_CK = {"id": "t-ck", "subject_id": S_CK, "metadata": {}}
T_COST = {"id": "t-cost", "subject_id": S_COST, "metadata": {"exams": ["sebi", "pfrda", "ifsca"]}}
T_QA = {"id": "t-qa", "subject_id": S_QA, "metadata": {}}
TOPICS = [T_BANK, T_FA, T_BANK_OLD, T_CK, T_COST, T_QA]

# exam slug -> sections (primary subject, secondary subjects)
SECTIONS = {
    "national-sbi-clerk-junior-associate": [(S_GK, [S_BANK, S_FA]), (S_QA, []), (S_QA, [S_CK])],
    "national-ibps-rrb-office-assistant": [(S_CK, []), (S_GK, [S_BANK, S_FA]), (S_QA, [])],
    "ibps-po": [(S_GK, [S_BANK, S_FA]), (S_QA, [])],                 # no CK section
    "ifsca-grade-a": [],
    "sebi-grade-a": [],
    "pfrda-grade-a": [],
    "rbi-grade-b": [(S_GK, [S_BANK, S_FA])],
    "national-nabard-grade-a": [(S_CK, []), (S_QA, [])],
    "national-ssc-combined-graduate-level-cgl": [(S_QA, []), (S_GK, [])],   # Tier I: no CK
    "upsc-cse": [(S_GK, [])],
}


def _db() -> SBStub:
    exams, phases, sections, mapping = [], [], [], []
    for slug, secs in SECTIONS.items():
        exams.append({"id": f"ex:{slug}", "slug": slug})
        phases.append({"id": f"ph:{slug}", "exam_id": f"ex:{slug}"})
        for i, (primary, extra) in enumerate(secs):
            sid = f"sec:{slug}:{i}"
            sections.append({"id": sid, "exam_phase_id": f"ph:{slug}", "subject_id": primary})
            mapping += [{"section_id": sid, "subject_id": primary, "is_primary": True}]
            mapping += [{"section_id": sid, "subject_id": x, "is_primary": False} for x in extra]
    return SBStub({"exams": exams, "exam_phases": phases, "exam_phase_sections": sections,
                   "exam_phase_section_subjects": mapping, "subjects": SUBJECTS, "topics": TOPICS})


def _eligible(slug: str, *, practice: bool = False) -> set[str]:
    sb = _db()
    sc = scope.resolve_exam_scope(sb, f"ex:{slug}", include_configured_subjects=practice)
    return {t["id"] for t in TOPICS if scope.topic_is_eligible(t, sc)}


@pytest.mark.parametrize("slug", BANKING_SLUGS)
def test_every_banking_slug_holds_the_bank_key(slug):
    assert scope.topic_key_for_exam_slug(slug) == "bank"
    assert scope.exam_tier_for_slug(slug) in scope.EXAM_TIER_VALUES


def test_computer_knowledge_is_body_agnostic_and_not_configured_for_practice():
    assert "computer-knowledge" in scope.BODY_AGNOSTIC_SUBJECTS
    assert all("computer-knowledge" not in v for v in scope.EXAM_AGNOSTIC_SUBJECTS.values())


def test_banking_exam_draws_banking_fa_and_ck_topics():
    assert _eligible("national-sbi-clerk-junior-associate") == {"t-bank", "t-fa", "t-ck", "t-qa"}
    assert _eligible("national-ibps-rrb-office-assistant") == {"t-bank", "t-fa", "t-ck", "t-qa"}


def test_banking_exam_without_a_ck_section_draws_no_ck():
    assert _eligible("ibps-po") == {"t-bank", "t-fa", "t-qa"}
    assert "t-ck" not in _eligible("ibps-po", practice=True)


def test_topic_without_bank_key_still_hidden_from_banking_exams():
    assert "t-bank-old" not in _eligible("sbi-po")
    assert "t-cost" not in _eligible("sbi-po")


@pytest.mark.parametrize("slug,key,want", [
    ("ifsca-grade-a", "ifsca", {"t-bank", "t-fa", "t-bank-old", "t-cost"}),
    ("sebi-grade-a", "sebi", {"t-cost"}),
    ("pfrda-grade-a", "pfrda", {"t-cost"}),
])
def test_regulators_unchanged(slug, key, want):
    assert scope.topic_key_for_exam_slug(slug) == key
    assert _eligible(slug) == want


def test_rbi_grade_b_draws_banking_and_fa_but_no_ck():
    """SCOPE-RBIB-1 gave RBI Grade B the key; its own tests are in test_scope_rbib_1.py."""
    assert scope.topic_key_for_exam_slug("rbi-grade-b") == "bank"
    assert _eligible("rbi-grade-b") == {"t-bank", "t-fa"}


def test_nabard_keyed_topics_unchanged_but_its_ck_section_now_draws_ck():
    """NABARD keeps no key, so no Banking / FA / regulator topic. Its Phase I CK
    section does draw authored CK under K1 (live: no authored CK row exists yet;
    NABARD's 100 CK PYQs are exam-scoped and untouched)."""
    assert scope.topic_key_for_exam_slug("national-nabard-grade-a") is None
    assert _eligible("national-nabard-grade-a") == {"t-ck", "t-qa"}


@pytest.mark.parametrize("slug", ["national-ssc-combined-graduate-level-cgl", "upsc-cse"])
def test_non_banking_exams_gain_no_banking_fa_or_uncovered_ck(slug):
    for practice in (False, True):
        assert not _eligible(slug, practice=practice) & {"t-bank", "t-fa", "t-bank-old", "t-ck"}
