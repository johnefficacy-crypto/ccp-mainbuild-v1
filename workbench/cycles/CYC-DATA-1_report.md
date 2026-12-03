# CYC-DATA-1 — official exam-cycle dates, 2020–2026

Compiled 2026-12-02/03. Companion to `workbench/cycles/CYC-DATA-1_cycles.csv`. Status values are as of 2026-12-02.

## Summary

- **187 cycle rows** across **27 exams** (27 distinct exam slugs exist in `existing_cycles.csv`).
- Date completeness: **111 full** (all five dates), **75 partial**, **1 not found** (cycle confirmed, no dates read).
- **66 rows are marked `NON-OFFICIAL:`** in `source_note` (official source unreachable or no longer hosted; permitted by John mid-run). 12 of them carry a non-official `source_url`; the rest cite the official document the extract quoted.
- Existing cycle ids reused: 21 rows. Planner flag set on 10 rows.
- Sources that could not be reached: `www.nabard.org` and `www.rrbcdg.gov.in` (connection reset by the site), `sbi.bank.in` and other RRB regional hosts (not on the network allowlist), archive.org and pib.gov.in.

## Validation

- V1 source_url present on every row: pass. On an official domain: 175 of 187; the 12 exceptions are listed under "Non-official source URLs".
- V2 date order (notification ≤ application start ≤ application end ≤ exam start ≤ exam end, over the dates present): pass.
- V3 no duplicate (exam_slug, cycle_name): pass.
- V4 coverage counts above are computed from the CSV by the same script that wrote it.

## Coverage grid

One cell per exam × year. `—` = no row (no cycle named for that year was found, or none was notified). Twice-yearly exams show one entry per cycle.

| Exam | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| `rbi-grade-b` | — | full | full | full | full | full | full |
| `sebi-grade-a` | full | — | full | — | full | full | — |
| `pfrda-grade-a` | full | partial | partial | — | — | full | full |
| `ifsca-grade-a` | — | — | — | full | full | full | — |
| `upsc-cse` | partial | partial | partial | partial | partial | partial | full |
| `national-nabard-grade-a` | partial | not found | partial | full | partial | partial | — |
| `national-upsc-combined-defence-services-cds` | partial + partial | partial + partial | partial + partial | partial + partial | partial + partial | full + full | full + full |
| `national-upsc-national-defence-academy-naval-academy-nda-na` | partial + partial | partial + partial | partial + partial | partial + partial | partial + partial | full + full | full + full |
| `national-upsc-capf-assistant-commandant` | partial | partial | partial | partial | partial | full | full |
| `national-upsc-engineering-services` | partial | full | partial | partial | partial | partial | full |
| `national-upsc-indian-forest-service` | partial | partial | full | partial | partial | full | full |
| `national-ssc-combined-graduate-level-cgl` | full | full | full | full | full | full | partial |
| `national-ssc-combined-higher-secondary-level-chsl` | full | full | full | full | full | full | partial |
| `national-ssc-cpo-delhi-police-capf-sub-inspector` | full | — | full | full | full | full | partial |
| `national-ssc-gd-constable` | — | full | full | — | full | full | full |
| `national-ssc-multi-tasking-staff-mts-havaldar` | full | full | full | full | full | full | — |
| `national-ibps-clerk` | full | full | full | full | full | full | full |
| `national-ibps-rrb-office-assistant` | partial | full | full | partial | full | full | full |
| `national-ibps-rrb-officer-scale-i-ii-iii` | partial | partial | partial | partial | full | full | full |
| `national-sbi-clerk-junior-associate` | — | partial | partial | partial | partial | full | partial |
| `national-rbi-assistant` | — | full | — | full | — | full | — |
| `national-lic-aao-ado` | partial | — | — | full | — | full | — |
| `national-rrb-group-d-level-1` | — | — | — | — | full | full | — |
| `national-rrb-je-alp-technician` | — | — | — | — | partial + full + full | full + partial + full | partial + partial + full |
| `national-ugc-net` | full | full | full + full | full + full | full + full | full + full | full + full |
| `national-csir-ugc-net` | full | full | partial | full + partial | full + full | full + full | full + full |
| `national-ctet-central-teacher-eligibility-test` | — | partial + partial | partial | partial | partial + partial + partial | — | full + partial |

## Blank fields

`cycle_id` is blank on every row that has no existing cycle; `session` is blank for annual exams. Date blanks:

