-- MOCK-FIX-3 — live schema proof for migration 342
-- (342_mock_fix_3_timing_blocks.sql).
--
-- Run only after migration 342 has been applied to the target Supabase database:
--
--   psql "<SESSION_POOLER_URI>" -v ON_ERROR_STOP=1 \
--     -f app/supabase/validation/validate_mock_fix_3.sql
--
-- Read-only (information_schema, pg_constraint, pg_class, exam_phases); leaves
-- no data. Returns one row per assertion: assertion, result (PASS/FAIL), detail.
-- Every row must read PASS.

\set ON_ERROR_STOP on

with
col as (
  select table_name, column_name, data_type, is_nullable, column_default
    from information_schema.columns
   where table_schema = 'public'
     and ((table_name = 'exam_phases' and column_name = 'section_timing')
       or (table_name = 'mock_attempts' and column_name in ('current_block_index', 'block_state')))
),
st as (select * from col where table_name = 'exam_phases' and column_name = 'section_timing'),
cbi as (select * from col where table_name = 'mock_attempts' and column_name = 'current_block_index'),
bs as (select * from col where table_name = 'mock_attempts' and column_name = 'block_state'),
chk as (
  select pg_get_constraintdef(c.oid) as def
    from pg_constraint c
   where c.conrelid = 'public.exam_phases'::regclass
     and c.conname = 'exam_phases_section_timing_check'
),
phases as (
  select count(*) as total,
         count(*) filter (where section_timing <> 'composite') as not_composite,
         string_agg(id::text, ', ' order by id) filter (where section_timing <> 'composite') as ids
    from public.exam_phases
),
rls as (
  select relrowsecurity from pg_class where oid = 'public.mock_attempts'::regclass
)
select 'A1 exam_phases.section_timing is text NOT NULL' as assertion,
       case when (select count(*) from st where data_type = 'text' and is_nullable = 'NO') = 1
            then 'PASS' else 'FAIL' end as result,
       coalesce((select format('%s nullable=%s', data_type, is_nullable) from st), 'column missing') as detail
union all
select 'A2 exam_phases.section_timing defaults to composite',
       case when (select column_default from st) like '''composite''%' then 'PASS' else 'FAIL' end,
       coalesce((select column_default from st), 'no default')
union all
select 'A3 section_timing CHECK allows only composite / sectional',
       case when (select def from chk) like '%composite%' and (select def from chk) like '%sectional%'
            then 'PASS' else 'FAIL' end,
       coalesce((select def from chk), 'constraint missing')
union all
select 'A4 every exam phase is still composite',
       case when (select not_composite from phases) = 0 then 'PASS' else 'FAIL' end,
       (select format('%s phases; not composite: %s', total, coalesce(ids, 'none')) from phases)
union all
select 'A5 mock_attempts.current_block_index is integer NOT NULL DEFAULT 0',
       case when (select count(*) from cbi
                   where data_type = 'integer' and is_nullable = 'NO' and column_default = '0') = 1
            then 'PASS' else 'FAIL' end,
       coalesce((select format('%s nullable=%s default=%s', data_type, is_nullable, column_default) from cbi),
                'column missing')
union all
select 'A6 mock_attempts.block_state is nullable jsonb',
       case when (select count(*) from bs where data_type = 'jsonb' and is_nullable = 'YES') = 1
            then 'PASS' else 'FAIL' end,
       coalesce((select format('%s nullable=%s', data_type, is_nullable) from bs), 'column missing')
union all
select 'A7 mock_attempts keeps RLS enabled',
       case when (select relrowsecurity from rls) then 'PASS' else 'FAIL' end,
       (select format('relrowsecurity=%s', relrowsecurity) from rls);
