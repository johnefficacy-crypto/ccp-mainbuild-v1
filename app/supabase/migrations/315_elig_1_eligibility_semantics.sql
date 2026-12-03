-- 315_elig_1_eligibility_semantics.sql
--
-- ELIG-1 — eligibility engine rebuild: real notification semantics.
-- Ground truth: docs/architecture/eligibility-notification-semantics.md (D1–D11).
--
-- Additive schema only. The single data change is L1.a's backfill
-- (result_status='awaited' where is_completed=false). Nothing is seeded and
-- nothing is verified: production holds 0 verified eligibility rules after 314.
--
--   A  aspirant_education: marks / CGPA / university / formula / result status
--   B  aspirant_experience: typed experience (type, role level, basis, org kind)
--   C  cgpa_conversion_formulas (document-gated, service-role only)
--   D  exam_cycle_stream_eligibility: cycle-wide rows (stream_id NULL), new
--      rule_types, provenance, created_by, explainer / clause_ref / worked_example
--   E  exam_eligibility_rules: explainer / clause_ref / worked_example
--   F  value_json validators, one immutable function per new rule_type
--   G  document gate for cycle rules: material-edit trigger, review RPC, cascade
--   H  baseline age_min / age_max can no longer be verified (age is cycle-only)
--
-- age_relaxation uniqueness: the shape is one relaxation per row with scope
-- 'all', so several relaxations (category, PwBD by category, ESM, experience,
-- M.Phil/PhD) per (cycle, stream) cannot share the (cycle, stream, scope,
-- rule_type) key. That key is therefore applied to every other rule_type, and
-- age_relaxation rows are unique on (cycle, stream, kind, category,
-- qualification, label) instead. Reported in the ELIG-1 PR body.
--
-- Migration 313 belongs to PR #1237 and 316 is reserved by SEC-FIX-1b; neither
-- is touched here. DO NOT edit landed migrations.

BEGIN;

-- ── A. aspirant_education ────────────────────────────────────────────────────
alter table public.aspirant_education add column if not exists grading_system text;
alter table public.aspirant_education add column if not exists marks_obtained numeric;
alter table public.aspirant_education add column if not exists marks_max numeric;
alter table public.aspirant_education add column if not exists university_name text;
alter table public.aspirant_education add column if not exists result_status text not null default 'declared';
alter table public.aspirant_education add column if not exists result_expected_date date;
alter table public.aspirant_education add column if not exists result_declared_date date;

alter table public.aspirant_education drop constraint if exists aspirant_education_grading_system_check;
alter table public.aspirant_education add constraint aspirant_education_grading_system_check
  check (grading_system is null or grading_system in ('marks','cgpa','percentage'));
alter table public.aspirant_education drop constraint if exists aspirant_education_marks_check;
alter table public.aspirant_education add constraint aspirant_education_marks_check
  check (
    (marks_obtained is null or marks_obtained >= 0)
    and (marks_max is null or marks_max > 0)
    and (marks_obtained is null or marks_max is null or marks_obtained <= marks_max)
  );
alter table public.aspirant_education drop constraint if exists aspirant_education_result_status_check;
alter table public.aspirant_education add constraint aspirant_education_result_status_check
  check (result_status in ('declared','awaited'));

-- The only data change in this migration.
update public.aspirant_education
   set result_status = 'awaited'
 where is_completed = false
   and result_status is distinct from 'awaited';

-- ── B. aspirant_experience ───────────────────────────────────────────────────
alter table public.aspirant_experience add column if not exists experience_type text;
alter table public.aspirant_experience add column if not exists role_level text;
alter table public.aspirant_experience add column if not exists employment_basis text;
alter table public.aspirant_experience add column if not exists organisation_kind text;

alter table public.aspirant_experience drop constraint if exists aspirant_experience_experience_type_check;
alter table public.aspirant_experience add constraint aspirant_experience_experience_type_check
  check (experience_type is null or experience_type in (
    'lending_credit','risk_management','treasury','audit_compliance','vc_pe_debt',
    'retail_lending_only','legal_law_officer','advocate_practice','recovery',
    'contract_management','translation_rajbhasha','it_systems','ai_ml','web_app_dev',
    'rdbms_sql','it_security','it_infra_network','research_teaching','other'));
alter table public.aspirant_experience drop constraint if exists aspirant_experience_role_level_check;
alter table public.aspirant_experience add constraint aspirant_experience_role_level_check
  check (role_level is null or role_level in ('officer','clerical','other'));
alter table public.aspirant_experience drop constraint if exists aspirant_experience_employment_basis_check;
alter table public.aspirant_experience add constraint aspirant_experience_employment_basis_check
  check (employment_basis is null
         or employment_basis in ('permanent','direct_contract','third_party','self_employed'));
alter table public.aspirant_experience drop constraint if exists aspirant_experience_organisation_kind_check;
alter table public.aspirant_experience add constraint aspirant_experience_organisation_kind_check
  check (organisation_kind is null or organisation_kind in (
    'scb','aifi','rbi','sebi','psu_insurer','nbfc','fintech','mfi','cpse','government',
    'court_tribunal','private','startup_dpiit','other'));

