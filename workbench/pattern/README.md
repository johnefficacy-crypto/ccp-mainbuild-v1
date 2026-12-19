# Exam pattern packs (PATTERN-DATA-1)

One JSON file per exam phase: `packs/<exam_slug>/<year>-<phase_slug>.json`, pack
format v1 (`app/backend/app/exam_intelligence/pattern_packs/models.py`). Every
value comes from the notification text the pack cites (`source.text_path`;
quotes are checked against `<year>.server.txt`, the backend's own extraction),
or, where the official text does not state it, from a recorded secondary source
(see [Evidence kinds](#evidence-kinds-pattern-data-3)). Nothing is filled from
memory or from other years.

## Evidence kinds (PATTERN-DATA-3)

Each `evidence` entry has a `kind`:

- `pdf` (the default, and every entry written before PATTERN-DATA-3): `page_start`
  / `page_end` and a `quote` that the evidence check finds in the server's own
  extraction of the cited PDF.
- `secondary_web`: `url` (https), `retrieved_on` (date), `publisher` and a verbatim
  `quote`, with no pages. The linter checks only the shape: an https URL, a
  non-empty quote, and the claimed value present in the quote. Nothing fetches
  the URL, so the value is **not machine-verified**.

Rules:

- **Official text always wins.** Use `secondary_web` only for a value the
  official document does not state in extractable text. One field may not carry
  both kinds (`evidence_kind_conflict`). When official text appears, replace the
  secondary entry with a `pdf` one.
- **Internal only, never shown to aspirants.** The URL, publisher and quote stay
  in the pack and the import report. No aspirant endpoint returns evidence or a
  source URL (tested in `tests/study_os/test_pattern_data_3_paper_time.py`).
- `stage` and `status` list secondary entries under **SECONDARY (not
  machine-verified)**. `review` refuses with 409 `secondary_unconfirmed` until you
  pass `-ConfirmSecondary` (API: `"confirm_secondary": true`), after reading each
  quote at its URL:

  ```powershell
  .\scripts\pattern_pack.ps1 review -ImportId <id> -Reason 'Checked' -ConfirmSecondary
  ```

Packs carrying secondary values: **UPSC CSE 2026 prelims**, question counts only
(GS Paper I 100, CSAT 80), from Vajiram & Ravi
(`https://vajiramandravi.com/upsc-exam/upsc-exam-pattern/`, retrieved
2026-12-08). The quotes are the page's table rows with cells joined by ` | `.
The table is headed "UPSC Prelims Exam Pattern 2027". It is used for 2026
because its marks and time per paper match the 2026 notification. Marks, time and penalty come from the 2026 notification (`pdf`).

## Number words

Quotes may state durations and counts in words. The linter accepts "one" …
"twenty", "thirty" … "ninety" by tens, "hundred", "two hundred", and "half an
hour". "Two hours" checks 120, "three hours" 180, "half an hour" 30.

PATTERN-DATA-4b adds two rules:

- **Absolute penalties in words.** The same words prove an absolute
  `negative_marking`, but only when "mark" or "marks" follows directly: "one mark"
  proves `1` (MTS 2025 Session-II). No other words were added.
- **Split decimals.** A digit, ".", whitespace, then a digit reads as one decimal:
  "0. 25" proves `0.25` (GD 2026, where pypdf splits the number). The rule applies
  to the claim in the quote and to the quote on the server-text page. Nothing else
  is joined.

Both rules only add matches. Every pack that linted before lints identically.

A time such as "2 hours and 15 minutes" (135) is still not read: only whole hours
and "half an hour" are. The SSC Tier-II Session-I time is therefore not in the
packs (see Known limitations).

## Paper-level time (PAPER-TIME-1)

Some notifications give one time for a paper of several sections ("Paper 1 – 60
Minutes"). A phase lists such papers once:

```json
"papers": [{"label": "Paper 1", "duration_mins": 60}],
"sections": [{"section_label": "Paper 1: English Language", "paper": "Paper 1", ...}]
```

The paper's `duration_mins` needs evidence (`phases.<i>.papers.<k>.duration_mins`).
Every `paper` must name a listed paper, and every listed paper must be used. At
commit the section's metadata gets `paper_label` and `paper_duration_mins`
(migration 333). These are part of the plan, so `plan_sha256` and drift
detection cover them. A section without a paper gets neither key, and an
update clears them.

Mock time (`mock_modes`) uses, per section: its own `duration_mins`, else its
paper's time shared in proportion to question counts, else the phase's. A full
mock counts each paper's time once. A short mock scales each section's share by
its short count and rounds up. A topic test uses the paper's per-question rate.
SEBI 2025 Phase I gives: full 60 + 40 = 100 min; short 4 + 4 + 4 + 4 + 11 = 27
min.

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
| SSC CGL 2026 | tier-ii | Paper-I Session-I (paper, no time): Mathematical Abilities 30/–/30, Reasoning and General Intelligence 30/–/30, English Language and Comprehension 45/–/40, General Awareness 25/–/20, Computer Knowledge Test 20/60/15 | -1.0000 |
| SSC CHSL 2026 | tier-i | English Language, General Intelligence, Quantitative Aptitude, General Awareness: 25 q, 50 marks, 15 min each; phase 60 min | -0.5000 |
| SSC CHSL 2026 | tier-ii | Session-I (paper, no time): Mathematical Abilities 30/–/30, Reasoning and General Intelligence 30/–/30, English Language and Comprehension 40/–/40, General Awareness 20/–/20, Computer Knowledge Test 15/45/15 | -1.0000 |
| SSC CPO 2026 | paper-i | General Intelligence and Reasoning, General Knowledge and General Awareness, Quantitative Aptitude, English Comprehension: 25 q, 25 marks, 15 min each; phase 60 min | -0.2500 |
| SSC CPO 2026 | paper-ii | General Intelligence and Reasoning, General Knowledge and General Awareness, Quantitative Aptitude: 20/40/20 each; English Comprehension 100/200/60 | -0.5000 |
| SSC GD 2026 | cbt | General Intelligence and Reasoning, General Knowledge and General Awareness, Elementary Mathematics, English/ Hindi (English subject only): 20/40 each; phase 80 q, 60 min | -0.2500 |
| SSC MTS 2025 | cbt | Session-I (45 min): Numerical and Mathematical Ability 20/60, Reasoning Ability and Problem Solving 20/60; Session-II (45 min): General Awareness 25/75, English Language and Comprehension 25/75 | 0 (Session-I), -1.0000 (Session-II) |
| PFRDA 2026 | phase-i | Paper 1 (60 min shared): English 20/25, QA 20/25, Reasoning 30/25, GA 20/25; Paper 2 (General) 50/100/40 | -0.3125, -0.3125, -0.2083, -0.3125; -0.5000 |
| PFRDA 2026 | phase-ii | Paper 1 English descriptive 3/100/60; Paper 2 (General) 50/100/40 | -; -0.5000 |
| IFSCA 2025 | phase-i | Paper 1 (60 min shared): GA (fin.), English, QA, Reasoning 25/25 each; Paper 2 (General) 50/100/60 | -0.2500; -0.5000 |
| IFSCA 2025 | phase-ii | Paper 1 English descriptive -/100/60; Paper 2 (General) 50/100/60 | -; -0.5000 |
| NABARD 2025 | phase-i | 8 tests, 200 q / 200 marks / 120 min composite | -0.2500 |
| NABARD 2025 | phase-ii | Paper I English descriptive 3/100/90; Paper II objective 30/50/30 (marks vary); Paper II descriptive -/50/90 | -; NULL (source 1/4 kept); - |
| SEBI 2025 | phase-i | Paper 1 (60 min shared): GA, English, QA, Reasoning 20/25 each; Paper 2 (General) 50/100/40 | -0.3125 each; -0.5000 |
| SEBI 2025 | phase-ii | Paper 1 English descriptive 3/100/60; Paper 2 (General) 100/100/90 | -; -0.2500 |
| UPSC CSE 2026 | prelims | General Studies Paper I 100/200/120; General Studies Paper II / CSAT 80/200/120 (question counts: secondary source) | -0.6667; -0.8333 |
| UPSC CSE 2026 | mains | Paper-B English 300; Essay 250; GS I…GS IV 250 each, each paper its own subject; 12 optional papers (PSIR, Public Administration, Sociology, Anthropology, History, Geography; Paper-1 and Paper-2) 250 each; 180 min each | - (descriptive) |

Live status:

- SSC CGL 2026 `2026-tier-i.json`: loaded live 2026-12-07 (import `42de50a9…`, reviewed).
- SSC CGL 2026 `2026-tier-ii.json` (reworked in PATTERN-DATA-4b), SSC CHSL 2026 `2026-tier-ii.json`, SSC CPO 2026 `2026-paper-ii.json`: not staged. The phases exist live (OPS-PHASE-1, 2026-12-12) but are not in the repo cycle CSVs: CGL tier-ii `c1f89102…` on cycle `0645349b…`, CHSL tier-ii `fe0f9c54…` on cycle `748d753e…`, CPO paper-ii `40a9fd92…` on cycle `859ab1f6…`. None has a live section, so every section is an insert.
- SSC MTS 2025 `2025-cbt.json`, SSC GD 2026 `2026-cbt.json` (PATTERN-DATA-4b): not staged. Neither exam has a live section.
- SSC CHSL 2026 `2026-tier-i.json`, SSC CPO 2026 `2026-paper-i.json` (PATTERN-DATA-4): not staged. Neither exam has a section in any cycle (census 2026-12-12), so every section is an insert and no `replaces_section_label` is needed.

Phase slugs are the live values (operator-confirmed 2026-12-07), so for PFRDA,
IFSCA and NABARD they differ from the file name: PFRDA
`pfrda-grade-a-phase-1-2025` / `pfrda-grade-a-phase-2-2025`, IFSCA
`ifsca-grade-a-phase-1-2025` / `ifsca-grade-a-phase-2-2025`, NABARD `phase-1` /
`phase-2`.

SEBI phases are `sebi-grade-a-phase-1-2025` / `sebi-grade-a-phase-2-2025`. Both
have no live sections yet, so every section is an insert.

UPSC mains section labels are the live labels byte for byte (`Essay`,
`General Studies I` … `General Studies IV (Ethics)`, `Optional: <subject>
Paper-<n>`), so each matches its live section on (phase, primary subject,
label) and updates in place; `Paper-B: English` is a new insert. Every paper
is 180 min: the notification says "Each paper will be of three hours
duration", checked through number words (PATTERN-DATA-3).

UPSC prelims sections are `General Studies Paper I` (subject `09db7afb…`) and
`General Studies Paper II / CSAT` (primary `ce8d97ee…`, plus `…551`, `…552`,
`…553`). The one-third penalty is normalised per question from 200 marks and
the secondary-source question counts.

SSC Tier-II Paper-II (Statistics) is left out of the pack by operator decision:
no Statistics subject exists. The phase therefore carries no `total_questions`
or `total_marks`. PATTERN-DATA-4 also leaves Paper-III out (see Known limitations).

## Known limitations (PATTERN-DATA-4)

Pack format v1 cannot express these. They are left out of the packs, never
approximated. Post-specific and qualifying flags are a later format ticket.

- **Qualifying-only status.** The format has no qualifying flag, so these sections are
  written as ordinary sections: CHSL Tier-I (qualifying for Tier-II only), MTS
  Session-I, and the Computer Knowledge Test of the CGL and CHSL Tier-II.
- **Post-specific papers.** CGL Tier-II Paper-II (Statistics, JSO / SI Gr-II only)
  and Paper-III (General Studies: Finance & Economics, AAO only) are not in any pack.
  No post-specific flag exists, and a full Tier-II mock must not include them.
- **Skill tests.** DEST, typing and skill tests (CGL / CHSL Tier-II Session-II) have no
  questions and are not in any pack. PET / PST / medical stages are not phases of
  these packs.
- **Per-subject marks of a combined section.** CGL and CHSL Tier-II give marks only
  per Section ("60*3 = 180", "70*3 = 210"), never per subject. The split
  subject sections therefore carry no `marks`. Only the CKT carries its own marks.
- **Session-I time.** "2 hours and 15 minutes" (135) is not a time the linter reads.
  So the Tier-II phase and its `Session-I` paper carry no time. Every section has
  its own time (30 + 30 + 40 + 20 + 15 = 135).

## BLOCKED (PATTERN-DATA-4)

None. The five packs PATTERN-DATA-4 blocked were written in PATTERN-DATA-4b. The
phases were added by OPS-PHASE-1, and the penalties became readable through the
Number-words rules.

## Sources (PATTERN-DATA-2)

Documents that are not notifications live under `sources/<exam>/<doc-stem>.*`,
never under `workbench/eligibility/sources` (that path holds notifications, and
`sebi-grade-a/2025` there is the notification). Produce them with
`scripts/elig_source.ps1 -Exam <exam> -Year <year> -Pdf <pdf> -Url <official url>
-OutDir workbench/pattern/sources/<exam> -Name <doc-stem>`. The PDFs themselves
are never committed.

| Doc stem | Official URL | Status |
|---|---|---|
| `sebi-grade-a-2025-phase1-handout` | https://www.sebi.gov.in/sebi_data/careerfiles/jan-2026/1767434070033.pdf | in `sources/sebi-grade-a`, cited by `sebi-grade-a/2025-phase-i.json` |
| `sebi-grade-a-2025-phase2-handout` | https://www.sebi.gov.in/sebi_data/careerfiles/feb-2026/1770879184074.pdf | in `sources/sebi-grade-a`, cited by `sebi-grade-a/2025-phase-ii.json` |
| `upsc-cse-2026-prelims-gs1-qp` | https://www.upsc.gov.in/uploads/2026/07/QP_CSP_2026_GENERAL_STUDIES_PAPER-I_25052026.pdf | scanned, not used. The prelims question counts are secondary-source (PATTERN-DATA-3); a text-layer copy would replace them |
| `upsc-cse-2026-prelims-csat-qp` | https://www.upsc.gov.in/uploads/2026/07/QP_CSP_2026_GENERAL_STUDIES_PAPER-II_25052026.pdf | scanned, not used (as above) |
| `rbi-grade-b-2025-phase1-handout` | https://website.rbi.org.in/documents/d/rbi/information-handout-for-grade-b-general-cadre-english | download refused, BLOCKED-SOURCE |
| `rbi-grade-b-2025-appendix2` | https://website.rbi.org.in/documents/d/rbi/appen09092025_ap2 | download refused, BLOCKED-SOURCE |

The handouts' `source.document_kind` is `notification`, the only kind pack v1
accepts; the manifest's `official_url` names the handout.

When the RBI sources land: the Phase II objective sections (Economic & Social
Issues, Finance & Management) carry `marks_per_question_varies: true`, so their
penalty is stored NULL and they are **not mock-ready**, by design.

## BLOCKED-SOURCE

| Exam | Phase | Why | Document needed |
|---|---|---|---|
| RBI Grade B 2026 | phase-i, phase-ii | No negative-marking rule, and no per-test question counts or marks for Phase I | RBI Information Handout for the 2026 Grade B examination |
| RBI Grade B 2025 | phase-i, phase-ii (PATTERN-DATA-2) | `website.rbi.org.in` refuses automated downloads ("Unauthorised Access") | The Phase I Information Handout and Appendix II PDFs, downloaded by an operator |

## Operator to confirm

These are values the notification fixes but whose mapping or scope it does not.

- **Phase slugs.** Confirmed: UPSC `prelims`, `mains`, `personality-test`; SSC `tier-i`, `tier-iii`; PFRDA, IFSCA and NABARD live slugs above (2026-12-07). SSC CGL / CHSL `tier-ii` and CPO `paper-ii` exist live since OPS-PHASE-1 (2026-12-12). MTS / GD use `cbt`. Stage refuses an unknown slug.
- **Subject ids:**
  - UPSC mains has one subject per paper:
    - Essay `cb2e0c7a…`
    - General Studies I `eb068a46…`
    - General Studies II `da0d2e05…`
    - General Studies III `7375df42…`
    - General Studies IV (Ethics) `dad98c7b…`
    - Optional papers: one subject per paper (PSIR, Public Administration, Sociology, Anthropology, History, Geography; Paper-1 and Paper-2 each).
    - The old shared General Studies subject `09db7afb…` is not used.
  - Confirmed (2026-12-07): `cf18392b…` General Knowledge (General Awareness in SSC, NABARD and PFRDA); `0f2ac69b…` Computer Knowledge (the SSC CKT); `05ab8348…` Financial Awareness.
- **Stream-specific papers.** Paper 2 of PFRDA and IFSCA is modelled as the General Stream only. The specialist streams and the NABARD Specialist mains differ and are not in these packs.
- **Topics without a subject.** PFRDA Paper 2 lists AI, Media and Marketing topics that have no subject; they are not mapped.
- **Mixed-mark papers.** NABARD Phase II Paper II objective mixes 1-mark and 2-mark questions. It carries `marks_per_question_varies: true`, so its stored penalty is NULL with the ¼ source kept. MOCK-FIX-1 must read the per-question marks to apply ¼ of each.
- **Live labels before the first commit.** If a live section the pack does not list is referenced (coverage, PYQs, mock bank), `status` shows it under `blocking`. Add `replaces_section_label: "<live label>"` to the pack section that supersedes it.
- **Excluded from the packs.** UPSC Paper-A (Indian language: no subject). SSC Section-IV DEST (a skill test, not questions).
