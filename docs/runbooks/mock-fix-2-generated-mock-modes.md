# MOCK-FIX-2 — generated-mock modes, pattern timing and the learner launcher

Use this runbook after PR #1322 (MOCK-FIX-2) is deployed. It confirms which of the three generated mocks (full, short, topic) each live phase offers, that each attempt expires at its pattern time limit, and that the learner launcher on `/app/study/mocks` matches the backend.

Code-side expectations come from the committed pattern packs (`workbench/pattern/packs`). They are not live proof. Every ✅ also needs the live published pool and locked coverage: full needs ≥ 30 per section and ≥ its count; short and topic need ≥ their target.

| Phase | Full | Short | Topic sections |
|---|---|---|---|
| SSC CGL 2026 tier-i | 100 q · 60 min | 25 q (7/6/6/6) · 17 min (5+4+4+4) | all 4 · 36 s/q |
| NABARD Grade A phase 1 | 200 q · 120 min | 50 q · 30 min | all 8 · 36 s/q |
| NABARD Grade A phase 2 | `marks_per_question_varies` | same | none |
| PFRDA Grade A phase 1 | `duration_missing` | `duration_missing` | Paper 2 only · 48 s/q |
| PFRDA Grade A phase 2 | `duration_missing` ¹ | `duration_missing` ¹ | none (`duration_missing`) ¹ |
| IFSCA Grade A phase 1 | `duration_missing` | `duration_missing` | Paper 2 only · 72 s/q |
| IFSCA Grade A phase 2 | 50 q · 60 min | 13 q · 16 min | Paper 2 · 72 s/q |
| UPSC CSE 2026 mains | `no_objective_sections` | same | none |

Short-mock time is computed per section when every objective section has its own duration: section duration × (selected ÷ pattern count), rounded up per section, min 1 minute. SSC tier-i is 15 × 7/25 = 4.2 → 5 and 15 × 6/25 = 3.6 → 4, so 17 minutes in all.

¹ **Known data gap PAPER-TIME-1.** No duration is stored for PFRDA phase 2 Paper 2 (the objective paper). The phase total includes the excluded descriptive Paper 1, so it cannot time Paper 2, and every mode is `duration_missing`. Do not invent or back-fill a value to make the phase ready. The phase offers a generated mock only once an authored Paper 2 duration is stored.

1. Confirm the deployed backend SHA contains the MOCK-FIX-2 merge.
2. For each of the 5 exams, call `GET /api/study/mocks/generated/options?exam_id=…` as a test learner. Record, per phase, `modes.full` and `modes.short` (`ready`, `question_count`, `time_limit_mins`, `reasons`) and each `topic_sections[]` entry (`ready`, `reasons`, `question_counts`, `time_limit_mins_by_count`).
   - Only the phases of the exam's current cycle are listed. If an exam lists no phases, check `exam_cycles`: a newer active/open/expected cycle without imported phases hides the previous cycle's pattern. Record it as a defect; do not work around it.
   - PFRDA phase 2 must report `duration_missing` for full, short and its Paper 2 topic section (PAPER-TIME-1, footnote ¹). Any other result means a duration was stored; record where it came from.
3. For each mode reported ready, start it with `POST /api/study/mocks/generated/start` (`mode` = full / short; for topic, `section_id`, optional `topic_ids`, `question_count`). Record `attempt_id`, `question_count`, `time_limit_mins` and `expires_at`.
   - `expires_at − mock_attempts.started_at` must equal `time_limit_mins` (to the second the RPC took).
   - `mock_attempts.template_snapshot` must carry `mode`, `section_targets`, `time_limit_mins` and `topic_filter`.
   - `mock_generated_blueprints.readiness_snapshot.mode.outcome` must be `ready`.
   - For a topic start with `topic_ids`, every frozen question's `topic_id` or `microtopic_id` must be one of them.
4. For each mode reported not ready, the start must return 409 with `detail.sections[]` (`target`, `usable`, `reasons`) matching step 2, and write no attempt.
5. Leave one short attempt untouched past its `expires_at`. The auto-submit sweeper must submit it with `submitted_at = expires_at`.
6. In a browser as the test learner, open `/app/study/mocks`: the exam picker lists the tracked exams (no retired exam), the cards match step 2, a non-ready card shows plain-language reasons and no start button, and a start opens `/app/study/mocks/attempts/{id}`. There is no IBPS PO button.
7. Record the outcomes in one immutable evidence record under `docs/audits/` and attach it to the `mock-fix-2-live-modes` gate.

Do not mark the gate passed from unit tests or code inspection alone.
