# Runbook: UPSC CSAT coverage onto the shared QRE topics (COV-CSAT-1)

## Why

The bank has 1,209 UPSC CSE questions. 315 of them are CSAT questions, and they are tagged to 22 shared QRE
topics: Quantitative Aptitude, English Language and General Intelligence & Reasoning. None of those 22 topics
has UPSC CSE coverage. The roadmap's "UPSC CSAT" subject has 6 flat topics with locked coverage but no tagged
questions. Result: CSAT practice credits nothing.

**Decision C1:**
- Add UPSC CSE coverage for each of the 22 shared topics on the Prelims (2026 cycle) phase.
- Every new row carries `section_id` = the "General Studies Paper II / CSAT" section. This is required: the
  roadmap uses it to keep the CSAT heading.
- Drive the new rows to `locked` through the normal review flow.
- In the same batch, move the 6 flat CSAT topics' coverage to `rejected`.
- No direct SQL.

## Tool

`scripts/cov_csat_1.py` uses the deployed backend's admin API only:

| step | endpoint | note |
|---|---|---|
| create | `POST /api/admin/exam-intelligence-cms/exam-topic-coverage` | lands at `pending_review`; validates the section's phase |
| status | `PATCH /api/admin/exam-intelligence/topic-coverage/{id}/review` | the call the Exam Workspace coverage screen makes (`CoveragePanel.jsx`, `setRowStatus`) |
| notes | `PATCH /api/admin/exam-intelligence/topic-coverage/{id}` | `review_notes = "COV-CSAT-1 C1 2026-12-11"`; the review endpoint does not store notes |

Reads go through the CMS lists (phases, sections, coverage, topics, subjects) and the mock question bank. The
bank list does not return `microtopic_id`, so the script reads each question's detail, about 1.2k reads with 8
in parallel.

### What the script derives, and when it stops

Nothing is hard-coded except the exam slug, the expected id prefix `5466e62f` and the expected counts. The
script stops with exit code 3, before any write, if a check fails.

- **Phase.** The `exam_phase_id` of UPSC CSE's *locked* coverage on a "General Studies Paper I" section. When
  that coverage spans the template phase and the cycle-attached phase, the cycle-attached phase wins
  (COV-PHASE-01).
  - Stops when no such coverage exists.
  - Stops when more than one cycle-attached phase qualifies.
- **Section.** The one section in that phase whose label matches CSAT / Paper II. Stops on 0 or more than 1.
- **Label rules.** A GS Paper I label needs "General Studies" or a standalone "GS" *and* "Paper I/1". A CSAT
  label contains "CSAT", or has "General Studies"/"GS" *and* "Paper II/2". A label starting with "Optional"
  is never either, and a CSAT label is never GS Paper I. Mains "General Studies I".."IV", "Essay",
  "Paper-A/B" and "Optional: <subject> Paper-1/2" match neither (COV-CSAT-1-FIX1).
- **Paging.** Every list read is de-duplicated by id and checked against the endpoint's `total`. If a read
  drifts, the script retries once as split reads and re-checks the union against the unsplit total. Coverage
  is split per `reviewer_status`, and topics per `subject_id`. It stops only if the union still does not
  match. The backend lists also end their ORDER BY with `id` (COV-CSAT-1-FIX2), so drift should not recur
  once that is deployed.
- **Flat rows.** Rows of this exam whose topic is in the CSAT section's subject. The plan prints each row's
  phase and marks any outside the target phase "(NOT the target phase)", such as template-phase rows. Check
  those before `--apply`: they are rejected too.
- **22 topics.** The distinct `topics.parent_topic_id` of `mock_question_bank.microtopic_id`, for UPSC CSE bank
  rows whose parent has no locked UPSC coverage. Rows this script created are discounted, so a re-run sees the
  same set. The script prints each topic with its question count. It stops when:
  - the set is not 22 topics and 315 questions, or
  - a topic falls outside the Quant / English / Reasoning subjects.
- **6 flat topics.** Topics of the CSAT section's own subject ("UPSC CSAT") that hold locked UPSC coverage. Stops
  unless the count is 6.
- **Existing rows.**
  - An existing row for one of the 22 topics on the target phase is resumed if it is draft, pending_review or
    reviewed. It is skipped if it is already locked.
  - A rejected row, or one carrying a different `section_id`, stops the run.

If a count differs for a known reason, rerun with `--expect-topics`, `--expect-questions` or
`--expect-flat-topics` set to the printed value. Do this only after reading the printed list.

### What it writes

| rows | path |
|---|---|
| 22 new rows (`section_id` = CSAT, `source_basis='admin_review'`, `metadata.ticket='COV-CSAT-1'`) | create (`pending_review`) → `reviewed` → notes → `locked` |
| the 6 flat topics' locked rows | `reviewed` → notes → `rejected` |

The new rows keep the table defaults: `coverage_depth='unknown'`, `exam_priority_score=0`,
`is_high_yield=false`. Grade them afterwards in the coverage screen if the planner should weight them.

The run is idempotent. A re-run skips rows already in their target state, and resumes a run that failed
part-way.

## Preconditions

- `ADMIN_STUDY_OS_ENABLED` is on for the deployed backend. The CMS endpoints return 404 otherwise.
- An admin JWT with these permissions:
  - `exam_intelligence.cms` for the CMS reads and the create.
  - `exam_intelligence.review` for the status and notes calls.
  - `mock_questions:review` or `mock_questions:publish`, so the bank list shows every author's questions.
  - `super_admin` has all of them.
- Python 3.10+ on the operator machine. The script uses the standard library only.

## Steps (PowerShell)

1. Set the token.
   ```powershell
   . D:\GovtExamAgent\Set-CcpToken.ps1; Set-CcpToken   # sets $env:CCP_ADMIN_JWT and $env:CCP_API_BASE
   ```
   `CCP_API_BASE` defaults to `https://ccp-api-demo.onrender.com` when unset.

2. **Dry run** (the default). This prints the phase, cycle, section, the 22 topics with question counts and
   planned steps, the 6 flat rows, the current census, and the read-only census SQL.
   ```powershell
   python scripts\cov_csat_1.py
   ```
   Check:
   - The phase is the cycle-attached Prelims phase.
   - The section is "General Studies Paper II / CSAT".
   - The topic list is the Quant / English / Reasoning set: Number System 84, Reading Comprehension 73,
     Critical Reasoning 38, Data Interpretation 26, and so on.

3. **Apply.**
   ```powershell
   python scripts\cov_csat_1.py --apply
   ```
   The script re-reads everything and prints:
   - created / locked / rejected / skipped counts
   - the number of COV-CSAT-1 rows with a wrong section or not locked (expect 0 and 0)
   - flat rows rejected (expect 6 of 6)
   - `micro_under_covered_topic` (expect about 1,206 of 1,209)

   Exit code 4 means a created row ended up with the wrong section or not locked. Fix it in the coverage
   screen and rerun.

4. **Verify in SQL** (read-only). Run the three queries the script prints, in the Supabase SQL editor:
   - the census
   - every COV-CSAT-1 row on the CSAT section and locked
   - the flat topics rejected with the C1 notes

   Record the output as the gate's evidence.

5. **Learner check.** On the roadmap, the "CSAT" heading shows the 22 shared topics, and CSAT practice now
   credits them.

## Rollback

Through the same review endpoint:
- New rows: `locked → reviewed → rejected`. They are identified by `metadata->>'ticket' = 'COV-CSAT-1'`.
- Flat rows: `rejected → reviewed → locked`. They are identified by `review_notes = 'COV-CSAT-1 C1 2026-12-11'`.

No row is deleted.
