# INV-ADAPT-01 (rev 2) — Adaptive mock readiness investigation

- **Mode:** investigation only. No code edits, migrations or live-DB access. Single pass.
- **HEAD:** `e73be03` on `inv/INV-ADAPT-01` (= `origin/main` after `git fetch origin main`; contains MOCK-FIX-2 merge `72af9ee`).
- **Date:** 2026-12-08.
- **Companion SQL:** `workbench/sql/INV-ADAPT-01_census.sql`. It is read-only and has **not** been run against Supabase. It was run once, top to bottom, against an empty local Postgres 16 schema built from the column list in its header. That run proves syntax only, plus the index plan of block H. The schema was then thrown away.
- **Graph:** `graphify-out/GRAPH_REPORT.md` says "Built from commit `3af5946f`" (2026-09-23), so it is stale relative to HEAD. Every claim below was re-read from source at HEAD.
- **Priming gaps:** `docs/audits/INV-LOOP-01_study_loop.md` and `docs/audits/SYL-1_notes.md` are **not on HEAD** (`git ls-files` has no match), so they were not read. The following were read:
  - `docs/audits/INV-SYL-01_syllabus_depth_progress.md`
  - `docs/runbooks/mock-fix-2-generated-mock-modes.md`
  - `docs/study_os/mock-engine-v2-study-os-integration.md`
  - `AGENTS.md`