| Cycle | Blank fields | Reason |
|---|---|---|
| PFRDA Grade A 2022 | application_start, application_end | Not stated in the official document read |
| PFRDA Grade A 2021 | application_start, application_end | Not stated in the official document read |
| upsc-cse-2025 | application_start | Not stated in the official document read |
| upsc-cse-2024 | application_start, exam_end | Not stated in the official document read |
| UPSC CSE 2023 | exam_end | Official source not found; no reliable value read |
| UPSC CSE 2022 | application_start, application_end, exam_start | Not stated in the official document read |
| UPSC CSE 2021 | application_start, application_end | Not stated in the official document read |
| UPSC CSE 2020 | application_start, application_end | Not stated in the official document read |
| NABARD Grade A 2025 | notification_date | Official source not found; no reliable value read |
| NABARD Grade A 2024 | notification_date, exam_end | Official source not found; no reliable value read |
| NABARD Grade A 2022 | notification_date, exam_start, exam_end | Official source not found; no reliable value read |
| NABARD Grade A 2021 | notification_date, application_start, application_end, exam_start, exam_end | Official source not found; no reliable value read |
| NABARD Grade A 2020 | notification_date, application_start, application_end, exam_end | Official source not found; no reliable value read |
| UPSC CDS 2024 (II) | application_start | Not stated in the official document read |
| UPSC CDS 2024 (I) | application_start | Not stated in the official document read |
| UPSC CDS 2023 (II) | application_start | Official source not found; no reliable value read |
| UPSC CDS 2023 (I) | application_start | Official source not found; no reliable value read |
| UPSC CDS 2022 (II) | application_start | Official source not found; no reliable value read |
| UPSC CDS 2022 (I) | application_start | Official source not found; no reliable value read |
| UPSC CDS 2021 (II) | application_start | Official source not found; no reliable value read |
| UPSC CDS 2021 (I) | application_start | Official source not found; no reliable value read |
| UPSC CDS 2020 (II) | application_start | Official source not found; no reliable value read |
| UPSC CDS 2020 (I) | application_start | Official source not found; no reliable value read |
| UPSC NDA & NA 2024 (II) | application_start | Not stated in the official document read |
| UPSC NDA & NA 2024 (I) | application_start | Not stated in the official document read |
| UPSC NDA & NA 2023 (II) | application_start | Official source not found; no reliable value read |
| UPSC NDA & NA 2023 (I) | application_start | Official source not found; no reliable value read |
| UPSC NDA & NA 2022 (II) | application_start | Official source not found; no reliable value read |
| UPSC NDA & NA 2022 (I) | application_start | Official source not found; no reliable value read |
| UPSC NDA & NA 2021 (II) | application_start | Official source not found; no reliable value read |
| UPSC NDA & NA 2021 (I) | application_start | Official source not found; no reliable value read |
| UPSC NDA & NA 2020 (II) | application_start | Official source not found; no reliable value read |
| UPSC NDA & NA 2020 (I) | application_start | Official source not found; no reliable value read |
| UPSC CAPF AC 2024 | application_start | Not stated in the official document read |
| UPSC CAPF AC 2023 | application_start | Official source not found; no reliable value read |
| UPSC CAPF AC 2022 | application_start | Official source not found; no reliable value read |
| UPSC CAPF AC 2021 | application_start | Official source not found; no reliable value read |
| UPSC CAPF AC 2020 | application_start | Official source not found; no reliable value read |
| UPSC ESE 2025 | application_start | Not stated in the official document read |
| UPSC ESE 2024 | application_start | Not stated in the official document read |
| UPSC ESE 2023 | application_start | Official source not found; no reliable value read |
| UPSC ESE 2022 | application_start | Official source not found; no reliable value read |
| UPSC ESE 2020 | application_start | Official source not found; no reliable value read |
| UPSC IFoS 2024 | application_start | Official source not found; no reliable value read |
| UPSC IFoS 2023 | application_start | Official source not found; no reliable value read |
| UPSC IFoS 2021 | application_start | Official source not found; no reliable value read |
| UPSC IFoS 2020 | application_start | Official source not found; no reliable value read |
| SSC CGL 2026 | exam_end | Final written stage not yet scheduled |
| SSC CHSL 2026 | exam_end | Final written stage not yet scheduled |
| SSC CPO 2026 | exam_end | Final written stage not yet scheduled |
| IBPS RRB Office Assistant 2023 | exam_start | Official source not found; no reliable value read |
| IBPS RRB Office Assistant 2020 | exam_start, exam_end | Not stated in the official document read |
| IBPS RRB Officer 2023 | exam_start | Official source not found; no reliable value read |
| IBPS RRB Officer 2022 | exam_start | Official source not found; no reliable value read |
| IBPS RRB Officer 2021 | exam_start | Official source not found; no reliable value read |
| IBPS RRB Officer 2020 | exam_start | Official source not found; no reliable value read |
| SBI Clerk 2026 | notification_date, exam_start, exam_end | Sources conflict or dates not yet announced; see source_note |
| SBI Clerk 2024 | notification_date | Official source not found; no reliable value read |
| SBI Clerk 2023 | notification_date | Official source not found; no reliable value read |
| SBI Clerk 2022 | notification_date | Official source not found; no reliable value read |
| SBI Clerk 2021 | notification_date | Official source not found; no reliable value read |
| LIC AAO/ADO 2020 | application_start | Official source not found; no reliable value read |
| RRB ALP 2026 | exam_end | Final written stage not yet scheduled |
| RRB JE 2026 | exam_end | Final written stage not yet scheduled |
| RRB JE 2025 | notification_date | Official source not found; no reliable value read |
| RRB ALP 2024 | notification_date | Official source not found; no reliable value read |
| CSIR UGC NET December 2022 - June 2023 (merged) | notification_date | Not stated in the official document read |
| CSIR UGC NET 2022 (I) | notification_date, application_start | Not stated in the official document read |
| CTET 2026 (I) | notification_date | Not stated in the official document read |
| CTET 2024 (III) | notification_date | Not stated in the official document read |
| CTET 2024 (II) | notification_date | Not stated in the official document read |
| CTET 2024 (I) | notification_date | Not stated in the official document read |
| CTET 2023 (II) | notification_date, exam_start, exam_end | Not stated in the official document read |
| CTET 2022 (II) | notification_date | Not stated in the official document read |
| CTET 2021 (II) | notification_date, exam_end | Not stated in the official document read |
| CTET 2021 (I) | notification_date | Not stated in the official document read |

## Non-official source URLs

