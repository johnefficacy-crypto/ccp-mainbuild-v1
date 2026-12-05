## Summary
ELIG-SCHEMA-2 adds the eligibility rule types, aspirant fields and evaluation semantics that wave-2 and state exams need (D16–D29 in `docs/architecture/eligibility-notification-semantics.md`). It authors no packs. Verdicts for the seven core packs are byte-identical to `main`; a golden snapshot captured before any engine change proves this.

## Problem / Gap Addressed
The seven ELIG-PACK-1 reports list clauses the engine could not hold: marital status, Class 12 subjects, physical standards, domicile and state category schemes, languages, nationality sets, PwBD suitability, ex-servicemen service detail, mutually exclusive streams, per-stream relaxation cancels, course duration, cross-record qualifications and non-10 CGPA scales. NDA, SSC GD and state PSC notifications cannot be authored without them.

## Implemented in This PR
- [x] **L1, migration `322_elig_schema_2_rule_types.sql`.**
  - Ten new `rule_type`s, each with a SQL validator and a `scope='all'` CHECK. `category_scheme` is cycle-wide only; `age_relaxation_policy` is per stream only.
  - Changed shapes: `reserved_posts.region`; `age_relaxation` `region`, `min_service_years` and `release_modes`; `application_limit.exclusive_groups`; `marks_policy.normalise_to_10`; qc `min_duration_years` and `cross_record`.
  - Unique indexes rebuilt with a per-type discriminator and the relaxation `region`.
  - Profile columns: `profiles.marital_status` and `nationality_status`; `aspirant_education.subjects` and `duration_years`; `aspirant_reservations.esm_service_years` and `esm_release_mode`.
  - New tables `aspirant_physical` and `aspirant_languages`. Each has RLS on, no policy and no privilege for anon or authenticated, so there is no client access at all (SEC-FIX-1); service_role keeps full access, and reads go through the GET endpoints. The migration self-checks this.
- [x] **L2.** Pydantic mirrors for every new and changed shape, plus `scope_errors` and `scheme_errors` (cross-row category-code check). 87 new parity cases in `value_json_cases.json`, with `valid` captured from SQL.
- [x] **L3, evaluator (`schema2.py`, `cycle_semantics.py`, `evaluator.py`, `marks.py`).**
  - The new profile fields load with one query per table; the four reads run concurrently.
  - Each new branch gives an explanation with its clause ref.
  - The category scheme is resolved before age relaxation and reserved posts.
  - Physical standards are never a verdict: the evaluator returns a blocking warning or an advisory only.
- [x] **L4.** The admin writer, pack linter and importer accept the new types. Rule identity includes the discriminator and region. New linter codes: `rule_placement` and `category_not_in_scheme`. There is one synthetic pack per new type, plus `changed_shapes`, under `tests/fixtures/eligibility_packs/schema2/` (not under `packs/`).
- [x] **L5.** Plain-language `plain_text` for every new type on the public rules route.
- [x] **L6.** FastAPI endpoints:
  - `GET`/`PUT /api/profile/eligibility-details`
  - `PUT /api/profile/education/{id}/subjects`
  - `GET`/`PUT /api/profile/physical`
  - `GET`/`PUT /api/profile/languages`

  No frontend forms.
- [x] **L7.** Semantics doc: D16–D29 in §1. §4 is refreshed from the seven pack reports. §6 adds worked fixtures, including NDA-style, SSC GD-style and MPSC-style.

## Remaining Work / Intentionally Deferred
- Migration 322 has not been applied to the live database. Operator application and validation are pending. No live proof is claimed.
- Frontend (ELIG-UI-AUDIT) must add the profile inputs listed under UI States Covered. `marksMath.js` does not yet apply D29 truncation.
- The two new tables follow the SEC-FIX-1 house rule: no client access at all (no policy, all privileges revoked from anon and authenticated). The existing aspirant_* tables run live with RLS on and no policies (LPC-1).
- NABARD can later replace its duplicated per-stream relaxations with cycle-wide rows plus `age_relaxation_policy`. The pack is not changed here.
- Out of scope: AIU/DEB recognition, curriculum share, certificate dates, service-membership bars and discretionary equivalence.
- `regression_315_elig_1.sql` stops at its §5 privilege check. That check names the six-argument review function that migration 318 replaced. This failure predates this PR (identical on a 321 replay).
- graphify is not installed here, so `graphify update .` was not run. Corpus shape is unchanged, so `corpus-readiness.md` was not regenerated.

