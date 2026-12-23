-- regression_359_rls_fix_1.sql
--
-- Behavioural PostgreSQL regression for migration 359 (RLS-FIX-1).
-- Assumes migrations up to and including 359 are applied and public.profiles
-- holds at least one row. Writes only inside a transaction that is rolled
-- back, so nothing persists.
--
-- Proves:
--   1. As `authenticated` (a real profile id in request.jwt.claims), an INSERT
--      into ai_messages, reviews and tracked_recruitments is refused by RLS.
--   2. The same user still SELECTs their own rows on those three tables, and
--      on ai_messages sees their own row but not another user's.
--   3. As `anon`, an INSERT into those tables fails with "permission denied",
--      and anon holds no INSERT/UPDATE/DELETE/TRUNCATE privilege on any table
--      in public.
--
-- Usage: paste into the Supabase SQL editor and run (no psql meta-commands),
--        or  psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f regression_359_rls_fix_1.sql
-- Expected: eight PASS notices, no error, ends with ROLLBACK. Any failure
-- raises an exception that names the failed check. The SELECT before ROLLBACK
-- returns the same PASS lines as rows.

BEGIN;

SELECT set_config('regress.uid', coalesce((SELECT id::text FROM public.profiles ORDER BY id LIMIT 1), ''), true);
SELECT set_config('regress.other', gen_random_uuid()::text, true);
SELECT set_config('regress.conv', gen_random_uuid()::text, true);
SELECT set_config('regress.log', '', true);
SELECT set_config(
  'regress.claims_auth',
  json_build_object('sub', current_setting('regress.uid'), 'role', 'authenticated')::text,
  true
);

-- Fixture and baseline counts, as the session role (bypasses RLS).
DO $$
DECLARE
  v_uid uuid;
BEGIN
  IF current_setting('regress.uid') = '' THEN
    RAISE EXCEPTION 'SETUP: public.profiles has no rows to test against';
  END IF;
  v_uid := current_setting('regress.uid')::uuid;

  INSERT INTO public.ai_conversations (id, user_id)
  VALUES (current_setting('regress.conv')::uuid, v_uid);
  INSERT INTO public.ai_messages (conversation_id, user_id, role, content)
  VALUES (current_setting('regress.conv')::uuid, v_uid, 'user', 'regress-359');

  PERFORM set_config('regress.n_ai',
    (SELECT count(*)::text FROM public.ai_messages WHERE user_id = v_uid), true);
  PERFORM set_config('regress.n_reviews',
    (SELECT count(*)::text FROM public.reviews WHERE user_id = v_uid), true);
  PERFORM set_config('regress.n_tracked',
    (SELECT count(*)::text FROM public.tracked_recruitments WHERE user_id = v_uid), true);
END
$$;

-- 1 + 2. authenticated: writes refused, own rows readable.
SET LOCAL ROLE authenticated;
SELECT set_config('request.jwt.claims', current_setting('regress.claims_auth'), true);
SELECT set_config('request.jwt.claim.sub', current_setting('regress.uid'), true);

DO $$
DECLARE
  v_uid uuid := current_setting('regress.uid')::uuid;
  v_msg text;
  v_n bigint;
  v_line text;
BEGIN
  IF auth.uid() IS DISTINCT FROM v_uid THEN
    RAISE EXCEPTION 'SETUP: auth.uid() is %, expected %', auth.uid(), v_uid;
  END IF;

  -- ai_messages
  BEGIN
    INSERT INTO public.ai_messages (conversation_id, user_id, role, content)
    VALUES (current_setting('regress.conv')::uuid, v_uid, 'user', 'regress-359-client');
    RAISE EXCEPTION 'FAIL 1a: authenticated inserted into ai_messages';
  EXCEPTION WHEN insufficient_privilege THEN
    GET STACKED DIAGNOSTICS v_msg = MESSAGE_TEXT;
    IF v_msg NOT LIKE '%row-level security%' THEN
      RAISE EXCEPTION 'FAIL 1a: ai_messages insert refused, but not by RLS: %', v_msg;
    END IF;
  END;
  v_line := 'PASS 1a: authenticated INSERT into ai_messages refused by RLS';
  RAISE NOTICE '%', v_line;
  PERFORM set_config('regress.log', current_setting('regress.log') || v_line || E'\n', true);

  -- reviews
  BEGIN
    INSERT INTO public.reviews (user_id, rating, comment) VALUES (v_uid, 5, 'regress-359-client');
    RAISE EXCEPTION 'FAIL 1b: authenticated inserted into reviews';
  EXCEPTION WHEN insufficient_privilege THEN
    GET STACKED DIAGNOSTICS v_msg = MESSAGE_TEXT;
    IF v_msg NOT LIKE '%row-level security%' THEN
      RAISE EXCEPTION 'FAIL 1b: reviews insert refused, but not by RLS: %', v_msg;
    END IF;
  END;
  v_line := 'PASS 1b: authenticated INSERT into reviews refused by RLS';
  RAISE NOTICE '%', v_line;
  PERFORM set_config('regress.log', current_setting('regress.log') || v_line || E'\n', true);

  -- tracked_recruitments
  BEGIN
    INSERT INTO public.tracked_recruitments (user_id, recruitment_id)
    VALUES (v_uid, gen_random_uuid());
    RAISE EXCEPTION 'FAIL 1c: authenticated inserted into tracked_recruitments';
  EXCEPTION WHEN insufficient_privilege THEN
    GET STACKED DIAGNOSTICS v_msg = MESSAGE_TEXT;
    IF v_msg NOT LIKE '%row-level security%' THEN
      RAISE EXCEPTION 'FAIL 1c: tracked_recruitments insert refused, but not by RLS: %', v_msg;
    END IF;
  END;
  v_line := 'PASS 1c: authenticated INSERT into tracked_recruitments refused by RLS';
  RAISE NOTICE '%', v_line;
  PERFORM set_config('regress.log', current_setting('regress.log') || v_line || E'\n', true);

  -- own-row reads
  SELECT count(*) INTO v_n FROM public.ai_messages WHERE user_id = v_uid;
  IF v_n < 1 OR v_n <> current_setting('regress.n_ai')::bigint THEN
    RAISE EXCEPTION 'FAIL 2a: owner sees % of % own ai_messages rows', v_n, current_setting('regress.n_ai');
  END IF;
  v_line := format('PASS 2a: owner SELECT on ai_messages returns own rows (%s)', v_n);
  RAISE NOTICE '%', v_line;
  PERFORM set_config('regress.log', current_setting('regress.log') || v_line || E'\n', true);

  SELECT count(*) INTO v_n FROM public.reviews WHERE user_id = v_uid;
  IF v_n <> current_setting('regress.n_reviews')::bigint THEN
    RAISE EXCEPTION 'FAIL 2b: owner sees % of % own reviews rows', v_n, current_setting('regress.n_reviews');
  END IF;
  SELECT count(*) INTO v_n FROM public.tracked_recruitments WHERE user_id = v_uid;
  IF v_n <> current_setting('regress.n_tracked')::bigint THEN
    RAISE EXCEPTION 'FAIL 2b: owner sees % of % own tracked_recruitments rows', v_n, current_setting('regress.n_tracked');
  END IF;
  v_line := 'PASS 2b: owner SELECT on reviews and tracked_recruitments returns own rows';
  RAISE NOTICE '%', v_line;
  PERFORM set_config('regress.log', current_setting('regress.log') || v_line || E'\n', true);
