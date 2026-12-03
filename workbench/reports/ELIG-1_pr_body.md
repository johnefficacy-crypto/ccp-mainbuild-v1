## Summary
ELIG-1 (v2) rebuilds the eligibility engine around what notifications actually say, in five layers:
- **L1, migration 315:** cycle-only rule types with typed `value_json` validators; provenance and display fields; university CGPA formulas; typed education and experience.
- **L2:** an exact marks/CGPA module and typed experience.
- **L3:** a cycle-semantics evaluator. It covers DOB windows, age relaxations, result-awaited policy, typed experience, and exam-level verdicts for stream-less exams with no extra query.
- **L4:** an admin writer for streams, cycle rules and CGPA formulas.
- **L5:** learner surfaces. These are the education and experience editors, a public verified-rules route, per-stream explanations, being-verified states, and a marks calculator pinned to the server maths by a shared fixture.

## Problem / Gap Addressed
The old engine judged notification eligibility from baseline age_min/age_max and loose percentage/CGPA fields. That gave wrong verdicts in four kinds of case:
- **Age on a DOB-window cut-off date:** RBI and UPSC put the eligible birth dates as a window around a cut-off date, and the old age_min/age_max check did not use those boundaries.
- **Category relaxations:** stacking (PwBD + OBC, SC + ESM) was not modelled.
- **Final-year candidates:** "result awaited" applicants were not handled.
- **Typed experience:** notifications ask for kinds of experience (SIDBI excludes retail lending; SEBI lists it as desirable), but experience rows had no type.

Percentages were also float-rounded (29/50 → 57.99), and CGPA was converted by an unverified ratio. Learners could not see why a verdict was what it was, or which clause it came from.

## Implemented in This PR
- [x] Migration `315_elig_1_eligibility_semantics.sql` with SQL regression `app/supabase/tests/regression_315_elig_1.sql`:
  - 8 cycle-only rule types with `is_valid_*` validators;
  - provenance columns and verified-edit triggers;
  - `cgpa_conversion_formulas` with review RPC and RLS;
  - typed `aspirant_experience`, `aspirant_education` grading fields, and explainer/clause_ref/worked_example columns.
- [x] `app/eligibility/marks.py`: exact Decimal maths.
  - Percentages truncate (ROUND_DOWN), never round up.
  - A verified university formula is applied first; otherwise the notification's CGPA equivalence table.
  - Pinned by `tests/fixtures/marks_cases.json` (20 cases).
- [x] `app/eligibility/experience.py`: typed experience (type, role level, organisation kind, employment basis), with post-qualification and as-on reckoning.
- [x] Education records API: `GET/POST/PUT/DELETE /api/profile/education`, plus verified-only `GET /api/profile/cgpa-formulas`.
- [x] `cycle_semantics.py`: DOB window, category/PwBD/ESM/experience/qualification relaxations (cumulative rules, max_years, ceiling), qualification-as-on, result-awaited policy with waivers, experience requirements with alternatives and desirables, application limits, and explanations/advantages.
- [x] Stream-less exams (UPSC CSE, NABARD) get an exam-level `cycle_evaluation`.
  - The cycle rules come from one batched read, with `exam_cycles` embedded and its trust gate applied as embedded filters.
  - This read runs concurrently with the rules and streams reads.
  - The mission-control timing and cache tests pass unmodified.
- [x] Admin writer under `/api/admin/exam-eligibility`:
  - streams, cycle rules and CGPA formulas;
  - draft at birth, review via RPC, audited;
  - `value_json` errors returned with exact paths, matching SQL (76-case parity fixture).
- [x] Public `GET /api/exam-intelligence/exams/{slug}/eligibility-rules`:
  - returns verified baseline rows plus the current verified cycle's verified rows;
  - source URLs on official hosts only (government suffixes plus named regulators); coaching and aggregator hosts are dropped.
- [x] Profile, education: a multi-record qualifications editor with
  - level, degree, discipline, university and institution;
  - a Marks / CGPA / Percentage radio with conditional inputs and CGPA scale;
  - a verified-formula picker;
  - result Declared/Awaited with the matching date.
