import React, { useState } from "react";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";

import PracticeShell from "./PracticeShell";

jest.mock("../../../shared/config/env", () => ({
  __esModule: true,
  BACKEND_URL: "http://backend.test",
  API_TIMEOUT_MS: 15000,
  ENABLE_DEMO_DATA: false,
}));
jest.mock("../../../lib/api", () => ({ api: { get: jest.fn(), post: jest.fn() } }));
jest.mock("../../../shared/ui/core", () => ({
  useToast: () => ({ success: jest.fn(), error: jest.fn() }),
}));

const { api } = require("../../../lib/api");

const opts = (qid) => [
  { id: `${qid}-o1`, option_text: "First", display_order: 1, source_label: "(a)" },
  { id: `${qid}-o2`, option_text: "Second", display_order: 2, source_label: "(b)" },
];
const passage = [{ id: "st-1", stimulus_type: "passage", content_text: "The shared passage.", display_order: 1 }];

function attempt(presentation_mode, extra = {}) {
  return {
    attempt_id: "att-9",
    status: "in_progress",
    presentation_mode,
    questions: [
      ...["q1", "q2", "q3"].map((id) => ({
        question_id: id,
        question_text: `Stem ${id}`,
        options: opts(id),
        stimuli: passage,
        stimulus_set_key: "pyq_stimulus:pst-1",
        checked: false,
      })),
      { question_id: "q4", question_text: "Stem q4", options: opts("q4"), stimuli: [], stimulus_set_key: null, checked: false },
    ],
    ...extra,
  };
}

function checkPayload(qid, isCorrect) {
  return {
    attempt_id: "att-9",
    question_id: qid,
    checked: true,
    checked_at: "2026-12-17T00:00:00Z",
    correct_option_id: `${qid}-o1`,
    numeric_answer_spec: null,
    correct_order: null,
    question_snapshot: { options: opts(qid), explanation: `Why ${qid}.` },
    selected_option_id: isCorrect ? `${qid}-o1` : `${qid}-o2`,
    is_correct: isCorrect,
    explanation: `Why ${qid}.`,
    common_trap: null,
    solution_strategies: [],
    pyq_explanation: null,
    stimulus_solution_strategies: [],
  };
}

function Tenant({ data, initial = {}, beforeCheck, onChecked }) {
  const [answers, setAnswers] = useState(initial);
  return (
    <PracticeShell
      attempt={data}
      isAnswered={(q) => answers[q.question_id] != null}
      beforeCheck={beforeCheck}
      onChecked={onChecked}
      renderQuestion={(q, { locked, verdict }) => (
        <div>
          <p>{q.question_text}</p>
          {q.options.map((o) => (
            <button
              key={o.id}
              type="button"
              data-testid={`opt-${o.id}`}
              aria-pressed={answers[q.question_id] === o.id}
              disabled={locked}
              data-correct={verdict && verdict.correct === o.id ? "yes" : undefined}
              onClick={() => setAnswers((a) => ({ ...a, [q.question_id]: o.id }))}
            >
              {o.option_text}
            </button>
          ))}
        </div>
      )}
      footer={<button type="button">Finish set</button>}
    />
  );
}

beforeEach(() => {
  jest.clearAllMocks();
  api.post.mockImplementation((url) => {
    const m = url.match(/questions\/([^/]+)\/check$/);
    return m ? Promise.resolve(checkPayload(m[1], false)) : Promise.resolve({ ok: true });
  });
});

test("a set of N questions renders its passage once, beside / above all N", () => {
  render(<Tenant data={attempt("practise")} />);
  const set = screen.getByTestId("ps-set");
  expect(within(set).getAllByTestId("ps-stimulus")).toHaveLength(1);
  expect(within(set).getAllByText("The shared passage.")).toHaveLength(1);
  expect(within(set).getAllByTestId(/^ps-question-/)).toHaveLength(3);
  expect(screen.getByTestId("ps-stimulus")).toHaveTextContent("Passage · questions 1–3");
  expect(screen.getByTestId("ps-counter")).toHaveTextContent("Questions 1–3 of 4");

  fireEvent.click(screen.getByText("Next →"));
  expect(screen.getByTestId("ps-single")).toBeInTheDocument();
  expect(screen.queryByTestId("ps-stimulus")).toBeNull();
  expect(screen.getByTestId("ps-counter")).toHaveTextContent("Question 4 of 4");
});

