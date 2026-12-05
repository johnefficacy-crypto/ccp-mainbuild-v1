import React, { useEffect, useState } from "react";
import PropTypes from "prop-types";
import { SelectField } from "../../../shared/ui/core";
import { getApiErrorMessage } from "../../../lib/api";
import { useLanguages } from "../hooks/useEligibilityProfile";

/* Languages (ELIG-UI-AUDIT L3, D21): read / write / speak, and the level up to
 * which it was studied as a subject. The list is saved whole. */

const FLAGS = [["can_read", "Read"], ["can_write", "Write"], ["can_speak", "Speak"]];

export default function LanguagesEditor({ options, apiClient = undefined }) {
  const store = useLanguages(apiClient ? { apiClient } : undefined);
  const [rows, setRows] = useState([]);
  const [adding, setAdding] = useState("");
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => { setRows((store.items || []).map((r) => ({ ...r }))); }, [store.items]);

  const labelOf = (list, v) => (list || []).find((o) => o.value === v)?.label || v;
  const chosen = new Set(rows.map((r) => r.language));
  const addable = (options.languages || []).filter((o) => !chosen.has(o.value));
  const change = (i, k, v) => { setRows((rs) => rs.map((r, j) => (j === i ? { ...r, [k]: v } : r))); setMsg(null); };

  async function save() {
    setSaving(true);
    setError(null);
    try {
      await store.save(rows.map((r) => ({
        language: r.language, can_read: r.can_read ?? null, can_write: r.can_write ?? null,
        can_speak: r.can_speak ?? null, studied_at_level: r.studied_at_level || null,
      })));
      setMsg("Languages saved.");
    } catch (err) {
      setError(getApiErrorMessage(err) || "Could not save languages.");
    } finally {
      setSaving(false);
    }
  }

  if (store.loading) return <p className="text-sm text-muted-foreground">Loading languages…</p>;
  if (store.error) return <p className="text-sm text-clay-700" role="alert">Languages could not be loaded right now.</p>;

  return (
    <fieldset id="elig-languages" className="space-y-2" data-testid="elig-languages" tabIndex={-1}>
      <legend className="text-sm font-medium">Languages</legend>
      {rows.length === 0 && <p className="text-xs text-muted-foreground">No languages added.</p>}
      <ul className="space-y-2">
        {rows.map((r, i) => (
          <li key={r.language} className="border rounded-lg px-3 py-2 text-sm space-y-2" data-testid={`elig-language-${r.language}`}>
            <div className="flex items-center justify-between gap-3">
              <span className="font-medium">{labelOf(options.languages, r.language)}</span>
              <button type="button" className="text-xs link-under" onClick={() => { setRows((rs) => rs.filter((_, j) => j !== i)); setMsg(null); }} aria-label={`Remove ${labelOf(options.languages, r.language)}`}>Remove</button>
            </div>
            <div className="flex flex-wrap items-center gap-4">
              {FLAGS.map(([k, l]) => (
                <label key={k} className="inline-flex items-center gap-1.5">
                  <input type="checkbox" checked={r[k] === true} onChange={(e) => change(i, k, e.target.checked)} />
                  {l}
                </label>
              ))}
              <label className="inline-flex items-center gap-1.5">
                Studied up to
                <select className="rounded-lg border border-border bg-background px-2 py-1 text-sm" value={r.studied_at_level || ""} onChange={(e) => change(i, "studied_at_level", e.target.value)} aria-label={`${labelOf(options.languages, r.language)} studied up to`}>
                  <option value="">Not studied / not provided</option>
                  {(options.language_levels || []).map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
                </select>
              </label>
            </div>
          </li>
        ))}
      </ul>
      <div className="flex flex-wrap items-end gap-3">
        <SelectField label="Add a language" value={adding} onChange={(e) => setAdding(e.target.value)} data-testid="elig-language-add-select">
          <option value="">Choose…</option>
          {addable.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
        </SelectField>
        <button type="button" className="btn btn-ghost" disabled={!adding} onClick={() => { setRows((rs) => [...rs, { language: adding }]); setAdding(""); setMsg(null); }} data-testid="elig-language-add">Add</button>
        <button type="button" className="btn btn-secondary" disabled={saving} onClick={save} data-testid="elig-languages-save">{saving ? "Saving…" : "Save languages"}</button>
        {msg && <span className="text-sm text-muted-foreground" role="status">{msg}</span>}
      </div>
      {error && <p role="alert" className="text-sm text-clay-700">{error}</p>}
    </fieldset>
  );
}

LanguagesEditor.propTypes = {
  options: PropTypes.shape({ languages: PropTypes.array, language_levels: PropTypes.array }).isRequired,
  apiClient: PropTypes.object,
};
