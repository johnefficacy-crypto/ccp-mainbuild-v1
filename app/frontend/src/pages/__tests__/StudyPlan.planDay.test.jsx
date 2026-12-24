/**
 * PLANDAY-1 — the Plan page's today list reads as a day. These are the
 * page-level guards: the status controls still hit the endpoint they hit
 * before, the day header's total agrees with the sittings, and the
 * PLAN-GUARD-1 banner and PLAN-UX-1 auto-refresh notice are undisturbed.
 */
import React from "react";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";

const mockGet = jest.fn();
const mockPost = jest.fn();
const mockPut = jest.fn();
const mockDel = jest.fn();

jest.mock("../../lib/api", () => ({
  __esModule: true,
  api: {
    get: (...a) => mockGet(...a),
    post: (...a) => mockPost(...a),
    put: (...a) => mockPut(...a),
    del: (...a) => mockDel(...a),
  },
}));

jest.mock("../../features/study/components/PlanByTopic", () => () => null);
jest.mock("../../features/study/components/ExamCycleTimeline", () => () => null);

// eslint-disable-next-line import/first
import StudyPlan from "../StudyPlan";

const EXAM_ID = "11111111-1111-4111-8111-111111111111";
const WHY = "This task comes from your active study plan and focuses on Puzzles.";

const TASKS = [
  ["t1", "Reasoning", "Puzzles"],
  ["t2", "Quantitative Aptitude", "Percentage"],
  ["t3", "Reasoning", "Seating Arrangement"],
  ["t4", "English", "Reading Comprehension"],
  ["t5", "Financial Awareness", "Banking Terms"],
  ["t6", "Quantitative Aptitude", "Simple Interest"],
  ["t7", "Reasoning", "Syllogism"],
  ["t8", "English", "Cloze Test"],
].map(([id, subject, topic]) => ({
  id, subject, topic,
  title: `${topic} · Concept learning`,
  time: "Today", duration: null, done: false, status: "planned",
  task_type: "concept_learning", planned_minutes: 25,
  why_this_task_summary: WHY,
}));

function primeGet(planResponse) {
  mockGet.mockReset();
  mockGet.mockImplementation((path) => {
    if (path === "/api/study/plan") return Promise.resolve(planResponse);
    if (path === "/api/study/plan/preferences") return Promise.resolve({ auto_regenerate: true });
    if (path === "/api/study/focus/summary") return Promise.resolve({ total_hours_7d: 0, week: [] });
    if (path === "/api/study/weekly-review") return Promise.resolve(null);
    if (path === "/api/study/exams") {
      return Promise.resolve({ items: [{ id: EXAM_ID, name: "SSC CGL", planner_ready: true }] });
    }
    if (path === "/api/study/target-exam") {
      return Promise.resolve({
        selected_exam: { id: EXAM_ID, slug: "ssc-cgl", name: "SSC CGL", is_active: true },
      });
    }
    if (path === "/api/study/tracked-exams") {
      return Promise.resolve({
        items: [
          { id: EXAM_ID, slug: "ssc-cgl", name: "SSC CGL", is_active: true, planner_ready: true, is_primary: true },
        ],
        primary_exam_id: EXAM_ID,
      });
    }
    if (path === "/api/study/self-assessment") {
      return Promise.resolve({
        exam_id: EXAM_ID, calibrated: true, status: "completed",
        needs_update: false, required_subjects: [], items: [], attempts_used: 0,
      });
    }
    return Promise.resolve({});
  });
}

const activePlan = (lastRefresh = null) => ({
  plan: { id: "p1", theme: "Adaptive weekly plan", last_refresh: lastRefresh },
  tasks: TASKS,
  plan_state: "active",
});

beforeEach(() => {
  window.localStorage.clear();
  mockPut.mockResolvedValue({});
  mockPost.mockResolvedValue({});
});

afterEach(() => {
  [mockGet, mockPost, mockPut, mockDel].forEach((m) => m.mockReset());
});

