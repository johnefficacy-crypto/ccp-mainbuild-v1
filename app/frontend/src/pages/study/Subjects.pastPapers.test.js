// PYQ-NAV-1 (N4): each subject card links to that subject's past papers in the
// target exam's PYQ Explorer, only when there is a target exam slug.
import React from "react";
import { MemoryRouter } from "react-router-dom";
import { render, screen, waitFor, within } from "@testing-library/react";

const mockGet = jest.fn();
jest.mock("../../lib/api", () => ({
  __esModule: true,
  api: { get: (...args) => mockGet(...args), post: jest.fn() },
}));
jest.mock("../../shared/config/env", () => ({
  __esModule: true,
  ENABLE_DEMO_DATA: false,
  BACKEND_URL: "http://test.local",
  API_TIMEOUT_MS: 15000,
}));
jest.mock("./components/reports", () => ({ __esModule: true, TopicRadarChart: () => null }));

// eslint-disable-next-line import/first
import ToastProvider from "../../shared/ui/ToastProvider";
// eslint-disable-next-line import/first
import Subjects from "./Subjects";

const CA_ID = "00000000-0000-0000-0000-0000000000ca";
const SUBJECTS = [
  {
    subject_id: "sub-quant",
    subject: "Quantitative Aptitude",
    progress: 40,
    trend: "flat",
    weak_count: 5,
    locked_topics: 12,
    practice: {
      available: true,
      modes: [{
        type: "interactive_practice", label: "Practice", target_topic_id: "t1",
        route_type: "server_launch", launch_mode: "interactive_practice",
      }],
    },
  },
  {
    subject_id: CA_ID,
    subject: "Current Affairs",
    kind: "current_affairs",
    progress: 0,
    trend: "flat",
    weak_count: 0,
    locked_topics: 0,
    practice: { available: false, modes: [] },
  },
];

function mockApi(target) {
  mockGet.mockImplementation((url) => {
    if (url.startsWith("/api/study/subjects")) return Promise.resolve({ items: SUBJECTS, count: 2 });
    if (url === "/api/study/target-exam") {
      return target instanceof Error ? Promise.reject(target) : Promise.resolve(target);
    }
    return Promise.reject(new Error(`unexpected ${url}`));
  });
}

const renderPage = () =>
  render(
    <MemoryRouter>
      <ToastProvider>
        <Subjects />
      </ToastProvider>
    </MemoryRouter>,
  );

beforeEach(() => mockGet.mockReset());

test("a subject card links to its past papers in the target exam's PYQ Explorer", async () => {
  mockApi({ selected_exam: { id: "e1", slug: "sbi-po", name: "SBI PO", is_active: true } });
  renderPage();
  const link = await screen.findByTestId("subject-past-papers-sub-quant");
  expect(link.tagName).toBe("A");
  expect(link.textContent).toBe("Past papers");
  expect(link.getAttribute("href")).toBe(
    "/app/exam-intelligence/exams/sbi-po?subject=sub-quant#pyq-explorer",
  );
  // Secondary to the primary Practice action: a text link, not a button.
  const card = screen.getByTestId("subject-card-sub-quant");
  expect(within(card).getByRole("button", { name: "Practice" })).toBeTruthy();
  expect(link.className).not.toMatch(/\bbtn\b/);
  // No PYQ read decides whether to show it.
  expect(mockGet.mock.calls.map((c) => c[0]).some((u) => u.includes("pyq"))).toBe(false);
});

test("the current-affairs virtual subject gets no Past papers link", async () => {
  mockApi({ selected_exam: { id: "e1", slug: "sbi-po", name: "SBI PO", is_active: true } });
  renderPage();
  await screen.findByTestId("subject-past-papers-sub-quant");
  expect(screen.queryByTestId(`subject-past-papers-${CA_ID}`)).toBeNull();
});

test.each([
  ["no target exam", { selected_exam: null }],
  ["a target exam without a slug", { selected_exam: { id: "e1", slug: null, name: "X" } }],
  ["a failed target read", new Error("boom")],
])("%s: no Past papers link", async (_label, target) => {
  mockApi(target);
  renderPage();
  await screen.findByTestId("subject-card-sub-quant");
  await waitFor(() =>
    expect(mockGet.mock.calls.map((c) => c[0])).toContain("/api/study/target-exam"),
  );
  await Promise.resolve();
  expect(screen.queryByText("Past papers")).toBeNull();
});
