<!-- PR title: fix(security): SEC-FIX-1b — drop the client-readable read policies on mock_question_bank and mock_question_options -->

## Summary
- Adds migration `316_sec_fix_1b_mock_question_read_policies.sql`, which drops `mock_question_bank_read_reviewed` and `mock_question_options_read`, then self-checks that no client-readable policy remains on either table.
- Adds a static test that stops migrations from re-opening `mock_question_bank`, `mock_question_options` or the 11 SEC-FIX-1 tables to a client role.
- `mock_question_bank`: production was contained by hand on 2026-12-03 (SEC-CONTAIN-1). This PR codifies that drop.
- `mock_question_options`: **production had no exposure.** The fix is for fresh-environment drift (see below).

**Apply ordering: 316 is applied after 314 (ELIG-FIX-0) and 315 (ELIG-1), which are reserved by in-flight work. Do not apply or renumber it ahead of them. Production is already contained in the meantime.**

## Problem / Gap Addressed
- **Production regression (`mock_question_bank`).** Migration 311 (S4) dropped `mock_question_bank_read_verified` so the anon key cannot read the question corpus. Migration 313, applied in the same production push (308–313), created `mock_question_bank_read_reviewed FOR SELECT` with no `TO` clause. A role-less policy applies to role `PUBLIC`, so anon could read every verified/live row, `correct_option_id` included.
- **Fresh-environment drift (`mock_question_options`).** Migration 135 creates `mock_question_options_read FOR SELECT USING (true)` with no `TO` clause and no later migration drops it. The table carries `is_correct`. Production does **not** have this policy (operator check, 2026-12-03: RLS is on and no client policy remains on `mock_question_options`), but every database built from the migrations directory (fresh, CI, local) does. 316 brings those in line with production; on production this part is a no-op.
- `workbench/sql/SEC-FIX-1_verify.sql` Query 3 checked only the old bank policy name, so it still passed with the 313 regression in place.
- No client path needs either policy: the frontend uses Supabase for auth only, the backend reads on the service role, and `get_supabase_public()` has no callers in `app/backend/app`.

## Implemented in This PR
- [x] Migration 316: one transaction, each drop guarded on `to_regclass` for its own table, idempotent `DROP POLICY IF EXISTS`; RLS stays enabled on both tables; no grant changes.
- [x] 316 self-check raises and lists offenders if any `SELECT`/`ALL` policy with `public`/`anon`/`authenticated` in its roles remains on `mock_question_bank` (other than `mock_question_bank_admin_all`) or on `mock_question_options` (no exemption).
- [x] Static test: fails on a `CREATE POLICY` with no `TO` clause, or naming `anon`/`authenticated`/`public`, for any command. `mock_question_bank` and the 11 tables are scanned in migrations above 311; `mock_question_options` is scanned in every migration, because nothing at or below 311 closes it.
- [x] Two exemptions, each for one exact file name and one exact policy name, and each honoured only while 316 is present and still contains the matching drop: `313 / mock_question_bank_read_reviewed` and `135 / mock_question_options_read`.
- [x] `SEC-FIX-1_verify.sql` Query 3 covers both tables by effect, same single-row `(check_name, pass, detail)` shape. `check_name` is now `mock_question_tables_no_client_read_policy`. Query 6 also lists `mock_question_options`.
- [x] Pointer from 313 and 135 to 316 recorded in the test module docstring. Neither landed migration is edited.

## Remaining Work / Intentionally Deferred
- **Operator:** apply 316 after 314/315, then run `SEC-FIX-1_verify.sql` Query 3. Not validated on any live database by this PR.
- `mock_question_bank_admin_all` is also role-less; it is gated on a service_role/admin JWT claim. Re-scoping belongs with SEC-FIX-2 (`is_admin()` work).
- `graphify update .` was not run (graphify is not installed in the authoring environment).
- No corpus-shape change, so `docs/status/corpus-readiness.md` is not regenerated.

### Known limits
- **Strict `TO authenticated` rejection.** The static scan rejects any policy that names `authenticated` on the scanned tables, including an owner-only read such as 311's `crv_owner_select`. A future migration that needs one must add a named exemption to the test.
- **`EXECUTE format` blind spot.** The scan reads literal `CREATE POLICY` statements. A policy built with `EXECUTE format(... %I ...)` on a computed table name is not seen. The 316 self-check and verify Query 3 catch it at apply time for the two mock question tables only.

## Files Changed
| File | Reason |
|---|---|
| `app/supabase/migrations/316_sec_fix_1b_mock_question_read_policies.sql` | Drop the bank policy 313 re-created and the options policy 135 created; self-check on both tables |
| `app/backend/tests/test_sec_fix_1_migration.py` | Static scan, 316 content pins, verify-SQL pin, pointers from 313 and 135 to 316 |
| `workbench/sql/SEC-FIX-1_verify.sql` | Query 3 checks both tables by effect, not by policy name |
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
- Flows affected: **None** (the frontend never reads either table through Supabase).
- `data-testid`s added/changed: **None**.

## Click-through verification
N/A — migration / tooling only. Apply the `click-through-na` label.

## Manual Test Checklist
Scratch Postgres 16, stub `anon`/`authenticated`/`service_role` roles, stub tables, then the real 135 statements (RLS enable for both tables, lines 143–144, and the policy block, lines 153–165):
- [x] After the 135 block: `mock_question_bank_read_reviewed | SELECT | {public}` and `mock_question_options_read | SELECT | {public}`.
- [x] 316 run 1 drops both; self-check passes; no policies remain; `relrowsecurity = t` on both tables.
- [x] 316 run 2 is a no-op (both drops report `does not exist, skipping`; self-check passes).
- [x] Self-check negative: with a stray `FOR ALL TO authenticated` policy on `mock_question_options`, 316 aborts with `client-readable policies remain on the mock question tables: mock_question_options.stray (ALL -> {authenticated})`.
- [x] Both tables absent: 316 is a clean no-op.
- [x] Earlier run on the first commit: the real 313 followed by 316 twice, same result for the bank policy.
- [x] Static test, in CI on `tmp_path` copies of the real files: `test_scan_fails_on_313_when_316_is_absent` / `test_scan_passes_on_313_when_316_is_present`, `test_scan_fails_on_135_when_316_is_absent` / `test_scan_passes_on_135_when_316_is_present`, plus `test_scan_fails_on_135_when_316_no_longer_drops_the_options_policy` and `test_135_exemption_is_one_policy_in_one_file`.
- [ ] Operator: apply 316 to production after 314/315 and run verify Query 3.

## Commands Run
```bash
pytest -q tests/test_sec_fix_1_migration.py
# ✅ 81 passed

pytest -q   # in app/backend, Python 3.13 venv
# ⚠️ 8806 passed, 261 skipped, 1 failed
#    The failure is tests/exam_intelligence/test_registry_actions.py::test_TRUST_GUARD_no_auto_apply_path_exists
#    (cycle_bulk_import.py writes to exam_cycles). It fails identically on the base commit without this PR.

psql -f 135_rls_enable.sql -f 135_policy_block.sql && psql -f 316.sql && psql -f 316.sql   # scratch Postgres 16
# ✅ run 1 drops both policies, run 2 is a no-op, self-check passes both times

grep -rnE "supabase\s*\.\s*[a-zA-Z]+" app/frontend/src
# ✅ only supabase.auth (20) and the supabase.js import

grep -rn "get_supabase_public" app/backend
# ✅ definition + tests/test_supabase_client_singleton.py only
```

## Screenshots / Screen Recordings
- N/A — no visible UI change.
