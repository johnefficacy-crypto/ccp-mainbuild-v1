-- regression_314_elig_fix_0.sql
--
-- Behavioural PostgreSQL regression for migration 314 (ELIG-FIX-0). Assumes
-- migrations up to 314 are applied. The block between the BODY markers is a
-- verbatim copy of the migration's fix body; the drift test
-- app/backend/tests/test_elig_fix_0_migration.py fails if the two diverge.
--
-- Proves:
--   1. A verified rule with no source document is demoted to draft, with
--      verified_by / verified_at cleared, and has exactly one ELIG-FIX-0 audit row.
--   2. A draft rule and a document-backed verified rule are untouched.
--   3. Re-running the fix body changes nothing and writes no new audit rows.
--
-- Usage:  psql "$DATABASE_URL" -f regression_314_elig_fix_0.sql
-- Expected: PASS notices, no errors. Runs in a rolled-back transaction.

\set ON_ERROR_STOP on

BEGIN;

-- ── Fixtures ────────────────────────────────────────────────────────────────
insert into auth.users (id, email)
values ('31400000-0000-0000-0000-0000000000a1'::uuid, 'rg314-reviewer@example.test');

insert into public.exam_families (id, slug, name)
values ('31400000-0000-0000-0000-000000000001'::uuid, 'rg314-fam', 'RG314 Family');
insert into public.exams (id, exam_family_id, slug, name)
values ('31400000-0000-0000-0000-000000000002'::uuid,
        '31400000-0000-0000-0000-000000000001'::uuid, 'rg314-exam', 'RG314 Exam');

-- Only document_assets is an FK of exam_eligibility_rules.source_document_id
-- (257 §A.1); no syllabus_documents row is needed to store the reference.
insert into public.document_assets
  (id, scope, document_kind, original_filename, mime_type, storage_bucket, storage_path, content_hash, status)
values ('31400000-0000-0000-0000-0000000000d1'::uuid, 'admin_exam_intelligence', 'notification',
        'rg314.pdf', 'application/pdf', 'b', 'p/rg314.pdf', 'rg314-h1', 'processed');

-- R1: verified, no source document  -> must be demoted.
-- R2: draft                         -> untouched.
-- R3: verified, document-backed     -> untouched.
insert into public.exam_eligibility_rules
  (id, exam_id, scope, rule_type, value_num, value_text, source_url,
   reviewer_status, verified_by, verified_at, source_document_id, source_page_start, source_page_end)
values
  ('31400000-0000-0000-0000-0000000000b1'::uuid, '31400000-0000-0000-0000-000000000002'::uuid,
   'sc', 'attempts_max', 32, null, 'https://example.test/', 'verified',
   '31400000-0000-0000-0000-0000000000a1'::uuid, now() - interval '1 day', null, null, null),
  ('31400000-0000-0000-0000-0000000000b2'::uuid, '31400000-0000-0000-0000-000000000002'::uuid,
   'all', 'nationality', null, 'Indian', null, 'draft',
   null, null, null, null, null),
  ('31400000-0000-0000-0000-0000000000b3'::uuid, '31400000-0000-0000-0000-000000000002'::uuid,
   'all', 'education_min_level', null, 'graduation', null, 'verified',
   '31400000-0000-0000-0000-0000000000a1'::uuid, now() - interval '1 day',
   '31400000-0000-0000-0000-0000000000d1'::uuid, 3, 4);

create temp table _rg314_before on commit drop as
select * from public.exam_eligibility_rules
where exam_id = '31400000-0000-0000-0000-000000000002'::uuid;

-- ── Run 1 ───────────────────────────────────────────────────────────────────
-- ELIG-FIX-0 BODY BEGIN
DO $elig_fix_0$
DECLARE
  v_rule         record;
  v_n            int;
  v_demoted      int := 0;
  v_audit_before int;
  v_audit_after  int;
  v_left         int;
