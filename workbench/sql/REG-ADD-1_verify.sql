-- REG-ADD-1_verify.sql — operator verification for migration 329
-- (329_reg_add_1_national_exam_identities.sql). Read-only: SELECTs only.
--
-- Run Query 0 BEFORE applying 329, Queries 1–4 AFTER.

-- ── Query 0 (BEFORE): would anything be skipped? ─────────────────────────────
-- Expected: 0 rows. Any row means that slug or name is already in the
-- registry; 329 will skip it with a WARNING and leave it untouched. Report it
-- before running the CYC-DATA-4 import (its rows would land on the existing exam).
SELECT s.slug AS reg_add_1_slug, e.slug AS existing_slug, e.name AS existing_name,
       CASE WHEN e.slug = s.slug THEN 'slug taken' ELSE 'name taken' END AS problem
FROM (VALUES
  ('national-ibps-specialist-officer-so', 'IBPS Specialist Officer (SO)'),
  ('national-ssc-junior-engineer-je',     'SSC Junior Engineer (JE)'),
  ('national-ssc-stenographer-grade-c-d', 'SSC Stenographer Grade C & D')
) AS s(slug, name)
JOIN public.exams e ON e.slug = s.slug OR lower(e.name) = lower(s.name);

-- ── Query 1 (AFTER): the three exams exist with their conducting org ─────────
-- Expected: 3 rows; org_name as shown in the comment; is_active true;
-- management_mode light; cadence annual.
--   national-ibps-specialist-officer-so → Institute of Banking Personnel Selection
--   national-ssc-junior-engineer-je     → Staff Selection Commission
--   national-ssc-stenographer-grade-c-d → Staff Selection Commission
SELECT e.slug, e.name, o.name AS org_name, e.is_active, e.management_mode, e.cadence,
       e.metadata->>'level' AS level
FROM public.exams e
LEFT JOIN public.organizations o ON o.id = e.conducting_organization_id
WHERE e.metadata->>'created_by' = 'REG-ADD-1'
ORDER BY e.slug;

-- ── Query 2 (AFTER): exam-level phase templates ──────────────────────────────
-- Expected: 7 rows — IBPS SO: Prelims, Mains, Interview; SSC JE: Paper I,
-- Paper II; SSC Steno: CBT, Skill Test. exam_cycle_id is NULL on all.
SELECT e.slug, p.phase_order, p.phase_name, p.phase_slug, p.phase_kind, p.exam_cycle_id
FROM public.exam_phases p
JOIN public.exams e ON e.id = p.exam_id
WHERE e.metadata->>'created_by' = 'REG-ADD-1'
ORDER BY e.slug, p.phase_order;

-- ── Query 3 (AFTER): no duplicate conducting orgs ────────────────────────────
-- Expected: 2 rows, each with n = 1.
SELECT name, count(*) AS n
FROM public.organizations
WHERE name IN ('Institute of Banking Personnel Selection', 'Staff Selection Commission')
GROUP BY name;

-- ── Query 4 (AFTER): audit trail ─────────────────────────────────────────────
-- Expected on production: exam_create 3, phase_template_create 7, and
-- org_create 0 (both orgs already exist there). A second apply adds nothing.
SELECT action, count(*) AS n
FROM public.admin_audit_logs
WHERE notes = 'REG-ADD-1'
GROUP BY action
ORDER BY action;

-- ── Query 5 (AFTER the CYC-DATA-4 commit): the new cycles ────────────────────
-- Expected: the cycles listed in workbench/cycles/CYC-DATA-4_report.md.
SELECT e.slug, c.cycle_name, c.year, c.status, c.notification_date,
       c.exam_start, c.exam_end, c.reviewer_status
FROM public.exam_cycles c
JOIN public.exams e ON e.id = c.exam_id
WHERE (e.slug, c.cycle_name) IN (
  ('national-ibps-specialist-officer-so', 'IBPS SO 2025'),
  ('national-ibps-specialist-officer-so', 'IBPS SO 2026'),
  ('national-ssc-junior-engineer-je', 'SSC JE 2025'),
  ('national-ssc-junior-engineer-je', 'SSC JE 2026'),
  ('national-ssc-stenographer-grade-c-d', 'SSC Stenographer 2025'),
  ('national-ssc-stenographer-grade-c-d', 'SSC Stenographer 2026'),
  ('sbi-po', 'SBI PO 2025'),
  ('sbi-po', 'SBI PO 2026'),
  ('ibps-po', 'IBPS PO 2025'),
  ('ibps-po', 'IBPS PO 2026'),
  ('national-upsc-national-defence-academy-naval-academy-nda-na', 'UPSC NDA & NA 2027 (II)'),
  ('national-upsc-combined-defence-services-cds', 'UPSC CDS 2027 (II)')
)
ORDER BY e.slug, c.year, c.cycle_name;

-- ── Query 6 (BEFORE the held-phases import): sbi-po / ibps-po phase names ────
-- CYC-DATA-4_held_existing_exam_phases.csv uses Prelims / Mains / Interview.
-- Compare with what these exams actually carry; rename in the held file where
-- they differ (an unknown phase_name is rejected by the importer).
SELECT e.slug, p.phase_name, p.phase_slug, p.exam_cycle_id IS NULL AS is_template
FROM public.exam_phases p
JOIN public.exams e ON e.id = p.exam_id
WHERE e.slug IN ('sbi-po', 'ibps-po')
ORDER BY e.slug, p.phase_order, p.phase_name;
