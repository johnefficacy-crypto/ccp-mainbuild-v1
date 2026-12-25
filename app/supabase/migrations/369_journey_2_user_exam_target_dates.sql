-- 369_journey_2_user_exam_target_dates.sql
-- JOURNEY-2 — the learner's own target date, one per learner per exam.
--
-- Used by "My preparation" and the on-track verdict when the exam has no
-- announced date. An official date always wins over it. The planner does not
-- read this table.
--
-- Why not public.user_exam_goals.target_date (065): an 'active' goal row also
-- lists the learner as a study-partner suggestion, splits shared study time
-- and feeds the multi-exam persona signal, and priority_rank and
-- weekly_weight_pct are mandatory. Saving a date must do none of that.
--
-- The rules on the date itself (future, within 3 years) depend on today, so
-- FastAPI checks them; writes are service-role only and learners may read
-- their own rows.
--
-- Idempotent.

BEGIN;

CREATE TABLE IF NOT EXISTS public.user_exam_target_dates (
  user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  exam_id uuid NOT NULL REFERENCES public.exams(id) ON DELETE CASCADE,
  target_date date NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, exam_id)
);

CREATE INDEX IF NOT EXISTS idx_user_exam_target_dates_exam
  ON public.user_exam_target_dates (exam_id);

ALTER TABLE public.user_exam_target_dates ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS uetd_owner_select ON public.user_exam_target_dates;
CREATE POLICY uetd_owner_select ON public.user_exam_target_dates
  FOR SELECT TO authenticated
  USING (auth.uid() = user_id);

REVOKE ALL ON public.user_exam_target_dates FROM PUBLIC, anon, authenticated;
GRANT SELECT ON public.user_exam_target_dates TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.user_exam_target_dates TO service_role;

COMMENT ON TABLE public.user_exam_target_dates IS
  'JOURNEY-2: the learner''s own target date for an exam. Written by FastAPI only; an official announced date takes precedence.';

COMMIT;
