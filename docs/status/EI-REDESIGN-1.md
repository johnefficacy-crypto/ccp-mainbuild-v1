# EI-REDESIGN-1 — PYQ Explorer subject-first redesign + learner-surface correctness

- **Branch:** `ei-redesign-1` (local only, not pushed)
- **Base:** `origin/main` @ `4af2a896fc77d983807efa4013a4839e96819ec8`
- **Code commit:** `b3435eac830746c1f498e148335ec0447617beed`; docs `d5901c4`; fix-up F1 in the commit after that (section 7)
- **Audit:** `docs/audits/EI-FLOW-1-exam-intelligence-flow.md` on `ei-flow-1-investigation` @ `09e74f6`. Defect IDs below (D1–D24) are that document's.
- **Scope:** code and tests only. No migration, no DB access, no `--live` run. No slug branching: SEBI, PFRDA and IFSCA run the same path as every other exam.
- **Graph:** `graphify-out` predates HEAD and was used for orientation only. Every citation here was read from source. Paths are relative to `app/`.

---

## 1. Preflight

### Gate 1 — branch
`ei-redesign-1` created from `origin/main` tip `4af2a89`, clean tree.

### Gate 2(a) — do practice attempts write mastery?
Practice attempts are **not excluded**; whether a write happens depends only on the global flag and the per-user allowlist.

| Step | Where |
|---|---|
| Submit, recovery and auto-submit all queue the analytics job | `backend/app/study_os/mock_engine.py:1202, 1253, 1277` |
| The analytics job hands off to mastery when the pinned flag is not `off` | `mock_engine.py:2101` |
| The mastery job runs the writer | `mock_engine.py:2110` → `backend/app/study_os/mastery_writer.py:104` |
| `get_or_resolve_pinned_mastery_flag` reads existing `mastery_retry` jobs for the attempt, else resolves from the environment | `mock_engine.py:1848-1881` |
| Environment resolution: `FF_MOCK_MASTERY_WRITES` (default `off`), then the `FF_MOCK_MASTERY_LIVE_USER_IDS` allowlist | `mastery_writer.py:520-522, 525` |

`get_or_resolve_pinned_mastery_flag` takes the attempt id and user id and nothing else. It does not read `template_snapshot`, `practice`, `practice_mode` or the blueprint source. `mastery_writer.py` contains no reference to `practice` or `template_snapshot`, and `process_attempt_sync` (`mastery_writer.py:104-135`) gates only on the flag and on classification readiness. The single `practice` branch in `mock_engine.py` is the untimed-clock helper (`mock_engine.py:1338-1348`).

So a `topic_rollup` attempt is treated exactly like a `topic` attempt and like any other mock. Mastery behaviour was not changed. Not traced: the attempt floor and trust-level weighting inside `derive_from_analytics`.

### Gate 2(b) — parent topic practice (the original STOP)
`mode:"topic"` is level-preserving in both functions. A parent target matches only rows tagged directly at the parent.

- `select_practice_rows`: `_row_matches_topic_target` / `_row_level_id` (`backend/app/study_os/pyq_practice.py:223-254`).
- `practiceable_topic_ids`: the same filter (`pyq_practice.py:546`).
- Pinned by `backend/tests/study_os/test_pyq_practice.py:286-294` and `:363-369`.

Resolved by amendment A1 (section 3): a new additive `topic_rollup` mode. The existing functions and the pinned tests are unchanged.

### Gate 3 — authored vs PYQ rows in the snapshot
Distinguishable. PYQ rows are written with `source_kind='pyq'` (`supabase/migrations/270_pyq_projection_microtopic_fidelity.sql:524`); authored rows carry `source_kind='authored'` (`backend/app/exam_intelligence/authored_scope.py:144`). The loader selects `*` and the snapshot freezes `source_kind` (`mock_engine.py:305`).

---

## 2. Locked decisions → files

