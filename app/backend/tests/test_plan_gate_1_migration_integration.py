"""PLAN-GATE-1 — migration 350 against a real Postgres.

Proves what the in-memory stub cannot: the migration applies (twice — it is
idempotent), ``plan_usage_consume`` is race-free under real row locks, the
RLS/grant shape is owner-read-only, and receipt numbers are sequential.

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

_MIGRATION = Path(__file__).parents[2] / "supabase" / "migrations" / "350_plan_gate_1_usage.sql"
_U1 = "00000000-0000-0000-0350-000000000001"
_U2 = "00000000-0000-0000-0350-000000000002"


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


_TEARDOWN = """
drop table if exists public.plan_usage cascade;
drop function if exists public.plan_usage_consume(uuid, text, text, integer, integer);
drop function if exists public.plan_usage_release(uuid, text, text, integer);
drop function if exists public.next_receipt_no();
drop index if exists public.payment_history_receipt_no_key;
drop index if exists public.payment_history_receipt_payment_key;
alter table if exists public.payment_history drop column if exists receipt_no;
drop sequence if exists public.payment_receipt_seq;
"""


@pytest.fixture(scope="module", autouse=True)
def _schema():
    _psql(f"""
    do $$ begin
      if not exists (select 1 from pg_roles where rolname = 'anon') then create role anon nologin; end if;
      if not exists (select 1 from pg_roles where rolname = 'authenticated') then create role authenticated nologin; end if;
      if not exists (select 1 from pg_roles where rolname = 'service_role') then create role service_role nologin bypassrls; end if;
    end $$;
    create schema if not exists auth;
    create table if not exists auth.users (id uuid primary key);
    do $$ begin
      if to_regprocedure('auth.uid()') is null then
        execute $f$create function auth.uid() returns uuid language sql stable as
          'select nullif(current_setting(''request.jwt.claim.sub'', true), '''')::uuid'$f$;
      end if;
    end $$;
    grant usage on schema auth to anon, authenticated, service_role;
    grant usage on schema public to anon, authenticated, service_role;
    create table if not exists public.payment_history (
      id uuid primary key default gen_random_uuid(), razorpay_payment_id text, status text);
    insert into auth.users (id) values ('{_U1}'), ('{_U2}') on conflict do nothing;
    {_TEARDOWN}
    """)
    _psql_file(_MIGRATION)
    _psql_file(_MIGRATION)  # idempotent: a second run is a no-op, not an error
    yield
    _psql(_TEARDOWN + f"delete from auth.users where id in ('{_U1}', '{_U2}');")


@pytest.fixture(autouse=True)
def _clean():
    _psql("delete from public.plan_usage;")


def _consume(feature="practice_q", key="2026-12-19", limit=20, amount=1, user=_U1) -> str:
    return _psql(
        f"select allowed::text || '|' || used from public.plan_usage_consume('{user}', '{feature}', '{key}', {limit}, {amount});"
    )


def test_consume_counts_up_to_the_limit_then_refuses():
    assert _consume(limit=2) == "true|1"
    assert _consume(limit=2) == "true|2"
    assert _consume(limit=2) == "false|2"
    assert _psql("select count from public.plan_usage;") == "2"


def test_amount_is_all_or_nothing():
    assert _consume(amount=10) == "true|10"
    assert _consume(amount=20) == "false|10"
    assert _consume(amount=10) == "true|20"


def test_periods_and_users_are_independent():
    assert _consume(limit=1) == "true|1"
    assert _consume(limit=1) == "false|1"
    assert _consume(limit=1, key="2026-12-20") == "true|1"
    assert _consume(limit=1, user=_U2) == "true|1"


def test_ten_parallel_consumes_at_limit_minus_one_allow_exactly_one():
    assert _consume(amount=19) == "true|19"
    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(lambda _: _consume(), range(10)))
    assert sum(r.startswith("true") for r in results) == 1
    assert _psql("select count from public.plan_usage;") == "20"


def test_release_gives_units_back_and_never_goes_negative():
    _consume(amount=3)
    assert _psql(f"select public.plan_usage_release('{_U1}', 'practice_q', '2026-12-19', 2);") == "1"
    assert _psql(f"select public.plan_usage_release('{_U1}', 'practice_q', '2026-12-19', 5);") == "0"


def test_unknown_feature_is_rejected():
    _psql(f"select * from public.plan_usage_consume('{_U1}', 'bogus', '2026-12-19', 5, 1);", ok=False)


def _as_user(user: str, sql: str, *, ok: bool = True) -> str:
    return _psql(
        "begin; select set_config('role', 'authenticated', true); "
        f"select set_config('request.jwt.claim.sub', '{user}', true); {sql} rollback;",
        ok=ok,
    )


def test_rls_owner_reads_own_rows_only_and_cannot_write():
    _consume(user=_U1)
    _consume(user=_U2)
    assert _psql("select count(*) from pg_policies where tablename = 'plan_usage';") == "1"
    assert _psql("select relrowsecurity::text from pg_class where oid = 'public.plan_usage'::regclass;") == "true"
    assert _as_user(_U1, "select user_id from public.plan_usage;").splitlines()[-1] == _U1
    _as_user(_U1, "update public.plan_usage set count = 0;", ok=False)
    _as_user(_U1, f"insert into public.plan_usage (user_id, feature, period_key) values ('{_U1}', 'ai_msg', 'x');", ok=False)
    _as_user(_U1, "delete from public.plan_usage;", ok=False)
    _as_user(_U1, f"select * from public.plan_usage_consume('{_U1}', 'practice_q', '2026-12-19', 999, 1);", ok=False)
    _as_user(_U1, f"select public.plan_usage_release('{_U1}', 'practice_q', '2026-12-19', 1);", ok=False)
    _as_user(_U1, "select public.next_receipt_no();", ok=False)


def test_receipt_numbers_are_sequential_and_unique_per_payment():
    first = _psql("select public.next_receipt_no();")
    second = _psql("select public.next_receipt_no();")
    assert first.startswith("CCP-RCPT-") and len(first.rsplit("-", 1)[1]) == 6
    assert int(second.rsplit("-", 1)[1]) == int(first.rsplit("-", 1)[1]) + 1
    _psql(f"insert into public.payment_history (razorpay_payment_id, status, receipt_no) values ('pay_it', 'captured', '{first}');")
    # The same receipt number twice, or a second receipt for one payment, is refused.
    _psql(f"insert into public.payment_history (razorpay_payment_id, status, receipt_no) values ('pay_other', 'captured', '{first}');", ok=False)
    _psql(f"insert into public.payment_history (razorpay_payment_id, status, receipt_no) values ('pay_it', 'captured', '{second}');", ok=False)
    # Event rows without a receipt are unconstrained.
    _psql("insert into public.payment_history (razorpay_payment_id, status) values ('pay_it', 'attempted'), ('pay_it', 'refunded');")
    _psql("delete from public.payment_history where razorpay_payment_id in ('pay_it', 'pay_other');")
