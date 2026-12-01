# EI-FLOW-1 — Exam Intelligence end-to-end flow (read-only investigation)

- **HEAD:** `4af2a896fc77d983807efa4013a4839e96819ec8` (identical to `origin/main` after `git fetch origin main`).
- **Preflight deviation:** local `main` ref was stale at `9a6ac66` (7 commits behind), so `git merge-base --is-ancestor HEAD main` failed literally. HEAD is the tip of `origin/main` with nothing ahead of it, so the gate's intent holds and the investigation proceeded. Local `main` was not modified.
- **Graph freshness:** `graphify-out/GRAPH_REPORT.md` was built from `3af5946f`, not HEAD. It was used for orientation only; every citation below was read from source at HEAD.
- **Scope:** no code, migration or data change. No live DB access. Anything that needs live rows is in `workbench/sql/EI-FLOW-1-OP.sql`.
- **Labels:** **VERIFIED** = read in code at HEAD. **INFERRED** = follows from the code but depends on live data or on a path not read end to end.
- Paths are relative to `app/` unless they start with `docs/` or `workbench/`. `EI.py` = `backend/app/api/exam_intelligence.py`.

---

## 1. Flow diagram

```
/app/exam-intelligence/exams/:slug            frontend/src/routes/appRoutes.jsx:95
└─ ExamDetail                                 frontend/src/pages/ExamDetail.jsx:100
   ├─ GET /api/exams/:slug                    ExamDetail.jsx:115   → backend/app/api/exams.py:188
   ├─ GET /api/recruitments                   ExamDetail.jsx:128
   ├─ GET /api/recruitments/:id               ExamDetail.jsx:144
   │
   ├─ #about / #eligibility / #docs-fees      recruitment-only, hidden when no cycle (ExamDetail.jsx:236-239)
   ├─ #important-documents  ExamDocumentsSection  → GET …/exams/:slug/documents          EI.py:1219
   ├─ #competition          ExamIntelligenceTab   → GET …/exams/:slug                    EI.py:143
   │     │                                          └ exam_intelligence_summary          exam_intelligence/status.py:110
   │     │                                             ├ verified_pyq_papers             exam_intelligence/pyq_papers.py:87   → pyq_papers, exam_phases
   │     │                                             ├ difficulty_heatmap              pyq_papers.py:149  → pyq_papers, pyq_questions, pyq_question_topic_tags, topics, subjects
   │     │                                             ├ verified_pyq_topic_counts       exam_intelligence/coverage.py:245
   │     │                                             ├ locked_topic_coverage_summary   coverage.py:125    → exam_topic_coverage
   │     │                                             └ competition/cutoff/vacancy      exam_intelligence/competition.py
   │     ├ ReachabilityTrendCard   → GET …/exams/:slug/reachability                      EI.py:938
   │     ├ CsatCompositionSection  → GET …/exams/:slug/csat-composition                  EI.py:1011
   │     ├ PaperCompositionCard    → GET …/pyq-papers/:id/composition                    EI.py:1067
   │     ├ OptionInsightsCard      → GET …/exams/:slug/option-insights                   EI.py:255
   │     └ TrapDrillLauncher/Modal → GET …/trap-drill, …/trap-drill/streak; POST …/trap-drill/attempts   EI.py:1090, 1275, 1168
   │
   ├─ #pyq-explorer         PyqExplorerSection    frontend/src/features/exams/PyqExplorerSection.jsx:145
   │     ├ GET …/exams/:slug/pyq-summary          PyqExplorerSection.jsx:179 → EI.py:621
   │     │     ├ pyq_papers (trust_status='verified', minus thematic/retired)            EI.py:660-678
   │     │     ├ exam_phases                                                             EI.py:686-704
   │     │     ├ pyq_questions (reviewer_status='verified')                              EI.py:707-722
   │     │     ├ pyq_question_topic_tags → topics → subjects                             EI.py:729-786
   │     │     └ practice_ready_counts_by_paper   backend/app/study_os/pyq_practice.py:446
   │     │           → mock_question_bank + pyq_mock_question_projections + snapshot gate
   │     ├ PyqSummaryCharts       (3 tiles + 4 bar blocks)   frontend/src/features/exams/PyqSummaryCharts.jsx:40
   │     ├ PyqPaperPracticeCards  ("Practice by paper")      frontend/src/features/exams/PyqPaperPracticeCards.jsx:59
   │     ├ Browse questions (collapsed) → GET …/exams/:slug/pyqs   PyqExplorerSection.jsx:206, 245 → EI.py:303
   │     └ POST /api/study/mocks/practice/start   PyqExplorerSection.jsx:282 → backend/app/api/mock_engine.py:89
   │           └ start_pyq_practice               pyq_practice.py:733 → rpc start_attempt_from_blueprint (:835)
   │                 → navigate /app/study/mocks/attempts/:id   PyqExplorerSection.jsx:312
   │
   ├─ #resources            SubjectBooklistSection → GET …/exams/:slug/booklist          EI.py:169
   └─ #groups               static links only                                             ExamDetail.jsx:576-650
```

Section render order is fixed by JSX order (`ExamDetail.jsx:341-656`): About, Eligibility, Docs & Fees, Important Documents, Competition, PYQ Explorer, Resources, Groups. The anchor-chip list is `SECTIONS` (`ExamDetail.jsx:49-58`).

**Generalisation (VERIFIED):** nothing in the route, the components, or the `/pyq-summary`, `/pyqs` and summary handlers branches on slug. The only slug-keyed behaviour on the page is `REACHABILITY_SERIES_SUBJECT` (`EI.py:932-935`, UPSC only) and `CSAT_SERIES_BY_EXAM_SLUG` (`EI.py:32`). `sebi-grade-a`, `pfrda-grade-a` and `ifsca-grade-a` run the same code path; whether their rows produce the same symptoms is a data question (SQL pack, section 0 parameter).

