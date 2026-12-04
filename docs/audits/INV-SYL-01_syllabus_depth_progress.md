# INV-SYL-01 — Syllabus depth, interactivity & progress/roadmap investigation

- **Mode:** investigation only. No code, migration, live-DB or network action.
- **HEAD:** `c66f641564a838f108b51a28d67c86e60ca3cd08` (= `origin/main`, verified with local `git merge-base --is-ancestor origin/main HEAD`).
- **Date:** 2026-12-04.
- **Companion SQL:** `workbench/sql/INV-SYL-01_census.sql` (read-only, not executed against any Supabase DB; parsed and run against an empty scratch Postgres 16 schema built from the column list below, to prove syntax and the recursive ancestor walk only).
- **Graph:** `graphify-out/GRAPH_REPORT.md` reports "Built from commit `3af5946f`", which is not resolvable in this shallow clone (`git rev-parse --is-shallow-repository` → `true`; history is grafted at `e7008c9`). The graph is therefore stale relative to HEAD; every claim below was re-read from source at HEAD.
- **Prior art:** `docs/audits/INV-ROADMAP-01_aspirant_roadmap.md` (K1–K18). Where a K-finding is cited it was re-checked at this HEAD.
- **Correction 2026-12-05:** finding 9 (security) and the UPSC Mains GS ingest count were corrected with operator live evidence; see the Correction log at the end.

---

## Executive summary

1. **Tree:** subject → topic, with child topics via `parent_topic_id` (`029:29-44`). `level` is a label, not an enforced depth. No migration creates a `concept` row; the aspirant tree reads only `topic`/`microtopic` (`subjects.py:403`).
2. **Shared across exams:** `topics`/`subjects` have no exam column and no `reviewer_status`. Exam membership is only via `exam_topic_coverage` (aspirant reads gate on `reviewer_status='locked'`) and `syllabus_topic_mentions`. GK and QRE topics are reused across exams (`273`, `277`).
3. **Ungated tree:** `GET /api/study/subjects/{id}/topics` lists every active topic under a subject without a coverage or user-scope check (`subjects.py:375-411`).
4. **ROADMAP-01 is shipped on main** (`roadmap.py`, `roadmap_thresholds.py`, `api/study_os.py:1219`, `SyllabusRoadmap.jsx` under `/app/study/progress`). Commit SHA not resolvable in this shallow clone.
5. **Allowlist gates mock-mastery writes only** (`FF_MOCK_MASTERY_LIVE_USER_IDS`, env, `mastery_writer.py:525-562`); the roadmap read is not allowlisted.
6. **Two writers of `user_topic_mastery`:** flag-gated capped-delta RPC with audit (W1) and the ungated legacy self-reported mock review (W2, `canonical.py:2627`). Plan-task completion and PYQ practice write no mastery.
7. **No manual "mark done"** — no ledger, endpoint or control. Completed plan tasks are the only path to "studied".
8. **Roadmap shows** 3 states + 2 flags at macro level, 2 states at micro; only `pct_mastered` per subject. Plan and syllabus progress are separate meters; the roadmap "Schedule" link is untargeted.
9. **Security — no client write path to the progress tables (corrected, live evidence 2026-12-05).** On production all five tables (`user_topic_mastery`, `user_topic_mastery_audit`, `mock_mastery_shadow`, `study_plans`, `study_tasks`) have `relrowsecurity = true`; the only policy on any of them is `user_topic_mastery_owner_select` (SELECT, `authenticated`, `auth.uid() = user_id`); none has a write policy. `anon`/`authenticated` still hold the Supabase-default full table grants, which RLS default-deny neutralises; revoking them belongs to the SEC-FIX-1 follow-up "schema-wide anon grant revoke", not this audit. The original finding (owner INSERT/UPDATE on `user_topic_mastery`, no RLS on audit/shadow) read the repo migrations only (`035:121-131`) and did not trace the live state; migration 311 does **not** account for the difference (it touches none of these five tables — see Q5.2). The frontend never writes to Supabase directly.
10. **UPSC Mains GS:** live = 30 topic / 363 microtopic vs reference file 30 / 426 → **63 microtopics not ingested**. The ingest script writes no `exam_topic_coverage`, so the ingested nodes do not reach the roadmap or Arrange. Banking/regulatory/NABARD/SSC references are flat and corpus-derived.

---

## Preflight

| Gate | Result | Evidence |
|---|---|---|
| P1 clean tree | PASS — `git status --short` empty | — |
| P2 descends from origin/main | PASS — HEAD == `origin/main` == `c66f641` | local `git merge-base --is-ancestor origin/main HEAD` |
| P3 migrations located | 6/6 found, see table | below |

| Table | Defining migration | Notes |
|---|---|---|
| `subjects` | `029_exam_intelligence_taxonomy.sql:6-17` | no exam column, no reviewer status |
| `topics` | `029_exam_intelligence_taxonomy.sql:29-44` | `level in ('topic','microtopic','concept')` (`:35-36`); no exam column, no reviewer status, no ordering column; never ALTERed by any later migration (grep `alter table .*topics` → only RLS at `035:7`) |
| `syllabus_documents` | `031_syllabus_evidence_mapping.sql:5-23` | `exam_id NOT NULL`, `trust_status` |
| `syllabus_topic_mentions` | `031_syllabus_evidence_mapping.sql:25-48` | `exam_id`, `exam_phase_id`, `topic_id`, `reviewer_status` |
| `user_topic_mastery` | `033_exam_topic_analytics_snapshots.sql:36-65` | `mastery_score numeric(5,2)` 0–100 |
| `user_topic_mastery_audit` | `144_mock_mastery_dark_launch.sql:16-27` | `unique (user_id, topic_id, attempt_id)` |
| `user_syllabus_progress` (or any manual ledger) | **absent** | see Q1.5 |

---

## Q1 — Data model

### Q1.1 Hierarchy

