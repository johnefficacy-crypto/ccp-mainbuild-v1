"""PATTERN-DATA-3 — static contract of migration 333 (no database needed).

333 re-creates commit_pattern_pack; it must be 327's function with only the
section-metadata allowlist widened by paper_label / paper_duration_mins, and
the same grants. Behaviour: ``tests/exam_intelligence/test_pattern_data_3_migration_integration.py``.
"""
from __future__ import annotations

import difflib
from pathlib import Path

_MIGRATIONS = Path(__file__).resolve().parents[2] / "supabase" / "migrations"
(_PATH,) = _MIGRATIONS.glob("333_*.sql")
(_P327,) = _MIGRATIONS.glob("327_*.sql")
SQL = _PATH.read_text(encoding="utf-8")
_CODE = "\n".join(line.split("--", 1)[0] for line in SQL.splitlines())


def _fn(text: str) -> list[str]:
    start = text.index("create or replace function public.commit_pattern_pack(")
    return text[start:text.index("$$;", start) + 3].splitlines()


def test_file_name_and_single_transaction():
    assert _PATH.name == "333_pattern_data_3_paper_time.sql"
    assert len(list(_MIGRATIONS.glob("333_*.sql"))) == 1
    assert _CODE.strip().startswith("BEGIN;") and _CODE.strip().endswith("COMMIT;")
    assert "notify pgrst, 'reload schema';" in _CODE


def test_only_the_function_is_replaced():
    assert _CODE.count("create or replace function") == 1
    fn = "\n".join(_fn(_CODE))
    outside = _CODE.replace(fn, "").lower()        # everything but the function body
    for forbidden in ("create table", "alter table", "drop ", "create policy", "insert ", "update ", "delete "):
        assert forbidden not in outside, forbidden


def test_function_differs_from_327_only_by_the_paper_keys():
    old, new = _fn(_P327.read_text(encoding="utf-8")), _fn(SQL)
    changed = [line for line in difflib.ndiff(old, new) if line[:2] in ("+ ", "- ")]
    added = [line[2:].strip() for line in changed if line.startswith("+ ")]
    removed = [line[2:].strip() for line in changed if line.startswith("- ")]
    assert removed == ["- 'negative_marking_source' - 'marks_per_question_varies')"]
    assert added == [
        "'paper_label', v_sec->>'paper_label',",
        "'paper_duration_mins', (v_sec->>'paper_duration_mins')::integer,",
        "- 'negative_marking_source' - 'marks_per_question_varies'",
        "- 'paper_label' - 'paper_duration_mins')",
        "'paper_label', v_sec->>'paper_label',",
        "'paper_duration_mins', (v_sec->>'paper_duration_mins')::integer,",
    ]


def test_grants_security_definer_and_search_path_as_327():
    fn = "\n".join(_fn(_CODE))
    assert "security definer" in fn and "set search_path = public" in fn
    sig = "public.commit_pattern_pack(text, text, text, text)"
    grants = [line.strip() for line in _CODE.splitlines() if sig in line and line.strip().startswith(("grant", "revoke"))]
    grants_327 = [line.strip() for line in _P327.read_text(encoding="utf-8").splitlines()
                  if sig in line and line.strip().startswith(("grant", "revoke"))]
    assert grants == grants_327
    assert f"grant  execute on function {sig} to service_role;" in grants
    assert [g.split()[0] for g in grants] == ["revoke", "revoke", "revoke", "grant"]
