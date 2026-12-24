-- REG-DEDUP-2 -- census, run BEFORE applying migration 366. READ-ONLY. NOT EXECUTED BY AUTHOR.
-- Each block below is ONE statement (one SELECT). Paste and run them one at a time.
-- Report: docs/audits/REG-DEDUP-2.md.

-- ── Block 1: the rows ────────────────────────────────────────────────────────────────────
-- Expected: 12 rows, all is_active = true. ABSENT = 366 skips that row.
WITH slugs(role, slug) AS (VALUES
  ('hide', 'bihar-integrated-combined-competitive-examination'),
  ('hide', 'rajasthan-rajasthan-state-and-subordinate-services'),
  ('umbrella', 'national-state-police-constable-si-exams'),
  ('umbrella', 'national-state-teacher-eligibility-tests-tets'),
  ('umbrella', 'national-state-teacher-recruitment-exams'),
  ('umbrella', 'national-high-court-district-court-exams'),
  ('combined', 'national-rrb-je-alp-technician'),
  ('keep', 'bihar-bpsc-combined-competitive-examination-cce'),
  ('keep', 'rajasthan-rpsc-rajasthan-administrative-service-ras'),
  ('split', 'national-rrb-junior-engineer-je'),
  ('split', 'national-rrb-assistant-loco-pilot-alp'),
  ('split', 'national-rrb-technician')
)
SELECT s.role, s.slug, e.id, e.name, coalesce(e.is_active::text, 'ABSENT') AS is_active,
       e.management_mode, o.name AS conducting_body
FROM slugs s
LEFT JOIN public.exams e ON e.slug = s.slug
LEFT JOIN public.organizations o ON o.id = e.conducting_organization_id
ORDER BY s.role, s.slug;

-- ── Block 2: every row that references one of the 7 exams ────────────────────────────────
-- Read from the catalog: every column with an FK onto public.exams, plus every exam_id /
-- target_exam / target_exams / exam_slug column without one. One row per reference found.
-- learner_visible: 'yes: own data' = the learner's own row; 'yes: published' = published_rows
-- are readable on learner pages; 'no: unpublished' = only review drafts; 'no: no publish flag' =
-- the table has no review column (phases, streams, imports): seen only through a published row.
WITH slugs(slug) AS (VALUES
  ('bihar-integrated-combined-competitive-examination'),
  ('rajasthan-rajasthan-state-and-subordinate-services'),
  ('national-state-police-constable-si-exams'),
  ('national-state-teacher-eligibility-tests-tets'),
  ('national-state-teacher-recruitment-exams'),
  ('national-high-court-district-court-exams'),
  ('national-rrb-je-alp-technician')
),
cols AS (
  SELECT c.oid AS tbl, a.attname::text AS col, (t.typcategory = 'A') AS is_array
  FROM pg_class c
  JOIN pg_namespace ns ON ns.oid = c.relnamespace AND ns.nspname = 'public'
  JOIN pg_attribute a ON a.attrelid = c.oid AND a.attnum > 0 AND NOT a.attisdropped
  JOIN pg_type t ON t.oid = a.atttypid
  WHERE c.relkind IN ('r', 'p') AND NOT c.relispartition
    AND (a.attname IN ('exam_id', 'target_exam', 'target_exams', 'exam_slug')
         OR EXISTS (SELECT 1 FROM pg_constraint k
                    WHERE k.conrelid = c.oid AND k.contype = 'f'
                      AND k.confrelid = 'public.exams'::regclass AND k.conkey = ARRAY[a.attnum]))
),
refs AS (
  SELECT x.tbl, x.col, x.is_array,
         (EXISTS (SELECT 1 FROM pg_attribute u
                  WHERE u.attrelid = x.tbl AND u.attname = 'user_id' AND NOT u.attisdropped)
          OR x.tbl = to_regclass('public.profiles')) AS is_user,
         coalesce((SELECT string_agg(format(
                     '%I::text IN (''verified'',''reviewed'',''locked'',''published'')',
                     s.attname), ' OR ' ORDER BY s.attname)
                   FROM pg_attribute s
                   WHERE s.attrelid = x.tbl AND NOT s.attisdropped
                     AND s.attname IN ('reviewer_status', 'trust_status', 'publish_status')),
                  'false') AS published
  FROM cols x
),
counted AS (
  SELECT e.slug, r.*,
         query_to_xml(format(
           CASE WHEN r.is_array
             THEN 'SELECT count(*) AS n, count(*) FILTER (WHERE %1$s) AS p FROM %2$s WHERE %3$I::text[] && ARRAY[%4$L, %5$L]'
             ELSE 'SELECT count(*) AS n, count(*) FILTER (WHERE %1$s) AS p FROM %2$s WHERE %3$I::text IN (%4$L, %5$L)'
           END, r.published, r.tbl::regclass, r.col, e.id, e.slug), false, true, '') AS x
  FROM slugs s
  JOIN public.exams e ON e.slug = s.slug
  CROSS JOIN refs r
),
nums AS (
  SELECT slug, tbl, col, is_user, published,
         (xpath('/row/n/text()', x))[1]::text::bigint AS n,
         (xpath('/row/p/text()', x))[1]::text::bigint AS p
  FROM counted
)
SELECT slug, tbl::regclass::text AS referencing_table, col AS column_name,
       n AS row_count, p AS published_rows,
       CASE WHEN is_user THEN 'yes: own data'
            WHEN p > 0 THEN 'yes: published'
            WHEN published = 'false' THEN 'no: no publish flag'
            ELSE 'no: unpublished' END AS learner_visible
