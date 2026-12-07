-- 329_reg_add_1_national_exam_identities.sql
-- REG-ADD-1 — add the national exams that have no exam row, so their cycles
-- (workbench/cycles/CYC-DATA-4_cycles.csv), sources and eligibility packs can
-- be added.
--
-- ADDITIVE ONLY. Nothing existing is updated or removed: no UPDATE, no DELETE,
-- no DDL. Existing exams, cycles and phases are never touched.
--
-- Why a migration and not the admin wizard: POST /exam-intelligence-cms/exams
-- always derives the slug from the name (slugify(name)), so it cannot produce
-- the registry's "national-<body>-<exam>" slugs that packs and the cycle CSV
-- importer resolve exams by. Same precedent as 244 (identity seed) and 312
-- (REG-FIX-1).
--
-- Adds (slug — name — conducting body):
--   national-ibps-specialist-officer-so   — IBPS Specialist Officer (SO)  — Institute of Banking Personnel Selection
--   national-ssc-junior-engineer-je       — SSC Junior Engineer (JE)      — Staff Selection Commission
--   national-ssc-stenographer-grade-c-d   — SSC Stenographer Grade C & D  — Staff Selection Commission
-- with exam-level phase templates (exam_cycle_id NULL), the same kind of row
-- the GuidedExamWizard "also template" option creates, so the cycle CSV
-- importer can copy them onto cycles:
--   IBPS SO:  Prelims, Mains, Interview
--   SSC JE:   Paper I, Paper II
--   SSC Steno: CBT, Skill Test
--
-- Reused, NOT added (they already exist): sbi-po, ibps-po, rrb-ntpc,
-- national-rrb-je-alp-technician, national-upsc-national-defence-academy-naval-academy-nda-na,
-- national-upsc-combined-defence-services-cds,
-- maharashtra-mpsc-rajyaseva-maharashtra-civil-services.
-- Not added (official source not reachable, see CYC-DATA-4_report.md):
-- RRB NTPC (UG), RRB ALP, RRB Technician, IAF AFCAT.
--
-- Organizations: 'Institute of Banking Personnel Selection' and 'Staff
-- Selection Commission' exist on production (REG-FIX-1 renamed / created
-- them). They are created here only when absent (fresh CI / local database).
--
-- Duplicate guard: an exam is skipped (WARNING, no change) when its slug is
-- already taken or another exam already carries the same name
-- (case-insensitive). Phase templates are added only to exams this migration
-- created (metadata.created_by = 'REG-ADD-1').
--
-- Idempotent: a second apply inserts nothing and writes no audit rows.
-- Audit: public.admin_audit_logs, one row per created org / exam / phase,
-- notes = 'REG-ADD-1', actor_id NULL (no human actor in a migration).
-- Operator verification: workbench/sql/REG-ADD-1_verify.sql.

BEGIN;

-- ── G. Guard: an org name used here must not be ambiguous ────────────────────
DO $$
DECLARE
  v_bad text;
BEGIN
  SELECT string_agg(format('"%s" x%s', name, cnt), '; ') INTO v_bad
  FROM (
    SELECT name, count(*) AS cnt FROM public.organizations
    WHERE name IN ('Institute of Banking Personnel Selection', 'Staff Selection Commission')
    GROUP BY name HAVING count(*) > 1
  ) o;
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'reg-add-1 guard: ambiguous conducting organization name: %', v_bad;
  END IF;
END $$;


-- ── S1. Organizations (create only when absent) ──────────────────────────────
CREATE TEMP TABLE _reg_add_1_new_orgs (id uuid PRIMARY KEY, name text) ON COMMIT DROP;

WITH ins AS (
  INSERT INTO public.organizations (name, metadata)
  SELECT n.name, jsonb_build_object('created_by', 'REG-ADD-1')
  FROM (VALUES
    ('Institute of Banking Personnel Selection'),
    ('Staff Selection Commission')
  ) AS n(name)
  WHERE NOT EXISTS (SELECT 1 FROM public.organizations o WHERE o.name = n.name)
  RETURNING id, name
)
INSERT INTO _reg_add_1_new_orgs SELECT id, name FROM ins;


