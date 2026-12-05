-- regression_323_elig_ui_audit_fix_1.sql
--
-- Behavioural PostgreSQL regression for migration 323 (ELIG-UI-AUDIT-FIX-1).
-- Assumes migrations up to and including 323 are applied. One rolled-back
-- transaction.
--
-- Proves:
--   1. state_category and pwbd_disability_type exist and enforce their
--      vocabularies (pattern / _elig_pwbd_codes(); ncl and creamy_layer refused).
--   2. One row holds an OBC sub-category AND a state category together.
--   3. The S2 backfill, re-run on seeded legacy rows, moves only state-category
--      codes / disability codes and restores sub_category / pwd_type.
--   4. No policy on aspirant_reservations names the new columns (SEC-FIX-1).
--
-- Usage:  psql "$DATABASE_URL" -f regression_323_elig_ui_audit_fix_1.sql
-- Expected: PASS notices, no errors.

\set ON_ERROR_STOP on

BEGIN;

insert into public.profiles (id, pwbd_status)
values ('32300000-0000-0000-0000-0000000000a1', null),
       ('32300000-0000-0000-0000-0000000000a2', 'orthopedic'),
       ('32300000-0000-0000-0000-0000000000a3', null)
on conflict (id) do update set pwbd_status = excluded.pwbd_status;

DO $$
DECLARE
  r record;
BEGIN
  -- 1. Vocabularies.
  BEGIN
    INSERT INTO public.aspirant_reservations (user_id, category, state_category)
    VALUES ('32300000-0000-0000-0000-0000000000a1', 'obc', 'ncl');
    RAISE EXCEPTION 'FAIL 1: state_category accepted ncl';
  EXCEPTION WHEN check_violation THEN NULL;
  END;
  BEGIN
    INSERT INTO public.aspirant_reservations (user_id, category, pwbd_disability_type)
    VALUES ('32300000-0000-0000-0000-0000000000a1', 'obc', 'flu');
    RAISE EXCEPTION 'FAIL 1: pwbd_disability_type accepted flu';
  EXCEPTION WHEN check_violation THEN NULL;
  END;
  RAISE NOTICE 'PASS 1: vocabularies enforced';

  -- 2. Both meanings on one row.
  INSERT INTO public.aspirant_reservations (user_id, category, sub_category, state_category, is_pwd, pwd_type, pwbd_disability_type)
  VALUES ('32300000-0000-0000-0000-0000000000a1', 'obc', 'ncl', 'nt_b', true, 'orthopedic', 'OL');
  RAISE NOTICE 'PASS 2: ncl and nt_b, orthopedic and OL coexist';

  -- 3. Legacy rows as migration 322 left them; re-run S2.
  INSERT INTO public.aspirant_reservations (user_id, category, sub_category, is_pwd, pwd_type)
  VALUES ('32300000-0000-0000-0000-0000000000a2', 'obc', 'sebc', true, 'LV'),
         ('32300000-0000-0000-0000-0000000000a3', 'obc', 'creamy_layer', true, 'visual');
  UPDATE public.aspirant_reservations
     SET state_category = sub_category, sub_category = null
   WHERE state_category IS NULL AND sub_category IS NOT NULL
     AND sub_category NOT IN ('ncl', 'creamy_layer') AND sub_category ~ '^[a-z][a-z0-9_]{0,23}$';
  UPDATE public.aspirant_reservations x
     SET pwbd_disability_type = x.pwd_type,
         pwd_type = CASE WHEN p.pwbd_status IS NOT NULL AND btrim(p.pwbd_status) <> ''
                              AND NOT (p.pwbd_status = any(public._elig_pwbd_codes())) THEN p.pwbd_status
                         WHEN coalesce(x.is_pwd, false) THEN 'other' ELSE NULL END
    FROM public.profiles p
   WHERE p.id = x.user_id AND x.pwbd_disability_type IS NULL AND x.pwd_type = any(public._elig_pwbd_codes());
  SELECT * INTO r FROM public.aspirant_reservations WHERE user_id = '32300000-0000-0000-0000-0000000000a2';
  IF r.sub_category IS NOT NULL OR r.state_category <> 'sebc' OR r.pwd_type <> 'orthopedic' OR r.pwbd_disability_type <> 'LV' THEN
    RAISE EXCEPTION 'FAIL 3: legacy state/disability row became %', row_to_json(r);
  END IF;
  SELECT * INTO r FROM public.aspirant_reservations WHERE user_id = '32300000-0000-0000-0000-0000000000a3';
  IF r.sub_category <> 'creamy_layer' OR r.state_category IS NOT NULL OR r.pwd_type <> 'visual' OR r.pwbd_disability_type IS NOT NULL THEN
    RAISE EXCEPTION 'FAIL 3: a central / status-only row was touched: %', row_to_json(r);
  END IF;
  RAISE NOTICE 'PASS 3: backfill moves only codes and restores the originals';

  -- 4. No client policy names the new columns.
  IF EXISTS (SELECT 1 FROM pg_policies WHERE tablename = 'aspirant_reservations'
              AND (coalesce(qual, '') ~ '(state_category|pwbd_disability_type)'
                   OR coalesce(with_check, '') ~ '(state_category|pwbd_disability_type)')) THEN
    RAISE EXCEPTION 'FAIL 4: a policy references the new columns';
  END IF;
  RAISE NOTICE 'PASS 4: no policy on the new columns';
END $$;

ROLLBACK;