---

## 2. API surface

All routes sit under `/api` and use the service-role client `get_supabase_admin()`. All require an authenticated user (`Depends(get_current_user)`); none is admin-gated.

| Method · path | Handler | Response shape |
|---|---|---|
| GET `/exam-intelligence/exams/{slug}` | `EI.py:143` | `{exam, available, topics[], verified_pyq_counts{}, verified_syllabus_mentions, competition_series[], cutoff_series{}, vacancy_series{}, pyq_papers[], difficulty_heatmap{buckets, rows, verified_question_count}, verified_only}` (`status.py:157-174`) |
| GET `/exam-intelligence/exams/{slug}/pyq-summary` | `EI.py:621` | `{exam_id, verified_only, totals{papers, questions, projected_practice_ready, practiceable_papers}, by_year[], by_phase[], by_subject[], by_difficulty[], papers[]}` (`EI.py:883-897`) |
| GET `/exam-intelligence/exams/{slug}/pyqs` | `EI.py:303` | `{exam_id, items[], total, page, page_size, verified_only}`; filters `year, phase, subject_id, topic_id, difficulty, source_type` (`EI.py:306-313`) |
| POST `/study/mocks/practice/start` | `mock_engine.py:89` | body `{mode: paper\|section\|topic, target_id, exam_id?, limit=100 (max 200), include_other_tier}` (`mock_engine.py:76-83`) → `{outcome:'ready', attempt_id, blueprint_id, question_count, expires_at, source, exam_id}`; 409 `{detail, code}` on empty pool; 422 on bad input |
| GET `…/documents`, `…/booklist`, `…/option-insights`, `…/reachability`, `…/csat-composition`, `…/trap-drill`, `…/trap-drill/streak`; POST `…/trap-drill/attempts`; GET `/exam-intelligence/pyq-papers/{id}/composition` | `EI.py:1219, 169, 255, 938, 1011, 1090, 1275, 1168, 1067` | not traced past the handler signature |
| GET `/exams/{slug}`, `/recruitments`, `/recruitments/{id}` | `exams.py:188` and the recruitments router | page shell only |

**Client-side Supabase reads: none (VERIFIED).** A search of `frontend/src/features/exams` and `ExamDetail.jsx` for `supabase.from`, `supabase.rpc` and `createClient` returns nothing; all calls go through `api.get` / `api.post`.

---

## 3. Per-tile / per-chart provenance

| UI element | Rendered at | Value source | Definition | Sums to "Verified questions"? |
|---|---|---|---|---|
| Tile **Verified papers** | `PyqSummaryCharts.jsx:65-66` | `totals.papers` = `len(papers)` (`EI.py:887`) | `pyq_papers` for the exam with `trust_status='verified'` (`EI.py:664-665`), minus rows whose `metadata.corpus_half='thematic'` or `metadata.retired=true` (`EI.py:678`, `pyq_practice.py:884-896`). Each row counts as one paper regardless of size. | n/a |
| Tile **Verified questions** | `PyqSummaryCharts.jsx:69-70` | `totals.questions` = `len(questions)` (`EI.py:888`) | `pyq_questions` on those papers with `reviewer_status='verified'` (`EI.py:712-715`). All question types. | is the total |
| Tile **Practice-ready** | `PyqSummaryCharts.jsx:73-76` | `totals.projected_practice_ready` = sum of `ready_by_paper` (`EI.py:889`) | `mock_question_bank` rows for the exam with `reviewer_status in (verified, published, live)`, non-null `pyq_question_id`, unexpired, on the summary's paper set (`pyq_practice.py:470-482`), whose projection is `sync_status='active'` (`pyq_practice.py:503`) and whose frozen snapshot has options and a `correct_option_id` (`pyq_practice.py:435-443, 518-523`). | independent count |
| **BY YEAR** | `PyqSummaryCharts.jsx:42, 81` | `by_year` (`EI.py:820-823`) | group key `pyq_papers.year` (`EI.py:805-806`); NULL year is its own bucket | **Yes, always** (every question lands in a bucket) |
| **BY PHASE** | `PyqSummaryCharts.jsx:43-47, 82` | `by_phase` (`EI.py:824-831`) | group key **`pyq_papers.exam_phase_id`** (`EI.py:808-810`); label = that row's `phase_name` | **No** when any verified paper has NULL `exam_phase_id` (skipped at `EI.py:809`) |
| **BY SUBJECT · HIGH-YIELD** | `PyqSummaryCharts.jsx:48-52, 83` | `by_subject` (`EI.py:833-843`) | each question counted **once**, under the subject of its first verified `tag_role='primary'` tag (`EI.py:782-786`), via `topics.subject_id`. Remainder goes to an explicit "Untagged" row (`EI.py:841-843`). | **Yes, by construction** |
| **BY DIFFICULTY** | `PyqSummaryCharts.jsx:53-57, 84` | `by_difficulty` (`EI.py:832`) | raw `pyq_questions.observed_difficulty`, NULL → `unknown` (`EI.py:811`). No normalisation, no source-type logic. | **Yes, always** |
| **Practice by paper** card pills | `PyqPaperPracticeCards.jsx:16-30` | `papers[]` (`EI.py:854-873`) | year = `pyq_papers.year`; phase = `exam_phases.phase_name`; subject = the **most frequent primary-tag subject among that paper's questions** (`EI.py:846, 851, 861`); `paper_code` = `pyq_papers.paper_code` (`EI.py:868`); set pill from `metadata.set_code` / `metadata.paper_set` (`EI.py:74-91`) | n/a |
| Card "N questions · M practice-ready" | `PyqPaperPracticeCards.jsx:33-36` | `question_count`, `practice_ready_count` (`EI.py:862-863`) | verified questions on that paper; ready count as for the tile | n/a |
| Card list membership | `PyqPaperPracticeCards.jsx:72` | `papers_out` filtered to `practice_enabled` (`EI.py:879-881`) | only papers with at least one ready row are listed | n/a |
| **Verified PYQ papers / Past papers (N)** | `ExamIntelligenceTab.jsx:470-472` | `data.pyq_papers.length` (`status.py:137`) | `verified_pyq_papers`: `trust_status='verified'`, **no** thematic/retired filter (`pyq_papers.py:91-105`) | n/a |
| Past-papers row title | `ExamIntelligenceTab.jsx:72-73` | `phase_name · year · paper_code` | `pyq_papers.py:132-141` | n/a |
| **Date n/a** | `ExamIntelligenceTab.jsx:76` | `p.paper_date \|\| "Date n/a"` | `pyq_papers.paper_date` (`pyq_papers.py:134`) | n/a |
| Header "… verified PYQ papers · … tagged questions" | `ExamIntelligenceTab.jsx:237-239` | `pyq_papers.length`, `difficulty_heatmap.verified_question_count` | the second number is **all** verified questions, tagged or not (`pyq_papers.py:323`) | n/a |
| Tile "Verified tagged questions" | `ExamIntelligenceTab.jsx:263-265` | same `verified_question_count` | same | n/a |
| Difficulty heatmap | `ExamIntelligenceTab.jsx:359-404` | `difficulty_heatmap.rows` | subject × normalised difficulty, primary tag only, first primary wins (`pyq_papers.py:238-246, 296-303`) | No: untagged questions are dropped (`pyq_papers.py:300-301`) |
| Browse "N verified questions" | `PyqExplorerSection.jsx:434` | `/pyqs` `total` (`EI.py:485`) | see section 4.6 | not comparable to the tiles |

