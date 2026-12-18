# QA-REF-1 review sheet — Quant reference-calibrated authored bank

Branch `feat/qa-ref-1`. 2,560 items, all `review_status: draft`, `provenance: ai_drafted`, `source_refs: pattern_only`.
Nothing here reaches learners until an operator converts, imports, reviews and publishes it.

## Summary

| Group | Items | MCQ | Type-in | Band 1 / 2 / 3 | Keys A/B/C/D | Novelty rewrites (items) | Commit |
|---|---|---|---|---|---|---|---|
| PCT Percentage | 200 | 185 | 15 | 80 / 80 / 40 | 47/46/46/46* | 9 | 69c48f2b |
| PL Profit & Loss (incl. SI/CI) | 200 | 190 | 10 | 80 / 80 / 40 | 48/48/47/47* | 4 | 196f4d90 |
| RAT Ratio & Proportion | 280 | 266 | 14 | 112 / 112 / 56 | 67/67/66/66* | 44 | ef18c7b6 |
| TW Time & Work | 160 | 152 | 8 | 64 / 64 / 32 | 38/38/38/38* | 38 | 5c62257a |
| STD Speed–Time–Distance | 200 | 190 | 10 | 80 / 80 / 40 | 48/48/47/47 | 23 | 1e7cc228 |
| SIM Simplification | 200 | 190 | 10 | 80 / 80 / 40 | 48/48/47/47 | 0 | 5657f878 |
| NUM Number System | 320 | 304 | 16 | 128 / 128 / 64 | 76 each | 34 (33 stems + 1 multiset; 29 items flagged) | 52f42791 |
| DI Data Interpretation | 280 (70 sets × 4) | 280 | 0 | 112 / 112 / 56 | 70 each | 34 stems (28 items flagged) | 307821e7 |
| ALG Algebra | 200 | 192 | 8 | 80 / 80 / 40 | 48 each | 2 (number multisets) | bbce15d1 |
| GEO Geometry & Mensuration | 520 | 494 | 26 | 208 / 208 / 104 | 124/124/123/123 | 20 (5 stem patterns) | 4cfcb27f |
| **Total** | **2,560** | **2,443** | **117** | **1,024 / 1,024 / 512** | none > 30% | | |

\* Keys over MCQ only. Type-in items carry no option key.

- Microtopics covered: **64 / 64**, 40 new items each (16 band 1, 16 band 2, 8 band 3).
- Levels: band 1 = L1/L2 (`exam_tier: foundation`). Band 2 = L2/L3 (officer). Band 3 = L3/L4 (officer, `metadata.stretch: true`).
- Band 3 holds **L3 484 and L4 28**. The L4 items are all DI case-set questions; QR-d sets no quota for either level.
- Type-in (`add_tita`, integer keys) is at most 4 per microtopic (cap 10, i.e. 25%).

## Preflight findings

- **P0:** the original checkout had an untracked `supabase/` folder and a detached HEAD. Work ran in a clean worktree branched from origin/main `1ac033fb`, so the original checkout was not touched.
- **P1:** `D:\GovtExamAgent\qre-ref\quant\` holds 23 `.txt` extracts (one per quant PDF, no duplicates) and an `index.jsonl` of 4,981 records. Records exist for 61 of 64 microtopics. Nothing under that folder or `G:` is committed.
- **P2:** `reglib.Batch.add` asserts exactly 3 wrong options and labels A–D. The importer accepts up to 6 options. Every item keeps 4 options, and neither reglib nor the importer was changed.
- **P3:** `to_import_row` did not pass `metadata` through. A generic passthrough (`_passthrough_metadata`) was added with tests, and rows without metadata convert byte-identically to before.
  - `stretch` is validated as a strict bool on import and CRUD (`authored_content.normalise_metadata`, `interaction_meta.stretch_error`) and stripped from learner serialisation.
  - Nothing in practice selection reads it today.
- **P4:** existing authored items are QA-A 390 + QA-B 570 = **15 per microtopic for all 64**. QRE-BANK-A has 0 quant items. QA-STRAT is not on origin/main.

## Variant families (QA-REF-1-FIX1)

Every item carries `metadata.variant_family`, computed in `qaref_common.assign_variant_families` when the batch is built (none hand-written):
- **Standalone items:** `<GROUP>-<microtopic short>-<n>`. Items in one microtopic whose stems match once lower-cased and with every number replaced by `#` share a family.
- **Set items:** the `stimulus_group` id.
- No family spans two microtopics. Serving and selection are unchanged (VARIANT-SEL-1).

