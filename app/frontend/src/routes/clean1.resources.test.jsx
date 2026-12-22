/**
 * CLEAN-1 — one Resources entry in the learner sidebar (Community,
 * /app/resources); the former Learning entry /app/study/resources redirects.
 */
import React from "react";
import fs from "fs";
import path from "path";
import { MemoryRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { render, screen, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

jest.mock("../shared/config/env", () => ({
  __esModule: true,
  BACKEND_URL: "http://backend.test",
  API_TIMEOUT_MS: 15000,
  ENABLE_DEMO_DATA: false,
  TURNSTILE_SITE_KEY: "",
  CAPTCHA_REQUIRED_FOR_ANON: false,
  PAYMENTS_ENABLED: false,
  SUBSCRIPTIONS_ENABLED: true,
  LEGAL_NAME: "",
  LEGAL_EMAIL: "",
  LEGAL_CITY: "",
}));
jest.mock("../lib/api", () => ({
  api: { get: jest.fn(), post: jest.fn() },
  getApiErrorMessage: (e) => (e && e.message) || "error",
}));
jest.mock("../lib/authContext", () => ({
  useAuth: () => ({ user: { id: "u1", name: "Asha", role: "user" }, isAuthed: true, logout: jest.fn() }),
}));
jest.mock("../shared/billing/SidebarPlanCard", () => () => null);
jest.mock("../shared/billing/UpgradePrompt", () => ({ UpgradePromptHost: () => null }));

const { api } = require("../lib/api");
const DashShell = require("../pages/DashShell").default;

const ROUTES_SRC = fs.readFileSync(path.join(__dirname, "appRoutes.jsx"), "utf8");

beforeEach(() => {
  window.localStorage.clear();
  api.get.mockImplementation(() => Promise.resolve({}));
  window.matchMedia = jest.fn().mockReturnValue({ matches: true, addEventListener() {}, removeEventListener() {} });
});

test("the sidebar shows exactly one Resources entry, under Community", () => {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={["/app/resources"]}>
        <Routes><Route path="/app/*" element={<DashShell />} /></Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
  const sidebar = document.querySelector(".cc-sidebar-shell");
  const links = within(sidebar).getAllByRole("link").filter((a) => /resources/i.test(a.textContent));
  expect(links).toHaveLength(1);
  expect(links[0].getAttribute("href")).toBe("/app/resources");
  expect(links[0].dataset.testid).toBe("sidebar-resources");
  expect(document.querySelector('[data-testid="sidebar-study-resources"]')).toBeNull();
  expect(document.querySelector('a[href="/app/study/resources"]')).toBeNull();
});

test("appRoutes mounts ResourcesScreen once and redirects the old Learning path", () => {
  expect(ROUTES_SRC).toContain(
    '<Route path="/app/study/resources" element={<Navigate to="/app/resources" replace />} />',
  );
  expect(ROUTES_SRC).toContain('<Route path="/app/resources" element={<ResourcesScreen />} />');
  expect(ROUTES_SRC.match(/element=\{<ResourcesScreen \/>\}/g)).toHaveLength(1);
});

test("/app/study/resources lands on /app/resources", () => {
  function Where() {
    return <div data-testid="where">{useLocation().pathname}</div>;
  }
  render(
    <MemoryRouter initialEntries={["/app/study/resources"]}>
      <Routes>
        <Route path="/app/study/resources" element={<Navigate to="/app/resources" replace />} />
        <Route path="/app/resources" element={<Where />} />
      </Routes>
    </MemoryRouter>,
  );
  expect(screen.getByTestId("where").textContent).toBe("/app/resources");
});