---

## 4. Query and aggregation findings

### 4.1 "Verified papers 43" vs "Verified questions 402" vs "Practice-ready 402"

- The three numbers are defined in section 3. They come from three different tables or predicates.
- **Practice-ready can differ from verified questions in both directions (VERIFIED from the predicates):**
  - *Lower:* a verified question that has not been projected, whose projection is not `active`, whose bank row has expired, that is not an MCQ with options and a correct option, or whose bank row is not in `(verified, published, live)`. Projection is an explicit operator action (`backend/app/api/admin_mocks.py:494`), so every newly verified paper reads 0 practice-ready until it is synced.
  - *Higher:* the readiness count never joins back to `pyq_questions.reviewer_status`. It trusts `mock_question_bank` + an `active` projection on a verified paper (`pyq_practice.py:470-523`). A question demoted after projection still counts unless something also flipped its projection out of `active`. Whether that happens is **INFERRED** not to be guaranteed; SQL pack Q7b lists such rows.
- 402 = 402 for SEBI means every verified question is currently projected and snapshot-ready. That is a data coincidence, not an invariant.
- 43 papers for 402 questions is about 9 questions per "paper". Each `pyq_papers` row here is a subject fragment of a memory-based sitting, not a full paper (see 4.7).

### 4.2 BY PHASE renders 8 rows of repeated "Phase I / Phase II"

- **Root cause (VERIFIED):** the distribution is keyed on `exam_phase_id` (`EI.py:808-810`) and emitted one row per id (`EI.py:824-831`). `exam_phases` is per cycle: it carries `exam_cycle_id` and its uniqueness is `(exam_id, exam_cycle_id, phase_slug)` (`supabase/migrations/030_exam_registry_cycles_phases.sql:50-71`). An exam with four cycles and two phases has eight phase rows that share two names and two slugs. The existing comment at `EI.py:364-372` already documents that `phase_slug` is not unique within an exam.
- **INFERRED:** the eight SEBI rows are four cycles × two phases. SQL pack Q3a/Q3b confirm by id and by name.
- **Secondary defect (VERIFIED):** the React key is `phase_slug` (`PyqSummaryCharts.jsx:44`), so the eight bars carry duplicate keys. The Browse "Phase" dropdown is built from the same array (`PyqExplorerSection.jsx:331-339`) and shows the same eight duplicated options; all of them work, because the `/pyqs` filter matches every phase with that slug on the exam (`EI.py:374-387`).
- **Fix point:** `EI.py:808-810` and `824-831`. Group on `phase_slug` (fall back to the id when the slug is missing), add `phase_order` to the select at `EI.py:695` and sort on it. No frontend change is then needed. Rows are also unsorted today (dict insertion order).

### 4.3 Do the charts sum to the verified-question total?

| Chart | Sums to total? | Why |
|---|---|---|
| BY YEAR | Yes | every question's paper has a `year` bucket, NULL included (`EI.py:805-806`). A NULL year renders with the label "null" (`PyqSummaryCharts.jsx:42`). |
| BY PHASE | Not guaranteed | papers with NULL `exam_phase_id` are skipped (`EI.py:809`). `pyq_papers.exam_phase_id` is nullable (`032_pyq_question_intelligence.sql:24`). |
| BY SUBJECT | Yes | "Untagged" row absorbs the remainder (`EI.py:841-843`). |
| BY DIFFICULTY | Yes | NULL → `unknown` (`EI.py:811`). |

