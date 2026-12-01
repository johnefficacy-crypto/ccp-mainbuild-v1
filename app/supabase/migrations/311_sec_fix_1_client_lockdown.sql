-- Migration 311: SEC-FIX-1 — remove direct client writes and leaky reads (RLS).
--
-- DATABASE POLICY ONLY. No table, view, function or row is created, altered or
-- removed here; only policies and grants change.
--
-- Why (verified on production 2026-12-01, evidence in
-- workbench/investigations/LPC-1_live_checks.md):
--   * Every public table has RLS enabled and the FastAPI backend uses the
--     service role, which bypasses RLS. The anon key ships in the frontend, so
--     any client can call PostgREST directly and RLS is the only barrier there.
--   * Several policies let a client write rows the backend is supposed to own:
--     self-join a group as owner, forge an accepted partner request, forge
--     trap-drill attempts, self-attest a mock score, un-freeze a group an admin
--     froze. Four security-definer views and one read policy expose data to anon.
--
-- Locked principle: the client never writes to these tables directly and reads
-- only its own rows. All writes go through FastAPI on the service role.
--
-- Sections:
--   S1  drop every client write policy on the 11 tables below
--   S2  community_resource_votes: world-readable read policy -> owner-only read
--   S3  revoke anon/authenticated access to four security-definer views
--   S4  drop the anon-readable policy on mock_question_bank
--   S6  self-check; raises and rolls the whole migration back on any miss
-- (S5, the is_admin(uuid) EXECUTE revoke, is deferred to SEC-FIX-2: 18 policies
--  still call is_admin() for role PUBLIC and must be re-scoped first.)
--
-- SELECT-only policies and service_role policies are left untouched.
--
-- Production also carries objects created by migrations_legacy/, and a database
-- built from this directory alone may lack some of them. Every statement is
-- therefore guarded on to_regclass(), in the manner of migration 274, so this is
-- a correct no-op for any table or view that is absent. Idempotent: a second
-- run finds nothing to drop, an existing crv_owner_select, and nothing to revoke.

BEGIN;

-- ── S1. Client write policies on the 11 tables ───────────────────────────────
DO $$
BEGIN
  IF to_regclass('public.study_group_members') IS NOT NULL THEN
    DROP POLICY IF EXISTS sgm_self_join ON public.study_group_members;
  END IF;

  IF to_regclass('public.accountability_group_members') IS NOT NULL THEN
    DROP POLICY IF EXISTS agm_self_join ON public.accountability_group_members;
  END IF;

  IF to_regclass('public.accountability_partner_requests') IS NOT NULL THEN
    DROP POLICY IF EXISTS apr_requester_write ON public.accountability_partner_requests;
    DROP POLICY IF EXISTS apr_recipient_update ON public.accountability_partner_requests;
  END IF;

  IF to_regclass('public.study_groups') IS NOT NULL THEN
    DROP POLICY IF EXISTS sg_creator_write ON public.study_groups;
    DROP POLICY IF EXISTS sg_creator_update ON public.study_groups;
  END IF;

  IF to_regclass('public.user_trap_drill_attempts') IS NOT NULL THEN
    DROP POLICY IF EXISTS user_trap_drill_attempts_insert_own ON public.user_trap_drill_attempts;
  END IF;

  IF to_regclass('public.mock_score_verification') IS NOT NULL THEN
    DROP POLICY IF EXISTS msv_owner_insert ON public.mock_score_verification;
  END IF;

  IF to_regclass('public.descriptive_attempts') IS NOT NULL THEN
    DROP POLICY IF EXISTS descriptive_attempts_owner_insert ON public.descriptive_attempts;
    DROP POLICY IF EXISTS descriptive_attempts_owner_update ON public.descriptive_attempts;
    DROP POLICY IF EXISTS descriptive_attempts_owner_delete ON public.descriptive_attempts;
  END IF;

  IF to_regclass('public.descriptive_attempt_pages') IS NOT NULL THEN
    DROP POLICY IF EXISTS descriptive_attempt_pages_owner_insert ON public.descriptive_attempt_pages;
    DROP POLICY IF EXISTS descriptive_attempt_pages_owner_delete ON public.descriptive_attempt_pages;
  END IF;

  IF to_regclass('public.community_resource_votes') IS NOT NULL THEN
    -- FOR ALL, so this also carried the owner's read. S2 restores that read.
    DROP POLICY IF EXISTS crv_owner_manage ON public.community_resource_votes;
  END IF;

  IF to_regclass('public.community_resource_reports') IS NOT NULL THEN
    DROP POLICY IF EXISTS crr_reporter_insert ON public.community_resource_reports;
  END IF;

  IF to_regclass('public.mentor_session_feedback') IS NOT NULL THEN
    DROP POLICY IF EXISTS msf_mentor_insert ON public.mentor_session_feedback;
  END IF;
END $$;

-- ── S2. community_resource_votes: owner-only read ────────────────────────────
-- crv_public_read exposed every vote row, user_id included, to anon.
DO $$
BEGIN
  IF to_regclass('public.community_resource_votes') IS NULL THEN
    RAISE NOTICE 'sec-fix-1: community_resource_votes absent; S2 skipped';
    RETURN;
  END IF;

  DROP POLICY IF EXISTS crv_public_read ON public.community_resource_votes;

  IF NOT EXISTS (
    SELECT 1 FROM pg_policies
    WHERE schemaname = 'public'
      AND tablename = 'community_resource_votes'
      AND policyname = 'crv_owner_select'
  ) THEN
    CREATE POLICY crv_owner_select ON public.community_resource_votes
      FOR SELECT TO authenticated USING (auth.uid() = user_id);
  END IF;
