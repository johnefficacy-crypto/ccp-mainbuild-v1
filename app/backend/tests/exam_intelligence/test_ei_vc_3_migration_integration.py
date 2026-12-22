"""Behavioural integration test for migration 321 (EI-VC-3), on the full chain.

Applies, in numeric order, every migration that touches the competition
tables, the stream tables or ``competition_pack_imports`` (``_CHAIN``, found
with ``grep -l`` over app/supabase/migrations), then 321 a second time for
idempotency, to a fresh Postgres database on top of ``_STUB`` (the EI-VC-2
harness stub). The plan sent to ``commit_competition_pack`` is built by the
importer itself (``importer.build_plan``) from the synthetic fixture pack, so
the Python plan and the SQL function are proved against each other. Proves:

* a failure part-way through the plan (an unknown category on the last
  metric's evidence, after a stream and earlier metrics were inserted) leaves
  nothing: no stream, no metric, no evidence, the import still ``ready``;
* a commit creates the new stream active with pack provenance, draft v1
  ``bulk_import`` metrics with ``pack_import_id`` and ``source_page``, and one
  primary evidence row per value with the official evidence kind and the
  claim_value shapes the review gate compares;
* a committed import cannot be committed again; a second import aimed at an
  occupied scope is refused with ``scope_occupied``; a second import naming
  the same stream_key reuses the stream;
* submit and publish of every pack metric pass through the real
  ``cms_review_competition_metric`` gate (evidence + vacancy sum);
* RLS is on for competition_pack_imports and only service_role may execute
  the commit function;
* with pgcrypto installed as Supabase installs it (schema ``extensions``, off
  the session's search_path), a commit still writes evidence through the
  digest trigger and the rows submit and publish (EI-VC-3-FIX2, migration 323).

Runs in CI on the backend job's Postgres service (``EWP_PG_DSN``): it creates
and drops its own ``ei_vc3_it`` database on that server. Skips when no
database is configured.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import uuid
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pytest

from app.exam_intelligence.competition_packs import importer
from tests.persona_questions._stub import SBStub

_DSN = os.environ.get("EWP_PG_DSN")
_PSQL = shutil.which("psql")
_MIGRATIONS = Path(__file__).parents[3] / "supabase" / "migrations"
_FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "competition_packs" / "synthetic-officers-2026.json"
_DB = "ei_vc3_it"
_TABLES = (
    "exam_competition_metrics", "exam_competition_metric_evidence",
    "reservation_categories", "exam_streams", "exam_cycle_streams", "competition_pack_imports",
)
_CHAIN = (
    "055", "057", "116", "149", "151", "195", "216", "219",
    "242", "244", "248", "312", "318", "319", "321", "323", "328", "357",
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
-- Roles are cluster-global and shared by every integration harness on the CI
-- server: create them with the attributes the other harnesses (and production)
-- use, or a later suite's CREATE ROLE hits duplicate_object and runs with a
-- service_role that cannot bypass RLS (MAIN-FIX-1).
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

_EXAM = "00000000-0000-0000-0000-0000000003e1"
_CYCLE = "00000000-0000-0000-0000-0000000003c1"
_PRELIMS = "00000000-0000-0000-0000-0000000003a1"
_GENERAL = "00000000-0000-0000-0000-0000000003f1"
_ASSET = "00000000-0000-0000-0000-0000000003d1"
_ACTOR = "00000000-0000-0000-0000-00000000bbbb"
_PACK = json.loads(_FIXTURE.read_text(encoding="utf-8"))

_FIXTURES = f"""
insert into auth.users(id) values ('{_ACTOR}');
insert into profiles(id) values ('{_ACTOR}');
insert into exams(id, slug) values ('{_EXAM}', 'synthetic-officers');
insert into exam_cycles(id, exam_id, year) values ('{_CYCLE}', '{_EXAM}', 2026);
insert into exam_phases(id, exam_id, exam_cycle_id, phase_slug) values ('{_PRELIMS}', '{_EXAM}', '{_CYCLE}', 'prelims');
insert into exam_streams(id, exam_id, stream_key, name) values ('{_GENERAL}', '{_EXAM}', 'general', 'General');
insert into document_assets(id) values ('{_ASSET}');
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


def _q(sql: str) -> str:
    return _psql(sql, db=_DB).stdout.strip()


