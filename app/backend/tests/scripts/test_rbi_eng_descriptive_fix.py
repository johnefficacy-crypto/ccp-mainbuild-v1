"""DESC-RBI-1 — scripts/rbi_eng_descriptive_fix.py.

In-memory ``SBStub`` wrapped in a write recorder. Pins:

  * the word-limit / marks / instruction parsers on the real RBI phrasings
  * dry run (the default) writes nothing and prints the per-question plan
  * D1 container: serve=false + container_of, reviewer_status untouched
  * D2 options: instruction copied from their own year's Q1
  * D3 limits: upper bound, options inherit Q1, no limit -> unset, no marks guessed
  * D4 tags: primary + pending, never verified; the container gets none
  * D5 paper_code only where NULL
  * a second --live run plans every row unchanged and writes nothing
  * other exams / non-English papers are never touched; conflicts block
"""
from __future__ import annotations

import copy
import importlib.util
import sys
from pathlib import Path

import pytest

from tests.persona_questions._stub import SBStub

_ROOT = Path(__file__).resolve().parents[4]
_SPEC = importlib.util.spec_from_file_location(
    "rbi_eng_descriptive_fix", _ROOT / "scripts" / "rbi_eng_descriptive_fix.py")
fix = importlib.util.module_from_spec(_SPEC)
sys.modules.setdefault("rbi_eng_descriptive_fix", fix)
_SPEC.loader.exec_module(fix)

_WRITE_OPS = ("insert", "update", "upsert", "delete")

EXAM = "exam-rbi"
OTHER_EXAM = "exam-sebi"
SUBJ = "subj-eng"
ESSAY = "topic-essay"
PRECIS = "topic-precis"
RC = fix.RC_TOPIC_ID


# ── parsers ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize("text, limit", [
    ("Write an essay of about 600-620 words on any one of the following topics", 620),
    ("Write an essay of about 600 – 620 words on any one of the following topics", 620),
    ("Write an essay of about 600—620 words", 620),
    ("Write a précis of the following passage in 180–200 words.", 200),
    ("Make a précis of the passage in about 180 words.", 180),
    ("in 180 to 200 words", 200),
    ("Write a 250-word essay", 250),
    ("Answer briefly.", None),
    ("", None),
    (None, None),
    # The same limit stated twice is one limit.
    ("about 180-200 words ... (in 180-200 words)", 200),
])
def test_parse_word_limit(text, limit):
    assert fix.parse_word_limit(text) == limit


def test_two_different_limits_are_ambiguous_not_guessed():
    with pytest.raises(fix.Ambiguous):
        fix.parse_word_limit("(a) in about 50 words (b) in about 100 words")


@pytest.mark.parametrize("text, marks", [
    ("Write an essay ... (30 marks)", 30),
    ("Précis writing — Marks: 20", 20),
    ("Write a précis in 180-200 words.", None),
])
def test_parse_marks_only_when_stated(text, marks):
    assert fix.parse_marks(text) == marks


@pytest.mark.parametrize("container, instruction", [
    ("Write an essay of about 600-620 words on any one of the following topics: (a) X (b) Y",
     "Write an essay of about 600-620 words on this topic."),
    ("Q1. write an essay of about 600 – 620 words on ANY ONE of the following topics.\n(a) X",
     "Write an essay of about 600 – 620 words on this topic."),
    ("Write an essay in about 400 words on any one of the following:\n(a) X",
     "Write an essay in about 400 words on this topic."),
    ("Write a précis of the passage.", None),
])
def test_parse_instruction(container, instruction):
    assert fix.parse_instruction(container) == instruction


# ── fixture: four English papers, as the operator described them ───────


def _q(qid, paper, n, text, status="pending", **meta):
    return {"id": qid, "pyq_paper_id": paper, "question_number": n, "question_text": text,
            "question_type": "descriptive", "reviewer_status": status, "metadata": meta}


