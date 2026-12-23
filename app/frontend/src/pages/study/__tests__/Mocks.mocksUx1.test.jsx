/**
 * MOCKS-UX-1 — GAP-07 to GAP-10 on /app/study/mocks. (GAP-06 lives with the
 * launcher: mocks/__tests__/GeneratedMockLauncher.test.jsx.)
 */
import React from "react";
import { act, fireEvent, render, screen, within } from "@testing-library/react";

import Mocks, { formatDay, ownTopicText, safeLabel } from "../Mocks";

const mockGet = jest.fn();
const mockPost = jest.fn();
const mockPatch = jest.fn();

jest.mock("../../../shared/config/env", () => ({ __esModule: true, SUBSCRIPTIONS_ENABLED: false }));
jest.mock("../../../lib/api", () => ({
  __esModule: true,
  api: {
    get: (...args) => mockGet(...args),
    post: (...args) => mockPost(...args),
    patch: (...args) => mockPatch(...args),
  },
}));
// The data-layer hook, reduced to its contract: run the action, hand the
// result to onSuccess.
jest.mock("../../../lib/hooks/useApiAction", () => ({
  __esModule: true,
  default: () => ({
    run: async ({ action, onSuccess }) => {
      const out = await action();
      if (onSuccess) onSuccess(out);
      return { ok: true, data: out };
    },
  }),
}));
jest.mock("react-router-dom", () => ({ useNavigate: () => jest.fn() }));
jest.mock("../../../features/exams/TrapDrillLauncher", () => ({ __esModule: true, default: () => null }));
jest.mock("../../../features/exams/OptionInsightsCard", () => ({ __esModule: true, default: () => null }));
jest.mock("../mocks/GeneratedMockLauncher", () => ({ __esModule: true, default: () => null }));

const TOPIC_ID = "11111111-2222-4333-8444-555555555555";
const UUID = /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i;

const PLATFORM = {
  id: "m-plat",
  name: "Phase I full mock",
  exam_slug: "rbi-grade-b",
  exam_name: "RBI Grade B",
  score: 96,
  max_score: 200,
  percentage: 48,
  review_state: "unreviewed",
  trust_level: "platform_verified",
  source_type: "platform_attempt",
  attempted_at: "2026-12-12T06:30:00+00:00",
};
const LOGGED = {
  id: "m-log",
  name: "Coaching test 4",
  exam_slug: "rbi-grade-b-2026",
  exam_name: "RBI Grade B",
  score: 110,
  max_score: 200,
  percentage: 55,
  review_state: "reviewed",
  trust_level: "self_reported",
  source_type: "manual_log",
  attempted_at: "2026-12-03T10:00:00+00:00",
};
const UNNAMED = { ...LOGGED, id: "m-bare", name: "Old test", exam_slug: "typed-anything", exam_name: null };

const EMPTY_ANALYSIS = {
  review_state: "unreviewed",
  subject_breakdown: [],
  weak_topics: [],
  error_patterns: {},
  correction_tasks: [],
};

function wire({ items = [PLATFORM, LOGGED], trend = [], summary = null, analysis = {} } = {}) {
  mockGet.mockImplementation((path) => {
    if (path === "/api/study/mocks")
      return Promise.resolve({ items, trend, stats: summary });
    const m = path.match(/^\/api\/study\/mocks\/([^/]+)\/analysis$/);
    if (m) {
      const mock = items.find((i) => i.id === m[1]);
      return Promise.resolve({ ...EMPTY_ANALYSIS, mock, review_state: mock.review_state, ...(analysis[m[1]] || {}) });
    }
    if (path === "/api/recruitments") return Promise.resolve({ items: [] });
    if (path === "/api/study/target-exam") return Promise.resolve({ selected_exam: null });
    return Promise.resolve({});
  });
}

async function renderPage() {
  await act(async () => {
    render(<Mocks />);
  });
  await screen.findByTestId("mock-analysis");
}

beforeEach(() => {
  mockGet.mockReset();
  mockPost.mockReset();
  mockPatch.mockReset();
});

