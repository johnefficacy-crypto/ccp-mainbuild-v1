<!-- PR title: OPS-EVID-1: record REG-FIX-1 and SEC-FIX-1 operator evidence and register their gates -->
<!-- Label: click-through-na -->

## Summary

Records the operator's 2026-12-03 production evidence for REG-FIX-1 (migration 312) and SEC-FIX-1 (migration 311) and registers both gates under a new track `platform-data-security-fixes`. Documentation only.

## Problem / Gap Addressed

No registry gate existed for REG-FIX-1 or SEC-FIX-1, so their production validation and the 313 regression found during SEC-FIX-1 verification were not tracked in the operator-validation registry.

## Implemented in This PR

- [x] Committed both operator evidence records byte-for-byte under `docs/operator-validation/evidence/`.
- [x] Added track `platform-data-security-fixes` (owner Platform) to `registry.json`.
- [x] Gate `reg-fix-1-registry-data`: `passed`, terminal (`review_by` null), one defect found and fixed (`reg-fix-1-out-of-band-apply`).
- [x] Gate `sec-fix-1-client-lockdown`: `partial_pass`, `review_by` 2026-12-17T12:00:00Z. Its three defects are recorded as found, and as fixed with a reference to PR #1243 / SEC-CONTAIN-1. Its blocker is migration 316 not yet merged and applied.
- [x] Regenerated `INDEX.md` with `node scripts/operator-validation.js --write`.

## Remaining Work / Intentionally Deferred

- SEC-FIX-1 stays `partial_pass` until PR #1243 (migration 316) is merged after migration 315 and applied. After that, SEC-FIX-1 verify Query 3 and Query 6 are re-run and a new evidence record is appended.
- **Pre-existing, out of scope:** nine gates already on `main` have a `review_by` in the past:
  - `gqr-s7-live-validation`, `ewp-semantic-evaluator-shadow-signoff`, `upsc-csat-set-b-production-validation`;
  - `v1-p1-migration-chain`, `v1-p2-rpc-rls-live-proof`, `v1-p4-migration-204-snapshot-review`;
  - `exam-intelligence-upsc-cse-staging-activation`, `cov-phase-01-mains-coverage-consolidation`, `essay-builder-266-live-validation`.

  Because of them, `--check` against the real clock fails, and the Operator Validation Registry workflow fails on this PR. It fails identically on any PR that touches these paths. Those gates need their own reconciliation PR.
- The SEC-FIX-1 evidence file's own Record table says `Result: passed`, which describes migration 311 itself. As instructed, the registry entry records `partial_pass` for the gate, and the evidence text is unchanged.

## Files Changed

- `docs/operator-validation/evidence/2026-12-03-reg-fix-1-registry-data-validation.md` (new, operator-supplied, unedited)
- `docs/operator-validation/evidence/2026-12-03-sec-fix-1-client-lockdown-validation.md` (new, operator-supplied, unedited)
- `docs/operator-validation/registry.json`
- `docs/operator-validation/INDEX.md` (generated)
- `workbench/reports/OPS-EVID-1_pr_body.md`

## API Contracts Touched

None.

## UI States Covered

None (no UI change).

## Accessibility Checklist

Not applicable: documentation and registry only.

## E2E Impact

None.

## Manual Test Checklist

- [x] Evidence files are byte-identical to the operator's attachments (`cmp`).
- [x] Every `implementation_refs` path exists on `main`.
- [x] New gates render in `INDEX.md` under "Platform data & security fixes".

## Commands Run

```bash
OPERATOR_VALIDATION_NOW=2026-07-15T00:00:00Z node scripts/operator-validation.js --write
# ✅ wrote docs/operator-validation/INDEX.md  (renderIndex does not depend on the clock; the override only bypasses the 9 pre-existing stale gates)
node --test scripts/__tests__/operator-validation.test.js
# tests 17, pass 17, fail 0
OPERATOR_VALIDATION_NOW=2026-07-15T00:00:00Z node scripts/operator-validation.js --check --changed-files <staged files>
# ✅ operator-validation registry is valid and synchronized.
node scripts/operator-validation.js --check
# ❌ 9 × "stale gate …" (pre-existing gates listed above); no other error
```

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd932QKhhX9SppTWPx1q
