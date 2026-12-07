## Summary

PATTERN-DATA-1 (D9, D10): exam pattern packs for the core exams, and a mapping from each exam phase section to the subjects it draws from.

- A pack is one JSON file per exam phase. Every value in it is tied to a verbatim quote from the official notification, and the server checks each quote against its own extraction of the uploaded PDF.
- Committing a pack writes the phase and section pattern fields (questions, marks, duration, negative marking) and replaces the section's subject mapping. All of it happens in one transaction.
- Nine packs are authored. Five phases are BLOCKED-SOURCE (listed below).
- **FIX1 changes:**
  - Mixed-mark sections store no averaged penalty.
  - Penalties are stored to 4 dp.
  - UPSC mains papers map to their own subjects.
  - SSC Tier-II Statistics is dropped.
  - A commit is bound to the plan the operator read (`plan_drift`).
  - A referenced section is never left beside its replacement: it is replaced in place or it blocks the commit.
  - The check's pool size equals the selector's pool.
  - The selector and readiness read the section → subject mapping.
- **FIX2 changes:**
  - The operator script shows what blocks a commit. Every referenced orphan is listed under `BLOCKS COMMIT` and is never shown as "(kept)". Each section's pool comes from the check report and is marked `SHORT` when it is below the question count. The plan sha is printed. A refusal prints its code and the server's detail and exits non-zero.
  - Body-agnostic authored rows follow every subject a section draws from, primary and secondary.
  - The mock pool is never silently empty. A failed authored read raises in selection and readiness, and fails the check with 503 `pool_unavailable`.
- **Review and CI fixes:**
  - A fraction claim must match a whole fraction in the cited quote (`1/3` no longer matches `11/30`).
  - A terminal PDF extraction failure fails the import instead of leaving it waiting; staging the same PDF again requeues the extract job.
  - A successful commit drops the per-exam intelligence cache, so the exam page shows the new pattern at once.
  - The branch is merged with `main` (EI-PERF-1 migration glob), and a comment in migration 327 is reworded so the VC-3 chain test passes. The SQL is unchanged.

## Problem / Gap Addressed

- **Section patterns were incomplete or not traceable to a source.** Phase sections had no structured, sourced pattern (questions, marks, duration, per-question penalty).
- **A section could hold only one subject.** Mixed sections, such as SSC CGL Tier-II Paper-I Section-I (Mathematical Abilities + Reasoning), could not be represented.
- **Penalties were stored inconsistently.** `negative_marking` was free text ("1/4", "0.25 marks"…). MOCK-FIX-1 needs a single per-question number.
- **A failed authored read looked like an empty bank (FIX2).** Selection, readiness and the pack check turned a failed authored read into "no authored questions" without telling anyone. A subject mapped only as a secondary subject never made its authored rows eligible.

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
- [x] **Negative-marking normalisation:** stored as a signed absolute per-question string with **four decimals**, ROUND_HALF_UP.
  - A fraction `f` gives −(f × marks ÷ count), for example `-0.3125`, `-0.2083` or `-0.6667`.
  - An absolute value `0.50` gives `-0.5000`.
  - No penalty gives `0`.
  - The source object is kept in `metadata.negative_marking_source`.
- [x] **Mixed-mark sections (FIX1 F1):** set with `marks_per_question_varies: true`.
  - `negative_marking` is stored as NULL. It is never averaged.
  - The source is kept, and `metadata.marks_per_question_varies` is set to `true`.
  - The linter rejects the flag together with an absolute penalty.
- [x] **Migration 327:**
  - `exam_phase_section_subjects`: PK `(section_id, subject_id)`, a cascade FK to the section and a restrict FK to the subject. It has one partial-unique primary row per section, RLS with authenticated read only, a backfill of one primary row per section, and a SECURITY DEFINER primary-sync trigger.
  - `pattern_pack_imports`, with the stored `plan jsonb` and `plan_sha256 text`.
  - `commit_pattern_pack(p_import_id, p_reason, p_actor_id, p_actor_email)` RPC (SECURITY DEFINER, service_role only). It reads the **stored** plan and refuses with `plan_missing` when there is none. The old signature that took a caller's plan is dropped.
- [x] **Plan binding (FIX1 F5):**
  - The check (`GET`) builds the plan and stores it with the sha256 of its canonical JSON (`sort_keys`, `(",", ":")`). It does this again on every check of a ready import.
  - The commit rebuilds the plan from the stored pack and the live rows. A different sha gives 409 `plan_drift`.
  - The RPC also refuses with `plan_drift` in two cases: a section resolves to a live row other than the one the plan names, or it would delete a section the plan does not list.
