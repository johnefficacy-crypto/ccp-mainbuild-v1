"""Behavioural integration test for migration 318 (EI-VC-2).

Applies 055 -> 216 -> 318 (and 318 a second time, for idempotency) to a fresh
Postgres database on top of minimal stub prerequisites, then exercises what
reading the SQL cannot prove:

* two streams of one (exam, cycle, phase) coexist as working and published
  rows; a second working row for the same stream is a unique violation;
* a stream of another exam is refused by trg_ecm_check_stream;
* score_basis outside raw|normalised is refused;
* the review RPC publishes per stream (both stay current) and reopen-for-edit
  keeps stream_id/score_basis and chains version_no per stream;
* published rows freeze stream_id and score_basis;
* the vacancy sum rule ignores horizontal codes but still enforces the
  vertical split.

Runs in CI on the backend job's Postgres service (``EWP_PG_DSN``): it creates
and drops its own ``ei_vc2_it`` database on that server, so it never touches
the EWP database. Skips when no database is configured.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pytest

_DSN = os.environ.get("EWP_PG_DSN")
_PSQL = shutil.which("psql")
_MIGRATIONS = Path(__file__).parents[3] / "supabase" / "migrations"
_DB = "ei_vc2_it"

pytestmark = pytest.mark.skipif(
    not (_DSN and _PSQL),
    reason="set EWP_PG_DSN to a disposable Postgres superuser DB (and have psql) to run",
)

_STUB = r"""
create extension if not exists pgcrypto;
do $$ begin create role anon; exception when duplicate_object then null; end $$;
do $$ begin create role authenticated; exception when duplicate_object then null; end $$;
do $$ begin create role service_role; exception when duplicate_object then null; end $$;
create schema if not exists auth;
create or replace function auth.uid() returns uuid language sql as $fn$ select null::uuid $fn$;
create table public.profiles (id uuid primary key default gen_random_uuid(), is_admin boolean default false);
create or replace function public.is_admin(uuid) returns boolean language sql as $fn$ select false $fn$;
create table public.exams (id uuid primary key default gen_random_uuid(), slug text);
create table public.exam_cycles (id uuid primary key default gen_random_uuid(), exam_id uuid references public.exams(id), year int);
create table public.exam_streams (id uuid primary key default gen_random_uuid(), exam_id uuid not null references public.exams(id), stream_key text not null, name text not null, is_active boolean default true);
create table public.exam_phases (id uuid primary key default gen_random_uuid(), exam_id uuid references public.exams(id), exam_cycle_id uuid references public.exam_cycles(id), phase_slug text, stream_id uuid references public.exam_streams(id));
create table public.source_registry (id uuid primary key default gen_random_uuid(), is_active boolean, is_verified boolean, discovery_only boolean, source_type text);
create table public.document_assets (id uuid primary key default gen_random_uuid());
create table public.admin_audit_logs (id uuid primary key default gen_random_uuid(), actor_id uuid, actor_email text, admin_user_id uuid, action text, entity_type text, entity_id text, old_value jsonb, new_value jsonb, notes text);
"""

_E1 = "00000000-0000-0000-0000-0000000000e1"
_E2 = "00000000-0000-0000-0000-0000000000e2"
_C1 = "00000000-0000-0000-0000-0000000000c1"
_P1 = "00000000-0000-0000-0000-0000000000a1"
_S1 = "00000000-0000-0000-0000-0000000000f1"
_S2 = "00000000-0000-0000-0000-0000000000f2"
_S3 = "00000000-0000-0000-0000-0000000000f3"
_ACTOR = "00000000-0000-0000-0000-00000000aaaa"
_M1 = "00000000-0000-0000-0000-000000000101"
_M2 = "00000000-0000-0000-0000-000000000102"

_FIXTURES = f"""
insert into profiles(id) values ('{_ACTOR}');
insert into exams(id, slug) values ('{_E1}', 'rbi'), ('{_E2}', 'other');
insert into exam_cycles(id, exam_id, year) values ('{_C1}', '{_E1}', 2024);
insert into exam_phases(id, exam_id, exam_cycle_id, phase_slug) values ('{_P1}', '{_E1}', '{_C1}', 'phase-i');
insert into exam_streams(id, exam_id, stream_key, name) values
  ('{_S1}', '{_E1}', 'dr-general', 'DR General'),
  ('{_S2}', '{_E1}', 'dr-depr', 'DR DEPR'),
  ('{_S3}', '{_E2}', 'x', 'X');
