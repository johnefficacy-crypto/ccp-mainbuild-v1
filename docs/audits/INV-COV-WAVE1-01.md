# INV-COV-WAVE1-01 — Wave 1 syllabus mapping onto shared topics

Mode: investigation only. No code, migration, coverage, pack or topic writes. No live DB.
Branch `inv/INV-COV-WAVE1-01`, cut from `origin/main` at `bc02102`.
Companion files: `workbench/sql/INV-COV-WAVE1-01_census.sql` (read-only census, **not run**) and
`docs/audits/INV-COV-WAVE1-01_sources_needed.md`.

## Summary

| Exam (slug) | Pattern pack | Sections (official) | Mapped shared topics | Syllabus gaps | NEW-CONTENT | Readiness |
|---|---|---|---|---|---|---|
| SSC CGL (`national-ssc-combined-graduate-level-cgl`) | **exists** (T-I ok; T-II incomplete, 8 defects) | T-I 4 · T-II P-I S-I..IV, P-II, P-III | 40 (QA 11, GIR 9, ENG 7, GK 7, CK 6) + P-III econ/finance/accounts (census) | non-verbal reasoning, clerical matching, spellings/homonyms, everyday science, art & culture, CAG/Finance Commission | Statistics (P-II); Non-verbal & figural reasoning; Clerical aptitude; Everyday science | **READY-FOR-COVERAGE** (T-I + T-II P-I); P-II NEEDS-CONTENT |
| SSC CHSL (`national-ssc-combined-higher-secondary-level-chsl`) | **new** (official text complete) | T-I 4 · T-II S-I..III + skill test | 40 (QA 11, GIR 9, ENG 7, GK 7, CK 6) | as CGL | Non-verbal; Everyday science | **READY-FOR-COVERAGE** (after pack import) |
| SSC MTS & Havaldar (`national-ssc-multi-tasking-staff-mts-havaldar`) | **new** | S-I 2 · S-II 2 | 23 (QA 9, GIR 4, GK 5, ENG 5) | jumbling, non-verbal, environmental studies; calendar/clock sit under QA | Non-verbal; Everyday science & environment | **READY-FOR-COVERAGE** (after pack import) |
| SSC GD (`national-ssc-gd-constable`) | **new** | 1 paper, 4 parts | 23 (QA 8, GIR 4, GK 7, ENG 4) | GI&R is "principally non-verbal"; Hindi alternative | Non-verbal (blocking for GIR depth); Hindi Language | **NEEDS-CONTENT** (GIR) — other 3 parts ready |
| SSC CPO (`national-ssc-cpo-delhi-police-capf-sub-inspector`) | **new** | P-I 4 · P-II 4 | 34 (QA 11, GIR 9, ENG 7, GK 7) | as CGL T-I | Non-verbal; Clerical; Everyday science | **READY-FOR-COVERAGE** (after pack import) |
| RRB NTPC (`rrb-ntpc`) | **new** | — | — | — | General Science? (unconfirmed) | **BLOCKED-SOURCE** |
| RRB Group D (`national-rrb-group-d-level-1`) | **new** | — | — | — | General Science (Physics/Chem/Bio, class 10) | **BLOCKED-SOURCE** |
| IBPS PO (`ibps-po`) | **new** | Pre 3 · Mains 4 + descriptive | 45 (GIR 12, QA 10, ENG 7, GK 7, FIN 7, ECO 2) + banking subject (census) | syllabus lines ABSENT from notification | Descriptive English; Banking awareness pool scope | **BLOCKED-SOURCE** (syllabus); mapping provisional |
| IBPS Clerk (`national-ibps-clerk`) | **new** | Pre 3 · Mains 4 | 45 (as PO) | syllabus ABSENT | Banking pool scope | **BLOCKED-SOURCE** (syllabus) |
| IBPS RRB Officer Scale I (`national-ibps-rrb-officer-scale-i-ii-iii`) | **new** | Pre 2 · Mains 5 | 51 (GIR 12, QA 10, ENG 7, CK 6, GK 7, FIN 7, ECO 2) | syllabus ABSENT; Hindi option | Hindi Language; Banking pool scope | **BLOCKED-SOURCE** (syllabus) |
| IBPS RRB Office Assistant (`national-ibps-rrb-office-assistant`) | **new** (same document as Scale I) | Pre 2 · Mains 5 | 51 (as Scale I) | as Scale I | as Scale I | **BLOCKED-SOURCE** (syllabus) |
| SBI PO (`sbi-po`) | **new** | Pre 3 · Mains 4 + descriptive + Phase III | 51 (as IBPS PO + CK 6) | syllabus ABSENT; Prelims per-section marks ABSENT | Descriptive (email/situation/report/précis) | **BLOCKED-SOURCE** (syllabus + Pre marks) |
| SBI Clerk (`national-sbi-clerk-junior-associate`) | **new** | Pre 3 · Mains 4 + LLPT | 51 (as IBPS Clerk + CK 6) | syllabus ABSENT | Banking pool scope | **BLOCKED-SOURCE** (syllabus) |
| RBI Assistant (`national-rbi-assistant`) | **new** | Pre 3 · Mains 5 + LPT | 51 (GIR 12, QA 10, ENG 7, CK 6, GK 7, FIN 7, ECO 2) | syllabus ABSENT | Banking pool scope | **BLOCKED-SOURCE** (syllabus) |
| NABARD Grade A (core fix) | exists | P-I 8 · P-II 3 | parents of 360 locked rows (ESI 9, ARD 10, CK 6, DM 5 + QRE/GK parents) | — | — | **READY-FOR-COVERAGE** (census Q4 first) |
| RBI Grade B (core fix) | **missing** (no pack) | P-I 4 (counts ABSENT) · P-II 3 papers | parents of 254 locked rows | P-I section counts ABSENT | — | **READY-FOR-COVERAGE** for P-II re-section; P-I **BLOCKED-SOURCE** (handout) |
| SEBI / PFRDA / IFSCA (core fix) | exist | P1 Paper 1 + Paper 2 · P2 Paper 1 + Paper 2 | 415 / 249 / 298 locked rows to re-section | — | — | **READY-FOR-COVERAGE** (re-create + reject; no PATCH path) |

Topic counts are shared **topic-level** (macro) rows. Microtopics come in automatically under a covered macro
(roadmap descendant walk, `app/backend/app/study_os/roadmap.py:246-266`).

### Material findings (change the approach)

1. **All 14 Wave 1 slugs exist.** Migration 312's guard asserts every one (`312_reg_fix_1_registry_data.sql:262-288`).
   RBI Grade B is `rbi-grade-b`. NABARD's live slug is `national-nabard-grade-a`; `nabard-grade-a` was retired as a
   duplicate (`312:428-433`). IBPS RRB Officer Scale I has no exam of its own. It is the combined
   `national-ibps-rrb-officer-scale-i-ii-iii`, and Scale II/III are single-level variants in the same notification.
2. **Coverage needs sections, and sections come from a pattern pack.** A coverage row's `section_id` must reference
   an `exam_phase_sections` row in the row's phase (`030:100`), and the CMS create validates that
   (`docs/runbooks/cov-csat-1-…md`). Twelve of the 14 Wave 1 exams have **no pattern pack**
   (only `national-ssc-combined-graduate-level-cgl` has one). So every one of them needs a PATTERN-DATA-1 pack import
   before a COV-CSAT-1-style batch can set `section_id`. This is a prerequisite, not NEW-CONTENT.
