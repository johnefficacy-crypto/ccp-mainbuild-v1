# CYC-CHK-1 — cross-check of the 54 held cycles

Date of check: 2026-12-03. Input: `workbench/cycles/CYC-OP1_hold_spotcheck.csv` (79 rows, 54 cycles). Output: `workbench/cycles/CYC-CHK-1_commit.csv`.

## Method and limits

- Rule K1: a date counts as confirmed only when two independent publishers agree with it. The exam body's own site counts as one publisher (two RRB regional sites, or two UPSC pages, count as one).
- **All evidence is web-search result text (titles, URLs, excerpts). Page fetch was blocked in this environment, so no page was opened and read in full.** Times of India, Hindustan Times, Indian Express, NDTV and Jagran Josh did not surface in search; most rows rest on Careers360, Scroll.in, PIB, the exam bodies' own pages and coaching portals.
- `notification_date` is read as the date of the detailed notification/advertisement. Where a short notice came a day or more earlier, the short-notice date is noted but not stored.
- Phase names, cycle names, year, session, status, planner flag and source_url are unchanged. `source_note` carries the cross-check line plus the original note with the non-official markers removed (cut to 500 characters where needed).

## V1 — K5 importer rules

Check script (kept outside the repo, session scratch): `python3 k5_check.py workbench/cycles/CYC-CHK-1_commit.csv workbench/cycles/CYC-OP1_hold_spotcheck.csv` → **V1 PASS** (header, session, note length, cycle-level consistency, phase_start ≤ phase_end, notification ≤ earliest phase_start, K2 frozen columns equal to input).

## V2 — counts

| | cycles | rows |
|---|---|---|
| Input | 54 | 79 |
| Output — confirmed, values unchanged | 45 | 62 |
| Output — one date corrected | 4 | 8 |
| Output total | 49 | 70 |
| Excluded | 5 | 9 |

## V3 — corrected dates

| Cycle | Field | Old → New | Source A | Source B |
|---|---|---|---|---|
| UPSC CSE 2020 | Mains phase_start | 2021-01-07 → 2021-01-08 | PIB https://pib.gov.in/PressReleasePage.aspx?PRID=1707037 "from 8th January 2021 to 17th January 2021" | Careers360 https://news.careers360.com/upsc-ias-mains-2020-result-declared-at-upscgovin-what-next "conducted on January 8, 9, 10, 16 and 17, 2021" |
| IBPS Clerk 2022 | notification_date | 2022-07-01 → 2022-06-30 | Republic World https://www.republicworld.com/education/jobs/ibps-clerk-recruitment-notification-2022-out-application-for-6035-posts-begins-articleshow.html "released the recruitment notification on June 30, 2022" | Bankersadda (Hindi) https://hindi.bankersadda.com/2022/06/ibps-clerk-notification-2022-in-hindi.html (30 June 2022). 1 Jul 2022 = registration start. |
| IBPS RRB Officer 2020 | notification_date | 2020-07-01 → 2020-06-30 | Republic World https://www.republicworld.com/education/ibps-rrb-2020-recruitment-ibps-rrb-notification-ibps-rrb-po (stamped 30 June 2020; "application process to start from July 1, 2020") | Careers360 https://news.careers360.com/ibps-rrb-2020-notification-out-check-details-here "release of IBPS RRB notification 2020: June 30, 2020". 1 Jul 2020 = application start. |
| RRB Technician 2025 | notification_date | 2025-06-28 → 2025-06-27 | RRB Bhopal notice on corrected CEN 02/2025: "published on the websites of RRBs on 27-06-2025" https://rrbbhopal.gov.in/2025/Notice%20on%20Corrected%20version%20of%20CEN%2002-2025.pdf (RRB Secunderabad lists the detailed CEN under 27/06/2025: https://rrbsecunderabad.gov.in/advertisement_category/cen-no-02-2025-technician/) | Careerpower: notification 27 June 2025, applications from 28 June 2025. 28 Jun = corrected-CEN re-upload and registration start. |

The Railway Technician 2025 correction is the least certain of the four: both official quotes come from RRB sites and some RRB listings still show 28/06/2025.

## Excluded cycles (K4)