// ── GAP-07 ─────────────────────────────────────────────────────────────────
test("gap07_each log row shows name, date, exam name, one source pill and the score", async () => {
  wire({ items: [PLATFORM, LOGGED, UNNAMED] });
  await renderPage();

  expect(screen.getByRole("heading", { name: "Your mocks" })).toBeInTheDocument();
  expect(document.body.textContent).not.toMatch(/best \d+%|Mock log/);

  const plat = screen.getByTestId("mock-row-m-plat");
  expect(plat).toHaveTextContent("Phase I full mock");
  expect(within(plat).getByTestId("mock-row-meta-m-plat")).toHaveTextContent("12 Dec · RBI Grade B");
  expect(plat).toHaveTextContent("96/200");
  expect(within(plat).getByText("Taken here")).toBeInTheDocument();
  expect(within(plat).queryByText("Logged by you")).toBeNull();
  expect(within(plat).getByText("unreviewed")).toBeInTheDocument();

  const logged = screen.getByTestId("mock-row-m-log");
  expect(within(logged).getByTestId("mock-row-meta-m-log")).toHaveTextContent("3 Dec · RBI Grade B");
  expect(within(logged).getByText("Logged by you")).toBeInTheDocument();
  expect(within(logged).queryByText("Taken here")).toBeNull();
  expect(within(logged).getByText("reviewed")).toBeInTheDocument();

  // No exam name resolved: the date alone, never the slug.
  expect(screen.getByTestId("mock-row-meta-m-bare").textContent).toBe("3 Dec");
  expect(document.body.textContent).not.toMatch(/rbi-grade-b|typed-anything|Self-Logged|Platform Attempt/);
});

test("gap07_formatDay gives '12 Dec' and nothing for a missing date", () => {
  expect(formatDay("2026-12-12T06:30:00+00:00")).toBe("12 Dec");
  expect(formatDay(null)).toBeNull();
  expect(formatDay("not a date")).toBeNull();
});

// ── GAP-08 ─────────────────────────────────────────────────────────────────
const TREND = [
  { id: "a", name: "A", percentage: 40, mode: "full" },
  { id: "b", name: "B", percentage: 50, mode: "full" },
  { id: "c", name: "C", percentage: 70, mode: "full" },
];

test("gap08_stats and trend are the server's target-exam summary, named in the eyebrow", async () => {
  wire({
    trend: TREND,
    summary: { kind: "full", exam_name: "RBI Grade B", count: 3, average: 53, best: 70, change_since_first: 30 },
  });
  await renderPage();

  const stats = screen.getByTestId("mock-stats");
  expect(within(stats).getByRole("heading", { name: "Full mocks" })).toBeInTheDocument();
  expect(stats).toHaveTextContent("RBI Grade B · 3 mocks");
  expect(stats).toHaveTextContent("Average53%");
  expect(stats).toHaveTextContent("Best70%");
  expect(stats).toHaveTextContent("Change since first+30%");
  expect(screen.getByTestId("mock-score-trend")).toHaveTextContent("RBI Grade B · 3 mocks");
  expect(document.body.textContent).not.toMatch(/Drift|logged mock/);
});

test("gap08_change since first is omitted, not dashed, below three mocks", async () => {
  wire({
    trend: TREND.slice(0, 2),
    summary: { kind: "full", exam_name: "RBI Grade B", count: 2, average: 45, best: 50, change_since_first: null },
  });
  await renderPage();

  const stats = screen.getByTestId("mock-stats");
  expect(stats).toHaveTextContent("RBI Grade B · 2 mocks");
  expect(stats.textContent).not.toMatch(/Change since first|—/);
  expect(document.body.textContent).not.toMatch(/Drift/);
});

test("gap08_with no target-exam mocks the stat row and the trend card are hidden", async () => {
  // Two logged mocks for other exams: the component must not average them.
  wire({ trend: [], summary: null });
  await renderPage();

  expect(screen.queryByTestId("mock-stats")).toBeNull();
  expect(screen.queryByTestId("mock-score-trend")).toBeNull();
  expect(document.body.textContent).not.toMatch(/Average|Best|Drift|Change since first/);
});

