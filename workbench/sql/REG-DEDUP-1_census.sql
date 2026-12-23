-- REG-DEDUP-1 -- duplicate exam identities: production reference census. READ-ONLY. NOT EXECUTED BY AUTHOR.
-- HEAD at authoring: 684108d1627a30fb178b24fadffdf65b7eb4add8   Date: 2026-12-23
--
-- Paste into the Supabase SQL editor or psql over the Session pooler. The whole file runs
-- inside one READ ONLY transaction and ends in ROLLBACK. No temp tables, no SET, no writes.
-- Every SELECT is independent; run them one at a time if the editor shows only the last result.
-- Run BEFORE applying 364_reg_dedup_1_retire_duplicate_exam_identities.sql; re-run Query 0 and
-- Query 5 AFTER. Report and acceptance: docs/audits/REG-DEDUP-1.md.
--
-- Counting: the tables that reference an exam are read from the catalog (every single-column
-- FK onto public.exams), so nothing depends on a hand-kept table list. Counts are taken with
-- query_to_xml over a SELECT count(*), which is read-only.
--
-- Queries
--   0  the registry rows of every pair (and the combined RRB row with its three split rows)
--   1  OTHER look-alike pairs still in the registry (the repo cannot list production-only rows)
--   2  every table with an FK onto public.exams, rows per slug
--   3  references that carry no FK (user targets, slug text columns)
--   4  the named counts: user targets, study plans, PYQs, topics, phases, cycles,
--      eligibility rules, competition metrics
--   5  the decision migration 364 reaches for each pair on this database

BEGIN TRANSACTION READ ONLY;

-- ── Query 0: the registry rows ───────────────────────────────────────────────────────────
-- Expected BEFORE 364: every slug present, is_active = true. A slug with no row here reads
-- "ABSENT" — report it; 364 skips that pair.
-- Expected AFTER 364: role 'retire' rows is_active = false (unless Query 5 said skip), role
-- 'keep' rows is_active = true, management_mode unchanged on every row.
WITH slugs(pair, role, slug) AS (VALUES
  ('P1 GPSC Class 1-2',  'retire', 'gujarat-gas-gcs-class-i-ii-combined-competitive-exam'),
  ('P1 GPSC Class 1-2',  'keep',   'gujarat-gpsc-class-1-2'),
  ('P2 GPSC DySO',       'retire', 'gujarat-class-iii-deputy-section-officer-mamlatdar-officer-exams'),
  ('P2 GPSC DySO',       'keep',   'gujarat-gpsc-dyso-deputy-mamlatdar'),
  ('P3 MPSC Rajyaseva',  'retire', 'maharashtra-maharashtra-civil-services-gazetted-combined-preliminary-examination'),
  ('P3 MPSC Rajyaseva',  'retire', 'maharashtra-state-services-main-examination'),
  ('P3 MPSC Rajyaseva',  'keep',   'maharashtra-mpsc-rajyaseva-maharashtra-civil-services'),
  ('P4 UPPSC PCS',       'retire', 'uttar-pradesh-combined-state-upper-subordinate-services-pcs'),
  ('P4 UPPSC PCS',       'keep',   'uttar-pradesh-uppsc-pcs'),
  ('P5 RPSC RAS',        'retire', 'rajasthan-ras-rts-combined-competitive-exam'),
  ('P5 RPSC RAS',        'keep',   'rajasthan-rpsc-rajasthan-administrative-service-ras'),
  ('P6 MPPSC SSE',       'retire', 'madhya-pradesh-state-service-examination'),
  ('P6 MPPSC SSE',       'keep',   'madhya-pradesh-mppsc-state-service-exam'),
  ('S1 RRB (split, not in 364)', 'combined', 'national-rrb-je-alp-technician'),
  ('S1 RRB (split, not in 364)', 'split',    'national-rrb-junior-engineer-je'),
  ('S1 RRB (split, not in 364)', 'split',    'national-rrb-assistant-loco-pilot-alp'),
  ('S1 RRB (split, not in 364)', 'split',    'national-rrb-technician')
)
SELECT s.pair, s.role, s.slug,
       CASE WHEN e.id IS NULL THEN 'ABSENT' ELSE e.id::text END AS exam_id,
       e.name, e.is_active, e.management_mode, e.cadence,
       o.name AS conducting_organization, o.state AS org_state,
       e.metadata->>'created_by' AS created_by, e.created_at
