## Summary
- Rebuilds the learner PYQ Explorer around subjects: three tiles, year and phase bars, subject tabs, topic rows that expand to microtopics, each with a years strip and a Practice button.
- Puts `/pyq-summary`, `/pyqs` and the Competition "Past papers" list on one definition of a paper, a phase group and a question's subject, so their counts agree.
- Adds an additive `topic_rollup` practice mode so a parent topic can be practised together with its microtopics.
- Tells the learner when questions are reconstructed from memory, on the explorer and per question in the attempt and review.
- Full trace, decisions and citations: `docs/status/EI-REDESIGN-1.md`.

## Problem / Gap Addressed
- BY PHASE showed one bar per cycle (eight repeated "Phase I / Phase II" for SEBI) with duplicate React keys.
- The page showed internal state: an "Untagged" bar, a "Practice-ready" tile, per-card ready counts, an "Unknown" difficulty bar and a "null" year.
- Three different paper counts appeared on one page, and papers with no verified question were counted.
- Browse filters disagreed with the charts: the subject filter used any tag role, and "Unknown" difficulty never matched NULL.
- Subject fragments were offered as "papers" to practise; a parent topic could not be practised with its microtopics.
- Memory-based papers were labelled as verified PYQs with no disclosure.

## Implemented in This PR
- [x] Shared learner read model `pyq_learner` (paper set, phase groups, single-primary subject rule, topic roll-up)
- [x] `/pyq-summary` rewritten: `years_available`, `recall_basis`, `by_topic`; internal fields removed
- [x] `/pyqs` fixes: primary-only subject filter, `unknown` matches NULL, `{id, name}` topic pairs, paginated paper read, `phase_key` filter, no `source_type`
- [x] `verified_pyq_papers` on the same paper set, with `subject_name`
- [x] `topic_rollup` practice mode, `practiceable_rollup_topic_ids`, 422 `rollup_target_not_topic`
- [x] `pyq_source_type` frozen into the attempt snapshot; source label on attempt and review
- [x] Explorer UI: tiles, bars, subject tabs, topic and microtopic rows, scoped Browse with Year and Phase chips, disclosure line
- [x] Competition "Past papers": new title, no date line when unknown, "Show all N", "verified questions" label
- [x] `PyqPaperPracticeCards.jsx` deleted
- [x] Backend and frontend tests for every item in the validation list

## Remaining Work / Intentionally Deferred
- Difficulty data and the memory-based cap (D3), readiness recheck (D20), inactive-exam routing (D24): out of scope.
- Practice-set filters by year or phase, descriptive and English writing papers: out of scope.
- The Browse question card still launches `paper` mode with the default limit of 100.
- Roll-up availability is "any id in the set is practiceable"; a malformed row in a sibling microtopic can still fail the launch.
- `ExamIntelligenceTab.jsx` keeps the heatmap's "Unknown" column; only the listed changes were made to that file.
- Playwright e2e not run (needs the live stack); `pyq-practice-review.spec.ts` was edited to the new entry point without being executed.
- `docs/status/corpus-readiness.md` not regenerated: no corpus shape change and no DB access in this PR.
- `graphify-out` not regenerated.

## Files Changed
| File | Reason |
|---|---|
| `app/backend/app/exam_intelligence/pyq_learner.py` | New shared learner read model |
| `app/backend/app/api/exam_intelligence.py` | `/pyq-summary` and `/pyqs` rewritten on the read model |
| `app/backend/app/exam_intelligence/pyq_papers.py` | `verified_pyq_papers` uses the learner paper set, adds `subject_name` |
| `app/backend/app/study_os/pyq_practice.py` | `topic_rollup` selection, availability and launch branch (additive) |
| `app/backend/app/api/mock_engine.py` | `StartPracticeBody` accepts `topic_rollup`; 422 code |
| `app/backend/app/study_os/generated_mock_attempt.py` | Loads the source paper's `source_type` |
| `app/backend/app/study_os/mock_engine.py` | Freezes `pyq_source_type`; attempt payload exposes label inputs |
| `app/backend/tests/exam_intelligence/test_pyq_learner.py` | New |
| `app/backend/tests/exam_intelligence/test_pyq_summary.py` | Updated to the new payload |
| `app/backend/tests/study_os/test_pyq_practice_rollup.py` | New |
| `app/backend/tests/study_os/test_pyq_source_label_snapshot.py` | New |
| `app/frontend/src/features/exams/PyqExplorerSection.jsx` | Subject-first layout, scoped Browse, unified launcher |
| `app/frontend/src/features/exams/PyqSummaryCharts.jsx` | Three tiles, year and phase bars |
| `app/frontend/src/features/exams/PyqSubjectTopics.jsx` | New: subject tabs, topic and microtopic rows |
| `app/frontend/src/features/exams/PyqPaperPracticeCards.jsx` | Deleted |
| `app/frontend/src/features/exams/ExamIntelligenceTab.jsx` | Past papers list and labels |
| `app/frontend/src/pages/study/mocks/components/questions/shared/QuestionSourceLabel.jsx` | New: per-question source label |
| `app/frontend/src/pages/study/mocks/MockAttemptShell.jsx` | Renders the source label |
| `app/frontend/src/pages/study/mocks/MockReview.jsx` | Renders the source label |
| `app/frontend/src/features/exams/*.test.jsx`, `QuestionSourceLabel.test.jsx` | Updated and new tests |
| `app/frontend/e2e/flows/pyq-practice-review.spec.ts` | Launches paper practice from Browse (paper card removed) |
| `docs/status/EI-REDESIGN-1.md`, `docs/status/EI-REDESIGN-1-PR.md` | Status and PR body |

