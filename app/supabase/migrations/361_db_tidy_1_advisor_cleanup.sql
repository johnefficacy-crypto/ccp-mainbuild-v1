-- Migration 361: DB-TIDY-1 — clear the Supabase advisor findings left before
-- launch: the last learner write policies, duplicate indexes, EXECUTE on
-- SECURITY DEFINER trigger functions, and unindexed foreign keys on learner
-- hot paths.
--
-- POLICIES, INDEXES AND FUNCTION PRIVILEGES ONLY. No table, column, function
-- body or row changes.
--
-- Source: live read-only advisor check of 2026-12-24 (project ccp-mainbuild-v1).
-- RLS was on everywhere, anon held no write grant and no bucket was public.
-- What the advisors still flagged:
--
--   1. Six learner write policies RLS-FIX-1 (359) did not drop. All three
--      tables hold a learner's own rows; every writer already uses
--      get_supabase_admin() (service role, bypasses RLS):
--        study_nudge_dismissals       api/study_os.py (dismiss_nudge)
--        user_study_plan_preferences  study_os/plan_preferences.py via api/study_os.py
--        user_topic_error_patterns    study_os/mastery_writer.py via api/mock_engine.py,
--                                     api/canonical.py, api/admin_study_os.py and the
--                                     mock sweeper (notifications/scheduler.py), and
--                                     study_os/mastery.py via api/canonical.py
--      The owner SELECT policy of each table is kept.
--
--   2. Duplicate indexes. Nothing in code, constraints or docs names the dropped
--      ones; only the migrations that created them do (005, 105, 009, 023).
--        community_resources_status_idx          = idx_community_resources_status_created (kept)
--        idx_evidence_document_id                = idx_field_evidence_document            (kept)
--        idx_evidence_field_name                 = idx_field_evidence_field_name          (kept)
--        idx_evidence_reviewer_status            = idx_field_evidence_reviewer_status     (kept)
--        idx_evidence_scrape_queue_id,
--        idx_field_evidence_queue                = idx_extracted_field_evidence_scrape_queue_id
--                                                  (kept: docs/operations/queue-query-analysis.md names it)
--        profiles_id_idx                         = profiles_pkey (kept; every FK to profiles uses it)
--
--   3. SECURITY DEFINER trigger functions executable by PUBLIC, anon and
--      authenticated. Postgres refuses to call a trigger function outside a
--      trigger, so this is hygiene, not a hole. Triggers do not check EXECUTE,
--      so they keep firing. Any other SECURITY DEFINER trigger function in
--      public gets the same revoke, so the self-check holds on every database.
--      public.is_admin(uuid) is not a trigger function and is not touched: RLS
--      policies call it on behalf of anon readers.
--
--   4. Unindexed foreign keys on learner hot paths (mock attempts, descriptive
--      and current-affairs attempts, community threads/replies/votes, revision
--      items, study plan and task tables, notification alerts). The list is
--      written out below. Each index is created only when the table and columns
--      exist and no index already leads with those columns, so a database built
--      from this directory (whose schema differs from production in places)
--      applies it too. Admin moderation columns (study_groups.frozen_by,
--      study_leaderboard_entries.hidden_by) are left out: no learner path
--      queries by them.
--
-- Out of scope: (select auth.uid()) rewrites, merging permissive policies,
-- unused indexes, pg_trgm in public, the snapshot tables.
--
-- Idempotent: DROP ... IF EXISTS, REVOKE of a privilege not held is a no-op,
-- and CREATE INDEX runs only where no covering index exists.

BEGIN;

-- 1. Learner write policies ---------------------------------------------------

DROP POLICY IF EXISTS study_nudge_dismissals_owner_insert ON public.study_nudge_dismissals;
DROP POLICY IF EXISTS study_nudge_dismissals_owner_update ON public.study_nudge_dismissals;
DROP POLICY IF EXISTS user_study_plan_preferences_owner_insert ON public.user_study_plan_preferences;
DROP POLICY IF EXISTS user_study_plan_preferences_owner_update ON public.user_study_plan_preferences;
DROP POLICY IF EXISTS user_topic_error_patterns_owner_insert ON public.user_topic_error_patterns;
DROP POLICY IF EXISTS user_topic_error_patterns_owner_update ON public.user_topic_error_patterns;

