/**
 * MockAttemptShell — TIME-1 per-question active time.
 *
 * Active seconds accrue only while a question is current and the tab is
 * visible; they pause on switch / tab hidden, resume (accumulating) on revisit,
 * are seeded from the server on resume, and are sent as `time_spent_sec` with
 * every answer save. The save sequence continues above the stored one.
 */
import React from "react";
import { act, render, fireEvent } from "@testing-library/react";

jest.mock("../attemptEventBus", () => ({
  __esModule: true,
  eventBus: {
    init: jest.fn(),
    destroy: jest.fn(),
    enqueue: jest.fn(),
    setCurrentQuestionId: jest.fn(),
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

jest.mock("react-router-dom", () => ({
  __esModule: true,
  useNavigate: () => jest.fn(),
  useParams: () => ({ attemptId: "attempt-123" }),
}));

const mockQueueSave = jest.fn();
const mockSeedSeq = jest.fn();
jest.mock("../useAnswerSync", () => ({
  __esModule: true,
  SYNC: { UNSAVED: "unsaved", SAVING: "saving", SAVED: "saved", RETRYING: "retrying", FAILED: "failed" },
  default: () => ({
    queueSave: (...a) => mockQueueSave(...a),
    seedSeq: (...a) => mockSeedSeq(...a),
    flushMany: jest.fn(() => Promise.resolve()),
    retryNow: jest.fn(),
    retryAllFailed: jest.fn(),
    hasUnsynced: false,
    pendingCount: 0,
    failedCount: 0,
    syncStates: {},
  }),
}));

jest.mock("../AnswerSyncIndicator", () => ({ __esModule: true, default: () => null }));

import MockAttemptShell from "../MockAttemptShell";

function question(id, extra = {}) {
  return {
    question_id: id,
    question_text: `Question ${id}`,
    section_index: 0,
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

function attempt(questions) {
  return {
    id: "attempt-123",
    status: "in_progress",
    template_name: "Test Exam",
    time_remaining_sec: null, // untimed: no countdown interval in the way
    duration_sec: 3600,
    current_section_index: 0,
    section_locks_enabled: false,
    template_config: {},
    questions,
  };
}

let visibility = "visible";
beforeAll(() => {
  Object.defineProperty(document, "visibilityState", {
    configurable: true,
    get: () => visibility,
  });
});

beforeEach(() => {
  jest.useFakeTimers();
  jest.setSystemTime(new Date("2026-12-08T10:00:00Z"));
  visibility = "visible";
  mockQueueSave.mockReset();
  mockSeedSeq.mockReset();
  mockPost.mockReset();
  mockPost.mockResolvedValue({});
});

afterEach(() => {
  jest.useRealTimers();
});

async function mount(data) {
  mockGet.mockReset();
  mockGet.mockResolvedValue(data);
  let utils;
  await act(async () => {
    utils = render(<MockAttemptShell />);
  });
  return utils;
}

async function advance(ms) {
  await act(async () => {
    jest.advanceTimersByTime(ms);
  });
}

function setVisibility(v) {
  visibility = v;
  act(() => {
    document.dispatchEvent(new Event("visibilitychange"));
  });
}

function lastSaveFor(qid) {
  const calls = mockQueueSave.mock.calls.filter(([id]) => id === qid);
  return calls.length ? calls[calls.length - 1][1] : null;
}

test("active time accumulates on one question and is sent with the save", async () => {
  const { getByTestId } = await mount(attempt([question("q1"), question("q2")]));
  await advance(5_000);
  fireEvent.click(getByTestId("attempt-option-0"));
  expect(lastSaveFor("q1").time_spent_sec).toBe(5);
  await advance(3_000);
  fireEvent.click(getByTestId("attempt-option-1"));
  expect(lastSaveFor("q1").time_spent_sec).toBe(8);
});

test("pauses on switch and tab hidden; resumes on revisit", async () => {
  const { getByTestId } = await mount(attempt([question("q1"), question("q2")]));
  await advance(4_000);
  // Navigating away sends q1's time and stops its clock.
  fireEvent.click(getByTestId("attempt-nav-1"));
  expect(lastSaveFor("q1").time_spent_sec).toBe(4);

  await advance(3_000);
  setVisibility("hidden");
  await advance(60_000); // hidden: must not count
  setVisibility("visible");
  await advance(2_000);
  fireEvent.click(getByTestId("attempt-option-0"));
  expect(lastSaveFor("q2").time_spent_sec).toBe(5);

  // Back to q1: resumes from 4 s, q2 time does not leak into it.
  fireEvent.click(getByTestId("attempt-nav-0"));
  await advance(6_000);
  fireEvent.click(getByTestId("attempt-option-0"));
  expect(lastSaveFor("q1").time_spent_sec).toBe(10);
});

test("resume seeds recorded time and continues above the stored save sequence", async () => {
  const { getByTestId } = await mount(
    attempt([question("q1", { time_spent_sec: 20, client_seq: 7 }), question("q2", { client_seq: 3 })]),
  );
  expect(mockSeedSeq).toHaveBeenCalledWith(7);
  await advance(2_000);
  fireEvent.click(getByTestId("attempt-option-0"));
  expect(lastSaveFor("q1").time_spent_sec).toBe(22);
});
