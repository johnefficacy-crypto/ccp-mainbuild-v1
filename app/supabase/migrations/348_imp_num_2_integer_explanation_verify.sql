-- 348_imp_num_2_integer_explanation_verify.sql
-- IMP-NUM-2 P4 — let an AUTHORED INTEGER question's explanation be verified.
--
-- Migration 310 refuses `verified` for a mock-keyed explanation whose
-- final_answer_mock_option_id is null, in two places: the guard trigger
-- (pyq_question_explanations_guard, step 3) and the fenced review RPC
-- (cms_review_pyq_question_explanation). An integer (type-in) question has no
-- options, so its explanation can never carry a final answer option and could
-- never be verified; the learner explanation read serves verified rows only.
--
-- Both functions are re-created from their 310 bodies (the live definitions,
-- checked byte-for-byte before writing this) with ONE change each: the
-- mock-side final-answer refusal is skipped only when the keyed question has
-- question_type = 'integer' and a valid numeric_answer (a JSON number, or an
-- object whose "value" is a number or a numeric string — the shape
-- mock_engine._numeric_answer_spec grades). The licence and ambiguity checks
-- run before it, unchanged, so such a row must also have a cleared licence and
-- ambiguity_status = 'none'. Every other rule stays fail-closed: an MCQ row,
-- an integer row with no or an invalid numeric_answer, and every PYQ-keyed row
-- are refused exactly as before. The trigger is changed too because the RPC's
-- own UPDATE fires it; changing the RPC alone would still refuse the verify.
--
-- Signatures, grants, the trigger binding and the RLS policy are unchanged.
-- No data is written.

begin;

-- ── Guard (310 body; integer branch in step 3) ─────────────────────────────
create or replace function public.pyq_question_explanations_guard()
returns trigger
language plpgsql
as $fn$
declare
  v_q uuid;