- Tree is **subject → topic → (child topics)**. `topics.subject_id NOT NULL` (`029:31`), `topics.parent_topic_id` self-FK (`029:32`), `level` ∈ `topic|microtopic|concept` (`029:35-36`). `_TOPIC_LEVELS = ("topic","microtopic","concept")` confirmed at `app/backend/app/api/admin_exam_intel_cms.py:3440` and re-validated at `:3485`, `:3535`; mirrored in `admin_exam_intel_manage.py:298-299`, `:363-364`.
- **Level is a label, not a depth constraint.** Nothing checks that a `microtopic`'s parent is a `topic` or that a `concept`'s parent is a `microtopic`; uniqueness is only `(subject_id, parent_topic_id, slug)` (`029:43`). Code comments describe the live tree as two-level: `270_pyq_projection_microtopic_fidelity.sql:5-6` ("`public.topics` is a two-level tree").
- **`concept` is schema-only.** No migration inserts a `concept` row (grep `'concept'` across migrations → only the CHECK at `029:36` and two comments `273:36`, `275:19`). The aspirant Subject Hub tree reads `level in ('topic','microtopic')` only (`app/backend/app/study_os/subjects.py:401-404`). The roadmap treats any depth below the macro as "micro" (`app/backend/app/study_os/roadmap.py:325-334`), so a concept row would appear flattened among micros.
- **Linkage to exam / phase / syllabus document** — none on `topics` itself. Topics attach to an exam only through join tables:
  - `exam_topic_coverage(exam_id, exam_cycle_id, exam_phase_id, section_id, topic_id, …)` (`030:95-122`), later `stream_id` (`242:93-94`) and `predictability`, `predictability_band` (`288:36-60`).
  - `syllabus_topic_mentions(syllabus_document_id, exam_id, exam_phase_id, topic_id, …)` (`031:25-48`) → `syllabus_documents(exam_id, …)` (`031:5-23`).
  - Subjects attach to a phase via `exam_phase_sections(exam_phase_id, subject_id, weightage_percent, sort_order)` (`030:77-93`).

### Q1.2 Scope: exam-, phase-, or shared?

- **Shared.** `topics`/`subjects` carry no exam key (`029:6-44`), so a topic row can be referenced by many exams' coverage/mention rows. Repo evidence of deliberate reuse:
  - `273_general_knowledge_microtopics.sql:1-5` — 55 microtopics under "the body-agnostic `general-knowledge` subject".
  - `277_qre_microtopic_gaps.sql:1-7` — "The catalogue serves five exams (RBI, SEBI, PFRDA, IFSCA, NABARD)".
- **Phase scoping lives on coverage/mentions**, not on the tree: `exam_topic_coverage.exam_phase_id` and partial unique indexes `030:124-130`; mentions `031:30`, `:50-55`. ROADMAP-01 operator facts (`workbench/prompts/ROADMAP-01.md:19-20`) state coverage is exam-wide (`exam_phase_id NULL`) for all planner-ready exams except UPSC.
- **Mastery deliberately crosses exams:** roadmap reads `user_topic_mastery` without an exam filter (`roadmap.py:17-19`, `:171-178`); planner does too (INV-ROADMAP-01 K9, re-read: `planner.py:760`).

### Q1.3 Read-path gating

`topics`/`subjects` have no review column, so "verified-only" is enforced by which join a reader uses.

| Reader (aspirant-facing) | Gate | Evidence |
|---|---|---|
| Planner / roadmap / `/api/study/topics` / `/api/study/subjects` | `exam_topic_coverage.reviewer_status='locked'` | `planner.py:344-345` (`_load_locked_coverage_checked`), used by `load_scoped_coverage_checked` `planner.py:669-701`; roadmap `roadmap.py:102`; `/topics` `api/study_os.py:1341`; `/subjects` `study_os/subjects.py:7-8` |
| PYQ counts attached to nodes | paper `trust_status='verified'`, question `reviewer_status='verified'`, tag `reviewer_status='verified'` AND `tag_role='primary'` | `exam_intelligence/coverage.py:248-258`, `:275-` |
| Exam cycles | `reviewer_status='verified'` | `api/study_os.py:266`, `planner.py:105`, `:235` |
| Prerequisite edges | `reviewer_status='locked'` | `planner.py:709-721` |
| **`GET /api/study/subjects/{subject_id}/topics`** | **NOT coverage-gated for structure.** Reads every active `topics` row for the subject at level topic/microtopic; locked coverage only supplies priority (LEFT-join semantics) | `study_os/subjects.py:344-349`, `:401-411`, `:413`; docstring `api/study_os.py:1279-1284` ("Structure comes from the `topics` table (so not-yet-scored topics still appear)") |
| `syllabus_topic_mentions` / `syllabus_documents` | Not read by any aspirant endpoint. Readers are admin/derivation only | grep `syllabus_topic_mentions\|syllabus_documents` in `app/backend/app` (non-test, non-admin): `api/evidence.py:56`, `exam_intelligence/coverage_derivation.py:263`, `cycle_readiness.py:465`, `syllabus_mapper.py:104` |

Consequence for the UPSC Mains GS ingest: `scripts/ingest_upsc_gs_syllabus.py:7-12` puts `reviewer_status/trust_status='pending'` on the **document and mentions only**; the `topics` rows it creates are `is_active: True` (`:236`, `:259`) with no review state possible. They stay out of the planner/roadmap until a locked coverage row exists, but the Subject Hub tree endpoint above would list them for any subject id it is called with.

### Q1.4 Per-node metadata useful for a roadmap

| Field | Where | Present? |
|---|---|---|
| Weightage | `exam_phase_sections.weightage_percent` (`030:87`) — **subject/section level only** | partial |
| Priority | `exam_topic_coverage.exam_priority_score` (`030:106`), `predictability`/`predictability_band` (`288:36-60`) | yes, per exam×topic |
| High-yield | `exam_topic_coverage.is_high_yield` (`030:107`) | yes, per exam×topic |
| Coverage depth | `exam_topic_coverage.coverage_depth` (`030:103-104`) | yes |
| PYQ count | **not stored**; computed at read time by `verified_pyq_topic_counts` (`exam_intelligence/coverage.py:248-`) | derived |
| Estimated hours | **absent** — grep `estimated_hours\|estimated_minutes\|study_hours` across migrations → only `aspirant_preferences.study_hours_per_day` (`002:25`), a user preference | absent (as expected) |
| Ordering | No column on `topics`. `scripts/backfill_topic_sort_order.py:1-24` stamps `topics.metadata.sort_order` (optional, operator-run). `exam_phase_sections.sort_order` (`030:88`) orders sections. Roadmap orders by coverage priority then name (`roadmap.py:336-344`) | partial (jsonb, optional) |
| Prerequisites | `topic_prerequisites` (`029:56-69`), read only when `locked` (`planner.py:709-721`) | yes |

