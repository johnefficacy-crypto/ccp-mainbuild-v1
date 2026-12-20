"""Behavioural integration test for migration 319 (EI-VC-2), on the full chain.

Applies, in numeric order, every migration that touches
exam_competition_metrics, exam_competition_metric_evidence,
reservation_categories, exam_streams or exam_cycle_streams (``_CHAIN``, found
with ``grep -l`` over app/supabase/migrations), then 319 a second time for
idempotency, to a fresh Postgres database on top of ``_STUB``. Then exercises
what reading the SQL cannot prove:

* two streams of one (exam, cycle, phase) coexist as working and published
  rows; a second working row for the same stream is a unique violation;
* a stream of another exam is refused by trg_ecm_check_stream;
* score_basis outside raw|normalised is refused;
* the review RPC publishes per stream (both stay current) and reopen-for-edit
  keeps stream_id/score_basis/source_kind and chains version_no per stream;
* published rows freeze stream_id and score_basis;
* the vacancy sum rule ignores horizontal codes but still enforces the
  vertical split;
* a row prepared by the CMS bulk path persists source_kind='bulk_import';
* RLS stays enabled on exam_competition_metrics after the whole chain.

Stubs (_STUB) - only objects the chain references but does not create:
  roles anon / authenticated / service_role; extension pgcrypto;
  auth.users, auth.uid();
  public.tg_set_updated_at();
  tables profiles, exam_families, organizations, exams, exam_cycles,
  exam_phases, exam_phase_sections, exam_topic_coverage,
  exam_topic_score_snapshots, exam_policy_updates, exam_eligibility_rules,
  pyq_questions, pyq_options, pyq_question_topic_tags,
  syllabus_topic_mentions, syllabus_documents, document_pages,
  source_registry, document_assets, admin_audit_logs - each with only the
  columns the chain reads or writes.
Created by the chain itself (not stubbed): exam_competition_metrics (055),
extraction_runs (149), is_admin() (151), reservation_categories and
exam_competition_metric_evidence (216), exam_candidate_counts (219),
exam_streams and exam_cycle_streams (242), exam_cycle_stream_eligibility
(248), eligibility_pack_imports (318), competition_pack_imports (321).

Runs in CI on the backend job's Postgres service (``EWP_PG_DSN``): it creates
and drops its own ``ei_vc2_it`` database on that server, so it never touches
the EWP database. Skips when no database is configured.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pytest

from app.api import admin_exam_intel_cms as cms_api
from tests.persona_questions._stub import SBStub

_DSN = os.environ.get("EWP_PG_DSN")
_PSQL = shutil.which("psql")
_MIGRATIONS = Path(__file__).parents[3] / "supabase" / "migrations"
_DB = "ei_vc2_it"
_TABLES = (
    "exam_competition_metrics", "exam_competition_metric_evidence",
    "reservation_categories", "exam_streams", "exam_cycle_streams",
)
_CHAIN = (
    "055", "057", "116", "149", "151", "195", "216", "219",
    "242", "244", "248", "312", "318", "319", "321", "323", "328", "354",
)

pytestmark = [pytest.mark.shared_postgres, pytest.mark.skipif(
    not (_DSN and _PSQL),
    reason="set EWP_PG_DSN to a disposable Postgres superuser DB (and have psql) to run",
)]

_STUB = r"""
-- pgcrypto as Supabase installs it: in schema extensions, which is NOT on
-- this session's search_path (EI-VC-3-FIX2). digest() is reachable only
-- where a function pins extensions on its own path (migration 323).
create schema if not exists extensions;
create extension if not exists pgcrypto with schema extensions;
-- Roles are cluster-wide: this suite runs in its own database but on the same
-- server as the EWP suites, so create them exactly as production has them
-- (service_role BYPASSRLS). A plain service_role created here used to leak
-- into later suites, whose create-if-missing then kept the wrong shape.
do $$ begin create role anon login; exception when duplicate_object then null; end $$;
do $$ begin create role authenticated login; exception when duplicate_object then null; end $$;
do $$ begin create role service_role login bypassrls; exception when duplicate_object then null; end $$;
create schema if not exists auth;
create table auth.users (id uuid primary key default gen_random_uuid(), raw_app_meta_data jsonb default '{}');
create or replace function auth.uid() returns uuid language sql as $fn$ select null::uuid $fn$;
create table public.profiles (id uuid primary key default gen_random_uuid(), is_admin boolean default false);
create table public.exam_families (id uuid primary key default gen_random_uuid(), slug text unique, name text, metadata jsonb not null default '{}');
create table public.organizations (id uuid primary key default gen_random_uuid(), name text, type text, metadata jsonb not null default '{}', updated_at timestamptz default now());
create table public.exams (id uuid primary key default gen_random_uuid(), slug text unique, name text, exam_type text, exam_family_id uuid references public.exam_families(id), conducting_organization_id uuid references public.organizations(id), management_mode text, cadence text, is_active boolean default true, description text, metadata jsonb not null default '{}', updated_at timestamptz default now());
create table public.exam_cycles (id uuid primary key default gen_random_uuid(), exam_id uuid references public.exams(id), year int, cycle_name text, reviewer_status text, reviewed_by uuid, reviewed_at timestamptz, notification_date date, application_start date, application_end date, exam_start date, source_url text, updated_at timestamptz default now());
create table public.exam_phases (id uuid primary key default gen_random_uuid(), exam_id uuid references public.exams(id), exam_cycle_id uuid references public.exam_cycles(id), phase_slug text);
create table public.source_registry (id uuid primary key default gen_random_uuid(), is_active boolean, is_verified boolean, discovery_only boolean, source_type text);
create table public.document_assets (id uuid primary key default gen_random_uuid());
create table public.admin_audit_logs (id uuid primary key default gen_random_uuid(), actor_id uuid, actor_email text, admin_user_id uuid, action text, entity_type text, entity_id text, old_value jsonb, new_value jsonb, notes text);
create or replace function public.tg_set_updated_at() returns trigger language plpgsql as $fn$ begin new.updated_at = now(); return new; end $fn$;
create table public.exam_policy_updates (id uuid primary key default gen_random_uuid(), exam_id uuid, reviewer_status text, source_type text);
create table public.exam_topic_coverage (id uuid primary key default gen_random_uuid(), exam_id uuid, exam_cycle_id uuid, exam_phase_id uuid, topic_id uuid, section_id uuid, reviewer_status text);
create table public.exam_topic_score_snapshots (id uuid primary key default gen_random_uuid(), status text);
create table public.pyq_questions (id uuid primary key default gen_random_uuid());
create table public.pyq_options (id uuid primary key default gen_random_uuid());
create table public.pyq_question_topic_tags (id uuid primary key default gen_random_uuid());
create table public.syllabus_topic_mentions (id uuid primary key default gen_random_uuid());
create table public.exam_phase_sections (id uuid primary key default gen_random_uuid(), exam_phase_id uuid references public.exam_phases(id), subject_id uuid, section_label text);
create table public.exam_eligibility_rules (id uuid primary key default gen_random_uuid(), exam_id uuid references public.exams(id), scope text, rule_type text, reviewer_status text);
create table public.syllabus_documents (id uuid primary key default gen_random_uuid());
create table public.document_pages (id uuid primary key default gen_random_uuid());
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
  (id, exam_id, exam_cycle_id, exam_phase_id, stream_id, metric_kind, version_no, cutoff_by_category, source_basis, source_kind)
