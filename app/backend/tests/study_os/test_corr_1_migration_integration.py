"""Behavioural integration test for migration 334 (CORR-1) on Postgres.

Builds a stub of the 063 correction table + the 137 classification table,
applies 181 and 182 as they landed, seeds cross-attempt duplicate drafts the
way production has them (OPS-LOOP-01: 39 duplicate groups), then applies 334
twice (idempotent). Proves:

* duplicate drafted rows merge into the oldest per user × category × topic
  (and per user × category for NULL topic): question ids unioned,
  ``merged_from`` lists the removed ids, the others are ``superseded``;
* applied / dismissed rows and other users' rows are untouched;
* the per-user unique indexes exist and the 181 per-mock ones are gone;
* the plural RPC merges a second attempt's evidence into the open draft
  instead of inserting (bounded to 10 attempts, idempotent per mock);
* the manual RPC still replaces its own drafts and merges into another
  mock's open draft;
* ``skipped`` is an allowed classification;
* grants unchanged: only service_role executes; security definer, pinned path.

Skips when ``EWP_PG_DSN`` is not set.
"""
from __future__ import annotations

import json
import subprocess

import pytest

from tests.exam_intelligence import test_pattern_data_1_migration_integration as base

pytestmark = base.pytestmark

_DB = "corr_1_it"

U1 = "00000000-0000-0000-0000-0000000000a1"
U2 = "00000000-0000-0000-0000-0000000000a2"
M0, M1, M2, M3, M4 = (f"00000000-0000-0000-0000-00000000010{i}" for i in range(5))
MX = "00000000-0000-0000-0000-000000000199"  # U2's mock
MAN = "00000000-0000-0000-0000-000000000188"  # U1's manual mock
MAN2 = "00000000-0000-0000-0000-000000000187"  # U1's second manual mock
T = "topic-percentages"

_STUB = r"""
do $$ begin create role anon login; exception when duplicate_object then null; end $$;
do $$ begin create role authenticated login; exception when duplicate_object then null; end $$;
do $$ begin create role service_role login bypassrls; exception when duplicate_object then null; end $$;
create table public.profiles (id uuid primary key);
create table public.study_tasks (id uuid primary key default gen_random_uuid());
create table public.mock_tests (
  id uuid primary key,
  user_id uuid not null references public.profiles(id),
  source_type text not null default 'platform_attempt',
  review_state text,
  updated_at timestamptz
);
create table public.mock_attempts (id uuid primary key);
create table public.mock_question_bank (id uuid primary key);
-- 063 shape
create table public.mock_correction_tasks (
  id uuid primary key default gen_random_uuid(),
  mock_test_id uuid not null references public.mock_tests(id) on delete cascade,
  user_id uuid not null references public.profiles(id) on delete cascade,
  category text not null,
  title text not null,
  topic text,
  source_questions jsonb not null default '[]'::jsonb,
  state text not null default 'drafted',
  study_task_id uuid references public.study_tasks(id) on delete set null,
  created_at timestamptz not null default now(),
  applied_at timestamptz
);
alter table public.mock_correction_tasks add constraint mock_correction_tasks_category_check
  check (category in ('concept_gap','memory_gap','careless','speed_issue','option_trap'));
alter table public.mock_correction_tasks add constraint mock_correction_tasks_state_check
  check (state in ('drafted','applied','dismissed'));
-- 137 shape (inline check -> auto-named constraint, as in production)
create table public.mock_attempt_response_classification (
  attempt_id uuid not null references public.mock_attempts(id) on delete cascade,
  question_id uuid not null references public.mock_question_bank(id) on delete cascade,
  error_type text not null check (error_type in (
    'correct','silly_mistake','concept_gap','option_trap',
    'calc_error','time_pressure_unattempted','knowledge_gap','marked_unanswered'
  )),
  signals jsonb not null default '{}'::jsonb,
  primary key (attempt_id, question_id)
);
"""

