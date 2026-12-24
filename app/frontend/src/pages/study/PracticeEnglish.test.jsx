// ENG-HUB-1: one English home — the grouped tree, the parajumble alias row,
// group sets, the Daily mix button, the Writing section and the redirects.
import React from "react";
import { MemoryRouter, Route, Routes, useLocation } from "react-router-dom";
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";

const mockGet = jest.fn();
const mockPost = jest.fn();
const mockNavigate = jest.fn();
jest.mock("../../lib/api", () => ({
  __esModule: true,
  api: { get: (...a) => mockGet(...a), post: (...a) => mockPost(...a) },
}));
jest.mock("../../shared/config/env", () => ({
  __esModule: true,
  ENABLE_DEMO_DATA: false,
  BACKEND_URL: "http://test.local",
  API_TIMEOUT_MS: 15000,
}));
jest.mock("react-router-dom", () => ({
  ...jest.requireActual("react-router-dom"),
  useNavigate: () => mockNavigate,
}));

/* eslint-disable import/first */
import ToastProvider from "../../shared/ui/ToastProvider";
import Practice from "./Practice";
import { EnglishDrillsToPractice } from "../../routes/practiceRedirects";
import { ENGLISH_SUBJECT_ID } from "../../features/study/practice-hub/englishSubject";
import { PARAJUMBLE_ALIAS } from "../../features/study/practice-hub/englishTopicGroups";
/* eslint-enable import/first */

const ENG = ENGLISH_SUBJECT_ID;
const PJ_SR = PARAJUMBLE_ALIAS.topicIds[0];
const PJ_LO = PARAJUMBLE_ALIAS.topicIds[1];
const SYN = "bb17b54f-b233-4c9d-9bad-4526b5ce2f87";
const IDI = "f4ab61e2-cadf-4686-a1c5-50554463f230";
const INF = "420312ba-2e38-4e16-a836-7e6764a05535";

const SENTENCE_MODE = {
  type: "english_writing", label: "Sentence practice", route_type: "server_launch",
  launch_mode: "english_writing", target_topic_id: null,
};

const subjects = (modes = [SENTENCE_MODE]) => [
  { subject_id: ENG, subject: "English Language", progress: 55, practice: { available: true, modes } },
  { subject_id: "sub-quant", subject: "Quant", progress: 10, practice: { available: true, modes: [] } },
];

const TREE = {
  topics: [
    { topic_id: "p-pw", name: "Paragraph Writing", children: [{ topic_id: PJ_LO, name: "Logical Order", children: [] }] },
    {
      topic_id: "p-voc", name: "Vocabulary", children: [
        { topic_id: SYN, name: "Synonyms", children: [] },
        { topic_id: IDI, name: "Idioms", children: [] },
        { topic_id: PJ_SR, name: "Sentence rearrangement", children: [] },
      ],
    },
    { topic_id: INF, name: "Inference", children: [] },
  ],
};

const READY = {
  subject_id: ENG,
  topics: [
    { topic_id: PJ_LO, practicable: true, bands: ["officer"], mastery: 40 },
    { topic_id: PJ_SR, practicable: true, bands: [], mastery: 60 },
    { topic_id: SYN, practicable: true, bands: ["foundation"], mastery: 20 },
    { topic_id: IDI, practicable: true, bands: [], mastery: null },
    { topic_id: INF, practicable: true, bands: [], mastery: null },
  ],
  section: { practicable: true, bands: ["foundation", "officer"] },
  suggested: [SYN],
  answer_writing: true,
};

function mockApi({ ready = READY, subjectItems = subjects() } = {}) {
  mockGet.mockImplementation((url) => {
    if (url === "/api/study/subjects") return Promise.resolve({ items: subjectItems });
    if (url === "/api/study/target-exam") return Promise.resolve({ selected_exam: { id: "e1", slug: "sbi-po", is_active: true } });
    if (url.endsWith("/practice/topics")) return Promise.resolve(ready);
    if (url.endsWith("/topics")) return Promise.resolve(TREE);
    return Promise.reject(new Error(`unexpected ${url}`));
  });
}

let lastLocation = null;
function Spy() {
  lastLocation = useLocation();
  return null;
}

