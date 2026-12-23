import React from "react";
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";

import EnglishDrills from "./EnglishDrills";
import { ENGLISH_SUBJECT_ID, EXCLUDED_TOPICS, MODULES, MODULE_BY_ID } from "./drillModules";
import * as drillEngine from "./drillEngine";
import { scopeModules } from "./drillEngine";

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
jest.mock("./drillSound", () => ({ playVerdict: jest.fn(), shake: jest.fn() }));

const { api } = require("../../../lib/api");
const sound = require("./drillSound");

const PJ = MODULE_BY_ID.pj.topics[0].id; // Sentence rearrangement
const SYN = MODULE_BY_ID.voc.topics[0].id; // Synonyms
const ANT = MODULE_BY_ID.voc.topics[1].id; // Antonyms

function topicRow(id, verified, mastery = null) {
  return { topic_id: id, subject_id: ENGLISH_SUBJECT_ID, verified_pyq_count: verified, mastery_score: mastery };
}

const MCQ_ATTEMPT = {
  attempt_id: "att-1",
  status: "in_progress",
  questions: [
    {
      question_id: "q1",
      question_text: "Select the synonym of **Candid**.",
      options: [
        { id: "o1", option_text: "Frank", display_order: 1, source_label: "(a)" },
        { id: "o2", option_text: "Secretive", display_order: 2, source_label: "(b)" },
      ],
      stimuli: [],
      sequence: null,
      selected_option_id: null,
    },
  ],
};

const SEQ = {
  lead: "Arrange the sentences in a logical order.",
  tail: "",
  segments: ["A", "B", "C", "D", "E"].map((l) => ({ label: l, text: `Sentence ${l}.` })),
  option_orders: {
    p1: ["B", "A", "D", "C", "E"],
    p2: ["A", "B", "C", "D", "E"],
    p3: ["E", "D", "C", "B", "A"],
    p4: ["C", "A", "B", "E", "D"],
  },
};

const SEQ_ATTEMPT = {
  attempt_id: "att-2",
  status: "in_progress",
  questions: [
    {
      question_id: "pq1",
      question_text: "Arrange… A. Sentence A. B. Sentence B. …",
      options: ["p1", "p2", "p3", "p4"].map((id, i) => ({ id, option_text: SEQ.option_orders[id].join(""), display_order: i })),
      stimuli: [],
      sequence: SEQ,
      selected_option_id: null,
    },
  ],
};

let routes;
beforeEach(() => {
  jest.clearAllMocks();
  window.localStorage.clear();
  window.scrollTo = jest.fn();
  routes = { get: {}, post: {} };
  // Longest matching prefix wins, so ".../att-1/review" beats ".../att-1".
  const pick = (table, url) =>
    Object.keys(table)
      .filter((k) => url.startsWith(k))
      .sort((a, b) => b.length - a.length)[0];
  api.get.mockImplementation((url) => {
    const hit = pick(routes.get, url);
    if (!hit) return Promise.reject(Object.assign(new Error("404"), { status: 404 }));
    const v = routes.get[hit];
    return typeof v === "function" ? v(url) : Promise.resolve(v);
  });
  api.post.mockImplementation((url, body) => {
    const hit = pick(routes.post, url);
    if (!hit) return Promise.resolve({ ok: true });
    const v = routes.post[hit];
    return typeof v === "function" ? v(url, body) : Promise.resolve(v);
  });
});

function scope(items) {
  routes.get["/api/study/topics"] = { items };
}

// ── the declared mapping ────────────────────────────────────────────────────

test("mapping accounts for all 72 English microtopics exactly once, with no parts-of-speech module", () => {
  const mapped = MODULES.flatMap((m) => m.topics.map((t) => t.id));
  const excluded = EXCLUDED_TOPICS.map((t) => t.id);
  expect(mapped).toHaveLength(48);
  expect(new Set([...mapped, ...excluded]).size).toBe(72);
  expect(mapped.length + excluded.length).toBe(72);
  expect(MODULES.map((m) => m.id)).toEqual(["pj", "err", "imp", "cloze", "rc", "voc", "ce", "sc"]);
  expect(MODULES.find((m) => /parts of speech/i.test(m.name))).toBeUndefined();
  // narration is a topic inside sentence construction, not a module
  expect(MODULE_BY_ID.sc.topics.map((t) => t.label)).toContain("Direct → indirect");
});

// EWP writing-assessment criteria: migration 205 map targets, never MCQ (CAT-ENG-2).
const EWP_CRITERIA = [
  "5db857e5-5b9d-2f80-0046-1978c199ed85", // Prepositions
  "b790ab2c-17e8-9025-f313-2c44d24dac8d", // Articles
  "aa680736-24d9-abb2-d7f2-ad3bcb2acb77", // Tense
  "b9facc82-38d7-f725-7c97-8b5894c157f0", // Subject-Verb Agreement
  "c6beb287-3fef-397f-e204-57f8e4053328", // Pronoun Reference
  "aca53761-13fc-65c9-bd3c-9f324e9a589f", // Modifiers
  "84fae1ba-f1d4-98da-1c09-45c51ceb2e22", // Redundancy
  "1ea65bf4-15e7-e99a-3687-b3e324f4b5b9", // Collocations
  "640b124b-d77a-5052-7d60-c5263b23bbd8", // Formal Vocabulary
  "c777f14a-2058-a3ec-1208-bb4b36e2a19a", // Punctuation
  "1ecdc0ab-2bc0-7ea9-2d55-064bd36f0cdc", // Sentence Structure
];