3. **No path moves an existing coverage row onto a section.** `PATCH /topic-coverage/{id}` accepts only depth,
   difficulty, priority, high-yield, confidence, basis and notes (`app/backend/app/api/admin_exam_intelligence.py:1039-1053`,
   `extra="forbid"`). The CMS exposes list and create only (`admin_exam_intel_cms.py:2772-2792`). Re-sectioning
   SEBI/PFRDA/IFSCA, NABARD, RBI Grade B and SSC CGL therefore means **create a new phase+section row and reject the
   old exam-wide row**. That is the COV-CSAT-1 shape (create→lock new, lock→reject flat).
4. **Banking pools: coverage alone will not give practice.** `authored_scope.EXAM_TOPIC_KEYS` keys finance-family
   topics only to `sebi` / `pfrda` / `ifsca` (`app/backend/app/exam_intelligence/authored_scope.py:81-85`).
   `BODY_AGNOSTIC_SUBJECTS` is only QA / GIR / English / GK (`:90-95`). Computer Knowledge, Finance, Economics and
   Banking topics therefore serve **no authored rows** to IBPS, SBI or RBI Assistant (or to SSC CGL Paper-III), even
   once their coverage is locked. QRE/GK coverage works through the body-agnostic rule. Every Wave 1 exam already has
   an `EXAM_TIERS` entry (`:103-126`) and an `EXAM_AGNOSTIC_SUBJECTS` entry (`:141-162`). Out of scope here, but the
   Banking batch should not be expected to light up Financial Awareness or Computer practice until a scoping change
   lands.
5. **NABARD / RBI "no visible tree" is not explained by the roadmap code alone.** `load_roadmap_inputs` walks
   uncovered ancestors (`roadmap.py:218-240`) and the Subject Hub keeps them too (`subjects.py:485-494`). A locked
   microtopic under an uncovered but active, same-subject parent therefore *does* render under that parent. A parent is
   dropped only in three cases: it is inactive, it sits in another subject (the walk filters `.in_("subject_id", …)`),
   or the covered row has no parent (an orphan or flat topic). Census Q4 classifies every locked row into exactly
   those buckets. Q4 decides between "cover parents" and "re-tag"; see Q4 below.
6. **SSC CGL Tier-II pack is incomplete** (details in Q1): no Paper-II Statistics, no DEST, sections not split by
   subject, CKT not marked qualifying.
7. **RRB NTPC / Group D: no notification in the repo, and the web is unreachable from this session.** The fetch of
   the official sites and of non-official mirrors was refused by the session network allowlist (2026-12-12). Both
   are BLOCKED-SOURCE.

### Conventions used below

- **Topic identity.** The QRE trees (`quantitative-aptitude`, `general-intelligence-reasoning`, `english-language`)
  were created outside the migration set and their topic-level ids are live-only (`277:20-27`, `305`, `306`). Topics
  are named here as `subject-slug › Topic name` from `workbench/corpus/qre/lists/<subject>.tsv` (column `topic`,
  the live parent name). A later script must resolve them by `(subject_id, name, parent_topic_id IS NULL)`, the way
  `scripts/cov_csat_1.py` derives its targets, and STOP on a miss. Ids are quoted where the repo has them:
  - GK sections (`273`): History `05d91fb6`, Geography `c7f0e071`, Polity `e8948b78`, Indian Economy `40066b89`,
    General Science `424cc8f1`, Miscellaneous `343ffe9a`. International Relations is in the QRE-GK list but no
    migration creates it, so it is live-only.
  - Computer Knowledge / Decision Making / ESI / ARD topics (`275`), by slug.
  - Finance / Economics topics: `workbench/catalogs/ga_topic_ids_live.json → finance_economics_macro`.
- **Subject ids** come from the pattern packs: QA `5555…551`, English `5555…552`, GIR `5555…553`, GK `cf18392b`,
  CK `0f2ac69b`, Finance `eb273a33`, Economics `ede9de7a`, Financial Awareness `05ab8348`, Banking `eefc39fd`,
  Commerce-Accountancy `98ae4097`, Management `4b80764c`, Costing `fad2870e`, Companies Act `a6947c3f`,
  Pension `9c58a847`, Insurance `33c1f18c`, IFSCA/GIFT `c0717000`, ESI `1a874661`, ARD `dd3d3bf2`, DM `1f91467a`.
- **Over-inclusion is evaluated at two levels.** Covering a macro pulls in *all* of its active microtopics. A macro is
  EXCLUDED when most of its children are off-syllabus. When only a few children are off-syllabus, it is kept and
  marked *child over-inclusion*. Only a topic-level batch is proposed; microtopic-level exclusion would need its own
  design.
- **Current affairs** ("current events", "RBI circulars") are served by the CA module, not by topic coverage. They
  are listed as CA, not as gaps.

---

## Q1 — Pattern

Sources: notification text under `workbench/eligibility/sources/<slug>/<year>.txt` (pdftotext of the official PDF;
the URL is in each `<year>.manifest.json`). Line numbers are into `<year>.txt`. Every fact below was extracted from
those files. The odd values (IBPS PO Prelims QA 35 Q / 30 marks, SBI PO Prelims English 40 Q, CGL T-II English 45 /
GA 25) were re-read directly.

### SSC family

**SSC CGL 2026.** Pack exists: `workbench/pattern/packs/national-ssc-combined-graduate-level-cgl/2026-tier-{i,ii}.json`.
Source: notice, `2026.txt`.
- **Tier-I** (L1208-1230): GI&R 25/50, GA 25/50, QA 25/50, English Comprehension 25/50. 60 min, 15-min sectional
  timer, −0.50. Matches the pack.
- **Tier-II Paper-I**, Session-I, 2 h 15 min (L1239-1292):
  - S-I: Mathematical Abilities 30 + Reasoning 30, 60 Q / 180 marks, 30 + 30 min.
  - S-II: English 45 + GA 25, 70 Q / 210 marks, 40 + 20 min.
  - S-III: Computer Knowledge Test, 20 Q / 60 marks, 15 min, qualifying (L1400-1413).
  - −1 per wrong answer in S-I..S-III (L1396-1398).
  - S-IV DEST, Session-II: 15 min, ~2,000 key depressions, qualifying (L1298-1301, L1421-1428).
- **Paper-II** Statistics: 100 Q / 200 marks / 2 h / −0.50. Sat only by those shortlisted for JSO and SI Gr-II
  (L1305-1311, L1327-1332).
- **Paper-III** General Studies (Finance & Economics): 100 Q / 200 marks / 2 h / −0.50, AAO only (L1313-1334).
  Part A Finance & Accounts 80, Part B Economics & Governance 120 (L1681, L1700).

Tier-II pack defects (each verified against the text):
1. Paper-II Statistics missing.
2. DEST missing.
3. S-I and S-II not split by subject (only 60 / 70 combined).
4. CKT not marked qualifying.
5. Paper-III sits in the Paper-I phase with no AAO-only flag and no 80 / 120 split.
6. No phase `duration_mins`.
7. No Paper / Session grouping (PAPER-TIME-1 `papers[]` would carry it).
8. An evidence quote has a pdftotext column jumble ("General Awareness 45 25"). The totals are still right.

