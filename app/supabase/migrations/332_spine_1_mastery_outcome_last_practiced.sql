-- 332_spine_1_mastery_outcome_last_practiced.sql — SPINE-1
--
-- 1. mock_attempt_jobs.outcome (jsonb, nullable): the one outcome object a
--    finished mastery_retry run records — {result, reason, answered,
--    topics_written, topics_below_floor, flag_state}. Written by
--    app/study_os/mastery_writer.py (MasteryWriter._record_outcome). Old rows
--    stay NULL; no backfill.
-- 2. apply_mock_mastery_delta: body byte-identical to 145 except that the
--    user_topic_mastery insert and update also set last_practiced_at = now()
--    (column from 033). Signature, language and INVOKER security unchanged.
-- 3. Grants restated exactly as in 203: service_role only.
--
-- Idempotent: add column if not exists; create or replace; revoke/grant.

alter table public.mock_attempt_jobs
  add column if not exists outcome jsonb;

comment on column public.mock_attempt_jobs.outcome is
  'SPINE-1: outcome of a completed mastery_retry run: {result, reason, answered, topics_written, topics_below_floor, flag_state}. NULL for other job kinds and for runs before migration 332.';

create or replace function public.apply_mock_mastery_delta(
  p_user_id    uuid,
  p_topic_id   uuid,
  p_attempt_id uuid,
  p_delta_db   numeric,
  p_reason     text
) returns jsonb
language plpgsql
as $$
declare
  v_mastery_id uuid;
  v_current    numeric;
  v_new        numeric;
begin
  -- Idempotency: a prior audit row for this (user, topic, attempt) means the
  -- delta was already applied. Silent no-op, not an error.
  perform 1
    from public.user_topic_mastery_audit
   where user_id = p_user_id and topic_id = p_topic_id and attempt_id = p_attempt_id
   limit 1;
  if found then
    return jsonb_build_object('applied', false, 'reason', 'already_applied');
  end if;

  select id, mastery_score
    into v_mastery_id, v_current
    from public.user_topic_mastery
   where user_id = p_user_id and topic_id = p_topic_id
     and exam_id is null and exam_phase_id is null
   limit 1;

  if v_mastery_id is null then
    v_current := 50;  -- unseen topics start at the neutral baseline
  end if;

  v_new := greatest(0, least(100, v_current + p_delta_db));  -- safety clamp

  if v_mastery_id is null then
    insert into public.user_topic_mastery (id, user_id, topic_id, mastery_score, last_practiced_at)
    values (gen_random_uuid(), p_user_id, p_topic_id, v_new, now());
  else
    update public.user_topic_mastery
       set mastery_score = v_new, updated_at = now(), last_practiced_at = now()
     where id = v_mastery_id;
  end if;

  insert into public.user_topic_mastery_audit
    (id, user_id, topic_id, attempt_id, before_mastery_db, after_mastery_db, delta_applied_db, reason)
  values
    (gen_random_uuid(), p_user_id, p_topic_id, p_attempt_id, v_current, v_new, p_delta_db, coalesce(p_reason, 'mock_submit'));

  return jsonb_build_object('applied', true, 'before', v_current, 'after', v_new, 'delta', p_delta_db);
end;
$$;

revoke execute on function public.apply_mock_mastery_delta(uuid, uuid, uuid, numeric, text) from public;
revoke execute on function public.apply_mock_mastery_delta(uuid, uuid, uuid, numeric, text) from anon;
revoke execute on function public.apply_mock_mastery_delta(uuid, uuid, uuid, numeric, text) from authenticated;
grant  execute on function public.apply_mock_mastery_delta(uuid, uuid, uuid, numeric, text) to service_role;
