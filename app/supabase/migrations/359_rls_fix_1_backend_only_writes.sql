-- Migration 359: RLS-FIX-1 — learner writes go through the backend only; anon
-- holds no write grant on any table in public.
--
-- DATABASE POLICY, GRANTS AND THE RLS FLAG ONLY. No table, view, function or row
-- is created or removed, and no column changes.
--
-- Principle: SEC-FIX-1 (migration 311) — clients read only their own rows and
-- every write goes through FastAPI on the service role. Locked by John,
-- 2026-12-23, on the OPS-RLS-1 live findings of the same day.
--
-- Why:
--   * 26 policies still let a signed-in learner write a table directly through
--     PostgREST with the anon key and their own JWT, bypassing FastAPI, its
--     validation and its rate limits. The most serious is ai_messages: the AI
--     global daily cap counts its rows, so one learner could insert rows and
--     switch AI off for everyone, or alter cost telemetry.
--   * anon holds the Supabase-default INSERT/UPDATE/DELETE/TRUNCATE grants on
--     every public table. They are inert only while RLS is on everywhere and no
--     policy lets anon write; one missed ENABLE ROW LEVEL SECURITY would make a
--     table world-writable.
--
-- What changes:
--   1. The 26 learner write policies are dropped. Every writer of these tables
--      already uses get_supabase_admin() (service role, bypasses RLS); the
--      frontend has no direct table access (app/frontend/src); the backend
--      never builds a client from the caller's token.
--   2. Six of those policies were FOR ALL and were also the table's only
--      owner-read policy. Each is replaced by an owner SELECT policy with the
--      same USING predicate, so the learner's read access is unchanged:
--        ai_conversations.aic_owner_all        -> aic_owner_select
--        ai_messages.aim_owner_all             -> aim_owner_select
--        personal_notes.pn_owner_all           -> pn_owner_select
--        flashcard_decks.fd_owner_all          -> fd_owner_select
--        flashcard_reviews.fr_owner_all        -> fr_owner_select
--        lesson_progress."Users manage own progress"
--                                              -> lesson_progress_owner_select
--      Every other table in the list already has its own read policy, which is
--      not touched.
--   3. INSERT, UPDATE, DELETE and TRUNCATE are revoked from anon on every table
--      in public, and from the default privileges for future tables.
--   4. RLS is enabled on any table in public that has it off. Production has
--      none (OPS-RLS-1, Query 1: no rows), so this changes nothing there. A
--      database built from this directory (fresh, CI, e2e, local) has 87 such
--      tables, because production's RLS on them was never written into a
--      migration; this brings those databases to the production state. No
--      policy is added: the tables become service-role only, as on production.
--
-- Deliberately untouched:
--   * profiles.profiles_update_own. Its privileged columns are pinned by
--     triggers (migration 195) and its consent columns by migration 349.
--   * anon's SELECT grants: public catalogue reads rely on them, with RLS.
--   * authenticated's table grants: dropping the policy is enough, and SELECT
--     needs the grant.
--   * Instructor, admin and marketplace write policies; storage policies; every
--     existing read policy.
--   * The _pre_final_import_*_20260604 snapshot tables. The anon revoke covers
--     them; dropping them is a separate decision.
--
-- Idempotent: every DROP is IF EXISTS, every CREATE is preceded by its DROP,
-- and REVOKE of a privilege that is not held is a no-op.

BEGIN;

-- ── 1. Learner write policies ────────────────────────────────────────────────

-- ai_conversations / ai_messages (098): FOR ALL owner -> owner SELECT
DROP POLICY IF EXISTS aic_owner_all ON public.ai_conversations;
DROP POLICY IF EXISTS aic_owner_select ON public.ai_conversations;
CREATE POLICY aic_owner_select ON public.ai_conversations
  FOR SELECT TO authenticated
  USING (auth.uid() = user_id);

DROP POLICY IF EXISTS aim_owner_all ON public.ai_messages;
DROP POLICY IF EXISTS aim_owner_select ON public.ai_messages;
CREATE POLICY aim_owner_select ON public.ai_messages
  FOR SELECT TO authenticated
  USING (auth.uid() = user_id);

-- reviews (013): "Public reads reviews" stays
DROP POLICY IF EXISTS "Users manage own reviews" ON public.reviews;

-- accountability_pairs (072): ap_member_select stays
DROP POLICY IF EXISTS ap_member_write ON public.accountability_pairs;
DROP POLICY IF EXISTS ap_member_update ON public.accountability_pairs;

