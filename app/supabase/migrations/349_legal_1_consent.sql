-- 349_legal_1_consent.sql
-- LEGAL-1 — record which version of the Terms / Privacy Policy a learner
-- accepted, and when.
--
-- Adds two nullable columns to public.profiles:
--   consented_at     timestamptz  — server time the learner accepted
--   consent_version  text         — LEGAL_VERSION they accepted ("2026-12-19")
--
-- Written only by FastAPI on the service role (POST /api/profile/consent),
-- which stamps consented_at itself. No backfill: existing learners have NULL
-- and are asked once, after their next login, by the frontend consent sheet.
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
  END IF;
END
$$;

-- Self-check: both columns exist when profiles exists.
DO $$
BEGIN
  IF to_regclass('public.profiles') IS NOT NULL AND (
    SELECT count(*) FROM information_schema.columns
     WHERE table_schema = 'public' AND table_name = 'profiles'
       AND column_name IN ('consented_at', 'consent_version')
  ) <> 2 THEN
    RAISE EXCEPTION 'LEGAL-1: profiles consent columns missing after migration 349';
  END IF;
END
$$;

COMMIT;