| ID | What changed | Files |
|---|---|---|
| **L1** | One learner paper set: verified, not thematic/retired, at least one verified question. Used by all three surfaces. | `backend/app/exam_intelligence/pyq_learner.py:60` (`load_learner_paper_set`); callers `backend/app/api/exam_intelligence.py:305, 588`, `backend/app/exam_intelligence/pyq_papers.py:88` |
| **L2** | Phase groups keyed on `(phase_order, stream_id)`, labelled with `phase_name`, stream name appended only when the paper set spans more than one non-NULL stream, sorted by `phase_order`. React keys use `phase_key`. | `pyq_learner.py:136, 155, 163`; `frontend/src/features/exams/PyqSummaryCharts.jsx` |
| **L3** | Subject = topic of the single verified primary tag. A question with primary tags on two different topics is excluded from every count. No "Untagged" row. | `pyq_learner.py:218, 236, 275` |
| **L4** | `by_topic[]` rolled up to `parent_topic_id`, with `share_of_subject_pct`, ascending `years[]`, `practice_enabled`, `practice_mode` and `microtopics[]`. `years_available[]` at exam level. | `pyq_learner.py:128, 297`; `exam_intelligence.py:588` |
| **L5** | Removed from payload and UI: `projected_practice_ready`, `practiceable_papers`, `papers[]`, `by_difficulty`, NULL-year rows, `source_type` on `/pyqs` items. `PyqPaperPracticeCards.jsx` deleted (grep found no other importer and no test file of its own). | `exam_intelligence.py`; `PyqSummaryCharts.jsx`; `PyqExplorerSection.jsx`; `PyqPaperPracticeCards.jsx` (deleted) |
| **L6** | `recall_basis` on `/pyq-summary`; disclosure line when not `official`; `pyq_source_type` frozen into the snapshot; per-question source label on attempt and review. | `pyq_learner.py:111`; `backend/app/study_os/generated_mock_attempt.py:103, 229`; `mock_engine.py:312, 805-807`; `frontend/src/pages/study/mocks/components/questions/shared/QuestionSourceLabel.jsx`; `MockAttemptShell.jsx:651`; `MockReview.jsx:191` |
| **L7** | Tiles: PYQs, Years covered (count + first–last), Subjects. | `PyqSummaryCharts.jsx` |
| **L8** | BY YEAR and BY PHASE kept; BY SUBJECT replaced by tabs; BY DIFFICULTY removed. | `PyqSummaryCharts.jsx` |
| **L9** | Subject tabs → topic rows → microtopic rows inside `#pyq-explorer`. Years strip, "Every year" badge, Practice with `limit:200`. No new route or nav entry. | `frontend/src/features/exams/PyqSubjectTopics.jsx` (new); `PyqExplorerSection.jsx` |
| **L10** | Browse scoped to the active subject tab; Year and Phase chips; no difficulty filter; topic options from `by_topic`. `/pyqs`: primary-only subject filter, `unknown` matches NULL, `topics: [{id, name}]`, paginated paper read on the L1 set. | `PyqExplorerSection.jsx`; `exam_intelligence.py:305` |
| **L11** | Past papers: L1 set, title `phase · year · subject`, no date line when `paper_date` is NULL, 12 rows with "Show all N", "verified questions" label. | `pyq_papers.py:88`; `frontend/src/features/exams/ExamIntelligenceTab.jsx:70, 132, 241, 265, 492` |
| **L12** | See section 3. | |

Design-locked files (`ExamIntelligence.jsx`, `ExamActionConsole.jsx`, `ConsoleWorkQueue.jsx`) and all admin surfaces are untouched.

### Decisions I made that the spec did not dictate

