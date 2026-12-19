import React, { useEffect, useRef, useState } from "react";
import { useLocation } from "react-router-dom";
import { getApiErrorDetail } from "../../lib/api";
import { useAuth } from "../../lib/authContext";
import ConsentCheckbox from "./ConsentCheckbox";
import { peekPendingConsent, recordConsent, recordPendingConsent } from "./consent";
import { LEGAL_PATHS, LEGAL_VERSION, isConsentCurrent } from "./version";

// Routes where the sheet must never appear:
//   * an attempt/session already in progress (shown on the next navigation);
//   * the legal pages themselves, and the auth screens.
const NEVER_ON = [
  /^\/app\/study\/mocks\/attempts\/[^/]+\/?$/,
  /^\/app\/study\/current-affairs\/attempts\/[^/]+\/?$/,
  /^\/app\/study\/calculation-gym\/sessions\/[^/]+\/?$/,
  /^\/app\/study\/practice\/english\/[^/]+\/?$/,
  /^\/app\/study\/focus\/?$/,
  /^\/login\/?$/,
  /^\/signup\/?$/,
  /^\/auth\/callback\/?$/,
];
const LEGAL_ROUTE_SET = new Set(Object.values(LEGAL_PATHS));

export function isConsentSheetBlockedOn(pathname = "") {
  const path = pathname.replace(/\/+$/, "") || "/";
  if (LEGAL_ROUTE_SET.has(path)) return true;
  return NEVER_ON.some((re) => re.test(pathname));
}

// A signed-in, permanent user whose recorded consent is missing or older than
// version the server requires (consent.current_version from /api/auth/me,
// falling back to the frontend LEGAL_VERSION). `available === false` means the
// backend cannot store consent yet (migration 349 not applied) — never nag then.
export function needsConsent(user, hasBackendSession) {
  if (!hasBackendSession || !user || user.is_anonymous) return false;
  if (!user.consent || user.consent.available !== true) return false;
  return !isConsentCurrent(user.consent.version, user.consent.current_version);
}

export default function ConsentGate() {
  const { user, hasBackendSession, refreshUser } = useAuth();
  const { pathname } = useLocation();
  const [checked, setChecked] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [autoTried, setAutoTried] = useState(false);
  const autoRef = useRef(false);

  const due = needsConsent(user, hasBackendSession);

  // A tick taken on the sign-up / link screen before an OAuth redirect: record
  // it silently instead of asking twice.
  useEffect(() => {
    if (!due || autoRef.current) return;
    if (!peekPendingConsent()) {
      setAutoTried(true);
      return;
    }
    autoRef.current = true;
    recordPendingConsent()
      .then((ok) => (ok ? refreshUser() : null))
      .finally(() => setAutoTried(true));
  }, [due, refreshUser]);

  if (!due || !autoTried || isConsentSheetBlockedOn(pathname)) return null;

  const accept = async () => {
    if (!checked || busy) return;
    setBusy(true);
    setError("");
    try {
      await recordConsent();
      await refreshUser();
    } catch (err) {
      // The server only accepts its own LEGAL_VERSION. A mismatch means this
      // page shows older terms than the server's — a reload fetches the new ones.
      setError(
        getApiErrorDetail(err)?.code === "consent_version_mismatch"
          ? "Our terms were just updated. Please reload the page to read the latest version."
          : "We couldn’t save that. Please check your connection and try again.",
      );
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-[100] flex items-end justify-center bg-black/40 sm:items-center" data-testid="consent-sheet-backdrop">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="consent-sheet-title"
        data-testid="consent-sheet"
        data-legal-version={LEGAL_VERSION}
        className="w-full max-w-md rounded-t-2xl bg-background p-5 shadow-xl sm:rounded-2xl"
      >
        <h2 id="consent-sheet-title" className="font-display text-xl tracking-tight">
          Our Terms and Privacy Policy
        </h2>
        <p className="mt-2 text-sm text-muted-foreground">
          Please read and accept them to keep using Career Copilot.
        </p>
        <div className="mt-4">
          <ConsentCheckbox checked={checked} onChange={setChecked} id="consent-sheet-check" testId="consent-sheet-check" />
        </div>
        {error && (
          <p role="alert" className="mt-3 text-sm text-red-700" data-testid="consent-sheet-error">
            {error}
          </p>
        )}
        <button
          type="button"
          onClick={accept}
          disabled={!checked || busy}
          data-testid="consent-sheet-accept"
          className="mt-5 w-full rounded-full bg-foreground px-4 py-3 text-sm font-medium text-background disabled:cursor-not-allowed disabled:opacity-50"
        >
          {busy ? "Saving…" : "Continue"}
        </button>
      </div>
    </div>
  );
}
