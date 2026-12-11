# SYL-GROUP-1 — group the roadmap and Subject Hub by exam paper

Locked (C1, 2026-12-11):
- Topics shared across QRE subjects stay shared. The exam's paper decides the heading aspirants see.
- When the shown coverage spans more than one phase of the exam, every paper heading is prefixed with the phase name ("Prelims · …", "Mains · …"). Otherwise the plain `section_label` is used.
- COV-PHASE-01's one-row-per-topic canonical coverage is kept. A topic appears only under its canonical paper, so nothing is shown twice.

Scope: no migration and no live DB. The branch is `feat/SYL-GROUP-1`, cut from `origin/main` at `33090e6`.

## Preflight

**P1 — where the grouping lives today.**
- **Roadmap.** `roadmap.derive_roadmap` grouped macros by `node["subject_id"]` and emitted one entry per subject (`subjects → macros`). `build_roadmap` wraps it with the exam `rollup`.
- **Subject Hub list.** `subjects.list_subjects` bucketed coverage rows by `subject_id`, giving one card per subject.

**P2 — the section on coverage, and its label.**
- **The column.** `exam_topic_coverage.section_id` references `exam_phase_sections(id)` (`030_exam_registry_cycles_phases.sql:100`).
- **The label.** `exam_phase_sections.section_label` is `not null`. Each section row carries one primary `subject_id`, and labels are unique per `(exam_phase_id, subject_id, section_label)` (`030:77-93`). A multi-subject paper such as CSAT is therefore several section rows sharing one label. Its extra subjects are also listed in `exam_phase_section_subjects` (`327_pattern_data_1_section_subjects.sql:47-54`).
- **The phase.** `exam_phases.phase_name` and `phase_order` are at `030:50-62`.
- **How coverage arrives.** Locked coverage reaches both surfaces through `planner.load_scoped_coverage_checked`, which selects `section_id` (`planner.py:312+`). It does two things before either surface sees a row:
  - scopes rows to the user's sections (`_in_scope_section_ids`, `planner.py:546`);
  - canonicalises to one row per topic (`_canonical_coverage_rows`, `planner.py:477`).

**P3 — impact, from live locked coverage (operator data, 2026-12-11).**

| Exam | Locked rows | Section on rows | Headings today | Headings after |
|---|---|---|---|---|
| ifsca-grade-a | 298 | none (NULL, no phase) | subjects | subjects (unchanged) |
| national-nabard-grade-a | 360 | none | subjects | subjects (unchanged) |
| national-ssc-cgl | 69 | none | subjects | subjects (unchanged) |
| pfrda-grade-a | 249 | none | subjects | subjects (unchanged) |
| rbi-grade-b | 254 | none | subjects | subjects (unchanged) |
| sebi-grade-a | 415 | none | subjects | subjects (unchanged) |
| ssc-cgl-legacy-sandbox-do-not-use | 7 | none (phase "Tier 1") | subjects | subjects (unchanged) |
| upsc-cse | all | every row | subjects | see the list below |

UPSC CSE headings after the change. Two phases are present, so every heading is prefixed. Locked row counts are in brackets.
- **Prelims:**
  - Prelims · General Studies Paper I (7)
  - Prelims · General Studies Paper II / CSAT (6), one paper with subject sub-headings
- **Mains, general studies:**
  - Mains · General Studies I (176)
  - Mains · General Studies II (89)
  - Mains · General Studies III (116)
  - Mains · General Studies IV (Ethics) (75)
- **Mains, optional papers** (each shown only for the optional subject the user has chosen, via elective scoping):

  | Optional subject | Paper-1 | Paper-2 |
  |---|---|---|
  | Anthropology | 116 | 64 |
  | Geography | 80 | 82 |
  | History | 127 | 106 |
  | PSIR | 127 | 89 |
  | Public Administration | 74 | 75 |
  | Sociology | 43 | 58 |

No exam loses information. The pattern packs have "Paper 2 (General Stream)" in two phases of IFSCA, PFRDA and SEBI, but live coverage for those exams has no `section_id`, so no collision is possible. If one appeared later, the phase prefix would separate the two papers.

## Implementation

- **`app/backend/app/study_os/paper_groups.py`** (new). The one rule shared by both surfaces.
  - `load_section_info` does batched, paginated reads of `exam_phase_sections` (label, phase, sort order) and `exam_phases` (name, order).
  - `spans_phases` tells whether the shown coverage covers more than one distinct phase name.
  - `group_for` returns the heading and its sort key.
  - The group key is the heading text. Same-labelled sections of a cycle-less template phase and its cycle-attached twin (same phase name) therefore read as one paper.
- **Roadmap** (`roadmap.py`).
  - The loader reads the paper labels for the canonical coverage rows. A failed read raises `RoadmapReadError`, so the endpoint answers 503.
  - `derive_roadmap` places each macro under its own coverage row's paper. A macro with no coverage row of its own takes its highest-priority covered descendant's paper. With no section, the macro falls back to its subject.
  - Each group carries `group_key`, `group_type` (`section` | `subject`), `group_label`, and `name` (= label).
  - `subject_id` is the single subject's id, or `null` for a multi-subject paper.
  - Each group also carries `rollup` and the flat `macros` list, both kept for back-compat. A paper with more than one subject adds `subject_groups[]`, each with `{subject_id, name, rollup, macros}`.
  - `exam_rollup` counts each macro once, by `topic_id`.
- **Subject Hub list** (`subjects.list_subjects`).
  - Coverage is bucketed by paper and then subject. Each card carries `group_key`, `group_type` and `group_label`.
  - Cards are sorted by paper order (phase order, then section order), then weak-first and alphabetical within a paper. With no sections the old order is unchanged.
  - A failed paper read degrades to subject grouping, matching the hub's existing graceful posture.
- **Frontend.**
  - `SyllabusRoadmap.jsx` renders the paper heading. When `subject_groups` is present it renders one subject sub-heading per subject, each with its own Covered / Mastered.
  - `withSelfMark` also patches the copies of a node inside `subject_groups`.
  - `Subjects.jsx` groups cards under paper headings when any card has a section. A subject that sits under two papers is plotted once on the mastery radar.
- **Unchanged:** self-mark, studied derivation, the Schedule / Arrange link, and mastery (no writes).

## Verification

- `tests/study_os/test_syl_group1_roadmap.py`: 17 tests.
  - A topic with section coverage sits under the section label.
  - A single-subject paper has no extra level.
  - A CSAT paper with three shared subjects is one group with subject sub-headings, and its rollups are correct.
  - With no section, subject grouping is unchanged. An unknown section falls back to the subject.
  - Two phases prefix every heading; one phase uses the plain label. Template and cycle twins read as one paper.
  - An uncovered macro takes its descendant's paper.
  - Each topic appears once and the exam rollup counts each leaf once.
  - The UPSC two-phase endpoint shows the prefixed headings and the CSAT sub-headings.
  - A failure of either paper read returns 503 on the roadmap.
  - The hub groups cards by paper with the prefix, keeps subject cards without sections, and degrades to subjects when the paper read fails.
- `test_roadmap.py::test_endpoint_builds_the_scoped_tree` was updated: its covered row carries a section, so the paper now heads the group.
- Frontend: 3 roadmap tests and 2 Subject Hub tests added.
