import React from "react";
import fs from "fs";
import path from "path";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { api } from "../../lib/api";
import TrapDrillModal from "./TrapDrillModal";

jest.mock("../../lib/api", () => {
  const get = jest.fn();
  const post = jest.fn(() => Promise.resolve({}));
  return { __esModule: true, api: { get, post } };
});

jest.mock("../../shared/ui/core", () => {
  const actual = jest.requireActual("../../shared/ui/core");
  const toast = { success: jest.fn(), error: jest.fn() };
  return { ...actual, useToast: () => toast };
});

const START = "/api/exam-intelligence/exams/upsc-cse/trap-drill/start";
const ATTEMPT_URL = "/api/study/mocks/attempts/att-1";
const CHECK_URL = `${ATTEMPT_URL}/questions/bq1/check`;

const OPTIONS = [
  { id: "bo1", option_text: "1 only", display_order: 1, source_label: "(a)" },
  { id: "bo2", option_text: "Both 1 and 2", display_order: 2, source_label: "(b)" },
];

// What get_attempt returns: no key, no insights.
const ATTEMPT = {
  attempt_id: "att-1",
  status: "in_progress",
  presentation_mode: "practise",
  duration_sec: 0,
  questions: [
    {
      question_id: "bq1",
      question_text: "Consider the following statements…",
      options: OPTIONS,
      checked: false,
      time_spent_sec: 0,
    },
  ],
};

// What the server's check route returns for a trap-drill question.
const CHECKED = {
  attempt_id: "att-1",
  question_id: "bq1",
  checked: true,
  correct_option_id: "bo1",
  is_correct: false,
  question_snapshot: { options: OPTIONS },
  explanation: "Statement 2 is wrong.",
  solution_strategies: [],
  pyq_explanation: null,
  stimulus_solution_strategies: [],
  trap_insights: [
    { option_id: "bo2", pattern_type: "elimination_pattern", note: "Structural elimination marker. (Both X and Y)" },
  ],
};

function routes({ startError = null } = {}) {
  api.get.mockImplementation((p) => (p === ATTEMPT_URL ? Promise.resolve(ATTEMPT) : Promise.resolve({})));
  api.post.mockImplementation((p) => {
    if (p === START) {
      return startError
        ? Promise.reject(startError)
        : Promise.resolve({ attempt_id: "att-1", question_count: 1, drill_seed: 4242 });
    }
    if (p === CHECK_URL) return Promise.resolve(CHECKED);
    return Promise.resolve({ ok: true });
  });
}

afterEach(() => {
  api.get.mockReset();
  api.post.mockReset();
});

test("does not render when closed", () => {
  routes();
  const { container } = render(<TrapDrillModal open={false} onClose={() => {}} examSlug="upsc-cse" />);
  expect(container.firstChild).toBeNull();
  expect(api.post).not.toHaveBeenCalled();
});

test("opening starts the server attempt and plays it in the practice shell", async () => {
  routes();
  const onSeedChange = jest.fn();
  render(
    <TrapDrillModal open onClose={() => {}} examSlug="upsc-cse" topicId="t1" size={3} initialSeed={7} onSeedChange={onSeedChange} />
  );
  await waitFor(() => screen.getByTestId("trap-drill-shell"));
  expect(api.post).toHaveBeenCalledWith(START, { topic_id: "t1", size: 3, seed: 7 });
  expect(api.get).toHaveBeenCalledWith(ATTEMPT_URL);
  expect(onSeedChange).toHaveBeenCalledWith(4242);
  // Nothing keyed before a check.
  expect(screen.queryByTestId("ps-trap-insights-bq1")).toBeNull();
  expect(screen.queryByTestId("ps-verdict-bq1")).toBeNull();
});

test("a check shows the server's verdict, the explanation and the trap insights", async () => {
  routes();
  render(<TrapDrillModal open onClose={() => {}} examSlug="upsc-cse" />);
  await waitFor(() => screen.getByTestId("trap-drill-shell"));
  fireEvent.click(screen.getByTestId("trap-drill-option-bo2"));
  fireEvent.click(await screen.findByTestId("ps-check-bq1"));
  const verdict = await screen.findByTestId("ps-verdict-bq1");
  expect(verdict).toHaveAttribute("data-verdict", "incorrect");
  expect(screen.getByTestId("ps-explanation-bq1")).toHaveTextContent("Statement 2 is wrong.");
  const insights = screen.getByTestId("ps-trap-insights-bq1");
  expect(insights).toHaveTextContent("Why this trap");
  expect(insights).toHaveTextContent("Option (b)");
  expect(insights).toHaveTextContent("Structural elimination marker");
  // The answer was saved to the server before the check; no result was posted.
  const paths = api.post.mock.calls.map((c) => c[0]);
  expect(paths).toContain(`${ATTEMPT_URL}/answer`);
  expect(paths).toContain(CHECK_URL);
  expect(paths.some((p) => p.includes("/trap-drill/attempts"))).toBe(false);
});

test("an exam with nothing projected shows the empty state", async () => {
  routes({ startError: Object.assign(new Error("none"), { status: 409 }) });
  render(<TrapDrillModal open onClose={() => {}} examSlug="upsc-cse" />);
  await waitFor(() => screen.getByTestId("trap-drill-empty"));
});

test("a failed start shows the error state", async () => {
  routes({ startError: Object.assign(new Error("boom"), { status: 500 }) });
  render(<TrapDrillModal open onClose={() => {}} examSlug="upsc-cse" />);
  await waitFor(() => screen.getByTestId("trap-drill-error"));
});

test("Escape key closes the modal", async () => {
  routes();
  const onClose = jest.fn();
  render(<TrapDrillModal open onClose={onClose} examSlug="upsc-cse" />);
  await waitFor(() => screen.getByTestId("trap-drill-shell"));
  fireEvent.keyDown(document, { key: "Escape" });
  expect(onClose).toHaveBeenCalled();
});

test("backdrop click closes the modal but inner click does not", async () => {
  routes();
  const onClose = jest.fn();
  render(<TrapDrillModal open onClose={onClose} examSlug="upsc-cse" />);
  await waitFor(() => screen.getByTestId("trap-drill-shell"));
  fireEvent.click(screen.getByTestId("trap-drill-stem"));
  expect(onClose).not.toHaveBeenCalled();
  fireEvent.click(screen.getByTestId("trap-drill-modal"));
  expect(onClose).toHaveBeenCalled();
});

test("no client-side grading remains in the trap drill files", () => {
  for (const f of ["TrapDrillModal.jsx", "TrapDrillLauncher.jsx"]) {
    const src = fs.readFileSync(path.join(__dirname, f), "utf8");
    expect(src).not.toMatch(/is_correct/);
    expect(src).not.toMatch(/correct_option_id/);
    expect(src).not.toMatch(/trap-drill\/attempts/);
  }
});