Leakage checks (all VERIFIED):
- **Unverified rows:** excluded. Papers `trust_status='verified'`, questions `reviewer_status='verified'`, tags `reviewer_status='verified'` (`EI.py:665, 715, 737`). `needs_correction` and `rejected` cannot appear.
- **Stimuli counted as questions:** no. Stimuli live in `pyq_stimuli` / `pyq_question_stimuli` (`223_pyq_section_stimulus_schema.sql:126, 213`); only `pyq_questions` rows are counted.
- **Multi-tagging:** does not inflate any chart. Subject assignment is one-per-question (`EI.py:785`).
- **Fixture exams:** cannot leak. Every read is scoped to the `exam_id` resolved from the slug (`EI.py:649, 664`).
- **Inactive exams:** the slug lookup does not filter `is_active` (`EI.py:649`; `status.py:36-44` passes `allow_inactive=True`). A retired exam's page still renders by direct URL.

### 4.4 BY SUBJECT

- Counted **once per question**, not once per tag (`EI.py:782-786`).
- Source of subject is the **topic of the primary tag** (`pyq_question_topic_tags.tag_role='primary'` → `topics.subject_id`), not the paper and not `pyq_questions.section_id`.
- Secondary, trap and other roles are read (`EI.py:735-737` has no role filter) but ignored at `EI.py:783`.
- A question with two verified primary tags in different subjects is assigned to whichever tag has the lower `id` (ordering at `EI.py:738`). This differs from the locked contract in `AGENTS.md` ("questions with ≥2 primary tags to different topics are excluded from all frequency counts"), which `verified_pyq_topic_counts` follows (`coverage.py:253-254, 344-349`). The two surfaces can therefore disagree on such questions. SQL pack Q4c counts them.
- "· HIGH-YIELD" in the block title (`PyqSummaryCharts.jsx:83`) has no backing logic. The rows are plain counts in dict order, unsorted; `exam_topic_coverage.is_high_yield` is not read by this endpoint.
- The **paper card's** subject pill is different: it is the modal primary-tag subject of the paper's questions (`EI.py:846`), so a mixed fragment is labelled with whichever subject has the most tagged questions, and an untagged paper has no subject pill.

### 4.5 BY DIFFICULTY

- Source column: `pyq_questions.observed_difficulty` (`EI.py:713, 811`), free text with no CHECK (`032_pyq_question_intelligence.sql:54`).
- **The memory-based cap is not enforced anywhere in code (VERIFIED by absence).** `memory_based` appears in the backend only inside two allowed-value tuples (`backend/app/api/admin_exam_intel_cms.py:1028, 4154`). The writers validate only membership in `(easy, medium, hard)`: `admin_exam_intel_cms.py:2001, 2070, 2151` and `backend/app/exam_intelligence/pyq_bulk_import.py:283-302`. None reads the paper's `source_type`. The projection RPC copies the value through unchanged (`239_pyq_projection_null_separator_fix.sql:465-466`; `270_pyq_projection_microtopic_fidelity.sql:523-524`). No document under `docs/`, `AGENTS.md` or `scripts/` mentions the cap either.
- **Origin of any `hard` row:** an operator-typed or imported value on a `pyq_questions` row. The code cannot distinguish a legitimate `hard` on an official paper from one on a memory-based paper. SQL pack Q5 gives difficulty × `source_type`.
- The importer's own docstring says the regulatory corpus is "100% NULL" on this column (`pyq_bulk_import.py:286-287`). If that still holds, BY DIFFICULTY for SEBI is a single "Unknown" bar. **INFERRED**; Q5 settles it.
- This chart and the heatmap in the Competition section can disagree: the heatmap normalises legacy aliases such as `medium_high` (`pyq_papers.py:52-84`) while the summary uses the raw string (`EI.py:811`), so a legacy value becomes its own unlabeled bar here.

### 4.6 `/pyqs` (Browse) does not agree with `/pyq-summary`

All VERIFIED.

| # | Divergence | `/pyqs` | `/pyq-summary` |
|---|---|---|---|
| a | Paper set | all verified papers (`EI.py:350-355`) | verified minus thematic/retired (`EI.py:678`) |
| b | Subject filter | any verified tag of **any role** in the subject (`EI.py:446-449, 475`) | primary tag only (`EI.py:783`) |
| c | Difficulty = Unknown | `.eq("observed_difficulty", "unknown")` (`EI.py:426`) never matches NULL | NULL counted as `unknown` (`EI.py:811`) |
| d | Subject pill | primary tag, else **first tag of any role** (`EI.py:573-575`) | primary only |
| e | Paper read | single `.limit(2000)` (`EI.py:355`) | range-paginated (`EI.py:660-671`) |

Consequences: selecting a subject in Browse can return a different count from the bar for the same subject; selecting "Unknown" returns zero rows while the chart shows a non-zero bar.

Two further defects in the same handler:
- `topic_names` drops entries that fail to resolve (`EI.py:567-571`) while `topic_tags` keeps them (`EI.py:603`), and the frontend pairs the two arrays by index (`PyqExplorerSection.jsx:46-48, 213-217`). One unresolved topic shifts every later name onto the wrong topic id, in both the pills and the Topic filter options.
- `source_type` is returned to learners (`EI.py:590`) although the docstring of the sibling endpoint says it is intentionally not surfaced (`EI.py:633`). It is not rendered, only present in the payload.

### 4.7 "Date n/a", the card label, and what a "paper" is

