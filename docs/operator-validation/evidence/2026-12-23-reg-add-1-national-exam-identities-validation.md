# Operator validation evidence — REG-ADD-1 national exam identities and CYC-DATA-4 cycles

Do not store access tokens, cookies, API keys, authorization headers, passwords, or unnecessary personal data.

## Record

| Field | Value |
|---|---|
| Gate ID | `reg-add-1-national-exam-identities` |
| Result | `passed` |
| Environment | `production` (live Supabase project) |
| Frontend deployment SHA | not applicable (database queries only) |
| Backend deployment SHA | not captured |
| Database migration maximum | `358` |
| Operator | product owner / operator |
| Started at (UTC) | not captured |
| Completed at (UTC) | `2026-12-23` (verification queries) |

## Preconditions

- The operator confirmed on 2026-12-23 that migration `329_reg_add_1_national_exam_identities.sql` is applied and `CYC-DATA-4_cycles.csv` is imported. The migration ledger lists 329.
- Query 0 (the pre-apply check), the `db push` output and the import dry-run output were not captured.

## Execution record

Queries 1–5 of `workbench/sql/REG-ADD-1_verify.sql`, combined into one read-only statement. The operator ran it, and it was also run through the Supabase connection; the values are the same.

| Step | Expected | Actual | Result |
|---|---|---|---|
| Query 1 — exams | 3 exams, active, `light`, `annual`, correct conducting organization | IBPS SO → Institute of Banking Personnel Selection; SSC JE and SSC Stenographer → Staff Selection Commission; all active, `light`, `annual` | PASS |
| Query 2 — phase templates | 7 templates with no cycle | 7: IBPS SO Prelims, Mains, Interview; SSC JE Paper I, Paper II; SSC Stenographer CBT, Skill Test. The other 11 rows returned carry a cycle ID | PASS |
| Query 3 — organizations | each name once | 1 and 1 | PASS |
| Query 4 — audit trail | 3 exam creates, 7 phase-template creates, no organization create | `registry.reg_add_1.exam_create` 3; `registry.reg_add_1.phase_template_create` 7; nothing else | PASS |
| Query 5 — cycles | the 12 CYC-DATA-4 cycles | 12 present, all `verified` (below) | PASS |

| Exam | Cycle | Status | Notification | Exam start | Exam end |
|---|---|---|---|---|---|
| `ibps-po` | IBPS PO 2025 | completed | 2025-07-01 | 2025-08-17 | 2025-10-12 |
| `ibps-po` | IBPS PO 2026 | active | 2026-07-01 | 2026-08-22 | 2026-10-04 |
| `national-ibps-specialist-officer-so` | IBPS SO 2025 | completed | 2025-07-01 | 2025-08-30 | 2025-11-09 |
| `national-ibps-specialist-officer-so` | IBPS SO 2026 | active | 2026-07-01 | 2026-08-29 | 2026-11-01 |
| `national-ssc-junior-engineer-je` | SSC JE 2025 | completed | 2025-06-30 | 2025-12-03 | 2026-04-07 |
| `national-ssc-junior-engineer-je` | SSC JE 2026 | active | 2026-09-02 | 2026-11-02 | 2026-12-01 |
| `national-ssc-stenographer-grade-c-d` | SSC Stenographer 2025 | completed | 2025-06-06 | 2025-08-06 | 2025-08-11 |
| `national-ssc-stenographer-grade-c-d` | SSC Stenographer 2026 | active | 2026-04-24 | 2026-09-09 | 2026-09-15 |
| `national-upsc-combined-defence-services-cds` | UPSC CDS 2027 (II) | expected | 2027-05-12 | 2027-09-19 | 2027-09-19 |
| `national-upsc-national-defence-academy-naval-academy-nda-na` | UPSC NDA & NA 2027 (II) | expected | 2027-05-12 | 2027-09-19 | 2027-09-19 |
| `sbi-po` | SBI PO 2025 | completed | 2025-06-24 | 2025-08-04 | 2025-09-13 |
| `sbi-po` | SBI PO 2026 | active | 2026-06-18 | 2026-08-01 | 2026-09-12 |

## Not covered

- The phase rows in `CYC-DATA-4_held_existing_exam_phases.csv` (SBI PO and IBPS PO). Query 6 was not run, and whether that file was imported was not checked.

## Decision

Result: `passed`. The migration and the cycle import match their expected results.
