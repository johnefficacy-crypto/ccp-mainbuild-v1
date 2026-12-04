# ENG-INV-1: English Studio discovery

Read-only inventory of everything in `ccp-mainbuild-v1` that an English Studio would reuse or extend. In scope: the Drill Engine, the Reading Lab, the Writing Studio (essay and précis) and one shared mastery spine. Letters and emails are out of scope and were not investigated.

- **Repository state.** Branch `investigate/eng-inv-1-english-studio`, cut from `main` at `e48ec93372b9558c6af513a04d16d284af9f9f47`.
- **Method.**
  - Read `AGENTS.md` first.
  - Consulted the graphify map (`graphify-out/GRAPH_REPORT.md`; `graphify-out/wiki/index.md` is a placeholder stub) to find modules.
  - Then read source, migrations and tests.
  - No code was executed against any environment: no database calls, no API calls, no scripts.
  - Counts over repository files were made by reading local files only; each such command is listed under "Commands run".
- **Graph staleness.** `GRAPH_REPORT.md` was built from commit `3af5946f` (2026-09-23), which predates HEAD. It was used only to locate modules; every claim below cites current source.
- **Evidence rule.** Every finding cites `path:line` at the commit above. `NOT FOUND` rows list the searches that were run. Findings state what exists. Opinions appear only in the labelled "Gaps" section at the end.
- **Status legend.**
  - `EXISTS`: present and wired.
  - `PARTIAL`: present but incomplete or not wired end to end.
  - `NOT FOUND`: searched and absent.
  - `NOT RENDERED` / `NOT USED`: defined but not consumed.

Sections follow the brief's priority order. All sections are complete; none is marked PARTIAL.

---

## 1. Drills page (PR #1221): current mechanics

### 1a. Frontend files, and the module ↔ microtopic map

| item | status | evidence path:line | note |
|---|---|---|---|
| Route `/app/study/english-drills` | EXISTS | `app/frontend/src/routes/appRoutes.jsx:23`, `:140` | Lazy route under `StudyShell`. Not in the sidebar. |
| Entry point: Learning hub card | EXISTS | `app/frontend/src/pages/study/StudyLearningHub.jsx:69-72` | Card key `english-drills`. |
| Page wrapper | EXISTS | `app/frontend/src/pages/study/EnglishDrills.jsx` (19 lines) | Renders the feature component. |
| Feature component | EXISTS | `app/frontend/src/features/study/english-drills/EnglishDrills.jsx` (834 lines) | Views: overview `:201-262`; module `:265-317`; practice set `:320-516`; parajumble `:605-713`; verdict walk `:716-833`. |
| Pure helpers | EXISTS | `…/english-drills/drillEngine.js` (110 lines) | `scopeModules` `:15`, `weakestModule` `:44`, `matchArrangement` `:62`, resume pointer `:88-110`. |
| Sound and shake | EXISTS | `…/english-drills/drillSound.js` (59 lines) | Web Audio tones. Client-only. |
| Module map: one declared file | EXISTS | `…/english-drills/drillModules.js:22` (`ENGLISH_SUBJECT_ID`), `MODULES` `:24-158` | 8 modules: `pj` `:26`, `err` `:40`, `imp` `:50`, `cloze` `:60`, `rc` `:77`, `voc` `:93`, `ce` `:110`, `sc` `:137`. Only `pj` sets `sequence: true` (`:33`). |
| 58 mapped / 13 excluded / 71 total | EXISTS | `…/EnglishDrills.test.jsx:110-112` | The test asserts 58 mapped, 71 unique, and 58+13=71. |
| Exclusion list | EXISTS | `…/drillModules.js:160-174` | Reasons quoted below. |

Exclusion reasons, verbatim from `drillModules.js:161-173`:

| line | label | reason |
|---|---|---|
| 161 | Cohesion | `writing assessment` |
| 162 | Conclusion | `writing assessment` |
| 163 | Content Relevance | `writing assessment` |
| 164 | Essay Writing | `writing assessment` |
| 165 | Format Rules | `writing assessment` |
| 166 | Letter and Report Writing | `writing assessment` |
| 167 | Précis Writing | `writing assessment` |
| 168 | Topic Sentence | `writing assessment` |
| 169 | Word Limit | `writing assessment` |
| 170 | Written answers to a passage | `descriptive, not MCQ` |
| 171 | Barriers to communication | `business communication` |
| 172 | Communication register by relationship | `business communication` |
| 173 | Tools of communication | `business communication` |

### 1b. Backend routes the page calls (request / response)

| # | call (client site) | handler | request | response |
|---|---|---|---|---|
| 1 | `GET /api/study/topics?subject_id=<English>` (`EnglishDrills.jsx:61,92`) | `get_topics`, `app/backend/app/api/study_os.py:1302` | query `subject_id`, optional `exam_id` | `{items, exam_id, subject_id, trust_status}` (`:1395-1400`). Each item (`:1372-1393`): `subject_id, subject, topic_id, topic, parent_topic_id, topic_level, mastery_score, exam_priority_score, is_high_yield, verified_pyq_count, revision_due, error_pattern_count, next_action, evidence_count, trust_status`. |
| 2 | `POST /api/study/subjects/{English}/practice/start` (`EnglishDrills.jsx:377-380`) | `start_subject_practice`, `app/backend/app/api/subject_practice.py:71-72`; `_handle_topic_pyq` `:133-144`; `_launch_topic_pyq` `:242-270` | `StartSubjectPracticeRequest {mode, topic_id, include_other_tier=false}` (`:63-68`) | `{kind:"pyq_practice", route, attempt_id}` (`:139-144`). 422 if the topic is not in the subject's scoped coverage (`:252-255`). 409 `"No verified practice set yet for this topic."` (`:268-269`). |
| 3 | `GET /api/study/mocks/attempts/{id}` (`EnglishDrills.jsx:343`) | `read_attempt`, `app/backend/app/api/mock_engine.py:153`; `get_attempt`, `app/backend/app/study_os/mock_engine.py:771` | — | `{attempt_id, status, expires_at, time_remaining_sec, questions[], …}`. Per-question fields `:791-819`: `question_id, question_text, question_type, marks, negative_marks, options, stimuli, section_id, source_kind, pyq_year, pyq_source_type, sequence, selected_option_id, numeric_answer, is_marked_for_review, is_visited, time_spent_sec, section_index`. |
| 4 | `POST …/attempts/{id}/answer` (`EnglishDrills.jsx:330`, via `useAnswerSync`) | `api/mock_engine.py:180`; `save_answer`, `study_os/mock_engine.py:869` | `AnswerBody {question_id, selected_option_id, numeric_answer, is_marked_for_review, client_seq, time_spent_sec}` (`api/mock_engine.py:65-73`) | `{"ok": true, "idempotent": false}` (`study_os/mock_engine.py:965`). No grade is returned. |
| 5 | `POST …/attempts/{id}/submit` (`EnglishDrills.jsx:421`) | `api/mock_engine.py:225`; `submit_attempt`, `study_os/mock_engine.py:1205` | `SubmitBody {claimed_answered_count}` (`api/mock_engine.py:76-77`) | Result summary. Scoring runs in `_finalize_submission` (`study_os/mock_engine.py:1023`). |
| 6 | `GET …/attempts/{id}/review` (`EnglishDrills.jsx:334`) | `api/mock_engine.py:320`; `get_review`, `study_os/mock_engine.py:1569` | — | Per question (`:1658-1679`): `question_id, attempt_order, question_snapshot, selected_option_id, numeric_answer, is_correct, error_type, explanation, common_trap, solution_strategies, pyq_explanation, time_spent_sec`. |

How the topic-practice set is selected:
- `select_practice_rows` (`app/backend/app/study_os/pyq_practice.py:366`) reads `mock_question_bank` rows with `reviewer_status ∈ (verified, published, live)` (`:41`).
- It matches the topic on `topic_id` or `microtopic_id` (`:395`) and filters to `exam_id = <exam>` (`:400`).
- It keeps only unexpired rows whose projection is active (`:419`) and unions authored rows (`:426-429`).
- The set is capped at `_PRACTICE_LIMIT = 100` (`subject_practice.py:48`).
- The template marks the attempt `practice: True` (`pyq_practice.py:879`) and sets `negative_marking: False` (`:897-898`).

### 1c. Where answers are withheld until submit

| item | status | evidence path:line | note |
|---|---|---|---|
| Attempt read omits the key | EXISTS | `app/backend/app/study_os/mock_engine.py:791-819` | `questions_out` has no `correct_option_id`, `explanation` or `common_trap`. The snapshot holds them (`:286`, `:291`, `:293`). |
| Parajumble order withheld | EXISTS | `study_os/mock_engine.py:810`; `app/backend/app/study_os/sequence_order.py:155` | `public_sequence` returns segments and per-option orders without `correct_order`. |
| Answer save does not grade | EXISTS | `study_os/mock_engine.py:869-965` | Returns `{ok, idempotent}` only. |
| Grading happens only at submit, for all questions together | EXISTS | `study_os/mock_engine.py:1023-1090` (`_finalize_submission`); per-row grader `_grade_response` `:997-1020` | Writes `is_correct` / `marks_awarded` on each `mock_attempt_responses` row (`:1078`, `:1090`). |
| Review and result gated on `submitted` | EXISTS | `study_os/mock_engine.py:1571-1572` (review); `:1290-1291` (result) | `ValueError` becomes 400 (`api/mock_engine.py:330-331`). |
| Per-question grade route in mock engine / topic / PYQ practice | NOT FOUND | Route list `app/backend/app/api/mock_engine.py:94-334` | Searched `@router.(post\|get\|put\|patch)("…(answer\|grade\|check\|reveal\|verify\|respond\|submit)…")` across `app/backend/app/api` (non-admin). Hits: mock_engine answer/submit; current-affairs answer/submit; writing/descriptive/calc-gym submit; unrelated payments, community and onboarding routes. |
| Current-affairs answer route | EXISTS (save only) | `app/backend/app/api/current_affairs_practice.py:50`; `app/backend/app/current_affairs/attempts.py:209-226` | Saves the answer. Scoring happens on submit through an RPC (`attempts.py:230-234`). |
| Trap drill: the only instant per-question verdict | EXISTS (client-graded) | Payload ships `correct_option_id`: `app/backend/app/exam_intelligence/trap_drill.py:83-92`, `:121`. Attempts accept a client-supplied `is_correct`: `trap_drill.py:401-414`. Routes `app/backend/app/api/exam_intelligence.py:891`, `:969` | The answer key is sent to the browser before answering. The server does not grade. |

