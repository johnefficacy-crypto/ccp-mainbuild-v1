-- 358_reg_add_2_wave_5_exam_identities.sql
-- REG-ADD-2 — add the wave-5 exams that have no exam row, so their cycles
-- (workbench/cycles/CYC-DATA-5_cycles.csv), the sources already under
-- workbench/eligibility/sources/<slug>/ and their eligibility packs can be
-- added.
--
-- ADDITIVE ONLY. Nothing existing is updated or removed: no UPDATE, no DELETE,
-- no DDL. Existing exams, organizations, cycles and phases are never touched.
--
-- Why a migration and not the admin wizard: POST /exam-intelligence-cms/exams
-- always derives the slug from the name, so it cannot produce the fixed slugs
-- the source folders, packs and the cycle CSV importer resolve exams by. Same
-- precedent as 244, 312 (REG-FIX-1) and 329 (REG-ADD-1).
--
-- Adds (slug — name — conducting body):
--   national-rrb-ntpc-undergraduate       — RRB NTPC (Under Graduate)      — Railway Recruitment Boards
--   national-rrb-assistant-loco-pilot-alp — RRB Assistant Loco Pilot (ALP) — Railway Recruitment Boards
--   national-rrb-technician               — RRB Technician                 — Railway Recruitment Boards
--   national-rrb-junior-engineer-je       — RRB Junior Engineer (JE)       — Railway Recruitment Boards
--   national-kvs-nvs-teachers             — KVS & NVS Teacher Recruitment  — Kendriya Vidyalaya Sangathan
--                                           (joint with Navodaya Vidyalaya Samiti; both in metadata)
--   gujarat-civil-judge                   — Gujarat Civil Judge            — High Court of Gujarat
--   gujarat-gpsc-class-1-2                — GPSC Gujarat Administrative Service Class 1 & Gujarat Civil
--                                           Services Class 1-2             — Gujarat Public Service Commission
--   gujarat-gpsc-dyso-deputy-mamlatdar    — GPSC Deputy Section Officer / Deputy Mamlatdar
--                                                                          — Gujarat Public Service Commission
--   gujarat-tat-secondary                 — Gujarat TAT (Secondary)        — State Examination Board, Gujarat
--   gujarat-tat-higher-secondary          — Gujarat TAT (Higher Secondary) — State Examination Board, Gujarat
-- with exam-level phase templates (exam_cycle_id NULL) named after each
-- notification's own stages, so the cycle CSV importer can copy them onto
-- cycles:
--   RRB NTPC (UG):  CBT 1, CBT 2, Typing Skill Test, Document Verification, Medical Examination
--   RRB ALP:        CBT 1, CBT 2, CBAT, Document Verification, Medical Examination
--   RRB Technician: CBT, Document Verification, Medical Examination
--   RRB JE:         CBT 1, CBT 2, Document Verification, Medical Examination
--   KVS & NVS:      Tier 1, Tier 2, Interview, Skill Test
--   Civil Judge:    Preliminary Examination, Main Written Examination, Viva-voce
--   GPSC Class 1-2: Prelims, Mains, Interview
--   GPSC DySO:      Prelims, Mains
--   Gujarat TAT:    Prelims, Mains
--
-- Reused, NOT added (they already exist): rrb-ntpc,
-- national-rrb-group-d-level-1. The combined row
-- national-rrb-je-alp-technician is left exactly as it is.
--
-- State: a state-level exam records its state the way the existing ones do —
-- on its conducting organization (organizations.state, full state name; the
-- column CAT-STATE-1 / migration 357 reads). The exam's metadata repeats it
-- as {"level": "state", "state": "Gujarat"} for readers that have no join.
--
-- Organizations are created only when absent. 'Railway Recruitment Boards'
-- exists on production (REG-FIX-1). The four others are not recorded in the
-- repo; workbench/sql/REG-ADD-2_verify.sql Query 0 lists look-alike names to
-- check before apply. An organization that already exists is reused as it is:
-- its type and state are NOT changed here (a WARNING is raised when a Gujarat
-- body exists with a different state).
--
-- Duplicate guard: an exam is skipped (WARNING, no change) when its slug is
-- already taken or another exam already carries the same name
-- (case-insensitive). Phase templates are added only to exams this migration
-- created (metadata.created_by = 'REG-ADD-2').
--
-- Idempotent: a second apply inserts nothing and writes no audit rows.
-- Audit: public.admin_audit_logs, one row per created org / exam / phase,
-- notes = 'REG-ADD-2', actor_id NULL (no human actor in a migration).
-- Operator verification: workbench/sql/REG-ADD-2_verify.sql.

