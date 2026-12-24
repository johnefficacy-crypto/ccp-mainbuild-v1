import {
  formatMinutes,
  groupBySubject,
  readTodayView,
  splitIntoSittings,
  taskMinutes,
  totalMinutes,
  writeTodayView,
  TODAY_VIEW_KEY,
} from "./sittings";

const block = (id, subject, minutes) => ({ id, subject, topic: `Topic ${id}`, planned_minutes: minutes });

const EIGHT = [
  block("a", "Reasoning", 25),
  block("b", "Quantitative Aptitude", 25),
  block("c", "Reasoning", 25),
  block("d", "English", 25),
  block("e", "Financial Awareness", 25),
  block("f", "Quantitative Aptitude", 25),
  block("g", "Reasoning", 25),
  block("h", "English", 25),
];

const ids = (groups) => groups.flatMap((g) => g.tasks.map((t) => t.id));

describe("taskMinutes", () => {
  test("null, zero and junk are 'no minutes', never 0", () => {
    for (const v of [null, undefined, 0, "", "abc", -5]) {
      expect(taskMinutes({ planned_minutes: v })).toBeNull();
    }
    expect(taskMinutes({ planned_minutes: 30 })).toBe(30);
    expect(taskMinutes({ planned_minutes: null, duration_mins: 45 })).toBe(45);
    expect(taskMinutes({ duration: 20 })).toBe(20);
  });
});

describe("splitIntoSittings", () => {
  test("eight blocks become at most three sittings, order preserved", () => {
    const groups = splitIntoSittings(EIGHT);
    expect(groups.length).toBeGreaterThan(1);
    expect(groups.length).toBeLessThanOrEqual(3);
    expect(ids(groups)).toEqual(["a", "b", "c", "d", "e", "f", "g", "h"]);
    expect(groups.map((g) => g.label)).toEqual(
      ["First sitting", "Second sitting", "Third sitting"].slice(0, groups.length),
    );
    groups.forEach((g) => expect(g.count).toBe(g.tasks.length));
  });

  test("sitting totals sum to the day's total", () => {
    const uneven = [
      block("a", "R", 50), block("b", "Q", 15), block("c", "R", 40), block("d", "E", 20),
      block("e", "F", 35), block("f", "Q", 10), block("g", "R", 25), block("h", "E", 5),
    ];
    const groups = splitIntoSittings(uneven);
    expect(groups.length).toBeLessThanOrEqual(3);
    expect(ids(groups)).toEqual(uneven.map((t) => t.id));
    expect(groups.reduce((s, g) => s + g.minutes, 0)).toBe(totalMinutes(uneven));
    expect(totalMinutes(uneven)).toBe(200);
  });

  test("all minutes null falls back to an even split by count", () => {
    const noMinutes = EIGHT.map((t) => ({ ...t, planned_minutes: null }));
    const groups = splitIntoSittings(noMinutes);
    expect(groups.map((g) => g.count)).toEqual([3, 3, 2]);
    expect(ids(groups)).toEqual(EIGHT.map((t) => t.id));
    groups.forEach((g) => expect(g.minutes).toBe(0));
  });

  test("one missing minute is enough to fall back to count", () => {
    const partial = EIGHT.map((t, i) => (i === 4 ? { ...t, planned_minutes: null } : t));
    expect(splitIntoSittings(partial).map((g) => g.count)).toEqual([3, 3, 2]);
  });

  test("a short day is one sitting; an empty day is none", () => {
    expect(splitIntoSittings([])).toEqual([]);
    expect(splitIntoSittings(undefined)).toEqual([]);
    expect(splitIntoSittings(EIGHT.slice(0, 2))).toHaveLength(1);
    expect(splitIntoSittings(EIGHT.slice(0, 3).map((t) => ({ ...t, planned_minutes: null })))).toHaveLength(1);
  });

  test("one very long block cannot produce an empty or out-of-order sitting", () => {
    const lopsided = [block("a", "R", 240), block("b", "Q", 10), block("c", "E", 10)];
    const groups = splitIntoSittings(lopsided);
    expect(groups.length).toBeLessThanOrEqual(3);
    groups.forEach((g) => expect(g.count).toBeGreaterThan(0));
    expect(ids(groups)).toEqual(["a", "b", "c"]);
  });

  test("never more than three sittings however long the day", () => {
    const long = Array.from({ length: 30 }, (_, i) => block(`t${i}`, "R", 60));
    expect(splitIntoSittings(long)).toHaveLength(3);
    expect(splitIntoSittings(long.map((t) => ({ ...t, planned_minutes: null })))).toHaveLength(3);
  });

  test("does not mutate its input", () => {
    const copy = EIGHT.map((t) => ({ ...t }));
    splitIntoSittings(EIGHT);
    groupBySubject(EIGHT);
    expect(EIGHT).toEqual(copy);
  });
});

describe("groupBySubject", () => {
  test("subjects are ordered by first appearance, blocks keep sequence order", () => {
    const groups = groupBySubject(EIGHT);
    expect(groups.map((g) => g.label)).toEqual([
      "Reasoning", "Quantitative Aptitude", "English", "Financial Awareness",
    ]);
    expect(groups[0].tasks.map((t) => t.id)).toEqual(["a", "c", "g"]);
    expect(groups[0].tasks[0].id).toBe(EIGHT[0].id);
    expect(groups.reduce((s, g) => s + g.minutes, 0)).toBe(totalMinutes(EIGHT));
  });

  test("blocks without a subject share one group at their first position", () => {
    const groups = groupBySubject([block("a", null, 10), block("b", "English", 10), block("c", "  ", 10)]);
    expect(groups.map((g) => g.label)).toEqual(["Other", "English"]);
    expect(groups[0].tasks.map((t) => t.id)).toEqual(["a", "c"]);
  });
});

describe("formatMinutes", () => {
  test("plain time, empty for nothing", () => {
    expect(formatMinutes(200)).toBe("3h 20m");
    expect(formatMinutes(120)).toBe("2h");
    expect(formatMinutes(45)).toBe("45m");
    expect(formatMinutes(0)).toBe("");
  });
});

describe("stored view preference", () => {
  afterEach(() => {
    jest.restoreAllMocks();
    window.localStorage.clear();
  });

  test("defaults to sequence, round-trips subject", () => {
    expect(readTodayView()).toBe("sequence");
    writeTodayView("subject");
    expect(window.localStorage.getItem(TODAY_VIEW_KEY)).toBe("subject");
    expect(readTodayView()).toBe("subject");
  });

  test("an unknown stored value is sequence", () => {
    window.localStorage.setItem(TODAY_VIEW_KEY, "kanban");
    expect(readTodayView()).toBe("sequence");
  });

  test("throwing storage neither reads nor writes, and does not throw", () => {
    jest.spyOn(Storage.prototype, "getItem").mockImplementation(() => { throw new Error("denied"); });
    jest.spyOn(Storage.prototype, "setItem").mockImplementation(() => { throw new Error("denied"); });
    expect(readTodayView()).toBe("sequence");
    expect(() => writeTodayView("subject")).not.toThrow();
  });
});
