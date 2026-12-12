/**
 * MockAttemptShell — MOCK-FIX-3 locked timing blocks.
 *
 * The server freezes a block plan (paper / section / phase) and owns every
 * transition. The shell shows the open block's clock, keeps closed blocks
 * read-only and upcoming ones unreachable, confirms an early move ("unused time
 * is lost"), and re-reads state when a block expires or a save comes back 409
 * block_closed. The real useAnswerSync runs here so the 409 path is exercised.
 */
/* eslint-disable import/first */ // SUT import must follow jest.mock() setup
import React from "react";
import { act, render, fireEvent } from "@testing-library/react";

jest.mock("../attemptEventBus", () => ({
  __esModule: true,
  eventBus: {
    init: jest.fn(),
    destroy: jest.fn(),
    enqueue: jest.fn(),
    setCurrentQuestionId: jest.fn(),
    markSubmitFlush: jest.fn(),
    flushAndWait: jest.fn(() => Promise.resolve(true)),
  },
}));

const mockGet = jest.fn();
const mockPost = jest.fn();
jest.mock("../../../../lib/api", () => ({
  __esModule: true,
  api: { get: (...args) => mockGet(...args), post: (...args) => mockPost(...args) },
}));

jest.mock("../../../../shared/config/env", () => ({
  __esModule: true,
  BACKEND_URL: "https://api.example.test/",
}));

jest.mock("../../../../lib/supabase", () => ({
  __esModule: true,
  supabase: { auth: { getSession: () => Promise.resolve({ data: { session: null } }) } },
}));

const mockNavigate = jest.fn();
jest.mock("react-router-dom", () => ({
  __esModule: true,
  Link: ({ children }) => children,
  useNavigate: () => mockNavigate,
  useParams: () => ({ attemptId: "attempt-123" }),
}));

jest.mock("../AnswerSyncIndicator", () => ({ __esModule: true, default: () => null }));

import MockAttemptShell from "../MockAttemptShell";
import { blockOfQuestion } from "../timingBlocks";

function question(id, section_index, extra = {}) {
  return {
    question_id: id,
    question_text: `Question ${id}`,
    section_index,
    marks: 1,
    negative_marks: 0,
    options: [
      { id: `${id}a`, option_index: "A", option_text: "Option A" },
      { id: `${id}b`, option_index: "B", option_text: "Option B" },
    ],
    selected_option_id: null,
    is_marked_for_review: false,
    ...extra,
  };
}

const QUESTIONS = [question("q1", 0), question("q2", 1), question("q3", 2)];

function blocks(current) {
  const status = (i) => (i < current ? "closed" : i === current ? "current" : "upcoming");
  return [
    { block_index: 0, kind: "paper", label: "Paper 1", section_indexes: [0, 1], duration_sec: 960, status: status(0) },
    { block_index: 1, kind: "section", label: "Paper 2", section_indexes: [2], duration_sec: 660, status: status(1) },
  ];
}

function lockedAttempt({ current = 0, remaining = 120, total = 780, questions = QUESTIONS } = {}) {
  return {
    id: "attempt-123",
    status: "in_progress",
    template_name: "SEBI Grade A — Phase I",
    time_remaining_sec: total,
    duration_sec: 1620,
    current_section_index: 0,
    section_locks_enabled: false,
    template_config: {},
    questions,
    blocks_locked: true,
    blocks: blocks(current),
    current_block_index: current,
    current_block_remaining_sec: remaining,
  };
}

beforeEach(() => {
  jest.useFakeTimers();
  mockGet.mockReset();
  mockPost.mockReset();
  mockPost.mockResolvedValue({});
  mockNavigate.mockReset();
});

afterEach(() => {
  jest.useRealTimers();
});

async function mount(...states) {
  states.forEach((s) => mockGet.mockResolvedValueOnce(s));
  mockGet.mockResolvedValue(states[states.length - 1]);
  let utils;
  await act(async () => {
    utils = render(<MockAttemptShell />);
  });
  return utils;
}

async function flush(ms = 0) {
  await act(async () => {
    jest.advanceTimersByTime(ms);
  });
  await act(async () => {
    await Promise.resolve();
  });
}

const advanceCalls = () => mockPost.mock.calls.filter(([p]) => String(p).endsWith("/blocks/advance"));
const answerCalls = (qid) =>
  mockPost.mock.calls.filter(([p, body]) => String(p).endsWith("/answer") && (!qid || body?.question_id === qid));

