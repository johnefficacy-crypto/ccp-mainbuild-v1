/**
 * PRO-OFFER-1 — with subscriptions on: the free-trial button shows only to a
 * learner who can take it, starting it shows the toast and "Pro (trial)",
 * the upgrade prompt offers the trial first, the yearly card shows the
 * computed saving, and the Terms carry the Free trial clause.
 */
import React from "react";
import { MemoryRouter } from "react-router-dom";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";

jest.mock("../config/env", () => ({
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

const { api } = require("../../lib/api");
const { default: ToastProvider } = require("../ui/ToastProvider");
const { emitPlanLimit } = require("../../lib/planLimit");

const TRIAL_END = "2027-01-18T10:00:00+00:00";
const PLANS = [
  { id: "pro_annual", plan_code: "pro_annual", name: "Pro", price_inr: 300000, interval: "annual" },
  { id: "pro_monthly", plan_code: "pro_monthly", name: "Pro", price_inr: 29900, interval: "monthly" },
];
const FREE_SUB = { tier: "free", plan_code: null, period_end: null, is_trial: false, enabled: true, usage: {} };
const TRIAL_SUB = { tier: "pro", plan_code: "pro_monthly", period_end: TRIAL_END, is_trial: true, enabled: true, usage: {} };
const PAID_SUB = { ...TRIAL_SUB, is_trial: false };

let state;
function apiGet(path) {
  if (path === "/api/plans") return Promise.resolve({ plans: state.plans });
  if (path === "/api/subscriptions/me") return Promise.resolve(state.subscription);
  if (path === "/api/subscriptions/trial") return Promise.resolve(state.trial);
  if (path === "/api/payments/me") return Promise.resolve({ payments: [] });
  return Promise.resolve({});
}

beforeEach(() => {
  state = { plans: PLANS, subscription: FREE_SUB, trial: { eligible: true, reason: null } };
  mockAuth.isAuthed = true;
  mockAuth.user = { id: "u1", name: "Asha", email: "a@example.com", role: "user" };
  api.get.mockReset();
  api.get.mockImplementation(apiGet);
  api.post.mockReset();
  api.post.mockImplementation((path) => {
    if (path === "/api/subscriptions/trial/start") {
      state.subscription = TRIAL_SUB;
      state.trial = { eligible: false, reason: "used" };
      return Promise.resolve({ started: true, is_trial: true, period_end: TRIAL_END, active: true });
    }
    return Promise.resolve({});
  });
  Element.prototype.scrollIntoView = jest.fn();
});

function renderPricing() {
  const Pricing = require("../../pages/Pricing").default;
  return render(<ToastProvider><MemoryRouter><Pricing /></MemoryRouter></ToastProvider>);
}

// ─── Pricing page ─────────────────────────────────────────────────────────────

test("an eligible learner sees the trial as the primary button, with no payment asked", async () => {
  renderPricing();
  const start = await screen.findByTestId("pricing-trial-start");
  expect(start.textContent).toBe("Start 1-month free trial");
  expect(start.className).toContain("btn-primary");
  expect(screen.getByTestId("pricing-trial").textContent).toContain("No payment needed. Ends on its own after 30 days.");
  // Buying stays possible, as the secondary action.
  expect(screen.getByTestId("pricing-buy-pro_monthly").className).toContain("btn-ghost");
  expect(screen.queryByTestId("pricing-trial-active")).toBeNull();
});

test.each(["used", "paid_before", "phone_used", "anonymous", "disabled"])(
  "no trial button when the server says %s",
  async (reason) => {
    state.trial = { eligible: false, reason };
    renderPricing();
    await screen.findByTestId("pricing-plan-pro_monthly");
    await waitFor(() => expect(api.get).toHaveBeenCalledWith("/api/subscriptions/trial"));
    expect(screen.queryByTestId("pricing-trial-start")).toBeNull();
    expect(screen.getByTestId("pricing-page").textContent).not.toMatch(/free trial/i);
    // CTA-1: with no trial to offer, the yearly plan is the primary button.
    expect(screen.getByTestId("pricing-buy-pro_annual").className).toContain("btn-primary");
    expect(screen.getByTestId("pricing-buy-pro_monthly").className).toContain("btn-ghost");
  },
);

test("no trial button when the eligibility read fails, and guests are not asked at all", async () => {
  api.get.mockImplementation((path) =>
    path === "/api/subscriptions/trial" ? Promise.reject(new Error("down")) : apiGet(path));
  const first = renderPricing();
  await screen.findByTestId("pricing-plan-pro_monthly");
  expect(screen.queryByTestId("pricing-trial-start")).toBeNull();
  first.unmount();

  api.get.mockClear();
  api.get.mockImplementation(apiGet);
  mockAuth.user = null;
  renderPricing();
  await screen.findByTestId("pricing-plan-pro_monthly");
  expect(api.get).not.toHaveBeenCalledWith("/api/subscriptions/trial");
  expect(screen.queryByTestId("pricing-trial-start")).toBeNull();
});

test("starting the trial shows the toast, and My plan shows Pro (trial) with the end date", async () => {
  renderPricing();
  fireEvent.click(await screen.findByTestId("pricing-trial-start"));
  expect(await screen.findByText("Pro trial started — ends 18 January 2027")).toBeTruthy();
  expect(api.post).toHaveBeenCalledWith("/api/subscriptions/trial/start");
  expect(api.post).toHaveBeenCalledTimes(1);

  await waitFor(() => expect(screen.getByTestId("my-plan-tier").textContent).toContain("Pro (trial)"));
  expect(screen.getByTestId("my-plan-expiry").textContent).toBe("18 January 2027");
  expect(screen.getByTestId("my-plan").textContent).toContain("nothing is charged");
  expect(screen.queryByTestId("pricing-trial-start")).toBeNull();

  const active = screen.getByTestId("pricing-trial-active");
  expect(active.textContent).toContain("Pro trial · ends 18 January 2027");
  // CTA-1: the buy buttons themselves say "Keep Pro after your trial".
  expect(screen.getByTestId("pricing-buy-pro_monthly").textContent).toBe("Keep Pro after your trial — ₹299");
  expect(screen.getByTestId("pricing-buy-pro_annual").textContent).toBe("Keep Pro after your trial — ₹3,000");
});

test("a failed start says so and changes nothing", async () => {
  api.post.mockImplementation(() => Promise.reject(Object.assign(new Error("nope"), { status: 409 })));
  renderPricing();
  fireEvent.click(await screen.findByTestId("pricing-trial-start"));
  expect(await screen.findByText("We couldn't start your free trial. Please try again.")).toBeTruthy();
  expect(screen.getByTestId("my-plan-tier").textContent).toContain("Free");
});

test("a paid Pro learner sees plain Pro, not the trial wording", async () => {
  state.subscription = PAID_SUB;
  state.trial = { eligible: false, reason: "paid_before" };
  renderPricing();
  await waitFor(() => expect(screen.getByTestId("my-plan-tier").textContent).toContain("Pro until"));
  expect(screen.getByTestId("my-plan-tier").textContent).not.toContain("trial");
  expect(screen.queryByTestId("pricing-trial-active")).toBeNull();
  expect(screen.getByTestId("my-plan-renew").textContent).toBe("Extend Pro");
});

// ─── yearly display ───────────────────────────────────────────────────────────

test("the yearly card shows the struck-through 12-month price, the saving and the monthly equivalent", async () => {
  renderPricing();
  const annual = await screen.findByTestId("pricing-plan-pro_annual");
  const full = screen.getByTestId("pricing-yearly-full");
  expect(full.tagName).toBe("S");
  expect(full.textContent).toContain("₹3,588");
  expect(annual.textContent).toContain("₹3,000");
  expect(screen.getByTestId("pricing-yearly-badge").textContent).toBe("Save 16%");
  expect(screen.getByTestId("pricing-yearly-per-month").textContent).toBe("≈ ₹250/month billed yearly");
  expect(screen.getByTestId("pricing-plan-pro_monthly").textContent).not.toMatch(/Save|≈/);
});

test("with one plan missing there is no badge and no struck-through price", async () => {
  state.plans = PLANS.filter((p) => p.plan_code === "pro_annual");
  renderPricing();
  await screen.findByTestId("pricing-plan-pro_annual");
  expect(screen.queryByTestId("pricing-yearly-badge")).toBeNull();
  expect(screen.queryByTestId("pricing-yearly-full")).toBeNull();
  expect(screen.queryByTestId("pricing-yearly-per-month")).toBeNull();
});

test("the landing Pro card shows the free trial and the same yearly figures", async () => {
  mockAuth.isAuthed = false;
  mockAuth.user = null;
  const LandingApp = require("../../landingapp").default;
  render(<MemoryRouter><LandingApp /></MemoryRouter>);
  const pro = await screen.findByTestId("landing-plan-pro");
  await waitFor(() => expect(pro.textContent).toContain("₹3,000"));
  expect(screen.getByTestId("landing-plan-trial").textContent).toBe("1-month free trial");
  expect(screen.getByTestId("landing-yearly-full").textContent).toBe("₹3,588");
  expect(screen.getByTestId("landing-yearly-badge").textContent).toBe("Save 16%");
  expect(screen.getByTestId("landing-yearly-per-month").textContent).toBe("≈ ₹250/month billed yearly");
  expect(screen.getByTestId("landing-plan-free").textContent).not.toMatch(/trial|Save/);
});

// ─── upgrade prompt ───────────────────────────────────────────────────────────

const DETAIL = { code: "plan_limit", feature: "practice_q", limit: 20, used: 20, upgrade: true };

function renderHost() {
  const { UpgradePromptHost } = require("./UpgradePrompt");
  return render(<ToastProvider><MemoryRouter><UpgradePromptHost /></MemoryRouter></ToastProvider>);
}

test("the upgrade prompt offers the trial first; starting it closes the prompt, toasts and retries nothing", async () => {
  renderHost();
  act(() => emitPlanLimit(DETAIL));
  const start = await screen.findByTestId("upgrade-prompt-trial");
  expect(start.textContent).toBe("Start 1-month free trial");
  expect(start.className).toContain("btn-primary");
  const plans = screen.getByTestId("upgrade-prompt-cta");
  expect(plans.textContent).toBe("See Pro plans");
  expect(plans.className).toContain("btn-ghost");
  expect(plans.getAttribute("href")).toBe("/app/pricing");
  // The trial comes before the link to plans.
  expect(start.compareDocumentPosition(plans) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  expect(screen.getByTestId("upgrade-prompt-trial-note").textContent).toBe("No payment needed. Ends on its own after 30 days.");

  fireEvent.click(start);
  expect(await screen.findByText("Pro trial started — ends 18 January 2027")).toBeTruthy();
  await waitFor(() => expect(screen.queryByTestId("upgrade-prompt")).toBeNull());
  expect(api.post.mock.calls).toEqual([["/api/subscriptions/trial/start"]]);
});

test("the upgrade prompt leads with Pro for a learner who cannot take the trial", async () => {
  state.trial = { eligible: false, reason: "used" };
  renderHost();
  act(() => emitPlanLimit(DETAIL));
  await screen.findByTestId("upgrade-prompt");
  await waitFor(() => expect(api.get).toHaveBeenCalledWith("/api/subscriptions/trial"));
  expect(screen.queryByTestId("upgrade-prompt-trial")).toBeNull();
  // CTA-1: the Pro button carries the lowest live monthly price.
  await waitFor(() => expect(screen.getByTestId("upgrade-prompt-cta").textContent).toBe("Get Pro — from ₹250/month"));
  expect(screen.getByTestId("upgrade-prompt-cta").className).toContain("btn-primary");
});

// ─── terms ────────────────────────────────────────────────────────────────────

test("the Terms carry the Free trial clause and the legal version is unchanged", () => {
  const Terms = require("../../pages/legal/TermsOfService").default;
  const { LEGAL_VERSION } = require("../../features/legal/version");
  render(<MemoryRouter><Terms /></MemoryRouter>);
  const clause = screen.getByTestId("terms-free-trial").textContent;
  expect(clause).toContain("Free trial");
  expect(clause).toContain("30 days");
  expect(clause).toContain("One free trial per account and per phone number");
  expect(clause).toMatch(/do not ask for or collect any payment details/);
  expect(clause).toMatch(/ends automatically, without any charge/);
  expect(clause).toMatch(/may end a trial that is being abused/);
  expect(LEGAL_VERSION).toBe("2026-12-19");
});
