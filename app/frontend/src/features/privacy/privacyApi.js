import { api, apiDownload } from "../../lib/api";

// PRIV-1: the learner's own data. One module so no component calls fetch.
export const CONFIRM_TEXT = "DELETE";

export const privacyApi = {
  downloadMyData: () => apiDownload("/api/me/export"),
  deletionStatus: () => api.get("/api/me/delete"),
  requestDeletion: (confirm) => api.post("/api/me/delete", { confirm }),
  cancelDeletion: () => api.post("/api/me/delete/cancel"),
  keepDeletion: () => api.post("/api/me/delete/relock"),
  // Public. Lets the owner of an account scheduled for deletion sign in for
  // a few minutes to cancel. Always answers { ok: true }.
  openReauthWindow: ({ phone, email }) =>
    api.post("/api/account/deletion/reauth", { phone: phone || null, email: email || null }),
};

export function formatDeletionDate(value) {
  if (!value) return null;
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return null;
  return date.toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" });
}

// Hand a Blob to the browser as a file download.
export function saveBlob(blob, filename) {
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
}
