-- 363_reg_dedup_1_retire_duplicate_exam_identities.sql
-- REG-DEDUP-1 — retire the non-canonical row of each duplicate exam identity.
--
-- The ONLY write to a real table is:
--   UPDATE public.exams SET is_active = false   (the non-canonical row of a pair)
-- plus one public.admin_audit_logs row per exam retired. No row is removed, no
-- slug or name is edited, no data is moved, no DDL. management_mode is never
-- touched (retire ≠ archive). The canonical row is never written.
--
-- Pairs (retire → keep), see docs/audits/REG-DEDUP-1.md:
--   gujarat-gas-gcs-class-i-ii-combined-competitive-exam
--       → gujarat-gpsc-class-1-2
--   gujarat-class-iii-deputy-section-officer-mamlatdar-officer-exams
--       → gujarat-gpsc-dyso-deputy-mamlatdar
--   maharashtra-maharashtra-civil-services-gazetted-combined-preliminary-examination
--       → maharashtra-mpsc-rajyaseva-maharashtra-civil-services
--   maharashtra-state-services-main-examination
--       → maharashtra-mpsc-rajyaseva-maharashtra-civil-services
--   uttar-pradesh-combined-state-upper-subordinate-services-pcs
--       → uttar-pradesh-uppsc-pcs
--   rajasthan-ras-rts-combined-competitive-exam
--       → rajasthan-rpsc-rajasthan-administrative-service-ras
--   madhya-pradesh-state-service-examination
--       → madhya-pradesh-mppsc-state-service-exam
-- NOT in this migration: national-rrb-je-alp-technician. It is a combined row
-- split three ways, not a duplicate, and it holds the 2024–2026 JE / ALP /
-- Technician cycles; it is retired only after those are re-pointed.
--
-- The canonical choice was made from the repo, with no production access. So
-- every pair is re-checked against THIS database before anything is written,
-- and a pair is SKIPPED (WARNING, no change) when:
--   * either row is absent (a fresh CI / local database skips every pair);
--   * the keep row is not active (a pair is never left with no active row);
--   * the two rows name two different conducting organizations;
--   * the retire row holds more than the keep row — more user data, or equal
--     user data and more registry content. Then the recommendation is wrong for
--     this database and the operator decides (audit, "When a pair is skipped").
-- A retire row that is already inactive is left as it is.
--
-- What is counted, per exam:
--   user data = rows of every table with a single-column FK onto public.exams
--               that also has a user_id column, plus user_exam_goals.exam_id
--               and profiles.target_exam (neither carries an FK);
--   content   = rows of every other table with a single-column FK onto
--               public.exams (cycles, phases, PYQ papers, topic coverage,
--               eligibility rules, competition metrics, …).
-- The FK list is read from the catalog, so a table added later is counted too.
--
-- Idempotent: a second apply finds each retire row inactive, changes nothing
-- and writes no audit rows.
-- Audit: public.admin_audit_logs, one row per exam retired, notes =
-- 'REG-DEDUP-1', actor_id NULL (no human actor in a migration).
-- Operator: workbench/sql/REG-DEDUP-1_census.sql — run it BEFORE applying;
-- its Query 5 shows the decision this migration will reach for each pair.

BEGIN;

-- ── P. Pairs ─────────────────────────────────────────────────────────────────
CREATE TEMP TABLE _reg_dedup_1_pairs (
  retire_slug text PRIMARY KEY,
  keep_slug   text NOT NULL,
  retire_id   uuid,
  keep_id     uuid,
  retire_user bigint,
  retire_content bigint,
  keep_user   bigint,
  keep_content bigint,
  decision    text,
  CHECK (retire_slug <> keep_slug)
) ON COMMIT DROP;

INSERT INTO _reg_dedup_1_pairs (retire_slug, keep_slug) VALUES
  ('gujarat-gas-gcs-class-i-ii-combined-competitive-exam',
   'gujarat-gpsc-class-1-2'),
  ('gujarat-class-iii-deputy-section-officer-mamlatdar-officer-exams',
   'gujarat-gpsc-dyso-deputy-mamlatdar'),
  ('maharashtra-maharashtra-civil-services-gazetted-combined-preliminary-examination',
   'maharashtra-mpsc-rajyaseva-maharashtra-civil-services'),
  ('maharashtra-state-services-main-examination',
   'maharashtra-mpsc-rajyaseva-maharashtra-civil-services'),
  ('uttar-pradesh-combined-state-upper-subordinate-services-pcs',
   'uttar-pradesh-uppsc-pcs'),
  ('rajasthan-ras-rts-combined-competitive-exam',
   'rajasthan-rpsc-rajasthan-administrative-service-ras'),
  ('madhya-pradesh-state-service-examination',
   'madhya-pradesh-mppsc-state-service-exam');