- [x] **Section rule (in the RPC; FIX1 F6):**
  - A section is **never deleted** while `exam_topic_coverage`, `pyq_questions`, `pyq_stimuli` or `mock_question_bank` references it.
  - If a referenced section is also absent from the pack, the whole commit is rolled back with `orphan_referenced_blocks_commit`.
  - `replaces_section_label` updates the live row with that label in place (label, primary subject, every field). The row keeps its id and its references. A missing, ambiguous or already-claimed target refuses the commit.
  - The check lists a per-phase `blocking` list before commit, and the importer refuses with 409 `commit_blocked` before calling the RPC.
  - Elective sections are kept and reported as `orphan_elective`.
  - Only an unreferenced compulsory section that the plan lists is deleted.
- [x] **Importer and admin routes:** `/api/admin/exam-intelligence/pattern-packs`, steps stage → check → commit → review, permission `exam_intelligence.review`.
  - The check step reports phase ids, subject names, the live pool size per section, sections to delete, `orphan_referenced`, `orphan_elective` and `blocking`.
  - **Live pool (FIX1 F7):** `mock_blueprint_selection._exam_base_pool` (authored exam-less rows included), read once per exam per check and filtered to the section's mapped subjects. A failed read gives 503 `pool_unavailable` and is never reported as 0.
- [x] **The selector and readiness read the mapping (FIX1 F8):**
  - `diagnostics.section_subject_ids` makes one paged read per phase through `execute_or_raise`. It lists the primary first and falls back to `[section.subject_id]`.
  - `build_blueprint_with_selection` filters its pool on the mapped ids.
  - `readiness_verdict` sums the base depth over them.
  - Only the subject filter changes. An unmapped section reads byte-for-byte as before (golden snapshot).
- [x] **`scripts/pattern_pack.ps1` (FIX2 G1):** compatible with PowerShell 5.1. It reads the token from `PATTERN_PACK_ADMIN_TOKEN` and never prints it.
  - The check output prints, per phase: the counts of planned inserts, updates and replaces, deletes, `orphan_elective` and blockers; each section with its question count, subjects, penalty and pool (`SHORT (needs N)` when the pool is below the question count); and a separate `BLOCKS COMMIT` block. That block lists every `orphan_referenced` section (label, section_id, `referenced_by`) and every other `blocking` entry.
  - It prints the first 12 characters of `plan_sha256` on the check and on commit.
  - On `plan_drift`, `commit_blocked` or `pool_unavailable` it prints the code, the next step and the server's detail, and exits 1. A successful commit prints each phase's inserted, updated, replaced, deleted and `orphan_elective` sections.
  - `-RenderFile <saved response.json> [-RenderStatus <http status>]` prints a saved response without a token or a server.
  - `-RepoRoot` now defaults inside the script body, because PowerShell 5.1 leaves `$PSScriptRoot` empty in `param()` defaults under `powershell.exe -File`.
- [x] **Authored rows follow mapped subjects (FIX2 G2):** the subjects that make an exam's body-agnostic authored rows eligible are the union of `section_subject_ids` over the exam's sections, primary and secondary (`authored_scope.agnostic_subject_ids_for_exam`). It makes one mapping read per call, which raises on failure. The tier-strict rule is unchanged.
- [x] **No silent empty pool (FIX2 G3):** `diagnostics.authored_pool_rows` calls `authored_rows_for_exam(strict=True)`. Any failed read in the authored path (exam slug, phases, sections, mapping, subjects, pool, topics) raises `DatabaseError` through `execute_or_raise`.
  - This covers selection (`_exam_base_pool`), readiness (`selectable_mcq_depth`, and so the EI console, the readiness CLI and the blueprint) and the pack check, which gives 503 `pool_unavailable`.
  - An exam with no topic-exam key and no body-agnostic section still gets `[]` with no read: no rows, not a failure.
  - Topic practice (`pyq_practice._authored_rows_for_targets`) is the only other caller. It keeps the default `strict=False`, so its behaviour is unchanged.
