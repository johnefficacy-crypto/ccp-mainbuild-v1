# INV-NOTES-01 — Adaptive note views: read-only investigation

- **Type:** agent, read-only. No code, migration or schema change. No live DB, no network.
- **Base:** `main` @ `017af510963a383a1a1e3ed544108397dd49c743` (2026-12-08). Branch `investigate/inv-notes-01`.
- **Companion:** `workbench/sql/INV-NOTES-01_census.sql` (written, NOT run).
- **Absorbs SUBJ-INV-1.** No SUBJ-INV-1 report exists in `docs/audits/` (searched `docs/` and `workbench/` for `SUBJ-INV`, `topic_note`, `ccp.topic_note`: no hits), so its scope is answered here from scratch.
- **Legend:** **V** = VERIFIED (read in code at the cited line). **I** = INFERRED (reasoned from cited code; not directly asserted by it). Paths are relative to the repo root.

## Summary

1. No "Topic Study Hub" exists. The topic-level surface is the **SyllabusRoadmap** on `/app/study/progress`. It has subject → macro → micro rows with state chips, and its only action per row is "Schedule". The recommended host is a **drill-in route** under StudyShell (N4-a).
2. `content_cards` (291) **has no body column**. It has eight fixed text columns, `is_active` **defaults to true**, and it carries no `topic_note` subtype. A `ccp.topic_note/v1` envelope cannot be stored today (N4-b).
3. There is **no learner read path** for content_cards by topic. The only learner path is question-keyed, inside mock review (`get_review` → `strategies_for_questions`). It is verified + active + verified-link, read live.
4. **`content_card_links` is already the question→card join** that mock review reads live under conjunctive review gating. Adding one `section_key` column there is the cleanest Fix-view link (N4-c).
5. CORR-1 has **not merged** (no learner rendering). The backend already drafts `mock_correction_tasks` per (category, topic_id) with `source_questions` question ids.
6. D6 / REV-1 **do not exist in the repo**: no due-queue endpoint and no decision text. `revision_items` is the only fit for per-user recall items. It needs a `source_kind` widening, an item key and a uniqueness index (N4-d).
7. Recall paths cannot reach mastery writers (V). However, **SEC-FIX-1 left owner INSERT/UPDATE policies on `user_topic_mastery`** (`035:121-130`), so a client could write mastery directly via PostgREST (gap G7).
8. SYL-1's L1–L7 ledger **does not exist in the repo**. "Studied" is derived at read time from completed `study_tasks` plus mastery audit rows. A Learn-completion needs a stored event (N4-e).
9. PYQ heat exists at **topic + microtopic** level (learner-safe `pyq-summary`, RPC 326). Section-level heat is only possible by tagging sections with a microtopic (N4-g).
10. The exam date is derived from verified cycles/phases by **two disagreeing resolvers**. The authoring schema `ccp.topic_note/v1` is **not reachable** from this sandbox (gap G1).

STOP gates: none hit. P1 resolved to SyllabusRoadmap (a topic-level surface exists). P2: CORR-1 not merged, so MockResult was investigated as-is.

---

## Preflight

| Gate | Result | Evidence |
|---|---|---|
| P0 | pass | Tree clean; branch created from `origin/main` 017af51; `git merge-base --is-ancestor origin/main HEAD` returned 0 |
| P1 | pass (renamed) | No route or component named Topic Study Hub (`routes/appRoutes.jsx:101-168`, no `:topicId` route). The topic-level surface is `SyllabusRoadmap` mounted in `StudyProgressHub.jsx:5,22` (V) |
| P2 | pass (CORR-1 absent) | `MockResult.jsx` exists (224 lines); no `CORR-1` or "Add to plan" in the frontend; `git log origin/main` has no CORR-1 merge (V) |
| P3 | pass | `app/supabase/migrations/291_content_cards_generalisation.sql`, `292_content_card_links_generalisation.sql` (V) |

---

## Q1. Topic Study Hub + content_cards (absorbs SUBJ-INV-1)

### Q1.1 Topic-level surface: route, tree, fetches, insertion point

- **Route:** `/app/study/progress` → `StudyProgressHub` (`app/frontend/src/routes/appRoutes.jsx:105`) (V).
- **Component tree:** `StudyProgressHub` → `ScoreTrendChart`, `AttemptSummaryCard`, `SyllabusRoadmap` (`app/frontend/src/pages/study/StudyProgressHub.jsx:22`) (V). `SyllabusRoadmap` → `SubjectBlock` (`SyllabusRoadmap.jsx:172`) → `MacroRow` (`:126`) → `MicroRow` (`:100`). Each row has a `StateChip` and a `ScheduleLink` (`:86-96`) pointing at `/app/study/plan` (V).
- **Fetches:** `GET /api/study/target-exam` (`SyllabusRoadmap.jsx:246`), then `GET /api/study/progress/roadmap?exam_id=` (`:252`) (V).
- **Second topic-level view:** `SubjectTopicTree` inside `/app/study/subjects`. It deliberately carries **no per-user field** (`docs/audits/INV-ROADMAP-01_aspirant_roadmap.md:94`, citing `subjects.py:367`) (V via audit). It is unsuitable as a note host because adaptive views need user state.
- **Insertion point:** the macro row's expander (`SyllabusRoadmap.jsx:134-165`) is the only per-topic affordance. A Notes section with a four-view switcher does not fit an inline `<li>`, and the Fix and Recall views need a deep-linkable URL (MockResult, planner tasks). **Recommended:** a drill-in route `/app/study/topics/:topicId` mounted UNDER `StudyShell` inside `RouteErrorBoundary`, absent from the sidebar. This is the same pattern as Improvement Lab, Answer Writing and English Drills (`appRoutes.jsx:121-143`). A drill-in is explicitly not a surface under the no-new-surface rule (`AGENTS.md`, "No-new-surface rule (locked)"). It would be linked from the roadmap macro/micro rows (next to `ScheduleLink`), from MockResult, and from planner tasks. This page **is** the Topic Study Hub (N4-a).

