# Runbook: put locked coverage rows on their paper (COV-RESECT-1)

## Why

The live census on 2026-12-12 found 1,645 locked `exam_topic_coverage` rows with no phase, section or cycle:

| exam | rows |
|---|---|
| sebi-grade-a | 415 |
| national-nabard-grade-a | 360 |
| ifsca-grade-a | 298 |
| rbi-grade-b | 254 |
| pfrda-grade-a | 249 |
| national-ssc-combined-graduate-level-cgl | 69 |

Each is one row per topic per exam, mostly microtopics. The roadmap groups topics by paper through
`section_id` (SYL-GROUP-1), so these topics have no paper. `financial-sector-acts` (126 locked rows each for
SEBI, PFRDA and IFSCA) is in no section's subject list, so it cannot be placed until the packs below are
re-imported.

## Decisions (locked 2026-12-12)

- **W1. Choosing a paper.**
  - Candidates are the sections of the exam's current cycle (`work_queue.select_current_cycle`) whose
    mapped subjects (primary + secondary, `exam_phase_section_subjects`) include the topic's subject.
  - Descriptive-writing topics go only to descriptive sections. Every other topic goes only to
    non-descriptive sections. A "mixed" section counts as non-descriptive.
    - The descriptive-writing topics are Essay Writing, Précis Writing, Letter and Report Writing, Paragraph
      Writing, Comprehension and Summary, and every descendant of those.
    - "Descriptive" means `marking.is_descriptive(answer_mode)`. Labels are never read.
  - Within a phase, a section whose primary subject is the topic's subject wins, then the lowest
    `sort_order`, then the section id.
  - A row with no candidate stays as it is and is reported as UNPLACED.
- **R1 (amends W1). One row per phase.**
  - A topic gets one locked row on each phase of the current cycle that has a candidate section.
  - The existing row is moved, in place, onto the earliest such phase.
  - Every later phase gets a new row: created through the CMS, then reviewed, notes added, then locked.
    - Grading fields are copied from the existing row, and `source_basis` stays the same.
    - The review notes are `COV-RESECT-1 R1 2026-12-12`.
  - A phase that already has a row for (exam, phase, topic) is skipped.
- **W2.** `financial-sector-acts` is added as a secondary subject of the General Awareness section in the
  SEBI 2025, PFRDA 2026 and IFSCA 2025 Phase I packs.
- **W3.** Placement is edited in place by the extended edit endpoint. `exam_cycle_id` is never written.
- **W4.** Topics with no practice questions are placed like any other.
- **R2, R3, R5** ship in the same deploy (see "What changes for learners").

## Tool

`scripts/cov_resect_1.py` calls only the deployed backend's admin API. It uses the standard library only.

| step | endpoint | note |
|---|---|---|
| structure | `GET /api/admin/exam-intelligence/exams/{exam_id}/placement-structure` | new, read-only. Returns cycles, the current cycle, phases, and each section's answer mode, `is_descriptive`, sort order and subjects |
| place | `PATCH /api/admin/exam-intelligence/topic-coverage/{id}` | `{"phase_id", "section_id"}`. The row stays `locked`. Writes an `admin_audit_logs` row (`exam_topic_coverage.placement_edit`) with the old and new phase and section |
| create | `POST /api/admin/exam-intelligence-cms/exam-topic-coverage` | lands at `pending_review`. `metadata.ticket = "COV-RESECT-1"`, `metadata.source_coverage_id` |
| status | `PATCH /api/admin/exam-intelligence/topic-coverage/{id}/review` | `reviewed`, then `locked` |
| notes | `PATCH /api/admin/exam-intelligence/topic-coverage/{id}` | `review_notes` |

The script also reads the CMS lists for exams, coverage, subjects and topics, with the same stable paging and
split re-read as COV-CSAT-1.

### Edit endpoint contract (W3)

`PATCH /api/admin/exam-intelligence/topic-coverage/{row_id}`. Permission: `exam_intelligence.review`.

The body is `CoverageEditBody` (`extra="forbid"`). It takes the grading fields as before, plus two optional
UUIDs: `phase_id`, which is written to `exam_phase_id`, and `section_id`.

