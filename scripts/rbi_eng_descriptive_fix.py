#!/usr/bin/env python3
r"""Make RBI Grade B Phase II English descriptive practisable (DESC-RBI-1, GAP-17). Dry run by default.

The 2022-2025 English papers hold 28 descriptive rows, all pending, none tagged.
Each year has one shape:

  Q1        essay CONTAINER: "Write an essay ... on any one of the following
            topics", then the options listed inline
  Q2        précis: the passage inline, the word limit in the text
  Q3        comprehension: the passage and sub-questions inline
  Q301-304  the essay options, split out of Q1 as short prompts

WHAT IT PLANS (locked decisions D1-D5)
--------------------------------------
D1  Q1 gets ``metadata.serve = false`` and ``metadata.container_of = [ids of
    Q301-Q304]``. The descriptive surface drops ``serve = false`` rows from the
    catalogue and the question list. The row is kept and its reviewer_status
    is never touched.
D2  Q301-Q304 get ``metadata.instruction``: the instruction sentence of their
    year's Q1 with "any one of the following topics" read as "this topic".
D3  ``metadata.word_limit`` is the upper bound of a limit STATED in the text
    ("600-620 words" -> 620, "about 180 words" -> 180). Essay options inherit
    their year's Q1 limit (after normalisation, below: '~600' stays 600, it
    is not widened to 620). No stated limit -> the key is left alone.
    ``marks`` is set only where the question's own text states them. A text
    that states several DIFFERENT limits or marks (a comprehension with one per
    sub-question) leaves the key unset and the plan says so as a note.
D4  One PRIMARY topic tag per practisable row, ``reviewer_status='pending'``,
    ``tagging_source='rule'``:
      essay option  -> English Language / "Essay Writing"   (slug essay-writing)
      précis        -> English Language / "Précis Writing"  (slug precis-writing)
      comprehension -> "Reading Comprehension" (66666666-...-665), or its single
                       child whose slug or name says "descriptive", if one exists
    The container gets no tag: it is not served. The operator verifies tags
    in review; this script never does.
D5  ``paper_code = RBI-GB-<year>-P2-ENG`` on an English paper, only where it
    is NULL and only when EVERY descriptive row on the paper is in an English
    slot. A combined paper (2022-2024: English Q1-3/Q301-304 plus ESI/FM
    Q4-Q15 on one paper row) keeps paper_code NULL; the plan says
    "combined paper — left NULL".

WHICH ROWS (selected by slot, not by paper)
-------------------------------------------
``exams.slug = 'rbi-grade-b'``. A paper carries English rows when its
paper_code is ``RBI-GB-<year>-P2-ENG``, or, when paper_code is NULL, when its
descriptive rows carry the English shape: a Q1 essay container or a Q2
précis. On such a paper the English rows are the descriptive rows in the
English SLOTS: Q1 (essay container), Q2 (précis), Q3 (comprehension) and
Q301-Q304 (essay options). A row in an English slot whose text does not match
the slot is blocked. Every other question number on that paper (the ESI and
FM questions of a combined paper) is SKIPPED: listed in the plan's
"skipped (not English)" section with its year, number and reviewer_status,
and never read for writing or written. Two English papers for one year is
blocked, not guessed between.

WORD-LIMIT NORMALISATION
------------------------
The importer stored some limits as strings ('~600', '600-620', '180-200').
The surface reads ``word_limit`` as an integer, so a string shows no limit.
When the stored value is a string whose upper bound equals the limit this
script derived (from the text, or inherited from Q1), the integer is written
and the original string is kept in ``metadata.word_limit_text``. A stored
value that parses to a DIFFERENT bound, or does not parse, is blocked. A
stored integer equal to the derived limit is unchanged.

BLOCKED (nothing is written if any row is blocked)
--------------------------------------------------
* a target topic is missing, or the comprehension child is ambiguous
* a row in an English slot whose text does not match the slot (Q1 not an
  essay container, Q2 not a précis)
* a metadata key this script would set already holds a DIFFERENT value
  (an operator's edit is never overwritten); for ``word_limit`` a different
  BOUND, or an unparseable value; for ``word_limit_text`` a different string
* the question already has a primary tag on a different topic

WHAT IT NEVER DOES
------------------
Change any reviewer_status, delete a row, verify a tag, guess marks, overwrite
a non-NULL paper_code, code a combined paper as English, or touch another
exam, a non-English paper, or a non-English row of a combined paper.

    export NEXT_PUBLIC_SUPABASE_URL=... SUPABASE_SERVICE_ROLE_KEY=...
    python scripts/rbi_eng_descriptive_fix.py          # dry run (reads only)
    python scripts/rbi_eng_descriptive_fix.py --live   # write

Re-running after --live plans every row ``unchanged``. Exit code 0 = plan clean
(and written with --live), 1 = a blocked row or a write error, 2 = environment
error.
"""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app" / "backend"))

