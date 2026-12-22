import React, { useCallback, useEffect, useState } from "react";
import { Eye, EyeOff, RotateCcw } from "lucide-react";
import { api, getApiErrorMessage } from "../../../lib/api";

// COMM-1 — community channels, learner-created ones included. Embedded in the
// Community Governance hub (not a destination of its own). An admin can hide a
// channel from learners or restore it; every write is audit-logged.

function fmt(iso) { if (!iso) return "—"; try { return new Date(iso).toLocaleDateString(); } catch { return String(iso); } }

function promptReason(msg) {
  const r = window.prompt(msg);
  if (!r || r.trim().length < 8) return null;
  return r.trim();
}

export default function ChannelsPanel() {
  const [items, setItems] = useState(null);
  const [statusFilter, setStatusFilter] = useState("");
  const [err, setErr] = useState(null);
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState(null);

  const load = useCallback(async () => {
    setBusy(true); setErr(null);
    try {
      const params = new URLSearchParams({ limit: "50" });
      if (statusFilter) params.set("status", statusFilter);
      setItems(await api.get(`/api/admin/community/channels?${params}`));
    } catch (e) { setErr(getApiErrorMessage(e)); } finally { setBusy(false); }
  }, [statusFilter]);

  useEffect(() => { load(); }, [load]);

  async function toggleHide(channel) {
    const unhide = channel.status === "hidden";
    const reason = promptReason(unhide ? "Reason to restore this channel? (≥8 chars)" : "Reason for hiding this channel? (≥8 chars)");
    if (!reason) { setStatus({ ok: false, message: "Reason ≥8 chars required." }); return; }
    try {
      const r = await api.post(`/api/admin/community/channels/${encodeURIComponent(channel.id)}/hide`, { reason, payload: unhide ? { unhide: true } : {} });
      setStatus({ ok: true, message: `${channel.name}: ${r.status}. audit_id=${r.audit_id}` });
      load();
    } catch (e) { setStatus({ ok: false, message: getApiErrorMessage(e) }); }
  }

  return (
    <section className="rounded-2xl border border-border bg-white/60 p-5 space-y-3" data-testid="admin-channels-panel">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h3 className="font-heading text-xl">Channels</h3>
          <p className="mt-1 text-sm text-muted-foreground">
            Learners can create channels. Hide one to remove it from every learner; owners can archive their own.
          </p>
        </div>
        <div className="flex gap-2 items-end">
          <label>
            <span className="block text-xs text-muted-foreground mb-1">Status</span>
            <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="px-2 py-1.5 text-sm border border-border/60 rounded bg-background" data-testid="channels-status-filter">
              <option value="">all</option>
              <option value="active">active</option>
              <option value="hidden">hidden</option>
              <option value="archived">archived</option>
            </select>
          </label>
          <button type="button" className="btn small" onClick={load} disabled={busy}><RotateCcw className="h-3 w-3" /> {busy ? "Loading…" : "Reload"}</button>
        </div>
      </div>

      {status ? <div className={`text-sm ${status.ok ? "text-emerald-700" : "text-red-700"}`} role="status" aria-live="polite">{status.message}</div> : null}
      {err ? <div className="text-sm text-red-700" role="alert">{err}</div> : null}

      {!items?.items?.length ? <div className="text-sm text-muted-foreground">{busy ? "Loading…" : "No channels."}</div> : (
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-left text-muted-foreground">
                <th scope="col" className="py-1 pr-3 font-medium">Channel</th>
                <th scope="col" className="py-1 pr-3 font-medium">Space</th>
                <th scope="col" className="py-1 pr-3 font-medium">Created by</th>
                <th scope="col" className="py-1 pr-3 font-medium">Created</th>
                <th scope="col" className="py-1 pr-3 font-medium">Status</th>
                <th scope="col" className="py-1 font-medium"><span className="sr-only">Actions</span></th>
              </tr>
            </thead>
            <tbody>
              {items.items.map((c) => (
                <tr key={c.id} className="border-t border-border/40" data-testid={`channel-row-${c.id}`}>
                  <td className="py-1.5 pr-3 font-medium">{c.name}</td>
                  <td className="py-1.5 pr-3">{c.space_name || "—"}</td>
                  <td className="py-1.5 pr-3">{c.created_by_name || (c.created_by ? <code className="font-mono">{c.created_by.slice(0, 8)}…</code> : "platform")}</td>
                  <td className="py-1.5 pr-3">{fmt(c.created_at)}</td>
                  <td className="py-1.5 pr-3">{c.status || "active"}</td>
                  <td className="py-1.5 text-right">
                    {c.status === "archived" ? null : (
                      <button type="button" className="btn small" onClick={() => toggleHide(c)} data-testid={`channel-hide-${c.id}`}>
                        {c.status === "hidden" ? <><Eye className="inline h-3 w-3" /> Restore</> : <><EyeOff className="inline h-3 w-3" /> Hide</>}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
