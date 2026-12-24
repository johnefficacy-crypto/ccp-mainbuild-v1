-- Migration 367: SOCIAL-FIX-1 — real Community spaces and partner matching.
--
-- Locked by John, 2026-12-24 (D1, D3).
--
-- 1. D1: Community launches with real, empty spaces. Seven spaces, each with
--    the channels General, Strategy & doubts, Mock reviews and Current
--    affairs (Teaching and General get no Current affairs). Idempotent by slug:
--    a space or channel whose slug already exists is left as it is. No posts,
--    no users. community_spaces has no created_by column, and
--    community_channels.created_by is nullable, so it stays NULL (platform
--    channels: nobody owns them, so no learner sees Edit or Archive on them).
--
-- 2. D3: partner_match_preferences — one row per learner with the answers of
--    the accountability-partner wizard and an opted-in flag. The candidate list
--    (GET /api/community/partner/candidates) reads only opted-in rows. No
--    existing table fits: accountability_pairs and accountability_partner_
--    requests hold relationships, and aspirant_preferences holds career
--    preferences with no check-in time, style, availability or opt-in.
--    RLS on, owner SELECT only; every write goes through FastAPI on the service
--    role (SEC-FIX-1). Deleting the profile deletes the row (PRIV-1 registry
--    entry: DELETE).
--
-- Idempotent: INSERT ... ON CONFLICT DO NOTHING, CREATE ... IF NOT EXISTS, and
-- the policy is dropped before it is created.

BEGIN;

-- 1. Spaces and channels ----------------------------------------------------

-- created_at is spaced one second apart because GET /api/community/spaces
-- orders spaces and channels by created_at.
WITH spaces(ord, slug, name, description) AS (
  VALUES
    (1, 'upsc-state-psc', 'UPSC & State PSC', 'Civil services: UPSC CSE and the state public service commissions.'),
    (2, 'ssc', 'SSC', 'Staff Selection Commission exams: CGL, CHSL, MTS, GD, JE and more.'),
    (3, 'banking-insurance', 'Banking & Insurance', 'IBPS, SBI, RBI assistant and grade-level bank exams, LIC and other insurers.'),
    (4, 'railways', 'Railways', 'RRB NTPC, Group D, ALP, JE and other railway recruitment.'),
    (5, 'regulatory', 'Regulatory (RBI / SEBI / NABARD / IFSCA / PFRDA)', 'Grade A and officer exams at the financial regulators.'),
    (6, 'teaching', 'Teaching (CTET / TETs)', 'CTET, state TETs and teacher recruitment.'),
    (7, 'general', 'General', 'Anything that is not about one exam: study habits, motivation, the platform.')
)
INSERT INTO public.community_spaces (slug, name, description, is_active, created_at, updated_at)
SELECT slug, name, description, true,
       now() + make_interval(secs => ord), now() + make_interval(secs => ord)
  FROM spaces
ON CONFLICT (slug) DO NOTHING;

WITH channels(ord, slug, name, description, current_affairs) AS (
  VALUES
    (1, 'general', 'General', 'Introductions and anything about this exam group.', false),
    (2, 'strategy-doubts', 'Strategy & doubts', 'How to prepare, what to read, and questions you are stuck on.', false),
    (3, 'mock-reviews', 'Mock reviews', 'Share a mock score and what you would change next time.', false),
    (4, 'current-affairs', 'Current affairs', 'News that matters for this exam, and how it could be asked.', true)
)
INSERT INTO public.community_channels
  (space_id, slug, name, description, channel_type, is_active, status, created_at, updated_at)
SELECT s.id, c.slug, c.name, c.description, 'discussion', true, 'active',
       s.created_at + make_interval(secs => c.ord), s.created_at + make_interval(secs => c.ord)
  FROM public.community_spaces s
  JOIN channels c
    ON NOT (c.current_affairs AND s.slug IN ('teaching', 'general'))
 WHERE s.slug IN ('upsc-state-psc', 'ssc', 'banking-insurance', 'railways', 'regulatory', 'teaching', 'general')
ON CONFLICT (space_id, slug) DO NOTHING;

-- 2. Partner matching preferences ------------------------------------------

CREATE TABLE IF NOT EXISTS public.partner_match_preferences (
  user_id uuid PRIMARY KEY REFERENCES public.profiles(id) ON DELETE CASCADE,
  exam_id uuid REFERENCES public.exams(id) ON DELETE SET NULL,
  stage text CHECK (stage IN ('Just starting', 'Mid preparation', 'Revision', 'Final stretch')),
  checkin text CHECK (checkin IN ('Morning', 'Evening', 'Flexible')),
  style text CHECK (style IN ('Gentle nudges', 'Strict / no excuses', 'Data-driven')),
  availability text CHECK (availability IN ('Weekday evenings', 'Weekday mornings', 'Weekends', 'Anytime')),
  language text CHECK (language IN ('English', 'Hindi', 'Bilingual')),
  opted_in boolean NOT NULL DEFAULT false,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

COMMENT ON TABLE public.partner_match_preferences IS
  'SOCIAL-FIX-1: accountability-partner wizard answers per learner. Only opted_in rows are offered as candidates. Written by FastAPI only.';

ALTER TABLE public.partner_match_preferences ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS partner_match_preferences_owner_select ON public.partner_match_preferences;
CREATE POLICY partner_match_preferences_owner_select ON public.partner_match_preferences
  FOR SELECT TO authenticated USING (auth.uid() = user_id);

CREATE INDEX IF NOT EXISTS idx_partner_match_preferences_exam_opted_in
  ON public.partner_match_preferences (exam_id) WHERE opted_in;

-- Self-check ----------------------------------------------------------------

DO $$
DECLARE
  v_spaces int;
  v_channels int;
BEGIN
  SELECT count(*) INTO v_spaces FROM public.community_spaces
   WHERE slug IN ('upsc-state-psc', 'ssc', 'banking-insurance', 'railways', 'regulatory', 'teaching', 'general');
  SELECT count(*) INTO v_channels FROM public.community_channels c
    JOIN public.community_spaces s ON s.id = c.space_id
   WHERE s.slug IN ('upsc-state-psc', 'ssc', 'banking-insurance', 'railways', 'regulatory', 'teaching', 'general')
     AND c.slug IN ('general', 'strategy-doubts', 'mock-reviews', 'current-affairs');
  IF v_spaces <> 7 THEN
    RAISE EXCEPTION 'social-fix-1 self-check: expected 7 spaces, found %', v_spaces;
  END IF;
  IF v_channels <> 26 THEN
    RAISE EXCEPTION 'social-fix-1 self-check: expected 26 channels, found %', v_channels;
  END IF;
  IF NOT (SELECT relrowsecurity FROM pg_class WHERE oid = 'public.partner_match_preferences'::regclass) THEN
    RAISE EXCEPTION 'social-fix-1 self-check: RLS is off on partner_match_preferences';
  END IF;
  IF EXISTS (SELECT 1 FROM pg_policies WHERE schemaname = 'public'
              AND tablename = 'partner_match_preferences' AND cmd <> 'SELECT') THEN
    RAISE EXCEPTION 'social-fix-1 self-check: partner_match_preferences has a client write policy';
  END IF;
  RAISE NOTICE 'social-fix-1 self-check: passed (% spaces, % channels)', v_spaces, v_channels;
END $$;

COMMIT;
