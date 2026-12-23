# INV-MOCK-READY-01: why generated mocks say "This paper's pattern isn't ready"

**Scope.** This is an investigation only; no behaviour changes. The only new code is a read-only census script, `scripts/mock_ready_census.py`, with its tests.

**References.** Every `path:line` below refers to this PR's head, which is branched from `origin/main` at `eaad82b9`.

## 1. Summary

The Mocks page shows "This paper's pattern isn't ready for a mock yet." for any backend reason code that has no learner wording. It is a **fallback**, not a pattern check:
- The wording is `FALLBACK_WORDS` at `app/frontend/src/pages/study/mocks/GeneratedMockLauncher.jsx:34`.
- `reasonWords` (`GeneratedMockLauncher.jsx:36-43`) uses it for every code missing from `REASON_WORDS` (`:21-33`).

Four codes the backend sends have no wording, so each one shows the fallback:

| Code | Emitted at | Condition |
|---|---|---|
| `no_locked_coverage` | `app/backend/app/exam_intelligence/diagnostics.py:986-987` | The section has fewer than `_MIN_LOCKED_COVERAGE` (= 1, `app/backend/app/study_os/generated_mock_attempt.py:57`) locked `exam_topic_coverage` rows. That count is rows on the section plus phase-level rows (section NULL) (`diagnostics.py:940-965`). Bundle-driven General Awareness sections are exempt (`diagnostics.py:971-976, 985`). |
| `missing_structure` | `diagnostics.py:981-982` | Section `question_count` is NULL (`diagnostics.py:447-451`). Or no duration exists anywhere: none on the section, its paper or its phase (`diagnostics.py:459-467`). |
| `no_objective_sections` | `diagnostics.py:920-922`; `generated_mock_attempt.py:936-937` | Every section of the phase is descriptive. |
| `no_sections` | `diagnostics.py:920-922` | The phase has no sections. |

**NABARD Phase I.** Its full, short and adaptive cards show the fallback because at least one of the 8 objective sections has **no locked coverage** (`no_locked_coverage`). Section 4 sets out the evidence and ranks the other candidates. The most likely section is **General Awareness**:
- The locked-coverage subjects listed in the priming cover 7 subjects; the pattern has 8 objective sections, and GA is the one missing.
- The GA section's subject is `general-knowledge` (`cf18392b-…`). That slug does not resolve to the exempt GA family (`app/backend/app/study_os/subject_runtime_policy.py:78-107`).

**Topic practice still works** for a section such as Test of Reasoning. Topic readiness is judged **per section** (`generated_mock_attempt.py:1135-1171`). Full, short and adaptive need **every** objective section to pass (`app/backend/app/study_os/mock_modes.py:364-373`).

**RBI Grade B Phase I** has no committed section pattern. There is no pack under `workbench/pattern/packs/` for it; only `national-rbi-assistant` and `national-nabard-grade-a` have packs there. Its cards show three messages:
- the fallback, from `missing_structure`: `question_count` is NULL, so the card reads "0 questions"
- the marking message, from `negative_marking_missing`
- the timing message, from `duration_missing`

## 2. How a card gets its state: UI → API → backend

| Step | Where |
|---|---|
| The Mocks page calls `GET /api/study/mocks/generated/options?exam_id=…` | `GeneratedMockLauncher.jsx` (`api.get(...)`, mode cards at `:414`, `:423`, `:433`) |
| The route requires a signed-in user, is read-only, and calls `build_mode_options` | `app/backend/app/api/generated_mock.py:123-129` |
| Current cycle (CYC-SEL-1: a cycle with a year first, then status active > open > expected, then highest year) | `generated_mock_attempt.py:999-1015`; `app/backend/app/exam_intelligence/work_queue.py:463-495` |
| A retired exam gets no phases (Retire ≠ Archive) | `generated_mock_attempt.py:1022-1025`, `:481-489` |
| Descriptive sections are excluded; the rest are the objective sections | `generated_mock_attempt.py:1116-1121` |
| Per-section readiness verdict: pool from `published` rows only, ≥30 floor, ≥1 locked coverage row | `generated_mock_attempt.py:54-57`, `:1122-1130`; `diagnostics.py:835-1028` |
| Full, short and adaptive options | `generated_mock_attempt.py:914-944` (`_mode_option`), `:1173-1187` |
| Topic options, per section | `generated_mock_attempt.py:1133-1171` |
| A card that isn't ready shows `option.message` if there is one, otherwise `reasonWords(option.reasons)` | `GeneratedMockLauncher.jsx:97-102`; topic `:226` |
| Start (409) reasons are gathered the same way and shown through the same `reasonWords` | `app/frontend/src/pages/study/mocks/useGeneratedMockStart.js:11-16, 34`; `GeneratedMockLauncher.jsx:330, 401` |

