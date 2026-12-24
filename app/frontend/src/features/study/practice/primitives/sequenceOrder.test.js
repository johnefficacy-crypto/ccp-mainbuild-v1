import { initialArrangement, isOrderNotInChoices, REFUSED_ORDER_NOTE } from "./sequenceOrder";

test("initialArrangement is the printed segment order", () => {
  expect(initialArrangement({ segments: [{ label: "P" }, { label: "Q" }, { label: "R" }] })).toEqual(["P", "Q", "R"]);
  expect(initialArrangement(null)).toEqual([]);
  expect(initialArrangement({})).toEqual([]);
});

test("isOrderNotInChoices matches only the server's 422 refusal", () => {
  expect(isOrderNotInChoices({ status: 422, detail: { code: "order_not_in_choices" } })).toBe(true);
  expect(isOrderNotInChoices({ status: 422, detail: { code: "other" } })).toBe(false);
  expect(isOrderNotInChoices({ status: 409, detail: { code: "order_not_in_choices" } })).toBe(false);
  expect(isOrderNotInChoices(undefined)).toBe(false);
  expect(REFUSED_ORDER_NOTE.pyq).toMatch(/answer choices/);
});
