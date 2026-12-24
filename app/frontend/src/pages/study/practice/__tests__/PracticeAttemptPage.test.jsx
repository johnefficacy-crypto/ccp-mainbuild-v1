// PLAYER-1: interactive practice attempts play in PracticeShell through
// PracticeAttemptPage; a parajumble is answered by arranging it
// (EWP-SW-2-FIX1/FIX2 parity with the retired English drill page).
import React from "react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";

jest.mock("../../../../shared/config/env", () => ({
  __esModule: true,
  BACKEND_URL: "http://backend.test",
  API_TIMEOUT_MS: 15000,
  ENABLE_DEMO_DATA: false,
}));
jest.mock("../../../../lib/api", () => ({ api: { get: jest.fn(), post: jest.fn() } }));
jest.mock("../../../../shared/ui/core", () => ({
  useToast: () => ({ success: jest.fn(), error: jest.fn() }),
}));
jest.mock("../../mocks/MockAttemptShell", () => ({ __esModule: true, default: () => <div data-testid="mock-shell" /> }));
jest.mock("../../mocks/TcsIonAttemptShell", () => ({ __esModule: true, default: () => <div data-testid="tcs-shell" /> }));

/* eslint-disable import/first */
import AttemptShellRouter from "../../mocks/AttemptShellRouter";
import PracticeAttemptPage from "../PracticeAttemptPage";
import { setAttemptReturnContext } from "../../mocks/attemptReturnContext";
/* eslint-enable import/first */

const { api } = require("../../../../lib/api");

const ATT = "/api/study/mocks/attempts/att-1";
const SEQ = {
  kind: "pyq",
  segments: ["A", "B", "C", "D"].map((l) => ({ label: l, text: `Sentence ${l}.` })),
  option_orders: { p1: ["A", "B", "C", "D"], p2: ["B", "A", "C", "D"], p3: ["A", "B", "D", "C"], p4: ["D", "C", "B", "A"] },
};
const AUTHORED = {
  kind: "authored",
  segments: ["P", "Q", "R"].map((l) => ({ label: l, text: `Part ${l}.` })),
  option_orders: { c1: ["P", "Q", "R"], c2: ["Q", "P", "R"] },
};
const seqQ = (sequence, id = "sq") => ({
  question_id: id,
  question_text: "Arrange the sentences.",
  options: Object.keys(sequence?.option_orders || { o1: 1, o2: 1 }).map((oid, i) => ({ id: oid, option_text: oid, display_order: i })),
  stimuli: [],
  stimulus_set_key: null,
  checked: false,
  sequence,
});
const MCQ = [
  { id: "o1", option_text: "One", display_order: 0 },
  { id: "o2", option_text: "Two", display_order: 1 },
];
const attempt = (mode, questions) => ({ attempt_id: "att-1", status: "in_progress", presentation_mode: mode, questions });

let posts;
function mockApi(a, { answer, check } = {}) {
  posts = [];
  api.get.mockImplementation((url) => (url === ATT ? Promise.resolve(a) : Promise.reject(new Error(url))));
  api.post.mockImplementation((url, body) => {
    posts.push({ url, body });
    if (url.endsWith("/answer")) return answer ? answer(body) : Promise.resolve({ ok: true });
    if (url.endsWith("/check")) return Promise.resolve(check || { is_correct: true, correct_option_id: "p1", explanation: "Because." });
    return Promise.resolve({});
  });
}

const renderShell = (a) =>
  render(
    <MemoryRouter initialEntries={["/app/study/mocks/attempts/att-1"]}>
      <Routes>
        <Route path="/app/study/mocks/attempts/:attemptId" element={a ? <PracticeAttemptPage initialAttempt={a} /> : <PracticeAttemptPage />} />
        <Route path="/app/study/mocks/attempts/:attemptId/result" element={<div data-testid="result" />} />
      </Routes>
    </MemoryRouter>,
  );

const answerPosts = () => posts.filter((p) => p.url.endsWith("/answer")).map((p) => p.body);
const swap = (a, b) => {
  fireEvent.click(screen.getByTestId(`ps-pj-sq-row-${a}`));
  fireEvent.click(screen.getByTestId(`ps-pj-sq-row-${b}`));
};

