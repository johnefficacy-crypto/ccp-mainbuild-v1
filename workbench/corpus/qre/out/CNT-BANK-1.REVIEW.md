# CNT-BANK-1 — Banking Awareness, Financial Awareness and Computer Knowledge — REVIEW (totals)

All items are authored, `ai_drafted`, `draft`. Nothing reaches learners until the operator imports, verifies and activates each batch.
Per-batch detail (every statute / direction / number-keyed item, and the 15 least-certain items): `QRE-BANK-A.REVIEW.md`, `QRE-FIN-A.REVIEW.md`, `QRE-CK-A.REVIEW.md`. Item-by-item SME sheets: `*_review.md`.

| Batch | Foundation confident | Foundation held | Officer confident | Officer held | Confident | Held |
|---|---:|---:|---:|---:|---:|---:|
| QRE-BANK-A | 160 | 10 | 92 | 98 | 252 | 108 |
| QRE-FIN-A | 70 | 8 | 47 | 31 | 117 | 39 |
| QRE-CK-A | 170 | 5 | 164 | 45 | 334 | 50 |
| TOTAL | 400 | 23 | 303 | 174 | 703 | 197 |

CNT-BANK-1-FIX1: every item flagged uncertain (197) is held back in `QRE-{BANK,FIN,CK}-A.HELD.json` with its `hold_reason`; held files are skipped by `scripts/reg_corpus_to_import.py` and are **not imported**. The imported batch files keep only the 703 confident items.

Authored target: 12 items per microtopic (every topic in the three subjects has microtopics, so no 15-item topic-level sets), each with at least 4 foundation and 4 officer items — asserted on the authored set by `builders/cntb_h.py:check`. Confident minimum (FIX1): 6 per microtopic; microtopics below it are reported, not padded.

## Short of target

- Financial Awareness · "Themes and findings of the latest Economic Survey" — 0 items: time-bound by nature; left to the current-affairs module (C3).
- Financial Awareness · "Broad trends in the Union Budget" — 0 items: time-bound by nature; left to the current-affairs module (C3).
- "General Knowledge & Current Events" (Financial Awareness) is excluded by C1.

## Microtopics below 6 confident items

- Financial Awareness · "Themes and findings of the latest Economic Survey" — 0 (short by design, C3).
- Financial Awareness · "Broad trends in the Union Budget" — 0 (short by design, C3).
- No other microtopic is below 6.

## Officer depth after the hold (not a FIX1 gate; reported for planning)

Holding the uncertain items removes mostly officer items (174 of 197). 30 microtopics now have fewer than 4 confident officer items: Banker to government and to banks (3); Central Bank Digital Currency (3); EXIM Bank (3); Housing finance companies (1); IMPS, NEFT and RTGS (3); Issuer of currency and note issue (0); NABARD (3); NaBFID (3); National Housing Bank (3); NBFC categories and classification (2); NBFC vs bank — distinction (3); Payment system oversight and the PSS Act (2); Prepaid instruments and wallets (2); Public sector, private and foreign banks (2); RBI as monetary authority (1); Regulator and supervisor of the banking system (1); Scale-based regulation (1); Scheduled and non-scheduled banks (3); SIDBI (3); Small finance banks and payment banks (3); Structure of the Indian financial system (3); UPI and its evolution (3); Budget concepts and approach (3); Credit guarantee and MSME schemes (2); Financial inclusion schemes (2); Poverty alleviation and employment generation in India (2); Structure of the Economic Survey (3); Generations of computers and hardware evolution (3); Operating systems, utilities and system software (3); Windows shortcuts and desktop navigation (3).

## Gates (all automated, all pass)

- C2 counts and tier minimums per microtopic; foundation L1–L3, officer L2–L4.
- C3 time-bound wording ("current", "latest", "recent", "at present", "as of", "today", …) absent outside fixed terms such as "current account" / "at current prices". Values that RBI or Government revise (policy rates, limits, caps, cover amounts, thresholds, counts of banks) were excluded at authoring.
- C4 every item carries `basis` (also written to `explanation.formula_used` as "Basis: …" so it survives import); non-"concept" basis sets `verify_fact`.
- C5 4 distinct options, no "All / None of the above", 1–3 sentence explanation, British spelling check, BRIEF_QRE length-cue check = 0 in every batch, no duplicate stems within or across the three batches and their held files (`builders/check_cnt_bank.py`).

## Least-certain themes (reviewer focus)

- Statutory section numbers cited from memory: PSS Act 2007 ss. 8 / 23 / 34; RBI Act ss. 33 (minimum reserve), 45ZI / 45ZN (cited as Chapter IIIF); NHB Act s. 29A; RRB Act s. 6; MGNREGA s. 7; POSH Act s. 4; MSMED Act s. 7.
- Provisions RBI may have re-issued under consolidated master directions (2021 PPI MD, 2016 KYC MD, SBR circular 2021, HFC / NBFC-AA / P2P MDs) — basis names may need updating even where the rule is unchanged.
- Dates with source disagreement: PARAM 8000 (1990/1991), integrated circuit (1958/1959), Economic Survey history (1950-51 first, delinked 1964), wholly-owned-subsidiary scheme for foreign banks (2013).
- Textbook conventions rather than hard facts: generation boundaries of computers / languages, Class A range 1–126, KB = 1024 bytes, hybrid-computer example.

## Operator follow-ups

For each of QRE-BANK-A, QRE-FIN-A, QRE-CK-A, in that order: `scripts/reg_corpus_to_import.py` dry run → import → verify (reviewer works the per-batch REVIEW.md, statute-basis items first) → activate. The `.HELD.json` files are for SME correction only; a held item returns to its batch only after its doubt is resolved in the builder part file. Then re-check the authored question pools for SBI Clerk 2026 Mains General / Financial Awareness and IBPS RRB Officer Assistant Mains Computer Knowledge.
