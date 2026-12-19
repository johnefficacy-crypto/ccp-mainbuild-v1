// LEGAL-1: recording Terms + Privacy consent.
//
// Consent is taken on screen BEFORE the account exists (send code / Continue
// with Google / link Google), but can only be written once a permanent
// session exists — after an OTP verify, or after an OAuth redirect round-trip.
// So the screen stashes a "pending consent" in sessionStorage (same tab, dies
// with it, survives the redirect like the merge claim does) and whoever first
// holds a permanent session records it through FastAPI:
//   * Signup (phone) right after verifyPhoneOtp;
//   * ConsentGate for the Google paths, on the first page after the redirect.
import { api } from "../../lib/api";
import { LEGAL_VERSION } from "./version";

const PENDING_KEY = "ccp.pending_consent";
// A tick older than this is not reused (e.g. abandoned sign-up in this tab).
const PENDING_TTL_MS = 60 * 60 * 1000;

export function stashPendingConsent(now = Date.now()) {
  try {
    window.sessionStorage.setItem(PENDING_KEY, JSON.stringify({ version: LEGAL_VERSION, at: now }));
  } catch {
    /* storage disabled — the consent sheet will ask after sign-in instead */
  }
}

export function peekPendingConsent(now = Date.now()) {
  try {
    const raw = window.sessionStorage.getItem(PENDING_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (parsed?.version !== LEGAL_VERSION || !(now - Number(parsed.at) < PENDING_TTL_MS)) return null;
    return parsed;
  } catch {
    return null;
  }
}

export function clearPendingConsent() {
  try {
    window.sessionStorage.removeItem(PENDING_KEY);
  } catch {
    /* no-op */
  }
}

let inFlight = null;

// POST /api/profile/consent with the current LEGAL_VERSION. Concurrent callers
// share one request. Resolves true when recorded.
export function recordConsent() {
  if (!inFlight) {
    inFlight = api
      .post("/api/profile/consent", { version: LEGAL_VERSION })
      .then(() => {
        clearPendingConsent();
        return true;
      })
      .finally(() => {
        inFlight = null;
      });
  }
  return inFlight;
}

// Record a stashed tick if one is waiting. Never throws: on failure the stash
// stays, and ConsentGate falls back to asking in the sheet.
export async function recordPendingConsent() {
  if (!peekPendingConsent()) return false;
  try {
    return await recordConsent();
  } catch {
    return false;
  }
}
