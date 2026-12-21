// LEGAL-1: the one place the legal documents' version lives.
//
// Bump LEGAL_VERSION (an ISO date) whenever the Terms or Privacy Policy change
// in a way learners must accept again: everyone whose recorded
// consent_version is older sees the consent sheet once after their next login.
// Kept tiny on purpose — the consent gate imports it into the initial bundle.
//
// The server decides (LEGAL-1-FIX1): POST /api/profile/consent accepts only
// LEGAL_VERSION in app/backend/app/profile/consent.py, and /api/auth/me reports
// it as consent.current_version. The two constants must match —
// app/backend/tests/test_legal1_consent.py fails CI if they differ.
export const LEGAL_VERSION = "2026-12-21";
export const LEGAL_LAST_UPDATED = "21 December 2026";

export const LEGAL_PATHS = {
  privacy: "/privacy",
  terms: "/terms",
  refund: "/refund-policy",
  contact: "/contact",
};

export const LEGAL_LINKS = [
  { to: LEGAL_PATHS.privacy, label: "Privacy" },
  { to: LEGAL_PATHS.terms, label: "Terms" },
  { to: LEGAL_PATHS.refund, label: "Refund Policy" },
  { to: LEGAL_PATHS.contact, label: "Contact" },
];

// True when the recorded version is at least the current one (ISO dates sort
// as text). `current` is the server's consent.current_version when known.
export function isConsentCurrent(version, current = LEGAL_VERSION) {
  const target = typeof current === "string" && current ? current : LEGAL_VERSION;
  return typeof version === "string" && version >= target;
}
