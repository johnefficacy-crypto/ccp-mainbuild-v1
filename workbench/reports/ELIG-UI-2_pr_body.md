## Summary
When a newer notification is out but none of its eligibility rules is verified yet, the eligibility page now says so above the verdict. It names the notification the answer is based on, and the verdict is worded "Likely …". Nothing from the unverified cycle is shown except its name, date and official link.

Based on `main`. Its prerequisites ELIG-UI-1 (johnefficacy-crypto/ccp-mainbuild-v1#1265) and ELIG-FIX-2 (johnefficacy-crypto/ccp-mainbuild-v1#1272, a re-land of #1269) are merged.

## Problem / Gap Addressed
Between notifications the page answers from the latest verified cycle (ELIG-D12). Once a new notification is out and its rules are not verified, the page kept showing the previous cycle's answer, with no notice, while aspirants were applying.

## Implemented in This PR
- [x] **B1.** `cycle_selection.pending_newer_cycle` returns a cycle of the same exam that meets all of these:
  - its status is expected, open or active;
  - its `notification_date` is on or before today (Asia/Kolkata);
  - it is newer than the governing cycle: a later notification date, or a later year when a date is missing;
  - it has no verified eligibility rules.

  Calendar-only cycles (future date) and undated cycles never count. Learner payloads count only verified cycle rows; the admin hint also counts a cycle row still in review.
- [x] **B2.** The public rules, requirements and eligibility-summary payloads carry `pending_cycle: {cycle_name, notification_date, source_url}`, alongside the unchanged `basis` and `basis_cycle`. `source_url` is published only on an official host.
- [x] **B3.** The page banner reads: "<new> notification is out (<date>). We're checking it — until then, this answer is based on the <governing> notification." The link "Open the new notification" opens in a new tab and appears only when there is an official URL. The banner replaces the ELIG-2 basis line.
- [x] **B4.** The page verdict and the stream switch read "Likely eligible" / "Likely not eligible", even when the governing cycle is still open. The summary moves an `eligible` item to `conditional`, with the note as its first reason; a `not_eligible` item keeps its bucket and gets the note as an explanation. "Your limit: born on or after …" adds "Based on the <governing> notification."
- [x] **B5.** Without a pending cycle nothing changes.
- [x] **B6.** The admin eligibility page shows "New cycle <name> has no verified rules — import its pack", linking to `/admin/eligibility/packs`. The data comes from `GET /api/admin/exam-eligibility/exams/{id}/rules`, as the additive field `pending_cycle`.
- [x] No pack data or migration changed. No rule or value from the new cycle is read into a payload.

## Remaining Work / Intentionally Deferred
Three decisions were reviewed and accepted: the learner banner shows only for a verified newer cycle; the summary makes one extra cached `exam_cycles` read; and the banner can be up to 10 minutes stale.

- The summary now reads `exam_cycles` once more, concurrently with the other reads. The read is TTL-cached (10 min) like the rules and cleared by `invalidate_eligibility_rules_cache`. That read is needed because the cycle-rule read cannot see a cycle that has no verified rules. The two read-count assertions (ELIG-1 and ELIG-2 fixtures) now expect exactly one `exam_cycles` read instead of none.
- The cache means a demoted or cancelled new cycle can stay in the banner for up to 10 minutes. Verifying the new cycle's rules takes effect at once, because the cycle-rule read stays fresh.
- graphify is not installed in this environment, so `graphify update .` was not run. The corpus shape is unchanged.

## Files Changed
- `app/backend/app/exam_eligibility/cycle_selection.py`, `public_rules.py`, `requirements.py`, `evaluator.py`
- `app/backend/app/api/admin_exam_eligibility.py`
- `app/backend/tests/exam_eligibility/test_elig_ui_2_pending_cycle.py` (new); `test_elig_1_fixtures.py`, `test_elig_2_fixtures.py` (read counts)
- `app/frontend/src/features/exam-eligibility/ExamEligibilityRules.jsx`, `requirementsText.js`, `__tests__/eligUi2PendingCycle.test.js` (new)
- `app/frontend/src/pages/admin/ExamEligibility.jsx`, `__tests__/ExamEligibility.test.js`
- `workbench/reports/ELIG-UI-2_pr_body.md`

## API Contracts Touched
All additions are additive fields:
- `GET /api/exam-intelligence/exams/{slug}/eligibility-rules`: `pending_cycle`.
- `GET /api/exam-intelligence/exams/{slug}/eligibility/requirements`: `pending_cycle`.
- `GET /api/exams/eligibility-summary`: `pending_cycle` on each item. An `eligible` item becomes `conditional` while a pending cycle exists.
- `GET /api/admin/exam-eligibility/exams/{exam_id}/rules`: `pending_cycle: {id, cycle_name, notification_date, reviewer_status}`.

## UI States Covered
- Pending cycle with an official URL: banner, link, "Likely" verdict and stream labels, "Based on …" on the age limit.
- Pending cycle without a URL: banner with no link.
- No pending cycle: unchanged.
- Admin: hint shown or absent.

## Accessibility Checklist
- [x] The banner is `role="status"` and plain text. The external link has visible text, opens in a new tab and uses `rel="noopener noreferrer"`.
- [x] No colour-only meaning: the banner text states the situation.

## E2E Impact
None.

## Manual Test Checklist
- [ ] Give an exam a newer verified open cycle with a past notification date and no verified rules. The page shows the banner and "Likely" wording, and the dashboard card shows the exam as "Likely".
- [ ] Set the date in the future: no banner.
- [ ] The admin eligibility page for that exam shows the import hint.

## Commands Run
- `python -m pytest -q -p no:cacheprovider tests/exam_eligibility/test_elig_ui_2_pending_cycle.py` → 20 passed.
- `python -m pytest -q -p no:cacheprovider` (backend, full) → 9591 passed, 280 skipped.
- `CI=true npx react-scripts test --watchAll=false src/features/exam-eligibility src/pages/admin/__tests__/ExamEligibility.test.js` → 8 suites, 92 passed.
- `PR_BODY_FILE=workbench/reports/ELIG-UI-2_pr_body.md node scripts/validate-pr-body.js`

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd96hQC8nmoiKmuvgBz8
