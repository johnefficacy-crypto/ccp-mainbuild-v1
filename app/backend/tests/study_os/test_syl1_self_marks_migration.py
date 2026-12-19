"""Schema contract for SYL-1 migration 338 (``user_topic_self_marks``).

Text-level, like the other migration contract tests. Live behaviour (applies
twice, RLS on, zero anon/authenticated privileges) was proven on a scratch
Postgres 16 — see docs/audits/SYL-1_notes.md.
"""
from __future__ import annotations

import re
from pathlib import Path

MIGRATION = (
    Path(__file__).resolve().parents[3]
    / "supabase" / "migrations" / "338_syl_1_user_topic_self_marks.sql"
)


def _sql() -> str:
    text = MIGRATION.read_text()
    # Drop comments so assertions only see statements.
    return "\n".join(line.split("--", 1)[0] for line in text.splitlines()).lower()


def test_table_shape():
    sql = _sql()
    assert "create table if not exists public.user_topic_self_marks" in sql
    assert re.search(r"user_id\s+uuid\s+not null", sql)
    assert re.search(r"topic_id\s+uuid\s+not null\s+references public\.topics\(id\)", sql)
    assert re.search(r"marked_at\s+timestamptz\s+not null\s+default now\(\)", sql)
    assert "primary key (user_id, topic_id)" in sql
    assert re.search(r"create index if not exists \w+\s+on public\.user_topic_self_marks \(user_id\)", sql)


def test_rls_on_no_policies_no_client_grants():
    sql = _sql()
    assert "alter table public.user_topic_self_marks enable row level security" in sql
    assert "create policy" not in sql
    assert "grant " not in sql
    assert "revoke all on table public.user_topic_self_marks from anon, authenticated" in sql


def test_never_touches_mastery():
    sql = _sql()
    assert "user_topic_mastery" not in sql
