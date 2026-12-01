-- 312_reg_fix_1_registry_data.sql
-- REG-FIX-1 — registry data fix: conducting-org mapping, entrance-exam
-- deactivation, placeholder verified cycles -> draft.
--
-- Approved ONE-TIME exception to "registry identity changes go through the
-- operator UI only". DATA-FIX ONLY: no schema change, nothing is removed. The
-- only objects created are transaction-scoped temp tables.
--
-- One transaction, idempotent (a second apply changes nothing and writes no
-- audit rows). Any failed guard or self-check raises and rolls everything back.
--
-- D1 Org mapping:
--   Repoint (existing org ids):
--     arunachal-pradesh-* (6)  → 96ca8e0f-8bd7-4854-ab33-79f5fa133dc2  Arunachal Pradesh Public Service Commission
--     goa-* (5)                → 1a562d3c-d627-4745-9aa1-c3103833ff9c  Goa Public Service Commission
--     kerala-* (6)             → 9063e339-fff1-4126-9268-c5024a2fbb9b  Kerala Public Service Commission
--     telangana-* (6)          → 644d79cb-af21-44da-85ec-765eaeddc433  Telangana Public Service Commission
--     maharashtra-mpsc-rajyaseva-maharashtra-civil-services → be687a2e-0de0-40c3-8554-60f50db56410  Maharashtra Public Service Commission
--     national-nabard-grade-a  → a82b8ff2-adfe-4479-bfdc-a113f63fc8b0  National Bank for Agriculture and Rural Development
--     national-rbi-assistant   → 37b56cb0-04dc-4eba-98cb-5a66450cefbc  Reserve Bank of India
--     ibps-po, national-ibps-clerk, national-ibps-rrb-office-assistant,
--     national-ibps-rrb-officer-scale-i-ii-iii → 7e4f20e4-7520-460e-8ecd-2e2059afbf3e  (renamed below)
--   Rename:
--     93c40cb4-363a-42f9-a35e-76c08d262c3c  "UPSC exam calendar"      → "Union Public Service Commission"
--     7e4f20e4-7520-460e-8ecd-2e2059afbf3e  "IBPS tentative calendar" → "Institute of Banking Personnel Selection"
--   Create + assign:
--     "Staff Selection Commission"           ← national-ssc-combined-graduate-level-cgl,
--                                              national-ssc-combined-higher-secondary-level-chsl,
--                                              national-ssc-cpo-delhi-police-capf-sub-inspector,
--                                              national-ssc-gd-constable,
--                                              national-ssc-multi-tasking-staff-mts-havaldar
--     "Railway Recruitment Boards"           ← rrb-ntpc, national-rrb-group-d-level-1, national-rrb-je-alp-technician
--     "Life Insurance Corporation of India"  ← national-lic-aao-ado
--     "State Bank of India"                  ← sbi-po, national-sbi-clerk-junior-associate
--     "National Testing Agency"              ← national-ugc-net, national-csir-ugc-net
--     "Central Board of Secondary Education" ← national-ctet-central-teacher-eligibility-test
--   Leave NULL (multi-body umbrella rows): national-high-court-district-court-exams,
--     national-state-police-constable-si-exams, national-state-teacher-eligibility-tests-tets,
--     national-state-teacher-recruitment-exams. Deactivated entrance exams also stay NULL.
--
-- D2 Deactivate (is_active = false; management_mode is NOT touched — retire ≠ archive):
--   the 17 slugs in step S3. rbi-test-exam is already inactive: asserted only.
-- D3 exam_cycles.reviewer_status 'verified' → 'draft' where notification_date,
--   application_start, application_end, exam_start and source_url are all NULL
--   and NO table with an FK to public.exam_cycles references the cycle.
--   Migration 261's trg_exam_cycles_block_verified_material_edit permits a
--   direct demotion to draft; like review_exam_cycle(), the demotion clears the
--   reviewer stamp.
-- D4 Duplicate exams are untouched.
--
-- Audit: public.admin_audit_logs, one row per changed exam / organization /
-- cycle, notes = 'REG-FIX-1', actor_id NULL (no human actor in a migration).
-- Deliberately NOT public.exam_registry_actions: it requires report_id and
-- applied_by, and its exam_cycle_id FK would itself count as a D3 dependent.
--
-- Scope: this fix targets the PRODUCTION registry, identified by the two
-- organization ids being renamed. On any database that has neither (a fresh
-- local / CI / e2e database built from migrations) the migration raises a
-- WARNING and changes nothing. A database holding only one of them is refused.
--
-- Operator verification: workbench/sql/REG-FIX-1_verify.sql (run its Query 0
-- BEFORE applying).