- UPSC CSE 2023: https://news.careers360.com/cse-2023-notification-released-at-upsc-gov-in-fill-upsc-form-february-21
- NABARD Grade A 2023: https://scroll.in/announcements/1056442/nabard-assistant-manager-2023-registration-deadline-today-apply-now-for-150-posts
- NABARD Grade A 2022: https://www.india.com/education/sarkari-naukri-bharti-nabard-grade-a-recruitment-2022-register-for-170-assistant-manager-posts-check-nabard-notification-eligibility-application-salary-at-nabard-org-government-banking-jobs-5522759/
- NABARD Grade A 2021: https://byjus.com/bank-exam/nabard-grade-a-notification
- NABARD Grade A 2020: https://competition.careers360.com/articles/nabard-grade-a-notification
- SBI Clerk 2026: https://news.careers360.com/sbi-clerk-notification-2026-out-registration-begins-sbi-banks-in-7680-junior-associate-vacancy-salary-exam-date-application-link
- SBI Clerk 2025: https://scroll.in/announcements/1085282/sbi-clerk-registration-2025-begins-today-for-6589-posts-heres-direct-to-apply
- SBI Clerk 2024: https://news.careers360.com/sbi-clerk-notification-2024-out-for-13735-ja-vacancies-registration-begins-tomorrow-sbi-co-in
- SBI Clerk 2023: https://scroll.in/announcements/1060290/scroll_in
- SBI Clerk 2022: https://www.bankersadda.com/sbi-clerk-notification-2022
- SBI Clerk 2021: https://news.careers360.com/sbi-clerk-application-form-2021-released-check-important-dates
- LIC AAO/ADO 2020: https://scroll.in/announcements/1008180/scroll_in

## Rows needing John's attention

### A. Provenance — do not import these as verified without a spot-check
1. **Every row whose `source_note` starts with `NON-OFFICIAL:`** (count in the summary above). The official document was unreachable or no longer hosted, so dates were read from search-result extracts or third-party pages, as permitted mid-run. Filter on that prefix before import.
2. **All RRB rows.** `www.rrbcdg.gov.in` reset every connection from the research container. Dates come from search extracts (many quoting official RRB PDFs, some news/coaching only). Third-party only: every RRB Technician 2026 date; RRB JE 2024 notification and application dates.
3. **All SBI Clerk rows.** SBI's careers pages now live on `sbi.bank.in`, which was not reachable. Six rows rest on search summaries. SBI Clerk 2026 exam dates conflict across sources (prelims 26/27 Sep ± 3 Oct; main 23 Nov vs 26–27 Nov 2026) and are left blank.
4. **All NABARD Grade A rows and UPSC CSE 2023.** `www.nabard.org` reset every connection; these are search-extract level.
5. **UPSC family 2020–2023** (CDS, NDA & NA, CAPF AC, ESE, IFoS). upsc.gov.in no longer hosts pre-2024 notices; notification and last dates came from search summaries of the retired pages. Held dates for ESE, IFoS, NDA 2020, NDA/CDS II 2021 and CAPF 2022 were read directly from UPSC Annual Reports.
6. **IBPS 2024–2026 prelim days** come from the IBPS tentative calendars, not a "held on" notice. The 2025-26 calendar was revised on 16.06.2025; the revised one is used.

### B. Existing live rows that this CSV contradicts
7. **UPSC CSE 2026** — the live row carries the calendar's planned dates (notification 2026-01-14, last date 2026-02-03), status `active`, planner on. Read here: notice dated 04.02.2026; last date 24.02.2026 in the notice but 27.02.2026 on the official exam page (no extension PDF found); mains ended 30.08.2026, so status `completed`.
8. **UPSC CSE 2025** — live row has exam_end 2025-05-25 (prelims day) and application_end 2025-02-11; under R3 these are 2025-08-31 and 2025-02-21 (twice extended).
9. **UPSC CSE 2024** — live row has application_end 2024-03-05 and status `closed`; revised calendar says 06.03.2024 and the cycle is finished. Mains end date not read.
10. **SSC CGL 2024** — live row has exam_end 2025-03-12, which is the final-result write-up date. Tier-II was held 18, 19, 20 Jan 2025 with a DEST re-exam on 31 Jan 2025; CSV carries 2025-01-31.
11. **Stale statuses**: rbi-grade-b 2026 (`expected`), sebi-grade-a 2025 (`closed`), pfrda-grade-a 2026 (`open`) are all `completed` here.

### C. Conflicting dates across official documents
12. **UPSC CSE 2022 exam_start left blank.** The 74th Annual Report prints "May 28, 2022" (a Saturday); one non-official source says 5 June 2022.
13. **UPSC Annual Report slips**: 72nd AR prints CSE prelims 2021 as 04.10.2021, 73rd AR says 10.10.2021 twice (used). 72nd AR gives Mains 2020 as 7–17 Jan 2021; only the end date is used.
14. **SSC CHSL 2026 exam_start**: notice of 01.10.2026 says Tier-I from 30.11.2026; city notice of 23.11.2026 says 03.12.2026 (used).
15. **UGC NET June 2026**: official notices conflict on the main-exam end (30 June vs 05 July); three subjects were re-examined 9–10 Sep 2026, so exam_end is 2026-09-10.
16. **UGC NET Dec 2021/June 2022 (merged)**: exam_end 2022-10-14, but the result notice says "upto 22 October".
17. **IBPS RRB 2022 mains**: tentative calendar and post-exam reports give Office Assistant and Officer Scale I main dates the other way round (24 Sep vs 1 Oct 2022); post-exam reports used.
18. **IBPS Clerk 2020 exam_end**: official 24.01.2021 vs reported actual 28.02.2021 (used). **IBPS RRB OA 2021 exam_end**: 17 Oct 2021 (revised) vs calendar 3 Oct 2021.
19. **RRB JE 2025 notification_date left blank** (28.10 vs 30.10.2025). **RRB Group D 2025 exam_end**: 25 Aug 2026 used; pre-revision articles say 21 Aug.
20. **LIC AAO 2025 prelims**: notification says 03.10.2025; result titles say held 03.10.2025 and 07.10.2025.
21. **IFSCA 2024** advertisement body has a stray "16.03.2024 to 07.04.2024"; the Important Dates table (start 28.03.2024) and corrigenda were followed.

