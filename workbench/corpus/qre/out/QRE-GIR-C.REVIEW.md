# QRE-GIR-C — review notes (CNT-IPL-1)

Builder: `workbench/corpus/qre/builders/build_QRE-GIR-C.py` → `out/QRE-GIR-C.json` (65 items) and the SME sheet
`out/QRE-GIR-C_review.md`. List: `lists/GIR-C.tsv` (14 rows). Status of every item: `ai_drafted` / `draft`.
Nothing reaches learners until the operator imports, verifies and publishes it.

## Rows added to the reasoning list

| parent (`topic` column) | rows | items |
|---|---|---|
| Syllogism | Venn diagram (`reas-venn-diagram-360f6cdd`, migration 308) | 15 |
| Non-verbal Reasoning | Figural analogy, Figural classification, Embedded figures, Spatial visualisation, Visual memory (CAT-WAVE1-1); Figure series and pattern completion, Mirror, water image and paper folding (`topic_catalog_qre.json`) | 0: they need figures |
| *(none: topic level)* | Clerical Aptitude (`reas-clerical-aptitude-842b80f5`) | 0: not a microtopic |
| Clerical Aptitude | Word building, Indexing, Address matching, Date and city matching, Code and roll-number classification (CAT-WAVE1-1) | 50 |

The Clerical topic-level row has an empty `topic` column because it has no parent. The builder asserts that
every one of the 14 slugs appears in a repo catalogue: migration 308, `cat_wave1_1_topics.json` or
`topic_catalog_qre.json`.

## Counts per microtopic and tier

| microtopic | foundation | officer | levels |
|---|---|---|---|
| Venn diagram | 5 | 10 | L1 3 · L2 3 · L3 5 · L4 4 (one case set of 4) |
| Word building | 5 | 5 | L1 2 · L2 3 · L3 5 |
| Indexing | 5 | 5 | L1 2 · L2 3 · L3 5 |
| Address matching | 5 | 5 | L1 2 · L2 3 · L3 5 |
| Date and city matching | 5 | 5 | L1 2 · L2 3 · L3 5 |
| Code and roll-number classification | 5 | 5 | L1 2 · L2 3 · L3 5 |
| **Total** | **30** | **35** | 65 |

The answer is in position A for 17 items and in B, C and D for 16 each. The length-cue check returns 0.
No stem repeats one in QRE-GIR-A or QRE-GIR-B.

## Ten least-certain items

| id | why |
|---|---|
| GRC-006 | Indians, Teachers, Engineers: keyed as three mutually overlapping circles (the usual SSC answer). A setter who reads the classes as "within India" would put Teachers and Engineers inside Indians. |
| GRC-007 | Graduates, Singers, Postgraduates: depends on accepting that some singers are not graduates. I replaced "Clerks" with "Singers" because the IBPS Clerk post requires a degree. |
| GRC-005 | Women, Doctors, Mothers: standard, but the options describe the diagram in words. Check that the wording reads as unambiguous as a figure would. |
| GRC-032 | The keyed order is letter by letter, which the stem states. A learner trained in word-by-word filing will expect Newark third. The trap targets that, but check that the rule is clear enough. |
| GRC-031 | Titles are ignored by rule. Dr, Shri, Smt, Ms and Mr are listed; any other honorific would be untested. |
| GRC-047 | Bhubaneswar and Bhubaneshwar are both in common use. The task is exact-string matching, so the key holds, but a learner may see the city spelt both ways. |
| GRC-048 | One distractor, 29-20-2024, is an impossible date. This is acceptable in a copying task; a reviewer may prefer a possible date. |
| GRC-011 | "At least how many read both" (minimum overlap) is officer-level phrasing. Check that "at least" is not read as "at least one". |
| GRC-061 / GRC-062 | The Group X/Y rules use divisibility by 4 of the last two digits. Some clerk papers state it as the whole number, which gives the same result but may read differently. |
| GRC-021 | Word list includes STATIONED and DOMINATES. Both are valid, but check the list for words a clerk-level learner might not accept. |

Across the batch, the Clerical "officer" items differ from foundation by length and closeness (more rows, near-miss
spellings, two-condition rules), not by concept. Clerical aptitude is a clerk-level skill.

## Not in this batch

- Non-verbal items: these need figures, and stimulus media is not served yet.
- Dice and cube counting, dictionary order as its own topic, and decision making: kept out under IPL-o.
- `metadata.stretch` marks and `interaction` records (IPL-e counter, CNT-IPL-2).
