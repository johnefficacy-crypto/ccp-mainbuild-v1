"""SPINE-1 — behavioural integration test for migration 332 on real Postgres.

Builds the minimal schema apply_mock_mastery_delta touches (user_topic_mastery
as in 033, user_topic_mastery_audit as in 144, mock_attempt_jobs via 145),
applies 332 twice (idempotency) and proves:

* mock_attempt_jobs.outcome exists, is jsonb and nullable;
* apply_mock_mastery_delta sets last_practiced_at on the insert path and on
  the update path, and is otherwise unchanged (idempotent no-op on replay);
* authenticated / anon have no EXECUTE; service_role does.

Runs on the backend CI Postgres (``EWP_PG_DSN``); creates and drops its own
``spine1_it`` database. Skips when no database is configured.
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
_DB = "spine1_it"
_SIG = "public.apply_mock_mastery_delta(uuid, uuid, uuid, numeric, text)"

pytestmark = [pytest.mark.shared_postgres, pytest.mark.skipif(
    not (_DSN and _PSQL),
    reason="set EWP_PG_DSN to a disposable Postgres superuser DB (and have psql) to run",
)]

_USER = "00000000-0000-0000-0000-00000000a001"
_TOPIC_NEW = "00000000-0000-0000-0000-00000000b001"
_TOPIC_OLD = "00000000-0000-0000-0000-00000000b002"
_ATTEMPT = "00000000-0000-0000-0000-00000000c001"
_ATTEMPT_2 = "00000000-0000-0000-0000-00000000c002"

_STUB = r"""
do $$ begin create role anon login; exception when duplicate_object then null; end $$;
do $$ begin create role authenticated login; exception when duplicate_object then null; end $$;
do $$ begin create role service_role login bypassrls; exception when duplicate_object then null; end $$;
create table public.profiles (id uuid primary key);
create table public.topics (id uuid primary key, name text);
create table public.exams (id uuid primary key);
create table public.exam_phases (id uuid primary key);
create table public.mock_attempts (id uuid primary key, user_id uuid);
-- user_topic_mastery: the 033 columns apply_mock_mastery_delta touches.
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
-- user_topic_mastery_audit: verbatim from 144.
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


def _psql(sql: str, *, db: str | None = None) -> str:
    proc = subprocess.run(
        [_PSQL, _dsn_for(db) if db else _DSN, "-v", "ON_ERROR_STOP=1", "-q", "-At", "-c", sql],
        capture_output=True, text=True, encoding="utf-8",
    )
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
    for number in ("145", "332", "332"):  # 332 twice: idempotent second apply
        _apply(number)
    _q(f"""
      insert into profiles values ('{_USER}');
      insert into topics values ('{_TOPIC_NEW}', 'New'), ('{_TOPIC_OLD}', 'Old');
      insert into mock_attempts values ('{_ATTEMPT}', '{_USER}'), ('{_ATTEMPT_2}', '{_USER}');
      insert into user_topic_mastery (user_id, topic_id, mastery_score, last_practiced_at)
        values ('{_USER}', '{_TOPIC_OLD}', 40, null);
    """)
    yield
    _psql(f"drop database if exists {_DB}")


def test_outcome_column_is_nullable_jsonb():
    assert _q(
        "select data_type || '|' || is_nullable from information_schema.columns "
        "where table_name = 'mock_attempt_jobs' and column_name = 'outcome'"
    ) == "jsonb|YES"


def test_insert_path_sets_last_practiced_at():
    out = _q(f"select apply_mock_mastery_delta('{_USER}', '{_TOPIC_NEW}', '{_ATTEMPT}', 7.5, 'mock_submit')->>'applied'")
    assert out == "true"
    assert _q(
        f"select mastery_score || '|' || (last_practiced_at is not null) from user_topic_mastery "
        f"where user_id = '{_USER}' and topic_id = '{_TOPIC_NEW}'"
    ) == "57.50|true"


def test_update_path_sets_last_practiced_at():
    assert _q(f"select last_practiced_at is null from user_topic_mastery where topic_id = '{_TOPIC_OLD}'") == "t"
    _q(f"select apply_mock_mastery_delta('{_USER}', '{_TOPIC_OLD}', '{_ATTEMPT}', -5, 'mock_submit')")
    assert _q(
        f"select mastery_score || '|' || (last_practiced_at is not null) from user_topic_mastery "
        f"where topic_id = '{_TOPIC_OLD}'"
    ) == "35.00|true"
    assert _q(
        f"select before_mastery_db || '|' || after_mastery_db from user_topic_mastery_audit "
        f"where topic_id = '{_TOPIC_OLD}' and attempt_id = '{_ATTEMPT}'"
    ) == "40.00|35.00"


def test_replay_is_still_an_idempotent_no_op():
    out = _q(f"select apply_mock_mastery_delta('{_USER}', '{_TOPIC_OLD}', '{_ATTEMPT}', -5, 'mock_submit')->>'reason'")
    assert out == "already_applied"
    assert _q(f"select mastery_score from user_topic_mastery where topic_id = '{_TOPIC_OLD}'") == "35.00"


def test_execute_is_service_role_only():
    for role, expected in (("authenticated", "f"), ("anon", "f"), ("public", None), ("service_role", "t")):
        if role == "public":
            acl = _q(f"select coalesce(proacl::text, '') from pg_proc where oid = '{_SIG}'::regprocedure")
            # A PUBLIC grant is an ACL entry with an empty grantee: "=X/owner".
            assert not any(e.startswith("=") for e in acl.strip("{}").split(",") if e)
            continue
        assert _q(f"select has_function_privilege('{role}', '{_SIG}', 'execute')") == expected
