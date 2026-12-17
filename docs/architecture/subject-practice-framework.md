---
owner: study-os
status: architecture decision + phased implementation plan (contract-first; PLANNED)
last_verified_against_code: 2026-07-11
source_of_truth: code
related_code:
  - app/backend/app/api/subject_practice.py
  - app/backend/app/study_os/subjects.py
  - app/backend/app/study_os/planner.py
  - app/backend/app/study_os/attempt_evidence.py
  - app/backend/app/study_os/mastery_engine/schemas.py
  - app/backend/app/study_os/mastery_engine/mastery_delta.py
  - app/backend/app/study_os/mock_blueprint_selection.py
  - app/frontend/src/pages/study/StudyHome.jsx
  - app/frontend/src/pages/study/Subjects.jsx
  - app/frontend/src/pages/study/mocks/components/questions/shared/MathRenderer.jsx
related_migrations:
  - app/supabase/migrations/029_exam_intelligence_taxonomy.sql
  - app/supabase/migrations/030_exam_registry_cycles_phases.sql
  - app/supabase/migrations/135_mock_engine_core.sql
  - app/supabase/migrations/161_mock_pipeline_gate.sql
review_cadence: per-sprint
supersedes_none: true
sibling_doc: docs/architecture/current-affairs-pipeline.md
---

# Subject Practice Framework — GA / Quant / Reasoning Expansion

**Status:** CONTRACT-FIRST / INCREMENTAL DELIVERY. Runtime policy, Quant Calculation Gym,
Reasoning timed practice, and GA current-affairs slices have shipped in code; validation and
remaining rollout gates live in
`docs/status/career-copilot-pr-plan.md` § Lane GQR and `docs/status/career-copilot-checklist.md`
§ GA / Quant / Reasoning Expansion.

**Companion contract:** the General Awareness current-affairs vertical is large enough and
AI-governance-sensitive enough to warrant its own contract —
`docs/architecture/current-affairs-pipeline.md`. This doc owns the cross-subject runtime policy,
Quant, and Reasoning; the companion owns GA current-affairs.

---

## 1. Locked product scope

### 1.1 General Awareness (v1 = current-affairs practice only)
The product subject remains **General Awareness**. The first supported capability is
**current-affairs practice only**, with learner modes `weekly_current_affairs` and
`monthly_current_affairs`. GA v1 explicitly excludes PYQ ingestion/projection, PYQ-based
prioritisation, static-GK practice, permanent topic mastery, long-term SRS, standalone sectional
mocks, permanent Mistake Book entries, and automatic publication of AI-generated questions. GA
performance may be retained historically for reports but **must not affect `user_topic_mastery`**
(consistent with the domain rule "eligibility/verified-only reads" and the mastery-live gate). Full
design in the companion contract.

**Amended 2026-09-07 — see §1.1.1.** This blanket exclusion is narrowed for the RBI Grade B
GA corpus: durable GA questions are eligible for PYQ tagging and projection; perishable ones
stay excluded exactly as written above.

#### 1.1.1 Amendment — RBI Grade B GA durable carve-out (2026-09-07)

§1.1 excludes General Awareness from PYQ ingestion, projection and permanent topic mastery
wholesale. That rule was written against GA-as-current-affairs and is too coarse for the RBI
Grade B GA corpus, which is not one population but **three**.

All 320 RBI Grade B GA questions (Q1–80 across 2023, 2024, 2025 and 2026; 2022 has no GA
section) were classified in `workbench/rbi-ga-classification.csv`:

| | count | |
|---|---:|---|
| **Durable, answer inside an existing finance subject** | 112 | banking 71, economics 24, capital-market 15, financial-awareness 1, pension-sector 1 |
| **Durable, non-finance** | 90 | static GK — geography, polity, history, science, international relations |
| **Perishable** | 118 | a dated instance, an as-of figure, or a per-edition datum |
| **Total** | **320** | |

