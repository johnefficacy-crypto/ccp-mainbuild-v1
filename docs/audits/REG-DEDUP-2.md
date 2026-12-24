# REG-DEDUP-2: active duplicates, umbrella rows and the combined RRB row

Migration `366_reg_dedup_2_hide_duplicate_and_umbrella_exams.sql` hides six exam rows with
REG-DEDUP-1's mechanism (`is_active = false`, one audit row each). Nothing is deleted, renamed
or moved. The combined RRB row stays active.

Written from the repo and the 2026-12-24 registry export quoted in the ticket. No production
query was run by the author: live counts come from `workbench/sql/REG-DEDUP-2_census.sql`.

## Decisions

| Row | Decision | Kept row |
|---|---|---|
| `bihar-integrated-combined-competitive-examination` | hide | `bihar-bpsc-combined-competitive-examination-cce` |
| `rajasthan-rajasthan-state-and-subordinate-services` | hide | `rajasthan-rpsc-rajasthan-administrative-service-ras` |
| `national-state-police-constable-si-exams` | hide (umbrella) | none |
| `national-state-teacher-eligibility-tests-tets` | hide (umbrella) | none |
| `national-state-teacher-recruitment-exams` | hide (umbrella) | none |
| `national-high-court-district-court-exams` | hide (umbrella) | none |
| `national-rrb-je-alp-technician` | **leave active** | see below |

## What references each row (P1)

"Repo" is what the checked-in files show. "Census" is what only production can answer.

| Row | Repo | Census (block 2) |
|---|---|---|
| Bihar and Rajasthan duplicates | no reference in any file | everything |
| Four umbrella rows | 312 only: conducting body left empty because many bodies hold these exams | everything |
| Combined RRB row | 10 cycles, 9 dated (`workbench/cycles/CYC-DATA-1_cycles.csv`, `existing_cycles.csv`); phases (`CYC-DATA-2`); 0 coverage and no eligibility pack (`COV-WAVES-1-sources.md`) | competition rows, user rows |

The census sweeps every foreign key onto `exams`, plus every `exam_id`, `target_exam`,
`target_exams` and `exam_slug` column without one. What a learner can see of each kind:

| Reference | Learner-visible? | Read at (`app/backend/app/`) |
|---|---|---|
| `exam_cycles` | yes, when verified | `api/study_os.py:274`, `study_os/plan_timeline.py:139` |
| `exam_phases` | only through a visible cycle, or as competition phase names | `study_os/plan_timeline.py:197` |
| `exam_competition_metrics` | yes, when reviewed or locked | `exam_intelligence/competition.py:46`, `study_os/competition_context.py:21` |
| `exam_eligibility_rules` | yes, when verified and on a verified cycle | `exam_eligibility/evaluator.py:1085` |
| `eligibility_pack_imports`, `competition_pack_imports`, `pattern_pack_imports` | no | admin only |
| `exam_topic_coverage` | yes, when locked | `study_os/exam_availability.py` |
| `pyq_papers`, `pyq_sources`, `exam_documents`, `syllabus_documents` | yes, when verified | exam intelligence pages |
| `exam_policy_updates` | yes, when published and the exam is active | `api/policy_updates.py:83` |
| `recruitments` | yes, when published | `api/canonical.py:418` |
| `mock_tests`, `study_plans`, `user_exam_goals`, mastery and session tables | yes, the learner's own | study pages |
| `profiles.target_exam` (id, or an old slug) | yes, the learner's target | `study_os/planner.py:167` |
| `aspirant_preferences.target_exams` (slugs) | yes, tracked exams | `api/study_os.py:690` |
| Notifications | deadline alerts carry no exam reference | `scraping/alerts.py` |

## How hiding works (P2)

`is_active = false` removes a row from:

- the exam pickers: `GET /api/exams` (`api/exams.py:138`) and `GET /api/study/exams`
  (`api/study_os.py`, `.eq("is_active", True)`);
- the exam detail page: `GET /api/exams/{slug}` returns 404 (`api/exams.py:197`);
- the exam intelligence catalogue (`exam_intelligence/lookup.py`, `list_active_exams`);
- the planner: a hidden exam cannot be set as target, and a plan for one stops with
  `exam_inactive` (`exam_intelligence/lookup.py:47`, `study_os/planner.py:1746`);
- generated mocks (`study_os/generated_mock_attempt.py:503`).

The catalogue is cached per process for 10 minutes, so a hidden row can linger there that long.
Exam intelligence pages opened by direct URL still describe a hidden exam
(`exam_intelligence/status.py:42`). Both are unchanged from REG-DEDUP-1.

## When a row is skipped

366 re-checks each row against the database and prints a WARNING for every row it leaves alone.
Block 5 of the census shows the same decision beforehand.

- **Any row**: the slug is absent, or already hidden.
- **Duplicates** (REG-DEDUP-1's guards): the kept row is not active; the two rows name different
  conducting bodies; the hidden row has more user data than the kept row, or equal user data and
  more content.
- **Umbrella rows** (new, since there is no kept row to compare with): any learner uses the row,
  or it holds published content.

A duplicate can still be hidden while a few learners target it, if the kept row has at least as
much user data. That is REG-DEDUP-1's rule, and REG-DEDUP-1 had no re-point step, so this one
has none either. Block 3 of the census counts those learners. If it is not zero for a row about
to be hidden, stop and report it.

## Why the combined RRB row stays (D2)

`national-rrb-je-alp-technician` is not a plain duplicate. In the repo's cycle files:

| Exam | Cycles on the combined row | Cycle on the separate row |
|---|---|---|
| `national-rrb-assistant-loco-pilot-alp` | RRB ALP 2024, 2025, 2026 | 2026 |
| `national-rrb-junior-engineer-je` | RRB JE 2024, 2025, 2026 | 2026 |
| `national-rrb-technician` | RRB Technician 2024, 2025, 2026 | 2026 |

The 2024 and 2025 cycles exist nowhere else. The ticket also reports competition data on this row
with labels such as "2024-ALP". Reviewed rows of that kind feed the vacancy and cutoff history on
the exam's page, so hiding the row would remove that history from learners.

**Follow-up needed before it can be hidden**, in this order:

1. Move the 2024 and 2025 cycles, with their phases, to the matching separate row.
2. For 2026, each separate row has its own cycle. Compare the two copies, keep one, and move
   anything attached only to the other.
3. Re-point the competition rows to the matching exam and cycle, and drop the exam suffix from
   labels such as "2024-ALP".
4. Decide the undated placeholder cycle (`191fb07b…`), which belongs to no single exam.
5. Ask or re-point learners who target or track the combined row. One target cannot be mapped to
   one of three exams automatically.
6. Replace the combined slug in `workbench/eligibility/waves/wave2.csv`.
7. Hide the row.

Block 4 of the census lists the cycles and competition rows for steps 1 to 4.

## Operator steps

1. Run `workbench/sql/REG-DEDUP-2_census.sql`, one block at a time, and paste the results.
2. If block 3 shows a learner on a row that block 5 marks `hide`, stop and report it.
3. Apply migration 366 and keep its NOTICE and WARNING lines.
4. Run `workbench/sql/REG-DEDUP-2_verify.sql`. Expect 12 rows of `ok`, 6 audit rows and no
   learner left on a hidden row.
5. Record the outputs as evidence on gate `reg-dedup-2-duplicate-and-umbrella-exams`.

**Undo**: `UPDATE public.exams SET is_active = true WHERE slug = '<slug>';` for the row concerned.
