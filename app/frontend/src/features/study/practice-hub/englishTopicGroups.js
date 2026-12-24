/**
 * English topic groups (ENG-HUB-1, E2/E3). The successor to the retired
 * english-drills/drillModules.js. It is the ONE versioned mapping from English
 * microtopic ids to the groups the English tab shows; components never name a
 * topic id themselves.
 *
 * Presentation only. It never decides what can be practised: the PRACTICE-1
 * readiness read (GET /api/study/subjects/:id/practice/topics) does that, and
 * the server re-checks every id at launch. A practicable English topic that no
 * group lists falls into MORE_ENGLISH, so nothing practicable is ever hidden.
 *
 * Source of the ids: the English Language subject
 * (55555555-5555-5555-5555-555555555552). All 72 catalogue ids that drillModules.js
 * accounted for are accounted for here: 48 in a group, 24 in DROPPED_TOPICS
 * with the reason. A test asserts the total and that no id is listed twice.
 *
 * ALIAS_SETS: topic ids that show, launch and roll up mastery as ONE row. The
 * reviewed tags stay where they are; only the display joins them.
 *
 * The backend Daily mix reads the Reading group's ids from
 * app/backend/app/study_os/english_daily_mix.py; a pytest keeps the two equal.
 */
export const ENGLISH_TOPIC_GROUPS_VERSION = 1;

export const MORE_ENGLISH = Object.freeze({ id: "more", name: "More English" });

/** Parajumbles: RBI "Logical Order" and the drills' "Sentence rearrangement". */
export const PARAJUMBLE_ALIAS = Object.freeze({
  id: "alias-parajumbles",
  name: "Parajumbles · sentence order",
  topicIds: Object.freeze([
    "8d10db27-adf4-21de-1e30-ac69023ab650", // Sentence rearrangement
    "b2b889f0-5310-23a4-a50c-daa504f0afe7", // Logical Order (Paragraph Writing)
  ]),
});

export const ALIAS_SETS = Object.freeze([PARAJUMBLE_ALIAS]);

export const GROUPS = Object.freeze([
  {
    id: "error-improvement",
    name: "Error & improvement",
    topicIds: [
      "10b21db7-8b86-4fa9-a1f6-8cd7d21085da", // Segment-marked errors
      "9cc0f630-ab4f-4a0a-b5b2-9212f18af346", // Correct sentence
      "57e9ec9c-c979-437a-b1e8-90580921f096", // Phrase replacement
      "d5881d53-754a-4f95-a6a2-38d2bbd55162", // No improvement
    ],
  },
  {
    id: "cloze-completion",
    name: "Cloze & completion",
    topicIds: [
      "c91ecdcc-7fc9-4d23-b3b7-9122ce81cf9a", // Passage cloze
      "4b44f9f1-8d13-4977-be4b-aa5108b10ead", // Single-blank cloze
      "de6aaf4c-db6e-4c5c-b2bd-fc3d1880cc21", // Connector cloze
      "fd797be4-4857-4885-a456-52d9ce38df94", // Connector completion
      "53bf9a36-47c0-4473-b677-29a66d1a7bdb", // Double blank
      "d9727773-6fbe-6454-fc17-fcca3d466594", // Missing part
      "cbb196b4-3325-4af1-80f9-a4280d592e9f", // Contextual word
      "0b53297b-0109-4334-b1ee-e56a18137969", // Word pair
      "613e6076-97c1-4a2b-b932-8831642cf075", // Prepositions & phrasals
    ],
  },
  {
    id: "parajumbles",
    name: "Parajumbles",
    topicIds: [...PARAJUMBLE_ALIAS.topicIds],
  },
  {
    id: "reading",
    name: "Reading",
    topicIds: [
      "342ec4bb-5625-4398-9b44-2963d65062a4", // Explicit detail
      "420312ba-2e38-4e16-a836-7e6764a05535", // Inference
      "baf763bb-6d36-4a25-b1ba-6419e3b26852", // Main idea
      "ebdd3a2a-f038-4775-9684-647b6cbbdcbb", // Tone & purpose
      "abf57bec-5615-4320-a666-ff980779a0c2", // Argument
      "dbed7599-7bab-45e3-ab53-cb8cbb8a1c55", // Vocabulary in context
      "bf06f202-6d47-497c-a4e2-5f7f377d0fbb", // Passage synonyms & antonyms
      "70b4fc2f-cf07-d8ef-fb7e-3025342ba94d", // Comprehension (general)
    ],
  },
  {
    id: "vocabulary",
    name: "Vocabulary",
    topicIds: [
      "bb17b54f-b233-4c9d-9bad-4526b5ce2f87", // Synonyms
      "b56cb48c-f85b-4158-8e71-f954f48a8c10", // Antonyms
      "f4ab61e2-cadf-4686-a1c5-50554463f230", // Idioms
      "e6f14cb6-df7f-4e3a-9aa4-5efbf45b7946", // One-word substitution
      "22591465-673a-c375-3460-2702125f6fc3", // Spelling
      "37a65bc7-1c55-43e7-b59a-c25f3bc3232f", // Phrasal verbs
      "d24db813-295b-cb39-e6b3-327409910c6f", // Word choice
    ],
  },
  {
    id: "grammar-usage",
    name: "Grammar & usage",
    topicIds: [
      "7c71b869-e50a-4ebd-aea1-fe291dbee5ed", // Subject–verb agreement
      "f146f9b5-b13d-47c0-8aca-c80a6566b4fe", // Tense & sequence
      "ee103c0c-a9fa-4ae8-98dd-78cdc4378732", // Pronoun reference
      "f9c12eec-a497-4d10-b219-2da6b28a92f7", // Prepositions & articles
      "90dc72e9-64e2-4107-8ffc-5f4c3d609cbe", // Quantifiers
      "e5efcb86-127f-460d-83fb-9faa38ee400c", // Parallelism
      "3ab068c5-397c-4189-913f-0d26569b3899", // Word order & modifiers
      "e6e0700f-0130-49e0-961d-89cbe5eab3f8", // Redundancy & wordiness
      "0df7dc1f-8059-4012-a9a4-59b8bc8b7181", // Confused word pairs
      "5bc8efce-f987-86cc-afc9-1d5fc5d03881", // Word usage
      "c18d927f-2eab-49db-b302-a017cf1f2193", // Word interchange
      "eeed4b11-c9a3-4c0d-9f08-e31d6d8bcdac", // Formal register
    ],
  },
  {
    id: "sentence-construction",
    name: "Sentence construction",
    topicIds: [
      "925bca25-49af-bb3b-0e2b-707ca2e0b9fa", // Active → passive
      "a628b8f9-5d2f-8502-5517-cc2b1cf0916a", // Direct → indirect
      "386a7e56-8043-74cf-4bfb-43aa9a845c9c", // Transformation
      "4d511b04-901c-8fb4-06a9-a1efe500e4f6", // Simple sentences
      "5f033e03-98a8-9e1e-f503-3d837e169983", // Compound sentences
      "5194a509-d374-28d7-24f8-7a49f7a308b8", // Complex sentences
    ],
  },
]);

