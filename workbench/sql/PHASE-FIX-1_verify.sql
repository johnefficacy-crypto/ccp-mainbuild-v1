-- PHASE-FIX-1 — operator verification for migration 317_phase_fix_1_phase_templates.sql
--
-- RUN EACH QUERY SEPARATELY. The Supabase SQL editor shows only the last result
-- of a multi-statement run, so pasting this whole file shows you the last query
-- and nothing else. Select one query at a time and run it.
--
-- Read-only: SELECTs only. Run as the dashboard/service role.
--
-- Query 0 runs BEFORE applying the migration (what it will do to "or Paper II").
-- Queries 1–6 run AFTER and each return ONE row: (check_name, pass, detail).
--   pass = true  -> the check holds.
--   pass = false -> `detail` names what is still wrong.
-- Query 7 lists the audit rows, for the evidence record.
-- Query 8 is a pass/fail row too (G6: nothing is left on an old slug).


-- ── Query 0 ── PRE-APPLY: the state the migration will act on ────────────────
-- One row per rename / retire source. `found_name` must equal the name in the
-- locked decisions or the migration refuses to run. A NULL `phase_id` means the
-- phase is absent and its step is skipped.
SELECT t.exam_slug, t.phase_slug, t.expected_name, p.id AS phase_id,
       p.phase_name AS found_name, p.status
FROM (VALUES
  ('national-ctet-central-teacher-eligibility-test', 'paper-i-and', 'Paper I and'),
  ('national-ctet-central-teacher-eligibility-test', 'or-paper-ii', 'or Paper II'),
  ('national-rrb-je-alp-technician', 'cbt-stages', 'CBT stages'),
  ('national-ugc-net', 'cbt-paper-i-paper-ii', 'CBT Paper I + Paper II')
) AS t(exam_slug, phase_slug, expected_name)
LEFT JOIN public.exams e ON e.slug = t.exam_slug
LEFT JOIN public.exam_phases p
  ON p.exam_id = e.id AND p.exam_cycle_id IS NULL AND p.phase_slug = t.phase_slug
ORDER BY t.exam_slug, t.phase_slug;


-- ── Query 1 ── P1: CTET has "Exam", and neither broken phase is live ─────────
SELECT 'p1_ctet' AS check_name,
       (count(*) FILTER (WHERE p.phase_slug = 'exam' AND p.phase_name = 'Exam'
                           AND p.phase_order = 1 AND p.status <> 'cancelled') = 1
        AND count(*) FILTER (WHERE p.status <> 'cancelled'
                               AND lower(btrim(p.phase_name)) IN ('paper i and', 'or paper ii')) = 0
       ) AS pass,
       coalesce(string_agg(format('%s [%s] order %s %s', p.phase_name, p.phase_slug,
                                  p.phase_order, p.status), '; ' ORDER BY p.phase_order, p.phase_slug),
                'no exam-level phases') AS detail
FROM public.exams e
LEFT JOIN public.exam_phases p ON p.exam_id = e.id AND p.exam_cycle_id IS NULL
WHERE e.slug = 'national-ctet-central-teacher-eligibility-test';


-- ── Query 2 ── P2: RRB JE/ALP/Technician template ────────────────────────────
-- CBT 1 (1), CBT (1), CBT 2 (2), Aptitude 3, Skill 4, Document verification 5,
-- Medical 6; "CBT stages" gone.
SELECT 'p2_rrb' AS check_name,
       (count(*) FILTER (WHERE p.phase_slug = 'cbt-1' AND p.phase_name = 'CBT 1' AND p.phase_order = 1) = 1
        AND count(*) FILTER (WHERE p.phase_slug = 'cbt' AND p.phase_name = 'CBT' AND p.phase_order = 1) = 1
        AND count(*) FILTER (WHERE p.phase_slug = 'cbt-2' AND p.phase_name = 'CBT 2' AND p.phase_order = 2) = 1
        AND count(*) FILTER (WHERE p.phase_slug = 'cbt-stages' OR lower(btrim(p.phase_name)) = 'cbt stages') = 0
        AND count(*) FILTER (WHERE lower(p.phase_name) LIKE 'aptitude%' AND p.phase_order <> 3) = 0
        AND count(*) FILTER (WHERE lower(p.phase_name) LIKE 'skill%' AND p.phase_order <> 4) = 0
        AND count(*) FILTER (WHERE lower(p.phase_name) LIKE 'document verification%' AND p.phase_order <> 5) = 0
        AND count(*) FILTER (WHERE lower(p.phase_name) LIKE 'medical%' AND p.phase_order <> 6) = 0
       ) AS pass,
       coalesce(string_agg(format('%s [%s] order %s', p.phase_name, p.phase_slug, p.phase_order),
                           '; ' ORDER BY p.phase_order, p.phase_slug),
                'no exam-level phases') AS detail
FROM public.exams e
LEFT JOIN public.exam_phases p
  ON p.exam_id = e.id AND p.exam_cycle_id IS NULL AND p.status <> 'cancelled'
WHERE e.slug = 'national-rrb-je-alp-technician';