| status | `detail.code` | when |
|---|---|---|
| 422 | `phase_not_found` | `phase_id` names no phase |
| 422 | `phase_wrong_exam` | the phase belongs to another exam |
| 422 | `phase_wrong_cycle` | the row has an `exam_cycle_id` and the phase is on another cycle |
| 422 | `section_not_found` | `section_id` names no section |
| 422 | `section_wrong_phase` | the section is not on `phase_id`; or `phase_id` moves the row while its current section stays on the old phase |
| 422 | `phase_required` | `section_id` without `phase_id`, unless the section is on the row's current phase |
| 409 | `placement_conflict` | another row already holds (exam, cycle, phase, topic) |
| 422 | (pydantic) | any unknown field, `exam_phase_id` and `exam_cycle_id` included |

- `reviewer_status` is never changed. `reviewed_by` and `reviewed_at` are set as before.
- `invalidate_per_exam_intelligence()` runs after a successful edit.
- Asking for the placement the row already has returns 200 with no write and no audit row.

### Ordering and resuming

- For each topic, the script creates the later-phase rows first and moves the existing row last. If a create
  fails, the existing row stays unplaced and the next dry run plans that topic again.
- A row this script created and left short of `locked` is resumed. Any other existing row for
  (exam, phase, topic) is reported and skipped.

## Preconditions

- `ADMIN_STUDY_OS_ENABLED` is on for the deployed backend. The CMS endpoints return 404 otherwise.
- An admin JWT with `exam_intelligence.cms` (CMS reads and create) and `exam_intelligence.review` (structure,
  place, status, notes, snapshot compute). `super_admin` has all of them.
- Python 3.10+ on the operator machine.

## Steps (PowerShell)

1. **Deploy** the backend from the merge commit. Check that the new read answers:
   ```powershell
   . D:\GovtExamAgent\Set-CcpToken.ps1; Set-CcpToken
   Invoke-RestMethod -Headers @{Authorization = "Bearer $env:CCP_ADMIN_JWT"} `
     "$env:CCP_API_BASE/api/admin/exam-intelligence/exams/<sebi exam id>/placement-structure" | ConvertTo-Json -Depth 6
   ```

2. **Re-import the three packs (W2).** Follow `workbench/pattern/README.md` ("Stage → check → commit →
   review") for each pack:
   - `workbench/pattern/packs/sebi-grade-a/2025-phase-i.json`
   - `workbench/pattern/packs/pfrda-grade-a/2026-phase-i.json`
   - `workbench/pattern/packs/ifsca-grade-a/2025-phase-i.json`

   ```powershell
   .\scripts\pattern_pack.ps1 stage  -Pack workbench\pattern\packs\sebi-grade-a\2025-phase-i.json -Pdf <notification.pdf>
   .\scripts\pattern_pack.ps1 status -ImportId <id>
   .\scripts\pattern_pack.ps1 commit -ImportId <id>
   .\scripts\pattern_pack.ps1 review -ImportId <id> -Reason 'COV-RESECT-1 W2: financial-sector-acts on GA'
   ```

   In the `status` plan, expect:
   - every section `[update]`;
   - no `[insert]`, `[replace]` or **delete on commit**;
   - nothing under `blocking`.

   The GA section lists `financial-sector-acts` as a secondary subject. The commit updates the section in
   place on (phase, primary subject, label), keeps its id, and replaces its subject mapping. **Stop** if the
   plan inserts, replaces or deletes any section.

3. **Dry run** (the default). It writes nothing to the backend.
   ```powershell
   python scripts\cov_resect_1.py
   ```
   It writes three files to `cov_resect_1_out\`:
   - `plan.txt`: per exam, the current cycle (id, year), then placed-in-place, to-create, to-resume,
     already-done, skipped and unplaced counts, then counts per "phase · section", then UNPLACED rows grouped
     by subject with the reason.
   - `plan.csv`: one line per action, with these columns: `exam_slug`, `action`, `coverage_id`,
     `source_coverage_id`, `topic_id`, `topic_name`, `subject`, `phase`, `section`, `steps`, `reason`.
   - `plan.json`: the actions and their sha256.

4. **Review the plan** against the expected shape below. Stop and ask if it differs for a reason you cannot
   explain.

5. **Live run.**
   ```powershell
   python scripts\cov_resect_1.py --live --workers 8
   ```
   - The script refuses (exit 3) if the plan rebuilt from live data has a different sha256 from the latest
     `plan.json`. In that case, run step 3 again and review the new plan.
   - It wakes the backend first (Render cold start).
   - At the end it reads everything again and prints what is still to place, create or resume. Expect 0, 0
     and 0, with only the unplaced rows left.
   - Exit code 4 means something failed. Fix it, then run the dry run and the live run again.

6. **Recompute score snapshots per phase (R4).** Do this for every phase the plan placed or created rows on,
   which is every phase of the six exams' current cycles:
   ```powershell
   $h = @{Authorization = "Bearer $env:CCP_ADMIN_JWT"}
   Invoke-RestMethod -Method Post -Headers $h -ContentType 'application/json' `
     -Body (@{exam_phase_id = '<phase id>'} | ConvertTo-Json) `
     "$env:CCP_API_BASE/api/admin/exam-intelligence/exams/<exam id>/score-snapshots/compute"
   ```
   - Take the exam and phase ids from `placement-structure` (the `phases` whose `exam_cycle_id` is
     `current_cycle.id`).
   - The endpoint writes **draft** snapshots. Lock them through the existing snapshot review
     (`PATCH /api/admin/exam-intelligence/score-snapshots/{id}/review`), as in
     `docs/runbooks/regenerate-exam-coverage.md`.
   - **Do not recompute exam-wide snapshots** (no `exam_phase_id`): they are not touched by this change.

7. **Verify in SQL** (read-only, Supabase SQL editor). Record the output as the gate's evidence.

```sql
begin read only;

