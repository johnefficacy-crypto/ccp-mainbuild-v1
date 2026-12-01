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

async function renderTeaser() {
  render(<ExamIntelligenceTab examSlug="upsc-cse" />);
  return within(await screen.findByTestId("pyq-practice-summary"));
}

test("teaser carries no number tile, only the jump to the PYQ Explorer", async () => {
  const box = await renderTeaser();

  expect(box.queryByTestId("verified-question-count")).not.toBeInTheDocument();
  expect(box.queryByText("Verified questions")).not.toBeInTheDocument();
  expect(box.queryByText("1,234")).not.toBeInTheDocument();
  expect(box.queryByText("Verified papers")).not.toBeInTheDocument();
  expect(box.queryByText("Covered subjects")).not.toBeInTheDocument();
});

test("Competition section renders no Past papers card and no reviewed-cycles count, and keeps the explorer link", async () => {
  render(<ExamIntelligenceTab examSlug="upsc-cse" />);
  const tab = await screen.findByTestId("exam-intelligence-tab");

  // The card's heading was "Past papers (N)". Matched as a heading, not as a
  // bare phrase: the trap-drill launcher's own copy says "verified past papers".
  expect(within(tab).queryByText(/^Past papers/i)).not.toBeInTheDocument();
  expect(tab.textContent).not.toMatch(/Past papers \(/i);
  expect(tab.textContent).not.toMatch(/reviewed cycles/i);
  expect(tab.textContent).not.toMatch(/verified PYQ papers/i);
  expect(screen.queryByTestId("pyq-papers-card")).not.toBeInTheDocument();
  expect(screen.queryByTestId("past-papers-toggle")).not.toBeInTheDocument();

  // The Verified-only badge stays in the header.
  expect(within(tab).getByText("Verified-only")).toBeInTheDocument();

  const cta = within(tab).getByRole("link", { name: /Browse & practice PYQs/ });
  expect(cta).toHaveAttribute("href", "#pyq-explorer");
});

test("teaser keeps the Browse & practice PYQs CTA pointing at #pyq-explorer", async () => {
  const box = await renderTeaser();

  const cta = box.getByTestId("intel-start-pyq-cta");
  expect(cta).toHaveAttribute("href", "#pyq-explorer");
  expect(cta).toHaveTextContent(/Browse & practice PYQs/);
});
