"""Migration 361 — DB-TIDY-1: last learner write policies, duplicate indexes,
EXECUTE on SECURITY DEFINER trigger functions, hot-path foreign-key indexes.

Two layers, as for the other SEC/RLS migrations:
  * static: pins the migration TEXT (the six policy drops, the seven index
    drops, the seven revokes, the FK index list, the self-check);
  * behaviour: on a real Postgres (CI's backend job sets EWP_PG_DSN; skipped
    otherwise), builds the affected objects as production has them, shows a
    client CAN write the three tables (control), applies 361 twice, and shows
    that a client then only reads its own rows, the duplicates are gone and
    the kept indexes remain, the trigger functions are no longer executable by
    clients but their triggers still fire, and each FK index is created once.
"""
from __future__ import annotations

import os
import pathlib
import re
import shutil
import subprocess

import pytest

from tests._shared_postgres import require_shared_postgres

pytestmark = pytest.mark.shared_postgres

_MIG_DIR = pathlib.Path(__file__).resolve().parents[2] / "supabase" / "migrations"
_PATH = _MIG_DIR / "361_db_tidy_1_advisor_cleanup.sql"
SQL = _PATH.read_text(encoding="utf-8")
BODY = re.sub(
    r"\s+", " ",
    "\n".join(line.split("--", 1)[0] for line in SQL.lower().splitlines()),
).strip()

LEARNER_TABLES = ["study_nudge_dismissals", "user_study_plan_preferences", "user_topic_error_patterns"]
DROPPED_POLICIES = [(t, f"{t}_owner_{cmd}") for t in LEARNER_TABLES for cmd in ("insert", "update")]
KEPT_POLICIES = [(t, f"{t}_owner_select") for t in LEARNER_TABLES]

# (table, dropped duplicate, index kept)
DUPLICATES = [
    ("community_resources", "community_resources_status_idx", "idx_community_resources_status_created"),
    ("extracted_field_evidence", "idx_evidence_document_id", "idx_field_evidence_document"),
    ("extracted_field_evidence", "idx_evidence_field_name", "idx_field_evidence_field_name"),
    ("extracted_field_evidence", "idx_evidence_reviewer_status", "idx_field_evidence_reviewer_status"),
    ("extracted_field_evidence", "idx_evidence_scrape_queue_id", "idx_extracted_field_evidence_scrape_queue_id"),
    ("extracted_field_evidence", "idx_field_evidence_queue", "idx_extracted_field_evidence_scrape_queue_id"),
    ("profiles", "profiles_id_idx", "profiles_pkey"),
]

TRIGGER_FUNCTIONS = [
    "ca_guard_bundle_membership_mutation",
    "fn_courses_protect_seller_columns",
    "fn_enqueue_eligibility_for_new_recruitment",
    "fn_invalidate_pyq_projection",
    "fn_profiles_protect_consent_columns",
    "fn_profiles_protect_privacy_columns",
    "fn_profiles_protect_privileged_columns",
]

HOT_TABLES = {
    "mock_attempt_events", "mock_attempt_responses", "mock_attempts", "descriptive_attempts",
    "current_affairs_attempts", "community_threads", "community_replies", "community_votes",
    "revision_items", "notification_alerts",
}


def _fk_list() -> list[tuple[str, str]]:
    block = SQL[SQL.index("FROM (VALUES"):SQL.index(") AS t(tbl, cols)")]
    return re.findall(r"\('([a-z_]+)',\s*'([a-z_,]+)'\)", block)


# ── static ───────────────────────────────────────────────────────────────────

def test_number_361_is_unique():
    assert [p.name for p in _MIG_DIR.glob("361_*.sql")] == [_PATH.name]


@pytest.mark.parametrize("table, policy", DROPPED_POLICIES)
def test_drops_each_learner_write_policy(table, policy):
    assert f"drop policy if exists {policy} on public.{table};" in BODY
    assert f"('{table}', '{policy}')" in SQL  # ... and the self-check names it


def test_only_write_policies_are_touched():
    assert BODY.count("drop policy if exists") == 6
    assert "create policy" not in BODY
    for _, policy in KEPT_POLICIES:
        assert policy not in BODY


@pytest.mark.parametrize("table, dropped, kept", DUPLICATES)
def test_drops_the_duplicate_and_keeps_the_other(table, dropped, kept):
    assert f"drop index if exists public.{dropped};" in BODY
    assert f"drop index if exists public.{kept};" not in BODY


