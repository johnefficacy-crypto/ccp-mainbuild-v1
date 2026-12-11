-- 339_spine_2_mock_review_mastery.sql — SPINE-2
--
-- A self-reported mock review (POST /api/study/mocks/{mock_id}/review on a
-- manual_log / imported_result mock_tests row) now moves mastery through
-- MasteryWriter (app/study_os/mastery_writer.py, process_review) instead of
-- the old direct user_topic_mastery upsert in app/study_os/mastery.py ("W2").
-- A review has no mock_attempts row, so its audit and shadow rows link to the
-- mock_tests row instead:
--
-- 1. user_topic_mastery_audit.mock_test_id — nullable, FK mock_tests(id)
--    on delete set null (mirrors attempt_id). Unique (user_id, topic_id,
--    mock_test_id): first review wins; a re-review applies no second delta.
-- 2. mock_mastery_shadow.mock_test_id — nullable, FK mock_tests(id) on delete
--    cascade (mirrors attempt_id). Unique (mock_test_id, topic_id, flag_state)
--    for the writer's ignore-duplicates upsert.
-- 3. Both tables: CHECK at most one of attempt_id / mock_test_id is set
--    (validated). Both-null is allowed so a deleted mock / attempt nulls the
--    link (on delete set null) instead of blocking the delete.
-- 4. apply_mock_review_mastery_delta(user, topic, mock_test, delta_db, reason):
--    the sibling of apply_mock_mastery_delta (332) keyed on mock_test_id.
--    Raises on a NULL mock_test_id, so every review audit row carries its
--    link. Same body otherwise: idempotent per (user, topic, mock_test), neutral 50
--    baseline, [0,100] clamp, mastery + audit in one transaction. EXECUTE is
--    service_role only, as for apply_mock_mastery_delta.
--
-- RLS policies on both tables are unchanged. Idempotent: add column / create
-- index if not exists; constraints dropped and re-added; create or replace.

-- ── 1. audit link ───────────────────────────────────────────────────────────
alter table public.user_topic_mastery_audit
  add column if not exists mock_test_id uuid null
    references public.mock_tests(id) on delete set null;

create unique index if not exists user_topic_mastery_audit_user_topic_mock_test_uidx
  on public.user_topic_mastery_audit(user_id, topic_id, mock_test_id);

-- ── 2. shadow link ──────────────────────────────────────────────────────────
alter table public.mock_mastery_shadow
  add column if not exists mock_test_id uuid null
    references public.mock_tests(id) on delete cascade;

create unique index if not exists mock_mastery_shadow_mock_test_topic_flag_unique
  on public.mock_mastery_shadow(mock_test_id, topic_id, flag_state);

-- ── 3. at most one source ───────────────────────────────────────────────────
-- Holds for every existing row (mock_test_id is new, so it is NULL everywhere),
-- so the constraint is added VALIDATED. Both-null is allowed on purpose: the
-- FKs are on delete set null, so deleting a mock_tests / mock_attempts row
-- nulls its link instead of failing. New rows always carry their link: the
-- review RPC below raises on a NULL mock_test_id, and MasteryWriter
-- (_require_link) never calls apply_mock_mastery_delta (332) or writes a
-- shadow row without its attempt_id / mock_test_id.
alter table public.user_topic_mastery_audit
  drop constraint if exists user_topic_mastery_audit_one_source_check;
alter table public.user_topic_mastery_audit
  add constraint user_topic_mastery_audit_one_source_check
  check (num_nonnulls(attempt_id, mock_test_id) <= 1);

alter table public.mock_mastery_shadow
  drop constraint if exists mock_mastery_shadow_one_source_check;
alter table public.mock_mastery_shadow
  add constraint mock_mastery_shadow_one_source_check
  check (num_nonnulls(attempt_id, mock_test_id) <= 1);

comment on column public.user_topic_mastery_audit.mock_test_id is
  'SPINE-2: the self-reported mock review (mock_tests row) this delta came from. At most one of attempt_id / mock_test_id is set (both NULL only after the source row was deleted).';
comment on column public.mock_mastery_shadow.mock_test_id is
  'SPINE-2: the self-reported mock review (mock_tests row) this shadow decision came from. At most one of attempt_id / mock_test_id is set (both NULL only after the source row was deleted).';

-- ── 4. review delta RPC ─────────────────────────────────────────────────────
create or replace function public.apply_mock_review_mastery_delta(
  p_user_id      uuid,
  p_topic_id     uuid,
  p_mock_test_id uuid,
  p_delta_db     numeric,
  p_reason       text
) returns jsonb
language plpgsql
as $$
declare
  v_mastery_id uuid;
  v_current    numeric;
  v_new        numeric;
begin
  if p_mock_test_id is null then
    raise exception 'apply_mock_review_mastery_delta: p_mock_test_id is required'
      using errcode = '22004';  -- null_value_not_allowed
  end if;

  -- Idempotency (first review wins): a prior audit row for this
  -- (user, topic, mock_test) means the delta was already applied.
  perform 1
    from public.user_topic_mastery_audit
   where user_id = p_user_id and topic_id = p_topic_id and mock_test_id = p_mock_test_id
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
    (id, user_id, topic_id, mock_test_id, before_mastery_db, after_mastery_db, delta_applied_db, reason)
  values
    (gen_random_uuid(), p_user_id, p_topic_id, p_mock_test_id, v_current, v_new, p_delta_db, coalesce(p_reason, 'mock_review'));

  return jsonb_build_object('applied', true, 'before', v_current, 'after', v_new, 'delta', p_delta_db);
end;
$$;

revoke execute on function public.apply_mock_review_mastery_delta(uuid, uuid, uuid, numeric, text) from public;
revoke execute on function public.apply_mock_review_mastery_delta(uuid, uuid, uuid, numeric, text) from anon;
revoke execute on function public.apply_mock_review_mastery_delta(uuid, uuid, uuid, numeric, text) from authenticated;
grant  execute on function public.apply_mock_review_mastery_delta(uuid, uuid, uuid, numeric, text) to service_role;

-- Reload PostgREST schema cache so the new columns and function are visible.
select pg_notify('pgrst', 'reload schema');
