## Summary

ELIG-3 makes eligibility rules cheap to author and safe to verify. Rules for one exam cycle are written as a single JSON **pack**, linted against the notification text, imported in one action, and verified on a review screen that shows every rule beside the cited page of the PDF.

- **L1** pack format v1, linter, CLI and JSON schema.
- **L2** migration 318: evidence columns, `eligibility_pack_imports`, `p_review_mode` on the four review functions, transactional `commit_eligibility_pack`.
- **L3** importer routes under `/api/admin/exam-eligibility/packs` (stage, get, commit, review, per-rule reject).
- **L4** review screen at `/admin/eligibility/packs` and `/admin/eligibility/packs/:id`.
- **L5** `scripts/elig_pack.ps1` (stage / status / commit).

Decisions recorded as ELIG-D13 (single-operator verification), ELIG-D14 (no PDFs in the repository) and ELIG-D15 (the importer registers the PDF) in `docs/architecture/eligibility-notification-semantics.md`.

No pack is authored here (ELIG-PACK-1). Evaluator semantics are unchanged. `ELIG_SINGLE_OPERATOR_REVIEW` defaults to off and is not turned on.

## Problem / Gap Addressed

Rules were entered one at a time through the admin form, and every row needed a second person to verify it. With one operator that means nothing can be verified. A rule also carried no machine-checkable link to the notification wording it came from.

A pack ties each rule to an evidence quote and a page range. The server extracts the PDF itself and checks every quote on the cited pages. Only a rule that passed that check, and came from a committed import, may be verified by one operator, and only when the setting is on. Each such verification is audited with `review_mode = 'single_operator'`. With the setting off, behaviour is exactly today's two-person gate.

## Implemented in This PR

- [x] L1 — pack models (`extra=forbid`), linter with 19 error codes and one warning, CLI `python -m app.exam_eligibility.packs.lint <pack.json>`, generated schema `docs/architecture/eligibility-pack.schema.json` (a test keeps it in sync), a pytest that lints every pack under `workbench/eligibility/packs/`.
- [x] L2 — migration `318_elig_3_eligibility_packs.sql` (additive, one transaction) and `regression_318_elig_3.sql` (29 checks).
- [x] L3 — importer and routes, permission `exam_eligibility.manage`, every action audited; trust-guard allowlist entry with four pinned conditions.
- [x] L3 — `cycle_selection`: a cycle row with no `reviewer_status` is treated as not verified, with a test.
- [x] L4 — list and review pages; no new sidebar destination (reached from a "Rule packs" link on the existing admin eligibility page).
- [x] L5 — `scripts/elig_pack.ps1` for Windows PowerShell 5.1.
- [x] Fixture pack `rbi-grade-b-2026` (10 rules, 3 streams, 3 pages) used by linter and importer tests.

## Remaining Work / Intentionally Deferred

- **Operator, not done here:** apply migration 318 to the live database; turn on `ELIG_SINGLE_OPERATOR_REVIEW` if and when wanted. Nothing in this PR is live-validated.
- **`scripts/elig_pack.ps1` was not executed.** This container has no PowerShell. It was written for 5.1 (`System.Net.Http` multipart, ASCII only) and needs one run on Windows.
- **Authoring packs** is ELIG-PACK-1.
- **`review_cgpa_conversion_formula`** also blocks self-review. It is outside the pack path and is untouched, so CGPA formulas still need two people.
- **PDF extraction may not finish inline.** It is a `text_extract` job. An import stays `awaiting_extraction` until the document is processed; `GET /packs/{id}` re-checks. A failed extraction is reported, not retried.
- `graphify update .` was not run: graphify is not installed in this container.
- `docs/status/corpus-readiness.md` is not affected (no change to papers, topics or questions).
- No operator-validation gate was added or changed.

### Decisions made where the brief was silent, and deviations

