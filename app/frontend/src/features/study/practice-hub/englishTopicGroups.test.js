import {
  ALIAS_SETS,
  DROPPED_TOPICS,
  GROUPS,
  MORE_ENGLISH,
  PARAJUMBLE_ALIAS,
  accountedTopicIds,
  combinedMastery,
  groupEnglishTree,
} from "./englishTopicGroups";

// Every id the retired drillModules.js listed: 48 mapped to a module and 24
// excluded. ENG-HUB-1 must map or deliberately drop each one.
const OLD_DRILL_IDS = [
  "8d10db27-adf4-21de-1e30-ac69023ab650", "b2b889f0-5310-23a4-a50c-daa504f0afe7",
  "10b21db7-8b86-4fa9-a1f6-8cd7d21085da", "9cc0f630-ab4f-4a0a-b5b2-9212f18af346",
  "57e9ec9c-c979-437a-b1e8-90580921f096", "d5881d53-754a-4f95-a6a2-38d2bbd55162",
  "c91ecdcc-7fc9-4d23-b3b7-9122ce81cf9a", "4b44f9f1-8d13-4977-be4b-aa5108b10ead",
  "de6aaf4c-db6e-4c5c-b2bd-fc3d1880cc21", "fd797be4-4857-4885-a456-52d9ce38df94",
  "53bf9a36-47c0-4473-b677-29a66d1a7bdb", "d9727773-6fbe-6454-fc17-fcca3d466594",
  "cbb196b4-3325-4af1-80f9-a4280d592e9f", "0b53297b-0109-4334-b1ee-e56a18137969",
  "613e6076-97c1-4a2b-b932-8831642cf075", "342ec4bb-5625-4398-9b44-2963d65062a4",
  "420312ba-2e38-4e16-a836-7e6764a05535", "baf763bb-6d36-4a25-b1ba-6419e3b26852",
  "ebdd3a2a-f038-4775-9684-647b6cbbdcbb", "abf57bec-5615-4320-a666-ff980779a0c2",
  "dbed7599-7bab-45e3-ab53-cb8cbb8a1c55", "bf06f202-6d47-497c-a4e2-5f7f377d0fbb",
  "70b4fc2f-cf07-d8ef-fb7e-3025342ba94d", "bb17b54f-b233-4c9d-9bad-4526b5ce2f87",
  "b56cb48c-f85b-4158-8e71-f954f48a8c10", "f4ab61e2-cadf-4686-a1c5-50554463f230",
  "e6f14cb6-df7f-4e3a-9aa4-5efbf45b7946", "22591465-673a-c375-3460-2702125f6fc3",
  "37a65bc7-1c55-43e7-b59a-c25f3bc3232f", "d24db813-295b-cb39-e6b3-327409910c6f",
  "7c71b869-e50a-4ebd-aea1-fe291dbee5ed", "f146f9b5-b13d-47c0-8aca-c80a6566b4fe",
  "ee103c0c-a9fa-4ae8-98dd-78cdc4378732", "f9c12eec-a497-4d10-b219-2da6b28a92f7",
  "90dc72e9-64e2-4107-8ffc-5f4c3d609cbe", "e5efcb86-127f-460d-83fb-9faa38ee400c",
  "3ab068c5-397c-4189-913f-0d26569b3899", "e6e0700f-0130-49e0-961d-89cbe5eab3f8",
  "0df7dc1f-8059-4012-a9a4-59b8bc8b7181", "5bc8efce-f987-86cc-afc9-1d5fc5d03881",
  "c18d927f-2eab-49db-b302-a017cf1f2193", "eeed4b11-c9a3-4c0d-9f08-e31d6d8bcdac",
  "925bca25-49af-bb3b-0e2b-707ca2e0b9fa", "a628b8f9-5d2f-8502-5517-cc2b1cf0916a",
  "386a7e56-8043-74cf-4bfb-43aa9a845c9c", "4d511b04-901c-8fb4-06a9-a1efe500e4f6",
  "5f033e03-98a8-9e1e-f503-3d837e169983", "5194a509-d374-28d7-24f8-7a49f7a308b8",
  "f911f68b-418c-d7bb-37e3-00499792e022", "5db857e5-5b9d-2f80-0046-1978c199ed85",
  "b790ab2c-17e8-9025-f313-2c44d24dac8d", "aa680736-24d9-abb2-d7f2-ad3bcb2acb77",
  "b9facc82-38d7-f725-7c97-8b5894c157f0", "c6beb287-3fef-397f-e204-57f8e4053328",
  "aca53761-13fc-65c9-bd3c-9f324e9a589f", "84fae1ba-f1d4-98da-1c09-45c51ceb2e22",
  "1ea65bf4-15e7-e99a-3687-b3e324f4b5b9", "640b124b-d77a-5052-7d60-c5263b23bbd8",
  "c777f14a-2058-a3ec-1208-bb4b36e2a19a", "1ecdc0ab-2bc0-7ea9-2d55-064bd36f0cdc",
  "b2d49393-0e86-3521-fc2d-c5ec26e286e9", "0e4fdd22-0bfe-ee0a-c0bc-d74b9518afeb",
  "63d9ed95-155f-b31b-acd8-3bb63b0bbb76", "8a436650-6e75-79db-904f-e60bd0f7abaf",
  "eb5019d6-aa0e-23f3-dabd-d507596cf97a", "47d00077-5f85-ba3b-fc49-cf7405914aa2",
  "42954cdb-5339-b7b2-9424-c0569960244b", "50e8c0d4-60b5-7d43-4c12-33a386b0bbe5",
  "3f2a57b9-ea87-4d0e-9296-6651b115c149", "fa2ead71-59b9-4417-b71f-1f623d2c02c9",
  "3a0004f6-d89a-4f5f-b858-0dca53d6f277", "2416c0e0-a68f-45a9-9d66-9b8910ac3e9e",
];