- [x] Profile, experience: four typed selects (type of work, role level, organisation type, employment basis).
- [x] ExamStreamBreakdown:
  - per-stream advantages and a "Why?" disclosure;
  - "Eligible for N of M posts" (when `stream_unit='post'`) or "N of M streams";
  - the stream-less cycle verdict.
- [x] EligibleExamsCard: a being-verified state when `coverage.verified_exam_count = 0`.
- [x] ExamDetail, new section "Who can apply" (`#eligibility-rules`):
  - the verified rules with clause, explainer, worked example and source;
  - "Eligibility for this exam is being verified against the official notification" when the exam has no verified rules;
  - a marks calculator, only when the current verified cycle has a `marks_policy`.
- [x] `marksMath.js`: BigInt rational arithmetic with no new dependency. `marksMath.test.js` reads the same `marks_cases.json` as pytest; all 20 cases match exactly.

## Remaining Work / Intentionally Deferred
- **No verified data ships with this PR.** All new rules, streams and formulas are created as drafts and need operator entry and review. Until then the learner surfaces show the being-verified state.
- **Operator validation of migration 315 is pending.** It still needs live Supabase apply, an RLS check (`pg_policies` for `cgpa_conversion_formulas`) and a shadow run. Code completion is not operator validation; no registry gate is marked passed.
- **Not implemented, with reasons:**
  - **Role/organisation filters on age_relaxation.** The §2 shape has no such keys, so rbi_experience_relaxation matches on `experience_types` only.
  - **University-formula picker in the ExamDetail calculator.** The calculator uses the notification's equivalence table only; the profile editor carries the formula, and the engine applies it.
  - **Moving the legacy experience mutations into a data-layer hook.** The add/delete calls in `ExperienceSection` were already raw calls; this PR only adds the typed selects.
  - **`graphify update .`** — `graphify` is not installed in this environment.
- **Corpus readiness:** no change to corpus shape (papers, topics, questions), so `docs/status/corpus-readiness.md` was not regenerated.

### Conflicts with the spec and deviations
- **UPSC CSE 2026 OBC boundary (redirect test values vs §4):**
  - §4's window is "born 02 Aug 1994 – 01 Aug 2005, must not have attained 32 on 01 Aug 2026".
  - With OBC +3, the earliest DOB is **02 Aug 1991**, so 01 Aug 1991 **fails**. The redirect said 01 Aug 1991 passes.
  - The test follows §4 and the rbi_age_boundary convention: 02 Aug 1991 is eligible, and 01 Aug 1991 and 31 Jul 1991 are not eligible.
- **age_relaxation uniqueness:** a separate unique index on (cycle, stream, kind, category, qualification, label).
- **Experience counted towards an experience age-relaxation is reckoned on `dob_window.age_as_on`** (ELIG-1a). It was reckoned on `qualification_as_on.date` before; since that date now means the qualification and result-declared cut-off only, the age check no longer reads it at all. An `experience_requirement` still uses its own `reckoned_on`.
- **Qualification cut-off and result dates (ELIG-1b):** when a cycle publishes `qualification_as_on`, a declared record counts only if its `result_declared_date` is on or before it.
  - Declared later, and no in-time record satisfies the rule: `not_eligible`, with the reason "Your result was declared on 12 Dec 2026, after the 11 Dec 2026 qualification cut-off". This holds when it is the aspirant's only record (it used to read as `conditional`, education missing).
  - Declared with no date: `unknown`, `missing_fields: ["result_declared_date"]`, and the reason asks for the date. **Behaviour change:** such a record was previously treated as declared in time. `result_declared_date` is a new column, so every existing education row is undated; those aspirants see `unknown` on a cycle with a qualification cut-off until they add the date. Cycles without `qualification_as_on` are unaffected.
  - An in-time record that only lacks a detail (for example its percentage) keeps `conditional`; a late record does not turn that into `not_eligible`.