-- ── S2. Exams (skip any slug or name that already exists) ────────────────────
CREATE TEMP TABLE _reg_add_1_exam_spec (
  slug        text PRIMARY KEY,
  name        text NOT NULL,
  org_name    text NOT NULL,
  description text NOT NULL,
  metadata    jsonb NOT NULL
) ON COMMIT DROP;

INSERT INTO _reg_add_1_exam_spec (slug, name, org_name, description, metadata) VALUES
  ('national-ibps-specialist-officer-so',
   'IBPS Specialist Officer (SO)',
   'Institute of Banking Personnel Selection',
   'IBPS Common Recruitment Process for Specialist Officers (CRP SPL) in participating public sector banks: online Preliminary and Main examinations, then a common interview.',
   jsonb_build_object('level', 'national', 'frequency', 'annual', 'conducting_body', 'IBPS',
                      'sector', 'banking', 'created_by', 'REG-ADD-1')),
  ('national-ssc-junior-engineer-je',
   'SSC Junior Engineer (JE)',
   'Staff Selection Commission',
   'SSC Junior Engineer Examination for Junior Engineer (Civil, Mechanical, Electrical) posts in Government of India organisations: computer-based Paper-I and Paper-II.',
   jsonb_build_object('level', 'national', 'frequency', 'annual', 'conducting_body', 'SSC',
                      'disciplines', jsonb_build_array('civil', 'mechanical', 'electrical'),
                      'created_by', 'REG-ADD-1')),
  ('national-ssc-stenographer-grade-c-d',
   'SSC Stenographer Grade C & D',
   'Staff Selection Commission',
   'SSC Stenographer Grade ''C'' (Group B) and Grade ''D'' (Group C) Examination: computer-based examination, then a stenography skill test.',
   jsonb_build_object('level', 'national', 'frequency', 'annual', 'conducting_body', 'SSC',
                      'grades', jsonb_build_array('C', 'D'),
                      'created_by', 'REG-ADD-1'));

DO $$
DECLARE
  v_skip text;
BEGIN
  SELECT string_agg(format('%s (%s)', s.slug,
           CASE WHEN EXISTS (SELECT 1 FROM public.exams e WHERE e.slug = s.slug)
                THEN 'slug exists'
                ELSE 'name exists under slug ' || (SELECT min(e.slug) FROM public.exams e
                                                   WHERE lower(e.name) = lower(s.name)) END), '; ')
    INTO v_skip
  FROM _reg_add_1_exam_spec s
  WHERE EXISTS (SELECT 1 FROM public.exams e WHERE e.slug = s.slug)
     OR EXISTS (SELECT 1 FROM public.exams e WHERE lower(e.name) = lower(s.name));
  IF v_skip IS NOT NULL THEN
    RAISE WARNING 'reg-add-1: skipped (already present, left untouched): %', v_skip;
  END IF;
END $$;

CREATE TEMP TABLE _reg_add_1_new_exams (id uuid PRIMARY KEY, slug text) ON COMMIT DROP;

WITH ins AS (
  INSERT INTO public.exams
    (slug, name, exam_type, description, metadata, conducting_organization_id,
     management_mode, cadence)
  SELECT s.slug, s.name, 'recruitment', s.description, s.metadata, o.id, 'light', 'annual'
  FROM _reg_add_1_exam_spec s
  JOIN public.organizations o ON o.name = s.org_name
  WHERE NOT EXISTS (SELECT 1 FROM public.exams e WHERE e.slug = s.slug)
    AND NOT EXISTS (SELECT 1 FROM public.exams e WHERE lower(e.name) = lower(s.name))
  ON CONFLICT (slug) DO NOTHING
  RETURNING id, slug
)
INSERT INTO _reg_add_1_new_exams SELECT id, slug FROM ins;


-- ── S3. Exam-level phase templates (only on exams created by REG-ADD-1) ──────
CREATE TEMP TABLE _reg_add_1_new_phases (id uuid PRIMARY KEY) ON COMMIT DROP;

