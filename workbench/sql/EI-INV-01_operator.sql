BEGIN TRANSACTION READ ONLY;
-- EI-INV-01 operator SQL — Exam Intelligence capability discovery (read-only).
-- Authored from repo inspection at branch investigate/ei-inv-01; NOT executed by the agent.
-- Every table/column token carries a trailing `-- <migration file>:<line>` cite (file:line where it is
-- created or last altered). Lines marked `derived:` reference subquery aliases whose sources are cited inline.
-- Fixture exclusion: exam ids 22222222-* / 33333333-*, plus slugs 'e2e-%' (see report §7).
-- Recruitment-side facts reach the exam grid only through recruitments.exam_id; unlinked recruitments are
-- visible in Q0 only.
-- Output shape for Q1..Q13 and the final grid: exam_slug | dimension | row_count | latest_ts | notes.

-- Q0: live exam roster — expect one row per non-fixture exam (exams side) and per recruitment (recruitments side),
--     with active flag, phase count (exam phases / recruitment selection stages) and cycle count.
SELECT
  'exams'::text AS side,
  x.slug AS slug,                                 -- 030_exam_registry_cycles_phases.sql:19
  x.name AS name,                                 -- 030_exam_registry_cycles_phases.sql:20
  o.name AS conducting_body,                      -- 002_core_runtime_schema.sql:34
  x.is_active::text AS active_flag,               -- 030_exam_registry_cycles_phases.sql:25
  x.management_mode AS management_mode,           -- 172_exam_portfolio_lanes.sql:4
  (SELECT count(*)
     FROM public.exam_phases p                    -- 030_exam_registry_cycles_phases.sql:50
    WHERE p.exam_id                               -- 030_exam_registry_cycles_phases.sql:52
        = x.id) AS phase_count,                   -- 030_exam_registry_cycles_phases.sql:17
  (SELECT count(*)
     FROM public.exam_cycles c                    -- 030_exam_registry_cycles_phases.sql:31
    WHERE c.exam_id                               -- 030_exam_registry_cycles_phases.sql:33
        = x.id) AS cycle_count,                   -- 030_exam_registry_cycles_phases.sql:17
  (SELECT count(*)
     FROM public.exam_cycles c2                   -- 030_exam_registry_cycles_phases.sql:31
    WHERE c2.exam_id                              -- 030_exam_registry_cycles_phases.sql:33
        = x.id                                    -- 030_exam_registry_cycles_phases.sql:17
      AND c2.reviewer_status = 'verified') AS verified_cycle_count,  -- 261_exam_cycles_trust_gate.sql:53
  NULL::uuid AS bridged_exam_id
FROM public.exams x                               -- 030_exam_registry_cycles_phases.sql:16
LEFT JOIN public.organizations o                  -- 002_core_runtime_schema.sql:34
  ON o.id                                         -- 002_core_runtime_schema.sql:34
   = x.conducting_organization_id                 -- 167_exam_registry_conducting_org_calendar_status.sql:18
WHERE x.id::text NOT LIKE '22222222-%'            -- 030_exam_registry_cycles_phases.sql:17
  AND x.id::text NOT LIKE '33333333-%'            -- 030_exam_registry_cycles_phases.sql:17
  AND x.slug NOT LIKE 'e2e-%'                     -- 030_exam_registry_cycles_phases.sql:19
UNION ALL
SELECT
  'recruitments'::text,
  coalesce(r.slug,                                -- 026_canonical_promotion_contract.sql:9
           r.name),                               -- 002_core_runtime_schema.sql:35
  r.name,                                         -- 002_core_runtime_schema.sql:35
  o2.name,                                        -- 002_core_runtime_schema.sql:34
  r.status,                                       -- 002_core_runtime_schema.sql:35
  r.publish_status,                               -- 009_schema_sync.sql:65
  (SELECT count(*)
     FROM public.post_selection_stages pss        -- 047_post_fees_and_selection_stages.sql:31
     JOIN public.posts po                         -- 002_core_runtime_schema.sql:36
       ON po.id                                   -- 002_core_runtime_schema.sql:36
        = pss.post_id                             -- 047_post_fees_and_selection_stages.sql:33
    WHERE po.recruitment_id                       -- 002_core_runtime_schema.sql:36
        = r.id),                                  -- 002_core_runtime_schema.sql:35
  NULL::bigint,
  NULL::bigint,
  r.exam_id                                       -- 049_attempt_identity_split.sql:81
FROM public.recruitments r                        -- 002_core_runtime_schema.sql:35
LEFT JOIN public.organizations o2                 -- 002_core_runtime_schema.sql:34
  ON o2.id                                        -- 002_core_runtime_schema.sql:34
   = r.organization_id                            -- 002_core_runtime_schema.sql:35
WHERE r.id::text NOT LIKE '22222222-%'            -- 002_core_runtime_schema.sql:35
  AND r.id::text NOT LIKE '33333333-%'            -- 002_core_runtime_schema.sql:35
ORDER BY 1, 2;

-- Q1: D1 Exam identity & structure — expect one row per non-fixture exam; cycles/phases/sections/streams counts; 'no_conducting_org' flag when conducting body unset
SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D1'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      c.exam_id AS exam_id,                       -- 030_exam_registry_cycles_phases.sql:33
      c.id AS row_id,                             -- 030_exam_registry_cycles_phases.sql:32
      c.updated_at AS ts,                         -- 030_exam_registry_cycles_phases.sql:46
      'cycle/' || c.reviewer_status AS kind       -- 261_exam_cycles_trust_gate.sql:53
    FROM public.exam_cycles c                     -- 030_exam_registry_cycles_phases.sql:31
    UNION ALL
    SELECT
      p.exam_id,                                  -- 030_exam_registry_cycles_phases.sql:52
      p.id,                                       -- 030_exam_registry_cycles_phases.sql:51
      p.updated_at,                               -- 030_exam_registry_cycles_phases.sql:66
      CASE WHEN p.exam_cycle_id IS NULL           -- 030_exam_registry_cycles_phases.sql:53
           THEN 'phase/template' ELSE 'phase/cycle' END
    FROM public.exam_phases p                     -- 030_exam_registry_cycles_phases.sql:50
    UNION ALL
    SELECT
      p2.exam_id,                                 -- 030_exam_registry_cycles_phases.sql:52
      s.id,                                       -- 030_exam_registry_cycles_phases.sql:78
      s.updated_at,                               -- 030_exam_registry_cycles_phases.sql:91
      'section'
    FROM public.exam_phase_sections s             -- 030_exam_registry_cycles_phases.sql:77
    JOIN public.exam_phases p2                    -- 030_exam_registry_cycles_phases.sql:50
      ON p2.id                                    -- 030_exam_registry_cycles_phases.sql:51
       = s.exam_phase_id                          -- 030_exam_registry_cycles_phases.sql:79
    UNION ALL
    SELECT
      st.exam_id,                                 -- 242_exam_streams_schema.sql:46
      st.id,                                      -- 242_exam_streams_schema.sql:45
      st.updated_at,                              -- 242_exam_streams_schema.sql:53
      'stream'
    FROM public.exam_streams st                   -- 242_exam_streams_schema.sql:44
    UNION ALL
    SELECT
      x1.id,                                      -- 030_exam_registry_cycles_phases.sql:17
      NULL::uuid,
      NULL::timestamptz,
      'no_conducting_org'
    FROM public.exams x1                          -- 030_exam_registry_cycles_phases.sql:16
    WHERE x1.conducting_organization_id IS NULL   -- 167_exam_registry_conducting_org_calendar_status.sql:18
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g
ORDER BY 1;