FROM nums
WHERE n > 0
ORDER BY slug, is_user DESC, p DESC, n DESC, referencing_table;

-- ── Block 3: learners whose exam is one of the 7 ─────────────────────────────────────────
-- Expected: zeros. A learner may appear in several columns.
WITH slugs(slug) AS (VALUES
  ('bihar-integrated-combined-competitive-examination'),
  ('rajasthan-rajasthan-state-and-subordinate-services'),
  ('national-state-police-constable-si-exams'),
  ('national-state-teacher-eligibility-tests-tets'),
  ('national-state-teacher-recruitment-exams'),
  ('national-high-court-district-court-exams'),
  ('national-rrb-je-alp-technician')
)
SELECT e.slug,
       (SELECT count(*) FROM public.profiles p WHERE p.target_exam = e.id::text)   AS target_exam_by_id,
       (SELECT count(*) FROM public.profiles p WHERE p.target_exam = e.slug)       AS target_exam_by_slug,
       (SELECT count(*) FROM public.aspirant_preferences a WHERE e.slug = ANY (a.target_exams)) AS tracked_exam,
       (SELECT count(*) FROM public.study_plans sp
        WHERE sp.status = 'active' AND (sp.exam_id = e.id
              OR (sp.exam_id IS NULL AND sp.target_exam IN (e.id::text, e.slug)))) AS active_plans,
       (SELECT count(*) FROM public.mock_tests m WHERE m.exam_id = e.id)           AS mock_tests
FROM slugs s
JOIN public.exams e ON e.slug = s.slug
ORDER BY e.slug;

-- ── Block 4: the cycles of the combined RRB row and of the three separate rows ───────────
-- The evidence for keeping the combined row (D2): cycles and competition rows a learner reads
-- there that the separate rows do not have. metric_metadata carries their year labels.
SELECT e.slug, c.id AS cycle_id, c.cycle_name, c.year, c.status, c.reviewer_status,
       (SELECT count(*) FROM public.exam_phases p WHERE p.exam_cycle_id = c.id) AS phases,
       count(m.id) AS competition_rows,
       count(m.id) FILTER (WHERE m.reviewer_status IN ('reviewed', 'locked')) AS competition_rows_visible,
       jsonb_agg(DISTINCT m.metadata) FILTER (WHERE m.metadata <> '{}'::jsonb) AS metric_metadata
FROM public.exams e
JOIN public.exam_cycles c ON c.exam_id = e.id
LEFT JOIN public.exam_competition_metrics m ON m.exam_cycle_id = c.id
WHERE e.slug IN ('national-rrb-je-alp-technician', 'national-rrb-junior-engineer-je', 'national-rrb-assistant-loco-pilot-alp', 'national-rrb-technician')
GROUP BY e.slug, c.id, c.cycle_name, c.year, c.status, c.reviewer_status
ORDER BY e.slug, c.year DESC NULLS LAST, c.cycle_name;