-- ── Query 3 ── P3: added exam-level phases exist exactly once ────────────────
SELECT 'p3_added_phases' AS check_name,
       bool_and(g.cnt = 1 AND g.order_ok) AS pass,
       string_agg(format('%s/%s x%s%s', g.exam_slug, g.phase_slug, g.cnt,
                         CASE WHEN g.order_ok THEN '' ELSE ' (wrong order or kind)' END),
                  '; ' ORDER BY g.exam_slug, g.phase_slug) AS detail
FROM (
  SELECT a.exam_slug, a.phase_slug,
         count(p.id) AS cnt,
         coalesce(bool_and(p.phase_order = a.phase_order AND p.phase_name = a.phase_name
                           AND p.phase_kind = a.phase_kind), false) AS order_ok
  FROM (VALUES
    ('national-ssc-combined-graduate-level-cgl', 'Tier III', 'tier-iii', 3, 'descriptive_written'),
    ('national-ssc-multi-tasking-staff-mts-havaldar', 'Paper I', 'paper-i', 5, 'objective_written'),
    ('national-ssc-multi-tasking-staff-mts-havaldar', 'Paper II', 'paper-ii', 6, 'descriptive_written'),
    ('ifsca-grade-a', 'Coding Test', 'coding-test', 3, 'other')
  ) AS a(exam_slug, phase_name, phase_slug, phase_order, phase_kind)
  LEFT JOIN public.exams e ON e.slug = a.exam_slug
  LEFT JOIN public.exam_phases p
    ON p.exam_id = e.id AND p.exam_cycle_id IS NULL AND p.phase_slug = a.phase_slug
   AND p.status <> 'cancelled'
  GROUP BY a.exam_slug, a.phase_slug
) g;


-- ── Query 3b ── P3: SSC CGL Document verification moved to order 4 ───────────
SELECT 'p3_cgl_document_verification_order' AS check_name,
       (count(*) = 1 AND bool_and(p.phase_order = 4)) AS pass,
       coalesce(string_agg(format('%s [%s] order %s', p.phase_name, p.phase_slug, p.phase_order), '; '),
                'no Document verification phase') AS detail
FROM public.exams e
JOIN public.exam_phases p
  ON p.exam_id = e.id AND p.exam_cycle_id IS NULL AND p.status <> 'cancelled'
 AND lower(p.phase_name) LIKE 'document verification%'
WHERE e.slug = 'national-ssc-combined-graduate-level-cgl';


-- ── Query 4 ── P4: UGC NET exam-level phase is "CBT" [cbt] ───────────────────
SELECT 'p4_ugc_net' AS check_name,
       (count(*) FILTER (WHERE p.phase_slug = 'cbt' AND p.phase_name = 'CBT') = 1
        AND count(*) FILTER (WHERE p.phase_slug = 'cbt-paper-i-paper-ii'
                                OR lower(btrim(p.phase_name)) = 'cbt paper i + paper ii') = 0
       ) AS pass,
       coalesce(string_agg(format('%s [%s] order %s', p.phase_name, p.phase_slug, p.phase_order),
                           '; ' ORDER BY p.phase_order, p.phase_slug),
                'no exam-level phases') AS detail
FROM public.exams e
LEFT JOIN public.exam_phases p
  ON p.exam_id = e.id AND p.exam_cycle_id IS NULL AND p.status <> 'cancelled'
WHERE e.slug = 'national-ugc-net';


-- ── Query 5 ── P6: every non-cancelled SEBI / PFRDA cycle has ONE Interview ──
-- Also requires one exam-level Interview per exam, and that no cycle-bound
-- Interview added by this fix carries a date.
SELECT 'p6_interviews' AS check_name,
       (NOT EXISTS (
          SELECT 1
          FROM public.exam_cycles c
          JOIN public.exams e ON e.id = c.exam_id
          WHERE e.slug IN ('sebi-grade-a', 'pfrda-grade-a')
            AND c.status <> 'cancelled'
            AND (SELECT count(*) FROM public.exam_phases p
                  WHERE p.exam_cycle_id = c.id AND p.status <> 'cancelled'
                    AND (p.phase_kind = 'interview' OR p.phase_name ILIKE '%interview%')) <> 1)
        AND NOT EXISTS (
          SELECT 1 FROM public.exams e
          WHERE e.slug IN ('sebi-grade-a', 'pfrda-grade-a')
            AND (SELECT count(*) FROM public.exam_phases p
                  WHERE p.exam_id = e.id AND p.exam_cycle_id IS NULL AND p.status <> 'cancelled'
                    AND (p.phase_kind = 'interview' OR p.phase_name ILIKE '%interview%')) <> 1)
        AND NOT EXISTS (
          SELECT 1 FROM public.exam_phases p
          WHERE p.metadata ->> 'added_by' = 'PHASE-FIX-1'
            AND p.exam_cycle_id IS NOT NULL
            AND (p.phase_start IS NOT NULL OR p.phase_end IS NOT NULL))
       ) AS pass,
       (SELECT string_agg(format('%s %s: %s interview phase(s)%s', e.slug, c.cycle_name,
                                 (SELECT count(*) FROM public.exam_phases p
                                   WHERE p.exam_cycle_id = c.id AND p.status <> 'cancelled'
                                     AND (p.phase_kind = 'interview' OR p.phase_name ILIKE '%interview%')),
                                 coalesce(' [' || (SELECT string_agg(p.phase_slug, ', ')
                                                     FROM public.exam_phases p
                                                    WHERE p.exam_cycle_id = c.id
                                                      AND p.metadata ->> 'added_by' = 'PHASE-FIX-1') || ']', '')),
                          '; ' ORDER BY e.slug, c.year, c.cycle_name)
          FROM public.exam_cycles c
          JOIN public.exams e ON e.id = c.exam_id
         WHERE e.slug IN ('sebi-grade-a', 'pfrda-grade-a')
           AND c.status <> 'cancelled') AS detail;


