-- INV-IPL-01 census — Interactive Practice Engine + Sentence Workshop.
-- WRITTEN, NOT RUN. Read-only: SELECT / WITH only. No DDL, no DML, no
-- BEGIN/COMMIT. Each block is independent and idempotent; run them one at a
-- time in the Supabase SQL editor. Report: workbench/investigations/INV-IPL-01_interactive_practice.md
--
-- Subject resolution is by slug (english-language, quantitative-aptitude,
-- general-intelligence-reasoning), never by display name. If a block returns
-- no rows for a subject, check the slug against public.subjects first (A0).

-- ─────────────────────────────────────────────────────────────────────────
-- A0. Subject ids used by every block below (sanity check).
-- ─────────────────────────────────────────────────────────────────────────
select id, slug, name, subject_group
from public.subjects
where slug in ('english-language', 'quantitative-aptitude', 'general-intelligence-reasoning')
order by slug;

-- ═════════════════════════════════════════════════════════════════════════
-- (a) ENG-INV-1 operator questions 1–7
-- ═════════════════════════════════════════════════════════════════════════

-- (a1) ENG-INV-1 Q1: pyq_questions carrying metadata.correct_order, by
-- question review status and by the record's own verified flag.
select q.reviewer_status,
       coalesce((q.metadata -> 'correct_order' ->> 'verified'), '(absent)') as record_verified,
       count(*) as rows
from public.pyq_questions q
where q.metadata ? 'correct_order'
group by 1, 2
order by 1, 2;

-- (a2) ENG-INV-1 Q2 is about environment flags (FF_MOCK_MASTERY_WRITES,
-- FF_MOCK_MASTERY_LIVE_USER_IDS, FF_WRITING_MASTERY_WRITES, FF_WRITING_LLM_EVAL,
-- FF_TRAP_DRILL_MASTERY_SHADOW, ADMIN_STUDY_OS_ENABLED). They are not in the
-- database; read them from the Render environment. The query below is the DB
-- proxy: which mastery flag states attempts have actually been pinned to.
select mastery_flag_state, job_kind, status, count(*) as jobs
from public.mock_attempt_jobs
group by 1, 2, 3
order by 1, 2, 3;

-- (a3) ENG-INV-1 Q3: locked English coverage per active exam, by topic level.
select e.slug as exam_slug,
       t.level,
       c.reviewer_status,
       count(*) as coverage_rows
from public.exam_topic_coverage c
join public.topics t   on t.id = c.topic_id
join public.subjects s on s.id = t.subject_id
join public.exams e    on e.id = c.exam_id
where s.slug = 'english-language'
  and coalesce(e.is_active, true)
group by 1, 2, 3
order by 1, 2, 3;

-- (a4) ENG-INV-1 Q4: English bank rows re-synced after migration 270
-- (microtopic_id set, topic_id = its parent) vs pre-270 shape.
select b.source_kind,
       case
         when b.microtopic_id is null then 'no_microtopic'
         when mt.parent_topic_id = b.topic_id then 'post_270_parent_keyed'
         when b.microtopic_id = b.topic_id then 'topic_eq_microtopic'
         else 'other'
       end as keying,
       b.reviewer_status,
       count(*) as rows
from public.mock_question_bank b
join public.subjects s on s.id = b.subject_id
left join public.topics mt on mt.id = b.microtopic_id
where s.slug = 'english-language'
group by 1, 2, 3
order by 1, 2, 3;

-- (a5) ENG-INV-1 Q5: English questions with verified trap / conceptual tags,
-- option patterns, or common_trap text.
with eng_q as (
  select distinct q.id
  from public.pyq_questions q
  join public.pyq_question_topic_tags tg on tg.question_id = q.id
  join public.topics t on t.id = tg.topic_id
  join public.subjects s on s.id = t.subject_id
  where s.slug = 'english-language'
)
select 'verified_trap_tag' as signal, count(distinct tg.question_id) as questions
from public.pyq_question_topic_tags tg
where tg.question_id in (select id from eng_q) and tg.tag_role = 'trap' and tg.reviewer_status = 'verified'
union all
select 'verified_conceptual_layer_tag', count(distinct tg.question_id)
from public.pyq_question_topic_tags tg
where tg.question_id in (select id from eng_q) and tg.tag_role = 'conceptual_layer' and tg.reviewer_status = 'verified'
union all
select 'option_pattern_any', count(distinct o.question_id)
from public.pyq_option_patterns p
join public.pyq_options o on o.id = p.option_id
where o.question_id in (select id from eng_q)
union all
select 'bank_common_trap_text', count(distinct b.pyq_question_id)
from public.mock_question_bank b
where b.pyq_question_id in (select id from eng_q) and nullif(trim(b.common_trap), '') is not null;