-- Q2: D2 Exam pattern — expect phases/sections with any of duration/question count/marks/negative marking; descriptive requirements; recruitment exam_patterns bridged via recruitments.exam_id
SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D2'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      p.exam_id AS exam_id,                       -- 030_exam_registry_cycles_phases.sql:52
      p.id AS row_id,                             -- 030_exam_registry_cycles_phases.sql:51
      p.updated_at AS ts,                         -- 030_exam_registry_cycles_phases.sql:66
      'phase_pattern' AS kind
    FROM public.exam_phases p                     -- 030_exam_registry_cycles_phases.sql:50
    WHERE p.duration_mins IS NOT NULL             -- 030_exam_registry_cycles_phases.sql:58
       OR p.total_questions IS NOT NULL           -- 030_exam_registry_cycles_phases.sql:59
       OR p.total_marks IS NOT NULL               -- 030_exam_registry_cycles_phases.sql:60
       OR p.negative_marking IS NOT NULL          -- 030_exam_registry_cycles_phases.sql:61
    UNION ALL
    SELECT
      p2.exam_id,                                 -- 030_exam_registry_cycles_phases.sql:52
      s.id,                                       -- 030_exam_registry_cycles_phases.sql:78
      s.updated_at,                               -- 030_exam_registry_cycles_phases.sql:91
      CASE WHEN s.duration_mins IS NOT NULL       -- 030_exam_registry_cycles_phases.sql:84
           THEN 'section_pattern/sectional_timing'
           ELSE 'section_pattern/no_sectional_timing' END
    FROM public.exam_phase_sections s             -- 030_exam_registry_cycles_phases.sql:77
    JOIN public.exam_phases p2                    -- 030_exam_registry_cycles_phases.sql:50
      ON p2.id                                    -- 030_exam_registry_cycles_phases.sql:51
       = s.exam_phase_id                          -- 030_exam_registry_cycles_phases.sql:79
    WHERE s.question_count IS NOT NULL            -- 030_exam_registry_cycles_phases.sql:82
       OR s.marks IS NOT NULL                     -- 030_exam_registry_cycles_phases.sql:83
       OR s.duration_mins IS NOT NULL             -- 030_exam_registry_cycles_phases.sql:84
       OR s.negative_marking IS NOT NULL          -- 030_exam_registry_cycles_phases.sql:85
    UNION ALL
    SELECT
      d.exam_id,                                  -- 205_english_writing_practice_schema.sql:133
      d.id,                                       -- 205_english_writing_practice_schema.sql:132
      d.updated_at,                               -- 205_english_writing_practice_schema.sql:164
      'descriptive/' || d.reviewer_status         -- 205_english_writing_practice_schema.sql:157
    FROM public.exam_descriptive_requirements d   -- 205_english_writing_practice_schema.sql:131
    UNION ALL
    SELECT
      r.exam_id,                                  -- 049_attempt_identity_split.sql:81
      ep.id,                                      -- 011_verified_domain_gap_p1.sql:301
      ep.created_at,                              -- 011_verified_domain_gap_p1.sql:311
      'recruitment_exam_patterns(bridged)'
    FROM public.exam_patterns ep                  -- 011_verified_domain_gap_p1.sql:300
    JOIN public.posts po                          -- 002_core_runtime_schema.sql:36
      ON po.id                                    -- 002_core_runtime_schema.sql:36
       = ep.post_id                               -- 011_verified_domain_gap_p1.sql:302
    JOIN public.recruitments r                    -- 002_core_runtime_schema.sql:35
      ON r.id                                     -- 002_core_runtime_schema.sql:35
       = po.recruitment_id                        -- 002_core_runtime_schema.sql:36
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g
ORDER BY 1;

-- Q3: D3 Syllabus — expect syllabus documents, topic mentions and topic coverage rows per exam (topic tree itself is subject-wide, not exam-keyed)
SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D3'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      sd.exam_id AS exam_id,                      -- 031_syllabus_evidence_mapping.sql:7
      sd.id AS row_id,                            -- 031_syllabus_evidence_mapping.sql:6
      sd.updated_at AS ts,                        -- 031_syllabus_evidence_mapping.sql:22
      'syllabus_document/' || sd.trust_status AS kind  -- 031_syllabus_evidence_mapping.sql:16
    FROM public.syllabus_documents sd             -- 031_syllabus_evidence_mapping.sql:5
    UNION ALL
    SELECT
      stm.exam_id,                                -- 031_syllabus_evidence_mapping.sql:28
      stm.id,                                     -- 031_syllabus_evidence_mapping.sql:26
      stm.created_at,                             -- 031_syllabus_evidence_mapping.sql:47
      'topic_mention/' || stm.reviewer_status     -- 031_syllabus_evidence_mapping.sql:40
    FROM public.syllabus_topic_mentions stm       -- 031_syllabus_evidence_mapping.sql:25
    UNION ALL
    SELECT
      tc.exam_id,                                 -- 030_exam_registry_cycles_phases.sql:97
      tc.id,                                      -- 030_exam_registry_cycles_phases.sql:96
      tc.updated_at,                              -- 030_exam_registry_cycles_phases.sql:121
      'topic_coverage/' || tc.reviewer_status     -- 030_exam_registry_cycles_phases.sql:113
    FROM public.exam_topic_coverage tc            -- 030_exam_registry_cycles_phases.sql:95
    UNION ALL
    SELECT
      ed.exam_id,                                 -- 157_exam_documents.sql:7
      ed.id,                                      -- 157_exam_documents.sql:6
      ed.updated_at,                              -- 157_exam_documents.sql:24
      'syllabus_pdf/' || ed.reviewer_status       -- 157_exam_documents.sql:19
    FROM public.exam_documents ed                 -- 157_exam_documents.sql:5
    WHERE ed.doc_type = 'syllabus'                -- 157_exam_documents.sql:9
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g
ORDER BY 1;

-- Q4: D4 Eligibility — expect exam-side rules (baseline exam_eligibility_rules + cycle-stream rules) by reviewer_status; recruitment-side age criteria bridged via recruitments.exam_id (no timestamp column)
SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D4'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      eer.exam_id AS exam_id,                     -- 110_exam_eligibility_rules.sql:42
      eer.id AS row_id,                           -- 110_exam_eligibility_rules.sql:41
      eer.updated_at AS ts,                       -- 110_exam_eligibility_rules.sql:60
      'baseline_rule/' || eer.reviewer_status AS kind  -- 110_exam_eligibility_rules.sql:55
    FROM public.exam_eligibility_rules eer        -- 110_exam_eligibility_rules.sql:40
    UNION ALL
    SELECT
      eer2.exam_id,                               -- 110_exam_eligibility_rules.sql:42
      eer2.id,                                    -- 110_exam_eligibility_rules.sql:41
      eer2.updated_at,                            -- 110_exam_eligibility_rules.sql:60
      'baseline_rule_without_source_document'
    FROM public.exam_eligibility_rules eer2       -- 110_exam_eligibility_rules.sql:40
    WHERE eer2.source_document_id IS NULL         -- 257_eligibility_document_trust_gate.sql:35
    UNION ALL
    SELECT
      ec.exam_id,                                 -- 030_exam_registry_cycles_phases.sql:33
      ecse.id,                                    -- 248_exam_stream_eligibility.sql:189
      ecse.updated_at,                            -- 248_exam_stream_eligibility.sql:214
      'cycle_stream_rule/' || ecse.reviewer_status  -- 248_exam_stream_eligibility.sql:209
    FROM public.exam_cycle_stream_eligibility ecse  -- 248_exam_stream_eligibility.sql:188
    JOIN public.exam_cycles ec                    -- 030_exam_registry_cycles_phases.sql:31
      ON ec.id                                    -- 030_exam_registry_cycles_phases.sql:32
       = ecse.exam_cycle_id                       -- 248_exam_stream_eligibility.sql:190
    UNION ALL
    SELECT
      r.exam_id,                                  -- 049_attempt_identity_split.sql:81
      ac.id,                                      -- 002_core_runtime_schema.sql:38
      NULL::timestamptz,
      'recruitment_age_criteria(bridged)'
    FROM public.age_criteria ac                   -- 002_core_runtime_schema.sql:38
    JOIN public.posts po                          -- 002_core_runtime_schema.sql:36
      ON po.id                                    -- 002_core_runtime_schema.sql:36
       = ac.post_id                               -- 002_core_runtime_schema.sql:38
    JOIN public.recruitments r                    -- 002_core_runtime_schema.sql:35
      ON r.id                                     -- 002_core_runtime_schema.sql:35
       = po.recruitment_id                        -- 002_core_runtime_schema.sql:36
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g
ORDER BY 1;

