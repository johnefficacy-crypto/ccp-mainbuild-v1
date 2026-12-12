# REVIEW: financial-sector-acts notes

71 of 71 units written. 74,030 words in total. Validator: `71 file(s), 0 error(s), 0 warning(s)` with `--today 2026-12-13`.
All notes are `ai_drafted_reviewed` drafts; nothing here is verified or active.

## Read this first

- **Drafted from model recall, with spot web checks from secondary sources only.** No bare Act text was open while drafting. Treat every section number as needing a check against the Act as amended; the "Facts to verify" list (122 entries) names the points most likely to be wrong or out of date.
- **Post-June-2026 changes.** The drafting model's knowledge ends in June 2026. Figures that may have moved since carry `stale_by` on or before 2027-06-13.
- **Recent amending Acts that touch many notes:** the Sabka Bima Sabki Raksha (Amendment of Insurance Laws) Act, 2025 (Insurance Act and IRDA Act notes); the IBC (Amendment) Act, 2026 (all five IBC notes state the pre-2026 law in the body and carry the amendment only in figures, because commencement of individual provisions could not be confirmed); the Jan Vishwas Act, 2026 (amends many Central Acts; whether it touches the NI Act, PSS Act or others in this batch was not confirmed).
- **Length.** Notes run 887 to 1,092 words; most sit above the guide's 750 to 950 aim but inside the 700 to 1,100 limit.
- **Kit issues met.** (1) The exemplars contain no `pending-code` section to copy, so `pending_code()` in `build.py` was written from guide section 5 (figure key `smc-status`, `stale_by` 2027-03-31) and is used by the five SCRA notes; align its wording with the SEBI Act and Depositories Act notes already done. (2) The guide's section 2 path snippet (`parents[3] / 'workbench' / 'notes-gen'`) resolves to `workbench/workbench/notes-gen` from a subject folder; `build.py` uses `parents[4]`.

## Notes

| card_code | microtopic | words | minutes |
|---|---|---|---|
| `fsa-competition-act-abuse-of-dominant-position` | Competition Act — abuse of dominant position (s.4) | 1077 | 8 |
| `fsa-competition-act-anti-competitive-agreements` | Competition Act — anti-competitive agreements (s.3) | 1074 | 8 |
| `fsa-competition-act-cci-composition-inquiry` | Competition Act — CCI composition and inquiry process | 1081 | 8 |
| `fsa-competition-act-combinations-merger-control` | Competition Act — combinations and merger control (s.5, s.6) | 1053 | 8 |
| `fsa-competition-act-penalties-lesser-penalty` | Competition Act — penalties and lesser penalty (s.27, s.46) | 1035 | 7 |
| `fsa-competition-act-settlement-commitment-appeals` | Competition Act — settlement, commitment and appeals | 1043 | 7 |
| `fsa-fema-adjudication-appeals` | FEMA — adjudication and appeals | 1080 | 8 |
| `fsa-fema-authorised-persons-rbi-directions` | FEMA — authorised persons and RBI directions (s.10 to s.12) | 1081 | 8 |
| `fsa-fema-civil-character-contrast-fera` | FEMA — civil character and contrast with FERA | 1060 | 8 |
| `fsa-fema-current-capital-account-lrs` | FEMA — current and capital account transactions (s.5, s.6) and LRS | 1059 | 8 |
| `fsa-fema-penalties-enforcement-compounding` | FEMA — penalties, enforcement and compounding (s.13 to s.15) | 1046 | 7 |
| `fsa-fema-residential-status-s2v` | FEMA — residential status under s.2(v) | 1053 | 8 |
| `fsa-ibc-cirp-initiation-threshold-applicants` | IBC — CIRP initiation, default threshold and applicants (s.4, 7, 9, 10) | 1034 | 7 |
| `fsa-ibc-cirp-timelines-plan-s29a` | IBC — CIRP timelines, resolution plan and s.29A ineligibility | 1046 | 7 |
| `fsa-ibc-liquidation-waterfall-s53` | IBC — liquidation waterfall under s.53 | 968 | 7 |
| `fsa-ibc-moratorium-irp-rp-coc` | IBC — moratorium, IRP/RP and CoC decision-making | 1042 | 7 |
| `fsa-ibc-pre-pack-msme-ibbi` | IBC — pre-packaged insolvency for MSMEs and IBBI | 1054 | 8 |
| `fsa-insurance-act-assignment-nomination-s38-s39` | Insurance Act — assignment and nomination under ss.38–39 | 1065 | 8 |
| `fsa-insurance-act-investments-loans-commission` | Insurance Act — investments, loans and commission controls | 1070 | 8 |
| `fsa-insurance-act-registration-capital-foreign-insurers` | Insurance Act — registration, capital and foreign insurer restrictions | 1055 | 8 |
| `fsa-insurance-act-s45-indisputability-s64vb-premium` | Insurance Act — s.45 indisputability and s.64VB premium in advance | 1085 | 8 |
| `fsa-insurance-act-surveyors-penalties-appeals` | Insurance Act — surveyors, penalties and appeals | 1040 | 7 |
| `fsa-irda-act-central-government-control-advisory-committee` | IRDA Act — Central Government control and advisory committee | 965 | 7 |
| `fsa-irda-act-duties-powers-functions-s14` | IRDA Act — duties, powers and functions under s.14 | 942 | 7 |
| `fsa-irda-act-establishment-composition-tenure` | IRDA Act — establishment, composition and tenure | 950 | 7 |
| `fsa-irda-act-funds-accounts-reports` | IRDA Act — funds, accounts and reports | 938 | 7 |
| `fsa-ifsca-act-application-definitions-sez-linkage` | IFSCA Act — application, definitions and SEZ linkage | 1078 | 8 |
| `fsa-ifsca-act-central-government-powers-overriding` | IFSCA Act — Central Government powers and overriding provisions | 1046 | 7 |
| `fsa-ifsca-act-composition-tenure-meetings` | IFSCA Act — composition, tenure and meetings | 977 | 7 |
| `fsa-ifsca-act-finance-foreign-currency-accountability` | IFSCA Act — finance, foreign currency and accountability | 1058 | 8 |
| `fsa-ifsca-act-functions-powers-first-schedule` | IFSCA Act — functions and powers under First Schedule Acts | 1059 | 8 |
| `fsa-llp-act-conversion-into-llp` | LLP Act — conversion into LLP | 1075 | 8 |
| `fsa-llp-act-incorporation-legal-status-liability` | LLP Act — incorporation, legal status and liability | 1068 | 8 |
| `fsa-llp-act-partners-designated-partners-mutual-rights` | LLP Act — partners, designated partners and mutual rights | 1049 | 7 |
| `fsa-llp-act-small-llp-filings-decriminalisation` | LLP Act — small LLP, filings and decriminalisation | 1054 | 8 |
| `fsa-llp-act-winding-up-dissolution` | LLP Act — winding up and dissolution | 1092 | 8 |
| `fsa-ni-act-s138-cheque-dishonour-timelines` | NI Act — cheque dishonour under s.138 and complaint timelines | 1063 | 8 |
| `fsa-ni-act-crossing-cheques-banker-protection` | NI Act — crossing of cheques and banker protection | 1070 | 8 |
| `fsa-ni-act-holder-hdc-negotiation` | NI Act — holder, holder in due course and negotiation | 1046 | 7 |
| `fsa-ni-act-s143a-s148-interim-compensation-deposit` | NI Act — interim compensation and appeal deposit (s.143A, s.148) | 1021 | 7 |
| `fsa-ni-act-maturity-days-of-grace` | NI Act — maturity and days of grace | 969 | 7 |
| `fsa-ni-act-promissory-note-bill-cheque` | NI Act — promissory notes, bills of exchange and cheques | 1054 | 8 |
| `fsa-pss-act-authorisation-revocation-appeal` | PSS Act — authorisation, revocation and appeal (s.4–s.9, s.34) | 991 | 7 |
| `fsa-pss-act-designated-authority-prb` | PSS Act — designated authority and Payments Regulatory Board (s.3) | 892 | 6 |
| `fsa-pss-act-offences-penalties-eft-dishonour` | PSS Act — offences, penalties and EFT dishonour (s.25–s.30) | 1088 | 8 |
| `fsa-pss-act-rbi-directions-oversight` | PSS Act — RBI directions and oversight (s.17) | 1046 | 7 |
| `fsa-pss-act-settlement-finality-netting-funds` | PSS Act — settlement finality, netting and customer funds (s.23, s.23A) | 1062 | 8 |
| `fsa-pfrda-act-appeals-funds-oversight` | PFRDA Act — appeals, funds and oversight | 944 | 7 |
| `fsa-pfrda-act-constitution-composition-tenure` | PFRDA Act — constitution, composition and tenure | 887 | 6 |
| `fsa-pfrda-act-nps-intermediaries` | PFRDA Act — National Pension System and intermediaries | 1071 | 8 |
| `fsa-pfrda-act-penalties-adjudication-offences` | PFRDA Act — penalties, adjudication and offences | 1002 | 7 |
| `fsa-pfrda-act-scope-functions` | PFRDA Act — scope and functions of the Authority | 1050 | 7 |
| `fsa-pmla-arrest-bail-appellate-tribunal-s66` | PMLA — arrest, bail (s.45), Appellate Tribunal and s.66 | 1076 | 8 |
| `fsa-pmla-offence-punishment-s3-s4` | PMLA — offence of money laundering and punishment (s.3, s.4) | 1033 | 7 |
| `fsa-pmla-provisional-attachment-adjudicating-authority` | PMLA — provisional attachment and Adjudicating Authority | 1067 | 8 |
| `fsa-pmla-reporting-entities-records-fiu-ind` | PMLA — reporting entities, record-keeping and FIU-IND | 1076 | 8 |
| `fsa-pmla-scheduled-offences-proceeds-of-crime` | PMLA — scheduled offences and proceeds of crime | 1070 | 8 |
| `fsa-rdb-act-drat-appeal-pre-deposit` | RDB Act — DRAT appeal and pre-deposit | 1039 | 7 |
| `fsa-rdb-act-drt-jurisdiction-threshold` | RDB Act — DRT jurisdiction and pecuniary threshold | 1033 | 7 |
| `fsa-rdb-act-original-application-limitation` | RDB Act — original application procedure and limitation | 1027 | 7 |
| `fsa-rdb-act-recovery-certificate-officer` | RDB Act — recovery certificate and recovery officer | 1069 | 8 |
| `fsa-scra-notified-areas-legality-of-derivatives` | SCRA — contracts in notified areas and legality of derivatives | 1076 | 8 |
| `fsa-scra-definitions-securities-derivatives-spot-options` | SCRA — definitions of securities, derivatives, spot delivery and options | 1077 | 8 |
| `fsa-scra-listing-delisting-appeals-mps` | SCRA — listing, delisting appeals and minimum public shareholding | 1080 | 8 |
| `fsa-scra-penalties-adjudication-s23-s23h` | SCRA — penalties and adjudication under s.23 to s.23H | 1073 | 8 |
| `fsa-scra-recognition-bye-laws-control-of-exchanges` | SCRA — recognition, bye-laws and control of stock exchanges | 1083 | 8 |
| `fsa-sarfaesi-arcs-cersai` | SARFAESI — asset reconstruction companies and CERSAI | 1071 | 8 |
| `fsa-sarfaesi-consortium-consent-s14-assistance` | SARFAESI — consortium consent (s.13(9)) and CMM/DM assistance (s.14) | 1060 | 8 |
| `fsa-sarfaesi-s17-drt-s18-drat-pre-deposit` | SARFAESI — DRT application (s.17) and DRAT pre-deposit (s.18) | 1079 | 8 |
| `fsa-sarfaesi-s31-exclusions-applicability` | SARFAESI — exclusions under s.31 and applicability | 1048 | 7 |
| `fsa-sarfaesi-s13-demand-notice-enforcement` | SARFAESI — s.13 demand notice, representation and enforcement measures | 1085 | 8 |

