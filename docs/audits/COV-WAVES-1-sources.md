# COV-WAVES-1 — sources, mapping tables and per-exam status (Wave 1–3)

Date: 2026-12-14. This covers three PRs: CAT-WAVES-1 (catalogue), PATTERN-DATA-5 (packs and the OPS-PHASE-2 plan) and
COV-WAVES-1 (coverage lists). Nothing was written live. The operator runs everything later (OPS-COV-WAVES-1).

## Sources used

- **Official notice text only.** Each source is `workbench/eligibility/sources/<slug>/<year>.txt`, which is `pdftotext`
  of the official PDF. The PDF's sha256 and official URL are in `<year>.manifest.json`, and the same PDF is the one
  under `D:\GovtExamAgent\Resources\Notifications` (by `pdf_filename`).
- **Page numbers** count form-feed chunks of the text, i.e. physical PDF pages. Line numbers (`L…`) are into `<year>.txt`.
- **UPSC question papers (owner decision D4).** For the CDS, NDA, CAPF (AC) and IFoS question counts, the notices
  are silent. The counts come from UPSC's own question papers (`www.upsc.gov.in/uploads/…`, the "This Test Booklet
  contains N items" line), recorded as `secondary_web` evidence in the packs. They were read from the scanned covers
  on 2026-12-14.
- **No other web source.** At first only `upsc.gov.in` was reachable. ssc.gov.in, rrbcdg.gov.in, ibps.in,
  sbi.co.in, opportunities.rbi.org.in, ctet.nic.in, ugcnet.nta.ac.in and the five state PSC hosts were all refused by
  the network allowlist (2026-12-14). No coaching site and no memory was used.
- **Linked syllabi.** Where a notice only links to its syllabus, the exam is BLOCKED-SOURCE and the document is listed
  under "PDF needed".

## Inventory (live, read-only, 2026-12-14)

Current cycle = `select_current_cycle` (CYC-SEL-1). Each phase is shown as `order:slug[sections]`.

| # | exam | registry slug | current cycle | phases [sections] | locked coverage | local notice (sha256 prefix) |
|---|---|---|---|---|---|---|
| 1 | RRB NTPC | `rrb-ntpc` | — (no cycle) | — | 0 | none |
| 2 | RRB Group D | `national-rrb-group-d-level-1` | 2025 completed `0f5fc515` | 1:cbt[0] | 0 | none |
| 3 | SBI PO | `sbi-po` | 2026 active `1be73194` | 1:prelims[0] · 2:mains[0] · 5:interview[0] | 0 | 2026 |
| 4 | IBPS Clerk | `national-ibps-clerk` | 2026 active `0aa358f1` | 1:prelims[0] · 2:mains[0] | 0 | 2026 |
| 5 | IBPS PO | `ibps-po` | 2026 active `5b96294f` | 1:prelims[0] · 2:mains[0] | 0 | 2026 (`9379acfc`) |
| 6a | IBPS RRB Officer Scale I | `national-ibps-rrb-officer-scale-i-ii-iii` | 2026 active `d09600b3` | 1:prelims[0] · 2:mains[0] · 3:single-exam[0] | 0 | 2026 |
| 6b | IBPS RRB Office Assistant | `national-ibps-rrb-office-assistant` | 2026 closed `663cee82` | 1:prelims[0] · 2:mains[0] | 0 | 2026 (same PDF as 6a) |
| 7 | SBI Clerk | `national-sbi-clerk-junior-associate` | 2026 active `fa8c053c` | none | 0 | 2026 |
| 8 | RBI Assistant | `national-rbi-assistant` | 2025 completed `d81f85a5` | 1:prelims[0] · 2:mains[0] | 0 | 2025 |
| 9 | RBI Grade B | `rbi-grade-b` | 2026 completed `0e74fc02` | 1:phase-i[4] · 2:phase-ii[0] · 3:interview[0] | 254 (84 placed, 170 not) | 2026 |
| 10 | CTET | `national-ctet-central-teacher-eligibility-test` | 2026 (II) closed `ba093f68` | 1:exam[0] | 0 | Feb 2026 bulletin = 2026 (I) |
| 11 | UPPSC PCS | `uttar-pradesh-uppsc-pcs` | placeholder (year NULL) `857761f3` | none | 0 | none |
| 12 | UPSC CDS | `national-upsc-combined-defence-services-cds` | 2027 (I) open `486c04fc` | 1:written-exam[0] | 0 | CDS-I 2027 |
| 13 | UPSC NDA | `national-upsc-national-defence-academy-naval-academy-nda-na` | 2027 (I) open `1a0e5abf` | 1:written-exam[0] | 0 | NDA-I 2027 |
| 14 | UPSC CAPF (AC) | `national-upsc-capf-assistant-commandant` | 2027 expected `107db569` | 1:written[0] | 0 | 2026 |
| 15 | UPSC IFoS | `national-upsc-indian-forest-service` | 2027 expected `39421a8c` | 1:cse-prelims[0] · 2:mains[0] | 0 | 2026 |
| 16 | BPSC CCE | `bihar-bpsc-combined-competitive-examination-cce` | placeholder `6993458a` | none | 0 | none |
| 17 | MPSC Rajyaseva | `maharashtra-mpsc-rajyaseva-maharashtra-civil-services` | placeholder `60e71b10` | none | 0 | none |
| 18 | RAS (RPSC) | `rajasthan-rpsc-rajasthan-administrative-service-ras` | placeholder `7cab71a9` | none | 0 | none |
| 19 | MPPSC State Service | `madhya-pradesh-mppsc-state-service-exam` | placeholder `5bc83da8` | none | 0 | none |
| 20 | UGC NET Paper 1 | `national-ugc-net` | 2026 (II) closed `1aaad65b` | 1:cbt[0] | 0 | Dec 2026 |
| 21 | SSC JE | `national-ssc-junior-engineer-je` | 2026 active `d84a4118` | 1:paper-i[0] · 2:paper-ii[0] | 0 | 2026 |
| 22 | RRB JE | `national-rrb-je-alp-technician` (combined) | 2026 active `91668b05` | none | 0 | none |
| 23 | RRB ALP | `national-rrb-je-alp-technician` (combined) | as 22 | none | 0 | none |

## Per-exam status

Status values:
- **DONE**: catalogue and coverage data are complete, and a pack exists where the PDF allows one.
- **UNPLACED-no-pack**: coverage lists are written, but the current cycle has no sections yet.
- **BLOCKED-\<reason\>**: the work could not be done for the reason given.

| # | exam | catalogue | pack | coverage | status |
|---|---|---|---|---|---|
| 1 | RRB NTPC | — | — | — | BLOCKED-SOURCE |
| 2 | RRB Group D | — | — | — | BLOCKED-SOURCE |
| 3 | SBI PO | — | mains ✓; prelims ✓ (D9: 1 mark per question, 40/30/30) | — | BLOCKED-SOURCE (syllabus) |
| 4 | IBPS Clerk | — | prelims ✓ mains ✓ | — | BLOCKED-SOURCE (syllabus) |
| 5 | IBPS PO | — | prelims ✓ mains ✓ | — | BLOCKED-SOURCE (syllabus) |
| 6 | IBPS RRB Officer Scale I + OA | — | 4 ✓ | — | BLOCKED-SOURCE (syllabus) |
| 7 | SBI Clerk | — | prelims ✓ mains ✓ (phases via OPS-PHASE-2) | — | BLOCKED-SOURCE (syllabus) |
| 8 | RBI Assistant | — | prelims ✓ mains ✓ | — | BLOCKED-SOURCE (syllabus) |
| 9 | RBI Grade B | — | BLOCKED (penalty and Phase I per-test counts not in the notice) | 170 rows wait for the pack | BLOCKED-SOURCE (handout) |
| 10 | CTET | ✓ 14 topics, 74 microtopics | 2026 (II) bulletin staged (FIX1 F5); pack BLOCKED-PACK-SEL-1 + subjects | ✓ 23 topics | BLOCKED-PACK-SEL-1 |
| 11 | UPPSC PCS | — | — | — | BLOCKED-SOURCE |
| 12 | UPSC CDS | none needed | ✓ 2027 (I) (counts from UPSC papers, D4) | ✓ 17 topics | DONE (17 to place) |
| 13 | UPSC NDA | ✓ 8 topics, 66 microtopics | ✓ 2027 (I) (counts from UPSC papers, D4; time null, "2½ Hours") | ✓ 19 topics | DONE (19 to place) |
| 14 | UPSC CAPF (AC) | none needed | ✓ 2027, pattern from the 2026 notice (D5) | ✓ 14 topics | DONE (13 to place; Grammar UNPLACED) |
| 15 | UPSC IFoS | none needed (CSE prelims tree) | ✓ 2027 prelims, pattern from the 2026 notice (D5) | ✓ 13 topics | DONE (13 to place) |
| 16–19 | BPSC, MPSC, RAS, MPPSC | — | — | — | BLOCKED-SOURCE |
| 20 | UGC NET Paper 1 | ✓ 10 topics, 47 microtopics (`teaching-research-aptitude`, FIX1 F5) | `2026-cbt` staged (D7 lifted) | ✓ 10 topics | DONE (dry run; awaiting operator) |
| 21 | SSC JE | ✓ 35 topics, 220 microtopics | paper-i, paper-ii HELD until PACK-SEL-1 (D2) | ✓ 49 topics, HELD (separate file) | BLOCKED-PACK-SEL-1 |
| 22–23 | RRB JE, RRB ALP | — | — | — | BLOCKED-SOURCE |

Banking (3–8): each notice defers its syllabus to an Information Handout or an "Acquaint Yourself" booklet
(INV-COV-WAVE1-01 Q1). The notices give section names only, so no topic is cited and nothing is covered.

## PDF needed (download into `D:\GovtExamAgent\Resources\Notifications`, then extract into `workbench/eligibility/sources/`)

| exam | document | unblocks |
|---|---|---|
| RRB NTPC | RRB CEN NTPC (Graduate) and CEN NTPC (Under Graduate) detailed notices, latest year (rrbcdg.gov.in / RRB regional sites) | syllabus, pack, cycle (`rrb-ntpc` has no cycle) |
| RRB Group D | RRB CEN Level-1 (Group D) detailed notice, latest year | syllabus, pack for the 2025 cycle |
| RRB JE / ALP | RRB CEN JE and CEN ALP detailed notices, 2026 | syllabus, pack; see the registry gap below |
| SBI PO | SBI PO 2026 (CRPD/PO/2026-27/09) Information Handout for the Preliminary and Main Examination | syllabus (Prelims per-section marks settled by D9; the handout would confirm them) |
| IBPS PO / Clerk / RRB | IBPS Information Handouts for CRP PO/MT-XVI, CRP CSA-XVI and CRP RRBs-XV | syllabus |
| SBI Clerk | SBI Junior Associates 2026 (CRPD/CR/2026-27/17) Information Handout | syllabus |
| RBI Assistant | RBI Assistant 2025 Information Handout | syllabus |
| RBI Grade B | RBI Officers Grade 'B' (DR) General 2026 Information Handouts, Phase I and Phase II | per-test counts, marks and time for Phase I; the negative-marking rule for both phases. The pack, and then the COV-RESECT-1 placement of the 170 rows |
| UPSC CAPF (AC) 2027 | the CAPF (AC) 2027 notice | replacing the carried-forward 2026 pattern (D5) |
| UPSC IFoS 2027 | the IFoS 2027 notice (prelims = CSE 2027 prelims) | replacing the carried-forward 2026 pattern (D5) |
| UPPSC, BPSC, MPSC, RPSC, MPPSC | each commission's latest combined state services notification with syllabus (uppsc.up.nic.in, bpsc.bih.nic.in, mpsc.gov.in, rpsc.rajasthan.gov.in, mppsc.mp.gov.in) | state subjects (L3), packs, coverage |

