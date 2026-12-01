# EI-DIFFCAP-1 — write-time guard: memory-based PYQs cannot be `hard`

- **Branch:** `ei-diffcap-1`, cut from `origin/main` at `4af2a896fc77d983807efa4013a4839e96819ec8`.
- **Head sha:** this file is part of the commit, so it cannot name its own sha. The commit sha is in the handoff message; `git log -1 ei-diffcap-1` gives it.
- **Scope delivered:** backend code, tests, one `AGENTS.md` paragraph. No database access, no migration, no trigger, no admin UI change, no data change, not pushed.
- **Rule (locked 2026-09-05):** a question on a `pyq_papers` row with `source_type='memory_based'` caps at `observed_difficulty='medium'`.
- Line numbers below are on this branch after the change. Paths are relative to `app/backend/` unless they start with `app/supabase/`, `app/frontend/`, `scripts/` or a root file name.

---

## 1. Writer inventory

### 1.1 Writers of `pyq_questions.observed_difficulty`

| # | Writer | Location | Kind | Guarded now? |
|---|---|---|---|---|
| Q1 | `create_pyq_question` — POST `/admin/exam-intelligence-cms/pyq-questions` | `app/api/admin_exam_intel_cms.py:2103` (insert `:2141`) | FastAPI | Yes, 422 |
| Q2 | `update_pyq_question` — PATCH `…/pyq-questions/{id}` | `:2194` (updates `:2249`, `:2256`) | FastAPI | Yes, 422 |
| Q3 | `bulk_import` with entity `pyq-questions` — POST `…/bulk-import` | handler `:5283`; entity config `:5089` (`observed_difficulty` in its enum check) | FastAPI | Yes, 422, whole request |
| Q4 | PYQ bulk-import commit — POST `…/pyq-papers/{id}/bulk-import/commit` | handler `:1966` → `app/exam_intelligence/pyq_bulk_import.py:1008` (`commit`; inserts `:1317` v2, `:1430` v1) | FastAPI | Yes, 422, whole commit |

Vocabulary validators that already existed and are unchanged: `_OBSERVED_DIFFICULTIES` (`admin_exam_intel_cms.py:2051`), `_OBSERVED_DIFFICULTIES` and `_parse_observed_difficulty` (`pyq_bulk_import.py:204`, `:290`).

Checked and **not** writers of this column:
- `bulk_update` (`admin_exam_intel_cms.py:5479`): its entity table `_BULK_EDIT_CONFIG` (`:5438`) has no `pyq-questions` or `pyq-papers` entry.
- Review endpoints and the review-cascade RPCs (`app/supabase/migrations/162_…`, `227_…`): they set `reviewer_status` only.
- The projection RPC `project_pyq_question_to_mock_bank` (latest body in `app/supabase/migrations/307_mock_question_options_pyq_option_id.sql:228, 488-489, 631-632, 647-648`): it **reads** `observed_difficulty` and writes `mock_question_bank.difficulty`. Untouched, as instructed.
- Every other `UPDATE public.pyq_questions` in `app/supabase/migrations/` (149, 268, 276, 278–285): none names `observed_difficulty`. A search of the migrations directory for the column name finds only the column definition (`032:54`), the projection functions, a trigger comparison (`186:264`) and comments (`288`).
- Migration `228_pyq_upsc_cse_2025_prelims_csat_canonical.sql` inserts `pyq_questions` rows but does not set the column.
- Operator scripts `scripts/pyq_question_review.py` (PATCH at `:1723`), `scripts/docx_to_pyq_json.py` and `scripts/pyq_cms_body.py`: all go through Q2, Q4 and Q3 over HTTP. None opens a database connection.

### 1.2 STOP-gate assessment for preflight step 2

The gate was "a SQL RPC or script outside the FastAPI backend that can set `observed_difficulty`". **No SQL RPC and no pipeline script does.** I judged the gate not tripped and continued. What does exist outside the API, for your decision:

| File | What it does | Why I did not treat it as a stop |
|---|---|---|
| `app/supabase/seeds/exam_intelligence_demo_ssc_cgl.sql:210-221`, `…demo_upsc_cse.sql` | fixture inserts with literal difficulties | hand-run demo seeds; the papers are `source_type='official'` on fixture exam ids |
| `app/supabase/seeds/templates/exam_intelligence_import_template.sql:112-131` | hand-fill template; literal `'official'` paper and `'medium'` question | a template for manual SQL, not a code path |
| `rbi_clear_difficulty.sql` (repo root) | one-off `UPDATE … SET observed_difficulty = NULL` for one exam | sets NULL only |

Hand-run SQL of any kind bypasses a Python guard by definition. If you read the gate more strictly than I did, discard this branch; nothing has been pushed.

### 1.3 Writers of `pyq_papers.source_type`

| # | Writer | Location | Kind | Guarded now? |
|---|---|---|---|---|
| P1 | `create_pyq_paper` — POST `…/pyq-papers` | `admin_exam_intel_cms.py:1163` (insert `:1183`) | FastAPI | No check needed: a new paper has no questions |
| P2 | `update_pyq_paper` — PATCH `…/pyq-papers/{id}` | `:1194` (update `:1260`) | FastAPI | Yes, 409 |
| P3 | `set_pyq_paper_provenance` — POST `…/pyq-papers/{id}/set-provenance` | `:1270` → RPC `cms_set_pyq_paper_provenance` (`:1353`; body in `app/supabase/migrations/191_pyq_provenance_include_source.sql`) | FastAPI → SQL RPC | Yes, 409, Python-side before the RPC |
| P4 | `pyq_onboarding` — POST `…/pyq-onboarding` | `:1442` → onboarding RPC (`app/supabase/migrations/220_pyq_onboarding_phase_cycle_consistency.sql:234`) | FastAPI → SQL RPC | No check needed: creates a new paper |
| P5 | `bulk_import` with entity `pyq-papers` | config `:4988`; insert only, no `upsert_on` | FastAPI | No check needed: creates new papers |

P3 was not in the EI-FLOW-1 list. It is the **only** way to change `source_type` on a verified paper (`update_pyq_paper` refuses provenance fields on verified papers), so leaving it out would have left the main route open. The RPC itself was not changed; a direct service-role call to `/rpc/cms_set_pyq_paper_provenance` bypasses the Python check, the same class of gap migration 271 documents for `review_pyq_paper`.

---

## 2. Changes

### 2.1 New module — `app/exam_intelligence/difficulty_cap.py`

The one shared validator. Chosen as a new module rather than extending the existing owner of difficulty validation in that package (`pyq_bulk_import._parse_observed_difficulty`, vocabulary only), because the CMS router imports the bulk importer lazily inside two handlers; a neutral module lets both share one predicate.

- `violates_difficulty_cap(source_type, observed_difficulty)` — the rule; case- and whitespace-insensitive.
- `is_capped_difficulty(value)` — is the value `hard`.
- `paper_source_type(sb, paper_id)` — reads one paper; a read failure propagates (not best-effort).
- `count_hard_questions(sb, paper_id)` — paginated, matched in Python so `'Hard'` / `' hard '` are seen; raises on an incomplete read.
- `question_cap_detail(offending)` / `paper_cap_detail(n)` — the 422 / 409 `detail` bodies.
- `DifficultyCapError` — raised by the bulk importer, mapped to 422 by the endpoint.

### 2.2 Wiring

| Path | Behaviour |
|---|---|
| Q1 create (`admin_exam_intel_cms.py:2122-2136`) | After the vocabulary check. `hard` on a memory-based paper → 422. The paper is read only when the proposed value is `hard`. |
| Q2 patch (`:2217-2238`) | Evaluated only when the patch contains `observed_difficulty` **or** `pyq_paper_id`. Paper resolved from the new `pyq_paper_id` when present, else the existing row. |
| Q3 generic bulk import (`:5249-5279`, call at `:5303-5309`) | All rows pre-scanned before the first insert; any breach → 422 for the whole request, `offending[].index` 0-based. |
| Q4 PYQ bulk commit (`pyq_bulk_import.py:1140-1178`; endpoint mapping `admin_exam_intel_cms.py:1994-2001`) | Checked before the token is claimed and before any insert. Token is peeked read-only; on a breach it stays unclaimed. `offending[].row` is the 1-based preview row. Rows are checked whatever their preflight status, so `override_errors` cannot bypass it. |
| P2 paper patch (`:1254-1259`) | 409 when the patch moves `source_type` to `memory_based` and the paper holds ≥1 `hard` question. |
| P3 set-provenance (`:1341-1347`) | Same 409, before the RPC. |

