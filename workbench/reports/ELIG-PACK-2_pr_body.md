## Summary

ELIG-PACK-2. The pack linter now checks evidence quotes against the page text the server extracts (pypdf), and the seven packs are repaired so every quote is one the server will find.

- **L1** linter reads the manifest's `server_text_path` (`<year>.server.txt`, from ELIG-SRC-2). No fallback to the layout text.
- **L2** 90 failing quotes across the seven packs replaced with the same clause as it appears in the server text.
- **L3** each pack report gains a "Server-text repair" section listing old and new quotes.

## Problem / Gap Addressed

Staging RBI Grade B 2026 failed on the server with 15 of 49 quotes `quote_not_found`. The importer checks quotes against `document_pages` (pypdf `page.extract_text()`, stripped). The linter checked them against `pdftotext -layout` text. The two differ in table rows, wrapped cells and multi-column blocks, and pypdf sometimes splits words ("ex -servicemen", "bank ing"). A pack could pass the linter and fail the import.

Switching the linter to the server text reproduced exactly the 15 RBI failures named in the brief, and found 75 more in the other six packs.

## Implemented in This PR

- [x] L1a — evidence check uses the server text named by `manifest.server_text_path`, split with `split_pages`. The layout text is still required and page-counted, but is not used for the quote check.
- [x] L1b — a manifest without `server_text_path`, or whose file is absent, is a lint error `server_text_missing`. A server text whose page count differs from the manifest is `page_count_mismatch` at `manifest.server_text_path`.
- [x] L1c — parity test on a generated two-page-plus-blank PDF (`parity-fixture.pdf`, 2 KB, not a notification): the linter's page text equals `text_extract`'s stored page text, and `quote_on_pages` answers the same on both. Skips with a reason if pypdf is not importable.
- [x] L1d — `workbench/eligibility/packs/README.md`: quotes must be copied from `<year>.server.txt`; the layout text is for reading tables.
- [x] L2 — all seven packs repaired; all lint with zero errors.
- [x] L3 — reports updated.
- [x] Stage route and `scripts/elig_pack.ps1` carry the server text (see API Contracts), since stage runs the same linter.
- [x] `python -m app.exam_eligibility.packs.server_text <pdf> <out>` writes a server text with the same call and strip as the server.

### Per-pack result

| Pack | Rules | Rules repaired | Distinct quotes replaced | Moved to not-modelled | Final lint |
| :--- | ---: | ---: | ---: | ---: | :--- |
| `ifsca-grade-a` | 29 | 7 | 5 | 0 | pass, 0 errors |
| `national-nabard-grade-a` | 199 | 30 | 9 | 0 | pass, 0 errors |
| `national-ssc-combined-graduate-level-cgl` | 36 | 22 | 6 | 0 | pass, 0 errors |
| `pfrda-grade-a` | 30 | 9 | 7 | 0 | pass, 0 errors |
| `rbi-grade-b` | 49 | 15 | 9 | 0 | pass, 0 errors |
| `sebi-grade-a` | 37 | 3 | 3 | 0 | pass, 0 errors |
| `upsc-cse` | 22 | 4 | 1 | 0 | pass, 0 errors |

Total: 90 rules repaired, 40 distinct quotes, none moved to not-modelled.

- 18 of the 40 quotes differed only in spacing; the new quote is the identical clause with the server's spacing.
- 22 were table rows or column blocks; the new quote is the flattened row (label and values) or the header run from the server text.
- A script compared every pack before and after with `evidence_quote` removed: the packs are otherwise identical. No `value_json`, `rule_type`, `scope`, `stream_key`, page number or other value changed.

**RBI:** the 15 keys from the failed stage now pass against `rbi-grade-b/2026.server.txt`: `relax_retrenched`, `relax_esm`, `relax_esm_sc`, `relax_esm_st`, `relax_esm_obc`, `relax_pwbd_obc`, `relax_pwbd_sc`, `relax_pwbd_st`, `reserved_posts_general`, `reserved_posts_depr`, `reserved_posts_dsim`, `marks_policy`, `qual_general_sc`, `qual_general_st`, `qual_general_pwd`.

## Remaining Work / Intentionally Deferred

- **Not re-staged on the server.** The repair is verified against the committed `<year>.server.txt` files, not against a live extraction. If a server text was produced with a different pypdf build than the deployed one, a quote could still differ; the RBI stage should be re-run to confirm.
- **Committed server texts are trusted as given.** No notification PDF is in the repository, so I could not regenerate them. Parity is proved on the generated fixture PDF only.
- **`scripts/elig_pack.ps1` is still unexecuted** (no PowerShell here).
- **SSC `dob_window_default`** cites page 6 only, but its table row ends on page 7 ("than 01-08-2008."). The page range was left unchanged as instructed, so the quote stops at the page break and shows the lower date bound only, as the old quote did.
- `graphify update .` was not run: graphify is not installed in this container.
- `docs/status/corpus-readiness.md` is not affected.
- The importer's server-side evidence check and `document_pages` are untouched.

