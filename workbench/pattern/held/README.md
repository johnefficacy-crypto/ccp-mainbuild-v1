# Held pattern packs

Packs here lint against the same format but are **not staged**. The linter tests and the
PATTERN-DATA-5 runbook enumerate `workbench/pattern/packs/` only. Move a pack back there once
its hold lifts.

Nothing is held today.

Lint a held pack with:

    cd app/backend && python3 -m app.exam_intelligence.pattern_packs.lint ../../workbench/pattern/held/<slug>/<file>.json --repo-root ../..

Lifted:

- `national-ugc-net/2026-cbt.json` (D7) moved back to `workbench/pattern/packs/` in COV-WAVES-1-FIX1, once CAT-WAVES-1
  defined `teaching-research-aptitude` from the official UGC Paper-I syllabus.
- `national-ssc-junior-engineer-je/2026-paper-i.json`, `2026-paper-ii.json` (COV-WAVES-1 D2) moved back in PACK-SEL-1,
  with the Civil, Electrical and Mechanical sections as electives (`selection_kind: "elective"`,
  `elective_group: "branch"`). Runbook: `docs/runbooks/pack-sel-1.md`.
