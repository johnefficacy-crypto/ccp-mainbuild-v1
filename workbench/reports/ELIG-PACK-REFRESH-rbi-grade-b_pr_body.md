## Summary
ELIG-PACK-REFRESH, pack 1 of 7. The RBI Grade B 2026 pack gains three rules that D16–D29 can now hold: nationality set, the DEPR/DSIM mutually exclusive pair, and PwBD suitability. Three not-modelled entries are resolved. No existing rule changed. All 288 pre-existing golden stream verdicts and reasons are identical, for open and completed cycles.

## Problem / Gap Addressed
ELIG-PACK-1 left 12 RBI clauses as not modelled because the engine could not express them. ELIG-SCHEMA-2 (PR #1275) added the rule types for three of them.

## Implemented in This PR
- [x] `rbi-grade-b/2026.json`: new rules `nationality_set` (Para 3, p3), `application_limit_depr_dsim` (Para 3 dates table, p3, not a knockout) and `pwbd_suitability` (Para 8(2), p11). Each quotes `2026.server.txt` and has an explainer, a worked example and a clause ref. Rules 49 → 52; not modelled 12 → 9.
- [x] Three remaining entries (Para 4(b)(iv) Note-III, Para 5 (General) Note, Para 5 (DSIM) c.) get a new reason. D24/D27 could express them, but only by adding fields to existing verified rules, which a refresh does not do.
- [x] `2026.report.md`: a "Refresh (D16–D29)" section at the top, plus updated counts, the rule-type table, the not-modelled table, and test profiles 13–18.
- [x] Golden profiles 13–18 cover pass, fail and missing for each new rule. A nationality fail cannot happen here, because RBI allows every status in the vocabulary.
- [x] `elig_schema_2_golden.json` is regenerated. The byte snapshot changes because the pack now has more rules and explanations. The verdict-status comparison below shows that no pre-existing verdict moved.

## Remaining Work / Intentionally Deferred
- **Operator re-import.** The RBI rules on staging are verified, so the import must take the supersede path. After commit, the replaced rules are drafts until the review step runs.
  1. `POST /api/admin/exam-eligibility/packs/stage`, multipart `pack`=`2026.json`, `pdf`, `manifest`, `server_text`=`2026.server.txt`.
  2. `GET /api/admin/exam-eligibility/packs/{import_id}` until `ready`.
  3. `POST /api/admin/exam-eligibility/packs/{import_id}/commit` with `{"supersede": true}`.
  4. `POST /api/admin/exam-eligibility/packs/{import_id}/review` with `{"status": "verified", "reason": "...", "mode": "two_person"}`.
- **PwBD without a disability type.** A PwBD aspirant with no `pwd_type` now sees the PwBD relaxation as "to check" (D23). This includes DEPR, where it could not apply anyway because there are no PwBD posts.
- **Pinned test values.** Four tests in `test_elig_ui_1_requirements.py` pinned RBI pack facts and now give the PwBD profiles a `pwd_type` (OL). Their assertions are unchanged:
  - rule count 49 → 52;
  - not-modelled count 12 → 9;
  - first also-check clause `Para 3` → `Para 4(b)(ix)`.
- Packs 2–7 follow in their own PRs.
- graphify is not installed. Corpus shape is unchanged, so `corpus-readiness.md` was not regenerated.

## Files Changed
- `workbench/eligibility/packs/rbi-grade-b/2026.json`
- `workbench/eligibility/packs/rbi-grade-b/2026.report.md`
- `app/backend/tests/exam_eligibility/_pack_golden.py`
- `app/backend/tests/exam_eligibility/_pack_harness.py` (`person()` / `ed()` accept the new profile fields)
- `app/backend/tests/exam_eligibility/test_elig_ui_1_requirements.py`
- `app/backend/tests/fixtures/elig_schema_2_golden.json`
- `workbench/reports/ELIG-PACK-REFRESH-rbi-grade-b_pr_body.md`

## API Contracts Touched
None. Pack data only. After re-import, the public rules route lists 52 cycle rules and 9 also-check entries for RBI.

## UI States Covered
None. There is no frontend change.

## Accessibility Checklist
- [x] No UI change in this PR.

## E2E Impact
None.

## Manual Test Checklist
- [ ] Stage, commit with supersede and review the pack on staging, as above.
- [ ] Check the RBI requirements page for a PwBD aspirant with and without a disability type.

## Commands Run
- `python -m app.exam_eligibility.packs.lint ../../workbench/eligibility/packs/rbi-grade-b/2026.json` → 0 errors (3 expected `stream_unverified` warnings).
- `python -m tests.exam_eligibility._golden_snapshot` (regenerated).
- `python -m pytest -q -p no:cacheprovider tests/exam_eligibility` → 840 passed, 8 skipped.
- Verdict comparison, HEAD pack vs refreshed pack, for every golden profile × open/completed cycle. Compared fields: summary bucket, `cycle_evaluation` status, eligible stream count, per-stream status and reasons, and the requirements verdict. Result: 288/288 identical.
- `PR_BODY_FILE=workbench/reports/ELIG-PACK-REFRESH-rbi-grade-b_pr_body.md node scripts/validate-pr-body.js`

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd96hQC8nmoiKmuvgBz8
