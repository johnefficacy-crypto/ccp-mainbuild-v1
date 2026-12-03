-- 317_phase_fix_1_phase_templates.sql
-- PHASE-FIX-1 — exam phase templates: fix broken names, add missing phases,
-- add undated Interview phases.
--
-- DATA-FIX ONLY: no schema change. The only objects created are
-- transaction-scoped temp tables. Mirrors 312_reg_fix_1_registry_data.sql.
--
-- One transaction, idempotent (a second apply changes nothing and writes no
-- audit rows). Any failed guard or self-check raises and rolls everything back.
--
-- Rows are matched by exam slug + phase_slug, never by id. An exam, or a phase
-- to rename / retire, that this database lacks is skipped with a NOTICE, so a
-- database without these exams is a correct no-op.
--
-- P1 national-ctet-central-teacher-eligibility-test, exam-level:
--     "Paper I and" (paper-i-and) → "Exam" (exam), phase_order 1
--     "or Paper II" (or-paper-ii) → DELETED when nothing references it; otherwise
--                                   status 'cancelled' and the dependents are
--                                   recorded on its audit row
-- P2 national-rrb-je-alp-technician, exam-level:
--     "CBT stages" (cbt-stages) → "CBT 1" (cbt-1), phase_order 1
--     ADD "CBT 2" (cbt-2, order 2) and "CBT" (cbt, order 1, single-stage years)
--     Re-order: Aptitude 3, Skill 4, Document verification 5, Medical 6
-- P3 ADD exam-level:
--     national-ssc-combined-graduate-level-cgl       "Tier III" (tier-iii, order 3);
--                                                    Document verification → 4
--     national-ssc-multi-tasking-staff-mts-havaldar  "Paper I" (paper-i, 5),
--                                                    "Paper II" (paper-ii, 6);
--                                                    existing phases keep their order
--     ifsca-grade-a                                  "Coding Test" (coding-test, 3)
-- P4 national-ugc-net, exam-level:
--     "CBT Paper I + Paper II" (cbt-paper-i-paper-ii) → "CBT" (cbt); order kept
-- P6 Interview phases (sebi-grade-a, pfrda-grade-a; rbi-grade-b is NOT touched):
--     ADD exam-level "Interview" (interview, phase_kind 'interview') if absent.
--     For every non-cancelled cycle with no Interview phase: ADD a cycle-bound
--     "Interview" — phase_order = max order on the cycle + 1, phase_start /
--     phase_end NULL, status 'expected',
--     metadata {"dates":"not_announced","added_by":"PHASE-FIX-1"}.
--     Slug follows the exam's existing cycle-bound pattern: when the exam already
--     has cycle-bound slugs shaped "<exam-slug>-<phase>-<year>" the new slug is
--     "<exam-slug>-interview-<year>"; otherwise it is "interview" (the
--     inherit-from-template convention). Undated phases never feed a cycle's
--     exam_start / exam_end; the self-check asserts no cycle date moved.
--
-- phase_kind (migration 210 CHECK) for the phases this migration creates:
--     CBT 2, CBT, Paper I   → objective_written   (computer-based objective tests)
--     Tier III, Paper II    → descriptive_written (descriptive papers)
--     Coding Test           → other               (a skill test; no concrete kind fits)
--     Interview             → interview
--   mode / duration_mins / total_questions / total_marks / negative_marking stay
--   NULL. Renamed phases keep their existing phase_kind.
--
-- G6 Cycle-bound phases follow their template (the importer copies slugs from
--    it): for every rename in P1 / P2 / P4, every CYCLE-BOUND phase of the same
--    exam whose phase_slug equals the OLD exam-level slug is renamed to the new
--    name + slug (id and phase_order unchanged). A row whose cycle already holds
--    the new slug is skipped with a WARNING and recorded on an audit row
--    ('…phase_rename_skipped') instead of failing. Cycle-bound "or-paper-ii"
--    phases follow P1's rule: deleted when unreferenced, cancelled otherwise.
--
-- G1 Dependents of a phase to retire are discovered from the live catalog: every
--    FK in pg_constraint that references public.exam_phases(id). Nothing is
--    hard-coded. A rename keeps the row id, so it is always allowed.
--
-- Audit: public.admin_audit_logs, one row per created / changed / removed phase,
-- notes = 'PHASE-FIX-1', actor_id NULL (no human actor in a migration). Rows are
-- produced by diffing against a pre-migration snapshot, so an idempotent re-run
-- writes none.
--
-- Operator verification: workbench/sql/PHASE-FIX-1_verify.sql.

BEGIN;

