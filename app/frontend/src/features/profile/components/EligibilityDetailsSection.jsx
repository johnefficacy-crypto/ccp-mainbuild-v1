import React, { useEffect, useMemo, useState } from "react";
import PropTypes from "prop-types";
import { InputField, SelectField } from "../../../shared/ui/core";
import { getApiErrorDetail, getApiErrorMessage } from "../../../lib/api";
import { useEligibilityDetails, useEligibilityOptions } from "../hooks/useEligibilityProfile";
import LanguagesEditor from "./LanguagesEditor";
import PhysicalEditor from "./PhysicalEditor";
import { Grid } from "./shared";

/* Profile "Eligibility details" (ELIG-UI-AUDIT L1/L3). Facts a few exams ask
 * about; never required at onboarding. Lists come from the API (U2); writes go
 * through the data-layer hooks (SEC-FIX-1). Fields appear only where they can
 * matter (U5). Buttons, not a nested <form>: the profile page is one form. */

export const PWBD_NOTE = "Used only to check which posts are identified as suitable for your disability.";

const FIELDS = ["marital_status", "nationality_status", "domicile_state", "state_category",
  "esm_service_years", "esm_release_mode", "pwd_type"];

const NO_ITEM = {};
const toDraft = (item) => Object.fromEntries(FIELDS.map((k) => [k, item?.[k] == null ? "" : String(item[k])]));