What a grade-one-question route in practice mode would touch. These are facts about the existing objects, not a design:
- The answer key is stored per response row. Each `mock_attempt_responses` row holds its own frozen `question_snapshot`, with `correct_option_id` (`mock_engine.py:286`), `explanation` (`:291`), `common_trap` (`:293`) and `sequence.correct_order` (`:355-361`). A per-row read by `(attempt_id, question_id)` touches only that question's key.
- The grader is per-row and pure: `_grade_response(snap, r)` (`:997-1020`).
- Ownership is checked by `_fetch_attempt(…, user_id, …)`, which filters on `user_id` (`:1297-1309`).
- Practice attempts are distinguishable from mocks by the template's `practice: True` (`pyq_practice.py:879`) and `negative_marking: False` (`:897`).
- Submit re-grades every row and overwrites `is_correct` / `marks_awarded` (`mock_engine.py:1060-1100`, write loop from `:1090`). Analytics then run (`:1249`) and mastery is written from the persisted rows (`api/mock_engine.py:246-260`).

### 1d. Parajumbles

| item | status | evidence path:line | note |
|---|---|---|---|
| Segment rendering (N from data) | EXISTS | `EnglishDrills.jsx:605-713` (`SequenceAnswer`); rows `:634-691` | Renders `q.sequence.segments`; there is no fixed 4. Drag `:647-665`, tap-swap `:666-673`, keyboard `:674-679`. |
| Arrangement → option | EXISTS | `EnglishDrills.jsx:613-621`; `drillEngine.js:62` (`matchArrangement`) | Compares the arrangement with `option_orders[optionId]`. A match is saved as `selected_option_id`. With no match the page shows a note and saves nothing (`:615-617`). |
| MCQ fallback when no order exists | EXISTS | `EnglishDrills.jsx:539-552` | Fallback copy `:546-549`. |
| Review shows the correct order | EXISTS | `EnglishDrills.jsx:769-780` | Reads `snapshot.sequence.correct_order`, which only the review route returns. |
| `metadata.correct_order` read | EXISTS | `app/backend/app/study_os/generated_mock_attempt.py:219`, `:232`, `:238-265` (`_load_sequence_records`, fail-soft) | Reads `pyq_questions(id, metadata)` at freeze time. |
| Validation and freeze | EXISTS | `study_os/mock_engine.py:352-361`; `sequence_order.py:42-75` (digest), `:81-112` (`validate_record`), `:114-153` (`freeze_sequence`) | Requires `verified: true`, a matching digest, permutations, distinct orders and agreement with the frozen `correct_option_id`. Otherwise `None` and the question renders as MCQ. |
| `scripts/backfill_sequence_order.py` | EXISTS | `scripts/backfill_sequence_order.py` | See the summary below. |

`scripts/backfill_sequence_order.py` summary:
- **Inputs.** Environment `CCP_API_BASE` and `CCP_ADMIN_JWT`. Topics default to `PARAJUMBLE_TOPIC_IDS` (`:92-95`). It reads `GET {CMS}/pyq-question-topic-tags?topic_id&reviewer_status=verified` (`:362`) and question plus options (`:349-355`).
- **Derivation.** `derive` (`:195-241`) and `split_segments` (`:163-192`). Flags: `no_option_marked_correct`, `multiple_options_marked_correct`, `option_not_an_order`, `option_repeats_a_label`, `options_disagree_on_labels`, `two_options_name_one_order`, `label_missing_in_stem`, `label_marker_ambiguous`, `empty_segment`, `fixed_sentence_in_segment`, `instruction_in_last_segment`, `too_few_segments`, `winning_option_not_an_order` (`:170-230`).
- **Output.** A worksheet CSV. The first 9 columns match the existing review worksheets, plus `topic_id, segment_count, stem, segments, winning_option_text, derived_order, option_orders` (`:99-104`). Default `decision` is blank.
- **Apply guards.**
  - Only `decision=verified` rows are applied (`:105`).
  - A question no longer verified is refused (`:400`).
  - Each row is re-derived from live data; drift is refused (`:408` order, `:411` segments).
  - The new record must pass runtime validation (`:415`).
  - Existing metadata is merged (`:418`), then a CMS PATCH (`:422`).
  - Dry run unless both `--apply` and `--confirm` are given (`:457-459`).
  - CMS writes also need `ADMIN_STUDY_OS_ENABLED` on the server (`app/backend/app/api/admin_exam_intel_cms.py:78-83`).
- **Run status.** Unknown from the repo (operator question 1).

### 1e. How "Not in your exam" is decided

| item | status | evidence path:line | note |
|---|---|---|---|
| Client rule | EXISTS | `drillEngine.js:15-41` | A mapped topic id absent from the `/api/study/topics` items is counted as `notLocked`. A module with zero locked topics shows "Not in your exam" (`EnglishDrills.jsx:236-237`). A locked topic with `verified_pyq_count == 0` shows "No verified questions yet" (`:238-239`, `:302-306`). |
| Source of `items` | EXISTS | `study_os.py:1351-1353` | `load_scoped_coverage(user, exam)` (`app/backend/app/study_os/planner.py:652`), filtered to `subject_id`. Locked, elective-scoped coverage. |
| Server re-check at launch | EXISTS | `subject_practice.py:252-255`; `app/backend/app/study_os/subjects.py:119` | `locked_topic_ids_for_subject` reads the same scoped coverage. |
| `verified_pyq_count` semantics | EXISTS | `study_os.py:1355`, `:1387` | From `verified_pyq_topic_counts`, which counts primary verified tags (AGENTS.md §"verified_pyq_topic_counts"). This is not the number of projected, practiceable rows, so a topic can show a count and still return 409 at launch. |

## 2. Question data model as code uses it

### 2a. `mock_question_bank` columns read by learner-facing code

| item | status | evidence path:line | note |
|---|---|---|---|
| Table | EXISTS | `app/supabase/migrations/135_mock_engine_core.sql:58-78` | Base columns. |
| Later columns | EXISTS | `136_mock_question_workflow.sql:58`, `:128-139` (`reviewer_status`, `valid_*`, `question_group_id`…); `159_mock_question_provenance.sql:41-54` (`common_trap`, `source_url`…); `161_mock_pipeline_gate.sql:41` (`source_kind`); `183_pyq_mock_projection_bridge.sql:41-45` (`pyq_question_id`, `pyq_paper_id`, `pyq_year`); `229_pyq_projection_stimulus_fidelity.sql:37` (`section_id`); `250_integer_numeric_answer.sql:14` (`numeric_answer`); `309_mock_question_bank_authored_metadata.sql:33` (`metadata jsonb`) | |
| Selection read | EXISTS | `pyq_practice.py:380-384` | `id, pyq_question_id, pyq_paper_id, section_id, topic_id, microtopic_id, exam_id, reviewer_status, valid_until, pyq_year`. |
| Freeze read | EXISTS | `generated_mock_attempt.py` `_load_questions` (`select("*")`); snapshot fields `study_os/mock_engine.py:280-361` | Copied into the snapshot: `id, question_text, question_type, correct_option_id (:286), numeric_answer, explanation (:291), common_trap (:293), topic_id, microtopic_id, difficulty, source_type, expected_time_sec, exam_id, subject_id, source_kind, pyq_year, pyq_question_id, pyq_paper_id, pyq_source_type (:312), section_id (:318), stimuli (:319-329), options (:332-349), sequence (:355)`. |
| Option columns | EXISTS | `mock_engine.py:332-349`; `229:44-45` (`source_label`, `display_order`); `307_mock_question_options_pyq_option_id.sql` (`pyq_option_id`) | Ordered by `_ordered_options` (`mock_engine.py:217`). |
| Projection writes `question_type='mcq'` for every PYQ | EXISTS | `307_mock_question_options_pyq_option_id.sql:630`, `:646` | Insert and update paths. `explanation` is set from `pyq_questions.explanation_text` (`:633`, `:649`). |

### 2b. `metadata` keys read or written by code for English questions

| key | status | evidence path:line | note |
|---|---|---|---|
| `pyq_questions.metadata.correct_order` | EXISTS | read: `generated_mock_attempt.py:238-265`; schema and validation: `sequence_order.py:33`, `:81-112`; written by `scripts/backfill_sequence_order.py:418-422` | Record keys: `version, verified, order, segments, lead, tail, option_orders, correct_pyq_option_id, verified_by, verified_at, worksheet, source, digest` (`scripts/backfill_sequence_order.py:244-262`). |
| `mock_question_bank.metadata.rubric_level` | EXISTS | `app/backend/app/admin/authored_content.py:10`, `:36`; `app/backend/app/api/admin_mocks.py:124`, `:152` | `L1`–`L4`. Authored rows only. No learner read found. |
| `mock_question_bank.metadata.stimulus_group` | EXISTS | `authored_content.py:10-17`, `:50-53`; read `generated_mock_attempt.py:204-208` | Authored case sets: N rows share a group key, each with its own stimulus copy. |
| `mock_question_bank.metadata.exam_tier` | EXISTS | `authored_content.py:11`; read `app/backend/app/exam_intelligence/authored_scope.py:345-347` | `foundation` / `officer` (REG-CORPUS-04). |
| `topics.metadata.exams` | EXISTS | `authored_scope.py:12-13`, `:26`, `:300-311` | English topics carry no `exams` key ("body-agnostic", `authored_scope.py:26`). |
| Projection's use of `pyq_questions.metadata` | NOT USED | Selected as `q_metadata` (`307:233`); no other reference in 307 | Searched `q_metadata` and `v_q.metadata` in `307_mock_question_options_pyq_option_id.sql`. |

### 2c. `question_type` values and where each renders

