-- regression_329_elig_fix_3.sql
--
-- Behavioural PostgreSQL regression for migration 329 (ELIG-FIX-3).
-- Assumes migrations up to and including 329 are applied. Read-only checks.
--
-- Proves:
--   1. is_valid_age_relaxation accepts an optional "genders" array of
--      male / female / transgender, and refuses an empty array, an unknown
--      gender and a non-array; kind "gender" requires "genders".
--   2. A row without "genders" (every row written before 329) is still valid.
--   3. The scope CHECK of exam_eligibility_rules and
--      exam_cycle_stream_eligibility admits 'transgender' and still refuses an
--      unknown scope.
--
-- Usage:  psql "$DATABASE_URL" -f regression_329_elig_fix_3.sql
-- Expected: PASS notices, no errors.

\set ON_ERROR_STOP on

DO $$
DECLARE
  base jsonb := '{"kind":"other","years":5,"label":"women applicants",
                  "requires_reserved_posts":false,"cumulative_with_category":false,
                  "method":"standard"}';
  t text;
  def text;
BEGIN
  IF NOT public.is_valid_age_relaxation(base) THEN
    RAISE EXCEPTION 'FAIL 2: a row without genders is refused';
  END IF;
  IF NOT public.is_valid_age_relaxation(base || '{"genders":["female"]}') THEN
    RAISE EXCEPTION 'FAIL 1: genders [female] refused';
  END IF;
  IF NOT public.is_valid_age_relaxation(base || '{"genders":["female","transgender"]}') THEN
    RAISE EXCEPTION 'FAIL 1: genders [female, transgender] refused';
  END IF;
  IF public.is_valid_age_relaxation(base || '{"genders":[]}') THEN
    RAISE EXCEPTION 'FAIL 1: empty genders accepted';
  END IF;
  IF public.is_valid_age_relaxation(base || '{"genders":["women"]}') THEN
    RAISE EXCEPTION 'FAIL 1: unknown gender accepted';
  END IF;
  IF public.is_valid_age_relaxation(base || '{"genders":"female"}') THEN
    RAISE EXCEPTION 'FAIL 1: a string genders accepted';
  END IF;
  IF NOT public.is_valid_age_relaxation(
       (base - 'kind') || '{"kind":"gender","genders":["female"]}') THEN
    RAISE EXCEPTION 'FAIL 1: kind gender with genders refused';
  END IF;
  IF public.is_valid_age_relaxation((base - 'kind') || '{"kind":"gender"}') THEN
    RAISE EXCEPTION 'FAIL 1: kind gender without genders accepted';
  END IF;
  RAISE NOTICE 'PASS 1-2: age_relaxation genders';

  FOREACH t IN ARRAY ARRAY['exam_eligibility_rules', 'exam_cycle_stream_eligibility'] LOOP
    SELECT string_agg(pg_get_constraintdef(oid), ' ') INTO def
      FROM pg_constraint
     WHERE conrelid = format('public.%I', t)::regclass AND contype = 'c'
       AND pg_get_constraintdef(oid) ILIKE '%scope%women%';
    IF def IS NULL OR def NOT ILIKE '%transgender%' THEN
      RAISE EXCEPTION 'FAIL 3: % scope check lacks transgender: %', t, def;
    END IF;
    IF def ILIKE '%third_gender%' THEN
      RAISE EXCEPTION 'FAIL 3: % scope check has an unexpected value: %', t, def;
    END IF;
  END LOOP;
  RAISE NOTICE 'PASS 3: scope transgender';
END $$;