END
$$;

-- 2c. a different user sees none of the first user's ai_messages.
SELECT set_config(
  'request.jwt.claims',
  json_build_object('sub', current_setting('regress.other'), 'role', 'authenticated')::text,
  true
);
SELECT set_config('request.jwt.claim.sub', current_setting('regress.other'), true);

DO $$
DECLARE
  v_n bigint;
  v_line text;
BEGIN
  SELECT count(*) INTO v_n FROM public.ai_messages
   WHERE conversation_id = current_setting('regress.conv')::uuid;
  IF v_n <> 0 THEN
    RAISE EXCEPTION 'FAIL 2c: another user sees % ai_messages rows of the owner', v_n;
  END IF;
  v_line := 'PASS 2c: another user sees none of the owner''s ai_messages';
  RAISE NOTICE '%', v_line;
  PERFORM set_config('regress.log', current_setting('regress.log') || v_line || E'\n', true);
END
$$;

RESET ROLE;

-- 3. anon: permission denied on insert; no write privilege anywhere in public.
SET LOCAL ROLE anon;
SELECT set_config('request.jwt.claims', '{"role":"anon"}', true);
SELECT set_config('request.jwt.claim.sub', '', true);

DO $$
DECLARE
  v_table text;
  v_msg text;
  v_found text;
  v_line text;
BEGIN
  FOREACH v_table IN ARRAY ARRAY['ai_messages', 'reviews', 'tracked_recruitments'] LOOP
    BEGIN
      EXECUTE format('INSERT INTO public.%I DEFAULT VALUES', v_table);
      RAISE EXCEPTION 'FAIL 3a: anon inserted into %', v_table;
    EXCEPTION WHEN insufficient_privilege THEN
      GET STACKED DIAGNOSTICS v_msg = MESSAGE_TEXT;
      IF v_msg NOT LIKE 'permission denied%' THEN
        RAISE EXCEPTION 'FAIL 3a: anon insert into % refused, but not by a missing grant: %', v_table, v_msg;
      END IF;
    END;
  END LOOP;
  v_line := 'PASS 3a: anon INSERT into ai_messages, reviews, tracked_recruitments -> permission denied';
  RAISE NOTICE '%', v_line;
  PERFORM set_config('regress.log', current_setting('regress.log') || v_line || E'\n', true);

  SELECT string_agg(c.relname, ', ' ORDER BY c.relname)
    INTO v_found
    FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
   WHERE n.nspname = 'public'
     AND c.relkind IN ('r', 'p')
     AND (has_table_privilege('anon', c.oid, 'INSERT')
       OR has_table_privilege('anon', c.oid, 'UPDATE')
       OR has_table_privilege('anon', c.oid, 'DELETE')
       OR has_table_privilege('anon', c.oid, 'TRUNCATE'));
  IF v_found IS NOT NULL THEN
    RAISE EXCEPTION 'FAIL 3b: anon can still write: %', v_found;
  END IF;
  v_line := 'PASS 3b: anon holds no INSERT/UPDATE/DELETE/TRUNCATE on any table in public';
  RAISE NOTICE '%', v_line;
  PERFORM set_config('regress.log', current_setting('regress.log') || v_line || E'\n', true);
END
$$;

RESET ROLE;

SELECT unnest(string_to_array(trim(trailing E'\n' from current_setting('regress.log')), E'\n')) AS result;

ROLLBACK;