A question is DURABLE when its answer stays true across years. The boundary rule is that a
durable *subject* with a dated *instance* is perishable: "which body regulates X" is durable,
"what did X reach in FY22" is not.

**The carve-out.** RBI Grade B GA questions whose answer is durable are eligible for PYQ tagging
and projection — the 112 against the existing finance subjects, the 90 against the
`general-knowledge` subject. The 118 perishable questions **stay excluded** under the existing
§1.1 rule: they remain current-affairs practice only, contribute no permanent topic mastery, and
are never projected.

This narrows §1.1's exclusion from "GA" to "perishable GA". It does not reopen GA current-affairs
for mastery, and it does not extend to any other body's GA section — the classification is per
corpus, and no other GA corpus has been classified.

**Drift worth watching.** Durable-non-finance is not a static residue; it is growing:

| year | durable, non-finance |
|---|---:|
| 2023 | 17 |
| 2024 | 16 |
| 2025 | 28 |
| 2026 | 29 |

RBI GA is moving toward static GK at least as fast as toward banking. If the trend holds, the
general-knowledge subject carries more of this corpus each cycle than the finance subjects do,
and sizing decisions that assume GA ≈ banking will be wrong.

**The `general-knowledge` subject.** It exists as a **body-agnostic** subject — no `exams` key in
its metadata, unlike the exam-scoped subjects seeded in migration 269 — with **7 sections and 55
microtopics**. It was built **from the corpus, not from a textbook contents page**: every
microtopic has at least one real question behind it, and
`workbench/rbi-gk-microtopic-map.csv` carries the question → microtopic mapping.
Migration `273_general_knowledge_microtopics.sql` adds the 55 microtopics and documents six
sections; **International Relations was added as a seventh** once Miscellaneous reached 26
questions and international organisations, agreements and summits proved to be a coherent group
rather than leftovers.

> **Open provenance gap.** The International Relations section was applied live from a scratch
> script (`app/add_gk_ir.sql`, deleted in `4a62535`) and is not recorded by any numbered
> migration, so the live taxonomy is ahead of the migration history. Under the migration
> discipline in `CLAUDE.md` this needs a forward migration before the carve-out is loaded.
> `workbench/rbi-gk-microtopic-map.csv` and migration 273's header still describe the
> six-section shape.

Nothing here tags or projects a question. Tagging remains a separate, reviewed step, and the
verified-only read rule is unchanged: a carved-out GA question reaches a learner only after it
passes the same review lifecycle as any other PYQ.

---

### 1.2 Quantitative Aptitude
Quant supports normal objective practice, reusable reviewed **solution heuristics**, deterministic
**Calculation Gym** sessions, **separate accuracy / speed / calculation-efficiency signals**, and
planner recommendations from a **versioned deterministic policy** (shadow first).

### 1.3 Reasoning (v1 = text only)
Reasoning v1 supports **text-based questions and shared text/table stimuli only**.

**Deferred, as a conscious and documented coverage gap:** non-verbal reasoning, figure options,
option media, mirror/water images, paper folding & cutting, embedded-figure questions, and any
image-based scoring. This is a real omission — non-verbal is roughly 40–50 % of SSC General
Intelligence & Reasoning and a meaningful slice of RRB — so it is tracked as a named deferred slice
(`GQR-R2 non_verbal`, PLANNED) rather than left implicit. "Reasoning shipped" in v1 means
**text reasoning shipped**, not full SSC reasoning coverage.

---

## 2. Subject-runtime policy (the cross-subject prerequisite)

### 2.1 Problem (code-verified)
Today the subject surface hard-codes two runtimes:
- `study_os/subjects.py::_subject_practice` appends `english_writing` when `eng_available` and
  `topic_pyq` when projected PYQ topics exist — nothing else is expressible.
- `api/subject_practice.py::start_subject_practice` dispatches by `mode` through explicit
  `english_writing` / `topic_pyq` branches (server owns exam/prompt/topic resolution; the browser
  never selects content — keep this property).
