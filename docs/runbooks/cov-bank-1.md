# Runbook: banking syllabus coverage (COV-BANK-1)

## Why

An exam's scope is its locked `exam_topic_coverage` rows that carry `exam_phase_id` and `section_id`. The 7
banking exams have papers committed (OPS-COV-WAVES-1, 2026-12-15) but no coverage. The official IBPS / SBI / RBI
Information Handouts were unreachable (`docs/audits/COV-WAVES-1-sources.md`, banking BLOCKED-SOURCE), so the topic
lists are an **operator decision (B1), not a cited syllabus**. Every row carries
`metadata.source = "operator decision COV-BANK-1 (handouts unreachable)"`.

## Rules (COV-SSC-1, unchanged)

- **Topic level** on shared parents; covering a parent brings its microtopics into the roadmap.
- **R1.** One locked row per phase of the exam's **current** cycle (`select_current_cycle`) with a section whose
  primary OR secondary subjects include the topic's subject (`cov_resect_1.choose_section`).
- **W1.** Primary-subject section first, then `sort_order`, then id. Descriptive-writing topics go only to
  descriptive sections; every other topic only to objective sections.
- **W4.** A topic with zero questions is covered anyway.
- **No candidate section** → UNPLACED, nothing created. **B3:** nothing is written on a cycle other than the
  current one.

## Data (B1)

`workbench/catalogs/cov_bank_1_topics.json` (`ticket` `COV-BANK-1`, review notes `COV-BANK-1 2026-12-16`). The
same lists for all 7 exams. Rule values are expanded against **live** top-level topics by the script (new
data-file option, `scripts/cov_ssc_1.py` `RULE_KEYS`): the script STOPs on a missing name, a duplicate, an `except`
name that does not exist, or a rule that yields nothing.

| subject | rule | live count (2026-12-16) |
|---|---|---|
| quantitative-aptitude | every top-level topic except Trigonometry | 10 (live-only) |
| general-intelligence-reasoning | Puzzles, Seating Arrangement, Inequalities, Syllogism, Coding-Decoding, Blood Relation, Direction and Distance, Order and Ranking, Input-Output, Series, Critical Reasoning | 11 (fixed) |
| english-language (objective) | every non-descriptive top-level topic except Workplace and Interpersonal Communication | 11 (live-only) |
| english-language (descriptive) | Essay Writing, Letter and Report Writing — IBPS PO and SBI PO only | 2 (fixed) |
| general-knowledge | Indian Economy, Indian Polity and Constitution, Geography + every name containing "Static" or "Miscellaneous" | 4 = 3 fixed + Miscellaneous (live-only; no "Static" topic exists) |
| banking | every top-level topic | 8 (live-only) |
| financial-awareness | every top-level topic | 5 (live-only; includes "General Knowledge & Current Events") |
| computer-knowledge | every top-level topic | 6 (live-only) |

"Live-only" counts follow the catalogue at run time: a topic added or retired before the run changes them. Reconcile
the dry run against the table below with that in mind.

## Expected table (live sections read 2026-12-16)

GA = General Awareness section (GK primary + Banking + Financial Awareness secondaries) = GK 4 + Banking 8 + FA 5 = 17.

| exam (current cycle) | phase · section | rows |
|---|---|---|
| IBPS PO (2026) | prelims · English 11 · QA 10 · Reasoning 11 | 32 |
| | mains · Reasoning 11 · GA 17 · English 11 · DA&I (QA) 10 · Descriptive Paper 2 | 51 |
| IBPS Clerk (2026) | prelims · English 11 · Numerical 10 · Reasoning 11 | 32 |
| | mains · GA 17 · General English 11 · Reasoning 11 · QA 10 | 49 |
| IBPS RRB Office Assistant (2026, status closed — still current) | prelims · Reasoning 11 · Numerical 10 | 21 |
| | mains · Reasoning 11 · Computer Knowledge 6 · GA 17 · English 11 · Numerical 10 | 55 |
| IBPS RRB Officer Scale I/II/III (2026) | prelims · Reasoning 11 · QA 10 | 21 |
| | mains · Reasoning 11 · Computer Knowledge 6 · GA 17 · English 11 · QA 10 | 55 |
| | single-exam · no sections | 0 |
| RBI Assistant (2025) | prelims · **no live sections** | 0 |
| | mains · Reasoning 11 · English 11 · Numerical 10 · GA 17 · Computer Knowledge 6 | 55 |
| SBI Clerk (2026) | prelims · English 11 · Numerical 10 · Reasoning 11 | 32 |
| | mains · **no live sections** | 0 |
| SBI PO (2026) | prelims · English 11 · QA 10 · Reasoning 11 | 32 |
| | mains · Reasoning & Computer Aptitude 17 (GIR 11 + CK 6 via secondary) · DA&I 10 · GA 17 · English 11 · Descriptive Paper: Communication Skills 2 | 57 |
| | interview · no sections | 0 |
| **total to create** | | **492** |

