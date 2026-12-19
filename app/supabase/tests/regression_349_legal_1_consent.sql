-- regression_349_legal_1_consent.sql
--
-- Behavioural PostgreSQL regression for migration 349 (LEGAL-1 / LEGAL-1-FIX1).
-- Assumes migrations up to and including 349 are applied and public.profiles
-- holds at least one row. Writes only inside a transaction that is rolled
-- back, so nothing persists.
--
-- Proves:
--   1. As `authenticated` (row owner, via profiles_update_own), an UPDATE that
--      sets consent_version / consented_at on the caller's own row leaves both
--      unchanged, while full_name in the same statement still changes.
--   2. As `service_role`, the consent columns update.
--   3. As `authenticated`, an existing consent cannot be cleared.
--   4. The trigger tg_profiles_protect_consent_columns exists.
--
-- Usage:  psql "$DATABASE_URL" -f regression_349_legal_1_consent.sql
-- Expected: PASS notices, no errors, ends with ROLLBACK.

\set ON_ERROR_STOP on

BEGIN;

SELECT set_config('regress.uid', (SELECT id::text FROM public.profiles LIMIT 1), true);
SELECT set_config(
  'regress.claims_auth',
  json_build_object('sub', current_setting('regress.uid'), 'role', 'authenticated')::text,
  true
);

DO $$
BEGIN
  IF current_setting('regress.uid', true) IS NULL OR current_setting('regress.uid', true) = '' THEN
    RAISE EXCEPTION 'SETUP: public.profiles has no rows to test against';
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM pg_trigger
     WHERE tgrelid = 'public.profiles'::regclass
       AND tgname = 'tg_profiles_protect_consent_columns'
       AND NOT tgisinternal
  ) THEN
    RAISE EXCEPTION 'FAIL 4: tg_profiles_protect_consent_columns missing';
  END IF;
  RAISE NOTICE 'PASS 4: trigger present';
END
$$;

-- Start from a known state (as service_role, so the trigger lets it through).
SET LOCAL ROLE service_role;
SELECT set_config('request.jwt.claims', '{"role":"service_role"}', true);
UPDATE public.profiles
   SET consent_version = NULL, consented_at = NULL, full_name = 'regress-349-before'
 WHERE id = current_setting('regress.uid')::uuid;
RESET ROLE;

-- 1. authenticated owner tries to write consent; full_name must still land.
SET LOCAL ROLE authenticated;
SELECT set_config('request.jwt.claims', current_setting('regress.claims_auth'), true);
UPDATE public.profiles
   SET consent_version = '2099-12-31', consented_at = now(), full_name = 'regress-349-learner'
 WHERE id = current_setting('regress.uid')::uuid;
RESET ROLE;

DO $$
DECLARE r record;
BEGIN
  SELECT full_name, consent_version, consented_at INTO r
    FROM public.profiles WHERE id = current_setting('regress.uid')::uuid;
  IF r.consent_version IS NOT NULL OR r.consented_at IS NOT NULL THEN
    RAISE EXCEPTION 'FAIL 1: authenticated wrote consent (%, %)', r.consent_version, r.consented_at;
  END IF;
  IF r.full_name IS DISTINCT FROM 'regress-349-learner' THEN
    RAISE EXCEPTION 'FAIL 1: full_name did not change (got %)', r.full_name;
  END IF;
  RAISE NOTICE 'PASS 1: consent pinned, full_name updated';
END
$$;

-- 2. service_role records consent.
SET LOCAL ROLE service_role;
SELECT set_config('request.jwt.claims', '{"role":"service_role"}', true);
UPDATE public.profiles
   SET consent_version = '2026-12-19', consented_at = now()
 WHERE id = current_setting('regress.uid')::uuid;
RESET ROLE;

DO $$
DECLARE r record;
BEGIN
  SELECT consent_version, consented_at INTO r
    FROM public.profiles WHERE id = current_setting('regress.uid')::uuid;
  IF r.consent_version IS DISTINCT FROM '2026-12-19' OR r.consented_at IS NULL THEN
    RAISE EXCEPTION 'FAIL 2: service_role consent update did not land';
  END IF;
  RAISE NOTICE 'PASS 2: service_role updated consent';
END
$$;

-- 3. authenticated cannot clear an existing consent.
SET LOCAL ROLE authenticated;
SELECT set_config('request.jwt.claims', current_setting('regress.claims_auth'), true);
UPDATE public.profiles
   SET consent_version = NULL, consented_at = NULL
 WHERE id = current_setting('regress.uid')::uuid;
RESET ROLE;

DO $$
BEGIN
  IF (SELECT consent_version FROM public.profiles WHERE id = current_setting('regress.uid')::uuid)
       IS DISTINCT FROM '2026-12-19' THEN
    RAISE EXCEPTION 'FAIL 3: authenticated cleared consent';
  END IF;
  RAISE NOTICE 'PASS 3: authenticated cannot clear consent';
END
$$;

ROLLBACK;
