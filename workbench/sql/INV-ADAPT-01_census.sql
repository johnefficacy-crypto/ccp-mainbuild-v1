-- INV-ADAPT-01 — adaptive mock readiness census (READ ONLY).
--
-- Companion to docs/audits/INV-ADAPT-01_adaptive_mock.md. Authored, NOT executed
-- against any Supabase database. Paste into the Supabase SQL editor as one
-- script; it opens a READ ONLY transaction and rolls back. No temp tables, no
-- writes, no functions created. EXPLAIN in block H is plain EXPLAIN (no ANALYZE).
--
-- Column names verified against migrations at HEAD e73be03:
--   mock_question_bank       135:58-78, 136:130-132 (is_current, valid_until),
--                            158:34 (is_current_based), 161:41 (source_kind),
--                            183:41-47 (pyq_question_id), 309:33 (metadata)
--   mock_attempts            135:93-108, 175:16-41 (generated_blueprint_id)
--   mock_attempt_responses   135:116-129
--   mock_generated_blueprints 174:34-61, source CHECK 231:23-31
--   exam_phases / sections   030 (exam_phases, exam_phase_sections:78-91,
--                            exam_topic_coverage:96-116)
--   exam_phase_section_subjects 327:48-54
--   pyq_questions            032:45-61 (observed_difficulty, expected_solve_time_sec)
--   pyq_mock_question_projections 183:78 (sync_status)
--   user_trap_drill_attempts 106:9-18
--   user_topic_mastery 033:36-65, user_topic_mastery_audit / mock_mastery_shadow 144
--   user_topic_error_patterns 033, mock_correction_tasks 063:29-41
--
-- POOL PREDICATE (mirrors mock_blueprint_selection._exam_base_pool +
-- diagnostics.authored_pool_rows):
--   reviewer_status = 'published' (generated_mock_attempt._SELECTABLE_STATUSES),
--   question_type = 'mcq', source_type null or <> 'e2e_fixture',
--   not is_current / is_current_based, valid_until null or in the future,
--   pyq-derived rows only with an 'active' projection.
--   Exam-owned rows: exam_id = the exam.
--   Authored rows: source_kind='authored', pyq_question_id null, exam_id null,
--   primary topic (microtopic_id else topic_id) eligible: topic.metadata has
--   'exams' -> the exam's key is in it; else the topic's subject is one of the
--   BODY_AGNOSTIC_SUBJECTS. Tier: same tier (or untiered) vs fallback tier.
--   APPROXIMATION: the key / tier / agnostic maps are copied from
--   app/backend/app/exam_intelligence/authored_scope.py:80-127 into VALUES below.
--   If that file changes, update the VALUES.

BEGIN TRANSACTION READ ONLY;

-- ── Shared: the exams this census looks at ──────────────────────────────────
-- (slug, authored topic key, tier). UPSC CSE has no key/tier entry.
-- Re-used by every block through a repeated CTE (no temp tables in READ ONLY).

-- ═══ A. Phase / section inventory (Q5 scaffold) ════════════════════════════
-- One row per section of every phase of the target exams, with the cycle so the
-- operator can keep only the current cycle (work_queue.select_current_cycle).
with target_exams(slug) as (values
  ('national-ssc-combined-graduate-level-cgl'), ('upsc-cse'), ('pfrda-grade-a'),
  ('ifsca-grade-a'), ('national-nabard-grade-a'), ('sebi-grade-a')
)
select e.slug                         as exam_slug,
       e.is_active                    as exam_active,
       c.cycle_name, c.status         as cycle_status, c.year,
       p.id                           as exam_phase_id,
       p.phase_slug, p.phase_name, p.duration_mins as phase_duration_mins,
       s.id                           as section_id,
       s.section_label, s.sort_order, s.question_count, s.duration_mins,
       coalesce(s.metadata->>'answer_mode', p.metadata->>'answer_mode') as answer_mode,
       -- ≈ short-mock draw (exact largest-remainder targets are in the audit doc)
       greatest(1, round(coalesce(s.question_count, 0) * 0.25))::int as approx_short_draw
