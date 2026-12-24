# CNT-NET-NDA-1 — UGC NET Paper 1 and NDA Mathematics — REVIEW (totals)

All items are authored, `ai_drafted`, `draft`. Nothing reaches learners until the operator imports, publishes and verifies each batch.
Per-batch detail and the 15 least-certain items: `QRE-MSS-A.REVIEW.md`, `QRE-TRA-A.REVIEW.md`. Item-by-item SME sheets: `*_review.md`.

| Batch | Subject | Easy | Medium | Hard | Total | Microtopics | Tier |
|---|---|---:|---:|---:|---:|---:|---|
| QRE-MSS-A | mathematics-senior-secondary | 69 | 92 | 69 | 230 | 66/66 | untiered |
| QRE-TRA-A | teaching-research-aptitude | 60 | 80 | 60 | 200 | 47/47 | untiered |
| TOTAL | | 129 | 172 | 129 | 430 | 113/113 | |

- **Size.** N3 rounds each share up, so a topic can meet 30 / 40 / 30 exactly only when its total is a multiple of 10. Every topic is therefore 20, 30 or 40 items, which gives 430 against the estimate of about 350.
- **Tier.** `authored_scope.EXAM_TIERS` has no entry for UGC NET or NDA, so no tier is written. Untiered rows are served to every exam that maps the subject.
- **Comprehension (UGC NET Unit III) has 0 items.** The catalogue gives it no microtopics and it needs passage sets.
- **Maths keys** are all proved in code. Stems and worked steps still need a human read.
- **TRA facts** were not looked up against the sources named in `basis`; use the table in `QRE-TRA-A.REVIEW.md`.

Rebuild (needs sympy): `python3 builders/build_QRE-MSS-A.py`, `python3 builders/build_QRE-TRA-A.py`, then `python3 builders/check_cnt_net_nda.py`.
