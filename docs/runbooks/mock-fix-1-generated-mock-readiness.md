# MOCK-FIX-1 — generated-mock readiness on the live patterns

Use this runbook after PR #1318 (MOCK-FIX-1) is deployed. It confirms that generated mocks start only where the live exam pattern resolves, and that the marks frozen into each attempt match the pattern.

Code-side expectations (from the committed pattern packs). These are not live proof:

| Phase | Expected marking verdict |
|---|---|
| SSC CGL 2026 tier-i | resolves (2 marks/q, −0.5000) |
| UPSC CSE 2026 mains | `no_objective_sections` |
| PFRDA Grade A phase 1 | resolves |
| PFRDA Grade A phase 2 | resolves from Paper 2 only |
| IFSCA Grade A phase 1 | resolves |
| IFSCA Grade A phase 2 | resolves from Paper 2 only |
| NABARD Grade A phase 1 | resolves |
| NABARD Grade A phase 2 | `marks_per_question_varies` |

The content gates (base MCQ pool ≥ 30 per section, locked coverage, duration) still apply, so a phase whose marking resolves can still come back `thin_bank` or `blocked`.

Since MOCK-FIX-2 (PR #1322), a full mock is also timed from the pattern: a phase whose objective sections lack their own durations and that excludes a descriptive paper (PFRDA phase 2 without a Paper 2 duration) now returns `duration_missing`. Mode-by-mode checks are in `docs/runbooks/mock-fix-2-generated-mock-modes.md`.

1. Confirm the deployed backend SHA contains the MOCK-FIX-1 merge.
2. For each of the 8 phases, run the mock readiness report (`GET /api/admin/exam-intelligence/exams/{exam_id}/mock-readiness?exam_phase_id=…` with the server-side thresholds) and record each section's verdict, reasons, `marks_per_correct` and `marks_per_wrong`. Descriptive sections must not appear.
3. As a test learner, call `POST /api/study/mocks/generated/start` for each phase:
   - If the phase is ready, record `attempt_id` and read back `mock_attempt_responses.question_snapshot` for one question per section. `marks`, `negative_marks`, `section_index` and `section_name` must match step 2.
   - If it is not ready, record the 409 `detail.section_reasons`.
4. On one ready attempt, answer one question wrongly and one correctly, then submit. The score must equal `marks_per_correct − marks_per_wrong` for that section, and the result `section_breakdown` must show the pattern section names, not "General".
5. Start and submit one PYQ practice attempt spanning two subjects. The breakdown must show two subject-named sections and no deduction.
6. Record the outcomes per phase in one immutable evidence record under `docs/audits/` and attach it to the gate.

Do not mark the gate passed from unit tests or code inspection alone.