### Q1.5 Manual completion ledger

**Absent.** Patterns grepped: `user_syllabus_progress|topic_completion|syllabus_progress|manual_complete|marked_done` over `app/supabase/migrations`, `app/backend/app`, `app/frontend/src` → no hits; `create table.*(progress|completion)` over migrations → only `lesson_progress` (`013_marketplace_runtime_schema.sql:77`, marketplace courses).
Nearest analogue: `user_topic_self_assessment` (`200_user_topic_self_assessment.sql:3-22`) — an onboarding prior (`band in strong|decent|weak|new`, `prior_mastery`), written by `PUT /api/study/self-assessment` (`api/study_os.py:1651`, writes at `:1713`, `:1731`), consumed by the planner (`planner.py:856`). It is **not** read by the roadmap (`roadmap.py:99-215` reads only coverage, topics, mastery, audit, study_tasks).

---

## Q2 — Per-exam census (authored, not executed)

File: `workbench/sql/INV-SYL-01_census.sql`. Structure:

| Block | Answers | Key definition |
|---|---|---|
| A1 | subjects, topics by level, max depth, syllabus doc Y/N per exam | exam syllabus = topic_ids in `exam_topic_coverage` ∪ `syllabus_topic_mentions` for the exam, plus all ancestors via recursive walk on `parent_topic_id` (cycle-guarded, ≤10 hops) |
| A2 | reviewer_status mix per exam | kept per source table, because the enums differ (`030:113-114` vs `031:40-41` vs `031:16-17`) |
| A3 | aspirant-visible (locked) depth | `reviewer_status='locked'` (same gate as `planner.py:345`) |
| A4/A5 | cross-exam topic reuse; taxonomy rows no exam references | — |
| B | exams with zero syllabus rows | no coverage AND no mentions |
| C | % syllabus topics with ≥1 PYQ | link table **`pyq_question_topic_tags`** (`032:91-108`); raw and learner-gated counts (gate copied from `coverage.py:248-258`) |
| D1–D4 | mastery rows per exam and per level; audit rows per level | D1 by the row's own `exam_id` (RPC rows are `NULL` — `145:96-97`), D2 by syllabus membership |
| E | distinct users, rows classified by likely writer (evidence, not stored provenance) | see Q4.2; allowlist is **config-only** (`FF_MOCK_MASTERY_LIVE_USER_IDS`, `mastery_writer.py:543`) so the user list must be compared to the env value by the operator |
| F | live RLS/policy/grant posture for Q5 | `pg_class.relrowsecurity`, `pg_policies`, `information_schema.role_table_grants` |

Session-pooler safe: single `BEGIN TRANSACTION READ ONLY; … ROLLBACK;`, CTEs only, no temp tables, no `SET`.

---

## Q3 — Aspirant-facing surfaces

FE root `app/frontend/src` (abbrev. `FE/`). All routes sit under `ProtectedRoute requireBackend` (`FE/routes/appRoutes.jsx:61`).

### Q3.1 Surfaces that render syllabus nodes

| # | Route | Component | API (FE file:line) | Levels | Verified/locked-only? |
|---|---|---|---|---|---|
| S1 | `/app/study/progress` (`appRoutes.jsx:101`) | `FE/pages/study/StudyProgressHub.jsx:22` → `FE/pages/study/components/roadmap/SyllabusRoadmap.jsx` | `GET /api/study/target-exam` (`SyllabusRoadmap.jsx:246`), `GET /api/study/progress/roadmap?exam_id=` (`:252`) | subject → macro → micro (deeper levels flattened into micros, `roadmap.py:325-334`) | locked coverage (`roadmap.py:102`); macro parents `is_active` only (`roadmap.py:140-163`) |
| S2 | `/app/study/subjects` (`appRoutes.jsx:150`) | `FE/pages/study/Subjects.jsx` + `FE/features/study/components/SubjectTopicTree.jsx` | `GET /api/study/subjects` (`Subjects.jsx:232`), `GET /api/study/subjects/{id}/topics` (`:58-60`), `POST …/practice/start` (`:82`) | subject cards → topic → microtopic (concept excluded, `subjects.py:403`) | list: locked (`subjects.py:7-9`); **tree: not gated, no user-scope check on `subject_id`** (`subjects.py:375-411`; handler `api/study_os.py:1274-1298`) |
| S3 | `/app/study/plan` → Arrange tab (`appRoutes.jsx:99`; tab `FE/pages/StudyPlan.jsx:690-704`) | `FE/features/study/components/planner-board/{PlannerBoard,TopicPalette,PaletteCard}.jsx`, `syllabusTree.js` | `GET /api/study/plan/board` (`PlannerBoard.jsx:52`), `GET …/plan/candidates` (`:59`), `POST …/plan/board/tasks` (`:152`), `PATCH …/placement` (`:99`), `DELETE …` (`:122`) | subject → macro tree, microtopics as cards (two levels by design, `syllabusTree.js:8-11`) | locked (`planner_board.py:365`; re-checked on create `:658`) |
| S4 | `/app/study/plan` → This week | `StudyPlan.jsx:950` → `PlanByTopic.jsx` | `GET /api/study/plan/by-subject` (`PlanByTopic.jsx:59`) | subject allocation; tasks by title | locked (`plan_by_subject.py:88-92`) |
| S5 | `/app/study` home (`appRoutes.jsx:98`) | `FE/pages/study/StudyHome.jsx`, `ExamCycleTimeline.jsx` → `CycleSubjectProgress.jsx` | `GET /api/study/mission-control` (`StudyHome.jsx:514`), `GET /api/study/plan/timeline` (`ExamCycleTimeline.jsx:64`) | subject-level only | not traced in depth |
| S6 | `/app/exam-intelligence/exams/:slug` (`appRoutes.jsx:95`) | `FE/pages/ExamDetail.jsx` → `FE/features/exams/PyqExplorerSection.jsx` → `PyqSubjectTopics.jsx` | `GET /api/exam-intelligence/exams/{slug}/pyq-summary` (`PyqExplorerSection.jsx:181`), `GET …/pyqs?topic_id=` (`:205`), `POST /api/study/mocks/practice/start` (`:249`) | subject → topic → microtopic with PYQ counts | verified PYQ gate (`exam_intelligence/pyq_learner.py:98`, `:116`, `:259`) — only nodes with verified primary PYQs appear |
| S7 | `/app/study/english-drills` (`appRoutes.jsx:140`) | `FE/features/study/english-drills/EnglishDrills.jsx` | `GET /api/study/topics?subject_id=` (`:61`, `:92`) | flat English topics | locked (`api/study_os.py:1341`) |

