"""Migration 315 — ELIG-1 eligibility semantics.

Same convention as the other ``test_*_migration.py`` files: CI has no live-DB
migration harness, so these assert against the migration SQL text. The
behavioural proof is ``app/supabase/tests/regression_315_elig_1.sql``.
"""
from __future__ import annotations

import pathlib
import re

import pytest

_ROOT = pathlib.Path(__file__).resolve().parents[3]
_MIGRATIONS = _ROOT / "app" / "supabase" / "migrations"
MIGRATION_PATH = _MIGRATIONS / "315_elig_1_eligibility_semantics.sql"
REGRESSION_PATH = _ROOT / "app" / "supabase" / "tests" / "regression_315_elig_1.sql"

MIGRATION = MIGRATION_PATH.read_text(encoding="utf-8")
REGRESSION = REGRESSION_PATH.read_text(encoding="utf-8")
SQL = re.sub(
    r"\s+", " ",
    "\n".join(line.split("--", 1)[0] for line in MIGRATION.lower().splitlines()),
).strip()

NEW_RULE_TYPES = (
    "dob_window", "age_relaxation", "reserved_posts", "marks_policy",
    "qualification_as_on", "result_awaited_policy", "experience_requirement",
    "application_limit",
)


def test_single_transaction_and_number():
    assert SQL.startswith("begin;") and SQL.endswith("commit;")
    nums = sorted(int(p.name.split("_", 1)[0]) for p in _MIGRATIONS.glob("[0-9]*_*.sql"))
    assert nums.count(315) == 1


def test_only_data_change_is_the_result_status_backfill():
    updates = re.findall(r"\bupdate public\.(\w+) set", SQL)
    # Inside function bodies (RPC / cascade) updates are runtime, not migration
    # data changes; the only top-level UPDATE is the aspirant_education backfill.
    top_level = SQL.split("create or replace function")[0]
    assert re.findall(r"\bupdate public\.(\w+)", top_level) == ["aspirant_education"]
    assert "set result_status = 'awaited' where is_completed = false" in top_level
    assert "aspirant_education" in updates
    assert not re.search(r"\binsert into public\.(exam_eligibility_rules|exam_cycle_stream_eligibility|cgpa_conversion_formulas)\b", SQL)
    assert not re.search(r"\bdelete from\b", SQL)
    assert not re.search(r"\bdrop (table|column)\b", SQL)


@pytest.mark.parametrize("col", [
    "grading_system", "marks_obtained", "marks_max", "university_name", "cgpa_formula_id",
    "result_status", "result_expected_date", "result_declared_date",
])
def test_aspirant_education_columns(col):
    assert re.search(rf"alter table public\.aspirant_education add column if not exists {col}\b", SQL)


@pytest.mark.parametrize("col", ["experience_type", "role_level", "employment_basis", "organisation_kind"])
def test_aspirant_experience_columns(col):
    assert f"alter table public.aspirant_experience add column if not exists {col} text" in SQL


def test_cgpa_formula_table_is_service_role_only_and_unseeded():
    assert "create table if not exists public.cgpa_conversion_formulas" in SQL
    assert "alter table public.cgpa_conversion_formulas enable row level security" in SQL
    assert "revoke all on table public.cgpa_conversion_formulas from anon, authenticated" in SQL
    assert "create policy" not in SQL


@pytest.mark.parametrize("rule_type", NEW_RULE_TYPES)
def test_each_new_rule_type_has_a_validator_check(rule_type):
    assert f"'{rule_type}'" in SQL.split("exam_cycle_stream_eligibility_rule_type_check", 1)[1].split(";", 1)[0]
    assert re.search(rf"check \(rule_type <> '{rule_type}' or .*?is_valid_{rule_type}\(value_json\)", SQL)
    assert re.search(rf"create or replace function public\.is_valid_{rule_type}\(j jsonb\) returns boolean language \w+ immutable", SQL)


def test_stream_id_nullable_with_nulls_not_distinct_and_cycle_trigger():
    assert "alter column stream_id drop not null" in SQL
    assert re.search(
        r"create unique index if not exists ecse_cycle_stream_scope_type_uidx on public\.exam_cycle_stream_eligibility\(exam_cycle_id, stream_id, scope, rule_type\) nulls not distinct",
        SQL,
    )
    assert "create constraint trigger trg_ecse_require_cycle" in SQL
    # The composite FK is kept.
    assert "drop constraint exam_cycle_stream_eligibility_pair_fkey" not in SQL


def test_review_rpc_grants_mirror_257():
    sig = "public.review_exam_cycle_eligibility_rule(text, text, text, text, text, text)"
    for role in ("public", "anon", "authenticated"):
        assert f"revoke execute on function {sig} from {role};" in SQL
    assert f"grant execute on function {sig} to service_role;" in SQL
    body = SQL.split("create or replace function public.review_exam_cycle_eligibility_rule", 1)[1]
    body = body.split("$$;", 1)[0]
    for needle in ("security definer", "for update", "reviewer_is_creator", "creator_missing",
                   "cycle_not_verified", "source_document_id_missing", "source_page_locator_missing",
                   "no_verified_syllabus_document", "source_document_id_exam_mismatch",
                   "referenced_page_not_extracted", "concurrent_modification", "invalid_reason"):
        assert needle in body, needle


def test_age_verify_check_asserted_before_added():
    assert_at = SQL.index("verified baseline age_min/age_max rule(s) exist")
    check_at = SQL.index("add constraint exam_eligibility_rules_age_not_verified_check")
    assert assert_at < check_at
    assert "check (reviewer_status <> 'verified' or rule_type not in ('age_min','age_max'))" in SQL


def test_no_313_or_316_file_touched():
    assert not (_MIGRATIONS / "316_elig_1_eligibility_semantics.sql").exists()
    assert "313_" not in MIGRATION_PATH.name


def test_regression_covers_the_required_cases():
    for label in ("RPC refuses verify without document", "RPC refuses verify without page locator",
                  "RPC refuses verify by the same actor", "RPC refuses verify on an unverified cycle",
                  "duplicate cycle-wide row", "verified value edit blocked",
                  "verified baseline age_max rejected"):
        assert label in REGRESSION, label
    for rule_type in NEW_RULE_TYPES:
        assert f"bad {rule_type}" in REGRESSION, rule_type
