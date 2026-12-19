# Operator validation evidence — NOTES-1 topic-note body on content_cards (migration 340)

Do not store access tokens, cookies, API keys, authorization headers, passwords, or unnecessary personal data.

## Record

| Field | Value |
|---|---|
| Gate ID | `notes-1` |
| Result | `passed` |
| Environment | `production` (live Supabase project) |
| Frontend deployment SHA | `n/a` (schema-only migration; no learner surface changes) |
| Backend deployment SHA | `n/a` (schema-only migration; loader run from the repo, dry run only) |
| Database migration maximum | not captured |
| Operator | John (product owner / operator) |
| Started at (UTC) | not captured |
| Completed at (UTC) | `2026-12-12` (loader plan report `load_topic_notes_20261212T070215Z.json`; zero-count check 2026-12-12) |

## Preconditions

- Migration `app/supabase/migrations/340_notes_1_topic_note_body.sql` on main (PR #1342).
- Runbook: `docs/runbooks/notes-1.md`.
- Validation script: `app/supabase/validation/validate_notes_1.sql`.
- Pre-push constraint check (`pg_constraint` on `public.content_cards`): `content_cards_subtype_valid` existed live, with exactly the 291 branches `quant_heuristic` (`shortcut`, `standard_method`, `trap`, `estimation`) and `reasoning_strategy` (`approach`, `pattern`, `elimination`, `diagram_method`, `set_method`, `trap`), then `ELSE true`. The other constraints were `content_cards_content_type_check`, `content_cards_reviewer_status_check` and `content_cards_scope_present`.

## Execution record

### 1.1 Dry run

Not captured. The push output below lists only `340_notes_1_topic_note_body.sql`.

### 1.2 Push

```
Applying migration 340_notes_1_topic_note_body.sql...
Finished supabase db push.
```

### 1.3 Schema reload

`notify pgrst, 'reload schema'` returned `NOTIFY`.

### 2. Catalog validation (`app/supabase/validation/validate_notes_1.sql`)

```
 N1 content_cards.body jsonb and body_schema text exist            | PASS | body jsonb, body_schema text
 N2 content_cards_body_envelope_chk exists                         | PASS | present, names ccp.topic_note/v1
 N3 content_cards_subtype_valid has topic_note (291 branches kept) | PASS | topic_note, quant_heuristic, reasoning_strategy present
 N4 no row violates the body envelope rule                         | PASS | 0 violating rows
```

Result: PASS (all four rows).

### 3. Loader dry run against live (read-only)

Fixture `app/backend/tests/content/fixtures/topic_note/fin-tvm-annuities.json`, `--today 2026-12-01 --json`. This is an allowed outcome under the runbook:

```
=== load_topic_notes — DRY RUN ===
card_code          action   subject  topic  microtopic  words  est_minutes
fin-tvm-annuities  blocked  finance  -      -           368    3
    blocked: topic 'Time Value of Money' not found
plan report: workbench/reports/load_topic_notes_20261212T070215Z.json
1 blocked row(s). Nothing was written.
```

- Reason: the live taxonomy holds time value of money as the microtopic `Time value of money and the Rule of 72` under the topic `Financial Concepts & Analysis`, not as a topic named "Time Value of Money".
- Plan report contents (`workbench/reports/load_topic_notes_20261212T070215Z.json`): not captured.

Result: PASS (allowed `blocked` outcome; nothing written).

### 3. Zero-count check

`select count(*) from public.content_cards where content_type = 'topic_note';` returned `count = 0` (2026-12-12).

Result: PASS.

## Defects found

None.

## Defects fixed

None.

## Disposition

NOTES-1 (migration 340) passed on production. The push finished cleanly, N1–N4 all read `PASS`, the loader dry run ended in the runbook's allowed `blocked` outcome with nothing written, and the zero-count check returned `0`.

No further action on this gate.

## Registry update

- Registry gate ID: `notes-1`
- New status: `passed`
- Next review timestamp: `terminal`
- Defect IDs added/fixed: none
- Added evidence path: `docs/operator-validation/evidence/2026-12-12-notes-1-topic-note-body-validation.md`
