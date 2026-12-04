-- INV-SYL-01 -- per-exam syllabus depth / mastery census. READ-ONLY. NOT EXECUTED BY AUTHOR.
-- HEAD at authoring: c66f641564a838f108b51a28d67c86e60ca3cd08   Date: 2026-12-04
--
-- Paste into Supabase SQL editor or psql over the Session pooler. The whole file runs
-- inside one READ ONLY transaction and ends in ROLLBACK. No temp tables, no SET, no writes.
-- Every SELECT is independent; run them one at a time if the editor shows only the last result.
--
-- Column provenance (verified against app/supabase/migrations at the HEAD above):
--   public.exams                     id, slug, name, is_active                 030_exam_registry_cycles_phases.sql:16-29
--   public.subjects                  id, slug, name, is_active                 029_exam_intelligence_taxonomy.sql:6-17
--   public.topics                    id, subject_id, parent_topic_id, level ('topic'|'microtopic'|'concept'),
--                                    is_active, metadata  (NO exam_id, NO reviewer_status)
--                                                                              029_exam_intelligence_taxonomy.sql:29-44
--   public.exam_topic_coverage       exam_id, exam_phase_id, section_id, topic_id, reviewer_status
--                                    ('draft'|'pending_review'|'reviewed'|'locked'|'rejected'), is_high_yield
--                                                                              030_exam_registry_cycles_phases.sql:95-122
--   public.syllabus_documents        id, exam_id, trust_status ('pending'|'verified'|'rejected'|'superseded')
--                                                                              031_syllabus_evidence_mapping.sql:5-23
--   public.syllabus_topic_mentions   syllabus_document_id, exam_id, exam_phase_id, topic_id, reviewer_status
--                                    ('pending'|'verified'|'rejected'|'needs_correction')
--                                                                              031_syllabus_evidence_mapping.sql:25-48
--   public.pyq_papers                id, exam_id, trust_status ('pending'|'verified'|'rejected')
--                                                                              032_pyq_question_intelligence.sql:19-33
--   public.pyq_questions             id, pyq_paper_id, reviewer_status         032_pyq_question_intelligence.sql:44-58
--   public.pyq_question_topic_tags   question_id, topic_id, tag_role, reviewer_status
--                                                                              032_pyq_question_intelligence.sql:91-108
--   public.user_topic_mastery        user_id, exam_id (nullable), exam_phase_id, topic_id, mastery_score
--                                                                              033_exam_topic_analytics_snapshots.sql:36-57
--   public.user_topic_mastery_audit  user_id, topic_id, attempt_id, at, reason 144_mock_mastery_dark_launch.sql:16-27
--   public.mock_mastery_shadow       user_id, topic_id, attempt_id, flag_state ('shadow'|'live')
--                                                                              144_mock_mastery_dark_launch.sql:1-12
--
-- DEFINITION USED THROUGHOUT -- "an exam's syllabus":
--   topics carry no exam column, so an exam's syllabus = every topic_id referenced by
--   exam_topic_coverage (any reviewer_status) OR syllabus_topic_mentions (any reviewer_status)
--   for that exam, plus all ancestors of those topics via topics.parent_topic_id.
--   "Aspirant-visible" = the subset with reviewer_status='locked' coverage (the planner /
--   roadmap universe, app/backend/app/study_os/planner.py:345).
--
-- ALLOWLIST NOTE (Q2e): the live mastery allowlist is CONFIG-ONLY -- env var
-- FF_MOCK_MASTERY_LIVE_USER_IDS read in app/backend/app/study_os/mastery_writer.py:543.
-- It is not in any table and cannot be queried. Block E instead classifies each user by
-- which writer produced their rows; the operator compares the user list to the env value.

BEGIN TRANSACTION READ ONLY;

-- =====================================================================================
-- A. Per exam: subjects, topics by level, max depth, reviewer_status mix, syllabus doc Y/N
-- =====================================================================================

