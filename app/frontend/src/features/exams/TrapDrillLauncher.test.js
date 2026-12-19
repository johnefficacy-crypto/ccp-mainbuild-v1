import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { api } from "../../lib/api";
import TrapDrillLauncher from "./TrapDrillLauncher";

jest.mock("../../lib/api", () => {
  const get = jest.fn();
  const post = jest.fn(() => Promise.resolve({}));
  return { __esModule: true, api: { get, post } };
});

jest.mock("../../shared/ui/core", () => {
  const actual = jest.requireActual("../../shared/ui/core");
  const toast = { success: jest.fn(), error: jest.fn() };
  return { ...actual, useToast: () => toast };
});

const EMPTY_STREAK = {
  current_streak_days: 0,
  longest_streak_days: 0,
  drills_this_week: 0,
  total_attempts: 0,
};

const ATTEMPT = {
  attempt_id: "att-1",
  status: "in_progress",
  presentation_mode: "practise",
  duration_sec: 0,
  questions: [
    {
      question_id: "bq1",
      question_text: "Consider the following…",
      options: [
        { id: "bo1", option_text: "1 only", display_order: 1 },
        { id: "bo2", option_text: "2 only", display_order: 2 },
      ],
      checked: false,
      time_spent_sec: 0,
    },
  ],
};

function _routeMock(streak = EMPTY_STREAK, seed = 4242) {
  api.get.mockImplementation((path) => {
    if (path.endsWith("/trap-drill/streak")) return Promise.resolve(streak);
    if (path === "/api/study/mocks/attempts/att-1") return Promise.resolve(ATTEMPT);
    return Promise.resolve({});
  });
  api.post.mockImplementation((path) => {
    if (path.endsWith("/trap-drill/start")) {
      return Promise.resolve({ attempt_id: "att-1", question_count: 1, drill_seed: seed });
    }
    return Promise.resolve({});
  });
}

beforeEach(() => {
  // Reset the URL between tests so deep-link state doesn't bleed.
  window.history.replaceState({}, "", "/");
});

afterEach(() => {
  api.get.mockReset();
  api.post.mockClear();
});

test("renders nothing without an exam slug", () => {
  _routeMock();
  const { container } = render(<TrapDrillLauncher examSlug={null} />);
  expect(container.firstChild).toBeNull();
});

test("renders launcher card with default size in heading", async () => {
  _routeMock();
  render(<TrapDrillLauncher examSlug="upsc-cse" />);
  expect(screen.getByTestId("trap-drill-launcher")).toBeTruthy();
  expect(screen.getByText(/Run a 5-question trap-awareness drill/)).toBeTruthy();
  // Streak fetch fires on mount; let it resolve before the test ends.
  await waitFor(() =>
    expect(api.get).toHaveBeenCalledWith(
      "/api/exam-intelligence/exams/upsc-cse/trap-drill/streak"
    )
  );
});

test("clicking Start drill starts a practice attempt and opens it in the practice shell", async () => {
  _routeMock();
  render(<TrapDrillLauncher examSlug="upsc-cse" topicId="t1" size={3} />);
  fireEvent.click(screen.getByTestId("trap-drill-start"));
  await waitFor(() => screen.getByTestId("trap-drill-shell"));
  expect(api.post).toHaveBeenCalledWith(
    "/api/exam-intelligence/exams/upsc-cse/trap-drill/start",
    { topic_id: "t1", size: 3, seed: null }
  );
  expect(api.get).toHaveBeenCalledWith("/api/study/mocks/attempts/att-1");
  // The shell, not a client-side grader: the question has a Check button.
  expect(screen.getByTestId("trap-drill-stem")).toHaveTextContent("Consider the following");
});

test("renders streak badge when current_streak_days > 0", async () => {
  _routeMock({
    current_streak_days: 4,
    longest_streak_days: 6,
    drills_this_week: 3,
    total_attempts: 19,
  });
  render(<TrapDrillLauncher examSlug="upsc-cse" />);
  await waitFor(() => screen.getByTestId("trap-drill-streak"));
  expect(screen.getByText(/4-day streak/)).toBeTruthy();
  expect(screen.getByText(/3 this week/)).toBeTruthy();
});

test("topicId in props mentions the scoping in body copy", async () => {
  _routeMock();
  render(<TrapDrillLauncher examSlug="upsc-cse" topicId="t-polity" />);
  await waitFor(() => screen.getByTestId("trap-drill-launcher"));
  expect(screen.getByText(/Scoped to the topic you've selected above/i)).toBeTruthy();
});

test("?drill_seed=N in URL auto-opens the modal and forwards the seed", async () => {
  window.history.replaceState({}, "", "/?drill_seed=99");
  _routeMock(EMPTY_STREAK, 99);
  render(<TrapDrillLauncher examSlug="upsc-cse" />);
  await waitFor(() => screen.getByTestId("trap-drill-modal"));
  await waitFor(() =>
    expect(api.post).toHaveBeenCalledWith(
      "/api/exam-intelligence/exams/upsc-cse/trap-drill/start",
      { topic_id: null, size: 5, seed: 99 }
    )
  );
});
