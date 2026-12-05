## Summary
NABARD Grade A 2025 pack: PwBD applicants now get the relaxed marks the notice gives them on RDBS disciplines, worked examples name the category, and explainers flag conditions the engine cannot check with "check this yourself".

## Problem / Gap Addressed
The pack authored no `pwd`-scope qualification rows, so a PwBD applicant with, say, M.A. Applied Economics 52% was judged against the unrelaxed 55%. Section (v) reserves 7 RDBS posts for PwBD across all RDBS disciplines, so the relaxed marks apply to PwBD applicants applying against those posts. Section III c) (no relaxation on UR posts) is a condition the aspirant must check.

## Implemented in This PR
- [x] 12 `pwd` `qualification_combination` rows, one per RDBS discipline whose clause names PWBD/PWD in its relaxed marks (General, Finance, Computer/IT, Agriculture Engineering, Plantation & Horticulture, Fisheries, Food Processing, Land Development & Soil Science, Civil, Electrical, Media Specialist, Economics). Each uses that clause's relaxed percentage(s) on every path and the discipline's evidence quote; each explainer says "Applies when you apply against the 7 PwBD-reserved RDBS posts." None for CA/CS (no PwBD relaxed marks in the clause), Legal or Protocol & Security (0 PwBD posts).
- [x] Category-scoped qualification rows name the category in the worked example ("Rina (SC) …", "Arjun (ST) …", "Meera (PwBD) …").
- [x] Explainers naming an unchecked condition (non-creamy layer, ex-servicemen service, 1984 riots, membership dates, two-year full-time course, DOEACC level, Economics main subject, Bar Council, armed-forces service) end with "check this yourself".
- [x] Report: counts (199 → 211 rules; 26 → 38 qualification rows), ambiguity 4 and 5 readings, not-modelled Section III c) reason, test profile #10 (PwBD, M.A. Applied Economics 52%, rdbs-economics → `eligible`), and a change section.

## Remaining Work / Intentionally Deferred
- Pack is draft authoring input; import and verification are operator steps.
- ELIG-UI-1 (separate branch) has a golden-coverage test that requires every report profile to have a golden entry; once both land, NABARD #10 needs adding there.
- graphify is not installed in this environment, so `graphify update .` was not run (no code changed).

## Files Changed
- `workbench/eligibility/packs/national-nabard-grade-a/2025.json`
- `workbench/eligibility/packs/national-nabard-grade-a/2025.report.md`
- `workbench/reports/ELIG-PACK-3_pr_body.md`

## API Contracts Touched
None.

## UI States Covered
None (pack data only).

## Accessibility Checklist
- [x] No UI change.

## E2E Impact
None.

## Manual Test Checklist
- [x] Linted the pack against the server text: `ok: true`, 211 rules, no errors or warnings.
- [x] Ran every NABARD report profile plus #10 through the evaluator: all match. Also checked PwBD Applied Economics 52% without PwBD → `not_eligible`, and PwBD Legal LLB 58% → `not_eligible` (no PwBD posts in Legal).
- [x] Semantic diff: existing rules changed only `explainer` and `worked_example`; rule order and other top-level keys unchanged.

## Commands Run
- `python -m app.exam_eligibility.packs.lint --repo-root ../.. ../../workbench/eligibility/packs/national-nabard-grade-a/2025.json` → ok
- `python -m pytest -q -p no:cacheprovider tests -k "pack or eligib"` → 890 passed
- `PR_BODY_FILE=workbench/reports/ELIG-PACK-3_pr_body.md node scripts/validate-pr-body.js`

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd96hQC8nmoiKmuvgBz8
