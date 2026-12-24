# INV-EXAMDATA-01 — Vacancy, cutoff and exam-date data per exam

Read-only investigation. Nothing was run against the database. The companion census SQL is
`workbench/sql/INV-EXAMDATA-01_census.sql`. It is for the operator to run.

- Branch `inv/INV-EXAMDATA-01`, cut from origin/main `55eadb716f8129dbfde71df67c5a05af3581b8a4`.
- Every path:line is relative to the repo root at that head.
- Markers:
  - **V** (VERIFIED) means read in code.
  - **I** (INFERRED) means not read in code.
- Migrations are cited as `NNN:line`, short for `app/supabase/migrations/NNN_*.sql`.
- Backend paths are relative to `app/backend/app/`. Frontend paths are relative to `app/frontend/src/`.

## 1. Summary

1. **Where the data lives.** Cutoffs and vacancies live in `exam_competition_metrics` (055), with one row per (cycle, phase, stream). Exam dates live on `exam_cycles` (030, 261) and `exam_phases` (165). All three exist, so preflight check P2 passes. Two more vacancy stores also exist: `exam_cycle_streams.vacancy_count` (242:71) and `recruitments.total_vacancies` / `vacancies` / `vacancy_reservations` (002:35-37, 011:202).
2. **Learner gate for competition data (V).** A row is shown only if `reviewer_status IN ('reviewed','locked')` and it is the current published row (`metric_kind IS NULL OR is_current_published`).
   - Code: `exam_intelligence/competition.py:46,135,204-218` and `study_os/competition_context.py:21,81-89`.
   - The readers use the service-role client (`api/exam_intelligence.py:153`), so this code gate decides visibility, not RLS.
3. **Learner gate for dates (V).** Cycles must be `exam_cycles.reviewer_status='verified'` (261:96-101, applied in every Study OS reader). `exam_phases` has **no** trust gate: RLS is `true` (035:84-86), the phase readers apply no filter, and phase edits do not demote the parent cycle.
4. **Repo-side record.** Competition packs exist for **upsc-cse only**: 2023 and 2024 have cutoffs and vacancy totals, 2025 has cutoffs only. Pack state is gitignored, so whether any of it was committed or published is **unknown** from the repo. For the core 7, the 10-cycle source list (226 rows) exists but has not been turned into packs.
5. **Learner surfaces.**
   - Cutoffs and vacancy history: only the Exam Detail Intelligence tab shows them.
   - Countdowns: these come from `resolve_exam_target_window`.
   - Current vacancies and apply windows: these come from `recruitments`, not from exam data.
   - No mock "score vs cutoff" exists.
6. **Fail-open defects found (V).**
   - The Today ranking reads fields the API never sends, so closed recruitments are ranked as open.
   - "Apply window open" is shown when the close date is null.
   - The mission-control milestone nudge does not exclude cancelled cycles.
   - Mission-control competition context picks the most recently reviewed cycle, whatever the target cycle is.
   - Competition charts take their cycle labels from unverified cycles.

## 2. Q1 — Storage map

### Preflight

- **P1.** The tree was clean. HEAD equals origin/main `55eadb7`, fetched at start.
- **P2.** All three tables exist:

  | Table | Created / altered in |
  |---|---|
  | `exam_competition_metrics` | 055:8-40; 149:129,290-298; 216:112-120; 319:38-41; 321:55-57 |
  | `exam_cycles` | 030:31-48; 210:43; 261:52-78 |
  | `exam_phases` | 030:50-67; 165:10-12; 210:22-36; 242:89-114 |

- **P3.** Second stores were found. They are listed under "Other stores" below. None is a stop condition.

### VACANCY

