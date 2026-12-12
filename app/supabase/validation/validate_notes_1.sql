-- NOTES-1 — live catalog proof for migration 340
-- (340_notes_1_topic_note_body.sql).
--
-- Run only after migration 340 has been applied to the target Supabase database:
--
--   psql "<SESSION_POOLER_URI>" -v ON_ERROR_STOP=1 \
--     -f app/supabase/validation/validate_notes_1.sql
--
-- Read-only (information_schema, pg_constraint, content_cards); leaves no data.
-- Returns one row per assertion: assertion, result (PASS/FAIL), detail.
-- Every row must read PASS.

\set ON_ERROR_STOP on

with
-- N1: both columns exist with the expected types.
expected_cols(column_name, data_type) as (
  values ('body', 'jsonb'), ('body_schema', 'text')
),
n1 as (
  select string_agg(
           format('%s (%s)', e.column_name, coalesce(c.data_type, 'missing')),
           '; ' order by e.column_name) as found
    from expected_cols e
    left join information_schema.columns c
      on c.table_schema = 'public'
     and c.table_name = 'content_cards'
     and c.column_name = e.column_name
   where c.column_name is null
      or c.data_type <> e.data_type
),
-- N2: the envelope CHECK exists and ties topic_note to ccp.topic_note/v1.
n2 as (
  select case
           when con.oid is null then 'content_cards_body_envelope_chk missing'
           when pg_get_constraintdef(con.oid) not like '%ccp.topic_note/v1%'
             then 'content_cards_body_envelope_chk does not name ccp.topic_note/v1'
         end as found
    from (select 1) one
    left join pg_constraint con
      on con.conrelid = 'public.content_cards'::regclass
     and con.conname = 'content_cards_body_envelope_chk'
     and con.contype = 'c'
),
-- N3: the subtype CHECK carries topic_note and still carries both 291 types.
n3 as (
  select case
           when con.oid is null then 'content_cards_subtype_valid missing'
           when pg_get_constraintdef(con.oid) not like '%topic_note%'
             then 'content_cards_subtype_valid has no topic_note branch'
           when pg_get_constraintdef(con.oid) not like '%quant_heuristic%'
             or pg_get_constraintdef(con.oid) not like '%reasoning_strategy%'
             then 'content_cards_subtype_valid lost a 291 branch'
         end as found
    from (select 1) one
    left join pg_constraint con
      on con.conrelid = 'public.content_cards'::regclass
     and con.conname = 'content_cards_subtype_valid'
     and con.contype = 'c'
),
-- N4: zero rows violate the envelope rule (re-evaluated here, not trusted from
-- the constraint, so a NOT VALID constraint would still be caught).
n4 as (
  select case when count(*) = 0 then null
              else format('%s row(s): %s', count(*),
                          string_agg(card_code, ', ' order by card_code))
         end as found
    from public.content_cards
   where not (
     (content_type = 'topic_note'
        and body_schema = 'ccp.topic_note/v1'
        and body is not null
        and jsonb_typeof(body) = 'object')
     or
     (content_type <> 'topic_note'
        and body is null
        and body_schema is null)
   )
)
select 'N1 content_cards.body jsonb and body_schema text exist' as assertion,
       case when found is null then 'PASS' else 'FAIL' end as result,
       coalesce(found, 'body jsonb, body_schema text') as detail
  from n1
union all
select 'N2 content_cards_body_envelope_chk exists',
       case when found is null then 'PASS' else 'FAIL' end,
       coalesce(found, 'present, names ccp.topic_note/v1')
  from n2
union all
select 'N3 content_cards_subtype_valid has topic_note (291 branches kept)',
       case when found is null then 'PASS' else 'FAIL' end,
       coalesce(found, 'topic_note, quant_heuristic, reasoning_strategy present')
  from n3
union all
select 'N4 no row violates the body envelope rule',
       case when found is null then 'PASS' else 'FAIL' end,
       coalesce(found, '0 violating rows')
  from n4
order by 1;