_ESSAY_TEXTS = {
    2022: "Write an essay of about 600-620 words on any one of the following topics:",
    2023: "Write an essay of about 600 – 620 words on any one of the following topics:",
    2024: "Write an essay of about 400 words on any one of the following topics:",
    2025: "Write an essay of about 600-620 words on any one of the following topics:",
}
_PRECIS_TEXTS = {
    2022: "Write a précis of the following passage in 180-200 words. " + "Lorem ipsum. " * 400,
    2023: "Make a précis of the passage below in about 180 words. " + "Lorem ipsum. " * 400,
    2024: "Write a précis of the following passage in 180–200 words. " + "Lorem ipsum. " * 400,
    2025: "Write a précis of the following passage in one-third of its length. " + "Lorem. " * 600,
}


def _seed() -> dict:
    papers, questions = [], []
    for y in (2022, 2023, 2024, 2025):
        pid = f"eng-{y}"
        papers.append({"id": pid, "exam_id": EXAM, "year": y, "metadata": {},
                       "paper_code": "RBI-GB-2025-P2-ENG" if y == 2025 else None})
        questions += [
            _q(f"{y}-q1", pid, 1, _ESSAY_TEXTS[y] + " (a) Green finance (b) Gig economy "
               "(c) Ageing India (d) Digital public infrastructure"),
            _q(f"{y}-q2", pid, 2, _PRECIS_TEXTS[y]),
            _q(f"{y}-q3", pid, 3, "Read the passage and answer the questions that follow. "
               + "Lorem ipsum dolor. " * 250 + "(a) What is the author's view? (b) Explain."),
        ] + [
            _q(f"{y}-q{n}", pid, n, f"Essay option {n} of {y}") for n in (301, 302, 303, 304)
        ]
    # The verified ESI paper of the same exam: descriptive, NULL code, no English shape.
    papers.append({"id": "esi-2022", "exam_id": EXAM, "year": 2022, "paper_code": None,
                   "metadata": {}})
    questions.append(_q("esi-q1", "esi-2022", 1, "Discuss financial inclusion in about 200 words.",
                        status="verified"))
    # Another exam's English-shaped paper: never touched.
    papers.append({"id": "sebi-eng", "exam_id": OTHER_EXAM, "year": 2024, "paper_code": None,
                   "metadata": {}})
    questions.append(_q("sebi-q1", "sebi-eng", 1, _ESSAY_TEXTS[2022]))
    questions.append(_q("sebi-q2", "sebi-eng", 2, _PRECIS_TEXTS[2022]))
    return {
        "exams": [{"id": EXAM, "slug": "rbi-grade-b"}, {"id": OTHER_EXAM, "slug": "sebi-grade-a"}],
        "pyq_papers": papers,
        "pyq_questions": questions,
        "subjects": [{"id": SUBJ, "slug": "english-language"}],
        "topics": [
            {"id": ESSAY, "subject_id": SUBJ, "slug": "essay-writing", "name": "Essay Writing",
             "level": "topic", "parent_topic_id": None, "is_active": True},
            {"id": "micro-essay", "subject_id": SUBJ, "slug": "essay-writing-general",
             "name": "Essay Writing", "level": "microtopic", "parent_topic_id": ESSAY,
             "is_active": True},
            {"id": PRECIS, "subject_id": SUBJ, "slug": "precis-writing", "name": "Précis Writing",
             "level": "topic", "parent_topic_id": None, "is_active": True},
            {"id": RC, "subject_id": SUBJ, "slug": "reading-comprehension",
             "name": "Reading Comprehension", "level": "topic", "parent_topic_id": None,
             "is_active": True},
            {"id": "rc-inference", "subject_id": SUBJ, "slug": "inference",
             "name": "Inference and implied meaning", "level": "microtopic",
             "parent_topic_id": RC, "is_active": True},
        ],
        "pyq_question_topic_tags": [],
    }


class _RecQuery:
    def __init__(self, inner, name, log):
        self._inner, self._name, self._log = inner, name, log

    def __getattr__(self, attr):
        target = getattr(self._inner, attr)
        if not callable(target):
            return target

        def call(*a, **k):
            if attr in _WRITE_OPS:
                self._log.append((self._name, attr))
            out = target(*a, **k)
            return self if out is self._inner else out

        return call