EXAM_SLUG = "rbi-grade-b"
QUESTION_TYPE = "descriptive"
SUBJECT_SLUG = "english-language"
ESSAY_TOPIC_SLUG = "essay-writing"
PRECIS_TOPIC_SLUG = "precis-writing"
RC_TOPIC_ID = "66666666-6666-6666-6666-666666666665"
TAG_UNIQUE = "question_id,topic_id,tag_role"  # migration 032:107
PAGE = 1000
CHUNK = 200

CONTAINER_NO = 1
PRECIS_NO = 2
COMPREHENSION_NO = 3
OPTION_NOS = (301, 302, 303, 304)
ENGLISH_SLOTS = frozenset({CONTAINER_NO, PRECIS_NO, COMPREHENSION_NO, *OPTION_NOS})

PAPER_CODE_RE = re.compile(r"^RBI-GB-(\d{4})-P2-ENG$")

# ── parsers (pure, deterministic) ───────────────────────────────────────────

_DASH = r"(?:-|–|—|to)"
_NUM = r"(\d{2,4})"
#: "600-620 words", "600 – 620 words", "180 to 200 words", "about 180 words",
#: "200-word", "250 words". The upper bound is the limit.
WORD_LIMIT_RE = re.compile(
    rf"(?<![\d.]){_NUM}(?:\s*{_DASH}\s*{_NUM})?\s*-?\s*words?\b",
    re.IGNORECASE,
)
#: "(30 marks)", "30 Marks", "Marks: 30", "marks - 30".
MARKS_RE = re.compile(
    r"(?<![\d.])(\d{1,3})\s*marks?\b|\bmarks?\s*[:\-–]\s*(\d{1,3})\b",
    re.IGNORECASE,
)
ESSAY_CONTAINER_RE = re.compile(r"\bwrite\s+an\s+essay\b", re.IGNORECASE)
ANY_ONE_RE = re.compile(
    r"\bany\s+one\s+of\s+the\s+following(?:\s+(?:topics?|subjects?))?", re.IGNORECASE
)
PRECIS_RE = re.compile(r"\bpr[eé]cis\b", re.IGNORECASE)


class Ambiguous(ValueError):
    """The text states two different values for one field."""


def _single(values: list[int], what: str) -> int | None:
    distinct = sorted(set(values))
    if not distinct:
        return None
    if len(distinct) > 1:
        raise Ambiguous(f"{what}: the text states {distinct}")
    return distinct[0]


def parse_word_limit(text: str | None) -> int | None:
    """Upper bound of the word limit the text states; ``None`` if it states none.

    Every phrase is read; if they disagree the text is ambiguous and the caller
    blocks rather than picks one.
    """
    uppers = []
    for m in WORD_LIMIT_RE.finditer(text or ""):
        lo, hi = int(m.group(1)), m.group(2)
        uppers.append(max(lo, int(hi)) if hi else lo)
    return _single(uppers, "word limit")