| item | status | evidence path:line | note |
|---|---|---|---|
| `mock_question_type` enum | EXISTS | `135_mock_engine_core.sql:29` (`mcq, integer, msq`); `176_mock_question_type_descriptive_values.sql:19-22` (`descriptive, essay, precis, letter`) | 176's header says the consuming columns "land in later PRs" (`176:15`). |
| `mcq` | EXISTS | `app/frontend/src/pages/study/mocks/components/questions/QuestionRenderer.jsx:15` → `MCQSingle`; drills `EnglishDrills.jsx:558-597` | The only value written by projection (`307:630`). Graded at `mock_engine.py:1008-1014`. |
| `integer` | EXISTS | `QuestionRenderer.jsx:15` → `NumericalAnswer`; graded `mock_engine.py:1006-1007` | |
| `msq` | PARTIAL | `QuestionRenderer.jsx:15` → `MCQMulti` | No grader branch: scored `unattempted`, fail-closed (`mock_engine.py:1015-1020`). |
| `descriptive / essay / precis / letter` (mock enum) | NOT RENDERED | No key in `QuestionRenderer.jsx:15`, so unknown types fall back to `MCQSingle` (`:13-14`, `:17-18`) | Ungraded by `_grade_response` (`:1015-1020`). The descriptive surface uses `pyq_questions.question_type='descriptive'` instead (`app/backend/app/study_os/descriptive.py:4`, `:39`). |
| `pyq_questions.question_type` | EXISTS | `app/supabase/migrations/032_pyq_question_intelligence.sql:50-51` | `mcq, numerical, descriptive, caselet, matching, other` (a different enum). |

### 2d. `question_group_id`, case sets and passages

| item | status | evidence path:line | note |
|---|---|---|---|
| `question_group_id` column | EXISTS | `136_mock_question_workflow.sql:134` → `mock_question_groups` `:32-37` | |
| Learner-facing read of `question_group_id` | NOT FOUND | Only writer `app/backend/app/admin/mock_questions.py:707-745` (`link_translation`) | Searched `question_group_id\|mock_question_groups` in `app/backend/app` (non-test) and `app/frontend/src`. Its use is translation linking, not case sets. |
| Passages for projected PYQs | EXISTS | Table `mock_question_stimuli` `229:49-59`; frozen into the snapshot `mock_engine.py:319-329` | Rendered by `QuestionStimuli` in mocks (`QuestionRenderer.jsx:23`) and `Passage` in drills (`EnglishDrills.jsx:518-533`). Each question carries its own copy. |
| Authored case sets | EXISTS | `authored_content.py:13-17`; fail-closed passage read `generated_mock_attempt.py:204-215` | Grouped by `metadata.stimulus_group`, with no cross-row FK. |

### 2e. Explanations served to learners

| item | status | evidence path:line | note |
|---|---|---|---|
| Flat `explanation` | EXISTS | Bank column (`135:71`) ← `pyq_questions.explanation_text` at projection (`307:633`, `:649`); frozen `mock_engine.py:291`; served on review `:1667` | No reviewer filter of its own. It inherits the bank row's selection gate (`pyq_practice.py:41`). |
| Structured `pyq_explanation` | EXISTS | `app/backend/app/study_os/pyq_explanations.py:199-215` (`_verified_rows`, `.eq("reviewer_status","verified")` `:210`); wired at `mock_engine.py:1610-1620`, `:1674` | A live read at review time, not frozen. Mock-authored explanations come via `explanations_for_mock_questions` (`pyq_explanations.py:280`). |
| Both on the drills page | EXISTS | `EnglishDrills.jsx:807-812` | Shows `explanation` and then `PyqExplanationPanel`. |

### 2f. Any field below microtopic: grammar rule, error / trap type, concept, skill

| item | status | evidence path:line | note |
|---|---|---|---|
| Tag roles on PYQ topic tags | EXISTS | `032_pyq_question_intelligence.sql:96-97` | `tag_role ∈ primary, secondary, prerequisite, trap, calculation_layer, conceptual_layer`. Counts are primary-only (AGENTS.md). |
| Option-level trap patterns | EXISTS | `pyq_option_patterns`, `032:110-118` | `pattern_type ∈ repeated_value, common_trap, approximation, extreme_value, formula_confusion, chronology_trap, concept_confusion, elimination_pattern, other`. Used by the trap drill (`trap_drill.py:102-112`). |
| Free-text trap note | EXISTS | `mock_question_bank.common_trap` `159_mock_question_provenance.sql:45`; review UI `CommonTrap.jsx` | |
| Learner error classification | EXISTS | `mock_attempt_response_classification.error_type`, `137_attempt_analytics.sql:46-52`; rules `app/backend/app/study_os/attempt_analytics/classifier.py:14-23` | `correct, silly_mistake, concept_gap, option_trap, calc_error, time_pressure_unattempted, knowledge_gap, marked_unanswered`. Behavioural classes, not grammar rules. |
| Topic level `concept` | See §6 | `pyq_practice.py:90` (comment: "topics.level is topic -> microtopic -> concept"); §6 has the full search | |
| Grammar-rule field on objective questions | NOT FOUND | | Searched `grammar_rule\|rule_id\|skill_id\|skill\b\|concept_id` in `app/backend/app` and `app/supabase/migrations`. Writing practice's issue taxonomy is covered in §4. |

## 3. Mastery spine (objective / practice path)

| item | status | evidence path:line | note |
|---|---|---|---|
| Store | EXISTS | `user_topic_mastery`, `033_exam_topic_analytics_snapshots.sql:36-50` | One row per (user, exam?, phase?, topic). `mastery_score` 0–100, plus accuracy / speed / retention columns. |
| Writer RPC | EXISTS | `apply_mock_mastery_delta`, `145_mock_attempt_jobs.sql:60-110` | Writes the global row (`exam_id IS NULL`, `:88`, `:98-101`) and an audit row (`:106`). Idempotent per (user, topic, attempt). |
| Second writer (manual mocks only) | EXISTS | `recompute_topic_mastery`, `app/backend/app/study_os/mastery.py:155`; reads `mock_tests` `:125`; only caller is `POST /api/study/mocks/{mock_id}/review`, `app/backend/app/api/canonical.py:2465` (call `:2628`) | It aggregates `mock_topic_breakdowns`. Their only insert site is `canonical.py:2625` (manual mock logs). No engine or drill attempt inserts breakdowns: searched `mock_topic_breakdowns` insert/upsert in `app/backend/app`. Prior context: `workbench/investigations/MASTERY-SCOPE-01_discovery.md`. |
| Computation | EXISTS | `app/backend/app/study_os/mastery_writer.py:104-188`; `mastery_engine/mastery_delta.py:62-80` | Per-topic weighted accuracy against current mastery, a cap of ±0.15 unit (`mastery_writer.py:29`, `:299-311`) and a trust weight (`:35-43`). |
| Floors | EXISTS | `mastery_writer.py:68-69` | `MIN_ANSWERED_QUESTIONS_PER_ATTEMPT = 5` and `MIN_ANSWERED_QUESTIONS_PER_TOPIC = 2`. The whole attempt's deltas are dropped below the first (`:152-167`); the topic floor is `:177`. |
| Trigger | EXISTS | Submit route `app/backend/app/api/mock_engine.py:246-282`; retry path `study_os/mock_engine.py:2091-2110` | Runs for every submitted `mock_attempts` row, practice included. No `practice` filter was found in `attempt_evidence.load_mock_attempt_evidence` (`app/backend/app/study_os/attempt_evidence.py:80-135`), whose docstring says PYQ-practice attempts "funnel through here" (`:8-10`). |
| Topic id the delta lands on | EXISTS | `attempt_evidence.py:121-128`; `mastery_delta.py:62-80` | Keyed on snapshot `topic_id`. For projection rows re-synced under migration 270, a microtopic tag stores `topic_id = PARENT` and `microtopic_id = tag` (`pyq_practice.py:207-211`; `270_pyq_projection_microtopic_fidelity.sql:13-16`). By code, a drill answer on such a row credits the parent topic, not the microtopic that `/api/study/topics` shows. Row state is live data (operator question 4). |
| `FF_MOCK_MASTERY_WRITES` | EXISTS | Read `mastery_writer.py:520-522`, default `off`; allowlist `FF_MOCK_MASTERY_LIVE_USER_IDS` `:525-560` | `off`: nothing (`:111-112`). `shadow`: `mock_mastery_shadow` only (`:181`; table `144_mock_mastery_dark_launch.sql:1`). `live`: also the RPC, `user_topic_error_patterns` and correction tasks (`:183-188`). `live` for a user not on the allowlist becomes `shadow`. The mode is pinned per attempt (`study_os/mock_engine.py:1848-1880`). |
| Drill answers feed mastery when the flag is on | EXISTS (by code) | Above rows | Subject to the 5-answer and 2-per-topic floors and to the topic-id keying above. |
| How `/api/study/topics` reads mastery | EXISTS | `planner.py:741-800` (`_load_user_signals_ex`) | Reads `user_topic_mastery` by `topic_id`; an exam-scoped row wins over the global one (`:746-747`). |
| `writing_mastery_outbox` into the same store | NOT the same store | `app/supabase/migrations/209_*.sql:1364-1384` (inserts into `user_topic_mastery_evidence` and `writing_mastery_shadow`); `app/backend/app/study_os/writing_practice/mastery_flag.py:20`, `:41-46` (`live` becomes `shadow`) | No write to `user_topic_mastery` from writing practice: searched `user_topic_mastery` in `app/backend/app/study_os/writing_practice/`. Topic ids: the prompt's `topic_id`/`microtopic_id`, and per-issue microtopics from `writing_issue_type_microtopic_map`, which targets legacy slugs (§4c, §6). Details in §4h. |

---

## 4. Writing practice and evaluators

Path prefixes used in this section:
- `WP/` = `app/backend/app/study_os/writing_practice/`
- `M/NNN` = `app/supabase/migrations/NNN_*.sql`
- `SEED/` = `app/supabase/seeds/writing_prompts/`
- `T/` = `app/backend/tests/study_os/`

### 4a. Task types, précis, word limits, source passage