BEGIN;

-- ── C. Context: is this the production registry? ─────────────────────────────
CREATE TEMP TABLE _reg_fix_1_ctx ON COMMIT DROP AS
SELECT count(*) = 2 AS applies, count(*) AS anchors
FROM public.organizations
WHERE id IN ('93c40cb4-363a-42f9-a35e-76c08d262c3c',
             '7e4f20e4-7520-460e-8ecd-2e2059afbf3e');

-- ── P. Pre-migration snapshots (drive the audit diff and the self-check) ─────
CREATE TEMP TABLE _reg_fix_1_exam_snapshot ON COMMIT DROP AS
SELECT id, slug, is_active, conducting_organization_id
FROM public.exams;

CREATE TEMP TABLE _reg_fix_1_org_snapshot ON COMMIT DROP AS
SELECT id, name
FROM public.organizations;

-- Every referencing row of every FK onto public.exam_cycles.
CREATE TEMP TABLE _reg_fix_1_cycle_dependents (
  cycle_id uuid NOT NULL,
  source   text NOT NULL
) ON COMMIT DROP;

DO $$
DECLARE
  -- Every FK onto public.exam_cycles declared in migrations/ (none in
  -- migrations_legacy/). Each is guarded with to_regclass so the migration
  -- no-ops on a table this database lacks.
  v_known text[][] := ARRAY[
    ['exam_phases',                         'exam_cycle_id'],  -- 030
    ['exam_topic_coverage',                 'exam_cycle_id'],  -- 030
    ['syllabus_documents',                  'exam_cycle_id'],  -- 031
    ['syllabus_topic_mentions',             'exam_cycle_id'],  -- 031
    ['pyq_papers',                          'exam_cycle_id'],  -- 032
    ['exam_topic_score_snapshots',          'exam_cycle_id'],  -- 033
    ['study_plans',                         'exam_cycle_id'],  -- 034
    ['study_tasks',                         'exam_cycle_id'],  -- 034
    ['mock_tests',                          'exam_cycle_id'],  -- 034
    ['exam_competition_metrics',            'exam_cycle_id'],  -- 055
    ['exam_policy_updates',                 'exam_cycle_id'],  -- 056
    ['exam_registry_actions',               'exam_cycle_id'],  -- 170
    ['writing_prompts',                     'exam_cycle_id'],  -- 205
    ['exam_descriptive_requirements',       'exam_cycle_id'],  -- 205
    ['exam_document_evidence',              'exam_cycle_id'],  -- 211
    ['exam_document_evidence_roles',        'exam_cycle_id'],  -- 211
    ['exam_evidence_requirement_overrides', 'exam_cycle_id'],  -- 211
    ['exam_candidate_counts',               'exam_cycle_id'],  -- 219
    ['exam_cycle_streams',                  'exam_cycle_id']   -- 242
  ];
  v_i   int;
  v_fk  record;
