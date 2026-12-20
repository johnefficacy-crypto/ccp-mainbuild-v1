// GATE-1 — the shared "syllabus isn't ready" screen, and every study surface
// that can hit the planner-ready gate rendering it instead of a dead end.
import React from "react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";

const mockGet = jest.fn();
const mockPut = jest.fn();
const mockPost = jest.fn();
jest.mock("../../../../lib/api", () => ({
  __esModule: true,
  api: {
    get: (...a) => mockGet(...a),
    put: (...a) => mockPut(...a),
    post: (...a) => mockPost(...a),
    del: jest.fn(),
  },
}));
jest.mock("../../../../shared/config/env", () => ({
  __esModule: true,
  ENABLE_DEMO_DATA: false,
  BACKEND_URL: "http://test.local",
  API_TIMEOUT_MS: 15000,
}));
jest.mock("../../../../pages/study/components/reports", () => ({
  __esModule: true,
  TopicRadarChart: () => null,
}));

// Required after the mocks above are registered.
const { default: ExamNotReady, ExamNotReadyGate, worksTodayLinks } = require("../ExamNotReady");
const ToastProvider = require("../../../../shared/ui/ToastProvider").default;
const TopicPage = require("../../../../pages/study/TopicPage").default;
const Subjects = require("../../../../pages/study/Subjects").default;
const SyllabusRoadmap = require("../../../../pages/study/components/roadmap/SyllabusRoadmap").default;

const TARGET = { id: "e-target", slug: "rrb-ntpc", name: "RRB NTPC", is_active: true };
const RELATED = [
  { id: "e-1", slug: "rrb-group-d", name: "RRB Group D" },
  { id: "e-2", slug: "ssc-cgl", name: "SSC CGL" },
  { id: "e-3", slug: "ibps-po", name: "IBPS PO" },
  { id: "e-4", slug: "sbi-po", name: "SBI PO" },
];
const AVAILABILITY_PATH = "/api/study/exams/rrb-ntpc/availability";

function notReady(overrides = {}) {
  return {
    exam: { id: TARGET.id, slug: TARGET.slug, name: TARGET.name },
    planner_ready: false,
    has_pyqs: false,
    has_mocks: false,
    related_ready: RELATED,
    ...overrides,
  };
}

const conflict = () =>
  Object.assign(new Error("409"), { status: 409, detail: { reason: "not_planner_ready" } });

/** Route the api mock: target exam, availability, and per-test extras. */
function prime({ availability = notReady(), target = TARGET, extra = () => undefined } = {}) {
  mockGet.mockImplementation((path) => {
    const custom = extra(path);
    if (custom !== undefined) return custom;
    if (path === "/api/study/target-exam") return Promise.resolve({ selected_exam: target });
    if (path === AVAILABILITY_PATH) {
      return availability instanceof Error
        ? Promise.reject(availability)
        : Promise.resolve(availability);
    }
    return Promise.reject(Object.assign(new Error("unexpected " + path), { status: 500 }));
  });
}

function renderAt(ui, url = "/here") {
  return render(
    <MemoryRouter initialEntries={[url]}>
      <ToastProvider>
        <Routes>
          <Route path="/app/study/plan" element={<div data-testid="plan-page" />} />
          <Route path="/app/study/topics/:topicId" element={<TopicPage />} />
          <Route path="*" element={ui} />
        </Routes>
      </ToastProvider>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  mockGet.mockReset();
  mockPut.mockReset();
  mockPost.mockReset();
});