## Blocked-source pickup (FIX1 F5, 2026-12-14)

Worked in the brief's order and under the F3 rule. RBI Grade B, RRB and the state PSCs stayed parked.

| # | exam | what was tried | result | status change |
|---|---|---|---|---|
| 1 | IBPS PO, IBPS Clerk, IBPS RRB (Officer Scale I and OA) | www.ibps.in, for the CRP handouts | the connection closed mid-exchange on every try, and ibps.in is refused by the network policy | none: BLOCKED-SOURCE (syllabus) |
| 1 | SBI Clerk | sbi.bank.in careers pages | the pages answer (200) but are rendered by script: no handout link in the HTML, and the guessed document paths return 404 | none: BLOCKED-SOURCE (syllabus) |
| 1 | RBI Assistant | opportunities.rbi.org.in | answers with a bot challenge page only | none: BLOCKED-SOURCE (syllabus) |
| — | all five banking exams | — | IBPS, SBI and RBI handouts give the test names, counts and marks, never a topic-level syllabus. Every topic list on the web comes from a coaching site, and none reproduces an official syllabus document, so F3 admits none of them | the banking syllabus block is structural, not a download gap: the topic lines need an owner decision on a source |
| 2 | SBI PO prelims section marks | sbi.bank.in `/documents/77530/59067274/` | only the Mains handout (`02092026SBIPOMainsEnglish.pdf`, 200) answers; the Prelims handout is not on the official host. A copy is mirrored on a coaching site (bankersadda.com), but this is a pack field, so F3 rules it out | none: prelims stays BLOCKED (section marks absent) |
| 1–2 | IBPS PO, IBPS RRB, SBI PO (owner-supplied links, 2026-12-14) | the owner sent `Detailed-Notification_CRP-PO-XVI_Final_V1_30.06.2026.pdf`, `CRP-RRBs-XV-notification_Revised.pdf` and `CRP-RRBs-XIV_Final_AD-27.09.25.pdf` (www.ibps.in), and `18062026_1_Detailed_Adv.2026.pdf` (sbi.bank.in) | www.ibps.in resets every TLS connection from this session, so the three IBPS files could not be fetched. Two of them, PO XVI and RRBs XV, are the official URLs already staged as `ibps-po/2026` and `national-ibps-rrb-*/2026`, and those texts have no syllabus section and no topic list. RRBs XIV is the 2025 cycle and is not needed. The SBI file was fetched; its sha256 `22dd33b5…ffe7b509b` is identical to the staged `sbi-po/2026` notice. Its Prelims table (p.6) gives question counts 40/30/30 and durations of 20 minutes each, but only "Total Maximum Marks 100", with no marks per section | no change: banking BLOCKED-SOURCE (syllabus). SBI PO prelims stays blocked: the official notice has no per-section marks, and the pack would need them per section. Equal marks per question (40/30/30) would be an inference, so it waits for an owner decision, as D3 did for IBPS PO |
| 3 | CTET 2026 (II) | ctet.nic.in → the "CTET SEPT 2026 INFORMATION BULLETIN" (cdnbbsr.s3waas.gov.in, sha256 `c0a09066…b89b87d4`, 34 pages). The 22nd edition moved to 12–13 Dec 2026 (public notice of 14 Sep 2026, sha256 `a6f21bff…65978b3ef`) | staged on PATTERN-DATA-5 as `workbench/eligibility/sources/national-ctet-central-teacher-eligibility-test/2026-ii.*` (manifest, layout text, server text). The 23 coverage topics and every syllabus line are unchanged from the February bulletin: the syllabus pages match (548 lines each, 0.98 similarity). Pattern (server text p.9–10): two papers of 150 one-mark MCQs each, 2½ hours, no negative marking. Paper I has five compulsory sections of 30; Paper II has Child Development and Pedagogy 30, then **Mathematics and Science 60 OR Social Studies/Social Science 60**, then Language I 30 and Language II 30, with each language picked from 27 | UNPLACED-no-pack → **BLOCKED-PACK-SEL-1**. Paper II's either/or section and the language choice are electives, the same gap as SSC JE (D2). There are also no live subjects for science, social science or any language but English. No pack is authored until PACK-SEL-1 lands and those subjects are decided |
| 4 | UGC NET Paper 1 | the notice (p.44 L675) names `https://www.ugcnetonline.in/syllabus-new.php` as the only syllabus source. The owner allowed that host (2026-12-14), and its Paper-I English PDF (`showPdf.php?p1=NTA_All_R_Syllabus/00-Paper-I/Paper-I_English.pdf`, sha256 `222d54ea…8dd919`, 4 pages, UGC NET Bureau, code 00) was fetched | staged as `workbench/eligibility/sources/national-ugc-net/paper-i-syllabus.*`. CAT-WAVES-1 adds `teaching-research-aptitude`: 10 unit topics and 47 microtopics, each citing its syllabus line. PATTERN-DATA-5 moves `national-ugc-net/2026-cbt.json` back to staging. Coverage: 10 rows on Paper I | BLOCKED-SOURCE (syllabus) → **DONE** in data (D7 lifted); live after the operator runs CAT, the pack and COV |

## Source rule (FIX1 F3, locked 2026-12-14)

- **`secondary_web` is for syllabus text only.** It may support a topic or microtopic line, and only where no official
  copy is reachable. It never supports a pack field: question counts, marks, negative marking, durations or
  sections.
- **Coaching-institute sites.** Allowed only if they reproduce the official syllabus verbatim and cite it. The
  official document they cite is recorded with the line.
- **Tagging.** Every catalogue or coverage line citing `secondary_web` is tagged in its data file
  (`secondary_web_lines` in `workbench/catalogs/cov_waves_1_topics.json`, `source_kind` on the item in
  `workbench/catalogs/cat_waves_1_topics.json`). It is also listed in the table below.

### secondary_web lines

| exam | line (subject › topic) | URL | official document it cites |
|---|---|---|---|
| — | none: every catalogue and coverage line in this run cites an official notice or syllabus | — | — |

## REGISTRY-GAP and registry notes (to INV-REG-DUP-01, D8)

- **REGISTRY-GAP: RRB JE and RRB ALP.** Neither has an exam of its own. There is one combined
  `national-rrb-je-alp-technician`. Its 2026 cycle has no phases.
- **`rrb-ntpc`** has no cycle. OPS-PHASE-2 plans none for it, because there is no notice to cite.
- **Duplicate-looking state slugs.** Each of these needs a registry decision before any state PSC work:
  - UP: `uttar-pradesh-uppsc-pcs` and `uttar-pradesh-combined-state-upper-subordinate-services-pcs`.
  - Rajasthan: `rajasthan-rpsc-rajasthan-administrative-service-ras` and `rajasthan-ras-rts-combined-competitive-exam`.
  - MP: `madhya-pradesh-mppsc-state-service-exam` and `madhya-pradesh-state-service-examination`.
  - Maharashtra: `maharashtra-mpsc-rajyaseva-maharashtra-civil-services` and
    `maharashtra-state-services-main-examination`.

  Every one of them has only a year-less placeholder cycle.

## Owner decisions (2026-12-14)

| # | decision | done in |
|---|---|---|
| D1 | CAT-WAVES-1 catalogue accepted as is; all 6 subjects load live | operator (CAT-WAVES-1 runbook); no change |
| D2 | SSC JE packs held out of staging: three plain branch sections would put Civil + Electrical + Mechanical in one full mock. PACK-SEL-1 first (section `selection_kind` = elective / qualifying in the pack format; also the CGL Tier II Statistics / Paper-III gap). JE coverage loads after | PATTERN-DATA-5: packs moved to `workbench/pattern/held/`. COV-WAVES-1: JE list moved to `workbench/catalogs/cov_waves_1_held_ssc_je.json`. **Lifted by PACK-SEL-1 (2026-12-23):** packs back in `workbench/pattern/packs/` with elective branch sections (group `branch`); JE list now `workbench/catalogs/cov_ssc_je_1_topics.json` (ticket COV-SSC-JE-1). The CGL Tier II part is not done (PACK-SEL-1 E7) |
| D3 | IBPS PO prelims: the equal-marks quarter penalty is accepted (the notice gives no other rule) | PATTERN-DATA-5 runbook; pack unchanged |
| D4 | CDS / NDA question counts from UPSC's own previous question papers on upsc.gov.in | PATTERN-DATA-5: CDS (I) and NDA & NA (I) 2027 packs. Counts from the CDS (II) 2026 and NDA & NA (II) 2026 papers |
| D5 | CAPF (AC) / IFoS: the 2026 pattern carried forward to the 2027 cycle, noted "pattern from 2026 notice"; re-check when the 2027 notice lands | PATTERN-DATA-5: pack format gains optional `cycle.pattern_from_year`; CAPF and IFoS 2027 packs |
| D6 | Loose mappings accepted: CDS statistics → statistics topics; CTET arithmetic → Number System; current-events lines left to the current-affairs module | coverage lists unchanged |
| D7 | UGC NET pack held until `teaching-research-aptitude` exists (needs the UGC Paper-I syllabus PDF) | PATTERN-DATA-5: pack moved to `workbench/pattern/held/` |
| D8 | The combined RRB JE/ALP slug and the duplicate state-PSC slugs go to an investigation, **INV-REG-DUP-01**, before any state or RRB work | recorded here; INV-REG-DUP-01 is a separate ticket. No state or RRB work proceeds until it closes |
| D9 | SBI PO 2026 prelims section marks: 1 mark per question (English 40, Quantitative Aptitude 30, Reasoning Ability 30). The notice (p.7) gives the counts and "Total Maximum Marks 100" but no marks per section | PATTERN-DATA-5: `sbi-po/2026-prelims.json` written; each marks entry quotes its section row |

Pattern details that follow from D4/D5:

- **NDA General Ability Test is two sections** (FIX1 F1): Part A — English (items 1–50, 200 marks,
  `english-language`) and Part B — General Knowledge (items 51–150, 400 marks, `general-knowledge`). The marks are
  from the notice scheme; the item split is from the NDA & NA (II) 2026 GAT paper (p.7, item 50; p.9, "PART - B 51.").
- **NDA durations are 150 minutes per paper** ("2½ Hours"; the linter reads vulgar fractions, FIX1 F2).
- **Question-paper values are `official_document` evidence** (FIX1 F3): upsc.gov.in url, sha256 and page. They are
  not `secondary_web`.
- **CAPF Grammar is UNPLACED.** Paper II (descriptive) is the only section that maps `english-language`, and W1
  keeps a non-descriptive topic off a descriptive section.
- **CDS follows the IMA/INA/AFA scheme.** OTA candidates sit English and GK only.

## Decisions taken in this run (repo-grounded, not new product decisions)

- **Banking pack subjects.**
  - GA sections: `general-knowledge` primary, with `banking` and `financial-awareness` as secondaries. This is
    the W2 pattern of the SEBI GA section.
  - "Reasoning & Computer Aptitude": GIR with `computer-knowledge` secondary.
  - Descriptive English: an `english-language` descriptive section.