function Options({ list }) {
  return (
    <>
      <option value="">Not provided</option>
      {(list || []).map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
    </>
  );
}
Options.propTypes = { list: PropTypes.array };

/** Only the changed, visible fields; "" is sent as null (clears it). */
export function detailsPatch(draft, item, visible) {
  const patch = {};
  for (const k of FIELDS) {
    if (!visible[k]) continue;
    const before = item?.[k] == null ? "" : String(item[k]);
    if (draft[k] === before) continue;
    if (k === "esm_service_years") patch[k] = draft[k] === "" ? null : Number(draft[k]);
    else patch[k] = draft[k] === "" ? null : draft[k];
  }
  return patch;
}

export default function EligibilityDetailsSection({ exServiceman = false, pwbd = false, onCategoryRequired = null, apiClient = undefined }) {
  const opts = useEligibilityOptions(apiClient ? { apiClient } : undefined);
  const details = useEligibilityDetails(apiClient ? { apiClient } : undefined);
  const [draft, setDraft] = useState(toDraft({}));
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState(null);
  const [error, setError] = useState(null);

  const item = details.item || NO_ITEM;
  useEffect(() => { setDraft(toDraft(item)); }, [item]);

  const options = opts.options || {};
  const schemes = options.state_schemes || {};
  const stateCategories = schemes[draft.domicile_state] || null;
  const visible = useMemo(() => ({
    marital_status: true, nationality_status: true, domicile_state: true,
    state_category: Boolean(stateCategories), esm_service_years: exServiceman, esm_release_mode: exServiceman,
    pwd_type: pwbd,
  }), [stateCategories, exServiceman, pwbd]);

  if (opts.loading || details.loading) return <p className="text-sm text-muted-foreground" data-testid="elig-details-loading">Loading…</p>;
  if (opts.error || details.error) {
    return <p className="text-sm text-clay-700" role="alert" data-testid="elig-details-load-error">Eligibility details could not be loaded right now.</p>;
  }

  const set = (k) => (e) => { setDraft((d) => ({ ...d, [k]: e.target.value })); setMsg(null); };
  const years = draft.esm_service_years;
  const yearsError = visible.esm_service_years && years !== "" && !(Number(years) >= 0 && Number(years) <= 60)
    ? "Enter years of service between 0 and 60." : null;
  const patch = detailsPatch(draft, item, visible);
  const dirty = Object.keys(patch).length > 0;

  async function send(body, done) {
    setSaving(true);
    setError(null);
    setMsg(null);
    try {
      await details.save(body);
      setMsg(done);
    } catch (err) {
      const detail = getApiErrorDetail(err);
      setError(detail && detail.error === "category_required"
        ? { categoryRequired: true }
        : { text: getApiErrorMessage(err) || "Could not save. Try again." });
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-5" data-testid="elig-details">
      <p className="text-xs text-muted-foreground">Some exams ask about these. Add them when an exam you follow needs them — none is required.</p>

      <Grid>
        <SelectField id="elig-marital_status" label="Marital status" value={draft.marital_status} onChange={set("marital_status")}>
          <Options list={options.marital_statuses} />
        </SelectField>
        <SelectField id="elig-nationality_status" label="Nationality" value={draft.nationality_status} onChange={set("nationality_status")}>
          <Options list={options.nationality_statuses} />
        </SelectField>
        <SelectField id="elig-domicile_state" label="State of domicile" value={draft.domicile_state} onChange={set("domicile_state")}>
          <Options list={options.states} />
        </SelectField>
        {visible.state_category && (
          <SelectField
            id="elig-state_category"
            label="State reservation category"
            helper="Your category under this state's own reservation list."
            value={draft.state_category}
            onChange={set("state_category")}
            data-testid="elig-state-category"
          >
            <Options list={stateCategories} />
          </SelectField>
        )}
      </Grid>

      {visible.esm_service_years && (
        <fieldset className="space-y-2" data-testid="elig-esm">
          <legend className="text-sm font-medium">Ex-serviceman details</legend>
          <Grid>
            <InputField id="elig-esm_service_years" label="Years of service in the armed forces" inputMode="decimal" value={draft.esm_service_years} onChange={set("esm_service_years")} error={yearsError} />
            <SelectField id="elig-esm_release_mode" label="How you were released" value={draft.esm_release_mode} onChange={set("esm_release_mode")}>
              <Options list={options.esm_release_modes} />
            </SelectField>
          </Grid>
        </fieldset>
      )}

      {visible.pwd_type && (
        <fieldset className="space-y-1" data-testid="elig-pwbd">
          <legend className="text-sm font-medium">Type of disability</legend>
          <SelectField id="elig-pwd_type" label="Type (RPwD Act, 2016)" value={draft.pwd_type} onChange={set("pwd_type")}>
            <Options list={options.pwbd_types} />
          </SelectField>
          <p className="text-xs text-muted-foreground" data-testid="elig-pwbd-note">{PWBD_NOTE}</p>
          {item.pwd_type && (
            <button type="button" className="text-xs link-under" disabled={saving} onClick={() => send({ pwd_type: null }, "Type of disability removed.")} data-testid="elig-pwbd-remove">
              Remove type of disability
            </button>
          )}
        </fieldset>
      )}

      {error?.categoryRequired && (
        <p role="alert" className="text-sm text-clay-700" data-testid="elig-category-required">
          Save your category first, in Reservation &amp; domicile.{" "}
          {onCategoryRequired && <button type="button" className="link-under" onClick={onCategoryRequired}>Go to category</button>}
        </p>
      )}
      {error?.text && <p role="alert" className="text-sm text-clay-700" data-testid="elig-details-error">{error.text}</p>}
      <div className="flex items-center gap-3">
        <button type="button" className="btn btn-secondary" disabled={!dirty || saving || Boolean(yearsError)} onClick={() => send(patch, "Eligibility details saved.")} data-testid="elig-details-save">
          {saving ? "Saving…" : "Save eligibility details"}
        </button>
        {msg && <span className="text-sm text-muted-foreground" role="status">{msg}</span>}
      </div>

      <LanguagesEditor options={options} apiClient={apiClient} />
      <PhysicalEditor apiClient={apiClient} />
    </div>
  );
}

EligibilityDetailsSection.propTypes = {
  exServiceman: PropTypes.bool,
  pwbd: PropTypes.bool,
  onCategoryRequired: PropTypes.func,
  apiClient: PropTypes.shape({ get: PropTypes.func, put: PropTypes.func }),
};
