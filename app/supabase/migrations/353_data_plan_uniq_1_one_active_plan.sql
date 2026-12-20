-- 353_data_plan_uniq_1_one_active_plan.sql
-- DATA-PLAN-UNIQ-1 — one active study plan per user, enforced by the database.
--
-- THIS FILE IS THE ENFORCEMENT POINT FOR THE INVARIANT
--   "a user has at most one public.study_plans row with status = 'active'".
--
-- The reader that depends on it is `_active_plan`
-- (app/backend/app/study_os/planner.py): it selects the user's active plan
-- with `.limit(1)` and NO ordering, so a second active row would make it — and
-- every caller in planner.py, planner_board.py, regen.py and the target-exam
-- switch in api/study_os.py — pick one arbitrarily. That failure looks like
-- tasks vanishing, not like a duplicate. Until now only application code held
-- the invariant; study_plans carried just the NON-unique
-- idx_study_plans_user_status (user_id, status) from migration 017.
--
-- Not CONCURRENTLY, on purpose: migrations in this repo are applied as one
-- multi-statement batch per file (several wrap themselves in BEGIN/COMMIT),
-- and CREATE INDEX CONCURRENTLY cannot run inside a transaction block. The
-- build takes a lock that blocks writes to study_plans for its duration; the
-- table holds a handful of rows per user, so that is brief.
--
-- Mutates no row. If two active rows already exist for any user this
-- statement FAILS (23505, "could not create unique index") and creates
-- nothing — that is intended. The operator clears duplicates first
-- (OPS-DATA-PLAN-UNIQ-1); this migration never archives or deletes a plan to
-- make room. Find them with:
--
--   select user_id, count(*) from public.study_plans
--   where status = 'active' group by user_id having count(*) > 1;
--
-- Idempotent: IF NOT EXISTS makes a re-run a no-op. No data backfill.
-- No new table, so no RLS change.

CREATE UNIQUE INDEX IF NOT EXISTS uq_study_plans_one_active_per_user
  ON public.study_plans (user_id)
  WHERE status = 'active';

COMMENT ON INDEX public.uq_study_plans_one_active_per_user IS
  'DATA-PLAN-UNIQ-1: at most one active study plan per user. planner._active_plan reads with limit(1) and no ordering and depends on this.';