-- ── C. cgpa_conversion_formulas ──────────────────────────────────────────────
-- pct = cgpa × multiplier + offset, on the record's own scale (scale_max).
create table if not exists public.cgpa_conversion_formulas (
  id uuid primary key default gen_random_uuid(),
  university_name text not null,
  applies_to text,
  scale_max numeric not null check (scale_max > 0),
  multiplier numeric not null,
  "offset" numeric not null default 0,
  source_document_id uuid references public.document_assets(id) on delete restrict,
  source_url text,
  source_page_start integer,
  source_page_end integer,
  reviewer_status text not null default 'draft'
    check (reviewer_status in ('draft','verified','archived')),
  created_by uuid references auth.users(id) on delete set null,
  verified_by uuid references auth.users(id) on delete set null,
  verified_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint cgpa_conversion_formulas_source_page_positive_check
    check ((source_page_start is null or source_page_start > 0)
           and (source_page_end is null or source_page_end > 0)),
  constraint cgpa_conversion_formulas_source_page_pair_check
    check ((source_page_start is null) = (source_page_end is null)),
  constraint cgpa_conversion_formulas_source_page_order_check
    check (source_page_start is null or source_page_end >= source_page_start)
);

create index if not exists idx_cgpa_formulas_university
  on public.cgpa_conversion_formulas(lower(university_name));
create index if not exists idx_cgpa_formulas_status
  on public.cgpa_conversion_formulas(reviewer_status);

alter table public.cgpa_conversion_formulas enable row level security;
revoke all on table public.cgpa_conversion_formulas from anon, authenticated;

drop trigger if exists cgpa_conversion_formulas_updated_at on public.cgpa_conversion_formulas;
create trigger cgpa_conversion_formulas_updated_at
  before update on public.cgpa_conversion_formulas
  for each row execute function public.tg_set_updated_at();

create or replace function public._cgpa_formulas_block_verified_material_edit()
returns trigger language plpgsql as $fn$
begin
  if old.reviewer_status = 'verified' and new.reviewer_status = 'verified' and (
       old.university_name    is distinct from new.university_name
    or old.applies_to         is distinct from new.applies_to
    or old.scale_max          is distinct from new.scale_max
    or old.multiplier         is distinct from new.multiplier
    or old."offset"           is distinct from new."offset"
    or old.source_document_id is distinct from new.source_document_id
    or old.source_page_start  is distinct from new.source_page_start
    or old.source_page_end    is distinct from new.source_page_end
  ) then
    raise exception 'cgpa_conversion_formulas: cannot mutate material fields of a verified formula without demoting it first'
      using errcode = 'P0422';
  end if;
  return new;
end;
$fn$;

drop trigger if exists trg_cgpa_formulas_block_verified_material_edit on public.cgpa_conversion_formulas;
create trigger trg_cgpa_formulas_block_verified_material_edit
  before update on public.cgpa_conversion_formulas
  for each row execute function public._cgpa_formulas_block_verified_material_edit();

alter table public.aspirant_education add column if not exists cgpa_formula_id uuid
  references public.cgpa_conversion_formulas(id) on delete set null;

-- ── D. exam_cycle_stream_eligibility ─────────────────────────────────────────
alter table public.exam_cycle_stream_eligibility alter column stream_id drop not null;

-- Replace the 248 unique constraint (exam_cycle_id, stream_id, scope, rule_type).
do $$
declare cname text;
begin
  select conname into cname from pg_constraint
   where conrelid = 'public.exam_cycle_stream_eligibility'::regclass and contype = 'u'
     and pg_get_constraintdef(oid) ilike '%(exam_cycle_id, stream_id, scope, rule_type)%';
  if cname is not null then
    execute format('alter table public.exam_cycle_stream_eligibility drop constraint %I', cname);
  end if;
end $$;

create unique index if not exists ecse_cycle_stream_scope_type_uidx
  on public.exam_cycle_stream_eligibility(exam_cycle_id, stream_id, scope, rule_type)
  nulls not distinct
  where rule_type <> 'age_relaxation';

create unique index if not exists ecse_age_relaxation_uidx
  on public.exam_cycle_stream_eligibility(
    exam_cycle_id, stream_id,
    (value_json->>'kind'), (value_json->>'category'),
    (value_json->>'qualification'), (value_json->>'label'))
  nulls not distinct
  where rule_type = 'age_relaxation';

-- The composite FK (exam_cycle_id, stream_id) is MATCH SIMPLE, so it is not
-- checked when stream_id is NULL. A cycle-wide row must still name a real cycle.
create or replace function public._ecse_require_cycle() returns trigger
language plpgsql as $fn$
begin
  if new.stream_id is null and not exists (
       select 1 from public.exam_cycles c where c.id = new.exam_cycle_id) then
    raise exception 'exam_cycle_stream_eligibility: exam_cycle % does not exist', new.exam_cycle_id
      using errcode = 'P0422';
  end if;
  return null;
end;
$fn$;

drop trigger if exists trg_ecse_require_cycle on public.exam_cycle_stream_eligibility;
create constraint trigger trg_ecse_require_cycle
  after insert or update on public.exam_cycle_stream_eligibility
  for each row execute function public._ecse_require_cycle();

-- rule_type vocabulary.
do $$
declare cname text;
begin
  for cname in
    select conname from pg_constraint
     where conrelid = 'public.exam_cycle_stream_eligibility'::regclass and contype = 'c'
       and pg_get_constraintdef(oid) ilike '%rule_type = ANY%'
       and pg_get_constraintdef(oid) ilike '%age_min%'
  loop
    execute format('alter table public.exam_cycle_stream_eligibility drop constraint %I', cname);
  end loop;
end $$;

alter table public.exam_cycle_stream_eligibility
  add constraint exam_cycle_stream_eligibility_rule_type_check
  check (rule_type in (
    'age_min','age_max','education_min_level','nationality','gender','attempts_max',
    'discipline','min_percentage','certification','qualification_combination',
    'stream_availability','experience_min_years',
    'dob_window','age_relaxation','reserved_posts','marks_policy','qualification_as_on',
    'result_awaited_policy','experience_requirement','application_limit'));

