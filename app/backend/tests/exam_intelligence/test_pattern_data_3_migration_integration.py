"""Behavioural integration test for migration 333 (PATTERN-DATA-3, PAPER-TIME-1) on Postgres.

Two databases built from the same stub as the 327 test: ``pattern_data_3_it``
has 327 then 333 (applied twice: idempotent); ``pattern_data_3_base`` has 327
only. Each commit's plan is built by the importer and stored with its sha, as
the evidence check does. Proves:

* a pack with a Paper 1 grouping writes ``paper_label`` and
  ``paper_duration_mins`` to the grouped section's metadata (insert path), and
  a section outside the paper gets neither key;
* a pack without papers commits exactly as 327 does: the same rows, the same
  metadata, with no new key;
* an in-place update re-writes the keys and clears them when a later pack no
  longer groups the section;
* the paper fields are in the plan, so they change plan_sha256;
* grants as 327: only service_role executes; security definer, pinned path.

Skips when ``EWP_PG_DSN`` is not set.
"""
from __future__ import annotations

import copy
import json
import subprocess
import uuid

import pytest

from app.exam_intelligence.pattern_packs import importer
from tests.exam_intelligence import test_pattern_data_1_migration_integration as base
from tests.persona_questions._stub import SBStub

pytestmark = base.pytestmark

_IT, _BASE = "pattern_data_3_it", "pattern_data_3_base"
_EXAM, _CYCLE, _PH1, _PH2 = base._EXAM, base._CYCLE, base._PH1, base._PH2
_ASSET, _ACTOR = base._ASSET, base._ACTOR
R, Q, D, E = base.R, base.Q, base.D, base.E

_FIXTURES = f"""
insert into auth.users(id) values ('{_ACTOR}');
insert into subjects(id, slug, name) values ('{R}', 'reasoning', 'Reasoning'),
  ('{Q}', 'quantitative-aptitude', 'Quantitative Aptitude'), ('{D}', 'data-interpretation', 'Data Interpretation'),
  ('{E}', 'essay', 'Essay');
insert into exams(id, slug) values ('{_EXAM}', 'synthetic-pattern');
insert into exam_cycles(id, exam_id, year) values ('{_CYCLE}', '{_EXAM}', 2026);
insert into exam_phases(id, exam_id, exam_cycle_id, phase_slug, phase_name) values
  ('{_PH1}', '{_EXAM}', '{_CYCLE}', 'phase-i', 'Phase I'),
  ('{_PH2}', '{_EXAM}', '{_CYCLE}', 'phase-ii', 'Phase II');
insert into document_assets(id) values ('{_ASSET}');
"""


