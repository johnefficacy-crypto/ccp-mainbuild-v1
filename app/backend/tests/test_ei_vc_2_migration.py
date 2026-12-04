"""Schema-contract tests for migration 319 (EI-VC-2), against the SQL text.

The behavioural proof runs against a real Postgres in
tests/exam_intelligence/test_ei_vc_2_migration_integration.py. These pin the
static contract: every re-created function is the latest definition from
216 with only the stream predicate (plus the two documented changes) added.
"""
from __future__ import annotations

import re
from pathlib import Path

_DIR = Path(__file__).resolve().parents[2] / "supabase" / "migrations"
M216 = (_DIR / "216_j3_competition_structure.sql").read_text()
M319 = (_DIR / "319_ei_vc_2_stream_cutoffs.sql").read_text()


def _function(sql: str, name: str) -> str:
    start = sql.index(f"create or replace function public.{name}")
    end = re.compile(r"^\$(fn)?\$;", re.M).search(sql, start).end()
    return sql[start:end]


def _changed_lines(old: str, new: str) -> tuple[set[str], set[str]]:
    a, b = old.splitlines(), new.splitlines()
    return set(a) - set(b), set(b) - set(a)


def test_columns_and_score_basis_check():
    low = M319.lower()
    assert "add column if not exists stream_id uuid" in low
    assert "references public.exam_streams(id) on delete restrict" in low
    assert "add column if not exists score_basis text not null default 'raw'" in low
    assert "check (score_basis in ('raw', 'normalised'))" in low


def test_stream_exam_trigger():
    assert "trg_ecm_check_stream" in M319
    assert "s.id = new.stream_id and s.exam_id = new.exam_id" in M319


def test_six_scope_indexes_rekeyed_with_stream():
    for name in (
        "ecm_current_pub_cycle_summary_uq", "ecm_current_pub_phase_cutoff_uq",
        "ecm_working_cycle_summary_uq", "ecm_working_phase_cutoff_uq",
        "ecm_version_cycle_summary_uq", "ecm_version_phase_cutoff_uq",
    ):
        assert f"drop index if exists public.{name};" in M319
        block = M319.split(f"create unique index {name}", 1)[1].split(";", 1)[0]
        assert "coalesce(stream_id, '00000000-0000-0000-0000-000000000000'::uuid)" in block, name


def test_review_rpc_only_adds_stream_predicate_and_vertical_sum():
    removed, added = _changed_lines(
        _function(M216, "cms_review_competition_metric("),
        _function(M319, "cms_review_competition_metric("),
    )
    assert removed == {
        "            select coalesce(sum((value::text)::numeric), 0) into v_sum from jsonb_each(v_row.vacancy_by_category);"
    }
    assert added == {
        "          and stream_id is not distinct from v_row.stream_id",
        "            select coalesce(sum((j.value::text)::numeric), 0) into v_sum",
        "            from jsonb_each(v_row.vacancy_by_category) j",
        "            join public.reservation_categories rc",
        "              on rc.code = j.key and rc.category_axis = 'vertical';",
    }


def test_reopen_rpc_only_adds_stream_predicate_and_clone_columns():
    removed, added = _changed_lines(
        _function(M216, "cms_reopen_competition_metric_for_edit("),
        _function(M319, "cms_reopen_competition_metric_for_edit("),
    )
    assert removed == {
        "        exam_id, exam_cycle_id, exam_phase_id, metric_kind,",
        "        v_pub.exam_id, v_pub.exam_cycle_id, v_pub.exam_phase_id, v_pub.metric_kind,",
        "        source_basis, confidence_score, evidence_count, reviewer_status,",
        "        v_pub.source_basis, v_pub.confidence_score, 0, 'draft',",
    }
    assert added == {
        "      and stream_id is not distinct from v_pub.stream_id",
        "        exam_id, exam_cycle_id, exam_phase_id, stream_id, score_basis, metric_kind,",
        "        v_pub.exam_id, v_pub.exam_cycle_id, v_pub.exam_phase_id, v_pub.stream_id, v_pub.score_basis, v_pub.metric_kind,",
        "        source_basis, source_kind, confidence_score, evidence_count, reviewer_status,",
        "        v_pub.source_basis, v_pub.source_kind, v_pub.confidence_score, 0, 'draft',",
    }


def test_published_guard_only_adds_new_columns():
    removed, added = _changed_lines(
        _function(M216, "_ecm_guard_published_update()"),
        _function(M319, "_ecm_guard_published_update()"),
    )
    assert removed == set()
    assert added == {
        "         or new.stream_id is distinct from old.stream_id",
        "         or new.score_basis is distinct from old.score_basis",
    }


def test_rpc_grants_restated_service_role_only():
    for sig in (
        "cms_review_competition_metric(uuid, text, text, text, uuid, text)",
        "cms_reopen_competition_metric_for_edit(uuid, text, uuid, text)",
    ):
        assert f"revoke execute on function public.{sig} from authenticated;" in M319
        assert f"grant  execute on function public.{sig} to service_role;" in M319


def test_horizontal_category_seed():
    for code, label, order in (
        ("pwbd_1", "PwBD-1", 60), ("pwbd_2", "PwBD-2", 70), ("pwbd_3", "PwBD-3", 80),
        ("pwbd_4", "PwBD-4", 90), ("pwbd_5", "PwBD-5", 100), ("esm", "Ex-Servicemen", 110),
    ):
        assert re.search(rf"\('{code}',\s+'{label}', 'horizontal', {order}\)", M319), code
    assert "on conflict (code) do nothing" in M319
