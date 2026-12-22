// OBS-1: Sentry is off without a DSN, and what it would send is PII-free.
import {
  FILTERED,
  __resetObservabilityForTests,
  captureException,
  initSentry,
  scrubBreadcrumb,
  scrubEvent,
  scrubTransaction,
  scrubValue,
  sentryOptions,
  setUserId,
  tracesSampleRate,
} from "./observability";

const PHONE = "+91 98765 43210";
const EMAIL = "learner@example.com";
const TOKEN = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ1LTEifQ.c2lnbmF0dXJl";
const OTP = "482913";
const USER_ID = "8f9c2a1e-0000-4000-8000-000000000001";

function fakeSdk() {
  return {
    init: jest.fn(),
    captureException: jest.fn(),
    setUser: jest.fn(),
    browserTracingIntegration: jest.fn(() => ({ name: "BrowserTracing" })),
  };
}

const ORIGINAL_DSN = process.env.REACT_APP_SENTRY_DSN;

afterEach(() => {
  __resetObservabilityForTests();
  if (ORIGINAL_DSN === undefined) delete process.env.REACT_APP_SENTRY_DSN;
  else process.env.REACT_APP_SENTRY_DSN = ORIGINAL_DSN;
});

describe("without a DSN", () => {
  beforeEach(() => {
    delete process.env.REACT_APP_SENTRY_DSN;
  });

  test("init never loads the SDK and every call is a no-op", async () => {
    const loadSdk = jest.fn();
    await expect(initSentry({ loadSdk })).resolves.toBe(false);
    expect(loadSdk).not.toHaveBeenCalled();
    expect(() => captureException(new Error("x"))).not.toThrow();
    expect(() => setUserId(USER_ID)).not.toThrow();
    // Even if a DSN appears later, nothing was queued while it was off.
    process.env.REACT_APP_SENTRY_DSN = "https://public@o0.ingest.sentry.io/0";
    const sdk = fakeSdk();
    await initSentry({ loadSdk: () => Promise.resolve(sdk) });
    expect(sdk.captureException).not.toHaveBeenCalled();
  });
});

describe("with a DSN", () => {
  beforeEach(() => {
    process.env.REACT_APP_SENTRY_DSN = "https://public@o0.ingest.sentry.io/0";
  });

  test("loads lazily, configures privacy options and flushes queued errors", async () => {
    const err = new Error("early crash");
    captureException(err, { contexts: { react: { componentStack: "at X" } } });
    setUserId(USER_ID);
    const sdk = fakeSdk();
    await expect(initSentry({ loadSdk: () => Promise.resolve(sdk) })).resolves.toBe(true);
    const opts = sdk.init.mock.calls[0][0];
    expect(opts.sendDefaultPii).toBe(false);
    expect(opts.sampleRate).toBe(1);
    expect(opts.tracesSampleRate).toBe(0.05);
    expect(opts.environment).toBe("production");
    expect(opts.replaysSessionSampleRate).toBe(0);
    expect(opts.replaysOnErrorSampleRate).toBe(0);
    expect(opts.integrations([{ name: "Replay" }, { name: "Dedupe" }]).map((i) => i.name)).toEqual([
      "Dedupe",
      "BrowserTracing",
    ]);
    expect(sdk.setUser).toHaveBeenCalledWith({ id: USER_ID });
    expect(sdk.captureException).toHaveBeenCalledWith(err, { contexts: { react: { componentStack: "at X" } } });
  });

  test("a failed SDK load never throws", async () => {
    captureException(new Error("x"));
    await expect(initSentry({ loadSdk: () => Promise.reject(new Error("offline")) })).resolves.toBe(false);
  });
});

