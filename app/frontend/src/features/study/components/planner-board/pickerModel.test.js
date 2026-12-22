import {
  applyFilters,
  filterCounts,
  groupItems,
  matchRank,
  rankItems,
  roadmapLabels,
  withLabels,
} from "./pickerModel";

const ITEMS = [
  { topic_id: "m1", topic: "Arithmetic", subject: "Quant", subject_id: "s1", comparable_priority: 70 },
  { topic_id: "a", topic: "Percentage", subject: "Quant", subject_id: "s1", parent_topic_id: "m1", parent_topic: "Arithmetic", comparable_priority: 90, is_high_yield: true },
  { topic_id: "b", topic: "Ratio", subject: "Quant", subject_id: "s1", parent_topic_id: "m1", parent_topic: "Arithmetic", comparable_priority: 40 },
  { topic_id: "c", topic: "Polity Basics", subject: "General Studies", subject_id: "s2", comparable_priority: 80 },
];

const ROADMAP = {
  subjects: [
    {
      macros: [
        {
          topic_id: "m1", state: "mastered", weak: false, revise: true, score: 81.5, attempts: 4,
          last_practiced: "2026-11-01T00:00:00+00:00",
          children: [{ topic_id: "a", state: "studied", children: [] }],
        },
        { topic_id: "c", state: "studied", weak: true, revise: false, score: 42, attempts: 3, children: [] },
      ],
    },
  ],
};

test("labels are copied from the roadmap by topic id, macro and micro alike", () => {
  const labels = roadmapLabels(ROADMAP);
  expect(labels.get("m1")).toMatchObject({ state: "mastered", revise: true, score: 81.5, attempts: 4 });
  // A microtopic carries a state and nothing the roadmap does not show for it.
  expect(labels.get("a")).toEqual({
    state: "studied", score: null, attempts: null, weak: false, revise: false, last_practiced: null,
  });
});

test("a topic the roadmap has nothing on reads not_started", () => {
  const b = withLabels(ITEMS, ROADMAP).find((i) => i.topic_id === "b");
  expect(b.state).toBe("not_started");
  expect(b.weak).toBe(false);
});

test("without a roadmap no state is invented", () => {
  expect(withLabels(ITEMS, null).every((i) => i.state === null)).toBe(true);
});

test("default order is the planner's comparable priority and nothing else", () => {
  expect(rankItems(ITEMS, "").map((i) => i.topic_id)).toEqual(["a", "c", "m1", "b"]);
});

test("a search ranks by match first, then by the same priority", () => {
  const items = [
    { topic_id: "x", topic: "Simple Ratio", subject: "Quant", comparable_priority: 99 },
    { topic_id: "y", topic: "Ratio", subject: "Quant", comparable_priority: 10 },
    { topic_id: "z", topic: "Ratio and Proportion", subject: "Quant", comparable_priority: 50 },
    { topic_id: "w", topic: "Polity", subject: "Ratio Studies", comparable_priority: 100 },
  ];
  // Name-prefix hits by priority, then a word hit, then a subject-only hit.
  expect(rankItems(items, "ratio").map((i) => i.topic_id)).toEqual(["z", "y", "x", "w"]);
  expect(matchRank(items[0], "zzz")).toBeNull();
});

test("filters combine and counts say what each would keep", () => {
  const labelled = withLabels(ITEMS, ROADMAP);
  expect(filterCounts(labelled, "s1")).toEqual({
    weak: 1, revise: 1, high_yield: 1, not_started: 1, this_subject: 3,
  });
  expect(applyFilters(labelled, ["this_subject", "not_started"], "s1").map((i) => i.topic_id)).toEqual(["b"]);
  expect(applyFilters(labelled, ["weak", "high_yield"], "s1")).toEqual([]);
});

test("rows group subject → macro topic → microtopic in ranked order", () => {
  const { groups, rows } = groupItems(rankItems(ITEMS, ""));
  expect(groups.map((g) => g.name)).toEqual(["Quant", "General Studies"]);
  const quant = groups[0].macros[0];
  expect(quant.name).toBe("Arithmetic");
  // The macro topic is itself a candidate, so it leads its own group.
  expect(quant.rows.map((i) => i.topic_id)).toEqual(["m1", "a", "b"]);
  expect(rows.map((i) => i.topic_id)).toEqual(["m1", "a", "b", "c"]);
});
