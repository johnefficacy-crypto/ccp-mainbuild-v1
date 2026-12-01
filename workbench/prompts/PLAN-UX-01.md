TASK: PLAN-UX-01 — Truthful plan-preview controls on the Study Plan page
REPO: johnefficacy-crypto/ccp-mainbuild-v1
MODE: Frontend (+ at most one read-only backend field). One draft PR.

0. PRIMING
- repo-context-primer: AGENTS.md, graphify-out/GRAPH_REPORT.md, graphify-out/wiki/index.md.

1. PREFLIGHT — STOP GATES
P0. `git fetch origin`; branch from origin/main; record HEAD sha.
P1. Working tree clean.
P2. Confirm in app/frontend/src/pages/StudyPlan.jsx: DraftDiff renders one button
    "Apply selected changes" (data-testid apply-draft-btn) with NO per-change selection
    control; the Drawer "Preview changes" has no explicit keep/reject button; the header copy
    "Nothing changes until you preview and approve it." exists. Any mismatch → STOP, report.
P3. Confirm regen.py::regenerate_stale_plans applies via generate_plan with no draft/approval,
    gated by plan preference auto_regenerate (default true). Mismatch → STOP.
P4. Find how the page learns about plan changes (the "Plan changes" tab; study_os.py
    _derive_plan_kind / _derive_plan_trigger). Determine whether the payload already exposes,
    for the latest plan version, a trigger that distinguishes the nightly sweep from a
    user apply, plus its timestamp. Report file:line either way.

2. SINGLE FORCED STRATEGY
A. Apply button: relabel to "Apply this plan". Keep testid. No selection feature.
B. Drawer: add secondary button "Keep current plan" beside Apply → closes drawer, no API
   call, no state change. testid keep-current-plan-btn. Disabled while applying.
C. Truthful copy:
   - Replace "Nothing changes until you preview and approve it." with:
     auto_regenerate on  → "We refresh today's tasks each night. Tasks you've arranged stay put."
     auto_regenerate off → "Nothing changes until you preview and apply it."
     Read auto_regenerate from the existing plan-preferences read the page already uses;
     if the page does not read it, add that read (GET /plan/preferences) — no new endpoint.
   - Auto-refresh notice: when the latest plan version was produced by the nightly sweep
     and dated today (UTC), show one line under the header:
     "Auto-refreshed today · arranged tasks kept · See plan changes" linking to the
     existing Plan changes tab.
     Data source: the trigger found in P4. If P4 found no field distinguishing the sweep,
     add ONE read-only field to the existing plan payload the page already fetches
     (not a new endpoint), derived from existing study_plan_versions / adaptation-event
     data. No migration. If that data cannot distinguish the sweep either, omit the notice
     entirely and say so in the PR body — do not guess from timestamps alone.
D. Accessibility: both buttons real <button>, visible labels; notice has role="status".

3. BLAST RADIUS
StudyPlan.jsx (+ DraftDiff inside it), its tests, and at most one read-only backend field
+ test. Nothing in planner.py, regen.py, planner_board.py, preference write paths.

4. OUT OF SCOPE
Per-change draft selection; pending-draft nightly model; changing regen behaviour;
new endpoints; migrations; Arrange tab.

5. VALIDATION
- Update every test asserting "Apply selected changes".
- New tests: keep-current closes drawer + no network call; copy switches on
  auto_regenerate true/false; notice shows only for sweep-trigger + today; hidden for
  user-apply trigger, for yesterday, and when trigger field absent.
- Backend test for the new field if added.
- Full FE suite + tests/study_os green.

6. OUTPUT
Branch fix/plan-ux-01 off origin/main. Draft PR, auto-merge off, eleven body sections,
NO click-through-na (UI). Report PR number, head sha, P4 finding, whether notice shipped.
