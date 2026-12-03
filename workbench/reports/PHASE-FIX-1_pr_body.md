## Summary
- PHASE-FIX-1: migration 317 repairs the exam-level phase templates of eight exams — broken names (CTET, RRB JE/ALP/Technician, UGC NET), missing phases (RRB, SSC CGL, SSC MTS, IFSCA) and undated Interview phases (SEBI Grade A, PFRDA Grade A).
- Data fix only, one transaction, idempotent, mirroring `312_reg_fix_1_registry_data.sql`. Needed now because the CYC-DATA-2 phase import is holding 28 rows whose phase names do not exist in the registry.

## Problem / Gap Addressed
- CTET's template was two fragments of one sentence ("Paper I and" / "or Paper II"); RRB had a single "CBT stages" phase; UGC NET's phase was named "CBT Paper I + Paper II". The cycle bulk importer only accepts names that exist on the exam, so real stage dates could not be loaded.
- SSC CGL Tier III, SSC MTS Paper I / Paper II and the IFSCA Coding Test had no phase at all.
- SEBI and PFRDA cycles had no Interview phase, unlike RBI Grade B.

## Implemented in This PR
- [x] P1 CTET: "Paper I and" (`paper-i-and`) → "Exam" (`exam`, order 1); "or Paper II" (`or-paper-ii`) deleted when unreferenced, otherwise set `cancelled` with the dependents recorded on its audit row and raised as a WARNING.
- [x] P2 RRB JE/ALP/Technician: "CBT stages" → "CBT 1" (`cbt-1`, 1); added "CBT 2" (`cbt-2`, 2) and "CBT" (`cbt`, 1); re-ordered Aptitude 3, Skill 4, Document verification 5, Medical 6.
- [x] P3 added SSC CGL "Tier III" (`tier-iii`, 3; Document verification → 4), SSC MTS "Paper I" (`paper-i`, 5) and "Paper II" (`paper-ii`, 6) with existing orders untouched, IFSCA "Coding Test" (`coding-test`, 3).
- [x] P4 UGC NET: "CBT Paper I + Paper II" (`cbt-paper-i-paper-ii`) → "CBT" (`cbt`), order kept.
- [x] P6 exam-level "Interview" for sebi-grade-a / pfrda-grade-a if absent; one cycle-bound undated "Interview" (`status='expected'`, `phase_start`/`phase_end` NULL, `metadata {"dates":"not_announced","added_by":"PHASE-FIX-1"}`, order = max on the cycle + 1) for every non-cancelled cycle that has none. rbi-grade-b is not in scope and is never referenced.
- [x] G1 dependents discovered at runtime from `pg_constraint` (every FK onto `exam_phases(id)`); no hard-coded table list. Renames keep the row id.
- [x] G3 one `admin_audit_logs` row per created / changed / removed phase (`notes='PHASE-FIX-1'`, `entity_type='exam_phase'`, before/after), produced by diffing against a pre-migration snapshot so a re-run writes none.
- [x] G4 self-check DO block raises unless: no broken exam-level name is live; every rename landed; every added phase exists exactly once; every non-cancelled SEBI/PFRDA cycle has exactly one Interview phase; added Interviews are undated; no cycle `exam_start`/`exam_end` moved; nothing was removed outside the retire rule.
- [x] G5 single `BEGIN … COMMIT`; absent exams / phases are skipped with a NOTICE; a database with none of the exams is a no-op.
- [x] Static test module and operator verify SQL.

### P-b — CHECK values and columns written
- `phase_kind` CHECK (migration 210:22-36): `objective_written`, `descriptive_written`, `mixed_written`, `interview`, `physical_test`, `medical`, `document_verification`, `other` (or NULL).
- `exam_phases` columns written: `exam_id`, `exam_cycle_id`, `phase_name`, `phase_slug`, `phase_order`, `phase_kind`, `status`, `phase_start`, `phase_end`, `metadata`, `updated_at`. `mode`, `duration_mins`, `total_questions`, `total_marks`, `negative_marking` are never written (NULL on new rows).
- `status` CHECK (030:62-63): `expected`, `active`, `completed`, `cancelled`. New exam-level phases use the column default `active`; cycle-bound Interviews use `expected`.

