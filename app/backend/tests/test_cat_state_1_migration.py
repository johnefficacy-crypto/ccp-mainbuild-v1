"""Static contract for migration 354 (CAT-STATE-1), against the SQL text.

The behavioural proof runs against a real Postgres in
tests/exam_intelligence/test_cat_state_1_migration_integration.py.
"""
from __future__ import annotations

import re
from pathlib import Path

_DIR = Path(__file__).resolve().parents[2] / "supabase" / "migrations"
M354 = (_DIR / "354_cat_state_1_state_categories.sql").read_text(encoding="utf-8")
# The SQL without its comments, for the "does not contain" checks.
CODE = re.sub(r"--[^\n]*", "", M354)

EXPECTED = [
    (51, "br_ebc", "EBC (Bihar)", "Bihar"),
    (52, "rj_mbc", "MBC (Rajasthan)", "Rajasthan"),
    (53, "tn_bcm", "BC Muslim (Tamil Nadu)", "Tamil Nadu"),
    (54, "tn_mbc_dc", "MBC/DC (Tamil Nadu)", "Tamil Nadu"),
    (55, "hr_bca", "BC-A (Haryana)", "Haryana"),
    (56, "hr_bcb", "BC-B (Haryana)", "Haryana"),
    (57, "wb_obc_a", "OBC-A (West Bengal)", "West Bengal"),
    (58, "wb_obc_b", "OBC-B (West Bengal)", "West Bengal"),
    (59, "ka_c1", "Category-1 (Karnataka)", "Karnataka"),
    (61, "ka_2a", "Category 2A (Karnataka)", "Karnataka"),
    (62, "ka_2b", "Category 2B (Karnataka)", "Karnataka"),
    (63, "ka_3a", "Category 3A (Karnataka)", "Karnataka"),
    (64, "ka_3b", "Category 3B (Karnataka)", "Karnataka"),
]
ORIGINAL_11 = ("general", "ews", "obc", "sc", "st", "pwbd_1", "pwbd_2", "pwbd_3", "pwbd_4", "pwbd_5", "esm")

_ROW = re.compile(
    r"\('(?P<code>[a-z0-9_]+)',\s*'(?P<label>[^']+)',\s*'(?P<axis>\w+)',\s*(?P<sort>\d+),\s*(?P<active>true|false),"
    r"\s*'\{\"state\":\s*\"(?P<state>[^\"]+)\",\s*\"central_equivalent\":\s*\"(?P<eq>\w+)\","
    r"\s*\"added_by\":\s*\"(?P<by>[^\"]+)\"\}'::jsonb\)"
)


def _rows():
    return [m.groupdict() for m in _ROW.finditer(M354)]


def test_exactly_the_13_locked_codes():
    rows = _rows()
    assert [(int(r["sort"]), r["code"], r["label"], r["state"]) for r in rows] == EXPECTED
    assert {r["axis"] for r in rows} == {"vertical"}
    assert {r["active"] for r in rows} == {"true"}
    assert {r["eq"] for r in rows} == {"obc"}
    assert {r["by"] for r in rows} == {"CAT-STATE-1"}


def test_insert_is_additive_only():
    low = CODE.lower()
    assert low.count("insert into public.reservation_categories") == 1
    assert "on conflict (code) do nothing" in low
    assert "update public.reservation_categories" not in low
    assert "delete from public.reservation_categories" not in low
    assert "reservation_category_aliases" not in low
    for code in ORIGINAL_11:
        assert f"'{code}'" not in CODE, code


def test_state_scope_trigger():
    low = M354.lower()
    assert "create or replace function public._ecm_check_state_category_scope() returns trigger" in low
    assert "drop trigger if exists trg_ecm_check_state_category_scope on public.exam_competition_metrics" in low
    assert "before insert or update of cutoff_by_category, vacancy_by_category, exam_id" in low
    assert "for each row execute function public._ecm_check_state_category_scope()" in low
    assert "category % is scoped to %; exam % is conducted by an organization in %" in M354
    assert "coalesce(v_org_state, 'no state')" in M354
    assert "errcode = 'P0422'" in M354
    # Same settings as _ecm_validate_jsonb (216): invoker, no pinned search_path.
    code = CODE.lower()
    assert "security definer" not in code
    assert "set search_path" not in code
    # _ecm_validate_jsonb is not touched.
    assert "_ecm_validate_jsonb" not in code
