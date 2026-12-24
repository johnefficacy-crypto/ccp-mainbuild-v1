# SRC-ID-1 — downloaded notification PDFs: identification

Read-only pass over the official notices the operator downloaded to `D:\Users\user\Downloads` (decision 2026-12-24: no other sources are used for COV-WAVES-3, Wave 7 or Wave 8). Nothing was moved, renamed or fetched. The operator moves the files afterwards (OPS-SRC-2).

**Scope.** Every PDF modified on or after 2026-12-24, plus `english_notification.pdf` and `202605111250310617.pdf`. That gives **24 files, not 25**: `202605111250310617.pdf` is dated 2026-12-24 *and* is named in the brief, so it was counted twice. No other PDF exists in that window. The question papers, PYQ books and personal files are excluded.

**Method.**
- `sha256` is the SHA-256 of each file (`sha256sum`, cross-checked with `Get-FileHash`).
- Pages, chars/page and section pages come from `pdfinfo` and `pdftotext -layout -enc UTF-8`. Page numbers are **PDF page indices**, not the numbers printed on the page.
- Each file is identified from its own masthead, advertisement number, dates and exam title (I1). File names were not used.
- **OCR limitation (P1).** `tesseract` 5.5.0 is installed, but only with `eng` + `osd`. The `hin` and `mar` models are missing, and the no-network rule stops them being fetched. Windows OCR is also `en-*` only.
  - The 7 scanned files were OCR'd with `eng` on the first 3 pages plus the scheme/syllabus pages (I2). Output is in `workbench/sources/ocr/<stem>.txt`, which is gitignored (I3).
  - `eng` OCR of Devanagari is unusable. So the Hindi scans were identified, and their section pages found, by reading the rendered page images directly.
  - Every scanned Hindi file is marked **NEEDS-OCR-LANG (hin)**: its tables and text need `hin` OCR or manual transcription before any pack work.
- **Registry.** Slugs were checked against `app/supabase/migrations/**` (including 358, 363 and 366, the REG-ADD-2 and REG-DEDUP-1/2 survivors), `workbench/cycles/**` and `workbench/eligibility/**`. The operator's local `registry_export.csv` was also used as a cross-check.
- **Lists.** W3 / W7 / W8 follow the brief. NEW-CYCLE means a new cycle of an exam already live. OTHER is anything else.

## Table

