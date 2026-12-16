-- 343_ewp_sw_1_advisory_no_evidence.sql
-- EWP-SW-1 / SW-a (locked 2026-12-15): an issue with severity = 'advisory' never
-- produces mastery evidence, from any evaluator (mock, deterministic style pass,
-- or a future semantic/LLM evaluator). Advisory issues are still stored,
-- projected, shown to the learner and tracked through lineage and resolution
-- events exactly as before — only the evidence derivation ignores them.
--
-- Three functions must agree, or the outbox drain rejects its own payload:
--   1. ewp_claim_mastery_outbox (latest body: 222) — the worker's view.
--      * v_resolved counts only resolution events of non-advisory issues.
--      * v_projs excludes advisory issues and carries 'severity' per projection
--        (the worker skips advisory defensively; it never should fire).
--   2. ewp_complete_mastery_outbox_batch (latest body: 209) — the server-derived
--      EXPECTED set the payload must match exactly. Same two filters.
--   3. ewp_claim_evaluation_job (latest body: 222) — active_prior_issues items
--      now carry 'severity', so evaluation_worker.py can exclude advisory priors
--      from resolved_count when it derives the unit evidence key / tier at
--      grading time. ewp_private.ewp_prior_active_issues is NOT changed (its
--      return type stays as-is; severity is looked up by issue_event_id).
--
-- Bodies are copied verbatim from the latest definitions; the only edits are
-- the filters / keys listed above (pinned by
-- app/backend/tests/study_os/test_migration_343_advisory_no_evidence.py).
-- Signatures unchanged, so ACLs persist; grants re-issued for the record.
-- No table or data change. No landed migration edited.

-- 3. Evaluation-job claim: active_prior_issues items carry severity.
CREATE OR REPLACE FUNCTION public.ewp_claim_evaluation_job(
  p_lease_seconds int DEFAULT 900,
  p_job_kinds text[] DEFAULT ARRAY['language_evaluation','rubric_evaluation']
) RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_job     public.writing_evaluation_jobs%ROWTYPE;
  v_token   uuid := gen_random_uuid();
  v_eval    public.writing_evaluations%ROWTYPE;
  v_ver     public.writing_unit_versions%ROWTYPE;
  v_unit    public.writing_session_units%ROWTYPE;
  v_session public.writing_sessions%ROWTYPE;
  v_snap    jsonb;
  v_maxver  int;
  v_is_current boolean;