class RecordingSB(SBStub):
    def __init__(self, db):
        super().__init__(db)
        self.writes: list[tuple[str, str]] = []

    def table(self, name):
        return _RecQuery(super().table(name), name, self.writes)


def _by_id(db, table, rid):
    return next(r for r in db[table] if r["id"] == rid)


def _run(db, *argv):
    sb = RecordingSB(db)
    return fix.main(list(argv), supabase=sb), sb


# ── dry run ─────────────────────────────────────────────────────────────


def test_dry_run_writes_nothing_and_prints_the_plan(capsys):
    db = _seed()
    before = copy.deepcopy(db)
    code, sb = _run(db)
    out = capsys.readouterr().out

    assert code == 0
    assert sb.writes == []
    assert db == before
    assert "DRY RUN" in out
    # 4 papers x 7 rows = 28, as the operator counted.
    assert sum(1 for line in out.splitlines() if line.startswith(("2022 ", "2023 ", "2024 ", "2025 "))) == 28


def test_the_plan_on_the_fixture():
    db = _seed()
    sb = SBStub(db)
    papers = fix.read_papers(sb, EXAM)
    questions = fix.read_descriptive(sb, [p["id"] for p in papers])
    topics, errors = fix.read_topics(sb)
    plan = fix.build_plan(papers, questions, topics, {}, errors)

    assert not plan.blocked
    assert {p.paper_id: p.action for p in plan.papers} == {
        "eng-2022": "set", "eng-2023": "set", "eng-2024": "set", "eng-2025": "unchanged",
    }
    rows = {q.question_id: q for q in plan.questions}
    assert "esi-q1" not in rows  # the ESI paper is not English
    assert len(rows) == 28

    c = rows["2022-q1"]
    assert c.kind == "container" and c.tag_action == "-"
    assert c.meta_patch == {"serve": False,
                            "container_of": [f"2022-q{n}" for n in (301, 302, 303, 304)],
                            "word_limit": 620}

    o = rows["2023-q302"]
    assert o.kind == "essay_option"
    assert o.meta_patch == {"instruction": "Write an essay of about 600 – 620 words on this topic.",
                            "word_limit": 620}
    assert (o.tag_topic_id, o.tag_action) == (ESSAY, "insert")
    # Each year's options inherit their OWN year's Q1.
    assert rows["2024-q301"].meta_patch["word_limit"] == 400

    assert rows["2022-q2"].meta_patch == {"word_limit": 200}
    assert rows["2023-q2"].meta_patch == {"word_limit": 180}
    assert rows["2025-q2"].meta_patch == {}  # "one-third of its length" is no number
    assert (rows["2022-q2"].tag_topic_id, rows["2022-q2"].tag_action) == (PRECIS, "insert")

    rc = rows["2022-q3"]
    assert rc.meta_patch == {} and rc.meta_action == "unchanged"
    assert (rc.tag_topic_id, rc.tag_action) == (RC, "insert")
    # No text states marks: none is ever set.
    assert not any("marks" in q.meta_patch for q in plan.questions)


def test_format_plan_matches_the_table_shape():
    db = _seed()
    sb = SBStub(db)
    papers = fix.read_papers(sb, EXAM)
    questions = fix.read_descriptive(sb, [p["id"] for p in papers])
    topics, errors = fix.read_topics(sb)
    text = fix.format_plan(fix.build_plan(papers, questions, topics, {}, errors))
    lines = text.splitlines()

    assert lines[0] == "papers"
    assert lines[1].split() == ["paper_id", "year", "paper_code", "action"]
    assert "eng-2022  2022  NULL -> RBI-GB-2022-P2-ENG" in text
    head = next(line for line in lines if line.startswith("year"))
    assert head.split() == ["year", "q", "kind", "meta", "sets", "primary_tag", "tag", "question_id"]
    q1 = next(line for line in lines if line.endswith("2022-q1"))
    assert q1.split()[:6] == ["2022", "Q1", "container", "update", "serve=False", "container_of=[4]"]


# ── live ────────────────────────────────────────────────────────────────