## Facts to verify

- `fsa-competition-act-abuse-of-dominant-position`: CCI (Determination of Cost of Production) Regulations, 2025 replaced the 2009 Regulations (as_of 7 May 2025 is from memory). Check cci.gov.in > Legal Framework > Regulations.
- `fsa-competition-act-cci-composition-inquiry`: Chairperson is Ravneet Kaur (took charge 23 May 2023). Check cci.gov.in "Commission" page for any change after June 2026.
- `fsa-competition-act-cci-composition-inquiry`: 2023 amendment points asserted: three-year limitation in Section 19, Director General appointed by the CCI with prior Central Government approval (Section 16), search-and-seizure powers set out in Section 41, "technology" added to Section 8 qualifications. Check the Competition (Amendment) Act, 2023 text.
- `fsa-competition-act-combinations-merger-control`: Section 5 thresholds (₹2,500 cr / ₹7,500 cr; group ₹10,000 cr / ₹30,000 cr; USD figures) are the 7 March 2024 values (S.O. 1131(E)). Section 20(3) calls for a two-yearly revision, so a March 2026 or later revision is possible; a web search found none. Check cci.gov.in > Combination > Notifications.
- `fsa-competition-act-combinations-merger-control`: de minimis ₹450 crore / ₹1,250 crore under the Competition (Minimum Value of Assets or Turnover) Rules, 2024; deal value threshold ₹2,000 crore in force 10 September 2024. Same source.
- `fsa-competition-act-combinations-merger-control`: filing fees Form I ₹30 lakh, Form II ₹90 lakh (CCI (Combinations) Regulations, 2024). Check the Regulations as amended.
- `fsa-competition-act-penalties-lesser-penalty`: CCI (Determination of Monetary Penalty) Guidelines, 2024: base of up to 30% of average relevant turnover, then the 10% global-turnover cap. Check the Guidelines text (6 March 2024).
- `fsa-competition-act-penalties-lesser-penalty`: Section 44 maximum raised from ₹1 crore to ₹5 crore by the 2023 Act. Check the amended Section 44.
- `fsa-competition-act-penalties-lesser-penalty`: lesser penalty tiers 100% / 50% / 30% and lesser penalty plus up to 30% (Lesser Penalty Regulations, 2024, gazetted 20 February 2024). Confirmed by web search against secondary sources only.
- `fsa-competition-act-settlement-commitment-appeals`: 45-day windows and the 15% maximum settlement discount (Settlement and Commitment Regulations, 2024); Section 48C legal costs up to ₹1 crore; Section 53N compensation extending to settlement orders. Check the Regulations and the 2023 Act.
- `fsa-competition-act-settlement-commitment-appeals`: first settlement, Google Android TV, April 2025, ₹20.24 crore (web search confirmed via PIB and press reports).
- `fsa-fema-authorised-persons-rbi-directions`: FFMC net owned funds ₹25 lakh (single branch) / ₹50 lakh (multiple branches) and the AD Category I/II/III descriptions. RBI published a draft revamp of the authorisation framework in December 2023; check whether final directions have changed categories or capital. Source: RBI Master Direction on Money Changing Activities and any successor.
- `fsa-fema-current-capital-account-lrs`: LRS limit USD 250,000 (RBI Master Direction on LRS). Check for any change in 2026.
- `fsa-fema-current-capital-account-lrs`: TCS on LRS: nil up to ₹10 lakh; 20% above; 2% for education and medical from 1 April 2026 (Budget 2026, press reports). Check the Finance Act, 2026 and the Income-tax Act, 2025 provision. The overseas tour package rate is deliberately left out because sources conflict on its threshold.
- `fsa-fema-current-capital-account-lrs`: international credit card spending outside LRS (2023 inclusion deferred). Check the current status in the Current Account Transactions Rules.
- `fsa-fema-penalties-enforcement-compounding`: compounding officer limits (₹60 lakh / ₹2.5 crore / ₹5 crore) and ₹10,000 fee under the 2024 Rules (web search confirmed); the "not compoundable" list and the 15-day payment period should be checked against the 2024 Rules and the RBI Master Direction on compounding.
- `fsa-fema-residential-status-s2v`: the Income-tax contrast cites Section 6 of the 1961 Act; confirm the section number under the Income-tax Act, 2025 (in force 1 April 2026) and adjust the source_ref if needed.
- Gaps left out on purpose (could not source): the threshold value prescribed under the proviso to Section 37A(1) of FEMA; pecuniary limits of each rank of FEMA Adjudicating Authority; appeal fees under the 2000 Adjudication Rules; CCI's sanctioned strength in practice (Chairperson plus three Members); cooling-off period in Section 12 of the Competition Act; the list of investors exempt from prior notice under Section 6 (seven-day filing).
- fsa-ibc-cirp-initiation-threshold-applicants: IBC (Amendment) Act, 2026 (assent 6 April 2026, Act 6 of 2026); which provisions commenced on 26 May 2026 (S.O. 2625(E), 22 May 2026) and the exact text of the reworked Section 7(5); whether it overrides Vidarbha Industries. Web sources conflict on commencement. Check the Gazette notification and ibbi.gov.in. If Section 7(5) now makes admission mandatory, the "Discretion" bullet needs a rewrite.
- fsa-ibc-cirp-timelines-plan-s29a: Section 12A after the 2026 Act (90% CoC, on the RP's application, window between CoC constitution and first invitation of plans) and whether in force; also the reported new Section 30(2)(ba) floor for dissenting financial creditors, which is not in the note. Check the Gazette / IBBI bare Code.
- fsa-ibc-liquidation-waterfall-s53: 2026 Act's reported clarification that "security interest" covers only consensual security (statutory government charges rank under Section 53(1)(e)); wording and commencement. Check the amended Section 3(31) / Section 53 in the IBBI bare Code.
- fsa-ibc-liquidation-waterfall-s53: liquidation to be completed in one year (IBBI Liquidation Process Regulations, Regulation 44, since 25 July 2019); confirm unchanged and whether the 2026 Act put a liquidation time limit in the Code itself.
- fsa-ibc-pre-pack-msme-ibbi: CIIRP (Chapter IV-A, Sections 58A to 58K) commencement status; MSME classification limits effective 1 April 2025 (msme.gov.in); pre-pack threshold still ₹10 lakh (MCA S.O. 1543(E), 9 April 2021).
- fsa-ibc-cirp-initiation-threshold-applicants: CIRP threshold still ₹1 crore (S.O. 1205(E), 24 March 2020); FSP Rules threshold of ₹500 crore for NBFCs (MCA notification, 18 November 2019).
- fsa-ibc-moratorium-irp-rp-coc: CoC thresholds (51/66/90) unchanged by the 2026 Act; as_of for the figure uses 6 June 2018 (2018 Ordinance date). Check the amended Sections 21, 22, 27, 28.
- fsa-rdb-act-drt-jurisdiction-threshold, fsa-rdb-act-drat-appeal-pre-deposit: 39 DRTs and 5 DRATs (financialservices.gov.in/drt-drat, checked by web search Dec 2026, page undated); as_of set to 2026-06-30 as a placeholder.
- fsa-rdb-act-drt-jurisdiction-threshold, fsa-rdb-act-drat-appeal-pre-deposit: term and age of Presiding Officer (5 years / 65) and Chairperson (5 years / 70) are given "as the Act reads" (Sections 6 and 11); the Tribunals Reforms Act, 2021 and later Supreme Court rulings on it may govern actual tenure. Check current DFS appointment rules.
- fsa-rdb-act-original-application-limitation: OA fee slab (₹12,000 / ₹1,000 per lakh / cap ₹1,50,000) from Rule 7 of the DRT (Procedure) Rules, 1993; confirm current rule. as_of is a placeholder (2026-06-30).
- fsa-rdb-act-original-application-limitation: sub-section numbers inside Section 19 as amended in 2016 (19(4) summons in 30 days; 19(5) written statement 30 + 15 days; 19(5A); 19(10A); 19(20) order in 30 days; 19(24) 180 days). Check against the bare Act on indiacode.nic.in.
- fsa-rdb-act-recovery-certificate-officer: Section 29 still refers to the Income-tax Act, 1961 Schedules; the Income-tax Act, 2025 replaced the 1961 Act from 1 April 2026. Check whether Section 29 was consequentially amended and how the note should cite it.
- fsa-sarfaesi-arcs-cersai: ARC minimum NOF ₹300 crore glide path (RBI circular 11 October 2022; Master Direction 24 April 2024); SR investment rule (15% of transferors' investment or 2.5% of SRs); 5 + 3 year realisation period; ₹1,000 crore NOF for IBC resolution applicant. Check the current RBI Master Direction on ARCs.
- fsa-sarfaesi-arcs-cersai: Chapter IV-A commencement date (24 January 2020); Section 23 filing time (30 days under the Central Registry Rules after the 2016 amendment); CERSAI shareholding (Central Government 51%); NARCL guarantee ₹30,600 crore and whether its five-year window (from September 2021) has lapsed or been extended.
- fsa-sarfaesi-s31-exclusions-applicability: NBFC notification dates and limits (5 Aug 2016: ₹500 crore / ₹1 crore; 24 Feb 2020: ₹100 crore / ₹50 lakh; 12 Feb 2021: ₹20 lakh). Check DFS Gazette notifications; confirm no later reduction.
- fsa-sarfaesi-s31-exclusions-applicability: Section 31(c) and (d) still cite the Aircraft Act, 1934 and Merchant Shipping Act, 1958; both have been re-enacted (Bharatiya Vayuyan Adhiniyam, 2024; Merchant Shipping Act, 2025). Check whether Section 31 was consequentially amended.
- fsa-sarfaesi-s17-drt-s18-drat-pre-deposit: as_of for the Section 18 deposit figure uses 11 November 2004 (2004 Amendment Act commencement); confirm.
- fsa-sarfaesi-s13-demand-notice-enforcement: Security Interest (Enforcement) Rules, Rule 8(6) (30 / 15 days) and Rule 9 (25%, 15 days, up to three months) as amended in 2016; confirm current text.
Insurance Act, 1938. The Sabka Bima Sabki Raksha (Amendment of Insurance Laws) Act, 2025 (Act 40 of 2025, in force 5 February 2026 by S.O. 490(E)) was confirmed only from secondary summaries (PIB, PRS, law-firm notes). Check every item below against the India Code consolidated text of the Insurance Act ("As on 15 April 2026" or later) and the Gazette copy of Act 40 of 2025.
- `fsa-insurance-act-assignment-nomination-s38-s39`: whether the 2025 Act touched Sections 38 or 39 at all (note assumes not); sub-section numbers 38(2), 38(3), 39(7), 39(8). Check: India Code, Insurance Act ss.38-39.
- `fsa-insurance-act-investments-loans-commission`: new Section 27 wording and omission of Sections 27A to 27C (confirmed); status of Section 27D (not confirmed, note does not mention it) and that Section 27E survives unchanged. Check: India Code; Act 40 of 2025, s.21.
- `fsa-insurance-act-investments-loans-commission`: investment floors 25%/50% (life) and 20%/30% (general) and the regulation's name and date. Check: IRDAI (Actuarial, Finance and Investment Functions of Insurers) Regulations, 2024 and the master circular on investments.
- `fsa-insurance-act-investments-loans-commission`: expenses-of-management limits 30% (general) and 35% (standalone health). Check: IRDAI (Expenses of Management, including Commission, of Insurers) Regulations, 2024.
- `fsa-insurance-act-investments-loans-commission`: Section 29 as it now stands (employee-loan scheme, agent advance capped at previous year's renewal commission) and Section 41 penalty of ₹10 lakh; whether the 2025 Act changed either. Check: India Code ss.29, 41.
- `fsa-insurance-act-registration-capital-foreign-insurers`: minimum paid-up equity ₹100 crore / ₹200 crore retained after the 2025 Act (one summary says retained; another says Section 6 was recast in net-owned-fund terms). Check: India Code s.6.
- `fsa-insurance-act-registration-capital-foreign-insurers`: foreign reinsurer net owned fund ₹1,000 crore (PIB confirms the cut from ₹5,000 crore). Check: India Code s.6 proviso.
- `fsa-insurance-act-registration-capital-foreign-insurers`: 100% foreign investment sits in Section 2(7A) and any conditions (resident-Indian key management etc.) in the Indian Insurance Companies (Foreign Investment) Rules as amended in 2025-26. Check: India Code s.2(7A); Ministry of Finance rules.
- `fsa-insurance-act-registration-capital-foreign-insurers`: share-transfer approval under Section 6A: which limb moved from 1% to 5%, and whether the "transferee holding above 5%" limb is unchanged. Check: India Code s.6A(4).
- `fsa-insurance-act-registration-capital-foreign-insurers`: composite licence is NOT stated in the note (reports conflict on whether the enacted Act allows one insurer to do life and general business). Reviewer may add a line once confirmed. Also whether the definition of insurance co-operative society dropped its ₹100 crore capital condition.
- `fsa-insurance-act-registration-capital-foreign-insurers`: Section 2CB penalty ₹5 crore; Section 103 penalty ₹25 crore and 10 years; 30-day appeal to SAT on refusal of registration. Check: India Code ss.2CB, 3, 103.
- `fsa-insurance-act-s45-indisputability-s64vb-premium`: whether the 2025 Act amended Section 45 or Section 64VB (note assumes not); the 90-day refund and sub-section numbering of Section 45. Check: India Code ss.45, 64VB; Insurance Rules, 1939, rr.58-59.
- `fsa-insurance-act-surveyors-penalties-appeals`: surveyor-report thresholds ₹50,000 (motor) / ₹1 lakh (other) and the `as_of` date 13 Nov 2015. Check: IRDAI (Insurance Surveyors and Loss Assessors) Regulations, 2015 as amended, or any 2024-26 replacement.
- `fsa-insurance-act-surveyors-penalties-appeals`: Section 102 cap ₹10 crore with ₹1 lakh per day (confirmed from summaries); whether Sections 103, 104, 105, 105B amounts changed; exact content and numbering of 105B (ss.32B to 32D), 105C (adjudication) and 105D (factors); where the disgorgement power sits. Check: India Code ss.102-105D.
- `fsa-insurance-act-surveyors-penalties-appeals`: surveyors included in "insurance intermediary" and one-time/perpetual registration (from summaries). Check: India Code s.2(10B), s.42D, s.64UM.
- `fsa-insurance-act-surveyors-penalties-appeals`: Insurance Ombudsman limit ₹50 lakh and its date (9 Nov 2023 used). Check: Insurance Ombudsman Rules, 2017 as amended.
IRDA Act, 1999. Check against India Code consolidated text and Act 40 of 2025 (Part amending the 1999 Act).
- `fsa-irda-act-central-government-control-advisory-committee`: 2025 change to regulation-making (draft publication, with exceptions for internal functioning and public interest): exact section and wording. Whether Section 25 (Advisory Committee, 25 members) or Section 19 (six months) changed.
- `fsa-irda-act-central-government-control-advisory-committee`: Section 23 delegation excludes the regulation-making power (stated from memory of the text).
- `fsa-irda-act-duties-powers-functions-s14`: current text of Section 14(2) clauses (i), (m), (n) and whether the 2025 Act rewrote any clause (one source says clause (n) now refers to penalty under s.102); content of Sections 14A to 14E.
- `fsa-irda-act-establishment-composition-tenure`: whole-time member age limit raised from 62 to 65 (in the Bill as introduced; confirm in the enacted Act); composition 1 + 5 + 4 unchanged.
- `fsa-irda-act-establishment-composition-tenure`: IRDAI Chairperson Ajay Seth, appointment date July 2025. Check: IRDAI website / ACC order.
- `fsa-irda-act-funds-accounts-reports`: Section 16 sources of the Fund after 2025; where the Policyholders' Education and Protection Fund is constituted and what is credited to it (penalties?). Note only says the 2025 Act "provides for" it.
- `fsa-irda-act-funds-accounts-reports`: nine-month annual report deadline (Section 20) and SEBI's 90-day comparison (SEBI Act s.18).
PFRDA Act, 2013. No amendment found up to the search date; reports of a PFRDA (Amendment) Bill (FDI up to 100%, NPS Trust separation) are proposals only.
- All five PFRDA notes: confirm no PFRDA (Amendment) Act has been passed in the 2026 Monsoon or Winter Session. Check: PRS bill track, Lok Sabha/Rajya Sabha bulletins.
- `fsa-pfrda-act-nps-intermediaries`: foreign investment cap for pension funds. Section 24 text (26% or the insurance percentage, whichever is higher) is stated; the figure block gives 49% under the FDI policy as of 24 April 2015. Whether the cap moved with insurance to 74% or 100% is not confirmed. Check: FEM (Non-debt Instruments) Rules, 2019, Schedule I; DPIIT consolidated FDI policy.
- `fsa-pfrda-act-appeals-funds-oversight`: Section 44 supersession period (six months) and Section 46 annual report deadline (no number given in the note; gap). Section numbers 39 to 46 are from memory of the arrangement of sections.
- `fsa-pfrda-act-appeals-funds-oversight`: Section 41 sources of the Subscriber Education and Protection Fund.
- `fsa-pfrda-act-constitution-composition-tenure`: PFRDA Chairperson S. Ramann and the date (June 2025). Check: PFRDA website.
- `fsa-pfrda-act-penalties-adjudication-offences`: Section 28 sub-sections. Only two limbs are stated (unregistered activity: ₹1 lakh a day or ₹1 crore, whichever less; general non-compliance: ₹1 crore or five times profit, whichever higher). Any further limbs (failure to furnish returns etc.) were left out as unconfirmed. Also confirm Section 31 (attachment, supersession of an intermediary's board) wording, and that the Jan Vishwas Acts did not amend these sections.
- `fsa-pfrda-act-scope-functions`: sub-section numbering of Section 12 (especially (5) and (6)) and the exclusion for pre-1 January 2004 appointees; Sections 15 to 19 headings.
IFSCA Act (check against the India Code text, https://www.indiacode.nic.in/handle/123456789/14009, unless stated)
- fsa-ifsca-act-functions-powers-first-schedule: full list of the 14 First Schedule Acts. Only ten are named in the note (RBI Act, BR Act, DICGC Act; SCRA, SEBI Act, Depositories Act; Insurance Act, GIBNA 1972, IRDA Act; PFRDA Act). The other four RBI-row Acts are left as "other RBI-administered Acts" because I could not confirm them. Check the First Schedule and complete the table; also confirm no later notification has amended the Schedule (figure `fs-count`).
- fsa-ifsca-act-functions-powers-first-schedule: sub-section numbers 12(1), 12(2), 13(1), 13(4); that Section 23 excludes the regulation-making power from delegation; that the power to amend the First Schedule is by notification (section number not given in the note).
- fsa-ifsca-act-application-definitions-sez-linkage: exact wording of the "financial product" definition in Section 3 (the note says "certain foreign currency contracts" without the qualifier); that Section 1 extends the Act to the whole of India; that undefined words take their meaning from the First Schedule Acts and the SEZ Act.
- fsa-ifsca-act-application-definitions-sez-linkage: commencement table. Confirmed: Sections 1 to 11, 14 to 16, 27, 29, 30 and 34 on 27 April 2020; Sections 13 and 33 on 1 October 2020. The middle tranche (Sections 12, 17 to 26, 28, 31, 32) is written as "later in 2020"; insert the exact date from the commencement notification.
- fsa-ifsca-act-application-definitions-sez-linkage: years of the notifications for bullion contracts (2020), aircraft leasing (2020) and ship leasing (2021); figure `ifsc-count` (still one IFSC, GIFT City). Check ifsca.gov.in notifications.
- fsa-ifsca-act-composition-tenure-meetings: figure `chair`. K. Rajaraman took charge in August 2023; a three-year term would have ended around August 2026, after my knowledge cutoff. Check https://ifsca.gov.in/Pages/Contents/Chairperson and update.
- fsa-ifsca-act-composition-tenure-meetings: whether the Chairperson (not only the two "other Members") is appointed on a Selection Committee's recommendation; the post-office employment restriction (the note gives no period; add the period and the section number); section numbers for the Chairperson's powers, meetings and vacancies (the note gives none beyond Sections 4 to 7); the conflict-of-interest and casting-vote wording.
- fsa-ifsca-act-central-government-powers-overriding: Section 22 supersession: the maximum period (not stated in the note; sister Acts use six months), the exact grounds and the laying requirement. Section numbers used: 21, 22, 23, 24, 25, 31, 33, 34 (34 as removal of difficulties is inferred from the commencement notification, please confirm). Rule-making and laying are described without section numbers.
- fsa-ifsca-act-finance-foreign-currency-accountability: Section 17 detail (at least two Members; three review heads; review at least once a year; report goes to the Authority); Section 19 timing of the annual report (not stated in the note); figure `fc-list` (currencies specified under Section 20; check the First Schedule to the IFSCA (Banking) Regulations, 2020 as amended) and the statement that rupee use is limited to purposes such as administrative expenses.
LLP Act (check against the India Code text of the LLP Act, 2008 as amended by Act 31 of 2021, and the LLP Rules, 2009 on mca.gov.in)
- fsa-llp-act-small-llp-filings-decriminalisation: figure `small-llp-limits`: confirm no higher small LLP limits have been prescribed since 1 April 2022. Figure `audit-limits`: Rule 24(8) wording ("or") and the common reading that audit is compulsory when either limit is crossed.
- fsa-llp-act-small-llp-filings-decriminalisation: penalty figures in Sections 34(5), 35(2) and 76A (₹100 a day; caps ₹1 lakh and ₹50,000; half penalty for small and start-up LLPs; 60-day appeal to the Regional Director; 90-day payment default consequences); the "24 penal provisions before, 12 moved to adjudication" count (PIB release on the 2021 Amendment Act).
- fsa-llp-act-partners-designated-partners-mutual-rights: figure `resident-days` (120 days during the financial year, Explanation to Section 7(1) as amended).
- fsa-llp-act-incorporation-legal-status-liability: figure `s30-punishment` (five years; ₹50,000 to ₹5 lakh); Section 17 three-month compliance period as amended; commencement date 31 March 2009.
- fsa-llp-act-conversion-into-llp: Form numbers (17 for firms, 18 for companies) and rule numbers 38 to 40; the 15-day intimation under Section 58(1); the 12-month / 14-day correspondence rule in the Schedules.
- fsa-llp-act-winding-up-dissolution: that Section 64(c) (inability to pay debts) was omitted by the Tenth Schedule to the IBC; that voluntary liquidation of a solvent LLP now runs under Section 59 of the IBC rather than the 2012 Rules; figure `strike-off-period` (Rule 37: two years for Registrar action, one year for Form 24, as amended in 2017; the as_of date 2017-05-16 is approximate); figure `ibc-threshold` (₹1 crore since 24 March 2020; check for any change under the IBC amendments of 2025-26); that designated partners' liability survives strike-off.
- `fsa-ni-act-s138-cheque-dishonour-timelines`: cheque validity of three months from 1 April 2012 (figure `cheque-validity`). Check RBI circular DBOD.AML BC.No.47/14.01.001/2011-12 of 4 November 2011 and that no later change applies.
- `fsa-ni-act-s138-cheque-dishonour-timelines`: worked example answer "by 4 June" relies on excluding the day the cause of action arises (Econ Antri Ltd v. Rom Industries, 2013). Check the counting.
- `fsa-ni-act-s138-cheque-dishonour-timelines`: Section 142(2) effective date 15 June 2015 (Ordinance date carried into the 2015 Amendment Act); Section 143 summary-trial sentence "up to one year and fine above ₹5,000". Check the bare Act.
- `fsa-ni-act-s138-cheque-dishonour-timelines` and all NI Act notes: the Jan Vishwas (Amendment of Provisions) Act, 2026 (Act 8 of 2026, assent 7 April 2026, in force 15 May 2026) amends about 79 Central Acts. Not confirmed whether the NI Act is among them. Check its Schedule.
- `fsa-ni-act-s143a-s148-interim-compensation-deposit`: Bank Rate 6.25% (figure `bank-rate`, taken from the authoring guide's December 2026 policy line; as_of set to 2026-12-13 because the policy date was not given). Check RBI's current rates page and correct as_of.
- `fsa-ni-act-s143a-s148-interim-compensation-deposit`: case names and years (G.J. Raja 2019; Surinder Singh Deswal 2019; Jamboo Bhandari v. MPSIDC 2023; Rakesh Ranjan Shrivastava 2024) and the statement that the CrPC reference is "now replaced by the BNSS, 2023". Check SCC/Supreme Court site.
- `fsa-ni-act-crossing-cheques-banker-protection`: RBI instruction that account payee cheques are collected only for the named payee. Check the current RBI Master Circular/Direction on customer service.
- `fsa-ni-act-maturity-days-of-grace`: weekdays used in the worked example (1 April 2027 Thursday; 4 April 2027 Sunday; 3 April 2027 a first Saturday, so a business day). Check a 2027 calendar and the bank holiday list.
- `fsa-pss-act-authorisation-revocation-appeal`: application fee ₹10,000 (figure `application-fee`). Check the PSS Regulations, 2008 as amended.
- `fsa-pss-act-authorisation-revocation-appeal`: Section 4 clearing-house proviso, "at least 51% of equity held by public sector banks". Check Section 4(2) of the bare Act.
- `fsa-pss-act-authorisation-revocation-appeal`: perpetual validity of the Certificate of Authorisation, circular dated 4 December 2020 (figure `coa-validity`). Check RBI notification and any later change.
- `fsa-pss-act-authorisation-revocation-appeal`: sub-section number for the six-month disposal target in Section 7 (note cites only "7"); revocation order "includes provisions to protect persons affected". Check the bare Act.
- `fsa-pss-act-designated-authority-prb`: date the PRB Regulations, 2025 were notified (note says "May 2025"; the RBI gazette file is named June 2025). Check the Gazette.
- `fsa-pss-act-designated-authority-prb`: current Central Government nominees (figure `prb-nominees`: Secretary DFS, Secretary MeitY, Aruna Sundararajan, as reported for 30 September 2025). Check the RBI press release and any change since.
- `fsa-pss-act-designated-authority-prb`: working rules from the 2025 Regulations: four-year term with no re-nomination, six weeks' resignation notice, at least two meetings a year, quorum of three, casting vote of the person presiding, Principal Legal Adviser as permanent invitee, DPSS assisting the Board, RBI officer member being the Executive Director. One secondary source gave the quorum as four. Check the Regulations text.
- `fsa-pss-act-designated-authority-prb`: history rows: BPSS set up 2005; Ratan Watal Committee 2016; 2018 inter-ministerial committee and RBI dissent. Check RBI publications.
- `fsa-pss-act-offences-penalties-eft-dishonour`: Section 26 sub-section amounts are the original 2007 figures. Confirm that the Jan Vishwas Act, 2023 changed only Section 30 (₹5 lakh to ₹10 lakh, in force 22 January 2024) and whether the Jan Vishwas Act, 2026 touched Sections 26 to 31. Check India Code and RBI's penalty framework of 30 January 2025.
- `fsa-pss-act-offences-penalties-eft-dishonour`: Section 28 proviso (aggrieved person may complain for Section 25) and Section 31 wording on non-compoundable offences. Check the bare Act.
- `fsa-pss-act-rbi-directions-oversight`: Section 11 statement that RBI may dispense with the 30-day notice in the public interest; Section 15 disclosure exception wording. Check the bare Act.
- `fsa-pss-act-rbi-directions-oversight`: data-storage circular date 6 April 2018 and its citation of Sections 10(2) and 18. Check RBI notification.
- `fsa-pss-act-settlement-finality-netting-funds`: commencement date of the 2015 Amendment Act is not stated in the note (gap, not known); Section 24 "officer not below Joint Secretary"; central counterparty wording. Check the bare Act as amended.
- `fsa-pmla-arrest-bail-appellate-tribunal-s66`: figure `s45-status`. Whether the review petitions against Vijay Madanlal Choudhary (2022) have been decided, and whether Section 45 still stands as upheld. Check: Supreme Court of India case status / judgments since June 2026.
- `fsa-pmla-arrest-bail-appellate-tribunal-s66`: figure `s66-agencies`. Count of bodies notified under Section 66(1)(ii): 25 after the 22 November 2022 notification, GSTN added July 2023 (web-confirmed from secondary sources only); a later notification adding I4C was also reported. Check: Department of Revenue gazette notifications amending the 2006 notification; restate the count.
- `fsa-pmla-arrest-bail-appellate-tribunal-s66`: Finance Act, 2016 made the SAFEMA tribunal the PMLA Appellate Tribunal; "endeavour to dispose within six months". Check: PMLA Sections 25, 26 (India Code).
- `fsa-pmla-provisional-attachment-adjudicating-authority`: Section 6 composition (Chairperson + two Members; law / administration / finance or accountancy) and seat at New Delhi. Tenure (five years / age 65) deliberately left out as not confirmed. Check: PMLA Section 6 (India Code).
- `fsa-pmla-provisional-attachment-adjudicating-authority`: figure `attach-periods`. 365 days in Section 8(3)(a) (2019; 90 days after 2018). Check: PMLA Section 8 as amended.
- `fsa-pmla-reporting-entities-records-fiu-ind`: figure `pml-thresholds`. ₹10 lakh cash, ₹5 lakh cross-border wire, ₹50 lakh immovable property; due dates (15th of next month; STR seven working days); beneficial-owner threshold above 10% for companies (7 March 2023) and partnerships (4 September 2023, G.S.R. 652(E)), web-confirmed from secondary sources. Check: PML (Maintenance of Records) Rules, 2005, Rules 3, 8, 9 as amended to date, on the FIU-IND site.
- `fsa-pmla-reporting-entities-records-fiu-ind`: dates and scope of the 2023 notifications (7 March VDA service providers; 3 May CA/CS/CMA; 9 May company formation agents and trustees). Check: Ministry of Finance gazette notifications.
- `fsa-pmla-scheduled-offences-proceeds-of-crime`: figure `part-a-count`. Part A has 29 paragraphs, the last being Companies Act Section 447; and whether the Schedule has been formally amended to cite the Bharatiya Nyaya Sanhita, 2023 (the note says IPC references are read as BNS). Check: PMLA Schedule on India Code.
- `fsa-pmla-scheduled-offences-proceeds-of-crime`: the "threshold" table row for 2005 (Part A "a few grave offences", Part B at ₹30 lakh) is a summary. Check: PMLA as originally enacted and the 2009, 2012 amendment Acts.
- `fsa-scra-notified-areas-legality-of-derivatives`: figure `s16-notification`. That the SEBI notification of 3 October 2013 is still the operative Section 16 notification, and the 27 June 1969 / 1 March 2000 dates. Check: SEBI website, Legal > Notifications.
- `fsa-scra-notified-areas-legality-of-derivatives`: Section 18A later limbs: clause (c) by Finance Act, 2015 (web-confirmed, secondary) and clause (ba) for IFSCA-regulated contracts by Finance Act, 2023 (single secondary source). Check: SCRA Section 18A on India Code.
- `fsa-scra-definitions-securities-derivatives-spot-options`: figure `declared-securities`. Electronic gold receipts (24 December 2021) and zero coupon zero principal instruments (15 July 2022); any later declarations under Section 2(h)(iia). Check: Department of Economic Affairs gazette notifications.
- `fsa-scra-definitions-securities-derivatives-spot-options`: clause letters 2(d), 2(da), 2(ea), 2(bc) and the 2010 ULIP Explanation. Check: SCRA Section 2 on India Code.
- `fsa-scra-listing-delisting-appeals-mps`: figure `mpo-slabs`. Rule 19(2)(b) was recast by the Securities Contracts (Regulation) Amendment Rules, 2026 (G.S.R. 184(E), 13 March 2026). Secondary sources disagree on the slab table (reported: ₹1,000 crore and 8% for ₹50,000 crore to ₹1 lakh crore; ₹6,250 crore and 2.75% for ₹1 lakh crore to ₹5 lakh crore; ₹15,000 crore and 1% with a 2.5% floor above ₹5 lakh crore; glide paths of 5 to 10 years). The note states only the ₹1,600 crore / 25% slab and the 2.5% floor. Check the gazette text and add the full slab table.
- `fsa-scra-listing-delisting-appeals-mps`: figure `psu-mps`. Whether the public sector deadline of 1 August 2026 was extended again (no report found). Check: Department of Economic Affairs office memoranda; NSE/BSE circulars.
- `fsa-scra-listing-delisting-appeals-mps`: figure `mps-level`. Rule 19A at 25% and the 12-month restoration period unchanged. Check: SCRR, 1957 as amended.
- `fsa-scra-penalties-adjudication-s23-s23h`: figure `scra-penalty-max`. Amounts in Sections 23A to 23H and 23GA (Finance Act, 2018), and exact coverage of Section 23(1) and 23(2). Check: SCRA on India Code.
- `fsa-scra-recognition-bye-laws-control-of-exchanges`: figure `secc-norms`. Net worth ₹100 crore, 51% public, 5% / 15% caps. Check: SECC Regulations, 2018 as amended to date (SEBI website).
- `fsa-scra-recognition-bye-laws-control-of-exchanges`: Section 8 "two months" and Section 6 "five years" for books. Check: SCRA Sections 6, 8.
- All five SCRA notes: `smc-status` in the shared `pending_code()` section.

### Left out rather than guessed

- Name and term of the current IBBI Chairperson.
- Number of ARCs registered with RBI.
- DRAT appeal fee slabs.
- HFC notification details for SARFAESI.
- Other 2026 IBC amendments (group insolvency, cross-border, avoidance look-back, Section 33(1A)/(1B) restoration of CIRP) are not covered in any note.

## Overlaps

- `fsa-fema-authorised-persons-rbi-directions`, `fsa-fema-current-capital-account-lrs` and the other FEMA notes vs finance "FEMA framework and Master Directions" (Foreign Exchange & External Sector): these notes take the statute text (section by section); the authorised-persons note points to the finance note for how Master Directions are organised.
- `fsa-fema-penalties-enforcement-compounding` vs `fsa-fema-adjudication-appeals`: penalties note covers Sections 13 to 15, 36, 37, 37A; adjudication note covers Sections 16 to 19, 34, 35 and only cross-refers to Section 14.
- `fsa-fema-civil-character-contrast-fera` vs the two notes above: gives Sections 13(1C) and 14 in one bullet each as the exceptions to civil character; figures and procedure are in the penalties note.
- `fsa-fema-authorised-persons-rbi-directions` vs penalties note: Section 11(3) (RBI penalty on authorised persons) only here; Section 13 only there; the confusion pair draws the line.
- `fsa-competition-act-abuse-of-dominant-position` and `fsa-competition-act-anti-competitive-agreements` vs `fsa-competition-act-penalties-lesser-penalty`: the substantive notes state the 10% cap in one line and send the reader to the penalties note for global turnover, cartel proviso and leniency.
- `fsa-competition-act-cci-composition-inquiry` vs `fsa-competition-act-settlement-commitment-appeals`: inquiry note stops at the Section 27 order; NCLAT, deposit and Supreme Court are only in the appeals note. CCI v. SAIL appears in the inquiry note; the appeals note only lists Section 26(1) as not appealable.
- `fsa-competition-act-combinations-merger-control` vs penalties note: Section 43A appears in both in one line (gun-jumping); Section 44 only in the penalties note.
- Economics "Market Structures" units (perfect competition, monopolistic competition) are economic theory; no shared content.
- Finance done note `fin-regulator-mandate-boundaries`: no CCI or FEMA text repeated.
- fsa-rdb-act-drat-appeal-pre-deposit vs fsa-sarfaesi-s17-drt-s18-drat-pre-deposit: RDB note covers Section 20/21 appeal procedure, DRAT composition, the pre/post-2016 deposit; SARFAESI note covers Section 17, the Section 18 deposit base ("claimed or determined, whichever is less") and a comparison table; each cross-references the other.
- fsa-rdb-act-recovery-certificate-officer (Section 31B) vs fsa-sarfaesi-arcs-cersai (Section 26E): each states its own priority rule in one sentence and points to the other.
- fsa-sarfaesi-arcs-cersai vs done note fsa-factoring-act-cersai-treds: CERSAI's origin and SARFAESI Chapter IV/IV-A here; factoring registration left to the done note (one cross-reference).
- fsa-sarfaesi-s13-demand-notice-enforcement and fsa-sarfaesi-s31-exclusions-applicability vs done finance note fin-asset-classification-npa-divergence: NPA classification is only cross-referenced, not explained.
- fsa-ibc-liquidation-waterfall-s53 vs fsa-ibc-cirp-timelines-plan-s29a: waterfall order in the first; Section 30(2) floor only refers to it. No companies-act winding-up unit exists in the catalogue.
- fsa-ibc-moratorium-irp-rp-coc vs fsa-ibc-cirp-timelines-plan-s29a: vote thresholds table lives in the moratorium/CoC note; the timelines note uses only 66% vs 90% as its confusion pair.
- fsa-ibc-moratorium-irp-rp-coc mentions P. Mohanraj (Section 138 NI Act and moratorium); the NI Act s.138 note (another fork) may want to cross-reference.
- fsa-ibc-pre-pack-msme-ibbi vs fsa-ibc-cirp-initiation-threshold-applicants: both carry the ₹10 lakh pre-pack threshold figure (key ppirp-threshold in each; keys are per-note).
- fsa-rdb-act-drt-jurisdiction-threshold vs fsa-sarfaesi-s31-exclusions-applicability: ₹20 lakh appears in both for different rules (DRT floor vs NBFC loan floor); each note states which.
- `fsa-insurance-act-investments-loans-commission` vs insurance / "Investment of insurance funds": this note covers the statute (ss.27, 27E, 29, 30, 40 to 41) and gives only the headline floors; cross-references the insurance note for exposure limits and practice.
- `fsa-insurance-act-registration-capital-foreign-insurers` vs insurance / "Valuation and solvency requirements" and "Reinsurance": solvency margin (s.64VA) and reinsurance cessions are not covered here; only registration, capital and ownership.
- `fsa-insurance-act-surveyors-penalties-appeals` vs insurance / "Claims management": takes s.64UM, penalty sections and s.110 appeal; claim-handling timelines left to the insurance note. Section 103 and Section 41 penalties each appear in one line in two Insurance Act notes (table row here; substantive treatment in the registration and commission notes).
- `fsa-insurance-act-assignment-nomination-s38-s39` vs insurance / "Life insurance and annuities": statute-text angle only.
- IRDA Act notes among themselves: ss.3-12 (establishment note), s.14 (functions note), ss.15-17 and 20 (funds note), ss.18, 19, 23-27 (control note). Appointment and removal are only cross-referenced in the control note; Section 20 only in the funds note.
- `fsa-irda-act-duties-powers-functions-s14` vs done `fin-regulator-mandate-boundaries`: this note lists the s.14(2) clauses; no boundary discussion.
- `fsa-pfrda-act-scope-functions` vs pension-sector / "PFRDA Act 2013 — powers and functions": this note follows ss.12 and 14 to 19 clause by clause and cross-references the neighbour for practice.
- `fsa-pfrda-act-nps-intermediaries` vs pension-sector / "Central Recordkeeping Agency", "Pension Fund Managers", "NPS Trust", "Trustee Bank and Custodian", "NPS tiers and account types", "Withdrawal, exit and deferment rules": only what ss.20 to 27 say; no names, counts or exit-regulation percentages; one cross-reference sentence.
- `fsa-pfrda-act-appeals-funds-oversight` vs `fsa-pfrda-act-penalties-adjudication-offences`: SEPF crediting of penalties appears in both (fund side vs penalty side), one sentence each; appeals only in the first.
- PFRDA and IRDA composition notes compare each other in the confusion pair (3+3 vs 5+4); SAT as common appellate forum is mentioned in the Insurance Act, PFRDA and (done) SEBI Act notes.
- fsa-ifsca-act-composition-tenure-meetings vs ifsca-gift-city "IFSCA Act 2019 — establishment and composition": this note is the statute text of Sections 4 to 11 (table of the nine seats, tenure, removal grounds, voting); it says the GIFT City note covers the Authority's working structure.
- fsa-ifsca-act-functions-powers-first-schedule vs ifsca-gift-city "Unified powers over RBI…" and "IFSC framework and unified regulation": this note follows Sections 12, 13, 28 and the two Schedules; practice is left to the GIFT City notes, with a one-sentence cross-reference.
- fsa-ifsca-act-application-definitions-sez-linkage vs ifsca-gift-city "GIFT City ecosystem": only the Section 2 / SEZ Act Section 18 test and the Section 3 definitions; no ecosystem detail.
- Within the IFSCA group: Sections 21, 22, 31, 33 sit only in the Central Government powers note; Sections 14 to 20 only in the finance note; Sections 12, 13, 23, 28 only in the functions note (Section 23 is mentioned in one bullet in the Central Government note to contrast it with Government powers). Each cross-refers to the others.
- fsa-llp-act-conversion-into-llp vs companies-act subject: conversion of an LLP into a company (Section 366, Companies Act, 2013) is only pointed to.
- fsa-llp-act-winding-up-dissolution vs FSA IBC units ("CIRP initiation, default threshold…", "liquidation waterfall"): the note only states that an LLP is a corporate person and gives the Section 59 steps in one table row; thresholds and the waterfall are left to the IBC notes.
- Within the LLP group: Sections 26 to 31 (liability to outsiders) are only in the incorporation note; Sections 5 to 9, 22 to 25, 42 and the First Schedule only in the partners note; Section 6 is cross-referred from the winding-up note (Section 64(b)); Forms 8 and 11 only in the small LLP note.
- `fsa-ni-act-promissory-note-bill-cheque` and `fsa-ni-act-crossing-cheques-banker-protection` vs finance "Cheque Truncation System" (Payments, Fintech & Digital Finance): these notes give only the statutory hooks (Section 6 truncated cheque, Section 131 Explanation II); CTS operations are left to the finance note. No explicit cross-reference sentence was added because that note is not yet written.
- `fsa-pss-act-settlement-finality-netting-funds` and `fsa-pss-act-rbi-directions-oversight` vs finance "NPCI systems: UPI, IMPS, NEFT, RTGS": the PSS notes cover legal finality, netting and RBI's powers; they name RTGS once as the gross-settlement example and leave system features to the finance note.
- `fsa-ni-act-s138-cheque-dishonour-timelines` vs `fsa-ni-act-s143a-s148-interim-compensation-deposit`: the first covers Sections 138 to 147 and says the 2018 sections have their own note; the second covers only Sections 143A and 148 and refers back.
- `fsa-ni-act-s138-cheque-dishonour-timelines` vs `fsa-pss-act-offences-penalties-eft-dishonour`: Section 25 PSS Act mirrors Section 138; the PSS note states the Section 25 conditions and refers to the NI note for the complaint procedure; the NI note refers to the PSS note in one sentence.
- `fsa-ni-act-maturity-days-of-grace` vs `fsa-ni-act-promissory-note-bill-cheque`: days of grace appear as one table row in the comparison note; the rules of calculation are only in the maturity note.
- `fsa-ni-act-holder-hdc-negotiation` vs `fsa-ni-act-crossing-cheques-banker-protection`: payment in due course (Section 10) is defined in the crossing note only; "not negotiable" (Section 130) is treated there, not in the holder note.
- `fsa-pss-act-designated-authority-prb` vs `fsa-pss-act-rbi-directions-oversight` and `fsa-pss-act-authorisation-revocation-appeal`: the PRB note covers who exercises the powers; the other two cover the powers, each with a one-line pointer.
- done.csv: no existing note on the NI Act or PSS Act; `fin-regulator-mandate-boundaries` touches RBI's payments mandate only in passing.
- `fsa-pmla-reporting-entities-records-fiu-ind` vs `fin-international-bodies-iosco-bis-fatf` (done.csv): this note covers the statute, Rules and FIU-IND; FATF standing is left to the finance note with a one-line cross-reference.
- `fsa-pmla-offence-punishment-s3-s4` vs `fsa-pmla-scheduled-offences-proceeds-of-crime`: the first covers Sections 3, 4, 24, 70 and the effect of acquittal in the predicate offence; the second covers the Schedule and Section 2(1)(u) and points back for the acquittal rule.
- `fsa-pmla-provisional-attachment-adjudicating-authority` vs `fsa-pmla-arrest-bail-appellate-tribunal-s66`: attachment note stops at the Adjudicating Authority and confiscation; appeal time limits (Sections 26, 42) are only in the arrest/bail note.
- `fsa-scra-penalties-adjudication-s23-s23h` vs `fsa-sebi-act-chapter-via-penalties` and `fsa-sebi-act-sat-settlement-recovery-offences` (done.csv): SCRA sections only; settlement (23JA), recovery (23JB) and SAT are one line each with a pointer to the SEBI Act notes.
- `fsa-scra-listing-delisting-appeals-mps` vs `fsa-sebi-act-sat-settlement-recovery-offences` (done.csv): only the SCRA appeal routes (21A, 22A, 22F); SAT composition left to the SEBI Act note. Section 23E appears here in one bullet and in the penalties note's table.
- `fsa-scra-notified-areas-legality-of-derivatives` and `fsa-scra-definitions-securities-derivatives-spot-options` vs finance "Derivatives" units (Options basics and payoff, Forwards vs futures, etc., notes_catalogue.csv): statute text and legality only; economics left to finance. Between the two SCRA notes: definitions in one, Sections 13 to 18A in the other; Section 18 exemption for spot delivery is stated in the notified-areas note only.
- `fsa-scra-recognition-bye-laws-control-of-exchanges` vs `fsa-sebi-act-directions-interim-cis-registration` (done.csv): Section 12A SCRA directions get one table row; SEBI Act Sections 11, 11B not repeated.

## Least sure

- `fsa-fema-authorised-persons-rbi-directions`: the AD Category II/III scope lines and FFMC capital are from the 2016 Master Direction; RBI's 2023 draft overhaul may have been finalised after my cutoff.
- `fsa-competition-act-combinations-merger-control`: thresholds are due for two-yearly revision (2026) and several 2023-amendment details (open-offer carve-out, green channel basis, fees) rest on secondary recall.
- `fsa-competition-act-settlement-commitment-appeals`: regulation-level details (45-day windows, 15% discount, Section 48C cost cap, Section 53N extension to settlements) are recalled, not read from the text.
- fsa-ibc-cirp-timelines-plan-s29a (and the other IBC notes' 2026 figures): the IBC (Amendment) Act, 2026 was enacted after most reference material; commencement of individual provisions is disputed between sources, so the notes state pre-2026 law and flag the amendment in figures only.
- fsa-rdb-act-original-application-limitation: sub-section numbering within the heavily amended Section 19 and the fee slab are from memory of the bare Act and Rules.
- fsa-sarfaesi-arcs-cersai: RBI ARC framework numbers and NARCL guarantee status may have moved since mid-2026.
- `fsa-insurance-act-registration-capital-foreign-insurers`: the 2025 Act rewrote this area (FDI, s.6 capital, s.6A transfers, s.2C entities) and I could read only summaries, not the enacted text; the two share-transfer thresholds and whether the ₹100/200 crore minima survive verbatim are the main risks.
- `fsa-pfrda-act-nps-intermediaries`: the foreign-holding position is stated as statute (s.24 link to insurance) plus a 49% FDI-policy figure; with insurance now at 100% the effective pension cap is unclear and an amendment Bill is reported pending.
- `fsa-insurance-act-surveyors-penalties-appeals`: penalty table mixes pre-2025 amounts (ss.103 to 105B, from the 2015 text) with the confirmed new s.102 cap; section numbering of 105B to 105D and any 2025 changes to those amounts are unverified.
1. fsa-ifsca-act-functions-powers-first-schedule: I could confirm four regulators and fourteen Acts but only ten Act names; sub-section numbering of Sections 12 and 13 is from memory.
2. fsa-ifsca-act-central-government-powers-overriding: Sections 22 to 34 could not be read in full text; the supersession grounds follow the standard template of sister statutes and the period is deliberately omitted.
3. fsa-llp-act-winding-up-dissolution: the split between the LLP Act / 2012 Rules and the IBC for voluntary and insolvent winding up, and the Rule 37 strike-off periods, are from memory and were not re-checked online.
- `fsa-pss-act-designated-authority-prb`: depends on the 2025 Regulations and a September 2025 press release that I could only confirm from search snippets; nominees and procedural details may have changed after June 2026.
- `fsa-pss-act-offences-penalties-eft-dishonour`: Section 26 amounts are from the original Act; the exact effect of the Jan Vishwas Acts of 2023 and 2026 on Sections 26 to 31 was not confirmed from the Gazette text.
- `fsa-pss-act-authorisation-revocation-appeal`: the 51% public sector bank proviso, the ₹10,000 fee and the Section 7 sub-section numbering are from memory of the bare Act and Regulations.
- `fsa-scra-listing-delisting-appeals-mps`: Rule 19(2)(b) was rewritten in March 2026 and I could not see the gazette text; the public sector deadline after 1 August 2026 is unknown.
- `fsa-pmla-reporting-entities-records-fiu-ind`: the Rules are amended often (thresholds, due dates, beneficial-owner percentages, list of designated professions); values are from memory plus secondary web sources.
- `fsa-scra-notified-areas-legality-of-derivatives`: history of the Section 16 notifications and the later limbs of Section 18A rest on memory and one or two secondary sources.

## Not written

None. All 71 units returned by `units('financial-sector-acts')` have a note.
