-- Migration 316: SEC-FIX-1b — drop the anon-readable mock_question_bank read
-- policy that migration 313 re-created.
--
-- DATABASE POLICY ONLY. One policy is dropped. No table, view, function, grant
-- or row changes, and RLS stays ENABLED on mock_question_bank (the ENABLE in
-- 313 is correct and is kept).
--
-- Why:
--   * Migration 311 (SEC-FIX-1, section S4) dropped
--     mock_question_bank_read_verified so that the anon key, which ships in the
--     frontend, cannot read the question corpus through PostgREST.
--   * Migration 313 then created mock_question_bank_read_reviewed
--     FOR SELECT USING (reviewer_status in ('verified','live')) with NO TO
--     clause. Production applied 308-313 in one push, so the regression landed
--     in the same deploy as the fix: anon could again read every verified/live
--     row, correct_option_id included (the answer key).
--   * Production was contained by hand on 2026-12-03 (SEC-CONTAIN-1: the
--     operator dropped the policy). This migration codifies that drop so every
--     other environment, and any rebuild from this directory, converges on it.
--
-- The role-less-policy pitfall: CREATE POLICY without a TO clause applies to
-- role PUBLIC, i.e. every role, anon included. 313's header says "visible to
-- authenticated clients", but the statement it ran grants the read to anon as
-- well. A policy on a backend-owned table must always name its roles, and on
-- this table no client role should be named at all.
--
-- No client path needs the policy: the frontend uses Supabase for auth only,
-- the backend reads on the service role (which bypasses RLS), and
-- get_supabase_public() has no callers.
--
-- mock_question_bank_admin_all (migration 136) is left unchanged. It is also
-- role-less, but its predicate admits only a service_role or admin JWT.
--
-- Ordering: 314 (ELIG-FIX-0) and 315 (ELIG-1) are reserved; this file is
-- applied after them. Migration 313 is immutable and is not edited.
--
-- Guarded on to_regclass() in the manner of 311, so this is a correct no-op on
-- a database without the table. Idempotent: a second run finds nothing to drop
-- and the self-check passes again.

BEGIN;

-- ── S1. Drop the policy 313 re-created ───────────────────────────────────────
DO $$
BEGIN
  IF to_regclass('public.mock_question_bank') IS NOT NULL THEN
    DROP POLICY IF EXISTS mock_question_bank_read_reviewed ON public.mock_question_bank;
  END IF;
END $$;

-- ── S2. Self-check ───────────────────────────────────────────────────────────
-- No policy other than mock_question_bank_admin_all may give public, anon or
-- authenticated a read (SELECT or ALL) on the table, whatever it is called. A
-- miss raises, which aborts the transaction and leaves the database as it was;
-- the message lists the offenders so a follow-up can drop them by name.
DO $$
DECLARE
  v_found text;
BEGIN
  SELECT string_agg(
           format('%s.%s (%s -> %s)', p.tablename, p.policyname, p.cmd, p.roles::text),
           '; ' ORDER BY p.policyname)
    INTO v_found
    FROM pg_policies p
   WHERE p.schemaname = 'public'
     AND p.tablename = 'mock_question_bank'
     AND p.policyname <> 'mock_question_bank_admin_all'
     AND p.cmd IN ('SELECT', 'ALL')
     AND p.roles && ARRAY['public', 'anon', 'authenticated']::name[];
  IF v_found IS NOT NULL THEN
    RAISE EXCEPTION 'sec-fix-1b self-check: client-readable policies remain on mock_question_bank: %', v_found;
  END IF;

  RAISE NOTICE 'sec-fix-1b self-check: passed';
END $$;

COMMIT;
