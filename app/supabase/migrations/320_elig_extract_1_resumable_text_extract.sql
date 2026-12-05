-- Migration 320: ELIG-EXTRACT-1 — resumable server text extraction.
--
-- Adds store_document_extraction_pages(), the batch writer for a text_extract
-- job that needs more than one run (EXTRACT_TIMEOUT_SECONDS = 30 per run).
-- finalize_document_extraction (202) and replace_document_pages (113) are
-- unchanged: a document that is extracted in one run still goes through 202's
-- replace-all finalize, exactly as before.
--
-- One SECURITY DEFINER transaction per batch:
--   1. Locks the document_assets row (FOR UPDATE); aborts with
--      reason=document_archived / document_missing without writing anything.
--   2. Locks the job row: it must be this document's running text_extract job.
--   3. p_replace = true (the run started at page 1): deletes the document's
--      page rows first, so a job that starts over never mixes with old pages.
--   4. Upserts the batch by (document_id, page_number) — the unique key from
--      migration 113 — so a page written twice is stored once.
--   5. p_complete = true: the job takes p_status ('succeeded' | 'failed') with
--      finished_at, and the document becomes 'processed' / 'failed'.
--      p_complete = false: the job goes back to 'queued' (not failed) with the
--      progress in p_metrics, and the document stays 'processing'; the next
--      run claims the same job and continues from the first page not stored.
--   6. Returns {"ok": true, "stored_page_count": <pages now stored>}.
--
-- Applied version: 320 = MAX(main)+1 (current max is 319); no open PR adds a
-- migration. Grants mirror 202: service_role only.

CREATE OR REPLACE FUNCTION public.store_document_extraction_pages(
    p_job_id         uuid,
    p_document_id    uuid,
    p_pages          jsonb,         -- array of {page_number, text_content, char_count, extraction_status, metadata}
    p_replace        boolean,       -- true: delete the document's pages before writing this batch
    p_complete       boolean,       -- true: finalize the job and the document
    p_status         text    DEFAULT 'succeeded',   -- when p_complete: 'succeeded' | 'failed'
    p_error_code     text    DEFAULT NULL,
    p_error_message  text    DEFAULT NULL,
    p_metrics        jsonb   DEFAULT NULL,
    p_parser_engine  text    DEFAULT NULL,
    p_parser_version text    DEFAULT NULL
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_doc     document_assets%ROWTYPE;
    v_job_id  uuid;
    v_now     timestamptz := now();
    v_updated int;
    v_stored  int;
BEGIN
    IF p_complete AND p_status NOT IN ('succeeded', 'failed') THEN
        RAISE EXCEPTION 'store_document_extraction_pages: invalid p_status %', p_status;
    END IF;

    SELECT * INTO v_doc
      FROM public.document_assets
     WHERE id = p_document_id
       FOR UPDATE;
    IF NOT FOUND THEN
        RETURN jsonb_build_object('ok', false, 'reason', 'document_missing');
    END IF;
    IF v_doc.status = 'archived' THEN
        RETURN jsonb_build_object('ok', false, 'reason', 'document_archived');
    END IF;

    SELECT id INTO v_job_id
      FROM public.document_processing_jobs
     WHERE id          = p_job_id
       AND document_id = p_document_id
       AND job_type    = 'text_extract'
       AND status      = 'running'
       FOR UPDATE;
    IF NOT FOUND THEN
        RETURN jsonb_build_object('ok', false, 'reason', 'job_not_found_or_not_running');
    END IF;

    IF p_replace THEN
        DELETE FROM public.document_pages WHERE document_id = p_document_id;
    END IF;

    IF p_pages IS NOT NULL AND jsonb_array_length(p_pages) > 0 THEN
        INSERT INTO public.document_pages
            (document_id, page_number, text_content, char_count,
             extraction_status, parser_engine, parser_version, metadata)
        SELECT
            p_document_id,
            (p ->> 'page_number')::int,
            coalesce(p ->> 'text_content', ''),
            coalesce((p ->> 'char_count')::int, 0),
            coalesce(p ->> 'extraction_status', 'extracted'),
            p_parser_engine,
            p_parser_version,
            coalesce((p -> 'metadata')::jsonb, '{}'::jsonb)
        FROM jsonb_array_elements(p_pages) AS p
        ON CONFLICT (document_id, page_number) DO UPDATE
           SET text_content      = EXCLUDED.text_content,
               char_count        = EXCLUDED.char_count,
               extraction_status = EXCLUDED.extraction_status,
               parser_engine     = EXCLUDED.parser_engine,
               parser_version    = EXCLUDED.parser_version,
               metadata          = EXCLUDED.metadata;
    END IF;

    IF p_complete THEN
        UPDATE public.document_processing_jobs
           SET status        = p_status,
               finished_at   = v_now,
               error_code    = p_error_code,
               error_message = p_error_message,
               metrics       = coalesce(p_metrics, '{}'::jsonb)
         WHERE id = p_job_id;
    ELSE
        -- Progress, not failure: the same job is claimed again by the next run.
        UPDATE public.document_processing_jobs
           SET status        = 'queued',
               finished_at   = NULL,
               error_code    = NULL,
               error_message = NULL,
               metrics       = coalesce(p_metrics, '{}'::jsonb)
         WHERE id = p_job_id;
    END IF;
    GET DIAGNOSTICS v_updated = ROW_COUNT;
    IF v_updated != 1 THEN
        RAISE EXCEPTION 'store_document_extraction_pages: expected 1 job update, got %', v_updated;
    END IF;

    IF p_complete THEN
        UPDATE public.document_assets
           SET status = CASE WHEN p_status = 'succeeded' THEN 'processed' ELSE 'failed' END
         WHERE id = p_document_id
           AND status != 'archived';
    END IF;

    SELECT count(*) INTO v_stored FROM public.document_pages WHERE document_id = p_document_id;
    RETURN jsonb_build_object('ok', true, 'stored_page_count', v_stored);
END;
$$;

REVOKE ALL ON FUNCTION public.store_document_extraction_pages(
    uuid, uuid, jsonb, boolean, boolean, text, text, text, jsonb, text, text
) FROM public, anon, authenticated;

GRANT EXECUTE ON FUNCTION public.store_document_extraction_pages(
    uuid, uuid, jsonb, boolean, boolean, text, text, text, jsonb, text, text
) TO service_role;

notify pgrst, 'reload schema';