describe("ExamNotReady", () => {
  test("names the exam and promises nothing", async () => {
    prime();
    renderAt(<ExamNotReady />);
    const screenEl = await screen.findByTestId("exam-not-ready");
    expect(screenEl.textContent).toContain("We're still building the full syllabus for RRB NTPC");
    expect(mockGet).toHaveBeenCalledWith(AVAILABILITY_PATH);
    expect(screen.queryByRole("button", { name: /notify/i })).toBeNull();
    expect(screenEl.textContent).not.toMatch(/notify|coverage|locked|\b\d{4}\b|by (next|this)|within/i);
  });

  test("content links show only when the exam has that content", async () => {
    prime({ availability: notReady({ has_pyqs: false, has_mocks: false }) });
    const first = renderAt(<ExamNotReady />);
    await screen.findByTestId("exam-not-ready");
    expect(screen.getByTestId("exam-not-ready-link-eligibility").getAttribute("href")).toBe(
      "/app/eligibility/exams",
    );
    expect(screen.getByTestId("exam-not-ready-link-tracker").getAttribute("href")).toBe(
      "/app/eligibility/tracker",
    );
    expect(screen.queryByTestId("exam-not-ready-link-pyqs")).toBeNull();
    expect(screen.queryByTestId("exam-not-ready-link-mocks")).toBeNull();
    first.unmount();

    prime({ availability: notReady({ has_pyqs: true, has_mocks: true }) });
    renderAt(<ExamNotReady />);
    await screen.findByTestId("exam-not-ready");
    expect(screen.getByTestId("exam-not-ready-link-pyqs").getAttribute("href")).toBe(
      "/app/exam-intelligence/exams/rrb-ntpc",
    );
    expect(screen.getByTestId("exam-not-ready-link-mocks").getAttribute("href")).toBe(
      "/app/study/mocks",
    );
  });

  test("worksTodayLinks never offers PYQs without a slug to open", () => {
    const keys = worksTodayLinks({ name: "X" }, { has_pyqs: true, has_mocks: false }).map((l) => l.key);
    expect(keys).toEqual(["eligibility", "tracker"]);
  });

  test("offers at most three ready exams", async () => {
    prime();
    renderAt(<ExamNotReady />);
    await screen.findByTestId("exam-not-ready-related");
    expect(screen.getAllByRole("button", { name: /as my primary exam/ })).toHaveLength(3);
    expect(screen.queryByTestId("exam-not-ready-switch-sbi-po")).toBeNull();
  });

  test("no ready exams: the section is left out", async () => {
    prime({ availability: notReady({ related_ready: [] }) });
    renderAt(<ExamNotReady />);
    await screen.findByTestId("exam-not-ready");
    expect(screen.queryByTestId("exam-not-ready-related")).toBeNull();
  });

  test("'Set as my primary exam' uses the switch flow and opens the plan", async () => {
    prime();
    mockPut.mockResolvedValue({ selected_exam: RELATED[1], plan: { created: true } });
    renderAt(<ExamNotReady />);
    fireEvent.click(await screen.findByTestId("exam-not-ready-switch-ssc-cgl"));
    await waitFor(() => expect(screen.getByTestId("plan-page")).toBeTruthy());
    expect(mockPut).toHaveBeenCalledTimes(1);
    expect(mockPut).toHaveBeenCalledWith(
      "/api/study/target-exam",
      { exam_id: "e-2" },
      { skipUpgradePrompt: true },
    );
  });

  test("an existing plan asks first, then retries with confirm_archive", async () => {
    prime();
    const confirm = jest.spyOn(window, "confirm").mockReturnValue(true);
    mockPut
      .mockRejectedValueOnce(
        Object.assign(new Error("409"), { status: 409, detail: { code: "ACTIVE_PLAN_EXISTS" } }),
      )
      .mockResolvedValueOnce({ plan: { created: true } });
    renderAt(<ExamNotReady />);
    fireEvent.click(await screen.findByTestId("exam-not-ready-switch-ssc-cgl"));
    await waitFor(() => expect(screen.getByTestId("plan-page")).toBeTruthy());
    expect(mockPut.mock.calls[1][0]).toBe("/api/study/target-exam?confirm_archive=true");
    confirm.mockRestore();
  });

  test("a rolled-back switch says so and stays put", async () => {
    prime();
    mockPut.mockRejectedValue(
      Object.assign(new Error("409"), { status: 409, detail: { code: "plan_regeneration_failed" } }),
    );
    renderAt(<ExamNotReady />);
    fireEvent.click(await screen.findByTestId("exam-not-ready-switch-ssc-cgl"));
    expect((await screen.findByTestId("exam-not-ready-switch-error")).textContent).toMatch(
      /Your exam is unchanged/,
    );
    expect(screen.queryByTestId("plan-page")).toBeNull();
    expect(mockPut).toHaveBeenCalledTimes(1);
  });

  test("a failed availability read still renders the screen, claiming nothing", async () => {
    prime({ availability: Object.assign(new Error("boom"), { status: 500 }) });
    renderAt(<ExamNotReady />);
    const el = await screen.findByTestId("exam-not-ready");
    expect(el.textContent).toContain("RRB NTPC");
    expect(screen.queryByTestId("exam-not-ready-link-pyqs")).toBeNull();
    expect(screen.queryByTestId("exam-not-ready-related")).toBeNull();
  });
});