### D. Cancelled, re-held, postponed
22. **UGC NET June 2024** — cancelled and re-conducted; row uses 21 Aug–05 Sep 2024. The cancellation order itself was not read.
23. **CTET** — the 22nd edition (CTET Sept 2026) moved from 06.09.2026 to 12–13.12.2026 and applications were re-opened 25.08–01.09.2026 (application_end uses the re-opened window). CTET Feb 2026: the public notice dated 24.02.2026 moved Paper-II for two centres in Vaishali, Bihar to 01.03.2026; exam_end uses that re-exam date (main sitting ended 08.02.2026). CTET December 2021 exam_end is blank (bulletin schedule ends 13.01.2022; actual last day not confirmed).
24. **CSIR UGC NET June 2025** — notified for 26–28 July, held 28 July only.
25. **SSC COVID-era and platform reschedules** (actual dates used): CGL 2020 Tier-I, CHSL 2020 Tier-I, MTS 2020 Paper-I, CPO 2020 Papers I and II; CGL 2025 Tier-I (13–30 Aug → 12–26 Sep 2025, re-exam 14.10.2025); CHSL 2025 Tier-I; MTS 2025 (→ 4–20 Feb 2026); GD 2026 (→ 27.04–30.05.2026). **SSC CPO 2026**: one Paper-I shift of 26.11.2026 cancelled, re-exam 02.12.2026.
26. **Scheduled but not confirmed held**: SSC CPO 2025 exam_end 2026-11-28; SSC CHSL 2021 exam_end 2022-09-18; SSC MTS 2020 exam_end 2022-05-08; SSC CGL 2025 exam_end 2026-01-19; SEBI 2022/2024/2025 exam dates; PFRDA 2020 exam date; PFRDA 2026 Phase II (20.11.2026); RBI Assistant 2025 exam_end 2026-06-07; RRB Technician 2025.
27. **COVID cycles without official held-date confirmation**: CDS II 2020, CDS I 2021, CAPF 2020, CAPF 2021. NDA I 2020 was held together with NDA II on 06.09.2020.
28. **Re-opened application windows used as application_end**: IBPS Clerk 2020 (06.11.2020; original 23.09.2020), IBPS RRB 2020 (09.11.2020; original 21.07.2020), RRB Technician 2024 (16.10.2024; original 08.04.2024), ESE 2025 (22.11.2024), SEBI 2020 (31.10.2020). **IBPS Clerk 2021** was launched twice; notification_date is the 06.10.2021 re-issue.

### E. Modelling decisions to confirm before import
29. **`national-rrb-je-alp-technician` has several cycles per year** (one row per Centralised Employment Notice: "RRB ALP 2024", "RRB Technician 2024", "RRB JE 2024", …). (exam_slug, cycle_name) is unique, but (exam_slug, year) is not.
30. **CTET 2024 has three cycles** (January, July, December); December 2024 is filed as session `III`, outside the I/II vocabulary.
31. **Merged NTA cycles are one row filed under the later cycle**: UGC NET 2021 (I) = Dec 2020 + June 2021; UGC NET 2022 (I) = Dec 2021 + June 2022; CSIR UGC NET 2023 (I) = Dec 2022 + June 2023. No CSIR Dec 2020 or Dec 2021 cycle was found.
32. **Status for cycles between stages** is `active` (e.g. SSC CGL 2026, SSC CPO 2026, IBPS Clerk 2026, IBPS RRB Officer 2026, RRB ALP/JE 2026). Change to `closed` if the importer expects that.
33. **exam_end spans the main cadre only** for RBI Grade B (DEPR/DSIM Phase II falls later, e.g. 2023: 2 Sep vs 30 Jul) and SEBI Grade A (IT Paper 2 falls later). SSC CGL 2020/2021 exam_end is the last Tier-II day, not the Tier-III descriptive paper (2022-02-06 / 2022-08-21). SSC CHSL 2023 exam_end is 02.11.2023, though the final result also mentions a 10.01.2024 sitting. SBI Clerk 2023 exam_end is 2024-03-04, though a further main sitting on 09.06.2024 is mentioned.
34. **Year conventions**: SBI Clerk uses the advertisement year, so the popular "SBI Clerk 2020" (advertised 2019) has no row. RBI Assistant "2021" and "Panel Year 2025" were examined in the following calendar year. PFRDA 2020 is a new row. SEBI 2023 (Legal only) and IFSCA 2020/2021 lateral intakes have no rows. RRB Group D RRC-01/2019 (exam held 2022) is excluded as year 2019.
35. **Planner flag (R6)**: RRB ALP 2026 was chosen over RRB JE 2026 arbitrarily for the shared slug. CDS I 2027, NDA I 2027 (notified 02.12.2026) and ESE 2027 (prelims 31.01.2027) are the real upcoming UPSC cycles but are outside 2020–2026, so no UPSC-family row has the flag.
36. **`reviewer_status` is `draft` on every row**; the importer is expected to promote after review.
37. **Scope and contract gaps**: `existing_cycles.csv` lists 27 distinct exams, not 30 — the three missing slugs could not be identified and have no rows. The CYC-1 contract (L1 header, L3 domain list, allowed status set) is not in the repository; the header is the `existing_cycles.csv` header plus `session` and `source_note`, and statuses are limited to values already present in that file.

## Source URLs

**`rbi-grade-b`**
- https://www.rbi.org.in/Scripts/bs_viewcontent.aspx?Id=3944
- https://www.rbi.org.in/Scripts/bs_viewcontent.aspx?Id=4106
- https://www.rbi.org.in/Scripts/bs_viewcontent.aspx?Id=4259
- https://www.rbi.org.in/Scripts/bs_viewcontent.aspx?Id=4470
- https://www.rbi.org.in/Scripts/bs_viewcontent.aspx?Id=4713
- https://www.rbi.org.in/Scripts/bs_viewcontent.aspx?Id=4997

