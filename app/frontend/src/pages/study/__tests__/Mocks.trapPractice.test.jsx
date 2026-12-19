import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";

import { api } from "../../../lib/api";
import Mocks from "../Mocks";

// PLAN-GATE-1: the launcher reads the subscription flag; off here, as on main.
jest.mock("../../../shared/config/env", () => ({ __esModule: true, SUBSCRIPTIONS_ENABLED: false }));
jest.mock("../../../lib/api", () => {
  const get = jest.fn();
  const post = jest.fn(() => Promise.resolve({}));
  return { __esModule: true, api: { get, post } };
});

const INSIGHTS = {
  has_data: true,
  recurring_distractors: [
    { normalized_value: "1947", occurrence_count: 4, tip: "Check the year." },
  ],
  elimination_tips: [],
};
const NO_INSIGHTS = { has_data: false, recurring_distractors: [], elimination_tips: [] };

function wire({ targetExam = { id: "e1", slug: "pfrda-grade-a", name: "PFRDA Grade A" }, insights = INSIGHTS } = {}) {
  api.get.mockImplementation((path) => {
    if (path === "/api/study/target-exam") {
      return Promise.resolve({ selected_exam: targetExam });
    }
    if (path === "/api/study/mocks") return Promise.resolve({ items: [], trend: [] });
    if (path === "/api/recruitments") return Promise.resolve({ items: [] });
    if (path.endsWith("/trap-drill/streak")) {
      return Promise.resolve({ current_streak_days: 0, drills_this_week: 0 });
    }
    if (path.includes("/option-insights")) return Promise.resolve(insights);
    return Promise.resolve({});
  });
}

function renderPage() {
  return render(
    <MemoryRouter>
      <Mocks />
    </MemoryRouter>,
  );
}

const calls = () => api.get.mock.calls.map((c) => String(c[0]));

beforeEach(() => {
  api.get.mockReset();
  window.history.replaceState({}, "", "/app/study/mocks");
});

test("mounts the trap drill for the aspirant's target exam, across all topics", async () => {
  wire();
  renderPage();

  const launcher = await screen.findByTestId("trap-drill-launcher");
  expect(launcher).toHaveTextContent("Run a 5-question trap-awareness drill");
  // No topic context on this page: the drill is not scoped to one.
  expect(launcher).not.toHaveTextContent(/Scoped to the topic/);
  expect(screen.queryByTestId("option-insights-topic-filter")).toBeNull();
  expect(calls()).toContain("/api/exam-intelligence/exams/pfrda-grade-a/trap-drill/streak");
});

test("shows the distractor card beside the drill when insights exist", async () => {
  wire();
  renderPage();

  const block = await screen.findByTestId("mocks-trap-practice");
  expect(await screen.findByTestId("option-insights-card")).toBeInTheDocument();
  expect(block).toHaveTextContent("Distractors examiners reuse");
  expect(calls()).toContain("/api/exam-intelligence/exams/pfrda-grade-a/option-insights");
});

test("renders no distractor card, and no empty state, when there are no insights", async () => {
  wire({ insights: NO_INSIGHTS });
  renderPage();

  await screen.findByTestId("trap-drill-launcher");
  await waitFor(() =>
    expect(calls().some((u) => u.includes("/option-insights"))).toBe(true),
  );
  expect(screen.queryByTestId("option-insights-card")).toBeNull();
  expect(screen.queryByTestId("option-insights-loading")).toBeNull();
  expect(screen.getByTestId("mocks-page").textContent).not.toMatch(
    /No trap-awareness insights|Distractors examiners reuse/,
  );
});

test("renders no trap practice at all without a target exam", async () => {
  wire({ targetExam: null });
  renderPage();

  await waitFor(() => expect(calls()).toContain("/api/study/target-exam"));
  await screen.findByText("No mocks yet");
  expect(screen.queryByTestId("mocks-trap-practice")).toBeNull();
  expect(screen.queryByTestId("trap-drill-launcher")).toBeNull();
  expect(calls().some((u) => u.includes("/exam-intelligence/"))).toBe(false);
});