1. **`eligibility_pack_imports.pack jsonb`** is an extra column. The review screen and commit need the pack contents after stage; the brief's column list had nowhere to keep them.
2. **Stage accepts two optional parts, `manifest` and `source_text`.** The deployed backend may not have `workbench/` on disk. When the parts are absent the server reads the pack's paths under `ELIG_PACK_SOURCES_ROOT` (default: repository root). The CLI always sends them. The quote check that gates verification never uses these files: it reads the server's own extracted pages.
3. **Supersede replaces in place.** The rule tables' unique keys cover every status, so a second row for the same key cannot exist. With `supersede: true` a verified rule with the same key is demoted through the review function, its old content is written to the audit log (`eligibility_pack.replace_rule`), and the row takes the pack's content as a draft. Verified cycle rules the pack no longer contains are archived.
4. **Review returns HTTP 200 with `review.ok = false`** when a review function refuses a step (for example the two-person gate refusing the author). Steps already done stay done; the response names the step that stopped.
5. **`cycle.expected_notification_date` must equal the cycle's `notification_date`** when the cycle has one (422 `notification_date_mismatch`).
6. **Evidence stamp is cleared on material edits.** If a rule's value, key, document, pages or quote change, `evidence_verified_at` is cleared, so an edited rule cannot be single-operator verified on a stale check.
7. **Syllabus document in single-operator mode** is allowed only when a committed pack import points at it.
8. **Scratch replay was built ad hoc** (all 318 migrations on a local PostgreSQL), as there is no shared replay harness in the repository.
9. **REG-FIX-1 guard test narrowed** — see "Changed existing tests".

### ELIG-3-FIX-1 — `attempts_max` with `value_text: "unlimited"`

The evaluator reads `attempts_max` with `value_num` null and `value_text` "unlimited" as "no cap". The shared rule-shape check refused that shape, so the linter and both admin writers (baseline and cycle) refused it too. They now accept it, case-insensitively. Every other `attempts_max` row needs a whole-number `value_num`: a bare null, any other text, and a fraction are refused with 400 `attempts_max requires value_num (a whole number) or value_text 'unlimited'` (linter code `invalid_rule`). The rule text shown on the review screen and the public rules list reads "No limit on the number of attempts." for such a row; it previously would have read "At most null attempts."

Linter run over the seven packs on the branch of johnefficacy-crypto/ccp-mainbuild-v1#1254 (`claude/upbeat-albattani-j4aqtj` at `b3c7d79`), with that branch as `--repo-root`:

| Pack | Result | Rules | Streams | Errors | Warnings |
| :--- | :--- | ---: | ---: | :--- | :--- |
| `ifsca-grade-a/2025.json` | pass | 29 | 3 | — | `stream_unverified` × 1 |
| `national-nabard-grade-a/2025.json` | **fail** | — | — | `schema_invalid` at `cycle.expected_notification_date`: the value is `null`; it must be a `YYYY-MM-DD` date | — |
| `national-ssc-combined-graduate-level-cgl/2026.json` | pass | 36 | 40 | — | — |
| `pfrda-grade-a/2026.json` | pass | 30 | 4 | — | `stream_unverified` × 4 |
| `rbi-grade-b/2026.json` | pass | 49 | 3 | — | `stream_unverified` × 3 |
| `sebi-grade-a/2025.json` | pass | 37 | 7 | — | `stream_unverified` × 7 |
| `upsc-cse/2026.json` | pass | 22 | 0 | — | — |

The NABARD failure is not about attempts: the pack has no notification date. It is left as is here; the fix belongs to the pack.

## Files Changed