-- Q5: D5 Notification & calendar — expect exam cycles with each key date populated; phase dates; date_change policy updates; recruitment apply windows and lifecycle events bridged via recruitments.exam_id
SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D5'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      c.exam_id AS exam_id,                       -- 030_exam_registry_cycles_phases.sql:33
      c.id AS row_id,                             -- 030_exam_registry_cycles_phases.sql:32
      c.updated_at AS ts,                         -- 030_exam_registry_cycles_phases.sql:46
      'cycle/' || c.reviewer_status AS kind       -- 261_exam_cycles_trust_gate.sql:53
    FROM public.exam_cycles c                     -- 030_exam_registry_cycles_phases.sql:31
    UNION ALL
    SELECT
      c2.exam_id,                                 -- 030_exam_registry_cycles_phases.sql:33
      c2.id,                                      -- 030_exam_registry_cycles_phases.sql:32
      c2.updated_at,                              -- 030_exam_registry_cycles_phases.sql:46
      'cycle_with_notification_date'
    FROM public.exam_cycles c2                    -- 030_exam_registry_cycles_phases.sql:31
    WHERE c2.notification_date IS NOT NULL        -- 030_exam_registry_cycles_phases.sql:38
    UNION ALL
    SELECT
      c3.exam_id,                                 -- 030_exam_registry_cycles_phases.sql:33
      c3.id,                                      -- 030_exam_registry_cycles_phases.sql:32
      c3.updated_at,                              -- 030_exam_registry_cycles_phases.sql:46
      'cycle_with_application_window'
    FROM public.exam_cycles c3                    -- 030_exam_registry_cycles_phases.sql:31
    WHERE c3.application_start IS NOT NULL        -- 030_exam_registry_cycles_phases.sql:39
      AND c3.application_end IS NOT NULL          -- 030_exam_registry_cycles_phases.sql:40
    UNION ALL
    SELECT
      c4.exam_id,                                 -- 030_exam_registry_cycles_phases.sql:33
      c4.id,                                      -- 030_exam_registry_cycles_phases.sql:32
      c4.updated_at,                              -- 030_exam_registry_cycles_phases.sql:46
      'cycle_with_exam_start'
    FROM public.exam_cycles c4                    -- 030_exam_registry_cycles_phases.sql:31
    WHERE c4.exam_start IS NOT NULL               -- 030_exam_registry_cycles_phases.sql:41
    UNION ALL
    SELECT
      p.exam_id,                                  -- 030_exam_registry_cycles_phases.sql:52
      p.id,                                       -- 030_exam_registry_cycles_phases.sql:51
      p.updated_at,                               -- 030_exam_registry_cycles_phases.sql:66
      'phase_with_start_date'
    FROM public.exam_phases p                     -- 030_exam_registry_cycles_phases.sql:50
    WHERE p.phase_start IS NOT NULL               -- 165_exam_phase_structured_dates.sql:11
    UNION ALL
    SELECT
      u.exam_id,                                  -- 056_exam_policy_updates.sql:18
      u.id,                                       -- 056_exam_policy_updates.sql:17
      u.published_at,                             -- 056_exam_policy_updates.sql:48
      'policy_date_change/' || u.publish_status   -- 119_policy_updates_publish_status.sql:17
    FROM public.exam_policy_updates u             -- 056_exam_policy_updates.sql:16
    WHERE u.update_type = 'date_change'           -- 056_exam_policy_updates.sql:22
    UNION ALL
    SELECT
      r.exam_id,                                  -- 049_attempt_identity_split.sql:81
      r.id,                                       -- 002_core_runtime_schema.sql:35
      r.updated_at,                               -- 002_core_runtime_schema.sql:35
      'recruitment_apply_window(bridged)'
    FROM public.recruitments r                    -- 002_core_runtime_schema.sql:35
    WHERE r.apply_end_date IS NOT NULL            -- 002_core_runtime_schema.sql:35
    UNION ALL
    SELECT
      r2.exam_id,                                 -- 049_attempt_identity_split.sql:81
      re.id,                                      -- 020_trust_pipeline_hardening_schema.sql:29
      re.created_at,                              -- 020_trust_pipeline_hardening_schema.sql:36
      'recruitment_event/' || re.event_type       -- 020_trust_pipeline_hardening_schema.sql:31
    FROM public.recruitment_events re             -- 020_trust_pipeline_hardening_schema.sql:28
    JOIN public.recruitments r2                   -- 002_core_runtime_schema.sql:35
      ON r2.id                                    -- 002_core_runtime_schema.sql:35
       = re.recruitment_id                        -- 045_recruitment_events_lifecycle.sql:22
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g
ORDER BY 1;

-- Q6: D6 Vacancies — expect competition-metric rows carrying vacancy_total/vacancy_by_category; cycle-stream vacancy counts; post-wise vacancy_reservations bridged via recruitments.exam_id
SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D6'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      m.exam_id AS exam_id,                       -- 055_exam_competition_metrics.sql:10
      m.id AS row_id,                             -- 055_exam_competition_metrics.sql:9
      m.updated_at AS ts,                         -- 055_exam_competition_metrics.sql:39
      'metric_vacancy/' || m.reviewer_status AS kind  -- 055_exam_competition_metrics.sql:31
    FROM public.exam_competition_metrics m        -- 055_exam_competition_metrics.sql:8
    WHERE m.vacancy_total IS NOT NULL             -- 055_exam_competition_metrics.sql:14
       OR m.vacancy_by_category <> '{}'::jsonb    -- 055_exam_competition_metrics.sql:15
    UNION ALL
    SELECT
      ec.exam_id,                                 -- 030_exam_registry_cycles_phases.sql:33
      ecs.id,                                     -- 242_exam_streams_schema.sql:66
      ecs.updated_at,                             -- 242_exam_streams_schema.sql:76
      'cycle_stream_vacancy'
    FROM public.exam_cycle_streams ecs            -- 242_exam_streams_schema.sql:65
    JOIN public.exam_cycles ec                    -- 030_exam_registry_cycles_phases.sql:31
      ON ec.id                                    -- 030_exam_registry_cycles_phases.sql:32
       = ecs.exam_cycle_id                        -- 242_exam_streams_schema.sql:67
    WHERE ecs.vacancy_count IS NOT NULL           -- 242_exam_streams_schema.sql:71
    UNION ALL
    SELECT
      r.exam_id,                                  -- 049_attempt_identity_split.sql:81
      vr.id,                                      -- 011_verified_domain_gap_p1.sql:203
      vr.created_at,                              -- 011_verified_domain_gap_p1.sql:210
      'post_vacancy_reservation(bridged)'
    FROM public.vacancy_reservations vr           -- 011_verified_domain_gap_p1.sql:202
    JOIN public.posts po                          -- 002_core_runtime_schema.sql:36
      ON po.id                                    -- 002_core_runtime_schema.sql:36
       = vr.post_id                               -- 011_verified_domain_gap_p1.sql:204
    JOIN public.recruitments r                    -- 002_core_runtime_schema.sql:35
      ON r.id                                     -- 002_core_runtime_schema.sql:35
       = po.recruitment_id                        -- 002_core_runtime_schema.sql:36
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g
ORDER BY 1;

-- Q7: D7 Cutoffs — expect competition-metric rows with any cutoff (structured cutoff_by_category or legacy cutoff_trend), split by metric_kind and review status; demo-seed ids (a000000b-) flagged
SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D7'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      m.exam_id AS exam_id,                       -- 055_exam_competition_metrics.sql:10
      m.id AS row_id,                             -- 055_exam_competition_metrics.sql:9
      m.updated_at AS ts,                         -- 055_exam_competition_metrics.sql:39
      coalesce(m.metric_kind, 'legacy_kind_null') -- 216_j3_competition_structure.sql:115
        || '/' || m.reviewer_status AS kind       -- 055_exam_competition_metrics.sql:31
    FROM public.exam_competition_metrics m        -- 055_exam_competition_metrics.sql:8
    WHERE m.cutoff_by_category <> '{}'::jsonb     -- 216_j3_competition_structure.sql:113
       OR m.cutoff_trend <> '{}'::jsonb           -- 055_exam_competition_metrics.sql:20
    UNION ALL
    SELECT
      m2.exam_id,                                 -- 055_exam_competition_metrics.sql:10
      m2.id,                                      -- 055_exam_competition_metrics.sql:9
      m2.updated_at,                              -- 055_exam_competition_metrics.sql:39
      'demo_seed_row'
    FROM public.exam_competition_metrics m2       -- 055_exam_competition_metrics.sql:8
    WHERE m2.id::text LIKE 'a000000b-%'           -- 055_exam_competition_metrics.sql:9
    UNION ALL
    SELECT
      ed.exam_id,                                 -- 157_exam_documents.sql:7
      ed.id,                                      -- 157_exam_documents.sql:6
      ed.updated_at,                              -- 157_exam_documents.sql:24
      'cutoff_pdf/' || ed.reviewer_status         -- 157_exam_documents.sql:19
    FROM public.exam_documents ed                 -- 157_exam_documents.sql:5
    WHERE ed.doc_type = 'cutoff_pdf'              -- 157_exam_documents.sql:9
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g
ORDER BY 1;

-- Q8: D8 Results — expect no result/merit/reserve/marks schema exists; proxies only: recruitment 'result' events bridged via recruitments.exam_id, and completed phases
SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D8'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      r.exam_id AS exam_id,                       -- 049_attempt_identity_split.sql:81
      re.id AS row_id,                            -- 020_trust_pipeline_hardening_schema.sql:29
      re.created_at AS ts,                        -- 020_trust_pipeline_hardening_schema.sql:36
      'recruitment_result_event(bridged)' AS kind
    FROM public.recruitment_events re             -- 020_trust_pipeline_hardening_schema.sql:28
    JOIN public.recruitments r                    -- 002_core_runtime_schema.sql:35
      ON r.id                                     -- 002_core_runtime_schema.sql:35
       = re.recruitment_id                        -- 045_recruitment_events_lifecycle.sql:22
    WHERE re.event_type = 'result'                -- 020_trust_pipeline_hardening_schema.sql:31
    UNION ALL
    SELECT
      p.exam_id,                                  -- 030_exam_registry_cycles_phases.sql:52
      p.id,                                       -- 030_exam_registry_cycles_phases.sql:51
      p.updated_at,                               -- 030_exam_registry_cycles_phases.sql:66
      'phase_status_completed(proxy)'
    FROM public.exam_phases p                     -- 030_exam_registry_cycles_phases.sql:50
    WHERE p.status = 'completed'                  -- 030_exam_registry_cycles_phases.sql:62
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g
ORDER BY 1;

