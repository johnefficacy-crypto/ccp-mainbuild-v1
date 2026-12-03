/**
 * Education-record form state <-> API payload (ELIG-1).
 * Mirrors EducationIn in app/backend/app/api/canonical.py: only the fields
 * for the chosen grading system are sent, and the result date matches the
 * result status.
 */
export const LEVEL_OPTIONS = [
  { value: "10th", label: "Class 10" },
  { value: "12th", label: "Class 12" },
  { value: "diploma", label: "Diploma" },
  { value: "graduation", label: "Graduation" },
  { value: "post_graduation", label: "Post-graduation" },
  { value: "phd", label: "PhD" },
];

export const GRADING_OPTIONS = [
  { value: "marks", label: "Marks" },
  { value: "cgpa", label: "CGPA" },
  { value: "percentage", label: "Percentage" },
];

export const EMPTY_RECORD = {
  level: "graduation", degree: "", stream: "", institution: "", university_name: "",
  graduation_year: "", grading_system: "marks", marks_obtained: "", marks_max: "",
  cgpa: "", cgpa_basis: "10", cgpa_formula_id: "", percentage: "",
  result_status: "declared", result_expected_date: "", result_declared_date: "",
};

const num = (v) => (v === "" || v === null || v === undefined ? null : Number(v));
const text = (v) => (typeof v === "string" && v.trim() ? v.trim() : null);

export function recordToForm(row) {
  const out = { ...EMPTY_RECORD };
  for (const key of Object.keys(EMPTY_RECORD)) {
    if (row[key] !== null && row[key] !== undefined) out[key] = String(row[key]);
  }
  if (!row.university_name && row.university) out.university_name = row.university;
  if (!row.grading_system) {
    out.grading_system = row.percentage != null ? "percentage" : row.cgpa != null ? "cgpa" : "marks";
  }
  return out;
}

/** `{payload}` or `{errors: {field: message}}`. */
export function formToPayload(form) {
  const errors = {};
  const gs = form.grading_system;
  const payload = {
    level: form.level,
    degree: text(form.degree),
    stream: text(form.stream),
    institution: text(form.institution),
    university_name: text(form.university_name),
    graduation_year: num(form.graduation_year),
    grading_system: gs,
    result_status: form.result_status,
  };
  if (!form.level) errors.level = "Choose a level.";
  if (payload.graduation_year !== null && !(payload.graduation_year >= 1950 && payload.graduation_year <= 2100)) {
    errors.graduation_year = "Enter a year between 1950 and 2100.";
  }
  if (gs === "marks") {
    payload.marks_obtained = num(form.marks_obtained);
    payload.marks_max = num(form.marks_max);
    if (payload.marks_obtained === null || payload.marks_obtained < 0) errors.marks_obtained = "Enter marks obtained.";
    if (payload.marks_max === null || payload.marks_max <= 0) errors.marks_max = "Enter maximum marks.";
    else if (payload.marks_obtained > payload.marks_max) errors.marks_obtained = "Marks obtained cannot exceed maximum marks.";
  } else if (gs === "cgpa") {
    payload.cgpa = num(form.cgpa);
    payload.cgpa_basis = num(form.cgpa_basis) ?? 10;
    payload.cgpa_formula_id = form.cgpa_formula_id || null;
    if (payload.cgpa === null || payload.cgpa < 0) errors.cgpa = "Enter your CGPA.";
    else if (payload.cgpa > payload.cgpa_basis) errors.cgpa = "CGPA cannot exceed the scale.";
  } else {
    payload.percentage = num(form.percentage);
    if (payload.percentage === null || payload.percentage < 0 || payload.percentage > 100) {
      errors.percentage = "Enter a percentage between 0 and 100.";
    }
  }
  if (form.result_status === "awaited") {
    payload.result_expected_date = form.result_expected_date || null;
  } else {
    payload.result_declared_date = form.result_declared_date || null;
  }
  return Object.keys(errors).length ? { errors } : { payload };
}

export function describeRecord(row) {
  const level = LEVEL_OPTIONS.find((o) => o.value === row.level)?.label || row.level || "Education";
  const what = [row.degree, row.stream].filter(Boolean).join(", ");
  let score = "";
  if (row.grading_system === "marks" && row.marks_max) score = `${row.marks_obtained}/${row.marks_max} marks`;
  else if (row.grading_system === "cgpa" && row.cgpa != null) score = `CGPA ${row.cgpa}/${row.cgpa_basis || 10}`;
  else if (row.percentage != null) score = `${row.percentage}%`;
  const result = row.result_status === "awaited" ? "result awaited" : "";
  return [level, what, row.graduation_year, score, result].filter(Boolean).join(" · ");
}