BEGIN
  FOR v_i IN 1 .. array_length(v_known, 1) LOOP
    IF to_regclass('public.' || v_known[v_i][1]) IS NOT NULL
       AND EXISTS (
         SELECT 1 FROM information_schema.columns
         WHERE table_schema = 'public'
           AND table_name   = v_known[v_i][1]
           AND column_name  = v_known[v_i][2]
       ) THEN
      EXECUTE format(
        'INSERT INTO _reg_fix_1_cycle_dependents (cycle_id, source)
         SELECT DISTINCT %1$I, %2$L FROM public.%3$I WHERE %1$I IS NOT NULL',
        v_known[v_i][2], v_known[v_i][1] || '.' || v_known[v_i][2], v_known[v_i][1]);
    END IF;
  END LOOP;

  -- Defence in depth: sweep the live catalog for ANY FK onto exam_cycles, so a
  -- constraint added outside the migration history still protects its cycle.
  FOR v_fk IN
    SELECT c.conname,
           c.conrelid::regclass::text AS tbl,
           (SELECT a.attname
              FROM unnest(c.conkey, c.confkey) AS k(con_att, conf_att)
              JOIN pg_attribute fa
                ON fa.attrelid = c.confrelid AND fa.attnum = k.conf_att
              JOIN pg_attribute a
                ON a.attrelid = c.conrelid AND a.attnum = k.con_att
             WHERE fa.attname = 'id') AS col
    FROM pg_constraint c
    WHERE c.contype = 'f'
      AND c.confrelid = 'public.exam_cycles'::regclass
  LOOP
    IF v_fk.col IS NULL THEN
      RAISE EXCEPTION
        'reg-fix-1: FK % on % references exam_cycles by a key other than id; dependents cannot be resolved',
        v_fk.conname, v_fk.tbl;
    END IF;
    EXECUTE format(
      'INSERT INTO _reg_fix_1_cycle_dependents (cycle_id, source)
       SELECT DISTINCT %1$I, %2$L FROM %3$s WHERE %1$I IS NOT NULL',
      v_fk.col, v_fk.tbl || '.' || v_fk.col || ' (catalog)', v_fk.tbl);
  END LOOP;
END $$;

CREATE TEMP TABLE _reg_fix_1_cycle_snapshot ON COMMIT DROP AS
SELECT
  ec.id AS cycle_id,
  ec.reviewer_status,
  (ec.notification_date IS NULL
     AND ec.application_start IS NULL
     AND ec.application_end IS NULL
     AND ec.exam_start IS NULL
     AND ec.source_url IS NULL) AS is_placeholder,
  EXISTS (
    SELECT 1 FROM _reg_fix_1_cycle_dependents d WHERE d.cycle_id = ec.id
  ) AS has_dependents
FROM public.exam_cycles ec;


-- ── G. Guards: refuse to run against a registry that does not match D1/D2 ────
DO $$
DECLARE
  v_bad text;
  v_n   int;
