import React, { useState } from "react";
import PropTypes from "prop-types";
import { InputField } from "../../../shared/ui/core";
import { getApiErrorMessage } from "../../../lib/api";
import { useEligibilityOptions } from "../hooks/useEligibilityProfile";

/* Subjects studied and course duration for ONE education record
 * (ELIG-UI-AUDIT L2, D17/D27). Subjects come only from the controlled list
 * (searchable, no free text); both may stay empty. */

export const MAX_SUBJECTS = 12;

export function durationError(value) {
  if (value === "" || value === null || value === undefined) return null;
  const n = Number(value);
  return n > 0 && n <= 10 ? null : "Enter the course length in years, above 0 and up to 10.";
}

export function describeSubjects(record, options) {
  const fallback = (v) => { const t = String(v).replace(/_/g, " "); return t.charAt(0).toUpperCase() + t.slice(1); };
  const label = (v) => (options || []).find((o) => o.value === v)?.label || fallback(v);
  const parts = [];
  if ((record.subjects || []).length) parts.push(`Subjects: ${record.subjects.map(label).join(", ")}`);
  if (record.duration_years != null) parts.push(`${Number(record.duration_years)}-year course`);
  return parts.join(" · ");
}

export default function SubjectsEditor({ record, onSave, onCancel, apiClient = undefined }) {
  const { options, loading, error } = useEligibilityOptions(apiClient ? { apiClient } : undefined);
  const [chosen, setChosen] = useState(record.subjects || []);
  const [duration, setDuration] = useState(record.duration_years == null ? "" : String(record.duration_years));
  const [query, setQuery] = useState("");
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState(null);

  if (loading) return <p className="text-sm text-muted-foreground">Loading subjects…</p>;
  if (error) return <p role="alert" className="text-sm text-clay-700">The subject list could not be loaded right now.</p>;

  const list = options?.subjects || [];
  const label = (v) => list.find((o) => o.value === v)?.label || v;
  const q = query.trim().toLowerCase();
  const matches = list.filter((o) => !chosen.includes(o.value) && (!q || o.label.toLowerCase().includes(q)));
  const full = chosen.length >= MAX_SUBJECTS;
  const dError = durationError(duration);

  async function save() {
    if (dError) return;
    setSaving(true);
    setSaveError(null);
    try {
      await onSave({ subjects: chosen, duration_years: duration === "" ? null : Number(duration) });
    } catch (err) {
      setSaveError(getApiErrorMessage(err) || "Could not save subjects.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-3 border rounded-xl p-3" data-testid={`subjects-editor-${record.id}`}>
      <div>
        <p className="text-sm font-medium">Subjects studied</p>
        {chosen.length === 0 ? (
          <p className="text-xs text-muted-foreground">None added.</p>
        ) : (
          <ul className="flex flex-wrap gap-2 mt-1" aria-label="Chosen subjects">
            {chosen.map((v) => (
              <li key={v}>
                <button type="button" className="px-3 py-1 rounded-full border border-clay-300 bg-clay-50 text-xs" onClick={() => setChosen((c) => c.filter((x) => x !== v))} aria-label={`Remove ${label(v)}`}>
                  {label(v)} ×
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
      <InputField label="Search subjects" value={query} onChange={(e) => setQuery(e.target.value)} disabled={full} helper={full ? `At most ${MAX_SUBJECTS} subjects.` : undefined} data-testid="subjects-search" />
      {!full && (
        <ul className="flex flex-wrap gap-2" aria-label="Subjects to add">
          {matches.map((o) => (
            <li key={o.value}>
              <button type="button" className="px-3 py-1 rounded-full border border-border text-xs" onClick={() => { setChosen((c) => [...c, o.value]); setQuery(""); }}>
                + {o.label}
              </button>
            </li>
          ))}
          {matches.length === 0 && <li className="text-xs text-muted-foreground">No subject on the list matches.</li>}
        </ul>
      )}
      <InputField label="Course duration (years)" inputMode="decimal" value={duration} onChange={(e) => setDuration(e.target.value)} error={dError} placeholder="e.g. 3" data-testid="subjects-duration" />
      {saveError && <p role="alert" className="text-xs text-red-700">{saveError}</p>}
      <div className="flex gap-2">
        <button type="button" className="btn btn-secondary" disabled={saving || Boolean(dError)} onClick={save} data-testid="subjects-save">{saving ? "Saving…" : "Save subjects"}</button>
        <button type="button" className="btn btn-ghost" onClick={onCancel}>Cancel</button>
      </div>
    </div>
  );
}

SubjectsEditor.propTypes = {
  record: PropTypes.shape({ id: PropTypes.string, subjects: PropTypes.array, duration_years: PropTypes.number }).isRequired,
  onSave: PropTypes.func.isRequired,
  onCancel: PropTypes.func.isRequired,
  apiClient: PropTypes.object,
};
