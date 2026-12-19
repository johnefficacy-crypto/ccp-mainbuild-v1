# NOTES-2 — question → note-section links and link review (migration 341)

Use this runbook (gate `notes-2`, OPS-NOTES-2) to apply and validate migration `341_notes_2_card_link_section_key.sql`, which implements decisions N1 and N4-c. The migration adds:

- `content_card_links.section_key text`, with the N1 format CHECK `content_card_links_section_key_format_chk`;
- the guard trigger `content_card_links_section_key_guard`: a non-null `section_key` must be a section of a `topic_note` card;
- the integrity trigger `content_cards_section_key_integrity`: a note body update may not orphan a non-rejected link's key;
- `cms_rekey_topic_note`: the loader's N1 rename path. It moves links from a replaced key to the new key and writes the body in one transaction;
- `cms_review_content_card_link`: the link review RPC (`pending → verified | rejected`, `verified → rejected`), with status CAS, a reason required to reject, section re-validation on verify, and an `admin_audit_logs` row.

Both RPCs are `SECURITY DEFINER` and executable by `service_role` only. RLS and table grants are untouched, and every existing link keeps `section_key = NULL`.

Expected effect on live: none visible. There are no `topic_note` cards yet, so nothing gets a section key, and the one existing verified strategy link is unchanged. No learner surface changes.

Commands are for PowerShell 5.1. Set these first:
- `$env:CCP_DB_URL`: the Session pooler URI from the dashboard Connect panel, verbatim. The direct host is IPv6-only.
- `$env:CCP_API_BASE` and `$env:CCP_ADMIN_JWT`: for the API check in step 4. `Set-CcpToken` sets both.
- `$env:NEXT_PUBLIC_SUPABASE_URL` and `$env:SUPABASE_SERVICE_ROLE_KEY`: for the link-script dry run in step 3.

## 1. Apply

1. Dry run. The pending list must show `341_notes_2_card_link_section_key.sql` and nothing unexpected. If `340_notes_1_topic_note_body.sql` is also listed, apply and validate it first with `docs/runbooks/notes-1.md`.

   ```powershell
   npx supabase@3.5.0 db push --db-url "$env:CCP_DB_URL" --dry-run
   ```

2. Push. The migration is a single transaction: if any statement fails, nothing is applied. Record the error and stop.

   ```powershell
   npx supabase@3.5.0 db push --db-url "$env:CCP_DB_URL"
   ```

3. Reload the PostgREST schema cache, so the two new RPCs become callable:

   ```powershell
   psql "$env:CCP_DB_URL" -c "notify pgrst, 'reload schema';"
   ```

## 2. Catalog validation

```powershell
psql "$env:CCP_DB_URL" -v ON_ERROR_STOP=1 -f app/supabase/validation/validate_notes_2.sql
```

All seven rows must read `PASS`:

| Assertion | Meaning |
|---|---|
| V1 | `content_card_links.section_key` (`text`, nullable) exists. |
| V2 | `content_card_links_section_key_format_chk` exists and carries the N1 key pattern. |
| V3 | Both triggers exist and are enabled. |
| V4 | `cms_review_content_card_link` and `cms_rekey_topic_note` exist. |
| V5 | Both RPCs are `SECURITY DEFINER`. |
| V6 | `EXECUTE` on both RPCs is granted to `service_role` only. `anon`, `authenticated` and `PUBLIC` are refused. |
| V7 | No link carries a `section_key` yet. This is the pre-load state. |

## 3. Link-script dry run against live (read-only)

Run this from the repo root with the backend requirements installed (`pip install -r app/backend/requirements.txt`). **Do not pass `--live`.** Creating real links is SUBJ-OPS-1, after notes and MCQs are loaded.

```powershell
python scripts/link_topic_note_questions.py --json
Remove-Item Env:SUPABASE_SERVICE_ROLE_KEY
```

Expected: `no questions carry metadata.source_note — 0 rows planned`, then `DRY RUN — nothing was written.` with exit code `0`. No `topic_note` cards or source-noted MCQs are loaded yet.

If rows are planned, some authored questions already name a note. Record the plan and its `workbench/reports/link_topic_note_questions_<UTC>.json`. Any `blocked` row is expected while no `topic_note` card is loaded: the reason will be `card ... not found`. A Python traceback, or any write, is a failure.

## 4. Link review API (list only)

The review path is `POST $env:CCP_API_BASE/api/admin/content-studio/content-card-links/{id}/review`. It needs `content_studio.review`, and its body is `{expected_status, new_status, reason?}`. There is nothing to review on live yet, so **exercise only the list endpoint**. The list needs `content_studio.author`/`review` or `exam_intelligence.manage`/`review`.

```powershell
$h = @{ Authorization = "Bearer $env:CCP_ADMIN_JWT" }
$all  = Invoke-RestMethod -Method Get -Headers $h -Uri "$env:CCP_API_BASE/api/admin/content-studio/content-card-links?limit=50"
$keyed = Invoke-RestMethod -Method Get -Headers $h -Uri "$env:CCP_API_BASE/api/admin/content-studio/content-card-links?has_section_key=true"
$all.total; $all.items | Format-Table id, card_code, content_type, section_key, reviewer_status, relevance
$keyed.total
```

Pass:
- `$all` lists only strategy links (today one, `reasoning_strategy`, `verified`), each with `section_key` and `section_title` empty, and no `body` field on any item;
- `$keyed.total` is `0`.

A `404` with `admin.study_os.enabled is off` means the admin flag is off on that deployment; record it and stop. A `403` means the token lacks the permission.

For reference only, **do not run this on live now**. Once links exist, a review call looks like this:

```powershell
$body = @{ expected_status = "pending"; new_status = "verified" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Headers $h -ContentType "application/json" `
  -Uri "$env:CCP_API_BASE/api/admin/content-studio/content-card-links/<LINK_ID>/review" -Body $body
```

To reject, send `new_status = "rejected"` with a `reason` of 8–500 characters. The responses are:
- `409`: the link's status changed since it was read;
- `422`: an illegal transition, a missing reason, or a `section_key` that is no longer in the card body;
- `404`: an unknown link.

## 5. Record

Write one immutable evidence record under `docs/operator-validation/evidence/`. It holds:
- the dry-run pending list;
- the seven validation rows;
- the link-script plan output and its report JSON;
- the two list-endpoint results.

Then append the record to gate `notes-2` in `docs/operator-validation/registry.json`, set the status, regenerate `INDEX.md` and run:

```powershell
node --test scripts/__tests__/operator-validation.test.js
node scripts/operator-validation.js --check
```

Do not mark the gate passed from code inspection or unit tests alone.