1,086 families in all. Family sizes:

| Group | Families | Size 1 | 2 | 3 | 4 | Larger |
|---|---|---|---|---|---|---|
| PCT | 123 | 92 | 7 | 2 | 22 | |
| PL | 94 | 49 | 12 | 5 | 28 | |
| RAT | 171 | 129 | 8 | 1 | 33 | |
| TW | 110 | 91 | 3 | 1 | 15 | |
| STD | 93 | 51 | 8 | 3 | 31 | |
| SIM | 57 | 8 | 2 | | 47 | |
| NUM | 102 | 49 | 6 | 1 | 42 | 8, 20, 28, 32 |
| DI | 70 | | | | 70 | |
| ALG | 87 | 40 | 14 | 5 | 25 | 5, 6, 6 |
| GEO | 179 | 59 | 8 | 3 | 109 | |

The NUM families of 20–32 are the number-series microtopics: every "Find the next term: #, #, …, ?" stem shares one template key, whatever the rule.

## FIX1 corrections

- **QRFNUM-154** duplicated QRFNUM-138 (series 2, 3, 8, 27, 112). It is now an L3 "add n, then double" series (3, 8, 20, 46, 100 → 210), with the same id, band and level.
- **QRFNUM-261..264** (page-number digits): the working is computed per book, e.g. "100–250: 151 × 3 = 453". The old shared step "100–999: 2,700 (as far as needed)" is gone.
- **Data sufficiency:** six items rewritten; see "Least-certain items".
- **DS statement case:** statements no longer pass through `str.capitalize()`, which had lower-cased variables ("A and b", "4s = 5c").

## Novelty gate (QR-f)

`builders/novelty_check.py` runs inside every builder before the out JSON is written. It also runs standalone over every out JSON, with 0 hits.

It works as specified, with two refinements made during the run to stop false positives:
1. An 8-gram window must contain at least 5 word tokens. Windows that are mostly `#` placeholders, such as "# # # # and # # #", were matching unrelated tables.
2. The number rule is an exact multiset match within the same microtopic, with 3 or more numbers.

Every hit was rewritten, never waived. Recurring triggers were stock phrasings, for example:
- "are in the ratio # # find the"
- "find the remainder when"
- "the angle of elevation of the top of"
- "how many times are the hands of a"
- "what is the sum of the first #"
- tank/cistern and "work together for # days" phrasing

Rows marked "group" below had their rewrites attributed to the group, not to individual microtopics.

## Per microtopic

