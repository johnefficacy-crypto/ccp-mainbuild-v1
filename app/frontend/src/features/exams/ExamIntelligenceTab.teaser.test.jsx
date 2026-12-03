import React from "react";
import { render, screen, within } from "@testing-library/react";

jest.mock("react-router-dom", () => ({ useNavigate: () => jest.fn() }));
jest.mock("../../lib/api", () => ({ api: { get: jest.fn(), post: jest.fn() } }));
const { api } = require("../../lib/api");
const ExamIntelligenceTab = require("./ExamIntelligenceTab").default;

// Verified-only intelligence payload with reviewed cycles, more papers than the
// old Past-papers preview held, and a non-zero question count: everything the
// removed evidence UI used to render from.
const payload = {
  available: true,
  competition_series: [{ year: 2023 }, { year: 2024 }],
  cutoff_series: {},
  vacancy_series: { total: [], by_category: {} },
  topics: [],
  verified_pyq_counts: {},
  pyq_papers: Array.from({ length: 14 }, (_, i) => ({
    id: `p${i}`,
    year: 2023,
    phase_name: "Phase I",
    subject_name: "Finance",
    paper_date: null,
  })),
  difficulty_heatmap: {
    verified_question_count: 1234,
    buckets: ["easy", "medium", "hard", "unknown"],
    rows: [
      { subject_id: "s1", subject_name: "Polity", counts: {}, total: 0 },
      { subject_id: "s2", subject_name: "History", counts: {}, total: 0 },
    ],
  },
};

beforeEach(() => {
  api.get.mockReset();
  api.get.mockResolvedValue(payload);
});

async function renderTab() {
  render(<ExamIntelligenceTab examSlug="upsc-cse" />);
  return screen.findByTestId("exam-intelligence-tab");
}

test("the Verified PYQ coverage card and its Browse & practice CTA are gone (EI-UX-1 D4)", async () => {
  const tab = await renderTab();

  expect(screen.queryByTestId("pyq-practice-summary")).not.toBeInTheDocument();
  expect(screen.queryByTestId("intel-start-pyq-cta")).not.toBeInTheDocument();
  expect(tab.textContent).not.toMatch(/Verified PYQ coverage/i);
  expect(within(tab).queryByRole("link", { name: /Browse & practice PYQs/ })).toBeNull();
});

test("the trap drill and the distractor card are not on the exam page (EI-UX-1 D3, D5)", async () => {
  const tab = await renderTab();

  expect(screen.queryByTestId("trap-drill-launcher")).not.toBeInTheDocument();
  expect(screen.queryByTestId("option-insights-card")).not.toBeInTheDocument();
  expect(screen.queryByTestId("option-insights-loading")).not.toBeInTheDocument();
  expect(tab.textContent).not.toMatch(/trap-awareness drill/i);
  expect(tab.textContent).not.toMatch(/Distractors examiners reuse/i);
  // Neither card's endpoint is read from this page any more.
  const urls = api.get.mock.calls.map((c) => String(c[0]));
  expect(urls.some((u) => u.includes("/option-insights"))).toBe(false);
  expect(urls.some((u) => u.includes("/trap-drill"))).toBe(false);
});

test("Competition section renders no Past papers card and no reviewed-cycles count", async () => {
  const tab = await renderTab();

  expect(within(tab).queryByText(/^Past papers/i)).not.toBeInTheDocument();
  expect(tab.textContent).not.toMatch(/Past papers \(/i);
  expect(tab.textContent).not.toMatch(/reviewed cycles/i);
  expect(tab.textContent).not.toMatch(/verified PYQ papers/i);
  expect(screen.queryByTestId("pyq-papers-card")).not.toBeInTheDocument();
  expect(screen.queryByTestId("past-papers-toggle")).not.toBeInTheDocument();

  // The Verified-only badge stays in the header.
  expect(within(tab).getByText("Verified-only")).toBeInTheDocument();
});

test("the paper picker names papers by subject, newest first, not by raw code", async () => {
  api.get.mockResolvedValue({
    ...payload,
    pyq_papers: [
      { id: "new", year: 2024, phase_name: "Phase II", subject_name: "Commerce", paper_code: "X-2024-P2P2-COMM" },
      { id: "old", year: 2021, phase_name: "Phase I", subject_name: null, paper_code: "X-2021-P1" },
    ],
  });
  await renderTab();
  const options = within(screen.getByTestId("paper-composition-picker"))
    .getAllByRole("option")
    .map((o) => o.textContent);
  expect(options).toEqual(["2024 · Phase II · Commerce", "2021 · Phase I · X-2021-P1"]);
});
