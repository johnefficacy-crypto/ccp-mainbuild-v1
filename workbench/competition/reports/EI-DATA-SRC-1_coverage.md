# EI-DATA-SRC-1 v2 — Official sources: cut-offs and vacancies, last 10 cycles (core 7)

- Source list: [`../sources/EI-DATA-SRC-1.csv`](../sources/EI-DATA-SRC-1.csv) — **226 rows**, columns
  `exam_slug, cycle_year, document_kind, url, original_url, file_name, notes` (the `fetch_sources.py`
  contract on `feat/ei-vc-4-batch`, `original_url` included).
- Missing cycles/phases: [`../../cycles/EI-DATA-SRC-1_cycles.csv`](../../cycles/EI-DATA-SRC-1_cycles.csv) —
  **48 rows, 23 cycles** in the CYC_TEMPLATE format.
- Built from v1 (`data/ei-data-src-1-v1`, 90 rows, 3 cycles per exam, no UPSC). The v1 rows were carried
  forward and the v2 rules were applied to them; v2 extends each exam to 10 completed cycles and adds `upsc-cse`.
- Operator decisions of 2026-12-07 are applied; see "Operator decisions" at the end.

## Rules applied

| rule | how it shows in the CSV |
|---|---|
| VC-D19 official only | Every `url` (or Wayback `original_url`) is on `.gov.in`, `.nic.in` or `official_domains.txt`. Coaching/news sites were used only to learn that a document existed; the non-official domains seen are listed per exam. |
| VC-D26 Wayback | 26 rows: `url = https://web.archive.org/web/<ts>id_/<original>`, `original_url = <original>` (official host). Fallback only: used where no live official copy exists (UPSC final-result and reserve-list notes 2016–2022 and the superseded 2016 cut-off, `ssc.nic.in`, one PFRDA file). Live copies replace Wayback rows wherever the official site still hosts the document. |
| VC-D25 gaps | Reported below; nothing estimated. |
| VC-D28 RBI | 40 score-card rows point at the HTML pages on `www.rbi.org.in`; notes start "HTML — operator saves as PDF from official page". 11 `rbidocs.rbi.org.in` advertisement rows served a real `%PDF` on 2026-12-07, so they carry no bot-check note (operator decision 2026-12-07). |
| VC-D29 vacancies | `notification` rows (notes "advertised") appear only for cycles with no final/revised figure. |
| VC-D30 NOT PUBLISHED | Recorded per exam below, with where searched. SEBI 2024/2025 rows kept by operator decision (2026-12-07); see the SEBI section. |
| VC-D31 no derived values | No roll-number-only select/wait lists and no marks lists. Corrected notices are the primary rows; originals stay with notes "superseded by <file_name>". |

## Verification (2026-12-07)

Every row added in v2, and every RBI row, was checked with the rules of `scripts/fetch_sources.py`
(host check on every redirect hop, Wayback `id_` form, `original_url` match, `Content-Type`
`application/pdf`, body starting `%PDF-`). The check read only the first 1 KB; nothing was saved to the
repo. Each row's result is the last part of its `notes` (`verified 2026-12-07: …`).

- **PDF rows: all pass** (status 200/206, `application/pdf`, `%PDF-`). Wayback rate-limited some requests
  (HTTP 429); those rows were retried slowly until they passed.
- **RBI HTML score cards (40):** served as `text/html` (expected under VC-D28; `fetch_sources.py` will refuse them).
- **rbidocs (11):** curl gets a bot-check page, but Python `requests` (the library `fetch_sources.py` uses)
  received the real PDF for all 11 on 2026-12-07. The "bot-check — browser download" note and v1's undated
  "not machine-verifiable" remark were removed; v1's dated 2026-12-06 check stays in notes as history.
- **UPSC cut-offs 2016–2022 (7, live):** each live `upsc.gov.in/uploads/2026/07/civil-services-examination-<year>-1.pdf`
  returned `application/pdf` + `%PDF-`, page 1 names "Civil Services Examination, <year>", and the file is
  byte-identical (SHA-256) to the Wayback copy it replaces.
- **v1 non-RBI rows (43 carried):** not re-verified, as instructed; their v1 check (2026-12-06) is kept in notes.

## Summary

