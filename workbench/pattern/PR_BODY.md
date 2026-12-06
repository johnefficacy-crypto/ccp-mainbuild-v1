## Summary

PATTERN-DATA-1 (D9, D10): exam pattern packs for the core exams, and a mapping from each exam phase section to the subjects it draws from.

- A pack is one JSON file per exam phase. Every value in it is tied to a verbatim quote from the official notification, and the server checks each quote against its own extraction of the uploaded PDF.
- Committing a pack writes the phase and section pattern fields (questions, marks, duration, negative marking) and replaces the section's subject mapping. All of it happens in one transaction.
- Nine packs are authored. Five phases are BLOCKED-SOURCE (listed below).

## Problem / Gap Addressed

- **Section patterns were incomplete or not traceable to a source.** Phase sections had no structured, sourced pattern (questions, marks, duration, per-question penalty).
- **A section could hold only one subject.** Mixed sections, such as SSC CGL Tier-II Paper-I Section-I (Mathematical Abilities + Reasoning), could not be represented.
- **Penalties were stored inconsistently.** `negative_marking` was free text ("1/4", "0.25 marks"…). MOCK-FIX-1 needs a single per-question number.

## Implemented in This PR

- [x] **Pack format v1:** strict pydantic models with `extra="forbid"`, plus a JSON Schema (`pattern_packs/models.py`).
- [x] **Linter:**
  - evidence coverage: exactly one entry per populated value;
  - section sums match the phase totals;
  - fraction validity;
  - normalisability;
  - answer-mode conflicts;
  - duplicates;
  - unknown `phase_slug` (checked against live slugs at stage);
  - quotes on their cited server-text pages.
  - It has a CLI (`python -m app.exam_intelligence.pattern_packs.lint`).
- [x] **Negative-marking normalisation:** stored as a signed absolute per-question string with two decimals.
  - A fraction `f` gives −(f × marks ÷ count).
  - An absolute value `0.50` gives `-0.50`.
  - No penalty gives `0`.
  - The source object is kept in `metadata.negative_marking_source`.
- [x] **Migration 327:**
  - `exam_phase_section_subjects`: PK `(section_id, subject_id)`, a cascade FK to the section and a restrict FK to the subject. It has one partial-unique primary row per section, RLS with authenticated read only, a backfill of one primary row per section, and a SECURITY DEFINER primary-sync trigger.
  - `pattern_pack_imports`.
  - `commit_pattern_pack` RPC (SECURITY DEFINER, service_role only).
- [x] **Section deletion rule (in the RPC):**
  - A section is **never deleted** while `exam_topic_coverage`, `pyq_questions`, `pyq_stimuli` or `mock_question_bank` references it; the commit reports it as `orphan_referenced`.
  - Elective sections are kept and reported as `orphan_elective`.
  - Only an unreferenced compulsory section that the pack omits is deleted.
- [x] **Importer and admin routes:** `/api/admin/exam-intelligence/pattern-packs`, steps stage → check → commit → review, permission `exam_intelligence.review`.
  - The check step reports phase ids, subject names, the live pool size per section, sections to delete, `orphan_referenced` and `orphan_elective`.
  - The live pool is the count of published MCQs in `mock_question_bank` for the exam across the section's mapped subjects.
- [x] **`scripts/pattern_pack.ps1`:** compatible with PowerShell 5.1. It reads the token from `PATTERN_PACK_ADMIN_TOKEN` and never prints it.
- [x] **Nine packs** under `workbench/pattern/packs/`, all lint-clean:
  - SSC CGL 2026: tier-i, tier-ii
  - PFRDA 2026: phase-i, phase-ii
  - IFSCA 2025: phase-i, phase-ii
  - NABARD 2025: phase-i, phase-ii
  - UPSC CSE 2026: mains, which lists exactly one GS-I section.

## Changes

- `app/backend/app/exam_intelligence/pattern_packs/` (new): `models.py`, `normalise.py`, `linter.py`, `lint.py`, `importer.py`, `routes.py`
- `app/backend/server.py`: mounts the router (2 lines)
- `app/supabase/migrations/327_pattern_data_1_section_subjects.sql` (new)
- `scripts/pattern_pack.ps1` (new)
- `workbench/pattern/README.md`, `workbench/pattern/packs/**` (new)
- `app/backend/tests/fixtures/pattern_packs/**` (new; a synthetic fixture with no real PDF)
- Tests (new):
  - `tests/exam_intelligence/test_pattern_pack_linter.py`
  - `tests/exam_intelligence/test_pattern_pack_importer.py`
  - `tests/exam_intelligence/_pattern_pack_stub.py`
  - `tests/exam_intelligence/test_pattern_data_1_migration_integration.py`
  - `tests/test_pattern_data_1_migration.py`

## Files Changed

See **Changes**. No mock, scoring, readiness, competition-pack, eligibility-pack or frontend code is touched.

## API Contracts Touched

New, admin-only, permission `exam_intelligence.review`:

