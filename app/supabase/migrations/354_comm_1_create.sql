-- COMM-1 — learners create channels and study groups.
--
-- Decisions locked 2026-12-20: learners may create channels inside a space and
-- study groups; names are unique per space / per exam (case-insensitive);
-- creators own what they create and may edit or archive it; admins can hide.
-- Every write goes through FastAPI on the service role (SEC-FIX-1), so this
-- migration adds no client write policy.
--
--   1. community_channels: creator, description and a lifecycle status
--      (active | archived | hidden), plus a case-insensitive unique name per
--      space among channels that are not archived.
--   2. study_groups: description, updated_at (the admin Study Groups Console
--      already reads and orders by it), the member cap raised from 50 to 200,
--      and a case-insensitive unique name per exam among active groups.
--   3. moderation_items: the report queue accepts community_channel and
--      study_group as entity types.
--
-- Idempotent: safe to run twice.

-- ── 1. community_channels ────────────────────────────────────────────────────

alter table public.community_channels
  add column if not exists created_by uuid references public.profiles(id) on delete set null,
  add column if not exists description text,
  add column if not exists status text not null default 'active';

alter table public.community_channels
  drop constraint if exists community_channels_status_check,
  drop constraint if exists community_channels_description_len_check;
alter table public.community_channels
  add constraint community_channels_status_check
    check (status in ('active', 'archived', 'hidden')),
  add constraint community_channels_description_len_check
    check (description is null or char_length(description) <= 300);

create unique index if not exists community_channels_space_name_ci_uidx
  on public.community_channels (space_id, lower(btrim(name)))
  where status <> 'archived';

create index if not exists community_channels_created_by_idx
  on public.community_channels (created_by, created_at desc)
  where created_by is not null;

-- Clients never read or write this table directly; FastAPI does, on the
-- service role. RLS on with no client policy keeps it that way.
alter table public.community_channels enable row level security;

-- ── 2. study_groups ──────────────────────────────────────────────────────────

alter table public.study_groups
  add column if not exists description text,
  add column if not exists updated_at timestamptz not null default now();

alter table public.study_groups
  drop constraint if exists study_groups_max_members_check,
  drop constraint if exists study_groups_description_len_check;
alter table public.study_groups
  add constraint study_groups_max_members_check
    check (max_members between 2 and 200),
  add constraint study_groups_description_len_check
    check (description is null or char_length(description) <= 300);

-- Groups with no exam share one bucket, so two general groups cannot share a
-- name either.
create unique index if not exists study_groups_exam_name_ci_uidx
  on public.study_groups (
    coalesce(exam_id, '00000000-0000-0000-0000-000000000000'::uuid),
    lower(btrim(name))
  )
  where status = 'active';

create index if not exists study_groups_created_by_idx
  on public.study_groups (created_by, created_at desc);

do $$
begin
  if to_regprocedure('public.tg_set_updated_at()') is not null then
    drop trigger if exists study_groups_updated_at on public.study_groups;
    create trigger study_groups_updated_at
      before update on public.study_groups
      for each row execute function public.tg_set_updated_at();
  end if;
end $$;

-- ── 3. moderation_items: two more reportable entity types ────────────────────

alter table public.moderation_items
  drop constraint if exists moderation_items_entity_type_check;
alter table public.moderation_items
  add constraint moderation_items_entity_type_check
    check (entity_type in (
      'forum_thread', 'forum_post', 'community_resource',
      'mentor_profile', 'marketplace_listing', 'ai_response', 'user_profile',
      'community_channel', 'study_group'
    ));

notify pgrst, 'reload schema';
