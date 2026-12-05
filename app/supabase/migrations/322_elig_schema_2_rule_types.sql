-- Migration 322: ELIG-SCHEMA-2 — eligibility rule types for wave 2 and state exams.
--
-- Additive, one transaction. Ground truth:
-- docs/architecture/eligibility-notification-semantics.md, decisions D16–D29.
--
--   a. exam_cycle_stream_eligibility.rule_type gains ten cycle-only types:
--        marital_status (D16), subject_requirement (D17), physical_standard and
--        medical_standard (D18), domicile (D19), category_scheme (D20),
--        language_requirement (D21), nationality_set (D22),
--        pwbd_suitability (D23), age_relaxation_policy (D26).
--   b. is_valid_* validators in the migration-315 style, wired into CHECKs.
--      Changed shapes (each old shape still validates):
--        reserved_posts   optional "region" (state code) and state-scheme
--                         category codes (D19/D20);
--        age_relaxation   scheme category codes, optional "region", and for
--                         kind ex_serviceman "min_service_years" and
--                         "release_modes" (D24);
--        application_limit optional "exclusive_groups" (D25);
--        marks_policy     optional "normalise_to_10" (D29);
--        qualification_combination  leaf "min_duration_years" (D27) and AND
--                         node "cross_record" (D28), baseline and cycle.
--      SQL checks shape and a category-code pattern; the Python layer checks
--      codes against the cycle's category_scheme.
--   c. Unique indexes: a rule's identity now includes its discriminator
--      (reserved_posts region, standard stage, language, subject level) and an
--      age relaxation's region, so per-state rows can coexist.
--   d. Profile fields: profiles.marital_status, profiles.nationality_status,
--      aspirant_education.subjects / duration_years,
--      aspirant_reservations.esm_service_years / esm_release_mode, and two new
--      tables aspirant_physical and aspirant_languages.
--
-- SEC-FIX-1: aspirant data is written only through FastAPI (service role). The
-- new tables have RLS on, no client write policy and an owner-only read
-- policy; INSERT / UPDATE / DELETE / TRUNCATE are revoked from anon and
-- authenticated as well.
--
-- No row is inserted, updated or deleted. Behavioural proof:
-- app/supabase/tests/regression_322_elig_schema_2.sql.

begin;

-- ── b0. Controlled vocabularies (mirrors app/eligibility/experience.py) ─────
create or replace function public._elig_subjects() returns text[]
language sql immutable as $$
  select array['physics','chemistry','mathematics','biology','botany','zoology','english',
               'hindi','economics','statistics','commerce','accountancy','business_studies',
               'computer_science','information_technology','electronics','geography',
               'history','political_science','sociology','psychology','agriculture',
               'home_science','physical_education'];
$$;

create or replace function public._elig_languages() returns text[]
language sql immutable as $$
  select array['assamese','bengali','bodo','dogri','english','gujarati','hindi','kannada',
               'kashmiri','konkani','maithili','malayalam','manipuri','marathi','nepali','odia',
               'punjabi','sanskrit','santali','sindhi','tamil','telugu','urdu'];
$$;

create or replace function public._elig_state_codes() returns text[]
language sql immutable as $$
  select array['AN','AP','AR','AS','BR','CH','CT','DH','DL','GA','GJ','HR','HP','JK','JH',
               'KA','KL','LA','LD','MP','MH','MN','ML','MZ','NL','OD','PY','PB','RJ','SK',
               'TN','TG','TR','UP','UT','WB'];
$$;

create or replace function public._elig_pwbd_codes() returns text[]
language sql immutable as $$
  select array['a','b','c','d','e',
               'B','LV','D','HH','OA','OL','OAL','BL','CP','LC','DW','AAV',
               'ASD(M)','SLD','MI','MD'];
$$;

create or replace function public._elig_marital_statuses() returns text[]
language sql immutable as $$
  select array['unmarried','married','widowed','divorced','separated'];
$$;

create or replace function public._elig_nationality_statuses() returns text[]
language sql immutable as $$
  select array['indian_citizen','nepal','bhutan','tibetan_refugee_pre_1962','pio_migrated'];