## Files Changed

- `app/backend/app/api/admin_exam_eligibility_packs.py`
- `app/backend/app/exam_eligibility/packs/importer.py`
- `app/backend/app/exam_eligibility/packs/linter.py`
- `app/backend/app/exam_eligibility/packs/models.py`
- `app/backend/app/exam_eligibility/packs/server_text.py` (new)
- `app/backend/app/exam_eligibility/packs/text.py`
- `app/backend/tests/exam_eligibility/test_pack_importer.py`
- `app/backend/tests/exam_eligibility/test_pack_linter.py`
- `app/backend/tests/fixtures/eligibility_packs/parity-fixture.pdf` (new)
- `app/backend/tests/fixtures/eligibility_packs/rbi-grade-b-2026.manifest.json`
- `app/backend/tests/fixtures/eligibility_packs/rbi-grade-b-2026.server.txt` (new)
- `scripts/elig_pack.ps1`
- `workbench/eligibility/packs/README.md`
- `workbench/eligibility/packs/ifsca-grade-a/2025.json`
- `workbench/eligibility/packs/ifsca-grade-a/2025.report.md`
- `workbench/eligibility/packs/national-nabard-grade-a/2025.json`
- `workbench/eligibility/packs/national-nabard-grade-a/2025.report.md`
- `workbench/eligibility/packs/national-ssc-combined-graduate-level-cgl/2026.json`
- `workbench/eligibility/packs/national-ssc-combined-graduate-level-cgl/2026.report.md`
- `workbench/eligibility/packs/pfrda-grade-a/2026.json`
- `workbench/eligibility/packs/pfrda-grade-a/2026.report.md`
- `workbench/eligibility/packs/rbi-grade-b/2026.json`
- `workbench/eligibility/packs/rbi-grade-b/2026.report.md`
- `workbench/eligibility/packs/sebi-grade-a/2025.json`
- `workbench/eligibility/packs/sebi-grade-a/2025.report.md`
- `workbench/eligibility/packs/upsc-cse/2026.json`
- `workbench/eligibility/packs/upsc-cse/2026.report.md`

### Changed existing tests (with justification)

- `test_pack_linter.py` — the shared `_sources()` helper now supplies the fixture server text; seven tests added.
- `test_pack_importer.py` — the stage helper sends the `server_text` part when it uploads sources; one test added.
- Fixture manifest gains `server_text_path`; fixture `rbi-grade-b-2026.server.txt` added.

## API Contracts Touched

### `POST /api/admin/exam-eligibility/packs/stage` (additive)

New optional multipart part `server_text`: the file the manifest names in `server_text_path`. Parts are now `pack`, `pdf`, and optionally `manifest`, `source_text`, `server_text`.

- With no `manifest` part, the server reads the manifest, layout text and server text from disk under `ELIG_PACK_SOURCES_ROOT`.
- With an uploaded `manifest`, the server text must be uploaded too; a server text on disk is never paired with an uploaded manifest. Otherwise 422 `pack_lint_failed` with `server_text_missing`.
- Response shape unchanged. `report.lint.errors` may now carry `server_text_missing`.

### Linter report

- New error code `server_text_missing` (path `manifest.server_text_path`).
- `evidence_quote_not_found` now means "not on the cited pages of the server text".
- `page_count_mismatch` may point at `manifest.server_text_path`.

### Manifest

`server_text_path` and `server_extracted_with` are now modelled fields. The pack schema (`eligibility-pack.schema.json`) is unchanged.

## UI States Covered

- **Loading state:** n/a — no frontend change.
- **Empty state:** n/a.
- **Error state:** n/a.
- **Success feedback state:** n/a.

## Accessibility Checklist

- [x] No UI change in this PR.

## E2E Impact

- [x] I checked whether this change affects the critical E2E flows in `app/frontend/e2e/`. It does not: no frontend file changed.
- **Flows affected:** None.
- **`data-testid`s added:** None.

## Manual Test Checklist

- [ ] Not done. Operator: re-stage RBI Grade B 2026 with `scripts\elig_pack.ps1 stage`, then `status`, and confirm the import reaches `ready` with no evidence failures.

## Commands Run

```text
cd app/backend && python -m pytest -q -p no:cacheprovider
  -> 9347 passed, 261 skipped, 80 deselected
cd app/backend && python -m pytest -q -p no:cacheprovider tests/exam_eligibility tests/exam_intelligence/test_registry_actions.py
  -> 455 passed
cd app/backend && python -m app.exam_eligibility.packs.lint ../../workbench/eligibility/packs/*/20*.json
  -> all seven ok, 0 errors
PR_BODY_FILE=workbench/reports/ELIG-PACK-2_pr_body.md node scripts/validate-pr-body.js
  -> pass
```

Frontend suite, build and bundle budget were not run: no frontend file changed.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd96hQC8nmoiKmuvgBz8
