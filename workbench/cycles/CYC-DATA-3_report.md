# CYC-DATA-3 — exam-cycle registry refresh (2026/2027 cycles)

Compiled 2026-12-04 from official sources only. Status values are as of 2026-12-04. The PDFs were read in memory; none were saved or committed.

## Counts

- New cycles: **6**. 3 are notified and 3 come from the official UPSC 2027 calendar.
- CSV rows (one per cycle × phase): **9**. No cycle-only rows.
- Status corrections: **0**.
- Held rows (new phase names needed): **0**, so there is no `CYC-DATA-3_held_new_phase_names.csv`.
- Rows with a `NON-OFFICIAL:` source: **0**.

## Operator blocker: year bound

`app/backend/app/exam_intelligence/cycle_bulk_import.py:95` sets `YEAR_MIN, YEAR_MAX = 2020, 2026`. Every row in this file has `year` 2027, so a dry run will reject all 9 rows ("year: must be between 2020 and 2026") until the bound is raised.

Raising it is a code change and is out of scope for this data-only PR. The year convention is unchanged from CYC-DATA-1, where the year is the examination year in the cycle name (for example, UPSC ESE 2026 was notified in 2025 and has year 2026).

## New cycles

| Exam | Cycle | Notified / calendar | Notification date | Last date to apply | Exam date(s) | Status | Source |
|---|---|---|---|---|---|---|---|
| `national-upsc-national-defence-academy-naval-academy-nda-na` | UPSC NDA & NA 2027 (I) | Notified (Notice No.3/2027 NDA-I) | 2026-12-02 | 2026-12-22 (6:00 PM) | Written Exam 2027-04-11 | open | [notice](https://www.upsc.gov.in/uploads/2026/09/Notif-NDANA-I-27-Engl-02122027.pdf) |
| `national-upsc-combined-defence-services-cds` | UPSC CDS 2027 (I) | Notified (Notice No.4/2027-CDS-I) | 2026-12-02 | 2026-12-22 (6:00 PM) | Written Exam 2027-04-11 | open | [notice](https://www.upsc.gov.in/uploads/2026/09/Notif-CDSE-I-27-Engl-02122027.pdf) |
| `national-upsc-engineering-services` | UPSC ESE 2027 | Notified (Notice No.02/2027-ENGG.) | 2026-09-16 | 2026-10-06 | Prelims 2027-01-31; Mains 2027-06-18 | closed | [notice](https://www.upsc.gov.in/uploads/2026/09/Notif-ESEP-2027-Engl-160926.pdf) |
| `upsc-cse` | UPSC CSE 2027 | Calendar (tentative) | 2027-01-13 | 2027-02-02 | Prelims 2027-05-23; Mains from 2027-08-20 (5 days) | expected | [calendar](https://www.upsc.gov.in/uploads/2026/06/Calendar-Year-2027-Engl-200526.pdf) |
| `national-upsc-indian-forest-service` | UPSC IFoS 2027 | Calendar (tentative) | 2027-01-13 | 2027-02-02 | CSE Prelims 2027-05-23; Mains from 2027-11-21 (7 days) | expected | [calendar](https://www.upsc.gov.in/uploads/2026/06/Calendar-Year-2027-Engl-200526.pdf) |
| `national-upsc-capf-assistant-commandant` | UPSC CAPF AC 2027 | Calendar (tentative) | 2027-02-17 | 2027-03-09 | Written 2027-07-04 | expected | [calendar](https://www.upsc.gov.in/uploads/2026/06/Calendar-Year-2027-Engl-200526.pdf) |

Notes:
- **Status:**
  - `open`: the application window is running.
  - `closed`: applications have closed and the exam has not started.
  - `expected`: the cycle is not yet notified (the endpoint vocabulary is expected/open/active/closed/completed/cancelled).
- **Calendar-only cycles:** each has a `source_note` beginning "CALENDAR (tentative):". When UPSC publishes the notice, update the same cycle (match by `exam_slug` + `cycle_name`); do not add a duplicate.
- **Mains end dates:** the CSE Mains and IFoS Mains `phase_end` are blank because the calendar gives a start date and a duration, not a last day. A blank date never overwrites a stored one.
- **Checked against the Examination Calendar page (2026-12-04):** the 2027 calendar linked there is still the 20.05.2026 version, with no revision. The 2026-12-02 notices match its NDA/CDS (I) row.
- **NDA & NA 2027 (II) / CDS 2027 (II):** the calendar gives notification 12.05.2027, after the 2027-03-31 cut-off, so they are not added.
- **Phase names:** all match production names already used for these exams (CYC-DATA-2): Written Exam, Prelims, Mains, CSE Prelims, Written.
- **Planner flag:** `planner_activation_enabled` is `false`, the same as these exams' 2026 cycles.

## Status corrections

None. No official source read today shows a status change after 2026-12-03:
- **IBPS:** the tentative calendar (16.01.2026) still has the RRB OA prelims on 6, 12 and 13 Dec 2026 (stays `closed`), RRB Officer Mains / Single exam on 20 Dec 2026 and CSA Mains on 27 Dec 2026 (stay `active`).
- **SSC:** the 01.10.2026 schedule notice is the latest schedule read; it is consistent with SSC CHSL 2026 being `active`.
- **SBI Clerk 2026** `notification_date` is still blank: sbi.co.in redirects to sbi.bank.in, which this session could not reach (see below).

Observation, not a correction (it predates 2026-12-03): UPSC CSE 2026 is stored as `completed`, but its Personality Test phase runs 2026-12-07 to 2027-02-12. The owner may want `active` once interviews start.

## Checked, no cycle added

| Exam | What was read | Why there is no row |
|---|---|---|
| SSC GD Constable 2027 | SSC Tentative Calendar 2026-27 ([pdf](https://ssc.gov.in/api/attachment/uploads/masterData/ExamCalendar/Tentative_Calendar2026_27_08012026.pdf)): advertisement "September 2026", closing "October 2026", exam "January – March 2027" | The calendar gives months, not a notification date, and the published notice was not located on ssc.gov.in (its notice board is rendered by script and was not readable). No date is inferred. |
| SSC MTS 2026 | Same calendar: advertisement "June 2026", closing "July 2026", exam "September – November 2026" | Same reason. |
| SSC CGL / CHSL / CPO 2027 | No SSC calendar for 2027-28 was found | Rule (b) is not met. |
| IBPS 2027 cycles | IBPS Tentative Calendar 2026-27 ([pdf](https://www.ibps.in/wp-content/uploads/IBPS_CALENDAR_2026-27_final.pdf)) covers only CRP-XVI / RRBs-XV | The 2027-28 calendar is not published. |
| RBI Assistant | Search of rbi.org.in: the latest advertisement is dated 16 Feb 2026 (Panel Year 2025), already in the registry | Nothing new. |
| LIC AAO / ADO | Search of licindia.in: the latest AAO is the 2025 32nd batch (in the registry). A zonal ADO notice (Bhopal, June 2026) exists | A zonal ADO notice is not a national cycle; not added. |
| CTET | ctet.nic.in: the latest bulletin is "CTET SEPT 2026" (= CTET 2026 (II), already in the registry) | Nothing new. |
| UGC NET / CSIR NET | ugcnet.nta.ac.in shows no December 2026 schedule change | Nothing new. |
| UPSC (others) | The 2027 calendar has CGS, IES/ISS, CMS and LDCE exams | Not among the 27 exam slugs. |

## Not reached

| Exam(s) | Host | Result |
|---|---|---|
| RRB Group D, RRB ALP/JE/Technician | www.rrbcdg.gov.in | Connection reset on every attempt (proxy: tunnel closed mid-exchange). Other RRB hosts are not on this environment's allowlist. |
| SBI Clerk (2026 `notification_date`; any 2027 cycle) | sbi.co.in → sbi.bank.in | sbi.bank.in is not on this environment's allowlist. |
| SSC notice board (GD 2027, MTS 2026 notices) | ssc.gov.in | Site reachable and calendar PDF read; the notice list is rendered by script and could not be read. |

## Validation

Computed by the script that wrote the CSV (kept outside the repo):

- **V1** every row has an official `source_url` (upsc.gov.in): **pass** (9/9).
- **V2** `notification_date ≤ phase_start ≤ phase_end` where dates are present: **pass** (0 violations).
- **V3** no duplicate (`exam_slug`, `cycle_name`, `phase_name`): **pass**. No clash with an existing (`exam_slug`, `cycle_name`) in `CYC-DATA-1_cycles.csv`, `CYC-DATA-2_phases.csv`, `CYC-DATA-2_held_new_phase_names.csv` or `existing_cycles.csv`: **pass** (0 clashes).
- **V4** cycle-level columns are identical within each cycle: **pass** (6/6 cycles).
- **Phase names:** every `phase_name` exists for its exam in `CYC-DATA-2_phases.csv`: **pass**.
- **`source_note` length:** at most 500 characters (importer limit); maximum 313: **pass**.