test("EWP writing-assessment criteria feed no drill module and are excluded as writing assessment", () => {
  const mapped = new Set(MODULES.flatMap((m) => m.topics.map((t) => t.id)));
  for (const id of EWP_CRITERIA) {
    expect(mapped.has(id)).toBe(false);
    expect(EXCLUDED_TOPICS.filter((t) => t.id === id)).toEqual([
      expect.objectContaining({ id, reason: "writing assessment" }),
    ]);
  }
});

test("scopeModules narrows to locked topics and separates the unpractiseable", () => {
  const s = scopeModules([topicRow(SYN, 12, 40), topicRow(ANT, 0)]);
  const voc = s.find((x) => x.module.id === "voc");
  expect(voc.locked.map((t) => t.id)).toEqual([SYN, ANT]);
  expect(voc.practiceable.map((t) => t.id)).toEqual([SYN]);
  expect(voc.verified).toBe(12);
  expect(voc.mastery).toBe(40);
  expect(s.find((x) => x.module.id === "pj").locked).toHaveLength(0);
});

// ── CAT-ENG-3: authored questions count as drillable (one number) ──────────

const QUANT = "90dc72e9-64e2-4107-8ffc-5f4c3d609cbe";
const PREP_ART = "f9c12eec-a497-4d10-b219-2da6b28a92f7";

test("Quantifiers sits in Common Errors right after Prepositions & articles (CE3-a)", () => {
  const ce = MODULE_BY_ID.ce.topics;
  const i = ce.findIndex((t) => t.id === PREP_ART);
  expect(ce[i + 1]).toEqual({ id: QUANT, label: "Quantifiers" });
  expect(MODULES.filter((m) => m.topics.some((t) => t.id === QUANT)).map((m) => m.id)).toEqual(["ce"]);
});

test("a topic with only authored questions is practiceable from authored_count alone", () => {
  const s = scopeModules([{ ...topicRow(QUANT, 0), authored_count: 32 }]);
  const ce = s.find((x) => x.module.id === "ce");
  expect(ce.practiceable.map((t) => t.id)).toEqual([QUANT]);
  expect(ce.practiceable[0].verified).toBe(32);
  expect(ce.verified).toBe(32);
});

test("module totals sum verified PYQs and authored rows; a PYQ-only topic is unchanged", () => {
  const s = scopeModules([topicRow(SYN, 12, 40), { ...topicRow(ANT, 3), authored_count: 5 }]);
  const voc = s.find((x) => x.module.id === "voc");
  expect(voc.practiceable.map((t) => [t.id, t.verified])).toEqual([[SYN, 12], [ANT, 8]]);
  expect(voc.verified).toBe(20);
});

test("the drills page shows one count and never says PYQ or authored (CE3-c)", async () => {
  scope([{ ...topicRow(QUANT, 0), authored_count: 32 }]);
  render(<EnglishDrills />);
  const card = await screen.findByTestId("ed-module-ce");
  expect(card).toHaveTextContent("32 questions");
  expect(screen.getByTestId("ed-verified")).toHaveTextContent("32");
  expect(document.body.textContent).not.toMatch(/PYQ|authored|past-paper/i);
  fireEvent.click(card);
  expect(screen.queryByTestId("ed-topic-empty")).toBeNull();
  expect(await screen.findByTestId("ed-set-start")).toHaveTextContent("32 reviewed questions");
  expect(document.body.textContent).not.toMatch(/PYQ|authored|past-paper/i);
});

test("nothing on the device maps an arrangement to an option (EWP-SW-2-FIX1)", () => {
  expect(drillEngine.matchArrangement).toBeUndefined();
});

// A stand-in for the server's resolution (SW2F-b): an option's own order, then
// any accepted order -> the key, else 422 order_not_in_choices.
function resolvingAnswerRoute(optionOrders, accepted = [], key = null) {
  return (url, body) => {
    if (!Array.isArray(body.arrangement)) return Promise.resolve({ ok: true });
    const same = (a, b) => a.join() === b.join();
    const hit = Object.entries(optionOrders).find(([, o]) => same(o, body.arrangement));
    if (hit) return Promise.resolve({ ok: true, selected_option_id: hit[0] });
    if (accepted.some((o) => same(o, body.arrangement))) return Promise.resolve({ ok: true, selected_option_id: key });
    return Promise.reject(Object.assign(new Error("422"), { status: 422, detail: { code: "order_not_in_choices" } }));
  };
}

// ── scope + honest empty states ────────────────────────────────────────────

