# NOTES-3 — topic page and Learn view (live smoke, 0 notes)

Use this runbook (gate `notes-3`) to smoke-test the topic page on the deployed app. NOTES-3 implements decisions N4-a, N4-i and N4-g and has no migration. It adds:

- the route `/app/study/topics/:topicId`, under StudyShell and inside RouteErrorBoundary. It is not in the sidebar. You reach it from the subject hub tree (every row is a link) and from the syllabus roadmap ("Study" next to "Schedule" on every macro and micro row);
- `GET /api/study/topics/{topic_id}/note[?view=learn]`, which returns:
  - the topic (name, level, parent, subject, children);
  - its roadmap state, the same values the roadmap shows for that row;
  - the verified, active `topic_note` cards on the topic and its descendants, ordered by verified primary PYQ count (N4-g);
  - `views_available` (`["learn"]` when there is at least one note, otherwise `[]`);
  - `practice`, in exactly one of three shapes (NOTES-3-FIX):
    - `{"kind": "topic_mock", "start": {…}}`: a coverage row names a section, so a topic mock can start (`POST /api/study/mocks/generated/start`);
    - `{"kind": "pyq_topic", "launch": {…}}`: no section, but the topic (for a macro, the topic or any descendant) has at least one verified primary PYQ for the target exam. This starts topic PYQ practice (`POST /api/study/mocks/practice/start`), with mode `topic_rollup` for a macro topic and `topic` otherwise;
    - `{"kind": "none", "reason": "no_section_mapping"}`: neither is available.

    It never carries a count.

  The endpoint answers 404 when the topic is outside the user's scoped locked coverage for the target exam, 409 when the exam is not planner-ready, and 422 for any `view` other than `learn`.

Reading the page writes nothing: no mastery, tasks or progress.

Expected live state: 0 published `topic_note` cards. Every topic page therefore shows the empty state. The full Learn-view check (a published note, section order, deep links, every block type) is deferred to SUBJ-OPS-1, once notes are loaded and verified.

Commands are for PowerShell 5.1. Set `$env:CCP_API_BASE` and a learner `$env:CCP_LEARNER_JWT` first. This must be the token of a learner whose target exam has a Finance paper. An admin token works too, if that account has a target exam.

## 1. API

1. Pick a Finance topic id. Open the Progress tab, expand Finance in the syllabus roadmap, then copy the "Study" link's id. Or read it from the roadmap API:

   ```powershell
   $h = @{ Authorization = "Bearer $env:CCP_LEARNER_JWT" }
   $exam = (Invoke-RestMethod "$env:CCP_API_BASE/api/study/target-exam" -Headers $h).selected_exam.id
   $rm = Invoke-RestMethod "$env:CCP_API_BASE/api/study/progress/roadmap?exam_id=$exam" -Headers $h
   $fin = $rm.subjects | Where-Object { $_.name -match 'Finance' } | Select-Object -First 1
   $topic = $fin.macros[0].topic_id
   ```

2. Read the page and check the shape:

   ```powershell
   $p = Invoke-RestMethod "$env:CCP_API_BASE/api/study/topics/$topic/note" -Headers $h
   $p.topic.name; $p.state.state; $p.views_available.Count; $p.notes.Count
   $p.practice | ConvertTo-Json
   ```

   Expected: a topic name; a state (`not_started`, `studied` or `mastered`); `views_available` empty; `notes` empty; `practice.kind` one of `topic_mock`, `pyq_topic` or `none`. With `topic_mock`, `practice.start.topic_ids` is `[$topic]`; with `pyq_topic`, `practice.launch.target_id` is `$topic`. `practice` is never null.

3. Guards:

   ```powershell
   try { Invoke-RestMethod "$env:CCP_API_BASE/api/study/topics/$topic/note?view=fix" -Headers $h } catch { $_.Exception.Response.StatusCode.value__ }   # 422
   try { Invoke-RestMethod "$env:CCP_API_BASE/api/study/topics/00000000-0000-4000-8000-000000000000/note" -Headers $h } catch { $_.Exception.Response.StatusCode.value__ }   # 404
   ```

## 2. Browser

1. Open Study → Subjects, open Finance, and click a topic row. The URL must be `/app/study/topics/<id>`.
2. Open Study → Progress, expand Finance in the syllabus roadmap, and click "Study" on a macro row, then on a micro row. Each must open that topic's page.
3. On each page, confirm:
   - the breadcrumb shows subject › topic;
   - the state chip matches that row in the roadmap, with Weak/Revise flags shown only where the roadmap shows them;
   - "Practice this topic" is shown, and it never sends you to the mocks list:
     - with `topic_mock` or `pyq_topic`, clicking it opens the new attempt;
     - if a start fails, the page stays put and reads "Couldn't start practice. Try again.";
     - with `none`, the button is disabled and the line under it reads "Practice for this topic opens once its questions are mapped to your exam's papers.";
   - the body reads "Notes for this topic are being prepared.";
   - a macro topic lists its subtopics as links;
   - there is no view switcher, and no new sidebar entry.
4. Refresh the page on a narrow (mobile) width. The page must render without horizontal scrolling.

## 2a. NOTES-3-FIX smoke checks

1. **PFRDA, RBI Act 1934.** Set the learner's target exam to `pfrda-grade-a` and open topic `e90b6cb0-1226-414f-b605-43e6c68067a4` (Reserve Bank of India Act, 1934).
   - Its locked coverage rows have `section_id` NULL, so `practice.kind` must not be `topic_mock`.
   - Record which kind you see:
     - `pyq_topic`: the topic or a descendant has verified primary PYQs for PFRDA. Clicking the button opens a PYQ practice attempt.
     - `none`: there are no such PYQs. The button is disabled, with the one line under it, and clicking does nothing.
   - Re-check after COV-RESECT-1 tags sections: the kind must then become `topic_mock`.
2. **Multi-note page.** Open a macro topic that shows more than one note, for example the RBI Act macro, whose two notes both have a `how-asked` section.
   - The "Sections" index is grouped under each note's title, and each title links to `#n-<card_code>`.
   - Section links read `#n-<card_code>--s-<key>`.
   - In DevTools, `document.querySelectorAll('[id]')` has no duplicate ids.
   - Opening the page with a legacy `#s-how-asked` scrolls to the first note's "How it's asked" section.
3. **Single-note page.** Section links still read `#s-<key>`.

## 3. Evidence

Add one evidence record to gate `notes-3` in `docs/operator-validation/registry.json` with:
- the topic ids used;
- the step 1 outputs (status codes and the `practice` JSON), and the `practice.kind` seen for the PFRDA RBI Act topic in step 2a;
- a screenshot of one macro page and one micro page in the empty state.

Then run `node scripts/operator-validation.js --write`.