test("gap08_one mock reads '1 mock'", async () => {
  wire({
    trend: TREND.slice(0, 1),
    summary: { kind: "full", exam_name: "RBI Grade B", count: 1, average: 40, best: 40, change_since_first: null },
  });
  await renderPage();
  expect(screen.getByTestId("mock-stats")).toHaveTextContent("RBI Grade B · 1 mock");
  expect(screen.getByTestId("mock-stats").textContent).not.toContain("1 mocks");
});

test("gap08_no full mocks shows the topic and subject row, in accuracy, with no chart", async () => {
  wire({
    trend: [],
    summary: { kind: "practice", exam_name: "RBI Grade B", count: 3, average: 60, best: 80, change_since_first: 40 },
  });
  await renderPage();

  const stats = screen.getByTestId("mock-stats");
  expect(within(stats).getByRole("heading", { name: "Topic & subject tests" })).toBeInTheDocument();
  expect(within(stats).queryByRole("heading", { name: "Full mocks" })).toBeNull();
  expect(stats).toHaveTextContent("RBI Grade B · 3 tests");
  expect(stats).toHaveTextContent("Average accuracy60%");
  expect(stats).toHaveTextContent("Best accuracy80%");
  expect(stats).toHaveTextContent("Change since first+40%");
  expect(screen.queryByTestId("mock-score-trend")).toBeNull();
});

// ── GAP-09 ─────────────────────────────────────────────────────────────────
test("gap09_a mock with no breakdown shows one line and the review control, no empty panels", async () => {
  mockPatch.mockResolvedValue({ review_state: "reviewed" });
  wire();
  await renderPage();

  const card = screen.getByTestId("mock-analysis");
  expect(within(card).getByTestId("mock-analysis-empty")).toHaveTextContent(
    "No breakdown for this mock yet. Mark it reviewed and tag your errors to build one.",
  );
  expect(card.textContent).not.toMatch(
    /Subject breakdown|Error patterns|Weak topics|No subject-level|No weak topics|Concept gap|wrong answers tagged/i,
  );
  expect(within(card).queryByTestId("mock-analysis-subjects")).toBeNull();
  expect(within(card).queryByTestId("mock-analysis-errors")).toBeNull();
  expect(within(card).queryByTestId("mock-analysis-weak-topics")).toBeNull();

  await act(async () => {
    fireEvent.click(within(card).getByRole("button", { name: "Mark reviewed" }));
  });
  expect(mockPatch).toHaveBeenCalledWith("/api/study/mocks/m-plat/review-state", { state: "reviewed" });
});

test("gap09_only the panels with data render, and zero rows are left out", async () => {
  wire({
    analysis: {
      "m-plat": {
        subject_breakdown: [
          { subject: "Reasoning", total_questions: 40, correct_answers: 30 },
          { subject: "Empty", total_questions: 0, correct_answers: 0 },
        ],
        error_patterns: { concept: 4, time: 0 },
      },
    },
  });
  await renderPage();

  const card = screen.getByTestId("mock-analysis");
  expect(within(card).queryByTestId("mock-analysis-empty")).toBeNull();
  const subjects = within(card).getByTestId("mock-analysis-subjects");
  expect(subjects).toHaveTextContent("Reasoning");
  expect(subjects).not.toHaveTextContent("Empty");
  const errors = within(card).getByTestId("mock-analysis-errors");
  expect(errors).toHaveTextContent("Concept gap");
  expect(errors.textContent).not.toMatch(/Time pressure|Guesswork|Misread|Calculation/);
  expect(within(card).queryByTestId("mock-analysis-weak-topics")).toBeNull();
});

test("gap09_weak topics alone are enough to render a breakdown", async () => {
  wire({ analysis: { "m-plat": { mock: { ...PLATFORM, weak_topics: ["Monetary policy"] } } } });
  await renderPage();
  const card = screen.getByTestId("mock-analysis");
  expect(within(card).getByTestId("mock-analysis-weak-topics")).toHaveTextContent("Monetary policy");
  expect(within(card).queryByTestId("mock-analysis-subjects")).toBeNull();
  expect(within(card).queryByTestId("mock-analysis-errors")).toBeNull();
});