FROM slugs s
LEFT JOIN public.exams e ON e.slug = s.slug
LEFT JOIN public.organizations o ON o.id = e.conducting_organization_id
ORDER BY s.pair, s.role DESC, s.slug;

-- ── Query 1: OTHER look-alike pairs ──────────────────────────────────────────────────────
-- Two ACTIVE exams that share a conducting organization, or the first word of their slug
-- (the state), and whose names share most of their words. Slugs already listed in Query 0
-- are left out. Expected: 0 rows. Every row is a candidate, not a verdict: report it with
-- both names; nothing in 364 touches it.
WITH known(slug) AS (VALUES
  ('gujarat-gas-gcs-class-i-ii-combined-competitive-exam'), ('gujarat-gpsc-class-1-2'),
  ('gujarat-class-iii-deputy-section-officer-mamlatdar-officer-exams'),
  ('gujarat-gpsc-dyso-deputy-mamlatdar'),
  ('maharashtra-maharashtra-civil-services-gazetted-combined-preliminary-examination'),
  ('maharashtra-state-services-main-examination'),
  ('maharashtra-mpsc-rajyaseva-maharashtra-civil-services'),
  ('uttar-pradesh-combined-state-upper-subordinate-services-pcs'), ('uttar-pradesh-uppsc-pcs'),
  ('rajasthan-ras-rts-combined-competitive-exam'),
  ('rajasthan-rpsc-rajasthan-administrative-service-ras'),
  ('madhya-pradesh-state-service-examination'), ('madhya-pradesh-mppsc-state-service-exam')
),
e AS (
  SELECT x.id, x.slug, x.name, x.conducting_organization_id, split_part(x.slug, '-', 1) AS head,
         ARRAY(SELECT DISTINCT t
               FROM regexp_split_to_table(lower(x.name || ' ' || replace(x.slug, '-', ' ')), '[^a-z0-9]+') AS t
               WHERE length(t) > 1
                 AND t NOT IN ('exam', 'exams', 'examination', 'examinations', 'the', 'of', 'and',
                               'for', 'national', 'state', 'recruitment')) AS words
  FROM public.exams x
  WHERE x.is_active
)
SELECT a.slug AS slug_a, a.name AS name_a, b.slug AS slug_b, b.name AS name_b,
       oa.name AS org_a, ob.name AS org_b,
       s.shared, s.smaller,
       round(s.shared::numeric / NULLIF(s.smaller, 0), 2) AS share_of_smaller_name
FROM e a
JOIN e b ON a.id < b.id
        AND (a.conducting_organization_id = b.conducting_organization_id
             OR (a.head = b.head AND a.head <> 'national'))
LEFT JOIN public.organizations oa ON oa.id = a.conducting_organization_id
LEFT JOIN public.organizations ob ON ob.id = b.conducting_organization_id
CROSS JOIN LATERAL (
  SELECT (SELECT count(*) FROM unnest(a.words) w WHERE w = ANY (b.words)) AS shared,
         LEAST(cardinality(a.words), cardinality(b.words)) AS smaller
) s
WHERE NOT (a.slug IN (SELECT slug FROM known) AND b.slug IN (SELECT slug FROM known))
  AND (lower(a.name) = lower(b.name)
       OR (s.smaller >= 2 AND s.shared::numeric / s.smaller >= 0.6))
ORDER BY share_of_smaller_name DESC, a.slug, b.slug;

