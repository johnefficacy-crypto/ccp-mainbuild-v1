# SYL-1 (rev 3): syllabus depth, self-mark, % covered, gated topic tree

- **Branch:** `feat/SYL-1`. Committed locally, not pushed.
- **Base:** `db33a5c` (`origin/main` is an ancestor, checked with local `git merge-base --is-ancestor`).
- **Locked decisions:** L1–L9 (project doc `claude/syllabus-progress-decisions.md`, not in this repo; the rev-3 prompt states them). Where two of them conflict, see "Reconciliations" below.
- **Migration:** `app/supabase/migrations/338_syl_1_user_topic_self_marks.sql`.

---

## Preflight

| Gate | Result | Evidence |
|---|---|---|
| P1: clean tree, descends from main | PASS | `git status --short` empty before work; `git merge-base --is-ancestor origin/main HEAD` returned 0 |
| P2: mastery writers | Known and accepted (SPINE-2). This PR adds and changes **no** code path that writes `user_topic_mastery` or `user_topic_mastery_audit` | W2 call site: `app/backend/app/api/canonical.py:2975-2981` in `review_mock` (`:2813-2814`) calls `recompute_topic_mastery` (`app/backend/app/study_os/mastery.py:155`), which writes through `_upsert(supabase, "user_topic_mastery", …)` (`mastery.py:213`, helper `:90`). `canonical.py`, `mastery.py` and `mastery_writer.py` are not in this diff |
| P3: attempt storage and topic linkage | PASS | See below |
| P4: REV-1 due-queue | **No.** `grep -rn "REV-1\|due_for_revision\|due_queue\|due-queue"` across `app/backend/app`, `app/frontend/src` and `docs` returns nothing. Weak/Revise logic is unchanged (`roadmap.py` `is_weak`, `is_revise`, `macro_state` are byte-identical) | — |
| P5: Arrange topic filter | **Absent at base.** The tab was local state, `useState("plan")` (`StudyPlan.jsx:141` at base), and the board was mounted with no props, `<PlannerBoard />` (`:704`). `PlannerBoard()` took no arguments (`PlannerBoard.jsx:31`). The only search was the palette search (`TopicPalette.jsx`), which filters candidates, not tasks. So S5 adds the `topic_id` param | — |
| P6: migration number | Highest at first authoring was `332`, so the file started as 333. It was renumbered to **338** at SYL-1-SHIP: `origin/main` then ended at `337_sec_fix_1c_revision_owner_lockdown.sql` | — |

### P3 detail

- **Attempts:** PYQ practice (paper, section and topic modes) and generated mocks are all rows in `public.mock_attempts` (`135_mock_engine_core.sql:93`). Each row points to its blueprint through `mock_attempts.generated_blueprint_id` (`175_mock_attempts_generated_blueprint.sql:22-23`).
- **Mode column:** `mock_generated_blueprints.source` (`174_mock_generated_blueprints.sql:46-47`, extended by `231_mock_practice_blueprint_source.sql:23-31`). Values:
  - `pyq_practice_paper`, `pyq_practice_section`, `pyq_practice_topic` → the `pyq` source
  - `exam_realistic`, `personalized` → the `mock` source
  - template mock (`template_id` set, `generated_blueprint_id` null — the XOR check `mock_attempts_one_source_chk`, `175:40-52`) → the `mock` source (SYL-1-FIX1)
- **Responses:** `public.mock_attempt_responses` (`135:116-129`). A response counts as answered when it has any of:
  - `selected_option_id` (MCQ)
  - `numeric_answer` (`250_integer_numeric_answer.sql:20`)
  - non-blank `answer_text` (`177_…descriptive_columns.sql:25`)
- **Topic linkage:** the frozen `question_snapshot.topic_id` and `question_snapshot.microtopic_id`, written by `_question_snapshot` (`app/backend/app/study_os/mock_engine.py:268`, keys at `:311-312`). The mastery writer uses the same frozen key (`mastery_writer.py:266-284`). No read goes to the live bank.

---

## What changed

**S1 — Self-mark ledger (L2)**
- Migration 338 creates `user_topic_self_marks` exactly as specified:
  - columns `user_id`, `topic_id → topics(id)`, `marked_at default now()`, with primary key `(user_id, topic_id)`
  - an index on `user_id`
  - row-level security on, with no policies
  - `REVOKE ALL FROM anon, authenticated`
