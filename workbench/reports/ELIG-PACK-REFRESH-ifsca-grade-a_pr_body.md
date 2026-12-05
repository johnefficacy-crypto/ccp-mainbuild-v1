## Summary
ELIG-PACK-REFRESH, pack 3 of 7: `ifsca-grade-a` 2025. The pack gains `nationality_set` (Indian citizens only). One not-modelled entry is resolved, and three get a corrected reason. No existing rule changed, and all 240 pre-existing golden entries are identical.

Replaces johnefficacy-crypto/ccp-mainbuild-v1#1279. That PR merged into the NABARD branch after the NABARD branch had already merged, so it never reached `main`. This branch is the same commit, cherry-picked onto `main`.

## Problem / Gap Addressed
ELIG-PACK-1 left clauses as not modelled because the engine could not express them. ELIG-SCHEMA-2 (PR #1275) added D16–D29.

## Implemented in This PR
- [x] `nationality_set` `{allowed: [indian_citizen]}`, Para I.2, p1. Rules 29 → 30; not modelled 11 → 10.
- [x] New reasons for Para I.5 (v) (D25), Para I.8 (vi) (D24) and Para I.7 Note IV (iv) (D29). Each could be expressed only by adding a field to an existing verified rule. A second `application_limit` row would share the first row's identity.
- [x] The report gets a "Refresh (D16–D29)" section and test profiles 11–12 (fail, missing). Pass is every pre-existing profile, whose legacy nationality is "Indian".
- [x] `elig_schema_2_golden.json` is regenerated.

## Remaining Work / Intentionally Deferred
- **Operator re-import.** The rules on staging are verified, so the import must take the supersede path. The replaced rules stay drafts until the review step runs.
  1. `POST /api/admin/exam-eligibility/packs/stage` (`pack`, `pdf`, `manifest`, `server_text`)
  2. `GET /api/admin/exam-eligibility/packs/{import_id}` until `ready`
  3. `POST …/{import_id}/commit` with `{"supersede": true}`
  4. `POST …/{import_id}/review` with `{"status": "verified", "reason": "...", "mode": "two_person"}`

- graphify is not installed. Corpus shape is unchanged, so `corpus-readiness.md` was not regenerated.

## Files Changed
- `workbench/eligibility/packs/ifsca-grade-a/2025.json`
- `workbench/eligibility/packs/ifsca-grade-a/2025.report.md`
- `app/backend/tests/exam_eligibility/_pack_golden.py`
- `app/backend/tests/fixtures/elig_schema_2_golden.json`
- `workbench/reports/ELIG-PACK-REFRESH-ifsca-grade-a_pr_body.md`

## API Contracts Touched
None. Pack data only.

## UI States Covered
None. There is no frontend change.

## Accessibility Checklist
- [x] No UI change in this PR.

## E2E Impact
None.

## Manual Test Checklist
- [ ] Stage, commit with supersede and review the pack on staging.

## Commands Run
- `python -m app.exam_eligibility.packs.lint ../../workbench/eligibility/packs/ifsca-grade-a/2025.json` → ok, 0 errors (expected `stream_unverified` warnings)
- Verdict comparison, base pack vs refreshed pack, for every pre-existing golden profile × open/completed cycle. Fields compared: summary bucket, cycle status, eligible-stream count, per-stream status and reasons, and the requirements verdict. Result: 240/240 identical.
- `python -m tests.exam_eligibility._golden_snapshot`
- `python -m pytest -q -p no:cacheprovider tests/exam_eligibility` → 864 passed, 8 skipped
- `PR_BODY_FILE=workbench/reports/ELIG-PACK-REFRESH-ifsca-grade-a_pr_body.md node scripts/validate-pr-body.js`

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd96hQC8nmoiKmuvgBz8