Aggregate-only (no node tree): `WeeklyReview.jsx:167-205`, `Mistakes.jsx:7`, `MockResult.jsx:77-91`. `ExamDocumentsSection.jsx:7` lists syllabus *files*. `FE/features/study/components/TopicTreePanel.jsx`/`TopicRow.jsx` have no aspirant importer (`SubjectTopicTree.jsx:18-21` calls them dead).

### Q3.2 Interactivity

| Surface | Expand/collapse | Search/filter | Node → action | Mark done |
|---|---|---|---|---|
| S1 Roadmap | subjects (`SyllabusRoadmap.jsx:178-183`), macros with micros (`:134-143`) | none | "Schedule" link on every macro/micro → fixed `PLAN_PATH = "/app/study/plan"` (`:14`, `:86-97`, `:119`, `:157`) — **no topic deep link**; no PYQ/practice/notes link | none |
| S2 Subject tree | chevrons (`SubjectTopicTree.jsx:47-57`), lazy "Show topics" (`Subjects.jsx:183-199`) | none | nodes not clickable; practice buttons are per subject (`Subjects.jsx:144-167`) | none |
| S3 Arrange palette | subject/macro buttons (`TopicPalette.jsx:139-140`, `:166-167`) | search across syllabus (`:29`, `:54`, `:89-95`) | day picker + "Add" → creates plan task (`PaletteCard.jsx:84`), draggable (`:31`) | none (task-level only) |
| S6 PYQ explorer | topic → micro (`PyqSubjectTopics.jsx:124-128`), subject tabs (`:204`) | year/phase/subject/topic filters (`PyqExplorerSection.jsx:197-205`) | "Practice" per row (`PyqSubjectTopics.jsx:85`) | none |

The only surface that links a node to practice is S6 (PYQ explorer); the only one that links a node to plan tasks is S3 (Arrange). The roadmap (S1) is read-only with an untargeted Schedule link.

### Q3.3 Visibility before an exam / plan; entry points

- S1 needs `profiles.target_exam` (`api/study_os.py:294-335`) → else "Choose your exam on the Plan page" (`SyllabusRoadmap.jsx:276-279`); 409 → "syllabus isn't ready for planning yet" (`:258`, `:281-284`); other errors → retry (`:286-297`); loaded-but-empty → "Nothing practised yet…" (`:220-224`). **No `study_plan` required.**
- S2/S3: no target exam → empty (`subjects.py:206-209`; `planner_board.py:361-363`).
- S6: independent of target exam — any catalogue exam, any signed-in user. This is the only syllabus view available before an exam is chosen.
- Entry points: sidebar `FE/pages/DashShell.jsx:28` (Exam Intelligence), `:29` (Study), `:38` (Subjects); Study sub-tabs `FE/pages/study/StudyShell.jsx:5-10` (Home, Plan, Learning, Progress); exam selection `PUT /api/study/target-exam` (`StudyPlan.jsx:300`).

### Q3.4 Task completion in the FE

`TaskRow` tick (`StudyPlan.jsx:1349-1351`) → `toggle()` (`:420-449`) → `PUT /api/study/tasks/{id}` `{status: completed|planned}` (`:441`); in-progress/skip (`:1458`, `:1471`) → same PUT (`:462`); carry-forward `POST /api/study/tasks/carry-forward` (`:471`). The FE does not call `/api/study/plan/toggle` (grep in `FE/` → none). Self-assessment bands: `PrePlanCalibration` (`StudyPlan.jsx:725`) → `PUT /api/study/self-assessment` (`FE/…/useCalibrationPriors.js:118`).

---

## Q4 — Progress / completion / roadmap

### Q4.1 ROADMAP-01 status — **shipped on main (backend + FE section); allowlist/flags out of its scope**