begin
  -- 1. Same-question integrity for the structured answer references.
  if new.final_answer_option_id is not null then
    select question_id into v_q
      from public.pyq_options where id = new.final_answer_option_id for share;
    if v_q is null or v_q is distinct from new.question_id then
      raise exception
        'final_answer_option_id % does not belong to question %',
        new.final_answer_option_id, new.question_id;
    end if;
  end if;
  if new.alternate_answer_option_id is not null then
    select question_id into v_q
      from public.pyq_options where id = new.alternate_answer_option_id for share;
    if v_q is null or v_q is distinct from new.question_id then
      raise exception
        'alternate_answer_option_id % does not belong to question %',
        new.alternate_answer_option_id, new.question_id;
    end if;
  end if;
  -- 1b. Same rule for authored rows against mock_question_options.
  if new.final_answer_mock_option_id is not null then
    select question_id into v_q
      from public.mock_question_options where id = new.final_answer_mock_option_id for share;
    if v_q is null or v_q is distinct from new.mock_question_id then
      raise exception
        'final_answer_mock_option_id % does not belong to mock question %',
        new.final_answer_mock_option_id, new.mock_question_id;
    end if;
  end if;
  if new.alternate_answer_mock_option_id is not null then
    select question_id into v_q
      from public.mock_question_options where id = new.alternate_answer_mock_option_id for share;
    if v_q is null or v_q is distinct from new.mock_question_id then
      raise exception
        'alternate_answer_mock_option_id % does not belong to mock question %',
        new.alternate_answer_mock_option_id, new.mock_question_id;
    end if;
  end if;

  -- 2. Editing an already-verified row (without an explicit status change in the
  --    same statement) forces re-review. Covers ALL learner-facing content AND
  --    trust/provenance fields, now including the authored-side keys.
  if tg_op = 'UPDATE'
     and old.reviewer_status = 'verified'
     and new.reviewer_status is not distinct from old.reviewer_status
     and (
       -- learner-facing content
       new.explanation_text is distinct from old.explanation_text
       or new.short_explanation is distinct from old.short_explanation
       or new.solution_steps is distinct from old.solution_steps
       or new.option_rationales is distinct from old.option_rationales
       or new.formula_used is distinct from old.formula_used
       or new.common_traps is distinct from old.common_traps
       or new.final_answer_option_id is distinct from old.final_answer_option_id
       or new.alternate_answer_option_id is distinct from old.alternate_answer_option_id
       or new.final_answer_mock_option_id is distinct from old.final_answer_mock_option_id
       or new.alternate_answer_mock_option_id is distinct from old.alternate_answer_mock_option_id
       or new.ambiguity_status is distinct from old.ambiguity_status
       -- identity
       or new.question_id is distinct from old.question_id
       or new.mock_question_id is distinct from old.mock_question_id
       -- trust / provenance
       or new.explanation_source_type is distinct from old.explanation_source_type
       or new.source_url is distinct from old.source_url
       or new.source_document_id is distinct from old.source_document_id
       or new.source_hash is distinct from old.source_hash
       or new.license_status is distinct from old.license_status
     )
  then
    new.reviewer_status := 'needs_correction';
    new.reviewed_by := null;
    new.reviewed_at := null;
  end if;

  -- 3. Fail-closed verification preconditions (initial verify + direct changes).
  if new.reviewer_status = 'verified' then
    if new.license_status not in ('owned', 'licensed', 'public_domain') then
      raise exception 'verify_requires_cleared_license: license_status=%', new.license_status;
    end if;
    if new.ambiguity_status <> 'none' then
      raise exception 'verify_requires_resolved_ambiguity: ambiguity_status=%', new.ambiguity_status;
    end if;
    if new.question_id is not null and new.final_answer_option_id is null then
      raise exception 'verify_requires_final_answer: final_answer_option_id is null';
    end if;
    if new.mock_question_id is not null and new.final_answer_mock_option_id is null
       and not exists (
         select 1 from public.mock_question_bank b
          where b.id = new.mock_question_id
            and b.question_type = 'integer'
            and (
              jsonb_typeof(b.numeric_answer) = 'number'
              or (jsonb_typeof(b.numeric_answer) = 'object'
                  and (jsonb_typeof(b.numeric_answer -> 'value') = 'number'
                       or (jsonb_typeof(b.numeric_answer -> 'value') = 'string'
                           and b.numeric_answer ->> 'value'
                               ~ '^\s*[-+]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][-+]?[0-9]+)?\s*$')))
            )
       ) then
      raise exception 'verify_requires_final_answer: final_answer_mock_option_id is null';
    end if;
    if new.reviewed_by is null or new.reviewed_at is null then
      raise exception 'verify_requires_reviewer_identity: reviewed_by/reviewed_at must be set';
    end if;
  end if;

  return new;
end;
$fn$;

-- ── Fenced review RPC (310 body; integer branch in the verify precondition) ─
create or replace function public.cms_review_pyq_question_explanation(
  p_id              text,
  p_expected_status text,
  p_target_status   text,
  p_reviewer_notes  text,
  p_actor_user_id   text,
  p_actor_email     text
)
returns jsonb
language plpgsql
security definer
set search_path = public
as $fn$
declare
  v_row public.pyq_question_explanations;
  v_audit_id uuid;
