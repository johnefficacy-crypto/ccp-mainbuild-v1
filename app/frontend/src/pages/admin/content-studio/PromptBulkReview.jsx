/**
 * Bulk review for writing prompts (WRITE-BULK-1).
 *
 * Removes the clicking, not the judgement: the admin reads each prompt in the
 * queue (text, required words, word limits are shown inline), ticks the ones
 * they have judged, and applies one action to all of them. The server runs each
 * row through the same review/activate path as the single dialog, and reports
 * per row. A blocked activation is shown with its blockers — the verify stays.
 */
import React, { useEffect, useRef, useState } from "react";
import PropTypes from "prop-types";
import useApiAction from "../../../lib/hooks/useApiAction";
import { getApiErrorMessage } from "../../../lib/api";
import {
  contentStudioApi,
  BULK_ACTIONS,
  isValidReason,
  describeActivationBlocker,
} from "./contentStudioApi";

const DEFAULT_REASON = {
  verify_activate: "Read through in bulk review: clear, correct and on-syllabus.",
  verify: "Read through in bulk review: clear, correct and on-syllabus.",
  reject: "",
};

export function BulkActionBar({ count, canActivate, onAction, onClear, onSelectAllFiltered, selectAllLabel }) {
  return (
    <div
      role="toolbar"
      aria-label="Bulk review actions"
      data-testid="bulk-bar"
      style={{ display: "flex", flexWrap: "wrap", gap: 8, alignItems: "center", padding: "8px 10px", marginBottom: 10, border: "1px solid var(--line, #ddd)", borderRadius: 6, background: "var(--paper-dim, #f5f6f7)" }}
    >
      <strong style={{ fontSize: 13 }} data-testid="bulk-count">{count} selected</strong>
      {onSelectAllFiltered ? (
        <button type="button" className="btn small" onClick={onSelectAllFiltered} data-testid="bulk-select-all-filtered">
          {selectAllLabel}
        </button>
      ) : null}
      {count > 0 ? (
        <button type="button" className="btn small" onClick={onClear} data-testid="bulk-clear">Clear</button>
      ) : null}
      <span style={{ flex: 1 }} />
      {Object.entries(BULK_ACTIONS).map(([key, a]) => (a.needsActivate && !canActivate ? null : (
        <button
          key={key}
          type="button"
          className={`btn small${key === "reject" ? "" : " primary"}`}
          disabled={count === 0}
          onClick={() => onAction(key)}
          data-testid={`bulk-action-${key}`}
        >
          {a.label}
        </button>
      )))}
      {!canActivate ? (
        <span style={{ fontSize: 11, opacity: 0.7 }}>Activation needs content_studio.activate.</span>
      ) : null}
    </div>
  );
}
BulkActionBar.propTypes = {
  count: PropTypes.number.isRequired,
  canActivate: PropTypes.bool,
  onAction: PropTypes.func.isRequired,
  onClear: PropTypes.func.isRequired,
  onSelectAllFiltered: PropTypes.func,
  selectAllLabel: PropTypes.string,
};

