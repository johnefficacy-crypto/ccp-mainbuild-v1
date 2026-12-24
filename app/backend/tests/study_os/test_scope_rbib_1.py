"""SCOPE-RBIB-1 — RBI Grade B Phase I GA draws the Banking + Financial Awareness pool.

G1: rbi-grade-b holds topic key "bank" and, once its GA section maps the two
subjects, draws them under the officer tier rule. G2: no Computer Knowledge.
G3: no other exam's pool changes.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.exam_intelligence import authored_scope as scope
from app.exam_intelligence import diagnostics as diag
from app.study_os import mock_blueprint_selection as mbs
from tests.persona_questions._stub import SBStub

RBI, IBPS_PO, SBI_CLERK = "rbi-grade-b", "ibps-po", "national-sbi-clerk-junior-associate"
SEBI, NABARD, UPSC, IFSCA = "sebi-grade-a", "national-nabard-grade-a", "upsc-cse", "ifsca-grade-a"
S_GA, S_QA, S_ENG, S_BANK, S_FA, S_CK, S_FIN = "s-ga", "s-qa", "s-eng", "s-bank", "s-fa", "s-ck", "s-fin"
SUBJECTS = [
    {"id": S_GA, "slug": "general-awareness"}, {"id": S_QA, "slug": "quantitative-aptitude"},
    {"id": S_ENG, "slug": "english-language"}, {"id": S_BANK, "slug": "banking"},
    {"id": S_FA, "slug": "financial-awareness"}, {"id": S_CK, "slug": "computer-knowledge"},
    {"id": S_FIN, "slug": "finance"},
]
TOPICS = [
    {"id": "t-bank", "subject_id": S_BANK, "metadata": {"exams": ["ifsca", "bank"]}},
    {"id": "t-fa", "subject_id": S_FA, "metadata": {"exams": ["ifsca", "bank"]}},
    {"id": "t-ck", "subject_id": S_CK, "metadata": {}},
    {"id": "t-qa", "subject_id": S_QA, "metadata": {}},
]
SECTIONS = {
    RBI: [(S_GA, [S_BANK, S_FA]), (S_QA, []), (S_ENG, []), (S_FIN, [])],
    IBPS_PO: [(S_GA, [S_BANK, S_FA]), (S_QA, [])],
    SBI_CLERK: [(S_GA, [S_BANK, S_FA]), (S_QA, [S_CK])],
    SEBI: [(S_GA, []), (S_QA, [])],
    NABARD: [(S_GA, []), (S_CK, []), (S_QA, [])],
    UPSC: [(S_GA, [])],
    IFSCA: [(S_GA, []), (S_QA, [])],
}
#: The authored bank: id -> (subject, topic, tier).
BANK = {
    "bank-o": (S_BANK, "t-bank", "officer"), "bank-f": (S_BANK, "t-bank", "foundation"),
    "fin-o": (S_FA, "t-fa", "officer"), "fin-f": (S_FA, "t-fa", "foundation"),
    "ck-o": (S_CK, "t-ck", "officer"), "ck-f": (S_CK, "t-ck", "foundation"),
    "qa-o": (S_QA, "t-qa", "officer"),
}
BANKING_FA = {"bank-o", "bank-f", "fin-o", "fin-f"}


def _db(sections=SECTIONS) -> SBStub:
    exams, phases, secs, mapping = [], [], [], []
    for slug, entries in sections.items():
        exams.append({"id": f"ex:{slug}", "slug": slug})
        phases.append({"id": f"ph:{slug}", "exam_id": f"ex:{slug}"})
        for i, (primary, extra) in enumerate(entries):
            sid = f"sec:{slug}:{i}"
            secs.append({"id": sid, "exam_phase_id": f"ph:{slug}", "subject_id": primary})
            mapping += [{"section_id": sid, "subject_id": x, "is_primary": x == primary}
                        for x in (primary, *extra)]
    bank = [{"id": qid, "exam_id": None, "subject_id": subject, "topic_id": topic, "microtopic_id": None,
             "difficulty": "medium", "question_type": "mcq", "reviewer_status": "published",
             "is_current": False, "is_current_based": False, "valid_until": None, "source_type": None,
             "source_kind": "authored", "pyq_question_id": None, "metadata": {"exam_tier": tier}}
            for qid, (subject, topic, tier) in BANK.items()]
    return SBStub({"exams": exams, "exam_phases": phases, "exam_phase_sections": secs,
                   "exam_phase_section_subjects": mapping, "subjects": SUBJECTS, "topics": TOPICS,
                   "mock_question_bank": bank, "pyq_mock_question_projections": []})


def _pool(sb, slug):
    return mbs._exam_base_pool(sb, exam_id=f"ex:{slug}", selectable_statuses=["published"],
                               now_iso="2026-12-24T00:00:00+00:00")


def _by_section(slug, sections=SECTIONS) -> list[set[str]]:
    """What each section may draw, with the selector's own pool and section gate."""
    sb = _db(sections)
    pool = _pool(sb, slug)
    rows = [{"section_id": f"sec:{slug}:{i}", "subject_id": p} for i, (p, _) in enumerate(sections[slug])]
    mapped = diag.section_subject_ids(sb, rows)
    return [{r["id"] for r in pool if r["subject_id"] in set(mapped[s["section_id"]])} for s in rows]


