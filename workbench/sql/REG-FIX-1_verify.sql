-- REG-FIX-1 — operator verification for migration 312_reg_fix_1_registry_data.sql
--
-- RUN EACH QUERY SEPARATELY. The Supabase SQL editor shows only the last result
-- of a multi-statement run, so pasting this whole file shows you the last query
-- and nothing else. Select one query at a time and run it.
--
-- Read-only: SELECTs only. Run as the dashboard/service role (these read
-- registry tables directly, not through RLS).
--
-- Query 0 and 0b run BEFORE applying the migration.
-- Queries 1–5 run AFTER and each return ONE row: (check_name, pass, detail).
--   pass = true  -> the check holds.
--   pass = false -> `detail` names what is still wrong.
-- Query 6 lists the downgraded cycles, for the evidence record.


-- ── Query 0 ── PRE-APPLY: aspirants targeting an exam about to be deactivated ─
-- Every `rows` value must be 0 before the migration is applied. Target-exam
-- storage: user_exam_goals.exam_id (uuid, no FK), profiles.target_exam (text:
-- exam uuid, or a legacy slug), aspirant_preferences.target_exams (text[] of
-- exam ids), study_plans.exam_id / study_plans.target_exam.
WITH d2 AS (
  SELECT id, slug FROM public.exams
  WHERE slug IN (
    'delhi-ailet', 'national-cat-common-admission-test', 'national-clat-ug-pg',
    'national-cmat-common-management-admission-test',
    'national-cuet-postgraduate-cuet-pg', 'national-cuet-undergraduate-cuet-ug',
    'national-iit-jam', 'national-jee-advanced', 'national-jee-main', 'national-jest',
    'national-mat-management-aptitude-test', 'national-neet-undergraduate-neet-ug',
    'national-nid-dat', 'national-nift-entrance', 'national-xat-xavier-aptitude-test',
    'national-gate-graduate-aptitude-test-in-engineering', 'nabard-grade-a')
)
SELECT d2.slug,
       'user_exam_goals.exam_id' AS storage,
       (SELECT count(*) FROM public.user_exam_goals g WHERE g.exam_id = d2.id) AS rows
FROM d2
UNION ALL
SELECT d2.slug, 'profiles.target_exam',
       (SELECT count(*) FROM public.profiles p
         WHERE p.target_exam IN (d2.id::text, d2.slug))
FROM d2
UNION ALL
SELECT d2.slug, 'aspirant_preferences.target_exams',
       (SELECT count(*) FROM public.aspirant_preferences ap
         WHERE ap.target_exams && ARRAY[d2.id::text, d2.slug])
FROM d2
UNION ALL
SELECT d2.slug, 'study_plans.exam_id / target_exam',
       (SELECT count(*) FROM public.study_plans sp
         WHERE sp.exam_id = d2.id OR sp.target_exam IN (d2.id::text, d2.slug))
FROM d2
ORDER BY rows DESC, slug, storage;


-- ── Query 0b ── PRE-APPLY: the migration's own guards, previewed ─────────────
-- Any row returned here means the migration will refuse to run (it raises and
-- rolls back). No rows = guards will pass.
SELECT 'rename target name already held by another org' AS problem, o.id::text AS detail
FROM public.organizations o
WHERE (o.name = 'Union Public Service Commission'
       AND o.id <> '93c40cb4-363a-42f9-a35e-76c08d262c3c')
   OR (o.name = 'Institute of Banking Personnel Selection'
       AND o.id <> '7e4f20e4-7520-460e-8ecd-2e2059afbf3e')
UNION ALL
SELECT 'state-prefix exam count differs from D1',
       format('%s* expected %s found %s', p.prefix, p.expected,
              (SELECT count(*) FROM public.exams e WHERE left(e.slug, length(p.prefix)) = p.prefix))
FROM (VALUES ('arunachal-pradesh-', 6), ('goa-', 5), ('kerala-', 6), ('telangana-', 6))
  AS p(prefix, expected)
WHERE (SELECT count(*) FROM public.exams e WHERE left(e.slug, length(p.prefix)) = p.prefix)
      <> p.expected
