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
          time_per_question_secs: 36,
          ready: true,
          reasons: [],
          subject_test: {
            kind: "subject_25", question_count: 25, time_limit_mins: 15,
            available: 120, ready: true, reasons: [], recent_scores: [],
          },
          topics: [
            {
              id: "t-pct", name: "Percentages", kind: "topic_10", question_count: 10,
              time_limit_mins: 6, available: 40, ready: true, reasons: [],
              recent_scores: [
                { attempt_id: "a3", score_pct: 72, submitted_at: "2026-12-20T10:00:00+00:00" },
                { attempt_id: "a2", score_pct: 61.4, submitted_at: "2026-12-14T10:00:00+00:00" },
                { attempt_id: "a1", score_pct: 55, submitted_at: "2026-12-02T10:00:00+00:00" },
              ],
            },
            {
              id: "t-ratio", name: "Ratio", kind: "topic_10", question_count: 10,
              time_limit_mins: 6, available: 7, ready: false, reasons: ["needs_10"],
              recent_scores: [],
            },
          ],
        },
        {
          section_id: "s-eng",
          label: "English Comprehension",
          subject_ids: ["subj-eng"],
          time_per_question_secs: 36,
          ready: false,
          reasons: [],
          subject_test: {
            kind: "subject_25", question_count: 25, time_limit_mins: 15,
            available: 18, ready: false, reasons: ["needs_25"], recent_scores: [],
          },
          topics: [],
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
  expect(screen.getByTestId("mock-mode-topic-facts")).toHaveTextContent("Subject test · 25 questions · 15 min");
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
  const sections = within(screen.getByTestId("fixed-test-section")).getAllByRole("option");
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

// ── MOCK-SIZE-1: the subject (25) and topic (10) tests ───────────────────────

function pickTest(value) {
  fireEvent.change(screen.getByTestId("fixed-test-pick"), { target: { value } });
}

test("the picker offers the whole subject or one topic, and nothing else", async () => {
  wire();
  renderLauncher();
  const card = await screen.findByTestId("mock-mode-topic");
  const options = within(screen.getByTestId("fixed-test-pick")).getAllByRole("option");
  expect(options.map((o) => o.textContent)).toEqual([
    "Whole subject · 25 questions",
    "Percentages · 10 questions",
    "Ratio · 10 questions",
  ]);
  // The free-form length and the multi-topic picker are gone.
  expect(within(card).queryAllByRole("checkbox")).toHaveLength(0);
  expect(within(card).queryAllByRole("radio")).toHaveLength(0);
});

test("a subject test sends the section and its kind", async () => {
  wire();
  api.post.mockResolvedValue({ attempt_id: "att-2", outcome: "ready" });
  renderLauncher();

  await screen.findByTestId("mock-mode-topic");
  expect(screen.getByTestId("mock-mode-topic-start")).toHaveTextContent("Start subject test");
  fireEvent.click(screen.getByTestId("mock-mode-topic-start"));

  await screen.findByTestId("attempt-route");
  expect(api.post).toHaveBeenCalledWith("/api/study/mocks/generated/start", {
    exam_id: "exam-ssc",
    exam_phase_id: "ph-1",
    mode: "topic",
    section_id: "s-quant",
    test_kind: "subject_25",
  });
});

test("a topic test sends the section, its kind and the one topic", async () => {
  wire();
  api.post.mockResolvedValue({ attempt_id: "att-2", outcome: "ready" });
  renderLauncher();

  await screen.findByTestId("mock-mode-topic");
  pickTest("t-pct");
  expect(screen.getByTestId("mock-mode-topic-facts")).toHaveTextContent("Topic test · 10 questions · 6 min");
  fireEvent.click(screen.getByTestId("mock-mode-topic-start"));

  await screen.findByTestId("attempt-route");
  expect(api.post).toHaveBeenCalledWith("/api/study/mocks/generated/start", {
    exam_id: "exam-ssc",
    exam_phase_id: "ph-1",
    mode: "topic",
    section_id: "s-quant",
    test_kind: "topic_10",
    topic_id: "t-pct",
  });
});

test("a topic below 10 questions is not offered and says how many there are", async () => {
  wire();
  renderLauncher();
  await screen.findByTestId("mock-mode-topic");
  pickTest("t-ratio");

  expect(screen.getByTestId("fixed-test-needs")).toHaveTextContent("Needs 10 questions — 7 available.");
  expect(screen.getByTestId("fixed-test-practice-link")).toHaveAttribute("href", "/app/study/topics/t-ratio");
  expect(screen.queryByTestId("mock-mode-topic-start")).toBeNull();
  expect(within(screen.getByTestId("mock-mode-topic")).getByText("Not available")).toBeInTheDocument();
});

test("a subject below 25 questions is not offered and points to topic practice", async () => {
  wire();
  renderLauncher();
  await screen.findByTestId("mock-mode-topic");
  fireEvent.change(screen.getByTestId("fixed-test-section"), { target: { value: "s-eng" } });

  expect(screen.getByTestId("fixed-test-needs")).toHaveTextContent("Needs 25 questions — 18 available.");
  expect(screen.getByTestId("fixed-test-practice-link")).toHaveAttribute("href", "/app/study/subjects");
  expect(screen.queryByTestId("mock-mode-topic-start")).toBeNull();
});

test("the card shows the last three scores for the chosen subject or topic", async () => {
  wire();
  renderLauncher();
  await screen.findByTestId("mock-mode-topic");
  // No subject-test history yet.
  expect(screen.queryByTestId("fixed-test-scores")).toBeNull();

  pickTest("t-pct");
  const scores = screen.getByTestId("fixed-test-scores");
  expect(scores).toHaveTextContent("Your last 3 scores");
  const items = within(scores).getAllByRole("listitem");
  expect(items.map((li) => li.textContent)).toEqual(["72% · 20 Dec", "61% · 14 Dec", "55% · 2 Dec"]);
});

test("changing the subject resets the picker to the whole subject", async () => {
  wire();
  renderLauncher();
  await screen.findByTestId("mock-mode-topic");
  pickTest("t-pct");
  fireEvent.change(screen.getByTestId("fixed-test-section"), { target: { value: "s-eng" } });
  expect(screen.getByTestId("fixed-test-pick")).toHaveValue("");
  expect(screen.getByTestId("mock-mode-topic-facts")).toHaveTextContent("Subject test · 25 questions");
});

// MOCKS-UX-1 D1: blocked for a reason other than the question count.
test("a subject whose marking is missing is not in the card, and alone it leaves no card", async () => {
  const section = {
    ...SSC_OPTIONS.phases[0].topic_sections[0],
    ready: false,
    reasons: ["negative_marking_missing"],
    subject_test: {
      ...SSC_OPTIONS.phases[0].topic_sections[0].subject_test,
      ready: false,
      reasons: ["negative_marking_missing"],
    },
  };
  wire({
    options: {
      "exam-ssc": { ...SSC_OPTIONS, phases: [{ ...SSC_OPTIONS.phases[0], topic_sections: [section] }] },
    },
  });
  renderLauncher();
  await screen.findByTestId("mock-mode-full");
  expect(screen.queryByTestId("mock-mode-topic")).toBeNull();
  expect(screen.queryByText(/marking scheme/)).toBeNull();
});

test("subjects that are all short of questions leave no card (D1)", async () => {
  const phase = SSC_OPTIONS.phases[0];
  wire({
    options: { "exam-ssc": { ...SSC_OPTIONS, phases: [{ ...phase, topic_sections: [phase.topic_sections[1]] }] } },
  });
  renderLauncher();
  await screen.findByTestId("mock-mode-full");
  expect(screen.queryByTestId("mock-mode-topic")).toBeNull();
  expect(screen.queryByText(/Needs 25/)).toBeNull();
});

test("the card opens on a subject with a test to start, not on a short one", async () => {
  const phase = SSC_OPTIONS.phases[0];
  wire({
    options: {
      "exam-ssc": { ...SSC_OPTIONS, phases: [{ ...phase, topic_sections: [...phase.topic_sections].reverse() }] },
    },
  });
  renderLauncher();
  await screen.findByTestId("mock-mode-topic");
  expect(screen.getByTestId("fixed-test-section")).toHaveValue("s-quant");
  expect(screen.getByTestId("mock-mode-topic-start")).toBeInTheDocument();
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
        test: { kind: "subject_25", needs: 25, available: 12 },
        sections: [{ section_id: "s-quant", target: 25, usable: 12, reasons: ["needs_25"] }],
        time_reasons: [],
      },
    },
  });
  renderLauncher();

  fireEvent.click(await screen.findByTestId("mock-mode-topic-start"));
  const reasons = await screen.findByTestId("generated-mock-start-reasons");
  expect(reasons).toHaveTextContent("Not enough questions in this subject for a subject test yet.");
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