def _apply(db: str, number: str) -> None:
    (path,) = base._MIGRATIONS.glob(f"{number}_*.sql")
    proc = subprocess.run([base._PSQL, base._dsn_for(db), "-v", "ON_ERROR_STOP=1", "-q", "-f", str(path)],
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr


@pytest.fixture(scope="module", autouse=True)
def _databases():
    for db, migrations in ((_IT, ("327", "333", "333")), (_BASE, ("327",))):
        base._psql(f"drop database if exists {db}")
        base._psql(f"create database {db}")
        base._psql(base._STUB, db=db)
        base._psql(_FIXTURES, db=db)
        for number in migrations:
            _apply(db, number)
    yield
    for db in (_IT, _BASE):
        base._psql(f"drop database if exists {db}")


def _q(db: str, sql: str) -> str:
    return base._psql(sql, db=db).stdout.strip()


def _rows(db: str, sql: str) -> list[dict]:
    return json.loads(_q(db, f"select coalesce(json_agg(t), '[]') from ({sql}) t"))


def _papered(pack: dict) -> None:
    phase = pack["phases"][0]
    phase["papers"] = [{"label": "Paper 1", "duration_mins": 60}]
    phase["sections"][0]["paper"] = "Paper 1"


def _pack(edit=None) -> dict:
    pack = copy.deepcopy(base._PACK)
    if edit:
        edit(pack)
    return pack


def _plan(db: str, import_id: str, pack: dict) -> dict:
    sb = SBStub({
        "exam_phases": _rows(db, "select id::text, exam_id::text, exam_cycle_id::text, phase_slug, phase_name, "
                                 "stream_id::text from exam_phases"),
        "subjects": _rows(db, "select id::text, slug, name from subjects"),
        "exam_phase_sections": _rows(db,
            "select id::text, exam_phase_id::text, subject_id::text, section_label, stream_id::text, "
            "selection_kind from exam_phase_sections"),
        **{t: _rows(db, f"select id::text, section_id::text from {t}")
           for t in ("exam_topic_coverage", "pyq_questions", "pyq_stimuli")},
        "mock_question_bank": _rows(db, "select id::text, exam_id::text, subject_id::text, reviewer_status, "
                                        "question_type, section_id::text from mock_question_bank"),
    })
    plan, summary = importer.build_plan(sb, {"id": import_id, "exam_id": _EXAM, "exam_cycle_id": _CYCLE,
                                             "pack": pack}, with_pool=False)
    assert all(p["blocking"] == [] for p in summary["phases"]), summary
    return plan


def _commit(db: str, pack: dict, import_id: str | None = None) -> tuple[str, dict]:
    import_id = import_id or str(uuid.uuid4())
    _q(db, f"insert into pattern_pack_imports(id, exam_id, exam_cycle_id, pack_sha256, pdf_sha256, document_id, "
           f"status, pack, created_by) values ('{import_id}', '{_EXAM}', '{_CYCLE}', '{uuid.uuid4().hex * 2}', "
           f"'{pack['source']['pdf_sha256']}', '{_ASSET}', 'ready', {base._lit(pack)}, '{_ACTOR}')")
    plan = _plan(db, import_id, pack)
    _q(db, f"update pattern_pack_imports set plan = {base._lit(plan)}, "
           f"plan_sha256 = '{importer.plan_sha256(plan)}' where id = '{import_id}'")
    _q(db, f"select commit_pattern_pack('{import_id}', 'PATTERN-DATA-3 integration test', "
           f"'{_ACTOR}', 'op@example.invalid')")
    return import_id, plan


def _sections(db: str) -> dict[str, dict]:
    return {r["section_label"]: r for r in _rows(db,
        "select section_label, subject_id::text, question_count, marks::text, duration_mins, negative_marking, "
        "sort_order, selection_kind, metadata from exam_phase_sections order by section_label")}


_P1_SEC, _P1_OTHER = "Reasoning", "Quantitative Aptitude and Data Interpretation"


def test_grants_and_definer_as_327():
    sig = "public.commit_pattern_pack(text, text, text, text)"
    for role, allowed in (("service_role", "t"), ("authenticated", "f"), ("anon", "f"), ("public", "f")):
        if role == "public":
            got = _q(_IT, f"select exists (select 1 from aclexplode((select proacl from pg_proc "
                          f"where oid = '{sig}'::regprocedure)) a where a.grantee = 0)")
            assert got == "f"
        else:
            assert _q(_IT, f"select has_function_privilege('{role}', '{sig}', 'execute')") == allowed
    assert _q(_IT, f"select prosecdef from pg_proc where oid = '{sig}'::regprocedure") == "t"
    assert _q(_IT, f"select array_to_string(proconfig, ',') from pg_proc where oid = '{sig}'::regprocedure") \
        == "search_path=public"


def test_without_papers_the_commit_is_exactly_as_327():
    import_id = str(uuid.uuid4())                     # the same import id in both databases
    _commit(_BASE, _pack(), import_id)
    _commit(_IT, _pack(), import_id)
    it, before = _sections(_IT), _sections(_BASE)
    assert it == before and len(it) == 3
    for row in it.values():
        assert not {"paper_label", "paper_duration_mins"} & set(row["metadata"])


def test_a_paper_grouping_is_written_then_cleared_in_place():
    # The rows exist (previous test), so this is the update path; the insert
    # path is the next test.
    ids_before = _q(_IT, "select string_agg(id::text, ',' order by id) from exam_phase_sections")
    _commit(_IT, _pack(_papered))
    rows = _sections(_IT)
    assert rows[_P1_SEC]["metadata"]["paper_label"] == "Paper 1"
    assert rows[_P1_SEC]["metadata"]["paper_duration_mins"] == 60
    assert not {"paper_label", "paper_duration_mins"} & set(rows[_P1_OTHER]["metadata"])
    assert _q(_IT, "select string_agg(id::text, ',' order by id) from exam_phase_sections") == ids_before

    _commit(_IT, _pack())                             # a later pack without the grouping
    for row in _sections(_IT).values():
        assert not {"paper_label", "paper_duration_mins"} & set(row["metadata"])


def test_a_paper_grouping_is_written_on_insert():
    _q(_IT, "delete from exam_phase_sections")
    _commit(_IT, _pack(_papered))
    meta = _sections(_IT)[_P1_SEC]["metadata"]
    assert (meta["paper_label"], meta["paper_duration_mins"]) == ("Paper 1", 60)
    assert jsonb_type(_IT, _P1_SEC) == "number"


def jsonb_type(db: str, label: str) -> str:
    return _q(db, f"select jsonb_typeof(metadata->'paper_duration_mins') from exam_phase_sections "
                  f"where section_label = '{label}'")


def test_the_paper_fields_are_in_the_plan_and_its_sha():
    _id, plain = _commit(_IT, _pack())
    _id, papered = _commit(_IT, _pack(_papered))
    sec = papered["phases"][0]["sections"][0]
    assert (sec["paper_label"], sec["paper_duration_mins"]) == ("Paper 1", 60)
    assert "paper_label" not in plain["phases"][0]["sections"][0]
    assert importer.plan_sha256(plain) != importer.plan_sha256(papered)
    longer = copy.deepcopy(papered)
    longer["phases"][0]["sections"][0]["paper_duration_mins"] = 61
    assert importer.plan_sha256(longer) != importer.plan_sha256(papered)
