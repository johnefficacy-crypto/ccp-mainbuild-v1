## Summary
- Adds a versioned, schema-validated note body to `content_cards`, so authored topic notes can be stored as `content_type='topic_note'` cards (decision N4-b). The change has three parts: migration 340, a single backend validator (Q1), and a dry-run-by-default loader that inserts cards inactive and pending (D7).
- This is the storage half of the revision-notes plan. Link loading (NOTES-2) and learner rendering (NOTES-3) build on it.

## Problem / Gap Addressed
- `content_cards` had no place for a structured note: sections with authored keys, nested blocks, dated figures and SVG figures. The OPS-NOTES-0 census (2026-12-08) confirmed there is no body column and that `is_active` defaults to `true`.
- The SUBJ-SCHEMA-2 validator existed only as an untracked draft, with no single canonical copy that ships with the backend.
- Affected flow: the Content Studio admin read of content cards. No learner flow changes.

## Implemented in This PR
- [x] Migration `340_notes_1_topic_note_body.sql`:
  - adds `body jsonb` and `body_schema text`;
  - adds `content_cards_body_envelope_chk`;
  - adds the `topic_note -> note` branch to `content_cards_subtype_valid`, keeping the 291 branches verbatim (diff below).
- [x] `app/backend/app/content/` holds the only `topic_note.v1.json` and `topic_note_validator.py`, ported unchanged. `scripts/validate_topic_note.py` is a thin CLI over it with no validation logic.
- [x] `scripts/load_topic_notes.py`. It:
  - validates every file first, all-or-nothing, before any DB access;
  - resolves subject, topic, microtopic and section scopes with reads only;
  - plans each card as insert, update, unchanged or blocked;
  - writes only with `--live` and only when nothing is blocked;
  - inserts `is_active=false` and `reviewer_status='pending'`;
  - never reviews, activates or writes links.
- [x] Content Studio API:
  - `topic_note` is added to `_CARD_TYPES`;
  - `GET /content-cards/{id}` returns `body` and `body_schema`;
  - the list now projects an explicit column list without them.
- [x] Learner isolation is pinned. Readers already filter by `content_type`, so no learner code changed. Mutation check: removing the quant reader's filter fails 2 of the 4 isolation tests.
- [x] Docs (`docs/content/topic-note-schema.md`), runbook (`docs/runbooks/notes-1.md`), read-only validation SQL (`app/supabase/validation/validate_notes_1.sql`), and gate `notes-1` (`validation_pending`, review by 2026-12-16).

## Remaining Work / Intentionally Deferred
- `content_card_links.section_key` and the link loader: NOTES-2.
- Learner endpoint and page, and the admin body renderer: NOTES-3.
- Activating or reviewing cards, and loading real notes into live: SUBJ-OPS-1.
- Operator apply and validation of migration 340 (OPS-NOTES-1). Gate `notes-1` stays `validation_pending` until the runbook evidence is recorded.
- `docs/status/corpus-readiness.md` is not regenerated; see the opt-out line at the end.

## Preflight findings

**P3: deploy layout**
- There is no `render.yaml`.
- Backend CI (`.github/workflows/ci.yml`, job `backend`) runs with `working-directory: app/backend` and `pytest -q --cov=app --cov-fail-under=60`. It collects everything under `app/backend/tests`, so the new tests are in `tests/content/`, `tests/scripts/`, `tests/study_os/` and `tests/exam_intelligence/`.
- Repo-root scripts import backend code with `sys.path.insert(0, ROOT / "app" / "backend")` (as in `scripts/regenerate_exam_coverage.py`). Both new scripts use that pattern.
- Backend tests load repo-root scripts with `importlib.util.spec_from_file_location` (as in `tests/scripts/test_corpus_readiness_report.py`).
- `jsonschema==4.23.0` is already in `requirements.txt`, so there is no requirements change.

