"""Migration 311 — SEC-FIX-1: remove direct client writes and leaky reads.

Same convention as the other `test_*_migration.py` files: CI has no live-DB
migration harness, so these assert against the migration SQL TEXT. The
operator proves the deployed result with `workbench/sql/SEC-FIX-1_verify.sql`.

What is pinned:
  * every DROP / CREATE / REVOKE the contract names is present, each inside a
    `to_regclass` guard for its own table or view (the migration must no-op on
    a database that lacks a legacy-only object);
  * the self-check DO block is present and checks every condition;
  * the migration is policy-and-grant only — nothing that redefines a view,
    removes a table, switches RLS off, or touches rows;
  * the deferred `is_admin` EXECUTE change (SEC-FIX-2) is not in this file.

SEC-FIX-1b (bottom of this file): migration 313 re-created an anon-readable
read policy on mock_question_bank after 311 dropped one, and migration 135's
role-less mock_question_options_read was never dropped in this directory
(production does not have it; fresh databases do). Migration 316 drops both.
A static scan keeps any migration above 311 from re-opening mock_question_bank
or any of the 11 tables to a client role, and any migration at all from
opening mock_question_options. Migrations 313 and 135 have no companion test
or doc of their own; this is their pointer to 316, which supersedes those two
CREATE POLICY statements.
"""
from __future__ import annotations

import pathlib
import re

import pytest

_ROOT = pathlib.Path(__file__).resolve().parents[3]
MIGRATION_PATH = (
    _ROOT / "app" / "supabase" / "migrations" / "311_sec_fix_1_client_lockdown.sql"
)
MIGRATION = MIGRATION_PATH.read_text(encoding="utf-8")

#: Executable statements only, lower-cased, whitespace collapsed.
BODY = re.sub(
    r"\s+",
    " ",
    "\n".join(
        line.split("--", 1)[0] for line in MIGRATION.lower().splitlines()
    ),
).strip()

#: S1 — table -> client write policies dropped.
WRITE_POLICIES = {
    "study_group_members": ["sgm_self_join"],
    "accountability_group_members": ["agm_self_join"],
    "accountability_partner_requests": ["apr_requester_write", "apr_recipient_update"],
    "study_groups": ["sg_creator_write", "sg_creator_update"],
    "user_trap_drill_attempts": ["user_trap_drill_attempts_insert_own"],
    "mock_score_verification": ["msv_owner_insert"],
    "descriptive_attempts": [
        "descriptive_attempts_owner_insert",
        "descriptive_attempts_owner_update",
        "descriptive_attempts_owner_delete",
    ],
    "descriptive_attempt_pages": [
        "descriptive_attempt_pages_owner_insert",
        "descriptive_attempt_pages_owner_delete",
    ],
    "community_resource_votes": ["crv_owner_manage"],
    "community_resource_reports": ["crr_reporter_insert"],
    "mentor_session_feedback": ["msf_mentor_insert"],
}

#: S3 — security-definer views losing anon/authenticated access.
VIEWS = [
    "v_notification_feed",
    "kpi_latest_v",
    "v_admin_queue_review",
    "admin_courses_needing_delivery_review",
]

S1_DROPS = [(t, p) for t, names in WRITE_POLICIES.items() for p in names]
S2_S4_DROPS = [
    ("community_resource_votes", "crv_public_read"),
    ("mock_question_bank", "mock_question_bank_read_verified"),
]


def _guarded_block(relation: str, statement: str) -> bool:
    """True when `statement` sits in a DO block that checks `relation` exists.

    The guard is either an `IF to_regclass(...) IS NOT NULL THEN` opened before
    the statement, or an early `IS NULL THEN ... RETURN` at the top of the block.
    """
    at = BODY.find(statement)
    if at < 0:
        return False
    block_start = BODY.rfind("do $$", 0, at)
    preceding = BODY[block_start:at]
    regclass = f"to_regclass('public.{relation}')"
    opened = preceding.rfind(f"if {regclass} is not null then")
    if opened >= 0 and "end if;" not in preceding[opened:]:
        return True
    early = re.search(
        re.escape(f"if {regclass} is null then") + r".*?return; end if;", preceding
    )
    return early is not None


def test_file_is_the_next_migration_number():
    numbers = sorted(
        int(p.name.split("_", 1)[0])
        for p in MIGRATION_PATH.parent.glob("*.sql")
        if p.name.split("_", 1)[0].isdigit()
    )
    assert 311 in numbers
    assert numbers.count(311) == 1
    assert 310 in numbers


def test_covers_exactly_eleven_tables_and_sixteen_write_policies():
    assert len(WRITE_POLICIES) == 11
    assert len(S1_DROPS) == 16


