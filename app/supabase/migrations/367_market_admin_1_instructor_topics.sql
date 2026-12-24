-- 367_market_admin_1_instructor_topics.sql
-- MARKET-ADMIN-1 — what a mentor / seller teaches, and admin-only mentor fields.
--
-- Adds to public.profiles:
--   instructor_topics  text[] NOT NULL DEFAULT '{}'  — short labels such as
--     'Polity' or 'Essay', set by an admin in /admin/marketplace. At most 12.
--
-- Mentors and sellers are admin-curated (decision D1/D4, 25 Dec 2026). Before
-- this migration nothing stopped a signed-in user from setting
-- profiles.is_instructor on their own row through PostgREST: the
-- profiles_update_own policy allows the UPDATE, and migration 195 pins only
-- is_admin, is_mentor, admin_role and plan_id. The BEFORE UPDATE trigger
-- tg_profiles_protect_instructor_columns therefore pins is_instructor,
-- instructor_bio and instructor_topics to their OLD values for any
-- non-service_role UPDATE, with the same service_role detection as
-- migrations 195, 349 and 356. It never raises, so other columns in the same
-- statement still land. Admins set the columns through FastAPI on the service
-- role (PUT /api/admin/marketplace/providers/{id}).
--
-- No new table, so no new RLS policy. Idempotent: ADD COLUMN IF NOT EXISTS,
-- DROP CONSTRAINT IF EXISTS before ADD CONSTRAINT, CREATE OR REPLACE FUNCTION,
-- DROP TRIGGER IF EXISTS. Guarded on to_regclass() so a database without
-- public.profiles is left alone.

DO $$
BEGIN
  IF to_regclass('public.profiles') IS NULL THEN
    RAISE NOTICE 'market-admin-1: public.profiles missing, nothing to do';
    RETURN;
  END IF;

  ALTER TABLE public.profiles
    ADD COLUMN IF NOT EXISTS instructor_topics text[] NOT NULL DEFAULT '{}';

  ALTER TABLE public.profiles DROP CONSTRAINT IF EXISTS profiles_instructor_topics_check;
  ALTER TABLE public.profiles
    ADD CONSTRAINT profiles_instructor_topics_check
    CHECK (cardinality(instructor_topics) <= 12);

  COMMENT ON COLUMN public.profiles.instructor_topics IS
    'MARKET-ADMIN-1: topics a mentor / seller teaches (max 12). Set by an admin through FastAPI only.';

  EXECUTE $ddl$
    CREATE OR REPLACE FUNCTION public.fn_profiles_protect_instructor_columns()
    RETURNS trigger
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public
    AS $fn$
    BEGIN
      IF coalesce(auth.role(), '') = 'service_role'
         OR coalesce(
              (current_setting('request.jwt.claims', true))::jsonb ->> 'role',
              ''
            ) = 'service_role' THEN
        RETURN NEW;
      END IF;
      NEW.is_instructor := OLD.is_instructor;
      NEW.instructor_bio := OLD.instructor_bio;
      NEW.instructor_topics := OLD.instructor_topics;
      RETURN NEW;
    END
    $fn$
  $ddl$;

  COMMENT ON FUNCTION public.fn_profiles_protect_instructor_columns() IS
    'MARKET-ADMIN-1 (migration 367): pins profiles.is_instructor / instructor_bio / instructor_topics to their OLD values for any non-service_role UPDATE. Does not raise.';

  REVOKE EXECUTE ON FUNCTION public.fn_profiles_protect_instructor_columns() FROM PUBLIC, anon, authenticated;

  DROP TRIGGER IF EXISTS tg_profiles_protect_instructor_columns ON public.profiles;
  CREATE TRIGGER tg_profiles_protect_instructor_columns
    BEFORE UPDATE ON public.profiles
    FOR EACH ROW EXECUTE FUNCTION public.fn_profiles_protect_instructor_columns();
END $$;

-- Self-check.
DO $$
BEGIN
  IF to_regclass('public.profiles') IS NULL THEN
    RETURN;
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.columns
     WHERE table_schema = 'public' AND table_name = 'profiles' AND column_name = 'instructor_topics'
  ) THEN
    RAISE EXCEPTION 'MARKET-ADMIN-1: profiles.instructor_topics missing after migration 367';
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM pg_trigger
     WHERE tgrelid = 'public.profiles'::regclass AND tgname = 'tg_profiles_protect_instructor_columns'
  ) THEN
    RAISE EXCEPTION 'MARKET-ADMIN-1: tg_profiles_protect_instructor_columns missing after migration 367';
  END IF;
END $$;
