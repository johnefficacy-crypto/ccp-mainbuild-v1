"""REV-LOOP-1 — migration 355 against a real Postgres.

Proves what the in-memory stub cannot: the migration applies (twice — it is
idempotent) over tables shaped like migrations 092 / 093, existing duplicates
are resolved keeping the newest, and the two unique indexes hold.

Runs when SNAP_LOCK_PG_DSN points at a disposable Postgres superuser database
(CI sets it) and psql is on PATH; skipped otherwise. Everything it creates is
dropped again.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

_DSN = os.environ.get("SNAP_LOCK_PG_DSN")
_PSQL = shutil.which("psql")

pytestmark = [pytest.mark.shared_postgres, pytest.mark.skipif(
    not (_DSN and _PSQL),
    reason="set SNAP_LOCK_PG_DSN to a disposable Postgres superuser DB (and have psql in PATH)",
)]

_MIGRATION = Path(__file__).parents[2] / "supabase" / "migrations" / "355_rev_loop_1_mistake_loop.sql"
_U1 = "00000000-0000-0000-0354-0000000000a1"
_U2 = "00000000-0000-0000-0354-0000000000a2"
_Q1 = "00000000-0000-0000-0354-0000000000b1"
_Q2 = "00000000-0000-0000-0354-0000000000b2"
# mistake ids: old / new duplicates of (U1, mock, Q1), and unrelated rows.
_M_OLD = "00000000-0000-0000-0354-0000000000c1"
_M_NEW = "00000000-0000-0000-0354-0000000000c2"
_M_OTHER_USER = "00000000-0000-0000-0354-0000000000c3"
_M_OTHER_KIND = "00000000-0000-0000-0354-0000000000c4"
_M_SOLO = "00000000-0000-0000-0354-0000000000c5"


def _psql(sql: str, *, ok: bool = True) -> str:
    proc = subprocess.run(
        [_PSQL, _DSN, "-v", "ON_ERROR_STOP=1", "-X", "-q", "-A", "-t", "-c", sql],
        capture_output=True, text=True,
    )
    if ok:
        assert proc.returncode == 0, proc.stderr
    else:
        assert proc.returncode != 0, f"expected failure, got: {proc.stdout}"
    return proc.stdout.strip() if ok else proc.stderr


def _apply() -> str:
    proc = subprocess.run([_PSQL, _DSN, "-v", "ON_ERROR_STOP=1", "-X", "-f", str(_MIGRATION)],
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    return proc.stderr  # RAISE NOTICE lands on stderr


# Stand-ins owned by this module, shaped like the two tables as migrations
# 092 and 093 left them (FKs to profiles/subjects/topics/flashcards dropped).
_TEARDOWN = """
drop table if exists public.revision_items cascade;
drop table if exists public.mistake_entries cascade;
"""

_NOTICES: list[str] = []


@pytest.fixture(scope="module", autouse=True)
def _schema():
    _psql(f"""
    {_TEARDOWN}
    create table public.mistake_entries (
      id uuid primary key default gen_random_uuid(),
      user_id uuid not null,
      exam_slug text, subject_id uuid, topic_id uuid,
      question_text text not null, correct_answer text, my_answer text, reason text,
      root_cause text not null default 'concept'
        check (root_cause in ('concept','silly','application','time_pressure','misread','unknown')),
      source_kind text not null default 'manual' check (source_kind in ('manual','mock','pyq','practice')),
      source_id uuid,
      status text not null default 'open' check (status in ('open','reviewing','mastered','archived')),
      review_count integer not null default 0,
      next_review_at timestamptz not null default now(),
      mastered_at timestamptz,
      created_at timestamptz not null default now(),
      updated_at timestamptz not null default now());
    create table public.revision_items (
      id uuid primary key default gen_random_uuid(),
      user_id uuid not null,
      source_kind text not null check (source_kind in ('note','flashcard_deck','mistake','topic','custom')),
      source_id uuid, title text not null,
      scheduled_for date not null,
      interval_days integer not null default 1,
      ease numeric(4,2) not null default 2.50,
      repetitions integer not null default 0,
      status text not null default 'scheduled' check (status in ('scheduled','completed','skipped','cancelled')),
      created_at timestamptz not null default now(),
      updated_at timestamptz not null default now());

    insert into public.mistake_entries (id, user_id, question_text, source_kind, source_id, created_at) values
      ('{_M_OLD}',        '{_U1}', 'old',  'mock',     '{_Q1}', '2026-12-01'),
      ('{_M_NEW}',        '{_U1}', 'new',  'mock',     '{_Q1}', '2026-12-10'),
      ('{_M_OTHER_USER}', '{_U2}', 'u2',   'mock',     '{_Q1}', '2026-12-05'),
      ('{_M_OTHER_KIND}', '{_U1}', 'kind', 'practice', '{_Q1}', '2026-12-05'),
      ('{_M_SOLO}',       '{_U1}', 'solo', 'mock',     '{_Q2}', '2026-12-05');
    -- Manual entries carry no source_id and are never duplicates of each other.
    insert into public.mistake_entries (user_id, question_text) values ('{_U1}', 'manual a'), ('{_U1}', 'manual b');

    insert into public.revision_items (user_id, source_kind, source_id, title, scheduled_for, status, created_at) values
      -- two scheduled items for the surviving mistake, one for the removed one
      ('{_U1}', 'mistake', '{_M_NEW}', 'new-older',  '2026-12-11', 'scheduled', '2026-12-10'),
      ('{_U1}', 'mistake', '{_M_NEW}', 'new-newest', '2026-12-12', 'scheduled', '2026-12-12'),
      ('{_U1}', 'mistake', '{_M_OLD}', 'from-old',   '2026-12-02', 'scheduled', '2026-12-01'),
      ('{_U1}', 'mistake', '{_M_OLD}', 'old-done',   '2026-12-02', 'completed', '2026-12-01'),
      ('{_U1}', 'mistake', '{_M_SOLO}', 'solo',      '2026-12-06', 'scheduled', '2026-12-05'),
      -- same source_id under another kind is not a mistake item
      ('{_U1}', 'topic',   '{_M_NEW}', 'topic-a',    '2026-12-11', 'scheduled', '2026-12-10'),
      ('{_U1}', 'topic',   '{_M_NEW}', 'topic-b',    '2026-12-11', 'scheduled', '2026-12-10');
    """)
    _NOTICES.append(_apply())
    _NOTICES.append(_apply())  # idempotent
    yield
    _psql(_TEARDOWN)


def test_first_run_reports_the_duplicates_and_second_run_finds_none():
    first, second = _NOTICES
    assert "removed 1 duplicate mistake_entries row(s)" in first
    assert "cancelled 2 duplicate scheduled revision_items row(s)" in first
    assert "removed 0 duplicate mistake_entries row(s)" in second
    assert "cancelled 0 duplicate scheduled revision_items row(s)" in second


def test_newest_mistake_of_a_group_is_kept():
    ids = _psql(f"select id from public.mistake_entries where user_id='{_U1}' and source_kind='mock' "
                f"and source_id='{_Q1}'")
    assert ids == _M_NEW
    # other user / other kind / other question / manual rows are untouched
    assert _psql("select count(*) from public.mistake_entries") == "6"


def test_revision_items_of_the_removed_mistake_are_repointed():
    assert _psql(f"select count(*) from public.revision_items where source_id='{_M_OLD}'") == "0"
    assert _psql(f"select status from public.revision_items where title='old-done'") == "completed"


def test_only_the_newest_scheduled_item_per_mistake_survives():
    rows = _psql(f"select title || ':' || status from public.revision_items "
                 f"where source_kind='mistake' and source_id='{_M_NEW}' order by title")
    assert rows.splitlines() == [
        "from-old:cancelled", "new-newest:scheduled", "new-older:cancelled", "old-done:completed"]
    assert _psql("select status from public.revision_items where title='solo'") == "scheduled"
    assert _psql("select count(*) from public.revision_items where source_kind='topic' and status='scheduled'") == "2"
    assert _psql("select count(*) from public.revision_items") == "7"  # nothing deleted


def test_new_columns_have_their_defaults():
    assert _psql(f"select seen_count || ':' || coalesce(last_seen_at::text,'-') || ':' || "
                 f"coalesce(last_attempt_id::text,'-') from public.mistake_entries where id='{_M_SOLO}'") == "1:-:-"


def test_unique_mistake_per_user_kind_and_question():
    err = _psql(f"insert into public.mistake_entries (user_id, question_text, source_kind, source_id) "
                f"values ('{_U1}', 'again', 'mock', '{_Q2}')", ok=False)
    assert "mistake_entries_user_source_uidx" in err
    # manual rows (no source_id) never collide
    _psql(f"insert into public.mistake_entries (user_id, question_text) values ('{_U1}', 'manual c')")
    _psql(f"delete from public.mistake_entries where question_text='manual c'")


def test_one_scheduled_revision_item_per_mistake():
    err = _psql(f"insert into public.revision_items (user_id, source_kind, source_id, title, scheduled_for) "
                f"values ('{_U1}', 'mistake', '{_M_SOLO}', 'dup', '2026-12-30')", ok=False)
    assert "revision_items_scheduled_mistake_uidx" in err
    # completing the scheduled item frees the slot for the next one (SM-2 flow)
    _psql(f"""
      update public.revision_items set status='completed' where title='solo';
      insert into public.revision_items (user_id, source_kind, source_id, title, scheduled_for)
        values ('{_U1}', 'mistake', '{_M_SOLO}', 'solo-next', '2026-12-30');
      delete from public.revision_items where title='solo-next';
      update public.revision_items set status='scheduled' where title='solo';
    """)
