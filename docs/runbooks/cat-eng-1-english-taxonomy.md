# Runbook: approved English taxonomy additions (CAT-ENG-1, operator step OPS-CAT-ENG-1)

## Why

The English topic taxonomy (`claude/english-topic-taxonomy.md`, a claude.ai project doc that is not in the repo;
approved by John on 2026-12-16) names 36 microtopics the catalogue does not hold. This run adds exactly those,
from `workbench/catalogs/cat_eng_1_topics.json`:

| # | english-language › parent | parent id | adds |
|---|---|---|---|
| 1 | Grammar (live-only; holds Spelling) | `c4b8ebe3-3173-4864-9e04-16ab99470c6e` | 21 microtopics |
| 2 | Error Spotting | resolved by name | 1 microtopic |
| 3 | Vocabulary | `66666666-6666-6666-6666-666666666666` | 10 microtopics |
| 4 | Idioms and Phrases | resolved by name | 1 microtopic |
| 5 | Sentence Improvement | resolved by name | 2 microtopics |
| 6 | Reading Comprehension | resolved by name | 1 microtopic |

Total: 0 subjects, 0 topic-level topics, 36 microtopics.

- **Topics only.** No questions, rule cards, notes or coverage rows. The new microtopics show in syllabi with
  no practice yet. That is intended, as in CAT-WAVE1-1.
- **Drills.** `drillModules.js` is not changed. A new microtopic joins a drill module only once it has questions.
- **Legacy duplicates.** Prepositions, Articles, Tense, Subject-Verb Agreement, Pronoun Reference, Modifiers and
  Redundancy are not touched. Their merge is CAT-ENG-2; the census in the last section collects its inputs.

## Tool

The CAT-WAVE1-1 script `scripts/cat_wave1_1.py`, with `--data`. The script is unchanged; its flow is described in
`docs/runbooks/cat-wave1-1-catalogue-additions.md`. In short:

- It talks to the deployed backend's admin API only (`GET /api/health`, `GET …/subjects`, `GET …/topics`,
  `POST …/topics`). No SQL, no service key.
- **Parent resolution.** Each parent resolves by (subject `english-language`, name case-insensitive,
  `level = 'topic'`, `parent_topic_id IS NULL`) to exactly one row. For Grammar and Vocabulary the match must
  also be the id above. A miss, a wrong level, an ambiguous name or an id mismatch exits 3 with nothing written.
- **Skip rule.** An item is skipped when its parent already holds a row with the same name (case-insensitive) or
  the same slug. The script never updates, re-parents or deactivates a row.
- **Rows written.** `level = 'microtopic'`, `is_active = true`,
  `metadata = {"tier": "official", "ticket": "CAT-ENG-1"}`. No `metadata.exams` key: `english-language` is
  body-agnostic. Audit reason: `CAT-ENG-1: approved English taxonomy addition (claude/english-topic-taxonomy.md)`.
- **Slugs.** `eng-<slugified name>-<left(md5(name), 8)>`, from `make_slug(name, "eng")` in
  `workbench/corpus/qre/reglib.py`.

## Preconditions

- `ADMIN_STUDY_OS_ENABLED` is on for the deployed backend (the CMS endpoints return 404 otherwise).
- An admin JWT with `exam_intelligence.cms` (`super_admin` has it).

## Steps (PowerShell)

1. **Token.**
   ```powershell
   . D:\GovtExamAgent\Set-CcpToken.ps1; Set-CcpToken   # sets $env:CCP_ADMIN_JWT and $env:CCP_API_BASE
   ```
2. **Wake the backend and dry run.** The script polls `/api/health` until the Render instance answers, then
   prints the plan. Nothing is written.
   ```powershell
   python scripts\cat_wave1_1.py --data workbench\catalogs\cat_eng_1_topics.json
   ```
   Expected on the 2026-12-16 catalogue:
   ```
   to create: subjects 0, topic-level 0, microtopics 36; skipped 0
   ```