- **Date n/a** reads `pyq_papers.paper_date` (`ExamIntelligenceTab.jsx:76` ← `pyq_papers.py:134`). The column exists: `paper_date date`, nullable (`032_pyq_question_intelligence.sql:26`). It is written by the admin paper create/patch endpoints (`admin_exam_intel_cms.py:1133, 1164`) and the onboarding RPC path (`:1398`). Nothing derives it from `exam_cycles.exam_start` / `exam_end` (`030_exam_registry_cycles_phases.sql:41-42`), which is the only other date in the model. For memory-based papers the exact sitting date is often unknown, so the fallback string will show on most rows. `paper_date` is part of the uniqueness key `(exam_id, exam_phase_id, year, paper_date, shift, paper_code)` (`032:40-42`), so back-filling it changes paper identity and needs care.
- **Card label parts:** see section 3. Year, phase and code are operator-typed paper fields; subject is derived from tags.
- **Full paper or fragment:** a card is one `pyq_papers` row. Nothing in the aspirant path knows whether that row is a complete paper. For SEBI the label shape `<year> · PHASE · SUBJECT · paper_code` and the 43 : 402 ratio indicate one row per subject per sitting. **INFERRED**; SQL pack Q6 lists per-paper counts.
- **`expected_question_count` is not a column.** It is a key inside `pyq_papers.metadata` (jsonb), written by the admin Add-Paper modal (`frontend/src/pages/admin/exam-workspace/pyq-workbench/AddPyqPaperModal.jsx:207`) and read only by the admin workspace (`admin_exam_intel_cms.py:1707`; `PyqWorkbenchPanel.jsx:641`). **No aspirant endpoint consults it (VERIFIED).** `/pyq-summary` already selects `metadata` (`EI.py:663`), so the value is in hand there but unused.
- **The Past-papers list is truncated to 12 rows** (`ExamIntelligenceTab.jsx:479`) while its heading shows the full count. With 43 papers, 31 are never listed and there is no "show more".

---

## 5. Practice handoff

- **Trigger:** the card button calls `startPaperPractice(paper_id)` (`PyqPaperPracticeCards.jsx:42` → `PyqExplorerSection.jsx:274-322`), which POSTs `{mode:"paper", target_id, exam_id}` to `/api/study/mocks/practice/start` and navigates to `/app/study/mocks/attempts/:attempt_id`. A return link back to `#pyq-explorer` is stored client-side (`PyqExplorerSection.jsx:308-311`).
- **Where questions come from: `mock_question_bank`, not `pyq_questions`** (`pyq_practice.py:360-382`). Filter: `pyq_paper_id = target`, non-null `pyq_question_id`, status in `(verified, published, live)`, unexpired, then narrowed to `active` projections (`pyq_practice.py:400-401`). `pyq_questions` is read only for printed order (`display_order`, `question_number`, `source_question_ref`; `pyq_practice.py:414-428`).
- **No extra route or schema:** the attempt is created through `start_attempt_from_blueprint` (`pyq_practice.py:833-848`) and served by the ordinary mock attempt routes. Practice is untimed, +1 / 0 marking, no negative marking (`pyq_practice.py:55-57, 716-723`), with a 24-hour abandonment TTL (`pyq_practice.py:52, 830`).
- **Stimuli render (VERIFIED):** the projected passage is loaded from `mock_question_stimuli` (`backend/app/study_os/generated_mock_attempt.py:157-163`), frozen into the snapshot (`backend/app/study_os/mock_engine.py:315-324`) and rendered by `QuestionStimuli` (`frontend/src/pages/study/mocks/MockAttemptShell.jsx:653`).
- **Recall provenance is not shown (VERIFIED).** The snapshot freezes `pyq_year`, `pyq_question_id`, `pyq_paper_id` and `source_kind` (`mock_engine.py:302-308`), but the attempt, review and result screens render none of them; a search of `MockAttemptShell.jsx`, `MockReview.jsx` and `MockResult.jsx` for `pyq_year`, `source_type`, `provenance`, "memory" and "recall" finds only the back-link comment. The page itself also hides `source_type` by design (`EI.py:588-590, 633`). A learner is never told that a paper is reconstructed from memory.
- **Paper practice silently truncates at 100 questions.** The frontend sends no `limit`; the body default is 100 and the hard maximum is 200 (`mock_engine.py:80`; `pyq_practice.py:53-54, 432, 774`). A card can advertise more practice-ready questions than the attempt will contain. Not a SEBI issue at about 9 per paper; it is one for any exam with papers above 100.
- **What is recorded:** responses and the attempt are ordinary `mock_attempts` / `mock_attempt_responses` rows. On submit the mock engine queues the analytics job and then hands off to the mastery writer when the mastery flag is not off (`mock_engine.py:1270-1272, 2084-2100`). **INFERRED** that practice attempts take the same path; no branch on `template_snapshot.practice` was found in `mastery_writer.py`, but the submit path was not traced line by line.

### Existing subject-wise and topic-wise entry points (reusable)

| Entry point | Where | Notes |
|---|---|---|
| Topic practice, any exam | POST `/api/study/mocks/practice/start` with `mode:"topic"`, `target_id=<topic or microtopic id>`, `exam_id` required (`mock_engine.py:76-108`; `pyq_practice.py:770-771`) | Same endpoint the page already calls. Not bound to the user's target exam. Newest year first, capped (`pyq_practice.py:429-431`). Adds authored rows for keyed regulatory exams (`pyq_practice.py:403-410`). |
| Section practice | same endpoint, `mode:"section"`, `target_id=<exam_phase_sections.id>` (`pyq_practice.py:63-67`) | Printed order. |
| Subject Practice Hub | `/app/study/subjects` (`appRoutes.jsx:150`, `frontend/src/pages/study/Subjects.jsx:59, 82`) → POST `/api/study/subjects/{subject_id}/practice/start` (`backend/app/api/subject_practice.py:71`) | Bound to the **user's target exam** resolved server-side (`subject_practice.py:80, 92`) and to locked coverage (`:252-255`). Cannot be pointed at an arbitrary exam page. |
| Planner task launch | POST `/api/study/tasks/{id}/launch-pyq-practice` (`backend/app/api/pyq_practice_launch.py:56`) | Task-bound; not reusable from the exam page. |
| Topic tree with counts | GET `/api/study/subjects/{subject_id}/topics?exam_id=` (`backend/app/api/study_os.py:1274-1298`; `backend/app/study_os/subjects.py:337-478`) | Returns topic → microtopic tree with `evidence_count` (primary-only PYQ count), `coverage.exam_priority_score`, `is_high_yield`. Accepts an explicit `exam_id`. |
| Topic practice availability | `practiceable_topic_ids(sb, exam_id, topic_ids)` (`pyq_practice.py:527-622`) | Helper, already used by the subjects list (`subjects.py:252`). Not exposed per exam slug. |