-- ── C. Context: which of the exams in scope does this database hold? ─────────
CREATE TEMP TABLE _phase_fix_1_exams ON COMMIT DROP AS
SELECT e.id AS exam_id, e.slug
FROM public.exams e
WHERE e.slug IN (
  'national-ctet-central-teacher-eligibility-test',
  'national-rrb-je-alp-technician',
  'national-ssc-combined-graduate-level-cgl',
  'national-ssc-multi-tasking-staff-mts-havaldar',
  'ifsca-grade-a',
  'national-ugc-net',
  'sebi-grade-a',
  'pfrda-grade-a'
);

-- Renames (exam-level). new_order NULL = keep the stored phase_order.
CREATE TEMP TABLE _phase_fix_1_renames (
  exam_slug text NOT NULL,
  old_slug  text NOT NULL,
  old_name  text NOT NULL,
  new_name  text NOT NULL,
  new_slug  text NOT NULL,
  new_order integer
) ON COMMIT DROP;

INSERT INTO _phase_fix_1_renames (exam_slug, old_slug, old_name, new_name, new_slug, new_order)
VALUES
  ('national-ctet-central-teacher-eligibility-test', 'paper-i-and', 'Paper I and', 'Exam', 'exam', 1),
  ('national-rrb-je-alp-technician', 'cbt-stages', 'CBT stages', 'CBT 1', 'cbt-1', 1),
  ('national-ugc-net', 'cbt-paper-i-paper-ii', 'CBT Paper I + Paper II', 'CBT', 'cbt', NULL);

-- Retirements (exam-level): delete when unreferenced, else cancel.
CREATE TEMP TABLE _phase_fix_1_retires (
  exam_slug text NOT NULL,
  old_slug  text NOT NULL,
  old_name  text NOT NULL
) ON COMMIT DROP;

INSERT INTO _phase_fix_1_retires (exam_slug, old_slug, old_name)
VALUES
  ('national-ctet-central-teacher-eligibility-test', 'or-paper-ii', 'or Paper II');

-- Re-orders (exam-level, non-cancelled), matched on the lower-cased phase name.
CREATE TEMP TABLE _phase_fix_1_reorders (
  exam_slug    text NOT NULL,
  label        text NOT NULL,
  name_pattern text NOT NULL,
  new_order    integer NOT NULL
) ON COMMIT DROP;

INSERT INTO _phase_fix_1_reorders (exam_slug, label, name_pattern, new_order)
VALUES
  ('national-rrb-je-alp-technician', 'Aptitude', '^aptitude', 3),
  ('national-rrb-je-alp-technician', 'Skill', '^skill', 4),
  ('national-rrb-je-alp-technician', 'Document verification', '^(document verification|dv)($|[^a-z])', 5),
  ('national-rrb-je-alp-technician', 'Medical', '^medical', 6),
  ('national-ssc-combined-graduate-level-cgl', 'Document verification', '^(document verification|dv)($|[^a-z])', 4);

-- Exam-level phases to add. phase_order NULL = max exam-level order + 1.
CREATE TEMP TABLE _phase_fix_1_adds (
  exam_slug   text NOT NULL,
  phase_name  text NOT NULL,
  phase_slug  text NOT NULL,
  phase_order integer,
  phase_kind  text NOT NULL
) ON COMMIT DROP;

INSERT INTO _phase_fix_1_adds (exam_slug, phase_name, phase_slug, phase_order, phase_kind)
VALUES
  ('national-rrb-je-alp-technician', 'CBT 2', 'cbt-2', 2, 'objective_written'),
  ('national-rrb-je-alp-technician', 'CBT', 'cbt', 1, 'objective_written'),
  ('national-ssc-combined-graduate-level-cgl', 'Tier III', 'tier-iii', 3, 'descriptive_written'),
  ('national-ssc-multi-tasking-staff-mts-havaldar', 'Paper I', 'paper-i', 5, 'objective_written'),
  ('national-ssc-multi-tasking-staff-mts-havaldar', 'Paper II', 'paper-ii', 6, 'descriptive_written'),
  ('ifsca-grade-a', 'Coding Test', 'coding-test', 3, 'other'),
  ('sebi-grade-a', 'Interview', 'interview', NULL, 'interview'),
  ('pfrda-grade-a', 'Interview', 'interview', NULL, 'interview');


-- ── P. Pre-migration snapshots (drive the audit diff and the self-check) ─────
CREATE TEMP TABLE _phase_fix_1_phase_snapshot ON COMMIT DROP AS
SELECT p.id, x.slug AS exam_slug, p.exam_cycle_id, p.phase_name, p.phase_slug,
       p.phase_order, p.phase_kind, p.status