**SSC CHSL 2026.** No pack. Source: `…-chsl/2026.txt`, Notice_of_adv_chsle_2026.pdf.
- **Tier-I** (L914-952): English 25/50, GI 25/50, QA 25/50, GA 25/50. 60 min (15 × 4), −0.50. Qualifying for Tier-II
  only (L1555-1599).
- **Tier-II Session-I**, 2 h 15 min, −1 in S-I..S-III (L1068-1100):
  - S-I: Mathematical Abilities 30 + Reasoning 30, 180 marks, 30 + 30 min.
  - S-II: English 40 + GA 20, 180 marks, 40 + 20 min.
  - S-III: CKT 15 Q / 45 marks, 15 min, qualifying.
  - Merit = S-I + S-II (L1599).
- **Session-II**: S-IV skill / typing test, qualifying (L1025-1042, L1109-1197).

**SSC MTS & Havaldar 2025.** No pack. Source: `…-mts-havaldar/2025.txt`.
- **Session-I**, 45 min, no negative marking, qualifying (L810-837, L1200-1209): Numerical & Mathematical Ability 20/60,
  Reasoning & Problem Solving 20/60.
- **Session-II**, 45 min, −1, merit (L815-838, L1219-1220): General Awareness 25/75, English 25/75.
- Sectional timing ABSENT.
- Havaldar adds PET / PST (L891-965).

**SSC GD Constable 2026.** No pack. Source: `…-gd-constable/2026.txt`.
- One CBE (L729-752): GI&R 20/40, GK & GA 20/40, Elementary Maths 20/40, English/Hindi 20/40. 60 min with no sectional
  timer, −0.25, matriculation level.
- Then PET, PST and medical (L833-953).

**SSC CPO 2026.** No pack. Source: `…-cpo-…/2026.txt`.
- **Paper-I** (L766-808): GI&R / GK&GA / QA / English, 25 Q / 25 marks each. 1 h (15 × 4), −0.25. Used to shortlist
  for PST/PET.
- **Paper-II** (L782-809), merit (L1275-1277): GI&R / GK&GA / QA 20 Q / 40 marks each in 1 h (20 × 3), plus English
  Comprehension 100 Q / 200 marks in its own 1 h. −0.50.
- PST / PET qualifying (L1019-1020).

### Railways family

**RRB NTPC, RRB Group D: BLOCKED-SOURCE.** No notification text in `workbench/eligibility/sources/`. The official
hosts (rrbcdg.gov.in, rrbapply.gov.in) and the non-official mirrors (testbook.com) were unreachable from this session
(network allowlist, 2026-12-12). No fact is recorded.

### Banking family

None of the eight banking notifications contains a syllabus. Each defers detail to an Information Handout or an
"Acquaint Yourself" booklet.

**IBPS PO (CRP PO/MT-XVI, 2026).** Source: `ibps-po/2026.txt`.
- **Prelims** (L679-688): English 30/30, QA **35/30**, Reasoning **35/40**. 20 min each, sectional cut-offs.
- **Mains** (L694-719), 160 min objective:
  - Reasoning 40/60/45 min.
  - General / Economy / Banking / Digital / Financial Awareness incl. RBI circulars 50/60/35 min.
  - English 40/20/35 min.
  - Data Analysis & Interpretation 40/60/45 min.
  - Descriptive (Essay + Comprehension) 2/25/30 min.
- −0.25 at both stages (L764-769). Interview 100, 80:20 (L827-829).

**IBPS Clerk (CRP CSA-XVI, 2026).** Source: `national-ibps-clerk/2026.txt`.
- **Prelims** (L784-795): English 30/30, Numerical Ability 35/35, Reasoning 35/35. 20 min each.
- **Mains** (L804-818): General / Financial Awareness 40/50/20 min, General English 40/40/35, Reasoning 40/60/35,
  QA 40/50/35.
- −0.25 (L909-916). Merit = Mains only (L928).

**IBPS RRB CRP-XV (2026).** Source: the same PDF for Officer Scale I and Office Assistant (md5-identical text).
- Scale I (L1033-1074):
  - Prelims: Reasoning 40/40/25, QA 40/40/20.
  - Mains: Reasoning 40/50/30, Computer 40/20/15, GA 40/40/15, English **or** Hindi 40/40/30, QA 40/50/30.
  - Interview 80:20 (L1288-1291).
- Office Assistant (L1025-1061): the same shape with "Numerical Ability", and no interview.
- −0.25 at all stages (L1198-1204).

**SBI PO (CRPD/PO/2026-27/09).** Source: `sbi-po/2026.txt`.
- **Prelims** (L314-324): English 40 Q, QA 30 Q, Reasoning 30 Q. 20 min each, total 100 marks. **Per-section marks
  are ABSENT** (the column is blank in both extractions). No sectional cut-off.
- **Mains** (L327-348):
  - Reasoning & Computer Aptitude 40/60/50.
  - Data Analysis & Interpretation 30/60/45.
  - General / Economy / Banking Awareness 60/60/45.
  - English 40/20/40.
  - Descriptive (email, situation analysis, report/précis) 3/30/30.
- −0.25 (L356-359). Phase III: psychometric, GE 20, interview 30. 75:25 normalisation (L364-386).

**SBI Clerk (CRPD/CR/2026-27/17).** Source: `national-sbi-clerk-junior-associate/2026.txt`.
- **Prelims** (L335-353): English 30/30, Numerical 35/35, Reasoning 35/35, 20 min each.
- **Mains** (L361-388): General / Financial Awareness 50/50/35, English 40/40/35, QA 50/50/45,
  Reasoning & Computer Aptitude 50/60/45.
- −0.25. LLPT is qualifying (L391-411).

**RBI Assistant 2025.** Source: `national-rbi-assistant/2025.txt`.
- **Prelims** (L213-221): English 30/30, Numerical 35/35, Reasoning 35/35, 20 min each.
- **Mains** (L223-232): Reasoning, English, Numerical, GA (25 min), Computer Knowledge (20 min), 40/40 each,
  135 min.
- −0.25 (L245-246). LPT mandatory (L235-271).

### Core-fix exams (M2)

**NABARD Grade A 2025.** Pack exists: `2025-phase-{i,ii}.json`.
- Agrees with the text on every count.
- Omissions, not conflicts:
  - qualifying vs merit split (L765-771);
  - descriptive "6 asked, attempt 4" (L789-799);
  - specialist / Legal Paper II, psychometric test and interview not modelled.

**RBI Grade B 2026: no pack.** Source: `rbi-grade-b/2026.txt`.
- **Phase I** (L1853-1876): GA, English, QA, Reasoning, 200 marks in 120 min with separate test times. **Per-section
  counts / marks / time are ABSENT** (deferred to the Information Handout, L1873). Negative marking is not stated.
- **Phase II** (L1899-1939):
  - Paper-I ESI: 30 Q / 50 marks / 30 min objective + 50 marks / 90 min descriptive (attempt 4 of 6).
  - Paper-II English Writing: 3 Q / 100 marks / 90 min.
  - Paper-III Finance & Management: same split as Paper-I.
- Interview 75 (L1956).
- DEPR / DSIM schemes are in Appendix-III (L2133+). Out of Wave 1.

