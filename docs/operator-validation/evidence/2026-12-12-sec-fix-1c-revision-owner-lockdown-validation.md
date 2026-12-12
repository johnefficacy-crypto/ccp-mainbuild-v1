# Operator validation evidence — SEC-FIX-1c revision-table client write lockdown (migration 337)

Do not store access tokens, cookies, API keys, authorization headers, passwords, or unnecessary personal data.

## Record

| Field | Value |
|---|---|
| Gate ID | `sec-fix-1c` |
| Result | `passed` |
| Environment | `production` (live Supabase project; app pages checked on `ccp-web-demo.vercel.app`) |
| Frontend deployment SHA | not captured |
| Backend deployment SHA | not captured |
| Database migration maximum | not captured |
| Operator | John (product owner / operator) |
| Started at (UTC) | not captured |
| Completed at (UTC) | `2026-12-12` (S3 re-check and app-page check) |

## Preconditions

- Migration `app/supabase/migrations/337_sec_fix_1c_revision_owner_lockdown.sql` on main (PR #1335).
- Runbook: `docs/runbooks/sec-fix-1c.md`.
- Validation script: `app/supabase/validation/validate_sec_fix_1c.sql`.

## Execution record

### 1.1 Dry run

```
Would push these migrations:
 • 337_sec_fix_1c_revision_owner_lockdown.sql
```

### 1.2 Push

```
Applying migration 337_sec_fix_1c_revision_owner_lockdown.sql...
Finished supabase db push.
```

- Self-check notice: the Supabase CLI does not print `RAISE NOTICE`, so the `sec-fix-1c self-check: passed` notice was not shown. The migration's self-check raises an exception on failure, so a clean "Finished" is the evidence that it passed.

### 1.3 Schema reload

`NOTIFY`.

### 2. Catalog validation (`app/supabase/validation/validate_sec_fix_1c.sql`)

```
 A1 no client write policy on the five tables             | PASS | none
 A2 owner SELECT policies exist (SELECT, {authenticated}) | PASS | ri/fc/me/user_topic_mastery owner_select present
 A3 service_role_all policies retained                    | PASS | ri/fc/me service_role_all present
 A4 RLS enabled on the five tables                        | PASS | relrowsecurity = true on all five
```

Result: PASS (all four rows).

### 3. S1 — FastAPI create + cancel

Created `id=e922acbf-5858-49f6-b6c3-2c929a8261e0 status=scheduled`; DELETE returned `ok=True` with the same id.

Result: PASS.

### 3. S2 — Direct PostgREST INSERT

HTTP `403`, body:

```
{"code":"42501","details":null,"hint":null,"message":"new row violates row-level security policy for table \"revision_items\""}
```

Result: PASS.

### 3. S3 — Direct PostgREST SELECT of own row

- First run, with no rows: `rows=0 foreign=0`, which is inconclusive.
- Re-check with a created row (2026-12-12): created item `504a9569-ae40-4273-ba6a-a91a5b245b1c` via FastAPI; a direct PostgREST SELECT filtered to that id returned `rows=1 match=True foreign=0`; the DELETE cleanup returned `ok=True` with the same id.

Result: PASS.

### 5d. App pages (2026-12-12, `ccp-web-demo.vercel.app`, operator account)

- `/app/study/revision` loaded without errors ("Due today: Nothing due today", 14-day calendar, every day "0 items · Free day"). The day cards aren't clickable. Every day has 0 items, so this is a pre-existing UX observation and not a regression; SEC-FIX-1c doesn't change any read path. It's noted for follow-up, not a failure.
- `/app/flashcards` loaded without errors ("0 cards · 0 due now", one deck shown).
- `/app/study/mistakes` loaded without errors (error-type chart, `concept_gap (2)`, accuracy heatmap empty state).

Result: PASS.

## Defects found

| Defect ID | Severity | Affected contract | Finding | Tracking PR/issue |
|---|---|---|---|---|
| `sec-fix-1c-revision-owner-write` | — | SEC-FIX-1c (decision N4-j) | `ri_owner_all`, `fc_owner_all` and `me_owner_all` (FOR ALL, role PUBLIC) let any client with the anon key and a user JWT write its own `revision_items`, `flashcards` and `mistake_entries` rows directly through PostgREST. Recorded on the gate before this run. | PR #1335 (migration 337) |
| `sec-fix-1c-mastery-policy-drift` | — | same | `user_topic_mastery_owner_insert/_owner_update` (035) exist on every fresh/CI/local database but are absent on production. Recorded on the gate before this run. | PR #1335 (migration 337) |

## Defects fixed

| Defect ID | Remediation | Code/data reference | Revalidated? |
|---|---|---|---|
| `sec-fix-1c-revision-owner-write` | Migration 337 replaces the FOR ALL owner policies with owner SELECT for `authenticated` | PR #1335 | yes — A1, A2 and S2 PASS |
| `sec-fix-1c-mastery-policy-drift` | Migration 337 drops the 035 owner INSERT/UPDATE policies | PR #1335 | yes — A1 PASS |

## Disposition

SEC-FIX-1c (migration 337) passed on production. The push finished cleanly, A1–A4 all read `PASS`, S1–S3 pass, and the revision, flashcards and mistakes pages loaded without errors.

No further action on this gate.

## Registry update

- Registry gate ID: `sec-fix-1c`
- New status: `passed`
- Next review timestamp: `terminal`
- Defect IDs added/fixed: `sec-fix-1c-revision-owner-write`, `sec-fix-1c-mastery-policy-drift` (found earlier; fixed)
- Added evidence path: `docs/operator-validation/evidence/2026-12-12-sec-fix-1c-revision-owner-lockdown-validation.md`
