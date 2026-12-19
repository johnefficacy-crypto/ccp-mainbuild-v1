# MOCK-FIX-3 — locked timing blocks for generated mocks

Use this runbook after the MOCK-FIX-3 PR and migration `342_mock_fix_3_timing_blocks.sql` are deployed. It confirms that:

- migration 342 landed with every phase still `composite`;
- a papered phase (SEBI Grade A 2025 Phase I) locks at its paper boundary;
- a composite phase with 15-minute sections (SSC CGL Tier I) stays one unlocked sitting;
- the server owns every block transition.

Locked decisions: D4, MF3-a..d. Locks come from the pattern, never from aspirant choice:

- a paper (sections sharing `paper_label` with `paper_duration_mins`) always locks at its boundary;
- a section locks only when its phase's `exam_phases.section_timing = 'sectional'`;
- topic mocks never lock.

## Expected block plans (derived from the committed pattern packs, not live data)

| Phase | Full | Short | Topic |
|---|---|---|---|
| SEBI Grade A phase 1 | Paper 1 · 60 min → Paper 2 · 40 min (locked) | Paper 1 · 16 min → Paper 2 · 11 min (locked) | 1 unlocked block |
| PFRDA Grade A phase 1 | Paper 1 · 60 → Paper 2 · 40 (locked) | 17 → 11 (locked) | 1 unlocked block |
| IFSCA Grade A phase 1 | Paper 1 · 60 → Paper 2 · 60 (locked) | 17 → 16 (locked) | 1 unlocked block |
| SSC CGL tier-i | 1 unlocked block · 60 min | 1 unlocked block · 17 min | 1 unlocked block |
| Every other phase | 1 unlocked block | 1 unlocked block | 1 unlocked block |

A phase whose Phase I is still `duration_missing` (MOCK-FIX-2 runbook) offers no mock, so it has no plan.

## 1. Dry-run and apply the migration

1. Run `SELECT MAX(version) FROM schema_migrations;` and confirm 341 is the latest applied version.
2. Dry-run with `supabase db push --dry-run` and confirm only `342_mock_fix_3_timing_blocks.sql` is pending.
3. Apply with `supabase db push`.
4. Validate, and confirm every row reads `PASS`:

   ```bash
   psql "<SESSION_POOLER_URI>" -v ON_ERROR_STOP=1 -f app/supabase/validation/validate_mock_fix_3.sql
   ```

   The checks cover: the column, its default and its CHECK constraint; `current_block_index` and `block_state`; every phase still `composite`; RLS still enabled on `mock_attempts`.

Deploy order: the backend may ship before the migration. Until `exam_phases.section_timing` exists, every new attempt freezes an unlocked plan with reason `locks_unavailable`. Attempts started before the migration stay unlocked for their whole life.

## 2. Live smoke — SEBI Grade A 2025 Phase I (paper locking)

1. As a test learner, start a short mock: `POST /api/study/mocks/generated/start` with `mode = short`.
2. `mock_attempts.template_snapshot.timing_blocks` must show:
   - `locked = true`;
   - two blocks, `paper` "Paper 1" (960 s) and then Paper 2 (660 s);
   - `section_indexes` matching the frozen `sections[].section_index`.

   `expires_at − started_at` must be 27 min.
3. `GET /api/study/mocks/attempts/{id}` must return `blocks_locked = true`, `current_block_index = 0` and `current_block_remaining_sec ≤ 960`.
4. In the browser, the header shows "Paper 1 · 1 of 2" and the block clock, and Paper 2 questions are disabled in the palette.
   - On the last Paper 1 question, "Next section" opens the confirmation ("Unused time is lost").
   - Confirm. You land on Paper 2 with an 11:00 clock.
   - Paper 1 questions open read-only.
   - `mock_attempts.current_block_index = 1`, `block_state.blocks[0].close_reason = 'advanced'`, and `expires_at = closed_at + 660 s`.
5. Try to answer a Paper 1 question through the API: `POST …/answer` must return 409 `{"code":"block_closed","current_block_index":1}`.
6. Start a second short mock and leave Paper 1 untouched past 16 minutes. The next state read must show:
   - `current_block_index = 1`;
   - `blocks[0].close_reason = 'expired'`, with `closed_at` equal to the block-0 deadline;
   - in the browser, the "Time's up for Paper 1" notice.
7. Leave that attempt past its last deadline. The attempt must be auto-submitted, with `submitted_at` equal to the last block's deadline, either by the next read or by the sweeper.
8. On its result, the CORR-1 classification flags as time-pressured only the questions of blocks that closed `expired` or used ≥ 95% of their time.

## 3. Live smoke — SSC CGL Tier I (stays unlocked)

1. Start a full and a short mock.
2. `template_snapshot.timing_blocks.locked` must be `false`, with one `phase` block.
3. The state read must show `blocks_locked = false` and `current_block_remaining_sec = null`.
4. The header shows the overall timer, and every section is reachable.
5. `POST …/blocks/advance` must return 422.

## 4. Record

Record the outcomes in one immutable evidence record under `docs/operator-validation/evidence/` and attach it to the `mock-fix-3` gate. Do not mark the gate passed from unit tests or code inspection alone.

Out of scope: setting `sectional` on any exam is pattern-data work and needs its own reviewed change.