| Item | Detail |
|---|---|
| Table | `exam_competition_metrics`, rows with `metric_kind='cycle_summary'` and `exam_phase_id IS NULL` (216:139). **V** |
| Columns | `vacancy_total int CHECK >=0` (055:14).<br>`vacancy_by_category jsonb {}` (055:15), keyed by `reservation_categories.code` (216:55-81).<br>`breakdown_complete bool` (216:120).<br>`applicant_count` (055:16; superseded by `exam_candidate_counts`, 219:65).<br>`selection_ratio` (deprecated, 216:140).<br>`competition_pressure_score 0-100` (055:22).<br>`metadata.vacancy_basis` (written by pack commit, 328:155-159). **V** |
| Keys | `exam_id` (NOT NULL), `exam_cycle_id`, `stream_id` (319:39; NULL means exam-wide). Scope triggers `trg_ecm_check_scope` (216:146-178) and `trg_ecm_check_stream` (319:71-89). **V** |
| Shape | One total per cycle × stream. Category counts are optional and can be partial (`breakdown_complete`). There is no per-post vacancy here. **V** |
| Trust columns | `reviewer_status` draft/pending_review/reviewed/locked/rejected (055:31-32).<br>`is_current_published` and `superseded_at` / `supersedes_id` / `version_no` (216:116-119).<br>`source_basis` (055:26) and `source_kind` (149:129).<br>`source_document_id` and `source_page` (149:290-292).<br>`pack_import_id` (321:55).<br>Evidence rows live in `exam_competition_metric_evidence`. **V** |
| Writers | CMS create and update: `POST`/`PATCH /admin/exam-intelligence-cms/exam-competition-metrics` (`api/admin_exam_intel_cms.py:3245,3281`).<br>Review: `PATCH /admin/exam-intelligence/competition-metrics/{id}/review` (`api/admin_exam_intelligence.py:1458`), which calls `cms_review_competition_metric` (319:169).<br>Pack pipeline: `api/admin_exam_intel_competition_packs.py:71-121`, then `competition_packs/importer.py:530` `commit` (RPC `commit_competition_pack` 328:24, which writes **draft v1** only), then `importer.py:573` `review` (submit → pending_review, publish → reviewed).<br>Publishing sets `is_current_published=true` and supersedes the prior row (319:336-360).<br>Nothing in the tooling promotes to `locked`. **V**<br>CLI: `scripts/comp_pack.ps1`, `scripts/comp_pack_batch.py`. **V** (agent read) |
| Learner readers | `competition_series` / `vacancy_series` (`exam_intelligence/competition.py:221,495`), reached through `GET /api/exam-intelligence/exams/{slug}` (`api/exam_intelligence.py:145`, `exam_intelligence/status.py:245-247`).<br>`competition_context` (`study_os/competition_context.py:144`), reached through mission-control (`study_os/mission_control.py:190,512`). **V** |

### CUTOFF

| Item | Detail |
|---|---|
| Table | `exam_competition_metrics`, rows with `metric_kind='phase_cutoff'` and `exam_phase_id` required (216:139). **V** |
| Columns | `cutoff_by_category jsonb`, shaped `{code: {marks, max_marks?, sections?, qualifying_only?}}` (319:64-65; key whitelist enforced in the FastAPI write path).<br>`score_basis` raw\|normalised (319:41,50-52).<br>`difficulty_assessment` (216:114).<br>Legacy `cutoff_trend` (deprecated, 216:142).<br>`metadata.cutoffs_status` / `cutoffs_status_note` / `cutoffs_not_published_phases` (328:155-159; model `competition_packs/models.py:91`). **V** |
| Keys | exam × cycle × phase × stream × category (category is the jsonb key). Unique current-published row per scope (319:101-104). **V** |
| Shape | Marks per phase per category, raw or normalised. Optional section marks. No percentile or rank. |
| Trust / writers / readers | Same as VACANCY. `cutoff_series` is at `competition.py:391`. Review needs primary evidence per category (319:254-314). **V** |

### EXAM DATE

