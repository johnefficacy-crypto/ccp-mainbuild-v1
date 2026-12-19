"""NOTES-2 — static pins on migration 341 (run everywhere, no database).

The behaviour is proven against real Postgres in
test_notes_2_migration_integration.py (CI provides EWP_PG_DSN). These pins keep
the security posture visible in a plain test run: both RPCs are SECURITY
DEFINER with a pinned search_path, and EXECUTE on every function the migration
adds is revoked from public / anon / authenticated and granted to service_role
only — so a non-admin client can never call the link review RPC directly.
"""
from __future__ import annotations

import re
from pathlib import Path

_MIG = Path(__file__).resolve().parents[2].parent / "supabase" / "migrations"
_FILE = _MIG / "341_notes_2_card_link_section_key.sql"
SQL = _FILE.read_text(encoding="utf-8")
_LOW = SQL.lower()

_RPCS = {
    "cms_review_content_card_link": "public.cms_review_content_card_link(uuid, text, text, uuid, text)",
    "cms_rekey_topic_note": "public.cms_rekey_topic_note(uuid, text, uuid, uuid, jsonb, jsonb)",
}
_ALL_FUNCS = list(_RPCS.values()) + ["public.content_card_has_section_key(uuid, text)"]


def _function_header(name: str) -> str:
    m = re.search(rf"create or replace function public\.{name}\((.*?)\bas \$\$", _LOW, re.S)
    assert m, f"{name} not defined"
    return m.group(0)


def test_wrapped_in_a_transaction():
    body = [l for l in SQL.splitlines() if l.strip() and not l.strip().startswith("--")]
    assert body[0].strip().lower() == "begin;" and body[-1].strip().lower() == "commit;"


def test_review_and_rekey_rpcs_are_security_definer_with_pinned_search_path():
    for name in _RPCS:
        head = _function_header(name)
        assert "security definer" in head, name
        assert "set search_path = public" in head, name


def test_triggers_and_predicate_are_security_invoker():
    for name in ("content_card_links_section_key_guard", "content_cards_section_key_integrity",
                 "content_card_has_section_key"):
        head = _function_header(name)
        assert "security invoker" in head and "set search_path = public" in head, name


def test_execute_granted_to_service_role_only():
    """Grant pin: the DO block revokes from public, anon and authenticated and
    grants only service_role, for exactly the functions this migration adds."""
    block = re.search(r"foreach fn in array array\[(.*?)\]", _LOW, re.S).group(1)
    listed = re.findall(r"'([^']+)'", block)
    assert sorted(listed) == sorted(f.lower() for f in _ALL_FUNCS)
    for role in ("public", "anon", "authenticated"):
        assert f"revoke execute on function %s from {role}" in _LOW
    grants = re.findall(r"grant\s+execute on function %s to (\w+)", _LOW)
    assert grants == ["service_role"]
    # No table-level grant or RLS change rides along.
    code = "\n".join(l for l in _LOW.splitlines() if not l.strip().startswith("--"))
    assert not re.search(r"\bgrant\s+(select|insert|update|delete|all)\b", code)
    assert "row level security" not in code and "create policy" not in code


def test_review_rpc_transition_matrix_and_checks():
    head_to_end = _LOW.split("create or replace function public.cms_review_content_card_link")[1]
    rpc = head_to_end.split("\n$$;")[0]
    assert "(v_row.reviewer_status = 'pending'  and p_new_status in ('verified', 'rejected'))" in rpc
    assert "(v_row.reviewer_status = 'verified' and p_new_status = 'rejected')" in rpc
    assert "p_new_status not in ('verified', 'rejected')" in rpc
    assert "concurrent_modification" in rpc and "for update" in rpc
    assert "p_new_status = 'rejected' and v_reason is null" in rpc
    assert "content_card_has_section_key(v_row.card_id, v_row.section_key)" in rpc
    assert "reviewed_by = p_actor" in rpc and "reviewed_at = now()" in rpc
    assert "insert into public.admin_audit_logs" in rpc
    assert "'content_card_link_status_transition', 'content_card_link'" in rpc


def test_format_check_and_triggers_declared():
    assert "content_card_links_section_key_format_chk" in _LOW
    assert "section_key ~ '^[a-z][a-z0-9-]{1,63}$'" in SQL
    assert re.search(r"before insert or update of section_key, card_id on public\.content_card_links", _LOW)
    assert re.search(r"before update of body on public\.content_cards\s+for each row when \(new\.content_type = 'topic_note'\)", _LOW)


def test_no_link_is_verified_by_the_migration():
    outside_rpcs = re.sub(r"create or replace function.*?\n\$\$;", "", _LOW, flags=re.S)
    assert "'verified'" not in outside_rpcs
    assert "update public.content_card_links" not in outside_rpcs
