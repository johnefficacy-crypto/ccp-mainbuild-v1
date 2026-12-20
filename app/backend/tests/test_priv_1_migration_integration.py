"""PRIV-1 — migration 356 against a real Postgres.

Proves what the in-memory stub cannot: the migration applies (twice — it is
idempotent); the two profiles columns can only be changed by the service role;
account_deletion_log is closed to client roles; kept financial/community rows
can lose their user link; and the English-writing history, which migration 205
made append-only, can be erased by privacy_erase_writing_history() and by
nothing else.

Runs when SNAP_LOCK_PG_DSN points at a disposable Postgres superuser database
(CI sets it) and psql is on PATH; skipped otherwise. It works in its own
schema-qualified stand-in tables and drops everything it creates.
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

_MIGRATION = Path(__file__).parents[2] / "supabase" / "migrations" / "356_priv_1_export_delete.sql"
_U1 = "00000000-0000-0000-0356-0000000000a1"
_U2 = "00000000-0000-0000-0356-0000000000a2"

_IMMUTABLE = (
    "writing_unit_versions", "writing_issue_events", "writing_issue_resolution_events",
    "writing_issue_projections", "writing_issue_review_events", "user_topic_mastery_evidence",
    "writing_mastery_shadow", "writing_language_evaluator_runs",
)
_WRITING = (
    "writing_mastery_outbox", "writing_mastery_shadow", "user_topic_mastery_evidence",
    "writing_language_evaluator_runs", "writing_evaluation_jobs", "writing_issue_resolution_events",
    "writing_issue_projections", "writing_issue_review_events", "writing_issue_events",
    "writing_evaluations", "writing_session_checks", "writing_unit_versions",
    "writing_session_units", "writing_sessions",
)
_KEPT = ("payment_history", "user_subscriptions", "marketplace_orders", "marketplace_refunds",
         "trial_claims", "study_groups", "forum_reports")
_OWNED = _WRITING + _KEPT + ("account_deletion_log", "profiles")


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


# Stand-ins with the columns, NOT NULLs and foreign keys the migration and the
# erasure routine rely on (migrations 002, 014, 018, 070, 107, 205, 235, 352).
_SETUP = f"""
do $$ begin
  if not exists (select 1 from pg_roles where rolname = 'anon') then create role anon nologin; end if;
  if not exists (select 1 from pg_roles where rolname = 'authenticated') then create role authenticated nologin; end if;
  if not exists (select 1 from pg_roles where rolname = 'service_role') then create role service_role nologin bypassrls; end if;
end $$;
create schema if not exists auth;
create or replace function auth.role() returns text language sql stable as
  $f$ select coalesce(nullif(current_setting('request.jwt.claims', true), '')::jsonb ->> 'role', '') $f$;

create table public.profiles (id uuid primary key, full_name text, phone text, email text);

create table public.payment_history (id uuid primary key default gen_random_uuid(), user_id uuid not null, amount numeric, raw_event jsonb);
create table public.user_subscriptions (id uuid primary key default gen_random_uuid(), user_id uuid not null, status text);
create table public.marketplace_orders (id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles(id) on delete cascade, amount_inr int);
create table public.marketplace_refunds (id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles(id) on delete cascade, amount_inr int);
create table public.trial_claims (phone_hash text primary key, user_id uuid not null);
create table public.study_groups (id uuid primary key default gen_random_uuid(), name text,
  created_by uuid not null references public.profiles(id));
create table public.forum_reports (id uuid primary key default gen_random_uuid(),
  reporter_id uuid not null references public.profiles(id) on delete cascade, reason text);

create or replace function public.ewp_forbid_mutation() returns trigger language plpgsql as $f$
begin
  raise exception 'append_only_violation: % on %.% is forbidden (immutable history row)',
    TG_OP, TG_TABLE_SCHEMA, TG_TABLE_NAME;
end; $f$;

create table public.writing_sessions (id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles(id));
create table public.writing_session_units (id uuid primary key default gen_random_uuid(),
  session_id uuid not null references public.writing_sessions(id));