#: A stored limit as the importer wrote it: "~600", "600-620", "180 – 200",
#: "about 180", "600 words". Nothing else on the line.
STORED_LIMIT_RE = re.compile(
    rf"^\s*(?:~|about|approx\.?|approximately|c\.)?\s*{_NUM}"
    rf"(?:\s*{_DASH}\s*{_NUM})?\s*(?:words?)?\s*$",
    re.IGNORECASE,
)


def parse_stored_limit(value: Any) -> int | None:
    """Upper bound of a stored ``word_limit`` string; ``None`` if it does not parse."""
    if not isinstance(value, str):
        return None
    m = STORED_LIMIT_RE.match(value)
    if not m:
        return None
    lo, hi = int(m.group(1)), m.group(2)
    return max(lo, int(hi)) if hi else lo


def parse_marks(text: str | None) -> int | None:
    """Marks the text states, ``None`` if it states none. Never inferred."""
    vals = [int(m.group(1) or m.group(2)) for m in MARKS_RE.finditer(text or "")]
    return _single(vals, "marks")


def parse_instruction(container_text: str | None) -> str | None:
    """The essay instruction of a Q1 container, rewritten for one option.

    "Write an essay of about 600-620 words on any one of the following topics:"
    -> "Write an essay of about 600-620 words on this topic."
    ``None`` when the container has no "write an essay ... any one of the
    following" sentence.
    """
    text = container_text or ""
    start = ESSAY_CONTAINER_RE.search(text)
    if not start:
        return None
    tail = text[start.start():]
    any_one = ANY_ONE_RE.search(tail)
    if not any_one:
        return None
    sentence = tail[: any_one.start()] + "this topic"
    sentence = re.sub(r"\s+", " ", sentence).strip()
    return sentence[0].upper() + sentence[1:] + "."


def is_essay_container(text: str | None) -> bool:
    return bool(ESSAY_CONTAINER_RE.search(text or "")) and bool(ANY_ONE_RE.search(text or ""))


def is_precis(text: str | None) -> bool:
    return bool(PRECIS_RE.search(text or ""))


# ── plan model ──────────────────────────────────────────────────────────────


class FixError(Exception):
    """Operator-facing failure: missing credentials or an unreadable exam."""


@dataclass
class QuestionPlan:
    question_id: str
    paper_id: str
    year: int | None
    number: int | None
    kind: str = "?"  # container | essay_option | precis | comprehension
    meta_patch: dict[str, Any] = field(default_factory=dict)
    meta_action: str = "unchanged"  # update | unchanged | blocked
    tag_topic: str | None = None  # label for the table
    tag_topic_id: str | None = None
    tag_action: str = "-"  # insert | unchanged | - | blocked
    reasons: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def blocked(self) -> bool:
        return bool(self.reasons)

    def block(self, reason: str) -> None:
        self.reasons.append(reason)


@dataclass
class PaperPlan:
    paper_id: str
    year: int | None
    current_code: str | None
    target_code: str | None
    action: str = "unchanged"  # set | unchanged | kept | combined | blocked
    reasons: list[str] = field(default_factory=list)


@dataclass
class SkippedRow:
    """A descriptive row on an English-bearing paper that is not in an English slot."""
    question_id: str
    paper_id: str
    year: int | None
    number: int | None
    reviewer_status: str | None


@dataclass
class Plan:
    papers: list[PaperPlan] = field(default_factory=list)
    questions: list[QuestionPlan] = field(default_factory=list)
    skipped: list[SkippedRow] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)  # plan-wide blocks

    @property
    def blocked(self) -> bool:
        return bool(self.errors) or any(q.blocked for q in self.questions) or any(
            p.reasons for p in self.papers
        )


# ── reads ───────────────────────────────────────────────────────────────────


