# CYC-DATA-2 — phase-wise exam dates, 2020–2026

Compiled 2026-12-03 from `CYC-DATA-1_cycles.csv` source notes (the documents CYC-DATA-1 already read) plus a targeted search for interview/personality-test dates. Status values as of 2026-12-03.

## Counts

- Cycles: **175** (187 CYC-DATA-1 cycles − 12 excluded under L6).
- Phase rows: **241**; cycle-level rows with no phase dates (L5): **20**; total CSV rows: **261**.
- Rows with `NON-OFFICIAL:` prefix: **69**.
- Status change vs CYC-DATA-1: SSC CHSL 2026 `closed` → `active` (Tier-I starts 03.12.2026).

## Validation

- V1 official source_url on every row; phase_start ≤ phase_end; notification_date ≤ earliest phase_start: **pass**.
- V2 cycle-level columns identical within each cycle: **pass**. Stage overlaps (all expected, noted in source_note): IBPS RRB Officer 2026 Mains / Single exam on 2026-12-20; IBPS RRB Officer 2025 Mains / Single exam on 2025-12-28; IBPS RRB Officer 2024 Mains / Single exam on 2024-09-29; IBPS RRB Officer 2023 Mains / Single exam on 2023-09-10; IBPS RRB Officer 2021 Mains / Single exam on 2021-09-25. NDA & NA 2020 (I) and (II) share 06.09.2020 across cycles (held together).
- V3 no duplicate (exam_slug, cycle_name, phase_name): **pass**.
- L3 phase_name match: **done by owner against the production export** (`existing_phases.csv` was not pushed). 81 rows renamed by the owner mapping (table below); 28 rows whose phase name does not exist in the DB moved to `CYC-DATA-2_held_new_phase_names.csv`; 18 cycles left with no phase row keep one cycle-only row. Every remaining phase_name in `CYC-DATA-2_phases.csv` matches production.
- `upsc-cse-2024` Mains has phase_end blank (calendar gives "from 20.09.2024, 5 days"; last day not read).

## Coverage grid (exam × year)

P=Prelims, M=Mains, P1/P2=Phase I/II or Paper 1/2, T1–T3=Tier, W=Written Exam, E=Exam, CBE/CBT, C1/C2=CBT 1/2, PT=Personality Test, CT=Coding Test, S23=Single exam (Scale II/III), APT=Aptitude, ∅=cycle-only row (no phase dates, or all phase rows held), —=no cycle. Multiple cycles in a year are separated by " / ".

| Exam | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| `rbi-grade-b` | — | P1+P2 | P1+P2 | P1+P2 | P1+P2 | P1+P2 | P1+P2 |
| `sebi-grade-a` | P1+P2 | — | P1+P2 | — | P1+P2 | P1+P2 | — |
| `pfrda-grade-a` | P1 | P1+P2 | P1+P2 | — | — | P1+P2 | P1+P2 |
| `ifsca-grade-a` | — | — | — | P1+P2 | P1+P2 | P1+P2 | — |
| `upsc-cse` | P+M+PT | P+M | P+M+PT | — | P+M | P+M | P+M+PT |
| `national-nabard-grade-a` | — | — | — | — | P1 | P1+P2 | — |
| `national-upsc-combined-defence-services-cds` | W / W | W / W | W / W | W / W | W / W | W / W | W / W |
| `national-upsc-national-defence-academy-naval-academy-nda-na` | W / W | W / W | W / W | W / W | W / W | W / W | W / W |
| `national-upsc-capf-assistant-commandant` | W | W | W | W | W | W | W |
| `national-upsc-engineering-services` | P+M+I | P+M | P+M | P+M | P+M | P+M | P+M |
| `national-upsc-indian-forest-service` | P+M | P+M | P+M | P+M | P+M | P+M | P+M |
| `national-ssc-combined-graduate-level-cgl` | T1+T2 | T1+T2 | T1+T2 | T1+T2 | T1+T2 | T1+T2 | T1 |
| `national-ssc-combined-higher-secondary-level-chsl` | T1+T2 | T1+T2 | T1+T2 | T1+T2 | T1+T2 | T1+T2 | T1 |
| `national-ssc-cpo-delhi-police-capf-sub-inspector` | P1+P2 | — | P1+P2 | P1+P2 | P1+P2 | P1+P2 | P1 |
| `national-ssc-gd-constable` | — | CBT | CBT | — | CBT | CBT | CBT |
| `national-ssc-multi-tasking-staff-mts-havaldar` | ∅ | ∅ | CBT | CBT | CBT | CBT | — |
| `national-ibps-clerk` | P+M | P+M | P+M | P+M | P+M | P+M | P+M |
| `national-ibps-rrb-office-assistant` | ∅ | P+M | P+M | M | P+M | P+M | P+M |
| `national-ibps-rrb-officer-scale-i-ii-iii` | S23+M | M+S23 | S23+M | M+S23 | P+M+S23 | P+M+S23 | P+M+S23 |
| `national-rbi-assistant` | — | P+M | — | P+M | — | P+M | — |
| `national-lic-aao-ado` | — | — | — | P+M | — | P+M | — |
| `national-rrb-group-d-level-1` | — | — | — | — | CBT | CBT | — |
| `national-rrb-je-alp-technician` | — | — | — | — | APT / ∅ / ∅ | ∅ / ∅ / ∅ | ∅ / ∅ / ∅ |
| `national-ugc-net` | CBT | CBT | CBT / CBT | CBT / CBT | CBT / CBT | CBT / CBT | CBT / CBT |
| `national-csir-ugc-net` | CBT | CBT | CBT | CBT / CBT | CBT / CBT | CBT / CBT | CBT / CBT |
| `national-ctet-central-teacher-eligibility-test` | — | ∅ / ∅ | ∅ | ∅ | ∅ / ∅ / ∅ | — | ∅ / ∅ |