### G2 — phase_kind chosen per created phase
| Phase | phase_kind | Why |
|---|---|---|
| RRB "CBT 2", RRB "CBT" | `objective_written` | Computer-based objective tests |
| SSC MTS "Paper I" | `objective_written` | Objective paper (pre-2022 pattern) |
| SSC CGL "Tier III" | `descriptive_written` | Descriptive paper |
| SSC MTS "Paper II" | `descriptive_written` | Descriptive paper (pre-2022 pattern) |
| IFSCA "Coding Test" | `other` | A skill test; no concrete kind fits, so it stays unclassified for an operator |
| SEBI / PFRDA "Interview" (exam-level and cycle-bound) | `interview` | The CHECK's interview kind |

Renamed phases keep whatever `phase_kind` they already had.

### P-c — FKs referencing `exam_phases(id)` in the migration history
For reference only; the migration discovers them from the catalog.

| Migration | Table.column | On delete |
|---|---|---|
| 030 | `exam_phase_sections.exam_phase_id` | cascade |
| 030 | `exam_topic_coverage.exam_phase_id` | cascade |
| 031 | `syllabus_documents.exam_phase_id` | set null |
| 032 | `pyq_papers.exam_phase_id` | set null |
| 033 | three snapshot tables incl. `exam_topic_score_snapshots.exam_phase_id` | cascade |
| 034 | `study_plans.active_phase_id`; `exam_phase_id` on three Study OS tables | set null |
| 055 | `exam_competition_metrics.exam_phase_id` | set null |
| 156 | resource table `exam_phase_id` | set null |
| 157 | `exam_documents.exam_phase_id` | set null |
| 160 | `exam_subject_resources` phase column | set null |
| 170 | `exam_registry_actions.exam_phase_id` | no action |
| 174 | mock blueprint phase column | set null |
| 183 | PYQ→mock projection `exam_phase_id` | cascade |
| 205 | three writing-practice tables `exam_phase_id` | no action |
| 211 | three evidence-policy tables `exam_phase_id` | cascade |
| 214 | writing-prompt scoping `exam_phase_id` | no action |
| 219 | `exam_candidate_counts.exam_phase_id` | cascade |
| 222 | writing-prompt snapshot `exam_phase_id` | no action |

Any row in any of these counts as a dependent, including cascade and set-null ones: a referenced phase is cancelled, never deleted.

