// ANALYTICS-1: first-party product events for UI-only steps.
//
// track(event, props) posts to our own backend (POST /api/events) and nothing
// else: no third-party script, no cookie, no stored visitor id. The backend
// accepts only a short list of event names and props; anything else is
// refused there. Everything that has a server-side moment (sign-up, mock
// start, payment) is recorded by the backend itself, not from here.
//
// It never throws and never rejects: a failed or blocked request is dropped.
//
// The config and auth modules are loaded when an event is sent, not when this
// file is imported, so a page that only imports track() pulls nothing in early
// and a missing config can only ever drop an event.

/** A label squeezed into the identifier shape the backend accepts. */
export function eventSlug(value, fallback = "other") {
  const text = String(value ?? "")
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9_-]+/g, "_")
    .replace(/^_+|_+$/g, "")
    .slice(0, 40);
  return /^[a-z0-9]/.test(text) ? text : fallback;
}

async function send(event, props) {
  const { BACKEND_URL } = await import("../shared/config/env");
  const headers = { "Content-Type": "application/json" };
  try {
    const { supabase } = await import("./supabase");
    const { data } = await supabase.auth.getSession();
    const token = data?.session?.access_token;
    if (token) headers.Authorization = `Bearer ${token}`;
  } catch {
    // signed out, or auth not ready: the event is sent without a user
  }
  await fetch(`${BACKEND_URL}/api/events`, {
    method: "POST",
    headers,
    body: JSON.stringify(props ? { event, props } : { event }),
    keepalive: true,
  });
}

export function track(event, props) {
  try {
    send(event, props).catch(() => {});
  } catch {
    // never let analytics break the page
  }
}

/** Why an OTP call failed, as one of the reason codes the backend accepts. */
export function otpFailureReason(error) {
  const code = String(error?.code || "").toLowerCase();
  const text = `${code} ${String(error?.message || "").toLowerCase()}`;
  if (error?.status === 429 || /rate.?limit|too many|over_.*_limit/.test(text)) return "rate_limited";
  if (/expired/.test(text)) return "expired_code";
  if (/invalid.*phone|phone.*invalid|phone number/.test(text)) return "invalid_phone";
  if (/invalid|incorrect|otp|token/.test(text)) return "invalid_code";
  if (/sms|provider|twilio|msg91/.test(text)) return "sms_send_failed";
  if (/network|failed to fetch|load failed/.test(text) || error?.name === "TypeError") return "network";
  return "other";
}
