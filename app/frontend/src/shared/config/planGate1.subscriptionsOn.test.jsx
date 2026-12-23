/**
 * PLAN-GATE-1 — with REACT_APP_SUBSCRIPTIONS_ENABLED=true: Pricing is back in
 * the sidebar and on the landing page as Free / Pro, prices come from
 * GET /api/plans, "My plan" shows the expiry and receipt links, and the mocks
 * launcher and AI chat show what is left.
 */
import React, { Suspense } from "react";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

jest.mock("./env", () => ({
  __esModule: true,
  BACKEND_URL: "http://backend.test",
  API_TIMEOUT_MS: 15000,
  ENABLE_DEMO_DATA: false,
  TURNSTILE_SITE_KEY: "",
  CAPTCHA_REQUIRED_FOR_ANON: false,
  PAYMENTS_ENABLED: false,
  SUBSCRIPTIONS_ENABLED: true,
  LEGAL_NAME: "John Example",
  LEGAL_EMAIL: "seller@example.com",
  LEGAL_CITY: "Chennai",
}));
jest.mock("../../lib/api", () => ({
  api: { get: jest.fn(), post: jest.fn() },
  getApiErrorMessage: (e) => (e && e.message) || "error",
}));
const mockAuth = { user: { id: "u1", name: "Asha", email: "a@example.com", role: "user" }, isAuthed: true, logout: jest.fn() };
jest.mock("../../lib/authContext", () => ({ useAuth: () => mockAuth }));
jest.mock("../../lib/ProtectedRoute", () => ({ ProtectedRoute: ({ children }) => children }));
jest.mock("../../lib/hooks/useApiAction", () => () => ({ run: ({ action }) => action(), busy: false }));

const { api } = require("../../lib/api");

const PLANS = {
  plans: [
    // Legacy rows the table may still hold: never offered.
    { id: "free", plan_code: "free", name: "Free", price_inr: 0, interval: "free" },
    { id: "elite", plan_code: "elite", name: "Elite", price_inr: 199900, interval: "annual" },
    { id: "pro_annual", plan_code: "pro_annual", name: "Pro", price_inr: 300000, interval: "annual" },
    { id: "pro_monthly", plan_code: "pro_monthly", name: "Pro", price_inr: 29900, interval: "monthly" },
  ],
};
const usage = (over = {}) => ({
  practice_q: { used: 4, limit: 25, remaining: 21, resets_at: "2026-12-20T00:00:00+05:30" },
  mock_full: { used: 1, limit: 2, remaining: 1, resets_at: "2027-01-01T00:00:00+05:30" },
  mock_short: { used: 0, limit: 4, remaining: 4, resets_at: "2027-01-01T00:00:00+05:30" },
  ai_msg: { used: 2, limit: 5, remaining: 3, resets_at: "2026-12-20T00:00:00+05:30" },
  ...over,
});
const FREE_SUB = { tier: "free", plan_code: null, period_end: null, enabled: true, usage: usage() };
const PRO_SUB = {
  tier: "pro", plan_code: "pro_monthly", period_end: "2027-01-18T10:00:00+00:00", enabled: true,
  usage: usage({
    practice_q: { used: 0, limit: null, remaining: null },
    mock_full: { used: 0, limit: null, remaining: null },
    mock_short: { used: 0, limit: null, remaining: null },
    ai_msg: { used: 2, limit: 50, remaining: 48 },
  }),
};
const PAYMENTS = {
  payments: [
    { id: "p-created", status: "created", amount_inr: 29900, created_at: "2026-12-19T09:59:00+00:00" },
    { id: "p-1", status: "captured", amount_inr: 29900, receipt_no: "CCP-RCPT-2026-000007", created_at: "2026-12-19T10:00:00+00:00" },
  ],
};

let subscription;
function apiGet(path) {
  if (path === "/api/plans") return Promise.resolve(PLANS);
  if (path === "/api/subscriptions/me") return Promise.resolve(subscription);
  if (path === "/api/payments/me") return Promise.resolve(PAYMENTS);
  if (path === "/api/payments/p-1/receipt") return Promise.resolve("<html><h1>Payment Receipt</h1></html>");
  if (path === "/api/study/tracked-exams") return Promise.resolve({ items: [{ id: "e1", name: "SSC CGL", is_primary: true }], primary_exam_id: "e1" });
  if (path.startsWith("/api/study/mocks/generated/options")) {
    const mode = { ready: true, question_count: 100, time_limit_mins: 60 };
    return Promise.resolve({ phases: [{ exam_phase_id: "ph1", id: "ph1", label: "Tier 1", name: "Tier 1", modes: { full: mode, short: mode, adaptive: mode }, topic_sections: [] }] });
  }
  if (path === "/api/ai/history") return Promise.resolve({ items: [] });
  return Promise.resolve({});
}

