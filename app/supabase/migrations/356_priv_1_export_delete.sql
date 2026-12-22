-- 356_priv_1_export_delete.sql
-- PRIV-1 — learners can download their data and delete their account.
--
-- 1. public.profiles gets two nullable columns, written by FastAPI only:
--      deletion_scheduled_at  timestamptz — when a requested deletion is due
--                                           (request time + 7 days); NULL = none
--      data_exported_at       timestamptz — last "Download my data", for the
--                                           once-per-24-hours limit
--    Both are pinned for any non-service_role UPDATE by a BEFORE UPDATE
--    trigger, the same idiom as migration 195 and LEGAL-1-FIX1 (349). It never
--    raises, so a learner's other profile edits still land.
--
-- 2. public.account_deletion_log — one row per deletion request: user id,
--    timestamps and row counts only. No name, phone or email. user_id has no
--    foreign key on purpose: the row must outlive the profile and auth user.
--    RLS on with no policy; service role only.
--
-- 3. Records that are kept after erasure must be able to lose their user
--    link, so NOT NULL comes off these columns (the erasure job nulls them
--    before the profile is deleted, so the ON DELETE CASCADE on the
--    marketplace tables never fires for a kept row):
--      payment_history.user_id, user_subscriptions.user_id,
--      marketplace_orders.user_id, marketplace_refunds.user_id,
--      trial_claims.user_id        — financial / anti-abuse records
--      study_groups.created_by, forum_reports.reporter_id — community
--
-- 4. English-writing history. Migration 205 made seven history tables (and
--    235 an eighth) append-only with ewp_forbid_mutation(), which raises on
--    UPDATE or DELETE even for the service role, and said in its header:
--    "Account deletion must go through an explicit anonymisation/retention
--    routine (future EWP work), not FK cascade." This is that routine.
--      * ewp_forbid_mutation() still raises for every UPDATE, and for every
--        DELETE, except a DELETE made while the transaction-local setting
--        app.privacy_erasure = 'on'.
--      * privacy_erase_writing_history(p_user) is the only code that sets it.
--        It is SECURITY DEFINER, executable by service_role only, and deletes
--        one learner's writing sessions and everything hanging off them in
--        foreign-key order. Returns per-table counts.
--    Nothing else about the append-only guarantee changes: no client role can
--    reach the tables (RLS), set_config is not exposed through PostgREST, and
--    UPDATE stays forbidden under every setting.
--
-- Additive and idempotent: a second run is a no-op. Every block is guarded on
-- to_regclass() so a database without the table is a correct no-op.

BEGIN;

--------------------------------------------------
-- 1. PROFILES COLUMNS + PROTECTION
--------------------------------------------------

DO $$
BEGIN
  IF to_regclass('public.profiles') IS NOT NULL THEN
    ALTER TABLE public.profiles ADD COLUMN IF NOT EXISTS deletion_scheduled_at timestamptz;
    ALTER TABLE public.profiles ADD COLUMN IF NOT EXISTS data_exported_at timestamptz;

    COMMENT ON COLUMN public.profiles.deletion_scheduled_at IS
      'PRIV-1: when the account is due to be erased (request + 7 days). NULL = no deletion requested. Set by FastAPI only.';
    COMMENT ON COLUMN public.profiles.data_exported_at IS
      'PRIV-1: last time the learner downloaded their data; enforces one export per 24 hours. Set by FastAPI only.';

    EXECUTE $ddl$
      CREATE OR REPLACE FUNCTION public.fn_profiles_protect_privacy_columns()
      RETURNS trigger
      LANGUAGE plpgsql
      SECURITY DEFINER
      SET search_path = public
      AS $fn$
      BEGIN
        -- service_role (the FastAPI backend) is trusted and may set these.
        -- Same detection as migrations 195 and 349.
        IF coalesce(auth.role(), '') = 'service_role'
           OR coalesce(
                (current_setting('request.jwt.claims', true))::jsonb ->> 'role',
                ''
              ) = 'service_role' THEN
          RETURN NEW;
        END IF;
        -- Anyone else: keep the OLD values so a learner can neither cancel a
        -- scheduled deletion nor reset the export limit through PostgREST.
        NEW.deletion_scheduled_at := OLD.deletion_scheduled_at;
        NEW.data_exported_at := OLD.data_exported_at;
        RETURN NEW;
      END
      $fn$
    $ddl$;

    COMMENT ON FUNCTION public.fn_profiles_protect_privacy_columns() IS
      'PRIV-1 (migration 356): pins profiles.deletion_scheduled_at / data_exported_at to their OLD values for any non-service_role UPDATE. Does not raise.';

    DROP TRIGGER IF EXISTS tg_profiles_protect_privacy_columns ON public.profiles;
    CREATE TRIGGER tg_profiles_protect_privacy_columns
      BEFORE UPDATE ON public.profiles
      FOR EACH ROW EXECUTE FUNCTION public.fn_profiles_protect_privacy_columns();

    CREATE INDEX IF NOT EXISTS profiles_deletion_scheduled_idx
      ON public.profiles (deletion_scheduled_at)
      WHERE deletion_scheduled_at IS NOT NULL;
  END IF;
