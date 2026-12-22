// LEGAL-1: facts the four legal pages share — seller identity, processors,
// Pro prices and refund rules. The page components render these; nothing
// here is hard-coded seller identity.
//
// Starting template, not lawyer-reviewed. Have it reviewed before scale.
import { LEGAL_CITY, LEGAL_EMAIL, LEGAL_NAME } from "../../shared/config/env";

export { LEGAL_VERSION, LEGAL_LAST_UPDATED, LEGAL_PATHS, LEGAL_LINKS } from "./version";

export const TO_BE_PUBLISHED = "[to be published]";
export const TRADING_NAME = "Career Copilot";

// Seller identity from REACT_APP_LEGAL_NAME / _EMAIL / _CITY. Any empty value
// renders as "[to be published]" — never a guessed name.
export function legalIdentity() {
  return {
    name: LEGAL_NAME || TO_BE_PUBLISHED,
    email: LEGAL_EMAIL || TO_BE_PUBLISHED,
    city: LEGAL_CITY || TO_BE_PUBLISHED,
    emailIsSet: Boolean(LEGAL_EMAIL),
  };
}

// Pro subscription — one-time payments, no auto-renewal, no GST charged.
export const PRO_PLANS = [
  { label: "30 days", price: "₹299", days: 30 },
  { label: "365 days", price: "₹3,000", days: 365 },
];

// PRO-OFFER-1: the free Pro trial (Terms, section 6).
export const FREE_TRIAL_DAYS = 30;
export const FREE_TRIAL_TERMS = [
  `You can try Pro free for ${FREE_TRIAL_DAYS} days. The trial starts only when you choose to start it.`,
  "One free trial per account and per phone number.",
  "We do not ask for or collect any payment details for the trial.",
  "The trial ends automatically, without any charge. You keep your account and move to the Free plan unless you buy Pro.",
  "We may end a trial that is being abused, for example by creating several accounts to repeat it.",
];

// Shown at the top of the Privacy Policy: what this LEGAL_VERSION changed.
export const PRIVACY_WHAT_CHANGED =
  "21 Dec 2026: added Sentry (error monitoring) as a processor; you can now download your data and delete your account from Profile → Your data.";

export const REFUND_WINDOW_DAYS = 7;
export const REFUND_MAX_MOCKS_STARTED = 2; // refundable only if FEWER than this many mocks were started
export const REFUND_PROCESSING = "5–7 working days";
export const RESPONSE_DAYS = 30;
export const ERASURE_RETENTION_DAYS = 90;

// PRIV-1: the in-app tools on Profile → "Your data".
export const DELETION_GRACE_DAYS = 7;
export const PAYMENT_RECORD_RETENTION_YEARS = 8;
export const YOUR_DATA_PATH = "/app/profile?field=your_data";

// Privacy page, section 5.
export const RETENTION_ITEMS = [
  "Account and study data: while your account is active.",
  `When you delete your account it is disabled at once and erased after ${DELETION_GRACE_DAYS} days. Until then you can sign in and cancel.`,
  `Backups: erased data can remain in encrypted backups for up to ${ERASURE_RETENTION_DAYS} days, until those backups expire. We do not restore it.`,
  "Community posts you made stay after your account is deleted, shown as written by “Deleted user”.",
  `Payment records: kept for ${PAYMENT_RECORD_RETENTION_YEARS} years as Indian tax and accounting law requires, with your account detached once it is deleted.`,
  "Server logs: kept briefly for security and debugging, then deleted.",
];

// Privacy page, section 6: how to use the access and erasure rights.
export const RIGHTS_SELF_SERVICE = {
  intro: "You can do two of these yourself, in the app, under Profile → Your data:",
  items: [
    "Download my data gives you a ZIP of everything we hold about you. You can use it once every 24 hours.",
    `Delete my account disables your account at once and erases your data after ${DELETION_GRACE_DAYS} days.`,
  ],
  linkLabel: "Open Your data",
  otherRequests: "For anything else — a correction you cannot make yourself, a nomination or a complaint — email",
};

// Third parties that actually receive learner data, each proven by code or
// deploy config in this repository (LEGAL-1 preflight P2). The privacy page
// lists exactly these; a test pins the list. Add or remove a processor here
// only together with the code that starts or stops using it.
export const PROCESSORS = [
  {
    key: "supabase",
    name: "Supabase",
    purpose: "Database and sign-in (accounts, profile, study data; sends your one-time login code by SMS)",
    country: "Region of our Supabase project",
  },
  {
    key: "render",
    name: "Render",
    purpose: "Hosts our application server, which processes every request you make",
    country: "Region of our Render service",
  },
  {
    key: "vercel",
    name: "Vercel",
    purpose: "Hosts the website you load; keeps standard request logs (IP address, browser)",
    country: "Global edge network",
  },
  {
    key: "razorpay",
    name: "Razorpay",
    purpose: "Takes Pro payments. Card, UPI and bank details go to Razorpay, never to us",
    country: "India",
  },
  {
    key: "resend",
    name: "Resend",
    purpose: "Sends email notifications and receipts to the email address you give us",
    country: "United States",
  },
  {
    key: "cloudflare",
    name: "Cloudflare Turnstile",
    purpose: "Checks that sign-ups come from a person, not a bot (sees your IP address and browser signals)",
    country: "Global",
  },
  {
    key: "google",
    name: "Google",
    purpose: "“Continue with Google” sign-in (your Google name and email), and Google Fonts (your IP address when fonts load)",
    country: "United States",
  },
  {
    key: "fontshare",
    name: "Fontshare (Indian Type Foundry)",
    purpose: "Serves the fonts on our pages (your IP address when fonts load)",
    country: "India",
  },
  {
    key: "anthropic",
    name: "Anthropic",
    purpose:
      "AI feedback on written practice answers — only if that feature is switched on (it is off today). Your answer text, not your profile",
    country: "United States",
  },
  {
    // OBS-1: only receives data once SENTRY_DSN / REACT_APP_SENTRY_DSN is set.
    key: "sentry",
    name: "Sentry",
    purpose: "Error monitoring; receives technical error data and your account id",
    country: "Region of our Sentry organisation",
  },
];

// What we collect and why (privacy page, section 2–3).
export const DATA_WE_COLLECT = [
  { what: "Phone number", why: "Sign-in (one-time code), account security, support" },
  { what: "Email address (optional)", why: "Receipts, notifications, support" },
  { what: "Name", why: "Your account and community posts" },
  { what: "Date of birth, gender", why: "Eligibility checks (age limits, gender-specific posts)" },
  {
    what: "Category, PwBD status, ex-serviceman status, domicile",
    why: "Eligibility checks only (relaxations and reserved posts)",
  },
  { what: "Education and marks, work experience", why: "Eligibility checks and your study plan" },
  { what: "Exam attempts used", why: "Eligibility checks (attempt limits)" },
  { what: "Study activity, mock answers and scores", why: "Your study plan, progress and revision" },
  { what: "Community posts, replies and reports", why: "Running and moderating the community" },
  {
    what: "Payments: amount, date, Razorpay order and payment ids",
    why: "Pro access, refunds, accounts and tax records. We never receive or store card or UPI details",
  },
  { what: "Device and log data: IP address, browser, pages requested, errors", why: "Security, abuse prevention, fixing bugs" },
];
