/* ELIG-1 L5 learner surfaces: per-stream explanations/advantages/"Why?",
 * N-of-M counts, stream-less cycle verdicts, being-verified states, the
 * verified-rules panel and the marks calculator. */
import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import ExamStreamBreakdown, { eligibleCountLabel } from "../ExamStreamBreakdown";
import ExamEligibilityRules, { BEING_VERIFIED, findExamVerdict } from "../ExamEligibilityRules";
import MarksCalculator from "../MarksCalculator";

const mockGet = jest.fn();
jest.mock("../../../lib/api", () => ({ api: { get: (...a) => mockGet(...a) } }));
jest.mock("framer-motion", () => {
  const React = require("react");
  const passthrough = (tag) => React.forwardRef(({ children, ...rest }, ref) => {
    const clean = Object.fromEntries(Object.entries(rest).filter(([k]) => !["initial", "animate", "exit", "transition", "whileHover", "whileTap", "layout"].includes(k)));
    return React.createElement(tag, { ref, ...clean }, children);
  });
  return { motion: new Proxy({}, { get: (_, tag) => passthrough(tag) }), AnimatePresence: ({ children }) => children };
});

const RULES = {
  exam_id: "e1", slug: "sidbi-grade-a", verified_only: true, has_verified_rules: true,
  cycle: { id: "c1", cycle_name: "SIDBI Grade A 2026", year: 2026, status: "open", source_url: null },
  stream_unit: "post",
  streams: [{ id: "s-it", stream_key: "it", name: "IT", unit: "post" }],
  baseline: [{ id: "b1", rule_type: "nationality", value_text: "indian", is_knockout: true, explainer: "Only Indian citizens.", clause_ref: "§3(a)", worked_example: null, source: { document_title: "Notification 2026", page_start: 3, page_end: 3, url: "https://sidbi.in/n.pdf" } }],
  cycle_rules: [
    { id: "r1", rule_type: "marks_policy", stream_id: null, is_knockout: true, value_json: { basis: "aggregate_all_semesters", rounding: "truncate", university_formula_first: true }, explainer: null, clause_ref: "§4.2", worked_example: "1234/2100 = 58.76%", source: { document_title: "Notification 2026", page_start: 5, page_end: 6, url: null } },
    { id: "r2", rule_type: "min_percentage", stream_id: "s-it", value_num: 60, is_knockout: true, source: null },
  ],
  marks_policy: { basis: "aggregate_all_semesters", rounding: "truncate", university_formula_first: true },
};

describe("ExamStreamBreakdown (ELIG-1)", () => {
  test("count label uses posts or streams", () => {
    expect(eligibleCountLabel(1, 3, "post")).toBe("Eligible for 1 of 3 posts");
    expect(eligibleCountLabel(2, 4, "stream")).toBe("Eligible for 2 of 4 streams");
    expect(eligibleCountLabel(0, 0, "stream")).toBeNull();
  });

  test("streams show advantages and a Why? disclosure with reasons and explanations", () => {
    render(
      <ExamStreamBreakdown
        examStatus="unknown"
        streamUnit="post"
        eligibleStreamCount={1}
        totalStreamCount={2}
        streams={[
          { stream_id: "it", name: "IT", status: "eligible", reasons: [], explanations: ["Born 02 Aug 1996, inside the window."], advantages: ["OBC relaxation of 3 years applied."] },
          { stream_id: "law", name: "Legal", status: "not_eligible", reasons: ["Needs an LLB."], explanations: [], advantages: [] },
        ]}
      />,
    );
    expect(screen.getByTestId("eligible-count-label")).toHaveTextContent("Eligible for 1 of 2 posts");
    expect(screen.getByTestId("why-it-advantages")).toHaveTextContent("OBC relaxation of 3 years applied.");
    expect(screen.getAllByText("Why?").length).toBe(2);
    expect(screen.getByText("Born 02 Aug 1996, inside the window.")).toBeInTheDocument();
  });

  test("stream-less exam renders its cycle evaluation, never a pseudo-stream", () => {
    render(
      <ExamStreamBreakdown
        streams={[]}
        cycleEvaluation={{ status: "not_eligible", reasons: ["You must be born on or after 02 Aug 1991."], missing_fields: [], explanations: [], advantages: [] }}
      />,
    );
    expect(screen.getByTestId("cycle-evaluation")).toHaveTextContent("Not eligible");
    expect(screen.getByText("You must be born on or after 02 Aug 1991.")).toBeInTheDocument();
    expect(screen.queryByTestId("provenance-band-baseline")).toBeNull();
    expect(screen.queryByTestId("eligible-count-label")).toBeNull();
  });
});