def test_live_writes_the_plan_and_never_touches_review_state():
    db = _seed()
    code, _ = _run(db, "--live")
    assert code == 0

    c = _by_id(db, "pyq_questions", "2022-q1")
    assert c["metadata"]["serve"] is False
    assert c["metadata"]["container_of"] == [f"2022-q{n}" for n in (301, 302, 303, 304)]
    assert c["reviewer_status"] == "pending"  # D1: never changed

    o = _by_id(db, "pyq_questions", "2025-q304")
    assert o["metadata"]["instruction"] == "Write an essay of about 600-620 words on this topic."
    assert o["metadata"]["word_limit"] == 620

    tags = db["pyq_question_topic_tags"]
    assert len(tags) == 4 * 6  # options + précis + comprehension; no container tag
    assert {t["tag_role"] for t in tags} == {"primary"}
    assert {t["reviewer_status"] for t in tags} == {"pending"}
    assert not any(t["question_id"].endswith("-q1") for t in tags)

    codes = {p["id"]: p["paper_code"] for p in db["pyq_papers"]}
    assert codes["eng-2022"] == "RBI-GB-2022-P2-ENG"
    assert codes["eng-2025"] == "RBI-GB-2025-P2-ENG"
    assert codes["esi-2022"] is None
    assert codes["sebi-eng"] is None
    assert _by_id(db, "pyq_questions", "sebi-q1")["metadata"] == {}
    assert _by_id(db, "pyq_questions", "esi-q1")["metadata"] == {}


def test_a_second_live_run_is_a_no_op(capsys):
    db = _seed()
    assert _run(db, "--live")[0] == 0
    snapshot = copy.deepcopy(db)
    capsys.readouterr()

    code, sb = _run(db, "--live")
    out = capsys.readouterr().out
    assert code == 0
    assert sb.writes == []
    assert db == snapshot
    assert "metadata updated on 0, primary tags inserted 0, paper codes set 0" in out


def test_a_non_null_paper_code_is_kept():
    db = _seed()
    _by_id(db, "pyq_papers", "eng-2023")["paper_code"] = "RBI-GB-2023-P2-ENG-OLD"
    code, _ = _run(db, "--live")
    assert code == 0
    assert _by_id(db, "pyq_papers", "eng-2023")["paper_code"] == "RBI-GB-2023-P2-ENG-OLD"


def test_an_existing_tag_on_the_target_is_left_as_is():
    db = _seed()
    db["pyq_question_topic_tags"].append({
        "id": "t-1", "question_id": "2022-q2", "topic_id": PRECIS, "tag_role": "primary",
        "reviewer_status": "verified"})
    assert _run(db, "--live")[0] == 0
    mine = [t for t in db["pyq_question_topic_tags"] if t["question_id"] == "2022-q2"]
    assert len(mine) == 1 and mine[0]["reviewer_status"] == "verified"


# ── blocks ──────────────────────────────────────────────────────────────


def _blocked(db, capsys):
    code, sb = _run(db, "--live")
    out = capsys.readouterr().out
    assert code == 1
    assert sb.writes == []
    return out


def test_an_operator_edited_value_is_never_overwritten(capsys):
    db = _seed()
    _by_id(db, "pyq_questions", "2022-q2")["metadata"]["word_limit"] = 250
    assert "metadata.word_limit is 250; this script would set 200" in _blocked(db, capsys)


def test_a_primary_tag_on_another_topic_blocks(capsys):
    db = _seed()
    db["pyq_question_topic_tags"].append({
        "id": "t-x", "question_id": "2022-q3", "topic_id": "rc-inference", "tag_role": "primary",
        "reviewer_status": "pending"})
    assert "already has a primary tag on another topic: rc-inference" in _blocked(db, capsys)


def test_a_missing_target_topic_blocks(capsys):
    db = _seed()
    db["topics"] = [t for t in db["topics"] if t["id"] != PRECIS]
    assert "precis-writing (top level): found 0, need 1" in _blocked(db, capsys)


def test_a_non_english_number_is_skipped_not_blocked(capsys):
    db = _seed()
    db["pyq_questions"].append(_q("2022-q4", "eng-2022", 4, "Write a letter."))
    code, sb = _run(db)
    out = capsys.readouterr().out
    assert code == 0
    assert "unexpected question number" not in out
    assert "2022  Q4  pending" in out