-- tracked_recruitments (004): tracked_select_own stays
DROP POLICY IF EXISTS tracked_manage_own ON public.tracked_recruitments;

-- user_exam_goals (065): ueg_owner_select stays
DROP POLICY IF EXISTS ueg_owner_write ON public.user_exam_goals;

-- personal_notes (090): FOR ALL owner -> owner SELECT
DROP POLICY IF EXISTS pn_owner_all ON public.personal_notes;
DROP POLICY IF EXISTS pn_owner_select ON public.personal_notes;
CREATE POLICY pn_owner_select ON public.personal_notes
  FOR SELECT TO authenticated
  USING (auth.uid() = user_id);

-- flashcard_decks / flashcard_reviews (091): FOR ALL owner -> owner SELECT;
-- fd_shared_read stays
DROP POLICY IF EXISTS fd_owner_all ON public.flashcard_decks;
DROP POLICY IF EXISTS fd_owner_select ON public.flashcard_decks;
CREATE POLICY fd_owner_select ON public.flashcard_decks
  FOR SELECT TO authenticated
  USING (auth.uid() = user_id);

DROP POLICY IF EXISTS fr_owner_all ON public.flashcard_reviews;
DROP POLICY IF EXISTS fr_owner_select ON public.flashcard_reviews;
CREATE POLICY fr_owner_select ON public.flashcard_reviews
  FOR SELECT TO authenticated
  USING (auth.uid() = user_id);

-- lesson_progress (013): FOR ALL owner -> owner SELECT
DROP POLICY IF EXISTS "Users manage own progress" ON public.lesson_progress;
DROP POLICY IF EXISTS lesson_progress_owner_select ON public.lesson_progress;
CREATE POLICY lesson_progress_owner_select ON public.lesson_progress
  FOR SELECT TO authenticated
  USING (user_id = auth.uid());

-- reminders (120): reminders_owner_select stays
DROP POLICY IF EXISTS reminders_owner_insert ON public.reminders;
DROP POLICY IF EXISTS reminders_owner_update ON public.reminders;
DROP POLICY IF EXISTS reminders_owner_delete ON public.reminders;

-- report_exports (094): re_owner_read stays
DROP POLICY IF EXISTS re_owner_insert ON public.report_exports;

-- social_session_attendance (070): ssa_owner_or_co_select stays
DROP POLICY IF EXISTS ssa_owner_write ON public.social_session_attendance;
DROP POLICY IF EXISTS ssa_owner_update ON public.social_session_attendance;

-- study_comparison_settings (065): scs_owner_select stays
DROP POLICY IF EXISTS scs_owner_upsert ON public.study_comparison_settings;
DROP POLICY IF EXISTS scs_owner_update ON public.study_comparison_settings;

-- notification_preferences (004, 015): prefs_select_own and
-- notification_preferences_read_own stay
DROP POLICY IF EXISTS "notification_preferences_manage_own" ON public.notification_preferences;
DROP POLICY IF EXISTS prefs_upsert_own ON public.notification_preferences;

-- notification_alerts (004): alerts_select_own stays
DROP POLICY IF EXISTS alerts_update_own ON public.notification_alerts;

-- document_assets (111): da_owner_select_personal stays
DROP POLICY IF EXISTS da_owner_insert_personal ON public.document_assets;
DROP POLICY IF EXISTS da_owner_update_personal ON public.document_assets;
DROP POLICY IF EXISTS da_owner_delete_personal ON public.document_assets;

-- moderation_items (095): mi_reporter_read_own stays
DROP POLICY IF EXISTS mi_reporter_insert ON public.moderation_items;

-- ── 2. anon holds no write grant in public ───────────────────────────────────
REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON ALL TABLES IN SCHEMA public FROM anon;

-- Future tables. The bare form covers tables created by the role running this
-- file; the loop covers the two roles Supabase creates tables as. A role this
-- session may not alter is skipped with a notice.
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON TABLES FROM anon;

DO $$
DECLARE
  v_role text;
BEGIN
  FOREACH v_role IN ARRAY ARRAY['postgres', 'supabase_admin'] LOOP
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = v_role) THEN
      BEGIN
        EXECUTE format(
          'ALTER DEFAULT PRIVILEGES FOR ROLE %I IN SCHEMA public '
          'REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON TABLES FROM anon', v_role);
      EXCEPTION WHEN insufficient_privilege THEN
        RAISE NOTICE 'rls-fix-1: default privileges of role % not changed (insufficient privilege)', v_role;
      END;
    END IF;
  END LOOP;