-- A1. Membership + depth + level counts.
WITH RECURSIVE
seed AS (
    SELECT c.exam_id, c.topic_id, 'coverage'::text AS via FROM public.exam_topic_coverage c
    UNION
    SELECT m.exam_id, m.topic_id, 'mention'::text FROM public.syllabus_topic_mentions m
),
seed_topics AS (SELECT DISTINCT exam_id, topic_id FROM seed),
-- walk UP to pull in ancestors (macro parents) that are not themselves referenced
up AS (
    SELECT s.exam_id, s.topic_id, 0 AS hops, ARRAY[s.topic_id] AS path
    FROM seed_topics s
    UNION ALL
    SELECT u.exam_id, t.parent_topic_id, u.hops + 1, u.path || t.parent_topic_id
    FROM up u
    JOIN public.topics t ON t.id = u.topic_id
    WHERE t.parent_topic_id IS NOT NULL
      AND NOT t.parent_topic_id = ANY (u.path)   -- cycle guard
      AND u.hops < 10
),
universe AS (SELECT DISTINCT exam_id, topic_id FROM up),
-- depth of each topic = 1 + number of ancestors (root = 1)
depth AS (
    SELECT t.id AS topic_id, 1 AS d, ARRAY[t.id] AS path
    FROM public.topics t WHERE t.parent_topic_id IS NULL
    UNION ALL
    SELECT c.id, p.d + 1, p.path || c.id
    FROM depth p JOIN public.topics c ON c.parent_topic_id = p.topic_id
    WHERE NOT c.id = ANY (p.path) AND p.d < 10
)
SELECT e.slug,
       e.name,
       e.is_active,
       count(DISTINCT t.subject_id)                                         AS subjects,
       count(DISTINCT u.topic_id)                                           AS topics_total,
       count(DISTINCT u.topic_id) FILTER (WHERE t.level = 'topic')          AS lvl_topic,
       count(DISTINCT u.topic_id) FILTER (WHERE t.level = 'microtopic')     AS lvl_microtopic,
       count(DISTINCT u.topic_id) FILTER (WHERE t.level = 'concept')        AS lvl_concept,
       count(DISTINCT u.topic_id) FILTER (WHERE t.is_active IS FALSE)       AS inactive_topics,
       max(d.d)                                                             AS max_depth,
       EXISTS (SELECT 1 FROM public.syllabus_documents sd WHERE sd.exam_id = e.id) AS has_syllabus_document,
       EXISTS (SELECT 1 FROM public.syllabus_documents sd WHERE sd.exam_id = e.id
                 AND sd.trust_status = 'verified')                          AS has_verified_syllabus_document
FROM public.exams e
JOIN universe u ON u.exam_id = e.id
JOIN public.topics t ON t.id = u.topic_id
LEFT JOIN depth d ON d.topic_id = u.topic_id
GROUP BY e.id, e.slug, e.name, e.is_active
ORDER BY e.slug;

-- A2. reviewer_status mix per exam, per source table (statuses differ by table -- kept apart).
SELECT e.slug, 'exam_topic_coverage' AS source, c.reviewer_status, count(*) AS rows,
       count(DISTINCT c.topic_id) AS distinct_topics
FROM public.exam_topic_coverage c JOIN public.exams e ON e.id = c.exam_id
GROUP BY e.slug, c.reviewer_status
UNION ALL
SELECT e.slug, 'syllabus_topic_mentions', m.reviewer_status, count(*), count(DISTINCT m.topic_id)
FROM public.syllabus_topic_mentions m JOIN public.exams e ON e.id = m.exam_id
GROUP BY e.slug, m.reviewer_status
UNION ALL
SELECT e.slug, 'syllabus_documents', sd.trust_status, count(*), NULL
FROM public.syllabus_documents sd JOIN public.exams e ON e.id = sd.exam_id
GROUP BY e.slug, sd.trust_status
ORDER BY 1, 2, 3;

-- A3. Aspirant-visible (locked coverage) depth: levels that actually reach the roadmap.
SELECT e.slug,
       count(DISTINCT c.topic_id)                                            AS locked_topics,
       count(DISTINCT c.topic_id) FILTER (WHERE t.level = 'topic')           AS locked_topic_lvl,
       count(DISTINCT c.topic_id) FILTER (WHERE t.level = 'microtopic')      AS locked_microtopic_lvl,
       count(DISTINCT c.topic_id) FILTER (WHERE t.level = 'concept')         AS locked_concept_lvl,
       count(DISTINCT c.exam_phase_id)                                       AS phases,
       count(*) FILTER (WHERE c.exam_phase_id IS NULL)                       AS exam_wide_rows
