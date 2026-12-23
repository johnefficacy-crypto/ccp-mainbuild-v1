import React, { useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api } from "../lib/api";
import usePublicPageHead from "../shared/seo/publicPageHead";

// EMAIL-1: where the "Unsubscribe from all emails" link in a notification
// email lands. Public — the signed token in ?t= is the proof; no login.
// The API's GET only redirects here; this page makes the (idempotent) POST.
export const NOTIFICATION_SETTINGS_PATH = "/app/notifications/preferences";

export default function Unsubscribe() {
  usePublicPageHead("/unsubscribe");
  const [params] = useSearchParams();
  const token = params.get("t") || "";
  const [state, setState] = useState(token ? "working" : "invalid");
  const sent = useRef(false);

  useEffect(() => {
    if (!token || sent.current) return;
    sent.current = true;
    api
      .post(`/api/notifications/unsubscribe?t=${encodeURIComponent(token)}`)
      .then(() => setState("done"))
      .catch((err) => setState(err?.status === 400 ? "invalid" : "error"));
  }, [token]);

  return (
    <main className="min-h-screen bg-background flex items-start justify-center px-4 py-16" data-testid="unsubscribe-page">
      <section className="w-full max-w-md rounded-2xl border border-border bg-card p-6 space-y-4" aria-live="polite">
        {state === "working" && <p data-testid="unsubscribe-working">Turning off emails…</p>}

        {state === "done" && (
          <>
            <h1 className="font-heading text-2xl" data-testid="unsubscribe-done">
              You won&apos;t get emails from Career Copilot any more
            </h1>
            <p className="text-sm text-muted-foreground">
              Payment receipts and notices about your account are not affected.
            </p>
            <Link to={NOTIFICATION_SETTINGS_PATH} className="btn btn-primary inline-block" data-testid="unsubscribe-resubscribe">
              Turn emails back on
            </Link>
          </>
        )}

        {state === "invalid" && (
          <>
            <h1 className="font-heading text-2xl" data-testid="unsubscribe-invalid">
              This unsubscribe link isn&apos;t valid
            </h1>
            <p className="text-sm text-muted-foreground">
              It may be incomplete or older than 180 days. You can turn email alerts off in your notification settings.
            </p>
            <Link to={NOTIFICATION_SETTINGS_PATH} className="btn btn-primary inline-block">
              Manage email alerts
            </Link>
          </>
        )}

        {state === "error" && (
          <>
            <h1 className="font-heading text-2xl" data-testid="unsubscribe-error">
              We couldn&apos;t turn off emails just now
            </h1>
            <p className="text-sm text-muted-foreground">Please try the link again in a few minutes.</p>
            <button type="button" className="btn btn-primary" onClick={() => window.location.reload()}>
              Try again
            </button>
          </>
        )}
      </section>
    </main>
  );
}