/**
 * Catalogue ids that are in no group, and why. Writing-assessment leaves are
 * judged in the learner's own prose (Sentence practice serves them); the
 * communication leaves are business-communication theory, not verbal ability.
 * If one of them ever becomes practicable it shows under MORE_ENGLISH.
 */
export const DROPPED_TOPICS = Object.freeze([
  { id: "f911f68b-418c-d7bb-37e3-00499792e022", label: "Cohesion", reason: "writing assessment" },
  { id: "5db857e5-5b9d-2f80-0046-1978c199ed85", label: "Prepositions", reason: "writing assessment" },
  { id: "b790ab2c-17e8-9025-f313-2c44d24dac8d", label: "Articles", reason: "writing assessment" },
  { id: "aa680736-24d9-abb2-d7f2-ad3bcb2acb77", label: "Tense", reason: "writing assessment" },
  { id: "b9facc82-38d7-f725-7c97-8b5894c157f0", label: "Subject-Verb Agreement", reason: "writing assessment" },
  { id: "c6beb287-3fef-397f-e204-57f8e4053328", label: "Pronoun Reference", reason: "writing assessment" },
  { id: "aca53761-13fc-65c9-bd3c-9f324e9a589f", label: "Modifiers", reason: "writing assessment" },
  { id: "84fae1ba-f1d4-98da-1c09-45c51ceb2e22", label: "Redundancy", reason: "writing assessment" },
  { id: "1ea65bf4-15e7-e99a-3687-b3e324f4b5b9", label: "Collocations", reason: "writing assessment" },
  { id: "640b124b-d77a-5052-7d60-c5263b23bbd8", label: "Formal Vocabulary", reason: "writing assessment" },
  { id: "c777f14a-2058-a3ec-1208-bb4b36e2a19a", label: "Punctuation", reason: "writing assessment" },
  { id: "1ecdc0ab-2bc0-7ea9-2d55-064bd36f0cdc", label: "Sentence Structure", reason: "writing assessment" },
  { id: "b2d49393-0e86-3521-fc2d-c5ec26e286e9", label: "Conclusion", reason: "writing assessment" },
  { id: "0e4fdd22-0bfe-ee0a-c0bc-d74b9518afeb", label: "Content Relevance", reason: "writing assessment" },
  { id: "63d9ed95-155f-b31b-acd8-3bb63b0bbb76", label: "Essay Writing", reason: "writing assessment" },
  { id: "8a436650-6e75-79db-904f-e60bd0f7abaf", label: "Format Rules", reason: "writing assessment" },
  { id: "eb5019d6-aa0e-23f3-dabd-d507596cf97a", label: "Letter and Report Writing", reason: "writing assessment" },
  { id: "47d00077-5f85-ba3b-fc49-cf7405914aa2", label: "Précis Writing", reason: "writing assessment" },
  { id: "42954cdb-5339-b7b2-9424-c0569960244b", label: "Topic Sentence", reason: "writing assessment" },
  { id: "50e8c0d4-60b5-7d43-4c12-33a386b0bbe5", label: "Word Limit", reason: "writing assessment" },
  { id: "3f2a57b9-ea87-4d0e-9296-6651b115c149", label: "Written answers to a passage", reason: "descriptive, not MCQ" },
  { id: "fa2ead71-59b9-4417-b71f-1f623d2c02c9", label: "Barriers to communication", reason: "business communication" },
  { id: "3a0004f6-d89a-4f5f-b858-0dca53d6f277", label: "Communication register by relationship", reason: "business communication" },
  { id: "2416c0e0-a68f-45a9-9d66-9b8910ac3e9e", label: "Tools of communication", reason: "business communication" },
]);

