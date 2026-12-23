# RLS-FIX-1 — learner writes via backend only; no anon writes (migration 359)

Reusable procedure. Record each execution as an evidence file and link it from
the `rls-fix-1` gate in `docs/operator-validation/registry.json`.

## What the migration does

- Drops the 26 learner write policies found by OPS-RLS-1 (2026-12-23) on 18
  tables. `profiles.profiles_update_own` is kept.
- Replaces six FOR ALL policies that were the table's only owner read with an
  owner SELECT policy (`aic_owner_select`, `aim_owner_select`,
  `pn_owner_select`, `fd_owner_select`, `fr_owner_select`,
  `lesson_progress_owner_select`).
- Revokes INSERT, UPDATE, DELETE and TRUNCATE from `anon` on every table in
  `public`, and from the default privileges for future tables.
- Enables RLS on any table in `public` that has it off. Production has none
  (OPS-RLS-1, Query 1), so this is a no-op there; a database built from the
  repo migrations has 87, which become service-role only as on production. A
  notice `rls-fix-1: enabled RLS on public.<table>` on production is
  unexpected: record it in the evidence file.
- Ends with a self-check that raises, and so rolls everything back, if a
  dropped policy remains, a table in `public` has RLS off, or `anon` still
  holds a write grant.

## Steps

1. Open `app/supabase/migrations/359_rls_fix_1_backend_only_writes.sql`, paste
   it whole into the Supabase SQL editor and run it.
   - Expected: success, with the notice `rls-fix-1 self-check: passed`.
   - `anon still holds write grants on: ...` means those relations were granted
     by a role the editor cannot revoke for. Nothing was changed. Record the
     list and stop.
   - A notice `default privileges of role supabase_admin not changed` is
     expected on hosted Supabase and is not a failure.
2. Paste `app/supabase/tests/regression_359_rls_fix_1.sql` into the SQL editor
   and run it.
   - Expected: no error. The notices are `PASS 1a`, `1b`, `1c`, `2a`, `2b`,
     `2c`, `3a`, `3b`. The editor shows the result of the last statement only,
     so a clean run reads "Success. No rows returned"; any failed check raises
     an exception that names it. It ends in ROLLBACK and writes nothing.
3. Smoke-test on production as a signed-in learner:
   - AI chat: send a message and get a reply; the conversation list reloads.
   - Track a recruitment, then untrack it.
   - Review a flashcard.
   - Change a notification setting, reload, and see it kept.
4. Record the migration notice, the regression result and the four smoke
   results in one evidence file.

## Rollback

The migration is one transaction: a failed self-check leaves the database
unchanged. To reverse an applied migration, write a new forward migration that
recreates the specific policy or grant; do not edit 359.

## Follow-up (not part of this gate)

The snapshot tables `_pre_final_import_exam_org_snapshot_20260604` and
`_pre_final_import_upsc_seed_cycles_20260604` are still in `public`. The anon
revoke covers them. Dropping them is John's call.