-- ── Query 2: every table with an FK onto public.exams, rows per slug ─────────────────────
-- One row per (slug, referencing table.column) with at least one row. user_data = the
-- table has a user_id column. This is the complete FK picture, whatever tables exist.
WITH slugs(slug) AS (VALUES
  ('gujarat-gas-gcs-class-i-ii-combined-competitive-exam'), ('gujarat-gpsc-class-1-2'),
  ('gujarat-class-iii-deputy-section-officer-mamlatdar-officer-exams'),
  ('gujarat-gpsc-dyso-deputy-mamlatdar'),
  ('maharashtra-maharashtra-civil-services-gazetted-combined-preliminary-examination'),
  ('maharashtra-state-services-main-examination'),
  ('maharashtra-mpsc-rajyaseva-maharashtra-civil-services'),
  ('uttar-pradesh-combined-state-upper-subordinate-services-pcs'), ('uttar-pradesh-uppsc-pcs'),
  ('rajasthan-ras-rts-combined-competitive-exam'),
  ('rajasthan-rpsc-rajasthan-administrative-service-ras'),
  ('madhya-pradesh-state-service-examination'), ('madhya-pradesh-mppsc-state-service-exam'),
  ('national-rrb-je-alp-technician'), ('national-rrb-junior-engineer-je'),
  ('national-rrb-assistant-loco-pilot-alp'), ('national-rrb-technician')
),
refs AS (
  SELECT DISTINCT c.conrelid::regclass AS tbl, a.attname AS col,
         EXISTS (SELECT 1 FROM pg_attribute u
                 WHERE u.attrelid = c.conrelid AND u.attname = 'user_id'
                   AND NOT u.attisdropped) AS user_data
  FROM pg_constraint c
  JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = c.conkey[1]
  WHERE c.contype = 'f' AND c.confrelid = 'public.exams'::regclass
    AND array_length(c.conkey, 1) = 1
)
SELECT e.slug, e.is_active, r.tbl::text AS referencing_table, r.col AS column_name,
       r.user_data, n.n AS row_count
FROM slugs s
JOIN public.exams e ON e.slug = s.slug
CROSS JOIN refs r
CROSS JOIN LATERAL (
  SELECT (xpath('/row/c/text()', query_to_xml(
            format('SELECT count(*) AS c FROM %s WHERE %I = %L', r.tbl, r.col, e.id),
            false, true, '')))[1]::text::bigint AS n
) n
WHERE n.n > 0
ORDER BY e.slug, r.user_data DESC, n.n DESC, r.tbl::text;

-- ── Query 3: references that carry no FK ─────────────────────────────────────────────────
-- user_exam_goals.exam_id and profiles.target_exam (the exam id as text since migration 108,
-- or a legacy slug) are user data. aspirant_preferences.target_exams is free text typed by
-- the aspirant (matched here on the slug or the exact exam name). The exam_slug text
-- columns belong to the aspirant's own notes, decks, mistakes, revision items and chats.
WITH slugs(slug) AS (VALUES
  ('gujarat-gas-gcs-class-i-ii-combined-competitive-exam'), ('gujarat-gpsc-class-1-2'),
  ('gujarat-class-iii-deputy-section-officer-mamlatdar-officer-exams'),
  ('gujarat-gpsc-dyso-deputy-mamlatdar'),
  ('maharashtra-maharashtra-civil-services-gazetted-combined-preliminary-examination'),
  ('maharashtra-state-services-main-examination'),
  ('maharashtra-mpsc-rajyaseva-maharashtra-civil-services'),
  ('uttar-pradesh-combined-state-upper-subordinate-services-pcs'), ('uttar-pradesh-uppsc-pcs'),
  ('rajasthan-ras-rts-combined-competitive-exam'),
  ('rajasthan-rpsc-rajasthan-administrative-service-ras'),
  ('madhya-pradesh-state-service-examination'), ('madhya-pradesh-mppsc-state-service-exam'),
  ('national-rrb-je-alp-technician'), ('national-rrb-junior-engineer-je'),
  ('national-rrb-assistant-loco-pilot-alp'), ('national-rrb-technician')
),
probes(label, tbl, q) AS (VALUES
  ('user_exam_goals.exam_id (all)',        'public.user_exam_goals',
   'SELECT count(*) AS c FROM public.user_exam_goals WHERE exam_id = %1$L'),
  ('user_exam_goals.exam_id (active)',     'public.user_exam_goals',
   'SELECT count(*) AS c FROM public.user_exam_goals WHERE exam_id = %1$L AND status = ''active'''),
  ('profiles.target_exam',                 'public.profiles',
   'SELECT count(*) AS c FROM public.profiles WHERE target_exam IN (%1$L, %2$L)'),
  ('aspirant_preferences.target_exams',    'public.aspirant_preferences',
   'SELECT count(*) AS c FROM public.aspirant_preferences p WHERE EXISTS (SELECT 1 FROM unnest(p.target_exams) t WHERE lower(t) IN (lower(%2$L), lower(%3$L)))'),
  ('personal_notes.exam_slug',             'public.personal_notes',
   'SELECT count(*) AS c FROM public.personal_notes WHERE exam_slug = %2$L'),
  ('flashcard_decks.exam_slug',            'public.flashcard_decks',
   'SELECT count(*) AS c FROM public.flashcard_decks WHERE exam_slug = %2$L'),
  ('mistake_entries.exam_slug',            'public.mistake_entries',
   'SELECT count(*) AS c FROM public.mistake_entries WHERE exam_slug = %2$L'),
  ('revision_items.exam_slug',             'public.revision_items',
   'SELECT count(*) AS c FROM public.revision_items WHERE exam_slug = %2$L'),
  ('ai_conversations.exam_slug',           'public.ai_conversations',
   'SELECT count(*) AS c FROM public.ai_conversations WHERE exam_slug = %2$L')
)
SELECT e.slug, e.is_active, p.label AS reference,
       CASE WHEN to_regclass(p.tbl) IS NULL THEN NULL
            ELSE (xpath('/row/c/text()', query_to_xml(
                    format(p.q, e.id, e.slug, e.name), false, true, '')))[1]::text::bigint
       END AS row_count