### Q1.2 content_cards: columns, constraints, RLS, is_active, read path

| Aspect | Finding | Cite |
|---|---|---|
| Discriminator | `content_type text` with **format** check `^[a-z][a-z0-9_]{0,63}$` and **no value enum**, so `topic_note` is already admissible | `291:92-93`, rationale `291:36-41` (V) |
| Scope | `topic_id`, `microtopic_id` (both FK `topics`, SET NULL); CHECK at least one non-null | `291:97-98,117-118` (V) |
| Identity | `card_code text not null unique`, `name text not null`, `card_subtype text not null` | `291:99-101` (V) |
| Body | **No body/jsonb column.** Typed text only: `formula_latex`, `standard_method`, `faster_method`, `key_observation`, `worked_example`, `common_traps` | `291:102-107` (V) |
| Design stance | "Type-specific fields use NULLABLE TYPED COLUMNS, not a jsonb extras bag" (it dropped `applicability_rule` jsonb) | `291:48-58` (V). A `body jsonb` is in tension with this stance and must be justified as a **schema-validated envelope**, not an extras bag (N4-b) |
| Subtype check | CASE over content_type; unknown types → `true` | `291:121-131` (V). `topic_note` needs some `card_subtype` value (NOT NULL), e.g. `note` |
| Review | `reviewer_status ∈ {pending, verified, rejected, needs_correction}`, default `pending`; transitions only via `cms_review_content_card` (CAS, audited) | `291:108-109,330-425` (V) |
| Activation | `is_active boolean not null **default true**`; `cms_activate_content_card` requires `verified`; `cms_deactivate_content_card` | `291:113`, `291:448-526` (V). **The brief's "topic_note cards load is_active=false" is not a DB default.** The loader must set it explicitly (G3) |
| updated_at | Trigger `content_cards_updated_at` bumps on every update, including review/activation | `291:149-150` (V). Too coarse for figure-level "changed since" (Q5) |
| RLS / grants | RLS on; `revoke all` from public, anon, authenticated; `grant select, insert, update, delete … to service_role`; no client policy | `291:309-316` (V). Matches SEC-FIX-1 |
| Admin API | `GET /content-cards` (filters content_type, topic, microtopic, subtype, status, is_active), `GET /content-cards/{id}`, `POST …/review`, `…/activate`, `…/deactivate`. **No create/update endpoint** | `app/backend/app/api/content_studio.py:1081-1232` (V). Cards are inserted only by migration 291 data-move and validation scripts (`app/supabase/validation/validate_*_readiness.sql`) (V) |
| Admin type map | `_CARD_TYPES` knows only `quant_heuristic`, `reasoning_strategy` | `content_studio.py:1021-1025` (V) |
| Learner read path | **Question-keyed only.** `get_review` → `strategies_for_questions` → per-subject readers that filter `content_type`, `reviewer_status='verified'`, `is_active=true`, and link `reviewer_status='verified'` | `app/backend/app/study_os/mock_engine.py:1685` (call in `get_review` from `:1657`); `solution_strategies.py:109-148`; `quant_heuristics.py:185-217` (V) |
| Topic-keyed reader | `list_verified_heuristics_for_topic` (verified + active + type) exists, but **no caller** outside its module | `quant_heuristics.py:258-284` (V); grep found no external caller (V) |
| Learner DTO | Allowlisted projection (`ALLOWED_FIELDS`) strips governance columns by construction | `solution_strategies.py:27-43,48-95` (V). A topic_note DTO must follow the same allowlist pattern |

**Answer:** a FastAPI read path exists only for question-linked strategy cards, and it does filter verified + active + verified link. **No topic-keyed learner endpoint exists** for any content type (gap G2).

### Q1.3 Renderer: what exists vs what `ccp.topic_note/v1` needs

Existing learner renderers (all under `app/frontend/src/pages/study/mocks/components/questions/shared/`):

- `MarkdownSafe.jsx:15-22` + `markdown.js` render GFM via `marked` (raw HTML escaped, `markdown.js:30-40`) and DOMPurify with a tight allowlist (`markdown.js:47-58`) (V).
- `MathRenderer.jsx` + `_katexRuntime.jsx` render KaTeX lazily; math is tokenised before markdown (`markdown.js:12-15`) (V).
- `SolutionStrategyPanel.jsx` renders the strategy DTO: fixed labelled fields (`:20-22`), `formula_latex` via `MathRenderer` (`:67-69`), and the rest via `MarkdownSafe` (`:76`) (V).
- Admin: `pages/admin/content-studio/ContentCardLibrary.jsx`, `ContentCardReviewQueue.jsx` render the typed columns (V by file presence; not read line-by-line).

