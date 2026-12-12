/**
 * TcsIonAttemptShell — MOCK-FIX-3 minimal block integration: the open block's
 * clock, read-only closed blocks, and the confirmed early move.
 */
/* eslint-disable import/first */ // SUT import must follow jest.mock() setup
import React from "react";
import { act, render, fireEvent } from "@testing-library/react";

const mockGet = jest.fn();
const mockPost = jest.fn();
jest.mock("../../../../lib/api", () => ({
  __esModule: true,
  api: { get: (...args) => mockGet(...args), post: (...args) => mockPost(...args) },
}));

jest.mock("react-router-dom", () => ({
  __esModule: true,
  useNavigate: () => jest.fn(),
  useParams: () => ({ attemptId: "attempt-9" }),
}));

jest.mock("../AnswerSyncIndicator", () => ({ __esModule: true, default: () => null }));

import TcsIonAttemptShell from "../TcsIonAttemptShell";

const q = (id, section_index) => ({
  question_id: id,
  question_text: `Question ${id}`,
  section_index,
  options: [{ id: `${id}a`, option_text: "A" }],
  selected_option_id: null,
});

function state(current, remaining) {
  return {
    id: "attempt-9",
    status: "in_progress",
    template_config: {},
    sections: [],
    questions: [q("q1", 0), q("q2", 1)],
    blocks_locked: true,
    blocks: [
      { block_index: 0, kind: "paper", label: "Paper 1", section_indexes: [0], duration_sec: 600 },
      { block_index: 1, kind: "section", label: "Paper 2", section_indexes: [1], duration_sec: 600 },
    ],
    current_block_index: current,
    current_block_remaining_sec: remaining,
  };
}

beforeEach(() => {
  jest.useFakeTimers();
  mockGet.mockReset();
  mockPost.mockReset();
  mockPost.mockResolvedValue({});
});
afterEach(() => jest.useRealTimers());

test("shows the block clock and moves on only after confirmation", async () => {
  mockGet.mockResolvedValueOnce(state(0, 90)).mockResolvedValue(state(1, 600));
  let utils;
  await act(async () => {
    utils = render(<TcsIonAttemptShell />);
  });
  const { getByTestId, queryByTestId } = utils;
  expect(getByTestId("tcs-block-timer").textContent).toBe("Paper 1 · 1:30");
  fireEvent.click(getByTestId("tcs-next-block"));
  expect(getByTestId("tcs-advance-dialog").textContent).toContain("Unused time is lost");
  await act(async () => {
    fireEvent.click(getByTestId("tcs-advance-confirm"));
  });
  await act(async () => {
    await Promise.resolve();
  });
  const advance = mockPost.mock.calls.filter(([p]) => String(p).endsWith("/blocks/advance"));
  expect(advance).toEqual([["/api/study/mocks/attempts/attempt-9/blocks/advance", { block_index: 0 }]]);
  expect(getByTestId("tcs-question").textContent).toBe("Question q2");
  expect(getByTestId("tcs-block-timer").textContent).toBe("Paper 2 · 10:00");
  expect(queryByTestId("tcs-next-block")).toBeNull();
});