_FIXTURES = f"""
insert into profiles(id) values ('{U1}'), ('{U2}');
insert into mock_tests(id, user_id, source_type) values
  ('{M0}', '{U1}', 'platform_attempt'), ('{M1}', '{U1}', 'platform_attempt'),
  ('{M2}', '{U1}', 'platform_attempt'), ('{M3}', '{U1}', 'platform_attempt'),
  ('{M4}', '{U1}', 'platform_attempt'), ('{MX}', '{U2}', 'platform_attempt'),
  ('{MAN}', '{U1}', 'manual'), ('{MAN2}', '{U1}', 'manual');
insert into mock_correction_tasks(id, mock_test_id, user_id, category, title, topic, source_questions, state, created_at) values
  -- duplicate group A: concept_gap / T across three attempts (M1 oldest)
  ('00000000-0000-0000-0000-00000000aa01', '{M1}', '{U1}', 'concept_gap', 'Concept drill', '{T}', '["q1","q2"]', 'drafted', '2026-11-01'),
  ('00000000-0000-0000-0000-00000000aa02', '{M2}', '{U1}', 'concept_gap', 'Concept drill', '{T}', '["q2","q3"]', 'drafted', '2026-11-02'),
  ('00000000-0000-0000-0000-00000000aa03', '{M3}', '{U1}', 'concept_gap', 'Concept drill', '{T}', '["q4"]', 'drafted', '2026-11-03'),
  -- same key, terminal states: never touched
  ('00000000-0000-0000-0000-00000000ab01', '{M0}', '{U1}', 'concept_gap', 'Concept drill', '{T}', '["q0"]', 'applied', '2026-10-01'),
  ('00000000-0000-0000-0000-00000000ab02', '{M0}', '{U1}', 'concept_gap', 'Concept drill', '{T}', '["q9"]', 'dismissed', '2026-10-02'),
  -- duplicate group B: speed_issue / NULL topic
  ('00000000-0000-0000-0000-00000000bb01', '{M1}', '{U1}', 'speed_issue', 'Timed retrieval set', null, '["s1"]', 'drafted', '2026-11-01'),
  ('00000000-0000-0000-0000-00000000bb02', '{M2}', '{U1}', 'speed_issue', 'Timed retrieval set', null, '["s2"]', 'drafted', '2026-11-02'),
  -- singletons: untouched
  ('00000000-0000-0000-0000-00000000cc01', '{M1}', '{U1}', 'careless', 'Accuracy drill', '{T}', '["c1"]', 'drafted', '2026-11-01'),
  ('00000000-0000-0000-0000-00000000dd01', '{MX}', '{U2}', 'concept_gap', 'Concept drill', '{T}', '["x1"]', 'drafted', '2026-11-01');
"""