**P5: subjects and topics** (migration 029)
- `subjects.slug` is `text not null unique`; `note.subject` is matched against it.
- `topics` has `subject_id`, `parent_topic_id` and `level`, where `level` is one of `topic`, `microtopic` or `concept`.
- A macro topic is one with `parent_topic_id IS NULL`. A microtopic is a child row with `parent_topic_id` equal to the topic id.

**P6: service-role script pattern**
- Modelled on `scripts/regenerate_exam_coverage.py`. It imports `app.db.supabase_client.get_supabase_admin` lazily (env `NEXT_PUBLIC_SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY`), is a dry run by default, writes with `--live`, and exits 2 with an `ERROR:` line on environment failure.
- `--help` needs no credentials or network.

**P7: migration number**
- 340 is `MAX(main)+1`.
- `.github/workflows/migration-numbers.yml` requires new migrations to be contiguous from the max on main, which is `339_spine_2_mock_review_mastery.sql`, so 336 would have failed with `expected migration 340, got 336`. The owner confirmed 340.

## Subtype CHECK: 291 vs 340
```diff
--- 291
+++ 340
@@ -4,6 +4,8 @@
       card_subtype in ('shortcut', 'standard_method', 'trap', 'estimation')
     when 'reasoning_strategy' then
       card_subtype in ('approach', 'pattern', 'elimination', 'diagram_method', 'set_method', 'trap')
+    when 'topic_note' then
+      card_subtype = 'note'
     else true
   end
 )
```

## Files Changed
| File | Reason |
|---|---|
| `app/supabase/migrations/340_notes_1_topic_note_body.sql` | Body columns, envelope CHECK, subtype branch |
| `app/supabase/validation/validate_notes_1.sql` | Read-only PASS/FAIL catalog proof (N1–N4) |
| `app/backend/app/content/__init__.py` | New pure content package |
| `app/backend/app/content/schemas/topic_note.v1.json` | The single canonical schema (moved unchanged) |
| `app/backend/app/content/topic_note_validator.py` | The single validator implementation (ported unchanged) |
| `app/backend/app/api/content_studio.py` | `topic_note` card type; detail returns body; list has an explicit projection without body |
| `scripts/validate_topic_note.py` | Thin CLI over the backend module |
| `scripts/load_topic_notes.py` | Loader: validate → resolve → plan → `--live` write |
| `app/backend/tests/content/test_topic_note_validator.py` | 52 ported tests + CLI smoke |
| `app/backend/tests/content/fixtures/topic_note/fin-tvm-annuities.json` | Valid fixture note |
| `app/backend/tests/scripts/test_load_topic_notes.py` | Loader pins a–i plus resolution, report and `--help` |
| `app/backend/tests/study_os/test_topic_note_learner_isolation.py` | `topic_note` never reaches Solution Strategy payloads |
| `app/backend/tests/exam_intelligence/test_content_studio_topic_note.py` | Admin API: type, detail body, list without body |
| `docs/content/topic-note-schema.md` | Authoring rules, validator and loader commands, D7 |
| `docs/runbooks/notes-1.md` | OPS-NOTES-1 apply and validate steps |
| `docs/operator-validation/registry.json`, `INDEX.md` | Gate `notes-1` (`validation_pending`) |
| `workbench/reports/NOTES-1_pr_body.md` | This PR body draft |

## API Contracts Touched
- `GET /api/admin/content-studio/content-cards/{id}` now also returns `body` and `body_schema`. They are `null` for non-note cards.
- `GET /api/admin/content-studio/content-cards` selects an explicit column list: every 291 column, without `body` or `body_schema`. Response fields are unchanged for existing types.
- `content_type=topic_note` is accepted as a known type with subtype `note`.
- No learner endpoint changes.

## UI States Covered
- N/A: backend, migration and tooling only. The admin body renderer is NOTES-3.

## Accessibility Checklist
- [ ] N/A: no UI change.

## E2E Impact
- [x] I checked whether this change affects the critical E2E flows in `app/frontend/e2e/`.
- Flows affected: **None**.
- `data-testid`s added or changed: **None**.