-- A keep row must never also be a retire row.
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM _reg_dedup_1_pairs a
             JOIN _reg_dedup_1_pairs b ON a.keep_slug = b.retire_slug) THEN
    RAISE EXCEPTION 'reg-dedup-1 guard: a canonical slug is also listed for retirement';
  END IF;
END $$;

-- Pre-change snapshot (drives the audit rows and the self-check).
CREATE TEMP TABLE _reg_dedup_1_snapshot ON COMMIT DROP AS
SELECT id, slug, name, is_active, management_mode, conducting_organization_id
FROM public.exams;

-- ── D. Decide each pair against this database ────────────────────────────────
DO $$
DECLARE
  p        record;
  r        _reg_dedup_1_snapshot%ROWTYPE;
  k        _reg_dedup_1_snapshot%ROWTYPE;
  ref      record;
  v_n      bigint;
  v_ru     bigint;
  v_rc     bigint;
  v_ku     bigint;
  v_kc     bigint;
  v_side   text;
  v_id     uuid;
  v_slug   text;
  v_decision text;
BEGIN
  FOR p IN SELECT retire_slug, keep_slug FROM _reg_dedup_1_pairs ORDER BY retire_slug LOOP
    SELECT * INTO r FROM _reg_dedup_1_snapshot WHERE slug = p.retire_slug;
    SELECT * INTO k FROM _reg_dedup_1_snapshot WHERE slug = p.keep_slug;

    IF r.id IS NULL OR k.id IS NULL THEN
      UPDATE _reg_dedup_1_pairs
      SET retire_id = r.id, keep_id = k.id, decision = 'skip: row absent'
      WHERE retire_slug = p.retire_slug;
      RAISE NOTICE 'reg-dedup-1: % → %: skipped (row absent)', p.retire_slug, p.keep_slug;
      CONTINUE;
    END IF;

    v_ru := 0; v_rc := 0; v_ku := 0; v_kc := 0;
    FOREACH v_side IN ARRAY ARRAY['retire', 'keep'] LOOP
      IF v_side = 'retire' THEN v_id := r.id; v_slug := r.slug;
      ELSE v_id := k.id; v_slug := k.slug; END IF;

      -- Every single-column FK onto public.exams, plus user_exam_goals.exam_id
      -- (no FK). A table with a user_id column counts as user data.
      FOR ref IN
        SELECT DISTINCT x.tbl, x.col, x.is_user
        FROM (
          SELECT c.conrelid AS tbl, a.attname AS col,
                 EXISTS (SELECT 1 FROM pg_attribute u
                         WHERE u.attrelid = c.conrelid AND u.attname = 'user_id'
                           AND NOT u.attisdropped) AS is_user
          FROM pg_constraint c
          JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = c.conkey[1]
          WHERE c.contype = 'f'
            AND c.confrelid = 'public.exams'::regclass
            AND array_length(c.conkey, 1) = 1
          UNION ALL
          SELECT to_regclass('public.user_exam_goals')::oid, 'exam_id', true
          WHERE to_regclass('public.user_exam_goals') IS NOT NULL
        ) x
      LOOP
        EXECUTE format('SELECT count(*) FROM %s WHERE %I = $1', ref.tbl::regclass, ref.col)
          INTO v_n USING v_id;
        IF v_side = 'retire' THEN
          IF ref.is_user THEN v_ru := v_ru + v_n; ELSE v_rc := v_rc + v_n; END IF;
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
        IF v_side = 'retire' THEN v_ru := v_ru + v_n; ELSE v_ku := v_ku + v_n; END IF;
      END IF;
    END LOOP;

    v_decision := CASE
      WHEN NOT r.is_active THEN 'no-op: already retired'
      WHEN NOT k.is_active THEN 'skip: canonical row is not active'
      WHEN r.conducting_organization_id IS NOT NULL
           AND k.conducting_organization_id IS NOT NULL
           AND r.conducting_organization_id <> k.conducting_organization_id
        THEN 'skip: different conducting organizations'
      WHEN v_ru > v_ku THEN 'skip: retire row holds more user data'
      WHEN v_ru = v_ku AND v_rc > v_kc THEN 'skip: retire row holds more registry content'
      ELSE 'retire'
    END;

    UPDATE _reg_dedup_1_pairs
    SET retire_id = r.id, keep_id = k.id,
        retire_user = v_ru, retire_content = v_rc,
        keep_user = v_ku, keep_content = v_kc,
        decision = v_decision
    WHERE retire_slug = p.retire_slug;

    IF v_decision LIKE 'skip:%' THEN
      RAISE WARNING 'reg-dedup-1: % → %: % (retire user/content %/%, keep user/content %/%) — left untouched, operator decision needed',
        p.retire_slug, p.keep_slug, v_decision, v_ru, v_rc, v_ku, v_kc;
    ELSE
      RAISE NOTICE 'reg-dedup-1: % → %: % (retire user/content %/%, keep user/content %/%)',
        p.retire_slug, p.keep_slug, v_decision, v_ru, v_rc, v_ku, v_kc;
    END IF;
  END LOOP;
