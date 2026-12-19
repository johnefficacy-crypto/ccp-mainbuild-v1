import {
  canCheck,
  groupQuestions,
  isAnswerLocked,
  moveItem,
  swapItems,
  tolerateAnswerLocked,
  unitIndexOf,
  unitLabel,
} from "./practiceSets";

const q = (id, key = null) => ({ question_id: id, stimulus_set_key: key, stimuli: key ? [{ id: `s-${id}` }] : [] });

test("check is offered for learn and practise only", () => {
  expect(canCheck("learn")).toBe(true);
  expect(canCheck("practise")).toBe(true);
  expect(canCheck("timed")).toBe(false);
  expect(canCheck(null)).toBe(false);
  expect(canCheck(undefined)).toBe(false);
});

test("adjacent questions sharing a set key form one unit with one stimulus", () => {
  const units = groupQuestions([q("a"), q("b", "k1"), q("c", "k1"), q("d", "k1"), q("e"), q("f", "k2")]);
  expect(units.map((u) => u.questions.map((x) => x.question_id))).toEqual([["a"], ["b", "c", "d"], ["e"], ["f"]]);
  expect(units[1].stimuli).toEqual([{ id: "s-b" }]);
  expect(units.map((u) => u.start)).toEqual([0, 1, 4, 5]);
  expect(unitLabel(units[1], 6)).toBe("Questions 2–4 of 6");
  expect(unitLabel(units[0], 6)).toBe("Question 1 of 6");
  expect(unitIndexOf(units, 3)).toBe(1);
});

test("a key that is not adjacent never merges across another question", () => {
  const units = groupQuestions([q("a", "k"), q("b"), q("c", "k")]);
  expect(units).toHaveLength(3);
});

test("no set keys (topic_pyq) means one unit per question", () => {
  expect(groupQuestions([q("a"), q("b")])).toHaveLength(2);
  expect(groupQuestions(null)).toEqual([]);
});

test("a late 409 answer_locked save resolves; anything else still rejects", async () => {
  const locked = Object.assign(new Error("locked"), { status: 409, code: "answer_locked", detail: { code: "answer_locked" } });
  const closed = Object.assign(new Error("closed"), { status: 409, detail: { code: "block_closed" } });
  expect(isAnswerLocked(locked)).toBe(true);
  expect(isAnswerLocked(closed)).toBe(false);
  await expect(tolerateAnswerLocked(() => Promise.reject(locked))({})).resolves.toEqual({ ok: true, locked: true });
  await expect(tolerateAnswerLocked(() => Promise.reject(closed))({})).rejects.toBe(closed);
  await expect(tolerateAnswerLocked(() => Promise.resolve({ ok: 1 }))({})).resolves.toEqual({ ok: 1 });
});

test("move and swap", () => {
  expect(moveItem(["A", "B", "C"], 2, 0)).toEqual(["C", "A", "B"]);
  expect(moveItem(["A", "B"], null, 1)).toEqual(["A", "B"]);
  expect(swapItems(["A", "B", "C"], 0, 2)).toEqual(["C", "B", "A"]);
});
