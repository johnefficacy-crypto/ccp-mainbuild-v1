"""Schema-contract tests for migration 320 (ELIG-EXTRACT-1), against the SQL text.

The behavioural proof is app/supabase/tests/regression_320_elig_extract_1.sql.
These pin the contract the Python caller (app/library/text_extract.py) and its
test port (tests/_extraction_rpc_stub.py) rely on.
"""
from __future__ import annotations

import inspect
from pathlib import Path

from app.library import text_extract

_DIR = Path(__file__).resolve().parents[2] / "supabase" / "migrations"
M320 = (_DIR / "320_elig_extract_1_resumable_text_extract.sql").read_text()
LOW = M320.lower()
SIGNATURE = "uuid, uuid, jsonb, boolean, boolean, text, text, text, jsonb, text, text"


def test_only_migration_320():
    assert sorted(p.name for p in _DIR.glob("320_*.sql")) == ["320_elig_extract_1_resumable_text_extract.sql"]


def test_security_definer_service_role_only():
    assert "security definer" in LOW and "set search_path = public" in LOW
    assert f"revoke all on function public.store_document_extraction_pages(\n    {SIGNATURE}\n) from public, anon, authenticated;" in LOW
    assert f"grant execute on function public.store_document_extraction_pages(\n    {SIGNATURE}\n) to service_role;" in LOW


def test_locks_refuses_and_upserts_by_page_number():
    assert "for update" in LOW and "'document_archived'" in LOW and "'job_not_found_or_not_running'" in LOW
    assert "and status      = 'running'" in LOW
    assert "on conflict (document_id, page_number) do update" in LOW
    assert "if p_replace then\n        delete from public.document_pages where document_id = p_document_id;" in LOW


def test_a_partial_batch_requeues_the_job_and_leaves_the_document_processing():
    partial = LOW[LOW.index("-- progress, not failure"):LOW.index("get diagnostics v_updated")]
    assert "set status        = 'queued'" in partial and "error_code    = null" in partial
    finalize_doc = LOW[LOW.index("get diagnostics v_updated"):]
    assert "if p_complete then\n        update public.document_assets" in finalize_doc


def test_the_python_caller_sends_every_parameter():
    params = ("p_job_id", "p_document_id", "p_pages", "p_replace", "p_complete", "p_status", "p_error_code",
              "p_error_message", "p_metrics", "p_parser_engine", "p_parser_version")
    src = inspect.getsource(text_extract.run_text_extract_job)
    for name in params:
        assert f"    {name} " in M320, name
        assert f'"{name}"' in src, name