- **SSC JE branches.** Parts A, B and C (Civil / Electrical / Mechanical) are three plain sections. The pack format
  has no elective flag, the same as the UPSC mains optionals, so a full mock would include all three. Superseded
  by D2: held for PACK-SEL-1.
- **Out of scope.**
  - SSC JE Parts D–G (IMD Scientific Assistant and JE Telecom).
  - The RRB Mains Hindi test (4b).
  - Qualifying language tests and interviews.
- **New subjects are named by slug.** UGC NET and SSC JE packs name the CAT-WAVES-1 subjects with `subject_slug`,
  which the importer resolves at stage time. The CAT-WAVES-1 run therefore comes first.
- **CTET arithmetic.** "Addition and Subtraction", "Multiplication" and "Division" map to quantitative-aptitude ›
  Number System, not Simplification.
- **CDS Statistics.** Maps to the `statistics` subject by exact topic name ("Collection, Classification and
  Presentation of Data", "Measures of Central Tendency"). Note that subject is pitched at degree level.
- **Current events are not covered.** There is no current-affairs topic; the CA module serves them. These lines are
  listed as unmapped (NDA, CDS, CAPF).


## CTET (Central Teacher Eligibility Test) February 2026 (`national-ctet-central-teacher-eligibility-test`)

Source: `workbench/eligibility/sources/national-ctet-central-teacher-eligibility-test/2026.txt`.


### Mapping

| paper | official line | citation | maps to | how |
|---|---|---|---|---|
| Paper I | Child Development (Primary School Child) | national-ctet-central-teacher-eligibility-test/2026.txt p.14 L593: Child Development (Primary School Child) | child-development-pedagogy › Child Development | new |
| Paper I | Concept of Inclusive education and understanding children with special needs | national-ctet-central-teacher-eligibility-test/2026.txt p.14 L610: Concept of Inclusive education and understanding children with special needs | child-development-pedagogy › Concept of Inclusive education and understanding children with special needs | new |
| Paper I | Learning and Pedagogy | national-ctet-central-teacher-eligibility-test/2026.txt p.14 L614: Learning and Pedagogy | child-development-pedagogy › Learning and Pedagogy | new |
| Paper I | Pedagogical issues | national-ctet-central-teacher-eligibility-test/2026.txt p.15 L645: Pedagogical issues | child-development-pedagogy › Pedagogy of Mathematics | new |
| Paper I | Pedagogical Issues | national-ctet-central-teacher-eligibility-test/2026.txt p.15 L669: Pedagogical Issues | child-development-pedagogy › Pedagogy of Environmental Studies | new |
| Paper I | Pedagogy of Language Development | national-ctet-central-teacher-eligibility-test/2026.txt p.15 L688: Pedagogy of Language Development | child-development-pedagogy › Pedagogy of Language | new |
| Paper II | Child Development(Elementary School Child) | national-ctet-central-teacher-eligibility-test/2026.txt p.17 L728: Child Development(Elementary School Child) | child-development-pedagogy › Child Development | new |
| Paper II | Concept of Inclusive education and understanding children with special needs | national-ctet-central-teacher-eligibility-test/2026.txt p.17 L745: Concept of Inclusive education and understanding children with special needs | child-development-pedagogy › Concept of Inclusive education and understanding children with special needs | new |
| Paper II | Learning and Pedagogy | national-ctet-central-teacher-eligibility-test/2026.txt p.17 L750: Learning and Pedagogy | child-development-pedagogy › Learning and Pedagogy | new |
| Paper II | Pedagogical issues | national-ctet-central-teacher-eligibility-test/2026.txt p.18 L788: Pedagogical issues | child-development-pedagogy › Pedagogy of Mathematics | new |
| Paper II | Pedagogical issues | national-ctet-central-teacher-eligibility-test/2026.txt p.18 L812: Pedagogical issues | child-development-pedagogy › Pedagogy of Science | new |
| Paper II | Pedagogical issues | national-ctet-central-teacher-eligibility-test/2026.txt p.20 L885: Pedagogical issues | child-development-pedagogy › Pedagogy of Social Studies | new |
| Paper II | Pedagogy of Language Development | national-ctet-central-teacher-eligibility-test/2026.txt p.20 L899: Pedagogy of Language Development | child-development-pedagogy › Pedagogy of Language | new |
| Paper I | Family and Friends | national-ctet-central-teacher-eligibility-test/2026.txt p.15 L657: Family and Friends | environmental-studies › Family and Friends | new |
| Paper I | Food | national-ctet-central-teacher-eligibility-test/2026.txt p.15 L664: Food | environmental-studies › Food | new |
| Paper I | Shelter | national-ctet-central-teacher-eligibility-test/2026.txt p.15 L665: Shelter | environmental-studies › Shelter | new |
| Paper I | Water | national-ctet-central-teacher-eligibility-test/2026.txt p.15 L666: Water | environmental-studies › Water | new |
| Paper I | Travel | national-ctet-central-teacher-eligibility-test/2026.txt p.15 L667: Travel | environmental-studies › Travel | new |
| Paper I | Things We Make and Do | national-ctet-central-teacher-eligibility-test/2026.txt p.15 L668: Things We Make and Do | environmental-studies › Things We Make and Do | new |
| Paper I | Geometry | national-ctet-central-teacher-eligibility-test/2026.txt p.14 L629: Geometry | quantitative-aptitude › Geometry and Mensuration | equivalent |
| Paper I | Shapes & Spatial Understanding | national-ctet-central-teacher-eligibility-test/2026.txt p.14 L630: Shapes & Spatial Understanding | quantitative-aptitude › Geometry and Mensuration | equivalent |
| Paper I | Solids around Us | national-ctet-central-teacher-eligibility-test/2026.txt p.14 L631: Solids around Us | quantitative-aptitude › Geometry and Mensuration | equivalent |
| Paper I | Numbers | national-ctet-central-teacher-eligibility-test/2026.txt p.14 L632: Numbers | quantitative-aptitude › Number System | equivalent |
| Paper I | Addition and Subtraction | national-ctet-central-teacher-eligibility-test/2026.txt p.14 L633: Addition and Subtraction | quantitative-aptitude › Number System | equivalent |
| Paper I | Multiplication | national-ctet-central-teacher-eligibility-test/2026.txt p.14 L634: Multiplication | quantitative-aptitude › Number System | equivalent |
| Paper I | Division | national-ctet-central-teacher-eligibility-test/2026.txt p.14 L635: Division | quantitative-aptitude › Number System | equivalent |
| Paper I | Measurement | national-ctet-central-teacher-eligibility-test/2026.txt p.14 L636: Measurement | quantitative-aptitude › Geometry and Mensuration | equivalent |
| Paper I | Volume | national-ctet-central-teacher-eligibility-test/2026.txt p.15 L641: Volume | quantitative-aptitude › Geometry and Mensuration | equivalent |
| Paper I | Data Handling | national-ctet-central-teacher-eligibility-test/2026.txt p.15 L642: Data Handling | quantitative-aptitude › Data Interpretation | equivalent |
| Paper II | Number System | national-ctet-central-teacher-eligibility-test/2026.txt p.17 L767: Number System | quantitative-aptitude › Number System | exact |
| Paper II | Knowing our Numbers | national-ctet-central-teacher-eligibility-test/2026.txt p.17 L769: Knowing our Numbers | quantitative-aptitude › Number System | equivalent |
| Paper II | Playing with Numbers | national-ctet-central-teacher-eligibility-test/2026.txt p.17 L770: Playing with Numbers | quantitative-aptitude › Number System | equivalent |
| Paper II | Whole Numbers | national-ctet-central-teacher-eligibility-test/2026.txt p.17 L771: Whole Numbers | quantitative-aptitude › Number System | equivalent |
| Paper II | Negative Numbers and Integers | national-ctet-central-teacher-eligibility-test/2026.txt p.17 L772: Negative Numbers and Integers | quantitative-aptitude › Number System | equivalent |
| Paper II | Fractions | national-ctet-central-teacher-eligibility-test/2026.txt p.17 L773: Fractions | quantitative-aptitude › Number System | equivalent |
| Paper II | Algebra | national-ctet-central-teacher-eligibility-test/2026.txt p.17 L774: Algebra | quantitative-aptitude › Algebra | exact |
| Paper II | Introduction to Algebra | national-ctet-central-teacher-eligibility-test/2026.txt p.17 L775: Introduction to Algebra | quantitative-aptitude › Algebra | equivalent |
| Paper II | Ratio and Proportion | national-ctet-central-teacher-eligibility-test/2026.txt p.17 L776: Ratio and Proportion | quantitative-aptitude › Ratio and Proportion | exact |
| Paper II | Geometry | national-ctet-central-teacher-eligibility-test/2026.txt p.18 L780: Geometry | quantitative-aptitude › Geometry and Mensuration | equivalent |
| Paper II | Basic geometrical ideas (2-D) | national-ctet-central-teacher-eligibility-test/2026.txt p.18 L781: Basic geometrical ideas (2-D) | quantitative-aptitude › Geometry and Mensuration | equivalent |
| Paper II | Understanding Elementary Shapes (2-D and 3-D) | national-ctet-central-teacher-eligibility-test/2026.txt p.18 L782: Understanding Elementary Shapes (2-D and 3-D) | quantitative-aptitude › Geometry and Mensuration | equivalent |
| Paper II | Symmetry: (reflection) | national-ctet-central-teacher-eligibility-test/2026.txt p.18 L783: Symmetry: (reflection) | quantitative-aptitude › Geometry and Mensuration | equivalent |
| Paper II | Construction (using Straight edge Scale, protractor, compasses) | national-ctet-central-teacher-eligibility-test/2026.txt p.18 L784: Construction (using Straight edge Scale, protractor, compasses) | quantitative-aptitude › Geometry and Mensuration | equivalent |
| Paper II | Mensuration | national-ctet-central-teacher-eligibility-test/2026.txt p.18 L785: Mensuration | quantitative-aptitude › Geometry and Mensuration | equivalent |
| Paper II | Data handling | national-ctet-central-teacher-eligibility-test/2026.txt p.18 L786: Data handling | quantitative-aptitude › Data Interpretation | equivalent |
| Paper II | Food | national-ctet-central-teacher-eligibility-test/2026.txt p.18 L799: Food | general-knowledge › General Science | equivalent |
| Paper II | Materials | national-ctet-central-teacher-eligibility-test/2026.txt p.18 L803: Materials | general-knowledge › General Science | equivalent |
| Paper II | The World of the Living | national-ctet-central-teacher-eligibility-test/2026.txt p.18 L805: The World of the Living | general-knowledge › General Science | equivalent |
| Paper II | Moving Things People and Ideas | national-ctet-central-teacher-eligibility-test/2026.txt p.18 L806: Moving Things People and Ideas | general-knowledge › General Science | equivalent |
| Paper II | How things work | national-ctet-central-teacher-eligibility-test/2026.txt p.18 L807: How things work | general-knowledge › General Science | equivalent |
| Paper II | Natural Phenomena | national-ctet-central-teacher-eligibility-test/2026.txt p.18 L810: Natural Phenomena | general-knowledge › General Science | equivalent |
| Paper II | Natural Resources | national-ctet-central-teacher-eligibility-test/2026.txt p.18 L811: Natural Resources | general-knowledge › General Science | equivalent |
| Paper II | When, Where and How | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L833: When, Where and How | general-knowledge › History | equivalent |
| Paper II | The Earliest Societies | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L834: The Earliest Societies | general-knowledge › History | equivalent |
| Paper II | The First Farmers and Herders | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L835: The First Farmers and Herders | general-knowledge › History | equivalent |
| Paper II | The First Cities | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L836: The First Cities | general-knowledge › History | equivalent |
| Paper II | Early States | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L837: Early States | general-knowledge › History | equivalent |
| Paper II | New Ideas | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L838: New Ideas | general-knowledge › History | equivalent |
| Paper II | the first Empire | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L839: the first Empire | general-knowledge › History | equivalent |
| Paper II | Contacts with Distant lands | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L840: Contacts with Distant lands | general-knowledge › History | equivalent |
| Paper II | Political Developments | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L841: Political Developments | general-knowledge › History | equivalent |
| Paper II | Culture and Science | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L842: Culture and Science | general-knowledge › History | equivalent |
| Paper II | New Kings and Kingdoms | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L843: New Kings and Kingdoms | general-knowledge › History | equivalent |
| Paper II | Sultans of Delhi | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L844: Sultans of Delhi | general-knowledge › History | equivalent |
| Paper II | Architecture | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L845: Architecture | general-knowledge › History | equivalent |
| Paper II | Creation of an Empire | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L846: Creation of an Empire | general-knowledge › History | equivalent |
| Paper II | Social Change | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L847: Social Change | general-knowledge › History | equivalent |
| Paper II | Regional Cultures | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L848: Regional Cultures | general-knowledge › History | equivalent |
| Paper II | The Establishment of Company Power | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L849: The Establishment of Company Power | general-knowledge › History | equivalent |
| Paper II | Rural Life and Society | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L850: Rural Life and Society | general-knowledge › History | equivalent |
| Paper II | Colonialism and Tribal Societies | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L851: Colonialism and Tribal Societies | general-knowledge › History | equivalent |
| Paper II | The Revolt of 1857-58 | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L852: The Revolt of 1857-58 | general-knowledge › History | equivalent |
| Paper II | Women and reform | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L853: Women and reform | general-knowledge › History | equivalent |
| Paper II | Challenging the Caste System | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L854: Challenging the Caste System | general-knowledge › History | equivalent |
| Paper II | The Nationalist Movement | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L855: The Nationalist Movement | general-knowledge › History | equivalent |
| Paper II | India After Independence | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L856: India After Independence | general-knowledge › History | equivalent |
| Paper II | History | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L832: History | general-knowledge › History | exact |
| Paper II | Geography | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L858: Geography | general-knowledge › Geography | exact |
| Paper II | Geography as a social study and as a science | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L859: Geography as a social study and as a science | general-knowledge › Geography | equivalent |
| Paper II | Planet: Earth in the solar system | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L860: Planet: Earth in the solar system | general-knowledge › Geography | equivalent |
| Paper II | Globe | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L861: Globe | general-knowledge › Geography | equivalent |
| Paper II | Environment in its totality: natural and human environment | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L862: Environment in its totality: natural and human environment | general-knowledge › Geography | equivalent |
| Paper II | Air | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L863: Air | general-knowledge › Geography | equivalent |
| Paper II | Water | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L864: Water | general-knowledge › Geography | equivalent |
| Paper II | Human Environment: settlement, transport and communication | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L865: Human Environment: settlement, transport and communication | general-knowledge › Geography | equivalent |
| Paper II | Resources: Types-Natural and Human | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L866: Resources: Types-Natural and Human | general-knowledge › Geography | equivalent |
| Paper II | Agriculture | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L867: Agriculture | general-knowledge › Geography | equivalent |
| Paper II | Social and Political Life | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L870: Social and Political Life | general-knowledge › Indian Polity and Constitution | equivalent |
| Paper II | Government | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L872: Government | general-knowledge › Indian Polity and Constitution | equivalent |
| Paper II | Local Government | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L873: Local Government | general-knowledge › Indian Polity and Constitution | equivalent |
| Paper II | Democracy | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L875: Democracy | general-knowledge › Indian Polity and Constitution | equivalent |
| Paper II | State Government | national-ctet-central-teacher-eligibility-test/2026.txt p.19 L876: State Government | general-knowledge › Indian Polity and Constitution | equivalent |
| Paper II | The Constitution | national-ctet-central-teacher-eligibility-test/2026.txt p.20 L880: The Constitution | general-knowledge › Indian Polity and Constitution | equivalent |
| Paper II | Parliamentary Government | national-ctet-central-teacher-eligibility-test/2026.txt p.20 L881: Parliamentary Government | general-knowledge › Indian Polity and Constitution | equivalent |
| Paper II | The Judiciary | national-ctet-central-teacher-eligibility-test/2026.txt p.20 L882: The Judiciary | general-knowledge › Indian Polity and Constitution | equivalent |
| Paper II | Social Justice and the Marginalised | national-ctet-central-teacher-eligibility-test/2026.txt p.20 L883: Social Justice and the Marginalised | general-knowledge › Indian Polity and Constitution | equivalent |

### Unmapped (no live equivalent, no locked new subject)

- Weight — national-ctet-central-teacher-eligibility-test/2026.txt p.14 L637: Weight: Primary measurement of weight; no live QA topic covers units/measurement of mass
- Time — national-ctet-central-teacher-eligibility-test/2026.txt p.14 L638: Time: Primary-level time reading/duration; only a microtopic (Clocks and calendars) exists, no clearly equivalent top-level topic
- Patterns — national-ctet-central-teacher-eligibility-test/2026.txt p.15 L643: Patterns: Shape and number patterns for classes I-V; no clearly equivalent live topic (Number System has only number-series microtopics)
- Money — national-ctet-central-teacher-eligibility-test/2026.txt p.15 L644: Money: Money/currency handling for classes I-V; no live QA topic equivalent
- Diversity — national-ctet-central-teacher-eligibility-test/2026.txt p.19 L871: Diversity: Sociology of diversity; not polity and no live sociology/society topic
- Making a Living — national-ctet-central-teacher-eligibility-test/2026.txt p.19 L874: Making a Living: Livelihoods/social studies theme; no clearly equivalent live topic
- Understanding Media — national-ctet-central-teacher-eligibility-test/2026.txt p.19 L877: Understanding Media: Media and society theme; no clearly equivalent live topic
- Unpacking Gender — national-ctet-central-teacher-eligibility-test/2026.txt p.19 L878: Unpacking Gender: Gender studies theme; no clearly equivalent live topic

### Spot checks (verbatim)

- **Child Development** — national-ctet-central-teacher-eligibility-test/2026.txt p.14 L594: Child Development: "Concept of development and its relationship with learning"
- **Things We Make and Do** — national-ctet-central-teacher-eligibility-test/2026.txt p.15 L668: Things We Make and Do: "vi. Things We Make and Do"
- **Pedagogy of Science** — national-ctet-central-teacher-eligibility-test/2026.txt p.18 L813: Pedagogy of Science: "Nature & Structure of Sciences"

## NDA & NA Examination (I), 2027 (`national-upsc-national-defence-academy-naval-academy-nda-na`)

Source: `workbench/eligibility/sources/national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt`.


### Mapping

| paper | official line | citation | maps to | how |
|---|---|---|---|---|
| Mathematics | ALGEBRA | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.20 L1111: Paper-I Mathematics — ALGEBRA | mathematics-senior-secondary › Algebra | new |
| Mathematics | MATRICES AND DETERMINANTS | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.21 L1127: Paper-I Mathematics — MATRICES AND DETERMINANTS | mathematics-senior-secondary › Matrices and Determinants | new |
| Mathematics | TRIGONOMETRY | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.21 L1134: Paper-I Mathematics — TRIGONOMETRY | mathematics-senior-secondary › Trigonometry | new |
| Mathematics | ANALYTICAL GEOMETRY OF TWO AND THREE DIMENSIONS | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.21 L1141: Paper-I Mathematics — ANALYTICAL GEOMETRY OF TWO AND THREE DIMENSIONS | mathematics-senior-secondary › Analytical Geometry of Two and Three Dimensions | new |
| Mathematics | DIFFERENTIAL CALCULUS | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.21 L1151: Paper-I Mathematics — DIFFERENTIAL CALCULUS | mathematics-senior-secondary › Differential Calculus | new |
| Mathematics | INTEGRAL CALCULUS AND DIFFERENTIAL EQUATIONS | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.21 L1162: Paper-I Mathematics — INTEGRAL CALCULUS AND DIFFERENTIAL EQUATIONS | mathematics-senior-secondary › Integral Calculus and Differential Equations | new |
| Mathematics | VECTOR ALGEBRA | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.21 L1174: Paper-I Mathematics — VECTOR ALGEBRA | mathematics-senior-secondary › Vector Algebra | new |
| Mathematics | STATISTICS AND PROBABILITY | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.22 L1186: Paper-I Mathematics — STATISTICS AND PROBABILITY | mathematics-senior-secondary › Statistics and Probability | new |
| General Ability Test | Grammar and usage | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.22 L1214: Paper-II Part 'A'—ENGLISH | english-language › Grammar | equivalent |
| General Ability Test | vocabulary | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.22 L1214: Paper-II Part 'A'—ENGLISH | english-language › Vocabulary | exact |
| General Ability Test | comprehension | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.22 L1214: Paper-II Part 'A'—ENGLISH | english-language › Reading Comprehension | equivalent |
| General Ability Test | cohesion in extended text | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.22 L1214: Paper-II Part 'A'—ENGLISH | english-language › Cloze Test | equivalent |
| General Ability Test | Section 'A' (Physics) | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.22 L1230: Paper-II Part 'B'—GENERAL KNOWLEDGE | general-knowledge › General Science | equivalent |
| General Ability Test | Section 'B' (Chemistry) | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.23 L1263: Paper-II Part 'B'—GENERAL KNOWLEDGE | general-knowledge › General Science | equivalent |
| General Ability Test | Section 'C' (General Science) | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.23 L1285: Paper-II Part 'B'—GENERAL KNOWLEDGE | general-knowledge › General Science | equivalent |
| General Ability Test | A broad survey of Indian History, with emphasis on Culture and Civilisation | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.24 L1306: Paper-II Part 'B'—GENERAL KNOWLEDGE | general-knowledge › History | equivalent |
| General Ability Test | Freedom Movement in India | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.24 L1308: Paper-II Part 'B'—GENERAL KNOWLEDGE | general-knowledge › History | equivalent |
| General Ability Test | Elementary study of Indian Constitution and Administration | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.24 L1310: Paper-II Part 'B'—GENERAL KNOWLEDGE | general-knowledge › Indian Polity and Constitution | equivalent |
| General Ability Test | Elementary knowledge of Five Year Plans of India | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.24 L1312: Paper-II Part 'B'—GENERAL KNOWLEDGE | general-knowledge › Indian Economy | equivalent |
| General Ability Test | Panchayati Raj, Co-operatives and Community Development | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.24 L1314: Paper-II Part 'B'—GENERAL KNOWLEDGE | general-knowledge › Indian Polity and Constitution | equivalent |
| General Ability Test | Bhoodan, Sarvodaya, National Integration and Welfare State, Basic Teachings of Mahatma Gandhi | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.24 L1316: Paper-II Part 'B'—GENERAL KNOWLEDGE | general-knowledge › History | equivalent |
| General Ability Test | Forces shaping the modern world; Renaissance ... French Revolution, Industrial Revolution and Russian Revolution | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.24 L1319: Paper-II Part 'B'—GENERAL KNOWLEDGE | general-knowledge › History | equivalent |
| General Ability Test | Concept of one World, United Nations, Panchsheel ... Role of India in the present world | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.24 L1321: Paper-II Part 'B'—GENERAL KNOWLEDGE | general-knowledge › International Relations | equivalent |
| General Ability Test | Section 'E' (Geography) | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.24 L1326: Paper-II Part 'B'—GENERAL KNOWLEDGE | general-knowledge › Geography | equivalent |
| General Ability Test | Current important world events | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.24 L1350: Paper-II Part 'B'—GENERAL KNOWLEDGE | general-knowledge › International Relations | equivalent |
| General Ability Test | Prominent personalities—both Indian and International including those connected with cultural activities and sports | national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.24 L1352: Paper-II Part 'B'—GENERAL KNOWLEDGE | general-knowledge › Miscellaneous | equivalent |

### Unmapped (no live equivalent, no locked new subject)

- Knowledge of Important events that have happened in India in the recent years — national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.24 L1349: Part 'B' Section 'F' (Current Events): No live current-affairs/national-events topic in general-knowledge (or any listed subject); world events and personalities lines are mapped separately.

### Spot checks (verbatim)

- **Matrices and Determinants** — national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.21 L1130: MATRICES AND DETERMINANTS: "Adjoint and inverse of a square matrix, Applications-"
- **Vector Algebra** — national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.21 L1177: VECTOR ALGEBRA: "Unit and null vectors, addition of vectors, scalar multiplication of a vector, scalar"
- **english-language (Part A)** — national-upsc-national-defence-academy-naval-academy-nda-na/2027.txt p.22 L1214: Part 'A'—ENGLISH: "aspects like: Grammar and usage, vocabulary, comprehension and cohesion in"

## Combined Defence Services Examination (I), 2027 (`national-upsc-combined-defence-services-cds`)

Source: `workbench/eligibility/sources/national-upsc-combined-defence-services-cds/2027.txt`.


### Mapping

| paper | official line | citation | maps to | how |
|---|---|---|---|---|
| English | understanding of English | national-upsc-combined-defence-services-cds/2027.txt p.23 L1284: ENGLISH (Code No. 11) | english-language › Reading Comprehension | equivalent |
| English | workmanlike use of words | national-upsc-combined-defence-services-cds/2027.txt p.23 L1285: ENGLISH (Code No. 11) | english-language › Vocabulary | equivalent |
| General Knowledge | matters of everyday observation and experience in their scientific aspects | national-upsc-combined-defence-services-cds/2027.txt p.23 L1290: GENERAL KNOWLEDGE (Code No. 12) | general-knowledge › General Science | equivalent |
| General Knowledge | History of India | national-upsc-combined-defence-services-cds/2027.txt p.23 L1293: GENERAL KNOWLEDGE (Code No. 12) | general-knowledge › History | equivalent |
| General Knowledge | Geography | national-upsc-combined-defence-services-cds/2027.txt p.23 L1293: GENERAL KNOWLEDGE (Code No. 12) | general-knowledge › Geography | exact |
| Elementary Mathematics | Number System—Natural numbers, Integers, Rational and Real numbers | national-upsc-combined-defence-services-cds/2027.txt p.23 L1302: ELEMENTARY MATHEMATICS — ARITHMETIC | quantitative-aptitude › Number System | exact |
| Elementary Mathematics | Fundamental operations, addition, subtraction, multiplication, division, Square roots, Decimal fractions | national-upsc-combined-defence-services-cds/2027.txt p.23 L1303: ELEMENTARY MATHEMATICS — ARITHMETIC | quantitative-aptitude › Simplification | equivalent |
| Elementary Mathematics | Unitary method | national-upsc-combined-defence-services-cds/2027.txt p.23 L1304: ELEMENTARY MATHEMATICS — ARITHMETIC | quantitative-aptitude › Ratio and Proportion | equivalent |
| Elementary Mathematics | time and distance | national-upsc-combined-defence-services-cds/2027.txt p.23 L1304: ELEMENTARY MATHEMATICS — ARITHMETIC | quantitative-aptitude › Speed, Time and Distance | equivalent |
| Elementary Mathematics | time and work | national-upsc-combined-defence-services-cds/2027.txt p.23 L1304: ELEMENTARY MATHEMATICS — ARITHMETIC | quantitative-aptitude › Time and Work | exact |
| Elementary Mathematics | percentages | national-upsc-combined-defence-services-cds/2027.txt p.23 L1305: ELEMENTARY MATHEMATICS — ARITHMETIC | quantitative-aptitude › Percentage | exact |
| Elementary Mathematics | applications to simple and compound interest | national-upsc-combined-defence-services-cds/2027.txt p.23 L1305: ELEMENTARY MATHEMATICS — ARITHMETIC | quantitative-aptitude › Profit and Loss | equivalent |
| Elementary Mathematics | profit and loss | national-upsc-combined-defence-services-cds/2027.txt p.23 L1305: ELEMENTARY MATHEMATICS — ARITHMETIC | quantitative-aptitude › Profit and Loss | exact |
| Elementary Mathematics | ratio and proportion, variation | national-upsc-combined-defence-services-cds/2027.txt p.23 L1305: ELEMENTARY MATHEMATICS — ARITHMETIC | quantitative-aptitude › Ratio and Proportion | exact |
| Elementary Mathematics | Elementary Number Theory—Division algorithm. Prime and composite numbers. Tests of divisibility ... Multiples and factors. Factorisation Theorem. H.C.F. and L.C.M. Euclidean algorithm | national-upsc-combined-defence-services-cds/2027.txt p.23 L1308: ELEMENTARY MATHEMATICS — ARITHMETIC | quantitative-aptitude › Number System | equivalent |
| Elementary Mathematics | Basic Operations, simple factors, Remainder Theorem, H.C.F., L.C.M., Theory of polynomials | national-upsc-combined-defence-services-cds/2027.txt p.23 L1316: ELEMENTARY MATHEMATICS — ALGEBRA | quantitative-aptitude › Algebra | equivalent |
| Elementary Mathematics | solutions of quadratic equations, relation between its roots and coefficients | national-upsc-combined-defence-services-cds/2027.txt p.23 L1317: ELEMENTARY MATHEMATICS — ALGEBRA | quantitative-aptitude › Algebra | equivalent |
| Elementary Mathematics | Simultaneous linear equations in two unknowns—analytical and graphical solutions | national-upsc-combined-defence-services-cds/2027.txt p.23 L1318: ELEMENTARY MATHEMATICS — ALGEBRA | quantitative-aptitude › Algebra | equivalent |
| Elementary Mathematics | Simultaneous linear inequations in two variables and their solutions | national-upsc-combined-defence-services-cds/2027.txt p.23 L1319: ELEMENTARY MATHEMATICS — ALGEBRA | quantitative-aptitude › Algebra | equivalent |
| Elementary Mathematics | Practical problems leading to two simultaneous linear equations or inequations in two variables or quadratic equations in one variable | national-upsc-combined-defence-services-cds/2027.txt p.23 L1320: ELEMENTARY MATHEMATICS — ALGEBRA | quantitative-aptitude › Algebra | equivalent |
| Elementary Mathematics | Rational expressions and conditional identities | national-upsc-combined-defence-services-cds/2027.txt p.23 L1322: ELEMENTARY MATHEMATICS — ALGEBRA | quantitative-aptitude › Algebra | equivalent |
| Elementary Mathematics | Laws of indices | national-upsc-combined-defence-services-cds/2027.txt p.23 L1323: ELEMENTARY MATHEMATICS — ALGEBRA | quantitative-aptitude › Simplification | equivalent |
| Elementary Mathematics | TRIGONOMETRY (ratios, values for standard angles, simple identities, trigonometric tables, simple heights and distances) | national-upsc-combined-defence-services-cds/2027.txt p.24 L1329: ELEMENTARY MATHEMATICS — TRIGONOMETRY | quantitative-aptitude › Trigonometry | exact |
| Elementary Mathematics | GEOMETRY (lines and angles, triangles, congruency, similarity, medians and altitudes, parallelogram/rectangle/square, circles, loci) | national-upsc-combined-defence-services-cds/2027.txt p.24 L1337: ELEMENTARY MATHEMATICS — GEOMETRY | quantitative-aptitude › Geometry and Mensuration | equivalent |
| Elementary Mathematics | MENSURATION (areas of plane figures, surface area and volume of cuboids, cones, cylinders, spheres) | national-upsc-combined-defence-services-cds/2027.txt p.24 L1345: ELEMENTARY MATHEMATICS — MENSURATION | quantitative-aptitude › Geometry and Mensuration | equivalent |
| Elementary Mathematics | Collection and tabulation of statistical data, Graphical representation frequency polygons, histograms, bar charts, pie charts etc. | national-upsc-combined-defence-services-cds/2027.txt p.24 L1354: ELEMENTARY MATHEMATICS — STATISTICS | statistics › Collection, Classification and Presentation of Data | equivalent |
| Elementary Mathematics | Measures of central tendency | national-upsc-combined-defence-services-cds/2027.txt p.24 L1355: ELEMENTARY MATHEMATICS — STATISTICS | statistics › Measures of Central Tendency | exact |

### Unmapped (no live equivalent, no locked new subject)

- knowledge of current events — national-upsc-combined-defence-services-cds/2027.txt p.23 L1290: GENERAL KNOWLEDGE (Code No. 12): No live current-affairs topic in general-knowledge or any listed subject.
- Logarithms to base 10, laws of logarithms, use of logarithmic tables — national-upsc-combined-defence-services-cds/2027.txt p.23 L1310: ELEMENTARY MATHEMATICS — ARITHMETIC: No live logarithms topic in quantitative-aptitude; no new subject locked for CDS maths.
- Set language and set notation — national-upsc-combined-defence-services-cds/2027.txt p.23 L1322: ELEMENTARY MATHEMATICS — ALGEBRA: No live sets topic in quantitative-aptitude; no new subject locked for CDS maths.

### Spot checks (verbatim)

- **Time and Work** — national-upsc-combined-defence-services-cds/2027.txt p.23 L1304: ELEMENTARY MATHEMATICS — ARITHMETIC: "Unitary method, time and distance, time and work,"
- **Algebra** — national-upsc-combined-defence-services-cds/2027.txt p.23 L1316: ELEMENTARY MATHEMATICS — ALGEBRA: "Basic Operations, simple factors, Remainder Theorem, H.C.F., L.C.M., Theory of"
- **Geometry and Mensuration** — national-upsc-combined-defence-services-cds/2027.txt p.24 L1347: ELEMENTARY MATHEMATICS — MENSURATION: "Areas of squares, rectangles, parallelograms, triangle and circle. Areas of figures"

## CAPF (Assistant Commandants) Examination, 2026 (`national-upsc-capf-assistant-commandant`)

Source: `workbench/eligibility/sources/national-upsc-capf-assistant-commandant/2026.txt`.


### Mapping

| paper | official line | citation | maps to | how |
|---|---|---|---|---|
| Paper I: General Ability and Intelligence | General Mental Ability | national-upsc-capf-assistant-commandant/2026.txt p.15 L831: Paper I — 1. General Mental Ability | upsc-csat › General mental ability | exact |
| Paper I: General Ability and Intelligence | logical reasoning | national-upsc-capf-assistant-commandant/2026.txt p.15 L832: Paper I — 1. General Mental Ability | upsc-csat › Logical reasoning and analytical ability | equivalent |
| Paper I: General Ability and Intelligence | quantitative aptitude including numerical ability, and data interpretation | national-upsc-capf-assistant-commandant/2026.txt p.15 L832: Paper I — 1. General Mental Ability | upsc-csat › Quant and DI | equivalent |
| Paper I: General Ability and Intelligence | General Science (scientific phenomena of everyday observation including Information Technology, Biotechnology) | national-upsc-capf-assistant-commandant/2026.txt p.15 L834: Paper I — 2. General Science | upsc-cse-prelims-gs › Science, Technology and Defence | equivalent |
| Paper I: General Ability and Intelligence | Environmental Science | national-upsc-capf-assistant-commandant/2026.txt p.15 L837: Paper I — 2. General Science | upsc-cse-prelims-gs › Environment | equivalent |
| Paper I: General Ability and Intelligence | Current Events of National and International Importance (culture, sports, governance ... globalisation, and interplay among nations) | national-upsc-capf-assistant-commandant/2026.txt p.15 L838: Paper I — 3. Current Events of National and International Importance | upsc-cse-prelims-gs › International Relations and World Affairs | equivalent |
| Paper I: General Ability and Intelligence | the Country's political system and the Constitution of India, social systems and public administration | national-upsc-capf-assistant-commandant/2026.txt p.15 L843: Paper I — 4. Indian Polity and Economy | upsc-cse-prelims-gs › Polity | equivalent |
| Paper I: General Ability and Intelligence | economic development in India | national-upsc-capf-assistant-commandant/2026.txt p.15 L844: Paper I — 4. Indian Polity and Economy | upsc-cse-prelims-gs › Economy and Social Development | equivalent |
| Paper I: General Ability and Intelligence | regional and international security issues | national-upsc-capf-assistant-commandant/2026.txt p.15 L844: Paper I — 4. Indian Polity and Economy | upsc-cse-prelims-gs › International Relations and World Affairs | equivalent |
| Paper I: General Ability and Intelligence | human rights including its indicators | national-upsc-capf-assistant-commandant/2026.txt p.15 L844: Paper I — 4. Indian Polity and Economy | upsc-cse-prelims-gs › Polity | equivalent |
| Paper I: General Ability and Intelligence | History of India (social, economic and political aspects; nationalism and freedom movement) | national-upsc-capf-assistant-commandant/2026.txt p.15 L846: Paper I — 5. History of India | upsc-cse-prelims-gs › History | equivalent |
| Paper I: General Ability and Intelligence | Indian and World Geography | national-upsc-capf-assistant-commandant/2026.txt p.15 L849: Paper I — 6. Indian and World Geography | upsc-cse-prelims-gs › Geography | equivalent |
| Paper II: General Studies, Essay and Comprehension | Part-A – Essay questions which are to be answered in long narrative form | national-upsc-capf-assistant-commandant/2026.txt p.15 L853: Paper II Part-A – Essay | english-language › Essay Writing | equivalent |
| Paper II: General Studies, Essay and Comprehension | Comprehension passages | national-upsc-capf-assistant-commandant/2026.txt p.15 L857: Paper II Part-B – Comprehension, précis writing, other communications/language skills | english-language › Comprehension and Summary | equivalent |
| Paper II: General Studies, Essay and Comprehension | précis writing | national-upsc-capf-assistant-commandant/2026.txt p.15 L857: Paper II Part-B – Comprehension, précis writing, other communications/language skills | english-language › Précis Writing | exact |
| Paper II: General Studies, Essay and Comprehension | simple grammar | national-upsc-capf-assistant-commandant/2026.txt p.15 L858: Paper II Part-B – Comprehension, précis writing, other communications/language skills | english-language › Grammar | exact |

### Unmapped (no live equivalent, no locked new subject)

- developing counter arguments — national-upsc-capf-assistant-commandant/2026.txt p.15 L857: Paper II Part-B – Comprehension, précis writing, other communications/language skills: No live descriptive argument-writing topic in english-language; GIR Critical Reasoning is objective and not equivalent.
- other aspects of language testing — national-upsc-capf-assistant-commandant/2026.txt p.15 L858: Paper II Part-B – Comprehension, précis writing, other communications/language skills: Too unspecific to map to a single live topic.

### Spot checks (verbatim)

- **General mental ability** — national-upsc-capf-assistant-commandant/2026.txt p.15 L832: Paper I — 1. General Mental Ability: "The questions will be designed to test the logical reasoning, quantitative aptitude including numerical ability, and data"
- **Geography** — national-upsc-capf-assistant-commandant/2026.txt p.15 L850: Paper I — 6. Indian and World Geography: "The questions shall cover the physical, social and economic aspects of geography pertaining to India and the World."
- **Précis Writing** — national-upsc-capf-assistant-commandant/2026.txt p.15 L857: Paper II Part-B – Comprehension, précis writing, other communications/language skills: "120) – The topics are Comprehension passages, précis writing, developing counter arguments, simple grammar and other"

## Indian Forest Service Examination, 2026 (`national-upsc-indian-forest-service`)

Source: `workbench/eligibility/sources/national-upsc-indian-forest-service/2026.txt`.


### Mapping

| paper | official line | citation | maps to | how |
|---|---|---|---|---|
| CSE Prelims | Current events of national and international importance | national-upsc-indian-forest-service/2026.txt p.20 L1204: Part A-Preliminary Examination — Paper I | upsc-cse-prelims-gs › International Relations and World Affairs | equivalent |
| CSE Prelims | History of India and Indian National Movement | national-upsc-indian-forest-service/2026.txt p.20 L1205: Part A-Preliminary Examination — Paper I | upsc-cse-prelims-gs › History | equivalent |
| CSE Prelims | Indian and World Geography- Physical, Social, Economic Geography of India and the World | national-upsc-indian-forest-service/2026.txt p.20 L1206: Part A-Preliminary Examination — Paper I | upsc-cse-prelims-gs › Geography | equivalent |
| CSE Prelims | Indian Polity and Governance- Constitution, Political System, Panchayati Raj, Public Policy, Rights Issues, etc. | national-upsc-indian-forest-service/2026.txt p.20 L1207: Part A-Preliminary Examination — Paper I | upsc-cse-prelims-gs › Polity | equivalent |
| CSE Prelims | Economic and Social Development- Sustainable Development, Poverty, Inclusion, Demographics, Social Sector Initiatives, etc. | national-upsc-indian-forest-service/2026.txt p.20 L1209: Part A-Preliminary Examination — Paper I | upsc-cse-prelims-gs › Economy and Social Development | equivalent |
| CSE Prelims | General issues on Environmental ecology, Bio-diversity and Climate Change | national-upsc-indian-forest-service/2026.txt p.20 L1211: Part A-Preliminary Examination — Paper I | upsc-cse-prelims-gs › Environment | equivalent |
| CSE Prelims | General Science | national-upsc-indian-forest-service/2026.txt p.20 L1213: Part A-Preliminary Examination — Paper I | upsc-cse-prelims-gs › Science, Technology and Defence | equivalent |
| CSE Prelims | Comprehension | national-upsc-indian-forest-service/2026.txt p.20 L1216: Part A-Preliminary Examination — Paper II | upsc-csat › Reading Comprehension | equivalent |
| CSE Prelims | Interpersonal skills including communication skills | national-upsc-indian-forest-service/2026.txt p.20 L1217: Part A-Preliminary Examination — Paper II | upsc-csat › Interpersonal and Communication skills | equivalent |
| CSE Prelims | Logical reasoning and analytical ability | national-upsc-indian-forest-service/2026.txt p.20 L1218: Part A-Preliminary Examination — Paper II | upsc-csat › Logical reasoning and analytical ability | exact |
| CSE Prelims | Decision making and problem solving | national-upsc-indian-forest-service/2026.txt p.21 L1220: Part A-Preliminary Examination — Paper II | upsc-csat › Decision making and problem solving | exact |
| CSE Prelims | General mental ability | national-upsc-indian-forest-service/2026.txt p.21 L1221: Part A-Preliminary Examination — Paper II | upsc-csat › General mental ability | exact |
| CSE Prelims | Basic numeracy (numbers and their relations, orders of magnitude, etc.) (Class X level), Data interpretation (charts, graphs, tables, data sufficiency etc.) | national-upsc-indian-forest-service/2026.txt p.21 L1222: Part A-Preliminary Examination — Paper II | upsc-csat › Quant and DI | equivalent |

### Spot checks (verbatim)

- **CSE Prelims (screening)** — national-upsc-indian-forest-service/2026.txt p.1 L8: IMPORTANT INFORMATION FOR THE CANDIDATES: "THE SAME FOR GOING TO THE SECOND"
- **Polity** — national-upsc-indian-forest-service/2026.txt p.20 L1207: Part A-Preliminary Examination — Paper I: "• Indian Polity and Governance- Constitution, Political System, Panchayati Raj, Public Policy,"
- **Decision making and problem solving** — national-upsc-indian-forest-service/2026.txt p.21 L1220: Part A-Preliminary Examination — Paper II: "• Decision making and problem solving"

## UGC-NET December 2026 — Paper I (General Paper on Teaching and Research Aptitude) (`national-ugc-net`)

Source: `workbench/eligibility/sources/national-ugc-net/paper-i-syllabus.txt`. This is the UGC NET Bureau syllabus for
code 00, Paper-I, fetched from `https://www.ugcnetonline.in/showPdf.php?p1=NTA_All_R_Syllabus/00-Paper-I/Paper-I_English.pdf`
(sha256 `222d54ea40dbbed7c695ef33ddd0d8b02517d7b5ff5ef5b3b415d9cd938dd919`). It is the document the UGC-NET December 2026
bulletin names at p.44 L675 ("Syllabus for all NET Subjects can be downloaded from the UGC website"). Official, not
secondary_web.

### Mapping

| paper | syllabus line | citation | target | kind |
|---|---|---|---|---|
| Paper I | Teaching Aptitude | national-ugc-net/paper-i-syllabus.txt p.1 L22: Unit-I          Teaching Aptitude | teaching-research-aptitude › Teaching Aptitude | new |
| Paper I | Research Aptitude | national-ugc-net/paper-i-syllabus.txt p.2 L43: Unit-II        Research Aptitude | teaching-research-aptitude › Research Aptitude | new |
| Paper I | Comprehension | national-ugc-net/paper-i-syllabus.txt p.2 L54: Unit-III       Comprehension | teaching-research-aptitude › Comprehension | new |
| Paper I | Communication | national-ugc-net/paper-i-syllabus.txt p.2 L59: Unit-IV        Communication | teaching-research-aptitude › Communication | new |
| Paper I | Mathematical Reasoning and Aptitude | national-ugc-net/paper-i-syllabus.txt p.2 L67: Unit-V         Mathematical Reasoning and Aptitude | teaching-research-aptitude › Mathematical Reasoning and Aptitude | new |
| Paper I | Logical Reasoning | national-ugc-net/paper-i-syllabus.txt p.2 L77: Unit-VI         Logical Reasoning | teaching-research-aptitude › Logical Reasoning | new |
| Paper I | Data Interpretation | national-ugc-net/paper-i-syllabus.txt p.3 L94: Unit-VII        Data Interpretation | teaching-research-aptitude › Data Interpretation | new |
| Paper I | Information and Communication Technology (ICT) | national-ugc-net/paper-i-syllabus.txt p.3 L103: Unit-VIII       Information and Communication Technology (ICT) | teaching-research-aptitude › Information and Communication Technology (ICT) | new |
| Paper I | People, Development and Environment | national-ugc-net/paper-i-syllabus.txt p.3 L113: Unit-IX        People, Development and Environment | teaching-research-aptitude › People, Development and Environment | new |
| Paper I | Higher Education System | national-ugc-net/paper-i-syllabus.txt p.4 L132: Unit-X         Higher Education System | teaching-research-aptitude › Higher Education System | new |

Microtopics: the unit bullets (47) are listed with their citations in `workbench/catalogs/cat_waves_1_topics.json`
(CAT-WAVES-1). Unit III (Comprehension) is a single instruction ("A passage of text be given"), so it has no microtopic.
Unit VII's bullet "Data Interpretation" is not repeated under the topic of the same name.

### Spot checks (verbatim)

- **Teaching Aptitude** — national-ugc-net/paper-i-syllabus.txt p.1 L22: "Unit-I          Teaching Aptitude"
- **Logical Reasoning** — national-ugc-net/paper-i-syllabus.txt p.2 L77: "Unit-VI         Logical Reasoning"
- **Higher Education System** — national-ugc-net/paper-i-syllabus.txt p.4 L132: "Unit-X         Higher Education System"

## SSC Junior Engineer (JE) (`national-ssc-junior-engineer-je`)

Source: `workbench/eligibility/sources/national-ssc-junior-engineer-je/2026.txt`.


### Mapping

| paper | official line | citation | maps to | how |
|---|---|---|---|---|
| Paper I | Engineering Mechanics | national-ssc-junior-engineer-je/2026.txt p.23 L1170: Engineering Mechanics | civil-engineering › Engineering Mechanics | new |
| Paper II | Engineering Mechanics | national-ssc-junior-engineer-je/2026.txt p.24 L1223: Engineering Mechanics | civil-engineering › Engineering Mechanics | new |
| Paper I | Solid Mechanics | national-ssc-junior-engineer-je/2026.txt p.23 L1170: Solid Mechanics | civil-engineering › Solid Mechanics | new |
| Paper II | Solid Mechanics | national-ssc-junior-engineer-je/2026.txt p.24 L1226: Solid Mechanics | civil-engineering › Solid Mechanics | new |
| Paper I | Structural Analysis | national-ssc-junior-engineer-je/2026.txt p.23 L1170: Structural Analysis | civil-engineering › Structural Analysis | new |
| Paper II | Structural Analysis | national-ssc-junior-engineer-je/2026.txt p.24 L1232: Structural Analysis | civil-engineering › Structural Analysis | new |
| Paper I | Construction Materials and Management | national-ssc-junior-engineer-je/2026.txt p.23 L1171: Construction Materials and Management | civil-engineering › Construction Materials and Management | new |
| Paper II | Construction Materials and Management | national-ssc-junior-engineer-je/2026.txt p.25 L1235: Construction Materials and Management | civil-engineering › Construction Materials and Management | new |
| Paper I | Estimating, Costing and Valuation | national-ssc-junior-engineer-je/2026.txt p.23 L1171: Estimating, Costing and Valuation | civil-engineering › Estimating, Costing and Valuation | new |
| Paper II | Estimating, Costing and Valuation | national-ssc-junior-engineer-je/2026.txt p.25 L1240: Estimating, Costing and Valuation | civil-engineering › Estimating, Costing and Valuation | new |
| Paper I | Concrete Structures | national-ssc-junior-engineer-je/2026.txt p.23 L1172: Concrete Structures | civil-engineering › Concrete Structures | new |
| Paper II | Concrete Structures | national-ssc-junior-engineer-je/2026.txt p.25 L1242: Concrete Structures | civil-engineering › Concrete Structures | new |
| Paper I | Steel Structures | national-ssc-junior-engineer-je/2026.txt p.23 L1172: Steel Structures | civil-engineering › Steel Structures | new |
| Paper II | Steel Structures | national-ssc-junior-engineer-je/2026.txt p.25 L1245: Steel Structures | civil-engineering › Steel Structures | new |
| Paper I | Surveying | national-ssc-junior-engineer-je/2026.txt p.23 L1172: Surveying | civil-engineering › Surveying | new |
| Paper II | Surveying | national-ssc-junior-engineer-je/2026.txt p.25 L1248: Surveying | civil-engineering › Surveying | new |
| Paper I | Soil Mechanics (Geotechnical Engineering) | national-ssc-junior-engineer-je/2026.txt p.23 L1173: Soil Mechanics (Geotechnical Engineering) | civil-engineering › Soil Mechanics (Geotechnical Engineering) | new |
| Paper II | Soil Mechanics (Geotechnical Engineering) | national-ssc-junior-engineer-je/2026.txt p.25 L1253: Soil Mechanics (Geotechnical Engineering) | civil-engineering › Soil Mechanics (Geotechnical Engineering) | new |
| Paper I | Fluid Mechanics and Hydraulics | national-ssc-junior-engineer-je/2026.txt p.23 L1173: Fluid Mechanics and Hydraulics | civil-engineering › Fluid Mechanics and Hydraulics | new |
| Paper II | Fluid Mechanics and Hydraulics | national-ssc-junior-engineer-je/2026.txt p.25 L1260: Fluid Mechanics and Hydraulics | civil-engineering › Fluid Mechanics and Hydraulics | new |
| Paper I | Hydrology and Irrigation Engineering | national-ssc-junior-engineer-je/2026.txt p.23 L1174: Hydrology and Irrigation Engineering | civil-engineering › Hydrology and Irrigation Engineering | new |
| Paper II | Hydrology and Irrigation Engineering | national-ssc-junior-engineer-je/2026.txt p.25 L1266: Hydrology and Irrigation Engineering | civil-engineering › Hydrology and Irrigation Engineering | new |
| Paper I | Environmental Engineering | national-ssc-junior-engineer-je/2026.txt p.23 L1174: Environmental Engineering | civil-engineering › Environmental Engineering | new |
| Paper II | Environmental Engineering | national-ssc-junior-engineer-je/2026.txt p.25 L1273: Environmental Engineering | civil-engineering › Environmental Engineering | new |
| Paper I | Transportation (Traffic) Engineering | national-ssc-junior-engineer-je/2026.txt p.23 L1174: Transportation (Traffic) Engineering | civil-engineering › Transportation (Traffic) Engineering | new |
| Paper II | Transportation (Traffic) Engineering | national-ssc-junior-engineer-je/2026.txt p.26 L1287: Transportation (Traffic) Engineering | civil-engineering › Transportation (Traffic) Engineering | new |
| Paper I | Fundamentals of Electrical Engineering | national-ssc-junior-engineer-je/2026.txt p.23 L1177: Fundamentals of Electrical Engineering | electrical-engineering › Fundamentals of Electrical Engineering | new |
| Paper II | Fundamentals of Electrical Engineering | national-ssc-junior-engineer-je/2026.txt p.26 L1298: Fundamentals of Electrical Engineering | electrical-engineering › Fundamentals of Electrical Engineering | new |
| Paper I | Magnetic Circuits | national-ssc-junior-engineer-je/2026.txt p.23 L1177: Magnetic Circuits | electrical-engineering › Magnetic Circuits | new |
| Paper II | Magnetic Circuits | national-ssc-junior-engineer-je/2026.txt p.26 L1305: Magnetic Circuits | electrical-engineering › Magnetic Circuits | new |
| Paper I | A.C. Fundamentals | national-ssc-junior-engineer-je/2026.txt p.23 L1177: A.C. Fundamentals | electrical-engineering › A.C. Fundamentals | new |
| Paper II | A.C. Fundamentals | national-ssc-junior-engineer-je/2026.txt p.26 L1307: A.C. Fundamentals | electrical-engineering › A.C. Fundamentals | new |
| Paper I | Measurement and Measuring Instruments | national-ssc-junior-engineer-je/2026.txt p.23 L1178: Measurement and Measuring Instruments | electrical-engineering › Measurement and Measuring Instruments | new |
| Paper II | Measurement and Measuring Instruments | national-ssc-junior-engineer-je/2026.txt p.26 L1310: Measurement and Measuring Instruments | electrical-engineering › Measurement and Measuring Instruments | new |
| Paper I | Electrical Machines | national-ssc-junior-engineer-je/2026.txt p.23 L1178: Electrical Machines | electrical-engineering › Electrical Machines | new |
| Paper II | Electrical Machines | national-ssc-junior-engineer-je/2026.txt p.26 L1315: Electrical Machines | electrical-engineering › Electrical Machines | new |
| Paper I | Special Electric Machines and Synchronous Generators | national-ssc-junior-engineer-je/2026.txt p.23 L1180: Special Electric Machines and Synchronous Generators | electrical-engineering › Special Electric Machines and Synchronous Generators | new |
| Paper II | Special Electric Machines and Synchronous Generators | national-ssc-junior-engineer-je/2026.txt p.26 L1319: Special Electric Machines and Synchronous Generators | electrical-engineering › Special Electric Machines and Synchronous Generators | new |
| Paper I | Generation, Transmission and Distribution | national-ssc-junior-engineer-je/2026.txt p.23 L1180: Generation, Transmission and Distribution | electrical-engineering › Generation, Transmission and Distribution | new |
| Paper II | Generation, Transmission and Distribution | national-ssc-junior-engineer-je/2026.txt p.26 L1322: Generation, Transmission and Distribution | electrical-engineering › Generation, Transmission and Distribution | new |
| Paper I | Estimation & Costing | national-ssc-junior-engineer-je/2026.txt p.24 L1181: Estimation & Costing | electrical-engineering › Estimation & Costing | new |
| Paper II | Estimation & Costing | national-ssc-junior-engineer-je/2026.txt p.26 L1327: Estimation & Costing | electrical-engineering › Estimation & Costing | new |
| Paper I | Utilization of Electrical Energy | national-ssc-junior-engineer-je/2026.txt p.24 L1181: Utilization of Electrical Energy | electrical-engineering › Utilization of Electrical Energy | new |
| Paper II | Utilization of Electrical Energy | national-ssc-junior-engineer-je/2026.txt p.26 L1331: Utilization of Electrical Energy | electrical-engineering › Utilization of Electrical Energy | new |
| Paper I | Basic Electronics | national-ssc-junior-engineer-je/2026.txt p.24 L1181: Basic Electronics | electrical-engineering › Basic Electronics | new |
| Paper II | Basic Electronics | national-ssc-junior-engineer-je/2026.txt p.27 L1333: Basic Electronics | electrical-engineering › Basic Electronics | new |
| Paper I | Power Electronics | national-ssc-junior-engineer-je/2026.txt p.24 L1182: Power Electronics | electrical-engineering › Power Electronics | new |
| Paper II | Power Electronics | national-ssc-junior-engineer-je/2026.txt p.27 L1335: Power Electronics | electrical-engineering › Power Electronics | new |
| Paper I | Engineering Mechanics | national-ssc-junior-engineer-je/2026.txt p.24 L1186: Engineering Mechanics | mechanical-engineering › Engineering Mechanics | new |
| Paper II | Engineering Mechanics | national-ssc-junior-engineer-je/2026.txt p.27 L1341: Engineering Mechanics | mechanical-engineering › Engineering Mechanics | new |
| Paper I | Strength of Materials | national-ssc-junior-engineer-je/2026.txt p.24 L1186: Strength of Materials | mechanical-engineering › Strength of Materials | new |
| Paper II | Strength of Materials | national-ssc-junior-engineer-je/2026.txt p.27 L1344: Strength of Materials | mechanical-engineering › Strength of Materials | new |
| Paper I | Theory of Machines | national-ssc-junior-engineer-je/2026.txt p.24 L1186: Theory of Machines | mechanical-engineering › Theory of Machines | new |
| Paper II | Theory of Machines | national-ssc-junior-engineer-je/2026.txt p.27 L1347: Theory of Machines | mechanical-engineering › Theory of Machines | new |
| Paper I | Machine Design | national-ssc-junior-engineer-je/2026.txt p.24 L1187: Machine Design | mechanical-engineering › Machine Design | new |
| Paper II | Machine Design | national-ssc-junior-engineer-je/2026.txt p.27 L1350: Machine Design | mechanical-engineering › Machine Design | new |
| Paper I | Materials Science and Engineering | national-ssc-junior-engineer-je/2026.txt p.24 L1187: Materials Science and Engineering | mechanical-engineering › Materials Science and Engineering | new |
| Paper II | Materials Science and Engineering | national-ssc-junior-engineer-je/2026.txt p.27 L1354: Materials Science and Engineering | mechanical-engineering › Materials Science and Engineering | new |
| Paper I | Thermal Engineering | national-ssc-junior-engineer-je/2026.txt p.24 L1187: Thermal Engineering | mechanical-engineering › Thermal Engineering | new |
| Paper II | Thermal Engineering | national-ssc-junior-engineer-je/2026.txt p.27 L1358: Thermal Engineering | mechanical-engineering › Thermal Engineering | new |
| Paper I | Fluid Mechanics and Hydraulic Machinery | national-ssc-junior-engineer-je/2026.txt p.24 L1188: Fluid Mechanics and Hydraulic Machinery | mechanical-engineering › Fluid Mechanics and Hydraulic Machinery | new |
| Paper II | Fluid Mechanics and Hydraulic Machinery | national-ssc-junior-engineer-je/2026.txt p.27 L1366: Fluid Mechanics and Hydraulic Machinery | mechanical-engineering › Fluid Mechanics and Hydraulic Machinery | new |
| Paper I | Industrial Engineering | national-ssc-junior-engineer-je/2026.txt p.24 L1188: Industrial Engineering | mechanical-engineering › Industrial Engineering | new |
| Paper II | Industrial Engineering | national-ssc-junior-engineer-je/2026.txt p.27 L1370: Industrial Engineering | mechanical-engineering › Industrial Engineering | new |
| Paper I | Manufacturing Engineering | national-ssc-junior-engineer-je/2026.txt p.24 L1189: Manufacturing Engineering | mechanical-engineering › Manufacturing Engineering | new |
| Paper II | Manufacturing Engineering | national-ssc-junior-engineer-je/2026.txt p.27 L1373: Manufacturing Engineering | mechanical-engineering › Manufacturing Engineering | new |
| Paper I | Metrology and Measurement | national-ssc-junior-engineer-je/2026.txt p.24 L1189: Metrology and Measurement | mechanical-engineering › Metrology and Measurement | new |
| Paper II | Metrology and Measurement | national-ssc-junior-engineer-je/2026.txt p.27 L1377: Metrology and Measurement | mechanical-engineering › Metrology and Measurement | new |
| Paper I | Advanced Manufacturing Processes | national-ssc-junior-engineer-je/2026.txt p.24 L1190: Advanced Manufacturing Processes | mechanical-engineering › Advanced Manufacturing Processes | new |
| Paper II | Advanced Manufacturing Processes | national-ssc-junior-engineer-je/2026.txt p.28 L1383: Advanced Manufacturing Processes | mechanical-engineering › Advanced Manufacturing Processes | new |
| Paper I | analogies, similarities, differences | national-ssc-junior-engineer-je/2026.txt p.23 L1153: General Intelligence & Reasoning — analogies, similarities, differences | general-intelligence-reasoning › Analogy and Classification | equivalent |
| Paper I | verbal and figure classification | national-ssc-junior-engineer-je/2026.txt p.23 L1156: General Intelligence & Reasoning — verbal and figure classification | general-intelligence-reasoning › Analogy and Classification | equivalent |
| Paper I | space visualization, visual memory, discrimination, observation (non-verbal) | national-ssc-junior-engineer-je/2026.txt p.23 L1154: General Intelligence & Reasoning — space visualization, visual memory, discrimination, observation (non-verbal) | general-intelligence-reasoning › Non-verbal Reasoning | equivalent |
| Paper I | problem-solving, analysis, judgment, decision-making | national-ssc-junior-engineer-je/2026.txt p.23 L1154: General Intelligence & Reasoning — problem-solving, analysis, judgment, decision-making | general-intelligence-reasoning › Critical Reasoning | equivalent |
| Paper I | relationship concepts | national-ssc-junior-engineer-je/2026.txt p.23 L1155: General Intelligence & Reasoning — relationship concepts | general-intelligence-reasoning › Blood Relation | equivalent |
| Paper I | arithmetical number series | national-ssc-junior-engineer-je/2026.txt p.23 L1156: General Intelligence & Reasoning — arithmetical number series | general-intelligence-reasoning › Series | equivalent |
| Paper I | abstract ideas and symbols and their relationships | national-ssc-junior-engineer-je/2026.txt p.23 L1157: General Intelligence & Reasoning — abstract ideas and symbols and their relationships | general-intelligence-reasoning › Coding-Decoding | equivalent |
| Paper I | arithmetical reasoning, arithmetical computations | national-ssc-junior-engineer-je/2026.txt p.23 L1155: General Intelligence & Reasoning — arithmetical reasoning, arithmetical computations | general-intelligence-reasoning › Input-Output | equivalent |
| Paper I | History, Culture | national-ssc-junior-engineer-je/2026.txt p.23 L1165: General Awareness — History, Culture | general-knowledge › History | equivalent |
| Paper I | Geography | national-ssc-junior-engineer-je/2026.txt p.23 L1166: General Awareness — Geography | general-knowledge › Geography | exact |
| Paper I | Economic Scene | national-ssc-junior-engineer-je/2026.txt p.23 L1166: General Awareness — Economic Scene | general-knowledge › Indian Economy | equivalent |
| Paper I | General Polity | national-ssc-junior-engineer-je/2026.txt p.23 L1166: General Awareness — General Polity | general-knowledge › Indian Polity and Constitution | equivalent |
| Paper I | Scientific Research; everyday observations in their scientific aspect; environment | national-ssc-junior-engineer-je/2026.txt p.23 L1166: General Awareness — Scientific Research; everyday observations in their scientific aspect; environment | general-knowledge › General Science | equivalent |
| Paper I | India and its neighboring countries | national-ssc-junior-engineer-je/2026.txt p.23 L1165: General Awareness — India and its neighboring countries | general-knowledge › International Relations | equivalent |
| Paper I | current events | national-ssc-junior-engineer-je/2026.txt p.23 L1162: General Awareness — current events | general-knowledge › Miscellaneous | equivalent |

### Unmapped (no live equivalent, no locked new subject)

- Part-D (Computer Science and Information Technology) — national-ssc-junior-engineer-je/2026.txt p.24 L1192: Part-D (Computer Science and Information Technology): Scientific Assistant (IMD) / JE (Telecom) technical parts; no live equivalent and outside the allowed new subjects for this fragment (civil/mechanical/electrical). Part-F Physics could fit basic-science-engineering if the caller extends scope.
- Part-E (Electronics and Telecommunication Engineering) — national-ssc-junior-engineer-je/2026.txt p.24 L1198: Part-E (Electronics and Telecommunication Engineering): Scientific Assistant (IMD) / JE (Telecom) technical parts; no live equivalent and outside the allowed new subjects for this fragment (civil/mechanical/electrical). Part-F Physics could fit basic-science-engineering if the caller extends scope.
- Part-F (Physics) — national-ssc-junior-engineer-je/2026.txt p.24 L1210: Part-F (Physics): Scientific Assistant (IMD) / JE (Telecom) technical parts; no live equivalent and outside the allowed new subjects for this fragment (civil/mechanical/electrical). Part-F Physics could fit basic-science-engineering if the caller extends scope.
- Part-G (Telecommunications) — national-ssc-junior-engineer-je/2026.txt p.24 L1216: Part-G (Telecommunications): Scientific Assistant (IMD) / JE (Telecom) technical parts; no live equivalent and outside the allowed new subjects for this fragment (civil/mechanical/electrical). Part-F Physics could fit basic-science-engineering if the caller extends scope.
- Part-D (Computer Science and Information Technology) — Paper II — national-ssc-junior-engineer-je/2026.txt p.28 L1387: Part-D (Computer Science and Information Technology) — Paper II: Scientific Assistant (IMD) / JE (Telecom) technical parts; no live equivalent and outside the allowed new subjects for this fragment (civil/mechanical/electrical). Part-F Physics could fit basic-science-engineering if the caller extends scope.
- Part-E (Electronics and Telecommunication Engineering) — Paper II — national-ssc-junior-engineer-je/2026.txt p.29 L1437: Part-E (Electronics and Telecommunication Engineering) — Paper II: Scientific Assistant (IMD) / JE (Telecom) technical parts; no live equivalent and outside the allowed new subjects for this fragment (civil/mechanical/electrical). Part-F Physics could fit basic-science-engineering if the caller extends scope.
- Part-F (Physics) — Paper II — national-ssc-junior-engineer-je/2026.txt p.30 L1490: Part-F (Physics) — Paper II: Scientific Assistant (IMD) / JE (Telecom) technical parts; no live equivalent and outside the allowed new subjects for this fragment (civil/mechanical/electrical). Part-F Physics could fit basic-science-engineering if the caller extends scope.
- Part-G (Telecommunication Engineering) — Paper II — national-ssc-junior-engineer-je/2026.txt p.31 L1560: Part-G (Telecommunication Engineering) — Paper II: Scientific Assistant (IMD) / JE (Telecom) technical parts; no live equivalent and outside the allowed new subjects for this fragment (civil/mechanical/electrical). Part-F Physics could fit basic-science-engineering if the caller extends scope.

### Spot checks (verbatim)

- **civil-engineering › Soil Mechanics (Geotechnical Engineering)** — national-ssc-junior-engineer-je/2026.txt p.23 L1172: Part-A (Civil Engineering): "Soil Mechanics (Geotechnical"
- **electrical-engineering › Special Electric Machines and Synchronous Generators** — national-ssc-junior-engineer-je/2026.txt p.26 L1319: Part-B (Electrical Engineering): "Special Electric Machines and Synchronous Generators: Fractional Motors,"
- **mechanical-engineering › Advanced Manufacturing Processes** — national-ssc-junior-engineer-je/2026.txt p.28 L1383: Part- C (Mechanical Engineering): "Advanced Manufacturing Processes: Jigs and Fixture/ CNC Milling Machine"