test("the day header keeps its count and total, and the sittings add up to it", async () => {
  primeGet(activePlan());
  render(<StudyPlan />);
  const section = await screen.findByTestId("today-section");
  await within(section).findByTestId("task-row-t1");
  expect(within(section).getByRole("heading", { level: 2 })).toHaveTextContent("8 blocks today · 3h 20m");
  expect(within(section).getByText("0/8 done")).toBeInTheDocument();
  const sittings = within(section).getAllByRole("heading", { level: 3 });
  expect(sittings.length).toBeLessThanOrEqual(3);
  const total = sittings
    .map((h) => /(?:(\d+)h)? ?(?:(\d+)m)?$/.exec(h.textContent.trim()))
    .reduce((s, m) => s + Number(m[1] || 0) * 60 + Number(m[2] || 0), 0);
  expect(total).toBe(200);
  // The boilerplate sentence no longer repeats down the page.
  expect(screen.queryByText(WHY)).toBeNull();
  expect(within(section).getByTestId("go-arrange-btn")).toBeInTheDocument();
});

test("status controls still PUT /api/study/tasks/:id with the same body", async () => {
  primeGet(activePlan());
  render(<StudyPlan />);
  const row = within(await screen.findByTestId("task-row-t3"));

  fireEvent.click(row.getByRole("button", { name: "Skip" }));
  await waitFor(() => expect(mockPut).toHaveBeenCalledWith("/api/study/tasks/t3", { status: "skipped" }));

  fireEvent.click(within(screen.getByTestId("task-row-t4")).getByRole("button", { name: "In progress" }));
  await waitFor(() => expect(mockPut).toHaveBeenCalledWith("/api/study/tasks/t4", { status: "in_progress" }));

  fireEvent.click(within(screen.getByTestId("task-row-t5")).getByRole("button", { name: "Mark missed" }));
  await waitFor(() => expect(mockPut).toHaveBeenCalledWith("/api/study/tasks/t5", { status: "missed" }));

  fireEvent.click(within(screen.getByTestId("task-row-t1")).getByRole("button", { name: "Mark task complete" }));
  await waitFor(() => expect(mockPut).toHaveBeenCalledWith("/api/study/tasks/t1", { status: "completed" }));

  expect(mockPut.mock.calls.every(([path]) => path.startsWith("/api/study/tasks/"))).toBe(true);
});

test("grouping by subject on the page does not change what a control sends", async () => {
  primeGet(activePlan());
  render(<StudyPlan />);
  await screen.findByTestId("task-row-t1");
  fireEvent.click(screen.getByTestId("today-view-toggle"));
  fireEvent.click(within(screen.getByTestId("task-row-t7")).getByRole("button", { name: "Skip" }));
  await waitFor(() => expect(mockPut).toHaveBeenCalledWith("/api/study/tasks/t7", { status: "skipped" }));
});

test("plan_state 'none' still shows the no-active-plan banner and no today rows", async () => {
  primeGet({ plan: null, tasks: [], plan_state: "none" });
  render(<StudyPlan />);
  const banner = await screen.findByTestId("no-active-plan-banner");
  expect(within(banner).getByTestId("generate-plan-btn")).toBeInTheDocument();
  expect(screen.queryByTestId("today-list")).toBeNull();
  expect(screen.queryByTestId(/^task-row-/)).toBeNull();
});

test("the auto-refresh notice still renders above today's list", async () => {
  primeGet(activePlan({ trigger: "scheduled", at: new Date().toISOString() }));
  render(<StudyPlan />);
  await screen.findByTestId("task-row-t1");
  const notice = screen.queryByTestId("auto-refresh-notice");
  expect(notice).not.toBeNull();
  expect(notice).toHaveTextContent("Auto-refreshed today · arranged tasks kept");
  expect(
    notice.compareDocumentPosition(screen.getByTestId("today-section")) & Node.DOCUMENT_POSITION_FOLLOWING,
  ).toBeTruthy();
});