## Phase-name renames applied (owner mapping, L3)

| exam_slug | emitted name | production name | rows |
|---|---|---|---|
| `national-upsc-capf-assistant-commandant` | Written Exam | Written | 7 |
| `national-upsc-engineering-services` | Personality Test | Interview | 1 |
| `national-upsc-indian-forest-service` | Prelims | CSE Prelims | 7 |
| `national-ssc-combined-graduate-level-cgl` | Tier 1 | Tier I | 7 |
| `national-ssc-combined-graduate-level-cgl` | Tier 2 | Tier II | 6 |
| `national-ssc-combined-higher-secondary-level-chsl` | Tier 1 | Tier I | 7 |
| `national-ssc-combined-higher-secondary-level-chsl` | Tier 2 | Tier II | 6 |
| `national-ssc-cpo-delhi-police-capf-sub-inspector` | Paper 1 | Paper I | 6 |
| `national-ssc-cpo-delhi-police-capf-sub-inspector` | Paper 2 | Paper II | 5 |
| `national-ssc-gd-constable` | CBE | CBT | 5 |
| `national-ssc-multi-tasking-staff-mts-havaldar` | CBE | CBT | 4 |
| `national-ibps-rrb-officer-scale-i-ii-iii` | Single Exam (Scale II & III) | Single exam | 7 |
| `national-rrb-je-alp-technician` | CBAT | Aptitude | 1 |
| `national-ugc-net` | CBT | CBT Paper I + Paper II | 12 |

## New phase names needed — held rows

28 rows moved to `workbench/cycles/CYC-DATA-2_held_new_phase_names.csv` (same columns). Reason for every row: **phase name not in DB — awaiting PHASE-FIX-1**.

| exam_slug | cycle_name | phase_name | phase_start | phase_end | reason |
|---|---|---|---|---|---|
| `ifsca-grade-a` | IFSCA Grade A 2025 | Coding Test | 2026-01-21 | 2026-01-21 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-ssc-combined-graduate-level-cgl` | SSC CGL 2021 | Tier 3 | 2022-08-21 | 2022-08-21 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-ssc-combined-graduate-level-cgl` | SSC CGL 2020 | Tier 3 | 2022-02-06 | 2022-02-06 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-ssc-multi-tasking-staff-mts-havaldar` | SSC MTS 2021 | Paper 1 | 2022-07-05 | 2022-07-26 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-ssc-multi-tasking-staff-mts-havaldar` | SSC MTS 2021 | Paper 2 | 2022-11-06 | 2022-11-06 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-ssc-multi-tasking-staff-mts-havaldar` | SSC MTS 2020 | Paper 1 | 2021-10-05 | 2021-11-02 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-ssc-multi-tasking-staff-mts-havaldar` | SSC MTS 2020 | Paper 2 | 2022-05-08 | 2022-05-08 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-rrb-je-alp-technician` | RRB ALP 2026 | CBT 1 | 2026-11-03 | 2026-11-05 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-rrb-je-alp-technician` | RRB JE 2026 | CBT 1 | 2026-10-27 | 2026-11-02 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-rrb-je-alp-technician` | RRB Technician 2026 | CBT | 2026-10-06 | 2026-10-09 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-rrb-je-alp-technician` | RRB ALP 2025 | CBT 1 | 2026-02-13 | 2026-03-11 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-rrb-je-alp-technician` | RRB ALP 2025 | CBT 2 | 2026-07-28 | 2026-07-28 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-rrb-je-alp-technician` | RRB JE 2025 | CBT 1 | 2026-02-19 | 2026-02-25 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-rrb-je-alp-technician` | RRB JE 2025 | CBT 2 | 2026-07-02 | 2026-07-02 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-rrb-je-alp-technician` | RRB Technician 2025 | CBT | 2026-03-06 | 2026-03-13 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-rrb-je-alp-technician` | RRB ALP 2024 | CBT 1 | 2024-11-25 | 2024-11-29 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-rrb-je-alp-technician` | RRB ALP 2024 | CBT 2 | 2025-05-02 | 2025-05-06 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-rrb-je-alp-technician` | RRB JE 2024 | CBT 1 | 2024-12-16 | 2024-12-18 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-rrb-je-alp-technician` | RRB JE 2024 | CBT 2 | 2025-04-22 | 2025-06-04 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-rrb-je-alp-technician` | RRB Technician 2024 | CBT | 2024-12-19 | 2024-12-30 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-ctet-central-teacher-eligibility-test` | CTET 2026 (II) | Exam | 2026-12-12 | 2026-12-13 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-ctet-central-teacher-eligibility-test` | CTET 2026 (I) | Exam | 2026-02-07 | 2026-02-08 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-ctet-central-teacher-eligibility-test` | CTET 2024 (III) | Exam | 2024-12-14 | 2024-12-15 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-ctet-central-teacher-eligibility-test` | CTET 2024 (II) | Exam | 2024-07-07 | 2024-07-07 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-ctet-central-teacher-eligibility-test` | CTET 2024 (I) | Exam | 2024-01-21 | 2024-01-21 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-ctet-central-teacher-eligibility-test` | CTET 2022 (II) | Exam | 2022-12-28 | 2023-02-07 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-ctet-central-teacher-eligibility-test` | CTET 2021 (II) | Exam | 2021-12-16 | 2022-01-13 | phase name not in DB — awaiting PHASE-FIX-1 |
| `national-ctet-central-teacher-eligibility-test` | CTET 2021 (I) | Exam | 2021-01-31 | 2021-01-31 | phase name not in DB — awaiting PHASE-FIX-1 |

