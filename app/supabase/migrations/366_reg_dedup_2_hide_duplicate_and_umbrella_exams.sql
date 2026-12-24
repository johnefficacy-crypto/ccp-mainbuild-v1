-- 366_reg_dedup_2_hide_duplicate_and_umbrella_exams.sql
-- REG-DEDUP-2 — hide two more duplicate exam identities and four umbrella rows.
--
-- Same mechanism as 363 (REG-DEDUP-1). The ONLY write to a real table is:
--   UPDATE public.exams SET is_active = false
-- plus one public.admin_audit_logs row per exam hidden. No row is removed, no
-- slug or name is edited, no data is moved, no DDL. management_mode is never
-- touched (retire ≠ archive). A canonical row is never written.
--
-- Duplicates (hide → keep):
--   bihar-integrated-combined-competitive-examination
--       → bihar-bpsc-combined-competitive-examination-cce
--   rajasthan-rajasthan-state-and-subordinate-services
--       → rajasthan-rpsc-rajasthan-administrative-service-ras
-- Umbrella rows (hide, no canonical row: each name covers many states' or
-- courts' separate exams, so it can never hold one syllabus or one rule set):
--   national-state-police-constable-si-exams
--   national-state-teacher-eligibility-tests-tets
--   national-state-teacher-recruitment-exams
--   national-high-court-district-court-exams
-- NOT in this migration: the combined RRB JE / ALP / Technician row. It holds
-- the only 2024 and 2025 cycles of three exams (docs/audits/REG-DEDUP-2.md).
--
-- Every row is re-checked against THIS database before anything is written. A
-- row is SKIPPED (WARNING, no change) when its slug is absent or it is already
-- hidden, and:
--   duplicate — exactly 363's guards: the keep row is absent or not active; the
--     two rows name two different conducting organizations; the hide row holds
--     more user data than the keep row, or equal user data and more content;
--   umbrella  — a learner uses it (any user data, a tracked-exam entry or a
--     legacy study-plan slug), or it holds published content. There is no keep
--     row to send either to, so the operator decides.
--
-- What is counted, per exam:
--   user data = 363's rule: rows of every table with a single-column FK onto
--               public.exams that also has a user_id column, plus
--               user_exam_goals.exam_id and profiles.target_exam;
--   tracked   = aspirant_preferences.target_exams (exam slugs) and
--               study_plans.target_exam (legacy slug, exam_id NULL);
--   content   = rows of every other table with such an FK;
--   published = the content rows a learner surface may read: reviewer_status
--               verified / reviewed / locked / published, trust_status verified
--               or publish_status published.
-- The FK list is read from the catalog, so a table added later is counted too.
--
-- Idempotent: a second apply finds each row hidden, changes nothing and writes
-- no audit rows.
-- Audit: public.admin_audit_logs, one row per exam hidden, notes =
-- 'REG-DEDUP-2', actor_id NULL (no human actor in a migration).
-- Operator: run workbench/sql/REG-DEDUP-2_census.sql BEFORE applying (its last
-- block shows the decision reached here for each row) and
-- workbench/sql/REG-DEDUP-2_verify.sql AFTER.

BEGIN;

-- ── P. Rows ──────────────────────────────────────────────────────────────────
CREATE TEMP TABLE _reg_dedup_2_rows (
  hide_slug    text PRIMARY KEY,
  keep_slug    text,                     -- NULL = umbrella row
  hide_id      uuid,
  keep_id      uuid,
  hide_user    bigint,
  hide_tracked bigint,
  hide_content bigint,
  hide_published bigint,
  keep_user    bigint,
  keep_content bigint,
  decision     text,
  CHECK (hide_slug IS DISTINCT FROM keep_slug)
) ON COMMIT DROP;

INSERT INTO _reg_dedup_2_rows (hide_slug, keep_slug) VALUES
  ('bihar-integrated-combined-competitive-examination',
   'bihar-bpsc-combined-competitive-examination-cce'),
  ('rajasthan-rajasthan-state-and-subordinate-services',
   'rajasthan-rpsc-rajasthan-administrative-service-ras'),
  ('national-state-police-constable-si-exams', NULL),
  ('national-state-teacher-eligibility-tests-tets', NULL),
  ('national-state-teacher-recruitment-exams', NULL),
  ('national-high-court-district-court-exams', NULL);

-- A keep row must never also be a hide row.
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM _reg_dedup_2_rows a
             JOIN _reg_dedup_2_rows b ON a.keep_slug = b.hide_slug) THEN
    RAISE EXCEPTION 'reg-dedup-2 guard: a canonical slug is also listed for hiding';
  END IF;
