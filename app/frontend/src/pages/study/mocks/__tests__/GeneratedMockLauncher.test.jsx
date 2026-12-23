import React from "react";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";

import { api } from "../../../../lib/api";
import Mocks from "../../Mocks";
import GeneratedMockLauncher, { reasonWords } from "../GeneratedMockLauncher";

// PLAN-GATE-1: the launcher reads the subscription flag; off here, as on main.
jest.mock("../../../../shared/config/env", () => ({ __esModule: true, SUBSCRIPTIONS_ENABLED: false }));
jest.mock("../../../../lib/api", () => {
  const get = jest.fn();
  const post = jest.fn();
  return { __esModule: true, api: { get, post } };
});

const TRACKED = {
  items: [
    { id: "exam-ssc", slug: "ssc-cgl", name: "SSC CGL", is_primary: true },
    { id: "exam-nabard", slug: "nabard-grade-a", name: "NABARD Grade A", is_primary: false },
  ],
  primary_exam_id: "exam-ssc",
};

const READY = { ready: true, reasons: [] };

const SSC_OPTIONS = {
  exam_id: "exam-ssc",
  phases: [
    {
      phase_id: "ph-1",
      phase_name: "Tier I",
      modes: {
        full: { ...READY, question_count: 100, time_limit_mins: 60 },
        short: { ...READY, question_count: 25, time_limit_mins: 17 },
      },
      topic_sections: [
        {
          section_id: "s-quant",
          label: "Quantitative Aptitude",
          subject_ids: ["subj-quant"],
          usable: 120,
          time_per_question_secs: 36,
          time_limit_mins_by_count: { 10: 6, 20: 12, 30: 18 },
          question_counts: [10, 20, 30],
          ready: true,
          reasons: [],
          topics: [
            { id: "t-pct", name: "Percentages" },
            { id: "t-ratio", name: "Ratio" },
          ],
        },
      ],
    },
  ],
};

const NOT_READY_OPTIONS = {
  exam_id: "exam-nabard",
  phases: [
    {
      phase_id: "ph-2",
      phase_name: "Phase II",
      modes: {
        full: { ready: false, question_count: 50, time_limit_mins: null, reasons: ["duration_missing"] },
        short: { ready: false, question_count: 13, time_limit_mins: null, reasons: ["pool_below_target", "thin_mcq_pool"] },
      },
      topic_sections: [],
    },
  ],
};

function wire({ tracked = TRACKED, options = { "exam-ssc": SSC_OPTIONS, "exam-nabard": NOT_READY_OPTIONS } } = {}) {
  api.get.mockImplementation((path) => {
    if (path === "/api/study/tracked-exams") return Promise.resolve(tracked);
    const m = path.match(/^\/api\/study\/mocks\/generated\/options\?exam_id=(.+)$/);
    if (m) return Promise.resolve(options[decodeURIComponent(m[1])]);
    if (path === "/api/study/mocks") return Promise.resolve({ items: [], trend: [] });
    if (path === "/api/study/target-exam") return Promise.resolve({ selected_exam: null });
    return Promise.resolve({});
  });
}

function renderLauncher() {
  return render(
    <MemoryRouter initialEntries={["/app/study/mocks"]}>
      <Routes>
        <Route path="/app/study/mocks" element={<GeneratedMockLauncher />} />
        <Route
          path="/app/study/mocks/attempts/:id"
          element={<div data-testid="attempt-route">attempt</div>}
        />
      </Routes>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  api.get.mockReset();
  api.post.mockReset();
});

test("the mocks page no longer offers the IBPS template mock", async () => {
  wire();
  render(
    <MemoryRouter>
      <Mocks />
    </MemoryRouter>,
  );
  await screen.findByTestId("generated-mock-modes");
  expect(screen.queryByTestId("start-ibps-mock-btn")).toBeNull();
  expect(screen.queryByText(/IBPS PO Prelims/)).toBeNull();
});

