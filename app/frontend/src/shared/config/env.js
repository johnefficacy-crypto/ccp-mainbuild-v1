import { parseSupportWhatsapp } from "./whatsapp";
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

const API_TIMEOUT_MS = Number(process.env.REACT_APP_API_TIMEOUT_MS || 15000);

// Cloudflare Turnstile SITE key (public). The matching SECRET key lives
// only in Supabase dashboard → Auth → CAPTCHA Protection. If the site
// key is set we assume Supabase has CAPTCHA enabled, so anonymous
// sign-ins must carry a Turnstile token — no token = 400 from
// /auth/v1/signup. Empty string when unset so consumers can treat it as
// a plain boolean check.
const TURNSTILE_SITE_KEY = process.env.REACT_APP_TURNSTILE_SITE_KEY || "";
const CAPTCHA_REQUIRED_FOR_ANON = Boolean(TURNSTILE_SITE_KEY);

// Seed/demo fixtures are only shown in non-prod demo environments.
// Production builds must never render fake data to users.
const ENABLE_DEMO_DATA = process.env.REACT_APP_ENABLE_DEMO_DATA === "true";

// MONEY-1 (D-MONEY = hide): the app takes no money until the business is
// registered. Every payment entry point and upsell is hidden unless this is
// exactly "true" (case-insensitive). Unset = off. Pair with the backend's
// PAYMENTS_ENABLED, which refuses the payment endpoints on its own.
const PAYMENTS_ENABLED =
  String(process.env.REACT_APP_PAYMENTS_ENABLED || "").toLowerCase() === "true";

// PLAN-GATE-1: the Pro subscription (Pricing, checkout, free-tier limits and
// the upgrade prompt) is shown only when this is exactly "true"
// (case-insensitive). Unset = off: the app looks and behaves as it did before
// the gate. Pair with the backend's SUBSCRIPTIONS_ENABLED. Marketplace and
// mentor payments stay on PAYMENTS_ENABLED.
const SUBSCRIPTIONS_ENABLED =
  String(process.env.REACT_APP_SUBSCRIPTIONS_ENABLED || "").toLowerCase() === "true";

// LEGAL-1: seller identity on the legal pages (privacy, terms, refund,
// contact). Not decided yet, so never hard-coded: an empty value renders
// "[to be published]" on those pages instead. PLAN-GATE-1 also requires all
// three in a production build with subscriptions on (guard below).
const LEGAL_NAME = (process.env.REACT_APP_LEGAL_NAME || "").trim();
const LEGAL_EMAIL = (process.env.REACT_APP_LEGAL_EMAIL || "").trim();
const LEGAL_CITY = (process.env.REACT_APP_LEGAL_CITY || "").trim();

// SUPPORT-1: optional WhatsApp support number for the Help page. Must be
// E.164 ("+919876543210"); spaces and dashes are tolerated. Anything else is
// treated as unset, and the button is not shown.
const SUPPORT_WHATSAPP = parseSupportWhatsapp(process.env.REACT_APP_SUPPORT_WHATSAPP);

// SUPPORT-1: the build a learner is on, for support emails. The same source
// the error reporter uses; "unknown" for a local build.
const APP_VERSION =
  (process.env.REACT_APP_SENTRY_RELEASE || process.env.REACT_APP_VERCEL_GIT_COMMIT_SHA || "").trim().slice(0, 12) ||
  "unknown";

if (!BACKEND_URL) {
  throw new Error(
    "Missing REACT_APP_BACKEND_URL. Set it in app/frontend/.env (for local dev) or CI environment variables before running the frontend."
  );
}

// Prototype routes expose internal scaffolding. They must never ship in prod.
if (process.env.NODE_ENV === "production" && process.env.REACT_APP_ENABLE_PROTOTYPE === "true") {
  throw new Error(
    "REACT_APP_ENABLE_PROTOTYPE must not be true in production builds. Remove it from your production environment variables."
  );
}

// Money cannot be taken without a published seller identity.
if (process.env.NODE_ENV === "production" && SUBSCRIPTIONS_ENABLED) {
  const missing = [
    ["REACT_APP_LEGAL_NAME", LEGAL_NAME],
    ["REACT_APP_LEGAL_EMAIL", LEGAL_EMAIL],
    ["REACT_APP_LEGAL_CITY", LEGAL_CITY],
  ]
    .filter(([, value]) => !value)
    .map(([name]) => name);
  if (missing.length > 0) {
    throw new Error(
      `REACT_APP_SUBSCRIPTIONS_ENABLED is true but ${missing.join(", ")} ${missing.length > 1 ? "are" : "is"} empty. Set the seller's legal name, email and city before building with subscriptions on.`
    );
  }
}

export {
  BACKEND_URL,
  API_TIMEOUT_MS,
  TURNSTILE_SITE_KEY,
  CAPTCHA_REQUIRED_FOR_ANON,
  ENABLE_DEMO_DATA,
  PAYMENTS_ENABLED,
  SUBSCRIPTIONS_ENABLED,
  LEGAL_NAME,
  LEGAL_EMAIL,
  LEGAL_CITY,
  SUPPORT_WHATSAPP,
  APP_VERSION,
};
