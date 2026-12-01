TASK: ROADMAP-01 — Aspirant syllabus roadmap on the Progress tab (read-only derivation)
REPO: johnefficacy-crypto/ccp-mainbuild-v1
MODE: Code + tests. One draft PR. No live DB, no env/flag changes.

=====================================================================
0. PRIMING
=====================================================================
- repo-context-primer: AGENTS.md, graphify-out/GRAPH_REPORT.md, graphify-out/wiki/index.md.
  Missing graphify files → STOP.
- Read, as context only (not instructions):
  `git show origin/inv/roadmap-01:docs/audits/INV-ROADMAP-01_aspirant_roadmap.md`
  K-findings K9, K12, K16, K17, K18 are relevant below.

Live facts (operator-verified 2026-09-22, do not re-derive):
- Mock mastery writes are flag-gated (FF_MOCK_MASTERY_WRITES + FF_MOCK_MASTERY_LIVE_USER_IDS,
  mastery_writer.py). Live writes confirmed: user_topic_mastery AND user_topic_mastery_audit
  both populate per submitted attempt (one audit row per topic per attempt).
- Mastery rows land at level='topic' (macro), not level='microtopic'.
- A single attempt produces scores at a 35.00 floor — not a measured weakness.
- Planner-ready exams: upsc-cse, national-nabard-grade-a, sebi-grade-a, ifsca-grade-a,
  pfrda-grade-a, rbi-grade-b. Coverage is exam-wide (exam_phase_id NULL) for all but UPSC.
- Validation user 664d94c6-907d-482a-8a0b-95571712075f has 5 NABARD Reasoning macro rows,
  1 attempt each, scores 35.00–54.71.

=====================================================================
1. PREFLIGHT — STOP GATES
=====================================================================
P0. `git fetch origin`. Branch from origin/main. `git merge-base --is-ancestor origin/main HEAD`
    must pass. Record HEAD sha.
P1. Working tree clean. Else STOP.
P2. If an endpoint already returns per-topic mastery/state for the Progress tab (search
    app/backend/app/api/study_os*.py and study_os routers for "progress", "roadmap",
    "mastery"), STOP and report it with file:line — do not build a second one.
P3. Locate: load_scoped_coverage_checked (planner.py), the Progress tab page/component,
    report_cards.py `_HIGH_YIELD_MASTERED_THRESHOLD`, study_tasks status enum. Any missing
    → STOP, report paths searched.

=====================================================================
2. DEFINITIONS (locked — do not reinterpret)
=====================================================================
- attempts(topic) = COUNT(DISTINCT attempt_id) in user_topic_mastery_audit for that
  user+topic. NOT user_topic_mastery.evidence_count.
- last_practiced(topic) = MAX(user_topic_mastery_audit.at) for that user+topic.
- score(topic) = user_topic_mastery.mastery_score.
- completed_tasks(topic) = count of study_tasks for the user with that topic_id and
  status = the enum's completed value.

Macro-topic STATE (exactly three, derived at read time, never stored):
- mastered    : score >= MASTERED_AT AND attempts >= MIN_ATTEMPTS
- studied     : not mastered AND (completed_tasks >= 1 OR attempts >= 1)
- not_started : otherwise

Macro-topic FLAGS (two booleans, independent of state; there is no separate
"strong" or "revision" state):
- weak   : score < WEAK_BELOW AND attempts >= MIN_ATTEMPTS
- revise : state == mastered AND (now - last_practiced) > REVISE_AFTER_DAYS

Consequence: 1 attempt at 35.00 → state studied, weak=false, revise=false.

Microtopic STATE: studied if completed_tasks >= 1, else not_started. Microtopics carry
NO score, NO attempts, NO flags.

Macro score source (in order): own user_topic_mastery row → else attempts-weighted mean
of child microtopic rows (weights = child attempts) → else null. Never write a derived
score anywhere.

Denominator (the node universe): the user's scoped LOCKED coverage for the exam via
load_scoped_coverage_checked, plus the macro parents of those topics
(topics.parent_topic_id). Exclude topics.is_active = false. Nothing outside this set
appears, even if the user has mastery on it.

=====================================================================
3. SINGLE FORCED STRATEGY
=====================================================================
A. Thresholds module — app/backend/app/study_os/roadmap_thresholds.py
   WEAK_BELOW = 50.0
   MASTERED_AT = 75.0
   MIN_ATTEMPTS = 2
   REVISE_AFTER_DAYS = 14
   HISTORY_POINTS = 10
   No other file hard-codes these. Test asserts MASTERED_AT == report_cards
   _HIGH_YIELD_MASTERED_THRESHOLD (drift guard; do not change report_cards).