| item | status | evidence path:line | note |
|---|---|---|---|
| `exercise_type` enum (10 values) | EXISTS | `M/205:102-105`; `app/backend/app/api/content_studio.py:82-86` | `sentence_construction, sentence_correction, vocabulary_in_context, sentence_rewrite, sentence_reconstruction, paragraph_writing, summary_writing, precis_practice, essay_practice, letter_practice`. Letter practice is out of scope. |
| Types that can launch today | EXISTS: `sentence_construction` only | `M/226` `cms_writing_runtime_ready_types()` `:70-74`; Python mirror `WP/subject_launch.py:18-20` | Other types are blocked by the readiness gates in 226. |
| Précis | PARTIAL | Enum `M/205:104`; launch label `WP/launch.py:20`; rubric routing `WP/evaluation_worker.py:38-41`; evidence tiering `WP/evidence_deriver.py:53-59` | Cannot launch (226 gate). There are 0 précis prompts in the seed (§4f) and no précis-specific evaluator logic. |
| Word limit | PARTIAL | Columns `min_words`/`max_words` `M/205:111-112`; check in `WP/constraints.py`, `WP/deterministic.py` (called from `app/backend/app/api/writing_practice.py:549-561`) | Violations are stored in the deterministic result only. The live evaluator never emits the `word_limit` issue type (§4b). |
| Exam-level length / format requirements | PARTIAL (schema only) | `exam_descriptive_requirements`, `M/205:143-150` (`minimum_words`, `maximum_words`, `required_sections`, `format_rules`, `evaluation_dimensions`) | No backend reader: searched `exam_descriptive_requirements` in `app/backend/app`. No seed rows found. |
| Compression ratio | NOT FOUND | — | Searched `compression\|paragraph_count` in `WP/`, `app/backend/app/api/writing_practice.py`, `content_studio.py`, writing migrations and `SEED/`. It appears only in `docs/architecture/english-writing-practice.md`. |
| Source passage | PARTIAL | A single `source_text` column (`M/205:107`) | Used as the sentence to correct or preserve. No passage concept: searched `source_passage\|passage_text`. |

### 4b. Evaluator output shape

| item | status | evidence path:line | note |
|---|---|---|---|
| Live language evaluator | EXISTS (deterministic mock) | `WP/language_evaluator.py:461-476` (`get_language_evaluator` always returns `MockLanguageEvaluator`) | A non-`off` flag logs a warning and still uses the mock (`:469-475`). |
| `LanguageIssueOut` | EXISTS | `WP/language_evaluator.py:150-173` | `issue_type, span_start_utf16, span_end_utf16, quoted_text, original_text, suggested_text, explanation, severity, predecessor_issue_event_id`. Spans are UTF-16 offsets. |
| `LanguageResult` | EXISTS | `WP/language_evaluator.py:192-229`; version `lang-mock-v2` `:33` | Persisted as `writing_evaluations.language_result`. |
| Issue types the mock actually emits | PARTIAL | `WP/language_evaluator.py:248-380` | 4 of 19: `punctuation`, `informal_usage` (small lexicon `:143`), `subject_verb_agreement` (fixed word pairs `:328`), `run_on_sentence` (over 45 words, `:147`). |
| Full issue-type set (19) | EXISTS | `WP/language_evaluator.py:118-138`; DB checks `M/205:308-312`, `:406-410`, `:776-780` | `sentence_fragment, run_on_sentence, subject_verb_agreement, tense, article, preposition, pronoun_reference, modifier, spelling, punctuation, word_choice, collocation, redundancy, informal_usage, cohesion, logical_order, off_topic, word_limit, format_violation`. |
| Severity | EXISTS | `WP/language_evaluator.py:140`; `M/205:322` | `advisory, should_fix, must_fix`. |
| Issue type → error category | EXISTS | `M/209:50-77`; allowed set `M/205:358-360` | The projection maps each issue type to a canonical error category. |
| Shadow LLM result | EXISTS (telemetry only) | `WP/semantic_evaluator.py:107-128`, `:196-209`; reached only via `get_semantic_shadow_evaluator` (`WP/language_evaluator.py:444-455`) | The LLM returns no spans. Spans are re-derived from `quoted_text` (`WP/semantic_evaluator.py:428-444`). Output goes to `writing_language_evaluator_runs` (`M/235`) and never to the canonical completion RPC (`WP/language_evaluator.py:432-437`). |
| `RubricResult` / `DeterministicResult` | EXISTS | `WP/rubric_evaluator.py:29-72`; `WP/deterministic.py:54-86` | |

### 4c. Error category → English microtopic

| item | status | evidence path:line | note |
|---|---|---|---|
| `writing_issue_type_microtopic_map` | EXISTS | Table `M/205:774-788`; version-1 seed pairs `M/205:1038-1058`; insert `:1092-1109` | One active row per issue type. A test asserts 19 rows (`T/test_writing_schema_integration.py:177-182`). |
| Mapping targets | EXISTS | `M/205:1038-1058` | Uses the legacy, non-`eng-` slugs: see the table below and §6. |
| Readers | EXISTS (SQL only) | Completion RPC `M/209:371-378` (current definition `M/236:173-180`); Error Lab `M/213:143-154` | No Python reader: searched `writing_issue_type_microtopic_map` in `app/backend/app`. |

The `M/205:1038-1058` pairs, grouped by target microtopic:

| issue type(s) | microtopic slug |
|---|---|
| `sentence_fragment`, `run_on_sentence` | `sentence-structure` |
| `subject_verb_agreement` | `subject-verb-agreement` |
| `tense` | `tense` |
| `article` | `articles` |
| `preposition` | `prepositions` |
| `pronoun_reference` | `pronoun-reference` |
| `modifier` | `modifiers` |
| `spelling` | `spelling` |
| `punctuation` | `punctuation` |
| `word_choice` | `word-choice` |
| `collocation` | `collocations` |
| `redundancy` | `redundancy` |
| `informal_usage` | `formal-vocabulary` |
| `cohesion` | `cohesion` |
| `logical_order` | `logical-order` |
| `off_topic` | `content-relevance` |
| `word_limit` | `word-limit` |
| `format_violation` | `format-rules` |

### 4d. Rubrics

| item | status | evidence path:line | note |
|---|---|---|---|
| `writing_rubrics` table | EXISTS (schema) | `M/205:82-89` | Global, not per exam. `dimensions` is an array of `{key, label, weight, max_score}`. Prompts carry a nullable `rubric_id` (`M/205:114`). |
| Rubric rows seeded | NOT FOUND | — | Searched `insert into … writing_rubrics` in `app/supabase` and `app/backend`. The seed prompts carry no `rubric_id` (§4f field list). |
| Per-exam rubric dimensions | PARTIAL (schema only) | `exam_descriptive_requirements.evaluation_dimensions`, `M/205:149` | Never read (§4a). |
| Scale | EXISTS (per-dimension `max_score`) | `WP/rubric_evaluator.py:118-121` | Fixed band (0–4 or similar): NOT FOUND. Confidence below 0.6 shows a range; below 0.5 goes to human review (`:25-26`). |
| Scorer | EXISTS (mock) | `WP/rubric_evaluator.py:22` (`rubric-mock-v1`), `:75-99` | Scores from length and words-per-sentence. |

### 4e. Model, provider, prompts, determinism

| item | status | evidence path:line | note |
|---|---|---|---|
| Provider | EXISTS (shadow only) | `WP/semantic_evaluator.py:61` (`SEMANTIC_PROVIDER = "anthropic"`) | Anthropic SDK client. |
| Model | EXISTS | `WP/semantic_evaluator.py:66` (default `claude-opus-4-7`), env `EWP_SEMANTIC_MODEL` `:69-70` | |
| Prompts | EXISTS (inline in code) | System `WP/semantic_evaluator.py:184-193`; user `:406-413`; tool schema `:145-182` | No prompt files. Version `ewp-sem-v1` (`:54`). |
| Temperature / seed | NOT SET | `WP/semantic_evaluator.py:386-393` | Searched `temperature\|top_p\|seed=` in `WP/`. |
| Caching | NOT FOUND | — | Searched `cache` in `WP/` and `api/writing_practice.py`. `input_hash` is telemetry only (`WP/evaluation_worker.py:44-55`). |
| `FF_WRITING_LLM_EVAL` | EXISTS | `WP/language_evaluator.py:410-411`, default `off` | `shadow` runs the adapter for telemetry only. `live` is a no-op that still uses the mock (`:469-475`). |
| `FF_WRITING_SEMANTIC_*` | NOT FOUND | — | Repo-wide search for `FF_WRITING`. |

### 4f. The 270 English writing prompts

| item | status | evidence path:line | note |
|---|---|---|---|
| Source files | EXISTS | `SEED/01_sentence_construction.json`, `02_sentence_correction.json`, `03_grammar.json`, `04_vocabulary.json`, `05_paragraph.json`; generator `SEED/build_seed.py`; README `SEED/README.md` | Copies in API-envelope shape: root `env01.json` (50) and `envtmp.json` (20). |
| Count by type | EXISTS | Command 9 under "Commands run" | See the table below. Total 270. |
| Fields | EXISTS | Same command | `difficulty_level, exercise_type, external_key, microtopic_id, prompt_text, topic_id`, plus `source_text` (files 02–04), `min_words`/`max_words`/`required_words` (01, 04, 05). |
| Count by exam | NOT DERIVABLE | No exam field in any seed row (same command) | Exam applicability lives in `writing_prompt_targets` (`M/214:121-159`), which the seed does not fill. |
| Précis / essay / summary rows | NOT FOUND | Same command | 0 rows of those types. |

Prompt counts by file:

| file | exercise_type | rows |
|---|---|---|
| `01_sentence_construction.json` | `sentence_construction` | 50 |
| `02_sentence_correction.json` | `sentence_correction` | 50 |
| `03_grammar.json` | `sentence_correction` | 100 |
| `04_vocabulary.json` | `vocabulary_in_context` | 50 |
| `05_paragraph.json` | `paragraph_writing` | 20 |

### 4g. Calibration data and evaluator tests

