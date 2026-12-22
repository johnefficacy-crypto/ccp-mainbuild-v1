import React, { useEffect, useRef, useState } from "react";
import PropTypes from "prop-types";
import { LEGAL_PATHS } from "../legal/version";
import { CONFIRM_TEXT, formatDeletionDate } from "./privacyApi";

// PRIV-1: the typed confirmation. Nothing is sent until the learner has typed
// DELETE exactly; the server checks it again.
export default function DeleteAccountDialog({ activePro, proPeriodEnd, graceDays, busy, error, onConfirm, onClose }) {
  const [typed, setTyped] = useState("");
  const inputRef = useRef(null);
  const ready = typed.trim() === CONFIRM_TEXT;
  const proUntil = formatDeletionDate(proPeriodEnd);

  useEffect(() => {
    inputRef.current?.focus();
    const onKey = (e) => {
      if (e.key === "Escape" && !busy) onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [busy, onClose]);

  // Not a <form>: this dialog opens inside the profile form, and forms do
  // not nest. Enter in the field confirms here and never submits that form.
  function submit() {
    if (ready && !busy) onConfirm(typed.trim());
  }

  function onInputKey(e) {
    if (e.key !== "Enter") return;
    e.preventDefault();
    submit();
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" data-testid="delete-account-overlay">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="delete-account-title"
        aria-describedby="delete-account-body"
        className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl"
        data-testid="delete-account-dialog"
      >
        <h2 id="delete-account-title" className="font-heading text-xl font-semibold">
          Delete your account?
        </h2>
        <div id="delete-account-body" className="mt-2 space-y-2 text-sm text-muted-foreground">
          <p>
            Your account is disabled straight away and you are signed out on every device. You have {graceDays} days
            to change your mind: sign in again and choose Cancel deletion.
          </p>
          <p>
            After {graceDays} days your profile, study plan, attempts, notes, mistakes, AI chats and notifications are
            erased for good. Posts you made in the community stay, shown as written by “Deleted user”. Payment
            records are kept as the law requires, without your account attached.
          </p>
        </div>
        {activePro ? (
          <div
            className="mt-3 rounded-xl border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-900"
            data-testid="delete-account-pro-warning"
          >
            You have Pro{proUntil ? ` until ${proUntil}` : ""}. Deleting your account does not refund the remaining
            days. See the{" "}
            <a href={LEGAL_PATHS.refund} target="_blank" rel="noopener noreferrer" className="link-under">
              refund policy
            </a>
            .
          </div>
        ) : null}
        <label htmlFor="delete-account-confirm" className="mt-4 block text-sm font-medium">
          Type {CONFIRM_TEXT} to confirm
        </label>
        <input
          id="delete-account-confirm"
          ref={inputRef}
          type="text"
          autoComplete="off"
          autoCapitalize="characters"
          spellCheck={false}
          value={typed}
          onChange={(e) => setTyped(e.target.value)}
          onKeyDown={onInputKey}
          className="mt-1 w-full rounded-xl border border-border bg-white px-3 py-2 text-sm outline-none focus:border-clay-400"
          data-testid="delete-account-input"
        />
        {error ? (
          <p role="alert" className="mt-2 text-sm text-destructive" data-testid="delete-account-error">
            {error}
          </p>
        ) : null}
        <div className="mt-5 flex flex-wrap justify-end gap-2">
          <button type="button" className="btn btn-ghost" onClick={onClose} disabled={busy} data-testid="delete-account-cancel">
            Keep my account
          </button>
          <button
            type="button"
            onClick={submit}
            className="btn bg-destructive text-white disabled:opacity-50"
            disabled={!ready || busy}
            data-testid="delete-account-submit"
          >
            {busy ? "Deleting…" : "Delete my account"}
          </button>
        </div>
      </div>
    </div>
  );
}

DeleteAccountDialog.propTypes = {
  activePro: PropTypes.bool,
  proPeriodEnd: PropTypes.string,
  graceDays: PropTypes.number,
  busy: PropTypes.bool,
  error: PropTypes.string,
  onConfirm: PropTypes.func.isRequired,
  onClose: PropTypes.func.isRequired,
};

DeleteAccountDialog.defaultProps = {
  activePro: false,
  proPeriodEnd: null,
  graceDays: 7,
  busy: false,
  error: null,
};
