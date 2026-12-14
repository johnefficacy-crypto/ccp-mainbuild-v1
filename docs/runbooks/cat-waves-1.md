# Runbook: Wave 1–3 catalogue additions (CAT-WAVES-1)

## Why

Coverage for CTET, NDA, SSC JE and UGC NET Paper I needs topics that no live subject holds yet. Each one is an official syllabus heading
(topic) or an official sub-item (microtopic) from the exam's own notice. Mapping tables, citations and spot checks are in
`docs/audits/COV-WAVES-1-sources.md`, which lands in the COV-WAVES-1 PR.

## What it creates

Data: `workbench/catalogs/cat_waves_1_topics.json` (`ticket` `CAT-WAVES-1`). Every item carries `source`, and the
script writes it to the row's `metadata.source`.

| subject (new, L3) | topics | microtopics | from |
|---|---|---|---|
| `child-development-pedagogy` | 8 | 70 | CTET Feb 2026 bulletin, Appendix (Paper I and II) |
| `environmental-studies` | 6 | 4 | CTET Feb 2026 bulletin (Paper I EVS themes) |
| `mathematics-senior-secondary` | 8 | 66 | NDA-I 2027 notice, Paper I syllabus |
| `civil-engineering` | 13 | 80 | SSC JE 2026 notice §14, Part-A |
| `electrical-engineering` | 11 | 49 | SSC JE 2026 notice §14, Part-B |
| `mechanical-engineering` | 11 | 91 | SSC JE 2026 notice §14, Part-C |
| `teaching-research-aptitude` | 10 | 47 | UGC NET Bureau syllabus, Paper-I (code 00), linked from the UGC-NET Dec 2026 bulletin p.44 L675 (COV-WAVES-1-FIX1 F5) |

Total: 7 subjects, 67 topics and 407 microtopics (474 rows).

- **Subjects the script may create.** Only those in `LOCKED_NEW_SUBJECTS["CAT-WAVES-1"]` (the brief's L3 list).
  Any other `create_if_missing` subject STOPs the run.
- **L3 subjects not created.** `basic-science-engineering` and the five state subjects are not created now: their
  sources are BLOCKED. `teaching-research-aptitude` was added in COV-WAVES-1-FIX1 from the official UGC Paper-I
  syllabus (`workbench/eligibility/sources/national-ugc-net/paper-i-syllabus.*`, sha256 `222d54ea…8dd919`). Its units
  are the 10 topics and their bullets the microtopics; Unit III (Comprehension) has none, and the Unit VII bullet
  "Data Interpretation" is not repeated under the topic of the same name. Existing shared topics are reused, never duplicated.
- **Metadata.** The new subjects are body-agnostic and carry no `metadata.exams` key.

## Tool

The CAT-WAVE1-1 script `scripts/cat_wave1_1.py`, with `--data`. Its flow is unchanged: it reads the live catalogue,
creates only what is absent, runs a dry run by default, and gates `--live` on the plan sha.

## Steps (PowerShell)

1. Load a token and wake the backend:
   ```powershell
   . D:\GovtExamAgent\Set-CcpToken.ps1; Set-CcpToken
   ```
2. Dry run (writes nothing):
   ```powershell
   python scripts\cat_wave1_1.py --data workbench\catalogs\cat_waves_1_topics.json
   ```
   Expected on a clean catalogue:
   ```
   to create: subjects 7, topic-level 67, microtopics 407; skipped 0
   ```
   - Any `skip` is a topic that already exists live. Check it in the plan.
   - Any `!` warning is a name that exists under another parent. Read it before going live.
3. Live run, with the sha printed by step 2:
   ```powershell
   python scripts\cat_wave1_1.py --data workbench\catalogs\cat_waves_1_topics.json --live --plan-sha <sha>
   ```
   - The script refuses if the live catalogue changed after the dry run. Run step 2 again.
   - At the end it verifies every item: present once, active, under its parent.
4. Read-only verify (Supabase SQL editor):
   ```sql
   select s.slug, count(*) filter (where t.parent_topic_id is null) as topics,
          count(*) filter (where t.parent_topic_id is not null) as microtopics
   from public.topics t join public.subjects s on s.id = t.subject_id
   where t.metadata->>'ticket' = 'CAT-WAVES-1'
   group by 1 order by 1;
   ```
   Expected per subject:

   | subject | topics | microtopics |
   |---|---|---|
   | child-development-pedagogy | 8 | 70 |
   | civil-engineering | 13 | 80 |
   | electrical-engineering | 11 | 49 |
   | environmental-studies | 6 | 4 |
   | mathematics-senior-secondary | 8 | 66 |
   | mechanical-engineering | 11 | 91 |
   | teaching-research-aptitude | 10 | 47 |

Then run COV-WAVES-1 (`docs/runbooks/cov-waves-1.md`) and stage the PATTERN-DATA-5 packs that name these subjects by
slug (SSC JE, held until PACK-SEL-1; UGC NET Paper I).
