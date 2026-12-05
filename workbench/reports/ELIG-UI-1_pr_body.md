## Summary
Aspirant eligibility page, built around the aspirant's own answer:
- the personal verdict comes first;
- a smart marks check is prefilled from the profile;
- every clause opens in an in-app notification viewer at its page.

The backend exposes what the evaluator already decides (`/eligibility/requirements`) and serves notification PDFs only through short-lived signed URLs. The frontend lays these values out and decides nothing.

## Problem / Gap Addressed
The old page:
- listed published rules with no personal answer;
- had a marks calculator that took the required percentage from the first rule it found;
- linked to raw PDFs.

As a result, an aspirant with no category on file, a CGPA, or a stream with no reserved posts had to work out their own limit. The page also gave no way to check a number against its clause.

## Implemented in This PR
- [x] **L1:** `GET /api/exam-intelligence/exams/{slug}/eligibility/requirements?stream=<key>`, built from the evaluator's own functions.
  - It returns age, marks paths, attempts, posts, `missing_inputs`, ten category × PwBD `cases`, the profile `inputs` and the verdict.
  - A blocking missing input turns `eligible` into `conditional`; the evaluator's own status is kept as `evaluator_status`. A missing category alone is not blocking: it can only add relaxations, so the evaluator's `eligible` stands and the page says "Your category may add relaxations — add it to see them."
  - The helpers `attempts_limit`, `age_requirement`, `split_rules` and `split_records` are extracted from existing code paths. No verdict logic changed.
- [x] **Golden tests** from every pack report's test profiles: 64 of 65 match. The one disagreement is recorded as a finding; neither side was changed.
- [x] **Property tests:**
  - a reserved-posts-only relaxation never applies with zero posts;
  - the PwBD total never exceeds its cap;
  - a missing category never makes anything `eligible` that the evaluator did not already call `eligible`;
  - "unlimited" attempts beats any number.
- [x] **L2:** `GET /api/exam-intelligence/eligibility-documents/{document_id}/url`.
  - Authenticated, and the URL lasts at most 600 seconds.
  - It works only for a document cited by a verified rule; anything else gets 404.
  - The rule source in the public payload now carries `document_id` and `quote`.
- [x] **L2 viewer** at `/app/exams/:slug/notification/:documentId?page=N&q=<quote>`, lazy-loaded with pdf.js.
  - Opens at page N and highlights the quote (best effort).
  - Shows the title, "Page N of M" and an "Open original" link.
  - The page is fitted to the width of the screen.
- [x] **L3 smart marks check:**
  - paths, required % and CGPA points come from L1, each with its clause and page;
  - the aspirant's own marks are prefilled from the profile;
  - "Try another case" is labelled as such;
  - an edited requirement is labelled "Custom check" and makes no eligibility claim;
  - the CGPA order is university formula, then the notification's own points, then the conversion certificate.
- [x] **L4 grouped page**, in this order:
  - verdict card, or what to add to get one;
  - four headline facts;
  - stream switch, which refetches;
  - collapsible sections: Age and relaxations, Education and marks, Attempts, Posts by category, Also check yourself.
  - Each section has one "show quotes" control, and every quote and "open" link goes to the viewer.
- [x] **L5 profile audit:** added the category sub-category (OBC non-creamy / creamy layer). It is written through `PUT /api/profile/me` into `aspirant_reservations.sub_category`, an existing column with no migration needed.

## Remaining Work / Intentionally Deferred
- **Finding (not changed):** `pfrda-grade-a/2026` report profile #7 (Actuary stream) expects `unknown`, but the evaluator says `eligible` because no qualification rule is authored for Actuary. This needs a pack decision.
- **Operator validation:**
  - signed URLs and the viewer against the live Supabase storage bucket;
  - the requirements payload against live verified rows.

  Both stay `validation_pending`; nothing was marked passed.
