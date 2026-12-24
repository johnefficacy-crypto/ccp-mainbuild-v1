# Topic notes: authoring guide (NOTES-GEN)

Read this fully before writing a note. Notes are learner-facing revision content for aspirants of SEBI Grade A, PFRDA Grade A, IFSCA Grade A, RBI Grade B and NABARD Grade A, and (from December 2026) UPSC Civil Services General Studies. For any `upsc-cse-*` subject, §9 applies on top of §1–§8 and wins where they differ. Every note is reviewed by a human before it goes live; your job is to make that review fast by being exact, sourced and consistent.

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

Block types available: `paragraph`, `bullets`, `key_terms`, `table`, `formula` (LaTeX, for finance/accounts/costing/economics), `worked_example`, `mcq_angles`, `confusion_pair`, `figures`, `faq`, and `svg_figure` (UPSC Mains only, §9.8). `image` blocks are added by `prepare_media.py`, not written by hand (§9.8). Markdown bold is allowed in `text` fields; nothing else.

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

UPSC Mains folders also commit `visuals.csv` (§9.8; header only if there are no requests) and must pass `python workbench/notes-gen/check_mains.py workbench/drafts/notes/<folder>` with 0 errors.

## 9. UPSC Civil Services General Studies (subjects `upsc-cse-*`)

Five subjects: `upsc-cse-prelims-gs` (246 units), `upsc-cse-mains-gs1` (166), `-gs2` (84), `-gs3` (109), `-gs4` (67). `units('<subject-slug>', topics=[...])` returns only the topics your run owns.

**Audience and sources.** The reader is a UPSC aspirant who has read the NCERTs once. Do not explain what Parliament or a monsoon is; do give the exact article, year, committee, place or term. Sources to name in `source_refs`: the Constitution (articles), NCERT textbooks (class and title), the relevant Act or policy document, Economic Survey, Union Budget documents, NITI Aayog and ministry reports, ARC and Law Commission reports, named committee reports, Supreme Court judgments, UN and treaty texts. Not coaching sites.

**card_code prefixes.** `pre` prelims, `gs1`, `gs2`, `gs3`, `gs4`, then a short topic tag and the slug: `pre-pol-writs-and-constitutional-remedies`, `gs2-ir-india-and-neighbours`. Unique in the repo, ≤ 60 chars.

### 9.1 Prelims notes (`upsc-cse-prelims-gs`)

- Purpose: fast, exact recall for an objective paper. Tables of provisions, lists, locations, firsts, years, species, treaties. §4 pattern applies as written.
- `how-asked` carries five angles in UPSC styles: statement sets ("consider the following statements … how many are correct"), pair-matching, assertion–reason, chronological ordering, map/location. Say which statement is the usual trap and why.
- One `worked_example` that walks through eliminating options on a statement-type question for the unit.
- Where maps matter (rivers, straits, national parks, passes), give a table with State or neighbouring country and one locating fact.

### 9.2 Mains notes (`-gs1`, `-gs2`, `-gs3`): a revision sheet for answer writing

Every block must be something the aspirant can lift into an answer. No narration of NCERT basics. 700–1,000 words; no paragraph over 60 words. Exemplar: `exemplars/gs2-gov-citizens-charters.json`. `check_mains.py` enforces the floors below.

Fixed sections, with these exact keys, in this order:

| key | Title | Content | Floor |
|---|---|---|---|
| `core` | Core | Definition and the constitutional, legal or historical anchor: exact article, Act and year, or period. Labelled bullets, at most one short paragraph. | — |
| `dimensions` | Dimensions | A `table`: dimension, the point, one supporting fact. | 5 rows |
| `value-adds` | Value-adds for answers | A `table` of committees, judgments, reports, data, schemes, examples: item, year, what to use it for. | 8 rows |
| `issues` | Issues and challenges | Labelled `bullets`, keyword first, one line each. | 5 |
| `way-forward` | Measures and way forward | Labelled `bullets`: what has been done, then recommendations, the label naming the source (committee, court, policy). | 5 |
| `answer` | Answer skeleton | One `worked_example`: a likely 15-mark question with its directive; steps = intro, 3–4 body heads each with its fact, conclusion, and a last step on cutting it to 10 marks; `answer` = the one-sentence thesis. | 5 steps |
| `how-asked` | How it is asked | `mcq_angles`: five framings, each with directive word and what it really wants. | exactly 5 |