def test_rbi_grade_b_ga_draws_bank_and_fin_and_no_other_section_does():
    ga, qa, eng, fin = _by_section(RBI)
    assert ga == BANKING_FA
    assert (qa, eng, fin) == ({"qa-o"}, set(), set())


def test_rbi_grade_b_ga_uses_the_officer_tier_rule_like_ibps_po():
    assert scope.exam_tier_for_slug(RBI) == "officer"
    sb = _db()
    split = {slug: {r["id"]: mbs.is_other_tier_row(r) for r in _pool(sb, slug) if r["id"] in BANKING_FA}
             for slug in (RBI, IBPS_PO)}
    assert split[RBI] == split[IBPS_PO] == {"bank-o": False, "fin-o": False, "bank-f": True, "fin-f": True}


@pytest.mark.parametrize("practice", [False, True])
def test_no_computer_knowledge_reaches_rbi_grade_b(practice):
    sb = _db()
    sc = scope.resolve_exam_scope(sb, f"ex:{RBI}", include_configured_subjects=practice)
    assert not scope.topic_is_eligible(TOPICS[2], sc)
    assert not {"ck-o", "ck-f"} & {r["id"] for r in _pool(sb, RBI)}


def test_the_key_alone_adds_nothing_until_the_section_maps_the_subjects():
    before = {**SECTIONS, RBI: [(S_GA, []), (S_QA, []), (S_ENG, []), (S_FIN, [])]}
    assert _by_section(RBI, before) == [set(), {"qa-o"}, set(), set()]


@pytest.mark.parametrize("slug", [IBPS_PO, SBI_CLERK, SEBI, NABARD, UPSC, IFSCA])
def test_every_other_exams_pool_is_the_same_with_and_without_the_rbi_key(slug, monkeypatch):
    now = _by_section(slug)
    monkeypatch.delitem(scope.EXAM_TOPIC_KEYS, RBI)
    assert _by_section(slug) == now


def test_other_exams_draw_what_they_drew():
    assert _by_section(IBPS_PO) == [BANKING_FA, {"qa-o"}]
    assert _by_section(SBI_CLERK)[0] == {"bank-f", "fin-f"}          # foundation: no officer rows
    assert _by_section(SEBI) == [set(), {"qa-o"}]
    assert _by_section(NABARD)[0] == set()


def test_the_plan_file_adds_exactly_the_two_subjects():
    path = Path(__file__).resolve().parents[4] / "workbench/phases/rbib_ga_sections.json"
    (sec,) = json.loads(path.read_text(encoding="utf-8"))["sections"]
    assert (sec["exam_slug"], sec["primary_subject_slug"]) == (RBI, "general-awareness")
    assert sec["add_subject_slugs"] == ["banking", "financial-awareness"]
