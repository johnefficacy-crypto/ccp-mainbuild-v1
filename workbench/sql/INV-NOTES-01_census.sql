-- INV-NOTES-01 -- adaptive note views census. READ-ONLY. NOT EXECUTED BY AUTHOR.
-- HEAD at authoring: 017af510963a383a1a1e3ed544108397dd49c743   Date: 2026-12-08
-- Report: docs/audits/INV-NOTES-01_adaptive_note_views.md
--
-- Paste into the Supabase SQL editor or psql over the Session pooler. The whole file runs
-- inside one READ ONLY transaction and ends in ROLLBACK. SELECT only: no DDL, no DML, no
-- temp tables, no SET. Idempotent. Every SELECT is independent; run them one at a time if
-- the editor shows only the last result. Grouped by report question number.
--
-- Column provenance (verified against app/supabase/migrations at the HEAD above):
--   public.content_cards            content_type, card_subtype, reviewer_status, is_active, topic_id,
--                                   microtopic_id, updated_at                    291:89-131,149-150
--   public.content_card_links       card_id, question_id, stimulus_id, relevance, reviewer_status
--                                                                                292:79-99
--   public.mock_question_bank       source_kind (161), metadata jsonb (309:32-33), pyq_question_id,
--                                   topic_id, microtopic_id, exam_id
--   public.mock_correction_tasks    category, state, topic (text), source_questions jsonb
--                                                                                063:29-54
--   public.revision_items           user_id, source_kind, source_id, status, scheduled_for
--                                                                                093:7-27
--   public.flashcards               user_id, due_at, is_suspended                091:20-37
--   public.mistake_entries          user_id, source_kind, status                 092:5-30
--   public.study_tasks              task_type (017:17, no CHECK), status, source (289),
--                                   launch_type, launch_entity_id, launch_context (205:793-796),
--                                   planned_minutes, duration_mins (017:18-19)
--   public.profiles                 target_exam text (uuid as text)              009:19
--   public.aspirant_preferences     user_id, target_exams text[]                 002:25
--   public.exam_cycles              exam_id, exam_start, exam_end, reviewer_status
--                                                                                030:31-48, 261:51-56
--   public.exam_phases              exam_id, exam_cycle_id, phase_start, phase_end
--                                                                                030:50-58, 165:11-12

begin transaction read only;

-- ═══ Q1  content_cards shape ════════════════════════════════════════════════

-- Q1a  counts by content_type x is_active x reviewer_status
select content_type, is_active, reviewer_status, count(*) as n
from public.content_cards
group by 1, 2, 3
order by 1, 2, 3;

-- Q1b  card_subtype per content_type (a topic_note type would need its own subtype value)
select content_type, card_subtype, count(*) as n
from public.content_cards
group by 1, 2
order by 1, 2;

-- Q1c  scope shape: topic vs microtopic vs both
select content_type,
       count(*) filter (where topic_id is not null and microtopic_id is null) as topic_only,
       count(*) filter (where topic_id is null and microtopic_id is not null) as micro_only,
       count(*) filter (where topic_id is not null and microtopic_id is not null) as both_set
from public.content_cards
group by 1
order by 1;

-- Q1d  confirm no body-like column exists today (expect zero rows for body/body_schema)
select column_name, data_type
from information_schema.columns
where table_schema = 'public' and table_name = 'content_cards'
order by ordinal_position;

-- Q1e  live is_active default (report G3: expected 'true')
select column_name, column_default
from information_schema.columns
where table_schema = 'public' and table_name = 'content_cards' and column_name = 'is_active';

-- ═══ Q2  question -> card links, authored envelope, correction drafts ══════

-- Q2a  content_card_links by target kind x link status x card type
select c.content_type,
       case when l.question_id is not null then 'question' else 'stimulus' end as target,
       l.reviewer_status, l.relevance, count(*) as n
from public.content_card_links l
join public.content_cards c on c.id = l.card_id
group by 1, 2, 3, 4
order by 1, 2, 3, 4;

-- Q2b  linked questions by bank provenance (authored vs projected PYQ)
select coalesce(q.source_kind, '(null)') as source_kind,
       (q.pyq_question_id is not null) as is_pyq_projection,
       count(distinct l.question_id) as linked_questions
from public.content_card_links l
join public.mock_question_bank q on q.id = l.question_id
group by 1, 2
order by 1, 2;

-- Q2c  authored-question envelope: metadata key census
select k.key, count(*) as rows_with_key
from public.mock_question_bank q
cross join lateral jsonb_object_keys(q.metadata) as k(key)
where q.source_kind = 'authored'
group by 1
order by 2 desc, 1;

-- Q2d  authored rows overall: with/without metadata, topic vs microtopic scope
select count(*) as authored_rows,
       count(*) filter (where q.metadata = '{}'::jsonb) as empty_metadata,
       count(*) filter (where q.microtopic_id is not null) as with_microtopic,
       count(*) filter (where q.topic_id is not null) as with_topic
from public.mock_question_bank q
where q.source_kind = 'authored';

-- Q2e  correction drafts by category x state
select category, state, count(*) as n,
       count(*) filter (where topic is null) as null_topic,
       sum(jsonb_array_length(source_questions)) as source_question_refs
from public.mock_correction_tasks
group by 1, 2
order by 1, 2;

-- ═══ Q3  recall stores and client write policies ═══════════════════════════

-- Q3a  revision_items by source_kind x status
select source_kind, status, count(*) as n, count(distinct user_id) as users
from public.revision_items
group by 1, 2
order by 1, 2;