from target_exams t
join public.exams e on e.slug = t.slug
join public.exam_phases p on p.exam_id = e.id
left join public.exam_cycles c on c.id = p.exam_cycle_id
join public.exam_phase_sections s on s.exam_phase_id = p.id
order by e.slug, c.year desc nulls last, p.phase_order, s.sort_order;

-- ═══ B. Pool depth per exam / phase / section / topic (Q5) ═════════════════
-- usable_same_tier / usable_other_tier per (section, macro topic) and per
-- (section, microtopic). flag_lt_3x_short = per-topic same-tier pool below 3×
-- the section's approximate short draw.
with target_exams(slug, topic_key, tier) as (values
  ('national-ssc-combined-graduate-level-cgl', null::text, 'foundation'),
  ('upsc-cse',                                 null::text, null::text),
  ('pfrda-grade-a',                            'pfrda',    'officer'),
  ('ifsca-grade-a',                            'ifsca',    'officer'),
  ('national-nabard-grade-a',                  null::text, 'officer'),
  ('sebi-grade-a',                             'sebi',     'officer')
),
body_agnostic(subject_slug) as (values
  ('quantitative-aptitude'), ('general-intelligence-reasoning'),
  ('english-language'), ('general-knowledge')
),
active_proj as (
  select distinct mock_question_id
  from public.pyq_mock_question_projections
  where sync_status = 'active'
),
base as (  -- predicate shared by exam-owned and authored rows
  select q.*
  from public.mock_question_bank q
  where q.reviewer_status::text = 'published'
    and q.question_type::text = 'mcq'
    and (q.source_type is null or q.source_type <> 'e2e_fixture')
    and not coalesce(q.is_current, false)
    and not coalesce(q.is_current_based, false)
    and (q.valid_until is null or q.valid_until > now())
    and (q.pyq_question_id is null or q.id in (select mock_question_id from active_proj))
),
pool as (
  -- exam-owned rows
  select e.id as exam_id, q.id, q.subject_id, q.topic_id, q.microtopic_id,
         q.difficulty, q.source_kind, false as other_tier
  from target_exams t
  join public.exams e on e.slug = t.slug
  join base q on q.exam_id = e.id
  union all
  -- multi-exam authored rows (REG-CORPUS-02 / TIER-1)
  select e.id, q.id, q.subject_id, q.topic_id, q.microtopic_id,
         q.difficulty, q.source_kind,
         (t.tier = 'officer' and q.metadata->>'exam_tier' = 'foundation') as other_tier
  from target_exams t
  join public.exams e on e.slug = t.slug
  join base q on q.exam_id is null
             and q.source_kind = 'authored'
             and q.pyq_question_id is null
  join public.topics tp on tp.id = coalesce(q.microtopic_id, q.topic_id)
  join public.subjects sj on sj.id = tp.subject_id
  where (
          (tp.metadata ? 'exams' and t.topic_key is not null
             and tp.metadata->'exams' ? t.topic_key)
       or (not (tp.metadata ? 'exams')
             and sj.slug in (select subject_slug from body_agnostic))
        )
    and (   q.metadata->>'exam_tier' is null
         or t.tier is null
         or q.metadata->>'exam_tier' = t.tier
         or (t.tier = 'officer' and q.metadata->>'exam_tier' = 'foundation'))
),
sections as (
  select e.id as exam_id, e.slug as exam_slug, p.id as exam_phase_id, p.phase_slug,
         s.id as section_id, s.section_label, s.question_count,
         greatest(1, round(coalesce(s.question_count, 0) * 0.25))::int as approx_short_draw,
         coalesce(s.metadata->>'answer_mode', p.metadata->>'answer_mode') as answer_mode
  from target_exams t
  join public.exams e on e.slug = t.slug
  join public.exam_phases p on p.exam_id = e.id
  join public.exam_phase_sections s on s.exam_phase_id = p.id
),
section_subjects as (  -- mapping rows, else the section's own subject
  select s.section_id, coalesce(m.subject_id, eps.subject_id) as subject_id
  from sections s
  join public.exam_phase_sections eps on eps.id = s.section_id
  left join public.exam_phase_section_subjects m on m.section_id = s.section_id
),
section_pool as (
  select s.*, pl.id as question_id, pl.topic_id, pl.microtopic_id, pl.other_tier
  from sections s
  join section_subjects ss on ss.section_id = s.section_id
  join pool pl on pl.exam_id = s.exam_id and pl.subject_id = ss.subject_id
)
select sp.exam_slug, sp.phase_slug, sp.section_label, sp.answer_mode,
       sp.question_count, sp.approx_short_draw,
       'topic' as level, sp.topic_id as node_id, tp.name as node_name,
       count(*) filter (where not sp.other_tier) as usable_same_tier,
       count(*) filter (where sp.other_tier)     as usable_other_tier,
       count(*) filter (where not sp.other_tier) < 3 * sp.approx_short_draw as flag_lt_3x_short