FROM public.exam_phases p
JOIN _phase_fix_1_exams x ON x.exam_id = p.exam_id;

CREATE TEMP TABLE _phase_fix_1_cycle_snapshot ON COMMIT DROP AS
SELECT c.id, c.exam_start, c.exam_end
FROM public.exam_cycles c
JOIN _phase_fix_1_exams x ON x.exam_id = c.exam_id;

-- G1: every referencing row of every FK onto public.exam_phases(id), for the
-- phases about to be retired. Discovered from the live catalog.
CREATE TEMP TABLE _phase_fix_1_dependents (
  phase_id uuid   NOT NULL,
  source   text   NOT NULL,
  n        bigint NOT NULL
) ON COMMIT DROP;

DO $$
DECLARE
  v_fk record;
BEGIN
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
      AND c.confrelid = 'public.exam_phases'::regclass
  LOOP
    IF v_fk.col IS NULL THEN
      RAISE EXCEPTION
        'phase-fix-1: FK % on % references exam_phases by a key other than id; dependents cannot be resolved',
        v_fk.conname, v_fk.tbl;
    END IF;
    EXECUTE format(
      'INSERT INTO _phase_fix_1_dependents (phase_id, source, n)
       SELECT t.%1$I, %2$L, count(*)
       FROM %3$s t
       WHERE t.%1$I IN (
         SELECT p.id
         FROM public.exam_phases p
         JOIN _phase_fix_1_exams x ON x.exam_id = p.exam_id
         JOIN _phase_fix_1_retires r ON r.exam_slug = x.slug AND r.old_slug = p.phase_slug)
       GROUP BY t.%1$I',
      v_fk.col, v_fk.tbl || '.' || v_fk.col, v_fk.tbl);
  END LOOP;
END $$;

-- G6: cycle-bound phases on an old slug whose cycle already holds the new slug.
-- They are skipped (WARNING + audit row), never forced.
CREATE TEMP TABLE _phase_fix_1_rename_skips ON COMMIT DROP AS
SELECT p.id AS phase_id, x.slug AS exam_slug, p.exam_cycle_id, t.old_slug, t.new_slug, t.new_name
FROM _phase_fix_1_renames t
JOIN _phase_fix_1_exams x ON x.slug = t.exam_slug
JOIN public.exam_phases p
  ON p.exam_id = x.exam_id AND p.exam_cycle_id IS NOT NULL AND p.phase_slug = t.old_slug
WHERE EXISTS (
  SELECT 1 FROM public.exam_phases q
  WHERE q.exam_id = p.exam_id AND q.exam_cycle_id = p.exam_cycle_id
    AND q.phase_slug = t.new_slug AND q.id <> p.id);


-- ── G. Guards: refuse a registry that does not match the locked decisions ────
DO $$
DECLARE
  v_bad  text;
  v_row  record;
