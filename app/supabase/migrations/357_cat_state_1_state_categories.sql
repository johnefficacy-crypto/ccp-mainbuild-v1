-- 357_cat_state_1_state_categories.sql
-- CAT-STATE-1: state-scoped reservation categories (locked 2026-12-20).
--
-- State PSCs publish cut-offs for state-only backward-class groups (Bihar
-- EBC, Tamil Nadu BCM and MBC/DC, Haryana BC-A/BC-B, ...), several in one
-- table. One cutoff_by_category key holds one number, so they cannot all be
-- folded into `obc`. This migration adds them as their own codes.
--
--   CS-a  Exactly 13 codes, category_axis 'vertical', is_active true,
--         metadata {"state": <organizations.state, full name>,
--                   "central_equivalent": "obc", "added_by": "CAT-STATE-1"}.
--         sort_order 51-59 and 61-64 (60 is pwbd_1).
--   CS-b  Additive only: insert ... on conflict (code) do nothing. The 11
--         existing codes are not updated, deactivated or reordered; no
--         reservation_category_aliases are added.
--   CS-c  Database backstop for the state scope: a code whose
--         metadata->>'state' is set is valid only on a metric whose exam's
--         conducting organization has exactly that state. The app layer
--         (admin_exam_intel_cms._validate_competition_payload) raises the
--         same message as a 422. _ecm_validate_jsonb (216) is not changed.
--   CS-d  An exam whose organization has no state (SSC, UPSC, ...) cannot
--         use a scoped code; national codes stay valid on every exam.
--
-- Idempotent: re-running inserts nothing and re-creates the same function
-- and trigger.

-- ═════════════════════════════════════════════════════════════════════════
-- A. The 13 state-scoped codes (CS-a, CS-b)
-- ═════════════════════════════════════════════════════════════════════════

insert into public.reservation_categories (code, label, category_axis, sort_order, is_active, metadata)
values
  ('br_ebc',    'EBC (Bihar)',              'vertical', 51, true, '{"state": "Bihar",       "central_equivalent": "obc", "added_by": "CAT-STATE-1"}'::jsonb),
  ('rj_mbc',    'MBC (Rajasthan)',          'vertical', 52, true, '{"state": "Rajasthan",   "central_equivalent": "obc", "added_by": "CAT-STATE-1"}'::jsonb),
  ('tn_bcm',    'BC Muslim (Tamil Nadu)',   'vertical', 53, true, '{"state": "Tamil Nadu",  "central_equivalent": "obc", "added_by": "CAT-STATE-1"}'::jsonb),
  ('tn_mbc_dc', 'MBC/DC (Tamil Nadu)',      'vertical', 54, true, '{"state": "Tamil Nadu",  "central_equivalent": "obc", "added_by": "CAT-STATE-1"}'::jsonb),
  ('hr_bca',    'BC-A (Haryana)',           'vertical', 55, true, '{"state": "Haryana",     "central_equivalent": "obc", "added_by": "CAT-STATE-1"}'::jsonb),
  ('hr_bcb',    'BC-B (Haryana)',           'vertical', 56, true, '{"state": "Haryana",     "central_equivalent": "obc", "added_by": "CAT-STATE-1"}'::jsonb),
  ('wb_obc_a',  'OBC-A (West Bengal)',      'vertical', 57, true, '{"state": "West Bengal", "central_equivalent": "obc", "added_by": "CAT-STATE-1"}'::jsonb),
  ('wb_obc_b',  'OBC-B (West Bengal)',      'vertical', 58, true, '{"state": "West Bengal", "central_equivalent": "obc", "added_by": "CAT-STATE-1"}'::jsonb),
  ('ka_c1',     'Category-1 (Karnataka)',   'vertical', 59, true, '{"state": "Karnataka",   "central_equivalent": "obc", "added_by": "CAT-STATE-1"}'::jsonb),
  ('ka_2a',     'Category 2A (Karnataka)',  'vertical', 61, true, '{"state": "Karnataka",   "central_equivalent": "obc", "added_by": "CAT-STATE-1"}'::jsonb),
  ('ka_2b',     'Category 2B (Karnataka)',  'vertical', 62, true, '{"state": "Karnataka",   "central_equivalent": "obc", "added_by": "CAT-STATE-1"}'::jsonb),
  ('ka_3a',     'Category 3A (Karnataka)',  'vertical', 63, true, '{"state": "Karnataka",   "central_equivalent": "obc", "added_by": "CAT-STATE-1"}'::jsonb),
  ('ka_3b',     'Category 3B (Karnataka)',  'vertical', 64, true, '{"state": "Karnataka",   "central_equivalent": "obc", "added_by": "CAT-STATE-1"}'::jsonb)
on conflict (code) do nothing;

-- ═════════════════════════════════════════════════════════════════════════
-- B. State-scope backstop on exam_competition_metrics (CS-c, CS-d)
-- Same settings as _ecm_validate_jsonb (216): plpgsql, security invoker,
-- no pinned search_path.
-- ═════════════════════════════════════════════════════════════════════════

create or replace function public._ecm_check_state_category_scope() returns trigger
language plpgsql as $fn$
declare
  v_code text;
  v_state text;
  v_org_state text;
  v_org_loaded boolean := false;
begin
  for v_code, v_state in
    select k.code, rc.metadata ->> 'state'
    from (
      select jsonb_object_keys(new.cutoff_by_category) as code
      where jsonb_typeof(new.cutoff_by_category) = 'object'
      union
      select jsonb_object_keys(new.vacancy_by_category)
      where jsonb_typeof(new.vacancy_by_category) = 'object'
    ) k
    join public.reservation_categories rc on rc.code = k.code
    where rc.metadata ->> 'state' is not null
    order by k.code
  loop
    if not v_org_loaded then
      select o.state into v_org_state
      from public.exams e
      left join public.organizations o on o.id = e.conducting_organization_id
      where e.id = new.exam_id;
      v_org_loaded := true;
    end if;
    if v_org_state is distinct from v_state then
      raise exception 'category % is scoped to %; exam % is conducted by an organization in %',
        v_code, v_state, new.exam_id, coalesce(v_org_state, 'no state')
        using errcode = 'P0422';
    end if;
  end loop;
  return new;
end;
$fn$;

drop trigger if exists trg_ecm_check_state_category_scope on public.exam_competition_metrics;
create trigger trg_ecm_check_state_category_scope
  before insert or update of cutoff_by_category, vacancy_by_category, exam_id
  on public.exam_competition_metrics
  for each row execute function public._ecm_check_state_category_scope();

notify pgrst, 'reload schema';
