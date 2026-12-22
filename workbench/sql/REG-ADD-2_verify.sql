-- REG-ADD-2_verify.sql — operator verification for migration 358
-- (358_reg_add_2_wave_5_exam_identities.sql). Read-only: SELECTs only.
--
-- Run Queries 0a–0c BEFORE applying 358, Queries 1–4 AFTER, Query 5 after the
-- CYC-DATA-5 commit, Query 6 before importing the held file.

-- ── Query 0a (BEFORE): would any exam be skipped? ────────────────────────────
-- Expected: 0 rows. Any row means that slug or name is already in the
-- registry; 358 will skip it with a WARNING and leave it untouched. Report it
-- before running the CYC-DATA-5 import (its rows would land on the existing exam).
SELECT s.slug AS reg_add_2_slug, e.slug AS existing_slug, e.name AS existing_name,
       CASE WHEN e.slug = s.slug THEN 'slug taken' ELSE 'name taken' END AS problem
FROM (VALUES
  ('national-rrb-ntpc-undergraduate',       'RRB NTPC (Under Graduate)'),
  ('national-rrb-assistant-loco-pilot-alp', 'RRB Assistant Loco Pilot (ALP)'),
  ('national-rrb-technician',               'RRB Technician'),
  ('national-rrb-junior-engineer-je',       'RRB Junior Engineer (JE)'),
  ('national-kvs-nvs-teachers',             'KVS & NVS Teacher Recruitment'),
  ('gujarat-civil-judge',                   'Gujarat Civil Judge'),
  ('gujarat-gpsc-class-1-2',                'GPSC Gujarat Administrative Service Class 1 & Gujarat Civil Services Class 1-2'),
  ('gujarat-gpsc-dyso-deputy-mamlatdar',    'GPSC Deputy Section Officer / Deputy Mamlatdar'),
  ('gujarat-tat-secondary',                 'Gujarat TAT (Secondary)'),
  ('gujarat-tat-higher-secondary',          'Gujarat TAT (Higher Secondary)')
) AS s(slug, name)
JOIN public.exams e ON e.slug = s.slug OR lower(e.name) = lower(s.name);

-- ── Query 0b (BEFORE): the conducting organizations, exact and look-alike ────
-- 358 matches organizations by EXACT name and creates the ones it does not
-- find. Expected: 'Railway Recruitment Boards' exactly once (REG-FIX-1).
-- Check every other row:
--   * exact_match = true, n = 1  → 358 reuses it as it is. For the three Gujarat
--     bodies, state must read 'Gujarat'; if it does not, 358 raises a WARNING
--     and leaves it — fix the state in the CMS before using state-scoped features.
--   * exact_match = true, n > 1  → 358 refuses to run (ambiguous name). Stop.
--   * exact_match = false        → the body may already exist under another
--     name (e.g. 'GPSC'). 358 would create a second organization. Stop and report.
SELECT o.name, o.type, o.state, o.short_name, count(*) OVER (PARTITION BY o.name) AS n,
       o.name IN ('Railway Recruitment Boards', 'High Court of Gujarat',
                  'Kendriya Vidyalaya Sangathan', 'Gujarat Public Service Commission',
                  'State Examination Board, Gujarat') AS exact_match
FROM public.organizations o
WHERE o.name ILIKE '%railway recruitment%'
   OR o.name ILIKE '%gujarat%'
   OR o.name ILIKE '%kendriya%' OR o.name ILIKE '%navodaya%'
   OR o.name ILIKE '%state examination board%'
   OR o.short_name IN ('RRB', 'GPSC', 'KVS', 'NVS', 'SEB')
ORDER BY o.name;

-- ── Query 0c (BEFORE): the reused exams and the combined RRB row ─────────────
-- Expected: 3 rows, all with org_name 'Railway Recruitment Boards'. 358 writes
-- none of them. national-rrb-je-alp-technician stays as it is (cleanup: 2027).
SELECT e.slug, e.name, e.is_active, o.name AS org_name
FROM public.exams e
LEFT JOIN public.organizations o ON o.id = e.conducting_organization_id
WHERE e.slug IN ('rrb-ntpc', 'national-rrb-group-d-level-1', 'national-rrb-je-alp-technician')
ORDER BY e.slug;

-- ── Query 1 (AFTER): the ten exams exist with their conducting org ───────────
-- Expected: 10 rows; is_active true; management_mode light.
--   slug                                   org_name                           org_state  level     cadence
--   gujarat-civil-judge                    High Court of Gujarat              Gujarat    state     irregular
--   gujarat-gpsc-class-1-2                 Gujarat Public Service Commission  Gujarat    state     annual
--   gujarat-gpsc-dyso-deputy-mamlatdar     Gujarat Public Service Commission  Gujarat    state     irregular
--   gujarat-tat-higher-secondary           State Examination Board, Gujarat   Gujarat    state     irregular
--   gujarat-tat-secondary                  State Examination Board, Gujarat   Gujarat    state     irregular
--   national-kvs-nvs-teachers              Kendriya Vidyalaya Sangathan       NULL       national  irregular
--   national-rrb-assistant-loco-pilot-alp  Railway Recruitment Boards         NULL       national  annual
--   national-rrb-junior-engineer-je        Railway Recruitment Boards         NULL       national  annual
--   national-rrb-ntpc-undergraduate        Railway Recruitment Boards         NULL       national  annual
--   national-rrb-technician                Railway Recruitment Boards         NULL       national  annual
-- national-kvs-nvs-teachers: joint_organizations lists both KVS and NVS.
SELECT e.slug, e.name, o.name AS org_name, o.state AS org_state, e.is_active,
       e.management_mode, e.cadence, e.metadata->>'level' AS level,
       e.metadata->>'state' AS metadata_state, e.metadata->'joint_organizations' AS joint_organizations