BEGIN
  IF NOT EXISTS (SELECT 1 FROM _phase_fix_1_exams) THEN
    RAISE NOTICE 'phase-fix-1: none of the exams in scope exist; skipping (no changes made)';
    RETURN;
  END IF;

  -- Skip-when-absent notices: exams, then rename / retire sources.
  FOR v_row IN
    SELECT s.slug
    FROM (
      SELECT exam_slug AS slug FROM _phase_fix_1_renames
      UNION SELECT exam_slug FROM _phase_fix_1_retires
      UNION SELECT exam_slug FROM _phase_fix_1_reorders
      UNION SELECT exam_slug FROM _phase_fix_1_adds
    ) s
    WHERE NOT EXISTS (SELECT 1 FROM _phase_fix_1_exams x WHERE x.slug = s.slug)
    ORDER BY s.slug
  LOOP
    RAISE NOTICE 'phase-fix-1: exam % absent; its steps are skipped', v_row.slug;
  END LOOP;

  FOR v_row IN
    SELECT t.exam_slug, t.old_slug
    FROM (
      SELECT exam_slug, old_slug FROM _phase_fix_1_renames
      UNION ALL
      SELECT exam_slug, old_slug FROM _phase_fix_1_retires
    ) t
    JOIN _phase_fix_1_exams x ON x.slug = t.exam_slug
    WHERE NOT EXISTS (
      SELECT 1 FROM public.exam_phases p
      WHERE p.exam_id = x.exam_id AND p.exam_cycle_id IS NULL AND p.phase_slug = t.old_slug)
    ORDER BY t.exam_slug, t.old_slug
  LOOP
    RAISE NOTICE 'phase-fix-1: exam-level phase %/% absent; skipped', v_row.exam_slug, v_row.old_slug;
  END LOOP;

  -- A retire target that something references is cancelled, not deleted.
  FOR v_row IN
    SELECT x.slug, p.phase_slug, p.id,
           coalesce('cycle ' || p.exam_cycle_id::text, 'exam-level') AS scope,
           string_agg(d.source || ' x' || d.n, ', ' ORDER BY d.source) AS deps
    FROM _phase_fix_1_dependents d
    JOIN public.exam_phases p ON p.id = d.phase_id
    JOIN _phase_fix_1_exams x ON x.exam_id = p.exam_id
    GROUP BY x.slug, p.phase_slug, p.id, p.exam_cycle_id
  LOOP
    RAISE WARNING 'phase-fix-1: %/% (%, phase %) is referenced (%); it is cancelled instead of deleted',
      v_row.slug, v_row.phase_slug, v_row.scope, v_row.id, v_row.deps;
  END LOOP;

  -- G6: a cycle-bound rename whose cycle already holds the new slug is skipped.
  FOR v_row IN
    SELECT k.exam_slug, k.old_slug, k.new_slug, k.exam_cycle_id, k.phase_id
    FROM _phase_fix_1_rename_skips k
    ORDER BY k.exam_slug, k.exam_cycle_id
  LOOP
    RAISE WARNING 'phase-fix-1: %/% on cycle % (phase %) not renamed: the cycle already has a "%" phase; skipped',
      v_row.exam_slug, v_row.old_slug, v_row.exam_cycle_id, v_row.phase_id, v_row.new_slug;
  END LOOP;

  -- A phase matched by slug must carry the name the owner's export showed.
  SELECT string_agg(format('%s/%s (expected "%s", found "%s")',
                           t.exam_slug, t.old_slug, t.old_name, p.phase_name), '; ')
    INTO v_bad
  FROM (
    SELECT exam_slug, old_slug, old_name FROM _phase_fix_1_renames
    UNION ALL
    SELECT exam_slug, old_slug, old_name FROM _phase_fix_1_retires
  ) t
  JOIN _phase_fix_1_exams x ON x.slug = t.exam_slug
  JOIN public.exam_phases p
    ON p.exam_id = x.exam_id AND p.exam_cycle_id IS NULL AND p.phase_slug = t.old_slug
  WHERE lower(btrim(p.phase_name)) <> lower(t.old_name);
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'phase-fix-1 guard: phase name does not match the export: %', v_bad;
  END IF;

  -- A rename must not land on a slug another exam-level phase already holds.
  SELECT string_agg(format('%s: %s -> %s', t.exam_slug, t.old_slug, t.new_slug), '; ')
    INTO v_bad
  FROM _phase_fix_1_renames t
  JOIN _phase_fix_1_exams x ON x.slug = t.exam_slug
  WHERE EXISTS (
          SELECT 1 FROM public.exam_phases p
          WHERE p.exam_id = x.exam_id AND p.exam_cycle_id IS NULL AND p.phase_slug = t.old_slug)
    AND EXISTS (
          SELECT 1 FROM public.exam_phases p
          WHERE p.exam_id = x.exam_id AND p.exam_cycle_id IS NULL AND p.phase_slug = t.new_slug);
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'phase-fix-1 guard: rename target slug already taken: %', v_bad;
  END IF;

  -- A re-order pattern must single out at most one exam-level phase.
  SELECT string_agg(format('%s "%s" matches %s phases', g.exam_slug, g.label, g.cnt), '; ')
    INTO v_bad
  FROM (
    SELECT o.exam_slug, o.label, count(p.id) AS cnt
    FROM _phase_fix_1_reorders o
    JOIN _phase_fix_1_exams x ON x.slug = o.exam_slug
    LEFT JOIN public.exam_phases p
      ON p.exam_id = x.exam_id AND p.exam_cycle_id IS NULL
     AND p.status <> 'cancelled'
     AND lower(btrim(p.phase_name)) ~ o.name_pattern
    GROUP BY o.exam_slug, o.label
  ) g
  WHERE g.cnt > 1;
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'phase-fix-1 guard: ambiguous re-order target: %', v_bad;
  END IF;

  FOR v_row IN
    SELECT o.exam_slug, o.label
    FROM _phase_fix_1_reorders o
    JOIN _phase_fix_1_exams x ON x.slug = o.exam_slug
    WHERE NOT EXISTS (
      SELECT 1 FROM public.exam_phases p
      WHERE p.exam_id = x.exam_id AND p.exam_cycle_id IS NULL
        AND p.status <> 'cancelled'
        AND lower(btrim(p.phase_name)) ~ o.name_pattern)
    ORDER BY o.exam_slug, o.new_order
  LOOP
    RAISE NOTICE 'phase-fix-1: % has no exam-level "%" phase to re-order; skipped', v_row.exam_slug, v_row.label;
  END LOOP;
