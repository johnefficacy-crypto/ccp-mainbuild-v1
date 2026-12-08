-- 333_trend_1_mock_tests_mode.sql — TREND-1
--
-- mock_tests.mode (text, nullable): the generated-mock mode of a platform
-- attempt's compat row — full | short | topic | adaptive. Written by the
-- compat-row builder in app/study_os/mock_engine.py from the attempt's
-- template_snapshot. Score-trend readers (planner drift trigger, weekly review
-- trend, trend endpoints) read full mocks only, through
-- app/study_os/mock_trend_mode.effective_mode, which derives the mode for NULL
-- rows from the linked attempt's blueprint source.
--
-- No backfill: existing rows stay NULL. RLS policies and grants on mock_tests
-- are untouched (a new column inherits the table's).
--
-- Idempotent: add column if not exists; the CHECK is added only when absent.

alter table public.mock_tests
  add column if not exists mode text null;

do $$
begin
  if not exists (
    select 1 from pg_constraint
    where conname = 'mock_tests_mode_check'
      and conrelid = 'public.mock_tests'::regclass
  ) then
    alter table public.mock_tests
      add constraint mock_tests_mode_check
      check (mode in ('full', 'short', 'topic', 'adaptive') or mode is null);
  end if;
end $$;

comment on column public.mock_tests.mode is
  'TREND-1: generated-mock mode of the attempt behind this row (full | short | topic | adaptive). NULL for manual logs and rows before migration 333; readers resolve NULL via mock_trend_mode.effective_mode.';

-- Reload PostgREST schema cache so the new column is visible immediately.
select pg_notify('pgrst', 'reload schema');