**SEBI / PFRDA / IFSCA.** Packs exist (`sebi-grade-a/2025-*`, `pfrda-grade-a/2026-*`, `ifsca-grade-a/2025-*`).
Section-to-subject lists are reproduced in Q4.

---

## Q2 — Syllabus → shared topics

Abbreviations: **QA** = `quantitative-aptitude`, **GIR** = `general-intelligence-reasoning`, **ENG** = `english-language`,
**GK** = `general-knowledge`, **CK** = `computer-knowledge`.

The shared topic universe (live parents, from the QRE / GK lists and migration 275):

| Subject | Topics |
|---|---|
| QA (11) | Algebra, Data Interpretation, Geometry and Mensuration, Number System, Percentage, Profit and Loss, Ratio and Proportion, Simplification, Speed Time and Distance, Time and Work, Trigonometry |
| GIR (12) | Analogy and Classification, Blood Relation, Coding-Decoding, Critical Reasoning, Direction and Distance, Inequalities, Input-Output, Order and Ranking, Puzzles, Seating Arrangement, Series, Syllogism |
| ENG (8) | Cloze Test, Error Spotting, Fill in the Blanks, Idioms and Phrases, Reading Comprehension, Sentence Improvement, Vocabulary, Workplace and Interpersonal Communication |
| GK (7) | General Science, Geography, History, Indian Economy, Indian Polity and Constitution, International Relations, Miscellaneous |
| CK (6, `275`) | Computer Fundamentals and Evolution, Hardware Peripherals and Storage, Operating Systems and File Management, Office Productivity Software, Networking and the Internet, Cyber Security and Digital Literacy |

### SSC CGL / CHSL / CPO

The QA, GIR, English and GA syllabi are word-for-word the same family across the three notices: CGL L1460-1516 and
L1518-1615, CHSL L1199-1343, CPO L853-901.

**Quantitative Aptitude / Mathematical Abilities**

| Syllabus line | Mapped topic |
|---|---|
| whole numbers, decimals, fractions, relationships between numbers | QA › Number System; QA › Simplification |
| Percentage | QA › Percentage |
| Ratio & Proportion, Averages, Partnership, Mixture & Alligation | QA › Ratio and Proportion |
| Square roots | QA › Simplification |
| Interest, Profit & Loss, Discount | QA › Profit and Loss |
| Time & distance | QA › Speed Time and Distance |
| Time & work | QA › Time and Work |
| algebraic identities, surds, graphs of linear equations | QA › Algebra |
| triangle centres, congruence / similarity, circle chords and tangents; mensuration of 2-D and 3-D figures | QA › Geometry and Mensuration (305 added the theorem leaves) |
| trig ratios, degree / radian, identities, complementary angles, heights and distances | QA › Trigonometry (305) |
| histogram, frequency polygon, bar, pie | QA › Data Interpretation |
| T-II: mean, median, mode | QA › Ratio and Proportion (Median and mode, 305) |

- **Gap.** T-II "standard deviation, simple probabilities" has no leaf: probability exists only as "Permutations,
  combinations and counting" under Number System. Degree / radian measure has no leaf. Elementary surds sits under
  Simplification only.
- **Child over-inclusion.** Algebra › "Quadratic equations — root comparison"; Data Interpretation › Caselet DI,
  Data sufficiency, Set-based DI; Number System › Wrong-term series, Clocks and calendars, PnC. These are
  banking-style leaves. Keep the macros.
- **Exclude.** None at macro level.

**General Intelligence & Reasoning**

| Syllabus line | Mapped topic |
|---|---|
| Semantic / Symbolic / Number analogy, classification | GIR › Analogy and Classification |
| Semantic / Number series, Trends | GIR › Series |
| Coding & de-coding; small / capital letter coding | GIR › Coding-Decoding |
| statement conclusion, drawing inferences, critical thinking | GIR › Critical Reasoning |
| syllogistic reasoning, Venn diagrams | GIR › Syllogism (Venn diagram leaf added in 308) |
| Numerical / symbolic operations | GIR › Input-Output (Mathematical operations — sign interchange leaf, 306) |
| relationship concepts | GIR › Blood Relation |
| space orientation | GIR › Direction and Distance |
| problem solving, analysis | GIR › Order and Ranking |

- **Gap.** Figural analogy / classification / series; space visualization; punched hole and pattern folding; figural
  pattern completion; embedded figures. None has a leaf, and the QRE brief forbids figure questions
  (`workbench/corpus/qre/BRIEF_QRE.md`, "No figure/image questions").
- **Gap.** Word building; Indexing; Address matching; Date & city matching; Classification of centre codes / roll
  numbers (clerical aptitude).
- **Gap.** Emotional and social intelligence.
- **Exclude.** GIR › Puzzles, Seating Arrangement, Inequalities. These are banking item types not in the SSC
  syllabus; every one of their leaves is a banking pattern (floor / box / scheduling puzzles, coded inequalities).
- **Child over-inclusion.** Input-Output › Shifting and rearrangement machine; Critical Reasoning › Course of action,
  Strengthening / weakening.

**English Comprehension / English Language**

| Syllabus line | Mapped topic |
|---|---|
| Spot the error | ENG › Error Spotting |
| Fill in the blanks | ENG › Fill in the Blanks |
| Synonyms, antonyms, one-word substitution | ENG › Vocabulary |
| Idioms & phrases | ENG › Idioms and Phrases |
| Improvement of sentences; shuffling of sentence parts / sentences | ENG › Sentence Improvement (para jumble leaf, 306) |
| Active / passive, direct / indirect | ENG › Error Spotting (306 leaves under "Grammar transformations") |
| Cloze passage | ENG › Cloze Test |
| Comprehension passage | ENG › Reading Comprehension |

- **Gap.** Spellings / mis-spelt words; homonyms.
- **Exclude.** ENG › Workplace and Interpersonal Communication (a regulator descriptive-paper topic).
- CGL Tier-I English Comprehension has no topic list (L1510-1512). It is mapped from the Tier-II list.

**General Awareness**

| Syllabus line | Mapped topic |
|---|---|
| History, Culture | GK › History |
| Geography | GK › Geography |
| Economic scene | GK › Indian Economy |
| General polity, Indian Constitution | GK › Indian Polity and Constitution |
| Scientific research, everyday science | GK › General Science |
| India and its neighbouring countries | GK › International Relations |
| sports, books, awards (customary in SSC) | GK › Miscellaneous |

- **Gap.** Art & culture has no topic: the History leaves are texts, empires and freedom movement only.
- **Gap.** Everyday physics, chemistry and biology. GK › General Science's 7 leaves are astronomy, space, computing,
  institutions and units; there is no Physics, Chemistry, Biology or Environment leaf.
- Current events → CA.

**Computer Knowledge / Computer Proficiency** (CGL T-II S-III, L1597-1615; CHSL L1321-1335)

| Syllabus line | Mapped topic |
|---|---|
| Computer basics (organisation, CPU, I/O, memory, ports) | CK › Computer Fundamentals and Evolution; Hardware Peripherals and Storage |
| Windows Explorer, keyboard shortcuts, Windows | CK › Operating Systems and File Management |
| MS Word, Excel, PowerPoint | CK › Office Productivity Software |
| Internet, e-mail, browsing, e-Banking | CK › Networking and the Internet |
| Networking devices and protocols, threats, prevention | CK › Networking and the Internet; Cyber Security and Digital Literacy |