test("no locked English coverage renders an honest empty state, never questions", async () => {
  scope([]);
  render(<EnglishDrills />);
  expect(await screen.findByTestId("ed-no-scope")).toHaveTextContent("no locked English Language coverage");
  expect(screen.queryByTestId("ed-module-pj")).toBeNull();
});

test("a module with none of its topics locked names what is missing", async () => {
  scope([topicRow(SYN, 5)]);
  render(<EnglishDrills />);
  const card = await screen.findByTestId("ed-module-pj");
  expect(card).toHaveTextContent("Not in your exam");
  fireEvent.click(card);
  expect(screen.getByTestId("ed-module-empty")).toHaveTextContent("Sentence rearrangement, Logical order");
  expect(screen.queryByTestId("ed-set-start")).toBeNull();
});

test("a locked topic with zero verified questions says so", async () => {
  scope([topicRow(ANT, 0)]);
  render(<EnglishDrills />);
  fireEvent.click(await screen.findByTestId("ed-module-voc"));
  expect(screen.getByTestId("ed-topic-empty")).toHaveTextContent("No reviewed questions yet for “Antonyms”");
  // PRACTICE-1: the "Not in your exam's coverage" line is gone.
  expect(screen.queryByTestId("ed-not-locked")).toBeNull();
  expect(screen.queryByText(/Not in your exam.s coverage/)).toBeNull();
});

test("launch goes through the subject practice endpoint; 409 is an empty state, not an error", async () => {
  scope([topicRow(SYN, 3)]);
  routes.post["/api/study/subjects/"] = () => Promise.reject(Object.assign(new Error("none"), { status: 409 }));
  render(<EnglishDrills />);
  fireEvent.click(await screen.findByTestId("ed-module-voc"));
  fireEvent.click(screen.getByText("Start set →"));
  expect(await screen.findByTestId("ed-set-empty")).toBeInTheDocument();
  expect(api.post).toHaveBeenCalledWith(`/api/study/subjects/${ENGLISH_SUBJECT_ID}/practice/start`, {
    mode: "interactive_practice",
    presentation_mode: "practise",
    topic_id: SYN,
  });
  // 409 = no verified set; topic_pyq would assemble the same set, so no fallback.
  expect(api.post).toHaveBeenCalledTimes(1);
});

test("launch posts interactive_practice with presentation_mode practise by default", async () => {
  scope([topicRow(SYN, 1, 20)]);
  routes.post["/api/study/subjects/"] = { kind: "pyq_practice", route: "/x", attempt_id: "att-1" };
  routes.get["/api/study/mocks/attempts/att-1"] = MCQ_ATTEMPT;
  render(<EnglishDrills />);
  fireEvent.click(await screen.findByTestId("ed-module-voc"));
  fireEvent.click(screen.getByText("Start set →"));
  expect(await screen.findByTestId("ed-answering")).toBeInTheDocument();
  const launches = api.post.mock.calls.filter(([url]) => url.endsWith("/practice/start"));
  expect(launches).toEqual([
    [
      `/api/study/subjects/${ENGLISH_SUBJECT_ID}/practice/start`,
      { mode: "interactive_practice", presentation_mode: "practise", topic_id: SYN },
    ],
  ]);
});

test("a 4xx for interactive_practice falls back to topic_pyq with a console warning", async () => {
  scope([topicRow(SYN, 1, 20)]);
  const warn = jest.spyOn(console, "warn").mockImplementation(() => {});
  routes.post["/api/study/subjects/"] = (url, body) =>
    body.mode === "interactive_practice"
      ? Promise.reject(Object.assign(new Error("unknown practice mode"), { status: 422 }))
      : Promise.resolve({ kind: "pyq_practice", route: "/x", attempt_id: "att-1" });
  routes.get["/api/study/mocks/attempts/att-1"] = MCQ_ATTEMPT;
  render(<EnglishDrills />);
  fireEvent.click(await screen.findByTestId("ed-module-voc"));
  fireEvent.click(screen.getByText("Start set →"));
  expect(await screen.findByTestId("ed-answering")).toBeInTheDocument();
  const launches = api.post.mock.calls.filter(([url]) => url.endsWith("/practice/start")).map(([, b]) => b);
  expect(launches).toEqual([
    { mode: "interactive_practice", presentation_mode: "practise", topic_id: SYN },
    { mode: "topic_pyq", topic_id: SYN },
  ]);
  expect(warn).toHaveBeenCalledWith(expect.stringContaining("interactive_practice"));
  // The topic_pyq attempt (no presentation_mode) renders in the shared shell
  // with no Check: answer → finish → review, as before.
  expect(screen.getByTestId("ps-shell")).toHaveAttribute("data-presentation", "none");
  fireEvent.click(screen.getByTestId("ed-opt-0"));
  expect(screen.queryByText("Check answer")).toBeNull();
  expect(screen.getByText(/Check set \(1\/1\)/)).toBeInTheDocument();
  warn.mockRestore();
});

