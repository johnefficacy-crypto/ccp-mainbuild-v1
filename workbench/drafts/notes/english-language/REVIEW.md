# English Language rule cards (CNT-ENG-1): review sheet

Drafted 2026-12-17. **3 rule cards** (`ccp.topic_note/v1`), 27 rule sections, 4,229 words in total. Validator: `3 file(s), 0 error(s), 0 warning(s)`. Linked practice items: batch `QRE-ENG-RULES`, 108 items (54 foundation, 54 officer), each naming its rule in `source_note`. Provenance `ai_drafted_reviewed`; nothing here is live until a human loads, verifies and activates it.

Each section key is the rule id (`art-`, `qnt-`, `prp-`). Keys are stable: once a note is verified they never change, and a later edit renames through `replaces`. `rule_keys.csv` lists every rule with a one-line statement and the error signal, ready for the PYQ rule-key worksheet (CE1-c).

## Notes

| card_code | topic | microtopic | rules | items (F/O) | words | minutes |
|---|---|---|---|---|---|---|
| `eng-rule-articles` | Error Spotting | Preposition and article errors | 9 | 36 (18/18) | 1539 | 11 |
| `eng-rule-quantifiers` | Grammar | Quantifiers (few, little, much, many, some, any) | 8 | 32 (16/16) | 1284 | 9 |
| `eng-rule-prepositions` | Fill in the Blanks | Preposition and phrasal completion | 10 | 40 (20/20) | 1406 | 10 |

None of the three notes is attached to the EWP writing-criteria rows "Articles" or "Prepositions" (migration 205 map targets) (CE1-b).

## topic_ref and exams

- `eng-rule-articles` goes through `notes_lib.note()`: its `notes_catalogue.csv` row (`f9c12eec-…`) supplies the names, ids and `exams`.
- `eng-rule-quantifiers` and `eng-rule-prepositions` have no catalogue row. `build.py` builds the same fields with `topic_ref` by names only (topic and microtopic name). The loader resolves names in phase 2; the validator accepts a `topic_ref` without ids.
- **exams (CAT-ENG-3, CE3-d): the English-examining exams, the same list on all three.** `exams` is a display label.
  - Derived in `build.py` (`ENGLISH_EXAMS`) from repo sources: pattern packs under `workbench/pattern/packs/**` with an objective English Language section, plus the `authored_scope.EXAM_AGNOSTIC_SUBJECTS` entries that include `english-language`.
  - The list is cut to the `topic_note/v1` `exam_slug` enum so the notes still validate: `ifsca-grade-a`, `national-nabard-grade-a`, `national-ssc-combined-graduate-level-cgl`, `pfrda-grade-a`, `rbi-grade-b`, `sebi-grade-a`. The derived slugs outside the enum are listed in the CAT-ENG-3 PR body. Adding them needs a schema change, which is a separate decision.
  - It replaces the earlier fallback (`["ifsca-grade-a"]`, copied from the Articles catalogue row).

## Least-certain rules (check these first)

1. **`art-institutions`** (ENR-021–024): acronyms read as a word drop *the* (*NABARD*), while initialisms keep it (*the RBI*). This is standard grammar, but Indian official usage is inconsistent. ENR-023 keys *the NABARD* as the error.
2. **`art-zero-institution-purpose`** (ENR-033–036): the items follow British usage (*go to church*, *to hospital*), which Indian examinations follow. American usage and much Indian speech say *the hospital*, *the church*. ENR-036 keys *goes to church*.
3. **`prp-in-at-on-place`** (ENR-081–084): *on a bus* (not *in a bus*) and *in Lucknow* (not *at Lucknow*) are the exam convention. Both alternatives are common in Indian English. ENR-084 keys *on a bus*.

Also borderline: `qnt-less-fewer` ENR-059 keys *fewer than 200 farmers*. Some style guides accept *less than* with a number.

## Facts to verify

None: rule cards carry no dated figures. ENR-016 (the Brahmaputra enters India through Arunachal Pradesh) and the Kanchenjunga example (Sikkim–Nepal border) are geographic facts used in sentences. Both are durable.

## Overlaps

- **QRE-ENG-B** (`Preposition and article errors`, ENB-046–060) and **QRE-ENG-A** (`Preposition and phrasal completion`, ENA-196–210) already test some of the same rules: *an honest*, *a European*, *since five years*, *comprises of*, *reach at the summit*, *fond of*, *entered into an agreement*. The new items use new sentences. None repeats an existing stem, and the converter's fingerprint dedupe across all batches passes.
- The Articles note leaves *a few / the few* and *a little / the little* to the Quantifiers note, and says so in its `how-asked` section.
- CE2-b mapping for the EWP writing loop: error type `article` → `eng-rule-articles` and `eng-rule-quantifiers`; `preposition` → `eng-rule-prepositions`. Each section is one rule, so a writing error can point to a single key.

## Not written

- Rules outside the three notes (out of scope).
- Quantifiers has no exam scope and no drills mapping, so its items stay unreachable until those are added (a separate CAT-ENG-3 decision).
