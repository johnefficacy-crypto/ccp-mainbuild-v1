"""MOCK-FIX-3 — static contract of migration 342 (no database needed).

342 adds exam_phases.section_timing (default composite, CHECK composite /
sectional) and mock_attempts.current_block_index / block_state, idempotently,
in one transaction, with no RLS, grant, function or data change. Live proof:
``app/supabase/validation/validate_mock_fix_3.sql``.
"""
from __future__ import annotations

import re
from pathlib import Path

_MIGRATIONS = Path(__file__).resolve().parents[2] / "supabase" / "migrations"
(_PATH,) = _MIGRATIONS.glob("342_*.sql")
SQL = _PATH.read_text(encoding="utf-8")
_CODE = "\n".join(line.split("--", 1)[0] for line in SQL.splitlines()).lower()


def test_file_name_is_max_plus_one_and_unique():
    # This used to also assert numbers[-1] == 342 — a claim about the PR that
    # shipped 342, guaranteed to fail for whoever added 343 (same reason it was
    # dropped from 306/307's tests). CI's migration-numbers workflow enforces
    # MAX(main)+1 at PR time; what stays true here is that 342 is unique.
    assert _PATH.name == "342_mock_fix_3_timing_blocks.sql"
    numbers = sorted(int(p.name.split("_", 1)[0]) for p in _MIGRATIONS.glob("[0-9]*_*.sql"))
    assert numbers.count(342) == 1
    assert len(numbers) == len(set(numbers)), "two migrations share a number"


def test_single_transaction_and_schema_reload():
    assert _CODE.strip().startswith("begin;") and _CODE.strip().endswith("commit;")
    assert "notify pgrst, 'reload schema';" in _CODE


def test_section_timing_defaults_to_composite_with_a_guarded_check():
    assert re.search(r"add column if not exists section_timing text not null default 'composite'", _CODE)
    assert "check (section_timing in ('composite', 'sectional'))" in _CODE
    assert "conname = 'exam_phases_section_timing_check'" in _CODE   # re-runnable


def test_block_runtime_columns():
    assert "add column if not exists current_block_index integer not null default 0" in _CODE
    assert "add column if not exists block_state jsonb;" in _CODE


def test_no_rls_grant_function_or_data_change():
    for forbidden in ("policy", "grant ", "revoke ", "disable row level security", "create or replace function",
                      "create table", "drop ", "insert ", "update ", "delete ", "'sectional' where"):
        assert forbidden not in _CODE, forbidden
