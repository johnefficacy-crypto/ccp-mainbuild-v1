## Summary
ELIG-PACK-REFRESH, pack 5 of 7: `pfrda-grade-a` 2026. The pack gains `nationality_set` (Indian citizens only). One not-modelled entry is resolved, and five get a corrected reason. No existing rule changed, and all 240 pre-existing golden entries are identical.

Stacked on johnefficacy-crypto/ccp-mainbuild-v1#1280. Each pack PR regenerates the same golden snapshot, so this branch is based on the previous one. Retarget it to `main` once the PRs below it merge.

## Problem / Gap Addressed
ELIG-PACK-1 left clauses as not modelled because the engine could not express them. ELIG-SCHEMA-2 (PR #1275) added D16–D29.

## Implemented in This PR
- [x] `nationality_set` `{allowed: [indian_citizen]}`, Recruitment notice (p.1). Rules 30 → 31; not modelled 10 → 9.
- [x] New reasons for General / Research * (D27), Research (D28), Official Language (D28/D17) and Age Limit e. (D24). Each needs a field on an existing rule.
- [x] PwBD note b. gets a new reason. It names all five RPwD categories, so `pwbd_suitability` would narrow nothing.
- [x] Golden profiles 9–10 (fail, missing); the report gets a "Refresh (D16–D29)" section.
- [x] `elig_schema_2_golden.json` is regenerated.

## Remaining Work / Intentionally Deferred
- **Operator re-import.** The rules on staging are verified, so the import must take the supersede path. The replaced rules stay drafts until the review step runs.
  1. `POST /api/admin/exam-eligibility/packs/stage` (`pack`, `pdf`, `manifest`, `server_text`)
  2. `GET /api/admin/exam-eligibility/packs/{import_id}` until `ready`
  3. `POST …/{import_id}/commit` with `{"supersede": true}`
  4. `POST …/{import_id}/review` with `{"status": "verified", "reason": "...", "mode": "two_person"}`

- graphify is not installed. Corpus shape is unchanged, so `corpus-readiness.md` was not regenerated.

## Files Changed
- `workbench/eligibility/packs/pfrda-grade-a/2026.json`
- `workbench/eligibility/packs/pfrda-grade-a/2026.report.md`
- `app/backend/tests/exam_eligibility/_pack_golden.py`
- `app/backend/tests/fixtures/elig_schema_2_golden.json`
- `workbench/reports/ELIG-PACK-REFRESH-pfrda-grade-a_pr_body.md`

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
- `python -m app.exam_eligibility.packs.lint ../../workbench/eligibility/packs/pfrda-grade-a/2026.json` → ok, 0 errors (expected `stream_unverified` warnings)
- Verdict comparison, base pack vs refreshed pack, for every pre-existing golden profile × open/completed cycle. Fields compared: summary bucket, cycle status, eligible-stream count, per-stream status and reasons, and the requirements verdict. Result: 240/240 identical.
- `python -m tests.exam_eligibility._golden_snapshot`
- `python -m pytest -q -p no:cacheprovider tests/exam_eligibility` → 882 passed, 8 skipped
- `PR_BODY_FILE=workbench/reports/ELIG-PACK-REFRESH-pfrda-grade-a_pr_body.md node scripts/validate-pr-body.js`

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd96hQC8nmoiKmuvgBz8
