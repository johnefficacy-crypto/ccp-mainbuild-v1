# Topic notes: authoring guide (NOTES-GEN)

Read this fully before writing a note. Notes are learner-facing revision content for aspirants of SEBI Grade A, PFRDA Grade A, IFSCA Grade A, RBI Grade B and NABARD Grade A. Every note is reviewed by a human before it goes live; your job is to make that review fast by being exact, sourced and consistent.

## 1. What a note is

- One note per catalogue unit (`notes_catalogue.csv` row). The unit is a microtopic, or a topic with no microtopics. Never invent a unit; never merge two.
- Schema `ccp.topic_note/v1` (`app/backend/app/content/schemas/topic_note.v1.json`). The validator (`scripts/validate_topic_note.py`) is the gate: 0 errors and 0 warnings before you commit.
- Length **700–1,100 words** of body text (validator warns below 700 and above 4,000). Aim for 750–950. Longer is not better; a note is for revision, not a textbook.
- Voice: plain, direct, present tense, British spelling, no filler ("it is important to note"). Numbers, dates, section numbers and names are the content; write them exactly.
- Audience already knows the basics of finance and law. Do not define "bank" or "company". Do define every term specific to the unit.

## 2. Build it with `notes_lib.py`

Write one Python script per subject, `workbench/drafts/notes/<subject-slug>/build.py`, modelled on `exemplars/`. Use the helpers; do not hand-write JSON.

```python
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'workbench' / 'notes-gen'))
from notes_lib import *
notes = []
notes.append(note(card_code, title, microtopic_id, one_line, source_refs, remember, sections))
print(finalize(notes, pathlib.Path(__file__).parent / 'notes', today='2026-12-13'))
```

`note()` pulls `subject`, `topic_ref` (names and ids) and `exams` from the catalogue. It refuses ids listed in `done.csv`. `units('<subject-slug>')` lists the rows you must cover, in catalogue order.

## 3. Fields

| Field | Rule |
|---|---|
| `card_code` | `<prefix>-<act-or-topic>-<slug>`; prefixes: `fsa` financial-sector-acts, `fin` finance, `eco` economics, `mgt` management, `ca` companies-act, `acc` commerce-accountancy, `cost` costing, `esi` economic-social-issues, `ard` agriculture-rural-development, `pen` pension-sector, `ins` insurance, `gift` ifsca-gift-city, `fa` financial-awareness, `gk` general-knowledge, `ck` computer-knowledge. Lowercase, hyphens, ≤ 60 chars, unique in the repo. |
| `title` | Sentence case, ≤ 80 chars, names the Act or topic and the point: "DICGC Act: premium payable by insured banks". |
| `one_line` | ≤ 35 words. The one sentence a learner should keep. Contains the headline number or rule. |
| `source_refs` | 1–4 strings: the Act and sections, the RBI/SEBI circular or master direction, the official FAQ or report. Name primary sources, not coaching sites. |
| `remember` | 6–7 prompt/answer pairs. Prompt ≤ 25 words, answer ≤ 40 words. Each is one testable fact (a number, a section, a date, a who-does-what). Keys: lowercase, start with a letter, `^[a-z][a-z0-9-]{1,63}$`. Each has `section_key` pointing to the section it comes from. |
| `sections` | 4–7 sections; see §4. Keys follow the same regex; keep them short and stable (`licence`, `slr`, `how-asked`). Keys are immutable once a note is verified; later edits rename via `replaces`. |
| `provenance` | Always `ai_drafted_reviewed` (set by `note()`). Never `ai_drafted`, never `authored`. |
| `exams` | From the catalogue (set by `note()`). Never a blanket list. |
| `est_minutes` | Injected by `finalize()`. Do not set it yourself. |

## 4. Section pattern

Use this order unless the unit clearly needs another. Every note ends with `how-asked`.

