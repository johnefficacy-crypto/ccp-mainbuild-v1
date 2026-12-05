## Summary
ELIG-PACK-REFRESH, pack 4 of 7: `sebi-grade-a` 2025. The pack gains `nationality_set` (Indian citizens only) and per-stream `pwbd_suitability` from Section VI.II. Two not-modelled entries are resolved, and four get a corrected reason. No existing rule changed, and all 432 pre-existing golden entries are identical.

Stacked on johnefficacy-crypto/ccp-mainbuild-v1#1279. Each pack PR regenerates the same golden snapshot, so this branch is based on the previous one. Retarget it to `main` once the PRs below it merge.

## Problem / Gap Addressed
ELIG-PACK-1 left clauses as not modelled because the engine could not express them. ELIG-SCHEMA-2 (PR #1275) added D16–D29.

## Implemented in This PR
- [x] `nationality_set` `{allowed: [indian_citizen]}`, Para I, p1.
- [x] `pwbd_suitability`, 7 rows:
  - General, Legal, IT, Research and Official Language: `a, b, OA, OL, BL, CP, LC, DW, AAV, d, e`;
  - Electrical and Civil: `LV, HH, OA, OL, BL, CP, LC, DW, AAV, d, e`.

  Rules 37 → 45; not modelled 10 → 8.
- [x] New reasons for four entries that need fields on existing rules: Qualification tables * (D27), Research (D28), Official Language (D28/D17) and Age Limit e. (D24).
- [x] Golden profiles 10–16 cover pass, fail and missing, including a partial category letter. Pre-existing PwBD profiles 8 and 9 now carry `pwd_type` OL; their verdicts are unchanged.
- [x] `elig_schema_2_golden.json` is regenerated.

## Remaining Work / Intentionally Deferred
- **Operator re-import.** The rules on staging are verified, so the import must take the supersede path. The replaced rules stay drafts until the review step runs.
  1. `POST /api/admin/exam-eligibility/packs/stage` (`pack`, `pdf`, `manifest`, `server_text`)
  2. `GET /api/admin/exam-eligibility/packs/{import_id}` until `ready`
  3. `POST …/{import_id}/commit` with `{"supersede": true}`
  4. `POST …/{import_id}/review` with `{"status": "verified", "reason": "...", "mode": "two_person"}`
- **Vocabulary gap.** Muscular dystrophy has no PwBD code, so applicants with it see the relaxation as "to check". Engineering's limit on multiple disabilities (must include LV or HH) is not checked.
- graphify is not installed. Corpus shape is unchanged, so `corpus-readiness.md` was not regenerated.

## Files Changed
- `workbench/eligibility/packs/sebi-grade-a/2025.json`
- `workbench/eligibility/packs/sebi-grade-a/2025.report.md`
- `app/backend/tests/exam_eligibility/_pack_golden.py`
- `app/backend/tests/fixtures/elig_schema_2_golden.json`
- `workbench/reports/ELIG-PACK-REFRESH-sebi-grade-a_pr_body.md`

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
- `python -m app.exam_eligibility.packs.lint ../../workbench/eligibility/packs/sebi-grade-a/2025.json` → ok, 0 errors (expected `stream_unverified` warnings)
- Verdict comparison, base pack vs refreshed pack, for every pre-existing golden profile × open/completed cycle. Fields compared: summary bucket, cycle status, eligible-stream count, per-stream status and reasons, and the requirements verdict. Result: 432/432 identical.
- `python -m tests.exam_eligibility._golden_snapshot`
- `python -m pytest -q -p no:cacheprovider tests/exam_eligibility` → 878 passed, 8 skipped
- `PR_BODY_FILE=workbench/reports/ELIG-PACK-REFRESH-sebi-grade-a_pr_body.md node scripts/validate-pr-body.js`

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd96hQC8nmoiKmuvgBz8
