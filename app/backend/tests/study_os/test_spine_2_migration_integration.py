"""SPINE-2 — behavioural integration test for migration 338 on real Postgres.

Builds the minimal schema 338 touches (mock_tests, mock_attempts,
user_topic_mastery as in 033, user_topic_mastery_audit + mock_mastery_shadow
as in 144/148/180), applies 338 twice (idempotency) and proves:

* both mock_test_id columns exist, are nullable uuid;
* the exactly-one CHECK rejects both-null and both-set on audit and shadow;
* apply_mock_review_mastery_delta applies once per (user, topic, mock_test)
  and records mock_test_id on the audit row;
* authenticated / anon have no EXECUTE; service_role does.

Runs on the backend CI Postgres (``EWP_PG_DSN``); creates and drops its own
``spine2_it`` database. Skips when no database is configured.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pytest

_DSN = os.environ.get("EWP_PG_DSN")
_PSQL = shutil.which("psql")
_MIGRATIONS = Path(__file__).parents[3] / "supabase" / "migrations"
_DB = "spine2_it"
_SIG = "public.apply_mock_review_mastery_delta(uuid, uuid, uuid, numeric, text)"

pytestmark = pytest.mark.skipif(
    not (_DSN and _PSQL),
    reason="set EWP_PG_DSN to a disposable Postgres superuser DB (and have psql) to run",
)

_USER = "00000000-0000-0000-0000-00000000a001"
_TOPIC = "00000000-0000-0000-0000-00000000b001"
_TOPIC_2 = "00000000-0000-0000-0000-00000000b002"
_ATTEMPT = "00000000-0000-0000-0000-00000000c001"
_MOCK = "00000000-0000-0000-0000-00000000d001"

_STUB = r"""
do $$ begin create role anon login; exception when duplicate_object then null; end $$;
do $$ begin create role authenticated login; exception when duplicate_object then null; end $$;
do $$ begin create role service_role login bypassrls; exception when duplicate_object then null; end $$;
create table public.profiles (id uuid primary key);
create table public.topics (id uuid primary key, name text);
create table public.exams (id uuid primary key);
create table public.exam_phases (id uuid primary key);
create table public.mock_tests (id uuid primary key, user_id uuid, analysis_payload jsonb);
create table public.mock_attempts (id uuid primary key, user_id uuid);
create table public.user_topic_mastery (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles(id) on delete cascade,
  exam_id uuid references public.exams(id) on delete cascade,
  exam_phase_id uuid references public.exam_phases(id) on delete cascade,
  topic_id uuid not null references public.topics(id) on delete cascade,
  mastery_score numeric(5,2) not null default 0 check (mastery_score >= 0 and mastery_score <= 100),
  last_practiced_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
-- 144 (+148 columns, +180 unique index).
create table public.mock_mastery_shadow (
  id uuid primary key,
  attempt_id uuid references public.mock_attempts(id) on delete cascade,
  user_id uuid not null references public.profiles(id) on delete cascade,
  topic_id uuid not null references public.topics(id) on delete cascade,
  proposed_delta_unit numeric(6,4),
  proposed_delta_db numeric(5,2),
  current_mastery_db numeric(5,2),
  would_be_mastery_db numeric(5,2),
  decided_at timestamptz not null default now(),
  flag_state text not null check (flag_state in ('shadow','live')),
  trust_level text not null default 'platform_verified',
  proposed_delta_db_unweighted numeric(5,2)
);
create unique index mock_mastery_shadow_attempt_topic_flag_unique
  on public.mock_mastery_shadow(attempt_id, topic_id, flag_state);
create table public.user_topic_mastery_audit (
  id uuid primary key,
  user_id uuid not null references public.profiles(id) on delete cascade,
  topic_id uuid not null references public.topics(id) on delete cascade,
  attempt_id uuid references public.mock_attempts(id) on delete set null,
  before_mastery_db numeric(5,2),
  after_mastery_db numeric(5,2),
  delta_applied_db numeric(5,2),
  reason text not null,
  at timestamptz not null default now(),
  unique (user_id, topic_id, attempt_id)
);
"""


def _dsn_for(db: str) -> str:
    return urlunsplit(urlsplit(_DSN)._replace(path=f"/{db}"))


def _run(sql: str, db: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [_PSQL, _dsn_for(db) if db else _DSN, "-v", "ON_ERROR_STOP=1", "-q", "-At", "-c", sql],
        capture_output=True, text=True, encoding="utf-8",
    )


def _psql(sql: str, *, db: str | None = None) -> str:
    proc = _run(sql, db)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


def _q(sql: str) -> str:
    return _psql(sql, db=_DB)


def _apply(number: str) -> None:
    (path,) = _MIGRATIONS.glob(f"{number}_*.sql")
    proc = subprocess.run(
        [_PSQL, _dsn_for(_DB), "-v", "ON_ERROR_STOP=1", "-q", "-f", str(path)],
        capture_output=True, text=True, encoding="utf-8",
    )
    assert proc.returncode == 0, f"{path.name}: {proc.stderr}"


@pytest.fixture(scope="module", autouse=True)
def _database():
    _psql(f"drop database if exists {_DB}")
    _psql(f"create database {_DB}")
    _psql(_STUB, db=_DB)
    _q(f"""
      insert into profiles values ('{_USER}');
      insert into topics values ('{_TOPIC}', 'T1'), ('{_TOPIC_2}', 'T2');
      insert into mock_attempts values ('{_ATTEMPT}', '{_USER}');
      insert into mock_tests values ('{_MOCK}', '{_USER}', '{{}}');
      -- A pre-existing submit-path audit row: 338 must apply over it.
      insert into user_topic_mastery_audit (id, user_id, topic_id, attempt_id, reason)
        values (gen_random_uuid(), '{_USER}', '{_TOPIC_2}', '{_ATTEMPT}', 'mock_submit');
    """)
    for _ in range(2):  # applied twice: idempotent second apply
        _apply("338")
    yield
    _psql(f"drop database if exists {_DB}")


@pytest.mark.parametrize("table", ["user_topic_mastery_audit", "mock_mastery_shadow"])
def test_mock_test_id_column_is_nullable_uuid(table):
    assert _q(
        "select data_type || '|' || is_nullable from information_schema.columns "
        f"where table_name = '{table}' and column_name = 'mock_test_id'"
    ) == "uuid|YES"


@pytest.mark.parametrize("table,check", [
    ("user_topic_mastery_audit", "user_topic_mastery_audit_one_source_check"),
    ("mock_mastery_shadow", "mock_mastery_shadow_one_source_check"),
])
def test_one_source_check_is_validated(table, check):
    assert _q(f"select convalidated from pg_constraint where conname = '{check}'") == "t"


@pytest.mark.parametrize("attempt,mock", [("null", "null"), (f"'{_ATTEMPT}'", f"'{_MOCK}'")])
def test_audit_check_rejects_both_null_and_both_set(attempt, mock):
    proc = _run(
        "insert into user_topic_mastery_audit (id, user_id, topic_id, attempt_id, mock_test_id, reason) "
        f"values (gen_random_uuid(), '{_USER}', '{_TOPIC}', {attempt}, {mock}, 'x')", _DB,
    )
    assert proc.returncode != 0
    assert "user_topic_mastery_audit_one_source_check" in proc.stderr


@pytest.mark.parametrize("attempt,mock", [("null", "null"), (f"'{_ATTEMPT}'", f"'{_MOCK}'")])
def test_shadow_check_rejects_both_null_and_both_set(attempt, mock):
    proc = _run(
        "insert into mock_mastery_shadow (id, user_id, topic_id, attempt_id, mock_test_id, flag_state) "
        f"values (gen_random_uuid(), '{_USER}', '{_TOPIC}', {attempt}, {mock}, 'shadow')", _DB,
    )
    assert proc.returncode != 0
    assert "mock_mastery_shadow_one_source_check" in proc.stderr


def test_shadow_accepts_exactly_one_source_and_dedupes_per_mock_test():
    sql = (
        "insert into mock_mastery_shadow (id, user_id, topic_id, mock_test_id, flag_state) "
        f"values (gen_random_uuid(), '{_USER}', '{_TOPIC}', '{_MOCK}', 'shadow')"
    )
    _q(sql)
    dup = _run(sql, _DB)
    assert dup.returncode != 0 and "mock_mastery_shadow_mock_test_topic_flag_unique" in dup.stderr


def test_review_rpc_applies_once_per_mock_test():
    out = _q(f"select apply_mock_review_mastery_delta('{_USER}', '{_TOPIC}', '{_MOCK}', 4.5, 'mock_review')->>'applied'")
    assert out == "true"
    assert _q(
        f"select mastery_score || '|' || (last_practiced_at is not null) from user_topic_mastery "
        f"where user_id = '{_USER}' and topic_id = '{_TOPIC}'"
    ) == "54.50|true"
    assert _q(
        "select coalesce(attempt_id::text, 'null') || '|' || mock_test_id || '|' || reason || '|' "
        "|| before_mastery_db || '|' || after_mastery_db "
        f"from user_topic_mastery_audit where topic_id = '{_TOPIC}'"
    ) == f"null|{_MOCK}|mock_review|50.00|54.50"

    replay = _q(f"select apply_mock_review_mastery_delta('{_USER}', '{_TOPIC}', '{_MOCK}', -4.5, 'mock_review')->>'reason'")
    assert replay == "already_applied"
    assert _q(f"select mastery_score from user_topic_mastery where topic_id = '{_TOPIC}'") == "54.50"
    assert _q(f"select count(*) from user_topic_mastery_audit where topic_id = '{_TOPIC}'") == "1"


def test_execute_is_service_role_only():
    for role, expected in (("authenticated", "f"), ("anon", "f"), ("service_role", "t")):
        assert _q(f"select has_function_privilege('{role}', '{_SIG}', 'execute')") == expected
    acl = _q(f"select coalesce(proacl::text, '') from pg_proc where oid = '{_SIG}'::regprocedure")
    assert not any(e.startswith("=") for e in acl.strip("{}").split(",") if e)