| file | sha256 | body | exam | advt no. | date | list | slug (or REGISTRY-GAP) | scheme p. | syllabus p. | eligibility p. | text/OCR | usable for | notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `202605111250310617.pdf` | `c0a090661789d33489953dbee37efb5b06db326babae4b2efdb64013a89b87d4` | CBSE (CTET Unit) | CTET September 2026: Information Bulletin (Paper I & II) | none (bulletin) | apply 11.05.2026–10.06.2026; exam 06.09.2026 | W3 | `national-ctet-central-teacher-eligibility-test` | 9–10 | 14–20 (Appendix I) | 7–8 | text; ~2.8k chars/p; English | both | **Byte-identical** to the source already in the repo, `workbench/eligibility/sources/national-ctet-central-teacher-eligibility-test/2026-ii.manifest.json` (same sha). The eligibility source for cycle 2026 (II) exists; the syllabus pack can use App. I. |
| `Notification for AFCAT 01 of 2027 Final.pdf` | `b16ab852a46b09a94c48894a0d79dc1c7371b4e82376f7a8c40a7062e9a5dfe8` | Indian Air Force | AFCAT-01/2027 (Flying / Ground Duty Tech & Non-Tech / NCC Special Entry / GATE entry; courses Jan 2028) | AFCAT-01/2027 | apply 12.11.2026–11.12.2026; exam 31.01.2027 | W7 | REGISTRY-GAP → `national-afcat-air-force-common-admission-test` | 18–19 | 20 | 2–8 (+ App. A medical 30–66) | text; ~2.9k chars/p; English | both | No EKT syllabus in this notice. |
| `RRB_Paramedical_Staff_2026_Notification_CEN_05_2026_e9db5fad6a2c7d5119ff28db0241ad5a.pdf` | `0d9389608f96c82e91fc18d5d58cc00c1c04f35492818a3567c295b4f2d7cf00` | Railway Recruitment Boards | Paramedical Categories | CEN 05/2026 | indicative 12.09.2026; apply 15.09.2026–14.10.2026 | W7 | REGISTRY-GAP → `national-rrb-paramedical-categories` | 18–19 | 36 (Annexure C) | 9–10 (+ Annexure A post parameters) | text; ~4.2k chars/p; English | both | Professional-ability syllabus is listed for each post in Annex C. |
| `CEN_09_2026_IsolatedCategory.pdf` | `eae62b152929ed8b97651051055e5afd4bc8343b0f375463d23a8739406408bf` | Railway Recruitment Boards | Isolated Categories (Jr Translator/Hindi, Staff & Welfare Insp., Chief Law Asst, Sr Publicity Insp., Lab Asst Gr III, Public Prosecutor, Scientific Asst (Training)) | CEN 09/2026 | indicative 24.10.2026; apply 05.11.2026–04.12.2026 | W7 | REGISTRY-GAP → `national-rrb-ministerial-isolated-categories` | 19–20 | 20 (general), 53–59 (Annex IX–XV, per post) | 9–10 (+ Annexure A from p30) | text; ~4.2k chars/p; English | both | Titled "Isolated Categories". No separate Ministerial CEN is in scope. |
| `Notice_of_DPCE_2025.pdf` | `e6e857949242a08e87c046d7b0d98e28f024bc1cad912d8d49626ffaa3f400b4` | Staff Selection Commission | Constable (Executive) Male & Female in Delhi Police Exam, 2025 | SSC notice (no number on face) | 22.09.2025; apply 22.09.2025–21.10.2025 | W7 | REGISTRY-GAP → `national-ssc-delhi-police-constable-executive` | 14 | 15 | 3–7 | text; ~2.2k chars/p; Hindi+English masthead, English body | both | 2025 cycle. No 2026 notice is in scope. |
| `Bilingual_Notification_for_TGC-145.pdf` | `12944860c80ff7ca407b04be5e0474b9a71a08e6e6a1d9d39926f4f11971eb62` | Indian Army | 145th Technical Graduate Course (TGC-145), Jul 2027 | TGC-145 | apply 30.09.2026–29.10.2026 | OTHER | REGISTRY-GAP → `national-indian-army-tgc` | none (shortlisting + SSB, p31–32) | none | 22–24 (English half, p22–41; Hindi half p1–21) | text; ~2.8k chars/p; Hindi+English | eligibility only | No written exam, so no syllabus pack. |
| `NOTIFICATION_FOR_NCC_SPL_ENTRY_125_MEN_COURSE_APR_2027.pdf` | `7fc623187df6ffbfda1936d74f03a907bc4d256dec5c98c2e3a7cda2f31bb12f` | Indian Army | NCC Special Entry Scheme 125 Course (Men), Apr 2027 | NCC Spl Entry 125 | apply 20.07.2026–20.08.2026 | OTHER | REGISTRY-GAP → `national-indian-army-ncc-special-entry` | none (SSB) | none | 18–20 (English half from p18) | text; ~3.0k chars/p; Hindi+English | eligibility only | No written exam. |
| `NOTIFICATION_OF_TES-57.pdf` | `c728aae2f767411db2d66f80e0c3056fed7800a241b194bf9de0ef955259d86b` | Indian Army | 10+2 Technical Entry Scheme TES-57, Jul 2027 | TES-57 | apply 14.10.2026–12.11.2026 | OTHER | REGISTRY-GAP → `national-indian-army-tes` | none (JEE Mains 2026 + SSB) | none | 16–17 (English half from p16) | text; ~2.8k chars/p; Hindi+English | eligibility only | No written exam. |
| `english_notification.pdf` | `4ee10d94a8649eb3e6d4a0015ed538713cc99a232a8861a6d478678266bc1a5d` | UPSC | Combined Defence Services Exam (II), 2026 | 11/2026-CDS-II | 20.05.2026; exam 13.09.2026 | NEW-CYCLE | `national-upsc-combined-defence-services-cds` | 19 (App. I-A) | 19–20+ (App. I-B) | 8–9 | text; ~3.6k chars/p; English | both | `workbench/cycles` has CDS 2026 (I) but no **2026 (II)**. The repo eligibility source is CDS 2027 (I) (different sha). This is a past cycle (exam already held). |
| `DEPRDSIM10092053DBF9DFDDB224871984F58095857ED88.pdf` | `9144efa03da32515dd94f09be5732612672da9a28083edeea8895c3d5fb3df6b` | RBI Services Board | Officers Grade 'B' (DR) General / DEPR / DSIM, PY 2025 | RBISB/DA/03/2025-26 | apply closes 30.09.2025; Phase-I 18.10.2025 | W3 (App. II) | `rbi-grade-b` | 13 (+ App. II/III) | 32–36 (App. II General), 37–42 (App. III DEPR/DSIM) | 3–10 | text; ~3.2k chars/p; English | both | Contains the W3 "Appendix II". It is **PY 2025**. The cycle already exists (2025, notified 2025-09-10), and the repo already holds the newer PY 2026 notice text (`rbi-grade-b/2026.*`, RBISB/DA/01/2026-27). Prefer the 2026 App. II if its PDF can be recovered locally. |
| `DARODR04122026A37D848FD2444868BB31132061902C99-1.pdf` | `1fd5e58fa368a9b577a4e16be4ba79ca411792e69555fcc4be0fc4657fb11c9d` | RBI Services Board | Officers Grade 'A' (DR) (General), CSG cadre, PY 2026 | RBISB/DA/03/2026-27 | apply 04.12.2026–24.12.2026 | OTHER | REGISTRY-GAP → `rbi-grade-a` | 11 (+ App. II) | 31–32 (App. II) | 2–6 | text; ~3.1k chars/p; English | both | 40 posts. This is a new RBI entry grade, not RBI Grade B. |
| `Advertisement-Integrated-72th-CCE-PT_BPSC-20260505-p1euvo.pdf` | `c51e790d30e6a39ef904c86d9bb5d8819d1b3a411a430da6c9ea8ae22189b469` | Bihar PSC | Integrated 72nd Combined (Preliminary) Competitive Exam | not printed on pp.1–3 | apply 07.05.2026–31.05.2026 | W3 | `bihar-bpsc-combined-competitive-examination-cce` | 6–9 (prelim + mains) | separate (p13: detailed syllabus on BPSC website) | 3 (qualification table), 5 (age), 14–16 (physical) | scanned, no text layer; Hindi; **NEEDS-OCR-LANG**; eng OCR of p6–9 unreadable | both (scheme + eligibility); syllabus needs the separate PDF | `workbench/cycles` has the 72nd CCE as `expected`. **PDF needed:** BPSC 72nd CCE detailed syllabus (bpsc.bihar.gov.in). |
| `Advertisement-122026-33rd-BJSE_BPSC-20260223-82eskn.pdf` | `c527e5f88cda4bd8a7925e0f07a8c0439760a14a3b1d1ac8eeb07e880ae56e14` | Bihar PSC | 33rd Bihar Judicial Service Competitive Exam: Civil Judge (Jr Div) | 12/2026 | 23.02.2026 | OTHER | `bihar-judicial-service` | 2–3 (prelim + mains tables) | subject list p2–3; detailed syllabus on website | 1–2 | scanned; Hindi; **NEEDS-OCR-LANG** | eligibility; syllabus partial | 173 posts. |
| `02_23A_Advt.pdf` | `0a2ba870c544cf44e009c249695b15bc213954eaa80ccd218d98d0e19d46c826` | Bihar Staff Selection Commission | 2nd Inter Level Combined Competitive Exam: revised advertisement | 02/23 (A) | registration 15.10.2025–25.11.2025 | W8 | REGISTRY-GAP → `bihar-bssc-inter-level-combined-competitive-exam` | 14–15 | 14–15 (section-level outline only) | 1–9 (per-post qualification tables), 9 (min. qualification), 12 (age) | scanned; Hindi; **NEEDS-OCR-LANG**; eng OCR of p14–15 unreadable | both (syllabus is an outline) | 23,175 posts. Revises 02/23. |
| `Notice_Constable_2026eb1b9005-fc79-4111-bc25-4b935dc60727.pdf` | `0a144bd48d7a95370c83b527dc1079421743f0a9cf025c5a16f985e540e2e173` | UP Police Recruitment & Promotion Board | Constable Civil Police & equivalent posts (Civil Police M/F; Special Security Force M), Direct Recruitment 2026 | PRPB-B (Constable cadre)-18/2026 | Dec 2026 (day handwritten, ~10); apply 11.12.2026–10.01.2027 | W8 | REGISTRY-GAP → `uttar-pradesh-uppbpb-police-constable` | 6–7 (300 marks / 150 Qs) | 27–28 (Parishisht-1) | 2–5 (+ physical 9–11) | scanned; Hindi; **NEEDS-OCR-LANG**; syllabus English terms partly legible | both | 2,060 Civil Police + 894 SSF. |
| `vig_17122026468041f3-100b-42af-b723-4af0beba2241.pdf` | `7687d6ac7c44e344ae125cd291f2ce528b04356e0592c2c8647b14b9ccb8e866` | UP Police Recruitment & Promotion Board | SI (Confidential), ASI (Clerk), ASI (Accounts), Direct Recruitment 2026 | PRPB-B (Li.Sam.)-01/2026 | 17.12.2026; apply 18.12.2026–17.01.2027 | W8 (partial) | REGISTRY-GAP → `uttar-pradesh-uppbpb-si-confidential-asi` | 7 (4 × 50 Qs, 400 marks) | 28–30 (Parishisht-2) | 4–5 | scanned; Hindi; **NEEDS-OCR-LANG** | both | 151 posts. This is the **ministerial** SI/ASI cadre, **not** UP Police SI (Civil Police), so W8 "UP Police SI" is still uncovered. |
| `ViewPdf.pdf` | `526d38de11b18a1ef84ffcb0ba1e9e6e3849996730b005ca4f6943f20785f7f2` | UP Subordinate Services Selection Commission | Preliminary Eligibility Test (PET) 2026 | 16-Exam/2026 | 01.08.2026; apply 03.08.2026–01.09.2026 | W8 | REGISTRY-GAP → `uttar-pradesh-upsssc-pet` | 7–11 (combined scheme + syllabus table) | 7–11 | 6 | scanned; Hindi; **NEEDS-OCR-LANG**; eng OCR unreadable | both | Section/marks table on p7–8 and p11. |
| `PCRT_GD_2026_RuleBook_09092026.pdf` | `7fd74dc392bf829bc491c538c6e5284aa10b2c160eb8a755f514c4fac10848a8` | MP Employees Selection Board (for MP Police HQ) | Constable (GD) Direct Recruitment Exam 2026: rulebook | PHQ letter 583/2026 dt 30.07.2026 | apply from 22.09.2026; exam from 19.11.2026 | W8 | REGISTRY-GAP → `madhya-pradesh-mpesb-police-constable-gd` | 8–10 | 32 (Chapter 3) | 6–8 | text layer **degraded** (legacy Devanagari font: conjuncts dropped); ~3.4k chars/p; Hindi | both (quote from page images, not the text layer) | 7,500 posts (700 SAF + 6,800 GD). |
| `Group2_SG4_Patwari_rect_test_2026_Rulebook_04082026_v2.pdf` | `4f9b4d5d011393fc280444628a1006ac940edbfe11ee0e7ba903d8da3f466bbc` | MP Employees Selection Board | Group-2 Sub-Group-4 Combined Recruitment Exam 2026 (+ Patwari special PwD recruitment, Ch. 1) | rulebook (no advt no.) | apply 04.08.2026–18.08.2026; exam from 22.09.2026 | W8 | REGISTRY-GAP → `madhya-pradesh-mpesb-group-2-sub-group-4` | 10 | 142 (Chapter 4) | 11 (+ dept tables 21–126; Patwari 3–8) | text layer **degraded** (legacy font); ~2.9k chars/p; Hindi | both (quote from page images) | |
| `5fb8cff2-63c7-401a-9cc7-1d7058eac51c.pdf` | `ab396eb0d066f11bb10d07ab602844acd7ed6cc11d38143de6f449175da63920` | Haryana Staff Selection Commission | Advertisement for CET Phase-II for Group-C posts | illegible (`??/2026`) | 2026 (dates illegible) | W8 (partial) | REGISTRY-GAP → `haryana-hssc-cet-group-c` | illegible | illegible | illegible | scanned; **page images are 219×465 px** (pdf-lib build, broken xref); **third-party watermark** (Adda247); unreadable at any OCR | neither | Not an official copy, and too low-resolution for any pack. This is the CET **Phase-II** posts advert, not the CET itself. |
| `Results-01-2025-Final-27-05-2026.pdf` | `8ff2621136ff314e09a79d3fc1495c11bb7d3b60f138f76c40dee7023cb07d53` | Central Selection Board of Constable, Bihar | Final selection list: Bihar Police Constable (19,838 posts) | 01/2025 | after PET 15.12.2025–11.03.2026 | W8 (no) | REGISTRY-GAP → `bihar-csbc-police-constable` | none | none | none | text in legacy Kruti Dev encoding (not Unicode); 209 p of roll lists | neither | A **result**, not a notification. W8 Bihar Police Constable stays uncovered. |
| `View_Enclosure.pdf` | `69282651fcb4047de39851dc691119253864b8119a3306d14f982fae49ffbd3e` | UP Public Service Commission | UP Judicial Service Civil Judge (Junior Division) Exam, 2026 | A-6/E-1/2026 | 20.11.2026; apply to 21.12.2026 | OTHER | `uttar-pradesh-judicial-service-civil-judge` | 2–4 | 6 (Form 2: prelim + main syllabus) | 1–3 | text; 6 dense 2-column pages; English clean, Hindi column in Kruti Dev (garbled) | both | This is **UPPSC PCS-J, not UPPSC PCS**. W3 UPPSC PCS is still uncovered. |
| `Goa-SSC-Group-C-Recruitment-2026-Notification.pdf` | `4fa59606d9ffa7351d3834eb30b91a9c3dd9d40ad1878be30fd12c48dca8eb07` | Goa Staff Selection Commission | Group 'C' posts (26 posts: LV/HV Driver, Sailor, Police Constable (Band/Cook/Sweeper), Barber, Dhobi, Waiter…) | Advt No. 5 of 2026 (No.1/198/2026-GSSC/1231) | 14.12.2026; last date 04.01.2027 | OTHER | REGISTRY-GAP → `goa-gssc-group-c-posts` | 34–41 | 34–39 (CBT-I/II), 39 (computer proficiency) | 1–30 (per post) | text; ~2.9k chars/p; English | both | Small Level-1/2 vacancies. |
| `NOTIFN-08GMS2026-2112202620261221200139.pdf` | `cff43ea851eae3fabaf068e64b70f830e7e599331aa92d82a3a3d2e3ab07021d` | Telangana PSC | Various Technical Posts (Technical Asst, Draughtsman, Sub-Overseer, Surveyor, Tracer, Asst Driller; 16 post codes) | 08/G/MS/2026 | 21.12.2026; apply 23.12.2026–20.01.2027; exam Apr 2027 | OTHER | REGISTRY-GAP → `telangana-tgpsc-technical-posts` | 26, 28 (Annexure II) | 26–29 (Annexure II) | 3–4 | text; ~3.0k chars/p; English | both | `telangana-assistant-engineer-aee-technical-officer` covers AE/AEE. It does not cover these diploma/ITI posts. |