-- ── Query 6 ── Audit rows written by the migration ───────────────────────────
-- pass = at least one PHASE-FIX-1 audit row exists and none is duplicated per
-- (action, phase). Re-applying the migration must not change `detail`.
SELECT 'audit_rows' AS check_name,
       (count(*) > 0 AND count(*) = count(DISTINCT (a.action, a.entity_id))) AS pass,
       format('%s rows: %s create, %s update, %s cancel, %s delete', count(*),
              count(*) FILTER (WHERE a.action = 'registry.phase_fix_1.phase_create'),
              count(*) FILTER (WHERE a.action = 'registry.phase_fix_1.phase_update'),
              count(*) FILTER (WHERE a.action = 'registry.phase_fix_1.phase_cancel'),
              count(*) FILTER (WHERE a.action = 'registry.phase_fix_1.phase_delete')) AS detail
FROM public.admin_audit_logs a
WHERE a.notes = 'PHASE-FIX-1';


-- ── Query 7 ── Evidence: the audit rows themselves ───────────────────────────
SELECT a.created_at, a.action, a.entity_id,
       a.old_value ->> 'exam_slug' AS exam_slug_before,
       a.old_value ->> 'phase_name' AS name_before,
       a.old_value ->> 'phase_slug' AS slug_before,
       a.old_value ->> 'phase_order' AS order_before,
       a.new_value ->> 'exam_slug' AS exam_slug_after,
       a.new_value ->> 'phase_name' AS name_after,
       a.new_value ->> 'phase_slug' AS slug_after,
       a.new_value ->> 'phase_order' AS order_after,
       a.new_value ->> 'status' AS status_after,
       a.new_value -> 'dependents' AS dependents
FROM public.admin_audit_logs a
WHERE a.notes = 'PHASE-FIX-1'
ORDER BY a.created_at, a.action, a.entity_id;


-- ── Query 8 ── G6: no phase still carries an old slug ────────────────────────
-- Pass when no phase of the three renamed exams / CTET — exam-level or
-- cycle-bound — is still on an old slug, except the rows the migration skipped
-- with a WARNING: a rename whose cycle already had the new slug (it has a
-- 'registry.phase_fix_1.phase_rename_skipped' audit row), or a referenced
-- "or-paper-ii" that was cancelled instead of removed. `detail` lists the
-- offending rows first, then the skipped ones (for the operator to resolve).
WITH old_slug_phases AS (
  SELECT e.slug AS exam_slug, p.id, p.phase_slug, p.status, p.exam_cycle_id,
         coalesce(c.cycle_name, 'exam-level') AS scope,
         (p.phase_slug = 'or-paper-ii' AND p.status = 'cancelled')
         OR EXISTS (
           SELECT 1 FROM public.admin_audit_logs a
           WHERE a.notes = 'PHASE-FIX-1'
             AND a.action = 'registry.phase_fix_1.phase_rename_skipped'
             AND a.entity_id = p.id::text) AS skipped
  FROM public.exam_phases p
  JOIN public.exams e ON e.id = p.exam_id
  LEFT JOIN public.exam_cycles c ON c.id = p.exam_cycle_id
  WHERE (e.slug = 'national-ctet-central-teacher-eligibility-test'
         AND p.phase_slug IN ('paper-i-and', 'or-paper-ii'))
     OR (e.slug = 'national-rrb-je-alp-technician' AND p.phase_slug = 'cbt-stages')
     OR (e.slug = 'national-ugc-net' AND p.phase_slug = 'cbt-paper-i-paper-ii')
)
SELECT
  'g6_no_old_slugs' AS check_name,
  count(*) FILTER (WHERE NOT skipped) = 0 AS pass,
  format('%s on an old slug, not skipped: [%s]; %s skipped with a WARNING: [%s]',
         count(*) FILTER (WHERE NOT skipped),
         coalesce(string_agg(exam_slug || '/' || phase_slug || ' @ ' || scope, '; '
                             ORDER BY exam_slug, scope) FILTER (WHERE NOT skipped), ''),
         count(*) FILTER (WHERE skipped),
         coalesce(string_agg(exam_slug || '/' || phase_slug || ' @ ' || scope || ' (' || status || ')', '; '
                             ORDER BY exam_slug, scope) FILTER (WHERE skipped), '')) AS detail
FROM old_slug_phases;
