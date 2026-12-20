/* Deep links from the eligibility page into the exact profile field
 * (ELIG-UI-AUDIT U1). `missing_inputs[].field` → profile section + field id.
 * Kept dependency-free so the eligibility page can import it cheaply. */

export const PROFILE_PATH = "/app/profile";

/** missing_inputs field → [profile section id, field element id or null]. */
const FIELD_TARGET = {
  date_of_birth: ["identity", null],
  gender: ["identity", null],
  category: ["reservation", null],
  pwbd_status: ["reservation", null],
  nationality: ["eligibility-details", "elig-nationality_status"],
  education: ["education", null],
  education_level: ["education", null],
  education_percentage: ["education", null],
  disciplines: ["education", null],
  qualification_details: ["education", null],
  result_declared_date: ["education", null],
  subjects: ["education", null],
  subject_marks: ["education", null],
  certifications: ["certifications", null],
  experience_details: ["experience", null],
  marital_status: ["eligibility-details", "elig-marital_status"],
  nationality_status: ["eligibility-details", "elig-nationality_status"],
  domicile_state: ["eligibility-details", "elig-domicile_state"],
  state_category: ["eligibility-details", "elig-state_category"],
  esm_service_details: ["eligibility-details", "elig-esm_service_years"],
  pwd_type: ["eligibility-details", "elig-pwd_type"],
  languages: ["eligibility-details", "elig-languages"],
  physical: ["eligibility-details", "elig-physical"],
  // PRIV-1: the privacy page links here ("Download my data", "Delete my account").
  your_data: ["your-data", null],
};

export function profileTarget(field) {
  const hit = FIELD_TARGET[field];
  return hit ? { section: hit[0], elementId: hit[1] } : null;
}

/** "/app/profile?field=marital_status" — or the bare profile path. */
export function profileFieldHref(field) {
  return FIELD_TARGET[field] ? `${PROFILE_PATH}?field=${encodeURIComponent(field)}` : PROFILE_PATH;
}
