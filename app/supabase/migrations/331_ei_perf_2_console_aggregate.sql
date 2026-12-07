-- 331_ei_perf_2_console_aggregate.sql
--
-- EI-PERF-2 — the admin console exam list aggregate in one SQL call.
--
-- work_queue.aggregate(include_details=False) (GET /api/admin/exam-intelligence
-- /console/exams and its summary) read eight child tables in 500-id IN()
-- chunks, 1 000-row pages each, and counted in Python. With the whole catalogue
-- as candidates that is dozens of sequential PostgREST calls per list load.
--
-- exam_intel_console_aggregate(p_exam_ids) returns, in ONE call, one row per
-- distinct non-null id in p_exam_ids (zero counts when the exam has no data;
-- no rows for an empty array) with exactly the six counts the Python path
-- produced, under the same predicates (tests compare them on a shared fixture):
--
--   phase_count            exam_phases rows of the exam
--   locked_coverage_count  exam_topic_coverage rows with reviewer_status='locked'
--   total_pyq_count        pyq_questions on any pyq_papers row of the exam
--   verified_pyq_count     distinct questions with a verified paper, a verified
--                          question and >= 1 verified topic tag (any role)
--   pending_review_count   rows awaiting reviewer action, per table vocabulary:
--                            exam_topic_coverage      pending_review, needs_correction
--                            syllabus_topic_mentions  pending, needs_correction
--                            exam_policy_updates      pending, needs_correction
--                            pyq_questions            pending, needs_correction
--                            pyq_question_topic_tags  pending, needs_correction
--                            pyq_options              pending, needs_correction
--                          (questions/tags/options reached through the exam's
--                          papers, whatever the paper's trust_status)
--   stale_review_count     of those, created_at is null or older than
--                          14 days (work_queue.STALE_REVIEW_DAYS)
--
-- Set-based: every table is read once for the whole id array, no per-exam loop.
-- SECURITY INVOKER (as migration 326): reads only what the caller could read;
-- the backend calls it with the service role. Execute is granted to
-- service_role only. Read-only, additive; no table changes.

BEGIN;

create or replace function public.exam_intel_console_aggregate(p_exam_ids uuid[])
returns table (
  exam_id uuid,
  phase_count integer,
  locked_coverage_count integer,
  total_pyq_count integer,
  verified_pyq_count integer,
  pending_review_count integer,
  stale_review_count integer
)
language sql
stable
security invoker
set search_path = public
as $fn$
  with ids as (
    select distinct u.id
    from unnest(coalesce(p_exam_ids, '{}'::uuid[])) as u(id)
    where u.id is not null
  ),
  phases as (
    select ph.exam_id, count(*) as n
    from public.exam_phases ph
    join ids on ids.id = ph.exam_id
    group by ph.exam_id
  ),
  locked_cov as (
    select c.exam_id, count(*) as n
    from public.exam_topic_coverage c
    join ids on ids.id = c.exam_id
    where c.reviewer_status = 'locked'
    group by c.exam_id
  ),
  papers as (
    select p.id, p.exam_id, p.trust_status
    from public.pyq_papers p
    join ids on ids.id = p.exam_id
  ),
  questions as (
    select q.id, p.exam_id, q.reviewer_status, q.created_at,
           (p.trust_status = 'verified' and q.reviewer_status = 'verified') as gates_1_2
    from public.pyq_questions q
    join papers p on p.id = q.pyq_paper_id
  ),
  pyq as (
    select q.exam_id,
           count(*) as total,
           count(*) filter (
             where q.gates_1_2
               and exists (
                 select 1 from public.pyq_question_topic_tags t
                 where t.question_id = q.id and t.reviewer_status = 'verified'
               )
           ) as verified
    from questions q
    group by q.exam_id
  ),
  pending_rows as (
    select c.exam_id, c.created_at
    from public.exam_topic_coverage c
    join ids on ids.id = c.exam_id
    where c.reviewer_status in ('pending_review', 'needs_correction')
    union all
    select s.exam_id, s.created_at
    from public.syllabus_topic_mentions s
    join ids on ids.id = s.exam_id
    where s.reviewer_status in ('pending', 'needs_correction')
    union all
    select u.exam_id, u.created_at
    from public.exam_policy_updates u
    join ids on ids.id = u.exam_id
    where u.reviewer_status in ('pending', 'needs_correction')
    union all
    select q.exam_id, q.created_at
    from questions q
    where q.reviewer_status in ('pending', 'needs_correction')
    union all
    select q.exam_id, t.created_at
    from public.pyq_question_topic_tags t
    join questions q on q.id = t.question_id
    where t.reviewer_status in ('pending', 'needs_correction')
    union all
    select q.exam_id, o.created_at
    from public.pyq_options o
    join questions q on q.id = o.question_id
    where o.reviewer_status in ('pending', 'needs_correction')
  ),
  pending as (
    select r.exam_id,
           count(*) as n,
           count(*) filter (
             where r.created_at is null or r.created_at < now() - interval '14 days'
           ) as stale
    from pending_rows r
    group by r.exam_id
  )
  select ids.id,
         coalesce(phases.n, 0)::integer,
         coalesce(locked_cov.n, 0)::integer,
         coalesce(pyq.total, 0)::integer,
         coalesce(pyq.verified, 0)::integer,
         coalesce(pending.n, 0)::integer,
         coalesce(pending.stale, 0)::integer
  from ids
  left join phases on phases.exam_id = ids.id
  left join locked_cov on locked_cov.exam_id = ids.id
  left join pyq on pyq.exam_id = ids.id
  left join pending on pending.exam_id = ids.id
  order by ids.id;
$fn$;

revoke all on function public.exam_intel_console_aggregate(uuid[]) from public, anon, authenticated;
grant execute on function public.exam_intel_console_aggregate(uuid[]) to service_role;

COMMIT;