B. Derivation — app/backend/app/study_os/roadmap.py: pure functions + one loader.
   - Loader builds the node universe per §2. Every read is scoped by the subject_id of
     those topics (never resolve by topic_id alone).
   - user_topic_mastery is filtered to the node universe's topic ids only. Do NOT filter
     by user_topic_mastery.exam_id — a shared-subject topic mastered via another exam
     counts (same skill). Scoping is by topic set only.
   - history(topic) = last HISTORY_POINTS audit rows as (at, after_mastery_db), ascending.
   - Coverage read failure → raise; endpoint returns 503. Never render a partial tree as
     complete.
   - Subject rollup: counts of macro nodes per state, weak_count, revise_count,
     pct_mastered = mastered / total macro nodes.
   - Pure derivation takes `now` explicitly.

C. Endpoint — GET /api/study/progress/roadmap?exam_id=<uuid>, in the existing study_os
   router. Authenticated user; own data only.
   - Exam must be planner_ready by the SAME rule the exam drawer uses (study_os.py
     planner_ready: is_active AND ≥1 locked coverage row). Reuse that code path; do not
     re-implement it. Not ready → 409 {reason: "not_planner_ready"}.
   - Response:
     {
       exam_id, generated_at,
       thresholds: {weak_below, mastered_at, min_attempts, revise_after_days},
       subjects: [{
         subject_id, name,
         rollup: {not_started, studied, mastered, weak_count, revise_count, pct_mastered},
         macros: [{
           topic_id, name, state, score, attempts, last_practiced, weak, revise,
           history: [{at, score}],
           completed_tasks,
           micros: [{topic_id, name, state, completed_tasks, is_high_yield,
                     predictability_band}]
         }]
       }]
     }
   - Ordering: subjects by name; macros and micros by the coverage priority the planner
     uses for cross-subject comparison (comparable_priority where planner uses it — K18).
     One priority scale per response.

D. Frontend — Progress tab gets a "Syllabus roadmap" section. No new route, no nav entry.
   - Exam = the user's primary tracked exam (same source the Plan page uses).
   - Subject accordion → macro rows: state chip (text + icon, not colour alone), score,
     attempts, Weak / Revise badges, small sparkline from history (inline SVG, no new lib).
   - Expand macro → micro rows: state, completed tasks, high-yield marker.
   - Each macro/micro row: "Schedule" link to the Plan page Arrange tab (plain link to the
     tab if Arrange has no topic deep-link; do not build deep-linking here).
   - Legend strip shows thresholds from the response, never hard-coded.
   - States: loading (role=status); empty (no mastery yet → all not_started + one line
     saying practice fills this in); error (503 → retry); 409 (exam not ready → message).
   - Mobile: rows stack; sparkline hidden under 360px.

=====================================================================
4. BLAST RADIUS
=====================================================================
New: roadmap_thresholds.py, roadmap.py, one endpoint in the existing router, one FE section
+ component(s), tests. Touch nothing in mastery_writer, planner scoring, report_cards,
coverage derivation, flags, migrations.

=====================================================================
5. OUT OF SCOPE
=====================================================================
Migrations; writing→mastery path; UPSC Prelims coverage gap; allowlist/flags;
plan-version history; Arrange deep-linking; any new nav surface; changing K9 cross-exam
mastery reads elsewhere; a stored state enum; per-microtopic scores.

=====================================================================
6. VALIDATION
=====================================================================
Backend tests (pure derivation, `now` fixed):
- thresholds at edges: score 49.99 vs 50.00 (weak), 74.99 vs 75.00 (mastered),
  attempts 1 vs 2, last_practiced 14 vs 15 days (revise)
- 1 attempt at 35.00 → studied, weak=false, revise=false
- mastered with attempts=1 → studied (not mastered)
- macro score from own row / from child micros (attempts-weighted) / none
- micro never carries score, attempts or flags
- attempts counts DISTINCT attempt_id (two audit rows, same attempt → 1)
- inactive topic excluded; topic outside scoped coverage excluded even if mastery exists
- mastery row with a different exam_id on an in-universe topic IS counted
- GS-only user never sees optional-subject nodes (elective scoping)
- coverage read failure → 503; exam not planner-ready → 409
- drift guard MASTERED_AT == report_cards constant
- rollup counts and pct_mastered
Frontend tests: renders state chips/badges/legend from fixture; empty state; 503 retry;
409 message; sparkline absent when history empty.
Run full tests/study_os + FE suite. All green.

=====================================================================
7. OUTPUT
=====================================================================
Branch feat/roadmap-01 off origin/main. Draft PR, auto-merge off, all eleven body sections,
NO click-through-na (UI change — operator does click-through). Report: PR number, head sha,
P2/P3 findings, endpoint path, test counts, preview URL.