BEGIN
  SELECT anchors INTO v_n FROM _reg_fix_1_ctx;
  IF v_n = 0 THEN
    RAISE WARNING 'reg-fix-1: production registry anchors absent; skipping (no changes made)';
    RETURN;
  ELSIF v_n <> 2 THEN
    RAISE EXCEPTION 'reg-fix-1 guard: only % of the 2 organizations to rename exist', v_n;
  END IF;

  -- Repoint targets must be the orgs D1 names.
  SELECT string_agg(format('%s (expected "%s", found %s)', t.id, t.expected,
                           coalesce('"' || o.name || '"', 'no row')), '; ')
    INTO v_bad
  FROM (VALUES
    ('96ca8e0f-8bd7-4854-ab33-79f5fa133dc2'::uuid, 'Arunachal Pradesh Public Service Commission'),
    ('1a562d3c-d627-4745-9aa1-c3103833ff9c'::uuid, 'Goa Public Service Commission'),
    ('9063e339-fff1-4126-9268-c5024a2fbb9b'::uuid, 'Kerala Public Service Commission'),
    ('644d79cb-af21-44da-85ec-765eaeddc433'::uuid, 'Telangana Public Service Commission'),
    ('be687a2e-0de0-40c3-8554-60f50db56410'::uuid, 'Maharashtra Public Service Commission'),
    ('a82b8ff2-adfe-4479-bfdc-a113f63fc8b0'::uuid, 'National Bank for Agriculture and Rural Development'),
    ('37b56cb0-04dc-4eba-98cb-5a66450cefbc'::uuid, 'Reserve Bank of India')
  ) AS t(id, expected)
  LEFT JOIN public.organizations o ON o.id = t.id
  WHERE o.name IS DISTINCT FROM t.expected;
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'reg-fix-1 guard: repoint target org mismatch: %', v_bad;
  END IF;

  -- The two orgs being renamed must carry their old or their new name, and no
  -- OTHER org may already hold the new name (the rename would duplicate it).
  SELECT string_agg(format('%s: %s', t.id, t.problem), '; ') INTO v_bad
  FROM (
    SELECT r.id,
           CASE
             WHEN o.id IS NULL THEN 'org row missing'
             WHEN o.name NOT IN (r.old_name, r.new_name)
               THEN format('unexpected name "%s"', o.name)
             WHEN EXISTS (SELECT 1 FROM public.organizations x
                          WHERE x.name = r.new_name AND x.id <> r.id)
               THEN format('another org is already named "%s"', r.new_name)
           END AS problem
    FROM (VALUES
      ('93c40cb4-363a-42f9-a35e-76c08d262c3c'::uuid, 'UPSC exam calendar', 'Union Public Service Commission'),
      ('7e4f20e4-7520-460e-8ecd-2e2059afbf3e'::uuid, 'IBPS tentative calendar', 'Institute of Banking Personnel Selection')
    ) AS r(id, old_name, new_name)
    LEFT JOIN public.organizations o ON o.id = r.id
  ) t
  WHERE t.problem IS NOT NULL;
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'reg-fix-1 guard: rename precondition failed: %', v_bad;
  END IF;

  -- An org to be created must not already exist more than once (ambiguous target).
  SELECT string_agg(format('"%s" x%s', o.name, o.cnt), '; ') INTO v_bad
  FROM (
    SELECT name, count(*) AS cnt FROM public.organizations
    WHERE name IN ('Staff Selection Commission', 'Railway Recruitment Boards',
                   'Life Insurance Corporation of India', 'State Bank of India',
                   'National Testing Agency', 'Central Board of Secondary Education')
    GROUP BY name HAVING count(*) > 1
  ) o;
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'reg-fix-1 guard: ambiguous create+assign org name: %', v_bad;
  END IF;

  -- State-prefix groups must have exactly the D1 row counts.
  SELECT string_agg(format('%s* expected %s found %s', g.prefix, g.expected, g.found), '; ')
    INTO v_bad
  FROM (
    SELECT p.prefix, p.expected,
           (SELECT count(*) FROM public.exams e
             WHERE left(e.slug, length(p.prefix)) = p.prefix) AS found
    FROM (VALUES ('arunachal-pradesh-', 6), ('goa-', 5), ('kerala-', 6), ('telangana-', 6))
      AS p(prefix, expected)
  ) g
  WHERE g.found <> g.expected;
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'reg-fix-1 guard: state-prefix exam count mismatch: %', v_bad;
  END IF;

  -- Every explicitly named D1 / D2 slug must exist.
  SELECT string_agg(s.slug, ', ') INTO v_bad
  FROM unnest(ARRAY[
    'maharashtra-mpsc-rajyaseva-maharashtra-civil-services',
    'national-nabard-grade-a', 'national-rbi-assistant',
    'ibps-po', 'national-ibps-clerk', 'national-ibps-rrb-office-assistant',
    'national-ibps-rrb-officer-scale-i-ii-iii',
    'national-ssc-combined-graduate-level-cgl',
    'national-ssc-combined-higher-secondary-level-chsl',
    'national-ssc-cpo-delhi-police-capf-sub-inspector',
    'national-ssc-gd-constable', 'national-ssc-multi-tasking-staff-mts-havaldar',
    'rrb-ntpc', 'national-rrb-group-d-level-1', 'national-rrb-je-alp-technician',
    'national-lic-aao-ado', 'sbi-po', 'national-sbi-clerk-junior-associate',
    'national-ugc-net', 'national-csir-ugc-net',
    'national-ctet-central-teacher-eligibility-test',
    'delhi-ailet', 'national-cat-common-admission-test', 'national-clat-ug-pg',
    'national-cmat-common-management-admission-test',
    'national-cuet-postgraduate-cuet-pg', 'national-cuet-undergraduate-cuet-ug',
    'national-iit-jam', 'national-jee-advanced', 'national-jee-main', 'national-jest',
    'national-mat-management-aptitude-test', 'national-neet-undergraduate-neet-ug',
    'national-nid-dat', 'national-nift-entrance', 'national-xat-xavier-aptitude-test',
    'national-gate-graduate-aptitude-test-in-engineering', 'nabard-grade-a',
    'rbi-test-exam'
  ]) AS s(slug)
  WHERE NOT EXISTS (SELECT 1 FROM public.exams e WHERE e.slug = s.slug);
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'reg-fix-1 guard: exam slug(s) not found: %', v_bad;
  END IF;

  -- rbi-test-exam: assert only.
  IF EXISTS (SELECT 1 FROM public.exams WHERE slug = 'rbi-test-exam' AND is_active) THEN
    RAISE EXCEPTION 'reg-fix-1 guard: rbi-test-exam is expected to be inactive already';
  END IF;

  -- No aspirant may be targeting an exam that is about to be deactivated.
  -- (user_exam_goals.exam_id, profiles.target_exam and
  -- aspirant_preferences.target_exams carry no FK to exams.)
  IF to_regclass('public.user_exam_goals') IS NOT NULL THEN
    SELECT count(*) INTO v_n
    FROM public.user_exam_goals g
    JOIN public.exams e ON e.id = g.exam_id
    WHERE e.is_active
      AND e.slug IN (
        'delhi-ailet', 'national-cat-common-admission-test', 'national-clat-ug-pg',
        'national-cmat-common-management-admission-test',
        'national-cuet-postgraduate-cuet-pg', 'national-cuet-undergraduate-cuet-ug',
        'national-iit-jam', 'national-jee-advanced', 'national-jee-main', 'national-jest',
        'national-mat-management-aptitude-test', 'national-neet-undergraduate-neet-ug',
        'national-nid-dat', 'national-nift-entrance', 'national-xat-xavier-aptitude-test',
        'national-gate-graduate-aptitude-test-in-engineering', 'nabard-grade-a');
    IF v_n > 0 THEN
      RAISE EXCEPTION
        'reg-fix-1 guard: % user_exam_goals row(s) target an exam being deactivated (see verify Query 0)', v_n;
    END IF;
  END IF;