-- ── Block 5: the decision migration 366 reaches for each row ─────────────────────────────
-- Same rule as the migration. Expected: decision = 'hide' on all six rows. A 'skip: …' row is
-- left active by 366: see "When a row is skipped" in the report.
WITH pairs(hide_slug, keep_slug) AS (VALUES
  ('bihar-integrated-combined-competitive-examination', 'bihar-bpsc-combined-competitive-examination-cce'),
  ('rajasthan-rajasthan-state-and-subordinate-services', 'rajasthan-rpsc-rajasthan-administrative-service-ras'),
  ('national-state-police-constable-si-exams', NULL::text),
  ('national-state-teacher-eligibility-tests-tets', NULL),
  ('national-state-teacher-recruitment-exams', NULL),
  ('national-high-court-district-court-exams', NULL)
),
refs AS (
  SELECT DISTINCT x.tbl, x.col,
         EXISTS (SELECT 1 FROM pg_attribute u
                 WHERE u.attrelid = x.tbl AND u.attname = 'user_id' AND NOT u.attisdropped) AS is_user,
         coalesce((SELECT string_agg(format(
                     '%I::text IN (''verified'',''reviewed'',''locked'',''published'')',
                     s.attname), ' OR ' ORDER BY s.attname)
                   FROM pg_attribute s
                   WHERE s.attrelid = x.tbl AND NOT s.attisdropped
                     AND s.attname IN ('reviewer_status', 'trust_status', 'publish_status')),
                  'false') AS published
  FROM (
    SELECT c.conrelid AS tbl, a.attname::text AS col
    FROM pg_constraint c
    JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = c.conkey[1]
    WHERE c.contype = 'f' AND c.confrelid = 'public.exams'::regclass
      AND array_length(c.conkey, 1) = 1
    UNION ALL
    SELECT to_regclass('public.user_exam_goals')::oid, 'exam_id'
    WHERE to_regclass('public.user_exam_goals') IS NOT NULL
  ) x
),
involved AS (
  SELECT e.id, e.slug, e.is_active, e.conducting_organization_id
  FROM public.exams e
  WHERE e.slug IN (SELECT hide_slug FROM pairs UNION SELECT keep_slug FROM pairs)
),
counted AS (
  SELECT i.id, r.is_user,
         query_to_xml(format('SELECT count(*) AS n, count(*) FILTER (WHERE %s) AS p FROM %s WHERE %I = %L',
                             r.published, r.tbl::regclass, r.col, i.id), false, true, '') AS x
  FROM involved i CROSS JOIN refs r
),
totals AS (
  SELECT i.id,
         (SELECT coalesce(sum((xpath('/row/n/text()', c.x))[1]::text::bigint), 0) FROM counted c WHERE c.id = i.id AND c.is_user)
           + (SELECT count(*) FROM public.profiles WHERE target_exam IN (i.id::text, i.slug)) AS user_rows,
         (SELECT count(*) FROM public.aspirant_preferences WHERE i.slug = ANY (target_exams))
           + (SELECT count(*) FROM public.study_plans
              WHERE exam_id IS NULL AND target_exam IN (i.id::text, i.slug)) AS tracked_rows,
         (SELECT coalesce(sum((xpath('/row/n/text()', c.x))[1]::text::bigint), 0) FROM counted c WHERE c.id = i.id AND NOT c.is_user) AS content_rows,
         (SELECT coalesce(sum((xpath('/row/p/text()', c.x))[1]::text::bigint), 0) FROM counted c WHERE c.id = i.id AND NOT c.is_user) AS published_rows
  FROM involved i
)
SELECT p.hide_slug, coalesce(p.keep_slug, '(umbrella)') AS keep_slug,
       ht.user_rows AS hide_user, ht.tracked_rows AS hide_tracked,
       ht.content_rows AS hide_content, ht.published_rows AS hide_published,
       kt.user_rows AS keep_user, kt.content_rows AS keep_content,
       CASE
         WHEN h.id IS NULL OR (p.keep_slug IS NOT NULL AND k.id IS NULL) THEN 'skip: row absent'
         WHEN NOT h.is_active THEN 'no-op: already hidden'
         WHEN p.keep_slug IS NULL AND ht.user_rows + ht.tracked_rows > 0 THEN 'skip: umbrella row is used by a learner'
         WHEN p.keep_slug IS NULL AND ht.published_rows > 0 THEN 'skip: umbrella row holds published content'
         WHEN p.keep_slug IS NULL THEN 'hide'
         WHEN NOT k.is_active THEN 'skip: canonical row is not active'
         WHEN h.conducting_organization_id IS NOT NULL
              AND k.conducting_organization_id IS NOT NULL
              AND h.conducting_organization_id <> k.conducting_organization_id
           THEN 'skip: different conducting organizations'
         WHEN ht.user_rows > kt.user_rows THEN 'skip: hide row holds more user data'
         WHEN ht.user_rows = kt.user_rows AND ht.content_rows > kt.content_rows
           THEN 'skip: hide row holds more registry content'
         ELSE 'hide'
       END AS decision
FROM pairs p
LEFT JOIN involved h ON h.slug = p.hide_slug
LEFT JOIN involved k ON k.slug = p.keep_slug
LEFT JOIN totals ht ON ht.id = h.id
LEFT JOIN totals kt ON kt.id = k.id
ORDER BY p.hide_slug;
