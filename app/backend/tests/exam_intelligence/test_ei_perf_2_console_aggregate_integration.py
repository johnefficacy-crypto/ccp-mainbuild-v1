"""Migration 331 (EI-PERF-2) console aggregate == the Python aggregate it replaces.

Builds one fixture in a fresh Postgres database (``EWP_PG_DSN``) — several
exams covering every signal the console list aggregate reads (phases; locked,
reviewed, pending_review, needs_correction and draft coverage; pending and
needs_correction syllabus mentions and policy updates; verified, pending and
rejected papers; verified, pending, needs_correction and rejected questions;
verified, secondary, pending and rejected tags; pending options; recent, stale
and null ``created_at``; an exam with no rows; an exam that is not requested)
plus a randomised many-exam corpus — then requires, per exam and per key:

    work_queue.aggregate(include_details=False)  (one RPC, the SQL function)
 == work_queue._aggregate_in_python(include_details=False)  (the old reads,
    served the same rows through ``SBStub``)

Also checks grants (service_role only), SECURITY INVOKER, idempotent apply,
and that an empty id array returns no rows. Skips when no database is
configured.
"""
from __future__ import annotations

import json
import os
import random
import shutil
import subprocess
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pytest

from app.exam_intelligence import work_queue as wq
from tests.persona_questions._stub import SBStub

_DSN = os.environ.get("EWP_PG_DSN")
_PSQL = shutil.which("psql")
_MIGRATIONS = Path(__file__).parents[3] / "supabase" / "migrations"
_DB = "ei_perf2_it"
_FN = "public.exam_intel_console_aggregate(uuid[])"

pytestmark = [pytest.mark.shared_postgres, pytest.mark.skipif(
    not (_DSN and _PSQL),
    reason="set EWP_PG_DSN to a disposable Postgres superuser DB (and have psql) to run",
)]

# Only the columns the function and the Python aggregate read.
_STUB = r"""
do $$ begin create role anon login; exception when duplicate_object then null; end $$;
do $$ begin create role authenticated login; exception when duplicate_object then null; end $$;
do $$ begin create role service_role login bypassrls; exception when duplicate_object then null; end $$;
grant usage on schema public to anon, authenticated, service_role;
create table public.exams (id uuid primary key, slug text, name text);
create table public.exam_phases (id uuid primary key, exam_id uuid not null references public.exams(id));
create table public.exam_topic_coverage (id uuid primary key, exam_id uuid not null references public.exams(id),
  reviewer_status text not null, created_at timestamptz);
create table public.syllabus_topic_mentions (id uuid primary key, exam_id uuid not null references public.exams(id),
  reviewer_status text not null, created_at timestamptz);
create table public.exam_policy_updates (id uuid primary key, exam_id uuid references public.exams(id),
  reviewer_status text not null, created_at timestamptz);
create table public.pyq_papers (id uuid primary key, exam_id uuid not null references public.exams(id),
  exam_cycle_id uuid, trust_status text not null);
create table public.pyq_questions (id uuid primary key, pyq_paper_id uuid not null references public.pyq_papers(id),
  reviewer_status text not null, created_at timestamptz);
create table public.pyq_question_topic_tags (id uuid primary key, question_id uuid not null references public.pyq_questions(id),
  tag_role text not null default 'primary', reviewer_status text not null, created_at timestamptz);
create table public.pyq_options (id uuid primary key, question_id uuid not null references public.pyq_questions(id),
  reviewer_status text not null, created_at timestamptz);
grant select on all tables in schema public to service_role, authenticated;
"""

_ORDER = ("exams", "exam_phases", "exam_topic_coverage", "syllabus_topic_mentions", "exam_policy_updates",
          "pyq_papers", "pyq_questions", "pyq_question_topic_tags", "pyq_options")

_NS = uuid.UUID("5d2f0c1e-0000-4000-8000-00000000e2f2")


def _id(*parts: object) -> str:
    return str(uuid.uuid5(_NS, "/".join(str(p) for p in parts)))


RICH = _id("exam", "rich")
PHASES_ONLY = _id("exam", "phases-only")
EMPTY = _id("exam", "empty")
UNVERIFIED_PYQ = _id("exam", "unverified-pyq")
NOT_REQUESTED = _id("exam", "not-requested")
_RANDOM = [_id("exam", "random", n) for n in range(40)]

_NOW = datetime.now(timezone.utc)
RECENT = (_NOW - timedelta(days=1)).isoformat()
STALE = (_NOW - timedelta(days=30)).isoformat()