| Item | Detail |
|---|---|
| Cycle dates | `exam_cycles`: `notification_date`, `application_start`, `application_end`, `exam_start`, `exam_end` (all `date`, 030:38-42).<br>`status` CHECK expected/open/active/closed/completed/cancelled (030:36-37).<br>`year`, `cycle_name`, unique (exam_id, year, cycle_name) (030:33-47).<br>`planner_activation_enabled` (210:43).<br>`reviewer_status` draft/reviewed/verified (261:52-64). Rows that existed before 261 were grandfathered to `verified` (261:56). **V** |
| Phase dates | `exam_phases.phase_start` / `phase_end` (`date`, 165:10-12).<br>`status` expected/active/completed/cancelled (030:62-63).<br>`stream_id` (242:89).<br>Template phases have `exam_cycle_id NULL`.<br>`metadata.phase_window` holds free text. The backfill (165:16-45) flags unparsable values with `phase_window_needs_review`. **V** |
| Shape | A cycle holds single dates plus an application window. A phase holds a start/end window. There is **no tentative flag**: "tentative" appears only in `exam_cycles.metadata.source_note` text (`workbench/cycles/CYC-DATA-3_report.md:36`) and in `organizations.calendar_status` (167:22-23). **V** |
| Trust | Cycles: RLS verified-or-admin (261:94-101). A material-edit trigger demotes on date edits (261:113-138). Promotion goes through `review_exam_cycle` (325:39).<br>Phases: **none** (RLS `true`, 035:84-86; no `reviewer_status` column). **V** |
| Writers | `api/admin_exam_intel_cms.py`: `create_cycle` (513), `update_cycle` (544, demotes), `review_cycle` (608), `create_phase` (750), `update_phase` (773, **no demotion**), `promote_template_to_cycle` (808).<br>`exam_intelligence/registry_action_service.py`: `apply_cycle_date_update` (~120, demotes) and `apply_phase_date_update` (160, **no demotion**).<br>Cycle bulk import: `api/admin_exam_cycle_bulk_import.py:49` → `exam_intelligence/cycle_bulk_import.py`. It writes notification and phase dates, derives `exam_start`/`exam_end` from the phases, never writes the application window, and commits to reviewed then verifies (CLI `scripts/cycles_bulk_import.py`).<br>Eligibility pack verify promotes the cycle (`exam_eligibility/packs/importer.py:695-707`). **V** (agent read; spot-checked) |
| Learner readers | `study_os/exam_target_window.py:9` `resolve_exam_target_window`: verified cycles (:22-28), phases unfiltered (:49-53), `_pick_cycle` (:162-196).<br>`study_os/plan_timeline.py:139-170`: verified, `exam_start>=today`, falling back to the latest verified.<br>`study_os/mission_control.py:157` `_cached_upcoming_cycles` and `:387` `_days_remaining_for_exam`: verified, `exam_start>=today`, **no cancelled filter**.<br>`study_os/planner.py:92,215`.<br>`api/study_os.py:212`.<br>Eligibility: `exam_eligibility/cycle_selection.py:28-63`, `evaluator.py:1120-1209`.<br>`exam_intelligence/competition.py:76-88` `_load_cycles`: **no verified filter**; used for labels. **V** |

### Other stores (P3, all **V**)

| Store | What | Learner gate | Surfaced? |
|---|---|---|---|
| `recruitments` (002:35) | `notification_date`, `apply_start_date`, `apply_end_date`, `total_vacancies`, `year`. `exam_id` FK added at 049:80. | `publish_status='published'` (194:31-35, `api/canonical.py:185,376`). No reviewer_status. | Yes: Exam Detail header, Eligible recruitments, Tracker, Today |
| `vacancies` (002:37), `vacancy_reservations` (011:202-211) | Per-post / per-category vacancy counts | Parent published (194:38-50) | No. The posts embed omits them (`api/canonical.py:372`), so per-post vacancies are always null in the UI |
| `exam_cycle_streams.vacancy_count` (242:71) | Per-stream vacancy, written by `commit_eligibility_pack` (318:1191-1196) | Cycle verified (I) | No learner reader found |
| `recruitment_events.event_date` (020:28-36) | Free-form dated events | — | Not traced |
| `exam_eligibility_rules.cutoff_date` (110:49-51) | **Age** cut-off date, not marks | verified | Yes, as "Cut-off {date}" in `ExamStreamBreakdown.jsx:291-321` |
| `exam_policy_updates` (056) | `date_change` / `vacancy_change` notices | verified, or non-official pending (057:41-47, 195) | Mission-control reasons only |
| Frontend hard-coded dates | Only in prototype data (`prototype/data/core.js:12`) and marketing copy | — | Not on live learner routes |

## 3. Q2 — Learner surfaces

Learner routes are in `routes/appRoutes.jsx`. Line numbers below are **V**: agent-read, with S1, S2, S4, S8 and Q5 spot-checked by hand.