- [x] **Review fixes:**
  - `linter.claim_in_quote` matches a fraction only as a whole value (not preceded by a digit, `.` or `/`, not followed by a digit, `/` or `.digit`).
  - The check (`GET`) marks an import `failed` with `report.extraction` (error code, message, next step) when its document's extraction failed or the document is gone. Staging the same PDF again requeues the failed extract job.
  - `POST …/commit` calls `mission_control.invalidate_per_exam_intelligence()` after a successful commit only.
- [x] **Nine packs** under `workbench/pattern/packs/`, all lint-clean:
  - SSC CGL 2026: tier-i, and tier-ii with Statistics dropped (phase totals stay null)
  - PFRDA 2026: phase-i, phase-ii
  - IFSCA 2025: phase-i, phase-ii
  - NABARD 2025: phase-i, phase-ii, where the Paper II objective carries `marks_per_question_varies`
  - UPSC CSE 2026: mains, which lists exactly one GS-I section. Essay and GS-I…IV map to their own subjects, and `09db7afb` is not used.

## Changes

- `app/backend/app/exam_intelligence/pattern_packs/` (new): `models.py`, `normalise.py`, `linter.py`, `lint.py`, `importer.py`, `routes.py`
- `app/backend/app/study_os/mock_blueprint_selection.py`: the section pool filters on the mapped subject ids (FIX1 F8).
- `app/backend/app/exam_intelligence/diagnostics.py`: `section_subject_ids`; the verdict's base pool sums over the mapped subjects (FIX1 F8). `authored_pool_rows` reads strictly (FIX2 G3).
- `app/backend/app/exam_intelligence/authored_scope.py`: every read takes `strict`. Body-agnostic subjects come from the section → subject mapping (FIX2 G2, G3).
- `app/backend/server.py`: mounts the router (2 lines)
- `app/supabase/migrations/327_pattern_data_1_section_subjects.sql` (new)
- `scripts/pattern_pack.ps1` (new; FIX2 output and `-RenderFile`)
- `workbench/pattern/README.md`, `workbench/pattern/packs/**` (new)
- `app/backend/tests/fixtures/pattern_packs/**` (new; a synthetic fixture with no real PDF)
- `app/backend/tests/fixtures/mock_selection/cgl_unmapped_snapshot.json` (new): the selector and readiness output on the CGL fixture, taken from the code before the mapping.
- `app/backend/tests/fixtures/pattern_pack_script/*.json` (new): importer responses recorded from the in-memory stub (a check with a referenced orphan, `commit_blocked`, `plan_drift`, `pool_unavailable`, a commit).
- Tests (new):
  - `tests/study_os/test_mock_selection_section_subjects.py`
  - `tests/exam_intelligence/test_pattern_pack_linter.py`
  - `tests/exam_intelligence/test_pattern_pack_importer.py`
  - `tests/exam_intelligence/_pattern_pack_stub.py`
  - `tests/exam_intelligence/test_pattern_data_1_migration_integration.py`
  - `tests/test_pattern_data_1_migration.py`
  - `tests/exam_intelligence/test_pattern_pack_script.py`
- Tests changed: `tests/study_os/test_authored_body_agnostic_tier.py`. A failed section read now raises in the mock pool; topic practice still fails closed, unchanged.

## Files Changed

See **Changes**. Four changes outside the pattern-pack code:
- the selector's subject filter;
- the readiness verdict's base-pool sum;
- body-agnostic authored eligibility from the mapped subjects;
- strict authored reads in the mock pool.

Also a CI fix: `scripts/ci/check-corpus-readiness.js` returned the unset `PR_BODY_FILE` placeholder object as the PR body, so the `corpus-readiness: not regenerated` opt-out could never match in CI. It now falls through to `PR_BODY`, with a self-test of the CI shape (`scripts/__tests__/check-corpus-readiness.test.js`).

No scoring, competition-pack, eligibility-pack or frontend code is touched.

## API Contracts Touched

New, admin-only, permission `exam_intelligence.review`:

- `POST /api/admin/exam-intelligence/pattern-packs/stage`. Multipart parts: `pack`, `pdf`, `manifest`, `source_text`, `server_text`.
- `GET /api/admin/exam-intelligence/pattern-packs`
- `GET /api/admin/exam-intelligence/pattern-packs/{import_id}`: runs the evidence check, stores the plan and `plan_sha256`, and returns the live resolution report with the per-phase `blocking` list. A failed pool read gives 503 `pool_unavailable`.
- `POST /api/admin/exam-intelligence/pattern-packs/{import_id}/commit`. Possible 409 refusals:
  - `plan_missing`
  - `plan_drift`
  - `commit_blocked`, with `blocking`
  - the RPC's codes: `replace_target_missing`, `replace_target_ambiguous`, `replace_target_taken`, `orphan_referenced_blocks_commit`
