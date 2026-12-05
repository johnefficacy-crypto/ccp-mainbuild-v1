## Summary
This fixes the red `main` backend check, `tests/study_os/test_writing_schema_integration.py::test_effective_view_isolation`. It is a test-isolation fix: no assertion was loosened and no migration was added.

## Problem / Gap Addressed
The failing check is the `service_role` count at line 197:
```
E       AssertionError: assert ['0'] == ['2']
tests/study_os/test_writing_schema_integration.py:197: AssertionError
```
The `authenticated` and `anon` checks never ran.

**Root cause.** Postgres roles are shared by the whole cluster, and every Postgres-backed suite in CI runs on one server. PR johnefficacy-crypto/ccp-mainbuild-v1#1261 (EI-VC-2, merge commit `cf5c20a`, migration 319) added `tests/exam_intelligence/test_ei_vc_2_migration_integration.py`.
- That test runs before the writing suite in collection order.
- It creates `anon`, `authenticated` and `service_role` as plain roles. They have no `BYPASSRLS` and no `LOGIN`.
- The writing suite's `CREATE ROLE service_role LOGIN BYPASSRLS ... EXCEPTION WHEN duplicate_object` then keeps the wrongly shaped role.
- `user_topic_mastery_evidence` has RLS on and no policy, and the view `effective_user_topic_mastery_evidence` is `security_invoker`. So `service_role` saw 0 rows.

`1703c83`, the main run just before `cf5c20a`, was green.

**Not a grant or RLS regression.** Migrations 317–319 grant only function `EXECUTE` and `eligibility_pack_imports` access to `service_role`. They do not touch this view or its base table. The revoke and grants from `205` still hold.

## Implemented in This PR
- [x] `test_ei_vc_2_migration_integration.py` creates its roles with production attributes:
  - `service_role LOGIN BYPASSRLS`;
  - `authenticated LOGIN`;
  - `anon LOGIN`.
- [x] `test_writing_schema_integration.py` bootstrap sets the attributes it depends on, whoever created the role first:
  - `ALTER ROLE service_role WITH LOGIN BYPASSRLS`;
  - `authenticated` / `anon` set to `LOGIN NOBYPASSRLS`.

  This also rules out a false pass from a role that bypasses RLS.
- [x] New test `test_runtime_roles_are_production_shaped` asserts the role shape before the isolation checks.
- [x] New regression guard `tests/test_pg_role_bootstrap_contract.py`: any test that creates `service_role` without `BYPASSRLS` fails.

## Remaining Work / Intentionally Deferred
- Other suites still use create-if-missing for `service_role` (always `BYPASSRLS`). They are safe now that no suite creates a wrongly shaped role, and the contract test keeps it that way.
- graphify is not installed in this environment, so `graphify update .` was not run.

## Files Changed
- `app/backend/tests/exam_intelligence/test_ei_vc_2_migration_integration.py`
- `app/backend/tests/study_os/test_writing_schema_integration.py`
- `app/backend/tests/test_pg_role_bootstrap_contract.py` (new)
- `workbench/reports/MAIN-FIX-1_pr_body.md`

## API Contracts Touched
None.

## UI States Covered
None (test-only).

## Accessibility Checklist
- [x] No UI change.

## E2E Impact
None.

## Manual Test Checklist
- [ ] The Backend check on this PR is green.

## Commands Run
- Reproduced on a fresh PG16 cluster before the fix. Running the EI-VC-2 test, then the writing test: 1 failed (`assert ['0'] == ['2']`), 37 passed. Afterwards the roles were `service_role|bypassrls=f|login=f`.
- After the fix, on a fresh cluster: `EWP_PG_DSN=… pytest tests/exam_intelligence/test_ei_vc_2_migration_integration.py tests/study_os/test_writing_schema_integration.py tests/test_pg_role_bootstrap_contract.py` → 40 passed.
- `EWP_PG_DSN=… python -m pytest -q -p no:cacheprovider tests` (backend, full, fresh cluster) → 9632 passed, 11 skipped.
- `PR_BODY_FILE=workbench/reports/MAIN-FIX-1_pr_body.md node scripts/validate-pr-body.js`

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd96hQC8nmoiKmuvgBz8
