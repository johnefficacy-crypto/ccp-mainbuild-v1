"""Migration 348 — IMP-NUM-2 P4: an authored integer question's explanation can
be verified.

  * static: the only ``348_*`` file; one transaction then a schema reload; both
    functions are 310's bodies with exactly one added clause each; grants kept;
    no table DDL or data write;
  * behaviour (real Postgres; skipped without EWP_PG_DSN): on 310's guard and
    RPC, an integer row with a valid ``numeric_answer`` and no final answer
    option is refused before 348 and verifies after it, through the RPC and a
    direct update; an integer row with no or an invalid ``numeric_answer``, an
    MCQ row with no option and a PYQ row with no option are still refused; the
    licence and ambiguity checks still hold for an integer row.
"""
from __future__ import annotations

import pathlib
import re
import uuid

import pytest

from tests.test_ipl_2_migration import _apply
from tests.test_sec_fix_1d_migration import _DSN, _PSQL, _db_dsn, _psql

pytestmark = pytest.mark.shared_postgres

_MIG_DIR = pathlib.Path(__file__).resolve().parents[2] / "supabase" / "migrations"
_PATH = _MIG_DIR / "348_imp_num_2_integer_explanation_verify.sql"
_PATH_310 = _MIG_DIR / "310_authored_question_explanations.sql"

_GUARD = "create or replace function public.pyq_question_explanations_guard()"
_RPC = "create or replace function public.cms_review_pyq_question_explanation("


def _fn(text: str, start: str) -> str:
    i = text.index(start)
    return text[i:text.index("$fn$;\n", i) + len("$fn$;\n")]


def _code(sql: str) -> str:
    sql = sql.lower()
    return re.sub(r"\s+", " ", "\n".join(line.split("--", 1)[0] for line in sql.splitlines())).strip()


TEXT = _PATH.read_text(encoding="utf-8")
TEXT_310 = _PATH_310.read_text(encoding="utf-8")
BODY = _code(TEXT)

_ADDED = re.compile(
    r"\n\s+and not exists \(\n\s+select 1 from public\.mock_question_bank b\n.*?\n\s+\) then",
    re.S,
)


# ── static ───────────────────────────────────────────────────────────────────

def test_number_348_is_unique():
    assert [p.name for p in _MIG_DIR.glob("348_*.sql")] == [_PATH.name]


def test_single_transaction_then_schema_reload():
    assert BODY.startswith("begin;")
    assert BODY.endswith("commit; notify pgrst, 'reload schema';")


@pytest.mark.parametrize("start", [_GUARD, _RPC])
def test_function_is_310_body_plus_one_clause(start):
    new, old = _fn(TEXT, start), _fn(TEXT_310, start)
    assert len(_ADDED.findall(new)) == 1
    assert _ADDED.sub(" then", new) == old


@pytest.mark.parametrize("start", [_GUARD, _RPC])
def test_added_clause_requires_integer_with_numeric_answer(start):
    clause = _code(_ADDED.search(_fn(TEXT, start)).group(0))
    assert "b.question_type = 'integer'" in clause
    assert "jsonb_typeof(b.numeric_answer) = 'number'" in clause
    assert "jsonb_typeof(b.numeric_answer -> 'value') = 'number'" in clause


def test_grants_unchanged_and_nothing_else_touched():
    grants = [line for line in TEXT_310.splitlines() if line.startswith(("revoke", "grant"))]
    assert grants and all(line in TEXT.splitlines() for line in grants)
    outside = _code(TEXT.replace(_fn(TEXT, _GUARD), "").replace(_fn(TEXT, _RPC), ""))
    assert outside.count("create or replace function") == 0
    for forbidden in ("alter table", "add column", "drop ", "insert into", "update ", "delete from",
                      "truncate", "create table", "policy", "trigger", "function"):
        assert forbidden not in outside.replace("on function public.cms_review", ""), forbidden


# ── behaviour (real Postgres) ────────────────────────────────────────────────

_DB = "imp_num_2_348"
_ACTOR = "33333333-3333-4333-8333-333333333333"

_SETUP = """
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN CREATE ROLE anon; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN CREATE ROLE authenticated; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'service_role') THEN CREATE ROLE service_role BYPASSRLS; END IF;
END $$;
CREATE TABLE public.mock_question_bank (id uuid PRIMARY KEY, question_type text NOT NULL, numeric_answer jsonb);
CREATE TABLE public.mock_question_options (id uuid PRIMARY KEY, question_id uuid NOT NULL);
CREATE TABLE public.pyq_options (id uuid PRIMARY KEY, question_id uuid NOT NULL);
CREATE TABLE public.pyq_question_explanations (
  id uuid PRIMARY KEY, question_id uuid, mock_question_id uuid,
  final_answer_option_id uuid, alternate_answer_option_id uuid,
  final_answer_mock_option_id uuid, alternate_answer_mock_option_id uuid,
  explanation_text text, short_explanation text, solution_steps jsonb,
  option_rationales jsonb, formula_used jsonb, common_traps jsonb,
  ambiguity_status text NOT NULL DEFAULT 'none', explanation_source_type text,
  source_url text, source_document_id uuid, source_hash text,
  license_status text NOT NULL DEFAULT 'owned', reviewer_status text NOT NULL DEFAULT 'pending',
  reviewed_by uuid, reviewed_at timestamptz, updated_at timestamptz
);
CREATE TABLE public.admin_audit_logs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), actor_id uuid, actor_email text,
  admin_user_id uuid, action text, entity_type text, entity_id text,
  old_value jsonb, new_value jsonb, notes text
);
"""