UNION ALL
SELECT 'D1 exam sits on an org that is neither NULL, the target, nor the known-wrong org',
       format('%s -> %s', e.slug, o.name)
FROM public.exams e
JOIN public.organizations o ON o.id = e.conducting_organization_id
WHERE (left(e.slug, 18) = 'arunachal-pradesh-'
       AND o.name NOT IN ('Arunachal Pradesh Public Service Commission', 'Andhra Pradesh Public Service Commission'))
   OR (left(e.slug, 4) = 'goa-'
       AND o.name NOT IN ('Goa Public Service Commission', 'Gujarat Public Service Commission'))
   OR (left(e.slug, 7) = 'kerala-'
       AND o.name NOT IN ('Kerala Public Service Commission', 'Karnataka Public Service Commission'))
   OR (left(e.slug, 10) = 'telangana-'
       AND o.name NOT IN ('Telangana Public Service Commission', 'Tripura Public Service Commission'))
   OR (e.slug = 'maharashtra-mpsc-rajyaseva-maharashtra-civil-services'
       AND o.id <> 'be687a2e-0de0-40c3-8554-60f50db56410')
   OR (e.slug = 'national-nabard-grade-a' AND o.id <> 'a82b8ff2-adfe-4479-bfdc-a113f63fc8b0')
   OR (e.slug = 'national-rbi-assistant' AND o.id <> '37b56cb0-04dc-4eba-98cb-5a66450cefbc')
   OR (e.slug IN ('ibps-po', 'national-ibps-clerk', 'national-ibps-rrb-office-assistant',
                  'national-ibps-rrb-officer-scale-i-ii-iii')
       AND o.id <> '7e4f20e4-7520-460e-8ecd-2e2059afbf3e')
   OR (e.slug IN ('national-ssc-combined-graduate-level-cgl',
                  'national-ssc-combined-higher-secondary-level-chsl',
                  'national-ssc-cpo-delhi-police-capf-sub-inspector',
                  'national-ssc-gd-constable', 'national-ssc-multi-tasking-staff-mts-havaldar')
       AND o.name <> 'Staff Selection Commission')
   OR (e.slug IN ('rrb-ntpc', 'national-rrb-group-d-level-1', 'national-rrb-je-alp-technician')
       AND o.name <> 'Railway Recruitment Boards')
   OR (e.slug = 'national-lic-aao-ado' AND o.name <> 'Life Insurance Corporation of India')
   OR (e.slug IN ('sbi-po', 'national-sbi-clerk-junior-associate') AND o.name <> 'State Bank of India')
   OR (e.slug IN ('national-ugc-net', 'national-csir-ugc-net') AND o.name <> 'National Testing Agency')
   OR (e.slug = 'national-ctet-central-teacher-eligibility-test'
       AND o.name <> 'Central Board of Secondary Education');