- `study_os/planner.py` stamps `launch_type = "pyq_practice"` for `_LAUNCH_STAMP_TASK_TYPES =
  {retrieval_practice, revision}` and leaves other task types unstamped.

This assumes every practicable subject is either English-writing or PYQ-backed. GA current-affairs
and specialised Quant modes fit neither, so a server-owned runtime registry is a hard prerequisite.

### 2.2 `SubjectRuntimePolicy` registry
Introduce a **server-owned** registry (Python, not a table in v1 — it is code-governed config,
mirroring `_LAUNCH_STAMP_TASK_TYPES`) keyed by subject family:

```text
SubjectRuntimePolicy
- subject_family            # english | quant | reasoning | general_awareness
- supported_modes           # ordered list, exposed to the hub
- inventory_resolver        # server fn: resolves the eligible content pool
- attempt_kind              # which attempt shell/table a mode lands in
- mastery_enabled           # bool — GA is always false
- correction_enabled        # bool — GA is always false in v1
- retry_policy              # none | ephemeral_ca | normal_srs
- planner_resolver          # server fn: task_type + signals -> runnable launch
```

Initial policies:

```text
english             : objective_practice, english_writing_session
quant               : topic_practice, timed_practice, heuristic_drill, calculation_gym
reasoning           : topic_practice, timed_practice, reasoning_set
general_awareness   : weekly_current_affairs, monthly_current_affairs
```

Responsibilities:
- `subjects.py` exposes **only** modes allowed by policy (removes the `eng_available` / PYQ
  hard-coding; the hub already renders `practice.modes` generically, so no hub rewrite is needed).
- `subject_practice.py` resolves launch handlers through the registry rather than an `if mode ==`
  ladder. Server continues to own exam, bundle, inventory and question selection; the browser
  submits only the selected `mode`.
- `StudyHome.jsx` replaces the single hard-coded `LaunchWritingPracticeButton` branch in
  `NextActionCard` with one typed generic launcher keyed off the server-stamped `launch_type`.
- `planner.py` resolves a runnable launch from subject policy (`planner_resolver`) instead of
  stamping broad retrieval/revision task types as `pyq_practice`. The existing stamp mechanism is
  reused and generalised — not reinvented.

Compatibility: English and PYQ behaviour must be preserved by policy entries + regression tests;
this PR ships no behavioural change for existing subjects.

**Wired runtime mode `interactive_practice` (IPL-1).** Wired for the english, quant and reasoning
families (not GA, not the generic fallback). It launches through the same server-owned topic
assembly as `topic_pyq`, so selection, tier rules and exposure are unchanged. The launch takes
an optional `presentation_mode` ∈ {`learn`, `practise`, `timed`}, default `practise`, and returns
422 for any other value. The value is frozen into the attempt's `template_snapshot`
(`runtime_mode: "interactive_practice"`, `presentation_mode`), per IPL-a. `timed` only records
the value; it adds no countdown. Each question snapshot also freezes a `stimulus_set_key`
where one can be derived: `pyq_stimulus:<pyq_stimulus_id>` for a projected PYQ, or
`stimulus_group:<metadata.stimulus_group>` for an authored case set. No table is added for
this (IPL-c), and grouped rendering is IPL-3. Runtime reads resolve an item's leaf topic as
`coalesce(microtopic_id, topic_id)` through `study_os/topic_leaf.resolve_leaf_topic_id`, per
IPL-p. Mastery writes still key on the snapshot `topic_id`; moving them is IPL-6. The hub
emitter for this mode returns nothing yet, so the hub is unchanged. Only the English drills
page launches it, and it falls back to `topic_pyq` on a 4xx.