- **Shipped context check:**
  - **MOCK-FIX-2 (#1322):** confirmed on HEAD (see Q1 for the files).
  - **TIER-1 (#1321):** confirmed (`mock_blueprint_selection.py:639-668`, `authored_scope.py:404`).
  - **SPINE-1:** confirmed (`mastery_writer.py:77`, `:136`; migration `332`).
  - **SPINE-2:** no tag found on HEAD.
  - **CORR-1:** no tag on HEAD. Correction tasks are the pre-existing `mock_correction_tasks` path (Q3).
  - **REV-1:** not on HEAD (as stated in the brief).

---

## Executive summary

1. **Mode seam:** a fourth mode registers in `mock_modes.MODES` (`mock_modes.py:34-37`) and must supply targets (`section_targets` `:109-134`), a time rule (`time_limit` `:181-250`) and a readiness keep-set (`section_status` `:260-296`). It also needs a case in the API `Literal` (`api/generated_mock.py:46`) and in the options dict (`generated_mock_attempt.py:924-928`).
2. **Adaptive cannot be "short shell + topic filter":** the topic filter is a hard set filter with no weights or quotas. It is applied to every targeted section (`mock_blueprint_selection.py:578`, `:608-614`), and `persist_and_start` discards `topic_ids` unless the mode is `topic` (`generated_mock_attempt.py:472`). Selection needs a ranking input.
3. **The seam already exists and is empty:** the ladder carries inert `exposure_cooldown` and `personalization` steps (`mock_blueprint_selection.py:79`, `:486-487`). Their candidates arrive id-sorted (`:284`, `:495`) and are cut at `[:target]` (`:509`/`:512`). The blueprint `source` CHECK already admits `'personalized'` (`174:47`, `231:23-31`); only the Python gate rejects it (`mock_blueprint.py:276`).
4. **Selection is deterministic by id today:** the same user, phase and mode draws the same questions every time the pool is unchanged. Exposure control is a gap for the shipped modes too, not just adaptive.
5. **Difficulty data:**
   - **Authored tag:** `mock_question_bank.difficulty` (easy/medium/hard, nullable, `135:67`, `136:117-118`) and `expected_time_sec` (`135:75`).
   - **No calibrated statistics:** there are no p-value, IRT or measured-time columns.
   - **The tag is never used:** the generated path never sets `difficulty_mix` (the envelope has no such key, `mock_blueprint.py:140-143`), so the difficulty step always runs `applied_no_mix`.
   - **Empirical difficulty is derivable:** `mock_attempt_responses` has `is_correct` and `time_spent_sec` (`135:116-129`) for every user.
6. **User signals split by allowlist:**
   - **Allowlisted users only:** `user_topic_mastery` (live delta), `user_topic_error_patterns` and correction drafts are written only when the flag is live (`mastery_writer.py:237-242`).
   - **All users:** `mock_mastery_shadow` (`:235`), `mock_attempt_topic_breakdown` (`mock_engine.py:1334`) and raw responses.
   - **Shadow is not cumulative:** for non-allowlisted users every attempt's shadow starts from the user's live mastery row, or 50 when they have none (`mastery_writer.py:390-396`, `:408`).
7. **Roadmap and planner reuse:**
   - **Roadmap:** `roadmap.build_roadmap(sb, user, exam)` is callable without HTTP (`roadmap.py:426`).
   - **Planner scoring:** `_score_topic` is pure (`planner.py:961`), but its inputs are assembled only inside `_compute_plan` for the user's **target** exam (`:1617`, `:1811`), and the scored list is never returned.
8. **Seen-question tracking exists implicitly:**
   - **Indexed per-user read:** `mock_attempts(user_id)` + `mock_attempt_responses(attempt_id)` (`135:135`, `:137`) cover template mocks, generated mocks and PYQ practice (`231`).
   - **Trap drill:** stored separately (`106:9-18`), mapped to bank rows through `pyq_question_id` (`183:47`).
   - **Per-question statistics are unindexed:** `mock_attempt_responses` has no `question_id` index.
9. **Feedback loop is mode-agnostic:** submit → score → compatibility row → analytics → `MasteryWriter` → corrections → regen triggers never read mode or source, so an adaptive attempt needs **no new writer**.
   - **Mode blindness distorts readers:** `mock_tests` (the compatibility row) carries no mode or time, and the planner's `_mock_drift_trigger` compares the last two mock percentages against the two before them across modes (`planner.py:2378-2400`).
10. **Governance blocker:** adaptive selection is the planned **A-PR5**, marked BLOCKED until the live mastery gate is clean (`docs/status/career-copilot-checklist.md:58`, `docs/study_os/mock-engine-v2-study-os-integration.md:129`, `:328`). With live writes on only 3 allowlisted users, most learners have no live per-topic signal to adapt on.

---

## Preflight

| Gate | Result | Evidence |
|---|---|---|
| P1 clean tracked tree | PASS | `git status --porcelain --untracked-files=no` empty before branching |
| HEAD descends from origin/main | PASS | branch created from `origin/main` (`e73be03`) after `git fetch origin main` (local `origin/main` was `db33a5c`, pre-merge) |
| HEAD contains `72af9ee` | PASS | `git merge-base --is-ancestor 72af9ee origin/main` |

---

## Q1 — Mode seam

### Q1.1 What a mode is today

| Concern | Where | What the mode supplies |
|---|---|---|
| Registry | `mock_modes.py:34-37` | constant and membership in `MODES` |
| Per-section targets | `section_targets` `mock_modes.py:109-134` | `{section_id: target}`. Full = pattern counts; short = `short_targets` `:80-106`; topic = one section × 10/20/30 |
| Pool narrowing | `build_blueprint_with_selection(topic_ids=…)` `mock_blueprint_selection.py:535`, `:578`, `:608-614` | a **set** of topic/microtopic ids (topic mode only, `generated_mock_attempt.py:472`, validated `:420-434`, `:487-491`) |
| Time rule | `time_limit` `mock_modes.py:181-250` | per-mode branch; unknown mode raises (`:250`) |
| Readiness rule | `section_status` `mock_modes.py:260-296`, `outcome_for` `:299-308` | keep-set of verdict reasons (full adds `thin_mcq_pool`, `:282-284`) plus `pool_below_target` / `selection_below_question_count` |
| Request surface | `api/generated_mock.py:46` (`Literal["full","short","topic"]`), `:50` | the body fields |
| Start orchestration | `persist_and_start` `generated_mock_attempt.py:437-695` | full skips `targets_for` (`:507`); mode-specific shortfall (`:566-588`) and `section_reasons` (`:600-613`); `topic_filter` record (`:631-633`) |
| Options | `build_mode_options` `generated_mock_attempt.py:761-930` | `modes` dict with full/short (`:924-927`); topic sections (`:881-912`) |
| Learner UI | `GeneratedMockLauncher.jsx:387-404` | one card per mode |

### Q1.2 Can adaptive be "short/full shell + per-user topic weights" by reusing topic filtering?

**No, not without changing the filter's shape.**
- **It is a filter, not a weight.** `topic_filter` is a `set` (`mock_blueprint_selection.py:578`) that removes rows (`:608-614`). It has no way to say "60% weak topics, 40% the rest".
- **It is phase-wide.** The same set narrows every targeted section (`:604-614` runs per section with the one filter). Under a short shell, any section whose mapped subjects hold none of the chosen topics drops to zero and reports `pool_below_target` (`mock_modes.py:287-288`).
- **The start path discards it for other modes** (`generated_mock_attempt.py:472`) and validates it against a single section (`:487-491`).
- **What reuse would give at best** is "restrict each section to its weak topics". That needs a per-section topic map instead of a flat list, and it gives up pattern-proportional coverage inside a section.

### Q1.3 The minimal seam (identification only)

- **Function:** `_select_section` (`mock_blueprint_selection.py:465-520`).
  - **The empty step:** its `personalization` step is a recorded no-op (`:487`), and it receives `candidates` in id order (`:495`).
  - **Order is preserved:** the source-mix and difficulty steps keep the incoming order within each bucket (`_apportion_order` `:288-325`). A ranked candidate list would therefore survive them.
- **Threading:** `build_blueprint_with_selection` (`:523-536`) already takes two MOCK-FIX-2 hooks (`targets_for`, `topic_ids`). A third input (a per-row rank, or per-topic quotas inside a section) would pass through to both `_select_section` call paths: same tier (`:678-684`) and tier fallback (`:647-668`).
- **Recording:** `selector_snapshot` already lists the steps per section (`:708`, `:727-733`), so a filled `personalization` step is auditable without schema change.
- **Source value:** blueprint `source='personalized'` is already allowed by the DB CHECK (`231:23-31`). The only refusal is `mock_blueprint.py:276`. Recording adaptive as a `mode` inside `template_snapshot` needs no schema change either (MOCK-FIX-2 stores `mode` in JSON, `generated_mock_attempt.py:626-641`).
- **Targets / time / readiness:** an adaptive mode can return the short or full targets unchanged, so `section_targets`, `time_limit` and `section_status` need only a new `mode ==` branch that delegates.

---

## Q2 — Difficulty

### Q2.1 What is stored

| Source | Column | Shape | Evidence |
|---|---|---|---|
| Bank (all generated/practice questions) | `difficulty` | `text` ∈ easy/medium/hard, **nullable** | `135_mock_engine_core.sql:67`; tightened `136:109-118` |
| Bank | `expected_time_sec` | `int`, nullable (authored estimate) | `135:75` |
| PYQ source | `pyq_questions.observed_difficulty`, `expected_solve_time_sec` | `text`, `int`, nullable | `032_pyq_question_intelligence.sql:54-55` |
| Coverage / sections | `expected_difficulty`, `difficulty_level` | phase/topic labels, not per question | `030:86`, `:105` |
| Per-attempt analytics | `mock_attempt_topic_breakdown.difficulty_breakdown` | jsonb per topic per attempt | `137:32-44` |
| **Calibrated stats** (p-value, IRT a/b/c, response-time distribution) | — | **absent** | no matching column in any migration (grep `p_value\|irt\|discrimination` → none on bank/pyq tables) |

**Used?** No, on the generated path.
- `_select_section` applies a difficulty mix only when the envelope section has `difficulty_mix` (`mock_blueprint_selection.py:505-513`).
- The generated envelope never sets it: the section keys are listed at `mock_blueprint.py:128-146`, with `difficulty_level` but no `difficulty_mix`.
- `difficulty_mix` exists only on the legacy template path (`mock_engine.py:472`, `admin/mock_templates.py:20`).

### Q2.2 Coverage % per exam per source

Not knowable without live data. Census **block C** returns, per exam × source (`pyq_projection` / `authored` / other `source_kind`):
- rows
- % with `difficulty`
- the easy/medium/hard split
- rows with `expected_time_sec`

Census **block C2** returns PYQ-side `observed_difficulty` and solve-time coverage.

### Q2.3 Empirical difficulty

- **Derivable for every user:** `mock_attempt_responses` stores `selected_option_id`, `is_correct` and `time_spent_sec` per question per attempt (`135:116-129`).
  - The writes are not allowlist-gated: scoring runs at `mock_engine.py:1108-1240`.
  - PYQ practice writes into the same tables (`231` header).
  - Trap drill adds `user_trap_drill_attempts.is_correct` on PYQ ids (`106:9-18`).
- **Census:** block D1 buckets questions by answer count (1-4 / 5-9 / 10-29 / 30+). Block D2 lists p-value and mean time per question with ≥5 answers.
- **Cost note:** there is no index on `mock_attempt_responses(question_id)`; the only index is `(attempt_id)` (`135:137`, unique `uq_mar_attempt_question (attempt_id, question_id)` `:131-132`). A per-question aggregate is a full scan, fine offline and not at start time.

---

## Q3 — User signals available at mock start

| Signal | Source | Writer / function | All users or allowlist |
|---|---|---|---|
| `user_topic_mastery` | `033:36-65` | W1 `MasteryWriter._apply_mastery` → RPC `apply_mock_mastery_delta` (`mastery_writer.py:434-459`, `332`) only when flag is `live` (`:237-238`); W2 legacy self-reported review (`canonical.py:2627`, per INV-SYL-01 Q4.2) | **W1: allowlist only** (`resolve_effective_mastery_flag` `mastery_writer.py:660-700`, fail-closed to shadow). W2 rows can exist for anyone who used the legacy review, unaudited |
| `user_topic_mastery_audit` | `144:16-27` | same RPC | allowlist only |
| `mock_mastery_shadow` | `144:1-14` | `_write_shadow` (`mastery_writer.py:402-432`), called before the live branch (`:235`) | **all users** while the flag ≠ `off`. `current_mastery_db` comes from `user_topic_mastery` or 50 (`:390-396`), so for shadow users each row is an independent per-attempt delta and **not a running score** |
| `user_topic_error_patterns` | `033` | `_apply_error_patterns` (`mastery_writer.py:461-480`), live branch only (`:241`); also read by `attempt_derivation.py:416` | **allowlist only** for generated attempts |
| Correction tasks | `mock_correction_tasks` `063:29-41` (keyed by `mock_test_id`) | `_draft_correction_tasks` (`mastery_writer.py:503-571`), live branch only (`:242`); recovery `mock_engine.py:2203-2240`; apply/list `study_os/mocks.py:206-537` | **allowlist only** for generated attempts. "CORR-1" is not a tag on HEAD |
| Per-attempt topic accuracy | `mock_attempt_topic_breakdown` `137:32-44` | `attempt_analytics.compute_and_persist` (`mock_engine.py:1334`, `:2179`) | **all users** |
| Raw responses | `mock_attempt_responses` | scoring (`mock_engine.py:1108-1240`) | **all users** (incl. PYQ practice) |
| Roadmap studied / Weak / Revise | `roadmap.py` | `build_roadmap(sb, user_id, exam_id)` `:426-435` → `load_roadmap_inputs` `:99-215`, `derive_roadmap` `:314-414`; Weak = score < 50 ∧ ≥ 2 audited attempts (`:248-249`, `roadmap_thresholds.py:14`, `:21`); Revise = mastered ∧ > 14 days (`:252-255`, `:24`) | **Callable without HTTP** (pure loader + derivation; raises `RoadmapReadError`). Weak/Revise need audited attempts, so in practice they are **allowlist only**; `studied` also counts completed plan tasks (all users). REV-1 will own "due for revision"; `is_revise` is the interim |
| Planner topic score | `planner._score_topic` `planner.py:961-1013` | pure function over `(cov, pyq_count, mastery, has_errors, weights, pinned, snapshot)` | **The function is standalone; its inputs are not.** Coverage priority, PYQ counts, snapshots, priors and weights are assembled inside `_compute_plan` (`:1597-1929`) for the user's **target exam** only (`_resolve_target_exam` `:1617`). The scored list is annotated in place (`:1811-1825`) and not returned (`compute_draft_plan` `:2068` returns tasks, capped ≤ 8 `:1742-1750`). `_load_user_signals_ex` (`:741-800`) is callable standalone |
| Accuracy from PYQ practice + mocks | responses + `mock_generated_blueprints.source` (`pyq_practice_*`, `231`) | derivable by join (census block E) | **all users** |

---

## Q4 — Seen-question tracking

- **Generated mocks, template mocks and PYQ practice:**
  - **Columns:** `mock_attempts(user_id, status, submitted_at, template_id, generated_blueprint_id)` joined with `mock_attempt_responses(question_id, selected_option_id, is_correct, updated_at)`.
  - **Origin:** comes from `mock_generated_blueprints.source` (`exam_realistic` vs `pyq_practice_paper|section|topic`, `231:23-31`) or from `template_id` (`175:16-41`).
  - **Last answered:** `mock_attempts.submitted_at`; responses carry only `updated_at` (`135:128`).
- **Trap drill:** `user_trap_drill_attempts(user_id, question_id → pyq_questions, is_correct, attempted_at)` (`106:9-18`) with an index on `(user_id, question_id, is_correct)` (`106:24`). It maps to bank rows through `mock_question_bank.pyq_question_id` (`183:41-47`, partial index).
- **Current affairs:** `current_affairs_attempt_responses(mock_question_id, is_correct)` (`253:95-105`) is a separate attempt table.
- **Indexes:** `idx_mock_attempts_user_id` (`135:135`) and `idx_mock_attempt_responses_attempt_id` (`135:137`). The scratch EXPLAIN (census block H) plans the per-user seen set as two bitmap index scans with a nested loop, so no new index is needed for a per-user read.
- **Start-time cost:**
  - **Query count:** one read of the user's submitted attempts, then the responses for those attempt ids, chunked the way `generated_mock_attempt._chunks` / `_read_paged` already do (`:76-92`).
  - **Size:** grows with lifetime answers. Census block E gives p50/p90/max distinct seen per user and origin, which sizes it.
  - **Not per-user:** per-question p-values (Q2.3) are a full scan and do not belong in the start path.
- **No exposure ledger exists.** The `exposure_cooldown` step is inert (`mock_blueprint_selection.py:486`).
- **Repeat draws:** selection is a stable id sort (`:284`), so a repeated full or short mock on an unchanged pool re-serves the same questions.
- **Overlapping topic mocks:** narrowed pools taken from the head of the id order also overlap.

---

## Q5 — Pool depth

Live per-topic counts need the DB: census **block B** lists usable same-tier / other-tier rows per exam × phase × section × topic (and microtopic), with `flag_lt_3x_short`. The block uses the full pool predicate (Q7).

Code-side short draws below were computed with `mock_modes.short_targets` over the committed packs (`workbench/pattern/packs/*`, objective sections only). A section is flagged by the census when any topic's same-tier pool is **< 3 × short draw**. The census uses `round(25%)` as an approximation; use the exact column below.

| Exam / phase | Section | Pattern q | Short draw | 3× draw |
|---|---|---|---|---|
| SSC CGL tier-i | Reasoning / GA / Quant / English | 25 each | 7 / 6 / 6 / 6 | 21 / 18 / 18 / 18 |
| SSC CGL tier-ii ¹ | Maths+Reasoning / English+GA / Computer / GS (Fin & Eco) | 60 / 70 / 20 / 100 | 15 / 18 / 5 / 25 | 45 / 54 / 15 / 75 |
| NABARD phase 1 | Reasoning / English / Computer / Quant / Decision Making / GA / ESI / ARD | 20/30/20/20/10/20/40/40 | 5/8/5/5/**2**/5/10/10 | 15/24/15/15/**6**/15/30/30 |
| NABARD phase 2 | Paper II ESI & ARD (objective) | 30 | 8 | 24 |
| PFRDA phase 1 | P1 English / Quant / Reasoning / GA; P2 | 20/20/30/20; 50 | 5/5/7/5; 13 | 15/15/21/15; 39 |
| PFRDA phase 2 | P2 (objective) | 50 | 13 | 39 |
| IFSCA phase 1 | P1 GA / English / Quant / Reasoning; P2 | 25 each; 50 | 7/6/6/6; 13 | 21/18/18/18; 39 |
| IFSCA phase 2 | P2 (objective) | 50 | 13 | 39 |
| SEBI phase 1 ¹ | P1 GA / English / Quant / Reasoning; P2 | 20 each; 50 | 5 each; 13 | 15 each; 39 |
| SEBI phase 2 ¹ | P2 (objective) | 100 | 25 | 75 |
| UPSC CSE mains | — | 0 objective of 18 sections | — | — (`no_objective_sections`) |

¹ The pack is on HEAD but not in the MOCK-FIX-2 runbook's phase table. Whether it is committed live is unknown.

**Structural note (no data needed):** "3× short draw per topic" is a strict bar. Most sections span many topics, so a section whose total pool only just clears `min_per_section=30` (`generated_mock_attempt.py:52`) cannot meet it for more than one or two topics. Block B shows how many topics per section clear it.

---

## Q6 — Feedback path

### Q6.1 An adaptive attempt flows through the existing loop with no new writer

1. **Start:** `persist_and_start` → RPC `start_attempt_from_blueprint` (`generated_mock_attempt.py:658-672`, migrations `178`/`179`). The attempt is a normal `mock_attempts` row with `generated_blueprint_id`.
2. **Submit:** `POST /api/mock/attempts/{id}/submit` (`api/mock_engine.py:225`) runs four steps:
   - `submit_attempt` (`mock_engine.py:1290`) scores the attempt (`_finalize_submission` `:1108-1240`);
   - it writes the `mock_tests` compatibility row (`_emit_mock_tests_row` `:1238`, `:1786-1827`);
   - it runs analytics (`:1334`);
   - the pinned flag resolves (`api/mock_engine.py:246`) and `MasteryWriter.process_attempt` runs (`:259`).
3. **Mastery, error patterns and corrections:** `mastery_writer.py:235-242`, plus the recovery path (`mock_engine.py:2203-2240`). Floors are ≥ 5 answered per attempt and ≥ 2 per topic (`mastery_writer.py:69-70`, `:325-344`). Mastery is written only for allowlisted users.
4. **Planner:** reads `user_topic_mastery` and `user_topic_error_patterns` at the next plan compute (`planner.py:741-800`). Regen triggers (`build_regen_triggers` `:2428`, surfaced via `plan_timeline.py:949`) include `_mock_drift_trigger`, which reads `mock_tests` (`:2378-2400`).

None of steps 1–4 reads `mode`, `template_snapshot.mode` or the blueprint `source`.

### Q6.2 Every place that switches on mode or blueprint source

| # | Location | Switch | Adaptive impact |
|---|---|---|---|
| 1 | `api/generated_mock.py:46` | `Literal["full","short","topic"]` | needs the value |
| 2 | `mock_modes.py:34-37` | `MODES` | needs the value |
| 3 | `mock_modes.py:121-134` | `section_targets` branches; unknown raises | needs a branch |
| 4 | `mock_modes.py:198-250` | `time_limit` branches; unknown raises | needs a branch |
| 5 | `mock_modes.py:282-284` | `section_status`: full keeps `thin_mcq_pool` | choose full- or short-like |
| 6 | `generated_mock_attempt.py:469-472` | mode gate; `topic_ids` only for topic | — |
| 7 | `generated_mock_attempt.py:507` | full → no `targets_for` | — |
| 8 | `generated_mock_attempt.py:566-613` | full uses blueprint shortfall/reasons; others use mode's | falls into "others" |
| 9 | `generated_mock_attempt.py:631-633` | `topic_filter` recorded for topic only | adaptive weights need their own record |
| 10 | `generated_mock_attempt.py:924-927` | options `modes` dict (full, short) | needs an entry |
| 11 | `mock_blueprint.py:276` | `source != 'exam_realistic'` → reject | only if adaptive uses `source='personalized'` |
| 12 | `persona/signals.py:42-46`, `:224-275` | counts `pyq_practice_*` blueprint sources | unaffected unless the source is a practice value |
| 13 | `GeneratedMockLauncher.jsx:387-404`, `useGeneratedMockStart.js:34` | one card per mode | needs a card |
| 14 | `mock_attempts_one_source_chk` (`175:37-41`), `uq_mock_attempts_active_blueprint` (`175`) | template vs blueprint, not mode | unaffected |

**Not a switch, but mode-blind consumers that would mis-read adaptive (and already mis-read short/topic):**
- **The compatibility row** takes `test_name` / `duration_mins` from `template_snapshot.name` / `duration_sec` (`mock_engine.py:1797-1816`). The generated snapshot has neither (`generated_mock_attempt.py:374-391`), so every generated row is titled "Mock" with no duration, and no row carries the mode.
- **Score-trend readers** read `mock_tests` and treat every mock as comparable:
  - `planner._mock_drift_trigger` (`planner.py:2378-2400`)
  - `mission_control.py:969`, `:1664`
  - `report_cards.py:416`
  - `behavior_scores.py:162`
  - `persona/signals.py:207`
- **Effect:** a weak-topic-weighted mock would read as a score drop.

---

## Q7 — SQL

`workbench/sql/INV-ADAPT-01_census.sql`: `BEGIN TRANSACTION READ ONLY … ROLLBACK`.

| Block | Question | Output |
|---|---|---|
| A | Q5 scaffold | every section of every phase of the 6 exams with cycle, answer mode, approx short draw |
| B | Q5 | usable same/other-tier pool per exam × phase × section × topic and microtopic; `flag_lt_3x_short` |
| C / C2 | Q2 | difficulty / expected-time coverage per exam per source; PYQ `observed_difficulty` coverage |
| D1 / D2 | Q2 | answers-per-question buckets; per-question p-value and mean time (≥ 5 answers) |
| E / E2 | Q4 | distinct seen per user by origin (p50/p90/max); trap-drill → bank mapping |
| F / F2 | Q3 | users with each signal; generated attempts by recorded mode × source |
| G / H | Q4 | indexes on the involved tables; EXPLAIN of one user's seen set |

The pool predicate mirrors `_exam_base_pool` (`mock_blueprint_selection.py:224-285`) and `authored_pool_rows` (`diagnostics.py:199-246`). The authored-scope maps (topic key, tier, body-agnostic subjects) are copied from `authored_scope.py:80-127` into `VALUES`. That makes them an **approximation**: if that file changes, the SQL must too.

---

## Gap matrix

| Capability | Status | Evidence |
|---|---|---|
| Per-user topic weighting in selection | **absent** (seam present, inert) | `mock_blueprint_selection.py:487`; topic filter is a set, topic mode only (`:578`, `generated_mock_attempt.py:472`) |
| Difficulty targeting | **partial** | authored `difficulty` nullable (`135:67`); mix step exists (`:505-513`) but the generated envelope never feeds it (`mock_blueprint.py:128-146`); no calibrated stats; empirical derivable (Q2.3) |
| Exposure control | **absent** | inert step (`:486`); deterministic id order (`:284`); no ledger; seen set derivable with existing indexes (Q4) |
| Cold start | **partial** | planner treats no-mastery as gap 55 (`planner.py:993`) and blends self-report priors (`:1795-1807`); shadow non-cumulative (Q3); live mastery allowlist-only |
| Reason chips ("why this question") | **absent** | `selector_snapshot` records steps per section only (`:708`, `:727-733`); readiness reasons are per section (`mock_modes.py:260-296`); deterministic "why" copy exists for plan tasks only (`task_reasoning.py:107`, `planner.py:1055`) |
| Feedback loop | **exists** (mode-agnostic) | Q6.1. Gap: `mock_tests` and its trend readers are mode-blind (Q6.2) |

### Options (with cost; no choice made)

**Weighting signal**

| ID | Option | Cost / risk |
|---|---|---|
| W-a | Live `user_topic_mastery` only | No new reads. Most users have no live score (allowlist), so it is equivalent to non-adaptive for them |
| W-b | Derived from responses + `mock_attempt_topic_breakdown` (all users) | One per-user aggregate at start; deterministic; duplicates part of MasteryWriter's derivation, and must not become a second mastery writer |
| W-c | Sum of `mock_mastery_shadow` deltas per topic | All users with flag ≠ off; must sum per-attempt rows, because they are not a running score |
| W-d | Planner priority (`_score_topic` order) | Reuses the plan's ranking; target exam only; requires extracting the scored list from `_compute_plan` (the largest refactor) |

**Seam**

| ID | Option | Cost / risk |
|---|---|---|
| S-a | Fill the inert `personalization` step with a per-row rank inside each section | Smallest change; preserves pattern targets, tier fallback and source mix |
| S-b | Per-section topic quotas (section × topic counts) | More control; reuses the topic-filter idea but changes its shape (a map instead of a set) |
| S-c | Per-section topic map passed through the existing filter | Least code; can empty sections and drops non-weak coverage |

**Exposure**

| ID | Option | Cost / risk |
|---|---|---|
| X-a | Exclude or deprioritise the seen set inside the `exposure_cooldown` step | Read covered by existing indexes; needs a defined window |
| X-b | Seeded rotation instead of id order | Changes shipped-mode determinism, which tests and the runbook pin |

**Difficulty**

| ID | Option | Cost / risk |
|---|---|---|
| D-a | Feed `difficulty_mix` from an authored per-section mix | Data work only; the step already exists |
| D-b | Empirical p-value bands | Needs enough answers per question (census D1); offline aggregate, possibly a `question_id` index |
| D-c | None for v1 | — |

**Mode-blind trends**

| ID | Option | Cost / risk |
|---|---|---|
| T-a | Write mode / time into the compatibility row and let trend readers filter by mode | Touches several readers |
| T-b | Keep trends on full mocks only | Narrow, but hides practice results |

**Governance**

| ID | Option | Cost / risk |
|---|---|---|
| G-a | Wait for the A-PR5 gate (live mastery validated) | Per the checklist |
| G-b | Ship adaptive on signals available to all users (W-b / W-c) with an explicit decision recorded | Departs from the A-PR5 sequencing |

---

## Conflicts and observations

1. **PFRDA phase 2 Paper 2 duration:**
   - **Conflict:** the committed pack has `duration_mins: 40` (`workbench/pattern/packs/pfrda-grade-a/2026-phase-ii.json`, section "Paper 2 (General Stream)"). The MOCK-FIX-2 runbook records PAPER-TIME-1 ("no duration is stored", `docs/runbooks/mock-fix-2-generated-mock-modes.md` footnote ¹).
   - **Likely cause:** one of them does not match live, either because the pack was not committed live with that duration or because the runbook reflects a live read. Not resolved here (out of scope).
2. **Compatibility row for generated attempts:** every generated attempt shows as "Mock" with no duration in `mock_tests` (Q6.2), whatever its mode. This predates adaptive.
3. **Shadow mastery semantics:** `mock_mastery_shadow` rows are per-attempt deltas from the live score, or from 50 (Q3). Any "shadow mastery" figure for a non-allowlisted user must be derived by summing, not read as a level.
4. **The A-PR4/A-PR5 sequencing** in `career-copilot-checklist.md:58` names exposure cooldown first, then mastery-informed selection. The seam order in code matches (`_LADDER` `:79`).

---

## Open questions for operator

1. **Gate:** may adaptive (A-PR5) proceed before the live mastery gate clears? If yes, on which signal (W-a…W-d)? The checklist says BLOCKED (`career-copilot-checklist.md:58`).
2. **Census:** please run `workbench/sql/INV-ADAPT-01_census.sql` and attach the output. It answers:
   - B: which topics in which sections clear 3× the short draw;
   - C / D1: whether difficulty or empirical p-values are usable at all;
   - E: how big per-user seen sets are;
   - F: how many users have each signal.
3. **PFRDA phase 2 Paper 2:** is a duration stored live (pack says 40 min) or not (runbook says PAPER-TIME-1)? Conflict 1.
4. **Shell:** should adaptive keep the pattern shell (short or full targets) or be section-scoped like topic mode?
5. **Exposure:** what is the cooldown window, by count of attempts or by days? Does it apply to the shipped modes too (they currently repeat questions)?
6. **Trends:** should mode-blind score trends (planner drift trigger, mission control, report cards) exclude non-full mocks before any adaptive mode ships?
7. **Live packs:** are the SSC CGL tier-ii and SEBI phase 1/2 packs committed live (they are on HEAD; the runbook table omits them)?
