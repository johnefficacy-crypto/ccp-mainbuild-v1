<!-- PR title: fix(security): SEC-FIX-1b — drop the anon-readable mock_question_bank policy re-created by migration 313 -->

## Summary
- Adds migration `316_sec_fix_1b_drop_mqb_public_read.sql`, which drops `mock_question_bank_read_reviewed` and self-checks that no client-readable policy remains on `public.mock_question_bank`.
- Adds a static test that stops any migration above 311 from re-opening `mock_question_bank` or the 11 SEC-FIX-1 tables to a client role.
- Production was contained by hand on 2026-12-03 (SEC-CONTAIN-1). This PR codifies that drop.

**Apply ordering: 316 is applied after 314 (ELIG-FIX-0) and 315 (ELIG-1), which are reserved by in-flight work. Do not apply or renumber it ahead of them. Production is already contained in the meantime.**

## Problem / Gap Addressed
- Migration 311 (S4) dropped `mock_question_bank_read_verified` so the anon key cannot read the question corpus.
- Migration 313, applied in the same production push (308–313), created `mock_question_bank_read_reviewed FOR SELECT` with no `TO` clause. A role-less policy applies to role `PUBLIC`, so anon could read every verified/live row, `correct_option_id` included.
- `workbench/sql/SEC-FIX-1_verify.sql` Query 3 checked only the old policy name, so it still passed with the regression in place.
- No client path needs the policy: the frontend uses Supabase for auth only, the backend reads on the service role, and `get_supabase_public()` has no callers in `app/backend/app`.

## Implemented in This PR
- [x] Migration 316: one transaction, `to_regclass`-guarded, idempotent `DROP POLICY IF EXISTS`; RLS stays enabled; self-check raises and lists offenders if any policy other than `mock_question_bank_admin_all` gives `public`/`anon`/`authenticated` a `SELECT` or `ALL` on the table.
- [x] Static test over every migration numbered above 311: fails on a `CREATE POLICY` on any of the 12 tables that has no `TO` clause or names `anon`/`authenticated`/`public`, for any command. 313 is exempt by exact file name, and only while 316 is present and still drops the policy.
- [x] `SEC-FIX-1_verify.sql` Query 3 now checks by effect (any non-admin `SELECT`/`ALL` policy reachable by a client role), same single-row `(check_name, pass, detail)` shape. `check_name` is now `mock_question_bank_no_client_read_policy`.
- [x] Pointer from 313 to 316 recorded in the test module docstring. 313 has no companion test or doc, and 313 itself is not edited.

## Remaining Work / Intentionally Deferred
- **Operator:** apply 316 after 314/315, then run `SEC-FIX-1_verify.sql` Query 3. Not validated on any live database by this PR.
- **Reported, not fixed (out of scope):** `mock_question_options_read` (migration 135) is `FOR SELECT USING (true)` with no `TO` clause and is never dropped in this directory. `mock_question_options` carries `is_correct`, so if the policy exists in production the answer key is anon-readable through that table. Needs a production check and its own fix.
- `mock_question_bank_admin_all` is also role-less; it is gated on a service_role/admin JWT claim. Re-scoping belongs with SEC-FIX-2 (`is_admin()` work).
- The static scan reads literal `CREATE POLICY` statements. A policy built with `EXECUTE format(... %I ...)` on a computed table name is not seen.
- The scan is strict by design: it also rejects an owner-only `TO authenticated` read on the 11 tables. A future migration that needs one must add a named exemption.
- `graphify update .` was not run (graphify is not installed in the authoring environment).
- No corpus-shape change, so `docs/status/corpus-readiness.md` is not regenerated.

## Files Changed
| File | Reason |
|---|---|
| `app/supabase/migrations/316_sec_fix_1b_drop_mqb_public_read.sql` | Drop the policy 313 re-created; self-check |
| `app/backend/tests/test_sec_fix_1_migration.py` | Static scan above 311, 316 content pins, verify-SQL pin, pointer from 313 to 316 |
| `workbench/sql/SEC-FIX-1_verify.sql` | Query 3 checks by effect, not by policy name |
| `workbench/reports/SEC-FIX-1b_pr_body.md` | This PR body |

## API Contracts Touched
- Endpoints added/changed/removed: **None**.
- Request/response payload impacts: **None**.

## UI States Covered
- Loading state: N/A (no UI change)
- Empty state: N/A
- Error state: N/A
- Success feedback state: N/A

## Accessibility Checklist
- [x] N/A — no UI change

## E2E Impact
- [x] I checked whether this change affects the critical E2E flows in `app/frontend/e2e/`.
- Flows affected: **None** (the frontend never reads `mock_question_bank` through Supabase).
- `data-testid`s added/changed: **None**.

## Click-through verification
N/A — migration / tooling only. Apply the `click-through-na` label.

## Manual Test Checklist
- [x] Scratch Postgres 16 (stub `anon`/`authenticated`/`service_role` roles, stub table, real 313 then 316): after 313 the table has `mock_question_bank_read_reviewed | SELECT | {public}`; 316 run 1 drops it and the self-check passes; RLS still enabled.
- [x] 316 run 2 is a no-op (`policy ... does not exist, skipping`, self-check passes, policies unchanged).
- [x] Self-check negative: with a stray `FOR SELECT TO authenticated` policy, 316 aborts with `client-readable policies remain on mock_question_bank: mock_question_bank.stray_read (SELECT -> {authenticated})`.
- [x] Table absent: 316 is a clean no-op.
- [x] Static test fails with 316 absent: with 316 moved out of `app/supabase/migrations/`, the scan returns `313_enforce_mock_question_bank_rls_gate.sql: mock_question_bank_read_reviewed on mock_question_bank has no TO clause (role PUBLIC)`; with 316 back it returns nothing. The same proof runs in CI as `test_scan_fails_on_313_when_316_is_absent` / `test_scan_passes_on_313_when_316_is_present` (scratch copies in `tmp_path`).
- [ ] Operator: apply 316 to production after 314/315 and run verify Query 3.

## Commands Run
```bash
# ✅ pytest -q tests/test_sec_fix_1_migration.py            -> 72 passed
# ⚠️ pytest -q (app/backend, Python 3.13 venv)               -> 8797 passed, 261 skipped, 1 failed
#    The failure is tests/exam_intelligence/test_registry_actions.py::test_TRUST_GUARD_no_auto_apply_path_exists
#    (cycle_bulk_import.py writes to exam_cycles). It fails identically with this PR's changes stashed.
# ✅ psql -f 313_*.sql; psql -f 316_*.sql (twice) on a scratch Postgres 16 cluster
# ✅ grep -rnE "supabase\s*\.\s*[a-zA-Z]+" app/frontend/src  -> only supabase.auth (20) and the supabase.js import
# ✅ grep -rn "get_supabase_public" app/backend              -> definition + tests/test_supabase_client_singleton.py only
```

## Screenshots / Screen Recordings
- N/A — no visible UI change.