| Block | Existing coverage | Gap |
|---|---|---|
| section | none (no section container, anchors or ids) | **missing**: needs a component with a stable DOM id = section_key for Fix deep links |
| labelled bullets | GFM lists + `**label**` render (V `markdown.js:47-50`) | covered as markdown; a typed block only if labels must be machine-read |
| table | GFM tables, wrapped for overflow (V `markdown.js:149-150`) | covered |
| formula | KaTeX (V) | covered |
| worked_example | markdown field in SolutionStrategyPanel (V `:21`) | covered as markdown; step structure is not typed |
| mcq_angles | none | **missing**. INFERRED shape: a list of "how this gets asked" items, optionally keyed to authored question external_ids |
| confusion_pair | none | **missing**: two-column A-vs-B compare (could reuse a GFM table) |
| figures (img) | **`img` is not in the allowlist** (V `markdown.js:9,47-52`) | **missing**: needs a separate figure component with its own source policy |
| flow | none | **missing**: ordered step/arrow block |
| faq | none | markdown Q/A covers it; a typed block is needed only for Recall extraction |
| svg_figure | allowlist permits only `svg`, `path`, `line` plus geometry attrs for KaTeX (V `markdown.js:51-58`); no `text`, `rect`, `circle`, `g`, `polyline`, `marker` | **missing**: needs its own sanitiser profile, or server-side validation at load. Do not widen the KaTeX allowlist used by question text |

### Q1.4 User topic state in one call

- `GET /api/study/progress/roadmap?exam_id=` (`app/backend/app/api/study_os.py:1226-1262`) returns the whole tree with macro `state`, `weak`, `revise`, `score`, `attempts`, `last_practiced`, `completed_tasks`, and micro `state`, `completed_tasks` (`app/backend/app/study_os/roadmap.py:314-410`) (V).
- Rules:
  - `macro_state`: `roadmap.py:240-245`.
  - `is_weak`: `:248-249`.
  - `is_revise`: `:252-255`.
  - `micro_state`: `:258-259`.
  - Thresholds: `roadmap_thresholds.py:14-24` (V).
- **Gap:** there is no single-topic state endpoint. A hub page for one topic would either re-call the full roadmap (heavy: every read behind the tree, 503 on any failure, `roadmap.py:30-33`) or need a single-topic loader reusing these pure functions (I). SYL-1's "studied" ledger is absent (see Q4), so "studied" stays derived at read time.

### Q1.5 Exam context and exam slugs

- **Exam context:** there is no React exam context or hook for study surfaces. Each page fetches `GET /api/study/target-exam` (`api/study_os.py:294-335`), which reads `profiles.target_exam` and returns `{id, slug, name, is_active}` (V). SyllabusRoadmap does exactly this (`SyllabusRoadmap.jsx:246`) (V). Tracked exams come from `GET /api/study/tracked-exams` (`api/study_os.py:440`) (V via agent read).
- **Live slugs:**

| Exam | Slug | Cite |
|---|---|---|
| UPSC CSE | `upsc-cse` | `app/backend/app/api/exam_intelligence.py:742`; `110_exam_eligibility_rules.sql:86` (V) |
| SEBI Grade A | `sebi-grade-a` | `app/backend/app/exam_intelligence/authored_scope.py:82,121` (V) |
| PFRDA Grade A | `pfrda-grade-a` | `authored_scope.py:83,123` (V) |
| IFSCA Grade A | `ifsca-grade-a` | `authored_scope.py:84,122` (V) |
| RBI Grade B | `rbi-grade-b` | `authored_scope.py:120` (V) |
| NABARD Grade A | `national-nabard-grade-a` (legacy `nabard-grade-a` deactivated, `312_reg_fix_1_registry_data.sql:409-432`) | `authored_scope.py:124` (V) |
| SSC CGL | `national-ssc-combined-graduate-level-cgl` (`ssc-cgl` seeded at `110:87` is not the live slug) | `authored_scope.py:105` (V) |

`EXAM_TIERS` is commented as "Keyed by LIVE `exams.slug` values (operator-verified 2026-09-26)" (`authored_scope.py:99-102`) (V). `EXAM_TOPIC_KEYS` maps only the three regulators to a topic key (`authored_scope.py:81-85`) (V). UPSC, RBI, NABARD and SSC topics are scoped by other means.

---

## Q2. Section deep links (Fix view)

### Q2.1 What MockResult has per wrong answer

- **MockResult itself** (`app/frontend/src/pages/study/mocks/MockResult.jsx`) loads `/result` and `/analytics` (`:48,52`) and renders aggregate tabs only: overview / topic / time / error (`:12-13`). There is **no per-question list**; the per-question view is `MockReview` via `result-review-btn` (`:216`) (V).
- **Review payload per question** (`get_review`, `app/backend/app/study_os/mock_engine.py:1657-1785`) (V):
  - `question_id` = `mock_question_bank.id`
  - `is_correct`
  - `error_type` from `mock_attempt_response_classification` (`:1662-1663`)
  - `question_snapshot`
  - `explanation`, `common_trap`
  - `solution_strategies` (live card read)
  - `pyq_explanation`
  - `time_spent_sec`
- **Snapshot** (`mock_engine.py:311-321`) (V): `topic_id`, `microtopic_id`, `difficulty`, `source_type`, `exam_id`, `subject_id`, `source_kind`, `pyq_year`, `pyq_question_id`, `pyq_paper_id`.
- **Tags:** `mock_question_bank` has no tags column (grep of migrations, V). PYQ tags live in `pyq_question_topic_tags` reached via `pyq_question_id` (`app/backend/app/exam_intelligence/pyq_learner.py:255-260`) (V).
- **error_type vocabulary:** `137_attempt_analytics.sql:49-50` (`correct`, `silly_mistake`, `concept_gap`, `option_trap`, …) (V).
- **CORR-1 category:** CORR-1 is not merged. The backend drafts `mock_correction_tasks` (`063_study_os_mocks_analysis.sql:29-41`):
  - `category ∈ {concept_gap, memory_gap, careless, speed_issue, option_trap}` (`063:52-54`)
  - `topic` (**text**: the generated path writes the topic_id string, `mastery_writer.py:543`)
  - `source_questions` jsonb of question ids (`mastery_writer.py:497-501`)
  - `study_task_id`
  - Written atomically by the `ensure_mock_correction_drafts` RPC (`mastery_writer.py:564`; `182_mock_correction_draft_atomic_rpcs.sql:22-27`) (V).
  - **Category is per (category, topic), not per question.** A question's category is recoverable only by membership in `source_questions` (I).

