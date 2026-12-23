# DB-TIDY-1 — Supabase advisor clean-up before launch (migration 361)

Reusable procedure. Record each execution as an evidence file and link it from
the `db-tidy-1` gate in `docs/operator-validation/registry.json`.

## What the migration does

- Drops the six learner write policies RLS-FIX-1 missed: `_owner_insert` and
  `_owner_update` on `study_nudge_dismissals`, `user_study_plan_preferences`
  and `user_topic_error_patterns`. The `_owner_select` policy of each stays.
  Every writer already uses the service role.
- Drops seven duplicate indexes: `community_resources_status_idx`,
  `idx_evidence_document_id`, `idx_evidence_field_name`,
  `idx_evidence_reviewer_status`, `idx_evidence_scrape_queue_id`,
  `idx_field_evidence_queue`, `profiles_id_idx`. The twin of each stays;
  `profiles_pkey` is never touched.
- Revokes EXECUTE from `PUBLIC`, `anon` and `authenticated` on every SECURITY
  DEFINER trigger function in `public` (the seven the advisor named, and any
  other). Triggers keep firing. `is_admin(uuid)` is untouched.
- Creates up to 33 indexes on unindexed foreign keys of learner hot-path
  tables, only where no index already leads with the column(s). One notice
  `db-tidy-1: created N foreign-key indexes` reports the count.
- Ends with a self-check that raises, and so rolls everything back, if a
  dropped policy remains, `profiles_pkey` is missing, or `anon` can execute a
  SECURITY DEFINER trigger function in `public`.

## Steps

1. Before applying, open Supabase → Advisors → Security and Performance and
   note the count of each finding type.
2. Open `app/supabase/migrations/361_db_tidy_1_advisor_cleanup.sql`, paste it
   whole into the SQL editor and run it.
   - Expected: success, with the notice `db-tidy-1 self-check: passed` and
     `created 33 foreign-key indexes` (fewer only if an index was added since
     2026-12-24; record the number).
   - A `skipped ...` notice on production is unexpected: record it.
3. Re-run Advisors → Security and Performance and note the counts again.
   Expected: no write-policy finding on the three tables, no duplicate-index
   finding, no finding that a trigger function is executable by `anon` or
   `authenticated`, and 33 fewer unindexed-foreign-key findings.
4. Smoke-test on production as a signed-in learner:
   - Study home: dismiss a nudge, reload, it stays dismissed.
   - Study plan: change a plan preference, reload, it is kept.
   - Finish a short mock; the results page loads.
   - Profile: edit the display name and save.
5. Record the notices, both advisor counts and the four smoke results in one
   evidence file.

## Rollback

The migration is one transaction: a failed self-check leaves the database
unchanged. To reverse an applied migration, write a new forward migration that
recreates the specific policy, index or grant; do not edit 361.