create table public.writing_unit_versions (id uuid primary key default gen_random_uuid(),
  unit_id uuid not null references public.writing_session_units(id), body text);
create table public.writing_evaluations (id uuid primary key default gen_random_uuid(),
  unit_version_id uuid not null references public.writing_unit_versions(id));
create table public.writing_session_checks (id uuid primary key default gen_random_uuid(),
  session_id uuid not null references public.writing_sessions(id));
create table public.writing_issue_events (id uuid primary key default gen_random_uuid(),
  evaluation_id uuid not null references public.writing_evaluations(id),
  predecessor_issue_event_id uuid references public.writing_issue_events(id));
create table public.writing_issue_review_events (id uuid primary key default gen_random_uuid(),
  issue_event_id uuid not null references public.writing_issue_events(id));
create table public.writing_issue_projections (id uuid primary key default gen_random_uuid(),
  issue_event_id uuid not null references public.writing_issue_events(id),
  override_review_event_id uuid references public.writing_issue_review_events(id));
create table public.writing_issue_resolution_events (id uuid primary key default gen_random_uuid(),
  issue_event_id uuid not null references public.writing_issue_events(id),
  resolving_version_id uuid not null references public.writing_unit_versions(id),
  resolving_evaluation_id uuid not null references public.writing_evaluations(id),
  successor_issue_event_id uuid references public.writing_issue_events(id));
create table public.user_topic_mastery_evidence (id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles(id), evidence_key text not null,
  supersedes_evidence_key text,
  issue_projection_id uuid references public.writing_issue_projections(id),
  review_event_id uuid references public.writing_issue_review_events(id),
  unique (user_id, evidence_key),
  foreign key (user_id, supersedes_evidence_key)
    references public.user_topic_mastery_evidence(user_id, evidence_key));
create table public.writing_evaluation_jobs (id uuid primary key default gen_random_uuid(),
  evaluation_id uuid not null references public.writing_evaluations(id));
create table public.writing_mastery_shadow (id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles(id),
  evaluation_id uuid not null references public.writing_evaluations(id),
  issue_projection_id uuid references public.writing_issue_projections(id));
create table public.writing_mastery_outbox (id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles(id),
  evaluation_id uuid references public.writing_evaluations(id),
  review_event_id uuid references public.writing_issue_review_events(id));
create table public.writing_language_evaluator_runs (id uuid primary key default gen_random_uuid(),
  evaluation_id uuid references public.writing_evaluations(id) on delete no action,
  unit_version_id uuid references public.writing_unit_versions(id) on delete no action);

do $$ declare t text; begin
  foreach t in array array[{", ".join(repr(t) for t in _IMMUTABLE)}] loop
    execute format('create trigger %I before update or delete on public.%I '
      || 'for each row execute function public.ewp_forbid_mutation()', 'ewp_immutable_' || t, t);
  end loop;
end $$;

