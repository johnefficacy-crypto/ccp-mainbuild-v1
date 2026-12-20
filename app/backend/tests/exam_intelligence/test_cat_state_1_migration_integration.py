"""Behavioural integration test for migration 354 (CAT-STATE-1).

Applies the EI-VC-5 chain (which ends with 354) on top of the EI-VC-3 harness
stub, then 354 a second time for idempotency, to a fresh Postgres database.
The stub's organizations table gains the production ``state`` column. Then:

* the second apply changes nothing (13 rows, one trigger, same row ids);
* br_ebc on a Bihar-commission exam inserts;
* br_ebc on an exam whose organization has no state raises P0422;
* br_ebc on a Karnataka exam raises P0422 (cutoff and vacancy maps);
* moving a scoped row to another state's exam raises P0422;
* general inserts on any exam.

Runs in CI on the backend job's Postgres service (``EWP_PG_DSN``); skips when
no database is configured.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pytest

from tests.exam_intelligence.test_ei_vc_3_migration_integration import _STUB
from tests.exam_intelligence.test_ei_vc_5_migration_integration import _CHAIN

_DSN = os.environ.get("EWP_PG_DSN")
_PSQL = shutil.which("psql")
_MIGRATIONS = Path(__file__).parents[3] / "supabase" / "migrations"
_M354 = _MIGRATIONS / "354_cat_state_1_state_categories.sql"
_DB = "cat_state_1_it"

pytestmark = [pytest.mark.shared_postgres, pytest.mark.skipif(
    not (_DSN and _PSQL),
    reason="set EWP_PG_DSN to a disposable Postgres superuser DB (and have psql) to run",
)]

_ORG_BIHAR = "00000000-0000-0000-0000-00000000cb01"
_ORG_KA = "00000000-0000-0000-0000-00000000cb02"
_ORG_NONE = "00000000-0000-0000-0000-00000000cb03"
_EX_BIHAR = "00000000-0000-0000-0000-00000000ce01"
_EX_KA = "00000000-0000-0000-0000-00000000ce02"
_EX_NONE = "00000000-0000-0000-0000-00000000ce03"
_CY_BIHAR = "00000000-0000-0000-0000-00000000cc01"
_CY_KA = "00000000-0000-0000-0000-00000000cc02"
_CY_NONE = "00000000-0000-0000-0000-00000000cc03"
_PH_BIHAR = "00000000-0000-0000-0000-00000000ca01"
_PH_KA = "00000000-0000-0000-0000-00000000ca02"
_PH_NONE = "00000000-0000-0000-0000-00000000ca03"

_FIXTURES = f"""
alter table public.organizations add column if not exists state text;
insert into organizations(id, name, state) values
  ('{_ORG_BIHAR}', 'Bihar Public Service Commission', 'Bihar'),
  ('{_ORG_KA}', 'Karnataka Public Service Commission', 'Karnataka'),
  ('{_ORG_NONE}', 'Staff Selection Commission', null);
insert into exams(id, slug, conducting_organization_id) values
  ('{_EX_BIHAR}', 'bpsc-cce', '{_ORG_BIHAR}'),
  ('{_EX_KA}', 'kpsc-kas', '{_ORG_KA}'),
  ('{_EX_NONE}', 'ssc-cgl', '{_ORG_NONE}');
insert into exam_cycles(id, exam_id, year) values
  ('{_CY_BIHAR}', '{_EX_BIHAR}', 2024), ('{_CY_KA}', '{_EX_KA}', 2024), ('{_CY_NONE}', '{_EX_NONE}', 2024);
insert into exam_phases(id, exam_id, exam_cycle_id, phase_slug) values
  ('{_PH_BIHAR}', '{_EX_BIHAR}', '{_CY_BIHAR}', 'prelims'),
  ('{_PH_KA}', '{_EX_KA}', '{_CY_KA}', 'prelims'),
  ('{_PH_NONE}', '{_EX_NONE}', '{_CY_NONE}', 'prelims');
