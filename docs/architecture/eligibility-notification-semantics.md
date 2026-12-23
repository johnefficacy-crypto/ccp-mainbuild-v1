# Eligibility — notification semantics, locked decisions and test fixtures

Status: ground truth for ELIG-FIX-0 and ELIG-1 (locked 2026-12-02); D16–D29 and the §4 refresh from the seven ELIG-PACK-1 reports added by ELIG-SCHEMA-2 (2026-12-05).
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
| ELIG-D13a | 2026-12-05. **Single-operator verification for exam cycles (CYC-SINGLE-1).** D13 extended to `review_exam_cycle`: the cycle's own author may promote `reviewed → verified` with `p_review_mode='single_operator'` when (a) `ELIG_SINGLE_OPERATOR_REVIEW` is on (checked by the API; 403 otherwise), (b) the call comes from the service role (the RPC checks the JWT role claim as well as the EXECUTE grant), (c) the reason is at least 20 characters, and (d) the cycle's stored `source_url` is https on the official-domain allowlist for the exam's conducting organization. The allowlist lives only in `app/exam_intelligence/official_domains.py`, so the application checks the domain and the RPC is the backstop for https. A committed pack import covering the cycle still qualifies on its own (318). The audit row records `review_mode` and, for single-operator, `single_operator_basis` (`official_source_url` or `pack_import`) and the `source_url`. Two-person mode is unchanged. Surfaces: `cycles_bulk_import.py --mode verify[-dry-run] --single-operator` (the dry-run lists which cycles qualify and why the others do not) and the Setup panel's "Verify (single-operator)" action on a reviewed cycle. Migration 325. |
| ELIG-D14 | 2026-12-04. **No PDFs in the repository.** A pack cites `workbench/eligibility/sources/<exam_slug>/<year>.txt` (pages separated by form feed) and `<year>.manifest.json` (`pdf_sha256`, `page_count`). The PDF is supplied at import and must hash to the manifest. |
| ELIG-D15 | 2026-12-04. **The importer uploads and registers the PDF itself** as an `official_archive` document on the exam cycle; rules cite that document. Flow: stage (lint + hash + register) → server extraction → evidence check on server pages (`ready` / `failed`) → commit (one transaction, rules as drafts) → review. Format: `docs/architecture/eligibility-pack.schema.json`, `workbench/eligibility/packs/README.md`. |