BEGIN;

-- ── G. Guard: an org name used here must not be ambiguous ────────────────────
DO $$
DECLARE
  v_bad text;
BEGIN
  SELECT string_agg(format('"%s" x%s', name, cnt), '; ') INTO v_bad
  FROM (
    SELECT name, count(*) AS cnt FROM public.organizations
    WHERE name IN ('Railway Recruitment Boards', 'High Court of Gujarat',
                   'Kendriya Vidyalaya Sangathan', 'Gujarat Public Service Commission',
                   'State Examination Board, Gujarat')
    GROUP BY name HAVING count(*) > 1
  ) d;
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'reg-add-2 guard: ambiguous conducting organization name: %', v_bad;
  END IF;
END $$;


-- ── S1. Organizations (create only when absent) ──────────────────────────────
CREATE TEMP TABLE _reg_add_2_new_orgs (id uuid PRIMARY KEY, name text) ON COMMIT DROP;

WITH ins AS (
  INSERT INTO public.organizations (name, type, state, metadata)
  SELECT n.name, n.type, n.state, jsonb_build_object('created_by', 'REG-ADD-2')
  FROM (VALUES
    ('Railway Recruitment Boards',        NULL::text,  NULL::text),
    ('Kendriya Vidyalaya Sangathan',      NULL,        NULL),
    ('High Court of Gujarat',             NULL,        'Gujarat'),
    ('Gujarat Public Service Commission', 'state_psc', 'Gujarat'),
    ('State Examination Board, Gujarat',  NULL,        'Gujarat')
  ) AS n(name, type, state)
  WHERE NOT EXISTS (SELECT 1 FROM public.organizations o WHERE o.name = n.name)
  RETURNING id, name
)
INSERT INTO _reg_add_2_new_orgs SELECT id, name FROM ins;

-- A Gujarat body that already existed is reused untouched; say so when its
-- state is not 'Gujarat', because state-scoped features read organizations.state.
DO $$
DECLARE
  v_off text;
BEGIN
  SELECT string_agg(format('"%s" (state %s)', o.name, coalesce(quote_literal(o.state), 'NULL')), '; ')
    INTO v_off
  FROM public.organizations o
  WHERE o.name IN ('High Court of Gujarat', 'Gujarat Public Service Commission',
                   'State Examination Board, Gujarat')
    AND o.state IS DISTINCT FROM 'Gujarat';
  IF v_off IS NOT NULL THEN
    RAISE WARNING 'reg-add-2: existing organization reused with a state other than Gujarat (left untouched): %', v_off;
  END IF;
END $$;


-- ── S2. Exams (skip any slug or name that already exists) ────────────────────
CREATE TEMP TABLE _reg_add_2_exam_spec (
  slug        text PRIMARY KEY,
  name        text NOT NULL,
  org_name    text NOT NULL,
  cadence     text NOT NULL,
  description text NOT NULL,
  metadata    jsonb NOT NULL
) ON COMMIT DROP;