test("the Learn | Practise choice is sent at launch and remembered on this device", async () => {
  scope([topicRow(SYN, 1, 20)]);
  routes.post["/api/study/subjects/"] = { attempt_id: "att-1" };
  routes.get["/api/study/mocks/attempts/att-1"] = MCQ_ATTEMPT;
  const first = render(<EnglishDrills />);
  fireEvent.click(await screen.findByTestId("ed-module-voc"));
  expect(screen.getByTestId("ed-mode-practise")).toHaveAttribute("aria-pressed", "true");
  fireEvent.click(screen.getByTestId("ed-mode-learn"));
  expect(screen.getByTestId("ed-mode-learn")).toHaveAttribute("aria-pressed", "true");
  expect(screen.queryByTestId("ed-mode-timed")).toBeNull();
  fireEvent.click(screen.getByText("Start set →"));
  expect(await screen.findByTestId("ed-answering")).toBeInTheDocument();
  expect(api.post.mock.calls.filter(([url]) => url.endsWith("/practice/start")).map(([, b]) => b)).toEqual([
    { mode: "interactive_practice", presentation_mode: "learn", topic_id: SYN },
  ]);
  first.unmount();
  window.localStorage.removeItem(`ccp-english-drills:attempt:${SYN}`);
  render(<EnglishDrills />);
  fireEvent.click(await screen.findByTestId("ed-module-voc"));
  expect(screen.getByTestId("ed-mode-learn")).toHaveAttribute("aria-pressed", "true");
});

// ── answer → check → verdict ────────────────────────────────────────────────

test("without Check (no presentation mode), answers save; checking the set submits, then the verdict buzzes", async () => {
  scope([topicRow(SYN, 1, 20)]);
  routes.post["/api/study/subjects/"] = { kind: "pyq_practice", route: "/x", attempt_id: "att-1" };
  routes.get["/api/study/mocks/attempts/att-1/review"] = {
    questions: [
      {
        question_id: "q1",
        selected_option_id: "o2",
        is_correct: false,
        explanation: "Candid means frank and open.",
        pyq_explanation: null,
        question_snapshot: { ...MCQ_ATTEMPT.questions[0], correct_option_id: "o1" },
      },
    ],
  };
  routes.get["/api/study/mocks/attempts/att-1"] = MCQ_ATTEMPT;
  render(<EnglishDrills />);
  fireEvent.click(await screen.findByTestId("ed-module-voc"));
  fireEvent.click(screen.getByText("Start set →"));
  expect(await screen.findByTestId("ed-answering")).toBeInTheDocument();
  expect(window.localStorage.getItem(`ccp-english-drills:attempt:${SYN}`)).toBe("att-1");

  fireEvent.click(screen.getByTestId("ed-opt-1"));
  await waitFor(() =>
    expect(api.post).toHaveBeenCalledWith(
      "/api/study/mocks/attempts/att-1/answer",
      expect.objectContaining({ question_id: "q1", selected_option_id: "o2" }),
      { autosave: true },
    ),
  );

  fireEvent.click(screen.getByText(/Check set/));
  expect(await screen.findByTestId("ed-review")).toBeInTheDocument();
  expect(api.post).toHaveBeenCalledWith("/api/study/mocks/attempts/att-1/submit", { claimed_answered_count: 1 });
  expect(screen.getByTestId("ed-feedback")).toHaveTextContent("Not quite — the answer is (a)");
  expect(screen.getByTestId("ed-explanation")).toHaveTextContent("Candid means frank and open.");
  expect(sound.playVerdict).toHaveBeenCalledWith(false);
  expect(sound.shake).toHaveBeenCalled();
  expect(screen.getByTestId("ed-score")).toHaveTextContent("0");
});

test("answer saves send increasing cumulative active seconds, not 0 (IPL-9)", async () => {
  let clock = Date.parse("2026-12-17T10:00:00Z");
  const nowSpy = jest.spyOn(Date, "now").mockImplementation(() => clock);
  try {
    scope([topicRow(SYN, 1, 20)]);
    routes.post["/api/study/subjects/"] = { kind: "pyq_practice", route: "/x", attempt_id: "att-1" };
    routes.get["/api/study/mocks/attempts/att-1"] = MCQ_ATTEMPT;
    render(<EnglishDrills />);
    fireEvent.click(await screen.findByTestId("ed-module-voc"));
    fireEvent.click(screen.getByText("Start set →"));
    expect(await screen.findByTestId("ed-answering")).toBeInTheDocument();
    // The shell points the timer at the first question in an effect that runs
    // after the question first renders. Let it run before moving the clock, or
    // the 7 seconds below pass before the timer has started and the save says 0.
    await act(async () => {});

    const saves = () =>
      api.post.mock.calls
        .filter(([url]) => url === "/api/study/mocks/attempts/att-1/answer")
        .map(([, body]) => body.time_spent_sec);
    clock += 7000;
    fireEvent.click(screen.getByTestId("ed-opt-1"));
    await waitFor(() => expect(saves()).toEqual([7]));
    clock += 5000;
    fireEvent.click(screen.getByTestId("ed-opt-0"));
    await waitFor(() => expect(saves()).toEqual([7, 12]));
  } finally {
    nowSpy.mockRestore();
  }
});

