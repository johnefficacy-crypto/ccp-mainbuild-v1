// PLAN-GUARD-1: the Plan page never leaves a plan-less account without a route
// back, and never swallows a rolled-back exam switch.
import React from "react";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";

const mockGet = jest.fn();
const mockPost = jest.fn();
const mockPut = jest.fn();

jest.mock("../../lib/api", () => ({
  __esModule: true,
  api: {
    get: (...a) => mockGet(...a),
    post: (...a) => mockPost(...a),
    put: (...a) => mockPut(...a),
    del: jest.fn(() => Promise.resolve({})),
  },
}));

jest.mock("../../features/study/components/PlanChangeLogCard", () => () => null);
jest.mock("../../features/study/components/PlanByTopic", () => () => null);
jest.mock("../../features/study/components/ExamCycleTimeline", () => () => null);
jest.mock("../../lib/hooks/useApiAction", () => ({
  __esModule: true,
  default: () => ({
    run: async ({ action }) => {
      try {
        return { ok: true, data: await action() };
      } catch (e) {
        return { ok: false, error: e };
      }
    },
  }),
}));
// The board's own disabled behaviour is covered by PlannerBoard.test.jsx; here
// only what the page tells it.
jest.mock("../../features/study/components/planner-board/PlannerBoard", () => {
  // eslint-disable-next-line global-require
  const PropTypes = require("prop-types");
  function MockBoard({ noPlanMessage }) {
    return <div data-testid="mock-board" data-no-plan={noPlanMessage || ""} />;
  }
  MockBoard.propTypes = { noPlanMessage: PropTypes.string };
  return { __esModule: true, default: MockBoard };
});

// eslint-disable-next-line import/first
import StudyPlan, { switchFailureMessage } from "../StudyPlan";

const EXAM_A = "11111111-1111-4111-8111-111111111111";
const EXAM_B = "22222222-2222-4222-8222-222222222222";

let planResponse;
let calibrated;
let draftResponse;

function primeGet() {
  mockGet.mockReset();
  mockGet.mockImplementation((path) => {
    if (path === "/api/study/plan") return Promise.resolve(planResponse);
    if (path === "/api/study/plan/draft") return Promise.resolve(draftResponse);
    if (path === "/api/study/focus/summary")
      return Promise.resolve({ total_hours_7d: 0, week: [] });
    if (path === "/api/study/weekly-review") return Promise.resolve(null);
    if (path === "/api/study/exams") {
      return Promise.resolve({
        items: [
          { id: EXAM_A, name: "SSC CGL", planner_ready: true },
          { id: EXAM_B, name: "IBPS PO", planner_ready: true },
        ],
      });
    }
    if (path === "/api/study/target-exam") {
      return Promise.resolve({
        selected_exam: { id: EXAM_A, slug: "ssc-cgl", name: "SSC CGL", is_active: true },
      });
    }
    if (path === "/api/study/tracked-exams") {
      return Promise.resolve({ items: [], primary_exam_id: EXAM_A });
    }
    if (path === "/api/study/self-assessment") {
      return Promise.resolve({
        exam_id: null,
        calibrated,
        status: calibrated ? "completed" : "none",
        needs_update: false,
        required_subjects: calibrated ? [] : [{ id: "s1", name: "Quant" }],
        items: [],
        attempts_used: 0,
      });
    }
    return Promise.resolve({});
  });
}

async function renderPage() {
  await act(async () => {
    render(<StudyPlan />);
  });
}

async function openArrange() {
  await act(async () => {
    fireEvent.click(screen.getByText("Arrange"));
  });
  return screen.findByTestId("mock-board");
}

async function pickExamB() {
  await act(async () => {
    fireEvent.click(screen.getByTestId("open-exam-selector"));
  });
  const btn = await screen.findByTestId(`exam-option-${EXAM_B}`);
  await act(async () => {
    fireEvent.click(btn);
  });
}

function rollbackError(reason) {
  const err = new Error("conflict");
  err.status = 409;
  err.code = "plan_regeneration_failed";
  err.data = {
    code: "plan_regeneration_failed",
    reason,
    rolled_back: true,
    target_exam_unchanged: EXAM_A,
  };
  return err;
}