def _psql_file(path: Path) -> None:
    proc = subprocess.run(
        [_PSQL, _dsn_for(_DB), "-v", "ON_ERROR_STOP=1", "-q", "-f", str(path)],
        capture_output=True, text=True,
    )
    assert proc.returncode == 0, f"{path.name}: {proc.stderr}"


def _lit(value) -> str:
    return "'" + json.dumps(value).replace("'", "''") + "'::jsonb"


@pytest.fixture(scope="module", autouse=True)
def _database():
    _psql(f"drop database if exists {_DB}")
    _psql(f"create database {_DB}")
    _psql(_STUB, db=_DB)
    for number in (*_CHAIN, "321"):  # 321 twice: idempotent second apply
        (path,) = _MIGRATIONS.glob(f"{number}_*.sql")
        _psql_file(path)
    _psql(_FIXTURES, db=_DB)
    yield
    _psql(f"drop database if exists {_DB}")


def _new_import(pack: dict, cycle: str = _CYCLE) -> str:
    """A ``ready`` import row, as stage + refresh leave it."""
    import_id = str(uuid.uuid4())
    _q(f"insert into competition_pack_imports(id, exam_id, exam_cycle_id, pack_sha256, pdf_sha256, "
       f"document_id, status, pack, created_by) values ('{import_id}', '{_EXAM}', '{cycle}', "
       f"'{uuid.uuid4().hex * 2}', '{pack['source']['pdf_sha256']}', '{_ASSET}', 'ready', {_lit(pack)}, '{_ACTOR}')")
    return import_id


def _plan(import_id: str, pack: dict, cycle: str = _CYCLE) -> dict:
    """The importer's own plan, from the database's current rows."""
    def rows(sql: str) -> list[dict]:
        out = _q(f"select coalesce(json_agg(t), '[]') from ({sql}) t")
        return json.loads(out)
    sb = SBStub({
        "exam_streams": rows("select id::text, exam_id::text, stream_key, name, is_active from exam_streams"),
        "exam_phases": rows("select id::text, exam_id::text, exam_cycle_id::text, phase_slug, "
                            "stream_id::text from exam_phases"),
        "exam_competition_metrics": rows(
            "select id::text, exam_id::text, exam_cycle_id::text, exam_phase_id::text, stream_id::text, "
            "metric_kind, reviewer_status, is_current_published from exam_competition_metrics"),
    })
    plan, _summary = importer.build_plan(sb, {"id": import_id, "exam_id": _EXAM, "exam_cycle_id": cycle,
                                              "pack": pack})
    return plan


def _commit(import_id: str, plan: dict, *, check: bool = True) -> subprocess.CompletedProcess:
    return _psql(
        f"select commit_competition_pack('{import_id}', {_lit(plan)}, 'EI-VC-3 integration test', "
        f"'{_ACTOR}', 'op@example.invalid')",
        db=_DB, check=check)


def _counts() -> str:
    return _q("select (select count(*) from exam_streams) || '|' || (select count(*) from exam_competition_metrics)"
              " || '|' || (select count(*) from exam_competition_metric_evidence)")


def _review(metric_id: str, expected: str, new: str) -> subprocess.CompletedProcess:
    return _psql(
        f"select cms_review_competition_metric('{metric_id}', '{expected}', '{new}', "
        f"'Checked against the synthetic notice', '{_ACTOR}', 'op@example.invalid')->>'new_status'",
        db=_DB, check=False)


# Module-level state shared by the ordered tests below.
_STATE: dict = {}


def test_chain_is_every_migration_touching_the_tables():
    touching = sorted(
        p.name.split("_", 1)[0] for p in _MIGRATIONS.glob("[0-9]*_*.sql")
        if any(t in p.read_text() for t in _TABLES)
    )
    assert tuple(touching) == _CHAIN


def test_rls_and_grants():
    assert _q("select relrowsecurity from pg_class where oid = 'public.competition_pack_imports'::regclass") == "t"
    sig = "public.commit_competition_pack(text, jsonb, text, text, text)"
    assert _q(f"select has_function_privilege('authenticated', '{sig}', 'execute')") == "f"
    assert _q(f"select has_function_privilege('anon', '{sig}', 'execute')") == "f"
    assert _q(f"select has_function_privilege('service_role', '{sig}', 'execute')") == "t"
    assert _q("select has_table_privilege('authenticated', 'public.competition_pack_imports', 'select')") == "f"


