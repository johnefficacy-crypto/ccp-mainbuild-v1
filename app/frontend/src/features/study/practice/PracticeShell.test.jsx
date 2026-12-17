import React, { useState } from "react";
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";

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
  expect(beforeCheck).toHaveBeenCalledWith("q1", 0);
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

// ── IPL-9: active time parity with the mock shell ───────────────────────────

describe("active time (TIME-1 parity)", () => {
  let visibility = "visible";
  beforeAll(() => {
    Object.defineProperty(document, "visibilityState", { configurable: true, get: () => visibility });
  });
  beforeEach(() => {
    jest.useFakeTimers();
    jest.setSystemTime(new Date("2026-12-17T10:00:00Z"));
    visibility = "visible";
  });
  afterEach(() => {
    jest.useRealTimers();
  });
  const advance = (ms) =>
    act(() => {
      jest.advanceTimersByTime(ms);
    });
  const setVisibility = (v) => {
    visibility = v;
    act(() => {
      document.dispatchEvent(new Event("visibilitychange"));
    });
  };

  function TimedTenant({ data, saves }) {
    return (
      <PracticeShell
        attempt={data}
        isAnswered={() => false}
        renderQuestion={(q, { secondsSpent }) => (
          <button type="button" data-testid={`save-${q.question_id}`} onClick={() => saves.push([q.question_id, secondsSpent()])}>
            save
          </button>
        )}
      />
    );
  }

  test("saves carry increasing cumulative visible seconds per question", () => {
    const saves = [];
    render(<TimedTenant data={attempt("practise")} saves={saves} />);
    advance(5000);
    fireEvent.click(screen.getByTestId("save-q1"));
    advance(3000);
    fireEvent.click(screen.getByTestId("save-q1"));
    setVisibility("hidden");
    advance(60000); // hidden: not counted
    setVisibility("visible");
    advance(1000);
    fireEvent.click(screen.getByTestId("save-q1"));
    expect(saves).toEqual([["q1", 5], ["q1", 8], ["q1", 9]]);
  });

  test("touching another question in the set moves the clock to it", () => {
    const saves = [];
    render(<TimedTenant data={attempt("practise")} saves={saves} />);
    advance(2000);
    fireEvent.pointerDown(screen.getByTestId("save-q2"));
    advance(4000);
    fireEvent.click(screen.getByTestId("save-q2"));
    fireEvent.click(screen.getByTestId("save-q1"));
    expect(saves).toEqual([["q2", 4], ["q1", 2]]);
  });

  test("resume continues from the server's seconds", () => {
    const saves = [];
    const data = attempt("practise");
    data.questions[0].time_spent_sec = 20;
    render(<TimedTenant data={data} saves={saves} />);
    advance(2000);
    fireEvent.click(screen.getByTestId("save-q1"));
    expect(saves).toEqual([["q1", 22]]);
  });

  test("a checked question stops accruing", () => {
    const saves = [];
    const data = attempt("practise");
    data.questions[0].checked = true;
    render(<TimedTenant data={data} saves={saves} />);
    advance(5000);
    fireEvent.click(screen.getByTestId("save-q1"));
    expect(saves).toEqual([["q1", 0]]);
  });
});

// ── IPL-6: hint ladder ───────────────────────────────────────────────────────