FROM public.exam_topic_coverage c
JOIN public.exams e  ON e.id = c.exam_id
JOIN public.topics t ON t.id = c.topic_id
WHERE c.reviewer_status = 'locked'
GROUP BY e.slug
ORDER BY e.slug;

-- A4. Topics shared across exams (QRE/GK reuse): how many exams reference each topic.
SELECT n_exams, count(*) AS topics
FROM (
    SELECT topic_id, count(DISTINCT exam_id) AS n_exams
    FROM (SELECT exam_id, topic_id FROM public.exam_topic_coverage
          UNION SELECT exam_id, topic_id FROM public.syllabus_topic_mentions) x
    GROUP BY topic_id
) s
GROUP BY n_exams ORDER BY n_exams;

-- A5. Taxonomy rows no exam references at all (orphans of any exam syllabus), by subject.
--     "Referenced" = in any exam's ancestor-inclusive universe (same definition as A1).
WITH RECURSIVE
seed AS (
    SELECT topic_id FROM public.exam_topic_coverage
    UNION
    SELECT topic_id FROM public.syllabus_topic_mentions
),
up AS (
    SELECT s.topic_id, 0 AS hops, ARRAY[s.topic_id] AS path FROM seed s
    UNION ALL
    SELECT t.parent_topic_id, u.hops + 1, u.path || t.parent_topic_id
    FROM up u JOIN public.topics t ON t.id = u.topic_id
    WHERE t.parent_topic_id IS NOT NULL AND NOT t.parent_topic_id = ANY (u.path) AND u.hops < 10
),
referenced AS (SELECT DISTINCT topic_id FROM up)
SELECT s.slug AS subject_slug, t.level, count(*) AS unreferenced_topics
FROM public.topics t
JOIN public.subjects s ON s.id = t.subject_id
WHERE NOT EXISTS (SELECT 1 FROM referenced r WHERE r.topic_id = t.id)
GROUP BY s.slug, t.level
ORDER BY s.slug, t.level;

-- =====================================================================================
-- B. Exams with zero syllabus rows (no coverage AND no mentions)
-- =====================================================================================
SELECT e.slug, e.name, e.is_active,
       EXISTS (SELECT 1 FROM public.syllabus_documents sd WHERE sd.exam_id = e.id) AS has_syllabus_document
FROM public.exams e
WHERE NOT EXISTS (SELECT 1 FROM public.exam_topic_coverage c WHERE c.exam_id = e.id)
  AND NOT EXISTS (SELECT 1 FROM public.syllabus_topic_mentions m WHERE m.exam_id = e.id)
ORDER BY e.is_active DESC, e.slug;

-- =====================================================================================
-- C. Per exam: % of syllabus topics with >=1 linked PYQ
--    PYQ->topic link table: public.pyq_question_topic_tags (032:91).
--    Two counts: any tag (raw), and the learner-facing gate used by
--    exam_intelligence/coverage.py:248-258 (paper trust_status='verified', question
--    reviewer_status='verified', tag reviewer_status='verified', tag_role='primary').
--    PYQs are counted against the SAME exam's papers only.
-- =====================================================================================
WITH RECURSIVE
seed AS (
    SELECT exam_id, topic_id FROM public.exam_topic_coverage
    UNION
    SELECT exam_id, topic_id FROM public.syllabus_topic_mentions
),
up AS (   -- ancestor-inclusive universe, same definition as A1
    SELECT s.exam_id, s.topic_id, 0 AS hops, ARRAY[s.topic_id] AS path FROM seed s
    UNION ALL
    SELECT u.exam_id, t.parent_topic_id, u.hops + 1, u.path || t.parent_topic_id
    FROM up u JOIN public.topics t ON t.id = u.topic_id
    WHERE t.parent_topic_id IS NOT NULL AND NOT t.parent_topic_id = ANY (u.path) AND u.hops < 10
),
syl AS (SELECT DISTINCT exam_id, topic_id FROM up),
tagged_any AS (
    SELECT DISTINCT p.exam_id, g.topic_id
    FROM public.pyq_question_topic_tags g
    JOIN public.pyq_questions q ON q.id = g.question_id
    JOIN public.pyq_papers p    ON p.id = q.pyq_paper_id
),
tagged_verified AS (
    SELECT DISTINCT p.exam_id, g.topic_id
    FROM public.pyq_question_topic_tags g
    JOIN public.pyq_questions q ON q.id = g.question_id
    JOIN public.pyq_papers p    ON p.id = q.pyq_paper_id
    WHERE p.trust_status = 'verified'
      AND q.reviewer_status = 'verified'
      AND g.reviewer_status = 'verified'
      AND g.tag_role = 'primary'
)
SELECT e.slug,
       count(*)                                         AS syllabus_topics,
       count(*) FILTER (WHERE EXISTS (SELECT 1 FROM seed d WHERE d.exam_id = s.exam_id
                                        AND d.topic_id = s.topic_id)) AS directly_referenced,
       count(ta.topic_id)                               AS with_any_pyq_tag,
       count(tv.topic_id)                               AS with_verified_primary_pyq,
       round(100.0 * count(ta.topic_id) / NULLIF(count(*), 0), 1) AS pct_any,
       round(100.0 * count(tv.topic_id) / NULLIF(count(*), 0), 1) AS pct_verified_primary
