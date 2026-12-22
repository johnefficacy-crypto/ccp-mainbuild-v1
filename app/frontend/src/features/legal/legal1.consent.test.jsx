/**
 * LEGAL-1 — consent at account creation and the post-login consent sheet.
 */
import React from "react";
import { MemoryRouter, Route, Routes, useNavigate } from "react-router-dom";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";

const mockAuth = {
  user: null,
  hasBackendSession: false,
  requestPhoneOtp: jest.fn(),
  verifyPhoneOtp: jest.fn(),
  loginWithGoogle: jest.fn(),
  linkGoogleIdentity: jest.fn(),
  logout: jest.fn(),
  refreshUser: jest.fn(),
};
jest.mock("../../lib/authContext", () => ({ useAuth: () => mockAuth }));
jest.mock("../../lib/api", () => ({
  api: { get: jest.fn(), post: jest.fn() },
  getApiErrorMessage: (e) => (e && e.message) || "error",
  getApiErrorDetail: (e) => e?.detail ?? e?.data?.detail ?? e?.message,
}));
jest.mock("../../components/TurnstileWidget", () => () => null);

const { api } = require("../../lib/api");
const { LEGAL_VERSION } = require("./version");
const { peekPendingConsent, stashPendingConsent } = require("./consent");
const ConsentGate = require("./ConsentGate").default;
const { isConsentSheetBlockedOn, needsConsent } = require("./ConsentGate");
const Signup = require("../../pages/auth/Signup").default;
const Login = require("../../pages/auth/Login").default;
const GoogleLinkBanner = require("../onboarding-chat/GoogleLinkBanner").default;

const CONSENT_TEXT =
  "I agree to the Terms and Privacy Policy, and I am 18 or older or have my parent’s or guardian’s consent.";

beforeEach(() => {
  window.sessionStorage.clear();
  Object.assign(mockAuth, { user: null, hasBackendSession: false });
  [
    mockAuth.requestPhoneOtp,
    mockAuth.verifyPhoneOtp,
    mockAuth.loginWithGoogle,
    mockAuth.linkGoogleIdentity,
    mockAuth.refreshUser,
    api.post,
  ].forEach((fn) => fn.mockReset());
  api.post.mockResolvedValue({ consent: { available: true, version: LEGAL_VERSION } });
  mockAuth.refreshUser.mockResolvedValue(null);
});

function at(path, element) {
  return render(<MemoryRouter initialEntries={[path]}>{element}</MemoryRouter>);
}