BEGIN
  SELECT count(*) INTO v_audit_before
  FROM public.admin_audit_logs
  WHERE notes = 'ELIG-FIX-0'
    AND action = 'eligibility_rule.demote';

  FOR v_rule IN
    SELECT r.id, r.exam_id, r.scope, r.rule_type, r.value_num, r.value_text,
           r.stream_id, r.source_url
    FROM public.exam_eligibility_rules r
    WHERE r.reviewer_status = 'verified'
      AND r.source_document_id IS NULL
    ORDER BY r.id
    FOR UPDATE
  LOOP
    -- a. Audit row first.
    INSERT INTO public.admin_audit_logs (
      actor_id, actor_email, action, entity_type, entity_id, new_value, notes
    )
    VALUES (
      NULL, NULL,
      'eligibility_rule.demote',
      'exam_eligibility_rule',
      v_rule.id::text,
      jsonb_build_object(
        'from_status', 'verified',
        'to_status',   'draft',
        'reason',      'unsourced_verified_rule',
        'exam_id',     v_rule.exam_id,
        'scope',       v_rule.scope,
        'rule_type',   v_rule.rule_type,
        'value_num',   v_rule.value_num,
        'value_text',  v_rule.value_text,
        'stream_id',   v_rule.stream_id,
        'source_url',  v_rule.source_url
      ),
      'ELIG-FIX-0'
    );

    -- b. Demote; clear the verifier stamp.
    UPDATE public.exam_eligibility_rules
    SET reviewer_status = 'draft',
        verified_by     = NULL,
        verified_at     = NULL,
        updated_at      = now()
    WHERE id = v_rule.id
      AND reviewer_status = 'verified'
      AND source_document_id IS NULL;
    GET DIAGNOSTICS v_n = ROW_COUNT;
    IF v_n <> 1 THEN
      RAISE EXCEPTION 'elig-fix-0: rule % was not demoted (rows updated: %)', v_rule.id, v_n;
    END IF;
    v_demoted := v_demoted + 1;
  END LOOP;

  -- Self-checks: any failure rolls the whole migration back.
  SELECT count(*) INTO v_left
  FROM public.exam_eligibility_rules
  WHERE reviewer_status = 'verified'
    AND source_document_id IS NULL;
  IF v_left > 0 THEN
    RAISE EXCEPTION 'elig-fix-0 self-check: % unsourced rule(s) still verified', v_left;
  END IF;

  SELECT count(*) INTO v_audit_after
  FROM public.admin_audit_logs
  WHERE notes = 'ELIG-FIX-0'
    AND action = 'eligibility_rule.demote';
  IF v_audit_after - v_audit_before <> v_demoted THEN
    RAISE EXCEPTION 'elig-fix-0 self-check: % audit row(s) written for % demoted rule(s)',
      v_audit_after - v_audit_before, v_demoted;
  END IF;

  RAISE NOTICE 'elig-fix-0: demoted % unsourced verified eligibility rule(s) to draft', v_demoted;
END
$elig_fix_0$;
-- ELIG-FIX-0 BODY END

-- ── Assertions after run 1 ──────────────────────────────────────────────────
DO $$
DECLARE
  r     public.exam_eligibility_rules%ROWTYPE;
  v_b   record;
  v_n   int;
  v_new jsonb;