| item | status | evidence path:line | note |
|---|---|---|---|
| Answer keys | EXISTS (editorial) | `SEED/answer_keys/README.md:1-22` | Reference answers with rationales. Their `error_type` values are free text, not the 19-type enum. No reader: searched `answer_keys\|reference_answer`. |
| Human-scored or golden set | NOT FOUND | — | Searched `golden set\|gold set\|calibration data\|human-scored\|inter-rater\|kappa\|labelled set` and file names `*golden*\|*calib*\|*gold*`. |
| Evaluator tests | EXISTS | `T/test_writing_language_evaluator.py` (determinism, UTF-16 spans, source comparison, flag); `T/test_writing_semantic_adapter.py` (fake client); `T/test_writing_rubric_evaluator.py`; `T/test_writing_evaluation_worker.py`; `T/test_writing_prompt_seed.py` (270 rows) | None compares evaluator output against labelled data. |

### 4h. Writing → mastery

| item | status | evidence path:line | note |
|---|---|---|---|
| `FF_WRITING_MASTERY_WRITES` | EXISTS | `WP/mastery_flag.py:23-25`, default `off`; `LANE_A_LIVE_UNBLOCKED = False` `:20`, so `live` becomes `shadow` (`:41-46`) | Allowlist `FF_WRITING_MASTERY_LIVE_USER_IDS` `:48`. |
| What it gates | EXISTS | `WP/evaluation_worker.py:279-300` | An outbox row is written only if the flag is not `off`, the version is current and no human review is needed. |
| Tables written | EXISTS | `user_topic_mastery_evidence` (`M/205:499`; insert `M/209:1364-1373`) and `writing_mastery_shadow` (`M/205:717`; insert `M/209:1375-1384`) | **Not** `user_topic_mastery`: searched `user_topic_mastery` writes in `WP/`. So writing evidence lands in a different store from the objective path (§3). |
| Readers of writing evidence | NOT FOUND (code) | Python references are docstrings only (`WP/evidence_deriver.py:8`, `:35`, `:93`, `:128`, `:148`); `effective_user_topic_mastery_evidence` appears only in `M/205` and `M/234` | AGENTS.md (EWP-6) describes a planner fold read; no Python code performs it. |
| Topic ids written | EXISTS | Unit-level: the prompt's own `microtopic_id` (`app/backend/app/api/writing_practice.py:296`). Per-issue: via the issue map, only for resolved prior issues (`M/209:1294-1307`) | On source-dependent types (correction / vocabulary, the rows with `source_text`), every changed, non-empty answer gets `source_comparison_uncertain` and goes to human review (`WP/language_evaluator.py:84-114`). Those submissions write no evidence (`WP/evaluation_worker.py:269-285`). |

---

## 5. Essay Builder

Path prefixes used in this section:
- `ESS/` = `app/frontend/src/features/study/essay/`
- `EB` = `app/backend/app/api/essay_builder.py`
- `CMS` = `app/backend/app/api/admin_exam_intel_cms.py`
- `M/NNN` = `app/supabase/migrations/NNN_*.sql`

### 5a. Routes

| item | status | evidence path:line | note |
|---|---|---|---|
| `/app/study/essay` (Idea Canvas) | EXISTS | `app/frontend/src/routes/appRoutes.jsx:130` (child of `/app/study`, `StudyShell`) → `app/frontend/src/pages/study/EssayIdeaCanvas.jsx:34-57` | `ThemeSelector` when there is no `?theme`, otherwise `IdeaCanvas` (`ESS/IdeaCanvas.jsx`). 6 lenses at `ESS/essayConstants.js:7-14`. |
| `/app/study/essay/spine/:themeId?` | EXISTS | `appRoutes.jsx:153` (outside `StudyShell`) → `app/frontend/src/pages/study/EssaySpine.jsx:12-15` → `ESS/EssaySpineScreen.jsx` | Six `SpineSlot`s (`ESS/EssaySpineScreen.jsx:113-129`); data from `ESS/useSpineBlocks.js:28-32`. |
| Entry points | PARTIAL | Learning hub card `app/frontend/src/pages/study/StudyLearningHub.jsx:38-44` → `/app/study/essay` | No non-test link to `/essay/spine`: searched `essay/spine` in `app/frontend/src`. |

### 5b. Tables

| item | status | evidence path:line | note |
|---|---|---|---|
| `essay_themes` | EXISTS | `M/265:13-26` | Unique `theme_code`, self-parent, `status ∈ active, reserved`. No migration seeds rows (`M/265:64-65`). A live snapshot is in `workbench/catalogs/essay_themes_live.json` (15 themes). |
| `essay_pyq_tags` | EXISTS | `M/265:31-53`; `format` column `M/304:117-133` | Question → theme (plus a secondary theme), `essay_type`, `quote_source_type`, `reviewer_status`. `format ∈ essay, precis, comprehension`, NOT NULL with no default. |
| `essay_brainstorm_blocks` | EXISTS | `M/265:66-82`; `M/266:55-108`; `M/267:45-62` | Per-user blocks: `theme_id`, `block_type`, `lens`, `linked_gs_topic_id → topics`, `canvas_x`/`canvas_y`. RLS on; grants revoked from anon/authenticated. |
| Other `essay_*` tables | NOT FOUND | — | Searched `create table … essay_` across migrations. Only the three above. |

### 5c. API endpoints

| item | status | evidence path:line | note |
|---|---|---|---|
| `GET/POST /api/essay-brainstorm-blocks`; `GET/PATCH/DELETE …/{block_id}` | EXISTS | `EB:271-333`, `:336-344`, `:347-372`, `:375-417`, `:420-431` | Owner-scoped (`created_by`, `EB:318`; `_load_owned` `EB:241-261`). Rate limit `EB:352`. |
| `GET /api/essay-themes` | EXISTS | `EB:437-478` | Active only unless `include_reserved`. |
| `GET /api/essay-pyq-tags` | EXISTS | `EB:502-590` | Verified tags → verified questions → verified papers (`EB:520-559`). No exam or `format` filter (`EB:520-530`). |
| Admin themes and tags CRUD, bulk import, review | EXISTS | `CMS:3569`, `:3596`, `:3626` (themes); `:3670`, `:3697` (forces `pending` `:3734`), `:3748`, `:3776` (tags); bulk `:5282`; review via `app/backend/app/api/admin_exam_intelligence.py:756-784`, `:1098-1099` | |

### 5d. UPSC-specific assumptions

| item | status | evidence path:line | note |
|---|---|---|---|
| Target length 1000–1200 words | EXISTS | `ESS/spineSlots.js:79-80`; shown `ESS/EssaySpineScreen.jsx:84-86` | |
| Per-slot word targets 50 / 50 / 175 / 175 / 175 / 100 | EXISTS | `ESS/spineSlots.js:26`, `:34`, `:42`, `:50`, `:58`, `:66` | Introduction, body and conclusion spine (`ESS/spineSlots.js:19-68`). |
| Theme taxonomy separate from the GS topic tree | EXISTS | `M/265:2-4`, `:10` | `M/265:10` cites `claude/upsc-essay-topic-scheme.md`, which is not in the repo. |
| UPSC wording in theme data | EXISTS (data) | `workbench/catalogs/essay_themes_live.json:25`, `:35`, `:85`, `:135` | |
| `essay_type` / `quote_source_type` lists built for the UPSC Essay paper | EXISTS | `M/265:36-42`; `M/304:8`, `:26-27` | |
| `linked_gs_topic_id` | PARTIAL | `M/265:75`; `EB:234-238` | The API checks only that the topic exists, not that it is a GS topic. No frontend use outside tests. |
| Hardcoded exam ids, slugs or Mains-only copy | NOT FOUND | — | Searched `upsc\|mains\|gs[1-4]\|exam_id\|slug` in `EB`, `ESS/` and the two essay pages. The hub card shows for every exam (`StudyLearningHub.jsx:38-44`). |

### 5e. Relation to the writing evaluator

| item | status | evidence path:line | note |
|---|---|---|---|
| Essay Builder calls the writing evaluator or an LLM | NOT FOUND (separate) | `EB:26-42` imports only FastAPI, pydantic, auth, the rate limiter and the Supabase client | Searched `writing_practice\|llm\|openai\|anthropic\|claude\|gemini\|evaluat` in `EB`, and `writing\|evaluat\|/api/ai\|llm\|feedback\|score\|rubric` in `ESS/` and the essay pages. |
| `essay_practice` inside writing practice | Unrelated | `app/supabase/migrations/205_english_writing_practice_schema.sql:102-105`; `app/backend/app/study_os/writing_practice/launch.py:21` | A separate EWP exercise type with no prompts (§4f) and no launch path (§4a). |
| Shared code with Answer Writing | PARTIAL | Word-count rule `app/frontend/src/features/study/descriptive/useDescriptiveAttempt.js:9` and `app/backend/app/study_os/descriptive.py:122-128` | `descriptive.py:9-11` states it does no AI evaluation. |

### 5f. Discrepancies observed in the code

These are factual notes, not proposals:
1. `M/304:154-155` says Essay Builder reads essay-format rows only. `EB:520-530` does not filter on `format`.
2. `scripts/load_gs_inserts.py:383-390` inserts into `essay_pyq_tags` without `format`, which `M/304` made NOT NULL with no default. It also writes `reviewer_status = 'verified'` directly, whereas the CMS forces `pending` (`CMS:3734`).
3. `workbench/investigations/ESSAY-01_discovery.md` is stale in places. For example, the Spine screen now uses `ThemeSelector` (`ESS/EssaySpineScreen.jsx:65-77`), and the canvas/spine split goes through `lens_scope` (`EB:282`, `:323-327`).

## 6. English topic tree

Path prefixes used in this section:
- `CAT` = `workbench/catalogs/topic_catalog_nabard_277.json`, a catalogue export and not a creator.
- `M/NNN` = `app/supabase/migrations/NNN_*.sql`

