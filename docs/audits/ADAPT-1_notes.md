# ADAPT-1 — Adaptive mock mode: implementation notes

- **Branch:** `feat/ADAPT-1`, from `origin/main` `cf0ba37` (contains EXPO-1 `cf29c53`, TREND-1 `0e34b7a`, TIME-1 `3363c65`, CORR-1 `4bc9a91`).
- **Mode:** code and tests. No migration, no live DB, no network.
- **Locked decisions:** A1–A11 are inlined in the ADAPT-1 brief. `docs/audits/INV-ADAPT-01_adaptive_mock.md` (on main) was read for context.

## Preflight

### P1 — tree and base
- **PASS.** The tree was clean, and the branch was created from `origin/main` after `git fetch`.
- All four merges (EXPO-1, TREND-1, TIME-1, CORR-1) are ancestors of the base.

### P2 — the seam
- **Where it plugs in:** `_select_section` (`mock_blueprint_selection.py:488`) records the `personalization` rung as an inert no-op (`:543`). Each section receives its same-tier pool (after TIER-1), its target, `seen`, `seed` and `now`.
- **The hook:** ADAPT-1 adds one input, `adaptive=None` (an `AdaptiveSignals`), to `build_blueprint_with_selection` (`:672`). It is consumed only in `_select_adaptive_section` (`:585`), which the non-fallback branch calls (`:844`).
- **Unchanged without the hook:** with `adaptive is None`, `_select_adaptive_section` returns exactly `_select_section(...)`. full / short / topic never pass `adaptive`.
- **Tier-fallback sections** (same tier short of the target) never adapt (`:855`, `detail: tier_fallback`).
- **Byte-identity check:** a script ran 18 configurations (3 modes × 3 seeds × with/without seen history) against a worktree of `origin/main` and against this branch. It compared `question_ids` + `selector_snapshot` + `readiness_snapshot`, and the outputs are byte-identical (86 872 bytes each).
- **No observable change to shipped modes → not a STOP.**

### P3 — bank question → topic node
- **Since migration 270** (`270_pyq_projection_microtopic_fidelity.sql:3-17`): `mock_question_bank.topic_id` is the top-level topic and `microtopic_id` is the child. Before 270, a microtopic tag landed in `topic_id`.
- **Frozen snapshots** carry both fields (`mock_engine.py:312-313`), which is how history maps.
- **Rule** (`AdaptiveSignals.node_for`, `adaptive_signals.py:67`), first match wins:
  1. the roadmap macro for `topic_id` (so a legacy micro in `topic_id` rolls up to its parent);
  2. else the roadmap macro for `microtopic_id`;
  3. else `topic_id`;
  4. else `microtopic_id`.
- **Pool rows use the same rule** (`adaptive_mix.row_node`).

### P4 — roadmap
- **Inputs:** `build_roadmap(sb, user_id, exam_id, *, now)` (`roadmap.py:426`) runs `load_roadmap_inputs` (`:99`) then `derive_roadmap` (`:314`).
- **Output per macro topic:** `state` (mastered / studied / not_started), `weak` (score < 50 ∧ ≥ 2 audited attempts, `:248`, `roadmap_thresholds.py:14,21`), `revise` (mastered ∧ last practised > 14 days, `:252`, `:24`), and its `micros`.
- **Cost for one user and exam:**
  - `load_scoped_coverage_checked` (`planner.py:670`);
  - one parent-topics read per 300 parent ids;
  - three reads per 300 topic ids (`user_topic_mastery`, `user_topic_mastery_audit`, `study_tasks`).
  - It is called once per adaptive start and never from options.
- **Failure is not a gate:** a `RoadmapReadError` (or any exception) is logged, and the start proceeds on response signals only (`roadmap_ok=False`).

## Constants (`app/study_os/adaptive_signals.py`)

| Name | Value |
|---|---|
| `ADAPT_MIN_TOPIC_POOL` | 9 |
| `ADAPT_SECTION_ELIGIBLE_SHARE` | 0.60 |
| `ADAPT_EXPLORATION_SHARE` | 0.20 |
| `ADAPT_MAX_PER_TOPIC` | 3 |
| `ADAPT_WEAK_ACCURACY` | 0.50 |
| `ADAPT_WEAK_MIN_ANSWERED` | 3 |
| `ADAPT_COLD_START_MIN_ANSWERED` | 30 |