FROM slugs s
JOIN public.exams e ON e.slug = s.slug
CROSS JOIN probes p
ORDER BY e.slug, p.label;

-- ── Query 4: the named counts, one row per slug ──────────────────────────────────────────
-- NULL = the table does not exist on this database. cycles_dated = cycles with a year
-- (a year-less cycle is the seeded placeholder).
WITH slugs(pair, role, slug) AS (VALUES
  ('P1', 'retire', 'gujarat-gas-gcs-class-i-ii-combined-competitive-exam'),
  ('P1', 'keep',   'gujarat-gpsc-class-1-2'),
  ('P2', 'retire', 'gujarat-class-iii-deputy-section-officer-mamlatdar-officer-exams'),
  ('P2', 'keep',   'gujarat-gpsc-dyso-deputy-mamlatdar'),
  ('P3', 'retire', 'maharashtra-maharashtra-civil-services-gazetted-combined-preliminary-examination'),
  ('P3', 'retire', 'maharashtra-state-services-main-examination'),
  ('P3', 'keep',   'maharashtra-mpsc-rajyaseva-maharashtra-civil-services'),
  ('P4', 'retire', 'uttar-pradesh-combined-state-upper-subordinate-services-pcs'),
  ('P4', 'keep',   'uttar-pradesh-uppsc-pcs'),
  ('P5', 'retire', 'rajasthan-ras-rts-combined-competitive-exam'),
  ('P5', 'keep',   'rajasthan-rpsc-rajasthan-administrative-service-ras'),
  ('P6', 'retire', 'madhya-pradesh-state-service-examination'),
  ('P6', 'keep',   'madhya-pradesh-mppsc-state-service-exam'),
  ('S1', 'combined', 'national-rrb-je-alp-technician'),
  ('S1', 'split',    'national-rrb-junior-engineer-je'),
  ('S1', 'split',    'national-rrb-assistant-loco-pilot-alp'),
  ('S1', 'split',    'national-rrb-technician')
),
probes(label, tbl, q) AS (VALUES
  ('user_targets',        'public.user_exam_goals',
   'SELECT (SELECT count(*) FROM public.user_exam_goals WHERE exam_id = %1$L) + (SELECT count(*) FROM public.profiles WHERE target_exam IN (%1$L, %2$L)) AS c'),
  ('study_plans',         'public.study_plans',
   'SELECT count(*) AS c FROM public.study_plans WHERE exam_id = %1$L'),
  ('study_plans_active',  'public.study_plans',
   'SELECT count(*) AS c FROM public.study_plans WHERE exam_id = %1$L AND status = ''active'''),
  ('mock_tests',          'public.mock_tests',
   'SELECT count(*) AS c FROM public.mock_tests WHERE exam_id = %1$L'),
  ('pyq_papers',          'public.pyq_papers',
   'SELECT count(*) AS c FROM public.pyq_papers WHERE exam_id = %1$L'),
  ('pyq_questions',       'public.pyq_questions',
   'SELECT count(*) AS c FROM public.pyq_questions q JOIN public.pyq_papers p ON p.id = q.pyq_paper_id WHERE p.exam_id = %1$L'),
  ('topics_covered',      'public.exam_topic_coverage',
   'SELECT count(*) AS c FROM public.exam_topic_coverage WHERE exam_id = %1$L'),
  ('phases',              'public.exam_phases',
   'SELECT count(*) AS c FROM public.exam_phases WHERE exam_id = %1$L'),
  ('cycles',              'public.exam_cycles',
   'SELECT count(*) AS c FROM public.exam_cycles WHERE exam_id = %1$L'),
  ('cycles_dated',        'public.exam_cycles',
   'SELECT count(*) AS c FROM public.exam_cycles WHERE exam_id = %1$L AND year IS NOT NULL'),
  ('eligibility_rules',   'public.exam_eligibility_rules',
   'SELECT count(*) AS c FROM public.exam_eligibility_rules WHERE exam_id = %1$L'),
  ('eligibility_pack_imports', 'public.eligibility_pack_imports',
   'SELECT count(*) AS c FROM public.eligibility_pack_imports WHERE exam_id = %1$L'),
  ('pattern_pack_imports', 'public.pattern_pack_imports',
   'SELECT count(*) AS c FROM public.pattern_pack_imports WHERE exam_id = %1$L'),
  ('competition_metrics', 'public.exam_competition_metrics',
   'SELECT count(*) AS c FROM public.exam_competition_metrics WHERE exam_id = %1$L')
),
counted AS (
  SELECT s.pair, s.role, e.slug, e.is_active, p.label,
         CASE WHEN to_regclass(p.tbl) IS NULL THEN NULL
              ELSE (xpath('/row/c/text()', query_to_xml(
                      format(p.q, e.id, e.slug), false, true, '')))[1]::text::bigint
         END AS n
  FROM slugs s
  JOIN public.exams e ON e.slug = s.slug
  CROSS JOIN probes p
)
SELECT pair, role, slug, is_active,
       max(n) FILTER (WHERE label = 'user_targets')             AS user_targets,
       max(n) FILTER (WHERE label = 'study_plans')              AS study_plans,
       max(n) FILTER (WHERE label = 'study_plans_active')       AS study_plans_active,
       max(n) FILTER (WHERE label = 'mock_tests')               AS mock_tests,
       max(n) FILTER (WHERE label = 'pyq_papers')               AS pyq_papers,
       max(n) FILTER (WHERE label = 'pyq_questions')            AS pyq_questions,
       max(n) FILTER (WHERE label = 'topics_covered')           AS topics_covered,
       max(n) FILTER (WHERE label = 'phases')                   AS phases,
       max(n) FILTER (WHERE label = 'cycles')                   AS cycles,
       max(n) FILTER (WHERE label = 'cycles_dated')             AS cycles_dated,
       max(n) FILTER (WHERE label = 'eligibility_rules')        AS eligibility_rules,
       max(n) FILTER (WHERE label = 'eligibility_pack_imports') AS eligibility_pack_imports,
       max(n) FILTER (WHERE label = 'pattern_pack_imports')     AS pattern_pack_imports,
       max(n) FILTER (WHERE label = 'competition_metrics')      AS competition_metrics