const PJ_SR = PARAJUMBLE_ALIAS.topicIds[0];
const PJ_LO = PARAJUMBLE_ALIAS.topicIds[1];
const SYN = "bb17b54f-b233-4c9d-9bad-4526b5ce2f87";
const ANT = "b56cb48c-f85b-4158-8e71-f954f48a8c10";
const INF = "420312ba-2e38-4e16-a836-7e6764a05535";
const SVA = "7c71b869-e50a-4ebd-aea1-fe291dbee5ed";
const UNMAPPED = "99999999-9999-9999-9999-999999999999";

test("every id from the old drill map is grouped or dropped, exactly once", () => {
  const accounted = accountedTopicIds();
  expect(accounted).toHaveLength(72);
  expect(new Set(accounted).size).toBe(72);
  expect(new Set(accounted)).toEqual(new Set(OLD_DRILL_IDS));
  expect(GROUPS.flatMap((g) => g.topicIds)).toHaveLength(48);
  expect(DROPPED_TOPICS).toHaveLength(24);
  DROPPED_TOPICS.forEach((t) => expect(t.reason).toBeTruthy());
});

test("groups come in the locked order, then More English", () => {
  expect(GROUPS.map((g) => g.name)).toEqual([
    "Error & improvement", "Cloze & completion", "Parajumbles", "Reading",
    "Vocabulary", "Grammar & usage", "Sentence construction",
  ]);
  expect(MORE_ENGLISH.name).toBe("More English");
});

test("the parajumble alias joins Sentence rearrangement and Logical Order", () => {
  expect(ALIAS_SETS).toEqual([PARAJUMBLE_ALIAS]);
  expect(PARAJUMBLE_ALIAS.name).toBe("Parajumbles · sentence order");
  expect(PARAJUMBLE_ALIAS.topicIds).toEqual([
    "8d10db27-adf4-21de-1e30-ac69023ab650", "b2b889f0-5310-23a4-a50c-daa504f0afe7",
  ]);
  expect(GROUPS.find((g) => g.id === "parajumbles").topicIds).toEqual([...PARAJUMBLE_ALIAS.topicIds]);
});

const TREE = [
  { topic_id: "p-pw", name: "Paragraph Writing", children: [{ topic_id: PJ_LO, name: "Logical Order" }] },
  {
    topic_id: "p-voc", name: "Vocabulary", children: [
      { topic_id: SYN, name: "Synonyms" }, { topic_id: ANT, name: "Antonyms" },
      { topic_id: PJ_SR, name: "Sentence rearrangement" },
    ],
  },
  { topic_id: INF, name: "Inference", children: [] },
  { topic_id: SVA, name: "Subject-verb agreement", children: [] },
  { topic_id: UNMAPPED, name: "Business letters", children: [] },
];

const READY = {
  topics: [
    { topic_id: PJ_LO, practicable: true, bands: ["officer"], mastery: 40 },
    { topic_id: PJ_SR, practicable: true, bands: ["foundation"], mastery: 61 },
    { topic_id: SYN, practicable: true, bands: [], mastery: 20 },
    { topic_id: ANT, practicable: false, bands: [], mastery: 90 },
    { topic_id: INF, practicable: true, bands: [], mastery: null },
    { topic_id: SVA, practicable: false, bands: [], mastery: null },
    { topic_id: UNMAPPED, practicable: true, bands: [], mastery: null },
    { topic_id: "p-voc", practicable: false, bands: [], mastery: null },
  ],
  suggested: [SYN, PJ_LO],
};

test("groupEnglishTree: practicable topics only, alias merged, unmapped under More English", () => {
  const groups = groupEnglishTree(TREE, READY);
  expect(groups.map((g) => g.name)).toEqual(["Parajumbles", "Reading", "Vocabulary", "More English"]);

  const pj = groups[0];
  expect(pj.rows).toHaveLength(1);
  const alias = pj.rows[0];
  expect(alias).toMatchObject({
    id: PARAJUMBLE_ALIAS.id, name: "Parajumbles · sentence order", isAlias: true, suggested: true,
    bands: ["foundation", "officer"],
  });
  expect([...alias.topicIds].sort()).toEqual([PJ_SR, PJ_LO].sort());
  // Combined mastery: the average of the members' masteries.
  expect(alias.mastery).toBe(51);

  const voc = groups[2];
  expect(voc.rows.map((r) => r.name)).toEqual(["Synonyms"]); // Antonyms is not practicable
  expect(voc.rows[0]).toMatchObject({ id: SYN, topicIds: [SYN], mastery: 20, suggested: true, isAlias: false });

  expect(groups[3].rows.map((r) => r.id)).toEqual([UNMAPPED]);
  // Group sets span exactly their rows' topics.
  expect(groups[1].topicIds).toEqual([INF]);
});

test("groupEnglishTree with nothing practicable is empty", () => {
  expect(groupEnglishTree(TREE, { topics: [], suggested: [] })).toEqual([]);
  expect(groupEnglishTree([], null)).toEqual([]);
});

test("combinedMastery ignores members with no mastery", () => {
  expect(combinedMastery([40, 61])).toBe(51);
  expect(combinedMastery([null, 30])).toBe(30);
  expect(combinedMastery([null, undefined])).toBeNull();
});