class _Fx:
    def __init__(self) -> None:
        self.db: dict[str, list[dict]] = {t: [] for t in _ORDER}
        self._n = 0

    def add(self, table: str, **row) -> str:
        self._n += 1
        row.setdefault("id", _id(table, self._n))
        self.db[table].append(row)
        return row["id"]

    def exam(self, exam_id: str) -> None:
        self.add("exams", id=exam_id, slug=exam_id[:8], name=exam_id[:8])


def _fixture() -> dict[str, list[dict]]:
    f = _Fx()
    for e in (RICH, PHASES_ONLY, EMPTY, UNVERIFIED_PYQ, NOT_REQUESTED, *_RANDOM):
        f.exam(e)

    # ── RICH: every signal ──────────────────────────────────────────────────
    for _ in range(3):
        f.add("exam_phases", exam_id=RICH)
    for status, ts in (("locked", RECENT), ("locked", STALE), ("reviewed", RECENT), ("draft", STALE),
                       ("rejected", STALE), ("pending_review", RECENT), ("pending_review", STALE),
                       ("needs_correction", None), ("pending", STALE)):  # 'pending' is not a coverage state
        f.add("exam_topic_coverage", exam_id=RICH, reviewer_status=status, created_at=ts)
    for status, ts in (("pending", RECENT), ("pending", STALE), ("needs_correction", RECENT),
                       ("verified", STALE), ("rejected", STALE), ("pending_review", STALE)):
        f.add("syllabus_topic_mentions", exam_id=RICH, reviewer_status=status, created_at=ts)
    for status, ts in (("pending", STALE), ("needs_correction", RECENT), ("verified", STALE), ("rejected", RECENT)):
        f.add("exam_policy_updates", exam_id=RICH, reviewer_status=status, created_at=ts)
    f.add("exam_policy_updates", exam_id=None, reviewer_status="pending", created_at=STALE)  # global row

    pv = f.add("pyq_papers", exam_id=RICH, exam_cycle_id=None, trust_status="verified")
    pp = f.add("pyq_papers", exam_id=RICH, exam_cycle_id=None, trust_status="pending")
    pr = f.add("pyq_papers", exam_id=RICH, exam_cycle_id=None, trust_status="rejected")
    f.add("pyq_papers", exam_id=RICH, exam_cycle_id=None, trust_status="verified")  # no questions

    def q(paper: str, status: str, ts: str | None = RECENT) -> str:
        return f.add("pyq_questions", pyq_paper_id=paper, reviewer_status=status, created_at=ts)

    def tag(question: str, status: str, role: str = "primary", ts: str | None = RECENT) -> None:
        f.add("pyq_question_topic_tags", question_id=question, tag_role=role, reviewer_status=status, created_at=ts)

    q1 = q(pv, "verified")                          # 3 gates: counts
    tag(q1, "verified")
    tag(q1, "verified")                             # two verified tags: still one question
    q2 = q(pv, "verified")                          # only a secondary verified tag: counts
    tag(q2, "verified", role="secondary")
    q3 = q(pv, "verified")                          # only pending/rejected tags: not verified
    tag(q3, "pending", ts=STALE)
    tag(q3, "rejected")
    tag(q3, "needs_correction")
    q(pv, "verified")                               # untagged
    q4 = q(pp, "verified")                          # pending paper: not verified
    tag(q4, "verified")
    q5 = q(pr, "verified")                          # rejected paper
    tag(q5, "verified")
    q6 = q(pv, "pending", ts=STALE)                 # pending question, verified tag
    tag(q6, "verified")
    q7 = q(pv, "needs_correction", ts=None)
    q(pp, "rejected")
    for status, ts in (("pending", STALE), ("pending", RECENT), ("needs_correction", None), ("verified", STALE)):
        f.add("pyq_options", question_id=q7, reviewer_status=status, created_at=ts)
    f.add("pyq_options", question_id=q1, reviewer_status="pending", created_at=RECENT)

    # ── PHASES_ONLY / UNVERIFIED_PYQ ────────────────────────────────────────
    f.add("exam_phases", exam_id=PHASES_ONLY)
    up = f.add("pyq_papers", exam_id=UNVERIFIED_PYQ, exam_cycle_id=None, trust_status="pending")
    uq = q(up, "verified")
    tag(uq, "verified")
    f.add("exam_topic_coverage", exam_id=UNVERIFIED_PYQ, reviewer_status="locked", created_at=RECENT)

    # ── NOT_REQUESTED: must never leak into requested exams ─────────────────
    f.add("exam_phases", exam_id=NOT_REQUESTED)
    f.add("exam_topic_coverage", exam_id=NOT_REQUESTED, reviewer_status="locked", created_at=STALE)
    np_ = f.add("pyq_papers", exam_id=NOT_REQUESTED, exam_cycle_id=None, trust_status="verified")
    nq = q(np_, "pending", ts=STALE)
    tag(nq, "pending", ts=STALE)

    # ── Randomised corpus ───────────────────────────────────────────────────
    rnd = random.Random(331)
    cov_states = ["draft", "pending_review", "reviewed", "locked", "rejected", "needs_correction"]
    rev_states = ["pending", "verified", "rejected", "needs_correction"]
    stamps = [RECENT, STALE, None]
    for e in _RANDOM:
        for _ in range(rnd.randint(0, 3)):
            f.add("exam_phases", exam_id=e)
        for _ in range(rnd.randint(0, 5)):
            f.add("exam_topic_coverage", exam_id=e, reviewer_status=rnd.choice(cov_states), created_at=rnd.choice(stamps))
        for _ in range(rnd.randint(0, 4)):
            f.add("syllabus_topic_mentions", exam_id=e, reviewer_status=rnd.choice(rev_states), created_at=rnd.choice(stamps))
        for _ in range(rnd.randint(0, 2)):
            f.add("exam_policy_updates", exam_id=e, reviewer_status=rnd.choice(rev_states), created_at=rnd.choice(stamps))
        for _ in range(rnd.randint(0, 4)):
            paper = f.add("pyq_papers", exam_id=e, exam_cycle_id=None,
                          trust_status=rnd.choice(["verified", "verified", "pending", "rejected"]))
            for _ in range(rnd.randint(0, 5)):
                question = q(paper, rnd.choice(rev_states + ["verified"]), ts=rnd.choice(stamps))
                for _ in range(rnd.randint(0, 2)):
                    tag(question, rnd.choice(rev_states + ["verified"]),
                        role=rnd.choice(["primary", "secondary"]), ts=rnd.choice(stamps))
                for _ in range(rnd.randint(0, 2)):
                    f.add("pyq_options", question_id=question, reviewer_status=rnd.choice(rev_states),
                          created_at=rnd.choice(stamps))
    return f.db


