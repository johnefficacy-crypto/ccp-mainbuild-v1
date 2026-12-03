Title: test(exam-intel): CYC-1b allowlist the CYC-1 bulk cycle importer in the trust guard, with its gate pinned

## Summary

`main` @ 8501875 fails `test_TRUST_GUARD_no_auto_apply_path_exists`, because CYC-1 (PR #1238) added `app/exam_intelligence/cycle_bulk_import.py`, which writes `exam_cycles`. This PR adds that module to the guard's `_ALLOWED_MODULES`, with a comment stating the conditions under which it may write. It also adds four tests that pin those conditions, so the allowlist entry cannot silently cover a future auto-apply path. The importer's behaviour is unchanged (test-only PR).

## Problem / Gap Addressed

The trust guard is meant to catch any code path that auto-applies event data to the exam registry. CYC-1 is an operator-reviewed CSV import that promotes rows only through `review_exam_cycle` (locked decision CYC-PLAN), so it is a legitimate writer. Without an allowlist entry the guard is red on `main`; with an unconditional entry, a later change to the importer could add an auto-apply path that no test catches.

## Implemented in This PR

- [x] `_ALLOWED_MODULES` gains `exam_intelligence/cycle_bulk_import.py`. The comment lists the conditions: operator-only CSV import, promotion only via `review_exam_cycle` (reviewer ≠ author enforced by the RPC), and whole-file validation before any write.
- [x] `test_CYC1_PIN_never_writes_reviewer_status_verified_to_exam_cycles`:
  - no `.table("exam_cycles")` insert/update/upsert payload carries `reviewer_status='verified'`;
  - a computed `reviewer_status` is allowed only in `_rollback`;
  - no variable passed as a payload is given a `reviewer_status` key;
  - `_desired_state` never carries `reviewer_status`, and `apply_plan` strips the planned `reviewer_status` diff before patching;
  - the only RPC the module calls is `review_exam_cycle`.
- [x] `test_CYC1_PIN_whole_file_validated_before_any_write`: the first statement of `apply_plan` refuses a plan with any row error.
- [x] `test_CYC1_PIN_only_the_admin_route_imports_cycle_bulk_import`: the only app module importing it is `api/admin_exam_cycle_bulk_import.py`, with an explicit failure for any scraper, runner or gateway importer.
- [x] `test_CYC1_PIN_route_requires_cms_and_review_permissions`: the route carries `require_permission(exam_intelligence.cms)` and `require_permission(exam_intelligence.review)`. The existing `test_cycle_bulk_import.py::test_non_admin_or_partial_permission_is_403` covers behaviour: 403 for a plain user, a single-permission admin, or an anonymous caller.
- [x] Each pin was mutation-checked by injecting a violation into the source, confirming exactly that pin fails, then reverting. The four violations: a literal `"reviewer_status": "verified"` in the insert, `patch["reviewer_status"]`, a disabled whole-file gate, and an import from `app/scraping`.

## Remaining Work / Intentionally Deferred

- **Rollback restores review state by direct write.** `_rollback` (`cycle_bulk_import.py:702-708`) puts back a row's pre-run `reviewer_status`, which can be `'verified'`, through a direct table update rather than the RPC. It only restores a state the row already held before the run, so this PR allows it and pins it to `_rollback` alone.
- **Gate is permission-based, not role-based.** The route's gate is `require_permission(cms)` plus `require_permission(review)`, granted through server-set `app_metadata`, with `super_admin` bypassing. There is no `require_role("admin")`; this is the same gate as the already-allowlisted `api/admin_exam_intel_cms.py`.

## Files Changed

- `app/backend/tests/exam_intelligence/test_registry_actions.py`
- `workbench/reports/CYC-1b_pr_body.md` (this file)

## API Contracts Touched

None.

## UI States Covered

None (test-only).

## Accessibility Checklist

- [x] No UI change.

## E2E Impact

None.

## Manual Test Checklist

- [x] `pytest app/backend/tests/exam_intelligence/test_registry_actions.py`: 24 passed.
- [x] Each new pin was mutation-checked (see above).

## Commands Run

- `pytest tests/exam_intelligence/test_registry_actions.py`: 24 passed.
- `pytest` (all of `app/backend`, Python 3.12, this branch on main @ 8501875a): 8776 passed, 261 skipped, 0 failed.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd932QKhhX9SppTWPx1q