- New routes `PUT` and `DELETE /api/study/roadmap/topics/{topic_id}/self-mark` (`api/study_os.py`). Both require auth and write with the service role.
  - Both are idempotent. PUT upserts with `ignore_duplicates`, so `marked_at` is kept. DELETE of a mark that doesn't exist is a no-op.
  - They answer 404 `topic_not_in_plan_coverage` when there is no locked coverage for an exam on the user's active plans, 503 on a failed read or write, and 422 when the id isn't a UUID.
- The only writer is `roadmap.set_self_mark` / `clear_self_mark`. It never touches mastery, and tests assert that.

**S2 — Studied derivation (L3)**, in `roadmap.py`, computed at read time:
- New `load_practice_sources` reads attempts, then each attempt's blueprint `source`, then its answered responses. It keeps only topic ids inside the roadmap universe.
- A node's `studied_sources` is drawn from `task`, `pyq`, `mock` and `self`, always listed in that order. `studied` is true when that list is non-empty; `self_marked` is true when it includes `self`.
- A signal counts only for the node it is tagged to: nothing is pushed down to children or up to parents.
- On a macro, any source makes it "studied". Only score plus audited attempts make it "mastered" — the same `macro_state` as before.

**S3 — Depth (L1)**
- The loader now walks:
  - **ancestors** fully (it used to go up one level)
  - **descendants of covered nodes**, any depth, active topics only, within the coverage subjects, bounded by `_MAX_DEPTH = 10`
- The payload renames `macros[].micros[]` (flat) to `macros[].children[]` (recursive). Every node now carries `level`, the studied fields and `children`.
- Deeper nodes carry no score, attempts or flags.
- The frontend renders the tree recursively with expand/collapse at every level. Each node gets a state chip, a "Self-marked" badge and a "Mark studied"/"Unmark" toggle. The toggle uses `aria-pressed` and goes through `useApiAction`: it updates optimistically, rolls back on failure, then quietly refetches so the backend recomputes state and Covered.

**S4 — % covered (L4)**
- The countable unit is each leaf under a macro, or the macro itself when it has no children.
- A childless macro is covered when its state is studied or mastered. A leaf is covered when `studied` is true.
- `pct_covered` is now on each subject's `rollup`. There is a new exam-level `rollup: {pct_covered, pct_mastered}`; exam `pct_mastered` is mastered macros over all macros.
- The frontend labels them "Covered N% · Mastered N%" for the exam and for each subject.

**S5 — Topic-filtered Arrange link (L5)**
- "Schedule" now links to `/app/study/plan?tab=arrange&topic_id=<id>`.
- `StudyPlan` reads `?tab=arrange[&topic_id=]` once at mount from `window.location`. Seven existing StudyPlan test files render without a router, so it can't use `useSearchParams`.
- `PlannerBoard` takes `topicId` and `onClearTopic`. It shows each day's tasks filtered to that topic, with a "Show all blocks" control.
  - Pointer and keyboard moves are translated from the filtered position to the full-board position (`boardModel.viewIndexToBoardIndex`) before they are written.
  - While filtered, the "N of max" count is hidden, because a filtered day doesn't show its real load.
- No other Arrange behaviour changed.

**S6 — Gated Subject Hub tree (L6)**
- `subject_topic_tree` now returns only topics with locked, user-scoped coverage (`load_scoped_coverage`) for an exam on the user's active plans, plus the ancestors needed to show their path.
  - No active plan → `topics: []`.
  - An explicit `?exam_id` narrows the gate to that exam, and only if it is on a plan. It can never widen it.
  - Priority comes from the explicit exam, else the target exam if it is on a plan, else the first plan exam.
  - A failed plan read raises (route answers 500) instead of falling open to the whole topic table.
- Frontend: the empty state reads "No topics from this subject are on your study plan yet." with a link to `/app/eligibility`. Nothing else was removed.

---

## Reconciliations (where the locked decisions meet)

