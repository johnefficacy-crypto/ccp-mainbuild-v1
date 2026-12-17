"""COV-BANK-1 — cov_ssc_1.py driven by workbench/catalogs/cov_bank_1_topics.json.

Pure planning tests on a hand-built world that mirrors the live catalogue and the
live sections of the 7 banking exams (read 2026-12-17, COV-BANK-1-FIX1): rule values (all / except /
name_contains / exclude_descriptive) expand against live top-level topics, a missing
name STOPs, Computer Knowledge lands on "Reasoning & Computer Aptitude" through the
secondary subject, Banking / Financial Awareness on the GA sections, the descriptive
pair only on the IBPS PO / SBI PO descriptive papers, an existing row is skipped,
and the per exam · phase · section counts match the runbook's expected table.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[4]
_spec = importlib.util.spec_from_file_location("cov_ssc_1_bank", _ROOT / "scripts" / "cov_ssc_1.py")
cs = importlib.util.module_from_spec(_spec)
sys.modules["cov_ssc_1_bank"] = cs
_spec.loader.exec_module(cs)
cr = cs.cr

BANK = _ROOT / "workbench" / "catalogs" / "cov_bank_1_topics.json"
CATALOGUES = _ROOT / "workbench" / "catalogs"

Q, E, R = ("55555555-5555-5555-5555-555555555551", "55555555-5555-5555-5555-555555555552",
           "55555555-5555-5555-5555-555555555553")
GK, B, FA, CK = ("cf18392b-3ee8-4046-b6bf-8a0b415bf209", "eefc39fd-868d-48a6-8fb3-265ed57999d8",
                 "05ab8348-18b5-4758-adb2-02c7b1be19a9", "0f2ac69b-bd39-422e-bb0d-a81ac4ad3057")
SLUGS = {Q: "quantitative-aptitude", E: "english-language", R: "general-intelligence-reasoning",
         GK: "general-knowledge", B: "banking", FA: "financial-awareness", CK: "computer-knowledge"}

LIVE_ROOTS = {
    Q: ["Algebra", "Data Interpretation", "Geometry and Mensuration", "Number System", "Percentage",
        "Profit and Loss", "Ratio and Proportion", "Simplification", "Speed, Time and Distance",
        "Time and Work", "Trigonometry"],
    R: ["Analogy and Classification", "Blood Relation", "Clerical Aptitude", "Coding-Decoding",
        "Critical Reasoning", "Direction and Distance", "Inequalities", "Input-Output",
        "Non-verbal Reasoning", "Order and Ranking", "Puzzles", "Seating Arrangement", "Series", "Syllogism"],
    E: ["Cloze Test", "Error Spotting", "Fill in the Blanks", "Grammar", "Idioms and Phrases",
        "Reading Comprehension", "Sentence Construction", "Sentence Improvement", "Situation Analysis",
        "Vocabulary", "Vocabulary in Context", "Workplace and Interpersonal Communication",
        *cr.DESCRIPTIVE_ROOTS.values()],
    GK: ["General Science", "Geography", "History", "Indian Economy", "Indian Polity and Constitution",
         "International Relations", "Miscellaneous"],
    B: ["Banking System in India", "Development Financial Institutions", "Developments in Digital Payments",
        "Functions of the Reserve Bank of India", "Global Financial System Developments", "Non-Banking System",
        "Role of Information Technology in Banking & Finance", "Structure & Functions of Financial Institutions"],
    FA: ["Central Government Schemes in the Financial Sector", "Economic & Social Development", "Economic Survey",
         "General Knowledge & Current Events", "Union Budget"],
    CK: ["Computer Fundamentals and Evolution", "Cyber Security and Digital Literacy",
         "Hardware Peripherals and Storage", "Networking and the Internet", "Office Productivity Software",
         "Operating Systems and File Management"],
}
_DESC_ID = {v: k for k, v in cr.DESCRIPTIVE_ROOTS.items()}

PRELIMS = [("English", E, []), ("Quant", Q, []), ("Reasoning", R, [])]
GA = ("General Awareness", GK, [B, FA])
LIVE_SECTIONS = {   # slug -> phase -> [(label, primary, secondaries[, descriptive])]
    "ibps-po": {"prelims": PRELIMS,
                "mains": [("Reasoning", R, []), GA, ("English", E, []), ("DA&I", Q, []),
                          ("Descriptive Paper", E, [], True)]},
    "national-ibps-clerk": {"prelims": PRELIMS,
                            "mains": [GA, ("English", E, []), ("Reasoning", R, []), ("Quant", Q, [])]},
    "national-ibps-rrb-office-assistant": {
        "prelims": [("Reasoning", R, []), ("Numerical", Q, [])],
        "mains": [("Reasoning", R, []), ("Computer Knowledge", CK, []), GA, ("English", E, []), ("Numerical", Q, [])]},
    "national-ibps-rrb-officer-scale-i-ii-iii": {
        "prelims": [("Reasoning", R, []), ("Quant", Q, [])],
        "mains": [("Reasoning", R, []), ("Computer Knowledge", CK, []), GA, ("English", E, []), ("Quant", Q, [])],
        "single-exam": []},
    "national-rbi-assistant": {
        "prelims": PRELIMS,
        "mains": [("Reasoning", R, []), ("English", E, []), ("Numerical", Q, []), GA, ("Computer Knowledge", CK, [])]},
    "national-sbi-clerk-junior-associate": {
        "prelims": PRELIMS,
        "mains": [GA, ("English", E, []), ("Quant", Q, []), ("Reasoning & Computer Aptitude", R, [CK])]},
    "sbi-po": {"prelims": PRELIMS,
               "mains": [("Reasoning & Computer Aptitude", R, [CK]), ("DA&I", Q, []), GA, ("English", E, []),
                         ("Descriptive Paper: Communication Skills", E, [], True)],
               "interview": []},
}

# The runbook's expected table (docs/runbooks/cov-bank-1.md): exam -> phase -> section -> rows.
EXPECTED = {
    "ibps-po": {"prelims": {"English": 11, "Quant": 10, "Reasoning": 11},
                "mains": {"Reasoning": 11, "General Awareness": 17, "English": 11, "DA&I": 10,
                          "Descriptive Paper": 2}},
    "national-ibps-clerk": {"prelims": {"English": 11, "Quant": 10, "Reasoning": 11},
                            "mains": {"General Awareness": 17, "English": 11, "Reasoning": 11, "Quant": 10}},
    "national-ibps-rrb-office-assistant": {
        "prelims": {"Reasoning": 11, "Numerical": 10},
        "mains": {"Reasoning": 11, "Computer Knowledge": 6, "General Awareness": 17, "English": 11, "Numerical": 10}},
    "national-ibps-rrb-officer-scale-i-ii-iii": {
        "prelims": {"Reasoning": 11, "Quant": 10},
        "mains": {"Reasoning": 11, "Computer Knowledge": 6, "General Awareness": 17, "English": 11, "Quant": 10}},
    "national-rbi-assistant": {
        "prelims": {"English": 11, "Quant": 10, "Reasoning": 11},
        "mains": {"Reasoning": 11, "English": 11, "Numerical": 10, "General Awareness": 17, "Computer Knowledge": 6}},
    "national-sbi-clerk-junior-associate": {
        "prelims": {"English": 11, "Quant": 10, "Reasoning": 11},
        "mains": {"General Awareness": 17, "English": 11, "Quant": 10, "Reasoning & Computer Aptitude": 17}},
    "sbi-po": {"prelims": {"English": 11, "Quant": 10, "Reasoning": 11},
               "mains": {"Reasoning & Computer Aptitude": 17, "DA&I": 10, "General Awareness": 17, "English": 11,
                         "Descriptive Paper: Communication Skills": 2}},
}
EXPECTED_TOTALS = {"ibps-po": 83, "national-ibps-clerk": 81, "national-ibps-rrb-office-assistant": 76,
                   "national-ibps-rrb-officer-scale-i-ii-iii": 76, "national-rbi-assistant": 87,
                   "national-sbi-clerk-junior-associate": 87, "sbi-po": 89}

# Subjects of the file with no section on the exam's current cycle: UNPLACED, nothing created.
EXPECTED_UNPLACED = {
    ("ibps-po", "computer-knowledge"): 6,
    ("national-ibps-clerk", "computer-knowledge"): 6,
}


def _topics(roots=LIVE_ROOTS):
    out = {}
    for sid, names in roots.items():
        for n in names:
            tid = _DESC_ID.get(n) if sid == E else None
            tid = tid or f"t:{SLUGS[sid]}:{n}"
            out[tid] = {"id": tid, "subject_id": sid, "parent_topic_id": None, "name": n, "is_active": True}
    return out


def _subjects():
    return {sid: {"id": sid, "slug": slug} for sid, slug in SLUGS.items()}


def _exam(slug, phases):
    built = []
    for order, (pname, secs) in enumerate(phases.items(), 1):
        sections = []
        for i, sec in enumerate(secs, 1):
            label, primary, extra = sec[:3]
            sections.append({"section_id": f"{slug}:{pname}:{label}", "section_label": label, "sort_order": i,
                             "is_descriptive": len(sec) > 3 and sec[3], "primary_subject_id": primary,
                             "subject_ids": [primary, *extra]})
        built.append({"id": f"{slug}:{pname}", "exam_cycle_id": f"{slug}:cyc", "phase_name": pname,
                      "phase_order": order, "sections": sections})
    structure = {"current_cycle": {"id": f"{slug}:cyc", "status": "active", "year": 2026}, "phases": built}
    return cr.ExamData({"id": f"ex:{slug}", "slug": slug}, structure, [])


def _world(topics=None, sections=LIVE_SECTIONS):
    return cr.World([_exam(s, p) for s, p in sections.items()], topics or _topics(), _subjects())


def _counts(plan):
    out: dict = {}
    for a in plan.actions:
        if a.kind == "create":
            ph = out.setdefault(a.exam_slug, {}).setdefault(a.phase["phase_name"], Counter())
            ph[a.section["section_label"]] += 1
    return {e: {p: dict(c) for p, c in phs.items()} for e, phs in out.items()}


def _bank():
    return cs.load_catalogue(BANK)


# ── data file ────────────────────────────────────────────────────────────


def test_data_file_loads_with_ticket_notes_and_source():
    cat = _bank()
    assert cat.ticket == "COV-BANK-1"
    assert cat.review_notes == "COV-BANK-1 2026-12-16"
    assert cat.metadata_source == "operator decision COV-BANK-1 (handouts unreachable)"
    assert [e.slug for e in cat.exams] == list(LIVE_SECTIONS)


def test_plan_matches_the_expected_table():
    plan = cs.build_plan(_world(), _bank())
    assert _counts(plan) == EXPECTED
    per_exam = Counter(a.exam_slug for a in plan.actions if a.kind == "create")
    assert dict(per_exam) == EXPECTED_TOTALS and sum(per_exam.values()) == 579
    unplaced = Counter((a.exam_slug, a.subject) for a in plan.actions if a.kind == "unplaced")
    assert unplaced == EXPECTED_UNPLACED
    assert {a.kind for a in plan.actions} == {"create", "unplaced"}


def test_every_b1_name_resolves_and_exceptions_are_left_out():
    cat = _bank()
    subj, resolved = cs.resolve_topics(cat, _topics(), _subjects())
    po = {s: set(n) for s, n in next(e for e in cat.exams if e.slug == "ibps-po").topics.items()}
    assert po["quantitative-aptitude"] == set(LIVE_ROOTS[Q]) - {"Trigonometry"}
    assert len(po["general-intelligence-reasoning"]) == 11
    assert not po["general-intelligence-reasoning"] & {"Non-verbal Reasoning", "Analogy and Classification",
                                                       "Clerical Aptitude"}
    assert po["english-language"] == (set(LIVE_ROOTS[E][:12]) - {"Workplace and Interpersonal Communication"}) \
        | {"Essay Writing", "Letter and Report Writing"}
    assert po["general-knowledge"] == {"Indian Economy", "Indian Polity and Constitution", "Geography",
                                       "International Relations", "Miscellaneous"}
    assert po["banking"] == set(LIVE_ROOTS[B])
    assert po["financial-awareness"] == set(LIVE_ROOTS[FA]) - {"General Knowledge & Current Events"}
    assert po["computer-knowledge"] == set(LIVE_ROOTS[CK])
    clerk = next(e for e in cat.exams if e.slug == "national-ibps-clerk").topics["english-language"]
    assert not set(clerk) & set(cr.DESCRIPTIVE_ROOTS.values())
    assert all((s, n) in resolved for e in cat.exams for s, names in e.topics.items() for n in names)


def test_rule_expansion_is_idempotent():
    cat = _bank()
    cs.build_plan(_world(), cat)
    first = {e.slug: {s: list(n) for s, n in e.topics.items()} for e in cat.exams}
    cs.build_plan(_world(), cat)          # --live rebuilds the plan, then re-reads after applying
    assert {e.slug: {s: list(n) for s, n in e.topics.items()} for e in cat.exams} == first


def test_name_contains_picks_up_a_static_topic():
    roots = dict(LIVE_ROOTS, **{GK: [*LIVE_ROOTS[GK], "Static GK"]})
    cat = _bank()
    cs.resolve_topics(cat, _topics(roots), _subjects())
    assert "Static GK" in cat.exams[0].topics["general-knowledge"]


def test_inactive_topic_is_not_picked_up_by_a_rule():
    topics = _topics()
    topics["t:banking:Non-Banking System"]["is_active"] = False
    cat = _bank()
    cs.resolve_topics(cat, topics, _subjects())
    assert "Non-Banking System" not in cat.exams[0].topics["banking"]


# ── STOPs ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("subject,name", [
    (R, "Puzzles"),                                        # listed name
    (Q, "Trigonometry"),                                   # except name
    (GK, "Geography"),                                     # listed alongside a rule
    (E, "Letter and Report Writing"),                      # descriptive pair
    (GK, "International Relations"),                       # COV-BANK-1-FIX1 X2
    (FA, "General Knowledge & Current Events"),            # COV-BANK-1-FIX1 X1: except name must exist live
])
def test_missing_name_stops(subject, name):
    roots = dict(LIVE_ROOTS, **{subject: [n for n in LIVE_ROOTS[subject] if n != name]})
    with pytest.raises(cs.Stop, match=repr(name)):
        cs.build_plan(_world(_topics(roots)), _bank())


def test_duplicate_live_name_stops():
    topics = _topics()
    topics["dup"] = dict(topics["t:computer-knowledge:Networking and the Internet"], id="dup")
    with pytest.raises(cs.Stop, match="2 live top-level topics"):
        cs.build_plan(_world(topics), _bank())


def test_rule_with_no_live_topic_stops():
    roots = dict(LIVE_ROOTS, **{CK: []})
    with pytest.raises(cs.Stop, match="rule yields no live top-level topic"):
        cs.build_plan(_world(_topics(roots)), _bank())


def test_unknown_rule_key_stops(tmp_path):
    doc = json.loads(BANK.read_text(encoding="utf-8"))
    doc["topic_sets"]["all"] = {"all_top_level": True, "exept": ["x"]}
    p = tmp_path / "b.json"
    p.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(cs.Stop, match="unknown rule key"):
        cs.load_catalogue(p)


# ── placement ────────────────────────────────────────────────────────────


def _placed(plan, slug, subject):
    return {(a.phase["phase_name"], a.section["section_label"]) for a in plan.actions
            if a.kind == "create" and a.exam_slug == slug and a.subject == subject}


def test_computer_knowledge_lands_on_reasoning_and_computer_aptitude_via_secondary():
    plan = cs.build_plan(_world(), _bank())
    assert _placed(plan, "sbi-po", "computer-knowledge") == {("mains", "Reasoning & Computer Aptitude")}
    assert _placed(plan, "national-rbi-assistant", "computer-knowledge") == {("mains", "Computer Knowledge")}
    # IBPS PO / IBPS Clerk sit no CK section: UNPLACED, reported, nothing created.
    assert _placed(plan, "ibps-po", "computer-knowledge") == set()


def test_banking_and_fa_land_on_the_ga_sections():
    plan = cs.build_plan(_world(), _bank())
    for slug in LIVE_SECTIONS:
        for subject in ("banking", "financial-awareness", "general-knowledge"):
            assert _placed(plan, slug, subject) == {("mains", "General Awareness")}


def test_descriptive_pair_only_on_po_descriptive_papers():
    plan = cs.build_plan(_world(), _bank())
    desc = {(a.exam_slug, a.section["section_label"]) for a in plan.actions
            if a.kind == "create" and a.topic_id in cr.DESCRIPTIVE_ROOTS}
    assert desc == {("ibps-po", "Descriptive Paper"), ("sbi-po", "Descriptive Paper: Communication Skills")}
    assert Counter(a.exam_slug for a in plan.actions
                   if a.kind == "create" and a.topic_id in cr.DESCRIPTIVE_ROOTS) == {"ibps-po": 2, "sbi-po": 2}


def test_existing_row_is_skipped_and_own_row_resumed():
    world = _world()
    po = next(d for d in world.exams if d.exam["slug"] == "ibps-po")
    puzzles, essay = "t:general-intelligence-reasoning:Puzzles", _DESC_ID["Essay Writing"]
    po.coverage.extend([
        {"id": "other", "exam_phase_id": "ibps-po:prelims", "section_id": "ibps-po:prelims:Reasoning",
         "topic_id": puzzles, "reviewer_status": "locked", "metadata": {"ticket": "COV-SSC-1"}},
        {"id": "mine", "exam_phase_id": "ibps-po:mains", "section_id": "ibps-po:mains:Descriptive Paper",
         "topic_id": essay, "reviewer_status": "reviewed", "metadata": {"ticket": "COV-BANK-1"}},
    ])
    plan = cs.build_plan(world, _bank())
    kinds = {(a.topic_id, a.phase["phase_name"]): a.kind for a in plan.actions
             if a.exam_slug == "ibps-po" and a.phase}
    assert kinds[(puzzles, "prelims")] == "skip_exists"
    assert kinds[(puzzles, "mains")] == "create"
    assert kinds[(essay, "mains")] == "resume"


class _Api:
    def __init__(self):
        self.posts = []

    def post(self, path, body):
        self.posts.append(body)
        return {"row": {"id": f"r{len(self.posts)}", "section_id": body["payload"]["section_id"]}}

    def patch(self, path, body):
        return {}


def test_apply_writes_ticket_reason_and_source():
    cat = _bank()
    plan = cs.build_plan(_world(), cat)
    one = cs.Plan([cs.ExamPlan(plan.exams[0].spec, plan.exams[0].exam, plan.exams[0].cycle,
                               plan.exams[0].actions[:3])])
    api = _Api()
    tally = cs.apply_plan(api, one, cat, workers=1, log=lambda *_: None)
    assert tally.done["create"] == 3 and not tally.failed
    assert {json.dumps(b["payload"]["metadata"], sort_keys=True) for b in api.posts} == {
        json.dumps({"source": "operator decision COV-BANK-1 (handouts unreachable)", "ticket": "COV-BANK-1"},
                   sort_keys=True)}
    assert {b["reason"] for b in api.posts} == {cat.reason}


# ── no behaviour change for the existing data files ──────────────────────


@pytest.mark.parametrize("name", ["cov_ssc_1_topics.json", "cov_waves_1_topics.json"])
def test_existing_data_files_have_no_rules_and_no_source(name):
    cat = cs.load_catalogue(CATALOGUES / name)
    assert cat.metadata_source is None
    assert all(not e.rules for e in cat.exams)


# ── COV-BANK-1-FIX1 ──────────────────────────────────────────────────────


def test_fix1_every_exam_uses_the_fa_set_without_current_events():
    raw = json.loads(BANK.read_text(encoding="utf-8"))
    assert raw["topic_sets"]["fa"] == {"all_top_level": True, "except": ["General Knowledge & Current Events"]}
    assert {e["topics"]["financial-awareness"] for e in raw["exams"]} == {"fa"}
    cat = _bank()
    cs.resolve_topics(cat, _topics(), _subjects())
    for e in cat.exams:
        assert "General Knowledge & Current Events" not in e.topics["financial-awareness"]
        assert len(e.topics["financial-awareness"]) == 4


def test_fix1_gk_adds_international_relations_and_keeps_miscellaneous():
    cat = _bank()
    cs.resolve_topics(cat, _topics(), _subjects())
    for e in cat.exams:
        assert set(e.topics["general-knowledge"]) == {"Indian Economy", "Indian Polity and Constitution",
                                                      "Geography", "International Relations", "Miscellaneous"}


def test_fix1_ga_section_is_17_on_every_mains():
    plan = cs.build_plan(_world(), _bank())
    for slug in LIVE_SECTIONS:
        ga = [a for a in plan.actions if a.kind == "create" and a.exam_slug == slug
              and a.section["section_label"] == "General Awareness"]
        assert Counter(a.subject for a in ga) == {"general-knowledge": 5, "banking": 8, "financial-awareness": 4}