- ELIG-PACK-3 (johnefficacy-crypto/ccp-mainbuild-v1#1264) adds NABARD report profile #10. Whichever PR lands second must add the matching entry to `tests/exam_eligibility/_pack_golden.py`, because the golden-coverage test requires every report profile to have one.
- graphify is not installed in this environment, so `graphify update .` was not run.

## Files Changed
- Backend:
  - `app/backend/app/exam_eligibility/{evaluator,cycle_semantics,public_rules,requirements}.py`
  - `app/backend/app/api/exam_intelligence.py`
  - `app/backend/app/api/canonical.py`
- Backend tests:
  - `app/backend/tests/exam_eligibility/{_pack_harness,_pack_golden,test_elig_ui_1_requirements,test_elig_ui_1_document_url,test_public_eligibility_rules}.py`
  - `app/backend/tests/test_profile_contract.py`
- Frontend, eligibility feature: `app/frontend/src/features/exam-eligibility/`
  - `ExamEligibilityRules.jsx`, `MarksCalculator.jsx`, `CaseTable.jsx`, `SourceLink.jsx`, `requirementsText.js`
  - `viewer/{loadPdfjs.js,quoteMatch.js,PdfPageView.jsx}`
  - `__tests__/{elig1Surfaces,elig2Surfaces,eligUi1Page}.test.js`
- Frontend, other:
  - `app/frontend/src/pages/NotificationViewer.jsx`
  - `app/frontend/src/routes/{appRoutes.jsx,navContract.test.js}`
  - profile: `ReservationSection.jsx`, `useProfileData.js`, `profileSchema.js`, `lib/profileFields.js`, `pages/Profile.jsx`
  - `app/frontend/package.json`, `package-lock.json` (`pdfjs-dist@3.11.174`)

## API Contracts Touched
- **New:** `GET /api/exam-intelligence/exams/{slug}/eligibility/requirements?stream=<key>`.
  - Top-level fields: `{exam_id, slug, exam_name, has_verified_rules, basis, basis_cycle, stream, stream_unit, streams[{stream_key,name,status}], unknown_stream}`.
  - `verdict`: `{status, evaluator_status, reasons, missing_fields, explanations, advantages, eligible_until, eligible_from}`.
  - `age`: `{window, born_on_or_after, born_on_or_before, relaxation_years, ceilings, applied, not_applied, to_check, if_posts_reserved, status, reasons}`.
  - `education`: `{paths[{key, level, disciplines, certifications, required_pct, unrelaxed_pct, equivalent_cgpa, applies_to, scope, result, check, cgpa_basis, source}], any_path_passes, complex, explainer, rule_source, not_applied, marks_policy, qualification_as_on, result_awaited}`.
  - `attempts`: `{known, unlimited, limit, applies_to, source, not_applied}`.
  - `posts`: `{reserved, total, your_category, pwbd_count, source}`.
  - Also: `missing_inputs[{field, prompt}]`, `cases[10]` and `inputs`.
  - Every `source` is `{document_id, document_title, page_start, page_end, quote, url, clause_ref, rule_id}`.
  - An unknown exam returns 404.
- **New:** `GET /api/exam-intelligence/eligibility-documents/{document_id}/url` returns `{document_id, title, page_count, url, expires_in (≤600), original_url}`.
  - 401 when unauthenticated.
  - 404 when the document is not cited by a verified rule.
- **Changed (additive):**
  - The public `eligibility-rules` rule `source` gains `document_id` and `quote`; the payload gains `also_check[{clause_ref, page, summary, document_id}]`.
  - `PUT /api/profile/me` accepts `sub_category` (`""`, `ncl` or `creamy_layer`); `GET` returns it.

## UI States Covered
- Requirements: loading; error (published rules remain, with a quiet alert); being-verified; complete profile; missing category (an eligible verdict keeps "You are eligible" with the relaxations note; a conditional verdict keeps the conditional wording; case table; no assumed case); multiple streams; zero-reserved-post notes.
- Viewer states: loading, missing (404), error, unreadable PDF, ready.
- Every section has loading, empty and error copy.

## Accessibility Checklist
- [x] Section toggles are real `<button>`s inside headings, with `aria-expanded` and `aria-controls`, so the keyboard works natively.
- [x] The "show quotes" control uses `aria-pressed`. Tables have captions and `scope` attributes. The viewer page label uses `aria-live`.
- [x] No new colour tokens; existing sage, clay, dusk and amber tones are reused.
- [x] The viewer canvas is fitted to the container width on mobile.

## E2E Impact
- New route `/app/exams/:slug/notification/:documentId`, added to `navContract.test.js`.
- No new sidebar destination.
- The eligibility section on ExamDetail is re-laid out; its test ids have changed for the grouped sections.

## Manual Test Checklist
- [ ] Open the RBI Grade B page with a complete profile: "You are eligible" (GENERAL stream). Headline facts show born 2 Apr 1996 – 1 Apr 2005, Graduation 60% (or 1 other path), 6 attempts, and 40 posts with 16 for General.
- [ ] Remove the category from the profile: "You are eligible" with "Your category may add relaxations — add it to see them.", a case table for every category, attempts "Depends on your category", and the marks check asks for a case.
- [ ] Click a clause link: the viewer opens at that page with the quote highlighted.
- [ ] Set OBC on the profile: the sub-category select appears and saves.

## Commands Run
- `python -m pytest -q -p no:cacheprovider` (backend, full) → 9558 passed, 280 skipped. Run with the L1/L2 commit.
- `python -m pytest -q -p no:cacheprovider tests -k "profile or eligib or canonical or onboarding"` → 1353 passed, 10 skipped.
- `CI=true npx react-scripts test --watchAll=false` → 242 suites, 2553 tests passed.
- `CI=true npm run build` → compiled successfully.
- `npm run check:bundle-budget` → main 194.9 KB gzip, within the 220 KB budget.
- pdf.js is lazy:
  - vendor chunk 95.1 KB gzip;
  - viewer route chunk 2.9 KB gzip;
  - worker served as a separate file, about 285 KB gzip, fetched only by the viewer.
- `PR_BODY_FILE=workbench/reports/ELIG-UI-1_pr_body.md node scripts/validate-pr-body.js`

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd96hQC8nmoiKmuvgBz8
