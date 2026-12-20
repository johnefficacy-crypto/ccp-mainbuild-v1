import React from "react";
import { render, screen, fireEvent, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";

const mockEnv = { subs: true, email: "help@example.test", whatsapp: "+919876543210" };
jest.mock("../../../shared/config/env", () => ({
  get SUBSCRIPTIONS_ENABLED() { return mockEnv.subs; },
  get LEGAL_EMAIL() { return mockEnv.email; },
  get SUPPORT_WHATSAPP() { return mockEnv.whatsapp; },
  APP_VERSION: "abc1234",
  LEGAL_NAME: "",
  LEGAL_CITY: "",
}));
const mockPlans = { plans: [], status: "live" };
const mockUseProPlans = jest.fn();
jest.mock("../../../shared/billing/useProPlans", () => ({
  __esModule: true,
  default: (...a) => mockUseProPlans(...a),
}));

const HelpPage = require("../HelpPage").default;
const PublicHelpPage = require("../PublicHelpPage").default;
const HelpLink = require("../HelpLink").default;
const { FAQ_GROUPS } = require("../faqContent");
const { filterFaq, visibleGroups, answerParagraphs } = require("../useFaqSearch");
const { supportMailto, supportSubject, supportBody, whatsappUrl, safeFrom } = require("../supportLinks");
const { parseSupportWhatsapp } = require("../../../shared/config/whatsapp");

function renderHelp({ entry = "/app/help", signedIn = true } = {}) {
  return render(
    <MemoryRouter initialEntries={[entry]}>
      <Routes>
        <Route path="/app/help" element={<HelpPage signedIn={signedIn} />} />
        <Route path="/help" element={<PublicHelpPage />} />
      </Routes>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  mockEnv.subs = true;
  mockEnv.email = "help@example.test";
  mockEnv.whatsapp = "+919876543210";
  mockPlans.plans = [
    { code: "pro_monthly", price: "₹250", term: "30 days" },
    { code: "pro_annual", price: "₹3,000", term: "365 days" },
  ];
  mockUseProPlans.mockReset().mockImplementation(() => mockPlans);
});

describe("FAQ", () => {
  test("every locked topic has a group", () => {
    expect(FAQ_GROUPS.map((g) => g.id)).toEqual([
      "otp", "login", "eligibility", "alerts", "study-plan", "mocks", "pro", "ai", "community", "your-data",
    ]);
    const ids = FAQ_GROUPS.flatMap((g) => g.items.map((i) => i.id));
    expect(new Set(ids).size).toBe(ids.length);
  });

  test("items are buttons with aria-expanded, and the keyboard opens them", () => {
    renderHelp();
    const button = screen.getByTestId("faq-question-otp-wait");
    expect(button.tagName).toBe("BUTTON");
    expect(button).toHaveAttribute("type", "button");
    expect(button).toHaveAttribute("aria-expanded", "false");
    expect(screen.queryByTestId("faq-answer-otp-wait")).toBeNull();

    button.focus();
    expect(button).toHaveFocus();
    // A native button: Enter and Space arrive as a click.
    fireEvent.click(button);
    expect(button).toHaveAttribute("aria-expanded", "true");
    const panel = screen.getByTestId("faq-answer-otp-wait");
    expect(button).toHaveAttribute("aria-controls", panel.id);
    expect(panel).toHaveAttribute("aria-labelledby", button.id);
    expect(panel).toHaveTextContent("Wait a full 60 seconds");

    fireEvent.click(button);
    expect(button).toHaveAttribute("aria-expanded", "false");
  });

  test("search filters by words in the question", () => {
    renderHelp();
    fireEvent.change(screen.getByTestId("help-search"), { target: { value: "sign out" } });
    expect(screen.getByTestId("faq-question-login-signout")).toBeInTheDocument();
    expect(screen.queryByTestId("faq-question-otp-wait")).toBeNull();
    expect(screen.queryByTestId("faq-group-eligibility")).toBeNull();
  });

  test("search filters by words in the answer", () => {
    renderHelp();
    fireEvent.change(screen.getByTestId("help-search"), { target: { value: "airplane" } });
    expect(screen.getByTestId("faq-question-otp-wait")).toBeInTheDocument();
    expect(screen.getAllByRole("button", { expanded: false })).toHaveLength(1);
    expect(screen.getByTestId("help-search-count")).toHaveTextContent("1 question found");
  });

  test("a search with no match says so and points to contact", () => {
    renderHelp();
    fireEvent.change(screen.getByTestId("help-search"), { target: { value: "zzzz" } });
    expect(screen.getByTestId("help-no-results")).toHaveTextContent("write to us below");
  });

  test("every typed word must match", () => {
    const groups = visibleGroups(FAQ_GROUPS, { subscriptions: true, signedIn: true });
    const hit = filterFaq(groups, "DND code", {});
    expect(hit.flatMap((g) => g.items.map((i) => i.id))).toContain("otp-dnd");
    expect(filterFaq(groups, "DND refund", {})).toEqual([]);
  });

  test("#otp opens the OTP group", () => {
    renderHelp({ entry: "/app/help#otp" });
    expect(screen.getByTestId("faq-question-otp-wait")).toHaveAttribute("aria-expanded", "true");
  });
});

describe("Pro answers", () => {
  test("hidden with subscriptions off, and no price is fetched", () => {
    mockEnv.subs = false;
    renderHelp();
    expect(screen.queryByTestId("faq-group-pro")).toBeNull();
    expect(screen.queryByTestId("faq-question-mocks-free-limit")).toBeNull();
    expect(screen.getByTestId("faq-group-mocks")).toBeInTheDocument();
    expect(mockUseProPlans).toHaveBeenCalledWith(false);
  });

  test("prices come from the live plans", () => {
    renderHelp();
    expect(mockUseProPlans).toHaveBeenCalledWith(true);
    fireEvent.click(screen.getByTestId("faq-question-pro-price"));
    expect(screen.getByTestId("faq-answer-pro-price")).toHaveTextContent("₹250 for 30 days, or ₹3,000 for 365 days");
  });

  test("a changed price shows the new number; no price is written in the content", () => {
    mockPlans.plans = [{ code: "pro_monthly", price: "₹199", term: "30 days" }];
    renderHelp();
    fireEvent.click(screen.getByTestId("faq-question-pro-price"));
    expect(screen.getByTestId("faq-answer-pro-price")).toHaveTextContent("₹199 for 30 days");
    const all = FAQ_GROUPS.flatMap((g) => g.items).map((i) => `${i.q} ${answerParagraphs(i, { prices: [] }).join(" ")}`).join(" ");
    expect(all).not.toMatch(/₹|Rs\.?\s?\d/);
  });

  test("when prices can't be read the answer says so instead of naming one", () => {
    mockPlans.plans = [];
    renderHelp();
    fireEvent.click(screen.getByTestId("faq-question-pro-price"));
    expect(screen.getByTestId("faq-answer-pro-price")).toHaveTextContent("couldn't load them");
  });
});

describe("contact", () => {
  test("the mailto has the subject for the chosen topic and a body with version and page", () => {
    render(
      <MemoryRouter initialEntries={[{ pathname: "/app/help", state: { from: "/app/pricing" } }]}>
        <HelpPage />
      </MemoryRouter>,
    );
    fireEvent.change(screen.getByTestId("help-topic"), { target: { value: "Payment or Pro" } });
    const href = screen.getByTestId("help-email").getAttribute("href");
    expect(href.startsWith("mailto:help@example.test?subject=")).toBe(true);
    const params = new URLSearchParams(href.split("?")[1]);
    expect(params.get("subject")).toBe("Career Copilot help — Payment or Pro");
    expect(params.get("body")).toContain("App version: abc1234");
    expect(params.get("body")).toContain("Page: /app/pricing");
    expect(screen.getByTestId("help-reply-line")).toHaveTextContent("We reply within 1–2 working days.");
  });

  test("the body carries nothing about the learner", () => {
    expect(supportBody({ version: "v1", from: "/app/today" })).toBe(
      "Tell us what happened:\n\n\n---\nApp version: v1\nPage: /app/today",
    );
    expect(supportSubject()).toBe("Career Copilot help — Something else");
    expect(safeFrom("/app/study/mocks")).toBe("/app/study/mocks");
    expect(safeFrom("/app/profile?email=a@b.c")).toBeNull();
    expect(safeFrom("https://evil.example")).toBeNull();
    expect(supportMailto({ email: "", topic: "x" })).toBeNull();
  });

  test("WhatsApp shows only when a number is set", () => {
    const { unmount } = renderHelp();
    expect(screen.getByTestId("help-whatsapp")).toHaveAttribute("href", "https://wa.me/919876543210");
    unmount();
    mockEnv.whatsapp = "";
    renderHelp();
    expect(screen.queryByTestId("help-whatsapp")).toBeNull();
    expect(whatsappUrl("")).toBeNull();
  });

  test("an invalid number is treated as unset", () => {
    expect(parseSupportWhatsapp("+91 98765-43210")).toBe("+919876543210");
    for (const bad of ["", undefined, "9876543210", "+0123456789", "+91abc", "+1234", "whatsapp", "+1234567890123456"]) {
      expect(parseSupportWhatsapp(bad)).toBe("");
    }
  });

  test("with no support email the page links to the contact page instead", () => {
    mockEnv.email = "";
    renderHelp();
    expect(screen.queryByTestId("help-email")).toBeNull();
    expect(screen.getByTestId("help-contact-page")).toHaveAttribute("href", "/contact");
  });
});

describe("public /help", () => {
  test("renders logged out, with the same questions and no account-only links", () => {
    renderHelp({ entry: "/help" });
    expect(screen.getByTestId("public-help")).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Help & support");
    expect(screen.getByTestId("public-help-login")).toHaveAttribute("href", "/login");

    fireEvent.click(screen.getByTestId("faq-question-eligibility-fields"));
    expect(within(screen.getByTestId("faq-answer-eligibility-fields")).queryByRole("link")).toBeNull();
    fireEvent.click(screen.getByTestId("faq-question-login-how"));
    expect(within(screen.getByTestId("faq-answer-login-how")).getByRole("link")).toHaveAttribute("href", "/login");
    expect(screen.getByTestId("help-email")).toBeInTheDocument();
  });

  test("signed in, the same answer links into the app", () => {
    renderHelp();
    fireEvent.click(screen.getByTestId("faq-question-eligibility-fields"));
    expect(within(screen.getByTestId("faq-answer-eligibility-fields")).getByRole("link")).toHaveAttribute("href", "/app/profile");
  });

  test("Your data points at the in-app buttons", () => {
    renderHelp();
    fireEvent.click(screen.getByTestId("faq-question-data-delete"));
    const answer = screen.getByTestId("faq-answer-data-delete");
    expect(answer).toHaveTextContent("Delete my account");
    expect(within(answer).getByRole("link")).toHaveAttribute("href", "/app/profile?field=your_data");
  });
});

describe("HelpLink", () => {
  test("goes to the in-app or public page and carries the page it was on", () => {
    render(
      <MemoryRouter initialEntries={["/app/pricing"]}>
        <HelpLink testId="a">Help</HelpLink>
        <HelpLink testId="b" publicPage hash="otp">Help</HelpLink>
      </MemoryRouter>,
    );
    expect(screen.getByTestId("a")).toHaveAttribute("href", "/app/help");
    expect(screen.getByTestId("b")).toHaveAttribute("href", "/help#otp");
  });
});
