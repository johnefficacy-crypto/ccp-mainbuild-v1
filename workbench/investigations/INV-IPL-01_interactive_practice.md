# INV-IPL-01: Interactive Practice Engine + Sentence Workshop (read-only investigation)

This investigation is read-only.
- It wrote no code or tests, ran no migrations, made no database or API calls, and used no network beyond `git fetch` of this repository.
- It wrote two files: this report and `workbench/sql/INV-IPL-01_census.sql`. The SQL was written but not run.

**Repository state**
- Branch `investigate/inv-ipl-01`, cut from `origin/main` at `b90e6aef` (#1373).
- `git merge-base --is-ancestor origin/main HEAD` passes.

**Method**
1. Read `AGENTS.md`, then `graphify-out/GRAPH_REPORT.md` and `graphify-out/wiki/index.md`.
   - The graph was built from `3af5946f` (2026-09-23) and is stale. It was used only to locate modules.
   - The wiki is a placeholder stub.
2. Read the prior work and contracts listed in the brief.
3. Read current source, migrations and tests.

**Building on ENG-INV-1** (`workbench/investigations/ENG-INV-1_english_studio_discovery.md`, cut at `e48ec93`)
- It is cited as **ENG-INV-1 §n**.
- `git diff --stat e48ec93 HEAD` is **empty** for all of these, so ENG-INV-1 lines in them still hold:
  - `study_os/writing_practice/`, `api/writing_practice.py`
  - `features/study/english-drills/`
  - `exam_intelligence/trap_drill.py`, `study_os/sequence_order.py`
  - `api/subject_practice.py`, `study_os/subject_runtime_policy.py`, `study_os/attempt_evidence.py`
- These changed, and every line cited from them below was **re-verified at HEAD**:
  - `study_os/mock_engine.py` (+312 lines)
  - `api/mock_engine.py`
  - `study_os/generated_mock_attempt.py`
  - `study_os/pyq_practice.py`
  - `study_os/mastery_writer.py`
  - frontend `pages/study/mocks/`
- Line numbers in ENG-INV-1 §1c and §2 for `mock_engine.py` are **stale**. Current values are given in Q2.

**Evidence labels**
- **V** = VERIFIED: read in code at HEAD.
- **I** = INFERRED.
- **NF** = NOT FOUND: the searches are listed.
- Three read-only search agents covered Q3, Q5–Q7 and Q6. Load-bearing lines from them were spot-checked with `sed -n` before use. One agent claim was corrected (Q3c: authored case sets *are* reached by topic practice).

**Preflight (STOP gates):** none hit.

| gate | result |
|---|---|
| P0 | Clean tree. Branch cut from `origin/main`. Ancestor check passes. |
| P1 | ENG-INV-1 present (649 lines). |
| P2 | `app/backend/app/study_os/subject_runtime_policy.py` present; it defines the runtime modes (`:41-45`). |
| P3 | `QuestionRenderer.jsx` is at `app/frontend/src/pages/study/mocks/components/questions/QuestionRenderer.jsx`. The drills feature folder is `app/frontend/src/features/study/english-drills/`. |

---

## Summary

1. **Mode registry.** A runtime mode is registered in four places, and launch is server-owned:
   - an adapter in `WIRED_RUNTIME_MODES`
   - an emitter in `_MODE_EMITTERS`
   - a family's `wired_runtime_modes`
   - a handler in `subject_practice._LAUNCH_HANDLERS`

   The hub frontend is already generic (`Subjects.jsx:83` posts `mode.launch_mode`). Learn/Practise/Timed is **not** a launch-mode concept today.
2. **Set storage.** Every objective practice set is a `mock_attempts` row with `template_snapshot.practice = True`. A shared-stimulus set is N `mock_question_bank` rows, each holding its **own copy** of the stimulus. They are grouped only by:
   - lineage `pyq_stimulus_id`, for PYQs
   - `metadata.stimulus_group`, for authored rows

   There is no set table and no grouped render.
3. **Check one answer.** A grade-one-question route needs **one new practice-only route**: an owner-scoped read of one response row, then `_grade_response` on its frozen snapshot. No migration is required to return a verdict. Persisting a "checked/locked" fact is the only schema choice.
4. **Trap drill.** It ships `correct_option_id` to the browser and stores a client-supplied `is_correct`. Confirmed.
5. **Reusable code.**
   - Drag/reorder exists twice, both native HTML5 with no library: parajumble `SequenceAnswer`, and the planner board with full keyboard and `aria-live`.
   - `SolutionStrategyPanel` is gated to review. Strategy reads (`strategies_for_questions` / `strategies_for_stimuli`) are standalone, verified-only functions.
6. **Metadata.**
   - Only P6 (`correct_order`), P1 (`stimulus_group`, `pyq_stimulus_id`), P8 (`content_cards` + structured explanations), P11-numeric (`numeric_answer`) and P12 tag source (`pyq_option_patterns`) have any carrier.
   - P2–P5, P9, P10 and P13–P18 have none.
   - `mock_question_stimuli` has **no media columns**, even though `pyq_stimuli` has them.
7. **Reasoning catalogue.** 60 TSV microtopics under 12 parents. Every one has exactly 5 foundation + 10 officer authored items. Venn exists only by migration 308 (under Syllogism, not in the TSV). Dice/cube counting, dictionary order and decision making are NOT FOUND under Reasoning. Clocks and calendars sits under Quant › Number System.
8. **Sentence Workshop.** None of the five target exercise types can launch. The deterministic style pass can plug into `MockLanguageEvaluator.evaluate` (`language_evaluator.py:362-365`) with **no DB change**, because all four target issue types are already allowed by the CHECK constraint.
9. **Signals.**
   - Per-question time exists after TIME-1 (in the mock shell only; drills still send 0).
   - Hint use, evidence pins, method viewed and confidence have no store. `mock_attempt_events` takes new event types without a migration.
   - `speed_gap` already has a sibling store (`quant_performance_signals`).
10. **Exposure and revision.** The EXPO-1 cooldown is not applied to practice (only generated mocks), though its seen-set already covers practice answers. The "due for revision" rule in code is the interim `roadmap.is_revise` (mastered and untouched for more than 14 days). The study-loop D-decision doc (`INV-LOOP-01`) is not in the repo.

---

## Q1. Runtime seam

### Q1a. How a runtime mode is registered and consumed

| item | status | evidence | note |
|---|---|---|---|
| Mode strings | V | `subject_runtime_policy.py:41-45` | `english_writing`, `topic_pyq`, `timed_practice`, `weekly_current_affairs`, `calculation_gym`. The comment `:38-40` says they "MUST stay byte-stable — regression tests pin them". |
| Adapter (hub descriptor) | V | `RuntimeModeAdapter` `:141-168`; registry `WIRED_RUNTIME_MODES` `:171-214` | `hub_mode()` emits `{type, label, target_topic_id, route_type:"server_launch", launch_mode}` (`:155-163`), plus optional client-route companions. |
| Emitter (eligibility) | V | `_MODE_EMITTERS` `:273-279`; emitters `:234-268` | Each emitter decides from `InventoryContext` (`:125-138`: `eng_available`, `available_topic_ids`, `mastery`, `error_topics`) whether to offer the mode and which `target_topic_id` (weakest first, `:221-231`). |
| Family policy | V | `SUBJECT_RUNTIME_POLICIES` `:362-404`; `_GENERIC_POLICY` `:407-414` | `supported_modes` is product vocabulary. `wired_runtime_modes` is what actually runs. |
| Family policy: English | V | `:363-370` | Wired: `english_writing`, `topic_pyq`. |
| Family policy: Quant | V | `:371-378` | Wired: `topic_pyq`, `calculation_gym`. Declared but unwired: `timed_practice`, `heuristic_drill`. |
| Family policy: Reasoning | V | `:379-390` | Wired: `topic_pyq`, `timed_practice`. Declared but unwired: `reasoning_set`, which the comment `:383-385` calls "the deferred slice — it needs a stimulus-grouped selector, tracked as GQR-R10 set-runtime". |
| Family resolution | V | `family_for_subject` `:106-121` | Keyed on `subject_group` first (`_GROUP_FAMILY` `:73-89`), then slug (`_SLUG_FAMILY` `:92-103`). |
| Hub consumer | V | `subjects._subject_practice` `app/backend/app/study_os/subjects.py:46-70` → `resolve_subject_modes` (`subject_runtime_policy.py:425-432`) | No per-mode branch. |
| Launch consumer | V | `app/backend/app/api/subject_practice.py:71-123` | Gate 1: `is_wired_mode` + `_LAUNCH_HANDLERS` (`:98-100`), else 422. Gate 2: the subject family must wire the mode (`:107-118`), else 422. Dispatch `:119-123`. Handlers table `:218-224`; topic handlers (which take `include_other_tier`) `:226`. |
| Launch: topic practice | V | `_launch_topic_pyq` `:242-270` | Re-checks that the topic is in the subject's locked coverage (`:252-255`). Calls `start_pyq_practice(mode="topic", limit=100)` (`:257-262`). `seconds_per_question=60` for timed (`:54`, `:151-154`). |
| Planner consumer | V | `planner.py:1243-1253` → `resolve_planner_launch` (`subject_runtime_policy.py:435-447`) | Only `retrieval_practice` / `revision` task types get a `pyq_practice` stamp (`:65`, `:298-309`). GA never does (`:312-319`). |
| Other consumers | V | `diagnostics.py:948-951`; `quant_heuristics.py:22`; `reasoning_strategies.py:24` | Family constants only. |
| Frontend hub | V | `app/frontend/src/pages/study/Subjects.jsx:82-84` | Posts `{mode: mode.launch_mode, topic_id}`. Already generic. |
| Frontend drills | V | `features/study/english-drills/EnglishDrills.jsx:377-379` | Hard-codes `mode: "topic_pyq"`. |
| Learn / Practise / Timed | NF as a mode concept | Searched `learn_mode\|presentation_mode\|practise\|mode.*learn` in `subject_runtime_policy.py`, `subject_practice.py`, `pyq_practice.py` | The only nearby state: untimed vs timed is `template_snapshot.duration_sec` (`pyq_practice.py:944-947`), and "feedback after each answer" does not exist (Q2). |

**Registering a new runtime mode, as code says** (`subject_runtime_policy.py:271-272`, `subject_practice.py:216-217`): add a `WIRED_RUNTIME_MODES` entry, an `_MODE_EMITTERS` entry, the mode in each family's `wired_runtime_modes`, and a `_LAUNCH_HANDLERS` entry. No change is needed in `subjects.py`, `planner.py` or the hub frontend.

### Q1b. Every place a mode string is pinned by tests

| test | lines | what it pins |
|---|---|---|
| `app/backend/tests/study_os/test_subject_runtime_policy.py` | `:68` (GA hub_mode), `:104` (Quant `supported_modes` tuple, verbatim), `:115` (GA wired), `:129` (English order `["english_writing","error_lab","topic_pyq","mock_section"]`), `:141` (Reasoning `["topic_pyq","timed_practice"]`), `:143` (`is_wired_mode("timed_practice")`) | registry and order |
| `app/backend/tests/study_os/test_subject_practice_endpoint.py` | `:73`, `:86-90`, `:98`, `:111`, `:135`, `:149`, `:159` | launch request/response per mode |
| `app/backend/tests/study_os/test_subjects.py` | `:185-187`, `:224-228`, `:250` | hub descriptors (`launch_mode`, `route_type`, `target_topic_id`) |
| `app/backend/tests/study_os/test_authored_body_agnostic_tier.py` | `:326` | `topic_pyq` + `include_other_tier` |
| `app/backend/tests/current_affairs/test_ca_attempts.py` | `:210` | `weekly_current_affairs` |
| `app/frontend/src/pages/study/Subjects.test.js` | `:67-71`, `:104-108`, `:134-143`, `:191-197` | hub rendering and post body |
| `app/frontend/src/features/study/english-drills/EnglishDrills.test.jsx` | `:169` | drills post `topic_pyq` |

Search used: `grep -rln '"topic_pyq"\|"timed_practice"\|"calculation_gym"\|"english_writing"\|weekly_current_affairs\|reasoning_set\|heuristic_drill'` over `app/backend/tests`, `app/frontend/src`, `scripts`, `docs/architecture`.

### Q1c. Which attempt store a runtime set writes to

| item | status | evidence | note |
|---|---|---|---|
| Objective practice attempt store | V | `mock_attempts` + `mock_attempt_responses` (`135_mock_engine_core.sql:93-130`). Template `pyq_practice.py:913-948` | `practice: True` `:918`, `practice_mode` `:919`, `negative_marking: False` `:937`, optional `duration_sec` `:947`. Read, answer, submit and review use the same `mock_engine` routes as mocks (`api/mock_engine.py:164`, `:191`, `:243`, `:363`). |
| Policy `attempt_kind` label | V (unused) | `subject_runtime_policy.py:337` (`learning_session` English; `mock_attempt` Quant/Reasoning; `current_affairs_attempt` GA) | Searched `attempt_kind` in `app/backend/app`: only declarations. Nothing routes on it. |
| Calculation Gym | V (separate) | `calc_gym_sessions` / `calc_gym_session_items` (`245_quant_calc_gym_and_signals.sql:35-84`) | Separate store with SQL-side grading (Q3e). |
| A shared stimulus + N linked items today | V | See below. | |
| Set as a unit (table, FK, or set-level screen) | NF | Searched `practice_set\|question_set\|set_id\|stimulus_scope\|set_scope` in `app/backend/app` and migrations | |

How a shared stimulus with N linked items is stored and served today:
- **Projected PYQ.** The canonical set is `pyq_stimuli` ↔ `pyq_question_stimuli`, N-to-M (`223_pyq_section_stimulus_schema.sql:126-143`, `:213-219`). The projection copies the stimulus onto each bank row's `mock_question_stimuli`. There `pyq_stimulus_id` is lineage only, not an FK (`229_pyq_projection_stimulus_fidelity.sql:47-59`).
- **Authored.** N bank rows share `metadata.stimulus_group`, each with its own stimulus copy (`app/backend/app/admin/authored_content.py:10-17`).
- **Topic practice** keeps an authored case set contiguous and never splits it at the cap:
  - `_topic_order_key` `pyq_practice.py:325-333`, `_cap_topic_rows` `:345-365`.
  - Authored rows are unioned into the topic pool at `:423-426`.
- **Freeze** fails closed if a case-set row's stimuli cannot be read (`generated_mock_attempt.py:197-208`).
- **Review** groups by frozen `pyq_stimulus_id`, only to attach set strategies (`mock_engine.py:1902-1935`).
- **Serving and rendering are always per question** (`mock_engine.py:891-893`; `QuestionRenderer.jsx:23`; drills `Passage` `EnglishDrills.jsx:518-533`).

---

## Q2. Grade-one-question route for practice

ENG-INV-1 §1c's conclusions hold. Its `mock_engine.py` line numbers are stale; the current lines are below.

| item | status | evidence (HEAD) |
|---|---|---|
| Attempt read omits key, explanation and trap | V | `get_attempt` `mock_engine.py:858-949`; `questions_out` `:884-914` has no `correct_option_id`, `explanation`, `common_trap` or numeric spec. `public_sequence` strips `correct_order` (`:900`). |
| Snapshot holds the key | V | `_question_snapshot` `:270-377`: `correct_option_id` `:302`, `numeric_answer` spec `:306`, `explanation` `:307`, `common_trap` `:309`, `sequence` (with `correct_order`) `:367-376`. |
| Answer save does not grade | V | `save_answer` `:1114-1232` returns `{ok, idempotent}` (`:1232`, `:1169`). |
| Per-row pure grader | V | `_grade_response` `:1264-1287` (mcq `:1275-1281`; integer → `_grade_numeric_response` `:1235-1261`; anything else fail-closed to `unattempted`). |
| Ownership check | V | `_fetch_attempt(sb, user_id, attempt_id)` `:1573-1586` filters on `user_id`. |
| Submit re-grades every row | V | `_finalize_submission` `:1290-1433`: grade loop `:1324-1349`, overwrite writes `:1357-1369` ("re-scoring is idempotent… overwrites, not increments", `:1354-1356`). |
| Review gated on `submitted` | V | `get_review` `:1851-1854`; route `api/mock_engine.py:363`. |
| Strategies and explanations live-read at review | V | `strategies_for_questions` `:1879`; `strategies_for_stimuli` `:1930-1933`; verified PYQ / mock explanations `:1892-1900`, `:1956-1958`. |
| Mastery trigger | V | Submit route `api/mock_engine.py:243-301`. `get_or_resolve_pinned_mastery_flag` (`:264`) → `MasteryWriter.process_attempt` (`:277-279`), from persisted rows. Floors: `MIN_ANSWERED_QUESTIONS_PER_ATTEMPT = 5`, `…PER_TOPIC = 2` (`mastery_writer.py:73-74`). Flag `FF_MOCK_MASTERY_WRITES` (`:848`). |
| Practice not excluded from mastery | V | `attempt_evidence.py:8-10`, `:81` ("PYQ practice attempts … funnel through here"). Searched `practice` in `mastery_writer.py`: no hits. |
| Trap drill ships the key | V (confirmed) | `app/backend/app/exam_intelligence/trap_drill.py:83-92` (sets `correct_option_id` from `is_correct` options), `:121` (in payload). |
| Trap drill trusts client `is_correct` | V (confirmed) | `trap_drill.py:398-414`: accepts any boolean `is_correct` from the request and writes it. The comment at `attempt_evidence.py:45-46` ("server computes is_correct") is contradicted by the code. |

**Minimum backend change for "submit one answer → verdict + explanation + strategies for that question only" (INFERRED from the above):**
1. **Route.** Add `POST /api/study/mocks/attempts/{attempt_id}/questions/{question_id}/check` in `api/mock_engine.py`, next to `answer` (`:191`).
2. **Ownership and eligibility.** Call `_fetch_attempt(sb, user_id, attempt_id)`. Refuse unless `status == "in_progress"` **and** `template_snapshot.practice is True`, so mocks can never be checked mid-attempt. Refuse in Timed presentation (see IPL-a).
3. **Read one row.** Read only the `mock_attempt_responses` row `(attempt_id, question_id)`, following the existing per-row select pattern in `save_answer` (`mock_engine.py:1157-1165`).
4. **Grade.** Run `_grade_response(snap, row)`. It uses only that row's frozen snapshot, so no other question's key is touched.
5. **Return only this question's review fields**, mirroring `get_review`'s per-question block (`:1939-1960`):
   - `is_correct`, `correct_option_id` / numeric spec / `sequence.correct_order`, `explanation`, `common_trap`
   - `_explanation_for_snapshot(...)`
   - `strategies_for_questions(sb, [question_id])`
   - for a grouped stimulus, `strategies_for_stimuli` scoped to that question's stimulus group only
6. **Submit interaction.** Submit already re-grades from the frozen snapshot (`:1324-1349`), so a check needs no score write. But the learner could change the answer after seeing the key. Either lock the answer after a check (IPL-b), or have submit treat post-check answers as assisted. This needs one persisted fact per row; see IPL-b and Q8.
7. **Mastery interaction.** Nothing changes unless the check marks the row. Today a checked-then-corrected answer would count as correct mastery evidence at submit. That is why IPL-b and IPL-f must be locked together.

**Tests that pin current behaviour, which a check route must not break**
- `app/backend/tests/study_os/test_mock_integer_scoring.py:123`, `:137`: no numeric key in the attempt read.
- `app/backend/tests/study_os/test_sequence_order.py`: `public_sequence` withholding.
- `app/backend/tests/study_os/test_pyq_explanations_review.py`: review-only explanations.
- `app/backend/tests/current_affairs/test_ca_attempts.py:277`: hidden-key loop on the CA read.

---

## Q3. Existing interaction code to reuse

### Q3a. Drag and reorder

| item | status | evidence | note |
|---|---|---|---|
| `SequenceAnswer` (parajumble) | V | `EnglishDrills.jsx:605-713`. Native HTML5 drag: `draggable` `:641`, `onDragStart` `:647-655`, `onDragOver` `:656-659`, `onDrop` `:660-664`. Tap-swap `:666-673`. Keyboard `:674-679` (Enter/Space → click, i.e. tap-swap only). `aria-pressed` `:642`, `aria-label` `:643` | Helpers `drillEngine.js:53` (`initialArrangement`), `:62` (`matchArrangement`), `:68` (`moveItem`), `:76` (`swapItems`). No arrow-key move and no live announcement. HTML5 drag does not fire from touch (I), so phones rely on tap-swap. |
| Planner board | V | `features/study/planner-board/TaskCard.jsx:33-37`, `PaletteCard.jsx:31-32`, `DayColumn.jsx:49-56`, `:73-78`; keyboard grab/move `PlannerBoard.jsx:200-246`; `aria-live` `:306` | This is the repo's most complete accessible-reorder pattern. |
| Essay idea canvas | V | `features/study/essay/IdeaCanvas.jsx:38-67`, `:74` | Free x/y, mouse only. |
| Drag libraries in `package.json` | NF | `app/frontend/package.json` | No react-dnd, @dnd-kit, react-beautiful-dnd, sortablejs or interactjs. `framer-motion ^11.11.9` (`:12`) is lint-banned in `src/features`, `src/pages`, `src/routes` and `src/shared` (`package.json:66-91`). |
| "Arrange" component | NF | Searched `Arrange\|arrange` component names in `app/frontend/src` | Only comments. |

### Q3b. Stimulus rendering

| item | status | evidence |
|---|---|---|
| Mock shell | V | `QuestionRenderer.jsx:19-23` → `shared/QuestionStimuli.jsx`. Renders `content_text`, or `<img src={asset_url}>` with alt fallback (`QuestionStimuli.jsx:14`, `:45-63`). |
| Drills | V | `Passage` `EnglishDrills.jsx:518-533`. Text only; used at `:538`, `:768`. |
| Bank-side stimulus table | V | `mock_question_stimuli` `229:49-59`. Columns are only `stimulus_type, content_text, language, display_order` plus lineage. |
| Media on the learner path | NF / gap | `pyq_stimuli` has `image/chart/diagram` (`223:131`) and `document_asset_id/asset_locator/alt_text` (`233_pyq_stimuli_media_assets.sql:27-30`). Neither the projection nor `_question_snapshot` (`mock_engine.py:335-345`) carries a media field. No backend code sets `asset_url` outside admin CMS (`admin_exam_intel_cms.py:2416-2527`). The renderer's image branch therefore never receives a URL (I). |
| Passage-level (set) unit | NF | See Q1c. Stimuli are always copied per question. |

### Q3c. Solution strategies and the Improvement Lab

| item | status | evidence | inputs → outputs | outside mock review? |
|---|---|---|---|---|
| `SolutionStrategyPanel` | V | `pages/study/mocks/components/questions/shared/SolutionStrategyPanel.jsx:41` (`if (mode !== "review") return null`); fields `:16-22` | strategy DTOs → stacked list (standard, faster, key observation, worked example, traps). **No tabs.** Per question in `QuestionRenderer.jsx:37`; per stimulus group in `MockReview.jsx:113-125`, `:196-204` | Hard-gated to review. |
| `solution_strategies.py` | V | `strategies_for_questions(sb, ids, strict=False, subjects=None)` `:109-148`; `strategies_for_stimuli(sb, {stimulus_id: [scopes]})` `:151-196`; DTO `ALLOWED_FIELDS` `:31-43` | bank ids → `{qid: [dto]}` | Yes as functions: pure reads with no attempt coupling. Callers are only `get_review` and `improvement_lab`. |
| `quant_heuristics.py` | V | `content_cards` `content_type='quant_heuristic'` + `content_card_links` (`:26-34`); `heuristics_for_questions` `:159`, verified link `:193`, verified + active card `:216-217`, scope match `:96-157`; `list_verified_heuristics_for_topic` `:258-285` | ids → heuristics | The topic lister has **no callers**. |
| `reasoning_strategies.py` | V | `content_type='reasoning_strategy'` (`:27-38`); `strategies_for_questions` `:161`; `strategies_for_stimuli` `:276` (link by `stimulus_id` `:296-299`; all-question scope match `:284-290`) | ids or stimulus scopes → strategies | As above. |
| `improvement_lab.build_feed(sb, user_id, subject_family)` | V | `app/backend/app/study_os/improvement_lab.py:50-196`; routes `GET /api/study/improvement-lab/quant` and `/reasoning` (`api/study_os.py:976-999`) | last ≤30 submitted `mock_attempts` → per-strategy evidence ranked wrong-first | Already reads practice attempts (same store). |
| Storage of strategy cards | V | `content_cards` (`291_content_cards_generalisation.sql:89-131`); `content_card_links` with exactly one target `question_id → mock_question_bank` or `stimulus_id → pyq_stimuli` (`292_…:81-97`) | | |

### Q3d. Branch `agent/gqr-s7-reasoning-set-strategies` vs main

| item | status | evidence |
|---|---|---|
| Branch tip | V | `f3665bb8` ("test(gqr-s7): cover canonical stimulus ID normalization"). |
| Relation to main | V | `git merge-base origin/main origin/agent/gqr-s7-reasoning-set-strategies` = `f3665bb8`. The tip is an **ancestor of main**: the branch is fully merged and `git diff origin/main...branch` is empty. Files it touched are therefore on main (e.g. `mock_engine.py:1902-1975`, `reasoning_strategies.py:276-323`). |
| Checklist status | V | `docs/status/GQR-Solution-Strategies-Improvement-Lab-Checklist-2026-07-14.md:408-429`: **CODE-FIXED, VALIDATION PENDING**. Open items: "VERIFY DB: reconcile/apply migration 263 and prove the service-role-only privilege matrix" and "OPERATOR: author and verify one canonical set link, then click through a submitted grouped mock". |
| Stale summary row | V | The same checklist `:67` still reads "GQR-S7 … BLOCKED on GQR-S3/GQR-S4". |
| Operator gate | V | `docs/operator-validation/registry.json` gate `gqr-s7-live-validation`: `validation_pending`. |
| Merge-blocking reason | N/A | There is none, because it is merged. The remaining blocker is operator validation (migration 263 is now folded into `content_card_links` by 292). |

### Q3e. Calculation Gym

| item | status | evidence |
|---|---|---|
| Skills | V | `app/backend/app/study_os/calc_gym.py:29-32`: tables, squares, cubes, square_roots, cube_roots, fraction_percent, ratio_simplify, approximation, multiplication_patterns. |
| Generator | V | `_one_item` `:45-87`; seeded `generate_items` `:90-102`; version `cgg_v1` `:24`. |
| Session lifecycle | V | `create_session` `:110-158` (RPC `create_calc_gym_session`, prompts only); `get_session` `:161`; `submit_session` `:234-264`. |
| Routes | V | Launch only via hub mode `calculation_gym` (`subject_practice.py:196-213`), hard-coded to skill `tables`, 20 items, 180 s (`:58-60`). `GET`/`POST` session routes in `api/calc_gym_practice.py:19`, `:32-64`. |
| Grading | V | Server-side in SQL: case-insensitive, whitespace-stripped string compare (`245:274-276`). Per-item time clamped. Late submit raises `expired`. |
| Frontend | V | `pages/study/CalculationGymShell.jsx` (194 lines); `features/study/calculation-gym/useCalculationGym.js`; route `appRoutes.jsx:121`. One item at a time; per-item client timing `:52-59`. |
| Defect | V | On expiry the form is withdrawn without auto-submit, so answers are lost (`CalculationGymShell.jsx:79-83`, `:157-159`). |
| Timed / speed / accuracy modes | Partial | One timed countdown mode only. `speed_gap` / `calculation_gap` come from `quant_signals.py:28-95` over mock time ratios, not gym sessions (I). |

### Q3f. `numeric_answer` / `integer` grading (for P11)

| item | status | evidence |
|---|---|---|
| Storage | V | `mock_question_bank.numeric_answer jsonb {value, tolerance}` and `mock_attempt_responses.numeric_answer` (`250_integer_numeric_answer.sql:14-22`). |
| Grading | V | `mock_engine.py:1235-1261`: absolute tolerance, default 0, read from the frozen snapshot. A non-number counts as unattempted. |
| API | V | `AnswerBody.numeric_answer: float \| None` (`api/mock_engine.py`). |
| UI | V | `NumericalAnswer.jsx:51-57` (`inputMode="decimal"`); mapped for `integer`/`numerical`/`numerical_answer` in `QuestionRenderer.jsx:15`. |
| Free-text (non-numeric) typed answer | NF | Objective types are `mcq, integer, msq` (+ the descriptive family). The only exact-string grading is Calculation Gym. `pyq_bulk_import.py:226` says "no correct_text_answer import". |

---

## Q4. Metadata each primitive needs vs what exists

"Home if absent" is a proposal, not a finding. Rule applied: `mock_question_bank.metadata` (authored, migration 309) or `pyq_questions.metadata` (PYQ, frozen at attempt start like `correct_order`) first; `content_cards` with a new `content_type` for reusable teaching content; a new table only for per-user state.

| P | primitive | item / set metadata needed | existing carrier (evidence) | home if absent |
|---|---|---|---|---|
| P1 | stimulus workspace | set key; stimulus content and type; media; question ↔ set order | **Partial.** PYQ: `pyq_stimuli` + `pyq_question_stimuli.display_order` (`223:126-143`, `:213-219`), lineage `mock_question_stimuli.pyq_stimulus_id` (`229:52`). Authored: `metadata.stimulus_group` (`authored_content.py:10-17`). Media only on `pyq_stimuli` (`233:27-30`) | Freeze a set key into the snapshot (`stimulus_set_key` = `pyq_stimulus_id` or `stimulus_group`). Add `asset_url`/`alt_text` to the stimulus snapshot (projection + `_question_snapshot`). No new table. |
| P2 | highlight + evidence pin | per item: the passage span(s) that justify the key (char offsets into the stimulus) | NF (searched `evidence_span\|evidence_pin\|span_start` outside `writing_practice`) | `metadata.interaction.evidence_spans: [{stimulus_ref, start, end}]` (authored) / `pyq_questions.metadata.evidence_spans` (PYQ). Learner pins are per-user → event (Q8). |
| P3 | constraint board | entity set; slot geometry (seating row/circle/floor/box/schedule); clue list (text + machine form); solution grid (server-only); case branches | NF (searched `seating\|constraint\|clue\|floor\|puzzle_spec`) | Set-level spec. One record per set, keyed by set key: `metadata.interaction.board` on the set's lead row, or a `content_cards` row with `content_type='puzzle_spec'` linked by `stimulus_id`. The solution never leaves the server ("check my board" = server compare). |
| P4 / P13 | syllogism case viewer | statements in normalised form (All/Some/No A–B); conclusions; possible-case diagrams | NF | `metadata.interaction.syllogism` on the item. |
| P5 | token selector (error spotting) | segment boundaries (A/B/C/D, or token offsets); erroneous segment id; "no error" flag | NF. `parajumble` segments exist only inside `correct_order` (`sequence_order.py:33`) | `metadata.interaction.segments` + key in the server-only snapshot. For PYQ, derivable from options like `scripts/backfill_sequence_order.py` (same worksheet pattern). |
| P6 | drag reorder | segments; correct order; option ↔ order map | **Exists.** `pyq_questions.metadata.correct_order` (`sequence_order.py:33`, `:81-153`; frozen `mock_engine.py:367-376`) | Authored rows have no `correct_order` path. Add `metadata.correct_order` on `mock_question_bank` with the same validator. |
| P7 | rough sheet + numeric entry | none beyond `numeric_answer` | **Exists** (`250:14-22`) | The rough sheet is client-only scratch (no store). |
| P8 | step reveal + method tabs | ordered solution steps; method variants | **Partial.** `pyq_question_explanations.solution_steps` (structured, verified, `authored_content.py:18-24`); `content_cards` standard / faster method (`291:104-106`); panel shows them stacked, review-only (Q3c) | No new data. The change is to serve steps after a check (IPL-b) and render steps one at a time. |
| P9 | hint ladder | ordered hints (1..n), each with a cost | NF (searched `hint` in study code: admin/scraping only) | `content_cards` `content_type='hint_ladder'` linked per question (reviewed lifecycle already there), or `metadata.interaction.hints`. Use is logged as an event (Q8). |
| P10 | grid board (persons × attributes) | row/column labels; solution cells (server-only) | NF | Same home as P3 (`board.kind='grid'`). |
| P11 | type-in answer | numeric: exists. Text: accepted forms + normalisation | Numeric **exists**. Text NF (Q3f) | `question_type` enum value + grader branch (migration on `mock_question_type`), or reuse `integer` where numeric. |
| P12 | reasoned elimination | per wrong option: an elimination reason in {beyond passage, too extreme, contradicts, partly true} | **Partial tag source.** `pyq_option_patterns.pattern_type` (`032:110-118`: `extreme_value`, `common_trap`, `concept_confusion`, `elimination_pattern`…), keyed on `pyq_options`. Bank options carry `pyq_option_id` (migration 307), so a bridge exists. Option rationales in structured explanations (`authored_content.py:18-24`) | Vocabulary mismatch: the P12 labels are not the `pattern_type` set. Needs a mapping or `metadata.interaction.elimination` per option. The learner's choice per option is an event. |
| P14 | difficulty ladder | band F / F+ / O / O+ / X per item | **Partial.** `difficulty easy/medium/hard` (`135:67`); `metadata.exam_tier foundation/officer` (`authored_scope.py:97`) is *scope*, not difficulty; `metadata.rubric_level L1–L4` (`authored_content.py:36`) | `metadata.band` (server-only, never serialised to learners). Do not overload `exam_tier`. |
| P15 | inequality chain builder | statements as relations; conclusions | NF | `metadata.interaction.inequality`. |
| P16 | family-tree builder | persons, relations, gender | NF | `metadata.interaction.family`. |
| P17 | direction plotter | moves (dir, distance), start | NF | `metadata.interaction.direction`. |
| P18 | code-mapping table | word ↔ code pairs | NF | `metadata.interaction.code_map`. |

Cross-cutting facts behind this table:
- **Snapshot coverage.** `metadata` is **not** copied into the snapshot today. Only `sequence` is derived from it (`mock_engine.py:367-376`); `_question_snapshot` has no `metadata` key. Every `metadata.interaction.*` needs a freeze step plus a `public_*` stripper, like `public_sequence`.
- **Projection.** The projection does not use `pyq_questions.metadata` (ENG-INV-1 §2b). PYQ-side keys must be read at freeze time, like `_load_sequence_records` (`generated_mock_attempt.py`).
- **The "MCQ fallback in the same shell" rule** is implemented once: `EnglishDrills.jsx:539-552` (no verified order → MCQ). `freeze_sequence` returns `None` on any invalid record (`sequence_order.py:114-153`). Same pattern per primitive.

---

## Q5. Reasoning catalogue

Sources:
- **TSVs.** `workbench/corpus/qre/lists/general-intelligence-reasoning.tsv` (header `slug exams name topic`, 60 rows, `:2-61`). `GIR-A.tsv` (24 rows) and `GIR-B.tsv` (36 rows) split the same 60 with no overlap. The `topic` column *is* the parent, given by name only; `exams` is empty on every row.
- **Migrations** that name `reas-` slugs: 277, 306, 308. Each inherits the parent from a named anchor (`306:112-121`; `277:20-28`).
- **CAT-WAVE1-1:** `workbench/catalogs/cat_wave1_1_topics.json` (created via the admin API, not a migration); `scripts/cat_wave1_1.py`; `docs/runbooks/cat-wave1-1-catalogue-additions.md`.

### Q5a. Parent map (every catalogue microtopic) (V)

| parent (TSV `topic`) | microtopics (slug without `reas-` and hash) | TSV lines | split |
|---|---|---|---|
| Analogy and Classification | number-and-letter-analogy; odd-one-out-from-a-list; word-and-meaning-analogy | 2–4 | B |
| Blood Relation | coded-blood-relation; direct-relation-from-a-description; family-tree-puzzle-with-generations; relation-with-gender-ambiguity | 5–8 | B |
| Coding-Decoding | conditional-coding-with-rules; letter-shifting-and-alphabet-position; letter-to-symbol-coding; number-and-digit-coding; word-formation-from-given-letters; word-substitution-message-coding (created `277:76-78`) | 9–14 | B |
| Critical Reasoning | cause-and-effect; course-of-action; statement-and-argument-strong-or-weak; statement-and-assumption; statement-and-inference; strengthening-and-weakening-an-argument | 15–20 | B |
| Direction and Distance | direction-of-one-point-relative-to-another; path-tracing-and-final-position; shortest-distance-by-pythagoras; two-person-path-problems | 21–24 | B |
| Inequalities | direct-coded-inequality; either-or-conclusions-in-inequality; multi-chain-inequality-with-linked-variables; symbol-substitution-inequality | 25–28 | A |
| Input-Output | arithmetic-operation-machine; mathematical-operations-sign-interchange (`306:150-153`); shifting-and-rearrangement-machine; step-count-and-intermediate-step-questions | 29–32 | B |
| Order and Ranking | age-and-height-ordering; comparison-and-ordering-by-attribute; position-from-either-end; total-count-deduction-from-positions | 33–36 | B |
| Puzzles | box-and-stack-puzzle; category-and-attribute-matching-puzzle; clock-time-scheduling-puzzle; data-sufficiency-with-numbered-statements (`277:86-88`); day-and-week-scheduling-puzzle; floor-and-flat-double-variable-puzzle; floor-puzzle; month-and-date-scheduling-puzzle; odd-one-out-within-an-arrangement | 37–45 | A |
| Seating Arrangement | circular-arrangement-facing-centre; circular-arrangement-mixed-facing; linear-row-facing-both-directions; linear-row-single-row-one-direction; row-with-unknown-number-of-persons; square-and-rectangular-arrangement | 46–51 | A |
| Series | alphabet-series; alphanumeric-and-mixed-series; letter-and-digit-pair-counting; number-series (`306:135-138`); wrong-number-series (`306:142-145`) | 52–56 | B |
| Syllogism | either-or-and-complementary-pairs; only-and-only-a-few-statements; possibility-conclusions; three-or-more-statement-syllogism; two-statement-syllogism | 57–61 | A |

Reasoning rows **outside** the 60-row TSV (the TSV is stale against these):

| row | creator | parent | status |
|---|---|---|---|
| `reas-venn-diagram-360f6cdd` "Venn diagram" | `308:134-137` (anchor two-statement-syllogism) | Syllogism (I, inherited) | V |
| Figural analogy / classification / embedded figures / spatial visualisation / visual memory (`reas-figural-analogy-d57e5009` …) | `cat_wave1_1_topics.json:126-174` | "Non-verbal Reasoning" (id `175f9260-…`, a live-only parent) | V |
| `reas-clerical-aptitude-842b80f5` (topic level) + word building, indexing, address matching, date-and-city matching, code-and-roll-number classification | `cat_wave1_1_topics.json:181-232` | Clerical Aptitude (new topic) | V |
| `reas-figure-series-and-pattern-completion-f9140d07`, `reas-mirror-water-image-and-paper-folding-a18a0c58` | `workbench/catalogs/topic_catalog_qre.json:753-761` (export) | Non-verbal Reasoning (runbook `:28-31`) | V |

### Q5b. Gap checks

| topic | status | evidence |
|---|---|---|
| Venn-diagram counting | **FOUND (migration only)** | `308:134-137`, under Syllogism by anchor. Not in any TSV. 0 authored items. Its source is SSC CGL 2024 Tier I, 5 occurrences (`308:130`). |
| Dice / cube counting | **NOT FOUND** as a leaf | Searched `dice\|cube\|cubes` over `lists/*.tsv`, `catalogs/*.json` and migrations. Hits are only QA roots/powers (`quantitative-aptitude.tsv:53`) and a CSAT 2025 painted-cube PYQ (`228:726`). Candidate parents: "Spatial visualisation" (CAT-WAVE1) or "Mirror, water image and paper folding". |
| Dictionary order / logical word sequence | **NOT FOUND** in reasoning | Searched `dictionary\|word sequence\|logical (order\|sequence)\|alphabetical order\|meaningful order`. The only hit is the English `logical-order` (sentence order, `205:1025`). The nearest reasoning leaf is Clerical "Indexing". |
| Decision making | **NOT FOUND** in reasoning | Searched `decision[- ]making`. A separate NABARD subject `decision-making` (`dm-` slugs, `topic_catalog_nabard.json:586-605`) is not under Reasoning. |
| Clocks and calendars | **FOUND under Quant › Number System** (as expected) | `quantitative-aptitude.tsv:24` (`clocks-and-calendars … Number System`); `topic_catalog_qre.json:196-197`. Reasoning has only "Clock-time scheduling puzzle" (Puzzles, `gir:39`). |

### Q5c. Authored corpus counts per reasoning microtopic and tier (V)
- **Files:** `workbench/corpus/qre/out/QRE-GIR-A.json` (360) and `QRE-GIR-B.json` (540).
- **Fields:** `microtopic_slug`, `exam_tier`, `rubric_level`.
- **Per microtopic: exactly 5 foundation + 10 officer for all 60** (`Counter((microtopic_slug, exam_tier))` gives 120 keys, values `{5, 10}`). This matches the brief `workbench/corpus/qre/BRIEF_QRE.md:9`, `:14-15`.
- **Rubric levels:**
  - A: L1 26, L2 96, L3 118, L4 120.
  - B: L1 72, L2 160, L3 241, L4 67.
- **0 authored items** for Venn, Non-verbal and Clerical.
- **Live database counts** (projected PYQ + authored, by tier and servable status) are in census block (d).

---

## Q6. Sentence Workshop: EWP readiness

Prefixes: `WP/` = `app/backend/app/study_os/writing_practice/`, `M/NNN` = migration, `EP/` = `app/frontend/src/features/study/english-practice/`.

### Q6a. Launch gate

| item | status | evidence |
|---|---|---|
| Ready set | V | `cms_writing_runtime_ready_types()` = `['sentence_construction']` (`M/226:70-74`). No later migration redefines it (searched all migrations). |
| Source-dependent set | V | `cms_writing_source_dependent_types()` = `sentence_correction, sentence_rewrite, sentence_reconstruction, vocabulary_in_context` (`M/226:76-84`). |
| Paragraph set | V | `cms_writing_paragraph_types()` = `paragraph_writing, summary_writing, precis_practice, essay_practice, letter_practice` (`M/226:86-93`). |
| Gates | V | `cms_writing_gate_open`: `semantic_evaluator` false, `paragraph_release` false, unknown false (`M/226:97-104`). "Opening a gate is a FUTURE migration, never a runtime write" (`:95-96`). |
| Activation checks | V | `cms_activate_writing_prompt` (`M/226`): verified `:149-151`; an active `writing_prompt_targets` row `:159-165`; in ready set `:169-177`; source-dependent needs the semantic gate `:179-185`; paragraph needs `rubric_id` `:188-191` and the paragraph gate `:192-194`; scope `:200-205`. Only this RPC flips `is_active` (`app/backend/app/api/content_studio.py:25`, `:76`). |
| Python mirrors (all `("sentence_construction",)`) | V | `api/writing_practice.py:45`, `:348-362`; `WP/subject_launch.py:18-30`; `WP/planner_tasks.py:43`, `:81-89`. The planner generates only `WRITING_EXERCISE_TYPE = "sentence_construction"` (`WP/planner_tasks.py:48`). |
| Session birth does not re-check readiness | V | `api/writing_practice.py:240-300` checks verified + active + applicable only. |
| Parity test pinned to 226 | V | `app/backend/tests/study_os/test_writing_launch_endpoint.py:351-362` regex-parses migration **226** and asserts it equals the Python constant. A redefining migration must retarget this test. |
| Python/SQL disagreement | V | `_is_source_dependent` (`WP/language_evaluator.py:53-60`) matches `correction`, `grammar` and `vocabulary*` only. It omits `sentence_rewrite` / `sentence_reconstruction`, which SQL lists as source-dependent. |
| Track B (semantic evaluator) requirements | V | Tracker `docs/status/EWP-English-Completion-Tracker-2026-07-10.md:24-33`, `:97-100`: operator shadow evidence (FP ≤5%, FN ≤10%, source-mismatch precision ≥90%, p95 ≤8 s, cost ≤$0.02, **≥500 human-labelled samples per type**, 0 determinism regressions, sign-off); one migration opening `semantic_evaluator` + widening the ready set; `FF_WRITING_LLM_EVAL=live`; `get_language_evaluator()` must stop returning the mock (`WP/language_evaluator.py:461-476`). Gate definitions G5-a…h in `docs/architecture/ewp-semantic-evaluator-adapter.md:259-280`; LIVE not authorised `:308-314`. |
| Calibration size | Note | The brief's "~30-sample human-scored calibration set" for Sentence Workshop LLM suggestions is **far below** Track B's ≥500 per type. They are different gates (suggestion vs authoritative grading). This needs an explicit decision (IPL-j). |

### Q6b. Language evaluator and the style-pass seam

| item | status | evidence |
|---|---|---|
| Issue types the mock emits: 4 of 19 | V | `punctuation` (double space `WP/language_evaluator.py:276-288`; lowercase start `:290-306`); `informal_usage` (lexicon `_INFORMAL_TOKENS` `:143`: gonna, wanna, gotta, kinda, stuff, thing; rule `:308-324`); `subject_verb_agreement` (fixed bigrams `:326-343`); `run_on_sentence` (>45 words `:147`, `:345-362`). |
| Seam | V | `MockLanguageEvaluator.evaluate` (`:264-380`). Issues accumulate in local `issues` (`:274`). A `_style_issues(answer_text, exercise_type)` extend fits **after the run-on rule (`:362`) and before `_apply_lineage` (`:365`)**; the list is then sorted (`:367`). |
| Span helper | V | `utf16_span(text, substring, start_char=0)` `:176-189` (first occurrence via `str.find`). A style pass that reports repeated openers needs `re.finditer` offsets converted with the same UTF-16 arithmetic (`:187-188`). No such helper exists. |
| Output contract | V | `LanguageIssueOut` `:150-173` (extra fields forbidden; spans validated). The frontend re-checks span vs `quoted_text` (`EP/SentenceIssueCard.jsx:15-20`). |
| DB allows the 4 target types | V | `writing_issue_events.issue_type` CHECK `M/205:308-312` includes `word_choice`, `redundancy`, `informal_usage`, `cohesion`. Microtopic map rows `M/205:1038-1058` (legacy slugs, ENG-INV-1 §4c). **No migration needed.** |
| Version bump | V | `LANGUAGE_EVALUATOR_VERSION = "lang-mock-v2"` (`:33`; "bump when the mock rule set changes" `:29-33`). Stored per evaluation; part of the `writing_issue_resolution_events` unique key (`M/205:340-344`). Only `app/backend/tests/study_os/test_writing_language_evaluator.py:167` pins the string. |
| Severity constraint | V | An unresolved `must_fix` blocks completion (`M/238:121`, `:133-134`) and suppresses mastery evidence (`WP/evaluation_worker.py:286`). Style issues must be `advisory` / `should_fix` (I). |
| Existing style logic | V / NF | Sentence split `WP/deterministic.py:22-46`; words-per-sentence balance in the rubric mock `WP/rubric_evaluator.py:75-91`. No passive, opener, combine, compress or precise-word logic (searched); précis compression ratio is doc-only (`docs/architecture/english-writing-practice.md:1007`). |

### Q6c. Frontend components

None of the six declares PropTypes; they use JSDoc only. This conflicts with the CLAUDE.md frontend rule "PropTypes".

| component | path : signature | serves | drag/reorder |
|---|---|---|---|
| `SentenceBuilder` | `EP/SentenceBuilder.jsx:23-36` (unitNumber, promptText, sourceText, exerciseType, minWords, maxWords, requiredWords, initialValue, sessionId, onSubmit, busy, submitLabel) | every non-paragraph type (`pages/study/EnglishPracticeShell.jsx:349-359`) | none |
| `ParagraphBuilder` | `EP/ParagraphBuilder.jsx:65-77`; `PARAGRAPH_EXERCISE_TYPES` `:18-24` | the 5 paragraph types (inert while gated, `:44-49`) | none (outline add/remove only) |
| `WordChips` | `EP/WordChips.jsx:14` (requiredWords, text) | `SentenceBuilder` only | none |
| `RewriteEditor` | `EP/RewriteEditor.jsx:30-40` | `rewrite_required` state (shell `:391-401`) | none |
| `BeforeAfterDiff` | `EP/BeforeAfterDiff.jsx:9` (before, after; word LCS `:67-113`) | `RewriteEditor` | none |
| `SentenceIssueCard` | `EP/SentenceIssueCard.jsx:35` (issue, answerText) | shell `:34` | none |

Combine needs clause drag. The only reusable code is `SequenceAnswer` plus the planner keyboard pattern (Q3a).

### Q6d. Free text from Essay Builder Spine or Answer Writing into EWP

| item | status | evidence |
|---|---|---|
| EWP session birth | V | `POST /api/study/practice/english/sessions` takes `{prompt_id (required), study_task_id?, mode}` (`api/writing_practice.py:54-57`, `:309`). `mode != learning` → 400 (`:314-315`). `writing_sessions.prompt_id NOT NULL` (`M/205:194`). |
| Unit submit | V | `POST /sessions/{id}/units/{n}/submit {answer_text, client_word_count, version_number}` (`:60-65`, `:522`), inside a prompt-bound session only. |
| Essay Builder | V | `essay_brainstorm_blocks.block_text` 1–2000 chars (`api/essay_builder.py:110-129`). No EWP or evaluator call (ENG-INV-1 §5e). |
| Answer Writing | V | `PATCH /api/study/descriptive/attempts/{id}` `answer_text` ≤200k (`api/descriptive_practice.py:38-41`, `:197-209`); self-assessed only (`study_os/descriptive.py:1-11`). |
| **Gap** | NF | No path for learner-authored, prompt-free text into a session. Either `prompt_id` becomes nullable with a text snapshot, or a governed "learner-text" system prompt per type is used (IPL-k). |

### Q6e. `exam_descriptive_requirements` and `writing_rubrics`

| table | seeded? | readers |
|---|---|---|
| `exam_descriptive_requirements` (`M/205:131-180`) | No (no INSERT in migrations, seeds, `scripts/`, e2e fixtures) | None (RLS, grants and registry only: `M/205:867`, `:965-966`; `M/234:24`; `M/312:107`). |
| `writing_rubrics` (`M/205:82-89`) | No | Session snapshot SQL (`M/209:198`; `M/222:58`, `:138`); admin read `content_studio.py:453`, `:478`, `GET /rubrics` `:908-916`; `PromptEditor.jsx:43`, `:94`; rubric scorer via job claim (`WP/evaluation_worker.py:269-273`). No create/update endpoint. |

Seed prompt reality: of the 270 seed rows, only `sentence_construction` 50, `sentence_correction` 150, `vocabulary_in_context` 50 and `paragraph_writing` 20 exist (ENG-INV-1 §4f; re-counted).

### Q6f. Sentence Workshop readiness table

| Workshop exercise | nearest EWP `exercise_type` | launchable? | blocker (path:line) | smallest unblock |
|---|---|---|---|---|
| Combine (drag simple sentences + connector into one complex sentence) | `sentence_reconstruction` | No | Not ready `M/226:73`. Source-dependent `M/226:81` with semantic gate closed `:100`. 0 prompts. Python `_is_source_dependent` omits it (`WP/language_evaluator.py:53-60`). No clause-drag UI. | Decide the grading model (IPL-j). Fastest: a deterministic key (accepted connector + order set) authored as an objective item in the practice runtime (P6 on clauses). Otherwise reclassify out of source-dependent with a deterministic answer key, then a new migration widening the ready set + 3 Python mirrors + retarget the parity test. |
| Precise word (choose the context-fitting word, with a register note) | `vocabulary_in_context` | No | Not ready. Source-dependent `M/226:82`. Every changed answer goes to human review (`WP/language_evaluator.py:104-114`), so no evidence is written. 50 seed prompts but no targets. | As a choice item, it is an MCQ in the practice runtime (with a register note in the explanation): no EWP gate. As free text, Track B. |
| Compress (précis: shorten while keeping key points) | `precis_practice` / `summary_writing` | No | Paragraph type `M/226:90` → `rubric_missing` (no rubric rows) + `paragraph_gate_closed` `:101`. 0 prompts. Compression check doc-only. | Seed one rubric. Deterministic compression ratio + word limit in `WP/deterministic.py`. Prompts with `source_text`. Migration opening `paragraph_release` for these types (§16 gates are an owner decision). Key-point coverage needs semantic evaluation (Track B) or human review. |
| Vary the opening | `sentence_rewrite` | No | Not ready. Source-dependent `M/226:81`. 0 prompts. Python parity gap. | The opener check is deterministic (first-token comparison vs source). Reclassify `sentence_rewrite` as deterministic-checkable or add a workshop variant. Then migration + mirrors + prompts. |
| Upgrade my paragraph (flag generic words, repeated openers, length monotony, passive overuse; learner rewrites) | `paragraph_writing` (or learner text, Q6d) | No | Paragraph gate + `rubric_missing`. No learner-text entry (Q6d). Style rules absent (Q6b). | Deterministic style pass at the seam (`language_evaluator.py:362-365`), advisory severity, version → `lang-mock-v3`, no DB change. Plus the learner-text entry (IPL-k) and the paragraph gate decision. It never rewrites text (issues + rewrite editor already follow this). |

---

## Q7. Difficulty calibration evidence (counts only)

Counts only; no difficulty judgements.

**Data limits**
- RBI PYQ stimuli are absent from the repo (all five RBI exports have an empty `stimuli_export`, `281:29-32`).
- No SSC CGL stimuli are in the repo.
- Sources used:
  - NABARD setups (migration 282) and passages (migration 280)
  - UPSC CSE 2025 CSAT (migration 228, `pyq_stimuli`)
  - `workbench/nabard_blocks.json`
  - `workbench/worksheets/*-EXPLANATIONS-DRAFT.json`
- Puzzle clue counts were made by hand (I). DI "ops" is a regex count of operator+digit over explanation text (I).

| category | sample (exam / year / Qs / source line) | observed range |
|---|---|---|
| Seating / puzzles (10 sets) | NABARD 2023 Q16–19 (`282:79`), Q2–5 (`:56`); NABARD 2022 Q7–10 (`:110`), Q11–14 (`:128`), Q15–17 (`:145`); NABARD 2020 Q1–5 (`:174`), Q11–14 (`:197`); NABARD 2022 Q6–9 (`:221`); NABARD 2021 Q1–5 (`:253`), Q6–10 (`:272`) | **7–12 entities**, with 1–2 attribute sets; **7–14 clues**; **3–5 questions per set** |
| DI sets (10) | NABARD 2022 Q71–76, Q82–86; NABARD 2023 Q15–20; IFSCA 2024 Q11–15, Q21–25; IFSCA 2025 Q20–25; RBI 2022 Q115–119; RBI 2024 Q133–139; RBI 2025 Q132–136; RBI 2026 Q124–127 (explanation drafts) | **4–7 questions per set**; **2–10 solution steps** per question; 1–25 arithmetic ops per question. Excluded: RBI 2023 Q130–138 (9, possibly two sets), and NABARD 2020/2021 sets whose tables are missing. |
| RC passages (14) | NABARD 2020 Q21–25 (659 words, `280:103`), Q38–42 (810, `:188`); 2021 Q21–25 (498, `:277`), Q43–47 (510, `:349`); 2022 Q39–43 (237, `:402`), Q21–25 (340, `:428`); 2023 Q24–30 (339, `:492`); UPSC CSAT 2025: 7 passages of 90–116 words with 1–2 questions each (`228:104-137`) | NABARD **237–810 words, 5–7 questions**; CSAT **19–116 words, 1–2 questions** |
| Error spotting (10) | NABARD 2020 Q43–47; NABARD 2022 Q21–25 (`nabard_blocks.json`); plus NABARD 2023 Q16–19 | **3–5 segments**, usually 4 plus a "no error" option |
| Parajumbles (10) | NABARD 2020 Q48–55; NABARD 2022 Q40, 41, 45 (`nabard_blocks.json`, `280:265`) | **4–8 segments**, including "4 movable + 2 fixed" variants |
| CSAT number system (10 of 84 tagged) | UPSC 2023 Q6, 27, 40, 65; 2024 Q18, 40; 2025 Q10, 35, 76; 2026 Q25 (`UPSC-EXPLANATIONS-DRAFT.json`) | **2–5 solution steps**, 0–9 ops. Full stems exist only for 2025 (migration 228). |

---

## Q8. Signals

| item | status | evidence | note |
|---|---|---|---|
| Time per question (TIME-1, merged #1331 on 2026-12-08) | V | Client `pages/study/mocks/activeTimeTracker.js:1-30` (active time, pauses on switch/hidden); shell sends dwell `MockAttemptShell.jsx:475`, `:498`, `:522`; server stores a monotonic cumulative value capped at duration (`mock_engine.py:1171-1178`) in `mock_attempt_responses.time_spent_sec` (`135:124`) | Practice attempts opened in the mock shell get real time. **Drills still send `time_spent_sec: 0`** (`EnglishDrills.jsx:410`, unchanged). Census (g) measures the live share. |
| Hint use, confidence, evidence pins, method viewed | NF | Searched `hint\|confidence\|evidence_pin\|method_viewed` in `app/backend/app/study_os` and migrations | No columns. |
| Event store that could carry them without a migration | V | `mock_attempt_events` (`138_mock_attempt_events.sql:14-15`, `event_type text`, `payload jsonb`); types validated in app code only ("DB column is unconstrained text so PR3/PR5 can add new event types without a migration", `attempt_event_types.py:1-4`); allowlist `KNOWN_CLIENT_EVENTS` `:41-55`; route `POST /api/study/mocks/attempts/{id}/events` (`api/mock_attempt_events.py:85`) | Adding `hint.revealed`, `evidence.pinned`, `method.viewed`, `answer.checked` = a constant + an allowlist entry. Events are telemetry, not authority (`mock_engine.py:1209-1212`). A fact that must change grading or mastery (e.g. "checked", "assisted") needs a response-level field or a server-emitted event read at submit. |
| Per-response derived signals | V | `mock_attempt_response_classification.signals jsonb` (`137_attempt_analytics.sql:53`) | Written by analytics; could carry assistance flags. |
| `error_type` carrying speed-gap vs concept-gap | V (constrained) | CHECK in `334_corr_1_one_open_correction_per_key.sql:75-82`: `correct, silly_mistake, concept_gap, option_trap, calc_error, time_pressure_unattempted, knowledge_gap, marked_unanswered, skipped`. Rules `attempt_analytics/classifier.py:25-40` | `concept_gap` exists (slow + wrong on medium/hard). **No `speed_gap`** (that is a topic-level signal, not per response). Adding a value = migration + `correction_policy.py` mapping. |
| Existing sibling for speed / calculation gap | V | `quant_performance_signals` (`245_quant_calc_gym_and_signals.sql:97-117`, `signal_type ∈ insufficient_evidence, concept_gap, application_gap, speed_gap, calculation_gap, stable`; comment "Sibling quant signal — NOT a mastery tier"); labeller `study_os/quant_signals.py:28-95` | The architecture already keeps speed out of mastery (`docs/architecture/subject-practice-framework.md`, §5). Reuse it (extend to Reasoning) rather than overloading `error_type`. |

---

## Q9. Habit and exposure

| item | status | evidence | note |
|---|---|---|---|
| EXPO-1 cooldown | V | `app/backend/app/study_os/mock_exposure.py`: `COOLDOWN_CORRECT_DAYS = 30`, `COOLDOWN_WRONG_DAYS = 7` (`:27-28`); `load_seen_set` `:65`; `is_cooling` `:115-120`; `refill_key` `:123`; `seeded_order` `:133` | The docstring `:6-11` says the seen-set covers generated mocks, template mocks **and PYQ practice** (same `mock_attempt_responses` store). |
| Where it is applied | V | `generated_mock_attempt.py:605-612`, `:789`; `mock_blueprint_selection.py:71`, `:511-520` | **Not applied in `pyq_practice.py`** (searched `mock_exposure\|load_seen_set\|seeded_order`: no hits). |
| Reuse by practice-runtime sets | I | `load_seen_set` + `is_cooling` + `refill_key` are stateless helpers over the shared store | Reusable as-is. Policy question: a learner-chosen topic set probably should not hide items (IPL-l). |
| Single due-for-revision definition (study-loop D-decision) | NF as a doc | `docs/audits/INV-LOOP-01_study_loop.md` is not tracked (`git ls-files` no match; also noted in `docs/audits/INV-ADAPT-01_adaptive_mock.md:8`) | The decision text is not in the repo. |
| Due-for-revision in code (interim) | V | `roadmap.is_revise` `app/backend/app/study_os/roadmap.py:596-599` (state mastered ∧ `now - last_practiced > REVISE_AFTER_DAYS`); `REVISE_AFTER_DAYS = 14` (`roadmap_thresholds.py:24`); consumed by ADAPT-1 bucket `adaptive_signals.py:88-94` (`REASON_REVISE = "due_for_revision"` `:45`) | INV-ADAPT-01 `:147`: "REV-1 will own 'due for revision'; `is_revise` is the interim". Conflicting legacy flag: `revision_due = mastery >= 75` (`api/study_os.py:1501`; INV-ROADMAP-01 K3). Unread `user_topic_mastery.next_revision_at` (ENG-INV-1 §8d). |
| Vocabulary retrieval cards | V | SM-2-lite `app/backend/app/services/srs.py:1-88`, used by flashcards (`091_flashcards.sql`, `api/flashcards.py:271-332`), user-authored only (ENG-INV-1 §8d) | Topic-level `is_revise` is the wrong grain for word cards. Per-card due date is the flashcard SRS `due_at`, so vocabulary cards would reuse the flashcard store (IPL-m). |

---

## Decision candidates (for John to lock)

Each has 2–3 options, one recommendation and its blast radius.

**IPL-a. Learn / Practise / Timed: where the mode lives.**
- Options:
  1. Three new launch modes in `WIRED_RUNTIME_MODES`.
  2. One new wired launch mode `interactive_practice`, with a `presentation_mode ∈ learn | practise | timed` request field frozen into `template_snapshot`. Timed reuses the `duration_sec` path.
  3. A client-only toggle.
- **Recommend (2).** The server must know the presentation mode to refuse checks and hints in Timed (Q2 step 2), so (3) is out. (1) triples the pinned strings (Q1b).
- Blast radius: `subject_runtime_policy.py` (adapter, emitter, three family tuples), `subject_practice.py` (handler + request model), `pyq_practice.py` template, the tests in Q1b, the drills post (`EnglishDrills.jsx:378`).

**IPL-b. Grade-one-question semantics.**
- Options:
  1. A new practice-only `…/questions/{qid}/check` route that also **locks** the answer (save refused after check).
  2. A check route without a lock; submit marks post-check changes as assisted.
  3. Ship keys to the client (the trap-drill pattern).
- **Recommend (1).** One nullable `checked_at timestamptz` on `mock_attempt_responses`; `save_answer` refuses when it is set. It is simple, auditable, and needs no assisted-scoring rules. (3) is rejected, as are SEC-FIX-1 and the "no key leak" rule.
- Blast radius: one migration (additive column), `api/mock_engine.py`, `save_answer`, the attempt read (expose `checked`), new tests. Mocks are unaffected (`practice` guard).

**IPL-c. Set unit.**
- Options:
  1. Keep per-question copies. Freeze a `stimulus_set_key` (`pyq_stimulus_id` or `stimulus_group`) into the snapshot and render grouped in the shell.
  2. A new `practice_sets` table.
- **Recommend (1).** All data already exists (Q1c). The selector already keeps authored sets whole. PYQ sets need the same contiguity in `_topic_order_key`.
- Blast radius: `mock_engine._question_snapshot` + `get_attempt` (one key), `pyq_practice` ordering, shell rendering. No migration.

**IPL-d. Home of primitive metadata.**
- Options:
  1. A namespaced `metadata.interaction.<primitive>` on `mock_question_bank` / `pyq_questions`, validated by a per-primitive JSON schema, frozen at start with a `public_*` stripper (the `sequence_order.py` pattern).
  2. `content_cards` per item.
  3. Per-primitive tables.
- **Recommend (1)** for item metadata. `content_cards` only for reusable teaching content (hint ladders, puzzle specs that are shared). The rich widget renders only when the frozen record validates; otherwise MCQ.
- Blast radius: authored import validator (`authored_content.normalise_metadata`), freeze path, one validator module per primitive. No migration (`metadata` jsonb exists, migration 309).

**IPL-e. Difficulty band storage.**
- Options:
  1. A new `metadata.band ∈ F, F+, O, O+, X`, server-only.
  2. Extend `exam_tier`.
  3. Map to `difficulty easy/medium/hard`.
- **Recommend (1).** `exam_tier` is a scope gate (`authored_scope.py:97`, REG-CORPUS-04); overloading it would change who sees what. `band` is never serialised in `get_attempt` or review.
- Blast radius: authored import validator + census. No migration.

**IPL-f. Assistance and mastery.**
- Options:
  1. Learn-mode attempts write no mastery. In Practise, an item with any hint or step reveal before answering is excluded from the mastery delta.
  2. Assisted items are down-weighted.
  3. Everything counts.
- **Recommend (1).** It is deterministic and needs no new weights.
- Blast radius: `attempt_evidence.load_mock_attempt_evidence` (filter on frozen `presentation_mode` and the per-row assisted flag), the `mastery_writer` floor accounting, tests. Needs IPL-g's signal store.

**IPL-g. Where hint, pin, method and confidence signals are stored.**
- Options:
  1. `mock_attempt_events` new types for telemetry, plus one server-written `assisted boolean` on the response row for anything grading or mastery reads.
  2. Response columns for every signal.
  3. Events only.
- **Recommend (1).** Events need no migration. The single column keeps mastery reading authority, not telemetry (`mock_engine.py:1209-1212`). It can share the migration with IPL-b.
- Blast radius: `attempt_event_types.py`, the hint and check routes, one migration.

**IPL-h. Drag implementation.**
- Options:
  1. Extract `SequenceAnswer` + the planner keyboard pattern into one shared reorder primitive (native HTML5 + tap-swap + arrow keys + `aria-live`).
  2. Add `@dnd-kit`.
- **Recommend (1).** No dependency, keeps the 220 KB entry budget, and the existing a11y pattern is proven (`PlannerBoard.jsx:200-246`, `:306`).
- Blast radius: `english-drills/`, a new `shared` or `features/study/practice` component, drills tests.

**IPL-i. Speed-gap vs concept-gap labelling.**
- Options:
  1. Extend `quant_performance_signals` (topic-level sibling) to Reasoning and practice.
  2. Add `speed_gap` to the per-response `error_type` CHECK.
- **Recommend (1).** It already exists, is shadow-versioned, and is explicitly not mastery.
- Blast radius: `quant_signals.py` family scope, signal reads. The `error_type` constraint is untouched.

**IPL-j. Sentence Workshop grading model.**
- Options:
  1. Choice-shaped exercises (Precise word, Combine with a fixed connector set) are authored **objective items in the practice runtime** with deterministic keys. Free-text exercises (Vary the opening, Compress, Upgrade my paragraph) stay in EWP with the deterministic style pass, advisory only. LLM suggestions stay shadow until a separately locked suggestion-calibration gate (~30 human-scored samples), distinct from Track B's ≥500 authoritative-grading gate.
  2. Everything inside EWP, waiting for Track B.
  3. Everything as objective items.
- **Recommend (1).** It ships the learner value with no semantic gate. Track B still governs any authoritative free-text verdict.
- Blast radius: content authoring, `language_evaluator.py` (style pass, version `lang-mock-v3`), no EWP gate migration for the objective half.

**IPL-k. Learner text from Spine / Answer Writing into EWP.**
- Options:
  1. Governed system prompts per type (`metadata.source='learner_text'`, global target, verified via the existing lifecycle). The unit answer *is* the learner's text.
  2. A nullable `writing_sessions.prompt_id` + a text snapshot.
- **Recommend (1).** No change to the `NOT NULL` contract (`M/205:194`) or the birth RPC.
- Blast radius: content (prompt rows + targets), one Spine-slot link, `paragraph_release` decision for paragraph-length text.

**IPL-l. EXPO-1 in practice.**
- Options:
  1. Apply the cooldown only to mixed or recommended sets, not learner-picked topic sets.
  2. Apply it everywhere.
  3. Apply it nowhere.
- **Recommend (1).**
- Blast radius: `pyq_practice` selection for the mixed path only. The seen-set already includes practice.

**IPL-m. Vocabulary retrieval cards: due rule.**
- Options:
  1. Reuse the flashcard SM-2 store (system-authored deck) and its per-card due date.
  2. Use topic-level `roadmap.is_revise`.
- **Recommend (1).** Word cards need per-card scheduling. `is_revise` is topic-grain and interim (REV-1).
- Blast radius: `flashcards` (system-owned cards need an owner/visibility rule, since cards are user-authored only today), plus a content load.

**IPL-n. Trap drill key leak.**
- Options:
  1. Move the trap drill onto the IPL-b check route (server grading) once it lands.
  2. Leave it as is.
- **Recommend (1).** It closes the only client-graded path (`trap_drill.py:91`, `:121`, `:403`).
- Blast radius: `trap_drill.py`, `TrapDrillModal.jsx`, `user_trap_drill_attempts` writer, tests.

**IPL-o. Reasoning catalogue gaps.**
- Options:
  1. Add the missing leaves by migration under existing parents: Dice/cube counting under Non-verbal › Spatial visualisation; Dictionary order under Order and Ranking; Decision making as a new Reasoning topic. Refresh the TSVs to include Venn, Non-verbal and Clerical.
  2. Leave them out until PYQ evidence is tagged.
- **Recommend (1) for Venn (5 SSC CGL occurrences, `308:130`) and the TSV refresh; (2) for the other three** until census (d) shows tagged PYQs.
- Blast radius: catalogue migration, corpus lists, `docs/status/corpus-readiness.md` regeneration.

---

## Proposed PR sequence (one concern per PR)

| tag | concern | depends on | main files |
|---|---|---|---|
| IPL-1 | Runtime registration: `interactive_practice` mode + `presentation_mode` frozen in the template (IPL-a); drills post the new mode | — | `subject_runtime_policy.py`, `subject_practice.py`, `pyq_practice.py`, Q1b tests |
| IPL-2 | Practice check route + answer lock + `assisted` column (IPL-b, IPL-g): one additive migration | IPL-1 | `api/mock_engine.py`, `mock_engine.save_answer`, migration |
| IPL-3 | Shared practice shell: grouped stimulus workspace via `stimulus_set_key` (IPL-c), media fields on the stimulus snapshot, MCQ fallback rule; English drills become its first tenant | IPL-1, IPL-2 | `mock_engine._question_snapshot`, projection, `features/study/practice/*`, `english-drills/` |
| IPL-4 | `metadata.interaction` schema + validators + freeze/strip (IPL-d) + `metadata.band` (IPL-e) | IPL-3 | `authored_content.py`, new `study_os/interaction_meta.py`, `generated_mock_attempt` freeze |
| IPL-5 | Primitives batch A (English/RC): P5 token selector, P6 shared reorder (IPL-h), P11 type-in, P12 reasoned elimination, P2 evidence pin | IPL-4 | frontend primitives, grader branch for text type-in |
| IPL-6 | Hint ladder P9 + assistance events + mastery exclusion (IPL-f) | IPL-2, IPL-4 | `attempt_event_types.py`, `attempt_evidence.py`, `content_cards` `hint_ladder` |
| IPL-7 | P8 step reveal + method tabs: serve verified steps and strategies after a check, one step at a time | IPL-2 | `SolutionStrategyPanel` (drop the review-only gate behind `checked`), `PyqExplanationPanel` |
| IPL-8 | Reasoning boards: P3/P10 constraint + grid board with server "check my board", P4/P13, P15–P18 | IPL-4 | puzzle spec validator, board components, check endpoint |
| IPL-9 | Signals + exposure: drills/time capture parity, Reasoning speed signal (IPL-i), EXPO-1 on mixed sets (IPL-l); trap drill onto the check route (IPL-n) | IPL-2 | `quant_signals.py`, `pyq_practice.py`, `trap_drill.py` |
| CNT-IPL-1 | Reasoning catalogue gaps (Q5) + `band` backfill on authored rows | IPL-4 | catalogue migration / content import |
| CNT-IPL-2 | Authored interactive sets per Reasoning microtopic (puzzle specs, grids, syllogism forms) | IPL-8, CNT-IPL-1 | content only |
| CNT-IPL-3 | Run the parajumble `correct_order` backfill (operator) + error-spotting segment worksheets for P5 | IPL-5 | `scripts/backfill_sequence_order.py`, new segment worksheet script |
| EWP-SW-1 | Deterministic style pass (`word_choice`, `redundancy`, `informal_usage`, `cohesion`; advisory) at `language_evaluator.py:362-365`, a UTF-16 multi-match span helper, `lang-mock-v3`, `_is_source_dependent` parity fix | — | `WP/language_evaluator.py`, tests |
| EWP-SW-2 | Workshop objective exercises (Precise word, Combine) as practice-runtime items (IPL-j) | IPL-5 | content + P6 on clauses |
| EWP-SW-3 | Learner-text entry from Spine slots (IPL-k) + Compress deterministic ratio check + rubric seed; `paragraph_release` opening is a separate owner-gated migration | EWP-SW-1 | `WP/deterministic.py`, Spine link, prompt rows |

**Corpus readiness note.** CNT-IPL-1/2/3 change the corpus shape and must regenerate `docs/status/corpus-readiness.md` (CLAUDE.md §Corpus readiness).

---

## Commands run

All are read-only against the repository; there was no database or API access.

1. `git status`, `git fetch origin main`, `git fetch --deepen=600`, `git checkout -b investigate/inv-ipl-01 origin/main`, `git merge-base --is-ancestor origin/main HEAD`
2. `git diff --stat e48ec93 HEAD -- <ENG-INV-1 source set>` (staleness check)
3. `git ls-remote origin 'refs/heads/agent/gqr*'`; `git fetch origin agent/gqr-s7-reasoning-set-strategies`; `git merge-base origin/main origin/agent/gqr-s7-reasoning-set-strategies`
4. `sed -n` / `grep -n` reads of the files cited above. Mode-string pin search: `grep -rln '"topic_pyq"\|"timed_practice"\|"calculation_gym"\|"english_writing"\|weekly_current_affairs\|reasoning_set\|heuristic_drill'`
5. `grep -rn "mock_exposure\|EXPO-1\|TIME-1"`, `grep -rn "due.for.revision\|is_revise\|REVISE_AFTER_DAYS"`, `git log --grep='TIME-1\|EXPO-1'`
6. `python3 -I` over `workbench/corpus/qre/lists/general-intelligence-reasoning.tsv` to build the census VALUES list (60 rows)
7. Three read-only search agents (Q3; Q5+Q7; Q6). Their load-bearing citations were spot-checked: `M/226:70-104`, `language_evaluator.py:53-60`, `:362-367`, `pyq_practice.py:398`, `:423-450`.
