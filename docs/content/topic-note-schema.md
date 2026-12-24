# Topic notes — `ccp.topic_note/v1`

A topic note is an authored revision note for one topic (optionally one microtopic). It is stored as one `content_cards` row with `content_type = 'topic_note'`, `card_subtype = 'note'`, `body_schema = 'ccp.topic_note/v1'` and the whole note in `body` (migration `340_notes_1_topic_note_body.sql`, decision N4-b).

| What | Where |
|---|---|
| Schema (the only copy) | `app/backend/app/content/schemas/topic_note.v1.json` (JSON Schema draft 2020-12) |
| Validator (the only implementation) | `app/backend/app/content/topic_note_validator.py` |
| Validator CLI (thin wrapper) | `scripts/validate_topic_note.py` |
| Loader | `scripts/load_topic_notes.py` |
| Hold check before activation | `scripts/topic_note_holds.py` |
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

### Images (NOTES-IMG-1)

An `image` block is a small photo or map that supports the text. It was added to `ccp.topic_note/v1` without a version change: it is a new optional block type, and every note written before it is still valid.

| Field | Required | Meaning |
| --- | --- | --- |
| `key` | yes | Unique among the note's figure, `svg_figure` and image keys. |
| `asset` | yes | Storage path of the full image. Always `notes/<card_code>/<key>.webp`; a URL is rejected. The thumbnail is the sibling `notes/<card_code>/<key>.thumb.webp`. |
| `alt` | yes | Describes the image for a reader who cannot see it. |
| `caption` | yes | What to notice. |
| `credit` | yes | The body the image comes from. |
| `width`, `height` | yes | Pixels of the full image (width at most 1,280). The page reserves this space before the image loads. |
| `kind` | yes | `photo` or `map`. |
| `source_url`, `licence` | no | Where it was taken from (`https://` only) and under what terms. `source_url` is kept for reviewers and never sent to learners. |

