"""ANALYTICS-1 — migration 359 against a real Postgres.

Proves what a stub cannot: the migration applies (twice — it is idempotent);
a learner can neither read nor write product_events nor run the metrics
functions; the CHECKs refuse an oversized or non-object props; and the funnel,
daily and retention queries give the right numbers on a seeded set.

Runs when SNAP_LOCK_PG_DSN points at a disposable Postgres superuser database
(CI sets it) and psql is on PATH; skipped otherwise. Drops what it creates.
"""
from __future__ import annotations

import json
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

_MIGRATION = Path(__file__).parents[2] / "supabase" / "migrations" / "359_analytics_1_product_events.sql"
_FUNCTIONS = ("product_metrics_funnel", "product_metrics_daily", "product_metrics_retention")


def _u(n: int) -> str:
    return f"00000000-0000-0000-0359-{n:012d}"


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


def _json(sql: str):
    return json.loads(_psql(f"select coalesce(json_agg(t), '[]'::json) from ({sql}) t"))


def _apply() -> None:
    proc = subprocess.run(
        [_PSQL, _DSN, "-v", "ON_ERROR_STOP=1", "-X", "-q", "-f", str(_MIGRATION)],
        capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stderr


_ROLES = """
do $$ begin
  if not exists (select 1 from pg_roles where rolname = 'anon') then create role anon nologin; end if;
  if not exists (select 1 from pg_roles where rolname = 'authenticated') then create role authenticated nologin; end if;
  if not exists (select 1 from pg_roles where rolname = 'service_role') then create role service_role nologin bypassrls; end if;
end $$;
"""
_DROP = (
    "drop table if exists public.product_events cascade;"
    + "".join(f"drop function if exists public.{fn}(integer);" for fn in _FUNCTIONS)
)


@pytest.fixture(scope="module", autouse=True)
def migrated():
    _psql(_DROP)
    _psql(_ROLES)
    _apply()
    _apply()  # idempotent
    yield
    _psql(_DROP)


@pytest.fixture(autouse=True)
def empty():
    _psql("truncate public.product_events restart identity")


def _seed(rows: list[tuple]) -> None:
    """rows: (user number or None, event, props dict, days ago, hour of the India day)."""
    values = []
    for user, event, props, days_ago, hour in rows:
        uid = f"'{_u(user)}'" if user else "null"
        at = (f"((date_trunc('day', now() at time zone 'Asia/Kolkata') - interval '{days_ago} days' "
              f"+ interval '{hour} hours') at time zone 'Asia/Kolkata')")
        values.append(f"({uid}, '{event}', '{json.dumps(props)}'::jsonb, {at})")
    _psql("insert into public.product_events (user_id, event, props, created_at) values " + ",".join(values))


# ── shape and access ─────────────────────────────────────────────────────────

def test_table_indexes_and_rls():
    assert _psql("select relrowsecurity from pg_class where oid = 'public.product_events'::regclass") == "t"
    assert _psql("select count(*) from pg_policies where tablename = 'product_events'") == "0"
    indexes = _psql("select string_agg(indexdef, ' | ') from pg_indexes where tablename = 'product_events'")
    assert "(event, created_at)" in indexes and "(user_id, created_at)" in indexes
    cols = _psql("select string_agg(column_name, ',' order by ordinal_position) from information_schema.columns "
                 "where table_name = 'product_events'")
    assert cols == "id,user_id,event,props,created_at"


@pytest.mark.parametrize("role", ["anon", "authenticated"])
def test_a_learner_can_neither_read_nor_write_events(role):
    _seed([(1, "signed_up", {"method": "phone"}, 0, 10)])
    for sql in (
        "select count(*) from public.product_events",
        f"insert into public.product_events (user_id, event) values ('{_u(1)}', 'today_opened')",
        "update public.product_events set event = 'x_y'",
        "delete from public.product_events",
    ):
        assert "permission denied" in _psql(f"set role {role}; {sql}", ok=False)
    for fn in _FUNCTIONS:
        assert "permission denied" in _psql(f"set role {role}; select * from public.{fn}(7)", ok=False)


def test_the_service_role_can_write_read_and_delete_and_run_the_functions():
    _psql(f"set role service_role; insert into public.product_events (user_id, event) values ('{_u(1)}', 'today_opened')")
    assert _psql("set role service_role; select count(*) from public.product_events") == "1"
    for fn in _FUNCTIONS:
        _psql(f"set role service_role; select count(*) from public.{fn}(7)")
    _psql("set role service_role; delete from public.product_events")
    # The service role cannot rewrite history: no UPDATE grant.
    assert "permission denied" in _psql("set role service_role; update public.product_events set event = 'x_y'", ok=False)


def test_checks_refuse_bad_names_non_object_and_oversized_props():
    bad = [
        "insert into public.product_events (event) values ('Signed Up')",
        "insert into public.product_events (event) values ('x')",
        "insert into public.product_events (event, props) values ('today_opened', '[1,2]'::jsonb)",
        "insert into public.product_events (event, props) values ('today_opened', '\"free text\"'::jsonb)",
        "insert into public.product_events (event, props) values ('today_opened', "
        "jsonb_build_object('note', repeat('a', 600)))",
    ]
    for sql in bad:
        assert "violates check constraint" in _psql(sql, ok=False)
    _psql("insert into public.product_events (event) values ('today_opened')")  # user_id may be null


# ── funnel ───────────────────────────────────────────────────────────────────

def test_funnel_follows_the_people_who_signed_up_in_the_window():
    _seed([
        # sign-up starts are events, not people
        (None, "signup_started", {"method": "phone"}, 1, 9),
        (None, "signup_started", {"method": "phone"}, 2, 9),
        (None, "signup_started", {"method": "google"}, 3, 9),
        (None, "signup_started", {"method": "phone"}, 20, 9),   # outside 7 days
        # user 1: all the way
        (1, "signed_up", {"method": "phone"}, 3, 10), (1, "consent_accepted", {}, 3, 10),
        (1, "onboarding_completed", {}, 3, 11), (1, "target_exam_set", {}, 3, 11),
        (1, "plan_generated", {}, 2, 9), (1, "mock_started", {"kind": "full"}, 1, 9),
        (1, "mock_started", {"kind": "full"}, 0, 9),             # counted once
        # user 2: stops after onboarding; practice counts as the last step for user 3
        (2, "signed_up", {"method": "google"}, 2, 10), (2, "consent_accepted", {}, 2, 10),
        (2, "onboarding_completed", {}, 2, 10),
        (3, "signed_up", {"method": "phone"}, 6, 10), (3, "consent_accepted", {}, 6, 10),
        (3, "practice_started", {"kind": "subject"}, 5, 10),
        # user 4 signed up before the window: not in the 7-day funnel
        (4, "signed_up", {"method": "phone"}, 15, 10), (4, "consent_accepted", {}, 15, 10),
        (4, "plan_generated", {}, 1, 10),
    ])
    seven = {r["step"]: r["total"] for r in _json("select * from public.product_metrics_funnel(7)")}
    assert seven == {
        "signup_started": 3, "signed_up": 3, "consent_accepted": 3, "onboarding_completed": 2,
        "target_exam_set": 1, "plan_generated": 1, "first_practice_or_mock": 2,
    }
    thirty = {r["step"]: r["total"] for r in _json("select * from public.product_metrics_funnel(30)")}
    assert thirty["signup_started"] == 4 and thirty["signed_up"] == 4
    assert thirty["consent_accepted"] == 4 and thirty["plan_generated"] == 2
    order = [r["step"] for r in _json("select * from public.product_metrics_funnel(7)")]
    assert order == ["signup_started", "signed_up", "consent_accepted", "onboarding_completed",
                     "target_exam_set", "plan_generated", "first_practice_or_mock"]


def test_funnel_window_starts_at_india_midnight():
    _seed([
        (1, "signed_up", {"method": "phone"}, 0, 0),    # first minute of today, India time
        (2, "signed_up", {"method": "phone"}, 1, 23),   # yesterday evening
    ])
    today = {r["step"]: r["total"] for r in _json("select * from public.product_metrics_funnel(1)")}
    assert today["signed_up"] == 1


# ── daily ────────────────────────────────────────────────────────────────────

def test_daily_counts_per_india_day_with_empty_days_as_zero():
    _seed([
        (1, "signed_up", {"method": "phone"}, 1, 10),
        (1, "mock_started", {"kind": "full"}, 1, 11), (1, "mock_submitted", {"kind": "full"}, 1, 12),
        (2, "mock_started", {"kind": "short"}, 1, 11),
        (1, "ai_message_sent", {"mode": "model"}, 1, 13), (1, "ai_message_sent", {"mode": "model"}, 1, 13),
        (2, "ai_message_sent", {"mode": "limited"}, 1, 13),
        (None, "otp_requested", {}, 1, 9), (None, "otp_requested", {}, 1, 9), (None, "otp_requested", {}, 1, 9),
        (None, "otp_verified", {}, 1, 9), (None, "otp_failed", {"reason": "invalid_code"}, 1, 9),
        (2, "trial_started", {}, 1, 14), (2, "upgrade_prompt_shown", {"reason": "ai_msg"}, 1, 14),
        (2, "checkout_started", {"plan": "pro_monthly"}, 1, 15), (2, "payment_succeeded", {"plan": "pro_monthly"}, 1, 15),
        (3, "today_opened", {}, 0, 1),
        (3, "today_opened", {}, 0, 2),      # the same learner twice: one active learner
        (1, "today_opened", {}, 40, 10),    # outside 7 days
    ])
    rows = _json("select * from public.product_metrics_daily(7)")
    assert len(rows) == 7 and rows == sorted(rows, key=lambda r: r["day"])
    yesterday, today = rows[-2], rows[-1]
    assert {k: v for k, v in yesterday.items() if k != "day"} == {
        "signups": 1, "active_learners": 2, "mocks_started": 2, "mocks_submitted": 1,
        "ai_messages_model": 2, "ai_messages_limited": 1,
        "otp_requested": 3, "otp_verified": 1, "otp_failed": 1,
        "trials_started": 1, "upgrade_prompts_shown": 1, "checkouts_started": 1, "payments_succeeded": 1,
    }
    assert today["active_learners"] == 1 and today["signups"] == 0
    assert all(v == 0 for k, v in rows[0].items() if k != "day")


# ── retention ────────────────────────────────────────────────────────────────

def test_retention_counts_day_1_7_and_30_only_for_cohorts_old_enough():
    _seed([
        # Signed up 40 days ago: every day-N is due.
        (1, "signed_up", {"method": "phone"}, 40, 10),
        (1, "today_opened", {}, 39, 10),   # day 1
        (1, "today_opened", {}, 33, 10),   # day 7
        (1, "today_opened", {}, 10, 10),   # day 30
        (2, "signed_up", {"method": "phone"}, 40, 12),
        (2, "today_opened", {}, 39, 1),    # day 1 only
        (2, "today_opened", {}, 38, 1),    # day 2: not a measured day
        (3, "signed_up", {"method": "phone"}, 40, 12),   # never came back
        # Signed up 3 days ago: day 1 is due, day 7 and day 30 are not.
        (4, "signed_up", {"method": "google"}, 3, 10), (4, "today_opened", {}, 2, 10),
        (5, "signed_up", {"method": "google"}, 3, 10),
        # Signed up today: nothing is due yet.
        (6, "signed_up", {"method": "phone"}, 0, 1),
    ])
    rows = _json("select * from public.product_metrics_retention(8)")
    total = {k: sum(r[k] for r in rows) for k in rows[0] if k != "cohort_week"}
    assert total == {
        "signups": 6,
        "d1_due": 5, "d1_active": 3,
        "d7_due": 3, "d7_active": 1,
        "d30_due": 3, "d30_active": 1,
    }
    assert [r["cohort_week"] for r in rows] == sorted((r["cohort_week"] for r in rows), reverse=True)
    old = next(r for r in rows if r["d30_due"] == 3)
    assert (old["signups"], old["d1_active"], old["d7_active"], old["d30_active"]) == (3, 2, 1, 1)
    # A cohort outside the asked range is left out.
    assert sum(r["signups"] for r in _json("select * from public.product_metrics_retention(1)")) <= 3
