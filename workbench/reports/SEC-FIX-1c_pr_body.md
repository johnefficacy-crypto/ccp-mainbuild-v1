## Summary

SEC-FIX-1c (decision N4-j): policy-only migration `337_sec_fix_1c_revision_owner_lockdown.sql`. It replaces the FOR ALL owner policies on `revision_items`, `flashcards` and `mistake_entries` with owner SELECT for `authenticated`, and drops the 035 `user_topic_mastery` owner INSERT/UPDATE policies that are already absent on production. Adds the read-only validation SQL, the operator runbook and gate `sec-fix-1c` (`validation_pending`). No backend, frontend or test code changes. Grants are untouched.

Numbered 337: live has 335 = trend_1_mock_tests_mode; 336 reserved for NOTES-1.

## Problem / Gap Addressed

- `ri_owner_all`, `fc_owner_all`, `me_owner_all` (FOR ALL, role PUBLIC, `093`/`091`/`092`) let any client holding the anon key and a user JWT insert, update or delete its own revision items, flashcards and mistakes directly through PostgREST, bypassing FastAPI validation and SRS scheduling. That breaks SEC-FIX-1's locked principle (clients read their own rows; every write goes through FastAPI on the service role).
- Repo/live drift: `035_exam_intelligence_rls_indexes.sql:121-130` creates `user_topic_mastery_owner_insert` / `_owner_update`; production does not have them (OPS-NOTES-0 census, 2026-12-08). Every fresh/CI/local database therefore had a client write path to mastery that production does not.

## Implemented in This PR

- [x] Migration 337: drop the two mastery owner write policies; for each of `revision_items` / `flashcards` / `mistake_entries`, enable RLS (idempotent), drop `<p>_owner_all` and `<p>_owner_select`, create `<p>_owner_select FOR SELECT TO authenticated USING (auth.uid() = user_id)`; self-check that raises (and rolls back) if any client write policy remains on the five tables.
- [x] `app/supabase/validation/validate_sec_fix_1c.sql`: read-only, one PASS/FAIL row each for A1–A4.
- [x] `docs/runbooks/sec-fix-1c.md`: dry-run, push, schema reload, validation SQL, three PowerShell 5.1 HTTP smoke checks.
- [x] Registry gate `sec-fix-1c` (`validation_pending`, `review_by` 2026-12-16T12:00:00Z), `INDEX.md` regenerated.
- [x] N4-j in `docs/audits/INV-NOTES-01_adaptive_note_views.md` points to SEC-FIX-1c.

## P1 — policy inventory (repo vs live)

