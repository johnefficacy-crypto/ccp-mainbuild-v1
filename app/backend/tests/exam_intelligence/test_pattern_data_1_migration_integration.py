"""Behavioural integration test for migration 327 (PATTERN-DATA-1) on Postgres.

Applies 327 twice (idempotency) on top of ``_STUB``: the tables 327 reads or
writes, in their live shape (030 sections and phases with the 242 stream and
287 elective columns; the four tables whose FK references a section). The plan
sent to ``commit_pattern_pack`` is built by the importer itself
(``importer.build_plan``) from the synthetic fixture pack, so the Python plan
and the SQL function are proved against each other. Proves:

* the backfill gives every existing section exactly one primary mapping row,
  and the trigger keeps it so for sections written by any other path;
* a commit updates the matched section, inserts the new one with its mapping
  rows (primary first), writes the normalised negative marking and keeps the
  source object in metadata;
* a section absent from the pack is deleted only when nothing references it:
  one with exam_topic_coverage (whose FK cascades), pyq or mock-bank rows is
  kept and reported orphan_referenced, and its coverage survives; an elective
  section is kept and reported orphan_elective;
* a phase outside the import's cycle refuses the whole commit, leaving nothing;
* RLS and grants: authenticated may only read the mapping; only service_role
  may execute the commit.

Runs in CI on the backend job's Postgres service (``EWP_PG_DSN``): it creates
and drops its own ``pattern_data_1_it`` database. Skips when no database is
configured.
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

from app.exam_intelligence.pattern_packs import importer
from tests.persona_questions._stub import SBStub

_DSN = os.environ.get("EWP_PG_DSN")
_PSQL = shutil.which("psql")
_MIGRATIONS = Path(__file__).parents[3] / "supabase" / "migrations"
_FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "pattern_packs" / "synthetic-pattern-2026.json"
_DB = "pattern_data_1_it"

pytestmark = pytest.mark.skipif(
    not (_DSN and _PSQL),
    reason="set EWP_PG_DSN to a disposable Postgres superuser DB (and have psql) to run",
)

_STUB = r"""
do $$ begin create role anon login; exception when duplicate_object then null; end $$;
do $$ begin create role authenticated login; exception when duplicate_object then null; end $$;
do $$ begin create role service_role login bypassrls; exception when duplicate_object then null; end $$;
create schema if not exists auth;
create table auth.users (id uuid primary key default gen_random_uuid());
create table public.subjects (id uuid primary key, slug text not null unique, name text not null);
create table public.exams (id uuid primary key, slug text unique, name text);
create table public.exam_cycles (id uuid primary key, exam_id uuid references public.exams(id), year int, cycle_name text);
create table public.exam_streams (id uuid primary key, exam_id uuid references public.exams(id));
create table public.exam_phases (
  id uuid primary key, exam_id uuid not null references public.exams(id),
  exam_cycle_id uuid references public.exam_cycles(id), phase_name text, phase_slug text not null,
  duration_mins integer, total_questions integer, total_marks numeric, negative_marking text,
  metadata jsonb not null default '{}', stream_id uuid references public.exam_streams(id),
  updated_at timestamptz default now());
create table public.exam_phase_sections (
  id uuid primary key default gen_random_uuid(),
  exam_phase_id uuid not null references public.exam_phases(id) on delete cascade,
  subject_id uuid not null references public.subjects(id) on delete restrict,
  section_label text not null, question_count integer, marks numeric, duration_mins integer,
  negative_marking text, difficulty_level text, weightage_percent numeric,
  sort_order integer not null default 0, metadata jsonb not null default '{}',
  created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
  stream_id uuid references public.exam_streams(id),
  selection_kind text not null default 'compulsory', elective_group text);
create unique index exam_phase_sections_phase_stream_subject_label_uidx
  on public.exam_phase_sections(exam_phase_id, stream_id, subject_id, section_label) nulls not distinct;
create table public.exam_topic_coverage (id uuid primary key default gen_random_uuid(), exam_id uuid,
  section_id uuid references public.exam_phase_sections(id) on delete cascade);
create table public.pyq_questions (id uuid primary key default gen_random_uuid(),
  section_id uuid references public.exam_phase_sections(id) on delete set null);
create table public.pyq_stimuli (id uuid primary key default gen_random_uuid(),
  section_id uuid references public.exam_phase_sections(id) on delete set null);
create table public.mock_question_bank (id uuid primary key default gen_random_uuid(), exam_id uuid,
  subject_id uuid, reviewer_status text, question_type text,
  section_id uuid references public.exam_phase_sections(id) on delete set null);