END $$;


-- ── S1. Renames (P1, P2, P4) — ids unchanged, so always allowed ──────────────
UPDATE public.exam_phases p
SET phase_name  = t.new_name,
    phase_slug  = t.new_slug,
    phase_order = coalesce(t.new_order, p.phase_order),
    updated_at  = now()
FROM _phase_fix_1_renames t
JOIN _phase_fix_1_exams x ON x.slug = t.exam_slug
WHERE p.exam_id = x.exam_id
  AND p.exam_cycle_id IS NULL
  AND p.phase_slug = t.old_slug;


-- ── S1b. Cycle-bound renames (G6) — same exam, old template slug ─────────────
-- phase_order is left as the cycle has it. Collisions were set aside above.
UPDATE public.exam_phases p
SET phase_name = t.new_name,
    phase_slug = t.new_slug,
    updated_at = now()
FROM _phase_fix_1_renames t
JOIN _phase_fix_1_exams x ON x.slug = t.exam_slug
WHERE p.exam_id = x.exam_id
  AND p.exam_cycle_id IS NOT NULL
  AND p.phase_slug = t.old_slug
  AND NOT EXISTS (
    SELECT 1 FROM _phase_fix_1_rename_skips k WHERE k.phase_id = p.id
  );


-- ── S2. Retire "or Paper II" (P1, G6): delete when unreferenced, else cancel ─
-- Applies to the exam-level phase and to every cycle-bound phase on the slug.
DELETE FROM public.exam_phases p
USING _phase_fix_1_retires r
JOIN _phase_fix_1_exams x ON x.slug = r.exam_slug
WHERE p.exam_id = x.exam_id
  AND p.phase_slug = r.old_slug
  AND NOT EXISTS (
    SELECT 1 FROM _phase_fix_1_dependents d WHERE d.phase_id = p.id
  );

UPDATE public.exam_phases p
SET status     = 'cancelled',
    updated_at = now()
FROM _phase_fix_1_retires r
JOIN _phase_fix_1_exams x ON x.slug = r.exam_slug
WHERE p.exam_id = x.exam_id
  AND p.phase_slug = r.old_slug
  AND p.status <> 'cancelled'
  AND EXISTS (
    SELECT 1 FROM _phase_fix_1_dependents d WHERE d.phase_id = p.id
  );


-- ── S3. Re-order existing exam-level phases (P2, P3) ─────────────────────────
UPDATE public.exam_phases p
SET phase_order = o.new_order,
    updated_at  = now()
FROM _phase_fix_1_reorders o
JOIN _phase_fix_1_exams x ON x.slug = o.exam_slug
WHERE p.exam_id = x.exam_id
  AND p.exam_cycle_id IS NULL
  AND p.status <> 'cancelled'
  AND lower(btrim(p.phase_name)) ~ o.name_pattern
  AND p.phase_order IS DISTINCT FROM o.new_order;


-- ── S4. Add exam-level phases (P2, P3, P6) ───────────────────────────────────
-- Skipped when the slug is already held, or a live exam-level phase already
-- carries the name (or, for Interview, is already classified as the interview).
INSERT INTO public.exam_phases
  (exam_id, exam_cycle_id, phase_name, phase_slug, phase_order, phase_kind, status, metadata)
SELECT
  x.exam_id, NULL, a.phase_name, a.phase_slug,
  coalesce(a.phase_order,
           (SELECT coalesce(max(p.phase_order), 0) + 1
              FROM public.exam_phases p
             WHERE p.exam_id = x.exam_id AND p.exam_cycle_id IS NULL)),
  a.phase_kind, 'active',
  jsonb_build_object('added_by', 'PHASE-FIX-1')
FROM _phase_fix_1_adds a
JOIN _phase_fix_1_exams x ON x.slug = a.exam_slug
WHERE NOT EXISTS (
        SELECT 1 FROM public.exam_phases p
        WHERE p.exam_id = x.exam_id AND p.exam_cycle_id IS NULL
          AND p.phase_slug = a.phase_slug)
  AND NOT EXISTS (
        SELECT 1 FROM public.exam_phases p
        WHERE p.exam_id = x.exam_id AND p.exam_cycle_id IS NULL
          AND p.status <> 'cancelled'
          AND (replace(lower(p.phase_name), ' ', '') = replace(lower(a.phase_name), ' ', '')
               OR (a.phase_kind = 'interview'
                   AND (p.phase_kind = 'interview' OR p.phase_name ILIKE '%interview%'))));


