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
import TopicPage, { EMPTY_NOTE_COPY } from "../TopicPage";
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

test("Practice starts a topic mock for this topic and opens the attempt", async () => {
  mockGet.mockResolvedValue(page);
  mockPost.mockResolvedValue({ attempt_id: "att-9" });
  renderAt(`/app/study/topics/${TOPIC}`);
  fireEvent.click(await screen.findByTestId("topic-practice"));
  await screen.findByTestId("attempt-page");
  expect(mockPost).toHaveBeenCalledWith("/api/study/mocks/generated/start", page.practice);
  expect(page.practice).toMatchObject({ mode: "topic", topic_ids: [TOPIC] });
});

test("a topic outside the plan shows a quiet not-found state", async () => {
  mockGet.mockRejectedValue(Object.assign(new Error("nf"), { status: 404 }));
  renderAt(`/app/study/topics/${TOPIC}`);
  expect(await screen.findByTestId("topic-page-not-found")).toBeTruthy();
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
