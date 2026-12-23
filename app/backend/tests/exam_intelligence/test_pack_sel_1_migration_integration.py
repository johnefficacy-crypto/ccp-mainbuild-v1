"""Behavioural integration test for migration 363 (PACK-SEL-1) on Postgres.

Two databases built from the 327 stub: ``pack_sel_1_it`` has 327, 333 then 363
(applied twice: idempotent); ``pack_sel_1_base`` has 327 and 333 only. Proves:

* the selection_kind check takes the three kinds and nothing else, and only an
  elective section needs a group;
* a pack without selection kinds commits exactly as 333 does — the same rows,
  the same metadata, no new key — and leaves a live section's selection_kind /
  elective_group / elective_choice alone;
* a pack elective is written with its group and ``elective_choice='per_mock'``
  on insert and on update; a later pack that names the section compulsory
  resets all three; a qualifying section carries no group and no marker;
* the fields are in the plan, so they change plan_sha256;
* grants as 333.

Skips when ``EWP_PG_DSN`` is not set.
"""
from __future__ import annotations

import uuid

import pytest

from app.exam_intelligence.pattern_packs import importer
from tests.exam_intelligence import test_pattern_data_1_migration_integration as base
from tests.exam_intelligence import test_pattern_data_3_migration_integration as pd3

pytestmark = base.pytestmark

_IT, _BASE = "pack_sel_1_it", "pack_sel_1_base"
_SEC, _OTHER = "Reasoning", "Quantitative Aptitude and Data Interpretation"
_TOTALS = ("total_questions", "total_marks", "negative_marking")


@pytest.fixture(scope="module", autouse=True)
def _databases():
    for db, migrations in ((_IT, ("327", "333", "363", "363")), (_BASE, ("327", "333"))):
        base._psql(f"drop database if exists {db}")
        base._psql(f"create database {db}")
        base._psql(base._STUB, db=db)
        base._psql(pd3._FIXTURES, db=db)
        for number in migrations:
            pd3._apply(db, number)
    yield
    for db in (_IT, _BASE):
        base._psql(f"drop database if exists {db}")


def _branches(pack: dict) -> None:
    for field in _TOTALS:
        pack["phases"][0].pop(field, None)
    for section in pack["phases"][0]["sections"]:
        section.update(selection_kind="elective", elective_group="branch")


def _named(kind: str):
    def edit(pack: dict) -> None:
        for section in pack["phases"][0]["sections"]:
            section["selection_kind"] = kind
    return edit


def _sections(db: str) -> dict[str, dict]:
    return {r["section_label"]: r for r in pd3._rows(db,
        "select section_label, subject_id::text, question_count, marks::text, duration_mins, negative_marking, "
        "sort_order, selection_kind, elective_group, metadata from exam_phase_sections order by section_label")}


def _kind(db: str, label: str) -> tuple:
    row = _sections(db)[label]
    return row["selection_kind"], row["elective_group"], row["metadata"].get("elective_choice")


def _insert_fails(sql: str) -> bool:
    return base._psql(sql, db=_IT, check=False).returncode != 0


def test_checks_take_three_kinds_and_a_group_only_for_an_elective():
    row = ("insert into exam_phase_sections(exam_phase_id, subject_id, section_label, selection_kind, "
           f"elective_group) values ('{pd3._PH2}', '{pd3.E}', ")
    assert not _insert_fails(row + "'chk qualifying', 'qualifying', null)")
    assert not _insert_fails(row + "'chk elective', 'elective', 'g')")
    assert _insert_fails(row + "'chk optional', 'optional', null)")
    assert _insert_fails(row + "'chk groupless', 'elective', null)")
    pd3._q(_IT, "delete from exam_phase_sections where section_label like 'chk %'")


def test_without_selection_kinds_the_commit_is_exactly_as_333():
    import_id = str(uuid.uuid4())                     # the same import id in both databases
    pd3._commit(_BASE, pd3._pack(), import_id)
    pd3._commit(_IT, pd3._pack(), import_id)
    it, before = _sections(_IT), _sections(_BASE)
    assert it == before and len(it) == 3
    for row in it.values():
        assert row["selection_kind"] == "compulsory" and row["elective_group"] is None
        assert "elective_choice" not in row["metadata"]


def test_an_elective_group_is_written_in_place_and_survives_a_pack_that_does_not_name_it():
    ids_before = pd3._q(_IT, "select string_agg(id::text, ',' order by id) from exam_phase_sections")
    pd3._commit(_IT, pd3._pack(_branches))
    assert _kind(_IT, _SEC) == _kind(_IT, _OTHER) == ("elective", "branch", "per_mock")
    assert pd3._q(_IT, "select string_agg(id::text, ',' order by id) from exam_phase_sections") == ids_before

    pd3._commit(_IT, pd3._pack())                     # a pack that names no selection_kind
    assert _kind(_IT, _SEC) == _kind(_IT, _OTHER) == ("elective", "branch", "per_mock")

    pd3._commit(_IT, pd3._pack(_named("compulsory")))  # named compulsory: reset, marker cleared
    assert _kind(_IT, _SEC) == _kind(_IT, _OTHER) == ("compulsory", None, None)


def test_selection_kinds_are_written_on_insert():
    pd3._q(_IT, "delete from exam_phase_sections")
    pd3._commit(_IT, pd3._pack(_branches))
    assert _kind(_IT, _SEC) == ("elective", "branch", "per_mock")
    pd3._q(_IT, "delete from exam_phase_sections")
    pd3._commit(_IT, pd3._pack(_named("qualifying")))
    assert _kind(_IT, _SEC) == ("qualifying", None, None)
    pd3._q(_IT, "delete from exam_phase_sections")
    pd3._commit(_IT, pd3._pack())
    assert _kind(_IT, _SEC) == ("compulsory", None, None)


def test_the_selection_fields_are_in_the_plan_and_its_sha():
    _id, plain = pd3._commit(_IT, pd3._pack())
    _id, named = pd3._commit(_IT, pd3._pack(_named("qualifying")))
    sec = named["phases"][0]["sections"][0]
    assert (sec["selection_kind"], sec["elective_group"]) == ("qualifying", None)
    assert "selection_kind" not in plain["phases"][0]["sections"][0]
    assert importer.plan_sha256(plain) != importer.plan_sha256(named)


def test_grants_and_definer_as_333():
    sig = "public.commit_pattern_pack(text, text, text, text)"
    for role, allowed in (("service_role", "t"), ("authenticated", "f"), ("anon", "f")):
        assert pd3._q(_IT, f"select has_function_privilege('{role}', '{sig}', 'execute')") == allowed
    assert pd3._q(_IT, f"select prosecdef from pg_proc where oid = '{sig}'::regprocedure") == "t"
    assert pd3._q(_IT, f"select array_to_string(proconfig, ',') from pg_proc where oid = '{sig}'::regprocedure") \
        == "search_path=public"