test("the first tracked exam's mock options render", async () => {
  wire();
  renderLauncher();

  const full = await screen.findByTestId("mock-mode-full");
  expect(api.get).toHaveBeenCalledWith("/api/study/mocks/generated/options?exam_id=exam-ssc");
  expect(within(full).getByTestId("mock-mode-full-facts")).toHaveTextContent("100 questions · 1 h");
  expect(screen.getByTestId("mock-mode-short-facts")).toHaveTextContent("25 questions · 17 min");
  expect(screen.getByTestId("mock-mode-topic-facts")).toHaveTextContent("10 questions · 6 min");
  expect(screen.getByTestId("generated-mock-exam")).toHaveValue("exam-ssc");
});

// MOCKS-UX-1 D1 (GAP-06): an option that cannot start is not a card.
test("gap06_an exam with nothing ready collapses to one line, with no cards or reasons", async () => {
  wire();
  renderLauncher();
  await screen.findByTestId("mock-mode-full");
  fireEvent.change(screen.getByTestId("generated-mock-exam"), { target: { value: "exam-nabard" } });

  const line = await screen.findByTestId("generated-mock-unavailable");
  expect(line).toHaveTextContent("Full mocks for NABARD Grade A aren't available yet.");
  const launcher = screen.getByTestId("generated-mock-launcher");
  expect(launcher.textContent).not.toMatch(/Not available|timing|marking|Not enough|\d/);
  expect(screen.queryByTestId("generated-mock-modes")).toBeNull();
  expect(screen.queryByTestId("mock-mode-full")).toBeNull();
  expect(screen.queryByTestId("mock-mode-short")).toBeNull();
  expect(screen.queryByTestId("mock-mode-full-reasons")).toBeNull();
  expect(within(launcher).queryAllByRole("button")).toHaveLength(0);
  // The other tracked exam does have mocks, so the way back to it stays.
  fireEvent.change(screen.getByTestId("generated-mock-exam"), { target: { value: "exam-ssc" } });
  expect(await screen.findByTestId("mock-mode-full-start")).toBeInTheDocument();
});

test("gap06_with one tracked exam and nothing ready the launcher is the line alone", async () => {
  wire({
    tracked: { items: [{ id: "exam-nabard", slug: "nabard-grade-a", name: "NABARD Grade A" }] },
  });
  renderLauncher();
  const line = await screen.findByTestId("generated-mock-unavailable");
  expect(screen.getByTestId("generated-mock-launcher").textContent).toBe(line.textContent);
  expect(screen.queryByTestId("generated-mock-exam")).toBeNull();
});

