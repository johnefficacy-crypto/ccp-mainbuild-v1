/**
 * LEGAL-1 — the four public legal pages, their routes, and the links to them.
 */
import React, { Suspense } from "react";
import { MemoryRouter, Routes } from "react-router-dom";
import { cleanup, render, screen, within } from "@testing-library/react";

const mockEnv = { name: "", email: "", city: "" };
jest.mock("../../shared/config/env", () => ({
  __esModule: true,
  BACKEND_URL: "http://backend.test",
  API_TIMEOUT_MS: 15000,
  ENABLE_DEMO_DATA: false,
  TURNSTILE_SITE_KEY: "",
  CAPTCHA_REQUIRED_FOR_ANON: false,
  PAYMENTS_ENABLED: false,
  get LEGAL_NAME() { return mockEnv.name; },
  get LEGAL_EMAIL() { return mockEnv.email; },
  get LEGAL_CITY() { return mockEnv.city; },
}));
jest.mock("../../lib/api", () => ({
  api: { get: jest.fn(() => Promise.resolve({})), post: jest.fn() },
  getApiErrorMessage: (e) => (e && e.message) || "error",
}));
jest.mock("../../lib/authContext", () => ({
  useAuth: () => ({ user: null, isAuthed: false, hasBackendSession: false, logout: jest.fn() }),
}));
jest.mock("../../lib/ProtectedRoute", () => ({
  GuestOnly: ({ children }) => children,
  ProtectedRoute: ({ children }) => children,
}));

const PrivacyPolicy = require("../../pages/legal/PrivacyPolicy").default;
const TermsOfService = require("../../pages/legal/TermsOfService").default;
const RefundPolicy = require("../../pages/legal/RefundPolicy").default;
const Contact = require("../../pages/legal/Contact").default;
const { PROCESSORS, TO_BE_PUBLISHED, LEGAL_VERSION } = require("./legalContent");

// LEGAL-1 preflight P2: the processors that actually receive learner data.
// Changing this list means changing the code that sends data to a processor.
const EXPECTED_PROCESSORS = [
  "supabase",
  "render",
  "vercel",
  "razorpay",
  "resend",
  "cloudflare",
  "google",
  "fontshare",
  "anthropic",
  "sentry", // OBS-1 error monitoring
];

const PAGES = [
  ["privacy", PrivacyPolicy, "legal-privacy"],
  ["terms", TermsOfService, "legal-terms"],
  ["refund", RefundPolicy, "legal-refund"],
  ["contact", Contact, "legal-contact"],
];

function renderPage(Page) {
  return render(
    <MemoryRouter>
      <Page />
    </MemoryRouter>,
  );
}

afterEach(() => {
  mockEnv.name = "";
  mockEnv.email = "";
  mockEnv.city = "";
});

describe.each(PAGES)("%s page", (_key, Page, testId) => {
  test("renders with LEGAL_VERSION and a last-updated line", () => {
    renderPage(Page);
    expect(screen.getByTestId(testId)).toBeTruthy();
    expect(screen.getByTestId("legal-last-updated").textContent).toContain(LEGAL_VERSION);
    expect(screen.getByRole("heading", { level: 1 })).toBeTruthy();
  });

  test("env unset → literal [to be published], no mailto, no crash", () => {
    renderPage(Page);
    const html = document.body.textContent;
    expect(html).not.toMatch(/undefined|null/);
    const emails = screen.queryAllByTestId("legal-email");
    emails.forEach((el) => {
      expect(el.textContent).toBe(TO_BE_PUBLISHED);
      expect(el.tagName).not.toBe("A");
    });
  });
});

test("env set → seller name, email and city appear on every page that names them", () => {
  mockEnv.name = "Asha Rao";
  mockEnv.email = "help@example.test";
  mockEnv.city = "Pune";
  PAGES.forEach(([, Page]) => {
    const { unmount } = renderPage(Page);
    const text = document.body.textContent;
    expect(text).not.toContain(TO_BE_PUBLISHED);
    screen.queryAllByTestId("legal-email").forEach((el) => {
      expect(el.getAttribute("href")).toBe("mailto:help@example.test");
    });
    unmount();
  });
  renderPage(Contact);
  const details = screen.getByTestId("contact-details");
  expect(details.textContent).toContain("Asha Rao");
  expect(details.textContent).toContain("help@example.test");
  expect(details.textContent).toContain("Pune");
  expect(screen.getByTestId("legal-contact").textContent).toContain(
    "Grievance Officer under the IT Rules, 2021 and DPDP Act, 2023",
  );
});