**Duplicates.** All 24 sha256 values are distinct, and no two files carry the same advertisement number. One file duplicates something **outside** scope: the CTET file is byte-identical to the repo's existing `ctet-2026-ii` source.

## W3 / W7 / W8 coverage

| list | exam | file? |
|---|---|---|
| W3 | CTET (+ syllabus) | yes: `202605111250310617.pdf` (already ingested as the 2026 (II) eligibility source; Appendix I usable for syllabus) |
| W3 | UPPSC PCS | **no**: the only UPPSC file is PCS-J (`View_Enclosure.pdf`) |
| W3 | BPSC CCE | yes: 72nd Integrated CCE (scanned Hindi; scheme + eligibility; **syllabus PDF needed**) |
| W3 | RPSC RAS (+ syllabus) | **no** |
| W3 | MPPSC SSE (+ syllabus) | **no** |
| W3 | RBI Grade B Appendix II | yes, PY 2025 (`DEPRDSIM…pdf` p32–36). The repo already has the PY 2026 notice text |
| W7 | AFCAT | yes: AFCAT-01/2027 |
| W7 | Army Agniveer | **no** (Army officer entries TGC-145 / NCC-125 / TES-57 came instead; listed as OTHER) |
| W7 | IAF Agniveervayu | **no** |
| W7 | Navy Agniveer SSR/MR | **no** |
| W7 | Coast Guard CGEPT | **no** |
| W7 | RPF Constable/SI | **no** |
| W7 | RRB Paramedical | yes: CEN 05/2026 |
| W7 | RRB Ministerial & Isolated | yes: CEN 09/2026 "Isolated Categories" |
| W7 | SSC Selection Post | **no** |
| W7 | Delhi Police Constable | yes: SSC DP Constable (Exe) 2025 |
| W8 | UP Police Constable / SI | Constable **yes** (PRPB-B-18/2026); SI **no**. The SI file is the ministerial SI-Confidential / ASI cadre |
| W8 | Bihar Police Constable | **no**: only the final result of advt 01/2025 |
| W8 | Rajasthan Police Constable | **no** |
| W8 | MP Police Constable | yes: MPESB Constable (GD) 2026 rulebook |
| W8 | UPSSSC PET | yes: PET-2026 (16-Exam/2026) |
| W8 | HSSC CET | **no usable file**: the only HSSC file is an illegible third-party copy of the CET Phase-II posts advert |
| W8 | RSSB CET (Graduate, Senior Secondary) | **no** |
| W8 | BSSC Inter Level | yes: advt 02/23 (A) |
| W8 | MPESB Group-2 Sub-Group-4 | yes: 2026 rulebook |

