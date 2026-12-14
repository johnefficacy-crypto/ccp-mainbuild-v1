# Runbook: Wave 1–3 syllabus coverage (COV-WAVES-1)

## Why

An exam's scope is its locked `exam_topic_coverage` rows that carry `exam_phase_id` and `section_id`. This batch
writes the coverage lists for the Wave 1–3 exams that have an official syllabus in the repo. Sources, mapping tables,
spot checks and the per-exam status are in `docs/audits/COV-WAVES-1-sources.md`.

## Rules (COV-SSC-1, unchanged; brief L4)

- **Topic level.** Coverage is on shared parents. Covering a parent brings all its microtopics into the roadmap.
- **R1.** One locked row per phase of the exam's **current** cycle (`select_current_cycle`) whose section maps the
  topic's subject.
- **W1.** Within a phase the section is the one whose primary subject is the topic's, then the lowest `sort_order`,
  then the id. Descriptive-writing topics (`cov_resect_1.DESCRIPTIVE_ROOTS` and their descendants) go only to
  descriptive sections; every other topic goes only to objective sections.
- **W4.** A topic with zero questions is covered anyway.
- **No candidate section** → UNPLACED, and nothing is created. When an exam's pack loads later, re-run the same
  dry run and live run: only the new work is planned.

## Data

`workbench/catalogs/cov_waves_1_topics.json` (`ticket` `COV-WAVES-1`). Topic counts per exam:

| exam | topics by subject | current cycle | today |
|---|---|---|---|
| CTET | child-development-pedagogy 8, environmental-studies 6, QA 5, GK 4 | 2026 (II), no sections | UNPLACED (no pack) |
| NDA | mathematics-senior-secondary 8, English 4, GK 7 | 2027 (I), no sections | UNPLACED (no pack) |
| CDS | English 2, GK 3, QA 10, statistics 2 | 2027 (I), no sections | UNPLACED (no pack) |
| CAPF (AC) | upsc-csat 3, upsc-cse-prelims-gs 7, English 4 (descriptive-writing topics, Paper II) | 2027, no sections | UNPLACED (no pack) |
| IFoS | upsc-cse-prelims-gs 7, upsc-csat 6 (CSE prelims) | 2027, no sections | UNPLACED (no pack) |
| SSC JE | GIR 7, GK 7, civil 13, electrical 11, mechanical 11 | 2026 | placed once the PATTERN-DATA-5 packs load |

## Tool

`scripts/cov_ssc_1.py --data workbench/catalogs/cov_waves_1_topics.json`.
- **Same script as COV-SSC-1.** It talks to the admin API only, and runs a dry run by default.
- **Sha gate.** `--live` refuses unless the plan rebuilt from live data has the sha256 of the latest dry run.
- **Resume.** A row of this ticket left short of `locked` is resumed. A row of any other ticket on the same
  (exam, phase, topic) is skipped.
- **Ticket and audit reason.** Both come from the data file: `metadata.ticket = "COV-WAVES-1"`.

## Preconditions

- **CAT-WAVES-1 has run live.** The CTET, NDA and SSC JE topics must resolve, otherwise the dry run STOPs.
- **PATTERN-DATA-5 SSC JE packs are committed and reviewed.** Without them SSC JE is also UNPLACED.
- **Admin JWT.** It needs `exam_intelligence.cms` and `exam_intelligence.review`.
- **Backend.** `ADMIN_STUDY_OS_ENABLED` is on.

## Steps (PowerShell)

1. **Wake the backend and load a token.**
   ```powershell
   . D:\GovtExamAgent\Set-CcpToken.ps1; Set-CcpToken
   Invoke-RestMethod "$env:CCP_API_BASE/api/health"
   ```
2. **Dry run** (writes nothing to the backend):
   ```powershell
   python scripts\cov_ssc_1.py --data workbench\catalogs\cov_waves_1_topics.json --out-dir cov_waves_1_out
   ```
