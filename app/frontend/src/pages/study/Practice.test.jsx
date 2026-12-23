// PRACTICE-1: one Practice page — subject tabs, the topic tree, the setup
// sheet, the whole-section set, Suggested chips, tools, and the redirects.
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
import { EnglishDrillsToPractice, SubjectsToPractice } from "../../routes/practiceRedirects";
import { ENGLISH_SUBJECT_ID } from "../../features/study/english-drills/englishSubject";
/* eslint-enable import/first */

const QUANT = "sub-quant";
const ENG = ENGLISH_SUBJECT_ID;
const CA = "00000000-0000-0000-0000-0000000000ca";

const SUBJECTS = [
  {
    subject_id: QUANT, subject: "Quantitative Aptitude", progress: 40, trend: "flat",
    practice: {
      available: true,
      modes: [
        { type: "interactive_practice", label: "Practice", target_topic_id: "t-pct", route_type: "server_launch", launch_mode: "interactive_practice" },
        { type: "mock_section", label: "Mock section practice", route_type: "client_route", route: "/app/study/mocks" },
        { type: "calculation_gym", label: "Calculation Gym", route_type: "server_launch", launch_mode: "calculation_gym" },
      ],
    },
  },
  { subject_id: ENG, subject: "English Language", progress: 55, trend: "up", practice: { available: true, modes: [] } },
  // A subject listed under a second paper shows one tab.
  { subject_id: QUANT, subject: "Quantitative Aptitude", progress: 40, group_key: "mains" },
  { subject_id: CA, subject: "Current Affairs", kind: "current_affairs", progress: 0, practice: { available: false, modes: [] } },
];

const TREE = {
  topics: [
    {
      topic_id: "t-arith", name: "Arithmetic", children: [
        { topic_id: "t-pct", name: "Percentage", children: [] },
        { topic_id: "t-ratio", name: "Ratio", children: [] },
      ],
    },
    { topic_id: "t-di", name: "Data Interpretation", children: [] },
  ],
};

const READY = {
  subject_id: QUANT,
  topics: [
    { topic_id: "t-pct", practicable: true, bands: ["officer", "stretch"], mastery: 32 },
    { topic_id: "t-ratio", practicable: false, bands: [], mastery: null },
    { topic_id: "t-di", practicable: true, bands: [], mastery: null },
  ],
  section: { practicable: true, bands: ["officer"] },
  suggested: ["t-pct"],
};

function mockApi({ ready = READY, target = { selected_exam: { id: "e1", slug: "sbi-po", is_active: true } } } = {}) {
  mockGet.mockImplementation((url) => {
    if (url === "/api/study/subjects") return Promise.resolve({ items: SUBJECTS });
    if (url === "/api/study/target-exam") return Promise.resolve(target);
    if (url.endsWith("/practice/topics")) return Promise.resolve(ready);
    if (url.endsWith("/topics")) return Promise.resolve(url.includes(QUANT) ? TREE : { topics: [] });
    return Promise.reject(new Error(`unexpected ${url}`));
  });
}

let lastLocation = null;
function Spy() {
  lastLocation = useLocation();
  return null;
}

