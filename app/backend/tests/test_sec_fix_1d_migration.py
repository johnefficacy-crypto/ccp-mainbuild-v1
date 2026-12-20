"""Migration 344 — SEC-FIX-1d: mock_attempts / mock_attempt_responses lockdown.

Two layers, as for the other SEC-FIX migrations:
  * static: pins the migration TEXT (the two FOR ALL drops, the two owner
    SELECT creates with production's names and predicates, the self-check,
    and nothing else);
  * behaviour: on a real Postgres (CI's backend job sets EWP_PG_DSN; skipped
    otherwise), reproduces migration 135's policies on minimal tables, shows a
    client CAN write its own rows there (control), applies 344 verbatim, and
    shows the client can then only read its own rows while the service role
    still writes.
The operator proves the deployed result with
app/supabase/validation/validate_sec_fix_1d.sql (docs/runbooks/sec-fix-1d.md).
"""
from __future__ import annotations

import os
import pathlib
import re
import shutil
import subprocess

import pytest

from tests._shared_postgres import require_shared_postgres

pytestmark = pytest.mark.shared_postgres

_MIG_DIR = pathlib.Path(__file__).resolve().parents[2] / "supabase" / "migrations"
_PATH = _MIG_DIR / "344_sec_fix_1d_mock_attempt_owner_lockdown.sql"
SQL = _PATH.read_text(encoding="utf-8")
BODY = re.sub(
    r"\s+", " ",
    "\n".join(line.split("--", 1)[0] for line in SQL.lower().splitlines()),
).strip()

TABLES = ("mock_attempts", "mock_attempt_responses")


# ── static ───────────────────────────────────────────────────────────────────

def test_number_344_is_unique():
    assert [p.name for p in _MIG_DIR.glob("344_*.sql")] == [_PATH.name]


@pytest.mark.parametrize("table", TABLES)
def test_replaces_for_all_policy_with_owner_select(table):
    assert f"drop policy if exists {table}_user_own on public.{table};" in BODY
    assert f"drop policy if exists {table}_owner_select on public.{table};" in BODY
    assert (
        f"create policy {table}_owner_select on public.{table} for select to authenticated using ("
        in BODY
    )
    assert f"alter table public.{table} enable row level security;" in BODY


def test_predicates_match_production():
    # LPC-1 pg_policies census (2026-12-01): owner OR admin/super_admin role.
    assert "user_id = auth.uid() or (auth.jwt() -> 'app_metadata' ->> 'role') in ('admin', 'super_admin')" in BODY
    assert (
        "attempt_id in ( select id from public.mock_attempts where user_id = auth.uid() ) "
        "or (auth.jwt() -> 'app_metadata' ->> 'role') in ('admin', 'super_admin')"
    ) in BODY


def test_exactly_two_creates_and_four_drops():
    assert BODY.count("create policy") == 2
    assert BODY.count("drop policy") == 4


def test_self_check_is_last_and_raises_on_client_write_policy():
    tail = BODY[BODY.rindex("do $$"):]
    assert "raise exception 'sec-fix-1d self-check" in tail
    assert "'insert', 'update', 'delete', 'all'" in tail
    assert "array['public', 'anon', 'authenticated']::name[]" in tail
    assert "('mock_attempts', 'mock_attempt_responses')" in tail
    assert tail.rstrip().endswith("end $$; commit;")


def test_single_transaction():
    assert BODY.startswith("begin;") and BODY.endswith("commit;")


@pytest.mark.parametrize("forbidden", [
    "grant ", "revoke ", "alter table public.mock_attempts add", "alter table public.mock_attempt_responses add",
    "drop table", "disable row level security", "delete from", "update public.", "insert into",
    "create or replace function", "create function", "truncate",
])
def test_policy_only(forbidden):
    assert forbidden not in BODY


# ── behaviour (real Postgres) ────────────────────────────────────────────────

_DSN = os.environ.get("EWP_PG_DSN")
_PSQL = shutil.which("psql")
_DB = "sec_fix_1d_344"

_U1 = "00000000-0000-0000-0000-0000000001d1"
_U2 = "00000000-0000-0000-0000-0000000001d2"
_A1 = "00000000-0000-0000-0000-00000000a1d1"
_A2 = "00000000-0000-0000-0000-00000000a1d2"

_SETUP = r"""
DO $$ BEGIN CREATE ROLE authenticated NOLOGIN; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN CREATE ROLE anon NOLOGIN; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN CREATE ROLE service_role NOLOGIN BYPASSRLS; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
CREATE SCHEMA IF NOT EXISTS auth;
CREATE OR REPLACE FUNCTION auth.uid() RETURNS uuid LANGUAGE sql STABLE AS
  $f$ SELECT NULLIF(current_setting('t.uid', true), '')::uuid $f$;
CREATE OR REPLACE FUNCTION auth.jwt() RETURNS jsonb LANGUAGE sql STABLE AS
  $f$ SELECT coalesce(NULLIF(current_setting('t.jwt', true), ''), '{}')::jsonb $f$;
GRANT USAGE ON SCHEMA public, auth TO authenticated, anon, service_role;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA auth TO authenticated, anon, service_role;
CREATE TABLE public.mock_attempts (
  id uuid PRIMARY KEY, user_id uuid NOT NULL, status text NOT NULL, score numeric);
CREATE TABLE public.mock_attempt_responses (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  attempt_id uuid NOT NULL REFERENCES public.mock_attempts(id),
  question_id text NOT NULL, selected_option_id text);
-- Supabase-default grants (LPC-1 Q4): clients hold every table privilege.
GRANT ALL ON public.mock_attempts, public.mock_attempt_responses TO authenticated, anon, service_role;
"""


