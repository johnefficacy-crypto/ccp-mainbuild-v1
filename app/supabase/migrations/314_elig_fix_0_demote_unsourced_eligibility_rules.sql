-- 314_elig_fix_0_demote_unsourced_eligibility_rules.sql
-- ELIG-FIX-0 — demote every unsourced "verified" exam eligibility rule to draft.
--
-- Decisions (docs/architecture/eligibility-notification-semantics.md §1):
--   D9  Only document-backed rules may be verified (the migration 257 gate).
--       A verified row carries verified_by, verified_at and source_document_id.
--   D11 Every unsourced verified row moves to draft, platform-wide, through
--       one reviewed data-fix migration.
--
-- Why a migration and not the operator UI: rule status normally changes only
-- through review_exam_eligibility_rule() (migration 257 §D). Here the rows were
-- never verified through that gate. Migration 110 seeded them as 'verified'
-- with only a homepage source_url, and several values are wrong (e.g. RBI
-- SC/ST age_max 32 instead of 35). Demoting 47 rows one by one through the UI
-- would leave wrong verdicts live in the meantime. This is an approved one-time
-- exception of the same class as REG-FIX-1 (migration 312).
--
-- Numbering: 313 belongs to PR #1237 (313_enforce_mock_question_bank_rls_gate.sql,
-- unrelated). This migration takes 314 and must apply after 313.
--
-- Scope: every row WHERE reviewer_status = 'verified' AND source_document_id IS NULL,
-- with no exam or slug filter. There is no production-identity guard: fresh,
-- CI and e2e databases get their migration-110 seed demoted too, which is the
-- intended end state. Migration 110 itself is not edited.
--
-- Per target row, in order:
--   a. one admin_audit_logs row (action 'eligibility_rule.demote',
--      notes 'ELIG-FIX-0', actor NULL: no human actor in a migration);
--   b. reviewer_status 'verified' -> 'draft', verified_by / verified_at cleared,
--      updated_at = now(). No other column changes, nothing is deleted or archived.
-- Migration 257 §B's trg_eer_block_verified_material_edit raises only when OLD
-- and NEW are both 'verified', so this direct demotion is permitted.
--
-- One transaction, idempotent: a second apply finds no targets, changes nothing
-- and writes no audit rows. A failed self-check raises and rolls everything back.
--
-- Consequence: until rules are re-authored and verified through
-- review_exam_eligibility_rule(), GET /api/exams/eligibility-summary returns
-- rule_count = 0 and empty buckets for these exams. Aspirants see no verdict
-- for them (EligibleExamsCard shows its "rules not published yet" state).
-- The evaluator's rules cache (TTL 600 s) can serve the old verdicts for up to
-- 10 minutes after apply.

BEGIN;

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

COMMIT;