### Q2.2 Authored envelope

- Authored rows: `source_kind='authored'`, `exam_id IS NULL`, `pyq_question_id IS NULL`, scoped through the topic (`authored_scope.py:3-20`) (V).
- `mock_question_bank.metadata jsonb` (`309_mock_question_bank_authored_metadata.sql:32-33`) has a CHECK only on `rubric_level` and `stimulus_group` (`309:44-63`). Any other key is admissible (V).
- The importer **merges arbitrary JSON `metadata`** for JSON rows (`app/backend/app/admin/mock_import.py:41-43,226-265,567-568`) (V). So `metadata.source_note = {card_code, section_key}` can be carried today **without a migration**.
- Idempotency key: `external_id`, deduped on `(exam_id, source_kind, external_id)` (`mock_import.py:28`) (V).

### Q2.3 PYQ and non-authored questions

- Available: `topic_id` / `microtopic_id` on the snapshot (V `mock_engine.py:311-312`); verified primary tags through `pyq_question_id` (V); question text (not a sound mapping key).
- Deterministic fallback (I): question `microtopic_id` (else `topic_id`) → note sections tagged with that microtopic/topic. This needs per-section topic tags in the schema (Q8).

### Q2.4 Recommendation: where the question→section link lives

**Recommend: `content_card_links` + a nullable `section_key text` column (N4-c option 1).** Reasons:

- **Already the question→card join that review reads live** (`292:79-99`; `quant_heuristics.py:185-217`; `mock_engine.py:1685`). Fix view becomes one more consumer of an existing, tested path, not a new join (V).
- **Review gating for free:** the link carries its own `reviewer_status ∈ {pending, verified, rejected}` (`292:91-92`), and readers already gate conjunctively on card verified + active + link verified (V). A link proposed by the authoring pipeline lands `pending` and is reviewed like every other link (Pattern 8, `AGENTS.md`).
- **RLS:** service-role only (`292:215-222`) (V), matching SEC-FIX-1. Question metadata on `mock_question_bank` is also server-side, but it is **not reviewed independently of the question**, so a wrong section pointer would ride the question's verification (I).
- **Covers PYQ and authored alike:** `question_id` is the bank id, and PYQs are projected into the bank (`pyq_question_id`) (V). `metadata.source_note` would cover authored rows only.
- **Cascades stay real:** FK cascades on both card and question (`292:81-85`) (V).
- **Uniqueness:** `(question_id, card_id)` is unique (`292:106-108`) (V), so one link means one section per question per note. That is acceptable: a question has one "fix" section per note (I).
- **Authoring pipeline:** an MCQ extracted from a note carries `metadata.source_note.{card_code, section_key}` at import (no migration needed, Q2.2). A loader step turns that into a `pending` link row. For PYQs, an operator or proposal step creates pending links. Derive-at-read (topic/microtopic → tagged sections) is the **defined fallback** for questions with no verified link, and is labelled as such in the payload (`match: "link" | "topic"`).

### Q2.5 Stable section id

- Authored, not derived: never from heading text or ordinal position.
- Format `^[a-z][a-z0-9-]{1,63}$`, unique within a note.
- **Immutable once the card is verified.** The validator rejects removal or rename of a `section_key` that has any non-rejected `content_card_links` row, unless the new version declares `replaces: [old_key]` and the loader rewrites links in the same transaction (I).
- Must be the DOM anchor id in the renderer (`#s-<key>`).

---

## Q3. Recall + due-queue

### Q3.1 Schemas

| Table | Per-user | Key columns | FKs | RLS / policies | Write paths |
|---|---|---|---|---|---|
| `revision_items` | yes | `source_kind ∈ {note, flashcard_deck, mistake, topic, custom}`, `source_id uuid` (no FK), `title`, `exam_slug`, `subject_id`, `topic_id`, `scheduled_for`, `interval_days`, `ease`, `repetitions`, `status ∈ {scheduled, completed, skipped, cancelled}` | user→profiles CASCADE; subject/topic SET NULL | RLS on; `ri_owner_all` (FOR ALL, owner) + service role (`093:36-53`) | `api/revision.py`: create `:124-138`, complete `:144-193` (inserts the next row), skip `:195-202`, cancel `:213-218`; admin reschedule/cancel `admin_study_os.py:1066-1163` |
| `flashcards` | yes | `deck_id`, `front`, `back`, `hint`, SM-2 state, `due_at` | deck, user CASCADE | `fc_owner_all` + service role (`091:93-102`) | `api/flashcards.py:202-303`; promote from mistakes `api/mistakes.py:322` |
| `mistake_entries` | yes | `question_text`, `root_cause`, `source_kind ∈ {manual, mock, pyq, practice}`, `source_id`, `next_review_at`, `promoted_card_id` | user CASCADE; subject/topic SET NULL | `me_owner_all` + service role (`092:39-56`) | manual `POST /api/mistakes` only (`mistakes.py:163-176`); **nothing in the mock engine writes it** |

