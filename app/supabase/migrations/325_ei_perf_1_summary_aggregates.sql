-- 325_ei_perf_1_summary_aggregates.sql
--
-- EI-PERF-1 — database-side aggregates for GET /api/exam-intelligence/exams/{slug}.
--
-- The summary built its PYQ numbers row by row in Python: every verified
-- question and every verified primary tag of the exam crossed the wire in
-- 1 000-row pages, in IN() chunks of 250 ids, three times over (topic counts,
-- paper list, difficulty heatmap). For an exam with ~10k verified questions
-- that is ~180 sequential PostgREST calls (39 s for upsc-cse on prod).
--
-- Each function below returns, in ONE call, what one of those Python helpers
-- computed, with the same rules (tests compare them on a shared fixture):
--
--   exam_intel_locked_coverage_count   rows of locked coverage whose topic is
--                                      present and not inactive and whose
--                                      subject is not inactive
--                                      (coverage.locked_topic_coverage_summary)
--   exam_intel_pyq_topic_counts        {topic_id: n} from verified primary tags
--                                      of verified questions on verified papers;
--                                      a question with primary tags on two topics
--                                      counts nowhere
--                                      (coverage.verified_pyq_topic_counts)
--   exam_intel_learner_paper_rows      verified papers with >= 1 verified
--                                      question, their phase, and the most
--                                      common subject of their questions
--                                      (pyq_papers.verified_pyq_papers; the
--                                      thematic/retired filter stays in Python)
--   exam_intel_difficulty_cells        (subject, raw observed_difficulty) counts
--                                      by each question's lowest-id verified
--                                      primary tag, plus the verified question
--                                      total (pyq_papers.difficulty_heatmap;
--                                      difficulty bucketing stays in Python)
--
-- All return one jsonb value, so PostgREST's db-max-rows cap never applies.
-- SECURITY INVOKER: they read only what the caller could read; the backend
-- calls them with the service role. Execute is granted to service_role only.
-- Read-only, additive; no table changes.

BEGIN;

-- ── Locked coverage rows that survive the topic/subject activity filter ─────
create or replace function public.exam_intel_locked_coverage_count(p_exam_id uuid)
returns integer
language sql
stable
security invoker
set search_path = public
as $fn$
  select count(*)::integer
  from public.exam_topic_coverage c
  join public.topics t on t.id = c.topic_id
  left join public.subjects s on s.id = t.subject_id
  where c.exam_id = p_exam_id
    and c.reviewer_status = 'locked'
    and t.is_active is distinct from false
    and s.is_active is distinct from false;
$fn$;

-- ── Verified primary-tag PYQ frequency per topic ────────────────────────────
create or replace function public.exam_intel_pyq_topic_counts(p_exam_id uuid)
returns jsonb
language sql
stable
security invoker
set search_path = public
as $fn$
  with per_question as (
    select t.question_id,
           min(t.topic_id::text) as topic_id,
           count(distinct t.topic_id) as n_topics
    from public.pyq_papers p
    join public.pyq_questions q
      on q.pyq_paper_id = p.id and q.reviewer_status = 'verified'
    join public.pyq_question_topic_tags t
      on t.question_id = q.id
     and t.reviewer_status = 'verified'
     and t.tag_role = 'primary'
    where p.exam_id = p_exam_id
      and p.trust_status = 'verified'
      and t.topic_id is not null
    group by t.question_id
  ),
  counts as (
    select topic_id, count(*)::integer as n
    from per_question
    where n_topics = 1
    group by topic_id
  )
  select jsonb_build_object(
    'counts', coalesce((select jsonb_object_agg(topic_id, n) from counts), '{}'::jsonb),
    'ambiguous', (select count(*)::integer from per_question where n_topics > 1)
  );
$fn$;