| # | Surface (route → component) | Data shown | Endpoint → handler | Filter applied | When missing |
|---|---|---|---|---|---|
| S1 | `/app/exam-intelligence/exams/:slug` → `pages/ExamDetail.jsx`, Intelligence tab `features/exams/ExamIntelligenceTab.jsx:441` | Cutoff series by category/phase; vacancy history | `GET /api/exam-intelligence/exams/{slug}` → `api/exam_intelligence.py:145` → `status.py:245` → `competition.py:221` | Metrics `reviewed\|locked` plus current-published; **all cycles** charted. Cycle and phase labels come from **unfiltered** `exam_cycles`/`exam_phases` (`competition.py:76-103`). | Closed: "Verified intelligence not available yet" (:597-606), "No verified cutoff rows yet." (:726), "No vacancy history yet." (:792). A read exception becomes `[]` and is cached as "no data" (`status.py:252`, I). |
| S1b | Same page, header and About | Current vacancies, apply window | `/api/recruitments`, `/api/recruitments/{id}` → `api/canonical.py:178,366` | `publish_status='published'` only. The frontend picks the latest close date (`ExamDetail.jsx:138-143`). | "—" or hidden (:214-215, :338, :440). **Open:** a closed recruitment's dates and vacancies are shown with no "closed" label. |
| S1c | Same page, cycle timeline | Phase dates | `GET /api/exams/{slug}/timeline` → `api/exams.py:214` → `plan_timeline.py:528` | Resolver (Q5) | Panel hidden (`ExamDetail.jsx:172-176`) |
| S2 | `/app/eligibility/recruitments[/:id]` → `pages/eligibility/EligibleRecruitmentsPage.jsx` | Vacancies, apply close | As S1b | published | "—" (:517). **Open:** close date null gives "apply window open" (:503-505). Per-post vacancies are always null (:194). |
| S3 | `/app/eligibility/tracker` → `EligibilityTrackerPage.jsx` | Apply deadline | `/api/applications/me` → `api/canonical.py:1850` | **No publish_status filter** on the embedded recruitment (:1855) | "—" (:202-205) |
| S4 | `/app/study` → `pages/study/StudyHome.jsx:514` (mission control) | Milestone nudge "X in N days on DATE"; competition reasons | `/api/study/mission-control` → `api/study_os.py:637` | Nudge: verified, `exam_start>=today`, limit 3, **no cancelled filter** (`mission_control.py:157-179,1621-1658`). Competition: reviewed/locked current row, **no cycle pinned**. `competition_context(...)` is called without `exam_cycle_id` (`mission_control.py:190`), so the most recently reviewed `cycle_summary` wins (`competition_context.py:83-89`). | The nudge is omitted. `exam_context.days_remaining` is not rendered. `ExamContextCard.jsx` is dead. |
| S4b | Study Home `ExamJourneyCard.jsx:65`, `ExamCycleTimeline.jsx:46` | "{n}d to D-day", stage dates | `/api/study/plan/timeline` → `plan_timeline.py` | Resolver (Q5) | Closed: "Phase not set" / "Cycle not connected" / "—" / "TBA" (`ExamTimeline.jsx:204-217`) |
| S5 | `/app/study/plan` → `pages/StudyPlan.jsx:872` `CycleCountdown` | Countdown | `/api/study/plan/timeline` | Resolver | Renders null (`CycleCountdown.jsx:31-44`) |
| S6 | `/app/eligibility/exams` and onboarding → `EligibleExamsCard.jsx:316`, `ExamStreamBreakdown.jsx:291-321` | "Notified {date}", age "Cut-off {date}" | `/api/exams/eligibility-summary` → `api/exam_eligibility.py:29` | Verified cycles; current statuses, else **falls back to the latest verified completed cycle** (`basis=latest_notification`, `cycle_selection.py:28-63`) | "Cycle dates aren't published yet." |
| S8 | `/app/today` → `Today.jsx` → `lib/recruitmentRanking.js` | Next action; "Higher vacancy volume" | `/api/recruitments` | published | **Open (bug):** the ranking reads `apply_end_date`/`apply_start_date` (`recruitmentRanking.js:51-52`), but the list API returns only `apply_window.{open,close}` (`api/canonical.py:140-143`). `windowClosed` is therefore always false, and closed recruitments get "Proceed to application and submit early." |
| — | PYQ Explorer, mock result, roadmap, onboarding target picker | None | — | — | No vacancy, cutoff or date is shown. There is no score-vs-cutoff. |

**"My exam date" (Q5 of the brief, V).** The user never enters an exam date.

1. **Target exam.** Taken from `profiles.target_exam`, else `aspirant_preferences.target_exams[0]` (`study_os/planner.py:167-207`).
2. **Cycle.** Chosen by `_pick_cycle` (`exam_target_window.py:162-196`) from verified, non-cancelled cycles, in this order:
   1. active — `actives[0]`, **unordered**;
   2. open — `opens[0]`;
   3. the earliest expected cycle with a future `exam_start`;
   4. otherwise the **most recent cycle by exam_start, even if completed**.