- **Two university columns:** `university_name` was added next to the legacy `university` column (legacy rows are read as a fallback).
- **New rule types are cycle-only:** the baseline rejects them (400), and verifying a baseline age_min/age_max is rejected with 422 `baseline_age_not_verifiable`.
- **Triggers watch extra material fields:** explainer, clause_ref and worked_example, plus the cycle and cutoff fields.
- **Baseline qualification rules on the cycle layer:** they are evaluated there so that marks_policy and the result policy apply to them. An awaited result with no published result policy gives `unknown`.
- **Streams are created inactive:** `is_active=false`, with `metadata.provenance='draft'`.
- **RPC error mapper:** it now checks `provenance_incomplete` before not-found. Before this, a `source_document_id_not_found` blocking field was reported as a 404.
- **Shared test stub (`tests/persona_questions/_stub.py`):** gained opt-in many-to-one embeds and `ilike`.

## Files Changed
- **Migration and SQL tests:**
  - `app/supabase/migrations/315_elig_1_eligibility_semantics.sql`
  - `app/supabase/tests/regression_315_elig_1.sql`
  - `app/supabase/tests/regression_314_elig_fix_0.sql`
- **Backend:**
  - `app/backend/app/eligibility/{marks,experience,engine,schemas}.py`
  - `app/backend/app/exam_eligibility/{cycle_semantics,evaluator,cycle_runtime_guards,value_json,public_rules}.py`
  - `app/backend/app/profile/{eligibility_profile,eligibility_mapper}.py`
  - `app/backend/app/api/{canonical,admin_exam_eligibility,exam_intelligence}.py`
- **Backend tests:**
  - `tests/eligibility/{test_engine,test_experience,test_marks}.py`
  - `tests/exam_eligibility/{test_admin_elig_1,test_cycle_eligibility,test_elig_1_fixtures,test_evaluator,test_public_eligibility_rules,test_rule_review,test_value_json_parity}.py`
  - `tests/profile/test_education_records_api.py`
  - `tests/test_elig_1_migration.py`
  - `tests/persona_questions/_stub.py`
  - `tests/fixtures/{marks_cases,value_json_cases}.json`
- **Frontend:**
  - `src/features/exam-eligibility/{marksMath.js,ruleText.js,MarksCalculator.jsx,ExamEligibilityRules.jsx,ExamStreamBreakdown.jsx,EligibleExamsCard.jsx}`
  - `src/features/exam-eligibility/__tests__/{marksMath,elig1Surfaces}.test.js`
  - `src/features/profile/{educationRecord.js,experienceOptions.js}`
  - `src/features/profile/hooks/{useEducationRecords,useProfileData}.js`
  - `src/features/profile/components/{EducationRecordsEditor,EducationSection,ExperienceSection}.jsx`
  - `src/features/profile/__tests__/EducationRecordsEditor.test.js`
  - `src/pages/ExamDetail.jsx`

### Changed legacy tests (with justification)
| Test | Change | Why |
|---|---|---|
| `tests/eligibility/test_engine.py` CGPA cases | No ratio conversion; CGPA without a verified formula or equivalence → missing/unknown | D2: CGPA is never converted by an unverified ratio. |
| `tests/exam_eligibility/test_evaluator.py` baseline-age tests | Baseline age rows no longer verdict-bearing | Age is cycle-only (dob_window/age_relaxation) after 315. |
| `tests/exam_eligibility/test_cycle_eligibility.py` baseline-path expectations | `unknown` where only unverifiable baseline age existed | Same as above. |
| `app/supabase/tests/regression_314_elig_fix_0.sql` fixture R1 | age_max → attempts_max | A verified baseline age row is impossible after 315. |
| `tests/exam_eligibility/test_rule_review.py` fixture | age_min(21) → attempts_max(6); added `test_verify_baseline_age_is_rejected` | Verifying a baseline age row is now rejected (422). |

## API Contracts Touched
### Eligibility summary — `GET /api/exams/eligibility-summary` (additive)
Each summary item is:
```
{exam_id, slug, name, reasons[], missing_fields[], explanations[],
 streams[], cycle, cycle_evaluation, stream_unit, eligible_stream_count, total_stream_count}
```
- **`streams[]` and `cycle.cycles[].streams[]`:**
  ```
  {stream_id, stream_key, name, status, reasons[], missing_fields[], explanations[], advantages[], ...}
  ```
- **`cycle_evaluation`:** for a stream-less exam,
  ```
  {status, reasons[], missing_fields[], explanations[], advantages[]}
  ```
  - Its source is the verified current cycle's cycle-wide rules, judged once at exam level.
  - It is folded into the exam's bucket worst-first: not_eligible > unknown > conditional > eligible.
  - It is `null` for exams with streams.
