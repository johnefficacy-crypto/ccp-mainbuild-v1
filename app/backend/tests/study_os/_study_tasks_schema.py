"""CORR-FIX-1: ``study_tasks`` as the migrations define it, in a real Postgres.

The in-memory stub accepts any column, so an insert that names a column the
table does not have passes every stub test and fails in production (that is
how ``metadata`` reached ``apply_correction_task``). This helper builds the
table from the migration files themselves and inserts a payload the way
PostgREST would: an unknown column, a wrong type, a NULL in a NOT NULL column
or a CHECK violation is an error.

What is taken from the migrations: every ``CREATE TABLE`` / ``ALTER TABLE``
statement on ``public.study_tasks``, in file order, so a later migration that
adds a column is picked up without touching this file. What is left out:
foreign keys (the referenced tables are not built here), indexes, triggers and
RLS. The table lives in its own schema, never in ``public``.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import uuid
from pathlib import Path
from typing import Any

import pytest

# A helper, not a test module, but it reaches the shared CI Postgres.
pytestmark = pytest.mark.shared_postgres

SCHEMA = "corr_fix_1"
DSN = os.environ.get("SNAP_LOCK_PG_DSN")
PSQL = shutil.which("psql")
MIGRATIONS = Path(__file__).resolve().parents[3] / "supabase" / "migrations"

_STATEMENT = re.compile(
    r"\b(?:create\s+table(?:\s+if\s+not\s+exists)?|alter\s+table(?:\s+if\s+exists)?)\s+public\.study_tasks\b[^;]*;",
    re.IGNORECASE,
)
_REFERENCES = re.compile(
    r"\s+references\s+[\w.]+\s*\([^)]*\)(?:\s+on\s+(?:delete|update)\s+(?:set\s+null|set\s+default|cascade|restrict|no\s+action))*",
    re.IGNORECASE,
)
_COMMENT = re.compile(r"--[^\n]*")
_ID_NAMESPACE = uuid.UUID("00000000-0000-0000-0000-00000c0ff1c1")


def study_tasks_ddl() -> list[str]:
    """The migration statements that shape ``study_tasks``, retargeted to SCHEMA."""
    out: list[str] = []
    for path in sorted(MIGRATIONS.glob("*.sql")):
        text = _COMMENT.sub("", path.read_text(encoding="utf-8"))
        for match in _STATEMENT.finditer(text):
            statement = match.group(0)
            lowered = statement.lower()
            if "foreign key" in lowered or "row level security" in lowered:
                continue
            statement = _REFERENCES.sub("", statement)
            out.append(re.sub(r"public\.study_tasks", f"{SCHEMA}.study_tasks", statement, flags=re.IGNORECASE))
    return out


def psql(sql: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [PSQL, DSN, "-v", "ON_ERROR_STOP=1", "-X", "-q", "-A", "-t", "-c", sql],
        capture_output=True, text=True,
    )


def run(sql: str) -> str:
    proc = psql(sql)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


def build() -> None:
    ddl = study_tasks_ddl()
    assert ddl and ddl[0].lower().startswith("create table"), "study_tasks CREATE TABLE not found in migrations"
    run(f"drop schema if exists {SCHEMA} cascade; create schema {SCHEMA};\n" + "\n".join(ddl))


def drop() -> None:
    run(f"drop schema if exists {SCHEMA} cascade;")


def columns() -> dict[str, str]:
    """column name → data type, as Postgres reports them."""
    rows = run(
        "select column_name || '=' || data_type from information_schema.columns "
        f"where table_schema = '{SCHEMA}' and table_name = 'study_tasks' order by ordinal_position"
    )
    return dict(line.split("=", 1) for line in rows.splitlines() if line)


def _is_uuid(value: Any) -> bool:
    try:
        uuid.UUID(str(value))
        return True
    except (ValueError, TypeError):
        return False


def with_real_ids(payload: dict[str, Any], cols: dict[str, str]) -> dict[str, Any]:
    """Stub fixtures use ids like ``u-1``; give uuid columns a stable uuid.

    Only values in uuid-typed columns that are not already uuids are mapped.
    Keys, and every other value, are left exactly as the code produced them.
    """
    out = dict(payload)
    for key, value in payload.items():
        if cols.get(key) == "uuid" and value is not None and not _is_uuid(value):
            out[key] = str(uuid.uuid5(_ID_NAMESPACE, str(value)))
    return out


class InsertRejected(Exception):
    """Postgres refused the row, as PostgREST would have."""


def insert(payload: dict[str, Any]) -> dict[str, Any]:
    """Insert exactly these keys; return the stored row."""
    names = ", ".join(f'"{k}"' for k in payload)
    body = json.dumps(payload, default=str)
    assert "$corr$" not in body
    proc = psql(
        f"insert into {SCHEMA}.study_tasks ({names}) "
        f"select {names} from jsonb_populate_record(null::{SCHEMA}.study_tasks, $corr${body}$corr$::jsonb) "
        "returning to_jsonb(study_tasks.*)"
    )
    if proc.returncode != 0:
        raise InsertRejected(proc.stderr.strip())
    return json.loads(proc.stdout.strip().splitlines()[0])


def fetch(task_id: str) -> dict[str, Any] | None:
    out = run(f"select to_jsonb(t.*) from {SCHEMA}.study_tasks t where id = '{uuid.UUID(str(task_id))}'")
    return json.loads(out) if out else None


def delete(task_id: str) -> None:
    run(f"delete from {SCHEMA}.study_tasks where id = '{uuid.UUID(str(task_id))}'")