- **Partial charts say nothing.** BY YEAR, BY PHASE and the subject tabs can cover fewer questions than the PYQs tile (NULL year, no phase, no single primary tag). The surface does not state the difference (fix-up F1).
- **`/pyqs` gained `phase_key`.** The Phase chip sends the L2 group key. The old `phase` slug parameter still works.
- **`/pyqs` topic filter includes microtopics.** `topic_id=<parent>` matches a tag on the parent or a primary tag on one of its microtopics, so selecting a parent returns the count its row shows. A direct tag of any role still matches, as before.
- **`/pyqs` subject and topic filters now combine.** Previously `topic_id` silently overrode `subject_id`.
- **`/pyqs` items dropped `topic_names` and `topic_tags`** in favour of `topics`. `PyqExplorerSection` was the only consumer.
- **`practice_enabled` is judged at `limit=200`**, the limit the buttons launch with.
- **A roll-up parent is a `level='topic'` row that has microtopic rows in the payload.** A parent whose `level` is not `topic` (a concept tagged under a microtopic) falls back to plain `topic` mode.
- **`verified_pyq_papers` returns `[]` on a read failure.** It previously returned whatever pages had arrived.

---

## 3. A1 — L12 `topic_rollup` practice mode

Additive. `select_practice_rows`' existing branches, `_row_matches_topic_target`, `_row_level_id` and `practiceable_topic_ids` are unchanged; the only removed lines in `pyq_practice.py` are the three in `start_pyq_practice` that were re-wrapped to branch on the mode.

| Piece | Where |
|---|---|
| `StartPracticeBody.mode` accepts `topic_rollup` | `backend/app/api/mock_engine.py:82` |
| 422 `{detail, code: "rollup_target_not_topic"}` | `mock_engine.py:114`; `RollupTargetError` at `pyq_practice.py:76` |
| Target set: target plus active descendants through `parent_topic_id`, three levels | `rollup_target_sets`, `pyq_practice.py:644` |
| Selection: per-id level match, union, de-dupe by bank id, topic ordering and cap; authored rows over the full set with the same `same_tier_only` semantics | `select_rollup_practice_rows`, `pyq_practice.py:704` |
| Availability: expand, ask `practiceable_topic_ids`, map back | `practiceable_rollup_topic_ids`, `pyq_practice.py:778` |
| Launch branch; `exam_id` required | `start_pyq_practice`, `pyq_practice.py:912` |
| `by_topic[].practice_mode` | `pyq_learner.py:352, 371` |

`topic_rollup` is deliberately **not** a key of `_MODES` and reuses topic mode's blueprint source `pyq_practice_topic`. `mock_generated_blueprints.source` has a CHECK constraint (`supabase/migrations/231_mock_practice_blueprint_source.sql:25-30`); a new source value would need a migration, which is out of scope.

### Consumers that branch on the practice mode

| Consumer | Where | Handling of `topic_rollup` |
|---|---|---|
| Blueprint source CHECK | `supabase/migrations/231_mock_practice_blueprint_source.sql:25-30` | Stored as `pyq_practice_topic`; identical to topic. |
| Persona signal `pyq_practice_sessions_30d` | `backend/app/persona/signals.py:44-46` | Counts by source, so a roll-up counts as a topic session. |
| `template_snapshot.practice_mode` | written at `pyq_practice.py:880` | Stores `topic_rollup`. Nothing in `backend/app` or `frontend/src` reads this key for PYQ practice (the only other writers are the current-affairs attempts, `current_affairs/attempts.py:116`, `monthly.py:131`). |
| `selector_snapshot.mode` | written at `pyq_practice.py:1006` | Stores `topic_rollup`; audit trail only, no reader. |
| Marking and section label | `_build_practice_payload`, `pyq_practice.py:829` | Mode-independent: +1 / 0, no negative marking, "Practice" section. |
| TTL and clock | `pyq_practice.py` (`_ATTEMPT_TTL`), `mock_engine.py:1338-1348` | Keyed on `practice` and `duration_sec`, not on mode. Same 24h TTL, no countdown. |
| Exam phase for the blueprint | `_resolve_exam_phase`, `pyq_practice.py:804` | Branches only on `section`; roll-up takes the topic path. |
| Empty-pool diagnosis | `diagnose_empty_pool`, `pyq_practice.py:1112` | Branches only on `paper`; roll-up gets the generic 409, as topic does. |
| Attempt, review and result headers | `MockAttemptShell.jsx`, `MockReview.jsx`, `MockResult.jsx` | None reads the practice mode. |
| Analytics and mastery | section 1, gate 2(a) | No mode input. |
| Planner launch | `backend/app/api/pyq_practice_launch.py:74` | Passes its own mode; never sends `topic_rollup`. Unchanged. |
| Subject Practice Hub | `backend/app/api/subject_practice.py:257` | Hard-codes `mode="topic"`. Unchanged. |
| English drills | `frontend/src/features/study/english-drills/EnglishDrills.jsx` | Not touched. |