- **`stream_unit`:** `'post'` if any stream has `metadata.unit='post'`, else `'stream'`. Stream-less exams get `'stream'` with counts 0/0.
- **Top level:** adds `coverage: {verified_exam_count}`.

### Profile education — `/api/profile/education` (new)
- **`GET`** returns `{items:[record]}`.
- **`POST`** takes `EducationIn` and returns `{item}`.
- **`PUT /{id}`** takes `EducationIn` and returns `{item}`.
- **`DELETE /{id}`** returns `{ok:true}`.
- **`EducationIn`** (extra=forbid):
  ```
  {level, degree?, stream?, institution?, university_name?, graduation_year?,
   grading_system: marks|cgpa|percentage, marks_obtained?, marks_max?, cgpa?, cgpa_basis?,
   cgpa_formula_id?, percentage?, result_status: declared|awaited,
   result_expected_date?, result_declared_date?}
  ```
  - Only the chosen grading system's fields are stored.
  - The result date must match `result_status`.
  - `cgpa_formula_id` must name a verified formula, else 422.
- **`GET /api/profile/cgpa-formulas?university=`** returns verified formulas only:
  ```
  {items:[{id, university_name, applies_to, scale_max, multiplier, offset, source_url, source_page_start, source_page_end, verified_at}]}
  ```

### Profile experience — `POST /api/profile/experience` (additive)
Takes four optional fields: `experience_type`, `role_level`, `employment_basis` and `organisation_kind`. Their vocabularies mirror the 315 CHECKs.

### Public eligibility rules — `GET /api/exam-intelligence/exams/{slug}/eligibility-rules` (new, authenticated)
Response:
```
{exam_id, slug, verified_only: true, has_verified_rules,
 cycle: {id, cycle_name, year, status, notification_date, source_url} | null,
 streams: [{id, stream_key, name, unit}], stream_unit: "post"|"stream",
 baseline: [rule], cycle_rules: [rule], marks_policy: {…} | null}
```
Each `rule`:
```
{id, stream_id, scope, rule_type, value_num, value_text, value_json, is_knockout,
 explainer, clause_ref, worked_example,
 source: {document_title, page_start, page_end, url},
 cutoff_date_basis?, cutoff_date?}        // the last two only on cycle rules
```
- Only verified rows are returned, from verified current cycles (status expected/open/active; most recent `notification_date` wins).
- `source.url` and `cycle.source_url` are `null` unless the host is official.
- An unknown or retired exam gives `has_verified_rules:false`.

### Admin writer — `/api/admin/exam-eligibility` (new routes)
All routes need `exam_eligibility.manage`. All are audited and invalidate the eligibility cache.

**Streams**
- **`POST /exams/{exam_id}/streams`** takes `{stream_key, name, description?, metadata?}` and returns `{stream}`.
  - The stream lands with `is_active=false` and `metadata.provenance='draft'`.
  - `metadata.unit` must be `post` or `stream`.
  - A duplicate key gives 409 `STREAM_ALREADY_EXISTS`.
- **`PATCH /exams/{exam_id}/streams/{stream_id}`** takes `{name?, is_active?, metadata?}` and returns `{stream}`. Metadata is shallow-merged and provenance is preserved.

**Cycle rules**
- **`GET /exams/{exam_id}/cycle-rules`** returns:
  ```
  {cycles:[{id, exam_id, cycle_name, year, status, reviewer_status, notification_date, rules:[…]}]}
  ```
- **`POST /cycles/{cycle_id}/rules`** returns `{rule}` and takes:
  ```
  {stream_id?, scope, rule_type, value_num?, value_text?, value_json?, cutoff_date_basis?, cutoff_date?,
   is_knockout, source_url?, source_notes?, source_document_id?, source_page_start?, source_page_end?,
   explainer?, clause_ref?, worked_example?}
  ```
- **`PUT /cycle-rules/{id}`** takes the same fields, all optional, and returns `{rule}`. A material edit demotes a verified rule.
- **`DELETE /cycle-rules/{id}?hard=&waiver_reason=`** returns `{deleted, hard, archived_by?}`.
- **`POST /cycle-rules/{id}/review`** takes `{status, reason}` and returns `{ok, audit_id, rule}`.

