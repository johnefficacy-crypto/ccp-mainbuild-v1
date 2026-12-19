-- NOTES-2 — live catalog proof for migration 341
-- (341_notes_2_card_link_section_key.sql).
--
-- Run only after migration 341 has been applied to the target Supabase database:
--
--   psql "$env:CCP_DB_URL" -v ON_ERROR_STOP=1 -f app/supabase/validation/validate_notes_2.sql
--
-- Read-only (information_schema, pg_catalog, content_card_links); leaves no data.
-- Returns one row per assertion: assertion, result (PASS/FAIL), detail.
-- Every row must read PASS. V7 is the PRE-LOAD state: it reads FAIL once
-- link_topic_note_questions.py --live has written section-key links, which is
-- expected after SUBJ-OPS-1.

\set ON_ERROR_STOP on

with
v1 as (
  select case
           when c.column_name is null then 'content_card_links.section_key missing'
           when c.data_type <> 'text' then format('section_key is %s, expected text', c.data_type)
           when c.is_nullable <> 'YES' then 'section_key is NOT NULL'
         end as found
    from (select 1) one
    left join information_schema.columns c
      on c.table_schema = 'public' and c.table_name = 'content_card_links'
     and c.column_name = 'section_key'
),
v2 as (
  select case
           when con.oid is null then 'content_card_links_section_key_format_chk missing'
           when pg_get_constraintdef(con.oid) not like '%^[a-z][a-z0-9-]{1,63}$%'
             then 'format CHECK does not carry the N1 key pattern'
         end as found
    from (select 1) one
    left join pg_constraint con
      on con.conrelid = 'public.content_card_links'::regclass
     and con.conname = 'content_card_links_section_key_format_chk'
     and con.contype = 'c'
),
triggers(tgname, relname) as (
  values ('content_card_links_section_key_guard', 'content_card_links'),
         ('content_cards_section_key_integrity', 'content_cards')
),
v3 as (
  select string_agg(
           case when t.oid is null then format('%s missing on %s', e.tgname, e.relname)
                else format('%s is disabled', e.tgname) end,
           '; ' order by e.tgname) as found
    from triggers e
    left join pg_trigger t
      on t.tgname = e.tgname
     and t.tgrelid = ('public.' || e.relname)::regclass
     and not t.tgisinternal
   where t.oid is null or t.tgenabled = 'D'
),
rpcs(sig) as (
  values ('public.cms_review_content_card_link(uuid, text, text, uuid, text)'),
         ('public.cms_rekey_topic_note(uuid, text, uuid, uuid, jsonb, jsonb)')
),
rpc as (
  select r.sig, to_regprocedure(r.sig) as oid from rpcs r
),
v4 as (
  select string_agg(sig || ' missing', '; ' order by sig) as found from rpc where oid is null
),
v5 as (
  select string_agg(r.sig || ' is not SECURITY DEFINER', '; ' order by r.sig) as found
    from rpc r join pg_proc p on p.oid = r.oid
   where not p.prosecdef
),
-- EXECUTE: service_role yes; anon, authenticated and PUBLIC no.
v6 as (
  select string_agg(problem, '; ' order by problem) as found
    from (
      select r.sig || ': service_role lacks EXECUTE' as problem
        from rpc r where r.oid is not null
         and not has_function_privilege('service_role', r.oid, 'EXECUTE')
      union all
      select r.sig || ': ' || role_name || ' has EXECUTE'
        from rpc r cross join (values ('anon'), ('authenticated')) roles(role_name)
       where r.oid is not null
         and has_function_privilege(role_name, r.oid, 'EXECUTE')
      union all
      select r.sig || ': PUBLIC has EXECUTE'
        from rpc r join pg_proc p on p.oid = r.oid
       where p.proacl is null
          or exists (select 1 from aclexplode(p.proacl) a
                      where a.grantee = 0 and a.privilege_type = 'EXECUTE')
    ) x
),
v7 as (
  select case when count(*) = 0 then null
              else format('%s link(s) already carry a section_key', count(*)) end as found
    from public.content_card_links
   where section_key is not null
)
select 'V1 content_card_links.section_key text (nullable) exists' as assertion,
       case when found is null then 'PASS' else 'FAIL' end as result,
       coalesce(found, 'present') as detail
  from v1
union all
select 'V2 content_card_links_section_key_format_chk exists',
       case when found is null then 'PASS' else 'FAIL' end,
       coalesce(found, 'present, N1 key pattern')
  from v2
union all
select 'V3 guard and integrity triggers exist and are enabled',
       case when found is null then 'PASS' else 'FAIL' end,
       coalesce(found, 'content_card_links_section_key_guard, content_cards_section_key_integrity')
  from v3
union all
select 'V4 cms_review_content_card_link and cms_rekey_topic_note exist',
       case when found is null then 'PASS' else 'FAIL' end,
       coalesce(found, 'both present')
  from v4
union all
select 'V5 both RPCs are SECURITY DEFINER',
       case when found is null then 'PASS' else 'FAIL' end,
       coalesce(found, 'security definer')
  from v5
union all
select 'V6 EXECUTE on both RPCs is granted to service_role only',
       case when found is null then 'PASS' else 'FAIL' end,
       coalesce(found, 'service_role only (anon, authenticated, PUBLIC refused)')
  from v6
union all
select 'V7 no link carries a section_key yet (pre-load state)',
       case when found is null then 'PASS' else 'FAIL' end,
       coalesce(found, '0 links with section_key')
  from v7
order by 1;