test("blockOfQuestion maps a frozen section_index to its block", () => {
  expect(blockOfQuestion(blocks(0), { section_index: 1 })).toBe(0);
  expect(blockOfQuestion(blocks(0), { section_index: 2 })).toBe(1);
  expect(blockOfQuestion(blocks(0), { section_index: 9 })).toBeNull();
  expect(blockOfQuestion(null, { section_index: 0 })).toBeNull();
});

test("the header timer shows the open block's remaining time and label", async () => {
  const { getByTestId } = await mount(lockedAttempt({ remaining: 125 }));
  const timer = getByTestId("attempt-timer");
  expect(timer.textContent).toBe("2:05");
  expect(timer.getAttribute("data-scope")).toBe("block");
  expect(getByTestId("attempt-block-label").textContent).toBe("Paper 1 · 1 of 2");
  await flush(1000);
  expect(getByTestId("attempt-timer").textContent).toBe("2:04");
});

test("an unlocked attempt keeps the overall timer", async () => {
  const unlocked = { ...lockedAttempt(), blocks_locked: false, current_block_remaining_sec: null, time_remaining_sec: 300 };
  const { getByTestId, queryByTestId } = await mount(unlocked);
  expect(getByTestId("attempt-timer").textContent).toBe("5:00");
  expect(getByTestId("attempt-timer").getAttribute("data-scope")).toBe("attempt");
  expect(queryByTestId("attempt-block-label")).toBeNull();
});

test("upcoming blocks are unreachable from the palette", async () => {
  const { getByTestId } = await mount(lockedAttempt());
  expect(getByTestId("attempt-nav-1").disabled).toBe(false);
  expect(getByTestId("attempt-nav-2").disabled).toBe(true);
});

test("Next asks for confirmation (unused time is lost) and Stay keeps the block", async () => {
  const { getByTestId, queryByTestId } = await mount(lockedAttempt());
  await act(async () => {
    fireEvent.click(getByTestId("attempt-save-next"));        // q1 → q2, same block
  });
  expect(queryByTestId("attempt-next-block")).not.toBeNull();
  expect(getByTestId("attempt-next-block").textContent).toContain("Next section");
  fireEvent.click(getByTestId("attempt-next-block"));
  const dialog = getByTestId("attempt-advance-dialog");
  expect(dialog.textContent).toContain("Move to Paper 2?");
  expect(dialog.textContent).toContain("Unused time is lost");
  fireEvent.click(getByTestId("attempt-advance-cancel"));
  expect(queryByTestId("attempt-advance-dialog")).toBeNull();
  expect(advanceCalls()).toHaveLength(0);
});

test("confirming moves on through the server and lands on the next block", async () => {
  const { getByTestId } = await mount(lockedAttempt(), lockedAttempt({ current: 1, remaining: 660, total: 660 }));
  await act(async () => {
    fireEvent.click(getByTestId("attempt-save-next"));
  });
  fireEvent.click(getByTestId("attempt-next-block"));
  await act(async () => {
    fireEvent.click(getByTestId("attempt-advance-confirm"));
  });
  await flush();
  expect(advanceCalls()).toHaveLength(1);
  expect(advanceCalls()[0][1]).toEqual({ block_index: 0 });
  expect(getByTestId("attempt-question-body").textContent).toContain("Question q3");
  expect(getByTestId("attempt-block-label").textContent).toBe("Paper 2 · 2 of 2");
  expect(getByTestId("attempt-timer").textContent).toBe("11:00");
});

test("Save & Next across the block boundary opens the confirmation instead of moving", async () => {
  const { getByTestId } = await mount(lockedAttempt({ questions: [question("q2", 1), question("q3", 2)] }));
  // q2 is the last question of block 0; the footer offers Next section.
  expect(() => getByTestId("attempt-next-block")).not.toThrow();
  fireEvent.keyDown(window, { key: "ArrowRight" });
  expect(getByTestId("attempt-advance-dialog")).toBeTruthy();
  expect(getByTestId("attempt-question-body").textContent).toContain("Question q2");
});