values
  ('{_M1}', '{_E1}', '{_C1}', '{_P1}', '{_S1}', 'phase_cutoff', 1, '{{"general": {{"marks": 1}}}}', 'official', 'manual'),
  ('{_M2}', '{_E1}', '{_C1}', '{_P1}', '{_S2}', 'phase_cutoff', 1, '{{"general": {{"marks": 2}}}}', 'official', 'bulk_import');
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
    for number in (*_CHAIN, "319"):  # 319 twice: idempotent second apply
        (path,) = _MIGRATIONS.glob(f"{number}_*.sql")
        _psql_file(path)
    _psql(_FIXTURES, db=_DB)
    yield
    _psql(f"drop database if exists {_DB}")


def _review(metric_id: str, expected: str, new: str) -> str:
    return _psql(
        f"select cms_review_competition_metric('{metric_id}', '{expected}', '{new}', null, '{_ACTOR}', 'a')->>'new_status'",
        db=_DB,
    ).stdout.strip()


def test_chain_is_every_migration_touching_the_tables():
    touching = sorted(
        p.name.split("_", 1)[0] for p in _MIGRATIONS.glob("[0-9]*_*.sql")
        if any(t in p.read_text() for t in _TABLES)
    )
    assert tuple(touching) == _CHAIN


def test_rls_enabled_after_full_chain():
    assert _psql(
        "select relrowsecurity from pg_class where oid = 'public.exam_competition_metrics'::regclass",
        db=_DB,
    ).stdout.strip() == "t"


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
    assert _psql(
        f"select source_kind from exam_competition_metrics where supersedes_id = '{_M2}'", db=_DB,
    ).stdout.strip() == "bulk_import"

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


def test_bulk_prepared_row_persists_source_kind_bulk_import():
    rcs = _psql("select id, code, category_axis from reservation_categories where is_active", db=_DB).stdout
    sb = SBStub({
        "exams": [{"id": _E1}],
        "exam_streams": [{"id": _S1, "exam_id": _E1}, {"id": _S2, "exam_id": _E1}],
        "reservation_categories": [
            {"id": i, "code": c, "category_axis": a, "is_active": True}
            for i, c, a in (line.split("|") for line in rcs.splitlines())
        ],
    })
    row, err = cms_api._bulk_prepare_competition_row(sb, {
        "exam_id": _E1, "exam_cycle_id": _C1, "stream_id": _S2, "vacancy_total": 7,
        "vacancy_by_category": {"general": 5, "pwbd_1": 1}, "source_basis": "official",
    }, {})
    assert err is None, err
    assert "source_kind" not in (row.get("metadata") or {})
    # Insert only the keys the API sends (as PostgREST does), so column
    # defaults apply to everything else.
    cols = ", ".join(row)
    payload = json.dumps(row).replace("'", "''")
    out = _psql(
        f"insert into exam_competition_metrics ({cols}) "
        f"select {cols} from jsonb_populate_record(null::exam_competition_metrics, '{payload}'::jsonb) "
        "returning source_kind || '|' || metric_kind || '|' || reviewer_status",
        db=_DB,
    ).stdout.strip()
    assert out == "bulk_import|cycle_summary|draft"