beforeEach(() => {
  subscription = FREE_SUB;
  mockAuth.isAuthed = true;
  api.get.mockReset();
  api.get.mockImplementation(apiGet);
  api.post.mockReset();
});

test("Pricing is back in the sidebar and /app/pricing renders", async () => {
  const DashShell = require("../../pages/DashShell").default;
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={["/app/notifications"]}>
        <Routes><Route path="/app/*" element={<DashShell />} /></Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
  expect((await screen.findByTestId("sidebar-pricing")).getAttribute("href")).toBe("/app/pricing");

  const { appRouteElements } = require("../../routes/appRoutes");
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={["/app/pricing"]}>
        <Suspense fallback={<div>loading</div>}><Routes>{appRouteElements}</Routes></Suspense>
      </MemoryRouter>
    </QueryClientProvider>,
  );
  expect(await screen.findByTestId("pricing-page", {}, { timeout: 4000 })).toBeTruthy();
});

test("Pricing shows Free vs Pro with the ₹299 / ₹3,000 plans from the API", async () => {
  const Pricing = require("../../pages/Pricing").default;
  render(<MemoryRouter><Pricing /></MemoryRouter>);
  const monthly = await screen.findByTestId("pricing-plan-pro_monthly");
  expect(monthly.textContent).toContain("₹299");
  expect(monthly.textContent).toContain("30 days");
  const annual = screen.getByTestId("pricing-plan-pro_annual");
  expect(annual.textContent).toContain("₹3,000");
  expect(annual.textContent).toContain("365 days");
  // Only the two Pro plans are sold, whatever else the table holds.
  expect(screen.queryByText(/1,999/)).toBeNull();
  expect(screen.getByTestId("pricing-card-free").textContent).toContain("25 practice questions a day");
  expect(screen.getByTestId("pricing-card-pro").textContent).toContain("The adaptive mock");
  // No GST figure anywhere; the page says none is charged.
  const text = screen.getByTestId("pricing-page").textContent;
  expect(text).toContain("No GST is charged");
  expect(text).toContain("Sold by John Example");
  expect(text).not.toMatch(/\d+\s?% ?GST|GSTIN|incl\.? GST|plus GST/i);
  // CTA-1: the buy buttons carry the facts; nothing claims a renewal.
  expect(text).toContain("One-time payment · no auto-renewal");
  expect(text).not.toMatch(/auto-?renews|renews automatically|cancel anytime|trial/i);
});

test("a failed price read says so and shows no made-up price", async () => {
  api.get.mockImplementation((path) => (path === "/api/plans" ? Promise.reject(new Error("down")) : apiGet(path)));
  const Pricing = require("../../pages/Pricing").default;
  render(<MemoryRouter><Pricing /></MemoryRouter>);
  expect(await screen.findByTestId("pricing-error")).toBeTruthy();
  expect(screen.queryByTestId("pricing-plan-pro_monthly")).toBeNull();
  expect(screen.getByTestId("pricing-card-pro").textContent).not.toMatch(/₹\s?\d/);
});

test("My plan shows Free with no expiry for a free user", async () => {
  const Pricing = require("../../pages/Pricing").default;
  render(<MemoryRouter><Pricing /></MemoryRouter>);
  await screen.findByTestId("pricing-plan-pro_monthly");
  await waitFor(() => expect(api.get).toHaveBeenCalledWith("/api/subscriptions/me"));
  expect(screen.getByTestId("my-plan-tier").textContent).toBe("Free");
  expect(screen.queryByTestId("my-plan-expiry")).toBeNull();
  expect(screen.queryByTestId("my-plan-renew")).toBeNull();
});

test("My plan shows the expiry, a Renew button and receipt links for Pro", async () => {
  subscription = PRO_SUB;
  const open = jest.fn(() => ({}));
  window.open = open;
  URL.createObjectURL = jest.fn(() => "blob:receipt");
  URL.revokeObjectURL = jest.fn();
  const Pricing = require("../../pages/Pricing").default;
  render(<MemoryRouter><Pricing /></MemoryRouter>);
  expect((await screen.findByTestId("my-plan-expiry")).textContent).toBe("18 January 2027");
  expect(screen.getByTestId("my-plan-renew")).toBeTruthy();
  const rows = within(screen.getByTestId("my-plan-payments")).getAllByRole("listitem");
  expect(rows).toHaveLength(1); // the unpaid "created" row has no receipt
  expect(rows[0].textContent).toContain("CCP-RCPT-2026-000007");
  expect(rows[0].textContent).toContain("₹299");
  fireEvent.click(screen.getByTestId("receipt-p-1"));
  await waitFor(() => expect(api.get).toHaveBeenCalledWith("/api/payments/p-1/receipt"));
  await waitFor(() => expect(open).toHaveBeenCalledWith("blob:receipt", "_blank", "noopener"));
  expect((await screen.findByTestId("pricing-buy-pro_monthly")).textContent).toBe("Extend Pro by 30 days — ₹299");
});