3. **Review** the printed plan.
   - Every line reads `create`, or `skip (exists <id>)` for a row added since 2026-12-16.
   - Grammar shows `c4b8ebe3-…` and Vocabulary `66666666-…`. Note the ids the other four parents resolved to.
   - Read the "Existing children" list of each parent for a near-duplicate the name match cannot see. The
     repo-side check (CAT-ENG-1 PR, P3) found no exact match and flagged these overlaps, all kept on purpose:

     | new microtopic | overlaps |
     |---|---|
     | Synthesis of sentences; Noun, adjective and adverb clauses | Sentence Transformation, Simple / Compound / Complex Sentences |
     | Coordinating and subordinating conjunctions | Error Spotting › Correlative conjunctions and parallelism |
     | Reflexive and emphatic pronouns; Relative pronouns | Error Spotting › Pronoun reference and agreement; Pronoun Reference (legacy) |
     | Order and position of adjectives; Adjective versus adverb confusion | Sentence Improvement › Word order and modifier placement; Modifiers (legacy) |
     | Conditionals; Subjunctive and wishes | Error Spotting › Tense and sequence of tenses; Tense (legacy) |
     | Unidiomatic expressions and Indianisms | Fill in the Blanks › Correct and incorrect usage of a word; Word Choice; Collocations |
     | Words for personality / speech / professions / actions | Vocabulary › One-word substitution |
     | Economy, governance and policy vocabulary | Vocabulary › Formal and business register; Formal Vocabulary |
     | Foreign words and phrases in English | Vocabulary › One-word substitution |
     | Proverbs | Idioms and Phrases › Meaning of an idiom in context |
     | Odd sentence out; Sentence insertion | Sentence Improvement › Sentence rearrangement (para jumble); Logical Order; Cohesion |
     | Paragraph summary | Reading Comprehension › Main idea and central theme; Comprehension and Summary; Précis Writing |

     A live child that is not in this table and reads as the same thing as a new row (for example an affix
     microtopic next to "Prefixes") is a reason to stop and decide before going live.
   - Any `!` line (the same name under another parent) is understood.
   - Note the `plan sha`.
4. **Live.**
   ```powershell
   python scripts\cat_wave1_1.py --data workbench\catalogs\cat_eng_1_topics.json --live --plan-sha <sha from step 3>
   ```
   - Exit 3 with "plan sha … differs": the catalogue changed since the dry run. Go back to step 2.
   - The script creates the microtopics, re-reads the catalogue and checks that every addition is present once,
     active, under its parent. Exit 4 means that check failed: read the `✗` lines.
   - A run that fails part-way is resumed by repeating steps 2–4. Created rows then plan as `skip`.
