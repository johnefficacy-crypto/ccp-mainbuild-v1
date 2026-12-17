-- Migration 344: SEC-FIX-1d — close client write policies on mock_attempts and
-- mock_attempt_responses, codifying the live owner-SELECT state (RLS).
--
-- DATABASE POLICY ONLY. No table, view, function, grant or row is created,
-- altered or removed here; only policies change (plus an idempotent
-- ENABLE ROW LEVEL SECURITY on two tables that already have it).
--
-- Principle: SEC-FIX-1 (migration 311) — clients read only their own rows and
-- every write goes through FastAPI on the service role.
--
-- Why:
--   * Migration 135 created mock_attempts_user_own and
--     mock_attempt_responses_user_own FOR ALL, role PUBLIC, with no WITH CHECK.
--     On any database built from this directory (fresh, CI, local, branch) a
--     client holding the anon key and a user JWT can update its own attempt
--     (status, score, expires_at) and response rows (selected_option_id,
--     is_correct) directly through PostgREST, bypassing FastAPI.
--   * Production does not have them. The LPC-1 pg_policies census (2026-12-01,
--     workbench/investigations/LPC-1_live_checks.md) found only
--     mock_attempts_owner_select and mock_attempt_responses_owner_select, both
--     SELECT for {authenticated}. Neither exists in any migration here.
--   * Prerequisite for IPL-2, which adds server-owned lock columns
--     (checked_at, assisted) to mock_attempt_responses: they must not be
--     client-writable on any database.
--
-- Each FOR ALL policy is replaced by the production owner-SELECT policy, same
-- name and same predicate. All writers already use the service role
-- (get_supabase_admin(), which bypasses RLS), so no application path loses
-- access:
--   mock_attempts           study_os/mock_engine.py (start_attempt insert,
--                           enter_section, timing blocks, submit, sweeper),
--                           SQL function start_attempt_from_blueprint (179)
--   mock_attempt_responses  study_os/mock_engine.py (start_attempt insert,
--                           save_answer, submit grading),
--                           start_attempt_from_blueprint (179)
-- The frontend has no direct Supabase table access (app/frontend/src).
--
-- Deliberately untouched:
--   * Table grants. anon/authenticated still hold the Supabase-default grants;
--     RLS default-deny neutralises them. Revoking them is the SEC-FIX-1
--     schema-wide grant-revoke follow-up.
--   * The admin branch of each predicate (app_metadata role admin/super_admin)
--     is kept for SELECT, exactly as production has it.
--   * Every policy on any other table.
--
-- Idempotent: every DROP is IF EXISTS and every CREATE is preceded by its DROP.

BEGIN;

-- ── mock_attempts: FOR ALL owner -> owner SELECT ─────────────────────────────
ALTER TABLE public.mock_attempts ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS mock_attempts_user_own ON public.mock_attempts;
DROP POLICY IF EXISTS mock_attempts_owner_select ON public.mock_attempts;
CREATE POLICY mock_attempts_owner_select ON public.mock_attempts
  FOR SELECT TO authenticated
  USING (
    user_id = auth.uid()
    OR (auth.jwt() -> 'app_metadata' ->> 'role') IN ('admin', 'super_admin')
  );

-- ── mock_attempt_responses: FOR ALL owner -> owner SELECT ────────────────────
ALTER TABLE public.mock_attempt_responses ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS mock_attempt_responses_user_own ON public.mock_attempt_responses;
DROP POLICY IF EXISTS mock_attempt_responses_owner_select ON public.mock_attempt_responses;
CREATE POLICY mock_attempt_responses_owner_select ON public.mock_attempt_responses
  FOR SELECT TO authenticated
  USING (
    attempt_id IN (
      SELECT id FROM public.mock_attempts
       WHERE user_id = auth.uid()
    )
    OR (auth.jwt() -> 'app_metadata' ->> 'role') IN ('admin', 'super_admin')
  );

-- ── Self-check ───────────────────────────────────────────────────────────────
-- Any miss raises, which aborts the transaction and leaves the database exactly
-- as it was. A production-only write policy this file does not name is the
-- expected way to land here: the message lists it so a follow-up can drop it.
DO $$
DECLARE
  v_found text;
BEGIN
  SELECT string_agg(
           format('%s.%s (%s -> %s)', p.tablename, p.policyname, p.cmd, p.roles::text),
           '; ' ORDER BY p.tablename, p.policyname)
    INTO v_found
    FROM pg_policies p
   WHERE p.schemaname = 'public'
     AND p.tablename IN ('mock_attempts', 'mock_attempt_responses')
     AND p.cmd IN ('INSERT', 'UPDATE', 'DELETE', 'ALL')
     AND p.roles && ARRAY['public', 'anon', 'authenticated']::name[];
  IF v_found IS NOT NULL THEN
    RAISE EXCEPTION 'sec-fix-1d self-check: client write policies remain: %', v_found;
  END IF;

  RAISE NOTICE 'sec-fix-1d self-check: passed';
END $$;

COMMIT;
