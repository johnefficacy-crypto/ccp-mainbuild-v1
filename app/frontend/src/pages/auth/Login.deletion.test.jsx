import React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";

const mockAuth = { requestPhoneOtp: jest.fn(), verifyPhoneOtp: jest.fn(), loginWithGoogle: jest.fn() };
jest.mock("../../lib/authContext", () => ({ useAuth: () => mockAuth }));
jest.mock("../../lib/useTurnstileChallenge", () => ({
  useTurnstileChallenge: () => ({
    Turnstile: () => null,
    captchaRequired: false,
    widgetFailed: false,
    waitForCaptchaToken: jest.fn(),
    reset: jest.fn(),
  }),
}));
jest.mock("../../features/onboarding-chat/mergeClaim", () => ({ stashMergeClaim: jest.fn() }));
jest.mock("./AuthLayout", () => ({ __esModule: true, default: ({ children }) => <div>{children}</div> }));
const mockReauth = jest.fn();
jest.mock("../../features/privacy/privacyApi", () => ({
  privacyApi: { openReauthWindow: (...a) => mockReauth(...a) },
}));

const Login = require("./Login").default;

function renderLogin(url = "/login") {
  return render(
    <MemoryRouter initialEntries={[url]}>
      <Login />
    </MemoryRouter>,
  );
}

beforeEach(() => {
  Object.values(mockAuth).forEach((fn) => fn.mockReset());
  mockReauth.mockReset().mockResolvedValue({ ok: true });
});

test("a disabled account asks the server for a sign-in window, then sends the code", async () => {
  mockAuth.requestPhoneOtp.mockRejectedValueOnce(new Error("User is banned")).mockResolvedValueOnce({ ok: true });
  renderLogin();
  fireEvent.change(screen.getByTestId("login-phone"), { target: { value: "+91 90000 00001" } });
  fireEvent.click(screen.getByTestId("login-send-code"));
  expect(await screen.findByTestId("login-otp")).toBeInTheDocument();
  expect(mockReauth).toHaveBeenCalledWith({ phone: "+919000000001" });
  expect(mockAuth.requestPhoneOtp).toHaveBeenCalledTimes(2);
});

test("an account that stays disabled gets a plain explanation", async () => {
  mockAuth.requestPhoneOtp.mockRejectedValue(new Error("User is banned"));
  renderLogin();
  fireEvent.change(screen.getByTestId("login-phone"), { target: { value: "+919000000001" } });
  fireEvent.click(screen.getByTestId("login-send-code"));
  expect(await screen.findByTestId("login-error")).toHaveTextContent("This account is disabled.");
  expect(mockAuth.requestPhoneOtp).toHaveBeenCalledTimes(2);
});

test("an ordinary sign-in never calls the reauth route", async () => {
  mockAuth.requestPhoneOtp.mockResolvedValue({ ok: true });
  renderLogin();
  fireEvent.change(screen.getByTestId("login-phone"), { target: { value: "+919000000001" } });
  fireEvent.click(screen.getByTestId("login-send-code"));
  await screen.findByTestId("login-otp");
  expect(mockReauth).not.toHaveBeenCalled();
});

test("after a delete request the login page says the account is scheduled for deletion", () => {
  renderLogin("/login?account=deletion-scheduled");
  expect(screen.getByTestId("login-deletion-scheduled")).toHaveTextContent("Sign in within 7 days to cancel");
});

test("a disabled Google account can ask for a sign-in window by email", async () => {
  mockAuth.loginWithGoogle.mockResolvedValue({ ok: true });
  renderLogin("/login?error=User%20is%20banned");
  expect(screen.queryByTestId("login-banner-error")).toBeNull();
  fireEvent.change(screen.getByTestId("login-reauth-email"), { target: { value: "me@example.test" } });
  fireEvent.click(screen.getByTestId("login-reauth-submit"));
  await waitFor(() => expect(mockAuth.loginWithGoogle).toHaveBeenCalled());
  expect(mockReauth).toHaveBeenCalledWith({ email: "me@example.test" });
});
