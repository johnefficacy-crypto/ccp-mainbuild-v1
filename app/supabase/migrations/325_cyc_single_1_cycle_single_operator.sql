-- 325_cyc_single_1_cycle_single_operator.sql
--
-- CYC-SINGLE-1 — single-operator verification for exam cycles.
--
-- Decision ELIG-D13 (migration 318) let one operator verify eligibility rules
-- that the server machine-checked. Exam cycles kept the two-admin rule unless a
-- committed eligibility pack import covered the cycle, so a cycle authored and
-- reviewed by the only operator (e.g. the CYC-DATA-3 2027 UPSC cycles) stayed
-- at `reviewed`, hidden from aspirants.
--
-- This migration re-creates review_exam_cycle() with the SAME seven-argument
-- signature (318) and widens only the 'single_operator' branch:
--
--   * single_operator is accepted only from the service role (the JWT role
--     claim PostgREST sets), in addition to the EXECUTE grant. The API gates it
--     behind ELIG_SINGLE_OPERATOR_REVIEW.
--   * reason >= 20 characters (unchanged from 318).
--   * reviewed -> verified by the cycle's own author is allowed when EITHER
--       - a committed eligibility pack import covers the cycle (318, unchanged), OR
--       - the cycle's source_url is an https URL with a host.
--     The host is checked against the official-domain allowlist by the
--     application (app/exam_intelligence/cycle_bulk_import.py OFFICIAL_DOMAINS,
--     the one place that list lives) before the RPC is called; the RPC is the
--     backstop for the https requirement.
--   * the audit row records review_mode and, for single_operator, the basis
--     ('pack_import' | 'official_source_url') and the source_url.
--
-- 'two_person' is unchanged: the author can never verify their own cycle.
-- Additive: no table, column or policy changes. Grants re-applied.
--
-- DO NOT edit landed migrations.

BEGIN;

-- 318 already dropped the six-argument form; dropping it again is a no-op in
-- production and keeps the seven-argument call unambiguous anywhere it lingers.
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
    v_claims         text;
    v_claim_role     text;
    v_basis          text;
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

    -- 1b. Review mode (ELIG-D13 / CYC-SINGLE-1).
    IF p_review_mode IS NULL OR p_review_mode NOT IN ('two_person', 'single_operator') THEN
        RAISE EXCEPTION 'invalid_review_mode: % is not a recognised review mode', p_review_mode
            USING ERRCODE = 'P0422';
    END IF;
    IF p_review_mode = 'single_operator' THEN
        -- Only the service role (the backend) may ask for single_operator.
        v_claims := nullif(current_setting('request.jwt.claims', true), '');
        v_claim_role := coalesce(
            CASE WHEN v_claims IS NOT NULL THEN v_claims::jsonb ->> 'role' END,
            nullif(current_setting('request.jwt.claim.role', true), '')
        );
        IF v_claim_role IS DISTINCT FROM 'service_role' THEN
            RAISE EXCEPTION 'single_operator_not_allowed: single_operator review is accepted only from the service role'
                USING ERRCODE = 'P0422';
        END IF;
        IF length(v_reason_trimmed) < 20 THEN
            RAISE EXCEPTION 'invalid_reason: single_operator review needs a reason of at least 20 characters (got %)',
                length(v_reason_trimmed) USING ERRCODE = 'P0422';
        END IF;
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
    --    attribution is absent.
    IF p_target_status = 'verified' THEN
        IF v_cycle.created_by IS NULL THEN
            RAISE EXCEPTION 'creator_missing: cycle has no created_by; cannot establish reviewer separation'
                USING ERRCODE = 'P0422';
        END IF;
        IF p_review_mode = 'single_operator' THEN
            IF EXISTS (
                SELECT 1 FROM public.eligibility_pack_imports i
                WHERE i.exam_cycle_id = v_cycle.id AND i.status = 'committed'
            ) THEN
                v_basis := 'pack_import';
            ELSIF v_cycle.source_url ~* '^https://[^/\s?#]+\.[^/\s?#]+' THEN
                v_basis := 'official_source_url';
            ELSE
                RAISE EXCEPTION 'single_operator_not_allowed: the cycle has no https source_url and no committed pack import covers it'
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
        ) || CASE WHEN v_basis IS NULL THEN '{}'::jsonb ELSE jsonb_build_object(
            'single_operator_basis', v_basis,
            'source_url',            v_cycle.source_url
        ) END,
        'admin_exam_intel_cms'
    )
    RETURNING id INTO v_audit_id;

    -- 8. Apply the status change + reviewer attribution atomically.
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

COMMIT;

notify pgrst, 'reload schema';