-- Q9: D9 Competition metrics — expect exam_candidate_counts by count_type and review status (per-category rows flagged); legacy applicant_count/selection_ratio rows on exam_competition_metrics
SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D9'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      cc.exam_id AS exam_id,                      -- 219_j3_applied_vs_appeared.sql:68
      cc.id AS row_id,                            -- 219_j3_applied_vs_appeared.sql:66
      cc.updated_at AS ts,                        -- 219_j3_applied_vs_appeared.sql:101
      'candidate_count/' || cc.count_type         -- 219_j3_applied_vs_appeared.sql:73
        || '/' || cc.reviewer_status AS kind      -- 219_j3_applied_vs_appeared.sql:93
    FROM public.exam_candidate_counts cc          -- 219_j3_applied_vs_appeared.sql:65
    UNION ALL
    SELECT
      cc2.exam_id,                                -- 219_j3_applied_vs_appeared.sql:68
      cc2.id,                                     -- 219_j3_applied_vs_appeared.sql:66
      cc2.updated_at,                             -- 219_j3_applied_vs_appeared.sql:101
      'candidate_count_per_category(unread)'
    FROM public.exam_candidate_counts cc2         -- 219_j3_applied_vs_appeared.sql:65
    WHERE cc2.reservation_category_id IS NOT NULL -- 219_j3_applied_vs_appeared.sql:76
    UNION ALL
    SELECT
      m.exam_id,                                  -- 055_exam_competition_metrics.sql:10
      m.id,                                       -- 055_exam_competition_metrics.sql:9
      m.updated_at,                               -- 055_exam_competition_metrics.sql:39
      'legacy_applicant_or_ratio/' || m.reviewer_status  -- 055_exam_competition_metrics.sql:31
    FROM public.exam_competition_metrics m        -- 055_exam_competition_metrics.sql:8
    WHERE m.applicant_count IS NOT NULL           -- 055_exam_competition_metrics.sql:16
       OR m.selection_ratio IS NOT NULL           -- 055_exam_competition_metrics.sql:17
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g
ORDER BY 1;

-- Q10: D10 PYQ-derived intelligence — expect exam_topic_coverage rows by review status; locked high-yield and predictability-band counts (aspirant reads use locked only)
SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D10'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      tc.exam_id AS exam_id,                      -- 030_exam_registry_cycles_phases.sql:97
      tc.id AS row_id,                            -- 030_exam_registry_cycles_phases.sql:96
      tc.updated_at AS ts,                        -- 030_exam_registry_cycles_phases.sql:121
      'coverage/' || tc.reviewer_status AS kind   -- 030_exam_registry_cycles_phases.sql:113
    FROM public.exam_topic_coverage tc            -- 030_exam_registry_cycles_phases.sql:95
    UNION ALL
    SELECT
      tc2.exam_id,                                -- 030_exam_registry_cycles_phases.sql:97
      tc2.id,                                     -- 030_exam_registry_cycles_phases.sql:96
      tc2.updated_at,                             -- 030_exam_registry_cycles_phases.sql:121
      'coverage_locked_high_yield'
    FROM public.exam_topic_coverage tc2           -- 030_exam_registry_cycles_phases.sql:95
    WHERE tc2.is_high_yield                       -- 030_exam_registry_cycles_phases.sql:107
      AND tc2.reviewer_status = 'locked'          -- 030_exam_registry_cycles_phases.sql:113
    UNION ALL
    SELECT
      tc3.exam_id,                                -- 030_exam_registry_cycles_phases.sql:97
      tc3.id,                                     -- 030_exam_registry_cycles_phases.sql:96
      tc3.updated_at,                             -- 030_exam_registry_cycles_phases.sql:121
      'coverage_with_predictability_band'
    FROM public.exam_topic_coverage tc3           -- 030_exam_registry_cycles_phases.sql:95
    WHERE tc3.predictability_band IS NOT NULL     -- 288_predictability_axis.sql:38
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g
ORDER BY 1;

-- Q11: D11 Post & career — expect recruitment-side only, bridged via recruitments.exam_id: posts with pay_level / job_location, salary_details rows; probation/bond/promotion have no columns
SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D11'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      r.exam_id AS exam_id,                       -- 049_attempt_identity_split.sql:81
      po.id AS row_id,                            -- 002_core_runtime_schema.sql:36
      po.created_at AS ts,                        -- 002_core_runtime_schema.sql:36
      'post' AS kind
    FROM public.posts po                          -- 002_core_runtime_schema.sql:36
    JOIN public.recruitments r                    -- 002_core_runtime_schema.sql:35
      ON r.id                                     -- 002_core_runtime_schema.sql:35
       = po.recruitment_id                        -- 002_core_runtime_schema.sql:36
    UNION ALL
    SELECT
      r2.exam_id,                                 -- 049_attempt_identity_split.sql:81
      po2.id,                                     -- 002_core_runtime_schema.sql:36
      po2.created_at,                             -- 002_core_runtime_schema.sql:36
      'post_with_pay_level'
    FROM public.posts po2                         -- 002_core_runtime_schema.sql:36
    JOIN public.recruitments r2                   -- 002_core_runtime_schema.sql:35
      ON r2.id                                    -- 002_core_runtime_schema.sql:35
       = po2.recruitment_id                       -- 002_core_runtime_schema.sql:36
    WHERE po2.pay_level IS NOT NULL               -- 026_canonical_promotion_contract.sql:15
    UNION ALL
    SELECT
      r3.exam_id,                                 -- 049_attempt_identity_split.sql:81
      po3.id,                                     -- 002_core_runtime_schema.sql:36
      po3.created_at,                             -- 002_core_runtime_schema.sql:36
      'post_with_job_location'
    FROM public.posts po3                         -- 002_core_runtime_schema.sql:36
    JOIN public.recruitments r3                   -- 002_core_runtime_schema.sql:35
      ON r3.id                                    -- 002_core_runtime_schema.sql:35
       = po3.recruitment_id                       -- 002_core_runtime_schema.sql:36
    WHERE po3.job_location IS NOT NULL            -- 058_promote_recruitment_rpc_education_and_rich_post_fields.sql:26
    UNION ALL
    SELECT
      r4.exam_id,                                 -- 049_attempt_identity_split.sql:81
      sal.id,                                     -- 002_core_runtime_schema.sql:42
      NULL::timestamptz,
      'salary_details_row'
    FROM public.salary_details sal                -- 002_core_runtime_schema.sql:42
    JOIN public.posts po4                         -- 002_core_runtime_schema.sql:36
      ON po4.id                                   -- 002_core_runtime_schema.sql:36
       = sal.post_id                              -- 002_core_runtime_schema.sql:42
    JOIN public.recruitments r4                   -- 002_core_runtime_schema.sql:35
      ON r4.id                                    -- 002_core_runtime_schema.sql:35
       = po4.recruitment_id                       -- 002_core_runtime_schema.sql:36
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g
ORDER BY 1;