### Known limit
`practiceable_rollup_topic_ids` answers "at least one id in the set is practiceable", as specified. The launch freezes the newest 200 rows across the whole set and aborts if any selected row lacks options or a correct option. A parent can therefore show Practice while one malformed row in a sibling microtopic makes the launch fail with a 500. `practiceable_topic_ids` avoids this for plain topic mode by requiring every selected row to be ready; the roll-up helper does not, by design of the amendment.

---

## 4. Blast radius

| Item | Result |
|---|---|
| `verified_pyq_topic_counts` (`backend/app/exam_intelligence/coverage.py:245`) | Not edited. Consumers unchanged: `study_os/planner.py:1714`, `study_os/plan_impact.py:192`, `study_os/subjects.py:422`, `api/study_os.py:1355`, `exam_intelligence/status.py:93, 132`. |
| `practiceable_topic_ids` | Signature and body unchanged. `subjects.py:252` unaffected. New caller: `api/exam_intelligence.py:571`. |
| `select_practice_rows` / `start_pyq_practice` | No behaviour change for `paper`, `section`, `topic`. All 26 tests in `tests/study_os/test_pyq_practice.py` pass and the file is byte-for-byte unchanged. |
| Mission Control status cache (`study_os/mission_control.py:94-106, 369`) | Unaffected. `exam_intelligence_status` (`status.py:63`) does not call `verified_pyq_papers`; only `exam_intelligence_summary` does (`status.py:137`). |
| `exam_intelligence_summary.available` | Uses `bool(pyq_papers)`. An exam whose only verified papers have zero verified questions, and which has no other verified data, now reads `available=False`. |
| `_load_questions` (`generated_mock_attempt.py`) | Shared with generated mocks and current-affairs attempts. Adds one best-effort `pyq_papers` read and an additive key; a failed read freezes `None`. |
| `/pyq-summary` cost | Adds two whole-exam `mock_question_bank` probes (topic and roll-up availability) in place of the one per-paper probe it used to run. |
| Admin surfaces | Not touched. |

---

## 5. Defects

| Closed | How |
|---|---|
| D1 | Phase groups on `(phase_order, stream_id)`; `phase_key` as React key and filter value. |
| D4 | Disclosure line on the explorer; per-question source label on attempt and review. |
| D5 | `difficulty=unknown` matches NULL. |
| D6 | Subject filter is primary-only. |
| D7 | No "Untagged", "Practice-ready", per-card ready count or "Unknown" on the explorer. |
| D8 | Topic and roll-up practice send `limit:200` (this entry point only). |
| D9, D11 | One paper set across tile, list and Past papers. |
| D10 | "HIGH-YIELD" title removed; subjects sorted by count. |
| D12, D13, D14 | Label, "Show all N" toggle, no date line. |
| D15 | Multi-primary questions excluded. |
| D16 | `topics: [{id, name}]`. |
| D17 | NULL-phase questions get no bar. BY PHASE can still sum below the total; the page does not say so (F1). |
| D19 | NULL year no longer charted. |
| D21 | Paginated paper read on the L1 set. |
| D22 | `source_type` removed from `/pyqs` items. |
| D23 | Topic options come from `by_topic`; one `/pyqs` request on opening Browse. |

Partly addressed: **D2** (paper cards are gone, but Past papers still lists subject fragments as papers) and **D18** (the explorer no longer charts difficulty; the heatmap is unchanged).

Not addressed, by scope: **D3**, **D20**, **D24**.

