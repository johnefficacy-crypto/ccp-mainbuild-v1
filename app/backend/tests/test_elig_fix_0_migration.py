"""Migration 314 — ELIG-FIX-0: demote unsourced verified eligibility rules.

Same convention as the other `test_*_migration.py` files: CI has no live-DB
migration harness, so these assert against the migration SQL TEXT. The
behavioural proof is app/supabase/tests/regression_314_elig_fix_0.sql, whose
fix-body copies are pinned here to the migration's body so the two cannot drift.

What is pinned:
  * one transaction; the target set is exactly verified + no source document,
    with no exam / slug filter and no production-identity guard;
  * per row: the audit insert precedes the demotion, with the locked payload;
  * the demotion changes only reviewer_status / verified_by / verified_at /
    updated_at;
  * both self-checks raise, and the demoted count is reported;
  * data-only: no DDL, no delete, nothing archived, no 313 file touched.
"""
from __future__ import annotations

import pathlib
import re

import pytest

_ROOT = pathlib.Path(__file__).resolve().parents[3]
_MIGRATIONS = _ROOT / "app" / "supabase" / "migrations"
MIGRATION_PATH = _MIGRATIONS / "314_elig_fix_0_demote_unsourced_eligibility_rules.sql"
REGRESSION_PATH = _ROOT / "app" / "supabase" / "tests" / "regression_314_elig_fix_0.sql"

MIGRATION = MIGRATION_PATH.read_text(encoding="utf-8")
REGRESSION = REGRESSION_PATH.read_text(encoding="utf-8")

_BODY_RE = re.compile(r"-- ELIG-FIX-0 BODY BEGIN\n(.*?)-- ELIG-FIX-0 BODY END\n", re.S)

#: Executable statements only, lower-cased, whitespace collapsed.
BODY = re.sub(
    r"\s+",
    " ",
    "\n".join(line.split("--", 1)[0] for line in MIGRATION.lower().splitlines()),
).strip()


def _fix_body() -> str:
    bodies = _BODY_RE.findall(MIGRATION)
    assert len(bodies) == 1, "migration must carry exactly one marked fix body"
    return bodies[0]


def test_single_transaction():
    assert BODY.startswith("begin;")
    assert BODY.endswith("commit;")
    assert BODY.count("begin;") == 1
    assert BODY.count("commit;") == 1


def test_number_is_314_and_no_313_file_is_added_by_this_fix():
    nums = sorted(int(p.name.split("_", 1)[0]) for p in _MIGRATIONS.glob("[0-9]*_*.sql"))
    assert nums.count(314) == 1
    assert not any("elig_fix_0" in p.name for p in _MIGRATIONS.glob("313_*.sql"))


def test_header_names_decisions_exception_gap_and_consequence():
    header = MIGRATION.split("BEGIN;", 1)[0]
    for needle in ("ELIG-FIX-0", "D9", "D11", "REG-FIX-1", "#1237", "313",
                   "review_exam_eligibility_rule", "rule_count = 0"):
        assert needle in header, needle


def test_target_set_is_verified_and_unsourced_only():
    body = _fix_body().lower()
    assert re.search(
        r"where r\.reviewer_status = 'verified'\s+and r\.source_document_id is null", body
    )
    # No exam / slug filter and no production-identity guard.
    for banned in ("slug", "exam_id =", "exam_id in", "organizations", "warning"):
        assert banned not in body, banned


def test_audit_insert_precedes_update_inside_the_loop():
    body = _fix_body().lower()
    loop = body.split("loop", 1)[1].split("end loop", 1)[0]
    assert loop.index("insert into public.admin_audit_logs") < loop.index(
        "update public.exam_eligibility_rules"
    )


def test_audit_row_shape():
    body = _fix_body()
    assert "actor_id, actor_email, action, entity_type, entity_id, new_value, notes" in body
    assert re.search(r"NULL, NULL,\s+'eligibility_rule.demote',\s+'exam_eligibility_rule',\s+v_rule\.id::text", body)
    assert "'ELIG-FIX-0'" in body
    for key in ("from_status", "to_status", "reason", "exam_id", "scope", "rule_type",
                "value_num", "value_text", "stream_id", "source_url"):
        assert f"'{key}'" in body, key
    assert "'unsourced_verified_rule'" in body


def test_demotion_touches_only_status_stamps_and_updated_at():
    body = _fix_body().lower()
    set_clause = re.search(
        r"update public\.exam_eligibility_rules\s+set (.*?)\s+where", body, re.S
    ).group(1)
    cols = {c.split("=")[0].strip() for c in set_clause.split(",")}
    assert cols == {"reviewer_status", "verified_by", "verified_at", "updated_at"}
    assert "reviewer_status = 'draft'" in set_clause
    assert "verified_by     = null" in set_clause
    assert "verified_at     = null" in set_clause


def test_self_checks_raise_and_count_is_reported():
    body = _fix_body().lower()
    assert "unsourced rule(s) still verified" in body
    assert "audit row(s) written for" in body
    assert body.count("raise exception") >= 3
    assert "raise notice 'elig-fix-0: demoted %" in body


@pytest.mark.parametrize(
    "pattern",
    [r"\bdelete\b", r"\bdrop\b", r"\btruncate\b", r"\balter\b", r"\bcreate\b",
     r"'archived'", r"\bgrant\b", r"\brevoke\b"],
)
def test_data_only(pattern):
    assert not re.search(pattern, BODY), pattern


def test_regression_runs_the_exact_migration_body_twice():
    copies = _BODY_RE.findall(REGRESSION)
    assert len(copies) == 2
    for copy in copies:
        assert copy == _fix_body()