**Check route and answer lock (IPL-2).** `POST /api/study/mocks/attempts/{attempt_id}/questions/{question_id}/check`
checks one saved answer, per IPL-b. It is allowed only on an in-progress, unexpired attempt whose
`template_snapshot` has `runtime_mode: "interactive_practice"` and `presentation_mode` ∈
{`learn`, `practise`} (IPL-a). Every other attempt gets 403 `check_not_available`: timed
presentation, `topic_pyq`, `timed_practice` and mocks. The route also returns 404 for a foreign
attempt or a question that is not in it, 409 `not_in_progress`, and 422 `no_answer`, so a check
never reveals a key for free. The first check sets `mock_attempt_responses.checked_at`
(migration 345), conditional on it being unset. The response returns this question's verdict
and review fields only: the key, the numeric spec, `correct_order`, the explanation, the trap and
the strategies. These come from the same block builder as `get_review`. A repeat check returns
the same payload. The check writes no score: submit re-grades the locked answer from the frozen
snapshot as before. Once `checked_at` is set, `save_answer` refuses the question with 409
`answer_locked`. Its update is conditional on `checked_at IS NULL`, so a check that races a save
cannot be overwritten; an idempotent replay still answers `already_recorded`. `get_attempt`
adds only a per-question `checked` flag. The same migration adds `assisted boolean not null
default false` (IPL-g); nothing writes it yet. Both columns are server-written only:
SEC-FIX-1d (migration 344) leaves clients owner-SELECT on the table. Mastery reads and writes
are unchanged (IPL-f).

**Shared practice shell (IPL-3).** `features/study/practice/PracticeShell` plays any objective
practice attempt from `GET /api/study/mocks/attempts/{id}`. That read now also returns the
frozen `presentation_mode` and each question's `stimulus_set_key` and `checked`; it still
withholds every key. Adjacent questions sharing a `stimulus_set_key` form one set (IPL-c), and
its passage or table shows once in a `StimulusPanel`: beside the questions, and sticky, on a wide
container; above them on a narrow one. Topic ordering keeps a PYQ set contiguous
(`pyq_practice._pyq_set_anchors`): the set sorts at its newest year and lowest row id, and a pool
with no shared stimulus orders exactly as before. Check follows the frozen presentation mode
(IPL-a). In `learn` and `practise` an answered question shows a Check button; the verdict,
correct answer, explanation and strategies then show under it, and its controls lock (IPL-b). A
late answer save refused 409 `answer_locked` is treated as saved. `timed`, a `topic_pyq`
fallback and mocks have no Check: answer, submit, then review. Submit ends every set, and the
review marks questions checked during it. Reordering uses one shared primitive, `ReorderList`
(IPL-h): native HTML5 drag, tap-swap, Space plus the arrow keys, and an `aria-live`
announcement, with no dependency. A sequence question whose frozen record does not validate
still renders as a plain MCQ. English drills is the first tenant, with a Learn | Practise choice
remembered per device. Stimulus media (images and charts) is not yet carried on the snapshot.

**Interaction metadata (IPL-4).** An item may carry `metadata.interaction`, a
`{"kind": ...}` record on `mock_question_bank` (or, for a projected PYQ without one,
`pyq_questions.metadata.interaction`) (IPL-d). `study_os/interaction_meta.py` holds the kind
registry: `token_select`, `text_entry`, `reasoned_elimination` and `evidence_pin`. Each kind
has a validator that also cross-checks the record against the item's MCQ key and stimuli.
The authored import and CRUD create refuse a record that fails, and CRUD update checks its
shape. Topic, section and roll-up practice freeze a valid record into the snapshot as
`interaction`; an invalid one leaves the item a plain MCQ. Paper replay and every mock freeze
none. `get_attempt` serves only `public(...)`, which never holds a key. `check_answer` and
`get_review` add `interaction_reveal`, and never send the private block inside
`question_snapshot`. Grading still uses the MCQ key. `metadata.stretch` is a strict boolean
that is never serialised (IPL-e). The topic cap never splits a PYQ or authored set: a set that
would cross it is left out whole, and a first set larger than the cap is served whole.

