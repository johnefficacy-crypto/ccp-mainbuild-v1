/**
 * CTA-1 — calls to action with subscriptions on: one plan state for every
 * surface, priced buy buttons, the sidebar card, the Today banner, usage
 * lines, the landing page, the /sell page and the sign-up return path.
 */
import React from "react";
import { MemoryRouter, Route, Routes, useLocation } from "react-router-dom";
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";

jest.mock("../../config/env", () => ({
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
jest.mock("../../../lib/api", () => ({
  api: { get: jest.fn(), post: jest.fn() },
  getApiErrorMessage: (e) => (e && e.message) || "error",
}));
const mockAuth = { user: { id: "u1", name: "Asha", email: "a@example.com", role: "user" }, isAuthed: true, logout: jest.fn() };
jest.mock("../../../lib/authContext", () => ({ useAuth: () => mockAuth }));

const { api } = require("../../../lib/api");
const { default: ToastProvider } = require("../../ui/ToastProvider");
const { planStateFrom, daysLeft, extendedEnd } = require("../../billing/usePlanState");
const { isCtaReturnPath, signupHref, ctaTarget } = require("../returnPath");
const { usageText } = require("../../billing/UsageHint");

const DAY = 24 * 60 * 60 * 1000;
const inDays = (n) => new Date(Date.now() + n * DAY - 60 * 60 * 1000).toISOString();
const PLANS = [
  { id: "pro_annual", plan_code: "pro_annual", name: "Pro", price_inr: 300000, interval: "annual" },
  { id: "pro_monthly", plan_code: "pro_monthly", name: "Pro", price_inr: 29900, interval: "monthly" },
];
const USAGE = {
  practice_q: { used: 4, limit: 25, remaining: 21 },
  mock_full: { used: 1, limit: 2, remaining: 1 },
  mock_short: { used: 0, limit: 4, remaining: 4 },
  ai_msg: { used: 3, limit: 5, remaining: 2 },
};
const FREE = { tier: "free", plan_code: null, period_end: null, is_trial: false, enabled: true, usage: USAGE };
const TRIAL = (end) => ({ tier: "pro", plan_code: "pro_monthly", period_end: end, is_trial: true, enabled: true, usage: {} });
const PRO = (end) => ({ ...TRIAL(end), is_trial: false });

let state;
function apiGet(path) {
  if (path === "/api/plans") return Promise.resolve({ plans: state.plans });
  if (path === "/api/subscriptions/me") return Promise.resolve(state.subscription);
  if (path === "/api/subscriptions/trial") return Promise.resolve(state.trial);
  if (path === "/api/payments/me") return Promise.resolve({ payments: [] });
  return Promise.resolve({});
}

beforeEach(() => {
  state = { plans: PLANS, subscription: FREE, trial: { eligible: true, reason: null } };
  mockAuth.isAuthed = true;
  mockAuth.user = { id: "u1", name: "Asha", email: "a@example.com", role: "user" };
  api.get.mockReset();
  api.get.mockImplementation(apiGet);
  api.post.mockReset();
  api.post.mockImplementation((path) => {
    if (path === "/api/subscriptions/trial/start") {
      const end = inDays(30);
      state.subscription = TRIAL(end);
      state.trial = { eligible: false, reason: "used" };
      return Promise.resolve({ started: true, is_trial: true, period_end: end, active: true });
    }
    if (path === "/api/payments/order") {
      return Promise.resolve({ order: { id: "order_1", amount: 300000, currency: "INR" }, key_id: "rzp_test" });
    }
    return Promise.resolve({});
  });
  Element.prototype.scrollIntoView = jest.fn();
  window.localStorage.clear();
});

function Probe() {
  const loc = useLocation();
  return <div data-testid="probe">{loc.pathname + loc.search}</div>;
}

// ─── plan state ───────────────────────────────────────────────────────────────

describe("planStateFrom", () => {
  test.each([
    ["flag_off", { enabled: false, subscription: FREE, trialEligible: true }],
    ["flag_off", { enabled: true, subscription: { ...FREE, enabled: false }, trialEligible: true }],
    ["free_trial_eligible", { enabled: true, subscription: FREE, trialEligible: true }],
    ["free_trial_used", { enabled: true, subscription: FREE, trialEligible: false }],
    ["trial", { enabled: true, subscription: TRIAL(inDays(5)), trialEligible: false }],
    ["pro", { enabled: true, subscription: PRO(inDays(5)), trialEligible: false }],
  ])("%s", (expected, input) => {
    expect(planStateFrom(input)).toBe(expected);
  });

  test("days left round up and stop at 0; renewals start at max(now, end)", () => {
    const now = Date.UTC(2027, 0, 1);
    expect(daysLeft(new Date(now + 2.5 * DAY).toISOString(), now)).toBe(3);
    expect(daysLeft(new Date(now - DAY).toISOString(), now)).toBe(0);
    expect(extendedEnd(new Date(now + 10 * DAY).toISOString(), 30, now)).toBe(new Date(now + 40 * DAY).toISOString());
    expect(extendedEnd(new Date(now - 10 * DAY).toISOString(), 30, now)).toBe(new Date(now + 30 * DAY).toISOString());
  });
});

// ─── return path ──────────────────────────────────────────────────────────────

describe("return path", () => {
  test.each(["/app/pricing", "/app", "/app/study/mocks?x=1", "/sell", "/sell?type=notes"])("accepts %s", (p) => {
    expect(isCtaReturnPath(p)).toBe(true);
    expect(signupHref(p)).toBe(`/signup?next=${encodeURIComponent(p)}`);
  });
  test.each([
    "//evil.com",
    "//evil.com/app",
    "https://evil.com/app",
    "http://app",
    "/\\evil.com",
    "/%2Fevil.com",
    "/blog",
    "/application",
    "/seller",
    "app/pricing",
    "",
    null,
  ])("rejects %s", (p) => {
    expect(isCtaReturnPath(p)).toBe(false);
    expect(signupHref(p)).toBe("/signup");
  });
  test("signed-in visitors go straight to the page", () => {
    expect(ctaTarget("/app/pricing", true)).toBe("/app/pricing");
    expect(ctaTarget("/app/pricing", false)).toBe("/signup?next=%2Fapp%2Fpricing");
  });
  test("sign-up honours the CTA's next after sign-in (OTP and Google read the same value)", () => {
    const { resolvePostAuthRedirect } = require("../../../lib/resolvePostAuthRedirect");
    expect(resolvePostAuthRedirect({}, new URLSearchParams("next=%2Fapp%2Fpricing"), "/app")).toBe("/app/pricing");
    expect(resolvePostAuthRedirect({}, new URLSearchParams("next=%2F%2Fevil.com"), "/app")).toBe("/app");
    expect(resolvePostAuthRedirect({ next: "https://evil.com" })).toBe("/app");
  });
});

// ─── Pricing ──────────────────────────────────────────────────────────────────

function renderPricing() {
  const Pricing = require("../../../pages/Pricing").default;
  return render(
    <ToastProvider>
      <MemoryRouter initialEntries={["/app/pricing"]}>
        <Routes>
          <Route path="/app/pricing" element={<Pricing />} />
          <Route path="*" element={<Probe />} />
        </Routes>
      </MemoryRouter>
    </ToastProvider>,
  );
}

describe("Pricing buy buttons", () => {
  test("labels carry the live prices; yearly is primary with Best value; facts link the refund policy", async () => {
    state.trial = { eligible: false, reason: "used" };
    state.plans = PLANS.map((p) => (p.plan_code === "pro_monthly" ? { ...p, price_inr: 34900 } : p));
    renderPricing();
    const monthly = await screen.findByTestId("pricing-buy-pro_monthly");
    await waitFor(() => expect(api.get).toHaveBeenCalledWith("/api/subscriptions/trial"));
    expect(monthly.textContent).toBe("Get Pro for 30 days — ₹349");
    const yearly = screen.getByTestId("pricing-buy-pro_annual");
    expect(yearly.textContent).toBe("Get Pro for 1 year — ₹3,000");
    expect(yearly.className).toContain("btn-primary");
    expect(monthly.className).not.toContain("btn-primary");
    expect(within(screen.getByTestId("pricing-plan-pro_annual")).getByTestId("pricing-best-value").textContent).toBe("Best value");
    expect(screen.getByTestId("pricing-facts").textContent).toContain(
      "One-time payment · no auto-renewal · 7-day refund if you've started fewer than 2 mocks",
    );
    expect(screen.getByTestId("pricing-refund-link").getAttribute("href")).toBe("/refund-policy");
    expect(screen.queryByTestId("pricing-trial-start")).toBeNull();
  });

  test("trial-eligible: the trial stays the one primary button, above the plans", async () => {
    renderPricing();
    const start = await screen.findByTestId("pricing-trial-start");
    expect(start.className).toContain("btn-primary");
    await screen.findByTestId("pricing-buy-pro_annual");
    expect(screen.getByTestId("pricing-buy-pro_annual").className).not.toContain("btn-primary");
    expect(screen.getByTestId("pricing-buy-pro_monthly").className).not.toContain("btn-primary");
    expect(start.compareDocumentPosition(screen.getByTestId("pricing-buy-pro_annual")) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(screen.getByTestId("pricing-page").querySelectorAll(".btn-primary")).toHaveLength(1);
  });

  test("on a trial: Keep Pro after your trial, with the prices", async () => {
    state.subscription = TRIAL(inDays(10));
    state.trial = { eligible: false, reason: "used" };
    renderPricing();
    await waitFor(() =>
      expect(screen.getByTestId("pricing-buy-pro_monthly").textContent).toBe("Keep Pro after your trial — ₹299"));
    expect(screen.getByTestId("pricing-buy-pro_annual").textContent).toBe("Keep Pro after your trial — ₹3,000");
  });

  test("Pro: Extend Pro, with the end date the max(now, end) rule gives", async () => {
    const end = "2099-03-01T00:00:00+00:00";
    state.subscription = PRO(end);
    state.trial = { eligible: false, reason: "paid_before" };
    renderPricing();
    await waitFor(() =>
      expect(screen.getByTestId("pricing-buy-pro_annual").textContent).toBe("Extend Pro by 1 year — ₹3,000"));
    expect(screen.getByTestId("pricing-buy-pro_monthly").textContent).toBe("Extend Pro by 30 days — ₹299");
    expect(screen.getByTestId("pricing-extends-pro_monthly").textContent).toBe("Pro until 31 March 2099 after this");
    expect(screen.getByTestId("my-plan-expiry").textContent).toBe("1 March 2099");
  });

  test("logged out: the buttons go to sign-up and come back to /app/pricing", async () => {
    mockAuth.user = null;
    mockAuth.isAuthed = false;
    renderPricing();
    const yearly = await screen.findByTestId("pricing-buy-pro_annual");
    expect(yearly.tagName).toBe("A");
    expect(yearly.getAttribute("href")).toBe("/signup?next=%2Fapp%2Fpricing");
    expect(yearly.textContent).toBe("Get Pro for 1 year — ₹3,000");
    expect(api.get).not.toHaveBeenCalledWith("/api/subscriptions/me");
  });

  test("a failed or cancelled payment says nothing was charged and offers Try again", async () => {
    state.trial = { eligible: false, reason: "used" };
    const instances = [];
    window.Razorpay = class {
      constructor(opts) {
        this.opts = opts;
        this.handlers = {};
        this.open = jest.fn();
        instances.push(this);
      }
      on(ev, cb) {
        this.handlers[ev] = cb;
      }
    };
    renderPricing();
    fireEvent.click(await screen.findByTestId("pricing-buy-pro_annual"));
    await waitFor(() => expect(instances).toHaveLength(1));
    act(() => instances[0].handlers["payment.failed"]());
    const failed = screen.getByTestId("pricing-payment-failed");
    expect(failed.getAttribute("role")).toBe("alert");
    expect(failed.textContent).toContain("Payment didn't go through — nothing was charged.");
    // SUPPORT-1: the failure message links to the Pro answers on the Help page.
    expect(screen.getByTestId("pricing-payment-help")).toHaveAttribute("href", "/app/help#pro");
    fireEvent.click(screen.getByTestId("pricing-retry"));
    await waitFor(() => expect(instances).toHaveLength(2));
    expect(api.post).toHaveBeenLastCalledWith("/api/payments/order", { plan_id: "pro_annual" });
    expect(screen.queryByTestId("pricing-payment-failed")).toBeNull();
    // Closing the checkout without paying is treated the same way.
    act(() => instances[1].opts.modal.ondismiss());
    expect(screen.getByTestId("pricing-payment-failed")).toBeTruthy();
    delete window.Razorpay;
  });
});

// ─── sidebar card ─────────────────────────────────────────────────────────────

function renderCard() {
  const SidebarPlanCard = require("../../billing/SidebarPlanCard").default;
  return render(
    <ToastProvider>
      <MemoryRouter>
        <SidebarPlanCard />
      </MemoryRouter>
    </ToastProvider>,
  );
}

describe("sidebar plan card", () => {
  test("trial-eligible: starts the trial directly, with the toast", async () => {
    renderCard();
    const btn = await screen.findByTestId("sidebar-upgrade");
    expect(btn.tagName).toBe("BUTTON");
    expect(btn.textContent).toBe("Try Pro free for 1 month");
    fireEvent.click(btn);
    expect(await screen.findByText(/^Pro trial started — ends /)).toBeTruthy();
    expect(api.post).toHaveBeenCalledWith("/api/subscriptions/trial/start");
    // The card then follows the new state.
    await waitFor(() => expect(screen.getByTestId("sidebar-trial-days").textContent).toBe("Pro trial · 30 days left"));
  });

  test("trial used: Get Pro from the lowest monthly price, to /app/pricing", async () => {
    state.trial = { eligible: false, reason: "used" };
    renderCard();
    await waitFor(() => expect(screen.getByTestId("sidebar-upgrade").textContent).toBe("Get Pro — from ₹250/month"));
    expect(screen.getByTestId("sidebar-upgrade").getAttribute("href")).toBe("/app/pricing");
  });

  test("on a trial: days left and Keep Pro", async () => {
    state.subscription = TRIAL(inDays(10));
    state.trial = { eligible: false, reason: "used" };
    renderCard();
    expect((await screen.findByTestId("sidebar-trial-days")).textContent).toBe("Pro trial · 10 days left");
    expect(screen.getByTestId("sidebar-upgrade").textContent).toBe("Keep Pro");
    expect(screen.getByTestId("sidebar-upgrade").getAttribute("href")).toBe("/app/pricing");
  });

  test("Pro: a quiet line with the end date and no button", async () => {
    state.subscription = PRO("2099-03-01T00:00:00+00:00");
    state.trial = { eligible: false, reason: "paid_before" };
    renderCard();
    expect((await screen.findByTestId("sidebar-plan-pro")).textContent).toBe("Pro · until 1 March 2099");
    expect(screen.queryByTestId("sidebar-upgrade")).toBeNull();
    expect(screen.queryByRole("button")).toBeNull();
  });

  test("nothing on the Pricing page, whose own buttons lead there", async () => {
    const SidebarPlanCard = require("../../billing/SidebarPlanCard").default;
    const { container } = render(
      <ToastProvider><MemoryRouter initialEntries={["/app/pricing"]}><SidebarPlanCard /></MemoryRouter></ToastProvider>,
    );
    await waitFor(() => expect(api.get).toHaveBeenCalledWith("/api/subscriptions/trial"));
    await act(async () => {});
    expect(container.textContent).toBe("");
  });

  test("nothing while the plan is unknown or the read failed", async () => {
    api.get.mockImplementation((path) =>
      path === "/api/subscriptions/me" ? Promise.reject(new Error("down")) : apiGet(path));
    const { container } = renderCard();
    await waitFor(() => expect(api.get).toHaveBeenCalledWith("/api/subscriptions/trial"));
    expect(container.textContent).toBe("");
  });
});

// ─── Today banner ─────────────────────────────────────────────────────────────

function renderBanner() {
  const ProEndingBanner = require("../../billing/ProEndingBanner").default;
  return render(
    <ToastProvider>
      <MemoryRouter>
        <ProEndingBanner />
      </MemoryRouter>
    </ToastProvider>,
  );
}

describe("Today banner", () => {
  test("a trial ending within 3 days shows, and Dismiss hides it for 24 hours", async () => {
    state.subscription = TRIAL(inDays(2));
    state.trial = { eligible: false, reason: "used" };
    const first = renderBanner();
    expect((await screen.findByTestId("pro-ending-text")).textContent).toMatch(/^Your Pro trial ends on \d+ \w+ \d{4}$/);
    expect(screen.getByTestId("pro-ending-keep").getAttribute("href")).toBe("/app/pricing");
    fireEvent.click(screen.getByTestId("pro-ending-dismiss"));
    expect(screen.queryByTestId("pro-ending-banner")).toBeNull();
    first.unmount();

    renderBanner();
    await waitFor(() => expect(api.get).toHaveBeenCalledWith("/api/subscriptions/me"));
    await act(async () => {});
    expect(screen.queryByTestId("pro-ending-banner")).toBeNull();
  });

  test("it comes back after 24 hours, and says plan for a paid period", async () => {
    window.localStorage.setItem("cc.proEndingBanner.dismissedAt", String(Date.now() - 25 * 60 * 60 * 1000));
    state.subscription = PRO(inDays(1));
    state.trial = { eligible: false, reason: "paid_before" };
    renderBanner();
    expect((await screen.findByTestId("pro-ending-text")).textContent).toMatch(/^Your Pro plan ends on /);
  });

  test("nothing when the end is more than 3 days away, or for a free learner", async () => {
    state.subscription = TRIAL(inDays(5));
    const a = renderBanner();
    await waitFor(() => expect(api.get).toHaveBeenCalledWith("/api/subscriptions/trial"));
    await act(async () => {});
    expect(screen.queryByTestId("pro-ending-banner")).toBeNull();
    a.unmount();
    state.subscription = FREE;
    renderBanner();
    await act(async () => {});
    expect(screen.queryByTestId("pro-ending-banner")).toBeNull();
  });

  test("storage that throws does not break it", async () => {
    state.subscription = TRIAL(inDays(2));
    const getItem = jest.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new Error("denied");
    });
    const setItem = jest.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new Error("denied");
    });
    renderBanner();
    expect(await screen.findByTestId("pro-ending-banner")).toBeTruthy();
    fireEvent.click(screen.getByTestId("pro-ending-dismiss"));
    expect(screen.queryByTestId("pro-ending-banner")).toBeNull();
    getItem.mockRestore();
    setItem.mockRestore();
  });
});