-- ── S5. Cycle-bound undated Interview phases (P6) ────────────────────────────
INSERT INTO public.exam_phases
  (exam_id, exam_cycle_id, phase_name, phase_slug, phase_order, phase_kind, status,
   phase_start, phase_end, metadata)
SELECT
  c.exam_id, c.id, 'Interview',
  CASE
    WHEN c.year IS NOT NULL AND EXISTS (
           SELECT 1 FROM public.exam_phases q
           WHERE q.exam_id = c.exam_id AND q.exam_cycle_id IS NOT NULL
             AND q.phase_slug ~ ('^' || x.slug || '-.+-[0-9]{4}$'))
      THEN x.slug || '-interview-' || c.year
    ELSE 'interview'
  END,
  (SELECT coalesce(max(p.phase_order), 0) + 1
     FROM public.exam_phases p
    WHERE p.exam_cycle_id = c.id),
  'interview', 'expected', NULL, NULL,
  jsonb_build_object('dates', 'not_announced', 'added_by', 'PHASE-FIX-1')
FROM public.exam_cycles c
JOIN _phase_fix_1_exams x ON x.exam_id = c.exam_id
WHERE x.slug IN ('sebi-grade-a', 'pfrda-grade-a')
  AND c.status <> 'cancelled'
  AND NOT EXISTS (
        SELECT 1 FROM public.exam_phases p
        WHERE p.exam_cycle_id = c.id
          AND p.status <> 'cancelled'
          AND (p.phase_kind = 'interview' OR p.phase_name ILIKE '%interview%'));


-- ── S6. Audit: one row per created / changed / removed phase ─────────────────
INSERT INTO public.admin_audit_logs
  (actor_id, actor_email, action, entity_type, entity_id, old_value, new_value, notes)
SELECT
  NULL, 'migration:317_phase_fix_1_phase_templates', 'registry.phase_fix_1.phase_create',
  'exam_phase', p.id::text,
  NULL,
  jsonb_build_object('exam_slug', x.slug, 'exam_cycle_id', p.exam_cycle_id,
                     'phase_name', p.phase_name, 'phase_slug', p.phase_slug,
                     'phase_order', p.phase_order, 'phase_kind', p.phase_kind,
                     'status', p.status, 'reason', 'PHASE-FIX-1'),
  'PHASE-FIX-1'
FROM public.exam_phases p
JOIN _phase_fix_1_exams x ON x.exam_id = p.exam_id
WHERE NOT EXISTS (SELECT 1 FROM _phase_fix_1_phase_snapshot s WHERE s.id = p.id);

INSERT INTO public.admin_audit_logs
  (actor_id, actor_email, action, entity_type, entity_id, old_value, new_value, notes)
SELECT
  NULL, 'migration:317_phase_fix_1_phase_templates',
  CASE WHEN p.status = 'cancelled' AND s.status <> 'cancelled'
       THEN 'registry.phase_fix_1.phase_cancel'
       ELSE 'registry.phase_fix_1.phase_update' END,
  'exam_phase', p.id::text,
  jsonb_build_object('exam_slug', s.exam_slug, 'exam_cycle_id', s.exam_cycle_id,
                     'phase_name', s.phase_name, 'phase_slug', s.phase_slug,
                     'phase_order', s.phase_order, 'phase_kind', s.phase_kind,
                     'status', s.status),
  jsonb_build_object('exam_slug', s.exam_slug, 'exam_cycle_id', p.exam_cycle_id,
                     'phase_name', p.phase_name, 'phase_slug', p.phase_slug,
                     'phase_order', p.phase_order, 'phase_kind', p.phase_kind,
                     'status', p.status,
                     'dependents', (SELECT jsonb_object_agg(d.source, d.n)
                                      FROM _phase_fix_1_dependents d
                                     WHERE d.phase_id = p.id),
                     'reason', 'PHASE-FIX-1'),
  'PHASE-FIX-1'
FROM public.exam_phases p
JOIN _phase_fix_1_phase_snapshot s ON s.id = p.id
WHERE p.phase_name  IS DISTINCT FROM s.phase_name
   OR p.phase_slug  IS DISTINCT FROM s.phase_slug
   OR p.phase_order IS DISTINCT FROM s.phase_order
   OR p.phase_kind  IS DISTINCT FROM s.phase_kind
   OR p.status      IS DISTINCT FROM s.status;

INSERT INTO public.admin_audit_logs
  (actor_id, actor_email, action, entity_type, entity_id, old_value, new_value, notes)