-- Q12: D12 Provenance & freshness — expect cycles with source_url / verified; exam document evidence by trust_status; recruitments with official URL and linked source_registry row; verification-report staleness (recruitment side bridged)
SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D12'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      c.exam_id AS exam_id,                       -- 030_exam_registry_cycles_phases.sql:33
      c.id AS row_id,                             -- 030_exam_registry_cycles_phases.sql:32
      c.reviewed_at AS ts,                        -- 261_exam_cycles_trust_gate.sql:72
      CASE WHEN c.source_url IS NULL              -- 030_exam_registry_cycles_phases.sql:43
           THEN 'cycle_without_source_url'
           ELSE 'cycle_with_source_url' END AS kind
    FROM public.exam_cycles c                     -- 030_exam_registry_cycles_phases.sql:31
    UNION ALL
    SELECT
      ede.exam_id,                                -- 211_d05_evidence_policy_foundation.sql:111
      ede.id,                                     -- 211_d05_evidence_policy_foundation.sql:109
      ede.reviewed_at,                            -- 211_d05_evidence_policy_foundation.sql:123
      'document_evidence/' || ede.trust_status    -- 211_d05_evidence_policy_foundation.sql:119
    FROM public.exam_document_evidence ede        -- 211_d05_evidence_policy_foundation.sql:108
    UNION ALL
    SELECT
      r.exam_id,                                  -- 049_attempt_identity_split.sql:81
      r.id,                                       -- 002_core_runtime_schema.sql:35
      sr.last_success_at,                         -- 022_source_registry_seed_compatibility.sql:32
      CASE WHEN r.official_notification_url IS NULL  -- 010_live_runtime_schema_hotfix.sql:90
           THEN 'recruitment_without_official_url(bridged)'
           ELSE 'recruitment_with_official_url(bridged)' END
    FROM public.recruitments r                    -- 002_core_runtime_schema.sql:35
    LEFT JOIN public.source_registry sr           -- 002_core_runtime_schema.sql:49
      ON sr.id                                    -- 002_core_runtime_schema.sql:49
       = r.source_id                              -- 011_verified_domain_gap_p1.sql:11
    UNION ALL
    SELECT
      r2.exam_id,                                 -- 049_attempt_identity_split.sql:81
      v.id,                                       -- 075_recruitment_verification_reports.sql:43
      v.last_checked_at,                          -- 083_add_staleness_fields.sql:18
      'verification_report/' || v.staleness_status  -- 083_add_staleness_fields.sql:17
    FROM public.recruitment_verification_reports v  -- 075_recruitment_verification_reports.sql:42
    JOIN public.recruitments r2                   -- 002_core_runtime_schema.sql:35
      ON r2.id                                    -- 002_core_runtime_schema.sql:35
       = v.recruitment_id                         -- 075_recruitment_verification_reports.sql:48
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g
ORDER BY 1;

-- Q13: D13 Aspirant alerts — expect notification_alerts are recruitment-keyed only (bridged via recruitments.exam_id); published exam_policy_updates are the only exam-side change feed (no fan-out to notification_alerts)
SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D13'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      r.exam_id AS exam_id,                       -- 049_attempt_identity_split.sql:81
      n.id AS row_id,                             -- 002_core_runtime_schema.sql:62
      n.sent_at AS ts,                            -- 002_core_runtime_schema.sql:62
      'notification_alert/' || n.alert_type AS kind  -- 002_core_runtime_schema.sql:62
    FROM public.notification_alerts n             -- 002_core_runtime_schema.sql:62
    JOIN public.recruitments r                    -- 002_core_runtime_schema.sql:35
      ON r.id                                     -- 002_core_runtime_schema.sql:35
       = n.recruitment_id                         -- 002_core_runtime_schema.sql:62
    UNION ALL
    SELECT
      u.exam_id,                                  -- 056_exam_policy_updates.sql:18
      u.id,                                       -- 056_exam_policy_updates.sql:17
      u.published_at,                             -- 056_exam_policy_updates.sql:48
      'published_policy_update(no_fanout)'
    FROM public.exam_policy_updates u             -- 056_exam_policy_updates.sql:16
    WHERE u.publish_status = 'published'          -- 119_policy_updates_publish_status.sql:17
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g
ORDER BY 1;