**`sebi-grade-a`**
- https://www.sebi.gov.in/sebi_data/careerfiles/jan-2022/1641377325976.pdf
- https://www.sebi.gov.in/sebi_data/careerfiles/jun-2024/1718044637098.pdf
- https://www.sebi.gov.in/sebi_data/careerfiles/mar-2020/1583542370537.pdf
- https://www.sebi.gov.in/sebi_data/careerfiles/oct-2025/1761782417659.pdf

**`pfrda-grade-a`**
- https://www.pfrda.org.in/documents/33652/212847/Final+Advertisement+2025-+Assistant+Manager-PFRDA3137a17e-8a15-46ba-b2cc-6eef0c08981b.pdf
- https://www.pfrda.org.in/documents/33652/212847/Recruitment+of+Officer+Grade+A+%28Assistant+Manager%29+in+PFRDA+2020+-+Notification.pdf
- https://www.pfrda.org.in/documents/33652/212847/Recruitment+of+Officer+Grade+A+%28Assistant+Manager%29-2026.pdf
- https://www.pfrda.org.in/documents/33652/877886/PFRDA-Grade-A-2021-Phase-1-Result.pdf
- https://www.pfrda.org.in/documents/33652/877886/PFRDA-Grade-A-2022-Phase-1-Result.pdf

**`ifsca-grade-a`**
- https://ifsca.gov.in/CommonDirect/DownloadFile?id=21626bde60601ef44a0ed02201c1f945&fileName=IFSCA_RECRUITMENT_EXERCISE___RECRUITMENT_OF_OFFICER_GRADE_A__ASSISTANT_MANAGER___2025_20250910_1027.pdf
- https://ifsca.gov.in/CommonDirect/DownloadFile?id=6b779629d8b45e05fb13e830ae7ea28d&fileName=ifsca-advertisement-10022023-final13022023104201.pdf
- https://ifsca.gov.in/CommonDirect/DownloadFile?id=6b779629d8b45e05fb13e830ae7f7ed0&fileName=vacancy-notification-for-recruitment-of-assistant-manager-officer-grade-a-in-ifsca-202428032024113404.pdf

**`upsc-cse`**
- https://news.careers360.com/cse-2023-notification-released-at-upsc-gov-in-fill-upsc-form-february-21
- https://www.upsc.gov.in/uploads/2024/03/RevCalendarExamRT-year-2024-engl-190424.pdf
- https://www.upsc.gov.in/uploads/2026/05/Civil-Services-Preliminary-Examination-2025-Notice-E.pdf
- https://www.upsc.gov.in/uploads/2026/05/Civil-Services-Preliminary-Examination-2026-Notice-E.pdf
- https://www.upsc.gov.in/uploads/2026/06/72nd-Annual-Report.pdf
- https://www.upsc.gov.in/uploads/2026/06/73rd-Annual-Report.pdf
- https://www.upsc.gov.in/uploads/2026/06/74th-Annual-Report.pdf

**`national-nabard-grade-a`**
- https://byjus.com/bank-exam/nabard-grade-a-notification
- https://competition.careers360.com/articles/nabard-grade-a-notification
- https://scroll.in/announcements/1056442/nabard-assistant-manager-2023-registration-deadline-today-apply-now-for-150-posts
- https://www.india.com/education/sarkari-naukri-bharti-nabard-grade-a-recruitment-2022-register-for-170-assistant-manager-posts-check-nabard-notification-eligibility-application-salary-at-nabard-org-government-banking-jobs-5522759/
- https://www.nabard.org/auth/writereaddata/CareerNotices/0512255230Final Advertisement Grade A (RDBS, Legal, P&SS) 2025 (1).pdf
- https://www.nabard.org/auth/writereaddata/CareerNotices/2707240233final-advertisement-grade-a-rdbs-rajbhasha-2024.pdf

**`national-upsc-combined-defence-services-cds`**
- https://upsc.gov.in/examinations/Combined%20Defence%20Services%20Examination%20(I),%202020
- https://upsc.gov.in/examinations/Combined%20Defence%20Services%20Examination%20(I),%202021
- https://upsc.gov.in/examinations/Combined%20Defence%20Services%20Examination%20(I),%202022
- https://upsc.gov.in/examinations/Combined%20Defence%20Services%20Examination%20(I),%202023
- https://upsc.gov.in/examinations/Combined%20Defence%20Services%20Examination%20(II),%202020
- https://upsc.gov.in/examinations/Combined%20Defence%20Services%20Examination%20(II),%202022
- https://upsc.gov.in/examinations/Combined%20Defence%20Services%20Examination%20(II),%202023
- https://www.upsc.gov.in/uploads/2024/03/RevCalendarExamRT-year-2024-engl-190424.pdf
- https://www.upsc.gov.in/uploads/2026/05/Combined-Defence-Services-Examination-I-2026-Notice-E.pdf
- https://www.upsc.gov.in/uploads/2026/05/Combined-Defence-Services-Examination-II-2025-Notice-E.pdf
- https://www.upsc.gov.in/uploads/2026/05/Notifi-CDSE-I-2025-Engl-11122024F.pdf
- https://www.upsc.gov.in/uploads/2026/06/72nd-Annual-Report.pdf
- https://www.upsc.gov.in/uploads/2026/06/Notif-CDS-II-2026-Engl-200526-1.pdf