3. **Date ladder.** active phase `phase_end` → next phase `phase_start` → `cycle.exam_start >= today` → `not_connected`.
4. **Mission-control's own `days_remaining`** (`mission_control.py:387-414`) uses only the cycle `exam_start`. It does not use the resolver, so it can disagree with the plan timeline. It is not rendered.

## 4. Q3 — Repo-side expected state (all **I** with respect to the DB)

Sources:
- Packs: `workbench/competition/packs/**`.
- Sources list: `workbench/competition/reports/EI-DATA-SRC-1_coverage.md:44-52`.
- Cycles: `workbench/cycles/*.csv` plus reports.
- Waves: `workbench/eligibility/waves/wave{2,3,4}.csv`.
- Pack state `*.state.json` is gitignored (`.gitignore:76`).
- No operator-validation gate mentions competition packs.

Every eligibility pack report still reads "draft authoring input only" (e.g. `workbench/eligibility/packs/upsc-cse/2026.report.md:7`). "Live" therefore rests on the census Q4.2 `eligibility_live_proxy`.

| Exam (wave) | Competition packs in repo | Pack state | Sources listed (EI-DATA-SRC-1) | Cycles with dates in repo files |
|---|---|---|---|---|
| upsc-cse (core) | 2023 C(P,M,PT)+V 1143; 2024 C(P,M,PT)+V 1129; 2025 C(P,M,PT). Raw marks, no streams, categories gen/ews/obc/sc/st/pwbd_1-5, no `vacancy_by_category` | unknown | 2016-2022 (7) | 2020-2026 (CYC-DATA-1/2, UPSC-CYC, CHK-1); 2027 expected (CYC-DATA-3) |
| rbi-grade-b (core) | none | — | 10 cycles; cutoffs from HTML; vacancies advertised only | 2021-2026 CYC-DATA-1/2. 2016-19 rows are blocked by importer `YEAR_MIN=2020` |
| national-ssc-combined-graduate-level-cgl (core) | none | — | 2016-2025 (10) | 2020-2026; 2026 active |
| sebi-grade-a (core) | none | — | 7 cycles (all that exist) | 2020/22/24/25 |
| national-nabard-grade-a (core) | none | — | 2016-2025 (10); vacancies advertised | 2020-2025; phases 2024/25 only |
| pfrda-grade-a (core) | none | — | 5 completed + 2026 | 2020/21/22/25/26 |
| ifsca-grade-a (core) | none | — | 5 held; Phase I cutoffs not published | 2023-2025 |
| Wave 2 (10): NDA-NA, CDS, IBPS Clerk, IBPS RRB Officer, IBPS RRB OA, SSC CPO, SSC CHSL, UPSC ESE, SSC GD, RBI Assistant | none | — | none | 2020-2026 partial (CYC-DATA-1/2); 2027 rows for CDS/NDA (open), ESE (closed) |
| Wave 3 (7): UPSC IFoS, UPSC CAPF-AC, SSC MTS, SBI Clerk, LIC AAO/ADO, UGC NET, CSIR NET | none | — | none | 2020-2026 partial; IFoS/CAPF 2027 expected |
| Wave 4 (5): IBPS SO, SSC JE, SSC Steno, SBI PO, IBPS PO | none | — | none | 2025-2026 in CYC-DATA-4. Registry gate `reg-add-1-national-exam-identities` is operator_pending, so these exams may not exist in production |
| rrb-je-alp-technician, rrb-group-d-level-1 (wave2.csv, no elig pack); ctet (wave3.csv, blocked) | none | — | none | 2024-2026 / 2021-2026 |

Fixtures excluded everywhere:
- `22222222-2222-2222-2222-222222222222` is the demo SSC CGL exam.
- `33333333-3333-3333-3333-333333333333` is its cycle.
- The demo seed inserts one **locked** competition row (`app/supabase/seeds/exam_intelligence_demo_ssc_cgl.sql:40-61,301-315`).

The "10 cycles" goal is stated at `workbench/competition/reports/EI-DATA-SRC-1_coverage.md:1,9`.

## 5. Census runbook

Run each block **alone** in the Supabase SQL editor, in this order. Every block is a single SELECT and none writes. Paste each result back as CSV (or as a screenshot for the one-row blocks).