describe("Signup", () => {
  test("one required checkbox with the exact text; legal links open in a new tab", () => {
    at("/signup", <Signup />);
    const box = screen.getByTestId("signup-consent");
    expect(box.checked).toBe(false);
    expect(box.closest("div").textContent.replace(/\s+/g, " ").trim()).toBe(CONSENT_TEXT);
    const terms = screen.getByRole("link", { name: "Terms" });
    const privacy = screen.getByRole("link", { name: "Privacy Policy" });
    expect(terms.getAttribute("href")).toBe("/terms");
    expect(privacy.getAttribute("href")).toBe("/privacy");
    [terms, privacy].forEach((a) => expect(a.getAttribute("target")).toBe("_blank"));
  });

  test("send-code and Google are disabled until the box is ticked", () => {
    at("/signup", <Signup />);
    expect(screen.getByTestId("signup-send-code").disabled).toBe(true);
    expect(screen.getByTestId("signup-google").disabled).toBe(true);
    fireEvent.click(screen.getByTestId("signup-google"));
    expect(mockAuth.loginWithGoogle).not.toHaveBeenCalled();

    fireEvent.click(screen.getByTestId("signup-consent"));
    expect(screen.getByTestId("signup-send-code").disabled).toBe(false);
    expect(screen.getByTestId("signup-google").disabled).toBe(false);
  });

  test("submitting the form without the tick sends no code", async () => {
    at("/signup", <Signup />);
    fireEvent.change(screen.getByTestId("signup-name"), { target: { value: "Asha" } });
    fireEvent.change(screen.getByTestId("signup-phone"), { target: { value: "+919999900001" } });
    await act(async () => {
      fireEvent.submit(screen.getByTestId("signup-send-code").closest("form"));
    });
    expect(mockAuth.requestPhoneOtp).not.toHaveBeenCalled();
  });

  test("phone sign-up records consent with LEGAL_VERSION right after the account is created", async () => {
    mockAuth.requestPhoneOtp.mockResolvedValue({ ok: true });
    mockAuth.verifyPhoneOtp.mockResolvedValue({ id: "u1" });
    at("/signup", <Signup />);
    fireEvent.click(screen.getByTestId("signup-consent"));
    fireEvent.change(screen.getByTestId("signup-name"), { target: { value: "Asha" } });
    fireEvent.change(screen.getByTestId("signup-phone"), { target: { value: "+919999900001" } });
    await act(async () => fireEvent.click(screen.getByTestId("signup-send-code")));
    // Nothing is written before the account exists.
    expect(api.post).not.toHaveBeenCalled();
    fireEvent.change(await screen.findByTestId("signup-otp"), { target: { value: "123456" } });
    await act(async () => fireEvent.click(screen.getByTestId("signup-verify")));
    await waitFor(() =>
      expect(api.post).toHaveBeenCalledWith("/api/profile/consent", { version: LEGAL_VERSION }),
    );
    expect(mockAuth.verifyPhoneOtp.mock.invocationCallOrder[0]).toBeLessThan(
      api.post.mock.invocationCallOrder[0],
    );
    expect(mockAuth.refreshUser).toHaveBeenCalled();
    expect(peekPendingConsent()).toBeNull();
  });

  test("Google sign-up stashes the tick for after the OAuth redirect", async () => {
    mockAuth.loginWithGoogle.mockResolvedValue({ ok: true });
    at("/signup", <Signup />);
    fireEvent.click(screen.getByTestId("signup-consent"));
    await act(async () => fireEvent.click(screen.getByTestId("signup-google")));
    expect(mockAuth.loginWithGoogle).toHaveBeenCalled();
    expect(peekPendingConsent()?.version).toBe(LEGAL_VERSION);
  });
});

describe("Login", () => {
  test("shows the one-line notice and no checkbox", () => {
    at("/login", <Login />);
    const notice = screen.getByTestId("login-legal-notice");
    expect(notice.textContent).toBe("By continuing you agree to the Terms and Privacy Policy.");
    expect(screen.queryByRole("checkbox")).toBeNull();
    expect(screen.getByTestId("login-google").disabled).toBe(false);
  });
});

describe("guest → permanent conversion (GoogleLinkBanner)", () => {
  test("link button is disabled until ticked; ticking stashes consent before linking", async () => {
    mockAuth.user = { id: "anon", is_anonymous: true };
    mockAuth.linkGoogleIdentity.mockResolvedValue({ ok: true });
    at("/app/onboarding/chat", <GoogleLinkBanner />);
    const btn = screen.getByTestId("google-link-button");
    expect(btn.disabled).toBe(true);
    fireEvent.click(btn);
    expect(mockAuth.linkGoogleIdentity).not.toHaveBeenCalled();

    fireEvent.click(screen.getByTestId("google-link-consent"));
    await act(async () => fireEvent.click(screen.getByTestId("google-link-button")));
    expect(mockAuth.linkGoogleIdentity).toHaveBeenCalledTimes(1);
    expect(peekPendingConsent()?.version).toBe(LEGAL_VERSION);
  });
});