BEGIN
  -- 1. R1 demoted, stamps cleared, nothing else changed.
  SELECT * INTO r FROM public.exam_eligibility_rules
  WHERE id = '31400000-0000-0000-0000-0000000000b1'::uuid;
  SELECT * INTO v_b FROM _rg314_before WHERE id = r.id;
  IF r.reviewer_status <> 'draft' OR r.verified_by IS NOT NULL OR r.verified_at IS NOT NULL THEN
    RAISE EXCEPTION 'FAIL[R1 demoted]: status=% verified_by=% verified_at=%',
      r.reviewer_status, r.verified_by, r.verified_at;
  END IF;
  IF (r.exam_id, r.scope, r.rule_type, r.value_num, r.value_text, r.stream_id,
      r.source_url, r.source_document_id, r.is_knockout, r.value_json, r.created_by)
     IS DISTINCT FROM
     (v_b.exam_id, v_b.scope, v_b.rule_type, v_b.value_num, v_b.value_text, v_b.stream_id,
      v_b.source_url, v_b.source_document_id, v_b.is_knockout, v_b.value_json, v_b.created_by) THEN
    RAISE EXCEPTION 'FAIL[R1 other columns unchanged]';
  END IF;
  RAISE NOTICE 'PASS[R1 demoted to draft, verifier stamps cleared, other columns unchanged]';

  SELECT count(*), max(new_value::text)::jsonb INTO v_n, v_new
  FROM public.admin_audit_logs
  WHERE notes = 'ELIG-FIX-0'
    AND entity_type = 'exam_eligibility_rule'
    AND entity_id = '31400000-0000-0000-0000-0000000000b1';
  IF v_n <> 1 THEN
    RAISE EXCEPTION 'FAIL[R1 audit]: expected 1 ELIG-FIX-0 audit row, found %', v_n;
  END IF;
  IF v_new->>'from_status' <> 'verified' OR v_new->>'to_status' <> 'draft'
     OR v_new->>'reason' <> 'unsourced_verified_rule'
     OR v_new->>'rule_type' <> 'attempts_max' OR v_new->>'scope' <> 'sc'
     OR (v_new->>'value_num')::numeric <> 32
     OR v_new->>'source_url' <> 'https://example.test/' THEN
    RAISE EXCEPTION 'FAIL[R1 audit payload]: %', v_new;
  END IF;
  IF EXISTS (
    SELECT 1 FROM public.admin_audit_logs
    WHERE notes = 'ELIG-FIX-0' AND entity_id = '31400000-0000-0000-0000-0000000000b1'
      AND (actor_id IS NOT NULL OR actor_email IS NOT NULL OR action <> 'eligibility_rule.demote')
  ) THEN
    RAISE EXCEPTION 'FAIL[R1 audit actor/action]';
  END IF;
  RAISE NOTICE 'PASS[R1 has exactly one ELIG-FIX-0 audit row with the locked payload]';

  -- 2. R2 (draft) and R3 (document-backed verified) untouched, no audit rows.
  SELECT count(*) INTO v_n
  FROM public.exam_eligibility_rules cur
  JOIN _rg314_before b ON b.id = cur.id
  WHERE cur.id IN ('31400000-0000-0000-0000-0000000000b2'::uuid,
                   '31400000-0000-0000-0000-0000000000b3'::uuid)
    AND to_jsonb(cur) IS DISTINCT FROM to_jsonb(b);
  IF v_n <> 0 THEN
    RAISE EXCEPTION 'FAIL[R2/R3 untouched]: % row(s) changed', v_n;
  END IF;
  SELECT count(*) INTO v_n FROM public.admin_audit_logs
  WHERE notes = 'ELIG-FIX-0'
    AND entity_id IN ('31400000-0000-0000-0000-0000000000b2',
                      '31400000-0000-0000-0000-0000000000b3');
  IF v_n <> 0 THEN
    RAISE EXCEPTION 'FAIL[R2/R3 no audit]: % audit row(s)', v_n;
  END IF;
  RAISE NOTICE 'PASS[draft rule and document-backed verified rule untouched, not audited]';
END $$;

create temp table _rg314_after_run1 on commit drop as
select * from public.exam_eligibility_rules;
create temp table _rg314_audit_count on commit drop as
select count(*) as n from public.admin_audit_logs where notes = 'ELIG-FIX-0';

-- ── Run 2 (idempotency) ─────────────────────────────────────────────────────
-- Same body as run 1, verbatim; it must find no targets.
-- ELIG-FIX-0 BODY BEGIN
DO $elig_fix_0$
DECLARE
  v_rule         record;
  v_n            int;
  v_demoted      int := 0;
  v_audit_before int;
  v_audit_after  int;
  v_left         int;