**Practice primitives (IPL-5).** `PracticeShell` resolves `question.interaction`
(`features/study/practice/primitives/interaction.js`). If the record is usable, the shell builds the
answer control and passes it to the tenant as `primitive`; anything else gives the plain MCQ.
- `token_select`: the sentence renders as tokens, and each token maps one-to-one to an option.
  The mapping goes by normalised text first, then by display position; a single leftover option
  is "No error". If no 1:1 mapping exists, the item is an MCQ. The control saves
  `selected_option_id`.
- `text_entry`: one input. It saves `text_answer`, a column on `mock_attempt_responses` added by
  migration 346 (server-written, at most 200 characters, trimmed). `_grade_response` compares
  the typed text against the frozen accepted forms, using the same normalisation as the
  validator. Check and submit share that grading, the IPL-b lock covers it, and with no
  `text_answer` the grading is unchanged.
- `reasoned_elimination`: a "Rule out" control with a reason picker from the record's
  vocabulary. A ruled-out option stays selectable.
- `evidence_pin`: keeps the MCQ. The StimulusPanel renders the named stimulus as plain text, and
  the learner can pin up to three selections. Pin offsets are UTF-16 offsets into
  `content_text`.

Rule-outs and pins are telemetry only. They go to `mock_attempt_events` as
`elimination_reason` `{question_id, option_id, reason_code}` and `evidence_pinned`
`{question_id, start, end}`, both validated on ingest (IPL-g), and grading and mastery never read
them. After a check, `interaction_reveal` shows:
- the wrong token;
- the accepted form;
- the reviewed reason per wrong option, next to the learner's;
- the reviewed spans, alongside the learner's pins (overlap shown, not scored).
The readiness preview caps topics with the same set anchors as launch, so a set that straddles
the cap is counted the way launch serves it.

**Hint ladders and assisted items (IPL-6).** A hint ladder is a `content_cards` row with
`content_type='hint_ladder'`, `card_subtype='ladder'`, `body_schema='ccp.hint_ladder/v1'` and
`body={"hints":[{text,cost}]}` (1–4 hints, text ≤ 280 characters, cost 1–3; migration 347 widens
the body envelope check, `app/content/hint_ladder_validator.py` validates the body). It reaches a
learner only when the card is verified and active and its `content_card_links` row to the question
is verified (`study_os/hint_ladders.py`).
- `get_attempt` adds `hints_available` (a bool) and `hints_shown` per question on interactive
  practice attempts; the ladder text is never sent until it is requested. Hints already revealed
  come back as `hints` with `hints_remaining`, so a reload resumes.
- `POST /api/study/mocks/attempts/{id}/questions/{qid}/hint` returns the next hint, in learn and
  practise only (timed and mocks: 403). It writes a server `hint_shown` event `{question_id, index}`;
  the next index comes from those events. Before the question is checked it also sets
  `mock_attempt_responses.assisted` (IPL-g); after a check it leaves the flag alone.
- Mastery (IPL-f): `attempt_evidence.mastery_counted_responses` is the one rule both evidence
  builders (`load_mock_attempt_evidence`, `attempt_derivation.load_attempt_inputs`) apply. A learn
  attempt yields no evidence; an assisted row is left out; every other row is unchanged. Floors
  then apply to what remains, and rows already written are not revisited.