-- 1. Locked rows by exam, phase, section.
select e.slug, p.phase_name, p.phase_order, s.section_label, count(*) as locked_rows
from public.exam_topic_coverage c
join public.exams e on e.id = c.exam_id
left join public.exam_phases p on p.id = c.exam_phase_id
left join public.exam_phase_sections s on s.id = c.section_id
where c.reviewer_status = 'locked'
  and e.slug in ('sebi-grade-a','national-nabard-grade-a','ifsca-grade-a','rbi-grade-b',
                 'pfrda-grade-a','national-ssc-combined-graduate-level-cgl')
group by 1, 2, 3, 4
order by 1, 3 nulls first, 4;

-- 2. Locked rows still without a section, per exam (expect only the UNPLACED counts from plan.txt).
select e.slug, count(*) as locked_no_section
from public.exam_topic_coverage c
join public.exams e on e.id = c.exam_id
where c.reviewer_status = 'locked' and c.section_id is null
  and e.slug in ('sebi-grade-a','national-nabard-grade-a','ifsca-grade-a','rbi-grade-b',
                 'pfrda-grade-a','national-ssc-combined-graduate-level-cgl')
group by 1 order by 1;

-- 3. Rows COV-RESECT-1 created: all locked, no cycle, R1 notes, section on the row's phase (expect 0 bad).
select count(*) as created,
       count(*) filter (where c.reviewer_status <> 'locked') as not_locked,
       count(*) filter (where c.exam_cycle_id is not null) as cycle_set,
       count(*) filter (where c.review_notes is distinct from 'COV-RESECT-1 R1 2026-12-12') as wrong_notes,
       count(*) filter (where s.exam_phase_id is distinct from c.exam_phase_id) as section_off_phase
from public.exam_topic_coverage c
left join public.exam_phase_sections s on s.id = c.section_id
where c.metadata->>'ticket' = 'COV-RESECT-1';

-- 4. No topic holds two locked rows on one phase (expect 0 rows).
select c.exam_id, c.exam_phase_id, c.topic_id, count(*)
from public.exam_topic_coverage c
where c.reviewer_status = 'locked' and c.exam_phase_id is not null
group by 1, 2, 3 having count(*) > 1;

-- 5. Placement audit trail (expect one row per row placed in place).
select count(*) as placement_edits
from public.admin_audit_logs
where action = 'exam_topic_coverage.placement_edit' and created_at >= '2026-12-12';