3. **Review `cov_waves_1_out\plan.txt` against the expected shape.** STOP and ask if it differs for a reason you
   cannot explain.

   Once the SSC JE packs are in:

   | exam · phase · section | rows |
   |---|---|
   | SSC JE · Paper I · General Intelligence and Reasoning | 7 |
   | SSC JE · Paper I · General Awareness | 7 |
   | SSC JE · Paper I · Part-A General Engineering (Civil & Structural) | 13 |
   | SSC JE · Paper I · Part-B General Engineering (Electrical) | 11 |
   | SSC JE · Paper I · Part-C General Engineering (Mechanical) | 11 |
   | SSC JE · Paper II · Part-A General Engineering (Civil & Structural) | 13 |
   | SSC JE · Paper II · Part-B General Engineering (Electrical) | 11 |
   | SSC JE · Paper II · Part-C General Engineering (Mechanical) | 11 |
   | **total to create** | **84** |

   - **UNPLACED** (`current cycle has no sections`): CTET 23, NDA 19, CDS 17, CAPF 14, IFoS 13. Total 86.
   - If the SSC JE packs are not loaded yet, SSC JE adds 49 UNPLACED and creates 0.
4. **Live run:**
   ```powershell
   python scripts\cov_ssc_1.py --data workbench\catalogs\cov_waves_1_topics.json --out-dir cov_waves_1_out --live --workers 8
   ```
   - **Expected end state.** The closing re-read shows 0 to create and 0 to resume. Only the UNPLACED topics
     remain.
   - **Exit 4** lists failures. Fix the cause, then repeat steps 2–4.
5. **Per-phase snapshots.** Recompute and lock the score snapshots for each phase that got rows (SSC JE Paper I and
   Paper II), as in `docs/runbooks/cov-ssc-1-ssc-coverage.md` step 5.
   - Do it per phase, with an `exam_phase_id`.
   - Never recompute exam-wide.
6. **Read-only verify (Supabase SQL editor)**, one statement per block:

```sql
select e.slug, p.phase_name, s.section_label, count(*) as locked_rows
from public.exam_topic_coverage c
join public.exams e on e.id = c.exam_id
join public.exam_phases p on p.id = c.exam_phase_id
join public.exam_phase_sections s on s.id = c.section_id
where c.reviewer_status = 'locked' and c.metadata->>'ticket' = 'COV-WAVES-1'
group by 1, 2, 3 order by 1, 2, 3;
```

```sql
select count(*) as rows,
       count(*) filter (where c.reviewer_status <> 'locked') as not_locked,
       count(*) filter (where c.review_notes is distinct from 'COV-WAVES-1 2026-12-14') as wrong_notes,
       count(*) filter (where s.exam_phase_id is distinct from c.exam_phase_id) as section_off_phase,
       count(*) filter (where t.parent_topic_id is not null) as not_topic_level
from public.exam_topic_coverage c
join public.topics t on t.id = c.topic_id
left join public.exam_phase_sections s on s.id = c.section_id
where c.metadata->>'ticket' = 'COV-WAVES-1';
```

```sql
select c.exam_id, c.exam_phase_id, c.topic_id, count(*)
from public.exam_topic_coverage c
where c.reviewer_status = 'locked' and c.exam_phase_id is not null
group by 1, 2, 3 having count(*) > 1;
```

   - **Statement 1.** Matches the step 3 table.
   - **Statement 2.** Every count after `rows` is 0.
   - **Statement 3.** Returns no rows.

7. **Re-runs after more packs load** (CTET, NDA, CDS, CAPF, IFoS, once their "PDF needed" documents arrive and the
   packs are committed). Repeat steps 2–6. Only the newly placeable topics are planned.

## RBI Grade B: placing the 170 rows (after its pack)

The 170 locked rows are not re-created. Once an `rbi-grade-b` 2026 pack (Phase I with GA secondaries, Phase II
Papers I–III) is committed, run the existing COV-RESECT-1 script. Its runbook is
`docs/runbooks/cov-resect-1-coverage-placement.md`.

```powershell
python scripts\cov_resect_1.py                     # dry run
python scripts\cov_resect_1.py --live --workers 8  # after review
```

Today the pack is BLOCKED: the 2026 notice states no negative marking and no Phase I per-test counts (Information
Handout needed). So this step waits.