| Group | Microtopic | Ids | B1 | B2 | B3 | Type-in | P4 existing | Novelty rewrites | Least certain |
|---|---|---|---|---|---|---|---|---|---|
| PCT | Income, expenditure and savings | QRFPCT-001–040 | 16 | 16 | 8 | 4 | 15 | 0 |  |
| PCT | Percentage comparison — what percent of / more than | QRFPCT-041–080 | 16 | 16 | 8 | 2 | 15 | 9 |  |
| PCT | Percentage increase and decrease | QRFPCT-081–120 | 16 | 16 | 8 | 2 | 15 | 0 |  |
| PCT | Population, strength and quantity change | QRFPCT-121–160 | 16 | 16 | 8 | 3 | 15 | 0 |  |
| PCT | Successive percentage change | QRFPCT-161–200 | 16 | 16 | 8 | 4 | 15 | 0 |  |
| PL | Cost price, selling price and margin | QRFPL-001–040 | 16 | 16 | 8 | 2 | 15 | 0 | QRFPL-137..140 |
| PL | Discount and marked price | QRFPL-041–080 | 16 | 16 | 8 | 2 | 15 | 0 |  |
| PL | Combined transactions and overall gain | QRFPL-081–120 | 16 | 16 | 8 | 2 | 15 | 0 |  |
| PL | Equal profit and loss conditions | QRFPL-121–160 | 16 | 16 | 8 | 2 | 15 | 4 |  |
| PL | Simple and compound interest | QRFPL-161–200 | 16 | 16 | 8 | 2 | 15 | 0 |  |
| RAT | Ages — present, past and future | QRFRAT-001–040 | 16 | 16 | 8 | 2 | 15 | 4 |  |
| RAT | Averages — simple and weighted | QRFRAT-041–080 | 16 | 16 | 8 | 2 | 15 | 11 |  |
| RAT | Median and mode | QRFRAT-081–120 | 16 | 16 | 8 | 2 | 15 | 0 | QRFRAT-093..096, 105..108 |
| RAT | Mixtures and alligation | QRFRAT-121–160 | 16 | 16 | 8 | 2 | 15 | 12 | QRFRAT-157..160 |
| RAT | Partnership and profit sharing | QRFRAT-161–200 | 16 | 16 | 8 | 2 | 15 | 4 |  |
| RAT | Proportional division of quantities | QRFRAT-201–240 | 16 | 16 | 8 | 2 | 15 | 7 |  |
| RAT | Simple and compound ratio | QRFRAT-241–280 | 16 | 16 | 8 | 2 | 15 | 5 |  |
| TW | Efficiency comparison and relative capacity | QRFTW-001–040 | 16 | 16 | 8 | 2 | 15 | group |  |
| TW | Individual and combined work rates | QRFTW-041–080 | 16 | 16 | 8 | 2 | 15 | group |  |
| TW | Partial work and remaining-work problems | QRFTW-081–120 | 16 | 16 | 8 | 2 | 15 | group |  |
| TW | Pipes and cisterns | QRFTW-121–160 | 16 | 16 | 8 | 2 | 15 | group | QRFTW-145..148 |
| STD | Average speed and journey segments | QRFSTD-001–040 | 16 | 16 | 8 | 2 | 15 | group |  |
| STD | Boats and streams | QRFSTD-041–080 | 16 | 16 | 8 | 2 | 15 | group |  |
| STD | Races and circular tracks | QRFSTD-081–120 | 16 | 16 | 8 | 2 | 15 | group |  |
| STD | Relative speed and meeting problems | QRFSTD-121–160 | 16 | 16 | 8 | 2 | 15 | group |  |
| STD | Trains — crossing platforms and each other | QRFSTD-161–200 | 16 | 16 | 8 | 2 | 15 | group |  |
| SIM | Approximation with decimals and surds | QRFSIM-001–040 | 16 | 16 | 8 | 2 | 15 | 0 |  |
| SIM | BODMAS and order of operations | QRFSIM-041–080 | 16 | 16 | 8 | 2 | 15 | 0 |  |
| SIM | Fraction and percentage equivalents | QRFSIM-081–120 | 16 | 16 | 8 | 2 | 15 | 0 |  |
| SIM | Missing-term simplification (find ?) | QRFSIM-121–160 | 16 | 16 | 8 | 2 | 15 | 0 |  |
| SIM | Square roots, cube roots and powers | QRFSIM-161–200 | 16 | 16 | 8 | 2 | 15 | 0 |  |
| NUM | Clocks and calendars | QRFNUM-001–040 | 16 | 16 | 8 | 2 | 15 | 8 | QRFNUM-030 |
| NUM | LCM, HCF and divisibility | QRFNUM-041–080 | 16 | 16 | 8 | 2 | 15 | 0 |  |
| NUM | Number series — arithmetic and difference patterns | QRFNUM-081–120 | 16 | 16 | 8 | 2 | 15 | 0 |  |
| NUM | Number series — multiplicative and mixed patterns | QRFNUM-121–160 | 16 | 16 | 8 | 2 | 15 | 0 |  |
| NUM | Permutations, combinations and counting | QRFNUM-161–200 | 16 | 16 | 8 | 2 | 15 | 4 + 1 (numbers) |  |
| NUM | Remainders and factors | QRFNUM-201–240 | 16 | 16 | 8 | 2 | 15 | 12 |  |
| NUM | Sets of consecutive and patterned numbers | QRFNUM-241–280 | 16 | 16 | 8 | 2 | 15 | 8 |  |
| NUM | Wrong-term series | QRFNUM-281–320 | 16 | 16 | 8 | 2 | 15 | 0 | distractor labels |
| DI | Tabular data interpretation | QRFDI-001–040 | 16 | 16 | 8 | 0 | 15 | group |  |
| DI | Bar and line graph interpretation | QRFDI-041–080 | 16 | 16 | 8 | 0 | 15 | group |  |
| DI | Pie chart interpretation | QRFDI-081–120 | 16 | 16 | 8 | 0 | 15 | group |  |
| DI | Caselet data interpretation | QRFDI-121–160 | 16 | 16 | 8 | 0 | 15 | group | QRFDI-156, 160 |
| DI | Set-based data interpretation | QRFDI-161–200 | 16 | 16 | 8 | 0 | 15 | group |  |
| DI | Mixed and combined DI | QRFDI-201–240 | 16 | 16 | 8 | 0 | 15 | group |  |
| DI | Data sufficiency | QRFDI-241–280 | 16 | 16 | 8 | 0 | 15 | group | QRFDI-241..280 (rebalanced in FIX1) |
| ALG | Algebraic identities and factorisation | QRFALG-001–040 | 16 | 16 | 8 | 2 | 15 | 1 (numbers) |  |
| ALG | Inequalities and relationship determination | QRFALG-041–080 | 16 | 16 | 8 | 2 | 15 | 1 (numbers) |  |
| ALG | Linear equations in one and two variables | QRFALG-081–120 | 16 | 16 | 8 | 2 | 15 | 0 |  |
| ALG | Quadratic equations — root comparison (x vs y) | QRFALG-121–160 | 16 | 16 | 8 | 0 | 15 | 0 |  |
| ALG | Simultaneous equations from word conditions | QRFALG-161–200 | 16 | 16 | 8 | 2 | 15 | 0 |  |
| GEO | Area and perimeter — rectangle, square, triangle | QRFGEO-001–040 | 16 | 16 | 8 | 2 | 15 | 0 |  |
| GEO | Circle — area, circumference and sectors | QRFGEO-041–080 | 16 | 16 | 8 | 2 | 15 | 0 |  |
| GEO | Circle theorems — chords, tangents and cyclic quadrilaterals | QRFGEO-081–120 | 16 | 16 | 8 | 2 | 15 | 0 |  |
| GEO | Congruence and similarity | QRFGEO-121–160 | 16 | 16 | 8 | 2 | 15 | 0 |  |
| GEO | Coordinate and line geometry | QRFGEO-161–200 | 16 | 16 | 8 | 2 | 15 | 0 |  |
| GEO | Lines and angles | QRFGEO-201–240 | 16 | 16 | 8 | 2 | 15 | 12 |  |
| GEO | Quadrilaterals and polygons | QRFGEO-241–280 | 16 | 16 | 8 | 2 | 15 | 0 |  |
| GEO | Reshaping and equal-perimeter problems | QRFGEO-281–320 | 16 | 16 | 8 | 2 | 15 | 0 | QRFGEO-309..312 |
| GEO | Triangle properties and centres | QRFGEO-321–360 | 16 | 16 | 8 | 2 | 15 | 4 |  |
| GEO | Volume and surface area of solids | QRFGEO-361–400 | 16 | 16 | 8 | 2 | 15 | 0 |  |
| GEO | Complementary angles | QRFGEO-401–440 | 16 | 16 | 8 | 2 | 15 | 0 |  |
| GEO | Heights and distances | QRFGEO-441–480 | 16 | 16 | 8 | 2 | 15 | 4 |  |
| GEO | Trigonometric ratios and identities | QRFGEO-481–520 | 16 | 16 | 8 | 2 | 15 | 0 |  |