-- ── Query 1 ── POST: every D1 exam sits on its mapped conducting org ─────────
WITH expected(slug_or_prefix, is_prefix, org_name) AS (VALUES
  ('arunachal-pradesh-', true,  'Arunachal Pradesh Public Service Commission'),
  ('goa-',               true,  'Goa Public Service Commission'),
  ('kerala-',            true,  'Kerala Public Service Commission'),
  ('telangana-',         true,  'Telangana Public Service Commission'),
  ('maharashtra-mpsc-rajyaseva-maharashtra-civil-services', false, 'Maharashtra Public Service Commission'),
  ('national-nabard-grade-a', false, 'National Bank for Agriculture and Rural Development'),
  ('national-rbi-assistant',  false, 'Reserve Bank of India'),
  ('ibps-po',                                  false, 'Institute of Banking Personnel Selection'),
  ('national-ibps-clerk',                      false, 'Institute of Banking Personnel Selection'),
  ('national-ibps-rrb-office-assistant',       false, 'Institute of Banking Personnel Selection'),
  ('national-ibps-rrb-officer-scale-i-ii-iii', false, 'Institute of Banking Personnel Selection'),
  ('national-ssc-combined-graduate-level-cgl',          false, 'Staff Selection Commission'),
  ('national-ssc-combined-higher-secondary-level-chsl', false, 'Staff Selection Commission'),
  ('national-ssc-cpo-delhi-police-capf-sub-inspector',  false, 'Staff Selection Commission'),
  ('national-ssc-gd-constable',                         false, 'Staff Selection Commission'),
  ('national-ssc-multi-tasking-staff-mts-havaldar',     false, 'Staff Selection Commission'),
  ('rrb-ntpc',                       false, 'Railway Recruitment Boards'),
  ('national-rrb-group-d-level-1',   false, 'Railway Recruitment Boards'),
  ('national-rrb-je-alp-technician', false, 'Railway Recruitment Boards'),
  ('national-lic-aao-ado',           false, 'Life Insurance Corporation of India'),
  ('sbi-po',                              false, 'State Bank of India'),
  ('national-sbi-clerk-junior-associate', false, 'State Bank of India'),
  ('national-ugc-net',      false, 'National Testing Agency'),
  ('national-csir-ugc-net', false, 'National Testing Agency'),
  ('national-ctet-central-teacher-eligibility-test', false, 'Central Board of Secondary Education')
),
resolved AS (
  SELECT e.slug, x.org_name AS expected_org, o.name AS actual_org
  FROM expected x
  JOIN public.exams e
    ON (x.is_prefix AND left(e.slug, length(x.slug_or_prefix)) = x.slug_or_prefix)
    OR (NOT x.is_prefix AND e.slug = x.slug_or_prefix)
  LEFT JOIN public.organizations o ON o.id = e.conducting_organization_id
)
SELECT
  'd1_exams_on_mapped_org' AS check_name,
  count(*) = 44 AND count(*) FILTER (WHERE actual_org IS DISTINCT FROM expected_org) = 0 AS pass,
  format('%s of 44 exams resolved; wrong: %s', count(*),
         coalesce(string_agg(format('%s (%s)', slug, coalesce(actual_org, 'NULL')), '; ' ORDER BY slug)
                    FILTER (WHERE actual_org IS DISTINCT FROM expected_org), 'none')) AS detail
FROM resolved;


-- ── Query 2 ── POST: two orgs renamed, six orgs created ──────────────────────
SELECT
  'orgs_renamed_and_created' AS check_name,
  bool_and(ok) AS pass,
  coalesce(string_agg(label, '; ') FILTER (WHERE NOT ok), 'none') AS detail
FROM (
  SELECT 'UPSC org not renamed' AS label,
         EXISTS (SELECT 1 FROM public.organizations
                 WHERE id = '93c40cb4-363a-42f9-a35e-76c08d262c3c'
                   AND name = 'Union Public Service Commission') AS ok
  UNION ALL
  SELECT 'IBPS org not renamed',
         EXISTS (SELECT 1 FROM public.organizations
                 WHERE id = '7e4f20e4-7520-460e-8ecd-2e2059afbf3e'
                   AND name = 'Institute of Banking Personnel Selection')
  UNION ALL
  SELECT format('"%s" exists %s time(s), expected 1', n.name,
                (SELECT count(*) FROM public.organizations o WHERE o.name = n.name)),
         (SELECT count(*) FROM public.organizations o WHERE o.name = n.name) = 1
  FROM (VALUES
    ('Staff Selection Commission'), ('Railway Recruitment Boards'),
    ('Life Insurance Corporation of India'), ('State Bank of India'),
    ('National Testing Agency'), ('Central Board of Secondary Education'),
    ('Union Public Service Commission'), ('Institute of Banking Personnel Selection')
  ) AS n(name)
) c;


-- ── Query 3 ── POST: every D2 exam (and rbi-test-exam) is inactive ───────────
SELECT
  'd2_exams_inactive' AS check_name,
  count(*) = 18 AND count(*) FILTER (WHERE is_active) = 0 AS pass,
  format('%s of 18 slugs found; still active: %s', count(*),
         coalesce(string_agg(slug, ', ' ORDER BY slug) FILTER (WHERE is_active), 'none')) AS detail
