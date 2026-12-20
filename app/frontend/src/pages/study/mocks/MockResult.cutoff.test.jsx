/**
 * CUT-1 — the mock result shows "score vs. last cutoff" above the summary
 * only when the result payload carries `cutoff_compare`.
 */
import React from "react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { render, screen } from "@testing-library/react";
import MockResult from "./MockResult";

jest.mock("../../../lib/api", () => ({ api: { get: jest.fn() } }));
jest.mock("../../../shared/config/env", () => ({ ENABLE_DEMO_DATA: false }));

const BASE = {
  score_raw: 124.5, score_percentage: 62.25, total_correct: 60, total_wrong: 20,
  time_used_sec: 3600, avg_time_per_q_sec: 36, section_breakdown: [], per_question: [],
};
const COMPARE = {
  score: 124.5, max_marks: 200, gap_marks: 14.5, direction: "above",
  note: "Based on last year's cutoff; this year's may differ.",
  cutoff: {
    year: 2024, marks: 110, max_marks: 200, category_used: "obc", category_label: "OBC",
    category_fallback: false, fallback_reason: null, scaled: false, original_marks: 110,
    original_max_marks: 200,
  },
};

function renderWith(result) {
  const { api } = require("../../../lib/api");
  api.get.mockImplementation((url) => Promise.resolve(url.endsWith("/result") ? result : {}));
  render(
    <MemoryRouter initialEntries={["/app/study/mocks/attempts/a1/result"]}>
      <Routes>
        <Route path="/app/study/mocks/attempts/:attemptId/result" element={<MockResult />} />
      </Routes>
    </MemoryRouter>,
  );
}

test("shows the cutoff comparison above the score summary", async () => {
  renderWith({ ...BASE, cutoff_compare: COMPARE });
  const card = await screen.findByTestId("cutoff-compare");
  expect(card).toHaveTextContent("Your score: 124.5 / 200");
  expect(card).toHaveTextContent("You are 14.5 marks above");
  const summary = screen.getByTestId("result-summary");
  // eslint-disable-next-line no-bitwise
  expect(card.compareDocumentPosition(summary) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
});

test("shows nothing when the result has no matching cutoff", async () => {
  renderWith(BASE);
  await screen.findByTestId("result-summary");
  expect(screen.queryByTestId("cutoff-compare")).toBeNull();
});
