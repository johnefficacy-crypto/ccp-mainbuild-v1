/**
 * RATE-1: a 429 `rate_limited` shows one toast; an autosave retries quietly.
 */
import React from "react";
import { act, render, screen } from "@testing-library/react";

jest.mock("./supabase", () => ({
  supabase: { auth: { getSession: async () => ({ data: { session: null } }) } },
}));

jest.mock("../shared/config/env", () => ({
  __esModule: true,
  API_TIMEOUT_MS: 15000,
  BACKEND_URL: "http://backend.test",
}));

const { api } = require("./api");
const rateLimit = require("./rateLimit");
const ToastProvider = require("../shared/ui/ToastProvider").default;
const RateLimitToastHost = require("../shared/ui/RateLimitToastHost").default;

const fetchMock = jest.fn();
const realFetch = global.fetch;

function response(status, body) {
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: { get: (name) => (name.toLowerCase() === "content-type" ? "application/json" : null) },
    json: async () => body,
    text: async () => JSON.stringify(body),
  };
}
const limited = (seconds) => response(429, { detail: { code: "rate_limited", retry_after_s: seconds } });
const ok = (body = { ok: true }) => response(200, body);

function renderHost() {
  return render(
    <ToastProvider>
      <RateLimitToastHost />
    </ToastProvider>,
  );
}
// Jest 27 has no advanceTimersByTimeAsync: step the fake clock and let the
// promise chain (token lookup, fetch, json) run between steps.
async function advance(ms) {
  for (let done = 0; done < ms; done += 100) {
    jest.advanceTimersByTime(100);
    for (let i = 0; i < 20; i += 1) await Promise.resolve();
  }
}
const toasts = () => screen.queryAllByText(/going a bit fast/);

beforeAll(() => {
  global.fetch = fetchMock;
});
afterAll(() => {
  global.fetch = realFetch;
});
beforeEach(() => {
  fetchMock.mockReset();
  rateLimit.resetRateLimitQuiet();
});
afterEach(() => {
  jest.useRealTimers();
});

describe("429 toast", () => {
  test("a refused call shows one toast with the wait, and the error carries the same words", async () => {
    renderHost();
    fetchMock.mockResolvedValue(limited(12));
    let error;
    await act(async () => {
      error = await api.post("/api/notes", { title: "x" }).catch((e) => e);
    });
    expect(error.status).toBe(429);
    expect(error.code).toBe("rate_limited");
    expect(error.message).toBe("You're going a bit fast — try again in 12 seconds.");
    expect(toasts()).toHaveLength(1);
    expect(toasts()[0]).toHaveTextContent("You're going a bit fast — try again in 12 seconds.");
    expect(fetchMock).toHaveBeenCalledTimes(1); // an ordinary call is not retried
  });

  test("several calls refused together still show one toast", async () => {
    renderHost();
    fetchMock.mockResolvedValue(limited(5));
    await act(async () => {
      await Promise.all([
        api.post("/api/notes", {}).catch(() => null),
        api.post("/api/flashcards/decks", {}).catch(() => null),
        api.get("/api/blogs").catch(() => null),
      ]);
    });
    expect(fetchMock).toHaveBeenCalledTimes(3);
    expect(toasts()).toHaveLength(1);
  });

  test("one second reads in the singular; a missing wait is treated as one second", () => {
    expect(rateLimit.rateLimitMessage({ retry_after_s: 1 })).toBe("You're going a bit fast — try again in 1 second.");
    expect(rateLimit.rateLimitMessage({ retry_after_s: 0.2 })).toBe("You're going a bit fast — try again in 1 second.");
    expect(rateLimit.retryAfterSeconds({})).toBe(1);
  });

  test("after the wait is over, a new refusal is announced again", () => {
    const seen = [];
    const off = rateLimit.onRateLimited((d) => seen.push(d));
    expect(rateLimit.emitRateLimited({ retry_after_s: 3 }, 1000)).toBe(true);
    expect(rateLimit.emitRateLimited({ retry_after_s: 3 }, 3900)).toBe(false);
    expect(rateLimit.emitRateLimited({ retry_after_s: 3 }, 4100)).toBe(true);
    off();
    expect(seen).toHaveLength(2);
  });

  test("other 429s keep their own message and show no rate-limit toast", async () => {
    renderHost();
    // PRIV-1's export limit and COMM-1's create limit have their own shapes.
    fetchMock.mockResolvedValueOnce(
      response(429, { detail: { code: "export_rate_limited", message: "You can download your data once every 24 hours." } }),
    );
    fetchMock.mockResolvedValueOnce(response(429, { detail: { code: "rate_limited", detail: "You can create up to 3 groups every 7 days. Try again later." } }));
    let first;
    let second;
    await act(async () => {
      first = await api.get("/api/me/export").catch((e) => e);
      second = await api.post("/api/community/groups", {}).catch((e) => e);
    });
    expect(first.message).toBe("You can download your data once every 24 hours.");
    expect(second.message).toBe("You can create up to 3 groups every 7 days. Try again later.");
    expect(toasts()).toHaveLength(0);
  });
});