**Trap drill on the practice runtime (TRAP-1).** `POST /api/exam-intelligence/exams/{slug}/trap-drill/start`
runs the drill's own selection (annotated-first, adaptive history, fallback;
`exam_intelligence/trap_drill.py`) over PYQs that have an active projected bank row, then starts
it through `pyq_practice.start_practice_from_rows` as an `interactive_practice` attempt in
`practise`, in the drill's order. The template freezes `trap_drill: true` plus the drill's seed
and topic scope. The source tag is `pyq_practice_topic`, because the migration-231 CHECK
allows no other practice tag; `practice_mode` is `trap_drill`. Each question snapshot freezes its
`trap_insights`, re-keyed to bank option ids. `get_attempt` never returns them;
`_review_question_block` strips them from `question_snapshot` and returns them as a sibling, so a
check (and, after submit, review) is the only place they appear. Checking a trap-drill question
writes one `user_trap_drill_attempts` row with the server's verdict and `drill_seed` = the
attempt id, so no migration was needed. It then calls `record_trap_drill_shadow` behind
`FF_TRAP_DRILL_MASTERY_SHADOW`. A repeat check finds the row and writes nothing. Hints (IPL-6)
are offered in a trap drill as in any `practise` attempt; an answer checked after a hint
(`assisted`) writes no drill row and runs no shadow, by the same
`attempt_evidence.mastery_counted_responses` rule that drops it from mock evidence (IPL-f).
`GET /trap-drill` is now a keyless summary, and the client-graded `POST /trap-drill/attempts`
answers 410.

**Media stimuli (MEDIA-1).** Image, chart and diagram stimuli render in mocks, paper replay,
practice and review through one path (`study_os/stimulus_media.py`). Media is served only for a
`pyq_stimuli` row that is `reviewer_status='verified'`, has `alt_text`, and whose
`document_asset_id` names a live `admin_exam_intelligence` image asset, the scope rule of
migration 233; today that means a whole raster file (PNG, JPEG, WebP) with an empty
`asset_locator`, and anything else renders as it did before (MD-a). At attempt start each such
stimulus freezes a reference, `stimulus_media: {asset_id, locator, alt_text, kind}`, read from
`pyq_stimuli` through `mock_question_stimuli.pyq_stimulus_id` in one batched, fail-soft read; a
URL is never frozen (MD-b). Learner payloads carry `media: {ref, alt_text, kind}` per stimulus
and never the asset id or storage path. `GET
/api/study/mocks/attempts/{attempt_id}/stimuli/{stimulus_ref}/media` resolves the ref only inside
the caller's own attempt, re-checks the source row live, and returns a signed URL that lives at
most 600 seconds; it accepts no asset id (MD-c). The alt text is always the `<img alt>` and is
shown as text when the image cannot load (MD-d). A stimulus is the question, not a hint, so
mocks and practice both show it (MD-e). Region locators, authored-question media and media in
options are not served yet. An IPL-5 `evidence_pin` record never targets an image,
chart or diagram stimulus: `interaction_meta` refuses it, the item stays a plain MCQ, and the media
renders normally.

**Reasoning boards (IPL-8).** Seven more `metadata.interaction` kinds
(`study_os/interaction_boards.py`, registered in `interaction_meta.KINDS`), each with a validator,
a `public` view and a `reveal`. An invalid record leaves the item a plain MCQ, and every item still
grades on its MCQ key.
- `board_seating` (row, two facing rows, circle, square; optional facing) and `board_grid` (≤ 6
  persons × ≤ 3 attributes of ≤ 6 values) carry a private `solution`. Machine-form clues
  (`rule`) must hold on it, and `asks` ties it to the MCQ key. A board belongs to its set: launch
  freezes it once, on the first question of the set that carries one
  (`pyq_practice._freeze_interactive`); a copy on a later question of the set is dropped.
- `POST /api/study/mocks/attempts/{id}/questions/{qid}/board-check` with `{"board": …}` answers
  only `{"complete_and_correct": bool}` (learn / practise; timed and mocks 403; malformed 422). It
  reads only that question's snapshot. Before a check it sets `assisted` on every unchecked
  question of the set, through `mock_engine.mark_assisted_before_check` (the helper IPL-6's hint
  route also uses). A check reveals the set's solution only once every question of the set is
  checked; review always shows it.
- `syllogism` and `inequality_chain`: the validator recomputes each verdict from the statements
  (every Venn world with non-empty terms; the transitive closure of the relations) and refuses a
  record that disagrees. The case viewer computes its cases on the client from the public
  statements.