- `app/backend/app/api/admin_exam_eligibility.py`
- `app/backend/app/api/admin_exam_eligibility_packs.py` (new)
- `app/backend/app/api/admin_exam_intel_documents.py`
- `app/backend/app/core/config.py`
- `app/backend/app/exam_eligibility/cycle_selection.py`
- `app/backend/app/exam_eligibility/packs/__init__.py` (new)
- `app/backend/app/exam_eligibility/packs/importer.py` (new)
- `app/backend/app/exam_eligibility/packs/lint.py` (new)
- `app/backend/app/exam_eligibility/packs/linter.py` (new)
- `app/backend/app/exam_eligibility/packs/models.py` (new)
- `app/backend/app/exam_eligibility/packs/text.py` (new)
- `app/backend/server.py`
- `app/backend/tests/exam_eligibility/_pack_stub.py` (new)
- `app/backend/tests/exam_eligibility/test_admin_elig_1.py`
- `app/backend/tests/exam_eligibility/test_elig_2_fixtures.py`
- `app/backend/tests/exam_eligibility/test_pack_importer.py` (new)
- `app/backend/tests/exam_eligibility/test_pack_linter.py` (new)
- `app/backend/tests/exam_intelligence/test_registry_actions.py`
- `app/backend/tests/fixtures/eligibility_packs/rbi-grade-b-2026.json` (new)
- `app/backend/tests/fixtures/eligibility_packs/rbi-grade-b-2026.manifest.json` (new)
- `app/backend/tests/fixtures/eligibility_packs/rbi-grade-b-2026.txt` (new)
- `app/backend/tests/test_reg_fix_1_migration.py`
- `app/frontend/src/features/admin/eligibility-packs/PackRuleCard.jsx` (new)
- `app/frontend/src/features/admin/eligibility-packs/__tests__/eligibilityPacks.test.js` (new)
- `app/frontend/src/features/admin/eligibility-packs/packText.js` (new)
- `app/frontend/src/features/admin/eligibility-packs/usePackImport.js` (new)
- `app/frontend/src/features/exam-eligibility/ruleText.js`
- `app/frontend/src/pages/admin/EligibilityPackDetail.jsx` (new)
- `app/frontend/src/pages/admin/EligibilityPacks.jsx` (new)
- `app/frontend/src/pages/admin/ExamEligibility.jsx`
- `app/frontend/src/routes/adminRoutes.jsx`
- `app/frontend/src/routes/navContract.test.js`
- `app/supabase/migrations/318_elig_3_eligibility_packs.sql` (new)
- `app/supabase/tests/regression_318_elig_3.sql` (new)
- `docs/architecture/eligibility-notification-semantics.md`
- `docs/architecture/eligibility-pack.schema.json` (new)
- `scripts/elig_pack.ps1` (new)
- `workbench/eligibility/packs/README.md` (new)
- `workbench/reports/ELIG-3_pr_body.md` (new)

### Changed existing tests (with justification)

- `app/backend/tests/test_reg_fix_1_migration.py::test_fk_list_matches_migration_history` — it required every table with a foreign key to `exam_cycles`, in any migration, to appear in migration 312's list. Migration 312 is landed and cannot be edited, and a table created by 318 does not exist when 312 runs. The test now counts migrations numbered up to 312. Its assertion is otherwise unchanged.
- `app/backend/tests/exam_intelligence/test_registry_actions.py` — allowlist entry for `exam_eligibility/packs/importer.py` plus four `test_ELIG3_PIN_*` tests pinning the conditions under which it may write `reviewer_status`.
- `app/backend/tests/exam_eligibility/test_admin_elig_1.py` — added tests for `attempts_max` on both writers (ELIG-3-FIX-1).
- `app/backend/tests/exam_eligibility/test_elig_2_fixtures.py` — one added test (missing `reviewer_status`).
- `app/frontend/src/routes/navContract.test.js` — the two new admin paths.

## API Contracts Touched

All routes: permission `exam_eligibility.manage`; audited. Validation errors (422) are `{ "detail": { "error": "<code>", ... } }`; state conflicts (403, 409) are `{ "detail": { "code": "<CODE>", ... } }`; 404 is `{ "detail": "<code>" }`.

### `POST /api/admin/exam-eligibility/packs/stage`

Multipart. Parts: `pack` (JSON, required), `pdf` (required), `manifest` (optional), `source_text` (optional).

```json
{
  "import_id": "uuid",
  "status": "awaiting_extraction",
  "existing": false,
  "exam_id": "uuid", "exam_cycle_id": "uuid",
  "pack_sha256": "hex", "pdf_sha256": "hex", "document_id": "uuid",
  "created_by": "uuid", "created_at": "ts", "committed_at": null,
  "report": {
    "lint": { "ok": true, "summary": {}, "errors": [], "warnings": [] },
    "superseded_imports": [],
    "plan": { "summary": { "rules_to_create": 10, "rules_to_replace": 0, "streams": {}, "verified_rules_superseded": [] } }
  }
}
```

- Staging the same pack for the same cycle again returns the existing import with `existing: true`.
- 422: `pack_not_json`, `pack_lint_failed` (with `report`), `exam_not_resolved`, `cycle_not_resolved`, `notification_date_mismatch`, `pdf_mismatch` (sha256 of the PDF differs from the manifest). 413: `file_too_large`.

### `GET /api/admin/exam-eligibility/packs`