// ─── usage lines ──────────────────────────────────────────────────────────────

describe("usage line", () => {
  test("uses the server's numbers; nothing at 0, for Pro, or without a limit", () => {
    expect(usageText(USAGE, "mock_full", "full mocks", "this month")).toBe("1 of 2 free full mocks used this month");
    expect(usageText(USAGE, "ai_msg", "AI messages", "today")).toBe("3 of 5 free AI messages used today");
    expect(usageText(USAGE, "mock_short", "short mocks", "this month")).toBeNull();
    expect(usageText(USAGE, "mock_full", "full mocks", "this month", true)).toBeNull();
    expect(usageText({ mock_full: { used: 3, limit: null } }, "mock_full", "full mocks", "this month")).toBeNull();
    expect(usageText(null, "mock_full", "full mocks", "this month")).toBeNull();
  });

  test("AI chat: no line for a Pro learner", async () => {
    state.subscription = { ...PRO(inDays(20)), usage: { ai_msg: { used: 3, limit: 50, remaining: 47 } } };
    const AIChat = require("../../../pages/AIChat").default;
    render(<MemoryRouter><AIChat /></MemoryRouter>);
    await waitFor(() => expect(api.get).toHaveBeenCalledWith("/api/subscriptions/me"));
    await act(async () => {});
    expect(screen.queryByTestId("ai-quota-hint")).toBeNull();
  });
});

