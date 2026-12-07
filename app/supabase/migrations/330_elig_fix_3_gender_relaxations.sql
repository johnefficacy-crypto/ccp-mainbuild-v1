-- 330_elig_fix_3_gender_relaxations.sql
--
-- ELIG-FIX-3 — relaxations keyed on gender.
--
-- 1. age_relaxation value_json gains an optional "genders" key (a non-empty
--    array of male / female / transgender) and a kind "gender", which requires
--    it. The engine applies a kind "gender" row when profiles.gender is one of
--    them; on kind "other" (e.g. widows) the genders only narrow who an
--    unchecked relaxation can reach. Gender not entered → conditional.
--    is_valid_age_relaxation is re-created from 322 with these additions;
--    every other check is unchanged, so every existing row stays valid.
-- 2. The rule scope "transgender" joins the scope CHECK of
--    exam_eligibility_rules and exam_cycle_stream_eligibility, so a relaxed
--    minimum mark (a qualification_combination row) can be scoped to third
--    gender candidates, as "women" already can be.
--
-- No profile column is added: the engine reads profiles.gender. No rows are
-- written.

BEGIN;

create or replace function public.is_valid_age_relaxation(j jsonb)
returns boolean language plpgsql immutable as $$
declare v_kind text;
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if not public._elig_only_keys(j, array[
       'kind','years','category','requires_reserved_posts','cumulative_with_category',
       'max_years','ceiling_age','experience_types','qualification','label','method',
       'region','min_service_years','release_modes','genders']) then
    return false;
  end if;
  v_kind := j->>'kind';
  if v_kind is null or v_kind not in ('category','pwbd','ex_serviceman','experience','qualification','gender','other') then
    return false;
  end if;
  if not public._elig_is_int(j->'years', 1) then return false; end if;
  if not (public._elig_is_null(j->'category') or public._elig_is_category_code(j->'category')) then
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
  if not (public._elig_is_null(j->'region') or public._elig_is_state_code(j->'region')) then return false; end if;
  if not (public._elig_is_null(j->'min_service_years') or public._elig_is_int(j->'min_service_years', 1)) then
    return false;
  end if;
  if not (public._elig_is_null(j->'release_modes')
          or public._elig_is_text_array(j->'release_modes', public._elig_esm_release_modes(), true)) then
    return false;
  end if;
  -- ELIG-FIX-3: optional genders the relaxation is keyed on; kind 'gender'
  -- requires them.
  if not (public._elig_is_null(j->'genders')
          or public._elig_is_text_array(j->'genders', array['male','female','transgender'], true)) then
    return false;
  end if;
  if v_kind = 'gender' and public._elig_is_null(j->'genders') then return false; end if;
  if v_kind <> 'ex_serviceman'
     and not (public._elig_is_null(j->'min_service_years') and public._elig_is_null(j->'release_modes')) then
    return false;
  end if;
  return true;
end;
$$;

do $$
declare
  t text;
  cname text;
begin
  foreach t in array array['exam_eligibility_rules', 'exam_cycle_stream_eligibility'] loop
    for cname in
      select conname from pg_constraint
       where conrelid = format('public.%I', t)::regclass and contype = 'c'
         and pg_get_constraintdef(oid) ilike '%scope%ex_serviceman%women%'
    loop
      execute format('alter table public.%I drop constraint %I', t, cname);
    end loop;
    execute format(
      'alter table public.%I add constraint %I check (scope in '
      '(''all'',''general'',''obc'',''sc'',''st'',''ews'',''pwd'',''ex_serviceman'',''women'',''transgender''))',
      t, t || '_scope_check');
  end loop;
end $$;

notify pgrst, 'reload schema';

COMMIT;
