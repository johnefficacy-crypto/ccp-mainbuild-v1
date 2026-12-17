-- SEC-FIX-1d — live policy/RLS proof for migration 344
-- (344_sec_fix_1d_mock_attempt_owner_lockdown.sql).
--
-- Run only after migration 344 has been applied to the target Supabase database:
--
--   psql "<SESSION_POOLER_URI>" -v ON_ERROR_STOP=1 \
--     -f app/supabase/validation/validate_sec_fix_1d.sql
--
-- Read-only catalog validation (pg_policies, pg_class); leaves no data.
-- Returns one row per assertion: assertion, result (PASS/FAIL), detail.
-- Every row must read PASS.

\set ON_ERROR_STOP on

with
tables(tablename) as (
  values ('mock_attempts'), ('mock_attempt_responses')
),
-- A1: client write policies (role public/anon/authenticated, any write cmd).
a1 as (
  select string_agg(format('%s.%s (%s -> %s)', p.tablename, p.policyname, p.cmd, p.roles::text),
                    '; ' order by p.tablename, p.policyname) as found
    from pg_policies p
    join tables t on t.tablename = p.tablename
   where p.schemaname = 'public'
     and p.cmd in ('INSERT', 'UPDATE', 'DELETE', 'ALL')
     and p.roles && array['public', 'anon', 'authenticated']::name[]
),
-- A2: the two owner SELECT policies exist, SELECT-only, for {authenticated}.
expected_select(tablename, policyname) as (
  values ('mock_attempts',          'mock_attempts_owner_select'),
         ('mock_attempt_responses', 'mock_attempt_responses_owner_select')
),
a2 as (
  select string_agg(
           format('%s.%s (%s)', e.tablename, e.policyname,
                  coalesce(p.cmd || ' -> ' || p.roles::text, 'missing')),
           '; ' order by e.tablename) as found
    from expected_select e
    left join pg_policies p
      on p.schemaname = 'public'
     and p.tablename = e.tablename
     and p.policyname = e.policyname
   where p.policyname is null
      or p.cmd <> 'SELECT'
      or p.roles <> array['authenticated']::name[]
),
-- A3: the 135 FOR ALL policies are gone.
a3 as (
  select string_agg(format('%s.%s', p.tablename, p.policyname), '; ') as found
    from pg_policies p
   where p.schemaname = 'public'
     and p.policyname in ('mock_attempts_user_own', 'mock_attempt_responses_user_own')
),
-- A4: RLS enabled on both tables (absent table counts as a miss).
a4 as (
  select string_agg(format('%s (%s)', t.tablename,
                           case when c.oid is null then 'table missing' else 'RLS off' end),
                    '; ' order by t.tablename) as found
    from tables t
    left join pg_class c
      on c.relname = t.tablename
     and c.relnamespace = 'public'::regnamespace
     and c.relkind in ('r', 'p')
   where c.oid is null
      or not c.relrowsecurity
)
select 'A1 no client write policy on the two tables' as assertion,
       case when found is null then 'PASS' else 'FAIL' end as result,
       coalesce(found, 'none') as detail
  from a1
union all
select 'A2 owner SELECT policies exist (SELECT, {authenticated})',
       case when found is null then 'PASS' else 'FAIL' end,
       coalesce(found, 'mock_attempts/mock_attempt_responses owner_select present')
  from a2
union all
select 'A3 migration 135 FOR ALL policies absent',
       case when found is null then 'PASS' else 'FAIL' end,
       coalesce(found, 'none')
  from a3
union all
select 'A4 RLS enabled on the two tables',
       case when found is null then 'PASS' else 'FAIL' end,
       coalesce(found, 'relrowsecurity = true on both')
  from a4
order by 1;