from section_pool sp
left join public.topics tp on tp.id = sp.topic_id
group by 1,2,3,4,5,6,7,8,9
union all
select sp.exam_slug, sp.phase_slug, sp.section_label, sp.answer_mode,
       sp.question_count, sp.approx_short_draw,
       'microtopic', sp.microtopic_id, tp.name,
       count(*) filter (where not sp.other_tier),
       count(*) filter (where sp.other_tier),
       count(*) filter (where not sp.other_tier) < 3 * sp.approx_short_draw
from section_pool sp
left join public.topics tp on tp.id = sp.microtopic_id
where sp.microtopic_id is not null
group by 1,2,3,4,5,6,7,8,9
order by 1, 2, 3, 7, 10;

-- ═══ C. Authored difficulty / time coverage per exam per source (Q2) ════════
-- Same pool as block B (exam-owned + authored), by source_kind / pyq lineage.
with target_exams(slug, topic_key, tier) as (values
  ('national-ssc-combined-graduate-level-cgl', null::text, 'foundation'),
  ('upsc-cse',                                 null::text, null::text),
  ('pfrda-grade-a',                            'pfrda',    'officer'),
  ('ifsca-grade-a',                            'ifsca',    'officer'),
  ('national-nabard-grade-a',                  null::text, 'officer'),
  ('sebi-grade-a',                             'sebi',     'officer')
),
body_agnostic(subject_slug) as (values
  ('quantitative-aptitude'), ('general-intelligence-reasoning'),
  ('english-language'), ('general-knowledge')
),
active_proj as (
  select distinct mock_question_id from public.pyq_mock_question_projections
  where sync_status = 'active'
),
base as (
  select q.* from public.mock_question_bank q
  where q.reviewer_status::text = 'published' and q.question_type::text = 'mcq'
    and (q.source_type is null or q.source_type <> 'e2e_fixture')
    and not coalesce(q.is_current, false) and not coalesce(q.is_current_based, false)
    and (q.valid_until is null or q.valid_until > now())
    and (q.pyq_question_id is null or q.id in (select mock_question_id from active_proj))
),
pool as (
  select t.slug, q.id, q.difficulty, q.expected_time_sec, q.source_kind, q.pyq_question_id
  from target_exams t join public.exams e on e.slug = t.slug
  join base q on q.exam_id = e.id
  union all
  select t.slug, q.id, q.difficulty, q.expected_time_sec, q.source_kind, q.pyq_question_id
  from target_exams t join public.exams e on e.slug = t.slug
  join base q on q.exam_id is null and q.source_kind = 'authored' and q.pyq_question_id is null
  join public.topics tp on tp.id = coalesce(q.microtopic_id, q.topic_id)
  join public.subjects sj on sj.id = tp.subject_id
  where ((tp.metadata ? 'exams' and t.topic_key is not null and tp.metadata->'exams' ? t.topic_key)
      or (not (tp.metadata ? 'exams') and sj.slug in (select subject_slug from body_agnostic)))
)
select slug as exam_slug,
       case when pyq_question_id is not null then 'pyq_projection'
            else coalesce(source_kind, '<null>') end      as source,
       count(*)                                           as rows,
       count(*) filter (where difficulty is not null)     as with_difficulty,
       round(100.0 * count(*) filter (where difficulty is not null) / nullif(count(*), 0), 1)
                                                          as pct_difficulty,
       count(*) filter (where difficulty = 'easy')        as easy,
       count(*) filter (where difficulty = 'medium')      as medium,
       count(*) filter (where difficulty = 'hard')        as hard,
       count(*) filter (where expected_time_sec is not null) as with_expected_time