## Least-certain items (review first)

- **QRFPL-137..140 (short-weight / false-weight gain).** The key follows the standard convention (gain on goods actually given). Some books use a different base.
- **QRFRAT-093..096, 105..108 (median from a frequency table).** These use the middle-position convention for even totals. Check against the target exam's convention.
- **QRFDI-241..280 (data sufficiency).** Keys come from enumeration. FIX1 rewrote the statements of QRFDI-245, 249, 253, 256, 266 and 270, moving the key mix from I 6 · II 4 · both 17 · either 9 · neither 4 to I 7 · II 6 · both 11 · either 10 · neither 6.
- Also worth a look:
  - QRFRAT-157..160 ("first falls to … or less" threshold wording);
  - QRFTW-145..148 (alternate taps);
  - QRFNUM-030 (clock hands opposite "strictly between");
  - NUM wrong-term distractor labels;
  - QRFDI-156/160 ("rank second");
  - QRFGEO-309..312 (equal-perimeter area ratios, surd/π forms).

## Not written

None. All 64 microtopics in `lists/quantitative-aptitude.tsv` have 40 new items.

## Operator follow-ups

For each `out/QRE-QA-REF-<GROUP>.json`:
1. Convert with `scripts/reg_corpus_to_import.py`.
2. Dry-run the import, then commit the batch.
3. Force-publish after human review.
4. Run the explanation pre-check.
5. Verify.