No gap at topic level; e-Banking is a probable leaf gap. Nothing to exclude.

**CGL Paper-III General Studies (Finance & Economics)** (L1679-1766)

| Syllabus line | Mapped topic |
|---|---|
| Part A, financial accounting | `commerce-accountancy` topics (topic names are live-only; census Q3 / Q5) |
| Basic economics, demand & supply, elasticity | Economics › Microeconomics — Demand, Supply & Elasticity (`55472e64`) |
| Production and cost | Economics › Microeconomics — Demand, Supply & Elasticity (`55472e64`) |
| Market forms | Economics › Market Structures (`267f706a`) |
| National income | Economics › National Income (`15359774`) |
| Money & banking, monetary policy | Economics › Money & Banking (`d1a300c4`), Monetary Policy (`0160adef`) |
| Fiscal policy, budget, FRBM | Economics › Public Finance (`52b2c231`) |
| Balance of payments | Economics › External Sector (`44e55f60`) |
| Reforms since 1991 | GK › Indian Economy |
| Role of IT in governance | GK › General Science (Digital public platforms leaf) |

- **Gap.** CAG and the Finance Commission (no leaf; nearest is GK Polity "Statutory commissions").
- **Gap.** Poverty, unemployment, infrastructure.
- Part A probably over-includes from `commerce-accountancy` (built for SEBI / PFRDA / IFSCA). Decide per topic from
  census Q3.

**CGL Paper-II Statistics**: no subject exists. See Q3.

### SSC MTS & Havaldar (L864-890)

| Section | Mapped topics | Gaps | Excluded |
|---|---|---|---|
| Numerical & Mathematical Ability | QA › Number System (LCM / HCF), Simplification (BODMAS, squares), Percentage, Ratio and Proportion (averages, direct / inverse proportion), Time and Work, Profit and Loss (SI, discount), Geometry and Mensuration (area / perimeter, lines & angles), Speed Time and Distance, Data Interpretation (simple graphs) — **9** | — | Algebra, Trigonometry |
| Reasoning & Problem Solving | GIR › Series (alpha-numeric), Coding-Decoding, Analogy and Classification, Direction and Distance — **4** | jumbling; non-verbal diagrams; age calculation and calendar / clock (leaves live under QA Ratio and Proportion › Ages and QA Number System › Clocks and calendars, a cross-subject placement) | Puzzles, Seating, Inequalities, Input-Output, Syllogism, Critical Reasoning, Blood Relation, Order and Ranking |
| General Awareness | GK › History, Geography, Indian Polity and Constitution (civics), Indian Economy, General Science — **5** | Art & culture; environmental studies; class-10 science | GK › International Relations, Miscellaneous |
| English | ENG › Vocabulary, Error Spotting, Fill in the Blanks, Sentence Improvement, Reading Comprehension — **5** | — | Cloze, Idioms, Workplace |

### SSC GD Constable (L783-816)

| Part | Mapped topics | Gaps | Excluded |
|---|---|---|---|
| A GI&R ("principally non-verbal") | GIR › Analogy and Classification, Series, Coding-Decoding, Direction and Distance (spatial orientation) — **4** | **most of the section**: spatial visualisation, visual memory, figural classification, non-verbal series | all banking GIR macros |
| B GK & GA | GK › all 7 ("especially sports" → Miscellaneous; neighbouring countries → International Relations) | culture; everyday science | — |
| C Elementary Maths | QA › Number System, Simplification, Percentage, Ratio and Proportion, Profit and Loss (interest, discount), Geometry and Mensuration (mensuration), Speed Time and Distance, Time and Work — **8** | — | Algebra, Trigonometry, Data Interpretation |
| D English / Hindi | ENG › Reading Comprehension, Vocabulary, Error Spotting, Fill in the Blanks — **4** | Hindi has no subject | Cloze, Idioms, Sentence Improvement, Workplace |

### Banking (IBPS PO / Clerk / RRB, SBI PO / Clerk, RBI Assistant)

**PROVISIONAL.** No banking notification states syllabus lines (Q1), so this mapping is by section name only. It is
not by syllabus line. The repo grounding is that the QRE catalogue was grown *from* banking and regulator corpora
(`305:4-8`). The QRE brief also defines `foundation` = IBPS / SBI Clerk level and `officer` = IBPS / SBI PO level.
Confirm the mapping against the handouts listed in the sources-needed file before any write.

| Section (name varies) | Mapped topics | Excluded |
|---|---|---|
| Reasoning Ability | GIR › all 12 | — |
| Quantitative Aptitude / Numerical Ability / Data Analysis & Interpretation | QA › Simplification, Number System, Data Interpretation, Algebra, Percentage, Profit and Loss, Ratio and Proportion, Speed Time and Distance, Time and Work, Geometry and Mensuration — **10** | QA › Trigonometry |
| English Language | ENG › Reading Comprehension, Cloze Test, Error Spotting, Fill in the Blanks, Sentence Improvement, Vocabulary, Idioms and Phrases — **7** | ENG › Workplace and Interpersonal Communication |
| General / Economy / Banking / Financial Awareness | GK › all 7 (static). Finance › Financial System & Regulatory Bodies (`53650367`), Banking Regulation & NBFCs (`60744a81`), Payments, Fintech & Digital Finance (`b3ed1a9b`), Financial Inclusion & Technology (`e0f205f1`), Money Market (`8a8d14e3`), Inflation — Measurement (`03ce211a`), Public Finance & Taxation (`1ff7dd75`) — **7**. Economics › Monetary Policy (`0160adef`), Money & Banking (`d1a300c4`) — **2**. Banking subject (`eefc39fd`, 30 leaves: RBI functions, bank types, NABARD / SIDBI / EXIM / NHB, payment systems, NBFCs) — topic-level ids live-only, census | Finance › Derivatives, Debt Market & Bond Analytics, Capital Market (both), Mutual Funds, Securities Market Regulation, Financial Risk Management, Financial Concepts & Analysis (officer-regulator depth). Economics › IS–LM, Output & Employment Determination, Market Structures, Microeconomics |
| Computer Knowledge / Computer Aptitude (RRB, SBI PO / Clerk Mains, RBI Asst) | CK › all 6 | — |
| RBI circulars, current events | CA | — |

- **Child over-inclusion (officer vs foundation).** None at macro level. The tier split is handled by
  `metadata.exam_tier` and `EXAM_TIERS`, not by coverage.

---

## Q3 — Exam-specific gaps and NEW-CONTENT

