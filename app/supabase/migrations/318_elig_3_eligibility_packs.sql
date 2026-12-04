-- 318_elig_3_eligibility_packs.sql
--
-- ELIG-3 — eligibility rule packs (decisions ELIG-D13, ELIG-D14, ELIG-D15).
--
-- Additive, one transaction:
--   A. evidence_quote / evidence_verified_at / pack_import_id on both rule
--      tables. The evidence fields are material: a verified rule cannot change
--      them and stay verified (257 §B and 315 §G triggers, extended), and a
--      change to what the evidence supports clears evidence_verified_at.
--   B. eligibility_pack_imports — one row per staged pack. RLS on,
--      service-role only (as cgpa_conversion_formulas, 315 §C).
--   C. The four review functions gain p_review_mode text DEFAULT 'two_person'.
--      'two_person' is byte-for-byte the gate that was there. 'single_operator'
--      lets the reviewer be the author only for pack content the server has
--      machine-checked; every other gate still applies; the audit row records
--      the mode. The application additionally gates single_operator behind
--      ELIG_SINGLE_OPERATOR_REVIEW.
--   D. commit_eligibility_pack() — applies a ready import in one transaction.
--
-- A function cannot gain a parameter in place, so each review function is
-- dropped and re-created with the seventh, defaulted parameter. Existing
-- six-argument calls resolve to it unchanged. Grants are re-applied.

BEGIN;

-- ── B. eligibility_pack_imports (created first: the rule tables reference it) ─
create table if not exists public.eligibility_pack_imports (
  id            uuid primary key default gen_random_uuid(),
  exam_id       uuid not null references public.exams(id) on delete cascade,
  exam_cycle_id uuid not null references public.exam_cycles(id) on delete cascade,
  pack_sha256   text not null check (pack_sha256 ~ '^[0-9a-f]{64}$'),
  pdf_sha256    text not null check (pdf_sha256 ~ '^[0-9a-f]{64}$'),
  document_id   uuid references public.document_assets(id) on delete restrict,
  status        text not null default 'staged'
    check (status in ('staged','awaiting_extraction','ready','committed','failed','superseded')),
  pack          jsonb not null,
  report        jsonb not null default '{}'::jsonb,
  created_by    uuid references auth.users(id) on delete set null,
  created_at    timestamptz not null default now(),
  updated_at    timestamptz not null default now(),
  committed_at  timestamptz
);

-- Re-staging the same pack for the same cycle finds the live import.
create unique index if not exists eligibility_pack_imports_live_uidx
  on public.eligibility_pack_imports(exam_cycle_id, pack_sha256)
  where status in ('staged','awaiting_extraction','ready','committed');
create index if not exists idx_eligibility_pack_imports_cycle
  on public.eligibility_pack_imports(exam_cycle_id);
create index if not exists idx_eligibility_pack_imports_document
  on public.eligibility_pack_imports(document_id) where document_id is not null;

alter table public.eligibility_pack_imports enable row level security;
revoke all on table public.eligibility_pack_imports from anon, authenticated;
grant all on table public.eligibility_pack_imports to service_role;

-- ── A. Evidence columns ─────────────────────────────────────────────────────
alter table public.exam_eligibility_rules add column if not exists evidence_quote text;
alter table public.exam_eligibility_rules add column if not exists evidence_verified_at timestamptz;
alter table public.exam_eligibility_rules
  add column if not exists pack_import_id uuid
    references public.eligibility_pack_imports(id) on delete set null;

alter table public.exam_cycle_stream_eligibility add column if not exists evidence_quote text;
alter table public.exam_cycle_stream_eligibility add column if not exists evidence_verified_at timestamptz;
alter table public.exam_cycle_stream_eligibility
  add column if not exists pack_import_id uuid
    references public.eligibility_pack_imports(id) on delete set null;

create index if not exists idx_eer_pack_import
  on public.exam_eligibility_rules(pack_import_id) where pack_import_id is not null;
create index if not exists idx_ecse_pack_import
  on public.exam_cycle_stream_eligibility(pack_import_id) where pack_import_id is not null;

-- A.1 Cycle rules: 315 §G.1's watched list plus the evidence fields. A change
--     to what the evidence supports (value, key, document, pages, quote) that
--     does not itself re-stamp evidence_verified_at clears it: the machine
--     check was for the old content.
create or replace function public._ecse_block_verified_material_edit()
returns trigger language plpgsql as $fn$
begin
  if old.reviewer_status = 'verified'
     and new.reviewer_status = 'verified'
     and (
          old.exam_cycle_id        is distinct from new.exam_cycle_id
       or old.scope                is distinct from new.scope
       or old.rule_type            is distinct from new.rule_type
       or old.stream_id            is distinct from new.stream_id
       or old.value_num            is distinct from new.value_num
       or old.value_text           is distinct from new.value_text
       or old.value_json           is distinct from new.value_json
       or old.is_knockout          is distinct from new.is_knockout
       or old.cutoff_date_basis    is distinct from new.cutoff_date_basis
       or old.cutoff_date          is distinct from new.cutoff_date
       or old.source_document_id   is distinct from new.source_document_id
       or old.source_page_start    is distinct from new.source_page_start
       or old.source_page_end      is distinct from new.source_page_end
       or old.explainer            is distinct from new.explainer
       or old.clause_ref           is distinct from new.clause_ref
       or old.worked_example       is distinct from new.worked_example
       or old.evidence_quote       is distinct from new.evidence_quote
       or old.evidence_verified_at is distinct from new.evidence_verified_at
     ) then
    raise exception
      'exam_cycle_stream_eligibility: cannot mutate material fields of a verified rule '
      'without demoting it first (set reviewer_status away from verified)'
      using errcode = 'P0422';
  end if;
  if old.evidence_verified_at is not null
     and new.evidence_verified_at is not distinct from old.evidence_verified_at
     and (
          old.exam_cycle_id      is distinct from new.exam_cycle_id
       or old.scope              is distinct from new.scope
       or old.rule_type          is distinct from new.rule_type
       or old.stream_id          is distinct from new.stream_id
       or old.value_num          is distinct from new.value_num
       or old.value_text         is distinct from new.value_text
       or old.value_json         is distinct from new.value_json
       or old.source_document_id is distinct from new.source_document_id
       or old.source_page_start  is distinct from new.source_page_start
       or old.source_page_end    is distinct from new.source_page_end
       or old.evidence_quote     is distinct from new.evidence_quote
     ) then
    new.evidence_verified_at := null;
  end if;
  return new;
end;
$fn$;

-- A.2 Baseline rules: 315 §G.1b's watched list plus the evidence fields.
create or replace function public._exam_eligibility_rules_block_verified_material_edit()
returns trigger
language plpgsql as $fn$
begin
  if old.reviewer_status = 'verified'
     and new.reviewer_status = 'verified'
     and (
          old.scope                is distinct from new.scope
       or old.rule_type            is distinct from new.rule_type
       or old.stream_id            is distinct from new.stream_id
       or old.value_num            is distinct from new.value_num
       or old.value_text           is distinct from new.value_text
       or old.value_json           is distinct from new.value_json
       or old.is_knockout          is distinct from new.is_knockout
       or old.source_document_id   is distinct from new.source_document_id
       or old.source_page_start    is distinct from new.source_page_start
       or old.source_page_end      is distinct from new.source_page_end
       or old.explainer            is distinct from new.explainer
       or old.clause_ref           is distinct from new.clause_ref
       or old.worked_example       is distinct from new.worked_example
       or old.evidence_quote       is distinct from new.evidence_quote
       or old.evidence_verified_at is distinct from new.evidence_verified_at
     ) then
    raise exception
      'exam_eligibility_rules: cannot mutate material fields of a verified rule '
      'without demoting it first (set reviewer_status away from verified)'
      using errcode = 'P0422';
  end if;
  if old.evidence_verified_at is not null
     and new.evidence_verified_at is not distinct from old.evidence_verified_at
     and (
          old.scope              is distinct from new.scope
       or old.rule_type          is distinct from new.rule_type
       or old.stream_id          is distinct from new.stream_id
       or old.value_num          is distinct from new.value_num
       or old.value_text         is distinct from new.value_text
       or old.value_json         is distinct from new.value_json
       or old.source_document_id is distinct from new.source_document_id
       or old.source_page_start  is distinct from new.source_page_start
       or old.source_page_end    is distinct from new.source_page_end
       or old.evidence_quote     is distinct from new.evidence_quote
     ) then
    new.evidence_verified_at := null;
  end if;
  return new;
