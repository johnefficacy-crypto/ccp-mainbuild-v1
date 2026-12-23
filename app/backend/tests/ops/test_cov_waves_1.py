"""COV-WAVES-1 — cov_ssc_1.py driven by another data file (--data).

Pure planning tests on hand-built worlds: the ticket and reason come from the
file, W1 sends descriptive-writing topics only to descriptive sections, an exam
whose current cycle has no section is UNPLACED, and --live refuses on plan drift.
The SSC default file is covered by test_cov_ssc_1.py (its 276-row shape is unchanged).
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[4]
_spec = importlib.util.spec_from_file_location("cov_ssc_1_waves", _ROOT / "scripts" / "cov_ssc_1.py")
cs = importlib.util.module_from_spec(_spec)
sys.modules["cov_ssc_1_waves"] = cs
_spec.loader.exec_module(cs)
cr = cs.cr

WAVES = _ROOT / "workbench" / "catalogs" / "cov_waves_1_topics.json"
ENG = "55555555-5555-5555-5555-555555555552"
ESSAY = next(k for k, v in cr.DESCRIPTIVE_ROOTS.items() if v == "Essay Writing")


def _doc(tmp_path, exams):
    doc = {"ticket": "COV-WAVES-1", "reason": "COV-WAVES-1: test", "review_notes": "COV-WAVES-1 test",
           "reject_notes": {}, "subjects": {"english-language": ENG}, "exams": exams}
    p = tmp_path / "w.json"
    p.write_text(json.dumps(doc), encoding="utf-8")
    return cs.load_catalogue(p)


def _world(sections):
    topics = {ESSAY: {"id": ESSAY, "subject_id": ENG, "parent_topic_id": None, "name": "Essay Writing",
                      "is_active": True},
              "t-voc": {"id": "t-voc", "subject_id": ENG, "parent_topic_id": None, "name": "Vocabulary",
                        "is_active": True}}
    subjects = {ENG: {"id": ENG, "slug": "english-language"}}
    cyc = {"id": "cyc", "status": "active", "year": 2027}
    structure = {"current_cycle": cyc,
                 "phases": [{"id": "ph", "exam_cycle_id": "cyc", "phase_name": "Paper", "phase_order": 1,
                             "sections": sections}]}
    exam = cr.ExamData({"id": "ex", "slug": "x"}, structure, [])
    return exam, topics, subjects


def _sec(sid, descriptive):
    return {"section_id": sid, "section_label": sid, "sort_order": 1, "is_descriptive": descriptive,
            "primary_subject_id": ENG, "subject_ids": [ENG]}


def _plan(cat, sections):
    data, topics, subjects = _world(sections)
    subj, resolved = cs.resolve_topics(cat, topics, subjects)
    return cs.plan_exam(cat.exams[0], data, subj, resolved, topics, cat)


SPEC = [{"slug": "x", "label": "X", "topics": {"english-language": ["Essay Writing", "Vocabulary"]}}]


def test_ticket_and_reason_come_from_the_data_file(tmp_path):
    cat = _doc(tmp_path, SPEC)
    assert (cat.ticket, cat.reason) == ("COV-WAVES-1", "COV-WAVES-1: test")
    default = cs.load_catalogue()
    assert (default.ticket, default.reason) == ("COV-SSC-1", cs.CREATE_REASON)


def test_descriptive_topic_goes_only_to_the_descriptive_section(tmp_path):
    ep = _plan(_doc(tmp_path, SPEC), [_sec("obj", False), _sec("desc", True)])
    placed = {a.topic_id: a.section["section_id"] for a in ep.actions if a.kind == "create"}
    assert placed == {ESSAY: "desc", "t-voc": "obj"}


def test_descriptive_topic_unplaced_without_a_descriptive_section(tmp_path):
    ep = _plan(_doc(tmp_path, SPEC), [_sec("obj", False)])
    kinds = {a.topic_id: (a.kind, a.reason) for a in ep.actions}
    assert kinds["t-voc"][0] == "create"
    assert kinds[ESSAY] == ("unplaced", "subject is mapped to no descriptive section of the current cycle")


def test_no_sections_yet_is_unplaced_and_creates_nothing(tmp_path):
    ep = _plan(_doc(tmp_path, SPEC), [])
    assert {a.kind for a in ep.actions} == {"unplaced"}
    assert {a.reason for a in ep.actions} == {"current cycle has no sections"}


def test_existing_row_of_this_ticket_is_resumed_and_others_skipped(tmp_path):
    cat = _doc(tmp_path, SPEC)
    data, topics, subjects = _world([_sec("obj", False), _sec("desc", True)])
    data.coverage.extend([
        {"id": "r1", "exam_phase_id": "ph", "section_id": "obj", "topic_id": "t-voc",
         "reviewer_status": "pending_review", "metadata": {"ticket": "COV-WAVES-1"}},
        {"id": "r2", "exam_phase_id": "ph", "section_id": "desc", "topic_id": ESSAY,
         "reviewer_status": "pending_review", "metadata": {"ticket": "COV-SSC-1"}},
    ])
    subj, resolved = cs.resolve_topics(cat, topics, subjects)
    ep = cs.plan_exam(cat.exams[0], data, subj, resolved, topics, cat)
    kinds = {a.topic_id: a.kind for a in ep.actions}
    assert kinds == {"t-voc": "resume", ESSAY: "skip_exists"}


class _Api:
    def __init__(self):
        self.posts = []

    def post(self, path, body):
        self.posts.append(body)
        return {"row": {"id": "new", "section_id": body["payload"]["section_id"]}}

    def patch(self, path, body):
        return {}


def test_apply_writes_the_file_ticket_and_reason(tmp_path):
    cat = _doc(tmp_path, SPEC)
    ep = _plan(cat, [_sec("obj", False), _sec("desc", True)])
    api = _Api()
    tally = cs.apply_plan(api, cs.Plan([ep]), cat, workers=1, log=lambda *_: None)
    assert tally.done["create"] == 2 and not tally.failed
    assert {b["reason"] for b in api.posts} == {"COV-WAVES-1: test"}
    assert {b["payload"]["metadata"]["ticket"] for b in api.posts} == {"COV-WAVES-1"}


def test_live_refuses_when_the_plan_drifted(tmp_path, monkeypatch):
    cat = _doc(tmp_path, SPEC)
    data, topics, subjects = _world([_sec("obj", False)])
    world = cr.World([data], topics, subjects)
    monkeypatch.setattr(cs, "load_world", lambda api, c, log=print: world)
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "plan.json").write_text(json.dumps({"sha256": "0" * 64}))
    api = _Api()
    api.wake = lambda *a, **k: None
    rc = cs.main(["--live", "--data", str(tmp_path / "w.json"), "--out-dir", str(tmp_path / "out")], api=api)
    assert rc == 3 and api.posts == []


def test_waves_data_file_loads_with_its_ticket():
    cat = cs.load_catalogue(WAVES)
    assert cat.ticket == "COV-WAVES-1"
    assert cat.exams and all(e.topics for e in cat.exams)


def test_ssc_je_loads_from_its_own_file_after_pack_sel_1():
    """D2 (2026-12-14) held SSC JE out of the waves file; PACK-SEL-1 (E5) made its list a normal data file
    with its own ticket (COV-SSC-JE-1), rows unchanged."""
    cat = cs.load_catalogue(WAVES)
    assert [e.slug for e in cat.exams] == [
        "national-ctet-central-teacher-eligibility-test",
        "national-upsc-national-defence-academy-naval-academy-nda-na",
        "national-upsc-combined-defence-services-cds",
        "national-upsc-capf-assistant-commandant",
        "national-upsc-indian-forest-service",
        "national-ugc-net",  # COV-WAVES-1-FIX1 F5: D7 lifted, topics from the UGC Paper-I syllabus
    ]
    assert not (WAVES.parent / "cov_waves_1_held_ssc_je.json").exists()
    je = cs.load_catalogue(WAVES.parent / "cov_ssc_je_1_topics.json")
    assert je.ticket == "COV-SSC-JE-1" and je.reason.startswith("COV-SSC-JE-1:")
    assert [e.slug for e in je.exams] == ["national-ssc-junior-engineer-je"]
    # GIR 7 + GA 7 on Paper I; Civil 13 / Electrical 11 / Mechanical 11 on each paper's branch section (84 rows).
    assert {k: len(v) for k, v in je.exams[0].topics.items()} == {
        "general-intelligence-reasoning": 7, "general-knowledge": 7,
        "civil-engineering": 13, "electrical-engineering": 11, "mechanical-engineering": 11,
    }


def test_every_secondary_web_line_is_tagged_and_listed_in_the_audit():
    """F3 (locked): a coverage line citing secondary_web is tagged in the data file with its URL and the
    official document it reproduces, and appears in the audit's "secondary_web lines" table."""
    doc = json.loads(WAVES.read_text(encoding="utf-8"))
    lines = doc["secondary_web_lines"]
    audit = (_ROOT / "docs" / "audits" / "COV-WAVES-1-sources.md").read_text(encoding="utf-8")
    table = audit.split("### secondary_web lines", 1)[1].split("\n## ", 1)[0]
    exams = {e["slug"]: e for e in doc["exams"]}
    for line in lines:
        assert set(line) >= {"exam", "subject", "topic", "url", "official_document"}, line
        assert line["url"].startswith("https://"), line
        assert line["topic"] in exams[line["exam"]]["topics"][line["subject"]], line
        assert line["url"] in table and line["topic"] in table, line
    if not lines:
        assert "none:" in table


def test_ugc_net_paper_i_covers_the_ten_syllabus_units_and_cat_defines_them():
    """FIX1 F5: the ten Paper-I units (UGC NET Bureau syllabus, code 00) are the coverage topics, each one
    resolved against the teaching-research-aptitude catalogue that CAT-WAVES-1 creates."""
    cat = cs.load_catalogue(WAVES)
    ugc = next(e for e in cat.exams if e.slug == "national-ugc-net")
    units = ugc.topics["teaching-research-aptitude"]
    assert len(units) == 10 and len(set(units)) == 10
    text = (_ROOT / "workbench" / "eligibility" / "sources" / "national-ugc-net" / "paper-i-syllabus.txt").read_text(
        encoding="utf-8")
    assert all(u in text for u in units)