END $$;

-- ── S3. Security-definer views: no anon/authenticated access ─────────────────
-- These run with their owner's rights (security_invoker = false), so a grant to
-- anon reads straight past RLS on the underlying tables. The views themselves
-- and their security_invoker setting are left exactly as they are; the service
-- role keeps its access.
DO $$
BEGIN
  IF to_regclass('public.v_notification_feed') IS NOT NULL THEN
    REVOKE ALL ON public.v_notification_feed FROM anon, authenticated;
  END IF;

  IF to_regclass('public.kpi_latest_v') IS NOT NULL THEN
    REVOKE ALL ON public.kpi_latest_v FROM anon, authenticated;
  END IF;

  IF to_regclass('public.v_admin_queue_review') IS NOT NULL THEN
    REVOKE ALL ON public.v_admin_queue_review FROM anon, authenticated;
  END IF;

  IF to_regclass('public.admin_courses_needing_delivery_review') IS NOT NULL THEN
    REVOKE ALL ON public.admin_courses_needing_delivery_review FROM anon, authenticated;
  END IF;
END $$;

-- ── S4. mock_question_bank: no anon read of the question corpus ──────────────
-- mock_question_bank_admin_all is left unchanged.
DO $$
BEGIN
  IF to_regclass('public.mock_question_bank') IS NOT NULL THEN
    DROP POLICY IF EXISTS mock_question_bank_read_verified ON public.mock_question_bank;
  END IF;
END $$;

-- ── S6. Self-check ───────────────────────────────────────────────────────────
-- Any miss raises, which aborts the transaction and leaves the database exactly
-- as it was. A production-only policy this file does not name is the expected
-- way to land here: the message lists it so a follow-up can drop it by name.
DO $$
DECLARE
  v_tables constant text[] := ARRAY[
    'study_group_members',
    'accountability_group_members',
    'accountability_partner_requests',
    'study_groups',
    'user_trap_drill_attempts',
    'mock_score_verification',
    'descriptive_attempts',
    'descriptive_attempt_pages',
    'community_resource_votes',
    'community_resource_reports',
    'mentor_session_feedback'
  ];
  v_views constant text[] := ARRAY[
    'v_notification_feed',
    'kpi_latest_v',
    'v_admin_queue_review',
    'admin_courses_needing_delivery_review'
  ];
  v_found text;
BEGIN
  -- 1. No write policy for any role other than service_role on the 11 tables.
  SELECT string_agg(
           format('%s.%s (%s -> %s)', p.tablename, p.policyname, p.cmd, p.roles::text),
           '; ' ORDER BY p.tablename, p.policyname)
    INTO v_found
    FROM pg_policies p
   WHERE p.schemaname = 'public'
     AND p.tablename = ANY (v_tables)
     AND p.cmd IN ('INSERT', 'UPDATE', 'DELETE', 'ALL')
     AND p.roles <> '{service_role}'::name[];
  IF v_found IS NOT NULL THEN
    RAISE EXCEPTION 'sec-fix-1 self-check: client write policies remain: %', v_found;
  END IF;

  -- 2. The two leaky read policies are gone.
  SELECT string_agg(format('%s.%s', p.tablename, p.policyname), '; '
                    ORDER BY p.tablename, p.policyname)
    INTO v_found
    FROM pg_policies p
   WHERE p.schemaname = 'public'
     AND (   (p.tablename = 'community_resource_votes' AND p.policyname = 'crv_public_read')
          OR (p.tablename = 'mock_question_bank' AND p.policyname = 'mock_question_bank_read_verified'));
  IF v_found IS NOT NULL THEN
    RAISE EXCEPTION 'sec-fix-1 self-check: leaky read policies remain: %', v_found;
  END IF;

  -- 3. The owner read on votes exists wherever the table does.
  IF to_regclass('public.community_resource_votes') IS NOT NULL
     AND NOT EXISTS (
       SELECT 1 FROM pg_policies
       WHERE schemaname = 'public'
         AND tablename = 'community_resource_votes'
         AND policyname = 'crv_owner_select'
     ) THEN
    RAISE EXCEPTION 'sec-fix-1 self-check: crv_owner_select missing on community_resource_votes';
  END IF;

  -- 4. anon and authenticated hold no privilege on the four views. Resolved by
  --    oid from pg_class, so an absent view is skipped rather than an error.
  SELECT string_agg(format('%s on %s for %s', pr.priv, c.relname, r.rolname), '; '
                    ORDER BY c.relname, r.rolname, pr.priv)
    INTO v_found
    FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
    CROSS JOIN (VALUES ('anon'), ('authenticated')) AS r(rolname)
    CROSS JOIN (VALUES ('SELECT'), ('INSERT'), ('UPDATE'), ('DELETE')) AS pr(priv)
   WHERE n.nspname = 'public'
     AND c.relname = ANY (v_views)
     AND has_table_privilege(r.rolname, c.oid, pr.priv);
  IF v_found IS NOT NULL THEN
    RAISE EXCEPTION 'sec-fix-1 self-check: view privileges remain: %', v_found;
  END IF;

  RAISE NOTICE 'sec-fix-1 self-check: passed';
END $$;

COMMIT;