end;
$fn$;


-- ── C. Review functions with p_review_mode ──────────────────────────────────
-- Bodies are 257 §C / §D, 261 and 315 §G.2 with three changes each: the new
-- parameter, the mode gate (1b), the single_operator branch at the reviewer
-- separation check, and 'review_mode' in the audit row.

drop function if exists public.review_syllabus_document(text, text, text, text, text, text);

create or replace function public.review_syllabus_document(
    p_document_id     text,
    p_expected_status text,
    p_target_status   text,
    p_reason          text,
    p_actor_id        text,
    p_actor_email     text,
    p_review_mode     text DEFAULT 'two_person'
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_doc            syllabus_documents%ROWTYPE;
    v_asset          document_assets%ROWTYPE;
    v_audit_id       uuid;
    v_updated        syllabus_documents%ROWTYPE;
    v_reason_trimmed text;
    v_blocking       text[];
    v_page_count     integer;
BEGIN
    -- 1. Reason length gate (explicit NULL guard: trim(NULL)/length(NULL) are NULL).
    IF p_reason IS NULL THEN
        RAISE EXCEPTION 'invalid_reason: reason must not be null' USING ERRCODE = 'P0422';
    END IF;
    v_reason_trimmed := trim(p_reason);
    IF length(v_reason_trimmed) < 8 OR length(v_reason_trimmed) > 500 THEN
        RAISE EXCEPTION 'invalid_reason: reason must be 8-500 characters (got %)',
            length(v_reason_trimmed) USING ERRCODE = 'P0422';
    END IF;

    -- 1b. Review mode (ELIG-3, decision ELIG-D13). 'two_person' is the gate as
    --     it always was. 'single_operator' needs a longer reason here and, on a
    --     promotion to verified, machine-checked pack evidence (below).
    IF p_review_mode IS NULL OR p_review_mode NOT IN ('two_person', 'single_operator') THEN
        RAISE EXCEPTION 'invalid_review_mode: % is not a recognised review mode', p_review_mode
            USING ERRCODE = 'P0422';
    END IF;
    IF p_review_mode = 'single_operator' AND length(v_reason_trimmed) < 20 THEN
        RAISE EXCEPTION 'invalid_reason: single_operator review needs a reason of at least 20 characters (got %)',
            length(v_reason_trimmed) USING ERRCODE = 'P0422';
    END IF;

    -- 2. Target status must be a known value.
    IF p_target_status NOT IN ('verified', 'rejected', 'pending', 'superseded') THEN
        RAISE EXCEPTION 'invalid_target_status: % is not a recognised trust_status',
            p_target_status USING ERRCODE = 'P0422';
    END IF;

    -- 3. Lock the document row.
    SELECT * INTO v_doc
    FROM public.syllabus_documents
    WHERE id = p_document_id::uuid
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'not_found: syllabus_document % does not exist', p_document_id
            USING ERRCODE = 'P0404';
    END IF;

    -- 4. Concurrent-modification guard.
    IF v_doc.trust_status IS DISTINCT FROM p_expected_status THEN
        RAISE EXCEPTION 'concurrent_modification: expected trust_status=% but found %. Re-fetch and retry.',
            p_expected_status, v_doc.trust_status USING ERRCODE = 'P0409';
    END IF;

    -- 5. Transition matrix.
    IF NOT (
           (v_doc.trust_status = 'pending'    AND p_target_status IN ('verified', 'rejected'))
        OR (v_doc.trust_status = 'verified'   AND p_target_status IN ('rejected', 'superseded', 'pending'))
        OR (v_doc.trust_status = 'rejected'   AND p_target_status = 'pending')
        OR (v_doc.trust_status = 'superseded' AND p_target_status = 'pending')
    ) THEN
        RAISE EXCEPTION 'transition_not_allowed: % -> % is not a permitted transition',
            v_doc.trust_status, p_target_status USING ERRCODE = 'P0422';
    END IF;

    -- 6. Provenance gate for pending → verified (validated + LOCKED document).
    IF v_doc.trust_status = 'pending' AND p_target_status = 'verified' THEN
        v_blocking := ARRAY[]::text[];

        IF v_doc.source_document_id IS NULL THEN
            v_blocking := v_blocking || ARRAY['source_document_id_missing'];
        ELSE
            SELECT * INTO v_asset
            FROM public.document_assets
            WHERE id = v_doc.source_document_id
            FOR UPDATE;

            IF NOT FOUND THEN
                v_blocking := v_blocking || ARRAY['source_document_id_not_found'];
            ELSE
                IF v_asset.scope != 'admin_exam_intelligence' THEN
                    v_blocking := v_blocking || ARRAY['source_document_id_wrong_scope'];
                END IF;
                IF v_asset.document_kind NOT IN ('notification', 'corrigendum') THEN
                    v_blocking := v_blocking || ARRAY['source_document_id_wrong_kind'];
                END IF;
                IF v_asset.status != 'processed' THEN
                    v_blocking := v_blocking || ARRAY['source_document_id_not_processed'];
                END IF;
                IF v_asset.source_kind::text NOT IN ('official_archive', 'official_scan') THEN
                    v_blocking := v_blocking || ARRAY['source_document_id_untrusted_source_kind'];
                END IF;
                IF coalesce(trim(v_asset.storage_bucket), '') = ''
                   OR coalesce(trim(v_asset.storage_path), '') = '' THEN
                    v_blocking := v_blocking || ARRAY['source_document_id_no_storage'];
                END IF;
                IF (v_asset.metadata->>'exam_id') IS DISTINCT FROM v_doc.exam_id::text THEN
                    v_blocking := v_blocking || ARRAY['source_document_id_exam_mismatch'];
                END IF;
                IF v_doc.exam_cycle_id IS NOT NULL
                   AND (v_asset.metadata->>'exam_cycle_id') IS DISTINCT FROM v_doc.exam_cycle_id::text THEN
                    v_blocking := v_blocking || ARRAY['source_document_id_cycle_mismatch'];
                END IF;

                SELECT count(*) INTO v_page_count
                FROM public.document_pages
                WHERE document_id = v_asset.id
                  AND extraction_status = 'extracted';
                IF coalesce(v_page_count, 0) < 1 THEN
                    v_blocking := v_blocking || ARRAY['source_document_id_no_extracted_pages'];
                END IF;

                -- Reviewer separation: the actor cannot verify a document they
                -- uploaded, and it FAILS CLOSED when uploader attribution is
                -- absent — a legacy/manual asset with no uploaded_by cannot prove
                -- a second actor, so it must not be promotable.
                IF v_asset.uploaded_by IS NULL THEN
                    v_blocking := v_blocking || ARRAY['uploader_missing'];
                ELSIF p_review_mode = 'single_operator' THEN
                    -- One operator may verify only a document a committed pack
                    -- import registered for this exam.
                    IF NOT EXISTS (
                        SELECT 1 FROM public.eligibility_pack_imports i
                        WHERE i.document_id = v_asset.id
                          AND i.exam_id     = v_doc.exam_id
                          AND i.status      = 'committed'
                    ) THEN
                        v_blocking := v_blocking || ARRAY['single_operator_no_committed_pack_import'];
                    END IF;
                ELSIF v_asset.uploaded_by::text = p_actor_id THEN
                    v_blocking := v_blocking || ARRAY['reviewer_is_uploader'];
                END IF;
            END IF;
        END IF;

        IF array_length(v_blocking, 1) > 0 THEN
            RAISE EXCEPTION 'provenance_incomplete: blocking_fields=%',
                array_to_string(v_blocking, ',') USING ERRCODE = 'P0422';
        END IF;
    END IF;

    -- 7. Audit row in the same transaction.
    INSERT INTO public.admin_audit_logs (
        actor_id, actor_email, action, entity_type, entity_id, new_value, notes
    )
    VALUES (
        p_actor_id::uuid,
        p_actor_email,
        'exam_intel.cms.syllabus_document.review',
        'syllabus_document',
        p_document_id,
        jsonb_build_object(
            'from_status', p_expected_status,
            'to_status',   p_target_status,
            'reason',      v_reason_trimmed,
            'reviewed_by', p_actor_email,
            'reviewed_at', now()::text,
            'review_mode', p_review_mode
        ),
        'admin_exam_intel_cms'
    )
    RETURNING id INTO v_audit_id;

    -- 8. Apply the status change + reviewer attribution atomically.
    IF p_target_status = 'verified' THEN
        UPDATE public.syllabus_documents
        SET    trust_status   = p_target_status,
               reviewed_by     = p_actor_id::uuid,
               reviewed_at     = now(),
               reviewer_notes  = v_reason_trimmed,
               updated_at      = now()
        WHERE  id = p_document_id::uuid
        AND    trust_status = p_expected_status
        RETURNING * INTO v_updated;
    ELSE
        -- Moving away from verified (or any non-verify transition) clears the
        -- reviewer attribution so a non-verified row never claims a reviewer.
        UPDATE public.syllabus_documents
        SET    trust_status   = p_target_status,
               reviewed_by     = NULL,
               reviewed_at     = NULL,
               reviewer_notes  = NULL,
               updated_at      = now()
        WHERE  id = p_document_id::uuid
        AND    trust_status = p_expected_status
        RETURNING * INTO v_updated;
    END IF;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'concurrent_modification: zero rows updated after lock'
            USING ERRCODE = 'P0409';
    END IF;

    RETURN jsonb_build_object(
        'ok', true, 'audit_id', v_audit_id, 'row', to_jsonb(v_updated)
    );
END;
$$;

REVOKE EXECUTE ON FUNCTION public.review_syllabus_document(text, text, text, text, text, text, text) FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION public.review_syllabus_document(text, text, text, text, text, text, text) FROM anon;
REVOKE EXECUTE ON FUNCTION public.review_syllabus_document(text, text, text, text, text, text, text) FROM authenticated;
GRANT  EXECUTE ON FUNCTION public.review_syllabus_document(text, text, text, text, text, text, text) TO service_role;


drop function if exists public.review_exam_eligibility_rule(text, text, text, text, text, text);

create or replace function public.review_exam_eligibility_rule(
    p_rule_id         text,
    p_expected_status text,
    p_target_status   text,
    p_reason          text,
    p_actor_id        text,
    p_actor_email     text,
    p_review_mode     text DEFAULT 'two_person'
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_rule           exam_eligibility_rules%ROWTYPE;
    v_asset          document_assets%ROWTYPE;
    v_audit_id       uuid;
    v_updated        exam_eligibility_rules%ROWTYPE;
    v_reason_trimmed text;
    v_blocking       text[];
    v_sibling        text;
    v_syl_id         uuid;
    v_extracted_ct   integer;
    v_want_pages     integer;
BEGIN
    -- 1. Reason length gate.
    IF p_reason IS NULL THEN
        RAISE EXCEPTION 'invalid_reason: reason must not be null' USING ERRCODE = 'P0422';
    END IF;
    v_reason_trimmed := trim(p_reason);
    IF length(v_reason_trimmed) < 8 OR length(v_reason_trimmed) > 500 THEN
        RAISE EXCEPTION 'invalid_reason: reason must be 8-500 characters (got %)',
            length(v_reason_trimmed) USING ERRCODE = 'P0422';
    END IF;

    -- 1b. Review mode (ELIG-3, decision ELIG-D13). 'two_person' is the gate as
    --     it always was. 'single_operator' needs a longer reason here and, on a
    --     promotion to verified, machine-checked pack evidence (below).
    IF p_review_mode IS NULL OR p_review_mode NOT IN ('two_person', 'single_operator') THEN
        RAISE EXCEPTION 'invalid_review_mode: % is not a recognised review mode', p_review_mode
            USING ERRCODE = 'P0422';
    END IF;
    IF p_review_mode = 'single_operator' AND length(v_reason_trimmed) < 20 THEN
        RAISE EXCEPTION 'invalid_reason: single_operator review needs a reason of at least 20 characters (got %)',
            length(v_reason_trimmed) USING ERRCODE = 'P0422';
    END IF;

    -- 2. Target status must be a known value.
    IF p_target_status NOT IN ('draft', 'verified', 'archived') THEN
        RAISE EXCEPTION 'invalid_target_status: % is not a recognised reviewer_status',
            p_target_status USING ERRCODE = 'P0422';
    END IF;

    -- 3. Lock the rule row.
    SELECT * INTO v_rule
    FROM public.exam_eligibility_rules
    WHERE id = p_rule_id::uuid
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'not_found: rule % does not exist', p_rule_id
            USING ERRCODE = 'P0404';
    END IF;

    -- 4. Concurrent-modification guard.
    IF v_rule.reviewer_status IS DISTINCT FROM p_expected_status THEN
        RAISE EXCEPTION 'concurrent_modification: expected reviewer_status=% but found %. Re-fetch and retry.',
            p_expected_status, v_rule.reviewer_status USING ERRCODE = 'P0409';
    END IF;

    -- 5. Transition matrix.
    IF NOT (
           (v_rule.reviewer_status = 'draft'    AND p_target_status IN ('verified', 'archived'))
        OR (v_rule.reviewer_status = 'verified' AND p_target_status IN ('draft', 'archived'))
        OR (v_rule.reviewer_status = 'archived' AND p_target_status = 'draft')
    ) THEN
        RAISE EXCEPTION 'transition_not_allowed: % -> % is not a permitted transition',
            v_rule.reviewer_status, p_target_status USING ERRCODE = 'P0422';
    END IF;

    -- 6. Verification gate for draft → verified.
    IF v_rule.reviewer_status = 'draft' AND p_target_status = 'verified' THEN
        -- Reviewer separation (independent of provenance completeness). FAILS
        -- CLOSED when creator attribution is absent — a legacy/manual draft with
        -- no created_by cannot prove a second reviewer, so it is not promotable.
        IF v_rule.created_by IS NULL THEN
            RAISE EXCEPTION 'creator_missing: rule has no created_by; cannot establish reviewer separation'
                USING ERRCODE = 'P0422';
        END IF;
        IF p_review_mode = 'single_operator' THEN
            -- One operator may verify only what the server has machine-checked:
            -- the rule came from a committed pack import and its evidence quote
            -- was found on the cited page(s) of the server-extracted document.
            IF v_rule.evidence_verified_at IS NULL OR v_rule.pack_import_id IS NULL THEN
                RAISE EXCEPTION 'single_operator_not_allowed: the rule has no machine-verified pack evidence'
                    USING ERRCODE = 'P0422';
            END IF;
            IF NOT EXISTS (
                SELECT 1 FROM public.eligibility_pack_imports i
                WHERE i.id = v_rule.pack_import_id AND i.status = 'committed'
            ) THEN
                RAISE EXCEPTION 'single_operator_not_allowed: the rule''s pack import is not committed'
                    USING ERRCODE = 'P0422';
            END IF;
        ELSIF v_rule.created_by::text = p_actor_id THEN
            RAISE EXCEPTION 'reviewer_is_creator: the rule author cannot verify their own rule'
                USING ERRCODE = 'P0422';
        END IF;

        -- Ambiguous two-row linked-qualification protection (retained from the
        -- Python writer guard; a verified discipline + verified min_percentage
        -- for the same (exam, stream, scope) must be one record-correlated
        -- qualification_combination instead).
        IF v_rule.rule_type IN ('discipline', 'min_percentage') THEN
            v_sibling := CASE WHEN v_rule.rule_type = 'discipline'
                              THEN 'min_percentage' ELSE 'discipline' END;
            IF EXISTS (
                SELECT 1 FROM public.exam_eligibility_rules s
                WHERE s.exam_id       = v_rule.exam_id
                  AND s.scope         = v_rule.scope
                  AND s.rule_type     = v_sibling
                  AND s.reviewer_status = 'verified'
                  AND s.stream_id IS NOT DISTINCT FROM v_rule.stream_id
                  AND s.id <> v_rule.id
            ) THEN
                RAISE EXCEPTION 'ambiguous_linked_qualification: a verified % rule already exists for this (exam, stream, scope); author a record-correlated qualification_combination instead',
                    v_sibling USING ERRCODE = 'P0422';
            END IF;
        END IF;

        v_blocking := ARRAY[]::text[];

        -- Direct page locator required (no URL-only, no waiver-based verify).
        IF v_rule.source_document_id IS NULL THEN
            v_blocking := v_blocking || ARRAY['source_document_id_missing'];
        END IF;
        IF v_rule.source_page_start IS NULL OR v_rule.source_page_end IS NULL THEN
            v_blocking := v_blocking || ARRAY['source_page_locator_missing'];
        END IF;

        IF v_rule.source_document_id IS NOT NULL THEN
            -- Lock the supporting VERIFIED syllabus_documents authority row FIRST
            -- (syllabus → asset lock ordering, consistent with
            -- review_syllabus_document). A bare EXISTS would let a concurrent
            -- verified → pending/rejected document review commit between the read
            -- and the rule UPDATE, leaving a verified rule backed by a
            -- non-verified document (TOCTOU). FOR UPDATE holds the exact row so
            -- the demotion serialises behind this transaction.
            SELECT sd.id INTO v_syl_id
            FROM public.syllabus_documents sd
            WHERE sd.source_document_id = v_rule.source_document_id
              AND sd.exam_id            = v_rule.exam_id
              AND sd.trust_status       = 'verified'
            ORDER BY sd.id
            LIMIT 1
            FOR UPDATE;
            IF v_syl_id IS NULL THEN
                v_blocking := v_blocking || ARRAY['no_verified_syllabus_document'];
            END IF;

            SELECT * INTO v_asset
            FROM public.document_assets
            WHERE id = v_rule.source_document_id
            FOR UPDATE;

            IF NOT FOUND THEN
                v_blocking := v_blocking || ARRAY['source_document_id_not_found'];
            ELSE
                IF v_asset.status != 'processed' THEN
                    v_blocking := v_blocking || ARRAY['source_document_id_not_processed'];
                END IF;
                IF v_asset.source_kind::text NOT IN ('official_archive', 'official_scan') THEN
                    v_blocking := v_blocking || ARRAY['source_document_id_untrusted_source_kind'];
                END IF;
                IF (v_asset.metadata->>'exam_id') IS DISTINCT FROM v_rule.exam_id::text THEN
                    v_blocking := v_blocking || ARRAY['source_document_id_exam_mismatch'];
                END IF;

                -- Every referenced page must exist + be extracted for the document.
                IF v_rule.source_page_start IS NOT NULL AND v_rule.source_page_end IS NOT NULL THEN
                    v_want_pages := v_rule.source_page_end - v_rule.source_page_start + 1;
                    SELECT count(DISTINCT page_number) INTO v_extracted_ct
                    FROM public.document_pages
                    WHERE document_id = v_asset.id
                      AND extraction_status = 'extracted'
                      AND page_number BETWEEN v_rule.source_page_start AND v_rule.source_page_end;
                    IF coalesce(v_extracted_ct, 0) < v_want_pages THEN
                        v_blocking := v_blocking || ARRAY['referenced_page_not_extracted'];
                    END IF;
                END IF;
            END IF;
        END IF;

        IF array_length(v_blocking, 1) > 0 THEN
            RAISE EXCEPTION 'provenance_incomplete: blocking_fields=%',
                array_to_string(v_blocking, ',') USING ERRCODE = 'P0422';
        END IF;
    END IF;

    -- 7. Audit row in the same transaction.
    INSERT INTO public.admin_audit_logs (
        actor_id, actor_email, action, entity_type, entity_id, new_value, notes
    )
    VALUES (
        p_actor_id::uuid,
        p_actor_email,
        'eligibility_rule.review',
        'exam_eligibility_rule',
        p_rule_id,
        jsonb_build_object(
            'from_status', p_expected_status,
            'to_status',   p_target_status,
            'reason',      v_reason_trimmed,
            'reviewed_by', p_actor_email,
            'reviewed_at', now()::text,
            'review_mode', p_review_mode
        ),
        'admin_exam_eligibility'
    )
    RETURNING id INTO v_audit_id;

    -- 8. Apply the status change + verifier attribution atomically.
    IF p_target_status = 'verified' THEN
        UPDATE public.exam_eligibility_rules
        SET    reviewer_status = p_target_status,
               verified_by      = p_actor_id::uuid,
               verified_at      = now(),
               updated_at       = now()
        WHERE  id = p_rule_id::uuid
        AND    reviewer_status = p_expected_status
        RETURNING * INTO v_updated;
    ELSE
        UPDATE public.exam_eligibility_rules
        SET    reviewer_status = p_target_status,
               verified_by      = NULL,
               verified_at      = NULL,
               updated_at       = now()
        WHERE  id = p_rule_id::uuid
        AND    reviewer_status = p_expected_status
        RETURNING * INTO v_updated;
    END IF;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'concurrent_modification: zero rows updated after lock'
            USING ERRCODE = 'P0409';
    END IF;

    RETURN jsonb_build_object(
        'ok', true, 'audit_id', v_audit_id, 'row', to_jsonb(v_updated)
    );
END;
$$;

REVOKE EXECUTE ON FUNCTION public.review_exam_eligibility_rule(text, text, text, text, text, text, text) FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION public.review_exam_eligibility_rule(text, text, text, text, text, text, text) FROM anon;
REVOKE EXECUTE ON FUNCTION public.review_exam_eligibility_rule(text, text, text, text, text, text, text) FROM authenticated;
GRANT  EXECUTE ON FUNCTION public.review_exam_eligibility_rule(text, text, text, text, text, text, text) TO service_role;


drop function if exists public.review_exam_cycle(text, text, text, text, text, text);

create or replace function public.review_exam_cycle(
    p_cycle_id        text,
    p_expected_status text,
    p_target_status   text,
    p_reason          text,
    p_actor_id        text,
    p_actor_email     text,
    p_review_mode     text DEFAULT 'two_person'
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_cycle          exam_cycles%ROWTYPE;
    v_audit_id       uuid;
    v_updated        exam_cycles%ROWTYPE;
    v_reason_trimmed text;
BEGIN
    -- 1. Reason length gate (explicit NULL guard: trim(NULL)/length(NULL) are NULL).
    IF p_reason IS NULL THEN
        RAISE EXCEPTION 'invalid_reason: reason must not be null' USING ERRCODE = 'P0422';
    END IF;
    v_reason_trimmed := trim(p_reason);
    IF length(v_reason_trimmed) < 8 OR length(v_reason_trimmed) > 500 THEN
        RAISE EXCEPTION 'invalid_reason: reason must be 8-500 characters (got %)',
            length(v_reason_trimmed) USING ERRCODE = 'P0422';
    END IF;

    -- 1b. Review mode (ELIG-3, decision ELIG-D13). 'two_person' is the gate as
    --     it always was. 'single_operator' needs a longer reason here and, on a
    --     promotion to verified, machine-checked pack evidence (below).
    IF p_review_mode IS NULL OR p_review_mode NOT IN ('two_person', 'single_operator') THEN
        RAISE EXCEPTION 'invalid_review_mode: % is not a recognised review mode', p_review_mode
            USING ERRCODE = 'P0422';
    END IF;
    IF p_review_mode = 'single_operator' AND length(v_reason_trimmed) < 20 THEN
        RAISE EXCEPTION 'invalid_reason: single_operator review needs a reason of at least 20 characters (got %)',
            length(v_reason_trimmed) USING ERRCODE = 'P0422';
    END IF;

    -- 2. Target status must be a known value.
    IF p_target_status NOT IN ('draft', 'reviewed', 'verified') THEN
        RAISE EXCEPTION 'invalid_target_status: % is not a recognised reviewer_status',
            p_target_status USING ERRCODE = 'P0422';
    END IF;

    -- 3. Lock the cycle row.
    SELECT * INTO v_cycle
    FROM public.exam_cycles
    WHERE id = p_cycle_id::uuid
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'not_found: exam_cycle % does not exist', p_cycle_id
            USING ERRCODE = 'P0404';
    END IF;

    -- 4. Concurrent-modification guard.
    IF v_cycle.reviewer_status IS DISTINCT FROM p_expected_status THEN
        RAISE EXCEPTION 'concurrent_modification: expected reviewer_status=% but found %. Re-fetch and retry.',
            p_expected_status, v_cycle.reviewer_status USING ERRCODE = 'P0409';
    END IF;

    -- 5. Transition matrix (two-step promotion: draft -> reviewed -> verified).
    IF NOT (
           (v_cycle.reviewer_status = 'draft'    AND p_target_status = 'reviewed')
        OR (v_cycle.reviewer_status = 'reviewed' AND p_target_status IN ('verified', 'draft'))
        OR (v_cycle.reviewer_status = 'verified' AND p_target_status IN ('reviewed', 'draft'))
    ) THEN
        RAISE EXCEPTION 'transition_not_allowed: % -> % is not a permitted transition',
            v_cycle.reviewer_status, p_target_status USING ERRCODE = 'P0422';
    END IF;

    -- 6. Reviewer separation for -> verified. FAILS CLOSED when creator
    --    attribution is absent — a cycle with no created_by cannot prove a second
    --    reviewer, so it is not promotable to verified.
    IF p_target_status = 'verified' THEN
        IF v_cycle.created_by IS NULL THEN
            RAISE EXCEPTION 'creator_missing: cycle has no created_by; cannot establish reviewer separation'
                USING ERRCODE = 'P0422';
        END IF;
        IF p_review_mode = 'single_operator' THEN
            -- One operator may verify only a cycle a committed pack import covers.
            IF NOT EXISTS (
                SELECT 1 FROM public.eligibility_pack_imports i
                WHERE i.exam_cycle_id = v_cycle.id AND i.status = 'committed'
            ) THEN
                RAISE EXCEPTION 'single_operator_not_allowed: no committed pack import covers this cycle'
                    USING ERRCODE = 'P0422';
            END IF;
        ELSIF v_cycle.created_by::text = p_actor_id THEN
            RAISE EXCEPTION 'reviewer_is_creator: the cycle author cannot verify their own cycle'
                USING ERRCODE = 'P0422';
        END IF;
    END IF;

    -- 7. Audit row in the same transaction.
    INSERT INTO public.admin_audit_logs (
        actor_id, actor_email, action, entity_type, entity_id, new_value, notes
    )
    VALUES (
        p_actor_id::uuid,
        p_actor_email,
        'exam_intel.cms.cycle.review',
        'exam_cycle',
        p_cycle_id,
        jsonb_build_object(
            'from_status', p_expected_status,
            'to_status',   p_target_status,
            'reason',      v_reason_trimmed,
            'reviewed_by', p_actor_email,
            'reviewed_at', now()::text,
            'review_mode', p_review_mode
        ),
        'admin_exam_intel_cms'
    )
    RETURNING id INTO v_audit_id;

    -- 8. Apply the status change + reviewer attribution atomically. Moving to
    --    draft clears the reviewer stamp; reviewed/verified stamp the actor.
    IF p_target_status = 'draft' THEN
        UPDATE public.exam_cycles
        SET    reviewer_status = p_target_status,
               reviewed_by      = NULL,
               reviewed_at      = NULL,
               updated_at       = now()
        WHERE  id = p_cycle_id::uuid
        AND    reviewer_status = p_expected_status
        RETURNING * INTO v_updated;
    ELSE
        UPDATE public.exam_cycles
        SET    reviewer_status = p_target_status,
               reviewed_by      = p_actor_id::uuid,
               reviewed_at      = now(),
               updated_at       = now()
        WHERE  id = p_cycle_id::uuid
        AND    reviewer_status = p_expected_status
        RETURNING * INTO v_updated;
    END IF;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'concurrent_modification: zero rows updated after lock'
            USING ERRCODE = 'P0409';
    END IF;

    RETURN jsonb_build_object(
        'ok', true, 'audit_id', v_audit_id, 'row', to_jsonb(v_updated)
    );
END;
$$;

REVOKE EXECUTE ON FUNCTION public.review_exam_cycle(text, text, text, text, text, text, text) FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION public.review_exam_cycle(text, text, text, text, text, text, text) FROM anon;
REVOKE EXECUTE ON FUNCTION public.review_exam_cycle(text, text, text, text, text, text, text) FROM authenticated;
GRANT  EXECUTE ON FUNCTION public.review_exam_cycle(text, text, text, text, text, text, text) TO service_role;


drop function if exists public.review_exam_cycle_eligibility_rule(text, text, text, text, text, text);

create or replace function public.review_exam_cycle_eligibility_rule(
    p_rule_id         text,
    p_expected_status text,
    p_target_status   text,
    p_reason          text,
    p_actor_id        text,
    p_actor_email     text,
    p_review_mode     text DEFAULT 'two_person'
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_rule           exam_cycle_stream_eligibility%ROWTYPE;
    v_cycle          exam_cycles%ROWTYPE;
    v_asset          document_assets%ROWTYPE;
    v_audit_id       uuid;
    v_updated        exam_cycle_stream_eligibility%ROWTYPE;
    v_reason_trimmed text;
    v_blocking       text[];
    v_sibling        text;
    v_syl_id         uuid;
    v_extracted_ct   integer;
    v_want_pages     integer;
BEGIN
    -- 1. Reason length gate.
    IF p_reason IS NULL THEN
        RAISE EXCEPTION 'invalid_reason: reason must not be null' USING ERRCODE = 'P0422';
    END IF;
    v_reason_trimmed := trim(p_reason);
    IF length(v_reason_trimmed) < 8 OR length(v_reason_trimmed) > 500 THEN
        RAISE EXCEPTION 'invalid_reason: reason must be 8-500 characters (got %)',
            length(v_reason_trimmed) USING ERRCODE = 'P0422';
    END IF;

    -- 1b. Review mode (ELIG-3, decision ELIG-D13). 'two_person' is the gate as
    --     it always was. 'single_operator' needs a longer reason here and, on a
    --     promotion to verified, machine-checked pack evidence (below).
    IF p_review_mode IS NULL OR p_review_mode NOT IN ('two_person', 'single_operator') THEN
        RAISE EXCEPTION 'invalid_review_mode: % is not a recognised review mode', p_review_mode
            USING ERRCODE = 'P0422';
    END IF;
    IF p_review_mode = 'single_operator' AND length(v_reason_trimmed) < 20 THEN
        RAISE EXCEPTION 'invalid_reason: single_operator review needs a reason of at least 20 characters (got %)',
            length(v_reason_trimmed) USING ERRCODE = 'P0422';
    END IF;

    -- 2. Target status must be a known value.
    IF p_target_status NOT IN ('draft', 'verified', 'archived') THEN
        RAISE EXCEPTION 'invalid_target_status: % is not a recognised reviewer_status',
            p_target_status USING ERRCODE = 'P0422';
    END IF;

    -- 3. Lock the rule row.
    SELECT * INTO v_rule
    FROM public.exam_cycle_stream_eligibility
    WHERE id = p_rule_id::uuid
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'not_found: cycle rule % does not exist', p_rule_id
            USING ERRCODE = 'P0404';
    END IF;

    -- 4. Concurrent-modification guard.
    IF v_rule.reviewer_status IS DISTINCT FROM p_expected_status THEN
        RAISE EXCEPTION 'concurrent_modification: expected reviewer_status=% but found %. Re-fetch and retry.',
            p_expected_status, v_rule.reviewer_status USING ERRCODE = 'P0409';
    END IF;

    -- 5. Transition matrix.
    IF NOT (
           (v_rule.reviewer_status = 'draft'    AND p_target_status IN ('verified', 'archived'))
        OR (v_rule.reviewer_status = 'verified' AND p_target_status IN ('draft', 'archived'))
        OR (v_rule.reviewer_status = 'archived' AND p_target_status = 'draft')
    ) THEN
        RAISE EXCEPTION 'transition_not_allowed: % -> % is not a permitted transition',
            v_rule.reviewer_status, p_target_status USING ERRCODE = 'P0422';
    END IF;

    -- 6. Verification gate for draft → verified.
    IF v_rule.reviewer_status = 'draft' AND p_target_status = 'verified' THEN
        IF v_rule.created_by IS NULL THEN
            RAISE EXCEPTION 'creator_missing: rule has no created_by; cannot establish reviewer separation'
                USING ERRCODE = 'P0422';
        END IF;
        IF p_review_mode = 'single_operator' THEN
            -- One operator may verify only what the server has machine-checked:
            -- the rule came from a committed pack import and its evidence quote
            -- was found on the cited page(s) of the server-extracted document.
            IF v_rule.evidence_verified_at IS NULL OR v_rule.pack_import_id IS NULL THEN
                RAISE EXCEPTION 'single_operator_not_allowed: the rule has no machine-verified pack evidence'
                    USING ERRCODE = 'P0422';
            END IF;
            IF NOT EXISTS (
                SELECT 1 FROM public.eligibility_pack_imports i
                WHERE i.id = v_rule.pack_import_id AND i.status = 'committed'
            ) THEN
                RAISE EXCEPTION 'single_operator_not_allowed: the rule''s pack import is not committed'
                    USING ERRCODE = 'P0422';
            END IF;
        ELSIF v_rule.created_by::text = p_actor_id THEN
            RAISE EXCEPTION 'reviewer_is_creator: the rule author cannot verify their own rule'
                USING ERRCODE = 'P0422';
        END IF;

        -- The parent cycle is locked so a concurrent demotion serialises
        -- behind this promotion.
        SELECT * INTO v_cycle
        FROM public.exam_cycles
        WHERE id = v_rule.exam_cycle_id
        FOR SHARE;

        IF v_rule.rule_type IN ('discipline', 'min_percentage') THEN
            v_sibling := CASE WHEN v_rule.rule_type = 'discipline'
                              THEN 'min_percentage' ELSE 'discipline' END;
            IF EXISTS (
                SELECT 1 FROM public.exam_cycle_stream_eligibility s
                WHERE s.exam_cycle_id   = v_rule.exam_cycle_id
                  AND s.scope           = v_rule.scope
                  AND s.rule_type       = v_sibling
                  AND s.reviewer_status = 'verified'
                  AND s.stream_id IS NOT DISTINCT FROM v_rule.stream_id
                  AND s.id <> v_rule.id
            ) THEN
                RAISE EXCEPTION 'ambiguous_linked_qualification: a verified % rule already exists for this (cycle, stream, scope); author a record-correlated qualification_combination instead',
                    v_sibling USING ERRCODE = 'P0422';
            END IF;
        END IF;

        v_blocking := ARRAY[]::text[];

        IF v_cycle.id IS NULL THEN
            v_blocking := v_blocking || ARRAY['cycle_not_found'];
        ELSIF v_cycle.reviewer_status IS DISTINCT FROM 'verified' THEN
            v_blocking := v_blocking || ARRAY['cycle_not_verified'];
        END IF;

        IF v_rule.source_document_id IS NULL THEN
            v_blocking := v_blocking || ARRAY['source_document_id_missing'];
        END IF;
        IF v_rule.source_page_start IS NULL OR v_rule.source_page_end IS NULL THEN
            v_blocking := v_blocking || ARRAY['source_page_locator_missing'];
        END IF;

        IF v_rule.source_document_id IS NOT NULL AND v_cycle.id IS NOT NULL THEN
            SELECT sd.id INTO v_syl_id
            FROM public.syllabus_documents sd
            WHERE sd.source_document_id = v_rule.source_document_id
              AND sd.exam_id            = v_cycle.exam_id
              AND sd.trust_status       = 'verified'
            ORDER BY sd.id
            LIMIT 1
            FOR UPDATE;
            IF v_syl_id IS NULL THEN
                v_blocking := v_blocking || ARRAY['no_verified_syllabus_document'];
            END IF;

            SELECT * INTO v_asset
            FROM public.document_assets
            WHERE id = v_rule.source_document_id
            FOR UPDATE;

            IF NOT FOUND THEN
                v_blocking := v_blocking || ARRAY['source_document_id_not_found'];
            ELSE
                IF v_asset.status != 'processed' THEN
                    v_blocking := v_blocking || ARRAY['source_document_id_not_processed'];
                END IF;
                IF v_asset.source_kind::text NOT IN ('official_archive', 'official_scan') THEN
                    v_blocking := v_blocking || ARRAY['source_document_id_untrusted_source_kind'];
                END IF;
                IF (v_asset.metadata->>'exam_id') IS DISTINCT FROM v_cycle.exam_id::text THEN
                    v_blocking := v_blocking || ARRAY['source_document_id_exam_mismatch'];
                END IF;
                IF (v_asset.metadata->>'exam_cycle_id') IS NOT NULL
                   AND (v_asset.metadata->>'exam_cycle_id') IS DISTINCT FROM v_rule.exam_cycle_id::text THEN
                    v_blocking := v_blocking || ARRAY['source_document_id_cycle_mismatch'];
                END IF;

                IF v_rule.source_page_start IS NOT NULL AND v_rule.source_page_end IS NOT NULL THEN
                    v_want_pages := v_rule.source_page_end - v_rule.source_page_start + 1;
                    SELECT count(DISTINCT page_number) INTO v_extracted_ct
                    FROM public.document_pages
                    WHERE document_id = v_asset.id
                      AND extraction_status = 'extracted'
                      AND page_number BETWEEN v_rule.source_page_start AND v_rule.source_page_end;
                    IF coalesce(v_extracted_ct, 0) < v_want_pages THEN
                        v_blocking := v_blocking || ARRAY['referenced_page_not_extracted'];
                    END IF;
                END IF;
            END IF;
        END IF;

        IF array_length(v_blocking, 1) > 0 THEN
            RAISE EXCEPTION 'provenance_incomplete: blocking_fields=%',
                array_to_string(v_blocking, ',') USING ERRCODE = 'P0422';
        END IF;
    END IF;

    -- 7. Audit row in the same transaction.
    INSERT INTO public.admin_audit_logs (
        actor_id, actor_email, action, entity_type, entity_id, new_value, notes
    )
    VALUES (
        p_actor_id::uuid,
        p_actor_email,
        'eligibility_cycle_rule.review',
        'exam_cycle_stream_eligibility',
        p_rule_id,
        jsonb_build_object(
            'from_status', p_expected_status,
            'to_status',   p_target_status,
            'reason',      v_reason_trimmed,
            'reviewed_by', p_actor_email,
            'reviewed_at', now()::text,
            'review_mode', p_review_mode
        ),
        'admin_exam_eligibility'
    )
    RETURNING id INTO v_audit_id;

    -- 8. Apply the status change + verifier attribution atomically.
    IF p_target_status = 'verified' THEN
        UPDATE public.exam_cycle_stream_eligibility
        SET    reviewer_status = p_target_status,
               verified_by      = p_actor_id::uuid,
               verified_at      = now(),
               updated_at       = now()
        WHERE  id = p_rule_id::uuid
        AND    reviewer_status = p_expected_status
        RETURNING * INTO v_updated;
    ELSE
        UPDATE public.exam_cycle_stream_eligibility
        SET    reviewer_status = p_target_status,
               verified_by      = NULL,
               verified_at      = NULL,
               updated_at       = now()
        WHERE  id = p_rule_id::uuid
        AND    reviewer_status = p_expected_status
        RETURNING * INTO v_updated;
    END IF;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'concurrent_modification: zero rows updated after lock'
            USING ERRCODE = 'P0409';
    END IF;

    RETURN jsonb_build_object(
        'ok', true, 'audit_id', v_audit_id, 'row', to_jsonb(v_updated)
    );
END;
$$;

REVOKE EXECUTE ON FUNCTION public.review_exam_cycle_eligibility_rule(text, text, text, text, text, text, text) FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION public.review_exam_cycle_eligibility_rule(text, text, text, text, text, text, text) FROM anon;
REVOKE EXECUTE ON FUNCTION public.review_exam_cycle_eligibility_rule(text, text, text, text, text, text, text) FROM authenticated;
GRANT  EXECUTE ON FUNCTION public.review_exam_cycle_eligibility_rule(text, text, text, text, text, text, text) TO service_role;


-- ── D. commit_eligibility_pack() ────────────────────────────────────────────
-- Applies a READY import in one transaction: links the registered document as
-- a syllabus document (pending), creates missing streams (inactive, draft
-- provenance), links streams to the cycle, and writes every rule as a DRAFT
-- authored by the caller with its evidence stamp. Nothing here verifies
-- anything: promotion stays with the review functions above.
--
-- p_plan (built by the importer from the linted pack and the live rows):
--   syllabus_document {document_type, title}
--   streams_create    [{id, stream_key, name, unit}]
--   cycle_streams     [{stream_id, availability, vacancy_count}]
--   archive           [{layer, id}]           verified rules the pack drops
--   rules             [{layer, replace_id, stream_id, scope, rule_type,
--                       value_num, value_text, value_json, is_knockout,
--                       page_start, page_end, evidence_quote, clause_ref,
--                       explainer, worked_example, key}]
--
-- The rule tables' unique keys cover every status, so a pack rule that has the
-- key of an existing row replaces that row in place (replace_id): a verified
-- row is first demoted through its review function, the old row is kept in the
-- audit log, then the row takes the pack's content as a draft. A verified rule
-- is only ever touched when p_supersede is true.
create or replace function public.commit_eligibility_pack(
    p_import_id   text,
    p_plan        jsonb,
    p_supersede   boolean,
    p_reason      text,
    p_actor_id    text,
    p_actor_email text
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_imp        eligibility_pack_imports%ROWTYPE;
    v_asset      document_assets%ROWTYPE;
    v_item       jsonb;
    v_reason     text;
    v_syl_id     uuid;
    v_id         uuid;
    v_status     text;
    v_old        jsonb;
    v_value_json jsonb;
    v_streams    uuid[] := ARRAY[]::uuid[];
    v_rules      jsonb  := '[]'::jsonb;
    v_superseded jsonb  := '[]'::jsonb;
    v_commit     jsonb;
BEGIN
    IF p_reason IS NULL OR length(trim(p_reason)) < 8 OR length(trim(p_reason)) > 500 THEN
        RAISE EXCEPTION 'invalid_reason: reason must be 8-500 characters' USING ERRCODE = 'P0422';
    END IF;
    v_reason := trim(p_reason);
    IF p_actor_id IS NULL THEN
        RAISE EXCEPTION 'actor_missing: a commit needs its author' USING ERRCODE = 'P0422';
    END IF;

    SELECT * INTO v_imp FROM public.eligibility_pack_imports
    WHERE id = p_import_id::uuid FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'not_found: pack import % does not exist', p_import_id USING ERRCODE = 'P0404';
    END IF;
    IF v_imp.status <> 'ready' THEN
        RAISE EXCEPTION 'import_not_ready: status is %', v_imp.status USING ERRCODE = 'P0409';
    END IF;
    SELECT * INTO v_asset FROM public.document_assets WHERE id = v_imp.document_id;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'import_not_ready: the import has no registered document' USING ERRCODE = 'P0409';
    END IF;

    -- 1. Syllabus document link (pending; verified only through review).
    SELECT sd.id INTO v_syl_id FROM public.syllabus_documents sd
    WHERE sd.source_document_id = v_asset.id AND sd.exam_id = v_imp.exam_id
    ORDER BY sd.id LIMIT 1;
    IF v_syl_id IS NULL THEN
        INSERT INTO public.syllabus_documents (
            exam_id, exam_cycle_id, document_type, title, storage_path, content_hash,
            source_document_id, trust_status
        ) VALUES (
            v_imp.exam_id, v_imp.exam_cycle_id,
            p_plan->'syllabus_document'->>'document_type',
            p_plan->'syllabus_document'->>'title',
            v_asset.storage_path, v_asset.content_hash, v_asset.id, 'pending'
        ) RETURNING id INTO v_syl_id;
    END IF;

    -- 2. Missing streams: inactive, draft provenance (as the ELIG-1 writer).
    FOR v_item IN SELECT * FROM jsonb_array_elements(coalesce(p_plan->'streams_create', '[]'::jsonb)) LOOP
        INSERT INTO public.exam_streams (id, exam_id, stream_key, name, is_active, metadata)
        VALUES ((v_item->>'id')::uuid, v_imp.exam_id, v_item->>'stream_key', v_item->>'name', false,
                jsonb_build_object('provenance', 'draft', 'unit', v_item->>'unit',
                                   'pack_import_id', v_imp.id::text));
        v_streams := v_streams || (v_item->>'id')::uuid;
    END LOOP;

    -- 3. Cycle <-> stream links.
    FOR v_item IN SELECT * FROM jsonb_array_elements(coalesce(p_plan->'cycle_streams', '[]'::jsonb)) LOOP
        INSERT INTO public.exam_cycle_streams (exam_cycle_id, stream_id, availability, vacancy_count)
        VALUES (v_imp.exam_cycle_id, (v_item->>'stream_id')::uuid, v_item->>'availability',
                (v_item->>'vacancy_count')::integer)
        ON CONFLICT (exam_cycle_id, stream_id) DO UPDATE
           SET availability  = excluded.availability,
               vacancy_count = excluded.vacancy_count,
               updated_at    = now();
    END LOOP;

    -- 4. Verified rules the pack does not carry: archived, audited.
    FOR v_item IN SELECT * FROM jsonb_array_elements(coalesce(p_plan->'archive', '[]'::jsonb)) LOOP
        IF v_item->>'layer' = 'cycle' THEN
            SELECT reviewer_status INTO v_status FROM public.exam_cycle_stream_eligibility
            WHERE id = (v_item->>'id')::uuid AND exam_cycle_id = v_imp.exam_cycle_id FOR UPDATE;
        ELSE
            SELECT reviewer_status INTO v_status FROM public.exam_eligibility_rules
            WHERE id = (v_item->>'id')::uuid AND exam_id = v_imp.exam_id FOR UPDATE;
        END IF;
        IF v_status = 'verified' THEN
            IF NOT coalesce(p_supersede, false) THEN
                RAISE EXCEPTION 'verified_rules_exist: verified rules would be superseded' USING ERRCODE = 'P0409';
            END IF;
            IF v_item->>'layer' = 'cycle' THEN
                PERFORM public.review_exam_cycle_eligibility_rule(
                    v_item->>'id', 'verified', 'archived', v_reason, p_actor_id, p_actor_email);
            ELSE
                PERFORM public.review_exam_eligibility_rule(
                    v_item->>'id', 'verified', 'archived', v_reason, p_actor_id, p_actor_email);
            END IF;
            v_superseded := v_superseded || jsonb_build_object(
                'layer', v_item->>'layer', 'id', v_item->>'id', 'action', 'archived');
        END IF;
    END LOOP;

    -- 5. Rules: draft, authored by the caller, evidence stamped.
    FOR v_item IN SELECT * FROM jsonb_array_elements(coalesce(p_plan->'rules', '[]'::jsonb)) LOOP
        v_value_json := CASE WHEN jsonb_typeof(v_item->'value_json') = 'object'
                             THEN v_item->'value_json' ELSE NULL END;
        v_id := NULL;

        IF v_item->>'layer' = 'cycle' THEN
            IF (v_item->>'replace_id') IS NOT NULL THEN
                SELECT to_jsonb(r) INTO v_old FROM public.exam_cycle_stream_eligibility r
                WHERE r.id = (v_item->>'replace_id')::uuid AND r.exam_cycle_id = v_imp.exam_cycle_id
                FOR UPDATE;
                IF v_old IS NULL THEN
                    RAISE EXCEPTION 'stale_plan: rule % is gone', v_item->>'replace_id' USING ERRCODE = 'P0409';
                END IF;
                v_status := v_old->>'reviewer_status';
                IF v_status = 'verified' AND NOT coalesce(p_supersede, false) THEN
                    RAISE EXCEPTION 'verified_rules_exist: verified rules would be superseded' USING ERRCODE = 'P0409';
                END IF;
                IF v_status <> 'draft' THEN
                    PERFORM public.review_exam_cycle_eligibility_rule(
                        v_item->>'replace_id', v_status, 'draft', v_reason, p_actor_id, p_actor_email);
                END IF;
                INSERT INTO public.admin_audit_logs (
                    actor_id, actor_email, action, entity_type, entity_id, old_value, new_value, notes)
                VALUES (p_actor_id::uuid, p_actor_email, 'eligibility_pack.replace_rule',
                        'exam_cycle_stream_eligibility', v_item->>'replace_id', v_old,
                        jsonb_build_object('pack_import_id', v_imp.id, 'key', v_item->>'key',
                                           'from_status', v_status, 'reason', v_reason),
                        'admin_exam_eligibility');
                UPDATE public.exam_cycle_stream_eligibility SET
                    stream_id = (v_item->>'stream_id')::uuid, scope = v_item->>'scope',
                    rule_type = v_item->>'rule_type', value_num = (v_item->>'value_num')::numeric,
                    value_text = v_item->>'value_text', value_json = v_value_json,
                    cutoff_date_basis = NULL, cutoff_date = NULL,
                    is_knockout = (v_item->>'is_knockout')::boolean,
                    source_document_id = v_asset.id,
                    source_page_start = (v_item->>'page_start')::integer,
                    source_page_end = (v_item->>'page_end')::integer,
                    explainer = v_item->>'explainer', clause_ref = v_item->>'clause_ref',
                    worked_example = v_item->>'worked_example',
                    created_by = p_actor_id::uuid, verified_by = NULL, verified_at = NULL,
                    pack_import_id = v_imp.id, evidence_quote = v_item->>'evidence_quote',
                    evidence_verified_at = clock_timestamp(), updated_at = now()
                WHERE id = (v_item->>'replace_id')::uuid
                RETURNING id INTO v_id;
                IF v_status = 'verified' THEN
                    v_superseded := v_superseded || jsonb_build_object(
                        'layer', 'cycle', 'id', v_item->>'replace_id', 'action', 'replaced');
                END IF;
            ELSE
                INSERT INTO public.exam_cycle_stream_eligibility (
                    exam_cycle_id, stream_id, scope, rule_type, value_num, value_text, value_json,
                    is_knockout, source_document_id, source_page_start, source_page_end,
                    explainer, clause_ref, worked_example, created_by, reviewer_status,
                    pack_import_id, evidence_quote, evidence_verified_at
                ) VALUES (
                    v_imp.exam_cycle_id, (v_item->>'stream_id')::uuid, v_item->>'scope',
                    v_item->>'rule_type', (v_item->>'value_num')::numeric, v_item->>'value_text',
                    v_value_json, (v_item->>'is_knockout')::boolean, v_asset.id,
                    (v_item->>'page_start')::integer, (v_item->>'page_end')::integer,
                    v_item->>'explainer', v_item->>'clause_ref', v_item->>'worked_example',
                    p_actor_id::uuid, 'draft', v_imp.id, v_item->>'evidence_quote', clock_timestamp()
                ) RETURNING id INTO v_id;
            END IF;
        ELSE
            IF (v_item->>'replace_id') IS NOT NULL THEN
                SELECT to_jsonb(r) INTO v_old FROM public.exam_eligibility_rules r
                WHERE r.id = (v_item->>'replace_id')::uuid AND r.exam_id = v_imp.exam_id
                FOR UPDATE;
                IF v_old IS NULL THEN
                    RAISE EXCEPTION 'stale_plan: rule % is gone', v_item->>'replace_id' USING ERRCODE = 'P0409';
                END IF;
                v_status := v_old->>'reviewer_status';
                IF v_status = 'verified' AND NOT coalesce(p_supersede, false) THEN
                    RAISE EXCEPTION 'verified_rules_exist: verified rules would be superseded' USING ERRCODE = 'P0409';
                END IF;
                IF v_status <> 'draft' THEN
                    PERFORM public.review_exam_eligibility_rule(
                        v_item->>'replace_id', v_status, 'draft', v_reason, p_actor_id, p_actor_email);
                END IF;
                INSERT INTO public.admin_audit_logs (
                    actor_id, actor_email, action, entity_type, entity_id, old_value, new_value, notes)
                VALUES (p_actor_id::uuid, p_actor_email, 'eligibility_pack.replace_rule',
                        'exam_eligibility_rule', v_item->>'replace_id', v_old,
                        jsonb_build_object('pack_import_id', v_imp.id, 'key', v_item->>'key',
                                           'from_status', v_status, 'reason', v_reason),
                        'admin_exam_eligibility');
                UPDATE public.exam_eligibility_rules SET
                    stream_id = (v_item->>'stream_id')::uuid, scope = v_item->>'scope',
                    rule_type = v_item->>'rule_type', value_num = (v_item->>'value_num')::numeric,
                    value_text = v_item->>'value_text', value_json = v_value_json,
                    is_knockout = (v_item->>'is_knockout')::boolean,
                    source_document_id = v_asset.id,
                    source_page_start = (v_item->>'page_start')::integer,
                    source_page_end = (v_item->>'page_end')::integer,
                    explainer = v_item->>'explainer', clause_ref = v_item->>'clause_ref',
                    worked_example = v_item->>'worked_example',
                    created_by = p_actor_id::uuid, verified_by = NULL, verified_at = NULL,
                    pack_import_id = v_imp.id, evidence_quote = v_item->>'evidence_quote',
                    evidence_verified_at = clock_timestamp(), updated_at = now()
                WHERE id = (v_item->>'replace_id')::uuid
                RETURNING id INTO v_id;
                IF v_status = 'verified' THEN
                    v_superseded := v_superseded || jsonb_build_object(
                        'layer', 'baseline', 'id', v_item->>'replace_id', 'action', 'replaced');
                END IF;
            ELSE
                INSERT INTO public.exam_eligibility_rules (
                    exam_id, stream_id, scope, rule_type, value_num, value_text, value_json,
                    is_knockout, source_document_id, source_page_start, source_page_end,
                    explainer, clause_ref, worked_example, created_by, reviewer_status,
                    pack_import_id, evidence_quote, evidence_verified_at
                ) VALUES (
                    v_imp.exam_id, (v_item->>'stream_id')::uuid, v_item->>'scope',
                    v_item->>'rule_type', (v_item->>'value_num')::numeric, v_item->>'value_text',
                    v_value_json, (v_item->>'is_knockout')::boolean, v_asset.id,
                    (v_item->>'page_start')::integer, (v_item->>'page_end')::integer,
                    v_item->>'explainer', v_item->>'clause_ref', v_item->>'worked_example',
                    p_actor_id::uuid, 'draft', v_imp.id, v_item->>'evidence_quote', clock_timestamp()
                ) RETURNING id INTO v_id;
            END IF;
        END IF;

        v_rules := v_rules || jsonb_build_object(
            'key', v_item->>'key', 'layer', v_item->>'layer', 'id', v_id);
    END LOOP;

    -- 6. No verified cycle rule may survive outside the pack (covers a rule
    --    verified between the plan and this transaction).
    IF EXISTS (
        SELECT 1 FROM public.exam_cycle_stream_eligibility r
        WHERE r.exam_cycle_id = v_imp.exam_cycle_id AND r.reviewer_status = 'verified'
    ) THEN
        RAISE EXCEPTION 'verified_rules_exist: a verified cycle rule is outside the plan; stage again'
            USING ERRCODE = 'P0409';
    END IF;

    v_commit := jsonb_build_object(
        'syllabus_document_id', v_syl_id,
        'created_stream_ids',   to_jsonb(v_streams),
        'rules',                v_rules,
        'superseded',           v_superseded,
        'supersede',            coalesce(p_supersede, false),
        'committed_by',         p_actor_id,
        'reason',               v_reason);

    UPDATE public.eligibility_pack_imports
       SET status = 'committed', committed_at = now(), updated_at = now(),
           report = report || jsonb_build_object('commit', v_commit)
     WHERE id = v_imp.id;

    INSERT INTO public.admin_audit_logs (
        actor_id, actor_email, action, entity_type, entity_id, new_value, notes)
    VALUES (p_actor_id::uuid, p_actor_email, 'eligibility_pack.commit',
            'eligibility_pack_import', v_imp.id::text, v_commit, 'admin_exam_eligibility');

    RETURN jsonb_build_object('ok', true, 'import_id', v_imp.id, 'commit', v_commit);
END;
$$;

REVOKE EXECUTE ON FUNCTION public.commit_eligibility_pack(text, jsonb, boolean, text, text, text) FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION public.commit_eligibility_pack(text, jsonb, boolean, text, text, text) FROM anon;
REVOKE EXECUTE ON FUNCTION public.commit_eligibility_pack(text, jsonb, boolean, text, text, text) FROM authenticated;
GRANT  EXECUTE ON FUNCTION public.commit_eligibility_pack(text, jsonb, boolean, text, text, text) TO service_role;

notify pgrst, 'reload schema';

COMMIT;
