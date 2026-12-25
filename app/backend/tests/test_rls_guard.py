"""RLS-FIX-1 guard: migrations after 359 cannot reopen what it closed.

Migration 359 left every table in ``public`` with RLS on, learner data
writable only by FastAPI on the service role, and ``anon`` without a write
grant. This reads the TEXT of every later migration (no database) and fails
when one:

  * creates a table in ``public`` and does not ``ENABLE ROW LEVEL SECURITY``
    on it in the same file;
  * creates an INSERT / UPDATE / DELETE / ALL policy for a client role
    (``public``, ``authenticated``, ``anon``, or no ``TO`` clause) on a
    learner-data table, unless the policy is named in ``ALLOWED_WRITE_POLICIES``;
  * grants a write privilege on tables to ``anon`` (or ``PUBLIC``, which anon
    inherits), directly or through default privileges.

Limits: SQL assembled at run time (``EXECUTE format(...)`` with the table or
policy name as an argument) is not parsed. The operator regression
``app/supabase/tests/regression_359_rls_fix_1.sql`` checks the live result.
"""
from __future__ import annotations

import pathlib
import re

import pytest

_MIG_DIR = pathlib.Path(__file__).resolve().parents[2] / "supabase" / "migrations"

# Migrations up to and including this one are history: 359 itself fixed them.
BASELINE = 359

# Tables holding a learner's own data. Clients may read their own rows; every
# write goes through FastAPI on the service role (SEC-FIX-1). Add a table here
# when a migration creates one that stores per-learner rows.
LEARNER_TABLES = frozenset({
    # RLS-FIX-1 (359)
    "ai_conversations", "ai_messages", "reviews", "accountability_pairs",
    "tracked_recruitments", "user_exam_goals", "personal_notes",
    "flashcard_decks", "flashcard_reviews", "lesson_progress", "reminders",
    "report_exports", "social_session_attendance", "study_comparison_settings",
    "notification_preferences", "notification_alerts", "document_assets",
    "moderation_items", "profiles",
    # SEC-FIX-1 (311)
    "study_group_members", "accountability_group_members",
    "accountability_partner_requests", "study_groups",
    "user_trap_drill_attempts", "mock_score_verification",
    "descriptive_attempts", "descriptive_attempt_pages",
    "community_resource_votes", "community_resource_reports",
    "mentor_session_feedback",
    # SEC-FIX-1c (337)
    "user_topic_mastery", "revision_items", "flashcards", "mistake_entries",
    # SEC-FIX-1d (344)
    "mock_attempts", "mock_attempt_responses",
    # DB-TIDY-1 (361)
    "study_nudge_dismissals", "user_study_plan_preferences",
    "user_topic_error_patterns",
    # SOCIAL-FIX-1 (368)
    "partner_match_preferences",
})

# Client write policies that may exist on a learner table: (table, policy),
# both lower-case.
# Each entry needs a comment saying what makes the direct write safe.
ALLOWED_WRITE_POLICIES = frozenset({
    # Owner UPDATE of the profile row. Privileged columns are pinned by the
    # triggers of migration 195, consent columns by migration 349.
    ("profiles", "profiles_update_own"),
})

_CLIENT_ROLES = frozenset({"public", "authenticated", "anon"})
_WRITE_CMDS = frozenset({"insert", "update", "delete", "all"})
_WRITE_PRIVS = re.compile(r"\b(insert|update|delete|truncate|all)\b")
_IDENT = r'(?:"[^"]+"|[a-z_][\w$]*)'


def normalise(sql: str) -> str:
    """Lower-case, comments removed, whitespace collapsed."""
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    sql = "\n".join(line.split("--", 1)[0] for line in sql.splitlines())
    return re.sub(r"\s+", " ", sql.lower()).strip()


def _bare(ident: str) -> str:
    return ident.strip().strip('"')


def _public_table(qualified: str) -> str | None:
    """Table name when ``qualified`` is in schema public (or unqualified)."""
    parts = re.findall(_IDENT, qualified)
    if len(parts) == 1:
        return _bare(parts[0])
    if len(parts) == 2 and _bare(parts[0]) == "public":
        return _bare(parts[1])
    return None


def tables_without_rls(sql: str) -> list[str]:
    body = normalise(sql)
    created = []
    for m in re.finditer(
        rf"\bcreate (?P<kind>(?:global |local )?(?:temp|temporary|unlogged) )?table "
        rf"(?:if not exists )?(?P<name>{_IDENT}(?:\.{_IDENT})?)",
        body,
    ):
        kind = m.group("kind") or ""
        if "temp" in kind:
            continue
        table = _public_table(m.group("name"))
        if table and table not in created:
            created.append(table)
    missing = []
    for table in created:
        enabled = re.search(
            rf'\balter table (?:if exists )?(?:only )?(?:public\.)?"?{re.escape(table)}"? '
            rf"enable row level security\b",
            body,
        )
        if not enabled:
            missing.append(table)
    return missing


