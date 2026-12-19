# Runbook: Wave 1 catalogue additions (CAT-WAVE1-1)

## Why

INV-COV-WAVE1-01 (`docs/audits/INV-COV-WAVE1-01.md`) found Wave 1 syllabus lines with no topic in the
catalogue: SSC CGL Paper-II Statistics, non-verbal and clerical reasoning, everyday science, art and culture,
CAG / Finance Commission, homonyms, situation analysis, e-mail writing, and dispersion / probability under QA.
This run adds exactly the locked list in `workbench/catalogs/cat_wave1_1_topics.json`:

| # | where | adds |
|---|---|---|
| 1 | new subject `statistics` | 12 topic-level topics |
| 2 | general-intelligence-reasoning › Non-verbal Reasoning | 5 microtopics |
| 3 | general-intelligence-reasoning | topic "Clerical Aptitude" + 5 microtopics |
| 4 | general-knowledge › General Science | 5 microtopics |
| 5 | general-knowledge › History | 1 microtopic |
| 6 | general-knowledge › Indian Polity and Constitution | 1 microtopic |
| 7 | english-language › Vocabulary | 1 microtopic (Homonyms) |
| 8 | english-language | topic "Situation Analysis"; › Letter and Report Writing: 1 microtopic (E-mail writing) |
| 9 | quantitative-aptitude › Ratio and Proportion | 2 microtopics |

Total against the 2026-12-12 census: 1 subject, 14 topic-level topics, 21 microtopics.

The new topics have no questions yet. That is intended: the syllabus is shown even where practice is missing.

Not added, because they exist live already: english-language Essay Writing, Précis Writing, Letter and Report
Writing, Paragraph Writing, Comprehension and Summary; english-language › Grammar › Spelling;
general-intelligence-reasoning › Non-verbal Reasoning (used as a parent). Figural series, pattern completion,
mirror and water images, and paper folding are not added: the existing general-intelligence-reasoning microtopics
"Figure series and pattern completion" (`6a36422b-…`) and "Mirror, water image and paper folding" (`dbcd498e-…`)
already cover them (CAT-WAVE1-1-FIX1). Hindi Language is not added.

## Tool

`scripts/cat_wave1_1.py` uses the deployed backend's admin API only (standard library, Python 3.10+):

| step | endpoint |
|---|---|
| wake | `GET /api/health`, polled until it answers (Render cold start) |
| read | `GET /api/admin/exam-intelligence-cms/subjects`, `GET …/topics?subject_id=` (paged, checked against `total`) |
| create | `POST …/subjects`, then `POST …/topics` |

**What it checks before writing (exit 3, nothing written):**

- Every subject resolves by slug. Only `statistics` may be missing, and then it is planned for creation.
- Every parent resolves by subject, name (case-insensitive), `level = 'topic'` and `parent_topic_id IS NULL` to
  exactly one row. Where the data file gives the parent's id, the match must be that id.
- `--live` re-reads the catalogue and refuses unless the plan's sha equals the `--plan-sha` of the reviewed dry
  run.

**Skip rule.** An item is skipped when its subject and parent already hold a row with the same name
(case-insensitive) or the same slug. The CMS upsert is not relied on: with a NULL parent it never conflicts.
The script never updates, re-parents or deactivates a row.

**Rows written.** `is_active = true`, `metadata = {"tier": "official", "ticket": "CAT-WAVE1-1"}` on topics,
`{"ticket": "CAT-WAVE1-1"}` on the subject. No `metadata.exams` key: these subjects are body-agnostic. The new
subject has no `subject_group`, so it gets the generic PYQ runtime policy, not the quant/english/reasoning one.
Slugs follow migrations 273/275/305/306: `<prefix>-<slugified name>-<left(md5(name), 8)>`, prefix `stat`,
`reas`, `gk`, `eng` or `qa`.

## Preconditions

- `ADMIN_STUDY_OS_ENABLED` is on for the deployed backend (the CMS endpoints return 404 otherwise).
- An admin JWT with `exam_intelligence.cms` (`super_admin` has it).

## Steps (PowerShell)

