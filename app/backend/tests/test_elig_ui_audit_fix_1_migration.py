"""Schema-contract tests for migration 323 (ELIG-UI-AUDIT-FIX-1), against the SQL
text. The behavioural proof is app/supabase/tests/regression_323_elig_ui_audit_fix_1.sql."""
from __future__ import annotations

import re
from pathlib import Path

from app.eligibility.experience import CATEGORY_CODE_PATTERN, PWBD_CODES

_DIR = Path(__file__).resolve().parents[2] / "supabase" / "migrations"
SQL = (_DIR / "323_elig_ui_audit_fix_1_reservation_columns.sql").read_text()
LOW = re.sub(r"--[^\n]*", "", SQL).lower()
M322 = (_DIR / "322_elig_schema_2_rule_types.sql").read_text()


def test_only_migration_323_and_transactional():
    assert sorted(p.name for p in _DIR.glob("323_*.sql")) == ["323_elig_ui_audit_fix_1_reservation_columns.sql"]
    assert LOW.strip().startswith("begin;") and LOW.strip().endswith("commit;")


def test_columns_and_checks_match_the_schema2_vocabularies():
    assert "add column if not exists state_category text" in LOW
    assert "add column if not exists pwbd_disability_type text" in LOW
    assert f"state_category ~ '{CATEGORY_CODE_PATTERN}'" in LOW
    assert "state_category not in ('ncl', 'creamy_layer')" in LOW
    assert "pwbd_disability_type = any(public._elig_pwbd_codes())" in LOW
    sql_codes = re.search(r"_elig_pwbd_codes\(\) returns text\[\].*?array\[(.*?)\]", M322, re.S).group(1)
    assert re.findall(r"'([^']+)'", sql_codes) == list(PWBD_CODES)


def test_backfill_moves_only_codes_and_restores_the_originals():
    assert "set state_category = sub_category,\n       sub_category   = null" in LOW
    assert "sub_category not in ('ncl', 'creamy_layer')" in LOW
    assert "set pwbd_disability_type = r.pwd_type" in LOW
    assert "r.pwd_type = any(public._elig_pwbd_codes())" in LOW
    assert "raise exception 'migration 323" in LOW


def test_no_client_policy_or_grant_sec_fix_1():
    assert "create policy" not in LOW and "alter policy" not in LOW
    assert not re.search(r"\bgrant\b", LOW)
