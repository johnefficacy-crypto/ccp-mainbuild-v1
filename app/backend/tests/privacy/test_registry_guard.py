"""PRIV-1 — a user table can't be missed silently.

The registry drives both the export and the erasure. This fails when a
migration defines a table with a person column that the registry does not name.
"""
from __future__ import annotations

from pathlib import Path

from app.privacy import user_data_registry as registry
from app.privacy.migration_scan import scan_migrations

MIGRATIONS = Path(__file__).parents[3] / "supabase" / "migrations"


def test_every_migration_defined_user_table_is_registered():
    problems = registry.guard_problems(scan_migrations(MIGRATIONS))
    assert problems == [], "\n".join(problems)


def test_guard_fails_when_a_fake_migration_adds_an_unregistered_user_table(tmp_path):
    for path in MIGRATIONS.glob("*.sql"):
        (tmp_path / path.name).write_text(path.read_text())
    (tmp_path / "999_fake_user_table.sql").write_text(
        "create table if not exists public.fake_learner_diary (\n"
        "  id uuid primary key default gen_random_uuid(),\n"
        "  user_id uuid not null references public.profiles(id) on delete cascade,\n"
        "  body text\n"
        ");\n"
    )
    problems = registry.guard_problems(scan_migrations(tmp_path))
    assert len(problems) == 1
    assert "fake_learner_diary" in problems[0]
    assert "999_fake_user_table.sql" in problems[0]


def test_guard_fails_when_a_migration_adds_a_user_column_to_an_unregistered_table(tmp_path):
    (tmp_path / "001_a.sql").write_text("create table public.plain_lookup (id uuid primary key, label text);\n")
    assert registry.guard_problems_for_new_tables(scan_migrations(tmp_path)) == []
    (tmp_path / "002_b.sql").write_text("ALTER TABLE public.plain_lookup ADD COLUMN IF NOT EXISTS author_id uuid;\n")
    problems = registry.guard_problems_for_new_tables(scan_migrations(tmp_path))
    assert len(problems) == 1 and "plain_lookup" in problems[0] and "author_id" in problems[0]


def test_guard_ignores_staff_only_and_dropped_tables(tmp_path):
    (tmp_path / "001_a.sql").write_text(
        "create table public.review_queue (id uuid primary key, reviewed_by uuid, created_by uuid);\n"
        "create table public.gone (id uuid primary key, user_id uuid);\n"
        "drop table if exists public.gone;\n"
    )
    assert registry.guard_problems_for_new_tables(scan_migrations(tmp_path)) == []


def test_registry_is_well_formed():
    tables = [e.table for e in registry.REGISTRY]
    assert len(tables) == len(set(tables)), "duplicate registry entry"
    for entry in registry.REGISTRY:
        assert entry.policy in (registry.DELETE, registry.ANONYMISE, registry.NOT_PERSONAL)
        assert entry.area in registry.AREAS
        assert entry.columns
        if entry.scrub:
            assert entry.policy == registry.ANONYMISE
    assert registry.erasure_order()[-1].table == "profiles"


def test_kept_records_are_anonymised_not_deleted():
    by = registry.by_table()
    for table in ("community_threads", "community_replies", "community_channels", "study_groups",
                  "payment_history", "user_subscriptions", "marketplace_orders", "marketplace_refunds"):
        assert by[table].policy == registry.ANONYMISE, table
    for table in ("study_plans", "study_tasks", "mock_attempts", "personal_notes", "mistake_entries",
                  "ai_conversations", "notification_alerts"):
        assert by[table].policy == registry.DELETE, table
