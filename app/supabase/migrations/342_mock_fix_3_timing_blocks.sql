-- 342_mock_fix_3_timing_blocks.sql
--
-- MOCK-FIX-3 — locked timing blocks for generated mocks (D4, MF3-a..d).
--
-- Applied version = MAX(filesystem)+1 at authoring (341_notes_2_card_link_section_key).
-- Reconcile against the deployed state with:
--   SELECT MAX(version) FROM schema_migrations;
-- before applying to any environment. Migrations are immutable once merged.
--
-- WHAT THIS ADDS
-- --------------
-- A. exam_phases.section_timing text NOT NULL DEFAULT 'composite',
--    CHECK (section_timing in ('composite','sectional')).
--    MF3-d: locks come from this explicit flag, never from per-section
--    durations (SSC CGL Tier I stores 15 min per section but is one composite
--    sitting). Every existing phase becomes 'composite', so no live exam changes
--    behaviour. Setting a phase to 'sectional' is pattern-data work, not here.
--    Paper blocks (PAPER-TIME-1, migration 333) need no flag: a paper is always
--    locked at its boundary.
--
-- B. mock_attempts.current_block_index int NOT NULL DEFAULT 0 and
--    mock_attempts.block_state jsonb (nullable).
--    Server-side runtime of a locked attempt's timing blocks. The block PLAN is
--    frozen into template_snapshot.timing_blocks at start (next to the D5
--    question snapshot) and never recomputed. block_state holds, per block,
--    {block_index, entered_at, closed_at, close_reason ∈ expired|advanced|submitted}.
--    current_block_index is the compare-and-set key every advance / expiry
--    write filters on (one past the last block = every block closed), so two
--    tabs, or an advance racing an expiry, can never both move the attempt.
--    A NULL block_state means "block 0 entered at started_at, nothing closed",
--    so start_attempt_from_blueprint (179) needs no change.
--
-- WHAT DOES NOT CHANGE
-- --------------------
-- No RLS policy, grant or function changes. mock_attempts keeps RLS on and its
-- existing policies; every write to the new columns goes through FastAPI on the
-- service role. No new table.

begin;

alter table public.exam_phases
  add column if not exists section_timing text not null default 'composite';

do $$
begin
  if not exists (
    select 1 from pg_constraint
     where conrelid = 'public.exam_phases'::regclass
       and conname = 'exam_phases_section_timing_check'
  ) then
    alter table public.exam_phases
      add constraint exam_phases_section_timing_check
      check (section_timing in ('composite', 'sectional'));
  end if;
end $$;

comment on column public.exam_phases.section_timing is
  'MOCK-FIX-3 MF3-d: composite (one clock, no locks) or sectional (one locked block per section). Paper blocks lock without it.';

alter table public.mock_attempts
  add column if not exists current_block_index integer not null default 0;

alter table public.mock_attempts
  add column if not exists block_state jsonb;

comment on column public.mock_attempts.current_block_index is
  'MOCK-FIX-3: the open timing block of a locked attempt; compare-and-set key for advance / expiry. One past the last block = all closed.';
comment on column public.mock_attempts.block_state is
  'MOCK-FIX-3: per-block runtime {blocks: [{block_index, entered_at, closed_at, close_reason}]}. NULL = block 0 entered at started_at.';

-- PostgREST must see the new columns: the backend reads exam_phases with
-- select(*) and turns locks on only once section_timing is present.
notify pgrst, 'reload schema';

commit;