beforeEach(() => {
  planResponse = { plan: null, tasks: [], plan_state: "none" };
  calibrated = true;
  draftResponse = { generated: true, tasks: [], changes: {} };
  primeGet();
  mockPut.mockReset();
  mockPost.mockReset();
  window.history.replaceState({}, "", "/");
});

// ── plan_state "none" ───────────────────────────────────────────────────

test("plan_state none shows a status banner naming the exam, with a Generate button", async () => {
  await renderPage();

  const banner = await screen.findByTestId("no-active-plan-banner");
  expect(banner).toHaveAttribute("role", "status");
  expect(banner).toHaveTextContent("No active plan for SSC CGL.");
  expect(screen.getByTestId("generate-plan-btn")).toHaveTextContent("Generate plan");
});

test("Generate plan runs the existing regenerate path", async () => {
  await renderPage();
  await screen.findByTestId("no-active-plan-banner");

  await act(async () => {
    fireEvent.click(screen.getByTestId("generate-plan-btn"));
  });

  await waitFor(() => expect(mockGet).toHaveBeenCalledWith("/api/study/plan/draft"));
});

test("Generate plan routes to calibration when the user is not calibrated", async () => {
  calibrated = false;
  await renderPage();
  await screen.findByTestId("no-active-plan-banner");
  await openArrange();

  await act(async () => {
    fireEvent.click(screen.getByTestId("generate-plan-btn"));
  });

  // Back on the plan tab, on the calibration step, with words saying why.
  expect(await screen.findByTestId("calibration-gate")).toBeTruthy();
  expect(screen.getByTestId("calibration-gate-heading")).toHaveTextContent(
    "Set your starting point for SSC CGL",
  );
  expect(screen.getByTestId("no-active-plan-hint")).toHaveTextContent(/starting point first/i);
  expect(mockGet).not.toHaveBeenCalledWith("/api/study/plan/draft");
});

test("Generate plan routes to calibration when the planner asks for it", async () => {
  draftResponse = { generated: false, reason: "calibration_required", calibration_required: true };
  await renderPage();
  await screen.findByTestId("no-active-plan-banner");
  const before = mockGet.mock.calls.filter((c) => c[0] === "/api/study/self-assessment").length;

  await act(async () => {
    fireEvent.click(screen.getByTestId("generate-plan-btn"));
  });

  await waitFor(() =>
    expect(
      mockGet.mock.calls.filter((c) => c[0] === "/api/study/self-assessment").length,
    ).toBeGreaterThan(before),
  );
  expect(screen.getByTestId("no-active-plan-hint")).toHaveTextContent(/starting point first/i);
  expect(screen.queryByText("Cannot regenerate right now.")).toBeNull();
});

test("the Arrange board is told there is no plan, with the same message", async () => {
  await renderPage();
  await screen.findByTestId("no-active-plan-banner");

  const boardEl = await openArrange();
  expect(boardEl.getAttribute("data-no-plan")).toBe("No active plan for SSC CGL.");
  // The banner stays visible on Arrange.
  expect(screen.getByTestId("no-active-plan-banner")).toBeTruthy();
});

// ── normal state ────────────────────────────────────────────────────────

test("with an active plan there is no banner and the board is not disabled", async () => {
  planResponse = {
    plan: { id: "p1", theme: "Adaptive weekly plan", day: 3 },
    tasks: [],
    plan_state: "active",
  };
  await renderPage();
  await waitFor(() => expect(mockGet).toHaveBeenCalledWith("/api/study/plan"));

  expect(screen.queryByTestId("no-active-plan-banner")).toBeNull();
  const boardEl = await openArrange();
  expect(boardEl.getAttribute("data-no-plan")).toBe("");
});

test("an older payload without plan_state shows no banner", async () => {
  planResponse = { plan: null, tasks: [] };
  await renderPage();
  await waitFor(() => expect(mockGet).toHaveBeenCalledWith("/api/study/plan"));

  expect(screen.queryByTestId("no-active-plan-banner")).toBeNull();
});

// ── switch rolled back ──────────────────────────────────────────────────