describe("ExamEligibilityRules", () => {
  beforeEach(() => mockGet.mockReset());

  test("no verified rules shows the being-verified copy and no calculator", async () => {
    mockGet.mockImplementation((url) => Promise.resolve(url.includes("eligibility-rules") ? { has_verified_rules: false, baseline: [], cycle_rules: [], marks_policy: null } : {}));
    render(<MemoryRouter><ExamEligibilityRules examSlug="rbi-grade-b" /></MemoryRouter>);
    expect(await screen.findByTestId("eligibility-being-verified")).toHaveTextContent(BEING_VERIFIED);
    expect(screen.queryByTestId("marks-calculator")).toBeNull();
  });

  test("renders verified rules with clause, explainer, worked example and source, grouped by section", async () => {
    mockGet.mockImplementation((url) => Promise.resolve(url.includes("eligibility-rules") ? RULES : { eligible: [{ slug: "sidbi-grade-a", name: "SIDBI", streams: [{ stream_id: "s-it", name: "IT", status: "eligible", reasons: [], explanations: [], advantages: [] }], stream_unit: "post", eligible_stream_count: 1, total_stream_count: 1 }] }));
    render(<MemoryRouter><ExamEligibilityRules examSlug="sidbi-grade-a" /></MemoryRouter>);
    await screen.findByTestId("exam-eligibility-rules");
    // ELIG-UI-3: one source line per block; explainers and worked examples sit behind toggles.
    expect(screen.getByTestId("rule-b1")).toHaveTextContent("Indian citizens.");
    expect(screen.getByTestId("elig-source-other-ref")).toHaveTextContent("§3(a), p. 3");
    expect(screen.getByTestId("elig-source-education-ref")).toHaveTextContent("§4.2, pp. 5–6");
    expect(screen.getByTestId("elig-section-education")).toHaveTextContent("At least 60% in the qualifying degree.");
    expect(screen.queryByText("Only Indian citizens.")).toBeNull();
    fireEvent.click(screen.getByTestId("elig-wording-other"));
    expect(screen.getByText("Only Indian citizens.")).toBeInTheDocument();
    fireEvent.click(screen.getByTestId("elig-example-education"));
    expect(screen.getByText("1234/2100 = 58.76%")).toBeInTheDocument();
    // No personal requirements payload: the summary breakdown stands in.
    expect(screen.getByTestId("eligible-count-label")).toHaveTextContent("Eligible for 1 of 1 post");
  });

  test("fetch failure is an honest error, not a being-verified claim", async () => {
    mockGet.mockImplementation((url) => (url.includes("eligibility-rules") ? Promise.reject(new Error("x")) : Promise.resolve({})));
    render(<MemoryRouter><ExamEligibilityRules examSlug="x" /></MemoryRouter>);
    expect(await screen.findByTestId("eligibility-rules-error")).toBeInTheDocument();
    expect(screen.queryByTestId("eligibility-being-verified")).toBeNull();
  });

  test("findExamVerdict reads the bucket as status", () => {
    expect(findExamVerdict({ conditional: [{ slug: "a" }] }, "a").status).toBe("conditional");
    expect(findExamVerdict({ exam: {} }, "a")).toBeNull();
  });
});

describe("MarksCalculator", () => {
  const path = (pct) => ({ key: "path-1", level: "graduation", disciplines: [], certifications: [], required_pct: pct, source: null });
  const calc = (policy, pct) => (
    <MemoryRouter>
      <MarksCalculator slug="x" education={{ paths: [path(pct)], marks_policy: { value: policy } }} cases={[]} inputs={{ category: "general", education: [] }} />
    </MemoryRouter>
  );

  test("29/50 against 58% passes exactly; truncation shows a gap", () => {
    render(calc(RULES.marks_policy, "58.00"));
    expect(screen.getByLabelText("Required %")).toHaveValue("58");
    fireEvent.change(screen.getByLabelText("Marks obtained"), { target: { value: "29" } });
    fireEvent.change(screen.getByLabelText("Maximum marks"), { target: { value: "50" } });
    expect(screen.getByTestId("marks-calculator-result")).toHaveTextContent("Your 58.00%");
    expect(screen.getByTestId("marks-calculator-result")).toHaveTextContent("meets the required 58.00%");
    fireEvent.change(screen.getByLabelText("Required %"), { target: { value: "60" } });
    expect(screen.getByTestId("marks-custom-label")).toHaveTextContent("Custom check.");
    fireEvent.change(screen.getByLabelText("Marks obtained"), { target: { value: "1259" } });
    fireEvent.change(screen.getByLabelText("Maximum marks"), { target: { value: "2100" } });
    // 1259/2100 = 59.952… → truncated to 59.95, never rounded to 60.
    expect(screen.getByTestId("marks-calculator-result")).toHaveTextContent("Your 59.95%");
    expect(screen.getByTestId("marks-calculator-result")).toHaveTextContent("0.05 below");
  });

  test("CGPA without a formula falls back to the notification equivalence", () => {
    const policy = { ...RULES.marks_policy, cgpa_equivalence: { scale: 10, points: [[6.0, 60]] } };
    render(calc(policy, "60.00"));
    fireEvent.click(screen.getByRole("radio", { name: "CGPA" }));
    fireEvent.change(screen.getByRole("textbox", { name: "CGPA" }), { target: { value: "6.2" } });
    expect(screen.getByTestId("marks-calculator-result")).toHaveTextContent("meets the notification's CGPA equivalent");
  });
});

describe("EligibleExamsCard being-verified", () => {
  test("coverage.verified_exam_count = 0 shows the being-verified state", async () => {
    const EligibleExamsCard = require("../EligibleExamsCard").default;
    mockGet.mockResolvedValue({ eligible: [], conditional: [], not_eligible: [], unknown: [], rule_count: 0, coverage: { verified_exam_count: 0 } });
    render(<MemoryRouter><EligibleExamsCard /></MemoryRouter>);
    await waitFor(() => expect(screen.getByTestId("eligibility-being-verified")).toBeInTheDocument());
    expect(screen.getByTestId("eligibility-being-verified")).toHaveTextContent("being verified against the official notifications");
  });
});

describe("ruleSummary — dob_window", () => {
  const { ruleSummary, formatIsoDate } = require("../ruleText");

  test("names the age cut-off date", () => {
    const text = ruleSummary({
      rule_type: "dob_window",
      value_json: {
        born_on_or_after: "1995-09-02",
        born_on_or_before: "2004-09-01",
        age_as_on: "2025-09-01",
      },
    });
    expect(text).toContain(`age counted as on ${formatIsoDate("2025-09-01")}`);
    expect(text).toContain(formatIsoDate("1995-09-02"));
    expect(text.endsWith(".")).toBe(true);
  });
});
