/**
 * PLAN-GATE-1 — with REACT_APP_SUBSCRIPTIONS_ENABLED unset the app renders
 * exactly as on main. The snapshots in
 * __snapshots__/planGate1.subscriptionsOff.test.jsx.snap were recorded by
 * running this file against main's source (ce6951e, before PLAN-GATE-1) and
 * must not change. One deliberate exception: AI-1 added the standing accuracy
 * notice under the AI chat input, which shows whatever the flag says, so the
 * AI chat snapshot was re-recorded with that one line.
 */
import React, { Suspense } from "react";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import { render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

jest.mock("./env", () => ({
  __esModule: true,
  BACKEND_URL: "http://backend.test",
  API_TIMEOUT_MS: 15000,
  ENABLE_DEMO_DATA: false,
  TURNSTILE_SITE_KEY: "",
  CAPTCHA_REQUIRED_FOR_ANON: false,
  PAYMENTS_ENABLED: false,
  SUBSCRIPTIONS_ENABLED: false,
  LEGAL_NAME: "",
  LEGAL_EMAIL: "",
  LEGAL_CITY: "",
}));
jest.mock("../../lib/api", () => ({
  api: { get: jest.fn(), post: jest.fn() },
  getApiErrorMessage: (e) => (e && e.message) || "error",
}));
jest.mock("../../lib/authContext", () => ({
  useAuth: () => ({ user: { name: "Asha", role: "user" }, isAuthed: false, logout: jest.fn() }),
}));
jest.mock("../../lib/ProtectedRoute", () => ({ ProtectedRoute: ({ children }) => children }));
jest.mock("../../pages/DashShell", () => {
  const { Outlet, useLocation: useLoc } = require("react-router-dom");
  return function DashShellStub() {
    return <><div data-testid="probe-path">{useLoc().pathname}</div><Outlet /></>;
  };
});
jest.mock("../../pages/Today", () => () => <div data-testid="today-page">today</div>);
jest.mock("../../pages/Pricing", () => () => <div data-testid="pricing-page">pricing</div>);

const { api } = require("../../lib/api");

beforeEach(() => {
  Element.prototype.scrollIntoView = jest.fn();
  api.get.mockReset();
  api.get.mockResolvedValue({});
  api.post.mockReset();
});

test("/app/pricing redirects to /app/today", async () => {
  const { appRouteElements } = require("../../routes/appRoutes");
  render(
    <MemoryRouter initialEntries={["/app/pricing"]}>
      <Suspense fallback={<div>loading</div>}><Routes>{appRouteElements}</Routes></Suspense>
    </MemoryRouter>,
  );
  expect(await screen.findByTestId("today-page")).toBeTruthy();
  expect(screen.getByTestId("probe-path").textContent).toBe("/app/today");
});

test("sidebar matches main", async () => {
  const DashShell = jest.requireActual("../../pages/DashShell").default;
  const { container } = render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={["/app/notifications"]}>
        <Routes><Route path="/app/*" element={<DashShell />} /></Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
  expect(await screen.findByTestId("sidebar-notifications")).toBeTruthy();
  expect(screen.queryByTestId("sidebar-pricing")).toBeNull();
  expect(screen.queryByTestId("upgrade-prompt")).toBeNull();
  expect(container.querySelector("aside").outerHTML).toMatchSnapshot();
});

test("landing nav and FAQ match main, with no pricing section", () => {
  const Landing = require("../../landingapp").default;
  const { container } = render(<MemoryRouter><Landing /></MemoryRouter>);
  expect(container.querySelector("#pricing")).toBeNull();
  expect(container.querySelector("nav").outerHTML).toMatchSnapshot("nav");
  expect(container.querySelector("#faq").outerHTML).toMatchSnapshot("faq");
  expect(api.get).not.toHaveBeenCalledWith("/api/plans");
});

test("AI chat matches main and asks for no quota", async () => {
  const AIChat = require("../../pages/AIChat").default;
  const { container } = render(<MemoryRouter><AIChat /></MemoryRouter>);
  await waitFor(() => expect(api.get).toHaveBeenCalledWith("/api/ai/history"));
  expect(api.get).not.toHaveBeenCalledWith("/api/subscriptions/me");
  expect(screen.queryByTestId("ai-quota-hint")).toBeNull();
  expect(container.innerHTML).toMatchSnapshot();
});