grant usage on schema public to authenticated, service_role;
grant select, update on public.profiles to authenticated;
grant all on all tables in schema public to service_role;
"""


def _history(uid: str) -> str:
    """One full writing history for a learner, touching every table."""
    return f"""
    do $$ declare s uuid; u uuid; v uuid; e uuid; i1 uuid; i2 uuid; r uuid; p uuid; begin
      insert into public.writing_sessions (user_id) values ('{uid}') returning id into s;
      insert into public.writing_session_units (session_id) values (s) returning id into u;
      insert into public.writing_unit_versions (unit_id, body) values (u, 'essay') returning id into v;
      insert into public.writing_evaluations (unit_version_id) values (v) returning id into e;
      insert into public.writing_session_checks (session_id) values (s);
      insert into public.writing_issue_events (evaluation_id) values (e) returning id into i1;
      insert into public.writing_issue_events (evaluation_id, predecessor_issue_event_id) values (e, i1) returning id into i2;
      insert into public.writing_issue_review_events (issue_event_id) values (i1) returning id into r;
      insert into public.writing_issue_projections (issue_event_id, override_review_event_id) values (i1, r) returning id into p;
      insert into public.writing_issue_resolution_events
        (issue_event_id, resolving_version_id, resolving_evaluation_id, successor_issue_event_id) values (i1, v, e, i2);
      insert into public.user_topic_mastery_evidence (user_id, evidence_key, issue_projection_id, review_event_id)
        values ('{uid}', 'k1', p, r);
      insert into public.user_topic_mastery_evidence (user_id, evidence_key, supersedes_evidence_key)
        values ('{uid}', 'k2', 'k1');
      insert into public.writing_evaluation_jobs (evaluation_id) values (e);
      insert into public.writing_mastery_shadow (user_id, evaluation_id, issue_projection_id) values ('{uid}', e, p);
      insert into public.writing_mastery_outbox (user_id, evaluation_id, review_event_id) values ('{uid}', e, r);
      insert into public.writing_language_evaluator_runs (evaluation_id, unit_version_id) values (e, v);
    end $$;
    """


def _drop() -> None:
    _psql(
        "drop function if exists public.privacy_erase_writing_history(uuid);"
        + "".join(f"drop table if exists public.{t} cascade;" for t in _OWNED)
        + "drop function if exists public.fn_profiles_protect_privacy_columns() cascade;"
        "drop function if exists public.ewp_forbid_mutation() cascade;"
    )


@pytest.fixture()
def db():
    _drop()
    _psql(_SETUP)
    _psql(
        f"insert into public.profiles (id, full_name) values ('{_U1}', 'One'), ('{_U2}', 'Two');"
        + _history(_U1) + _history(_U2)
    )
    _apply()
    _apply()  # idempotent
    try:
        yield
    finally:
        _drop()


def _as(role: str, sql: str) -> str:
    claims = '{"role": "%s", "sub": "%s"}' % (role, _U1)
    return (
        f"begin; set local role {role}; "
        f"select set_config('request.jwt.claims', '{claims}', true); {sql}; commit;"
    )


def test_columns_trigger_and_log_table_exist(db):
    cols = _psql(
        "select string_agg(column_name, ',' order by column_name) from information_schema.columns "
        "where table_schema='public' and table_name='profiles' "
        "and column_name in ('deletion_scheduled_at','data_exported_at')"
    )
    assert cols == "data_exported_at,deletion_scheduled_at"
    assert _psql(
        "select count(*) from pg_trigger where tgrelid='public.profiles'::regclass "
        "and tgname='tg_profiles_protect_privacy_columns'"
    ) == "1"
    assert _psql("select relrowsecurity from pg_class where oid='public.account_deletion_log'::regclass") == "t"
    assert _psql("select count(*) from pg_policies where tablename='account_deletion_log'") == "0"


def test_a_learner_cannot_cancel_a_deletion_or_reset_the_export_limit(db):
    _psql(_as("service_role", f"update public.profiles set deletion_scheduled_at='2026-12-27T00:00:00Z', "
                              f"data_exported_at='2026-12-20T00:00:00Z' where id='{_U1}'"))
    assert _psql(f"select deletion_scheduled_at is not null from public.profiles where id='{_U1}'") == "t"
    # The learner's own UPDATE lands for other columns and is ignored for these.
    _psql(_as("authenticated", f"update public.profiles set full_name='Renamed', deletion_scheduled_at=null, "
                               f"data_exported_at=null where id='{_U1}'"))
    row = _psql(
        "select full_name, deletion_scheduled_at is not null, data_exported_at is not null "
        f"from public.profiles where id='{_U1}'"
    )
    assert row == "Renamed|t|t"
    _psql(_as("service_role", f"update public.profiles set deletion_scheduled_at=null where id='{_U1}'"))
    assert _psql(f"select deletion_scheduled_at is null from public.profiles where id='{_U1}'") == "t"


def test_client_roles_cannot_touch_the_log(db):
    _psql(f"insert into public.account_deletion_log (user_id, scheduled_for) values ('{_U1}', now())")
    for role in ("anon", "authenticated"):
        err = _psql(f"begin; set local role {role}; select count(*) from public.account_deletion_log; commit;", ok=False)
        assert "permission denied" in err
    assert _psql(_as("service_role", "select count(*) from public.account_deletion_log")).endswith("1")


def test_one_open_request_per_account(db):
    _psql(f"insert into public.account_deletion_log (user_id, scheduled_for) values ('{_U1}', now())")
    err = _psql(f"insert into public.account_deletion_log (user_id, scheduled_for) values ('{_U1}', now())", ok=False)
    assert "account_deletion_log_open_key" in err
    _psql(f"update public.account_deletion_log set cancelled_at = now() where user_id = '{_U1}'")
    _psql(f"insert into public.account_deletion_log (user_id, scheduled_for) values ('{_U1}', now())")


def test_kept_records_can_lose_their_user_link_and_survive_the_profile(db):
    _psql(
        f"insert into public.payment_history (user_id, amount) values ('{_U1}', 199);"
        f"insert into public.user_subscriptions (user_id, status) values ('{_U1}', 'active');"
        f"insert into public.marketplace_orders (user_id, amount_inr) values ('{_U1}', 499);"
        f"insert into public.marketplace_refunds (user_id, amount_inr) values ('{_U1}', 499);"
        f"insert into public.trial_claims (phone_hash, user_id) values ('h1', '{_U1}');"
        f"insert into public.study_groups (name, created_by) values ('G', '{_U1}');"
        f"insert into public.forum_reports (reporter_id, reason) values ('{_U1}', 'spam');"
    )
    cols = {"study_groups": "created_by", "forum_reports": "reporter_id"}
    for table in _KEPT:
        _psql(f"update public.{table} set {cols.get(table, 'user_id')} = null")
    _psql(f"select public.privacy_erase_writing_history('{_U1}')")
    _psql(f"delete from public.profiles where id = '{_U1}'")
    for table in _KEPT:
        assert _psql(f"select count(*) from public.{table}") == "1", table


def test_writing_history_is_still_append_only(db):
    for table in _IMMUTABLE:
        err = _psql(f"delete from public.{table}", ok=False)
        assert "append_only_violation" in err, table
    err = _psql("update public.writing_unit_versions set body = 'edited'", ok=False)
    assert "append_only_violation" in err
    # Setting the flag by hand does not unlock UPDATE.
    err = _psql(
        "begin; select set_config('app.privacy_erasure', 'on', true); "
        "update public.writing_unit_versions set body = 'edited'; commit;", ok=False,
    )
    assert "append_only_violation" in err
    # While history exists the profile cannot be deleted (no FK cascade).
    assert "violates foreign key" in _psql(f"delete from public.profiles where id = '{_U1}'", ok=False)


def test_erasure_routine_removes_one_learners_history_only(db):
    counts = _psql(f"select public.privacy_erase_writing_history('{_U1}')")
    for table in _WRITING:
        assert f'"{table}"' in counts, table
    assert '"writing_issue_events": 2' in counts and '"user_topic_mastery_evidence": 2' in counts

    assert _psql(f"select count(*) from public.writing_sessions where user_id = '{_U1}'") == "0"
    # The other learner's history is whole: one row per table (two where seeded twice).
    for table in _WRITING:
        expected = "2" if table in ("writing_issue_events", "user_topic_mastery_evidence") else "1"
        assert _psql(f"select count(*) from public.{table}") == expected, table

    # The profile can now go, and the flag did not outlive the call.
    _psql(f"delete from public.profiles where id = '{_U1}'")
    assert "append_only_violation" in _psql("delete from public.writing_unit_versions", ok=False)
    # Idempotent: a second call finds nothing.
    again = _psql(f"select public.privacy_erase_writing_history('{_U1}')")
    assert '"writing_sessions": 0' in again


def test_only_the_service_role_may_run_the_erasure_routine(db):
    for role in ("anon", "authenticated"):
        err = _psql(
            f"begin; set local role {role}; select public.privacy_erase_writing_history('{_U2}'); commit;", ok=False
        )
        assert "permission denied" in err
    assert _psql(f"select count(*) from public.writing_sessions where user_id = '{_U2}'") == "1"
    _psql(_as("service_role", f"select public.privacy_erase_writing_history('{_U2}')"))
    assert _psql(f"select count(*) from public.writing_sessions where user_id = '{_U2}'") == "0"