FROM counted
GROUP BY pair, role, slug, is_active
ORDER BY pair, role DESC, slug;

-- ── Query 5: the decision 364 reaches for each pair ──────────────────────────────────────
-- The same rule as the migration: user = rows in FK tables that have a user_id column, plus
-- user_exam_goals and profiles.target_exam; content = rows in every other FK table.
-- BEFORE 364, expected: decision = 'retire' on all seven rows. Any 'skip: …' row means the
-- repo's recommendation does not hold on production for that pair: 364 leaves it untouched;
-- see "When a pair is skipped" in the audit.
-- AFTER 364, expected: 'no-op: already retired' wherever it read 'retire' before.
WITH pairs(retire_slug, keep_slug) AS (VALUES
  ('gujarat-gas-gcs-class-i-ii-combined-competitive-exam', 'gujarat-gpsc-class-1-2'),
  ('gujarat-class-iii-deputy-section-officer-mamlatdar-officer-exams', 'gujarat-gpsc-dyso-deputy-mamlatdar'),
  ('maharashtra-maharashtra-civil-services-gazetted-combined-preliminary-examination', 'maharashtra-mpsc-rajyaseva-maharashtra-civil-services'),
  ('maharashtra-state-services-main-examination', 'maharashtra-mpsc-rajyaseva-maharashtra-civil-services'),
  ('uttar-pradesh-combined-state-upper-subordinate-services-pcs', 'uttar-pradesh-uppsc-pcs'),
  ('rajasthan-ras-rts-combined-competitive-exam', 'rajasthan-rpsc-rajasthan-administrative-service-ras'),
  ('madhya-pradesh-state-service-examination', 'madhya-pradesh-mppsc-state-service-exam')
),
refs AS (
  SELECT DISTINCT x.tbl, x.col, x.user_data
  FROM (
    SELECT c.conrelid::regclass::text AS tbl, a.attname::text AS col,
           EXISTS (SELECT 1 FROM pg_attribute u
                   WHERE u.attrelid = c.conrelid AND u.attname = 'user_id'
                     AND NOT u.attisdropped) AS user_data
    FROM pg_constraint c
    JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = c.conkey[1]
    WHERE c.contype = 'f' AND c.confrelid = 'public.exams'::regclass
      AND array_length(c.conkey, 1) = 1
    UNION ALL
    SELECT to_regclass('public.user_exam_goals')::text, 'exam_id', true
    WHERE to_regclass('public.user_exam_goals') IS NOT NULL
  ) x
),
involved AS (
  SELECT e.id, e.slug, e.is_active, e.conducting_organization_id
  FROM public.exams e
  WHERE e.slug IN (SELECT retire_slug FROM pairs UNION SELECT keep_slug FROM pairs)
),
totals AS (
  SELECT i.id,
         coalesce(sum(n.n) FILTER (WHERE r.user_data), 0)
           + (xpath('/row/c/text()', query_to_xml(
                format('SELECT count(*) AS c FROM public.profiles WHERE target_exam IN (%L, %L)',
                       i.id, i.slug), false, true, '')))[1]::text::bigint AS user_rows,
         coalesce(sum(n.n) FILTER (WHERE NOT r.user_data), 0) AS content_rows
  FROM involved i
  CROSS JOIN refs r
  CROSS JOIN LATERAL (
    SELECT (xpath('/row/c/text()', query_to_xml(
              format('SELECT count(*) AS c FROM %s WHERE %I = %L', r.tbl, r.col, i.id),
              false, true, '')))[1]::text::bigint AS n
  ) n
  GROUP BY i.id, i.slug
)
SELECT p.retire_slug, p.keep_slug,
       rt.user_rows AS retire_user, rt.content_rows AS retire_content,
       kt.user_rows AS keep_user,   kt.content_rows AS keep_content,
       CASE
         WHEN r.id IS NULL OR k.id IS NULL THEN 'skip: row absent'
         WHEN NOT r.is_active THEN 'no-op: already retired'
         WHEN NOT k.is_active THEN 'skip: canonical row is not active'
         WHEN r.conducting_organization_id IS NOT NULL
              AND k.conducting_organization_id IS NOT NULL
              AND r.conducting_organization_id <> k.conducting_organization_id
           THEN 'skip: different conducting organizations'
         WHEN rt.user_rows > kt.user_rows THEN 'skip: retire row holds more user data'
         WHEN rt.user_rows = kt.user_rows AND rt.content_rows > kt.content_rows
           THEN 'skip: retire row holds more registry content'
         ELSE 'retire'
       END AS decision
FROM pairs p
LEFT JOIN involved r ON r.slug = p.retire_slug
LEFT JOIN involved k ON k.slug = p.keep_slug
LEFT JOIN totals rt ON rt.id = r.id
LEFT JOIN totals kt ON kt.id = k.id
ORDER BY p.retire_slug;

ROLLBACK;