**`national-upsc-national-defence-academy-naval-academy-nda-na`**
- https://upsc.gov.in/examinations/National%20Defence%20Academy%20and%20Naval%20Academy%20Examination%20(I),%202021
- https://upsc.gov.in/examinations/National%20Defence%20Academy%20and%20Naval%20Academy%20Examination%20(I),%202022
- https://upsc.gov.in/examinations/National%20Defence%20Academy%20and%20Naval%20Academy%20Examination%20(I),%202023
- https://upsc.gov.in/examinations/National%20Defence%20Academy%20and%20Naval%20Academy%20Examination%20(II),%202022
- https://upsc.gov.in/examinations/National%20Defence%20Academy%20and%20Naval%20Academy%20Examination%20(II),%202023
- https://www.upsc.gov.in/uploads/2024/03/RevCalendarExamRT-year-2024-engl-190424.pdf
- https://www.upsc.gov.in/uploads/2026/05/National-Defence-Academy-and-Naval-Academy-Examination-I-2026-Notice-E.pdf
- https://www.upsc.gov.in/uploads/2026/05/National-Defence-Academy-and-Naval-Academy-Examination-II-2025-Notice-E.pdf
- https://www.upsc.gov.in/uploads/2026/06/71st-Annual-Report.pdf
- https://www.upsc.gov.in/uploads/2026/06/72nd-Annual-Report.pdf
- https://www.upsc.gov.in/uploads/2026/06/Notif-NDA-II-2026-Engl-200526-1.pdf
- https://www.upsc.gov.in/uploads/2026/07/Notific-NDA-NA-I-2025-Engl-11122024F-1.pdf

**`national-upsc-capf-assistant-commandant`**
- https://upsc.gov.in/examinations/Central%20Armed%20Police%20Forces%20(ACs)%20Examination,%202020
- https://upsc.gov.in/examinations/Central%20Armed%20Police%20Forces%20(ACs)%20Examination,%202021
- https://upsc.gov.in/examinations/Central%20Armed%20Police%20Forces%20(ACs)%20Examination,%202023
- https://www.upsc.gov.in/uploads/2024/03/RevCalendarExamRT-year-2024-engl-190424.pdf
- https://www.upsc.gov.in/uploads/2026/05/Central-Armed-Police-Forces-ACs-Examination-2025-Notice-E.pdf
- https://www.upsc.gov.in/uploads/2026/05/Central-Armed-Police-Forces-ACs-Examination-2026-Notice-E.pdf
- https://www.upsc.gov.in/uploads/2026/06/73rd-Annual-Report.pdf

**`national-upsc-engineering-services`**
- https://www.upsc.gov.in/uploads/2024/03/RevCalendarExamRT-year-2024-engl-190424.pdf
- https://www.upsc.gov.in/uploads/2026/05/Engineering-Services-Preliminary-Examination-2026-Notice-E.pdf
- https://www.upsc.gov.in/uploads/2026/06/72nd-Annual-Report.pdf
- https://www.upsc.gov.in/uploads/2026/06/73rd-Annual-Report.pdf
- https://www.upsc.gov.in/uploads/2026/06/74th-Annual-Report.pdf
- https://www.upsc.gov.in/uploads/2026/10/RevisedIIICalendar2025-Engl-160126.pdf

**`national-upsc-indian-forest-service`**
- https://upsc.gov.in/examinations/Indian%20Forest%20Service%20(Preliminary)%20Examination,%202023%20through%20CS(P)%20Examination%202023
- https://www.upsc.gov.in/uploads/2024/03/RevCalendarExamRT-year-2024-engl-190424.pdf
- https://www.upsc.gov.in/uploads/2026/05/Indian-Forest-Service-Preliminary-Examination-2025-Notice-E.pdf
- https://www.upsc.gov.in/uploads/2026/05/Indian-Forest-Service-Preliminary-Examination-2026-through-CSP-Examination-2026-Notice-E.pdf
- https://www.upsc.gov.in/uploads/2026/06/72nd-Annual-Report.pdf
- https://www.upsc.gov.in/uploads/2026/06/73rd-Annual-Report.pdf
- https://www.upsc.gov.in/uploads/2026/06/74th-Annual-Report.pdf

**`national-ssc-combined-graduate-level-cgl`**
- https://ssc.gov.in/api/attachment/uploads/Archives/notice_CGLE_03042023.pdf
- https://ssc.gov.in/api/attachment/uploads/Archives/notice_CGLE_17092022.pdf
- https://ssc.gov.in/api/attachment/uploads/Archives/notice_CGLE_23122021.pdf
- https://ssc.gov.in/api/attachment/uploads/Archives/notice_CGLE_29122020.pdf
- https://ssc.gov.in/api/attachment/uploads/masterData/NoticeBoards/CGLE_2025%20Notice_Approved%20final_09062025.pdf
- https://ssc.gov.in/api/attachment/uploads/masterData/NoticeBoards/Notice_of_CGLE_2024_06_24.pdf
- https://ssc.gov.in/api/attachment/uploads/masterData/NoticeBoards/Notice_of_adv_cgl_2026.pdf

**`national-ssc-combined-higher-secondary-level-chsl`**
- https://ssc.gov.in/api/attachment/uploads/Archives/Notice_chsl_01022022.pdf
- https://ssc.gov.in/api/attachment/uploads/Archives/Notice_chsl_06112020.pdf
- https://ssc.gov.in/api/attachment/uploads/Archives/Notice_chsl_06122022.pdf
- https://ssc.gov.in/api/attachment/uploads/Archives/Notice_chsl_09052023.pdf
- https://ssc.gov.in/api/attachment/uploads/masterData/NoticeBoards/Notice%20of%20CHSLE%202024_05_04_24.pdf
- https://ssc.gov.in/api/attachment/uploads/masterData/NoticeBoards/Notice_of_adv_chsl_2025.pdf
- https://ssc.gov.in/api/attachment/uploads/masterData/NoticeBoards/Notice_of_adv_chsle_2026.pdf

