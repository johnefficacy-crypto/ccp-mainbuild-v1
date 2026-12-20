import { useCallback, useEffect, useState } from "react";
import { privacyApi, saveBlob } from "./privacyApi";

export const EXPORT_LIMIT_COPY = "You can download your data once every 24 hours.";
export const EXPORT_FAILED_COPY = "Couldn't prepare your download just now. Try again in a moment.";
export const DELETE_FAILED_COPY = "Couldn't schedule the deletion just now. Nothing has changed.";

function nextAllowed(e) {
  const at = e?.detail?.next_allowed_at;
  const date = at ? new Date(at) : null;
  if (!date || Number.isNaN(date.getTime())) return null;
  return date.toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
}

// PRIV-1 data-layer hook for Profile → "Your data": the export download, the
// deletion status (which carries whether paid Pro is active) and the delete
// request.
export default function useYourData({ onDeleted } = {}) {
  const [status, setStatus] = useState(null);
  const [exporting, setExporting] = useState(false);
  const [exportMessage, setExportMessage] = useState(null);
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState(null);

  useEffect(() => {
    let live = true;
    Promise.resolve()
      .then(() => privacyApi.deletionStatus())
      .then((data) => {
        if (live) setStatus(data);
      })
      .catch(() => {
        if (live) setStatus(null);
      });
    return () => {
      live = false;
    };
  }, []);

  const download = useCallback(async () => {
    setExporting(true);
    setExportMessage(null);
    try {
      const { blob, filename } = await privacyApi.downloadMyData();
      saveBlob(blob, filename || "career-copilot-data.zip");
      setExportMessage({ tone: "ok", text: "Your download has started." });
    } catch (e) {
      if (e?.status === 429) {
        const when = nextAllowed(e);
        setExportMessage({ tone: "info", text: when ? `${EXPORT_LIMIT_COPY} Next download: ${when}.` : EXPORT_LIMIT_COPY });
      } else {
        setExportMessage({ tone: "error", text: EXPORT_FAILED_COPY });
      }
    } finally {
      setExporting(false);
    }
  }, []);

  const requestDeletion = useCallback(
    async (confirm) => {
      setDeleting(true);
      setDeleteError(null);
      try {
        const result = await privacyApi.requestDeletion(confirm);
        await onDeleted?.(result);
        return true;
      } catch (e) {
        setDeleteError(e?.code === "staff_account" ? e.message : DELETE_FAILED_COPY);
        return false;
      } finally {
        setDeleting(false);
      }
    },
    [onDeleted],
  );

  return {
    activePro: Boolean(status?.active_pro),
    proPeriodEnd: status?.pro_period_end || null,
    graceDays: status?.grace_days || 7,
    exporting,
    exportMessage,
    download,
    deleting,
    deleteError,
    requestDeletion,
  };
}