-- 2. Duplicate indexes --------------------------------------------------------

DROP INDEX IF EXISTS public.community_resources_status_idx;
DROP INDEX IF EXISTS public.idx_evidence_document_id;
DROP INDEX IF EXISTS public.idx_evidence_field_name;
DROP INDEX IF EXISTS public.idx_evidence_reviewer_status;
DROP INDEX IF EXISTS public.idx_evidence_scrape_queue_id;
DROP INDEX IF EXISTS public.idx_field_evidence_queue;
DROP INDEX IF EXISTS public.profiles_id_idx;

-- 3. EXECUTE on SECURITY DEFINER trigger functions ----------------------------

-- Some of these are created only when their table exists (349, 351, 356), so
-- each revoke is guarded.
DO $$
DECLARE
  v_name text;
BEGIN
  FOREACH v_name IN ARRAY ARRAY[
    'ca_guard_bundle_membership_mutation',
    'fn_courses_protect_seller_columns',
    'fn_enqueue_eligibility_for_new_recruitment',
    'fn_invalidate_pyq_projection',
    'fn_profiles_protect_consent_columns',
    'fn_profiles_protect_privacy_columns',
    'fn_profiles_protect_privileged_columns'
  ] LOOP
    IF to_regprocedure(format('public.%I()', v_name)) IS NULL THEN
      RAISE NOTICE 'db-tidy-1: skipped public.%(): no such function', v_name;
      CONTINUE;
    END IF;
    EXECUTE format('REVOKE EXECUTE ON FUNCTION public.%I() FROM PUBLIC, anon, authenticated', v_name);
  END LOOP;
END $$;

-- Any other SECURITY DEFINER trigger function in public still executable by a
-- client role.
DO $$
DECLARE
  v_fn regprocedure;
BEGIN
  FOR v_fn IN
    SELECT p.oid::regprocedure
      FROM pg_proc p
      JOIN pg_namespace n ON n.oid = p.pronamespace
     WHERE n.nspname = 'public'
       AND p.prosecdef
       AND p.prorettype = 'trigger'::regtype
       AND (has_function_privilege('anon', p.oid, 'EXECUTE')
            OR has_function_privilege('authenticated', p.oid, 'EXECUTE'))
  LOOP
    EXECUTE format('REVOKE EXECUTE ON FUNCTION %s FROM PUBLIC, anon, authenticated', v_fn);
    RAISE NOTICE 'db-tidy-1: revoked EXECUTE on % from PUBLIC, anon, authenticated', v_fn;
  END LOOP;
END $$;

-- 4. Foreign-key indexes on learner hot paths ---------------------------------

DO $$
DECLARE
  v_row record;
  v_cols text[];
  v_attnums int2[];
  v_created int := 0;