**`national-ssc-cpo-delhi-police-capf-sub-inspector`**
- https://ssc.gov.in/api/attachment/uploads/Archives/notice_CPO-SI-2023_22072023.pdf
- https://ssc.gov.in/api/attachment/uploads/Archives/notice_SICPO_10082022.pdf
- https://ssc.gov.in/api/attachment/uploads/Archives/notice_SICPO_17062020.pdf
- https://ssc.gov.in/api/attachment/uploads/masterData/NoticeBoards/Notice_of_adv_capf_2025.pdf
- https://ssc.gov.in/api/attachment/uploads/masterData/NoticeBoards/Notice_of_adv_capf_2026.pdf
- https://ssc.gov.in/api/attachment/uploads/masterData/NoticeBoards/final%20notice%20cpo%202024%2004.03.2024.pdf

**`national-ssc-gd-constable`**
- https://ssc.gov.in/api/attachment/uploads/Archives/Notice_24112023.pdf
- https://ssc.gov.in/api/attachment/uploads/Archives/notice_ctgd_17072021.pdf
- https://ssc.gov.in/api/attachment/uploads/Archives/notice_ctgd_27102022.pdf
- https://ssc.gov.in/api/attachment/uploads/masterData/NoticeBoards/Notice_of_CTGD_2024_09_05.pdf
- https://ssc.gov.in/api/attachment/uploads/masterData/NoticeBoards/Notice_of_CTGD_2026.pdf

**`national-ssc-multi-tasking-staff-mts-havaldar`**
- https://ssc.gov.in/api/attachment/uploads/Archives/Final_Notice_MTS2023_30062023.pdf
- https://ssc.gov.in/api/attachment/uploads/Archives/notice_mts_05022021.pdf
- https://ssc.gov.in/api/attachment/uploads/Archives/notice_mts_18012023.pdf
- https://ssc.gov.in/api/attachment/uploads/Archives/notice_mts_22032022.pdf
- https://ssc.gov.in/api/attachment/uploads/masterData/NoticeBoards/NoticeOfMTSNT_20240627.pdf
- https://ssc.gov.in/api/attachment/uploads/masterData/NoticeBoards/Notice_of_adv_mts_2025.pdf

**`national-ibps-clerk`**
- https://www.ibps.in/wp-content/uploads/2024/01/CRP_CLERKS_XI_1232.pdf
- https://www.ibps.in/wp-content/uploads/2024/01/DetailedAdvtCRPClerkX29102020.pdf
- https://www.ibps.in/wp-content/uploads/2024/01/Final-Advt.-CRP-CLERKS-XII.pdf
- https://www.ibps.in/wp-content/uploads/CRP_Clerks_XIV_Final_Notification_28.6.24.pdf
- https://www.ibps.in/wp-content/uploads/DetailedNotification_CRP_CSA_XV_Final_for_Website_12.9.2025.pdf
- https://www.ibps.in/wp-content/uploads/Final-Notification_-CRP-CLERKS-XIII_updated_3.7.23.pdf
- https://www.ibps.in/wp-content/uploads/Notification_CRP_CSA_XVI-Final.pdf

**`national-ibps-rrb-office-assistant`**
- https://www.ibps.in/wp-content/uploads/2024/01/Advt-_CRP-RRB-XI_21.06.22.pdf
- https://www.ibps.in/wp-content/uploads/2024/01/Advt-_CRP-RRB-X_final_2206.pdf
- https://www.ibps.in/wp-content/uploads/2024/01/AdvtCRPRRBIX161020.pdf
- https://www.ibps.in/wp-content/uploads/2024/01/Final_ad_CRP-RRB-XII_updated_vacancies__20.6.23.pdf
- https://www.ibps.in/wp-content/uploads/CRP-RRBs-XIII_notification_26.6.24-1.pdf
- https://www.ibps.in/wp-content/uploads/CRP-RRBs-XIV_Final_AD_1.9.25.pdf
- https://www.ibps.in/wp-content/uploads/CRP-RRBs-XV-notification_Revised.pdf

**`national-ibps-rrb-officer-scale-i-ii-iii`**
- https://www.ibps.in/wp-content/uploads/2024/01/Advt-_CRP-RRB-XI_21.06.22.pdf
- https://www.ibps.in/wp-content/uploads/2024/01/Advt-_CRP-RRB-X_final_2206.pdf
- https://www.ibps.in/wp-content/uploads/2024/01/AdvtCRPRRBIX161020.pdf
- https://www.ibps.in/wp-content/uploads/2024/01/Final_ad_CRP-RRB-XII_updated_vacancies__20.6.23.pdf
- https://www.ibps.in/wp-content/uploads/CRP-RRBs-XIII_notification_26.6.24-1.pdf
- https://www.ibps.in/wp-content/uploads/CRP-RRBs-XIV_Final_AD_1.9.25.pdf
- https://www.ibps.in/wp-content/uploads/CRP-RRBs-XV-notification_Revised.pdf

**`national-sbi-clerk-junior-associate`**
- https://news.careers360.com/sbi-clerk-application-form-2021-released-check-important-dates
- https://news.careers360.com/sbi-clerk-notification-2024-out-for-13735-ja-vacancies-registration-begins-tomorrow-sbi-co-in
- https://news.careers360.com/sbi-clerk-notification-2026-out-registration-begins-sbi-banks-in-7680-junior-associate-vacancy-salary-exam-date-application-link
- https://scroll.in/announcements/1060290/scroll_in
- https://scroll.in/announcements/1085282/sbi-clerk-registration-2025-begins-today-for-6589-posts-heres-direct-to-apply
- https://www.bankersadda.com/sbi-clerk-notification-2022

**`national-rbi-assistant`**
- https://www.rbi.org.in/Scripts/Bs_viewcontent.aspx?Id=4085
- https://www.rbi.org.in/Scripts/Bs_viewcontent.aspx?Id=4326
- https://www.rbi.org.in/Scripts/Bs_viewcontent.aspx?Id=4912