BEGIN
  SELECT count(*) INTO v_audit_before
  FROM public.admin_audit_logs
  WHERE notes = 'ELIG-FIX-0'
    AND action = 'eligibility_rule.demote';

  FOR v_rule IN
    SELECT r.id, r.exam_id, r.scope, r.rule_type, r.value_num, r.value_text,
           r.stream_id, r.source_url
    FROM public.exam_eligibility_rules r
    WHERE r.reviewer_status = 'verified'
      AND r.source_document_id IS NULL
    ORDER BY r.id
    FOR UPDATE
  LOOP
    -- a. Audit row first.
    INSERT INTO public.admin_audit_logs (
      actor_id, actor_email, action, entity_type, entity_id, new_value, notes
    )
    VALUES (
      NULL, NULL,
      'eligibility_rule.demote',
      'exam_eligibility_rule',
      v_rule.id::text,
      jsonb_build_object(
        'from_status', 'verified',
        'to_status',   'draft',
        'reason',      'unsourced_verified_rule',
        'exam_id',     v_rule.exam_id,
        'scope',       v_rule.scope,
        'rule_type',   v_rule.rule_type,
        'value_num',   v_rule.value_num,
        'value_text',  v_rule.value_text,
        'stream_id',   v_rule.stream_id,
        'source_url',  v_rule.source_url
      ),
      'ELIG-FIX-0'
    );

    -- b. Demote; clear the verifier stamp.
    UPDATE public.exam_eligibility_rules
    SET reviewer_status = 'draft',
        verified_by     = NULL,
        verified_at     = NULL,
        updated_at      = now()
    WHERE id = v_rule.id
      AND reviewer_status = 'verified'
      AND source_document_id IS NULL;
    GET DIAGNOSTICS v_n = ROW_COUNT;
    IF v_n <> 1 THEN
      RAISE EXCEPTION 'elig-fix-0: rule % was not demoted (rows updated: %)', v_rule.id, v_n;
    END IF;
    v_demoted := v_demoted + 1;
  END LOOP;

  -- Self-checks: any failure rolls the whole migration back.
  SELECT count(*) INTO v_left
  FROM public.exam_eligibility_rules
  WHERE reviewer_status = 'verified'
    AND source_document_id IS NULL;
  IF v_left > 0 THEN
    RAISE EXCEPTION 'elig-fix-0 self-check: % unsourced rule(s) still verified', v_left;
  END IF;

  SELECT count(*) INTO v_audit_after
  FROM public.admin_audit_logs
  WHERE notes = 'ELIG-FIX-0'
    AND action = 'eligibility_rule.demote';
  IF v_audit_after - v_audit_before <> v_demoted THEN
    RAISE EXCEPTION 'elig-fix-0 self-check: % audit row(s) written for % demoted rule(s)',
      v_audit_after - v_audit_before, v_demoted;
  END IF;

  RAISE NOTICE 'elig-fix-0: demoted % unsourced verified eligibility rule(s) to draft', v_demoted;
END
$elig_fix_0$;
-- ELIG-FIX-0 BODY END

DO $$
DECLARE v_n int;
BEGIN
  SELECT count(*) INTO v_n
  FROM public.exam_eligibility_rules cur
  JOIN _rg314_after_run1 a ON a.id = cur.id
  WHERE to_jsonb(cur) IS DISTINCT FROM to_jsonb(a);
  IF v_n <> 0 THEN
    RAISE EXCEPTION 'FAIL[idempotent rows]: % row(s) changed on re-run', v_n;
  END IF;
  IF (SELECT count(*) FROM public.admin_audit_logs WHERE notes = 'ELIG-FIX-0')
     <> (SELECT n FROM _rg314_audit_count) THEN
    RAISE EXCEPTION 'FAIL[idempotent audit]: re-run wrote new ELIG-FIX-0 audit rows';
  END IF;
  RAISE NOTICE 'PASS[re-run changes nothing and writes no new audit rows]';
END $$;

do $$ begin raise notice 'ALL RG314 CHECKS COMPLETE'; end $$;

ROLLBACK;