END $$;

-- ── S1. Retire the non-canonical row of each decided pair ────────────────────
UPDATE public.exams e
SET is_active = false
FROM _reg_dedup_1_pairs p
WHERE p.decision = 'retire'
  AND e.id = p.retire_id
  AND e.is_active;

-- ── S2. Audit: one row per exam retired by this run ──────────────────────────
INSERT INTO public.admin_audit_logs
  (actor_id, actor_email, action, entity_type, entity_id, old_value, new_value, notes)
SELECT
  NULL, 'migration:363_reg_dedup_1_retire_duplicate_exam_identities',
  'registry.reg_dedup_1.exam_retire', 'exam', e.id::text,
  jsonb_build_object('slug', s.slug, 'is_active', s.is_active),
  jsonb_build_object('slug', e.slug, 'is_active', e.is_active,
                     'canonical_slug', p.keep_slug, 'canonical_exam_id', p.keep_id,
                     'retired_user_rows', p.retire_user,
                     'retired_content_rows', p.retire_content,
                     'canonical_user_rows', p.keep_user,
                     'canonical_content_rows', p.keep_content,
                     'reason', 'REG-DEDUP-1'),
  'REG-DEDUP-1'
FROM public.exams e
JOIN _reg_dedup_1_snapshot s ON s.id = e.id
JOIN _reg_dedup_1_pairs p ON p.retire_id = e.id
WHERE s.is_active AND NOT e.is_active;

-- ── S3. Self-check ───────────────────────────────────────────────────────────
DO $$
DECLARE
  v_bad text;
  v_n   int;
BEGIN
  -- Nothing but is_active changed, and only on rows decided 'retire'.
  SELECT string_agg(e.slug, ', ') INTO v_bad
  FROM public.exams e
  JOIN _reg_dedup_1_snapshot s ON s.id = e.id
  WHERE (e.slug, e.name, e.management_mode, e.conducting_organization_id)
          IS DISTINCT FROM (s.slug, s.name, s.management_mode, s.conducting_organization_id)
     OR (e.is_active IS DISTINCT FROM s.is_active
         AND NOT EXISTS (SELECT 1 FROM _reg_dedup_1_pairs p
                         WHERE p.retire_id = e.id AND p.decision = 'retire'));
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'reg-dedup-1 self-check: unexpected change on exam(s): %', v_bad;
  END IF;

  -- Every decided pair: retire row inactive, canonical row still active.
  SELECT string_agg(p.retire_slug, ', ') INTO v_bad
  FROM _reg_dedup_1_pairs p
  JOIN public.exams r ON r.id = p.retire_id
  JOIN public.exams k ON k.id = p.keep_id
  WHERE p.decision = 'retire' AND (r.is_active OR NOT k.is_active);
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'reg-dedup-1 self-check: pair not in the expected state: %', v_bad;
  END IF;

  IF (SELECT count(*) FROM public.exams) <> (SELECT count(*) FROM _reg_dedup_1_snapshot) THEN
    RAISE EXCEPTION 'reg-dedup-1 self-check: exam row count changed';
  END IF;

  SELECT count(*) INTO v_n
  FROM public.exams e JOIN _reg_dedup_1_snapshot s ON s.id = e.id
  WHERE s.is_active AND NOT e.is_active;
  RAISE NOTICE 'reg-dedup-1 self-check: ok (% exam(s) retired by this run)', v_n;
END $$;

COMMIT;
