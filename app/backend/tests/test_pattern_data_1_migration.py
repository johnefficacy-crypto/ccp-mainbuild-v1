"""PATTERN-DATA-1 — static contract of migration 327 (no database needed).

The behaviour (backfill, the stored plan, replace-by-label, the orphan block,
the RPC's deletion rule, mapping rows) is proved on Postgres by ``tests/exam_intelligence/test_pattern_data_1_migration_integration.py``.
"""
from __future__ import annotations

import re
from pathlib import Path

_MIGRATIONS = Path(__file__).resolve().parents[2] / "supabase" / "migrations"
(_PATH,) = _MIGRATIONS.glob("327_*.sql")
SQL = _PATH.read_text(encoding="utf-8")
_CODE = "\n".join(line.split("--", 1)[0] for line in SQL.splitlines())


def _fn(name: str) -> str:
    start = _CODE.index(f"create or replace function public.{name}(")
    return _CODE[start:_CODE.index("$$;", start)]


def test_file_name_and_single_transaction():
    assert _PATH.name == "327_pattern_data_1_section_subjects.sql"
    assert len(list(_MIGRATIONS.glob("327_*.sql"))) == 1
    assert _CODE.strip().startswith("BEGIN;") and _CODE.strip().endswith("COMMIT;")


def test_section_subjects_table_shape():
    assert re.search(r"section_id\s+uuid not null references public\.exam_phase_sections\(id\) on delete cascade",
                     _CODE)
    assert re.search(r"subject_id\s+uuid not null references public\.subjects\(id\) on delete restrict", _CODE)
    assert "primary key (section_id, subject_id)" in _CODE
    assert re.search(r"exam_phase_section_subjects_one_primary_uidx\s+on public\.exam_phase_section_subjects"
                     r"\(section_id\) where is_primary", _CODE)


def test_section_subjects_rls_read_only_for_clients():
    assert "alter table public.exam_phase_section_subjects enable row level security;" in _CODE
    assert "revoke all on table public.exam_phase_section_subjects from anon, authenticated;" in _CODE
    assert "grant select on table public.exam_phase_section_subjects to authenticated;" in _CODE
    assert re.search(r"create policy exam_phase_section_subjects_read_authenticated on "
                     r"public\.exam_phase_section_subjects\s+for select to authenticated using \(true\);", _CODE)
    # No client write policy of any kind.
    policies = re.findall(r"create policy \w+ on public\.exam_phase_section_subjects\s+for (\w+)", _CODE)
    assert policies == ["select"]


def test_backfill_one_primary_row_per_section():
    assert re.search(r"insert into public\.exam_phase_section_subjects \(section_id, subject_id, is_primary\)\s+"
                     r"select s\.id, s\.subject_id, true\s+from public\.exam_phase_sections s", _CODE)


def test_primary_sync_trigger_is_security_definer():
    fn = _CODE[_CODE.index("function public._exam_phase_section_subjects_sync_primary"):]
    assert "security definer" in fn[:400] and "set search_path = public" in fn[:400]
    assert "after insert or update of subject_id on public.exam_phase_sections" in _CODE


def test_imports_table_mirrors_competition_packs():
    assert "create table if not exists public.pattern_pack_imports" in _CODE
    assert "'staged','awaiting_extraction','ready','committed','reviewed','failed','superseded'" in _CODE
    assert "alter table public.pattern_pack_imports enable row level security;" in _CODE
    assert "revoke all on table public.pattern_pack_imports from anon, authenticated;" in _CODE
    assert "where status in ('staged','awaiting_extraction','ready','committed','reviewed');" in _CODE


def test_imports_store_the_plan_and_its_sha():
    assert re.search(r"plan\s+jsonb,\s+plan_sha256\s+text check \(plan_sha256 is null or "
                     r"plan_sha256 ~ '\^\[0-9a-f\]\{64\}\$'\)", _CODE)
    assert "alter table public.pattern_pack_imports add column if not exists plan jsonb;" in _CODE
    assert "alter table public.pattern_pack_imports add column if not exists plan_sha256 text" in _CODE