FROM public.exams
WHERE slug IN (
  'delhi-ailet', 'national-cat-common-admission-test', 'national-clat-ug-pg',
  'national-cmat-common-management-admission-test',
  'national-cuet-postgraduate-cuet-pg', 'national-cuet-undergraduate-cuet-ug',
  'national-iit-jam', 'national-jee-advanced', 'national-jee-main', 'national-jest',
  'national-mat-management-aptitude-test', 'national-neet-undergraduate-neet-ug',
  'national-nid-dat', 'national-nift-entrance', 'national-xat-xavier-aptitude-test',
  'national-gate-graduate-aptitude-test-in-engineering', 'nabard-grade-a',
  'rbi-test-exam');


-- ── Query 4 ── POST: no undated, unsourced, unreferenced cycle is verified ───
-- "Unreferenced" = no row in any table with an FK onto exam_cycles. The audit
-- rows are the proof of which cycles moved, so a cycle the migration downgraded
-- is by definition one that had no dependents at apply time.
SELECT
  'no_verified_placeholder_cycle_without_dependents' AS check_name,
  count(*) = 0 AS pass,
  coalesce(string_agg(format('%s / %s', e.slug, ec.cycle_name), '; ' ORDER BY e.slug), 'none') AS detail
FROM public.exam_cycles ec
JOIN public.exams e ON e.id = ec.exam_id
WHERE ec.reviewer_status = 'verified'
  AND ec.notification_date IS NULL AND ec.application_start IS NULL
  AND ec.application_end IS NULL AND ec.exam_start IS NULL AND ec.source_url IS NULL
  AND NOT EXISTS (SELECT 1 FROM public.exam_phases x WHERE x.exam_cycle_id = ec.id)
  AND NOT EXISTS (SELECT 1 FROM public.exam_topic_coverage x WHERE x.exam_cycle_id = ec.id)
  AND NOT EXISTS (SELECT 1 FROM public.syllabus_documents x WHERE x.exam_cycle_id = ec.id)
  AND NOT EXISTS (SELECT 1 FROM public.syllabus_topic_mentions x WHERE x.exam_cycle_id = ec.id)
  AND NOT EXISTS (SELECT 1 FROM public.pyq_papers x WHERE x.exam_cycle_id = ec.id)
  AND NOT EXISTS (SELECT 1 FROM public.exam_topic_score_snapshots x WHERE x.exam_cycle_id = ec.id)
  AND NOT EXISTS (SELECT 1 FROM public.study_plans x WHERE x.exam_cycle_id = ec.id)
  AND NOT EXISTS (SELECT 1 FROM public.study_tasks x WHERE x.exam_cycle_id = ec.id)
  AND NOT EXISTS (SELECT 1 FROM public.mock_tests x WHERE x.exam_cycle_id = ec.id)
  AND NOT EXISTS (SELECT 1 FROM public.exam_competition_metrics x WHERE x.exam_cycle_id = ec.id)
  AND NOT EXISTS (SELECT 1 FROM public.exam_policy_updates x WHERE x.exam_cycle_id = ec.id)
  AND NOT EXISTS (SELECT 1 FROM public.exam_registry_actions x WHERE x.exam_cycle_id = ec.id)
  AND NOT EXISTS (SELECT 1 FROM public.writing_prompts x WHERE x.exam_cycle_id = ec.id)
  AND NOT EXISTS (SELECT 1 FROM public.exam_descriptive_requirements x WHERE x.exam_cycle_id = ec.id)
  AND NOT EXISTS (SELECT 1 FROM public.exam_document_evidence x WHERE x.exam_cycle_id = ec.id)
  AND NOT EXISTS (SELECT 1 FROM public.exam_document_evidence_roles x WHERE x.exam_cycle_id = ec.id)
  AND NOT EXISTS (SELECT 1 FROM public.exam_evidence_requirement_overrides x WHERE x.exam_cycle_id = ec.id)
  AND NOT EXISTS (SELECT 1 FROM public.exam_candidate_counts x WHERE x.exam_cycle_id = ec.id)
  AND NOT EXISTS (SELECT 1 FROM public.exam_cycle_streams x WHERE x.exam_cycle_id = ec.id);