**Per mode.** `mock_modes.section_status` (`mock_modes.py:325-361`) keeps only the *blocking* verdict reasons:
- the structural codes: `no_sections`, `no_objective_sections`, `missing_structure`, `no_locked_coverage` (`mock_modes.py:73`)
- the marking codes (`app/backend/app/study_os/marking.py:33-39`)
- `thin_mcq_pool`, for the **full** mock only (`mock_modes.py:348-349`)

It then adds `pool_below_target` when the usable pool is below the mode's target (`mock_modes.py:351-353`). The time limit adds `duration_missing` (`mock_modes.py:262`, `:270-271`, `:294-296`, `:310-311`). `outcome_for` makes the mode `blocked` or `thin_bank` when any reason is left (`mock_modes.py:364-373`).

**Adaptive.**
- It copies the short mock's targets, time and readiness (`mock_modes.py:144-145, 263-264`).
- If the short mock is not ready, adaptive returns the short mock's reasons unchanged (`generated_mock_attempt.py:957-958`). That is why NABARD's adaptive card shows the same fallback.
- Only when the short mock is ready does adaptive add its own reasons:
  - `adaptive_cold_start`: the **calling user** has answered fewer than 30 questions on the exam (`generated_mock_attempt.py:959-961`; `app/backend/app/study_os/adaptive_signals.py:42`).
  - `adaptive_no_eligible_section` (`generated_mock_attempt.py:962-968`).
- Both come with an explicit message (`generated_mock_attempt.py:509-520, 969-972`). For a new user, "adaptive not offered" is the expected answer, and it is its own reason.

## 3. Message → reason code → condition

| Learner message (FE) | Codes | Condition (backend) | Modes |
|---|---|---|---|
| "This paper's pattern isn't ready for a mock yet." (fallback, `GeneratedMockLauncher.jsx:34`) | `no_locked_coverage` | No locked coverage row on the section or on the phase (`diagnostics.py:963-965, 985-987`). | full, short, adaptive (inherited), topic (that section) |
| same | `missing_structure` | `question_count` NULL, or no section / paper / phase duration (`diagnostics.py:447-467, 981-982`). | all four |
| same | `no_objective_sections` | Every section of the phase is descriptive (`diagnostics.py:903-922`; `generated_mock_attempt.py:936-937`). | full, short, adaptive; the topic list is empty |
| same | `no_sections` | The phase has no `exam_phase_sections` rows (`diagnostics.py:920-922`). | full, short, adaptive |
| "Not enough practice questions for this mock yet." | `pool_below_target` | Usable `published` pool (same tier, then other-tier fill) below the mode's target (`mock_modes.py:351-353`; `generated_mock_attempt.py:54`). | full, short, adaptive, topic (target 10, `generated_mock_attempt.py:1138-1141`) |
| same | `thin_mcq_pool` | Section pool below 30 (`diagnostics.py:988-989`; `generated_mock_attempt.py:56`). | full only (`mock_modes.py:348-349`) |
| same | `selection_below_question_count` | Pool covers the target but selection returned fewer: source mix (`app/backend/app/study_os/mock_blueprint_selection.py:927`; `mock_modes.py:354-355`). | start (409) only |
| "The exam's timing for this paper isn't available yet." | `duration_missing` | No section duration, no paper duration, and either no phase duration or a descriptive section was excluded (`mock_modes.py:203-208, 211-222, 225-241, 262`). | full, short, adaptive, topic |
| "The marking scheme for this paper isn't available yet." | `marks_missing` | No per-question marks from the section or from phase marks ÷ questions (`marking.py:135-141`). | all |
| same | `negative_marking_missing` | Section and phase negative marking both missing. This fails closed: there is no default penalty (`marking.py:143-149`). | all |
| same | `negative_marking_invalid` | Negative marking that does not parse (`marking.py:150-158`). | all |
| "Marks vary by question in this paper, so it can't be mocked yet." | `marks_per_question_varies` | `metadata.marks_per_question_varies` is true (`marking.py:127-132`; `diagnostics.py:486`). | all |
| "This paper mixes written and objective answers, so it can't be mocked here." | `mixed_section_unsupported` | The section's own answer mode is `mixed` (`marking.py:121-126`). | all |
| "Answer N more questions on this exam (a Short mock is a good start)" (backend `message`) | `adaptive_cold_start` | The calling user has fewer than 30 answered (`adaptive_signals.py:42`; `generated_mock_attempt.py:959-961`). | adaptive |
| "Not enough questions per topic for this exam yet" (backend `message`) | `adaptive_no_eligible_section` | No section passes the adaptive eligibility check (A10) (`generated_mock_attempt.py:962-968`). | adaptive |
| (no Mocks card) | none: `retired: true`, or `phases: []` | `exams.is_active = false` (`generated_mock_attempt.py:1022-1025`), or the current cycle has no phases (`:1014-1027`). | all |

