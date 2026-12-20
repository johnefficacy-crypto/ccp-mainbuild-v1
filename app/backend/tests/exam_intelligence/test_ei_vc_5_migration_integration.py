"""Behavioural integration test for migration 328 (EI-VC-5), on the full chain.

Applies, in numeric order, every migration that touches the competition
tables, the stream tables or ``competition_pack_imports`` (``_CHAIN`` — the
EI-VC-3 chain, 323 included, plus 328), then 328 a second time for
idempotency, to a fresh Postgres database on top of the EI-VC-3 harness stub
(pgcrypto in schema ``extensions``, off the session's search_path, as Supabase
installs it). The plan is built by the importer itself
(``importer.build_plan``) from a pack carrying the status keys. Proves:

* commit copies ``vacancy_basis`` / ``cutoffs_status`` /
  ``cutoffs_status_note`` / ``cutoffs_not_published_phases`` into the metric
  row's metadata, next to ``pack_import_id`` / ``pack_key``, and writes no key
  the metric does not carry (JSON nulls in the plan are dropped);
* a cycle_summary that records only ``cutoffs_status`` lands with
  vacancy_total NULL, empty maps, no evidence, and is submitted and published
  by the real ``cms_review_competition_metric`` gate;
* a cycle_summary with ``vacancy_basis`` keeps its vacancy evidence rule
  (the gate still demands the matching evidence);
* search_path and grants of the re-created function are unchanged.

Runs in CI on the backend job's Postgres service (``EWP_PG_DSN``): it creates
and drops its own ``ei_vc5_it`` database on that server. Skips when no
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
from tests.exam_intelligence.test_ei_vc_3_migration_integration import _FIXTURE, _STUB, _TABLES
from tests.persona_questions._stub import SBStub

_DSN = os.environ.get("EWP_PG_DSN")
_PSQL = shutil.which("psql")
_MIGRATIONS = Path(__file__).parents[3] / "supabase" / "migrations"
_DB = "ei_vc5_it"
_CHAIN = (
    "055", "057", "116", "149", "151", "195", "216", "219",
    "242", "244", "248", "312", "318", "319", "321", "323", "328", "354",
)

pytestmark = [pytest.mark.shared_postgres, pytest.mark.skipif(
    not (_DSN and _PSQL),
    reason="set EWP_PG_DSN to a disposable Postgres superuser DB (and have psql) to run",
)]

_EXAM = "00000000-0000-0000-0000-0000000005e1"
_CYCLE = "00000000-0000-0000-0000-0000000005c1"
_CYCLE_2027 = "00000000-0000-0000-0000-0000000005c2"
_PRELIMS = "00000000-0000-0000-0000-0000000005a1"
_PRELIMS_2027 = "00000000-0000-0000-0000-0000000005a2"
_GENERAL = "00000000-0000-0000-0000-0000000005f1"
_ASSET = "00000000-0000-0000-0000-0000000005d1"
_ACTOR = "00000000-0000-0000-0000-00000000cccc"
_NOTE = "Searched the synthetic board's results page and notices; no cutoff notice for Prelims."

_FIXTURES = f"""
insert into auth.users(id) values ('{_ACTOR}');
insert into profiles(id) values ('{_ACTOR}');
insert into exams(id, slug) values ('{_EXAM}', 'synthetic-officers');
insert into exam_cycles(id, exam_id, year) values ('{_CYCLE}', '{_EXAM}', 2026), ('{_CYCLE_2027}', '{_EXAM}', 2027);
insert into exam_phases(id, exam_id, exam_cycle_id, phase_slug) values
  ('{_PRELIMS}', '{_EXAM}', '{_CYCLE}', 'prelims'), ('{_PRELIMS_2027}', '{_EXAM}', '{_CYCLE_2027}', 'prelims');