SELECT
  NULL, 'migration:317_phase_fix_1_phase_templates', 'registry.phase_fix_1.phase_delete',
  'exam_phase', s.id::text,
  jsonb_build_object('exam_slug', s.exam_slug, 'exam_cycle_id', s.exam_cycle_id,
                     'phase_name', s.phase_name, 'phase_slug', s.phase_slug,
                     'phase_order', s.phase_order, 'phase_kind', s.phase_kind,
                     'status', s.status),
  jsonb_build_object('deleted', true, 'dependents', 0, 'reason', 'PHASE-FIX-1'),
  'PHASE-FIX-1'
FROM _phase_fix_1_phase_snapshot s
WHERE NOT EXISTS (SELECT 1 FROM public.exam_phases p WHERE p.id = s.id);

-- G6: a skipped cycle-bound rename is recorded once (guarded, so a re-run that
-- meets the same collision writes nothing new).
INSERT INTO public.admin_audit_logs
  (actor_id, actor_email, action, entity_type, entity_id, old_value, new_value, notes)
SELECT
  NULL, 'migration:317_phase_fix_1_phase_templates', 'registry.phase_fix_1.phase_rename_skipped',
  'exam_phase', k.phase_id::text,
  jsonb_build_object('exam_slug', k.exam_slug, 'exam_cycle_id', k.exam_cycle_id,
                     'phase_slug', k.old_slug),
  jsonb_build_object('skipped', true, 'wanted_phase_name', k.new_name,
                     'wanted_phase_slug', k.new_slug,
                     'why', 'the cycle already has a phase on the new slug',
                     'reason', 'PHASE-FIX-1'),
  'PHASE-FIX-1'
FROM _phase_fix_1_rename_skips k
WHERE NOT EXISTS (
  SELECT 1 FROM public.admin_audit_logs a
  WHERE a.notes = 'PHASE-FIX-1'
    AND a.action = 'registry.phase_fix_1.phase_rename_skipped'
    AND a.entity_id = k.phase_id::text);


-- ── S7. Self-check — any failure raises and rolls the whole migration back ───
DO $$
DECLARE
  v_bad text;
  v_n   int;
