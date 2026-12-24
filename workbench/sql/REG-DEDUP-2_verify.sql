-- REG-DEDUP-2 -- verify, run AFTER applying migration 366. READ-ONLY. NOT EXECUTED BY AUTHOR.
-- Each block below is ONE statement (one SELECT). Paste and run them one at a time.

-- ── Block 1: the state of all 12 rows ────────────────────────────────────────────────────
-- Expected: result = 'ok' on every row. 'STILL ACTIVE' on a hide / umbrella row means 366
-- skipped it: its WARNING, and block 5 of the census, say why.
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
SELECT s.role, s.slug, e.is_active, e.management_mode,
       CASE WHEN e.id IS NULL THEN 'ABSENT'
            WHEN s.role IN ('hide', 'umbrella') AND e.is_active THEN 'STILL ACTIVE'
            WHEN s.role NOT IN ('hide', 'umbrella') AND NOT e.is_active THEN 'WRONGLY HIDDEN'
            ELSE 'ok' END AS result
FROM slugs s
LEFT JOIN public.exams e ON e.slug = s.slug
ORDER BY s.role, s.slug;

-- ── Block 2: the audit rows ──────────────────────────────────────────────────────────────
-- Expected: one row per exam hidden (6 when nothing was skipped), and never more than one per
-- slug, however many times 366 was applied.
SELECT new_value->>'slug' AS slug, new_value->>'kind' AS kind,
       new_value->>'canonical_slug' AS canonical_slug,
       new_value->>'hidden_user_rows' AS user_rows,
       new_value->>'hidden_tracked_rows' AS tracked_rows,
       new_value->>'hidden_published_rows' AS published_rows,
       created_at
FROM public.admin_audit_logs
WHERE notes = 'REG-DEDUP-2' AND action = 'registry.reg_dedup_2.exam_retire'
ORDER BY slug, created_at;

-- ── Block 3: learners left on a hidden row ───────────────────────────────────────────────
-- Expected: 0 rows. Any row is a learner whose planner now stops with exam_inactive; they
-- can pick another exam themselves, or a follow-up re-points them.
WITH slugs(slug) AS (VALUES
('bihar-integrated-combined-competitive-examination'),
  ('rajasthan-rajasthan-state-and-subordinate-services'),
  ('national-state-police-constable-si-exams'),
  ('national-state-teacher-eligibility-tests-tets'),
  ('national-state-teacher-recruitment-exams'),
  ('national-high-court-district-court-exams')
)
SELECT e.slug, x.source, x.learners
FROM slugs s
JOIN public.exams e ON e.slug = s.slug AND NOT e.is_active
CROSS JOIN LATERAL (
  SELECT 'profiles.target_exam' AS source, count(*) AS learners
  FROM public.profiles p WHERE p.target_exam IN (e.id::text, e.slug)
  UNION ALL
  SELECT 'aspirant_preferences.target_exams', count(*)
  FROM public.aspirant_preferences a WHERE e.slug = ANY (a.target_exams)
  UNION ALL
  SELECT 'study_plans (active)', count(*)
  FROM public.study_plans sp
  WHERE sp.status = 'active' AND (sp.exam_id = e.id
        OR (sp.exam_id IS NULL AND sp.target_exam IN (e.id::text, e.slug)))
) x
WHERE x.learners > 0
ORDER BY e.slug, x.source;