Two interactions explain mixed messages:
- **A section with no duration anywhere shows two messages.** It gets `missing_structure`, which shows the fallback (`diagnostics.py:467, 981-982`). It also gets `duration_missing` from the time limit, which shows the timing message. RBI Grade B shows both.
- **"N questions · T min" can show on a card that is not available.** The figures are the mode's targets and time, computed whatever the readiness (`generated_mock_attempt.py:938-943`; `GeneratedMockLauncher.jsx:82-86`). So NABARD's "200 questions · 2 h" means the pattern counts and the phase duration resolved. It does not mean the mode is offered.

## 4. NABARD Grade A Phase I: ranked causes

**What we know.**
- Full mode shows "200 questions · 2 h"; short and adaptive show "50 questions · 30 min".
- All three show the fallback message. Topic practice is ready for Test of Reasoning.
- Locked coverage by subject: ARD 109, CK 32, Decision Making 16, ESI 134, EN 21, QA 24, GIR 22.

**The pattern pack.** `workbench/pattern/packs/national-nabard-grade-a/2025-phase-i.json` lists 8 objective sections, totalling 200 questions:
- Test of Reasoning 20
- English 30
- Computer Knowledge 20
- Quantitative Aptitude 20
- Decision Making 10
- General Awareness 20, on subject `cf18392b-3ee8-4046-b6bf-8a0b415bf209` (`general-knowledge`)
- ESI 40
- ARD 40

The phase has `duration_mins` 120 and `negative_marking` 1/4 on every section.

**Ruled out by the observations.** These are ruled out by what the cards show, before any SQL:
- **Marking codes:** these would show the marking message, which is not shown. A section with NULL negative marking falls back to the phase value (`marking.py:143-145`), and the pack sets both.
- **`duration_missing`:** this would show the timing message, which is not shown. The card's "2 h" comes from the phase duration (`mock_modes.py:221-222`). Sections without their own duration take the phase's (`diagnostics.py:463-464`), so there is no `missing_structure` from duration either.
- **`missing_structure` from a NULL `question_count`:** a NULL count is read as 0 (`mock_modes.py:80-84, 143`), so the full card would read less than 200. It reads exactly 200.
- **`no_sections` / `no_objective_sections`:** the topic card lists sections, so the phase has objective sections.
- **Cycle status `completed`:** the cycle is picked by CYC-SEL-1 rule 1 (`work_queue.py:469-482`). The cards show this phase's figures, so the current cycle is the one with phases.
- **Blueprint template missing:** `build_mode_options` never reads blueprints or templates (`generated_mock_attempt.py:976-1190`).
- **Section total ≠ phase total:** no readiness check compares them. Phase totals are used only as the marks fallback (`marking.py:136-139`).
- **A section with zero pool:** this gives `pool_below_target` / `thin_mcq_pool`, which show "Not enough practice questions". That message can show *alongside* the fallback, but it never causes it.