def _dsn_for(db: str) -> str:
    parts = urlsplit(_DSN)
    return urlunsplit(parts._replace(path=f"/{db}"))


def _run(sql: str, *, db: str | None = None, role: str | None = None) -> subprocess.CompletedProcess:
    if role:
        sql = f"set role {role};\n{sql}"
    return subprocess.run(  # SQL on stdin: the fixture inserts exceed ARG_MAX
        [_PSQL, _dsn_for(db) if db else _DSN, "-v", "ON_ERROR_STOP=1", "-q", "-At", "-f", "-"],
        input=sql, capture_output=True, text=True, env={**os.environ, "PGTZ": "UTC"},
    )


def _psql(sql: str, *, db: str | None = None, role: str | None = None) -> str:
    proc = _run(sql, db=db, role=role)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


def _psql_file(path: Path) -> None:
    proc = subprocess.run(
        [_PSQL, _dsn_for(_DB), "-v", "ON_ERROR_STOP=1", "-q", "-f", str(path)],
        capture_output=True, text=True,
    )
    assert proc.returncode == 0, f"{path.name}: {proc.stderr}"


def _ids_literal(ids: list[str]) -> str:
    return "'{" + ",".join(ids) + "}'::uuid[]"


@pytest.fixture(scope="module")
def rows() -> dict[str, list[dict]]:
    data = _fixture()
    _psql(f"drop database if exists {_DB}")
    _psql(f"create database {_DB}")
    _psql(_STUB, db=_DB)
    # By name, not number: migrations get renumbered.
    (migration,) = _MIGRATIONS.glob("*_ei_perf_2_console_aggregate.sql")
    _psql_file(migration)
    _psql_file(migration)  # idempotent second apply
    for table in _ORDER:
        if data[table]:
            payload = json.dumps(data[table]).replace("'", "''")
            _psql(f"insert into public.{table} select * from jsonb_populate_recordset(null::public.{table}, '{payload}'::jsonb)", db=_DB)
    # The Python path reads what Postgres holds, exactly as PostgREST serves it.
    dumped = {t: json.loads(_psql(f"select coalesce(json_agg(t), '[]') from public.{t} t", db=_DB)) for t in _ORDER}
    yield dumped
    _psql(f"drop database if exists {_DB}")


