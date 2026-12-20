"""Migration 345 — IPL-2: ``checked_at`` + ``assisted`` on mock_attempt_responses.

  * static: the migration is additive (two nullable/defaulted columns and their
    comments, nothing else) and holds the only ``345_*`` file;
  * behaviour (real Postgres; CI's backend job sets EWP_PG_DSN, skipped
    otherwise): on top of 135's policies and 344's lockdown, applies 345 to a
    table that already holds a row, checks the types, nullability and
    defaults, that a re-run is a no-op, and that a client still cannot write
    either column (SEC-FIX-1: server-written only).
"""
from __future__ import annotations

import pathlib
import re
import subprocess

import pytest

from tests._shared_postgres import require_shared_postgres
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
_PATH = _MIG_DIR / "345_ipl_2_check_lock.sql"
SQL = _PATH.read_text(encoding="utf-8")
BODY = re.sub(
    r"\s+", " ",
    "\n".join(line.split("--", 1)[0] for line in SQL.lower().splitlines()),
).strip()


# ── static ───────────────────────────────────────────────────────────────────

def test_number_345_is_unique():
    """Only that 345 is this file and nobody else claimed it. The former
    "and highest" half was a claim about the PR that shipped 345, so it broke
    on the next migration (346, IPL-5), as 306's and 308's tests record."""
    assert [p.name for p in _MIG_DIR.glob("345_*.sql")] == [_PATH.name]


def test_adds_exactly_the_two_columns():
    assert (
        "alter table public.mock_attempt_responses "
        "add column if not exists checked_at timestamptz null, "
        "add column if not exists assisted boolean not null default false;"
    ) in BODY
    assert BODY.count("add column") == 2


def test_columns_are_commented_with_their_decisions():
    assert "comment on column public.mock_attempt_responses.checked_at is 'ipl-b:" in BODY
    assert "comment on column public.mock_attempt_responses.assisted is 'ipl-g:" in BODY
    assert BODY.count("server-written only") == 2


def test_single_transaction_then_schema_reload():
    assert BODY.startswith("begin;")
    assert BODY.endswith("commit; select pg_notify('pgrst', 'reload schema');")


@pytest.mark.parametrize("forbidden", [
    "drop ", "grant ", "revoke ", "policy", "update ", "delete from", "insert into",
    "truncate", "alter column", "rename", "function", "trigger", "index",
])
def test_additive_only(forbidden):
    assert forbidden not in BODY


# ── behaviour (real Postgres) ────────────────────────────────────────────────

_DB = "ipl_2_345"


def _apply(dsn: str, path: pathlib.Path) -> None:
    require_shared_postgres("tests.test_ipl_2_migration._apply")
    out = subprocess.run(
        [_PSQL, dsn, "-v", "ON_ERROR_STOP=1", "-X", "-q", "-f", str(path)],
        capture_output=True, text=True,
    )
    assert out.returncode == 0, out.stderr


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
    yield dsn
    _psql(_DSN, f"DROP DATABASE IF EXISTS {_DB}")


_COLS = (
    "SELECT column_name || '|' || data_type || '|' || is_nullable || '|' || "
    "coalesce(column_default, '') FROM information_schema.columns "
    "WHERE table_schema = 'public' AND table_name = 'mock_attempt_responses' "
    "AND column_name IN ('checked_at', 'assisted') ORDER BY column_name"
)


def test_behaviour_of_345(db):
    _apply(db, _PATH)
    assert _psql(db, _COLS).splitlines() == [
        "assisted|boolean|NO|false",
        "checked_at|timestamp with time zone|YES|",
    ]
    # Existing rows: unchecked, unassisted.
    assert _psql(db, "SELECT count(*) FROM mock_attempt_responses "
                     "WHERE checked_at IS NULL AND assisted = false") == "2"

    # Idempotent re-run.
    _apply(db, _PATH)
    assert len(_psql(db, _COLS).splitlines()) == 2

    # SEC-FIX-1: a client cannot write either column (344's owner-SELECT only).
    assert _client_update_count(db, _U1, "mock_attempt_responses", "checked_at = now()") == 0
    assert _client_update_count(db, _U1, "mock_attempt_responses", "assisted = true") == 0
    # ... but still reads its own row, new columns included.
    assert _psql(db, _as_client(
        _U1, "SELECT count(*) FROM mock_attempt_responses WHERE checked_at IS NULL",
    )).splitlines()[-1] == "1"

    # The service role (FastAPI) writes them.
    _psql(db, "BEGIN; SET LOCAL ROLE service_role; "
              "UPDATE mock_attempt_responses SET checked_at = now() "
              f"WHERE attempt_id = '{_A1}' AND checked_at IS NULL; COMMIT;")
    assert _psql(db, "SELECT count(*) FROM mock_attempt_responses "
                     "WHERE checked_at IS NOT NULL") == "1"