describe("ExamNotReadyGate", () => {
  const child = <div data-testid="normal-empty" />;

  test("not-ready primary exam: the screen replaces the surface's empty state", async () => {
    prime();
    renderAt(<ExamNotReadyGate>{child}</ExamNotReadyGate>);
    expect(await screen.findByTestId("exam-not-ready")).toBeTruthy();
    expect(screen.queryByTestId("normal-empty")).toBeNull();
  });

  test.each([
    ["a ready exam", { availability: notReady({ planner_ready: true }) }],
    ["no primary exam", { target: null }],
    ["unknown readiness", { availability: Object.assign(new Error("x"), { status: 500 }) }],
  ])("%s: the surface keeps its own empty state", async (_name, opts) => {
    prime(opts);
    renderAt(<ExamNotReadyGate>{child}</ExamNotReadyGate>);
    expect(await screen.findByTestId("normal-empty")).toBeTruthy();
    expect(screen.queryByTestId("exam-not-ready")).toBeNull();
  });
});

describe("study surfaces behind the planner-ready gate", () => {
  test("Topic page: 409 not_planner_ready renders ExamNotReady", async () => {
    prime({ extra: (path) => (path.endsWith("/note") ? Promise.reject(conflict()) : undefined) });
    renderAt(<div />, "/app/study/topics/t-1");
    expect(await screen.findByTestId("exam-not-ready")).toBeTruthy();
    expect(screen.getByTestId("topic-page-not-ready")).toBeTruthy();
    expect(screen.queryByTestId("topic-page-not-found")).toBeNull();
    expect(screen.queryByTestId("topic-page-error")).toBeNull();
  });

  test("Roadmap: 409 not_planner_ready renders ExamNotReady for the primary exam", async () => {
    prime({
      extra: (path) =>
        path.startsWith("/api/study/progress/roadmap") ? Promise.reject(conflict()) : undefined,
    });
    renderAt(<SyllabusRoadmap />);
    const el = await screen.findByTestId("exam-not-ready");
    expect(el.textContent).toContain("RRB NTPC");
    expect(screen.queryByTestId("roadmap-error")).toBeNull();
  });

  test("Subjects: an empty hub for a not-ready exam renders ExamNotReady", async () => {
    prime({
      extra: (path) =>
        path === "/api/study/subjects" ? Promise.resolve({ items: [], count: 0 }) : undefined,
    });
    renderAt(<Subjects />);
    expect(await screen.findByTestId("exam-not-ready")).toBeTruthy();
    expect(screen.queryByText("No subjects yet")).toBeNull();
  });

  test("Subjects: an empty hub for a ready exam keeps 'No subjects yet'", async () => {
    prime({
      availability: notReady({ planner_ready: true }),
      extra: (path) =>
        path === "/api/study/subjects" ? Promise.resolve({ items: [], count: 0 }) : undefined,
    });
    renderAt(<Subjects />);
    expect(await screen.findByText("No subjects yet")).toBeTruthy();
    expect(screen.queryByTestId("exam-not-ready")).toBeNull();
  });
});