-- Q14: exam × dimension grid — expect one row per (non-fixture exam, D1..D13); UNION ALL of Q1..Q13.
(SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D1'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      c.exam_id AS exam_id,                       -- 030_exam_registry_cycles_phases.sql:33
      c.id AS row_id,                             -- 030_exam_registry_cycles_phases.sql:32
      c.updated_at AS ts,                         -- 030_exam_registry_cycles_phases.sql:46
      'cycle/' || c.reviewer_status AS kind       -- 261_exam_cycles_trust_gate.sql:53
    FROM public.exam_cycles c                     -- 030_exam_registry_cycles_phases.sql:31
    UNION ALL
    SELECT
      p.exam_id,                                  -- 030_exam_registry_cycles_phases.sql:52
      p.id,                                       -- 030_exam_registry_cycles_phases.sql:51
      p.updated_at,                               -- 030_exam_registry_cycles_phases.sql:66
      CASE WHEN p.exam_cycle_id IS NULL           -- 030_exam_registry_cycles_phases.sql:53
           THEN 'phase/template' ELSE 'phase/cycle' END
    FROM public.exam_phases p                     -- 030_exam_registry_cycles_phases.sql:50
    UNION ALL
    SELECT
      p2.exam_id,                                 -- 030_exam_registry_cycles_phases.sql:52
      s.id,                                       -- 030_exam_registry_cycles_phases.sql:78
      s.updated_at,                               -- 030_exam_registry_cycles_phases.sql:91
      'section'
    FROM public.exam_phase_sections s             -- 030_exam_registry_cycles_phases.sql:77
    JOIN public.exam_phases p2                    -- 030_exam_registry_cycles_phases.sql:50
      ON p2.id                                    -- 030_exam_registry_cycles_phases.sql:51
       = s.exam_phase_id                          -- 030_exam_registry_cycles_phases.sql:79
    UNION ALL
    SELECT
      st.exam_id,                                 -- 242_exam_streams_schema.sql:46
      st.id,                                      -- 242_exam_streams_schema.sql:45
      st.updated_at,                              -- 242_exam_streams_schema.sql:53
      'stream'
    FROM public.exam_streams st                   -- 242_exam_streams_schema.sql:44
    UNION ALL
    SELECT
      x1.id,                                      -- 030_exam_registry_cycles_phases.sql:17
      NULL::uuid,
      NULL::timestamptz,
      'no_conducting_org'
    FROM public.exams x1                          -- 030_exam_registry_cycles_phases.sql:16
    WHERE x1.conducting_organization_id IS NULL   -- 167_exam_registry_conducting_org_calendar_status.sql:18
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g)
UNION ALL
(SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D2'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      p.exam_id AS exam_id,                       -- 030_exam_registry_cycles_phases.sql:52
      p.id AS row_id,                             -- 030_exam_registry_cycles_phases.sql:51
      p.updated_at AS ts,                         -- 030_exam_registry_cycles_phases.sql:66
      'phase_pattern' AS kind
    FROM public.exam_phases p                     -- 030_exam_registry_cycles_phases.sql:50
    WHERE p.duration_mins IS NOT NULL             -- 030_exam_registry_cycles_phases.sql:58
       OR p.total_questions IS NOT NULL           -- 030_exam_registry_cycles_phases.sql:59
       OR p.total_marks IS NOT NULL               -- 030_exam_registry_cycles_phases.sql:60
       OR p.negative_marking IS NOT NULL          -- 030_exam_registry_cycles_phases.sql:61
    UNION ALL
    SELECT
      p2.exam_id,                                 -- 030_exam_registry_cycles_phases.sql:52
      s.id,                                       -- 030_exam_registry_cycles_phases.sql:78
      s.updated_at,                               -- 030_exam_registry_cycles_phases.sql:91
      CASE WHEN s.duration_mins IS NOT NULL       -- 030_exam_registry_cycles_phases.sql:84
           THEN 'section_pattern/sectional_timing'
           ELSE 'section_pattern/no_sectional_timing' END
    FROM public.exam_phase_sections s             -- 030_exam_registry_cycles_phases.sql:77
    JOIN public.exam_phases p2                    -- 030_exam_registry_cycles_phases.sql:50
      ON p2.id                                    -- 030_exam_registry_cycles_phases.sql:51
       = s.exam_phase_id                          -- 030_exam_registry_cycles_phases.sql:79
    WHERE s.question_count IS NOT NULL            -- 030_exam_registry_cycles_phases.sql:82
       OR s.marks IS NOT NULL                     -- 030_exam_registry_cycles_phases.sql:83
       OR s.duration_mins IS NOT NULL             -- 030_exam_registry_cycles_phases.sql:84
       OR s.negative_marking IS NOT NULL          -- 030_exam_registry_cycles_phases.sql:85
    UNION ALL
    SELECT
      d.exam_id,                                  -- 205_english_writing_practice_schema.sql:133
      d.id,                                       -- 205_english_writing_practice_schema.sql:132
      d.updated_at,                               -- 205_english_writing_practice_schema.sql:164
      'descriptive/' || d.reviewer_status         -- 205_english_writing_practice_schema.sql:157
    FROM public.exam_descriptive_requirements d   -- 205_english_writing_practice_schema.sql:131
    UNION ALL
    SELECT
      r.exam_id,                                  -- 049_attempt_identity_split.sql:81
      ep.id,                                      -- 011_verified_domain_gap_p1.sql:301
      ep.created_at,                              -- 011_verified_domain_gap_p1.sql:311
      'recruitment_exam_patterns(bridged)'
    FROM public.exam_patterns ep                  -- 011_verified_domain_gap_p1.sql:300
    JOIN public.posts po                          -- 002_core_runtime_schema.sql:36
      ON po.id                                    -- 002_core_runtime_schema.sql:36
       = ep.post_id                               -- 011_verified_domain_gap_p1.sql:302
    JOIN public.recruitments r                    -- 002_core_runtime_schema.sql:35
      ON r.id                                     -- 002_core_runtime_schema.sql:35
       = po.recruitment_id                        -- 002_core_runtime_schema.sql:36
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g)
UNION ALL
(SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D3'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      sd.exam_id AS exam_id,                      -- 031_syllabus_evidence_mapping.sql:7
      sd.id AS row_id,                            -- 031_syllabus_evidence_mapping.sql:6
      sd.updated_at AS ts,                        -- 031_syllabus_evidence_mapping.sql:22
      'syllabus_document/' || sd.trust_status AS kind  -- 031_syllabus_evidence_mapping.sql:16
    FROM public.syllabus_documents sd             -- 031_syllabus_evidence_mapping.sql:5
    UNION ALL
    SELECT
      stm.exam_id,                                -- 031_syllabus_evidence_mapping.sql:28
      stm.id,                                     -- 031_syllabus_evidence_mapping.sql:26
      stm.created_at,                             -- 031_syllabus_evidence_mapping.sql:47
      'topic_mention/' || stm.reviewer_status     -- 031_syllabus_evidence_mapping.sql:40
    FROM public.syllabus_topic_mentions stm       -- 031_syllabus_evidence_mapping.sql:25
    UNION ALL
    SELECT
      tc.exam_id,                                 -- 030_exam_registry_cycles_phases.sql:97
      tc.id,                                      -- 030_exam_registry_cycles_phases.sql:96
      tc.updated_at,                              -- 030_exam_registry_cycles_phases.sql:121
      'topic_coverage/' || tc.reviewer_status     -- 030_exam_registry_cycles_phases.sql:113
    FROM public.exam_topic_coverage tc            -- 030_exam_registry_cycles_phases.sql:95
    UNION ALL
    SELECT
      ed.exam_id,                                 -- 157_exam_documents.sql:7
      ed.id,                                      -- 157_exam_documents.sql:6
      ed.updated_at,                              -- 157_exam_documents.sql:24
      'syllabus_pdf/' || ed.reviewer_status       -- 157_exam_documents.sql:19
    FROM public.exam_documents ed                 -- 157_exam_documents.sql:5
    WHERE ed.doc_type = 'syllabus'                -- 157_exam_documents.sql:9
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g)
UNION ALL
(SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D4'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      eer.exam_id AS exam_id,                     -- 110_exam_eligibility_rules.sql:42
      eer.id AS row_id,                           -- 110_exam_eligibility_rules.sql:41
      eer.updated_at AS ts,                       -- 110_exam_eligibility_rules.sql:60
      'baseline_rule/' || eer.reviewer_status AS kind  -- 110_exam_eligibility_rules.sql:55
    FROM public.exam_eligibility_rules eer        -- 110_exam_eligibility_rules.sql:40
    UNION ALL
    SELECT
      eer2.exam_id,                               -- 110_exam_eligibility_rules.sql:42
      eer2.id,                                    -- 110_exam_eligibility_rules.sql:41
      eer2.updated_at,                            -- 110_exam_eligibility_rules.sql:60
      'baseline_rule_without_source_document'
    FROM public.exam_eligibility_rules eer2       -- 110_exam_eligibility_rules.sql:40
    WHERE eer2.source_document_id IS NULL         -- 257_eligibility_document_trust_gate.sql:35
    UNION ALL
    SELECT
      ec.exam_id,                                 -- 030_exam_registry_cycles_phases.sql:33
      ecse.id,                                    -- 248_exam_stream_eligibility.sql:189
      ecse.updated_at,                            -- 248_exam_stream_eligibility.sql:214
      'cycle_stream_rule/' || ecse.reviewer_status  -- 248_exam_stream_eligibility.sql:209
    FROM public.exam_cycle_stream_eligibility ecse  -- 248_exam_stream_eligibility.sql:188
    JOIN public.exam_cycles ec                    -- 030_exam_registry_cycles_phases.sql:31
      ON ec.id                                    -- 030_exam_registry_cycles_phases.sql:32
       = ecse.exam_cycle_id                       -- 248_exam_stream_eligibility.sql:190
    UNION ALL
    SELECT
      r.exam_id,                                  -- 049_attempt_identity_split.sql:81
      ac.id,                                      -- 002_core_runtime_schema.sql:38
      NULL::timestamptz,
      'recruitment_age_criteria(bridged)'
    FROM public.age_criteria ac                   -- 002_core_runtime_schema.sql:38
    JOIN public.posts po                          -- 002_core_runtime_schema.sql:36
      ON po.id                                    -- 002_core_runtime_schema.sql:36
       = ac.post_id                               -- 002_core_runtime_schema.sql:38
    JOIN public.recruitments r                    -- 002_core_runtime_schema.sql:35
      ON r.id                                     -- 002_core_runtime_schema.sql:35
       = po.recruitment_id                        -- 002_core_runtime_schema.sql:36
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g)
UNION ALL
(SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D5'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      c.exam_id AS exam_id,                       -- 030_exam_registry_cycles_phases.sql:33
      c.id AS row_id,                             -- 030_exam_registry_cycles_phases.sql:32
      c.updated_at AS ts,                         -- 030_exam_registry_cycles_phases.sql:46
      'cycle/' || c.reviewer_status AS kind       -- 261_exam_cycles_trust_gate.sql:53
    FROM public.exam_cycles c                     -- 030_exam_registry_cycles_phases.sql:31
    UNION ALL
    SELECT
      c2.exam_id,                                 -- 030_exam_registry_cycles_phases.sql:33
      c2.id,                                      -- 030_exam_registry_cycles_phases.sql:32
      c2.updated_at,                              -- 030_exam_registry_cycles_phases.sql:46
      'cycle_with_notification_date'
    FROM public.exam_cycles c2                    -- 030_exam_registry_cycles_phases.sql:31
    WHERE c2.notification_date IS NOT NULL        -- 030_exam_registry_cycles_phases.sql:38
    UNION ALL
    SELECT
      c3.exam_id,                                 -- 030_exam_registry_cycles_phases.sql:33
      c3.id,                                      -- 030_exam_registry_cycles_phases.sql:32
      c3.updated_at,                              -- 030_exam_registry_cycles_phases.sql:46
      'cycle_with_application_window'
    FROM public.exam_cycles c3                    -- 030_exam_registry_cycles_phases.sql:31
    WHERE c3.application_start IS NOT NULL        -- 030_exam_registry_cycles_phases.sql:39
      AND c3.application_end IS NOT NULL          -- 030_exam_registry_cycles_phases.sql:40
    UNION ALL
    SELECT
      c4.exam_id,                                 -- 030_exam_registry_cycles_phases.sql:33
      c4.id,                                      -- 030_exam_registry_cycles_phases.sql:32
      c4.updated_at,                              -- 030_exam_registry_cycles_phases.sql:46
      'cycle_with_exam_start'
    FROM public.exam_cycles c4                    -- 030_exam_registry_cycles_phases.sql:31
    WHERE c4.exam_start IS NOT NULL               -- 030_exam_registry_cycles_phases.sql:41
    UNION ALL
    SELECT
      p.exam_id,                                  -- 030_exam_registry_cycles_phases.sql:52
      p.id,                                       -- 030_exam_registry_cycles_phases.sql:51
      p.updated_at,                               -- 030_exam_registry_cycles_phases.sql:66
      'phase_with_start_date'
    FROM public.exam_phases p                     -- 030_exam_registry_cycles_phases.sql:50
    WHERE p.phase_start IS NOT NULL               -- 165_exam_phase_structured_dates.sql:11
    UNION ALL
    SELECT
      u.exam_id,                                  -- 056_exam_policy_updates.sql:18
      u.id,                                       -- 056_exam_policy_updates.sql:17
      u.published_at,                             -- 056_exam_policy_updates.sql:48
      'policy_date_change/' || u.publish_status   -- 119_policy_updates_publish_status.sql:17
    FROM public.exam_policy_updates u             -- 056_exam_policy_updates.sql:16
    WHERE u.update_type = 'date_change'           -- 056_exam_policy_updates.sql:22
    UNION ALL
    SELECT
      r.exam_id,                                  -- 049_attempt_identity_split.sql:81
      r.id,                                       -- 002_core_runtime_schema.sql:35
      r.updated_at,                               -- 002_core_runtime_schema.sql:35
      'recruitment_apply_window(bridged)'
    FROM public.recruitments r                    -- 002_core_runtime_schema.sql:35
    WHERE r.apply_end_date IS NOT NULL            -- 002_core_runtime_schema.sql:35
    UNION ALL
    SELECT
      r2.exam_id,                                 -- 049_attempt_identity_split.sql:81
      re.id,                                      -- 020_trust_pipeline_hardening_schema.sql:29
      re.created_at,                              -- 020_trust_pipeline_hardening_schema.sql:36
      'recruitment_event/' || re.event_type       -- 020_trust_pipeline_hardening_schema.sql:31
    FROM public.recruitment_events re             -- 020_trust_pipeline_hardening_schema.sql:28
    JOIN public.recruitments r2                   -- 002_core_runtime_schema.sql:35
      ON r2.id                                    -- 002_core_runtime_schema.sql:35
       = re.recruitment_id                        -- 045_recruitment_events_lifecycle.sql:22
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g)
UNION ALL
(SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D6'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      m.exam_id AS exam_id,                       -- 055_exam_competition_metrics.sql:10
      m.id AS row_id,                             -- 055_exam_competition_metrics.sql:9
      m.updated_at AS ts,                         -- 055_exam_competition_metrics.sql:39
      'metric_vacancy/' || m.reviewer_status AS kind  -- 055_exam_competition_metrics.sql:31
    FROM public.exam_competition_metrics m        -- 055_exam_competition_metrics.sql:8
    WHERE m.vacancy_total IS NOT NULL             -- 055_exam_competition_metrics.sql:14
       OR m.vacancy_by_category <> '{}'::jsonb    -- 055_exam_competition_metrics.sql:15
    UNION ALL
    SELECT
      ec.exam_id,                                 -- 030_exam_registry_cycles_phases.sql:33
      ecs.id,                                     -- 242_exam_streams_schema.sql:66
      ecs.updated_at,                             -- 242_exam_streams_schema.sql:76
      'cycle_stream_vacancy'
    FROM public.exam_cycle_streams ecs            -- 242_exam_streams_schema.sql:65
    JOIN public.exam_cycles ec                    -- 030_exam_registry_cycles_phases.sql:31
      ON ec.id                                    -- 030_exam_registry_cycles_phases.sql:32
       = ecs.exam_cycle_id                        -- 242_exam_streams_schema.sql:67
    WHERE ecs.vacancy_count IS NOT NULL           -- 242_exam_streams_schema.sql:71
    UNION ALL
    SELECT
      r.exam_id,                                  -- 049_attempt_identity_split.sql:81
      vr.id,                                      -- 011_verified_domain_gap_p1.sql:203
      vr.created_at,                              -- 011_verified_domain_gap_p1.sql:210
      'post_vacancy_reservation(bridged)'
    FROM public.vacancy_reservations vr           -- 011_verified_domain_gap_p1.sql:202
    JOIN public.posts po                          -- 002_core_runtime_schema.sql:36
      ON po.id                                    -- 002_core_runtime_schema.sql:36
       = vr.post_id                               -- 011_verified_domain_gap_p1.sql:204
    JOIN public.recruitments r                    -- 002_core_runtime_schema.sql:35
      ON r.id                                     -- 002_core_runtime_schema.sql:35
       = po.recruitment_id                        -- 002_core_runtime_schema.sql:36
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g)
UNION ALL
(SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D7'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      m.exam_id AS exam_id,                       -- 055_exam_competition_metrics.sql:10
      m.id AS row_id,                             -- 055_exam_competition_metrics.sql:9
      m.updated_at AS ts,                         -- 055_exam_competition_metrics.sql:39
      coalesce(m.metric_kind, 'legacy_kind_null') -- 216_j3_competition_structure.sql:115
        || '/' || m.reviewer_status AS kind       -- 055_exam_competition_metrics.sql:31
    FROM public.exam_competition_metrics m        -- 055_exam_competition_metrics.sql:8
    WHERE m.cutoff_by_category <> '{}'::jsonb     -- 216_j3_competition_structure.sql:113
       OR m.cutoff_trend <> '{}'::jsonb           -- 055_exam_competition_metrics.sql:20
    UNION ALL
    SELECT
      m2.exam_id,                                 -- 055_exam_competition_metrics.sql:10
      m2.id,                                      -- 055_exam_competition_metrics.sql:9
      m2.updated_at,                              -- 055_exam_competition_metrics.sql:39
      'demo_seed_row'
    FROM public.exam_competition_metrics m2       -- 055_exam_competition_metrics.sql:8
    WHERE m2.id::text LIKE 'a000000b-%'           -- 055_exam_competition_metrics.sql:9
    UNION ALL
    SELECT
      ed.exam_id,                                 -- 157_exam_documents.sql:7
      ed.id,                                      -- 157_exam_documents.sql:6
      ed.updated_at,                              -- 157_exam_documents.sql:24
      'cutoff_pdf/' || ed.reviewer_status         -- 157_exam_documents.sql:19
    FROM public.exam_documents ed                 -- 157_exam_documents.sql:5
    WHERE ed.doc_type = 'cutoff_pdf'              -- 157_exam_documents.sql:9
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g)
UNION ALL
(SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D8'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      r.exam_id AS exam_id,                       -- 049_attempt_identity_split.sql:81
      re.id AS row_id,                            -- 020_trust_pipeline_hardening_schema.sql:29
      re.created_at AS ts,                        -- 020_trust_pipeline_hardening_schema.sql:36
      'recruitment_result_event(bridged)' AS kind
    FROM public.recruitment_events re             -- 020_trust_pipeline_hardening_schema.sql:28
    JOIN public.recruitments r                    -- 002_core_runtime_schema.sql:35
      ON r.id                                     -- 002_core_runtime_schema.sql:35
       = re.recruitment_id                        -- 045_recruitment_events_lifecycle.sql:22
    WHERE re.event_type = 'result'                -- 020_trust_pipeline_hardening_schema.sql:31
    UNION ALL
    SELECT
      p.exam_id,                                  -- 030_exam_registry_cycles_phases.sql:52
      p.id,                                       -- 030_exam_registry_cycles_phases.sql:51
      p.updated_at,                               -- 030_exam_registry_cycles_phases.sql:66
      'phase_status_completed(proxy)'
    FROM public.exam_phases p                     -- 030_exam_registry_cycles_phases.sql:50
    WHERE p.status = 'completed'                  -- 030_exam_registry_cycles_phases.sql:62
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g)
UNION ALL
(SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D9'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      cc.exam_id AS exam_id,                      -- 219_j3_applied_vs_appeared.sql:68
      cc.id AS row_id,                            -- 219_j3_applied_vs_appeared.sql:66
      cc.updated_at AS ts,                        -- 219_j3_applied_vs_appeared.sql:101
      'candidate_count/' || cc.count_type         -- 219_j3_applied_vs_appeared.sql:73
        || '/' || cc.reviewer_status AS kind      -- 219_j3_applied_vs_appeared.sql:93
    FROM public.exam_candidate_counts cc          -- 219_j3_applied_vs_appeared.sql:65
    UNION ALL
    SELECT
      cc2.exam_id,                                -- 219_j3_applied_vs_appeared.sql:68
      cc2.id,                                     -- 219_j3_applied_vs_appeared.sql:66
      cc2.updated_at,                             -- 219_j3_applied_vs_appeared.sql:101
      'candidate_count_per_category(unread)'
    FROM public.exam_candidate_counts cc2         -- 219_j3_applied_vs_appeared.sql:65
    WHERE cc2.reservation_category_id IS NOT NULL -- 219_j3_applied_vs_appeared.sql:76
    UNION ALL
    SELECT
      m.exam_id,                                  -- 055_exam_competition_metrics.sql:10
      m.id,                                       -- 055_exam_competition_metrics.sql:9
      m.updated_at,                               -- 055_exam_competition_metrics.sql:39
      'legacy_applicant_or_ratio/' || m.reviewer_status  -- 055_exam_competition_metrics.sql:31
    FROM public.exam_competition_metrics m        -- 055_exam_competition_metrics.sql:8
    WHERE m.applicant_count IS NOT NULL           -- 055_exam_competition_metrics.sql:16
       OR m.selection_ratio IS NOT NULL           -- 055_exam_competition_metrics.sql:17
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g)
UNION ALL
(SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D10'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      tc.exam_id AS exam_id,                      -- 030_exam_registry_cycles_phases.sql:97
      tc.id AS row_id,                            -- 030_exam_registry_cycles_phases.sql:96
      tc.updated_at AS ts,                        -- 030_exam_registry_cycles_phases.sql:121
      'coverage/' || tc.reviewer_status AS kind   -- 030_exam_registry_cycles_phases.sql:113
    FROM public.exam_topic_coverage tc            -- 030_exam_registry_cycles_phases.sql:95
    UNION ALL
    SELECT
      tc2.exam_id,                                -- 030_exam_registry_cycles_phases.sql:97
      tc2.id,                                     -- 030_exam_registry_cycles_phases.sql:96
      tc2.updated_at,                             -- 030_exam_registry_cycles_phases.sql:121
      'coverage_locked_high_yield'
    FROM public.exam_topic_coverage tc2           -- 030_exam_registry_cycles_phases.sql:95
    WHERE tc2.is_high_yield                       -- 030_exam_registry_cycles_phases.sql:107
      AND tc2.reviewer_status = 'locked'          -- 030_exam_registry_cycles_phases.sql:113
    UNION ALL
    SELECT
      tc3.exam_id,                                -- 030_exam_registry_cycles_phases.sql:97
      tc3.id,                                     -- 030_exam_registry_cycles_phases.sql:96
      tc3.updated_at,                             -- 030_exam_registry_cycles_phases.sql:121
      'coverage_with_predictability_band'
    FROM public.exam_topic_coverage tc3           -- 030_exam_registry_cycles_phases.sql:95
    WHERE tc3.predictability_band IS NOT NULL     -- 288_predictability_axis.sql:38
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g)
UNION ALL
(SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D11'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      r.exam_id AS exam_id,                       -- 049_attempt_identity_split.sql:81
      po.id AS row_id,                            -- 002_core_runtime_schema.sql:36
      po.created_at AS ts,                        -- 002_core_runtime_schema.sql:36
      'post' AS kind
    FROM public.posts po                          -- 002_core_runtime_schema.sql:36
    JOIN public.recruitments r                    -- 002_core_runtime_schema.sql:35
      ON r.id                                     -- 002_core_runtime_schema.sql:35
       = po.recruitment_id                        -- 002_core_runtime_schema.sql:36
    UNION ALL
    SELECT
      r2.exam_id,                                 -- 049_attempt_identity_split.sql:81
      po2.id,                                     -- 002_core_runtime_schema.sql:36
      po2.created_at,                             -- 002_core_runtime_schema.sql:36
      'post_with_pay_level'
    FROM public.posts po2                         -- 002_core_runtime_schema.sql:36
    JOIN public.recruitments r2                   -- 002_core_runtime_schema.sql:35
      ON r2.id                                    -- 002_core_runtime_schema.sql:35
       = po2.recruitment_id                       -- 002_core_runtime_schema.sql:36
    WHERE po2.pay_level IS NOT NULL               -- 026_canonical_promotion_contract.sql:15
    UNION ALL
    SELECT
      r3.exam_id,                                 -- 049_attempt_identity_split.sql:81
      po3.id,                                     -- 002_core_runtime_schema.sql:36
      po3.created_at,                             -- 002_core_runtime_schema.sql:36
      'post_with_job_location'
    FROM public.posts po3                         -- 002_core_runtime_schema.sql:36
    JOIN public.recruitments r3                   -- 002_core_runtime_schema.sql:35
      ON r3.id                                    -- 002_core_runtime_schema.sql:35
       = po3.recruitment_id                       -- 002_core_runtime_schema.sql:36
    WHERE po3.job_location IS NOT NULL            -- 058_promote_recruitment_rpc_education_and_rich_post_fields.sql:26
    UNION ALL
    SELECT
      r4.exam_id,                                 -- 049_attempt_identity_split.sql:81
      sal.id,                                     -- 002_core_runtime_schema.sql:42
      NULL::timestamptz,
      'salary_details_row'
    FROM public.salary_details sal                -- 002_core_runtime_schema.sql:42
    JOIN public.posts po4                         -- 002_core_runtime_schema.sql:36
      ON po4.id                                   -- 002_core_runtime_schema.sql:36
       = sal.post_id                              -- 002_core_runtime_schema.sql:42
    JOIN public.recruitments r4                   -- 002_core_runtime_schema.sql:35
      ON r4.id                                    -- 002_core_runtime_schema.sql:35
       = po4.recruitment_id                       -- 002_core_runtime_schema.sql:36
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g)
UNION ALL
(SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D12'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      c.exam_id AS exam_id,                       -- 030_exam_registry_cycles_phases.sql:33
      c.id AS row_id,                             -- 030_exam_registry_cycles_phases.sql:32
      c.reviewed_at AS ts,                        -- 261_exam_cycles_trust_gate.sql:72
      CASE WHEN c.source_url IS NULL              -- 030_exam_registry_cycles_phases.sql:43
           THEN 'cycle_without_source_url'
           ELSE 'cycle_with_source_url' END AS kind
    FROM public.exam_cycles c                     -- 030_exam_registry_cycles_phases.sql:31
    UNION ALL
    SELECT
      ede.exam_id,                                -- 211_d05_evidence_policy_foundation.sql:111
      ede.id,                                     -- 211_d05_evidence_policy_foundation.sql:109
      ede.reviewed_at,                            -- 211_d05_evidence_policy_foundation.sql:123
      'document_evidence/' || ede.trust_status    -- 211_d05_evidence_policy_foundation.sql:119
    FROM public.exam_document_evidence ede        -- 211_d05_evidence_policy_foundation.sql:108
    UNION ALL
    SELECT
      r.exam_id,                                  -- 049_attempt_identity_split.sql:81
      r.id,                                       -- 002_core_runtime_schema.sql:35
      sr.last_success_at,                         -- 022_source_registry_seed_compatibility.sql:32
      CASE WHEN r.official_notification_url IS NULL  -- 010_live_runtime_schema_hotfix.sql:90
           THEN 'recruitment_without_official_url(bridged)'
           ELSE 'recruitment_with_official_url(bridged)' END
    FROM public.recruitments r                    -- 002_core_runtime_schema.sql:35
    LEFT JOIN public.source_registry sr           -- 002_core_runtime_schema.sql:49
      ON sr.id                                    -- 002_core_runtime_schema.sql:49
       = r.source_id                              -- 011_verified_domain_gap_p1.sql:11
    UNION ALL
    SELECT
      r2.exam_id,                                 -- 049_attempt_identity_split.sql:81
      v.id,                                       -- 075_recruitment_verification_reports.sql:43
      v.last_checked_at,                          -- 083_add_staleness_fields.sql:18
      'verification_report/' || v.staleness_status  -- 083_add_staleness_fields.sql:17
    FROM public.recruitment_verification_reports v  -- 075_recruitment_verification_reports.sql:42
    JOIN public.recruitments r2                   -- 002_core_runtime_schema.sql:35
      ON r2.id                                    -- 002_core_runtime_schema.sql:35
       = v.recruitment_id                         -- 075_recruitment_verification_reports.sql:48
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g)
UNION ALL
(SELECT
  g.exam_slug,                                    -- derived: subquery g (x.slug, 030_exam_registry_cycles_phases.sql:19)
  'D13'::text AS dimension,
  sum(g.n)::bigint AS row_count,                  -- derived: subquery g
  max(g.ts)::timestamptz AS latest_ts,            -- derived: subquery g
  string_agg(g.kind || '=' || g.n, '; ' ORDER BY g.kind) AS notes  -- derived: subquery g
FROM (
  SELECT
    x.slug AS exam_slug,                          -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none') AS kind,             -- derived: branch union f
    count(f.row_id) AS n,                         -- derived: branch union f
    max(f.ts) AS ts                               -- derived: branch union f
  FROM public.exams x                             -- 030_exam_registry_cycles_phases.sql:16
  LEFT JOIN (
    SELECT
      r.exam_id AS exam_id,                       -- 049_attempt_identity_split.sql:81
      n.id AS row_id,                             -- 002_core_runtime_schema.sql:62
      n.sent_at AS ts,                            -- 002_core_runtime_schema.sql:62
      'notification_alert/' || n.alert_type AS kind  -- 002_core_runtime_schema.sql:62
    FROM public.notification_alerts n             -- 002_core_runtime_schema.sql:62
    JOIN public.recruitments r                    -- 002_core_runtime_schema.sql:35
      ON r.id                                     -- 002_core_runtime_schema.sql:35
       = n.recruitment_id                         -- 002_core_runtime_schema.sql:62
    UNION ALL
    SELECT
      u.exam_id,                                  -- 056_exam_policy_updates.sql:18
      u.id,                                       -- 056_exam_policy_updates.sql:17
      u.published_at,                             -- 056_exam_policy_updates.sql:48
      'published_policy_update(no_fanout)'
    FROM public.exam_policy_updates u             -- 056_exam_policy_updates.sql:16
    WHERE u.publish_status = 'published'          -- 119_policy_updates_publish_status.sql:17
  ) f
    ON f.exam_id                                  -- derived: branch union f
     = x.id                                       -- 030_exam_registry_cycles_phases.sql:17
  WHERE x.id::text NOT LIKE '22222222-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.id::text NOT LIKE '33333333-%'          -- 030_exam_registry_cycles_phases.sql:17
    AND x.slug NOT LIKE 'e2e-%'                   -- 030_exam_registry_cycles_phases.sql:19 (extra fixture guard, see report §7)
  GROUP BY
    x.slug,                                       -- 030_exam_registry_cycles_phases.sql:19
    coalesce(f.kind, 'none')                      -- derived: branch union f
) g
GROUP BY g.exam_slug                              -- derived: subquery g)
ORDER BY 1, 2;

ROLLBACK;
