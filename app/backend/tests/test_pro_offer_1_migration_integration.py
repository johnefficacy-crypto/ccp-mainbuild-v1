"""PRO-OFFER-1 — migration 352 against a real Postgres.

Proves what the in-memory stub cannot: the migration applies (twice — it is
idempotent), ``start_pro_trial`` creates exactly one trial under real
concurrency, the one-trial-per-account index holds, and ``trial_claims`` is
closed to client roles.

Runs when SNAP_LOCK_PG_DSN points at a disposable Postgres superuser database
(CI sets it) and psql is on PATH; skipped otherwise. Everything it creates is
dropped again.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

_DSN = os.environ.get("SNAP_LOCK_PG_DSN")
_PSQL = shutil.which("psql")

pytestmark = [pytest.mark.shared_postgres, pytest.mark.skipif(
    not (_DSN and _PSQL),
    reason="set SNAP_LOCK_PG_DSN to a disposable Postgres superuser DB (and have psql in PATH)",
)]

_MIGRATION = Path(__file__).parents[2] / "supabase" / "migrations" / "352_pro_offer_1_trial.sql"
_U1 = "00000000-0000-0000-0351-000000000001"
_U2 = "00000000-0000-0000-0351-000000000002"
_PLAN = "00000000-0000-0000-0351-0000000000aa"
_HASH = "a" * 64


def _psql(sql: str, *, ok: bool = True) -> str:
    proc = subprocess.run(
        [_PSQL, _DSN, "-v", "ON_ERROR_STOP=1", "-X", "-q", "-A", "-t", "-c", sql],
        capture_output=True, text=True,
    )
    if ok:
        assert proc.returncode == 0, proc.stderr
    else:
        assert proc.returncode != 0, f"expected failure, got: {proc.stdout}"
    return proc.stdout.strip()


def _psql_file(path: Path) -> None:
    proc = subprocess.run([_PSQL, _DSN, "-v", "ON_ERROR_STOP=1", "-X", "-q", "-f", str(path)],
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr


# The two tables are this module's own stand-ins (the 350 module creates
# neither), shaped like migrations 002/014/164.
_TEARDOWN = """
drop function if exists public.start_pro_trial(uuid, text, integer);
drop table if exists public.trial_claims cascade;
drop table if exists public.user_subscriptions cascade;
drop table if exists public.subscription_plans cascade;
"""


@pytest.fixture(scope="module", autouse=True)
def _schema():
    _psql(f"""
    do $$ begin
      if not exists (select 1 from pg_roles where rolname = 'anon') then create role anon nologin; end if;
      if not exists (select 1 from pg_roles where rolname = 'authenticated') then create role authenticated nologin; end if;
      if not exists (select 1 from pg_roles where rolname = 'service_role') then create role service_role nologin bypassrls; end if;
    end $$;
    grant usage on schema public to anon, authenticated, service_role;
    {_TEARDOWN}
    create table public.subscription_plans (id uuid primary key default gen_random_uuid(), plan_code text unique);
    create table public.user_subscriptions (
      id uuid primary key default gen_random_uuid(), user_id uuid not null,
      plan_id uuid not null references public.subscription_plans(id),
      status text not null default 'active', amount_paid_inr int not null default 0,
      current_period_start timestamptz, current_period_end timestamptz);
    create unique index user_subscriptions_user_active_idx
      on public.user_subscriptions (user_id) where status in ('active', 'past_due');
    """)
    _psql_file(_MIGRATION)
    _psql_file(_MIGRATION)  # idempotent: a second run is a no-op, not an error
    yield
    _psql(_TEARDOWN)


@pytest.fixture(autouse=True)
def _clean():
    _psql(f"""
    delete from public.trial_claims; delete from public.user_subscriptions; delete from public.subscription_plans;
    insert into public.subscription_plans (id, plan_code) values ('{_PLAN}', 'pro_monthly');
    """)


def _start(user=_U1, phone_hash=_HASH) -> str:
    arg = "null" if phone_hash is None else f"'{phone_hash}'"
    return _psql(f"select outcome from public.start_pro_trial('{user}', {arg}, 30);")


def test_start_creates_an_active_30_day_trial_row_on_the_monthly_plan():
    assert _start() == "started"
    assert _psql("""
      select status || '|' || is_trial || '|' || plan_id || '|' || amount_paid_inr || '|'
             || (current_period_end - current_period_start) from public.user_subscriptions;
    """) == f"active|true|{_PLAN}|0|30 days"
    assert _psql("select user_id from public.trial_claims;") == _U1


def test_repeat_is_existing_then_used_once_it_has_ended():
    assert _start() == "started"
    assert _start() == "existing"
    _psql("update public.user_subscriptions set current_period_end = now() - interval '1 day', status = 'expired';")
    assert _start() == "used"
    assert _psql("select count(*) from public.user_subscriptions;") == "1"


def test_paid_before_and_unpaid_orders():
    _psql(f"insert into public.user_subscriptions (user_id, plan_id, status) values ('{_U1}', '{_PLAN}', 'created');")
    _psql(f"insert into public.user_subscriptions (user_id, plan_id, status) values ('{_U2}', '{_PLAN}', 'refunded');")
    assert _start(_U1) == "started"
    assert _start(_U2, None) == "paid_before"


def test_the_same_phone_on_another_account_is_refused_and_writes_nothing():
    assert _start(_U1) == "started"
    assert _start(_U2) == "phone_used"
    assert _psql("select count(*) from public.user_subscriptions;") == "1"
    assert _psql("select user_id from public.trial_claims;") == _U1
    # The claim outlives the account's rows.
    _psql("delete from public.user_subscriptions;")
    assert _start(_U2) == "phone_used"


def test_accounts_without_a_phone_each_get_one():
    assert _start(_U1, None) == "started"
    assert _start(_U2, None) == "started"
    assert _psql("select count(*) from public.trial_claims;") == "0"


def test_missing_plan_row_starts_nothing():
    _psql("delete from public.subscription_plans;")
    assert _start() == "no_plan"
    assert _psql("select (select count(*) from public.user_subscriptions) + (select count(*) from public.trial_claims);") == "0"


def test_five_parallel_starts_create_exactly_one_trial_row():
    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(lambda _: _start(), range(5)))
    assert sorted(results) == ["existing"] * 4 + ["started"]
    assert _psql("select count(*) from public.user_subscriptions where is_trial;") == "1"


def test_two_accounts_racing_for_one_phone_get_one_trial_between_them():
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda i: _start(_U1 if i % 2 else _U2), range(6)))
    assert results.count("started") == 1 and "phone_used" in results
    assert _psql("select count(*) from public.user_subscriptions where is_trial;") == "1"
    assert _psql("select count(*) from public.trial_claims;") == "1"


def test_one_trial_row_per_account_is_enforced_by_the_index():
    assert _start() == "started"
    _psql("update public.user_subscriptions set status = 'expired';")
    _psql(f"""insert into public.user_subscriptions (user_id, plan_id, status, is_trial)
              values ('{_U1}', '{_PLAN}', 'expired', true);""", ok=False)


def test_trial_claims_is_closed_to_client_roles_and_the_function_to_everyone_but_service_role():
    assert _psql("select relrowsecurity from pg_class where oid = 'public.trial_claims'::regclass;") == "t"
    assert _psql("select count(*) from pg_policies where tablename = 'trial_claims';") == "0"
    for role in ("anon", "authenticated"):
        assert _psql(f"select has_table_privilege('{role}', 'public.trial_claims', 'select');") == "f"
        assert _psql(f"select has_table_privilege('{role}', 'public.trial_claims', 'insert');") == "f"
        assert _psql(
            f"select has_function_privilege('{role}', 'public.start_pro_trial(uuid, text, integer)', 'execute');"
        ) == "f"
        _psql(f"set role {role}; select * from public.trial_claims;", ok=False)
    assert _psql("select has_table_privilege('service_role', 'public.trial_claims', 'insert');") == "t"
    assert _psql(
        "select has_function_privilege('service_role', 'public.start_pro_trial(uuid, text, integer)', 'execute');"
    ) == "t"
    assert _psql("select string_agg(column_name, ',' order by ordinal_position) from information_schema.columns "
                 "where table_name = 'trial_claims';") == "phone_hash,user_id,claimed_at"