**`national-lic-aao-ado`**
- https://licindia.in/documents/d/guest/aao-generalist-notification-2025-final
- https://licindia.in/documents/d/guest/english-notification-for-aao-gen-2023
- https://scroll.in/announcements/1008180/scroll_in

**`national-rrb-group-d-level-1`**
- https://rrbahmedabad.gov.in/news/notice-on-viewing-of-cbt-held-from-27-11-2025-to-10-02-2026-questions-responses-answer-keys-and-raising-of-objections-if-any-to-questions-options-answer-keys-for-cen-08-2024-recruitment-for-var/
- https://www.rrbcdg.gov.in/uploads/2025/09-LVL1/092025-CEN.pdf

**`national-rrb-je-alp-technician`**
- https://rrbranchi.gov.in/upload/files/pdf/09_07_06pm04776926682e2fd15200721eacbac1c3.pdf
- https://rrbsecunderabad.gov.in/advertisement_category/cen-04-2026-je-dms/
- https://rrbsecunderabad.gov.in/wp-content/uploads/2025/05/Corrigendum-1_CEN_01-2025ALP_English_10.05.2025.pdf
- https://rrbsecunderabad.gov.in/wp-content/uploads/2025/05/Notice_Rescheduling_CBT-II_Shift_2_CEN_03_2024_JE-English.pdf
- https://www.rrbcdg.gov.in/uploads/2024/01-ALP/CBT2-RescheduledDatesheet Hi.pdf
- https://www.rrbcdg.gov.in/uploads/2024/02-TECH/FAQ CEN 02-2024 Tech.pdf
- https://www.rrbcdg.gov.in/uploads/2025/02-TECH/02025Tech-CBT_Revised_ExamDates.pdf
- https://www.rrbcdg.gov.in/uploads/2026/01-ALP/012026ALP-CEN.pdf
- https://www.rrbguwahati.gov.in/documents/052025JE-Corrigendum1.p eng hnd.pdf

**`national-ugc-net`**
- https://nta.ac.in/Download/Notice/Notice_20200317172932.pdf
- https://nta.ac.in/Download/Notice/Notice_20210202165520.pdf
- https://nta.ac.in/Download/Notice/Notice_20220430224943.pdf
- https://nta.ac.in/Download/Notice/Notice_20221230105209.pdf
- https://nta.ac.in/Download/Notice/Notice_20230510174814.pdf
- https://nta.ac.in/Download/Notice/Notice_20251007175428.pdf
- https://nta.ac.in/Download/Notice/Notice_20260429170513.pdf
- https://nta.ac.in/Download/Notice/Notice_20261008212430.pdf
- https://ugcnet.nta.ac.in/images/public-notice-for-opening-of-online-application-december2024w22vbdxc4ik7tprq6cb7uyf7fsf7w.pdf
- https://ugcnet.nta.ac.in/images/public-notice-for-opening-of-online-application-ugc-net-june-2024.pdf
- https://ugcnet.nta.ac.in/images/public-notice-opening-of-the-online-portal-for-submission-of-online-application-form-for-ugc-net-june-2025.pdf
- https://ugcnet.nta.ac.in/images/public-notice-ugc-net-december-2023-for-application.pdf

**`national-csir-ugc-net`**
- https://csirnet.nta.ac.in/images/Public_Notice_Joint_CSIR_UGC_NET_June_2024_Opening_of_Application_Form.pdf
- https://csirnet.nta.ac.in/images/public-notice-csir-dec-2024-opening-of-application-form.pdf
- https://csirnet.nta.ac.in/images/public-notice-csir-june2025opening-of-application-form.pdf
- https://csirnet.nta.ac.in/images/public-noticeopening-of-application-formdec23.pdf
- https://nta.ac.in/Download/Notice/Notice_20200317173145.pdf
- https://nta.ac.in/Download/Notice/Notice_20211204071326.pdf
- https://nta.ac.in/Download/Notice/Notice_20220813161923.pdf
- https://nta.ac.in/Download/Notice/Notice_20230411101026.pdf
- https://nta.ac.in/Download/Notice/Notice_20250927112307.pdf
- https://nta.ac.in/Download/Notice/Notice_20260527215534.pdf
- https://nta.ac.in/Download/Notice/Notice_20261008083141.pdf

**`national-ctet-central-teacher-eligibility-test`**
- https://cdnbbsr.s3waas.gov.in/s3443dec3062d0286986e21dc0631734c9/uploads/2022/03/2022033172.pdf
- https://cdnbbsr.s3waas.gov.in/s3443dec3062d0286986e21dc0631734c9/uploads/2022/03/2022033187.pdf
- https://cdnbbsr.s3waas.gov.in/s3443dec3062d0286986e21dc0631734c9/uploads/2022/10/2022103152.pdf
- https://cdnbbsr.s3waas.gov.in/s3443dec3062d0286986e21dc0631734c9/uploads/2023/04/2023042786.pdf
- https://cdnbbsr.s3waas.gov.in/s3443dec3062d0286986e21dc0631734c9/uploads/2023/11/2023110320.pdf
- https://cdnbbsr.s3waas.gov.in/s3443dec3062d0286986e21dc0631734c9/uploads/2024/03/2024030749.pdf
- https://cdnbbsr.s3waas.gov.in/s3443dec3062d0286986e21dc0631734c9/uploads/2024/10/2024101010.pdf
- https://cdnbbsr.s3waas.gov.in/s3443dec3062d0286986e21dc0631734c9/uploads/2025/11/202511271651651092.pdf
- https://cdnbbsr.s3waas.gov.in/s3443dec3062d0286986e21dc0631734c9/uploads/2026/09/20260914325514446.pdf
