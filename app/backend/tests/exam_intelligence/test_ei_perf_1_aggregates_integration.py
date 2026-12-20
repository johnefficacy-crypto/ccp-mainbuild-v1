"""Migration 326 (EI-PERF-1) aggregates == the Python helpers they replace.

Builds one fixture in a fresh Postgres database (``EWP_PG_DSN``) — several
subjects (one inactive), topics (one inactive), locked and unlocked coverage,
verified / pending / thematic / retired / question-less papers across more
than one 250-paper chunk, questions with canonical, alias, blank and unknown
difficulties, and primary / secondary / pending / ambiguous / duplicate tags —
then runs each new SQL function and the old Python helper on the same rows
(the helper reads them through ``SBStub``) and requires equal output:

* ``exam_intel_locked_coverage_count`` == ``len(locked_topic_coverage_summary)``
* ``verified_pyq_topic_counts_agg``    == ``verified_pyq_topic_counts``
* ``verified_pyq_papers_agg``          == ``verified_pyq_papers``
* ``difficulty_heatmap_agg``           == ``difficulty_heatmap`` (row order too)

Skips when no database is configured.
"""
from __future__ import annotations

import json
import os
import random
import shutil
import subprocess
import uuid
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pytest

from app.exam_intelligence import coverage, pyq_papers
from tests.persona_questions._stub import SBStub

_DSN = os.environ.get("EWP_PG_DSN")
_PSQL = shutil.which("psql")
_MIGRATIONS = Path(__file__).parents[3] / "supabase" / "migrations"
_DB = "ei_perf1_it"

pytestmark = [pytest.mark.shared_postgres, pytest.mark.skipif(
    not (_DSN and _PSQL),
    reason="set EWP_PG_DSN to a disposable Postgres superuser DB (and have psql) to run",
)]

# Only the columns the functions and the helpers read, with production types.
_STUB = r"""
do $$ begin create role anon login; exception when duplicate_object then null; end $$;
do $$ begin create role authenticated login; exception when duplicate_object then null; end $$;
do $$ begin create role service_role login bypassrls; exception when duplicate_object then null; end $$;
create table public.exams (id uuid primary key, slug text unique, name text, exam_type text, is_active boolean default true);
create table public.subjects (id uuid primary key, slug text not null unique, name text not null, is_active boolean not null default true);
create table public.topics (id uuid primary key, subject_id uuid not null references public.subjects(id), slug text not null,
  name text not null, level text not null default 'topic', is_active boolean not null default true, parent_topic_id uuid);
create table public.exam_phases (id uuid primary key, exam_id uuid not null references public.exams(id), phase_name text not null,
  phase_slug text not null, phase_order int, stream_id uuid);
create table public.exam_streams (id uuid primary key, name text);
create table public.exam_topic_coverage (id uuid primary key, exam_id uuid not null references public.exams(id),
  exam_phase_id uuid, topic_id uuid not null references public.topics(id), exam_priority_score numeric(5,2) not null default 0,
  source_basis text not null default 'manual', is_high_yield boolean default false, confidence_score numeric,
  reviewer_status text not null default 'draft');
create table public.pyq_papers (id uuid primary key, exam_id uuid not null references public.exams(id), exam_cycle_id uuid,
  exam_phase_id uuid references public.exam_phases(id), year integer, paper_date date, shift text, paper_code text,
  source_url text, source_type text not null default 'unknown', trust_status text not null default 'pending',
  metadata jsonb not null default '{}'::jsonb);
create table public.pyq_questions (id uuid primary key, pyq_paper_id uuid not null references public.pyq_papers(id),
  observed_difficulty text, reviewer_status text not null default 'pending');
create table public.pyq_question_topic_tags (id uuid primary key, question_id uuid not null references public.pyq_questions(id),
  topic_id uuid not null references public.topics(id), tag_role text not null default 'primary',
  reviewer_status text not null default 'pending');
"""

_NS = uuid.UUID("5d2f0c1e-0000-4000-8000-00000000e1f1")


def _id(*parts: object) -> str:
    return str(uuid.uuid5(_NS, "/".join(str(p) for p in parts)))