```json
{ "items": [ { "import_id": "uuid", "status": "ready", "exam_id": "uuid", "exam_name": "…", "exam_slug": "…",
               "exam_cycle_id": "uuid", "cycle_name": "…", "year": 2026, "rule_count": 10,
               "pack_sha256": "hex", "created_at": "ts", "committed_at": null } ],
  "single_operator_enabled": false }
```

### `GET /api/admin/exam-eligibility/packs/{import_id}`

Re-checks extraction first. All quotes found on the server's pages → `ready`; any missing → `failed`.

```json
{
  "import_id": "uuid", "status": "awaiting_extraction | ready | failed | committed | superseded",
  "report": {
    "lint": {}, "plan": {},
    "evidence": { "ok": false, "failures": [ { "key": "posts-dsim", "page_start": 3, "page_end": 3, "reason": "quote_not_found | page_not_extracted" } ] },
    "commit": { "syllabus_document_id": "uuid", "created_stream_ids": [], "rules": [ { "key": "…", "layer": "cycle", "id": "uuid" } ], "superseded": [] },
    "reviews": [ { "ok": true, "mode": "two_person", "steps": [] } ]
  },
  "exam": { "id": "uuid", "slug": "…", "name": "…" },
  "cycle": { "id": "uuid", "cycle_name": "…", "year": 2026, "status": "…", "reviewer_status": "…", "notification_date": "…" },
  "document": {}, "source": {}, "authoring": {}, "streams": [],
  "rules": [ { "...pack rule fields": "", "rule_id": "uuid | null", "reviewer_status": "draft | verified | archived | null", "evidence_verified_at": "ts | null" } ],
  "not_modelled": [ { "clause_ref": "…", "page": 2, "summary": "…", "reason": "…" } ],
  "pages": { "1": "server-extracted text of page 1" },
  "single_operator_enabled": false
}
```

### `POST /api/admin/exam-eligibility/packs/{import_id}/commit`

Body `{ "supersede": false }`. Only from `ready`. One transaction. Rules land as drafts authored by the caller. Returns the import view with `status: "committed"` and `report.commit`.

- 409 `IMPORT_NOT_READY`; 409 `VERIFIED_RULES_EXIST` with `rules` (unless `supersede` is true); 409 `STALE_PLAN` / `STALE_IMPORT` (live rows changed since the plan was built); 409 `CYCLE_STREAM_HAS_DEPENDENTS`.

### `POST /api/admin/exam-eligibility/packs/{import_id}/review`

Body `{ "status": "verified", "reason": "8–500 chars", "mode": "single_operator" | "two_person" }`.

Order: syllabus document → cycle → stream activation → every rule, each through its review function with `p_review_mode`.

```json
{ "import_id": "uuid", "status": "committed",
  "review": { "ok": true, "mode": "two_person", "steps": [ { "step": "syllabus_document", "ok": true } ] } }
```

- 403 `SINGLE_OPERATOR_REVIEW_DISABLED` when `mode` is `single_operator` and the setting is off.
- 422 `invalid_reason` when `mode` is `single_operator` and the reason is under 20 characters.
- 409 `IMPORT_NOT_COMMITTED`.
- 200 with `review.ok = false` and the refusing step's `error` when a review function refuses.

### `POST /api/admin/exam-eligibility/packs/{import_id}/rules/{rule_id}/reject`

Body `{ "reason": "8–500 chars" }`. A verified rule goes back to draft; a draft rule is archived. 404 `rule_not_in_import`; 409 `RULE_ALREADY_REJECTED`.

### Review functions (database)

`review_syllabus_document`, `review_exam_eligibility_rule`, `review_exam_cycle`, `review_exam_cycle_eligibility_rule` gain a seventh argument `p_review_mode text DEFAULT 'two_person'`. Existing callers that pass six named arguments are unaffected. New refusals: `invalid_review_mode`, `single_operator_not_allowed`, `single_operator_no_committed_pack_import`.

### Pack schema (v1)

Full JSON Schema: `docs/architecture/eligibility-pack.schema.json`. Unknown keys are rejected at every level.