alter table public.exam_cycle_stream_eligibility
  add column if not exists source_document_id uuid
    references public.document_assets(id) on delete restrict;
alter table public.exam_cycle_stream_eligibility add column if not exists source_page_start integer;
alter table public.exam_cycle_stream_eligibility add column if not exists source_page_end integer;
alter table public.exam_cycle_stream_eligibility
  add column if not exists created_by uuid references auth.users(id) on delete set null;
alter table public.exam_cycle_stream_eligibility add column if not exists explainer text;
alter table public.exam_cycle_stream_eligibility add column if not exists clause_ref text;
alter table public.exam_cycle_stream_eligibility add column if not exists worked_example text;

alter table public.exam_cycle_stream_eligibility
  drop constraint if exists ecse_source_page_positive_check;
alter table public.exam_cycle_stream_eligibility
  add constraint ecse_source_page_positive_check
  check ((source_page_start is null or source_page_start > 0)
         and (source_page_end is null or source_page_end > 0));
alter table public.exam_cycle_stream_eligibility
  drop constraint if exists ecse_source_page_pair_check;
alter table public.exam_cycle_stream_eligibility
  add constraint ecse_source_page_pair_check
  check ((source_page_start is null) = (source_page_end is null));
alter table public.exam_cycle_stream_eligibility
  drop constraint if exists ecse_source_page_order_check;
alter table public.exam_cycle_stream_eligibility
  add constraint ecse_source_page_order_check
  check (source_page_start is null or source_page_end >= source_page_start);

create index if not exists idx_ecse_source_document_id
  on public.exam_cycle_stream_eligibility(source_document_id)
  where source_document_id is not null;
create index if not exists idx_ecse_cycle_wide
  on public.exam_cycle_stream_eligibility(exam_cycle_id)
  where stream_id is null;

-- ── E. exam_eligibility_rules: display fields ────────────────────────────────
alter table public.exam_eligibility_rules add column if not exists explainer text;
alter table public.exam_eligibility_rules add column if not exists clause_ref text;
alter table public.exam_eligibility_rules add column if not exists worked_example text;

-- ── F. value_json validators ─────────────────────────────────────────────────
-- Helpers. Every validator is IMMUTABLE, never raises, and returns false for
-- NULL or a wrong JSON type, so a CHECK built on it fails closed.

create or replace function public._elig_is_iso_date(j jsonb)
returns boolean language plpgsql immutable as $fn$
declare t text;
begin
  if j is null or jsonb_typeof(j) <> 'string' then return false; end if;
  t := j #>> '{}';
  if t !~ '^\d{4}-\d{2}-\d{2}$' then return false; end if;
  perform make_date(substr(t,1,4)::int, substr(t,6,2)::int, substr(t,9,2)::int);
  return true;
exception when others then
  return false;
end;
$fn$;

create or replace function public._elig_iso_date(j jsonb)
returns date language plpgsql immutable as $fn$
declare t text;
begin
  if not public._elig_is_iso_date(j) then return null; end if;
  t := j #>> '{}';
  return make_date(substr(t,1,4)::int, substr(t,6,2)::int, substr(t,9,2)::int);
end;
$fn$;

create or replace function public._elig_is_int(j jsonb, p_min numeric)
returns boolean language plpgsql immutable as $fn$
begin
  return j is not null and jsonb_typeof(j) = 'number'
     and (j::text)::numeric = trunc((j::text)::numeric)
     and (j::text)::numeric >= p_min;
exception when others then
  return false;
end;
$fn$;

create or replace function public._elig_is_null(j jsonb)
returns boolean language sql immutable as $fn$
  select j is null or jsonb_typeof(j) = 'null';
$fn$;

create or replace function public._elig_is_bool(j jsonb)
returns boolean language sql immutable as $fn$
  select j is not null and jsonb_typeof(j) = 'boolean';
$fn$;