| Gap (exam · section) | Existing tree in repo? | Verdict |
|---|---|---|
| Banking / Financial Awareness (all banking) | Yes. `finance`, `economics` and `banking` subjects (`workbench/catalogs/topic_catalog_regulatory.json`, `ga_topic_ids_live.json`). | **Reuse.** No new content; topics mapped in Q2. **Blocker for practice:** finance-family topics are keyed to SEBI / PFRDA / IFSCA (`authored_scope.py:81-85`) and `banking` leaves carry `exams:["ifsca"]`, so banking exams get coverage but no authored pool (finding 4). |
| Computer Knowledge (CGL / CHSL CKT, IBPS RRB, SBI, RBI Asst) | Yes. `computer-knowledge`, 6 topics / 32 leaves (`275`). | **Reuse.** Pool: CK is not body-agnostic (`authored_scope.py:90-95`), so only NABARD PYQs exist today (census Q3). |
| Insurance (LIC) | Yes. `insurance` subject (26 leaves, IFSCA). | Not Wave 1 (LIC AAO is Wave 2). |
| Descriptive English: IBPS PO (essay + comprehension), SBI PO (email / situation / report / précis), RBI Gr B P-II, NABARD P-II P-I, SEBI / PFRDA / IFSCA P-II P-1 | **No.** `english-language` has no writing topic. UPSC Essay is a separate theme taxonomy (`265_essay_theme_taxonomy.sql`, `essay_themes_live.json`) and is not reusable. | **NEW-CONTENT.** `english-language › Descriptive Writing` with: Essay writing, Précis writing, Letter and e-mail writing, Report writing, Situation analysis, Comprehension (written answers). Source lines: IBPS PO L715-719, SBI PO L339-343, NABARD L942-944, RBI Gr B L2001-2004. |
| SSC CGL Paper-II Statistics (JSO / SI-II) | **No** statistics subject (no migration or catalogue match). | **NEW-CONTENT.** Subject `statistics`, topics (L1617-1677): Collection, Classification and Presentation of Data; Measures of Central Tendency; Measures of Dispersion; Moments, Skewness and Kurtosis; Correlation and Regression; Probability Theory; Random Variables and Probability Distributions; Sampling Theory; Statistical Inference; Analysis of Variance; Time Series Analysis; Index Numbers. |
| SSC non-verbal and figural reasoning (CGL, CHSL, CPO, MTS; **dominant in GD**) | No. The QRE brief forbids figure questions. | **NEW-CONTENT.** `general-intelligence-reasoning › Non-verbal Reasoning` with: Figural analogy, Figural classification, Figural series, Paper folding and punched hole, Pattern completion, Embedded figures, Mirror and water images, Spatial visualisation, Visual memory. Needs a figure-capable authoring path; that is a product decision, not just content. |
| SSC clerical aptitude (CGL / CHSL / CPO GIR) | No. | **NEW-CONTENT.** `general-intelligence-reasoning › Clerical Aptitude` with: Word building, Indexing, Address matching, Date and city matching, Code / roll-number classification. |
| SSC everyday science + environment (all SSC GA, MTS "General Science and Environmental studies up to 10th") | Partial. GK › General Science has 7 non-core leaves (astronomy, space, computing, units). | **NEW-CONTENT** (leaves under the existing GK › General Science macro, `424cc8f1`): Physics in everyday life, Chemistry in everyday life, Human biology and health, Plants and animals, Environment and ecology. Art & culture → new leaves under GK › History (`05d91fb6`): Indian art, architecture and culture. |
| SSC English spellings / homonyms | No leaf. | **NEW-CONTENT** (leaves under ENG › Vocabulary): Spelling and mis-spelt words, Homonyms. |
| CGL T-II Mathematical Abilities: standard deviation, probability | No leaf. | **NEW-CONTENT** (leaves under QA › Ratio and Proportion beside Median and mode, per the 305 placement): Standard deviation and dispersion, Simple probability. |
| CGL Paper-III CAG / Finance Commission | No leaf. | **NEW-CONTENT** (leaf under GK › Indian Polity and Constitution, `e8948b78`): CAG and the Finance Commission. |
| SSC CPO / GD specifics | — | Nothing exam-specific beyond the rows above. PST / PET / medical are not syllabus. CPO Paper-II English is the same syllabus at higher difficulty (L901). |
| Hindi Language (IBPS RRB Mains 4b, SSC GD Part D alternative) | No. | **NEW-CONTENT**, low priority. Subject `hindi-language`; the outline needs a source (Hindi syllabus lines are not in either notification). |
| RRB General Science (Group D; possibly NTPC) | — | **BLOCKED-SOURCE.** No notification text. A likely reuse target is the new GK › General Science leaves above. |

---

## Q4 — Core-tree fixes (M2)

### NABARD Grade A + RBI Grade B: parent coverage

**What is known.**
- Live locked coverage is 360 rows (NABARD) and 254 rows (RBI Grade B), all with no `section_id`
  (`docs/audits/SYL-GROUP-1_notes.md` P3, operator data 2026-12-11).
- NABARD's ESI / ARD / CK / DM leaves all hang off migration-275 topics, which are level `topic`, active, same
  subject and `parent_topic_id` NULL (`275:21-29`).
- The roadmap and the Subject Hub already render uncovered active same-subject parents (finding 5).

**Diagnosis.** Run census **Q4**. It buckets every locked row as one of:
`no_parent | parent_inactive | parent_other_subj | parent_uncovered | parent_covered`.

| Q4 result | Meaning | Fix |
|---|---|---|
| mostly `parent_uncovered` | The tree renders, but every macro is a *structural* node: no coverage row, so no priority, band or high-yield, and nothing in Arrange's macro scheduling. "Not visible" here means it carries no weight. | **Cover parents** (proposal A). |
| `no_parent` | Covered rows are roots (flat, or orphan microtopics: the 270 defect). | **Re-tag**: move leaves under a parent (needs a reviewed migration like 277; out of scope) or cover at parent level. |
| `parent_inactive` / `parent_other_subj` | The walk drops the parent. | Reactivate the parent or fix its subject (migration). Do not cover. |

**Proposal A: cover the parents, on paper sections.** Use the same batch to move the leaves onto sections; the
reason is finding 3.
- One row per parent topic, on the **same phase** as its children's coverage (Q4b `child_phases`).
  `section_id` = that phase's section whose subject is the parent's subject.
- Canonical one-row-per-topic rule: use the earliest phase whose paper examines the subject (see SEBI / PFRDA /
  IFSCA below).
- NABARD sections:

  | Subject | Section |
  |---|---|
  | ESI (9 parents) | Phase I "Economic & Social Issues (with focus on Rural India)" |
  | ARD (10 parents) | Phase I "Agriculture & Rural Development with Emphasis on Rural India" |
  | CK (6) | Phase I "Computer Knowledge" |
  | DM (5) | Phase I "Decision Making" |
  | QRE / GK parents | Phase I Reasoning / English / QA / General Awareness |

  Phase II Paper II (ESI & ARD) is the alternative paper for ESI / ARD. It is not chosen, because the earliest-phase
  rule keeps the canonical row on Phase I.
- RBI Grade B sections:

  | Subject | Section |
  |---|---|
  | `economics` | Phase II Paper-I ESI |
  | `finance` | Phase II Paper-III Finance & Management |
  | `management` | Phase II Paper-III Finance & Management |
  | GK, QRE | Phase I GA / English / QA / Reasoning (live sections exist, per `authored_scope.py:150-154` operator note) |

  Phase II is chosen for finance and economics even though Phase I GA overlaps. The finance-family subjects are a
  Phase II paper's own syllabus (L1969-2124), while Phase I GA is mostly current affairs.
- **Multi-paper topics.** Inflation, Public Finance and the Union Budget appear in both RBI Paper-I (ESI, L1976-1980)
  and Paper-III (L2029-2049). Rule: assign by *subject* (the `finance` topic → Paper-III, the `economics` topic →
  Paper-I). Two distinct topics then exist, not one topic on two papers, and nothing is shown twice.