-- (a6) ENG-INV-1 Q6: English PYQs with a verified structured explanation vs
-- only flat explanation_text.
with eng_q as (
  select distinct q.id, q.explanation_text
  from public.pyq_questions q
  join public.pyq_question_topic_tags tg on tg.question_id = q.id and tg.tag_role = 'primary'
  join public.topics t on t.id = tg.topic_id
  join public.subjects s on s.id = t.subject_id
  where s.slug = 'english-language' and q.reviewer_status = 'verified'
)
select case
         when exists (select 1 from public.pyq_question_explanations x
                      where x.question_id = eng_q.id and x.reviewer_status = 'verified') then 'verified_structured'
         when nullif(trim(eng_q.explanation_text), '') is not null then 'flat_text_only'
         else 'none'
       end as explanation_state,
       count(*) as questions
from eng_q
group by 1
order by 1;

-- (a7) ENG-INV-1 Q7: see blocks (f) and (h) below (prompts, targets,
-- evaluations, issue events). Mastery evidence rows from writing:
select source_type, count(*) as rows
from public.user_topic_mastery_evidence
group by 1
order by 1;

-- ═════════════════════════════════════════════════════════════════════════
-- (b) pyq_questions with metadata.correct_order, by question verified status
--     and by subject of the primary tag (parajumble supply for P6).
-- ═════════════════════════════════════════════════════════════════════════
select s.slug as subject_slug,
       q.reviewer_status,
       (q.metadata ? 'correct_order') as has_correct_order,
       count(distinct q.id) as questions
from public.pyq_questions q
left join public.pyq_question_topic_tags tg on tg.question_id = q.id and tg.tag_role = 'primary'
left join public.topics t   on t.id = tg.topic_id
left join public.subjects s on s.id = t.subject_id
where q.metadata ? 'correct_order'
   or t.slug in ('logical-order')
   or t.slug like '%rearrangement%'
   or t.slug like '%parajumble%'
group by 1, 2, 3
order by 1, 2, 3;

-- ═════════════════════════════════════════════════════════════════════════
-- (c) mock_question_bank by subject × source_kind × exam_tier × difficulty,
--     with stimulus and stimulus_group coverage.
-- ═════════════════════════════════════════════════════════════════════════
select s.slug as subject_slug,
       coalesce(b.source_kind, '(null)') as source_kind,
       coalesce(b.metadata ->> 'exam_tier', '(none)') as exam_tier,
       coalesce(b.difficulty, '(null)') as difficulty,
       b.reviewer_status,
       count(*) as rows,
       count(*) filter (where exists (select 1 from public.mock_question_stimuli st
                                      where st.mock_question_id = b.id)) as with_stimulus,
       count(*) filter (where b.metadata ? 'stimulus_group') as with_stimulus_group,
       count(distinct b.metadata ->> 'stimulus_group') as distinct_stimulus_groups,
       count(*) filter (where b.question_type::text <> 'mcq') as non_mcq
from public.mock_question_bank b
join public.subjects s on s.id = b.subject_id
where s.slug in ('english-language', 'quantitative-aptitude', 'general-intelligence-reasoning')
group by 1, 2, 3, 4, 5
order by 1, 2, 3, 4, 5;

-- (c2) Shared-stimulus set sizes: how many bank rows share one pyq_stimulus_id
-- (projected) or one stimulus_group (authored). Feeds P1 set sizing.
select s.slug as subject_slug,
       'pyq_stimulus' as set_kind,
       n_items,
       count(*) as sets