from pool
group by 1, 2
order by 1, 2;

-- C2. PYQ source table: observed_difficulty / expected_solve_time_sec coverage
-- on verified PYQ questions, per exam (pyq_papers.exam_id).
select e.slug as exam_slug,
       count(*)                                                    as verified_pyq_questions,
       count(*) filter (where q.observed_difficulty is not null)     as with_observed_difficulty,
       count(*) filter (where q.expected_solve_time_sec is not null) as with_expected_solve_time
from public.pyq_questions q
join public.pyq_papers pp on pp.id = q.pyq_paper_id
join public.exams e on e.id = pp.exam_id
where q.reviewer_status = 'verified'
  and e.slug in ('national-ssc-combined-graduate-level-cgl','upsc-cse','pfrda-grade-a',
                 'ifsca-grade-a','national-nabard-grade-a','sebi-grade-a')
group by 1
order by 1;

-- ═══ D. Empirical difficulty from responses (Q2) ═══════════════════════════
-- Per question: answered (an option chosen) / correct / mean time, submitted
-- attempts only. Every user is included (no allowlist on responses).
-- D1 = distribution of evidence per question (how many questions have enough
-- answers for a p-value); D2 = the per-question rows themselves.
with resp as (
  select r.question_id, r.is_correct, r.time_spent_sec, a.user_id
  from public.mock_attempt_responses r
  join public.mock_attempts a on a.id = r.attempt_id
  where a.status::text = 'submitted'
    and r.selected_option_id is not null
),
per_q as (
  select question_id,
         count(*)                               as answered,
         count(distinct user_id)                as users,
         count(*) filter (where is_correct)     as correct,
         round(avg(time_spent_sec)::numeric, 1) as mean_time_sec
  from resp
  group by question_id
)
select case when answered >= 30 then '30+'
            when answered >= 10 then '10-29'
            when answered >= 5  then '5-9'
            else '1-4' end                      as answered_bucket,
       count(*)                                 as questions,
       sum(answered)                            as responses
from per_q
group by 1
order by min(answered);

with resp as (
  select r.question_id, r.is_correct, r.time_spent_sec, a.user_id
  from public.mock_attempt_responses r
  join public.mock_attempts a on a.id = r.attempt_id
  where a.status::text = 'submitted' and r.selected_option_id is not null
)
select q.id as question_id, coalesce(e.slug, '<authored/multi-exam>') as exam_slug,
       q.source_kind, q.difficulty as authored_difficulty,
       count(*)                                            as answered,
       count(distinct resp.user_id)                        as users,
       round(avg(case when resp.is_correct then 1.0 else 0.0 end), 3) as p_value,
       round(avg(resp.time_spent_sec)::numeric, 1)         as mean_time_sec,
       q.expected_time_sec
from resp
join public.mock_question_bank q on q.id = resp.question_id
left join public.exams e on e.id = q.exam_id
group by q.id, e.slug, q.source_kind, q.difficulty, q.expected_time_sec
having count(*) >= 5
order by answered desc
limit 500;

-- ═══ E. Per-user seen questions (Q4) ═══════════════════════════════════════
-- Distinct questions answered per user, split by where the attempt came from:
-- template mock, generated mock (exam_realistic), PYQ practice (pyq_practice_*).
-- last_answered = the attempt's submitted_at (responses carry only updated_at).
with resp as (
  select a.user_id,
         case when a.template_id is not null then 'template'
              else coalesce(b.source, '<no blueprint>') end as origin,
         r.question_id, r.is_correct, a.submitted_at
  from public.mock_attempt_responses r
  join public.mock_attempts a on a.id = r.attempt_id
  left join public.mock_generated_blueprints b on b.id = a.generated_blueprint_id
  where a.status::text = 'submitted' and r.selected_option_id is not null
),
per_user as (
  select user_id, origin,
         count(distinct question_id)                       as seen_distinct,
         count(*)                                          as answered,
         count(*) filter (where is_correct)                as correct,
         max(submitted_at)                                 as last_answered
  from resp
  group by user_id, origin
)
select origin,
       count(*)                                                   as users,
       percentile_cont(0.5)  within group (order by seen_distinct) as p50_seen,
       percentile_cont(0.9)  within group (order by seen_distinct) as p90_seen,
       max(seen_distinct)                                          as max_seen,
       sum(answered)                                               as answered,
       sum(correct)                                                as correct
