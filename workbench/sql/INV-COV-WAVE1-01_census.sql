-- INV-COV-WAVE1-01 — Wave 1 coverage census (READ ONLY). Do not run as part of the investigation PR.
--
-- Run in the Supabase SQL editor (or psql) as an operator. Every statement is a SELECT inside
-- BEGIN READ ONLY … ROLLBACK, so nothing can be written even by accident.
--
-- Columns verified against migrations:
--   exams(id, slug, name, is_active)                                       030:16-29
--   exam_phases(id, exam_id, exam_cycle_id, phase_name, phase_slug,
--               phase_order, stream_id)                                    030:50-67, 242:90
--   exam_phase_sections(id, exam_phase_id, subject_id, section_label,
--               question_count, sort_order, stream_id, metadata)          030:77-93, 242:92, 333
--   exam_phase_section_subjects(section_id, subject_id, is_primary)       327:48-54
--   exam_topic_coverage(id, exam_id, exam_cycle_id, exam_phase_id,
--               section_id, topic_id, reviewer_status, review_notes,
--               metadata, stream_id)                                       030:95-125, 242:94
--     reviewer_status ∈ draft|pending_review|reviewed|locked|rejected      030:116-117
--   topics(id, subject_id, parent_topic_id, slug, name, level, is_active)  029:29-44
--   subjects(id, slug, name)                                               029:6-17
--   mock_question_bank(id, exam_id, subject_id, topic_id, microtopic_id,
--               difficulty, reviewer_status, source_kind, pyq_question_id,
--               metadata)                                                  135:58-78, 136:58, 161:41, 183:41, 309:33
--     usable = reviewer_status IN ('verified','published','live')         study_os/pyq_practice.py:41 (_SELECTABLE)
--     tier   = metadata->>'exam_tier' ∈ foundation|officer (authored QRE)  workbench/corpus/qre/reglib.py:77
--     difficulty ∈ easy|medium|hard                                        135 CHECK
--
-- Shared subjects (ids from the pattern packs in workbench/pattern/packs/**):
--   55555555-5555-5555-5555-555555555551  quantitative-aptitude
--   55555555-5555-5555-5555-555555555552  english-language
--   55555555-5555-5555-5555-555555555553  general-intelligence-reasoning
--   cf18392b-3ee8-4046-b6bf-8a0b415bf209  general-knowledge          (workbench/catalogs/ga_topic_ids_live.json)
--   0f2ac69b-bd39-422e-bb0d-a81ac4ad3057  computer-knowledge         (migration 275)
--   05ab8348-18b5-4758-adb2-02c7b1be19a9  financial-awareness        (topic_catalog_regulatory.json)
--   eefc39fd-868d-48a6-8fb3-265ed57999d8  banking                    (topic_catalog_regulatory.json)
--   eb273a33-ea0e-4ca7-ac8f-32afe2be5d48  finance
--   ede9de7a-f24e-4b3b-bba2-fdd8d10f3fff  economics
--   33c1f18c-b6f8-4ce6-b790-acee75f5b750  insurance

BEGIN READ ONLY;

-- ─────────────────────────────────────────────────────────────────────────────
-- Q0. Wave 1 + M2 exams resolve (expect 19 rows, all is_active = true).
-- ─────────────────────────────────────────────────────────────────────────────
WITH wave(slug, family) AS (VALUES
  ('national-ssc-combined-graduate-level-cgl',          'SSC'),
  ('national-ssc-combined-higher-secondary-level-chsl', 'SSC'),
  ('national-ssc-multi-tasking-staff-mts-havaldar',     'SSC'),
  ('national-ssc-gd-constable',                         'SSC'),
  ('national-ssc-cpo-delhi-police-capf-sub-inspector',  'SSC'),
  ('rrb-ntpc',                                          'Railways'),
  ('national-rrb-group-d-level-1',                      'Railways'),
  ('ibps-po',                                           'Banking'),
  ('national-ibps-clerk',                               'Banking'),
  ('national-ibps-rrb-officer-scale-i-ii-iii',          'Banking'),
  ('national-ibps-rrb-office-assistant',                'Banking'),
  ('sbi-po',                                            'Banking'),
  ('national-sbi-clerk-junior-associate',               'Banking'),
  ('national-rbi-assistant',                            'Banking'),
  ('national-nabard-grade-a',                           'Core'),
  ('rbi-grade-b',                                       'Core'),
  ('sebi-grade-a',                                      'Core'),
  ('pfrda-grade-a',                                     'Core'),
  ('ifsca-grade-a',                                     'Core')
)
SELECT w.family, w.slug, e.id AS exam_id, e.name, e.is_active,
       CASE WHEN e.id IS NULL THEN 'MISSING' ELSE 'ok' END AS resolved
FROM wave w
LEFT JOIN public.exams e ON e.slug = w.slug
ORDER BY w.family, w.slug;

-- ─────────────────────────────────────────────────────────────────────────────
-- Q1. Phases and sections per Wave 1 exam (is there anything to hang section_id on?).
-- ─────────────────────────────────────────────────────────────────────────────
SELECT e.slug, ph.id AS phase_id, ph.phase_name, ph.phase_slug, ph.phase_order,
       ph.exam_cycle_id, ph.stream_id AS phase_stream,
       s.id AS section_id, s.section_label, s.subject_id, sub.slug AS primary_subject,
       s.question_count, s.sort_order,
       (SELECT string_agg(sb.slug, ', ' ORDER BY sb.slug)
          FROM public.exam_phase_section_subjects ess
          JOIN public.subjects sb ON sb.id = ess.subject_id
         WHERE ess.section_id = s.id) AS section_subjects
FROM public.exams e
JOIN public.exam_phases ph ON ph.exam_id = e.id
LEFT JOIN public.exam_phase_sections s ON s.exam_phase_id = ph.id
LEFT JOIN public.subjects sub ON sub.id = s.subject_id
WHERE e.slug IN (
  'national-ssc-combined-graduate-level-cgl','national-ssc-combined-higher-secondary-level-chsl',
  'national-ssc-multi-tasking-staff-mts-havaldar','national-ssc-gd-constable',
  'national-ssc-cpo-delhi-police-capf-sub-inspector','rrb-ntpc','national-rrb-group-d-level-1',
  'ibps-po','national-ibps-clerk','national-ibps-rrb-officer-scale-i-ii-iii',
  'national-ibps-rrb-office-assistant','sbi-po','national-sbi-clerk-junior-associate',
  'national-rbi-assistant','national-nabard-grade-a','rbi-grade-b','sebi-grade-a',
  'pfrda-grade-a','ifsca-grade-a')
ORDER BY e.slug, ph.phase_order, ph.exam_cycle_id NULLS FIRST, s.sort_order, s.section_label;

-- ─────────────────────────────────────────────────────────────────────────────
-- Q2. Existing coverage rows per Wave 1 exam by status, and how many carry a section / phase.
-- ─────────────────────────────────────────────────────────────────────────────
SELECT e.slug, c.reviewer_status,
       count(*)                                        AS rows,
       count(*) FILTER (WHERE c.section_id IS NOT NULL) AS with_section,
       count(*) FILTER (WHERE c.exam_phase_id IS NOT NULL) AS with_phase,
       count(*) FILTER (WHERE c.exam_cycle_id IS NOT NULL) AS with_cycle,
       count(DISTINCT c.topic_id)                       AS distinct_topics
FROM public.exams e
JOIN public.exam_topic_coverage c ON c.exam_id = e.id
WHERE e.slug IN (
  'national-ssc-combined-graduate-level-cgl','national-ssc-combined-higher-secondary-level-chsl',
  'national-ssc-multi-tasking-staff-mts-havaldar','national-ssc-gd-constable',
  'national-ssc-cpo-delhi-police-capf-sub-inspector','rrb-ntpc','national-rrb-group-d-level-1',
  'ibps-po','national-ibps-clerk','national-ibps-rrb-officer-scale-i-ii-iii',
  'national-ibps-rrb-office-assistant','sbi-po','national-sbi-clerk-junior-associate',
  'national-rbi-assistant','national-nabard-grade-a','rbi-grade-b','sebi-grade-a',
  'pfrda-grade-a','ifsca-grade-a')
GROUP BY e.slug, c.reviewer_status
ORDER BY e.slug, c.reviewer_status;

-- Q2b. Locked coverage per exam × subject × topic level (what the roadmap actually reads).
SELECT e.slug, sub.slug AS subject, t.level,
       count(*) AS locked_rows,
       count(*) FILTER (WHERE t.parent_topic_id IS NULL) AS root_topics,
       count(*) FILTER (WHERE c.section_id IS NULL) AS no_section
FROM public.exams e
JOIN public.exam_topic_coverage c ON c.exam_id = e.id AND c.reviewer_status = 'locked'
JOIN public.topics t ON t.id = c.topic_id
JOIN public.subjects sub ON sub.id = t.subject_id
WHERE e.slug IN ('national-ssc-combined-graduate-level-cgl','national-nabard-grade-a','rbi-grade-b',
                 'sebi-grade-a','pfrda-grade-a','ifsca-grade-a','ibps-po','sbi-po')
GROUP BY e.slug, sub.slug, t.level
ORDER BY e.slug, sub.slug, t.level;

-- ─────────────────────────────────────────────────────────────────────────────
-- Q3. Shared topic pools: per shared topic (level='topic' root, or any parent of a microtopic in a
--     shared subject), usable bank rows by tier × difficulty. Counts bank rows tagged to the topic
--     itself OR to any of its child microtopics.
-- ─────────────────────────────────────────────────────────────────────────────
WITH shared_subj(id) AS (VALUES
  ('55555555-5555-5555-5555-555555555551'::uuid),
  ('55555555-5555-5555-5555-555555555552'::uuid),
  ('55555555-5555-5555-5555-555555555553'::uuid),
  ('cf18392b-3ee8-4046-b6bf-8a0b415bf209'::uuid),
  ('0f2ac69b-bd39-422e-bb0d-a81ac4ad3057'::uuid),
  ('05ab8348-18b5-4758-adb2-02c7b1be19a9'::uuid),
  ('eefc39fd-868d-48a6-8fb3-265ed57999d8'::uuid),
  ('33c1f18c-b6f8-4ce6-b790-acee75f5b750'::uuid)
),
parent_topics AS (
  SELECT t.id, t.name, t.slug, t.subject_id, t.is_active
  FROM public.topics t
  JOIN shared_subj ss ON ss.id = t.subject_id
  WHERE t.parent_topic_id IS NULL
),
leaf AS (           -- topic → itself + direct children (the QRE/GK trees are two-level: 270:5-6)
  SELECT p.id AS topic_id, p.id AS node_id FROM parent_topics p
  UNION ALL
  SELECT p.id, c.id FROM parent_topics p JOIN public.topics c ON c.parent_topic_id = p.id
),
usable AS (
  SELECT q.id, q.difficulty, coalesce(q.metadata->>'exam_tier', 'untiered') AS tier,
         q.source_kind, coalesce(q.microtopic_id, q.topic_id) AS node_id
  FROM public.mock_question_bank q
  WHERE q.reviewer_status::text IN ('verified', 'published', 'live')
)
SELECT sub.slug AS subject, p.name AS topic, p.id AS topic_id, p.is_active,
       count(u.id)                                                      AS usable_total,
       count(u.id) FILTER (WHERE u.tier = 'foundation')                 AS foundation,
       count(u.id) FILTER (WHERE u.tier = 'officer')                    AS officer,
       count(u.id) FILTER (WHERE u.tier = 'untiered')                   AS untiered,
       count(u.id) FILTER (WHERE u.difficulty = 'easy')                 AS easy,
       count(u.id) FILTER (WHERE u.difficulty = 'medium')               AS medium,
       count(u.id) FILTER (WHERE u.difficulty = 'hard')                 AS hard,
       count(u.id) FILTER (WHERE u.tier = 'foundation' AND u.difficulty = 'easy')   AS f_easy,
       count(u.id) FILTER (WHERE u.tier = 'foundation' AND u.difficulty = 'medium') AS f_medium,
       count(u.id) FILTER (WHERE u.tier = 'officer'    AND u.difficulty = 'hard')   AS o_hard,
       count(u.id) FILTER (WHERE u.source_kind = 'authored')            AS authored,
       count(u.id) FILTER (WHERE u.source_kind IS DISTINCT FROM 'authored') AS pyq_or_other
FROM parent_topics p
JOIN public.subjects sub ON sub.id = p.subject_id
LEFT JOIN leaf l ON l.topic_id = p.id
LEFT JOIN usable u ON u.node_id = l.node_id
GROUP BY sub.slug, p.name, p.id, p.is_active
ORDER BY sub.slug, usable_total DESC, p.name;

-- Q3b. Pool floor check: shared topics with < 15 usable foundation-tier rows (SSC/IBPS-clerk level).
WITH shared_subj(id) AS (VALUES
  ('55555555-5555-5555-5555-555555555551'::uuid),
  ('55555555-5555-5555-5555-555555555552'::uuid),
  ('55555555-5555-5555-5555-555555555553'::uuid),
  ('cf18392b-3ee8-4046-b6bf-8a0b415bf209'::uuid),
  ('0f2ac69b-bd39-422e-bb0d-a81ac4ad3057'::uuid)
)
SELECT sub.slug, p.name, count(DISTINCT q.id) AS foundation_usable
FROM public.topics p
JOIN shared_subj ss ON ss.id = p.subject_id
JOIN public.subjects sub ON sub.id = p.subject_id
LEFT JOIN public.topics c ON c.parent_topic_id = p.id
LEFT JOIN public.mock_question_bank q
       ON coalesce(q.microtopic_id, q.topic_id) IN (p.id, c.id)
      AND q.reviewer_status::text IN ('verified', 'published', 'live')
      AND q.metadata->>'exam_tier' = 'foundation'
WHERE p.parent_topic_id IS NULL AND p.is_active
GROUP BY sub.slug, p.name
HAVING count(DISTINCT q.id) < 15
ORDER BY sub.slug, foundation_usable;

-- ─────────────────────────────────────────────────────────────────────────────
-- Q4. NABARD + RBI Grade B: parent-coverage state of every LOCKED covered topic.
--     Diagnoses WHY the tree is not visible. roadmap.load_roadmap_inputs walks ancestors only when
--     the parent is active AND in one of the coverage subjects (roadmap.py:218-240), so each row is
--     classified:
--       no_parent           covered topic is a root (flat — nothing to group under)
--       parent_inactive     parent exists but is_active=false (dropped by the walk)
--       parent_other_subj   parent sits in a different subject (dropped by the .in_("subject_id"))
--       parent_uncovered    parent active, same subject, no locked row for this exam
--       parent_covered      parent has a locked row for this exam
-- ─────────────────────────────────────────────────────────────────────────────
WITH x AS (
  SELECT e.slug, e.id AS exam_id, c.id AS cov_id, c.exam_phase_id, c.section_id,
         t.id AS topic_id, t.name AS topic, t.level, t.subject_id,
         p.id AS parent_id, p.name AS parent, p.level AS parent_level,
         p.is_active AS parent_active, p.subject_id AS parent_subject
  FROM public.exams e
  JOIN public.exam_topic_coverage c ON c.exam_id = e.id AND c.reviewer_status = 'locked'
  JOIN public.topics t ON t.id = c.topic_id
  LEFT JOIN public.topics p ON p.id = t.parent_topic_id
  WHERE e.slug IN ('national-nabard-grade-a', 'rbi-grade-b')
)
SELECT x.slug, sub.slug AS subject,
       CASE
         WHEN x.parent_id IS NULL THEN 'no_parent'
         WHEN x.parent_active IS FALSE THEN 'parent_inactive'
         WHEN x.parent_subject <> x.subject_id THEN 'parent_other_subj'
         WHEN EXISTS (SELECT 1 FROM public.exam_topic_coverage pc
                       WHERE pc.exam_id = x.exam_id AND pc.topic_id = x.parent_id
                         AND pc.reviewer_status = 'locked') THEN 'parent_covered'
         ELSE 'parent_uncovered'
       END AS parent_state,
       count(*) AS locked_rows,
       count(DISTINCT x.parent_id) AS distinct_parents,
       count(*) FILTER (WHERE x.section_id IS NULL) AS no_section
FROM x JOIN public.subjects sub ON sub.id = x.subject_id
GROUP BY 1, 2, 3
ORDER BY 1, 2, 3;

-- Q4b. The parents themselves (the rows a coverage batch would create), with child count, the
--      phases their children's coverage sits on, and existing non-locked rows on the parent.
SELECT e.slug, sub.slug AS subject, p.id AS parent_id, p.name AS parent, p.level, p.is_active,
       count(DISTINCT c.topic_id) AS covered_children,
       string_agg(DISTINCT coalesce(ph.phase_name, '(no phase)'), ', ') AS child_phases,
       (SELECT string_agg(pc.reviewer_status, ', ')
          FROM public.exam_topic_coverage pc
         WHERE pc.exam_id = e.id AND pc.topic_id = p.id) AS parent_coverage_statuses
FROM public.exams e
JOIN public.exam_topic_coverage c ON c.exam_id = e.id AND c.reviewer_status = 'locked'
JOIN public.topics t ON t.id = c.topic_id
JOIN public.topics p ON p.id = t.parent_topic_id
JOIN public.subjects sub ON sub.id = p.subject_id
LEFT JOIN public.exam_phases ph ON ph.id = c.exam_phase_id
WHERE e.slug IN ('national-nabard-grade-a', 'rbi-grade-b')
GROUP BY e.id, e.slug, sub.slug, p.id, p.name, p.level, p.is_active
ORDER BY e.slug, sub.slug, p.name;

-- ─────────────────────────────────────────────────────────────────────────────
-- Q5. SSC CGL: the 69 locked rows by subject/topic, and which shared QRE/GK parent topics have NO
--     SSC CGL coverage (the gap vs Tier I/II).
-- ─────────────────────────────────────────────────────────────────────────────
SELECT sub.slug AS subject, t.level, t.name AS topic, p.name AS parent,
       ph.phase_name, c.section_id, c.reviewer_status
FROM public.exams e
JOIN public.exam_topic_coverage c ON c.exam_id = e.id
JOIN public.topics t ON t.id = c.topic_id
LEFT JOIN public.topics p ON p.id = t.parent_topic_id
JOIN public.subjects sub ON sub.id = t.subject_id
LEFT JOIN public.exam_phases ph ON ph.id = c.exam_phase_id
WHERE e.slug = 'national-ssc-combined-graduate-level-cgl'
ORDER BY c.reviewer_status, sub.slug, p.name NULLS FIRST, t.name;

SELECT sub.slug AS subject, p.name AS shared_topic_without_ssc_cgl_coverage, p.id
FROM public.topics p
JOIN public.subjects sub ON sub.id = p.subject_id
WHERE p.parent_topic_id IS NULL AND p.is_active
  AND p.subject_id IN ('55555555-5555-5555-5555-555555555551','55555555-5555-5555-5555-555555555552',
                       '55555555-5555-5555-5555-555555555553','cf18392b-3ee8-4046-b6bf-8a0b415bf209',
                       '0f2ac69b-bd39-422e-bb0d-a81ac4ad3057')
  AND NOT EXISTS (
    SELECT 1 FROM public.exam_topic_coverage c
    JOIN public.exams e ON e.id = c.exam_id AND e.slug = 'national-ssc-combined-graduate-level-cgl'
    WHERE c.topic_id = p.id AND c.reviewer_status IN ('reviewed', 'locked'))
ORDER BY sub.slug, p.name;

-- ─────────────────────────────────────────────────────────────────────────────
-- Q6. SEBI / PFRDA / IFSCA: locked coverage without section_id, by subject, and for each topic the
--     candidate sections whose subject set contains the topic's subject (exam_phase_section_subjects
--     ∪ the section's primary subject). n_candidates > 1 = topic belongs to more than one paper.
-- ─────────────────────────────────────────────────────────────────────────────
WITH cov AS (
  SELECT e.slug, e.id AS exam_id, c.id AS cov_id, c.exam_phase_id, c.topic_id, t.subject_id
  FROM public.exams e
  JOIN public.exam_topic_coverage c ON c.exam_id = e.id AND c.reviewer_status = 'locked'
  JOIN public.topics t ON t.id = c.topic_id
  WHERE e.slug IN ('sebi-grade-a', 'pfrda-grade-a', 'ifsca-grade-a') AND c.section_id IS NULL
),
sec AS (
  SELECT ph.exam_id, ph.id AS phase_id, ph.phase_name, ph.exam_cycle_id, s.id AS section_id,
         s.section_label, s.subject_id
  FROM public.exam_phases ph JOIN public.exam_phase_sections s ON s.exam_phase_id = ph.id
  UNION
  SELECT ph.exam_id, ph.id, ph.phase_name, ph.exam_cycle_id, s.id, s.section_label, ess.subject_id
  FROM public.exam_phases ph
  JOIN public.exam_phase_sections s ON s.exam_phase_id = ph.id
  JOIN public.exam_phase_section_subjects ess ON ess.section_id = s.id
)
SELECT cov.slug, sb.slug AS subject,
       count(DISTINCT cov.cov_id) AS locked_rows_no_section,
       count(DISTINCT cov.cov_id) FILTER (WHERE cov.exam_phase_id IS NULL) AS no_phase,
       string_agg(DISTINCT sec.phase_name || ' / ' || sec.section_label, ' | ') AS candidate_sections,
       count(DISTINCT sec.section_label) AS n_candidate_labels
FROM cov
JOIN public.subjects sb ON sb.id = cov.subject_id
LEFT JOIN sec ON sec.exam_id = cov.exam_id AND sec.subject_id = cov.subject_id
GROUP BY cov.slug, sb.slug
ORDER BY cov.slug, sb.slug;

ROLLBACK;