@pytest.mark.parametrize(("table", "policy"), S1_DROPS + S2_S4_DROPS)
def test_drops_policy_under_existence_guard(table, policy):
    statement = f"drop policy if exists {policy} on public.{table};"
    assert BODY.count(statement) == 1, statement
    assert _guarded_block(table, statement), f"{statement} is not guarded"


def test_no_other_policy_is_dropped():
    dropped = set(re.findall(r"drop policy if exists (\w+) on public\.(\w+);", BODY))
    expected = {(p, t) for t, p in S1_DROPS + S2_S4_DROPS}
    assert dropped == expected
    assert len(re.findall(r"drop policy", BODY)) == len(expected)


def test_creates_owner_only_vote_read():
    statement = (
        "create policy crv_owner_select on public.community_resource_votes "
        "for select to authenticated using (auth.uid() = user_id);"
    )
    assert BODY.count(statement) == 1
    assert _guarded_block("community_resource_votes", statement)
    # Created only when absent, so a re-run does not fail on a duplicate.
    preceding = BODY[: BODY.find(statement)]
    guard = preceding.rfind("if not exists ( select 1 from pg_policies")
    assert guard >= 0
    assert "policyname = 'crv_owner_select'" in preceding[guard:]
    # It is the only policy this migration creates.
    assert len(re.findall(r"create policy", BODY)) == 1


@pytest.mark.parametrize("view", VIEWS)
def test_revokes_view_access_under_existence_guard(view):
    statement = f"revoke all on public.{view} from anon, authenticated;"
    assert BODY.count(statement) == 1, statement
    assert _guarded_block(view, statement), f"{statement} is not guarded"


def test_no_other_revoke_and_no_grant():
    assert len(re.findall(r"\brevoke\b", BODY)) == len(VIEWS)
    assert re.search(r"\bgrant\b", BODY) is None
    assert "service_role;" not in BODY  # nothing is taken from service_role


def test_admin_policy_on_question_bank_is_untouched():
    assert "mock_question_bank_admin_all" not in BODY


def test_is_admin_change_is_deferred():
    """SEC-FIX-2 owns the is_admin(uuid) EXECUTE revoke; it must not land here."""
    assert "is_admin" not in BODY
    assert "has_function_privilege" not in BODY
    assert re.search(r"\bfunction\b", BODY) is None


def test_runs_in_one_transaction():
    assert BODY.startswith("begin;")
    assert BODY.rstrip().endswith("commit;")
    assert BODY.count("begin;") == 1 and BODY.count("commit;") == 1


def _self_check() -> str:
    blocks = re.findall(r"do \$\$.*?end \$\$;", BODY)
    assert blocks, "no DO blocks found"
    last = blocks[-1]
    # It is the final statement before COMMIT.
    assert BODY.rstrip().endswith(last + " commit;")
    return last


def test_self_check_block_is_last_and_raises():
    block = _self_check()
    assert block.count("raise exception") == 4
    assert "drop policy" not in block and "revoke" not in block


def test_self_check_covers_client_write_policies():
    block = _self_check()
    for table in WRITE_POLICIES:
        assert f"'{table}'" in block, table
    assert "p.cmd in ('insert', 'update', 'delete', 'all')" in block
    assert "p.roles <> '{service_role}'::name[]" in block
    assert "p.tablename = any (v_tables)" in block


def test_self_check_covers_leaky_read_policies():
    block = _self_check()
    assert (
        "p.tablename = 'community_resource_votes' and p.policyname = 'crv_public_read'"
        in block
    )
    assert (
        "p.tablename = 'mock_question_bank' "
        "and p.policyname = 'mock_question_bank_read_verified'" in block
    )


def test_self_check_requires_owner_vote_read_when_table_exists():
    block = _self_check()
    assert (
        "if to_regclass('public.community_resource_votes') is not null and not exists ("
        in block
    )
    assert "policyname = 'crv_owner_select'" in block


def test_self_check_covers_view_privileges():
    block = _self_check()
    for view in VIEWS:
        assert f"'{view}'" in block, view
    assert "(values ('anon'), ('authenticated'))" in block
    assert "(values ('select'), ('insert'), ('update'), ('delete'))" in block
    assert "has_table_privilege(r.rolname, c.oid, pr.priv)" in block
    assert "c.relname = any (v_views)" in block


