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
