import React from "react";
import { fireEvent, render, screen } from "@testing-library/react";

jest.mock("react-router-dom", () => ({ useNavigate: () => jest.fn() }));
jest.mock("../../lib/api", () => ({ api: { get: jest.fn(), post: jest.fn() } }));
const { api } = require("../../lib/api");
const { default: ExamIntelligenceTab, officialPaperUrl } = require("./ExamIntelligenceTab");

// EI-TRIM-1 T1: the only paper link a learner sees is the official question
// paper, next to the Paper composition picker, for the paper currently picked.

const paper = (id, extra = {}) => ({
  id,
  year: 2024,
  phase_name: "Prelims",
  paper_code: `GS-${id}`,
  source_type: "official",
  source_url: `https://upsc.gov.in/${id}.pdf`,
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
  difficulty_heatmap: { verified_question_count: 10, buckets: ["easy", "medium", "hard", "unknown"], rows: [] },
});

async function renderWith(papers) {
  api.get.mockReset();
  api.get.mockResolvedValue(payloadWith(papers));
  render(<ExamIntelligenceTab examSlug="upsc-cse" />);
  await screen.findByTestId("paper-composition-section");
}

const link = () => screen.queryByTestId("official-paper-link");

// Built by concatenation so the lint rule against script URLs in source does
// not fire on test data.
const SCRIPT_URL = `${"java"}${"script"}:alert(1)`;

test("official paper with an https source_url renders the link", async () => {
  await renderWith([paper("p1")]);
  expect(link()).toHaveTextContent("Official question paper");
  expect(link()).toHaveAttribute("href", "https://upsc.gov.in/p1.pdf");
  expect(link()).toHaveAttribute("target", "_blank");
  expect(link()).toHaveAttribute("rel", "noopener noreferrer");
});

test.each(["memory_based", "coaching", "aggregator", "community", "unknown", null, undefined])(
  "a %s paper with a source_url renders no link",
  async (sourceType) => {
    await renderWith([paper("p1", { source_type: sourceType })]);
    expect(link()).toBeNull();
  }
);

test.each([[""], ["   "], [null], [undefined]])("official paper with source_url %j renders no link", async (url) => {
  await renderWith([paper("p1", { source_url: url })]);
  expect(link()).toBeNull();
});

test.each([
  [SCRIPT_URL],
  [SCRIPT_URL.toUpperCase()],
  ["data:text/html,<script>alert(1)</script>"],
  ["/relative/paper.pdf"],
  ["upsc.gov.in/paper.pdf"],
  ["ftp://upsc.gov.in/paper.pdf"],
  [42],
])("official paper with source_url %j renders no link", async (url) => {
  await renderWith([paper("p1", { source_url: url })]);
  expect(link()).toBeNull();
});

test("nothing is rendered in the link's place", async () => {
  await renderWith([paper("p1", { source_type: "memory_based" })]);
  const section = screen.getByTestId("paper-composition-section");
  expect(section.textContent).not.toMatch(/question paper|source|unavailable/i);
  expect(section.querySelector("a")).toBeNull();
});

test("switching the picker to another official paper updates the href", async () => {
  await renderWith([paper("p1"), paper("p2")]);
  expect(link()).toHaveAttribute("href", "https://upsc.gov.in/p1.pdf");
  fireEvent.change(screen.getByTestId("paper-composition-picker"), { target: { value: "p2" } });
  expect(link()).toHaveAttribute("href", "https://upsc.gov.in/p2.pdf");
});

test("switching the picker to a non-official paper removes the link", async () => {
  await renderWith([paper("p1"), paper("p2", { source_type: "memory_based" })]);
  expect(link()).not.toBeNull();
  fireEvent.change(screen.getByTestId("paper-composition-picker"), { target: { value: "p2" } });
  expect(link()).toBeNull();
});

test("officialPaperUrl accepts only an official http(s) address", () => {
  expect(officialPaperUrl(paper("p1"))).toBe("https://upsc.gov.in/p1.pdf");
  expect(officialPaperUrl(paper("p1", { source_url: " http://upsc.gov.in/a.pdf " }))).toBe("http://upsc.gov.in/a.pdf");
  expect(officialPaperUrl(paper("p1", { source_type: "memory_based" }))).toBeNull();
  expect(officialPaperUrl(paper("p1", { source_url: SCRIPT_URL }))).toBeNull();
  expect(officialPaperUrl(null)).toBeNull();
});