BEGIN
  SELECT * INTO v_job FROM public.writing_evaluation_jobs j
  WHERE j.status = 'pending'
    AND j.job_kind = ANY(p_job_kinds)
    AND (j.scheduled_for IS NULL OR j.scheduled_for <= now())
  ORDER BY j.created_at
  FOR UPDATE SKIP LOCKED
  LIMIT 1;
  IF NOT FOUND THEN
    RETURN NULL;
  END IF;

  UPDATE public.writing_evaluation_jobs
  SET status = 'running', locked_at = now(), claim_token = v_token,
      attempts = attempts + 1, updated_at = now()
  WHERE id = v_job.id;

  SELECT * INTO v_eval FROM public.writing_evaluations WHERE id = v_job.evaluation_id;
  SELECT * INTO v_ver  FROM public.writing_unit_versions WHERE id = v_eval.unit_version_id;
  SELECT * INTO v_unit FROM public.writing_session_units WHERE id = v_ver.unit_id;
  SELECT * INTO v_session FROM public.writing_sessions WHERE id = v_unit.session_id;
  v_snap := v_session.prompt_snapshot;

  SELECT MAX(version_number) INTO v_maxver
  FROM public.writing_unit_versions WHERE unit_id = v_unit.id;
  v_is_current := (v_ver.version_number = v_maxver);

  IF v_job.job_kind = 'language_evaluation' THEN
    UPDATE public.writing_evaluations
    SET language_status = 'running', updated_at = now()
    WHERE id = v_eval.id AND language_status IN ('queued','failed','running');
  END IF;

  RETURN jsonb_build_object(
    'job_id',           v_job.id,
    'claim_token',      v_token,
    'job_kind',         v_job.job_kind,
    'generation',       v_job.generation,
    'attempts',         v_job.attempts + 1,
    'max_attempts',     v_job.max_attempts,
    'evaluation_id',    v_eval.id,
    'evaluation_revision', v_eval.evaluation_revision,
    'deterministic_status', v_eval.deterministic_status,
    'unit_version_id',  v_ver.id,
    'version_number',   v_ver.version_number,
    'is_current',       v_is_current,
    'answer_text',      v_ver.answer_text,
    'content_hash',     v_ver.content_hash,
    'unit_id',          v_unit.id,
    'unit_number',      v_unit.unit_number,
    'unit_status',      v_unit.status,
    'microtopic_id',    v_unit.practice_microtopic_id,
    'session_id',       v_session.id,
    'user_id',          v_session.user_id,
    'mode',             v_session.mode,
    'projection_revision', v_session.projection_revision,
    'exercise_type',    v_snap->>'exercise_type',
    'topic_id',         (v_snap->>'topic_id')::uuid,
    'exam_id',          v_session.exam_id,
    'prompt_text',      v_snap->>'prompt_text',
    'source_text',      v_snap->>'source_text',
    'rubric_dimensions', COALESCE(v_snap->'rubric_dimensions', '[]'::jsonb),
    'active_prior_issues', COALESCE((
      SELECT jsonb_agg(jsonb_build_object(
        'issue_event_id', a.issue_event_id, 'issue_type', a.issue_type,
        'lineage_id', a.lineage_id, 'quoted_text', a.quoted_text,
        'severity', (SELECT pi.severity FROM public.writing_issue_events pi
                     WHERE pi.id = a.issue_event_id)))
      FROM ewp_private.ewp_prior_active_issues(v_unit.id, v_ver.version_number) a
    ), '[]'::jsonb),
    'resolved_prior_lineages', COALESCE((
      SELECT jsonb_agg(DISTINCT i.lineage_id)
      FROM public.writing_issue_resolution_events r
      JOIN public.writing_issue_events i ON i.id = r.issue_event_id
      JOIN public.writing_evaluations e2 ON e2.id = i.evaluation_id
      JOIN public.writing_unit_versions v2 ON v2.id = e2.unit_version_id
      WHERE v2.unit_id = v_unit.id AND r.outcome = 'resolved'
        AND NOT ewp_private.ewp_issue_effectively_invalidated(i.id)
    ), '[]'::jsonb)
  );
END;
$$;

-- 1. Mastery-outbox claim: advisory issues earn no evidence.
CREATE OR REPLACE FUNCTION public.ewp_claim_mastery_outbox(p_lease_seconds int DEFAULT 900)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_row     public.writing_mastery_outbox%ROWTYPE;
  v_token   uuid := gen_random_uuid();
  v_eval    public.writing_evaluations%ROWTYPE;
  v_ver     public.writing_unit_versions%ROWTYPE;
  v_unit    public.writing_session_units%ROWTYPE;
  v_session public.writing_sessions%ROWTYPE;
  v_snap    jsonb;
  v_must_fix boolean;
  v_resolved int;
  v_projs   jsonb;
BEGIN
  SELECT * INTO v_row FROM public.writing_mastery_outbox o
  WHERE o.status = 'pending' AND o.source_kind = 'evaluation'
  ORDER BY o.created_at
  FOR UPDATE SKIP LOCKED
  LIMIT 1;
  IF NOT FOUND THEN RETURN NULL; END IF;

  UPDATE public.writing_mastery_outbox
  SET status = 'processing', locked_at = now(), claim_token = v_token, attempts = attempts + 1
  WHERE id = v_row.id;

  SELECT * INTO v_eval FROM public.writing_evaluations WHERE id = v_row.evaluation_id;
  SELECT * INTO v_ver  FROM public.writing_unit_versions WHERE id = v_eval.unit_version_id;
  SELECT * INTO v_unit FROM public.writing_session_units WHERE id = v_ver.unit_id;
  SELECT * INTO v_session FROM public.writing_sessions WHERE id = v_unit.session_id;
  v_snap := v_session.prompt_snapshot;

  v_must_fix := EXISTS (
    SELECT 1 FROM public.writing_issue_events i
    WHERE i.evaluation_id = v_eval.id AND i.severity = 'must_fix' AND i.affects_current_state = TRUE);
  SELECT count(*)::int INTO v_resolved FROM public.writing_issue_resolution_events r
  JOIN public.writing_issue_events ri ON ri.id = r.issue_event_id
  WHERE r.resolving_evaluation_id = v_eval.id AND r.outcome = 'resolved'
    AND ri.severity <> 'advisory';

  SELECT COALESCE(jsonb_agg(jsonb_build_object(
    'issue_projection_id', pr.id,
    'microtopic_id', ie.microtopic_id,
    'issue_type', ie.issue_type,
    'severity', ie.severity,
    'evidence_tier', 'correction'
  ) ORDER BY pr.created_at, pr.id), '[]'::jsonb) INTO v_projs
  FROM public.writing_issue_resolution_events r
  JOIN public.writing_issue_events ie ON ie.id = r.issue_event_id
  JOIN public.writing_issue_projections pr
    ON pr.issue_event_id = ie.id AND pr.projection_kind = 'automatic'
  WHERE r.resolving_evaluation_id = v_eval.id
    AND r.outcome = 'resolved'
    AND ie.severity <> 'advisory'
    AND ie.affects_current_state = TRUE
    AND NOT ewp_private.ewp_issue_effectively_invalidated(ie.id);

  RETURN jsonb_build_object(
    'id', v_row.id, 'claim_token', v_token, 'evidence_op', v_row.evidence_op, 'user_id', v_row.user_id,
    'mastery_flag_state', v_row.mastery_flag_state, 'idempotency_key', v_row.idempotency_key,
    'evaluation_id', v_eval.id, 'overall_status', v_eval.overall_status,
    'topic_id', (v_snap->>'topic_id')::uuid, 'exam_id', v_session.exam_id,
    'exercise_type', v_snap->>'exercise_type',
    'microtopic_id', v_unit.practice_microtopic_id, 'source_entity_id', v_session.id,
    'has_unresolved_must_fix', v_must_fix, 'resolved_issue_count', v_resolved,
    'issue_projections', v_projs);