1. **Self-mark 404 vs. toggle on every node.** S1 says to return 404 unless the topic is in locked coverage. S3 shows a toggle on every node, including descendants that have no coverage row of their own. Resolution: the scope check accepts the topic **or any ancestor** (≤ 10 hops) with locked coverage for an active-plan exam. That matches exactly the set of nodes the roadmap can show. Tests: `test_descendant_of_covered_node_can_be_marked` and `test_404_outside_plan_coverage`.
2. **Roadmap universe vs. Subject Hub.** L1 adds descendants of covered nodes to the roadmap. L6 limits the Subject Hub to covered nodes plus ancestors, with no uncovered descendants. Both are implemented as written.
3. **Macro `studied` vs. `state`.** On a macro, `studied` reflects the four sources only. `state` can still be "studied" from audited attempts with no source, as before (ROADMAP-01). Coverage for a childless macro uses `state`, so a mastered or attempted macro counts as covered.
4. **Migration FK.** `references public.topics(id)` has no `on delete` clause, exactly as specified.
5. **CLAUDE.md "every new table needs an RLS policy".** The rev-3 invariant overrides it: no client policies, writes through the service role, as SEC-FIX-1 does. Production reads and writes go through FastAPI only.

---

## Verification

| Check | Command | Result |
|---|---|---|
| New SYL-1 backend tests | `pytest tests/study_os/test_syl1_roadmap.py tests/study_os/test_syl1_self_marks_migration.py` | 39 + 3 passed |
| Updated backend tests | `pytest tests/study_os/test_roadmap.py tests/study_os/test_subject_topic_tree.py` | 30 + 13 passed |
| Mutation check | Removing the "answered" filter in `load_practice_sources` | 2 SYL-1 tests fail (empty attempt, blank text), as expected |
| Full backend suite | `pytest -q` (Python 3.12 venv, `requirements.txt`) | 12485 passed, 357 skipped, 80 deselected, 4 xfailed, 0 failed (6m40s) |
| Safe-write lint | `python scripts/lint_safe_writes.py app/backend` | OK |
| Migration, scratch Postgres 16 | Applied the self-mark migration twice (re-run as 338 at SYL-1-SHIP) on PG 16 after creating stub `topics`, `anon`, `authenticated`, `service_role`, plus default privileges that grant all to `anon`/`authenticated` (as Supabase does) | Applied twice with no error (NOTICE "already exists, skipping"); `relrowsecurity = t`; 0 policies; 0 rows in `role_table_grants` for `anon`/`authenticated`; `SET ROLE authenticated; SELECT …` → permission denied; `SET ROLE anon; INSERT …` → permission denied; indexes `user_topic_self_marks_pkey`, `idx_user_topic_self_marks_user` |
| Full frontend suite | `CI=true npx react-scripts test --watchAll=false` | 257 suites / 2741 tests passed (before the last two lint-only comment edits; the affected files were re-run green) |
| Frontend lint (changed files) | `eslint` with the CRA config | clean (`import/first` disables in two test files follow `PlannerBoard.test.jsx`). `src/pages/study/Subjects.test.js:42-43` `import/first` errors are pre-existing and untouched |
| Build + bundle budget | `npm run build && npm run check:bundle-budget` | `main` 194.9 KB gzip (budget 220 KB), passed |
| Study copy | `npm run check:study-copy` | passed |
| graphify | `graphify update .` | **not run**: `graphify` is not installed in this container |

---

## Files changed

Backend
- `app/supabase/migrations/338_syl_1_user_topic_self_marks.sql` (new)
- `app/backend/app/study_os/roadmap.py`: descendant/ancestor walk, studied sources, recursive tree, `pct_covered`, exam rollup, self-mark scope and writer
- `app/backend/app/api/study_os.py`: PUT/DELETE self-mark routes
- `app/backend/app/study_os/subjects.py`: plan-gated `subject_topic_tree`
- `app/backend/tests/study_os/test_syl1_roadmap.py` (new), `test_syl1_self_marks_migration.py` (new)
- `app/backend/tests/study_os/test_roadmap.py`, `test_subject_topic_tree.py`: updated for `children` and the gated contract

Frontend
- `app/frontend/src/pages/study/components/roadmap/SyllabusRoadmap.jsx` and its test
- `app/frontend/src/pages/StudyPlan.jsx`: Arrange deep link, needed for S5
- `app/frontend/src/features/study/components/planner-board/PlannerBoard.jsx`, `boardModel.js`, plus tests (`PlannerBoard.test.jsx`, new `boardModel.test.js`)
- `app/frontend/src/features/study/components/SubjectTopicTree.jsx`: empty state and eligibility link
- `app/frontend/src/pages/study/Subjects.test.js`: empty-state test
- `app/frontend/src/pages/__tests__/StudyPlan.arrangeLink.test.jsx` (new)