describe("autosave", () => {
  test("retries after the wait, with no toast, and resolves with the saved answer", async () => {
    jest.useFakeTimers();
    renderHost();
    fetchMock.mockResolvedValueOnce(limited(2)).mockResolvedValueOnce(limited(1)).mockResolvedValueOnce(ok({ saved: true }));
    let result;
    const pending = api.post("/api/study/mocks/attempts/a1/answer", { q: 1 }, { autosave: true }).then((r) => {
      result = r;
    });
    await act(async () => {
      for (let i = 0; i < 20; i += 1) await Promise.resolve();
      await advance(1900);
    });
    expect(fetchMock).toHaveBeenCalledTimes(1); // still waiting the 2 s it was told
    await act(async () => {
      await advance(200);
    });
    expect(fetchMock).toHaveBeenCalledTimes(2);
    await act(async () => {
      await advance(2100); // second try backs off to 2 s
      await pending;
    });
    expect(fetchMock).toHaveBeenCalledTimes(3);
    expect(result).toEqual({ saved: true });
    expect(toasts()).toHaveLength(0);
    // The autosave flag is ours, not fetch's.
    expect(fetchMock.mock.calls[0][1]).not.toHaveProperty("autosave");
  });

  test("gives up after three retries, still with no toast", async () => {
    jest.useFakeTimers();
    renderHost();
    fetchMock.mockResolvedValue(limited(1));
    let error;
    const pending = api.post("/api/study/mocks/attempts/a1/answer", {}, { autosave: true }).catch((e) => {
      error = e;
    });
    await act(async () => {
      await advance(20000);
      await pending;
    });
    expect(fetchMock).toHaveBeenCalledTimes(1 + rateLimit.AUTOSAVE_RETRIES);
    expect(error.status).toBe(429);
    expect(toasts()).toHaveLength(0);
  });

  test("does not retry other failures", async () => {
    fetchMock.mockResolvedValue(response(500, { detail: "boom" }));
    const error = await api.post("/api/study/mocks/attempts/a1/answer", {}, { autosave: true }).catch((e) => e);
    expect(error.status).toBe(500);
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  test("backoff waits what the server asked, doubling, capped at 8 s", () => {
    expect(rateLimit.autosaveDelayMs({ retry_after_s: 1 }, 0)).toBe(1000);
    expect(rateLimit.autosaveDelayMs({ retry_after_s: 1 }, 1)).toBe(2000);
    expect(rateLimit.autosaveDelayMs({ retry_after_s: 1 }, 2)).toBe(4000);
    expect(rateLimit.autosaveDelayMs({ retry_after_s: 5 }, 0)).toBe(5000);
    expect(rateLimit.autosaveDelayMs({ retry_after_s: 60 }, 0)).toBe(8000);
  });
});