**CGPA formulas**
- **`GET /cgpa-formulas?status=&university=`** returns `{formulas}`.
- **`POST /cgpa-formulas`** returns `{formula}` and takes:
  ```
  {university_name, applies_to?, scale_max, multiplier, offset?, source_document_id?, source_url?,
   source_page_start?, source_page_end?}
  ```
- **`PUT /cgpa-formulas/{id}`**, **`DELETE /cgpa-formulas/{id}`**, and **`POST /cgpa-formulas/{id}/review`** (returns `{ok, audit_id, formula}`).

**Baseline rule changes**
- Baseline create/update accepts explainer, clause_ref and worked_example; these are material fields.
- Baseline review rejects verifying age_min/age_max.

**422 shapes**
- `{error:"invalid_value_json", rule_type, errors:[{path:"value_json.cgpa_equivalence.points.1", message}]}`
- `{error:"stream_not_in_exam"|"stream_not_in_cycle"|"invalid_stream_key"|"invalid_metadata"|"invalid_cutoff", errors:[…]}`
- `{error:"provenance_incomplete", blocking_fields:[…]}`
- `{error:"baseline_age_not_verifiable"}`

### `value_json` shapes (cycle-only rule types; SQL `is_valid_*` = Pydantic `value_json.py`)
| rule_type | scope | Shape |
|---|---|---|
| `dob_window` | all only | `{born_on_or_after: date, born_on_or_before: date, age_as_on: date}` — all three required; after ≤ before < `age_as_on`. `age_as_on` is the notification's age cut-off ("age as on …"): the age-relaxation ceiling ("must not have attained C") is measured on it, and explanations name it ("age counted as on 01 Sep 2025"). If it is ever absent the ceiling is `unknown`; there is no fallback to `qualification_as_on` or to today. |
| `age_relaxation` | all only | `{kind: category\|pwbd\|ex_serviceman\|experience\|qualification\|other, years: int≥1, category?: sc\|st\|obc\|ews\|general, requires_reserved_posts: bool, cumulative_with_category: bool, max_years?: int≥1, ceiling_age?: int≥1, experience_types?: [type], qualification?: text, label?: text, method: standard\|service_deduction}` — category requires `category`, experience requires `experience_types`, qualification requires `qualification`, service_deduction only for ex_serviceman |
| `reserved_posts` | any | `{ur, ews, obc, sc, st, pwbd: int≥0}` |
| `marks_policy` | any | `{basis: aggregate_all_semesters\|not_stated, rounding: truncate\|not_stated, university_formula_first: bool, cgpa_equivalence?: {scale: 10, points: [[cgpa∈(0,10], pct∈(0,100]], …]}}` |
| `qualification_as_on` | any | `{date: date}` — the date the qualification must be held and its result declared by. Not used for age. |
| `result_awaited_policy` | any | `{allowed: bool, proof_by?: before_phase_3\|before_joining\|with_mains_application\|by_date, proof_date?: date (required for by_date), exceptions?: [{rule_type: discipline\|certification, value_text}]}` |
| `experience_requirement` | any | `{kind: knockout\|desirable, min_years: num≥0, experience_types: [type]≥1, role_levels?, organisation_kinds?, employment_bases?, post_qualification: bool, reckoned_on: date, excluded_types?, waived_by?: [{rule_type, value_text}], alternatives?: [same without waived_by/alternatives]}` |
| `application_limit` | any | `{max_streams?: int≥1, max_posts?: int≥1}` |

All types reject unknown keys. Integers must be integral JSON numbers, never booleans. Dates are real `YYYY-MM-DD` dates. Text values must be non-blank.

## UI States Covered
- **Loading state:** ✅ in the education editor (LoadingSkeleton) and on ExamDetail "Who can apply" ("Loading eligibility…").
- **Empty state:**
  - ✅ education editor: "No qualifications added yet".
  - ✅ ExamDetail: "Eligibility for this exam is being verified against the official notification".
  - ✅ EligibleExamsCard: the being-verified state when `coverage.verified_exam_count = 0`.
  - ✅ calculator: a prompt to enter marks.