def test_a_slot_row_whose_text_does_not_match_is_still_blocked(capsys):
    db = _seed()
    _by_id(db, "pyq_questions", "2023-q2")["question_text"] = "Write a letter to the editor."
    assert "Q2 does not say 'précis'" in _blocked(db, capsys)


def test_a_q1_that_is_not_an_essay_container_blocks_on_a_null_code_paper(capsys):
    db = _live_seed(years=(2022,))
    _by_id(db, "pyq_questions", "2022-q1")["question_text"] = "Write a letter to the editor."
    assert "Q1 is not an essay container" in _blocked(db, capsys)


def test_two_english_papers_for_one_year_block(capsys):
    db = _seed()
    db["pyq_papers"].append({"id": "eng-2022-dup", "exam_id": EXAM, "year": 2022,
                             "paper_code": "RBI-GB-2022-P2-ENG", "metadata": {}})
    assert "2 English papers for 2022" in _blocked(db, capsys)


# ── D4: a descriptive child of Reading Comprehension wins ──────────────


def test_comprehension_uses_rcs_descriptive_child_when_one_exists():
    db = _seed()
    db["topics"].append({"id": "rc-desc", "subject_id": SUBJ, "slug": "descriptive-comprehension",
                         "name": "Descriptive comprehension", "level": "microtopic",
                         "parent_topic_id": RC, "is_active": True})
    topics, errors = fix.read_topics(SBStub(db))
    assert not errors
    assert topics["comprehension"]["id"] == "rc-desc"


def test_ambiguous_sub_question_limits_leave_word_limit_unset_with_a_note():
    db = _seed()
    _by_id(db, "pyq_questions", "2024-q3")["question_text"] += (
        " (a) Answer in about 50 words. (b) Answer in about 100 words.")
    sb = SBStub(db)
    papers = fix.read_papers(sb, EXAM)
    plan = fix.build_plan(papers, fix.read_descriptive(sb, [p["id"] for p in papers]),
                          fix.read_topics(sb)[0], {})
    row = next(q for q in plan.questions if q.question_id == "2024-q3")
    assert not plan.blocked
    assert "word_limit" not in row.meta_patch
    assert row.notes and "word_limit left unset" in row.notes[0]


# ── DESC-RBI-1-FIX1: combined papers (X1, X2) and string limits (X3, X4) ──
#
# Built from the operator's live dry run of 2026-12-24:
#   * 2022-2024 are COMBINED papers: English Q1-3 + Q301-304 (pending) and the
#     ESI/FM Q4-Q15 (verified) on one paper row, paper_code NULL.
#   * 2025 is separate: RBI-GB-2025-P2-ENG holds only the English rows.
#   * The importer stored word_limit as strings: '~600' / '~180' (2022, 2023),
#     '600-620' / '180-200' (2024, 2025).

_LIVE_ESSAY = {
    2022: "Write an essay of about 600 words on any one of the following topics:",
    2023: "Write an essay in about 600 words on any one of the following topics:",
    2024: "Write an essay of about 600-620 words on any one of the following topics:",
    2025: "Write an essay of about 600-620 words on any one of the following topics:",
}
_LIVE_PRECIS = {
    2022: "Write a précis of the following passage in about 180 words. " + "Lorem ipsum. " * 400,
    2023: "Make a précis of the passage in about 180 words. " + "Lorem ipsum. " * 400,
    2024: "Write a précis of the following passage in 180-200 words. " + "Lorem ipsum. " * 400,
    2025: "Write a précis of the following passage in 180-200 words. " + "Lorem ipsum. " * 400,
}
_STORED_ESSAY = {2022: "~600", 2023: "~600", 2024: "600-620", 2025: "600-620"}
_STORED_PRECIS = {2022: "~180", 2023: "~180", 2024: "180-200", 2025: "180-200"}