class _Pg:
    """The one client method the RPC-backed aggregate uses, run as service_role."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def rpc(self, name: str, params: dict):
        self.calls.append((name, params))
        out = _psql(
            f"select coalesce(json_agg(r), '[]') from public.{name}({_ids_literal(params['p_exam_ids'])}) r",
            db=_DB, role="service_role",
        )

        class _Exec:
            data = json.loads(out)

        class _Call:
            @staticmethod
            def execute():
                return _Exec

        return _Call

    def table(self, name):  # pragma: no cover - the RPC path must not read tables
        raise AssertionError(f"RPC-backed aggregate read table {name}")


_REQUESTED = [RICH, PHASES_ONLY, EMPTY, UNVERIFIED_PYQ, *_RANDOM]


def _exams(ids: list[str]) -> list[dict]:
    return [{"id": i} for i in ids]


def test_rpc_aggregate_matches_python_per_exam_per_key(rows):
    exams = _exams(_REQUESTED)
    old = wq._aggregate_in_python(SBStub(rows), exams, include_details=False)
    pg = _Pg()
    new = wq.aggregate(pg, exams)
    assert len(pg.calls) == 1
    assert set(new) == set(old) == set(_REQUESTED)
    for eid in _REQUESTED:
        assert set(new[eid]) == set(old[eid]) == set(wq._SLOT_KEYS), eid
        for key in wq._SLOT_KEYS:
            assert new[eid][key] == old[eid][key], (eid, key)
    # Every key is exercised with a non-zero value somewhere.
    for key in wq._SLOT_KEYS:
        assert any(old[e][key] for e in _REQUESTED), key


def test_rich_exam_expected_values(rows):
    a = wq.aggregate(_Pg(), _exams([RICH]))[RICH]
    assert a == {
        "phase_count": 3,
        "locked_coverage_count": 2,
        "total_pyq_count": 9,
        "verified_pyq_count": 2,
        # coverage 3 + syllabus 3 + updates 2 + questions 2 + tags 2 + options 4
        "pending_review_count": 16,
        # coverage 2 (stale, null) + syllabus 1 + updates 1 + question 2 (stale, null)
        # + tag 1 + options 2 (stale, null)
        "stale_review_count": 9,
    }


def test_edge_exams(rows):
    agg = wq.aggregate(_Pg(), _exams([PHASES_ONLY, EMPTY, UNVERIFIED_PYQ]))
    zero = dict.fromkeys(wq._SLOT_KEYS, 0)
    assert agg[EMPTY] == zero
    assert agg[PHASES_ONLY] == {**zero, "phase_count": 1}
    assert agg[UNVERIFIED_PYQ] == {**zero, "locked_coverage_count": 1, "total_pyq_count": 1}


def test_unknown_and_duplicate_ids(rows):
    unknown = str(uuid.uuid4())
    exams = _exams([RICH, unknown, RICH])
    pg = _Pg()
    new = wq.aggregate(pg, exams)
    assert len(pg.calls) == 1 and pg.calls[0][1]["p_exam_ids"] == sorted({RICH, unknown})
    assert new == wq._aggregate_in_python(SBStub(rows), exams, include_details=False)


def test_one_row_per_distinct_id_and_empty_array(rows):
    out = _psql(f"select count(*) from public.exam_intel_console_aggregate({_ids_literal([RICH, RICH, EMPTY])})",
                db=_DB, role="service_role")
    assert out == "2"
    assert _psql("select count(*) from public.exam_intel_console_aggregate('{}'::uuid[])",
                 db=_DB, role="service_role") == "0"
    assert _psql("select count(*) from public.exam_intel_console_aggregate(null)",
                 db=_DB, role="service_role") == "0"


def test_only_service_role_executes(rows):
    assert _psql(f"select has_function_privilege('service_role', '{_FN}', 'execute')", db=_DB) == "t"
    assert _psql(f"select has_function_privilege('authenticated', '{_FN}', 'execute')", db=_DB) == "f"
    assert _psql(f"select has_function_privilege('anon', '{_FN}', 'execute')", db=_DB) == "f"
    assert _psql(f"select has_function_privilege('public', '{_FN}', 'execute')", db=_DB) == "f"
    for role in ("authenticated", "anon"):
        proc = _run(f"select * from public.exam_intel_console_aggregate({_ids_literal([RICH])})",
                    db=_DB, role=role)
        assert proc.returncode != 0 and "permission denied" in proc.stderr


def test_function_shape(rows):
    meta = _psql(
        f"select prosecdef, provolatile, proconfig::text from pg_proc where oid = '{_FN}'::regprocedure",
        db=_DB,
    )
    assert meta == "f|s|{search_path=public}"
