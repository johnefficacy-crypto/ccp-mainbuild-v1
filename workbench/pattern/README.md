# Exam pattern packs (PATTERN-DATA-1)

One JSON file per exam phase: `packs/<exam_slug>/<year>-<phase_slug>.json`, pack
format v1 (`app/backend/app/exam_intelligence/pattern_packs/models.py`). Every
value comes from the notification text the pack cites (`source.text_path`;
quotes are checked against `<year>.server.txt`, the backend's own extraction).
Nothing is filled from memory or from other years.

## Lint

```powershell
cd app\backend
python -m app.exam_intelligence.pattern_packs.lint ..\..\workbench\pattern\packs\upsc-cse\2026-mains.json --repo-root ..\..
```

Offline the linter warns `phase_unverified`: phase slugs are checked against the
cycle's live phases at stage time (422 `unknown_phase_slug`).

## Stage → check → commit → review

```powershell
$env:PATTERN_PACK_ADMIN_TOKEN = '<admin access token>'   # never printed
$env:PATTERN_PACK_API_URL     = 'https://<backend>'
.\scripts\pattern_pack.ps1 stage  -Pack workbench\pattern\packs\national-nabard-grade-a\2025-phase-i.json -Pdf <notification.pdf>
.\scripts\pattern_pack.ps1 status -ImportId <id>     # evidence check + live resolution report
.\scripts\pattern_pack.ps1 commit -ImportId <id>
.\scripts\pattern_pack.ps1 review -ImportId <id> -Reason 'Checked against the notification'
```

Read the plan that `status` prints before `commit`:

- `[insert]` / `[update]`: a section matched on (phase, primary subject, label).
  A section whose live label differs from the pack's is inserted, and the old
  one appears below.
- **delete on commit**: live sections the pack does not list that nothing
  references. These are removed.
- **orphan_referenced**: live sections the pack does not list that coverage,
  PYQs or the mock bank reference. These are never removed.
- **orphan_elective**: elective (optional-paper) sections. These are never removed.
- `live pool`: published MCQs in `mock_question_bank` for the exam across the
  section's mapped subjects.

## Negative marking

The stored value is a signed absolute per-question penalty with two decimals.

- A fraction `f` gives −(f × marks ÷ question_count).
- An absolute value `0.50` gives `-0.50`.
- No penalty gives `0`.

The original object is kept in `metadata.negative_marking_source`.

## Packs

| Exam | Phase | Sections | Penalty / question |
|---|---|---|---|
| SSC CGL 2026 | tier-i | 4 × (25 q, 50 marks, 15 min) | -0.50 |
| SSC CGL 2026 | tier-ii | P-I S-I 60/180/60, S-II 70/210/60, S-III CKT 20/60/15; P-II Statistics 100/200/120; P-III GS(F&E) 100/200/120 | -1.00 (Paper-I), -0.50 (II, III) |
| PFRDA 2026 | phase-i | Paper 1: English 20/25, QA 20/25, Reasoning 30/25, GA 20/25; Paper 2 (General) 50/100/40 | -0.31, -0.31, -0.21, -0.31; -0.50 |
| PFRDA 2026 | phase-ii | Paper 1 English descriptive 3/100/60; Paper 2 (General) 50/100/40 | -; -0.50 |
| IFSCA 2025 | phase-i | Paper 1: GA (fin.), English, QA, Reasoning 25/25 each; Paper 2 (General) 50/100/60 | -0.25; -0.50 |
| IFSCA 2025 | phase-ii | Paper 1 English descriptive -/100/60; Paper 2 (General) 50/100/60 | -; -0.50 |
| NABARD 2025 | phase-i | 8 tests, 200 q / 200 marks / 120 min composite | -0.25 |
| NABARD 2025 | phase-ii | Paper I English descriptive 3/100/90; Paper II objective 30/50/30; Paper II descriptive -/50/90 | -; -0.42; - |
| UPSC CSE 2026 | mains | Paper-B English 300; Essay 250; GS-I…GS-IV 250 each | - (descriptive) |

## BLOCKED-SOURCE

| Exam | Phase | Why | Document needed |
|---|---|---|---|
| UPSC CSE 2026 | prelims | The notification gives 200 marks and 2 hours per paper but no question counts, so the "one-third" penalty cannot be normalised per question | Prelims question paper / e-admit card instructions with the number of questions per paper |
| RBI Grade B 2026 | phase-i, phase-ii | No negative-marking rule, and no per-test question counts or marks for Phase I | RBI Information Handout for the 2026 Grade B examination |
| SEBI Grade A 2025 | phase-i, phase-ii | No question counts, so the 1/4 penalty cannot be normalised | SEBI Information Handout for the 2025 Grade A examination |

## Operator to confirm

These are values the notification fixes but whose mapping or scope it does not.

- **Phase slugs.** Confirmed in earlier packs: UPSC `prelims`, `mains`, `personality-test`; SSC `tier-iii`. Assumed: SSC `tier-i` and `tier-ii`; PFRDA, IFSCA and NABARD `phase-i` and `phase-ii`. Stage refuses an unknown slug.
- **Subjects not in the catalogue.** SSC Tier-II Paper-II uses `subject_slug: statistics` and UPSC mains Essay uses `subject_slug: essay`. Stage refuses with `subject_not_resolved` until a subject with that slug exists, or the pack names the right one.
- **Inferred subject ids:**
  - `09db7afb…` for UPSC General Studies, inferred from the gs- microtopics in migration 269;
  - `cf18392b…` (general-knowledge) for General Awareness in SSC, NABARD and PFRDA;
  - `0f2ac69b…` (Computer Knowledge, migration 275) for the SSC CKT.
- **Stream-specific papers.** Paper 2 of PFRDA and IFSCA is modelled as the General Stream only. The specialist streams and the NABARD Specialist mains differ and are not in these packs.
- **Topics without a subject.** PFRDA Paper 2 lists AI, Media and Marketing topics that have no subject; they are not mapped.
- **Mixed-mark papers.** NABARD Phase II Paper II objective has "some questions carry 2 marks each and some … 1 mark". Its penalty, -0.42, is the average per question (50 ÷ 30 × ¼).
- **Excluded from the packs.** UPSC Paper-A (Indian language: no subject) and the Optional papers (elective sections, never touched). SSC Section-IV DEST (a skill test, not questions).