END $$;


-- ── S1. Organizations: rename two, create six ────────────────────────────────
UPDATE public.organizations
SET name = 'Union Public Service Commission'
WHERE id = '93c40cb4-363a-42f9-a35e-76c08d262c3c'
  AND name = 'UPSC exam calendar';

UPDATE public.organizations
SET name = 'Institute of Banking Personnel Selection'
WHERE id = '7e4f20e4-7520-460e-8ecd-2e2059afbf3e'
  AND name = 'IBPS tentative calendar';

INSERT INTO public.organizations (name, metadata)
SELECT n.name, jsonb_build_object('created_by', 'REG-FIX-1')
FROM (VALUES
  ('Staff Selection Commission'),
  ('Railway Recruitment Boards'),
  ('Life Insurance Corporation of India'),
  ('State Bank of India'),
  ('National Testing Agency'),
  ('Central Board of Secondary Education')
) AS n(name)
WHERE (SELECT applies FROM _reg_fix_1_ctx)
  AND NOT EXISTS (
    SELECT 1 FROM public.organizations o WHERE o.name = n.name
  );


-- ── S2. Repoint exams.conducting_organization_id ─────────────────────────────
-- slug -> target org, plus the name of the known-wrong org a row may be moved
-- FROM (NULL = only a NULL org is overwritten).
CREATE TEMP TABLE _reg_fix_1_exam_org_map (
  slug           text PRIMARY KEY,
  target_org_id  uuid NOT NULL,
  wrong_org_name text
) ON COMMIT DROP;

INSERT INTO _reg_fix_1_exam_org_map (slug, target_org_id, wrong_org_name)
SELECT e.slug, p.target_org_id, p.wrong_org_name
FROM (VALUES
  ('arunachal-pradesh-', '96ca8e0f-8bd7-4854-ab33-79f5fa133dc2'::uuid, 'Andhra Pradesh Public Service Commission'),
  ('goa-',               '1a562d3c-d627-4745-9aa1-c3103833ff9c'::uuid, 'Gujarat Public Service Commission'),
  ('kerala-',            '9063e339-fff1-4126-9268-c5024a2fbb9b'::uuid, 'Karnataka Public Service Commission'),
  ('telangana-',         '644d79cb-af21-44da-85ec-765eaeddc433'::uuid, 'Tripura Public Service Commission')
) AS p(prefix, target_org_id, wrong_org_name)
JOIN public.exams e ON left(e.slug, length(p.prefix)) = p.prefix;