describe("hints (IPL-6)", () => {
  const LADDER = [
    { text: "Read the last line.", cost: 1 },
    { text: "Compare (a) with (b).", cost: 2 },
    { text: "Only one fits.", cost: 3 },
  ];
  const withHints = (mode, patch = {}) => {
    const data = attempt(mode);
    data.questions[0] = { ...data.questions[0], hints_available: true, hints_shown: 0, ...patch };
    data.questions[1] = { ...data.questions[1], hints_available: false, hints_shown: 0 };
    return data;
  };
  const hintRoute = () => {
    let n = 0;
    api.post.mockImplementation((url) => {
      if (/\/hint$/.test(url)) {
        n += 1;
        if (n > LADDER.length) {
          return Promise.reject(Object.assign(new Error("x"), { status: 409, code: "hints_exhausted" }));
        }
        return Promise.resolve({ index: n, hint: LADDER[n - 1], hints: LADDER.slice(0, n), remaining: LADDER.length - n });
      }
      const m = url.match(/questions\/([^/]+)\/check$/);
      return m ? Promise.resolve(checkPayload(m[1], false)) : Promise.resolve({ ok: true });
    });
  };

  test.each(["learn", "practise"])("%s: a Hint button only where hints_available", (mode) => {
    render(<Tenant data={withHints(mode)} />);
    expect(screen.getByTestId("ps-hint-btn-q1")).toHaveTextContent("Show a hint");
    expect(screen.queryByTestId("ps-hint-btn-q2")).toBeNull();
    expect(screen.queryByTestId("ps-hint-btn-q3")).toBeNull();
  });

  test.each([["timed"], [null]])("presentation %s: no Hint button", (mode) => {
    render(<Tenant data={withHints(mode)} />);
    expect(screen.queryByTestId("ps-hints-q1")).toBeNull();
    expect(screen.queryByText("Show a hint")).toBeNull();
  });

  test("practise: the warning shows once, before the first hint only", async () => {
    hintRoute();
    render(<Tenant data={withHints("practise")} />);
    expect(screen.getAllByText("Using a hint means this question won’t count toward your progress.")).toHaveLength(1);
    fireEvent.click(screen.getByTestId("ps-hint-btn-q1"));
    expect(await screen.findByTestId("ps-hint-q1-1")).toHaveTextContent("Hint 1 of 3");
    expect(screen.queryByTestId("ps-hint-warning-q1")).toBeNull();
  });

  test("learn: no warning", () => {
    render(<Tenant data={withHints("learn")} />);
    expect(screen.queryByTestId("ps-hint-warning-q1")).toBeNull();
  });

  test("hints stack in order, labelled n of N, and the button goes when none remain", async () => {
    hintRoute();
    render(<Tenant data={withHints("learn")} />);
    fireEvent.click(screen.getByTestId("ps-hint-btn-q1"));
    expect(await screen.findByTestId("ps-hint-q1-1")).toHaveTextContent("Read the last line.");
    expect(api.post).toHaveBeenCalledWith("/api/study/mocks/attempts/att-9/questions/q1/hint");
    fireEvent.click(screen.getByTestId("ps-hint-btn-q1"));
    expect(await screen.findByTestId("ps-hint-q1-2")).toHaveTextContent("Hint 2 of 3");
    expect(screen.getByTestId("ps-hint-q1-2")).toHaveTextContent("Compare (a) with (b).");
    fireEvent.click(screen.getByTestId("ps-hint-btn-q1"));
    expect(await screen.findByTestId("ps-hint-q1-3")).toHaveTextContent("Hint 3 of 3");
    expect(screen.getByTestId("ps-hint-q1-1")).toBeInTheDocument();
    expect(screen.queryByTestId("ps-hint-btn-q1")).toBeNull();
  });

  test("resume shows hints already revealed and continues", async () => {
    hintRoute();
    render(<Tenant data={withHints("practise", { hints_shown: 1, hints: LADDER.slice(0, 1), hints_remaining: 2 })} />);
    expect(screen.getByTestId("ps-hint-q1-1")).toHaveTextContent("Hint 1 of 3");
    expect(screen.getByTestId("ps-hint-btn-q1")).toHaveTextContent("Next hint");
    expect(screen.queryByTestId("ps-hint-warning-q1")).toBeNull();
    expect(api.post).not.toHaveBeenCalled();
  });

  test("a checked practise question shows no warning", async () => {
    render(<Tenant data={withHints("practise", { checked: true })} initial={{ q1: "q1-o2" }} />);
    await screen.findByTestId("ps-verdict-q1");
    expect(screen.getByTestId("ps-hint-btn-q1")).toBeInTheDocument();
    expect(screen.queryByTestId("ps-hint-warning-q1")).toBeNull();
  });

  test("a refused hint shows its message and keeps the button", async () => {
    api.post.mockRejectedValue(Object.assign(new Error("x"), { status: 404, code: "no_hints" }));
    render(<Tenant data={withHints("practise")} />);
    fireEvent.click(screen.getByTestId("ps-hint-btn-q1"));
    expect(await screen.findByTestId("ps-hint-error-q1")).toHaveTextContent("No hints for this question.");
  });
});

// ── IPL-8: reasoning boards ──────────────────────────────────────────────────

describe("boards (IPL-8)", () => {
  const SEAT = {
    kind: "board_seating",
    layout: "linear_one_side",
    seat_count: 3,
    entities: ["X", "Y", "Z"],
    clues: ["X sits at an end."],
    facing: false,
    facing_values: [],
  };
  const withBoard = (mode, interaction = SEAT) => {
    const data = attempt(mode);
    data.questions[0] = { ...data.questions[0], interaction };
    return data;
  };

  test("a set board draws once beside the set and checks on the server", async () => {
    api.post.mockImplementation((url) =>
      /board-check$/.test(url) ? Promise.resolve({ complete_and_correct: false }) : Promise.resolve({ ok: true }),
    );
    render(<Tenant data={withBoard("practise")} />);
    const panel = await screen.findByTestId("bd-panel-q1");
    expect(within(screen.getByTestId("ps-set")).getAllByTestId(/^bd-panel-/)).toHaveLength(1);
    expect(within(panel).getByTestId("bd-warning-q1")).toBeInTheDocument();
    fireEvent.click(within(panel).getByTestId("bd-entity-X"));
    fireEvent.click(within(panel).getByTestId("bd-seat-1"));
    fireEvent.click(within(panel).getByTestId("bd-check-q1"));
    expect(await screen.findByTestId("bd-result-q1")).toHaveTextContent("Not yet");
    expect(api.post).toHaveBeenCalledWith("/api/study/mocks/attempts/att-9/questions/q1/board-check", {
      board: { seats: { 1: "X" } },
    });
    // The question itself still answers as an MCQ.
    expect(screen.getByTestId("opt-q1-o1")).toBeInTheDocument();
  });

  test.each([["timed"], [null]])("presentation %s: no board", async (mode) => {
    render(<Tenant data={withBoard(mode)} />);
    await act(async () => {});
    expect(screen.queryByTestId("bd-panel-q1")).toBeNull();
  });

  test("an invalid board record leaves a plain MCQ", async () => {
    render(<Tenant data={withBoard("practise", { ...SEAT, layout: "hexagon" })} />);
    await act(async () => {});
    expect(screen.queryByTestId("bd-panel-q1")).toBeNull();
    expect(screen.getByTestId("opt-q1-o1")).toBeInTheDocument();
  });

  test("an item tool draws under its own question", async () => {
    const SYL = {
      kind: "syllogism",
      statements: [{ q: "all", a: "A", b: "B" }],
      conclusions: [{ q: "some", a: "B", b: "A" }],
      verdict_values: ["follows", "does_not_follow", "possible"],
    };
    const data = attempt("learn");
    data.questions[3] = { ...data.questions[3], interaction: SYL };
    render(<Tenant data={data} />);
    fireEvent.click(screen.getByText("Next →"));
    const q4 = screen.getByTestId("ps-question-q4");
    expect(await within(q4).findByTestId("bd-panel-q4")).toBeInTheDocument();
    expect(within(q4).queryByTestId("bd-check-q4")).toBeNull();
  });
});
