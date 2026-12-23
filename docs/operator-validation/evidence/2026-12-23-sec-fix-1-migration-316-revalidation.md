# Operator validation evidence — SEC-FIX-1 revalidation after migration 316

Do not store access tokens, cookies, API keys, authorization headers, passwords, or unnecessary personal data.

## Record

| Field | Value |
|---|---|
| Gate ID | `sec-fix-1-client-lockdown` |
| Result | `passed` |
| Environment | `production` (live Supabase project) |
| Frontend deployment SHA | not applicable (catalog queries only) |
| Backend deployment SHA | not applicable (catalog queries only) |
| Database migration maximum | not captured |
| Operator | product owner / operator |
| Started at (UTC) | not captured |
| Completed at (UTC) | `2026-12-23` |

Continues `2026-12-03-sec-fix-1-client-lockdown-validation.md`, which left the gate at `partial_pass` until migration 316 was applied and the rewritten Query 3 passed.

## Preconditions

- PR #1243 merged on 2026-12-03 (migration `316_sec_fix_1b_mock_question_read_policies.sql`).
- The operator confirmed on 2026-12-23 that 316 is applied on production. The `db push` output was not captured.

## Execution record

Queries are from `workbench/sql/SEC-FIX-1_verify.sql`, run by the operator.

| Step | Expected | Actual | Result |
|---|---|---|---|
| Query 3 — no client-readable policy on the mock question tables | `pass = true` | `mock_question_tables_no_client_read_policy` · true · "none" | PASS |
| Query 6 — remaining policies on the 11 tables + `mock_question_bank` + `mock_question_options` | only service-role, owner/party-scoped SELECT, public study groups, and the admin policy | 19 policies, all of those kinds (below). `mock_question_options` has none | PASS |

Policies returned by Query 6:

| Table | Policies |
|---|---|
| `accountability_group_members` | `agm_service_role_all` (ALL, service_role); `agm_self_select` (SELECT, own rows) |
| `accountability_partner_requests` | `apr_service_role_all` (ALL, service_role); `apr_self_select` (SELECT, requester or partner) |
| `community_resource_reports` | `crr_service_role_all` (ALL, service_role); `crr_reporter_read_own` (SELECT, own rows) |
| `community_resource_votes` | `crv_owner_select` (SELECT, authenticated, own rows) |
| `descriptive_attempt_pages` | `descriptive_attempt_pages_owner_select` (SELECT, authenticated, pages of own attempts) |
| `descriptive_attempts` | `descriptive_attempts_owner_select` (SELECT, authenticated, own rows) |
| `mentor_session_feedback` | `msf_service_role_all` (ALL, service_role); `msf_party_select` (SELECT, mentor or mentee) |
| `mock_question_bank` | `mock_question_bank_admin_all` (ALL; requires the service-role JWT or an `admin` / `super_admin` app_metadata role) |
| `mock_score_verification` | `msv_service_role_all` (ALL, service_role); `msv_owner_or_attester_select` (SELECT, owner or attester) |
| `study_group_members` | `sgm_service_role_all` (ALL, service_role); `sgm_member_select` (SELECT, own row or active member of the group) |
| `study_groups` | `sg_service_role_all` (ALL, service_role); `sg_member_or_public_select` (SELECT, public groups, creator or active member) |
| `user_trap_drill_attempts` | `user_trap_drill_attempts_own` (SELECT, own rows) |

No INSERT, UPDATE or DELETE is open to an ordinary signed-in or anonymous client. `mock_question_bank_admin_all` is the only non-service ALL policy, and it checks the admin role.

## Defects

| Defect | Status |
|---|---|
| `sec-fix-1-313-mqb-public-read` | Fixed and revalidated: the policy is absent from production |
| `sec-fix-1-135-options-fresh-db-drift` | Fixed: 316 is applied; `mock_question_options` has no policy on production. A fresh database was not rebuilt here; migration 316 and its static test cover that case |
| `sec-fix-1-verify-q3-name-only` | Fixed: the rewritten, effect-based Query 3 ran and passed |

## Observation (outside this gate)

`sgm_member_select` on `study_group_members` reads `study_group_members` inside its own condition. PostgreSQL normally rejects that with "infinite recursion detected in policy" when a client role reads the table. That would fail closed, so it is not an exposure, but a direct client read may error. Not tested here.

## Decision

Result: `passed`. The two conditions left open on 2026-12-03 are met.