def _rows(res: Any) -> list[dict]:
    return [r for r in (getattr(res, "data", None) or []) if isinstance(r, dict)]


def _chunks(values: list[str], n: int = CHUNK):
    for i in range(0, len(values), n):
        yield values[i : i + n]


def _paged(build) -> list[dict]:
    out: list[dict] = []
    start = 0
    while True:
        page = _rows(build(start, start + PAGE - 1))
        out.extend(page)
        if len(page) < PAGE:
            return out
        start += PAGE


def _meta(row: dict | None) -> dict:
    raw = (row or {}).get("metadata")
    return raw if isinstance(raw, dict) else {}


def read_exam_id(sb: Any) -> str:
    rows = _rows(sb.table("exams").select("id,slug").eq("slug", EXAM_SLUG).limit(1).execute())
    if not rows:
        raise FixError(f"exam {EXAM_SLUG!r} not found")
    return str(rows[0]["id"])


def read_papers(sb: Any, exam_id: str) -> list[dict]:
    return _paged(lambda a, b: (
        sb.table("pyq_papers").select("id,exam_id,year,paper_code,metadata")
        .eq("exam_id", exam_id).order("id").range(a, b).execute()
    ))


def read_descriptive(sb: Any, paper_ids: list[str]) -> list[dict]:
    out: list[dict] = []
    for chunk in _chunks(paper_ids):
        out.extend(_paged(lambda a, b, ids=chunk: (
            sb.table("pyq_questions")
            .select("id,pyq_paper_id,question_number,question_text,question_type,reviewer_status,metadata")
            .in_("pyq_paper_id", ids).eq("question_type", QUESTION_TYPE)
            .order("id").range(a, b).execute()
        )))
    return out


def read_topics(sb: Any) -> tuple[dict[str, dict | None], list[str]]:
    """{'essay', 'precis', 'comprehension'} -> topic row, plus plan-wide errors."""
    errors: list[str] = []
    subj = _rows(sb.table("subjects").select("id,slug").eq("slug", SUBJECT_SLUG).limit(1).execute())
    found: dict[str, dict | None] = {"essay": None, "precis": None, "comprehension": None}
    if not subj:
        errors.append(f"subject {SUBJECT_SLUG!r} not found")
    else:
        sid = str(subj[0]["id"])
        roots = _rows(
            sb.table("topics").select("id,slug,name,level,parent_topic_id,subject_id,is_active")
            .eq("subject_id", sid).in_("slug", [ESSAY_TOPIC_SLUG, PRECIS_TOPIC_SLUG]).execute()
        )
        for key, slug in (("essay", ESSAY_TOPIC_SLUG), ("precis", PRECIS_TOPIC_SLUG)):
            hits = [t for t in roots if t.get("slug") == slug and not t.get("parent_topic_id")]
            if len(hits) != 1:
                errors.append(f"topic {SUBJECT_SLUG}/{slug} (top level): found {len(hits)}, need 1")
            else:
                found[key] = hits[0]

    rc = _rows(sb.table("topics").select("id,slug,name,level,parent_topic_id,subject_id,is_active")
               .eq("id", RC_TOPIC_ID).limit(1).execute())
    if not rc:
        errors.append(f"Reading Comprehension topic {RC_TOPIC_ID} not found")
    else:
        kids = _rows(sb.table("topics").select("id,slug,name,level,parent_topic_id,is_active")
                     .eq("parent_topic_id", RC_TOPIC_ID).execute())
        desc = [k for k in kids
                if "descriptive" in f"{k.get('slug') or ''} {k.get('name') or ''}".lower()]
        if len(desc) > 1:
            errors.append(
                "Reading Comprehension has several descriptive children: "
                + ", ".join(sorted(str(k["id"]) for k in desc))
            )
        else:
            found["comprehension"] = desc[0] if desc else rc[0]
    return found, errors