END
$$;

--------------------------------------------------
-- 2. AUDIT LOG
--------------------------------------------------

CREATE TABLE IF NOT EXISTS public.account_deletion_log (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL,              -- no FK: outlives the account
  requested_at timestamptz NOT NULL DEFAULT now(),
  scheduled_for timestamptz NOT NULL,
  reauth_until timestamptz,           -- sign-in window opened to cancel
  cancelled_at timestamptz,
  erased_at timestamptz,
  last_attempt_at timestamptz,
  counts jsonb NOT NULL DEFAULT '{}'::jsonb
);

COMMENT ON TABLE public.account_deletion_log IS
  'PRIV-1: audit trail of account-deletion requests. User id, timestamps and row counts only; never a name, phone or email. Service role only.';

-- One open request per account.
CREATE UNIQUE INDEX IF NOT EXISTS account_deletion_log_open_key
  ON public.account_deletion_log (user_id)
  WHERE cancelled_at IS NULL AND erased_at IS NULL;

CREATE INDEX IF NOT EXISTS account_deletion_log_due_idx
  ON public.account_deletion_log (scheduled_for)
  WHERE cancelled_at IS NULL AND erased_at IS NULL;

-- RLS on with no policy: no client role can read or write the log.
ALTER TABLE public.account_deletion_log ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON public.account_deletion_log FROM public, anon, authenticated;
GRANT ALL ON public.account_deletion_log TO service_role;

--------------------------------------------------
-- 3. KEPT RECORDS CAN LOSE THEIR USER LINK
--------------------------------------------------

DO $$
DECLARE
  spec text[];
BEGIN
  FOREACH spec SLICE 1 IN ARRAY ARRAY[
    ARRAY['payment_history', 'user_id'],
    ARRAY['user_subscriptions', 'user_id'],
    ARRAY['marketplace_orders', 'user_id'],
    ARRAY['marketplace_refunds', 'user_id'],
    ARRAY['trial_claims', 'user_id'],
    ARRAY['study_groups', 'created_by'],
    ARRAY['forum_reports', 'reporter_id']
  ] LOOP
    IF EXISTS (
      SELECT 1 FROM information_schema.columns
       WHERE table_schema = 'public'
         AND table_name = spec[1]
         AND column_name = spec[2]
         AND is_nullable = 'NO'
    ) THEN
      EXECUTE format('ALTER TABLE public.%I ALTER COLUMN %I DROP NOT NULL', spec[1], spec[2]);
    END IF;
  END LOOP;
END
$$;

--------------------------------------------------
-- 4. ENGLISH-WRITING HISTORY ERASURE
--------------------------------------------------

