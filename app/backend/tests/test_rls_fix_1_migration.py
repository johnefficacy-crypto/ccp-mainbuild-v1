"""Migration 359 — RLS-FIX-1: learner writes via backend only; no anon writes.

Two layers, as for the other SEC-FIX migrations:
  * static: pins the migration TEXT (the 26 policy drops, the six owner SELECT
    replacements, the anon revokes, the self-check, profiles_update_own kept);
  * behaviour: on a real Postgres (CI's backend job sets EWP_PG_DSN; skipped
    otherwise), builds the 18 tables with their pre-359 policies and the
    Supabase-default grants, shows a client CAN write there (control), applies
    359 twice, and shows that a client then only reads its own rows, a table
    built without RLS gets it, anon gets
    "permission denied", the service role still writes, and a table created
    afterwards gives anon no write grant. It then runs the operator file
    app/supabase/tests/regression_359_rls_fix_1.sql against the same database.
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

_SUPABASE = pathlib.Path(__file__).resolve().parents[2] / "supabase"
_MIG_DIR = _SUPABASE / "migrations"
_PATH = _MIG_DIR / "359_rls_fix_1_backend_only_writes.sql"
_REGRESSION = _SUPABASE / "tests" / "regression_359_rls_fix_1.sql"
SQL = _PATH.read_text(encoding="utf-8")
BODY = re.sub(
    r"\s+", " ",
    "\n".join(line.split("--", 1)[0] for line in SQL.lower().splitlines()),
).strip()

# (table, policy, command, owner column) — the learner write policies of
# OPS-RLS-1 (2026-12-23), as their defining migrations create them.
DROPPED = [
    ("ai_conversations", "aic_owner_all", "all", "user_id"),
    ("ai_messages", "aim_owner_all", "all", "user_id"),
    ("reviews", "Users manage own reviews", "all", "user_id"),
    ("accountability_pairs", "ap_member_write", "insert", "user_id"),
    ("accountability_pairs", "ap_member_update", "update", "user_id"),
    ("tracked_recruitments", "tracked_manage_own", "all", "user_id"),
    ("user_exam_goals", "ueg_owner_write", "all", "user_id"),
    ("personal_notes", "pn_owner_all", "all", "user_id"),
    ("flashcard_decks", "fd_owner_all", "all", "user_id"),
    ("flashcard_reviews", "fr_owner_all", "all", "user_id"),
    ("lesson_progress", "Users manage own progress", "all", "user_id"),
    ("reminders", "reminders_owner_insert", "insert", "user_id"),
    ("reminders", "reminders_owner_update", "update", "user_id"),
    ("reminders", "reminders_owner_delete", "delete", "user_id"),
    ("report_exports", "re_owner_insert", "insert", "user_id"),
    ("social_session_attendance", "ssa_owner_write", "insert", "user_id"),
    ("social_session_attendance", "ssa_owner_update", "update", "user_id"),
    ("study_comparison_settings", "scs_owner_upsert", "insert", "user_id"),
    ("study_comparison_settings", "scs_owner_update", "update", "user_id"),
    ("notification_preferences", "notification_preferences_manage_own", "all", "user_id"),
    ("notification_preferences", "prefs_upsert_own", "all", "user_id"),
    ("notification_alerts", "alerts_update_own", "update", "user_id"),
    ("document_assets", "da_owner_insert_personal", "insert", "user_id"),
    ("document_assets", "da_owner_update_personal", "update", "user_id"),
    ("document_assets", "da_owner_delete_personal", "delete", "user_id"),
    ("moderation_items", "mi_reporter_insert", "insert", "user_id"),
]
TABLES = list(dict.fromkeys(t for t, *_ in DROPPED))

# FOR ALL policies that were the table's only owner read -> replacement.
REPLACED = {
    "ai_conversations": "aic_owner_select",
    "ai_messages": "aim_owner_select",
    "personal_notes": "pn_owner_select",
    "flashcard_decks": "fd_owner_select",
    "flashcard_reviews": "fr_owner_select",
    "lesson_progress": "lesson_progress_owner_select",
}
# Read-own policies that exist before 359 and must survive it untouched.
KEPT_READS = {
    "reviews": "Public reads reviews",
    "accountability_pairs": "ap_member_select",
    "tracked_recruitments": "tracked_select_own",
    "user_exam_goals": "ueg_owner_select",
    "reminders": "reminders_owner_select",
    "report_exports": "re_owner_read",
    "social_session_attendance": "ssa_owner_or_co_select",
    "study_comparison_settings": "scs_owner_select",
    "notification_preferences": "prefs_select_own",
    "notification_alerts": "alerts_select_own",
    "document_assets": "da_owner_select_personal",
    "moderation_items": "mi_reporter_read_own",
}


def _q(name: str) -> str:
    return f'"{name}"' if re.search(r"[^a-z0-9_]", name) else name


# ── static ───────────────────────────────────────────────────────────────────

def test_number_359_is_unique():
    assert [p.name for p in _MIG_DIR.glob("359_*.sql")] == [_PATH.name]


def test_tables_cover_the_ops_rls_1_list():
    assert len(DROPPED) == 26 and len(TABLES) == 18
    assert set(TABLES) == set(REPLACED) | set(KEPT_READS)


@pytest.mark.parametrize("table, policy", [(t, p) for t, p, *_ in DROPPED])
def test_drops_each_learner_write_policy(table, policy):
    quoted = f'"{policy.lower()}"'
    plain = policy.lower()
    assert (
        f"drop policy if exists {plain} on public.{table};" in BODY
        or f"drop policy if exists {quoted} on public.{table};" in BODY
    )
    # ... and the self-check names it.
    assert f"('{table}', '{policy}')" in SQL


@pytest.mark.parametrize("table, policy", sorted(REPLACED.items()))
def test_for_all_only_tables_get_an_owner_select(table, policy):
    assert f"drop policy if exists {policy} on public.{table};" in BODY
    assert re.search(
        rf"create policy {policy} on public\.{table} for select to authenticated "
        rf"using \((auth\.uid\(\) = user_id|user_id = auth\.uid\(\))\);",
        BODY,
    )


def test_drop_and_create_counts():
    assert BODY.count("drop policy if exists") == 26 + 6
    assert BODY.count("create policy") == 6
    assert "for insert" not in BODY and "for update" not in BODY
    assert "for delete" not in BODY and "for all" not in BODY


def test_profiles_and_existing_reads_are_untouched():
    assert "profiles" not in BODY
    for policy in KEPT_READS.values():
        assert policy.lower() not in BODY


def test_anon_write_grants_are_revoked():
    assert "revoke insert, update, delete, truncate on all tables in schema public from anon;" in BODY
    assert (
        "alter default privileges in schema public revoke insert, update, delete, truncate "
        "on tables from anon;"
    ) in BODY
    # SELECT stays with anon; authenticated keeps its grants.
    assert "revoke select" not in BODY and "revoke all" not in BODY
    assert "from authenticated" not in BODY
    assert not re.search(r"\bgrant\b", BODY)


def test_self_check_is_last_and_covers_the_three_conditions():
    tail = BODY[BODY.rindex("do $$"):]
    assert "raise exception 'rls-fix-1 self-check: learner write policies remain" in tail
    assert "raise exception 'rls-fix-1 self-check: tables in public with rls off" in tail
    assert "raise exception 'rls-fix-1 self-check: anon still holds write grants" in tail
    assert "not c.relrowsecurity" in tail
    assert tail.rstrip().endswith("end $$; commit;")


def test_single_transaction():
    assert BODY.startswith("begin;") and BODY.endswith("commit;")
    assert BODY.count("begin;") == 1 and BODY.count("commit;") == 1


@pytest.mark.parametrize("forbidden", [
    "drop table", "disable row level security", "delete from", "update public.",
    "insert into", "create or replace function", "create function", "create table",
    "add column", "drop column", "alter column",
])
def test_policy_and_grants_only(forbidden):
    assert forbidden not in BODY


def test_enables_rls_only_where_it_is_off():
    # The only ALTER TABLE is the dynamic ENABLE for tables with RLS off.
    assert BODY.count("alter table") == 1
    assert "execute format('alter table public.%i enable row level security', v_table);" in BODY
    loop = BODY[BODY.index("for v_table in"):BODY.index("execute format('alter table")]
    assert "not c.relrowsecurity" in loop and "n.nspname = 'public'" in loop
    assert BODY.index("execute format('alter table") < BODY.rindex("do $$")


def test_regression_file_runs_in_the_sql_editor():
    text = _REGRESSION.read_text(encoding="utf-8")
    code = [line for line in text.splitlines() if not line.lstrip().startswith("--")]
    assert not [line for line in code if line.lstrip().startswith("\\")], "psql meta-command"
    statements = [line.strip() for line in code if line.strip()]
    assert statements[0] == "BEGIN;" and statements[-1] == "ROLLBACK;"
    assert "COMMIT" not in text.upper().replace("-- COMMIT", "")


# ── behaviour (real Postgres) ────────────────────────────────────────────────

_DSN = os.environ.get("EWP_PG_DSN")
_PSQL = shutil.which("psql")
_DB = "rls_fix_1_359"

_U1 = "00000000-0000-0000-0000-000000035901"
_U2 = "00000000-0000-0000-0000-000000035902"

_ROLES = r"""
DO $$ BEGIN CREATE ROLE authenticated NOLOGIN; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN CREATE ROLE anon NOLOGIN; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN CREATE ROLE service_role NOLOGIN BYPASSRLS; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
CREATE SCHEMA IF NOT EXISTS auth;
-- As Supabase defines it: the JWT subject of the request.
CREATE OR REPLACE FUNCTION auth.uid() RETURNS uuid LANGUAGE sql STABLE AS $f$
  SELECT NULLIF(coalesce(
    NULLIF(current_setting('request.jwt.claim.sub', true), ''),
    NULLIF(current_setting('request.jwt.claims', true), '')::jsonb ->> 'sub'), '')::uuid $f$;
