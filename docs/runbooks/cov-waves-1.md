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

| exam | topics by subject | current cycle | placed by |
|---|---|---|---|
| CTET | child-development-pedagogy 8, environmental-studies 6, QA 5, GK 4 | 2026 (II) | nothing yet: UNPLACED. The 2026 (II) bulletin is staged (FIX1 F5); the pack waits for PACK-SEL-1 (Paper II Maths+Science OR Social Studies; Language I/II choice) |
| NDA | mathematics-senior-secondary 8, English 4, GK 7 | 2027 (I) | PATTERN-DATA-5 `national-upsc-national-defence-academy-naval-academy-nda-na/2027-written-exam.json` |
| CDS | English 2, GK 3, QA 10, statistics 2 | 2027 (I) | PATTERN-DATA-5 `national-upsc-combined-defence-services-cds/2027-written-exam.json` |
| CAPF (AC) | upsc-csat 3, upsc-cse-prelims-gs 7, English 4 (3 descriptive-writing topics for Paper II, plus Grammar) | 2027 | PATTERN-DATA-5 `national-upsc-capf-assistant-commandant/2027-written.json` (pattern from the 2026 notice) |
| IFoS | upsc-cse-prelims-gs 7, upsc-csat 6 (CSE prelims) | 2027 | PATTERN-DATA-5 `national-upsc-indian-forest-service/2027-cse-prelims.json` (pattern from the 2026 notice) |
| UGC NET Paper I | teaching-research-aptitude 10 (the ten Paper-I units) | 2026 (II) | PATTERN-DATA-5 `national-ugc-net/2026-cbt.json` (D7 hold lifted, FIX1 F5) |

**SSC JE is held** (owner decision D2, 2026-12-14). Its list (GIR 7, GK 7, civil 13, electrical 11, mechanical 11)
is in `workbench/catalogs/cov_waves_1_held_ssc_je.json`, same ticket. It loads after PACK-SEL-1 re-authors the JE
packs with elective branch sections. See "SSC JE (after PACK-SEL-1)" below.

Loose mappings accepted as written (D6): CDS statistics → `statistics` topics; CTET arithmetic → Number System;
current-events lines left to the current-affairs module.

## Tool

`scripts/cov_ssc_1.py --data workbench/catalogs/cov_waves_1_topics.json`.
- **Same script as COV-SSC-1.** It talks to the admin API only, and runs a dry run by default.
- **Sha gate.** `--live` refuses unless the plan rebuilt from live data has the sha256 of the latest dry run.
- **Resume.** A row of this ticket left short of `locked` is resumed. A row of any other ticket on the same
  (exam, phase, topic) is skipped.
- **Ticket and audit reason.** Both come from the data file: `metadata.ticket = "COV-WAVES-1"`.

## Preconditions

- **CAT-WAVES-1 has run live.** The CTET, NDA and UGC NET topics must resolve, otherwise the dry run STOPs.
- **PATTERN-DATA-5 CDS, NDA, CAPF and IFoS packs are committed and reviewed.** An exam whose pack is not in yet is
  UNPLACED and creates nothing; re-run once it is.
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

   With the four UPSC packs in:

   | exam · phase · section | rows |
   |---|---|
   | CDS · Written exam · English | 2 |
   | CDS · Written exam · General Knowledge | 3 |
   | CDS · Written exam · Elementary Mathematics (QA 10 + statistics 2) | 12 |
   | NDA · Written exam · Mathematics | 8 |
   | NDA · Written exam · Part A — English | 4 |
   | NDA · Written exam · Part B — General Knowledge | 7 |
   | CAPF · Written · Paper I: General Ability and Intelligence (GS 7 + CSAT 3) | 10 |
   | CAPF · Written · Paper II: General Studies, Essay and Comprehension (Essay Writing, Précis Writing, Comprehension and Summary) | 3 |
   | IFoS · CSE Prelims · General Studies Paper I | 7 |
   | IFoS · CSE Prelims · General Studies Paper II / CSAT | 6 |
   | UGC NET · CBT · Paper I: General Paper on Teaching and Research Aptitude | 10 |
   | **total to create** | **72** |

   - **UNPLACED:** CTET 23 (`current cycle has no sections`) and CAPF Grammar 1 (english-language is mapped only to
     the descriptive Paper II, W1). Total 24.
   - An exam whose pack is not committed yet moves its rows from the table to UNPLACED.
4. **Live run:**
   ```powershell
   python scripts\cov_ssc_1.py --data workbench\catalogs\cov_waves_1_topics.json --out-dir cov_waves_1_out --live --workers 8
   ```
   - **Expected end state.** The closing re-read shows 0 to create and 0 to resume. Only the UNPLACED topics
     remain.
   - **Exit 4** lists failures. Fix the cause, then repeat steps 2–4.
5. **Per-phase snapshots.** Recompute and lock the score snapshots for each phase that got rows (CDS Written exam,
   NDA Written exam, CAPF Written, IFoS CSE Prelims), as in `docs/runbooks/cov-ssc-1-ssc-coverage.md` step 5.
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

7. **Re-runs after more packs load** (CTET once PACK-SEL-1 lands and its 2026 (II) pack is authored; CAPF and IFoS when their 2027
   notices replace the carried-forward packs). Repeat steps 2–6. Only the newly placeable topics are planned.

## SSC JE (COV-SSC-JE-1, after PACK-SEL-1)

Was held by D2. PACK-SEL-1 moved the JE packs to `workbench/pattern/packs/` with elective branch sections and the
topic list to `workbench/catalogs/cov_ssc_je_1_topics.json` (ticket `COV-SSC-JE-1`, rows unchanged). Follow
`docs/runbooks/pack-sel-1.md`: once both JE packs are committed and reviewed, run steps 2–6 with
`--data workbench\catalogs\cov_ssc_je_1_topics.json`. Expected: GIR 7 and General Awareness 7 on Paper I, and
civil 13, electrical 11 and mechanical 11 on each paper's branch section (84 rows).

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
