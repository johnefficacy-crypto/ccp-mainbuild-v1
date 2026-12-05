/* ELIG-UI-3: one table per question, row merging, "· you", one source line
 * per block, the fixed case picker and the hidden marks check. The UPSC CSE
 * 2026 fixture is the backend's own payload for that pack (rules endpoint and
 * requirements endpoint, built by app/backend/tests/exam_eligibility/_pack_harness.py). */
import React from "react";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { axe, toHaveNoViolations } from "jest-axe";
import ExamEligibilityRules, { hasMarksRequirement } from "../ExamEligibilityRules";
import MarksCalculator from "../MarksCalculator";
import { commonClause, mergeRows } from "../blocks";
import UPSC from "./fixtures/upscCse2026.json";

expect.extend(toHaveNoViolations);

const mockGet = jest.fn();
jest.mock("../../../lib/api", () => ({ api: { get: (...a) => mockGet(...a) } }));

function mount(req, rules = UPSC.rules) {
  mockGet.mockImplementation((url) => {
    if (url.includes("eligibility/requirements")) return Promise.resolve(req);
    if (url.includes("eligibility-rules")) return Promise.resolve(rules);
    return Promise.resolve(null);
  });
  return render(<MemoryRouter><ExamEligibilityRules examSlug={UPSC.slug} /></MemoryRouter>);
}

const rowsOf = (table) => within(table).getAllByRole("row").slice(1);
const rowText = (row) => [...row.querySelectorAll("th, td")].map((c) => c.textContent.trim());

beforeEach(() => mockGet.mockReset());

describe("UPSC CSE 2026: one block per question", () => {
  test("blocks come in the locked order, each a compact table or sentence", async () => {
    mount(UPSC.requirements_obc);
    await screen.findByTestId("elig-verdict");
    const blocks = screen.getAllByTestId(/^elig-section-/).map((n) => n.getAttribute("data-testid"));
    expect(blocks).toEqual([
      "elig-section-age", "elig-section-education", "elig-section-attempts",
      "elig-section-posts", "elig-section-other", "elig-section-also-check",
    ]);
    // 23 verified rules used to be 23 cards; now 13 age relaxations are 8 rows
    // and 6 attempts rules are 4 rows.
    expect(rowsOf(screen.getByTestId("elig-table-age"))).toHaveLength(8);
    expect(rowsOf(screen.getByTestId("elig-table-attempts"))).toHaveLength(4);
    expect(screen.queryAllByRole("listitem").filter((li) => li.closest("[data-testid^='rule-']"))).toHaveLength(0);
  });

  test("row merging: six attempts rules render four rows", async () => {
    mount(UPSC.requirements_obc);
    const table = await screen.findByTestId("elig-table-attempts");
    expect(rowsOf(table).map(rowText)).toEqual([
      ["General, EWS", "6"],
      ["OBC · you", "9"],
      ["PwBD", "9"],
      ["SC, ST", "No limit"],
    ]);
  });

  test("mergeRows collapses equal values and keeps their categories in order", () => {
    const rows = mergeRows(UPSC.rules.cycle_rules.filter((r) => r.rule_type === "age_relaxation"));
    expect(rows.map((r) => [r.who, r.value])).toEqual([
      ["OBC", "+3 years"],
      ["Defence Services personnel disabled in operations", "+3 years"],
      ["SC, ST", "+5 years"],
      ["Ex-servicemen", "+5 years"],
      ["Ex-servicemen (OBC, SC, ST)", "+5 years, on top of the category relaxation"],
      ["PwBD (General, EWS)", "+10 years"],
      ["PwBD (OBC)", "+13 years"],
      ["PwBD (SC, ST)", "+15 years"],
    ]);
  });

  test("highlight: an OBC profile marks the OBC rows the engine applied", async () => {
    mount(UPSC.requirements_obc);
    await screen.findByTestId("elig-verdict");
    const you = screen.getAllByTestId("elig-you").map((n) => n.closest("tr"));
    expect(you.map((tr) => tr.getAttribute("data-rule-ids"))).toEqual(["relax_category_obc", "attempts_obc"]);
    you.forEach((tr) => expect(tr).toHaveClass("elig-you-row"));
    expect(screen.queryByTestId("elig-add-category-attempts")).toBeNull();
  });

  test("no category: no row is highlighted and each per-category block offers the profile link", async () => {
    mount(UPSC.requirements_no_category);
    await screen.findByTestId("elig-verdict");
    expect(screen.queryAllByTestId("elig-you")).toHaveLength(0);
    for (const id of ["age", "attempts"]) {
      const line = screen.getByTestId(`elig-add-category-${id}`);
      expect(line).toHaveTextContent("Add your category to see your row");
      expect(within(line).getByRole("link")).toHaveAttribute("href", "/app/profile?field=category");
    }
  });

  test("source line: one per block; Exact wording expands the quotes; Open notice opens the viewer page", async () => {
    mount(UPSC.requirements_obc);
    const block = await screen.findByTestId("elig-section-attempts");
    expect(within(block).getAllByTestId(/^elig-source-attempts$/)).toHaveLength(1);
    expect(within(block).getByTestId("elig-source-attempts-ref")).toHaveTextContent("Para 3(IV), pp. 14–15");
    const open = within(block).getByRole("link", { name: "Open notice" });
    expect(open.getAttribute("href")).toBe(`/app/exams/upsc-cse/notification/${UPSC.rules.cycle_rules[0].source.document_id}?page=14`);
    expect(within(block).queryByTestId("rule-quote-attempts_general")).toBeNull();
    fireEvent.click(within(block).getByRole("button", { name: "Exact wording" }));
    const quote = within(block).getByTestId("rule-quote-attempts_general");
    expect(quote).toHaveTextContent("shall be permitted six (6) attempts");
    expect(within(quote).getByRole("link", { name: "See it in the notification" }).getAttribute("href")).toMatch(/\?page=14&q=/);
    // Explainers stay reachable behind the same toggle; worked examples behind "Example".
    expect(within(block).getByTestId("block-explainers")).toBeInTheDocument();
    fireEvent.click(within(block).getByRole("button", { name: "Example" }));
    expect(within(block).getByTestId("elig-example-attempts-body").textContent.length).toBeGreaterThan(0);
    expect(screen.getByTestId("elig-source-age-ref")).toHaveTextContent("Para 3(II), pp. 12–13");
  });

  test("no marks check on a cycle without a marks requirement", async () => {
    mount(UPSC.requirements_no_category);
    await screen.findByTestId("elig-verdict");
    expect(hasMarksRequirement(UPSC.requirements_no_category)).toBe(false);
    expect(screen.queryByTestId("marks-calculator")).toBeNull();
    expect(screen.queryByText("No minimum percentage applies here.")).toBeNull();
  });

  test("commonClause keeps the shared part of the cited clauses", () => {
    expect(commonClause(["Para 3(II)(1)", "Para 3(II)(2)(a)", "Para 3(II)(2)(d) with Note-I"])).toBe("Para 3(II)");
    expect(commonClause(["Para 3(IV)"])).toBe("Para 3(IV)");
    expect(commonClause(["Para 4", "Para 9"])).toBe("Para 4, Para 9");
  });
});