Docs
- `docs/audits/SYL-1_notes.md` (this file)

No file outside the blast radius except `StudyPlan.jsx`. It is the Arrange host, and S5's query param has to be read there.

---

## Deferred / not done

- ~~Template mock attempts not counted~~ — resolved in SYL-1-FIX1 (below).
- ~~Manual / imported mocks not counted~~ — resolved in SYL-1-FIX2 (below).
- **`pyq_practice_section`** is counted as PYQ practice. It is a PYQ-practice blueprint source (migration 231) alongside paper and topic mode.
- **Operator:** migration 338 is not applied anywhere (no live DB in this pass). Live checks to run after apply:
  ```sql
  SELECT * FROM pg_policies WHERE tablename = 'user_topic_self_marks';  -- expect 0 rows
  SELECT grantee, privilege_type FROM information_schema.role_table_grants
   WHERE table_name = 'user_topic_self_marks' AND grantee IN ('anon','authenticated');  -- expect 0 rows
  ```
  Keep this `validation_pending` until there is live proof. No operator-registry gate was created in this pass.
- `graphify update .` was not run because the tool isn't installed here.
- `docs/status/corpus-readiness.md` doesn't apply: no corpus-shape change.
- Out of scope, untouched: SPINE-2 (the W2 writer at `canonical.py:2975`), REV-1, PYQ/practice deep links, UPSC GS ingest and coverage writes, `estimated_hours`, the anon grant revoke, feature flags.


---

## SYL-1-FIX1 (2026-12-11)

**Decision T1:** template-mock answers count as studied, under the same `mock` source as generated mocks.

**P2 evidence (template mocks):**
- `start_attempt` (`app/backend/app/study_os/mock_engine.py:728`) inserts the `mock_attempts` row with `template_id` (`:792-794`, no blueprint). It inserts `mock_attempt_responses` (`:832`), each with `question_id` → `mock_question_bank` (`135:119`) and a frozen `question_snapshot` built by `_question_snapshot` (`:818`).
- That snapshot carries `topic_id` / `microtopic_id` (`mock_engine.py:311-312`), copied from `mock_question_bank.topic_id` / `microtopic_id` (`135:63-64`). This is the same linkage PYQ practice and generated mocks use.
- How the source is told apart: `mock_attempts_one_source_chk` (`175:40-52`) requires exactly one of `template_id` and `generated_blueprint_id`. A blueprint attempt takes its source from `mock_generated_blueprints.source`; a template attempt is `mock`.

**Change:** `roadmap.load_practice_sources` now selects `template_id` and maps template attempts to `SOURCE_MOCK`. An attempt with neither column set is not a source. Empty attempts (zero answered) still mark nothing, and PYQ-practice attempts stay `pyq`.

**Subject Hub gate, as implemented (confirmed; no code change):** `subject_topic_tree` (`app/backend/app/study_os/subjects.py:338`) gates on **coverage, not plan tasks**:
- plan exams come from `active_plan_exam_ids` (`roadmap.py:732`; `study_plans` rows with `status='active'`), at `subjects.py:392-396`;
- the in-scope set is `load_scoped_coverage` per plan exam, filtered to the subject (`subjects.py:424-431`). That reads `exam_topic_coverage` with `reviewer_status='locked'` (`planner.py:345`);
- ancestors are kept to render each path (`subjects.py:454-457`).

`study_tasks` is never read for the gate. Its only mention in `subjects.py` is the unrelated elective helper (`:533`).

**Tests added:**
- `test_syl1_roadmap.py`:
  - `test_template_mock_answer_counts_as_mock`
  - `test_template_mock_with_zero_answered_marks_nothing`
  - `test_template_and_generated_mocks_share_the_mock_source`
  - `test_attempt_with_neither_template_nor_blueprint_is_not_a_source` (replaces the old "template is not a source" test)
  - `test_another_users_template_mock_does_not_count`