@pytest.mark.parametrize(
    "forbidden",
    [
        "create or replace view",
        "alter view",
        "drop view",
        "drop table",
        "disable row level security",
        "truncate",
        "delete from",
        "update public.",
        "security_invoker =",
        "create view",
        "alter table",
    ],
)
def test_contains_no_destructive_or_out_of_scope_statement(forbidden):
    # Checked against the whole file, comments included, so the operator's grep
    # of the migration returns nothing either.
    whole = re.sub(r"\s+", " ", MIGRATION.lower())
    if forbidden == "security_invoker =":
        # The header explains the setting; only an actual assignment is banned.
        assert forbidden not in BODY
    else:
        assert forbidden not in whole


# ── SEC-FIX-1b — migration 316 and the no-client-policy scan ─────────────────

MIGRATIONS_DIR = MIGRATION_PATH.parent
MIGRATION_313 = "313_enforce_mock_question_bank_rls_gate.sql"
MIGRATION_135 = "135_mock_engine_core.sql"
MIGRATION_316 = "316_sec_fix_1b_mock_question_read_policies.sql"

#: Tables no migration above 311 may open to a client role.
LOCKED_TABLES = frozenset(WRITE_POLICIES) | {"mock_question_bank"}
#: Tables scanned across EVERY migration: nothing at or below 311 closes these,
#: so an old CREATE POLICY is still live on a database built from this directory.
LOCKED_FROM_START = frozenset({"mock_question_options"})
CLIENT_ROLES = frozenset({"public", "anon", "authenticated"})

DROP_BANK_READ = (
    "drop policy if exists mock_question_bank_read_reviewed "
    "on public.mock_question_bank;"
)
DROP_OPTIONS_READ = (
    "drop policy if exists mock_question_options_read "
    "on public.mock_question_options;"
)

#: (offending migration, policy) -> (migration that supersedes it, the drop that
#: one must contain). Matched on the exact file name AND the exact policy name,
#: and honoured only while the superseding file sits in the same directory and
#: still drops the policy. Any other policy in an exempt file is still scanned.
SUPERSEDED = {
    (MIGRATION_313, "mock_question_bank_read_reviewed"): (MIGRATION_316, DROP_BANK_READ),
    (MIGRATION_135, "mock_question_options_read"): (MIGRATION_316, DROP_OPTIONS_READ),
}

_CREATE_POLICY = re.compile(
    r'create\s+policy\s+"?(?P<policy>\w+)"?\s+on\s+(?:"?public"?\.)?"?(?P<table>\w+)"?'
    r"(?P<rest>[^;]*);"
)
_TO_CLAUSE = re.compile(r"\bto\s+(?P<roles>[\w\",\s]+)$")


def _executable(sql: str) -> str:
    """Lower-cased statements with `--` comments removed, whitespace collapsed."""
    lines = (line.split("--", 1)[0] for line in sql.lower().splitlines())
    return re.sub(r"\s+", " ", "\n".join(lines)).strip()


def _is_superseded(migrations_dir: pathlib.Path, file_name: str, policy: str) -> bool:
    entry = SUPERSEDED.get((file_name, policy))
    if entry is None:
        return False
    successor = migrations_dir / entry[0]
    return successor.is_file() and entry[1] in _executable(
        successor.read_text(encoding="utf-8")
    )


def _client_policy_violations(migrations_dir: pathlib.Path) -> list[str]:
    """Every CREATE POLICY that opens a locked table to a client role.

    LOCKED_TABLES are scanned in migrations above 311, LOCKED_FROM_START tables
    in every migration. A policy offends when it has no TO clause (which means
    role PUBLIC, anon included) or when its TO clause names public, anon or
    authenticated. The command does not matter: SELECT, INSERT, UPDATE, DELETE
    and ALL all count.
    """
    found = []
    for path in sorted(migrations_dir.glob("*.sql")):
        prefix = path.name.split("_", 1)[0]
        if not prefix.isdigit():
            continue
        tables = LOCKED_FROM_START | (LOCKED_TABLES if int(prefix) > 311 else frozenset())
        body = _executable(path.read_text(encoding="utf-8"))
        for match in _CREATE_POLICY.finditer(body):
            if match["table"] not in tables:
                continue
            if _is_superseded(migrations_dir, path.name, match["policy"]):
                continue
            # Role names can only appear before USING / WITH CHECK.
            head = re.split(r"\busing\b|\bwith\s+check\b", match["rest"], maxsplit=1)[0]
            to_clause = _TO_CLAUSE.search(head.strip())
            label = f"{path.name}: {match['policy']} on {match['table']}"
            if to_clause is None:
                found.append(f"{label} has no TO clause (role PUBLIC)")
                continue
            roles = {r.strip(' "') for r in to_clause["roles"].split(",")}
            named = sorted(roles & CLIENT_ROLES)
            if named:
                found.append(f"{label} names client role(s) {', '.join(named)}")
    return found


