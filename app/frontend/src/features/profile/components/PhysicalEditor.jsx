import React, { useEffect, useState } from "react";
import PropTypes from "prop-types";
import { InputField } from "../../../shared/ui/core";
import { getApiErrorMessage } from "../../../lib/api";
import { usePhysicalMeasurements } from "../hooks/useEligibilityProfile";
import { Grid } from "./shared";

/* Physical measurements (ELIG-UI-AUDIT L3, D18). Optional; used only to show
 * how you compare with a published physical standard, never to decide a
 * verdict. "Remove" deletes them through the API (U3). */

export const PHYSICAL_NOTE = "Used only to check physical standards for exams that have them.";

const FIELDS = [
  ["height_cm", "Height (cm)", 250], ["chest_cm", "Chest (cm)", 200],
  ["chest_expanded_cm", "Chest expanded (cm)", 220], ["weight_kg", "Weight (kg)", 300],
];

const toDraft = (item) => Object.fromEntries(FIELDS.map(([k]) => [k, item?.[k] == null ? "" : String(item[k])]));

export function physicalErrors(draft) {
  const errors = {};
  for (const [k, , max] of FIELDS) {
    if (draft[k] === "") continue;
    const n = Number(draft[k]);
    if (!(n > 0 && n <= max)) errors[k] = `Enter a value above 0 and up to ${max}.`;
  }
  if (!errors.chest_cm && !errors.chest_expanded_cm && draft.chest_cm !== "" && draft.chest_expanded_cm !== ""
      && Number(draft.chest_expanded_cm) < Number(draft.chest_cm)) {
    errors.chest_expanded_cm = "Expanded chest cannot be less than chest.";
  }
  return errors;
}

export default function PhysicalEditor({ apiClient = undefined }) {
  const store = usePhysicalMeasurements(apiClient ? { apiClient } : undefined);
  const [draft, setDraft] = useState(toDraft(null));
  const [touched, setTouched] = useState(false);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => { setDraft(toDraft(store.item)); }, [store.item]);

  if (store.loading) return <p className="text-sm text-muted-foreground">Loading measurements…</p>;
  if (store.error) return <p className="text-sm text-clay-700" role="alert">Measurements could not be loaded right now.</p>;

  const errors = touched ? physicalErrors(draft) : {};
  const hasSaved = FIELDS.some(([k]) => store.item?.[k] != null);

  async function run(fn, done) {
    setSaving(true);
    setError(null);
    setMsg(null);
    try {
      await fn();
      setMsg(done);
      setTouched(false);
    } catch (err) {
      setError(getApiErrorMessage(err) || "Could not save measurements.");
    } finally {
      setSaving(false);
    }
  }

  function save() {
    setTouched(true);
    if (Object.keys(physicalErrors(draft)).length) return;
    const values = Object.fromEntries(FIELDS.map(([k]) => [k, draft[k] === "" ? null : Number(draft[k])]));
    run(() => store.save(values), "Measurements saved.");
  }

  return (
    <fieldset id="elig-physical" className="space-y-2" data-testid="elig-physical" tabIndex={-1}>
      <legend className="text-sm font-medium">Physical measurements</legend>
      <p className="text-xs text-muted-foreground" data-testid="elig-physical-note">{PHYSICAL_NOTE}</p>
      <Grid>
        {FIELDS.map(([k, label]) => (
          <InputField
            key={k}
            id={`elig-${k}`}
            label={label}
            inputMode="decimal"
            value={draft[k]}
            onChange={(e) => { setDraft((d) => ({ ...d, [k]: e.target.value })); setTouched(true); setMsg(null); }}
            error={errors[k]}
          />
        ))}
      </Grid>
      {error && <p role="alert" className="text-sm text-clay-700" data-testid="elig-physical-error">{error}</p>}
      <div className="flex items-center gap-3">
        <button type="button" className="btn btn-secondary" disabled={saving} onClick={save} data-testid="elig-physical-save">{saving ? "Saving…" : "Save measurements"}</button>
        {hasSaved && (
          <button type="button" className="btn btn-ghost" disabled={saving} onClick={() => run(store.remove, "Measurements removed.")} data-testid="elig-physical-remove">Remove measurements</button>
        )}
        {msg && <span className="text-sm text-muted-foreground" role="status">{msg}</span>}
      </div>
    </fieldset>
  );
}

PhysicalEditor.propTypes = { apiClient: PropTypes.object };
