## Summary

ELIG-2 implements decision ELIG-D12 (A', 2026-12-03). Until now only an expected / open / active cycle could drive a verdict, so an exam went silent between notifications. Now:

- With no current verified cycle, the most recent verified **completed** cycle governs, and every verdict names its basis (`current_notification` or `latest_notification`).
- No date is projected. The engine states **eligible-until** (and **eligible-from** for an aspirant who is too young) from the date of birth, the DOB window and the relaxations that apply.
- Under the fallback, a relaxation that depends on reserved posts is a fact about the last cycle, not a verdict input.
- Rules that differ between the two latest verified cycles are flagged.
- Admins get a route to link a stream to a cycle (`exam_cycle_streams`).

No migration. Nothing is seeded or verified by this PR.

## Problem / Gap Addressed

- `_load_cycle_rules` and `public_rules` read only cycles in expected / open / active. Once a cycle completed, the exam lost its cycle verdict and its published rules until the next notification was verified.
- Nothing told an aspirant how long they stay inside an age limit.
- A zero in last year's vacancy table would have produced a hard `not_eligible` for next year.
- Ingest could not create an `exam_cycle_streams` row through the API, although cycle rules need one (composite FK, migration 248).

## Implemented in This PR

- [x] **L1 selection + basis.** `cycle_selection.select_governing_cycle(cycles)`: current verified cycle (latest `notification_date`, tie on id) → `current_notification`; else latest verified `completed` → `latest_notification`; else none. `cancelled` / `closed` never govern. Used by both the evaluator and the public rules route.
- [x] **No extra round trip.** The one batched `exam_cycle_stream_eligibility` read now also returns verified `completed` cycles. `exam_cycles` is still never read on its own by the summary (asserted in tests).
- [x] **Fallback and reserved posts.** Under `latest_notification`, a verdict that is inside the age limit only with a `requires_reserved_posts` relaxation — whether the last cycle reserved posts or not — is `conditional`: "Depends on the next notification's reserved posts. In RBI Grade B 2026, DSIM had 0 ST posts." Under `current_notification` the vacancy table decides exactly as before.
- [x] **L2 eligible-until / eligible-from** on the age check, any basis, with the whole-year rule, the day-offset fallback, the ceiling-age clamp and the 29 Feb rule. Null when the date of birth or `age_as_on` is missing; nothing is measured against today.
- [x] **L3 changed-rule flags.** Public route: `changed_since_previous` (true / false / null) and `previous_value` per cycle rule, plus `previous_cycle` and `removed_since_previous`. Summary: one "Changed since <previous cycle>: …" explanation per stream, from the same batched read.
- [x] **L4 admin route** for `exam_cycle_streams`: GET / POST / PATCH, audited, cache-invalidating; an availability change demotes that stream's verified cycle rules to draft with one audit row each. No DELETE.
- [x] **L5 aspirant UI.** "Likely eligible" / "Likely not eligible" / "Needs a check" / "Can't tell yet" under the fallback, with one line naming the notification. Eligible-until / eligible-from under each verdict. "Changed in <cycle>" tag with the previous value in the rules panel.
- [x] **Docs.** ELIG-D12 (A') in §1, the RBI Grade B 2026 block in §4 (2025 marked superseded), seven new fixtures and the date arithmetic in §5.

## Remaining Work / Intentionally Deferred

- Out of scope per the brief: authoring or verifying data, notifying aspirants when a verdict changes, any projection of the next cut-off date, SIDBI identity.
- Not validated live. No deployed environment or Supabase was available; operator validation is pending.
- `graphify update .` was not run: graphify is not installed in this environment.
- `docs/status/corpus-readiness.md` is not regenerated: this PR does not change the shape of the corpus.

### Decisions made where the brief was silent, and deviations

1. **Commits.** L1, L2 and L3 share one commit (`a756d26`). They change the same functions in `cycle_semantics.py` and `evaluator.py` and could not be split into commits that each pass the suite. The other steps are separate commits.
2. **Two existing assertions changed** (listed under Files Changed). Both encode the behaviour ELIG-D12 replaces. The mission-control timing and cache tests are untouched and pass.
3. **Public route picks the governing cycle among cycles that have verified rules**, like the summary does. Before, a newer current verified cycle with no verified rules yet was shown with an empty rule list while the summary used the older one; the two now agree. A cycle without rules governs only when no cycle of the exam has any.
4. **Several current cycles.** The summary band still lists every current verified cycle, as before. `basis_cycle` on the item is the governing one (latest notification).
5. **Previous cycle for the flags** is the verified cycle notified just before the governing one, among expected / open / active / completed. Cancelled and closed cycles are never compared.
6. **Rules the new cycle dropped** are reported too: `(removed)` in the summary line and `removed_since_previous` on the public route. A rule that is new has `changed_since_previous: true` and `previous_value: null`.
7. **Vacancy table missing under the fallback.** The verdict is `conditional` with "Depends on the next notification's reserved posts." and no count. (Under a current notification this stays `unknown`, as before.)
8. **Eligible-until under the fallback counts the reserved-posts relaxation** and says so: "This counts a relaxation that applies only if posts are reserved."
9. **Too old already:** `eligible_until` is null rather than a date in the past.
10. **29 Feb.** The anniversary is taken as 28 Feb in a non-leap year, as the brief requires. This can be one day earlier than the window arithmetic alone allows, never later.
11. **PATCH response** carries an extra `demoted_rule_ids` list.
12. **Explanation wording.** The relaxation is written as "+3 years relaxation", not "+3 OBC": the total can combine several relaxations.

## Files Changed

Backend
- `app/backend/app/exam_eligibility/cycle_selection.py` (new) — selection, basis, rule comparison.
- `app/backend/app/exam_eligibility/evaluator.py` — widened batched read, `_governing_plan`, basis fields, changed line.
- `app/backend/app/exam_eligibility/cycle_semantics.py` — `evaluate_age` (fallback, dates), `evaluate_cycle_stream(basis=, stream_name=)`.
- `app/backend/app/exam_eligibility/public_rules.py` — governing cycle, basis, changed flags.
- `app/backend/app/api/admin_exam_eligibility.py` — cycle ↔ stream routes.

Tests
- `app/backend/tests/exam_eligibility/test_elig_2_fixtures.py` (new, 19 tests; one per §5 fixture, named after it).
- `app/backend/tests/exam_eligibility/test_admin_elig_2_cycle_streams.py` (new, 15 tests).
- `app/frontend/src/features/exam-eligibility/__tests__/elig2Surfaces.test.js` (new, 7 tests).

Frontend
- `app/frontend/src/features/exam-eligibility/ExamStreamBreakdown.jsx`
- `app/frontend/src/features/exam-eligibility/ExamEligibilityRules.jsx`
- `app/frontend/src/features/exam-eligibility/EligibleExamsCard.jsx`

Docs
- `docs/architecture/eligibility-notification-semantics.md`
- `workbench/reports/ELIG-2_pr_body.md`

### Changed existing tests (with justification)

- `tests/exam_eligibility/test_cycle_eligibility.py::test_summarize_cycle_band_excludes_non_current_cycle` — `completed` removed from the loop. A verified completed cycle now governs by decision ELIG-D12. `cancelled` and `closed` are still asserted to be excluded.
- `tests/exam_eligibility/test_elig_1_fixtures.py::test_upsc_cse_streamless_obc_relaxation` — the exact key set of `cycle_evaluation` gains the four additive keys.

## API Contracts Touched

### Eligibility summary — `GET /api/exams/eligibility-summary` (additive)

Every item:

```json
{
  "exam_id": "…", "slug": "rbi-grade-b", "name": "RBI Grade B",
  "reasons": [], "missing_fields": [], "explanations": [],
  "streams": [{"stream_id": "…", "stream_key": "general", "name": "General", "status": "eligible",
               "reasons": [], "missing_fields": [], "explanations": [], "advantages": [],
               "basis": null, "basis_cycle": null}],
  "cycle": {
    "status": "conditional",
    "cycles": [{
      "cycle_id": "…", "cycle_name": "RBI Grade B 2026", "year": 2026,
      "cycle_status": "completed", "notification_date": "2026-04-29",
      "cutoff_date": null, "source_url": null, "verified_at": null,
      "status": "conditional",
      "basis": "latest_notification",
      "streams": [{
        "stream_id": "…", "stream_key": "dsim", "name": "DSIM",
        "status": "conditional",
        "reasons": ["Depends on the next notification's reserved posts. In RBI Grade B 2026, DSIM had 0 ST posts."],
        "missing_fields": [], "explanations": ["…"], "advantages": [],
        "basis": "latest_notification",
        "basis_cycle": {"id": "…", "cycle_name": "RBI Grade B 2026", "year": 2026, "notification_date": "2026-04-29"},
        "eligible_until": "2027-05-31", "eligible_from": null,
        "cutoff_date": null, "source_url": null, "verified_at": null
      }]
    }]
  },
  "cycle_evaluation": null,
  "basis": "latest_notification",
  "basis_cycle": {"id": "…", "cycle_name": "RBI Grade B 2026", "year": 2026, "notification_date": "2026-04-29"},
  "stream_unit": "stream", "eligible_stream_count": 0, "total_stream_count": 3
}
```

- `basis`: `"current_notification"` | `"latest_notification"` | `null` (no governing cycle). `basis_cycle`: `{id, cycle_name, year, notification_date}` | `null`.
- Baseline `streams[]` entries carry `basis: null`, `basis_cycle: null` (they are not cycle verdicts).
- `cycle_evaluation` (stream-less exams): `{status, reasons, missing_fields, explanations, advantages, basis, basis_cycle, eligible_until, eligible_from}`.
- `eligible_until` / `eligible_from`: `YYYY-MM-DD` | `null`.
- A stream's `explanations` may end with `"Changed since <cycle_name>: <rule labels>"`.
- The four-state contract and bucket semantics are unchanged.

### Public eligibility rules — `GET /api/exam-intelligence/exams/{slug}/eligibility-rules` (additive)

```json
{
  "exam_id": "…", "slug": "rbi-grade-b", "verified_only": true,
  "cycle": {"id": "…", "cycle_name": "RBI Grade B 2026", "year": 2026, "status": "open",
            "notification_date": "2026-04-29", "source_url": null},
  "streams": [{"id": "…", "stream_key": "dsim", "name": "DSIM", "unit": "stream"}],
  "stream_unit": "stream",
  "baseline": [],
  "cycle_rules": [{
    "id": "…", "stream_id": null, "scope": "all", "rule_type": "age_relaxation",
    "value_num": null, "value_text": null, "value_json": {"kind": "category", "category": "obc", "years": 5, "…": "…"},
    "is_knockout": true, "explainer": null, "clause_ref": null, "worked_example": null,
    "source": {"document_title": null, "page_start": null, "page_end": null, "url": null},
    "cutoff_date_basis": null, "cutoff_date": null,
    "changed_since_previous": true,
    "previous_value": {"value_num": null, "value_text": null, "value_json": {"kind": "category", "category": "obc", "years": 3, "…": "…"}}
  }],
  "marks_policy": null,
  "has_verified_rules": true,
  "basis": "current_notification",
  "basis_cycle": {"id": "…", "cycle_name": "RBI Grade B 2026", "year": 2026, "notification_date": "2026-04-29"},
  "previous_cycle": {"id": "…", "cycle_name": "RBI Grade B 2025", "year": 2025, "notification_date": "2025-09-10"},
  "removed_since_previous": [{"stream_id": null, "scope": "all", "rule_type": "age_relaxation",
                              "previous_value": {"value_num": null, "value_text": null, "value_json": {"…": "…"}}}]
}
```

- `changed_since_previous`: `true` | `false` | `null` (no previous verified cycle). `previous_value` is present only when it is `true`; it is `null` for a rule the previous cycle did not have.
- `cycle.status` may now be `completed` (then `basis` is `latest_notification`).
- With no governing cycle: `cycle`, `basis`, `basis_cycle`, `previous_cycle` are `null`, `cycle_rules` and `removed_since_previous` are `[]`.
- Round trips are unchanged: the previous cycle's rules come from the same rules read.

### Admin — cycle ↔ stream links (new; permission `exam_eligibility.manage`)

`POST /api/admin/exam-eligibility/cycles/{cycle_id}/streams`

```json
{"stream_id": "<uuid>", "availability": "offered", "vacancy_count": 12, "metadata": {"note": "…"}}
```

→ `200`

```json
{"cycle_stream": {"id": "…", "exam_cycle_id": "…", "stream_id": "…", "availability": "offered",
                  "vacancy_count": 12, "status": "active", "metadata": {"note": "…"},
                  "created_at": "…", "updated_at": "…"}}
```

- `availability`: `offered` | `not_offered` | `expected` (required). `vacancy_count`: integer ≥ 0, optional. `metadata`: object, optional. Unknown fields → 422.
- `404 cycle_not_found`.
- `422 {"error": "stream_not_in_exam", "errors": [{"path": "stream_id", "message": "…"}]}` — the stream belongs to another exam or does not exist.
- `422 {"error": "invalid_availability", "errors": [{"path": "availability", "message": "…"}]}`.
- `409 {"code": "CYCLE_STREAM_EXISTS", "cycle_stream_id": "…", "message": "…"}` — the pair is already linked.
- Audit action `exam_cycle_stream.create`; the eligibility rules cache is invalidated.

`PATCH /api/admin/exam-eligibility/cycles/{cycle_id}/streams/{stream_id}`

```json
{"availability": "not_offered", "vacancy_count": 0, "metadata": {}}
```

→ `200`

```json
{"cycle_stream": {"…": "…"}, "demoted_rule_ids": ["<rule uuid>"]}
```

- All three fields are optional; at least one is required (422 otherwise). `vacancy_count: null` clears it.
- `404 cycle_not_found` / `404 cycle_stream_not_found`.
- `409 {"code": "CYCLE_STREAM_HAS_DEPENDENTS", …}` — migration 242's guard: phases of the cycle are bound to the stream, so it must stay offered or expected.
- When `availability` changes, every **verified** `exam_cycle_stream_eligibility` row of that (cycle, stream) is set to `draft` (`verified_by` / `verified_at` cleared), each with an `eligibility_cycle_rule.demote` audit row. Cycle-wide rows are not touched.
- Audit action `exam_cycle_stream.update`; cache invalidated.

`GET /api/admin/exam-eligibility/cycles/{cycle_id}/streams` → `200 {"items": [cycle_stream, …]}`; `404 cycle_not_found`.

There is no DELETE: a stream the cycle does not offer is `not_offered`.

## UI States Covered

- **Loading state:** unchanged ("Loading eligibility…").
- **Empty state:** ✅ with no governing cycle at all the being-verified copy still shows (tested).
- **Error state:** unchanged (honest load error).
- **Success feedback state:** n/a — read-only surfaces.
- **Latest-notification state (new):** ✅ "Likely eligible" / "Likely not eligible" / "Needs a check" / "Can't tell yet"; one line "Based on the <cycle> notification (latest). The next notification may change posts, reservation or criteria."; "Streams · latest notification"; "Likely eligible for N of M streams".
- **Current-notification state:** ✅ wording unchanged, no basis line (tested).
- **Age dates:** ✅ "Within the age limit for age cut-off dates up to 14 Mar 2029." / "Minimum age is met for age cut-off dates from 10 Jan 2027." under the verdict; the full sentence, which says the next cut-off date is not known, is in the "Why?" list.
- **Changed rules:** ✅ "Changed in <cycle>" pill with "Previously: …" or "Not in the previous notification."; no tag when the flag is false or null.

No internal state is shown: no counts of verified or missing rows, no review status.

## Accessibility Checklist

- [x] All icon-only controls have `aria-label` — none added.
- [x] Form controls have visible labels — none added.
- [x] Status is not conveyed by color alone: every pill carries its text label ("Likely eligible", "Changed in …").
- [ ] Keyboard interaction was not tested by hand. The new content is plain text inside existing `<details>` / list markup.
- [x] Screen-reader-friendly text: the band's `aria-label` reads "Latest-notification stream eligibility" under the fallback.

## E2E Impact

- [x] I checked whether this change affects the critical E2E flows in `app/frontend/e2e/`. It does not touch attempt, submit→review or report→drill.
- **Flows affected:** None.
- **`data-testid`s added:** `basis-line`, `rules-basis-line`, `rule-changed-<id>`, `rule-previous-<id>`, `<why-id>-eligible-until`, `<why-id>-eligible-from`. No existing testid was changed.

## Manual Test Checklist

- [ ] Not done. No live Supabase with a verified completed cycle was available here. To check after deploy: mark a verified cycle `completed` with no current cycle for the exam and open `/app/eligibility/exams/<slug>` — the verdicts should read "Likely …" with the basis line; set the cycle back to `open` and the wording returns.
- [ ] Operator: POST a cycle ↔ stream link, then PATCH its availability and confirm the demotion audit rows.

## Commands Run

```
cd app/backend && python -m pytest -q -p no:cacheprovider tests/exam_eligibility
cd app/backend && python -m pytest -q -p no:cacheprovider
cd app/frontend && CI=true npx react-scripts test --watchAll=false
cd app/frontend && npm run build
cd app/frontend && npm run check:bundle-budget
PR_BODY_FILE=workbench/reports/ELIG-2_pr_body.md node scripts/validate-pr-body.js
```

Results:

- Backend eligibility tests (`tests/exam_eligibility`): 326 passed.
- Backend full suite: 9188 passed, 261 skipped, 80 deselected.
- Frontend full suite: 240 suites, 2520 tests passed.
- `npm run build`: compiled.
- Bundle budget: `main.7c9ddb85.js` 194.8 KB gzip (budget 220.0 KB) — passed.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01CFTd96hQC8nmoiKmuvgBz8