Sources: `093_revision_calendar.sql:7-27` (V, re-read), `091_flashcards.sql:20-37`, `092_mistake_book.sql:5-30` (V via agent; spot-checked).

- `revision_items` has **no uniqueness constraint**. Double-complete forks duplicate rows (`workbench/investigations/LPC-1_audit.md:95`, L-09) (V via agent).
- The header references a view `revision_calendar_v` that no migration creates (`093:4`) (V via agent).

### Q3.2 D6 / REV-1

**Not found.** Grep for `REV-1`, `due_queue`, `due-queue`, "single due" across `docs/`, `workbench/`, `app/` and git log found nothing (V via agent). `D6` hits are unrelated (eligibility). There are three separate due surfaces today:

- `GET /api/revision/today` (`revision.py:105-121`)
- `GET /api/flashcards/due-summary` (`flashcards.py:317-331`)
- `mistake_entries.next_review_at`, which no due endpoint reads

All three share `app/backend/app/services/srs.py:46` `schedule()` (V via agent). The brief's D6 ("no new revision table") is recorded here as the governing decision (it is not in the repo; G4).

### Q3.3 Remember items as per-user due items without a new table

**Feasible in `revision_items`, with three changes, no new table:**

1. Widen the `source_kind` CHECK (`093:10-11`) and `SOURCE_KINDS` (`revision.py:23`) with `content_card`.
2. Add `source_item_key text` (the remember-item id inside the note). `source_id uuid` holds the card id, but an item id inside a jsonb body cannot fit a uuid column.
3. Add a partial unique index `(user_id, source_kind, source_id, source_item_key) WHERE status='scheduled'`. This also closes L-09.

Got it / Missed map onto the existing `complete` path (`revision.py:144-193`) with a grade → `srs.schedule()` (I). `flashcards` is a worse fit (it copies text, needs a deck, and the copy goes stale when the note is revised) (I).

### Q3.4 Can a recall result write mastery?

- **Writers of `user_topic_mastery` / `user_topic_mastery_audit` (`144_mock_mastery_dark_launch.sql:16-27`)** (V via agent; RPC lines spot-checked):
  - RPC `apply_mock_mastery_delta` (`332_spine_1_mastery_outcome_last_practiced.sql:21-67`), called only by `MasteryWriter` (`mastery_writer.py:450-458`) from mock submit (`api/mock_engine.py:225,259`), the retry job, `redraft_corrections`, and admin `derive_preview`.
  - `study_os/mastery.py:recompute_topic_mastery` (`:155-230`) from `POST /api/study/mocks/{mock_id}/review` (`api/canonical.py:2813-2981`). This writes mastery only, not the audit.
- **No revision / flashcard / mistake path reaches them.** `api/revision.py` imports only `services.srs` (`revision.py:16-18`) (V, re-read). Flashcards and mistakes likewise (V via agent).
- **Path that could:** `user_topic_mastery_owner_insert` / `_owner_update` give `authenticated` INSERT/UPDATE on own rows (`035_exam_intelligence_rls_indexes.sql:121-130`) (V). SEC-FIX-1 (`311_sec_fix_1_client_lockdown.sql:1-30`, policies dropped at `:42-88`) did not drop them (V). With the anon key in the frontend, a client can write its own mastery directly through PostgREST, bypassing FastAPI. Whether the table grant to `authenticated` is still in place is **I** (Supabase default grants); census §Q3c checks it. The same applies to `ri_owner_all` / `fc_owner_all` / `me_owner_all` (FOR ALL), which contradict SEC-FIX-1's "client never writes directly" principle (G7).

---

## Q4. Planner task types

- **Columns:** `task_type text` with **no CHECK/enum in any migration** (`017_study_os_runtime_schema.sql:17`) (V). The only study_tasks CHECK is `source ∈ {planner, user}` (`289_study_tasks_user_origin.sql:30-35`) (V via agent). Status vocabulary lives in the app: `TASK_STATES` (`app/backend/app/api/canonical.py:2499`) (V via agent).
- **Values written:**
  - Planner: `concept_learning` / `retrieval_practice` / `revision` (`app/backend/app/study_os/planner.py:1016-1023`) (V, re-read).
  - `mock_correction` (`mocks.py:476`), board default `concept` (`planner_board.py:637`), writing exercise (`writing_practice/planner_tasks.py:225`) (V via agent).
- **Duration:** `duration_mins`, `planned_minutes` (`017:18-19`) (V). The planner writes `planned_minutes` from fixed sizes `{small:25, medium:40, large:60}` (`planner.py:70-72,1751-1756`) (V via agent).
- **Deep links:** `launch_type`, `launch_entity_id`, `launch_context jsonb` (`205_english_writing_practice_schema.sql:793-796`) (V). There is no `task_type → route` map in the frontend:
  - `StudyHome.jsx:18-24` maps only `launch_type='english_writing_session'`, and everything else falls back to `/app/study/plan` (`:286-299`).
  - `TaskCard.jsx:72` shows `task_type` with no link (V via agent).
  - **Note tasks fit `launch_type='topic_note'`, `launch_entity_id=card_id`, `launch_context={view, section_keys?}`, `planned_minutes` = word-count-derived.** No migration needed (I).