-- ── Learner paper rows (before the thematic/retired filter) ─────────────────
create or replace function public.exam_intel_learner_paper_rows(p_exam_id uuid)
returns jsonb
language sql
stable
security invoker
set search_path = public
as $fn$
  with papers as (
    select p.*
    from public.pyq_papers p
    where p.exam_id = p_exam_id
      and p.trust_status = 'verified'
      and exists (
        select 1 from public.pyq_questions q
        where q.pyq_paper_id = p.id and q.reviewer_status = 'verified'
      )
  ),
  questions as (
    select q.id, q.pyq_paper_id
    from public.pyq_questions q
    join papers p on p.id = q.pyq_paper_id
    where q.reviewer_status = 'verified'
  ),
  single_topic as (  -- the question's one verified primary topic (L3)
    select t.question_id, min(t.topic_id::text)::uuid as topic_id
    from public.pyq_question_topic_tags t
    join questions q on q.id = t.question_id
    where t.reviewer_status = 'verified'
      and t.tag_role = 'primary'
      and t.topic_id is not null
    group by t.question_id
    having count(distinct t.topic_id) = 1
  ),
  tally as (
    select q.pyq_paper_id, tp.subject_id, count(*) as n
    from questions q
    join single_topic st on st.question_id = q.id
    join public.topics tp on tp.id = st.topic_id
    join public.subjects s on s.id = tp.subject_id
    where coalesce(s.name, '') <> ''
    group by q.pyq_paper_id, tp.subject_id
  ),
  dominant as (
    select distinct on (pyq_paper_id) pyq_paper_id, subject_id
    from tally
    order by pyq_paper_id, n desc, subject_id::text
  )
  select coalesce(jsonb_agg(jsonb_build_object(
           'id', p.id,
           'year', p.year,
           'paper_date', p.paper_date,
           'shift', p.shift,
           'paper_code', p.paper_code,
           'source_url', p.source_url,
           'source_type', p.source_type,
           'exam_phase_id', p.exam_phase_id,
           'metadata', p.metadata,
           'phase_name', ph.phase_name,
           'phase_slug', ph.phase_slug,
           'subject_name', s.name
         ) order by p.id), '[]'::jsonb)
  from papers p
  left join public.exam_phases ph on ph.id = p.exam_phase_id
  left join dominant d on d.pyq_paper_id = p.id
  left join public.subjects s on s.id = d.subject_id;
$fn$;

-- ── Subject x raw-difficulty cells for the heatmap ──────────────────────────
-- first_chunk / first_question reproduce the order in which the Python helper
-- first met each subject (papers by id in chunks of 250, then questions by
-- id), which decides the order of subjects whose totals tie.
create or replace function public.exam_intel_difficulty_cells(p_exam_id uuid)
returns jsonb
language sql
stable
security invoker
set search_path = public
as $fn$
  with papers as (
    select p.id, ((row_number() over (order by p.id)) - 1) / 250 as chunk
    from public.pyq_papers p
    where p.exam_id = p_exam_id and p.trust_status = 'verified'
  ),
  questions as (
    select q.id, q.observed_difficulty, p.chunk
    from public.pyq_questions q
    join papers p on p.id = q.pyq_paper_id
    where q.reviewer_status = 'verified'
  ),
  first_tag as (  -- the question's lowest-id verified primary tag
    select distinct on (t.question_id) t.question_id, t.topic_id
    from public.pyq_question_topic_tags t
    join questions q on q.id = t.question_id
    where t.reviewer_status = 'verified'
      and t.tag_role = 'primary'
      and t.topic_id is not null
    order by t.question_id, t.id
  ),
  counted as (
    select q.id, q.chunk, q.observed_difficulty, s.id as subject_id, s.name, s.slug
    from questions q
    join first_tag ft on ft.question_id = q.id
    join public.topics tp on tp.id = ft.topic_id and tp.is_active is distinct from false
    join public.subjects s on s.id = tp.subject_id and s.is_active is distinct from false
  ),
  first_seen as (
    select distinct on (subject_id) subject_id, chunk, id::text as question_id
    from counted
    order by subject_id, chunk, id
  ),
  cells as (
    select c.subject_id, c.name, c.slug, c.observed_difficulty, count(*)::integer as n
    from counted c
    group by c.subject_id, c.name, c.slug, c.observed_difficulty
  )
  select jsonb_build_object(
    'verified_question_count', (select count(*)::integer from questions),
    'cells', coalesce((
      select jsonb_agg(jsonb_build_object(
               'subject_id', c.subject_id,
               'subject_name', c.name,
               'subject_slug', c.slug,
               'observed_difficulty', c.observed_difficulty,
               'n', c.n,
               'first_chunk', f.chunk,
               'first_question_id', f.question_id
             ) order by c.subject_id, c.observed_difficulty)
      from cells c join first_seen f on f.subject_id = c.subject_id
    ), '[]'::jsonb)
  );
$fn$;

revoke all on function public.exam_intel_locked_coverage_count(uuid) from public, anon, authenticated;
revoke all on function public.exam_intel_pyq_topic_counts(uuid) from public, anon, authenticated;
revoke all on function public.exam_intel_learner_paper_rows(uuid) from public, anon, authenticated;
revoke all on function public.exam_intel_difficulty_cells(uuid) from public, anon, authenticated;
grant execute on function public.exam_intel_locked_coverage_count(uuid) to service_role;
grant execute on function public.exam_intel_pyq_topic_counts(uuid) to service_role;
grant execute on function public.exam_intel_learner_paper_rows(uuid) to service_role;
grant execute on function public.exam_intel_difficulty_cells(uuid) to service_role;

COMMIT;
