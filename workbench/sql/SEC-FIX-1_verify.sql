-- SEC-FIX-1 — operator verification for migration 311_sec_fix_1_client_lockdown.sql
-- and 316_sec_fix_1b_mock_question_read_policies.sql (SEC-FIX-1b, Query 3).
--
-- RUN EACH QUERY SEPARATELY. The Supabase SQL editor shows only the last result
-- of a multi-statement run, so pasting this whole file shows you query 6 and
-- nothing else. Select one query at a time and run it.
--
-- Read-only: catalog SELECTs only. No BEGIN/ROLLBACK wrapper is needed because
-- nothing here reads through RLS — these query pg_policies / pg_class directly.
--
-- Queries 1–5 each return ONE row: (check_name, pass, detail).
--   pass = true  -> the check holds.
--   pass = false -> `detail` names what is still wrong.
-- An object that does not exist on this database passes its check.
-- Query 6 lists what remains, for the evidence record.


-- ── Query 1 ── no client write policy on the 11 tables ───────────────────────
SELECT
  'no_client_write_policies_on_11_tables' AS check_name,
  count(*) = 0 AS pass,
  coalesce(
    string_agg(format('%s.%s (%s -> %s)', tablename, policyname, cmd, roles::text),
               '; ' ORDER BY tablename, policyname),
    'none') AS detail
FROM pg_policies
WHERE schemaname = 'public'
  AND tablename IN (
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
    'mentor_session_feedback')
  AND cmd IN ('INSERT', 'UPDATE', 'DELETE', 'ALL')
  AND roles <> '{service_role}'::name[];


-- ── Query 2 ── crv_public_read is gone ───────────────────────────────────────
SELECT
  'crv_public_read_absent' AS check_name,
  count(*) = 0 AS pass,
  coalesce(string_agg(format('%s.%s', tablename, policyname), '; '), 'none') AS detail
FROM pg_policies
WHERE schemaname = 'public'
  AND tablename = 'community_resource_votes'
  AND policyname = 'crv_public_read';


-- ── Query 3 ── no client-readable policy on the mock question tables ─────────
-- Covers mock_question_bank and mock_question_options, by effect, not by name:
-- migration 313 re-created the bank read under a different policy name
-- (mock_question_bank_read_reviewed, no TO clause, so role PUBLIC) and the old
-- name-only check still passed. Migration 316 (SEC-FIX-1b) drops it, and drops
-- mock_question_options_read (migration 135; absent on production, present on
-- any database built from the migrations directory before 316).
-- mock_question_bank_admin_all is the one allowed policy; mock_question_options
-- has no exemption. A policy with no TO clause shows roles = {public}.
SELECT
  'mock_question_tables_no_client_read_policy' AS check_name,
  count(*) = 0 AS pass,
  coalesce(
    string_agg(format('%s.%s (%s -> %s)', tablename, policyname, cmd, roles::text),
               '; ' ORDER BY tablename, policyname),
    'none') AS detail
FROM pg_policies
WHERE schemaname = 'public'
  AND (   (tablename = 'mock_question_bank'
           AND policyname <> 'mock_question_bank_admin_all')
       OR tablename = 'mock_question_options')
  AND cmd IN ('SELECT', 'ALL')
  AND roles && ARRAY['public', 'anon', 'authenticated']::name[];


-- ── Query 4 ── crv_owner_select exists (when the table does) ─────────────────
SELECT
  'crv_owner_select_present' AS check_name,
  (to_regclass('public.community_resource_votes') IS NULL
   OR EXISTS (
     SELECT 1 FROM pg_policies
     WHERE schemaname = 'public'
       AND tablename = 'community_resource_votes'
       AND policyname = 'crv_owner_select'
       AND cmd = 'SELECT'
       AND roles = '{authenticated}'::name[])) AS pass,
  coalesce(
    (SELECT format('%s -> %s using %s', cmd, roles::text, qual)
       FROM pg_policies
      WHERE schemaname = 'public'
        AND tablename = 'community_resource_votes'
        AND policyname = 'crv_owner_select'),
    CASE WHEN to_regclass('public.community_resource_votes') IS NULL
         THEN 'table absent' ELSE 'policy missing' END) AS detail;


-- ── Query 5 ── anon/authenticated hold no privilege on the four views ────────
SELECT
  'no_client_privileges_on_definer_views' AS check_name,
  count(*) = 0 AS pass,
  coalesce(
    string_agg(format('%s on %s for %s', pr.priv, c.relname, r.rolname),
               '; ' ORDER BY c.relname, r.rolname, pr.priv),
    'none') AS detail
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
CROSS JOIN (VALUES ('anon'), ('authenticated')) AS r(rolname)
CROSS JOIN (VALUES ('SELECT'), ('INSERT'), ('UPDATE'), ('DELETE')) AS pr(priv)
WHERE n.nspname = 'public'
  AND c.relname IN (
    'v_notification_feed',
    'kpi_latest_v',
    'v_admin_queue_review',
    'admin_courses_needing_delivery_review')
  AND has_table_privilege(r.rolname, c.oid, pr.priv);


-- ── Query 6 ── every policy remaining on the 11 tables + mock question tables ─
SELECT tablename, policyname, cmd, roles, permissive, qual, with_check
FROM pg_policies
WHERE schemaname = 'public'
  AND tablename IN (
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
    'mentor_session_feedback',
    'mock_question_bank',
    'mock_question_options')
ORDER BY tablename, cmd, policyname;
