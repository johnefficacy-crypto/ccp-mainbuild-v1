# CYC-DATA-2 — phase-wise exam dates, 2020–2026

Compiled 2026-12-03 from `CYC-DATA-1_cycles.csv` source notes (the documents CYC-DATA-1 already read) plus a targeted search for interview/personality-test dates. Status values as of 2026-12-03.

## Counts

- Cycles: **175** (187 CYC-DATA-1 cycles − 12 excluded under L6).
- Phase rows: **269**; cycle-level rows with no phase dates (L5): **2**; total CSV rows: **271**.
- Rows with `NON-OFFICIAL:` prefix: **74**.
- Status change vs CYC-DATA-1: SSC CHSL 2026 `closed` → `active` (Tier-I starts 03.12.2026).

## Validation

- V1 official source_url on every row; phase_start ≤ phase_end; notification_date ≤ earliest phase_start: **pass**.
- V2 cycle-level columns identical within each cycle: **pass**. Stage overlaps (all expected, noted in source_note): IBPS RRB Officer 2026 Mains / Single Exam (Scale II & III) on 2026-12-20; IBPS RRB Officer 2025 Mains / Single Exam (Scale II & III) on 2025-12-28; IBPS RRB Officer 2024 Mains / Single Exam (Scale II & III) on 2024-09-29; IBPS RRB Officer 2023 Mains / Single Exam (Scale II & III) on 2023-09-10; IBPS RRB Officer 2021 Mains / Single Exam (Scale II & III) on 2021-09-25. NDA & NA 2020 (I) and (II) share 06.09.2020 across cycles (held together).
- V3 no duplicate (exam_slug, cycle_name, phase_name): **pass**.
- L3 phase_name match: **PENDING** — `existing_phases.csv` was not present on `origin/data/cyc-data-1` at commit time (head 723bf6c). Every phase_name is therefore listed below as unverified; a follow-up commit re-matches them once the file lands.
- `upsc-cse-2024` Mains has phase_end blank (calendar gives "from 20.09.2024, 5 days"; last day not read).

## Coverage grid (exam × year)

P=Prelims, M=Mains, P1/P2=Phase I/II or Paper 1/2, T1–T3=Tier, W=Written Exam, E=Exam, CBE/CBT, C1/C2=CBT 1/2, PT=Personality Test, CT=Coding Test, S23=Scale II/III single exam, ∅=cycle without phase dates, —=no cycle. Multiple cycles in a year are separated by " / ".

| Exam | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| `rbi-grade-b` | — | P1+P2 | P1+P2 | P1+P2 | P1+P2 | P1+P2 | P1+P2 |
| `sebi-grade-a` | P1+P2 | — | P1+P2 | — | P1+P2 | P1+P2 | — |
| `pfrda-grade-a` | P1 | P1+P2 | P1+P2 | — | — | P1+P2 | P1+P2 |
| `ifsca-grade-a` | — | — | — | P1+P2 | P1+P2 | P1+P2+CT | — |
| `upsc-cse` | P+M+PT | P+M | P+M+PT | — | P+M | P+M | P+M+PT |
| `national-nabard-grade-a` | — | — | — | — | P1 | P1+P2 | — |
| `national-upsc-combined-defence-services-cds` | W / W | W / W | W / W | W / W | W / W | W / W | W / W |
| `national-upsc-national-defence-academy-naval-academy-nda-na` | W / W | W / W | W / W | W / W | W / W | W / W | W / W |
| `national-upsc-capf-assistant-commandant` | W | W | W | W | W | W | W |
| `national-upsc-engineering-services` | P+M+PT | P+M | P+M | P+M | P+M | P+M | P+M |
| `national-upsc-indian-forest-service` | P+M | P+M | P+M | P+M | P+M | P+M | P+M |
| `national-ssc-combined-graduate-level-cgl` | T1+T2+T3 | T1+T2+T3 | T1+T2 | T1+T2 | T1+T2 | T1+T2 | T1 |
| `national-ssc-combined-higher-secondary-level-chsl` | T1+T2 | T1+T2 | T1+T2 | T1+T2 | T1+T2 | T1+T2 | T1 |
| `national-ssc-cpo-delhi-police-capf-sub-inspector` | P1+P2 | — | P1+P2 | P1+P2 | P1+P2 | P1+P2 | P1 |
| `national-ssc-gd-constable` | — | CBE | CBE | — | CBE | CBE | CBE |
| `national-ssc-multi-tasking-staff-mts-havaldar` | P1+P2 | P1+P2 | CBE | CBE | CBE | CBE | — |
| `national-ibps-clerk` | P+M | P+M | P+M | P+M | P+M | P+M | P+M |
| `national-ibps-rrb-office-assistant` | ∅ | P+M | P+M | M | P+M | P+M | P+M |
| `national-ibps-rrb-officer-scale-i-ii-iii` | S23+M | M+S23 | S23+M | M+S23 | P+M+S23 | P+M+S23 | P+M+S23 |
| `national-rbi-assistant` | — | P+M | — | P+M | — | P+M | — |
| `national-lic-aao-ado` | — | — | — | P+M | — | P+M | — |
| `national-rrb-group-d-level-1` | — | — | — | — | CBT | CBT | — |
| `national-rrb-je-alp-technician` | — | — | — | — | C1+C2+CBAT / C1+C2 / CBT | C1+C2 / C1+C2 / CBT | C1 / C1 / CBT |
| `national-ugc-net` | CBT | CBT | CBT / CBT | CBT / CBT | CBT / CBT | CBT / CBT | CBT / CBT |
| `national-csir-ugc-net` | CBT | CBT | CBT | CBT / CBT | CBT / CBT | CBT / CBT | CBT / CBT |
| `national-ctet-central-teacher-eligibility-test` | — | E / E | E | ∅ | E / E / E | — | E / E |

