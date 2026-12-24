"""REG-DEDUP-2 — migration 366 and its census / verify SQL against a real Postgres.

Applies 366 twice to minimal copies of the tables it reads. Works in a database
of its own (created and dropped here), so it cannot collide with the other
modules' stand-in tables. Runs when SNAP_LOCK_PG_DSN points at a disposable
Postgres superuser database (CI sets it) and psql is on PATH; skipped otherwise.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import uuid
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pytest

from tests.test_reg_dedup_2_migration import CENSUS_PATH, MIGRATION_PATH, ROWS, RRB_ROWS, VERIFY_PATH

_DSN = os.environ.get("SNAP_LOCK_PG_DSN")
_PSQL = shutil.which("psql")

pytestmark = [pytest.mark.shared_postgres, pytest.mark.skipif(
    not (_DSN and _PSQL),
    reason="set SNAP_LOCK_PG_DSN to a disposable Postgres superuser DB (and have psql in PATH)",
)]

BPSC_OLD, RAS_OLD, POLICE, TET, TEACHER, COURT = ROWS
BPSC, RAS = ROWS[BPSC_OLD], ROWS[RAS_OLD]
UPSC = "upsc-cse"
ALL = (*ROWS, BPSC, RAS, *RRB_ROWS, UPSC)

_SCHEMA = """
create table organizations (id uuid primary key default gen_random_uuid(), name text);
create table exams (id uuid primary key default gen_random_uuid(), slug text unique not null, name text not null,
  is_active boolean not null default true, management_mode text default 'light',
  conducting_organization_id uuid references organizations(id));
create table exam_cycles (id uuid primary key default gen_random_uuid(),
  exam_id uuid not null references exams(id), cycle_name text, year int, status text, reviewer_status text default 'draft');
create table exam_phases (id uuid primary key default gen_random_uuid(),
  exam_id uuid not null references exams(id), exam_cycle_id uuid references exam_cycles(id));
create table exam_competition_metrics (id uuid primary key default gen_random_uuid(),
  exam_id uuid not null references exams(id), exam_cycle_id uuid references exam_cycles(id),
  reviewer_status text, metadata jsonb default '{}');
create table study_plans (id uuid primary key default gen_random_uuid(), user_id uuid,
  exam_id uuid references exams(id), target_exam text, status text);
create table mock_tests (id uuid primary key default gen_random_uuid(), user_id uuid, exam_id uuid references exams(id));
create table user_exam_goals (user_id uuid, exam_id uuid);
create table personal_notes (user_id uuid, exam_slug text);
create table profiles (id uuid primary key default gen_random_uuid(), target_exam text);
create table aspirant_preferences (user_id uuid, target_exams text[]);
create table admin_audit_logs (id uuid primary key default gen_random_uuid(), actor_id uuid, actor_email text,
  action text, entity_type text, entity_id text, old_value jsonb, new_value jsonb, notes text,
  created_at timestamptz default now());