-- Q3b  duplicate scheduled rows (LPC-1 L-09; must be zero before a unique index lands)
select count(*) as duplicate_groups, coalesce(sum(n - 1), 0) as surplus_rows
from (
  select user_id, source_kind, source_id, count(*) as n
  from public.revision_items
  where status = 'scheduled'
  group by 1, 2, 3
  having count(*) > 1
) d;

-- Q3c  flashcards / mistake_entries volume
select 'flashcards' as tbl, count(*) as n, count(distinct user_id) as users,
       count(*) filter (where not is_suspended and due_at <= now()) as due_now
from public.flashcards
union all
select 'mistake_entries', count(*), count(distinct user_id), null
from public.mistake_entries;

select source_kind, status, count(*) as n
from public.mistake_entries
group by 1, 2
order by 1, 2;

-- Q3d  live policies on mastery + recall tables (report G7 / N4-j)
select tablename, policyname, cmd, roles, permissive
from pg_policies
where schemaname = 'public'
  and tablename in ('user_topic_mastery', 'user_topic_mastery_audit',
                    'revision_items', 'flashcards', 'mistake_entries',
                    'content_cards', 'content_card_links')
order by tablename, policyname;

-- Q3e  live table grants to client roles on the same tables
select table_name, grantee, string_agg(privilege_type, ',' order by privilege_type) as privileges
from information_schema.role_table_grants
where table_schema = 'public'
  and grantee in ('anon', 'authenticated')
  and table_name in ('user_topic_mastery', 'user_topic_mastery_audit',
                     'revision_items', 'flashcards', 'mistake_entries',
                     'content_cards', 'content_card_links')
group by 1, 2
order by 1, 2;

-- ═══ Q4  planner task types ════════════════════════════════════════════════

-- Q4a  distinct task_type x source x status
select coalesce(task_type, '(null)') as task_type, source, status, count(*) as n
from public.study_tasks
group by 1, 2, 3
order by 1, 2, 3;

-- Q4b  launch_type usage and launch_context keys
select coalesce(launch_type, '(null)') as launch_type, count(*) as n,
       count(*) filter (where launch_context is not null) as with_context
from public.study_tasks
group by 1
order by 2 desc;

select launch_type, k.key, count(*) as n
from public.study_tasks t
cross join lateral jsonb_object_keys(
  case when jsonb_typeof(t.launch_context) = 'object' then t.launch_context else '{}'::jsonb end
) as k(key)
group by 1, 2
order by 1, 2;

-- Q4c  duration columns in use
select count(*) filter (where planned_minutes is not null) as with_planned_minutes,
       count(*) filter (where duration_mins is not null) as with_duration_mins,
       count(*) filter (where planned_minutes is null and duration_mins is null) as with_neither
from public.study_tasks;

-- ═══ Q5  read tracking ══════════════════════════════════════════════════════

-- Q5a  confirm no per-user content read table exists (expect zero rows)
select table_name
from information_schema.tables
where table_schema = 'public'
  and (table_name ilike '%read%' or table_name ilike '%view%' or table_name ilike '%progress%')
order by 1;

-- Q5b  user_events usage (nearest telemetry table)
select event_name, count(*) as n
from public.user_events
group by 1
order by 2 desc;

-- ═══ Q6  PYQ heat source (presence only; content is read by pyq-summary) ═══

-- Q6a  aggregate RPC present (migration 326)
select p.proname, pg_get_function_identity_arguments(p.oid) as args
from pg_proc p
join pg_namespace n on n.oid = p.pronamespace
where n.nspname = 'public' and p.proname = 'exam_intel_pyq_topic_counts';

-- ═══ Q7  exam dates per tracked / target exam ══════════════════════════════

-- Q7a  per target exam (profiles.target_exam): users, verified future cycle, phase dates
with targets as (
  select e.id as exam_id, e.slug, count(*) as users
  from public.profiles p
  join public.exams e on e.id::text = p.target_exam
  group by 1, 2
)
select t.slug, t.users,
       count(c.id) filter (where c.reviewer_status = 'verified') as verified_cycles,
       min(c.exam_start) filter (where c.reviewer_status = 'verified'
                                   and c.exam_start >= current_date) as next_verified_exam_start,
       (select count(*) from public.exam_phases ph
         where ph.exam_id = t.exam_id and ph.phase_start is not null) as phases_with_start,
       (select min(ph.phase_start) from public.exam_phases ph
         where ph.exam_id = t.exam_id and ph.phase_start >= current_date) as next_phase_start
from targets t
left join public.exam_cycles c on c.exam_id = t.exam_id
group by t.exam_id, t.slug, t.users
order by t.users desc;

-- Q7b  tracked exams (aspirant_preferences.target_exams, matched by id or slug)
with tracked as (
  select distinct ap.user_id, x.val
  from public.aspirant_preferences ap
  cross join lateral unnest(coalesce(ap.target_exams, '{}'::text[])) as x(val)
)
select e.slug,
       count(distinct tr.user_id) as tracking_users,
       bool_or(c.reviewer_status = 'verified' and c.exam_start >= current_date) as has_verified_future_exam_start
from tracked tr
join public.exams e on e.id::text = tr.val or e.slug = tr.val
left join public.exam_cycles c on c.exam_id = e.id
group by e.slug
order by 2 desc;

-- Q7c  tracked values that match no exam (unresolvable targets)
select x.val, count(*) as n
from public.aspirant_preferences ap
cross join lateral unnest(coalesce(ap.target_exams, '{}'::text[])) as x(val)
where not exists (select 1 from public.exams e where e.id::text = x.val or e.slug = x.val)
group by 1
order by 2 desc;

rollback;