| ELIG-D16 | 2026-12-05 (ELIG-SCHEMA-2). **marital_status** `{required:"unmarried", applies_to_genders?, until?: training_completion\|appointment, accepts?: [widowed, divorced, separated]}`. Reads `profiles.marital_status`; not entered → `conditional`. A rule limited to genders does not apply to others; gender not entered → `conditional`. |
| ELIG-D17 | **subject_requirement** `{level: class_12\|graduation, all_of, any_of?, min_percentage_in_subjects?}`; subjects from the controlled vocabulary next to `EXPERIENCE_TYPES`. Reads `aspirant_education.subjects` on the record of that level; not entered → `conditional` (`subjects`); subject marks are not stored, so `min_percentage_in_subjects` is `conditional` (`subject_marks`) once the subjects match. |
| ELIG-D18 | **physical_standard** `{stage: PST\|PET\|medical, rows: [{gender, categories?, regions?, min_height_cm, min_chest_cm?, chest_expansion_cm?, min_weight_kg?}], relaxations_text?}` and **medical_standard** `{stage, categories: [{code, label, vision_text?}]}`. Never decide eligibility. Below the matching row: verdict unchanged plus a blocking warning "Below the published physical standard (min_height_cm …)". Nothing entered: advisory "Measured at PST: …". Measurements live in `aspirant_physical` (height, chest, expanded chest, weight — nothing else about health). `aspirant_physical` and `aspirant_languages` have RLS on and no client access at all (SEC-FIX-1); FastAPI reads and writes them on the service role. |
| ELIG-D19 | **domicile** `{mode: required\|vacancy_by_domicile, states?, proof?}`. `required`: domicile must be in `states`; not entered → `conditional`. `vacancy_by_domicile`: never a knockout; "You compete for <state> vacancies: N posts" from the `reserved_posts` row whose optional `region` is the aspirant's state. Domicile falls back to `aspirant_location.state` when `profiles.domicile_state` is empty. |
| ELIG-D20 | **category_scheme** `{scheme: central\|state, state_code?, categories, non_domicile_category: general\|open}`, one per cycle, cycle-wide only. No row = central (today's behaviour, unchanged). Under a state scheme the aspirant's category is `aspirant_reservations.state_category` (migration 324, ELIG-UI-AUDIT-FIX-1); a non-domicile is evaluated as `non_domicile_category`; category codes on `age_relaxation` / `reserved_posts` / `physical_standard` rows must be in the scheme (admin and linter). Resolved before age relaxation and reserved posts. State category or domicile not entered → the relaxation is `conditional`. The verdict and the requirements page resolve it through one helper, `schema2.scheme_view` (ELIG-FIX-4). |
| ELIG-D21 | **language_requirement** `{language, mode: read_write_speak\|studied_as_subject, level?}`. Reads `aspirant_languages`; not entered → `conditional`. |
| ELIG-D22 | **nationality_set** `{allowed: [indian_citizen, nepal, bhutan, tibetan_refugee_pre_1962, pio_migrated]}`. Reads `profiles.nationality_status` (legacy `nationality` = "Indian" counts as `indian_citizen`); not entered → `conditional`. A non-citizen status that is allowed passes with a certificate-of-eligibility advisory. |
| ELIG-D23 | **pwbd_suitability** `{suitable: [a–e or sub-codes B, LV, D, HH, OA, OL, OAL, BL, CP, LC, DW, AAV, ASD(M), SLD, MI, MD]}`. Reads `aspirant_reservations.pwbd_disability_type` (migration 324), normalised to a code ("one leg" → OL, "low vision" → LV); a sub-code also matches its category letter. Not entered → the PwBD relaxation is `conditional`; not suitable → it is not granted. |
| ELIG-D24 | **Ex-servicemen detail.** `aspirant_reservations.esm_service_years` and `esm_release_mode` (completed_term, own_request, medical, invalidment, other). The ESM `age_relaxation` gains optional `min_service_years` and `release_modes`. Detail not entered → the relaxation is `conditional`, never granted. |
| ELIG-D25 | **Mutually exclusive streams.** `application_limit.exclusive_groups: [[stream_key, …], …]` → "Apply for only one of: …". Never a knockout. |
| ELIG-D26 | **Per-stream relaxation cancel.** A stream row `age_relaxation_policy {none: true, clause?}` drops every cycle-wide `age_relaxation` for that stream; the stream's own relaxations still apply. Per stream only. (NABARD can later replace its duplicated per-stream relaxations with cycle-wide rows plus this cancel; the pack is not changed here.) |
| ELIG-D27 | **Course duration.** `aspirant_education.duration_years`; `qualification_combination` leaves gain `min_duration_years`. Not entered → `missing` for that leaf. |
| ELIG-D28 | **Cross-record qualification.** An AND node with `cross_record: true` may satisfy each leaf from a different education record (e.g. Master's in Mathematics + PG Diploma in Statistics). Without the flag, AND stays record-correlated. |
| ELIG-D29 | **Non-10 CGPA scales.** `marks_policy.normalise_to_10: true` normalises the CGPA to 10 and truncates it to two decimals (D3) before the equivalence table. Without the flag the exact normalised value is used (today's behaviour). |

ELIG-SCHEMA-2 is out of scope for: AIU/DEB recognition, curriculum share, certificate dates, service-membership bars and discretionary equivalence. Gender per stream (`gender` on a stream row) and "10th + ITI OR NAC" (`qualification_combination` OR node) need no new shape; both are covered by fixtures only.

Design locks:
- **OBC creamy layer is General** (ELIG-TEST-1 F1, 2026-12-06). An aspirant with category OBC and
  `aspirant_reservations.sub_category = 'creamy_layer'` is evaluated as General under the central
  scheme: no OBC age relaxation, marks row, attempts row or posts, and the PwBD total is the General
  one. The requirements page still shows the entered category, lists the OBC relaxation as not
  applied ("creamy layer"), and its per-category cases still show the OBC (non-creamy) requirement.
  OBC with no sub-category entered keeps today's behaviour (OBC). A state category scheme (D20) is
  unaffected.
- **Gender-keyed relaxations and unverifiable relaxations** (ELIG-FIX-3, 2026-12-07; migration 330).
  `age_relaxation` takes `kind: "gender"` with `genders` (`female` / `male` / `transgender`, required for
  that kind): applied when `profiles.gender` matches, refused (shown as not applied) when it does not.
  `genders` on a `kind: "other"` row (widows, divorced women) only narrows who it can reach; the row
  stays unchecked. Marks relaxations for third gender candidates use the qualification scope
  `transgender`, picked after `women` and before `all`. A relaxation the profile cannot settle (an
  `other` row, or a gender row with no gender entered) never yields `not_eligible` when the relaxed
  limit would pass: the age component is `conditional`, with one basis line per relaxation that alone
  reaches the DOB ("Within the age limit only with the … relaxation (+N years) (clause): …"). Such a
  pending row stacks on the category (and PwBD) relaxation only, never on ex-servicemen or another
  relaxation, so a shared cap (CAPF: Government service at most 5 years) is not over-granted. When the
  verdict does not depend on it, eligible / not_eligible are unchanged. Not yet: lowest-marks-wins
  across scopes (an EWS third gender candidate gets the `ews` row), and `profiles.govt_employee` is not
  read by any rule.
- **Stacking of non-category relaxations** (ELIG-AUDIT-1, 2026-12-08; pack data only). An `other` row is
  `cumulative_with_category: true` when the notice prints its ceiling per category and the category
  relaxation plus the row's years reproduces each printed figure (SSC "3 years / SC/ST 8 years", "Up to
  40 / SC/ST 45"; IBPS/SBI widows 35 / 38 / 40; SSC GD 1984 riots 5 / 8 / 10). It stays `false` where the
  notice is silent or forbids stacking (UPSC Note-I lists only ESM and PwBD; RBI Grade B, NABARD). One row
  per relaxation: the engine ignores `category` and `ceiling_age` on `other` rows, so a per-category
  `other` row is pending for every category and must not be authored. A ceiling ("up to 35") is authored
  as years over each stream's limit, per stream where the limits differ (SSC MTS). Not modelled
  (over-grant, `conditional` only): OBC adds 3 where the notice gives one figure to everyone but SC/ST
  (SSC JE says so outright), and a pending row stacks on the PwBD total where the notice allows the
  category relaxation with only one other (IBPS Note (i)) or none (RBI Assistant, SBI Clerk).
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
- Age and qualification are reckoned on 01 Apr 2026: DOB 02 Apr 1996 – 01 Apr 2005 (attained 21, not attained 30).
- Relaxations: SC/ST +5 and OBC +3, only where posts are reserved for the category. PwBD 10 (Gen/EWS) / 13 (OBC) / 15 (SC/ST), subject to reservation of vacancies under the post. Ex-servicemen +5. Retrenched bank/government employees +5.
- M.Phil / PhD raise the upper limit to 32 / 34 (+2 / +4, not cumulative).
- Officer experience (SCB / PSU insurer / AIFI / RBI): completed years, at most 3, with an overall ceiling of 33. DEPR/DSIM: research or teaching experience, at most 3 years.
- Note-I: relaxations are cumulative only for SC/ST/OBC candidates who are also ex-servicemen or PwBD.
- Attempts: Gen/EWS 6 (Phase I). SC/ST/OBC/PwBD are exempt only in a cadre with posts reserved for them; otherwise 6 (DEPR PwBD, DSIM ST).
- Qualifications. General: graduation 60% or PG 55% (graduation 50% / PG pass marks for SC/ST/PwBD where posts are reserved). DEPR: Master's in Economics/Finance 55% (50% SC/ST). DSIM: Master's in Statistics / Mathematics / Quantitative Economics / Econometrics / Informatics / Data Science / AI / ML / Big Data Analytics 55% (50% SC/PwBD), or a four-year Bachelor's 60%.
- % = aggregate of all semesters; the university's own conversion first; else CGPA table (10-point): 6.75 = 60, 6.25 = 55, 5.75 = 50.
- No result-awaited clause: the qualification must be held on 01 Apr 2026.
- Candidates can apply for either DEPR or DSIM, not both.
- Vacancies (UR / EWS / OBC / SC / ST / PwBD): General 16 / 4 / 9 / 7 / 4 / 2 (categories C and D); DEPR 4 / 1 / 1 / 3 / 1 / 0; DSIM 4 / 1 / 4 / 1 / 0 / 1 (category A).
- Not modelled (pack report): nationality (Nepal/Bhutan/Tibetan/PIO); DEPR-xor-DSIM; RBI staff relaxation (years in internal circular); ESM service length/release mode; officer-experience employer and role level; course duration (UG ≥ 3 yrs, PG ≥ 2 yrs); DEPR "principal constituent" and MA/MSc degree type; DSIM four-year Bachelor's; DSIM "related branches"; DEPR/DSIM desirable qualifications; PwBD sub-categories; university recognition.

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
- Age must not have exceeded 30 on 30 Sep 2025 (born on/after 01 Oct 1995). No minimum age is stated.
- Relaxations: SC/ST +5 and OBC-NCL +3, only where posts are reserved. PwBD 10 unconditionally; 13 (OBC) / 15 (SC/ST) only where the stream has posts for that category. ESM 5; cumulative for SC/ST/OBC who are PwBD/ESM.
- Qualifications by stream (no % requirement in any stream):
  - General: any ONE of Master's / 2-yr PG Diploma (AIU-equivalent) in any discipline, LLB, BE, CA, CFA, CS, Cost Accountant.
  - Legal: LLB.
  - IT: BE in any branch, or a Bachelor's with a 2-yr PG qualification in CS / computer applications / IT.
  - Research: Master's / 2-yr PG Diploma in Economics / Commerce / Business Administration / Econometrics / Business Analytics / Finance / Quantitative Techniques / Statistics / Informatics / Data Science / AI / ML / Big Data Analytics; or Master's in Mathematics + 1-yr PG Diploma in Statistics.
  - Official Language: Master's in Hindi / Hindi Translation (English at Bachelor's), or in Sanskrit / English / Economics / Commerce (Hindi at Bachelor's), or in both English and Hindi.
  - Engineering (Electrical) / (Civil): Bachelor's in Electrical / Civil Engineering.
- Final-year candidates may sit Phases I & II; proof is required for Phase III. Date of passing = marksheet / provisional certificate date.
- A candidate may apply for at most 2 streams.
- Legal desirable experience: 2 years post-qualification, reckoned on 28 Nov 2025 (up to 3.75 interview marks); never a knockout.
- No attempts clause.
- Vacancies (UR / EWS / OBC / SC / ST / PwBD): General 23 / 5 / 14 / 10 / 4 / 3; Legal 9 / 2 / 3 / 5 / 1 / 1; IT 9 / 2 / 5 / 4 / 2 / 4; Research 2 / 0 / 1 / 1 / 0 / 1; Official Language 2 / 0 / 0 / 0 / 1 / 1; Electrical 1 / 0 / 0 / 0 / 1 / 1; Civil 2 / 1 / 0 / 0 / 0 / 1.
- Not modelled (pack report): nationality; PG Diploma duration and AIU equivalence; Research Maths + 1-yr PG Diploma route; Official Language Bachelor's-subject condition; Engineering desirable experience; ESM service length/release mode; no minimum age; date of passing (no qualification cut-off stated); no attempts clause; PwBD sub-categories.

### PFRDA Grade A (AM) 2026 — Advt 03/2026 (03 Sep 2026)
- Age and qualification reckoned on 31 Jul 2026. Age must not have exceeded 30 (born on/after 01 Aug 1996). No minimum age is stated.
- Relaxations: SC/ST +5 and OBC-NCL +3, only where posts are reserved. PwBD 10 unconditionally; 13 (OBC) / 15 (SC/ST) only where the stream has posts for that category. ESM 5; cumulative for SC/ST/OBC who are PwBD/ESM. No EWS relaxation.
- Qualifications by stream (four streams; no % requirement):
  - General: Master's / 2-yr PG Diploma (AIU-equivalent) in any discipline / LLB / BE / ACA-FCA / ACS-FCS / ACMA-FCMA / CFA.
  - Research: Master's / 2-yr PG Diploma in Economics (incl. listed variants) / Commerce / Business Administration / Econometrics / Business Analytics / Finance (incl. listed variants) / Quantitative Techniques / Statistics / Informatics / Data Science / AI / ML / Big Data Analytics; or Master's in Mathematics + 1-yr PG Diploma in Statistics.
  - Actuary: graduation + pass or exemption in all 7 IAI Core Principles subjects.
  - Official Language (Rajbhasha): Master's in Hindi / Hindi Translation (English at Bachelor's), or in Sanskrit / English / Economics / Commerce (Hindi at Bachelor's), or in both English and Hindi.
- Result-awaited candidates may apply. The offer to join is conditional on proof within the time granted.
- A candidate may apply for at most 2 streams.
- No attempts clause.
- Vacancies (UR / EWS / OBC / SC / ST / PwBD): General 9 / 3 / 7 / 4 / 2 / 2; Research 1 / 0 / 0 / 1 / 0 / 0; Actuary 2 / 0 / 0 / 0 / 0 / 0; Official Language 0 / 0 / 1 / 0 / 0 / 0.
- Not modelled (pack report): nationality; Actuary qualification (whole stream has no qualification rule, so no Actuary verdict); PG Diploma duration and AIU equivalence; Research Maths + 1-yr PG Diploma route; Official Language Bachelor's-subject condition; ESM service length/release mode; no minimum age; no attempts / % clause; PwBD disability definition; university recognition.

### NABARD Grade A 2025 — Advt 05/Grade A/2025-26 (applications 08–30 Nov 2025)
- Age and qualification reckoned on 01 Nov 2025. RDBS / Legal: 21–30 (DOB 02 Nov 1995 – 01 Nov 2004). Protocol & Security: 25–40 (DOB 02 Nov 1985 – 01 Nov 2000), no age relaxation of any kind.
- Relaxations (RDBS / Legal only): SC/ST +5 only where posts are reserved; OBC +3; PwBD 10 (Gen/EWS) / 13 (OBC) / 15 (SC/ST); ESM 5; children/family of 1984 riot victims 5.
- Qualifications by stream (relaxed % for SC/ST/PwBD only in disciplines with posts for them; PwBD on UR posts get no % relaxation):
  - RDBS General: bachelor's 60% (55% SC/ST/PwBD) OR PG/MBA/PGDM 55% (50%) OR CA/CS/ICWA (CMA) OR PhD.
  - RDBS CA / CS: graduation + ICAI / ICSI membership on or before 01 Nov 2025.
  - RDBS Finance: BBA/BMS (Finance/Banking) 60% (55%) OR 2-yr full-time MBA/PGDM/MMS (Finance) 55% (50%) OR Bachelor of Financial and Investment Analysis 60% (55%) OR graduation + ICAI / ICMAI membership OR graduation + CFA / FRM.
  - RDBS Computer/IT: engineering degree in CS / Computer Engg / IT / Electronics / Data Science / AI / ML 60% (55%) OR PG in those 55% (50%).
  - RDBS technical disciplines (Agriculture Engg, Horticulture, Fisheries, Food Processing/Technology, Soil Science, Civil, Electrical): bachelor's 60% (55%) OR PG 55% (50%) in the discipline.
  - RDBS Media Specialist: PG in Mass Media / Mass Communication / Journalism 55% (50% PwBD). RDBS Economics: PG in Applied Economics 55% (50% SC/PwBD).
  - Legal: LLB 60% (aggregate of all semesters/years) OR LLM 55%.
  - Protocol & Security: 10 years' commissioned service in the Army/Navy/Air Force (5 for PwBD).
- % = aggregate; fractions ignored (49.99 < 50). University formula first; else CGPA table 6.75/6.25/5.75/5.25 → 60/55/50/45.
- Result-awaited candidates are NOT eligible: results declared after 01 Nov 2025 do not count.
- One post/discipline per candidate.
- No attempts clause.
- Vacancies (UR / EWS / OBC / SC / ST): RDBS General 20 / 4 / 13 / 7 / 4; CA 2 / 0 / 1 / 1 / 0; CS 1 / 0 / 1 / 0 / 0; Finance 2 / 0 / 1 / 1 / 1; Computer/IT 4 / 1 / 2 / 2 / 1; Agriculture Engg 1 / 0 / 0 / 0 / 0; Horticulture 1 / 0 / 1 / 0 / 0; Fisheries 1 / 0 / 0 / 0 / 1; Food Processing 0 / 1 / 0 / 1 / 0; Soil Science 1 / 0 / 1 / 0 / 0; Civil 0 / 0 / 0 / 1 / 1; Electrical 1 / 1 / 0 / 0 / 0; Media 1 / 0 / 0 / 0 / 0; Economics 0 / 1 / 0 / 1 / 0; Legal 2 / 0 / 0 / 0 / 0; Protocol & Security 3 / 0 / 0 / 0 / 1. PwBD: 7 posts shared across all RDBS disciplines; 0 in Legal and Protocol & Security.
- Not modelled (pack report): nationality; PwBD applying against UR vs reserved posts; reserved categories with no posts applying as UR; membership dates; Finance MBA/PGDM mode and duration; DOEACC 'B' Level route for Computer/IT; Economics as main subject in all years; discipline named on degree; Protocol & Security armed-forces service and PwBD 5-year variant; ESM service length/release mode; PwBD sub-categories; no attempts clause.

### IFSCA Grade A (AM) 2025 — notice published 10 Sep 2025
- Age and qualification reckoned on 25 Sep 2025. Age must not have exceeded 30 (born on/after 26 Sep 1995). No minimum age is stated.
- Relaxations: SC/ST +5 and OBC +3, only where posts are reserved (no vacancy for the category = no relaxations). PwBD 10 whether or not the post is reserved; 13 (OBC) / 15 (SC/ST) only where the stream has posts for that category. ESM 5; cumulative for SC/ST/OBC who are ESM.
- Qualifications by stream (60% in the qualifying Master's or Bachelor's; 55% for SC/ST where the stream has their posts; no relaxation for OBC/EWS/PwBD):
  - General: Master's in Statistics / Economics / Commerce / Business Administration (Finance) / Econometrics, OR Bachelor's in IT / CS, OR Master's in Computer Applications / IT, OR B.Com + CA/CFA/CS/ICWA, OR LLB.
  - Legal: LLB.
  - IT: Bachelor's in IT / CS, OR Master's in Computer Applications / IT.
- % = aggregate over the whole course. University formula first; else CGPA table (10-point): 6.75 = 60, 6.25 = 55, 5.75 = 50.
- Result-awaited candidates may apply. The offer to join is conditional on proof within the time granted.
- A candidate may apply for General and either Legal or IT (at most 2 streams).
- No attempts limit and no experience requirement.
- Vacancies (UR / EWS / OBC / SC / ST / PwBD): General 4 / 2 / 3 / 2 / 1 / 1 (category d/e); Legal 2 / 0 / 1 / 1 / 0 / 0; IT 2 / 0 / 1 / 0 / 1 / 0.
- Not modelled (pack report): nationality; Legal-xor-IT; MBA (Finance) equivalence (IFSCA discretion); whether "no relaxations" also removes PwBD 10 years; PwBD post's disability category; ESM service length/release mode; no minimum age; OBC/EWS certificate dates; university recognition; non-10-point CGPA scales; no attempts / experience clause.

### UPSC CSE 2026 — notification 04 Feb 2026
- Age 21–32 as on 01 Aug 2026 (born 02 Aug 1994 – 01 Aug 2005).
- Relaxations (no reserved-post condition): SC/ST +5, OBC +3, ESM +5, Defence personnel disabled in operations +3, PwBD 10 (Gen/EWS) / 13 (OBC) / 15 (SC/ST) (PwBD 10 is cumulative with the category relaxation under Note-I).
- Qualification: a graduate degree; no discipline or % requirement.
- Final-year candidates may apply; proof is due from those declared qualified for the Interview/Personality Test.
- Attempts: Gen/EWS 6, OBC 9, SC/ST unlimited, PwBD 9 (Gen/EWS/OBC), SC/ST PwBD unlimited.
- Vacancies: about 933, including 33 for PwBD; no category-wise split published.
- Not modelled (pack report): nationality (differs by service); serving IAS/IFS/IPS restrictions; physical/medical standards; ESM definition (pension, own request); PwBD medical standards for allotted services; equivalence / MBBS internship cases; Rule 12 attempts restriction; category-wise vacancies.

### SSC CGL 2026 — notice F. No. HQ-C11018/1/2026-C-1 (21 May 2026)
- Age as on 01 Aug 2026, post-wise: 18–27 (Auditor, Accountant / Jr Accountant, Postal/Sorting Assistant, SSA/UDC, Senior Admin Assistant MES, Tax Assistant, SI CBN); 20–30 (ASO CSS / Railways / MEA / AFHQ, SI CBI); 18–32 (JSO); 18–30 (all other posts).
- Relaxations (no reserved-post condition): OBC 3, SC/ST 5, PwBD 10/13/15. ESM: 3 years after deducting military service. Defence personnel disabled in operations 3 (SC/ST 8), authored as one row of 3 cumulative with the category relaxation (ELIG-AUDIT-1).
- Qualification: a Bachelor's degree for all posts. JSO: 60% in Class 12 Maths OR Statistics in graduation. Statistical Investigator: graduation with Statistics / Mathematics / Economics / Demography / Population Studies / Operation Research / IT / CS / Computer Engg / Computer Applications / Data Science / AI.
- Final-year candidates may apply but must hold the essential qualification by 01 Aug 2026.
- Vacancies: about 12,256; post-wise and category-wise numbers to be published later.
- Not modelled (pack report): nationality; male-only BRO vacancies; Group C absolute ceilings for central government employees and widows/divorced women; ESM status rules; AAO/AAccO State-language proficiency; JSO Class 12 Maths 60% limb; AAO/AAccO desirable qualifications; physical/medical standards; post- and category-wise vacancies; ODL/DEB and equivalence certificates.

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

## 6. ELIG-SCHEMA-2 worked fixtures (D16–D29)

All values are synthetic; tests: `app/backend/tests/exam_eligibility/test_elig_schema_2.py`
(branches), `test_elig_schema_2_contracts.py` (golden, migration, linter, API) and
`app/supabase/tests/regression_322_elig_schema_2.sql`. Synthetic packs, one per new type:
`app/backend/tests/fixtures/eligibility_packs/schema2/`.

| Fixture | Setup | Expected |
|---|---|---|
| nda_2027_style_synthetic | cycle-wide: DOB window 02 Jul 2008 – 01 Jul 2011 as on 01 Jul 2027, `gender` male, `marital_status {required: unmarried, until: training_completion}`; Army stream: 12th; Air Force stream: 12th + `subject_requirement {level: class_12, all_of: [physics, mathematics]}` (Para 3(c)(ii)). Unmarried male, DOB 2009-05-01, Class 12 passed, no subjects recorded | Army `eligible`. Air Force `conditional`, missing `subjects`, reason "Add your Class 12 subjects: requires Physics and Mathematics in Class 12 (Para 3(c)(ii))." The same aspirant married → `not_eligible`. |
| ssc_gd_style_synthetic | DOB window 02 Jan 2003 – 01 Jan 2008; 10th; `domicile {mode: vacancy_by_domicile}` (Para 6); `reserved_posts` with `region` BR (2062 posts) and UP; `physical_standard {stage: PST}` men 170 cm, chest 80 (+5) (Para 11). Male, Bihar domicile, DOB 2005-03-03, 10th 61%, no measurements | `eligible`; explanation "You compete for Bihar vacancies: 2062 posts (Para 6). Keep your domicile certificate ready."; advisory "Height measured at PST: 170 cm, chest 80 cm (+5 cm expanded) (men) (Para 11)."; no warning, nothing missing. With height 165 entered: still `eligible`, plus a blocking warning "Below the published physical standard (min_height_cm 170, yours 165 …)". |
| mpsc_style_synthetic | DOB window 02 Jan 1988 – 01 Jan 2007; graduation; `category_scheme {scheme: state, state_code: MH, non_domicile_category: open}`; OBC +5; `language_requirement {marathi, read_write_speak}` (Para 5.4). OBC (state category obc), Karnataka domicile, DOB 1995-06-01, graduate, no languages | `conditional`, missing `languages`, reason "Requires: Must read, write and speak Marathi (Para 5.4)."; explanation says the aspirant is not domiciled in Maharashtra and is treated as Open. DOB 1986-06-01 → `not_eligible` (no OBC relaxation as Open); the same with MH domicile → `conditional` (relaxation applies, Marathi still missing). |
| d16_marital | unmarried men only, until training | unmarried → pass; married → `not_eligible`; not entered → `conditional` (`marital_status`); a woman → rule does not apply |
| d17_subjects_any_of_marks | graduation any_of [economics, statistics], 50% in subjects | statistics → `conditional` (`subject_marks`); history only → `not_eligible` |
| d18_category_row | rows: general 170, ST 162.5, women 157 | ST man 163 cm → meets the 162.5 row, no warning |
| d19_required | `domicile {required, states: [MH]}` | Maharashtra / MH / `aspirant_location.state` MH → pass; Karnataka → `not_eligible`; none → `conditional` (`domicile_state`) |
| d20_state_category | MH scheme, NT(B) +5; DOB needing ≥ 4 years | domiciled NT(B) → `eligible`; state category not entered → `conditional` (`state_category`); domicile not entered → `conditional` (`domicile_state`); an explicit central scheme gives the same verdict as no scheme |
| d22_nationality | allowed [indian_citizen, nepal, bhutan] | legacy "Indian" → pass; nepal → pass + certificate advisory; pio_migrated → `not_eligible`; none → `conditional` |
| d23_pwbd | PwBD +10, suitable [OA, OL, LV]; DOB needing the relaxation | "one leg" → `eligible`; HH → `not_eligible`; none → `conditional` (`pwd_type`) |
| d24_esm | ESM +5, min 5 years, release completed_term / medical | 6 yrs completed_term → `eligible`; own_request or 3 yrs → `not_eligible`; none → `conditional` (`esm_service_details`) |
| d25_exclusive | `application_limit {max_streams: 2, exclusive_groups: [[depr, dsim]]}` | `eligible`; "Apply for only one of: DEPR, DSIM." |
| d26_cancel | cycle-wide OBC +3, PwBD +10; Legal stream `age_relaxation_policy {none: true}` | OBC, DOB 1996-01-01: `eligible` elsewhere, `not_eligible` in Legal with "No age relaxation applies to Legal." |
| d27_duration | qc leaf graduation, min_duration_years 4 | 4 yrs → pass; 3 → fail; not entered → missing |
| d28_cross_record | AND [discipline Mathematics, discipline Statistics], cross_record | M.Sc. Mathematics + PG Diploma Statistics → pass (fails without the flag) |
| d29_normalise | CGPA 2.703/4, table 6.755 → 60 | without the flag 6.7575 → pass; with `normalise_to_10` 6.75 → fail |
| ten_plus_iti_or_nac | AND [10th, OR [certification ITI, certification NAC]] | 10th + NAC → pass; 10th alone → fail |

## 7. Aspirant surfaces for D16–D29 (ELIG-UI-AUDIT)

Profile inputs and eligibility-page displays. The frontend shows values; it never decides a threshold, a physical-standard outcome or a verdict.

| Field | Where in the UI | Endpoint |
|---|---|---|
| Marital status, nationality status (replaces the free-text Nationality input, removed from Reservation & domicile) | Profile → Eligibility details | GET/PUT `/api/profile/eligibility-details` |
| State of domicile (ISO 3166-2:IN code; writes `profiles.domicile_state` and `aspirant_location.state`) | Profile → Eligibility details (moved from Reservation & domicile) | same |
| State reservation category (`aspirant_reservations.state_category`), only when the domicile state has a verified `category_scheme {scheme: state}` | Profile → Eligibility details | same; schemes from GET `/api/profile/eligibility-options` |
| ESM years of service and release mode, only when ex-serviceman is ticked (replaces the free-text Service years input) | Profile → Eligibility details | same (422 `category_required` → "Save your category first") |
| PwBD type (RPwD Act code; API field `pwd_type`, stored in `aspirant_reservations.pwbd_disability_type`), only when PwBD is ticked; "Remove" sends `null` | Profile → Eligibility details | same |
| Languages (read / write / speak, studied up to) | Profile → Eligibility details | GET/PUT `/api/profile/languages` (whole list) |
| Height, chest, expanded chest, weight; "Remove" sends all `null` | Profile → Eligibility details | GET/PUT `/api/profile/physical` |
| Subjects (controlled list, searchable) and course duration (years), per education record | Profile → Education → record → "Subjects" | PUT `/api/profile/education/{id}/subjects` |

Controlled lists (U2) come from GET `/api/profile/eligibility-options`, built from `app/eligibility/experience.py`; the client keeps no copy.

Each value has its own column (ELIG-UI-AUDIT-FIX-1, migration 324): `sub_category` holds only the OBC NCL / creamy-layer value and `pwd_type` only the PwBD status (`PUT /api/profile/me`); `state_category` and `pwbd_disability_type` are written only by `PUT /api/profile/eligibility-details`. Both new columns have a CHECK against the schema2 vocabularies (category-code pattern, not `ncl` / `creamy_layer`; `public._elig_pwbd_codes()`). The migration moved codes stored in the old columns into the new ones and restored the old columns to their original meaning. The columns have no client policy; all writes go through FastAPI (SEC-FIX-1). An OBC-NCL aspirant in a state-scheme state holds both values and gets the OBC relaxation in a central exam.

Eligibility page:

* Each `missing_inputs` prompt links to `/app/profile?field=<field>`; the profile page opens that section and focuses the field.
* Rules of the new types show the server's `plain_text` with clause and page. Subjects and qualification combinations go under Education, and a combination's D27/D28 `notes` show beneath it. Everything else goes under "Other conditions", including "Apply for only one of: …" (D25).
* Physical and medical standards sit at the top of "Other conditions" (ELIG-UI-3), marked "checked later at the physical standard test or the medical examination". The blocking warning appears only when `verdict.warnings` carries one.
* "You compete for <state> vacancies" is the server's explanation in the verdict card.
* `marksMath.js` applies D29: when the policy has `normalise_to_10`, the CGPA is normalised to 10 and truncated. Cases `d29_*` in `marks_cases.json` pin the Python/JS parity.

## 8. Eligibility page layout (ELIG-UI-3)

The page lays out the rules and requirements payloads; it decides nothing. Code: `ExamEligibilityRules.jsx`, `EligibilityBlock.jsx`, `blocks.js`.

* **Order (D-A).** Verdict → Age → Education & marks → Attempts → Posts → Other conditions → Also check yourself. Each block is one two-column table, or a sentence when it has one value. There are no per-rule cards and no headline-fact tiles.
* **Row merging (D-B).** `blocks.mergeRows` merges verified rules of the same type that have the same value. It only merges within one kind of group (category, PwBD, ex-servicemen, named other), and the row lists every category. UPSC CSE 2026: six `attempts_max` rules give four rows (General, EWS 6 · OBC 9 · PwBD 9 · SC, ST No limit); thirteen `age_relaxation` rules give eight.
* **Own row (D-C).** A row is marked "· you" only when it holds a rule whose id the requirements endpoint returns as applied (`age.applied[].source.rule_id`, `attempts.source.rule_id`, `education.paths[].source.rule_id`; for posts, `posts.your_category`). Without a category on the profile no row is marked. Each block with per-category rows then shows "Add your category to see your row", linked to `/app/profile?field=category`.
* **One source line (D-D).** "<common clause>, <pages> · Open notice · Exact wording", then "· Example" when the block has worked examples.
  * "Open notice" opens the in-app viewer at the first cited page.
  * "Exact wording" lists every rule of the block with its verbatim quote (when there is one), its clause and page, and a viewer link. The rules' explainers follow it.
  * Nothing that was on the page before is removed; it is behind these toggles.
* **Marks check (D-E).** It renders only when the stream's education paths, or any case's paths, carry a `required_pct`. A "Try a case" option value is `<category>:<pwbd|none>`, and the label and the result both read that one case.
* **Type and colour (D-F).**
  * Inside `.elig-scope` (index.css): body text 15 px with line-height 1.6, and secondary text 13 px with line-height 1.5.
  * All content uses `--foreground`. Links and the own row use the scoped `--elig-accent`, because the theme's `--primary` is 4.4:1 on cream.
  * `eligibilityContrast.test.js` checks every text/background pair against 4.5:1 and bans brown/amber/hex text classes and sizes under 13 px in the feature.
* **Mobile (D-G).** At 400 px and below, table rows become a two-column grid with no horizontal scroll.