describe("scrubber", () => {
  const event = () => ({
    message: `call ${PHONE} or ${EMAIL}, Bearer ${TOKEN}`,
    user: { id: USER_ID, email: EMAIL, ip_address: "203.0.113.9", username: "asha" },
    request: {
      url: `https://app.example.test/login?phone=${PHONE}&otp=${OTP}`,
      query_string: `phone=${PHONE}`,
      cookies: { sb: TOKEN },
      data: { otp: OTP },
      headers: { "User-Agent": "Mozilla/5.0", Referer: `https://x.test/?email=${EMAIL}`, Authorization: `Bearer ${TOKEN}` },
    },
    extra: { form: { full_name: "Asha Rao", Phone: PHONE, nested: [{ access_token: TOKEN }] }, dob: "2001-04-05", step: 3 },
    contexts: { browser: { name: "Chrome" }, profile: { display_name: "Asha" } },
    breadcrumbs: [
      { category: "ui.input", message: "input#phone", data: { value: PHONE } },
      { category: "console", message: `otp is ${OTP} for ${EMAIL}`, data: { arguments: [EMAIL, PHONE] } },
      { category: "fetch", data: { url: `https://api.test/api/auth?phone=${PHONE}`, method: "POST" } },
      { category: "navigation", data: { from: "/login?email=a@b.co", to: "/app?otp=1" } },
    ],
    exception: { values: [{ type: "Error", value: `no profile for ${EMAIL}` }] },
  });

  test("removes input values and PII keys; the user is the id only", () => {
    const out = scrubEvent(event(), {});
    const dumped = JSON.stringify(out);
    [PHONE, EMAIL, TOKEN, "Asha", "2001-04-05", "203.0.113.9", "98765", "a@b.co", "Authorization", "Referer"].forEach(
      (secret) => expect(dumped).not.toContain(secret)
    );
    expect(out.user).toEqual({ id: USER_ID });
    expect(out.request).toEqual({ url: "https://app.example.test/login", headers: { "User-Agent": "Mozilla/5.0" } });
    expect(out.extra.dob).toBe(FILTERED);
    expect(out.extra.step).toBe(3);
    expect(out.contexts.browser).toEqual({ name: "Chrome" });
    expect(out.contexts.profile).toEqual({ display_name: FILTERED });
    expect(out.breadcrumbs[0]).toEqual({ category: "ui.input", message: "input#phone" });
    expect(out.breadcrumbs[1].data).toBeUndefined();
    expect(out.breadcrumbs[2].data).toEqual({ url: "https://api.test/api/auth", method: "POST" });
    expect(out.breadcrumbs[3].data).toEqual({ from: "/login", to: "/app" });
  });

  test("beforeBreadcrumb drops input values", () => {
    expect(scrubBreadcrumb({ category: "ui.input", message: "input[name=\"otp\"]", data: { value: OTP } })).toEqual({
      category: "ui.input",
      message: "input[name=\"otp\"]",
    });
  });

  test("PII keys match case-insensitively at any depth", () => {
    expect(scrubValue({ a: { B: [{ EMAIL: EMAIL, Password: "p", ok: 1 }] } })).toEqual({
      a: { B: [{ EMAIL: FILTERED, Password: FILTERED, ok: 1 }] },
    });
  });

  test("dates and numbers in text survive", () => {
    expect(scrubValue("failed at 2026-12-20 after 1234567 ms")).toBe("failed at 2026-12-20 after 1234567 ms");
  });

  test("transactions lose query strings and PII in spans", () => {
    const out = scrubTransaction({
      transaction: "/app/study?email=x@y.co",
      user: { id: USER_ID, email: EMAIL },
      spans: [{ description: `GET https://api.test/profiles?phone=${encodeURIComponent(PHONE)}`, data: { url: `https://api.test/p?otp=${OTP}`, "http.query": `otp=${OTP}` } }],
    });
    expect(out.transaction).toBe("/app/study");
    expect(out.user).toEqual({ id: USER_ID });
    expect(out.spans[0]).toEqual({ description: "GET https://api.test/profiles", data: { url: "https://api.test/p" } });
  });
});

describe("ignore list", () => {
  test("drops ChunkLoadError by name and by message", () => {
    const chunk = new Error("Loading chunk 123 failed.");
    chunk.name = "ChunkLoadError";
    expect(scrubEvent({ exception: { values: [{ type: "ChunkLoadError", value: "Loading chunk 123 failed." }] } }, { originalException: chunk })).toBeNull();
    expect(scrubEvent({ exception: { values: [{ type: "Error", value: "Loading chunk 77 failed." }] } }, {})).toBeNull();
  });

  test("drops ResizeObserver loop warnings and extension errors", () => {
    expect(scrubEvent({ message: "ResizeObserver loop completed with undelivered notifications." }, {})).toBeNull();
    expect(
      scrubEvent(
        { exception: { values: [{ type: "TypeError", value: "x", stacktrace: { frames: [{ filename: "chrome-extension://abc/content.js" }] } }] } },
        {}
      )
    ).toBeNull();
  });

  test("keeps real app errors", () => {
    expect(scrubEvent({ exception: { values: [{ type: "TypeError", value: "Cannot read properties of undefined" }] } }, {})).not.toBeNull();
  });

  test("the SDK gets the same ignore list", () => {
    const opts = sentryOptions(fakeSdk(), { dsn: "d", environment: "production", tracesSampleRate: 0.05 });
    expect(opts.ignoreErrors.some((re) => re.test("ChunkLoadError"))).toBe(true);
    expect(opts.denyUrls.some((re) => re.test("moz-extension://x/y.js"))).toBe(true);
  });
});

test.each([
  [undefined, 0.05],
  ["", 0.05],
  ["0.2", 0.2],
  ["0", 0],
  ["1", 1],
  ["2", 0.05],
  ["-1", 0.05],
  ["abc", 0.05],
])("traces sample rate %p -> %p", (raw, expected) => {
  expect(tracesSampleRate(raw)).toBe(expected);
});