def client_write_policies(sql: str) -> list[tuple[str, str, str]]:
    """(table, policy, command) for client write policies on learner tables
    that are not allowlisted."""
    body = normalise(sql)
    found = []
    for m in re.finditer(
        rf"\bcreate policy (?P<policy>{_IDENT}) on (?:only )?"
        rf"(?P<table>{_IDENT}(?:\.{_IDENT})?)(?P<rest>[^;]*)",
        body,
    ):
        table = _public_table(m.group("table"))
        policy = _bare(m.group("policy"))
        if table not in LEARNER_TABLES or (table, policy) in ALLOWED_WRITE_POLICIES:
            continue
        head = re.split(r"\busing\b|\bwith check\b", m.group("rest"), maxsplit=1)[0]
        cmd = re.search(r"\bfor (all|select|insert|update|delete)\b", head)
        command = cmd.group(1) if cmd else "all"
        to = re.search(r"\bto (.+)$", head.strip())
        roles = (
            {_bare(r) for r in re.split(r"\s*,\s*", to.group(1).strip())} if to else {"public"}
        )
        if command in _WRITE_CMDS and roles & _CLIENT_ROLES:
            found.append((table, policy, command))
    return found


def anon_write_grants(sql: str) -> list[str]:
    """GRANT statements that give anon (or PUBLIC) a write privilege on tables."""
    body = normalise(sql)
    found = []
    for m in re.finditer(r"\bgrant (?P<privs>[^;]*?) on (?P<target>[^;]*?) to (?P<grantees>[^;]*)", body):
        privs = re.sub(r"\([^)]*\)", " ", m.group("privs"))  # column lists
        if not _WRITE_PRIVS.search(privs):
            continue
        target = m.group("target").strip()
        if re.match(
            r"(all )?(function|functions|procedure|procedures|routine|routines|sequence|"
            r"sequences|schema|schemas|type|types|domain|language|database|"
            r"foreign data wrapper|foreign server|large object|parameter|tablespace)\b",
            target,
        ):
            continue
        grantees = re.split(r"\bwith grant option\b|\bgranted by\b", m.group("grantees"))[0]
        names = {_bare(g) for g in re.split(r"\s*,\s*", grantees.strip())}
        if names & {"anon", "public"}:
            found.append(m.group(0).strip())
    return found


def violations(name: str, sql: str) -> list[str]:
    out = [
        f"{name}: creates public.{t} without ALTER TABLE public.{t} ENABLE ROW LEVEL SECURITY "
        f"in the same migration"
        for t in tables_without_rls(sql)
    ]
    out += [
        f"{name}: policy {p!r} lets a client role {c.upper()} on learner table public.{t}. "
        f"Learner writes go through FastAPI on the service role (SEC-FIX-1); if this direct "
        f"write is safe, add ({t!r}, {p!r}) to ALLOWED_WRITE_POLICIES in tests/test_rls_guard.py "
        f"with the reason"
        for t, p, c in client_write_policies(sql)
    ]
    out += [
        f"{name}: grants a write privilege to anon/PUBLIC ({g!r}); anon holds no write grant "
        f"in public (RLS-FIX-1)"
        for g in anon_write_grants(sql)
    ]
    return out


def _later_migrations() -> list[pathlib.Path]:
    out = []
    for path in sorted(_MIG_DIR.glob("*.sql")):
        m = re.match(r"(\d+)_", path.name)
        if m and int(m.group(1)) > BASELINE:
            out.append(path)
    return out


# ── the guard ────────────────────────────────────────────────────────────────

def test_baseline_migration_exists():
    assert [p.name for p in _MIG_DIR.glob(f"{BASELINE}_*.sql")] == [
        "359_rls_fix_1_backend_only_writes.sql"
    ]


def test_migrations_after_baseline_keep_rls_fix_1():
    problems = []
    for path in _later_migrations():
        problems += violations(path.name, path.read_text(encoding="utf-8"))
    assert not problems, "\n".join(problems)


# ── the guard's own behaviour ────────────────────────────────────────────────

def test_table_without_rls_is_flagged():
    assert tables_without_rls("CREATE TABLE IF NOT EXISTS public.foo (id uuid);") == ["foo"]
    assert tables_without_rls("create table bar (id uuid);") == ["bar"]


def test_table_with_rls_passes():
    sql = """
    CREATE TABLE IF NOT EXISTS public.foo (id uuid);
    -- alter table public.other enable row level security;
    ALTER TABLE public.foo
      ENABLE ROW LEVEL SECURITY;
    """
    assert tables_without_rls(sql) == []