const renderAt = (entry = `/app/study/practice?subject=${ENG}`) =>
  render(
    <MemoryRouter initialEntries={[entry]}>
      <ToastProvider>
        <Routes>
          <Route path="/app/study/practice" element={<><Practice /><Spy /></>} />
          <Route path="/app/study/english-drills" element={<EnglishDrillsToPractice />} />
          <Route path="/app/study/practice/drills" element={<EnglishDrillsToPractice />} />
        </Routes>
      </ToastProvider>
    </MemoryRouter>,
  );

beforeEach(() => {
  mockGet.mockReset();
  mockPost.mockReset();
  mockNavigate.mockReset();
  lastLocation = null;
  mockApi();
});

test("the English tree is grouped in the locked order with More English last", async () => {
  renderAt();
  const tree = await screen.findByRole("tree", { name: "English Language topics" });
  const groups = within(tree).getAllByRole("treeitem").filter((el) => el.getAttribute("aria-level") === "1");
  expect(groups.map((g) => g.textContent.replace(/Practise.*/, ""))).toEqual(["›Parajumbles", "›Reading", "›Vocabulary"]);
  // The group holding a suggested topic starts open; others are closed.
  expect(screen.getByTestId("practice-topic-group:vocabulary")).toHaveAttribute("aria-expanded", "true");
  expect(screen.getByTestId(`practice-suggested-${SYN}`)).toBeTruthy();
  // No raw syllabus parents, no counts or coverage.
  expect(screen.queryByText("Paragraph Writing")).toBeNull();
  expect(screen.getByTestId(`practice-panel-${ENG}`).textContent).not.toMatch(/\d+\s*questions|verified|untagged|coverage|Not in your exam/i);
});

test("the parajumble alias shows as one row and launches both topics", async () => {
  mockPost.mockResolvedValue({ route: "/app/study/mocks/attempts/a-pj", attempt_id: "a-pj" });
  renderAt();
  const group = await screen.findByTestId("practice-topic-group:parajumbles");
  group.focus();
  fireEvent.keyDown(group, { key: "ArrowRight" });
  const row = screen.getByTestId(`practice-topic-${PARAJUMBLE_ALIAS.id}`);
  expect(row).toHaveTextContent("Parajumbles · sentence order");
  expect(row).toHaveTextContent("50%");
  expect(screen.queryByText("Sentence rearrangement")).toBeNull();
  expect(screen.queryByText("Logical Order")).toBeNull();

  fireEvent.click(within(row).getByRole("button", { name: /Practise/ }));
  const sheet = screen.getByRole("dialog", { name: "Parajumbles · sentence order" });
  expect(sheet).toHaveAttribute("data-scope", "topics");
  expect(screen.getByTestId("practice-sheet-band-officer")).toBeTruthy();
  await act(async () => {
    fireEvent.click(screen.getByTestId("practice-sheet-start"));
  });
  const body = mockPost.mock.calls[0][1];
  expect(body).toMatchObject({ mode: "interactive_practice", scope: "topics", topic_id: null, question_count: 20, band: null });
  expect([...body.topic_ids].sort()).toEqual([PJ_SR, PJ_LO].sort());
  expect(mockNavigate).toHaveBeenCalledWith("/app/study/mocks/attempts/a-pj");
});

test("a group row starts a set across its practicable topics (keyboard Enter)", async () => {
  mockPost.mockResolvedValue({ route: "/app/study/mocks/attempts/a-g" });
  renderAt();
  const group = await screen.findByTestId("practice-topic-group:vocabulary");
  group.focus();
  fireEvent.keyDown(group, { key: "Enter" });
  expect(screen.getByRole("dialog", { name: "Vocabulary" })).toHaveAttribute("data-scope", "topics");
  await act(async () => {
    fireEvent.click(screen.getByTestId("practice-sheet-start"));
  });
  expect(mockPost.mock.calls[0][1].topic_ids).toEqual([SYN, IDI]);
});

