-- regression_320_elig_extract_1.sql
--
-- Behavioural PostgreSQL regression for migration 320 (ELIG-EXTRACT-1):
-- store_document_extraction_pages, the batch writer of a resumable
-- text_extract job. Assumes migrations up to 320 are applied.
--
-- Proves:
--   1. A first batch (p_replace) drops the document's old pages, stores its
--      own, puts the SAME job back to 'queued' with the metrics, and leaves
--      the document 'processing'.
--   2. A later batch appends; a page sent twice is stored once (upsert by
--      (document_id, page_number)).
--   3. The last batch (p_complete) finalizes: job 'succeeded' with
--      finished_at, document 'processed', every page stored once, in order.
--   4. A job that is not running, or an archived document, is refused
--      without writing anything.
--   5. finalize_document_extraction (202) still replaces all pages.
--   6. anon / authenticated cannot execute the function.
--
-- Usage:  psql "$DATABASE_URL" -f regression_320_elig_extract_1.sql
-- Expected: PASS notices, no errors. Runs in a rolled-back transaction.

\set ON_ERROR_STOP on

BEGIN;

insert into public.document_assets
  (id, scope, document_kind, original_filename, mime_type, storage_bucket, storage_path,
   content_hash, status, visibility)
values
  ('32000000-0000-0000-0000-0000000000d1'::uuid, 'admin_exam_intelligence', 'notification',
   'rg320.pdf', 'application/pdf', 'b', 'p/rg320.pdf', 'rg320-h1', 'processing', 'admin_only'),
  ('32000000-0000-0000-0000-0000000000d2'::uuid, 'admin_exam_intelligence', 'notification',
   'rg320b.pdf', 'application/pdf', 'b', 'p/rg320b.pdf', 'rg320-h2', 'archived', 'admin_only');

insert into public.document_processing_jobs (id, document_id, job_type, status, attempt_count)
values
  ('32000000-0000-0000-0000-0000000000a1'::uuid, '32000000-0000-0000-0000-0000000000d1'::uuid,
   'text_extract', 'running', 1),
  ('32000000-0000-0000-0000-0000000000a2'::uuid, '32000000-0000-0000-0000-0000000000d2'::uuid,
   'text_extract', 'running', 1);

-- A stale page from an earlier extraction of the same document.
insert into public.document_pages (document_id, page_number, text_content, char_count, extraction_status)
values ('32000000-0000-0000-0000-0000000000d1'::uuid, 9, 'stale', 5, 'extracted');

DO $$
DECLARE
  d  constant uuid := '32000000-0000-0000-0000-0000000000d1';
  j  constant uuid := '32000000-0000-0000-0000-0000000000a1';
  r  jsonb;
  v_status text;
  v_doc text;
  v_pages int[];
  v_text text;