-- Replaces the migration-205 body. UPDATE is always refused. DELETE is refused
-- unless this transaction is the erasure routine below.
CREATE OR REPLACE FUNCTION public.ewp_forbid_mutation()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
  IF TG_OP = 'DELETE'
     AND coalesce(current_setting('app.privacy_erasure', true), '') = 'on' THEN
    RETURN OLD;
  END IF;
  RAISE EXCEPTION 'append_only_violation: % on %.% is forbidden (immutable history row)',
    TG_OP, TG_TABLE_SCHEMA, TG_TABLE_NAME;
END;
$$;

CREATE OR REPLACE FUNCTION public.privacy_erase_writing_history(p_user uuid)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_counts jsonb := '{}'::jsonb;
  v_n bigint;
  v_sessions uuid[] := '{}';
  v_units uuid[] := '{}';
  v_versions uuid[] := '{}';
  v_evals uuid[] := '{}';
  v_events uuid[] := '{}';
BEGIN
  IF p_user IS NULL THEN
    RAISE EXCEPTION 'privacy_erase_writing_history: p_user is required';
  END IF;

  -- Transaction-local: gone at COMMIT/ROLLBACK, never visible to another
  -- session.
  PERFORM set_config('app.privacy_erasure', 'on', true);

  IF to_regclass('public.writing_sessions') IS NOT NULL THEN
    SELECT coalesce(array_agg(id), '{}') INTO v_sessions
      FROM public.writing_sessions WHERE user_id = p_user;
    SELECT coalesce(array_agg(id), '{}') INTO v_units
      FROM public.writing_session_units WHERE session_id = ANY (v_sessions);
    SELECT coalesce(array_agg(id), '{}') INTO v_versions
      FROM public.writing_unit_versions WHERE unit_id = ANY (v_units);
    SELECT coalesce(array_agg(id), '{}') INTO v_evals
      FROM public.writing_evaluations WHERE unit_version_id = ANY (v_versions);
    SELECT coalesce(array_agg(id), '{}') INTO v_events
      FROM public.writing_issue_events WHERE evaluation_id = ANY (v_evals);
  END IF;

  -- Leaves first, in foreign-key order.
  IF to_regclass('public.writing_mastery_outbox') IS NOT NULL THEN
    DELETE FROM public.writing_mastery_outbox WHERE user_id = p_user;
    GET DIAGNOSTICS v_n = ROW_COUNT;
    v_counts := v_counts || jsonb_build_object('writing_mastery_outbox', v_n);
  END IF;

  IF to_regclass('public.writing_mastery_shadow') IS NOT NULL THEN
    DELETE FROM public.writing_mastery_shadow WHERE user_id = p_user;
    GET DIAGNOSTICS v_n = ROW_COUNT;
    v_counts := v_counts || jsonb_build_object('writing_mastery_shadow', v_n);
  END IF;

  IF to_regclass('public.user_topic_mastery_evidence') IS NOT NULL THEN
    DELETE FROM public.user_topic_mastery_evidence WHERE user_id = p_user;
    GET DIAGNOSTICS v_n = ROW_COUNT;
    v_counts := v_counts || jsonb_build_object('user_topic_mastery_evidence', v_n);
  END IF;

  IF to_regclass('public.writing_language_evaluator_runs') IS NOT NULL THEN
    DELETE FROM public.writing_language_evaluator_runs
     WHERE evaluation_id = ANY (v_evals) OR unit_version_id = ANY (v_versions);
    GET DIAGNOSTICS v_n = ROW_COUNT;
    v_counts := v_counts || jsonb_build_object('writing_language_evaluator_runs', v_n);
  END IF;

  IF to_regclass('public.writing_sessions') IS NOT NULL THEN
    DELETE FROM public.writing_evaluation_jobs WHERE evaluation_id = ANY (v_evals);
    GET DIAGNOSTICS v_n = ROW_COUNT;
    v_counts := v_counts || jsonb_build_object('writing_evaluation_jobs', v_n);

    DELETE FROM public.writing_issue_resolution_events
     WHERE issue_event_id = ANY (v_events)
        OR successor_issue_event_id = ANY (v_events)
        OR resolving_version_id = ANY (v_versions)
        OR resolving_evaluation_id = ANY (v_evals);
    GET DIAGNOSTICS v_n = ROW_COUNT;
    v_counts := v_counts || jsonb_build_object('writing_issue_resolution_events', v_n);

    -- projections point at review events (override_review_event_id), so
    -- projections go first.
    DELETE FROM public.writing_issue_projections WHERE issue_event_id = ANY (v_events);
    GET DIAGNOSTICS v_n = ROW_COUNT;
    v_counts := v_counts || jsonb_build_object('writing_issue_projections', v_n);

    DELETE FROM public.writing_issue_review_events WHERE issue_event_id = ANY (v_events);
    GET DIAGNOSTICS v_n = ROW_COUNT;
    v_counts := v_counts || jsonb_build_object('writing_issue_review_events', v_n);

    DELETE FROM public.writing_issue_events WHERE id = ANY (v_events);
    GET DIAGNOSTICS v_n = ROW_COUNT;
    v_counts := v_counts || jsonb_build_object('writing_issue_events', v_n);

    DELETE FROM public.writing_evaluations WHERE id = ANY (v_evals);
    GET DIAGNOSTICS v_n = ROW_COUNT;
    v_counts := v_counts || jsonb_build_object('writing_evaluations', v_n);

    DELETE FROM public.writing_session_checks WHERE session_id = ANY (v_sessions);
    GET DIAGNOSTICS v_n = ROW_COUNT;
    v_counts := v_counts || jsonb_build_object('writing_session_checks', v_n);

    DELETE FROM public.writing_unit_versions WHERE id = ANY (v_versions);
    GET DIAGNOSTICS v_n = ROW_COUNT;
    v_counts := v_counts || jsonb_build_object('writing_unit_versions', v_n);

    DELETE FROM public.writing_session_units WHERE id = ANY (v_units);
    GET DIAGNOSTICS v_n = ROW_COUNT;
    v_counts := v_counts || jsonb_build_object('writing_session_units', v_n);

    DELETE FROM public.writing_sessions WHERE id = ANY (v_sessions);
    GET DIAGNOSTICS v_n = ROW_COUNT;
    v_counts := v_counts || jsonb_build_object('writing_sessions', v_n);
  END IF;

  PERFORM set_config('app.privacy_erasure', 'off', true);
  RETURN v_counts;
