import React from "react";
import { fireEvent, render, screen, within } from "@testing-library/react";

jest.mock("react-router-dom", () => ({ useNavigate: () => jest.fn() }));
jest.mock("../../lib/api", () => ({ api: { get: jest.fn(), post: jest.fn() } }));
const { api } = require("../../lib/api");
const ExamIntelligenceTab = require("./ExamIntelligenceTab").default;

const paper = (i, extra = {}) => ({
  id: `p${i}`,
  year: 2023,
  phase_name: "Phase I",
  subject_name: "Finance",
  paper_code: `CODE-${i}`,
  paper_date: null,
  ...extra,
});

const payloadWith = (papers) => ({
  available: true,
  competition_series: [],
  cutoff_series: {},
  vacancy_series: { total: [], by_category: {} },
  topics: [],
  verified_pyq_counts: {},
  pyq_papers: papers,
  difficulty_heatmap: { verified_question_count: 402, buckets: ["easy", "medium", "hard", "unknown"], rows: [] },
});

async function renderCard(papers) {
  api.get.mockReset();
  api.get.mockResolvedValue(payloadWith(papers));
  render(<ExamIntelligenceTab examSlug="sebi-grade-a" />);
  return within(await screen.findByTestId("pyq-papers-card"));
}

test("row title is phase · year · subject, with no date line when the date is unknown", async () => {
  const card = await renderCard([paper(1), paper(2, { paper_date: "2022-03-05", subject_name: null, year: 2022 })]);
  const rows = within(card.getByTestId("past-papers-list")).getAllByRole("listitem");
  expect(rows[0]).toHaveTextContent("Phase I · 2023 · Finance");
  expect(rows[0].textContent).not.toMatch(/Date n\/a|CODE-1/);
  expect(rows[1]).toHaveTextContent("Phase I · 2022");
  expect(rows[1]).toHaveTextContent("2022-03-05");
  expect(card.queryByText(/Date n\/a/)).toBeNull();
});

test("shows 12 papers with a 'Show all N' toggle", async () => {
  const card = await renderCard(Array.from({ length: 30 }, (_, i) => paper(i)));
  const list = () => within(card.getByTestId("past-papers-list")).getAllByRole("listitem");
  expect(list()).toHaveLength(12);
  const toggle = card.getByTestId("past-papers-toggle");
  expect(toggle).toHaveTextContent("Show all 30");
  fireEvent.click(toggle);
  expect(list()).toHaveLength(30);
  expect(card.getByTestId("past-papers-toggle")).toHaveTextContent("Show fewer");
});

test("no toggle when 12 or fewer papers", async () => {
  const card = await renderCard(Array.from({ length: 12 }, (_, i) => paper(i)));
  expect(card.queryByTestId("past-papers-toggle")).toBeNull();
});

test("header counts 'verified questions', not 'tagged questions'", async () => {
  await renderCard([paper(1)]);
  const tab = screen.getByTestId("exam-intelligence-tab");
  expect(tab).toHaveTextContent("402 verified questions");
  expect(tab.textContent).not.toMatch(/\d tagged questions/i);
});
