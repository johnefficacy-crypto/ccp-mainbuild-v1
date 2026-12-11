# NOTES-1 — topic-note body on content_cards (migration 340)

Use this runbook (gate `notes-1`, OPS-NOTES-1) to apply and validate migration `340_notes_1_topic_note_body.sql`, which implements decision N4-b. The migration adds `content_cards.body jsonb` and `content_cards.body_schema text`. It also adds the `content_cards_body_envelope_chk` CHECK and a `topic_note -> note` branch on `content_cards_subtype_valid`. RLS, grants, the `is_active` default (`true`) and the `cms_*` RPCs are untouched.

Expected effect: all existing cards stay valid, since every one has `body IS NULL`. A `topic_note` card can only be stored with a `ccp.topic_note/v1` object body. No learner surface changes.

Commands are for PowerShell 5.1. Placeholders:
- `<SESSION_POOLER_URI>`: the Session pooler URI from the dashboard Connect panel, verbatim. The direct host is IPv6-only.
- `<SUPABASE_URL>` and `<SERVICE_ROLE_KEY>`: needed for the loader dry run only.

## 1. Apply

1. Dry run. The pending list must show `340_notes_1_topic_note_body.sql` and nothing unexpected:

   ```powershell
   npx supabase@3.5.0 db push --remote --dry-run
   ```

2. Push. Migrations are applied only through `db push --remote`; see `reg-fix-1-out-of-band-apply`. The migration is a single transaction: if any statement fails, nothing is applied. Record the error and stop.

   ```powershell
   npx supabase@3.5.0 db push --remote
   ```

3. Reload the PostgREST schema cache:

   ```powershell
   psql "<SESSION_POOLER_URI>" -c "notify pgrst, 'reload schema';"
   ```

## 2. Catalog validation

```powershell
psql "<SESSION_POOLER_URI>" -v ON_ERROR_STOP=1 -f app/supabase/validation/validate_notes_1.sql
```

All four rows must read `PASS`:

| Assertion | Meaning |
|---|---|
| N1 | `content_cards.body` (`jsonb`) and `content_cards.body_schema` (`text`) exist. |
| N2 | `content_cards_body_envelope_chk` exists and names `ccp.topic_note/v1`. |
| N3 | `content_cards_subtype_valid` has the `topic_note` branch and still names `quant_heuristic` and `reasoning_strategy`. |
| N4 | No row violates the envelope rule. The rule is re-evaluated row by row, not trusted from the constraint. |

## 3. Loader dry run against live (read-only)

Run this from the repo root with the backend requirements installed (`pip install -r app/backend/requirements.txt`). It validates the fixture, resolves its subject and topic against live `subjects`/`topics`, prints the plan and writes nothing. **Do not pass `--live`.** Loading real notes is SUBJ-OPS-1.

```powershell
$env:NEXT_PUBLIC_SUPABASE_URL  = "<SUPABASE_URL>"
$env:SUPABASE_SERVICE_ROLE_KEY = "<SERVICE_ROLE_KEY>"
python scripts/load_topic_notes.py app/backend/tests/content/fixtures/topic_note/fin-tvm-annuities.json --today 2026-12-01 --json
Remove-Item Env:SUPABASE_SERVICE_ROLE_KEY
```

The output must end with `DRY RUN — nothing was written.` and show one row `fin-tvm-annuities` with action `insert`. Either of these is also a pass, provided the reason is stated clearly and nothing was written:
- the row is `blocked` with a resolution reason, such as `subject 'finance' not found` or `topic 'Time Value of Money' not found`;
- the run exits `1` with `N blocked row(s). Nothing was written.`

That only means the live taxonomy has no `finance` subject or `Time Value of Money` topic yet. Record the reason in the evidence. A Python traceback, or any write, is a failure.

Confirm that nothing was written:

```powershell
psql "<SESSION_POOLER_URI>" -c "select count(*) from public.content_cards where content_type = 'topic_note';"
```

Pass: `0`.

## 4. Record

Write one immutable evidence record under `docs/operator-validation/evidence/`. It holds:
- the dry-run pending list;
- the four validation rows;
- the loader plan output and its `workbench/reports/load_topic_notes_<UTC>.json` contents;
- the zero-count query.

Then append the record to gate `notes-1` in `docs/operator-validation/registry.json`, set the status, regenerate `INDEX.md` and run:

```powershell
node --test scripts/__tests__/operator-validation.test.js
node scripts/operator-validation.js --check
```

Do not mark the gate passed from code inspection or unit tests alone.