def _apply(number: str) -> None:
    (path,) = base._MIGRATIONS.glob(f"{number}_*.sql")
    proc = subprocess.run(
        [base._PSQL, base._dsn_for(_DB), "-v", "ON_ERROR_STOP=1", "-q", "-f", str(path)],
        capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stderr


@pytest.fixture(scope="module", autouse=True)
def _database():
    base._psql(f"drop database if exists {_DB}")
    base._psql(f"create database {_DB}")
    base._psql(_STUB, db=_DB)
    _apply("181")
    _apply("182")
    base._psql(_FIXTURES, db=_DB)
    _apply("334")
    _apply("334")  # second apply: idempotent
    yield
    base._psql(f"drop database if exists {_DB}")


def _q(sql: str) -> str:
    return base._psql(sql, db=_DB).stdout.strip()


def _rows(sql: str) -> list[dict]:
    return json.loads(_q(f"select coalesce(json_agg(t), '[]') from ({sql}) t"))


def _row(row_id: str) -> dict:
    (r,) = _rows(f"select * from mock_correction_tasks where id = '{row_id}'")
    return r


def test_duplicate_topic_group_merges_into_oldest():
    kept = _row("00000000-0000-0000-0000-00000000aa01")
    assert kept["state"] == "drafted"
    assert kept["source_questions"] == ["q1", "q2", "q3", "q4"]
    assert kept["metadata"]["merged_from"] == [
        "00000000-0000-0000-0000-00000000aa02",
        "00000000-0000-0000-0000-00000000aa03",
    ]
    assert [e["mock_test_id"] for e in kept["metadata"]["evidence"]] == [M1, M2, M3]
    assert kept["updated_at"] is not None
    for rid in ("00000000-0000-0000-0000-00000000aa02", "00000000-0000-0000-0000-00000000aa03"):
        r = _row(rid)
        assert r["state"] == "superseded"
        assert r["metadata"]["merged_into"] == "00000000-0000-0000-0000-00000000aa01"


def test_null_topic_group_merges_into_oldest():
    kept = _row("00000000-0000-0000-0000-00000000bb01")
    assert kept["state"] == "drafted"
    assert kept["source_questions"] == ["s1", "s2"]
    assert kept["metadata"]["merged_from"] == ["00000000-0000-0000-0000-00000000bb02"]
    assert _row("00000000-0000-0000-0000-00000000bb02")["state"] == "superseded"


def test_applied_dismissed_singletons_and_other_users_untouched():
    for rid, state, qs in (
        ("00000000-0000-0000-0000-00000000ab01", "applied", ["q0"]),
        ("00000000-0000-0000-0000-00000000ab02", "dismissed", ["q9"]),
        ("00000000-0000-0000-0000-00000000cc01", "drafted", ["c1"]),
        ("00000000-0000-0000-0000-00000000dd01", "drafted", ["x1"]),
    ):
        r = _row(rid)
        assert (r["state"], r["source_questions"], r["metadata"], r["updated_at"]) == (state, qs, None, None)


def test_open_draft_indexes_replace_181():
    idx = {r["indexname"]: r["indexdef"] for r in _rows(
        "select indexname, indexdef from pg_indexes where tablename = 'mock_correction_tasks'")}
    assert "mock_correction_tasks_drafted_unique" not in idx
    assert "mock_correction_tasks_drafted_null_topic_unique" not in idx
    assert "UNIQUE" in idx["mock_correction_tasks_open_topic_unique"]
    assert "(user_id, category, topic)" in idx["mock_correction_tasks_open_topic_unique"]
    assert "(user_id, category)" in idx["mock_correction_tasks_open_null_topic_unique"]
    # the per-user key really is enforced
    proc = base._psql(
        f"insert into mock_correction_tasks(mock_test_id, user_id, category, title, topic) "
        f"values ('{M4}', '{U1}', 'concept_gap', 'x', '{T}')", db=_DB, check=False)
    assert proc.returncode != 0 and "duplicate key" in proc.stderr


def test_skipped_classification_allowed():
    a, q = "00000000-0000-0000-0000-00000000ee01", "00000000-0000-0000-0000-00000000ee02"
    _q(f"insert into mock_attempts values ('{a}'); insert into mock_question_bank values ('{q}');"
       f"insert into mock_attempt_response_classification(attempt_id, question_id, error_type) "
       f"values ('{a}', '{q}', 'skipped')")
    proc = base._psql(
        f"insert into mock_attempt_response_classification(attempt_id, question_id, error_type) "
        f"values ('{a}', '{q}', 'bogus')", db=_DB, check=False)
    assert proc.returncode != 0


def _drafts(mock: str, drafts: list[dict]) -> list[dict]:
    payload = json.dumps(drafts).replace("'", "''")
    return _rows(
        f"select id, mock_test_id, topic, category, source_questions, metadata from "
        f"ensure_mock_correction_drafts('{mock}', '{U1}', '{payload}'::jsonb)")


def test_plural_rpc_merges_second_attempt_into_open_draft():
    key = {"category": "option_trap", "topic": "topic-ratio", "title": "Distractor elimination drill"}
    first = _drafts(M1, [{**key, "source_questions": ["r1"]}])
    second = _drafts(M2, [{**key, "source_questions": ["r2"]}])
    (open_rows,) = [_rows(
        f"select * from mock_correction_tasks where user_id = '{U1}' and category = 'option_trap' "
        f"and state = 'drafted'")]
    assert len(open_rows) == 1
    row = open_rows[0]
    assert row["mock_test_id"] == M1
    assert row["source_questions"] == ["r1", "r2"]
    assert [e["mock_test_id"] for e in row["metadata"]["evidence"]] == [M1, M2]
    assert row["metadata"]["evidence"][1]["source_questions"] == ["r2"]
    # each call returns the drafts it created or added evidence to
    assert [r["id"] for r in first if r["category"] == "option_trap"] == [row["id"]]
    assert [r["id"] for r in second if r["category"] == "option_trap"] == [row["id"]]
    # re-running the same mock is idempotent (its entry is replaced, not appended)
    _drafts(M2, [{**key, "source_questions": ["r2"]}])
    row = _rows(f"select * from mock_correction_tasks where id = '{row['id']}'")[0]
    assert [e["mock_test_id"] for e in row["metadata"]["evidence"]] == [M1, M2]


def test_evidence_bounded_to_last_ten_attempts():
    base._psql(
        "insert into mock_tests(id, user_id) select ('00000000-0000-0000-0000-0000000002' || lpad(i::text, 2, '0'))::uuid, "
        f"'{U1}' from generate_series(1, 12) i", db=_DB)
    key = {"category": "memory_gap", "topic": "topic-history", "title": "Spaced revision"}
    for i in range(1, 13):
        _drafts(f"00000000-0000-0000-0000-0000000002{i:02d}", [{**key, "source_questions": [f"h{i}"]}])
    (row,) = _rows(f"select * from mock_correction_tasks where user_id = '{U1}' and category = 'memory_gap'")
    ev = row["metadata"]["evidence"]
    assert len(ev) == 10
    assert ev[-1]["mock_test_id"].endswith("0212") and ev[0]["mock_test_id"].endswith("0203")


def test_manual_rpc_replaces_own_and_merges_into_other_mock():
    def manual(mock: str, drafts: list[dict]) -> list[dict]:
        payload = json.dumps(drafts).replace("'", "''")
        return _rows(f"select * from replace_manual_mock_correction_drafts('{mock}', '{U1}', '{payload}'::jsonb)")

    own = manual(MAN, [{"category": "careless", "topic": "Polity", "title": "Accuracy drill", "source_questions": []}])
    assert [(r["mock_test_id"], r["topic"]) for r in own] == [(MAN, "Polity")]
    # a second manual mock with the same key merges into MAN's open draft
    merged = manual(MAN2, [{"category": "careless", "topic": "Polity", "title": "Accuracy drill", "source_questions": []}])
    assert [r["id"] for r in merged] == [own[0]["id"]]
    # MAN2 drops the key: MAN's draft stays, only MAN2's evidence goes
    manual(MAN2, [{"category": "memory_gap", "topic": "Polity", "title": "Spaced revision", "source_questions": []}])
    row = _rows(f"select * from mock_correction_tasks where id = '{own[0]['id']}'")[0]
    assert row["state"] == "drafted"
    assert [e["mock_test_id"] for e in row["metadata"]["evidence"]] == [MAN]
    # MAN drops it too: its own draft is deleted (182 behaviour)
    manual(MAN, [{"category": "option_trap", "topic": "Polity", "title": "Distractor elimination drill", "source_questions": []}])
    assert _rows(f"select id from mock_correction_tasks where id = '{own[0]['id']}'") == []


_FUNCS = (
    "ensure_mock_correction_draft(uuid,uuid,text,text,text,jsonb)",
    "ensure_mock_correction_drafts(uuid,uuid,jsonb)",
    "replace_manual_mock_correction_drafts(uuid,uuid,jsonb)",
    "mock_correction_union_questions(jsonb,jsonb)",
    "mock_correction_append_evidence(jsonb,uuid,jsonb)",
)


@pytest.mark.parametrize("fn", _FUNCS)
def test_grants_service_role_only(fn):
    for role, expected in (("service_role", "t"), ("authenticated", "f"), ("anon", "f"), ("public", "f")):
        if role == "public":
            got = _q(
                f"select exists (select 1 from aclexplode((select proacl from pg_proc where oid = "
                f"'public.{fn}'::regprocedure)) a where a.grantee = 0)")
            assert got == "f", fn
            continue
        assert _q(f"select has_function_privilege('{role}', 'public.{fn}', 'execute')") == expected, (fn, role)


@pytest.mark.parametrize("fn", _FUNCS[:3])
def test_rpcs_security_definer_pinned_path(fn):
    secdef, config = _q(
        f"select prosecdef, array_to_string(proconfig, ',') from pg_proc "
        f"where oid = 'public.{fn}'::regprocedure").split("|")
    assert secdef == "t"
    assert config == "search_path=public, pg_temp"


def test_authenticated_cannot_execute_rpc():
    proc = base._psql(
        f"set role authenticated; select ensure_mock_correction_drafts('{M1}', '{U1}', '[]'::jsonb)",
        db=_DB, check=False)
    assert proc.returncode != 0 and "permission denied" in proc.stderr
