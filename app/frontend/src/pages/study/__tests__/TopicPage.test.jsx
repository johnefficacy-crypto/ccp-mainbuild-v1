import React from "react";
import fs from "fs";
import path from "path";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";

const mockGet = jest.fn();
const mockPost = jest.fn();
jest.mock("../../../lib/api", () => ({
  __esModule: true,
  api: { get: (...a) => mockGet(...a), post: (...a) => mockPost(...a) },
}));
// Synchronous math path: the snapshot must not depend on the lazy KaTeX chunk.
jest.mock("../mocks/components/questions/shared/MathRenderer", () => {
  // eslint-disable-next-line global-require
  const MarkdownSafe = require("../mocks/components/questions/shared/MarkdownSafe").default;
  return { __esModule: true, default: (props) => <MarkdownSafe {...props} /> };
});

// eslint-disable-next-line import/first
import TopicPage, { EMPTY_NOTE_COPY, PRACTICE_ERROR_COPY, PRACTICE_NONE_COPY } from "../TopicPage";
// eslint-disable-next-line import/first
import SubjectTopicTree from "../../../features/study/components/SubjectTopicTree";
// eslint-disable-next-line import/first
import page from "../../../features/study/topic-note/__tests__/fixtures/fin-tvm-annuities.page.json";

const TOPIC = page.topic.id;

function renderAt(url) {
  return render(
    <MemoryRouter initialEntries={[url]}>
      <Routes>
        <Route path="/app/study/topics/:topicId" element={<TopicPage />} />
        <Route path="/app/study/mocks/attempts/:attemptId" element={<div data-testid="attempt-page" />} />
      </Routes>
    </MemoryRouter>,
  );
}

let scrolled;
beforeEach(() => {
  mockGet.mockReset();
  mockPost.mockReset();
  scrolled = [];
  Element.prototype.scrollIntoView = function scrollIntoView() {
    scrolled.push(this.id);
  };
  jest.spyOn(console, "warn").mockImplementation(() => {});
});
afterEach(() => jest.restoreAllMocks());

test("fetches the topic note endpoint and renders the full fixture note", async () => {
  mockGet.mockResolvedValue(page);
  const { container } = renderAt(`/app/study/topics/${TOPIC}`);
  await screen.findByTestId("learn-view");
  expect(mockGet).toHaveBeenCalledWith(`/api/study/topics/${TOPIC}/note`);
  expect(screen.getByTestId("topic-breadcrumb").textContent).toContain("Finance");
  expect(screen.getByTestId("roadmap-state-chip").dataset.state).toBe("studied");
  expect(screen.getByTestId("note-remember").textContent).toContain("Multiply by (1 + r).");
  const types = new Set([...container.querySelectorAll("[data-block-type]")].map((n) => n.dataset.blockType));
  expect([...types].sort()).toEqual([
    "bullets", "confusion_pair", "faq", "figures", "flow", "formula", "key_terms",
    "mcq_angles", "paragraph", "subsection", "svg_figure", "table", "worked_example",
  ]);
  expect(container.querySelector('[data-testid="topic-page"]')).toMatchSnapshot();
});

test("sections carry s-<key> anchors in server order and the index links to them", async () => {
  mockGet.mockResolvedValue(page);
  const { container } = renderAt(`/app/study/topics/${TOPIC}`);
  await screen.findByTestId("learn-view");
  const ids = [...container.querySelectorAll('[data-testid="note-section"]')].map((s) => s.id);
  expect(ids).toEqual(page.notes[0].sections.map((s) => `s-${s.key}`));
  const index = screen.getByTestId("note-section-index");
  expect(index.querySelector(`a[href="#s-rates"]`)).toBeTruthy();
});

test("a #s-<key> deep link scrolls to that section", async () => {
  mockGet.mockResolvedValue(page);
  renderAt(`/app/study/topics/${TOPIC}#s-rates`);
  await screen.findByTestId("learn-view");
  await waitFor(() => expect(scrolled).toContain("s-rates"));
});

test("empty state: header, state chip and Practice, plus the quiet copy", async () => {
  mockGet.mockResolvedValue({
    ...page,
    notes: [],
    views_available: [],
    state: { kind: "macro", state: "mastered", weak: false, revise: true, score: 81, attempts: 3 },
    topic: { ...page.topic, children: [{ id: "child-1", name: "Perpetuities", level: "microtopic" }] },
  });
  renderAt(`/app/study/topics/${TOPIC}`);
  const empty = await screen.findByTestId("topic-note-empty");
  expect(empty.textContent).toBe(EMPTY_NOTE_COPY);
  expect(EMPTY_NOTE_COPY).not.toMatch(/[!]|sorry/i);
  expect(screen.queryByTestId("learn-view")).toBeNull();
  expect(screen.queryByTestId("topic-view-switcher")).toBeNull();
  expect(screen.getByTestId("roadmap-state-chip").dataset.state).toBe("mastered");
  expect(screen.getByTestId("topic-revise-badge")).toBeTruthy();
  expect(screen.getByTestId("topic-practice")).toBeTruthy();
  expect(screen.getByRole("link", { name: "Perpetuities" }).getAttribute("href")).toBe("/app/study/topics/child-1");
});

