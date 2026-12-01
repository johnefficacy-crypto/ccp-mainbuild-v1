# EI-TRIM-1 — remove redundant evidence UI from the Competition section

- **Branch:** `ei-trim-1`, cut from `origin/main` at `fb0a176b06ce90be577906fa8e77d3a71aef56b8` (contains `4d9f193` and `fb0a176`).
- **Head sha:** this file is in the single commit on the branch, so it cannot name its own sha; it is in the handoff message and `git log -1 ei-trim-1`.
- **Scope:** frontend only. No backend, no DB, no PR.

## Preflight

1. Clean tree; branch created from the `origin/main` tip above.
2. The three elements are rendered only from `app/frontend/src/features/exams/ExamIntelligenceTab.jsx`. A search of `app/frontend/src` and `app/frontend/e2e` for the card (`pyq-papers-card`, "Past papers (", `past-papers-*`), the header line ("reviewed cycles", "verified PYQ papers") and the tile (`verified-question-count`) found them in that file and its two test files only. The string "Past papers" also appears as a chart series label in `reachabilityConfig.js:168`; that is a different element and was not touched.

## Changes

`app/frontend/src/features/exams/ExamIntelligenceTab.jsx`

| Item | Change |
|---|---|
| "Verified PYQ papers / Past papers (N)" card | Removed, with `PaperRow`, `PAST_PAPERS_PREVIEW`, the `showAllPapers` state and the now-unused `ExternalLink` and `FileText` icon imports. |
| Header meta line | "N reviewed cycles" and "N verified PYQ papers" removed. The "Verified-only" badge and "N verified questions" remain. |
| "Verified PYQ coverage" card | The "Verified questions" number tile removed. The card keeps its label and the "Browse & practice PYQs" button linking to `#pyq-explorer`. |

Backend unchanged: `exam_intelligence_summary` still returns `pyq_papers`.

**Correction to the brief:** `pyq_papers` is not unused by this component after the trim. `ExamIntelligenceTab.jsx` still reads it to build the paper picker for the "Paper composition" card (`compositionPapers`, `paperOptionLabel`). Only the Past-papers list and the header count stopped reading it. `competition_series` is the field this component no longer reads at all: its only use was the reviewed-cycles count (the cutoff and vacancy charts read `cutoff_series` and `vacancy_series`).

## Tests

| File | Change |
|---|---|
| `ExamIntelligenceTab.pastPapers.test.jsx` | Deleted (all four tests asserted the removed card or header text). |
| `ExamIntelligenceTab.teaser.test.jsx` | The number-tile test now asserts the tile is absent. New test: the Competition section renders no "Past papers" card, no "reviewed cycles", no "verified PYQ papers", keeps the "Verified-only" badge, and still renders the "Browse & practice PYQs" link to `#pyq-explorer`. |

The new test matches the removed card by its heading ("Past papers (N)") and test id rather than the bare phrase, because the trap-drill launcher's own copy contains "verified past papers" and is out of scope.

| Command (from `app/frontend/`) | Result |
|---|---|
| `CI=true npx react-scripts test --watchAll=false src/features/exams` | 11 suites, 124 tests passed |
| `npm run check:study-copy` | passed |
| `CI=true npm run build` | compiled successfully |
| `npm run check:bundle-budget` | passed, `main` 193.4 KB gzip against a 220 KB budget |
| `npx eslint` on the two touched files | 0 errors, 0 warnings |

Not run: backend tests (no backend change) and the Playwright e2e suite. No e2e spec references a removed test id.