create or replace function public._elig_is_text(j jsonb)
returns boolean language sql immutable as $fn$
  select j is not null and jsonb_typeof(j) = 'string' and length(btrim(j #>> '{}')) > 0;
$fn$;

-- True when j is an array of strings, each in p_allowed (NULL p_allowed = any
-- non-empty string). p_nonempty requires at least one element.
create or replace function public._elig_is_text_array(j jsonb, p_allowed text[], p_nonempty boolean)
returns boolean language plpgsql immutable as $fn$
declare el jsonb;
begin
  if j is null or jsonb_typeof(j) <> 'array' then return false; end if;
  if p_nonempty and jsonb_array_length(j) = 0 then return false; end if;
  for el in select value from jsonb_array_elements(j) loop
    if not public._elig_is_text(el) then return false; end if;
    if p_allowed is not null and not ((el #>> '{}') = any(p_allowed)) then return false; end if;
  end loop;
  return true;
end;
$fn$;

create or replace function public._elig_only_keys(j jsonb, p_keys text[])
returns boolean language sql immutable as $fn$
  select not exists (select 1 from jsonb_object_keys(j) k where not (k = any(p_keys)));
$fn$;

create or replace function public._elig_experience_types()
returns text[] language sql immutable as $fn$
  select array['lending_credit','risk_management','treasury','audit_compliance','vc_pe_debt',
               'retail_lending_only','legal_law_officer','advocate_practice','recovery',
               'contract_management','translation_rajbhasha','it_systems','ai_ml','web_app_dev',
               'rdbms_sql','it_security','it_infra_network','research_teaching','other'];
$fn$;

create or replace function public._elig_valid_waiver_list(j jsonb)
returns boolean language plpgsql immutable as $fn$
declare el jsonb;
begin
  if j is null or jsonb_typeof(j) <> 'array' then return false; end if;
  for el in select value from jsonb_array_elements(j) loop
    if jsonb_typeof(el) <> 'object'
       or not public._elig_only_keys(el, array['rule_type','value_text'])
       or (el->>'rule_type') is null
       or (el->>'rule_type') not in ('discipline','certification')
       or not public._elig_is_text(el->'value_text') then
      return false;
    end if;
  end loop;
  return true;
end;
$fn$;

-- dob_window: {born_on_or_after, born_on_or_before, age_as_on}; all three
-- required; after ≤ before < age_as_on. age_as_on is the notification's age
-- cut-off date ("age as on ..."): the date an age-relaxation ceiling is
-- measured on. It is separate from qualification_as_on, which can be a
-- different date (or absent) in the same notification.
create or replace function public.is_valid_dob_window(j jsonb)
returns boolean language plpgsql immutable as $fn$
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if not public._elig_only_keys(j, array['born_on_or_after','born_on_or_before','age_as_on']) then return false; end if;
  if not public._elig_is_iso_date(j->'born_on_or_after')
     or not public._elig_is_iso_date(j->'born_on_or_before')
     or not public._elig_is_iso_date(j->'age_as_on') then
    return false;
  end if;
  return public._elig_iso_date(j->'born_on_or_after') <= public._elig_iso_date(j->'born_on_or_before')
     and public._elig_iso_date(j->'born_on_or_before') < public._elig_iso_date(j->'age_as_on');
end;
$fn$;

-- age_relaxation: one relaxation. PwBD years are the TOTAL (category included).
create or replace function public.is_valid_age_relaxation(j jsonb)
returns boolean language plpgsql immutable as $fn$
declare v_kind text;
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if not public._elig_only_keys(j, array[
       'kind','years','category','requires_reserved_posts','cumulative_with_category',
       'max_years','ceiling_age','experience_types','qualification','label','method']) then
    return false;
  end if;
  v_kind := j->>'kind';
  if v_kind is null or v_kind not in ('category','pwbd','ex_serviceman','experience','qualification','other') then
    return false;
  end if;
  if not public._elig_is_int(j->'years', 1) then return false; end if;
  if not (public._elig_is_null(j->'category')
          or (jsonb_typeof(j->'category') = 'string'
              and (j->>'category') in ('sc','st','obc','ews','general'))) then
    return false;
  end if;
  if v_kind = 'category' and public._elig_is_null(j->'category') then return false; end if;
  if not public._elig_is_bool(j->'requires_reserved_posts')
     or not public._elig_is_bool(j->'cumulative_with_category') then
    return false;
  end if;
  if not (public._elig_is_null(j->'max_years') or public._elig_is_int(j->'max_years', 1)) then return false; end if;
  if not (public._elig_is_null(j->'ceiling_age') or public._elig_is_int(j->'ceiling_age', 1)) then return false; end if;
  if not (public._elig_is_null(j->'experience_types')
          or public._elig_is_text_array(j->'experience_types', public._elig_experience_types(), true)) then
    return false;
  end if;
  if v_kind = 'experience' and public._elig_is_null(j->'experience_types') then return false; end if;
  if not (public._elig_is_null(j->'qualification') or public._elig_is_text(j->'qualification')) then return false; end if;
  if v_kind = 'qualification' and public._elig_is_null(j->'qualification') then return false; end if;
  if not (public._elig_is_null(j->'label') or public._elig_is_text(j->'label')) then return false; end if;
  if (j->>'method') is null or (j->>'method') not in ('standard','service_deduction') then return false; end if;
  if (j->>'method') = 'service_deduction' and v_kind <> 'ex_serviceman' then return false; end if;
  return true;
end;
$fn$;

-- reserved_posts: {ur, ews, obc, sc, st, pwbd}, non-negative ints.
create or replace function public.is_valid_reserved_posts(j jsonb)
returns boolean language plpgsql immutable as $fn$
declare k text;
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if not public._elig_only_keys(j, array['ur','ews','obc','sc','st','pwbd']) then return false; end if;
  foreach k in array array['ur','ews','obc','sc','st','pwbd'] loop
    if not public._elig_is_int(j->k, 0) then return false; end if;
  end loop;
  return true;
end;
$fn$;

-- marks_policy.
create or replace function public.is_valid_marks_policy(j jsonb)
returns boolean language plpgsql immutable as $fn$
declare v_eq jsonb; el jsonb;
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if not public._elig_only_keys(j, array['basis','rounding','university_formula_first','cgpa_equivalence']) then
    return false;
  end if;
  if (j->>'basis') is null or (j->>'basis') not in ('aggregate_all_semesters','not_stated') then return false; end if;
  if (j->>'rounding') is null or (j->>'rounding') not in ('truncate','not_stated') then return false; end if;
  if not public._elig_is_bool(j->'university_formula_first') then return false; end if;
  v_eq := j->'cgpa_equivalence';
  if public._elig_is_null(v_eq) then return true; end if;
  if jsonb_typeof(v_eq) <> 'object' or not public._elig_only_keys(v_eq, array['scale','points']) then
    return false;
  end if;
  if jsonb_typeof(v_eq->'scale') <> 'number' or (v_eq->>'scale')::numeric <> 10 then return false; end if;
  if jsonb_typeof(v_eq->'points') <> 'array' or jsonb_array_length(v_eq->'points') = 0 then return false; end if;
  for el in select value from jsonb_array_elements(v_eq->'points') loop
    if jsonb_typeof(el) <> 'array' or jsonb_array_length(el) <> 2
       or jsonb_typeof(el->0) <> 'number' or jsonb_typeof(el->1) <> 'number'
       or (el->>0)::numeric <= 0 or (el->>0)::numeric > 10
       or (el->>1)::numeric <= 0 or (el->>1)::numeric > 100 then
      return false;
    end if;
  end loop;
  return true;
end;
$fn$;

-- qualification_as_on: {date}.
create or replace function public.is_valid_qualification_as_on(j jsonb)
returns boolean language plpgsql immutable as $fn$
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  return public._elig_only_keys(j, array['date']) and public._elig_is_iso_date(j->'date');
end;
$fn$;

-- result_awaited_policy.
create or replace function public.is_valid_result_awaited_policy(j jsonb)
returns boolean language plpgsql immutable as $fn$
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if not public._elig_only_keys(j, array['allowed','proof_by','proof_date','exceptions']) then return false; end if;
  if not public._elig_is_bool(j->'allowed') then return false; end if;
  if not (public._elig_is_null(j->'proof_by')
          or (jsonb_typeof(j->'proof_by') = 'string'
              and (j->>'proof_by') in ('before_phase_3','before_joining','with_mains_application','by_date'))) then
    return false;
  end if;
  if not (public._elig_is_null(j->'proof_date') or public._elig_is_iso_date(j->'proof_date')) then return false; end if;
  if (j->>'proof_by') = 'by_date' and public._elig_is_null(j->'proof_date') then return false; end if;
  if not (public._elig_is_null(j->'exceptions') or public._elig_valid_waiver_list(j->'exceptions')) then
    return false;
  end if;
  return true;
end;
$fn$;

-- experience_requirement (p_nested: an `alternatives` entry, which may carry
-- neither waived_by nor alternatives).
create or replace function public._elig_valid_experience_requirement(j jsonb, p_nested boolean)
returns boolean language plpgsql immutable as $fn$
declare el jsonb;
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if p_nested then
    if not public._elig_only_keys(j, array[
         'kind','min_years','experience_types','role_levels','organisation_kinds','employment_bases',
         'post_qualification','reckoned_on','excluded_types']) then
      return false;
    end if;
  elsif not public._elig_only_keys(j, array[
         'kind','min_years','experience_types','role_levels','organisation_kinds','employment_bases',
         'post_qualification','reckoned_on','excluded_types','waived_by','alternatives']) then
    return false;
  end if;
  if (j->>'kind') is null or (j->>'kind') not in ('knockout','desirable') then return false; end if;
  if jsonb_typeof(j->'min_years') is distinct from 'number' or (j->>'min_years')::numeric < 0 then return false; end if;
  if not public._elig_is_text_array(j->'experience_types', public._elig_experience_types(), true) then return false; end if;
  if not (public._elig_is_null(j->'role_levels')
          or public._elig_is_text_array(j->'role_levels', array['officer','clerical','other'], true)) then
    return false;
  end if;
  if not (public._elig_is_null(j->'organisation_kinds')
          or public._elig_is_text_array(j->'organisation_kinds', array[
               'scb','aifi','rbi','sebi','psu_insurer','nbfc','fintech','mfi','cpse','government',
               'court_tribunal','private','startup_dpiit','other'], true)) then
    return false;
  end if;
  if not (public._elig_is_null(j->'employment_bases')
          or public._elig_is_text_array(j->'employment_bases', array[
               'permanent','direct_contract','third_party','self_employed'], true)) then
    return false;
  end if;
  if not public._elig_is_bool(j->'post_qualification') then return false; end if;
  if not public._elig_is_iso_date(j->'reckoned_on') then return false; end if;
  if not (public._elig_is_null(j->'excluded_types')
          or public._elig_is_text_array(j->'excluded_types', public._elig_experience_types(), false)) then
    return false;
  end if;
  if p_nested then return true; end if;
  if not (public._elig_is_null(j->'waived_by') or public._elig_valid_waiver_list(j->'waived_by')) then
    return false;
  end if;
  if not public._elig_is_null(j->'alternatives') then
    if jsonb_typeof(j->'alternatives') <> 'array' then return false; end if;
    for el in select value from jsonb_array_elements(j->'alternatives') loop
      if not public._elig_valid_experience_requirement(el, true) then return false; end if;
    end loop;
  end if;
  return true;
end;
$fn$;

create or replace function public.is_valid_experience_requirement(j jsonb)
returns boolean language sql immutable as $fn$
  select public._elig_valid_experience_requirement(j, false);
$fn$;

-- application_limit: display only, never evaluated.
create or replace function public.is_valid_application_limit(j jsonb)
returns boolean language plpgsql immutable as $fn$
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if not public._elig_only_keys(j, array['max_streams','max_posts']) then return false; end if;
  return (public._elig_is_null(j->'max_streams') or public._elig_is_int(j->'max_streams', 1))
     and (public._elig_is_null(j->'max_posts') or public._elig_is_int(j->'max_posts', 1));
end;
$fn$;

alter table public.exam_cycle_stream_eligibility drop constraint if exists ecse_dob_window_json_check;
alter table public.exam_cycle_stream_eligibility add constraint ecse_dob_window_json_check
  check (rule_type <> 'dob_window' or (scope = 'all' and public.is_valid_dob_window(value_json)));
alter table public.exam_cycle_stream_eligibility drop constraint if exists ecse_age_relaxation_json_check;
alter table public.exam_cycle_stream_eligibility add constraint ecse_age_relaxation_json_check
  check (rule_type <> 'age_relaxation' or (scope = 'all' and public.is_valid_age_relaxation(value_json)));
alter table public.exam_cycle_stream_eligibility drop constraint if exists ecse_reserved_posts_json_check;
alter table public.exam_cycle_stream_eligibility add constraint ecse_reserved_posts_json_check
  check (rule_type <> 'reserved_posts' or public.is_valid_reserved_posts(value_json));
alter table public.exam_cycle_stream_eligibility drop constraint if exists ecse_marks_policy_json_check;
alter table public.exam_cycle_stream_eligibility add constraint ecse_marks_policy_json_check
  check (rule_type <> 'marks_policy' or public.is_valid_marks_policy(value_json));
alter table public.exam_cycle_stream_eligibility drop constraint if exists ecse_qualification_as_on_json_check;
alter table public.exam_cycle_stream_eligibility add constraint ecse_qualification_as_on_json_check
  check (rule_type <> 'qualification_as_on' or public.is_valid_qualification_as_on(value_json));
alter table public.exam_cycle_stream_eligibility drop constraint if exists ecse_result_awaited_policy_json_check;
alter table public.exam_cycle_stream_eligibility add constraint ecse_result_awaited_policy_json_check
  check (rule_type <> 'result_awaited_policy' or public.is_valid_result_awaited_policy(value_json));
alter table public.exam_cycle_stream_eligibility drop constraint if exists ecse_experience_requirement_json_check;
alter table public.exam_cycle_stream_eligibility add constraint ecse_experience_requirement_json_check
  check (rule_type <> 'experience_requirement' or public.is_valid_experience_requirement(value_json));
alter table public.exam_cycle_stream_eligibility drop constraint if exists ecse_application_limit_json_check;
alter table public.exam_cycle_stream_eligibility add constraint ecse_application_limit_json_check
  check (rule_type <> 'application_limit' or public.is_valid_application_limit(value_json));

-- ── G. Document gate for cycle rules ─────────────────────────────────────────

-- G.1 A verified cycle rule's material fields cannot change while it stays
--     verified (257 §B's list, plus the cycle key, cut-off fields and the
--     display fields shown to aspirants).
create or replace function public._ecse_block_verified_material_edit()
returns trigger language plpgsql as $fn$
begin
  if old.reviewer_status = 'verified'
     and new.reviewer_status = 'verified'
     and (
          old.exam_cycle_id      is distinct from new.exam_cycle_id
       or old.scope              is distinct from new.scope
       or old.rule_type          is distinct from new.rule_type
       or old.stream_id          is distinct from new.stream_id
       or old.value_num          is distinct from new.value_num
       or old.value_text         is distinct from new.value_text
       or old.value_json         is distinct from new.value_json
       or old.is_knockout        is distinct from new.is_knockout
       or old.cutoff_date_basis  is distinct from new.cutoff_date_basis
       or old.cutoff_date        is distinct from new.cutoff_date
       or old.source_document_id is distinct from new.source_document_id
       or old.source_page_start  is distinct from new.source_page_start
       or old.source_page_end    is distinct from new.source_page_end
       or old.explainer          is distinct from new.explainer
       or old.clause_ref         is distinct from new.clause_ref
       or old.worked_example     is distinct from new.worked_example
     ) then
    raise exception
      'exam_cycle_stream_eligibility: cannot mutate material fields of a verified rule '
      'without demoting it first (set reviewer_status away from verified)'
      using errcode = 'P0422';
  end if;
  return new;
end;
$fn$;

drop trigger if exists trg_ecse_block_verified_material_edit on public.exam_cycle_stream_eligibility;
create trigger trg_ecse_block_verified_material_edit
  before update on public.exam_cycle_stream_eligibility
  for each row execute function public._ecse_block_verified_material_edit();

-- G.1b The baseline display fields are shown to aspirants with the verified
--      rule, so they join 257 §B's watched list.
create or replace function public._exam_eligibility_rules_block_verified_material_edit()
returns trigger
language plpgsql as $fn$
begin
  if old.reviewer_status = 'verified'
     and new.reviewer_status = 'verified'
     and (
          old.scope              is distinct from new.scope
       or old.rule_type          is distinct from new.rule_type
       or old.stream_id          is distinct from new.stream_id
       or old.value_num          is distinct from new.value_num
       or old.value_text         is distinct from new.value_text
       or old.value_json         is distinct from new.value_json
       or old.is_knockout        is distinct from new.is_knockout
       or old.source_document_id is distinct from new.source_document_id
       or old.source_page_start  is distinct from new.source_page_start
       or old.source_page_end    is distinct from new.source_page_end
       or old.explainer          is distinct from new.explainer
       or old.clause_ref         is distinct from new.clause_ref
       or old.worked_example     is distinct from new.worked_example
     ) then
    raise exception
      'exam_eligibility_rules: cannot mutate material fields of a verified rule '
      'without demoting it first (set reviewer_status away from verified)'
      using errcode = 'P0422';
  end if;
  return new;
end;
$fn$;

-- G.2 review_exam_cycle_eligibility_rule() — 257 §D for cycle rules.
--
-- Transitions: draft → verified | archived; verified → draft | archived;
-- archived → draft.
--
-- draft → verified requires everything 257 §D requires (with the rule's exam
-- taken from its cycle), plus:
--   • the parent exam_cycles row is reviewer_status='verified';
--   • the document's metadata.exam_id equals the cycle's exam (and, when the
--     document names a cycle, that cycle is this rule's cycle).
create or replace function public.review_exam_cycle_eligibility_rule(
    p_rule_id         text,
    p_expected_status text,
    p_target_status   text,
    p_reason          text,
    p_actor_id        text,
    p_actor_email     text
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
        IF v_rule.created_by::text = p_actor_id THEN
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
            'reviewed_at', now()::text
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

REVOKE EXECUTE ON FUNCTION public.review_exam_cycle_eligibility_rule(text, text, text, text, text, text) FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION public.review_exam_cycle_eligibility_rule(text, text, text, text, text, text) FROM anon;
REVOKE EXECUTE ON FUNCTION public.review_exam_cycle_eligibility_rule(text, text, text, text, text, text) FROM authenticated;
GRANT  EXECUTE ON FUNCTION public.review_exam_cycle_eligibility_rule(text, text, text, text, text, text) TO service_role;

-- G.3 review_cgpa_conversion_formula() — the same document gate for formulas.
--     The document must be processed, authoritative and page-extracted; a
--     university document has no exam, so no exam / syllabus match applies.
create or replace function public.review_cgpa_conversion_formula(
    p_formula_id      text,
    p_expected_status text,
    p_target_status   text,
    p_reason          text,
    p_actor_id        text,
    p_actor_email     text
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_row            cgpa_conversion_formulas%ROWTYPE;
    v_asset          document_assets%ROWTYPE;
    v_audit_id       uuid;
    v_updated        cgpa_conversion_formulas%ROWTYPE;
    v_reason_trimmed text;
    v_blocking       text[];
    v_extracted_ct   integer;
BEGIN
    IF p_reason IS NULL THEN
        RAISE EXCEPTION 'invalid_reason: reason must not be null' USING ERRCODE = 'P0422';
    END IF;
    v_reason_trimmed := trim(p_reason);
    IF length(v_reason_trimmed) < 8 OR length(v_reason_trimmed) > 500 THEN
        RAISE EXCEPTION 'invalid_reason: reason must be 8-500 characters (got %)',
            length(v_reason_trimmed) USING ERRCODE = 'P0422';
    END IF;
    IF p_target_status NOT IN ('draft', 'verified', 'archived') THEN
        RAISE EXCEPTION 'invalid_target_status: % is not a recognised reviewer_status',
            p_target_status USING ERRCODE = 'P0422';
    END IF;

    SELECT * INTO v_row FROM public.cgpa_conversion_formulas WHERE id = p_formula_id::uuid FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'not_found: formula % does not exist', p_formula_id USING ERRCODE = 'P0404';
    END IF;
    IF v_row.reviewer_status IS DISTINCT FROM p_expected_status THEN
        RAISE EXCEPTION 'concurrent_modification: expected reviewer_status=% but found %. Re-fetch and retry.',
            p_expected_status, v_row.reviewer_status USING ERRCODE = 'P0409';
    END IF;
    IF NOT (
           (v_row.reviewer_status = 'draft'    AND p_target_status IN ('verified', 'archived'))
        OR (v_row.reviewer_status = 'verified' AND p_target_status IN ('draft', 'archived'))
        OR (v_row.reviewer_status = 'archived' AND p_target_status = 'draft')
    ) THEN
        RAISE EXCEPTION 'transition_not_allowed: % -> % is not a permitted transition',
            v_row.reviewer_status, p_target_status USING ERRCODE = 'P0422';
    END IF;

    IF v_row.reviewer_status = 'draft' AND p_target_status = 'verified' THEN
        IF v_row.created_by IS NULL THEN
            RAISE EXCEPTION 'creator_missing: formula has no created_by; cannot establish reviewer separation'
                USING ERRCODE = 'P0422';
        END IF;
        IF v_row.created_by::text = p_actor_id THEN
            RAISE EXCEPTION 'reviewer_is_creator: the formula author cannot verify their own formula'
                USING ERRCODE = 'P0422';
        END IF;

        v_blocking := ARRAY[]::text[];
        IF v_row.source_document_id IS NULL THEN
            v_blocking := v_blocking || ARRAY['source_document_id_missing'];
        END IF;
        IF v_row.source_page_start IS NULL OR v_row.source_page_end IS NULL THEN
            v_blocking := v_blocking || ARRAY['source_page_locator_missing'];
        END IF;
        IF v_row.source_document_id IS NOT NULL THEN
            SELECT * INTO v_asset FROM public.document_assets WHERE id = v_row.source_document_id FOR UPDATE;
            IF NOT FOUND THEN
                v_blocking := v_blocking || ARRAY['source_document_id_not_found'];
            ELSE
                IF v_asset.status != 'processed' THEN
                    v_blocking := v_blocking || ARRAY['source_document_id_not_processed'];
                END IF;
                IF v_asset.source_kind::text NOT IN ('official_archive', 'official_scan') THEN
                    v_blocking := v_blocking || ARRAY['source_document_id_untrusted_source_kind'];
                END IF;
                IF v_row.source_page_start IS NOT NULL AND v_row.source_page_end IS NOT NULL THEN
                    SELECT count(DISTINCT page_number) INTO v_extracted_ct
                    FROM public.document_pages
                    WHERE document_id = v_asset.id
                      AND extraction_status = 'extracted'
                      AND page_number BETWEEN v_row.source_page_start AND v_row.source_page_end;
                    IF coalesce(v_extracted_ct, 0) < v_row.source_page_end - v_row.source_page_start + 1 THEN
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

    INSERT INTO public.admin_audit_logs (
        actor_id, actor_email, action, entity_type, entity_id, new_value, notes
    )
    VALUES (
        p_actor_id::uuid, p_actor_email,
        'cgpa_formula.review', 'cgpa_conversion_formula', p_formula_id,
        jsonb_build_object(
            'from_status', p_expected_status, 'to_status', p_target_status,
            'reason', v_reason_trimmed, 'reviewed_by', p_actor_email, 'reviewed_at', now()::text
        ),
        'admin_exam_eligibility'
    )
    RETURNING id INTO v_audit_id;

    IF p_target_status = 'verified' THEN
        UPDATE public.cgpa_conversion_formulas
        SET reviewer_status = p_target_status, verified_by = p_actor_id::uuid,
            verified_at = now(), updated_at = now()
        WHERE id = p_formula_id::uuid AND reviewer_status = p_expected_status
        RETURNING * INTO v_updated;
    ELSE
        UPDATE public.cgpa_conversion_formulas
        SET reviewer_status = p_target_status, verified_by = NULL,
            verified_at = NULL, updated_at = now()
        WHERE id = p_formula_id::uuid AND reviewer_status = p_expected_status
        RETURNING * INTO v_updated;
    END IF;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'concurrent_modification: zero rows updated after lock' USING ERRCODE = 'P0409';
    END IF;

    RETURN jsonb_build_object('ok', true, 'audit_id', v_audit_id, 'row', to_jsonb(v_updated));
END;
$$;

REVOKE EXECUTE ON FUNCTION public.review_cgpa_conversion_formula(text, text, text, text, text, text) FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION public.review_cgpa_conversion_formula(text, text, text, text, text, text) FROM anon;
REVOKE EXECUTE ON FUNCTION public.review_cgpa_conversion_formula(text, text, text, text, text, text) FROM authenticated;
GRANT  EXECUTE ON FUNCTION public.review_cgpa_conversion_formula(text, text, text, text, text, text) TO service_role;

-- G.4 257 §E cascade-demote, extended to cycle rules tied to the same document
--     whose cycle belongs to the same exam.
create or replace function public._syllabus_documents_cascade_demote_dependent_rules()
returns trigger
language plpgsql as $fn$
declare
  v_rule record;
begin
  IF OLD.trust_status = 'verified'
     AND OLD.source_document_id IS NOT NULL
     AND (
          NEW.trust_status       IS DISTINCT FROM 'verified'
       OR NEW.source_document_id IS DISTINCT FROM OLD.source_document_id
       OR NEW.exam_id            IS DISTINCT FROM OLD.exam_id
     ) THEN
    -- Baseline rules (unchanged from 257 §E).
    FOR v_rule IN
      SELECT r.id, r.exam_id, r.source_document_id
      FROM public.exam_eligibility_rules r
      WHERE r.reviewer_status    = 'verified'
        AND r.source_document_id = OLD.source_document_id
        AND r.exam_id            = OLD.exam_id
    LOOP
      IF NOT EXISTS (
        SELECT 1 FROM public.syllabus_documents sd
        WHERE sd.source_document_id = v_rule.source_document_id
          AND sd.exam_id            = v_rule.exam_id
          AND sd.trust_status       = 'verified'
          AND sd.id <> NEW.id
      ) THEN
        UPDATE public.exam_eligibility_rules
        SET    reviewer_status = 'draft',
               verified_by      = NULL,
               verified_at      = NULL,
               updated_at       = now()
        WHERE  id = v_rule.id;

        INSERT INTO public.admin_audit_logs (
          actor_id, actor_email, action, entity_type, entity_id, new_value, notes
        )
        VALUES (
          NULL, NULL,
          'eligibility_rule.auto_demote',
          'exam_eligibility_rule',
          v_rule.id::text,
          jsonb_build_object(
            'reason',               'supporting_syllabus_document_no_longer_verified',
            'syllabus_document_id', NEW.id::text,
            'from_status',          'verified',
            'to_status',            'draft'
          ),
          'system_cascade'
        );
      END IF;
    END LOOP;

    -- Cycle rules (ELIG-1).
    FOR v_rule IN
      SELECT r.id, c.exam_id, r.source_document_id
      FROM public.exam_cycle_stream_eligibility r
      JOIN public.exam_cycles c ON c.id = r.exam_cycle_id
      WHERE r.reviewer_status    = 'verified'
        AND r.source_document_id = OLD.source_document_id
        AND c.exam_id            = OLD.exam_id
    LOOP
      IF NOT EXISTS (
        SELECT 1 FROM public.syllabus_documents sd
        WHERE sd.source_document_id = v_rule.source_document_id
          AND sd.exam_id            = v_rule.exam_id
          AND sd.trust_status       = 'verified'
          AND sd.id <> NEW.id
      ) THEN
        UPDATE public.exam_cycle_stream_eligibility
        SET    reviewer_status = 'draft',
               verified_by      = NULL,
               verified_at      = NULL,
               updated_at       = now()
        WHERE  id = v_rule.id;

        INSERT INTO public.admin_audit_logs (
          actor_id, actor_email, action, entity_type, entity_id, new_value, notes
        )
        VALUES (
          NULL, NULL,
          'eligibility_cycle_rule.auto_demote',
          'exam_cycle_stream_eligibility',
          v_rule.id::text,
          jsonb_build_object(
            'reason',               'supporting_syllabus_document_no_longer_verified',
            'syllabus_document_id', NEW.id::text,
            'from_status',          'verified',
            'to_status',            'draft'
          ),
          'system_cascade'
        );
      END IF;
    END LOOP;
  END IF;
  RETURN NEW;
end;
$fn$;

-- ── H. Age is cycle-only: baseline age_min / age_max can never be verified ───
do $$
declare v_ct integer;
begin
  select count(*) into v_ct from public.exam_eligibility_rules
   where reviewer_status = 'verified' and rule_type in ('age_min','age_max');
  if v_ct > 0 then
    raise exception 'elig-1: % verified baseline age_min/age_max rule(s) exist; demote them before applying 315', v_ct;
  end if;
end $$;

alter table public.exam_eligibility_rules
  drop constraint if exists exam_eligibility_rules_age_not_verified_check;
alter table public.exam_eligibility_rules
  add constraint exam_eligibility_rules_age_not_verified_check
  check (reviewer_status <> 'verified' or rule_type not in ('age_min','age_max'));

notify pgrst, 'reload schema';

COMMIT;