```text
Pack
  pack_version   1
  exam_slug      string
  cycle          { year: int, cycle_name: string, expected_notification_date: YYYY-MM-DD }
  source         { manifest_path, text_path, title, document_kind: notification | corrigendum }
  streams[]      { stream_key, availability: offered | not_offered | expected,
                   vacancy_count?: int >= 0, create_if_missing?: { name, unit: stream | post } }
  rules[] (>=1)  { key, layer: cycle | baseline, stream_key?: string | null, scope, rule_type,
                   value_num?, value_text?, value_json?, is_knockout: bool,
                   page_start, page_end, evidence_quote (6–40 words), clause_ref,
                   explainer, worked_example? }
  not_modelled[] { clause_ref, page, summary, reason }
  authoring      { authored_by, authored_at: YYYY-MM-DD }

Manifest (<year>.manifest.json)
  exam_slug, cycle_year, pdf_sha256, page_count, official_url?, pdf_filename?, extracted_with?, downloaded_on?
```

Source text is `<year>.txt` with pages separated by a form feed. The linter checks: schema; duplicate rule keys, stream keys and rule identities; rule shape against the admin validators; cycle-only types on the baseline layer; baseline age rules; source paths inside the repository; manifest present, valid and matching the pack; page count; page bounds; quote length; quote present on the cited pages; stream keys known or created; a reason on every not-modelled clause.

## UI States Covered

- **Loading state:** ✅ skeleton on both pages.
- **Empty state:** ✅ "No packs yet" on the list.
- **Error state:** ✅ load error with retry on both pages; mutation errors as toasts.
- **Success feedback state:** ✅ toast after verify and after reject; the page reloads.
- **Not committed:** ✅ no verify form and no reject buttons; failed quotes listed with rule key and pages.
- **Verification stopped:** ✅ names the step and the refusal, and says earlier steps stay verified.
- **Single-operator mode:** ✅ banner "Verified by one operator; evidence quotes machine-checked on the cited pages."; the button reads "Verify pack (single operator review)"; the reason needs 20 characters.
- **Two-person mode:** ✅ the button reads "Verify pack (two-person review)".

Admin-only surfaces. No learner surface is touched.

## Accessibility Checklist

- [x] All icon-only controls have `aria-label` — none added.
- [x] Form controls have visible labels (verify reason, reject reason).
- [x] Status is not conveyed by color alone: every status pill has text; the highlighted quote is a `<mark>`.
- [ ] Keyboard interaction was not tested by hand.
- [ ] Screen-reader pass was not done.

## E2E Impact

- [x] I checked whether this change affects the critical E2E flows in `app/frontend/e2e/`. It does not touch attempt, submit→review or report→drill.
- **Flows affected:** None.
- **`data-testid`s added:** `pack-row-<id>`, `pack-status`, `pack-rule-<key>`, `pack-rule-value`, `pack-page-<n>`, `evidence-hit`, `pack-rule-reject-<key>`, `pack-not-modelled`, `pack-evidence-failures`, `pack-review-stopped`, `pack-verify-form`, `pack-verify`, `pack-single-operator-banner`, `admin-exam-eligibility-packs-link`. No existing testid was changed.

## Manual Test Checklist

- [ ] Not done. No live Supabase was available here.
- [ ] Operator, after applying 318: run `scripts\elig_pack.ps1 stage` with a pack and its PDF, then `status`, then `commit`; open `/admin/eligibility/packs/<import id>` and verify in two-person mode with a second admin.
- [ ] Operator, only if the setting is turned on: verify a committed pack in single-operator mode and confirm the audit rows carry `review_mode = 'single_operator'`.

## Commands Run

```text
cd app/backend && python -m pytest -q -p no:cacheprovider
  -> 9327 passed, 261 skipped, 80 deselected
cd app/frontend && CI=true npx react-scripts test --watchAll=false
  -> Test Suites: 241 passed; Tests: 2532 passed
cd app/frontend && npm run build
  -> compiled, exit 0
cd app/frontend && npm run check:bundle-budget
  -> main 194.8KB gzip (budget 220.0KB); Bundle regression gate passed
scratch PostgreSQL, all 318 migrations replayed, then
psql -v ON_ERROR_STOP=1 -f app/supabase/tests/regression_318_elig_3.sql
  -> 29 PASS, ALL RG318 CHECKS COMPLETE (regressions 314 and 315 still pass)
python -m app.exam_eligibility.packs.lint tests/fixtures/eligibility_packs/rbi-grade-b-2026.json --repo-root ../..
  -> ok
PR_BODY_FILE=workbench/reports/ELIG-3_pr_body.md node scripts/validate-pr-body.js
  -> pass
```

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd96hQC8nmoiKmuvgBz8