Band-3 items carry `metadata.stretch: true`. Practice selection does not read it yet.

## English (EN-REF-1)

Branch `feat/en-ref-1` (fresh worktree off `origin/main`). 1,560 items in 8 `QRE-ENG-REF-*` batches, 39 English
microtopics × 40 (16 band 1 · 16 band 2 · 8 band 3), all MCQ with 4 options, `review_status: draft`,
`provenance: ai_drafted`, `source_refs: pattern_only`. Every sentence, passage and option set is original; the
coaching PDFs calibrated topic mix, pattern and difficulty only and nothing from them is committed.

| Group | Items | Band 1 / 2 / 3 | Keys A/B/C/D | Families (max size) | Commit |
|---|---|---|---|---|---|
| ERR Error spotting | 320 | 128 / 128 / 64 | 79/92/67/82 | 73 (max 8) | ea65c468, 98c0bc04 |
| IMP Sentence improvement | 240 | 96 / 96 / 48 | 60/60/60/60 | 47 (max 8) | ddb58bea |
| FIL Fillers | 240 | 96 / 96 / 48 | 60/60/60/60 | 144 (max 6) | a0338114 |
| CLZ Cloze | 160 | 64 / 64 / 32 | 40/40/40/40 | 98 (max 5) | e7428fad |
| VOC Vocabulary | 200 | 80 / 80 / 40 | 50/50/50/50 | 200 (max 1) | 36ac154f |
| IDM Idioms & phrasal verbs | 80 | 32 / 32 / 16 | 20/20/20/20 | 79 (max 2) | d996d1d9 |
| RC Reading comprehension | 280 | 112 / 112 / 56 | 70/70/70/70 | 280 (max 1) | 542b91fe |
| JMB Para jumble | 40 | 16 / 16 / 8 | 10/10/10/10 | 6 (max 8) | 4b3c5373 |
| **Total** | **1,560** | **624 / 624 / 312** | none > 30% | 927 (max 8) | |

Sets: RC = 56 original passages (250–450 words; built 251–289) × 5 questions, each question tagged to its own
RC-skill microtopic and sharing the passage's `stimulus_group`; CLZ = 10 four-blank passages (ENRCLZ-P1..P10).
Para jumbles are standalone (4 sentences in band 1, 5 in bands 2–3). L4 occurs only inside RC sets.

Family sizes (ENR-d), all batches: 1 × 761 · 2 × 7 · 3 × 14 · 4 × 33 · 5 × 78 · 6 × 22 · 7 × 7 · 8 × 5.
Vocabulary, idiom, phrasal-verb and confused-pair items are one family per target; error-spotting, improvement and
para-jumble families are the rule tested; RC families are passage × microtopic, so no family spans microtopics.

### P1 — reference index

`D:/GovtExamAgent/qre-ref/english/index.jsonl` (outside the repo, never committed): 12 text files, 920 records,
524 questions; 174 records carry a `target_word`, 225 an `answer`; vocabulary option sets are partial.

### P2 — existing items per microtopic