beforeEach(() => {
  jest.clearAllMocks();
});

const renderRouter = () =>
  render(
    <MemoryRouter initialEntries={["/app/study/mocks/attempts/att-1"]}>
      <Routes>
        <Route path="/app/study/mocks/attempts/:attemptId" element={<AttemptShellRouter />} />
      </Routes>
    </MemoryRouter>,
  );

test.each(["learn", "practise", "timed"])("the router opens a %s practice attempt in the practice player", async (mode) => {
  mockApi(attempt(mode, [seqQ(SEQ)]));
  renderRouter();
  expect(await screen.findByTestId("practice-attempt")).toBeTruthy();
  expect(screen.getByTestId("ps-shell")).toHaveAttribute("data-presentation", mode);
  expect(screen.queryByTestId("mock-shell")).toBeNull();
});

test.each([
  ["a mock", { template_interface_mode: "simple", presentation_mode: null }, "mock-shell"],
  ["a generated mock", { template_interface_mode: "simple", mode: "adaptive", presentation_mode: null }, "mock-shell"],
  ["a topic PYQ set", { template_interface_mode: "simple", mode: "topic" }, "mock-shell"],
  ["a TCS iON mock", { template_interface_mode: "tcs_ion", presentation_mode: null }, "tcs-shell"],
])("the router leaves %s on its own shell", async (_name, payload, shell) => {
  mockApi({ attempt_id: "att-1", status: "in_progress", questions: [], ...payload });
  renderRouter();
  expect(await screen.findByTestId(shell)).toBeTruthy();
  expect(screen.queryByTestId("practice-attempt")).toBeNull();
});

test("loads the attempt itself when opened without a payload", async () => {
  mockApi(attempt("practise", [{ ...seqQ(null, "m1"), sequence: null, selected_option_id: "o2", options: MCQ }]));
  renderShell(null);
  expect(await screen.findByTestId("practice-attempt")).toBeTruthy();
  expect(api.get).toHaveBeenCalledWith(ATT);
  // Resume: the saved option is selected.
  expect(screen.getByTestId("pa-option-o2")).toHaveAttribute("aria-checked", "true");
});

test("a submitted attempt opens its result page", async () => {
  mockApi({ ...attempt("practise", []), status: "submitted" });
  renderShell(null);
  expect(await screen.findByTestId("result")).toBeTruthy();
});

test("an MCQ answer saves the option", async () => {
  const a = attempt("practise", [{ ...seqQ(null, "m1"), sequence: null, options: MCQ }]);
  mockApi(a);
  renderShell(a);
  fireEvent.click(screen.getByTestId("pa-option-o1"));
  await waitFor(() => expect(answerPosts()[0]).toMatchObject({ question_id: "m1", selected_option_id: "o1" }));
  expect(screen.getByTestId("pa-option-o1")).toHaveAttribute("aria-checked", "true");
});

test("a text entry saves the typed answer and resumes it", async () => {
  const q = {
    ...seqQ(null, "t1"),
    sequence: null,
    options: MCQ,
    interaction: { kind: "text_entry", max_len: 12 },
    text_answer: "42",
  };
  const a = attempt("practise", [q]);
  mockApi(a);
  renderShell(a);
  const input = screen.getByRole("textbox");
  expect(input).toHaveValue("42");
  fireEvent.change(input, { target: { value: "48" } });
  await waitFor(() => expect(answerPosts()[0]).toMatchObject({ question_id: "t1", text_answer: "48" }));
  expect(answerPosts()[0]).not.toHaveProperty("selected_option_id");
});

test("a seating question renders its board", async () => {
  const q = {
    ...seqQ(null, "b1"),
    sequence: null,
    options: MCQ,
    stimulus_set_key: "set-1",
    interaction: {
      kind: "board_seating",
      layout: "linear_one_side",
      seat_count: 4,
      entities: ["P", "Q", "R", "S"],
      clues: ["P sits at an end."],
    },
  };
  const a = attempt("practise", [q]);
  mockApi(a);
  renderShell(a);
  expect(await screen.findByTestId("bd-panel-b1")).toBeTruthy();
});