def test_a_failure_mid_plan_leaves_nothing():
    import_id = _new_import(_PACK)
    plan = _plan(import_id, _PACK)
    assert [s["stream_key"] for s in plan["streams_create"]] == ["technical"]
    # The LAST metric's evidence names a category that does not exist: the
    # stream and the first two metrics (with evidence) are inserted first.
    plan["metrics"][-1]["evidence"][-1]["category_code"] = "no_such_category"
    before = _counts()
    proc = _commit(import_id, plan, check=False)
    assert proc.returncode != 0 and "unknown_category" in proc.stderr
    assert _counts() == before
    assert _q(f"select status from competition_pack_imports where id = '{import_id}'") == "ready"
    _STATE["import_id"] = import_id


def test_commit_writes_streams_metrics_and_evidence():
    import_id = _STATE["import_id"]
    out = json.loads(_commit(import_id, _plan(import_id, _PACK)).stdout.strip())
    commit = out["commit"]
    assert commit["evidence_count"] == 8 and commit["evidence_kind"] == "official_result"
    assert len(commit["created_stream_ids"]) == 1 and commit["reused_stream_ids"] == []
    assert _q(f"select status from competition_pack_imports where id = '{import_id}'") == "committed"
    assert _q("select is_active || '|' || (metadata->>'provenance') || '|' || (metadata->>'pack_import_id') "
              "from exam_streams where stream_key = 'technical'") == f"true|competition_pack|{import_id}"

    rows = _q(
        "select metric_kind || '|' || coalesce(s.stream_key, '-') || '|' || reviewer_status || '|' || version_no "
        "|| '|' || source_kind || '|' || source_basis || '|' || source_page || '|' || (m.source_document_id = "
        f"'{_ASSET}') || '|' || (pack_import_id = '{import_id}') from exam_competition_metrics m "
        "left join exam_streams s on s.id = m.stream_id order by metric_kind, s.stream_key nulls first")
    assert rows.splitlines() == [
        "cycle_summary|-|draft|1|bulk_import|official|1|true|true",
        "cycle_summary|technical|draft|1|bulk_import|official|1|true|true",
        "phase_cutoff|general|draft|1|bulk_import|official|2|true|true",
    ]
    evidence = _q(
        "select e.claim_field || '|' || coalesce(rc.code, '-') || '|' || e.claim_value::text || '|' || "
        "e.evidence_role || '|' || e.evidence_kind || '|' || e.source_page || '|' || e.source_excerpt "
        "from exam_competition_metric_evidence e left join reservation_categories rc "
        "on rc.id = e.reservation_category_id join exam_competition_metrics m on m.id = e.metric_id "
        "where m.metric_kind = 'phase_cutoff' order by rc.code")
    assert evidence.splitlines() == [
        'cutoff_by_category|general|{"marks": 98.5}|primary|official_result|2|UR 98.50',
        'cutoff_by_category|obc|{"marks": 91}|primary|official_result|2|OBC 91.00',
    ]
    assert _q("select count(distinct document_asset_id) || '|' || bool_and(document_asset_id = "
              f"'{_ASSET}') || '|' || bool_and(created_by = '{_ACTOR}') from exam_competition_metric_evidence") \
        == "1|true|true"
    _STATE["metrics"] = [m["id"] for m in commit["metrics"]]


def test_a_committed_import_cannot_be_committed_again():
    import_id = _STATE["import_id"]
    proc = _commit(import_id, {"streams_create": [], "metrics": []}, check=False)
    assert proc.returncode != 0 and "import_not_ready" in proc.stderr


def test_an_occupied_scope_is_refused():
    import_id = _new_import(_PACK)
    plan = _plan(import_id, _PACK)
    before = _counts()
    proc = _commit(import_id, plan, check=False)
    assert proc.returncode != 0 and "scope_occupied" in proc.stderr
    assert _counts() == before