rollback;
```

8. **Learner check.** On the roadmap for SEBI Grade A, each Paper 2 subject sits under its Phase I paper.
   Financial Sector Acts sits under "Paper 1: General Awareness". No topic appears twice.

## After CYC-SEL-1 deploys

CYC-SEL-1 changes `work_queue.select_current_cycle`: a cycle with a year now ranks above any cycle without
one. Before it, a registry-workbook placeholder cycle (year NULL, status `expected`, no phases) won once an
exam's real cycles were completed. NABARD Grade A picked the empty "Annual / periodic" cycle, so its 360
rows placed 0.

1. Run `workbench/sql/CYC-SEL-1_current_cycle_diff.sql` (read-only) to list the exams whose current cycle
   changed.
2. Re-run the COV-RESECT-1 dry run (step 3) and read `plan.txt` for those exams. Expect NABARD Grade A's 360
   rows to place on the "NABARD Grade A 2025" cycle (Phase I, and Phase II · Paper II for ESI/ARD).
3. Run `--live` (step 5), then the per-phase score-snapshot recompute (step 6), for **those exams only**.
   The script reads all six exams, but exams already placed have nothing left to place or create.

## Expected shape

Read this against `plan.txt`. These numbers are not checked by the script.

- **SEBI Grade A / PFRDA Grade A.**
  - Paper 2 (General Stream) subjects are placed on Phase I · Paper 2, with a new row on Phase II · Paper 2.
  - English objective topics get Phase I · Paper 1: English only. Phase II English is descriptive.
  - Descriptive-writing topics go to the Phase II descriptive English paper only.
  - `financial-sector-acts` (126 rows each) goes to Phase I · Paper 1: General Awareness (after step 2).
- **IFSCA Grade A.**
  - `financial-sector-acts` (126) goes to Phase I · Paper 1: General Awareness (Financial Sector).
  - Phase II Paper 2 subjects that are also mapped on Phase I get a Phase II row.
- **NABARD Grade A.**
  - ESI and ARD are placed on Phase I, with a new row on Phase II · Paper II: ESI & ARD (Objective).
  - The descriptive Paper II gets descriptive-writing topics only.
  - English objective topics get Phase I only.
- **RBI Grade B.** About 119 rows UNPLACED. RBI Grade B has no pattern pack, so this is expected.
- **SSC CGL.** GA topics may be UNPLACED: the current cycle has no GA section. That is out of scope.

## What changes for learners (same deploy)

- **R2 (planner).** A plan targeting a phase uses the rows on that phase plus rows with no phase. When no
  row sits on the target phase, it falls back to every row. The plan narrows to the target phase before the
  one-row-per-topic rule, so a topic placed on Phase I and Phase II stays in the Phase II plan.
  - UPSC CSE has 0 locked rows with no phase (checked live 2026-12-12), so R2 does not change UPSC plans.
- **R3 (exam-wide reads).** Among cycle-attached rows for one topic, the lowest `phase_order` wins, then
  `coverage_id`.
  - `_canonical_coverage_rows` applies this in `load_scoped_coverage[_checked]`. Through it, the rule reaches:
    - the roadmap (`roadmap._load_universe`, which now keeps the canonical row instead of the
      highest-priority one);
    - the Subject Hub (`subjects.py`);
    - the planner board palette (`planner_board.py`);
    - calibration (`calibration.py`);
    - the plan timeline;
    - the plan by subject;
    - report cards;
    - `/api/study/topics` (`study_os.py`).
  - The UPSC template-vs-cycle rule (COV-PHASE-01) is unchanged.
- **R5 (coverage derivation).** An exam-wide derivation (`exam_phase_id` none) proposes no exam-wide row for
  a topic that already has a locked row on any phase. It reports the topic as `covered_on_phase`.
  Phase-scoped derivation is unchanged.

## Rollback

- **New rows.** Identified by `metadata->>'ticket' = 'COV-RESECT-1'`. Move them `locked → reviewed →
  rejected` through the review endpoint.
- **In-place placement.** The edit endpoint cannot clear a placement (it never writes NULL). Each move's old
  and new phase and section are in `admin_audit_logs` (`exam_topic_coverage.placement_edit`). A placed row is
  still the same locked row, so only its paper grouping and phase scope change.
- No row is deleted.
