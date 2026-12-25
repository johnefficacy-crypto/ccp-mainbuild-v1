/** @jest-environment jsdom */
// PERF-1: the unread badge fetches on load, on focus, every 60 s while visible
// and after a notification action. Never on a route change; one in flight.
import React from "react";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes, useNavigate } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

jest.mock("../../../../shared/config/env", () => ({
  SUBSCRIPTIONS_ENABLED: true, LEGAL_NAME: "", LEGAL_EMAIL: "", LEGAL_CITY: "",
}));
jest.mock("../../../../lib/api", () => ({
  api: { get: jest.fn(), post: jest.fn() },
  getApiErrorMessage: (e) => (e && e.message) || "error",
}));
jest.mock("../../../../lib/authContext", () => ({
  useAuth: () => ({ user: { id: "u1", name: "Asha", role: "user" }, isAuthed: true, logout: jest.fn() }),
}));
jest.mock("../../../../shared/billing/SidebarPlanCard", () => () => null);
jest.mock("../../../../shared/billing/UpgradePrompt", () => ({ UpgradePromptHost: () => null }));
jest.mock("../../../../shared/ui/core", () => ({
  ...jest.requireActual("../../../../shared/ui/core"),
  useToast: () => ({ error: jest.fn(), success: jest.fn() }),
}));

const { api } = require("../../../../lib/api");
const DashShell = require("../../../../pages/DashShell").default;
const useNotifications = require("../useNotifications").default;

const URL = "/api/notifications/me/unread-count";
const FILTERS = {};
const calls = () => api.get.mock.calls.filter(([path]) => path === URL).length;
let answer;

function Page() {
  const navigate = useNavigate();
  const { markAllRead } = useNotifications(FILTERS);
  return (
    <>
      <button type="button" onClick={() => navigate("/app/two")}>two</button>
      <button type="button" onClick={() => navigate("/app/three")}>three</button>
      <button type="button" onClick={() => markAllRead()}>read all</button>
    </>
  );
}

function setVisibility(state) {
  Object.defineProperty(document, "visibilityState", { configurable: true, value: state });
  document.dispatchEvent(new Event("visibilitychange"));
}

async function mount() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={["/app/one"]}>
        <Routes>
          <Route path="/app" element={<DashShell />}><Route path="*" element={<Page />} /></Route>
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
  await waitFor(() => expect(screen.getByTestId("notif-btn").textContent).toBe("3"));
}

const flush = (ms = 0) => act(async () => {
  jest.advanceTimersByTime(ms);
  for (let i = 0; i < 10; i += 1) {
    await Promise.resolve();
    jest.advanceTimersByTime(0);
  }
});

beforeEach(() => {
  jest.useFakeTimers();
  window.localStorage.clear();
  window.matchMedia = jest.fn().mockReturnValue({ matches: true, addEventListener() {}, removeEventListener() {} });
  answer = () => Promise.resolve({ count: 3 });
  api.get.mockReset();
  api.get.mockImplementation((path) => (path === URL ? answer() : Promise.resolve({ items: [] })));
  api.post.mockReset();
  api.post.mockResolvedValue({});
});

afterEach(() => {
  setVisibility("visible");
  jest.useRealTimers();
});

test("one fetch on load, none on a route change", async () => {
  await mount();
  expect(calls()).toBe(1);
  fireEvent.click(screen.getByText("two"));
  await flush();
  fireEvent.click(screen.getByText("three"));
  await flush();
  expect(calls()).toBe(1);
});

test("one fetch when the window regains focus", async () => {
  await mount();
  act(() => { window.dispatchEvent(new Event("focus")); });
  await flush();
  expect(calls()).toBe(2);
});

test("triggers that fire together share one request", async () => {
  await mount();
  let release;
  answer = () => new Promise((resolve) => { release = () => resolve({ count: 5 }); });
  act(() => {
    window.dispatchEvent(new Event("focus"));
    setVisibility("visible");
    window.dispatchEvent(new Event("focus"));
  });
  await flush();
  expect(calls()).toBe(2);
  act(() => release());
  await flush();
  expect(screen.getByTestId("notif-btn").textContent).toBe("5");
});

test("polls every 60 s while visible and stops while hidden", async () => {
  await mount();
  await flush(60_000);
  expect(calls()).toBe(2);
  act(() => setVisibility("hidden"));
  await flush(180_000);
  expect(calls()).toBe(2);
});

test("a notification action refreshes the count", async () => {
  await mount();
  answer = () => Promise.resolve({ count: 0 });
  fireEvent.click(screen.getByText("read all"));
  await flush();
  expect(calls()).toBe(2);
  await waitFor(() => expect(screen.getByTestId("notif-btn").textContent).toBe(""));
});