1. **Token.**
   ```powershell
   . D:\GovtExamAgent\Set-CcpToken.ps1; Set-CcpToken   # sets $env:CCP_ADMIN_JWT and $env:CCP_API_BASE
   ```
2. **Dry run** (default; wakes the backend first).
   ```powershell
   python scripts\cat_wave1_1.py
   ```
3. **Review** the printed plan:
   - Every line reads `create`, or `skip (exists <id>)` for a row added since the census.
   - Parents show the expected ids (Non-verbal Reasoning `175f9260-…`, General Science `424cc8f1-…`, History
     `05d91fb6-…`, Indian Polity and Constitution `e8948b78-…`, Vocabulary `66666666-…`, Letter and Report
     Writing `67cf777c-…`, Ratio and Proportion `1cdce1ef-…`).
   - The "Existing children" list: look for a near-duplicate the name match cannot see (for example an
     existing "Figure series and pattern completion" under Non-verbal Reasoning). If one is found, stop and
     decide before running live.
   - Any `!` line (same name elsewhere in the subject) is understood.
   - Note the `plan sha`.
4. **Live.**
   ```powershell
   python scripts\cat_wave1_1.py --live --plan-sha <sha from step 3>
   ```
   Exit 3 with "plan sha … differs": the catalogue changed since the dry run. Go back to step 2.
   The script creates the subject, then topic-level rows, then microtopics, then re-reads and checks every
   addition is present once, active, under its parent. Exit 4 means that check failed: read the `✗` lines.
   A run that fails part-way is resumed by repeating steps 2–4; created rows then plan as `skip`.
5. **Verify in SQL** (read-only, Supabase SQL editor). Record the output as evidence.

   ```sql
   -- a. Everything this run created (expect 1 subject; 35 topics: 14 topic-level, 21 microtopics).
   select (select count(*) from public.subjects where metadata->>'ticket' = 'CAT-WAVE1-1') as subjects,
          count(*) as topics,
          count(*) filter (where parent_topic_id is null and level = 'topic') as topic_level,
          count(*) filter (where parent_topic_id is not null and level = 'microtopic') as microtopics,
          count(*) filter (where not is_active) as inactive,
          count(*) filter (where metadata ? 'exams') as with_exams_key
     from public.topics where metadata->>'ticket' = 'CAT-WAVE1-1';

   -- b. Each addition with its parent (expect 35 rows; parents as in the table above).
   select s.slug as subject, p.name as parent, p.id as parent_id, t.name, t.level, t.is_active
     from public.topics t
     join public.subjects s on s.id = t.subject_id
     left join public.topics p on p.id = t.parent_topic_id
    where t.metadata->>'ticket' = 'CAT-WAVE1-1'
    order by s.slug, p.name nulls first, t.name;

   -- c. No duplicate names under any parent these rows touch (expect 0 rows).
   select t.subject_id, t.parent_topic_id, lower(t.name) as name, count(*)
     from public.topics t
    where t.subject_id in (select subject_id from public.topics where metadata->>'ticket' = 'CAT-WAVE1-1')
      and (t.parent_topic_id is null
           or t.parent_topic_id in (select parent_topic_id from public.topics
                                     where metadata->>'ticket' = 'CAT-WAVE1-1'))
    group by 1, 2, 3
   having count(*) > 1;

   -- d. Topic-level parents untouched (expect 7 rows, all is_active, parent_topic_id null).
   select id, name, level, parent_topic_id, is_active from public.topics
    where id in ('175f9260-6e16-46da-90c9-dde69f08009f', '424cc8f1-b96f-4fef-b2db-76128e34c7d0',
                 '05d91fb6-221d-4e09-8477-c3d0f8a50138', 'e8948b78-aa3e-434b-9959-32c047b42be9',
                 '66666666-6666-6666-6666-666666666666', '67cf777c-c7b2-2f03-13c6-44a679ea490b',
                 '1cdce1ef-e454-4354-b62c-c3c8a7a44fb8');
   ```

## Rollback

Deactivate through the CMS topic screen (`PATCH …/topics/{id}` with `is_active = false`), rows identified by
`metadata->>'ticket' = 'CAT-WAVE1-1'`. The rows carry no questions, coverage or tags, so nothing else moves.