- `test_subject_topic_tree.py`: `test_gate_is_coverage_not_plan_tasks`. A covered topic with no plan task is listed; a topic that has a plan task but no coverage is not. The earlier `test_topic_without_locked_coverage_is_hidden` and `test_pending_only_topic_is_never_listed` also cover exclusion.
- Mutation check: disabling the template branch fails `test_template_mock_answer_counts_as_mock`.
- Full suites: backend `pytest -q` 12493 passed, 357 skipped, 80 deselected, 4 xfailed, 0 failed; frontend 257 suites / 2741 tests passed.


---

## SYL-1-FIX2 (2026-12-11)

**Decision:** logged mock reviews count as studied, under the `mock` source.

**P2 evidence (logged mocks):**
- Logged mocks are `public.mock_tests` rows. `source_type` is one of `manual_log` (the default), `platform_attempt` or `imported_result` (`148_add_mock_tests_trust_model.sql:13-14`, repaired in `150_mock_tests_schema_repair.sql:12-13`). The prompt's "imported" is the value `imported_result`.
- **Link to the user:** `mock_tests.user_id` (`009_schema_sync.sql:190`, foreign key at `:198-201`).
- **Where the topic breakdowns live:** not in a json column. They are rows in `public.mock_topic_breakdowns` (`034_study_os_exam_intelligence_links.sql:53-68`), with columns `mock_test_id → mock_tests(id)`, `topic_id → topics(id)`, `correct_answers`, `wrong_answers`, `skipped_questions` and others, unique on `(mock_test_id, topic_id)`.
- **Writer:** `review_mock` replaces them from the request body's `topic_breakdowns` (`app/backend/app/api/canonical.py:2963-2972`), one row per entry, built by `_mock_breakdown_row` (`:2701-2720`).

**Change:** new `roadmap.load_logged_mock_topics`, called from `load_practice_sources`.
- **Read 1:** one query for the user's logged mocks: `mock_tests` filtered to the user and `source_type in ('manual_log','imported_result')`, paginated.
- **Read 2:** that mock's breakdowns, read in id chunks (`.in_("mock_test_id", …)`).
- A topic in the roadmap universe counts as studied (source `mock`) when `correct_answers + wrong_answers >= 1`. A missing count is treated as 0, so a skipped-only entry marks nothing.
- `platform_attempt` rows are never read here. Those attempts are counted once, from `mock_attempt_responses`.
- Any failed read raises `RoadmapReadError`, so the endpoint answers 503 rather than showing a partial tree.
- Nothing here writes, and mastery is untouched. `canonical.py` and `mastery.py` are unchanged.

**Tests added (`test_syl1_roadmap.py`):**
- `test_logged_mock_with_answers_marks_topic_studied`, run for both `manual_log` and `imported_result` (3 answered: studied, source `mock`)
- `test_logged_mock_skipped_only_marks_nothing`
- `test_one_wrong_answer_is_enough`
- `test_another_users_logged_mock_is_not_counted`
- `test_platform_attempt_mock_tests_row_is_ignored`
- `test_platform_attempt_is_not_double_counted`
- `test_logged_mock_outside_the_universe_is_dropped`
- `test_logged_mock_read_failure_is_503`

Mutation checks: removing the `source_type` filter fails the two platform-attempt tests. Loosening `>= 1` fails the skipped-only test, along with others.

Full suites: backend `pytest -q` 12502 passed, 357 skipped, 80 deselected, 4 xfailed, 0 failed; frontend 257 suites / 2741 tests passed. `scripts/lint_safe_writes.py`: OK.

---

## SYL-1-SHIP: rebase, renumber, verify

- **Rebase:** `feat/SYL-1` was rebased onto `origin/main` at `9eae8b1`. It was clean, with no conflicts.
- **Migration number:** the highest migration on main is `337` (`336` is a gap). SPINE-2's migration has not merged. The self-mark migration was renamed `333` → `338_syl_1_user_topic_self_marks.sql`, and its references were updated in the header, `test_syl1_self_marks_migration.py`, and these notes.
- **Changes on main checked for impact:**
  - `335` (TREND-1) adds `mock_tests.mode`. SYL-1 filters on `source_type` only, so it is unaffected.
  - `337` touches none of the tables SYL-1 reads or writes.
  - The set of blueprint `source` values is unchanged.