def _live_seed(years=(2022, 2023, 2024, 2025)) -> dict:
    db = _seed()
    db["pyq_papers"] = [p for p in db["pyq_papers"] if not p["id"].startswith("eng-")]
    db["pyq_questions"] = [q for q in db["pyq_questions"] if not q["pyq_paper_id"].startswith("eng-")]
    for y in years:
        pid = f"p2-{y}"
        db["pyq_papers"].append({"id": pid, "exam_id": EXAM, "year": y, "metadata": {},
                                 "paper_code": "RBI-GB-2025-P2-ENG" if y == 2025 else None})
        db["pyq_questions"] += [
            _q(f"{y}-q1", pid, 1, _LIVE_ESSAY[y] + " (a) A (b) B (c) C (d) D",
               word_limit=_STORED_ESSAY[y]),
            _q(f"{y}-q2", pid, 2, _LIVE_PRECIS[y], word_limit=_STORED_PRECIS[y]),
            _q(f"{y}-q3", pid, 3, "Read the passage and answer. " + "Lorem. " * 400),
        ] + [
            _q(f"{y}-q{n}", pid, n, f"Essay option {n} of {y}", word_limit=_STORED_ESSAY[y])
            for n in OPTION_NOS
        ]
        if y != 2025:  # combined: the ESI/FM rows share the paper row
            db["pyq_questions"] += [
                _q(f"{y}-q{n}", pid, n, f"ESI/FM question {n} of {y} in about 200 words.",
                   status="verified", marks=15)
                for n in range(4, 16)
            ]
    return db


OPTION_NOS = fix.OPTION_NOS


def _plan(db):
    sb = SBStub(db)
    papers = fix.read_papers(sb, EXAM)
    questions = fix.read_descriptive(sb, [p["id"] for p in papers])
    topics, errors = fix.read_topics(sb)
    tags = fix.read_primary_tags(sb, [q["id"] for q in questions])
    return fix.build_plan(papers, questions, topics, tags, errors)


def test_combined_paper_skips_esi_fm_rows_and_plans_the_english_ones():
    plan = _plan(_live_seed())

    assert not plan.blocked, [q.reasons for q in plan.questions if q.reasons] + plan.errors
    planned = {q.question_id for q in plan.questions}
    assert planned == {f"{y}-q{n}" for y in (2022, 2023, 2024, 2025) for n in (1, 2, 3, *OPTION_NOS)}
    assert len(planned) == 28

    skipped = {(r.year, r.number, r.reviewer_status) for r in plan.skipped}
    assert skipped == {(y, n, "verified") for y in (2022, 2023, 2024) for n in range(4, 16)}
    assert len(plan.skipped) == 36


def test_combined_paper_keeps_paper_code_null_separate_2025_unchanged():
    plan = _plan(_live_seed())
    assert {p.paper_id: p.action for p in plan.papers} == {
        "p2-2022": "combined", "p2-2023": "combined", "p2-2024": "combined",
        "p2-2025": "unchanged",
    }
    text = fix.format_plan(plan)
    assert "p2-2022   2022  NULL" in text or "p2-2022  2022  NULL" in text
    assert text.count("combined paper — left NULL") == 3


def test_an_english_only_null_paper_still_gets_its_code():
    db = _live_seed(years=(2022,))
    db["pyq_questions"] = [q for q in db["pyq_questions"]
                           if q["question_number"] in fix.ENGLISH_SLOTS or q["pyq_paper_id"] != "p2-2022"]
    plan = _plan(db)
    assert {p.paper_id: p.action for p in plan.papers} == {"p2-2022": "set"}


def test_live_on_combined_papers_leaves_esi_fm_rows_and_paper_code_untouched():
    db = _live_seed()
    before = {q["id"]: copy.deepcopy(q) for q in db["pyq_questions"]}
    assert _run(db, "--live")[0] == 0

    for y in (2022, 2023, 2024):
        assert _by_id(db, "pyq_papers", f"p2-{y}")["paper_code"] is None
        for n in range(4, 16):
            assert _by_id(db, "pyq_questions", f"{y}-q{n}") == before[f"{y}-q{n}"]
    assert _by_id(db, "pyq_papers", "p2-2025")["paper_code"] == "RBI-GB-2025-P2-ENG"
    tagged = {t["question_id"] for t in db["pyq_question_topic_tags"]}
    assert not any(qid.endswith(tuple(f"-q{n}" for n in range(4, 16))) for qid in tagged)
    assert len(tagged) == 24


