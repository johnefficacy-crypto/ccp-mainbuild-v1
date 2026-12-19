# CYC-DATA-4 / REG-ADD-1 — missing national exams and their latest cycles

Compiled 2026-12-07 from official sources only. Statuses are as of 2026-12-07. Notices were read in memory and none were committed.

## Summary

- **Exams added:** 3, by migration `329_reg_add_1_national_exam_identities.sql`.
- **Existing exams reused:** 7.
- **New cycles:** 12 in `CYC-DATA-4_cycles.csv` (18 rows).
  - 6 are on the new exams.
  - 4 are on existing SBI PO / IBPS PO. These are cycle-only rows; their phase rows are held in `CYC-DATA-4_held_existing_exam_phases.csv` (9 rows).
  - 2 are UPSC 2027 (II) rows taken from the calendar.
- **Not reached:** 5 exams (RRB ×4, AFCAT). For MPSC Rajyaseva the site responded, but no official notice could be read, so no cycle was added.
- **Rows with a `NON-OFFICIAL` source:** 0.

## Why a migration (and not the wizard)

The established way to create an exam is `GuidedExamWizard` → `POST /api/admin/exam-intelligence-cms/exams` (AGENTS.md §15). That endpoint always sets `slug = slugify(name)`, plus a state prefix for state PSCs (`admin_exam_intel_cms.py:318-322`, `:390-391`).

As a result, it cannot produce the registry's `national-<body>-<exam>` slugs, which eligibility packs and the cycle CSV importer resolve exams by. The slug is immutable after creation (§16), so a wizard-made `ssc-junior-engineer-je` could never be corrected.

The repo's other identity path is a guarded, additive data migration. Precedents:
- `244_financial_regulatory_family_identity_seed.sql`, which seeds exam identities with fixed slugs.
- `312_reg_fix_1_registry_data.sql`.

Migration 329 follows that path. It is the next number after 328 on `main`, and no open PR touches `app/supabase/migrations/` (checked 2026-12-07).

## Exams added (migration 329)

| Slug | Name | Conducting body | Level | Phase templates (exam-level) |
|---|---|---|---|---|
| `national-ibps-specialist-officer-so` | IBPS Specialist Officer (SO) | Institute of Banking Personnel Selection | national | Prelims, Mains, Interview |
| `national-ssc-junior-engineer-je` | SSC Junior Engineer (JE) | Staff Selection Commission | national | Paper I, Paper II |
| `national-ssc-stenographer-grade-c-d` | SSC Stenographer Grade C & D | Staff Selection Commission | national | CBT, Skill Test |

**Fields set on each exam:**
- `exam_type` = recruitment
- `management_mode` = light
- `cadence` = annual
- `is_active` = the column default (true), the same as a wizard-created exam
- `metadata`:
  - `{level: national, frequency: annual, conducting_body, created_by: REG-ADD-1}`; these are the keys `GET /api/exams` reads.
  - SSC JE also has `disciplines: [civil, mechanical, electrical]`.
  - SSC Steno also has `grades: [C, D]`.
- No stream rows; stream vocabulary is pack work.

**Slugs:** `national-` + slugify(name), the same convention as `national-ssc-combined-graduate-level-cgl` and `national-ibps-rrb-officer-scale-i-ii-iii`. Before choosing them I searched the repo for each slug and name (migrations, workbench CSVs, packs, docs) and found none. There is no exam-alias table. The migration also refuses, with a WARNING, to insert any exam whose slug or (case-insensitive) name already exists. Verify Query 0 shows this before apply.

**Phase templates:** these are the same kind of row the wizard's "also template" option writes: `exam_phases` with `exam_cycle_id` NULL, a bare `phase_slug`, `phase_order`, `mode` and `phase_kind`.
- Phase names follow existing SSC/IBPS rows in CYC-DATA-1/2: `Paper I`/`Paper II` (SSC CPO), `CBT` (SSC MTS/GD), and `Prelims`/`Mains` (IBPS Clerk/RRB).
- `Interview` (IBPS SO) and `Skill Test` (SSC Steno) are new names, taken from the notices' own stage names.
- `phase_kind`:
  - objective_written for the online papers
  - interview for Interview
  - `other` for Skill Test (a stenography transcription test fits none of the 7 concrete kinds; an operator should classify it)

**Organizations:** 'Institute of Banking Personnel Selection' and 'Staff Selection Commission' already exist on production; REG-FIX-1 renamed or created them. 329 creates them only when absent, which happens on fresh CI or local databases, and refuses to run if either name is duplicated.

## Existing exams reused (not added)