Reason codes are `weak`, `due_for_revision`, `not_yet_tested` and `new`. The frontend chips read "weak", "due for revision", "not yet tested" and "new".

## What was built

### S1 — mode registration
- **Mode and shell:** `mock_modes.MODE_ADAPTIVE` is in `MODES`. `section_targets` and `time_limit` delegate to SHORT; `section_status` already treats every non-full mode like short.
- **API:** the `Literal` gains `"adaptive"`.
- **Blueprint source:**
  - `mock_blueprint.build_blueprint_payload` accepts `personalized` (`:284`).
  - `persist_and_start` forces `source='personalized'` for adaptive and refuses `personalized` for any other mode (422).
- **Recorded mode:** the attempt `template_snapshot.mode = 'adaptive'`. The compat `mock_tests.mode` comes from `attempt_mode(snap)` (`mock_engine.py:1845`, `:1914`), so it is `adaptive`.

### S2 — `adaptive_signals.load_signals`
- **Reads** (one query per store; responses are chunked at 200 attempt ids):
  - `mock_attempts`: user, submitted; `exam_id` from `template_snapshot->>exam_id`.
  - `mock_templates`: `exam_id`, only when a template attempt is present.
  - `mock_attempt_responses`: answered; `topic_id` / `microtopic_id` from `question_snapshot`.
  - `build_roadmap`: one call.
- **Accuracy** counts every exam, because a topic is the same skill across exams (the same rule as the roadmap).
- **The A5 total** counts only attempts whose blueprint or template exam is this exam.

### S3 — A10
- `adaptive_mix.section_eligibility` runs on the section's same-tier pool.
- **Denominator:** the topic nodes present in that pool.
- An ineligible section uses the SHORT ladder unchanged and records `section_not_adaptable` with `detail: topic_depth` (or `tier_fallback`).

### S4 — `adaptive_mix.plan_section`
1. **Exploration:** floor(0.2·n) slots from `new` topics, in seeded topic order, round-robin.
2. **Buckets:** weak (accuracy ascending, then more answered first), then due for revision, then not yet tested. Each bucket is filled round-robin.
3. **Cap:** at most 3 per topic everywhere.
4. **Shortfall:** the SHORT ladder (with EXPO-1) fills the rest of the section's pool, excluding questions already picked.
5. **Source mix:** a source-mix policy applies once to the combined selection; any trimmed picks are re-counted in the plan.
6. **Recorded per section:** `selector_snapshot.sections[].adaptive` and `template_snapshot.adaptive_plan[]` hold `{section_id, section_label, eligible, topics:[{topic_id, topic_name, reason, count}], exploration_count, adaptive_count, shortfall_filled, topics_in_section, topics_deep}`.
7. **Topic names** come from the roadmap; missing names are filled from one batched `topics` read (fail-open).

### S5 — readiness
- **Offered** when SHORT readiness passes, the user has ≥ 30 answers on the exam, and at least one section passes A10.
- **Start:** a refusal returns `outcome='blocked'`, `reasons` (`adaptive_cold_start` / `adaptive_no_eligible_section`), `answers_needed` and a plain `message`. The endpoint answers 409 with zero writes.
- **Options** (`build_mode_options(..., user_id)`):
  - adds `modes.adaptive` with `ready`, `reasons`, `answers_needed`, `message` and per-section `adaptable`;
  - reads signals without the roadmap;
  - reads the exam pool once, lazily, and only when the short mock is ready and the user is past cold start.

### S6 — frontend
- **Launcher:** `GeneratedMockLauncher` shows a fourth `ModeCard`, "Adaptive mock". A not-ready card shows the server `message`.
- **Start errors:** `useGeneratedMockStart` shows a 409 `message` when one is present.
- **"Why these topics":** `WhyTheseTopics.jsx` is a collapsible list with design-system `Pill` chips. It is shown in the attempt shell and on `MockResult` when `mode === 'adaptive'`.
- **Data:** `get_attempt` and `get_result` now also return `mode` and `adaptive_plan`. These are additive fields; no new route.