@pytest.mark.parametrize("qid, limit, text", [
    ("2022-q1", 600, "~600"),
    ("2022-q2", 180, "~180"),
    ("2023-q303", 600, "~600"),
    ("2024-q1", 620, "600-620"),
    ("2024-q2", 200, "180-200"),
    ("2025-q304", 620, "600-620"),
])
def test_string_limits_are_normalised_and_the_original_kept(qid, limit, text):
    row = next(q for q in _plan(_live_seed()).questions if q.question_id == qid)
    assert row.meta_patch["word_limit"] == limit
    assert row.meta_patch["word_limit_text"] == text
    assert not row.reasons


def test_essay_options_inherit_600_in_a_2022_shaped_paper():
    rows = {q.question_id: q for q in _plan(_live_seed(years=(2022,))).questions}
    for n in OPTION_NOS:
        assert rows[f"2022-q{n}"].meta_patch["word_limit"] == 600  # never 620
    # ...and they inherit it even with no stored value of their own.
    db = _live_seed(years=(2022,))
    for n in OPTION_NOS:
        _by_id(db, "pyq_questions", f"2022-q{n}")["metadata"] = {}
    rows = {q.question_id: q for q in _plan(db).questions}
    assert rows["2022-q301"].meta_patch == {
        "instruction": "Write an essay of about 600 words on this topic.", "word_limit": 600}


def test_a_stored_limit_with_another_bound_is_blocked(capsys):
    db = _live_seed(years=(2024,))
    _by_id(db, "pyq_questions", "2024-q1")["metadata"]["word_limit"] = "500"
    out = _blocked(db, capsys)
    assert "metadata.word_limit is '500' (bound 500); this script would set 620" in out


def test_an_unparseable_stored_limit_is_blocked(capsys):
    db = _live_seed(years=(2024,))
    _by_id(db, "pyq_questions", "2024-q2")["metadata"]["word_limit"] = "one-third"
    assert "'one-third', which does not parse as a limit" in _blocked(db, capsys)


def test_a_different_word_limit_text_is_blocked(capsys):
    db = _live_seed(years=(2024,))
    _by_id(db, "pyq_questions", "2024-q2")["metadata"]["word_limit_text"] = "180 to 200"
    assert "metadata.word_limit_text is '180 to 200'" in _blocked(db, capsys)


def test_an_equal_integer_limit_is_unchanged():
    db = _live_seed(years=(2024,))
    _by_id(db, "pyq_questions", "2024-q2")["metadata"]["word_limit"] = 200
    row = next(q for q in _plan(db).questions if q.question_id == "2024-q2")
    assert "word_limit" not in row.meta_patch and "word_limit_text" not in row.meta_patch
    assert not row.reasons


@pytest.mark.parametrize("raw, bound", [
    ("~600", 600), ("~180", 180), ("600-620", 620), ("180-200", 200), ("180 – 200", 200),
    ("about 180", 180), ("600 words", 600), ("600", 600),
    ("one-third", None), ("", None), ("600-620 words, or less", None), (600, None),
])
def test_parse_stored_limit(raw, bound):
    assert fix.parse_stored_limit(raw) == bound


def test_a_rerun_after_live_on_combined_papers_is_all_unchanged(capsys):
    db = _live_seed()
    assert _run(db, "--live")[0] == 0
    assert _by_id(db, "pyq_questions", "2022-q1")["metadata"]["word_limit"] == 600
    assert _by_id(db, "pyq_questions", "2022-q1")["metadata"]["word_limit_text"] == "~600"
    snapshot = copy.deepcopy(db)
    capsys.readouterr()

    code, sb = _run(db, "--live")
    out = capsys.readouterr().out
    assert code == 0
    assert sb.writes == []
    assert db == snapshot
    plan = _plan(db)
    assert {q.meta_action for q in plan.questions} == {"unchanged"}
    assert {q.tag_action for q in plan.questions} <= {"unchanged", "-"}
    assert "metadata updated on 0, primary tags inserted 0, paper codes set 0" in out