def test_index_drops_are_exactly_the_duplicates():
    assert BODY.count("drop index") == len(DUPLICATES)
    assert "drop index if exists public.profiles_pkey" not in BODY
    assert "drop constraint" not in BODY


@pytest.mark.parametrize("name", TRIGGER_FUNCTIONS)
def test_revokes_execute_on_each_trigger_function(name):
    assert f"'{name}'" in BODY


def test_revoke_is_from_client_roles_only_and_is_admin_untouched():
    assert BODY.count("revoke execute on function") == 2
    assert "revoke execute on function public.%i() from public, anon, authenticated" in BODY
    assert "revoke execute on function %s from public, anon, authenticated" in BODY
    assert "service_role" not in BODY
    assert "is_admin" not in BODY
    assert not re.search(r"\bgrant\b", BODY)
    # The sweep only reaches SECURITY DEFINER trigger functions in public.
    sweep = BODY[BODY.index("v_fn regprocedure"):BODY.index("v_row record")]
    assert "p.prosecdef" in sweep and "p.prorettype = 'trigger'::regtype" in sweep
    assert "n.nspname = 'public'" in sweep


def test_fk_index_list_is_bounded_and_on_hot_paths():
    fks = _fk_list()
    assert 0 < len(fks) <= 40
    assert len(set(fks)) == len(fks)
    for table, _ in fks:
        assert table in HOT_TABLES or table.startswith("study_"), table
    # Admin moderation columns are not learner hot paths.
    assert ("study_groups", "frozen_by") not in fks
    assert ("study_leaderboard_entries", "hidden_by") not in fks


def test_fk_indexes_are_created_only_where_missing():
    block = BODY[BODY.index("from (values"):BODY.index("created % foreign-key indexes")]
    assert "to_regclass" in block and "column missing" in block
    assert "(i.indkey::int2[])[0:array_length(v_attnums, 1) - 1] = v_attnums" in block
    assert "create index if not exists %i on public.%i (%s)" in block
    assert "concurrently" not in BODY


def test_self_check_is_last_and_covers_the_three_conditions():
    tail = BODY[BODY.rindex("do $$"):]
    assert "raise exception 'db-tidy-1 self-check: learner write policies remain" in tail
    assert "raise exception 'db-tidy-1 self-check: public.profiles_pkey is missing" in tail
    assert "raise exception 'db-tidy-1 self-check: trigger functions executable by anon" in tail
    assert tail.rstrip().endswith("end $$; commit;")


def test_single_transaction():
    assert BODY.startswith("begin;") and BODY.endswith("commit;")
    assert BODY.count("begin;") == 1 and BODY.count("commit;") == 1


@pytest.mark.parametrize("forbidden", [
    "drop table", "disable row level security", "delete from", "update public.",
    "insert into", "create or replace function", "create function", "create table",
    "add column", "drop column", "alter column", "alter table", "drop function",
])
def test_policies_indexes_and_privileges_only(forbidden):
    assert forbidden not in BODY


# ── behaviour (real Postgres) ────────────────────────────────────────────────

_DSN = os.environ.get("EWP_PG_DSN")
_PSQL = shutil.which("psql")
_DB = "db_tidy_1_361"

_U1 = "00000000-0000-0000-0000-000000036001"
_U2 = "00000000-0000-0000-0000-000000036002"

