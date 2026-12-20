"""Migration 353 — DATA-PLAN-UNIQ-1: one active study plan per user.

Same convention as the other `test_*_migration.py` files: CI has no live-DB
migration harness, so these assert against the migration SQL TEXT. The
operator proves the deployed result (OPS-DATA-PLAN-UNIQ-1).

What is pinned:
  * the index name the planner matches a 23505 against;
  * a UNIQUE index on study_plans (user_id) with the partial predicate
    ``status = 'active'`` — not a full-table unique, which would forbid a
    user's archived plans;
  * re-runnable, non-concurrent, and no statement that mutates or removes a
    plan row.
"""
from __future__ import annotations

import pathlib
import re

from app.study_os.planner import ONE_ACTIVE_PLAN_INDEX

_ROOT = pathlib.Path(__file__).resolve().parents[3]
MIGRATIONS_DIR = _ROOT / "app" / "supabase" / "migrations"
MIGRATION_PATH = MIGRATIONS_DIR / "353_data_plan_uniq_1_one_active_plan.sql"
MIGRATION = MIGRATION_PATH.read_text(encoding="utf-8")

#: Executable statements only, lower-cased, whitespace collapsed.
BODY = re.sub(
    r"\s+",
    " ",
    "\n".join(line.split("--", 1)[0] for line in MIGRATION.lower().splitlines()),
).strip()


def test_index_name_matches_the_one_the_planner_checks():
    assert ONE_ACTIVE_PLAN_INDEX == "uq_study_plans_one_active_per_user"
    assert ONE_ACTIVE_PLAN_INDEX in BODY


def test_partial_unique_index_on_user_id_where_active():
    assert re.search(
        r"create unique index if not exists uq_study_plans_one_active_per_user "
        r"on public\.study_plans \(user_id\) where status = 'active'\s*;",
        BODY,
    ), BODY


def test_rerunnable_and_not_concurrent():
    assert "if not exists" in BODY
    # Cannot run inside a transaction block; migrations here are applied as one
    # batch per file.
    assert "concurrently" not in BODY


def test_mutates_no_plan_row():
    for verb in ("update ", "delete ", "truncate ", "insert ", "alter table", "drop "):
        assert verb not in BODY, f"migration must not contain {verb.strip()!r}"


def test_file_names_itself_as_the_enforcement_point_and_the_dependent_reader():
    lowered = MIGRATION.lower()
    assert "enforcement point" in lowered
    assert "_active_plan" in MIGRATION


def test_no_other_migration_already_limits_active_plans():
    """Preflight P2, kept as a test: this is the only unique index on study_plans."""
    others = []
    for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
        if path == MIGRATION_PATH:
            continue
        text = re.sub(r"\s+", " ", path.read_text(encoding="utf-8").lower())
        if re.search(r"create unique index[^;]*\bon (public\.)?study_plans\b", text):
            others.append(path.name)
    assert others == []