$$;

create or replace function public._elig_esm_release_modes() returns text[]
language sql immutable as $$
  select array['completed_term','own_request','medical','invalidment','other'];
$$;

-- A category code: central (sc, st, obc, ews, general) or a state scheme's
-- (open, vj_a, nt_b, sebc, …). The scheme itself is checked in Python.
create or replace function public._elig_is_category_code(j jsonb) returns boolean
language sql immutable as $$
  select j is not null and jsonb_typeof(j) = 'string'
     and (j #>> '{}') ~ '^[a-z][a-z0-9_]{0,23}$';
$$;

create or replace function public._elig_is_state_code(j jsonb) returns boolean
language sql immutable as $$
  select j is not null and jsonb_typeof(j) = 'string'
     and (j #>> '{}') = any(public._elig_state_codes());
$$;

create or replace function public._elig_is_number(j jsonb, p_min_exclusive numeric, p_max numeric)
returns boolean language plpgsql immutable as $$
begin
  return j is not null and jsonb_typeof(j) = 'number'
     and (j::text)::numeric > p_min_exclusive and (j::text)::numeric <= p_max;
exception when others then
  return false;
end;
$$;

create or replace function public._elig_is_category_array(j jsonb) returns boolean
language plpgsql immutable as $$
declare el jsonb;
begin
  if j is null or jsonb_typeof(j) <> 'array' or jsonb_array_length(j) = 0 then return false; end if;
  for el in select value from jsonb_array_elements(j) loop
    if not public._elig_is_category_code(el) then return false; end if;
  end loop;
  return true;
end;
$$;

-- What distinguishes two rows of one rule_type on the same (cycle, stream,
-- scope): part of the unique index below and of rule identity in Python.
create or replace function public._elig_rule_discriminator(p_rule_type text, j jsonb)
returns text language sql immutable as $$
  select case
    when j is null or jsonb_typeof(j) <> 'object' then ''
    when p_rule_type = 'reserved_posts' then coalesce(j->>'region', '')
    when p_rule_type in ('physical_standard','medical_standard') then coalesce(j->>'stage', '')
    when p_rule_type = 'language_requirement' then coalesce(j->>'language', '')
    when p_rule_type = 'subject_requirement' then coalesce(j->>'level', '')
    else ''
  end;
$$;

-- ── b1. Changed shapes ──────────────────────────────────────────────────────

-- reserved_posts (D19/D20). Central keys only → all six required, as in 315.
-- Any other category code → a state scheme's row: every key a category code
-- (or pwbd) with a whole number ≥ 0. "region" is an optional state code.
create or replace function public.is_valid_reserved_posts(j jsonb)
returns boolean language plpgsql immutable as $$
declare k text; v_central text[] := array['ur','ews','obc','sc','st','pwbd']; v_n int := 0;
        v_all_central boolean := true;
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if not (public._elig_is_null(j->'region') or public._elig_is_state_code(j->'region')) then
    return false;
  end if;
  for k in select key from jsonb_object_keys(j) key loop
    if k = 'region' then continue; end if;
    v_n := v_n + 1;
    if not (k = any(v_central)) then v_all_central := false; end if;
    if k !~ '^[a-z][a-z0-9_]{0,23}$' then return false; end if;
    if not public._elig_is_int(j->k, 0) then return false; end if;
  end loop;
  if v_n = 0 then return false; end if;
  if v_all_central then
    foreach k in array v_central loop
      if not public._elig_is_int(j->k, 0) then return false; end if;
    end loop;
  end if;
  return true;
end;
$$;

-- age_relaxation: scheme category codes (D20), optional region (D19), and
-- ex-servicemen service detail (D24).
create or replace function public.is_valid_age_relaxation(j jsonb)
returns boolean language plpgsql immutable as $$
declare v_kind text;
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if not public._elig_only_keys(j, array[
       'kind','years','category','requires_reserved_posts','cumulative_with_category',
       'max_years','ceiling_age','experience_types','qualification','label','method',
       'region','min_service_years','release_modes']) then
    return false;
  end if;
  v_kind := j->>'kind';
  if v_kind is null or v_kind not in ('category','pwbd','ex_serviceman','experience','qualification','other') then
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
  if v_kind <> 'ex_serviceman'
     and not (public._elig_is_null(j->'min_service_years') and public._elig_is_null(j->'release_modes')) then
    return false;
  end if;
  return true;
end;
$$;

-- application_limit: optional exclusive_groups [[stream_key, …], …] (D25).
create or replace function public.is_valid_application_limit(j jsonb)
returns boolean language plpgsql immutable as $$
declare grp jsonb; el jsonb;
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if not public._elig_only_keys(j, array['max_streams','max_posts','exclusive_groups']) then return false; end if;
  if not ((public._elig_is_null(j->'max_streams') or public._elig_is_int(j->'max_streams', 1))
          and (public._elig_is_null(j->'max_posts') or public._elig_is_int(j->'max_posts', 1))) then
    return false;
  end if;
  if public._elig_is_null(j->'exclusive_groups') then return true; end if;
  if jsonb_typeof(j->'exclusive_groups') <> 'array' or jsonb_array_length(j->'exclusive_groups') = 0 then
    return false;
  end if;
  for grp in select value from jsonb_array_elements(j->'exclusive_groups') loop
    if jsonb_typeof(grp) <> 'array' or jsonb_array_length(grp) < 2 then return false; end if;
    for el in select value from jsonb_array_elements(grp) loop
      if jsonb_typeof(el) <> 'string' or (el #>> '{}') !~ '^[a-z0-9][a-z0-9_-]{0,63}$' then
        return false;
      end if;
    end loop;
  end loop;
  return true;
end;
$$;

-- marks_policy: optional normalise_to_10 (D29).
create or replace function public.is_valid_marks_policy(j jsonb)
returns boolean language plpgsql immutable as $$
declare v_eq jsonb; el jsonb;
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if not public._elig_only_keys(j, array['basis','rounding','university_formula_first','cgpa_equivalence',
                                         'normalise_to_10']) then
    return false;
  end if;
  if (j->>'basis') is null or (j->>'basis') not in ('aggregate_all_semesters','not_stated') then return false; end if;
  if (j->>'rounding') is null or (j->>'rounding') not in ('truncate','not_stated') then return false; end if;
  if not public._elig_is_bool(j->'university_formula_first') then return false; end if;
  if not (public._elig_is_null(j->'normalise_to_10') or public._elig_is_bool(j->'normalise_to_10')) then
    return false;
  end if;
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
$$;

-- qualification_combination (cycle and baseline): the two new optional keys
-- are type-checked when present. min_duration_years only on a record-bound
-- leaf (education_min_level / discipline), cross_record only on an AND node.
create or replace function public._elig_qc_extras_ok(j jsonb) returns boolean
language sql immutable as $$
  select case
    when j ? 'op' then
      (not (j ? 'min_duration_years'))
      and (not (j ? 'cross_record')
           or (jsonb_typeof(j->'cross_record') = 'boolean' and (j->>'op') = 'and'))
    else
      (not (j ? 'cross_record'))
      and (not (j ? 'min_duration_years')
           or ((j->>'rule_type') in ('education_min_level','discipline')
               and public._elig_is_number(j->'min_duration_years', 0, 10)))
  end;
$$;

create or replace function public.is_valid_qualification_combination(j jsonb)
returns boolean language plpgsql immutable as $$
declare el jsonb; rt text;
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if not public._elig_qc_extras_ok(j) then return false; end if;
  if j ? 'op' then
    if (j->>'op') not in ('and','or') then return false; end if;
    if not (j ? 'clauses')
       or jsonb_typeof(j->'clauses') <> 'array'
       or jsonb_array_length(j->'clauses') = 0 then
      return false;
    end if;
    for el in select value from jsonb_array_elements(j->'clauses') loop
      if not public.is_valid_qualification_combination(el) then return false; end if;
    end loop;
    return true;
  end if;
  rt := j->>'rule_type';
  if rt in ('min_percentage','experience_min_years') then
    return (j ? 'value_num') and jsonb_typeof(j->'value_num') = 'number';
  elsif rt in ('discipline','certification','education_min_level','nationality') then
    return (j ? 'value_text') and jsonb_typeof(j->'value_text') = 'string';
  else
    return false;
  end if;
end;
$$;

create or replace function public.is_valid_baseline_qualification_combination(j jsonb)
returns boolean language plpgsql immutable as $$
declare el jsonb; rt text;
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if not public._elig_qc_extras_ok(j) then return false; end if;
  if j ? 'op' then
    if (j->>'op') not in ('and','or') then return false; end if;
    if not (j ? 'clauses')
       or jsonb_typeof(j->'clauses') <> 'array'
       or jsonb_array_length(j->'clauses') = 0 then
      return false;
    end if;
    for el in select value from jsonb_array_elements(j->'clauses') loop
      if not public.is_valid_baseline_qualification_combination(el) then return false; end if;
    end loop;
    return true;
  end if;
  rt := j->>'rule_type';
  if rt = 'min_percentage' then           -- experience_min_years intentionally excluded
    return (j ? 'value_num') and jsonb_typeof(j->'value_num') = 'number';
  elsif rt in ('discipline','certification','education_min_level','nationality') then
    return (j ? 'value_text') and jsonb_typeof(j->'value_text') = 'string';
  else
    return false;
  end if;
end;
$$;

-- ── b2. New rule types ──────────────────────────────────────────────────────

-- D16 {required:"unmarried", applies_to_genders, until, accepts}
create or replace function public.is_valid_marital_status(j jsonb)
returns boolean language plpgsql immutable as $$
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if not public._elig_only_keys(j, array['required','applies_to_genders','until','accepts']) then return false; end if;
  if (j->>'required') is distinct from 'unmarried' or jsonb_typeof(j->'required') <> 'string' then return false; end if;
  if not (public._elig_is_null(j->'applies_to_genders')
          or public._elig_is_text_array(j->'applies_to_genders', array['male','female','transgender'], true)) then
    return false;
  end if;
  if not (public._elig_is_null(j->'until')
          or (jsonb_typeof(j->'until') = 'string' and (j->>'until') in ('training_completion','appointment'))) then
    return false;
  end if;
  return public._elig_is_null(j->'accepts')
      or public._elig_is_text_array(j->'accepts', array['widowed','divorced','separated'], true);
end;
$$;

-- D17 {level, all_of, any_of, min_percentage_in_subjects}
create or replace function public.is_valid_subject_requirement(j jsonb)
returns boolean language plpgsql immutable as $$
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if not public._elig_only_keys(j, array['level','all_of','any_of','min_percentage_in_subjects']) then return false; end if;
  if jsonb_typeof(j->'level') is distinct from 'string' or (j->>'level') not in ('class_12','graduation') then
    return false;
  end if;
  if not public._elig_is_text_array(j->'all_of', public._elig_subjects(), false) then return false; end if;
  if not (public._elig_is_null(j->'any_of')
          or public._elig_is_text_array(j->'any_of', public._elig_subjects(), true)) then
    return false;
  end if;
  if jsonb_array_length(j->'all_of') = 0 and public._elig_is_null(j->'any_of') then return false; end if;
  return public._elig_is_null(j->'min_percentage_in_subjects')
      or public._elig_is_number(j->'min_percentage_in_subjects', 0, 100);
end;
$$;

-- D18 physical_standard {stage, rows:[{gender, categories, regions, min_height_cm,
--   min_chest_cm, chest_expansion_cm, min_weight_kg}], relaxations_text}
create or replace function public.is_valid_physical_standard(j jsonb)
returns boolean language plpgsql immutable as $$
declare el jsonb; s jsonb;
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if not public._elig_only_keys(j, array['stage','rows','relaxations_text']) then return false; end if;
  if jsonb_typeof(j->'stage') is distinct from 'string' or (j->>'stage') not in ('PST','PET','medical') then
    return false;
  end if;
  if not (public._elig_is_null(j->'relaxations_text') or public._elig_is_text(j->'relaxations_text')) then
    return false;
  end if;
  if jsonb_typeof(j->'rows') is distinct from 'array' or jsonb_array_length(j->'rows') = 0 then return false; end if;
  for el in select value from jsonb_array_elements(j->'rows') loop
    if jsonb_typeof(el) <> 'object' then return false; end if;
    if not public._elig_only_keys(el, array['gender','categories','regions','min_height_cm','min_chest_cm',
                                            'chest_expansion_cm','min_weight_kg']) then
      return false;
    end if;
    if jsonb_typeof(el->'gender') is distinct from 'string'
       or (el->>'gender') not in ('male','female','transgender') then
      return false;
    end if;
    if not (public._elig_is_null(el->'categories') or public._elig_is_category_array(el->'categories')) then
      return false;
    end if;
    if not (public._elig_is_null(el->'regions')
            or public._elig_is_text_array(el->'regions', public._elig_state_codes(), true)) then
      return false;
    end if;
    if not public._elig_is_number(el->'min_height_cm', 0, 250) then return false; end if;
    foreach s in array array[el->'min_chest_cm', el->'chest_expansion_cm'] loop
      if not (public._elig_is_null(s) or public._elig_is_number(s, 0, 200)) then return false; end if;
    end loop;
    if not (public._elig_is_null(el->'min_weight_kg') or public._elig_is_number(el->'min_weight_kg', 0, 300)) then
      return false;
    end if;
  end loop;
  return true;
end;
$$;

-- D18 medical_standard {stage, categories:[{code, label, vision_text}]} — informational.
create or replace function public.is_valid_medical_standard(j jsonb)
returns boolean language plpgsql immutable as $$
declare el jsonb;
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if not public._elig_only_keys(j, array['stage','categories']) then return false; end if;
  if jsonb_typeof(j->'stage') is distinct from 'string' or (j->>'stage') not in ('PST','PET','medical') then
    return false;
  end if;
  if jsonb_typeof(j->'categories') is distinct from 'array' or jsonb_array_length(j->'categories') = 0 then
    return false;
  end if;
  for el in select value from jsonb_array_elements(j->'categories') loop
    if jsonb_typeof(el) <> 'object' or not public._elig_only_keys(el, array['code','label','vision_text']) then
      return false;
    end if;
    if not public._elig_is_text(el->'code') or not public._elig_is_text(el->'label') then return false; end if;
    if not (public._elig_is_null(el->'vision_text') or public._elig_is_text(el->'vision_text')) then return false; end if;
  end loop;
  return true;
end;
$$;

-- D19 {mode, states, proof}
create or replace function public.is_valid_domicile(j jsonb)
returns boolean language plpgsql immutable as $$
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if not public._elig_only_keys(j, array['mode','states','proof']) then return false; end if;
  if jsonb_typeof(j->'mode') is distinct from 'string'
     or (j->>'mode') not in ('required','vacancy_by_domicile') then
    return false;
  end if;
  if not (public._elig_is_null(j->'states')
          or public._elig_is_text_array(j->'states', public._elig_state_codes(), true)) then
    return false;
  end if;
  if (j->>'mode') = 'required' and public._elig_is_null(j->'states') then return false; end if;
  return public._elig_is_null(j->'proof')
      or (jsonb_typeof(j->'proof') = 'string' and (j->>'proof') in ('domicile_certificate','self_declared'));
end;
$$;

-- D20 {scheme, state_code, categories, non_domicile_category}
create or replace function public.is_valid_category_scheme(j jsonb)
returns boolean language plpgsql immutable as $$
declare el jsonb;
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if not public._elig_only_keys(j, array['scheme','state_code','categories','non_domicile_category']) then
    return false;
  end if;
  if jsonb_typeof(j->'scheme') is distinct from 'string' or (j->>'scheme') not in ('central','state') then
    return false;
  end if;
  if (j->>'scheme') = 'state' and not public._elig_is_state_code(j->'state_code') then return false; end if;
  if (j->>'scheme') = 'central' and not public._elig_is_null(j->'state_code') then return false; end if;
  if not public._elig_is_category_array(j->'categories') then return false; end if;
  if (j->>'scheme') = 'central' then
    for el in select value from jsonb_array_elements(j->'categories') loop
      if (el #>> '{}') not in ('sc','st','obc','ews','general') then return false; end if;
    end loop;
  end if;
  return jsonb_typeof(j->'non_domicile_category') = 'string'
     and (j->>'non_domicile_category') in ('general','open');
end;
$$;

-- D21 {language, mode, level}
create or replace function public.is_valid_language_requirement(j jsonb)
returns boolean language plpgsql immutable as $$
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if not public._elig_only_keys(j, array['language','mode','level']) then return false; end if;
  if jsonb_typeof(j->'language') is distinct from 'string'
     or not ((j->>'language') = any(public._elig_languages())) then
    return false;
  end if;
  if jsonb_typeof(j->'mode') is distinct from 'string'
     or (j->>'mode') not in ('read_write_speak','studied_as_subject') then
    return false;
  end if;
  return public._elig_is_null(j->'level')
      or (jsonb_typeof(j->'level') = 'string' and (j->>'level') in ('class_10','class_12','graduation'));
end;
$$;

-- D22 {allowed:[nationality status, …]}
create or replace function public.is_valid_nationality_set(j jsonb)
returns boolean language plpgsql immutable as $$
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if not public._elig_only_keys(j, array['allowed']) then return false; end if;
  return public._elig_is_text_array(j->'allowed', public._elig_nationality_statuses(), true);
end;
$$;

-- D23 {suitable:[RPwD category a–e or sub-code, …]}
create or replace function public.is_valid_pwbd_suitability(j jsonb)
returns boolean language plpgsql immutable as $$
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if not public._elig_only_keys(j, array['suitable']) then return false; end if;
  return public._elig_is_text_array(j->'suitable', public._elig_pwbd_codes(), true);
end;
$$;

-- D26 {none:true, clause}
create or replace function public.is_valid_age_relaxation_policy(j jsonb)
returns boolean language plpgsql immutable as $$
begin
  if j is null or jsonb_typeof(j) <> 'object' then return false; end if;
  if not public._elig_only_keys(j, array['none','clause']) then return false; end if;
  if jsonb_typeof(j->'none') is distinct from 'boolean' or (j->>'none')::boolean is not true then
    return false;
  end if;
  return public._elig_is_null(j->'clause') or public._elig_is_text(j->'clause');
end;
$$;

-- ── a. rule_type CHECK ──────────────────────────────────────────────────────
alter table public.exam_cycle_stream_eligibility
  drop constraint exam_cycle_stream_eligibility_rule_type_check;
alter table public.exam_cycle_stream_eligibility
  add constraint exam_cycle_stream_eligibility_rule_type_check check (rule_type in (
    'age_min','age_max','education_min_level','nationality','gender','attempts_max','discipline',
    'min_percentage','certification','qualification_combination','stream_availability',
    'experience_min_years','dob_window','age_relaxation','reserved_posts','marks_policy',
    'qualification_as_on','result_awaited_policy','experience_requirement','application_limit',
    'marital_status','subject_requirement','physical_standard','medical_standard','domicile',
    'category_scheme','language_requirement','nationality_set','pwbd_suitability',
    'age_relaxation_policy'));

-- ── b3. value_json CHECKs for the new types ─────────────────────────────────
-- Every new type is scope 'all'. category_scheme is cycle-wide (one per
-- cycle, stream_id NULL); age_relaxation_policy is per stream.
alter table public.exam_cycle_stream_eligibility
  add constraint ecse_marital_status_json_check check (
    rule_type <> 'marital_status' or (scope = 'all' and public.is_valid_marital_status(value_json))),
  add constraint ecse_subject_requirement_json_check check (
    rule_type <> 'subject_requirement' or (scope = 'all' and public.is_valid_subject_requirement(value_json))),
  add constraint ecse_physical_standard_json_check check (
    rule_type <> 'physical_standard' or (scope = 'all' and public.is_valid_physical_standard(value_json))),
  add constraint ecse_medical_standard_json_check check (
    rule_type <> 'medical_standard' or (scope = 'all' and public.is_valid_medical_standard(value_json))),
  add constraint ecse_domicile_json_check check (
    rule_type <> 'domicile' or (scope = 'all' and public.is_valid_domicile(value_json))),
  add constraint ecse_category_scheme_json_check check (
    rule_type <> 'category_scheme'
    or (scope = 'all' and stream_id is null and public.is_valid_category_scheme(value_json))),
  add constraint ecse_language_requirement_json_check check (
    rule_type <> 'language_requirement' or (scope = 'all' and public.is_valid_language_requirement(value_json))),
  add constraint ecse_nationality_set_json_check check (
    rule_type <> 'nationality_set' or (scope = 'all' and public.is_valid_nationality_set(value_json))),
  add constraint ecse_pwbd_suitability_json_check check (
    rule_type <> 'pwbd_suitability' or (scope = 'all' and public.is_valid_pwbd_suitability(value_json))),
  add constraint ecse_age_relaxation_policy_json_check check (
    rule_type <> 'age_relaxation_policy'
    or (scope = 'all' and stream_id is not null and public.is_valid_age_relaxation_policy(value_json)));

-- ── c. Unique identity: discriminator and age-relaxation region ─────────────
drop index if exists public.ecse_cycle_stream_scope_type_uidx;
create unique index ecse_cycle_stream_scope_type_uidx
  on public.exam_cycle_stream_eligibility
     (exam_cycle_id, stream_id, scope, rule_type, public._elig_rule_discriminator(rule_type, value_json))
  nulls not distinct
  where rule_type <> 'age_relaxation';

drop index if exists public.ecse_age_relaxation_uidx;
create unique index ecse_age_relaxation_uidx
  on public.exam_cycle_stream_eligibility
     (exam_cycle_id, stream_id, (value_json->>'kind'), (value_json->>'category'),
      (value_json->>'qualification'), (value_json->>'label'), (value_json->>'region'))
  nulls not distinct
  where rule_type = 'age_relaxation';

-- ── d. Profile fields ───────────────────────────────────────────────────────
alter table public.profiles
  add column if not exists marital_status text,
  add column if not exists nationality_status text;
alter table public.profiles
  add constraint profiles_marital_status_check
    check (marital_status is null or marital_status = any(public._elig_marital_statuses())),
  add constraint profiles_nationality_status_check
    check (nationality_status is null or nationality_status = any(public._elig_nationality_statuses()));
comment on column public.profiles.marital_status is
  'ELIG-SCHEMA-2 D16. NULL = not entered (a marital_status rule is then conditional).';
comment on column public.profiles.nationality_status is
  'ELIG-SCHEMA-2 D22. NULL = not entered; profiles.nationality (free text) is the legacy field.';

alter table public.aspirant_education
  add column if not exists subjects text[],
  add column if not exists duration_years numeric(4,2);
alter table public.aspirant_education
  add constraint aspirant_education_subjects_check
    check (subjects is null or subjects <@ public._elig_subjects()),
  add constraint aspirant_education_duration_years_check
    check (duration_years is null or (duration_years > 0 and duration_years <= 10));
comment on column public.aspirant_education.subjects is
  'ELIG-SCHEMA-2 D17. Subjects studied for this record (controlled vocabulary). NULL = not entered.';
comment on column public.aspirant_education.duration_years is
  'ELIG-SCHEMA-2 D27. Course duration in years. NULL = not entered.';

alter table public.aspirant_reservations
  add column if not exists esm_service_years numeric(4,1),
  add column if not exists esm_release_mode text;
alter table public.aspirant_reservations
  add constraint aspirant_reservations_esm_service_years_check
    check (esm_service_years is null or (esm_service_years >= 0 and esm_service_years <= 60)),
  add constraint aspirant_reservations_esm_release_mode_check
    check (esm_release_mode is null or esm_release_mode = any(public._elig_esm_release_modes()));
comment on column public.aspirant_reservations.esm_service_years is
  'ELIG-SCHEMA-2 D24. Completed armed-forces service in years.';
comment on column public.aspirant_reservations.esm_release_mode is
  'ELIG-SCHEMA-2 D24. How the aspirant was released from the armed forces.';
comment on column public.aspirant_reservations.sub_category is
  'Category sub-category. Central scheme: OBC ncl / creamy_layer (ELIG-UI-1). State scheme '
  '(ELIG-SCHEMA-2 D20): the state category code, e.g. vj_a, nt_b, sebc, open.';
comment on column public.aspirant_reservations.pwd_type is
  'PwBD disability. ELIG-SCHEMA-2 D23 reads it normalised to an RPwD Act category (a–e) or '
  'sub-code (B, LV, D, HH, OA, OL, ASD(M), SLD, MI, MD, …).';

create table if not exists public.aspirant_physical (
  user_id           uuid primary key references public.profiles(id) on delete cascade,
  height_cm         numeric(5,1) check (height_cm is null or (height_cm > 0 and height_cm <= 250)),
  chest_cm          numeric(5,1) check (chest_cm is null or (chest_cm > 0 and chest_cm <= 200)),
  chest_expanded_cm numeric(5,1) check (chest_expanded_cm is null or (chest_expanded_cm > 0 and chest_expanded_cm <= 220)),
  weight_kg         numeric(5,1) check (weight_kg is null or (weight_kg > 0 and weight_kg <= 300)),
  updated_at        timestamptz not null default now(),
  constraint aspirant_physical_chest_order_check
    check (chest_cm is null or chest_expanded_cm is null or chest_expanded_cm >= chest_cm)
);
comment on table public.aspirant_physical is
  'ELIG-SCHEMA-2 D18. Self-entered body measurements only — no other health detail. '
  'Written only through FastAPI; owner-only read.';

create table if not exists public.aspirant_languages (
  user_id          uuid not null references public.profiles(id) on delete cascade,
  language         text not null check (language = any(public._elig_languages())),
  can_read         boolean,
  can_write        boolean,
  can_speak        boolean,
  studied_at_level text check (studied_at_level is null
                               or studied_at_level in ('class_10','class_12','graduation')),
  updated_at       timestamptz not null default now(),
  primary key (user_id, language)
);
comment on table public.aspirant_languages is
  'ELIG-SCHEMA-2 D21. Languages the aspirant reads / writes / speaks and the highest level '
  'studied as a subject. Written only through FastAPI; owner-only read.';

alter table public.aspirant_physical enable row level security;
alter table public.aspirant_languages enable row level security;

drop policy if exists aspirant_physical_owner_select on public.aspirant_physical;
create policy aspirant_physical_owner_select on public.aspirant_physical
  for select to authenticated using (user_id = auth.uid());
drop policy if exists aspirant_languages_owner_select on public.aspirant_languages;
create policy aspirant_languages_owner_select on public.aspirant_languages
  for select to authenticated using (user_id = auth.uid());

revoke insert, update, delete, truncate on public.aspirant_physical from anon, authenticated;
revoke insert, update, delete, truncate on public.aspirant_languages from anon, authenticated;
revoke all on public.aspirant_physical from anon;
revoke all on public.aspirant_languages from anon;
grant select on public.aspirant_physical to authenticated;
grant select on public.aspirant_languages to authenticated;
grant all on public.aspirant_physical to service_role;
grant all on public.aspirant_languages to service_role;

-- ── Self-check ──────────────────────────────────────────────────────────────
do $$
declare v_bad text;
begin
  select string_agg(format('%s.%s (%s)', tablename, policyname, cmd), '; ')
    into v_bad
    from pg_policies
   where schemaname = 'public'
     and tablename in ('aspirant_physical','aspirant_languages')
     and cmd <> 'SELECT';
  if v_bad is not null then
    raise exception 'elig-schema-2: client write policy present: %', v_bad;
  end if;
  if exists (select 1 from pg_class c join pg_namespace n on n.oid = c.relnamespace
              where n.nspname = 'public' and c.relname in ('aspirant_physical','aspirant_languages')
                and not c.relrowsecurity) then
    raise exception 'elig-schema-2: RLS is not enabled on a new aspirant table';
  end if;
end $$;

notify pgrst, 'reload schema';

commit;