---

## 6. Adjacent flow: admin feeders and staleness

| Admin action | Endpoint | Effect on the aspirant page |
|---|---|---|
| Create / edit paper (year, phase, `paper_date`, `paper_code`, metadata) | POST / PATCH `/api/admin/exam-intelligence-cms/pyq-papers` (`admin_exam_intel_cms.py:1133, 1164`) | card pills, Past-papers rows, year and phase buckets |
| Review paper (`pending → verified` etc.) | POST `…/pyq-papers/{id}/review` (`:1538`) → RPC `review_pyq_paper` (`:1620`; latest body in `271_review_pyq_paper_question_count_gate.sql`) | paper enters or leaves every count |
| Bulk import questions | POST `…/pyq-papers/{id}/bulk-import/commit` (`:1922`) | question rows, `observed_difficulty` |
| Create / edit question, options | `:2052, 2129, 2207, 2235` | counts, difficulty, Browse content |
| Stimuli and links | `:2347-2583` | passage shown in practice after re-projection |
| Topic tags | POST / PATCH / DELETE `…/pyq-question-topic-tags` (`:4388, 4422, 4453`) | BY SUBJECT, card subject pill, heatmap, topic counts |
| Projection sync | POST `/api/admin/mocks/pyq-papers/{id}/projection/sync` (`backend/app/api/admin_mocks.py:494`, publisher role) | Practice-ready tile, card list membership, practice pool |

**Staleness (VERIFIED):**
- `/pyq-summary` and `/pyqs` have **no server cache**; each request re-reads the tables. An admin change is visible on the learner's next page load.
- The exam-row lookup used by the summary endpoint is cached in-process for 10 minutes (`backend/app/exam_intelligence/lookup.py:99`). That affects exam identity (name, `is_active`), not counts.
- Mission Control caches `exam_intelligence_status` for 5 minutes (`backend/app/study_os/mission_control.py:61-62, 96`).
- The frontend only de-duplicates in-flight GETs (`frontend/src/lib/api.js:119-122`); it does not cache settled responses. The page does not refetch while open.
- **The one real lag is operational:** verification and projection are separate actions. Between review and projection sync, a paper is counted under Verified papers / Verified questions but contributes 0 to Practice-ready and has **no card at all** (`EI.py:879-881`).

Admin counterpart surface: `/admin/exam-intelligence/exams/:exam_id` (`frontend/src/routes/adminRoutes.jsx:107`) and the paper workspace at `/admin/exam-intelligence/pyq-papers/:id/workspace` (`:109`). The admin side was mapped to its endpoints only; its components were not read.

---

## 7. Defects, ranked

Severity is from the aspirant's point of view. No fix was made.

### P0

None found. No unverified content reaches the page, and no count crosses exams.

### P1

| ID | Defect | Root cause | Location |
|---|---|---|---|
| D1 | BY PHASE shows one bar per cycle-specific phase row (8 repeated "Phase I / Phase II"); the Browse Phase dropdown repeats the same options; duplicate React keys | grouped on `exam_phase_id`; `exam_phases` is per cycle | `EI.py:808-810, 824-831`; `PyqSummaryCharts.jsx:44`; `PyqExplorerSection.jsx:331-339` |
| D2 | A "paper" card is a subject fragment presented as a paper; a 9-question fragment and a 100-question full paper look the same | no completeness notion on the aspirant path; `metadata.expected_question_count` is never read | `EI.py:854-873`; `PyqPaperPracticeCards.jsx:9-57` |
| D3 | Memory-based medium cap is not enforced; any `hard` on a memory-based paper is charted as-is | no writer or reader checks `source_type` against difficulty | `admin_exam_intel_cms.py:2001, 2070, 2151`; `pyq_bulk_import.py:283-302`; `EI.py:811` |
| D4 | Recall provenance is hidden everywhere: page, practice attempt, review. Memory-based content is labelled "Verified PYQ papers" | `source_type` deliberately withheld; snapshot provenance not rendered | `EI.py:588-590, 633`; `ExamIntelligenceTab.jsx:470`; `MockAttemptShell.jsx` |
| D5 | Browse "Unknown" difficulty returns 0 rows while the chart shows an Unknown bar | filter compares to the literal string, not NULL | `EI.py:426` vs `EI.py:811` |
| D6 | Browse Subject filter count differs from the BY SUBJECT bar | filter uses any tag role; chart uses primary only | `EI.py:446-449, 475` vs `EI.py:783` |
| D7 | Learner surface shows internal state, against the frontend governance rule in `CLAUDE.md` (no tagging coverage, no untagged counts): an "Untagged" bar, a "Practice-ready" tile, "N practice-ready" per card, "Unknown" difficulty | internal buckets returned and rendered as-is | `EI.py:841-843`; `PyqSummaryCharts.jsx:50, 73-76`; `PyqPaperPracticeCards.jsx:34-36` |
| D8 | Paper practice truncates to the first 100 questions with no notice | client sends no `limit`; default 100, max 200 | `PyqExplorerSection.jsx:282-286`; `mock_engine.py:80`; `pyq_practice.py:432` |
| D9 | A verified paper that has not been projected has no card and no explanation; totals still count it | card list filtered to `practice_enabled` | `EI.py:879-881` |