_SETUP = r"""
DO $$ BEGIN CREATE ROLE authenticated NOLOGIN; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN CREATE ROLE anon NOLOGIN; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN CREATE ROLE service_role NOLOGIN BYPASSRLS; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
CREATE SCHEMA IF NOT EXISTS auth;
CREATE OR REPLACE FUNCTION auth.uid() RETURNS uuid LANGUAGE sql STABLE AS $f$
  SELECT NULLIF(current_setting('request.jwt.claim.sub', true), '')::uuid $f$;
GRANT USAGE ON SCHEMA public, auth TO authenticated, anon, service_role;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA auth TO authenticated, anon, service_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO anon, authenticated, service_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT EXECUTE ON FUNCTIONS TO anon, authenticated, service_role;

-- profiles: the primary key and its duplicate, as migration 009 left them.
CREATE TABLE public.profiles (id uuid PRIMARY KEY, full_name text, role text DEFAULT 'user');
CREATE UNIQUE INDEX profiles_id_idx ON public.profiles (id);
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
CREATE POLICY profiles_select_own ON public.profiles FOR SELECT USING (id = auth.uid());
CREATE POLICY profiles_update_own ON public.profiles FOR UPDATE
  USING (id = auth.uid()) WITH CHECK (id = auth.uid());

-- Duplicate index pairs.
CREATE TABLE public.community_resources (id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  status text, created_at timestamptz DEFAULT now());
CREATE INDEX idx_community_resources_status_created ON public.community_resources (status, created_at DESC);
CREATE INDEX community_resources_status_idx ON public.community_resources (status, created_at DESC);
CREATE TABLE public.extracted_field_evidence (id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  document_id uuid, scrape_queue_id uuid, field_name text, reviewer_status text);
CREATE INDEX idx_evidence_document_id ON public.extracted_field_evidence (document_id);
CREATE INDEX idx_evidence_scrape_queue_id ON public.extracted_field_evidence (scrape_queue_id);
CREATE INDEX idx_evidence_field_name ON public.extracted_field_evidence (field_name);
CREATE INDEX idx_evidence_reviewer_status ON public.extracted_field_evidence (reviewer_status);
CREATE INDEX idx_extracted_field_evidence_scrape_queue_id ON public.extracted_field_evidence (scrape_queue_id);
CREATE INDEX idx_field_evidence_document ON public.extracted_field_evidence (document_id);
CREATE INDEX idx_field_evidence_queue ON public.extracted_field_evidence (scrape_queue_id);
CREATE INDEX idx_field_evidence_field_name ON public.extracted_field_evidence (field_name);
CREATE INDEX idx_field_evidence_reviewer_status ON public.extracted_field_evidence (reviewer_status);

-- Hot-path tables: no FK index (study_tasks), a single-column index that does
-- not cover the composite FK (mock_attempts), an index that already covers the
-- FK (community_votes.user_id), and a column production has but this database
-- lacks (revision_items.topic_id).
CREATE TABLE public.study_tasks (id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  plan_version_id uuid, subject_id uuid, exam_cycle_id uuid, exam_phase_id uuid,
  exam_topic_coverage_id uuid);
CREATE TABLE public.mock_attempts (id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid, generated_blueprint_id uuid);
CREATE INDEX mock_attempts_blueprint_only ON public.mock_attempts (generated_blueprint_id);
CREATE TABLE public.community_votes (id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid, thread_id uuid, reply_id uuid);
CREATE INDEX community_votes_user_thread ON public.community_votes (user_id, thread_id);
CREATE TABLE public.revision_items (id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid, subject_id uuid);
"""

# Six of the seven trigger functions (the courses one is created only when
# public.courses exists, as in migration 351) plus one this migration does not
# name, all SECURITY DEFINER with the Supabase-default EXECUTE grants.
_PRESENT_FUNCTIONS = [f for f in TRIGGER_FUNCTIONS if f != "fn_courses_protect_seller_columns"]
_EXTRA_FUNCTION = "zz_other_definer_trigger"


def _setup_sql() -> str:
    parts = [_SETUP]
    for table in LEARNER_TABLES:
        parts.append(
            f"CREATE TABLE public.{table} (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), "
            f"user_id uuid NOT NULL, note text);"
            f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY;"
            f"CREATE POLICY {table}_owner_select ON public.{table} FOR SELECT TO authenticated "
            f"USING (auth.uid() = user_id);"
            f"CREATE POLICY {table}_owner_insert ON public.{table} FOR INSERT TO authenticated "
            f"WITH CHECK (auth.uid() = user_id);"
            f"CREATE POLICY {table}_owner_update ON public.{table} FOR UPDATE TO authenticated "
            f"USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);"
            f"INSERT INTO public.{table} (user_id, note) VALUES ('{_U1}', 'seed'), ('{_U2}', 'seed');"
        )
    for name in _PRESENT_FUNCTIONS + [_EXTRA_FUNCTION]:
        body = "BEGIN RETURN NEW; END;"
        if name == "fn_profiles_protect_privileged_columns":
            # As migration 195: a client cannot change its own role.
            body = (
                "BEGIN IF current_user <> 'service_role' THEN NEW.role := OLD.role; END IF; "
                "RETURN NEW; END;"
            )
        parts.append(
            f"CREATE FUNCTION public.{name}() RETURNS trigger LANGUAGE plpgsql "
            f"SECURITY DEFINER SET search_path = public AS $f$ {body} $f$;"
        )
    parts.append(
        "CREATE TRIGGER trg_profiles_protect_privileged_columns BEFORE UPDATE ON public.profiles "
        "FOR EACH ROW EXECUTE FUNCTION public.fn_profiles_protect_privileged_columns();"
    )
    # A plain (not SECURITY DEFINER) trigger function and a non-trigger
    # function, neither of which the migration may touch.
    parts.append(
        "CREATE FUNCTION public.plain_trigger() RETURNS trigger LANGUAGE plpgsql AS $f$ BEGIN RETURN NEW; END; $f$;"
        "CREATE FUNCTION public.is_admin(uuid) RETURNS boolean LANGUAGE sql STABLE SECURITY DEFINER "
        "AS $f$ SELECT false $f$;"
    )
    parts.append(f"INSERT INTO public.profiles VALUES ('{_U1}', 'u1', 'user'), ('{_U2}', 'u2', 'user');")
    return "\n".join(parts)


