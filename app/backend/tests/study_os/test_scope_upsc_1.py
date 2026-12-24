"""SCOPE-UPSC-1 — IFoS and CAPF AC draw UPSC CSE questions; new subjects reach their exams.

U1: the generated-mock base pool of national-upsc-indian-forest-service and
national-upsc-capf-assistant-commandant also reads upsc-cse's own rows (its PYQ
projections) on upsc-cse-prelims-gs and upsc-csat, same filters, same tier rule.
U2: the seven CAT-WAVES-1 subjects are body-agnostic; an exam draws them only
through a section that maps them. U3: no other exam changes; UPSC CSE unchanged.
"""
from __future__ import annotations

import pytest

from app.exam_intelligence import authored_scope as scope
from app.exam_intelligence import diagnostics as diag
from app.study_os import mock_blueprint_selection as mbs
from tests.persona_questions._stub import SBStub

UPSC, IFOS, CAPF = "upsc-cse", "national-upsc-indian-forest-service", "national-upsc-capf-assistant-commandant"
CGL, IBPS_PO = "national-ssc-combined-graduate-level-cgl", "ibps-po"
NET, NDA, CTET = "national-ugc-net", "national-upsc-national-defence-academy-naval-academy-nda-na", "national-ctet"
NOW = "2026-12-24T00:00:00+00:00"
STATUSES = ["published"]

S_GS, S_CSAT, S_MAINS, S_QA = "s-gs", "s-csat", "s-mains", "s-qa"
S_TRA, S_MATH = "s-tra", "s-math"
NEW_SUBJECTS = {
    "teaching-research-aptitude": S_TRA, "mathematics-senior-secondary": S_MATH,
    "child-development-pedagogy": "s-cdp", "environmental-studies": "s-evs",
    "civil-engineering": "s-ce", "electrical-engineering": "s-ee", "mechanical-engineering": "s-me",
}
SUBJECTS = [
    {"id": S_GS, "slug": "upsc-cse-prelims-gs"}, {"id": S_CSAT, "slug": "upsc-csat"},
    {"id": S_MAINS, "slug": "upsc-cse-mains-gs1"}, {"id": S_QA, "slug": "quantitative-aptitude"},
] + [{"id": sid, "slug": slug} for slug, sid in NEW_SUBJECTS.items()]

# exam slug -> sections (primary subject, secondary subjects), as live 2026-12-24.
SECTIONS = {
    UPSC: [(S_GS, []), (S_CSAT, [S_QA]), (S_MAINS, [])],
    IFOS: [(S_GS, []), (S_CSAT, [S_QA])],
    CAPF: [(S_GS, [S_CSAT])],
    CGL: [(S_QA, [])],
    IBPS_PO: [(S_QA, [])],
    NET: [(S_TRA, [])],
    NDA: [(S_MATH, [])],
    CTET: [],                       # no section maps a new subject yet
}


def _bank(i, exam, subject, *, topic="t-upsc", pyq=True, status="published", **kw):
    return {"id": f"q{i}", "exam_id": exam, "subject_id": subject, "topic_id": topic,
            "microtopic_id": None, "difficulty": "medium", "question_type": "mcq",
            "reviewer_status": status, "is_current": False, "is_current_based": False,
            "valid_until": None, "source_type": None,
            "source_kind": "pyq" if pyq else "authored",
            "pyq_question_id": f"p{i}" if pyq else None, "metadata": {}, **kw}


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
    u = f"ex:{UPSC}"
    bank = [_bank(i, u, S_GS) for i in range(6)]                      # GS PYQ projections
    bank += [_bank(10 + i, u, S_CSAT) for i in range(3)]              # CSAT PYQ projections
    bank += [_bank(20, u, S_MAINS)]                                   # Mains: not shared
    bank += [_bank(21, u, S_GS, status="draft")]                      # not selectable
    bank += [_bank(22, u, S_GS, source_type="e2e_fixture")]           # fixture: never drawn
    bank += [_bank(23, u, S_GS, pyq=False, source_kind="authored")]   # exam-scoped authored
    bank += [_bank(30, f"ex:{IFOS}", S_GS)]                           # IFoS's own row
    bank += [_bank(40, f"ex:{CGL}", S_QA)]
    # Multi-exam authored rows (exam_id NULL) on the new subjects and on QA.
    bank += [_bank(50, None, S_TRA, topic="t-tra", pyq=False),
             _bank(51, None, S_MATH, topic="t-math", pyq=False),
             _bank(52, None, "s-cdp", topic="t-cdp", pyq=False),
             _bank(53, None, S_QA, topic="t-qa", pyq=False)]
    topics = [{"id": "t-upsc", "subject_id": S_GS, "metadata": {"exams": ["upsc"]}},
              {"id": "t-tra", "subject_id": S_TRA, "metadata": {}},
              {"id": "t-math", "subject_id": S_MATH, "metadata": {}},
              {"id": "t-cdp", "subject_id": "s-cdp", "metadata": {}},
              {"id": "t-qa", "subject_id": S_QA, "metadata": {}}]
    proj = [{"mock_question_id": r["id"], "sync_status": "active"} for r in bank if r["pyq_question_id"]]
    return SBStub({"exams": exams, "exam_phases": phases, "exam_phase_sections": sections,
                   "exam_phase_section_subjects": mapping, "subjects": SUBJECTS, "topics": topics,
                   "mock_question_bank": bank, "pyq_mock_question_projections": proj})