### P2

| ID | Defect | Location |
|---|---|---|
| D10 | "· HIGH-YIELD" title has no backing logic; BY SUBJECT rows unsorted | `PyqSummaryCharts.jsx:83`; `EI.py:833-836` |
| D11 | Three paper counts on one page from three definitions: tab header and Past-papers heading (all verified), tile (minus thematic/retired), cards (practiceable only) | `pyq_papers.py:91-105`; `EI.py:678, 879` |
| D12 | "tagged questions" / "Verified tagged questions" labels show all verified questions, tagged or not | `ExamIntelligenceTab.jsx:239, 263`; `pyq_papers.py:323` |
| D13 | Past-papers list cut to 12 with no affordance while heading shows the full count | `ExamIntelligenceTab.jsx:479` |
| D14 | "Date n/a" on every row lacking `paper_date`; no fallback to year or cycle window | `ExamIntelligenceTab.jsx:76` |
| D15 | BY SUBJECT assigns a multi-primary question to the lowest-id tag instead of excluding it, unlike the locked primary-only contract | `EI.py:782-786` vs `coverage.py:344-349` |
| D16 | `topic_names` / `topic_tags` index misalignment when a topic fails to resolve | `EI.py:567-571, 603`; `PyqExplorerSection.jsx:46-48, 213-217` |
| D17 | BY PHASE omits questions on papers with NULL phase, so it can sum below the total with no indication | `EI.py:809` |
| D18 | BY DIFFICULTY uses raw strings; heatmap normalises aliases; the two can disagree | `EI.py:811` vs `pyq_papers.py:52-84` |
| D19 | NULL year renders as the label "null" | `PyqSummaryCharts.jsx:42` |
| D20 | Practice-ready can exceed verified questions: readiness never rechecks `pyq_questions.reviewer_status` | `pyq_practice.py:470-523` |
| D21 | `/pyqs` paper read uses a single `.limit(2000)` instead of pagination; `/pyqs` ignores the thematic/retired exclusion | `EI.py:350-355` |
| D22 | `source_type` present in the learner `/pyqs` payload though documented as not surfaced | `EI.py:590` |
| D23 | Topic filter options are built by paging the whole `/pyqs` result client-side (up to 50 requests of 100) and each page re-reads every verified question server-side | `PyqExplorerSection.jsx:194-234`; `EI.py:429-433` |
| D24 | Inactive exams render by direct URL | `EI.py:649`; `status.py:36-44` |

---

## 8. Redesign feasibility: subject-first IA

Target: Subject tabs → topic list (count, weightage, years-appeared strip, "Practice topic") → filter chips (year / phase / difficulty) → secondary "Full papers" tab only for papers meeting `expected_question_count`.

IA rule check: tabs inside the existing `#pyq-explorer` section are an embedded component, not a top-level destination (`AGENTS.md:67`). The surface count does not change.

| Element | Data in DB? | Endpoint today? | Gap |
|---|---|---|---|
| Subject tabs | Yes: primary tag → `topics.subject_id` → `subjects.name` | Yes: `by_subject[]` in `/pyq-summary` (`EI.py:833-836`) | none; drop the "Untagged" row from the tab list |
| Topic list with count | Yes | Partly: `topics[]` with `verified_pyq_count` in the summary endpoint (`status.py:140-148`), limited to locked coverage; full tree via `/api/study/subjects/{id}/topics?exam_id=` (`study_os.py:1274`) | usable as-is for a first cut; counts follow the primary-only, ambiguity-excluded contract |
| Weightage | Derivable: topic count ÷ subject count; or `exam_topic_coverage.coverage_priority` already in the tree (`subjects.py:444`) | Not as a percentage | computed client-side from counts, or one field added server-side. **Decision needed:** observed share vs curated priority |
| Years-appeared strip | Yes: tag → question → `pyq_papers.year` | **No.** No endpoint returns topic × year | **new aggregation needed**; all rows are already loaded in `get_exam_pyq_summary` (`EI.py:707-786`), so this is a new grouping over data in hand, not a new table read |
| "Practice topic" button | Yes | Yes: POST `/api/study/mocks/practice/start` `mode:"topic"` + `exam_id` (`mock_engine.py:89`) | none for launch. Per-topic availability needs `practiceable_topic_ids` (`pyq_practice.py:527`) exposed for the exam, otherwise buttons 409 on empty pools |
| Filter chips: year / phase / difficulty on the **list** | Yes | Yes: `/pyqs` accepts all three plus `topic_id` / `subject_id` (`EI.py:306-310`) | D5 and D6 must be fixed first or chips will contradict the counts |
| Filter chips applied to the **practice set** | Partly: `mock_question_bank` has `pyq_year` and `difficulty`; phase only through `pyq_paper_id` | **No.** `start_pyq_practice` takes mode + target only (`pyq_practice.py:733-745`) | new optional filters on the launcher and on `StartPracticeBody`. Larger change; can be deferred by making chips filter the list only |
| "Full papers" tab gated on `expected_question_count` | Depends on data: the key lives in `pyq_papers.metadata` and is optional | `metadata` already selected (`EI.py:663`), value unused | compare `question_count` to `metadata.expected_question_count` in `papers_out`. **Blocked on data** if the key is unpopulated for regulatory papers (SQL pack Q6) |
| Phase chip values | Yes | Yes after D1 | D1 fix is a prerequisite |