def test_a_second_pack_reuses_the_stream_by_key():
    pack = json.loads(json.dumps(_PACK))
    pack["streams"] = [{"stream_key": "technical", "name": "Technical (synthetic)"}]
    pack["metrics"] = [{"kind": "phase_cutoff", "phase_slug": "prelims", "stream_key": "technical",
                        "cutoff_by_category": {"general": {"marks": 98.5}},
                        "evidence": [{"claim_field": "cutoff_by_category", "category_code": "general",
                                      "claim_value": 98.5, "page_start": 2, "page_end": 2, "quote": "UR 98.50"}]}]
    import_id = _new_import(pack)
    plan = _plan(import_id, pack)
    assert plan["streams_create"] == []  # the importer sees the stream exists
    # Even a plan that still asks to create it (the stream appeared after the
    # dry run) reuses it in the transaction: a stream is never duplicated.
    plan["streams_create"] = [{"id": str(uuid.uuid4()), "stream_key": "technical", "name": "Technical"}]
    plan["metrics"][0]["stream_id"] = plan["streams_create"][0]["id"]
    commit = json.loads(_commit(import_id, plan).stdout.strip())["commit"]
    technical = _q("select id from exam_streams where stream_key = 'technical'")
    assert commit["reused_stream_ids"] == [technical] and commit["created_stream_ids"] == []
    assert _q("select count(*) from exam_streams where stream_key = 'technical'") == "1"
    assert commit["metrics"][0]["stream_id"] == technical
    _STATE["metrics"].append(commit["metrics"][0]["id"])


def test_submit_and_publish_through_the_real_review_gate():
    for metric_id in _STATE["metrics"]:
        proc = _review(metric_id, "draft", "pending_review")
        assert proc.returncode == 0, proc.stderr
        assert proc.stdout.strip() == "pending_review"
    for metric_id in _STATE["metrics"]:
        proc = _review(metric_id, "pending_review", "reviewed")
        assert proc.returncode == 0, proc.stderr
        assert proc.stdout.strip() == "reviewed"
    ids = ", ".join(f"'{m}'" for m in _STATE["metrics"])
    assert _q(f"select count(*) from exam_competition_metrics where id in ({ids}) "
              "and reviewer_status = 'reviewed' and is_current_published") == str(len(_STATE["metrics"]))


# ── EI-VC-3-FIX2: pgcrypto only in schema extensions (migration 323) ─────────
_CYCLE_2027 = "00000000-0000-0000-0000-0000000003c2"
_PRELIMS_2027 = "00000000-0000-0000-0000-0000000003a2"


def test_pgcrypto_is_only_in_extensions_and_off_the_session_path():
    # The harness must reproduce production, or the tests below prove nothing.
    assert _q("select string_agg(distinct n.nspname, ',') from pg_proc p join pg_namespace n "
              "on n.oid = p.pronamespace where p.proname = 'digest'") == "extensions"
    assert "extensions" not in _q("show search_path")
    assert _q("select proconfig::text from pg_proc where oid = 'public.commit_competition_pack(text, jsonb, "
              "text, text, text)'::regprocedure") == "{search_path=public}"
    for fn in ("_ecme_compute_evidence_key", "_ecce_compute_evidence_key"):
        assert _q(f"select proconfig::text from pg_proc where oid = 'public.{fn}()'::regprocedure") \
            == '{"search_path=public, extensions"}'


def test_commit_and_publish_with_pgcrypto_only_in_extensions():
    """commit_competition_pack (definer, search_path=public) inserts evidence
    whose BEFORE INSERT trigger calls digest(); without 323 this is
    ``function digest(text, unknown) does not exist``."""
    _q(f"insert into exam_cycles(id, exam_id, year) values ('{_CYCLE_2027}', '{_EXAM}', 2027); "
       f"insert into exam_phases(id, exam_id, exam_cycle_id, phase_slug) "
       f"values ('{_PRELIMS_2027}', '{_EXAM}', '{_CYCLE_2027}', 'prelims')")
    pack = json.loads(json.dumps(_PACK))
    pack["cycle"] = {"year": 2027}
    import_id = _new_import(pack, _CYCLE_2027)
    proc = _commit(import_id, _plan(import_id, pack, _CYCLE_2027), check=False)
    assert proc.returncode == 0, proc.stderr
    commit = json.loads(proc.stdout.strip())["commit"]
    metric_ids = [m["id"] for m in commit["metrics"]]
    ids = ", ".join(f"'{m}'" for m in metric_ids)
    assert _q(f"select count(*) || '|' || bool_and(evidence_key ~ '^[0-9a-f]{{64}}$') "
              f"from exam_competition_metric_evidence where metric_id in ({ids})") \
        == f"{commit['evidence_count']}|true"
    for expected, new in (("draft", "pending_review"), ("pending_review", "reviewed")):
        for metric_id in metric_ids:
            proc = _review(metric_id, expected, new)
            assert proc.returncode == 0, proc.stderr
            assert proc.stdout.strip() == new
    assert _q(f"select count(*) from exam_competition_metrics where id in ({ids}) "
              "and reviewer_status = 'reviewed' and is_current_published") == str(len(metric_ids))