describe("ConsentGate", () => {
  const NULL_CONSENT = { available: true, version: null, consented_at: null };

  test("needsConsent: permanent signed-in users with missing or older consent only", () => {
    const u = (consent, extra = {}) => ({ id: "u", is_anonymous: false, consent, ...extra });
    expect(needsConsent(u(NULL_CONSENT), true)).toBe(true);
    expect(needsConsent(u({ available: true, version: "2026-01-01" }), true)).toBe(true);
    expect(needsConsent(u({ available: true, version: LEGAL_VERSION }), true)).toBe(false);
    expect(needsConsent(u({ available: false, version: null }), true)).toBe(false); // migration not applied
    expect(needsConsent(u(null), true)).toBe(false);
    expect(needsConsent(u(NULL_CONSENT, { is_anonymous: true }), true)).toBe(false);
    expect(needsConsent(u(NULL_CONSENT), false)).toBe(false);
  });

  test("needsConsent compares against the server's current_version, else the frontend constant", () => {
    const u = (consent) => ({ id: "u", is_anonymous: false, consent: { available: true, ...consent } });
    // Server moved on to a newer version: the learner is asked again.
    expect(needsConsent(u({ version: LEGAL_VERSION, current_version: "2099-01-01" }), true)).toBe(true);
    // Server still on an older version than this bundle: its version is current.
    expect(needsConsent(u({ version: "2026-01-01", current_version: "2026-01-01" }), true)).toBe(false);
    // No current_version from the API: fall back to the frontend LEGAL_VERSION.
    expect(needsConsent(u({ version: "2026-01-01" }), true)).toBe(true);
    expect(needsConsent(u({ version: LEGAL_VERSION }), true)).toBe(false);
  });

  test("never on an attempt in progress, legal pages or auth screens", () => {
    [
      "/app/study/mocks/attempts/a1",
      "/app/study/current-affairs/attempts/c1",
      "/app/study/calculation-gym/sessions/s1",
      "/app/study/practice/english/e1",
      "/app/study/focus",
      "/privacy",
      "/terms",
      "/refund-policy",
      "/contact",
      "/login",
      "/signup",
      "/auth/callback",
    ].forEach((p) => expect(isConsentSheetBlockedOn(p)).toBe(true));
    ["/app", "/app/today", "/app/study/mocks/attempts/a1/result", "/app/study/mocks/attempts/a1/review"].forEach(
      (p) => expect(isConsentSheetBlockedOn(p)).toBe(false),
    );
  });

  function Nav() {
    const navigate = useNavigate();
    return (
      <button type="button" data-testid="go-today" onClick={() => navigate("/app/today")}>
        go
      </button>
    );
  }

  function renderGate(path) {
    return render(
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="*" element={<Nav />} />
        </Routes>
        <ConsentGate />
      </MemoryRouter>,
    );
  }

  test("null-consent user sees the sheet once; accepting records LEGAL_VERSION", async () => {
    mockAuth.user = { id: "u1", is_anonymous: false, consent: NULL_CONSENT };
    mockAuth.hasBackendSession = true;
    mockAuth.refreshUser.mockImplementation(async () => {
      mockAuth.user = { ...mockAuth.user, consent: { available: true, version: LEGAL_VERSION } };
      return mockAuth.user;
    });
    const view = renderGate("/app/today");
    const sheet = await screen.findByTestId("consent-sheet");
    expect(sheet.getAttribute("role")).toBe("dialog");
    // Non-dismissable: no close control, accept disabled until ticked.
    expect(screen.queryByRole("button", { name: /close|dismiss|later/i })).toBeNull();
    expect(screen.getByTestId("consent-sheet-accept").disabled).toBe(true);
    fireEvent.click(screen.getByTestId("consent-sheet-check"));
    await act(async () => fireEvent.click(screen.getByTestId("consent-sheet-accept")));
    expect(api.post).toHaveBeenCalledTimes(1);
    expect(api.post).toHaveBeenCalledWith("/api/profile/consent", { version: LEGAL_VERSION });
    view.rerender(
      <MemoryRouter initialEntries={["/app/today"]}>
        <ConsentGate />
      </MemoryRouter>,
    );
    expect(screen.queryByTestId("consent-sheet")).toBeNull();
  });

  test("a learner who consented to 2026-12-19 sees the sheet once after the 2026-12-21 bump", async () => {
    expect(LEGAL_VERSION).toBe("2026-12-21");
    mockAuth.user = {
      id: "u1",
      is_anonymous: false,
      consent: { available: true, version: "2026-12-19", consented_at: "2026-12-19T10:00:00Z", current_version: "2026-12-21" },
    };
    mockAuth.hasBackendSession = true;
    mockAuth.refreshUser.mockImplementation(async () => {
      mockAuth.user = {
        ...mockAuth.user,
        consent: { available: true, version: LEGAL_VERSION, current_version: "2026-12-21" },
      };
      return mockAuth.user;
    });
    const view = renderGate("/app/today");
    await screen.findByTestId("consent-sheet");
    fireEvent.click(screen.getByTestId("consent-sheet-check"));
    await act(async () => fireEvent.click(screen.getByTestId("consent-sheet-accept")));
    expect(api.post).toHaveBeenCalledTimes(1);
    expect(api.post).toHaveBeenCalledWith("/api/profile/consent", { version: "2026-12-21" });
    view.rerender(
      <MemoryRouter initialEntries={["/app/today"]}>
        <ConsentGate />
      </MemoryRouter>,
    );
    expect(screen.queryByTestId("consent-sheet")).toBeNull();
  });

  test("a failed save keeps the sheet up with an error", async () => {
    mockAuth.user = { id: "u1", is_anonymous: false, consent: NULL_CONSENT };
    mockAuth.hasBackendSession = true;
    api.post.mockRejectedValue(new Error("offline"));
    renderGate("/app/today");
    fireEvent.click(await screen.findByTestId("consent-sheet-check"));
    await act(async () => fireEvent.click(screen.getByTestId("consent-sheet-accept")));
    expect(screen.getByTestId("consent-sheet")).toBeTruthy();
    expect(screen.getByTestId("consent-sheet-error")).toBeTruthy();
  });

  test("a version mismatch from the server asks for a reload", async () => {
    mockAuth.user = { id: "u1", is_anonymous: false, consent: { ...NULL_CONSENT, current_version: "2099-01-01" } };
    mockAuth.hasBackendSession = true;
    api.post.mockRejectedValue({ detail: { code: "consent_version_mismatch", current: "2099-01-01" } });
    renderGate("/app/today");
    fireEvent.click(await screen.findByTestId("consent-sheet-check"));
    await act(async () => fireEvent.click(screen.getByTestId("consent-sheet-accept")));
    expect(api.post).toHaveBeenCalledWith("/api/profile/consent", { version: LEGAL_VERSION });
    expect(screen.getByTestId("consent-sheet-error").textContent).toMatch(/reload the page/);
  });

  test("never appears inside an active mock attempt; shows on the next navigation", async () => {
    mockAuth.user = { id: "u1", is_anonymous: false, consent: NULL_CONSENT };
    mockAuth.hasBackendSession = true;
    renderGate("/app/study/mocks/attempts/a1");
    await act(async () => {});
    expect(screen.queryByTestId("consent-sheet")).toBeNull();
    fireEvent.click(screen.getByTestId("go-today"));
    expect(await screen.findByTestId("consent-sheet")).toBeTruthy();
  });

  test("a tick stashed before an OAuth redirect is recorded silently, no sheet", async () => {
    stashPendingConsent();
    mockAuth.user = { id: "u1", is_anonymous: false, consent: NULL_CONSENT };
    mockAuth.hasBackendSession = true;
    renderGate("/app");
    await waitFor(() =>
      expect(api.post).toHaveBeenCalledWith("/api/profile/consent", { version: LEGAL_VERSION }),
    );
    expect(mockAuth.refreshUser).toHaveBeenCalled();
    expect(screen.queryByTestId("consent-sheet")).toBeNull();
  });

  test("no sheet for guests, current consent, or before the migration is applied", async () => {
    for (const user of [
      { id: "g", is_anonymous: true, consent: NULL_CONSENT },
      { id: "u", is_anonymous: false, consent: { available: true, version: LEGAL_VERSION } },
      { id: "u", is_anonymous: false, consent: { available: false, version: null } },
    ]) {
      mockAuth.user = user;
      mockAuth.hasBackendSession = true;
      const { unmount } = renderGate("/app");
      await act(async () => {});
      expect(screen.queryByTestId("consent-sheet")).toBeNull();
      unmount();
    }
    expect(api.post).not.toHaveBeenCalled();
  });
});