def test_no_migration_opens_a_locked_table_to_clients():
    assert len(LOCKED_TABLES) == 12
    assert LOCKED_FROM_START == {"mock_question_options"}
    assert _client_policy_violations(MIGRATIONS_DIR) == []


def _scratch(tmp_path, *names, extra=None):
    for name in names:
        (tmp_path / name).write_text(
            (MIGRATIONS_DIR / name).read_text(encoding="utf-8"), encoding="utf-8"
        )
    for name, sql in (extra or {}).items():
        (tmp_path / name).write_text(sql, encoding="utf-8")
    return tmp_path


def test_scan_fails_on_313_when_316_is_absent(tmp_path):
    violations = _client_policy_violations(_scratch(tmp_path, MIGRATION_313))
    assert violations == [
        f"{MIGRATION_313}: mock_question_bank_read_reviewed on mock_question_bank "
        "has no TO clause (role PUBLIC)"
    ]


def test_scan_passes_on_313_when_316_is_present(tmp_path):
    scratch = _scratch(tmp_path, MIGRATION_313, MIGRATION_316)
    assert _client_policy_violations(scratch) == []


def test_313_exemption_is_by_file_name_only(tmp_path):
    """The same SQL under any other name is a violation even with 316 present."""
    sql_313 = (MIGRATIONS_DIR / MIGRATION_313).read_text(encoding="utf-8")
    scratch = _scratch(tmp_path, MIGRATION_316, extra={"317_copy_of_313.sql": sql_313})
    assert len(_client_policy_violations(scratch)) == 1


def test_scan_fails_on_135_when_316_is_absent(tmp_path):
    violations = _client_policy_violations(_scratch(tmp_path, MIGRATION_135))
    assert violations == [
        f"{MIGRATION_135}: mock_question_options_read on mock_question_options "
        "has no TO clause (role PUBLIC)"
    ]


def test_scan_passes_on_135_when_316_is_present(tmp_path):
    scratch = _scratch(tmp_path, MIGRATION_135, MIGRATION_316)
    assert _client_policy_violations(scratch) == []


def test_scan_fails_on_135_when_316_no_longer_drops_the_options_policy(tmp_path):
    sql_316 = (MIGRATIONS_DIR / MIGRATION_316).read_text(encoding="utf-8")
    gutted = sql_316.replace("DROP POLICY IF EXISTS mock_question_options_read", "-- ")
    assert gutted != sql_316
    scratch = _scratch(tmp_path, MIGRATION_135, extra={MIGRATION_316: gutted})
    assert len(_client_policy_violations(scratch)) == 1


def test_135_exemption_is_one_policy_in_one_file(tmp_path):
    """Another options policy in 135, or the same policy elsewhere, still fails."""
    sql_135 = (MIGRATIONS_DIR / MIGRATION_135).read_text(encoding="utf-8")
    other = (
        "\ncreate policy mock_question_options_read_2 "
        "on public.mock_question_options for select using (true);\n"
    )
    scratch = _scratch(tmp_path, MIGRATION_316, extra={MIGRATION_135: sql_135 + other})
    assert _client_policy_violations(scratch) == [
        f"{MIGRATION_135}: mock_question_options_read_2 on mock_question_options "
        "has no TO clause (role PUBLIC)"
    ]
    same_policy_elsewhere = (
        'create policy "mock_question_options_read" '
        "on public.mock_question_options for select using (true);"
    )
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    scratch = _scratch(
        elsewhere, MIGRATION_316, extra={"140_probe.sql": same_policy_elsewhere}
    )
    assert len(_client_policy_violations(scratch)) == 1


@pytest.mark.parametrize(
    ("statement", "offends"),
    [
        ("create policy p on public.mock_question_bank for select using (true);", True),
        ("create policy p on mock_question_bank for select to anon using (true);", True),
        (
            'create policy "p" on public.study_groups for insert '
            "to authenticated with check (auth.uid() = created_by);",
            True,
        ),
        ("create policy p on public.study_groups for all to public using (true);", True),
        (
            "create policy p on public.descriptive_attempts as permissive for delete "
            "to service_role, authenticated using (true);",
            True,
        ),
        ("create policy p on public.mentor_session_feedback using (true);", True),
        ("create policy p on public.mock_question_options for select using (true);", True),
        (
            "create policy p on public.mock_question_options for select "
            "to authenticated using (true);",
            True,
        ),
        (
            "create policy p on public.mock_question_bank for all "
            "to service_role using (true) with check (true);",
            False,
        ),
        (
            "create policy p on public.mock_question_options for all "
            "to service_role using (true) with check (true);",
            False,
        ),
        # Not a locked table: out of this scan's scope.
        ("create policy p on public.mock_templates for select using (true);", False),
    ],
)
def test_scan_classifies_policy_statements(tmp_path, statement, offends):
    scratch = _scratch(tmp_path, extra={"399_probe.sql": statement.upper()})
    assert bool(_client_policy_violations(scratch)) is offends


