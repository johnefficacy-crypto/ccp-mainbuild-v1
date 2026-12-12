// MOCK-FIX-3 — locked timing blocks for generated mocks. A block is a paper, a
// section, or the whole phase; the server freezes the plan at start and owns
// every transition. `blocks[].section_indexes` maps a question (by its frozen
// section_index) to its block.
export function blockOfQuestion(blocks, question) {
  if (!question || !Array.isArray(blocks)) return null;
  const sec = Number(question.section_index || 0);
  const hit = blocks.find((b) => (b.section_indexes || []).map(Number).includes(sec));
  return hit ? Number(hit.block_index) : null;
}

/** "paper" / "section" / "part" — the noun for a block in copy. */
export function blockNoun(block) {
  if (!block) return "part";
  if (block.kind === "paper") return "paper";
  if (block.kind === "section") return "section";
  return "part";
}