### Minimal change set (findings only)

Backend, all inside `get_exam_pyq_summary` unless noted:
1. Group `by_phase` on `phase_slug` with `phase_order` (D1).
2. Add a `by_topic[]` block: `{topic_id, topic_name, subject_id, questions, years[]}` from rows already loaded; primary-only with the ambiguity exclusion, to match `verified_pyq_topic_counts`.
3. Add `practice_enabled` per topic via `practiceable_topic_ids`.
4. Add `expected_question_count` and an `is_full_paper` flag to `papers_out`.
5. In `list_exam_pyqs`: make `difficulty=unknown` match NULL (D5) and make the subject filter primary-only (D6).
6. Optional, later: year / phase / difficulty filters on `start_pyq_practice`.

Frontend, all inside `frontend/src/features/exams/`:
1. `PyqExplorerSection.jsx`: replace the "Practice by paper" primary block with subject tabs + topic list; reuse the existing `startPaperPractice` flow with `mode:"topic"`.
2. `PyqSummaryCharts.jsx`: keep tiles and year/phase bars; drop or relabel the internal-state items (D7).
3. `PyqPaperPracticeCards.jsx`: becomes the "Full papers" tab, filtered on `is_full_paper`.
4. Existing tests to update: `PyqExplorerSection.hub.test.jsx`, `backend/tests/exam_intelligence/test_pyq_summary.py`.

No migration is required for any item above. No new route and no new sidebar entry.

---

## 9. Blast radius

A later fix in each place touches these consumers.

| Changed thing | Other consumers |
|---|---|
| `get_exam_pyq_summary` (`EI.py:621`) | only `PyqExplorerSection` → `PyqSummaryCharts`, `PyqPaperPracticeCards`. Tests: `backend/tests/exam_intelligence/test_pyq_summary.py`, `PyqExplorerSection.hub.test.jsx` |
| `list_exam_pyqs` (`EI.py:303`) | `PyqExplorerSection` only. Regression tests exist for the topic/subject and phase filters under `backend/tests` |
| `exam_intelligence_summary` (`status.py:110`) | `ExamIntelligenceTab` (aspirant) |
| `exam_intelligence_status` (`status.py:63`) | Mission Control (`mission_control.py:96-100, 369`) |
| `verified_pyq_papers`, `difficulty_heatmap` (`pyq_papers.py`) | `status.py:137-138` only |
| `verified_pyq_topic_counts` (`coverage.py:245`) | planner (`backend/app/study_os/planner.py:1714`), plan impact (`plan_impact.py:192`), subjects tree (`subjects.py:422`), `study_os.py:1355`, status (`status.py:93, 132`). **Do not change its contract for this work.** |
| `practice_ready_counts_by_paper`, `is_paper_practiceable` (`pyq_practice.py:446, 899`) | `EI.py:678, 790` only |
| `practiceable_topic_ids` (`pyq_practice.py:527`) | Study OS subjects list (`subjects.py:252`) |
| `start_pyq_practice` / `select_practice_rows` (`pyq_practice.py:733, 347`) | `/study/mocks/practice/start` (`mock_engine.py:100`), Subject Practice Hub (`subject_practice.py:257`), planner launch (`pyq_practice_launch.py:74`), English drills page (`frontend/src/features/study/english-drills/EnglishDrills.jsx`) |
| `ExamDetail.jsx` | mounted only at `/app/exam-intelligence/exams/:slug` (`appRoutes.jsx:95`); `/app/eligibility/exams/:slug` goes through `ExamDetailRedirect` (`appRoutes.jsx:83`); linked from `ExamIntelligenceCatalogue.jsx:63` |
| Admin workspace | reads the same tables through `admin_exam_intel_cms.py` and `admin_exam_intelligence.py`, not through any aspirant endpoint; unaffected by aspirant-endpoint fixes. The files `ExamIntelligence.jsx`, `ExamActionConsole.jsx`, `ConsoleWorkQueue.jsx` are design-locked (`CLAUDE.md`) and none of the changes in section 8 touch them |

---

## 10. Open questions for John

1. **Difficulty cap.** The "memory-based papers cap at medium" rubric is not written anywhere in this repo. Should it be enforced at write time (reject `hard` when the paper's `source_type='memory_based'`), at read time (clamp on display), or in `ccp-reg-corpus-data` only? Until decided, D3 has no fix point.
2. **Recall disclosure.** Is hiding `source_type` from learners still the intended product decision now that regulatory papers are memory-based? If a disclosure is wanted, the snapshot already carries what the attempt screen needs.
3. **What is a "paper" for regulatory exams?** One row per subject per sitting, or one row per sitting with sections? This decides whether "Full papers" can ever have entries for SEBI / PFRDA / IFSCA.
4. **`expected_question_count`.** Is it populated for regulatory papers (Q6)? If not, who fills it, and is a fragment's expected count the fragment size or the full sitting size?
5. **Weightage definition.** Observed share of verified PYQs, or the curated `coverage_priority`?
6. **`paper_date`.** Should memory-based papers carry a real sitting date, or should the UI stop showing a date line when it is NULL? It is part of the paper uniqueness key.
7. **Phase label.** After grouping by slug, which `phase_name` wins when cycles spell it differently (Q3b shows the variants)?
8. **Untagged questions.** Show them nowhere, or under a neutral "Other" group? The governance rule forbids the current "Untagged" label.
9. **Filters on practice.** Is "practise this topic, 2022 onward, Phase II only" in scope, or do chips filter the reading list only?
10. **Graph staleness.** `graphify-out` is built from `3af5946f`. Regenerate before the fix PR?
