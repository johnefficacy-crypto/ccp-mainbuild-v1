# Operator validation evidence — NOTES-2 question to note-section links and link review (migration 341)

Do not store access tokens, cookies, API keys, authorization headers, passwords, or unnecessary personal data.

## Record

| Field | Value |
|---|---|
| Gate ID | `notes-2` |
| Result | `passed` |
| Environment | `production` (live Supabase project; deployed Render backend after PR #1347 merged) |
| Frontend deployment SHA | `n/a` (no learner surface changes) |
| Backend deployment SHA | not captured |
| Database migration maximum | not captured |
| Operator | John (product owner / operator) |
| Started at (UTC) | `2026-12-12` (dry run; exact time not captured) |
| Completed at (UTC) | `2026-12-12` (link-script plan report `link_topic_note_questions_20261212T080711Z.json`; list-endpoint calls after the Render deploy) |

## Preconditions

- Migration `app/supabase/migrations/341_notes_2_card_link_section_key.sql` on main (PR #1347).
- Depends on gate `notes-1` (migration 340), passed 2026-12-12.
- Runbook: `docs/runbooks/notes-2.md`.
- Validation script: `app/supabase/validation/validate_notes_2.sql`.

## Execution record

### 1.1 Dry run (2026-12-12)

```
Would push these migrations:
 • 341_notes_2_card_link_section_key.sql
```

### 1.2 Push

```
Applying migration 341_notes_2_card_link_section_key.sql...
Finished supabase db push.
```

### 1.3 Schema reload

`NOTIFY`.

### 2. Catalog validation (`app/supabase/validation/validate_notes_2.sql`)

```
 V1 content_card_links.section_key text (nullable) exists       | PASS | present
 V2 content_card_links_section_key_format_chk exists            | PASS | present, N1 key pattern
 V3 guard and integrity triggers exist and are enabled          | PASS | content_card_links_section_key_guard, content_cards_section_key_integrity
 V4 cms_review_content_card_link and cms_rekey_topic_note exist | PASS | both present
 V5 both RPCs are SECURITY DEFINER                              | PASS | security definer
 V6 EXECUTE on both RPCs is granted to service_role only        | PASS | service_role only (anon, authenticated, PUBLIC refused)
 V7 no link carries a section_key yet (pre-load state)          | PASS | 0 links with section_key
```

Function privilege check (`pg_proc` with `has_function_privilege`):

```
           proname            | prosecdef | anon_x | auth_x | svc_x
 cms_rekey_topic_note         | t         | f      | f      | t
 cms_review_content_card_link | t         | f      | f      | t
```

Result: PASS (all seven rows).

### 3. Link-script dry run against live (read-only)

`scripts/link_topic_note_questions.py --json`:

```
=== link_topic_note_questions — DRY RUN ===
no questions carry metadata.source_note — 0 rows planned
plan report: workbench/reports/link_topic_note_questions_20261212T080711Z.json
DRY RUN — nothing was written. Re-run with --live to write.
```

- Plan report contents (`workbench/reports/link_topic_note_questions_20261212T080711Z.json`): not captured.

Result: PASS (0 rows planned; nothing written).

### 4. Link review API (list only)

Deployed backend after #1347 merged, admin token.

- The first attempt returned 404 before the Render deploy completed. After the deploy, the call returned 200. The existing `content-cards` list returned `total = 2` on the same deploy.
- `GET /api/admin/content-studio/content-card-links?limit=50` → `total = 1`:
  - `id 11110000-0000-0000-0000-0000000d5301`
  - `card_code RS-SSC-CODING-LETTERSHIFT`
  - `content_type reasoning_strategy`
- `GET …/content-card-links?has_section_key=true` → `total = 0`
- Items exposing a `body` field: `0`
- The review POST was not exercised, because there are no links to review live (as the runbook specifies).

Result: PASS.

## Defects found

None.

## Defects fixed

None.

## Disposition

NOTES-2 (migration 341) passed on production. The push finished cleanly, V1–V7 all read `PASS`, both RPCs are SECURITY DEFINER with EXECUTE for `service_role` only, the link-script dry run planned 0 rows with nothing written, and the content-card-links list endpoint returned 200 on the deployed backend.

No further action on this gate.

## Registry update

- Registry gate ID: `notes-2`
- New status: `passed`
- Next review timestamp: `terminal`
- Defect IDs added/fixed: none
- Added evidence path: `docs/operator-validation/evidence/2026-12-12-notes-2-card-link-section-key-validation.md`