def test_scan_floor_is_311_except_for_tables_locked_from_the_start(tmp_path):
    bank = "create policy p on public.mock_question_bank for select using (true);"
    options = "create policy p on public.mock_question_options for select using (true);"
    scratch = _scratch(tmp_path, extra={"311_probe.sql": bank, "161_probe.sql": bank})
    assert _client_policy_violations(scratch) == []
    (tmp_path / "200_probe.sql").write_text(options, encoding="utf-8")
    assert len(_client_policy_violations(tmp_path)) == 1


BODY_316 = _executable((MIGRATIONS_DIR / MIGRATION_316).read_text(encoding="utf-8"))


def test_316_is_unique_and_leaves_313_314_315_alone():
    names = [p.name for p in MIGRATIONS_DIR.glob("316_*.sql")]
    assert names == [MIGRATION_316]
    assert len(list(MIGRATIONS_DIR.glob("313_*.sql"))) == 1


@pytest.mark.parametrize(
    ("table", "drop"),
    [
        ("mock_question_bank", DROP_BANK_READ),
        ("mock_question_options", DROP_OPTIONS_READ),
    ],
)
def test_316_drops_each_policy_under_its_own_existence_guard(table, drop):
    assert BODY_316.count(drop) == 1
    at = BODY_316.find(drop)
    preceding = BODY_316[BODY_316.rfind("do $$", 0, at) : at]
    assert f"if to_regclass('public.{table}') is not null then" in preceding
    assert "end if;" not in preceding


def test_316_runs_in_one_transaction_and_drops_exactly_two_policies():
    assert BODY_316.startswith("begin;") and BODY_316.endswith("commit;")
    assert BODY_316.count("begin;") == 1 and BODY_316.count("commit;") == 1
    assert len(re.findall(r"drop policy", BODY_316)) == 2


def test_316_self_check_is_last_and_matches_any_client_readable_policy():
    blocks = re.findall(r"do \$\$.*?end \$\$;", BODY_316)
    assert len(blocks) == 3
    check = blocks[-1]
    assert BODY_316.endswith(check + " commit;")
    assert check.count("raise exception") == 1
    assert "drop policy" not in check
    # The bank's admin policy is the only exemption; the options table has none.
    assert (
        "( (p.tablename = 'mock_question_bank' "
        "and p.policyname <> 'mock_question_bank_admin_all') "
        "or p.tablename = 'mock_question_options')" in check
    )
    assert check.count("policyname <>") == 1
    assert "p.cmd in ('select', 'all')" in check
    assert "p.roles && array['public', 'anon', 'authenticated']::name[]" in check
    # Offenders are listed in the message.
    assert "string_agg(" in check and "raise exception" in check.split("string_agg(")[1]


@pytest.mark.parametrize(
    "forbidden",
    [
        "create policy",
        "alter table",
        "disable row level security",
        "drop table",
        "grant",
        "revoke",
        "delete from",
        "update public.",
        "truncate",
    ],
)
def test_316_is_two_policy_drops_and_nothing_else(forbidden):
    assert forbidden not in BODY_316


def test_verify_sql_query_3_checks_both_tables_by_effect_not_by_name():
    verify = _executable(
        (_ROOT / "workbench" / "sql" / "SEC-FIX-1_verify.sql").read_text(encoding="utf-8")
    )
    # Query 3 is the SELECT between the query-2 and query-4 check names.
    query_3 = verify.split("'crv_owner_select_present'")[0].split(
        "'crv_public_read_absent'"
    )[1].split("select", 1)[1]
    assert "'mock_question_tables_no_client_read_policy' as check_name" in query_3
    assert "count(*) = 0 as pass" in query_3 and " as detail" in query_3
    assert query_3.count(" as check_name") == 1  # still one row from one SELECT
    assert " union " not in query_3
    assert (
        "( (tablename = 'mock_question_bank' "
        "and policyname <> 'mock_question_bank_admin_all') "
        "or tablename = 'mock_question_options')" in query_3
    )
    assert "cmd in ('select', 'all')" in query_3
    assert "roles && array['public', 'anon', 'authenticated']::name[]" in query_3
    assert "policyname = '" not in query_3
