import React from "react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { render, screen, within } from "@testing-library/react";
import MockResult from "./MockResult";

jest.mock("../../../lib/api", () => ({ api: { get: jest.fn() } }));
jest.mock("../../../shared/config/env", () => ({ ENABLE_DEMO_DATA: false }));

// MOCK-SIZE-1: a topic / subject test result shows score, time used and the
// accuracy per difficulty band; every other attempt shows no band block.

const BASE = {
  score_percentage: 60,
  total_correct: 6,
  total_wrong: 3,
  time_used_sec: 320,
  avg_time_per_q_sec: 32,
  section_breakdown: [],
  per_question: [],
};

const TOPIC_TEST = {
  ...BASE,
  mode: "topic",
  test_kind: "topic_10",
  difficulty_mix: { target: { easy: 3, medium: 4, hard: 3 }, actual: { easy: 3, medium: 4, hard: 3 } },
  difficulty_breakdown: [
    { band: "easy", questions: 3, correct: 3, wrong: 0, unattempted: 0, accuracy_pct: 100 },
    { band: "medium", questions: 4, correct: 2, wrong: 2, unattempted: 0, accuracy_pct: 50 },
    { band: "hard", questions: 3, correct: 1, wrong: 1, unattempted: 1, accuracy_pct: 50 },
  ],
};

function renderResult(result) {
  const { api } = require("../../../lib/api");
  api.get.mockReset();
  api.get.mockImplementation((path) =>
    path.endsWith("/result") ? Promise.resolve(result) : Promise.resolve({ items: [] }),
  );
  return render(
    <MemoryRouter initialEntries={["/app/study/mocks/attempts/a1/result"]}>
      <Routes>
        <Route path="/app/study/mocks/attempts/:attemptId/result" element={<MockResult />} />
      </Routes>
    </MemoryRouter>,
  );
}

test("a topic test result shows score, time used and accuracy per band", async () => {
  renderResult(TOPIC_TEST);
  const summary = await screen.findByTestId("result-summary");
  expect(summary).toHaveTextContent("Topic test");
  expect(summary).toHaveTextContent("60%");
  expect(summary).toHaveTextContent("5m 20s");

  const block = screen.getByTestId("result-difficulty");
  expect(within(block).getByText("Accuracy by difficulty")).toBeInTheDocument();
  expect(screen.getByTestId("result-difficulty-easy")).toHaveTextContent("Easy100%3 of 3 correct");
  expect(screen.getByTestId("result-difficulty-medium")).toHaveTextContent("Medium50%2 of 4 correct");
  expect(screen.getByTestId("result-difficulty-hard")).toHaveTextContent("Hard50%1 of 3 correct");
});

test("a band with no attempted question shows a dash", async () => {
  renderResult({
    ...TOPIC_TEST,
    test_kind: "subject_25",
    difficulty_breakdown: [
      { band: "easy", questions: 8, correct: 0, wrong: 0, unattempted: 8, accuracy_pct: null },
    ],
  });
  expect(await screen.findByTestId("result-summary")).toHaveTextContent("Subject test");
  expect(screen.getByTestId("result-difficulty-easy")).toHaveTextContent("Easy—0 of 8 correct");
});

test("other mocks show no difficulty block", async () => {
  renderResult({ ...BASE, mode: "short", test_kind: null, difficulty_breakdown: null });
  await screen.findByTestId("result-summary");
  expect(screen.queryByTestId("result-difficulty")).toBeNull();
});
