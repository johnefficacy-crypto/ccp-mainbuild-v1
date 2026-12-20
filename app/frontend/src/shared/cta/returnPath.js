// CTA-1: where a call-to-action sends a guest. Sign-up and login already honour
// `?next=` after OTP and Google (lib/resolvePostAuthRedirect.js); a CTA only
// ever asks to come back to a page inside the app (`/app…`) or to the seller
// page (`/sell…`). Anything else — another site, `//host`, a full URL, a
// backslash trick — is dropped and the guest lands on plain sign-up.
import { isSafeInternalPath } from "../../lib/resolvePostAuthRedirect";

const RETURN_PATH = /^\/(app|sell)(?:[/?#]|$)/;

export function isCtaReturnPath(path) {
  if (!isSafeInternalPath(path)) return false;
  if (/[\\\s]/.test(path)) return false;
  return RETURN_PATH.test(path);
}

export function signupHref(next) {
  return isCtaReturnPath(next) ? `/signup?next=${encodeURIComponent(next)}` : "/signup";
}

// Signed-in visitors go straight to `path`; guests sign up first and come back.
export function ctaTarget(path, isAuthed) {
  return isAuthed ? path : signupHref(path);
}