Per exam: IBPS PO 83 · IBPS Clerk 81 · RRB OA 76 · RRB Officer 76 · RBI Assistant 55 · SBI Clerk 32 · SBI PO 89.

**UNPLACED (reported, nothing created):** IBPS PO CK 6 and IBPS Clerk CK 6 (no CK section);
SBI Clerk GK 4 + Banking 8 + FA 5 + CK 6 = 23 (its mains has no live sections). Total 35.

**Live gaps against the pack files:** RBI Assistant 2025 prelims and SBI Clerk 2026 mains have no live sections,
although their packs (`workbench/pattern/packs/national-rbi-assistant/2025-prelims.json`,
`national-sbi-clerk-junior-associate/2026-mains.json`) exist. Load and review those papers first if they should get
rows; then re-run steps 2–6 and only the new work is planned (SBI Clerk mains would add GA 17 + English 11 + QA 10 +
Reasoning & Computer Aptitude 17 = 55; RBI Assistant prelims 32).

## Preconditions

- Admin JWT with `exam_intelligence.cms` and `exam_intelligence.review`; `ADMIN_STUDY_OS_ENABLED` on.
- No catalogue additions are needed: every fixed name exists live (2026-12-16).

## Steps (PowerShell)

1. **Wake the backend and load a token.**
   ```powershell
   . D:\GovtExamAgent\Set-CcpToken.ps1; Set-CcpToken
   Invoke-RestMethod "$env:CCP_API_BASE/api/health"
   ```
2. **Dry run** (writes nothing):
   ```powershell
   python scripts\cov_ssc_1.py --data workbench\catalogs\cov_bank_1_topics.json --out-dir cov_bank_1_out
   ```
3. **Compare `cov_bank_1_out\plan.txt` with the expected table.** A difference in a live-only count means the
   catalogue changed: check it in `plan.csv`. STOP and ask on any other difference. A STOP from the script (missing
   or duplicate name) is a catalogue problem: do not edit the data file to get past it.
4. **Live run:**
   ```powershell
   python scripts\cov_ssc_1.py --data workbench\catalogs\cov_bank_1_topics.json --out-dir cov_bank_1_out --live --workers 8
   ```
   The closing re-read must show 0 to create and 0 to resume; only the UNPLACED topics remain. Exit 4 lists
   failures: fix the cause and repeat steps 2–4.
5. **Re-read.** Run step 2 again: `to create: 0` for every exam.
6. **Read-only verify (Supabase SQL editor)**, one statement per block:

```sql
select e.slug, p.phase_name, s.section_label, count(*) as locked_rows
from public.exam_topic_coverage c
join public.exams e on e.id = c.exam_id
join public.exam_phases p on p.id = c.exam_phase_id
join public.exam_phase_sections s on s.id = c.section_id
where c.reviewer_status = 'locked' and c.metadata->>'ticket' = 'COV-BANK-1'
group by 1, 2, 3 order by 1, 2, 3;
```

```sql
select count(*) as rows,
       count(*) filter (where c.reviewer_status <> 'locked') as not_locked,
       count(*) filter (where c.review_notes is distinct from 'COV-BANK-1 2026-12-16') as wrong_notes,
       count(*) filter (where c.metadata->>'source' is distinct from 'operator decision COV-BANK-1 (handouts unreachable)') as wrong_source,
       count(*) filter (where s.exam_phase_id is distinct from c.exam_phase_id) as section_off_phase,
       count(*) filter (where t.parent_topic_id is not null) as not_topic_level
from public.exam_topic_coverage c
join public.topics t on t.id = c.topic_id
left join public.exam_phase_sections s on s.id = c.section_id
where c.metadata->>'ticket' = 'COV-BANK-1';
```

```sql
select c.exam_id, c.exam_phase_id, c.topic_id, count(*)
from public.exam_topic_coverage c
where c.reviewer_status = 'locked' and c.exam_phase_id is not null
group by 1, 2, 3 having count(*) > 1;
```

   - Statement 1 matches the expected table (492 rows across 45 sections).
   - Statement 2: `rows` = 492, every other count 0.
   - Statement 3 returns no rows (no topic twice on one phase).

7. **Score snapshots: skipped.** These phases have no PYQ evidence, so there is nothing to recompute.

## Known limit (P4, not fixed here)

Coverage alone does not put authored Banking, Financial Awareness or Computer Knowledge questions in these exams'
generated mocks: `app/backend/app/exam_intelligence/authored_scope.py` serves only the body-agnostic subjects
(QA, GIR, English, GK; line 90) through sections, and the live Banking / FA topics are keyed `["ifsca"]`
(served to IFSCA only, line 356). Computer Knowledge topics are unkeyed and not body-agnostic (line 357, filter at 316),
so no exam gets them. Follow-up ticket needed.