| Requested | Existing slug | Note |
|---|---|---|
| SBI PO | `sbi-po` | Exists (migration 110; org = State Bank of India via REG-FIX-1). Cycles added. |
| IBPS PO (CRP PO/MT) | `ibps-po` | Exists (migration 110; org = IBPS via REG-FIX-1). Cycles added. |
| RRB NTPC — Graduate | `rrb-ntpc` | Exists; its eligibility rules require graduation. No cycle: RRB sites not reached. |
| RRB ALP, RRB Technician | (`national-rrb-je-alp-technician` is a combined JE/ALP/Technician row) | Separate ALP / Technician exams were **not** added: RRB sites not reached (below). |
| UPSC NDA & NA (II) | `national-upsc-national-defence-academy-naval-academy-nda-na` | 2026 (II) is already in CYC-DATA-1/2. Calendar-only 2027 (II) added. |
| UPSC CDS (II) | `national-upsc-combined-defence-services-cds` | 2026 (II) is already in CYC-DATA-1/2. Calendar-only 2027 (II) added. |
| MPSC Rajyaseva | `maharashtra-mpsc-rajyaseva-maharashtra-civil-services` | Exists, with state Maharashtra and org MPSC (REG-FIX-1). No cycle: see Not reached. |

## Cycles (`CYC-DATA-4_cycles.csv`)