Left as is: the Browse question card keeps its "Practice this paper" button in `paper` mode with the default limit of 100, so D8 still applies to that entry point. `ExamIntelligenceTab.jsx` still shows the heatmap's "Unknown" column and "No tagged questions yet."; L11 said no other change to that file.

---

## 6. Tests

| Command | Result |
|---|---|
| `pytest tests/exam_intelligence tests/study_os -q` on `origin/main` (baseline) | 4560 passed, 260 skipped, 1 deselected |
| Same, on this branch (after F1) | **4600 passed**, 260 skipped, 1 deselected |
| `react-scripts test --watchAll=false src/features/exams src/pages/study/mocks` (after F1) | **34 suites, 302 tests passed** |
| `eslint` on every touched frontend file | 0 errors, 1 warning (unused `waitFor` in `ExamIntelligenceTab.teaser.test.jsx`, present on main) |
| `ruff check --select F,E9` on every touched backend file | clean (the repo has no ruff config; this is a pyflakes-level check only) |
| `npm run check:study-copy` | passed |
| `npm run build` | passed |
| `npm run check:bundle-budget` (after F1) | passed, `main` 193.4 KB gzip against a 220 KB budget |

Backend tests were run on Python 3.12 in a virtualenv with `requirements.txt` minus `python-Levenshtein` (its wheel does not build in this container; the prebuilt `Levenshtein` wheel was installed instead).

New and changed test files:

| File | Tests |
|---|---|
| `backend/tests/exam_intelligence/test_pyq_learner.py` (new) | 22 |
| `backend/tests/exam_intelligence/test_pyq_summary.py` (updated) | 9 |
| `backend/tests/study_os/test_pyq_practice_rollup.py` (new) | 18 |
| `backend/tests/study_os/test_pyq_source_label_snapshot.py` (new) | 3 |
| `backend/tests/study_os/test_pyq_practice.py` (unchanged) | 26 |
| `frontend/src/features/exams/PyqExplorerSection.hub.test.jsx` (rewritten) | 17 |
| `frontend/src/features/exams/PyqExplorerSection.topicPills.test.jsx` (updated) | 6 |
| `frontend/src/features/exams/ExamIntelligenceTab.pastPapers.test.jsx` (new) | 4 |
| `frontend/src/features/exams/ExamIntelligenceTab.teaser.test.jsx` (label only) | 2 |
| `frontend/src/pages/study/mocks/components/questions/shared/QuestionSourceLabel.test.jsx` (new) | 12 |

**Not run:** the Playwright e2e suite, which needs the live stack. `frontend/e2e/flows/pyq-practice-review.spec.ts` clicked the removed paper card; it now opens Browse and launches paper practice from the seeded paper's question card. That edit is unverified.

**Not regenerated:** `docs/status/corpus-readiness.md`. This change imports, splits, re-parents and projects nothing, and there was no DB access.

Screenshots: not required.

---

## 7. Fix-up F1

1. **"Based on N of M questions." removed** from BY YEAR, BY PHASE and the subject tabs (`PyqSummaryCharts.jsx`, `PyqSubjectTopics.jsx`, `PyqExplorerSection.jsx`). It was computed in the browser from `totals.questions`, so no payload field existed only to feed it and the API is unchanged. The hub test that asserted the line now asserts its absence; the frontend test count is unchanged at 302.
2. **Learner reads fail closed.** `pyq_learner._paginate` now uses `PageWalk.verified_rows()`: every read asks for `count="exact"`, and a walk that failed or collected fewer rows than the server counted raises `IncompleteReadError` (`backend/app/exam_intelligence/pyq_learner.py`). The API handlers turn that into their empty payload with `error`; `verified_pyq_papers` returns `[]`. Three tests added in `test_pyq_learner.py`: a truncated `pyq_papers` read and a truncated `pyq_questions` read each raise from `load_learner_paper_set`, and a truncated read fails closed on `/pyq-summary` and Past papers.

Not touched: `PaperCompositionCard.jsx:318` and `CsatCompositionSection.jsx:452` carry their own "Based on N of M" lines. They predate this work and are outside the explorer.