| Block | Answers | Paste back |
|---|---|---|
| Q4.0 | Fixture count; real-exam count | 1 row |
| Q4.1 | Headline: exams with any / visible vacancy, cutoff, notification date, phase date, upcoming date | 1 row |
| Q4.2 | Per-exam matrix. This fills the readout table in §6 | All rows |
| Q4.3 | Distinct visible years per exam vs 10 | All rows |
| Q4.4 | Cutoff exam × year × phase × stream × category, visible vs not | All rows (expect upsc-cse only if the packs were loaded) |
| Q4.5a-g | Integrity: end<start; past phases still `expected`; stale active/expected cycles; FK drift; unsourced rows; duplicate visible rows; one-sided cycles (cutoff without vacancy, or the reverse) | Row counts plus the first 20 rows each |
| Q4.6 | Active exams with no next cycle known | All rows |
| Q4.7a-b | Second stores: `exam_cycle_streams.vacancy_count`; `recruitments` by exam and publish_status | All rows |

How to read the results:
- **"visible"** means the competition code gate in §1 item 2.
- **`eligibility_live_proxy`** means the exam has at least one verified `exam_eligibility_rules` row. This is a proxy, so compare it against the wave list in §4.
- **Q4.1 phase dates** are reported twice: on any cycle, and on verified cycles only. Phases have no gate of their own.

## 6. Census readout (to fill from the operator run)

| exam slug | family / org | cycles total | latest cycle year + status | cycles w/ notification_date | phases total / dated / next date | vacancy rows visible / not | vacancy years min-max (n) | cutoff rows visible / not | cutoff years min-max (n) | eligibility-live |
|---|---|---|---|---|---|---|---|---|---|---|
| | | | | | | | | | | |

## 7. Q5 — Gaps (from code alone)

1. **G1 (V). Wrong cycle in mission-control competition context.** It picks the latest reviewed `cycle_summary` whatever the target cycle is (`mission_control.py:190`, `competition_context.py:83-89`). Vacancy and pressure from an earlier cycle can appear in the reasons as if they were current.
2. **G2 (V). Phase dates have no trust gate.** RLS is `true` (035:84-86). `update_phase` (`admin_exam_intel_cms.py:773`) and `apply_phase_date_update` (`registry_action_service.py:160`) do not demote the verified cycle. As a result, an unreviewed phase date edit drives learner countdowns right away.
3. **G3 (V). Competition labels come from unverified cycles.** `competition.py:76-88` reads cycle year, name and status with no verified filter, so a visible metric can carry a draft cycle's year.
4. **G4 (V). Closed recruitments show as open on Today.** `recruitmentRanking.js:51-52` reads fields that `api/canonical.py:140-143` does not return, so closed recruitments are ranked as open.
5. **G5 (V). "Apply window open" with no close date.** `EligibleRecruitmentsPage.jsx:503-505` shows this when the close date is null.
6. **G6 (V). Closed recruitments shown without a label.** Exam Detail shows a closed recruitment's vacancies and dates without saying it is closed. The tracker embed has no publish filter (`api/canonical.py:1855`).
7. **G7 (V). Cancelled cycles can reach the nudge.** The mission-control milestone nudge and `days_remaining` do not filter out cancelled cycles (`mission_control.py:157-179,387-414`).
8. **G8 (V). Unstable or stale target-cycle pick.** `_pick_cycle` takes `actives[0]` with no ordering when two cycles are active. Its final fallback can target a completed cycle (`exam_target_window.py:167-169,192-196`).
9. **G9 (V). Data with no learner surface.**
   - `exam_cycle_streams.vacancy_count`;
   - per-post `vacancies` / `vacancy_reservations` (dropped from the embed at `api/canonical.py:372`);
   - `exam_candidate_counts` (used only for the ratio text);
   - `exam_cycles.application_start/end` on exam surfaces. The bulk importer never writes these.
10. **G10 (V). Surface implied by the brief with no data path.** There is no mock "score vs cutoff". The cutoff in `mock_engine.py:1111` is a timer cutoff.
11. **G11 (I). No repo record of competition commits.** Nothing records which competition packs were committed or published. `*.state.json` is gitignored and there is no registry gate, so the census is the only source.
12. **G12 (V). No way to mark a date tentative.** Dates have no tentative/provisional flag. "Tentative" survives only as `metadata.source_note` text.

## 8. Decision candidates