insert into exam_streams(id, exam_id, stream_key, name) values ('{_GENERAL}', '{_EXAM}', 'general', 'General');
insert into document_assets(id) values ('{_ASSET}');
"""


def _pack() -> dict:
    """The EI-VC-3 fixture pack with the EI-VC-5 keys: the exam-wide vacancies
    are advertised; the technical stream records only that its Prelims cutoff
    was not published; the general Prelims cutoff is unchanged."""
    pack = json.loads(_FIXTURE.read_text(encoding="utf-8"))
    pack["metrics"][0]["vacancy_basis"] = "advertised"
    pack["metrics"][1] = {
        "kind": "cycle_summary", "stream_key": "technical",
        "cutoffs_status": "not_published", "cutoffs_status_note": _NOTE,
        "cutoffs_not_published_phases": ["prelims"],
    }
    return pack


def _dsn_for(db: str) -> str:
    parts = urlsplit(_DSN)
    return urlunsplit(parts._replace(path=f"/{db}"))


def _psql(sql: str, *, db: str | None = None, check: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run(
        [_PSQL, _dsn_for(db) if db else _DSN, "-v", "ON_ERROR_STOP=1", "-q", "-At", "-c", sql],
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


def _lit(value) -> str:
    return "'" + json.dumps(value).replace("'", "''") + "'::jsonb"


@pytest.fixture(scope="module", autouse=True)
def _database():
    _psql(f"drop database if exists {_DB}")
    _psql(f"create database {_DB}")
    _psql(_STUB, db=_DB)
    for number in (*_CHAIN, "328"):  # 328 twice: idempotent second apply
        (path,) = _MIGRATIONS.glob(f"{number}_*.sql")
        _psql_file(path)
    _psql(_FIXTURES, db=_DB)
    yield
    _psql(f"drop database if exists {_DB}")


def _new_import(pack: dict, cycle: str = _CYCLE) -> str:
    import_id = str(uuid.uuid4())
    _q(f"insert into competition_pack_imports(id, exam_id, exam_cycle_id, pack_sha256, pdf_sha256, "
       f"document_id, status, pack, created_by) values ('{import_id}', '{_EXAM}', '{cycle}', "
       f"'{uuid.uuid4().hex * 2}', '{pack['source']['pdf_sha256']}', '{_ASSET}', 'ready', {_lit(pack)}, '{_ACTOR}')")
    return import_id


def _plan(import_id: str, pack: dict, cycle: str = _CYCLE) -> dict:
    def rows(sql: str) -> list[dict]:
        return json.loads(_q(f"select coalesce(json_agg(t), '[]') from ({sql}) t"))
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
        f"select commit_competition_pack('{import_id}', {_lit(plan)}, 'EI-VC-5 integration test', "
        f"'{_ACTOR}', 'op@example.invalid')",
        db=_DB, check=check)


def _review(metric_id: str, expected: str, new: str) -> subprocess.CompletedProcess:
    return _psql(
        f"select cms_review_competition_metric('{metric_id}', '{expected}', '{new}', "
        f"'Checked against the synthetic notice', '{_ACTOR}', 'op@example.invalid')->>'new_status'",
        db=_DB, check=False)


def _metadata(metric_id: str) -> dict:
    return json.loads(_q(f"select metadata::text from exam_competition_metrics where id = '{metric_id}'"))


_STATE: dict = {}


def test_chain_is_every_migration_touching_the_tables():
    touching = sorted(
        p.name.split("_", 1)[0] for p in _MIGRATIONS.glob("[0-9]*_*.sql")
        if any(t in p.read_text(encoding="utf-8") for t in _TABLES)
    )
    assert tuple(touching) == _CHAIN


def test_harness_reproduces_supabase_pgcrypto_and_function_config():
    assert _q("select string_agg(distinct n.nspname, ',') from pg_proc p join pg_namespace n "
              "on n.oid = p.pronamespace where p.proname = 'digest'") == "extensions"
    assert "extensions" not in _q("show search_path")
    sig = "public.commit_competition_pack(text, jsonb, text, text, text)"
    assert _q(f"select proconfig::text || '|' || prosecdef from pg_proc where oid = '{sig}'::regprocedure") \
        == "{search_path=public}|true"
    assert _q(f"select has_function_privilege('authenticated', '{sig}', 'execute')") == "f"
    assert _q(f"select has_function_privilege('anon', '{sig}', 'execute')") == "f"
    assert _q(f"select has_function_privilege('service_role', '{sig}', 'execute')") == "t"


def test_plan_carries_the_status_keys_present_only():
    import_id = _new_import(_pack())
    plan = _plan(import_id, _pack())
    by_key = {m["key"]: m for m in plan["metrics"]}
    assert by_key["cycle_summary:-:-"]["vacancy_basis"] == "advertised"
    assert "cutoffs_status" not in by_key["cycle_summary:-:-"]
    technical = by_key["cycle_summary:-:technical"]
    assert technical["evidence"] == [] and technical["vacancy_total"] is None
    assert (technical["cutoffs_status"], technical["cutoffs_status_note"],
            technical["cutoffs_not_published_phases"]) == ("not_published", _NOTE, ["prelims"])
    assert not any(k in by_key["phase_cutoff:prelims:general"] for k in
                   ("vacancy_basis", "cutoffs_status", "cutoffs_status_note", "cutoffs_not_published_phases"))
    _STATE["import_id"], _STATE["plan"] = import_id, plan


def test_commit_copies_the_keys_into_metadata():
    import_id = _STATE["import_id"]
    commit = json.loads(_commit(import_id, _STATE["plan"]).stdout.strip())["commit"]
    assert commit["evidence_count"] == 7  # 5 exam-wide vacancy + 2 cutoff; none for the status row
    ids = {m["key"]: m["id"] for m in commit["metrics"]}

    assert _metadata(ids["cycle_summary:-:-"]) == {
        "pack_import_id": import_id, "pack_key": "cycle_summary:-:-", "vacancy_basis": "advertised"}
    assert _metadata(ids["cycle_summary:-:technical"]) == {
        "pack_import_id": import_id, "pack_key": "cycle_summary:-:technical",
        "cutoffs_status": "not_published", "cutoffs_status_note": _NOTE,
        "cutoffs_not_published_phases": ["prelims"]}
    assert _metadata(ids["phase_cutoff:prelims:general"]) == {
        "pack_import_id": import_id, "pack_key": "phase_cutoff:prelims:general"}

    status_row = _q(
        "select coalesce(vacancy_total::text, 'null') || '|' || vacancy_by_category::text || '|' || "
        "cutoff_by_category::text || '|' || coalesce(source_page::text, 'null') || '|' || reviewer_status "
        "|| '|' || (select count(*) from exam_competition_metric_evidence e where e.metric_id = m.id) "
        f"from exam_competition_metrics m where id = '{ids['cycle_summary:-:technical']}'")
    assert status_row == "null|{}|{}|null|draft|0"
    _STATE["metrics"] = ids


def test_review_publishes_the_metrics_including_a_cutoffs_status_only_summary():
    ids = _STATE["metrics"]
    for expected, new in (("draft", "pending_review"), ("pending_review", "reviewed")):
        for metric_id in ids.values():
            proc = _review(metric_id, expected, new)
            assert proc.returncode == 0, proc.stderr
            assert proc.stdout.strip() == new
    assert _q("select reviewer_status || '|' || is_current_published from exam_competition_metrics "
              f"where id = '{ids['cycle_summary:-:technical']}'") == "reviewed|true"
    # Publication did not touch the metadata.
    assert _metadata(ids["cycle_summary:-:technical"])["cutoffs_status"] == "not_published"


def test_vacancy_basis_does_not_relax_the_vacancy_evidence_rule():
    pack = _pack()
    pack["cycle"] = {"year": 2027}
    pack["metrics"] = [pack["metrics"][0]]  # exam-wide, advertised, with its five evidence entries
    import_id = _new_import(pack, _CYCLE_2027)
    plan = _plan(import_id, pack, _CYCLE_2027)
    plan["metrics"][0]["evidence"] = [e for e in plan["metrics"][0]["evidence"]
                                      if e["claim_field"] != "vacancy_total"]
    metric_id = json.loads(_commit(import_id, plan).stdout.strip())["commit"]["metrics"][0]["id"]
    assert _metadata(metric_id)["vacancy_basis"] == "advertised"
    assert _review(metric_id, "draft", "pending_review").returncode == 0
    proc = _review(metric_id, "pending_review", "reviewed")
    assert proc.returncode != 0 and "missing_or_stale_evidence: vacancy_total" in proc.stderr


def test_null_status_keys_in_a_plan_are_not_written():
    pack = _pack()
    pack["cycle"] = {"year": 2027}
    pack["metrics"] = [pack["metrics"][2]]  # the general Prelims cutoff only
    import_id = _new_import(pack, _CYCLE_2027)
    plan = _plan(import_id, pack, _CYCLE_2027)
    plan["metrics"][0].update(vacancy_basis=None, cutoffs_status=None, cutoffs_status_note=None,
                              cutoffs_not_published_phases=None)
    metric_id = json.loads(_commit(import_id, plan).stdout.strip())["commit"]["metrics"][0]["id"]
    assert _metadata(metric_id) == {"pack_import_id": import_id, "pack_key": "phase_cutoff:prelims:general"}
