# Held pattern packs

Packs here lint against the same format but are **not staged**. The linter tests and the
PATTERN-DATA-5 runbook enumerate `workbench/pattern/packs/` only. Move a pack back there once
its hold lifts.

| Pack | Held by | Lifts when |
|---|---|---|
| `national-ssc-junior-engineer-je/2026-paper-i.json`, `2026-paper-ii.json` | COV-WAVES-1 D2 (2026-12-14): the Civil, Electrical and Mechanical branches are three plain sections, so a full mock would serve all three together | PACK-SEL-1 lands (section `selection_kind` = elective / qualifying); re-author the branch sections as electives. JE coverage loads after |

Lint a held pack with:

    cd app/backend && python3 -m app.exam_intelligence.pattern_packs.lint ../../workbench/pattern/held/<slug>/<file>.json --repo-root ../..

Lifted: `national-ugc-net/2026-cbt.json` (D7) moved back to `workbench/pattern/packs/` in COV-WAVES-1-FIX1, once CAT-WAVES-1
defined `teaching-research-aptitude` from the official UGC Paper-I syllabus.
