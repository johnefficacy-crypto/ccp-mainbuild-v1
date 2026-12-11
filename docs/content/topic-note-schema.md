# Topic notes — `ccp.topic_note/v1`

A topic note is an authored revision note for one topic (optionally one microtopic). It is stored as one `content_cards` row with `content_type = 'topic_note'`, `card_subtype = 'note'`, `body_schema = 'ccp.topic_note/v1'` and the whole note in `body` (migration `340_notes_1_topic_note_body.sql`, decision N4-b).

| What | Where |
|---|---|
| Schema (the only copy) | `app/backend/app/content/schemas/topic_note.v1.json` (JSON Schema draft 2020-12) |
| Validator (the only implementation) | `app/backend/app/content/topic_note_validator.py` |
| Validator CLI (thin wrapper) | `scripts/validate_topic_note.py` |
| Loader | `scripts/load_topic_notes.py` |
| Example note | `app/backend/tests/content/fixtures/topic_note/fin-tvm-annuities.json` |

The validator runs before every write. The database `CHECK` only guarantees the envelope (a JSON object under the right `body_schema`); the schema and the semantic rules are enforced in the backend.

## Authoring rules

### Section keys (N1)

- Every section has an authored `key` matching `^[a-z][a-z0-9-]{1,63}$`, unique within the note. It is the DOM anchor `#s-<key>` and the target that links and MCQs point at.
- **Once the card is verified, a key is immutable.** Change the title and the blocks freely; do not change the key.
- To rename or merge a key, give the new section `replaces: ["old-key"]`. The old key must no longer be a live section, and a key can be replaced only once. Links to the old key are rewritten in the same transaction (NOTES-2).
- When a note is re-loaded, every section key in the stored body must still exist or be named in some section's `replaces[]`. Otherwise the loader refuses the update.

### Remember items (N2)

`remember` holds 3–8 items, each one fact that can be used directly as a recall prompt:

```json
{ "key": "due-factor",
  "prompt": "How do you convert an ordinary annuity value into an annuity-due value?",
  "answer": "Multiply by (1 + r).",
  "section_key": "annuity-due" }
```

- `key` is unique within the note and has the same format as a section key.
- `prompt` is at most 25 words and `answer` at most 40.
- `section_key` is optional and must name a section in the note.
- Removing a remember key is allowed, but the validator warns that scheduled recall items for it will be cancelled.

### Figures and staleness

A `figures` block holds dated facts such as policy rates or limits. Each item carries `as_of`, `revised_at` and `stale_by`:

- It is an error if `stale_by` is before `as_of`, or `revised_at` is before `as_of`.
- Once `stale_by` is in the past, the validator warns and the figure shows "re-check" until it is revised. Revising means updating `value`, `as_of`, `revised_at` and a new `stale_by`, then re-loading the note, which returns it to review.
- `--today YYYY-MM-DD` fixes "today" for reproducible checks.

### Other limits

- `one_line` is at most 35 words. In a confusion pair, each definition is at most 25 words and the difference at most 20.
- Table rows must have as many cells as there are columns.
- Length: under 700 words is a "too thin" warning, over 4000 is a "consider splitting" warning, and over 7000 is an error.
- `est_minutes` must be within 25% (or 2 minutes) of `words / 150`. If it is absent, the validator warns and computes it.
- `svg_figure` uses a strict element and attribute allowlist. A `viewBox` is required; scripts, external links, `style` and event handlers are not allowed.
- `provenance: "ai_drafted"` produces a warning. Such a note never publishes until it has been reviewed.

## Validate

```bash
python scripts/validate_topic_note.py path/to/notes/ --today 2026-12-01
python scripts/validate_topic_note.py note.json --previous stored-note.json   # key immutability check
python scripts/validate_topic_note.py notes/ --mcqs mcqs.json                 # source_note links
```

Exit codes: `0` means no errors (warnings are allowed), `1` means errors, and `2` means a usage error or unreadable input. JSON files whose `schema` is not `ccp.topic_note/v1` are skipped.

## Load

The loader reads `NEXT_PUBLIC_SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY`, the same service-role pattern as `scripts/regenerate_exam_coverage.py`.

```bash
python scripts/load_topic_notes.py path/to/notes/            # dry run (default): validate, resolve, plan, reads only
python scripts/load_topic_notes.py path/to/notes/ --json     # also writes workbench/reports/load_topic_notes_<UTC>.json
python scripts/load_topic_notes.py path/to/notes/ --live     # write
```

1. **Validate.** If any note fails, the loader exits 1 without touching the database.
2. **Resolve (reads only).**
   - `subject` must equal `subjects.slug`.
   - `topic_ref.topic_id` must belong to that subject. Otherwise `topic_ref.topic_name` is matched, case-insensitive and trimmed, against the subject's macro topics (`parent_topic_id IS NULL`).
   - `microtopic_name` or `microtopic_id`, and each `sections[].topic_ref`, must resolve to a child of that topic.
   - No match, or more than one match, is an error.
   - The resolved ids are written into the stored copy of the body. Source files are never modified.
3. **Plan.** Each card is `insert`, `update`, `unchanged` or `blocked`. An update is blocked if the card:
   - belongs to another `content_type`;
   - is active;
   - has `reviewer_status` other than `pending` or `needs_correction`;
   - or drops a stored section key without `replaces[]`.
4. **Write.** With `--live`, the loader writes only if no row is blocked. Each note is written separately.

## Publishing (D7)

A loaded note is **never** live:

1. The loader inserts it with `is_active = false` and `reviewer_status = 'pending'`. `is_active` is set explicitly because the column default is `true`; a test pins this.
2. A reviewer verifies it in Content Studio (`cms_review_content_card`).
3. A separate activation authority activates it (`cms_activate_content_card`).

The loader never reviews, activates or writes `content_card_links`. To revise a live note, deactivate it and reopen it for correction (`needs_correction`), then re-load it. It then goes back through review and activation.

`GET /api/admin/content-studio/content-cards/{id}` (admin only) returns `body` and `body_schema`. The Library list never returns them. Learner delivery is out of scope until NOTES-3, and the Solution Strategy readers filter on their own `content_type`, so a linked note never appears there.
