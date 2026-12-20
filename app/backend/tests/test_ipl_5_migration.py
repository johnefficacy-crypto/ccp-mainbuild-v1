"""Migration 346 — IPL-5: ``text_answer`` on mock_attempt_responses.

  * static: the migration is additive (one nullable column and its comment,
    nothing else) and holds the only ``346_*`` file;
  * behaviour (real Postgres; CI's backend job sets EWP_PG_DSN, skipped
    otherwise): on top of 135's policies, 344's lockdown and 345, applies 346
    to a table that already holds rows, checks the type and nullability, that a
    re-run is a no-op, and that no client role can write the column
    (SEC-FIX-1d holds: server-written only).
"""
from __future__ import annotations

import pathlib
import re

import pytest

from tests.test_ipl_2_migration import _PATH as _PATH_345
from tests.test_ipl_2_migration import _apply
from tests.test_sec_fix_1d_migration import (
    _A1,
    _A2,
    _DSN,
    _PSQL,
    _SETUP,
    _U1,
    _U2,
    _as_client,
    _client_update_count,
    _db_dsn,
    _policies_from_135,
    _psql,
)
from tests.test_sec_fix_1d_migration import _PATH as _PATH_344

pytestmark = pytest.mark.shared_postgres

_MIG_DIR = pathlib.Path(__file__).resolve().parents[2] / "supabase" / "migrations"
_PATH = _MIG_DIR / "346_ipl_5_text_answer.sql"
SQL = _PATH.read_text(encoding="utf-8")
BODY = re.sub(
    r"\s+", " ",
    "\n".join(line.split("--", 1)[0] for line in SQL.lower().splitlines()),
).strip()


# ── static ───────────────────────────────────────────────────────────────────

def test_number_346_is_unique():
    assert [p.name for p in _MIG_DIR.glob("346_*.sql")] == [_PATH.name]


def test_adds_exactly_the_one_nullable_column():
    assert (
        "alter table public.mock_attempt_responses "
        "add column if not exists text_answer text null;"
    ) in BODY
    assert BODY.count("add column") == 1


def test_column_is_commented_with_its_decision():
    assert "comment on column public.mock_attempt_responses.text_answer is 'ipl-5:" in BODY
    assert "server-written only" in BODY


def test_single_transaction_then_schema_reload():
    assert BODY.startswith("begin;")
    assert BODY.endswith("commit; select pg_notify('pgrst', 'reload schema');")


@pytest.mark.parametrize("forbidden", [
    "drop ", "grant ", "revoke ", "policy", "update ", "delete from", "insert into",
    "truncate", "alter column", "rename", "function", "trigger", "index", "default",
])
def test_additive_only(forbidden):
    assert forbidden not in BODY


# ── behaviour (real Postgres) ────────────────────────────────────────────────

_DB = "ipl_5_346"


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
    _apply(dsn, _PATH_344)
    _apply(dsn, _PATH_345)
    yield dsn
    _psql(_DSN, f"DROP DATABASE IF EXISTS {_DB}")


_COLS = (
    "SELECT column_name || '|' || data_type || '|' || is_nullable || '|' || "
    "coalesce(column_default, '') FROM information_schema.columns "
    "WHERE table_schema = 'public' AND table_name = 'mock_attempt_responses' "
    "AND column_name = 'text_answer'"
)


def test_behaviour_of_346(db):
    _apply(db, _PATH)
    assert _psql(db, _COLS).splitlines() == ["text_answer|text|YES|"]
    # Existing rows: no typed answer.
    assert _psql(db, "SELECT count(*) FROM mock_attempt_responses WHERE text_answer IS NULL") == "2"

    # Idempotent re-run.
    _apply(db, _PATH)
    assert len(_psql(db, _COLS).splitlines()) == 1

    # SEC-FIX-1d: no client role can write the column (owner-SELECT only).
    assert _client_update_count(db, _U1, "mock_attempt_responses", "text_answer = 'x'") == 0
    assert _psql(db, "SELECT count(*) FROM mock_attempt_responses WHERE text_answer IS NOT NULL") == "0"
    for role in ("anon", "authenticated"):
        out = _psql(db, f"""
          SELECT count(*) FROM pg_policies
           WHERE schemaname = 'public' AND tablename = 'mock_attempt_responses'
             AND cmd IN ('INSERT', 'UPDATE', 'DELETE', 'ALL')
             AND roles && ARRAY['public', '{role}']::name[]
        """)
        assert out == "0", role
    # anon: refused outright or zero rows, never a write.
    try:
        out = _psql(db, "BEGIN; SET LOCAL ROLE anon; WITH u AS (UPDATE mock_attempt_responses "
                        "SET text_answer = 'x' RETURNING 1) SELECT count(*) FROM u; COMMIT;")
        assert out.splitlines()[-1] in ("0", "COMMIT") and "1" not in out.splitlines()[:-1]
    except RuntimeError as exc:
        assert "permission denied" in str(exc) or "row-level security" in str(exc)
    assert _psql(db, "SELECT count(*) FROM mock_attempt_responses WHERE text_answer IS NOT NULL") == "0"
    # ... but the owner still reads its own row, new column included.
    assert _psql(db, _as_client(
        _U1, "SELECT count(*) FROM mock_attempt_responses WHERE text_answer IS NULL",
    )).splitlines()[-1] == "1"

    # The service role (FastAPI) writes it.
    _psql(db, "BEGIN; SET LOCAL ROLE service_role; "
              "UPDATE mock_attempt_responses SET text_answer = 'abate' "
              f"WHERE attempt_id = '{_A1}'; COMMIT;")
    assert _psql(db, "SELECT count(*) FROM mock_attempt_responses WHERE text_answer = 'abate'") == "1"