`remember`: 6–8 items. `one_line`: the thesis, at most 40 words. Name the matching Prelims note in one sentence where one exists (§9.5).

Variations (keys stay the same):

- **History:** `dimensions` is a chronology or a causes–course–consequences table; `value-adds` holds historians' views, sources, turning points.
- **Culture:** `dimensions` is a features table (period, patron, features, example site); add a `confusion_pair` for the two styles most often compared.
- **Geography:** `dimensions` may be a factors or regions table; mechanisms get a drawn figure and one line saying what to draw in the exam (§9.8).
- **Society:** each debate with both sides and who holds them; data from Census, NFHS, PLFS with year.
- **GS2 polity:** articles; up to five landmark judgments with year and the point decided (§7's limit is relaxed).
- **GS2 international relations:** `dimensions` is cooperation, friction, milestones with dates; India's stated position.
- **GS3:** every number in a `figures` block with `as_of` and `stale_by`; technology units give applications and concerns; security and disaster units give framework (law, agency, doctrine), threat pattern, gaps, reforms.

### 9.3 Ethics notes (`-gs4`)

- Define each term in one line, then show it in administration. Use `key_terms` for definitions and thinkers' positions.
- Theory units: thinker or concept, core idea, one real administrative illustration, one limitation.
- "Case studies:" units: the `worked_example` is a full case: a short fact pattern, then steps = stakeholders, ethical issues, options with merits and demerits, chosen course of action with the values it upholds. Add a reusable answer frame in a table.
- Quotations only where you are sure of wording and author; otherwise paraphrase and attribute.
- Few dated facts are needed; do not force a `figures` block where nothing can change.
- Floors (`check_mains.py`): 6–8 `remember` items; `how-asked` with five framings; one `worked_example` (theory units: an administrative dilemma resolved with the concept; case units: the case, at least four steps); theory units carry a `key_terms` block. 700–1,000 words.

### 9.4 "Recent developments:" and "in news" units

These units are current affairs by design. Write the standing background first (the institution, law or phenomenon), then the developments you can source, every one in a `figures` block with `stale_by` no later than six months from today. List each in `REVIEW.md` under "Facts to verify". If you cannot source at least three developments, write the background note, say so in "Facts to verify", and do not pad.

### 9.5 Overlap between the Prelims and Mains trees

The same theme appears in both trees (Fundamental Rights, drainage, monetary policy, Indo-Islamic architecture). They are separate units and each gets its own note: the Prelims note holds the provisions and facts; the Mains note holds the issues, debates and answer structure and repeats only the handful of facts an answer needs. Each names the other in one sentence. Do not copy text between them, or from the existing notes in other subjects (`economics`, `economic-social-issues`, `general-knowledge`, `agriculture-rural-development`).

### 9.6 Neutrality

Many units are politically contested (communalism, secularism, reservation, federalism, judicial overreach, internal security, foreign policy, honour killing, treating juveniles as adults). State what the Constitution, the statute, the court or the committee says; where there is a live debate, give the strongest version of each side with who holds it. No verdicts of your own, no partisan labels, no adjectives about parties, governments or leaders. Describe government schemes by what they provide and what official evaluations found.

### 9.7 Known catalogue defects (write as told; do not rename)

- `upsc-cse-mains-gs1`, Modern Indian History, id `5fbcda9e-…`: the unit name is cut off ("East India Company's administrative expansions (Regulating Act 1773"). Cover the Regulating Act 1773 through the Charter Acts to 1853.
- `upsc-cse-mains-gs2`, Union and State Executive…: two units named "Constitutional bodies" (`a2c93b38-…`) and "Constitutional Bodies" (`e957f7b7-…`). Write the first on the Election Commission, UPSC and State PSCs, and Finance Commission; the second on the CAG, Attorney General and Advocate General, the National Commissions for SCs, STs and Backward Classes, and the GST Council. Flag both in `REVIEW.md`.
- `upsc-cse-mains-gs3`, Internal Security: "Data protection, trafficking and the credit cycle" mixes three subjects; cover data protection and human/drug trafficking as security issues and treat the credit cycle in one short section. Flag it.

### 9.8 Visuals (decision 2026-12-24): small, and only in support

A note must read complete with every visual removed. A visual earns its place only if the aspirant would draw it in an answer or needs it to recognise a place or style.

- **Allowance:** 0–2 visuals per note, drawn and requested together; 3 for the two geography topics. None for GS4 except a decision frame in case units. Never the first block of a note; put it in the section it supports.
- **Drawn figures (`SVG(key, svg, alt, caption)`):** flowcharts, timelines, cross-sections, mechanism diagrams (plate boundaries, monsoon, jet streams, pressure belts, ocean currents, cyclone structure, El Niño), structure charts, labelled schematics (parts of a Nagara or Dravida temple, a stupa), small charts from official data. One `<svg viewBox="…">` element, at most 15,000 characters and 12 labels, two colours plus grey, no fixed width. Allowed tags: `svg g path line polyline polygon rect circle ellipse text tspan title desc defs marker`. No `style`, `href`, images or scripts. `caption` says what to notice; `alt` describes the figure.
- **Never draw the outline of India, a State or any international boundary.** Maps are built later on Survey of India boundary data. Request them.
- **Requests (`visual(card_code, section_key, kind, shows, source, caption)` then `write_visuals(folder)`):** for a `photo` (a temple, stupa, cave, fort, painting, sculpture, site) or a `map` (rivers, passes, soils, minerals, parks, hazard zones). `shows` names exactly what must be visible or marked; `source` names the official body to take it from (Archaeological Survey of India, Ministry of Culture, Indian Culture portal, National Museum, Survey of India, ISRO, IMD, NDMA, Forest Survey of India). You have no web access: do not fetch, embed or link images.
- **Fulfilled requests (`image` blocks, NOTES-IMG-1).** Agents do not write these. Once a reviewer has collected the files, they add `credits.csv` (`card_code,section_key,key,file,credit,source_url,licence,alt,caption,kind`) and the source files to the folder and run `python workbench/notes-gen/prepare_media.py <folder>`. It writes a thumbnail (≤ 480 px, ≤ 60 KB) and a full image (≤ 1,280 px, ≤ 300 KB) as WebP under `<folder>/media/` and puts an `image` block at the end of the named section; `render.py` shows it from that folder. `alt` describes the image, `caption` says what to notice, `credit` names the source body. An `image` block counts towards the allowance in place of its request. Files are uploaded to storage by an operator before the notes are loaded; never link to an external image.
- The note's text must not depend on a requested visual ("as the photo shows" is wrong): requests may arrive later or be dropped.
- No images of living people. No NCERT figures: cite the book, redraw the idea.

### 9.9 Sources for Mains notes

`source_refs` names official documents only, each precisely: the Constitution (articles) and Acts; NCERT (class, book, chapter); Economic Survey and Union Budget (year); PIB releases; ministry, NITI Aayog, Law Commission and ARC reports (number and year); Supreme Court judgments (case and year); RBI, Census, NFHS, PLFS, ISRO, IMD, NDMA, ASI, Survey of India; UN and treaty texts for international topics. No coaching sites, news blogs or Wikipedia. A fact you cannot tie to such a source goes in `REVIEW.md` under "Facts to verify", not in the note.

## 10. Wave 3 subjects (decision C11): banking, teaching aptitude, CTET

Four subjects: `banking` (30 units), `teaching-research-aptitude` (48), `child-development-pedagogy` (70), `environmental-studies` (9). `units('<subject-slug>')` lists them.

**Topic-level units.** Six units are topics with no microtopics (five in `environmental-studies`, "Comprehension" in `teaching-research-aptitude`). Their catalogue row has an empty `microtopic_id`. Pass `unit_id(row)` to `note()` for every unit; for these it is the topic id, and the note's `topic_ref` carries the topic only (C1). Record the same id in `done.csv`.

**card_code prefixes.** `bnk-`, `tra-`, `cdp-`, `evs-`, then a short topic tag and the slug: `bnk-dfi-nabfid`, `tra-res-research-ethics`, `cdp-ped-lang-remedial-teaching`, `evs-water`. Unique in the repo, ≤ 60 chars.

### 10.1 Banking (`banking`)

- Reader: an IBPS / SBI / RBI Assistant aspirant. Pitch below the regulatory notes: what an institution is, who owns and regulates it, what it does, the two or three numbers a question can turn on.
- Sources: RBI Act 1934 and Banking Regulation Act 1949 (sections), Payment and Settlement Systems Act 2007, RBI master directions and FAQs, NPCI product pages, the Acts setting up NABARD, SIDBI, EXIM Bank, NHB and NaBFID, RBI Annual Report and Report on Trend and Progress of Banking.
- **Overlap first (§6).** Before each unit, check `financial-sector-acts`, `financial-awareness`, `finance` and `economics` in `done.csv` (RBI functions, PSS Act, NBFC scale-based regulation, DFIs and digital payments are all partly covered there). Take the exam-awareness angle (what the institution is and does, recent changes, how it is asked) and name the neighbour in one sentence. Never restate a section-by-section law note.
- Dated figures (repo and other policy rates, UPI volumes, number of banks by type, NBFC layer thresholds) go in `figures` with `stale_by` ≤ 6 months and a line in `REVIEW.md` "Facts to verify".
- `how-asked`: banking-exam MCQ styles — direct fact, "which of the following is not", matching institution to function, abbreviation expansion.

### 10.2 Teaching and research aptitude (`teaching-research-aptitude`, UGC NET Paper 1)

- Follows the ten-unit UGC NET Paper 1 syllabus. Sources: UGC NET Paper 1 syllabus (NTA), NEP 2020, UGC regulations and schemes (named), the Environment (Protection) Act 1986 and NAPCC, SDG texts, standard research-methods references.
- Logical reasoning (Indian logic: pramanas, anumana, structure of arguments) gets full concept notes with Sanskrit terms in `key_terms`.
- **Mathematical aptitude, series and data interpretation units are concept notes only**: what is tested, the method in steps, one `worked_example`. No drill sets; practice lives in Interactive Practice (C8 spirit).
- `how-asked`: NTA styles — statement sets, assertion–reason, matching lists (List I / List II), arrange-in-sequence, and passage-based sets.
- Overlap: environment units may draw on `upsc-prelims-geo-env`, ICT units on `computer-knowledge`. Different angle, one-sentence cross-reference.

### 10.3 Child development and pedagogy (`child-development-pedagogy`, CTET Paper I and II)

- Follows the CTET syllabus wording. Sources: CTET information bulletin syllabus, NCF 2005 and NCF-SE 2023, NEP 2020, RTE Act 2009 (sections), RPwD Act 2016 (for inclusion), NCERT and CBSE CCE material, primary works of Piaget, Vygotsky, Kohlberg, Gardner (theory names, stages, key terms).
- Theory units: thinker, core idea, stages or constructs in a table, classroom implication, common misreading. `confusion_pair` blocks are expected (assimilation vs accommodation; assessment for vs of learning; ZPD vs scaffolding).
- Pedagogy-of-subject units (Language, Mathematics, EVS, Science, Social Studies): principle → what it looks like in a primary or upper-primary classroom → what CTET rewards (child-centred, constructivist option) and the distractor it uses.
- `how-asked`: CTET is scenario-led — "A teacher notices … what should she do?" Give the pattern of the right option and the trap.
- These notes are not visible to any learner until CTET's syllabus rows are placed (CTET 2026 (II) pack); write them anyway.

### 10.4 Environmental studies (`environmental-studies`, CTET Paper I EVS content)

- Six CTET themes (Family and Friends, Food, Shelter, Water, Travel, Things We Make and Do) at the level of NCERT EVS for classes III–V. Content knowledge a primary teacher needs, plus one line per section on how the theme is taught (link to the EVS pedagogy units in `child-development-pedagogy`).
- Five of the nine units are topic-level (one note per theme); keep each within 1,100 words by choosing the facts CTET actually asks.
