// RATE-1: the one channel a 429 `rate_limited` travels on.
//
// The api client emits here for a refused request; RateLimitToastHost listens
// and shows one toast. Kept free of React and of the api client so both can
// import it (the same split as planLimit.js).

const listeners = new Set();
let quietUntil = 0;

export function onRateLimited(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/** Whole seconds to wait, from the 429 body. At least 1, at most an hour. */
export function retryAfterSeconds(detail) {
  const n = Math.ceil(Number(detail && detail.retry_after_s));
  if (!Number.isFinite(n) || n < 1) return 1;
  return Math.min(n, 3600);
}

export function rateLimitMessage(detail) {
  const s = retryAfterSeconds(detail);
  return `You're going a bit fast — try again in ${s} ${s === 1 ? "second" : "seconds"}.`;
}

/**
 * Announce a refused request. Several requests refused together (a page that
 * fires three calls, a double click) announce once: nothing more is emitted
 * until the wait the first one named is over, capped at 10 seconds.
 */
export function emitRateLimited(detail, now = Date.now()) {
  if (now < quietUntil) return false;
  quietUntil = now + Math.min(retryAfterSeconds(detail), 10) * 1000;
  listeners.forEach((listener) => {
    try {
      listener(detail);
    } catch {
      // a broken listener must not break the request that hit the limit
    }
  });
  return true;
}

/** Tests only. */
export function resetRateLimitQuiet() {
  quietUntil = 0;
}

// Autosave retry: wait what the server asked for (at least 1 s, doubling, at
// most 8 s a try), three tries. No toast at any point.
export const AUTOSAVE_RETRIES = 3;

export function autosaveDelayMs(detail, attempt) {
  const asked = retryAfterSeconds(detail) * 1000;
  return Math.min(Math.max(asked, 1000 * 2 ** attempt), 8000);
}