EXAM = _id("exam")
OTHER_EXAM = _id("other-exam")
TIE_EXAM = _id("tie-exam")
# Two subjects, two questions each (equal totals). The helper meets questions
# paper chunk by paper chunk (250 papers by id), then by question id. Quant's
# lowest question id sits in chunk 1, so ordering by id alone would put
# reasoning first; in chunk order quant (chunk 0, 1111...) comes first.
_TIE_QUESTIONS = (  # (question id, paper index by id, topic index)
    ("00000000-0000-4000-8000-000000000001", 255, 0),  # quant, chunk 1
    ("11111111-1111-4111-8111-111111111111", 1, 0),    # quant, chunk 0
    ("80000000-0000-4000-8000-000000000001", 2, 4),    # reasoning, chunk 0
    ("90000000-0000-4000-8000-000000000001", 3, 4),    # reasoning, chunk 0
)


def _fixture() -> dict[str, list[dict]]:
    rnd = random.Random(325)
    subjects = [
        {"id": _id("subject", s), "slug": s, "name": s.title(), "is_active": s != "retired-subject"}
        for s in ("quant", "reasoning", "english", "polity", "retired-subject")
    ]
    topics = []
    for s in subjects:
        for n in range(4):
            topics.append({
                "id": _id("topic", s["slug"], n), "subject_id": s["id"], "slug": f"{s['slug']}-{n}",
                "name": f"{s['name']} {n}", "level": "topic",
                "is_active": not (s["slug"] == "english" and n == 3),
            })
    phases = [
        {"id": _id("phase", p), "exam_id": EXAM, "phase_name": p.title(), "phase_slug": p, "phase_order": i, "stream_id": None}
        for i, p in enumerate(("prelims", "mains"))
    ]
    coverage_rows = []
    for i, t in enumerate(topics):
        status = "locked" if i % 3 else "draft"
        coverage_rows.append({
            "id": _id("coverage", i), "exam_id": EXAM, "exam_phase_id": phases[i % 2]["id"], "topic_id": t["id"],
            "exam_priority_score": float(i), "source_basis": "manual", "is_high_yield": i % 2 == 0,
            "confidence_score": 0.5, "reviewer_status": status,
        })
    coverage_rows.append({  # another exam's locked row must not count
        "id": _id("coverage", "other"), "exam_id": OTHER_EXAM, "exam_phase_id": None, "topic_id": topics[0]["id"],
        "exam_priority_score": 1.0, "source_basis": "manual", "is_high_yield": False, "confidence_score": None,
        "reviewer_status": "locked",
    })

    papers, questions, tags = [], [], []
    difficulties = ["easy", "medium", "hard", "Medium_High", " tough ", "e", "", None, "weird", "EASY"]
    active_topics = [t for t in topics]
    for n in range(300):  # > 250: more than one IN() chunk of papers
        trust = "verified" if n % 17 else "pending"
        meta: dict = {}
        if n % 41 == 5:
            meta = {"corpus_half": "thematic"}
        elif n % 43 == 7:
            meta = {"retired": True}
        elif n % 47 == 9:
            meta = {"retired": "yes"}  # not boolean true: still practiceable
        papers.append({
            "id": _id("paper", n), "exam_id": EXAM if n != 299 else OTHER_EXAM, "exam_cycle_id": None,
            "exam_phase_id": phases[n % 2]["id"] if n % 5 else None, "year": 2010 + n % 15,
            "paper_date": f"{2010 + n % 15}-0{1 + n % 9}-1{n % 9}" if n % 3 else None,
            "shift": None if n % 4 else "1", "paper_code": f"P{n}", "source_url": f"https://example.invalid/{n}",
            "source_type": "official" if n % 2 else "coaching", "trust_status": trust, "metadata": meta,
        })
        if n % 23 == 11:
            continue  # a verified paper with no questions
        for k in range(rnd.randint(1, 4)):
            qid = _id("question", n, k)
            questions.append({
                "id": qid, "pyq_paper_id": papers[-1]["id"],
                "observed_difficulty": rnd.choice(difficulties),
                "reviewer_status": "verified" if rnd.random() > 0.1 else "pending",
            })
            roll = rnd.random()
            first = rnd.choice(active_topics)
            if roll < 0.08:
                continue  # untagged
            tags.append({"id": _id("tag", qid, 0), "question_id": qid, "topic_id": first["id"],
                         "tag_role": "primary", "reviewer_status": "verified"})
            if roll < 0.15:  # ambiguous: a second primary topic
                tags.append({"id": _id("tag", qid, 1), "question_id": qid, "topic_id": rnd.choice(active_topics)["id"],
                             "tag_role": "primary", "reviewer_status": "verified"})
            elif roll < 0.2:  # the same topic twice is not ambiguous
                tags.append({"id": _id("tag", qid, 2), "question_id": qid, "topic_id": first["id"],
                             "tag_role": "primary", "reviewer_status": "verified"})
            elif roll < 0.3:
                tags.append({"id": _id("tag", qid, 3), "question_id": qid, "topic_id": rnd.choice(active_topics)["id"],
                             "tag_role": "secondary", "reviewer_status": "verified"})
            elif roll < 0.35:
                tags.append({"id": _id("tag", qid, 4), "question_id": qid, "topic_id": rnd.choice(active_topics)["id"],
                             "tag_role": "primary", "reviewer_status": "pending"})
    tie_papers = sorted(_id("tie-paper", n) for n in range(260))  # chunk 0 = first 250 by id
    for pid in tie_papers:
        papers.append({
            "id": pid, "exam_id": TIE_EXAM, "exam_cycle_id": None, "exam_phase_id": None, "year": 2020,
            "paper_date": None, "shift": None, "paper_code": None, "source_url": None,
            "source_type": "official", "trust_status": "verified", "metadata": {},
        })
    for qid, paper_n, topic_n in _TIE_QUESTIONS:
        questions.append({"id": qid, "pyq_paper_id": tie_papers[paper_n], "observed_difficulty": "easy",
                          "reviewer_status": "verified"})
        tags.append({"id": _id("tie-tag", qid), "question_id": qid, "topic_id": topics[topic_n]["id"],
                     "tag_role": "primary", "reviewer_status": "verified"})
    return {
        "exams": [{"id": EXAM, "slug": "perf-exam", "name": "Perf", "exam_type": "x", "is_active": True},
                  {"id": OTHER_EXAM, "slug": "other-exam", "name": "Other", "exam_type": "x", "is_active": True},
                  {"id": TIE_EXAM, "slug": "tie-exam", "name": "Tie", "exam_type": "x", "is_active": True}],
        "subjects": subjects, "topics": topics, "exam_phases": phases, "exam_streams": [],
        "exam_topic_coverage": coverage_rows, "pyq_papers": papers, "pyq_questions": questions,
        "pyq_question_topic_tags": tags,
    }


