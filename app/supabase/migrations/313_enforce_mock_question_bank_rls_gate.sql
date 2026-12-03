-- =============================================================================
-- 313_enforce_mock_question_bank_rls_gate.sql
-- Ensures the mock_question_bank RLS live-mock gate is active.
--
-- Migrations 156–159 attempted CREATE POLICY but the policy is absent in
-- some environments because ALTER TABLE ... ENABLE ROW LEVEL SECURITY (from
-- 135_mock_engine_core.sql) did not run, so CREATE POLICY silently failed.
--
-- This migration:
--   1. Enables RLS on mock_question_bank (idempotent — no-op if already on).
--   2. Drops and recreates the read gate so only reviewer_status IN
--      ('verified','live') rows are visible to authenticated clients.
--
-- The predicate uses text literals so it works whether reviewer_status is
-- typed as the mock_reviewer_status enum or as plain text.
-- =============================================================================

alter table public.mock_question_bank enable row level security;

drop policy if exists "mock_question_bank_read_reviewed" on public.mock_question_bank;

create policy "mock_question_bank_read_reviewed"
  on public.mock_question_bank for select
  using (reviewer_status::text in ('verified', 'live'));

notify pgrst, 'reload schema';