Response bodies:

```
422  {"detail": {"code": "difficulty_cap_memory_based", "message": "...", "offending": [...]}}
409  {"detail": {"code": "difficulty_cap_memory_based", "message": "...", "hard_question_count": N}}
```

### 2.3 `AGENTS.md`

New section "20. Memory-based PYQs cap at `medium` (write-time guard)" under "PYQ Intelligence v2 module contracts", naming the module and both codes.

### 2.4 Deviations from the brief, each deliberate

1. **Question patch also evaluates a paper move.** The brief said "validate only when `observed_difficulty` is present". A patch carrying only `pyq_paper_id` could otherwise move an existing `hard` question onto a memory-based paper. Patches that touch neither field are never evaluated.
2. **Paper check fires on the transition only.** The brief said "when the resulting source_type is 'memory_based'". Applied literally, every unrelated edit to a memory-based paper that still holds a legacy `hard` question would return 409 until EI-DATA-12 completes. The check runs when `source_type` changes to `memory_based` from something else. This follows the file's existing convention for scope validation ("unrelated edits to a legacy row are never retroactively blocked", `admin_exam_intel_cms.py:1228-1231`).
3. **Paper create has no check.** A paper that does not exist yet has no questions.
4. **"create hard on official → 201".** The endpoint has always returned 200 (no `status_code` on the decorator, `:2102`). The test asserts 200; the status code was not changed.
5. **Preflight is unchanged.** A file with a `hard` row on a memory-based paper still previews as `ok` and is rejected at commit. Flagging it at preflight would be friendlier; it changes the preflight response and was left out of this pass.

---

## 3. Blast radius

### 3.1 Endpoints whose behaviour changes

All under `/api/admin/exam-intelligence-cms`:

| Endpoint | New outcome |
|---|---|
| POST `/pyq-questions` | 422 on breach |
| PATCH `/pyq-questions/{id}` | 422 on breach |
| POST `/bulk-import` (entity `pyq-questions`) | 422 for the whole request on breach; previously per-row results |
| POST `/pyq-papers/{id}/bulk-import/commit` | 422 on breach, nothing written, token unclaimed; one extra read of the paper per commit |
| PATCH `/pyq-papers/{id}` | 409 on transition to memory-based with hard questions |
| POST `/pyq-papers/{id}/set-provenance` | same 409 |

Scripts that call these and will now see the 422: `scripts/pyq_question_review.py` (difficulty column → PATCH), `scripts/docx_to_pyq_json.py` (`--difficulty` → bulk commit), `scripts/pyq_cms_body.py` (→ generic bulk import). **EI-DATA-12 is unaffected**: it patches to `medium`, which passes.

### 3.2 Admin frontend callers and what they show

`frontend/src/lib/api.js` builds the error message from `detail.message` when `detail` is an object (`formatApiErrorDetail`, `api.js:26-45`), so `error.message` is the human sentence for both new responses.

| Caller | Endpoint | Renders | Verdict |
|---|---|---|---|
| `pages/admin/studyos/PyqPaperWorkspace.jsx:673` (question editor save) | PATCH question | `setError(e?.message …)` at `:679` | shows `detail.message` |
| `pages/admin/studyos/PyqPaperWorkspace.jsx:1252` (add missing question) | POST question | `setError(e?.message …)` at `:1258` | shows `detail.message` |
| `pages/admin/exam-workspace/pyq-workbench/bulk-import/useBulkImport.js:68` | bulk commit | `setError("commit", e?.message …)` at `:74` | shows `detail.message`; **does not list the offending rows** |
| `pages/admin/exam-workspace/pyq-workbench/usePyqWorkbench.js:65` | PATCH paper | `useApiAction` with no `errorMessage` → toast `e.message` (`lib/hooks/useApiAction.js:36`) | shows `detail.message` |
| `pages/admin/exam-workspace/pyq-workbench/usePyqWorkbench.js:73` | set-provenance | same | shows `detail.message` |
| `pages/admin/studyos/ExamIntelCms.jsx:1082` | generic bulk import | fixed `errorMessage: "Bulk import failed."` at `:1095` | **generic error** |
| `pages/admin/studyos/ExamIntelCms.jsx:1129` (generic entity create, includes `pyq-questions`) | POST question | fixed `errorMessage: "Create failed."` at `:1140` | **generic error** |
| `pages/admin/studyos/ExamIntelCms.jsx:1218` (generic entity edit) | PATCH question / paper | fixed `errorMessage: "Save failed."` at `:1227` | **generic error** |