describe("case picker (D-E)", () => {
  const path = (pct, key = "path-1") => ({ key, level: "graduation", disciplines: [], certifications: [], required_pct: pct, source: null });
  const kase = (category, pwbd, pct, label) => ({ category, pwbd, label, education: { paths: [path(pct)], not_applied: [] } });
  const CASES = [
    kase("general", false, "60.00", "General"), kase("general", true, "55.00", "General · PwBD"),
    kase("obc", false, "58.00", "OBC"), kase("obc", true, "53.00", "OBC · PwBD"),
    kase("sc", false, "50.00", "SC"), kase("sc", true, "45.00", "SC · PwBD"),
  ];

  test.each([
    ["sc:none", "SC", "50", "meets"],
    ["obc:none", "OBC", "58", "below"],
    ["general:pwbd", "General · PwBD", "55", "meets"],
  ])("choosing %s changes both the label and the result", (value, label, pct, verdict) => {
    render(
      <MemoryRouter>
        <MarksCalculator slug="x" education={{ paths: [] }} cases={CASES} inputs={{ category: null, education: [] }} streamName={null} />
      </MemoryRouter>,
    );
    fireEvent.change(screen.getByTestId("marks-case-select"), { target: { value } });
    expect(screen.getByTestId("marks-try-label")).toHaveTextContent(`Trying another case (${label})`);
    expect(screen.getByLabelText("Required %")).toHaveValue(pct);
    fireEvent.change(screen.getByLabelText("Marks obtained"), { target: { value: "56" } });
    fireEvent.change(screen.getByLabelText("Maximum marks"), { target: { value: "100" } });
    expect(screen.getByTestId("marks-calculator-result")).toHaveTextContent(`${pct}.00%`);
    expect(screen.getByTestId("marks-calculator-result")).toHaveTextContent(verdict);
  });

  test("switching from one case to another updates the label and the result again", () => {
    render(
      <MemoryRouter>
        <MarksCalculator slug="x" education={{ paths: [] }} cases={CASES} inputs={{ category: null, education: [] }} streamName={null} />
      </MemoryRouter>,
    );
    const select = screen.getByTestId("marks-case-select");
    const seen = [];
    for (const value of ["sc:none", "obc:none", "general:pwbd"]) {
      fireEvent.change(select, { target: { value } });
      seen.push([screen.getByTestId("marks-try-label").textContent, screen.getByLabelText("Required %").value]);
    }
    expect(seen.map(([l]) => l.match(/\(([^)]+)\)/)[1])).toEqual(["SC", "OBC", "General · PwBD"]);
    expect(seen.map(([, v]) => v)).toEqual(["50", "58", "55"]);
  });
});

describe("accessibility (jest-axe, colour-contrast enabled)", () => {
  const RULES = { colorContrast: { enabled: true } };
  test.each([["OBC profile", "requirements_obc"], ["no category", "requirements_no_category"]])("UPSC page, %s", async (_n, key) => {
    const { container } = mount(UPSC[key]);
    await screen.findByTestId("elig-verdict");
    fireEvent.click(within(screen.getByTestId("elig-section-age")).getByRole("button", { name: "Exact wording" }));
    expect(await axe(container, { rules: { "color-contrast": RULES.colorContrast } })).toHaveNoViolations();
  });
});