| exam | cycles (cycle_year) | rows | live PDF | archive | HTML | cut-offs | vacancies |
|---|---|---|---|---|---|---|---|
| rbi-grade-b | 2026, 2025, 2024, 2023, 2022, 2021, 2019, 2018, 2017, 2016 | 51 | 11 | 0 | 40 | FOUND (HTML) all 10 | APPROXIMATE (advertised) all 10 |
| national-ssc-combined-graduate-level-cgl | 2025 – 2016 | 61 | 50 | 11 | 0 | FOUND all 10 (2016 Tier-III NOT FOUND) | FINAL all 10 |
| upsc-cse | 2022 – 2016 (2023–2025 already packed) | 21 | 7 | 14 | 0 | FOUND all 7 | FINAL all 7 |
| sebi-grade-a | 2025, 2024, 2023 (Legal only), 2022, 2020, 2018, 2017 (only 7 main recruitments) | 27 | 27 | 0 | 0 | FOUND all 7 (2017 final NOT PUBLISHED) | FINAL 6, APPROXIMATE 1 |
| national-nabard-grade-a | 2025 – 2016 | 46 | 46 | 0 | 0 | FOUND all 10 (2021 final, 2016 Rajbhasha NOT FOUND) | APPROXIMATE (advertised) all 10 |
| pfrda-grade-a | 2025, 2022, 2021, 2020, 2017 (only 5 completed) + 2026 in progress | 10 | 9 | 1 | 0 | FOUND 4 (2017 NOT FOUND) | FINAL 2, APPROXIMATE 3; 2026 APPROXIMATE (advertised) |
| ifsca-grade-a | 2025, 2024, 2023, 2021, 2020 (only 5 held) | 10 | 10 | 0 | 0 | FOUND 3, partial (Phase I NOT PUBLISHED); 2020–2021 NOT PUBLISHED | FINAL 1, APPROXIMATE 4 |
| **total** | | **226** | **160** | **26** | **40** | | |

## Changes to v1 rows

58 of v1's 90 rows are kept (notes updated; `original_url` added blank; v1's `http_status` folded into
notes). 32 are dropped; 10 SEBI rows are added for v1 years.

| dropped | reason |
|---|---|
| SSC 2025 / 2024 notification; PFRDA 2022 notification; IFSCA 2024 notification; SEBI 2023 Legal notification | VC-D29: a final or fully revised figure exists |
| SEBI 2024 / 2025 notification, SEBI 2025 addendum | VC-D29: SEBI published final selected-number tables (careerId 379, 435), found in v2 |
| SEBI 2024 `vacancy_notice` (careerId 358) | Not a vacancy notice: the official page title ends "Revised OBC Certificate Format"; the image-only PDF is the OBC certificate form |
| RBI final results 2024–2026 (7) | VC-D31: roll numbers/names only (checked on `bs_viewcontent.aspx?Id=4603, 4941, 4992, 5190, 5196, 5198`) |
| SEBI final results 2023 Legal, 2024, 2025; NABARD 2024–2025 select/wait/Rajbhasha lists (5); PFRDA 2025, IFSCA 2023–2025 final results | VC-D31: selection lists with no stated figure (a count would be derived) |
| IFSCA 2023 final marks list | VC-D31: a last-recommended cut-off would be derived from a marks list |
| SSC 2024 withheld-219 and withheld-1002 write-ups; SSC 2023 withheld-107 write-up | Read 2026-12-07: no cut-off and no vacancy figure |

Note changes: SSC 2024 Tier-I List-3 is superseded by the additional result of 17.01.2025 (revised
SC/ST/OBC/UR/EWS cut-offs); SSC 2025 Tier-I List-3 by the corrigendum of 14.01.2026; NABARD 2023 final
cut-offs by their corrigendum; SSC 2023 final result and SSC 2024 vacancies by their revisions.

## Repo cycle coverage (last known state)

The only committed export is `workbench/cycles/existing_cycles.csv` (2026-12-02). Later import files
(`CYC-DATA-1/2/3`, `CYC-CHK-1_commit.csv`, `EI-DATA-UPSC-CYC.csv`) are in the repo, but whether they were
imported is not recorded: **operator to confirm**. DB access was out of scope.

| exam | in the export | added by the later import files |
|---|---|---|
| rbi-grade-b | 2021–2026 | Phase I/II 2021–2026 |
| national-ssc-combined-graduate-level-cgl | 2024 (+ an undated "Annual" cycle) | 2020–2026, Tier I/II |
| upsc-cse | 2024, 2025, 2026 | 2020–2023 and 2027, Prelims/Mains/Personality Test |
| sebi-grade-a | 2020, 2022, 2024, 2025 | Phase I/II for those |
| national-nabard-grade-a | an undated "Annual / periodic" cycle | 2020–2025; phases only 2024 Phase I, 2025 Phase I/II |
| pfrda-grade-a | 2021, 2022, 2025, 2026 | 2020; Phase I/II for those |
| ifsca-grade-a | 2023, 2024, 2025 | Phase I/II for those |

## Cycles CSV (`EI-DATA-SRC-1_cycles.csv`)

| exam | cycles | rows |
|---|---|---|
| rbi-grade-b | 2016, 2017, 2018, 2019 (new) | 8 (Phase I/II, General cadre; DEPR/DSIM dates in source_note) |
| national-ssc-combined-graduate-level-cgl | 2016–2019 (new) | 8 (Tier I/II) |
| upsc-cse | 2016–2019 (new) | 12 (Prelims/Mains/Personality Test; dates from UPSC Annual Reports 68th–71st) |
| sebi-grade-a | 2018 (new) | 2 |
| national-nabard-grade-a | 2016–2019 (new); 2020–2023 (missing phases); 2024 (Phase II) | 17 |
| pfrda-grade-a | 2017 (new) | 1 |