`useApiAction` prefers a supplied `errorMessage` over the server's (`useApiAction.js:36`), so the three `ExamIntelCms.jsx` sites hide the reason. Not changed in this pass, as instructed.

---

## 4. Tests

New: `tests/exam_intelligence/test_difficulty_cap_memory_based.py` — 41 tests.

| Required case | Test |
|---|---|
| create `hard` on memory-based → 422 | `TestQuestionCreate::test_hard_on_memory_based_rejected` |
| create `hard` on official → created (200, see 2.4.4) | `TestQuestionCreate::test_hard_on_official_created` |
| patch without difficulty on a memory-based question → passes | `TestQuestionPatch::test_patch_without_difficulty_on_memory_based_passes` |
| patch to `hard` → 422 | `TestQuestionPatch::test_patch_to_hard_on_memory_based_rejected` |
| bulk import with one `hard` row on memory-based → 422, zero rows written | `TestPyqBulkImportCommit::test_one_hard_row_on_memory_based_writes_nothing`, `TestGenericBulkImport::test_one_hard_row_on_memory_based_rejects_whole_batch` |
| paper patch to memory-based with an existing `hard` question → 409 | `TestPaperBecomesMemoryBased::test_patch_to_memory_based_with_hard_question_rejected` |

Additional cases cover the predicate (case and whitespace), `override_errors` not bypassing the cap, the token staying unclaimed, set-provenance, moving a question between papers, and legacy rows not being blocked on unrelated edits.

Runs, all on this branch with the change applied:

| Command (from `app/backend/`) | Result |
|---|---|
| `pytest tests/exam_intelligence/test_difficulty_cap_memory_based.py -q` | 41 passed |
| `pytest tests/exam_intelligence tests/test_pyq_counts_trust.py -q` | 2237 passed, 25 skipped, 1 deselected |
| `pytest` on the other modules importing the CMS router or the bulk importer (`tests/admin/test_admin_study_os.py`, `tests/admin/test_review_pyq_paper_question_count_migration.py`, `tests/scripts/test_pyq_explanation_gate.py`, `tests/scripts/test_docx_to_pyq_json.py`, `tests/scripts/test_corpus_readiness_report.py`, `tests/test_org_create_and_exam_slug.py`) together with the six directly touched modules | 541 passed |

The full backend suite (`pytest -q` as CI runs it) was **not** run.

Environment caveats:
- Tests ran in a throwaway virtualenv on Python 3.13; the project targets 3.12.
- `python-Levenshtein==0.25.1` (pinned in `requirements.txt:81`) does not build on 3.13, so an unpinned prebuilt `Levenshtein` 0.27.6 was installed instead. Only `tests/exam_intelligence/extraction/` imports it.

Lint: `AGENTS.md` names no lint command and CI (`.github/workflows/ci.yml`) runs none for the backend; the repository has no ruff configuration. `ruff check --select F` (pyflakes) is clean on the new module and the new test file; the one pyflakes finding in the touched files (`result_pyq_source_id` unused in `set_pyq_paper_provenance`) predates this change. Under ruff's full default rule set the two edited files hold 240 findings before and after this change; the four it first introduced (two import-order, two unused `# noqa: BLE001`) were fixed in the follow-up commit.

`graphify update .` was not run: the `graphify` command is not installed in this environment.

---

## 5. Not done, by instruction

No data correction (EI-DATA-12), no migration or trigger, no read-side clamp, no change to the projection RPC, the review RPCs or `cms_set_pyq_paper_provenance`, no admin UI change, no NULL handling change.
