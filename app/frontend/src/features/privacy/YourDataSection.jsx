import React, { useCallback, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../../lib/authContext";
import DeleteAccountDialog from "./DeleteAccountDialog";
import useYourData from "./useYourData";

const TONE = { ok: "text-emerald-700", info: "text-muted-foreground", error: "text-destructive" };

// PRIV-1: Profile → "Your data". Download everything, or delete the account.
export default function YourDataSection() {
  const auth = useAuth();
  const nav = useNavigate();
  const [open, setOpen] = useState(false);

  const onDeleted = useCallback(async () => {
    // The server has already signed every session out; clear this one too.
    try {
      await auth.logout();
    } catch {
      /* the session is already gone server-side */
    }
    nav("/login?account=deletion-scheduled", { replace: true });
  }, [auth, nav]);

  const data = useYourData({ onDeleted });

  return (
    <div className="space-y-5" data-testid="your-data-section">
      <div>
        <h3 className="text-sm font-semibold">Download my data</h3>
        <p className="mt-1 text-sm text-muted-foreground">
          A ZIP of everything you entered and everything the app worked out about you: profile, eligibility, study
          plan, attempts, notes, community posts, AI chats and payments. Once every 24 hours.
        </p>
        <button
          type="button"
          className="btn btn-ghost mt-2"
          onClick={data.download}
          disabled={data.exporting}
          data-testid="your-data-download"
        >
          {data.exporting ? "Preparing…" : "Download my data"}
        </button>
        {data.exportMessage ? (
          <p role="status" className={`mt-2 text-sm ${TONE[data.exportMessage.tone]}`} data-testid="your-data-export-message">
            {data.exportMessage.text}
          </p>
        ) : null}
      </div>
      <div className="border-t border-border pt-4">
        <h3 className="text-sm font-semibold">Delete my account</h3>
        <p className="mt-1 text-sm text-muted-foreground">
          Disables your account now and erases your data after {data.graceDays} days. You can cancel until then.
        </p>
        <button
          type="button"
          className="btn btn-ghost mt-2 text-destructive"
          onClick={() => setOpen(true)}
          data-testid="your-data-delete"
        >
          Delete my account
        </button>
      </div>
      {open ? (
        <DeleteAccountDialog
          activePro={data.activePro}
          proPeriodEnd={data.proPeriodEnd}
          graceDays={data.graceDays}
          busy={data.deleting}
          error={data.deleteError}
          onConfirm={data.requestDeletion}
          onClose={() => setOpen(false)}
        />
      ) : null}
    </div>
  );
}