test.each(["learn", "practise"])("%s: Check appears only once a question is answered", (mode) => {
  render(<Tenant data={attempt(mode)} />);
  expect(screen.queryByTestId("ps-check-q1")).toBeNull();
  fireEvent.click(screen.getByTestId("opt-q1-o2"));
  expect(screen.getByTestId("ps-check-q1")).toBeInTheDocument();
  expect(screen.queryByTestId("ps-check-q2")).toBeNull();
});

test.each([["timed"], [null]])("presentation %s: no Check button at all", (mode) => {
  render(<Tenant data={attempt(mode)} initial={{ q1: "q1-o1", q2: "q2-o1", q3: "q3-o1" }} />);
  expect(screen.queryByText("Check answer")).toBeNull();
  expect(screen.getByText("Finish set")).toBeInTheDocument();
});

test("check calls the route, shows the verdict with the answer, and locks the controls", async () => {
  const beforeCheck = jest.fn(() => Promise.resolve(true));
  const onChecked = jest.fn();
  render(<Tenant data={attempt("practise")} beforeCheck={beforeCheck} onChecked={onChecked} />);
  fireEvent.click(screen.getByTestId("opt-q1-o2"));
  fireEvent.click(screen.getByTestId("ps-check-q1"));
  const verdict = await screen.findByTestId("ps-verdict-q1");
  expect(beforeCheck).toHaveBeenCalledWith("q1");
  expect(api.post).toHaveBeenCalledWith("/api/study/mocks/attempts/att-9/questions/q1/check");
  expect(verdict).toHaveTextContent("Not quite — the answer is (a)");
  expect(screen.getByTestId("ps-explanation-q1")).toHaveTextContent("Why q1.");
  expect(screen.getByTestId("opt-q1-o1")).toBeDisabled();
  expect(screen.getByTestId("opt-q1-o1")).toHaveAttribute("data-correct", "yes");
  expect(screen.getByTestId("opt-q1-o2")).toBeDisabled();
  // Other questions in the set stay open.
  expect(screen.getByTestId("opt-q2-o1")).not.toBeDisabled();
  expect(onChecked).toHaveBeenCalledWith("q1", expect.objectContaining({ is_correct: false }));
  expect(screen.queryByTestId("ps-check-q1")).toBeNull();
});

test("an unsaved answer is not checked", async () => {
  render(<Tenant data={attempt("learn")} beforeCheck={() => Promise.resolve(false)} />);
  fireEvent.click(screen.getByTestId("opt-q1-o2"));
  fireEvent.click(screen.getByTestId("ps-check-q1"));
  expect(await screen.findByTestId("ps-check-error-q1")).toHaveTextContent("didn’t save");
  expect(api.post).not.toHaveBeenCalled();
});

test("a check refused as not_in_progress says the set is closed", async () => {
  api.post.mockRejectedValue(Object.assign(new Error("closed"), { status: 409, code: "not_in_progress" }));
  render(<Tenant data={attempt("practise")} />);
  fireEvent.click(screen.getByTestId("opt-q1-o2"));
  fireEvent.click(screen.getByTestId("ps-check-q1"));
  expect(await screen.findByTestId("ps-check-error-q1")).toHaveTextContent("This set is closed");
  expect(screen.getByTestId("opt-q1-o1")).not.toBeDisabled();
});

test("on resume a checked question is locked and its stored verdict is shown", async () => {
  const data = attempt("practise");
  data.questions[1] = { ...data.questions[1], checked: true };
  render(<Tenant data={data} initial={{ q2: "q2-o2" }} />);
  expect(screen.getByTestId("opt-q2-o1")).toBeDisabled();
  expect(await screen.findByTestId("ps-verdict-q2")).toHaveTextContent("Not quite");
  await waitFor(() => expect(api.post).toHaveBeenCalledTimes(1));
  expect(api.post).toHaveBeenCalledWith("/api/study/mocks/attempts/att-9/questions/q2/check");
});
