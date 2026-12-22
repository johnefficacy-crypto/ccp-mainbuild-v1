"""COMM-1 — migration 354 against a real Postgres.

Proves what the in-memory stub cannot: the migration applies (twice — it is
idempotent) over tables shaped like migrations 018 / 070 / 095, the
case-insensitive name indexes hold, the member cap is 200, and the moderation
queue accepts the two new entity types.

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

_MIGRATION = Path(__file__).parents[2] / "supabase" / "migrations" / "354_comm_1_create.sql"
_U1 = "00000000-0000-0000-0353-000000000001"
_SPACE = "00000000-0000-0000-0353-0000000000aa"
_EXAM = "00000000-0000-0000-0353-0000000000ee"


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


def _psql_file(path: Path) -> None:
    proc = subprocess.run([_PSQL, _DSN, "-v", "ON_ERROR_STOP=1", "-X", "-q", "-f", str(path)],
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr


# Stand-ins owned by this module, shaped like the tables as migrations
# 018 (channels), 070 (study_groups) and 095 (moderation_items) left them.
_TEARDOWN = """
drop table if exists public.moderation_items cascade;
drop table if exists public.study_groups cascade;
drop table if exists public.community_channels cascade;
drop table if exists public.community_spaces cascade;
drop table if exists public.profiles cascade;
drop function if exists public.tg_set_updated_at() cascade;
"""


@pytest.fixture(scope="module", autouse=True)
def _schema():
    _psql(f"""
    {_TEARDOWN}
    create table public.profiles (id uuid primary key);
    create table public.community_spaces (id uuid primary key default gen_random_uuid(), name text not null);
    create table public.community_channels (
      id uuid primary key default gen_random_uuid(),
      space_id uuid not null references public.community_spaces(id) on delete cascade,
      name text not null, slug text not null, channel_type text not null default 'discussion',
      is_active boolean not null default true,
      created_at timestamptz default now(), updated_at timestamptz default now(),
      unique (space_id, slug));
    create table public.study_groups (
      id uuid primary key default gen_random_uuid(), name text not null,
      group_type text not null default 'behavior' check (group_type in ('behavior','exam_specific')),
      exam_id uuid,
      max_members int not null default 8 check (max_members between 2 and 50),
      visibility text not null default 'private' check (visibility in ('private','invite','public')),
      created_by uuid not null references public.profiles(id),
      status text not null default 'active' check (status in ('active','archived')),
      created_at timestamptz not null default now(),
      check (group_type = 'behavior' or exam_id is not null));
    create table public.moderation_items (
      id uuid primary key default gen_random_uuid(),
      entity_type text not null check (entity_type in (
        'forum_thread','forum_post','community_resource',
        'mentor_profile','marketplace_listing','ai_response','user_profile')),
      entity_id text not null, reason text not null);
    create function public.tg_set_updated_at() returns trigger language plpgsql as
      $f$ begin new.updated_at = now(); return new; end $f$;
    -- Rows that predate the migration must survive it.
    insert into public.profiles (id) values ('{_U1}');
    insert into public.community_spaces (id, name) values ('{_SPACE}', 'UPSC');
    insert into public.community_channels (space_id, name, slug) values ('{_SPACE}', 'Seeded', 'seeded');
    insert into public.study_groups (name, created_by) values ('Seeded group', '{_U1}');
    insert into public.moderation_items (entity_type, entity_id, reason) values ('forum_post', 'p1', 'old report');
    """)
    _psql_file(_MIGRATION)
    _psql_file(_MIGRATION)  # idempotent: a second run is a no-op, not an error
    yield
    _psql(_TEARDOWN)


@pytest.fixture(autouse=True)
def _clean():
    _psql("""
    delete from public.community_channels where slug <> 'seeded';
    delete from public.study_groups where name <> 'Seeded group';
    delete from public.moderation_items where entity_id <> 'p1';
    update public.study_groups set status = 'active';
    """)


def _channel(name: str, slug: str, status: str = "active", *, ok: bool = True) -> str:
    return _psql(
        f"insert into public.community_channels (space_id, name, slug, status, created_by) "
        f"values ('{_SPACE}', '{name}', '{slug}', '{status}', '{_U1}');", ok=ok)


def _group(name: str, exam: str | None = None, *, max_members: int = 50, ok: bool = True) -> str:
    exam_sql = f"'{exam}'" if exam else "null"
    gtype = "exam_specific" if exam else "behavior"
    return _psql(
        f"insert into public.study_groups (name, exam_id, group_type, max_members, created_by) "
        f"values ('{name}', {exam_sql}, '{gtype}', {max_members}, '{_U1}');", ok=ok)


def test_existing_rows_survive_and_default_to_active():
    assert _psql("select status || '|' || coalesce(created_by::text, 'none') from public.community_channels;") == "active|none"
    assert _psql("select (updated_at is not null)::text from public.study_groups;") == "true"
    assert _psql("select count(*) from public.moderation_items;") == "1"


def test_channel_names_are_unique_per_space_ignoring_case_until_archived():
    _channel("Essay Club", "essay-club")
    assert "community_channels_space_name_ci_uidx" in _channel("  essay CLUB ", "essay-club-2", ok=False)
    # Hidden still holds the name; archived frees it.
    _psql("update public.community_channels set status = 'hidden' where slug = 'essay-club';")
    _channel("essay club", "essay-club-3", ok=False)
    _psql("update public.community_channels set status = 'archived' where slug = 'essay-club';")
    _channel("essay club", "essay-club-4")


def test_channel_status_and_description_are_checked():
    assert "community_channels_status_check" in _channel("Bad status", "bad-status", "deleted", ok=False)
    assert "community_channels_description_len_check" in _psql(
        f"insert into public.community_channels (space_id, name, slug, description) "
        f"values ('{_SPACE}', 'Wordy', 'wordy', repeat('d', 301));", ok=False)


def test_group_names_are_unique_per_exam_among_active_groups():
    _group("Polity Sprint", _EXAM)
    assert "study_groups_exam_name_ci_uidx" in _group("polity sprint", _EXAM, ok=False)
    _group("polity sprint")  # no exam: a different bucket
    assert "study_groups_exam_name_ci_uidx" in _group("POLITY SPRINT", ok=False)
    _psql(f"update public.study_groups set status = 'archived' where exam_id = '{_EXAM}';")
    _group("polity sprint", _EXAM)


def test_group_member_cap_is_200_and_description_is_capped():
    _group("Big room", max_members=200)
    assert "study_groups_max_members_check" in _group("Too big", max_members=201, ok=False)
    assert "study_groups_description_len_check" in _psql(
        "update public.study_groups set description = repeat('d', 301) where name = 'Big room';", ok=False)


def test_updating_a_group_touches_updated_at():
    _group("Clock")
    _psql("update public.study_groups set updated_at = now() - interval '1 day' where name = 'Clock';")
    # The trigger overrides whatever the statement set.
    assert _psql("select (updated_at > now() - interval '1 minute')::text from public.study_groups where name = 'Clock';") == "true"


def test_moderation_queue_accepts_channels_and_groups_only_as_new_types():
    _psql("insert into public.moderation_items (entity_type, entity_id, reason) values "
          "('community_channel', 'c1', 'spam'), ('study_group', 'g1', 'spam');")
    assert "moderation_items_entity_type_check" in _psql(
        "insert into public.moderation_items (entity_type, entity_id, reason) values ('study_room', 'r1', 'spam');", ok=False)


def test_channels_have_rls_on_and_no_client_policy():
    assert _psql("select relrowsecurity::text from pg_class where oid = 'public.community_channels'::regclass;") == "true"
    assert _psql("select count(*) from pg_policies where schemaname = 'public' and tablename = 'community_channels';") == "0"