**What the roadmap would show afterwards.** SYL-GROUP-1 groups each macro under its own row's section, phase-prefixed
when coverage spans phases.
- **NABARD.** "Economic & Social Issues (with focus on Rural India)" → 9 macros; "Agriculture & Rural Development…" →
  10; "Computer Knowledge" → 6; "Decision Making" → 5; plus the QRE / GK papers. All Phase I, so there is no prefix
  unless any Phase II row survives.
- **RBI Grade B.** "Phase I · General Awareness / English Language / Quantitative Aptitude / Reasoning";
  "Phase II · Paper-I ESI"; "Phase II · Paper-III Finance & Management" with subject sub-headings Finance and
  Management (multi-subject paper, `subject_groups`).

**Prerequisite for RBI Grade B.** There is no pattern pack. Phase II is fully specified in the notification and can be
packed now. Phase I per-section counts need the Information Handout (sources-needed file). Sections that already exist
live must be checked first (census Q1).

### SSC CGL: beyond the 69 locked rows

- The 69 rows carry no section (SYL-GROUP-1 P3). Census Q5 lists them.
- The plan in Q6 is 40 shared macros + Paper-III topics on sections. Against it, the gap is every macro in Q2's CGL
  mapping that census Q5b reports without reviewed/locked coverage.
- The structural gaps from Q1 / Q3 that no coverage can fix:
  - Paper-II Statistics (no subject);
  - non-verbal, clerical, everyday-science and art & culture leaves;
  - the Tier-II pack defects (sections must be split per subject before T-II rows can carry the right `section_id`).
- Existing locked rows whose topic falls outside Q2's mapping (for example Puzzles or Seating) should be rejected in
  the batch.

### SEBI / PFRDA / IFSCA: `section_id` per covered topic

Section → subject sets, from the packs:

| Exam | Phase I Paper 1 | Phase I Paper 2 (General) | Phase II Paper 1 | Phase II Paper 2 (General) |
|---|---|---|---|---|
| SEBI 2025 | GA (GK + financial-awareness), English, QA, Reasoning | commerce-accountancy, management, finance, costing, companies-act, economics | English (descriptive) | same 6 as P1 Paper 2 |
| PFRDA 2026 | English, QA, Reasoning, GA (GK + financial-awareness) | the 6 above + pension-sector | English (descriptive) | same 7 |
| IFSCA 2025 | GA-Financial Sector (financial-awareness + GK), English, QA, Reasoning | economics, commerce-accountancy, management, finance, costing, **GK** | English (descriptive) | ifsca-gift-city, financial-awareness, insurance, pension-sector, finance |

**Assignment rule (one row per topic): the earliest phase whose paper lists the topic's subject; within a phase, the
section whose subject set contains it.**

| Exam | Subject | Section | Note |
|---|---|---|---|
| SEBI | QA / GIR / ENG | Phase I Paper 1 section of the same subject | |
| SEBI | GK, financial-awareness | Phase I Paper 1 GA | |
| SEBI | commerce-accountancy, management, finance, costing, companies-act, economics | Phase I Paper 2 | **Every one of these is multi-paper** (Phase I P2 and Phase II P2 have identical subject sets). Earliest = Phase I P2. |
| PFRDA | QA / GIR / ENG, GK / financial-awareness | as SEBI | |
| PFRDA | the 6 General Stream subjects + pension-sector | Phase I Paper 2 | Multi-paper as SEBI. |
| IFSCA | QA / GIR / ENG | Phase I Paper 1 | |
| IFSCA | financial-awareness | Phase I Paper 1 GA | Also in Phase II P2. Earliest wins. |
| IFSCA | GK | Phase I Paper 1 GA | **Multi-paper inside Phase I** (P1 GA and P1 Paper 2). Pick Paper 1 GA: GK's primary home is the GA section; in Paper 2 it is a secondary subject. |
| IFSCA | economics, commerce-accountancy, management, costing | Phase I Paper 2 | |
| IFSCA | finance | Phase I Paper 2 | Also in Phase II P2. |
| IFSCA | insurance, pension-sector, ifsca-gift-city | Phase II Paper 2 | Only there. |
| IFSCA | `banking` (`eefc39fd`, `exams:["ifsca"]`) | **none** | No IFSCA section lists it. Flag: either add it to a section's subject set (pack change) or confirm its locked rows were intended. STOP condition. |

Why earliest-phase:
- Phase I is the first gate an aspirant prepares for.
- For SEBI and PFRDA the two Paper 2s have identical syllabi, so either choice loses no information.
- It matches SYL-GROUP-1's "template and cycle twins read as one paper" spirit.
- The rule is deterministic, so a script can derive it.

The alternative, Phase II P2 because it is the merit paper, is equally defensible. The operator should lock one before
the batch. Afterwards the roadmap reads:
- SEBI / PFRDA: "Phase I · Paper 1: General Awareness" … "Phase I · Paper 2 (General Stream)" with subject
  sub-headings. Prefixes appear only if a Phase II row exists.
- IFSCA: also "Phase II · Paper 2 (General Stream)" for insurance / pension / GIFT City.

---

## Q5 — Question pools

`workbench/sql/INV-COV-WAVE1-01_census.sql` (BEGIN READ ONLY … ROLLBACK, **not run**). Columns are verified against
the migrations listed in its header.

| Query | Answers |
|---|---|
| Q0 | All 19 slugs resolve and are active. |
| Q1 | Phases and sections per exam: whether a `section_id` target exists, and which exams need a pack import. |
| Q2 / Q2b | Coverage by status per exam; how many rows carry a section / phase / cycle; locked rows by subject and level. |
| Q3 | Per shared macro (QA, GIR, ENG, GK, CK, financial-awareness, banking, insurance): usable bank rows (`reviewer_status IN ('verified','published','live')`, the `pyq_practice._SELECTABLE` gate), split by `metadata.exam_tier`, difficulty and authored vs PYQ. |
| Q3b | Shared macros under 15 usable foundation rows (the SSC / clerk floor). |
| Q4 / Q4b | NABARD and RBI Grade B parent state, and the parent list with child phases. |
| Q5 | The SSC CGL rows, and the shared macros SSC CGL lacks. |
| Q6 | SEBI / PFRDA / IFSCA: locked rows with no section, per subject, and the candidate sections (`n_candidate_labels > 1` = multi-paper). |

Caveat on Q3: "usable" is the global count. What an exam can actually be served is narrower (finding 4).
- Authored rows on CK, finance, economics and banking reach SEBI / PFRDA / IFSCA only.
- PYQ rows reach their own `exam_id`.
- A Banking-batch STOP condition uses Q3, read with that caveat.

---

## Q6 — Proposed coverage batches (later script; no execution)

The shape for every batch is `scripts/cov_csat_1.py`:
- admin API only;
- targets derived from data and STOP on ambiguity;
- create → `pending_review` → `reviewed` → notes → `locked`;
- superseded rows locked → `reviewed` → notes → `rejected`;
- `metadata.ticket` on every new row; `source_basis='official_syllabus'` where a syllabus line backs the topic,
  `admin_review` otherwise;
- idempotent re-run; rollback through the same review endpoint.

Global STOP conditions (every batch):
- an exam slug does not resolve;
- a target phase or section is missing or ambiguous (0 or >1 match by label + subject);
- a topic name does not resolve to exactly one active `parent_topic_id IS NULL` row in the expected subject;
- an existing row on the target topic is `rejected` or carries a different `section_id`;
- census counts differ from the expected counts below without a printed reason.