const renderAt = (entry = "/app/study/practice") =>
  render(
    <MemoryRouter initialEntries={[entry]}>
      <ToastProvider>
        <Routes>
          <Route path="/app/study/practice" element={<><Practice /><Spy /></>} />
          <Route path="/app/study/subjects" element={<SubjectsToPractice />} />
          <Route path="/app/study/english-drills" element={<EnglishDrillsToPractice />} />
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

test("one tab per subject, in server order, as an ARIA tablist", async () => {
  renderAt();
  const list = await screen.findByRole("tablist", { name: "Subjects" });
  const tabs = within(list).getAllByRole("tab");
  expect(tabs.map((t) => t.textContent)).toEqual(["Quantitative Aptitude", "English Language", "Current Affairs"]);
  expect(tabs[0]).toHaveAttribute("aria-selected", "true");
  expect(tabs[0]).toHaveAttribute("tabindex", "0");
  expect(tabs[1]).toHaveAttribute("tabindex", "-1");
  expect(screen.getByRole("tabpanel")).toHaveAttribute("aria-labelledby", tabs[0].id);

  fireEvent.keyDown(tabs[0], { key: "ArrowRight" });
  await waitFor(() => expect(lastLocation.search).toBe(`?subject=${ENG}`));
  expect(screen.getByTestId(`practice-tab-${ENG}`)).toHaveAttribute("aria-selected", "true");
});

test("?subject selects the tab; the header keeps mastery and Past papers", async () => {
  renderAt(`/app/study/practice?subject=${QUANT}`);
  const link = await screen.findByTestId(`subject-past-papers-${QUANT}`);
  expect(link.getAttribute("href")).toBe("/app/exam-intelligence/exams/sbi-po?subject=sub-quant#pyq-explorer");
  expect(screen.getByTestId(`practice-mastery-${QUANT}`)).toHaveTextContent("40% mastery");
});

test("the tree: mastery, Suggested, muted rows without a button, no counts", async () => {
  renderAt();
  const tree = await screen.findByRole("tree", { name: "Quantitative Aptitude topics" });
  // The parent holding a suggested topic starts open.
  const pct = within(tree).getByTestId("practice-topic-t-pct");
  expect(pct).toHaveAttribute("aria-level", "2");
  expect(pct).toHaveTextContent("32%");
  expect(within(pct).getByTestId("practice-suggested-t-pct")).toHaveTextContent("Suggested");
  const ratio = within(tree).getByTestId("practice-topic-t-ratio");
  expect(ratio).toHaveAttribute("data-practicable", "false");
  expect(within(ratio).queryByRole("button")).toBeNull();
  expect(ratio.textContent).toBe("Ratio");
  expect(screen.getByTestId("practice-panel-sub-quant").textContent).not.toMatch(/\d+\s*questions|verified|untagged|coverage/i);
  // Suggested is a chip, never a start.
  expect(mockPost).not.toHaveBeenCalled();
});

test("Practise opens the labelled setup sheet; defaults; Start posts the choices", async () => {
  mockPost.mockResolvedValue({ kind: "pyq_practice", route: "/app/study/mocks/attempts/a1", attempt_id: "a1" });
  renderAt();
  const button = await screen.findByTestId("practice-start-t-pct");
  fireEvent.click(button);
  const sheet = screen.getByRole("dialog", { name: "Percentage" });
  expect(sheet).toHaveAttribute("aria-modal", "true");
  expect(screen.getByTestId("practice-sheet-mode-practise")).toBeChecked();
  expect(screen.getByTestId("practice-sheet-count-20")).toBeChecked();
  expect(screen.getByTestId("practice-sheet-band-mixed")).toBeChecked();
  // Only the bands this topic has rows for.
  expect(screen.queryByTestId("practice-sheet-band-foundation")).toBeNull();
  expect(screen.getByTestId("practice-sheet-band-officer")).toBeTruthy();
  expect(document.activeElement).toBe(screen.getByTestId("practice-sheet-mode-practise"));

  fireEvent.click(screen.getByTestId("practice-sheet-mode-learn"));
  fireEvent.click(screen.getByTestId("practice-sheet-count-40"));
  fireEvent.click(screen.getByTestId("practice-sheet-band-stretch"));
  await act(async () => {
    fireEvent.click(screen.getByTestId("practice-sheet-start"));
  });
  expect(mockPost).toHaveBeenCalledWith(`/api/study/subjects/${QUANT}/practice/start`, {
    mode: "interactive_practice", topic_id: "t-pct", scope: "topic",
    presentation_mode: "learn", question_count: 40, band: "stretch",
  });
  expect(mockNavigate).toHaveBeenCalledWith("/app/study/mocks/attempts/a1");
});

test("Difficulty is hidden when only Mixed would show; Mixed sends no band", async () => {
  mockPost.mockResolvedValue({ route: "/app/study/mocks/attempts/a2" });
  renderAt();
  fireEvent.click(await screen.findByTestId("practice-start-t-di"));
  expect(screen.queryByTestId("practice-sheet-band")).toBeNull();
  await act(async () => {
    fireEvent.click(screen.getByTestId("practice-sheet-start"));
  });
  expect(mockPost.mock.calls[0][1]).toEqual({
    mode: "interactive_practice", topic_id: "t-di", scope: "topic",
    presentation_mode: "practise", question_count: 20, band: null,
  });
});

test("Practise the whole section: same sheet, scope subject, Timed preselected", async () => {
  mockPost.mockResolvedValue({ route: "/app/study/mocks/attempts/a3", attempt_id: "a3" });
  renderAt();
  fireEvent.click(await screen.findByTestId(`practice-section-${QUANT}`));
  const sheet = screen.getByRole("dialog", { name: "Quantitative Aptitude" });
  expect(sheet).toHaveAttribute("data-scope", "subject");
  expect(sheet).toHaveTextContent("Whole section");
  expect(screen.getByTestId("practice-sheet-mode-timed")).toBeChecked();
  expect(screen.getByTestId("practice-sheet-band-officer")).toBeTruthy();
  expect(screen.queryByTestId("practice-sheet-band-stretch")).toBeNull();
  await act(async () => {
    fireEvent.click(screen.getByTestId("practice-sheet-start"));
  });
  expect(mockPost.mock.calls[0][1]).toEqual({
    mode: "interactive_practice", topic_id: null, scope: "subject",
    presentation_mode: "timed", question_count: 20, band: null,
  });
});

test("an empty set keeps the sheet open with a calm note", async () => {
  mockPost.mockRejectedValue(Object.assign(new Error("No verified practice set"), { status: 409 }));
  renderAt();
  fireEvent.click(await screen.findByTestId("practice-start-t-pct"));
  await act(async () => {
    fireEvent.click(screen.getByTestId("practice-sheet-start"));
  });
  expect(screen.getByTestId("practice-sheet-note")).toHaveTextContent("No questions are ready");
  expect(mockNavigate).not.toHaveBeenCalled();
});

test("Escape closes the sheet and focus returns to the Practise button", async () => {
  renderAt();
  const button = await screen.findByTestId("practice-start-t-pct");
  button.focus();
  fireEvent.click(button);
  fireEvent.keyDown(screen.getByRole("dialog"), { key: "Escape" });
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(document.activeElement).toBe(button);
});

test("Tab stays inside the sheet", async () => {
  renderAt();
  fireEvent.click(await screen.findByTestId("practice-start-t-pct"));
  const dialog = screen.getByRole("dialog");
  const start = screen.getByTestId("practice-sheet-start");
  start.focus();
  fireEvent.keyDown(dialog, { key: "Tab" });
  expect(dialog.contains(document.activeElement)).toBe(true);
});

test("the tree is keyboard-navigable and Enter opens the sheet", async () => {
  renderAt();
  const parent = await screen.findByTestId("practice-topic-t-arith");
  expect(parent).toHaveAttribute("tabindex", "0");
  expect(parent).toHaveAttribute("aria-expanded", "true");
  parent.focus();
  fireEvent.keyDown(parent, { key: "ArrowLeft" });
  expect(parent).toHaveAttribute("aria-expanded", "false");
  expect(screen.queryByTestId("practice-topic-t-pct")).toBeNull();
  fireEvent.keyDown(parent, { key: "ArrowRight" });
  fireEvent.keyDown(parent, { key: "ArrowRight" });
  const pct = screen.getByTestId("practice-topic-t-pct");
  expect(document.activeElement).toBe(pct);
  fireEvent.keyDown(pct, { key: "End" });
  expect(document.activeElement).toBe(screen.getByTestId("practice-topic-t-di"));
  fireEvent.keyDown(document.activeElement, { key: "Enter" });
  expect(screen.getByRole("dialog", { name: "Data Interpretation" })).toBeTruthy();
});

test("?topic opens the sheet on arrival; closing drops the param", async () => {
  renderAt(`/app/study/practice?subject=${QUANT}&topic=t-pct`);
  expect(await screen.findByRole("dialog", { name: "Percentage" })).toBeTruthy();
  fireEvent.click(screen.getByTestId("practice-sheet-close"));
  await waitFor(() => expect(lastLocation.search).toBe(`?subject=${QUANT}`));
});

test("?topic for a topic that cannot start opens nothing", async () => {
  renderAt(`/app/study/practice?subject=${QUANT}&topic=t-ratio`);
  await screen.findByTestId("practice-topic-t-ratio");
  expect(screen.queryByRole("dialog")).toBeNull();
});

test("tools: Calculation Gym on Quant, Improvement Lab everywhere, Daily mix on English; no Mock section practice", async () => {
  renderAt();
  const tools = await screen.findByTestId(`practice-tools-${QUANT}`);
  expect(within(tools).getByTestId("practice-tool-calculation_gym")).toHaveTextContent("Calculation Gym");
  expect(within(tools).getByTestId("practice-tool-improvement-lab")).toHaveAttribute("href", "/app/study/improvement-lab");
  expect(within(tools).queryByTestId("practice-tool-daily-mix")).toBeNull();
  expect(screen.queryByText(/Mock section practice/)).toBeNull();

  fireEvent.click(screen.getByTestId(`practice-tab-${ENG}`));
  const eng = await screen.findByTestId(`practice-tools-${ENG}`);
  expect(within(eng).getByTestId("practice-tool-daily-mix")).toHaveAttribute("href", "/app/study/practice/drills");
  expect(within(eng).getByTestId("practice-tool-improvement-lab")).toBeTruthy();
  expect(screen.queryByText(/Not in your exam/)).toBeNull();
});

test("Calculation Gym starts through the subject launch", async () => {
  mockPost.mockResolvedValue({ kind: "calculation_gym", route: "/app/study/calculation-gym/sessions/s1" });
  renderAt();
  const gym = await screen.findByTestId("practice-tool-calculation_gym");
  await act(async () => {
    fireEvent.click(gym);
  });
  expect(mockPost).toHaveBeenCalledWith(`/api/study/subjects/${QUANT}/practice/start`, { mode: "calculation_gym", topic_id: null });
  expect(mockNavigate).toHaveBeenCalledWith("/app/study/calculation-gym/sessions/s1");
});

test("/app/study/subjects redirects to Practice and keeps the query", async () => {
  renderAt(`/app/study/subjects?subject=${QUANT}&topic=t-pct`);
  expect(await screen.findByRole("dialog", { name: "Percentage" })).toBeTruthy();
  expect(lastLocation.pathname).toBe("/app/study/practice");
  expect(lastLocation.search).toBe(`?subject=${QUANT}&topic=t-pct`);
});

test("/app/study/english-drills redirects to the English tab", async () => {
  renderAt("/app/study/english-drills");
  await waitFor(() => expect(lastLocation?.pathname).toBe("/app/study/practice"));
  expect(lastLocation.search).toBe(`?subject=${ENG}`);
  expect(await screen.findByTestId(`practice-tab-${ENG}`)).toHaveAttribute("aria-selected", "true");
});
