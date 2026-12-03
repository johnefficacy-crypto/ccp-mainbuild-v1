import React from "react";
import PropTypes from "prop-types";
import { InputField, SelectField } from "../../../shared/ui/core";
import { EXPERIENCE_SECTOR_OPTIONS } from "../../../lib/profileFields";
import {
  EMPLOYMENT_BASIS_OPTIONS, EXPERIENCE_TYPE_OPTIONS, ORGANISATION_KIND_OPTIONS, ROLE_LEVEL_OPTIONS, labelFor,
} from "../experienceOptions";
import { Grid, Section, SimpleList } from "./shared";

function TypedSelect({ label, field, options, value, onChange }) {
  return (
    <SelectField label={label} value={value || ""} onChange={(e) => onChange(field, e.target.value)}>
      <option value="">Not provided</option>
      {options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
    </SelectField>
  );
}
TypedSelect.propTypes = {
  label: PropTypes.string.isRequired, field: PropTypes.string.isRequired, options: PropTypes.array.isRequired,
  value: PropTypes.string, onChange: PropTypes.func.isRequired,
};

const clean = (exp) => Object.fromEntries(Object.entries(exp).map(([k, v]) => [k, v === "" ? null : v]));

export function describeExperience(r) {
  return [
    r.organization || "Not provided",
    r.role || "Not provided",
    labelFor(EXPERIENCE_TYPE_OPTIONS, r.experience_type) || r.sector || "Not provided",
    labelFor(ROLE_LEVEL_OPTIONS, r.role_level),
    labelFor(ORGANISATION_KIND_OPTIONS, r.organisation_kind),
    labelFor(EMPLOYMENT_BASIS_OPTIONS, r.employment_basis),
  ].filter(Boolean).join(" · ");
}

export default function ExperienceSection({ newExp, setNewExp, expRows, setExpRows }) {
  const setField = (k, v) => setNewExp({ ...newExp, [k]: v });
  return (
    <Section title="Work experience" helper="Notifications count only specific kinds of experience. Tag each job so it is counted correctly.">
      <Grid>
        <SelectField label="Sector" value={newExp.sector} onChange={(e) => setField("sector", e.target.value)}>
          <option value="">Not provided</option>
          {EXPERIENCE_SECTOR_OPTIONS.map((v) => <option key={v} value={v}>{v}</option>)}
        </SelectField>
        <InputField label="Role" value={newExp.role} onChange={(e) => setField("role", e.target.value)} />
        <InputField label="Organization" value={newExp.organization} onChange={(e) => setField("organization", e.target.value)} />
        <TypedSelect label="Type of work" field="experience_type" options={EXPERIENCE_TYPE_OPTIONS} value={newExp.experience_type} onChange={setField} />
        <TypedSelect label="Role level" field="role_level" options={ROLE_LEVEL_OPTIONS} value={newExp.role_level} onChange={setField} />
        <TypedSelect label="Organisation type" field="organisation_kind" options={ORGANISATION_KIND_OPTIONS} value={newExp.organisation_kind} onChange={setField} />
        <TypedSelect label="Employment basis" field="employment_basis" options={EMPLOYMENT_BASIS_OPTIONS} value={newExp.employment_basis} onChange={setField} />
        <InputField label="Start date" type="date" value={newExp.start_date} onChange={(e) => setField("start_date", e.target.value)} />
        <InputField label="End date" type="date" value={newExp.end_date} onChange={(e) => setField("end_date", e.target.value)} helper="Leave empty if you work here now." />
      </Grid>
      <button
        type="button"
        className="btn btn-secondary"
        onClick={async () => {
          const { api } = await import("../../../lib/api");
          const r = await api.post("/api/profile/experience", clean(newExp));
          setExpRows((x) => [r.item, ...x]);
        }}
      >
        Add experience
      </button>
      <SimpleList
        rows={expRows}
        onDelete={async (id) => {
          const { api } = await import("../../../lib/api");
          await api.delete(`/api/profile/experience/${id}`);
          setExpRows((x) => x.filter((r) => r.id !== id));
        }}
        render={describeExperience}
      />
    </Section>
  );
}
ExperienceSection.propTypes = {
  newExp: PropTypes.object.isRequired, setNewExp: PropTypes.func.isRequired,
  expRows: PropTypes.array, setExpRows: PropTypes.func.isRequired,
};
