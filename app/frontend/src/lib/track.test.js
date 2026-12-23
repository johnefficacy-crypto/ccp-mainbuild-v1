/**
 * ANALYTICS-1: track() posts to our own backend and never throws or rejects.
 */
const mockGetSession = jest.fn();
jest.mock("./supabase", () => ({
  supabase: { auth: { getSession: (...args) => mockGetSession(...args) } },
}));
jest.mock("../shared/config/env", () => ({ __esModule: true, BACKEND_URL: "http://backend.test" }));

const { eventSlug, otpFailureReason, track } = require("./track");

const fetchMock = jest.fn();
const realFetch = global.fetch;
const flush = async () => {
  for (let i = 0; i < 10; i += 1) await Promise.resolve();
};

beforeAll(() => {
  global.fetch = fetchMock;
});
afterAll(() => {
  global.fetch = realFetch;
});
beforeEach(() => {
  fetchMock.mockReset();
  fetchMock.mockResolvedValue({ ok: true, status: 204 });
  mockGetSession.mockReset();
  mockGetSession.mockResolvedValue({ data: { session: null } });
});

test("posts the event to our own backend, signed out, with no credentials or cookies", async () => {
  expect(track("signup_started", { method: "phone" })).toBeUndefined();
  await flush();
  expect(fetchMock).toHaveBeenCalledTimes(1);
  const [url, init] = fetchMock.mock.calls[0];
  expect(url).toBe("http://backend.test/api/events");
  expect(init.method).toBe("POST");
  expect(JSON.parse(init.body)).toEqual({ event: "signup_started", props: { method: "phone" } });
  expect(init.headers.Authorization).toBeUndefined();
  expect(init.credentials).toBeUndefined();
  expect(init.keepalive).toBe(true);
});

test("sends the session token when signed in, and no props key when there are none", async () => {
  mockGetSession.mockResolvedValue({ data: { session: { access_token: "tok" } } });
  track("otp_verified");
  await flush();
  const [, init] = fetchMock.mock.calls[0];
  expect(init.headers.Authorization).toBe("Bearer tok");
  expect(JSON.parse(init.body)).toEqual({ event: "otp_verified" });
});

test("a network error is swallowed: no throw, no unhandled rejection", async () => {
  const unhandled = jest.fn();
  process.on("unhandledRejection", unhandled);
  fetchMock.mockRejectedValue(new TypeError("Failed to fetch"));
  expect(() => track("landing_cta_clicked", { cta: "nav_start" })).not.toThrow();
  await flush();
  await new Promise((resolve) => setTimeout(resolve, 0));
  process.off("unhandledRejection", unhandled);
  expect(fetchMock).toHaveBeenCalledTimes(1);
  expect(unhandled).not.toHaveBeenCalled();
});

test("a refused request (429, 422, 500) is ignored", async () => {
  fetchMock.mockResolvedValue({ ok: false, status: 429 });
  expect(() => track("otp_requested")).not.toThrow();
  await flush();
});

test("still sends, without a user, when the session lookup fails", async () => {
  mockGetSession.mockRejectedValue(new Error("auth not ready"));
  track("otp_requested");
  await flush();
  expect(fetchMock).toHaveBeenCalledTimes(1);
  expect(fetchMock.mock.calls[0][1].headers.Authorization).toBeUndefined();
});

test("does not throw when fetch itself is missing", async () => {
  global.fetch = undefined;
  expect(() => track("otp_requested")).not.toThrow();
  await flush();
  global.fetch = fetchMock;
});

test("eventSlug makes a short identifier and never passes text through", () => {
  expect(eventSlug("target_exam")).toBe("target_exam");
  expect(eventSlug("Target Exam?")).toBe("target_exam");
  expect(eventSlug("")).toBe("other");
  expect(eventSlug(null, "unknown")).toBe("unknown");
  expect(eventSlug("x".repeat(80))).toHaveLength(40);
});

test("otpFailureReason maps Supabase errors to a reason code, never the message", () => {
  expect(otpFailureReason({ message: "Token has expired or is invalid", code: "otp_expired" })).toBe("expired_code");
  expect(otpFailureReason({ message: "Invalid OTP" })).toBe("invalid_code");
  expect(otpFailureReason({ status: 429, message: "slow down" })).toBe("rate_limited");
  expect(otpFailureReason({ message: "For security purposes, too many requests" })).toBe("rate_limited");
  expect(otpFailureReason({ message: "Invalid phone number format" })).toBe("invalid_phone");
  expect(otpFailureReason({ message: "Error sending confirmation sms" })).toBe("sms_send_failed");
  expect(otpFailureReason(new TypeError("Failed to fetch"))).toBe("network");
  expect(otpFailureReason({ message: "something new" })).toBe("other");
  expect(otpFailureReason(undefined)).toBe("other");
});