END $$;

-- Pre-change snapshot (drives the audit rows and the self-check).
CREATE TEMP TABLE _reg_dedup_2_snapshot ON COMMIT DROP AS
SELECT id, slug, name, is_active, management_mode, conducting_organization_id
FROM public.exams;

-- ── D. Decide each row against this database ─────────────────────────────────
DO $$
DECLARE
  p        record;
  r        _reg_dedup_2_snapshot%ROWTYPE;
  k        _reg_dedup_2_snapshot%ROWTYPE;
  ref      record;
  v_n      bigint;
  v_pub    bigint;
  v_ru     bigint;
  v_rt     bigint;
  v_rc     bigint;
  v_rp     bigint;
  v_ku     bigint;
  v_kc     bigint;
  v_side   text;
  v_id     uuid;
  v_slug   text;
  v_decision text;
BEGIN
  FOR p IN SELECT hide_slug, keep_slug FROM _reg_dedup_2_rows ORDER BY hide_slug LOOP
    SELECT * INTO r FROM _reg_dedup_2_snapshot WHERE slug = p.hide_slug;
    SELECT * INTO k FROM _reg_dedup_2_snapshot WHERE slug = p.keep_slug;

    IF r.id IS NULL OR (p.keep_slug IS NOT NULL AND k.id IS NULL) THEN
      UPDATE _reg_dedup_2_rows
      SET hide_id = r.id, keep_id = k.id, decision = 'skip: row absent'
      WHERE hide_slug = p.hide_slug;
      RAISE WARNING 'reg-dedup-2: % (keep %): skip: row absent — left untouched',
        p.hide_slug, coalesce(p.keep_slug, 'none, umbrella');
      CONTINUE;
    END IF;

    v_ru := 0; v_rt := 0; v_rc := 0; v_rp := 0; v_ku := 0; v_kc := 0;
    FOREACH v_side IN ARRAY ARRAY['hide', 'keep'] LOOP
      IF v_side = 'hide' THEN v_id := r.id; v_slug := r.slug;
      ELSE v_id := k.id; v_slug := k.slug; END IF;
      CONTINUE WHEN v_id IS NULL;        -- umbrella: no keep row

      -- Every single-column FK onto public.exams, plus user_exam_goals.exam_id
      -- (no FK). A table with a user_id column counts as user data.
      FOR ref IN
        SELECT DISTINCT x.tbl, x.col,
               EXISTS (SELECT 1 FROM pg_attribute u
                       WHERE u.attrelid = x.tbl AND u.attname = 'user_id'
                         AND NOT u.attisdropped) AS is_user,
               coalesce((SELECT string_agg(format(
                           '%I::text IN (''verified'',''reviewed'',''locked'',''published'')',
                           s.attname), ' OR ' ORDER BY s.attname)
                         FROM pg_attribute s
                         WHERE s.attrelid = x.tbl AND NOT s.attisdropped
                           AND s.attname IN ('reviewer_status', 'trust_status', 'publish_status')),
                        'false') AS published
        FROM (
          SELECT c.conrelid AS tbl, a.attname AS col
          FROM pg_constraint c
          JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = c.conkey[1]
          WHERE c.contype = 'f'
            AND c.confrelid = 'public.exams'::regclass
            AND array_length(c.conkey, 1) = 1
          UNION ALL
          SELECT to_regclass('public.user_exam_goals')::oid, 'exam_id'
          WHERE to_regclass('public.user_exam_goals') IS NOT NULL
        ) x
      LOOP
        EXECUTE format('SELECT count(*), count(*) FILTER (WHERE %s) FROM %s WHERE %I = $1',
                       ref.published, ref.tbl::regclass, ref.col)
          INTO v_n, v_pub USING v_id;
        IF v_side = 'hide' THEN
          IF ref.is_user THEN v_ru := v_ru + v_n;
          ELSE v_rc := v_rc + v_n; v_rp := v_rp + v_pub; END IF;
        ELSE
          IF ref.is_user THEN v_ku := v_ku + v_n; ELSE v_kc := v_kc + v_n; END IF;
        END IF;
      END LOOP;

      -- profiles.target_exam: the exam id as text (108), or a legacy slug.
      IF EXISTS (SELECT 1 FROM information_schema.columns
                 WHERE table_schema = 'public' AND table_name = 'profiles'
                   AND column_name = 'target_exam') THEN
        EXECUTE 'SELECT count(*) FROM public.profiles WHERE target_exam IN ($1, $2)'
          INTO v_n USING v_id::text, v_slug;
        IF v_side = 'hide' THEN v_ru := v_ru + v_n; ELSE v_ku := v_ku + v_n; END IF;
      END IF;

      IF v_side = 'hide' THEN
        IF EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_schema = 'public' AND table_name = 'aspirant_preferences'
                     AND column_name = 'target_exams') THEN
          EXECUTE 'SELECT count(*) FROM public.aspirant_preferences WHERE $1 = ANY (target_exams)'
            INTO v_n USING v_slug;
          v_rt := v_rt + v_n;
        END IF;
        IF EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_schema = 'public' AND table_name = 'study_plans'
                     AND column_name = 'target_exam') THEN
          EXECUTE 'SELECT count(*) FROM public.study_plans WHERE exam_id IS NULL AND target_exam IN ($1, $2)'
            INTO v_n USING v_id::text, v_slug;
          v_rt := v_rt + v_n;
        END IF;
      END IF;
    END LOOP;

    v_decision := CASE
      WHEN NOT r.is_active THEN 'no-op: already hidden'
      WHEN p.keep_slug IS NULL AND v_ru + v_rt > 0 THEN 'skip: umbrella row is used by a learner'
      WHEN p.keep_slug IS NULL AND v_rp > 0 THEN 'skip: umbrella row holds published content'
      WHEN p.keep_slug IS NULL THEN 'hide'
      WHEN NOT k.is_active THEN 'skip: canonical row is not active'
      WHEN r.conducting_organization_id IS NOT NULL
           AND k.conducting_organization_id IS NOT NULL
           AND r.conducting_organization_id <> k.conducting_organization_id
        THEN 'skip: different conducting organizations'
      WHEN v_ru > v_ku THEN 'skip: hide row holds more user data'
      WHEN v_ru = v_ku AND v_rc > v_kc THEN 'skip: hide row holds more registry content'
      ELSE 'hide'
    END;

    UPDATE _reg_dedup_2_rows
    SET hide_id = r.id, keep_id = k.id,
        hide_user = v_ru, hide_tracked = v_rt,
        hide_content = v_rc, hide_published = v_rp,
        keep_user = v_ku, keep_content = v_kc,
        decision = v_decision
    WHERE hide_slug = p.hide_slug;

    IF v_decision = 'hide' THEN
      RAISE NOTICE 'reg-dedup-2: % (keep %): hide (hide user/tracked/content/published %/%/%/%, keep user/content %/%)',
        p.hide_slug, coalesce(p.keep_slug, 'none, umbrella'), v_ru, v_rt, v_rc, v_rp, v_ku, v_kc;
    ELSE
      RAISE WARNING 'reg-dedup-2: % (keep %): % (hide user/tracked/content/published %/%/%/%, keep user/content %/%) — left untouched',
        p.hide_slug, coalesce(p.keep_slug, 'none, umbrella'), v_decision, v_ru, v_rt, v_rc, v_rp, v_ku, v_kc;
    END IF;
  END LOOP;
