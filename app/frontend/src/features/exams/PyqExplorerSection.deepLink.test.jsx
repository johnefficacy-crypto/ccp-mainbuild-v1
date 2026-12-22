// PYQ-NAV-1 (N3): ?subject= preselects a subject tab; ?browse=1 opens Browse.
import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import ToastProvider from "../../shared/ui/ToastProvider";

let mockSearch = "";
jest.mock("react-router-dom", () => ({
  useNavigate: () => jest.fn(),
  useSearchParams: () => [new URLSearchParams(mockSearch)],
}));
jest.mock("../../lib/api", () => ({
  api: { get: jest.fn(), post: jest.fn() },
  getApiErrorMessage: () => "",
}));
const { api } = require("../../lib/api");
const PyqExplorerSection = require("./PyqExplorerSection").default;

const SUMMARY = {
  exam_id: "e1",
  totals: { papers: 2, questions: 12 },
  years_available: [2022, 2023],
  by_year: [],
  by_phase: [],
  by_subject: [
    { subject_id: "s-fin", subject_name: "Finance", questions: 7 },
    { subject_id: "s-eco", subject_name: "Economics", questions: 5 },
  ],
  by_topic: [
    { topic_id: "t-fin", topic_name: "Markets", subject_id: "s-fin", questions: 7, years: [2023] },
    { topic_id: "t-eco", topic_name: "Inflation", subject_id: "s-eco", questions: 5, years: [2022] },
  ],
};

const renderExplorer = () =>
  render(
    <ToastProvider>
      <PyqExplorerSection examSlug="sebi-grade-a" examName="SEBI Grade A" />
    </ToastProvider>,
  );

const pyqsCalls = () => api.get.mock.calls.map((c) => c[0]).filter((u) => u.includes("/pyqs?"));

beforeEach(() => {
  mockSearch = "";
  api.get.mockReset();
  api.get.mockImplementation((url) => {
    if (url.includes("/pyq-summary")) return Promise.resolve(SUMMARY);
    if (url.includes("/pyqs?")) return Promise.resolve({ items: [], total: 0 });
    return Promise.resolve({});
  });
});

const selectedTab = async () => {
  const tabs = await screen.findAllByTestId("pyq-subject-tab");
  return tabs.find((t) => t.getAttribute("aria-selected") === "true").textContent;
};

test("?subject=<id> preselects that subject tab", async () => {
  mockSearch = "subject=s-eco";
  renderExplorer();
  expect(await selectedTab()).toMatch(/Economics/);
  expect(screen.getAllByTestId("pyq-topic-row").map((r) => r.getAttribute("data-topic-id"))).toEqual(["t-eco"]);
});

test("an unknown ?subject= falls back to the first subject, silently", async () => {
  mockSearch = "subject=not-a-subject";
  renderExplorer();
  expect(await selectedTab()).toMatch(/Finance/);
  expect(screen.queryByRole("alert")).toBeNull();
});

test("no params: first subject, Browse collapsed, no question read", async () => {
  renderExplorer();
  expect(await selectedTab()).toMatch(/Finance/);
  expect(screen.getByTestId("pyq-browse-toggle")).toHaveAttribute("aria-expanded", "false");
  expect(screen.queryByTestId("pyq-browse")).toBeNull();
  expect(pyqsCalls()).toEqual([]);
});

test("?browse=1 opens Browse questions, scoped to the preselected subject", async () => {
  mockSearch = "subject=s-eco&browse=1";
  renderExplorer();
  expect(await screen.findByTestId("pyq-browse")).toBeTruthy();
  expect(screen.getByTestId("pyq-browse-toggle")).toHaveAttribute("aria-expanded", "true");
  await waitFor(() =>
    expect(pyqsCalls().some((u) => new URLSearchParams(u.split("?")[1]).get("subject_id") === "s-eco")).toBe(true),
  );
});