Summary:
- **W3:** 3 of 6 have a file (CTET, BPSC CCE, RBI B App. II).
- **W7:** 4 of 10 (AFCAT, RRB Paramedical, RRB Isolated, Delhi Police Constable).
- **W8:** 5 of 9 exams, plus half of UP Police (UP Constable, MP Constable, UPSSSC PET, BSSC Inter, MPESB G2-SG4).

All of W8's 5 are scanned or degraded Hindi. Each needs `hin` OCR (tessdata_best `hin`, as in wave 6) or manual transcription before pack work.

## NEW-CYCLE list (exams already live), most valuable first

1. **BPSC CCE 72nd (Integrated)**, `bihar-bpsc-combined-competitive-examination-cce`. This is the active notice of a high-volume exam; `workbench/cycles` has it only as `expected`. It gives the notification date and eligibility. (Also on W3.)
2. **RBI Grade B PY 2025**, `rbi-grade-b`. The cycle exists already, so the only value is the W3 Appendix II text. The repo has the newer PY 2026 notice.
3. **CDS 2026 (II)**, `national-upsc-combined-defence-services-cds`. The cycle row is missing, but the cycle is past (exam 13.09.2026). It is worth only a historical cycle row plus an eligibility source.
4. **CTET September 2026**, `national-ctet-central-teacher-eligibility-test`. Not new: cycle 2026 (II) and this exact PDF are already in the repo.