## New phase names needed (unverified — L3 file missing)

| exam_slug | proposed phase_name | rows |
|---|---|---|
| `ifsca-grade-a` | Coding Test | 1 |
| `ifsca-grade-a` | Phase I | 3 |
| `ifsca-grade-a` | Phase II | 3 |
| `national-csir-ugc-net` | CBT | 11 |
| `national-ctet-central-teacher-eligibility-test` | Exam | 8 |
| `national-ibps-clerk` | Mains | 7 |
| `national-ibps-clerk` | Prelims | 7 |
| `national-ibps-rrb-office-assistant` | Mains | 6 |
| `national-ibps-rrb-office-assistant` | Prelims | 5 |
| `national-ibps-rrb-officer-scale-i-ii-iii` | Mains | 7 |
| `national-ibps-rrb-officer-scale-i-ii-iii` | Prelims | 3 |
| `national-ibps-rrb-officer-scale-i-ii-iii` | Single Exam (Scale II & III) | 7 |
| `national-lic-aao-ado` | Mains | 2 |
| `national-lic-aao-ado` | Prelims | 2 |
| `national-nabard-grade-a` | Phase I | 2 |
| `national-nabard-grade-a` | Phase II | 1 |
| `national-rbi-assistant` | Mains | 3 |
| `national-rbi-assistant` | Prelims | 3 |
| `national-rrb-group-d-level-1` | CBT | 2 |
| `national-rrb-je-alp-technician` | CBAT | 1 |
| `national-rrb-je-alp-technician` | CBT | 3 |
| `national-rrb-je-alp-technician` | CBT 1 | 6 |
| `national-rrb-je-alp-technician` | CBT 2 | 4 |
| `national-ssc-combined-graduate-level-cgl` | Tier 1 | 7 |
| `national-ssc-combined-graduate-level-cgl` | Tier 2 | 6 |
| `national-ssc-combined-graduate-level-cgl` | Tier 3 | 2 |
| `national-ssc-combined-higher-secondary-level-chsl` | Tier 1 | 7 |
| `national-ssc-combined-higher-secondary-level-chsl` | Tier 2 | 6 |
| `national-ssc-cpo-delhi-police-capf-sub-inspector` | Paper 1 | 6 |
| `national-ssc-cpo-delhi-police-capf-sub-inspector` | Paper 2 | 5 |
| `national-ssc-gd-constable` | CBE | 5 |
| `national-ssc-multi-tasking-staff-mts-havaldar` | CBE | 4 |
| `national-ssc-multi-tasking-staff-mts-havaldar` | Paper 1 | 2 |
| `national-ssc-multi-tasking-staff-mts-havaldar` | Paper 2 | 2 |
| `national-ugc-net` | CBT | 12 |
| `national-upsc-capf-assistant-commandant` | Written Exam | 7 |
| `national-upsc-combined-defence-services-cds` | Written Exam | 14 |
| `national-upsc-engineering-services` | Mains | 7 |
| `national-upsc-engineering-services` | Personality Test | 1 |
| `national-upsc-engineering-services` | Prelims | 7 |
| `national-upsc-indian-forest-service` | Mains | 7 |
| `national-upsc-indian-forest-service` | Prelims | 7 |
| `national-upsc-national-defence-academy-naval-academy-nda-na` | Written Exam | 14 |
| `pfrda-grade-a` | Phase I | 5 |
| `pfrda-grade-a` | Phase II | 4 |
| `rbi-grade-b` | Phase I | 6 |
| `rbi-grade-b` | Phase II | 6 |
| `sebi-grade-a` | Phase I | 4 |
| `sebi-grade-a` | Phase II | 4 |
| `upsc-cse` | Mains | 6 |
| `upsc-cse` | Personality Test | 3 |
| `upsc-cse` | Prelims | 6 |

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