from (
  select b.subject_id, st.pyq_stimulus_id, count(distinct b.id) as n_items
  from public.mock_question_stimuli st
  join public.mock_question_bank b on b.id = st.mock_question_id
  where st.pyq_stimulus_id is not null
  group by 1, 2
) x
join public.subjects s on s.id = x.subject_id
group by 1, 2, 3
union all
select s.slug, 'authored_group', n_items, count(*)
from (
  select b.subject_id, b.metadata ->> 'stimulus_group' as grp, count(*) as n_items
  from public.mock_question_bank b
  where b.metadata ? 'stimulus_group'
  group by 1, 2
) y
join public.subjects s on s.id = y.subject_id
group by 1, 2, 3
order by 1, 2, 3;

-- ═════════════════════════════════════════════════════════════════════════
-- (d) Reasoning rows per microtopic for the 60 catalogue microtopics
--     (workbench/corpus/qre/lists/general-intelligence-reasoning.tsv).
--     topic_present = false means the slug is not in public.topics.
-- ═════════════════════════════════════════════════════════════════════════
with catalogue(slug, catalogue_parent) as (
  values
    ('reas-number-and-letter-analogy-2d75e3a9', 'Analogy and Classification'),
    ('reas-odd-one-out-from-a-list-f44030fa', 'Analogy and Classification'),
    ('reas-word-and-meaning-analogy-101b7b75', 'Analogy and Classification'),
    ('reas-coded-blood-relation-c6693c9c', 'Blood Relation'),
    ('reas-direct-relation-from-a-description-e0847737', 'Blood Relation'),
    ('reas-family-tree-puzzle-with-generations-78d7886d', 'Blood Relation'),
    ('reas-relation-with-gender-ambiguity-0d4e3334', 'Blood Relation'),
    ('reas-conditional-coding-with-rules-0b7eaac9', 'Coding-Decoding'),
    ('reas-letter-shifting-and-alphabet-position-e476a433', 'Coding-Decoding'),
    ('reas-letter-to-symbol-coding-35896380', 'Coding-Decoding'),
    ('reas-number-and-digit-coding-722eaafb', 'Coding-Decoding'),
    ('reas-word-formation-from-given-letters-3a6e82a0', 'Coding-Decoding'),
    ('reas-word-substitution-message-coding-fe3dbcfc', 'Coding-Decoding'),
    ('reas-cause-and-effect-645e5e25', 'Critical Reasoning'),
    ('reas-course-of-action-3f7e5981', 'Critical Reasoning'),
    ('reas-statement-and-argument-strong-or-weak-c34d0b36', 'Critical Reasoning'),
    ('reas-statement-and-assumption-f8aa8582', 'Critical Reasoning'),
    ('reas-statement-and-inference-65cdc759', 'Critical Reasoning'),
    ('reas-strengthening-and-weakening-an-argument-d884876b', 'Critical Reasoning'),
    ('reas-direction-of-one-point-relative-to-another-783ac0e9', 'Direction and Distance'),
    ('reas-path-tracing-and-final-position-11904573', 'Direction and Distance'),
    ('reas-shortest-distance-by-pythagoras-3a8e0d2c', 'Direction and Distance'),
    ('reas-two-person-path-problems-c50164bd', 'Direction and Distance'),
    ('reas-direct-coded-inequality-4e115de6', 'Inequalities'),
    ('reas-either-or-conclusions-in-inequality-0a9ae6c4', 'Inequalities'),
    ('reas-multi-chain-inequality-with-linked-variables-26ae9265', 'Inequalities'),
    ('reas-symbol-substitution-inequality-92327ea2', 'Inequalities'),
    ('reas-arithmetic-operation-machine-258cf421', 'Input-Output'),
    ('reas-mathematical-operations-sign-interchange-3d6288ea', 'Input-Output'),
    ('reas-shifting-and-rearrangement-machine-9b0cb8fb', 'Input-Output'),
    ('reas-step-count-and-intermediate-step-questions-790ddbf0', 'Input-Output'),
    ('reas-age-and-height-ordering-9e5c27d9', 'Order and Ranking'),
    ('reas-comparison-and-ordering-by-attribute-d24d90e3', 'Order and Ranking'),
    ('reas-position-from-either-end-8ab86a4c', 'Order and Ranking'),
    ('reas-total-count-deduction-from-positions-8130a2b3', 'Order and Ranking'),
    ('reas-box-and-stack-puzzle-60988bfb', 'Puzzles'),
    ('reas-category-and-attribute-matching-puzzle-e5f2f3ac', 'Puzzles'),
    ('reas-clock-time-scheduling-puzzle-6b2a94df', 'Puzzles'),
    ('reas-data-sufficiency-with-numbered-statements-cb6e8f2a', 'Puzzles'),
    ('reas-day-and-week-scheduling-puzzle-076b2549', 'Puzzles'),
    ('reas-floor-and-flat-double-variable-puzzle-fd87d2ea', 'Puzzles'),
    ('reas-floor-puzzle-1df93898', 'Puzzles'),
    ('reas-month-and-date-scheduling-puzzle-3404d95a', 'Puzzles'),
    ('reas-odd-one-out-within-an-arrangement-8a59afe3', 'Puzzles'),
    ('reas-circular-arrangement-facing-centre-49054cf2', 'Seating Arrangement'),
    ('reas-circular-arrangement-mixed-facing-5596b070', 'Seating Arrangement'),
    ('reas-linear-row-facing-both-directions-08c55ceb', 'Seating Arrangement'),
    ('reas-linear-row-single-row-one-direction-3c93ae0f', 'Seating Arrangement'),
    ('reas-row-with-unknown-number-of-persons-cb13e578', 'Seating Arrangement'),
    ('reas-square-and-rectangular-arrangement-18e7b720', 'Seating Arrangement'),
    ('reas-alphabet-series-b3b70d39', 'Series'),
    ('reas-alphanumeric-and-mixed-series-74351adc', 'Series'),
    ('reas-letter-and-digit-pair-counting-8acc9fe0', 'Series'),
    ('reas-number-series-6232574a', 'Series'),
    ('reas-wrong-number-series-31e436e6', 'Series'),
    ('reas-either-or-and-complementary-pairs-52508ad3', 'Syllogism'),
    ('reas-only-and-only-a-few-statements-d42e0ef7', 'Syllogism'),
    ('reas-possibility-conclusions-b7cd9da3', 'Syllogism'),
    ('reas-three-or-more-statement-syllogism-e8800438', 'Syllogism'),
    ('reas-two-statement-syllogism-7f65e035', 'Syllogism')
),
cat as (
  select c.slug, c.catalogue_parent, t.id as topic_id, t.level, p.name as db_parent
  from catalogue c
  left join public.topics t on t.slug = c.slug
  left join public.topics p on p.id = t.parent_topic_id
)
select cat.catalogue_parent,
       cat.slug,
       (cat.topic_id is not null) as topic_present,
       cat.level,
       cat.db_parent,
       count(b.id) filter (where b.source_kind is distinct from 'authored') as projected_rows,
       count(b.id) filter (where b.source_kind = 'authored') as authored_rows,
       count(b.id) filter (where b.source_kind = 'authored' and b.metadata ->> 'exam_tier' = 'foundation') as authored_foundation,
       count(b.id) filter (where b.source_kind = 'authored' and b.metadata ->> 'exam_tier' = 'officer') as authored_officer,
       count(b.id) filter (where b.reviewer_status::text in ('verified', 'published', 'live')) as servable_status_rows