- **Completion → "studied":** completing a task sets `status='completed'` (`canonical.py:2502-2542`) (V via agent). `roadmap.py` reads completed tasks (`roadmap.py:46,193-206`) into macro/micro `studied` (V). **SYL-1's L1–L7 ledger is not in the repo.** `INV-SYL-01` says "Completed plan tasks are the only path to 'studied'" (`docs/audits/INV-SYL-01_syllabus_depth_progress.md:21`) (V via agent). A Learn completion counts as "studied" today only if it completes a `study_tasks` row for that topic (N4-e).

## Q5. Read tracking

- **No per-user content read/view/open table exists** (grep `last_opened`, `viewed_at`, `opened_at`, `read_at`, `content_views`, `activity_log`) (V via agent).
- Nearest:
  - `user_events` (`019_accountability_telemetry_schema.sql:3-15`): written only by community check-ins (`api/community_runtime.py:582,681`).
  - `lesson_progress`: marketplace only (`013:77-85`).
  - `study_sessions`: focus sessions (V via agent).
- **Minimum for "changed since you last revised":**
  - One per-user row per note: `(user_id, card_id, last_opened_at, completed_at)`. Upsert happens only through a FastAPI POST (`useApiAction` on the client). RLS: owner SELECT only, no client write policy (SEC-FIX-1 posture).
  - Per-figure `revised_at` must live **inside the note body** (`stale_by` target). `content_cards.updated_at` is bumped by every review/activation write (`291:149-150`), so it would false-positive (V/I).
  - The server computes `changed_since_last_open` per figure; the client never compares timestamps (I).

## Q6. PYQ heat for the exam lens

- **Learner-safe:** `GET /api/exam-intelligence/exams/{slug}/pyq-summary` (`app/backend/app/api/exam_intelligence.py:594`) (V).
  - `by_topic[]` with nested `microtopics[]` and `questions`, `years` (`pyq_learner.py:314-394`).
  - Gated on verified papers, verified questions, verified **primary** tags (`pyq_learner.py:255-260`) (V). Questions with primary tags on two topics are dropped (`:235-250`).
- **Aggregate RPC:** `exam_intel_pyq_topic_counts(p_exam_id)` (`326_ei_perf_1_summary_aggregates.sql:60-92`), wrapper `coverage.py:486`; per-topic counts on `GET /api/study/topics` (`api/study_os.py:1309-1399`) (V via agent).
- **Section-level heat without the Q2 link:** only if each section is tagged with a `microtopic_id` (or `topic_id`). Heat = that microtopic's verified primary PYQ count for the user's exam. **Topic-level fallback:** sections without a tag keep authored order after tagged sections. Counting linked PYQs per section via `content_card_links` is possible once links exist, but it measures link coverage, not exam heat (I).
- `topics.level='concept'` exists in the schema (`029:35-36`) but no learner heat read goes below microtopic (V via agent).

## Q7. Night-before window

- **Target exam:** `profiles.target_exam` (uuid as text) via `GET /api/study/target-exam` (`api/study_os.py:294-335`) (V). Fallback `aspirant_preferences.target_exams text[]` (`planner.py:166`) (V via agent).
- **Dates:**
  - `exam_cycles.exam_start` / `exam_end` (`030_exam_registry_cycles_phases.sql:31-48`), trust-gated by `exam_cycles.reviewer_status` (`261_exam_cycles_trust_gate.sql:51-56`) (V).
  - `exam_phases.phase_start` / `phase_end` (`165_exam_phase_structured_dates.sql:11-12`) (V via agent).
- **Two resolvers that can disagree:**
  - `mission_control._days_remaining_for_exam` (`mission_control.py:387-413`): soonest verified cycle `exam_start`, phase-blind (V).
  - `exam_target_window.resolve_exam_target_window` (`study_os/exam_target_window.py:9`), surfaced by `GET /api/study/plan/timeline`: phase-aware, returns `target_date`, `target_kind`, `days_remaining` (V via agent).
- **Gap:** no stored user exam date. Night-before must pick one resolver (N4-h).

## Q8. Authoring contract

**`ccp.topic_note/v1` schema / validator: not reachable.** It was not found in this repo (grep `topic_note`, `ccp.topic_note`), and there is no sibling checkout (`/home/user` holds only this repo) (V). Recorded as gap G1.

Fields Q1–Q7 require the schema to carry (or to add):

