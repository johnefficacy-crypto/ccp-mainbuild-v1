# FACT-BANK-1 — fact-check of the 197 reworked CNT-BANK-1 items

Scope: the 197 items listed in `CNT-BANK-1.FIX2-REWRITES.md`. The other 702 items and the held census-town item (`QRE-FIN-A.HELD.json`) were not touched. Per-item verdicts, source URLs and sections are in `FACT-BANK-1.verdicts.csv`.

**Item ids:** the ids in the verdicts CSV and below are the ids before the drops. `reglib.Batch` numbers items in the order they are added, so each drop shifts every later id in its batch down by one. Nothing has been imported yet, so no stored `external_id` is affected.

## Verdict × batch

| Verdict | QRE-BANK-A | QRE-FIN-A | QRE-CK-A | Total |
|---|---:|---:|---:|---:|
| CONFIRMED | 87 | 16 | 17 | 120 |
| CONFIRMED-CONCEPT | 7 | 11 | 21 | 39 |
| FIXED | 13 | 10 | 11 | 34 |
| DROPPED | 1 | 2 | 1 | 4 |
| **Total** | 108 | 39 | 50 | 197 |

Importable after FACT-BANK-1: BANK-A 359 (was 360), FIN-A 153 (was 155), CK-A 383 (was 384), so 895 in total. FIN-A also keeps 1 held item.

## Dropped

- **BKA-165** (Recent developments in the global financial system, officer): no allowed source gave the date the renminbi joined the SDR basket. The explanation also wrongly called it the first emerging-market currency in the basket.
- **FNA-083** (Demographic trends, officer): none of the allowed sources covers the history of Census dates.
- **FNA-130** (Poverty alleviation and employment generation in India, officer): the key is a global MPI cut-off figure, and no allowed source gives it.
- **CKA-034** (Generations of computers and hardware evolution, officer): no permitted source covers the Intel 4004's word size or year.

## Microtopics that lost items

Each of the four microtopics above went from 12 items to 11, all of them officer-tier. No microtopic is below 6.

## Superseded laws found

- **Payment and Settlement Systems Act s. 3:** since 9 May 2025, RBI acts through the Payments Regulatory Board, which replaced the BPSS. BKA-195 is fixed.
- **Provisional Collection of Taxes Act, 1931:** repealed by the Provisional Collection of Taxes Act, 2023. FNA-059 is fixed.
- **MGNREGA:** repealed and replaced by the VB-G RAM G Act, 2025 (s. 37). FNA-126 and FNA-129 are fixed. Items outside this scope that refer to MGNREGA were not checked.
- **RBI's 2025 Directions:** from November 2025, the consolidated Directions supersede the 2021 scale-based regulation circular and the 2016 Account Aggregator Master Direction. The keyed facts were checked against the 2025 texts. The basis lines of BKA-321, 332, 354–357, 359 and 360 still cite the older documents.

## FIXED without a source URL

Seven FIXED items have no source URL: FNA-029, FNA-120, CKA-033, CKA-107, CKA-180, CKA-214 and CKA-250. In each, the only change removed an unsourced date, figure or standard number. What remains has no section, figure, date or named direction, which is the CONFIRMED-CONCEPT test. Each row's note says what was removed.

## Builder change

`builders/cntb_h.py`: the count check accepts 6 to 12 items per microtopic, because a drop leaves a microtopic short of 12. The count may fall but never rise. Per-tier minimums are now printed as notes rather than raised as errors, so drops are reported and not padded.

