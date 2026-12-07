"""Schema-contract tests for migration 328 (EI-VC-5), against the SQL text.

The behavioural proof runs against a real Postgres in
tests/exam_intelligence/test_ei_vc_5_migration_integration.py. These pin the
static contract: commit_competition_pack is its latest definition (321; 323
only pinned two trigger functions' search_path) with ONLY the copy of the four
status keys into the metric row's metadata added — as EI-VC-2 pinned 319.
"""
from __future__ import annotations

import re
from pathlib import Path

_DIR = Path(__file__).resolve().parents[2] / "supabase" / "migrations"
M321 = (_DIR / "321_ei_vc_3_competition_packs.sql").read_text(encoding="utf-8")
M323 = (_DIR / "323_ei_vc_3_fix2_digest_search_path.sql").read_text(encoding="utf-8")
M328 = (_DIR / "328_ei_vc_5_competition_status_keys.sql").read_text(encoding="utf-8")
SIG = "commit_competition_pack(text, jsonb, text, text, text)"


def _function(sql: str, name: str) -> str:
    start = sql.index(f"create or replace function public.{name}")
    end = re.compile(r"^\$(fn)?\$;", re.M).search(sql, start).end()
    return sql[start:end]


def _changed_lines(old: str, new: str) -> tuple[list[str], list[str]]:
    """Lines only in ``old`` / only in ``new``, compared as multisets so a
    line duplicated or dropped elsewhere in the body is caught too."""
    a, b = old.splitlines(), new.splitlines()
    removed = list(a)
    added = []
    for line in b:
        if line in removed:
            removed.remove(line)
        else:
            added.append(line)
    return removed, added


def test_321_is_the_latest_definition():
    # Every migration that defines the function, in order: 321 then 328.
    defining = sorted(p.name for p in _DIR.glob("[0-9]*_*.sql")
                      if "create or replace function public.commit_competition_pack" in p.read_text(encoding="utf-8"))
    assert defining == ["321_ei_vc_3_competition_packs.sql", "328_ei_vc_5_competition_status_keys.sql"]
    # 323 altered two trigger functions only, never the commit function.
    assert "alter function public.commit_competition_pack" not in M323


def test_body_only_adds_the_four_metadata_keys():
    removed, added = _changed_lines(_function(M321, "commit_competition_pack("),
                                    _function(M328, "commit_competition_pack("))
    assert removed == []
    assert added == [
        "              || jsonb_strip_nulls(jsonb_build_object(",
        "                   'vacancy_basis',                v_item->'vacancy_basis',",
        "                   'cutoffs_status',               v_item->'cutoffs_status',",
        "                   'cutoffs_status_note',          v_item->'cutoffs_status_note',",
        "                   'cutoffs_not_published_phases', v_item->'cutoffs_not_published_phases'))",
    ]


def test_the_added_lines_follow_the_metric_metadata_expression():
    body = _function(M328, "commit_competition_pack(")
    anchor = "            jsonb_build_object('pack_import_id', v_imp.id::text, 'pack_key', v_item->>'key')\n"
    at = body.index(anchor) + len(anchor)
    assert body[at:].startswith("              || jsonb_strip_nulls(jsonb_build_object(\n")
    assert body[at:].split("\n", 6)[5] == "        ) returning id into v_metric_id;"


def test_search_path_and_security_unchanged():
    for sql in (M321, M328):
        head = _function(sql, "commit_competition_pack(").split("as $$", 1)[0]
        assert "security definer" in head
        assert "set search_path = public\n" in head


def test_grants_restated_service_role_only():
    for line in (
        f"revoke execute on function public.{SIG} from public;",
        f"revoke execute on function public.{SIG} from anon;",
        f"revoke execute on function public.{SIG} from authenticated;",
        f"grant  execute on function public.{SIG} to service_role;",
    ):
        assert line in M321 and line in M328


def test_single_transaction_and_nothing_else():
    assert M328.count("BEGIN;") == 1 and M328.count("COMMIT;") == 1
    statements = [s for s in re.findall(r"^(create|alter|drop|insert|update|delete)\b", M328, re.M | re.I)]
    assert statements == ["create"]