**EXD-a — Pin the competition context to the target cycle (G1).**
- Options:
  - (1) Pass the resolver's chosen cycle id into `competition_context`. If that cycle has no row, return `available=false`.
  - (2) Keep "latest reviewed" but expose `cycle_year` and label the reason "from {year}".
  - (3) Leave as is.
- **Recommend (2)** for vacancy history, which is legitimately last-known data, with the year always shown. Combine it with (1) for `cycle_pressure`.
- Blast radius: `study_os/mission_control.py`, `study_os/competition_context.py`, plus their tests.

**EXD-b — Give phase dates a trust gate (G2).**
- Options:
  - (1) Add `reviewer_status` to `exam_phases` (new migration plus the review flow).
  - (2) Have phase-date edits on a reviewed or verified cycle demote that cycle, as the cycle edit path already does.
  - (3) Leave as is.
- **Recommend (2).** It needs no schema change and reuses the 261 gate.
- Blast radius: `api/admin_exam_intel_cms.py:update_phase/create_phase`, `exam_intelligence/registry_action_service.py:apply_phase_date_update`, plus tests.

**EXD-c — Require a verified cycle for visible competition rows (G3).**
- Options:
  - (1) Filter `_load_cycles` to verified and drop metrics whose cycle is not verified.
  - (2) Filter the labels only.
  - (3) Leave as is.
- **Recommend (1).** The trust gate should be conjunctive.
- Blast radius: `exam_intelligence/competition.py`, plus tests.

**EXD-d — Fix the recruitment fail-opens (G4-G6).**
- Options:
  - (1) Fix the field names in `recruitmentRanking.js` to read `apply_window`. Show "close date not published" in place of "open". Label closed recruitments on Exam Detail.
  - (2) Filter closed recruitments out on the server.
  - (3) Leave as is.
- **Recommend (1).**
- Blast radius: `lib/recruitmentRanking.js`, `pages/eligibility/EligibleRecruitmentsPage.jsx`, `pages/ExamDetail.jsx`, plus tests. Frontend only.

**EXD-e — Use one countdown source (G7, G8).**
- Options:
  - (1) Route the mission-control nudge and `days_remaining` through `resolve_exam_target_window`, and give `_pick_cycle` a deterministic order (by `exam_start`, then `created_at`).
  - (2) Add only `status <> 'cancelled'` to the two mission-control queries.
  - (3) Leave as is.
- **Recommend (1).**
- Blast radius: `study_os/mission_control.py`, `study_os/exam_target_window.py`, plus tests.

**EXD-f — Order of competition data loading (coverage).**
- Options:
  - (1) Pack the core 7 to 10 cycles from EI-DATA-SRC-1 (226 sources), starting with SSC CGL and NABARD, whose cutoffs were "FOUND all 10".
  - (2) Pack the latest 3 cycles for all 29 eligibility exams first.
  - (3) Finish upsc-cse 2016-2022 first.
- **Recommend (1)**, after the census confirms the upsc-cse 2023-25 state.
- Blast radius: `workbench/competition/packs/**` and operator runs only. No code.

**EXD-g — Which vacancy store is canonical.**
- Options:
  - (1) Record in `docs/architecture/domain-model.md` that `exam_competition_metrics` is canonical for exam history, that `recruitments` is canonical for the current notification, and that `exam_cycle_streams.vacancy_count` is eligibility-pack metadata, not learner-facing.
  - (2) Merge the stores.
  - (3) Leave undocumented.
- **Recommend (1).**
- Blast radius: one architecture doc.

**EXD-h — Operator record of competition loads (G11).**
- Options:
  - (1) Register an operator-validation gate for competition-pack loads, with the census output as its evidence.
  - (2) Commit sanitised pack state files.
  - (3) Rely on ad-hoc census runs.
- **Recommend (1).**
- Blast radius: `docs/operator-validation/registry.json`, a regenerated `INDEX.md`, and one evidence record.

**EXD-i — Mark tentative dates (G12).**
- Options:
  - (1) Add `date_confidence` (official/tentative) on `exam_cycles` and `exam_phases`, and show "tentative" on countdowns.
  - (2) Store tentative calendars only as `metadata.source_note` and never verify such cycles.
  - (3) Leave as is.
- **Recommend (2) now**: a tentative-only cycle stays at `reviewed` and is not learner-visible. Consider (1) only if learners need tentative dates.
- Blast radius: operator procedure (`workbench/cycles` runbooks) only.