INSERT INTO _reg_add_2_exam_spec (slug, name, org_name, cadence, description, metadata) VALUES
  ('national-rrb-ntpc-undergraduate',
   'RRB NTPC (Under Graduate)',
   'Railway Recruitment Boards',
   'annual',
   'RRB Non-Technical Popular Categories, under-graduate (10+2) posts: 1st Stage CBT, 2nd Stage CBT, Computer Based Typing Skill Test for the typist posts, then document verification and medical examination.',
   jsonb_build_object('level', 'national', 'frequency', 'annual', 'conducting_body', 'RRB',
                      'sector', 'railways', 'qualification_level', 'undergraduate',
                      'created_by', 'REG-ADD-2')),
  ('national-rrb-assistant-loco-pilot-alp',
   'RRB Assistant Loco Pilot (ALP)',
   'Railway Recruitment Boards',
   'annual',
   'RRB recruitment of Assistant Loco Pilots: First Stage CBT (CBT-1), Second Stage CBT (CBT-2), Computer Based Aptitude Test (CBAT), then document verification and medical examination.',
   jsonb_build_object('level', 'national', 'frequency', 'annual', 'conducting_body', 'RRB',
                      'sector', 'railways', 'created_by', 'REG-ADD-2')),
  ('national-rrb-technician',
   'RRB Technician',
   'Railway Recruitment Boards',
   'annual',
   'RRB recruitment for Technician categories (Grade I Signal and Grade III): a single Computer Based Test, then document verification and medical examination.',
   jsonb_build_object('level', 'national', 'frequency', 'annual', 'conducting_body', 'RRB',
                      'sector', 'railways', 'created_by', 'REG-ADD-2')),
  ('national-rrb-junior-engineer-je',
   'RRB Junior Engineer (JE)',
   'Railway Recruitment Boards',
   'annual',
   'RRB recruitment of Junior Engineers and Depot Material Superintendents: 1st Stage CBT (CBT-I), 2nd Stage CBT (CBT-II), then document verification and medical examination.',
   jsonb_build_object('level', 'national', 'frequency', 'annual', 'conducting_body', 'RRB',
                      'sector', 'railways', 'created_by', 'REG-ADD-2')),
  ('national-kvs-nvs-teachers',
   'KVS & NVS Teacher Recruitment',
   'Kendriya Vidyalaya Sangathan',
   'irregular',
   'Joint direct recruitment of teaching and non-teaching posts in Kendriya Vidyalaya Sangathan and Navodaya Vidyalaya Samiti, conducted by CBSE on their behalf: Tier-1 (OMR, qualifying), Tier-2 (subject knowledge), then interview or skill test where the post has one.',
   jsonb_build_object('level', 'national', 'frequency', 'irregular', 'conducting_body', 'KVS',
                      'sector', 'teaching',
                      'joint_organizations', jsonb_build_array('Kendriya Vidyalaya Sangathan',
                                                               'Navodaya Vidyalaya Samiti'),
                      'examining_agency', 'Central Board of Secondary Education',
                      'created_by', 'REG-ADD-2')),
  ('gujarat-civil-judge',
   'Gujarat Civil Judge',
   'High Court of Gujarat',
   'irregular',
   'High Court of Gujarat recruitment to the cadre of Civil Judges: Preliminary Examination (elimination test), Main Written Examination, then Viva-voce.',
   jsonb_build_object('level', 'state', 'state', 'Gujarat', 'frequency', 'irregular',
                      'conducting_body', 'High Court of Gujarat', 'sector', 'judiciary',
                      'created_by', 'REG-ADD-2')),
  ('gujarat-gpsc-class-1-2',
   'GPSC Gujarat Administrative Service Class 1 & Gujarat Civil Services Class 1-2',
   'Gujarat Public Service Commission',
   'annual',
   'GPSC combined competitive examination for Gujarat Administrative Service Class 1, Gujarat Civil Services Class 1 and 2 and Gujarat Municipal Chief Officer Service Class 2: preliminary examination, main written examination, then interview.',
   jsonb_build_object('level', 'state', 'state', 'Gujarat', 'frequency', 'annual',
                      'conducting_body', 'GPSC', 'sector', 'civil_services',
                      'created_by', 'REG-ADD-2')),
  ('gujarat-gpsc-dyso-deputy-mamlatdar',
   'GPSC Deputy Section Officer / Deputy Mamlatdar',
   'Gujarat Public Service Commission',
   'irregular',
   'GPSC competitive examination for Deputy Section Officer and Deputy Mamlatdar, Class 3: preliminary test, then main written examination.',
   jsonb_build_object('level', 'state', 'state', 'Gujarat', 'frequency', 'irregular',
                      'conducting_body', 'GPSC', 'created_by', 'REG-ADD-2')),
  ('gujarat-tat-secondary',
   'Gujarat TAT (Secondary)',
   'State Examination Board, Gujarat',
   'irregular',
   'Teacher Aptitude Test (Secondary) of the State Examination Board, Gandhinagar, for teacher candidates of secondary schools in Gujarat: preliminary examination (multiple choice), then main examination (descriptive).',
   jsonb_build_object('level', 'state', 'state', 'Gujarat', 'frequency', 'irregular',
                      'conducting_body', 'State Examination Board', 'sector', 'teaching',
                      'school_level', 'secondary', 'created_by', 'REG-ADD-2')),
  ('gujarat-tat-higher-secondary',
   'Gujarat TAT (Higher Secondary)',
   'State Examination Board, Gujarat',
   'irregular',
   'Teacher Aptitude Test (Higher Secondary) of the State Examination Board, Gandhinagar, for teacher candidates of higher secondary schools in Gujarat: preliminary examination (multiple choice), then main examination (descriptive).',
   jsonb_build_object('level', 'state', 'state', 'Gujarat', 'frequency', 'irregular',
                      'conducting_body', 'State Examination Board', 'sector', 'teaching',
                      'school_level', 'higher_secondary', 'created_by', 'REG-ADD-2'));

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
  FROM _reg_add_2_exam_spec s
  WHERE EXISTS (SELECT 1 FROM public.exams e WHERE e.slug = s.slug)
     OR EXISTS (SELECT 1 FROM public.exams e WHERE lower(e.name) = lower(s.name));
  IF v_skip IS NOT NULL THEN
    RAISE WARNING 'reg-add-2: skipped (already present, left untouched): %', v_skip;
  END IF;
