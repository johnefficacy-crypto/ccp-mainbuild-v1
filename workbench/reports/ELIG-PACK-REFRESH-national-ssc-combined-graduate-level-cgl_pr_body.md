## Summary
ELIG-PACK-REFRESH, pack 6 of 7: `national-ssc-combined-graduate-level-cgl` 2026. The pack gains `nationality_set` and the Annexure-XV physical standards (D18) for eight Inspector and Sub-Inspector posts. Para 4 is resolved, and five reasons are corrected. No existing rule changed, and all 1,968 pre-existing golden entries are identical.

Stacked on johnefficacy-crypto/ccp-mainbuild-v1#1282. Each pack PR regenerates the same golden snapshot, so this branch is based on the previous one. Retarget it to `main` once the PRs below it merge.

## Problem / Gap Addressed
ELIG-PACK-1 left clauses as not modelled because the engine could not express them. ELIG-SCHEMA-2 (PR #1275) added D16–D29.

## Implemented in This PR
- [x] `nationality_set` `{allowed: [indian_citizen, nepal, bhutan, pio_migrated]}`, Para 4, p6. Tibetan refugees are not listed.
- [x] `physical_standard` (PST, never a knockout or a verdict), one row each for:
  - CBIC Inspector (Central Excise, Preventive Officer, Examiner) and CBN Inspector and Sub-Inspector;
  - CBI SI, NIA SI and NCB SI/JIO.

  ST height relaxation rows are included; for NCB they are limited to the listed states/UTs. Whatever a code cannot express is in `relaxations_text`.

  Rules 36 → 45; not modelled 10 → 9.
- [x] Corrected reasons for Para 5.2, Para 5.6-5.9 (D24 on existing rules), Para 8.1.2-8.1.3, Para 8.2.1 and Para 2 Note-II. Eyesight, physical tests and BRO stay out.
- [x] Golden profiles 9–14: nationality pass, fail and missing, plus physical below-standard, ST-row and advisory cases. Their verdicts are unchanged, as D18 requires.
- [x] `elig_schema_2_golden.json` is regenerated.

## Remaining Work / Intentionally Deferred
- **Operator re-import.** The rules on staging are verified, so the import must take the supersede path. The replaced rules stay drafts until the review step runs.
  1. `POST /api/admin/exam-eligibility/packs/stage` (`pack`, `pdf`, `manifest`, `server_text`)
  2. `GET /api/admin/exam-eligibility/packs/{import_id}` until `ready`
  3. `POST …/{import_id}/commit` with `{"supersede": true}`
  4. `POST …/{import_id}/review` with `{"status": "verified", "reason": "...", "mode": "two_person"}`
- The golden test checks only verdict status. The physical warning and advisory text were checked by hand (trial run), not asserted.
- graphify is not installed. Corpus shape is unchanged, so `corpus-readiness.md` was not regenerated.

## Files Changed
- `workbench/eligibility/packs/national-ssc-combined-graduate-level-cgl/2026.json`
- `workbench/eligibility/packs/national-ssc-combined-graduate-level-cgl/2026.report.md`
- `app/backend/tests/exam_eligibility/_pack_golden.py`
- `app/backend/tests/fixtures/elig_schema_2_golden.json`
- `workbench/reports/ELIG-PACK-REFRESH-national-ssc-combined-graduate-level-cgl_pr_body.md`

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
- `python -m app.exam_eligibility.packs.lint ../../workbench/eligibility/packs/national-ssc-combined-graduate-level-cgl/2026.json` → ok, 0 errors, 0 warnings
- Verdict comparison, base pack vs refreshed pack, for every pre-existing golden profile × open/completed cycle. Fields compared: summary bucket, cycle status, eligible-stream count, per-stream status and reasons, and the requirements verdict. Result: 1,968/1,968 identical.
- `python -m tests.exam_eligibility._golden_snapshot`
- `python -m pytest -q -p no:cacheprovider tests/exam_eligibility` → 894 passed, 8 skipped
- `PR_BODY_FILE=workbench/reports/ELIG-PACK-REFRESH-national-ssc-combined-graduate-level-cgl_pr_body.md node scripts/validate-pr-body.js`

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd96hQC8nmoiKmuvgBz8