- Files live in the private storage bucket `topic-note-media` (migration 365), written only by the service role. Learners never get a public URL: the topic page asks `GET /api/study/topics/{topic_id}/note/media/{card_code}/{key}`, which checks the same things the page does (the topic is in the learner's plan, the note is verified and active) and returns signed URLs that expire within ten minutes.
- Two WebP files per image: a thumbnail (at most 480 px wide and 60 KB) and a full image (at most 1,280 px wide and 300 KB). `workbench/notes-gen/prepare_media.py` produces both from a folder's `credits.csv` and adds the block to the note.
- Images are part of the note and follow its review: the loader stores them with the body as `pending`, and editing them means re-loading the note.
- UPSC Mains notes count `image` blocks towards the visual allowance (`workbench/notes-gen/check_mains.py`).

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
   - Each `image` block's file and its thumbnail must already be in the `topic-note-media` bucket, within the size limits. If one is missing, too large, or storage cannot be read, the row is blocked and nothing is written. Upload the files first.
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

**Holds.** A drafts folder may carry `hold.txt` (facts awaiting the fact check) and `hold-visuals.txt` (a requested photo or map that does not exist yet), one `card_code` per line. The loader does not read them, because a held note may be loaded, and neither does Content Studio, so run the hold check before step 3 and activate only what it calls free:

```bash
python scripts/topic_note_holds.py workbench/drafts/notes/upsc-mains-*                  # counts, and every held note with its reason
python scripts/topic_note_holds.py workbench/drafts/notes/upsc-mains-* --codes          # only the free card_codes
python scripts/topic_note_holds.py workbench/drafts/notes/upsc-mains-* --check CODE     # exit 1 if any code is held or unknown
```

It reads files only. To release a note, delete its line from the list. A missing list, or an entry that matches no note, stops the run.

The loader never reviews or activates a card and never creates, verifies or rejects a link. Its only link change is the N1 rename described under [Links and Fix matching](#links-and-fix-matching). To revise a live note, deactivate it and reopen it for correction (`needs_correction`), then re-load it. It then goes back through review and activation.

`GET /api/admin/content-studio/content-cards/{id}` (admin only) returns `body` and `body_schema`. The Library list never returns them. Learner delivery is out of scope until NOTES-3, and the Solution Strategy readers filter on their own `content_type`, so a linked note never appears there.

## Links and Fix matching

NOTES-2 (migration 341, decision N4-c) links questions to the note section that teaches them. NOTES-4 will use these links to show "Read the fix" next to a wrong answer. Nothing learner-facing reads them yet.

### Authoring `source_note`

An authored MCQ names its section in the bank question's metadata, which the mock importer merges as-is:

```json
"metadata": { "source_note": { "card_code": "fin-tvm-annuities", "section_key": "rates" } }
```

`card_code` must name a `topic_note` card, and `section_key` must be one of that card's `sections[].key`.

### Creating links

```bash
python scripts/link_topic_note_questions.py            # dry run (default): reads only
python scripts/link_topic_note_questions.py --json     # also writes workbench/reports/link_topic_note_questions_<UTC>.json
python scripts/link_topic_note_questions.py --live     # write
```

The script plans one row per source-noted question:

| Action | When |
|---|---|
| `insert` | No link exists yet for this question and card. |
| `update` | A **pending** link exists with a different key. |
| `unchanged` | The link already carries this key. |
| `blocked` | Any of: the card is not found; the card is not a `topic_note`; the key is not in its body; `source_note` is malformed; a verified or rejected link carries a different key; an existing card-level link (`section_key` null) would be touched. |

The script writes only when nothing is blocked. New links are `relevance = 'primary'`, `reviewer_status = 'pending'`. The script never verifies a link and never touches a link whose `section_key` is null.

The database refuses a `section_key` that is not a section of a `topic_note` card (guard trigger). It also refuses a note body update that would remove a key a non-rejected link still uses (integrity trigger).

### Renaming a section (N1)

A section key is immutable. To rename one, the new section declares `replaces: ["old-key"]`. When the loader updates a card whose stored body has `old-key`, it calls `cms_rekey_topic_note` instead of a plain update. That one transaction moves every link on `old-key` to the new key and writes the new body.

Review state is not changed, so a verified link stays verified on the renamed section. Removing a key without `replaces[]` is refused by the loader, and by the integrity trigger if anything still links to it.

### Review flow

A link is delivered only once it is **verified**. Review goes through Content Studio, which calls `cms_review_content_card_link`. Its `EXECUTE` is granted to `service_role` only.

```
GET  /api/admin/content-studio/content-card-links?card_id=&status=&has_section_key=&limit=&offset=
POST /api/admin/content-studio/content-card-links/{id}/review   {expected_status, new_status, reason?}
```

- The list needs a Content Studio read permission. It returns each link with its `card_code`, `section_key` and `section_title`, never the card body.
- The review needs `content_studio.review`.
- Allowed transitions: `pending → verified | rejected` and `verified → rejected`. Rejecting needs a reason of 8–500 characters.
- A link with a `section_key` can be verified only while that key is still a section of its card.
- A changed status since the client's read returns `409`. Every transition writes an `admin_audit_logs` row (`content_card_link_status_transition`).
- There is no admin UI yet; it is endpoint only.

### Fix matching and `match` labels

`app.study_os.note_fixes.notes_for_questions(supabase, question_ids)` returns up to three results per question. Each holds `card_id`, `card_code`, `topic_id`, `microtopic_id`, `title`, `section_key`, `section_title` and `match`. A card counts only if it is a **verified, active** `topic_note`.

- **`match: "link"`.** A verified link from the question to the card. `section_key` is the link's key (null for a card-level link), and `section_title` is that section's title.
- **`match: "topic"`.** The fallback, used only when the question has no link result. The order of preference is:
  1. a card whose `microtopic_id` equals the question's microtopic;
  2. a card whose `topic_id` equals the question's topic.

  Inside the card, the section whose `topic_ref.microtopic_id` equals the question's microtopic is chosen. Otherwise `section_key` is null, which is a card-level match.

Results are ordered link first, then same-microtopic, then same-topic, then `card_code`. The reader makes a constant number of batched reads, whatever the number of questions. It never returns `body` or any review field.

