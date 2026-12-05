import React, { useState } from "react";
import PropTypes from "prop-types";
import { InputField, SelectField, ErrorState, LoadingSkeleton } from "../../../shared/ui/core";
import useEducationRecords from "../hooks/useEducationRecords";
import { EMPTY_RECORD, GRADING_OPTIONS, LEVEL_OPTIONS, describeRecord, formToPayload, recordToForm } from "../educationRecord";
import { Grid } from "./shared";
import SubjectsEditor, { describeSubjects } from "./SubjectsEditor";
import { getApiErrorMessage } from "../../../lib/api";

function GradingRadio({ value, onChange, name }) {
  return (
    <fieldset>
      <legend className="text-sm font-medium mb-1">How is this result graded?</legend>
      <div className="flex flex-wrap gap-4" role="radiogroup">
        {GRADING_OPTIONS.map((o) => (
          <label key={o.value} className="inline-flex items-center gap-2 text-sm">
            <input type="radio" name={name} value={o.value} checked={value === o.value} onChange={() => onChange(o.value)} />
            {o.label}
          </label>
        ))}
      </div>
    </fieldset>
  );
}
GradingRadio.propTypes = { value: PropTypes.string, onChange: PropTypes.func.isRequired, name: PropTypes.string.isRequired };

export function EducationRecordForm({ initial, onSubmit, onCancel, searchFormulas, submitLabel }) {
  const [form, setForm] = useState(initial);
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState(null);
  const [formulas, setFormulas] = useState(null);
  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e && e.target ? e.target.value : e }));
  const idp = initial.__key || "new";

  const loadFormulas = async () => {
    try {
      setFormulas(await searchFormulas(form.university_name));
    } catch {
      setFormulas([]);
    }
  };

  const submit = async (e) => {
    e.preventDefault();
    const { payload, errors: errs } = formToPayload(form);
    setErrors(errs || {});
    if (errs) return;
    setSaving(true);
    setSaveError(null);
    try {
      await onSubmit(payload);
    } catch (err) {
      setSaveError(getApiErrorMessage(err) || "Could not save this record.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={submit} className="space-y-3 border rounded-xl p-3" aria-label="Education record">
      <Grid>
        <SelectField label="Level" value={form.level} onChange={set("level")} error={errors.level} required>
          {LEVEL_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
        </SelectField>
        <InputField label="Degree" value={form.degree} onChange={set("degree")} placeholder="e.g. B.Com" />
        <InputField label="Discipline" value={form.stream} onChange={set("stream")} placeholder="e.g. Commerce" />
        <InputField label="University" value={form.university_name} onChange={set("university_name")} />
        <InputField label="Institution" value={form.institution} onChange={set("institution")} />
        <InputField label="Passing year" inputMode="numeric" value={form.graduation_year} onChange={set("graduation_year")} error={errors.graduation_year} />
      </Grid>
      <GradingRadio name={`grading-${idp}`} value={form.grading_system} onChange={set("grading_system")} />
      <Grid>
        {form.grading_system === "marks" && (
          <>
            <InputField label="Marks obtained (all semesters)" inputMode="decimal" value={form.marks_obtained} onChange={set("marks_obtained")} error={errors.marks_obtained} required />
            <InputField label="Maximum marks" inputMode="decimal" value={form.marks_max} onChange={set("marks_max")} error={errors.marks_max} required />
          </>
        )}
        {form.grading_system === "cgpa" && (
          <>
            <InputField label="CGPA" inputMode="decimal" value={form.cgpa} onChange={set("cgpa")} error={errors.cgpa} required />
            <SelectField label="CGPA scale" value={form.cgpa_basis} onChange={set("cgpa_basis")}>
              <option value="10">Out of 10</option>
              <option value="7">Out of 7</option>
              <option value="4">Out of 4</option>
            </SelectField>
            <div className="md:col-span-2 space-y-2">
              <SelectField
                label="University conversion formula"
                value={form.cgpa_formula_id}
                onChange={set("cgpa_formula_id")}
                helper="Only formulas checked against the university's own notice are listed."
                onFocus={formulas === null ? loadFormulas : undefined}
              >
                <option value="">None / not sure</option>
                {(formulas || []).map((f) => (
                  <option key={f.id} value={f.id}>
                    {f.university_name} — CGPA × {f.multiplier}{Number(f.offset) ? ` ${Number(f.offset) < 0 ? "−" : "+"} ${Math.abs(Number(f.offset))}` : ""} (scale {f.scale_max})
                  </option>
                ))}
              </SelectField>
              {formulas !== null && formulas.length === 0 && (
                <p className="text-xs text-muted-foreground">No verified formula for this university yet.</p>
              )}
            </div>
          </>
        )}
        {form.grading_system === "percentage" && (
          <InputField label="Percentage" inputMode="decimal" value={form.percentage} onChange={set("percentage")} error={errors.percentage} required helper="As printed on your marksheet." />
        )}
      </Grid>
      <Grid>
        <SelectField label="Result" value={form.result_status} onChange={set("result_status")}>
          <option value="declared">Declared</option>
          <option value="awaited">Awaited (final year)</option>
        </SelectField>
        {form.result_status === "awaited" ? (
          <InputField label="Expected result date" type="date" value={form.result_expected_date} onChange={set("result_expected_date")} />
        ) : (
          <InputField label="Result declared on" type="date" value={form.result_declared_date} onChange={set("result_declared_date")} />
        )}
      </Grid>
      {saveError && <p role="alert" className="text-xs text-red-700">{saveError}</p>}
      <div className="flex gap-2">
        <button type="submit" className="btn btn-secondary" disabled={saving}>{saving ? "Saving…" : submitLabel}</button>
        {onCancel && <button type="button" className="btn btn-ghost" onClick={onCancel}>Cancel</button>}
      </div>
    </form>
  );
}
EducationRecordForm.propTypes = {
  initial: PropTypes.object.isRequired,
  onSubmit: PropTypes.func.isRequired,
  onCancel: PropTypes.func,
  searchFormulas: PropTypes.func.isRequired,
  submitLabel: PropTypes.string.isRequired,
};

export default function EducationRecordsEditor({ store }) {
  const own = useEducationRecords();
  const { items, loading, error, reload, create, update, updateSubjects, remove, searchFormulas } = store || own;
  const [editing, setEditing] = useState(null); // record id or "new"
  const [subjectsOf, setSubjectsOf] = useState(null); // record id

  if (loading) return <LoadingSkeleton />;
  if (error) return <ErrorState message={error} onRetry={reload} />;

  return (
    <div className="space-y-2">
      {items.length === 0 && editing !== "new" && (
        <p className="text-xs text-muted-foreground">No qualifications added yet. Add each one you hold, with marks as printed.</p>
      )}
      {items.map((row) => (editing === row.id ? (
        <EducationRecordForm
          key={row.id}
          initial={{ ...recordToForm(row), __key: row.id }}
          submitLabel="Save"
          searchFormulas={searchFormulas}
          onCancel={() => setEditing(null)}
          onSubmit={async (payload) => { await update(row.id, payload); setEditing(null); }}
        />
      ) : subjectsOf === row.id ? (
        <SubjectsEditor
          key={row.id}
          record={row}
          onCancel={() => setSubjectsOf(null)}
          onSave={async (body) => { await updateSubjects(row.id, body); setSubjectsOf(null); }}
        />
      ) : (
        <div key={row.id} className="flex items-center justify-between gap-3 border rounded-lg px-3 py-2 text-sm">
          <span>
            {describeRecord(row)}
            {describeSubjects(row) && <span className="block text-xs text-muted-foreground" data-testid={`subjects-summary-${row.id}`}>{describeSubjects(row)}</span>}
          </span>
          <span className="flex gap-3">
            <button type="button" className="text-xs link-under" onClick={() => setEditing(row.id)} aria-label={`Edit ${describeRecord(row)}`}>Edit</button>
            {updateSubjects && (
              <button type="button" className="text-xs link-under" onClick={() => setSubjectsOf(row.id)} aria-label={`Subjects and course duration for ${describeRecord(row)}`}>Subjects</button>
            )}
            <button type="button" className="text-xs link-under" onClick={() => remove(row.id)} aria-label={`Remove ${describeRecord(row)}`}>Remove</button>
          </span>
        </div>
      )))}
      {editing === "new" ? (
        <EducationRecordForm
          initial={{ ...EMPTY_RECORD }}
          submitLabel="Add qualification"
          searchFormulas={searchFormulas}
          onCancel={() => setEditing(null)}
          onSubmit={async (payload) => { await create(payload); setEditing(null); }}
        />
      ) : (
        <button type="button" className="btn btn-secondary" onClick={() => setEditing("new")}>Add qualification</button>
      )}
    </div>
  );
}
EducationRecordsEditor.propTypes = { store: PropTypes.object };
