/**
 * CTA-1 — with REACT_APP_SUBSCRIPTIONS_ENABLED off and no seller email: no Pro
 * or trial call to action anywhere and no plan read; the seller CTAs still
 * show (listing involves no money handling by us), and /sell says
 * applications open soon.
 */
import React, { Suspense } from "react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { act, render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

jest.mock("../../config/env", () => ({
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
jest.mock("../../../lib/api", () => ({
  api: { get: jest.fn(), post: jest.fn() },
  getApiErrorMessage: (e) => (e && e.message) || "error",
}));
const mockAuth = { user: { id: "u1", name: "Asha", role: "user" }, isAuthed: false, logout: jest.fn() };
jest.mock("../../../lib/authContext", () => ({ useAuth: () => mockAuth }));

const { api } = require("../../../lib/api");
const PLAN_READS = ["/api/subscriptions/me", "/api/subscriptions/trial", "/api/plans"];

beforeEach(() => {
  api.get.mockReset();
  api.get.mockResolvedValue({});
  api.post.mockReset();
  Element.prototype.scrollIntoView = jest.fn();
});

const PRO_CTA_TEXT = /Try Pro|Get Pro|Keep Pro|Extend Pro|free trial|See Pro|Pro trial/;

test("landing: no Pro or trial CTA, but the seller section and footer link", () => {
  const Landing = require("../../../landingapp").default;
  const { container } = render(<MemoryRouter><Landing /></MemoryRouter>);
  expect(screen.queryByTestId("hero-trial-link")).toBeNull();
  expect(container.querySelector("#pricing")).toBeNull();
  expect(container.textContent).not.toMatch(PRO_CTA_TEXT);
  expect(screen.getByTestId("landing-sell-mentor").getAttribute("href")).toBe("/sell?type=mentor_lecture");
  expect(screen.getByTestId("footer-sell").getAttribute("href")).toBe("/sell");
  PLAN_READS.forEach((p) => expect(api.get).not.toHaveBeenCalledWith(p));
});

test("sidebar: no plan card and no plan read", async () => {
  const DashShell = require("../../../pages/DashShell").default;
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={["/app/notifications"]}>
        <Routes><Route path="/app/*" element={<DashShell />} /></Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
  expect(await screen.findByTestId("sidebar-notifications")).toBeTruthy();
  expect(screen.queryByTestId("sidebar-upgrade")).toBeNull();
  expect(document.body.textContent).not.toMatch(PRO_CTA_TEXT);
  PLAN_READS.forEach((p) => expect(api.get).not.toHaveBeenCalledWith(p));
});

test("plan widgets render nothing and read nothing", async () => {
  const ProEndingBanner = require("../../billing/ProEndingBanner").default;
  const SidebarPlanCard = require("../../billing/SidebarPlanCard").default;
  const { default: ToastProvider } = require("../../ui/ToastProvider");
  const { container } = render(
    <ToastProvider><MemoryRouter><ProEndingBanner /><SidebarPlanCard /></MemoryRouter></ToastProvider>,
  );
  await act(async () => {});
  expect(container.textContent).toBe("");
  PLAN_READS.forEach((p) => expect(api.get).not.toHaveBeenCalledWith(p));
});

test("the mentors screen and marketplace still offer listing", async () => {
  const MentorsScreen = require("../../../features/community/MentorsScreen").default;
  const Marketplace = require("../../../pages/Marketplace").default;
  render(<MemoryRouter><MentorsScreen /><Marketplace /></MemoryRouter>);
  expect(screen.getByTestId("mentors-become-link").getAttribute("href")).toBe("/sell?type=mentor_lecture");
  expect(screen.getByTestId("mkt-sell-link").getAttribute("href")).toBe("/sell");
  await act(async () => {});
});

test("/sell with no seller email: no Apply button, Applications open soon", async () => {
  const { publicRouteElements } = require("../../../routes/publicRoutes");
  render(
    <MemoryRouter initialEntries={["/sell"]}>
      <Suspense fallback={<div>loading</div>}><Routes>{publicRouteElements}</Routes></Suspense>
    </MemoryRouter>,
  );
  expect(await screen.findByTestId("sell-closed")).toBeTruthy();
  expect(screen.getByTestId("sell-closed").textContent).toBe("Applications open soon");
  expect(screen.queryByTestId("sell-apply")).toBeNull();
  await waitFor(() => expect(document.querySelector('a[href^="mailto:"]')).toBeNull());
});
