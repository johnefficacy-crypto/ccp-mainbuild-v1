# EI-INV-01 — Exam Intelligence capability discovery (beyond PYQs)

- Branch `investigate/ei-inv-01`, cut from `04b97601` (which contains local `origin/main` `9a6ac664`). Offline: no network, no DB, SQL not executed.
- Migration cites are files in `app/supabase/migrations/` (written as `NNN:line`, where `NNN` is the three-digit file prefix). Backend paths are relative to `app/backend/app/`, frontend paths to `app/frontend/src/`. All aspirant routers are mounted under `/api` (`app/backend/server.py:276`).
- **Auth=user** means `Depends(get_current_user)`. Aspirant EI reads go through the service-role client, so RLS does not gate them; the server-side filters noted below are the trust gate.
- **Entity rule.** Exam Intelligence facts attach to `exams` through `exam_cycles` / `exam_phases` / `exam_id`. Recruitment facts attach to `recruitments` → `posts`. The only bridge between the two is `recruitments.exam_id` (049:81, nullable, `on delete set null`).
- **CUTOFF-01.** There is no file at `workbench/investigations/CUTOFF-01_discovery.md` on any ref. The CUTOFF-01 report lives at `docs/audits/cutoff-feature-discovery-2026-09-06.md` (merged via PR #1070) and is reused in §4 D7 and §6.

## §0 Verdict

1. Beyond PYQs, EI serves aspirants three things:
   - an exam-scoped syllabus/topic tree with PYQ-derived weightage, predictability and difficulty (D3, D10 — LIVE);
   - year-wise vacancy and category cutoff charts on the exam page (D6, D7 — PARTIAL);
   - a cycle/phase date timeline for the user's own target exam only (D5 — PARTIAL).
2. Strongest: syllabus + coverage, which is locked-only, review-gated, and feeds Subjects, the Roadmap and the planner from one loader.
3. Weakest:
   - Results (D8): no result, merit or marks schema at all.
   - Exam pattern (D2): fully modelled and CMS-editable, but never shown to aspirants.
   - Post & career (D11): pay level only, recruitment side only.
4. Eligibility (D4) shows verdicts, never criteria values. Physical standards are absent. Two engines read three separate rule stores.
5. Alerts (D13) fire only on recruitment application deadlines. Nothing alerts on exam-cycle dates, cutoffs, results or policy updates.

## §1 Exam roster (from repo; fixtures excluded; live presence `PENDING-OP`)

| Name | Slug (as in repo) | Conducting body (as coded) | Side | Phases known in code | Source | Live |
|---|---|---|---|---|---|---|
| UPSC Civil Services Exam | `upsc-cse` | family `upsc` | exams | Prelims, Prelims Paper II (CSAT), Mains, Personality Test (template phases) | 110:86; seeds `exam_intelligence_demo_upsc_cse.sql:43-90`; 228:73-79 | PENDING-OP |
| SSC Combined Graduate Level | `ssc-cgl` (docs say live slug is `national-ssc-combined-graduate-level-cgl`, id `3742f421-…`) | family `ssc` | exams | none on a non-fixture id | 110:87; `docs/2026-08-31-difficulty-enum-and-sandbox-exam.md:99-108` | PENDING-OP |
| RRB NTPC | `rrb-ntpc` | family `rrb` | exams | none | 110:88 | PENDING-OP |
| IBPS PO | `ibps-po` | family `ibps` | exams | Prelims (pilot seed; that seed's cycle insert violates the CHECK at 030:36, see §7) | 110:89; seeds `pilot_content_ssc_cgl_banking.sql:95-127` | PENDING-OP |
| SBI PO | `sbi-po` | family `sbi` | exams | none | 110:90 | PENDING-OP |
| RBI Grade B Officer | `rbi-grade-b` | Reserve Bank of India (family `financial-regulatory`) | exams | none; streams general/DEPR/DSIM | 110:91; 244:73,108-110 | PENDING-OP |
| SEBI Grade A Officer | `sebi-grade-a` | SEBI | exams | none; 7 streams | 110:92; 244:74 | PENDING-OP |
| NABARD Grade A / Grade B | `nabard-grade-a` / `nabard-grade-b` (corpus doc uses `national-nabard-grade-a`) | NABARD | exams (draft) | none | 244:75-76 | PENDING-OP |
| IRDAI AM, PFRDA Gr A, IFSCA Gr A, SIDBI Gr A | `irdai-am`, `pfrda-grade-a`, `ifsca-grade-a`, `sidbi-grade-a` | respective regulator | exams (draft) | none | 244:77-80 | PENDING-OP |
| NHB AM, EXIM MT, NaBFID Analyst | `nhb-am`, `exim-mt`, `nabfid-analyst` | respective body | exams (draft, light) | none | 244:81-83 | PENDING-OP |
| NPS Trust Officer, EPFO APFC, ECGC PO, IBBI Gr A | `nps-trust-officer`, `epfo-apfc`, `ecgc-po`, `ibbi-grade-a` | respective body | exams (index_only) | none | 244:84-87 | PENDING-OP |
| Recruitments | — | `organizations` via `recruitments.organization_id` (002:35) | recruitments | `post_selection_stages` (047:31) per post | no seeded roster; scraper + `promote_recruitment` RPC (059:26) | PENDING-OP |

Prototype and placeholder slugs (`ibps-po-xv`, `sbi-clerk-2026`, cds/nda) are not exam rows (`api/placeholders.py:33`, `pages/study/Mocks.jsx:54`, `prototype/data/funnel.js:37`).

## §2 Capability matrix

| D | L1 schema | L2 write path | L3 read API | L4 aspirant UI | L5 admin UI | STATUS |
|---|---|---|---|---|---|---|
| D1 Identity & structure | `exams` 030:16, `conducting_organization_id` 167:18, `exam_cycles` 030:31, `exam_phases` 030:50, `exam_phase_sections` 030:77, `exam_streams` 242:44 | `api/admin_exam_intel_cms.py:create_exam:348`, `create_cycle:499`, `create_phase:693`, `create_exam_phase_section:3939` | `GET /api/exam-intelligence/exams` (`api/exam_intelligence.py:list_exams:95`); `GET /api/study/plan/timeline` (`api/study_os.py:903`), Auth=user | `/app/exam-intelligence` (`routes/appRoutes.jsx:94`); `ExamCycleTimeline` (`pages/study/StudyHome.jsx:620`) | `pages/admin/studyos/ExamIntelCms.jsx:143-150`; `exam-workspace/panels/SetupPanel.jsx:207,272,305` | PARTIAL |
| D2 Pattern | `exam_phases` 030:57-61; `exam_phase_sections` 030:82-87; `exam_descriptive_requirements` 205:131; `exam_patterns` 011:300 | `admin_exam_intel_cms.py:update_phase:716`, `update_exam_phase_section:3967`; `scraping/runner.py:_persist_post_exam_pattern:3118` | — (only internal use by `study_os/mock_blueprint.py:98-101`) | — | `ExamIntelCms.jsx:144,150` | WRITE-ONLY |
| D3 Syllabus | `topics` 029:29; `exam_topic_coverage` 030:95; `syllabus_documents` 031:5; `syllabus_topic_mentions` 031:25; `exam_documents` 157:5 | `admin_exam_intel_cms.py:create_topic:3390`, `create_syllabus_document:890`, `create_syllabus_topic_mention:4079`; `api/admin_exam_intelligence.py:syllabus_accept_commit:2985` | `GET /api/study/progress/roadmap` (`api/study_os.py:1220`); `GET /api/study/subjects/{id}/topics` (`:1275`), Auth=user | `/app/study/progress` → `SyllabusRoadmap.jsx:252`; `/app/study/subjects` (`appRoutes.jsx:150`) | `ExamIntelCms.jsx:191-224`; `SyllabusMapperPanel.jsx:152` | LIVE |
| D4 Eligibility | `exam_eligibility_rules` 110:40; `exam_cycle_stream_eligibility` 248:188; `age_criteria` 002:38; `education_criteria` 002:39; `attempt_limits` 002:40; `age_relaxation_rules` 011:281 | `api/admin_exam_eligibility.py:441,543,715`; RPC `promote_recruitment` 059:182-285; `api/admin_trust.py:create_age_criteria:747` | `GET /api/exams/eligibility-summary` (`api/exam_eligibility.py:29`); `GET /api/recruitments/{ref}` (`api/canonical.py:351`), Auth=user | `/app/eligibility/exams`, `/app/eligibility/recruitments` (`appRoutes.jsx:80,84-85`): verdicts only | `pages/admin/ExamEligibility.jsx` (`adminRoutes.jsx:112`); `RecruitmentCriteriaPanel.jsx:162,229` | PARTIAL |
| D5 Notification & calendar | `exam_cycles` 030:38-42; `exam_phases.phase_start` 165:11; `exam_policy_updates` 056:16; `recruitments` 002:35; `recruitment_events` 020:28 | `admin_exam_intel_cms.py:create_cycle:498`, `create_policy_update:2732`; `exam_intelligence/registry_action_service.py:120,163,192`; `scraping/runner.py:_record_lifecycle_event:270` | `GET /api/study/plan/timeline` (`api/study_os.py:902`); `GET /api/policy-updates` (`api/policy_updates.py:32`); `GET /api/recruitments` (`api/canonical.py:162`) | `StudyHome.jsx:614,620`; `pages/StudyPlan.jsx:855`; `EligibleRecruitmentsPage.jsx:88` | `SetupPanel.jsx:207,246`; `UpdatesPanel.jsx:49` | PARTIAL |
| D6 Vacancies | `exam_competition_metrics.vacancy_total`/`vacancy_by_category` 055:14-15; `exam_cycle_streams.vacancy_count` 242:71; `vacancy_reservations` 011:202 | `admin_exam_intel_cms.py:create_competition_metric:2893`; `scraping/runner.py:_persist_post_vacancies:3059` | `GET /api/exam-intelligence/exams/{slug}` (`api/exam_intelligence.py:143`) → `exam_intelligence/competition.py:vacancy_series:359` | `features/exams/ExamIntelligenceTab.jsx:317-343` | `exam-workspace/panels/CompetitionPanel.jsx:52-58` | PARTIAL |
| D7 Cutoffs | `exam_competition_metrics.cutoff_by_category` 216:113, `metric_kind` 216:115, legacy `cutoff_trend` 055:20; `reservation_categories` 216:55 | `admin_exam_intel_cms.py:create_competition_metric:2892`; `api/admin_exam_intelligence.py:review_competition_metric:1337` | `GET /api/exam-intelligence/exams/{slug}` → `competition.py:cutoff_series:279` (reviewed/locked, :109) | `ExamIntelligenceTab.jsx:93,279-289`; `ExamDocumentsSection.jsx:11` | `CompetitionPanel.jsx:9,506,513` | PARTIAL |
| D8 Results | no result tables; proxies only: `recruitment_events.event_type='result'` 045:50, `exam_phases.status` 030:62 | `scraping/runner.py:_record_lifecycle_event:270` (link only) | — | — | — | PARTIAL |
| D9 Competition metrics | `exam_candidate_counts` 219:65; legacy `applicant_count`/`selection_ratio` 055:16-17 | `admin_exam_intel_cms.py:create_candidate_count:3106`; `api/admin_exam_intelligence.py:review_candidate_count:1619` | `GET /api/exam-intelligence/exams/{slug}` `competition_series` (`competition.py:253-269`); `study_os/competition_context.py:144` | — (no selection rate or count is rendered) | `exam-workspace/panels/CandidateCountsSection.jsx:130` | PARTIAL |
| D10 PYQ-derived intelligence | `exam_topic_coverage` 030:95, `predictability_band` 288:38; `exam_topic_score_snapshots` 033:5 | `api/admin_exam_intelligence.py:derive_coverage:3307` → `coverage_derivation.py:751`; `score_snapshots.py:compute_exam_topic_scores:253` | `coverage.py:locked_topic_coverage_summary:125`; `pyq_papers.py:149` heatmap; `GET /exams/{slug}/pyq-summary` (`api/exam_intelligence.py:621`) | `ExamIntelligenceTab.jsx:359-400`; `SubjectTopicTree.jsx:35-36`; `SyllabusRoadmap.jsx:108` | `coverage/CoveragePanel.jsx`; `score-snapshots/ScoreSnapshotPanel.jsx` (`PyqWorkbenchPanel.jsx:553,564`) | LIVE |
| D11 Post & career | `posts.pay_level` 026:15; `posts.job_location` 058:26; `salary_details` 002:42 | RPC 059:141-158; `scraping/runner.py:3674` | `GET /api/recruitments/{ref}` → `posts[].payScale` (`api/canonical.py:442`) | `EligibleRecruitmentsPage.jsx:197` | `RecruitmentCriteriaPanel.jsx:28,102` (post name only) | PARTIAL |
| D12 Provenance & freshness | `exam_cycles.source_url` 030:43, `reviewed_at` 261:72; `exam_document_evidence` 211:108; `source_registry` 002:49; `recruitment_verification_reports` 075:42 + 083:17-19 | `scraping/runner.py:run_scraping_pass:1580`; `scraping/source_watch.py:run_source_watch_pass:195`; `api/admin_trust.py:verify_source:124` | `GET /api/recruitments/{ref}` `sourceUrl` (`api/canonical.py:434`); `GET /exams/{slug}/documents` (`api/exam_intelligence.py:1219`) | `EligibleRecruitmentsPage.jsx:165`; `ExamDocumentsSection` | `/admin/sources` (`adminRoutes.jsx:84`); `/admin/verification-reports` (`:139`) | PARTIAL |
| D13 Aspirant alerts | `notification_alerts` 002:62 (+015:16-26); `notification_preferences` 002:63; `reminders` 120:10 | `scraping/alerts.py:send_deadline_alerts:60` (`notifications/scheduler.py:139`); `notifications/next_actions.py:96` | `GET /api/notifications/me` (`api/notifications.py:47`); `GET /api/reminders` (`api/reminders.py:119`) | `/app/notifications` (`appRoutes.jsx:175-176`) | `/admin/notifications` (`adminRoutes.jsx:86`) | PARTIAL |

## §3 Per-exam data-presence grid

Every cell stays `PENDING-OP` until the operator runs `workbench/sql/EI-INV-01_operator.sql` Q14.

| Exam | D1 | D2 | D3 | D4 | D5 | D6 | D7 | D8 | D9 | D10 | D11 | D12 | D13 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| upsc-cse | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP |
| ssc-cgl / national-ssc-combined-graduate-level-cgl | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP |
| rrb-ntpc | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP |
| ibps-po | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP |
| sbi-po | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP |
| rbi-grade-b | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP |
| sebi-grade-a | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP |
| nabard-grade-a / -b | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP |
| other 244 regulators (11) | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP |
| any live exam not in the repo roster | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP | PENDING-OP |

## §4 Dimension detail

### D1 Identity & structure — PARTIAL (all exams side)

| Sub-item | Status | Evidence |
|---|---|---|
| Name, slug, type | LIVE | `exams` 030:16-28; `exam_intelligence/lookup.py:92-95` |
| Cycles | LIVE on the timeline, verified-only | 261:53, 261:94-96; `study_os/plan_timeline.py:154-157` |
| Phases (name, order, dates) | LIVE on timeline and PYQ labels | `plan_timeline.py:192-195`; `ExamIntelligenceTab.jsx:72` |
| Conducting body | NOT-SURFACED (written, admin read only) | 167:18; `exam_intelligence/console_detail.py:364` |
| Sections / papers | NOT-SURFACED (planner and mock blueprint use them internally) | 030:77; `study_os/planner.py:~575`; `mock_blueprint.py:_structural_envelope:78` |
| Streams | NOT-SURFACED (no aspirant endpoint found — UNVERIFIED) | 242:44 |

- RLS is enabled on exams, families, cycles, phases and sections (035:11-15). Exams, phases and sections read `using(true)` (035:74-91). Cycles are verified-only (261:94-96).
- Exams, phases and sections have **no** reviewer_status.

### D2 Pattern — WRITE-ONLY

| Sub-item | Status | Evidence |
|---|---|---|
| Phase marks / duration / question count / negative marking | WRITE-ONLY | 030:57-61. Negative marking is free text. |
| Section question count / marks / duration (sectional timing) / weightage | WRITE-ONLY | 030:82-87 |
| Qualifying papers | ABSENT | Only a code comment at `api/exam_intelligence.py:923` |
| Descriptive paper requirements | SCHEMA-ONLY | 205:131; no Python reader or writer found |
| Recruitment `exam_patterns` | WRITE-ONLY | 011:300; RPC 059:222; no reader |

- None of the read endpoints returns pattern fields; the timeline selects phases without them (`plan_timeline.py:193`). The mock blueprint uses them internally (`mock_blueprint.py:98-101`).
- Admin diagnostics flag incomplete sections (`exam_intelligence/diagnostics.py:318-400`).

### D3 Syllabus — LIVE (exams side)

| Sub-item | Status | Evidence |
|---|---|---|
| Topic/microtopic tree via locked coverage | LIVE | `study_os/roadmap.py:load_roadmap_inputs:99`; `planner.py:load_scoped_coverage:652` (locked at :345) |
| Syllabus documents / mentions as a tree | NOT-SURFACED (only a verified-mention count) | `exam_intelligence/status.py:_verified_syllabus_count:47` |
| Syllabus PDF | Read path LIVE; no data-entry path in code | 157:10; `api/exam_intelligence.py:1244-1247` |
| Per-phase syllabus | Via `exam_topic_coverage.exam_phase_id` | 030:99 |

- `topics` has no exam_id (029:29-42). Topics are subject-wide and reach an exam through coverage or sections.
- A static non-DB syllabus exists for UPSC GS and optionals: `study_os/syllabus_index.json`, read in `study_os/syllabus.py:39`.

### D4 Eligibility — PARTIAL

| Sub-item | Exams side | Recruitments side |
|---|---|---|
| Age limits | `age_min`/`age_max` rows (110:45) | `age_criteria` (002:38) |
| Category relaxation | Per-scope absolute rows (110:43; `exam_eligibility/evaluator.py:_pick_rule:147`) | Hard-coded in the engine: OBC +3, SC/ST +5, PwBD 10/13/15 (`eligibility/engine.py:_category_relaxation_years:128`). Notice-specific rules in `age_relaxation_rules` (011:281) |
| Education | `education_min_level`, discipline, min_percentage | `education_criteria` (002:39; 011:272; 026:20) |
| Attempts limit | `attempts_max` | `attempt_limits` (002:40; `attempt_scope` 049:36). **No writer.** |
| Nationality | Rule row (`evaluator.py:480`) | Hard-coded "Indian only" (`engine.py:827-850`) |
| Domicile | ABSENT | `posts.requires_domicile` (042:17) + `organizations.state` (`engine.py:859`) |
| Physical standards | ABSENT | ABSENT. Only a scraper complexity signal (`scraping/eligibility_complexity.py:155`). `post_disability_requirements` (011:232) covers PwBD suitability, not physical standards |

- Engines:
  - Exam baseline uses verified rows only (`evaluator.py:_load_rules_by_exam:730`, filter around :750).
  - Cycle-stream rules are read at `:800`. **No writer** exists for `exam_cycle_stream_eligibility`.
  - The recruitment engine is `eligibility/engine.py:check_eligibility:285`, run by `eligibility/runner.py:_load_active_posts_with_criteria:224-288`.
- Aspirants see verdicts and reasons only. `api/canonical.py` hard-codes `"criteria": []` (around :446).
- The admin `RULE_TYPES` list (`pages/admin/ExamEligibility.jsx:8`) offers 6 types; the backend accepts 11 (248:57-62).

### D5 Notification & calendar — PARTIAL

| Sub-item | Status | Evidence |
|---|---|---|
| Notification date, application window | LIVE on both sides | `exam_cycles` 030:38-40 (timeline, target exam only); `recruitments` 002:35 |
| Phase exam dates | LIVE | 165:11-12 |
| Fee | Exams ABSENT; recruitments WRITE-ONLY | `post_fees` 047:19; `scraping/runner.py:_persist_post_fees:3192` |
| Admit card | Exams SCHEMA-ONLY; recruitments WRITE-ONLY | `exam_documents.doc_type` 157:12 (no writer); `recruitment_events.event_type` 045:49 |
| Answer key | Same as admit card | — |
| Objection window | ABSENT | — |
| Result dates | ABSENT | — |
| Date-change policy updates | API reachable; NOT-SURFACED | 056:22; `api/policy_updates.py:32` filters `publish_status` only, not `reviewer_status` |

- `recruitment_events.event_date` is never written. Events are mostly unattached: `recruitment_id` is set to None at `scraping/runner.py:301`.
- `apply-registry-action` (`api/admin_verification_reports.py:apply_registry_action:889`) has no frontend caller.

### D6 Vacancies — PARTIAL

| Sub-item | Status | Evidence |
|---|---|---|
| Year-wise total | LIVE (exams) | `competition.py:vacancy_series:359`; `ExamIntelligenceTab.jsx:317-343` |
| Category-wise | LIVE for general/EWS/OBC/SC/ST only. No PwBD code is seeded (216:74-81), so the trigger rejects it (216:775) | — |
| Post-wise | WRITE-ONLY (recruitments) | `vacancy_reservations` 011:202; `canonical.py:359` omits it, so `posts[].vacancies` is always null (:441) |
| Stream-wise | SCHEMA-ONLY (no writer) | 242:71 |
| Legacy `vacancies` table | Dead (no writer) | 002:37 |

### D7 Cutoffs — PARTIAL (exams side; CUTOFF-01 reused)

| Sub-item | Status | Evidence |
|---|---|---|
| Category-wise | LIVE for 5 vertical categories | 216:113, 216:74-81 |
| Year-wise | LIVE | year from `exam_cycles.year` 030:34 |
| Phase-wise | Stored, but flattened in the UI | `cutoffChartData` keys by year only (`ExamIntelligenceTab.jsx:99-105`), so a later phase overwrites an earlier one in the same year |
| Max marks | API only, not rendered | `competition.py:309-311` |
| Sectional vs overall | ABSENT | `stage` is rejected (`admin_exam_intel_cms.py:2872`) |
| Normalised vs raw | ABSENT | — |

- Legacy `cutoff_trend` (055:20) and `cutoff_by_category` (216:113) are both read. Legacy rows with `metric_kind IS NULL` skip the `is_current_published` gate (`competition.py:_select_current:119-133`).
- The UPSC demo seed (`seeds/exam_intelligence_demo_upsc_cse.sql:298-310`) writes locked rows marked `source_basis='official'` onto the canonical UPSC id (row ids `a000000b-…`).

### D8 Results — PARTIAL

| Sub-item | Status | Evidence |
|---|---|---|
| Phase results | ABSENT | — |
| Final merit list | ABSENT | — |
| Reserve / waiting list | ABSENT | — |
| Marks disclosure | ABSENT | — |
| Result-announcement link | WRITE-ONLY (recruitments) | `scraping/runner.py:_record_lifecycle_event:270`, `event_type='result'` (045:50). Payload only, no date |

- `exam_documents.doc_type` has no `result` value (157:9-13).
- `exam_candidate_counts.count_type` covers applied/appeared only (219:73).
- `aspirant_exam_credentials` (002:31) holds per-user self-reported scores keyed by text `exam_key`, not by FK.

### D9 Competition metrics — PARTIAL (exams side)

| Sub-item | Status | Evidence |
|---|---|---|
| Applied / appeared | Stored and used only as the denominator; never returned raw | 219:73; `exam_intelligence/candidate_counts.py:ratio_denominator:103` |
| Qualified | ABSENT | no `count_type` or column |
| Selection ratio | Derived in the API; NOT-SURFACED | `competition.py:253-269` |
| Per-category counts | Stored, never read | 219:76; filtered to NULL category at `candidate_counts.py:56` |
| Planner pressure | Internal | `competition_context.py:144`; `planner.py:1721-1722` |

- `features/admin/exam-intelligence/CompetitionMetricsTable.jsx` is orphaned: only its tests import it.

### D10 PYQ-derived intelligence — LIVE (summary only)

| Sub-item | Status | Evidence |
|---|---|---|
| Weightage / high-yield | LIVE | `exam_priority_score` 030:106, `is_high_yield` 030:107 |
| Trend | LIVE | `predictability_band` 288:38; `by_year` from the PYQ summary |
| Difficulty distribution | LIVE | PYQ heatmap at `exam_intelligence/pyq_papers.py:149` (verified papers and questions, :184/:203) |
| `expected_difficulty` (coverage) / `difficulty_observed` (snapshots) | Planner input only | 030:105; 033:18 |
| `difficulty_assessment` (competition) | Returned by API, not rendered | 216:114 |

- Aspirant reads use **locked** coverage only (`coverage.py:171`; `planner.py:345`). RLS admits reviewed or locked (195:177-183).

### D11 Post & career — PARTIAL (recruitments side only)

| Sub-item | Status | Evidence |
|---|---|---|
| Pay level | LIVE on one page | `posts.pay_level` 026:15 → `canonical.py:442` → `EligibleRecruitmentsPage.jsx:197` |
| Posting / location | WRITE-ONLY | 058:26; not selected at `canonical.py:359` |
| Salary | SCHEMA-ONLY (no writer, no FK on `post_id`) | `salary_details` 002:42; 011:22 |
| Probation / training / bond / promotion | ABSENT | no columns; `exams.metadata` (030:26) contents UNVERIFIED |
| Exam side | ABSENT | — |

- `pages/ExamDetail.jsx:396-401,499` reads `p.post_name`, `p.group_type` and `p.pay_level`. `canonical.py:438-445` returns posts as `{name, vacancies, payScale}`, so those fields render blank on the exam page.

### D12 Provenance & freshness — PARTIAL

| Sub-item | Status | Evidence |
|---|---|---|
| Recruitment official URL | LIVE | `canonical.py:434` → `EligibleRecruitmentsPage.jsx:165` |
| Exam-cycle source URL | NOT-SURFACED | 030:43; not selected at `plan_timeline.py:135` |
| Cycle trust gate | Enforced but not displayed | 261:53, 261:96 |
| Exam documents | Reader only, no writer | 157:5 |
| Document evidence | Admin only | 211:108 |
| Last-verified / staleness | Admin only | 083:17-19; `scraping/source_watch.py:_set_staleness:52` |
| Source registry / SerpApi | Admin only | 002:49; `scraping/serpapi_discovery.py:162,187`; `scraping/quota.py:33,75` |

- `source_registry.source_url` was **dropped** at 074:41; the live columns are `official_url` / `notification_url` (012:47-48). `source_registry` has no exam_id; it links via `organization_id` (012:42).
- `sourceTrust` reads `recruitments.source_trust` (`canonical.py:436`). That column is in no migration, so the value is always None.
- `/api/sources` is admin-gated (`api/admin_scrape.py:670`).

### D13 Aspirant alerts — PARTIAL

| Sub-item | Status | Evidence |
|---|---|---|
| Recruitment apply-deadline alerts | LIVE | `scraping/alerts.py:send_deadline_alerts:60` (3-day and 1-day, hard-coded) |
| Next-action nudges | Admin-triggered | `api/notifications.py:281` |
| User reminders | NOT-SURFACED | `api/reminders.py:98,119`; `pages/study/StudyLearningHub.jsx:197` "Coming soon" |
| Exam-cycle date / cutoff / result / policy-update alerts | ABSENT | no fan-out from `exam_policy_updates` to `notification_alerts` |
| `alert_events` | SCHEMA-ONLY | 002:61 |

- `notification_alerts` has no exam_id (002:62).
- The `deadline_reminder_windows` preference (015:6-14) is stored but ignored by the sweep.
- `scraping/alerts.py:alert_users_for_new_recruitment:23` is dead code.

## §5 Gap list

### Aspirant-visible gaps

1. **D2:** Exam pattern (marks, duration, question count, negative marking, sectional timing) is never shown. L3/L4 missing: `plan_timeline.py:193`, no reader.
2. **D8:** No results of any kind (phase result, merit list, reserve list, marks). L1–L4 absent.
3. **D5:** Calendar exists only for the user's own target exam. No admit-card, answer-key, objection-window or result dates. The policy-update feed has an API (`api/policy_updates.py:32`) but no UI caller (L4).
4. **D4:** Criteria values (age caps, relaxations, attempts, education) are never shown, only verdicts (`canonical.py:~446`, `"criteria": []`). Physical standards are absent on both sides.
5. **D9:** Selection rate, candidates per vacancy and applied/appeared counts are computed but not rendered. "Qualified" is absent (L4; L1 for qualified).
6. **D7:**
   - The cutoff chart loses the phase dimension (`ExamIntelligenceTab.jsx:99-105`).
   - Max marks are hidden.
   - Sectional and normalised cutoffs are absent (L1).
7. **D11:**
   - Exam page post name and pay level render blank because of a field-name mismatch (`ExamDetail.jsx:396-401` vs `canonical.py:438-445`).
   - Posting is not served.
   - Salary, probation, bond and promotion are absent.
8. **D6:** Post-wise vacancies are always null (`canonical.py:359,441`). No PwBD or horizontal categories exist on the exams side (216:74-81).
9. **D13:** No alerts tied to exam cycles, cutoffs, results or policy updates. Reminders are not surfaced.
10. **D1:** Conducting body, papers/sections and streams are not shown.
11. **D12:** No exam-side source URL and no last-verified timestamp reaches aspirants. `sourceTrust` is always None (`canonical.py:436`).

### Data-entry gaps

1. **D3/D5/D7/D12:** `exam_documents` has a reader but no writer in code (157:5; `api/exam_intelligence.py:1244`).
2. **D4:**
   - No writer for `exam_cycle_stream_eligibility` (248:188), `attempt_limits` (002:40), `post_disability_requirements` (011:232) or `certification_criteria` (002:41).
   - The admin rule-type list lags the backend (`ExamEligibility.jsx:8`).
3. **D6:** No writer for `exam_cycle_streams.vacancy_count` (242:71) or the legacy `vacancies` table (002:37).
4. **D9:** No bulk import for `exam_candidate_counts`. Only `exam_competition_metrics` and coverage are importable (`admin_exam_intel_cms.py:4920-4942`).
5. **D11:** No writer for `salary_details` (002:42). No admin pay editor.
6. **D5/D8:**
   - `recruitment_events.event_date` is never written.
   - Events are written with `recruitment_id=None` (`scraping/runner.py:301`).
   - The registry-action apply flow has no UI.
7. **D1/D2:**
   - Only UPSC has phases in the repo; migration 244 defers cycles and phases for the regulators.
   - The IBPS PO pilot seed violates the cycle status CHECK (`seeds/pilot_content_ssc_cgl_banking.sql:118` vs 030:36).
8. **D7:** No real-exam cutoff seeds. The demo seed writes `official`/locked rows onto the canonical UPSC id.

### Schema gaps

1. **D8:** No tables for results, merit list, reserve list or marks disclosure. `count_type` lacks `qualified` (219:73).
2. **D2:**
   - No qualifying-paper flag.
   - Negative marking is free text (030:61, 030:85).
   - Exams, phases and sections have no reviewer gate.
3. **D4:**
   - No physical-standards or exam-side domicile structure.
   - Recruitment relaxation and nationality are hard-coded, not data-driven.
4. **D5:** No answer-key, objection-window, fee or result-date columns on `exam_cycles` / `exam_phases`. Phase reads are `using(true)` (035:85).
5. **D7:** No sectional key and no normalised/raw flag.
6. **D6:** No PwBD reservation category code (216:74-81).
7. **D11:** No probation, training, bond or promotion fields. `salary_details.post_id` has no FK.
8. **D13:** `notification_alerts` and `reminders` have no exam_id (002:62; 120:10).
9. **D12:** `source_registry` has no exam linkage. `recruitments.source_trust` is read but does not exist.

## §6 Overlaps and competing stores

- **CUTOFF-01** (`docs/audits/cutoff-feature-discovery-2026-09-06.md`):
  - Its migration cites still hold.
  - Its code cites drifted: review routes are now `admin_exam_intelligence.py:1175/1237/1291/1337/1433`; CMS GET is now `admin_exam_intel_cms.py:3998`; the router is at `exam_intelligence.py:46`; documents are at `:1219`.
  - New findings not in CUTOFF-01: the phase collapse in the chart, D9 values not surfaced, the orphaned `CompetitionMetricsTable.jsx`, and the demo seed on the canonical UPSC id.
- **ROADMAP-01:** the roadmap, Subjects page and planner all read `planner.load_scoped_coverage(_checked)` (locked coverage). One coverage change propagates to all three.
- **Study OS planner:**
  - consumes D9 through `competition_context` (`planner.py:1721-1722,1895,1924`);
  - consumes D10 through locked score snapshots (`planner.py:1762`);
  - consumes D2 sections through the mock blueprint.
  - `competition_context` selects rows without a phase, so for data split under the 216 model its `cutoff_by_category` is `{}` (`competition_context.py:184-194`).
- **Eligibility engine:**
  - Two engines (`exam_eligibility/evaluator.py`; `eligibility/engine.py`) read three rule stores: `exam_eligibility_rules`, `exam_cycle_stream_eligibility`, and the recruitment criteria tables.
  - Attempt caps appear in both `exam_eligibility_rules.attempts_max` and `attempt_limits`.
  - Relaxation appears in exam per-scope rows, engine constants and `age_relaxation_rules`.
  - `eligibility/complexity_contract.py:66-110` queries `age_criteria` and `education_criteria` by a `recruitment_id` column they do not have. It also queries six tables that exist in no migration. Errors are swallowed.
- **Current-affairs lane:** `current_affairs_sources.official_url` (241:58) is a separate provenance store (mention only). `update_context.py:_discovery_payload:71` places pending rows into mission-control as `needs_verification`; no UI renders them today.
- **Competing tables for the same fact:**

| Fact | Competing stores |
|---|---|
| Calendar dates | `exam_cycles` 030:38-42 vs `recruitments` 002:35 |
| Lifecycle signals | `recruitment_events.event_type` 045:46 vs `exam_documents.doc_type` 157:9 vs `document_assets.document_kind` 111:29 vs `exam_evidence_kinds` 211:40,45 |
| Date changes | `exam_policy_updates` (`date_change`) vs `recruitment_events` (`date_extended`) |
| Pattern | `exam_phases`/`exam_phase_sections` vs `exam_patterns` 011:300 vs `mock_template_sections` 139:4 vs `exam_descriptive_requirements` 205:131 |
| Stages | `exam_phases` vs `post_selection_stages` 047:31 |
| Vacancies | `exam_competition_metrics` vs `exam_cycle_streams.vacancy_count` vs `recruitments.total_vacancies` vs `vacancy_reservations` vs legacy `vacancies` |
| Cutoffs | `cutoff_by_category` vs legacy `cutoff_trend` vs `exam_documents` `cutoff_pdf` |
| Competition | legacy `applicant_count`/`selection_ratio` vs `exam_candidate_counts` |
| Syllabus | `syllabus_documents` vs `exam_documents` (`syllabus`) vs `document_assets` vs static `syllabus_index.json` |
| Topic-to-exam binding | coverage vs mentions |
| Pay | `posts.pay_level` vs `salary_details.pay_level` |
| Conducting body | `exam_families` vs `organizations` via `conducting_organization_id` |
| Alerting | `notification_alerts` vs `alert_events` vs `reminders` vs `notification_group_state` |
| Sources | `source_registry` vs legacy `scrape_sources` vs `pyq_sources` |

## §7 UNVERIFIED and unknowns

**Names and lines**

- `exam_descriptive_requirements.id` is cited at 205:132 from the DDL. Confirmed in the SQL check.
- `source_kind` on coverage and mentions is around 149:120-124 (approximate; not used in SQL).
- `recruitments.source_trust` is in no migration. Live existence is unknown.
- `exams.metadata` content is unknown.
- `AdminFixPanel` pay/vacancy coverage was not checked.

**RLS (no enabling statement in migrations 001–310; live state unknown)**

Tables: `recruitment_events`, `source_registry`, `alert_events`, `exam_registry_actions`, `recruitment_verification_reports`, `post_fees`, `scrape_runs`, `age_criteria`, `education_criteria`, `attempt_limits`, `age_relaxation_rules`, `vacancy_reservations`, `vacancies`, `salary_details`, `post_disability_requirements`, `certification_criteria`, `exam_patterns`, `post_selection_stages`.

**Fixtures**

- `22222222-…` is the renamed SSC CGL sandbox (`ssc-cgl-legacy-sandbox-do-not-use` per docs). In the SSC demo seed, `33333333-…` is a **cycle** id, not an exam id (`seeds/exam_intelligence_demo_ssc_cgl.sql:61`).
- The e2e fixture `e2e0e2e0-…` (`e2e-workspace-exam`, `seeds/e2e_workspace_fixtures.sql:27-29`) would pass the id filter. The SQL therefore adds `x.slug NOT LIKE 'e2e-%'`.
- Sandbox slugs (`%sandbox%`) are **not** excluded. The operator should check Q0.

**Only live data can answer**

1. Real ids and slugs for SSC CGL and NABARD. Whether migration 110's `ssc-cgl` row still exists.
2. `is_active` for the 244 drafts.
3. Which exams have cycle-specific phases rather than template phases only.
4. Per exam: verified cycles carrying `notification_date`, `application_end` and `exam_start`.
5. Share of `recruitments` with `exam_id` set. Recruitment-side D2/D4/D5/D6/D8/D11/D12/D13 reach the grid only through it.
6. Share of `recruitment_events` with `recruitment_id` NULL, broken down by `event_type`.
7. Whether any `exam_documents`, `exam_cycle_stream_eligibility`, `salary_details`, `attempt_limits`, `vacancies` or `reminders` rows exist.
8. Count of legacy `exam_competition_metrics` rows (`metric_kind IS NULL`). Whether demo rows `a000000b-%` exist on prod `upsc-cse`.
9. Whether any exam has prelims and mains `phase_cutoff` rows in the same year (the chart collision).
10. Count of verified `exam_eligibility_rules` rows with no `source_document_id` (the 110 seed).
11. Per-exam split of locked vs reviewed coverage.
12. Whether the scheduler is enabled in the deploy (deadline alerts).
13. Whether the CMS write routes are flag-enabled in production.

## §8 Validation

Recorded before commit.

```
V1  git status --porcelain
    ?? workbench/investigations/EI-INV-01_discovery.md
    ?? workbench/sql/EI-INV-01_operator.sql

V2  table/column tokens in SQL = 1163
    tokens with a verified `-- <migration>:<line>` cite = 851 (cited line contains the column/table name; 0 failures)
    tokens on `derived:` lines (subquery aliases g./f., sources cited inline) = 312
    later ADD/RENAME COLUMN on the same table after the cited file = 0 (two found and re-pointed: recruitments.publish_status → 009:65, source_registry.last_success_at → 022:32)

V3  grep -ciE 'INSERT|UPDATE|DELETE|ALTER|CREATE|DROP|TRUNCATE|GRANT|COMMIT' (whole-word) = 0
    first line `BEGIN TRANSACTION READ ONLY;`, last line `ROLLBACK;`

V4  §2 rows = 13; STATUS values ⊂ {LIVE, NOT-SURFACED, WRITE-ONLY, SCHEMA-ONLY, ABSENT, PARTIAL}
    LIVE=2 (D3, D10), WRITE-ONLY=1 (D2), PARTIAL=10
```