"""


def _dsn_for(db: str) -> str:
    return urlunsplit(urlsplit(_DSN)._replace(path=f"/{db}"))


def _psql(sql: str, *, db: str | None = None, check: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run(
        [_PSQL, _dsn_for(db) if db else _DSN, "-v", "ON_ERROR_STOP=1", "-v", "VERBOSITY=verbose", "-q", "-At", "-c", sql],
        capture_output=True, text=True, encoding="utf-8",
    )
    if check:
        assert proc.returncode == 0, proc.stderr
    return proc


def _q(sql: str) -> str:
    return _psql(sql, db=_DB).stdout.strip()


def _psql_file(path: Path) -> None:
    proc = subprocess.run(
        [_PSQL, _dsn_for(_DB), "-v", "ON_ERROR_STOP=1", "-q", "-f", str(path)],
        capture_output=True, text=True, encoding="utf-8",
    )
    assert proc.returncode == 0, f"{path.name}: {proc.stderr}"


def _fails(sql: str, *needles: str) -> None:
    proc = _psql(sql, db=_DB, check=False)
    assert proc.returncode != 0, f"expected failure for: {sql}"
    for needle in needles:
        assert needle in proc.stderr, proc.stderr


_SNAPSHOT = (
    "select string_agg(id::text || code || label || sort_order || metadata::text, '|' order by code) "
    "from reservation_categories"
)


@pytest.fixture(scope="module", autouse=True)
def _database():
    assert _CHAIN[-1] == "354"
    _psql(f"drop database if exists {_DB}")
    _psql(f"create database {_DB}")
    _psql(_STUB, db=_DB)
    for number in _CHAIN:
        (path,) = _MIGRATIONS.glob(f"{number}_*.sql")
        _psql_file(path)
    first = _q(_SNAPSHOT)
    _psql_file(_M354)  # second apply: idempotent
    assert _q(_SNAPSHOT) == first
    _psql(_FIXTURES, db=_DB)
    yield
    _psql(f"drop database if exists {_DB}")


def _cutoff(exam: str, cycle: str, phase: str, code: str) -> str:
    return (
        "insert into exam_competition_metrics(exam_id, exam_cycle_id, exam_phase_id, metric_kind, version_no, "
        f"cutoff_by_category) values ('{exam}', '{cycle}', '{phase}', 'phase_cutoff', 1, "
        f"'{{\"{code}\": {{\"marks\": 100}}}}') returning id"
    )


def _vacancy(exam: str, cycle: str, code: str) -> str:
    return (
        "insert into exam_competition_metrics(exam_id, exam_cycle_id, metric_kind, version_no, "
        f"vacancy_by_category) values ('{exam}', '{cycle}', 'cycle_summary', 1, '{{\"{code}\": 5}}') returning id"
    )


def _cleanup():
    _q("delete from exam_competition_metrics")


def test_second_apply_is_a_no_op():
    assert _q("select count(*) from reservation_categories where metadata->>'added_by' = 'CAT-STATE-1'") == "13"
    assert _q("select count(*) from reservation_categories") == "24"
    assert _q("select count(*) from pg_trigger where tgname = 'trg_ecm_check_state_category_scope'") == "1"


def test_original_11_untouched():
    rows = _q(
        "select string_agg(code || ':' || sort_order || ':' || is_active, ',' order by sort_order) "
        "from reservation_categories where metadata->>'added_by' is distinct from 'CAT-STATE-1'"
    )
    assert rows == (
        "general:10:true,ews:20:true,obc:30:true,sc:40:true,st:50:true,pwbd_1:60:true,pwbd_2:70:true,"
        "pwbd_3:80:true,pwbd_4:90:true,pwbd_5:100:true,esm:110:true"
    )


def test_state_code_on_its_own_state_inserts():
    _cleanup()
    assert _q(_cutoff(_EX_BIHAR, _CY_BIHAR, _PH_BIHAR, "br_ebc"))
    assert _q(_vacancy(_EX_BIHAR, _CY_BIHAR, "br_ebc"))


def test_state_code_on_an_exam_with_no_state_is_refused():
    _cleanup()
    _fails(
        _cutoff(_EX_NONE, _CY_NONE, _PH_NONE, "br_ebc"),
        "P0422",
        f"category br_ebc is scoped to Bihar; exam {_EX_NONE} is conducted by an organization in no state",
    )


def test_state_code_on_another_state_is_refused():
    _cleanup()
    msg = f"category br_ebc is scoped to Bihar; exam {_EX_KA} is conducted by an organization in Karnataka"
    _fails(_cutoff(_EX_KA, _CY_KA, _PH_KA, "br_ebc"), "P0422", msg)
    _fails(_vacancy(_EX_KA, _CY_KA, "br_ebc"), "P0422", msg)


def test_update_adding_a_wrong_state_code_is_refused():
    _cleanup()
    row = _q(_cutoff(_EX_KA, _CY_KA, _PH_KA, "ka_2a"))
    _fails(
        f"update exam_competition_metrics set cutoff_by_category = '{{\"br_ebc\": {{\"marks\": 1}}}}' where id = '{row}'",
        "P0422", "category br_ebc is scoped to Bihar",
    )


def test_national_code_inserts_on_any_exam():
    _cleanup()
    assert _q(_cutoff(_EX_NONE, _CY_NONE, _PH_NONE, "general"))
    assert _q(_cutoff(_EX_KA, _CY_KA, _PH_KA, "general"))
    assert _q(_cutoff(_EX_BIHAR, _CY_BIHAR, _PH_BIHAR, "general"))