test("a closed block is read-only: no option change, no save", async () => {
  const { getByTestId } = await mount(lockedAttempt({ current: 1, remaining: 600 }));
  // Resume lands on the open block's first question.
  expect(getByTestId("attempt-question-body").textContent).toContain("Question q3");
  fireEvent.click(getByTestId("attempt-nav-0"));
  expect(getByTestId("attempt-question-body").textContent).toContain("Question q1");
  expect(getByTestId("attempt-block-readonly").textContent).toContain("This paper is closed");
  expect(getByTestId("attempt-option-0").disabled).toBe(true);
  fireEvent.click(getByTestId("attempt-option-0"));
  fireEvent.keyDown(window, { key: "1" });
  await flush(1000);
  // Leaving q3 flushes its dwell (open block); nothing is ever sent for q1.
  expect(answerCalls("q1")).toHaveLength(0);
  expect(getByTestId("attempt-option-0").getAttribute("aria-pressed")).toBe("false");
});

test("resume restores the open block from the server", async () => {
  const { getByTestId } = await mount(lockedAttempt({ current: 1, remaining: 42 }));
  expect(getByTestId("attempt-question-body").textContent).toContain("Question q3");
  expect(getByTestId("attempt-timer").textContent).toBe("0:42");
  expect(getByTestId("attempt-nav-2").disabled).toBe(false);
});

test("a 409 block_closed save re-reads state, moves to the new block and keeps saved answers", async () => {
  const saved = [question("q1", 0, { selected_option_id: "q1b" }), question("q2", 1), question("q3", 2)];
  const { getByTestId } = await mount(
    lockedAttempt(),
    lockedAttempt({ current: 1, remaining: 600, questions: saved }),
  );
  const err = Object.assign(new Error("closed"), {
    status: 409,
    detail: { code: "block_closed", current_block_index: 1 },
  });
  mockPost.mockImplementation((path) => (String(path).endsWith("/answer") ? Promise.reject(err) : Promise.resolve({})));
  fireEvent.click(getByTestId("attempt-option-0"));            // q1 → A, locally
  await flush(700);                                            // debounce fires → 409
  await flush();
  expect(answerCalls()).toHaveLength(1);
  expect(getByTestId("attempt-block-notice").textContent).toContain("Paper 1 has closed");
  expect(getByTestId("attempt-question-body").textContent).toContain("Question q3");
  // The server's saved answer for q1 wins over the refused local change.
  fireEvent.click(getByTestId("attempt-nav-0"));
  expect(getByTestId("attempt-option-1").getAttribute("aria-pressed")).toBe("true");
  expect(getByTestId("attempt-option-0").getAttribute("aria-pressed")).toBe("false");
  // A refused save is not a failed save: once the open block's dwell save
  // lands, submit is not blocked.
  await flush(700);
  await flush();
  expect(getByTestId("attempt-submit").disabled).toBe(false);
});

test("when the block clock hits 0 the shell re-reads and shows a notice", async () => {
  const { getByTestId } = await mount(lockedAttempt({ remaining: 2 }), lockedAttempt({ current: 1, remaining: 660, total: 660 }));
  await flush(1000);
  await flush(1000);
  await flush();
  expect(mockGet).toHaveBeenCalledTimes(2);
  expect(getByTestId("attempt-block-notice").textContent).toContain("Time's up for Paper 1");
  expect(getByTestId("attempt-question-body").textContent).toContain("Question q3");
  expect(getByTestId("attempt-timer").textContent).toBe("11:00");
});

test("when the last block's clock hits 0 the attempt is submitted", async () => {
  await mount(lockedAttempt({ current: 1, remaining: 1, total: 1 }));
  await flush(1000);
  await flush();
  await flush();
  const submits = mockPost.mock.calls.filter(([p]) => String(p).endsWith("/submit"));
  expect(submits).toHaveLength(1);
});

test("TIME-1: no active time accrues on a closed block's question", async () => {
  jest.setSystemTime(new Date("2026-12-12T10:00:00Z"));
  const { getByTestId } = await mount(lockedAttempt({ current: 1, remaining: 600 }));
  await flush(5000);                                           // 5 s on q3 (open block)
  fireEvent.click(getByTestId("attempt-nav-0"));               // q1, closed: read-only
  await flush(10000);
  fireEvent.click(getByTestId("attempt-nav-2"));               // back to q3
  fireEvent.click(getByTestId("attempt-option-1"));
  await flush(700);
  await flush();
  const q3 = answerCalls("q3");
  expect(q3[q3.length - 1][1].time_spent_sec).toBe(5);
  expect(answerCalls("q1")).toHaveLength(0);
});