INSERT INTO _reg_fix_1_exam_org_map (slug, target_org_id, wrong_org_name)
VALUES
  ('maharashtra-mpsc-rajyaseva-maharashtra-civil-services', 'be687a2e-0de0-40c3-8554-60f50db56410', NULL),
  ('national-nabard-grade-a',                  'a82b8ff2-adfe-4479-bfdc-a113f63fc8b0', NULL),
  ('national-rbi-assistant',                   '37b56cb0-04dc-4eba-98cb-5a66450cefbc', NULL),
  ('ibps-po',                                  '7e4f20e4-7520-460e-8ecd-2e2059afbf3e', NULL),
  ('national-ibps-clerk',                      '7e4f20e4-7520-460e-8ecd-2e2059afbf3e', NULL),
  ('national-ibps-rrb-office-assistant',       '7e4f20e4-7520-460e-8ecd-2e2059afbf3e', NULL),
  ('national-ibps-rrb-officer-scale-i-ii-iii', '7e4f20e4-7520-460e-8ecd-2e2059afbf3e', NULL);

INSERT INTO _reg_fix_1_exam_org_map (slug, target_org_id, wrong_org_name)
SELECT m.slug, o.id, NULL
FROM (VALUES
  ('national-ssc-combined-graduate-level-cgl',          'Staff Selection Commission'),
  ('national-ssc-combined-higher-secondary-level-chsl', 'Staff Selection Commission'),
  ('national-ssc-cpo-delhi-police-capf-sub-inspector',  'Staff Selection Commission'),
  ('national-ssc-gd-constable',                         'Staff Selection Commission'),
  ('national-ssc-multi-tasking-staff-mts-havaldar',     'Staff Selection Commission'),
  ('rrb-ntpc',                                          'Railway Recruitment Boards'),
  ('national-rrb-group-d-level-1',                      'Railway Recruitment Boards'),
  ('national-rrb-je-alp-technician',                    'Railway Recruitment Boards'),
  ('national-lic-aao-ado',                              'Life Insurance Corporation of India'),
  ('sbi-po',                                            'State Bank of India'),
  ('national-sbi-clerk-junior-associate',               'State Bank of India'),
  ('national-ugc-net',                                  'National Testing Agency'),
  ('national-csir-ugc-net',                             'National Testing Agency'),
  ('national-ctet-central-teacher-eligibility-test',    'Central Board of Secondary Education')
) AS m(slug, org_name)
JOIN public.organizations o ON o.name = m.org_name;

UPDATE public.exams e
SET conducting_organization_id = m.target_org_id,
    updated_at = now()
FROM _reg_fix_1_exam_org_map m
WHERE (SELECT applies FROM _reg_fix_1_ctx)
  AND e.slug = m.slug
  AND e.conducting_organization_id IS DISTINCT FROM m.target_org_id
  AND (
    e.conducting_organization_id IS NULL
    OR e.conducting_organization_id IN (
      SELECT w.id FROM public.organizations w WHERE w.name = m.wrong_org_name
    )
  );


-- ── S3. Deactivate (retire) entrance exams and the duplicate nabard-grade-a ──
UPDATE public.exams
SET is_active = false,
    updated_at = now()
WHERE (SELECT applies FROM _reg_fix_1_ctx)
  AND is_active = true
  AND slug IN (
    'delhi-ailet',
    'national-cat-common-admission-test',
    'national-clat-ug-pg',
    'national-cmat-common-management-admission-test',
    'national-cuet-postgraduate-cuet-pg',
    'national-cuet-undergraduate-cuet-ug',
    'national-iit-jam',
    'national-jee-advanced',
    'national-jee-main',
    'national-jest',
    'national-mat-management-aptitude-test',
    'national-neet-undergraduate-neet-ug',
    'national-nid-dat',
    'national-nift-entrance',
    'national-xat-xavier-aptitude-test',
    'national-gate-graduate-aptitude-test-in-engineering',
    'nabard-grade-a'
  );


-- ── S4. Placeholder verified cycles with no dependents -> draft ──────────────
UPDATE public.exam_cycles ec
SET reviewer_status = 'draft',
    reviewed_by = NULL,
    reviewed_at = NULL,
    updated_at = now()
WHERE (SELECT applies FROM _reg_fix_1_ctx)
  AND ec.reviewer_status = 'verified'
  AND ec.notification_date IS NULL
  AND ec.application_start IS NULL
  AND ec.application_end IS NULL
  AND ec.exam_start IS NULL
  AND ec.source_url IS NULL
  AND NOT EXISTS (
    SELECT 1 FROM _reg_fix_1_cycle_dependents d WHERE d.cycle_id = ec.id
  );