insert into exam_competition_metrics
  (id, exam_id, exam_cycle_id, exam_phase_id, stream_id, metric_kind, version_no, cutoff_by_category, source_basis)
values
  ('{_M1}', '{_E1}', '{_C1}', '{_P1}', '{_S1}', 'phase_cutoff', 1, '{{"general": {{"marks": 1}}}}', 'official'),
  ('{_M2}', '{_E1}', '{_C1}', '{_P1}', '{_S2}', 'phase_cutoff', 1, '{{"general": {{"marks": 2}}}}', 'official');
insert into exam_competition_metric_evidence
  (metric_id, claim_field, reservation_category_id, evidence_kind, evidence_url, claim_value)
select m, 'cutoff_by_category', (select id from reservation_categories where code = 'general'),
       'official_result', 'https://example.test/' || m, jsonb_build_object('marks', v)
from (values ('{_M1}'::uuid, 1), ('{_M2}'::uuid, 2)) t(m, v);
"""


def _dsn_for(db: str) -> str:
    parts = urlsplit(_DSN)
    return urlunsplit(parts._replace(path=f"/{db}"))


def _psql(sql: str, *, db: str | None = None, check: bool = True) -> subprocess.CompletedProcess:
    dsn = _dsn_for(db) if db else _DSN
    proc = subprocess.run(
        [_PSQL, dsn, "-v", "ON_ERROR_STOP=1", "-q", "-At", "-c", sql],
        capture_output=True, text=True,
    )
    if check:
        assert proc.returncode == 0, proc.stderr
    return proc


def _psql_file(path: Path) -> None:
    proc = subprocess.run(
        [_PSQL, _dsn_for(_DB), "-v", "ON_ERROR_STOP=1", "-q", "-f", str(path)],
        capture_output=True, text=True,
    )
    assert proc.returncode == 0, f"{path.name}: {proc.stderr}"


def _fails(sql: str, needle: str) -> None:
    proc = _psql(sql, db=_DB, check=False)
    assert proc.returncode != 0, f"expected failure for: {sql}"
    assert needle in proc.stderr, proc.stderr


@pytest.fixture(scope="module", autouse=True)
def _database():
    _psql(f"drop database if exists {_DB}")
    _psql(f"create database {_DB}")
    _psql(_STUB, db=_DB)
    for name in (
        "055_exam_competition_metrics.sql",
        "216_j3_competition_structure.sql",
        "318_ei_vc_2_stream_cutoffs.sql",
        "318_ei_vc_2_stream_cutoffs.sql",  # idempotent second apply
    ):
        _psql_file(_MIGRATIONS / name)
    _psql(_FIXTURES, db=_DB)
    yield
    _psql(f"drop database if exists {_DB}")


def _review(metric_id: str, expected: str, new: str) -> str:
    return _psql(
        f"select cms_review_competition_metric('{metric_id}', '{expected}', '{new}', null, '{_ACTOR}', 'a')->>'new_status'",
        db=_DB,
    ).stdout.strip()


def test_horizontal_categories_seeded():
    rows = _psql(
        "select code from reservation_categories where category_axis = 'horizontal' order by sort_order",
        db=_DB,
    ).stdout.split()
    assert rows == ["pwbd_1", "pwbd_2", "pwbd_3", "pwbd_4", "pwbd_5", "esm"]


def test_all_six_scope_indexes_carry_the_stream():
    defs = _psql(
        "select indexdef from pg_indexes where tablename = 'exam_competition_metrics' and indexname like 'ecm_%uq'",
        db=_DB,
    ).stdout.splitlines()
    assert len(defs) == 6
    assert all("COALESCE(stream_id" in d for d in defs), defs


def test_same_stream_second_working_row_is_a_unique_violation():
    _fails(
        f"insert into exam_competition_metrics(exam_id, exam_cycle_id, exam_phase_id, stream_id, metric_kind, version_no) "
        f"values ('{_E1}', '{_C1}', '{_P1}', '{_S1}', 'phase_cutoff', 2)",
        "ecm_working_phase_cutoff_uq",
    )


def test_stream_of_another_exam_is_refused():
    _fails(
        f"insert into exam_competition_metrics(exam_id, exam_cycle_id, exam_phase_id, stream_id, metric_kind, version_no) "
        f"values ('{_E1}', '{_C1}', '{_P1}', '{_S3}', 'phase_cutoff', 1)",
        "does not belong to exam_id",
    )


def test_score_basis_outside_enum_is_refused():
    _fails(
        f"insert into exam_competition_metrics(exam_id, exam_cycle_id, metric_kind, version_no, score_basis) "
        f"values ('{_E1}', '{_C1}', 'cycle_summary', 1, 'scaled')",
        "ecm_score_basis_value",
    )


def test_publish_per_stream_then_reopen_keeps_stream_and_freezes_published():
    for m in (_M1, _M2):
        assert _review(m, "draft", "pending_review") == "pending_review"
        assert _review(m, "pending_review", "reviewed") == "reviewed"
    current = _psql(
        f"select stream_id from exam_competition_metrics where exam_phase_id = '{_P1}' and is_current_published order by stream_id",
        db=_DB,
    ).stdout.split()
    assert current == [_S1, _S2]

    clone = _psql(
        f"select stream_id || '|' || score_basis || '|' || version_no "
        f"from cms_reopen_competition_metric_for_edit('{_M2}', 'fix', '{_ACTOR}', 'a')",
        db=_DB,
    ).stdout.strip()
    assert clone == f"{_S2}|raw|2"

    _fails(f"update exam_competition_metrics set score_basis = 'normalised' where id = '{_M1}'", "published_row_immutable")
    _fails(f"update exam_competition_metrics set stream_id = '{_S2}' where id = '{_M1}'", "published_row_immutable")


def _cycle_row_with_evidence(metric_id: str, stream: str | None, total: int, cats: dict[str, int]) -> None:
    stream_sql = f"'{stream}'" if stream else "null"
    cat_json = "{" + ", ".join(f'"{k}": {v}' for k, v in cats.items()) + "}"
    _psql(
        f"insert into exam_competition_metrics(id, exam_id, exam_cycle_id, stream_id, metric_kind, version_no, "
        f"vacancy_total, vacancy_by_category, breakdown_complete, source_basis) values "
        f"('{metric_id}', '{_E1}', '{_C1}', {stream_sql}, 'cycle_summary', 1, {total}, '{cat_json}', false, 'official');"
        f"insert into exam_competition_metric_evidence(metric_id, claim_field, evidence_kind, evidence_url, claim_value) "
        f"values ('{metric_id}', 'vacancy_total', 'official_notification', 'https://example.test/t/{metric_id}', "
        f"jsonb_build_object('vacancy_total', {total}));"
        f"insert into exam_competition_metric_evidence(metric_id, claim_field, reservation_category_id, evidence_kind, evidence_url, claim_value) "
        f"select '{metric_id}', 'vacancy_by_category', rc.id, 'official_notification', "
        f"'https://example.test/c/{metric_id}/' || rc.code, jsonb_build_object('count', (j.value::text)::int) "
        f"from jsonb_each('{cat_json}'::jsonb) j join reservation_categories rc on rc.code = j.key;",
        db=_DB,
    )


def test_vacancy_sum_rule_ignores_horizontal_codes():
    m = "00000000-0000-0000-0000-000000000201"
    _cycle_row_with_evidence(m, None, 10, {"general": 6, "obc": 4, "pwbd_1": 1, "esm": 2})
    assert _review(m, "draft", "pending_review") == "pending_review"
    assert _review(m, "pending_review", "reviewed") == "reviewed"


def test_vacancy_sum_rule_still_enforces_vertical_split():
    m = "00000000-0000-0000-0000-000000000202"
    _cycle_row_with_evidence(m, _S1, 5, {"general": 6})
    assert _review(m, "draft", "pending_review") == "pending_review"
    _fails(
        f"select cms_review_competition_metric('{m}', 'pending_review', 'reviewed', null, '{_ACTOR}', 'a')",
        "vacancy_sum_exceeds_total",
    )