| item | status | evidence path:line | note |
|---|---|---|---|
| Subject | EXISTS | `55555555-5555-5555-5555-555555555552`, slug `english-language`, in `app/supabase/seeds/exam_intelligence_demo_ssc_cgl.sql:80`; drills constant `app/frontend/src/features/study/english-drills/drillModules.js:22` | `M/205:1060-1064` resolves the subject by slug, not by id. |
| English Writing Practice tree | EXISTS | `M/205:989-1000` (8 parents: sentence-construction, grammar, vocabulary-in-context, paragraph-writing, precis-writing, essay-writing, letter-report-writing, comprehension-summary); microtopics `M/205:1005-1036`, inserted `:1083-1089` with id `md5('ewp:microtopic:'‖slug)` | Command 10 under "Commands run" reproduces catalogue ids from this formula (e.g. `tense` → `aa680736-…`). |
| `grammar` parent re-key | EXISTS | `M/274:56-57`, `:112-158` | Moves it to `c4b8ebe3-3173-4864-9e04-16ab99470c6e`. |
| `eng-` leaves added by migration | EXISTS | `M/277:94-104` (2 leaves: sentence completion with a missing part; correct and incorrect usage of a word); `M/306:159-176` (active/passive voice, direct/indirect narration, sentence rearrangement) | Both attach to a named anchor resolved at run time (`M/306:22-26`). |
| Remaining `eng-*` leaves and the `communication-*` leaves | creator NOT FOUND | `git grep` on each slug hits only catalogues, `workbench/corpus/qre/lists/english-language.tsv`, tests and `M/306` / `M/308` | `M/306:22-26` states these trees exist only on the live database. |
| Ad-hoc repo-root SQL | EXISTS (not a migration) | `add_qre_microtopics.sql:2-11` | Adds `eng-argument-evaluation-in-a-passage-3f8c21ba` under parent `…665` and `eng-sentence-level-correctness-selection-9d4e07c1`. |
| 71-row inventory | EXISTS (export) | 68 English rows in `CAT` + 3 from `M/306` | Consistent with `drillModules.js:5-10` and the test at `EnglishDrills.test.jsx:110-112`. |

### 6a. Parents with ids `66666666-…`

| item | status | evidence path:line | note |
|---|---|---|---|
| Origin | EXISTS | `app/supabase/seeds/exam_intelligence_demo_ssc_cgl.sql:92-100`; header `:2`: "DEMO / DEVELOPMENT seed — NOT production truth" | All `level='topic'`, no parent. |
| English parents | EXISTS | `…:97` `…665` `reading-comprehension` "Reading Comprehension"; `…:98` `…666` `vocabulary` "Vocabulary" | 661–664 are Quant and 667 is Reasoning. |
| Used as an English parent | EXISTS | `add_qre_microtopics.sql:4-7` (`…665`); `workbench/corpus/qre/lists/english-language.tsv:22` | |

### 6b. Duplicate microtopic pairs

| copy | status | creator | catalogue | note |
|---|---|---|---|---|
| `subject-verb-agreement` `b9facc82-…` | EXISTS | `M/205:1011` | `CAT:81` | Issue-map target `M/205:1041`. |
| `eng-subject-verb-agreement-07be8ac5` `7c71b869-…` | creator NOT FOUND | — | `CAT:261` | |
| `pronoun-reference` `c6beb287-…` | EXISTS | `M/205:1015` | `CAT:105` | Issue-map target `M/205:1045`. |
| `eng-pronoun-reference-and-agreement-d6412298` `ee103c0c-…` | creator NOT FOUND | — | `CAT:279` | |
| `redundancy` `84fae1ba-…` | EXISTS | `M/205:1022` | `CAT:147` | Issue-map target `M/205:1051`. |
| `eng-redundancy-and-wordiness-1787d0ac` `e6e0700f-…` | creator NOT FOUND | — | `CAT:333` | |
| `tense` `aa680736-…` | EXISTS | `M/205:1012` | `CAT:87` | Issue-map target `M/205:1042`. |
| `eng-tense-and-sequence-of-tenses-7e82f0cb` `f146f9b5-…` | creator NOT FOUND | — | `CAT:267` | Used as the anchor in `M/306:159`, `:166`. |
| Merge or deactivation | NOT FOUND | — | — | `M/308` audits these pairs and expects all to be kept (`M/308:88-90`). Migrations 309–317 contain none of the slugs. Context: `workbench/reports/ENGLISH-CATALOGUE-DUPLICATE-PAIRS-2026-09-23.md` (keep both, `:56-57`). |
| Code consuming both copies | EXISTS | — | — | Drills `ce` module (`drillModules.js:110-135`, legacy rows labelled "(legacy)"). The writing issue map targets the legacy copies only (§4c). |

### 6c. Writing-type English microtopics

| slug | id | creator | in issue map? (`M/205:1038-1058`) | drills |
|---|---|---|---|---|
| `essay-writing-general` | `63d9ed95-…` | `M/205:1033` | no | excluded `drillModules.js:164` |
| `precis-writing-general` | `47d00077-…` | `M/205:1032` | no | excluded `:167` |
| `format-rules` | `8a436650-…` | `M/205:1029` | yes (`format_violation`) | excluded `:165` |
| `word-limit` | `50e8c0d4-…` | `M/205:1028` | yes (`word_limit`) | excluded `:169` |
| `eng-written-answers-to-a-passage-9e9204f6` | `3f2a57b9-…` | NOT FOUND | no | excluded `:170` |
| `communication-barriers` / `-registers` / `-tools` | `fa2ead71-…` / `3a0004f6-…` / `2416c0e0-…` | NOT FOUND | no | excluded `:171-173` |
| `cohesion` | `f911f68b-…` | `M/205:1024` | yes | excluded `:161` |
| `topic-sentence` | `42954cdb-…` | `M/205:1023` | no | excluded `:168` |
| `conclusion` | `b2d49393-…` | `M/205:1026` | no | excluded `:162` |
| `content-relevance` | `0e4fdd22-…` | `M/205:1027` | yes (`off_topic`) | excluded `:163` |
| `logical-order` | `b2b889f0-…` | `M/205:1025` | yes | **mapped** to the drills `pj` module (`drillModules.js:36`); `M/306:79-83` calls it a writing-assessment leaf |
| `letter-report-writing-general` (out of scope) | `eb5019d6-…` | `M/205:1034` | no | excluded `:166` |

Other code that classifies these topics: the writing prompt seed covers topic-sentence, cohesion, logical-order and conclusion (`app/supabase/seeds/writing_prompts/05_paragraph.json`). `available_writing_subject_ids` (`app/backend/app/study_os/writing_practice/subject_launch.py:74-89`) works at subject level only. `writing_prompt_targets` (`M/214:121-159`) has no topic column.

### 6d. Topic level `concept`

| item | status | evidence path:line | note |
|---|---|---|---|
| Check constraint | EXISTS | `M/029:35-36` (`level in ('topic','microtopic','concept')`) | |
| Code that lists or uses `concept` | EXISTS | `CMS:3440`, `:3485-3486`, `:3535-3536`, `:5049`; `app/backend/app/api/admin_exam_intel_manage.py:46`, `:298-299`, `:363-364`; `app/backend/app/study_os/pyq_practice.py:90` (roll-up depth); `app/backend/app/exam_intelligence/coverage.py:139`; admin editors `app/frontend/src/pages/admin/studyos/ExamIntelCms.jsx:165`, `…/editors/TopicEditorForm.jsx:12` | Admin authoring and traversal support only. |
| English rows at `concept` level | NOT FOUND | English inserts use `topic` / `microtopic` (`M/205:1069`, `:1085`; `M/277:67`; `M/306:122`; `add_qre_microtopics.sql:7`, `:11`) | Searched `'concept'` in all `*.sql` and `"level": "concept"` in all JSON. |

---

## 7. Reading comprehension

| item | status | evidence path:line | note |
|---|---|---|---|
| RC in drills | EXISTS | `EnglishDrills.jsx:518-533` (`Passage`); used `:538`, `:768` | Concatenates `stimuli[].content_text` by `display_order` above the stem. Scroll box, max height 420px. |
| RC in mocks and topic practice | EXISTS | `QuestionRenderer.jsx:19-23` → `shared/QuestionStimuli.jsx` | Passage above the stem for every question type. Topic practice from the Subjects page opens the same mock attempt shell (`subject_practice.py:142`, route `/app/study/mocks/attempts/{id}`). |
| Passage storage | EXISTS | `229_pyq_projection_stimulus_fidelity.sql:49-59` | One copy per question. Shared-stimulus grouping in review is by `pyq_stimulus_id` (`study_os/mock_engine.py:1623-1650`). |
| Time spent per question (mock shell) | EXISTS | `app/frontend/src/pages/study/mocks/MockAttemptShell.jsx:50-52`, `:227-237`, `:267` (dwell) | Server-side dwell: `attempt_analytics/service.py:18` (`compute_dwell_times`), used by the classifier `classifier.py:16`, `:19`. |
| Time spent (drills) | PARTIAL | `EnglishDrills.jsx:410` sends `time_spent_sec: 0` | No client event bus is imported in drills (`EnglishDrills.jsx:23-45`). |
| Reading speed / wpm | NOT FOUND | | Searched `reading speed\|words per minute\|wpm\|words_per_minute\|reading_time\|read_time_sec` in `app/backend/app`, `app/supabase/migrations` and `app/frontend/src`. The only hits are recruitment typing-test `wpm` (`app/backend/app/scraping/runner.py:3165-3180`; migrations 044 and 058). |
| RC question-type label (detail / inference / main idea / tone / vocab in context) | PARTIAL | Microtopics only: drills `rc` module topics `drillModules.js:77-91` | No per-question RC-type field exists. The label is the question's primary-tag microtopic. Searched `inference\|main_idea\|rc_type\|question_subtype` in `app/backend/app` and migrations. |

---

## 8. Habit and engagement storage (app-wide)

All routers are mounted under `/api` (`app/backend/server.py:277`).

### 8a. Streaks