-- ── S5. Audit: one row per changed exam / organization / cycle ───────────────
INSERT INTO public.admin_audit_logs
  (actor_id, actor_email, action, entity_type, entity_id, old_value, new_value, notes)
SELECT
  NULL, 'migration:312_reg_fix_1_registry_data', 'registry.reg_fix_1.exam_update',
  'exam', e.id::text,
  jsonb_build_object('slug', s.slug, 'is_active', s.is_active,
                     'conducting_organization_id', s.conducting_organization_id),
  jsonb_build_object('slug', e.slug, 'is_active', e.is_active,
                     'conducting_organization_id', e.conducting_organization_id,
                     'reason', 'REG-FIX-1'),
  'REG-FIX-1'
FROM public.exams e
JOIN _reg_fix_1_exam_snapshot s ON s.id = e.id
WHERE e.is_active IS DISTINCT FROM s.is_active
   OR e.conducting_organization_id IS DISTINCT FROM s.conducting_organization_id;

INSERT INTO public.admin_audit_logs
  (actor_id, actor_email, action, entity_type, entity_id, old_value, new_value, notes)
SELECT
  NULL, 'migration:312_reg_fix_1_registry_data',
  CASE WHEN s.id IS NULL THEN 'registry.reg_fix_1.organization_create'
       ELSE 'registry.reg_fix_1.organization_rename' END,
  'organization', o.id::text,
  CASE WHEN s.id IS NULL THEN NULL ELSE jsonb_build_object('name', s.name) END,
  jsonb_build_object('name', o.name, 'reason', 'REG-FIX-1'),
  'REG-FIX-1'
FROM public.organizations o
LEFT JOIN _reg_fix_1_org_snapshot s ON s.id = o.id
WHERE s.id IS NULL
   OR o.name IS DISTINCT FROM s.name;

INSERT INTO public.admin_audit_logs
  (actor_id, actor_email, action, entity_type, entity_id, old_value, new_value, notes)
SELECT
  NULL, 'migration:312_reg_fix_1_registry_data', 'registry.reg_fix_1.cycle_downgrade',
  'exam_cycle', ec.id::text,
  jsonb_build_object('reviewer_status', s.reviewer_status),
  jsonb_build_object('reviewer_status', ec.reviewer_status, 'exam_id', ec.exam_id,
                     'cycle_name', ec.cycle_name, 'reason', 'REG-FIX-1'),
  'REG-FIX-1'
FROM public.exam_cycles ec
JOIN _reg_fix_1_cycle_snapshot s ON s.cycle_id = ec.id
WHERE ec.reviewer_status IS DISTINCT FROM s.reviewer_status;


-- ── S6. Self-check — any failure raises and rolls the whole migration back ───
DO $$
DECLARE
  v_bad text;
  v_n   int;