## Remaining Work / Intentionally Deferred
- **Cycle-bound phases are not renamed.** The locked decisions cover exam-level templates. A cycle-bound phase still carrying `cbt-paper-i-paper-ii`, `cbt-stages`, `paper-i-and` or `or-paper-ii` keeps its old name and slug, and `phase_inheritance` resolves a cycle phase to its template by slug unless it carries an explicit link — so such rows stop inheriting from the renamed template. Verify Query 8 lists them; UGC NET is the likely case (12 "CBT Paper I + Paper II" rows were in the CYC-DATA-2 import). Needs an owner decision.
- **Held-file names differ from the locked names.** `workbench/cycles/CYC-DATA-2_held_new_phase_names.csv` uses "Tier 3", "Paper 1", "Paper 2"; this migration creates "Tier III", "Paper I", "Paper II" as locked. The importer matches names ignoring case and spaces only, so those held rows need renaming before import.
- **Re-order targets are matched by name**, not slug (the slugs of RRB Aptitude / Skill / Document verification / Medical and CGL Document verification were not in the brief). A pattern matching more than one live exam-level phase aborts the migration; one matching none is skipped with a NOTICE.
- **Cycle-bound Interview slug** is derived at runtime: `<exam-slug>-interview-<year>` when the exam already has cycle-bound slugs shaped `<exam-slug>-<phase>-<year>`, otherwise `interview`. The phase export was not available in the repository, so the production pattern is not pinned in the test.
- A year-less placeholder cycle of SEBI / PFRDA, if one exists and is not cancelled, also receives an Interview ("every non-cancelled cycle").
- Operator-validation registry gate not added (outside this PR's blast radius). Live apply + `PHASE-FIX-1_verify.sql` are operator steps and are not claimed here.
- `docs/status/corpus-readiness.md` not regenerated: no DB access from this PR, and no paper / topic / question shape changes.
- `graphify update .` not run: the `graphify` CLI is not installed in this environment.

## Files Changed
| File | Reason |
|---|---|
| `app/supabase/migrations/317_phase_fix_1_phase_templates.sql` | The data fix |
| `app/backend/tests/test_phase_fix_1_migration.py` | Static pins on names/slugs, G1, G3, G4, G5 (same convention as `test_reg_fix_1_migration.py`) |
| `workbench/sql/PHASE-FIX-1_verify.sql` | Operator verification, one `(check_name, pass, detail)` row per decision plus audit count |
| `workbench/reports/PHASE-FIX-1_pr_body.md` | This PR body |

## API Contracts Touched
- Endpoints added/changed/removed: **None**.
- Request/response payload impacts: **None**. Phase names returned by existing read endpoints change for the renamed templates.

## UI States Covered
- Loading state: N/A — no UI change
- Empty state: N/A — no UI change
- Error state: N/A — no UI change
- Success feedback state: N/A — no UI change

## Accessibility Checklist
- [x] N/A — no UI change

## E2E Impact
- [x] I checked whether this change affects the critical E2E flows in `app/frontend/e2e/` (attempt happy path / submit→review / report→attempt drill).
- Flows affected (or **None**): **None** — the e2e database has none of these phases; the migration no-ops with a NOTICE.
- `data-testid`s added/changed, or a new flow needed (or **None**): **None**

## Click-through verification
N/A — backend-only library / docs / tooling (migration-only PR).

## Manual Test Checklist
- [ ] Operator: run `PHASE-FIX-1_verify.sql` Query 0 before applying; `found_name` matches the locked names.
- [ ] Operator: apply 317; no WARNING, or the WARNING names the dependents of `or-paper-ii`.
- [ ] Operator: Queries 1–6 each return `pass = true`; Query 8 reviewed for cycle-bound leftovers.
- [ ] Operator: re-apply 317; Query 6 `detail` is unchanged.

## Commands Run
- `python -m pytest tests/test_phase_fix_1_migration.py -q` (in `app/backend`) → 42 passed.
- `pglast` parse of the migration (26 statements; the three `DO` blocks through `parse_plpgsql`) and of the verify SQL (10 statements) → clean.
- Applied the migration with `psql` to a scratch PostgreSQL 16 database (minimal `exams` / `exam_cycles` / `exam_phases` / two FK tables / `admin_audit_logs` schema, production-like fixture) in five scenarios:
  - production-like → self-check passed; 19 audit rows (10 create, 8 update, 1 delete); second apply → 0 new audit rows, 0 row changes;
  - `or-paper-ii` referenced by `exam_phase_sections` / `pyq_papers` → WARNING, phase `cancelled`, dependents on the audit row, nothing deleted;
  - empty database → NOTICE, no changes;
  - "CBT stages" carrying a different name → guard raises, transaction rolled back;
  - SEBI only, no cycle-bound phases → Interview slug `interview` on template and cycle.
- All verify queries run against those databases → every check `pass = true`.
- `python scripts/lint_safe_writes.py app/backend` → OK.
- Full backend suite (`pytest -q` in `app/backend`) → still running when this file was committed; the result is recorded in the PR description.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd96FBc6nqFDx57cZyX4