test("env unset → contact page shows [to be published] for name, email and city", () => {
  renderPage(Contact);
  const details = screen.getByTestId("contact-details").textContent;
  expect(details.split(TO_BE_PUBLISHED).length - 1).toBeGreaterThanOrEqual(3);
});

test("terms name the courts at the env city", () => {
  mockEnv.city = "Pune";
  renderPage(TermsOfService);
  expect(screen.getByTestId("legal-city-courts").textContent).toContain("Pune");
  expect(screen.getByTestId("terms-pro-prices").textContent).toMatch(/₹299[\s\S]*₹3,000/);
  expect(screen.getByTestId("legal-terms").textContent).toMatch(
    /no GST is charged as the seller is not registered under GST/i,
  );
});

test("Privacy and Terms show 21 December 2026 as last updated; Privacy says what changed", () => {
  renderPage(PrivacyPolicy);
  expect(screen.getByTestId("legal-last-updated").textContent).toMatch(/Last updated: 21 December 2026 · Version 2026-12-21/);
  expect(screen.getByTestId("privacy-what-changed").textContent).toBe(
    "What changed: 21 Dec 2026: added Sentry (error monitoring) as a processor; you can now download your data and delete your account from Profile → Your data.",
  );
  cleanup();
  renderPage(TermsOfService);
  expect(screen.getByTestId("legal-last-updated").textContent).toMatch(/Last updated: 21 December 2026 · Version 2026-12-21/);
  expect(screen.queryByTestId("privacy-what-changed")).toBeNull();
});

test("privacy page names exactly the P2 processors", () => {
  expect(PROCESSORS.map((p) => p.key)).toEqual(EXPECTED_PROCESSORS);
  renderPage(PrivacyPolicy);
  const list = screen.getByTestId("privacy-processors");
  const items = within(list).getAllByRole("listitem");
  expect(items.map((li) => li.getAttribute("data-testid"))).toEqual(
    EXPECTED_PROCESSORS.map((k) => `processor-${k}`),
  );
});

test("privacy page lists Sentry as the error-monitoring processor (OBS-1)", () => {
  renderPage(PrivacyPolicy);
  expect(screen.getByTestId("processor-sentry").textContent).toMatch(
    /Sentry — Error monitoring; receives technical error data and your account id/,
  );
});

test("refund page states the 7-day / fewer-than-2-mocks rule", () => {
  renderPage(RefundPolicy);
  const rule = screen.getByTestId("refund-rule").textContent;
  expect(rule).toMatch(/7 days/);
  expect(rule).toMatch(/fewer than 2 mocks/);
});

describe("public routes", () => {
  const { publicRouteElements } = require("../../routes/publicRoutes");
  test.each([
    ["/privacy", "legal-privacy"],
    ["/terms", "legal-terms"],
    ["/refund-policy", "legal-refund"],
    ["/contact", "legal-contact"],
  ])("%s renders logged out", async (path, testId) => {
    render(
      <MemoryRouter initialEntries={[path]}>
        <Suspense fallback={<div>loading</div>}>
          <Routes>{publicRouteElements}</Routes>
        </Suspense>
      </MemoryRouter>,
    );
    expect(await screen.findByTestId(testId)).toBeTruthy();
  });
});

test("landing footer: Privacy/Terms/Refund/Contact are links, not dead buttons", () => {
  const Landing = require("../../landingapp").default;
  render(
    <MemoryRouter>
      <Landing />
    </MemoryRouter>,
  );
  const footer = document.querySelector("footer");
  [
    ["footer-privacy", "/privacy"],
    ["footer-terms", "/terms"],
    ["footer-refund", "/refund-policy"],
    ["footer-contact", "/contact"],
  ].forEach(([id, href]) => {
    const link = within(footer).getByTestId(id);
    expect(link.tagName).toBe("A");
    expect(link.getAttribute("href")).toBe(href);
  });
  const deadButtons = within(footer)
    .queryAllByRole("button")
    .filter((b) => /^(Privacy|Terms|Contact|Status)$/.test(b.textContent.trim()));
  expect(deadButtons).toEqual([]);
});

test("learner sidebar carries the legal link row", () => {
  const AppSidebar = require("../../shared/layouts/AppSidebar").default;
  render(
    <MemoryRouter>
      <AppSidebar brandTitle="Career Copilot" brandSubtitle="Aspirant OS" sections={[]} />
    </MemoryRouter>,
  );
  const row = screen.getByTestId("sidebar-legal-row");
  expect(within(row).getAllByRole("link").map((a) => a.getAttribute("href"))).toEqual([
    "/privacy",
    "/terms",
    "/refund-policy",
    "/contact",
  ]);
});