### Batch SSC (ticket COV-WAVE1-SSC)

Prerequisites:
- PATTERN-DATA-1 packs for CHSL 2026, MTS 2025, GD 2026 and CPO 2026 imported and committed.
- The CGL Tier-II pack fixed: subject-split sections, CKT and DEST qualifying, Paper-II added.

| Exam | Phase → section | Topics | Rows |
|---|---|---|---|
| CGL | Tier-I GI&R | GIR: Analogy & Classification, Series, Coding-Decoding, Critical Reasoning, Syllogism, Input-Output, Blood Relation, Direction & Distance, Order & Ranking | 9 |
| CGL | Tier-I General Awareness | GK: all 7 | 7 |
| CGL | Tier-I Quantitative Aptitude | QA: all 11 | 11 |
| CGL | Tier-I English Comprehension | ENG: 7 (not Workplace) | 7 |
| CGL | Tier-II P-I S-III Computer Knowledge | CK: 6 | 6 |
| CGL | Tier-II P-III Finance & Economics | Economics 7 (`55472e64`, `267f706a`, `15359774`, `d1a300c4`, `0160adef`, `52b2c231`, `44e55f60`) + commerce-accountancy N (census) | 7 + N |
| CHSL | Tier-I English / GI / QA / GA | 7 / 9 / 11 / 7 | 34 |
| CHSL | Tier-II S-III CKT | CK 6 | 6 |
| MTS | Session-I Numerical & Mathematical Ability | QA 9 | 9 |
| MTS | Session-I Reasoning & Problem Solving | GIR 4 | 4 |
| MTS | Session-II General Awareness | GK 5 | 5 |
| MTS | Session-II English | ENG 5 | 5 |
| GD | CBE Part A / B / C / D | 4 / 7 / 8 / 4 | 23 |
| CPO | Paper-I Parts I-IV (canonical over Paper-II, earliest phase) | 9 / 7 / 11 / 7 | 34 |

- **Expected:** CGL 47 + N, CHSL 40, MTS 23, GD 23, CPO 34. Total **167 + N**.
- **Reject:** each of CGL's 69 existing locked exam-wide rows whose topic is covered by a new row. Also reject any
  whose topic is excluded (Puzzles, Seating, Inequalities, Workplace). **STOP** if any of the 69 is on a topic in
  neither list: print it for an operator decision.
- **Batch STOPs:**
  - CGL Paper-III commerce-accountancy N > 10 without an operator-confirmed list. It is a regulator-depth subject.
  - GD: proceed with Part A only if the operator accepts thin GIR coverage until the non-verbal content lands.
- **Deferred:** Paper-II Statistics (no subject).

### Batch Railways (ticket COV-WAVE1-RRB): blocked

No rows. **STOP** until the RRB NTPC and Group D CEN PDFs are in the repo (sources-needed). Expected shape once the
sources land: SSC-like QA / GIR / GK, plus General Science for Group D.

### Batch Banking (ticket COV-WAVE1-BANK): provisional, blocked on syllabus confirmation

Prerequisites:
- Packs for IBPS PO / Clerk / RRB OA / RRB Officer (2026), SBI PO / Clerk (2026), RBI Assistant (2025).
- The SBI PO Prelims per-section marks (ABSENT) resolved from the handout.
- The handouts placed and the Q2 provisional mapping confirmed.

| Exam | Phase → section (canonical) | Rows |
|---|---|---|
| IBPS PO | Prelims: English 7, QA 10, Reasoning 12. Mains General / Economy / Banking Awareness: GK 7 + Finance 7 + Economics 2 + Banking B | 45 + B |
| IBPS Clerk | Prelims: English 7, Numerical 10, Reasoning 12. Mains General / Financial Awareness: 16 + B | 45 + B |
| IBPS RRB Officer I | Prelims: Reasoning 12, QA 10. Mains: Computer 6, GA 16 + B, English 7 | 51 + B |
| IBPS RRB OA | the same, with Numerical Ability | 51 + B |
| SBI PO | as IBPS PO, + Mains Reasoning & Computer Aptitude CK 6 | 51 + B |
| SBI Clerk | as IBPS Clerk, + Mains Reasoning & Computer Aptitude CK 6 | 51 + B |
| RBI Assistant | Prelims: English 7, Numerical 10, Reasoning 12. Mains: GA 16 + B, Computer 6 | 51 + B |

- **Expected:** 345 + 7B (B = live `banking` topic-level rows; census).
- **Reject:** none; there is no existing coverage (SYL-GROUP-1 P3 lists none of these exams). Census Q2 confirms.
- **Canonical rule:** Prelims beats Mains for the same topic. Mains-only subjects (GA, CK, IBPS RRB English) sit on
  Mains.
- **Batch STOPs:**
  - Any exam has existing locked rows (census Q2).
  - Descriptive sections are skipped (NEW-CONTENT).
  - Do not run until finding 4 (finance / banking pool scoping) has an owner. Otherwise the Banking-Awareness
    headings render with zero practice. Read census Q3 with its caveat and STOP if every finance macro shows 0
    exam-serveable rows for the exam.

### Batch Core fixes (ticket COV-WAVE1-CORE)

Prerequisite: census Q4 / Q4b / Q6 results reviewed, and the canonical-paper rule (earliest phase) locked by the
operator.

| Exam | Create (phase + section) | Reject (exam-wide, no section) | Expected |
|---|---|---|---|
| NABARD | one new row per locked topic (360) + one per uncovered parent (Q4b; ≈ 30 ESI / ARD / CK / DM + QRE / GK parents), on Phase I sections per Q4 | the 360 exam-wide rows | create 360 + P, reject 360 |
| RBI Grade B | 254 + P on Phase I GA / QRE and Phase II Paper-I / Paper-III per Q4 | the 254 exam-wide rows | create 254 + P, reject 254 |
| SEBI | 415 on sections per the Q4 rule | 415 | 415 / 415 |
| PFRDA | 249 | 249 | 249 / 249 |
| IFSCA | 298 (less any `banking` rows held for decision) | 298 (less the same) | ≤ 298 / ≤ 298 |

- **Batch STOPs:**
  - Q4 shows `no_parent`, `parent_inactive` or `parent_other_subj` rows (they need a migration, not coverage).
  - A subject maps to 0 sections of the exam (for example IFSCA `banking`).
  - A subject maps to >1 section within the chosen phase with no rule above (print and stop).
  - RBI Grade B Phase I sections are absent live and no pack is imported.
  - Any create would duplicate `(exam_id, exam_phase_id, topic_id)` (unique index `030:127-133`).
- **Order:** create and lock the new rows *before* rejecting the old ones, so the roadmap never empties mid-run.
  This is the COV-CSAT-1 order.
- New rows keep the old rows' `coverage_depth`, `exam_priority_score` and `is_high_yield` (copy them). The COV-CSAT-1
  default of 0 would flatten the planner's weights.

## Out of scope / not done

- No census was run. Every live count above is the operator data in `SYL-GROUP-1_notes.md` P3 (2026-12-11), or it is
  marked "census".
- `docs/status/corpus-readiness.md` is not regenerated: this PR does not change the shape of the corpus.
- No operator-validation registry change.