## Click-through verification
N/A: backend-only library / docs / tooling. Apply the `click-through-na` label.

## Manual Test Checklist
- [x] Migration 340 applied on a disposable Postgres 16 with the 291 `content_cards` table and two existing `reasoning_strategy` rows, then re-applied idempotently. `validate_notes_1.sql` returned 4 × PASS.
- [x] Constraint behaviour on that database:
  - a valid `topic_note` inserts;
  - a null body, an array body, the wrong `body_schema` or a non-`note` subtype is rejected;
  - a body or `body_schema` on `reasoning_strategy` / `quant_heuristic` is rejected;
  - `quant_heuristic` with subtype `note` is rejected;
  - an unknown type is still unconstrained;
  - the `is_active` default is still `true`.
- [x] `python scripts/validate_topic_note.py <fixture> --today 2026-12-01` exits 0.
- [x] `python scripts/load_topic_notes.py --help` works with no Supabase env.

## Migration — apply before merge
Follow [`docs/runbooks/notes-1.md`](../../docs/runbooks/notes-1.md):
- [ ] §1 `npx supabase@3.5.0 db push --remote --dry-run`. Only `340_notes_1_topic_note_body.sql` is pending.
- [ ] §1 `npx supabase@3.5.0 db push --remote`
- [ ] §1 `notify pgrst, 'reload schema';`
- [ ] §2 `validate_notes_1.sql` returns 4 × PASS.
- [ ] §3 Loader **dry run** of the fixture against live. It is read-only and must show `insert`, or `blocked` with a clear resolution reason. Then `select count(*) ... content_type='topic_note'` returns 0.
- [ ] §4 Evidence record appended to gate `notes-1`, `INDEX.md` regenerated.

## Commands Run
```bash
✅ python -m pytest workbench/drafts/subj-schema-2/tests -q              → 52 passed (inputs, before the move)
✅ (app/backend) pytest -q, base origin/main 33090e67                    → 13360 passed, 405 skipped, 80 deselected, 4 xfailed
✅ (app/backend) pytest -q, this branch                                  → 13448 passed, 405 skipped, 80 deselected, 4 xfailed (+88: 53 validator incl. CLI smoke, 25 loader, 4 isolation, 6 admin API)
✅ (app/backend) pytest tests/content tests/scripts/test_load_topic_notes.py tests/study_os/test_topic_note_learner_isolation.py tests/exam_intelligence/test_content_studio_topic_note.py → 88 passed
✅ python scripts/validate_topic_note.py app/backend/tests/content/fixtures/topic_note/fin-tvm-annuities.json --today 2026-12-01 → exit 0
✅ python scripts/load_topic_notes.py --help                             → usage, no network
✅ python scripts/lint_safe_writes.py app/backend                        → OK
✅ psql -f 340_notes_1_topic_note_body.sql (twice) && psql -f validate_notes_1.sql → 4 × PASS (local Postgres 16)
✅ node --test scripts/__tests__/operator-validation.test.js             → 17 pass
✅ OPERATOR_VALIDATION_NOW=2026-07-01T00:00:00Z node scripts/operator-validation.js --check --changed-files <diff> → valid and synchronized
⚠️ node scripts/operator-validation.js --check (real clock)              → 9 pre-existing stale gates on main (review_by July–Sept 2026); none is notes-1
✅ git ls-files | grep -c topic_note.v1.json                             → 1
⚠️ graphify update . ran locally; graphify-out/GRAPH_REPORT.md not committed (the tracked report dates from 2026-09-23; regenerating it is a ~15k-line unrelated diff)
```

## Screenshots / Screen Recordings
- N/A

corpus-readiness: not regenerated content_cards is outside the corpus-readiness report's scope (it counts papers, questions, topics and tags). This PR adds no topic, subject, paper or question shape. The gate fires only because the migration filename contains "topic", and this PR has no DB access.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd937VuwrdZAxFiSMf9b
