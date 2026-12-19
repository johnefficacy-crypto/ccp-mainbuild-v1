import React from "react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import ToastProvider from "../../../shared/ui/ToastProvider";
import MockResult from "./MockResult";
import { correctionWhy } from "./useAttemptCorrections";

jest.mock("../../../lib/api", () => ({ api: { get: jest.fn(), post: jest.fn() } }));
// MockResult → useAttemptCorrections → useApiCollection reads shared/config/env.
jest.mock("../../../shared/config/env", () => ({ ENABLE_DEMO_DATA: false }));
// recharts' ResponsiveContainer needs ResizeObserver (absent in jsdom).
jest.mock("../components/reports/SectionBreakdownBars", () => ({
  __esModule: true,
  default: () => <div data-testid="section-breakdown-mock" />,
}));

const RESULT = {
  score_percentage: 50,
  total_correct: 1,
  total_wrong: 2,
  time_used_sec: 120,
  avg_time_per_q_sec: 24,
  section_breakdown: [{ section_index: 0, section_name: "Quant", correct: 1, wrong: 2, unattempted: 0 }],
};

const DRAFTS = [
  {
    id: "c-1",
    category: "concept_gap",
    title: "Concept drill",
    topic_name: "Percentages",
    question_count: 3,
    state: "drafted",
    created_by_attempt: true,
  },
];

function mockApi(corrections) {
  const { api } = require("../../../lib/api");
  api.get.mockImplementation((url) => {
    if (url.endsWith("/result")) return Promise.resolve(RESULT);
    if (url.endsWith("/correction-tasks")) return Promise.resolve({ items: corrections });
    return Promise.resolve({});
  });
  api.post.mockImplementation((url) => Promise.resolve({ id: "c-1", state: url.endsWith("/apply") ? "applied" : "dismissed" }));
  return api;
}

function renderResult() {
  return render(
    <ToastProvider>
      <MemoryRouter initialEntries={["/app/study/mocks/attempts/att-1/result"]}>
        <Routes>
          <Route path="/app/study/mocks/attempts/:attemptId/result" element={<MockResult />} />
        </Routes>
      </MemoryRouter>
    </ToastProvider>,
  );
}

afterEach(() => jest.clearAllMocks());

test("drafts render below the section breakdown with both buttons", async () => {
  const api = mockApi(DRAFTS);
  renderResult();
  const section = await screen.findByTestId("result-corrections");
  const bars = screen.getByTestId("section-breakdown-mock");
  // rendered below the section breakdown
  expect(bars.compareDocumentPosition(section) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  expect(api.get).toHaveBeenCalledWith("/api/study/mocks/attempts/att-1/correction-tasks");
  expect(section.textContent).toContain("Concept drill");
  expect(section.textContent).toContain("3 wrong in Percentages: concept gap");
  expect(screen.getByRole("button", { name: "Add to plan" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "Dismiss" })).toBeTruthy();
});

test('"Add to plan" calls the apply endpoint and the card shows "Added"', async () => {
  const api = mockApi(DRAFTS);
  renderResult();
  fireEvent.click(await screen.findByRole("button", { name: "Add to plan" }));
  await waitFor(() => expect(screen.getByTestId("correction-accepted").textContent).toBe("Added"));
  expect(api.post).toHaveBeenCalledWith("/api/study/mocks/correction-tasks/c-1/apply");
  expect(screen.queryByRole("button", { name: "Add to plan" })).toBeNull();
});

test('"Dismiss" calls the dismiss endpoint and removes the card', async () => {
  const api = mockApi(DRAFTS);
  renderResult();
  fireEvent.click(await screen.findByRole("button", { name: "Dismiss" }));
  expect(api.post).toHaveBeenCalledWith("/api/study/mocks/correction-tasks/c-1/dismiss");
  await waitFor(() => expect(screen.queryByTestId("result-corrections")).toBeNull());
});

test("no drafts → no corrections section", async () => {
  mockApi([]);
  renderResult();
  await screen.findByTestId("result-page");
  await waitFor(() => {
    const { api } = require("../../../lib/api");
    expect(api.get).toHaveBeenCalledWith("/api/study/mocks/attempts/att-1/correction-tasks");
  });
  expect(screen.queryByTestId("result-corrections")).toBeNull();
});

test("why line wording", () => {
  expect(correctionWhy({ category: "concept_gap", topic_name: "Percentages", question_count: 3 })).toBe(
    "3 wrong in Percentages: concept gap",
  );
  expect(correctionWhy({ category: "speed_issue", topic_name: "Ratio", question_count: 4 })).toBe(
    "4 unanswered in Ratio: ran out of time",
  );
  expect(correctionWhy({ category: "option_trap", topic_name: null, question_count: 0 })).toBe(
    "Recurring option traps",
  );
});