- `POST /api/admin/exam-intelligence/pattern-packs/{import_id}/review`. Body: `{reason}`.

New stored contract for MOCK-FIX-1: `exam_phase_sections.negative_marking` written by a pack is a signed per-question string with 4 dp, such as `-0.6667`, `-0.5000` or `0`. It is NULL for a section with `metadata.marks_per_question_varies = true`; read `metadata.negative_marking_source` and the question's own marks there.

Read contract change: the generated-mock selector and the readiness verdict count a section's pool over its `exam_phase_section_subjects` rows. An unmapped section still counts its own `subject_id` only.

FIX2 contract changes:
- Body-agnostic authored rows are eligible for an exam through any subject its sections draw from, primary or secondary (selection, readiness, the check and topic practice).
- A failed authored read is now an error in selection, readiness (including the EI console's mock readiness) and the check (503 `pool_unavailable`), not an empty pool.
- The check's summary sections gain `question_count`.

## UI States Covered

None. There is no admin page; the operator drives the flow with `scripts/pattern_pack.ps1`.

## Accessibility Checklist

- [x] N/A: no UI.

## E2E Impact

None. The PR adds no frontend and changes no existing route.

## Tests

- Normalisation table at 4 dp, ROUND_HALF_UP:
  - `"1/3"` at 2 marks/question → `-0.6667`
  - `"1/4"` at 1.25 → `-0.3125`
  - `"1/4"` at 25÷30 → `-0.2083`
  - absolute `"0.50"` → `-0.5000`
  - absolute `"0.12345"` → `-0.1235`
  - none → `0`
  - `varies` → `None`
  - a fraction with missing marks or count → error
- Model strictness, every linter code, and the CLI. New codes: `marks_varies_absolute`, `duplicate_replace_target`.
- The nine authored packs:
  - all lint clean;
  - UPSC mains has exactly one GS-I section, its five papers map to their own subject ids, and it names no `09db7afb` and no slug;
  - SSC Tier-II has no Statistics section, no Statistics evidence and null phase totals;
  - NABARD Paper II objective is the only varying section.
- Importer routes against an in-memory stub:
  - stage, re-stage and supersede;
  - the refusals;
  - the evidence check;
  - **the plan is stored at the check with its canonical sha**, and the pool-less commit rebuild is the same plan;
  - **plan_drift** when a live section is added after the check, cleared by re-running the check;
  - **plan_missing**;
  - **the RPC is called with no plan argument**;
  - a referenced orphan refuses with `commit_blocked` before the RPC, and the stub RPC rolls it back whole;
  - **replace in place** keeps the section's id and its coverage, leaves no duplicate section, and maps to Q+D;
  - a varying-marks section stores NULL with the flag;
  - missing and ambiguous replace targets are reported as blocking;
  - **the pool counts an authored exam_id-NULL row of a mapped subject**;
  - a failed or None pool read gives 503;
  - RPC error mapping, review, list, the 403 checks, and the trust pins.
- Selector and readiness:
  - **the golden snapshot is unchanged** for the unmapped CGL fixture (stocked → ready, thin → thin_bank);
  - **a two-subject section draws from both subjects**;
  - eligible pool equals the readiness base pool;
  - primary-first mapping with fallback;
  - a failed mapping read raises in both paths.
- Static contract of migration 327: plan columns, the new signature, the old signature dropped, stored-plan reads, replace-by-label, and classify → block → delete order.
- Postgres integration test (migration applied twice):
  - backfill and trigger;
  - `plan_missing`;
  - a cross-cycle phase refuses everything;
  - **a referenced orphan aborts the whole commit with no partial writes**;
  - a missing replace target refuses;
  - drift from an added row and from a relabelled row;
  - **replace keeps the row, its coverage and its PYQ reference** with no duplicate;
  - varying marks are stored as NULL plus the metadata flag, and cleared later;
  - RLS and grants: authenticated is denied execute; the old signature is gone.
- Authored rows (FIX2), on the importer fixture:
  - **an authored exam_id-NULL row whose subject is only a secondary mapping of a section** is in the selector's base pool, the readiness depth and the check's pool (one fixture, three asserts). Without the mapping it is in none of them.
  - **a failed authored read raises** in selection and readiness, and fails the check with 503 `pool_unavailable`. Nothing is staged.
  - an exam with no key and no body-agnostic section still gets `[]`, with no read issued;
  - every scope read of the mock pool (exams, phases, sections, mapping, subjects, topics) raises when it fails.
- Operator script (FIX2; PowerShell 5.1 locally, skipped where no PowerShell is installed):
  - it parses clean under the PS 5.1 parser and is ASCII;
  - `$token` is used only for the Authorization header;
  - **a recorded check with one referenced orphan renders it under `BLOCKS COMMIT`** with its label, section_id and `referenced_by`, and with no "(kept)";
  - the pool column shows `SHORT (needs 50)`, and the plan sha is printed;
  - `commit_blocked`, `plan_drift` and `pool_unavailable` print their code and the server's detail and exit 1;
  - a commit prints each phase's sections and the plan sha;
  - render needs no token and never prints one;
  - each recorded fixture has the shape of the importer's current response.
- Review fixes:
  - `claim_in_quote` rejects `1/3` in `11/30`, `1/4` in `11/40`, `1/3` in `1/30` and in `1/3.5`, and accepts `(1/3)` and `1/3rd`;
  - a failed extraction fails the import, and staging the same PDF again requeues its extract job;
  - only a successful commit drops the exam caches.

## Deploy order

**Apply migration 327 to the live database BEFORE this PR merges.**

- The generated-mock selector, the readiness report and the EI console's mock readiness read `exam_phase_section_subjects`.
- They raise if the table is missing, and the authored mock pool now raises on any failed read.
- Merging first would turn every generated mock and readiness read into an error until the migration lands.
- Topic practice also reads the mapping, but it fails closed (no body-agnostic rows from sections) rather than raising.

## Manual Test Checklist

- [ ] For each ready pack, run `pattern_pack.ps1 stage` and then `status`, and read the plan:
  - `[insert]`/`[update]`/`[replace]`;
  - deletions and orphans;
  - `BLOCKS COMMIT`, which must be absent;
  - live pool sizes, and any `SHORT` section.
- [ ] Commit (a `plan_drift` means run `status` again and re-read the plan), then `review -Reason '…'`.

## Commands Run

```
python -m pytest tests/exam_intelligence/test_pattern_pack_linter.py tests/exam_intelligence/test_pattern_pack_importer.py tests/test_pattern_data_1_migration.py tests/study_os/test_mock_selection_section_subjects.py
python -m pytest tests/study_os/test_mock_blueprint_selection.py tests/study_os/test_generated_mock_attempt.py tests/study_os/test_authored_body_agnostic_tier.py tests/exam_intelligence/test_mock_readiness.py
EWP_PG_DSN=<local disposable postgres 18> python -m pytest tests/exam_intelligence/test_pattern_data_1_migration_integration.py
python -m pytest tests   (full backend suite, run in this tree and in a clean c791a86 worktree, failure sets compared)
python -m app.exam_intelligence.pattern_packs.lint <each pack> --repo-root ../..
# FIX2
python -m pytest tests/exam_intelligence/test_pattern_pack_importer.py tests/exam_intelligence/test_pattern_pack_script.py tests/study_os/test_authored_body_agnostic_tier.py
python -m pytest <every test touching authored scope, selection, readiness or topic practice>   (30 files)
powershell -NoProfile -Command "[System.Management.Automation.Language.Parser]::ParseFile(...)"   (PS 5.1: 0 errors)
EWP_PG_DSN=<local disposable postgres 18> python -m pytest tests/exam_intelligence/test_ei_vc_3_migration_integration.py tests/exam_intelligence/test_ei_perf_1_aggregates_integration.py tests/exam_intelligence/test_pattern_data_1_migration_integration.py tests/exam_intelligence/test_ei_vc_2_migration_integration.py
python -m pytest tests   (full backend suite, run in this tree and in a clean 7d3315b worktree, failure sets compared)
```

Results:
- Targeted (linter 71, importer 39, static 13, new selection 5): 128 passed.
- Existing selection and readiness: 109 passed.
- Postgres integration: 10 passed.
- All 9 packs lint clean.
- Full backend suite:
  - this tree: 125 failed, 9986 passed, 330 skipped, 9 errors;
  - clean c791a86: 125 failed, 9948 passed, 326 skipped, 9 errors;
  - identical failure sets, so no failure is introduced.
- FIX2, on the branch tip (main merge + review fixes + FIX2):
  - importer + script + body-agnostic tests: 83 passed; with the linter: 160 passed;
  - authored scope / selection / readiness / topic practice (30 files): 529 passed, 2 failed. Both also fail at 7d3315b (`test_route_is_registered_once_without_double_prefix`, `test_server_lifespan_runs_the_drift_check`);
  - Postgres integration (VC-2, VC-3, EI-PERF-1, PATTERN-DATA-1): 39 passed.
- FIX2 full backend suite, on 7d3315b + FIX2 (before the main merge):
  - this tree: 124 failed, 10010 passed, 330 skipped, 9 errors;
  - clean 7d3315b: 125 failed, 9986 passed, 330 skipped, 9 errors;
  - no new failure. The one extra 7d3315b failure, `test_mission_control.py::test_async_mission_control_runs_independent_loaders_concurrently`, is timing-dependent: it passed 1 of 3 reruns at 7d3315b.

## Remaining Work / Intentionally Deferred

- No live stage or commit has been run. The operator runs it, and the gate stays `operator_pending` until live proof is captured.
- MOCK-FIX-1 consumes the normalised `negative_marking` (4 dp; NULL plus `marks_per_question_varies` for mixed-mark sections); no scoring code changes here.
- Topic practice keeps failing closed on a failed authored read. This is deliberate: a call-site `try/except` returning `[]` would also drop its keyed and configured rows when one scope read fails, and two tests pin that behaviour. It opts out through the default `strict=False` instead.
- A subject that the pack adds as a new secondary mapping counts its authored rows in the check's pool only after the commit, because the check reads the live mapping. The pool shown before the first commit is the live pool.
- Two sections that map the same subject can draw the same question. This is pre-existing behaviour for sections sharing a primary subject, and nothing de-duplicates it.
- Deploy order: see **Deploy order**.
- BLOCKED-SOURCE (the named document is needed):
  - **UPSC prelims:** no question counts, so the one-third penalty cannot be normalised. Needs the question-paper or admit-card instructions.
  - **RBI Grade B 2026 phase-i and phase-ii:** the notification gives no penalty and no Phase I per-test counts. Needs the RBI Information Handout.
  - **SEBI Grade A 2025 phase-i and phase-ii:** no question counts. Needs the SEBI Information Handout.
- Corpus readiness: this PR adds structure (sections and mappings) only after an operator commit. There is no DB access here, so `docs/status/corpus-readiness.md` is **stale** until the operator commits and regenerates it.

corpus-readiness: not regenerated (no DB access in this PR; sections and mappings exist only after the operator's pack commit, and the operator regenerates the doc then, per Operator follow-up step 7)

## Operator follow-up

1. **Confirm phase slugs.** SSC `tier-i` and `tier-ii`, and PFRDA/IFSCA/NABARD `phase-i` and `phase-ii`, are assumed. Stage refuses an unknown slug.
2. **Confirm the inferred subject ids:**
   - `0f2ac69b…` as Computer Knowledge for the SSC CKT;
   - `cf18392b…` as General Awareness in NABARD and PFRDA. SSC Tier-I is confirmed.
   - The UPSC mains ids (Essay `cb2e0c7a…`, GS-I `eb068a46…`, GS-II `da0d2e05…`, GS-III `7375df42…`, GS-IV `dad98c7b…`) were given by the operator.
3. **Read `BLOCKS COMMIT` before each commit.** `pattern_pack.ps1 status` prints it per phase. A live section that is referenced (coverage, PYQs, mock bank) and that the pack does not list blocks the commit. Add `replaces_section_label: "<live label>"` to the pack section that supersedes it, then stage again. Watch especially for live labels that differ from the pack's (UPSC mains: the old single General Studies section).
4. **Stream scope.** Paper 2 of PFRDA and IFSCA is modelled as the General Stream only. The specialist streams and the NABARD Specialist mains are not covered.
5. **NABARD Phase II Paper II** mixes 1-mark and 2-mark questions. Its penalty is stored as NULL with the ¼ source and `marks_per_question_varies`; MOCK-FIX-1 must apply ¼ of each question's own marks.
6. **SSC Tier-II Paper-II (Statistics)** is dropped. Re-add it only once a Statistics subject exists.
7. **After committing, regenerate corpus readiness.** Then record the live commit evidence in `docs/operator-validation/registry.json` (status `validation_pending` until it is captured).

🤖 Generated with [Claude Code](https://claude.com/claude-code)