## OTHER list: is each worth adding?

- **RBI Grade A (DR) General, PY 2026** (`rbi-grade-a`, REGISTRY-GAP). **Yes.** It is a new RBI officer entry, it fits the regulator cluster (RBI B / SEBI A / NABARD A), and the notice has a full App. II scheme + syllabus.
- **UPPSC PCS-J 2026** (`uttar-pradesh-judicial-service-civil-judge`, exists). **Yes, as a NEW-CYCLE of an existing slug.** The judiciary audience is large, and the notice has scheme + syllabus.
- **BPSC 33rd BJSE** (`bihar-judicial-service`, exists). **Maybe.** It is a cycle for an existing slug, but the notice is scanned Hindi and the detailed syllabus is separate.
- **Indian Army TGC-145 / NCC Special Entry 125 / TES-57** (REGISTRY-GAP). **Low.** These are SSB-only entries with no written exam, so there is no Study OS value. At most they are eligibility-only recruitment rows.
- **Goa SSC Group C, Advt 5/2026** (REGISTRY-GAP). **No.** It covers 26 small Level-1/2 posts (drivers, cooks, sailors) in a small state.
- **TGPSC Technical Posts 08/2026** (REGISTRY-GAP). **No.** These are niche diploma/ITI posts; at most a recruitment row under Telangana.