function BulkResultSummary({ result, labels }) {
  const failures = (result.results || []).filter((r) => !r.ok);
  return (
    <div data-testid="bulk-result" role="status">
      <p style={{ fontSize: 13, margin: "0 0 8px" }} data-testid="bulk-result-summary">
        <strong>{result.succeeded}</strong> of {result.requested} done
        {result.failed ? <> · <strong>{result.failed}</strong> not done</> : null}.
      </p>
      {failures.length ? (
        <ul style={{ fontSize: 12, margin: 0, paddingLeft: 18, maxHeight: 260, overflowY: "auto" }} data-testid="bulk-result-failures">
          {failures.map((r) => (
            <li key={r.id} data-testid={`bulk-failure-${r.id}`} style={{ marginBottom: 4 }}>
              <span style={{ fontWeight: 600 }}>{labels[r.id] || r.id}</span>
              {" — "}
              {r.error === "not_activated"
                ? <>verified, not activated: {(r.blockers || []).map(describeActivationBlocker).join(" ")}</>
                : r.error === "not_found" ? "no longer exists." : r.error}
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}
BulkResultSummary.propTypes = {
  result: PropTypes.shape({
    requested: PropTypes.number,
    succeeded: PropTypes.number,
    failed: PropTypes.number,
    results: PropTypes.arrayOf(PropTypes.object),
  }).isRequired,
  labels: PropTypes.object.isRequired,
};

export function BulkConfirmDialog({ action, rows, onClose, onDone }) {
  const [reason, setReason] = useState(DEFAULT_REASON[action] || "");
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const { run, busy } = useApiAction();
  const dialogRef = useRef(null);
  const closeRef = useRef(onClose);
  closeRef.current = onClose;
  const label = BULK_ACTIONS[action]?.label || action;
  const labels = Object.fromEntries(rows.map((r) => [r.id, (r.prompt_text || "").slice(0, 80)]));

  useEffect(() => {
    const prevFocus = typeof document !== "undefined" ? document.activeElement : null;
    const first = dialogRef.current && dialogRef.current.querySelector("input, button");
    if (first) first.focus();
    const onKey = (e) => { if (e.key === "Escape") closeRef.current(); };
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("keydown", onKey);
      if (prevFocus && typeof prevFocus.focus === "function") prevFocus.focus();
    };
  }, []);

  const submit = async () => {
    if (!isValidReason(reason)) {
      setError("Reason must be 8–500 characters.");
      return;
    }
    setError("");
    const res = await run({
      action: () => contentStudioApi.bulkReviewPrompts({
        ids: rows.map((r) => r.id),
        action,
        reason: reason.trim(),
        expected_updated_at: Object.fromEntries(rows.map((r) => [r.id, r.updated_at])),
      }),
      errorMessage: " ",
    });
    if (res.ok) {
      setResult(res.data);
      onDone(res.data);
    } else if (res.error) {
      setError(getApiErrorMessage(res.error));
    }
  };

  return (
    <div
      style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.45)", zIndex: 100, display: "flex", alignItems: "center", justifyContent: "center" }}
      onClick={onClose}
      data-testid="bulk-dialog-overlay"
    >
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="bulk-dialog-title"
        onClick={(e) => e.stopPropagation()}
        style={{ width: "min(560px, 95vw)", maxHeight: "85vh", overflowY: "auto", background: "var(--paper, #fff)", borderRadius: 6, padding: "1.25rem", boxShadow: "0 4px 16px rgba(0,0,0,0.25)" }}
        data-testid="bulk-dialog"
      >
        <h2 id="bulk-dialog-title" style={{ fontSize: 15, fontWeight: 600, margin: "0 0 8px" }}>
          {result ? `${label}: result` : `${label} ${rows.length} prompt${rows.length === 1 ? "" : "s"}?`}
        </h2>

        {result ? (
          <>
            <BulkResultSummary result={result} labels={labels} />
            <div style={{ display: "flex", justifyContent: "flex-end", marginTop: 14 }}>
              <button type="button" className="btn primary" onClick={onClose} data-testid="bulk-done">Done</button>
            </div>
          </>
        ) : (
          <>
            <p style={{ fontSize: 13, margin: "0 0 10px" }} data-testid="bulk-confirm-text">
              {action === "verify_activate"
                ? "Each prompt is verified, then activated. A prompt the server can't activate stays verified and is listed with the reason."
                : action === "verify"
                  ? "Each prompt is verified. None is activated."
                  : "Each prompt is rejected. Rejected is final."}
              {" "}Only confirm for prompts you have read.
            </p>
            <label style={{ fontSize: 12, display: "block", marginBottom: 10 }}>
              Reason (required, 8–500 characters; recorded in the audit log for every prompt)
              <input className="input" value={reason} onChange={(e) => setReason(e.target.value)} data-testid="bulk-reason" />
            </label>
            {error && error.trim() ? (
              <div style={{ color: "var(--err, #c00)", fontSize: 12, marginBottom: 10 }} role="alert">{error}</div>
            ) : null}
            <div style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
              <button type="button" className="btn" onClick={onClose} disabled={busy}>Cancel</button>
              <button type="button" className="btn primary" onClick={submit} disabled={busy} data-testid="bulk-confirm">
                {busy ? "Working…" : `${label} ${rows.length}`}
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
BulkConfirmDialog.propTypes = {
  action: PropTypes.oneOf(Object.keys(BULK_ACTIONS)).isRequired,
  rows: PropTypes.arrayOf(PropTypes.shape({ id: PropTypes.string, updated_at: PropTypes.string })).isRequired,
  onClose: PropTypes.func.isRequired,
  onDone: PropTypes.func.isRequired,
};