test("the page links back to Practice", () => {
  setAttemptReturnContext("att-1", { return_to: "/app/study/practice?subject=s-quant", source_label: "Back to Practice" });
  const a = attempt("practise", [seqQ(SEQ)]);
  mockApi(a);
  renderShell(a);
  const back = screen.getByTestId("attempt-back-source");
  expect(back).toHaveTextContent("Back to Practice");
  expect(back).toHaveAttribute("href", "/app/study/practice?subject=s-quant");
});

test("a sequence item renders the arrangement control instead of options", () => {
  const a = attempt("practise", [seqQ(SEQ)]);
  mockApi(a);
  renderShell(a);
  expect(screen.getByRole("list", { name: "Arrange the sentences" })).toBeTruthy();
  expect(screen.getByTestId("ps-pj-code-sq")).toHaveTextContent("A B C D");
  expect(screen.queryByTestId("pa-options-sq")).toBeNull();
});

test("reordering and leaving the item saves the arrangement, never an option id", async () => {
  const a = attempt("practise", [seqQ(SEQ)]);
  mockApi(a, { answer: () => Promise.resolve({ ok: true, selected_option_id: "p2" }) });
  renderShell(a);
  swap(0, 1);
  expect(screen.getByTestId("ps-pj-code-sq")).toHaveTextContent("B A C D");
  fireEvent.blur(screen.getByTestId("ps-pj-sq-row-1"), { relatedTarget: document.body });
  await waitFor(() => expect(answerPosts()).toHaveLength(1));
  const body = answerPosts()[0];
  expect(body.arrangement).toEqual(["B", "A", "C", "D"]);
  expect(body).not.toHaveProperty("selected_option_id");
  expect(await screen.findByTestId("ps-pj-chosen-sq")).toHaveTextContent("Answer saved · option");
});

test("Use this order saves the arrangement too", async () => {
  const a = attempt("practise", [seqQ(SEQ)]);
  mockApi(a);
  renderShell(a);
  fireEvent.click(screen.getByTestId("ps-pj-use-sq"));
  await waitFor(() => expect(answerPosts()[0]?.arrangement).toEqual(["A", "B", "C", "D"]));
});

test("a PYQ order no choice names shows the note; nothing is saved as an option", async () => {
  const a = attempt("practise", [seqQ(SEQ)]);
  mockApi(a, {
    answer: () => Promise.reject(Object.assign(new Error("422"), { status: 422, detail: { code: "order_not_in_choices" } })),
  });
  renderShell(a);
  swap(0, 2);
  fireEvent.click(screen.getByTestId("ps-pj-use-sq"));
  expect(await screen.findByTestId("ps-pj-note-sq")).toHaveTextContent("isn’t one of the answer choices");
  expect(screen.queryByTestId("pa-save-failed")).toBeNull();
  // Rearranging clears the note.
  swap(0, 2);
  expect(screen.queryByTestId("ps-pj-note-sq")).toBeNull();
});

test("an authored item is never told its order is not a choice", async () => {
  const a = attempt("practise", [seqQ(AUTHORED)]);
  mockApi(a, { answer: () => Promise.resolve({ ok: true }) });
  renderShell(a);
  swap(1, 2);
  fireEvent.click(screen.getByTestId("ps-pj-use-sq"));
  expect(await screen.findByTestId("ps-pj-chosen-sq")).toHaveTextContent(/^Answer saved$/);
  expect(answerPosts()[0].arrangement).toEqual(["P", "R", "Q"]);
});

test("Check in Practise flushes the arrangement, then reveals and locks", async () => {
  const a = attempt("practise", [seqQ(SEQ)]);
  mockApi(a);
  renderShell(a);
  expect(screen.queryByTestId("ps-verdict-sq")).toBeNull();
  fireEvent.click(screen.getByTestId("ps-pj-use-sq"));
  await waitFor(() => expect(answerPosts()).toHaveLength(1));
  await act(async () => {
    fireEvent.click(await screen.findByTestId("ps-check-sq"));
  });
  expect(posts.some((p) => p.url === `${ATT}/questions/sq/check`)).toBe(true);
  expect(await screen.findByTestId("ps-verdict-sq")).toBeTruthy();
  expect(screen.queryByTestId("ps-pj-use-sq")).toBeNull();
});

