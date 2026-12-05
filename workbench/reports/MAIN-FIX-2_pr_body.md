## Summary
Fixes the red `backend` check on `main`: `tests/exam_eligibility/test_elig_ui_1_requirements.py::test_every_pack_and_every_report_profile_is_covered` fails with `AssertionError: national-nabard-grade-a/2025` (the report has profile 10, the golden table does not). This PR adds the missing golden profile. It is test-only.

## Problem / Gap Addressed
The two PRs merged in an order that left them out of step:
- ELIG-PACK-3 (johnefficacy-crypto/ccp-mainbuild-v1#1264) added test profile #10 to the NABARD 2025 pack report: PwBD-General, DOB 1995-01-01, M.A. Applied Economics 52%, `rdbs-economics`, expected `eligible` at 50%.
- ELIG-UI-1 (johnefficacy-crypto/ccp-mainbuild-v1#1265) brought the golden-profile table, which was written before that profile existed.

Each PR was green on its own. Together they fail on `main`. The failure also blocks johnefficacy-crypto/ccp-mainbuild-v1#1272.

## Implemented in This PR
- [x] Golden profile NABARD #10 is added to `tests/exam_eligibility/_pack_golden.py`, with the report's values: stream `rdbs-economics`, `eligible`, required 50.00%.
- [x] The evaluator and requirements endpoint already return `eligible` and a 50.00% path for it. No assertion was changed, and no other golden profile was touched.

## Remaining Work / Intentionally Deferred
None.

## Files Changed
- `app/backend/tests/exam_eligibility/_pack_golden.py`
- `workbench/reports/MAIN-FIX-2_pr_body.md`

## API Contracts Touched
None.

## UI States Covered
None (test-only).

## Accessibility Checklist
- [x] No UI change.

## E2E Impact
None.

## Manual Test Checklist
- [ ] The `backend` check on this PR is green.

## Commands Run
- On `origin/main` before the fix: `python -m pytest -q -p no:cacheprovider tests/exam_eligibility/test_elig_ui_1_requirements.py` → 1 failed (`national-nabard-grade-a/2025`), 162 passed.
- After the fix: `python -m pytest -q -p no:cacheprovider tests/exam_eligibility` → 604 passed, 8 skipped.
- With ELIG-FIX-2 (johnefficacy-crypto/ccp-mainbuild-v1#1272) also merged: `tests/exam_eligibility` → 615 passed, 8 skipped.
- `PR_BODY_FILE=workbench/reports/MAIN-FIX-2_pr_body.md node scripts/validate-pr-body.js`

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd96hQC8nmoiKmuvgBz8