- **Mastery writes:** the diff against `origin/main` adds no line that writes `user_topic_mastery` or its audit.

**Verification after the rebase:**
- **Scratch PostgreSQL 16:** migration `338` was applied twice, and the second run was a no-op (it printed only "already exists" notices). RLS is on, there are 0 policies and 0 grants for anon/authenticated, an authenticated SELECT gives "permission denied", and an anon INSERT gives "permission denied".
- **SYL-1 targeted backend tests:** 99 passed.
- **Full backend suite** (`pytest -q`): 13294 passed, 388 skipped, 80 deselected, 4 xfailed, 0 failed.
- **Full frontend suite:** 262 suites, 2771 tests passed. `CI=true npm run build` passed. Bundle: main 194.9 KB gzip against a 220 KB budget. `check:study-copy` passed.
- **`scripts/lint_safe_writes.py`:** OK.

---

## SYL-FIX-3: credit practice to the deepest tagged node

**P1 evidence** (clean tree from `origin/main` `7a38a36`):
- **Where credit is decided.** `roadmap.load_practice_sources` (`app/backend/app/study_os/roadmap.py`) reads `mock_attempt_responses` with `snap_topic_id:question_snapshot->>topic_id` and `snap_microtopic_id:question_snapshot->>microtopic_id`. PYQ practice, generated mocks and template mocks all go through that one loop.
- **What `main` did.** The old `_response_topic_ids` credited every tag found in the universe. One answer therefore credited both the microtopic and the macro (push-up).
- **Logged mocks.** `load_logged_mock_topics` reads `mock_topic_breakdowns.topic_id`, so a logged mock credits the topic it names.
- **Where snapshots are built.** `mock_engine._question_snapshot` freezes `topic_id` and `microtopic_id` (`mock_engine.py:312-313`). The rows fed to it come from `select("*")`:
  - `generated_mock_attempt._load_questions`, used by both generated mocks and PYQ practice;
  - `mock_engine._load_questions_for_template`, used by template mocks.

  So the snapshot carries whatever the bank row holds.

**Finding (needs live data).** On `main`, an answered response whose snapshot carried an in-tree `microtopic_id` already marked that microtopic studied. The mutation check confirms this: on the old code only the two no-push-up tests fail. The live result of 0 microtopics studied from pyq/mock is therefore not explained by the crediting rule. It points to one of two data causes:
1. **The snapshots carry no `microtopic_id`.**
   - A bank row projected before migration 270 that has not been re-synced has `microtopic_id` NULL. Its microtopic tag is flattened into `topic_id`, and that alone would credit the microtopic, not the macro.
   - A post-270 question tagged at the macro has `microtopic_id` NULL and `topic_id` set to the macro.
   - Either way, the attempt froze the row as it was at attempt start.
2. **The `microtopic_id` is not in the roadmap tree.** The tree holds only active descendants of covered nodes within the covered subjects, so a microtopic that is inactive, has a different `subject_id`, or sits under an uncovered parent is left out.

Diagnostic query (read-only; run by the operator):
```sql
select r.question_snapshot->>'topic_id' as topic_id,
       r.question_snapshot->>'microtopic_id' as microtopic_id,
       count(*)
from mock_attempt_responses r
join mock_attempts a on a.id = r.attempt_id
where a.user_id = '<user>' and (r.selected_option_id is not null
      or r.numeric_answer is not null or nullif(trim(r.answer_text), '') is not null)
group by 1, 2 order by 3 desc;
```

**Change:**
- `_response_topic_ids` is replaced by `_response_credit_node`. One answered response now credits ONE node: `microtopic_id` if it is in the tree, else `topic_id` if that is in the tree, else nothing. The macro is not also credited from the same response.
- Logged mocks are unchanged.
- Nothing is written, and there is no migration.

**Tests:** 10 added to `test_syl1_roadmap.py` (62 in the file, all passing):
- a PYQ microtopic answer credits the microtopic only;
- `pct_covered` rises;
- a macro-only tag credits the macro;
- a microtopic outside the tree falls back to the macro;
- neither tag in the tree credits nothing;
- an unanswered response credits nothing;
- generated and template mocks follow the same rule (parametrised);
- a template micro answer does not credit the macro;
- a logged mock still credits the topic it names.
