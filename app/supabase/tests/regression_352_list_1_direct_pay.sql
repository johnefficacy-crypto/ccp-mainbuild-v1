-- regression_352_list_1_direct_pay.sql
--
-- Behavioural PostgreSQL regression for migration 352 (LIST-1).
-- Assumes migrations up to and including 352 are applied and auth.users holds
-- at least one row. Everything runs inside a transaction that is rolled back,
-- so nothing persists.
--
-- Proves:
--   1. courses_seller_payment_url_check refuses http://, javascript:, a bare
--      https:// and upi://pay without a query, and accepts https://… and
--      upi://pay?pa=…; courses_listing_type_check refuses an unknown type.
--   2. As `authenticated` (instructor of the row, via "Instructor manages own
--      courses"), an UPDATE of the seller columns leaves them unchanged while
--      title in the same statement still changes.
--   3. As `authenticated`, an INSERT naming yourself as instructor cannot carry
--      seller columns: they land NULL.
--   4. As `service_role`, the seller columns update.
--   5. listing_outbound_clicks: RLS on; `authenticated` and `anon` can neither
--      read nor write it.
--
-- Usage:  psql "$DATABASE_URL" -f regression_352_list_1_direct_pay.sql
-- Expected: PASS notices, no errors, ends with ROLLBACK.

\set ON_ERROR_STOP on

BEGIN;

SELECT set_config('regress.uid', (SELECT id::text FROM auth.users LIMIT 1), true);
SELECT set_config(
  'regress.claims_auth',
  json_build_object('sub', current_setting('regress.uid'), 'role', 'authenticated')::text,
  true
);

-- A course owned by the test user, created as service_role.
SET LOCAL ROLE service_role;
SELECT set_config('request.jwt.claims', '{"role":"service_role"}', true);
INSERT INTO public.courses (id, title, instructor_id, status, price_inr)
VALUES ('35200000-0000-0000-0000-000000000001', 'regress-352', current_setting('regress.uid')::uuid, 'draft', 499);
RESET ROLE;

-- 1. URL and type constraints (as service_role, so the trigger lets values through).
SET LOCAL ROLE service_role;
SELECT set_config('request.jwt.claims', '{"role":"service_role"}', true);
DO $$
DECLARE
  bad text;
  good text;
BEGIN
  FOREACH bad IN ARRAY ARRAY[
    'http://seller.example/pay', 'javascript:alert(1)', 'https://', 'upi://pay',
    'upi://pay?', 'HTTPS://seller.example', 'https://seller.example/a b', 'data:text/html,x'
  ] LOOP
    BEGIN
      UPDATE public.courses SET seller_payment_url = bad
       WHERE id = '35200000-0000-0000-0000-000000000001';
      RAISE EXCEPTION 'FAIL 1: seller_payment_url accepted %', bad;
    EXCEPTION WHEN check_violation THEN
      NULL;
    END;
  END LOOP;
  FOREACH good IN ARRAY ARRAY[
    'https://rzp.io/l/seller', 'upi://pay?pa=seller@okicici&pn=Seller&am=299'
  ] LOOP
    UPDATE public.courses SET seller_payment_url = good
     WHERE id = '35200000-0000-0000-0000-000000000001';
  END LOOP;
  BEGIN
    UPDATE public.courses SET listing_type = 'webinar'
     WHERE id = '35200000-0000-0000-0000-000000000001';
    RAISE EXCEPTION 'FAIL 1: listing_type accepted webinar';
  EXCEPTION WHEN check_violation THEN
    NULL;
  END;
  RAISE NOTICE 'PASS 1: URL and listing_type constraints';
END
$$;
UPDATE public.courses
   SET listing_type = 'mentor_lecture', seller_name = 'Asha Rao',
       seller_payment_url = 'https://rzp.io/l/seller'
 WHERE id = '35200000-0000-0000-0000-000000000001';
RESET ROLE;

-- 2. authenticated instructor tries to change the seller columns.
SET LOCAL ROLE authenticated;
SELECT set_config('request.jwt.claims', current_setting('regress.claims_auth'), true);
UPDATE public.courses
   SET seller_payment_url = 'https://attacker.example/pay', seller_name = 'Someone else',
       listing_type = 'product', title = 'regress-352-renamed'
 WHERE id = '35200000-0000-0000-0000-000000000001';
RESET ROLE;

DO $$
DECLARE r record;
BEGIN
  SELECT title, listing_type, seller_name, seller_payment_url INTO r
    FROM public.courses WHERE id = '35200000-0000-0000-0000-000000000001';
  IF r.seller_payment_url IS DISTINCT FROM 'https://rzp.io/l/seller'
     OR r.seller_name IS DISTINCT FROM 'Asha Rao'
     OR r.listing_type IS DISTINCT FROM 'mentor_lecture' THEN
    RAISE EXCEPTION 'FAIL 2: authenticated changed seller columns (%, %, %)',
      r.listing_type, r.seller_name, r.seller_payment_url;
  END IF;
  IF r.title IS DISTINCT FROM 'regress-352-renamed' THEN
    RAISE EXCEPTION 'FAIL 2: title did not change (got %)', r.title;
  END IF;
  RAISE NOTICE 'PASS 2: seller columns pinned on UPDATE, title updated';
END
$$;

-- 3. authenticated INSERT with seller columns.
SET LOCAL ROLE authenticated;
SELECT set_config('request.jwt.claims', current_setting('regress.claims_auth'), true);
INSERT INTO public.courses (id, title, instructor_id, price_inr, listing_type, seller_name, seller_payment_url)
VALUES ('35200000-0000-0000-0000-000000000002', 'regress-352-insert', current_setting('regress.uid')::uuid, 299,
        'notes', 'Self seller', 'https://attacker.example/pay');
RESET ROLE;

DO $$
DECLARE r record;
BEGIN
  SELECT listing_type, seller_name, seller_payment_url INTO r
    FROM public.courses WHERE id = '35200000-0000-0000-0000-000000000002';
  IF r.listing_type IS NOT NULL OR r.seller_name IS NOT NULL OR r.seller_payment_url IS NOT NULL THEN
    RAISE EXCEPTION 'FAIL 3: authenticated INSERT kept seller columns';
  END IF;
  RAISE NOTICE 'PASS 3: seller columns NULL on authenticated INSERT';
END
$$;

-- 4. service_role changes the seller columns.
SET LOCAL ROLE service_role;
SELECT set_config('request.jwt.claims', '{"role":"service_role"}', true);
UPDATE public.courses
   SET seller_payment_url = 'upi://pay?pa=asha@okaxis', seller_name = 'Asha R.'
 WHERE id = '35200000-0000-0000-0000-000000000001';
RESET ROLE;

DO $$
BEGIN
  IF (SELECT seller_payment_url FROM public.courses WHERE id = '35200000-0000-0000-0000-000000000001')
       IS DISTINCT FROM 'upi://pay?pa=asha@okaxis' THEN
    RAISE EXCEPTION 'FAIL 4: service_role update did not land';
  END IF;
  RAISE NOTICE 'PASS 4: service_role updated seller columns';
END
$$;

-- 5. listing_outbound_clicks is service-role only.
DO $$
DECLARE
  who text;
BEGIN
  IF NOT (SELECT relrowsecurity FROM pg_class WHERE oid = 'public.listing_outbound_clicks'::regclass) THEN
    RAISE EXCEPTION 'FAIL 5: RLS off on listing_outbound_clicks';
  END IF;
  FOREACH who IN ARRAY ARRAY['authenticated', 'anon'] LOOP
    IF has_table_privilege(who, 'public.listing_outbound_clicks', 'SELECT')
       OR has_table_privilege(who, 'public.listing_outbound_clicks', 'INSERT')
       OR has_table_privilege(who, 'public.listing_outbound_clicks', 'UPDATE')
       OR has_table_privilege(who, 'public.listing_outbound_clicks', 'DELETE') THEN
      RAISE EXCEPTION 'FAIL 5: % holds a privilege on listing_outbound_clicks', who;
    END IF;
  END LOOP;
  RAISE NOTICE 'PASS 5: listing_outbound_clicks closed to anon and authenticated';
END
$$;

ROLLBACK;