- Commit SHA: **not resolvable in this clone.** `git log --grep=ROADMAP-01` → empty; `git log -- app/backend/app/study_os/roadmap.py` → only the graft root `e7008c9` (merge of PR #1196, an unrelated EXPL-02-REV PR whose diff is the whole tree because history is grafted). The files are present at HEAD; the originating PR must be found on GitHub (open question O1).
- Files at HEAD:
  - `app/backend/app/study_os/roadmap_thresholds.py:14-27` — `WEAK_BELOW=50.0`, `MASTERED_AT=75.0`, `MIN_ATTEMPTS=2`, `REVISE_AFTER_DAYS=14`, `HISTORY_POINTS=10` (named constants; `MASTERED_AT` pinned to `report_cards._HIGH_YIELD_MASTERED_THRESHOLD = 75.0`, `report_cards.py:271`).
  - `app/backend/app/study_os/roadmap.py` (435 lines) — loader `:99-215`, `macro_state` `:240-245`, `is_weak` `:248-249`, `is_revise` `:252-255`, `micro_state` `:258-259`, tree + rollup `:314-414`.
  - Endpoint `GET /api/study/progress/roadmap?exam_id=` — `app/backend/app/api/study_os.py:1219-1258` (409 `not_planner_ready`, 503 `roadmap_read_failed`).
  - FE `app/frontend/src/pages/study/components/roadmap/SyllabusRoadmap.jsx` (302 lines; fetch at `:252`), mounted in `app/frontend/src/pages/study/StudyProgressHub.jsx:5`, `:22`.
  - Tests `app/backend/tests/study_os/test_roadmap.py`, `app/frontend/src/pages/study/components/roadmap/__tests__/SyllabusRoadmap.test.jsx`.
  - Spec `workbench/prompts/ROADMAP-01.md`; prior audit `docs/audits/INV-ROADMAP-01_aspirant_roadmap.md`.
- Locked definitions vs. code: all match (`ROADMAP-01.md:41-58` vs `roadmap.py:240-259`). Rollup is **macro-level only** (`roadmap.py:394-411`, `pct_mastered` = mastered macros / total macros). Microtopics carry `state`, `completed_tasks`, `is_high_yield`, `predictability_band` only (`:379-389`).
- "Live-write allowlist for internal test users" is **not part of ROADMAP-01**; it is listed out of scope (`ROADMAP-01.md:144`). The allowlist that exists is the mock-mastery write allowlist (Q4.6).

### Q4.2 What writes `user_topic_mastery` (how a topic becomes "studied"/"mastered")

Writer inventory (grep `table("user_topic_mastery")` and `insert into / update public.user_topic_mastery` across backend and migrations; readers excluded):

| # | Trigger | Path | Writes | Gating | Exam/level of rows |
|---|---|---|---|---|---|
| W1 | Generated-mock submit | `POST /api/mock/attempts/{id}/submit` (`api/mock_engine.py:225-260`) → `MasteryWriter.process_attempt` (`study_os/mastery_writer.py:101-104`) → `_apply_mastery` (`:299-324`) → RPC `apply_mock_mastery_delta` (`145_mock_attempt_jobs.sql:60-111`) | `user_topic_mastery` (+/- capped delta from baseline 50, `145:87-99`) **and** `user_topic_mastery_audit` (`145:106-109`) atomically | `FF_MOCK_MASTERY_WRITES` (`mastery_writer.py:520-521`) resolved per user against `FF_MOCK_MASTERY_LIVE_USER_IDS` (`:525-562`), fail-closed to shadow | `exam_id = NULL` (`145:87-89`); level = whatever topic the delta targets — operator-verified macro (`ROADMAP-01.md:17`) |
| W1b | Same, retry job | `study_os/mock_engine.py:2084-2110` (`_run_job`) | as W1 | pinned flag (`:2099`, `:2108-2109`) | as W1 |
| W2 | Self-reported mock review (legacy Phase 6) | `POST /api/study/mocks/{mock_id}/review` (`api/canonical.py:2465-2466`, router prefix `/study` at `:1986`) → `recompute_topic_mastery` (`canonical.py:2627-2628`) → `study_os/mastery.py:195-229` | `user_topic_mastery` upsert with `mastery_score = accuracy` (`mastery.py:213-229`), **no audit row** | **none** — not flag-gated, runs for every user | `exam_id`/`exam_phase_id` from `mock_tests`; topic level as supplied in `topic_breakdowns` |
| — | Writing evaluation | `writing_mastery_outbox` → `user_topic_mastery_evidence` / `writing_mastery_shadow` only | never `user_topic_mastery` (AGENTS.md EWP-6, lines ~602-635) | `FF_WRITING_MASTERY_WRITES` | — |
| — | Trap drill | `study_os/trap_drill_shadow.py:88` reads, `:169` writes `trap_drill_mastery_shadow` | shadow only | — | — |
| — | Plan task completion | `PUT /api/study/tasks/{id}`, `POST …/complete`, `POST /api/study/plan/toggle` (`canonical.py:2154-2196`) | `study_tasks.status/completed_at` only | — | — |
| — | PYQ practice / SRS review | no writer found (pattern above; only W1/W2 write) | — | — | — |

How the roadmap turns this into state (`roadmap.py:240-259`, `:354-366`):
- `studied` ← ≥1 completed `study_tasks` row for the topic **or** ≥1 distinct `attempt_id` in the audit.
- `mastered` ← score ≥75 **and** ≥2 audited attempts.
- Microtopics: `studied` only via completed tasks; no score path.
- **W2 rows have no audit**, so they can supply a macro score (`_latest_mastery` picks the most recently updated row across exams, `roadmap.py:262-274`) but contribute 0 attempts: they can never make a topic `studied`, `mastered` or `weak` by themselves, yet the displayed score may come from them. Census block E separates the two populations.

### Q4.3 Manual "mark done"

**No.** No endpoint, table or FE control marks a topic/microtopic complete (Q1.5 greps; FE side see Q3). The only aspirant-driven completion is per **task** (`study_tasks.status='completed'`), which the roadmap counts per `topic_id` (`roadmap.py:193-206`, `:320-323`).

### Q4.4 What is shown

- Per subject: counts `not_started/studied/mastered`, `weak_count`, `revise_count`, `pct_mastered` (`roadmap.py:395-409`).
- Per macro: state, score, attempts, last_practiced, weak, revise, `history` (≤10 points of `after_mastery_db`, `:290-293`), completed_tasks.
- Per micro: state, completed_tasks, high-yield, predictability band.
- Thresholds returned in payload (`roadmap.py:417-423`, `:433`) so the legend renders backend values.
- No exam-level %; no "% syllabus covered" (studied/total) — only `% mastered` per subject. FE rendering details in Q3.

### Q4.5 Plan ↔ syllabus linkage

- **One-way, read-time only.** `study_tasks` carry `topic_id`/`subject_id`/`exam_topic_coverage_id` (`034_study_os_exam_intelligence_links.sql:12-24`); the roadmap counts completed tasks per topic (`roadmap.py:193-206`). Task completion does not write mastery (`canonical.py:2154-2196`).
- Only `status='completed'` counts (`roadmap.py:46`, `:198`). `carried_forward`, `skipped`, `missed`, `rescheduled` (`canonical.py:2151`) count as nothing.
- Two separate meters exist: the plan meter `task_completion_rate` on mission control (`study_os/mission_control.py:1082`; persona `task_completion_rate_14d`, `persona/signals.py:340`) and the roadmap's per-subject `pct_mastered`. They share no denominator.
- Minor: `/plan/toggle` flips to `'pending'` (`canonical.py:2165`), which is not in `TASK_STATES` (`:2151`, default `'pending'` from `002:73`). Harmless for the roadmap (it only counts `completed`).

### Q4.6 Allowlist gating

- Enforced only on the **mock mastery write** path (W1): `resolve_effective_mastery_flag` (`mastery_writer.py:525-562`) → called from `study_os/mock_engine.py:1880-1881`; pinned per attempt (`api/mock_engine.py:241-249`). Config-only (env), no table.
- The **roadmap read is not allowlisted**: `progress_roadmap` (`api/study_os.py:1219-1258`) checks auth, exam active and ≥1 locked coverage row only.
- What a non-allowlisted aspirant sees today: the full node universe; W1 runs in shadow for them (no `user_topic_mastery`/audit rows), so macros can be `studied` only via completed plan tasks; never `mastered`/`weak`/`revise`. If they have used the legacy self-reported mock review (W2), a score can appear on a macro without any attempts. Live confirmation: census block E.

---

## Q5 — Write path & security

### Q5.1 Do progress writes go through FastAPI?

| Write | Path | Via FastAPI? |
|---|---|---|
| W1 mastery delta | service-role RPC; `EXECUTE` revoked from `public/anon/authenticated`, granted to `service_role` (`203_rpc_grant_hardening_v1.sql:101-105`) | yes |
| W2 legacy recompute | backend `_upsert` (`mastery.py:90-108`) with admin client | yes |
| Task completion | `canonical.py:2154-2196` | yes |
| Self-assessment | `api/study_os.py:1651`, `:1713-1731` | yes |
| Client-side supabase-js writes | see Q3 (FE sweep) | **none found.** FE uses supabase-js for `supabase.auth.*` only (`FE/lib/authContext.jsx:190-296`, `FE/lib/api.js:19`, `FE/pages/auth/AuthCallback.jsx:45`, `FE/pages/study/mocks/MockAttemptShell.jsx:86`). Patterns: `supabase\s*\.\s*from\(`, `\.from\(` followed by a quote, `\.rpc\(` over `app/frontend/src` excl. tests → 0 hits |

### Q5.2 RLS — live evidence supersedes the migration reading (corrected 2026-12-05)

**Live evidence (operator, production, 2026-12-05):**

| Table | `relrowsecurity` | Policies | Write policies | `anon` / `authenticated` grants |
|---|---|---|---|---|
| `user_topic_mastery` | true | `user_topic_mastery_owner_select` — SELECT, `authenticated`, `auth.uid() = user_id` | none | full table privileges (Supabase default) |
| `user_topic_mastery_audit` | true | none | none | full table privileges |
| `mock_mastery_shadow` | true | none | none | full table privileges |
| `study_plans` | true | none | none | full table privileges |
| `study_tasks` | true | none | none | full table privileges |

Consequence: RLS default-deny blocks every client write to all five tables and every client read except a user's own `user_topic_mastery` rows. The retained `anon`/`authenticated` table grants are inert under RLS; their removal is tracked under the SEC-FIX-1 follow-up "schema-wide anon grant revoke" and is out of scope here. Independent corroboration already in the repo: `workbench/investigations/LPC-1_live_checks.md:13` (production, 2026-12-01) — "`user_topic_mastery` ha[s] owner SELECT only", and SEC-OP-1 Q1 "public tables with RLS OFF" → no rows (`LPC-1_live_checks.md:40-48`).

**Root cause of the original error.** The first version of this section cited `035_exam_intelligence_rls_indexes.sql:121-131` (owner INSERT/UPDATE on `user_topic_mastery`) and the absence of any `enable row level security` for the audit/shadow tables, and concluded a client write path existed. It read repo migrations only and did not check later migrations against live state. Tracing migration 311 (SEC-FIX-1, PR #1228) as instructed:

| Migration 311 statement kind | Lines | Touches any of the 5 tables? |
|---|---|---|
| `ENABLE ROW LEVEL SECURITY` | none in file | — |
| `DROP POLICY` | `:42`, `:46`, `:50-51`, `:55-56`, `:60`, `:64`, `:68-70`, `:74-75`, `:80`, `:84`, `:88`, `:101`, `:143` — tables `study_group_members`, `accountability_group_members`, `accountability_partner_requests`, `study_groups`, `user_trap_drill_attempts`, `mock_score_verification`, `descriptive_attempts`, `descriptive_attempt_pages`, `community_resource_votes`, `community_resource_reports`, `mentor_session_feedback`, `mock_question_bank` | **no** |
| `REVOKE` | `:122`, `:126`, `:130`, `:134` — views `v_notification_feed`, `kpi_latest_v`, `v_admin_queue_review`, `admin_courses_needing_delivery_review` | **no** |
| Self-check table list | `:153-165` (the 11 tables above) | **no** |

Migration 311 therefore does not supersede `035:121-131`. Its header records the production premise (`311:6-10`: "Every public table has RLS enabled …", verified 2026-12-01) but changes nothing on these tables. Per table, the live state is explained as follows:

| Table | RLS enablement | Write-policy absence |
|---|---|---|
| `user_topic_mastery` | in repo: `035_exam_intelligence_rls_indexes.sql:32` | `user_topic_mastery_owner_insert` / `_owner_update` created at `035:121-131` are absent live; **no repo migration drops them** (grep `user_topic_mastery_owner_(insert|update)` over `*.sql` → only `035:121-127`) → **dropped out-of-band, not in repo migrations** |
| `user_topic_mastery_audit` | **enabled out-of-band, not in repo migrations** (created `144:16-27`; no `enable row level security` in `migrations/` or `migrations_legacy/`) | never had a policy in repo |
| `mock_mastery_shadow` | **enabled out-of-band, not in repo migrations** (created `144:1-12`; same grep) | never had a policy in repo |
| `study_tasks` | not in `migrations/`; `migrations_legacy/020_ai_infrastructure.sql:165` enables it | legacy `study_tasks_own FOR ALL` (`migrations_legacy/020:167-171`) is absent live; no repo file drops it → **removed out-of-band, not in repo migrations** (or legacy 020 never applied as written) |
| `study_plans` | **enabled out-of-band, not in repo migrations** (no enable in `migrations/` or `migrations_legacy/`) | no policy in repo |

The repo migrations therefore still do not reproduce production for these five tables: a database built from `app/supabase/migrations/` alone would carry the two 035 write policies and no RLS on four of the tables. That drift is the residual finding; it is not a live exposure.

**Unchanged posture (repo and live agree):** `user_topic_self_assessment` — RLS on (`200:39`), `owner_select` only (`200:48-49`); `user_topic_mastery_evidence` — RLS on (`205:873`), zero policies, view revoked from `authenticated` (`205:850-852`).


---

## Q6 — Gap matrix

### Q6.1 Capability × status

| Capability | Status | Evidence |
|---|---|---|
| Subtopic (microtopic) depth per exam | **partial** — schema yes; populated for UPSC Prelims GS-I (234+11, `269:1-6`), GK (55, `273:1-5`), NABARD 4 subjects (`275:1-6`), QRE gaps (`277`), UPSC Mains GS via script (`ingest_upsc_gs_syllabus.py`, pending). Per-exam live counts: census A1/A3 | migrations above |
| Concept depth | **absent** (schema-only) | Q1.1 |
| Interactive tree | **partial** — expand/collapse on S1, S2, S3, S6; search only on S3 and S6; no node selection on S1/S2 | Q3 |
| Node → practice linking | **partial** — node→practice only on S6 (`PyqSubjectTopics.jsx:85`); node→plan task only on S3 (`PaletteCard.jsx:84`); roadmap Schedule link untargeted (`SyllabusRoadmap.jsx:14`, `:86-97`); no node→notes/revision link | Q3 |
| Manual completion | **absent** | Q1.5, Q4.3 |
| Derived completion | **exists** (macro 3-state + 2 flags; micro 2-state) | `roadmap.py:240-259` |
| % progress rollup | **partial** — per-subject `pct_mastered` over macros only; no exam-level %, no "% studied" | `roadmap.py:394-411` |
| Roadmap / journey view | **partial** — current-state tree + ≤10-point score sparkline per macro; no time-ordered journey/timeline | `roadmap.py:290-293`; INV-ROADMAP-01 §2 |
| Revision flags | **exists** (macro only; `revise` requires `mastered`) | `roadmap.py:252-255` |
| Plan ↔ syllabus linkage | **partial** — completed tasks feed `studied`; task status other than `completed` ignored; two disconnected meters | Q4.5 |
| Hour estimates | **absent** | Q1.4 |

### Q6.2 Reference depth not yet ingested (per exam family)

Folders: `docs/reference/syllabus/` (14 files) and `workbench/catalogs/` (21 files). The catalogs carry DB uuids — exports of live topics (`ga_topic_ids_live.json` `_note`: "Live topic ids exported 2026-09-23"), not un-ingested sources.

| Family | Reference depth in repo | Ingest path | Ingested? (code view) |
|---|---|---|---|
| UPSC Mains GS | `docs/reference/syllabus/upsc_cse_mains_gs_micro_themes_v2026.3.json`: papers → `syllabus_nodes[]` (macro, official line) → `micro_themes[]`. **4 papers / 30 macro / 426 micro** (GS I 10/166, II 5/84, III 7/109, IV 8/67 — recomputed here with python) | `scripts/ingest_upsc_gs_syllabus.py` (CMS API; topics `is_active:True` `:236`, `:259`; doc + mentions pending `:7-12`, `:355-364`; **writes no `exam_topic_coverage`** — grep `coverage` in script → none) | **partial — live 30 topic / 363 microtopic (operator, 2026-12-05) vs file 30 / 426 → 63 microtopics not ingested.** Not aspirant-visible in S1/S3 until locked coverage exists; visible in S2 tree if the subject id is requested. File history: see Correction log |
| UPSC Mains optionals | 12 × `upsc_opt_*_p{1,2}_syllabus_v2026.1.json`: 183 macro / 1069 micro total | same script; `scripts/build_syllabus_index.py:1-37` compiles order into `app/backend/app/study_os/syllabus_index.json` (read by `study_os/descriptive.py:34`) | `workbench/catalogs/opt_*_topics.json` micro counts match each file → likely live |
| UPSC Prelims | no hierarchical reference file; flat root lists `topic_catalog.json` (244), `topic_catalog_csat.json` (6), `csat_microtopic_map.csv`, `microtopics-with-sources.csv` | none; microtopics added corpus-first (`269_gap_microtopics.sql:1-6`) | yes (corpus-derived, not syllabus-derived) |
| SSC CGL | none (find `*ssc*`/`*cgl*` → only an audit doc) | shared QRE catalogue `workbench/catalogs/topic_catalog_qre.json` (178 flat rows) + migrations `277`, `305`, `306`; `scripts/ssc_cgl_readiness.py` is a PYQ report, not an ingest | QRE only; no SSC-specific syllabus depth |
| Banking / RBI | `topic_catalog_rbi.json` (338 flat), `topic_catalog_rbi_full.json` (429 flat, 6 subjects), `ga_topic_ids_live.json` | migrations `273`, `269`; no syllabus ingest | live exports; **no macro/parent field** in references |
| SEBI / PFRDA / IFSCA | `topic_catalog_regulatory.json` (598 microtopics, 12 subjects, per-exam membership), `topic_catalog_reg_full.json` (776 flat) | `244_financial_regulatory_family_identity_seed.sql`; no syllabus ingest | live exports; flat |
| NABARD | `topic_catalog_nabard.json` (469), `topic_catalog_nabard_277.json` (473), 7 subjects | `275_nabard_microtopics.sql`, `277`; derived from corpus, "not from a syllabus document" (`275:4-5`) | live; flat |

Net: the only **hierarchical reference syllabus not yet reaching aspirants** is UPSC Mains GS (and, depending on live coverage, the optionals) — blocked on locked `exam_topic_coverage`, not on topic rows. No family has concept-level reference data. Banking/regulatory/NABARD/SSC references are flat and corpus-derived; there is no official-syllabus document for them in the repo.

### Q6.3 Conflicts

1. **4-state enum vs 0–100 score.** There is no stored enum; state is derived at read time from the continuous score plus audit attempts (`roadmap.py:240-249`). "Weak" and "Revise" are flags, not states (`ROADMAP-01.md:50-56`). The two coexist without conflict in code; any product copy that calls the roadmap a "4-state" model is inaccurate (3 states + 2 flags at macro; 2 states at micro).
2. **Manual tick vs derived mastery.** No manual tick exists. The closest user-asserted signal (`user_topic_self_assessment`, Q1.5) is read by the planner but ignored by the roadmap, so a user's self-reported "strong" never appears on the roadmap. Options with cost evidence: (a) add a ledger table + endpoint + FE control (new migration with RLS, one writer, roadmap loader change at `roadmap.py:99-215`); (b) read `user_topic_self_assessment` into the roadmap (no migration; semantics of `band` ≠ completion); (c) treat a completed plan task as the tick (already true for `studied`, `roadmap.py:243`, `:258`).
3. **Two mastery writers with different semantics.** W1 = capped delta from baseline 50 with audit, `exam_id NULL`; W2 = accuracy %, no audit, exam-scoped, ungated. The roadmap picks the latest-updated row across both (`roadmap.py:262-274`), so the shown score can flip between scales.
4. **Allowlist framing.** Prompt context says the roadmap has a "live-write allowlist for internal test users"; code shows the allowlist gates mock-mastery writes only and the roadmap spec lists allowlist/flags out of scope (`ROADMAP-01.md:144`).
5. **`memory/PRD.md`.** No section on syllabus, roadmap, mastery or topic completion (grep `syllab|roadmap|progress|mastery|complet|topic` → only recruitment/scraper hits at `:199`, `:230`, `:281`, `:300`, `:342`). No contradiction found; also no product statement to reconcile against.
6. **Still-live prior defects** re-read at HEAD: K1 `/reports/topic-recovery` selects non-existent audit columns (`api/study_os.py:1201-1209`); K2 `/reports/subject-mastery` reads `subject_mastery_snapshots`, a table in no migration (`api/study_os.py:1212-1216`); K9 planner cross-exam mastery read (`planner.py:760`).

---

## Open questions for operator (live data / UI only)

| # | Question | How to answer |
|---|---|---|
| O1 | Which PR/commit landed ROADMAP-01? (shallow clone; grafted at `e7008c9`) | GitHub history / full clone `git log --grep ROADMAP-01` |
| O2 | Per-exam depth, reviewer mix, zero-syllabus exams, PYQ-linked %, mastery by level | census A–D |
| O3 | Are any `concept` rows live? Any microtopic-level mastery rows? | census A1 `lvl_concept`, D3 |
| O4 | Who has mastery rows, and are they only `FF_MOCK_MASTERY_LIVE_USER_IDS` users? How many rows are legacy (W2, unaudited)? | census E vs Render env value |
| O5 | ~~Live RLS on the five progress tables; are owner insert/update policies on `user_topic_mastery` still present?~~ **Answered 2026-12-05:** RLS on all five; only `user_topic_mastery_owner_select`; no write policies (Q5.2). Residual: reconcile repo migrations with production (out-of-band drops/enables). | census F (run) |
| O6 | Were `app/supabase/migrations_legacy/*` ever applied? `study_tasks_own FOR ALL` is absent live, so either never applied as written or removed out-of-band — which one, and where is it recorded? | operator change history |
| O7 | Live = 30 / 363; file = 30 / 426. **Which 63 microtopics are missing, and was the file extended after the ingest run or did the run skip them?** Repo history cannot answer (Correction log). | ingest run log; diff live microtopic names vs file |
| O8 | Does the UPSC Mains GS ingest have any `exam_topic_coverage` rows (any status)? Without locked rows it is invisible on S1/S3. | census A2/A3 |
| O9 | What does a non-allowlisted test account actually see on `/app/study/progress` for a planner-ready exam? | UI walk with one allowlisted + one non-allowlisted account |
| O10 | Is the ungated Subject Hub tree (`/api/study/subjects/{id}/topics`) reachable today for a pending-only subject? | UI/API call with a GS Mains subject id |

---

## Correction log

### 2026-12-05 — finding 9 and UPSC Mains GS ingest count

- **Finding 9 (security)** rewritten in the Executive summary and Q5.2 from operator live evidence (production, 2026-12-05): RLS on all five progress tables, `user_topic_mastery_owner_select` the only policy, no write policies, Supabase-default grants retained and neutralised by RLS. The previous version's claims — "authenticated client can insert/update its own mastery rows" and "audit/shadow readable by anon/authenticated" — were wrong for production. Cause: it reasoned from `035:121-131` and missing enable statements without verifying later state; migration 311 was checked and does not touch these tables, so the live state comes from out-of-band changes not recorded in repo migrations.
- **UPSC Mains GS count:** live 30 topic / 363 microtopic (operator) vs `docs/reference/syllabus/upsc_cse_mains_gs_micro_themes_v2026.3.json` 30 / 426 (recomputed with python) → 63 microtopics not ingested.
- **Reference-file history** — `git log --follow -- docs/reference/syllabus/upsc_cse_mains_gs_micro_themes_v2026.3.json`:

  ```
  e7008c9 2026-09-24 16:49:45 +0530  Merge pull request #1196 …
  db3787a 2026-09-24 16:48:58 +0530  chore(sources): RBI Grade B verified MCQ questions …
  ```

  Both commits are shallow-clone graft boundaries (listed in `.git/shallow`; `db3787a` has no parents), so they show the file arriving with the whole tree, not when it was authored or edited. The blob is identical at `db3787a`, `e7008c9` and HEAD (`cbcbf99c0d00dae6a27884be8f3d6b6afbed2c72`) and `git log e7008c9..HEAD -- <file>` is empty, so **the file has not changed since 2026-09-24**. Whether it changed after the ingest run cannot be determined from this clone: history before the graft is truncated, and `scripts/ingest_upsc_gs_syllabus.py` likewise has no post-graft commits. Answering it needs a full clone or the ingest run log (O7).