BEGIN
  IF NOT EXISTS (SELECT 1 FROM _phase_fix_1_exams) THEN
    RAISE NOTICE 'phase-fix-1 self-check: skipped (no exam in scope exists)';
    RETURN;
  END IF;

  -- 1. No broken exam-level phase name is still live.
  SELECT string_agg(format('%s/"%s"', x.slug, p.phase_name), '; ') INTO v_bad
  FROM public.exam_phases p
  JOIN _phase_fix_1_exams x ON x.exam_id = p.exam_id
  WHERE p.exam_cycle_id IS NULL
    AND p.status <> 'cancelled'
    AND lower(btrim(p.phase_name)) IN (
      'paper i and', 'or paper ii', 'cbt stages', 'cbt paper i + paper ii');
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'phase-fix-1 self-check: broken phase name still active: %', v_bad;
  END IF;

  -- 2. Every renamed phase that existed before now sits on its new slug, once,
  --    with its new name; its id is unchanged.
  SELECT string_agg(format('%s/%s', t.exam_slug, t.new_slug), '; ') INTO v_bad
  FROM _phase_fix_1_renames t
  JOIN _phase_fix_1_exams x ON x.slug = t.exam_slug
  JOIN _phase_fix_1_phase_snapshot s
    ON s.exam_slug = t.exam_slug AND s.exam_cycle_id IS NULL AND s.phase_slug = t.old_slug
  WHERE NOT EXISTS (
    SELECT 1 FROM public.exam_phases p
    WHERE p.id = s.id AND p.exam_cycle_id IS NULL
      AND p.phase_slug = t.new_slug AND p.phase_name = t.new_name
      AND p.phase_order = coalesce(t.new_order, s.phase_order));
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'phase-fix-1 self-check: rename not applied: %', v_bad;
  END IF;

  -- 3. Every phase added by P2 / P3 / P6 exists exactly once at exam level
  --    (by slug, or — when it pre-existed under another slug — by name / kind).
  SELECT string_agg(format('%s/%s x%s', g.exam_slug, g.phase_slug, g.cnt), '; ') INTO v_bad
  FROM (
    SELECT a.exam_slug, a.phase_slug,
           (SELECT count(*) FROM public.exam_phases p
             WHERE p.exam_id = x.exam_id AND p.exam_cycle_id IS NULL
               AND p.status <> 'cancelled'
               AND (p.phase_slug = a.phase_slug
                    OR replace(lower(p.phase_name), ' ', '') = replace(lower(a.phase_name), ' ', '')
                    OR (a.phase_kind = 'interview'
                        AND (p.phase_kind = 'interview' OR p.phase_name ILIKE '%interview%')))
           ) AS cnt
    FROM _phase_fix_1_adds a
    JOIN _phase_fix_1_exams x ON x.slug = a.exam_slug
  ) g
  WHERE g.cnt <> 1;
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'phase-fix-1 self-check: added phase missing or duplicated: %', v_bad;
  END IF;

  -- 4. Every non-cancelled sebi / pfrda cycle has exactly one Interview phase.
  SELECT string_agg(format('%s "%s" x%s', g.slug, g.cycle_name, g.cnt), '; ') INTO v_bad
  FROM (
    SELECT x.slug, c.cycle_name,
           (SELECT count(*) FROM public.exam_phases p
             WHERE p.exam_cycle_id = c.id
               AND p.status <> 'cancelled'
               AND (p.phase_kind = 'interview' OR p.phase_name ILIKE '%interview%')) AS cnt
    FROM public.exam_cycles c
    JOIN _phase_fix_1_exams x ON x.exam_id = c.exam_id
    WHERE x.slug IN ('sebi-grade-a', 'pfrda-grade-a')
      AND c.status <> 'cancelled'
  ) g
  WHERE g.cnt <> 1;
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'phase-fix-1 self-check: cycle without exactly one Interview phase: %', v_bad;
  END IF;

  -- 5. Interview phases added here are undated.
  SELECT count(*) INTO v_n
  FROM public.exam_phases p
  WHERE p.metadata ->> 'added_by' = 'PHASE-FIX-1'
    AND p.exam_cycle_id IS NOT NULL
    AND (p.phase_start IS NOT NULL OR p.phase_end IS NOT NULL)
    AND NOT EXISTS (SELECT 1 FROM _phase_fix_1_phase_snapshot s WHERE s.id = p.id);
  IF v_n > 0 THEN
    RAISE EXCEPTION 'phase-fix-1 self-check: % added Interview phase(s) carry a date', v_n;
  END IF;

  -- 6. No cycle's exam_start / exam_end moved.
  SELECT count(*) INTO v_n
  FROM public.exam_cycles c
  JOIN _phase_fix_1_cycle_snapshot s ON s.id = c.id
  WHERE c.exam_start IS DISTINCT FROM s.exam_start
     OR c.exam_end   IS DISTINCT FROM s.exam_end;
  IF v_n > 0 THEN
    RAISE EXCEPTION 'phase-fix-1 self-check: % cycle(s) changed exam_start / exam_end', v_n;
  END IF;

  -- 7. Nothing was removed except a retire target that had no dependents, and
  --    rbi-grade-b (out of scope) was never in the snapshot to begin with.
  SELECT count(*) INTO v_n
  FROM _phase_fix_1_phase_snapshot s
  WHERE NOT EXISTS (SELECT 1 FROM public.exam_phases p WHERE p.id = s.id)
    AND (NOT EXISTS (SELECT 1 FROM _phase_fix_1_retires r
                        WHERE r.exam_slug = s.exam_slug AND r.old_slug = s.phase_slug)
         OR EXISTS (SELECT 1 FROM _phase_fix_1_dependents d WHERE d.phase_id = s.id));
  IF v_n > 0 THEN
    RAISE EXCEPTION 'phase-fix-1 self-check: % phase(s) removed outside the retire rule', v_n;
  END IF;

  -- 8. G6: no phase of these exams, exam-level or cycle-bound, still carries an
  --    old slug — unless it was skipped with a WARNING (rename collision) or is
  --    a referenced retire target that was cancelled instead of deleted.
  SELECT string_agg(format('%s/%s (%s)', x.slug, p.phase_slug,
                           coalesce('cycle ' || p.exam_cycle_id::text, 'exam-level')), '; ')
    INTO v_bad
  FROM public.exam_phases p
  JOIN _phase_fix_1_exams x ON x.exam_id = p.exam_id
  WHERE (EXISTS (SELECT 1 FROM _phase_fix_1_renames t
                 WHERE t.exam_slug = x.slug AND t.old_slug = p.phase_slug)
         AND NOT EXISTS (SELECT 1 FROM _phase_fix_1_rename_skips k WHERE k.phase_id = p.id))
     OR (EXISTS (SELECT 1 FROM _phase_fix_1_retires r
                 WHERE r.exam_slug = x.slug AND r.old_slug = p.phase_slug)
         AND NOT (p.status = 'cancelled'
                  AND EXISTS (SELECT 1 FROM _phase_fix_1_dependents d WHERE d.phase_id = p.id)));
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'phase-fix-1 self-check: phase still on an old slug: %', v_bad;
  END IF;

  RAISE NOTICE 'phase-fix-1 self-check: passed';
END $$;

COMMIT;