const GROUP_OF = new Map(GROUPS.flatMap((g) => g.topicIds.map((id) => [id, g.id])));
const ALIAS_OF = new Map(ALIAS_SETS.flatMap((a) => a.topicIds.map((id) => [id, a])));

function nameIndex(tree) {
  const names = new Map();
  for (const node of tree || []) {
    if (node?.topic_id) names.set(node.topic_id, node.name);
    for (const kid of node?.children || []) if (kid?.topic_id) names.set(kid.topic_id, kid.name);
  }
  return names;
}

/**
 * Mastery of a merged row: the average of its members' masteries, ignoring
 * members with none. The same roll-up the subjects read uses for a subject's
 * progress (study_os/subjects.py, the average mastery of its topics).
 */
export function combinedMastery(values) {
  const have = (values || []).filter((v) => typeof v === "number" && Number.isFinite(v));
  return have.length ? Math.round(have.reduce((a, b) => a + b, 0) / have.length) : null;
}

/**
 * The grouped English tree.
 *
 * `tree` is the subject's topic tree (GET /api/study/subjects/:id/topics),
 * used only for names. `ready` is the PRACTICE-1 readiness read. Only
 * practicable topics are listed; a group with none is left out.
 *
 * Returns groups in the locked order, then MORE_ENGLISH:
 *   [{ id, name, topicIds, bands, rows: [row] }]
 * where a row is { id, name, topicIds, bands, mastery, suggested, isAlias }.
 * A plain row has one topic id and id === that topic id.
 */
export function groupEnglishTree(tree, ready) {
  const names = nameIndex(tree);
  const info = new Map(((ready && ready.topics) || []).map((t) => [t.topic_id, t]));
  const suggested = new Set((ready && ready.suggested) || []);
  const practicable = ((ready && ready.topics) || []).filter((t) => t.practicable).map((t) => t.topic_id);

  const buckets = new Map([...GROUPS.map((g) => [g.id, []]), [MORE_ENGLISH.id, []]]);
  const aliasRows = new Map();

  for (const id of practicable) {
    const alias = ALIAS_OF.get(id);
    const groupId = GROUP_OF.get(id) || MORE_ENGLISH.id;
    if (alias) {
      let row = aliasRows.get(alias.id);
      if (!row) {
        row = { id: alias.id, name: alias.name, topicIds: [], isAlias: true };
        aliasRows.set(alias.id, row);
        buckets.get(groupId).push(row);
      }
      row.topicIds.push(id);
      continue;
    }
    buckets.get(groupId).push({ id, name: names.get(id) || null, topicIds: [id], isAlias: false });
  }

  const bandOrder = ["foundation", "officer", "stretch"];
  const bandsOf = (ids) => {
    const have = new Set(ids.flatMap((t) => info.get(t)?.bands || []));
    return bandOrder.filter((b) => have.has(b));
  };
  const finish = (row) => ({
    ...row,
    bands: bandsOf(row.topicIds),
    mastery: combinedMastery(row.topicIds.map((t) => info.get(t)?.mastery)),
    suggested: row.topicIds.some((t) => suggested.has(t)),
  });

  const out = [];
  for (const g of [...GROUPS, MORE_ENGLISH]) {
    const rows = buckets
      .get(g.id)
      .filter((r) => r.name)
      .map(finish);
    if (!rows.length) continue;
    const topicIds = rows.flatMap((r) => r.topicIds);
    out.push({ id: g.id, name: g.name, topicIds, bands: bandsOf(topicIds), rows });
  }
  return out;
}

/** Every catalogue id this module accounts for (grouped or dropped). */
export function accountedTopicIds() {
  return [...GROUPS.flatMap((g) => g.topicIds), ...DROPPED_TOPICS.map((t) => t.id)];
}
