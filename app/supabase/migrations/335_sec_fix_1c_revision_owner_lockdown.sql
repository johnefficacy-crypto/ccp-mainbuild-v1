-- Migration 335: SEC-FIX-1c — close client write policies on the revision
-- tables and codify mastery policy drift (RLS).
--
-- DATABASE POLICY ONLY. No table, view, function, grant or row is created,
-- altered or removed here; only policies change (plus an idempotent
-- ENABLE ROW LEVEL SECURITY on three tables that already have it).
--
-- Locked decision: N4-j (docs/audits/INV-NOTES-01_adaptive_note_views.md).
-- Principle: SEC-FIX-1 (migration 311) — clients read only their own rows and
-- every write goes through FastAPI on the service role.
--
-- Why:
--   * Mastery drift. Migration 035 created user_topic_mastery_owner_insert and
--     user_topic_mastery_owner_update. Production does not have them (OPS-NOTES-0
--     pg_policies census, 2026-12-08: only user_topic_mastery_owner_select). This
--     migration codifies that live state so a fresh/CI/local database matches it.
--   * Revision tables. revision_items (ri_owner_all), flashcards (fc_owner_all)
--     and mistake_entries (me_owner_all) carry FOR ALL owner policies for role
--     PUBLIC (093, 091, 092), so any client holding the anon key and a user JWT
--     can insert, update or delete its own rows directly through PostgREST,
--     bypassing FastAPI's validation and SRS scheduling. Each is replaced by an
--     owner SELECT for authenticated with the same predicate.
--
-- All writers already use the service role (get_supabase_admin(), which
-- bypasses RLS), so no application path loses access:
--   revision_items  api/revision.py:138,168,176,201,218;
--                   api/admin_study_os.py:1106,1163
--   flashcards      api/flashcards.py:220,236,262,297; api/mistakes.py:322
--   mistake_entries api/mistakes.py:176,191,208,244,337
--   user_topic_mastery has no table write in app/backend; it is written only
--   inside the SQL functions of migrations 145 and 332.
-- The frontend has no direct Supabase table access (app/frontend/src).
--
-- Deliberately untouched:
--   * Table grants. anon/authenticated still hold the Supabase-default grants;
--     RLS default-deny neutralises them. Revoking them is the SEC-FIX-1
--     schema-wide grant-revoke follow-up.
--   * The *_service_role_all policies, user_topic_mastery_owner_select, and
--     every policy on flashcard_decks / flashcard_reviews or any other table.
--
-- Idempotent: every DROP is IF EXISTS and every CREATE is preceded by its DROP.

BEGIN;

-- ── Mastery: codify live drift ───────────────────────────────────────────────
DROP POLICY IF EXISTS user_topic_mastery_owner_insert ON public.user_topic_mastery;
DROP POLICY IF EXISTS user_topic_mastery_owner_update ON public.user_topic_mastery;

-- ── revision_items: FOR ALL owner -> owner SELECT ────────────────────────────
ALTER TABLE public.revision_items ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ri_owner_all ON public.revision_items;
DROP POLICY IF EXISTS ri_owner_select ON public.revision_items;
CREATE POLICY ri_owner_select ON public.revision_items
  FOR SELECT TO authenticated USING (auth.uid() = user_id);

-- ── flashcards: FOR ALL owner -> owner SELECT ────────────────────────────────
ALTER TABLE public.flashcards ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS fc_owner_all ON public.flashcards;
DROP POLICY IF EXISTS fc_owner_select ON public.flashcards;
CREATE POLICY fc_owner_select ON public.flashcards
  FOR SELECT TO authenticated USING (auth.uid() = user_id);

-- ── mistake_entries: FOR ALL owner -> owner SELECT ───────────────────────────
ALTER TABLE public.mistake_entries ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS me_owner_all ON public.mistake_entries;
DROP POLICY IF EXISTS me_owner_select ON public.mistake_entries;
CREATE POLICY me_owner_select ON public.mistake_entries
  FOR SELECT TO authenticated USING (auth.uid() = user_id);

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
     AND p.tablename IN ('user_topic_mastery', 'user_topic_mastery_audit',
                         'revision_items', 'flashcards', 'mistake_entries')
     AND p.cmd IN ('INSERT', 'UPDATE', 'DELETE', 'ALL')
     AND p.roles && ARRAY['public', 'anon', 'authenticated']::name[];
  IF v_found IS NOT NULL THEN
    RAISE EXCEPTION 'sec-fix-1c self-check: client write policies remain: %', v_found;
  END IF;

  RAISE NOTICE 'sec-fix-1c self-check: passed';
END $$;

COMMIT;
