/**
 * MARKET-ADMIN-1 — mentors and sellers (profiles.is_instructor).
 * Add: look one user up by exact email or phone, then set their public name,
 * bio and photo. Remove is soft: listings stay and lose the instructor link.
 * Verification, suspension and payout holds stay on /admin/mentors.
 */
import React, { useCallback, useEffect, useState } from "react";
import PropTypes from "prop-types";
import { Link } from "react-router-dom";
import { Store } from "lucide-react";
import { api, getApiErrorMessage } from "../../lib/api";
import { EmptyState, LoadingSkeleton } from "../../shared/ui/core";
import { isHttpsUrl } from "./ListingForm";

const input = "rounded-md border border-border bg-white px-2 py-1.5 text-sm";
const TOPICS_MAX = 12;
const TOPIC_MAX_LEN = 40;

/** "Polity, essay ,polity" → ["Polity", "essay"] */
export function parseTopics(text) {
  const seen = new Set();
  return String(text || "").split(",").map((t) => t.trim().replace(/\s+/g, " ")).filter((t) => {
    if (!t || seen.has(t.toLowerCase())) return false;
    seen.add(t.toLowerCase());
    return true;
  });
}

export function AddMentorDialog({ person, onSaved, onCancel }) {
  const [query, setQuery] = useState("");
  const [found, setFound] = useState(person || null);
  const [name, setName] = useState(person?.full_name || "");
  const [bio, setBio] = useState(person?.instructor_bio || "");
  const [avatar, setAvatar] = useState(person?.avatar_url || "");
  const [topics, setTopics] = useState((person?.instructor_topics || []).join(", "));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const lookup = async (event) => {
    event.preventDefault();
    const value = query.trim();
    if (!value || busy) return;
    setBusy(true);
    setError("");
    try {
      const key = value.includes("@") ? "email" : "phone";
      const res = await api.get(`/api/admin/marketplace/providers/lookup?${key}=${encodeURIComponent(value)}`);
      setFound(res.user);
      setName(res.user.full_name || "");
      setBio(res.user.instructor_bio || "");
      setAvatar(res.user.avatar_url || "");
      setTopics((res.user.instructor_topics || []).join(", "));
    } catch (e) {
      setFound(null);
      setError(getApiErrorMessage(e) || "No user has that email or phone");
    } finally {
      setBusy(false);
    }
  };

  const avatarBad = avatar.trim() !== "" && !isHttpsUrl(avatar.trim());
  const topicList = parseTopics(topics);
  const topicsError = topicList.length > TOPICS_MAX
    ? `Add at most ${TOPICS_MAX} topics.`
    : topicList.some((t) => t.length > TOPIC_MAX_LEN) ? `Keep each topic to ${TOPIC_MAX_LEN} characters or fewer.` : "";
  const canSave = Boolean(found) && name.trim().length >= 2 && !avatarBad && !topicsError && !busy;

  const save = async (event) => {
    event.preventDefault();
    if (!canSave) return;
    setBusy(true);
    setError("");
    try {
      const res = await api.put(`/api/admin/marketplace/providers/${found.id}`, {
        full_name: name.trim(), instructor_bio: bio.trim(), avatar_url: avatar.trim(), is_instructor: true, instructor_topics: topicList,
      });
      onSaved(res?.provider || { ...found, full_name: name.trim(), instructor_bio: bio.trim(), avatar_url: avatar.trim(), is_instructor: true, instructor_topics: topicList });
    } catch (e) {
      setError(getApiErrorMessage(e) || "Could not save");
    } finally {
      setBusy(false);
    }
  };

  const title = person ? "Edit mentor / seller" : "Add mentor / seller";
  return (
    <div role="dialog" aria-modal="false" aria-labelledby="am-heading" className="grid gap-3 rounded-xl border border-[#D9C7A7] bg-[#FBF8F2] p-4" data-testid="add-mentor-dialog">
      <h2 id="am-heading" className="font-heading text-xl font-semibold">{title}</h2>
      {!person ? (
        <form onSubmit={lookup} className="grid gap-1" noValidate>
          <label htmlFor="am-query" className="text-xs font-semibold">Their account email or phone number</label>
          <div className="flex gap-2">
            <input id="am-query" type="text" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="name@example.com or +9198…" className={`${input} flex-1`} data-testid="am-query" />
            <button type="submit" className="btn btn-ghost text-xs" disabled={busy || !query.trim()} data-testid="am-lookup">Find</button>
          </div>
          <span className="text-xs text-muted-foreground">Exact match only. They must already have a Career Copilot account.</span>
        </form>
      ) : null}
      {found ? (
        <form onSubmit={save} className="grid gap-3" noValidate data-testid="am-details">
          <div className="text-xs text-muted-foreground" data-testid="am-found">
            {found.email || found.id}{found.is_instructor && !person ? " · already a mentor / seller" : ""}
          </div>
          <div className="grid gap-1">
            <label htmlFor="am-name" className="text-xs font-semibold">Display name</label>
            <input id="am-name" type="text" value={name} onChange={(e) => setName(e.target.value)} maxLength={200} required className={input} data-testid="am-name" />
          </div>
          <div className="grid gap-1">
            <label htmlFor="am-bio" className="text-xs font-semibold">Bio</label>
            <textarea id="am-bio" value={bio} onChange={(e) => setBio(e.target.value)} rows={3} maxLength={4000} className={input} data-testid="am-bio" />
          </div>
          <div className="grid gap-1">
            <label htmlFor="am-topics" className="text-xs font-semibold">Topics they teach</label>
            <input id="am-topics" type="text" value={topics} onChange={(e) => setTopics(e.target.value)} placeholder="Polity, Essay, CSAT" aria-invalid={Boolean(topicsError) || undefined} aria-describedby="am-topics-hint" className={input} data-testid="am-topics" />
            {topicsError
              ? <span id="am-topics-hint" role="alert" className="text-xs text-rose-700" data-testid="am-topics-error">{topicsError}</span>
              : <span id="am-topics-hint" className="text-xs text-muted-foreground">Separate topics with commas. Up to {TOPICS_MAX}.</span>}
          </div>
          <div className="grid gap-1">
            <label htmlFor="am-avatar" className="text-xs font-semibold">Photo link</label>
            <input id="am-avatar" type="url" value={avatar} onChange={(e) => setAvatar(e.target.value)} placeholder="https://…" aria-invalid={avatarBad || undefined} className={input} data-testid="am-avatar" />
            {avatarBad ? <span role="alert" className="text-xs text-rose-700" data-testid="am-avatar-error">Photo link must start with https://</span> : null}
          </div>
          <div className="flex gap-2">
            <button type="submit" className="btn btn-primary text-xs" disabled={!canSave} data-testid="am-save">
              {busy ? "Saving…" : person ? "Save changes" : "Make mentor / seller"}
            </button>
            <button type="button" className="btn btn-ghost text-xs" onClick={onCancel} data-testid="am-cancel">Cancel</button>
          </div>
        </form>
      ) : (
        <div><button type="button" className="btn btn-ghost text-xs" onClick={onCancel} data-testid="am-cancel">Cancel</button></div>
      )}
      {error ? <div role="alert" className="text-xs text-rose-700" data-testid="am-error">{error}</div> : null}
    </div>
  );
}

AddMentorDialog.propTypes = {
  person: PropTypes.shape({
    id: PropTypes.string.isRequired,
    full_name: PropTypes.string,
    email: PropTypes.string,
    instructor_bio: PropTypes.string,
    avatar_url: PropTypes.string,
    instructor_topics: PropTypes.arrayOf(PropTypes.string),
  }),
  onSaved: PropTypes.func.isRequired,
  onCancel: PropTypes.func.isRequired,
};

export default function ProvidersPanel() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [dialog, setDialog] = useState(null); // null | "add" | provider row

  const refresh = useCallback(() => {
    setLoading(true);
    api.get("/api/admin/marketplace/providers")
      .then((d) => setItems(Array.isArray(d?.items) ? d.items : []))
      .catch((e) => setError(getApiErrorMessage(e)))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  const remove = async (p) => {
    if (!window.confirm(`Remove ${p.full_name || "this person"} as a mentor / seller? Their listings stay but will no longer show them as the instructor.`)) return;
    setError("");
    setNotice("");
    try {
      const res = await api.post(`/api/admin/marketplace/providers/${p.id}/remove`, {});
      const n = Number(res?.listings_unlinked || 0);
      setNotice(`${p.full_name || "They"} is no longer a mentor / seller. ${n} listing${n === 1 ? "" : "s"} unlinked.`);
      refresh();
    } catch (e) {
      setError(getApiErrorMessage(e));
    }
  };

  return (
    <section className="soft-card rounded-2xl p-5 space-y-3" data-testid="mkt-tab-content-providers">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs text-muted-foreground">
          People who can be named as the instructor on a listing. Verify, suspend or hold payouts in{" "}
          <Link to="/admin/mentors" className="link-under">Mentor verification</Link>.
        </p>
        <button type="button" className="btn btn-primary text-xs" onClick={() => { setNotice(""); setDialog("add"); }} data-testid="add-mentor-btn">
          Add mentor / seller
        </button>
      </div>
      {dialog ? (
        <AddMentorDialog
          key={dialog === "add" ? "add" : dialog.id}
          person={dialog === "add" ? undefined : dialog}
          onCancel={() => setDialog(null)}
          onSaved={(saved) => {
            setDialog(null);
            setNotice(`${saved.full_name || "Saved"} is a mentor / seller.`);
            refresh();
          }}
        />
      ) : null}
      {notice ? <div role="status" className="text-xs text-emerald-800" data-testid="providers-notice">{notice}</div> : null}
      {error ? <div role="alert" className="text-xs text-rose-700" data-testid="providers-error">{error}</div> : null}
      {loading ? <LoadingSkeleton variant="rows" /> : null}
      {!loading && !items.length ? (
        <EmptyState icon={Store} title="No mentors or sellers yet" description="Add one by their account email or phone number." />
      ) : null}
      <div className="grid gap-2">
        {items.map((p) => (
          <div key={p.id} className="rounded-xl border border-border bg-white/60 p-3 flex flex-wrap items-start justify-between gap-2" data-testid={`provider-${p.id}`}>
            <div className="min-w-0">
              <div className="font-semibold">{p.full_name || "Unnamed"}</div>
              {p.email ? <div className="text-xs text-muted-foreground">{p.email}</div> : null}
              <div className="text-xs text-muted-foreground">{p.instructor_bio?.slice(0, 200) || "No bio yet"}</div>
              {(p.instructor_topics || []).length ? (
                <ul className="mt-1 flex flex-wrap gap-1" data-testid={`provider-topics-${p.id}`}>
                  {p.instructor_topics.map((t) => <li key={t} className="rounded-full border border-[#D9C7A7] bg-white px-2 py-0.5 text-[11px]">{t}</li>)}
                </ul>
              ) : null}
            </div>
            <div className="flex gap-2">
              <button type="button" className="btn btn-ghost text-xs" onClick={() => { setNotice(""); setDialog(p); }} data-testid={`provider-edit-${p.id}`}>Edit</button>
              <button type="button" className="btn btn-ghost text-xs" onClick={() => remove(p)} data-testid={`provider-remove-${p.id}`}>Remove as mentor</button>
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
