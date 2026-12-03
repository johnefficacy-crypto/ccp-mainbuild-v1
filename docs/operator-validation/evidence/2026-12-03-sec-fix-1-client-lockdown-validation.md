# Operator validation evidence — SEC-FIX-1 client lockdown (migration 311)

Do not store access tokens, cookies, API keys, authorization headers, passwords, or unnecessary personal data.

## Record

| Field | Value |
|---|---|
| Gate ID | `sec-fix-1-client-lockdown` |
| Result | `passed` |
| Environment | `production` (Supabase project `ylfnbxyqiyiqvxtthhum`) |
| Frontend deployment SHA | `n/a` (database-policy-only migration) |
| Backend deployment SHA | `n/a` (database-policy-only migration) |
| Database migration maximum | `314` at verification time |
| Operator | John (product owner / operator) |
| Started at (UTC) | `2026-12-03` (`npx supabase@3.5.0 db push --remote` applying 308–313; exact time not preserved) |
| Completed at (UTC) | `2026-12-03` (post-apply verification; exact time not preserved) |

## Preconditions

- Migration `app/supabase/migrations/311_sec_fix_1_client_lockdown.sql` on main.
- Verification script: `workbench/sql/SEC-FIX-1_verify.sql` (version on main at `8308b03`), run one query at a time in the Supabase SQL editor.
- **Same push also applied 313** (`313_enforce_mock_question_bank_rls_gate.sql`). That migration re-created a role-less SELECT policy on `mock_question_bank` (`mock_question_bank_read_reviewed`, roles `{public}`). See defects below.
- No client depends on direct table access:
  - the frontend uses Supabase only for auth (no `.from()` / `.rpc()` calls);
  - the backend uses the service role;
  - `get_supabase_public()` has no callers in `app/backend/app`.

## Execution record

| Step | Expected | Actual | Result | Artifact |
|---|---|---|---|---|
| Query 1 — no client write policy on the 11 tables | `pass = true` | `no_client_write_policies_on_11_tables` · true · "none" | PASS | operator query output |
| Query 2 — `crv_public_read` gone | `pass = true` | `crv_public_read_absent` · true · "none" | PASS | operator query output |
| Query 3 — `mock_question_bank_read_verified` gone | `pass = true` | `mock_question_bank_read_verified_absent` · true · "none" | PASS (name-only check; see defect `sec-fix-1-verify-q3-name-only`) | operator query output |
| Query 4 — `crv_owner_select` present | `pass = true` | `crv_owner_select_present` · true · "SELECT -> {authenticated} using (auth.uid() = user_id)" | PASS | operator query output |
| Query 5 — anon/authenticated hold no privilege on the four definer views | `pass = true` | `no_client_privileges_on_definer_views` · true · "none" | PASS | operator query output |
| Query 6 — remaining policies on the 11 tables + `mock_question_bank` | only service_role, owner/party-scoped SELECT, and the admin policy | 19 policies, each falling into one of the allowed kinds listed below. No INSERT/UPDATE/DELETE policy reachable by a client role | PASS | operator query output |
| 313 containment (SEC-CONTAIN-1) | `mock_question_bank_read_reviewed` dropped; only `mock_question_bank_admin_all` remains | policy list after drop: `mock_question_bank_admin_all` only | PASS | operator query output |
| Exposure check for 313's policy | anon sees no question rows | `reviewer_status` distribution: published 9,983 · archived 206 · draft 54. No `verified`/`live` rows, so the predicate matched 0 rows. `set local role anon` count = 0. Anon REST probe on `mock_question_bank` (id, correct_option_id) returned `[]` | PASS — no exposure | operator query + REST output |
| Options table check | anon cannot read `mock_question_options` | `mock_question_options_read` (created in 135) absent on production; RLS on, no client policy. Anon REST probe returned `[]` | PASS | operator query + REST output |

The 19 policies in Query 6 fall into these kinds:

- **Service role only:** `*_service_role_all` on 7 tables.
- **Owner / party SELECT:** `agm_self_select`, `apr_self_select`, `crr_reporter_read_own`, `crv_owner_select`, `descriptive_attempt_pages_owner_select`, `descriptive_attempts_owner_select`, `msf_party_select`, `msv_owner_or_attester_select`, `sgm_member_select`, `user_trap_drill_attempts_own`.
- **Intended public read:** `sg_member_or_public_select`, for study groups with `visibility = 'public'`.
- **Admin:** `mock_question_bank_admin_all`, gated on the service-role JWT or the admin `app_metadata` role.

## Defects found

| Defect ID | Severity | Affected contract | Finding | Tracking PR/issue |
|---|---|---|---|---|
| `sec-fix-1-313-mqb-public-read` | P1 | SEC-FIX-1 S4 (no anon read of the question corpus) | Migration 313, applied right after 311, created `mock_question_bank_read_reviewed` FOR SELECT with no TO clause (PUBLIC). Anon holds the default SELECT grant, so the first `verified`/`live` row would have been publicly readable with `correct_option_id`. Zero rows matched in production. | contained 2026-12-03 (SEC-CONTAIN-1); codified by PR #1243 (SEC-FIX-1b, migration 316) |
| `sec-fix-1-135-options-fresh-db-drift` | P2 | same | `mock_question_options_read` (135: FOR SELECT USING (true), no TO clause) is absent on production but created on every fresh/CI/local database. | PR #1243 (SEC-FIX-1b, migration 316) |
| `sec-fix-1-verify-q3-name-only` | P3 | verification script | Query 3 checked one policy name only, so it could not detect 313's differently named policy. | PR #1243 rewrites Query 3 to check by effect across both question tables |

## Defects fixed

| Defect ID | Remediation | Code/data reference | Revalidated? |
|---|---|---|---|
| `sec-fix-1-313-mqb-public-read` | Operator dropped the policy on production (SEC-CONTAIN-1). Migration 316 codifies the drop with a self-check, and a static test rejects role-less client policies on the locked tables. | production SQL 2026-12-03; PR #1243 | production: yes (policy absent, anon probe `[]`). Migration 316: no (pending merge/apply after 315) |
| `sec-fix-1-135-options-fresh-db-drift` | Migration 316 drops `mock_question_options_read` | PR #1243 | no (pending merge/apply) |
| `sec-fix-1-verify-q3-name-only` | Query 3 rewritten as `mock_question_tables_no_client_read_policy` | PR #1243 | no (pending merge) |

## Disposition

SEC-FIX-1 (migration 311) passed on production. Queries 1–5 pass and Query 6 shows no client-writable policy on any of the 11 tables. The 313 regression was contained the same day with no data exposure.

The gate stays `partial_pass` until PR #1243 (migration 316) is merged and applied, and the rewritten Query 3 (`mock_question_tables_no_client_read_policy`) passes on production. Next action: merge #1243 after ELIG-1 (migration 315), apply 316 with `db push --remote`, re-run Query 3 and Query 6, and append a new evidence record.

## Registry update

- Registry gate ID: `sec-fix-1-client-lockdown` (to be added; no gate existed for SEC-FIX-1)
- New status: `partial_pass`
- Next review timestamp: `2026-12-17T12:00:00Z`
- Defect IDs added/fixed: found `sec-fix-1-313-mqb-public-read`, `sec-fix-1-135-options-fresh-db-drift`, `sec-fix-1-verify-q3-name-only`; fixed (code present, live revalidation pending for the last two) — same three
- Added evidence path: `docs/operator-validation/evidence/2026-12-03-sec-fix-1-client-lockdown-validation.md`