That leaves `no_locked_coverage` as the only fallback code that fits.

| Rank | Cause | Evidence | Fits? |
|---|---|---|---|
| 1 | **General Awareness section has 0 locked coverage** → `no_locked_coverage` (`diagnostics.py:986-987`) | The coverage list names 7 subjects for 8 sections, and GA is absent. COV-BANK-1's catalogue (`workbench/catalogs/cov_bank_1_topics.json`) covers the 7 banking exams, not NABARD. `general-knowledge` is not in `_SLUG_FAMILY` (`subject_runtime_policy.py:96-107`), so GA is exempt only if its `subject_group` is `general-awareness` / `general_awareness` / `current-affairs` / `ssc-cgl` (`:78-94`). | Yes. It blocks full, short and adaptive (all sections must pass) and not the Reasoning topic. |
| 2 | **Coverage rows sit on a different section of the phase.** For example, all ESI rows were placed on the ARD `section_id`, leaving ESI at 0. | Coverage is counted per `section_id` (`diagnostics.py:963-965`), and the priming gives counts per subject, not per section. | Yes. Same symptom, a different section. |
| 3 | **Coverage on the GA section exists but is not `locked`** (`pending_review` / `reviewed`). | Only `locked` counts (`diagnostics.py:64, 963-965`). | Yes. Same symptom. |
| 4 | **A section with no `subject_id` and no `exam_phase_section_subjects` mapping.** | Its coverage can still be section-attributed, so this alone does not give the fallback. It does give pool 0 (`diagnostics.py:959-962`). | Only together with 1–3. |

### Read-only SQL for the operator (one statement per block)

Phase I sections, with their structure as the readiness check reads it:

```sql
select s.id as section_id, s.section_label, s.sort_order, s.subject_id, sub.slug, sub.subject_group,
       s.question_count, s.marks, s.duration_mins, s.negative_marking,
       s.metadata->>'answer_mode' as answer_mode,
       p.id as phase_id, p.duration_mins as phase_duration, p.negative_marking as phase_negative_marking
from exam_phase_sections s
join exam_phases p on p.id = s.exam_phase_id
left join subjects sub on sub.id = s.subject_id
where p.id::text like '5208a806%'
order by s.sort_order;
```

Locked coverage per section, including phase-level rows. This tests causes 1 and 2:

```sql
select coalesce(s.section_label, '(phase-level, section_id null)') as section_label,
       c.section_id, count(*) filter (where c.reviewer_status = 'locked') as locked,
       count(*) as all_rows
from exam_topic_coverage c
left join exam_phase_sections s on s.id = c.section_id
where c.exam_phase_id::text like '5208a806%'
group by s.section_label, c.section_id
order by s.section_label;
```

Sections with **no** locked coverage. A section listed here blocks the full, short and adaptive mocks:

```sql
select s.id as section_id, s.section_label
from exam_phase_sections s
where s.exam_phase_id::text like '5208a806%'
  and coalesce(s.metadata->>'answer_mode', 'objective') <> 'descriptive'
  and not exists (
    select 1 from exam_topic_coverage c
    where c.reviewer_status = 'locked'
      and c.exam_phase_id = s.exam_phase_id
      and (c.section_id = s.id or c.section_id is null)
  );
```

Coverage on the GA section in any status. This tests cause 3:

```sql
select c.reviewer_status, count(*)
from exam_topic_coverage c
join exam_phase_sections s on s.id = c.section_id
where s.exam_phase_id::text like '5208a806%' and s.section_label = 'General Awareness'
group by c.reviewer_status;
```

The GA subject's family inputs. They decide whether the section is exempt:

```sql
select id, slug, subject_group from subjects where id = 'cf18392b-3ee8-4046-b6bf-8a0b415bf209';
```

Subject mapping per section. This tests cause 4:

```sql
select m.section_id, s.section_label, m.subject_id, m.is_primary
from exam_phase_section_subjects m
join exam_phase_sections s on s.id = m.section_id
where s.exam_phase_id::text like '5208a806%'
order by s.sort_order;
```

Cycle and phase identity. This confirms the current cycle is `d87b89dd` and that it holds this phase:

```sql
select c.id as cycle_id, c.year, c.status, p.id as phase_id, p.phase_name
from exam_cycles c
left join exam_phases p on p.exam_cycle_id = c.id
where c.exam_id = (select exam_id from exam_phases where id::text like '5208a806%' limit 1)
order by c.year desc nulls last, p.phase_order;
```

The census (section 5) answers the same questions over the API in one run, per section: locked coverage, verdict, pool and marking.

## 5. Census script: runbook

`scripts/mock_ready_census.py` makes GET requests only. Its client refuses every other verb (`ReadOnlyApi`; tested in `app/backend/tests/ops/test_mock_ready_census.py::test_read_only_client_refuses_writes`). It uses the same auth, `/api/health` wake and paging as `scripts/cov_ssc_1.py`, through `scripts/cov_resect_1.py`.

In PowerShell, after setting the token:

```bash
python scripts/mock_ready_census.py
```

```bash
python scripts/mock_ready_census.py --exam national-nabard-grade-a --exam rbi-grade-b
```

**Inputs.**
- The token comes from `CCP_ADMIN_JWT`; the API base is `CCP_API_BASE`, defaulting to the demo API.
- `--all` takes every exam instead of only those with locked coverage.
- `--out-dir` defaults to `mock_ready_census_out`.

**Reads.**
- the exam list
- the count of locked coverage rows per exam (`limit=1`, `total` only)
- the learner options endpoint: exactly what the Mocks page shows
- the admin mock-readiness report with `selectable_status=published`, giving per-section structure, coverage and marking

**Outputs.**
- `census.csv`: one row per (exam, phase, mode, section). Columns:
  - mode level: `offered`, `reasons`, `learner_message`, `fallback`, `question_count`, `time_limit_mins`
  - section level: `target`, `usable_pool`, `section_reasons`, `pattern_question_count`, `locked_coverage`, `verdict`, `negative_marking`, `marks_per_wrong`, `duration_source`, `missing_structure`
- `census.txt`: each exam and phase with each mode's state and learner wording; a reason-code tally that marks codes with no wording; and every row that shows the fallback.

**Caveats.**
- **Adaptive reflects the admin user's own history.** `adaptive_cold_start` is labelled "[admin user's own history]" and says nothing about the exam.
- **The census mirrors the launcher's wording table.** A test fails if the two drift (`test_reason_words_mirror_the_launcher`).

## 6. Expected state by exam family, and what the census must confirm

| Family | Expected (from code + known facts) | The census must confirm |
|---|---|---|
| SSC (CGL, CHSL, CPO, MTS, GD) | Coverage and packs are live. A GA section on a GA-family subject is exempt from coverage and the ≥30 floor (`diagnostics.py:971-976`), but **not** from `pool_below_target` (`mock_modes.py:351-353`). Full and short are ready only if the GA section's `published` pool covers its target; otherwise they show "Not enough practice questions". Topic sections are ready per section. Adaptive gives cold start for a new user. | Each GA section's `usable_pool` against `target`; no `fallback` rows. |
| UPSC CDS / NDA | Objective, with negative marking in the pattern. Expected ready where pools ≥ target. | No `negative_marking_missing`; pool per section. |
| UPSC CAPF / IFoS | Phases with only descriptive sections → `no_objective_sections` → fallback (`generated_mock_attempt.py:936-937`). A mixed phase excludes its descriptive sections, so the phase duration cannot be used (`mock_modes.py:203-208`): `duration_missing` unless the objective section has its own or a paper duration. | Which phases show `no_objective_sections` and `duration_missing`. |
| UGC NET | No negative marking. A pattern value of "nil" / "none" / "no" parses as zero (`marking.py:44`). A NULL value fails closed with `negative_marking_missing` → the marking message. | `negative_marking` column per section. |
| Banking (IBPS PO, IBPS Clerk, IBPS RRB OA, IBPS RRB Officer, RBI Assistant, SBI Clerk, SBI PO) | The GA and CK pools were 0 → `pool_below_target` and, for full, `thin_mcq_pool`. Once the CNT-BANK-1 / FACT-BANK-1 import lands, the GA and CK pools grow. **Only `published` rows count** (`generated_mock_attempt.py:54`); rows that are only `verified` will not move these cards. | `usable_pool` for the GA and CK sections against `target`, before and after the import is published. |
| NABARD Grade A | Phase I: the fallback until every objective section has locked coverage (section 4). Phase II (`2025-phase-ii.json`): one objective section (30 questions, own 30 min, 1/4) among descriptive sections. It is timed by its own duration; it needs locked coverage on that section. | Phase I: `locked_coverage` = 0 on which section. Phase II: same column. |
| Regulatory (RBI Grade B, SEBI, PFRDA, IFSCA, …) | RBI Grade B Phase I has no committed section pattern: `missing_structure` + `negative_marking_missing` + `duration_missing`, 0 questions, on all four cards. SEBI Phase I uses paper timing (`mock_modes.py:21-34`) and is expected to resolve its time. | Per exam, which of the three pattern codes appear; `question_count` 0 marks a missing pattern. |