END $$;

CREATE TEMP TABLE _reg_add_2_new_exams (id uuid PRIMARY KEY, slug text) ON COMMIT DROP;

WITH ins AS (
  INSERT INTO public.exams
    (slug, name, exam_type, description, metadata, conducting_organization_id,
     management_mode, cadence)
  SELECT s.slug, s.name, 'recruitment', s.description, s.metadata, o.id, 'light', s.cadence
  FROM _reg_add_2_exam_spec s
  JOIN public.organizations o ON o.name = s.org_name
  WHERE NOT EXISTS (SELECT 1 FROM public.exams e WHERE e.slug = s.slug)
    AND NOT EXISTS (SELECT 1 FROM public.exams e WHERE lower(e.name) = lower(s.name))
  ON CONFLICT (slug) DO NOTHING
  RETURNING id, slug
)
INSERT INTO _reg_add_2_new_exams SELECT id, slug FROM ins;


-- ── S3. Exam-level phase templates (only on exams created by REG-ADD-2) ──────
CREATE TEMP TABLE _reg_add_2_new_phases (id uuid PRIMARY KEY) ON COMMIT DROP;

WITH spec (exam_slug, phase_name, phase_slug, phase_order, mode, phase_kind) AS (
  VALUES
    ('national-rrb-ntpc-undergraduate',       'CBT 1',                    'cbt-1',                    1, 'online',  'objective_written'),
    ('national-rrb-ntpc-undergraduate',       'CBT 2',                    'cbt-2',                    2, 'online',  'objective_written'),
    ('national-rrb-ntpc-undergraduate',       'Typing Skill Test',        'typing-skill-test',        3, 'online',  'other'),
    ('national-rrb-ntpc-undergraduate',       'Document Verification',    'document-verification',    4, 'offline', 'document_verification'),
    ('national-rrb-ntpc-undergraduate',       'Medical Examination',      'medical-examination',      5, 'offline', 'medical'),
    ('national-rrb-assistant-loco-pilot-alp', 'CBT 1',                    'cbt-1',                    1, 'online',  'objective_written'),
    ('national-rrb-assistant-loco-pilot-alp', 'CBT 2',                    'cbt-2',                    2, 'online',  'objective_written'),
    ('national-rrb-assistant-loco-pilot-alp', 'CBAT',                     'cbat',                     3, 'online',  'other'),
    ('national-rrb-assistant-loco-pilot-alp', 'Document Verification',    'document-verification',    4, 'offline', 'document_verification'),
    ('national-rrb-assistant-loco-pilot-alp', 'Medical Examination',      'medical-examination',      5, 'offline', 'medical'),
    ('national-rrb-technician',               'CBT',                      'cbt',                      1, 'online',  'objective_written'),
    ('national-rrb-technician',               'Document Verification',    'document-verification',    2, 'offline', 'document_verification'),
    ('national-rrb-technician',               'Medical Examination',      'medical-examination',      3, 'offline', 'medical'),
    ('national-rrb-junior-engineer-je',       'CBT 1',                    'cbt-1',                    1, 'online',  'objective_written'),
    ('national-rrb-junior-engineer-je',       'CBT 2',                    'cbt-2',                    2, 'online',  'objective_written'),
    ('national-rrb-junior-engineer-je',       'Document Verification',    'document-verification',    3, 'offline', 'document_verification'),
    ('national-rrb-junior-engineer-je',       'Medical Examination',      'medical-examination',      4, 'offline', 'medical'),
    ('national-kvs-nvs-teachers',             'Tier 1',                   'tier-1',                   1, 'offline', 'objective_written'),
    ('national-kvs-nvs-teachers',             'Tier 2',                   'tier-2',                   2, 'offline', 'mixed_written'),
    ('national-kvs-nvs-teachers',             'Interview',                'interview',                3, 'offline', 'interview'),
    ('national-kvs-nvs-teachers',             'Skill Test',               'skill-test',               4, 'offline', 'other'),
    ('gujarat-civil-judge',                   'Preliminary Examination',  'preliminary-examination',  1, 'offline', 'objective_written'),
    ('gujarat-civil-judge',                   'Main Written Examination', 'main-written-examination', 2, 'offline', 'descriptive_written'),
    ('gujarat-civil-judge',                   'Viva-voce',                'viva-voce',                3, 'offline', 'interview'),
    ('gujarat-gpsc-class-1-2',                'Prelims',                  'prelims',                  1, 'offline', 'objective_written'),
    ('gujarat-gpsc-class-1-2',                'Mains',                    'mains',                    2, 'offline', 'descriptive_written'),
    ('gujarat-gpsc-class-1-2',                'Interview',                'interview',                3, 'offline', 'interview'),
    ('gujarat-gpsc-dyso-deputy-mamlatdar',    'Prelims',                  'prelims',                  1, 'offline', 'objective_written'),
    ('gujarat-gpsc-dyso-deputy-mamlatdar',    'Mains',                    'mains',                    2, 'offline', 'descriptive_written'),
    ('gujarat-tat-secondary',                 'Prelims',                  'prelims',                  1, 'offline', 'objective_written'),
    ('gujarat-tat-secondary',                 'Mains',                    'mains',                    2, 'offline', 'descriptive_written'),
    ('gujarat-tat-higher-secondary',          'Prelims',                  'prelims',                  1, 'offline', 'objective_written'),
    ('gujarat-tat-higher-secondary',          'Mains',                    'mains',                    2, 'offline', 'descriptive_written')
),
ins AS (
  INSERT INTO public.exam_phases
    (exam_id, exam_cycle_id, phase_name, phase_slug, phase_order, mode, phase_kind, metadata)
  SELECT e.id, NULL, s.phase_name, s.phase_slug, s.phase_order, s.mode, s.phase_kind,
         jsonb_build_object('created_by', 'REG-ADD-2')
  FROM spec s
  JOIN public.exams e ON e.slug = s.exam_slug
  WHERE e.metadata->>'created_by' = 'REG-ADD-2'
    -- Guarded by NOT EXISTS rather than ON CONFLICT: 242 replaced 030's
    -- template index with the stream-aware exam_phases_exam_stream_slug_no_cycle_uidx.
    AND NOT EXISTS (SELECT 1 FROM public.exam_phases x
                    WHERE x.exam_id = e.id AND x.exam_cycle_id IS NULL
                      AND x.stream_id IS NULL AND x.phase_slug = s.phase_slug)
  RETURNING id
)
INSERT INTO _reg_add_2_new_phases SELECT id FROM ins;