END $$;

-- ── S1. Hide each decided row ────────────────────────────────────────────────
UPDATE public.exams e
SET is_active = false
FROM _reg_dedup_2_rows p
WHERE p.decision = 'hide'
  AND e.id = p.hide_id
  AND e.is_active;

-- ── S2. Audit: one row per exam hidden by this run ───────────────────────────
INSERT INTO public.admin_audit_logs
  (actor_id, actor_email, action, entity_type, entity_id, old_value, new_value, notes)
SELECT
  NULL, 'migration:366_reg_dedup_2_hide_duplicate_and_umbrella_exams',
  'registry.reg_dedup_2.exam_retire', 'exam', e.id::text,
  jsonb_build_object('slug', s.slug, 'is_active', s.is_active),
  jsonb_build_object('slug', e.slug, 'is_active', e.is_active,
                     'kind', CASE WHEN p.keep_slug IS NULL THEN 'umbrella' ELSE 'duplicate' END,
                     'canonical_slug', p.keep_slug, 'canonical_exam_id', p.keep_id,
                     'hidden_user_rows', p.hide_user,
                     'hidden_tracked_rows', p.hide_tracked,
                     'hidden_content_rows', p.hide_content,
                     'hidden_published_rows', p.hide_published,
                     'canonical_user_rows', p.keep_user,
                     'canonical_content_rows', p.keep_content,
                     'reason', 'REG-DEDUP-2'),
  'REG-DEDUP-2'