// ── GAP-10 ─────────────────────────────────────────────────────────────────
const TASKS = [
  { id: "c-named", category: "concept_gap", title: "Close the concept gap", topic: TOPIC_ID, topic_name: "Monetary policy", state: "drafted" },
  { id: "c-none", category: "speed_issue", title: "Work on speed", topic: TOPIC_ID, topic_name: null, state: "drafted" },
  { id: "c-leak", category: "careless", title: "Slow down", topic: TOPIC_ID, topic_name: TOPIC_ID, state: "drafted" },
];

test("gap10_correction tasks show the topic name and never a raw id", async () => {
  wire({ analysis: { "m-plat": { correction_tasks: TASKS } } });
  await renderPage();

  expect(screen.getByTestId("correction-topic-c-named").textContent).toBe("Monetary policy");
  // No name resolved: no topic line. A UUID sent as the name: guarded out.
  expect(screen.queryByTestId("correction-topic-c-none")).toBeNull();
  expect(screen.queryByTestId("correction-topic-c-leak")).toBeNull();
  expect(document.body.textContent).not.toMatch(UUID);
  expect(document.body.textContent).not.toMatch(/topic ·/);
});

test("gap10_the topic name survives adding the task to the plan", async () => {
  // The apply route answers with the bare row: topic id, no resolved name.
  mockPost.mockResolvedValue({ ...TASKS[0], topic_name: null, state: "applied" });
  wire({ analysis: { "m-plat": { correction_tasks: [TASKS[0]] } } });
  await renderPage();

  await act(async () => {
    fireEvent.click(screen.getByRole("button", { name: "Add to plan" }));
  });
  expect(screen.getByText("Added to plan")).toBeInTheDocument();
  expect(screen.getByTestId("correction-topic-c-named").textContent).toBe("Monetary policy");
  expect(document.body.textContent).not.toMatch(UUID);
});

test("gap10_a self-logged topic is the learner's own text: labelled, trimmed, not a link", async () => {
  const long = "Interest rate corridors and liquidity adjustment facility numericals from class";
  const task = (id, text) => ({
    id, category: "concept_gap", title: "Close the concept gap", topic: text, topic_name: text, topic_is_own_label: true, state: "drafted",
  });
  wire({
    items: [LOGGED],
    analysis: { "m-log": { correction_tasks: [task("c-own", "Polity"), task("c-long", long), task("c-url", "https://example.com/polity")] } },
  });
  await renderPage();

  expect(screen.getByTestId("correction-topic-c-own").textContent).toBe("Your topic: Polity");
  const shown = screen.getByTestId("correction-topic-c-long").textContent.replace("Your topic: ", "");
  expect(shown.length).toBeLessThanOrEqual(60);
  expect(shown).toMatch(/…$/);
  expect(long.startsWith(shown.slice(0, -1))).toBe(true);
  const url = screen.getByTestId("correction-topic-c-url");
  expect(url.textContent).toBe("Your topic: https://example.com/polity");
  expect(within(url).queryByRole("link")).toBeNull();
});

test("gap10_ownTopicText keeps 60 characters and shortens 61", () => {
  expect(ownTopicText("a".repeat(60))).toBe("a".repeat(60));
  expect(ownTopicText("a".repeat(61))).toBe(`${"a".repeat(59)}…`);
  expect(ownTopicText("  ")).toBeNull();
  expect(ownTopicText(TOPIC_ID)).toBeNull();
});

test("gap10_safeLabel drops anything carrying a UUID", () => {
  expect(safeLabel("Monetary policy")).toBe("Monetary policy");
  expect(safeLabel(TOPIC_ID)).toBeNull();
  expect(safeLabel(`topic ${TOPIC_ID.toUpperCase()}`)).toBeNull();
  expect(safeLabel("  ")).toBeNull();
  expect(safeLabel(null)).toBeNull();
});