## API Contracts Touched
- `GET /api/exam-intelligence/exams/{slug}/pyq-summary`
  - Added: `years_available[]`, `recall_basis`, `by_topic[]`, `by_phase[].phase_key`.
  - Removed: `totals.projected_practice_ready`, `totals.practiceable_papers`, `papers[]`, `by_difficulty`, `by_phase[].phase_slug`, the "Untagged" subject row, NULL-year rows.
  - Changed: `by_phase` is one row per `(phase_order, stream_id)`; `by_subject` is sorted by count; counts cover papers with at least one verified question.
- `GET /api/exam-intelligence/exams/{slug}/pyqs`
  - Added: `phase_key` query parameter; item fields `topics[]`, `phase_key`.
  - Removed from items: `source_type`, `topic_names`, `topic_tags`.
  - Changed: `subject_id` is primary-only; `difficulty=unknown` matches NULL; `topic_id` on a parent includes its microtopics; `subject_id` and `topic_id` combine.
- `GET /api/exam-intelligence/exams/{slug}`: `pyq_papers[]` is the learner paper set and gains `subject_name`.
- `POST /api/study/mocks/practice/start`: `mode` accepts `topic_rollup`; 422 `{detail, code: "rollup_target_not_topic"}` for a non-top-level target. Existing modes unchanged.
- `GET /api/study/mocks/attempts/{id}`: questions gain `source_kind`, `pyq_year`, `pyq_source_type`.
- No migration.

## UI States Covered
- Loading state: ✅ explorer summary placeholder; Browse skeleton rows; "Starting…" on the pressed Practice button.
- Empty state: ✅ no subject block when there are no subjects; "No questions found" in Browse; no Practice button when a row cannot launch.
- Error state: ✅ Browse error box; inline message on a 409 empty pool; toast on any other practice failure.

## Accessibility Checklist
- [x] Subject tabs use `role="tablist"` / `role="tab"` with `aria-selected`; the topic list is a labelled `tabpanel`.
- [x] Year and Phase chips are buttons with `aria-pressed` inside a labelled group.
- [x] Expand buttons carry `aria-expanded` and a label naming the topic.
- [x] The years strip is one `role="img"` with a text label ("Appeared in 2021, 2023"); it does not rely on colour alone.
- [x] All new controls are native buttons or selects and keyboard reachable.

## E2E Impact
- `e2e/flows/pyq-practice-review.spec.ts` updated: the paper card it clicked no longer exists, so it opens Browse and uses the seeded paper's "Practice this paper" button. Not run locally.
- No other spec references a removed test id.

## Manual Test Checklist
- [ ] SEBI, PFRDA and IFSCA exam pages show exactly two phase bars (PFRDA and IFSCA without a stream suffix).
- [ ] The PYQs tile, the BY YEAR total and the Past papers count agree; zero-question papers are absent.
- [ ] Subject tab counts match Browse totals for that subject.
- [ ] A parent topic's Practice starts an attempt containing its microtopics' questions; a microtopic's Practice contains only its own.
- [ ] The disclosure line shows on a memory-based exam and the attempt shows "PYQ · <year> · memory-based recall".
- [ ] Past papers: no "Date n/a"; "Show all N" expands the list.
- [ ] Subject Practice Hub, planner PYQ launch and English drills behave as before.

## Commands Run
```bash
# backend (Python 3.12 venv)
python -m pytest tests/exam_intelligence tests/study_os -q
# 4597 passed, 260 skipped, 1 deselected   (origin/main baseline: 4560 passed)

# frontend
CI=true npx react-scripts test --watchAll=false src/features/exams src/pages/study/mocks
# 34 suites, 302 tests passed
npx eslint <touched files>          # 0 errors
npm run check:study-copy            # passed
CI=true npm run build               # passed
npm run check:bundle-budget         # main 193.4 KB gzip (budget 220 KB)
```

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd95iD2f9UtJfAacC74N