// ── parajumbles: N segments from the data ───────────────────────────────────

test("a reviewed parajumble renders all N segments and the server resolves the posted order", async () => {
  scope([topicRow(PJ, 1)]);
  routes.post["/api/study/subjects/"] = { attempt_id: "att-2" };
  routes.get["/api/study/mocks/attempts/att-2"] = SEQ_ATTEMPT;
  routes.post["/api/study/mocks/attempts/att-2/answer"] = resolvingAnswerRoute(SEQ.option_orders);
  render(<EnglishDrills />);
  fireEvent.click(await screen.findByTestId("ed-module-pj"));
  fireEvent.click(screen.getByText("Start set →"));
  const list = await screen.findByTestId("ed-pj-list");
  expect(within(list).getAllByRole("button")).toHaveLength(5); // SSC CGL: 5, not a hardcoded 4
  expect(screen.getByTestId("ed-pj-code")).toHaveTextContent("A B C D E");

  // tap-swap C and D → A B D C E: not an option on the paper
  fireEvent.click(screen.getByTestId("ed-pj-row-2"));
  fireEvent.click(screen.getByTestId("ed-pj-row-3"));
  fireEvent.click(screen.getByText("Use this order"));
  // The PYQ wording is unchanged (SW2F-e); the server refused, nothing local.
  expect(await screen.findByTestId("ed-pj-note")).toHaveTextContent(
    "That order isn’t one of the answer choices on the paper. Rearrange and try again.",
  );
  expect(api.post).toHaveBeenCalledWith(
    "/api/study/mocks/attempts/att-2/answer",
    expect.objectContaining({ question_id: "pq1", arrangement: ["A", "B", "D", "C", "E"] }),
    { autosave: true },
  );
  expect(screen.queryByTestId("ed-save-failed")).toBeNull();

  // swap A and B → B A D C E == option p1
  fireEvent.click(screen.getByTestId("ed-pj-row-0"));
  fireEvent.click(screen.getByTestId("ed-pj-row-1"));
  expect(screen.getByTestId("ed-pj-code")).toHaveTextContent("B A D C E");
  fireEvent.click(screen.getByText("Use this order"));
  await waitFor(() =>
    expect(api.post).toHaveBeenCalledWith(
      "/api/study/mocks/attempts/att-2/answer",
      expect.objectContaining({ question_id: "pq1", arrangement: ["B", "A", "D", "C", "E"] }),
      { autosave: true },
    ),
  );
  // The device never sends an option of its own for a sequence answer.
  const bodies = api.post.mock.calls.filter(([u]) => u.endsWith("/answer")).map(([, b]) => b);
  expect(bodies.every((b) => !("selected_option_id" in b))).toBe(true);
  expect(await screen.findByTestId("ed-pj-chosen")).toHaveTextContent("Answer saved · option");
  expect(screen.queryByTestId("ed-pj-note")).toBeNull();
});

// ── EWP-SW-2-FIX1: a workshop Combine item accepts every correct order ─────

const CMB_SEQ = {
  kind: "authored",
  lead: "Combine the parts into one correct sentence.",
  tail: "",
  segments: [
    { label: "P", text: "although" },
    { label: "Q", text: "the match went ahead" },
    { label: "R", text: "it had rained all afternoon" },
  ],
  option_orders: { c1: ["P", "Q", "R"], c2: ["Q", "P", "R"], c3: ["R", "P", "Q"], c4: ["Q", "R", "P"] },
};
const CMB_ATTEMPT = {
  attempt_id: "att-9",
  status: "in_progress",
  questions: [
    {
      question_id: "cq1",
      question_text: "Combine the parts into one correct sentence.",
      options: ["c1", "c2", "c3", "c4"].map((id, i) => ({ id, option_text: CMB_SEQ.option_orders[id].join(" "), display_order: i })),
      stimuli: [],
      sequence: CMB_SEQ,
      selected_option_id: null,
      arrangement: null,
    },
  ],
};

async function openCombine(answerRoute) {
  scope([topicRow(PJ, 1)]);
  routes.post["/api/study/subjects/"] = { attempt_id: "att-9" };
  routes.get["/api/study/mocks/attempts/att-9"] = CMB_ATTEMPT;
  routes.post["/api/study/mocks/attempts/att-9/answer"] = answerRoute;
  render(<EnglishDrills />);
  fireEvent.click(await screen.findByTestId("ed-module-pj"));
  fireEvent.click(screen.getByText("Start set →"));
  await screen.findByTestId("ed-pj-list");
}

// The server's authored behaviour (SW2F2-a/b): any arrangement of the labels
// saves, unresolved, and the reply never names an option.
function authoredAnswerRoute(labels) {
  return (url, body) => {
    if (!Array.isArray(body.arrangement)) return Promise.resolve({ ok: true });
    const ok = body.arrangement.length === labels.length && labels.every((l) => body.arrangement.includes(l));
    return ok
      ? Promise.resolve({ ok: true, idempotent: false })
      : Promise.reject(Object.assign(new Error("422"), { status: 422, detail: { code: "invalid_arrangement" } }));
  };
}

