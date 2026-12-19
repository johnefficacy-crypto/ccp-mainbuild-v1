/** PRO-OFFER-1 — the yearly "Save N%" figures are computed, never fixed. */
import { yearlySavings, yearlySavingsFromPlans } from "./yearlySavings";
import { proPlansFrom } from "./planCatalog";

test("₹299 a month against ₹3,000 a year", () => {
  expect(yearlySavings(29900, 300000)).toEqual({
    percent: 16,
    badge: "Save 16%",
    fullPrice: "₹3,588",
    perMonth: "≈ ₹250/month billed yearly",
  });
});

test("other prices are computed the same way", () => {
  // 12 × 199 = 2,388; (2388 − 1990) / 2388 = 16.67% → 16; 1990 / 12 = 165.83 → 166
  expect(yearlySavings(19900, 199000)).toEqual({
    percent: 16,
    badge: "Save 16%",
    fullPrice: "₹2,388",
    perMonth: "≈ ₹166/month billed yearly",
  });
  // 12 × 500 = 6,000; 25% off; 4500 / 12 = 375
  expect(yearlySavings(50000, 450000)).toMatchObject({ badge: "Save 25%", fullPrice: "₹6,000", perMonth: "≈ ₹375/month billed yearly" });
  // The percentage is rounded down, never up: 9.99% → 9.
  expect(yearlySavings(100000, 1080100).percent).toBe(9);
});

test.each([
  [null, 300000],
  [29900, null],
  [undefined, undefined],
  [0, 300000],
  [29900, 0],
  ["x", 300000],
])("a missing price (%p, %p) gives nothing to show", (monthly, yearly) => {
  expect(yearlySavings(monthly, yearly)).toBeNull();
});

test("a yearly price that saves nothing shows no badge", () => {
  expect(yearlySavings(29900, 358800)).toBeNull();
  expect(yearlySavings(29900, 400000)).toBeNull();
  expect(yearlySavings(29900, 358700)).toBeNull(); // under 1%
});

test("from the plan list: both plans are needed", () => {
  const monthly = { id: "m", plan_code: "pro_monthly", price_inr: 29900 };
  const annual = { id: "y", plan_code: "pro_annual", price_inr: 300000 };
  expect(yearlySavingsFromPlans(proPlansFrom([annual, monthly])).badge).toBe("Save 16%");
  expect(yearlySavingsFromPlans(proPlansFrom([monthly]))).toBeNull();
  expect(yearlySavingsFromPlans(proPlansFrom([annual]))).toBeNull();
  expect(yearlySavingsFromPlans([])).toBeNull();
  expect(yearlySavingsFromPlans(undefined)).toBeNull();
});