| item | status | evidence path:line | note |
|---|---|---|---|
| Trap-drill streak | EXISTS (derived on read) | `app/backend/app/exam_intelligence/trap_drill.py:427-509`; route `app/backend/app/api/exam_intelligence.py:1087-1119`; table `app/supabase/migrations/106_trap_drill_attempts.sql:9-19`; UI `app/frontend/src/features/exams/TrapDrillLauncher.jsx:123-136` | Distinct UTC days in `user_trap_drill_attempts.attempted_at`. Returns current, longest, drills this week and total. |
| Missed-days ("focus streak break") | EXISTS (derived on read) | `app/backend/app/study_os/planner.py:2247-2306`; nudge `app/backend/app/study_os/mission_control.py:1750-1763`; dismissals `app/supabase/migrations/142_study_nudge_dismissals.sql:8-21` | Counts consecutive days with no completed `study_tasks` row. Measures misses, not a positive streak. |
| Focus summary `streak_days` | PARTIAL | `app/backend/app/api/canonical.py:2326` (route `/api/study/focus/summary`) | `min(7, distinct start dates)` over the last 50 completed sessions, so not consecutive days. No frontend reader found (searched `streak_days` in `app/frontend/src`). |
| Answer-writing weekly streak | EXISTS (derived on read) | `app/backend/app/study_os/descriptive.py:1770-1790`; UI `app/frontend/src/features/study/descriptive/Progress.jsx:122-127` | Consecutive weeks with at least one submitted descriptive attempt. |
| Partner / group streaks | PARTIAL (seed data only) | `app/backend/app/api/community_seed.py:255-276`; `app/frontend/src/features/community/PartnersScreen.jsx:194-250` | The live partner API returns no streak. |

### 8b. XP, points, badges, levels

| item | status | evidence path:line | note |
|---|---|---|---|
| XP, levels, learning points | NOT FOUND | — | Searched migrations for `\bxp\b\|xp_points\|experience_points\|total_xp\|gamif\|achievement\|leaderboard\|trophy\|medal\|coins?\|karma\|reputation\|level_up\|rewards?\|badge`, and backend and frontend for `\bxp\b\|gamif\|achievement\|reward\|badge`. |
| Earned titles | EXISTS (computed, no table) | `app/backend/app/study_os/titles.py:23-64`, `:74-169`; route `app/backend/app/api/study_compare.py:139-141`; UI `app/frontend/src/pages/study/Compare.jsx:395-404` | 8 titles from 60 days of `study_behavior_daily_snapshots`. |
| Leaderboard | PARTIAL | `app/supabase/migrations/068_study_os_leaderboards.sql:5-38`; `app/backend/app/study_os/leaderboards.py:151-223`; route `study_compare.py:146-153` | Opt-in. `build_leaderboard` has no caller outside its module. |
| Forum reputation points | PARTIAL (table only) | `app/supabase/migrations/018_community_runtime_schema.sql:50-57` | No reader or writer in app code. |
| Product copy against gamification | EXISTS | `app/frontend/src/pages/Landing.jsx:1476`; `app/frontend/src/components/Features.jsx:42` | "We don't shame, streak, or gamify." |

### 8c. Daily goals and daily sets

| item | status | evidence path:line | note |
|---|---|---|---|
| Today's tasks | EXISTS | `study_tasks` (`app/supabase/migrations/017_study_os_runtime_schema.sql:12-22`); `app/backend/app/study_os/mission_control.py:793-851` (today's filter `:827-831`); UI `app/frontend/src/pages/study/StudyHome.jsx:514-519` | |
| Daily minutes target | PARTIAL | `app/backend/app/persona/study_policy.py:19-29`; `mission_control.py:1053-1088` | Persona sets 45 / 60 / 90 / 120 / 240 minutes. It is used only for a weekly adherence figure, with no intra-day progress. |
| Hours-per-day goal | EXISTS | `app/supabase/migrations/002_core_runtime_schema.sql:25`; `app/backend/app/api/canonical.py:801-802` | Surfaced as a weekly goal. |
| Daily report card | EXISTS | `app/supabase/migrations/100_study_os_report_cards.sql:4`; `app/backend/app/api/study_os.py:1445` | Planned vs completed minutes. |
| Daily mix / daily quiz / question of the day | NOT FOUND | Only a code comment, `app/frontend/src/routes/appRoutes.jsx:136-137` | Searched `daily.?mix\|daily.?set\|daily.?quiz\|daily.?challenge\|question.?of.?the.?day\|daily.?practice\|daily.?drill\|today.?s.?practice`. |

### 8d. Spaced repetition

| item | status | evidence path:line | note |
|---|---|---|---|
| SM-2-lite scheduler | EXISTS | `app/backend/app/services/srs.py:1-88` (ratings 0–5 `:8-14`; `MIN_EASE` / `DEFAULT_EASE` / intervals `:22-25`) | Shared by flashcards, the mistake book and the revision calendar (`:3-4`). |
| Flashcards | EXISTS | `app/supabase/migrations/091_flashcards.sql:20-48`; `app/backend/app/api/flashcards.py:271-332`; UI `app/frontend/src/pages/study/FlashcardsDeck.jsx`, `Flashcards.jsx` | Per-card ease, interval and due date, plus a review log. Cards are user-authored only. |
| Mistake Book | PARTIAL | `app/supabase/migrations/092_mistake_book.sql:5-30`; `app/backend/app/api/mistakes.py:226-236` | Calls the scheduler with a fixed `ease=DEFAULT_EASE` and `interval_days=0`, so intervals never grow past 6 days. Rows enter only by manual POST. The frontend service is not imported. |
| Revision calendar | EXISTS | `app/supabase/migrations/093_revision_calendar.sql:7-27`; `app/backend/app/api/revision.py:105-192`; UI `app/frontend/src/pages/study/Revision.jsx` | Manual inserts plus the next repetition on completion. |
| `user_topic_mastery.next_revision_at` | PARTIAL (written, never read) | Written `app/backend/app/study_os/mastery.py:224` | No reader: searched `next_revision_at` in `app/backend/app` and `app/frontend/src`. |
| `revision_due` | EXISTS (derived) | `app/backend/app/api/study_os.py:1388` | True when mastery is 75 or more. |

### 8e. Learner review queues

| item | status | evidence path:line | note |
|---|---|---|---|
| Mistakes page | EXISTS (aggregate) | `app/frontend/src/pages/study/Mistakes.jsx`; `app/backend/app/api/study_os.py:1024-1059` | Reads `user_topic_error_patterns`. Written by `mastery.py` (manual mock review) and by `mastery_writer.py:187` only when `FF_MOCK_MASTERY_WRITES=live`. |
| Correction tasks | EXISTS | `app/supabase/migrations/063_study_os_mocks_analysis.sql:29-41`; `app/backend/app/api/study_os.py:1901-1949`; drafted by `mastery_writer.py:188` (live only) | |
| Improvement Lab (English writing errors) | EXISTS | `app/backend/app/api/writing_practice.py:685-782`; read model `app/supabase/migrations/213_english_writing_practice_error_lab_read_model.sql` | No scheduling. Built from writing issues, not objective drills. |
| Current-affairs retry | PARTIAL (not wired) | `app/supabase/migrations/258_ca_monthly_retry.sql:19-32`; `app/backend/app/study_os/subject_runtime_policy.py:394-397` | |

### 8f. Confidence ratings

| item | status | evidence path:line | note |
|---|---|---|---|
| Self-rated confidence per answer | NOT FOUND | Response tables `135_mock_engine_core.sql:116-129`, `253_current_affairs_bundles_attempts.sql:95-109`; events `app/backend/app/study_os/attempt_event_types.py:41-55` | Searched `self_confidence\|confidence_rating\|self_rated\|user_confidence\|confidence_level\|answer_confidence\|is_guess\|unsure\|not sure`. |
| `is_marked_for_review` | EXISTS | `135_mock_engine_core.sql:122`; classifier `attempt_analytics/classifier.py:20` | Exam-style "mark for review". Feeds analytics only. Drills always send `false` (`EnglishDrills.jsx:410`). |
| Recall ratings 0–5 | EXISTS | `app/backend/app/services/srs.py:8-14` | Flashcards, mistakes and revision only. |
| Topic self-assessment | EXISTS | `app/supabase/migrations/200_user_topic_self_assessment.sql:3-22` | Per-topic bands, not per answer. |

### 8g. Trap drill (the only instant per-question verdict)

| item | status | evidence path:line | note |
|---|---|---|---|
| What it is | EXISTS | `app/backend/app/exam_intelligence/trap_drill.py:1-20`, `:174-374`; route `app/backend/app/api/exam_intelligence.py:891` | A short drill of verified PYQs weighted toward options with trap patterns. Size 1–15, default 5. |
| Storage | EXISTS | `user_trap_drill_attempts`, `106_trap_drill_attempts.sql:9-19` | One row per question, posted in one batch at the end (`app/frontend/src/features/exams/TrapDrillModal.jsx:117-151`). |
| Instant feedback | EXISTS (client-graded) | Payload carries `correct_option_id`: `trap_drill.py:83-92`, `:121`; UI `TrapDrillModal.jsx:293-344` | The server stores the client's `is_correct` (`trap_drill.py:402-415`). The comment at `app/backend/app/study_os/attempt_evidence.py:45-46` says the server computes it; the code does not. |
| Downstream | EXISTS | Adaptive ordering `trap_drill.py:126-171`; shadow mastery `app/backend/app/study_os/trap_drill_shadow.py:37`, `:54-59` (flag off) | |

---

## 9. Feature flags and config

