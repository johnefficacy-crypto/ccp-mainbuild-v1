-- SEC-FIX-1c — live policy/RLS proof for migration 337
-- (337_sec_fix_1c_revision_owner_lockdown.sql).
--
-- Run only after migration 337 has been applied to the target Supabase database:
--
--   psql "<SESSION_POOLER_URI>" -v ON_ERROR_STOP=1 \
--     -f app/supabase/validation/validate_sec_fix_1c.sql
--
-- Read-only catalog validation (pg_policies, pg_class); leaves no data.
-- Returns one row per assertion: assertion, result (PASS/FAIL), detail.
-- Every row must read PASS.

\set ON_ERROR_STOP on

with
tables(tablename) as (
  values ('user_topic_mastery'), ('user_topic_mastery_audit'),
         ('revision_items'), ('flashcards'), ('mistake_entries')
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
-- A2: the four owner SELECT policies exist, SELECT-only, for {authenticated}.
expected_select(tablename, policyname) as (
  values ('revision_items',     'ri_owner_select'),
         ('flashcards',         'fc_owner_select'),
         ('mistake_entries',    'me_owner_select'),
         ('user_topic_mastery', 'user_topic_mastery_owner_select')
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
-- A3: the three service-role policies still exist.
expected_service(tablename, policyname) as (
  values ('revision_items',  'ri_service_role_all'),
         ('flashcards',      'fc_service_role_all'),
         ('mistake_entries', 'me_service_role_all')
),
a3 as (
  select string_agg(format('%s.%s missing', e.tablename, e.policyname),
                    '; ' order by e.tablename) as found
    from expected_service e
   where not exists (
     select 1 from pg_policies p
      where p.schemaname = 'public'
        and p.tablename = e.tablename
        and p.policyname = e.policyname
   )
),
-- A4: RLS enabled on all five tables (absent table counts as a miss).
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
select 'A1 no client write policy on the five tables' as assertion,
       case when found is null then 'PASS' else 'FAIL' end as result,
       coalesce(found, 'none') as detail
  from a1
union all
select 'A2 owner SELECT policies exist (SELECT, {authenticated})',
       case when found is null then 'PASS' else 'FAIL' end,
       coalesce(found, 'ri/fc/me/user_topic_mastery owner_select present')
  from a2
union all
select 'A3 service_role_all policies retained',
       case when found is null then 'PASS' else 'FAIL' end,
       coalesce(found, 'ri/fc/me service_role_all present')
  from a3
union all
select 'A4 RLS enabled on the five tables',
       case when found is null then 'PASS' else 'FAIL' end,
       coalesce(found, 'relrowsecurity = true on all five')
  from a4
order by 1;