Repo state = replay of every `create/drop/alter policy` on these tables in `migrations/` and `migrations_legacy/` (only `035`, `091`, `092`, `093` touch them; `195`'s dynamic loops do not include them; no later migration drops or alters them).

| Table | Repo (pre-337) | Live (OPS-NOTES-0, 2026-12-08) |
|---|---|---|
| `user_topic_mastery` | `_owner_select` (SELECT, authenticated), `_owner_insert` (INSERT, authenticated), `_owner_update` (UPDATE, authenticated) — `035:116-130` | `_owner_select` only |
| `user_topic_mastery_audit` | none (`144:16`) | none |
| `revision_items` | `ri_owner_all` (ALL, public), `ri_service_role_all` — `093:44,52` | same |
| `flashcards` | `fc_owner_all` (ALL, public), `fc_service_role_all` — `091:93,101` | same |
| `mistake_entries` | `me_owner_all` (ALL, public), `me_service_role_all` — `092:47,55` | same |

Difference = exactly the two mastery owner INSERT/UPDATE policies, as expected.

Report only (unchanged): `flashcard_decks` — `fd_owner_all` (ALL, public), `fd_shared_read` (SELECT, public, `is_shared = true`), `fd_service_role_all` (`091:69,77,85`); `flashcard_reviews` — `fr_owner_all` (ALL, public), `fr_service_role_all` (`091:109,117`). Both still carry a client write path; out of scope here.

RLS-flag note: `user_topic_mastery_audit` has no `enable row level security` in any repo migration; production has it enabled out of band (`docs/audits/INV-SYL-01_syllabus_depth_progress.md:23,267`). This PR leaves that table untouched, so validation A4 passes on production but would fail on a fresh repo-built database. Follow-up candidate.

Predicate (P4): all three owner policies use `auth.uid() = user_id` (`091:94`, `092:48`, `093:45`).

## P2 — no direct client writes

`app/frontend/src` has no Supabase table access at all: no `.from(` call outside `Array.from`, and no reference to the five tables except API paths through `services/studyToolsService.js` (`api.get/post/...` to `/api/*`). Zero `.insert/.update/.upsert/.delete` on them.

## P3 — backend writers use the service role

Every write resolves to `get_supabase_admin()` (`app/backend/app/db/supabase_client.py:94`, `SUPABASE_SERVICE_ROLE_KEY`):

| Write | Client |
|---|---|
| `api/revision.py:138` insert, `:168` update, `:176` insert, `:201` update, `:218` delete | `get_supabase_admin()` at `:128`, `:148`, `:148`, `:199`, `:217` |
| `api/admin_study_os.py:1106` update, `:1163` update (revision_items) | `:1082`, `:1139` |
| `api/flashcards.py:220` insert, `:236` update, `:262` delete, `:297` update | `:206`, `:234`, `:252`, `:275` |
| `api/mistakes.py:176` insert, `:191` update, `:208` delete, `:244` update, `:337` update; `:322` insert (flashcards) | `:167`, `:189`, `:207`, `:216`, `:273`, `:273` |

No user-scoped client (`get_supabase_public()` / user JWT) writes these tables. `user_topic_mastery` has no table write in `app/backend`; it is written only inside the SQL functions of migrations 145 and 332.

## Remaining Work / Intentionally Deferred

- Table grants (anon/authenticated revokes, incl. TRUNCATE): SEC-FIX-1 schema-wide follow-up.
- `flashcard_decks`, `flashcard_reviews` client write policies (reported above).
- `user_topic_mastery_audit` RLS enable codification (see RLS-flag note).
- Recall `revision_items` schema changes (NOTES-5 / N4-d).

## Files Changed

- `app/supabase/migrations/337_sec_fix_1c_revision_owner_lockdown.sql`
- `app/supabase/validation/validate_sec_fix_1c.sql`
- `docs/runbooks/sec-fix-1c.md`
- `docs/operator-validation/registry.json`
- `docs/operator-validation/INDEX.md` (generated)
- `docs/audits/INV-NOTES-01_adaptive_note_views.md`

## API Contracts Touched

None. FastAPI endpoints unchanged. Direct PostgREST writes to `revision_items`, `flashcards`, `mistake_entries` (never used by the app) now fail with 403 / 42501; owner reads still return 200.

## UI States Covered

N/A — no frontend change.

## Accessibility Checklist

N/A — no UI change.

## E2E Impact

None expected: every app write path uses the service role.

## Migration — apply before merge

- [ ] `npx supabase@3.5.0 db push --remote --dry-run` lists 337 only
- [ ] `npx supabase@3.5.0 db push --remote`; output shows `sec-fix-1c self-check: passed`
- [ ] `notify pgrst, 'reload schema';`
- [ ] `validate_sec_fix_1c.sql`: A1–A4 all PASS
- [ ] S1 FastAPI create + cancel succeeds; S2 direct PostgREST INSERT rejected (403 / 42501); S3 direct SELECT returns 200 with own rows only
- [ ] Evidence record appended to gate `sec-fix-1c`

Full steps: `docs/runbooks/sec-fix-1c.md`.

## Manual Test Checklist

- [x] Migration applied twice to a disposable Postgres 16 fixture of the five tables with the live policy set plus the two 035 mastery policies: self-check passed both runs; validation went from A1/A2 FAIL to all PASS; final `pg_policies` = 3 × `*_owner_select`, 3 × `*_service_role_all`, `user_topic_mastery_owner_select`.
- [ ] Operator runbook (above).

## Commands Run

- ✅ `git merge-base --is-ancestor origin/main HEAD`
- ✅ `psql -f 337_sec_fix_1c_revision_owner_lockdown.sql` (×2, local fixture) / `psql -f validate_sec_fix_1c.sql` (4 × PASS)
- ✅ `node --test scripts/__tests__/operator-validation.test.js` (17/17)
- ✅ `OPERATOR_VALIDATION_NOW=2026-07-01T00:00:00Z node scripts/operator-validation.js --check`
- ⚠️ `node scripts/operator-validation.js --check` fails on `main` too: 9 pre-existing stale gates (`gqr-s7-live-validation`, … `essay-builder-266-live-validation`), none touched here
- ⚠️ `cd app/backend && pytest -q` (Python 3.12): 13229 passed, 388 skipped, 80 deselected, 4 xfailed, 2 failed. Both failures are pre-existing on `main` and unrelated: `test_ca_rss03_migrations.py::test_no_two_migrations_share_a_version_number` and `test_pyq_option_id_migration.py::test_migration_number_is_not_reused` — `main` already has two migrations numbered 334 (`334_corr_1_…`, `334_trend_1_…`). No revision/flashcards/mistakes test touched or failing.
- ✅ grep: migration has no `grant` / `revoke` / `owner to`; touches only the four tables with policies (`user_topic_mastery`, `revision_items`, `flashcards`, `mistake_entries`)
- ✅ grep: validation SQL has no DML/DDL

🤖 Generated with [Claude Code](https://claude.com/claude-code)