begin
  if p_target_status not in ('verified', 'rejected', 'needs_correction', 'pending') then
    raise exception 'invalid_target_status: %', p_target_status;
  end if;

  select * into v_row
    from public.pyq_question_explanations
   where id = p_id::uuid
   for update;
  if not found then
    raise exception 'not_found: explanation % does not exist', p_id;
  end if;

  if v_row.reviewer_status is distinct from p_expected_status then
    raise exception 'concurrent_modification: expected % but row is %',
      p_expected_status, v_row.reviewer_status;
  end if;

  -- Transition matrix.
  if not (
       (v_row.reviewer_status = 'pending'          and p_target_status in ('verified', 'rejected', 'needs_correction'))
    or (v_row.reviewer_status = 'needs_correction' and p_target_status in ('verified', 'rejected', 'pending'))
    or (v_row.reviewer_status = 'verified'         and p_target_status in ('needs_correction', 'rejected'))
    or (v_row.reviewer_status = 'rejected'         and p_target_status in ('pending', 'needs_correction'))
  ) then
    raise exception 'transition_not_allowed: % -> %', v_row.reviewer_status, p_target_status;
  end if;

  if p_target_status = 'verified' then
    -- Preconditions (belt-and-suspenders with the guard trigger).
    if v_row.license_status not in ('owned', 'licensed', 'public_domain') then
      raise exception 'verify_requires_cleared_license: license_status=%', v_row.license_status;
    end if;
    if v_row.ambiguity_status <> 'none' then
      raise exception 'verify_requires_resolved_ambiguity: ambiguity_status=%', v_row.ambiguity_status;
    end if;
    if v_row.question_id is not null and v_row.final_answer_option_id is null then
      raise exception 'verify_requires_final_answer: final_answer_option_id is null';
    end if;
    if v_row.mock_question_id is not null and v_row.final_answer_mock_option_id is null
       and not exists (
         select 1 from public.mock_question_bank b
          where b.id = v_row.mock_question_id
            and b.question_type = 'integer'
            and (
              jsonb_typeof(b.numeric_answer) = 'number'
              or (jsonb_typeof(b.numeric_answer) = 'object'
                  and (jsonb_typeof(b.numeric_answer -> 'value') = 'number'
                       or (jsonb_typeof(b.numeric_answer -> 'value') = 'string'
                           and b.numeric_answer ->> 'value'
                               ~ '^\s*[-+]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][-+]?[0-9]+)?\s*$')))
            )
       ) then
      raise exception 'verify_requires_final_answer: final_answer_mock_option_id is null';
    end if;
    update public.pyq_question_explanations
       set reviewer_status = 'verified',
           reviewed_by = p_actor_user_id::uuid,
           reviewed_at = now(),
           updated_at = now()
     where id = v_row.id;
  elsif p_target_status in ('rejected', 'needs_correction') then
    update public.pyq_question_explanations
       set reviewer_status = p_target_status,
           reviewed_by = p_actor_user_id::uuid,
           reviewed_at = now(),
           updated_at = now()
     where id = v_row.id;
  else  -- 'pending' reset
    update public.pyq_question_explanations
       set reviewer_status = 'pending',
           reviewed_by = null,
           reviewed_at = null,
           updated_at = now()
     where id = v_row.id;
  end if;

  insert into public.admin_audit_logs
    (actor_id, actor_email, admin_user_id, action, entity_type, entity_id, old_value, new_value, notes)
  values
    (nullif(p_actor_user_id, '')::uuid, p_actor_email, nullif(p_actor_user_id, '')::uuid,
     'pyq_explanation_review_transition', 'pyq_question_explanation', v_row.id::text,
     jsonb_build_object('reviewer_status', v_row.reviewer_status),
     jsonb_build_object('reviewer_status', p_target_status),
     p_reviewer_notes)
  returning id into v_audit_id;

  return jsonb_build_object(
    'ok', true,
    'id', v_row.id,
    'prev_status', v_row.reviewer_status,
    'new_status', p_target_status,
    'audit_id', v_audit_id
  );
end;
$fn$;

revoke execute on function public.cms_review_pyq_question_explanation(text, text, text, text, text, text) from public;
revoke execute on function public.cms_review_pyq_question_explanation(text, text, text, text, text, text) from anon;
revoke execute on function public.cms_review_pyq_question_explanation(text, text, text, text, text, text) from authenticated;
grant  execute on function public.cms_review_pyq_question_explanation(text, text, text, text, text, text) to service_role;

commit;

notify pgrst, 'reload schema';

-- DOWN (manual): re-apply the 310 bodies of pyq_question_explanations_guard()
-- and cms_review_pyq_question_explanation(). Integer explanations verified in
-- the meantime stay verified (the guard only checks on a write).
