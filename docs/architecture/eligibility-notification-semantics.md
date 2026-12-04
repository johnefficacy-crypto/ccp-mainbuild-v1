# Eligibility — notification semantics, locked decisions and test fixtures

Status: ground truth for ELIG-FIX-0 and ELIG-1 (locked 2026-12-02).
Owner: John (operator / product). The prompts reference this file at
`docs/architecture/eligibility-notification-semantics.md`.

Rule of use: where this file and a prompt differ, the prompt wins. Where this file and
an official notification PDF differ, the PDF wins. If you find such a difference, report it and do not
encode either version silently.

---

## 1. Locked decisions

| ID | Decision |
|---|---|
| D1 | Each education record stores marks obtained/max, or CGPA + scale + university formula. The engine computes the % per exam rule. A typed % is labelled `self_reported`. |
| D2 | CGPA conversion order: a verified university formula (with provenance) → the notification's equivalence table (stored on the cycle) → otherwise `conditional`, asking for the university's conversion certificate. |
| D3 | Truncate, never round. 59.99 fails 60. The UI shows the exact gap. |
| D4 | Each education record has a result status (declared / awaited + expected date). Each cycle has its own result-awaited policy and proof deadline. |
| D5 | Age is stored as the notification's DOB window, not as whole years. |
| D6 | Relaxations stack: category, PwBD by category (total years), ex-servicemen, experience / M.Phil / PhD, with caps and the "posts reserved for that category in this stream" condition. |
| D7 | Experience is typed: knockout / age-relaxing / desirable-only / waivable by a qualification. |
| D8 | SSC CGL gives an answer per post ("eligible for N of M posts"). Posts are exam streams with `metadata.unit='post'`. |
| D9 | Only document-backed rules may be verified (migration 257 gate). Verified rows carry verified_by, verified_at and source_document_id. |
| D10 | Every rule carries a plain-language explainer, the official clause with page locator, and a worked example. There is a %/CGPA calculator. |
| D11 | All unsourced verified rows (47 in production) move to draft through one reviewed data-fix migration (ELIG-FIX-0). This is the same exception class as REG-FIX-1. |
| ELIG-D12 (A') | 2026-12-03. Verdicts never go silent between notifications, and never project one. (1) With no current verified cycle (expected / open / active), the most recent verified **completed** cycle (by `notification_date`) governs, and every verdict names its basis: `current_notification` or `latest_notification`. Cancelled and closed cycles never govern. (2) No date is projected: from the date of birth, the DOB window and the relaxations that apply, the engine states **eligible-until** — the last age cut-off date on which the aspirant is still inside the upper bound — and, for an aspirant who is too young, **eligible-from**. The next cut-off date is not known and is never guessed. (3) Under `latest_notification`, a relaxation that depends on reserved posts is a fact about the last cycle, not a verdict input: needing it, or having been refused it for zero posts, is `conditional`, with the last cycle's count as the reason. (4) Rules that differ between the two latest verified cycles are flagged. |
| ELIG-D13 | 2026-12-04. **Single-operator verification for pack-imported content.** Explicit: every review function takes `p_review_mode` (`two_person` default, `single_operator`) and writes it to the audit row. Machine-gated: a rule may be single-operator verified only when it came from a committed pack import and the server found its evidence quote on the cited page of the PDF text the server itself extracted (`evidence_verified_at`; a later material edit clears it). Reversible: the route refuses `single_operator` unless `ELIG_SINGLE_OPERATOR_REVIEW` is on (default off), and with it off behaviour is exactly the two-person gate. Authorship is never faked: pack rows are authored by the operator who committed them. Migration 318; `app/exam_eligibility/packs/`. |
| ELIG-D14 | 2026-12-04. **No PDFs in the repository.** A pack cites `workbench/eligibility/sources/<exam_slug>/<year>.txt` (pages separated by form feed) and `<year>.manifest.json` (`pdf_sha256`, `page_count`). The PDF is supplied at import and must hash to the manifest. |
| ELIG-D15 | 2026-12-04. **The importer uploads and registers the PDF itself** as an `official_archive` document on the exam cycle; rules cite that document. Flow: stage (lint + hash + register) → server extraction → evidence check on server pages (`ready` / `failed`) → commit (one transaction, rules as drafts) → review. Format: `docs/architecture/eligibility-pack.schema.json`, `workbench/eligibility/packs/README.md`. |

Design locks:
- **Age is cycle-only.** Baseline `age_min`/`age_max` can no longer be verified, and the evaluator ignores them.
- The baseline table holds stable qualification facts only: level, discipline, certification,
  nationality, attempts, qualification_combination, min_percentage.
- Cycle rules may be cycle-wide (`stream_id` NULL) or per stream.
- For attempts, the most lenient applicable row wins. "Unlimited" is written as `value_text='unlimited'`.
- A standalone `min_percentage` is evaluated against the highest-level record only.
  Degree-gated rules must fold level + discipline + % into one record-correlated
  `qualification_combination`.
- One shared marks module serves both the exam-level and the recruitment engine.
- Canonical exam slugs (core 7): `upsc-cse`, `sebi-grade-a`, `pfrda-grade-a`, `ifsca-grade-a`,
  `rbi-grade-b`, `national-nabard-grade-a`, `national-ssc-combined-graduate-level-cgl`
  (id `3742f421-eae0-4a02-8fd1-ac3aa0589c9f`). `ssc-cgl-legacy-sandbox-do-not-use` (`22222222-…`) is a
  test fixture and must never be used.

## 2. Live production state (operator census, 2026-12-02)

- `exam_eligibility_rules`: 47 rows, all `verified`, all `source_document_id IS NULL`, and core rows have
  `verified_at IS NULL`. Per exam: upsc-cse 11, ibps-po 8, rbi-grade-b 7, sebi-grade-a 7, sbi-po 7,
  rrb-ntpc 7. There are no draft or archived rows.
- Known wrong live values: RBI SC/ST `age_max` 32 (should be 35); UPSC single `pwd` age row 42 picked
  ahead of category; no EWS attempts row; PwBD attempts resolve to 6 (should be 9); SEBI has only a
  graduation baseline, so every graduate shows "eligible".
- `exam_cycle_stream_eligibility`: 0 rows.
- `aspirant_education`: 4 rows (no CGPA-only rows, no results awaited).

## 3. Engine defects to fix (code on main @ 1d9d688)

| # | Where | Defect |
|---|---|---|
| A1 | `exam_eligibility/evaluator.py` `_load_user_profile` | Reads only `percentage`. CGPA is never read, so a CGPA-only aspirant is always `missing`. |
| A2 | `eligibility/engine.py` ~:559 | CGPA → `cgpa / basis × 100`. Wrong against the notification table (6.75 → 60%, i.e. `(CGPA − 0.75) × 10`). |
| A3 | evaluator | `is_completed=false` records are skipped, so there is no result-awaited handling. |
| A4 | evaluator | `aspirant_experience` is never loaded, so `experience_min_years` is always `missing`. |
| A5 | evaluator | Age compared as completed years `> max`. RBI says "must not have attained 30", so a 30-year-old passes — a false positive. |
| A6 | evaluator `_user_scopes` | PwBD scope replaces the category scope; there is no stacking. |
| A7 | evaluator | No "relaxation only where posts are reserved" handling. |
| A8 | `_eval_min_percentage` | Uses the best % across all records, so a Class 12 score satisfies a graduation rule. |
| A10 | `EducationSection.jsx` | Single free-text % + CGPA, with no scale, university, result status or marks. |
| A11 | model | SSC CGL age and qualification vary by post. |

## 4. Notification facts (latest cycle per exam)

### RBI Grade B 2026 — Advt RBISB/DA/01/2026-27 (29 Apr 2026)
- Eligibility is reckoned as on 01 Apr 2026: DOB 02 Apr 1996 – 01 Apr 2005 (attained 21, not attained 30).
- Relaxations: SC/ST +5 and OBC +3, only where posts are reserved for the category. PwBD 10 (Gen/EWS) / 13 (OBC) / 15 (SC/ST). Ex-servicemen +5.
- M.Phil / PhD raise the upper limit to 32 / 34.
- Officer experience: completed years, at most 3, with an overall ceiling of 33. DEPR/DSIM: research or teaching experience, at most 3 years.
- Note-I: relaxations are cumulative only for SC/ST/OBC candidates who are also ex-servicemen or PwBD.
- Attempts: Gen/EWS 6.
- Qualifications. General: graduation 60% or PG 55% (50% / pass marks for SC/ST/PwBD). DEPR: Master's 55%. DSIM: Master's 55% or a four-year Bachelor's 60%.
- CGPA table (10-point): 6.75 = 60, 6.25 = 55, 5.75 = 50.
- No result-awaited clause.
- Vacancies (UR / EWS / OBC / SC / ST): General 16 / 4 / 9 / 7 / 4, PwBD categories C and D; DEPR 4 / 1 / 1 / 3 / 1, no PwBD; DSIM 4 / 1 / 4 / 1 / 0, PwBD category A.

### RBI Grade B (DR) PY 2025 — Advt RBISB/DA/03/2025-26 dated 10 Sep 2025 (superseded by the 2026 notification above)
- Age and qualification are both reckoned on 01 Sep 2025. The candidate must have attained 21 and must not have attained 30, i.e. DOB 02 Sep 1995 – 01 Sep 2004.
- M.Phil / PhD raise the upper limit to 32 / 34 (General). DEPR/DSIM get +2 / +4 instead, not cumulative with other relaxations.
- Officer experience in SCBs / PSU insurers / AIFIs / RBI adds completed years, capped at 3, with an overall ceiling of 33. Probation does not count.
- Relaxations are cumulative only for SC/ST/OBC candidates who are also PwBD or ex-servicemen.
- Attempts: Gen/EWS candidates are barred after appearing in Phase I six times. SC/ST/OBC/PwBD are exempt where posts are reserved.
- General: graduation 60% (50% SC/ST/PwBD) or PG 55% (pass marks for SC/ST/PwBD), aggregate of all semesters/years. Graduation must be ≥ 3 years after XII; PG ≥ 2 years.
- No 10th/12th % requirement in 2025. Aggregator sites that still list one are stale.
- CGPA: the university's own conversion first; else 10-point table 6.75=60, 6.25=55, 5.75=50. Other scales are normalised to 10 first.
- No result-awaited clause: the qualification must be held on 01 Sep 2025.

### SEBI Grade A (AM) 2025 — notification 30 Oct 2025
- Age must not have exceeded 30 on 30 Sep 2025 (born on/after 01 Oct 1995).
- Relaxations: SC/ST +5 and OBC-NCL +3, only where posts are reserved; PwBD 10/13/15; ESM 5; cumulative for SC/ST/OBC who are PwBD/ESM.
- General stream: any ONE of Master's / 2-yr PG Diploma (AIU-equivalent) in any discipline, LLB, BE, CA, CFA, CS, CMA. No % requirement.
- Final-year candidates may sit Phases I & II; proof is required for Phase III. Date of passing = marksheet / provisional certificate date.
- A candidate may apply for at most 2 streams.
- Legal/Engineering experience is desirable only (up to 3.75 interview marks, reckoned on 28 Nov 2025) and never a knockout.

### PFRDA Grade A (AM) 2025 — Advt 01/2025
- Age and qualification reckoned on 31 Jul 2025. Age must not have exceeded 30 (born on/after 01 Aug 1995).
- Relaxations: SC/ST +5 and OBC-NCL +3, only where posts are reserved; PwBD 10/13/15; ESM 5. No EWS relaxation. A category with no reserved vacancy gets no relaxation.
- Qualifications by stream:
  - General: Master's any discipline / LLB / BE / ACA-FCA / ACS-FCS / ACMA-FCMA / CFA.
  - Finance & Accounts: graduation + CA / CS / CMA / CFA.
  - IT: BE (listed branches) / MCA / graduate + 2-yr PG in IT.
  - Research: Master's in Stats / Econ / Commerce / MBA-Finance / Econometrics.
  - Actuary: graduation + all 7 IAI Core Principles.
  - Legal: LLB.
  - Rajbhasha: listed Master's with Hindi/English at UG.
- No % requirement in any stream.
- Result-awaited candidates may appear in Phases I–III. The offer is conditional on proof within the time granted, with no extension.
- A candidate may apply for at most 2 streams.

### NABARD Grade A 2025 — notification 08 Nov 2025 (official PDF still to be verified)
- General: bachelor's 60% (55% SC/ST/PwBD) OR PG/MBA/PGDM 55% (50%) OR CA/CS/ICWA OR PhD.
- CA/CS streams require membership on or before 01 Nov 2025.
- The % relaxation is stream-specific.
- CGPA table: 6.75/6.25/5.75/5.25 → 60/55/50/45.

### IFSCA Grade A 2025 — blocked on the official PDF.

### UPSC CSE 2026 — notification 04 Feb 2026
- Age 21–32 as on 01 Aug 2026 (born 02 Aug 1994 – 01 Aug 2005).
- Attempts: Gen/EWS 6, OBC 9, SC/ST unlimited, PwBD 9 (Gen/EWS/OBC).
- Final-year candidates may apply, but proof is due with the Mains application.
- Category-wise PwBD upper age limits must be taken from the official PDF.

### SSC CGL 2025 — notification 09 Jun 2025
- Age as on 01 Aug 2025, post-wise (18–27 / 20–30 / 18–30 / up to 32).
- Relaxations: OBC 3, SC/ST 5, PwBD 10/13/15. ESM: 3 years after deducting military service.
- Final-year candidates may apply but must hold the essential qualification by 01 Aug 2025.
- JSO: 60% in Class 12 Maths OR Statistics in graduation.

### SIDBI Grade A & B — Advt No. 8/Grade 'A' and 'B'/2026-27 dated 21 Nov 2026 (reference case; not core 7)
- Age reckoned on 21 Nov 2026; qualification and experience reckoned on 11 Dec 2026.
- Grade A: 21–30 (DOB 21 Nov 1996 – 21 Nov 2005 inclusive). Grade B: 25–33.
- Relaxations: SC/ST 5, OBC-NCL 3, PwBD 10/13/15, ESM 5, 1984-riot affected 5, SIDBI staff +5.
- Grade A General qualification: graduation in Commerce/Econ/Maths/Stats/BBA/Engg 60% (50%) OR CS/CMA/CFA OR CA OR 2-yr full-time MBA/PGDM.
- Grade A General experience: 2 years post-qualification as an officer in lending/credit/risk/treasury/audit/VC-PE-debt at AIFIs/SCBs/RBI-regulated NBFCs-FinTechs-MFIs, or 3 years as clerical staff. Waived for CA and 2-yr full-time MBA/PGDM. Experience only in retail lending (personal/education/vehicle/housing loans) does not count.
- % = aggregate of all semesters, entered to 2 decimals, fractions ignored (59.99 < 60).
- CGPA: the university's rule first; else 6.75=60, 6.25=55, 5.75=50, 5.25=45.
- Result-awaited candidates are NOT eligible, except final-year MBA/PGDM for Grade A General.
- One post per candidate.

### CGPA formulas (illustrative — each needs the university's own document before it can be verified)
Mumbai University (CGPA × 7.1) + 11; VTU / Mysore / DU (CGPA − 0.75) × 10; Anna University CGPA × 10;
CBSE CGPA × 9.5. Calculators disagree on some universities (e.g. SPPU).

## 5. Test fixture catalogue (ELIG-1)

Fixtures test **semantics**. Every fixture name ends `_synthetic` unless every value comes from §4. Fixtures are test data only and are never seeded into any database.

| Fixture | Setup | Expected |
|---|---|---|
| rbi_age_boundary | cut-off 2025-09-01; dob_window 1995-09-02 … 2004-09-01; General | DOB 1995-09-01 → not_eligible; DOB 1995-09-02 → eligible |
| rbi_experience_relaxation | as above; age_relaxation experience max_years 3, ceiling_age 33, types [lending_credit] officer at scb | General DOB 1992-10-01 with 5 yrs officer exp → eligible (relaxed by 3, under 33); DOB 1991-06-01 with 5 yrs → not_eligible (ceiling 33) |
| pfrda_obc_unreserved_synthetic | cut-off 2025-07-31; window 1995-08-01 … 2004-07-31; stream research reserved_posts {ur:0,ews:0,obc:1,sc:0,st:0,pwbd:0}; stream it reserved_posts {ur:1,obc:0,…} | OBC DOB 1993-05-01 → eligible in research, not_eligible in it; the reason in `it` names the missing OBC reservation |
| pwbd_obc_total | category obc 3, pwbd obc 13 (requires_reserved_posts false) | PwBD-OBC max relaxation = 13, not 16 |
| sc_esm_cumulative | category sc 5 (no reservation needed), ESM 5 cumulative_with_category true | SC ESM relaxation = 10 |
| sebi_result_awaited | result_awaited_policy {allowed:true, proof_by:"before_phase_3"}; PG record result_status awaited | conditional; the reason contains "before Phase III" |
| rbi_result_awaited | result_awaited_policy {allowed:false}; qualification_as_on 2025-09-01; graduation awaited | not_eligible; the reason names 01 Sep 2025 |
| sidbi_split_cutoffs_synthetic | dob_window age_as_on 2026-11-21; qualification_as_on 2026-12-11; age_relaxation ceiling_age 33 | DOB 1993-11-22 passes the ceiling (32 on 21 Nov 2026); a result declared 2026-12-10 counts, one declared 2026-12-12 does not |
| sidbi_ca_waiver | experience_requirement knockout 2 yrs, waived_by [{certification:"ca"}]; aspirant CA, 0 experience | requirement satisfied (waived) |
| sidbi_retail_lending_excluded | same requirement, no waiver; aspirant 3 yrs officer, type retail_lending_only, excluded_types [retail_lending_only] | not_eligible on experience |
| sebi_desirable_experience | experience_requirement desirable 2 yrs advocate_practice; aspirant has 2 yrs | verdict unaffected; listed in `advantages` |
| upsc_attempts_lenient | attempts rows general 6, ews 6, obc 9, sc unlimited, st unlimited, pwd 9 | SC with 12 attempts used → pass; PwBD-General with 7 → pass; General with 6 → fail |
| standalone_pct_highest_record | baseline standalone min_percentage 60; records 12th 80% + graduation 55% | fail (only graduation counts) |
| ssc_two_posts_synthetic | cut-off 2025-08-01; post A window 1998-08-02 … 2007-08-01; post B window 1993-08-02 … 2007-08-01; both unit=post | General DOB 1995-01-01 → eligible for 1 of 2 posts |
| marks_truncation | marks 5999.5/10000 | pct 59.99 (truncated), fails 60, gap 0.01 |
| cgpa_equivalence_hit | CGPA 6.80/10, no formula, policy table has 60→6.75 | pass for 60 via the table |
| cgpa_equivalence_miss | CGPA 7.0/10, required 65, table lacks 65 | missing, needs university_conversion_certificate |
| cgpa_scale_normalise | CGPA 2.70/4, table 60→6.75 | normalised 6.75 → pass for 60 |
| university_formula_mumbai_synthetic | verified formula multiplier 7.1 offset 11 scale 10; CGPA 6.9 | pct exactly 59.99 (6.9 × 7.1 + 11), so it fails 60 |
| float_trap_marks | marks 29/50, required 58 | pct exactly 58.00 → pass. Float maths gives 57.999…, which truncates to 57.99 and wrongly fails, so all marks maths must use Decimal (Python) and an exact integer-cents method (JS) |
| float_trap_formula_synthetic | formula multiplier 7.1 offset 11; CGPA 5.1 | pct exactly 47.21 (float truncation wrongly gives 47.20) |
| self_reported_flag | grading_system percentage 62 | passes 60, source self_reported |

ELIG-2 (ELIG-D12 A'). Values are from §4, RBI Grade B 2026, unless marked. Tests:
`tests/exam_eligibility/test_elig_2_fixtures.py`.

| Fixture | Setup | Expected |
|---|---|---|
| rbi2026_fallback_completed_cycle | RBI Grade B 2026 is the exam's only verified cycle and its status is `completed`; General, DOB 1999-03-15 | basis `latest_notification` and `basis_cycle` = that cycle on the summary item, every stream verdict and the public rules route; the "Likely" wording data is present; still one cycle-rules read |
| rbi2026_st_dsim_zero_posts | same completed cycle; ST, DOB 1992-06-01; DSIM reserved_posts st 0 | DSIM → `conditional` (never `not_eligible`), reason "Depends on the next notification's reserved posts. In RBI Grade B 2026, DSIM had 0 ST posts." General (4 ST posts) is `conditional` too. With the cycle `open`, DSIM is `not_eligible` and General `eligible`, as before |
| eligible_until_obc | window 1996-04-02 … 2005-04-01 as on 2026-04-01; OBC +3; DOB 1999-03-15 | eligible_until 2032-03-14 |
| eligible_until_general | same window; General; DOB 1999-03-15 | eligible_until 2029-03-14 |
| eligible_from_young | same window; DOB 2006-01-10 | not_eligible today; eligible_from 2027-01-10 |
| leap_day_dob | same window; DOB 2000-02-29 | eligible_until 2030-02-27; with a +2 relaxation (synthetic) 2032-02-28; DOB 2008-02-29 → eligible_from 2029-02-28 |
| changed_rule_flag | 2025 (completed) then 2026 (open), both verified; the DOB window moved, OBC went 3 → 5 (synthetic), SC relaxation added, an EWS relaxation dropped (synthetic) | public route: `changed_since_previous` true with `previous_value` on the window and OBC rows, true with `previous_value` null on SC, false on ST; each stream's explanations end "Changed since RBI Grade B 2025: age relaxation (EWS) (removed), age relaxation (OBC), age relaxation (SC), age window" |

Eligible-until arithmetic. When the relaxed `born_on_or_after` equals the age cut-off minus N years
plus one day, `eligible_until = DOB + N years − 1 day` (the day before the aspirant turns N);
otherwise `eligible_until = age_as_on + (DOB − relaxed born_on_or_after)` in days. `eligible_from`
mirrors it on `born_on_or_before`: `DOB + M years` when that bound is the cut-off minus M years.
A relaxation's `ceiling_age` caps it (never later than the day before the aspirant attains the
ceiling). A 29 Feb date of birth has its anniversary on 28 Feb in a non-leap year, so the date can
be one day earlier than the window arithmetic alone would allow — never later. With no date of
birth or no `age_as_on`, both are null. Too old already: `eligible_until` is null.

The shared calculator fixture (≥15 cases) must contain at least the five marks/cgpa rows above.