def test_commit_rpc_is_security_definer_and_service_role_only():
    fn = _fn("commit_pattern_pack")
    assert "security definer" in fn and "set search_path = public" in fn
    sig = "public.commit_pattern_pack(text, text, text, text)"
    # The PATTERN-DATA-1 signature that took a caller's plan is dropped.
    assert "drop function if exists public.commit_pattern_pack(text, jsonb, text, text, text);" in _CODE
    assert "commit_pattern_pack(text, jsonb" not in _CODE.replace(
        "drop function if exists public.commit_pattern_pack(text, jsonb, text, text, text);", "")
    assert re.search(r"create or replace function public\.commit_pattern_pack\(\s+p_import_id\s+text,\s+"
                     r"p_reason\s+text,\s+p_actor_id\s+text,\s+p_actor_email text\s+\)", _CODE)
    for role in ("public", "anon", "authenticated"):
        assert f"revoke execute on function {sig} from {role};" in _CODE
    assert f"grant  execute on function {sig} to service_role;" in _CODE
    assert "notify pgrst, 'reload schema';" in _CODE


def test_commit_rpc_never_deletes_a_referenced_or_elective_section():
    fn = _fn("commit_pattern_pack")
    for table in ("exam_topic_coverage", "pyq_questions", "pyq_stimuli", "mock_question_bank"):
        assert f"select 1 from public.{table} where section_id = v_row.id" in fn
    ref = fn.index("if cardinality(v_refs) > 0 then")
    elective = fn.index("elsif v_row.selection_kind = 'elective' then")
    listed = fn.index("if not (coalesce(v_phase->'delete_section_ids', '[]'::jsonb) ? v_row.id::text) then")
    block = fn.index("raise exception 'orphan_referenced_blocks_commit:")
    delete = fn.index("delete from public.exam_phase_sections where id = any(v_to_delete);")
    # Classify every absent section, refuse on a referenced one, and only then delete.
    assert ref < elective < listed < block < delete
    assert fn.count("delete from public.exam_phase_sections") == 1


def test_commit_rpc_reads_the_stored_plan_only():
    fn = _fn("commit_pattern_pack")
    assert "p_plan" not in fn
    assert "v_plan := v_imp.plan;" in fn
    assert "if v_plan is null or v_imp.plan_sha256 is null then" in fn
    assert "raise exception 'plan_missing:" in fn
    # A section resolving to a row other than the one the plan names is drift.
    assert "if (v_sec->>'section_id') is distinct from v_section_id::text then" in fn
    assert fn.count("raise exception 'plan_drift:") == 2


def test_commit_rpc_replaces_by_label_in_place():
    fn = _fn("commit_pattern_pack")
    assert "v_replaces := nullif(v_sec->>'replaces_section_label', '');" in fn
    assert re.search(r"where exam_phase_id = v_phase_id and section_label = v_replaces\s+"
                     r"and stream_id is not distinct from v_phase_stream", fn)
    for code in ("replace_target_missing", "replace_target_ambiguous", "replace_target_taken"):
        assert f"raise exception '{code}:" in fn
    update = fn[fn.index("update public.exam_phase_sections"):]
    assert "set section_label    = v_sec->>'section_label'," in update
    assert "subject_id       = v_primary," in update
    assert "'marks_per_question_varies'" in fn


def test_commit_rpc_matches_and_writes_what_the_contract_says():
    fn = _fn("commit_pattern_pack")
    assert "if v_imp.status <> 'ready' then" in fn
    assert "and exam_id = v_imp.exam_id and exam_cycle_id = v_imp.exam_cycle_id" in fn
    assert re.search(r"where exam_phase_id = v_phase_id and subject_id = v_primary\s+"
                     r"and section_label = v_sec->>'section_label'\s+"
                     r"and stream_id is not distinct from v_phase_stream", fn)
    assert "delete from public.exam_phase_section_subjects where section_id = v_section_id;" in fn
    assert "'negative_marking_source', v_sec->'negative_marking_source'" in fn
    assert "insert into public.admin_audit_logs" in fn and "'pattern_pack.commit'" in fn
    assert "set status = 'committed'" in fn


def test_no_out_of_scope_objects():
    lowered = _CODE.lower()
    for forbidden in ("insert into public.exam_phases", "delete from public.exam_phases",
                      "insert into public.exam_cycles", "mock_attempt", "readiness"):
        assert forbidden not in lowered
