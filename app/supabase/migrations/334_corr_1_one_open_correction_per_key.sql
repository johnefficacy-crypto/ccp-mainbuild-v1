-- 334: CORR-1 — one open correction per user × topic × category.
--
-- Live evidence (OPS-LOOP-01): 197 drafted corrections, 0 applied, 39
-- cross-attempt duplicate groups. Migration 181 scoped drafted uniqueness to
-- (mock_test_id, user_id, category, topic), so every attempt that touched the
-- same topic opened another draft for the same fix.
--
-- This migration:
--   1. Adds mock_correction_tasks.metadata (jsonb) and updated_at
--      (timestamptz). Both are nullable with no backfill: existing rows keep
--      NULL unless step 4 merges them.
--   2. Allows state = 'superseded' (a drafted row merged into an older one).
--   3. Allows error_type = 'skipped' in mock_attempt_response_classification
--      (CORR-1 classifier: an unanswered question on an attempt that did NOT
--      run out of time is "skipped", not time_pressure_unattempted).
--   4. Merges existing duplicate DRAFTED rows per (user_id, category, topic)
--      — and per (user_id, category) for NULL topic — into the oldest row:
--        kept row:   source_questions = distinct union of the group,
--                    metadata.merged_from = removed ids (oldest first),
--                    metadata.evidence = one entry per group row
--                    {mock_test_id, source_questions, at} (last 10),
--                    updated_at = now()
--        other rows: state = 'superseded', metadata.merged_into = kept id,
--                    updated_at = now()
--      Applied and dismissed rows are never touched.
--   5. Replaces the 181 partial unique indexes with user-scoped ones:
--        mock_correction_tasks_open_topic_unique
--          (user_id, category, topic) WHERE state='drafted' AND topic IS NOT NULL
--        mock_correction_tasks_open_null_topic_unique
--          (user_id, category)        WHERE state='drafted' AND topic IS NULL
--   6. Redefines the three 182 RPCs (same signatures, SECURITY DEFINER, pinned
--      search_path, service_role-only grants). On conflict with an open draft
--      for the same user/topic/category they no longer insert: they union the
--      new source question ids into that draft, append {mock_test_id,
--      source_questions, at} to metadata.evidence (bounded to the last 10
--      attempts; re-running the same mock replaces its own entry, so redraft
--      stays idempotent) and bump updated_at.
--
-- Read-only pre-check (expected merge count) — run before applying:
--
--   select count(*) filter (where n > 1)          as duplicate_groups,
--          coalesce(sum(n - 1) filter (where n > 1), 0) as rows_to_supersede
--   from (
--     select user_id, category, topic, count(*) as n
--     from public.mock_correction_tasks
--     where state = 'drafted'
--     group by user_id, category, topic
--   ) g;
--
-- Rollback (manual, non-production only): re-run the 182 function bodies,
-- drop the two indexes below, recreate the 181 indexes (after resolving any
-- per-mock duplicates), and update superseded rows back to 'drafted' using
-- metadata.merged_into.

begin;

-- Hold off concurrent draft writers between the merge and the new indexes.
lock table public.mock_correction_tasks in share row exclusive mode;

-- ── 1. Columns ────────────────────────────────────────────────────────────────
alter table public.mock_correction_tasks add column if not exists metadata jsonb;
alter table public.mock_correction_tasks add column if not exists updated_at timestamptz;
alter table public.mock_correction_tasks alter column metadata set default '{}'::jsonb;
alter table public.mock_correction_tasks alter column updated_at set default now();

-- ── 2. State check: allow 'superseded' ────────────────────────────────────────
alter table public.mock_correction_tasks
  drop constraint if exists mock_correction_tasks_state_check;
alter table public.mock_correction_tasks
  add constraint mock_correction_tasks_state_check
  check (state in ('drafted', 'applied', 'dismissed', 'superseded'));

-- ── 3. Classification check: allow 'skipped' ──────────────────────────────────
alter table public.mock_attempt_response_classification
  drop constraint if exists mock_attempt_response_classification_error_type_check;
