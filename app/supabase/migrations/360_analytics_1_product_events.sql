-- 360_analytics_1_product_events.sql
-- ANALYTICS-1 — first-party product analytics: funnel, retention, OTP health.
--
-- 1. public.product_events — one row per product event. Written by FastAPI on
--    the service role only (app/analytics/events.py). Holds a user id (NULL
--    for a signed-out event such as a sign-up start or an OTP request), an
--    event name, a timestamp and a small props object. No free text, no
--    phone, email or name, no answers: the writer validates props against a
--    per-event allowlist and the CHECKs below cap what can physically land.
--    user_id has no foreign key on purpose (the same choice as
--    account_deletion_log in 356): erasure and export are driven by the
--    PRIV-1 registry, which lists this table.
--    RLS on with no policy, and no grant to anon or authenticated: a learner
--    can neither read nor write it.
--
-- 2. Metrics functions, service_role only, read by GET /api/admin/metrics/*:
--      product_metrics_funnel(p_days)     sign-up funnel for the last N days
--      product_metrics_daily(p_days)      per-day counts
--      product_metrics_retention(p_weeks) weekly sign-up cohorts, day 1/7/30
--    Days are India days (Asia/Kolkata).
--
-- Rows are kept 13 months; the scheduler job analytics:product_events_purge deletes
-- older ones (app/analytics/purge.py).
--
-- Additive and idempotent: a second run is a no-op.

BEGIN;

CREATE TABLE IF NOT EXISTS public.product_events (
  id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id    uuid,
  event      text        NOT NULL,
  props      jsonb       NOT NULL DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT product_events_event_format CHECK (event ~ '^[a-z][a-z0-9_]{1,47}$'),
  CONSTRAINT product_events_props_small_object
    CHECK (jsonb_typeof(props) = 'object' AND octet_length(props::text) <= 512)
);

COMMENT ON TABLE public.product_events IS
  'ANALYTICS-1: first-party product events. Service role only. user id, event, time, small props; no free text or contact details. Kept 13 months.';

CREATE INDEX IF NOT EXISTS idx_product_events_event_created
  ON public.product_events (event, created_at);
CREATE INDEX IF NOT EXISTS idx_product_events_user_created
  ON public.product_events (user_id, created_at);
CREATE INDEX IF NOT EXISTS idx_product_events_created
  ON public.product_events (created_at);

ALTER TABLE public.product_events ENABLE ROW LEVEL SECURITY;

DO $$
DECLARE r text;
BEGIN
  FOREACH r IN ARRAY ARRAY['anon', 'authenticated'] LOOP
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
      EXECUTE format('REVOKE ALL ON public.product_events FROM %I', r);
    END IF;
  END LOOP;
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'service_role') THEN
    GRANT SELECT, INSERT, DELETE ON public.product_events TO service_role;
  END IF;
END $$;

--------------------------------------------------
-- FUNNEL
--------------------------------------------------
-- Step 1 counts sign-up starts (events: a signed-out visitor has no id to
-- count people by). Steps 2-7 follow the people who signed up in the window:
-- how many of them have reached each later step, at any time since.

CREATE OR REPLACE FUNCTION public.product_metrics_funnel(p_days integer DEFAULT 7)
RETURNS TABLE (step text, step_order integer, total bigint)
LANGUAGE sql
STABLE
SET search_path = public, pg_temp
AS $$
  WITH win AS (
    SELECT (date_trunc('day', now() AT TIME ZONE 'Asia/Kolkata')
            - make_interval(days => GREATEST(LEAST(p_days, 366), 1) - 1)) AT TIME ZONE 'Asia/Kolkata' AS since
  ),
  cohort AS (
    SELECT e.user_id, min(e.created_at) AS signed_up_at
    FROM public.product_events e, win
    WHERE e.event = 'signed_up' AND e.user_id IS NOT NULL AND e.created_at >= win.since
    GROUP BY e.user_id
  ),
  steps (step, step_order, events) AS (
    VALUES
      ('signed_up',            2, ARRAY['signed_up']),
      ('consent_accepted',     3, ARRAY['consent_accepted']),
      ('onboarding_completed', 4, ARRAY['onboarding_completed']),
      ('target_exam_set',      5, ARRAY['target_exam_set']),
      ('plan_generated',       6, ARRAY['plan_generated']),
      ('first_practice_or_mock', 7, ARRAY['practice_started', 'mock_started'])
  )
  SELECT 'signup_started'::text, 1,
         (SELECT count(*) FROM public.product_events e, win
           WHERE e.event = 'signup_started' AND e.created_at >= win.since)
  UNION ALL
  SELECT s.step, s.step_order,
         (SELECT count(*) FROM cohort c
           WHERE EXISTS (SELECT 1 FROM public.product_events e
                          WHERE e.user_id = c.user_id AND e.event = ANY (s.events)))
  FROM steps s
  ORDER BY 2;
$$;

--------------------------------------------------
-- DAILY
--------------------------------------------------

CREATE OR REPLACE FUNCTION public.product_metrics_daily(p_days integer DEFAULT 30)
RETURNS TABLE (
  day date,
  signups bigint,
  active_learners bigint,
  mocks_started bigint,
  mocks_submitted bigint,
  ai_messages_model bigint,
  ai_messages_limited bigint,
  otp_requested bigint,
  otp_verified bigint,
  otp_failed bigint,
  trials_started bigint,
  upgrade_prompts_shown bigint,
  checkouts_started bigint,
  payments_succeeded bigint
)
LANGUAGE sql
STABLE
SET search_path = public, pg_temp
AS $$
  WITH days AS (
    SELECT d::date AS day
    FROM generate_series(
      (now() AT TIME ZONE 'Asia/Kolkata')::date - (GREATEST(LEAST(p_days, 366), 1) - 1),
      (now() AT TIME ZONE 'Asia/Kolkata')::date,
      interval '1 day') AS d
  ),
  ev AS (
    SELECT (e.created_at AT TIME ZONE 'Asia/Kolkata')::date AS day, e.user_id, e.event, e.props
    FROM public.product_events e
    WHERE e.created_at >= ((SELECT min(day) FROM days)::timestamp AT TIME ZONE 'Asia/Kolkata')
  )
  SELECT
    days.day,
    count(*) FILTER (WHERE ev.event = 'signed_up'),
    count(DISTINCT ev.user_id) FILTER (WHERE ev.user_id IS NOT NULL),
    count(*) FILTER (WHERE ev.event = 'mock_started'),
    count(*) FILTER (WHERE ev.event = 'mock_submitted'),
    count(*) FILTER (WHERE ev.event = 'ai_message_sent' AND ev.props->>'mode' = 'model'),
    count(*) FILTER (WHERE ev.event = 'ai_message_sent' AND ev.props->>'mode' = 'limited'),
    count(*) FILTER (WHERE ev.event = 'otp_requested'),
    count(*) FILTER (WHERE ev.event = 'otp_verified'),
    count(*) FILTER (WHERE ev.event = 'otp_failed'),
    count(*) FILTER (WHERE ev.event = 'trial_started'),
    count(*) FILTER (WHERE ev.event = 'upgrade_prompt_shown'),
    count(*) FILTER (WHERE ev.event = 'checkout_started'),
    count(*) FILTER (WHERE ev.event = 'payment_succeeded')
  FROM days
  LEFT JOIN ev ON ev.day = days.day
  GROUP BY days.day
  ORDER BY days.day;
$$;

--------------------------------------------------
-- RETENTION
--------------------------------------------------
-- One row per week of sign-ups (weeks start Monday, India time). A learner is
-- "active on day N" when they have any event on the Nth India day after the
-- day they signed up. dN_due is how many of the cohort have had their day N
-- end already, so the share is dN_active / dN_due and a young cohort is not
-- shown as having lost everyone.

CREATE OR REPLACE FUNCTION public.product_metrics_retention(p_weeks integer DEFAULT 8)
RETURNS TABLE (
  cohort_week date,
  signups bigint,
  d1_due bigint,  d1_active bigint,
  d7_due bigint,  d7_active bigint,
  d30_due bigint, d30_active bigint
)
LANGUAGE sql
STABLE
SET search_path = public, pg_temp
AS $$
  WITH today AS (SELECT (now() AT TIME ZONE 'Asia/Kolkata')::date AS d),
  first_signup AS (
    SELECT e.user_id, min((e.created_at AT TIME ZONE 'Asia/Kolkata')::date) AS day0
    FROM public.product_events e
    WHERE e.event = 'signed_up' AND e.user_id IS NOT NULL
    GROUP BY e.user_id
  ),
  cohort AS (
    SELECT f.user_id, f.day0, date_trunc('week', f.day0)::date AS cohort_week
    FROM first_signup f, today
    WHERE f.day0 >= date_trunc('week', today.d)::date - 7 * (GREATEST(LEAST(p_weeks, 60), 1) - 1)
  ),
  active AS (
    SELECT DISTINCT e.user_id, (e.created_at AT TIME ZONE 'Asia/Kolkata')::date AS day
    FROM public.product_events e
    JOIN cohort c ON c.user_id = e.user_id
  )
  SELECT
    c.cohort_week,
    count(*),
    count(*) FILTER (WHERE c.day0 + 1  < today.d),
    count(*) FILTER (WHERE c.day0 + 1  < today.d AND EXISTS (SELECT 1 FROM active a WHERE a.user_id = c.user_id AND a.day = c.day0 + 1)),
    count(*) FILTER (WHERE c.day0 + 7  < today.d),
    count(*) FILTER (WHERE c.day0 + 7  < today.d AND EXISTS (SELECT 1 FROM active a WHERE a.user_id = c.user_id AND a.day = c.day0 + 7)),
    count(*) FILTER (WHERE c.day0 + 30 < today.d),
    count(*) FILTER (WHERE c.day0 + 30 < today.d AND EXISTS (SELECT 1 FROM active a WHERE a.user_id = c.user_id AND a.day = c.day0 + 30))
  FROM cohort c, today
  GROUP BY c.cohort_week
  ORDER BY c.cohort_week DESC;
$$;

DO $$
DECLARE
  fn text;
  r  text;
BEGIN
  FOREACH fn IN ARRAY ARRAY[
    'public.product_metrics_funnel(integer)',
    'public.product_metrics_daily(integer)',
    'public.product_metrics_retention(integer)'
  ] LOOP
    EXECUTE format('REVOKE ALL ON FUNCTION %s FROM PUBLIC', fn);
    FOREACH r IN ARRAY ARRAY['anon', 'authenticated'] LOOP
      IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
        EXECUTE format('REVOKE ALL ON FUNCTION %s FROM %I', fn, r);
      END IF;
    END LOOP;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'service_role') THEN
      EXECUTE format('GRANT EXECUTE ON FUNCTION %s TO service_role', fn);
    END IF;
  END LOOP;
END $$;

NOTIFY pgrst, 'reload schema';

COMMIT;
