// LEGAL-1: the one place the legal documents' version lives.
//
// Bump LEGAL_VERSION (an ISO date) whenever the Terms or Privacy Policy change
// in a way learners must accept again: everyone whose recorded
// consent_version is older sees the consent sheet once after their next login.
// Kept tiny on purpose — the consent gate imports it into the initial bundle.
export const LEGAL_VERSION = "2026-12-19";
export const LEGAL_LAST_UPDATED = "19 December 2026";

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

// True when the recorded version is the current one (ISO dates sort as text).
export function isConsentCurrent(version) {
  return typeof version === "string" && version >= LEGAL_VERSION;
}