- `family_tree` (private tree), `direction_plot` (private final point, recomputed from the public
  moves) and `code_map` (private map, consistent with every public pair): `asks` checks the fact
  the question asks against its MCQ key.
- Frontend: `features/study/practice/boards/`, lazy-loaded only when a question carries a usable
  record, and shown in learn and practise only.

---

## 3. Quant

### 3.1 Heuristic authority
Reusable, reviewed solution heuristics — subject/topic-scoped canonical content governed in Content
Studio (see `content-studio.md`, which already lists "quant/reasoning drills" as canonical content).

```text
quant_heuristics
- id
- topic_id / microtopic_id
- heuristic_code
- name
- heuristic_type            # shortcut | standard_method | trap | estimation
- applicability_rule        # STRUCTURED condition where possible (jsonb), not free text alone
- formula_latex             # rendered via existing KaTeX path
- standard_method
- shortcut_method
- worked_example
- common_traps
- reviewer_status           # pending -> verified | rejected | needs_correction
- is_active

quant_question_heuristics
- question_id
- heuristic_id
- relevance
- reviewer_status
```

`applicability_rule` is a structured condition so heuristic selection is not purely free-text
matching. **`expected_time_saving_pct` is intentionally excluded from the v1 schema** — it would be
an unvalidated editorial estimate; a reviewed target-time may be added later from real attempt data.

Question feedback may show: standard method → faster method → validity conditions → common trap →
(when reviewed data exists) target solve time. Math already renders in question stem and options via
`MathRenderer`/KaTeX (`$…$`/`$$…$$`); no new rendering work is required for Quant text/options.

### 3.2 Calculation Gym (deterministic, no LLM)
A rapid-fire retrieval sub-runtime for calculation fluency. Initial skills: tables, squares, cubes,
square/cube roots, fraction↔percentage conversion, ratio simplification, approximation, common
multiplication patterns.

```json
{ "mode": "calculation_gym", "skill": "squares", "question_count": 20, "duration_sec": 180 }
```

The server owns range, **random seed**, question generation, expected answers, and session limits.
Generated questions **and the seed are frozen** so a session is reproducible. No LLM.

### 3.3 Quant performance signal (sibling to mastery, NOT a mastery tier)
The unified attempt-evidence contract already carries what is needed:
`mastery_engine/schemas.py::AttemptQuestionAnalytics` has `expected_time_sec`, `actual_time_sec`,
`is_correct`, `attempted`, `topic_id`, `microtopic_id`. Derive a **sibling** signal — never a new
`user_topic_mastery` writer:

```text
quant_performance_signals
- user_id, exam_id, topic_id, microtopic_id
- signal_type
- sample_count
- accuracy_pct
- median_time_ratio      # actual_time_sec / expected_time_sec
- p75_time_ratio
- confidence
- policy_version
- computed_at
- input_fingerprint
```

Exclude unanswered questions, missing/zero expected time, zero-duration responses, extreme dwell
outliers, and untrusted/incomplete attempts. Initial recommendation labels: `insufficient_evidence,
concept_gap, application_gap, speed_gap, calculation_gap, stable`.

**Thresholds are shadow defaults, not product truth:** centrally versioned (`policy_version`),
covered by deterministic tests, evaluated in shadow, recalibrated from real attempt distributions.

**Do not touch the existing time weighting in the same PR.** A 5 % over-time penalty already exists
in `mastery_engine/mastery_delta.py:60-61` (`weight *= 0.95` when `actual > expected`); the legacy
`mastery.py::recompute_topic_mastery` applies none. These are the two unreconciled mastery writers
that are the mock engine's central pre-live blocker. The new signal is derived independently first;
any change to the existing weighting is a **separate governed decision** after comparison, and must
account for **both** writers.

Planner mapping (after shadow validation): `concept_gap → concept learning`, `application_gap →
guided topic practice`, `speed_gap → heuristic drill`, `calculation_gap → calculation gym`,
`stable → normal revision`.