def _psql(dsn: str, sql: str) -> str:
    require_shared_postgres("tests.test_db_tidy_1_migration._psql")
    out = subprocess.run(
        [_PSQL, dsn, "-v", "ON_ERROR_STOP=1", "-X", "-q", "-At", "-c", sql],
        capture_output=True, text=True,
    )
    if out.returncode:
        raise RuntimeError(out.stderr)
    return out.stdout.strip()


def _psql_file(dsn: str, path: pathlib.Path) -> subprocess.CompletedProcess:
    require_shared_postgres("tests.test_db_tidy_1_migration._psql_file")
    return subprocess.run(
        [_PSQL, dsn, "-v", "ON_ERROR_STOP=1", "-X", "-f", str(path)],
        capture_output=True, text=True,
    )


def _db_dsn(dsn: str, name: str) -> str:
    scheme, rest = dsn.split("://", 1)
    head, _, tail = rest.partition("/")
    qs = tail.split("?", 1)
    return f"{scheme}://{head}/{name}" + (f"?{qs[1]}" if len(qs) > 1 else "")


def _as_client(uid: str, stmt: str) -> str:
    return (
        f"BEGIN; SET LOCAL ROLE authenticated; "
        f"SELECT set_config('request.jwt.claim.sub', '{uid}', true); {stmt}; COMMIT;"
    )


def _last(out: str) -> str:
    return out.splitlines()[-1]


def _indexes(db: str) -> set[str]:
    return set(_psql(db, "SELECT indexname FROM pg_indexes WHERE schemaname = 'public'").splitlines())


def _can_execute(db: str, role: str, fn: str) -> bool:
    return _psql(db, f"SELECT has_function_privilege('{role}', 'public.{fn}()', 'EXECUTE')") == "t"


@pytest.fixture(scope="module")
def db():
    if not (_DSN and _PSQL and _DSN.startswith(("postgresql://", "postgres://"))):
        pytest.skip("set EWP_PG_DSN (postgresql:// URI) and have psql to run")
    _psql(_DSN, f"DROP DATABASE IF EXISTS {_DB}")
    _psql(_DSN, f"CREATE DATABASE {_DB}")
    dsn = _db_dsn(_DSN, _DB)
    _psql(dsn, _setup_sql())
    yield dsn
    _psql(_DSN, f"DROP DATABASE IF EXISTS {_DB}")


def _insert(table: str, uid: str) -> str:
    return f"INSERT INTO public.{table} (user_id, note) VALUES ('{uid}', 'client')"