from per_user
group by origin
order by origin;

-- E2. Trap-drill answers (pyq_questions ids) mapped to bank rows via
-- mock_question_bank.pyq_question_id — the cross-surface seen set.
select count(distinct t.user_id)                                    as users,
       count(*)                                                     as drill_answers,
       count(distinct t.question_id)                                as pyq_questions,
       count(distinct q.id)                                         as bank_rows_via_projection
from public.user_trap_drill_attempts t
left join public.mock_question_bank q on q.pyq_question_id = t.question_id;

-- ═══ F. User-signal availability (Q3) ══════════════════════════════════════
select 'user_topic_mastery: users with any row'          as signal,
       count(distinct user_id)::bigint                   as users from public.user_topic_mastery
union all
select 'user_topic_mastery: users with an audited (W1 live) row',
       count(distinct m.user_id) from public.user_topic_mastery m
       where exists (select 1 from public.user_topic_mastery_audit a
                     where a.user_id = m.user_id and a.topic_id = m.topic_id)
union all
select 'mock_mastery_shadow: users (flag_state shadow)',
       count(distinct user_id) from public.mock_mastery_shadow where flag_state = 'shadow'
union all
select 'mock_mastery_shadow: users (flag_state live)',
       count(distinct user_id) from public.mock_mastery_shadow where flag_state = 'live'
union all
select 'user_topic_error_patterns: users',
       count(distinct user_id) from public.user_topic_error_patterns
union all
select 'mock_correction_tasks: users (drafted)',
       count(distinct user_id) from public.mock_correction_tasks where state = 'drafted'
union all
select 'mock_correction_tasks: users (applied)',
       count(distinct user_id) from public.mock_correction_tasks where state = 'applied'
union all
select 'generated attempts submitted: users',
       count(distinct user_id) from public.mock_attempts
       where generated_blueprint_id is not null and status::text = 'submitted'
union all
select 'any submitted attempt: users',
       count(distinct user_id) from public.mock_attempts where status::text = 'submitted';

-- F2. Generated attempts by recorded mode (MOCK-FIX-2 writes template_snapshot.mode).
select coalesce(a.template_snapshot->>'mode', '<pre-mode>') as mode,
       b.source, count(*) as attempts, count(distinct a.user_id) as users
from public.mock_attempts a
join public.mock_generated_blueprints b on b.id = a.generated_blueprint_id
group by 1, 2
order by 1, 2;

-- ═══ G. Indexes the seen / p-value reads would use (Q4) ════════════════════
select tablename, indexname, indexdef
from pg_indexes
where schemaname = 'public'
  and tablename in ('mock_attempt_responses', 'mock_attempts',
                    'mock_generated_blueprints', 'user_trap_drill_attempts',
                    'mock_question_bank')
order by tablename, indexname;

-- ═══ H. Plan for one user's seen set at start time (Q4) ════════════════════
-- Plain EXPLAIN (no ANALYZE): shows whether the per-user read stays on
-- idx_mock_attempts_user_id + idx_mock_attempt_responses_attempt_id.
explain
select r.question_id, bool_or(r.is_correct) as ever_correct, max(a.submitted_at) as last_answered
from public.mock_attempts a
join public.mock_attempt_responses r on r.attempt_id = a.id
where a.user_id = '00000000-0000-0000-0000-000000000000'::uuid
  and a.status::text = 'submitted'
  and r.selected_option_id is not null
group by r.question_id;

ROLLBACK;
