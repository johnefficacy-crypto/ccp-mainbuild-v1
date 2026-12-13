# Runbook: SSC family syllabus coverage on their papers (COV-SSC-1)

## Why

An exam's scope is its locked `exam_topic_coverage` rows that carry `exam_phase_id` and `section_id`. The roadmap
groups those rows by paper (SYL-GROUP-1). The five SSC exams have pattern packs loaded (operator-verified
2026-12-13), but none has syllabus coverage on its sections:

| exam | cycle | phases with sections |
|---|---|---|
| SSC CGL 2026 | `0645349b-d6a6-4a8b-bb70-3c339f0dafb8` | Tier I; Tier II (`c1f89102-8de5-4581-9419-39f5cb40a417`) |
| SSC CHSL 2026 | `748d753e-c69c-4e7f-8cf4-d11ddc12c000` | Tier I (`9b269f59-2393-493c-88f3-31eda457897b`); Tier II (`fe0f9c54-8ceb-40b5-a0fd-ca58d4e833c2`) |
| SSC CPO 2026 | `859ab1f6-184f-48b3-ad96-638004a7f0db` | Paper I (`c2e88d96-5bab-48d8-9b36-8e4a600e26e4`); Paper II (`40a9fd92-1e6f-4edb-bbfb-dea116be72cd`) |
| SSC MTS 2025 | — | CBT (`d4b0dc76-fb69-428b-b509-22fca6c243a7`) |
| SSC GD 2026 | — | CBT (`e7fed929-49e8-4d17-a03a-c0841c48779a`) |

SSC CGL already holds 69 locked microtopic rows (QRE), placed on Tier I by COV-RESECT-1. This batch replaces
them with topic-level rows.

## Decisions (locked 2026-12-13)

- **Topic-level coverage on the shared parents** (the COV-CSAT-1 pattern). Covering a parent topic brings all of
  its microtopics into the roadmap.
- **R1. One row per phase.** A topic gets one locked row on each phase of the exam's current cycle that has a
  section mapping its subject.
  - Within the phase, the section is chosen by W1: the section whose primary subject is the topic's subject
    first, then the lowest `sort_order`, then the section id. Only objective sections are candidates.
  - A topic with no candidate on any phase is reported as UNPLACED, and nothing is created for it.
- **W4.** Topics with no practice questions are covered anyway: Computer Knowledge and Non-verbal Reasoning.
- **No descriptive writing.** Essay, Précis, Letter and Report, Paragraph, Comprehension and Summary, and
  Situation Analysis are not covered for SSC. The SSC packs have no descriptive sections.
- **Topic lists** live in `workbench/catalogs/cov_ssc_1_topics.json`. Each list applies to every phase of that exam
  that has a matching section.

  | exam | QA | GIR | ENG | GK | CK |
  |---|---|---|---|---|---|
  | CGL, CHSL, CPO | all 11 | 9 from Batch SSC + Non-verbal Reasoning = 10 | 8: all but Workplace and Interpersonal Communication, plus Grammar (COV-SSC-1-FIX1) | all 7 | all 6, only where a Computer Knowledge section exists |
  | MTS | 9 (all but Algebra, Trigonometry) | Series, Coding-Decoding, Analogy and Classification, Direction and Distance + Non-verbal Reasoning = 5 | Vocabulary, Error Spotting, Fill in the Blanks, Sentence Improvement, Reading Comprehension | History, Geography, Indian Polity and Constitution, Indian Economy, General Science | — |
  | GD | Number System, Simplification, Percentage, Ratio and Proportion, Profit and Loss, Geometry and Mensuration, Speed Time and Distance, Time and Work | Analogy and Classification, Series, Coding-Decoding, Direction and Distance + Non-verbal Reasoning = 5 | Reading Comprehension, Vocabulary, Error Spotting, Fill in the Blanks | all 7 | — |

  - Each name resolves live by (subject slug, exact name, `parent_topic_id IS NULL`). Any miss, duplicate or
    inactive match **STOPs** the script. The data file uses the live names, so it reads "Speed, Time and Distance"
    and "Hardware, Peripherals and Storage".