BEGIN
  -- 1. First batch: pages 1-2, replace, not complete.
  r := public.store_document_extraction_pages(
    j, d,
    '[{"page_number":1,"text_content":"one","char_count":3,"extraction_status":"extracted","metadata":{}},
      {"page_number":2,"text_content":"","char_count":0,"extraction_status":"empty","metadata":{}}]'::jsonb,
    true, false, 'succeeded', null, null,
    '{"next_page":3,"stored_page_count":2,"page_count":4}'::jsonb, 'pypdf', 'v1');
  IF NOT (r->>'ok')::boolean OR (r->>'stored_page_count')::int <> 2 THEN
    RAISE EXCEPTION 'FAIL 1: first batch returned %', r;
  END IF;
  SELECT status INTO v_status FROM public.document_processing_jobs WHERE id = j;
  SELECT status INTO v_doc FROM public.document_assets WHERE id = d;
  IF v_status <> 'queued' OR v_doc <> 'processing' THEN
    RAISE EXCEPTION 'FAIL 1: job % / document % after a partial batch', v_status, v_doc;
  END IF;
  IF (SELECT metrics->>'next_page' FROM public.document_processing_jobs WHERE id = j) <> '3' THEN
    RAISE EXCEPTION 'FAIL 1: metrics not stored';
  END IF;
  IF EXISTS (SELECT 1 FROM public.document_pages WHERE document_id = d AND page_number = 9) THEN
    RAISE EXCEPTION 'FAIL 1: stale page survived the replace';
  END IF;
  RAISE NOTICE 'PASS 1: first batch replaced old pages and requeued the same job';

  -- 2. Next run claims the job again; page 2 re-sent with text, page 3 new.
  UPDATE public.document_processing_jobs SET status = 'running' WHERE id = j;
  r := public.store_document_extraction_pages(
    j, d,
    '[{"page_number":2,"text_content":"two","char_count":3,"extraction_status":"extracted","metadata":{}},
      {"page_number":3,"text_content":"three","char_count":5,"extraction_status":"extracted","metadata":{}}]'::jsonb,
    false, false, 'succeeded', null, null, '{"next_page":4}'::jsonb, 'pypdf', 'v1');
  IF (r->>'stored_page_count')::int <> 3 THEN
    RAISE EXCEPTION 'FAIL 2: expected 3 pages stored, got %', r;
  END IF;
  SELECT text_content INTO v_text FROM public.document_pages WHERE document_id = d AND page_number = 2;
  IF v_text <> 'two' THEN
    RAISE EXCEPTION 'FAIL 2: page 2 not upserted (%).', v_text;
  END IF;
  RAISE NOTICE 'PASS 2: later batch appended; a page sent twice is stored once';

  -- 3. Last batch completes.
  UPDATE public.document_processing_jobs SET status = 'running' WHERE id = j;
  r := public.store_document_extraction_pages(
    j, d,
    '[{"page_number":4,"text_content":"four","char_count":4,"extraction_status":"extracted","metadata":{}}]'::jsonb,
    false, true, 'succeeded', null, null, '{"stored_page_count":4,"page_count":4}'::jsonb, 'pypdf', 'v1');
  SELECT status INTO v_status FROM public.document_processing_jobs WHERE id = j AND finished_at IS NOT NULL;
  SELECT status INTO v_doc FROM public.document_assets WHERE id = d;
  SELECT array_agg(page_number ORDER BY page_number) INTO v_pages FROM public.document_pages WHERE document_id = d;
  IF v_status IS DISTINCT FROM 'succeeded' OR v_doc <> 'processed' OR v_pages <> ARRAY[1,2,3,4] THEN
    RAISE EXCEPTION 'FAIL 3: job % document % pages %', v_status, v_doc, v_pages;
  END IF;
  RAISE NOTICE 'PASS 3: last batch finalized job and document; pages 1-4 stored once';

  -- 4. Refusals write nothing.
  r := public.store_document_extraction_pages(
    j, d, '[{"page_number":5,"text_content":"x","char_count":1,"extraction_status":"extracted"}]'::jsonb,
    false, false);
  IF (r->>'ok')::boolean OR r->>'reason' <> 'job_not_found_or_not_running' THEN
    RAISE EXCEPTION 'FAIL 4: a finished job was accepted: %', r;
  END IF;
  r := public.store_document_extraction_pages(
    '32000000-0000-0000-0000-0000000000a2', '32000000-0000-0000-0000-0000000000d2',
    '[{"page_number":1,"text_content":"x","char_count":1,"extraction_status":"extracted"}]'::jsonb,
    true, true);
  IF (r->>'ok')::boolean OR r->>'reason' <> 'document_archived' THEN
    RAISE EXCEPTION 'FAIL 4: an archived document was accepted: %', r;
  END IF;
  IF EXISTS (SELECT 1 FROM public.document_pages
              WHERE document_id IN ('32000000-0000-0000-0000-0000000000d2') OR (document_id = d AND page_number = 5)) THEN
    RAISE EXCEPTION 'FAIL 4: a refused call wrote pages';
  END IF;
  RAISE NOTICE 'PASS 4: not-running job and archived document refused without writes';

  -- 5. The one-run finalize still replaces every page.
  UPDATE public.document_processing_jobs SET status = 'running' WHERE id = j;
  r := public.finalize_document_extraction(
    j, d, '[{"page_number":1,"text_content":"only","char_count":4,"extraction_status":"extracted"}]'::jsonb,
    'succeeded', null, null, '{}'::jsonb, 'pypdf', 'v1');
  SELECT array_agg(page_number ORDER BY page_number) INTO v_pages FROM public.document_pages WHERE document_id = d;
  IF v_pages <> ARRAY[1] THEN
    RAISE EXCEPTION 'FAIL 5: finalize_document_extraction left pages %', v_pages;
  END IF;
  RAISE NOTICE 'PASS 5: finalize_document_extraction still replaces all pages';

  -- 6. Grants.
  IF has_function_privilege('anon',
       'public.store_document_extraction_pages(uuid, uuid, jsonb, boolean, boolean, text, text, text, jsonb, text, text)',
       'EXECUTE')
     OR has_function_privilege('authenticated',
       'public.store_document_extraction_pages(uuid, uuid, jsonb, boolean, boolean, text, text, text, jsonb, text, text)',
       'EXECUTE')
     OR NOT has_function_privilege('service_role',
       'public.store_document_extraction_pages(uuid, uuid, jsonb, boolean, boolean, text, text, text, jsonb, text, text)',
       'EXECUTE') THEN
    RAISE EXCEPTION 'FAIL 6: grants are wrong';
  END IF;
  RAISE NOTICE 'PASS 6: service_role only';
END $$;

ROLLBACK;