test("a 409 answer_locked after Check counts as a save", async () => {
  const a = attempt("practise", [seqQ(SEQ)]);
  mockApi(a, {
    answer: () => Promise.reject(Object.assign(new Error("409"), { status: 409, detail: { code: "answer_locked" } })),
  });
  renderShell(a);
  fireEvent.click(screen.getByTestId("ps-pj-use-sq"));
  await waitFor(() => expect(answerPosts()).toHaveLength(1));
  await new Promise((r) => setTimeout(r, 0));
  expect(screen.queryByTestId("pa-save-failed")).toBeNull();
  expect(screen.queryByTestId("ps-pj-note-sq")).toBeNull();
});

test("Timed shows no Check for a sequence item", () => {
  const a = attempt("timed", [seqQ(SEQ)]);
  mockApi(a);
  renderShell(a);
  expect(screen.getByRole("list", { name: "Arrange the sentences" })).toBeTruthy();
  expect(screen.queryByTestId("ps-check-sq")).toBeNull();
});

test("keyboard: Space picks a row up, ArrowDown moves it, Space drops it", () => {
  const a = attempt("practise", [seqQ(SEQ)]);
  mockApi(a);
  renderShell(a);
  const row = screen.getByTestId("ps-pj-sq-row-0");
  row.focus();
  fireEvent.keyDown(row, { key: " " });
  fireEvent.keyDown(row, { key: "ArrowDown" });
  const moved = screen.getByTestId("ps-pj-sq-row-1");
  fireEvent.keyDown(moved, { key: " " });
  expect(screen.getByTestId("ps-pj-code-sq")).toHaveTextContent("B A C D");
  expect(document.activeElement).toBe(screen.getByTestId("ps-pj-sq-row-1"));
});

test.each([
  ["no sequence record", null],
  ["too few segments", { kind: "pyq", segments: [{ label: "A", text: "x" }], option_orders: { o1: ["A"] } }],
  ["a PYQ record without option orders", { kind: "pyq", segments: SEQ.segments }],
])("a sequence item with %s falls back to MCQ", async (_name, sequence) => {
  const a = attempt("practise", [{ ...seqQ(SEQ), sequence, options: [{ id: "o1", option_text: "One", display_order: 0 }, { id: "o2", option_text: "Two", display_order: 1 }] }]);
  mockApi(a);
  renderShell(a);
  expect(screen.queryByRole("list", { name: "Arrange the sentences" })).toBeNull();
  fireEvent.click(screen.getByTestId("pa-option-o2"));
  await waitFor(() => expect(answerPosts()[0]).toMatchObject({ question_id: "sq", selected_option_id: "o2" }));
});

test("resume: an authored item restores its own arrangement", () => {
  const a = attempt("practise", [{ ...seqQ(AUTHORED), arrangement: ["R", "Q", "P"] }]);
  mockApi(a);
  renderShell(a);
  expect(screen.getByTestId("ps-pj-code-sq")).toHaveTextContent("R Q P");
  expect(screen.getByTestId("ps-pj-chosen-sq")).toHaveTextContent(/^Answer saved$/);
});

test("resume: a PYQ item restores the order of its saved option", () => {
  const a = attempt("practise", [{ ...seqQ(SEQ), selected_option_id: "p4" }]);
  mockApi(a);
  renderShell(a);
  expect(screen.getByTestId("ps-pj-code-sq")).toHaveTextContent("D C B A");
  expect(screen.getByTestId("ps-pj-chosen-sq")).toHaveTextContent("Answer saved · option");
});

test("Submit flushes saves and opens the result page", async () => {
  const a = attempt("practise", [seqQ(SEQ)]);
  mockApi(a);
  renderShell(a);
  await act(async () => {
    fireEvent.click(screen.getByTestId("practice-attempt-submit"));
  });
  expect(posts.some((p) => p.url === `${ATT}/submit`)).toBe(true);
  expect(await screen.findByTestId("result")).toBeTruthy();
});