GRANT USAGE ON SCHEMA public, auth TO authenticated, anon, service_role;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA auth TO authenticated, anon, service_role;
-- Supabase-default privileges (OPS-RLS-1): every new table in public grants
-- everything to the three API roles.
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO anon, authenticated, service_role;
CREATE TABLE public.profiles (id uuid PRIMARY KEY, full_name text);
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
CREATE POLICY profiles_select_own ON public.profiles FOR SELECT USING (id = auth.uid());
CREATE POLICY profiles_update_own ON public.profiles FOR UPDATE
  USING (id = auth.uid()) WITH CHECK (id = auth.uid());
"""


def _setup_sql() -> str:
    parts = [_ROLES]
    for table in TABLES:
        extra = ""
        if table == "ai_messages":
            extra = ", conversation_id uuid, role text, content text"
        elif table == "reviews":
            extra = ", rating int, comment text"
        elif table == "tracked_recruitments":
            extra = ", recruitment_id uuid"
        parts.append(
            f"CREATE TABLE public.{table} (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), "
            f"user_id uuid, note text{extra});"
            f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY;"
        )
    for table, policy, cmd, col in DROPPED:
        using = f"USING (auth.uid() = {col})" if cmd != "insert" else ""
        check = f"WITH CHECK (auth.uid() = {col})" if cmd != "delete" else ""
        parts.append(
            f"CREATE POLICY {_q(policy)} ON public.{table} FOR {cmd.upper()} {using} {check};"
        )
    for table, policy in KEPT_READS.items():
        using = "true" if table == "reviews" else "auth.uid() = user_id"
        parts.append(f"CREATE POLICY {_q(policy)} ON public.{table} FOR SELECT USING ({using});")
    parts.append(f"INSERT INTO public.profiles VALUES ('{_U1}', 'u1'), ('{_U2}', 'u2');")
    for table in TABLES:
        parts.append(
            f"INSERT INTO public.{table} (user_id, note) VALUES ('{_U1}', 'seed'), ('{_U2}', 'seed');"
        )
    return "\n".join(parts)


def _psql(dsn: str, sql: str) -> str:
    require_shared_postgres("tests.test_rls_fix_1_migration._psql")
    out = subprocess.run(
        [_PSQL, dsn, "-v", "ON_ERROR_STOP=1", "-X", "-q", "-At", "-c", sql],
        capture_output=True, text=True,
    )
    if out.returncode:
        raise RuntimeError(out.stderr)
    return out.stdout.strip()


def _psql_file(dsn: str, path: pathlib.Path) -> subprocess.CompletedProcess:
    require_shared_postgres("tests.test_rls_fix_1_migration._psql_file")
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


def _as_anon(stmt: str) -> str:
    return f"BEGIN; SET LOCAL ROLE anon; {stmt}; COMMIT;"


def _last(out: str) -> str:
    return out.splitlines()[-1]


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


def test_behaviour_before_and_after_359(db):
    # Control: before 359 a client writes its own rows directly.
    for table in ("ai_messages", "reviews", "tracked_recruitments"):
        _psql(db, _as_client(_U1, _insert(table, _U1)))
    # anon holds the default write grant; only RLS stops it.
    with pytest.raises(RuntimeError, match="row-level security"):
        _psql(db, _as_anon(_insert("ai_messages", _U1)))
    assert _psql(db, "SELECT has_table_privilege('anon', 'public.ai_messages', 'INSERT')") == "t"

    # A table built without RLS (as 87 are on a database built from the repo).
    _psql(db, "CREATE TABLE public.rls_off_probe (id int)")
    _psql(db, "INSERT INTO public.rls_off_probe VALUES (1)")
    assert _last(_psql(db, _as_client(_U1, "SELECT count(*) FROM public.rls_off_probe"))) == "1"

    out = _psql_file(db, _PATH)
    assert out.returncode == 0, out.stderr
    assert "rls-fix-1 self-check: passed" in out.stderr

    assert "rls-fix-1: enabled RLS on public.rls_off_probe" in out.stderr

    # Idempotent re-run: nothing left to enable.
    again = _psql_file(db, _PATH)
    assert again.returncode == 0, again.stderr
    assert "rls-fix-1 self-check: passed" in again.stderr
    assert "enabled RLS on" not in again.stderr

    # RLS is now on everywhere in public; the probe is service-role only.
    assert _psql(db, """
        SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
         WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p') AND NOT c.relrowsecurity
    """) == "0"
    assert _last(_psql(db, _as_client(_U1, "SELECT count(*) FROM public.rls_off_probe"))) == "0"
    assert _last(_psql(
        db, "BEGIN; SET LOCAL ROLE service_role; SELECT count(*) FROM public.rls_off_probe; COMMIT;",
    )) == "1"

    # No client write policy is left on any of the 18 tables.
    assert _psql(db, f"""
        SELECT count(*) FROM pg_policies
         WHERE schemaname = 'public' AND tablename = ANY (ARRAY{TABLES!r})
           AND cmd <> 'SELECT'
    """) == "0"
    # The profile update policy is kept.
    assert _psql(db, """
        SELECT cmd FROM pg_policies
         WHERE tablename = 'profiles' AND policyname = 'profiles_update_own'
    """) == "UPDATE"

    for table in TABLES:
        # Client writes: INSERT is refused; UPDATE and DELETE reach no row.
        with pytest.raises(RuntimeError, match="row-level security"):
            _psql(db, _as_client(_U1, _insert(table, _U1)))
        assert _last(_psql(db, _as_client(
            _U1, f"WITH u AS (UPDATE public.{table} SET note = 'x' RETURNING 1) SELECT count(*) FROM u",
        ))) == "0"
        assert _last(_psql(db, _as_client(
            _U1, f"WITH d AS (DELETE FROM public.{table} RETURNING 1) SELECT count(*) FROM d",
        ))) == "0"
        # Owner read: own rows, and (reviews apart, which is public) only those.
        own = _last(_psql(db, _as_client(
            _U1, f"SELECT count(*) FROM public.{table} WHERE user_id = '{_U1}'",
        )))
        assert int(own) >= 1, table
        if table != "reviews":
            assert _last(_psql(db, _as_client(
                _U1, f"SELECT count(*) FROM public.{table} WHERE user_id = '{_U2}'",
            ))) == "0", table
        # anon: no grant at all.
        with pytest.raises(RuntimeError, match="permission denied"):
            _psql(db, _as_anon(_insert(table, _U1)))
        with pytest.raises(RuntimeError, match="permission denied"):
            _psql(db, _as_anon(f"DELETE FROM public.{table}"))

    # anon keeps SELECT (public catalogue reads); authenticated keeps its grants.
    assert _psql(db, "SELECT has_table_privilege('anon', 'public.reviews', 'SELECT')") == "t"
    assert int(_last(_psql(db, _as_anon("SELECT count(*) FROM public.reviews")))) >= 2
    assert _psql(db, "SELECT has_table_privilege('authenticated', 'public.ai_messages', 'INSERT')") == "t"

    # The profile owner still updates their own row.
    assert _last(_psql(db, _as_client(
        _U1, "WITH u AS (UPDATE public.profiles SET full_name = 'new' RETURNING 1) SELECT count(*) FROM u",
    ))) == "1"

    # The service role (FastAPI) still writes.
    for table in TABLES:
        assert _last(_psql(db, (
            f"BEGIN; SET LOCAL ROLE service_role; "
            f"WITH i AS (INSERT INTO public.{table} (user_id, note) VALUES ('{_U1}', 'svc') RETURNING 1) "
            f"SELECT count(*) FROM i; COMMIT;"
        ))) == "1", table

    # A table created after 359 gives anon no write grant, but still SELECT.
    _psql(db, "CREATE TABLE public.future_table (id int); "
              "ALTER TABLE public.future_table ENABLE ROW LEVEL SECURITY;")
    assert _psql(db, """
        SELECT string_agg(p || '=' || has_table_privilege('anon', 'public.future_table', p)::text, ','
                          ORDER BY p)
          FROM unnest(ARRAY['DELETE', 'INSERT', 'SELECT', 'TRUNCATE', 'UPDATE']) p
    """) == "DELETE=false,INSERT=false,SELECT=true,TRUNCATE=false,UPDATE=false"
    assert _psql(db, "SELECT has_table_privilege('authenticated', 'public.future_table', 'INSERT')") == "t"


def test_operator_regression_file_passes(db):
    # Runs after the test above (same module, same database, 359 applied).
    out = _psql_file(db, _REGRESSION)
    assert out.returncode == 0, out.stderr
    passes = re.findall(r"NOTICE:\s+(PASS \w+)", out.stderr)
    assert passes == ["PASS 1a", "PASS 1b", "PASS 1c", "PASS 2a", "PASS 2b", "PASS 2c",
                      "PASS 3a", "PASS 3b"]
    assert "FAIL" not in out.stderr
    assert out.stdout.rstrip().endswith("ROLLBACK")
    # Nothing persisted.
    assert _psql(db, "SELECT count(*) FROM public.ai_messages WHERE content = 'regress-359'") == "0"