## 7. Decisions (locked 2026-12-23)

John locked all seven as recommended on 2026-12-23. None is implemented in this PR; each is carried out by the follow-up ticket named in the table at the end of this section.

1. **Wording for codes that have none.** Add `REASON_WORDS` entries:
   - `no_locked_coverage` → "Not enough practice questions for this mock yet."
   - `no_objective_sections` → "This paper has only written answers, so it can't be mocked here."
   - `missing_structure` and `no_sections` keep the fallback.

   **Locked.** The fallback then means only "the pattern itself is incomplete", which is true. This is a frontend-only change.
2. **NABARD Phase I GA.** Lock coverage rows on the NABARD Phase I General Awareness section through a COV ticket, using the same rules as COV-BANK-1.

   **Locked: lock coverage on the section, not the alternative.** The alternative is mapping `general-knowledge` to the GA family. That would exempt the section from coverage, but the GA family means bundle-sourced current affairs, which static GK is not.
3. **All-or-nothing full and short mocks.** Keep it: one blocked section blocks the full, short and adaptive mocks (`mock_modes.py:364-373`). Topic practice stays the per-section route.

   **Locked: keep.**
4. **Admin readiness pool status.** Change the default `selectable_status` of `GET /api/admin/exam-intelligence/exams/{exam}/mock-readiness` from `["verified", "published"]` (`app/backend/app/api/admin_exam_intelligence.py:2876`) to `["published"]`. That matches what the learner path draws (`generated_mock_attempt.py:54`); today the admin console can say ready while learners see "Not enough practice questions".

   **Locked.**
5. **Double message for a missing duration.** Stop adding `duration_mins` to `missing` (`diagnostics.py:465-467`). A section with no time anywhere then shows only the timing message, because `duration_missing` already blocks it (`mock_modes.py:367`).

   **Locked.**
6. **RBI Grade B Phase I pattern.** Commit its section pattern pack (counts, marks, 1/4 negative marking, timing) through the existing pattern-pack flow, as a separate ticket.

   **Locked.**
7. **Adaptive cold start.** Keep the 30-answer rule (A5) and the explicit message.

   **Locked: keep.**

| Decision | Follow-up | Kind |
|---|---|---|
| 1 | Add `REASON_WORDS` entries for `no_locked_coverage` and `no_objective_sections` | Frontend copy |
| 2 | COV ticket: lock coverage on the NABARD Phase I General Awareness section | Coverage data (operator) |
| 3 | None: current behaviour stays | — |
| 4 | Change the admin mock-readiness default `selectable_status` to `["published"]` | Backend read default |
| 5 | Drop `duration_mins` from `missing` in `section_structure_completeness`, which only `duration_missing` then reports | Backend readiness |
| 6 | Pattern-pack ticket for RBI Grade B Phase I | Pattern data |
| 7 | None: current behaviour stays | — |