END;
$$;

-- 2. Batch completion: server-derived expected set excludes advisory issues.
CREATE OR REPLACE FUNCTION public.ewp_complete_mastery_outbox_batch(
  p_id uuid,
  p_claim_token uuid,
  p_pairs jsonb   -- array of {evidence, shadow}; NULL/[] => ack no-op
) RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_row     public.writing_mastery_outbox%ROWTYPE;
  v_ctx     record;
  v_eval    public.writing_evaluations%ROWTYPE;
  v_must_fix boolean;
  v_resolved int;
  v_unit_tier text;
  v_pair    jsonb;
  v_ev      jsonb;
  v_sh      jsonb;
  v_op      text;
  v_tier    text;
  v_proj    uuid;
  v_micro   uuid;
  v_key     text;
  v_wrote   int := 0;
  v_expected int;
  v_exp     record;
BEGIN
  SELECT * INTO v_row FROM public.writing_mastery_outbox WHERE id = p_id FOR UPDATE;
  IF NOT FOUND THEN RAISE EXCEPTION 'ewp_outbox_not_found: %', p_id; END IF;
  IF v_row.status <> 'processing' OR v_row.claim_token IS DISTINCT FROM p_claim_token THEN
    RAISE EXCEPTION 'ewp_outbox_fencing_failed: % is not owned by this claim', p_id;
  END IF;
  IF v_row.source_kind <> 'evaluation' THEN
    RAISE EXCEPTION 'ewp_outbox_wrong_kind: batch completion is for evaluation rows only (%)', v_row.source_kind;
  END IF;

  SELECT * INTO v_ctx FROM ewp_private.ewp_outbox_evidence_context(p_id);
  SELECT * INTO v_eval FROM public.writing_evaluations WHERE id = v_row.evaluation_id;
  v_must_fix := EXISTS (
    SELECT 1 FROM public.writing_issue_events i
    WHERE i.evaluation_id = v_row.evaluation_id AND i.severity = 'must_fix'
      AND i.affects_current_state = TRUE);
  SELECT count(*)::int INTO v_resolved FROM public.writing_issue_resolution_events r
  JOIN public.writing_issue_events ri ON ri.id = r.issue_event_id
  WHERE r.resolving_evaluation_id = v_row.evaluation_id AND r.outcome = 'resolved'
    AND ri.severity <> 'advisory';

  -- SERVER-DERIVED EXPECTED SET (§4.12/§4.12a). The completion NEVER trusts the
  -- worker's row set or tiers: it derives, inside this transaction, the EXACT set
  -- of evidence rows this evaluation must produce (projection ids + microtopic +
  -- tier + key) and requires the supplied payload to match it exactly — count,
  -- uniqueness, projection ids, microtopic and tier. Omission, duplicate and
  -- forged-tier payloads are all rejected.
  CREATE TEMP TABLE IF NOT EXISTS _ewp_expected(
    proj uuid, micro uuid, tier text, key text, matched boolean) ON COMMIT DROP;
  DELETE FROM _ewp_expected;

  -- Unit-level row (projection-less): expected iff the evaluation reached a
  -- terminal-success state with NO unresolved must_fix (mirrors
  -- evidence_deriver.derive_unit_evidence). Tier = 'correction' when the aspirant
  -- resolved ≥1 prior error this evaluation, else 'production'. Its key IS the
  -- outbox idempotency_key.
  IF v_eval.overall_status IN ('completed','terminal_partial') AND NOT v_must_fix THEN
    v_unit_tier := CASE WHEN v_resolved > 0 THEN 'correction' ELSE 'production' END;
    INSERT INTO _ewp_expected(proj, micro, tier, key, matched)
    VALUES (NULL, v_ctx.microtopic_id, v_unit_tier, v_row.idempotency_key, FALSE);
  END IF;

  -- Projection-linked 'correction' rows: exactly one per lineage the aspirant
  -- RESOLVED in this evaluation (outcome='resolved'), linked to the resolved
  -- issue's automatic projection, keyed on the resolved issue's microtopic. A
  -- review-invalidated resolved issue earns nothing.
  INSERT INTO _ewp_expected(proj, micro, tier, key, matched)
  SELECT pr.id, ie.microtopic_id, 'correction',
         ewp_private.ewp_compute_evidence_key(
           'assert', v_row.user_id, v_row.evaluation_id, pr.id, ie.microtopic_id,
           'correction', v_ctx.source_type, NULL),
         FALSE
  FROM public.writing_issue_resolution_events r
  JOIN public.writing_issue_events ie ON ie.id = r.issue_event_id
  JOIN public.writing_issue_projections pr
    ON pr.issue_event_id = ie.id AND pr.projection_kind = 'automatic'
  WHERE r.resolving_evaluation_id = v_row.evaluation_id
    AND r.outcome = 'resolved'
    AND ie.severity <> 'advisory'
    AND ie.affects_current_state = TRUE
    AND NOT ewp_private.ewp_issue_effectively_invalidated(ie.id);

  SELECT count(*) INTO v_expected FROM _ewp_expected;

  IF p_pairs IS NOT NULL AND jsonb_typeof(p_pairs) = 'array' THEN
    FOR v_pair IN SELECT * FROM jsonb_array_elements(p_pairs) LOOP
      v_ev := v_pair->'evidence';
      v_sh := v_pair->'shadow';
      v_op   := COALESCE(v_ev->>'evidence_op','assert');
      v_tier := v_ev->>'evidence_tier';
      v_proj := NULLIF(v_ev->>'issue_projection_id','')::uuid;
      v_micro := NULLIF(v_ev->>'microtopic_id','')::uuid;

      -- Row-independent identity binding: user / evaluation / op / eval-level
      -- context are the claimed row's, never the worker's assertion.
      IF (v_ev->>'user_id')::uuid <> v_row.user_id
         OR (v_ev->>'evaluation_id')::uuid IS DISTINCT FROM v_row.evaluation_id
         OR v_op <> v_row.evidence_op
         OR (v_ev->>'topic_id')::uuid IS DISTINCT FROM v_ctx.topic_id
         OR (v_ev->>'source_type') <> v_ctx.source_type
         OR (v_ev->>'source_entity_id')::uuid IS DISTINCT FROM v_ctx.source_entity_id
         OR NULLIF(v_ev->>'exam_id','')::uuid IS DISTINCT FROM v_ctx.exam_id
         OR (v_sh->>'evidence_key') <> (v_ev->>'evidence_key')
         OR (v_sh->>'user_id')::uuid <> v_row.user_id
         OR (v_sh->>'evaluation_id')::uuid IS DISTINCT FROM v_row.evaluation_id
         OR (v_sh->>'evidence_tier') <> v_tier
         OR (v_sh->>'topic_id')::uuid IS DISTINCT FROM v_ctx.topic_id THEN
        RAISE EXCEPTION 'ewp_outbox_payload_mismatch: pair does not match the claimed row %', p_id;
      END IF;

      -- Match this pair to an UNCONSUMED expected row keyed by projection id
      -- (NULL for the unit-level row). Tier and microtopic must match the
      -- server-derived expectation exactly; a re-supplied (duplicate) row finds
      -- no unmatched expected row and is rejected.
      SELECT * INTO v_exp FROM _ewp_expected e
      WHERE e.proj IS NOT DISTINCT FROM v_proj AND e.matched = FALSE
      LIMIT 1;
      IF NOT FOUND THEN
        RAISE EXCEPTION 'ewp_outbox_payload_mismatch: unexpected or duplicate row for projection % (not in the server-derived expected set)', v_proj;
      END IF;
      IF v_tier <> v_exp.tier THEN
        RAISE EXCEPTION 'ewp_outbox_payload_mismatch: forged tier % (expected % for projection %)', v_tier, v_exp.tier, v_proj;
      END IF;
      IF v_micro IS DISTINCT FROM v_exp.micro THEN
        RAISE EXCEPTION 'ewp_outbox_payload_mismatch: microtopic mismatch for projection %', v_proj;
      END IF;
      -- Strongest binding: the re-derived key must equal both the server-derived
      -- expected key AND the worker-supplied evidence key.
      v_key := ewp_private.ewp_compute_evidence_key(
        v_op, v_row.user_id, v_row.evaluation_id, v_proj, v_exp.micro,
        v_tier, v_ctx.source_type, NULL);
      IF v_key <> v_exp.key OR v_key <> (v_ev->>'evidence_key') THEN
        RAISE EXCEPTION 'ewp_outbox_payload_mismatch: re-derived key does not match the expected/supplied evidence_key';
      END IF;

      UPDATE _ewp_expected SET matched = TRUE WHERE proj IS NOT DISTINCT FROM v_proj;

      INSERT INTO public.user_topic_mastery_evidence(
        user_id, exam_id, topic_id, microtopic_id, source_type, source_entity_id,
        evidence_tier, score, confidence, issue_projection_id, evidence_op,
        evidence_key, observed_at)
      VALUES (
        v_row.user_id, v_ctx.exam_id, v_ctx.topic_id, v_exp.micro,
        v_ctx.source_type, v_ctx.source_entity_id, v_tier,
        NULLIF(v_ev->>'score','')::numeric, NULLIF(v_ev->>'confidence','')::numeric,
        v_proj, v_op, v_ev->>'evidence_key', now())
      ON CONFLICT (evidence_key) DO NOTHING;

      INSERT INTO public.writing_mastery_shadow(
        user_id, exam_id, topic_id, microtopic_id, source_type, source_entity_id,
        evaluation_id, issue_projection_id, evidence_tier, score, confidence,
        delta_json, evidence_key)
      VALUES (
        v_row.user_id, v_ctx.exam_id, v_ctx.topic_id, v_exp.micro,
        v_ctx.source_type, v_ctx.source_entity_id, v_row.evaluation_id, v_proj,
        v_tier, NULLIF(v_sh->>'score','')::numeric, NULLIF(v_sh->>'confidence','')::numeric,
        COALESCE(v_sh->'delta_json','{}'::jsonb), v_sh->>'evidence_key')
      ON CONFLICT (evidence_key) DO NOTHING;

      v_wrote := v_wrote + 1;
    END LOOP;
  END IF;

  -- Set equality: every server-derived expected row must have been supplied.
  -- (Omission is rejected here; unexpected/duplicate rows were rejected above.)
  IF EXISTS (SELECT 1 FROM _ewp_expected WHERE matched = FALSE) THEN
    RAISE EXCEPTION 'ewp_outbox_payload_mismatch: payload omits % of % server-derived expected rows',
      (SELECT count(*) FROM _ewp_expected WHERE matched = FALSE), v_expected;
  END IF;

  UPDATE public.writing_mastery_outbox SET status = 'done', processed_at = now() WHERE id = p_id;
  RETURN jsonb_build_object('status','done','wrote_evidence', v_wrote > 0, 'rows', v_wrote);
END;
$$;

-- Grants — preserved from migrations 209/222 (service_role only).
REVOKE ALL ON FUNCTION public.ewp_claim_evaluation_job(int, text[]) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.ewp_claim_evaluation_job(int, text[]) TO service_role;

REVOKE ALL ON FUNCTION public.ewp_claim_mastery_outbox(int) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.ewp_claim_mastery_outbox(int) TO service_role;

REVOKE ALL ON FUNCTION public.ewp_complete_mastery_outbox_batch(uuid,uuid,jsonb) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.ewp_complete_mastery_outbox_batch(uuid,uuid,jsonb) TO service_role;

SELECT pg_notify('pgrst', 'reload schema');