## Files Changed
- `app/supabase/migrations/322_elig_schema_2_rule_types.sql` (new)
- `app/supabase/tests/regression_322_elig_schema_2.sql` (new)
- `app/backend/app/exam_eligibility/schema2.py` (new), `cycle_semantics.py`, `evaluator.py`, `value_json.py`, `cycle_selection.py`, `public_rules.py`, `requirements.py`, `packs/linter.py`, `packs/importer.py`
- `app/backend/app/eligibility/experience.py`, `marks.py`
- `app/backend/app/api/canonical.py`, `admin_exam_eligibility.py`
- `app/backend/tests/exam_eligibility/test_elig_schema_2.py`, `test_elig_schema_2_contracts.py`, `_golden_snapshot.py` (new), `test_elig_1_fixtures.py`
- `app/backend/tests/fixtures/elig_schema_2_golden.json`, `eligibility_packs/schema2/*.synthetic.json` (new), `value_json_cases.json`
- `docs/architecture/eligibility-notification-semantics.md`
- `workbench/reports/ELIG-SCHEMA-2_pr_body.md`

## API Contracts Touched
- New:
  - `GET`/`PUT /api/profile/eligibility-details`
  - `PUT /api/profile/education/{edu_id}/subjects`
  - `GET`/`PUT /api/profile/physical`
  - `GET`/`PUT /api/profile/languages` (replace-all)
- Additive, on the eligibility summary (`cycle_evaluation`, stream verdicts) and the requirements endpoint: `warnings: [{rule_type, blocking, clause_ref, text}]`, present only when non-empty. New `missing_fields` values: `marital_status`, `subjects`, `subject_marks`, `domicile_state`, `state_category`, `languages`, `nationality_status`, `pwd_type`, `esm_service_details`.
- Public rules route: `plain_text` for the new rule types.
- Admin cycle-rule writer: 422 `invalid_value_json` for misplaced `category_scheme` / `age_relaxation_policy` and for category codes outside the cycle's scheme.

## UI States Covered
None; there is no frontend change. ELIG-UI-AUDIT must add:
- marital status;
- nationality status;
- per education record, subjects and course duration;
- height, chest and expanded chest, weight;
- languages (read / write / speak, studied-at level);
- ex-servicemen service years and release mode;
- PwBD disability type;
- state category (`sub_category`) under a state scheme;
- domicile state;
- the blocking physical-standard warning.

## Accessibility Checklist
- [x] No UI change in this PR.

## E2E Impact
None. No frontend change, and the verdicts of existing packs are unchanged.

## Manual Test Checklist
- [ ] Apply migration 322 to a staging database and run `regression_322_elig_schema_2.sql`.
- [ ] `PUT` then `GET /api/profile/physical` as an aspirant; confirm a direct client select or insert on `aspirant_physical` is refused.

## Commands Run
- `python -m pytest -q -p no:cacheprovider tests/exam_eligibility/test_elig_schema_2.py tests/exam_eligibility/test_elig_schema_2_contracts.py` → 106 passed. Covers:
  - D16–D29 pass / fail / missing;
  - the NDA, SSC GD and MPSC fixtures;
  - the golden test;
  - migration statics and vocabulary parity;
  - the linter on every synthetic pack;
  - admin placement and scheme checks;
  - the profile endpoints.
- `python -m pytest -q -p no:cacheprovider tests` (backend, full) → 9872 passed, 289 skipped, 0 failed (106 new; the CYC-1 trust-guard tests in `tests/exam_intelligence/test_cycle_bulk_import.py` pass). The golden snapshot is byte-identical.
- `replay.sh` (fresh PostgreSQL 16, migrations 1–322), then:
  - `regression_322_elig_schema_2.sql` → 235 PASS, ALL RG322 CHECKS COMPLETE;
  - `regression_318_elig_3.sql` → complete;
  - `regression_320_elig_extract_1.sql` → complete.
- `PR_BODY_FILE=workbench/reports/ELIG-SCHEMA-2_pr_body.md node scripts/validate-pr-body.js`

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd96hQC8nmoiKmuvgBz8