create table public.document_assets (id uuid primary key default gen_random_uuid());
create table public.admin_audit_logs (id uuid primary key default gen_random_uuid(), actor_id uuid,
  actor_email text, action text, entity_type text, entity_id text, old_value jsonb, new_value jsonb, notes text);
"""

_EXAM = "00000000-0000-0000-0000-0000000327e1"
_CYCLE = "00000000-0000-0000-0000-0000000327c1"
_OTHER_CYCLE = "00000000-0000-0000-0000-0000000327c2"
_PH1 = "00000000-0000-0000-0000-0000000327a1"
_PH2 = "00000000-0000-0000-0000-0000000327a2"
_PH_OTHER = "00000000-0000-0000-0000-0000000327a3"
_ASSET = "00000000-0000-0000-0000-0000000327d1"
_ACTOR = "00000000-0000-0000-0000-00000000cccc"
R, Q, D, E = (f"a0000000-0000-4000-8000-0000000000b{n}" for n in (1, 2, 3, 4))
S_KEEP, S_COV, S_PYQ, S_OLD, S_ELEC = (f"5ec00000-0000-4000-8000-00000000000{n}" for n in range(1, 6))
_PACK = json.loads(_FIXTURE.read_text(encoding="utf-8"))

_FIXTURES = f"""
insert into auth.users(id) values ('{_ACTOR}');
insert into subjects(id, slug, name) values ('{R}', 'reasoning', 'Reasoning'),
  ('{Q}', 'quantitative-aptitude', 'Quantitative Aptitude'), ('{D}', 'data-interpretation', 'Data Interpretation'),
  ('{E}', 'essay', 'Essay');
insert into exams(id, slug) values ('{_EXAM}', 'synthetic-pattern');
insert into exam_cycles(id, exam_id, year) values ('{_CYCLE}', '{_EXAM}', 2026), ('{_OTHER_CYCLE}', '{_EXAM}', 2025);
insert into exam_phases(id, exam_id, exam_cycle_id, phase_slug, phase_name) values
  ('{_PH1}', '{_EXAM}', '{_CYCLE}', 'phase-i', 'Phase I'),
  ('{_PH2}', '{_EXAM}', '{_CYCLE}', 'phase-ii', 'Phase II'),
  ('{_PH_OTHER}', '{_EXAM}', '{_OTHER_CYCLE}', 'phase-i', 'Phase I (2025)');
insert into exam_phase_sections(id, exam_phase_id, subject_id, section_label, negative_marking, metadata,
                                selection_kind) values
  ('{S_KEEP}', '{_PH1}', '{R}', 'Reasoning', '1/4', '{{"legacy": true}}', 'compulsory'),
  ('{S_COV}', '{_PH1}', '{Q}', 'Quantitative Aptitude', '1/4', '{{}}', 'compulsory'),
  ('{S_PYQ}', '{_PH1}', '{D}', 'Data Interpretation', '1/4', '{{}}', 'compulsory'),
  ('{S_OLD}', '{_PH1}', '{R}', 'Obsolete Test', '1/4', '{{}}', 'compulsory'),
  ('{S_ELEC}', '{_PH1}', '{E}', 'Optional Paper', null, '{{}}', 'elective');