END $$;

-- ── 3. RLS on every table in public ──────────────────────────────────────────
-- A no-op on production. Each table changed is named in a notice.
DO $$
DECLARE
  v_table text;
BEGIN
  FOR v_table IN
    SELECT c.relname
      FROM pg_class c
      JOIN pg_namespace n ON n.oid = c.relnamespace
     WHERE n.nspname = 'public'
       AND c.relkind IN ('r', 'p')
       AND NOT c.relrowsecurity
     ORDER BY c.relname
  LOOP
    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', v_table);
    RAISE NOTICE 'rls-fix-1: enabled RLS on public.%', v_table;
  END LOOP;
END $$;

-- ── Self-check ───────────────────────────────────────────────────────────────
-- Any miss raises, which aborts the transaction and leaves the database exactly
-- as it was.
DO $$
DECLARE
  v_found text;
BEGIN
  -- (a) none of the dropped policies survives.
  SELECT string_agg(format('%s.%s', p.tablename, p.policyname), '; '
                    ORDER BY p.tablename, p.policyname)
    INTO v_found
    FROM pg_policies p
   WHERE p.schemaname = 'public'
     AND (p.tablename, p.policyname) IN (
       ('ai_conversations', 'aic_owner_all'),
       ('ai_messages', 'aim_owner_all'),
       ('reviews', 'Users manage own reviews'),
       ('accountability_pairs', 'ap_member_write'),
       ('accountability_pairs', 'ap_member_update'),
       ('tracked_recruitments', 'tracked_manage_own'),
       ('user_exam_goals', 'ueg_owner_write'),
       ('personal_notes', 'pn_owner_all'),
       ('flashcard_decks', 'fd_owner_all'),
       ('flashcard_reviews', 'fr_owner_all'),
       ('lesson_progress', 'Users manage own progress'),
       ('reminders', 'reminders_owner_insert'),
       ('reminders', 'reminders_owner_update'),
       ('reminders', 'reminders_owner_delete'),
       ('report_exports', 're_owner_insert'),
       ('social_session_attendance', 'ssa_owner_write'),
       ('social_session_attendance', 'ssa_owner_update'),
       ('study_comparison_settings', 'scs_owner_upsert'),
       ('study_comparison_settings', 'scs_owner_update'),
       ('notification_preferences', 'notification_preferences_manage_own'),
       ('notification_preferences', 'prefs_upsert_own'),
       ('notification_alerts', 'alerts_update_own'),
       ('document_assets', 'da_owner_insert_personal'),
       ('document_assets', 'da_owner_update_personal'),
       ('document_assets', 'da_owner_delete_personal'),
       ('moderation_items', 'mi_reporter_insert')
     );
  IF v_found IS NOT NULL THEN
    RAISE EXCEPTION 'rls-fix-1 self-check: learner write policies remain: %', v_found;
  END IF;

  -- (b) every table in public has RLS on.
  SELECT string_agg(c.relname, ', ' ORDER BY c.relname)
    INTO v_found
    FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
   WHERE n.nspname = 'public'
     AND c.relkind IN ('r', 'p')
     AND NOT c.relrowsecurity;
  IF v_found IS NOT NULL THEN
    RAISE EXCEPTION 'rls-fix-1 self-check: tables in public with RLS off: %', v_found;
  END IF;

  -- (c) anon holds no write grant on any table or view in public. A relation
  -- listed here was granted by a role this session cannot revoke for.
  SELECT string_agg(DISTINCT c.relname, ', ')
    INTO v_found
    FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
    CROSS JOIN LATERAL aclexplode(c.relacl) a
    JOIN pg_roles r ON r.oid = a.grantee
   WHERE n.nspname = 'public'
     AND c.relkind IN ('r', 'p', 'v', 'm', 'f')
     AND r.rolname = 'anon'
     AND a.privilege_type IN ('INSERT', 'UPDATE', 'DELETE', 'TRUNCATE');
  IF v_found IS NOT NULL THEN
    RAISE EXCEPTION 'rls-fix-1 self-check: anon still holds write grants on: %', v_found;
  END IF;

  RAISE NOTICE 'rls-fix-1 self-check: passed';
END $$;

COMMIT;