from cat
left join public.mock_question_bank b
  on b.microtopic_id = cat.topic_id or b.topic_id = cat.topic_id
group by 1, 2, 3, 4, 5
order by 1, 2;

-- (d2) Reasoning leaves outside the 60-row TSV (migration 308 Venn; CAT-WAVE1-1
-- Non-verbal / Clerical; catalogue-export non-verbal leaves) and the gap
-- candidates from the report (Q5b). topic_present = false means absent live.
select t.slug, t.name, t.level, p.name as parent,
       count(b.id) as bank_rows,
       count(b.id) filter (where b.reviewer_status::text in ('verified', 'published', 'live')) as servable_rows
from public.topics t
left join public.topics p on p.id = t.parent_topic_id
left join public.mock_question_bank b on b.microtopic_id = t.id or b.topic_id = t.id
where t.slug like 'reas-venn-diagram%'
   or t.slug like 'reas-figural-%'
   or t.slug like 'reas-embedded-figures%'
   or t.slug like 'reas-spatial-visualisation%'
   or t.slug like 'reas-visual-memory%'
   or t.slug like 'reas-clerical-%'
   or t.slug like 'reas-word-building%'
   or t.slug like 'reas-indexing%'
   or t.slug like 'reas-address-matching%'
   or t.slug like 'reas-date-and-city-matching%'
   or t.slug like 'reas-code-and-roll-number%'
   or t.slug like 'reas-figure-series%'
   or t.slug like 'reas-mirror-water-image%'
   or t.name ilike any (array['%dice%', '%cube%', '%dictionary%', '%decision making%', '%clock%calendar%'])
