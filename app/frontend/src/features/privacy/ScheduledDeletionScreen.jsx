import React, { useState } from "react";
import { useAuth } from "../../lib/authContext";
import { formatDeletionDate, privacyApi } from "./privacyApi";

// PRIV-1: what an account in its 7-day deletion grace period sees after
// signing in. Cancel restores it in full; otherwise the deletion stands.
export default function ScheduledDeletionScreen() {
  const auth = useAuth();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const when = formatDeletionDate(auth.user?.deletion_scheduled_for);

  async function cancel() {
    setBusy(true);
    setError(null);
    try {
      await privacyApi.cancelDeletion();
      const restored = await auth.refreshUser();
      if (!restored) window.location.assign("/app");
    } catch (e) {
      setError(
        e?.code === "erasure_started"
          ? "Deletion has already started and can no longer be cancelled."
          : "Couldn't cancel the deletion just now. Try again in a moment.",
      );
      setBusy(false);
    }
  }

  async function keep() {
    setBusy(true);
    try {
      await privacyApi.keepDeletion();
    } catch {
      /* signing out below is what matters to the learner */
    }
    await auth.logout();
  }

  return (
    <main className="min-h-screen flex items-center justify-center linen-bg p-4" data-testid="scheduled-deletion-screen">
      <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-sm border border-border">
        <h1 className="font-heading text-xl font-semibold">
          {when ? `Your account is scheduled for deletion on ${when}` : "Your account is scheduled for deletion"}
        </h1>
        <p className="mt-2 text-sm text-muted-foreground">
          Nothing has been removed yet. Cancel the deletion to get your account back exactly as you left it.
        </p>
        {error ? (
          <p role="alert" className="mt-3 text-sm text-destructive" data-testid="scheduled-deletion-error">
            {error}
          </p>
        ) : null}
        <div className="mt-5 flex flex-wrap gap-2">
          <button type="button" className="btn btn-primary" onClick={cancel} disabled={busy} data-testid="scheduled-deletion-cancel">
            Cancel deletion
          </button>
          <button type="button" className="btn btn-ghost" onClick={keep} disabled={busy} data-testid="scheduled-deletion-keep">
            Keep deletion and sign out
          </button>
        </div>
      </div>
    </main>
  );
}
