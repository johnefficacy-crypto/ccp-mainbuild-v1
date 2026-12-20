// PYQ-NAV-1 (N1): the learner's target exam is pinned above the search.
import React from "react";
import { render, screen, fireEvent, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";

jest.mock("../../lib/api", () => ({ api: { get: jest.fn() } }));
const { api } = require("../../lib/api");
const ExamIntelligenceCatalogue = require("./ExamIntelligenceCatalogue").default;

const CATALOGUE = {
  verified_only: true,
  count: 2,
  items: [
    { id: "e1", slug: "upsc-cse", name: "Civil Services Examination", exam_type: "civil_services" },
    { id: "e2", slug: "sebi-grade-a", name: "SEBI Grade A", exam_type: "regulatory" },
  ],
};

function mockApi(target) {
  api.get.mockImplementation((url) => {
    if (url === "/api/exam-intelligence/exams") return Promise.resolve(CATALOGUE);
    if (url === "/api/study/target-exam") {
      return target instanceof Error ? Promise.reject(target) : Promise.resolve(target);
    }
    return Promise.reject(new Error(`unexpected ${url}`));
  });
}

const renderPage = () =>
  render(
    <MemoryRouter>
      <ExamIntelligenceCatalogue />
    </MemoryRouter>,
  );

beforeEach(() => api.get.mockReset());

test("pins the target exam above the search with exam page and Past papers links", async () => {
  mockApi({ selected_exam: { id: "e2", slug: "sebi-grade-a", name: "SEBI Grade A", is_active: true } });
  renderPage();
  const card = await screen.findByTestId("exam-intelligence-target");
  expect(within(card).getByText("Your exam")).toBeTruthy();
  expect(within(card).getByText("SEBI Grade A")).toBeTruthy();
  const pastPapers = within(card).getByRole("link", { name: /Past papers/ });
  expect(pastPapers.getAttribute("href")).toBe("/app/exam-intelligence/exams/sebi-grade-a#pyq-explorer");
  expect(within(card).getByRole("link", { name: /Open exam intelligence/ }).getAttribute("href")).toBe(
    "/app/exam-intelligence/exams/sebi-grade-a",
  );
  // Pinned before the search box in document order.
  const search = screen.getByTestId("exam-intelligence-search");
  // eslint-disable-next-line no-bitwise
  expect(card.compareDocumentPosition(search) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  // No counts or verification state on the pinned card.
  expect(card.textContent).not.toMatch(/\d/);
  expect(card.textContent).not.toMatch(/verified/i);
});

test("search still lists every exam, including the pinned target", async () => {
  mockApi({ selected_exam: { id: "e2", slug: "sebi-grade-a", name: "SEBI Grade A", is_active: true } });
  renderPage();
  await screen.findByTestId("exam-intelligence-target");
  expect(screen.getByTestId("exam-intel-card-sebi-grade-a")).toBeTruthy();
  expect(screen.getByTestId("exam-intel-card-upsc-cse")).toBeTruthy();
  fireEvent.change(screen.getByTestId("exam-intelligence-search"), { target: { value: "sebi" } });
  expect(screen.getByTestId("exam-intel-card-sebi-grade-a")).toBeTruthy();
  expect(screen.queryByTestId("exam-intel-card-upsc-cse")).toBeNull();
});

test.each([
  ["no target exam", { selected_exam: null }],
  ["a failed target read", new Error("boom")],
  ["a target the catalogue does not list", { selected_exam: { id: "x", slug: "not-published", name: "X" } }],
])("%s: the catalogue is unchanged", async (_label, target) => {
  mockApi(target);
  renderPage();
  await screen.findByTestId("exam-intelligence-grid");
  await Promise.resolve();
  expect(screen.queryByTestId("exam-intelligence-target")).toBeNull();
  expect(screen.queryByText("Your exam")).toBeNull();
  expect(screen.getAllByTestId(/^exam-intel-card-/)).toHaveLength(2);
});