test("an authored arrangement is posted and saved without naming or highlighting an option", async () => {
  // The fronted clause: Although it had rained all afternoon, the match went ahead.
  await openCombine(authoredAnswerRoute(["P", "Q", "R"]));
  fireEvent.click(screen.getByTestId("ed-pj-row-1"));
  fireEvent.click(screen.getByTestId("ed-pj-row-2")); // P Q R -> P R Q
  expect(screen.getByTestId("ed-pj-code")).toHaveTextContent("P R Q");
  fireEvent.click(screen.getByText("Use this order"));
  await waitFor(() =>
    expect(api.post).toHaveBeenCalledWith(
      "/api/study/mocks/attempts/att-9/answer",
      expect.objectContaining({ question_id: "cq1", arrangement: ["P", "R", "Q"] }),
      { autosave: true },
    ),
  );
  const chosen = await screen.findByTestId("ed-pj-chosen");
  expect(chosen).toHaveTextContent(/^Answer saved$/);
  expect(document.querySelectorAll(".ed-opt[aria-pressed=\"true\"]")).toHaveLength(0);
  expect(screen.queryByTestId(/^ed-opt-/)).toBeNull();
  expect(screen.getByTestId("ed-sync")).toHaveTextContent("1 answered");
  const bodies = api.post.mock.calls.filter(([u]) => u.endsWith("/answer")).map(([, b]) => b);
  expect(bodies.every((b) => !("selected_option_id" in b))).toBe(true);
});

test("an authored item never says an arrangement is not one of the choices", async () => {
  await openCombine(authoredAnswerRoute(["P", "Q", "R"]));
  fireEvent.click(screen.getByTestId("ed-pj-row-0"));
  fireEvent.click(screen.getByTestId("ed-pj-row-2")); // P Q R -> R Q P: a wrong order, still saved
  fireEvent.click(screen.getByText("Use this order"));
  expect(await screen.findByTestId("ed-pj-chosen")).toHaveTextContent("Answer saved");
  expect(screen.queryByTestId("ed-pj-note")).toBeNull();
  expect(document.body.textContent).not.toMatch(/one of the (listed|answer) choices/);
  expect(screen.queryByTestId("ed-save-failed")).toBeNull();
});

test("an authored item resumes its saved arrangement as answered", async () => {
  scope([topicRow(PJ, 1)]);
  routes.post["/api/study/subjects/"] = { attempt_id: "att-9" };
  routes.get["/api/study/mocks/attempts/att-9"] = {
    ...CMB_ATTEMPT,
    questions: [{ ...CMB_ATTEMPT.questions[0], arrangement: ["P", "R", "Q"] }],
  };
  render(<EnglishDrills />);
  fireEvent.click(await screen.findByTestId("ed-module-pj"));
  fireEvent.click(screen.getByText("Start set →"));
  await screen.findByTestId("ed-pj-list");
  expect(screen.getByTestId("ed-pj-code")).toHaveTextContent("P R Q");
  expect(screen.getByTestId("ed-pj-chosen")).toHaveTextContent(/^Answer saved$/);
  expect(screen.getByTestId("ed-sync")).toHaveTextContent("1 answered");
});

test("drag-and-drop moves a segment", async () => {
  scope([topicRow(PJ, 1)]);
  routes.post["/api/study/subjects/"] = { attempt_id: "att-2" };
  routes.get["/api/study/mocks/attempts/att-2"] = SEQ_ATTEMPT;
  render(<EnglishDrills />);
  fireEvent.click(await screen.findByTestId("ed-module-pj"));
  fireEvent.click(screen.getByText("Start set →"));
  await screen.findByTestId("ed-pj-list");
  const dt = { setData: jest.fn(), effectAllowed: "" };
  fireEvent.dragStart(screen.getByTestId("ed-pj-row-4"), { dataTransfer: dt });
  fireEvent.dragOver(screen.getByTestId("ed-pj-row-0"), { dataTransfer: dt });
  fireEvent.drop(screen.getByTestId("ed-pj-row-0"), { dataTransfer: dt });
  expect(screen.getByTestId("ed-pj-code")).toHaveTextContent("E A B C D");
});

test("a parajumble without a reviewed order falls back to plain MCQ", async () => {
  scope([topicRow(PJ, 1)]);
  routes.post["/api/study/subjects/"] = { attempt_id: "att-3" };
  routes.get["/api/study/mocks/attempts/att-3"] = {
    ...SEQ_ATTEMPT,
    attempt_id: "att-3",
    questions: [{ ...SEQ_ATTEMPT.questions[0], sequence: null }],
  };
  render(<EnglishDrills />);
  fireEvent.click(await screen.findByTestId("ed-module-pj"));
  fireEvent.click(screen.getByText("Start set →"));
  expect(await screen.findByTestId("ed-mcq-fallback")).toBeInTheDocument();
  expect(screen.queryByTestId("ed-pj-list")).toBeNull();
  expect(screen.getAllByTestId(/^ed-opt-/)).toHaveLength(4);
});