def test_rls_on_another_table_does_not_count():
    sql = "create table public.foo (id uuid); alter table public.foobar enable row level security;"
    assert tables_without_rls(sql) == ["foo"]


@pytest.mark.parametrize("sql", [
    "create temp table scratch (id int);",
    "CREATE TEMPORARY TABLE scratch AS SELECT 1;",
    "create table audit.events (id uuid);",
    "-- create table public.commented (id uuid);",
])
def test_non_public_tables_are_ignored(sql):
    assert tables_without_rls(sql) == []


@pytest.mark.parametrize("sql, expected", [
    ("create policy p on public.ai_messages for insert to authenticated with check (true);",
     ("ai_messages", "p", "insert")),
    ("CREATE POLICY \"Users manage\" ON public.reviews FOR ALL USING (user_id = auth.uid());",
     ("reviews", "users manage", "all")),  # names are compared lower-cased
    # no FOR clause is ALL, no TO clause is PUBLIC
    ("create policy p on tracked_recruitments using (true);",
     ("tracked_recruitments", "p", "all")),
    ("create policy p on public.personal_notes as permissive for update to anon, authenticated "
     "using (true);", ("personal_notes", "p", "update")),
    ("do $$ begin create policy p on public.reminders for delete to public using (true); end $$;",
     ("reminders", "p", "delete")),
    # DB-TIDY-1: the three tables 361 closed
    ("create policy study_nudge_dismissals_owner_insert on public.study_nudge_dismissals "
     "for insert to authenticated with check (auth.uid() = user_id);",
     ("study_nudge_dismissals", "study_nudge_dismissals_owner_insert", "insert")),
    ("create policy p on public.user_study_plan_preferences for update to authenticated "
     "using (auth.uid() = user_id);", ("user_study_plan_preferences", "p", "update")),
    ("create policy p on public.user_topic_error_patterns for all using (true);",
     ("user_topic_error_patterns", "p", "all")),
])
def test_client_write_policy_on_learner_table_is_flagged(sql, expected):
    assert client_write_policies(sql) == [expected]


@pytest.mark.parametrize("sql", [
    # reads
    "create policy p on public.ai_messages for select to authenticated using (auth.uid() = user_id);",
    # the service role is not a client
    "create policy p on public.ai_messages for all to service_role using (true) with check (true);",
    # not a learner table
    "create policy p on public.courses for insert to authenticated with check (true);",
    # the allowlisted profile update
    "create policy profiles_update_own on public.profiles for update using (id = auth.uid());",
    # a write command named only inside the predicate
    "create policy p on public.ai_messages for select to authenticated "
    "using (exists (select 1 from x for update));",
])
def test_allowed_policies_pass(sql):
    assert client_write_policies(sql) == []


def test_allowlist_is_by_table_and_name():
    sql = "create policy profiles_update_own on public.ai_messages for update using (true);"
    assert client_write_policies(sql) == [("ai_messages", "profiles_update_own", "update")]


@pytest.mark.parametrize("sql", [
    "grant insert on public.foo to anon;",
    "GRANT ALL ON public.foo TO anon, authenticated;",
    "grant select, update (title) on table public.foo to authenticated, anon;",
    "grant all privileges on all tables in schema public to anon;",
    "alter default privileges in schema public grant all on tables to anon;",
    "grant delete on public.foo to public;",
])
def test_anon_write_grant_is_flagged(sql):
    assert len(anon_write_grants(sql)) == 1


@pytest.mark.parametrize("sql", [
    "grant select on public.foo to anon;",
    "grant select, insert, update, delete on public.foo to authenticated, service_role;",
    "grant all on public.foo to service_role;",
    "grant execute on function public.f(uuid) to anon;",
    "grant all on function public.f(uuid) to anon;",
    "grant usage, select on all sequences in schema public to anon;",
    "grant usage on schema public to anon;",
    "revoke insert, update, delete on all tables in schema public from anon;",
    "grant select (update_note) on public.foo to anon;",
])
def test_harmless_grants_pass(sql):
    assert anon_write_grants(sql) == []


def test_violations_name_the_migration():
    sql = """
    create table public.learner_thing (id uuid);
    create policy p on public.ai_messages for insert to authenticated with check (true);
    grant insert on public.learner_thing to anon;
    """
    out = violations("999_bad.sql", sql)
    assert len(out) == 3 and all(line.startswith("999_bad.sql: ") for line in out)


def test_migration_359_itself_passes_the_rules():
    sql = (_MIG_DIR / "359_rls_fix_1_backend_only_writes.sql").read_text(encoding="utf-8")
    assert violations("359", sql) == []