alter table public.mock_attempt_response_classification
  add constraint mock_attempt_response_classification_error_type_check
  check (error_type in (
    'correct','silly_mistake','concept_gap','option_trap',
    'calc_error','time_pressure_unattempted','knowledge_gap','marked_unanswered',
    'skipped'
  ));

-- ── Helpers (service_role only) ───────────────────────────────────────────────

-- Distinct union of two jsonb arrays of question ids (sorted, stable).
create or replace function public.mock_correction_union_questions(
    p_a jsonb,
    p_b jsonb
) returns jsonb
language sql
immutable
set search_path = public, pg_temp
as $fn$
    select coalesce(jsonb_agg(distinct q.v order by q.v), '[]'::jsonb)
    from (
        select v from jsonb_array_elements(
            case when jsonb_typeof(p_a) = 'array' then p_a else '[]'::jsonb end) as a(v)
        union
        select v from jsonb_array_elements(
            case when jsonb_typeof(p_b) = 'array' then p_b else '[]'::jsonb end) as b(v)
    ) q;
$fn$;

-- Append one attempt's evidence to metadata.evidence. An existing entry for the
-- same mock_test_id is replaced (idempotent re-runs); the list keeps the last 10.
create or replace function public.mock_correction_append_evidence(
    p_metadata         jsonb,
    p_mock_test_id     uuid,
    p_source_questions jsonb
) returns jsonb
language plpgsql
stable
set search_path = public, pg_temp
as $fn$
declare
    v_meta jsonb := case when jsonb_typeof(p_metadata) = 'object' then p_metadata else '{}'::jsonb end;
    v_list jsonb;
    v_n    int;
begin
    select coalesce(jsonb_agg(t.e order by t.ord), '[]'::jsonb)
      into v_list
    from jsonb_array_elements(
        case when jsonb_typeof(v_meta -> 'evidence') = 'array' then v_meta -> 'evidence' else '[]'::jsonb end
    ) with ordinality as t(e, ord)
    where (t.e ->> 'mock_test_id') is distinct from p_mock_test_id::text;

    v_list := v_list || jsonb_build_array(jsonb_build_object(
        'mock_test_id',     p_mock_test_id,
        'source_questions', case when jsonb_typeof(p_source_questions) = 'array'
                                 then p_source_questions else '[]'::jsonb end,
        'at',               now()
    ));

    v_n := jsonb_array_length(v_list);
    if v_n > 10 then
        select jsonb_agg(t.e order by t.ord)
          into v_list
        from jsonb_array_elements(v_list) with ordinality as t(e, ord)
        where t.ord > v_n - 10;
    end if;

    return v_meta || jsonb_build_object('evidence', v_list);
end;
$fn$;

revoke all on function public.mock_correction_union_questions(jsonb, jsonb) from public;
revoke execute on function public.mock_correction_union_questions(jsonb, jsonb) from anon;
revoke execute on function public.mock_correction_union_questions(jsonb, jsonb) from authenticated;
grant execute on function public.mock_correction_union_questions(jsonb, jsonb) to service_role;

revoke all on function public.mock_correction_append_evidence(jsonb, uuid, jsonb) from public;
revoke execute on function public.mock_correction_append_evidence(jsonb, uuid, jsonb) from anon;
revoke execute on function public.mock_correction_append_evidence(jsonb, uuid, jsonb) from authenticated;
grant execute on function public.mock_correction_append_evidence(jsonb, uuid, jsonb) to service_role;

