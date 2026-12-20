-- Migration 354: REV-LOOP-1 — wrong mock / practice answers feed the mistake
-- book and the revision queue.
--
-- What:
--   * mistake_entries: seen_count, last_seen_at, last_attempt_id — how often
--     and when a question was last got wrong, and by which attempt (makes a
--     re-submit of the same attempt a no-op).
--   * One mistake per (user_id, source_kind, source_id): unique index.
--   * Never two scheduled revision items for one mistake: partial unique
--     index on revision_items (source_id).
--
-- Existing duplicates are resolved before each index is built and the count is
-- reported with RAISE NOTICE:
--   * mistake_entries: the newest row of a group is kept; revision items of
--     the removed rows are re-pointed to it first; the older rows are deleted.
--   * revision_items: the newest scheduled item of a mistake is kept; the
--     older ones are set to 'cancelled' (no row is deleted).
--
-- Rows with source_id NULL (manual entries) are never touched: NULLs are
-- distinct in a unique index.
--
-- No policy changes: both tables keep the owner-SELECT + service-role-ALL
-- policies of migrations 092/093/337; every write is FastAPI on the service
-- role (SEC-FIX-1).
--
-- Idempotent: ADD COLUMN IF NOT EXISTS, CREATE INDEX IF NOT EXISTS, and the
-- cleanup finds nothing on a second run.

begin;

alter table public.mistake_entries
  add column if not exists seen_count integer not null default 1,
  add column if not exists last_seen_at timestamptz,
  add column if not exists last_attempt_id uuid;

-- ── mistake_entries: keep the newest of each (user, source_kind, source_id) ──
do $$
declare
  n_dupes integer;
begin
  create temporary table _rev_loop_1_mistake_dupes on commit drop as
  select id, keep_id
  from (
    select id,
           first_value(id) over w as keep_id,
           row_number() over w as rn
    from public.mistake_entries
    where source_id is not null
    window w as (
      partition by user_id, source_kind, source_id
      order by created_at desc, id desc
    )
  ) ranked
  where rn > 1;

  select count(*) into n_dupes from _rev_loop_1_mistake_dupes;

  update public.revision_items ri
     set source_id = d.keep_id
    from _rev_loop_1_mistake_dupes d
   where ri.source_kind = 'mistake'
     and ri.source_id = d.id;

  delete from public.mistake_entries m
   using _rev_loop_1_mistake_dupes d
   where m.id = d.id;

  raise notice 'REV-LOOP-1: removed % duplicate mistake_entries row(s)', n_dupes;
end $$;

create unique index if not exists mistake_entries_user_source_uidx
  on public.mistake_entries (user_id, source_kind, source_id);

-- ── revision_items: keep the newest scheduled item of each mistake ───────────
do $$
declare
  n_dupes integer;
begin
  with ranked as (
    select id,
           row_number() over (
             partition by source_id
             order by created_at desc, id desc
           ) as rn
    from public.revision_items
    where source_kind = 'mistake'
      and status = 'scheduled'
      and source_id is not null
  ),
  cancelled as (
    update public.revision_items ri
       set status = 'cancelled',
           updated_at = now()
      from ranked
     where ri.id = ranked.id
       and ranked.rn > 1
    returning ri.id
  )
  select count(*) into n_dupes from cancelled;

  raise notice 'REV-LOOP-1: cancelled % duplicate scheduled revision_items row(s)', n_dupes;
end $$;

create unique index if not exists revision_items_scheduled_mistake_uidx
  on public.revision_items (source_id)
  where source_kind = 'mistake' and status = 'scheduled';

commit;

notify pgrst, 'reload schema';