def _dsn_for(db: str) -> str:
    parts = urlsplit(_DSN)
    return urlunsplit(parts._replace(path=f"/{db}"))


def _psql(sql: str, *, db: str | None = None) -> str:
    proc = subprocess.run(  # SQL on stdin: the fixture inserts exceed ARG_MAX
        [_PSQL, _dsn_for(db) if db else _DSN, "-v", "ON_ERROR_STOP=1", "-q", "-At", "-f", "-"],
        input=sql, capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


def _psql_file(path: Path) -> None:
    proc = subprocess.run(
        [_PSQL, _dsn_for(_DB), "-v", "ON_ERROR_STOP=1", "-q", "-f", str(path)],
        capture_output=True, text=True,
    )
    assert proc.returncode == 0, f"{path.name}: {proc.stderr}"


_ORDER = ("exams", "subjects", "topics", "exam_phases", "exam_streams", "exam_topic_coverage",
          "pyq_papers", "pyq_questions", "pyq_question_topic_tags")


@pytest.fixture(scope="module")
def rows() -> dict[str, list[dict]]:
    data = _fixture()
    _psql(f"drop database if exists {_DB}")
    _psql(f"create database {_DB}")
    _psql(_STUB, db=_DB)
    # By name, not number: migrations get renumbered (325 -> 326 in 35a7e62a),
    # and a number glob then silently picks another migration.
    (migration,) = _MIGRATIONS.glob("*_ei_perf_1_summary_aggregates.sql")
    _psql_file(migration)
    _psql_file(migration)  # idempotent second apply
    for table in _ORDER:
        if data[table]:
            payload = json.dumps(data[table]).replace("'", "''")
            _psql(f"insert into public.{table} select * from jsonb_populate_recordset(null::public.{table}, '{payload}'::jsonb)", db=_DB)
    # The helpers read what Postgres holds, exactly as PostgREST would serve it.
    dumped = {t: json.loads(_psql(f"select coalesce(json_agg(t), '[]') from public.{t} t", db=_DB)) for t in _ORDER}
    yield dumped
    _psql(f"drop database if exists {_DB}")


class _Pg:
    """The one client method the aggregate wrappers use: ``rpc(...).execute().data``."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    def rpc(self, name: str, params: dict):
        self.calls.append(name)
        out = _psql(f"select public.{name}('{params['p_exam_id']}')::text", db=_DB)

        class _Exec:
            data = json.loads(out)

        class _Call:
            @staticmethod
            def execute():
                return _Exec

        return _Call


def test_fixture_is_not_trivial(rows):
    assert len(rows["pyq_papers"]) == 560 and len(rows["pyq_questions"]) > 500
    heat = pyq_papers.difficulty_heatmap(SBStub(rows), EXAM)
    assert len(heat["rows"]) == 4 and heat["verified_question_count"] > 400  # inactive subject excluded
    buckets = {b for r in heat["rows"] for b, n in r["counts"].items() if n}
    assert buckets == {"easy", "medium", "hard", "unknown"}


def test_locked_coverage_count_matches_helper(rows):
    old = len(coverage.locked_topic_coverage_summary(SBStub(rows), EXAM) or [])
    new = coverage.locked_coverage_row_count(_Pg(), EXAM)
    assert new == old and old > 0


def test_pyq_topic_counts_match_helper(rows):
    old = coverage.verified_pyq_topic_counts(SBStub(rows), EXAM)
    new = coverage.verified_pyq_topic_counts_agg(_Pg(), EXAM)
    assert new == old and len(old) > 10


def test_learner_papers_match_helper(rows):
    old = pyq_papers.verified_pyq_papers(SBStub(rows), EXAM)
    new = pyq_papers.verified_pyq_papers_agg(_Pg(), EXAM)
    assert new == old
    assert len(old) > 200 and any(p["subject_name"] for p in old) and any(p["phase_name"] for p in old)


def test_difficulty_heatmap_matches_helper_including_row_order(rows):
    old = pyq_papers.difficulty_heatmap(SBStub(rows), EXAM)
    new = pyq_papers.difficulty_heatmap_agg(_Pg(), EXAM)
    assert new == old


def test_heatmap_tie_order_follows_paper_chunks(rows):
    old = pyq_papers.difficulty_heatmap(SBStub(rows), TIE_EXAM)
    assert [(r["subject_slug"], r["total"]) for r in old["rows"]] == [("quant", 2), ("reasoning", 2)]
    assert pyq_papers.difficulty_heatmap_agg(_Pg(), TIE_EXAM) == old


def test_other_exam_and_unknown_exam(rows):
    for exam_id in (OTHER_EXAM, str(uuid.uuid4())):
        sb = SBStub(rows)
        assert coverage.locked_coverage_row_count(_Pg(), exam_id) == len(
            coverage.locked_topic_coverage_summary(sb, exam_id) or [])
        assert coverage.verified_pyq_topic_counts_agg(_Pg(), exam_id) == coverage.verified_pyq_topic_counts(sb, exam_id)
        assert pyq_papers.verified_pyq_papers_agg(_Pg(), exam_id) == pyq_papers.verified_pyq_papers(sb, exam_id)
        assert pyq_papers.difficulty_heatmap_agg(_Pg(), exam_id) == pyq_papers.difficulty_heatmap(sb, exam_id)


def test_only_service_role_executes(rows):
    for fn in ("exam_intel_locked_coverage_count", "exam_intel_pyq_topic_counts",
               "exam_intel_learner_paper_rows", "exam_intel_difficulty_cells"):
        sig = f"public.{fn}(uuid)"
        assert _psql(f"select has_function_privilege('service_role', '{sig}', 'execute')", db=_DB) == "t"
        assert _psql(f"select has_function_privilege('authenticated', '{sig}', 'execute')", db=_DB) == "f"
        assert _psql(f"select has_function_privilege('anon', '{sig}', 'execute')", db=_DB) == "f"
        assert _psql(f"select prosecdef from pg_proc where oid = '{sig}'::regprocedure", db=_DB) == "f"
