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

`status` runs the evidence check and builds the plan. It stores the plan on the
import together with the sha256 of its canonical JSON. `commit` rebuilds the
plan from the pack and the live rows and refuses with 409 `plan_drift` if the
sha differs, so what is committed is exactly the plan you last read. After a
`plan_drift`, run `status` again, read the new plan, then commit.

Read the plan that `status` prints before `commit`:

- `[insert]` / `[update]`: a section matched on (phase, primary subject, label).
- `[replace]`: a section with `replaces_section_label`. The live section with
  that label (same phase and stream) is updated in place: its label, its
  primary subject and every field. It keeps its id, so its coverage, PYQs and
  bank rows stay attached.
- **delete on commit**: live sections the pack does not list and nothing
  references. These are removed.
- **orphan_referenced**: live sections the pack does not list but coverage,
  PYQs or the mock bank reference. These **block the commit** (listed under
  `blocking`) because they would sit beside the pack's section as a duplicate.
  Name the live label in the pack section's `replaces_section_label` and stage
  again.
- **orphan_elective**: elective (optional-paper) sections. These are never
  removed and never block.
- **blocking**: per phase, everything that refuses the commit:
  - `orphan_referenced`;
  - `replace_target_missing` / `replace_target_ambiguous`: the label names no
    live section, or several;
  - `replace_target_taken`: two pack sections resolve to one live section;
  - `replace_label_taken`: another live section already has the new primary
    subject and label.
- `live pool`: the generated-mock selector's base pool for the section's mapped
  subjects. This is the same read as `mock_blueprint_selection._exam_base_pool`:
  published MCQs of the exam, plus authored exam-less rows the exam may serve,
  minus current-affairs, expired and inactive-PYQ rows. If the read fails, the
  check fails with 503 `pool_unavailable`; a failed read is never shown as 0.

## Negative marking

The stored value is a signed absolute per-question penalty with four decimals
(ROUND_HALF_UP).

- A fraction `f` gives −(f × marks ÷ question_count). Examples: `1/4` at 1.25
  marks gives `-0.3125`; `1/4` at 25 marks ÷ 30 questions gives `-0.2083`;
  `1/3` at 2 marks gives `-0.6667`.
- An absolute value `0.50` gives `-0.5000`.
- No penalty gives `0`.

The original object is kept in `metadata.negative_marking_source`.

Some sections mix questions of different marks. Set
`marks_per_question_varies: true` on such a section. Its `negative_marking` is
then stored as NULL (never averaged), the source fraction is kept, and the
section gets `metadata.marks_per_question_varies = true`. The linter rejects
this flag together with an absolute penalty, because an absolute penalty is
already per question.

## Packs

| Exam | Phase | Sections | Penalty / question |
|---|---|---|---|
| SSC CGL 2026 | tier-i | 4 × (25 q, 50 marks, 15 min) | -0.5000 |
| SSC CGL 2026 | tier-ii | P-I S-I 60/180/60, S-II 70/210/60, S-III CKT 20/60/15; P-III GS(F&E) 100/200/120 | -1.0000 (Paper-I), -0.5000 (III) |
| PFRDA 2026 | phase-i | Paper 1: English 20/25, QA 20/25, Reasoning 30/25, GA 20/25; Paper 2 (General) 50/100/40 | -0.3125, -0.3125, -0.2083, -0.3125; -0.5000 |
| PFRDA 2026 | phase-ii | Paper 1 English descriptive 3/100/60; Paper 2 (General) 50/100/40 | -; -0.5000 |
| IFSCA 2025 | phase-i | Paper 1: GA (fin.), English, QA, Reasoning 25/25 each; Paper 2 (General) 50/100/60 | -0.2500; -0.5000 |
| IFSCA 2025 | phase-ii | Paper 1 English descriptive -/100/60; Paper 2 (General) 50/100/60 | -; -0.5000 |
| NABARD 2025 | phase-i | 8 tests, 200 q / 200 marks / 120 min composite | -0.2500 |
| NABARD 2025 | phase-ii | Paper I English descriptive 3/100/90; Paper II objective 30/50/30 (marks vary); Paper II descriptive -/50/90 | -; NULL (source 1/4 kept); - |
| UPSC CSE 2026 | mains | Paper-B English 300; Essay 250; GS-I…GS-IV 250 each, each paper its own subject | - (descriptive) |

SSC Tier-II Paper-II (Statistics) is left out of the pack by operator decision:
no Statistics subject exists. The phase therefore carries no `total_questions`
or `total_marks`.

## BLOCKED-SOURCE

| Exam | Phase | Why | Document needed |
|---|---|---|---|
| UPSC CSE 2026 | prelims | The notification gives 200 marks and 2 hours per paper but no question counts, so the "one-third" penalty cannot be normalised per question | Prelims question paper / e-admit card instructions with the number of questions per paper |
| RBI Grade B 2026 | phase-i, phase-ii | No negative-marking rule, and no per-test question counts or marks for Phase I | RBI Information Handout for the 2026 Grade B examination |
| SEBI Grade A 2025 | phase-i, phase-ii | No question counts, so the 1/4 penalty cannot be normalised | SEBI Information Handout for the 2025 Grade A examination |

## Operator to confirm

These are values the notification fixes but whose mapping or scope it does not.

- **Phase slugs.** Confirmed in earlier packs: UPSC `prelims`, `mains`, `personality-test`; SSC `tier-iii`. Assumed: SSC `tier-i` and `tier-ii`; PFRDA, IFSCA and NABARD `phase-i` and `phase-ii`. Stage refuses an unknown slug.
- **Subject ids:**
  - UPSC mains has one subject per paper:
    - Essay `cb2e0c7a…`
    - GS-I `eb068a46…`
    - GS-II `da0d2e05…`
    - GS-III `7375df42…`
    - GS-IV `dad98c7b…`
    - The old shared General Studies subject `09db7afb…` is not used.
  - `cf18392b…` (general-knowledge) is General Awareness in SSC (confirmed for Tier-I), NABARD and PFRDA.
  - `0f2ac69b…` (Computer Knowledge, migration 275) is the SSC CKT (inferred).
- **Stream-specific papers.** Paper 2 of PFRDA and IFSCA is modelled as the General Stream only. The specialist streams and the NABARD Specialist mains differ and are not in these packs.
- **Topics without a subject.** PFRDA Paper 2 lists AI, Media and Marketing topics that have no subject; they are not mapped.
- **Mixed-mark papers.** NABARD Phase II Paper II objective mixes 1-mark and 2-mark questions. It carries `marks_per_question_varies: true`, so its stored penalty is NULL with the ¼ source kept. MOCK-FIX-1 must read the per-question marks to apply ¼ of each.
- **Live labels before the first commit.** If a live section the pack does not list is referenced (coverage, PYQs, mock bank), `status` shows it under `blocking`. Add `replaces_section_label: "<live label>"` to the pack section that supersedes it.
- **Excluded from the packs.** UPSC Paper-A (Indian language: no subject) and the Optional papers (elective sections, never touched). SSC Section-IV DEST (a skill test, not questions).