def _functions_from_310() -> str:
    i = TEXT_310.index("-- ── Guard")
    return TEXT_310[i:TEXT_310.index("\ncommit;", i)]


@pytest.fixture(scope="module")
def dsn():
    if not (_DSN and _PSQL and _DSN.startswith(("postgresql://", "postgres://"))):
        pytest.skip("set EWP_PG_DSN (postgresql:// URI) and have psql to run")
    _psql(_DSN, f"DROP DATABASE IF EXISTS {_DB}")
    _psql(_DSN, f"CREATE DATABASE {_DB}")
    db = _db_dsn(_DSN, _DB)
    _psql(db, _SETUP)
    _psql(db, _functions_from_310())
    yield db
    _psql(_DSN, f"DROP DATABASE IF EXISTS {_DB}")


def _q(dsn, qtype, numeric_answer=None) -> str:
    qid = str(uuid.uuid4())
    na = "NULL" if numeric_answer is None else f"'{numeric_answer}'::jsonb"
    _psql(dsn, f"INSERT INTO mock_question_bank VALUES ('{qid}', '{qtype}', {na})")
    return qid


def _expl(dsn, *, mock_question_id=None, question_id=None, option=None,
          ambiguity="none", license_status="owned") -> str:
    eid = str(uuid.uuid4())
    cols = {"id": eid, "ambiguity_status": ambiguity, "license_status": license_status}
    if mock_question_id:
        cols["mock_question_id"] = mock_question_id
        if option:
            _psql(dsn, f"INSERT INTO mock_question_options VALUES ('{option}', '{mock_question_id}')")
            cols["final_answer_mock_option_id"] = option
    if question_id:
        cols["question_id"] = question_id
    names = ", ".join(cols)
    values = ", ".join(f"'{v}'" for v in cols.values())
    _psql(dsn, f"INSERT INTO pyq_question_explanations ({names}) VALUES ({values})")
    return eid


def _verify(dsn, eid) -> str:
    return _psql(dsn, f"SELECT cms_review_pyq_question_explanation("
                      f"'{eid}', 'pending', 'verified', 'ok', '{_ACTOR}', 'r@example.com')->>'new_status'")


def _status(dsn, eid) -> str:
    return _psql(dsn, f"SELECT reviewer_status FROM pyq_question_explanations WHERE id = '{eid}'")


_VALID = ['{"value": 12.5, "tolerance": 0.05}', "42", '{"value": "12.5", "tolerance": 0}']
_INVALID = [None, '{"value": "x", "tolerance": 0}', '{"tolerance": 0.1}', '"12"', "[1]", "true"]


def test_behaviour_of_348(dsn):
    # Before 348: a valid integer row is refused like any optionless mock row.
    before = _expl(dsn, mock_question_id=_q(dsn, "integer", _VALID[0]))
    with pytest.raises(RuntimeError, match="verify_requires_final_answer"):
        _verify(dsn, before)

    _apply(dsn, _PATH)

    assert _verify(dsn, before) == "verified"
    for na in _VALID[1:]:
        eid = _expl(dsn, mock_question_id=_q(dsn, "integer", na))
        assert _verify(dsn, eid) == "verified", na

    # Still refused: an integer row with no or an invalid numeric_answer...
    for na in _INVALID:
        eid = _expl(dsn, mock_question_id=_q(dsn, "integer", na))
        with pytest.raises(RuntimeError, match="verify_requires_final_answer"):
            _verify(dsn, eid)
        assert _status(dsn, eid) == "pending"
    # ...an MCQ row with no option (even one carrying a numeric_answer)...
    for na in (None, _VALID[0]):
        eid = _expl(dsn, mock_question_id=_q(dsn, "mcq", na))
        with pytest.raises(RuntimeError, match="verify_requires_final_answer: final_answer_mock_option_id"):
            _verify(dsn, eid)
    # ...a PYQ row with no option...
    eid = _expl(dsn, question_id=str(uuid.uuid4()))
    with pytest.raises(RuntimeError, match="verify_requires_final_answer: final_answer_option_id"):
        _verify(dsn, eid)
    # ...and an integer row with unresolved ambiguity or an uncleared licence.
    eid = _expl(dsn, mock_question_id=_q(dsn, "integer", _VALID[0]), ambiguity="disputed")
    with pytest.raises(RuntimeError, match="verify_requires_resolved_ambiguity"):
        _verify(dsn, eid)
    eid = _expl(dsn, mock_question_id=_q(dsn, "integer", _VALID[0]), license_status="unknown")
    with pytest.raises(RuntimeError, match="verify_requires_cleared_license"):
        _verify(dsn, eid)

    # An MCQ row with its option verifies as before.
    q = _q(dsn, "mcq")
    eid = _expl(dsn, mock_question_id=q, option=str(uuid.uuid4()))
    assert _verify(dsn, eid) == "verified"

    # The guard trigger applies the same rule to a direct write.
    direct = f"UPDATE pyq_question_explanations SET reviewer_status = 'verified', " \
             f"reviewed_by = '{_ACTOR}', reviewed_at = now() WHERE id = "
    ok = _expl(dsn, mock_question_id=_q(dsn, "integer", _VALID[0]))
    _psql(dsn, direct + f"'{ok}'")
    assert _status(dsn, ok) == "verified"
    bad = _expl(dsn, mock_question_id=_q(dsn, "integer", None))
    with pytest.raises(RuntimeError, match="verify_requires_final_answer"):
        _psql(dsn, direct + f"'{bad}'")
