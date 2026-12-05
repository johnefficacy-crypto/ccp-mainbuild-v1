## Summary
ELIG-PACK-REFRESH, pack 7 of 7: `upsc-cse` 2026. The pack gains `nationality_set` with the wider "other services" set; the IAS/IFS/IPS citizenship limit is in the explainer. One not-modelled entry is resolved, and two get a corrected reason. No existing rule changed, and all 72 pre-existing golden entries are identical.

Stacked on johnefficacy-crypto/ccp-mainbuild-v1#1283. Each pack PR regenerates the same golden snapshot, so this branch is based on the previous one. Retarget it to `main` once the PRs below it merge.

## Problem / Gap Addressed
ELIG-PACK-1 left clauses as not modelled because the engine could not express them. ELIG-SCHEMA-2 (PR #1275) added D16–D29.

## Implemented in This PR
- [x] `nationality_set`, Para 3(I), p12: `indian_citizen`, `nepal`, `bhutan`, `tibetan_refugee_pre_1962`, `pio_migrated`. CSE has no per-service stream, so the citizenship-only rule for IAS/IFS/IPS is stated in the explainer. Rules 22 → 23; not modelled 8 → 7.
- [x] Corrected reasons: Para 3(II)(2) Note-III (D24 on existing rules) and Para 3(VI) (`medical_standard` has no stream to attach to).
- [x] Golden profiles 10–11 (pass with advisory, missing). A fail cannot happen, because every vocabulary status is allowed.
- [x] `elig_schema_2_golden.json` is regenerated.

## Remaining Work / Intentionally Deferred
- **Operator re-import.** The rules on staging are verified, so the import must take the supersede path. The replaced rules stay drafts until the review step runs.
  1. `POST /api/admin/exam-eligibility/packs/stage` (`pack`, `pdf`, `manifest`, `server_text`)
  2. `GET /api/admin/exam-eligibility/packs/{import_id}` until `ready`
  3. `POST …/{import_id}/commit` with `{"supersede": true}`
  4. `POST …/{import_id}/review` with `{"status": "verified", "reason": "...", "mode": "two_person"}`

- graphify is not installed. Corpus shape is unchanged, so `corpus-readiness.md` was not regenerated.

## Files Changed
- `workbench/eligibility/packs/upsc-cse/2026.json`
- `workbench/eligibility/packs/upsc-cse/2026.report.md`
- `app/backend/tests/exam_eligibility/_pack_golden.py`
- `app/backend/tests/fixtures/elig_schema_2_golden.json`
- `workbench/reports/ELIG-PACK-REFRESH-upsc-cse_pr_body.md`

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
- `python -m app.exam_eligibility.packs.lint ../../workbench/eligibility/packs/upsc-cse/2026.json` → ok, 0 errors, 0 warnings
- Verdict comparison, base pack vs refreshed pack, for every pre-existing golden profile × open/completed cycle. Fields compared: summary bucket, cycle status, eligible-stream count, per-stream status and reasons, and the requirements verdict. Result: 72/72 identical.
- `python -m tests.exam_eligibility._golden_snapshot`
- `python -m pytest -q -p no:cacheprovider tests/exam_eligibility` → 898 passed, 8 skipped
- `PR_BODY_FILE=workbench/reports/ELIG-PACK-REFRESH-upsc-cse_pr_body.md node scripts/validate-pr-body.js`

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd96hQC8nmoiKmuvgBz8