## FIXED, before → after
- BKA-023: statement 3 'SBI's associate banks were set up under the SBI (Subsidiary Banks) Act, 1959' -> 'SBI was constituted to take over the undertaking of the Imperial Bank' (key '1, 2 and 3' unchanged; explanation now cites s.5(1) allotment to RBI)
- BKA-070: explanation 'IIFCL and IDFC were set up as companies' -> 'NHB was set up under the NHB Act, 1987, and neither IIFCL nor IDFC was created by the 2021 Act' (key NaBFID unchanged)
- BKA-189: explanation "Intraday Liquidity (ILF) ... against eligible securities ... by end of day" -> "Intra-day Liquidity (IDL) ... against collateral ... reversed on the same day" (key unchanged)
- BKA-195: "BPSS is a committee of RBI's Central Board" -> "RBI acts through the Payments Regulatory Board (PSS Act s. 3, substituted w.e.f. 9-5-2025)"; key now "Payments Regulatory Board"
- BKA-215: "PPI-MTS are issued by mass transit system operators" -> "PPI-MTS (issued by banks/non-banks) carry an automated fare collection application usable only for public transport, tolls and parking" (key unchanged)
- BKA-225: statement 2 "introduced one-time mandates" -> "introduced UPI mandates with blocking of funds"; statement 3 "removed UPI PIN" -> "reduced the per-transaction cap" (false; cap was raised); key unchanged "1 and 2 only"
- BKA-246: statement 1 "hardware owned by provider, cash and connectivity from sponsor bank" -> "deployed and operated for banks by managed service providers"; statement 3 "WLAs carry sponsor bank logo" -> "WLAs are set up and owned by banks" (false); key unchanged
- BKA-297: stem "fails ... for three consecutive quarters" (Govt-notified failure factor stated as fixed) -> "fails to meet the inflation target"; key unchanged (report reasons, remedies, time-frame to Centre, s. 45ZN)
- BKA-300: casting vote held by "the Governor, or in his absence the Deputy Governor member" -> "the Governor" only (s. 45Z-I(8)); basis Chapter IIIF -> s. 45Z-I(8)
- BKA-310: explanation "management, capital and audit; reduced dual control" (unsourced) -> s. 56 rewrite: RBI prior approval for co-operative banks' share/debt issues, board supersession, reconstruction schemes without moratorium; key unchanged (co-operative banks)
- BKA-344: "withdrawal from the fund needs RBI's approval" -> "appropriation only for RBI-specified purposes and reported to RBI" (s. 45-IC(2)); key unchanged (20 per cent)
- BKA-345: key "A share of deposits in liquid assets" -> "Investments in approved securities" (s. 45-IB(1) requires unencumbered approved securities, not liquid assets generally)
- BKA-360: explanation "higher capital, liquidity and supervisory requirements" -> "higher capital charge and enhanced, intensive supervisory engagement" (SBR para 3.3); key unchanged
- FNA-029: stem "PMFBY, launched in 2016, replaced:" -> "PMFBY replaced which earlier crop insurance schemes?" (key NAIS and Modified NAIS unchanged; unsourced year removed)
- FNA-023: statement 2 "Guinness World Record for most accounts in one week" -> "supplies the Jan Dhan leg of the JAM trinity" (key 1 and 2 only unchanged; DFS attribution removed)
- FNA-048: "FRBM Review Committee chaired by N. K. Singh ... medium-term anchor" -> "FRBM Review Committee ... principal anchor" (key debt-to-GDP unchanged; fiscal deficit as operational parameter per Budget 2018-19)
- FNA-006: "launched in 2023 ... collateral-free credit" -> "announced in the Union Budget for 2023-24 ... financial support, skill training, brand promotion, market linkage"
- FNA-012: "MSMED framework as revised in 2020 ... removed separate manufacturing/services thresholds" -> "classification notified under the MSMED Act" composite investment-and-turnover test; basis -> MD Lending to MSME Sector
- FNA-036: "run by the Ministry of Labour and Employment" -> removed; Government deposits equal matching share, assured pension from 60 (Interim Budget 2019-20)
- FNA-059: key "Provisional Collection of Taxes Act, 1931" (repealed) -> "Provisional Collection of Taxes Act, 2023"; stem "tax provisions in a Finance Bill" -> "duty of customs or excise in a Bill"; lapse on 75th day
- FNA-120: "linguistic lines in 1956" / "States Reorganisation Act, 1956" -> year removed (key Fazl Ali unchanged)
- FNA-126: "Under MGNREGA ... 15 days" (MGNREGA repealed) -> "Under the VB-G RAM G Act, 2025 ... 15 days" (s. 11)
- FNA-129: "statements about MGNREGA" -> "statements about the VB-G RAM G Act, 2025, which replaces MGNREGA"; statement 1 -> guarantee to households whose adults volunteer for unskilled manual work (key 1 and 2 only unchanged)
- CKA-033: Kilby and Noyce credited (key Robert Noyce unchanged); explanation date 'end of the 1950s' removed
- CKA-171: 700 MB unchanged; explanation '4.7 GB single-layer DVD, 1.44 MB floppy' -> 'data DVD about 4.7 GB' (floppy removed)
- CKA-177: One (unchanged); distractor notes 'RAID 0'/'RAID 6' -> 'fault-tolerant arrangement'/'parity rebuilds only one disk'
- CKA-107: Douglas Engelbart unchanged; explanation dates '1960s' and '1968 demonstration' removed
- CKA-180: shorter-wavelength laser unchanged; distractor note 'both are 12 cm discs' -> 'the two discs are the same size'
- CKA-214: Holds the circulating token unchanged; stem 'IEEE 802.5 Token Ring' -> 'Token Ring', basis -> concept
- CKA-250: 1 and 2 only unchanged; basis 'ISO/IEC 7498-1' -> concept, 'layer 3/2/1' -> layer names
- CKA-272: F4 three presses on A1 -> $A1 (order undocumented) -> what $A1 locks: 'The column only'
- CKA-274: XFD unchanged; stem 'Excel 2010 and later' -> '1,048,576 rows by 16,384 columns'; '.xls ended at IV'/'since 2007' removed
- CKA-310: 2 and 3 only unchanged; statement 2 'Reading View plays inside window, not full screen' -> 'Reading View is for reviewing without a presenter'; '2010 and later' removed
- CKA-343: 1 and 2 only unchanged; explanation 'with 512-byte sectors ... about 2 TB' -> 'limited to disks of 2 TB or smaller'