const PYQ = {
  kind: "pyq_topic",
  launch: { mode: "topic", target_id: TOPIC, exam_id: page.exam_id, limit: 200 },
};
const ROLLUP = {
  kind: "pyq_topic",
  launch: { mode: "topic_rollup", target_id: TOPIC, exam_id: page.exam_id, limit: 200 },
};

test.each([
  ["topic", PYQ],
  ["topic_rollup", ROLLUP],
])("pyq_topic (%s): the primary Practice starts /practice/start and opens the attempt", async (_mode, practice) => {
  mockGet.mockResolvedValue({ ...page, practice });
  mockPost.mockResolvedValue({ attempt_id: "att-pyq" });
  renderAt(`/app/study/topics/${TOPIC}`);
  const btn = await screen.findByTestId("topic-practice");
  expect(btn).toHaveAccessibleName("Practice this topic");
  expect(btn.disabled).toBe(false);
  expect(btn.getAttribute("aria-describedby")).toBeNull();
  fireEvent.click(btn);
  await screen.findByTestId("attempt-page");
  expect(mockPost).toHaveBeenCalledTimes(1);
  // The launch body exactly as served: no presentation_mode (IPL-1 default).
  expect(mockPost).toHaveBeenCalledWith("/api/study/mocks/practice/start", practice.launch);
  expect(mockPost.mock.calls[0][1]).not.toHaveProperty("presentation_mode");
});

test("the page offers no generated topic mock and no secondary practice link", async () => {
  mockGet.mockResolvedValue({ ...page, practice: PYQ });
  renderAt(`/app/study/topics/${TOPIC}`);
  await screen.findByTestId("topic-practice");
  // Header and footer render the same single control; nothing else offers practice.
  const buttons = screen.getAllByRole("button", { name: /practice|mock/i });
  expect(buttons.map((b) => b.dataset.testid).sort()).toEqual(["topic-practice", "topic-practice-footer"]);
  buttons.forEach((b) => expect(b).toHaveAccessibleName("Practice this topic"));
  const hrefs = screen.queryAllByRole("link").map((l) => l.getAttribute("href"));
  expect(hrefs.filter((h) => h && h.startsWith("/app/study/mocks"))).toEqual([]);
});

test("an unknown practice kind is treated as not startable", async () => {
  mockGet.mockResolvedValue({ ...page, practice: { kind: "topic_mock", start: { mode: "topic" } } });
  renderAt(`/app/study/topics/${TOPIC}`);
  const btn = await screen.findByTestId("topic-practice");
  expect(btn.disabled).toBe(true);
  fireEvent.click(btn);
  expect(mockPost).not.toHaveBeenCalled();
});

test("none: Practice is disabled with one line under it and never navigates", async () => {
  mockGet.mockResolvedValue({ ...page, practice: { kind: "none", reason: "not_practicable" } });
  renderAt(`/app/study/topics/${TOPIC}`);
  const btn = await screen.findByTestId("topic-practice");
  expect(btn.disabled).toBe(true);
  expect(screen.getByTestId("topic-practice-note").textContent).toBe(PRACTICE_NONE_COPY);
  expect(PRACTICE_NONE_COPY).not.toMatch(/[!]|sorry/i);
  expect(btn.getAttribute("aria-describedby")).toBe("topic-practice-note");
  fireEvent.click(btn);
  expect(mockPost).not.toHaveBeenCalled();
  expect(screen.queryByTestId("attempt-page")).toBeNull();
  expect(screen.queryAllByRole("link").map((l) => l.getAttribute("href"))).not.toContain("/app/study/mocks");
});

test.each([
  ["topic", PYQ],
  ["topic_rollup", ROLLUP],
])("pyq_topic (%s): a failed start shows the inline error and stays on the page", async (_mode, practice) => {
  mockGet.mockResolvedValue({ ...page, practice });
  mockPost.mockRejectedValue(Object.assign(new Error("x"), { status: 409 }));
  renderAt(`/app/study/topics/${TOPIC}`);
  fireEvent.click(await screen.findByTestId("topic-practice"));
  const err = await screen.findByTestId("topic-practice-error");
  expect(err.textContent).toBe(PRACTICE_ERROR_COPY);
  expect(screen.getByTestId("topic-page")).toBeTruthy();
  expect(screen.queryByTestId("attempt-page")).toBeNull();
  expect(err.querySelector("a")).toBeNull();
});

