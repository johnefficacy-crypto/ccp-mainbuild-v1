# SEC-FIX-1c — revision-table client write lockdown (migration 337)

Use this runbook to apply and validate migration `337_sec_fix_1c_revision_owner_lockdown.sql` (gate `sec-fix-1c`, decision N4-j). It replaces the FOR ALL owner policies on `revision_items`, `flashcards` and `mistake_entries` with owner SELECT for `authenticated`, and drops the 035 `user_topic_mastery` owner INSERT/UPDATE policies that are already absent on production. Grants are untouched.

Expected effect: a learner can still read their own rows through PostgREST, cannot write them directly, and every FastAPI write keeps working because FastAPI uses the service role.

Commands are for PowerShell 5.1. Placeholders: `<SUPABASE_URL>`, `<ANON_KEY>`, `<SESSION_POOLER_URI>` (Session pooler URI from the dashboard Connect panel, verbatim — the direct host is IPv6-only). `$env:CCP_API_BASE` (the deployed backend base URL) and `$env:CCP_ADMIN_JWT` (the token) are set by `Set-CcpToken` in §3.

## 1. Apply

1. Dry run. The pending list must show `337_sec_fix_1c_revision_owner_lockdown.sql` and nothing unexpected:

   ```powershell
   npx supabase@3.5.0 db push --remote --dry-run
   ```

2. Push (migrations are applied only through `db push --remote`; see `reg-fix-1-out-of-band-apply`). The output must include `NOTICE: sec-fix-1c self-check: passed`. If the self-check raises, the whole migration has rolled back: record the listed policies and stop.

   ```powershell
   npx supabase@3.5.0 db push --remote
   ```

3. Reload the PostgREST schema cache:

   ```powershell
   psql "<SESSION_POOLER_URI>" -c "notify pgrst, 'reload schema';"
   ```

## 2. Catalog validation

```powershell
psql "<SESSION_POOLER_URI>" -v ON_ERROR_STOP=1 -f app/supabase/validation/validate_sec_fix_1c.sql
```

All four rows must read `PASS`:

| Assertion | Meaning |
|---|---|
| A1 | No policy on `user_topic_mastery`, `user_topic_mastery_audit`, `revision_items`, `flashcards`, `mistake_entries` grants a write (`INSERT`/`UPDATE`/`DELETE`/`ALL`) to `public`, `anon` or `authenticated`. |
| A2 | `ri_owner_select`, `fc_owner_select`, `me_owner_select`, `user_topic_mastery_owner_select` exist as `SELECT` for `{authenticated}`. |
| A3 | `ri_service_role_all`, `fc_service_role_all`, `me_service_role_all` still exist. |
| A4 | `relrowsecurity = true` on all five tables. |

## 3. HTTP smoke checks

Load the token and API base:

```powershell
. D:\GovtExamAgent\Set-CcpToken.ps1; Set-CcpToken   # sets $env:CCP_ADMIN_JWT and $env:CCP_API_BASE
$token = $env:CCP_ADMIN_JWT
$payload = $token.Split('.')[1].Replace('-', '+').Replace('_', '/')
while ($payload.Length % 4) { $payload += '=' }
$userId = ([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($payload)) | ConvertFrom-Json).sub

$apiHeaders = @{ Authorization = "Bearer $token" }
$restHeaders = @{
  apikey        = "<ANON_KEY>"
  Authorization = "Bearer $token"
  Prefer        = "return=representation"
}
$today = (Get-Date).ToString('yyyy-MM-dd')
```

Read a 4xx body on PowerShell 5.1 with:

```powershell
try { <command> } catch {
  $_.Exception.Response.StatusCode.value__
  (New-Object IO.StreamReader($_.Exception.Response.GetResponseStream())).ReadToEnd()
}
```

### S1. FastAPI create + cancel succeeds

`POST /api/revision` (`create_revision`, `app/backend/app/api/revision.py:124`) and `DELETE /api/revision/{item_id}` (`cancel`, `revision.py:213`):

```powershell
$body = @{ source_kind = "custom"; title = "SEC-FIX-1c smoke"; scheduled_for = $today } | ConvertTo-Json
$item = Invoke-RestMethod -Method Post -Uri "$env:CCP_API_BASE/api/revision" -Headers $apiHeaders -ContentType "application/json" -Body $body
$item.id
Invoke-RestMethod -Method Delete -Uri "$env:CCP_API_BASE/api/revision/$($item.id)" -Headers $apiHeaders
```

Pass: the POST returns an object with a non-null `id` and `status = scheduled`; the DELETE returns `ok = True` with the same `id`.

### S2. Direct PostgREST INSERT is rejected

```powershell
$direct = @{ user_id = $userId; source_kind = "custom"; title = "SEC-FIX-1c direct write"; scheduled_for = $today } | ConvertTo-Json
try {
  Invoke-RestMethod -Method Post -Uri "<SUPABASE_URL>/rest/v1/revision_items" -Headers $restHeaders -ContentType "application/json" -Body $direct
  "FAIL: direct insert succeeded"
} catch {
  $_.Exception.Response.StatusCode.value__
  (New-Object IO.StreamReader($_.Exception.Response.GetResponseStream())).ReadToEnd()
}
```

Pass: HTTP `403` with code `42501` (`new row violates row-level security policy for table "revision_items"`). Any `201` is a failure: delete the row through `DELETE /api/revision/{id}` and record the defect.

### S3. Direct PostgREST SELECT of own rows returns 200

```powershell
$rows = Invoke-RestMethod -Method Get -Uri "<SUPABASE_URL>/rest/v1/revision_items?select=id,user_id,status&limit=20" -Headers $restHeaders
$rows.Count
$rows | Where-Object { $_.user_id -ne $userId } | Measure-Object | Select-Object -ExpandProperty Count
```

Pass: the request returns 200 (no exception); the second number is `0` (only the learner's own rows). An empty array is still a pass for the 200; if the learner has no rows, create one with S1's POST first and cancel it afterwards.

## 4. Record

Write one immutable evidence record under `docs/operator-validation/evidence/` with the dry-run list, the self-check notice, the four validation rows and the three smoke results, then append it to gate `sec-fix-1c` in `docs/operator-validation/registry.json`, set the status, regenerate `INDEX.md` and run:

```powershell
node --test scripts/__tests__/operator-validation.test.js
node scripts/operator-validation.js --check
```

Do not mark the gate passed from code inspection or unit tests alone.