**IPL-9 (Reasoning speed signal, practice time, practice exposure).** Under the locked IPL-i
decision, `study_os/quant_signals.py` takes a `family` (`quant` | `reasoning`). Reasoning has its
own shadow policy (`REASONING_SIGNAL_POLICY`, version `rsp_v1`, no `calculation_gap` band) and
writes to the same `quant_performance_signals` table, kept apart by `policy_version` in the unique
key, so no migration is needed. Quant output is byte-identical (`qsp_v1`, same fingerprint). It
stays shadow and is never mastery; the per-response `error_type` CHECK is untouched, and nothing
calls `derive_signals` / `persist_signals` yet. Practice attempts now carry real active time: the
mock shell's TIME-1 measurement is the shared hook `useActiveQuestionTime`, used by
`PracticeShell`, so drill saves send cumulative visible seconds instead of `0`. Under IPL-l, the
EXPO-1 cooldown (same 7/30-day windows and oldest-first refill as mocks) applies only to
recommended practice sets: today that is the planner-task launch
(`POST /api/study/tasks/{id}/launch-pyq-practice`, `start_pyq_practice(exposure_cooldown=True)`).
Learner-picked topic, rollup, interactive, paper and section launches never read the seen-set.

---

## 4. Reasoning (text runtime)

Reuse the existing objective runtime and shared **text/table** stimuli (`pyq_stimuli` already
supports `passage | caselet | table` and links N-to-M via `pyq_question_stimuli`). Initial coverage:
analogy/classification, number/alphabet series, coding-decoding, blood relations, directions,
ranking/ordering, syllogism, statement/conclusion, statement/assumption, logical sequence,
**text-based seating arrangements**, **text-based puzzles**.

Launcher modes: `topic_practice`, `timed_practice`, `reasoning_set`. `error_correction` and
`revision` are **planner intents that resolve to one of these modes** — they do not become separate
attempt engines. No option-image schema or non-verbal dependency is introduced (see §1.3 deferral).

---

## 5. Planner and downstream

The planner consumes three distinct signal classes and must not conflate them:
- **mastery** — concept understanding (existing `user_topic_mastery`, shadow-gated).
- **error evidence** — misconception, careless, option trap, misread.
- **performance signal** — Quant speed / calculation efficiency (§3.3), never folded into mastery.

Routing:
- **GA is calendar-driven** — an eligible-but-incomplete weekly/monthly bundle emits a
  current-affairs task; GA completion/accuracy appears in reports labelled *current-affairs practice
  performance*, never as enduring subject mastery.
- **Quant is evidence-driven** — mastery + errors + performance signal → runtime recommendation.
- **Reasoning** uses mastery + error evidence through the normal objective-practice path.

Error-vocabulary reconciliation: the two divergent correction vocabularies
(`mastery_engine/correction_tasks.py` vs `mocks.py`) remain the pre-live blocker; the Quant planner
activation PR must consume a single reconciled categorizer, not add a third.

---

## 6. Admin placement (no new surface)
No new top-level admin destination. The no-new-surface rule (locked 2026-06-21) holds. Quant
heuristics author inside **Content Studio** as canonical content. GA current-affairs review is an
embedded Content Studio work queue (companion doc). Tabs / drill-in views only — no sidebar
destination is added.

---

## 7. Corrections folded in from cross-examination (record)
1. The launcher/hub are already generic + server-owned; PR-1 is "runtime registry + adapters,"
   not a rewrite.
2. The planner already stamps `pyq_practice` generically; extend the map.
3. Math already renders in stem/options (KaTeX); no new Quant rendering needed.
4. Time weighting lives in `mastery_engine/mastery_delta.py`, not `mastery.py`; two unreconciled
   writers exist — handle both, separately from the new signal.
5. Non-verbal reasoning is a large, explicitly-named deferred gap (§1.3), not silently out of scope.
6. Attempt analytics already carry expected+actual time — the Quant signal is derivable without new
   attempt columns.