-- ── S4. Audit (only rows this run created) ───────────────────────────────────
INSERT INTO public.admin_audit_logs
  (actor_id, actor_email, action, entity_type, entity_id, old_value, new_value, notes)
SELECT NULL, 'migration:358_reg_add_2_wave_5_exam_identities', 'registry.reg_add_2.org_create',
       'organization', o.id::text, NULL, jsonb_build_object('name', o.name), 'REG-ADD-2'
FROM _reg_add_2_new_orgs o;

INSERT INTO public.admin_audit_logs
  (actor_id, actor_email, action, entity_type, entity_id, old_value, new_value, notes)
SELECT NULL, 'migration:358_reg_add_2_wave_5_exam_identities', 'registry.reg_add_2.exam_create',
       'exam', e.id::text, NULL,
       jsonb_build_object('slug', e.slug, 'name', e.name,
                          'conducting_organization_id', e.conducting_organization_id),
       'REG-ADD-2'
FROM public.exams e
JOIN _reg_add_2_new_exams n ON n.id = e.id;

INSERT INTO public.admin_audit_logs
  (actor_id, actor_email, action, entity_type, entity_id, old_value, new_value, notes)
SELECT NULL, 'migration:358_reg_add_2_wave_5_exam_identities', 'registry.reg_add_2.phase_template_create',
       'exam_phase', p.id::text, NULL,
       jsonb_build_object('exam_id', p.exam_id, 'phase_name', p.phase_name, 'phase_slug', p.phase_slug),
       'REG-ADD-2'