Before this branch the repo held 15 items in each of the 39 microtopics (ENG-A for RC / cloze / fillers, ENG-B for
the rest), plus QRE-ENG-RULES 40 in preposition and phrasal completion and 36 in preposition and article errors.
QRE-BANK-A has none. CNT-IPL-3 (`scripts/backfill_sequence_order.py`) works on the live DB only, so its count is
not measurable here; the repo-side para-jumble count it would draw on is 15 (ENG-B).

### Novelty gate

`novelty_check` rules (i) 8-gram and (ii) number multiset, the vendored rule (iii) (3+ of 4 option texts equal one
source question's, same microtopic) and rule (iv) (target word AND answer both equal a source question's, same
microtopic) run in every builder before `write()`; a standalone pass over all 1,560 items gives 0 hits.
Rewrites: (i) 3 — ENRIMP-137 and two RC main-idea stems written in a stock form; (ii) 0; (iii) 2 — ENRJMB-006,
ENRJMB-011 (order sets); (iv) 0. Separately, ENRERR-143 was rewritten because the converter's fingerprint check
found it identical to an existing ENG-B item (ENB-050).

Rule (iii) is vendored in `builders/enref_common.py`; once QR-REF-1's `novelty_check.py --options` lands,
switch the builders to it and drop `options_hits`.

### Per microtopic