test("gap06_only the ready options of a stage render", async () => {
  const phase = SSC_OPTIONS.phases[0];
  wire({
    options: {
      "exam-ssc": {
        ...SSC_OPTIONS,
        phases: [
          {
            ...phase,
            modes: {
              full: { ready: false, question_count: 100, time_limit_mins: null, reasons: ["duration_missing"] },
              short: phase.modes.short,
              adaptive: {
                ready: false,
                question_count: 25,
                time_limit_mins: 17,
                reasons: ["adaptive_cold_start"],
                message: "Answer 12 more questions on this exam (a Short mock is a good start)",
              },
            },
            topic_sections: [
              { ...phase.topic_sections[0], section_id: "s-thin", label: "Reasoning", ready: false, reasons: ["pool_below_target"] },
              phase.topic_sections[0],
            ],
          },
          { phase_id: "ph-dead", phase_name: "Tier II", modes: { full: { ready: false, reasons: ["marks_missing"] } }, topic_sections: [] },
        ],
      },
    },
  });
  renderLauncher();

  const modes = await screen.findByTestId("generated-mock-modes");
  expect(screen.getByTestId("mock-mode-short-start")).toBeInTheDocument();
  expect(screen.queryByTestId("mock-mode-full")).toBeNull();
  expect(screen.queryByTestId("mock-mode-adaptive")).toBeNull();
  expect(modes.textContent).not.toMatch(/Not available|Answer 12 more|isn't available/);
  // The topic card offers the ready section only, and it can start.
  const sections = within(screen.getByTestId("topic-mock-section")).getAllByRole("option");
  expect(sections.map((o) => o.textContent)).toEqual(["Quantitative Aptitude"]);
  expect(screen.getByTestId("mock-mode-topic-start")).toBeInTheDocument();
  // A stage with nothing ready is not offered as a choice.
  expect(screen.queryByTestId("generated-mock-phase")).toBeNull();
});

test("starting a mock posts the mode and opens the attempt", async () => {
  wire();
  api.post.mockResolvedValue({ attempt_id: "att-1", outcome: "ready" });
  renderLauncher();

  fireEvent.click(await screen.findByTestId("mock-mode-short-start"));
  await screen.findByTestId("attempt-route");
  expect(api.post).toHaveBeenCalledWith("/api/study/mocks/generated/start", {
    exam_id: "exam-ssc",
    exam_phase_id: "ph-1",
    mode: "short",
  });
});

test("a topic mock sends the section, topics and question count", async () => {
  wire();
  api.post.mockResolvedValue({ attempt_id: "att-2", outcome: "ready" });
  renderLauncher();

  await screen.findByTestId("mock-mode-topic");
  fireEvent.click(screen.getByLabelText("Percentages"));
  fireEvent.click(screen.getByLabelText("20"));
  expect(screen.getByTestId("mock-mode-topic-facts")).toHaveTextContent("20 questions · 12 min");
  fireEvent.click(screen.getByTestId("mock-mode-topic-start"));

  await screen.findByTestId("attempt-route");
  expect(api.post).toHaveBeenCalledWith("/api/study/mocks/generated/start", {
    exam_id: "exam-ssc",
    exam_phase_id: "ph-1",
    mode: "topic",
    section_id: "s-quant",
    topic_ids: ["t-pct"],
    question_count: 20,
  });
});

test("an active-attempt conflict shows the existing message", async () => {
  wire();
  api.post.mockRejectedValue({ status: 409, data: { detail: "active attempt already exists" } });
  renderLauncher();

  fireEvent.click(await screen.findByTestId("mock-mode-full-start"));
  expect(await screen.findByTestId("generated-mock-error")).toHaveTextContent(
    "You already have an active attempt for this mock. Please complete or abandon it first.",
  );
  expect(screen.queryByTestId("attempt-route")).toBeNull();
});

test("a not-ready 409 at start explains why in plain words", async () => {
  wire();
  api.post.mockRejectedValue({
    status: 409,
    data: {
      detail: {
        outcome: "thin_bank",
        sections: [{ section_id: "s-quant", target: 20, usable: 12, reasons: ["pool_below_target"] }],
        time_reasons: [],
      },
    },
  });
  renderLauncher();

  fireEvent.click(await screen.findByTestId("mock-mode-topic-start"));
  const reasons = await screen.findByTestId("generated-mock-start-reasons");
  expect(reasons).toHaveTextContent("Not enough practice questions for this mock yet.");
  expect(reasons.textContent).not.toMatch(/12|20/);
});

test("without a tracked exam it points to the study plan", async () => {
  wire({ tracked: { items: [], primary_exam_id: null } });
  renderLauncher();
  expect(await screen.findByTestId("generated-mock-no-exam")).toHaveTextContent(
    "Track an exam in your study plan",
  );
  await waitFor(() =>
    expect(api.get.mock.calls.some(([p]) => String(p).includes("/generated/options"))).toBe(false),
  );
});

test("reasonWords maps unknown codes to one plain fallback", () => {
  expect(reasonWords(["missing_structure", "no_sections"])).toEqual([
    "This paper's pattern isn't ready for a mock yet.",
  ]);
});

test("reasonWords words missing coverage and written-only phases (INV-MOCK-READY-01 D1)", () => {
  expect(reasonWords(["no_locked_coverage", "pool_below_target"])).toEqual([
    "Not enough practice questions for this mock yet.",
  ]);
  expect(reasonWords(["no_objective_sections"])).toEqual([
    "This paper has only written answers, so it can't be mocked here.",
  ]);
});

test("a retired tracked exam is not offered", async () => {
  wire({
    tracked: {
      items: [
        { id: "exam-old", slug: "old-exam", name: "Retired Exam", is_active: false },
        ...TRACKED.items,
      ],
      primary_exam_id: "exam-old",
    },
  });
  renderLauncher();

  await screen.findByTestId("mock-mode-full");
  expect(screen.getByTestId("generated-mock-exam")).toHaveValue("exam-ssc");
  expect(screen.queryByText("Retired Exam")).toBeNull();
  expect(api.get).not.toHaveBeenCalledWith("/api/study/mocks/generated/options?exam_id=exam-old");
});

test("the topic card shows the server's limit for each size, not a client estimate", async () => {
  wire({
    options: {
      "exam-ssc": {
        ...SSC_OPTIONS,
        phases: [
          {
            ...SSC_OPTIONS.phases[0],
            topic_sections: [
              // 0.1 s rounding would put 30 × 42.9 s at 22 min; the server says 21.
              { ...SSC_OPTIONS.phases[0].topic_sections[0], time_per_question_secs: 42.9,
                time_limit_mins_by_count: { 10: 8, 20: 15, 30: 21 } },
            ],
          },
        ],
      },
    },
  });
  renderLauncher();
  await screen.findByTestId("mock-mode-topic");
  fireEvent.click(screen.getByLabelText("30"));
  expect(screen.getByTestId("mock-mode-topic-facts")).toHaveTextContent("30 questions · 21 min");
});

// ── ADAPT-1: the adaptive card ───────────────────────────────────────────────

function withAdaptive(adaptive) {
  return {
    ...SSC_OPTIONS,
    phases: [{ ...SSC_OPTIONS.phases[0], modes: { ...SSC_OPTIONS.phases[0].modes, adaptive } }],
  };
}

test("a ready adaptive card starts an adaptive mock", async () => {
  wire({
    options: {
      "exam-ssc": withAdaptive({ ...READY, question_count: 25, time_limit_mins: 17, answers_needed: 0, message: "" }),
    },
  });
  api.post.mockResolvedValue({ attempt_id: "att-3", outcome: "ready" });
  renderLauncher();

  const card = await screen.findByTestId("mock-mode-adaptive");
  expect(within(card).getByTestId("mock-mode-adaptive-facts")).toHaveTextContent("25 questions · 17 min");
  fireEvent.click(within(card).getByTestId("mock-mode-adaptive-start"));
  await screen.findByTestId("attempt-route");
  expect(api.post).toHaveBeenCalledWith("/api/study/mocks/generated/start", {
    exam_id: "exam-ssc",
    exam_phase_id: "ph-1",
    mode: "adaptive",
  });
});

test("gap06_a not-ready adaptive option is not rendered", async () => {
  wire({
    options: {
      "exam-ssc": withAdaptive({
        ready: false,
        question_count: 25,
        time_limit_mins: 17,
        reasons: ["adaptive_cold_start"],
        answers_needed: 12,
        message: "Answer 12 more questions on this exam (a Short mock is a good start)",
      }),
    },
  });
  renderLauncher();

  await screen.findByTestId("mock-mode-full");
  expect(screen.queryByTestId("mock-mode-adaptive")).toBeNull();
  expect(screen.queryByText("Not available")).toBeNull();
  expect(screen.queryByText(/Answer 12 more/)).toBeNull();
});

test("no adaptive card when the options carry no adaptive mode", async () => {
  wire();
  renderLauncher();
  await screen.findByTestId("mock-mode-full");
  expect(screen.queryByTestId("mock-mode-adaptive")).toBeNull();
});

test("a refused adaptive start shows the server message", async () => {
  wire({
    options: {
      "exam-ssc": withAdaptive({ ...READY, question_count: 25, time_limit_mins: 17 }),
    },
  });
  api.post.mockRejectedValue({
    status: 409,
    data: {
      detail: {
        outcome: "blocked",
        reasons: ["adaptive_no_eligible_section"],
        message: "Not enough questions per topic for this exam yet",
      },
    },
  });
  renderLauncher();
  fireEvent.click(await screen.findByTestId("mock-mode-adaptive-start"));
  expect(await screen.findByTestId("generated-mock-error")).toHaveTextContent(
    "Not enough questions per topic for this exam yet",
  );
});