"""


def _run(dsn: str, *args: str) -> subprocess.CompletedProcess:
    proc = subprocess.run([_PSQL, dsn, "-v", "ON_ERROR_STOP=1", "-X", "-q", "-A", "-t", *args],
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    return proc


@pytest.fixture
def db():
    """A fresh database with every slug seeded, active and unreferenced."""
    name = f"reg_dedup_2_{uuid.uuid4().hex[:12]}"
    _run(_DSN, "-c", f"create database {name}")
    dsn = urlunsplit(urlsplit(_DSN)._replace(path=f"/{name}"))
    try:
        _run(dsn, "-c", _SCHEMA)
        yield lambda sql: _run(dsn, "-c", sql).stdout.strip(), lambda path: _run(dsn, "-f", str(path))
    finally:
        _run(_DSN, "-c", f"drop database {name}")


def _seed(sql, slugs=ALL):
    sql("insert into exams (slug, name) values " + ", ".join(f"('{s}', '{s}')" for s in slugs))


def _hidden(sql) -> set[str]:
    return set(sql("select slug from exams where not is_active").split())


_OF = "(select id from exams where slug = '%s')"
_USER = "00000000-0000-0000-0366-000000000001"


def test_applies_twice_hides_the_six_rows_and_nothing_else(db):
    sql, apply = db
    _seed(sql)
    # Drafts and phases on an umbrella row are not learner-visible: still hidden.
    sql(f"insert into exam_cycles (exam_id, cycle_name) values ({_OF % POLICE}, 'Periodic')")
    before = sql("select slug, name, management_mode, id from exams order by slug")
    first = apply(MIGRATION_PATH)
    assert "ok (6 exam(s) hidden by this run)" in first.stderr
    assert "WARNING" not in first.stderr
    assert _hidden(sql) == set(ROWS)
    second = apply(MIGRATION_PATH)
    assert "ok (0 exam(s) hidden by this run)" in second.stderr
    assert second.stderr.count("no-op: already hidden") == 6
    assert _hidden(sql) == set(ROWS)
    assert sql("select slug, name, management_mode, id from exams order by slug") == before
    assert sql("select count(*), count(distinct entity_id) from admin_audit_logs") == "6|6"


def test_an_empty_database_is_left_alone_with_a_warning_per_row(db):
    sql, apply = db
    _seed(sql, (UPSC,))
    assert apply(MIGRATION_PATH).stderr.count("skip: row absent") == 6
    assert _hidden(sql) == set() and sql("select count(*) from admin_audit_logs") == "0"


@pytest.mark.parametrize("slug,setup,reason", [
    (POLICE, f"insert into profiles (target_exam) select id::text from exams where slug = '{POLICE}'",
     "used by a learner"),
    (TET, f"insert into aspirant_preferences values ('{_USER}', array['{TET}'])", "used by a learner"),
    (TEACHER, f"insert into study_plans (user_id, target_exam) values ('{_USER}', '{TEACHER}')",
     "used by a learner"),
    (COURT, f"insert into exam_cycles (exam_id, reviewer_status) values ({_OF % COURT}, 'verified')",
     "holds published content"),
    (BPSC_OLD, f"insert into user_exam_goals values ('{_USER}', {_OF % BPSC_OLD})", "holds more user data"),
    (BPSC_OLD, f"insert into exam_cycles (exam_id) values ({_OF % BPSC_OLD})", "holds more registry content"),
    (RAS_OLD, f"update exams set is_active = false where slug = '{RAS}'", "canonical row is not active"),
    (RAS_OLD, "insert into organizations (name) values ('a'), ('b'); "
              f"update exams set conducting_organization_id = (select id from organizations where name = 'a') where slug = '{RAS}'; "
              f"update exams set conducting_organization_id = (select id from organizations where name = 'b') where slug = '{RAS_OLD}'",
     "different conducting organizations"),
])
def test_each_guard_leaves_its_row_active_and_the_census_says_so(db, slug, setup, reason):
    sql, apply = db
    _seed(sql)
    sql(setup)
    census = apply(CENSUS_PATH).stdout
    assert next(line for line in census.splitlines()
                if line.startswith(f"{slug}|") and "|skip: " in line).endswith(reason)
    log = apply(MIGRATION_PATH).stderr
    assert reason in log and "left untouched" in log
    assert _hidden(sql) - {RAS} == set(ROWS) - {slug}


def test_census_and_verify_run_and_show_the_rrb_evidence(db):
    sql, apply = db
    _seed(sql)
    rrb = RRB_ROWS[0]
    sql(f"insert into exam_cycles (exam_id, cycle_name, year) values ({_OF % rrb}, 'RRB ALP 2024', 2024)")
    sql("insert into exam_competition_metrics (exam_id, exam_cycle_id, reviewer_status, metadata) "
        "select exam_id, id, 'reviewed', '{\"label\": \"2024-ALP\"}' from exam_cycles")
    sql(f"insert into personal_notes values ('{_USER}', '{BPSC_OLD}')")
    census = apply(CENSUS_PATH).stdout.splitlines()
    assert f"{rrb}|exam_competition_metrics|exam_id|1|1|yes: published" in census
    assert f"{rrb}|exam_cycles|exam_id|1|0|no: unpublished" in census
    assert f"{BPSC_OLD}|personal_notes|exam_slug|1|0|yes: own data" in census
    assert any(line.startswith(f"{rrb}|") and "RRB ALP 2024" in line and "2024-ALP" in line for line in census)
    assert sum(line.endswith("|hide") for line in census) == 6

    apply(MIGRATION_PATH)
    sql(f"insert into profiles (target_exam) values ('{BPSC_OLD}')")
    verify = apply(VERIFY_PATH).stdout.splitlines()
    assert sum(line.endswith("|ok") for line in verify) == 12
    assert f"{BPSC_OLD}|profiles.target_exam|1" in verify
    assert not any("STILL ACTIVE" in line or "WRONGLY HIDDEN" in line for line in verify)