| Group | Microtopic | Ids | B1 | B2 | B3 | P2 existing | Novelty rewrites | Least certain |
|---|---|---|---|---|---|---|---|---|
| ERR | Active and passive voice | ENRERR-001–ENRERR-040 | 16 | 16 | 8 | 15 ENG-B | 0 |  |
| ERR | Correlative conjunctions and parallelism | ENRERR-041–ENRERR-080 | 16 | 16 | 8 | 15 ENG-B | 0 |  |
| ERR | Direct and indirect narration | ENRERR-081–ENRERR-120 | 16 | 16 | 8 | 15 ENG-B | 0 |  |
| ERR | Preposition and article errors | ENRERR-121–ENRERR-160 | 16 | 16 | 8 | 15 ENG-B + 36 ENG-RULES | 0 |  |
| ERR | Pronoun reference and agreement | ENRERR-161–ENRERR-200 | 16 | 16 | 8 | 15 ENG-B | 0 | ENRERR-172 |
| ERR | Segment-marked error identification | ENRERR-201–ENRERR-240 | 16 | 16 | 8 | 15 ENG-B | 0 |  |
| ERR | Subject-verb agreement | ENRERR-241–ENRERR-280 | 16 | 16 | 8 | 15 ENG-B | 0 |  |
| ERR | Tense and sequence of tenses | ENRERR-281–ENRERR-320 | 16 | 16 | 8 | 15 ENG-B | 0 |  |
| IMP | No-improvement-required cases | ENRIMP-001–ENRIMP-040 | 16 | 16 | 8 | 15 ENG-B | 0 |  |
| IMP | Phrase replacement | ENRIMP-041–ENRIMP-080 | 16 | 16 | 8 | 15 ENG-B | 0 |  |
| IMP | Redundancy and wordiness | ENRIMP-081–ENRIMP-120 | 16 | 16 | 8 | 15 ENG-B | 0 |  |
| IMP | Sentence-level correctness selection | ENRIMP-121–ENRIMP-160 | 16 | 16 | 8 | 15 ENG-B | 1 (i) |  |
| IMP | Word interchange within a sentence | ENRIMP-161–ENRIMP-200 | 16 | 16 | 8 | 15 ENG-B | 0 |  |
| IMP | Word order and modifier placement | ENRIMP-201–ENRIMP-240 | 16 | 16 | 8 | 15 ENG-B | 0 |  |
| FIL | Connector-based completion | ENRFIL-001–ENRFIL-040 | 16 | 16 | 8 | 15 ENG-A | 0 |  |
| FIL | Correct and incorrect usage of a word | ENRFIL-041–ENRFIL-080 | 16 | 16 | 8 | 15 ENG-A | 0 |  |
| FIL | Preposition and phrasal completion | ENRFIL-081–ENRFIL-120 | 16 | 16 | 8 | 15 ENG-A + 40 ENG-RULES | 0 |  |
| FIL | Sentence completion with a missing part | ENRFIL-121–ENRFIL-160 | 16 | 16 | 8 | 15 ENG-A | 0 |  |
| FIL | Single-word contextual fit | ENRFIL-161–ENRFIL-200 | 16 | 16 | 8 | 15 ENG-A | 0 |  |
| FIL | Word-pair fit | ENRFIL-201–ENRFIL-240 | 16 | 16 | 8 | 15 ENG-A | 0 | ENRFIL-213 |
| CLZ | Connector and transition cloze | ENRCLZ-001–ENRCLZ-040 | 16 | 16 | 8 | 15 ENG-A | 0 |  |
| CLZ | Double-blank sentence completion | ENRCLZ-041–ENRCLZ-080 | 16 | 16 | 8 | 15 ENG-A | 0 |  |
| CLZ | Multi-blank passage cloze | ENRCLZ-081–ENRCLZ-120 | 16 | 16 | 8 | 15 ENG-A | 0 |  |
| CLZ | Single-blank contextual cloze | ENRCLZ-121–ENRCLZ-160 | 16 | 16 | 8 | 15 ENG-A | 0 |  |
| VOC | Antonyms | ENRVOC-001–ENRVOC-040 | 16 | 16 | 8 | 15 ENG-B | 0 |  |
| VOC | Commonly confused word pairs | ENRVOC-041–ENRVOC-080 | 16 | 16 | 8 | 15 ENG-B | 0 |  |
| VOC | Formal and business register | ENRVOC-081–ENRVOC-120 | 16 | 16 | 8 | 15 ENG-B | 0 |  |
| VOC | One-word substitution | ENRVOC-121–ENRVOC-160 | 16 | 16 | 8 | 15 ENG-B | 0 |  |
| VOC | Synonyms | ENRVOC-161–ENRVOC-200 | 16 | 16 | 8 | 15 ENG-B | 0 |  |
| IDM | Meaning of an idiom in context | ENRIDM-001–ENRIDM-040 | 16 | 16 | 8 | 15 ENG-B | 0 |  |
| IDM | Phrasal verbs | ENRIDM-041–ENRIDM-080 | 16 | 16 | 8 | 15 ENG-B | 0 |  |
| RC | Explicit detail retrieval | ENRRC-001–280 (sets) | 16 | 16 | 8 | 15 ENG-A | 0 |  |
| RC | Inference and implied meaning | ENRRC-001–280 (sets) | 16 | 16 | 8 | 15 ENG-A | 0 |  |
| RC | Argument evaluation in a passage | ENRRC-001–280 (sets) | 16 | 16 | 8 | 15 ENG-A | 0 |  |
| RC | Passage-based synonym and antonym | ENRRC-001–280 (sets) | 16 | 16 | 8 | 15 ENG-A | 0 |  |
| RC | Vocabulary from context within a passage | ENRRC-001–280 (sets) | 16 | 16 | 8 | 15 ENG-A | 0 |  |
| RC | Main idea and central theme | ENRRC-001–280 (sets) | 16 | 16 | 8 | 15 ENG-A | 2 (i) |  |
| RC | Author tone, attitude and purpose | ENRRC-001–280 (sets) | 16 | 16 | 8 | 15 ENG-A | 0 | ENRRC-278 |
| JMB | Sentence rearrangement (para jumble) | ENRJMB-001–ENRJMB-040 | 16 | 16 | 8 | 15 ENG-B | 2 (iii) |  |

### Least-certain items (review first)

- **ENRFIL-213** (word-pair fit, "proud - aware"): both fit the frame grammatically, but "aware" shifts the meaning.
- **ENRERR-172** ("whom I think will lead"): the key follows the formal rule (subject of "will lead" → "who"); some
  setters treat the "whom I think" form as acceptable.
- **ENRRC-278** (tone of "uncomfortably", L4): the key rests on a fine reading of a single adverb.
- Also worth a look: IMP word-interchange items where the key is "no interchange needed"; VOC register items.

### Not written

None. All 39 microtopics have 40 new items.

### Operator follow-ups

For each `out/QRE-ENG-REF-<GROUP>.json`: convert with `scripts/reg_corpus_to_import.py` → dry-run → commit the
batch → force-publish after human review → explanation pre-check → verify. Band-3 items carry `metadata.stretch: true`.