BEGIN
  FOR v_row IN
    SELECT * FROM (VALUES
      ('community_replies',        'author_id'),
      ('community_replies',        'thread_id'),
      ('community_threads',        'author_id'),
      ('community_threads',        'space_id'),
      ('community_votes',          'reply_id'),
      ('community_votes',          'thread_id'),
      ('community_votes',          'user_id'),
      ('current_affairs_attempts', 'bundle_id'),
      ('current_affairs_attempts', 'exam_id'),
      ('descriptive_attempts',     'pyq_question_id'),
      ('mock_attempt_events',      'user_id'),
      ('mock_attempt_responses',   'question_id'),
      -- Covers both mock_attempts_generated_blueprint_id_fkey and the
      -- composite mock_attempts_generated_blueprint_owner_fkey.
      ('mock_attempts',            'generated_blueprint_id,user_id'),
      ('notification_alerts',      'recruitment_id'),
      ('revision_items',           'subject_id'),
      ('revision_items',           'topic_id'),
      ('study_adaptation_events',  'plan_id'),
      ('study_adaptation_events',  'plan_version_id'),
      ('study_plan_versions',      'user_id'),
      ('study_plans',              'active_phase_id'),
      ('study_plans',              'current_plan_version_id'),
      ('study_plans',              'exam_cycle_id'),
      ('study_report_cards',       'plan_id'),
      ('study_sessions',           'exam_id'),
      ('study_sessions',           'exam_phase_id'),
      ('study_sessions',           'plan_id'),
      ('study_sessions',           'subject_id'),
      ('study_sessions',           'topic_id'),
      ('study_tasks',              'exam_cycle_id'),
      ('study_tasks',              'exam_phase_id'),
      ('study_tasks',              'exam_topic_coverage_id'),
      ('study_tasks',              'plan_version_id'),
      ('study_tasks',              'subject_id')
    ) AS t(tbl, cols)
  LOOP
    v_cols := string_to_array(v_row.cols, ',');
    IF to_regclass(format('public.%I', v_row.tbl)) IS NULL THEN
      RAISE NOTICE 'db-tidy-1: skipped %(%): no such table', v_row.tbl, v_row.cols;
      CONTINUE;
    END IF;
    SELECT array_agg(a.attnum ORDER BY k.ord)::int2[]
      INTO v_attnums
      FROM unnest(v_cols) WITH ORDINALITY k(col, ord)
      JOIN pg_attribute a
        ON a.attrelid = format('public.%I', v_row.tbl)::regclass
       AND a.attname = k.col AND NOT a.attisdropped;
    IF coalesce(array_length(v_attnums, 1), 0) <> array_length(v_cols, 1) THEN
      RAISE NOTICE 'db-tidy-1: skipped %(%): column missing', v_row.tbl, v_row.cols;
      CONTINUE;
    END IF;
    IF EXISTS (
      SELECT 1 FROM pg_index i
       WHERE i.indrelid = format('public.%I', v_row.tbl)::regclass
         AND (i.indkey::int2[])[0:array_length(v_attnums, 1) - 1] = v_attnums
    ) THEN
      CONTINUE;
    END IF;
    EXECUTE format(
      'CREATE INDEX IF NOT EXISTS %I ON public.%I (%s)',
      'idx_' || v_row.tbl || '_' || replace(v_row.cols, ',', '_'),
      v_row.tbl,
      (SELECT string_agg(format('%I', c), ', ') FROM unnest(v_cols) c)
    );
    v_created := v_created + 1;
  END LOOP;
  RAISE NOTICE 'db-tidy-1: created % foreign-key indexes', v_created;
END $$;

-- Self-check ------------------------------------------------------------------

DO $$
DECLARE
  v_left text;
BEGIN
  SELECT string_agg(tablename || '.' || policyname, ', ')
    INTO v_left
    FROM pg_policies
   WHERE schemaname = 'public'
     AND (tablename, policyname) IN (
       ('study_nudge_dismissals', 'study_nudge_dismissals_owner_insert'),
       ('study_nudge_dismissals', 'study_nudge_dismissals_owner_update'),
       ('user_study_plan_preferences', 'user_study_plan_preferences_owner_insert'),
       ('user_study_plan_preferences', 'user_study_plan_preferences_owner_update'),
       ('user_topic_error_patterns', 'user_topic_error_patterns_owner_insert'),
       ('user_topic_error_patterns', 'user_topic_error_patterns_owner_update'));
  IF v_left IS NOT NULL THEN
    RAISE EXCEPTION 'db-tidy-1 self-check: learner write policies remain: %', v_left;
  END IF;

  IF to_regclass('public.profiles_pkey') IS NULL THEN
    RAISE EXCEPTION 'db-tidy-1 self-check: public.profiles_pkey is missing';
  END IF;

  SELECT string_agg(p.oid::regprocedure::text, ', ')
    INTO v_left
    FROM pg_proc p
    JOIN pg_namespace n ON n.oid = p.pronamespace
   WHERE n.nspname = 'public'
     AND p.prosecdef
     AND p.prorettype = 'trigger'::regtype
     AND has_function_privilege('anon', p.oid, 'EXECUTE');
  IF v_left IS NOT NULL THEN
    RAISE EXCEPTION 'db-tidy-1 self-check: trigger functions executable by anon: %', v_left;
  END IF;

  RAISE NOTICE 'db-tidy-1 self-check: passed';
END $$;

COMMIT;