FROM public.exams e
LEFT JOIN public.organizations o ON o.id = e.conducting_organization_id
WHERE e.metadata->>'created_by' = 'REG-ADD-2'
ORDER BY e.slug;

-- ── Query 2 (AFTER): exam-level phase templates ──────────────────────────────
-- Expected: 33 rows, exam_cycle_id NULL on all.
--   RRB NTPC (UG):  CBT 1, CBT 2, Typing Skill Test, Document Verification, Medical Examination
--   RRB ALP:        CBT 1, CBT 2, CBAT, Document Verification, Medical Examination
--   RRB Technician: CBT, Document Verification, Medical Examination
--   RRB JE:         CBT 1, CBT 2, Document Verification, Medical Examination
--   KVS & NVS:      Tier 1, Tier 2, Interview, Skill Test
--   Civil Judge:    Preliminary Examination, Main Written Examination, Viva-voce
--   GPSC Class 1-2: Prelims, Mains, Interview
--   GPSC DySO, TAT (Secondary), TAT (Higher Secondary): Prelims, Mains
SELECT e.slug, p.phase_order, p.phase_name, p.phase_slug, p.phase_kind, p.mode, p.exam_cycle_id
FROM public.exam_phases p
JOIN public.exams e ON e.id = p.exam_id
WHERE e.metadata->>'created_by' = 'REG-ADD-2'
ORDER BY e.slug, p.phase_order;

-- ── Query 3 (AFTER): no duplicate conducting orgs ────────────────────────────
-- Expected: 5 rows, each with n = 1.
SELECT name, count(*) AS n
FROM public.organizations
WHERE name IN ('Railway Recruitment Boards', 'High Court of Gujarat',
               'Kendriya Vidyalaya Sangathan', 'Gujarat Public Service Commission',
               'State Examination Board, Gujarat')
GROUP BY name
ORDER BY name;

-- ── Query 4 (AFTER): audit trail ─────────────────────────────────────────────
-- Expected: exam_create 10, phase_template_create 33, and org_create = the
-- number of organizations Query 0b did not find by exact name (4 when only
-- 'Railway Recruitment Boards' existed). A second apply adds nothing.
SELECT action, count(*) AS n
FROM public.admin_audit_logs
WHERE notes = 'REG-ADD-2'
GROUP BY action
ORDER BY action;

-- ── Query 5 (AFTER the CYC-DATA-5 commit): the wave-5 cycles ─────────────────
-- Expected: 12 rows — the 11 cycles of CYC-DATA-5_cycles.csv as listed in
-- workbench/cycles/CYC-DATA-5_report.md, plus 'RRB Group D 2025', which
-- already existed and is not in the import file.
SELECT e.slug, c.cycle_name, c.year, c.status, c.notification_date,
       c.exam_start, c.exam_end, c.reviewer_status, c.source_url
FROM public.exam_cycles c
JOIN public.exams e ON e.id = c.exam_id
WHERE (e.slug, c.cycle_name) IN (
  ('rrb-ntpc', 'RRB NTPC Graduate 2026'),
  ('national-rrb-ntpc-undergraduate', 'RRB NTPC Undergraduate 2026'),
  ('national-rrb-group-d-level-1', 'RRB Group D 2025'),
  ('national-rrb-assistant-loco-pilot-alp', 'RRB ALP 2026'),
  ('national-rrb-technician', 'RRB Technician 2026'),
  ('national-rrb-junior-engineer-je', 'RRB JE 2026'),
  ('gujarat-civil-judge', 'Gujarat Civil Judge 2025'),
  ('national-kvs-nvs-teachers', 'KVS-NVS Teachers 2025'),
  ('gujarat-gpsc-class-1-2', 'GPSC Class 1-2 2026'),
  ('gujarat-gpsc-dyso-deputy-mamlatdar', 'GPSC DySO 2025'),
  ('gujarat-tat-secondary', 'Gujarat TAT (S) 2026'),
  ('gujarat-tat-higher-secondary', 'Gujarat TAT (HS) 2026')
)
ORDER BY e.slug, c.year, c.cycle_name;

-- ── Query 6 (BEFORE the held file): rrb-ntpc phase names, Group D 2025 cycle ─
-- CYC-DATA-5_held_existing_exams.csv uses CBT 1 / CBT 2 for rrb-ntpc. Compare
-- with what the exam actually carries; rename in the held file where they
-- differ (an unknown phase_name is rejected by the importer).
SELECT e.slug, p.phase_name, p.phase_slug, p.exam_cycle_id IS NULL AS is_template
FROM public.exam_phases p
JOIN public.exams e ON e.id = p.exam_id
WHERE e.slug = 'rrb-ntpc'
ORDER BY p.phase_order, p.phase_name;

-- The stored Group D 2025 cycle. The held row would change notification_date
-- (stored 2026-01-30, from a non-official source) to 2025-12-27 (the date the
-- CEN prints) and source_url to the wave-5 URL.
SELECT e.slug, c.id, c.cycle_name, c.year, c.status, c.notification_date,
       c.exam_start, c.exam_end, c.reviewer_status, c.source_url
FROM public.exam_cycles c
JOIN public.exams e ON e.id = c.exam_id
WHERE e.slug = 'national-rrb-group-d-level-1'
ORDER BY c.year, c.cycle_name;