BEGIN
  IF NOT (SELECT applies FROM _reg_fix_1_ctx) THEN
    RAISE NOTICE 'reg-fix-1 self-check: skipped (not the production registry)';
    RETURN;
  END IF;

  -- 1. Every D1 slug sits on its mapped target org.
  SELECT string_agg(m.slug, ', ' ORDER BY m.slug) INTO v_bad
  FROM _reg_fix_1_exam_org_map m
  LEFT JOIN public.exams e ON e.slug = m.slug
  WHERE e.conducting_organization_id IS DISTINCT FROM m.target_org_id;
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'reg-fix-1 self-check: exam(s) not on the mapped conducting org: %', v_bad;
  END IF;
  SELECT count(*) INTO v_n FROM _reg_fix_1_exam_org_map;
  IF v_n <> 44 THEN
    RAISE EXCEPTION 'reg-fix-1 self-check: expected 44 mapped D1 exams, found %', v_n;
  END IF;

  -- 2. Renamed orgs no longer carry their old names; the six created orgs exist.
  IF EXISTS (
    SELECT 1 FROM public.organizations
    WHERE (id = '93c40cb4-363a-42f9-a35e-76c08d262c3c' AND name IS DISTINCT FROM 'Union Public Service Commission')
       OR (id = '7e4f20e4-7520-460e-8ecd-2e2059afbf3e' AND name IS DISTINCT FROM 'Institute of Banking Personnel Selection')
  ) THEN
    RAISE EXCEPTION 'reg-fix-1 self-check: a renamed organization does not carry its new name';
  END IF;
  SELECT string_agg(n.name, ', ') INTO v_bad
  FROM (VALUES
    ('Staff Selection Commission'), ('Railway Recruitment Boards'),
    ('Life Insurance Corporation of India'), ('State Bank of India'),
    ('National Testing Agency'), ('Central Board of Secondary Education'),
    ('Union Public Service Commission'), ('Institute of Banking Personnel Selection')
  ) AS n(name)
  WHERE (SELECT count(*) FROM public.organizations o WHERE o.name = n.name) <> 1;
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'reg-fix-1 self-check: organization(s) missing or duplicated: %', v_bad;
  END IF;

  -- 3. Every D2 slug (and rbi-test-exam) is inactive.
  SELECT string_agg(slug, ', ' ORDER BY slug) INTO v_bad
  FROM public.exams
  WHERE is_active = true
    AND slug IN (
      'delhi-ailet', 'national-cat-common-admission-test', 'national-clat-ug-pg',
      'national-cmat-common-management-admission-test',
      'national-cuet-postgraduate-cuet-pg', 'national-cuet-undergraduate-cuet-ug',
      'national-iit-jam', 'national-jee-advanced', 'national-jee-main', 'national-jest',
      'national-mat-management-aptitude-test', 'national-neet-undergraduate-neet-ug',
      'national-nid-dat', 'national-nift-entrance', 'national-xat-xavier-aptitude-test',
      'national-gate-graduate-aptitude-test-in-engineering', 'nabard-grade-a',
      'rbi-test-exam');
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'reg-fix-1 self-check: exam(s) still active: %', v_bad;
  END IF;

  -- 4. No placeholder cycle without dependents is still verified.
  SELECT count(*) INTO v_n
  FROM public.exam_cycles ec
  WHERE ec.reviewer_status = 'verified'
    AND ec.notification_date IS NULL
    AND ec.application_start IS NULL
    AND ec.application_end IS NULL
    AND ec.exam_start IS NULL
    AND ec.source_url IS NULL
    AND NOT EXISTS (
      SELECT 1 FROM _reg_fix_1_cycle_dependents d WHERE d.cycle_id = ec.id
    );
  IF v_n > 0 THEN
    RAISE EXCEPTION 'reg-fix-1 self-check: % placeholder cycle(s) without dependents still verified', v_n;
  END IF;

  -- 5. Against the pre-migration snapshot: the ONLY status change allowed is
  --    verified -> draft on a placeholder cycle that had no dependents.
  SELECT count(*) INTO v_n
  FROM public.exam_cycles ec
  JOIN _reg_fix_1_cycle_snapshot s ON s.cycle_id = ec.id
  WHERE ec.reviewer_status IS DISTINCT FROM s.reviewer_status
    AND (s.has_dependents
         OR NOT s.is_placeholder
         OR s.reviewer_status <> 'verified'
         OR ec.reviewer_status <> 'draft');
  IF v_n > 0 THEN
    RAISE EXCEPTION 'reg-fix-1 self-check: % cycle(s) with dependents or real data changed status', v_n;
  END IF;

  -- 6. Nothing outside D1/D2 moved: the umbrella rows and every unlisted exam
  --    keep their snapshot org and is_active.
  SELECT string_agg(e.slug, ', ' ORDER BY e.slug) INTO v_bad
  FROM public.exams e
  JOIN _reg_fix_1_exam_snapshot s ON s.id = e.id
  WHERE (e.conducting_organization_id IS DISTINCT FROM s.conducting_organization_id
         AND NOT EXISTS (SELECT 1 FROM _reg_fix_1_exam_org_map m WHERE m.slug = e.slug))
     OR (e.is_active IS DISTINCT FROM s.is_active
         AND NOT (s.is_active AND NOT e.is_active));
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'reg-fix-1 self-check: unexpected change on exam(s): %', v_bad;
  END IF;

  RAISE NOTICE 'reg-fix-1 self-check: passed';
END $$;

COMMIT;