1. **Context** (1 short section): why the rule exists or where it sits in the Act. One paragraph, maybe a small table of section numbers.
2. **Core content** (2–4 sections): the rules, numbers, parties, timelines. Prefer `table`, `bullets` with labels, and `key_terms` over long paragraphs. Bold the exact figures and section numbers in paragraph text.
3. **One `worked_example`** where there is anything to compute or apply (a limit, a timeline, a ratio, a penalty). Steps are short; the answer is one line.
4. **One `confusion_pair`** per note: the two things learners mix up (two sections, two Acts, two ratios). Definitions ≤ 25 words, difference ≤ 20 words, plus `test` (how to tell) and `common_error`.
5. **`faq`** (optional, 1–2 items) for a real doubt a learner would have.
6. **`how-asked`**: a `mcq_angles` block with 5 angles, each one line: the fact and the typical distractors.

Block types available: `paragraph`, `bullets`, `key_terms`, `table`, `formula` (LaTeX, for finance/accounts/costing/economics), `worked_example`, `mcq_angles`, `confusion_pair`, `figures`, `faq`. Markdown bold is allowed in `text` fields; nothing else.

## 5. Dated facts and figures

Anything that can change (a rate, a limit, a list, a name of an office-holder, a count) goes in a `figures` block, not only in prose:

```python
FIG(fig("di-cover", "Deposit insurance cover per depositor per bank", "₹5 lakh, principal and interest", as_of="2020-02-04", stale_by="2027-06-30", inst="DICGC", url=...))
```

- `as_of`: the date the value took effect or was published. `stale_by`: when it must be re-checked (next policy meeting, next annual list, or at most 12 months out). `institution`: who publishes it. `source_url` when you have one.
- You may not have web access. If a figure could have changed after your knowledge cutoff, still write the value you know, set `stale_by` within **6 months**, and list it in `REVIEW.md` under "Facts to verify" with the source the reviewer should check.
- Known standing flags: the **Securities Markets Code, 2025** (introduced 18 Dec 2025, Standing Committee report 23 Jul 2026, not enacted as of Dec 2026) would replace the SEBI Act, SCRA and Depositories Act. Every note on those three Acts carries the `pending-code` section used in `exemplars/` (copy it verbatim, keep figure key `smc-status`, `stale_by` 2027-03-31). DICGC premium is risk-based from 1 Apr 2026. RBI repo 6.00% / SDF 5.75% / MSF and Bank Rate 6.25% / CRR 3% / SLR 18% as of the Dec 2026 policy (next MPC 3–5 Feb 2027).

## 6. Overlap and cross-reference

Several microtopics overlap across subjects (e.g. finance "BR Act licensing, s.35A" and FSA "BR Act licensing and SLR"). Check `done.csv` and the catalogue for neighbours before writing. The second note takes a different angle (law text vs. practice, or a different sub-set of sections) and says in one sentence that the other note covers the rest ("See the finance note on Section 35A for …"). Never paste the same section twice.

## 7. Facts

- Write only what you can source to the Act, a regulator's circular or official FAQ, or a standard reference. If unsure of a number, do not guess: leave it out and list the gap in `REVIEW.md`.
- Section numbers must match the Act as amended. Say "as amended by the … Act, 2021" where a 2020+ amendment changed the rule, and give the old value in one clause so learners recognise outdated coaching material.
- No case law beyond the one or two landmark cases a learner needs. No opinion.

## 8. Deliverables per subject

```
workbench/drafts/notes/<subject-slug>/
  build.py          # the script
  notes/*.json      # validator-clean output, est_minutes injected
  preview.html      # python workbench/notes-gen/render.py notes "<Subject> notes" preview.html
  REVIEW.md         # table: card_code | microtopic | words | minutes; then "Facts to verify" (fact, where to check); "Overlaps" (note, neighbour, angle taken); "Not written" (units left, reason)
```

Commit all four. The PR is a draft and is never merged by you.