def read_primary_tags(sb: Any, question_ids: list[str]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for chunk in _chunks(question_ids):
        for t in _rows(sb.table("pyq_question_topic_tags")
                       .select("id,question_id,topic_id,tag_role,reviewer_status")
                       .in_("question_id", chunk).eq("tag_role", "primary").execute()):
            out.setdefault(str(t["question_id"]), []).append(t)
    return out


# ── plan ────────────────────────────────────────────────────────────────────


def english_papers(papers: list[dict], questions: list[dict]) -> tuple[list[dict], list[str]]:
    """The English Phase II papers, one per year; plan-wide errors otherwise."""
    by_paper: dict[str, dict[int, dict]] = {}
    for q in questions:
        n = q.get("question_number")
        if isinstance(n, int):
            by_paper.setdefault(str(q["pyq_paper_id"]), {})[n] = q

    chosen: list[dict] = []
    for p in papers:
        code = p.get("paper_code")
        if isinstance(code, str) and code.strip():
            if PAPER_CODE_RE.match(code.strip()):
                chosen.append(p)
            continue
        rows = by_paper.get(str(p["id"]), {})
        q1, q2 = rows.get(CONTAINER_NO), rows.get(PRECIS_NO)
        # Either slot's shape marks the paper as English-bearing, so a row in
        # the OTHER slot whose text does not match is blocked, not silently
        # dropped with its whole paper.
        if (q1 and is_essay_container(q1.get("question_text"))) or (
            q2 and is_precis(q2.get("question_text"))
        ):
            chosen.append(p)

    errors: list[str] = []
    years: dict[Any, list[str]] = {}
    for p in chosen:
        years.setdefault(p.get("year"), []).append(str(p["id"]))
    for y, ids in sorted(years.items(), key=lambda kv: (kv[0] is None, kv[0] or 0)):
        if y is None:
            errors.append(f"English paper(s) without a year: {', '.join(sorted(ids))}")
        elif len(ids) > 1:
            errors.append(f"{len(ids)} English papers for {y}: {', '.join(sorted(ids))}")
    return sorted(chosen, key=lambda p: (p.get("year") or 0, str(p["id"]))), errors


def _word_limit_patch(q: QuestionPlan, current: dict, target: int) -> dict[str, Any]:
    """X3: the keys to write for a derived limit ``target``; block on a conflict.

    absent / null            -> word_limit = target
    integer == target        -> nothing (unchanged)
    string whose bound == target
                             -> word_limit = target, word_limit_text = the string
                                (unless word_limit_text already holds another)
    anything else            -> blocked
    """
    have = current.get("word_limit")
    if have is None:
        return {"word_limit": target}
    if isinstance(have, int) and not isinstance(have, bool):
        if have != target:
            q.block(f"metadata.word_limit is {have!r}; this script would set {target!r}")
        return {}
    if isinstance(have, str):
        bound = parse_stored_limit(have)
        if bound is None:
            q.block(f"metadata.word_limit is {have!r}, which does not parse as a limit")
            return {}
        if bound != target:
            q.block(f"metadata.word_limit is {have!r} (bound {bound}); this script would set {target!r}")
            return {}
        patch: dict[str, Any] = {"word_limit": target}
        kept = current.get("word_limit_text")
        if kept is None:
            patch["word_limit_text"] = have
        elif kept != have:
            q.block(f"metadata.word_limit_text is {kept!r}; normalising {have!r} would set it to {have!r}")
            return {}
        return patch
    q.block(f"metadata.word_limit is {have!r} ({type(have).__name__}); expected an integer or a string")
    return {}


def _merge(q: QuestionPlan, current: dict, wanted: dict) -> None:
    """Set ``q.meta_patch`` to the keys that change; block on a conflicting value."""
    patch: dict[str, Any] = {}
    for key, value in wanted.items():
        if key == "word_limit":
            patch.update(_word_limit_patch(q, current, value))
            continue
        if key not in current or current[key] is None:
            patch[key] = value
        elif current[key] != value:
            q.block(f"metadata.{key} is {current[key]!r}; this script would set {value!r}")
    q.meta_patch = patch
    q.meta_action = "update" if patch else "unchanged"


def build_plan(
    papers: list[dict],
    questions: list[dict],
    topics: dict[str, dict | None],
    tags: dict[str, list[dict]],
    plan_errors: list[str] | None = None,
) -> Plan:
    plan = Plan(errors=list(plan_errors or []))
    eng, errs = english_papers(papers, questions)
    plan.errors.extend(errs)
    if not eng:
        plan.errors.append("no RBI Grade B Phase II English paper found")

    for p in eng:
        year = p.get("year")
        target = f"RBI-GB-{year}-P2-ENG" if isinstance(year, int) else None
        cur = p.get("paper_code")
        pp = PaperPlan(str(p["id"]), year, cur, target)
        on_paper = [q for q in questions if str(q["pyq_paper_id"]) == str(p["id"])]
        combined = any(q.get("question_number") not in ENGLISH_SLOTS for q in on_paper)
        if target is None:
            pp.action = "blocked"
            pp.reasons.append("paper has no year")
        elif cur is None or (isinstance(cur, str) and not cur.strip()):
            # X2: an English code only on an English-only paper.
            pp.action = "combined" if combined else "set"
        elif cur == target:
            pp.action = "unchanged"
        else:
            pp.action = "kept"  # D5: only where NULL
        plan.papers.append(pp)

        ordered = sorted(
            on_paper,
            key=lambda q: (q.get("question_number") is None, q.get("question_number") or 0),
        )
        # X1: English rows by slot; anything else on the paper is skipped, untouched.
        rows = [q for q in ordered if q.get("question_number") in ENGLISH_SLOTS]
        plan.skipped += [
            SkippedRow(str(q["id"]), str(p["id"]), year, q.get("question_number"),
                       q.get("reviewer_status"))
            for q in ordered if q.get("question_number") not in ENGLISH_SLOTS
        ]
        by_no = {q.get("question_number"): q for q in rows}
        container = by_no.get(CONTAINER_NO)
        options = [by_no[n] for n in OPTION_NOS if n in by_no]

        instruction = None
        container_limit = None
        if container is not None:
            instruction = parse_instruction(container.get("question_text"))
            try:
                container_limit = parse_word_limit(container.get("question_text"))
            except Ambiguous:
                container_limit = None  # the container's own row notes it

        for q in rows:
            n = q.get("question_number")
            text = q.get("question_text") or ""
            qp = QuestionPlan(str(q["id"]), str(p["id"]), year, n)
            plan.questions.append(qp)
            wanted: dict[str, Any] = {}
            topic: dict | None = None

            if n == CONTAINER_NO:
                qp.kind = "container"
                if not is_essay_container(text):
                    qp.block("Q1 is not an essay container ('write an essay ... any one of the following')")
                if not options:
                    qp.block("Q1 has no split options (Q301-Q304) on this paper")
                wanted["serve"] = False
                wanted["container_of"] = [str(o["id"]) for o in options]
            elif n in OPTION_NOS:
                qp.kind = "essay_option"
                topic = topics.get("essay")
                if container is None:
                    qp.block("essay option without a Q1 container on this paper")
                elif instruction is None:
                    qp.block("Q1 has no 'write an essay ... any one of the following' instruction")
                else:
                    wanted["instruction"] = instruction
                if container_limit is not None:
                    wanted["word_limit"] = container_limit
            elif n == PRECIS_NO:
                qp.kind = "precis"
                topic = topics.get("precis")
                if not is_precis(text):
                    qp.block("Q2 does not say 'précis'")
            elif n == COMPREHENSION_NO:
                qp.kind = "comprehension"
                topic = topics.get("comprehension")

            if qp.kind != "essay_option":
                try:
                    limit = parse_word_limit(text)
                except Ambiguous as exc:
                    qp.notes.append(f"{exc}; word_limit left unset")
                    limit = None
                if limit is not None:
                    wanted["word_limit"] = limit
            try:
                marks = parse_marks(text)
            except Ambiguous as exc:
                qp.notes.append(f"{exc}; marks left unset")
                marks = None
            if marks is not None:
                wanted["marks"] = marks
                wanted["marks_source"] = "printed"

            _merge(qp, _meta(q), wanted)

            if qp.kind in ("essay_option", "precis", "comprehension"):
                if topic is None:
                    qp.tag_action = "blocked"
                    qp.block(f"target topic for {qp.kind} not resolved")
                else:
                    qp.tag_topic = str(topic.get("name") or topic.get("slug") or topic["id"])
                    qp.tag_topic_id = str(topic["id"])
                    existing = tags.get(qp.question_id, [])
                    same = [t for t in existing if str(t.get("topic_id")) == qp.tag_topic_id]
                    other = [t for t in existing if str(t.get("topic_id")) != qp.tag_topic_id]
                    if other:
                        qp.tag_action = "blocked"
                        qp.block(
                            "already has a primary tag on another topic: "
                            + ", ".join(sorted(str(t.get("topic_id")) for t in other))
                        )
                    elif same:
                        qp.tag_action = "unchanged"
                    else:
                        qp.tag_action = "insert"
            if qp.blocked:
                qp.meta_action = "blocked"
    return plan


# ── write ───────────────────────────────────────────────────────────────────


def write_plan(sb: Any, plan: Plan, questions: list[dict]) -> list[str]:
    if plan.blocked:
        raise FixError("refusing to write: the plan has blocked rows")
    current = {str(q["id"]): _meta(q) for q in questions}
    errors: list[str] = []
    for pp in plan.papers:
        if pp.action == "set":
            got = _rows(sb.table("pyq_papers").update({"paper_code": pp.target_code})
                        .eq("id", pp.paper_id).is_("paper_code", None).execute())
            if not got:
                errors.append(f"paper {pp.paper_id}: paper_code update matched no row")
    for qp in plan.questions:
        if qp.meta_action == "update":
            merged = {**current.get(qp.question_id, {}), **qp.meta_patch}
            got = _rows(sb.table("pyq_questions").update({"metadata": merged})
                        .eq("id", qp.question_id).execute())
            if not got:
                errors.append(f"question {qp.question_id}: metadata update matched no row")
        if qp.tag_action == "insert":
            # ignore_duplicates: a tag that appeared since the plan (possibly
            # already reviewed) is left exactly as it is.
            sb.table("pyq_question_topic_tags").upsert(
                {
                    "question_id": qp.question_id,
                    "topic_id": qp.tag_topic_id,
                    "tag_role": "primary",
                    "reviewer_status": "pending",
                    "tagging_source": "rule",
                    "metadata": {"source": "desc-rbi-1"},
                },
                on_conflict=TAG_UNIQUE,
                ignore_duplicates=True,
            ).execute()
    return errors


# ── reporting ───────────────────────────────────────────────────────────────


def _fmt_patch(patch: dict[str, Any]) -> str:
    if not patch:
        return "-"
    parts = []
    for k, v in patch.items():
        if k == "container_of":
            parts.append(f"container_of=[{len(v)}]")
        elif k == "instruction":
            parts.append("instruction")
        else:
            parts.append(f"{k}={v}")
    return " ".join(parts)


def _table(cols: tuple[str, ...], rows: list[list[str]]) -> list[str]:
    widths = [max([len(c)] + [len(r[i]) for r in rows]) for i, c in enumerate(cols)]
    line = lambda vals: "  ".join(v.ljust(w) for v, w in zip(vals, widths)).rstrip()  # noqa: E731
    return [line(list(cols)), line(["-" * w for w in widths])] + [line(r) for r in rows]


def format_plan(plan: Plan) -> str:
    out = ["papers"]
    out += _table(
        ("paper_id", "year", "paper_code", "action"),
        [[p.paper_id, str(p.year),
          "NULL" if p.action == "combined" else f"{p.current_code or 'NULL'} -> {p.target_code}",
          "combined paper — left NULL" if p.action == "combined" else p.action]
         for p in plan.papers],
    )
    out.append("")
    out.append("questions")
    rows, notes = [], []
    for q in plan.questions:
        rows.append([
            str(q.year), f"Q{q.number}", q.kind, q.meta_action, _fmt_patch(q.meta_patch),
            q.tag_topic or "-", q.tag_action, q.question_id,
        ])
        notes.append([f"    blocked: {r}" for r in q.reasons] + [f"    note: {n}" for n in q.notes])
    table = _table(("year", "q", "kind", "meta", "sets", "primary_tag", "tag", "question_id"), rows)
    out += table[:2]
    for line, reasons in zip(table[2:], notes):
        out.append(line)
        out += reasons
    out.append("")
    out.append("skipped (not English)")
    if plan.skipped:
        out += _table(
            ("year", "q", "reviewer_status", "question_id"),
            [[str(r.year), f"Q{r.number}", str(r.reviewer_status), r.question_id]
             for r in plan.skipped],
        )
    else:
        out.append("(none)")
    for e in plan.errors:
        out.append(f"BLOCKED: {e}")
    for p in plan.papers:
        out += [f"BLOCKED: paper {p.paper_id}: {r}" for r in p.reasons]
    return "\n".join(out)


# ── entry point ─────────────────────────────────────────────────────────────


def _admin_client() -> Any:
    try:
        from app.db.supabase_client import get_supabase_admin

        return get_supabase_admin()
    except Exception as exc:  # noqa: BLE001
        raise FixError(
            f"no Supabase admin client: {exc}\n"
            "set NEXT_PUBLIC_SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY"
        ) from exc


def run(args: argparse.Namespace, supabase: Any = None) -> int:
    live = bool(args.live)
    print(f"=== rbi_eng_descriptive_fix — {'LIVE' if live else 'DRY RUN'} ===")
    sb = supabase if supabase is not None else _admin_client()
    exam_id = read_exam_id(sb)
    papers = read_papers(sb, exam_id)
    questions = read_descriptive(sb, [str(p["id"]) for p in papers])
    topics, topic_errors = read_topics(sb)
    eng, _ = english_papers(papers, questions)
    eng_ids = {str(p["id"]) for p in eng}
    eng_questions = [q for q in questions if str(q["pyq_paper_id"]) in eng_ids]
    tags = read_primary_tags(sb, [str(q["id"]) for q in eng_questions])
    plan = build_plan(papers, questions, topics, tags, topic_errors)
    print(format_plan(plan))

    if plan.blocked:
        print("\nBlocked. Nothing was written.")
        return 1
    if not live:
        print("\nDRY RUN — nothing was written. Re-run with --live to write.")
        return 0
    errors = write_plan(sb, plan, eng_questions)
    for e in errors:
        print(f"  ERROR   {e}")
    n_meta = sum(1 for q in plan.questions if q.meta_action == "update")
    n_tag = sum(1 for q in plan.questions if q.tag_action == "insert")
    n_code = sum(1 for p in plan.papers if p.action == "set")
    print(f"\nLIVE — metadata updated on {n_meta}, primary tags inserted {n_tag}, "
          f"paper codes set {n_code}. Tags are pending; verify them in review.")
    return 1 if errors else 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="RBI Grade B Phase II English descriptive: containers, instructions, "
                    "word limits, primary tags, paper codes. Dry run by default.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("--live", action="store_true", help="write (default: dry run, reads only)")
    return p


def main(argv: list[str] | None = None, supabase: Any = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return run(args, supabase=supabase)
    except FixError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