5. **Verify in SQL** (read-only, Supabase SQL editor). Record the output as evidence.

   ```sql
   -- a. Rows this run created (expect topics 36, microtopics 36, the rest 0).
   select count(*) as topics,
          count(*) filter (where parent_topic_id is not null and level = 'microtopic') as microtopics,
          count(*) filter (where parent_topic_id is null) as topic_level,
          count(*) filter (where not is_active) as inactive,
          count(*) filter (where metadata ? 'exams') as with_exams_key
     from public.topics where metadata->>'ticket' = 'CAT-ENG-1';

   -- b. Each locked name exists exactly once under its parent, active, level = microtopic (expect 0 rows).
   --    Matched by name, so a row that existed before the run counts too.
   with locked(parent, name) as (values
     ('Grammar', 'Kinds of nouns'),
     ('Grammar', 'Gender of nouns'),
     ('Grammar', 'Possessive case'),
     ('Grammar', 'Reflexive and emphatic pronouns'),
     ('Grammar', 'Relative pronouns'),
     ('Grammar', 'Quantifiers (few, little, much, many, some, any)'),
     ('Grammar', 'Demonstratives and distributives'),
     ('Grammar', 'Degrees of comparison'),
     ('Grammar', 'Order and position of adjectives'),
     ('Grammar', 'Transitive and intransitive verbs and principal parts'),
     ('Grammar', 'Modals and auxiliaries'),
     ('Grammar', 'Infinitives'),
     ('Grammar', 'Gerunds and gerund versus infinitive'),
     ('Grammar', 'Conditionals'),
     ('Grammar', 'Subjunctive and wishes'),
     ('Grammar', 'Adjective versus adverb confusion'),
     ('Grammar', 'Inversion after negative adverbials'),
     ('Grammar', 'Coordinating and subordinating conjunctions'),
     ('Grammar', 'Noun, adjective and adverb clauses'),
     ('Grammar', 'Synthesis of sentences'),
     ('Grammar', 'Question tags'),
     ('Error Spotting', 'Unidiomatic expressions and Indianisms'),
     ('Vocabulary', 'Latin and Greek roots'),
     ('Vocabulary', 'Prefixes'),
     ('Vocabulary', 'Suffixes and word class'),
     ('Vocabulary', 'Word families'),
     ('Vocabulary', 'Words for personality and behaviour'),
     ('Vocabulary', 'Words for speech and writing style'),
     ('Vocabulary', 'Words for professions and specialists'),
     ('Vocabulary', 'Words for actions, attitudes and emotions'),
     ('Vocabulary', 'Economy, governance and policy vocabulary'),
     ('Vocabulary', 'Foreign words and phrases in English'),
     ('Idioms and Phrases', 'Proverbs'),
     ('Sentence Improvement', 'Odd sentence out'),
     ('Sentence Improvement', 'Sentence insertion'),
     ('Reading Comprehension', 'Paragraph summary')
   ),
   parents as (
     select t.id, t.name from public.topics t join public.subjects s on s.id = t.subject_id
      where s.slug = 'english-language' and t.parent_topic_id is null and t.level = 'topic'
   )
   select l.parent, l.name, count(distinct p.id) as parents_found, count(c.id) as rows_found,
          count(c.id) filter (where not c.is_active) as inactive,
          count(c.id) filter (where c.level <> 'microtopic') as wrong_level
     from locked l
     left join parents p on lower(p.name) = lower(l.parent)
     left join public.topics c on c.parent_topic_id = p.id and lower(c.name) = lower(l.name)
    group by l.parent, l.name
   having count(distinct p.id) <> 1 or count(c.id) <> 1
       or count(c.id) filter (where not c.is_active) > 0
       or count(c.id) filter (where c.level <> 'microtopic') > 0;

   -- c. Per parent (expect Grammar 21, Vocabulary 10, Sentence Improvement 2, and 1 each for Error Spotting,
   --    Idioms and Phrases, Reading Comprehension; fewer where step 3 showed a skip).
   select p.name as parent, p.id as parent_id, count(*) as added
     from public.topics t join public.topics p on p.id = t.parent_topic_id
    where t.metadata->>'ticket' = 'CAT-ENG-1'
    group by 1, 2 order by 1;

   -- d. No duplicate name under any of the six parents (expect 0 rows).
   select p.name as parent, lower(t.name) as name, count(*)
     from public.topics t join public.topics p on p.id = t.parent_topic_id
    where t.parent_topic_id in (select parent_topic_id from public.topics where metadata->>'ticket' = 'CAT-ENG-1')
    group by 1, 2
   having count(*) > 1;

   -- e. The parents are untouched (expect 6 rows, all level = topic, parent_topic_id null, is_active).
   select t.id, t.name, t.level, t.parent_topic_id, t.is_active
     from public.topics t join public.subjects s on s.id = t.subject_id
    where s.slug = 'english-language' and t.parent_topic_id is null
      and t.name in ('Grammar', 'Error Spotting', 'Vocabulary', 'Idioms and Phrases', 'Sentence Improvement',
                     'Reading Comprehension')
    order by t.name;
   ```

## Rollback

Deactivate through the CMS topic screen (`PATCH …/topics/{id}` with `is_active = false`), rows identified by
`metadata->>'ticket' = 'CAT-ENG-1'`. The rows carry no questions, coverage or tags, so nothing else moves.

## Legacy census for CAT-ENG-2 (read-only)

Not a CAT-ENG-1 step and not a gate for it. Run it in the Supabase SQL editor at any time and hand the output to
CAT-ENG-2, which decides whether the seven legacy microtopics are merged or retired. Nothing here writes.

The ids are the legacy rows of the English drills map
(`app/frontend/src/features/study/english-drills/drillModules.js`).

