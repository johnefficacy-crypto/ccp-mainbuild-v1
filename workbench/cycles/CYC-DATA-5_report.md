# CYC-DATA-5 / REG-ADD-2 — wave 5 exam identities and their cycles

Compiled 2026-12-22. Statuses are as of 2026-12-22. The only sources used are the notices already on `main` under `workbench/eligibility/sources/<exam_slug>/<year>.txt` (+ `.server.txt`, `.manifest.json`) for the 12 rows of `workbench/eligibility/waves/wave5.csv`. No official site was fetched.

## Summary

- **Exams added:** 10, by migration `358_reg_add_2_wave_5_exam_identities.sql`.
- **Existing exams reused:** 2 (`rrb-ntpc`, `national-rrb-group-d-level-1`).
- **Cycles to import:** 11 in `CYC-DATA-5_cycles.csv` (26 rows). 10 are on the new exams; 1 is a cycle-only row on `rrb-ntpc`.
- **Held:** `CYC-DATA-5_held_existing_exams.csv` (3 rows) — the `rrb-ntpc` phase rows, and the `RRB Group D 2025` cycle, which **already exists** and is therefore not in the import file.
- **Rows with a `NON-OFFICIAL` source:** 0.
- **Importer allowlist:** four conducting bodies had no entry in `official_domains.py`; without one the importer rejects every row of their exams. Entries were added (see "Official-domain allowlist").

## Why a migration (and not the wizard)

Same reason as REG-ADD-1: `POST /api/admin/exam-intelligence-cms/exams` always derives the slug from the name, so it cannot produce the fixed slugs the wave-5 source folders already use, and a slug is immutable after creation. Migration 358 follows the guarded, additive data-migration path of 244, 312 and 329.

