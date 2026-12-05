/* global BigInt */
/**
 * The marks calculator, pinned to the server.
 *
 * `marksMath.js` and `app/backend/app/eligibility/marks.py` read the SAME
 * fixture list (`app/backend/tests/fixtures/marks_cases.json`), so the number
 * an aspirant sees in the calculator is the number the eligibility engine uses.
 * A calculator that says 60.00 while the server says 59.99 is worse than none.
 */
import fs from "fs";
import path from "path";

import { meetsMinPercentage, plainString, toRational, truncate2, fmt } from "../marksMath";

const FIXTURES = path.resolve(__dirname, "../../../../../backend/tests/fixtures/marks_cases.json");
const { cases } = JSON.parse(fs.readFileSync(FIXTURES, "utf8"));

test("the fixture file is loaded and covers the spec's cases", () => {
  expect(Array.isArray(cases)).toBe(true);
  expect(cases.length).toBeGreaterThanOrEqual(15);
  const names = cases.map((c) => c.name);
  for (const required of [
    "marks_truncation", "cgpa_equivalence_hit", "cgpa_equivalence_miss",
    "cgpa_scale_normalise", "university_formula_mumbai_synthetic", "float_trap_marks",
    "float_trap_formula_synthetic", "self_reported_flag",
    // ELIG-SCHEMA-2 D29 (ELIG-UI-AUDIT L5).
    "d29_normalise_off_synthetic", "d29_normalise_truncates_synthetic", "d29_normalise_pass_synthetic",
  ]) {
    expect(names).toContain(required);
  }
});

test.each(cases.map((c) => [c.name, c]))("marksMath: %s", (_name, c) => {
  const res = meetsMinPercentage(c.record, c.required, c.marks_policy || null, c.formula || null);
  expect({
    result: res.result, pct: res.pct, source: res.source,
    method: res.method, gap: res.gap, needs: res.needs,
  }).toEqual(c.expect);
});

test("floats never leak in: 29/50 is exactly 58.00", () => {
  expect(0.58 * 100).not.toBe(58); // the trap
  expect(fmt(truncate2(toRational("58")))).toBe("58.00");
  expect(meetsMinPercentage({ grading_system: "marks", marks_obtained: 29, marks_max: 50 }, 58).result).toBe("pass");
});

test("non-terminating CGPA gaps print like Python's Decimal at 60 digits", () => {
  // 6.75 − 20/3 = 0.0833…  (Decimal prec 60 → 60 significant digits)
  const gap = plainString({ n: BigInt(1), d: BigInt(12) });
  expect(gap.startsWith("0.08333333333")).toBe(true);
  expect(gap.replace("0.", "").replace(/^0+/, "").length).toBe(60);
});
