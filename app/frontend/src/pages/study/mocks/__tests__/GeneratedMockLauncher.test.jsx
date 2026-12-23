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

test("a non-ready card shows its reasons in plain words and no start button", async () => {
  wire();
  renderLauncher();
  await screen.findByTestId("mock-mode-full");
  fireEvent.change(screen.getByTestId("generated-mock-exam"), { target: { value: "exam-nabard" } });

  const reasons = await screen.findByTestId("mock-mode-full-reasons");
  expect(reasons).toHaveTextContent("The exam's timing for this paper isn't available yet.");
  expect(screen.queryByTestId("mock-mode-full-start")).toBeNull();
  // Two pool codes collapse into one sentence; no counts leak to the learner.
  const short = screen.getByTestId("mock-mode-short-reasons");
  expect(within(short).getAllByRole("listitem")).toHaveLength(1);
  expect(short).toHaveTextContent("Not enough practice questions for this mock yet.");
  expect(short.textContent).not.toMatch(/\d/);
  expect(screen.queryByTestId("mock-mode-short-start")).toBeNull();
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
  expect(reasonWords(["no_locked_coverage", "missing_structure"])).toEqual([
    "This paper's pattern isn't ready for a mock yet.",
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

test("a not-ready adaptive card shows the server's plain reason and no start", async () => {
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

  const card = await screen.findByTestId("mock-mode-adaptive");
  expect(within(card).getByText("Not available")).toBeInTheDocument();
  expect(within(card).getByTestId("mock-mode-adaptive-reasons")).toHaveTextContent(
    "Answer 12 more questions on this exam (a Short mock is a good start)",
  );
  expect(within(card).queryByTestId("mock-mode-adaptive-start")).toBeNull();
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

// ── PACK-SEL-1: a paper with a choice of sections (SSC JE branches) ─────────

const JE_OPTIONS = {
  exam_id: "exam-je",
  phases: [
    {
      phase_id: "ph-je-1",
      phase_name: "Paper I",
      modes: {
        full: { ...READY, question_count: 200, time_limit_mins: 120 },
        short: { ...READY, question_count: 50, time_limit_mins: 30 },
      },
      elective: {
        group: "branch",
        default_section_id: "s-elec",
        sections: [
          {
            section_id: "s-civil",
            label: "Part-A General Engineering (Civil & Structural)",
            modes: {
              full: { ...READY, question_count: 200, time_limit_mins: 120 },
              short: { ready: false, question_count: 50, time_limit_mins: 30, reasons: ["pool_below_target"] },
            },
          },
          {
            section_id: "s-elec",
            label: "Part-B General Engineering (Electrical)",
            modes: {
              full: { ...READY, question_count: 200, time_limit_mins: 120 },
              short: { ...READY, question_count: 50, time_limit_mins: 30 },
            },
          },
        ],
      },
      topic_sections: SSC_OPTIONS.phases[0].topic_sections,
    },
  ],
};

const JE_TRACKED = { items: [{ id: "exam-je", slug: "ssc-je", name: "SSC JE", is_primary: true }] };

test("a paper without a choice of sections shows no section picker", async () => {
  wire();
  renderLauncher();
  await screen.findByTestId("mock-mode-full");
  expect(screen.queryByTestId("generated-mock-elective")).toBeNull();
  api.post.mockResolvedValue({ attempt_id: "att-0" });
  fireEvent.click(screen.getByTestId("mock-mode-full-start"));
  await screen.findByTestId("attempt-route");
  expect(api.post.mock.calls[0][1]).not.toHaveProperty("elective_section_id");
});

test("the section picker lists the offered sections and opens on the last one used", async () => {
  wire({ tracked: JE_TRACKED, options: { "exam-je": JE_OPTIONS } });
  renderLauncher();
  const select = await screen.findByTestId("generated-mock-elective-select");
  expect(select).toHaveValue("s-elec");
  expect(within(select).getAllByRole("option").map((o) => o.textContent)).toEqual([
    "Part-A General Engineering (Civil & Structural)",
    "Part-B General Engineering (Electrical)",
  ]);
  expect(screen.getByLabelText("Your section for this paper")).toBe(select);
});

test("a full mock starts with the chosen section, and the cards follow the choice", async () => {
  wire({ tracked: JE_TRACKED, options: { "exam-je": JE_OPTIONS } });
  api.post.mockResolvedValue({ attempt_id: "att-je" });
  renderLauncher();
  const select = await screen.findByTestId("generated-mock-elective-select");
  expect(screen.getByTestId("mock-mode-short-start")).toBeInTheDocument();

  fireEvent.change(select, { target: { value: "s-civil" } });
  // Civil's short mock is not ready: its card says so, in plain words.
  expect(screen.queryByTestId("mock-mode-short-start")).toBeNull();
  expect(screen.getByTestId("mock-mode-short-reasons")).toHaveTextContent(
    "Not enough practice questions for this mock yet.",
  );

  fireEvent.click(screen.getByTestId("mock-mode-full-start"));
  await screen.findByTestId("attempt-route");
  expect(api.post).toHaveBeenCalledWith("/api/study/mocks/generated/start", {
    exam_id: "exam-je",
    exam_phase_id: "ph-je-1",
    mode: "full",
    elective_section_id: "s-civil",
  });
});

test("a topic mock on a paper with a choice of sections sends no section choice", async () => {
  wire({ tracked: JE_TRACKED, options: { "exam-je": JE_OPTIONS } });
  api.post.mockResolvedValue({ attempt_id: "att-je-t" });
  renderLauncher();
  await screen.findByTestId("generated-mock-elective-select");
  fireEvent.click(screen.getByTestId("mock-mode-topic-start"));
  await screen.findByTestId("attempt-route");
  expect(api.post.mock.calls[0][1]).toEqual({
    exam_id: "exam-je",
    exam_phase_id: "ph-je-1",
    mode: "topic",
    section_id: "s-quant",
    topic_ids: [],
    question_count: 10,
  });
});

test("no picker when no section of the choice group is ready", async () => {
  const none = {
    ...JE_OPTIONS,
    phases: [
      {
        ...JE_OPTIONS.phases[0],
        modes: { full: { ready: false, question_count: 200, time_limit_mins: 120, reasons: ["thin_mcq_pool"] } },
        elective: { group: "branch", default_section_id: null, sections: [] },
      },
    ],
  };
  wire({ tracked: JE_TRACKED, options: { "exam-je": none } });
  renderLauncher();
  await screen.findByTestId("mock-mode-full-reasons");
  expect(screen.queryByTestId("generated-mock-elective")).toBeNull();
});