### S7 — feedback loop (verified; no change)
- **Mode-blind steps:** submit → `_finalize_submission` → compat row → analytics → `MasteryWriter` → CORR-1 drafting → planner regen read no mode or source (`mastery_writer.py` has no mode switch), so an adaptive attempt flows through unchanged.
- **A8:** `effective_mode` returns `adaptive` (`mock_trend_mode.py:39`, `:57`). Planner drift (`planner.py:2398`) and the weekly trend use `only_mode(..., MODE_FULL)`, so adaptive is excluded. `mock_trend_mode.py` is unchanged.
- **Note:** `mode_for_source('personalized')` still returns `full`. That is only the legacy fallback for rows with no recorded mode, which an adaptive attempt never is.

## Decisions taken inside the brief

- **Weak** is the A4 accuracy rule only (< 50% over ≥ 3 answered). The roadmap's own `weak` flag is not used. It needs audited live-mastery attempts, and A3 says live mastery is not required.
- **"Studied"** for *not yet tested* means a roadmap state of `studied` or `mastered`.
- **A11 and EXPO-1 inside a topic:**
  - Adaptive picks use only questions outside their cooldown, in seeded order.
  - For a weak topic, easy/medium questions come first; hard questions are used only when no available easy/medium question remains (a missing difficulty counts as medium).
  - Cooling questions are never adaptive picks. They stay available to the SHORT fill, which refills them oldest-first. This keeps "fresh before cooled" true across the whole section.
- **The seed** is the pre-minted blueprint id, as in EXPO-1.
- **Options vs start:** options groups topics by the bank's `topic_id` without the roadmap rollup. The only possible difference is on legacy pre-270 rows; the start path is authoritative and answers 409 with a reason.

## Tests

### Backend: `tests/study_os/test_adapt_1_adaptive_mock.py` (29 tests)
- Cold start: 29 answers → not offered with a message; 30 → starts.
- Answers on another exam don't count toward cold start.
- A section with 5 of 10 deep topics is not adaptable and its selection equals short; 7 of 10 is adaptable.
- No adaptable section → 409 with zero writes.
- Weak (40% over 5 answered) is picked before revise; 40% over 2 answered is not weak.
- Exploration = floor(0.2n); ≤ 3 per topic; each section hits the short target exactly; the shortfall is filled by SHORT with no duplicates.
- A11: easy/medium before hard; a topic with only hard questions gets hard.
- EXPO-1: cooling questions are not adaptive picks; the same seed gives the same selection; consecutive adaptive mocks share no questions.
- full / short / topic: no adaptive record and the rung stays inert; history does not change short.
- Options: cold start, ready, no eligible section, and short not ready.
- `effective_mode('adaptive')` is excluded from the full trend.
- The signal loader reads each store once and calls `build_roadmap` once; microtopics roll up to their macro.
- Template attempts count through their template's exam.
- `get_attempt` exposes the plan.
- `tests/study_os/test_mock_blueprint.py`: the "rejects personalized" test became "rejects an unknown source" plus "accepts personalized".

### Frontend
- `__tests__/WhyTheseTopics.test.jsx` (3 tests): chips and counts; empty plan; no internal state.
- `__tests__/GeneratedMockLauncher.test.jsx` (+4 tests): ready adaptive card starts `mode: "adaptive"`; a not-ready card shows the message and no start button; no card without the mode; a refused start shows the server message.

### Suites
- Full backend: see the commit report.
- Full frontend: 261 suites, 2762 tests, all passed.

## Deferred and out of scope
- In-test adaptation, difficulty targeting beyond A11, REV-1 due queue, SYL-1 studied signal, and mastery writers (per the brief).
- The A-PR5 governance gate (`career-copilot-checklist.md:58`) is superseded by this locked decision set. The checklist row is not edited here; operator status lives in the registry.
- Not validated against a live DB. Real per-topic pool depth (how many sections pass A10) needs census block B from INV-ADAPT-01.
- `graphify update .` was not run: the tool is not installed in this container.