// ── account is the source of truth; the device only remembers the attempt id

test("reopening resumes the server copy of an in-progress set", async () => {
  scope([topicRow(SYN, 1)]);
  window.localStorage.setItem(`ccp-english-drills:attempt:${SYN}`, "att-1");
  routes.get["/api/study/mocks/attempts/att-1"] = {
    ...MCQ_ATTEMPT,
    questions: [{ ...MCQ_ATTEMPT.questions[0], selected_option_id: "o1" }],
  };
  render(<EnglishDrills />);
  fireEvent.click(await screen.findByTestId("ed-module-voc"));
  expect(await screen.findByTestId("ed-answering")).toBeInTheDocument();
  expect(screen.getByTestId("ed-opt-0")).toHaveAttribute("aria-pressed", "true");
  expect(api.post).not.toHaveBeenCalled();
});

test("a stale resume pointer is dropped and the set can start fresh", async () => {
  scope([topicRow(SYN, 1)]);
  window.localStorage.setItem(`ccp-english-drills:attempt:${SYN}`, "gone");
  render(<EnglishDrills />);
  fireEvent.click(await screen.findByTestId("ed-module-voc"));
  expect(await screen.findByTestId("ed-set-start")).toBeInTheDocument();
  await act(async () => {});
  expect(window.localStorage.getItem(`ccp-english-drills:attempt:${SYN}`)).toBeNull();
});

// ── IPL-3: practice shell — sets, Check, answer lock ────────────────────────

const PASSAGE = [{ id: "st-1", stimulus_type: "passage", content_text: "A shared reading passage.", display_order: 1 }];

const SET_ATTEMPT = {
  attempt_id: "att-5",
  status: "in_progress",
  presentation_mode: "practise",
  questions: ["r1", "r2"].map((id) => ({
    question_id: id,
    question_text: `Question about the passage ${id}.`,
    options: [
      { id: `${id}-a`, option_text: "Right", display_order: 1, source_label: "(a)" },
      { id: `${id}-b`, option_text: "Wrong", display_order: 2, source_label: "(b)" },
    ],
    stimuli: PASSAGE,
    stimulus_set_key: "pyq_stimulus:pst-9",
    sequence: null,
    selected_option_id: null,
    checked: false,
  })),
};

function checkOf(qid, ok) {
  return {
    question_id: qid,
    checked: true,
    checked_at: "2026-12-17T00:00:00Z",
    correct_option_id: `${qid}-a`,
    correct_order: null,
    numeric_answer_spec: null,
    question_snapshot: { options: SET_ATTEMPT.questions[0].options.map((o) => ({ ...o, id: o.id.replace("r1", qid) })) },
    selected_option_id: ok ? `${qid}-a` : `${qid}-b`,
    is_correct: ok,
    explanation: "The passage says so in its second line.",
    pyq_explanation: null,
    solution_strategies: [],
    stimulus_solution_strategies: [],
  };
}

async function openSet() {
  scope([topicRow(SYN, 2)]);
  routes.post["/api/study/subjects/"] = { attempt_id: "att-5" };
  routes.get["/api/study/mocks/attempts/att-5"] = SET_ATTEMPT;
  render(<EnglishDrills />);
  fireEvent.click(await screen.findByTestId("ed-module-voc"));
  fireEvent.click(screen.getByText("Start set →"));
  await screen.findByTestId("ps-set");
}

test("a reading set shows its passage once for all its questions", async () => {
  await openSet();
  expect(screen.getAllByText("A shared reading passage.")).toHaveLength(1);
  expect(screen.getAllByTestId(/^ps-question-/)).toHaveLength(2);
  expect(screen.queryByTestId("ed-passage")).toBeNull();
});

test("practise: check one answer — verdict, buzzer, locked; finishing marks it in the review", async () => {
  routes.post["/api/study/mocks/attempts/att-5/questions/r1/check"] = checkOf("r1", false);
  await openSet();
  const q1 = screen.getByTestId("ps-question-r1");
  expect(within(q1).queryByText("Check answer")).toBeNull();
  fireEvent.click(within(q1).getByTestId("ed-opt-1"));
  fireEvent.click(within(q1).getByText("Check answer"));
  expect(await screen.findByTestId("ps-verdict-r1")).toHaveTextContent("Not quite — the answer is (a)");
  expect(api.post).toHaveBeenCalledWith(
    "/api/study/mocks/attempts/att-5/answer",
    expect.objectContaining({ question_id: "r1", selected_option_id: "r1-b" }),
    { autosave: true },
  );
  expect(api.post).toHaveBeenCalledWith("/api/study/mocks/attempts/att-5/questions/r1/check");
  expect(sound.playVerdict).toHaveBeenCalledWith(false);
  within(q1).getAllByTestId(/^ed-opt-/).forEach((b) => expect(b).toBeDisabled());

  routes.get["/api/study/mocks/attempts/att-5/review"] = {
    questions: [
      { question_id: "r1", selected_option_id: "r1-b", is_correct: false, explanation: "x", pyq_explanation: null,
        question_snapshot: { ...SET_ATTEMPT.questions[0], correct_option_id: "r1-a" } },
    ],
  };
  sound.playVerdict.mockClear();
  fireEvent.click(screen.getByText(/Finish set/));
  expect(await screen.findByTestId("ed-review")).toBeInTheDocument();
  expect(screen.getByTestId("ed-checked-mark")).toBeInTheDocument();
  // Its verdict already played at check time.
  expect(sound.playVerdict).not.toHaveBeenCalled();
});