test("a plain child row behaves as in PRACTICE-1", async () => {
  mockPost.mockResolvedValue({ route: "/app/study/mocks/attempts/a-s" });
  renderAt();
  fireEvent.click(await screen.findByTestId(`practice-start-${SYN}`));
  expect(screen.getByRole("dialog", { name: "Synonyms" })).toHaveAttribute("data-scope", "topic");
  await act(async () => {
    fireEvent.click(screen.getByTestId("practice-sheet-start"));
  });
  expect(mockPost.mock.calls[0][1]).toEqual({
    mode: "interactive_practice", topic_id: SYN, scope: "topic",
    presentation_mode: "practise", question_count: 20, band: null,
  });
});

test("Daily mix is a labelled button that starts the server recipe", async () => {
  mockPost.mockResolvedValue({ route: "/app/study/mocks/attempts/a-dm", attempt_id: "a-dm", presentation_mode: "practise" });
  renderAt();
  const button = await screen.findByRole("button", { name: /Start today's Daily mix/ });
  await act(async () => {
    fireEvent.click(button);
  });
  expect(mockPost).toHaveBeenCalledWith(`/api/study/subjects/${ENG}/practice/start`, {
    mode: "interactive_practice", scope: "daily_mix",
  });
  expect(mockNavigate).toHaveBeenCalledWith("/app/study/mocks/attempts/a-dm");
});

test("Daily mix with nothing ready shows a calm note", async () => {
  mockPost.mockRejectedValue(Object.assign(new Error("none"), { status: 409 }));
  renderAt();
  const button = await screen.findByTestId("english-daily-mix");
  await act(async () => {
    fireEvent.click(button);
  });
  expect(screen.getByTestId("english-daily-mix-note")).toHaveTextContent("No questions are ready for the Daily mix yet.");
  expect(mockNavigate).not.toHaveBeenCalled();
});

test("Writing: Sentence practice launches, Answer writing is a link; tools row has neither", async () => {
  mockPost.mockResolvedValue({ route: "/app/study/practice/english/s1" });
  renderAt();
  const writing = await screen.findByRole("region", { name: "Writing" });
  expect(within(writing).getByRole("link", { name: /Answer writing/ })).toHaveAttribute("href", "/app/study/answer-writing");
  const tools = screen.getByTestId(`practice-tools-${ENG}`);
  expect(within(tools).queryByTestId("practice-tool-english_writing")).toBeNull();
  expect(within(tools).queryByTestId("practice-tool-daily-mix")).toBeNull();
  await act(async () => {
    fireEvent.click(within(writing).getByTestId("english-writing-sentence"));
  });
  expect(mockPost).toHaveBeenCalledWith(`/api/study/subjects/${ENG}/practice/start`, { mode: "english_writing", topic_id: null });
  expect(mockNavigate).toHaveBeenCalledWith("/app/study/practice/english/s1");
});

test("Answer writing is hidden when the exam has no descriptive English", async () => {
  mockApi({ ready: { ...READY, answer_writing: false } });
  renderAt();
  const writing = await screen.findByRole("region", { name: "Writing" });
  expect(within(writing).queryByTestId("english-writing-answer")).toBeNull();
  expect(within(writing).getByTestId("english-writing-sentence")).toBeTruthy();
});

test("no Writing section when neither card applies", async () => {
  mockApi({ ready: { ...READY, answer_writing: false }, subjectItems: subjects([]) });
  renderAt();
  await screen.findByTestId("practice-topic-group:vocabulary");
  expect(screen.queryByTestId("english-writing")).toBeNull();
});

test("other subjects keep the plain tree and get no Daily mix or Writing", async () => {
  renderAt("/app/study/practice?subject=sub-quant");
  await screen.findByTestId("practice-panel-sub-quant");
  await waitFor(() => expect(mockGet).toHaveBeenCalledWith("/api/study/subjects/sub-quant/practice/topics"));
  expect(screen.queryByTestId("english-daily-mix")).toBeNull();
  expect(screen.queryByTestId("english-writing")).toBeNull();
});

test.each(["/app/study/english-drills", "/app/study/practice/drills"])("%s redirects to the English tab", async (path) => {
  renderAt(path);
  await waitFor(() => expect(lastLocation?.pathname).toBe("/app/study/practice"));
  expect(lastLocation.search).toBe(`?subject=${ENG}`);
});
