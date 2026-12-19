# SEC-FIX-1d — mock attempt client write lockdown (migration 344)

Use this runbook to apply and validate migration `344_sec_fix_1d_mock_attempt_owner_lockdown.sql` (gate `sec-fix-1d`).

The migration replaces migration 135's FOR ALL owner policies `mock_attempts_user_own` and `mock_attempt_responses_user_own` with the owner SELECT policies production already has: `mock_attempts_owner_select` and `mock_attempt_responses_owner_select`, both for `authenticated`, as recorded by the LPC-1 census of 2026-12-01. Grants are untouched.

It is a prerequisite for IPL-2. IPL-2 adds the server-owned `checked_at` and `assisted` columns to `mock_attempt_responses`, and those must not be client-writable on any database.

Expected effect on production is none: the live policies already match. On a fresh database built from the migrations, a learner can now only read their own attempts and responses through PostgREST. Every FastAPI write keeps working, because FastAPI uses the service role.

Commands are for PowerShell 5.1.

Placeholders:
- `<SUPABASE_URL>` and `<ANON_KEY>`.
- `<SESSION_POOLER_URI>`: the Session pooler URI from the dashboard Connect panel, verbatim. The direct host is IPv6-only.

`$env:CCP_API_BASE` (the deployed backend base URL) and `$env:CCP_ADMIN_JWT` (the token) are set by `Set-CcpToken` in §3.

## 1. Apply

1. Dry run. The pending list must show `344_sec_fix_1d_mock_attempt_owner_lockdown.sql` and nothing unexpected:

   ```powershell
   npx supabase@3.5.0 db push --remote --dry-run
   ```

2. Push. Migrations are applied only through `db push --remote`; see `reg-fix-1-out-of-band-apply`.
   - The output must include `NOTICE: sec-fix-1d self-check: passed`.
   - If the self-check raises, the whole migration has rolled back. It names every production-only write policy left on the two tables. Record them and stop.

   ```powershell
   npx supabase@3.5.0 db push --remote
   ```

3. Reload the PostgREST schema cache:

   ```powershell
   psql "<SESSION_POOLER_URI>" -c "notify pgrst, 'reload schema';"
   ```

## 2. Catalog validation

```powershell
psql "<SESSION_POOLER_URI>" -v ON_ERROR_STOP=1 -f app/supabase/validation/validate_sec_fix_1d.sql
```

All four rows must read `PASS`:

| Assertion | Meaning |
|---|---|
| A1 | No policy on `mock_attempts` or `mock_attempt_responses` grants a write (`INSERT`/`UPDATE`/`DELETE`/`ALL`) to `public`, `anon` or `authenticated`. |
| A2 | `mock_attempts_owner_select` and `mock_attempt_responses_owner_select` exist as `SELECT` for `{authenticated}`. |
| A3 | `mock_attempts_user_own` and `mock_attempt_responses_user_own` are absent. |
| A4 | `relrowsecurity = true` on both tables. |

## 3. HTTP smoke checks

Load the token and API base:

```powershell
. D:\GovtExamAgent\Set-CcpToken.ps1; Set-CcpToken   # sets $env:CCP_ADMIN_JWT and $env:CCP_API_BASE
$token = $env:CCP_ADMIN_JWT
$apiHeaders = @{ Authorization = "Bearer $token" }
$restHeaders = @{
  apikey        = "<ANON_KEY>"
  Authorization = "Bearer $token"
  Prefer        = "return=representation"
}
```

### S1. Direct PostgREST SELECT of own attempts returns 200

```powershell
$attempts = Invoke-RestMethod -Method Get -Uri "<SUPABASE_URL>/rest/v1/mock_attempts?select=id,status&order=started_at.desc&limit=5" -Headers $restHeaders
$attempts | Format-Table
$attemptId = $attempts[0].id
```

Pass: 200 (no exception). The rows are the token user's own attempts.
- The admin token's role also passes the admin branch of the predicate, as it did before 344. A learner token sees only its own rows.
- If the list is empty, start any practice set in the app first.

### S2. Direct PostgREST UPDATE of a response changes nothing

```powershell
$patch = @{ selected_option_id = $null } | ConvertTo-Json
$res = Invoke-RestMethod -Method Patch -Uri "<SUPABASE_URL>/rest/v1/mock_attempt_responses?attempt_id=eq.$attemptId" -Headers $restHeaders -ContentType "application/json" -Body $patch
@($res).Count
```

Pass: `0`. Row-level security filters every row out of the UPDATE, so nothing is changed.
- Any non-zero count is a failure. Record the defect.
- Run S3 to confirm the attempt still reads normally.

### S3. FastAPI read of the attempt still works

```powershell
$a = Invoke-RestMethod -Method Get -Uri "$env:CCP_API_BASE/api/study/mocks/attempts/$attemptId" -Headers $apiHeaders
$a.status; @($a.questions).Count
```

Pass: the status and question count print, and the count is non-zero for a started attempt.

## 4. Record

1. Write one immutable evidence record under `docs/operator-validation/evidence/`. Include the dry-run list, the self-check notice, the four validation rows and the three smoke results.
2. Append it to gate `sec-fix-1d` in `docs/operator-validation/registry.json`.
3. Set the gate status.
4. Regenerate `INDEX.md` and run:

```powershell
node --test scripts/__tests__/operator-validation.test.js
node scripts/operator-validation.js --check
```

Do not mark the gate passed from code inspection or unit tests alone.