def test_behaviour_before_and_after_361(db):
    # Control: before 361 a client writes its own rows directly, and can
    # execute the trigger functions.
    for table in LEARNER_TABLES:
        _psql(db, _as_client(_U1, _insert(table, _U1)))
    assert _can_execute(db, "anon", "fn_profiles_protect_consent_columns")
    assert {"profiles_id_idx", "community_resources_status_idx"} <= _indexes(db)

    out = _psql_file(db, _PATH)
    assert out.returncode == 0, out.stderr
    assert "db-tidy-1 self-check: passed" in out.stderr
    assert "skipped public.fn_courses_protect_seller_columns(): no such function" in out.stderr
    assert f"revoked EXECUTE on {_EXTRA_FUNCTION}()" in out.stderr
    assert "skipped revision_items(topic_id): column missing" in out.stderr
    assert "skipped study_plans(active_phase_id): no such table" in out.stderr
    first_indexes = _indexes(db)

    # Idempotent re-run: nothing left to revoke or create.
    again = _psql_file(db, _PATH)
    assert again.returncode == 0, again.stderr
    assert "db-tidy-1 self-check: passed" in again.stderr
    assert "revoked EXECUTE" not in again.stderr
    assert "created 0 foreign-key indexes" in again.stderr
    assert _indexes(db) == first_indexes

    # 1. Policies: client INSERT refused, UPDATE reaches no row, owner SELECT
    #    still returns only the learner's own rows; the service role writes.
    for table in LEARNER_TABLES:
        with pytest.raises(RuntimeError, match="row-level security"):
            _psql(db, _as_client(_U1, _insert(table, _U1)))
        assert _last(_psql(db, _as_client(
            _U1, f"WITH u AS (UPDATE public.{table} SET note = 'x' RETURNING 1) SELECT count(*) FROM u",
        ))) == "0"
        assert int(_last(_psql(db, _as_client(
            _U1, f"SELECT count(*) FROM public.{table} WHERE user_id = '{_U1}'",
        )))) >= 1
        assert _last(_psql(db, _as_client(
            _U1, f"SELECT count(*) FROM public.{table} WHERE user_id = '{_U2}'",
        ))) == "0"
        _psql(db, f"BEGIN; SET LOCAL ROLE service_role; {_insert(table, _U2)}; COMMIT;")
        assert _psql(db, f"""
            SELECT string_agg(policyname, ',' ORDER BY policyname) FROM pg_policies
             WHERE schemaname = 'public' AND tablename = '{table}'
        """) == f"{table}_owner_select"

    # 2. Duplicates gone, the kept index of each pair remains.
    indexes = _indexes(db)
    for _, dropped, kept in DUPLICATES:
        assert dropped not in indexes
        assert kept in indexes

    # 3. No client role can execute a SECURITY DEFINER trigger function; the
    #    service role keeps EXECUTE; the trigger still fires for a client.
    for fn in _PRESENT_FUNCTIONS + [_EXTRA_FUNCTION]:
        for role in ("anon", "authenticated"):
            assert not _can_execute(db, role, fn), (fn, role)
        assert _can_execute(db, "service_role", fn), fn
    assert _psql(db, """
        SELECT count(*) FROM pg_proc p, aclexplode(p.proacl) a
         WHERE p.proname = 'fn_profiles_protect_consent_columns' AND a.grantee = 0
    """) == "0"  # PUBLIC
    _psql(db, _as_client(_U1, f"UPDATE public.profiles SET full_name = 'new', role = 'admin' WHERE id = '{_U1}'"))
    assert _psql(db, f"SELECT full_name || ':' || role FROM public.profiles WHERE id = '{_U1}'") == "new:user"
    # Untouched: a plain trigger function and is_admin(uuid).
    assert _can_execute(db, "anon", "plain_trigger")
    assert _psql(db, "SELECT has_function_privilege('anon', 'public.is_admin(uuid)', 'EXECUTE')") == "t"

    # 4. FK indexes: created where missing, not duplicated where covered.
    for name in (
        "idx_study_tasks_plan_version_id", "idx_study_tasks_subject_id",
        "idx_study_tasks_exam_cycle_id", "idx_study_tasks_exam_phase_id",
        "idx_study_tasks_exam_topic_coverage_id",
        "idx_mock_attempts_generated_blueprint_id_user_id",
        "idx_community_votes_thread_id", "idx_community_votes_reply_id",
        "idx_revision_items_subject_id",
    ):
        assert name in indexes, name
    assert "idx_community_votes_user_id" not in indexes  # covered by (user_id, thread_id)
    assert "idx_revision_items_topic_id" not in indexes  # column absent here
    assert _psql(db, """
        SELECT pg_get_indexdef('public.idx_mock_attempts_generated_blueprint_id_user_id'::regclass)
    """).endswith("(generated_blueprint_id, user_id)")


def test_self_check_fails_when_a_policy_is_put_back(db):
    # A write policy recreated inside the migration's transaction makes the
    # self-check raise and the whole migration roll back.
    sql = SQL.replace(
        "-- Self-check -",
        "CREATE POLICY user_topic_error_patterns_owner_insert ON public.user_topic_error_patterns "
        "FOR INSERT TO authenticated WITH CHECK (true);\n-- Self-check -",
        1,
    )
    out = subprocess.run(
        [_PSQL, db, "-v", "ON_ERROR_STOP=1", "-X", "-c", sql],
        capture_output=True, text=True,
    )
    assert out.returncode != 0
    assert "learner write policies remain: user_topic_error_patterns.user_topic_error_patterns_owner_insert" in out.stderr
    assert _psql(db, """
        SELECT count(*) FROM pg_policies WHERE policyname = 'user_topic_error_patterns_owner_insert'
    """) == "0"
