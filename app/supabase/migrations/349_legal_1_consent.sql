-- 349_legal_1_consent.sql
-- LEGAL-1 — record which version of the Terms / Privacy Policy a learner
-- accepted, and when.
--
-- Adds two nullable columns to public.profiles:
--   consented_at     timestamptz  — server time the learner accepted
--   consent_version  text         — LEGAL_VERSION they accepted ("2026-12-19")
--
-- Written only by FastAPI on the service role (POST /api/profile/consent),
-- which stamps consented_at itself and accepts only the server's LEGAL_VERSION.
-- No backfill: existing learners have NULL and are asked once, after their
-- next login, by the frontend consent sheet.
--
-- LEGAL-1-FIX1: profiles_update_own (migration 004) still lets a row owner
-- UPDATE their own profile through PostgREST, which would let a learner write
-- their own consent columns. The BEFORE UPDATE trigger
-- tg_profiles_protect_consent_columns pins both columns to their OLD values
-- for any non-service_role caller — the same idiom as migration 195's
-- tg_profiles_protect_privileged_columns (auth.role() OR the
-- request.jwt.claims role). It never raises, so a learner's other profile
-- edits in the same statement still land. Migration 195 is not modified.
--
-- Additive, nullable, no default, no data written. Idempotent: a second run is
-- a no-op. Guarded on to_regclass() in the manner of migration 274/311 so a
-- database without public.profiles is a correct no-op.

BEGIN;

DO $$
BEGIN
  IF to_regclass('public.profiles') IS NOT NULL THEN
    ALTER TABLE public.profiles ADD COLUMN IF NOT EXISTS consented_at timestamptz;
    ALTER TABLE public.profiles ADD COLUMN IF NOT EXISTS consent_version text;

    COMMENT ON COLUMN public.profiles.consented_at IS
      'LEGAL-1: server time the learner accepted the Terms and Privacy Policy (set by FastAPI only).';
    COMMENT ON COLUMN public.profiles.consent_version IS
      'LEGAL-1: LEGAL_VERSION of the Terms and Privacy Policy the learner accepted, e.g. 2026-12-19.';

    EXECUTE $ddl$
      CREATE OR REPLACE FUNCTION public.fn_profiles_protect_consent_columns()
      RETURNS trigger
      LANGUAGE plpgsql
      SECURITY DEFINER
      SET search_path = public
      AS $fn$
      BEGIN
        -- service_role (the FastAPI backend) is trusted and may set these.
        -- Same detection as migration 195: auth.role() OR the raw JWT claim.
        IF coalesce(auth.role(), '') = 'service_role'
           OR coalesce(
                (current_setting('request.jwt.claims', true))::jsonb ->> 'role',
                ''
              ) = 'service_role' THEN
          RETURN NEW;
        END IF;
        -- Anyone else: silently keep the OLD consent values so other columns
        -- changed in the same statement still land.
        NEW.consented_at := OLD.consented_at;
        NEW.consent_version := OLD.consent_version;
        RETURN NEW;
      END
      $fn$
    $ddl$;

    COMMENT ON FUNCTION public.fn_profiles_protect_consent_columns() IS
      'LEGAL-1-FIX1 (migration 349): pins profiles.consented_at / consent_version to their OLD values for any non-service_role UPDATE, so consent can only be recorded through FastAPI. Does not raise.';

    DROP TRIGGER IF EXISTS tg_profiles_protect_consent_columns ON public.profiles;
    CREATE TRIGGER tg_profiles_protect_consent_columns
      BEFORE UPDATE ON public.profiles
      FOR EACH ROW EXECUTE FUNCTION public.fn_profiles_protect_consent_columns();
  END IF;
END
$$;

-- Self-check: both columns and the protecting trigger exist when profiles exists.
DO $$
BEGIN
  IF to_regclass('public.profiles') IS NOT NULL AND (
    SELECT count(*) FROM information_schema.columns
     WHERE table_schema = 'public' AND table_name = 'profiles'
       AND column_name IN ('consented_at', 'consent_version')
  ) <> 2 THEN
    RAISE EXCEPTION 'LEGAL-1: profiles consent columns missing after migration 349';
  END IF;
  IF to_regclass('public.profiles') IS NOT NULL AND NOT EXISTS (
    SELECT 1 FROM pg_trigger
     WHERE tgrelid = to_regclass('public.profiles')
       AND tgname = 'tg_profiles_protect_consent_columns'
       AND NOT tgisinternal
  ) THEN
    RAISE EXCEPTION 'LEGAL-1-FIX1: tg_profiles_protect_consent_columns missing after migration 349';
  END IF;
END
$$;

COMMIT;
