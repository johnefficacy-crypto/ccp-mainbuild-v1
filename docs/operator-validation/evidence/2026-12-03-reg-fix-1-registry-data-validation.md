# Operator validation evidence — REG-FIX-1 registry data fix (migration 312)

Do not store access tokens, cookies, API keys, authorization headers, passwords, or unnecessary personal data.

## Record

| Field | Value |
|---|---|
| Gate ID | `reg-fix-1-registry-data` |
| Result | `passed` |
| Environment | `production` (Supabase project `ylfnbxyqiyiqvxtthhum`) |
| Frontend deployment SHA | `n/a` (data-only migration) |
| Backend deployment SHA | `n/a` (data-only migration) |
| Database migration maximum | `314` at verification time |
| Operator | John (product owner / operator) |
| Started at (UTC) | `2026-12-01T19:53:02Z` (first, out-of-band apply: timestamp of the REG-FIX-1 audit rows) |
| Completed at (UTC) | `2026-12-03` (post-apply verification; exact time not preserved) |

## Preconditions

- Migration `app/supabase/migrations/312_reg_fix_1_registry_data.sql` (merged to main before `8501875`).
- Verification script: `workbench/sql/REG-FIX-1_verify.sql`, run one query at a time in the Supabase SQL editor as the dashboard/service role.
- **Apply history:**
  - 312 was first applied on 2026-12-01 19:53 UTC outside `supabase db push`, so it was not recorded in `supabase_migrations.schema_migrations`.
  - On 2026-12-03, `npx supabase@3.5.0 db push --remote` listed 308–313 as pending and re-applied them. 312 is idempotent: the second apply wrote no new audit rows. All 288 audit rows carry the 2026-12-01 timestamp.
- Query 0 / 0b (pre-apply checks) were not run before the first apply. Query 0 was run after the fact to measure aspirant impact. Query 0b is pre-apply only and was not run.

## Execution record

| Step | Expected | Actual | Result | Artifact |
|---|---|---|---|---|
| Applied or skipped | `admin_audit_logs` rows with `notes='REG-FIX-1'` > 0 | 288 rows, `min(created_at)` = 2026-12-01 19:53:02.67566+00 | PASS | operator query output |
| Audit breakdown | exams, organizations and cycles audited | exam 60 · exam_cycle 220 · organization 8 | PASS | operator query output |
| Query 1 — D1 exams on mapped org | `pass = true` | `d1_exams_on_mapped_org` · true · "44 of 44 exams resolved; wrong: none" | PASS | operator query output |
| Query 2 — orgs renamed and created | `pass = true` | `orgs_renamed_and_created` · true · "none" | PASS | operator query output |
| Query 3 — D2 exams inactive | `pass = true` | `d2_exams_inactive` · true · "18 of 18 slugs found; still active: none" | PASS | operator query output |
| Query 4 — no verified placeholder cycle without dependents | `pass = true` | `no_verified_placeholder_cycle_without_dependents` · true · "none" | PASS | operator query output |
| Query 5 — no downgraded cycle has dependents | `pass = true` | `no_downgraded_cycle_has_dependents` · true · "none" | PASS | operator query output |
| Query 6 — downgraded cycle listing | cycles listed with `status_now = draft` | 220 cycles downgraded (audit count). The SQL editor displayed the first 100 rows (andhra-pradesh-… → manipur-…), all `draft`, all `downgraded_at` 2026-12-01 19:53:02 UTC | PASS | operator query output (truncated display) |
| Query 0 (post hoc) — aspirants targeting a deactivated exam | all `rows = 0` | 17 slugs × 4 storages (`user_exam_goals`, `profiles.target_exam`, `aspirant_preferences.target_exams`, `study_plans`) — every value 0 | PASS | operator query output |

## Defects found

| Defect ID | Severity | Affected contract | Finding | Tracking PR/issue |
|---|---|---|---|---|
| `reg-fix-1-out-of-band-apply` | P3 | migration history integrity | 312 (and likely 308–311) were applied outside `supabase db push` on 2026-12-01, leaving `schema_migrations` out of step; the next push re-ran them. Harmless here because 312 is idempotent. | process rule: apply migrations only via `npx supabase@3.5.0 db push --remote` |

## Defects fixed

| Defect ID | Remediation | Code/data reference | Revalidated? |
|---|---|---|---|
| `reg-fix-1-out-of-band-apply` | `db push --remote` on 2026-12-03 recorded 308–313 in migration history; the remote now reports up to date | operator run 2026-12-03 | yes |

## Disposition

REG-FIX-1 passed on production. Every acceptance condition of the verification script holds:

- D1: 44/44 exams sit on their mapped conducting organization.
- 2 organizations were renamed and 6 created.
- D2: all 18 targeted slugs (17 entrance exams + `rbi-test-exam`) are inactive.
- D3: 220 undated, unsourced, unreferenced cycles were downgraded to draft, and none with dependents was touched.
- No aspirant targets a deactivated exam.

No further action on this gate.

## Registry update

- Registry gate ID: `reg-fix-1-registry-data` (to be added; no gate existed for REG-FIX-1)
- New status: `passed`
- Next review timestamp: `terminal`
- Defect IDs added/fixed: `reg-fix-1-out-of-band-apply` (found + fixed)
- Added evidence path: `docs/operator-validation/evidence/2026-12-03-reg-fix-1-registry-data-validation.md`