FROM public.exam_phases p
JOIN _reg_add_2_new_phases n ON n.id = p.id;


-- ── V. Self-check: every REG-ADD-2 exam has its org and its templates ─────────
DO $$
DECLARE
  v_bad text;
BEGIN
  SELECT string_agg(e.slug, ', ') INTO v_bad
  FROM public.exams e
  WHERE e.metadata->>'created_by' = 'REG-ADD-2'
    AND (e.conducting_organization_id IS NULL
         OR (SELECT count(*) FROM public.exam_phases p
              WHERE p.exam_id = e.id AND p.exam_cycle_id IS NULL
                AND p.metadata->>'created_by' = 'REG-ADD-2')
            <> CASE e.slug
                 WHEN 'national-rrb-ntpc-undergraduate'       THEN 5
                 WHEN 'national-rrb-assistant-loco-pilot-alp' THEN 5
                 WHEN 'national-rrb-technician'               THEN 3
                 WHEN 'national-rrb-junior-engineer-je'       THEN 4
                 WHEN 'national-kvs-nvs-teachers'             THEN 4
                 WHEN 'gujarat-civil-judge'                   THEN 3
                 WHEN 'gujarat-gpsc-class-1-2'                THEN 3
                 ELSE 2 END);
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'reg-add-2 self-check: org or phase templates missing for %', v_bad;
  END IF;
END $$;

COMMIT;
