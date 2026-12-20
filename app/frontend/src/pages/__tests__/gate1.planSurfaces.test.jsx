// GATE-1 — the plan surfaces (Study home plan block, Plan page) and the exam
// drawer's "Syllabus coming soon" label.
import React from "react";
import { MemoryRouter } from "react-router-dom";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";

const mockGet = jest.fn();
const mockPut = jest.fn();
jest.mock("../../lib/api", () => ({
  __esModule: true,
  api: {
    get: (...a) => mockGet(...a),
    post: jest.fn(),
    put: (...a) => mockPut(...a),
    del: jest.fn(),
  },
}));
jest.mock("../../features/study/components/PlanChangeLogCard", () => () => null);
jest.mock("../../features/study/components/PlanByTopic", () => () => null);
jest.mock("../../features/study/components/ExamCycleTimeline", () => () => null);
jest.mock("../../features/study/components/ExamJourneyCard", () => () => null);
jest.mock("../../shared/components/HowItWorksHeaderButton", () => () => null);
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

// Required after the mocks above are registered.
const StudyPlan = require("../StudyPlan").default;
const StudyHome = require("../study/StudyHome").default;

const READY = "11111111-1111-4111-8111-111111111111";
const NOT_READY = "22222222-2222-4222-8222-222222222222";
const EXAMS = [
  { id: READY, slug: "ssc-cgl", name: "SSC CGL", planner_ready: true },
  { id: NOT_READY, slug: "rrb-ntpc", name: "RRB NTPC", planner_ready: false },
];

function prime({ primary = EXAMS[1], plannerReady = false } = {}) {
  mockGet.mockReset();
  mockPut.mockReset();
  mockGet.mockImplementation((path) => {
    if (path === "/api/study/mission-control") {
      return Promise.resolve({ plan: null, today_tasks: [], focus: {} });
    }
    if (path === "/api/study/plan") return Promise.resolve({ plan: null, tasks: [] });
    if (path === "/api/study/exams") return Promise.resolve({ items: EXAMS });
    if (path === "/api/study/target-exam") {
      return Promise.resolve({ selected_exam: { ...primary, is_active: true } });
    }
    if (path === "/api/study/tracked-exams") {
      return Promise.resolve({ items: [], primary_exam_id: primary.id });
    }
    if (path === `/api/study/exams/${primary.slug}/availability`) {
      return Promise.resolve({
        exam: { id: primary.id, slug: primary.slug, name: primary.name },
        planner_ready: plannerReady,
        has_pyqs: true,
        has_mocks: false,
        related_ready: [{ id: READY, slug: "ssc-cgl", name: "SSC CGL" }],
      });
    }
    if (path === "/api/study/self-assessment") {
      return Promise.resolve({
        exam_id: primary.id, calibrated: true, status: "completed", needs_update: false,
        required_subjects: [], items: [], attempts_used: 0,
      });
    }
    if (path.startsWith("/api/study/report-card/history")) return Promise.resolve({ items: [] });
    return Promise.resolve(null);
  });
}

async function renderPlan() {
  await act(async () => {
    render(
      <MemoryRouter>
        <StudyPlan />
      </MemoryRouter>,
    );
  });
}

test("Study home plan block: a not-ready primary exam shows ExamNotReady", async () => {
  prime();
  render(
    <MemoryRouter>
      <StudyHome />
    </MemoryRouter>,
  );
  const el = await screen.findByTestId("exam-not-ready");
  expect(el.textContent).toContain("RRB NTPC");
  expect(screen.queryByTestId("study-home-plan-empty-cta")).toBeNull();
});

test("Study home plan block: a ready exam with no plan keeps 'Create plan'", async () => {
  prime({ primary: EXAMS[0], plannerReady: true });
  render(
    <MemoryRouter>
      <StudyHome />
    </MemoryRouter>,
  );
  expect(await screen.findByTestId("study-home-plan-empty-cta")).toBeTruthy();
  expect(screen.queryByTestId("exam-not-ready")).toBeNull();
});

test("Plan page: a not-ready primary exam shows ExamNotReady, not planner internals", async () => {
  prime();
  await renderPlan();
  const wrap = await screen.findByTestId("study-plan-exam-not-ready");
  await waitFor(() => expect(screen.getByTestId("exam-not-ready")).toBeTruthy());
  expect(wrap.textContent).toContain("We're still building the full syllabus for RRB NTPC");
  expect(document.body.textContent).not.toMatch(/locked topic coverage/i);
});

test("Plan page: 'Set as my primary exam' switches and re-reads the page", async () => {
  prime();
  mockPut.mockResolvedValue({ plan: { created: true } });
  await renderPlan();
  const before = mockGet.mock.calls.filter((c) => c[0] === "/api/study/target-exam").length;
  fireEvent.click(await screen.findByTestId("exam-not-ready-switch-ssc-cgl"));
  await waitFor(() =>
    expect(mockPut).toHaveBeenCalledWith(
      "/api/study/target-exam",
      { exam_id: READY },
      { skipUpgradePrompt: true },
    ),
  );
  await waitFor(() =>
    expect(
      mockGet.mock.calls.filter((c) => c[0] === "/api/study/target-exam").length,
    ).toBeGreaterThan(before),
  );
});

test("Plan page: a ready primary exam shows no ExamNotReady", async () => {
  prime({ primary: EXAMS[0], plannerReady: true });
  await renderPlan();
  await screen.findByTestId("open-exam-selector");
  expect(screen.queryByTestId("study-plan-exam-not-ready")).toBeNull();
});

test("exam drawer: non-ready exams read 'Syllabus coming soon', ready ones do not", async () => {
  prime({ primary: EXAMS[0], plannerReady: true });
  await renderPlan();
  await act(async () => {
    fireEvent.click(await screen.findByTestId("open-exam-selector"));
  });
  await act(async () => {
    fireEvent.click(screen.getByTestId("toggle-other-exams"));
  });
  expect(screen.getByTestId(`exam-option-soon-${NOT_READY}`).textContent).toBe(
    "Syllabus coming soon",
  );
  expect(screen.getByTestId(`exam-option-${NOT_READY}`).textContent).toContain("RRB NTPC");
  expect(screen.queryByTestId(`exam-option-soon-${READY}`)).toBeNull();
  expect(screen.getByTestId(`exam-option-${READY}`).textContent).not.toMatch(/coming soon/i);
  expect(document.body.textContent).not.toMatch(/Not ready yet|Planner not ready/);
});