-- ── 4. Merge existing duplicate drafted rows into the oldest per group ───────
with ranked as (
    select
        id,
        mock_test_id,
        source_questions,
        coalesce(created_at, '1970-01-01'::timestamptz) as created_sort,
        first_value(id) over w as keep_id,
        row_number() over w   as rn,
        count(*) over (partition by user_id, category, topic) as n
    from public.mock_correction_tasks
    where state = 'drafted'
    window w as (
        partition by user_id, category, topic
        order by coalesce(created_at, '1970-01-01'::timestamptz) asc, id asc
    )
),
groups as (
    select
        keep_id,
        (select coalesce(jsonb_agg(distinct q.v order by q.v), '[]'::jsonb)
           from ranked r2,
                jsonb_array_elements(
                    case when jsonb_typeof(r2.source_questions) = 'array'
                         then r2.source_questions else '[]'::jsonb end) as q(v)
          where r2.keep_id = r.keep_id)                                        as union_questions,
        jsonb_agg(to_jsonb(r.id::text) order by r.created_sort, r.id)
            filter (where r.rn > 1)                                            as merged_from,
        (select jsonb_agg(e.entry order by e.created_sort, e.id)
           from (
               select r3.id, r3.created_sort,
                      jsonb_build_object(
                          'mock_test_id',     r3.mock_test_id,
                          'source_questions', case when jsonb_typeof(r3.source_questions) = 'array'
                                                   then r3.source_questions else '[]'::jsonb end,
                          'at',               r3.created_sort
                      ) as entry,
                      row_number() over (order by r3.created_sort desc, r3.id desc) as recent
               from ranked r3
               where r3.keep_id = r.keep_id
           ) e
          where e.recent <= 10)                                                as evidence
    from ranked r
    where r.n > 1
    group by keep_id
),
kept as (
    update public.mock_correction_tasks t
    set source_questions = g.union_questions,
        metadata = coalesce(t.metadata, '{}'::jsonb)
                   || jsonb_build_object('merged_from', g.merged_from,
                                         'evidence',    g.evidence),
        updated_at = now()
    from groups g
    where t.id = g.keep_id
    returning t.id
)
update public.mock_correction_tasks t
set state      = 'superseded',
    metadata   = coalesce(t.metadata, '{}'::jsonb)
                 || jsonb_build_object('merged_into', r.keep_id),
    updated_at = now()
from ranked r
where t.id = r.id
  and r.n > 1
  and r.rn > 1;

-- ── 5. Replace the 181 per-mock indexes with per-user ones ────────────────────
drop index if exists public.mock_correction_tasks_drafted_unique;
drop index if exists public.mock_correction_tasks_drafted_null_topic_unique;

create unique index if not exists mock_correction_tasks_open_topic_unique
  on public.mock_correction_tasks(user_id, category, topic)
  where state = 'drafted' and topic is not null;

create unique index if not exists mock_correction_tasks_open_null_topic_unique
  on public.mock_correction_tasks(user_id, category)
  where state = 'drafted' and topic is null;

