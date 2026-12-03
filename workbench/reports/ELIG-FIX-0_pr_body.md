Title: fix(eligibility): ELIG-FIX-0 demote every unsourced verified exam eligibility rule to draft (migration 314)

## Summary

Data-fix migration `314_elig_fix_0_demote_unsourced_eligibility_rules.sql` moves every `exam_eligibility_rules` row that is `reviewer_status='verified'` with `source_document_id IS NULL` to `draft`. Each row gets one `admin_audit_logs` row (`notes='ELIG-FIX-0'`). The fix runs in one transaction, is idempotent, and its self-checks raise on failure. This implements decisions D9 and D11 in `docs/architecture/eligibility-notification-semantics.md`. It is an approved one-time exception, of the same class as REG-FIX-1, to operator-UI-only authoring.

**Merge order:** migration 313 belongs to PR #1237 (`313_enforce_mock_question_bank_rls_gate.sql`, unrelated). That PR is already merged on `main`, so 314 is the next contiguous number and the `migration-numbers` check passes. If #1237 were ever reverted, this PR would need renumbering; it creates and touches no 313 file.

## Problem / Gap Addressed

Production has 47 eligibility rules (upsc-cse 11, ibps-po 8, rbi-grade-b 7, sebi-grade-a 7, sbi-po 7, rrb-ntpc 7). All 47 are `verified` and none has a source document: migration 110 seeded them as `verified`, with only a homepage URL as source. Several values are wrong; for example, RBI SC/ST `age_max` is 32 instead of 35. Aspirants therefore receive eligibility verdicts that no official notification backs.

## Implemented in This PR

- [x] Migration 314 is data-only. Target set: `reviewer_status='verified' AND source_document_id IS NULL`, with no exam or slug filter and no production-identity guard.
- [x] Per row, in order:
  - an audit row: `actor_id`/`actor_email` NULL, `action='eligibility_rule.demote'`, `entity_type='exam_eligibility_rule'`, `entity_id=id::text`, `notes='ELIG-FIX-0'`, and `new_value={from_status, to_status, reason:'unsourced_verified_rule', exam_id, scope, rule_type, value_num, value_text, stream_id, source_url}`;
  - then `reviewer_status='draft'`, `verified_by=NULL`, `verified_at=NULL`, `updated_at=now()`.
- [x] Self-checks raise, rolling everything back, if any unsourced verified row remains or if the audit-row delta differs from the demoted count. A NOTICE reports the demoted count.
- [x] Behavioural SQL regression `app/supabase/tests/regression_314_elig_fix_0.sql`.
- [x] Static contract test `app/backend/tests/test_elig_fix_0_migration.py`, which also pins the regression's two fix-body copies to the migration body.
- [x] Backend test for the post-fix empty-summary path, covering the summary and the `/api/exams` overlay.

## Remaining Work / Intentionally Deferred

- Re-authoring and verifying rules through `review_exam_eligibility_rule` is ELIG-INGEST-1. Evaluator, schema, admin API and UI changes are ELIG-1.
- Until rules are re-authored, `GET /api/exams/eligibility-summary` returns `rule_count=0` and empty buckets for every exam. `EligibleExamsCard` then shows its existing "We haven't published baseline eligibility rules yet" state, and the `/api/exams` eligibility filter treats every exam as `not_yet`.
- **Stale verdicts after apply:** the evaluator's rules cache (`_RULES_CACHE`, TTL 600 s, `app/exam_eligibility/evaluator.py:39`) can serve the old verified rules for up to 10 minutes per worker after the migration applies. No code change is made; a worker restart clears it immediately if needed.
- Pre-existing, unrelated to this PR: the backend trust-guard test fails on `main` because of CYC-1's `cycle_bulk_import.py` (see Commands Run).
- Pre-existing, unrelated to this PR: `regression_248_exam_stream_eligibility.sql` fails at "new rule_type cannot be verified (fail-closed)". Migration 254 deliberately dropped that CHECK, and 314 adds and removes no constraint, so the stale assertion is left for a separate fix.

## Files Changed

- `app/supabase/migrations/314_elig_fix_0_demote_unsourced_eligibility_rules.sql` (new)
- `app/supabase/tests/regression_314_elig_fix_0.sql` (new)
- `app/backend/tests/test_elig_fix_0_migration.py` (new)
- `app/backend/tests/exam_eligibility/test_evaluator.py` (one test added)
- `workbench/reports/ELIG-FIX-0_pr_body.md` (this file)

## API Contracts Touched

None changed in shape. `GET /api/exams/eligibility-summary`, `GET /api/exams`, `GET /api/exams/eligibility/me`, `GET /api/exams/{slug}` and `GET /api/study/mission-control` (`eligibility_summary`) return the same keys; only the data changes (empty buckets, `rule_count: 0`).

## UI States Covered

- `EligibleExamsCard`: the existing `rule_count=0` state (`EmptyStateView`, `hasRules=false`, `src/features/exam-eligibility/EligibleExamsCard.jsx:229-241`), already covered by the test "shows admin-side empty copy when no rules are published yet".
- `ExamIntelligenceCatalogue` does not read the eligibility summary (its test asserts this), so it is unaffected.

## Accessibility Checklist

- [x] No UI change.

## E2E Impact

None. No e2e spec or fixture depends on migration-110 rules being verified (checked `app/frontend/e2e`).

## Manual Test Checklist

- [ ] Operator, before apply: `select reviewer_status, (source_document_id is null) as unsourced, count(*) from public.exam_eligibility_rules group by 1,2;` should show 47 verified and unsourced.
- [ ] Apply 314. The NOTICE reads `elig-fix-0: demoted 47 ...`.
- [ ] After apply: the same query shows 47 draft; `select count(*) from public.admin_audit_logs where notes='ELIG-FIX-0';` returns 47.
- [ ] Re-apply (or check `schema_migrations`). A second run reports `demoted 0` and writes no audit rows.
- [ ] After 10 minutes or a worker restart, the Today eligibility card shows the "not published yet" state.

## Commands Run

- Local Postgres 16, Supabase auth/storage/roles stubbed: replayed every migration 001–314 in order (all applied). The fresh 110 seed ended as 56 rows `draft` with stamps NULL and 56 ELIG-FIX-0 audit rows. Re-applying 314 reported `demoted 0` and added no audit rows.
- `psql -f app/supabase/tests/regression_314_elig_fix_0.sql`: all PASS, `ALL RG314 CHECKS COMPLETE`.
- `pytest app/backend` (Python 3.12): 8789 passed, 261 skipped, 1 failed. The one failure, `tests/exam_intelligence/test_registry_actions.py::test_TRUST_GUARD_no_auto_apply_path_exists`, is pre-existing: it fails identically on clean `origin/main` (8501875a) because CYC-1's `exam_intelligence/cycle_bulk_import.py` (PR #1238) writes `exam_cycles` directly. This PR does not touch that file.
- `pytest tests/test_elig_fix_0_migration.py`: 17 passed.
- `CI=true npx react-scripts test --watchAll=false src/features/exam-eligibility src/pages/exam-intelligence`: 3 suites, 38 tests passed.

DB access: no live database was used. Corpus shape is unchanged, so `docs/status/corpus-readiness.md` is not regenerated.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd932QKhhX9SppTWPx1q