FROM syl s
JOIN public.exams e ON e.id = s.exam_id
LEFT JOIN tagged_any ta      ON ta.exam_id = s.exam_id AND ta.topic_id = s.topic_id
LEFT JOIN tagged_verified tv ON tv.exam_id = s.exam_id AND tv.topic_id = s.topic_id
GROUP BY e.slug
ORDER BY e.slug;

-- =====================================================================================
-- D. user_topic_mastery row counts per exam and per topic level
--    NOTE: apply_mock_mastery_delta (145:60-111) writes exam_id = NULL; the legacy
--    recompute (study_os/mastery.py:207-229) writes exam_id from mock_tests. So
--    exam attribution is reported two ways.
-- =====================================================================================

-- D1. By the row's own exam_id column (NULL bucket = RPC/live-writer rows).
SELECT coalesce(e.slug, '(exam_id NULL)') AS exam_slug,
       t.level,
       count(*)                  AS mastery_rows,
       count(DISTINCT m.user_id) AS users,
       count(DISTINCT m.topic_id) AS topics
FROM public.user_topic_mastery m
JOIN public.topics t     ON t.id = m.topic_id
LEFT JOIN public.exams e ON e.id = m.exam_id
GROUP BY 1, 2
ORDER BY 1, 2;

-- D2. By syllabus membership, ancestor-inclusive (a topic in several exams is counted under each).
WITH RECURSIVE
seed AS (
    SELECT exam_id, topic_id FROM public.exam_topic_coverage
    UNION
    SELECT exam_id, topic_id FROM public.syllabus_topic_mentions
),
up AS (   -- ancestor-inclusive universe, same definition as A1
    SELECT s.exam_id, s.topic_id, 0 AS hops, ARRAY[s.topic_id] AS path FROM seed s
    UNION ALL
    SELECT u.exam_id, t.parent_topic_id, u.hops + 1, u.path || t.parent_topic_id
    FROM up u JOIN public.topics t ON t.id = u.topic_id
    WHERE t.parent_topic_id IS NOT NULL AND NOT t.parent_topic_id = ANY (u.path) AND u.hops < 10
),
syl AS (SELECT DISTINCT exam_id, topic_id FROM up)
SELECT e.slug, t.level,
       count(*)                  AS mastery_rows,
       count(DISTINCT m.user_id) AS users
FROM public.user_topic_mastery m
JOIN public.topics t ON t.id = m.topic_id
JOIN syl s           ON s.topic_id = m.topic_id
JOIN public.exams e  ON e.id = s.exam_id
GROUP BY e.slug, t.level
ORDER BY e.slug, t.level;

-- D3. Does mastery ever land below macro level? (direct answer)
SELECT t.level,
       count(*)                                   AS mastery_rows,
       count(*) FILTER (WHERE m.exam_id IS NULL)  AS rows_exam_null,
       count(DISTINCT m.user_id)                  AS users
FROM public.user_topic_mastery m
JOIN public.topics t ON t.id = m.topic_id
GROUP BY t.level
ORDER BY t.level;

-- D4. Audit rows (attempts) by topic level -- the roadmap's attempts/last_practiced source.
SELECT t.level, a.reason,
       count(*)                       AS audit_rows,
       count(DISTINCT a.attempt_id)   AS attempts,
       count(DISTINCT a.user_id)      AS users,
       min(a.at) AS first_at, max(a.at) AS last_at
