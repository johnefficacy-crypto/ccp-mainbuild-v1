import { filterBoardByTopic, viewIndexToBoardIndex } from "./boardModel";

const t = (id, topic) => ({ id, topic_id: topic });
const BOARD = {
  days: [
    { date: "d1", tasks: [t("a", "x"), t("b", "y"), t("c", "x"), t("d", "z")] },
    { date: "d2", tasks: [t("e", "y")] },
  ],
};

test("filterBoardByTopic keeps every day and only that topic's tasks", () => {
  const view = filterBoardByTopic(BOARD, "x");
  expect(view.days.map((d) => d.tasks.map((k) => k.id))).toEqual([["a", "c"], []]);
  expect(filterBoardByTopic(BOARD, null)).toBe(BOARD);
});

test("viewIndexToBoardIndex maps filtered gaps onto the full day", () => {
  const view = filterBoardByTopic(BOARD, "x");
  expect(viewIndexToBoardIndex(BOARD, view, "d1", 0)).toBe(0); // before a
  expect(viewIndexToBoardIndex(BOARD, view, "d1", 1)).toBe(2); // before c
  expect(viewIndexToBoardIndex(BOARD, view, "d1", 2)).toBe(3); // after c
  expect(viewIndexToBoardIndex(BOARD, view, "d2", 0)).toBe(1); // nothing shown → end
  expect(viewIndexToBoardIndex(BOARD, view, "d1", undefined)).toBeUndefined();
});