- **Error state:**
  - ✅ education editor: ErrorState with Retry.
  - ✅ ExamDetail rules: an honest load error, never a being-verified claim.
  - ✅ a save error on the education form.
- **Success feedback state:** ✅ the education record appears in the list on save; the calculator result is announced through `aria-live`.

## Accessibility Checklist
- [x] All icon-only controls have `aria-label`. Edit/Remove on education rows carry the row description.
- [x] Form controls have visible labels and proper `id/htmlFor`. Everything uses FormField/InputField/SelectField; the radios are labelled and in a fieldset/legend.
- [x] Status is not conveyed by color alone. Pills carry a text label, and the calculator result is a sentence.
- [ ] Keyboard interaction was not tested by hand. Native radios, selects and `<details>` are used throughout.
- [x] Screen-reader-friendly loading/error text: the calculator result is `aria-live="polite"`, errors use `role="alert"`, and the being-verified state on the card is `role="status"`.

## E2E Impact
- [x] I checked whether this change affects the critical E2E flows in `app/frontend/e2e/`. It does not touch attempt, submit→review or report→drill.
- **Flows affected:** None.
- **`data-testid`s added:**
  - `exam-eligibility-rules`, `eligibility-being-verified`, `eligibility-rules-loading`, `eligibility-rules-error`;
  - `rule-<id>`, `rules-common`, `rules-by-stream`;
  - `marks-calculator`, `marks-calculator-result`;
  - `cycle-evaluation`, `cycle-evaluation-why`, `eligible-count-label`, `why-<stream>`, `why-<stream>-advantages`.

  No existing testid was changed.
- [ ] Not applicable: no behaviour covered by E2E changed.

## Click-through verification
- [ ] Author manual click-through: **not done.** This environment has no live Supabase with verified rows. The surfaces are covered by component tests against the exact route shapes above.
- [ ] Zero 4xx/5xx during the flow: not verified live.
- [ ] Console clean: not verified live. The component tests run with no PropTypes warnings from the new components.
- [ ] Screenshot: none.
- [ ] Reviewer replicated the click-through.

### Flow walked
> Not walked live (see above). Planned: Profile → Education → Add qualification (CGPA, pick a verified formula) → Save. Then /app/eligibility/exams/sidbi-grade-a → "Who can apply" → expand "Why?" → use the calculator.

### Network requests observed
> Expected: `GET /api/profile/education` 200, `POST /api/profile/education` 200, `GET /api/profile/cgpa-formulas` 200, `GET /api/exam-intelligence/exams/{slug}/eligibility-rules` 200, `GET /api/exams/eligibility-summary` 200.

### Known issues found and filed (not fixed in this PR)
> - Pre-existing lint errors (`import/first`) in `EligibleExamsCard.test.js` and `TodayProfileBanner.test.js`; this PR does not touch those lines.

## Manual Test Checklist
- [ ] **Operator:** enter and verify a SIDBI 2026 cycle with `marks_policy` and `min_percentage`. "Who can apply" then lists the rules, and the calculator shows 1259/2100 as 59.95%, below 60.
- [ ] **Exam with no verified rules:** ExamDetail shows "Eligibility for this exam is being verified against the official notification".
- [ ] **Stream-less exam (UPSC CSE 2026):** an OBC profile born 02 Aug 1991 is eligible; one born 01 Aug 1991 is not eligible, with the reason "born on or after 02 Aug 1991".
- [ ] **Aggregator source URL:** a rule whose source URL is on an aggregator shows its document title and pages, but no link.