-- ── Query 5 ── POST: no cycle with dependents was downgraded ─────────────────
-- Expected from REG-FIX-1-OP0: the placeholder cycles referenced by 12
-- pyq_papers, 2 exam_phases, 1 exam_cycle_streams and 1 syllabus_documents row
-- are still verified.
SELECT
  'no_downgraded_cycle_has_dependents' AS check_name,
  count(*) = 0 AS pass,
  coalesce(string_agg(a.entity_id, ', '), 'none') AS detail
FROM public.admin_audit_logs a
WHERE a.action = 'registry.reg_fix_1.cycle_downgrade'
  AND (
       EXISTS (SELECT 1 FROM public.pyq_papers x WHERE x.exam_cycle_id::text = a.entity_id)
    OR EXISTS (SELECT 1 FROM public.exam_phases x WHERE x.exam_cycle_id::text = a.entity_id)
    OR EXISTS (SELECT 1 FROM public.exam_cycle_streams x WHERE x.exam_cycle_id::text = a.entity_id)
    OR EXISTS (SELECT 1 FROM public.syllabus_documents x WHERE x.exam_cycle_id::text = a.entity_id)
    OR EXISTS (SELECT 1 FROM public.syllabus_topic_mentions x WHERE x.exam_cycle_id::text = a.entity_id)
    OR EXISTS (SELECT 1 FROM public.exam_topic_coverage x WHERE x.exam_cycle_id::text = a.entity_id)
    OR EXISTS (SELECT 1 FROM public.exam_topic_score_snapshots x WHERE x.exam_cycle_id::text = a.entity_id)
    OR EXISTS (SELECT 1 FROM public.study_plans x WHERE x.exam_cycle_id::text = a.entity_id)
    OR EXISTS (SELECT 1 FROM public.study_tasks x WHERE x.exam_cycle_id::text = a.entity_id)
    OR EXISTS (SELECT 1 FROM public.mock_tests x WHERE x.exam_cycle_id::text = a.entity_id)
    OR EXISTS (SELECT 1 FROM public.exam_competition_metrics x WHERE x.exam_cycle_id::text = a.entity_id)
    OR EXISTS (SELECT 1 FROM public.exam_policy_updates x WHERE x.exam_cycle_id::text = a.entity_id)
    OR EXISTS (SELECT 1 FROM public.exam_registry_actions x WHERE x.exam_cycle_id::text = a.entity_id)
    OR EXISTS (SELECT 1 FROM public.writing_prompts x WHERE x.exam_cycle_id::text = a.entity_id)
    OR EXISTS (SELECT 1 FROM public.exam_descriptive_requirements x WHERE x.exam_cycle_id::text = a.entity_id)
    OR EXISTS (SELECT 1 FROM public.exam_document_evidence x WHERE x.exam_cycle_id::text = a.entity_id)
    OR EXISTS (SELECT 1 FROM public.exam_document_evidence_roles x WHERE x.exam_cycle_id::text = a.entity_id)
    OR EXISTS (SELECT 1 FROM public.exam_evidence_requirement_overrides x WHERE x.exam_cycle_id::text = a.entity_id)
    OR EXISTS (SELECT 1 FROM public.exam_candidate_counts x WHERE x.exam_cycle_id::text = a.entity_id)
  );


-- ── Query 6 ── POST: cycles downgraded by REG-FIX-1 (evidence listing) ───────
SELECT e.slug AS exam_slug,
       ec.id AS cycle_id,
       ec.cycle_name,
       ec.reviewer_status AS status_now,
       a.created_at AS downgraded_at
FROM public.admin_audit_logs a
JOIN public.exam_cycles ec ON ec.id::text = a.entity_id
JOIN public.exams e ON e.id = ec.exam_id
WHERE a.action = 'registry.reg_fix_1.cycle_downgrade'
ORDER BY e.slug, ec.cycle_name;