**Migration number: 358.** The highest number on `origin/main` is 357 (`357_cat_state_1_state_categories.sql`; the brief's "356" predates the CAT-STATE-1 merge). The only open PR on 2026-12-22 (AI-1-FIX1) touches no file under `app/supabase/migrations/`. `scripts/check_migration_numbers.sh pr origin/main` reports 358 contiguous from 357.

## Exams added (migration 358)

| Slug | Name | Conducting body | Level | Cadence | Phase templates (exam-level) |
|---|---|---|---|---|---|
| `national-rrb-ntpc-undergraduate` | RRB NTPC (Under Graduate) | Railway Recruitment Boards | national | annual | CBT 1, CBT 2, Typing Skill Test, Document Verification, Medical Examination |
| `national-rrb-assistant-loco-pilot-alp` | RRB Assistant Loco Pilot (ALP) | Railway Recruitment Boards | national | annual | CBT 1, CBT 2, CBAT, Document Verification, Medical Examination |
| `national-rrb-technician` | RRB Technician | Railway Recruitment Boards | national | annual | CBT, Document Verification, Medical Examination |
| `national-rrb-junior-engineer-je` | RRB Junior Engineer (JE) | Railway Recruitment Boards | national | annual | CBT 1, CBT 2, Document Verification, Medical Examination |
| `national-kvs-nvs-teachers` | KVS & NVS Teacher Recruitment | Kendriya Vidyalaya Sangathan (joint with Navodaya Vidyalaya Samiti) | national | irregular | Tier 1, Tier 2, Interview, Skill Test |
| `gujarat-civil-judge` | Gujarat Civil Judge | High Court of Gujarat | state: Gujarat | irregular | Preliminary Examination, Main Written Examination, Viva-voce |
| `gujarat-gpsc-class-1-2` | GPSC Gujarat Administrative Service Class 1 & Gujarat Civil Services Class 1-2 | Gujarat Public Service Commission | state: Gujarat | annual | Prelims, Mains, Interview |
| `gujarat-gpsc-dyso-deputy-mamlatdar` | GPSC Deputy Section Officer / Deputy Mamlatdar | Gujarat Public Service Commission | state: Gujarat | irregular | Prelims, Mains |
| `gujarat-tat-secondary` | Gujarat TAT (Secondary) | State Examination Board, Gujarat | state: Gujarat | irregular | Prelims, Mains |
| `gujarat-tat-higher-secondary` | Gujarat TAT (Higher Secondary) | State Examination Board, Gujarat | state: Gujarat | irregular | Prelims, Mains |

**Fields set on each exam:** `exam_type` = recruitment, `management_mode` = light, `cadence` as above, `is_active` = the column default (true), `metadata.created_by` = `REG-ADD-2`.

**How state is recorded.** Existing state-level exams carry their state on the conducting organization (`organizations.state`, full state name — the column CAT-STATE-1 / migration 357 and `_exam_org_state` read). 358 does the same: the three Gujarat bodies are created with `state = 'Gujarat'` (GPSC also with `type = 'state_psc'`), and each Gujarat exam repeats it as `metadata {"level": "state", "state": "Gujarat"}`. The national exams have `metadata.level = 'national'` and an organization with no state.

**KVS & NVS.** The conducting organization is Kendriya Vidyalaya Sangathan; `metadata.joint_organizations` lists both Kendriya Vidyalaya Sangathan and Navodaya Vidyalaya Samiti, and `metadata.examining_agency` records CBSE, which runs the examination on their behalf.

**Where the templates come from** (each notice's own stage list):

| Exam | Notice text |
|---|---|
| RRB NTPC (UG), CEN 07/2026 para 13 | "The recruitment process shall involve 1st Stage Computer Based Test (CBT), 2nd Stage Computer Based Test (CBT) and Document Verification/Medical Examination"; "(c) The Computer Based Typing Skill Test (CBTST) for … Junior Clerk Cum Typist …" |
| RRB ALP, CEN 01/2026 para 12 | "(i) First Stage CBT (CBT-1) (ii) Second Stage CBT (CBT-2) (iii) Computer Based Aptitude Test (CBAT) (iv) Document Verification (DV) and (v) Medical Examination (ME)" |
| RRB Technician, CEN 02/2026 para 16 | "(i) Computer Based Test (CBT) (ii) Document Verification (DV) and (iii) Medical Examination (ME)" |
| RRB JE, CEN 04/2026 para 13 | "(i) 1st Stage Computer Based Test (CBT-I) (ii) 2nd Stage Computer Based Test (CBT-II) (iii) Document Verification (DV) (iv) Medical Examination (ME)" |
| KVS & NVS, Notification 01/2025 | "There will be two tier examination followed by Interview …"; "… two tier examination followed by Skill Test …" |
| Gujarat Civil Judge, RC/0719/2024-25 | "Preliminary Examination (Elimination Test)", "Main Written Examination", "Viva-voce Test (Oral Interview)" |
| GPSC Class 1-2, Advt 5/2026-27 | preliminary examination, main (written) examination, interview (150 marks) |
| GPSC DySO, Advt 08/2025-26 | Preliminary Test, main written examination; the final result rests on the main written examination alone (no interview) |
| Gujarat TAT (S) / (HS) 2026 | two-stage test: "Preliminary Exam" (multiple choice), "Mains Exam" (descriptive) |

`phase_kind` uses migration 210's vocabulary: `objective_written`, `descriptive_written`, `mixed_written` (KVS Tier 2: objective + descriptive), `interview`, `document_verification`, `medical`. `other` is used only for Typing Skill Test, CBAT and Skill Test.

Not made a template: the Civil Judge "Test of Gujarati Language" (held with the Preliminary Examination only for candidates who did not pass SSC/HSC with Gujarati) and RRB Group D's PET (existing exam, not touched).

## Existing exams reused

| Slug | In repo since | What this batch does |
|---|---|---|
| `rrb-ntpc` | migration 110; org set by 312 | One cycle-only row (`RRB NTPC Graduate 2026`). Its production phase names are not recorded in the repo, so the phase rows are held. |
| `national-rrb-group-d-level-1` | 312; cycles in CYC-DATA-1 / CYC-CHK-1 | Nothing imported. The cycle `RRB Group D 2025` (year 2025) already exists with phase `CBT` 2026-08-03 → 2026-08-25. |

**2027 cleanup item — `national-rrb-je-alp-technician`.** The combined row stays exactly as it is; 358 does not read or write it. From wave 5 on, JE, ALP and Technician each have their own exam row (they are separate CENs with different stages). Decide in 2027 whether to retire the combined row (`is_active = false`) or archive it, after its cycles and any packs are re-pointed.

## Cycles (`CYC-DATA-5_cycles.csv`)

`cycle_name` and `year` are exactly as in `wave5.csv`. `source_url` is the `official_url` of `wave5.csv`. `planner_activation_enabled` is false on every row.

| Exam | Cycle | Status | Reason | Notification date | Line used |
|---|---|---|---|---|---|
| `rrb-ntpc` | RRB NTPC Graduate 2026 | active | Applications closed 06.11.2026; no CBT date in the notice | 2026-09-26 | CEN 06/2026: "Date of Indicative Notice in Employment News 26.09.2026" |
| `national-rrb-ntpc-undergraduate` | RRB NTPC Undergraduate 2026 | active | Applications closed 13.11.2026; no CBT date in the notice | 2026-09-26 | CEN 07/2026: "Date of Indicative Notice in Employment News 26.09.2026" |
| `national-rrb-assistant-loco-pilot-alp` | RRB ALP 2026 | active | Applications closed 14.06.2026; no CBT date in the notice | 2026-03-21 | CEN 01/2026: "Date of Indicative Notice in Employment News 21.03.2026" |
| `national-rrb-technician` | RRB Technician 2026 | active | Applications closed 29.07.2026; no CBT date in the notice | 2026-05-23 | CEN 02/2026: "Date of Indicative Notice in Employment News 23.05.2026" |
| `national-rrb-junior-engineer-je` | RRB JE 2026 | active | Applications closed 13.09.2026; no CBT date in the notice | 2026-07-25 | CEN 04/2026: "Date of Indicative Notice in Employment News. 25.07.2026" |
| `gujarat-civil-judge` | Gujarat Civil Judge 2025 | completed | Every scheduled stage is past (viva-voce Aug/Sep 2025) | 2025-01-30 | RC/0719/2024-25, p.13: "Date :- 30/01/2025 … Registrar (Recruitment)" |
| `national-kvs-nvs-teachers` | KVS-NVS Teachers 2025 | active | Registration closed 04.12.2025; no stage date or result in the notice | 2025-11-14 | **No notice date printed** — application start: "Registration Open 14th November 2025 (10.00AM)" |
| `gujarat-gpsc-class-1-2` | GPSC Class 1-2 2026 | active | Mains tentatively 05–10 Oct 2026; interview not dated | 2026-04-02 | **No advertisement date printed** — application start: "તા- ૦૨/૦૪/૨૦૨૬ (૧૩-૦૦ કલાક) થી તા- ૧૬/૦૪/૨૦૨૬ (૨૩-૫૯ કલાક)" |
| `gujarat-gpsc-dyso-deputy-mamlatdar` | GPSC DySO 2025 | completed | Every scheduled stage is past (mains tentatively Feb 2026; no interview) | 2025-06-25 | **No advertisement date printed** — application start: "તા.૨૫/૦૬/૨૦૨૫ … થી તા.૦૯/૦૭/૨૦૨૫" |
| `gujarat-tat-secondary` | Gujarat TAT (S) 2026 | completed | Every scheduled stage is past (mains June 2026) | 2026-02-12 | Notification header "તા:૧૨/૦૨/૨૦૨૬"; schedule row 1 (date published) "૧૨/૦૨/૨૦૨૬" |
| `gujarat-tat-higher-secondary` | Gujarat TAT (HS) 2026 | completed | Every scheduled stage is past (mains May 2026, tentative) | 2026-02-05 | Notification header "તા:૦૫/૦૨/૨૦૨૬"; schedule row 1 (date published) "05/02/2026" |

Held, not imported:

| Exam | Cycle | Status | Notification date | Why held |
|---|---|---|---|---|
| `national-rrb-group-d-level-1` | RRB Group D 2025 | completed (as stored) | **stored: 2026-01-30** · printed on the CEN: 2025-12-27 ("Date of Indicative Notice in Employment News 27.12.2025") | The cycle exists. Importing the row would overwrite `notification_date` and `source_url` on it. |

### Phase dates

Dates are present only where the notice states a day. A stage the notice dates only by month is left blank.

| Cycle | Phase | Start | End | From the notice |
|---|---|---|---|---|
| Gujarat Civil Judge 2025 | Preliminary Examination | 2025-03-23 | 2025-03-23 | Tentative Schedule: "23/03/2025 (Sunday)" |
| Gujarat Civil Judge 2025 | Main Written Examination | 2025-06-15 | 2025-06-15 | "15/06/2025 (Sunday)" |
| Gujarat Civil Judge 2025 | Viva-voce | — | — | "August/September-2025" |
| GPSC Class 1-2 2026 | Prelims | 2026-06-07 | 2026-06-07 | "તા-૦૭/૦૬/૨૦૨૬" |
| GPSC Class 1-2 2026 | Mains | 2026-10-05 | 2026-10-10 | tentative, 05 to 10 October 2026 |
| GPSC Class 1-2 2026 | Interview | — | — | not in the advertisement |
| GPSC DySO 2025 | Prelims | 2025-09-07 | 2025-09-07 | tentative, "તા.૦૭/૦૯/૨૦૨૫" |
| GPSC DySO 2025 | Mains | — | — | tentative, February 2026 |
| Gujarat TAT (S) 2026 | Prelims | 2026-04-26 | 2026-04-26 | schedule row 4, "૨૬/૦૪/૨૦૨૬" |
| Gujarat TAT (S) 2026 | Mains | — | — | June 2026 |
| Gujarat TAT (HS) 2026 | Prelims | 2026-03-29 | 2026-03-29 | schedule row 4, "29/03/2026" |
| Gujarat TAT (HS) 2026 | Mains | — | — | May 2026 (tentative) |
| All RRB and KVS-NVS cycles | every phase | — | — | no stage date in the notice |

The RRB and KVS-NVS cycles carry their written / test stages as phase rows with blank dates (CBT 1, CBT 2, CBAT, Typing Skill Test, CBT, Tier 1, Tier 2, Interview, Skill Test). Document Verification and Medical Examination exist as templates but are not given cycle rows.

## Notes — read before importing

1. **RRB notification date.** The detailed CENs print no issue date of their own; the only notice date they print is the "Date of Indicative Notice in Employment News". That date is used, and quoted in each `source_note`.
2. **Three cycles use the application start date** because the notice prints no date: KVS-NVS Teachers 2025, GPSC Class 1-2 2026, GPSC DySO 2025. Each `source_note` says so.
3. **"completed" is schedule-based on four cycles** (Civil Judge 2025, GPSC DySO 2025, TAT (S) 2026, TAT (HS) 2026): every stage the notice schedules is past, but the source folder holds no result notice. Confirm against the official site at the dry-run; change the status in the CSV to `active` if a stage is still open.
4. **Tentative dates.** The Civil Judge schedule, the GPSC Class 1-2 mains window and the GPSC DySO preliminary date are printed as tentative. They are the dates as notified, not as held.
5. **RRB Group D 2025 already exists.** Its stored `notification_date` (2026-01-30) came from a non-official source (CYC-DATA-1); the CEN prints 27.12.2025 as the indicative-notice date and 31.01.2026 as the application opening. The held row carries the printed date. Whether to import it is an operator decision: it is a material change to an existing cycle and returns it to `reviewed`.
6. **Gujarati text.** The Gujarati notices use a legacy font and the committed text extracts garble some letters. Quoted Gujarati strings are restricted to dates and digits, which extract cleanly.

## Official-domain allowlist

The importer rejects a row when the exam's conducting organization has no entry in `app/backend/app/exam_intelligence/official_domains.py` ("no official-domain allowlist for organization …"), in every mode. Four wave-5 bodies had none. Added:

| Organization | Domains |
|---|---|
| Kendriya Vidyalaya Sangathan / KVS | kvsangathan.nic.in, navodaya.gov.in, cbse.gov.in, cdnbbsr.s3waas.gov.in |
| High Court of Gujarat | gujarathighcourt.nic.in, hc-ojas.gujarat.gov.in |
| Gujarat Public Service Commission / GPSC | gpsc.gujarat.gov.in, gpsc-ojas.gujarat.gov.in |
| State Examination Board, Gujarat | sebexam.org |

`cdnbbsr.s3waas.gov.in` is the NIC S3WaaS CDN that serves the KVS site's uploads; it is where the wave-5 `official_url` points. It is a government host shared by many departments, so it proves "government-hosted", not "KVS-authored". If that is too wide, remove it and re-point the KVS row to a kvsangathan.nic.in URL before importing.

The RRB URLs are on `rrb.indianrailways.gov.in`, already covered by `indianrailways.gov.in`.

## Operator steps

1. **Before applying 358:** run Queries 0a, 0b and 0c of `workbench/sql/REG-ADD-2_verify.sql` against production.
   - 0a must return 0 rows. Any row is a slug or name collision: stop and report it.
   - 0b: `Railway Recruitment Boards` exactly once. If a Gujarat body or KVS already exists under the exact name, 358 reuses it; if it exists under a different name, stop — 358 would create a second organization.
   - 0c: the three existing RRB exams, all on `Railway Recruitment Boards`.
2. **Apply the migration** with `supabase db push`. Then run Queries 1–4:
   - 10 exams with the orgs, states and cadences shown
   - 33 phase templates
   - org names unique
   - audit rows: exam_create 10, phase_template_create 33, org_create = the organizations 0b did not find (4 when only RRB existed)
3. **Deploy the backend** so the importer has the new allowlist entries.
4. **Import the cycles: dry-run, then commit.**

   ```bash
   export CCP_API_BASE=https://<host>
   export CCP_ADMIN_JWT=<admin access token>
   python scripts/cycles_bulk_import.py workbench/cycles/CYC-DATA-5_cycles.csv --reviewer "<your name>"
   python scripts/cycles_bulk_import.py workbench/cycles/CYC-DATA-5_cycles.csv --reviewer "<your name>" --mode commit
   ```

   The dry-run must report 0 row errors: 11 cycles, all new. If it reports a cycle as existing, check that it is the same cycle; the importer matches on `exam_slug` + `cycle_name`.
5. **Verify with single-operator review.** This requires `ELIG_SINGLE_OPERATOR_REVIEW` to be on.

   ```bash
   python scripts/cycles_bulk_import.py workbench/cycles/CYC-DATA-5_cycles.csv --reviewer "<your name>" --mode verify-dry-run --single-operator
   python scripts/cycles_bulk_import.py workbench/cycles/CYC-DATA-5_cycles.csv --reviewer "<your name>" --mode verify --single-operator
   ```

   The verify-dry-run lists which cycles qualify and why any others do not. A second admin can instead run `--mode verify` without `--single-operator`.
6. **Held file (`CYC-DATA-5_held_existing_exams.csv`):**
   - Run Query 6. Rename `CBT 1` / `CBT 2` on the `rrb-ntpc` rows to the stored phase names if they differ. If `rrb-ntpc` has no phases at all, create them in the CMS first, or drop those rows — they carry no dates.
   - Decide on the `RRB Group D 2025` row (note 5). Delete it from the file to leave the stored cycle untouched.
   - Then repeat steps 4 and 5 with the held file.
7. **Confirm the import:** run Query 5. Record the result as evidence on the `reg-add-2-wave-5-exam-identities` gate in `docs/operator-validation/registry.json`.

## For the ELIG-PACK-WAVE prompt (wave 5)

| exam_slug | cycle_name | notification_date |
|---|---|---|
| `rrb-ntpc` | RRB NTPC Graduate 2026 | 2026-09-26 |
| `national-rrb-ntpc-undergraduate` | RRB NTPC Undergraduate 2026 | 2026-09-26 |
| `national-rrb-group-d-level-1` | RRB Group D 2025 | 2026-01-30 as stored (2025-12-27 if the held row is imported) |
| `national-rrb-assistant-loco-pilot-alp` | RRB ALP 2026 | 2026-03-21 |
| `national-rrb-technician` | RRB Technician 2026 | 2026-05-23 |
| `national-rrb-junior-engineer-je` | RRB JE 2026 | 2026-07-25 |
| `gujarat-civil-judge` | Gujarat Civil Judge 2025 | 2025-01-30 |
| `national-kvs-nvs-teachers` | KVS-NVS Teachers 2025 | 2025-11-14 |
| `gujarat-gpsc-class-1-2` | GPSC Class 1-2 2026 | 2026-04-02 |
| `gujarat-gpsc-dyso-deputy-mamlatdar` | GPSC DySO 2025 | 2025-06-25 |
| `gujarat-tat-secondary` | Gujarat TAT (S) 2026 | 2026-02-12 |
| `gujarat-tat-higher-secondary` | Gujarat TAT (HS) 2026 | 2026-02-05 |

## Validation

- **V1 official sources:** every row's `source_url` is the `wave5.csv` `official_url`, https, and on the allowlist for the exam's conducting organization; no row is marked `NON-OFFICIAL`. **pass** (29/29 rows across both files)
- **V2 date order:** `notification_date ≤ phase_start ≤ phase_end` wherever dates are present. **pass**
- **V3 duplicates and clashes:** no duplicate (`exam_slug`, `cycle_name`, `phase_name`); no (`exam_slug`, `cycle_name`) clash between `CYC-DATA-5_cycles.csv` and any other file in `workbench/cycles/`. **pass** (the one clash, `RRB Group D 2025`, is in the held file by design)
- **V4 cycle-level consistency:** status and notification date are identical within each cycle. **pass**
- **Importer parser:** `cycle_bulk_import.parse_csv` + `_parse_row` (year bound 2027 as of 2026-12-22) report 0 row errors for both files (26 and 3 rows).
- **Phase names:** every new-exam `phase_name` is one of migration 358's templates. **pass**
- **Tests:** `app/backend/tests/test_reg_add_2_migration.py` pins all of the above against the files.
- **Migration 358 local run:** applied to a scratch PostgreSQL 16 with the relevant tables (exams with the cadence and management_mode CHECKs; exam_phases with the phase_kind CHECK and 242's stream-aware `NULLS NOT DISTINCT` unique index; organizations with `uq_organizations_type_short_name_state`; admin_audit_logs).
  - First apply: 5 organizations, 10 exams, 33 templates, 48 audit rows.
  - Second apply: inserts nothing (counts unchanged), one WARNING listing the 10 slugs as already present.
  - With `national-rrb-technician` pre-seeded under another name, an exam named `gujarat tat (secondary)` under another slug, and `Railway Recruitment Boards` / `Gujarat Public Service Commission` (no state) pre-seeded: both exams skipped with a WARNING and left unchanged, the two organizations reused untouched, a WARNING for the GPSC row's missing state, 8 exams and 28 templates created.
  - With `High Court of Gujarat` present twice: the guard raises and nothing is written.
  - `REG-ADD-2_verify.sql` runs against the result and returns the expected row counts.
- **Not done here:** nothing was applied to or imported into any real database; the importer's database-side checks (exam lookup, phase copy, allowlist against the stored organization name) run only at the operator's dry-run.