// ─── multi-note anchors ─────────────────────────────────────────────────────

function twoNotes() {
  const first = page.notes[0];
  const second = {
    ...first,
    card_id: "0b9c8a10-0000-4000-8000-000000000002",
    card_code: "fin-tvm-perpetuities",
    title: "Time value of money: perpetuities",
    sections: first.sections.filter((s) => ["perpetuity", "rates"].includes(s.key)),
  };
  return { ...page, notes: [first, second] };
}

test("multi-note page: every DOM id is unique and anchors are note-scoped", async () => {
  mockGet.mockResolvedValue(twoNotes());
  const { container } = renderAt(`/app/study/topics/${TOPIC}`);
  await screen.findByTestId("learn-view");
  const ids = [...container.querySelectorAll("[id]")].map((n) => n.id);
  expect(new Set(ids).size).toBe(ids.length);
  expect(container.querySelector("#n-fin-tvm-annuities")).toBeTruthy();
  expect(container.querySelector("#n-fin-tvm-perpetuities--s-rates")).toBeTruthy();
  expect(container.querySelector("#s-rates")).toBeNull();
});

test("multi-note page: the index is grouped under note titles", async () => {
  mockGet.mockResolvedValue(twoNotes());
  renderAt(`/app/study/topics/${TOPIC}`);
  await screen.findByTestId("learn-view");
  const index = screen.getAllByTestId("note-section-index")[0];
  const groups = [...index.querySelectorAll('[data-testid="note-index-group"]')];
  const desktop = groups.slice(groups.length / 2);
  expect(desktop.map((g) => g.querySelector("a").textContent)).toEqual([
    "Time value of money: annuities",
    "Time value of money: perpetuities",
  ]);
  expect(desktop[0].querySelector("a").getAttribute("href")).toBe("#n-fin-tvm-annuities");
  expect([...desktop[1].querySelectorAll("li a")].map((a) => a.getAttribute("href"))).toEqual([
    "#n-fin-tvm-perpetuities--s-perpetuity",
    "#n-fin-tvm-perpetuities--s-rates",
  ]);
});

test("multi-note page: a legacy #s-<key> scrolls to the first note with that key", async () => {
  mockGet.mockResolvedValue(twoNotes());
  renderAt(`/app/study/topics/${TOPIC}#s-rates`);
  await screen.findByTestId("learn-view");
  await waitFor(() => expect(scrolled).toContain("n-fin-tvm-annuities--s-rates"));
});

test("single-note page keeps s-<key> and an ungrouped index", async () => {
  mockGet.mockResolvedValue(page);
  const { container } = renderAt(`/app/study/topics/${TOPIC}`);
  await screen.findByTestId("learn-view");
  expect(container.querySelector("#s-rates")).toBeTruthy();
  expect(screen.queryAllByTestId("note-index-group")).toHaveLength(0);
});

test("a topic outside the plan shows a quiet not-found state", async () => {
  mockGet.mockRejectedValue(Object.assign(new Error("nf"), { status: 404 }));
  renderAt(`/app/study/topics/${TOPIC}`);
  expect(await screen.findByTestId("topic-page-not-found")).toBeTruthy();
});

test("409 not_planner_ready is not shown as 'not on your plan' (GATE-1)", async () => {
  mockGet.mockImplementation((path) =>
    path.endsWith("/note")
      ? Promise.reject(Object.assign(new Error("409"), { status: 409, detail: { reason: "not_planner_ready" } }))
      : Promise.resolve({ selected_exam: null }),
  );
  renderAt(`/app/study/topics/${TOPIC}`);
  expect(await screen.findByTestId("topic-page-not-ready")).toBeTruthy();
  expect(await screen.findByTestId("exam-not-ready")).toBeTruthy();
  expect(screen.queryByTestId("topic-page-not-found")).toBeNull();
});

test("hub tree rows link to the topic page", () => {
  render(
    <MemoryRouter>
      <SubjectTopicTree topics={[{ topic_id: "t-1", name: "Annuities", children: [] }]} />
    </MemoryRouter>,
  );
  expect(screen.getByTestId("topic-link-t-1").getAttribute("href")).toBe("/app/study/topics/t-1");
});

test("the route is mounted under StudyShell, not in the sidebar", () => {
  const src = fs.readFileSync(path.join(__dirname, "../../../routes/appRoutes.jsx"), "utf8");
  const shell = src.slice(src.indexOf('<Route path="/app/study" element={<StudyShell />}>'));
  const block = shell.slice(0, shell.indexOf("</Route>"));
  expect(block).toContain('<Route path="topics/:topicId" element={<TopicPage />} />');
  const sidebar = fs.readFileSync(path.join(__dirname, "../StudyShell.jsx"), "utf8");
  expect(sidebar).not.toContain("/app/study/topics");
});