test("landing shows Free / Pro with API prices, and the old tiers are gone", async () => {
  mockAuth.isAuthed = false;
  const Landing = require("../../landingapp").default;
  const { container } = render(<MemoryRouter><Landing /></MemoryRouter>);
  expect(container.querySelector('nav a[href="#pricing"]')).toBeTruthy();
  const pricing = container.querySelector("#pricing");
  expect(pricing).toBeTruthy();
  await waitFor(() => expect(pricing.textContent).toContain("₹3,000"));
  expect(screen.getByTestId("landing-plan-free").textContent).toContain("₹0");
  const pro = screen.getByTestId("landing-plan-pro").textContent;
  expect(pro).toContain("₹299");
  expect(pro).toContain("for 30 days");
  expect(pro).toContain("for 365 days");
  // PRO-OFFER-1: the Pro card now names the free trial.
  expect(pricing.textContent).not.toMatch(/Study Plan|Mentor|₹999/);
  expect(pro).toContain("1-month free trial");
  expect(container.querySelector("#faq").textContent).toContain("Pro removes those limits");
});

test("the landing and Pricing pages list the same features", () => {
  const { FREE_FEATURES, PRO_FEATURES } = require("../billing/planCatalog");
  const Landing = require("../../landingapp").default;
  const Pricing = require("../../pages/Pricing").default;
  const landing = render(<MemoryRouter><Landing /></MemoryRouter>).container.querySelector("#pricing").textContent;
  const page = render(<MemoryRouter><Pricing /></MemoryRouter>).container.textContent;
  [...FREE_FEATURES, ...PRO_FEATURES].forEach((f) => {
    expect(landing).toContain(f);
    expect(page).toContain(f);
  });
  // Plan download does not exist, so it is not promised.
  expect(PRO_FEATURES.join(" ")).not.toMatch(/download/i);
});

test("the mocks launcher shows what is used and marks the adaptive mock Pro", async () => {
  const Launcher = require("../../pages/study/mocks/GeneratedMockLauncher").default;
  render(<MemoryRouter><Launcher /></MemoryRouter>);
  // CTA-1: what has been used, with the way to Pro; nothing at 0 used.
  expect((await screen.findByTestId("mock-mode-full-quota")).textContent).toBe(
    "1 of 2 free full mocks used this month · Get Pro for unlimited",
  );
  expect(within(screen.getByTestId("mock-mode-full-quota")).getByRole("link").getAttribute("href")).toBe("/app/pricing");
  expect(screen.queryByTestId("mock-mode-short-quota")).toBeNull();
  expect(screen.getByTestId("mock-mode-adaptive-pro").textContent).toBe("Pro");
});

test("a Pro user sees no quota line and no Pro badge on the launcher", async () => {
  subscription = PRO_SUB;
  const Launcher = require("../../pages/study/mocks/GeneratedMockLauncher").default;
  render(<MemoryRouter><Launcher /></MemoryRouter>);
  await screen.findByTestId("mock-mode-adaptive");
  await waitFor(() => expect(api.get).toHaveBeenCalledWith("/api/subscriptions/me"));
  expect(screen.queryByTestId("mock-mode-full-quota")).toBeNull();
  expect(screen.queryByTestId("mock-mode-adaptive-pro")).toBeNull();
});

test("AI chat shows messages used, and a refused message is taken back out", async () => {
  const AIChat = require("../../pages/AIChat").default;
  Element.prototype.scrollIntoView = jest.fn();
  render(<MemoryRouter><AIChat /></MemoryRouter>);
  expect((await screen.findByTestId("ai-quota-hint")).textContent).toBe(
    "2 of 5 free AI messages used today · Get Pro for more messages",
  );
  api.post.mockRejectedValue(Object.assign(new Error("limit"), { status: 402 }));
  fireEvent.change(screen.getByTestId("ai-input"), { target: { value: "one more" } });
  fireEvent.submit(screen.getByTestId("ai-form"));
  await waitFor(() => expect(api.post).toHaveBeenCalled());
  await waitFor(() => expect(screen.queryByText("thinking…")).toBeNull());
  expect(screen.getByTestId("ai-input").value).toBe("one more");
});
