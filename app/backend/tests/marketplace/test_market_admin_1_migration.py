"""MARKET-ADMIN-1 — migration 367 against a real Postgres.

Proves what the in-memory stub cannot: the migration applies twice, the topics
column has its limit, and only the service role can change is_instructor,
instructor_bio and instructor_topics on a profile.

Runs when SNAP_LOCK_PG_DSN points at a disposable Postgres superuser database
(CI sets it) and psql is on PATH; skipped otherwise. It works in its own schema
and drops it afterwards.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

_DSN = os.environ.get("SNAP_LOCK_PG_DSN")
_PSQL = shutil.which("psql")

pytestmark = [pytest.mark.shared_postgres, pytest.mark.skipif(
    not (_DSN and _PSQL),
    reason="set SNAP_LOCK_PG_DSN to a disposable Postgres superuser DB (and have psql in PATH)",
)]

_MIGRATION = Path(__file__).parents[3] / "supabase" / "migrations" / "367_market_admin_1_instructor_topics.sql"
_U1 = "00000000-0000-0000-0367-0000000000a1"


def _psql(sql: str, *, ok: bool = True) -> str:
    proc = subprocess.run(
        [_PSQL, _DSN, "-v", "ON_ERROR_STOP=1", "-X", "-q", "-A", "-t", "-c", sql],
        capture_output=True, text=True,
    )
    if ok:
        assert proc.returncode == 0, proc.stderr
    else:
        assert proc.returncode != 0, f"expected failure, got: {proc.stdout}"
    return proc.stdout.strip() if ok else proc.stderr


def _apply() -> None:
    proc = subprocess.run(
        [_PSQL, _DSN, "-v", "ON_ERROR_STOP=1", "-X", "-q", "-f", str(_MIGRATION)],
        capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stderr


_SETUP = f"""
do $$ begin
  if not exists (select 1 from pg_roles where rolname = 'anon') then create role anon nologin; end if;
  if not exists (select 1 from pg_roles where rolname = 'authenticated') then create role authenticated nologin; end if;
  if not exists (select 1 from pg_roles where rolname = 'service_role') then create role service_role nologin bypassrls; end if;
end $$;
create schema if not exists auth;
create or replace function auth.role() returns text language sql stable as
  $f$ select coalesce(nullif(current_setting('request.jwt.claims', true), '')::jsonb ->> 'role', '') $f$;
drop table if exists public.profiles cascade;
create table public.profiles (id uuid primary key, full_name text, is_instructor boolean not null default false, instructor_bio text);
insert into public.profiles (id, full_name) values ('{_U1}', 'Asha');
"""

_AS_LEARNER = "set local request.jwt.claims = '{\"role\":\"authenticated\"}';"
_AS_SERVICE = "set local request.jwt.claims = '{\"role\":\"service_role\"}';"
_ROW = f"select is_instructor, coalesce(instructor_bio, ''), array_to_string(instructor_topics, ',') from public.profiles where id = '{_U1}'"


@pytest.fixture(scope="module")
def db():
    _psql(_SETUP)
    _apply()
    _apply()  # idempotent
    yield
    _psql("drop table if exists public.profiles cascade; "
          "drop function if exists public.fn_profiles_protect_instructor_columns();")


def test_a_learner_cannot_make_themselves_a_mentor_but_other_columns_still_save(db):
    _psql(f"begin; {_AS_LEARNER} update public.profiles set is_instructor = true, instructor_bio = 'me', "
          f"instructor_topics = '{{Polity}}', full_name = 'Asha R' where id = '{_U1}'; commit;")
    assert _psql(_ROW) == "f||"
    assert _psql(f"select full_name from public.profiles where id = '{_U1}'") == "Asha R"


def test_the_service_role_sets_them_and_a_learner_cannot_clear_them(db):
    _psql(f"begin; {_AS_SERVICE} update public.profiles set is_instructor = true, instructor_bio = 'Polity mentor', "
          f"instructor_topics = '{{Polity,Essay}}' where id = '{_U1}'; commit;")
    assert _psql(_ROW) == "t|Polity mentor|Polity,Essay"
    _psql(f"begin; {_AS_LEARNER} update public.profiles set is_instructor = false, instructor_topics = '{{}}' "
          f"where id = '{_U1}'; commit;")
    assert _psql(_ROW) == "t|Polity mentor|Polity,Essay"


def test_topics_default_to_empty_and_are_capped_at_twelve(db):
    other = "00000000-0000-0000-0367-0000000000a2"
    _psql(f"insert into public.profiles (id) values ('{other}')")
    assert _psql(f"select cardinality(instructor_topics) from public.profiles where id = '{other}'") == "0"
    err = _psql(f"begin; {_AS_SERVICE} update public.profiles set instructor_topics = "
                f"(select array_agg('t' || g) from generate_series(1, 13) g) where id = '{other}'; commit;", ok=False)
    assert "profiles_instructor_topics_check" in err


def test_client_roles_cannot_call_the_trigger_function(db):
    for role in ("anon", "authenticated"):
        assert _psql(f"select has_function_privilege('{role}', 'public.fn_profiles_protect_instructor_columns()', 'EXECUTE')") == "f"
