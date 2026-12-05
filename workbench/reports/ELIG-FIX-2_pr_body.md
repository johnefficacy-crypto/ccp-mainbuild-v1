## Summary
The evaluator no longer fails open when a stream has no qualification rule. If no education or qualification rule applies to a stream after the cycle-wide (stream_id NULL) fallback, that stream can never be `eligible` or `conditional`. Instead it is `unknown`, with the reason "This post's qualification isn't checked by Career Copilot yet — see the notification." The same result shows in three places: the evaluator, the eligibility summary and the requirements endpoint.

Stacked on ELIG-UI-1 (johnefficacy-crypto/ccp-mainbuild-v1#1265). This PR's base is that branch, because the golden-profile harness and the requirements endpoint this fix also covers exist only there.

## Problem / Gap Addressed
PFRDA 2026 Actuarial has only age and reservation rules; its qualification is left out of the pack on purpose (`not_modelled`). The evaluator returned `eligible` for it, but report golden profile #7 expects `unknown`.

## Implemented in This PR
- [x] `cycle_semantics.require_qualification(result, rules)` turns `eligible` or `conditional` into `unknown` with the fixed reason when none of `rules` is an education or qualification rule. A `not_eligible` or `unknown` result is left as it is. The check runs on the rules left after the common fallback, so cycle-wide and exam-level qualification rules count.
- [x] `evaluate_cycle_stream(..., stream_scoped=True)` applies the check to per-stream verdicts. It is used by the summary's per-stream cycle verdicts and by the requirements endpoint's `judge`.
- [x] The summary's baseline per-stream breakdown and the requirements endpoint's baseline-only stream path apply the same check.
- [x] Stream-less exams are unchanged.
- [x] The requirements endpoint's `education.qualification_checked` flag is `false` for such a stream. The page then shows "Not checked yet" as the headline education fact and the reason in the Education section.
- [x] PFRDA #7 is removed from the golden-test `FINDINGS`; the evaluator now agrees with the report.
- [x] No pack changed. No migration.

## Remaining Work / Intentionally Deferred
- Two synthetic fixtures had posts with no qualification rule at all: `test_elig_1_fixtures._ssc_world` and `test_elig_2_fixtures._rbi_2026_rules`. Each now carries a cycle-wide graduation rule, as the real notifications do, and the SSC user has a degree. These tests still check what they checked before: per-post date-of-birth windows and age semantics. A new test covers the case with no qualification rule.
- graphify is not installed in this environment, so `graphify update .` was not run.
- Corpus shape is unchanged, so `corpus-readiness.md` was not regenerated.

## Files Changed
- `app/backend/app/exam_eligibility/cycle_semantics.py`
- `app/backend/app/exam_eligibility/evaluator.py`
- `app/backend/app/exam_eligibility/requirements.py`
- `app/backend/tests/exam_eligibility/test_elig_fix_2.py` (new)
- `app/backend/tests/exam_eligibility/test_elig_1_fixtures.py`, `test_elig_2_fixtures.py`, `test_elig_ui_1_requirements.py`
- `app/frontend/src/features/exam-eligibility/ExamEligibilityRules.jsx`, `__tests__/eligUi1Page.test.js`
- `workbench/reports/ELIG-FIX-2_pr_body.md`

## API Contracts Touched
- `GET /api/exams/eligibility-summary`: a stream with no qualification rule now reports `status: "unknown"` with the reason above, instead of `eligible` or `conditional`.
- `GET /api/exam-intelligence/exams/{slug}/eligibility/requirements`: the same verdict change, plus the additive field `education.qualification_checked` (boolean).

## UI States Covered
- A stream whose qualification isn't checked shows: "Can't tell yet", the reason, "Not checked yet" as the education fact, and the reason in the Education section.

## Accessibility Checklist
- [x] Plain text only. No new controls or colour tokens.

## E2E Impact
None.

## Manual Test Checklist
- [ ] PFRDA Grade A page, Actuarial stream: "Can't tell yet" with the not-checked reason.
- [ ] SSC CGL page: posts are unchanged.

## Commands Run
- `python -m pytest -q -p no:cacheprovider tests/exam_eligibility/test_elig_fix_2.py` → 10 passed. Covers:
  - PFRDA #7 is `unknown` everywhere;
  - SSC CGL posts are unaffected;
  - no stream without a qualification rule is eligible, across every pack.
- `python -m pytest -q -p no:cacheprovider` (backend, full) → 9571 passed, 280 skipped. All golden profiles pass, PFRDA #7 included.
- `CI=true npx react-scripts test --watchAll=false src/features/exam-eligibility` → 81 passed.
- `PR_BODY_FILE=workbench/reports/ELIG-FIX-2_pr_body.md node scripts/validate-pr-body.js`

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd96hQC8nmoiKmuvgBz8
