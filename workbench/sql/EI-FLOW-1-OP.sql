-- EI-FLOW-1-OP.sql
-- Operator reconciliation pack for the aspirant PYQ Explorer
-- (/app/exam-intelligence/exams/:slug#pyq-explorer).
--
-- READ-ONLY. Every statement is a SELECT. No DML, no DDL, no temp tables.
-- Written against local HEAD 4af2a896fc77d983807efa4013a4839e96819ec8.
-- Companion report: docs/audits/EI-FLOW-1-exam-intelligence-flow.md
--
-- HOW TO RUN
--   Each query is self-contained. The exam is chosen in the `x` CTE at the top
--   of each query; replace 'sebi-grade-a' with 'pfrda-grade-a' or
--   'ifsca-grade-a' to check the other two.
--
-- FIXTURES
--   Fixture exam ids (22222222-… / 33333333-…) are excluded in every `x` CTE
--   by id prefix, in addition to the slug match.
--
-- "SUMMARY PAPER SET"
--   The endpoint counts pyq_papers with trust_status='verified' and drops rows
--   whose metadata marks them thematic or retired
--   (app/backend/app/api/exam_intelligence.py:664-678,
--    app/backend/app/study_os/pyq_practice.py:884-896).
--   The `sp` CTE below reproduces that set.


-- ───────────────────────────────────────────────────────────────────────────
-- Q0. Exam identity (confirms the slug resolves and is not a fixture).
-- exams.id, slug, name, is_active:
--   app/supabase/migrations/030_exam_registry_cycles_phases.sql
-- ───────────────────────────────────────────────────────────────────────────
select e.id, e.slug, e.name, e.is_active
from public.exams e
where e.slug in ('sebi-grade-a', 'pfrda-grade-a', 'ifsca-grade-a')
  and e.id::text not like '22222222-%'
  and e.id::text not like '33333333-%';


-- ───────────────────────────────────────────────────────────────────────────
-- Q1. Header tiles: "Verified papers", "Verified questions", plus the looser
--     paper count used by the Competition tab ("Past papers (N)").
-- pyq_papers (exam_id, trust_status, metadata), pyq_questions (pyq_paper_id,
-- reviewer_status): app/supabase/migrations/032_pyq_question_intelligence.sql
-- ───────────────────────────────────────────────────────────────────────────
with x as (
  select id from public.exams
  where slug = 'sebi-grade-a'
    and id::text not like '22222222-%' and id::text not like '33333333-%'
),
vp as (  -- all verified papers (what "Past papers (N)" counts)
  select p.* from public.pyq_papers p join x on x.id = p.exam_id
  where p.trust_status = 'verified'
),
sp as (  -- summary paper set (what the "Verified papers" tile counts)
  select * from vp
  where coalesce(metadata->>'corpus_half', '') <> 'thematic'
    and coalesce(metadata->>'retired', 'false') <> 'true'
)
select
  (select count(*) from vp)                                   as past_papers_heading,
  (select count(*) from sp)                                   as tile_verified_papers,
  (select count(*) from public.pyq_questions q
     join sp on sp.id = q.pyq_paper_id
    where q.reviewer_status = 'verified')                     as tile_verified_questions,
  (select count(*) from public.pyq_questions q
     join sp on sp.id = q.pyq_paper_id
    where q.reviewer_status <> 'verified')                    as non_verified_questions_on_verified_papers,
  (select count(*) from sp
    where not exists (select 1 from public.pyq_questions q
                      where q.pyq_paper_id = sp.id
                        and q.reviewer_status = 'verified'))  as verified_papers_with_zero_verified_questions;


-- ───────────────────────────────────────────────────────────────────────────
-- Q1b. Question reviewer_status breakdown on the summary paper set
--      (shows what is being held back: pending / needs_correction / rejected).
-- pyq_questions.reviewer_status: migration 032.
-- ───────────────────────────────────────────────────────────────────────────
with x as (
  select id from public.exams
  where slug = 'sebi-grade-a'
    and id::text not like '22222222-%' and id::text not like '33333333-%'
),
sp as (
  select p.id from public.pyq_papers p join x on x.id = p.exam_id
  where p.trust_status = 'verified'
    and coalesce(p.metadata->>'corpus_half', '') <> 'thematic'
    and coalesce(p.metadata->>'retired', 'false') <> 'true'
)
select q.reviewer_status, q.question_type, count(*) as questions
from public.pyq_questions q join sp on sp.id = q.pyq_paper_id
group by 1, 2
order by 1, 2;


-- ───────────────────────────────────────────────────────────────────────────
-- Q2. BY YEAR. Must sum to tile_verified_questions.
-- pyq_papers.year: migration 032.
-- ───────────────────────────────────────────────────────────────────────────
with x as (
  select id from public.exams
  where slug = 'sebi-grade-a'
    and id::text not like '22222222-%' and id::text not like '33333333-%'
),
sp as (
  select p.id, p.year from public.pyq_papers p join x on x.id = p.exam_id
  where p.trust_status = 'verified'
    and coalesce(p.metadata->>'corpus_half', '') <> 'thematic'
    and coalesce(p.metadata->>'retired', 'false') <> 'true'
)
select sp.year,
       count(distinct sp.id) as papers,
       count(q.id)           as questions
from sp
left join public.pyq_questions q
       on q.pyq_paper_id = sp.id and q.reviewer_status = 'verified'
group by sp.year
order by sp.year desc nulls last;


-- ───────────────────────────────────────────────────────────────────────────
-- Q3a. BY PHASE as the page renders it today: one row per exam_phase_id.
--      Expect the repeated "Phase I / Phase II" rows here, one pair per cycle.
-- exam_phases (id, exam_id, exam_cycle_id, phase_name, phase_slug, phase_order),
-- exam_cycles (id, year, cycle_name):
--   app/supabase/migrations/030_exam_registry_cycles_phases.sql
-- pyq_papers.exam_phase_id: migration 032.
-- ───────────────────────────────────────────────────────────────────────────
with x as (
  select id from public.exams
  where slug = 'sebi-grade-a'
    and id::text not like '22222222-%' and id::text not like '33333333-%'
),
sp as (
  select p.id, p.exam_phase_id from public.pyq_papers p join x on x.id = p.exam_id
  where p.trust_status = 'verified'
    and coalesce(p.metadata->>'corpus_half', '') <> 'thematic'
    and coalesce(p.metadata->>'retired', 'false') <> 'true'
)
select ph.id            as exam_phase_id,
       ph.phase_slug,
       ph.phase_name,
       ph.phase_order,
       ph.exam_cycle_id,
       c.year           as cycle_year,
       c.cycle_name,
       count(distinct sp.id) as papers,
       count(q.id)           as questions
from sp
left join public.exam_phases ph on ph.id = sp.exam_phase_id
left join public.exam_cycles c  on c.id = ph.exam_cycle_id
left join public.pyq_questions q
       on q.pyq_paper_id = sp.id and q.reviewer_status = 'verified'
group by ph.id, ph.phase_slug, ph.phase_name, ph.phase_order, ph.exam_cycle_id, c.year, c.cycle_name
order by ph.phase_order nulls last, c.year desc nulls last;


-- ───────────────────────────────────────────────────────────────────────────
-- Q3b. BY PHASE grouped by name / slug: what the chart should show.
--      More than one phase_name per phase_slug means the label needs a rule.
--      The NULL row is questions on papers with no exam_phase_id; the page
--      drops them from BY PHASE (exam_intelligence.py:809).
-- Columns: migrations 030 and 032.
-- ───────────────────────────────────────────────────────────────────────────
with x as (
  select id from public.exams
  where slug = 'sebi-grade-a'
    and id::text not like '22222222-%' and id::text not like '33333333-%'
),
sp as (
  select p.id, p.exam_phase_id from public.pyq_papers p join x on x.id = p.exam_id
  where p.trust_status = 'verified'
    and coalesce(p.metadata->>'corpus_half', '') <> 'thematic'
    and coalesce(p.metadata->>'retired', 'false') <> 'true'
)
select ph.phase_slug,
       array_agg(distinct ph.phase_name)   as phase_names_seen,
       count(distinct ph.id)               as distinct_phase_ids,
       count(distinct sp.id)               as papers,
       count(q.id)                         as questions
from sp
left join public.exam_phases ph on ph.id = sp.exam_phase_id
left join public.pyq_questions q
       on q.pyq_paper_id = sp.id and q.reviewer_status = 'verified'
group by ph.phase_slug
order by min(ph.phase_order) nulls last;


-- ───────────────────────────────────────────────────────────────────────────
-- Q4a. BY SUBJECT, primary tag only, one subject per question: what the page
--      renders. The NULL subject row is the "Untagged" bar. Must sum to
--      tile_verified_questions. The page picks the lowest-id primary tag when
--      a question has several (exam_intelligence.py:738, 782-786).
-- pyq_question_topic_tags (question_id, topic_id, tag_role, reviewer_status):
--   migration 032.
-- topics (id, subject_id), subjects (id, name):
--   app/supabase/migrations/029_exam_intelligence_taxonomy.sql
-- ───────────────────────────────────────────────────────────────────────────
with x as (
  select id from public.exams
  where slug = 'sebi-grade-a'
    and id::text not like '22222222-%' and id::text not like '33333333-%'
),
sp as (
  select p.id from public.pyq_papers p join x on x.id = p.exam_id
  where p.trust_status = 'verified'
    and coalesce(p.metadata->>'corpus_half', '') <> 'thematic'
    and coalesce(p.metadata->>'retired', 'false') <> 'true'
),
vq as (
  select q.id from public.pyq_questions q join sp on sp.id = q.pyq_paper_id
  where q.reviewer_status = 'verified'
),
first_primary as (
  select distinct on (t.question_id) t.question_id, tp.subject_id
  from public.pyq_question_topic_tags t
  join vq on vq.id = t.question_id
  join public.topics tp on tp.id = t.topic_id
  where t.reviewer_status = 'verified'
    and t.tag_role = 'primary'
    and tp.subject_id is not null
  order by t.question_id, t.id
)
select s.name as subject_name, fp.subject_id, count(*) as questions
from vq
left join first_primary fp on fp.question_id = vq.id
left join public.subjects s on s.id = fp.subject_id
group by s.name, fp.subject_id
order by questions desc;


-- ───────────────────────────────────────────────────────────────────────────
-- Q4b. BY SUBJECT counting every verified tag of any role. This is the set the
--      Browse "Subject" filter matches (exam_intelligence.py:446-449, 475).
--      Compare against Q4a: any subject where questions_any_role exceeds the
--      Q4a figure is where the filter and the bar disagree. This does NOT sum
--      to the total (a question appears under every subject it touches).
-- Columns: migrations 029 and 032.
-- ───────────────────────────────────────────────────────────────────────────
with x as (
  select id from public.exams
  where slug = 'sebi-grade-a'
    and id::text not like '22222222-%' and id::text not like '33333333-%'
),
sp as (
  select p.id from public.pyq_papers p join x on x.id = p.exam_id
  where p.trust_status = 'verified'
    and coalesce(p.metadata->>'corpus_half', '') <> 'thematic'
    and coalesce(p.metadata->>'retired', 'false') <> 'true'
),
vq as (
  select q.id from public.pyq_questions q join sp on sp.id = q.pyq_paper_id
  where q.reviewer_status = 'verified'
)
select s.name as subject_name,
       tp.subject_id,
       count(distinct t.question_id)                                          as questions_any_role,
       count(distinct t.question_id) filter (where t.tag_role = 'primary')    as questions_with_primary_here,
       count(*)                                                               as tag_rows
from public.pyq_question_topic_tags t
join vq on vq.id = t.question_id
join public.topics tp on tp.id = t.topic_id
left join public.subjects s on s.id = tp.subject_id
where t.reviewer_status = 'verified'
group by s.name, tp.subject_id
order by questions_any_role desc;


-- ───────────────────────────────────────────────────────────────────────────
-- Q4c. Tagging shape per verified question: how many have 0, 1 or 2+ verified
--      primary tags, and how many 2+ cases span more than one subject
--      (those are assigned arbitrarily by the page, and excluded entirely by
--      verified_pyq_topic_counts — coverage.py:344-349).
-- Columns: migrations 029 and 032.
-- ───────────────────────────────────────────────────────────────────────────
with x as (
  select id from public.exams
  where slug = 'sebi-grade-a'
    and id::text not like '22222222-%' and id::text not like '33333333-%'
),
sp as (
  select p.id from public.pyq_papers p join x on x.id = p.exam_id
  where p.trust_status = 'verified'
    and coalesce(p.metadata->>'corpus_half', '') <> 'thematic'
    and coalesce(p.metadata->>'retired', 'false') <> 'true'
),
vq as (
  select q.id from public.pyq_questions q join sp on sp.id = q.pyq_paper_id
  where q.reviewer_status = 'verified'
),
per_q as (
  select vq.id,
         count(t.id) filter (where t.tag_role = 'primary')                 as primary_tags,
         count(distinct t.topic_id) filter (where t.tag_role = 'primary')  as primary_topics,
         count(distinct tp.subject_id) filter (where t.tag_role = 'primary') as primary_subjects,
         count(t.id) filter (where t.tag_role <> 'primary')                as other_role_tags
  from vq
  left join public.pyq_question_topic_tags t
         on t.question_id = vq.id and t.reviewer_status = 'verified'
  left join public.topics tp on tp.id = t.topic_id
  group by vq.id
)
select
  count(*)                                              as verified_questions,
  count(*) filter (where primary_tags = 0)              as no_primary_tag,
  count(*) filter (where primary_topics = 1)            as exactly_one_primary_topic,
  count(*) filter (where primary_topics >= 2)           as multi_primary_topic,
  count(*) filter (where primary_subjects >= 2)         as multi_primary_across_subjects,
  count(*) filter (where other_role_tags > 0)           as has_non_primary_tags
from per_q;


-- ───────────────────────────────────────────────────────────────────────────
-- Q5. BY DIFFICULTY x paper source_type. Must sum to tile_verified_questions.
--     Any row with source_type='memory_based' and a value above 'medium'
--     breaches the locked rubric; nothing in code prevents it.
--     Non-canonical strings (anything other than easy/medium/hard/NULL) show
--     up as their own row here and as their own bar on the page.
-- pyq_questions.observed_difficulty, pyq_papers.source_type: migration 032.
-- ───────────────────────────────────────────────────────────────────────────
with x as (
  select id from public.exams
  where slug = 'sebi-grade-a'
    and id::text not like '22222222-%' and id::text not like '33333333-%'
),
sp as (
  select p.id, p.source_type from public.pyq_papers p join x on x.id = p.exam_id
  where p.trust_status = 'verified'
    and coalesce(p.metadata->>'corpus_half', '') <> 'thematic'
    and coalesce(p.metadata->>'retired', 'false') <> 'true'
)
select sp.source_type,
       q.observed_difficulty               as observed_difficulty_raw,
       coalesce(q.observed_difficulty, 'unknown') as bar_shown_on_page,
       count(*)                            as questions
from public.pyq_questions q
join sp on sp.id = q.pyq_paper_id
where q.reviewer_status = 'verified'
group by sp.source_type, q.observed_difficulty
order by sp.source_type, q.observed_difficulty nulls last;


-- ───────────────────────────────────────────────────────────────────────────
-- Q5b. The individual memory-based questions marked 'hard' (origin of any
--      'hard' bar on a memory-based exam). Read-only listing for John.
-- Columns: migration 032.
-- ───────────────────────────────────────────────────────────────────────────
with x as (
  select id from public.exams
  where slug = 'sebi-grade-a'
    and id::text not like '22222222-%' and id::text not like '33333333-%'
)
select p.id as paper_id, p.year, p.paper_code, p.source_type,
       q.id as question_id, q.question_number, q.observed_difficulty,
       q.updated_at
from public.pyq_questions q
join public.pyq_papers p on p.id = q.pyq_paper_id
join x on x.id = p.exam_id
where p.trust_status = 'verified'
  and q.reviewer_status = 'verified'
  and p.source_type = 'memory_based'
  and lower(trim(coalesce(q.observed_difficulty, ''))) not in ('', 'easy', 'medium')
order by p.year desc, p.paper_code, q.question_number;


-- ───────────────────────────────────────────────────────────────────────────
-- Q6. Per paper: card label parts, verified question count vs the expected
--     count, and the date field behind "Date n/a".
--     expected_question_count is NOT a column: it is a key in
--     pyq_papers.metadata (jsonb, migration 032), written by the admin
--     Add-Paper modal (AddPyqPaperModal.jsx:207) and read only by the admin
--     workspace (admin_exam_intel_cms.py:1707).
-- pyq_papers (year, paper_date, shift, paper_code, source_type, metadata,
--   exam_phase_id, exam_cycle_id): migration 032.
-- exam_phases.phase_name, total_questions: migration 030.
-- ───────────────────────────────────────────────────────────────────────────
with x as (
  select id from public.exams
  where slug = 'sebi-grade-a'
    and id::text not like '22222222-%' and id::text not like '33333333-%'
)
select p.id                                          as paper_id,
       p.year,
       ph.phase_name,
       ph.phase_slug,
       p.paper_code,
       p.shift,
       p.source_type,
       p.paper_date,
       (p.paper_date is null)                        as shows_date_na,
       p.metadata->>'expected_question_count'        as expected_question_count,
       ph.total_questions                            as phase_total_questions,
       count(q.id) filter (where q.reviewer_status = 'verified')   as verified_questions,
       count(q.id)                                   as all_questions,
       case
         when p.metadata->>'expected_question_count' is null then 'no_expected_count'
         when (p.metadata->>'expected_question_count') !~ '^[0-9]+$' then 'non_numeric_expected_count'
         when count(q.id) filter (where q.reviewer_status = 'verified')
              >= (p.metadata->>'expected_question_count')::int then 'meets_expected'
         else 'below_expected'
       end                                           as completeness,
       coalesce(p.metadata->>'corpus_half', '')      as corpus_half,
       coalesce(p.metadata->>'retired', 'false')     as retired
from public.pyq_papers p
join x on x.id = p.exam_id
left join public.exam_phases ph on ph.id = p.exam_phase_id
left join public.pyq_questions q on q.pyq_paper_id = p.id
where p.trust_status = 'verified'
group by p.id, p.year, ph.phase_name, ph.phase_slug, p.paper_code, p.shift,
         p.source_type, p.paper_date, p.metadata, ph.total_questions
order by p.year desc nulls last, ph.phase_slug, p.paper_code;


-- ───────────────────────────────────────────────────────────────────────────
-- Q6b. Roll-up of Q6: how many verified papers have a NULL paper_date, how
--      many carry an expected count, and how many meet it.
-- Columns: migration 032.
-- ───────────────────────────────────────────────────────────────────────────
with x as (
  select id from public.exams
  where slug = 'sebi-grade-a'
    and id::text not like '22222222-%' and id::text not like '33333333-%'
),
per_paper as (
  select p.id, p.paper_date, p.source_type,
         p.metadata->>'expected_question_count' as expected_txt,
         count(q.id) filter (where q.reviewer_status = 'verified') as verified_questions
  from public.pyq_papers p
  join x on x.id = p.exam_id
  left join public.pyq_questions q on q.pyq_paper_id = p.id
  where p.trust_status = 'verified'
  group by p.id, p.paper_date, p.source_type, p.metadata
)
select source_type,
       count(*)                                         as verified_papers,
       count(*) filter (where paper_date is null)       as paper_date_null,
       count(*) filter (where expected_txt is null)     as expected_count_missing,
       count(*) filter (where expected_txt ~ '^[0-9]+$'
                          and verified_questions >= expected_txt::int) as meets_expected,
       min(verified_questions)                          as min_questions_per_paper,
       round(avg(verified_questions), 1)                as avg_questions_per_paper,
       max(verified_questions)                          as max_questions_per_paper
from per_paper
group by source_type
order by source_type;


-- ───────────────────────────────────────────────────────────────────────────
-- Q7a. "Practice-ready" tile, approximated in SQL, per paper and in total.
--      Reproduces the bank + active-projection predicate
--      (pyq_practice.py:470-482, 503). It does NOT reproduce the final
--      snapshot gate (options + correct option resolved by the loader), so
--      sql_ready >= the page's number; a gap means bank rows that fail the
--      snapshot gate.
-- mock_question_bank (id, exam_id, reviewer_status, question_type):
--   app/supabase/migrations/135_mock_engine_core.sql
-- mock_question_bank.valid_until:
--   app/supabase/migrations/136_mock_question_workflow.sql
-- mock_question_bank.pyq_question_id, pyq_paper_id, pyq_year and
-- pyq_mock_question_projections (pyq_question_id, mock_question_id, sync_status):
--   app/supabase/migrations/183_pyq_mock_projection_bridge.sql
-- ───────────────────────────────────────────────────────────────────────────
with x as (
  select id from public.exams
  where slug = 'sebi-grade-a'
    and id::text not like '22222222-%' and id::text not like '33333333-%'
),
sp as (
  select p.id, p.year, p.paper_code from public.pyq_papers p join x on x.id = p.exam_id
  where p.trust_status = 'verified'
    and coalesce(p.metadata->>'corpus_half', '') <> 'thematic'
    and coalesce(p.metadata->>'retired', 'false') <> 'true'
),
vq as (
  select q.pyq_paper_id, count(*) as verified_questions
  from public.pyq_questions q join sp on sp.id = q.pyq_paper_id
  where q.reviewer_status = 'verified'
  group by q.pyq_paper_id
),
ready as (
  select b.pyq_paper_id, count(*) as sql_ready
  from public.mock_question_bank b
  join x on x.id = b.exam_id
  join sp on sp.id = b.pyq_paper_id
  join public.pyq_mock_question_projections pr
    on pr.mock_question_id = b.id and pr.sync_status = 'active'
  where b.reviewer_status::text in ('verified', 'published', 'live')
    and b.pyq_question_id is not null
    and (b.valid_until is null or b.valid_until > now())
  group by b.pyq_paper_id
)
select sp.id as paper_id, sp.year, sp.paper_code,
       coalesce(vq.verified_questions, 0) as verified_questions,
       coalesce(ready.sql_ready, 0)       as sql_ready,
       coalesce(ready.sql_ready, 0) - coalesce(vq.verified_questions, 0) as ready_minus_verified,
       (coalesce(ready.sql_ready, 0) > 0) as would_have_a_card
from sp
left join vq    on vq.pyq_paper_id = sp.id
left join ready on ready.pyq_paper_id = sp.id
order by sp.year desc nulls last, sp.paper_code;


-- ───────────────────────────────────────────────────────────────────────────
-- Q7b. Why practice-ready can differ from verified questions.
--   not_projected            verified question with no projection row
--   projection_not_active    projection exists but sync_status <> 'active'
--   ready_but_not_verified   bank row counted as ready whose source question
--                            is no longer reviewer_status='verified'
--                            (the readiness count never rechecks this)
-- Columns: migrations 032, 135, 136, 183.
-- ───────────────────────────────────────────────────────────────────────────
with x as (
  select id from public.exams
  where slug = 'sebi-grade-a'
    and id::text not like '22222222-%' and id::text not like '33333333-%'
),
sp as (
  select p.id from public.pyq_papers p join x on x.id = p.exam_id
  where p.trust_status = 'verified'
    and coalesce(p.metadata->>'corpus_half', '') <> 'thematic'
    and coalesce(p.metadata->>'retired', 'false') <> 'true'
)
select
  (select count(*)
     from public.pyq_questions q join sp on sp.id = q.pyq_paper_id
    where q.reviewer_status = 'verified'
      and not exists (select 1 from public.pyq_mock_question_projections pr
                      where pr.pyq_question_id = q.id))            as not_projected,
  (select count(*)
     from public.pyq_questions q join sp on sp.id = q.pyq_paper_id
     join public.pyq_mock_question_projections pr on pr.pyq_question_id = q.id
    where q.reviewer_status = 'verified'
      and pr.sync_status <> 'active')                              as projection_not_active,
  (select count(*)
     from public.mock_question_bank b
     join sp on sp.id = b.pyq_paper_id
     join public.pyq_mock_question_projections pr
       on pr.mock_question_id = b.id and pr.sync_status = 'active'
     join public.pyq_questions q on q.id = b.pyq_question_id
    where b.reviewer_status::text in ('verified', 'published', 'live')
      and (b.valid_until is null or b.valid_until > now())
      and q.reviewer_status <> 'verified')                         as ready_but_not_verified;


-- ───────────────────────────────────────────────────────────────────────────
-- Q7c. Verified questions by question_type on the summary paper set, with how
--      many of each are actively projected. Non-MCQ types are counted under
--      "Verified questions" but can never be practice-ready.
-- pyq_questions.question_type: migration 032. Projection: migration 183.
-- ───────────────────────────────────────────────────────────────────────────
with x as (
  select id from public.exams
  where slug = 'sebi-grade-a'
    and id::text not like '22222222-%' and id::text not like '33333333-%'
),
sp as (
  select p.id from public.pyq_papers p join x on x.id = p.exam_id
  where p.trust_status = 'verified'
    and coalesce(p.metadata->>'corpus_half', '') <> 'thematic'
    and coalesce(p.metadata->>'retired', 'false') <> 'true'
)
select q.question_type,
       count(*)                                              as verified_questions,
       count(pr.pyq_question_id) filter (where pr.sync_status = 'active') as actively_projected
from public.pyq_questions q
join sp on sp.id = q.pyq_paper_id
left join public.pyq_mock_question_projections pr on pr.pyq_question_id = q.id
where q.reviewer_status = 'verified'
group by q.question_type
order by verified_questions desc;


-- ───────────────────────────────────────────────────────────────────────────
-- Q8. Stimuli are not counted as questions. This shows how many verified
--     questions carry a linked stimulus, and how many distinct stimuli exist,
--     so the 402 can be read as questions only.
-- pyq_question_stimuli (question_id, stimulus_id, reviewer_status), pyq_stimuli:
--   app/supabase/migrations/223_pyq_section_stimulus_schema.sql
-- ───────────────────────────────────────────────────────────────────────────
with x as (
  select id from public.exams
  where slug = 'sebi-grade-a'
    and id::text not like '22222222-%' and id::text not like '33333333-%'
),
sp as (
  select p.id from public.pyq_papers p join x on x.id = p.exam_id
  where p.trust_status = 'verified'
    and coalesce(p.metadata->>'corpus_half', '') <> 'thematic'
    and coalesce(p.metadata->>'retired', 'false') <> 'true'
),
vq as (
  select q.id from public.pyq_questions q join sp on sp.id = q.pyq_paper_id
  where q.reviewer_status = 'verified'
)
select
  (select count(*) from vq)                                             as verified_questions,
  count(distinct l.question_id)                                         as questions_with_a_stimulus_link,
  count(distinct l.stimulus_id)                                         as distinct_stimuli_linked,
  count(distinct l.question_id) filter (where l.reviewer_status = 'verified') as questions_with_verified_link
from public.pyq_question_stimuli l
join vq on vq.id = l.question_id;


-- ───────────────────────────────────────────────────────────────────────────
-- Q9. Redesign input: topic x year counts under each subject (primary tag
--     only, questions with more than one primary topic excluded, matching the
--     locked frequency contract in coverage.py:245-349). This is the
--     "years-appeared strip" that no endpoint returns today.
-- Columns: migrations 029 and 032.
-- ───────────────────────────────────────────────────────────────────────────
with x as (
  select id from public.exams
  where slug = 'sebi-grade-a'
    and id::text not like '22222222-%' and id::text not like '33333333-%'
),
sp as (
  select p.id, p.year from public.pyq_papers p join x on x.id = p.exam_id
  where p.trust_status = 'verified'
    and coalesce(p.metadata->>'corpus_half', '') <> 'thematic'
    and coalesce(p.metadata->>'retired', 'false') <> 'true'
),
prim as (
  select t.question_id, t.topic_id, sp.year
  from public.pyq_question_topic_tags t
  join public.pyq_questions q on q.id = t.question_id and q.reviewer_status = 'verified'
  join sp on sp.id = q.pyq_paper_id
  where t.reviewer_status = 'verified' and t.tag_role = 'primary'
),
unambiguous as (
  select question_id from prim group by question_id having count(distinct topic_id) = 1
)
select s.name                                   as subject_name,
       tp.name                                  as topic_name,
       tp.level                                 as topic_level,
       tp.id                                    as topic_id,
       count(distinct prim.question_id)         as questions,
       array_agg(distinct prim.year order by prim.year) as years_appeared
from prim
join unambiguous u on u.question_id = prim.question_id
join public.topics tp on tp.id = prim.topic_id
left join public.subjects s on s.id = tp.subject_id
group by s.name, tp.name, tp.level, tp.id
order by s.name, questions desc;