test("a late answer save refused 409 answer_locked is not shown as an error", async () => {
  routes.post["/api/study/mocks/attempts/att-5/answer"] = () =>
    Promise.reject(Object.assign(new Error("locked"), { status: 409, code: "answer_locked", detail: { code: "answer_locked" } }));
  await openSet();
  fireEvent.click(within(screen.getByTestId("ps-question-r2")).getByTestId("ed-opt-0"));
  await waitFor(() =>
    expect(api.post).toHaveBeenCalledWith("/api/study/mocks/attempts/att-5/answer", expect.objectContaining({ question_id: "r2" }), { autosave: true }),
  );
  await act(async () => {});
  expect(screen.queryByTestId("ed-save-failed")).toBeNull();
  expect(screen.getByTestId("ed-sync")).not.toHaveTextContent("not saved");
});

test("a parajumble answers by keyboard through the shared reorder list", async () => {
  scope([topicRow(PJ, 1)]);
  routes.post["/api/study/subjects/"] = { attempt_id: "att-2" };
  routes.get["/api/study/mocks/attempts/att-2"] = SEQ_ATTEMPT;
  render(<EnglishDrills />);
  fireEvent.click(await screen.findByTestId("ed-module-pj"));
  fireEvent.click(screen.getByText("Start set →"));
  await screen.findByTestId("ed-pj-list");
  fireEvent.keyDown(screen.getByTestId("ed-pj-row-1"), { key: " " });
  fireEvent.keyDown(screen.getByTestId("ed-pj-row-1"), { key: "ArrowUp" });
  fireEvent.keyDown(screen.getByTestId("ed-pj-row-0"), { key: " " });
  expect(screen.getByTestId("ed-pj-code")).toHaveTextContent("B A C D E");
  expect(screen.getByTestId("ed-pj-live")).toHaveTextContent("Part B dropped at position 1 of 5.");
});

// ── IPL-5: interaction primitives through the drills tenant ─────────────────

const TEXT_ATTEMPT = {
  attempt_id: "att-7",
  status: "in_progress",
  presentation_mode: "practise",
  questions: [
    {
      question_id: "tx1",
      question_text: "One word for a fear of heights.",
      options: [
        { id: "tx1-a", option_text: "Acrophobia", display_order: 1, source_label: "(a)" },
        { id: "tx1-b", option_text: "Hydrophobia", display_order: 2, source_label: "(b)" },
      ],
      stimuli: [],
      stimulus_set_key: null,
      sequence: null,
      selected_option_id: null,
      checked: false,
      interaction: { kind: "text_entry", max_len: 20 },
      text_answer: "acro",
    },
  ],
};

test("a text_entry item resumes the typed answer, saves text_answer, and shows the accepted form after Check", async () => {
  scope([topicRow(SYN, 1)]);
  window.localStorage.setItem(`ccp-english-drills:attempt:${SYN}`, "att-7");
  routes.get["/api/study/mocks/attempts/att-7"] = TEXT_ATTEMPT;
  routes.post["/api/study/mocks/attempts/att-7/questions/tx1/check"] = {
    question_id: "tx1",
    checked: true,
    correct_option_id: "tx1-a",
    question_snapshot: { options: TEXT_ATTEMPT.questions[0].options },
    is_correct: true,
    interaction_reveal: { kind: "text_entry", max_len: 20, answer: "Acrophobia" },
    solution_strategies: [],
    stimulus_solution_strategies: [],
  };
  render(<EnglishDrills />);
  fireEvent.click(await screen.findByTestId("ed-module-voc"));
  const input = await screen.findByTestId("ps-text-tx1");
  expect(input).toHaveValue("acro");
  expect(screen.queryByTestId("ed-opt-0")).toBeNull();
  expect(screen.getByTestId("ed-sync")).toHaveTextContent("1 answered");
  fireEvent.change(input, { target: { value: " Acrophobia " } });
  fireEvent.click(screen.getByText("Check answer"));
  expect(await screen.findByTestId("ps-verdict-tx1")).toHaveTextContent("Correct");
  expect(api.post).toHaveBeenCalledWith(
    "/api/study/mocks/attempts/att-7/answer",
    expect.objectContaining({ question_id: "tx1", text_answer: " Acrophobia " }),
    { autosave: true },
  );
  expect(screen.getByTestId("ps-text-reveal-tx1")).toHaveTextContent("Acrophobia");
  expect(screen.getByTestId("ps-text-tx1")).toHaveAttribute("readonly");
});