## Proposed target paths (usable files only)

| file | target |
|---|---|
| `202605111250310617.pdf` | `D:\GovtExamAgent\Resources\Notifications\national-ctet-central-teacher-eligibility-test\2026-ctet-september-bulletin.pdf` |
| `Notification for AFCAT 01 of 2027 Final.pdf` | `D:\GovtExamAgent\Resources\Notifications\national-afcat-air-force-common-admission-test\2027-afcat-01.pdf` |
| `RRB_Paramedical_Staff_2026_Notification_CEN_05_2026_e9db5fad6a2c7d5119ff28db0241ad5a.pdf` | `D:\GovtExamAgent\Resources\Notifications\national-rrb-paramedical-categories\2026-cen-05.pdf` |
| `CEN_09_2026_IsolatedCategory.pdf` | `D:\GovtExamAgent\Resources\Notifications\national-rrb-ministerial-isolated-categories\2026-cen-09-isolated.pdf` |
| `Notice_of_DPCE_2025.pdf` | `D:\GovtExamAgent\Resources\Notifications\national-ssc-delhi-police-constable-executive\2025-dp-constable-exe.pdf` |
| `english_notification.pdf` | `D:\GovtExamAgent\Resources\Notifications\national-upsc-combined-defence-services-cds\2026-cds-ii.pdf` |
| `DEPRDSIM10092053DBF9DFDDB224871984F58095857ED88.pdf` | `D:\GovtExamAgent\Resources\Notifications\rbi-grade-b\2025-grade-b-general-depr-dsim.pdf` |
| `DARODR04122026A37D848FD2444868BB31132061902C99-1.pdf` | `D:\GovtExamAgent\Resources\Notifications\rbi-grade-a\2026-grade-a-csg.pdf` |
| `Advertisement-Integrated-72th-CCE-PT_BPSC-20260505-p1euvo.pdf` | `D:\GovtExamAgent\Resources\Notifications\bihar-bpsc-combined-competitive-examination-cce\2026-72nd-cce.pdf` |
| `Advertisement-122026-33rd-BJSE_BPSC-20260223-82eskn.pdf` | `D:\GovtExamAgent\Resources\Notifications\bihar-judicial-service\2026-33rd-bjse.pdf` |
| `02_23A_Advt.pdf` | `D:\GovtExamAgent\Resources\Notifications\bihar-bssc-inter-level-combined-competitive-exam\2025-advt-02-23a.pdf` |
| `Notice_Constable_2026eb1b9005-fc79-4111-bc25-4b935dc60727.pdf` | `D:\GovtExamAgent\Resources\Notifications\uttar-pradesh-uppbpb-police-constable\2026-constable-civil-police.pdf` |
| `vig_17122026468041f3-100b-42af-b723-4af0beba2241.pdf` | `D:\GovtExamAgent\Resources\Notifications\uttar-pradesh-uppbpb-si-confidential-asi\2026-si-conf-asi-clerk-accounts.pdf` |
| `ViewPdf.pdf` | `D:\GovtExamAgent\Resources\Notifications\uttar-pradesh-upsssc-pet\2026-pet.pdf` |
| `PCRT_GD_2026_RuleBook_09092026.pdf` | `D:\GovtExamAgent\Resources\Notifications\madhya-pradesh-mpesb-police-constable-gd\2026-constable-gd-rulebook.pdf` |
| `Group2_SG4_Patwari_rect_test_2026_Rulebook_04082026_v2.pdf` | `D:\GovtExamAgent\Resources\Notifications\madhya-pradesh-mpesb-group-2-sub-group-4\2026-g2-sg4-rulebook.pdf` |
| `View_Enclosure.pdf` | `D:\GovtExamAgent\Resources\Notifications\uttar-pradesh-judicial-service-civil-judge\2026-pcs-j.pdf` |
| `Bilingual_Notification_for_TGC-145.pdf` | `D:\GovtExamAgent\Resources\Notifications\national-indian-army-tgc\2027-tgc-145.pdf` |
| `NOTIFICATION_FOR_NCC_SPL_ENTRY_125_MEN_COURSE_APR_2027.pdf` | `D:\GovtExamAgent\Resources\Notifications\national-indian-army-ncc-special-entry\2027-ncc-125.pdf` |
| `NOTIFICATION_OF_TES-57.pdf` | `D:\GovtExamAgent\Resources\Notifications\national-indian-army-tes\2027-tes-57.pdf` |
| `Goa-SSC-Group-C-Recruitment-2026-Notification.pdf` | `D:\GovtExamAgent\Resources\Notifications\goa-gssc-group-c-posts\2026-advt-05.pdf` |
| `NOTIFN-08GMS2026-2112202620261221200139.pdf` | `D:\GovtExamAgent\Resources\Notifications\telangana-tgpsc-technical-posts\2026-notifn-08.pdf` |

Not moved, because they are usable for neither pack: `5fb8cff2-…pdf` (illegible third-party HSSC copy) and `Results-01-2025-Final-27-05-2026.pdf` (Bihar constable result list).

Every REGISTRY-GAP slug above is a **proposal** in registry style. None exists in `public.exams`, and a migration would be needed before any pack uses one.