## Commands Run
```bash
# ✅ cd app/backend && /var/tmp/venv312/bin/python -m pytest -q -p no:cacheprovider
#    → 9012 passed, 261 skipped, 80 deselected
# ✅ cd app/backend && pytest tests/exam_eligibility tests/eligibility tests/profile -q   (all green)
# ✅ psql -f app/supabase/tests/regression_315_elig_1.sql (local PG16, migrations applied) — all assertions pass
# ✅ cd app/frontend && CI=true npx react-scripts test --watchAll=false
#    → 239 suites, 2512 tests passed
# ✅ CI=true npx react-scripts test --watchAll=false src/features/exam-eligibility/__tests__/marksMath.test.js
#    → 23 passed (20 shared fixture cases)
# ✅ cd app/frontend && npm run build → Compiled successfully
# ✅ npm run check:bundle-budget → main.*.js 194.3KB gzip (budget 220.0KB), forbidden-in-initial ok
# ⚠️ graphify update . — graphify not installed in this environment
# ── ELIG-1a (age_as_on) ──
cd app/backend && python -m pytest -q -p no:cacheprovider
#    → 9025 passed, 261 skipped, 80 deselected (Python 3.13 venv)
cd app/frontend && CI=true npx react-scripts test --watchAll=false
#    → 239 suites, 2513 tests passed
psql -f parity.sql   # migration 315's validator functions on a scratch PG16, all 76 fixture cases
#    → SQL result written to value_json_cases.json; test_value_json_parity.py agrees on all 76
psql -f reg1.sql     # section 1 (validators) of regression_315_elig_1.sql + the dob_window CHECK
#    → all PASS
# ── ELIG-1b (full replay, late-only verdict) ──
psql -f stub.sql && for f in app/supabase/migrations/*.sql; do psql -v ON_ERROR_STOP=1 -f "$f"; done
#    → 315 of 315 applied, in order, no error (scratch PG16; see Verification below)
psql -f app/supabase/tests/regression_315_elig_1.sql
#    → 51 PASS, "ALL RG315 CHECKS COMPLETE", ROLLBACK
psql -f app/supabase/tests/regression_314_elig_fix_0.sql
#    → 4 PASS, "ALL RG314 CHECKS COMPLETE", ROLLBACK
cd app/backend && python -m pytest -q -p no:cacheprovider
#    → 9029 passed, 261 skipped, 80 deselected
cd app/frontend && CI=true npx react-scripts test --watchAll=false
#    → 239 suites, 2513 tests passed
```

### Verification — full migration replay (ELIG-1b)
Scratch PostgreSQL 16, empty database, then every migration 001–315 from this branch in file order with `ON_ERROR_STOP`: **315 of 315 applied**, nothing skipped and nothing edited to make it apply.

Stand-ins for what Supabase provides (nothing else was stubbed):
- roles `anon`, `authenticated`, `service_role` (BYPASSRLS), `supabase_admin`, `supabase_auth_admin`, `authenticator`;
- schema `auth`: a minimal `auth.users` table, and `auth.uid()`, `auth.role()`, `auth.jwt()`, `auth.email()` reading the `request.jwt.*` settings;
- schema `storage`: minimal `storage.buckets` and `storage.objects`, and `storage.foldername()` / `storage.filename()`;
- schema `extensions`. `pgcrypto`, `uuid-ossp` and `pg_trgm` are the real extensions.

`regression_315_elig_1.sql`, end to end, 51 PASS notices and no failure:

| Section | Outcome |
|---|---|
| 1. Validators (8 functions, then table CHECKs: one good row per rule type, 13 rejections incl. `dob_window` without `age_as_on` and with `age_as_on` not after `born_on_or_before`) | pass |
| 2. Cycle-wide rows (NULL-stream uniqueness, coexistence with a stream row, real-cycle trigger, stream FK) | pass |
| 3. `age_relaxation` uniqueness | pass |
| 4. Verified-material-edit trigger (value, explainer, clause_ref blocked; demote + edit allowed) | pass |
| 5. `review_exam_cycle_eligibility_rule` (5 refusals, verify, stamps, audit row, cascade demotion + audit, service-role only) | pass |
| 6. Baseline age cannot be verified | pass |
| 7. `aspirant_education` CHECKs, defaults, backfill, `cgpa_conversion_formulas` RLS | pass |

Final line: `ALL RG315 CHECKS COMPLETE`. `regression_314_elig_fix_0.sql`: 4 PASS, final line `ALL RG314 CHECKS COMPLETE`.

What the stubs limit:
- "RPC is service-role only" and "`cgpa_conversion_formulas`: no client access" were checked against the stand-in roles. They prove the grants and policies 315 writes; they do not prove anything about privileges Supabase itself grants by default on a hosted project.
- No statement in either regression file had to be skipped because of stubbing.
- `storage` and the JWT helpers are not exercised by these two files, so the replay says nothing about them beyond "the migrations that reference them apply".

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd932QKhhX9SppTWPx1q