def _pool(slug, sb=None):
    return mbs._exam_base_pool(sb or _db(), exam_id=f"ex:{slug}", selectable_statuses=STATUSES, now_iso=NOW)


def _ids(rows, subject=None):
    return {r["id"] for r in rows if subject is None or r.get("subject_id") == subject}


UPSC_GS = {f"q{i}" for i in range(6)} | {"q23"}
UPSC_CSAT = {"q10", "q11", "q12"}


# ── U1 ────────────────────────────────────────────────────────────────────

def test_ifos_and_capf_are_the_only_shared_pool_exams():
    assert set(scope.SHARED_POOL_SOURCES) == {IFOS, CAPF}
    for src, subjects in scope.SHARED_POOL_SOURCES.values():
        assert src == UPSC and subjects == {"upsc-cse-prelims-gs", "upsc-csat"}
    # Same tier rule as UPSC CSE: none of the three is tiered or keyed.
    for slug in (UPSC, IFOS, CAPF):
        assert scope.exam_tier_for_slug(slug) is None and scope.topic_key_for_exam_slug(slug) is None


@pytest.mark.parametrize("slug", [IFOS, CAPF])
def test_ifos_and_capf_gs_and_csat_pools_equal_upsc_cses(slug):
    upsc, other = _pool(UPSC), _pool(slug)
    for subject in (S_GS, S_CSAT):
        mine = _ids(other, subject) - {"q30"}                      # minus IFoS's own row
        assert mine == _ids(upsc, subject)
    assert _ids(upsc, S_GS) == UPSC_GS and _ids(upsc, S_CSAT) == UPSC_CSAT
    # Never Mains, drafts or fixtures.
    assert not _ids(other) & {"q20", "q21", "q22"}


def test_ifos_keeps_its_own_rows_and_none_twice():
    rows = _pool(IFOS)
    assert "q30" in _ids(rows)
    assert len(rows) == len(_ids(rows))


def test_readiness_depth_counts_the_shared_rows_like_selection():
    sb = _db()
    depth = diag.selectable_mcq_depth(sb, f"ex:{IFOS}", STATUSES)
    sel = _pool(IFOS, sb)
    for subject in (S_GS, S_CSAT):
        counted = sum(d["count"] for d in depth["base_depth"] if d["subject_id"] == subject)
        assert counted == len(_ids(sel, subject)) > 0


def test_upsc_cse_pool_unchanged():
    assert _ids(_pool(UPSC)) == UPSC_GS | UPSC_CSAT | {"q20", "q53"}


@pytest.mark.parametrize("slug,own", [(CGL, {"q40", "q53"}), (IBPS_PO, {"q53"})])
def test_non_upsc_exams_gain_nothing(slug, own):
    assert _ids(_pool(slug)) == own
    assert scope.shared_pool_source(_db(), f"ex:{slug}") is None


# ── U2 ────────────────────────────────────────────────────────────────────

def test_the_seven_new_subjects_are_body_agnostic_but_not_configured_for_practice():
    assert set(NEW_SUBJECTS) <= scope.BODY_AGNOSTIC_SUBJECTS
    assert all(not (set(NEW_SUBJECTS) & v) for v in scope.EXAM_AGNOSTIC_SUBJECTS.values())


def test_ugc_net_paper_i_draws_teaching_research_aptitude():
    assert _ids(_pool(NET)) == {"q50"}


def test_nda_mathematics_draws_mathematics_senior_secondary():
    assert _ids(_pool(NDA)) == {"q51"}


@pytest.mark.parametrize("slug", [CTET, UPSC, IFOS, CGL, IBPS_PO])
def test_an_exam_without_those_sections_draws_none_of_them(slug):
    for practice in (False, True):
        sc = scope.resolve_exam_scope(_db(), f"ex:{slug}", include_configured_subjects=practice)
        assert not sc.agnostic_subject_ids & set(NEW_SUBJECTS.values())
    assert not _ids(_pool(slug)) & {"q50", "q51", "q52"}