```sql
-- L1. The legacy rows and their parents (expect 7 rows).
with legacy(id, label) as (values
  ('5db857e5-5b9d-2f80-0046-1978c199ed85'::uuid, 'Prepositions'),
  ('b790ab2c-17e8-9025-f313-2c44d24dac8d'::uuid, 'Articles'),
  ('aa680736-24d9-abb2-d7f2-ad3bcb2acb77'::uuid, 'Tense'),
  ('b9facc82-38d7-f725-7c97-8b5894c157f0'::uuid, 'Subject-verb agreement (legacy)'),
  ('c6beb287-3fef-397f-e204-57f8e4053328'::uuid, 'Pronoun reference (legacy)'),
  ('aca53761-13fc-65c9-bd3c-9f324e9a589f'::uuid, 'Modifiers'),
  ('84fae1ba-f1d4-98da-1c09-45c51ceb2e22'::uuid, 'Redundancy')
)
select l.label, t.id, t.name, t.slug, t.level, t.is_active,
       p.id as parent_id, p.name as parent_name, p.level as parent_level
  from legacy l
  left join public.topics t on t.id = l.id
  left join public.topics p on p.id = t.parent_topic_id
 order by l.label;

-- L2. mock_question_bank rows by source_kind and reviewer_status. The leaf is coalesce(microtopic_id, topic_id).
with legacy(id, label) as (values
  ('5db857e5-5b9d-2f80-0046-1978c199ed85'::uuid, 'Prepositions'),
  ('b790ab2c-17e8-9025-f313-2c44d24dac8d'::uuid, 'Articles'),
  ('aa680736-24d9-abb2-d7f2-ad3bcb2acb77'::uuid, 'Tense'),
  ('b9facc82-38d7-f725-7c97-8b5894c157f0'::uuid, 'Subject-verb agreement (legacy)'),
  ('c6beb287-3fef-397f-e204-57f8e4053328'::uuid, 'Pronoun reference (legacy)'),
  ('aca53761-13fc-65c9-bd3c-9f324e9a589f'::uuid, 'Modifiers'),
  ('84fae1ba-f1d4-98da-1c09-45c51ceb2e22'::uuid, 'Redundancy')
)
select l.label, q.source_kind, q.reviewer_status, count(q.id) as questions
  from legacy l
  left join public.mock_question_bank q on coalesce(q.microtopic_id, q.topic_id) = l.id
 group by 1, 2, 3
 order by 1, 2, 3;

-- L3. pyq_question_topic_tags rows by tag_role and reviewer_status.
with legacy(id, label) as (values
  ('5db857e5-5b9d-2f80-0046-1978c199ed85'::uuid, 'Prepositions'),
  ('b790ab2c-17e8-9025-f313-2c44d24dac8d'::uuid, 'Articles'),
  ('aa680736-24d9-abb2-d7f2-ad3bcb2acb77'::uuid, 'Tense'),
  ('b9facc82-38d7-f725-7c97-8b5894c157f0'::uuid, 'Subject-verb agreement (legacy)'),
  ('c6beb287-3fef-397f-e204-57f8e4053328'::uuid, 'Pronoun reference (legacy)'),
  ('aca53761-13fc-65c9-bd3c-9f324e9a589f'::uuid, 'Modifiers'),
  ('84fae1ba-f1d4-98da-1c09-45c51ceb2e22'::uuid, 'Redundancy')
)
select l.label, g.tag_role, g.reviewer_status, count(g.question_id) as tags
  from legacy l
  left join public.pyq_question_topic_tags g on g.topic_id = l.id
 group by 1, 2, 3
 order by 1, 2, 3;

-- L4. exam_topic_coverage rows by exam and reviewer_status.
with legacy(id, label) as (values
  ('5db857e5-5b9d-2f80-0046-1978c199ed85'::uuid, 'Prepositions'),
  ('b790ab2c-17e8-9025-f313-2c44d24dac8d'::uuid, 'Articles'),
  ('aa680736-24d9-abb2-d7f2-ad3bcb2acb77'::uuid, 'Tense'),
  ('b9facc82-38d7-f725-7c97-8b5894c157f0'::uuid, 'Subject-verb agreement (legacy)'),
  ('c6beb287-3fef-397f-e204-57f8e4053328'::uuid, 'Pronoun reference (legacy)'),
  ('aca53761-13fc-65c9-bd3c-9f324e9a589f'::uuid, 'Modifiers'),
  ('84fae1ba-f1d4-98da-1c09-45c51ceb2e22'::uuid, 'Redundancy')
)
select l.label, e.slug as exam, c.reviewer_status, count(c.topic_id) as coverage_rows
  from legacy l
  left join public.exam_topic_coverage c on c.topic_id = l.id
  left join public.exams e on e.id = c.exam_id
 group by 1, 2, 3
 order by 1, 2, 3;
```

A label with one row of nulls and a count of 0 has no rows in that table.
