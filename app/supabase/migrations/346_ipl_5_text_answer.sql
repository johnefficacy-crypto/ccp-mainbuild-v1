-- Migration 346: IPL-5 — typed answer for text_entry practice items.
--
-- Additive only: one nullable column (plus a PostgREST schema reload). No
-- index, backfill, policy, grant or function change. The column is
-- server-owned: every writer uses the service role (FastAPI save_answer), and
-- migration 344 (SEC-FIX-1d) leaves clients SELECT-only on this table, so it
-- is not client-writable.
--
--   text_answer  IPL-5. The learner's typed answer for an item whose frozen
--                snapshot carries interaction.kind = 'text_entry'. Graded on
--                the frozen accepted forms; locked by checked_at (IPL-b) like
--                every other answer field. NULL for every other item.

BEGIN;

ALTER TABLE public.mock_attempt_responses
  ADD COLUMN IF NOT EXISTS text_answer text NULL;

COMMENT ON COLUMN public.mock_attempt_responses.text_answer IS
  'IPL-5: typed answer for a text_entry practice item, graded on the frozen accepted forms. Server-written only.';

COMMIT;

-- PostgREST must see the new column before FastAPI reads/writes it.
SELECT pg_notify('pgrst', 'reload schema');