Cycles that became cycle-only (blank phase columns) because all their phase rows are held: SSC MTS 2021, SSC MTS 2020, RRB ALP 2026, RRB JE 2026, RRB Technician 2026, RRB ALP 2025, RRB JE 2025, RRB Technician 2025, RRB JE 2024, RRB Technician 2024, CTET 2026 (II), CTET 2026 (I), CTET 2024 (III), CTET 2024 (II), CTET 2024 (I), CTET 2022 (II), CTET 2021 (II), CTET 2021 (I).

## Excluded cycles (L6 — third-party source_url, no official source reached)

- `upsc-cse` — UPSC CSE 2023
- `national-nabard-grade-a` — NABARD Grade A 2023
- `national-nabard-grade-a` — NABARD Grade A 2022
- `national-nabard-grade-a` — NABARD Grade A 2021
- `national-nabard-grade-a` — NABARD Grade A 2020
- `national-sbi-clerk-junior-associate` — SBI Clerk 2026
- `national-sbi-clerk-junior-associate` — SBI Clerk 2025
- `national-sbi-clerk-junior-associate` — SBI Clerk 2024
- `national-sbi-clerk-junior-associate` — SBI Clerk 2023
- `national-sbi-clerk-junior-associate` — SBI Clerk 2022
- `national-sbi-clerk-junior-associate` — SBI Clerk 2021
- `national-lic-aao-ado` — LIC AAO/ADO 2020

## Not reached / open items

- **Interview / personality-test dates**: upsc.gov.in, rbi.org.in, sebi.gov.in, pfrda.org.in and ifsca.gov.in are blocked by this container's network proxy, so no official page could be opened. Only 4 PT rows were added (CSE 2020, 2022, 2026; ESE 2020), all NON-OFFICIAL (official PDFs read via search index). Leads not used (month-level or bounds only): RBI Grade B 2026 interviews "September 2026 - October 2026" (rbidocs RollNumbers15102026.pdf); ESE 2025 PT "October-November, 2025"; ESE 2026 PT from 21.09.2026 (end unknown); IFSCA 2024 "Interviews Schedule" notice dated 30.11.2024 (PDF not surfaced); CSE 2024 / IFoS 2024 schedule PDFs exist but unread.
- **PET / PST / PME / DV / skill-test stages** (SSC CPO, GD, CAPF AC, RRB) — no dates read; omitted per L2.
- **NABARD Grade A 2024 Phase II** omitted (19 vs 20 Oct 2024 conflict). Phases missing where CYC-DATA-1 had blanks: IBPS RRB OA 2020 and 2023 prelims, IBPS RRB Officer 2020–2023 prelims, SSC CGL/CHSL/CPO 2026 second stage (not yet scheduled), RRB ALP/JE 2026 CBT 2.
- **Source URL precision**: where CYC-DATA-1 named the confirming document but not its URL (e.g. PFRDA/IFSCA result notices, IBPS calendars and handouts, some NTA press releases, UPSC result notes), the row cites the cycle's official source_url and names the document in source_note. SEBI 2020 Fifth Corrigendum careerId=157 is inferred from corrigendum order.
- **Scheduled-not-confirmed** dates kept as phase dates (noted per row): SEBI all years, IBPS calendar dates, SSC CHSL 2021 T2 / MTS 2020 P2 / CPO 2025 P2, PFRDA 2020/2026 Phase II, RBI Assistant 2025 Mains, CTET 2021 (II) end, and all future 2026–27 stages.
