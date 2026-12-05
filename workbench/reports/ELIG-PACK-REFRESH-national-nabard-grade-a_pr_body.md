## Summary
ELIG-PACK-REFRESH, pack 2 of 7: NABARD Grade A 2025.
- The 150 duplicated per-stream age relaxations collapse to 10 cycle-wide rules, plus a D26 `age_relaxation_policy` cancel on Protocol & Security.
- New rules: nationality (Indian citizens only) and PwBD suitability per post (Tables II–IV).
- The collapse alone leaves all 1,020 pre-existing golden entries identical. So does the full refresh.

Stacked on johnefficacy-crypto/ccp-mainbuild-v1#1276 (RBI). The two PRs share the golden snapshot and harness, so this branch is based on the RBI branch. Once #1276 merges, retarget this PR to `main`.

## Problem / Gap Addressed
ELIG-PACK-1 authored every age relaxation once per stream, 15 times over, because a cycle-wide relaxation could not then be cancelled for Protocol & Security. It also left nationality and PwBD sub-category clauses as not modelled. D22, D23 and D26 (PR #1275) now cover all three.

## Implemented in This PR
- [x] **D26 collapse.** 150 `relax_*_<stream>` rows become 10 cycle-wide `relax_*` rows. Value, scope, page, quote and clause are unchanged; only the explainer loses the per-stream post count. Protocol & Security gets `age_relaxation_policy_protocol_security` `{none: true}` (Section III c) note, p7). The report lists old → new.
- [x] **Golden proof of the collapse.** With only the collapse applied, profiles 1–10 × open/completed cycles give 1,020/1,020 identical entries. The comparison covers the summary bucket, cycle status, eligible-stream count, per-stream status and reasons, and the requirements verdict.
- [x] `nationality_set` `{allowed: [indian_citizen]}` (p1).
- [x] `pwbd_suitability`, 16 rows:
  - the same list for each of the 14 RDBS streams (Table II);
  - Legal, by sub-code, because its category (c) excludes CP (Table III);
  - Protocol & Security (Table IV). It is explanation only, because that post has no PwBD relaxation.
- [x] Not modelled 12 → 10: Advertisement (p.1) and Table II-IV are resolved. Section IV b.(ii) and (A)(iv) Finance get a new reason: they need D24/D27 fields on existing rules. Ambiguity 1's reading is updated for D26.
- [x] Golden profiles 11–20 cover pass, fail and missing for each new rule type. Pre-existing profiles 9 and 10 (PwBD) now carry `pwd_type` OL, which D23 reads. Their verdict stays `eligible`, and with that input the full refreshed pack is 1,020/1,020 identical.
- [x] `elig_schema_2_golden.json` is regenerated.

## Remaining Work / Intentionally Deferred
- **Operator re-import.** The rules on staging are verified, so the import must take the supersede path. Commit replaces the 10 matching identities and **archives** the 140 other verified per-stream relaxations and any verified rule the pack no longer carries. The new rules stay drafts until the review step.
  1. `POST /api/admin/exam-eligibility/packs/stage` (`pack`, `pdf`, `manifest`, `server_text`)
  2. `GET /api/admin/exam-eligibility/packs/{import_id}` until `ready`
  3. `POST …/{import_id}/commit` with `{"supersede": true}`
  4. `POST …/{import_id}/review` with `{"status": "verified", "reason": "...", "mode": "two_person"}`
- **Vocabulary gap.** The PwBD code list has no BA, BLA, BLOA, MDy or SD/SI. For Legal applicants with those disabilities, the relaxation shows as "to check".
- `docs/architecture/eligibility-notification-semantics.md` D26 still says "the pack is not changed here". This PR is data only, so the doc is not edited.
- graphify is not installed. Corpus shape is unchanged, so `corpus-readiness.md` was not regenerated.

## Files Changed
- `workbench/eligibility/packs/national-nabard-grade-a/2025.json`
- `workbench/eligibility/packs/national-nabard-grade-a/2025.report.md`
- `app/backend/tests/exam_eligibility/_pack_golden.py`
- `app/backend/tests/fixtures/elig_schema_2_golden.json`
- `workbench/reports/ELIG-PACK-REFRESH-national-nabard-grade-a_pr_body.md`

## API Contracts Touched
None. Pack data only.

## UI States Covered
None. There is no frontend change.

## Accessibility Checklist
- [x] No UI change in this PR.

## E2E Impact
None.

## Manual Test Checklist
- [ ] Stage, commit with supersede and review on staging. Confirm the 140 per-stream relaxations are archived and Protocol & Security shows "No age relaxation applies".

## Commands Run
- `python -m app.exam_eligibility.packs.lint ../../workbench/eligibility/packs/national-nabard-grade-a/2025.json` → ok, 0 errors, 0 warnings. Rules 211 → 89.
- Verdict comparison with the collapse only → 1,020/1,020 identical. With the full refresh → 1,020/1,020 identical.
- `python -m tests.exam_eligibility._golden_snapshot`
- `python -m pytest -q -p no:cacheprovider tests/exam_eligibility` → 860 passed, 8 skipped.
- `PR_BODY_FILE=workbench/reports/ELIG-PACK-REFRESH-national-nabard-grade-a_pr_body.md node scripts/validate-pr-body.js`

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd96hQC8nmoiKmuvgBz8
