-- Migration 345: IPL-2 — practice check lock + assisted flag on mock_attempt_responses.
--
-- Additive only: two columns (plus a PostgREST schema reload). No index,
-- backfill, policy, grant or function change. Both columns are server-owned:
-- every writer uses the service role (FastAPI), and migration 344 (SEC-FIX-1d)
-- leaves clients SELECT-only on this table, so neither is client-writable.
--
--   checked_at  IPL-b. Set once by POST .../questions/{qid}/check on an
--               interactive_practice attempt (learn / practise). Once set,
--               save_answer refuses further changes to the row's answer.
--   assisted    IPL-g. Server-written flag for a row answered with help (hint,
--               step reveal). Nothing writes it in IPL-2; IPL-6 / IPL-7 will,
--               and IPL-6 reads it to exclude assisted rows from mastery.

BEGIN;

ALTER TABLE public.mock_attempt_responses
  ADD COLUMN IF NOT EXISTS checked_at timestamptz NULL,
  ADD COLUMN IF NOT EXISTS assisted boolean NOT NULL DEFAULT false;

COMMENT ON COLUMN public.mock_attempt_responses.checked_at IS
  'IPL-b: when the learner checked this answer in interactive practice; the answer is locked once set. Server-written only.';
COMMENT ON COLUMN public.mock_attempt_responses.assisted IS
  'IPL-g: answered with server-recorded help (hint / step reveal). Server-written only; read by mastery from IPL-6.';

COMMIT;

-- PostgREST must see the new columns before FastAPI reads/writes them.
SELECT pg_notify('pgrst', 'reload schema');