// ─── upgrade prompt ───────────────────────────────────────────────────────────

test("the upgrade prompt's Pro button matches the sidebar's", async () => {
  state.trial = { eligible: false, reason: "used" };
  const UpgradePrompt = require("../../billing/UpgradePrompt").default;
  render(<ToastProvider><MemoryRouter><UpgradePrompt detail={{ feature: "mock_full", limit: 2, used: 2 }} onClose={() => {}} /></MemoryRouter></ToastProvider>);
  await waitFor(() => expect(screen.getByTestId("upgrade-prompt-cta").textContent).toBe("Get Pro — from ₹250/month"));
});

// ─── landing ──────────────────────────────────────────────────────────────────

function renderLanding() {
  const Landing = require("../../../landingapp").default;
  return render(
    <MemoryRouter initialEntries={["/"]}>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="*" element={<Probe />} />
      </Routes>
    </MemoryRouter>,
  );
}

describe("landing", () => {
  test("logged out: Start free, the trial link, and the Pro card sends to sign-up and back to /app/pricing", async () => {
    mockAuth.isAuthed = false;
    mockAuth.user = null;
    const { container } = renderLanding();
    expect(container.querySelector("nav .btn-primary").textContent).toBe("Start free");
    const trialLink = screen.getByTestId("hero-trial-link");
    expect(trialLink.textContent).toBe("Try Pro free for 1 month — no payment needed");
    expect(trialLink.getAttribute("href")).toBe("/signup?next=%2Fapp%2Fpricing");
    expect(screen.getByTestId("landing-plan-free-cta").textContent).toBe("Start free");
    expect(screen.getByTestId("landing-plan-pro-more").textContent).toBe("See Pro plans");
    expect(screen.getByTestId("landing-plan-pro-more").getAttribute("href")).toBe("/signup?next=%2Fapp%2Fpricing");
    const pro = screen.getByTestId("landing-plan-pro-cta");
    expect(pro.textContent).toBe("Start 1-month free trial");
    fireEvent.click(pro);
    expect(screen.getByTestId("probe").textContent).toBe("/signup?next=%2Fapp%2Fpricing");
  });

  test("logged in: Open my dashboard, and the trial link goes straight to Pricing", () => {
    renderLanding();
    expect(document.querySelector("nav .btn-primary").textContent).toBe("Open my dashboard");
    expect(screen.getByTestId("hero-trial-link").getAttribute("href")).toBe("/app/pricing");
    expect(screen.getByTestId("landing-final-start").textContent).toBe("Open my dashboard");
    expect(screen.queryByTestId("landing-sticky-start")).toBeNull();
  });

  test("seller section, final band and footer: real links to /sell; About is gone", () => {
    mockAuth.isAuthed = false;
    renderLanding();
    expect(screen.getByTestId("landing-sell-mentor").getAttribute("href")).toBe("/sell?type=mentor_lecture");
    expect(screen.getByTestId("landing-sell-notes").getAttribute("href")).toBe("/sell?type=notes");
    expect(screen.getByTestId("landing-sell-mentor").className).toContain("btn-primary");
    expect(screen.getByTestId("landing-sell-notes").className).toContain("btn-secondary");
    expect(screen.getByTestId("landing-final-eligibility").getAttribute("href")).toBe("/signup?next=%2Fapp%2Feligibility");
    expect(screen.getByTestId("landing-final-start").getAttribute("href")).toBe("/signup");
    const footer = document.querySelector("footer");
    expect(within(footer).getByTestId("footer-sell").getAttribute("href")).toBe("/sell");
    expect(within(footer).queryByText("About")).toBeNull();
    expect(within(footer).queryAllByRole("button")).toEqual([]);
    // The seller section sits before the final band, which sits before the footer.
    const sell = screen.getByTestId("landing-sell");
    const band = screen.getByTestId("landing-final-cta");
    expect(sell.compareDocumentPosition(band) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(band.compareDocumentPosition(footer) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  describe("phone sticky bar", () => {
    let observers;
    beforeEach(() => {
      observers = [];
      global.IntersectionObserver = class {
        constructor(cb) {
          this.cb = cb;
          this.els = [];
          observers.push(this);
        }
        observe(el) {
          this.els.push(el);
        }
        disconnect() {}
      };
    });
    afterEach(() => {
      delete global.IntersectionObserver;
    });
    const fire = (el, isIntersecting) => {
      const io = observers.find((o) => o.els.includes(el));
      act(() => io.cb([{ target: el, isIntersecting }]));
    };

    test("appears once the hero scrolls away, hides over the footer", () => {
      mockAuth.isAuthed = false;
      renderLanding();
      const hero = document.getElementById("top");
      const footer = document.querySelector("footer");
      expect(screen.queryByTestId("landing-sticky-start")).toBeNull();
      fire(hero, false);
      const cta = screen.getByTestId("landing-sticky-start-cta");
      expect(cta.textContent).toBe("Start free");
      expect(cta.getAttribute("href")).toBe("/signup");
      fire(footer, true);
      expect(screen.queryByTestId("landing-sticky-start")).toBeNull();
      fire(footer, false);
      fire(hero, true);
      expect(screen.queryByTestId("landing-sticky-start")).toBeNull();
    });

    test("never shows when logged in", () => {
      renderLanding();
      expect(observers.find((o) => o.els.includes(document.getElementById("top")))).toBeUndefined();
      expect(screen.queryByTestId("landing-sticky-start")).toBeNull();
    });
  });
});

// ─── /sell ────────────────────────────────────────────────────────────────────

describe("/sell", () => {
  function renderSell(path) {
    const { publicRouteElements } = require("../../../routes/publicRoutes");
    return render(
      <MemoryRouter initialEntries={[path]}>
        <React.Suspense fallback={<div>loading</div>}>
          <Routes>{publicRouteElements}</Routes>
        </React.Suspense>
      </MemoryRouter>,
    );
  }

  test("renders logged out, with the way it works", async () => {
    mockAuth.isAuthed = false;
    mockAuth.user = null;
    renderSell("/sell");
    expect(await screen.findByTestId("sell-page")).toBeTruthy();
    const how = screen.getByTestId("sell-how").textContent;
    expect(how).toContain("Buyers pay you directly");
    expect(how).toContain("doesn't collect or hold the money");
    expect(how).toContain("no listing fee for now");
    expect(how).toContain("own what you list, or be licensed to sell it");
  });

  test.each([
    ["notes", "Notes"],
    ["mentor_lecture", "Mentor lecture"],
    ["product", "Marketplace product"],
  ])("the type selector sets the mailto subject and body: %s", async (type, label) => {
    renderSell("/sell");
    await screen.findByTestId("sell-page");
    fireEvent.click(within(screen.getByTestId(`sell-type-${type}`)).getByRole("radio"));
    const href = screen.getByTestId("sell-apply").getAttribute("href");
    expect(href.startsWith("mailto:seller@example.com?")).toBe(true);
    const params = new URLSearchParams(href.split("?")[1]);
    expect(params.get("subject")).toBe(`Seller application — ${label}`);
    const body = params.get("body");
    ["Name:", "Phone:", "What I sell:", "Price:", "Sample link:", "My payment link or UPI ID:"].forEach((f) =>
      expect(body).toContain(f));
  });

  test("?type= presets the selector", async () => {
    renderSell("/sell?type=mentor_lecture");
    await screen.findByTestId("sell-page");
    expect(within(screen.getByTestId("sell-type-mentor_lecture")).getByRole("radio").checked).toBe(true);
    const params = new URLSearchParams(screen.getByTestId("sell-apply").getAttribute("href").split("?")[1]);
    expect(params.get("subject")).toBe("Seller application — Mentor lecture");
  });
});

// ─── entry points in the app ──────────────────────────────────────────────────

test("the marketplace ends with a banner to /sell", async () => {
  const Marketplace = require("../../../pages/Marketplace").default;
  render(<MemoryRouter><Marketplace /></MemoryRouter>);
  const link = within(screen.getByTestId("mkt-sell-banner")).getByTestId("mkt-sell-link");
  expect(link.getAttribute("href")).toBe("/sell");
  expect(screen.getByTestId("mkt-sell-banner").textContent).toContain("Have notes or a course? List it here.");
  await act(async () => {});
});

test("the mentors screen offers Become a mentor", async () => {
  const MentorsScreen = require("../../../features/community/MentorsScreen").default;
  render(<MemoryRouter><MentorsScreen /></MemoryRouter>);
  expect(screen.getByTestId("mentors-become-link").getAttribute("href")).toBe("/sell?type=mentor_lecture");
  await act(async () => {});
});