test("the test's time is the server's limit, not a client estimate", async () => {
  const section = SSC_OPTIONS.phases[0].topic_sections[0];
  wire({
    options: {
      "exam-ssc": {
        ...SSC_OPTIONS,
        phases: [
          {
            ...SSC_OPTIONS.phases[0],
            topic_sections: [
              // 0.1 s rounding would put 25 × 42.9 s at 18 min; the server says 17.
              { ...section, time_per_question_secs: 42.9,
                subject_test: { ...section.subject_test, time_limit_mins: 17 } },
            ],
          },
        ],
      },
    },
  });
  renderLauncher();
  await screen.findByTestId("mock-mode-topic");
  expect(screen.getByTestId("mock-mode-topic-facts")).toHaveTextContent("25 questions · 17 min");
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
  // Civil's short mock is not ready, so (MOCKS-UX-1 D1) it is not a card at all.
  expect(screen.queryByTestId("mock-mode-short")).toBeNull();

  fireEvent.click(screen.getByTestId("mock-mode-full-start"));
  await screen.findByTestId("attempt-route");
  expect(api.post).toHaveBeenCalledWith("/api/study/mocks/generated/start", {
    exam_id: "exam-je",
    exam_phase_id: "ph-je-1",
    mode: "full",
    elective_section_id: "s-civil",
  });
});

test("a subject test on a paper with a choice of sections sends no section choice", async () => {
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
    test_kind: "subject_25",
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
  // The fixed tests still can start, so the stage is offered without a picker.
  await screen.findByTestId("mock-mode-topic");
  expect(screen.queryByTestId("mock-mode-full")).toBeNull();
  expect(screen.queryByTestId("generated-mock-elective")).toBeNull();
});