test("409 plan_regeneration_failed shows the reason and that the exam is unchanged", async () => {
  planResponse = { plan: { id: "p1", theme: "Plan" }, tasks: [], plan_state: "active" };
  mockPut.mockRejectedValue(rollbackError("no_locked_coverage"));
  const confirmSpy = jest.spyOn(window, "confirm").mockReturnValue(true);
  await renderPage();
  await pickExamB();

  const alert = await screen.findByTestId("exam-switch-error");
  expect(alert).toHaveAttribute("role", "alert");
  expect(alert).toHaveTextContent(/couldn't switch to IBPS PO/i);
  expect(alert).toHaveTextContent(/syllabus for this exam isn't ready/i);
  expect(alert).toHaveTextContent("Your exam is unchanged — still SSC CGL.");
  // Aspirant copy, never the planner's code.
  expect(alert.textContent).not.toMatch(/no_locked_coverage|plan_regeneration_failed/);
  // Not mistaken for the "replace current plan?" 409, and not retried.
  expect(confirmSpy).not.toHaveBeenCalled();
  expect(mockPut).toHaveBeenCalledTimes(1);
  // The selection did not move.
  expect(screen.getByTestId("selected-exam-chip")).toHaveTextContent("SSC CGL");
  confirmSpy.mockRestore();
});

test("a transient failure reads as retryable and still says the exam is unchanged", async () => {
  mockPut.mockRejectedValue(rollbackError("error"));
  await renderPage();
  await pickExamB();

  const alert = await screen.findByTestId("exam-switch-error");
  expect(alert).toHaveTextContent(/try again shortly/i);
  expect(alert).toHaveTextContent(/Your exam is unchanged/);
});

test("switchFailureMessage never leaks an unmapped reason code", () => {
  const msg = switchFailureMessage("a_reason_nobody_has_seen_yet", "IBPS PO", "SSC CGL");
  expect(msg).not.toMatch(/a_reason_nobody_has_seen_yet/);
  expect(msg).toMatch(/Your exam is unchanged — still SSC CGL\./);
  expect(switchFailureMessage("error")).toMatch(/Your exam is unchanged\.$/);
});

// ── switch committed, calibration next ──────────────────────────────────

test("a switch that needs calibration opens on calibration for the new exam", async () => {
  planResponse = { plan: { id: "p1", theme: "Plan" }, tasks: [], plan_state: "active" };
  mockPut.mockImplementation(() => {
    // From here on the server is on the new exam: uncalibrated, no plan.
    calibrated = false;
    planResponse = { plan: null, tasks: [], plan_state: "none" };
    return Promise.resolve({
      ok: true,
      selected_exam: { id: EXAM_B, slug: "ibps-po", name: "IBPS PO" },
      plan: { created: false, reason: "calibration_required", next: "calibrate" },
    });
  });
  await renderPage();
  await openArrange();
  await pickExamB();

  expect(await screen.findByTestId("calibration-gate-heading")).toHaveTextContent(
    "Set your starting point for IBPS PO",
  );
  expect(screen.queryByTestId("exam-switch-error")).toBeNull();
  // Leaving mid-way still has a route back.
  expect(await screen.findByTestId("no-active-plan-banner")).toHaveTextContent(
    "No active plan for IBPS PO.",
  );
});

// ── rollback that could not be completed ────────────────────────────────

test("an incomplete rollback does not claim the exam is unchanged and the banner recovers", async () => {
  planResponse = { plan: { id: "p1", theme: "Plan" }, tasks: [], plan_state: "active" };
  mockPut.mockImplementation(() => {
    // The server could not reactivate the old plan: old exam, zero active plans.
    planResponse = { plan: null, tasks: [], plan_state: "none" };
    const err = rollbackError("error");
    err.data = {
      ...err.data,
      rolled_back: false,
      failed_steps: ["study_plans.restore"],
    };
    return Promise.reject(err);
  });
  await renderPage();
  await pickExamB();

  const alert = await screen.findByTestId("exam-switch-error");
  expect(alert).toHaveAttribute("role", "alert");
  expect(alert).toHaveTextContent(/couldn't fully undo the change/i);
  expect(alert.textContent).not.toMatch(/unchanged/i);
  expect(alert.textContent).not.toMatch(/study_plans\.restore/);
  // The page re-reads the plan, so the route back appears without a reload.
  const banner = await screen.findByTestId("no-active-plan-banner");
  expect(banner).toHaveTextContent("No active plan for SSC CGL.");
  await act(async () => {
    fireEvent.click(screen.getByTestId("generate-plan-btn"));
  });
  await waitFor(() => expect(mockGet).toHaveBeenCalledWith("/api/study/plan/draft"));
});