WITH spec (exam_slug, phase_name, phase_slug, phase_order, mode, phase_kind) AS (
  VALUES
    ('national-ibps-specialist-officer-so', 'Prelims',    'prelims',    1, 'online',  'objective_written'),
    ('national-ibps-specialist-officer-so', 'Mains',      'mains',      2, 'online',  'objective_written'),
    ('national-ibps-specialist-officer-so', 'Interview',  'interview',  3, 'offline', 'interview'),
    ('national-ssc-junior-engineer-je',     'Paper I',    'paper-i',    1, 'online',  'objective_written'),
    ('national-ssc-junior-engineer-je',     'Paper II',   'paper-ii',   2, 'online',  'objective_written'),
    ('national-ssc-stenographer-grade-c-d', 'CBT',        'cbt',        1, 'online',  'objective_written'),
    ('national-ssc-stenographer-grade-c-d', 'Skill Test', 'skill-test', 2, 'offline', 'other')
),
ins AS (
  INSERT INTO public.exam_phases
    (exam_id, exam_cycle_id, phase_name, phase_slug, phase_order, mode, phase_kind, metadata)
  SELECT e.id, NULL, s.phase_name, s.phase_slug, s.phase_order, s.mode, s.phase_kind,
         jsonb_build_object('created_by', 'REG-ADD-1')
  FROM spec s
  JOIN public.exams e ON e.slug = s.exam_slug
  WHERE e.metadata->>'created_by' = 'REG-ADD-1'
    -- Guarded by NOT EXISTS rather than ON CONFLICT: 242 replaced 030's
    -- template index with the stream-aware exam_phases_exam_stream_slug_no_cycle_uidx.
    AND NOT EXISTS (SELECT 1 FROM public.exam_phases x
                    WHERE x.exam_id = e.id AND x.exam_cycle_id IS NULL
                      AND x.stream_id IS NULL AND x.phase_slug = s.phase_slug)
  RETURNING id
)
INSERT INTO _reg_add_1_new_phases SELECT id FROM ins;


-- ── S4. Audit (only rows this run created) ───────────────────────────────────
INSERT INTO public.admin_audit_logs
  (actor_id, actor_email, action, entity_type, entity_id, old_value, new_value, notes)
SELECT NULL, 'migration:329_reg_add_1_national_exam_identities', 'registry.reg_add_1.org_create',
       'organization', o.id::text, NULL, jsonb_build_object('name', o.name), 'REG-ADD-1'
FROM _reg_add_1_new_orgs o;

INSERT INTO public.admin_audit_logs
  (actor_id, actor_email, action, entity_type, entity_id, old_value, new_value, notes)
SELECT NULL, 'migration:329_reg_add_1_national_exam_identities', 'registry.reg_add_1.exam_create',
       'exam', e.id::text, NULL,
       jsonb_build_object('slug', e.slug, 'name', e.name,
                          'conducting_organization_id', e.conducting_organization_id),
       'REG-ADD-1'
FROM public.exams e
JOIN _reg_add_1_new_exams n ON n.id = e.id;

INSERT INTO public.admin_audit_logs
  (actor_id, actor_email, action, entity_type, entity_id, old_value, new_value, notes)
SELECT NULL, 'migration:329_reg_add_1_national_exam_identities', 'registry.reg_add_1.phase_template_create',
       'exam_phase', p.id::text, NULL,
       jsonb_build_object('exam_id', p.exam_id, 'phase_name', p.phase_name, 'phase_slug', p.phase_slug),
       'REG-ADD-1'
FROM public.exam_phases p
JOIN _reg_add_1_new_phases n ON n.id = p.id;


-- ── V. Self-check: every REG-ADD-1 exam has its org and its templates ─────────
DO $$
DECLARE
  v_bad text;
BEGIN
  SELECT string_agg(e.slug, ', ') INTO v_bad
  FROM public.exams e
  WHERE e.metadata->>'created_by' = 'REG-ADD-1'
    AND (e.conducting_organization_id IS NULL
         OR (SELECT count(*) FROM public.exam_phases p
              WHERE p.exam_id = e.id AND p.exam_cycle_id IS NULL
                AND p.metadata->>'created_by' = 'REG-ADD-1')
            <> CASE e.slug WHEN 'national-ibps-specialist-officer-so' THEN 3 ELSE 2 END);
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'reg-add-1 self-check: org or phase templates missing for %', v_bad;
  END IF;
END $$;

COMMIT;