- **UPSC ESE 2020** (3 row(s)) — Interview phase_end 2021-03-31 NOT confirmed: no source gives 31 March. Scroll.in (https://scroll.in/announcements/985237/upsc-engineering-services-2020-interview-schedule-released-check-roll-no-wise-date) and Careers360 (https://news.careers360.com/upsc-ese-interview-scheduled-2020-released-upscgovin) give a schedule ending 30 March 2021; MADE EASY and another Careers360 page say 8-24 March; PIB final result says "March-April, 2021". Not corrected because the sources disagree with each other. All other dates of this cycle confirmed (notification 2019-09-25, Prelims 2020-01-05, Mains 2020-10-18, Interview start 2021-03-08).
- **IBPS RRB Office Assistant 2022** (2 row(s)) — notification_date 2022-06-07 NOT confirmed: Careers360 (https://news.careers360.com/ibps-rrb-2022-notification-out-at-ibpsin-registration-starts-on-june-7), The Quint and Oliveboard date the release 6 June 2022 (Careers360 calls it a short notice, detailed to follow); Zee News and a mirrored advertisement PDF dated 07.06.2022 support 7 June. Sources disagree on which day the detailed advertisement came out. Phase dates confirmed (Prelims 2022-08-07..08-14, Mains 2022-09-24).
- **IBPS RRB Officer 2022** (2 row(s)) — notification_date 2022-06-07 NOT confirmed: same CRP RRBs-XI notice as the Office Assistant 2022 cycle (6 vs 7 June 2022). Phase dates confirmed (Single exam 2022-09-24, Mains 2022-10-01).
- **RRB JE 2025** (1 row(s)) — No date is stored on this cycle (cycle-only row, notification_date blank), so there was nothing to cross-check; not committed rather than stamped as cross-checked.
- **RRB Technician 2024** (1 row(s)) — notification_date 2024-03-09 NOT confirmed: sources split 8 vs 9 March 2024. 9 Mar: RRB Kolkata CEN 02/2024 page (https://rrbkolkata.gov.in/cen022024.php), RRB Guwahati addendum notice ("published on 09.03.2024"). 8 Mar: RRB Secunderabad listing (https://rrbsecunderabad.gov.in/advertisement_category/cen-no-02-2024), Testbook, Prepp. Likely uploaded 8 Mar, applications from 9 Mar.

## Committed cycles — sources (2025–2026 first, then newest to oldest)

| Cycle | Year | Rows | Result | Sources | Remarks |
|---|---|---|---|---|---|
| RRB ALP 2026 | 2026 | 1 | confirmed | RRB Chandigarh CEN 01/2026 page, Adda247 |  |
| RRB JE 2026 | 2026 | 1 | confirmed | Adda247, Oliveboard | no official date stamp seen; Prepp gives 28 Oct 2026 (outlier) |
| RRB Technician 2026 | 2026 | 1 | confirmed | RRB Secunderabad CEN 02/2026 page, Careers360 |  |
| NABARD Grade A 2025 | 2025 | 2 | confirmed | Oliveboard, Bankersadda | both phases reported as held |
| RRB Group D 2025 | 2025 | 1 | confirmed | Shiksha, Physics Wallah | last CBT day (25 Aug 2026) rests on schedule reports plus "CBT held 3-25 Aug" aggregator titles; no last-day analysis found |
| RRB ALP 2025 | 2025 | 1 | confirmed | RRB Secunderabad/Bhopal notices, Adda247 | a later corrigendum reportedly says "published on 12-04-2025" (application start) |
| RRB Technician 2025 | 2025 | 1 | corrected | RRB Bhopal corrected-CEN notice, Careerpower |  |
| NABARD Grade A 2024 | 2024 | 1 | confirmed | Oliveboard, PracticeMock |  |
| UPSC IFoS 2024 | 2024 | 2 | confirmed | Scroll.in, Careers360 | notification date quotes are for the joint CSE/IFoS release |
| IBPS RRB Office Assistant 2024 | 2024 | 2 | confirmed | Oliveboard, Careers360 | notification = detailed advertisement 7 Jun 2024 (short notice 5/6 Jun) |
| IBPS RRB Officer 2024 | 2024 | 3 | confirmed | Oliveboard, Careers360 | notification = detailed advertisement 7 Jun 2024 (short notice 5/6 Jun) |
| RRB Group D 2024 | 2024 | 1 | confirmed | RRB Kolkata CEN 08/2024 page, Free Press Journal | Testbook/Prepp/LatestLY say 21 Jan 2025 = indicative notice; CBT end from Shiksha + Adda247 revised schedule |
| RRB ALP 2024 | 2024 | 1 | confirmed | Testbook, RRB Secunderabad notice | CBAT re-exam for affected candidates on 31 Aug 2025 is not stored |
| RRB JE 2024 | 2024 | 1 | confirmed | RRB Kolkata CEN 03/2024 page, Physics Wallah |  |
| UPSC CDS 2023 (II) | 2023 | 1 | confirmed | UPSC exam page, Careers360 |  |
| UPSC CDS 2023 (I) | 2023 | 1 | confirmed | UPSC exam page, Testbook | exam date second source: Adda247 analysis of 16 Apr 2023 |
| UPSC NDA & NA 2023 (II) | 2023 | 1 | confirmed | UPSC exam page, Careers360 |  |
| UPSC NDA & NA 2023 (I) | 2023 | 1 | confirmed | UPSC exam page, Scroll.in |  |
| UPSC CAPF AC 2023 | 2023 | 1 | confirmed | UPSC exam page, Scroll.in | one Physics Wallah table lists 7 Aug 2023 (outlier) |
| UPSC IFoS 2023 | 2023 | 2 | confirmed | Scroll.in, Careers360 |  |
| IBPS Clerk 2023 | 2023 | 2 | confirmed | Bankersadda, Oliveboard | notification = detailed advertisement 1 Jul 2023 (Careers360, PracticeMock); short notice 27 Jun 2023 |
| IBPS RRB Office Assistant 2023 | 2023 | 1 | confirmed | BYJU'S, PracticeMock | notification = detailed advertisement 1 Jun 2023 (BYJU'S, FreeJobAlert, PDF dated 01.06.2023); short notice 31 May 2023 (Careers360, India TV) |
| IBPS RRB Officer 2023 | 2023 | 2 | confirmed | Careers360, PracticeMock | notification = detailed advertisement 1 Jun 2023 (BYJU'S, FreeJobAlert); short notice 31 May 2023 |
| UPSC CSE 2022 | 2022 | 3 | confirmed | Scroll.in, Careers360 | interview end 18 May 2023 from Free Press Journal + PW OnlyIAS |
| UPSC CDS 2022 (II) | 2022 | 1 | confirmed | UPSC exam page, Scroll.in |  |
| UPSC CDS 2022 (I) | 2022 | 1 | confirmed | UPSC exam page, Careers360 |  |
| UPSC NDA & NA 2022 (II) | 2022 | 1 | confirmed | UPSC exam page, Scroll.in |  |
| UPSC NDA & NA 2022 (I) | 2022 | 1 | confirmed | UPSC exam page, Careers360 |  |
| UPSC CAPF AC 2022 | 2022 | 1 | confirmed | UPSC exam page, Careers360 |  |
| UPSC IFoS 2022 | 2022 | 2 | confirmed | Scroll.in, PIB |  |
| IBPS Clerk 2022 | 2022 | 2 | corrected | Careers360, Bankersadda |  |
| UPSC CDS 2021 (II) | 2021 | 1 | confirmed | UPSC exam page, The Quint |  |
| UPSC CDS 2021 (I) | 2021 | 1 | confirmed | UPSC exam page, Republic World | exam date second source is GConnect (employee-news site) |
| UPSC NDA & NA 2021 (II) | 2021 | 1 | confirmed | UPSC notices, Amar Ujala |  |
| UPSC NDA & NA 2021 (I) | 2021 | 1 | confirmed | UPSC exam page, Careers360 |  |
| UPSC CAPF AC 2021 | 2021 | 1 | confirmed | UPSC exam page, Careers360 |  |
| UPSC IFoS 2021 | 2021 | 2 | confirmed | Scroll.in, Careers360 | pre-exam calendars showed Mains ending 8 Mar 2022; result notes give 6 Mar |
| IBPS Clerk 2021 | 2021 | 2 | confirmed | Bankersadda, BYJU'S Exam Prep | notification 6 Oct 2021 is the re-issued advertisement; the original CRP Clerks-XI notice was 11 Jul 2021 |
| IBPS RRB Office Assistant 2021 | 2021 | 2 | confirmed | Careers360, Testbook |  |
| IBPS RRB Officer 2021 | 2021 | 2 | confirmed | Careers360, BYJU'S Exam Prep |  |
| UPSC CSE 2020 | 2020 | 3 | corrected | PIB, Careers360 |  |
| UPSC CDS 2020 (II) | 2020 | 1 | confirmed | UPSC exam page, Careers360 | exam date second source is Defence Direct Education (coaching site) |
| UPSC CDS 2020 (I) | 2020 | 1 | confirmed | UPSC exam page, Careers360 |  |
| UPSC NDA & NA 2020 (II) | 2020 | 1 | confirmed | UPSC result notice, Careers360 |  |
| UPSC NDA & NA 2020 (I) | 2020 | 1 | confirmed | UPSC result notice, Careers360 |  |
| UPSC CAPF AC 2020 | 2020 | 1 | confirmed | UPSC exam page, Scroll.in |  |
| UPSC IFoS 2020 | 2020 | 2 | confirmed | Scroll.in, PIB |  |
| IBPS Clerk 2020 | 2020 | 2 | confirmed | Testbook, Bankersadda | last prelims day (13 Dec 2020) rests on a schedule-level Bankersadda page + Examgyani; notification second source (India TV) is a paraphrase |
| IBPS RRB Officer 2020 | 2020 | 2 | corrected | Careers360, Testbook | single-exam second source: AffairsCloud title |

## Weakest confirmations (worth a second look before verify)

- RRB Group D 2025 — CBT end 2026-08-25: schedule reports only for the last day.
- IBPS Clerk 2020 — Prelims end 2020-12-13: schedule-level second source.
- RRB JE 2026 — notification 2026-08-13: two coaching portals, no official stamp seen.
- RRB ALP 2025 — notification 2025-04-11 vs a corrigendum wording of 12-04-2025.
- IBPS RRB 2023 and 2024 cycles — detailed-advertisement date confirmed, but the short notice was earlier (31 May 2023; 5/6 Jun 2024).
- UPSC ESE 2020 notification/prelims second source was MADE EASY (coaching); cycle is excluded anyway.