insert into exam_topic_coverage(exam_id, section_id) values ('{_EXAM}', '{S_COV}');
insert into pyq_questions(section_id) values ('{S_PYQ}');
insert into document_assets(id) values ('{_ASSET}');
"""


def _dsn_for(db: str) -> str:
    parts = urlsplit(_DSN)
    return urlunsplit(parts._replace(path=f"/{db}"))


def _psql(sql: str, *, db: str | None = None, check: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run([_PSQL, _dsn_for(db) if db else _DSN, "-v", "ON_ERROR_STOP=1", "-q", "-At", "-c", sql],
                          capture_output=True, text=True)
    if check:
        assert proc.returncode == 0, proc.stderr
    return proc


def _q(sql: str) -> str:
    return _psql(sql, db=_DB).stdout.strip()


def _lit(value) -> str:
    return "'" + json.dumps(value).replace("'", "''") + "'::jsonb"


def _rows(sql: str) -> list[dict]:
    return json.loads(_q(f"select coalesce(json_agg(t), '[]') from ({sql}) t"))


@pytest.fixture(scope="module", autouse=True)
def _database():
    _psql(f"drop database if exists {_DB}")
    _psql(f"create database {_DB}")
    _psql(_STUB, db=_DB)
    _psql(_FIXTURES, db=_DB)
    (path,) = _MIGRATIONS.glob("327_*.sql")
    for _ in range(2):  # second apply: idempotent
        proc = subprocess.run([_PSQL, _dsn_for(_DB), "-v", "ON_ERROR_STOP=1", "-q", "-f", str(path)],
                              capture_output=True, text=True)
        assert proc.returncode == 0, proc.stderr
    yield
    _psql(f"drop database if exists {_DB}")


def _new_import(cycle: str = _CYCLE) -> str:
    import_id = str(uuid.uuid4())
    _q(f"insert into pattern_pack_imports(id, exam_id, exam_cycle_id, pack_sha256, pdf_sha256, document_id, "
       f"status, pack, created_by) values ('{import_id}', '{_EXAM}', '{cycle}', '{uuid.uuid4().hex * 2}', "
       f"'{_PACK['source']['pdf_sha256']}', '{_ASSET}', 'ready', {_lit(_PACK)}, '{_ACTOR}')")
    return import_id


def _plan(import_id: str, cycle: str = _CYCLE) -> tuple[dict, dict]:
    sb = SBStub({
        "exam_phases": _rows("select id::text, exam_id::text, exam_cycle_id::text, phase_slug, phase_name, "
                             "stream_id::text from exam_phases"),
        "subjects": _rows("select id::text, slug, name from subjects"),
        "exam_phase_sections": _rows(
            "select id::text, exam_phase_id::text, subject_id::text, section_label, stream_id::text, "
            "selection_kind from exam_phase_sections"),
        **{t: _rows(f"select id::text, section_id::text from {t}")
           for t in ("exam_topic_coverage", "pyq_questions", "pyq_stimuli")},
        "mock_question_bank": _rows("select id::text, exam_id::text, subject_id::text, reviewer_status, "
                                    "question_type, section_id::text from mock_question_bank"),
    })
    return importer.build_plan(sb, {"id": import_id, "exam_id": _EXAM, "exam_cycle_id": cycle, "pack": _PACK})


def _commit(import_id: str, plan: dict, *, check: bool = True) -> subprocess.CompletedProcess:
    return _psql(f"select commit_pattern_pack('{import_id}', {_lit(plan)}, 'PATTERN-DATA-1 integration test', "
                 f"'{_ACTOR}', 'op@example.invalid')", db=_DB, check=check)


def _primaries() -> dict[str, int]:
    return {r["section_id"]: r["n"] for r in _rows(
        "select s.id::text as section_id, count(m.*) filter (where m.is_primary) as n "
        "from exam_phase_sections s left join exam_phase_section_subjects m on m.section_id = s.id group by s.id")}


def _state() -> str:
    return _q("select (select count(*) from exam_phase_sections) || '|' || "
              "(select count(*) from exam_phase_section_subjects) || '|' || "
              "(select coalesce(string_agg(negative_marking, ',' order by id), '') from exam_phase_sections)")


def test_rls_and_grants():
    for table in ("exam_phase_section_subjects", "pattern_pack_imports"):
        assert _q(f"select relrowsecurity from pg_class where oid = 'public.{table}'::regclass") == "t"
    assert _q("select has_table_privilege('authenticated', 'public.exam_phase_section_subjects', 'select')") == "t"
    for priv in ("insert", "update", "delete"):
        assert _q(f"select has_table_privilege('authenticated', 'public.exam_phase_section_subjects', '{priv}')") == "f"
    assert _q("select has_table_privilege('authenticated', 'public.pattern_pack_imports', 'select')") == "f"
    sig = "public.commit_pattern_pack(text, jsonb, text, text, text)"
    assert _q(f"select has_function_privilege('authenticated', '{sig}', 'execute')") == "f"
    assert _q(f"select has_function_privilege('anon', '{sig}', 'execute')") == "f"
    assert _q(f"select has_function_privilege('service_role', '{sig}', 'execute')") == "t"
    policies = _q("select string_agg(policyname || ':' || cmd, ',') from pg_policies "
                  "where tablename = 'exam_phase_section_subjects'")
    assert policies == "exam_phase_section_subjects_read_authenticated:SELECT"


def test_backfill_gives_one_primary_per_section():
    primaries = _primaries()
    assert len(primaries) == 5 and set(primaries.values()) == {1}
    assert _q(f"select subject_id from exam_phase_section_subjects where section_id = '{S_KEEP}' "
              "and is_primary") == R


def test_trigger_keeps_the_primary_for_other_write_paths():
    sid = _q(f"insert into exam_phase_sections(exam_phase_id, subject_id, section_label) "
             f"values ('{_PH_OTHER}', '{Q}', 'Trigger probe') returning id")
    assert _q(f"select subject_id || ':' || is_primary from exam_phase_section_subjects "
              f"where section_id = '{sid}'") == f"{Q}:true"
    _q(f"update exam_phase_sections set subject_id = '{D}' where id = '{sid}'")
    assert _q(f"select string_agg(subject_id || ':' || is_primary, ',') from exam_phase_section_subjects "
              f"where section_id = '{sid}'") == f"{D}:true"
    _q(f"delete from exam_phase_sections where id = '{sid}'")
    assert _q(f"select count(*) from exam_phase_section_subjects where section_id = '{sid}'") == "0"


def test_a_phase_outside_the_cycle_refuses_the_whole_commit():
    import_id = _new_import()
    plan, _ = _plan(import_id)
    plan["phases"][1]["exam_phase_id"] = _PH_OTHER       # phase-ii swapped for another cycle's phase
    before = _state()
    proc = _commit(import_id, plan, check=False)
    assert proc.returncode != 0 and "phase_not_in_cycle" in proc.stderr
    assert _state() == before
    assert _q(f"select status from pattern_pack_imports where id = '{import_id}'") == "ready"
    _q(f"update pattern_pack_imports set status = 'failed' where id = '{import_id}'")


def test_commit_never_deletes_a_referenced_section():
    import_id = _new_import()
    plan, summary = _plan(import_id)
    p1 = summary["phases"][0]
    assert [s["section_id"] for s in p1["sections_to_delete"]] == [S_OLD]
    assert sorted(s["section_id"] for s in p1["orphan_referenced"]) == sorted([S_COV, S_PYQ])
    assert [s["section_id"] for s in p1["orphan_elective"]] == [S_ELEC]

    out = json.loads(_commit(import_id, plan).stdout.strip())
    commit = out["commit"]["phases"][0]
    assert [d["section_id"] for d in commit["deleted"]] == [S_OLD]
    assert {o["section_id"]: o["referenced_by"] for o in commit["orphan_referenced"]} == {
        S_COV: ["exam_topic_coverage"], S_PYQ: ["pyq_questions"]}
    assert [o["section_id"] for o in commit["orphan_elective"]] == [S_ELEC]

    ids = set(_q("select string_agg(id::text, ',') from exam_phase_sections").split(","))
    assert {S_KEEP, S_COV, S_PYQ, S_ELEC} <= ids and S_OLD not in ids
    assert _q(f"select count(*) from exam_topic_coverage where section_id = '{S_COV}'") == "1"
    assert _q(f"select count(*) from pyq_questions where section_id = '{S_PYQ}'") == "1"

    keep = _rows(f"select question_count, marks::text, negative_marking, metadata from exam_phase_sections "
                 f"where id = '{S_KEEP}'")[0]
    assert (keep["question_count"], keep["marks"], keep["negative_marking"]) == (50, "100", "-0.67")
    assert keep["metadata"]["negative_marking_source"] == {"form": "fraction", "value": "1/3"}
    assert keep["metadata"]["legacy"] is True

    new = _q("select id from exam_phase_sections where section_label = "
             "'Quantitative Aptitude and Data Interpretation'")
    assert _q(f"select string_agg(subject_id || ':' || is_primary, ',' order by is_primary desc) "
              f"from exam_phase_section_subjects where section_id = '{new}'") == f"{Q}:true,{D}:false"
    assert set(_primaries().values()) == {1}
    assert _q(f"select negative_marking || '|' || total_questions || '|' || total_marks::int "
              f"from exam_phases where id = '{_PH1}'") == "-0.67|100|200"
    assert _q(f"select negative_marking from exam_phases where id = '{_PH2}'") == "0"
    assert _q(f"select status from pattern_pack_imports where id = '{import_id}'") == "committed"
    assert _q(f"select count(*) from admin_audit_logs where action = 'pattern_pack.commit' "
              f"and entity_id = '{import_id}'") == "1"

    # Committed once: the same import cannot be committed again.
    proc = _commit(import_id, plan, check=False)
    assert proc.returncode != 0 and "import_not_ready" in proc.stderr


def test_a_second_commit_is_a_no_op_on_the_same_rows():
    import_id = _new_import()
    plan, summary = _plan(import_id)
    assert summary["phases"][0]["sections_to_delete"] == []
    assert {s["action"] for p in summary["phases"] for s in p["sections"]} == {"update"}
    before = _q("select count(*) from exam_phase_sections")
    _commit(import_id, plan)
    assert _q("select count(*) from exam_phase_sections") == before
    assert set(_primaries().values()) == {1}