- `POST /api/admin/exam-intelligence/pattern-packs/stage`. Multipart parts: `pack`, `pdf`, `manifest`, `source_text`, `server_text`.
- `GET /api/admin/exam-intelligence/pattern-packs`
- `GET /api/admin/exam-intelligence/pattern-packs/{import_id}`: runs the evidence check and returns the live resolution report.
- `POST /api/admin/exam-intelligence/pattern-packs/{import_id}/commit`
- `POST /api/admin/exam-intelligence/pattern-packs/{import_id}/review`. Body: `{reason}`.

New stored contract for MOCK-FIX-1: `exam_phase_sections.negative_marking` written by a pack is a signed per-question string such as `-0.67`, `-0.50` or `0`.

## UI States Covered

None. There is no admin page; the operator drives the flow with `scripts/pattern_pack.ps1`.

## Accessibility Checklist

- [x] N/A: no UI.

## E2E Impact

None. The PR adds no frontend and changes no existing route.

## Tests

- Normalisation table:
  - `"1/3"` at 2 marks/question → `-0.67`
  - `"1/4"` at 1 mark/question → `-0.25`
  - absolute `"0.50"` → `-0.50`
  - none → `0`
  - a fraction with missing marks or count → error
- Model strictness, every linter code, and the CLI.
- All nine authored packs lint clean, and UPSC mains has exactly one GS-I section.
- Importer routes against an in-memory stub. Covered:
  - stage, re-stage and supersede (a pack for other phases of the same PDF does not supersede);
  - the `pdf_mismatch`, unknown-phase, unresolved-subject, exam and cycle refusals;
  - evidence pass and fail;
  - the commit plan and RPC error mapping;
  - review, list and the 403 checks;
  - trust pins: the importer writes only its own table and the audit log, and its only RPC is the commit.
- Static contract of migration 327.
- Postgres integration test (migration applied twice):
  - the backfill gives one primary row per section;
  - the trigger keeps the primary row for sections written by other paths;
  - **the RPC never deletes a section with coverage or PYQ references**; their coverage survives, an elective is kept, and only the unreferenced section is deleted;
  - a cross-cycle phase refuses the whole commit, leaving nothing;
  - RLS and grants.

## Manual Test Checklist

- [ ] For each ready pack, run `pattern_pack.ps1 stage` and then `status`, and read the plan: `[insert]`/`[update]`, deletions, orphans and live pool sizes.
- [ ] Commit, then `review -Reason '…'`.

## Commands Run

```
python -m pytest tests/exam_intelligence/test_pattern_pack_linter.py tests/exam_intelligence/test_pattern_pack_importer.py tests/test_pattern_data_1_migration.py
EWP_PG_DSN=<local disposable postgres 18> python -m pytest tests/exam_intelligence/test_pattern_data_1_migration_integration.py
python -m pytest tests   (full backend suite)
python -m app.exam_intelligence.pattern_packs.lint <each pack> --repo-root ../..
```

## Remaining Work / Intentionally Deferred

- No live stage or commit has been run. The operator runs it, and the gate stays `operator_pending` until live proof is captured.
- MOCK-FIX-1 consumes the normalised `negative_marking`; no mock or scoring code changes here.
- BLOCKED-SOURCE (the named document is needed):
  - **UPSC prelims:** no question counts, so the one-third penalty cannot be normalised. Needs the question-paper or admit-card instructions.
  - **RBI Grade B 2026 phase-i and phase-ii:** the notification gives no penalty and no Phase I per-test counts. Needs the RBI Information Handout.
  - **SEBI Grade A 2025 phase-i and phase-ii:** no question counts. Needs the SEBI Information Handout.
- Corpus readiness: this PR adds structure (sections and mappings) only after an operator commit. There is no DB access here, so `docs/status/corpus-readiness.md` is **stale** until the operator commits and regenerates it.

## Operator follow-up

1. **Confirm phase slugs.** SSC `tier-i` and `tier-ii`, and PFRDA/IFSCA/NABARD `phase-i` and `phase-ii`, are assumed. Stage refuses an unknown slug.
2. **Resolve the missing subjects.** `subject_slug: statistics` (SSC Tier-II Paper-II) and `subject_slug: essay` (UPSC mains) must exist, or the pack must be edited. Until then stage refuses those two packs with `subject_not_resolved`.
3. **Confirm the inferred subject ids:** `09db7afb…` as UPSC General Studies, `cf18392b…` (general-knowledge) as General Awareness, and `0f2ac69b…` as Computer Knowledge for the SSC CKT.
4. **Check section labels before each commit.** A live section with a different label shows as `[insert]`, with the old row under delete or orphan.
5. **Stream scope.** Paper 2 of PFRDA and IFSCA is modelled as the General Stream only. The specialist streams and the NABARD Specialist mains are not covered.
6. **NABARD Phase II Paper II** mixes 1-mark and 2-mark questions, so its −0.42 is the per-question average.
7. **After committing, regenerate corpus readiness.** Then record the live commit evidence in `docs/operator-validation/registry.json` (status `validation_pending` until it is captured).

🤖 Generated with [Claude Code](https://claude.com/claude-code)