-- ── 6. Redefine the 182 RPCs against the per-user key ─────────────────────────
do $migration$
begin

  -- RPC 1: ensure_mock_correction_draft (singular, backward compat).
  execute $ddl$
    create or replace function public.ensure_mock_correction_draft(
        p_mock_test_id     uuid,
        p_user_id          uuid,
        p_category         text,
        p_topic            text,    -- nullable
        p_title            text,
        p_source_questions jsonb
    ) returns public.mock_correction_tasks
    language plpgsql
    security definer
    set search_path = public, pg_temp
    as $fn$
    declare
        v_mock   public.mock_tests%rowtype;
        v_row    public.mock_correction_tasks%rowtype;
        v_src_qs jsonb := coalesce(p_source_questions, '[]'::jsonb);
    begin
        select * into v_mock
        from public.mock_tests
        where id          = p_mock_test_id
          and user_id     = p_user_id
          and source_type = 'platform_attempt'
        for update;
        if not found then
            raise exception 'platform_attempt mock not found for user'
                using errcode = 'no_data_found';
        end if;

        if p_topic is not null then
            insert into public.mock_correction_tasks as mct
                (mock_test_id, user_id, category, topic, title, source_questions, state, metadata, updated_at)
            values
                (p_mock_test_id, p_user_id, p_category, p_topic, p_title, v_src_qs, 'drafted',
                 public.mock_correction_append_evidence('{}'::jsonb, p_mock_test_id, v_src_qs), now())
            on conflict (user_id, category, topic)
                where state = 'drafted' and topic is not null
            do update set
                source_questions = public.mock_correction_union_questions(mct.source_questions, v_src_qs),
                metadata         = public.mock_correction_append_evidence(mct.metadata, p_mock_test_id, v_src_qs),
                updated_at       = now();
        else
            insert into public.mock_correction_tasks as mct
                (mock_test_id, user_id, category, topic, title, source_questions, state, metadata, updated_at)
            values
                (p_mock_test_id, p_user_id, p_category, null, p_title, v_src_qs, 'drafted',
                 public.mock_correction_append_evidence('{}'::jsonb, p_mock_test_id, v_src_qs), now())
            on conflict (user_id, category)
                where state = 'drafted' and topic is null
            do update set
                source_questions = public.mock_correction_union_questions(mct.source_questions, v_src_qs),
                metadata         = public.mock_correction_append_evidence(mct.metadata, p_mock_test_id, v_src_qs),
                updated_at       = now();
        end if;

        select * into v_row
        from public.mock_correction_tasks
        where user_id  = p_user_id
          and category = p_category
          and state    = 'drafted'
          and topic    is not distinct from p_topic;

        return v_row;
    end;
    $fn$
  $ddl$;

  execute 'revoke all on function public.ensure_mock_correction_draft(uuid,uuid,text,text,text,jsonb) from public';
  execute 'revoke execute on function public.ensure_mock_correction_draft(uuid,uuid,text,text,text,jsonb) from anon';
  execute 'revoke execute on function public.ensure_mock_correction_draft(uuid,uuid,text,text,text,jsonb) from authenticated';
  execute 'grant execute on function public.ensure_mock_correction_draft(uuid,uuid,text,text,text,jsonb) to service_role';

  -- RPC 1b: ensure_mock_correction_drafts (plural, generated path).
  -- Returns the open drafts this mock created or added evidence to.
  execute $ddl$
    create or replace function public.ensure_mock_correction_drafts(
        p_mock_test_id uuid,
        p_user_id      uuid,
        p_drafts       jsonb   -- array of {category, topic?, title, source_questions}
    ) returns setof public.mock_correction_tasks
    language plpgsql
    security definer
    set search_path = public, pg_temp
    as $fn$
    declare
        v_mock   public.mock_tests%rowtype;
        v_draft  jsonb;
        v_cat    text;
        v_topic  text;
        v_title  text;
        v_src_qs jsonb;
    begin
        select * into v_mock
        from public.mock_tests
        where id          = p_mock_test_id
          and user_id     = p_user_id
          and source_type = 'platform_attempt'
        for update;
        if not found then
            raise exception 'platform_attempt mock not found for user'
                using errcode = 'no_data_found';
        end if;

        for v_draft in
            select value from jsonb_array_elements(p_drafts)
        loop
            v_cat    := v_draft ->> 'category';
            v_topic  := v_draft ->> 'topic';
            v_title  := v_draft ->> 'title';
            v_src_qs := coalesce(v_draft -> 'source_questions', '[]'::jsonb);

            if v_topic is not null then
                insert into public.mock_correction_tasks as mct
                    (mock_test_id, user_id, category, topic, title, source_questions, state, metadata, updated_at)
                values
                    (p_mock_test_id, p_user_id, v_cat, v_topic, v_title, v_src_qs, 'drafted',
                     public.mock_correction_append_evidence('{}'::jsonb, p_mock_test_id, v_src_qs), now())
                on conflict (user_id, category, topic)
                    where state = 'drafted' and topic is not null
                do update set
                    source_questions = public.mock_correction_union_questions(mct.source_questions, v_src_qs),
                    metadata         = public.mock_correction_append_evidence(mct.metadata, p_mock_test_id, v_src_qs),
                    updated_at       = now();
            else
                insert into public.mock_correction_tasks as mct
                    (mock_test_id, user_id, category, topic, title, source_questions, state, metadata, updated_at)
                values
                    (p_mock_test_id, p_user_id, v_cat, null, v_title, v_src_qs, 'drafted',
                     public.mock_correction_append_evidence('{}'::jsonb, p_mock_test_id, v_src_qs), now())
                on conflict (user_id, category)
                    where state = 'drafted' and topic is null
                do update set
                    source_questions = public.mock_correction_union_questions(mct.source_questions, v_src_qs),
                    metadata         = public.mock_correction_append_evidence(mct.metadata, p_mock_test_id, v_src_qs),
                    updated_at       = now();
            end if;
        end loop;

        return query
            select *
            from public.mock_correction_tasks
            where user_id = p_user_id
              and state   = 'drafted'
              and (mock_test_id = p_mock_test_id
                   or metadata -> 'evidence' @> jsonb_build_array(
                          jsonb_build_object('mock_test_id', p_mock_test_id)))
            order by created_at;
    end;
    $fn$
  $ddl$;

  execute 'revoke all on function public.ensure_mock_correction_drafts(uuid,uuid,jsonb) from public';
  execute 'revoke execute on function public.ensure_mock_correction_drafts(uuid,uuid,jsonb) from anon';
  execute 'revoke execute on function public.ensure_mock_correction_drafts(uuid,uuid,jsonb) from authenticated';
  execute 'grant execute on function public.ensure_mock_correction_drafts(uuid,uuid,jsonb) to service_role';

  -- RPC 2: replace_manual_mock_correction_drafts (manual path).
  -- A desired key whose open draft belongs to THIS mock keeps the 182
  -- replace semantics (title + source_questions overwritten). A key whose open
  -- draft belongs to ANOTHER mock gets this mock's evidence merged into it
  -- instead of a second row. Obsolete keys: this mock's own drafts are deleted
  -- (as in 182); on another mock's open draft only this mock's evidence entry
  -- is removed. Applied/dismissed rows are never touched.
  execute $ddl$
    create or replace function public.replace_manual_mock_correction_drafts(
        p_mock_test_id uuid,
        p_user_id      uuid,
        p_drafts       jsonb   -- array of {category, topic?, title, source_questions}
    ) returns setof public.mock_correction_tasks
    language plpgsql
    security definer
    set search_path = public, pg_temp
    as $fn$
    declare
        v_mock   public.mock_tests%rowtype;
        v_draft  jsonb;
        v_cat    text;
        v_topic  text;
        v_title  text;
        v_src_qs jsonb;
        v_mock_ev jsonb := jsonb_build_array(jsonb_build_object('mock_test_id', p_mock_test_id));
    begin
        select * into v_mock
        from public.mock_tests
        where id      = p_mock_test_id
          and user_id = p_user_id
        for update;

        if not found then
            raise exception 'mock not found'
                using errcode = 'no_data_found';
        end if;

        if v_mock.source_type = 'platform_attempt' then
            raise exception 'PLATFORM_ATTEMPT_MANUAL_CORRECTION_FORBIDDEN'
                using errcode = 'raise_exception';
        end if;

        if jsonb_array_length(p_drafts) = 0 then
            delete from public.mock_correction_tasks
            where mock_test_id = p_mock_test_id
              and user_id      = p_user_id
              and state        = 'drafted';

            update public.mock_correction_tasks
            set metadata = jsonb_set(
                    metadata, '{evidence}',
                    coalesce((select jsonb_agg(e) from jsonb_array_elements(metadata -> 'evidence') e
                              where (e ->> 'mock_test_id') is distinct from p_mock_test_id::text),
                             '[]'::jsonb)),
                updated_at = now()
            where user_id = p_user_id
              and state   = 'drafted'
              and metadata -> 'evidence' @> v_mock_ev;

            update public.mock_tests
            set review_state = 'reviewed',
                updated_at   = now()
            where id      = p_mock_test_id
              and user_id = p_user_id;

            return;
        end if;

        for v_draft in
            select value from jsonb_array_elements(p_drafts)
        loop
            v_cat    := v_draft ->> 'category';
            v_topic  := v_draft ->> 'topic';
            v_title  := v_draft ->> 'title';
            v_src_qs := coalesce(v_draft -> 'source_questions', '[]'::jsonb);

            if v_topic is not null then
                insert into public.mock_correction_tasks as mct
                    (mock_test_id, user_id, category, topic, title, source_questions, state, metadata, updated_at)
                values
                    (p_mock_test_id, p_user_id, v_cat, v_topic, v_title, v_src_qs, 'drafted',
                     public.mock_correction_append_evidence('{}'::jsonb, p_mock_test_id, v_src_qs), now())
                on conflict (user_id, category, topic)
                    where state = 'drafted' and topic is not null
                do update set
                    title = case when mct.mock_test_id = p_mock_test_id
                                 then excluded.title else mct.title end,
                    source_questions = case when mct.mock_test_id = p_mock_test_id
                                 then excluded.source_questions
                                 else public.mock_correction_union_questions(mct.source_questions, v_src_qs) end,
                    metadata   = public.mock_correction_append_evidence(mct.metadata, p_mock_test_id, v_src_qs),
                    updated_at = now();
            else
                insert into public.mock_correction_tasks as mct
                    (mock_test_id, user_id, category, topic, title, source_questions, state, metadata, updated_at)
                values
                    (p_mock_test_id, p_user_id, v_cat, null, v_title, v_src_qs, 'drafted',
                     public.mock_correction_append_evidence('{}'::jsonb, p_mock_test_id, v_src_qs), now())
                on conflict (user_id, category)
                    where state = 'drafted' and topic is null
                do update set
                    title = case when mct.mock_test_id = p_mock_test_id
                                 then excluded.title else mct.title end,
                    source_questions = case when mct.mock_test_id = p_mock_test_id
                                 then excluded.source_questions
                                 else public.mock_correction_union_questions(mct.source_questions, v_src_qs) end,
                    metadata   = public.mock_correction_append_evidence(mct.metadata, p_mock_test_id, v_src_qs),
                    updated_at = now();
            end if;
        end loop;

        -- Obsolete keys owned by this mock: delete (182 behaviour).
        delete from public.mock_correction_tasks as mct
        where mct.mock_test_id = p_mock_test_id
          and mct.user_id      = p_user_id
          and mct.state        = 'drafted'
          and not exists (
              select 1
              from jsonb_array_elements(p_drafts) as d
              where (d.value ->> 'category') = mct.category
                and (d.value ->> 'topic')    is not distinct from mct.topic
          );

        -- Obsolete keys on another mock's open draft: drop only this mock's evidence.
        update public.mock_correction_tasks as mct
        set metadata = jsonb_set(
                mct.metadata, '{evidence}',
                coalesce((select jsonb_agg(e) from jsonb_array_elements(mct.metadata -> 'evidence') e
                          where (e ->> 'mock_test_id') is distinct from p_mock_test_id::text),
                         '[]'::jsonb)),
            updated_at = now()
        where mct.user_id      = p_user_id
          and mct.state        = 'drafted'
          and mct.mock_test_id <> p_mock_test_id
          and mct.metadata -> 'evidence' @> v_mock_ev
          and not exists (
              select 1
              from jsonb_array_elements(p_drafts) as d
              where (d.value ->> 'category') = mct.category
                and (d.value ->> 'topic')    is not distinct from mct.topic
          );

        update public.mock_tests
        set review_state = 'correction_drafted',
            updated_at   = now()
        where id      = p_mock_test_id
          and user_id = p_user_id;

        return query
            select *
            from public.mock_correction_tasks
            where user_id = p_user_id
              and state   = 'drafted'
              and (mock_test_id = p_mock_test_id
                   or metadata -> 'evidence' @> v_mock_ev)
            order by created_at;
    end;
    $fn$
  $ddl$;

  execute 'revoke all on function public.replace_manual_mock_correction_drafts(uuid,uuid,jsonb) from public';
  execute 'revoke execute on function public.replace_manual_mock_correction_drafts(uuid,uuid,jsonb) from anon';
  execute 'revoke execute on function public.replace_manual_mock_correction_drafts(uuid,uuid,jsonb) from authenticated';
  execute 'grant execute on function public.replace_manual_mock_correction_drafts(uuid,uuid,jsonb) to service_role';

end;
$migration$;

notify pgrst, 'reload schema';

commit;