| Exam | Cycle | Status | Notification | Phases | Source |
|---|---|---|---|---|---|
| `national-ibps-specialist-officer-so` | IBPS SO 2025 | completed | 2025-07-01 | Prelims 2025-08-30; Mains 2025-11-09 | [CRP SPL-XV notification](https://www.ibps.in/wp-content/uploads/Detailed-Notification-CRP-SPL-XV_15.7.25.pdf); dates from the [revised calendar 2025-26](https://www.ibps.in/wp-content/uploads/Revised_IBPS_CALENDAR_2025-26-for-Website_updated_16.6.25.pdf) |
| `national-ibps-specialist-officer-so` | IBPS SO 2026 | active | 2026-07-01 | Prelims 2026-08-29; Mains 2026-11-01 | [CRP SPL-XVI notification](https://www.ibps.in/wp-content/uploads/Detailed-Notification-CRP-SPL-XVI_Final_V1_30.06.2026.pdf); dates from the [calendar 2026-27](https://www.ibps.in/wp-content/uploads/IBPS_CALENDAR_2026-27_final.pdf) |
| `national-ssc-junior-engineer-je` | SSC JE 2025 | completed | 2025-06-30 | Paper I 2025-12-03 → 2025-12-13; Paper II 2026-04-07 | [notice](https://ssc.gov.in/api/attachment/uploads/masterData/NoticeBoards/Notice_of_adv_je_2025.pdf); [Paper-I result](https://ssc.gov.in/api/attachment/uploads/masterData/Results/Writeup_06032026.pdf); [final result](https://ssc.gov.in/api/attachment/uploads/masterData/Results/writeup_03082026.pdf) |
| `national-ssc-junior-engineer-je` | SSC JE 2026 | active | 2026-09-02 | Paper I 2026-11-02 → 2026-12-01; Paper II (blank, "December 2026") | [notice](https://ssc.gov.in/api/attachment/uploads/masterData/NoticeBoards/Notice_of_adv_je_2026.pdf); [corrigendum 26.10.2026](https://ssc.gov.in/api/attachment/uploads/masterData/NoticeBoards/Important%20notice_revised_dated_26_10_2026.pdf) |
| `national-ssc-stenographer-grade-c-d` | SSC Stenographer 2025 | completed | 2025-06-06 | CBT 2025-08-06 → 2025-08-11 | [notice](https://ssc.gov.in/api/attachment/uploads/masterData/NoticeBoards/Notice_of_adv_steno_2025.pdf); [CBE result 28.11.2025](https://ssc.gov.in/api/attachment/uploads/masterData/Results/writeup_28112025.pdf) |
| `national-ssc-stenographer-grade-c-d` | SSC Stenographer 2026 | active | 2026-04-24 | CBT 2026-09-09 → 2026-09-15; Skill Test (blank, not notified) | [notice](https://ssc.gov.in/api/attachment/uploads/masterData/NoticeBoards/Notice_of_adv_steno_2026.pdf); [corrigendum 31.08.2026](https://ssc.gov.in/api/attachment/uploads/masterData/NoticeBoards/Steno_2026_Dates_31082026.pdf) |
| `sbi-po` | SBI PO 2025 | completed | 2025-06-24 | cycle-only (held: Prelims 2025-08-04 → 05; Mains 2025-09-13) | [CRPD/PO/2025-26/04](https://sbi.bank.in/documents/77530/52947104/1_Detailed_Adv.2025_23.06.2025.pdf); [prelims page](https://sbi.bank.in/web/careers/po-pre-result-2025) |
| `sbi-po` | SBI PO 2026 | active | 2026-06-18 | cycle-only (held: Prelims 2026-08-01 → 02; Mains 2026-09-12; Interview from 2026-11-18) | [CRPD/PO/2026-27/09](https://sbi.bank.in/csfile/18062026_1_Detailed_Adv.2026.pdf); [prelims page](https://sbi.bank.in/web/careers/popre-results-2026); [Phase-III notice](https://sbi.bank.in/webfiles/uploads/files_2627/10/Notice.pdf) |
| `ibps-po` | IBPS PO 2025 | completed | 2025-07-01 | cycle-only (held: Prelims 2025-08-17 → 24; Mains 2025-10-12) | [CRP PO/MT-XV notification](https://www.ibps.in/wp-content/uploads/Detailed-Notification_CRP-PO-XV_10.7.25.pdf); revised calendar 2025-26 |
| `ibps-po` | IBPS PO 2026 | active | 2026-07-01 | cycle-only (held: Prelims 2026-08-22 → 23; Mains 2026-10-04) | [CRP PO/MT-XVI notification](https://www.ibps.in/wp-content/uploads/Detailed-Notification_CRP-PO-XVI_Final_V1_30.06.2026.pdf); calendar 2026-27 |
| `national-upsc-national-defence-academy-naval-academy-nda-na` | UPSC NDA & NA 2027 (II) | expected | 2027-05-12 | Written Exam 2027-09-19 | [UPSC calendar 2027](https://www.upsc.gov.in/uploads/2026/06/Calendar-Year-2027-Engl-200526.pdf), Sl. 20 |
| `national-upsc-combined-defence-services-cds` | UPSC CDS 2027 (II) | expected | 2027-05-12 | Written Exam 2027-09-19 | [UPSC calendar 2027](https://www.upsc.gov.in/uploads/2026/06/Calendar-Year-2027-Engl-200526.pdf), Sl. 21 |

Notes:
- **Conventions (same as CYC-DATA-1/2/3):**
  - `notification_date` is the registration start for IBPS/SBI, and the upload date for SSC.
  - Year is the year in the cycle name (the IBPS CRP-XVI of 2026 is "2026").
  - `planner_activation_enabled` is `false`.
- **Status:**
  - `active` means a later stage is still running: interview for IBPS PO/SO 2026 and SBI PO 2026, Paper II for SSC JE 2026, Skill Test for Steno 2026.
  - `completed` means the final result or allocation has been published.
- **IBPS exam dates:** these come from IBPS's own published tentative calendars, which the notifications point to; the notifications give only months. Interview dates are published only as "November/December", so no Interview row is given for IBPS.
- **Blank phase dates:** a blank date never overwrites a stored one. Paper II (JE 2026) and Skill Test (Steno 2026) are listed with blank dates so the phase exists on the cycle; fill them in once SSC notifies them.
- **SSC 2025 skill test:** the Steno 2025 Skill Test dates were not in any document read, so they are not listed.
- **UPSC 2027 (II):** these are calendar-only rows; `source_note` begins "CALENDAR (tentative):". Update the same cycle when UPSC publishes the notice.

### Held: `CYC-DATA-4_held_existing_exam_phases.csv`

`sbi-po` and `ibps-po` predate the workbench exports. Their production phase names are not recorded in the repo: they are absent from `existing_cycles.csv`, CYC-DATA-1/2 and the L3 owner mapping. The importer rejects a `phase_name` the exam does not have. To keep the main file's commit clean, the phase rows for these four cycles (Prelims / Mains / Interview, with the dates above) are in a separate file.

Before importing it, run verify Query 6. Rename any `phase_name` in the held file that differs from the production name. If an exam has no such phase at all, add an exam-level template through the wizard / CMS, as CYC-DATA-2 did for its held rows.

## Not reached

| Exam | Host(s) | Result |
|---|---|---|
| RRB NTPC — Graduate (`rrb-ntpc`, exists) | www.rrbcdg.gov.in, rrbcdg.gov.in, rrbapply.gov.in | Connection reset / proxy 502 on every attempt, after the hosts were added to the environment allowlist. No cycle added. |
| RRB NTPC — Under-graduate | same | Not reached; exam row not added. |
| RRB ALP | same | Not reached; exam row not added. |
| RRB Technician | same | Not reached; exam row not added. |
| IAF AFCAT | afcat.cdac.in, careerindianairforce.cdac.in | Proxy 502 (upstream unreachable from this environment); exam row not added. |
| MPSC Rajyaseva (`maharashtra-mpsc-rajyaseva-maharashtra-civil-services`, exists) | mpsc.gov.in | The site responded, but it is a script-rendered app. A web search restricted to mpsc.gov.in returned no notice PDF. The only copies found of Advt 132/2025 (Gazetted Civil Services Combined Prelims 2026) are on aggregator sites, which are not official. No cycle added. |

## Operator steps

1. **Before applying 329:** run Query 0 of `workbench/sql/REG-ADD-1_verify.sql` against production. Expect 0 rows. Any row is a slug or name collision: stop and report it.
2. **Apply the migration** with `supabase db push` (329 applies with the other pending migrations). Then run Queries 1–4 of `REG-ADD-1_verify.sql`:
   - 3 exams with the orgs shown
   - 7 phase templates
   - org names unique
   - audit rows: exam_create 3, phase_template_create 7, org_create 0
3. **Import the cycles: dry-run, then commit.**

   ```bash
   export CCP_API_BASE=https://<host>
   export CCP_ADMIN_JWT=<admin access token>
   python scripts/cycles_bulk_import.py workbench/cycles/CYC-DATA-4_cycles.csv --reviewer "<your name>"
   python scripts/cycles_bulk_import.py workbench/cycles/CYC-DATA-4_cycles.csv --reviewer "<your name>" --mode commit
   ```

   The dry-run must report 0 row errors: 12 cycles, all new. If it reports a cycle as existing, check that it is the same cycle; the importer matches on `exam_slug` + `cycle_name`.
4. **Verify with single-operator review.** This requires `ELIG_SINGLE_OPERATOR_REVIEW` to be on. Every `source_url` is https on the official domain of the exam's conducting organization (ssc.gov.in, ibps.in, sbi.bank.in, upsc.gov.in).

   ```bash
   python scripts/cycles_bulk_import.py workbench/cycles/CYC-DATA-4_cycles.csv --reviewer "<your name>" --mode verify-dry-run --single-operator
   python scripts/cycles_bulk_import.py workbench/cycles/CYC-DATA-4_cycles.csv --reviewer "<your name>" --mode verify --single-operator
   ```

   The verify-dry-run lists which cycles qualify and why any others do not. A second admin can instead run `--mode verify` without `--single-operator`.
5. **Held phases (SBI PO / IBPS PO):**
   - Run Query 6 and correct the phase names in `CYC-DATA-4_held_existing_exam_phases.csv` if needed.
   - Repeat step 3 with that file (dry-run, then commit), then repeat step 4 with that file.
   - Adding phase dates demotes a verified cycle to reviewed, so verify once more after the commit.
6. **Confirm the import:** run Query 5 of `REG-ADD-1_verify.sql`. Record the result as evidence on the `reg-add-1-national-exam-identities` gate in `docs/operator-validation/registry.json`.

## Validation

These checks were computed by the script that wrote the CSVs, plus `app/backend/tests/test_reg_add_1_migration.py`:

- **V1 official sources:** every row has an official https `source_url`, and no row is marked `NON-OFFICIAL`. **pass** (27/27 rows across both files)
- **V2 date order:** `notification_date ≤ phase_start ≤ phase_end` wherever dates are present. **pass**
- **V3 duplicates and clashes:**
  - No duplicate (`exam_slug`, `cycle_name`, `phase_name`). **pass**
  - No (`exam_slug`, `cycle_name`) clash with CYC-DATA-1, CYC-DATA-2 (phases and held), CYC-DATA-3 or `existing_cycles.csv`. **pass** (0 clashes)
- **V4 cycle-level consistency:** cycle-level columns are identical within each cycle. **pass**
- **Importer parser:** `cycle_bulk_import.parse_csv` + `_parse_row` (year bound 2027 as of 2026-12-07) report 0 row errors for both files.
- **Phase names:** every new-exam `phase_name` is one of migration 329's templates. NDA/CDS rows use `Written Exam` (production name, CYC-DATA-2). **pass**
- **Migration 329 local run:** applied to a scratch PostgreSQL 16 with the relevant tables (exams; exam_phases with 242's stream-aware `NULLS NOT DISTINCT` unique indexes; organizations; admin_audit_logs). Template inserts are guarded by `NOT EXISTS`, not `ON CONFLICT`, because 242 dropped 030's template index.
  - Inserts 3 exams, 7 templates, 2 orgs and 12 audit rows.
  - A second apply inserts nothing.
  - With a pre-existing slug and a same-name exam seeded, it skips both with a WARNING and leaves them unchanged.