group by 1, 2, 3, 4
order by 4, 1;

-- ═════════════════════════════════════════════════════════════════════════
-- (e) Verified quant_heuristic / reasoning_strategy cards and their links
--     (content_cards, migrations 291/292).
-- ═════════════════════════════════════════════════════════════════════════
select cc.content_type,
       cc.card_subtype,
       cc.reviewer_status,
       cc.is_active,
       count(distinct cc.id) as cards,
       count(l.id) filter (where l.question_id is not null and l.reviewer_status = 'verified') as verified_question_links,
       count(l.id) filter (where l.stimulus_id is not null and l.reviewer_status = 'verified') as verified_stimulus_links,
       count(distinct l.question_id) filter (where l.reviewer_status = 'verified') as distinct_linked_questions
from public.content_cards cc
left join public.content_card_links l on l.card_id = cc.id
where cc.content_type in ('quant_heuristic', 'reasoning_strategy')
group by 1, 2, 3, 4
order by 1, 2, 3, 4;

-- ═════════════════════════════════════════════════════════════════════════
-- (f) writing_prompts by exercise_type × reviewer_status × is_active, and
--     active writing_prompt_targets per exam.
-- ═════════════════════════════════════════════════════════════════════════
select p.exercise_type,
       p.reviewer_status,
       p.is_active,
       count(*) as prompts
from public.writing_prompts p
group by 1, 2, 3
order by 1, 2, 3;

select p.exercise_type,
       case when wt.is_global then '(global)'
            when wt.exam_id is not null then e.slug
            when wt.exam_family_id is not null then 'family:' || wt.exam_family_id::text
            else 'phase:' || wt.exam_phase_id::text end as target,
       wt.applicability_status,
       count(distinct p.id) as prompts
from public.writing_prompts p
join public.writing_prompt_targets wt on wt.prompt_id = p.id
left join public.exams e on e.id = wt.exam_id
where p.reviewer_status = 'verified' and p.is_active
group by 1, 2, 3
order by 1, 2, 3;

-- The runtime-ready set the launcher actually honours (migration 226).
select public.cms_writing_runtime_ready_types() as runtime_ready_types;

-- ═════════════════════════════════════════════════════════════════════════
-- (g) Non-zero time_spent_sec share for practice attempts since TIME-1
--     (merged 2026-12-08, PR #1331). Practice = template_snapshot.practice.
-- ═════════════════════════════════════════════════════════════════════════
select coalesce(a.template_snapshot ->> 'practice_mode', '(none)') as practice_mode,
       (a.template_snapshot ->> 'duration_sec') is not null as timed,
       count(r.id) as responses,
       count(r.id) filter (where r.selected_option_id is not null or r.numeric_answer is not null) as answered,
       count(r.id) filter (where r.time_spent_sec > 0) as nonzero_time,
       round(100.0 * count(r.id) filter (where r.time_spent_sec > 0)
             / nullif(count(r.id) filter (where r.selected_option_id is not null or r.numeric_answer is not null), 0), 1)
         as pct_answered_with_time
from public.mock_attempts a
join public.mock_attempt_responses r on r.attempt_id = a.id
where (a.template_snapshot ->> 'practice')::boolean is true
  and a.started_at >= timestamptz '2026-12-08 11:00:00+00'
group by 1, 2
order by 1, 2;

-- ═════════════════════════════════════════════════════════════════════════
-- (h) writing_evaluations and writing_issue_events by issue_type.
-- ═════════════════════════════════════════════════════════════════════════
select language_evaluator_version,
       language_status,
       human_review_status,
       overall_status,
       count(*) as evaluations
from public.writing_evaluations
group by 1, 2, 3, 4
order by 1, 2, 3, 4;

select ie.issue_type,
       count(*) as issue_events,
       count(distinct ie.evaluation_id) as evaluations
from public.writing_issue_events ie
group by 1
order by 2 desc, 1;