FROM public.exams e
JOIN _reg_dedup_2_snapshot s ON s.id = e.id
JOIN _reg_dedup_2_rows p ON p.hide_id = e.id
WHERE s.is_active AND NOT e.is_active;

-- ── S3. Self-check ───────────────────────────────────────────────────────────
DO $$
DECLARE
  v_bad text;
  v_n   int;
BEGIN
  -- Nothing but is_active changed, and only on rows decided 'hide'.
  SELECT string_agg(e.slug, ', ') INTO v_bad
  FROM public.exams e
  JOIN _reg_dedup_2_snapshot s ON s.id = e.id
  WHERE (e.slug, e.name, e.management_mode, e.conducting_organization_id)
          IS DISTINCT FROM (s.slug, s.name, s.management_mode, s.conducting_organization_id)
     OR (e.is_active IS DISTINCT FROM s.is_active
         AND NOT EXISTS (SELECT 1 FROM _reg_dedup_2_rows p
                         WHERE p.hide_id = e.id AND p.decision = 'hide'));
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'reg-dedup-2 self-check: unexpected change on exam(s): %', v_bad;
  END IF;

  -- Every decided row is hidden; its canonical row, if any, is still active.
  SELECT string_agg(p.hide_slug, ', ') INTO v_bad
  FROM _reg_dedup_2_rows p
  JOIN public.exams r ON r.id = p.hide_id
  LEFT JOIN public.exams k ON k.id = p.keep_id
  WHERE p.decision = 'hide'
    AND (r.is_active OR (p.keep_slug IS NOT NULL AND k.is_active IS NOT TRUE));
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'reg-dedup-2 self-check: row not in the expected state: %', v_bad;
  END IF;

  IF (SELECT count(*) FROM public.exams) <> (SELECT count(*) FROM _reg_dedup_2_snapshot) THEN
    RAISE EXCEPTION 'reg-dedup-2 self-check: exam row count changed';
  END IF;

  SELECT count(*) INTO v_n
  FROM public.exams e JOIN _reg_dedup_2_snapshot s ON s.id = e.id
  WHERE s.is_active AND NOT e.is_active;
  RAISE NOTICE 'reg-dedup-2 self-check: ok (% exam(s) hidden by this run)', v_n;
END $$;

COMMIT;