| Need | Field | Driven by |
|---|---|---|
| Stable section id | `sections[].key` (format and immutability per Q2.5), optional `replaces[]` | Fix view, links |
| Section topic scope | `sections[].topic_id` / `microtopic_id` (uuid, must be under the card's own topic) | exam-lens heat (Q6), derive-at-read fallback (Q2.3) |
| Recall-ready remember items | `remember[].key` (stable), `prompt`, `answer`, optional `section_key` | Recall (Q3.3) |
| Figure staleness | `figures[].key`, `revised_at` (RFC3339), `stale_by` | badge (Q5) |
| Duration | `word_count` or `est_minutes` (validator computes and checks) | planner (Q4) |
| MCQ provenance | authored MCQ `metadata.source_note.{card_code, section_key}` | link loader (Q2.4) |
| Block types | explicit enum of the 11 blocks in Q1.3; `svg_figure` restricted element set | renderer |
| Envelope | `schema: "ccp.topic_note/v1"`, `card_code` = `content_cards.card_code` | loader |

---

## Gap list

| ID | Gap | Blocks |
|---|---|---|
| G1 | `ccp.topic_note/v1` schema and validator not in repo or sandbox | all; N4-b |
| G2 | No topic-keyed learner read endpoint for content_cards | Learn, Night-before |
| G3 | `content_cards.is_active` defaults **true**; no topic_note loader; no create endpoint | publishing rule D7 |
| G4 | D6 / REV-1 decision text and due-queue endpoint absent | Recall |
| G5 | SYL-1 L1–L7 studied ledger absent; "studied" is derived from tasks and attempts only | Learn → studied |
| G6 | No per-user read tracking | changed-since badge |
| G7 | Client write policies survive SEC-FIX-1 on `user_topic_mastery` (035:121-130) and FOR ALL owner policies on `revision_items`, `flashcards`, `mistake_entries` | Recall's "never writes mastery" guarantee, SEC-FIX-1 principle |
| G8 | No single-topic state endpoint (roadmap is whole-tree, fail-closed) | hub header, Fix |
| G9 | Renderer lacks section anchors, mcq_angles, confusion_pair, flow, figure, svg_figure | Learn |
| G10 | Two disagreeing exam-date resolvers | Night-before |
| G11 | CORR-1 not merged; correction category is per (category, topic), not per question | Fix entry point |
| G12 | No host page named Topic Study Hub | all views |

---

## Decision candidates (for John to lock)

Each has one recommendation. Nothing conditional carries into implementation.

### N4-a — Host for notes (the Topic Study Hub)

1. Inline in the `SyllabusRoadmap` macro expander (Progress tab).
2. Inside `SubjectTopicTree` on `/app/study/subjects`.
3. **Drill-in route `/app/study/topics/:topicId` under StudyShell, inside RouteErrorBoundary, absent from the sidebar. Linked from roadmap rows, MockResult/MockReview and planner tasks.**

**Recommend 3.** A drill-in is not a surface (AGENTS.md no-new-surface rule). Options 1 and 2 cannot deep-link to a section and would overload a list row; SubjectTopicTree is deliberately per-user-free.
**Blast radius:** `appRoutes.jsx` (one route), one new page, one link in `SyllabusRoadmap.jsx` rows. No AdminShell/adminRoutes touch, so no serial-delivery constraint.

### N4-b — Where the note body is stored

1. **Add `body jsonb` + `body_schema text` to `content_cards`, with CHECK `content_type <> 'topic_note' OR (body_schema = 'ccp.topic_note/v1' AND jsonb_typeof(body) = 'object')`. Body validated by a server-side Pydantic validator at load. `card_subtype='note'` added to the CASE check.**
2. New `topic_note_bodies(card_id PK/FK → content_cards, body, schema)` 1:1 table, with content_cards as the governance shell.
3. Flatten into typed columns (impossible for sections/figures).

**Recommend 1.** It reuses `cms_review_content_card` / activate / deactivate, the audit and the service-role posture unchanged. It differs from the jsonb bag 291 rejected because it is a versioned, validated envelope with a reader. The migration header must say so explicitly. Option 2 adds a table and a join to every read for no governance gain.
**Blast radius:** one migration (column add + CHECK replace), `content_studio.py` `_CARD_TYPES`, a loader that inserts `is_active=false` (pinned by test), admin library/queue render of body (read-only).

### N4-c — Question → note-section link

1. **`content_card_links.section_key text` (nullable). The loader creates `pending` links from authored `metadata.source_note`. Derive-at-read (question microtopic → tagged sections) is the labelled fallback.**
2. `mock_question_bank.metadata.source_note` only (authored only, no independent review).
3. Derive at read only (no stored link).

**Recommend 1** (see Q2.4).
**Blast radius:** one migration (column + format CHECK), the link loader, a new reader `notes_for_questions` beside `strategies_for_questions`, and the review/Fix payload. The existing `(question_id, card_id)` unique index is kept.

### N4-d — Recall item storage and due-queue entry

1. **`revision_items` with `source_kind='content_card'`, a new `source_item_key text`, and partial unique `(user_id, source_kind, source_id, source_item_key) WHERE status='scheduled'`. Grades go through the existing complete path + `srs.schedule()`. REV-1's due queue reads it like any other item.**
2. Auto-generated `flashcards` deck per note (copies text; goes stale).
3. New per-user recall table (barred by D6).

**Recommend 1.**
**Blast radius:** one migration (CHECK widen, column, index; pre-dedupe existing duplicate scheduled rows), `revision.py` `SOURCE_KINDS` and a grade body. Hard rule: no import of any `mastery*` module in that router, pinned by an import test.

### N4-e — How Learn completion becomes "studied"

1. Complete (or create-and-complete, `source='user'`) a `study_tasks` row for the topic.
2. **A per-user note-progress row (`user_note_progress`, see N4-f) with `completed_at`. `roadmap.py` loader counts it as a studied source; SYL-1's ledger adopts it as L3 when it lands.**
3. `user_events` rows with `event_name='note_completed'`.

**Recommend 2.** Option 1 manufactures plan tasks the user never planned and pollutes report-card task counters (`study_report_cards`). Option 3 is unindexed telemetry with no constraint.
**Blast radius:** shares N4-f's table. `roadmap.py:99-215` loader gains one read; macro/micro `studied` rule adds `notes_completed >= 1`. Never touches mastery.

### N4-f — Read tracking for "changed since you last revised"

1. **New `user_note_progress(user_id, card_id, last_opened_at, completed_at, unique(user_id, card_id))`. RLS on, owner SELECT only, writes via FastAPI service role. Per-figure `revised_at` lives in the note body. The server computes `changed_since_last_open`.**
2. `user_events` rows plus card-level `updated_at` comparison (false positives on every review write).
3. Client localStorage (lost across devices; not authoritative).

**Recommend 1.**
**Blast radius:** one migration with an RLS policy (verify via `pg_policies`), one POST endpoint (`useApiAction`), the read endpoint joins it.

### N4-g — Exam-lens section ordering (PYQ heat)

1. **Order sections by the user's target-exam verified primary PYQ count of the section's `microtopic_id` (else `topic_id`), from the same source as `pyq-summary` / RPC 326. Untagged sections keep authored order after tagged ones.**
2. Order by count of verified PYQ links per section (`content_card_links`): measures link coverage, not heat.
3. Topic-level only (no reordering).

**Recommend 1.** It reuses the learner-safe gating already in place.
**Blast radius:** read endpoint only; requires the schema field `sections[].microtopic_id` (G1).

### N4-h — Exam date for the Night-before window

1. **`resolve_exam_target_window` (phase-aware; the `plan/timeline` source). Unlock when `0 <= days_remaining <= 7`; hide the view when null.**
2. `mission_control._days_remaining_for_exam` (cycle `exam_start`, phase-blind).
3. A user-entered exam date.

**Recommend 1.** Prelims/mains phases are what an aspirant sits.
**Blast radius:** read endpoint only. Reconciling the two resolvers is out of scope and noted as G10.

### N4-i — Topic state for the hub in one call

1. Hub calls the full `/progress/roadmap` and picks the topic client-side.
2. **New `GET /api/study/topics/{topic_id}/note?view=` returning the note DTO (allowlisted), the topic's state block (computed by the existing pure functions in `roadmap.py:240-259` over a single-topic loader), view availability (learn/fix/recall/night-before), and `changed_since_last_open`.**
3. Embed note bodies in the roadmap payload.

**Recommend 2.** Option 1 re-reads the whole tree and fails closed (503) on any subject. Option 3 bloats the Progress tab read.
**Blast radius:** one router function in `api/study_os.py`, a single-topic loader in `roadmap.py` (pure functions untouched), a snapshot pin test that tree and single-topic agree.

### N4-j — Close the client write policies (G7)

1. **A SEC-FIX-1c migration that drops `user_topic_mastery_owner_insert` / `_owner_update` and replaces the FOR ALL owner policies on `revision_items`, `flashcards` and `mistake_entries` with owner SELECT. FastAPI already writes all four on the service role.**
2. Leave as-is and rely on FastAPI.
3. Drop only the mastery policies.

**Recommend 1.** Recall's "never writes mastery" guarantee is only as strong as the weakest path, and SEC-FIX-1's locked principle already says this. Verify with live `pg_policies` first (census §Q3c); operator gate `validation_pending` until live proof.
**Blast radius:** policy-only migration; no app code (all writers use `get_supabase_admin()`, V for revision `revision.py:17`).
**Delivered as SEC-FIX-1c:** migration `337_sec_fix_1c_revision_owner_lockdown.sql`, validation `app/supabase/validation/validate_sec_fix_1c.sql`, runbook `docs/runbooks/sec-fix-1c.md`, operator gate `sec-fix-1c` (`validation_pending`).

---

## Proposed PR sequence (one concern per PR)

Slotted into **MOCK-FIX-2 → CORR-1 → MOCK-FIX-3 → REV-1 → SUBJ-APP-1**:

| # | PR | Concern | Depends on | Slot |
|---|---|---|---|---|
| 0 | NOTES-LOCK | Lock N4-a … N4-j; record D6 text in repo (G4) | — | before MOCK-FIX-2 (doc-only) |
| 1 | SEC-FIX-1c | N4-j policy lockdown | — | parallel with MOCK-FIX-2 (no shared files) |
| 2 | NOTES-1 | N4-b schema: `body`, `body_schema`, `card_subtype='note'`; validator (needs G1 schema); loader with `is_active=false` | NOTES-LOCK, schema delivered | after MOCK-FIX-2 |
| 3 | NOTES-2 | N4-c: `content_card_links.section_key` + link loader + `notes_for_questions` reader | NOTES-1 | before CORR-1 |
| — | CORR-1 | (existing) "Add to plan" on MockResult | — | as planned |
| 4 | NOTES-3 | N4-a hub route + N4-i read endpoint + N4-g ordering + Learn renderer blocks (G9) | NOTES-1 | after CORR-1 |
| 5 | NOTES-4 | Fix view + "Read the fix" next to CORR-1 "Add to plan" | NOTES-2, NOTES-3, CORR-1 | after MOCK-FIX-3 |
| — | REV-1 | (existing) single due queue | — | as planned |
| 6 | NOTES-5 | N4-d Recall into `revision_items` + due-queue entry | REV-1, SEC-FIX-1c | after REV-1 |
| 7 | NOTES-6 | N4-e/N4-f `user_note_progress`: studied + changed-since badge; roadmap loader reads it | NOTES-3 | after REV-1 |
| 8 | NOTES-7 | Planner note tasks via `launch_type='topic_note'` / `launch_context.view`, word-count duration | NOTES-3 | after NOTES-6 |
| 9 | NOTES-8 | Night-before sheet (N4-h) | NOTES-3, NOTES-6 | before SUBJ-APP-1 |
| — | SUBJ-APP-1 | (existing) apply authored subject notes | NOTES-1, NOTES-2 | last |

Each NOTES PR that changes corpus shape (NOTES-1, NOTES-2 loaders) regenerates `docs/status/corpus-readiness.md` or marks it stale (CLAUDE.md "Corpus readiness").

## Census

`workbench/sql/INV-NOTES-01_census.sql`: SELECT-only inside one `READ ONLY` transaction ending in `ROLLBACK`, grouped Q1–Q7. Not run by the author.
