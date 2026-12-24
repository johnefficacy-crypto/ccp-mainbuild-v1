"""PACK-SEL-1 — static contract of migration 364 (no database needed).

364 widens the selection_kind check to three kinds, restates the elective-group
pair check and re-creates commit_pattern_pack: 333's function with the
selection fields written for a plan section that names ``selection_kind``. No
column and no table is added (the columns are migration 287's).
"""
from __future__ import annotations

import difflib
from pathlib import Path

_MIGRATIONS = Path(__file__).resolve().parents[2] / "supabase" / "migrations"
(_PATH,) = _MIGRATIONS.glob("364_*.sql")
(_P333,) = _MIGRATIONS.glob("333_*.sql")
SQL = _PATH.read_text(encoding="utf-8")
_CODE = "\n".join(line.split("--", 1)[0] for line in SQL.splitlines())


def _fn(text: str) -> list[str]:
    start = text.index("create or replace function public.commit_pattern_pack(")
    return text[start:text.index("$$;", start) + 3].splitlines()


def test_file_name_number_and_single_transaction():
    assert _PATH.name == "364_pack_sel_1_selection_kind.sql"
    assert len(list(_MIGRATIONS.glob("364_*.sql"))) == 1
    numbers = sorted(int(p.name.split("_", 1)[0]) for p in _MIGRATIONS.glob("[0-9]*_*.sql"))
    assert numbers[-1] >= 364 and 358 in numbers
    assert _CODE.strip().startswith("BEGIN;") and _CODE.strip().endswith("COMMIT;")
    assert "notify pgrst, 'reload schema';" in _CODE


def test_no_column_or_table_is_added_and_existing_rows_are_untouched():
    fn = "\n".join(_fn(_CODE))
    outside = _CODE.replace(fn, "").lower()
    for forbidden in ("create table", "add column", "drop column", "create policy", "insert ", "update ",
                      "delete "):
        assert forbidden not in outside, forbidden


def test_the_checks_name_three_kinds_and_require_a_group_only_of_an_elective():
    flat = " ".join(_CODE.split())
    assert "drop constraint if exists exam_phase_sections_selection_kind_check;" in flat
    assert ("add constraint exam_phase_sections_selection_kind_check "
            "check (selection_kind in ('compulsory', 'elective', 'qualifying'));") in flat
    assert "drop constraint if exists exam_phase_sections_elective_group_check;" in flat
    assert ("add constraint exam_phase_sections_elective_group_check "
            "check (selection_kind <> 'elective' or elective_group is not null);") in flat


def test_function_differs_from_333_only_by_the_selection_fields():
    old, new = _fn(_P333.read_text(encoding="utf-8")), _fn(SQL)
    changed = [line for line in difflib.ndiff(old, new) if line[:2] in ("+ ", "- ")]
    added = [line[2:].strip() for line in changed if line.startswith("+ ")]
    removed = [line[2:].strip() for line in changed if line.startswith("- ")]
    assert removed == [
        "negative_marking, sort_order, stream_id, metadata)",
        "- 'paper_label' - 'paper_duration_mins')",
    ]
    assert added == [
        "negative_marking, sort_order, stream_id, selection_kind, elective_group, metadata)",
        "coalesce(v_sec->>'selection_kind', 'compulsory'), v_sec->>'elective_group',",
        "'elective_choice',",
        "case when v_sec->>'selection_kind' = 'elective' then 'per_mock' end,",
        "-- PACK-SEL-1: only a plan section that names selection_kind",
        "-- writes it; any other keeps the live values.",
        "selection_kind   = coalesce(v_sec->>'selection_kind', selection_kind),",
        "elective_group   = case when v_sec ? 'selection_kind'",
        "then v_sec->>'elective_group' else elective_group end,",
        "- 'paper_label' - 'paper_duration_mins'",
        "- (case when v_sec ? 'selection_kind' then 'elective_choice' else '' end))",
        "'elective_choice',",
        "case when v_sec->>'selection_kind' = 'elective' then 'per_mock' end,",
    ]


def test_grants_security_definer_and_search_path_as_333():
    fn = "\n".join(_fn(_CODE))
    assert "security definer" in fn and "set search_path = public" in fn
    sig = "public.commit_pattern_pack(text, text, text, text)"

    def grants(text: str) -> list[str]:
        return [line.strip() for line in text.splitlines()
                if sig in line and line.strip().startswith(("grant", "revoke"))]

    assert grants(_CODE) == grants(_P333.read_text(encoding="utf-8")) and len(grants(_CODE)) == 4
