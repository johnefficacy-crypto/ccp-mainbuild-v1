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

## T1 — official question paper link (answers the Codex P2 on #1234)

Second commit on the branch. `git log -1 ei-trim-1` gives its sha.

**Finding:** removing the Past-papers list removed the only learner-facing link to a paper's `source_url`. Verified: nothing else under `features/exams` or `ExamDetail.jsx` read it, and `/pyqs` and `/pyq-summary` do not return it.

**Data fact (operator, production):** verified papers with a `source_url` exist only for `upsc-cse` with `source_type='official'` (26 of 26). No memory-based, coaching or aggregator paper has one.

**Product rule (locked):** coaching, aggregator and memory-based URLs are never shown to learners.

**Change** (`app/frontend/src/features/exams/ExamIntelligenceTab.jsx` only):
- New exported helper `officialPaperUrl(paper)`. It returns the URL only when `source_type === 'official'` and `source_url` parses as an `http:` or `https:` address; otherwise `null`. Any other scheme (`javascript:`, `data:`, `ftp:`), a relative path, a bare host, a non-string or an empty value is refused.
- Next to the Paper composition picker, one link for the paper currently picked: "Official question paper", `target="_blank"`, `rel="noopener noreferrer"`, `data-testid="official-paper-link"`, with the re-imported `ExternalLink` icon (`aria-hidden`).
- In every other case nothing is rendered: no placeholder, no disabled state, no text.
- The link sits beside the `<label>`, not inside it, so clicking it does not focus the picker.
- No backend change. This component reads `pyq_papers[].source_type` and `source_url`, which `verified_pyq_papers` already returns.

**Tests:** new `ExamIntelligenceTab.officialPaperLink.test.jsx`, 8 test blocks expanding to 23 cases:

| Required case | Covered by |
|---|---|
| official + https `source_url` → link with that href, `_blank`, `noopener noreferrer` | "official paper with an https source_url renders the link" |
| memory-based with a `source_url` → no link | "a %s paper with a source_url renders no link" (also coaching, aggregator, community, unknown, null, undefined) |
| official with empty or null `source_url` → no link | "official paper with source_url %j renders no link" (empty, whitespace, null, undefined) |
| `source_url` "javascript:…" → no link | same table (also upper-case, `data:`, relative path, bare host, `ftp:`, a number) |
| switching the picker to another official paper updates the href | "switching the picker to another official paper updates the href" |

Also covered: switching to a non-official paper removes the link, nothing is rendered in the link's place, and the helper directly.

| Command (from `app/frontend/`), after T1 | Result |
|---|---|
| `CI=true npx react-scripts test --watchAll=false src/features/exams` | 12 suites, 147 tests passed |
| `npm run check:study-copy` | passed |
| `CI=true npm run build` | compiled successfully |
| `npm run check:bundle-budget` | passed, `main` 193.4 KB gzip against a 220 KB budget |
| `npx eslint` on the two touched files | 0 errors, 0 warnings |

The counts in the Tests section above (11 suites, 124 tests) are for the first commit.