- Only cycle-years with at least one row in the sources CSV are included. Phase names are existing ones only.
- **Importer floor:** `cycle_bulk_import.py` has `YEAR_MIN = 2020`, so **39 of 48 rows** (every 2016–2019
  cycle) are rejected today. The rows stay: a separate change, EI-CYC-RANGE-1, will lower the floor to 2015
  (operator decision 2026-12-07). The importer is not edited here.
- **Phases left out (no existing phase name):** interviews (RBI, SEBI, NABARD, PFRDA), SSC Tier III
  (2016–2021) and Tier IV (2016–2019), SEBI 2017 single on-line exam, IFSCA 2020/2021 (CSE-based
  shortlisting + interview, no exam), PFRDA 2020 "Phase II" (group discussion + interview on 30–31 Dec 2020;
  the repo's PFRDA Phase II is an online exam).
- NABARD 2020–2023 rows carry the official advertisement as `source_url`. The repo's current sources for those
  cycles are non-official (careers360, byjus, india.com, scroll.in), so the import replaces them.
- Choices: SSC CGL 2018 Tier I ends 2019-06-19 (a single-candidate sitting on 10.07.2019 under a Supreme
  Court order is not counted); UPSC 2019 Mains ends 2019-09-29 (time table; the 71st Annual Report prints
  28 Sep); UPSC 2019 Personality Test is one span 2020-02-17..2020-07-30 (two spells around the COVID
  deferral); RBI 2018 Phase I spans the Kerala re-sitting (2018-08-16..2018-09-02); PFRDA 2017 "Phase I" is
  the single online exam (2017 notices do not number phases).

---

## rbi-grade-b — Officers in Grade 'B' (DR): General / DEPR / DSIM

Cycle year = RBI's own label (Batch Year to 2021, Panel Year from 2022). URL years do not match panel
years; rows are mapped by page content. **No 2020 cycle was held**: an Id-by-Id scan of
`bs_viewcontent.aspx?Id=3190–4400` finds no Grade B advertisement between Id 3766 (Sep 2019) and Id 3944
(Jan 2021). 2015 would be the 11th cycle and is left out.

| cycle | cut-offs | vacancies |
|---|---|---|
| PY2026, PY2025, PY2024 | FOUND (HTML): General Phase-I; General Phase-II + final; DEPR and DSIM score cards | APPROXIMATE (advertised): 60; 120; 94 |
| PY2023, PY2022 | FOUND (HTML): same four cards | APPROXIMATE (advertised) |
| 2021, 2019, 2018, 2017, 2016 | FOUND (HTML): same four cards | APPROXIMATE (advertised); 2016 has separate General and DEPR/DSIM advertisements |

- **NOT PUBLISHED (2016–2023):**
  - A separate DEPR/DSIM Phase-I cut-off: the Phase-I notices say mark sheets are "ONLY for Gr B DR (General)" (Id=3368, 3976). The DEPR/DSIM Paper-I cut-off is the first row of their final cards.
  - Any final or revised vacancy figure: every card compares against "the no. of vacancies notified in the advertisement". Corrigenda Id=3218, 3219, 3349, 3505, 3947, 3972, 4115, 4260 and 4268 do not change the counts. The final-result notices carry roll-number lists only.
  - PDF versions of the cards: the "Marks sheet and cut off marks" notices are link-only.
- **NOT FOUND:** none.
- **Streams as printed:** 2016 "DIRECT RECRUITMENT OFFICER IN GR 'B' (GEN)--BATCH YEAR-2016" / "OFFICER IN GRADE 'B' FOR DEPR-2016" / "… FOR DSIM-2016"; 2017–2022 "OFFICER IN GRADE 'B' (DR)-General / -DEPR / -DSIM -<year>"; 2023 "(DR)-General – PY 2023"; 2024 "Officers in Grade 'B'(DR)- General / - DEPR / - DSIM"; 2025–26 "Officers in Grade 'B' (DR) - General Cadre / – DEPR Cadre / – DSIM Cadre".
- **Format changes:** EWS from 2019. PwBD labels "PWD (OH/HI/VH)" (2016–17) → "PwBD (OH/HI/VH/MD)" (2018–21) → "PwBD (VI, HI, LD, MD)" (2022) → "PwBD (A,B,C,D)" (2023+). Final cards split PwBD by category. 2016–2017 DEPR/DSIM merge nil categories (e.g. "(GENERAL AND SC)"). The final total is /350 to 2019 and /375 from 2021 (interview 50 → 75). DEPR was restructured in PY2023 (Phase-I /200, Phase-I+II /400, final /475). No ESM column. The cards make no raw-versus-normalised statement.
- **Repo discrepancies (not fixed):** the repo's 2021 note says no General Phase-I admit notice was found, but one exists (Id=3968). The 2019 advertisement page prints no number or date; the later notices cite 1A/2018-19.
- **Where searched:** `www.rbi.org.in/Scripts/bs_viewcontent.aspx?Id=2900–4400` (3190–4400 in full); `Result_*.aspx` cards; `resultsnew.aspx` (Error.aspx); `opportunities.rbi.org.in` (bot challenge, also in Wayback); `website.rbi.org.in` (redirects or TLS failure); `site:rbi.org.in` searches.
- **Discovery only:** news.careers360.com, byjus.com, adda247.com, testbook.com, collegedekho.com, scroll.in, amarujala.com, freejobalert.com, oliveboard.in, prepp.in, scribd.com.

## national-ssc-combined-graduate-level-cgl — SSC CGL

Cycle year = year in the exam name (CGL 2018 Tier-I was held in June 2019). Live rows are on
`ssc.gov.in/api/attachment/uploads/Archives/` (`masterData/` for 2024–2025). Files from before 2018 return
404 there, so 2016 and 2017 Tier-I/II use Wayback copies of `ssc.nic.in/SSC_WEBSITE_LATEST/…`
(`ssc.nic.in` does not respond from here).

| cycle | cut-offs | vacancies (final list) |
|---|---|---|
| 2025 | FOUND: Tier-I + corrigendum (List-3); final post-wise last-selected | FINAL 15,125 (06.03.2026); tentative list superseded |
| 2024 | FOUND: Tier-I + additional result (List-3 revised); final with Section-I+II aggregate + post-wise | FINAL 18,174 (updated 24.02.2025); original superseded |
| 2023 | FOUND: Tier-I; revised final 06.12.2023 (original superseded) | FINAL 8,415 |
| 2022 | FOUND: Tier-I; Tier-II cut-offs are in the final write-up (no separate Tier-II write-up) | FINAL 36,001 (revised 13.05.2023); original 36,012 superseded |
| 2021 | FOUND: Tier-I, Tier-II, Tier-III, final | FINAL 7,621 |
| 2020 | FOUND: Tier-I, Tier-II, Tier-III + corrigendum (List-IV ESM / Other-PwD), final | FINAL 7,108 |
| 2019 | FOUND: Tier-I, Tier-II, Tier-III, final | FINAL 8,428; four tentative lists superseded |
| 2018 | FOUND: Tier-I, Tier-II, Tier-III, final | FINAL 11,105; tentative list superseded |
| 2017 | FOUND: Tier-I revised (original superseded), Tier-II + corrigendum, Tier-II List-I revision, Tier-III, final | FINAL 8,121; four tentative lists superseded |
| 2016 | FOUND (archive): Tier-I, Tier-II, final. **Tier-III qualifying cut-off NOT FOUND** | FINAL 10,661 (archive); tentative list superseded |

- **NOT FOUND:** CGL 2016 Tier-III cut-off. It is not listed on the archived `results/cgl/result_cgl.html` snapshots 20170404122511 and 20170821074914, and the final write-up prints no Tier-III cut-off.
- **NOT PUBLISHED:** none.
- **Post groups as printed:** Tier-I/II "List-1 … Assistant Audit Officer and Assistant Accounts Officer", "List-2 … Junior Statistical Officer (JSO)" (2019: "JSO and Statistical Investigator Gr. II"), "List-3 … all other posts". 2021 adds a separate "Statistical Investigator Gr. II" list (List-4 = all other posts). 2024–25 Tier-I: "Junior Statistical Officer (JSO)", "Statistical Investigator (SI) Grade-II", "All posts Other than JSO and SI Grade-II". Tier-III lists: A.A.O. / J.S.O. / "All Posts requiring CPT" / all other posts. Final results are keyed by post code (B01…D55).
- **Format changes:** Tier III (descriptive) held 2016–2021 and Tier IV (CPT/DEST + DV) 2016–2019; from CGL 2022 there are two tiers. Raw marks (2 decimals) for 2016–2017; normalised scores from CGL 2018 (formula of 07.02.2019). "Other PwD" column from 2018; EWS from 2019. Categories UR, OBC, EWS, SC, ST, ESM, OH, HH, VH, PwD-Others.
- **Repo:** 2016–2019 are missing (added to the cycles CSV). No conflict with the 2020–2022 dates.
- **Where searched:** ssc.gov.in API `portal/records` (results, notice boards, tentative vacancy) and `portal/archivesRecords` (13 pages, 1,236 records); direct `Archives/<file>` requests; Wayback CDX of `ssc.nic.in/SSC_WEBSITE_LATEST/{results/results_pdf,notice/notice_pdf,TentativeVacancy/vacancy_pdf}/*` and `ssconline2.gov.in/cgl2016result/*`.
- **Discovery only:** toprankers.com, business-standard.com, scroll.in, time4education.com, sscportal.in, oneindia.com, zeenews.india.com.

## upsc-cse — UPSC Civil Services Examination (2016–2022)

2023–2025 are already packed (`workbench/competition/packs/upsc-cse`) and were not repeated. Every original
`upsc.gov.in/sites/default/files/…` URL now returns 404 (probed 2026-12-07). **Cut-offs are live (7 rows):**
UPSC's previous-exam-details listing (`/previous-exam-details/`, data from `/api/exam-resources/remaining`)
serves the CSE cut-off PDFs at `www.upsc.gov.in/uploads/2026/07/civil-services-examination-<year>-1.pdf`.
**Vacancies stay on Wayback (14 rows):** for 2016–2022 the listing carries only cut-offs and marks of
recommended candidates (not used, VC-D31), not the final-result or reserve-list press notes, and the same
file names under `/uploads/2026/05/` and `/uploads/2026/07/` return 403 (503 for one). The superseded 2016
original cut-off is also archive-only. Cut-offs use `marks_notice`; vacancies use `final_result`, matching
the existing packs.

| cycle | cut-offs (marks notice: Prelims / Main / Final) | vacancies (final result press note) |
|---|---|---|
| 2022 | FOUND (live) | FINAL 1,022 (archive); reserve-list note 01.11.2023 |
| 2021 | FOUND (live) | FINAL 749 (archive); reserve-list note 10.10.2022 |
| 2020 | FOUND (live) | FINAL 836 (archive); reserve-list note 31.12.2021 |
| 2019 | FOUND (live) | FINAL 927 (archive); reserve-list note 04.01.2021 |
| 2018 | FOUND (live): only the revised "-R" notice ("Recommendation Details and Cut-off Marks"); the April 2019 original was never archived and is not on the live site | FINAL 812 (archive); reserve-list note |
| 2017 | FOUND (live) | FINAL 1,058 (archive); reserve-list note |
| 2016 | FOUND (live): re-issue 04.07.2017 (primary); original (archive) kept "superseded by upsc-cse_2016_marks_notice.pdf" | FINAL 1,209 (archive); reserve-list note **NOT FOUND** |

- **NOT FOUND:** the 2016 reserve-list press note (Dec 2017). Wayback CDX prefixes tried under `upsc.gov.in/sites/default/files/`: `RL`, `Res*`/`Reserv*`, `Rsrv`, `Consol`, `CSM*`, `CSE*`, `CS-RL`, `Press*`/`PressNote`. This does not affect the 2016 vacancy figure.
- **Not archived:** the original 2018 notice `CutOff-CSM-2018-Engl.pdf` (only 404 captures).
- **Promised, not found:** 2019 "category-wise recommendation details … after conclusion of pending court cases".
- **NOT PUBLISHED:** none.
- **Streams:** none (stage rows `CS(Prelim)`, `CS(Main)`, `CS(Final)`).
- **Format changes:** PH-1/2/3 to 2017; PwBD-1/2/3/5 from 2018 (no PwBD-4 column); EWS from 2019. 2018 uses a different layout and is the only year printing maximum marks (200 / 1750 / 2025). The Prelims cut-off is on GS Paper-I only (GS-II qualifying at 33%). Values are recorded as raw; no scaling is stated. Cut-offs are always published with or after the final result.
- **Repo discrepancies (not fixed):** CSE 2020 Mains start is 2021-01-07 in `CYC-DATA-2_phases.csv` and 2021-01-08 in `CYC-CHK-1_commit.csv`; the official time table `TT-CSME-2020-Engl-061120.pdf` (Wayback 20201106103538) can settle it. The CSE 2021 cycle_id is filled in `EI-DATA-UPSC-CYC.csv` and blank in `CYC-DATA-2_phases.csv`.
- **Discovery only:** iasbaba.com, scribd.com, business-standard.com, thehansindia.com.

## sebi-grade-a — SEBI Officer Grade A (Assistant Manager)

**Only 7 main recruitments since 2016.** Only the main recruitment of each year counts as a cycle; IT-only and
PwD-only drives are special drives and are not loaded (operator decision 2026-12-07; see below). SEBI may
therefore have fewer than 10 cycles. No advertisement in 2019 or 2021; the 2020 cycle's exams were held in
2021. SEBI's `careerdetail.jsp` pages begin at careerId 9 (Feb 2016): careerId 1–8 return HTTP 530
(checked 2026-12-07). Earlier years were not searched. 2023 had a single Legal-stream-only recruitment; it is
counted as that year's main recruitment (operator confirmed 2026-12-07).

| cycle | cut-offs | vacancies |
|---|---|---|
| 2025 | **FOUND:** Phase I (careerId 405), Phase II (435), last-selected (435) | FINAL: number selected by category and stream (435) |
| 2024 | **FOUND:** Phase I (354), Phase II (379), last-selected (379) | FINAL: number selected by category (379) |
| 2023 (Legal only) | FOUND: Phase I (306), Phase II (328), last-selected (327) | FINAL: selected category-wise (325) |
| 2022 | FOUND: Phase I (212), Phase II (247), last-selected (242) | FINAL: selected by stream (243) |
| 2020 | FOUND: Phase I (166), Phase II (182), last-selected (184; Legal table superseded by revised 187) | FINAL (192) |
| 2018 | FOUND: Phase I (134), Phase II (138), last-selected (139) | FINAL (141) |
| 2017 | FOUND: on-line exam cut-off (97). Final **NOT PUBLISHED** (careerId 108 "Final marks…" has no attachment) | APPROXIMATE (advertised) |

**Special drives — not loaded** (no rows in either CSV; the official documents found are recorded here only):

| drive | official pages | what exists |
|---|---|---|
| 2022 IT-only (advt 14-Jul-2022, careerId 248) | 278, 280, 281, 283 | Phase I, Phase II and last-selected cut-offs; final selected numbers |
| 2017 IT-only (advt 09-Sep-2017, careerId 98) | 111, 117 | on-line exam cut-off (111); final marks **NOT PUBLISHED** (117 has no attachment) |
| 2016 PwD special drive (advt 01-Feb-2016, careerId 9) | 13, 15, 19, 22, 27, 28, 35, 36 | roll lists and call letters; cut-offs **NOT PUBLISHED** (a marks link points to a non-official IBPS host, not used) |

- **2024 / 2025 contradict v1 and VC-D30.** v1 recorded SEBI 2024/2025 cut-offs as NOT PUBLISHED because the `AboutAction.do?doResults=yes` index does not list them. The cut-off and selected-number tables are on `careerdetail.jsp` pages missing from that index. v2 lists them. **Operator decision 2026-12-07: keep the SEBI 2024/2025 cut-off and final-selection rows; VC-D30's SEBI 2024/2025 NOT PUBLISHED example does not apply.**
- **Streams as printed:** 2025 "General Stream, Legal Stream, Information Technology Stream, Research Stream, Official Language Stream, Engineering (Electrical) Stream and Engineering (Civil) Stream" (Phase I upper case); 2024 the same without Civil; 2023 "Legal Stream"; 2022 Phase I "GENERAL, LEGAL, INFORMATION TECHNOLOGY, RESEARCH, OFFICIAL LANGUAGE", finals "… Stream"; 2020 Phase I adds "ENGINEERING (CIVIL), ENGINEERING (ELECTRICAL)", finals "Engineering Stream - Civil / – Electrical"; 2018 "General, Legal, Information Technology, Civil Engineering, Electrical Engineering"; 2017 "General, Research, Legal, Information Technology, Official Language".
- **Format changes:** 2017 a single 200-mark on-line exam + interview, no EWS. 2018 three phases (Phase I 5×40; Phase II 3 papers /300; final = Phase II 85% + interview 15%), PwBD HH / LD-AU-MD-OD / VH. 2020 adds EWS; Phase I becomes 2 papers (P1 ≥30, P2 ≥40, aggregate ≥80/200, no 10× cap); Phase II weighted 1/3 + 2/3. 2022 Phase II aggregate cut-off rises to 50%. The final cut-off is "minimum marks secured by the last selected candidate" from 2018. No ESM.
- **Pages with no document:** careerId 96, 108, 112, 117, 133, 137, 140, 170, 185, 191, 217, 239, 241, 264, 284, 285 (2016–2022); 406, 439, 441 (2025), 366, 384 (2024), 312, 332, 334 (2023).
- **Where searched:** `sebi.gov.in` `AboutAction.do?doResults=yes` and every `careerdetail.jsp?careerId=` in the window (careerId 1–8: HTTP 530); `site:sebi.gov.in` searches.
- **Discovery only:** none.

## national-nabard-grade-a — NABARD Assistant Manager Grade A

Cycle year = the year NABARD prints on its cut-off sheets ("GRADE A - 2019"). Advertisement numbers use the
financial year (2018 = Advt No.4/Grade A/2017-18). Files from 2016 and earlier were re-uploaded in Sep/Oct
2016 under new prefixes. The 2020 cycle was held (Phase I 25.02.2020, Phase II 24.09.2020).

| cycle | cut-offs | vacancies |
|---|---|---|
| 2025 | FOUND: Prelims, Mains, final select & wait (RDBS, Legal, P&SS) | APPROXIMATE (advertised) 91 |
| 2024 | FOUND: Prelims, Mains, final select, final wait | APPROXIMATE (advertised) 102 |
| 2023 | FOUND: Prelims, Mains, final (corrigendum primary, original superseded) | APPROXIMATE (advertised) 150 |
| 2022 | FOUND: Phase I, Phase II, final select/wait | APPROXIMATE (advertised) RDBS 161, Rajbhasha 7; P&SS 2 |
| 2021 | FOUND: Phase I, Phase II. **Final select/wait cut-off NOT FOUND** | APPROXIMATE (advertised) RDBS 148, Rajbhasha 5; P&SS 2 |
| 2020 | FOUND: Phase I, Phase II, final (RDBS, Rajbhasha, Legal) | APPROXIMATE (advertised) 150 |
| 2019 | FOUND (scanned): Phase I, Phase II, final | APPROXIMATE (advertised) RDBS 79 as printed |
| 2018 | FOUND (scanned): Phase I, Phase II, final | APPROXIMATE (advertised) RDBS 92; P&SS 7 |
| 2017 | FOUND: Phase I, Phase II, final (scanned) | APPROXIMATE (advertised) RDBS 91; P&SS 9 |
| 2016 | FOUND (scanned): Phase I, Phase II, final (Grade A/B post-wise). **Rajbhasha written-exam cut-off NOT FOUND** | APPROXIMATE (advertised) RDBS 100; Rajbhasha 8; P&S 6 |

- **NOT FOUND:**
  - 2021 final select/wait cut-off. Searched the Wayback CDX listing of all 2022 uploads under `nabard.org/auth/writereaddata/CareerNotices/*`, the live career-notice listings and `site:nabard.org`; only roll-number finals exist.
  - 2016 Rajbhasha written exam (29 May 2016) cut-off. Searched the CareerNotices CDX for all 2016 uploads and the live files.
- **Vacancies:** no NABARD final document states a vacancy count (final results are roll lists; final cut-off sheets mark "No vacancy" cells without counts), and no revised vacancy notice exists 2016–2025. All cycles are advertised.
- **v1 open item (2023 final select list): FOUND live** (`…/CareerNotices/2102245423select-list.pdf`, `…/2102245214wait-list.pdf`). Roll numbers only, so not listed (VC-D31).
- **Streams / posts as printed:** 2025 "Assistant Manager (RDBS) (General & Specialised Disciplines)", "Assistant Manager (Legal)", "Assistant Manager (Protocol & Security Service)"; 2024 "AM (RDBS)" + "AM (Rajbhasha)"; 2023 "AM (RDBS)"; 2020–2022 "Assistant Manager in Grade 'A' (RDBS/Rajbhasha[/Legal])"; 2016 "Assistant Managers in Grade 'A' (RDBS) & Managers in Grade 'B' (RDBS)". RDBS disciplines vary by year (14 in 2017, 10 in 2018, 9 in 2019, 15 in 2020, 12 in 2022, 11 in 2023, 17 in 2024, 14 in 2025). P&SS is interview-only from 2017 (no cut-offs).
- **Format changes:** 2016 post-wise (Grade A vs B), categories SC/ST/OBC/GEN + PwD HI/OC/VC; discipline-wise sheets from 2017 ("UR" replaces "GEN"; test-wise Phase I cut-offs); "PWBD" from 2018 with category × disability finals (UR-HH, UR-LD…); EWS from 2019; Phase I split into qualifying (T1–T6) and merit (T7–T8) sections from 2021 (Decision Making added); PwBD CAT (A) VI, (B) HI, (C) LD, (D&E) MD from 2022. No ESM. 2016 and 2018–2019 sheets (and the 2017 final) are scanned images: values need manual transcription.
- **Repo discrepancies (not fixed):** the repo's NABARD 2020–2023 sources are non-official; 2021 has every date blank; 2024 Phase II is 20.10.2024 (main-exam notice `2709245951`, settling the 19-vs-20 conflict); 2024 Phase I 01.09.2024 is now officially confirmed. Two different advertisements both print "No.4/Grade A/2017-18".
- **Where searched:** live `www.nabard.org/auth/writereaddata/CareerNotices/` files and career-notice listings; Wayback CDX of `nabard.org/auth/writereaddata/CareerNotices/*` (file-name discovery only); `site:nabard.org` searches.
- **Discovery only:** business-standard.com, careerlauncher.com, pagalguy.com, bankersadda.com, amarujala.com, scribd.com, testbook.com, adda247.com, pw.live, aglasem.com, ixambee.com, careers360.com, oliveboard.in, c4scourses.in.

## pfrda-grade-a — PFRDA Officer Grade A (Assistant Manager)

**Only 5 completed exam cycles exist: 2017, 2020, 2021, 2022 and 2025.** The vacancies listing
(`/get-to-know/careers/vacancies?delta=200`, back to 2015) shows Grade A only in 2017, 2019-20, 2020, 2021,
2022, 2025 and 2026. The 2019-20 advertisement (30-11-2019; 5 posts) has no result or cancellation notice;
the 2020 notice re-advertised the same 5 posts, so 2019-20 is not counted. **The latest completed cycle for
this round is 2025** (operator decision 2026-12-07). 2026 is in progress: only its advertised-vacancy
notification is listed (VC-D29), and the cycles CSV has no 2026 rows.

| cycle | cut-offs | vacancies |
|---|---|---|
| 2026 (in progress) | NOT PUBLISHED yet (only the Phase-I result of 04-11-2026) | APPROXIMATE (advertised) 30: Advt No. 03/2026 of 03.09.2026; no corrigendum on the vacancies listing |
| 2025 | FOUND: Phase-I, Phase-II, final (stream × category, PwBD) | APPROXIMATE (advertised) 40 |
| 2022 | **FOUND (archive), v1 open item 1:** cut-off notice, Wayback 20250602194223 of `www.pfrda.org.in/WriteReadData/Links/cut%20offsfcb3b021-3c01-47ae-b572-f91c3044b15f.pdf` (live: 404) | FINAL 22 (stated in the final result) |
| 2021 | FOUND | FINAL 14 (stated in the final result) |
| 2020 | FOUND: online exam (sectional + total) and final last-selected, General and Legal; "No separate cut-offs were applied for Phase–II (Group Discussion & Interview)" | APPROXIMATE (advertised) 5 |
| 2017 | **NOT FOUND** | APPROXIMATE (advertised) |

- **NOT FOUND (2017 cut-offs):** searched the results listing (`/get-to-know/careers/results?delta=60`), the vacancies listing and Wayback CDX of `www.pfrda.org.in/writereaddata/*`, `www.pfrda.org.in/WriteReadData/Links/*`, `pfrda.org.in/*` and `oldwebsite.pfrda.org.in/WriteReadData/Links/*`. The GD shortlist and final result (scanned) list names without marks.
- **Streams as printed:** 2025 General, Legal, Finance & Accounts, Information Technology, Official Language (Rajbhasha), Research (Statistics), Actuary, Research (Economics); 2021 "Actuarial"; 2020 General and Legal; finals add "… Stream".
- **Format changes:** 2017 a single online exam then GD + interview; 2020 Phase I online exam, Phase II GD + interview, category rows OBC / PwBD (D&HH) / combined "Unreserved"; from 2021 Phase I and Phase II are online exams and the interview is Phase III, with Paper 1 / Paper 2 / TWS cut-offs. EWS from 2020. No ESM.
- **Repo discrepancies (not fixed):** 2026 is `completed` in the repo, but its final result is not out; its repo rows are left as they are. 2017 is missing (added).
- **Discovery only:** as listed for NABARD.

## ifsca-grade-a — IFSCA Officer Grade A (Assistant Manager)

**Only 5 recruitments since IFSCA was set up in 2020.** 2020 and 2021 were one-time drives for CSE
interview candidates (CSE consolidated marks + IFSCA interview, 80:20), with no IFSCA exam. Year labels
follow the notice year (2021 could also be read as 2022 from its result date).

| cycle | cut-offs | vacancies |
|---|---|---|
| 2025 | FOUND: Phase II stream × category + final last-recommended. **Phase I table NOT PUBLISHED** (advertised minimums only) | APPROXIMATE (advertised) 20 |
| 2024 | FOUND: Phase II + final. **Phase I table NOT PUBLISHED** | FINAL: Corrigendum 01 revises 10 → 15 |
| 2023 | FOUND: Phase I (uniform minimums), Phase II category-wise. **Final last-recommended NOT PUBLISHED** | APPROXIMATE (advertised) 20; PwBD corrigendum primary |
| 2021 | **NOT PUBLISHED** (no exam; CSE-based shortlisting) | APPROXIMATE (advertised) 10 |
| 2020 | **NOT PUBLISHED** (no exam; CSE-based shortlisting) | APPROXIMATE (advertised) 10 |

- **Where searched:** all 123 entries of `ifsca.gov.in/Career/GetCareerListData`; Wayback CDX of `ifsca.gov.in/Document/Career/*`. The 2020 notice is not in the current career list and is live at `/Document/Career/…12092020063339.pdf`.
- **Streams as printed:** 2025 "General Stream", "Legal Stream", "Information Technology (IT Stream)" ("Assistant Manager (General/Legal/IT Stream)" in the cut-offs); 2024 "ASSISTANT MANAGER (GENERAL STREAM)" / "(LEGAL STREAM)"; 2023 "General Stream"; 2020–2021 no streams.
- **Format changes:** CSE-based drives (2020–2021) → IBPS-run Phase I / Phase II / interview (2023+). PwBD D&HH, LD, B&LV, ID&MD (2024), "PwBD (D/E)" (2025). No ESM.
- `DownloadFile` URLs (including the repo's own cycle source_urls) return `application/octet-stream`; the CSV uses `ViewFile` / `/Document/Career/` URLs.

---

## Operator decisions (2026-12-07)

1. **SEBI 2024/2025:** the cut-off and final-selection rows are kept; VC-D30's SEBI 2024/2025 example does not apply.
2. **Pre-2020 cycles:** the 2016–2019 rows are kept. EI-CYC-RANGE-1 will lower the importer floor from 2020 to
   2015; the importer is not edited here.
3. **SEBI special drives:** only the main recruitment of each year is a cycle. The IT-only drives (Jul-2022,
   Sep-2017) and the 2016 PwD-only drive are "special drive — not loaded": 7 source rows removed, none in the
   cycles CSV. SEBI has 7 cycles.
4. **rbidocs:** the "bot-check — browser download" note is removed from the 11 `rbidocs.rbi.org.in` rows, all of
   which returned a real `%PDF` on 2026-12-07. VC-D28 "save as PDF" stays only on the 40 `www.rbi.org.in` HTML score cards.
5. **PFRDA:** the latest completed cycle is 2025. For 2026 only the advertised-vacancy notification is listed
   (1 row added, verified 2026-12-07); the cycles CSV gets no 2026 rows.
6. **UPSC live over archive:** the 7 CSE cut-off rows (2016–2022) now use the live `upsc.gov.in` copies
   (`original_url` blank). Wayback stays only for the 14 UPSC rows with no live copy.
7. **SEBI 2023** (Legal stream only) stays as that year's main recruitment.

Net change: sources 232 → 226 rows (−7 SEBI special-drive rows, +1 PFRDA 2026 notification); archive rows 33 → 26 (7 UPSC cut-offs now live); the cycles CSV is unchanged (48 rows, 23 cycles).