- **CGL's microtopic rows.** After the new topic-level rows lock, the script rejects:
  - each locked CGL microtopic row whose top-level topic now has a locked row on the **same** phase. Its notes
    read `COV-SSC-1 superseded by topic row`;
  - each one whose top-level topic belongs to a listed subject but is in no CGL list (Puzzles, Seating
    Arrangement, Inequalities, Workplace and Interpersonal Communication, the descriptive-writing topics). Its
    notes read `COV-SSC-1 parent topic not on the SSC CGL syllabus`.

  Any other locked CGL microtopic row **STOPs** the plan and is listed. Examples: a row on a phase where its
  covered parent gets no row, or a row under another subject.
- **Out of reach** in this batch: CGL Tier II Paper-II Statistics and Paper-III (no sections), Hindi (no subject),
  banking and RRB exams.

## Tool

`scripts/cov_ssc_1.py` reuses `scripts/cov_resect_1.py`: the HTTP client, stable paging, the world load and the W1
section choice. It calls only the deployed backend's admin API and uses the standard library only.

| step | endpoint | note |
|---|---|---|
| structure | `GET /api/admin/exam-intelligence/exams/{exam_id}/placement-structure` | cycles, current cycle (`select_current_cycle`, CYC-SEL-1 rule), phases, sections and their subjects |
| create | `POST /api/admin/exam-intelligence-cms/exam-topic-coverage` | `exam_id`, `exam_phase_id`, `section_id`, `topic_id`, `source_basis = official_syllabus`, `metadata.ticket = "COV-SSC-1"`. Lands at `pending_review`. The endpoint checks that the section is on the phase. `exam_cycle_id` is not written, as in COV-RESECT-1 |
| status | `PATCH /api/admin/exam-intelligence/topic-coverage/{id}/review` | `reviewed`, then `locked`; `rejected` for the CGL microtopic rows |
| notes | `PATCH /api/admin/exam-intelligence/topic-coverage/{id}` | `review_notes`: `COV-SSC-1 2026-12-13` on new rows; the reject notes above |

### Ordering and resuming

- All creates and resumes run first, across `--workers N` threads. The script then reads the locked rows again.
  A "superseded" microtopic row is rejected only if its parent's topic row is now locked on that phase. If that
  create failed, the microtopic row stays locked and the next plan picks it up again.
- An existing row on (exam, phase, topic) is skipped. A row of this ticket left short of `locked` is resumed.
  A `rejected` row is never brought back.
- After a partial run the plan has changed, so `--live` refuses on the sha check. Run the dry run again, review
  it, then run `--live` again. Only the remaining work is planned.

## Current cycle per exam (P3)

The script plans on the exam's current cycle, as the server's `select_current_cycle` resolves it. It never plans on
the pack's cycle by name. The repo's cycle records (`workbench/cycles/CYC-DATA-1_cycles.csv`,
`existing_cycles.csv`) give:

| exam | cycles with a year | year-less placeholder | current |
|---|---|---|---|
| CGL | 2026 active, 2025…2020 completed | `ee501c4a` Annual | **2026** (the pack's cycle) |
| CHSL | 2026 closed, 2025…2020 completed | `695a5d6a` Annual | **2026**: highest year among equal status priority |
| CPO | 2026 active, 2025…2020 completed | `f8a915bd` Annual / periodic | **2026** |
| MTS | 2025…2020 completed | `dc5d0a22` Annual | **2025** (the pack's cycle) |
| GD | 2026…2021 completed | `bea9b7c0` Annual / periodic | **2026** (the pack's cycle) |

The repo has no MTS 2026 or GD 2027 cycle. If one exists live, it is current and has no sections. The dry run then
reports every topic of that exam as UNPLACED with the reason `current cycle has no sections` and creates nothing.
**Stop** and ask before going live in that case.

## Preconditions

- `ADMIN_STUDY_OS_ENABLED` is on for the deployed backend. The CMS endpoints return 404 otherwise.
- An admin JWT with `exam_intelligence.cms` (CMS reads and create) and `exam_intelligence.review` (structure,
  status, notes, snapshot compute). `super_admin` has all of them.
- CAT-WAVE1-1 has run, so GIR › Non-verbal Reasoning exists live (`175f9260-6e16-46da-90c9-dde69f08009f`).
- CYC-SEL-1 (#1358) is deployed.
- Python 3.10+ on the operator machine.

## Steps (PowerShell)

1. **Wake the backend and load a token.** The script also polls `/api/health` first, because of the Render cold
   start.
   ```powershell
   . D:\GovtExamAgent\Set-CcpToken.ps1; Set-CcpToken
   Invoke-RestMethod "$env:CCP_API_BASE/api/health"
   ```

2. **Dry run** (the default). It writes nothing to the backend.
   ```powershell
   python scripts\cov_ssc_1.py
   ```
   It writes three files to `cov_ssc_1_out\`:
   - `plan.txt`: per exam, the current cycle (id, year, status) and the counts to create, resume, already done,
     skipped and unplaced. Then rows per "phase · section", each skipped row with its reason, UNPLACED topics
     grouped by subject with the reason, and the CGL microtopic rejects by reason and parent. A TOTAL line ends
     the file.
   - `plan.csv`: one line per action, with these columns: `exam_slug`, `action`, `coverage_id`, `topic_id`,
     `topic_name`, `subject`, `parent_topic`, `phase_id`, `phase`, `section_id`, `section`, `steps`, `reason`.
   - `plan.json`: the actions and their sha256.

   A STOP (exit 3) prints its reason and writes nothing. It is either a topic that did not resolve, or a CGL
   microtopic row that is neither superseded nor excluded. Fix it in the CMS, or bring the list back for a
   decision.

3. **Review the plan** against the expected shape below. Stop and ask if it differs for a reason you cannot
   explain.

4. **Live run.**
   ```powershell
   python scripts\cov_ssc_1.py --live --workers 8
   ```
   - The script refuses (exit 3) if the plan rebuilt from live data has a different sha256 from the latest
     `plan.json`. Run step 2 again and review the new plan.
   - At the end it reads everything again. It prints how many rows are still to create, resume and reject.
     Expect 0, 0 and 0. Only the expected UNPLACED topics are left.
   - Exit code 4 means something failed. The failures are listed. Fix the cause, then run step 2 and step 4
     again.

5. **Recompute score snapshots per phase**, as in COV-RESECT-1 step 6 (R4). Do this for every phase that got
   rows: CGL Tier I and Tier II, CHSL Tier I and Tier II, CPO Paper I and Paper II, MTS CBT, GD CBT.
   ```powershell
   $h = @{Authorization = "Bearer $env:CCP_ADMIN_JWT"}
   Invoke-RestMethod -Method Post -Headers $h -ContentType 'application/json' `
     -Body (@{exam_phase_id = '<phase id>'} | ConvertTo-Json) `
     "$env:CCP_API_BASE/api/admin/exam-intelligence/exams/<exam id>/score-snapshots/compute"
   ```
   - Take the phase ids from `plan.csv` (`phase_id` of the `create` lines) or from `placement-structure`.
   - The endpoint writes **draft** snapshots. Lock each through
     `PATCH /api/admin/exam-intelligence/score-snapshots/{id}/review`, as in
     `docs/runbooks/regenerate-exam-coverage.md`.
   - **Do not recompute exam-wide snapshots** (no `exam_phase_id`).

6. **Verify in SQL** (read-only, Supabase SQL editor). Record the output as the gate's evidence.

```sql
begin read only;

-- 1. Locked rows per exam · phase · section (compare with the expected shape).
select e.slug, p.phase_name, p.phase_order, s.section_label, count(*) as locked_rows,
       count(*) filter (where c.metadata->>'ticket' = 'COV-SSC-1') as cov_ssc_1_rows
from public.exam_topic_coverage c
join public.exams e on e.id = c.exam_id
left join public.exam_phases p on p.id = c.exam_phase_id
left join public.exam_phase_sections s on s.id = c.section_id
where c.reviewer_status = 'locked'
  and e.slug in ('national-ssc-combined-graduate-level-cgl','national-ssc-combined-higher-secondary-level-chsl',
                 'national-ssc-cpo-delhi-police-capf-sub-inspector','national-ssc-multi-tasking-staff-mts-havaldar',
                 'national-ssc-gd-constable')
group by 1, 2, 3, 4
order by 1, 3 nulls first, 4;

-- 2. COV-SSC-1 rows: all locked, notes set, section on the row's phase, topic-level (expect 0 bad).
select count(*) as rows,
       count(*) filter (where c.reviewer_status <> 'locked') as not_locked,
       count(*) filter (where c.review_notes is distinct from 'COV-SSC-1 2026-12-13') as wrong_notes,
       count(*) filter (where s.exam_phase_id is distinct from c.exam_phase_id) as section_off_phase,
       count(*) filter (where t.parent_topic_id is not null) as not_topic_level
from public.exam_topic_coverage c
join public.topics t on t.id = c.topic_id
left join public.exam_phase_sections s on s.id = c.section_id
where c.metadata->>'ticket' = 'COV-SSC-1';

-- 3. No topic holds two locked rows on one phase (expect 0 rows).
select c.exam_id, c.exam_phase_id, c.topic_id, count(*)
from public.exam_topic_coverage c
where c.reviewer_status = 'locked' and c.exam_phase_id is not null
group by 1, 2, 3 having count(*) > 1;

-- 4. SSC CGL microtopic rows: rejected as planned, none left locked (expect locked = 0).
select c.reviewer_status, c.review_notes, count(*)
from public.exam_topic_coverage c
join public.exams e on e.id = c.exam_id
join public.topics t on t.id = c.topic_id
where e.slug = 'national-ssc-combined-graduate-level-cgl' and t.parent_topic_id is not null
group by 1, 2 order by 1, 2;

rollback;
```

7. **Roadmap check.** Open a CHSL Tier I plan as a learner. The roadmap groups the topics under the four Tier I
   papers. Every Quantitative Aptitude parent sits under "Quantitative Aptitude", with its microtopics inside it.
   Non-verbal Reasoning sits under "General Intelligence". No topic appears twice. Computer Knowledge appears only
   on a Tier II plan, under "Computer Knowledge Test".

## Expected shape

Read this against `plan.txt`. The script does not check these numbers. They assume each exam's current cycle is the
pack's cycle (see P3), and come from the pack sections in `workbench/pattern/packs/*ssc*`.

| exam · phase | section → rows | total |
|---|---|---|
| CGL Tier I | General Intelligence and Reasoning 10 · General Awareness 7 · Quantitative Aptitude 11 · English Comprehension 8 | 36 |
| CGL Tier II | Mathematical Abilities 11 · Reasoning and General Intelligence 10 · English Language and Comprehension 8 · General Awareness 7 · Computer Knowledge Test 6 | 42 |
| CHSL Tier I | English Language 8 · General Intelligence 10 · Quantitative Aptitude 11 · General Awareness 7 | 36 |
| CHSL Tier II | Mathematical Abilities 11 · Reasoning and General Intelligence 10 · English Language and Comprehension 8 · General Awareness 7 · Computer Knowledge Test 6 | 42 |
| CPO Paper I | General Intelligence and Reasoning 10 · General Knowledge and General Awareness 7 · Quantitative Aptitude 11 · English Comprehension 8 | 36 |
| CPO Paper II | the same four sections | 36 |
| MTS CBT | Numerical and Mathematical Ability 9 · Reasoning Ability and Problem Solving 5 · General Awareness 5 · English Language and Comprehension 5 | 24 |
| GD CBT | General Intelligence and Reasoning 5 · General Knowledge and General Awareness 7 · Elementary Mathematics 8 · English/ Hindi 4 | 24 |
| **total** | | **≈ 276** |

- **UNPLACED.** CPO's 6 Computer Knowledge topics: CPO has no Computer Knowledge section. Nothing else is
  expected.
- **Skipped.** Expected 0. A topic-level row already on a phase (from earlier manual work) shows here with its id
  and status.
- **COV-SSC-1-FIX1 re-run.** COV-SSC-1 ran live on 2026-12-13: 270 created, 69 rejected. The first run rejected CGL's
  microtopic row "Spelling" as excluded, because its parent, english-language › Grammar
  (`c4b8ebe3-3173-4864-9e04-16ab99470c6e`), was in no list. FIX1 adds Grammar to the CGL, CHSL and CPO English
  lists. A re-run against that live state should:
  - create **6** rows, Grammar on each English section: CGL Tier I and Tier II, CHSL Tier I and Tier II, CPO Paper I
    and Paper II;
  - show every other row as already done and the 69 rejected rows as already rejected;
  - reject nothing.

  The rejected Spelling row stays rejected. The new topic-level Grammar row covers it. A fresh run on an exam with
  no coverage gives the 276 rows in the table above.
- **CGL rejects.** Every one of the 69 COV-RESECT-1-placed microtopic rows is rejected:
  - "superseded" for the QA, GIR, ENG and GK parents on the list;
  - "excluded" for Puzzles, Seating Arrangement, Inequalities, Workplace and Interpersonal Communication, and any
    descriptive-writing parent.

  Any COV-RESECT-1 R1 copy of those rows on Tier II follows the same rule.

## Generated mocks for these phases (P4, report only)

The pattern-pack `status` showed a generated-mock pool of 0 SHORT for every section of CHSL Tier I, CPO Paper I, MTS
CBT and GD CBT. The same subjects had real pools on CHSL Tier II and CGL Tier II. That 0 is a stale snapshot of the
check, not the live pool:

- The check computes the pool once, at check time, from the generated-mock base pool
  (`app/backend/app/exam_intelligence/pattern_packs/importer.py:225-238` `_base_pool` → `importer.py:276-294`
  `_pool_split`).
- Authored QA, GIR, ENG and GK rows have `exam_id` NULL. They reach an exam only through the body-agnostic rule:
  the subject must be in that exam's existing `exam_phase_sections`
  (`app/backend/app/exam_intelligence/authored_scope.py:287-316` `agnostic_subject_ids_for_exam`, used by
  `diagnostics.py:199` `authored_pool_rows`).
- The first pack checked for an exam ran before any of that exam's sections existed, so the authored pool was empty
  and every section read 0. That was CHSL Tier I, CPO Paper I, and the single MTS and GD packs. A pack checked after
  the first one committed (CHSL Tier II, CGL Tier II) saw the sections and read the real pool.
- The report is never recomputed after commit. `refresh` re-stores the plan only for a `ready` import
  (`importer.py:607-608`), and a commit builds its plan `with_pool=False` (`importer.py:712`).
- Live selection and readiness read the pool fresh (`study_os/mock_blueprint_selection.py:227-253`). For the same
  exam and subjects, CHSL Tier I's live pool is the same as CHSL Tier II's.

**After this coverage**, generated mocks for these phases depend on the live readiness verdict:

- Today every section of these phases is blocked by `no_locked_coverage`
  (`app/backend/app/exam_intelligence/diagnostics.py:985`; generated mocks call it with
  `_MIN_LOCKED_COVERAGE = 1`, `study_os/generated_mock_attempt.py:55`). The exception is a section whose
  subject resolves to the bundle-sourced General Awareness family (`subject_runtime_policy.family_for_subject`,
  through `subject_group` or slug). That section is exempt. Whether `general-knowledge` resolves there depends
  on its live `subject_group`.
- This batch gives each section locked rows, so the block clears.
- A section then needs a live pool of at least `_MIN_PER_SECTION = 30` (`generated_mock_attempt.py:54`). Below that
  it reads `thin_bank`.

Check with `GET /api/admin/exam-intelligence/exams/{exam_id}/mock-readiness?exam_phase_id=<phase>` after step 5.

**The fix it would need** (not in this PR): compute the check's authored pool with the pack's own section subjects
added to the exam's body-agnostic scope. For example, let `authored_pool_rows` / `agnostic_subject_ids_for_exam`
take extra subject ids, and pass the pack's section subjects from `_plan`. Alternatively, recompute and re-store the
pool on a `committed` import when `status` is called. Either way, a first-pack check reports the pool the exam will
have once the pack is committed.

## Rollback

- **New rows.** Identified by `metadata->>'ticket' = 'COV-SSC-1'`. Move them `locked → reviewed → rejected` through
  the review endpoint.
- **CGL microtopic rows.** Identified by `review_notes` starting with `COV-SSC-1`. Move them back
  `rejected → locked` through the same endpoint.
- No row is deleted.