END;
$$;

COMMENT ON FUNCTION public.privacy_erase_writing_history(uuid) IS
  'PRIV-1 (migration 356): erases one learner''s English-writing history in foreign-key order. The only caller allowed to DELETE from the append-only writing tables. Service role only.';

REVOKE ALL ON FUNCTION public.privacy_erase_writing_history(uuid) FROM public, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.privacy_erase_writing_history(uuid) TO service_role;

--------------------------------------------------
-- SELF-CHECK
--------------------------------------------------

DO $$
BEGIN
  IF to_regclass('public.profiles') IS NOT NULL AND (
    SELECT count(*) FROM information_schema.columns
     WHERE table_schema = 'public' AND table_name = 'profiles'
       AND column_name IN ('deletion_scheduled_at', 'data_exported_at')
  ) <> 2 THEN
    RAISE EXCEPTION 'PRIV-1: profiles privacy columns missing after migration 356';
  END IF;
  IF to_regclass('public.profiles') IS NOT NULL AND NOT EXISTS (
    SELECT 1 FROM pg_trigger
     WHERE tgrelid = to_regclass('public.profiles')
       AND tgname = 'tg_profiles_protect_privacy_columns'
       AND NOT tgisinternal
  ) THEN
    RAISE EXCEPTION 'PRIV-1: tg_profiles_protect_privacy_columns missing after migration 356';
  END IF;
  IF NOT (SELECT relrowsecurity FROM pg_class
           WHERE oid = to_regclass('public.account_deletion_log')) THEN
    RAISE EXCEPTION 'PRIV-1: RLS is not enabled on account_deletion_log';
  END IF;
END
$$;

NOTIFY pgrst, 'reload schema';

COMMIT;