def _psql(dsn: str, sql: str) -> str:
    require_shared_postgres("tests.test_sec_fix_1d_migration._psql")
    out = subprocess.run(
        [_PSQL, dsn, "-v", "ON_ERROR_STOP=1", "-X", "-q", "-At", "-c", sql],
        capture_output=True, text=True,
    )
    if out.returncode:
        raise RuntimeError(out.stderr)
    return out.stdout.strip()


def _db_dsn(dsn: str, name: str) -> str:
    scheme, rest = dsn.split("://", 1)
    head, _, tail = rest.partition("/")
    qs = tail.split("?", 1)
    return f"{scheme}://{head}/{name}" + (f"?{qs[1]}" if len(qs) > 1 else "")


def _policies_from_135() -> str:
    """Migration 135's RLS statements for the two tables, verbatim."""
    text = (_MIG_DIR / "135_mock_engine_core.sql").read_text(encoding="utf-8")
    stmts = re.findall(
        r"(alter table public\.mock_attempt(?:s|_responses) enable row level security;"
        r"|drop policy if exists \"mock_attempt(?:s|_responses)_user_own\"[^;]*;"
        r"|create policy \"mock_attempt(?:s|_responses)_user_own\".*?\);\n)",
        text, flags=re.S,
    )
    assert len(stmts) == 6, stmts
    return "\n".join(stmts)


def _as_client(uid: str, stmt: str) -> str:
    return (
        f"BEGIN; SET LOCAL ROLE authenticated; "
        f"SELECT set_config('t.uid', '{uid}', true); {stmt}; COMMIT;"
    )


@pytest.fixture(scope="module")
def db():
    if not (_DSN and _PSQL and _DSN.startswith(("postgresql://", "postgres://"))):
        pytest.skip("set EWP_PG_DSN (postgresql:// URI) and have psql to run")
    _psql(_DSN, f"DROP DATABASE IF EXISTS {_DB}")
    _psql(_DSN, f"CREATE DATABASE {_DB}")
    dsn = _db_dsn(_DSN, _DB)
    _psql(dsn, _SETUP)
    _psql(dsn, _policies_from_135())
    _psql(dsn, f"""
      INSERT INTO mock_attempts VALUES ('{_A1}', '{_U1}', 'in_progress', NULL),
                                       ('{_A2}', '{_U2}', 'in_progress', NULL);
      INSERT INTO mock_attempt_responses(attempt_id, question_id, selected_option_id)
        VALUES ('{_A1}', 'q1', 'o1'), ('{_A2}', 'q1', 'o1');
    """)
    yield dsn
    _psql(_DSN, f"DROP DATABASE IF EXISTS {_DB}")


def _client_update_count(dsn: str, uid: str, table: str, set_clause: str) -> int:
    out = _psql(dsn, _as_client(
        uid, f"WITH u AS (UPDATE {table} SET {set_clause} RETURNING 1) SELECT count(*) FROM u",
    ))
    return int(out.splitlines()[-1])


def test_behaviour_before_and_after_344(db):
    # Control: under migration 135 a client can rewrite its own rows.
    assert _client_update_count(db, _U1, "mock_attempt_responses", "selected_option_id = 'o9'") == 1
    assert _client_update_count(db, _U1, "mock_attempts", "score = 100") == 1

    out = subprocess.run(
        [_PSQL, db, "-v", "ON_ERROR_STOP=1", "-X", "-f", str(_PATH)],
        capture_output=True, text=True,
    )
    assert out.returncode == 0, out.stderr
    assert "sec-fix-1d self-check: passed" in out.stderr

    # After 344: no client write reaches a row.
    assert _client_update_count(db, _U1, "mock_attempt_responses", "selected_option_id = 'o2'") == 0
    assert _client_update_count(db, _U1, "mock_attempts", "status = 'submitted'") == 0
    assert _psql(db, _as_client(
        _U1, "WITH d AS (DELETE FROM mock_attempt_responses RETURNING 1) SELECT count(*) FROM d",
    )).splitlines()[-1] == "0"
    with pytest.raises(RuntimeError, match="row-level security"):
        _psql(db, _as_client(
            _U1, f"INSERT INTO mock_attempt_responses(attempt_id, question_id) VALUES ('{_A1}', 'q2')",
        ))
    with pytest.raises(RuntimeError, match="row-level security"):
        _psql(db, _as_client(
            _U1, f"INSERT INTO mock_attempts VALUES (gen_random_uuid(), '{_U1}', 'submitted', 100)",
        ))

    # Reads: own rows only.
    assert _psql(db, _as_client(_U1, "SELECT count(*) FROM mock_attempts")).splitlines()[-1] == "1"
    assert _psql(db, _as_client(
        _U1, "SELECT string_agg(attempt_id::text, ',') FROM mock_attempt_responses",
    )).splitlines()[-1] == _A1

    # The service role (FastAPI) still writes.
    assert _psql(db, (
        "BEGIN; SET LOCAL ROLE service_role; "
        "WITH u AS (UPDATE mock_attempt_responses SET selected_option_id = 'o3' RETURNING 1) "
        "SELECT count(*) FROM u; COMMIT;"
    )).splitlines()[-1] == "2"

    # Idempotent re-run.
    again = subprocess.run(
        [_PSQL, db, "-v", "ON_ERROR_STOP=1", "-X", "-f", str(_PATH)],
        capture_output=True, text=True,
    )
    assert again.returncode == 0, again.stderr