FROM public.user_topic_mastery_audit a
JOIN public.topics t ON t.id = a.topic_id
GROUP BY t.level, a.reason
ORDER BY t.level, a.reason;

-- =====================================================================================
-- E. Distinct users with any mastery row; which writer LIKELY produced each row
--    Row-level writer provenance is not stored. Classification is EVIDENCE, not proof:
--    rpc_shaped_rows    : exam_id AND exam_phase_id NULL (the only shape apply_mock_mastery_delta
--                         writes -- 145:84-97) AND >=1 audit row for that user+topic
--                         (only that RPC writes the audit -- 145:106-109; reaches 'live' only
--                         for allowlisted users, mastery_writer.py:525-562)
--    exam_scoped_rows   : exam_id or exam_phase_id NOT NULL -- cannot be RPC rows; written by
--                         POST /api/study/mocks/{id}/review -> recompute_topic_mastery
--                         (canonical.py:2627-2628, NOT flag-gated), whether or not an audit
--                         row exists for the same user+topic
--    unscoped_unaudited : exam_id NULL, no audit row -- legacy recompute on a mock with no exam
--    The audit has no exam/phase column, so has_audit is per user+topic, never per row.
--    shadow_live / shadow_only : mock_mastery_shadow decisions by flag_state.
--    Compare user_id list against env FF_MOCK_MASTERY_LIVE_USER_IDS (config-only).
-- =====================================================================================
WITH m AS (
    SELECT m.user_id, m.topic_id,
           (m.exam_id IS NULL AND m.exam_phase_id IS NULL) AS unscoped,
           EXISTS (SELECT 1 FROM public.user_topic_mastery_audit a
                   WHERE a.user_id = m.user_id AND a.topic_id = m.topic_id) AS has_audit
    FROM public.user_topic_mastery m
),
sh AS (
    SELECT user_id,
           count(*) FILTER (WHERE flag_state = 'live')   AS shadow_live,
           count(*) FILTER (WHERE flag_state = 'shadow') AS shadow_only
    FROM public.mock_mastery_shadow
    GROUP BY user_id
)
SELECT m.user_id,
       count(*)                                          AS mastery_rows,
       count(*) FILTER (WHERE unscoped AND has_audit)    AS rpc_shaped_rows,
       count(*) FILTER (WHERE NOT unscoped)              AS exam_scoped_rows,
       count(*) FILTER (WHERE unscoped AND NOT has_audit) AS unscoped_unaudited,
       coalesce(sh.shadow_live, 0)                       AS shadow_live_decisions,
       coalesce(sh.shadow_only, 0)                       AS shadow_only_decisions
FROM m
LEFT JOIN sh ON sh.user_id = m.user_id
GROUP BY m.user_id, sh.shadow_live, sh.shadow_only
ORDER BY mastery_rows DESC;

-- E2. Headline count.
SELECT count(DISTINCT user_id) AS users_with_any_mastery_row FROM public.user_topic_mastery;

-- =====================================================================================
-- F. RLS posture of the progress tables (answers Q5 live; code inspection is not proof)
-- =====================================================================================
SELECT c.relname, c.relrowsecurity AS rls_enabled, c.relforcerowsecurity AS rls_forced
FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = 'public'
  AND c.relname IN ('user_topic_mastery', 'user_topic_mastery_audit', 'mock_mastery_shadow',
                    'user_topic_self_assessment', 'study_tasks', 'study_plans',
                    'user_topic_mastery_evidence', 'topics', 'subjects')
ORDER BY c.relname;

SELECT tablename, policyname, cmd, roles, qual, with_check
FROM pg_policies
WHERE schemaname = 'public'
  AND tablename IN ('user_topic_mastery', 'user_topic_mastery_audit', 'mock_mastery_shadow',
                    'user_topic_self_assessment', 'study_tasks', 'study_plans')
ORDER BY tablename, policyname;

SELECT table_name, grantee, string_agg(privilege_type, ',' ORDER BY privilege_type) AS privs
FROM information_schema.role_table_grants
WHERE table_schema = 'public'
  AND grantee IN ('anon', 'authenticated')
  AND table_name IN ('user_topic_mastery', 'user_topic_mastery_audit', 'mock_mastery_shadow',
                     'study_tasks', 'study_plans')
GROUP BY table_name, grantee
ORDER BY table_name, grantee;

ROLLBACK;