| flag | status | evidence path:line | default / gates |
|---|---|---|---|
| `FF_MOCK_MASTERY_WRITES` | EXISTS | `app/backend/app/study_os/mastery_writer.py:520-522` | `off`. Gates mastery write-back for mocks and practice (§3). |
| `FF_MOCK_MASTERY_LIVE_USER_IDS` | EXISTS | `mastery_writer.py:525-560` | Empty = no user is live (fail-closed to shadow). |
| `FF_WRITING_MASTERY_WRITES` / `FF_WRITING_MASTERY_LIVE_USER_IDS` | EXISTS | `app/backend/app/study_os/writing_practice/mastery_flag.py:24`, `:48` | `off`. Details in §4. |
| `FF_WRITING_LLM_EVAL` | EXISTS | `app/backend/app/study_os/writing_practice/language_evaluator.py:410` | `off`. Details in §4. |
| `EWP_SEMANTIC_MODEL` | EXISTS | `app/backend/app/study_os/writing_practice/semantic_evaluator.py:70` | Model override. Details in §4. |
| `ADMIN_STUDY_OS_ENABLED` | EXISTS | `app/backend/app/core/config.py:27`; gate `app/backend/app/api/admin_exam_intel_cms.py:78-83` | Off by default. Every CMS route returns 404 when off, including the PATCH the backfill script uses. |
| `STUDY_OS_REQUIRE_CANONICAL_EXAM` | EXISTS | `app/backend/app/api/study_os.py:58-63` | Defaults on in dev / local / test. Requires a target exam on Study OS reads. |
| `ANSWER_STRUCTURE_MODEL` | EXISTS | `app/backend/app/study_os/answer_structure_generation.py:43` | Model override for answer structures (descriptive). |
| `FF_TRAP_DRILL_MASTERY_SHADOW` | EXISTS | `app/backend/app/study_os/trap_drill_shadow.py:37`, `:54-59` | `off`; only the value `shadow` enables it. Gates trap-drill shadow mastery rows (§8). Read through the constant `_FLAG_ENV`, which a literal-string env scan misses. |
| `FF_CA_LLM` | EXISTS (not English) | `app/backend/app/current_affairs/generation/adapters.py:34` | `off`. |
| `REACT_APP_ENABLE_DEMO_DATA` | EXISTS | `app/frontend/src/shared/config/env.js:16` | `false`. Seeds show only when it is `true` (AGENTS.md). |
| Drills-specific or topic-practice flag | NOT FOUND | | Searched every literal `os.getenv("…")` / `environ` read under `app/backend/app`, reads through a variable (`getenv([A-Za-z_]`, whose only hit is `trap_drill_shadow.py:59`), and every `REACT_APP_*` under `app/frontend/src`. None names drills or topic practice. |

---

## Gaps vs English Studio (OPINION, not findings)

These lines are my reading of the findings above, written for spec authors. Each names what exists and what is missing.

- **Drill Engine.**
  - *Exists:* an exam-scoped objective drill over verified, projected PYQs, with 8 modules and one declared mapping (§1). Grading is server-side, and the review route returns explanations. Parajumbles can render N segments once a reviewed order exists.
  - *Missing:*
    - Per-question instant feedback without shipping the answer key. Today the only instant verdict, the trap drill, does ship the key (§1c, §8g).
    - Any parajumble order data. The backfill has not been run (operator question 1).
    - Dwell time on drill answers (§7).
    - A daily or mixed set across topics. `topic_rollup` covers one top-level topic only (`app/backend/app/study_os/pyq_practice.py:83-90`).
    - Drill-specific item types for sentence building and parts of speech. The corpus is MCQ-only after projection (§2c).
- **Reading Lab.**
  - *Exists:* RC renders passage-above-stem in drills and mocks from frozen per-question stimuli (§7). RC sub-skills exist as microtopics (§1a `rc`).
  - *Missing:*
    - A passage-level unit: questions are served one by one, with the passage copied onto each.
    - Reading-time or speed capture (NOT FOUND).
    - A per-question RC skill label beyond the primary microtopic tag.
    - A writing-from-passage task. `eng-written-answers-to-a-passage` has no creator in the repo and no runtime (§6c).
- **Writing Studio: essay.**
  - *Exists:* Essay Builder for brainstorming and the spine, UPSC-shaped at 1000–1200 words and six slots (§5d). Owner-scoped storage. A verified essay-PYQ sidebar.
  - *Missing:*
    - Any evaluation. Essay Builder never calls an evaluator (§5e).
    - The EWP `essay_practice` type has no prompts and no launch path (§4a, §4f).
    - Rubrics are unseeded (§4d).
    - Exam-specific essay requirements are schema-only (§4a).
- **Writing Studio: précis.**
  - *Exists:* the `precis_practice` enum value and launch label; a `precis-writing-general` microtopic; a `format = precis` value on essay PYQ tags (§4a, §5b, §6c).
  - *Missing:* précis prompts (0), a launch path, a source-passage concept (only a single `source_text`), compression-ratio or word-limit enforcement that affects a result, and a précis evaluator (§4a, §4b).
- **Mastery spine.**
  - *Exists:* objective answers feed `user_topic_mastery` through `MasteryWriter` behind `FF_MOCK_MASTERY_WRITES` (default `off`) (§3). Writing feeds a different store, `user_topic_mastery_evidence` and `writing_mastery_shadow`, which nothing reads (§4h).
  - *Missing:*
    - One store or fold that both feed.
    - Consistent topic keying: objective deltas key on snapshot `topic_id`, which is the parent for re-synced microtopic rows (§3). Writing keys on prompt or issue-map microtopics, and the issue map targets the legacy duplicate slugs (§4c, §6b).
- **Rule / trap tagging.**
  - *Exists:* `tag_role ∈ trap, conceptual_layer`; option-level `pyq_option_patterns` with a fixed pattern set; `common_trap` text; behavioural `error_type` per response; writing's 19 `issue_type`s with spans (§2f, §4b).
  - *Missing:* a grammar-rule or skill field on objective questions below microtopic (NOT FOUND), and English rows at the `concept` level (NOT FOUND, §6d).
- **Habit storage.**
  - *Exists:* derived-on-read streaks (trap drill, missed days, answer-writing weeks); SM-2-lite SRS shared by flashcards, mistakes and revision; today's tasks; titles (§8).
  - *Missing:*
    - XP, points, levels and badges (NOT FOUND). Product copy says "We don't shame, streak, or gamify".
    - Per-answer confidence (NOT FOUND).
    - An English drill or daily streak.
    - Topic SRS: `next_revision_at` is written but never read.

## Open questions only the operator can answer (live data)

1. Has `scripts/backfill_sequence_order.py` ever been run (export or apply)? How many `pyq_questions` rows carry `metadata.correct_order`, and how many export rows were flagged?
2. What are `FF_MOCK_MASTERY_WRITES`, `FF_MOCK_MASTERY_LIVE_USER_IDS`, `FF_WRITING_MASTERY_WRITES`, `FF_WRITING_LLM_EVAL`, `FF_TRAP_DRILL_MASTERY_SHADOW` and `ADMIN_STUDY_OS_ENABLED` set to on demo and production?
3. For each active exam: does locked `exam_topic_coverage` for English Language exist, and at which level (microtopic or parent topic)? This decides what `/api/study/topics` returns to the drills page (§1e).
4. How many English `mock_question_bank` rows are post-270 re-synced (`microtopic_id` set, `topic_id` = parent) versus pre-270? This decides which topic id drill mastery deltas land on (§3).
5. How many English questions have verified `trap` / `conceptual_layer` tags, `pyq_option_patterns` rows, or `common_trap` text (§2f)?
6. How many English PYQs have a verified `pyq_question_explanations` row versus only a flat `explanation_text` (§2e)?
7. How many writing prompts are `verified` and active, and which have active `writing_prompt_targets` per exam (§4f)? Have any evaluations, issue events or mastery evidence rows been written in production?
8. Do the `eng-*` and `communication-*` English leaves with no creator in the repo exist on production with the same ids as the catalogue exports (§6)? Do the `66666666-…665/666` demo parents exist on production (§6a)?
9. How many verified `essay_pyq_tags` exist by `format` (essay / précis / comprehension)? Are any non-essay rows already visible in the canvas sidebar (§5f.1)?
10. Is `logical-order` meant to stay in the objective Parajumbles module while also being a writing-assessment leaf (§6c)?

## Commands run

Every command was read-only against the repository, with no network or database access. Repository: `/home/claude/ccp-mainbuild-v1` at `e48ec93`.

1. `git clone --depth 1 https://github.com/johnefficacy-crypto/ccp-mainbuild-v1` (fresh container) and `git checkout -b investigate/eng-inv-1-english-studio`
2. `sed -n` / `grep -n` reads of `AGENTS.md`, `graphify-out/GRAPH_REPORT.md` (headings, god nodes, and English / writing / essay / mastery / drill hits) and `graphify-out/wiki/index.md`
3. `grep -rn` route and function line lookups in `app/backend/app/api/{study_os,subject_practice,mock_engine,current_affairs_practice,exam_intelligence,essay_builder,canonical}.py` and `app/backend/app/study_os/{pyq_practice,mock_engine,mastery_writer,attempt_evidence,planner,generated_mock_attempt,sequence_order,mastery}.py`
4. `grep -rn "@router\.\(post\|get\|put\|patch\)(\"[^\"]*\(answer\|grade\|check\|reveal\|verify\|respond\|submit\)[^\"]*\"" app/backend/app/api`
5. `grep -rhon "getenv(\"[A-Z_]*\"\|environ.get(\"[A-Z_]*\"\|environ\[\"[A-Z_]*\"\]" app/backend/app` and `grep -rn "getenv([A-Za-z_]\|environ.get([A-Za-z_]" app/backend/app`
6. `grep -rhon "REACT_APP_[A-Z_]*" app/frontend/src`
7. `grep -rniE "grammar_rule|rule_id|skill_id|concept_id"` and `grep -rniE "main_idea|rc_type|question_subtype|rc_question_type"` over `app/backend/app` and `app/supabase/migrations`
8. `grep -rni "reading speed\|words per minute\|wpm\b\|words_per_minute\|reading_time\|read_time_sec"` over `app/backend/app`, `app/supabase/migrations` and `app/frontend/src`
9. `python3 -I -c '…json.load… Counter(r.get("exercise_type"))…'` over `app/supabase/seeds/writing_prompts/0*.json`, which counts rows and lists keys per file
10. `python3 -c '…uuid.UUID(hashlib.md5(("ewp:microtopic:"+s).encode()).hexdigest())…'` for `tense, subject-verb-agreement, pronoun-reference, redundancy, precis-writing-general, word-limit`
11. `git grep -l "eng-subject-verb-agreement-07be8ac5\|eng-tense-and-sequence-of-tenses-7e82f0cb" -- '*.sql'`
12. `grep -rn "next_revision_at"`, `grep -rn "user_topic_mastery_evidence\|effective_user_topic_mastery_evidence"`, `grep -rn "mock_topic_breakdowns"`, `grep -rn "question_group_id\|mock_question_groups"` and `grep -rn "pattern_type\|error_type in ("` over backend, frontend and migrations
13. Three read-only search agents (writing evaluators; Essay Builder and topic tree; habit storage). Their cited lines were spot-checked with `sed -n` before use, and one finding was corrected: review routing applies to every *changed* answer, not to all answers (§4h).
