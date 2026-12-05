/**
 * One plain-language line per verified rule (ELIG-1). Display only: verdicts
 * come from the deterministic engine, never from this text.
 */
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export function formatIsoDate(iso) {
  const m = String(iso || "").match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (!m) return iso || "";
  return `${parseInt(m[3], 10)} ${MONTHS[parseInt(m[2], 10) - 1]} ${m[1]}`;
}

const LEVEL = { "10th": "Class 10", "12th": "Class 12", diploma: "a diploma", graduation: "graduation", post_graduation: "post-graduation", phd: "a PhD" };
const CAT = { sc: "SC", st: "ST", obc: "OBC", ews: "EWS", general: "General" };

export const RULE_TITLE = {
  age_min: "Minimum age", age_max: "Maximum age", dob_window: "Date of birth",
  age_relaxation: "Age relaxation", education_min_level: "Minimum qualification",
  min_percentage: "Minimum marks", marks_policy: "How marks are counted",
  discipline: "Discipline", certification: "Certification", qualification_combination: "Qualification",
  qualification_as_on: "Qualification held by", result_awaited_policy: "Final-year candidates",
  experience_min_years: "Experience", experience_requirement: "Experience",
  nationality: "Nationality", gender: "Gender", attempts_max: "Attempts",
  reserved_posts: "Reserved posts", application_limit: "Applications", stream_availability: "Availability",
  // ELIG-SCHEMA-2 (D16–D29): their wording comes from the server (plain_text).
  marital_status: "Marital status", subject_requirement: "Subjects", physical_standard: "Physical standard",
  medical_standard: "Medical standard", domicile: "Domicile", category_scheme: "Reservation categories",
  language_requirement: "Language", nationality_set: "Nationality", pwbd_suitability: "Suitable for PwBD",
  age_relaxation_policy: "Age relaxation",
};

const sentence = (text) => (/[.!?]$/.test(text) ? text : `${text}.`);

export function ruleSummary(rule) {
  // The server's own line for the rule types it words (ELIG-SCHEMA-2).
  if (rule.plain_text) return sentence(rule.plain_text);
  const v = rule.value_json || {};
  const n = rule.value_num;
  const t = rule.value_text;
  switch (rule.rule_type) {
    case "age_min": return `At least ${n} years old.`;
    case "age_max": return `At most ${n} years old.`;
    case "dob_window": return `Born between ${formatIsoDate(v.born_on_or_after)} and ${formatIsoDate(v.born_on_or_before)} (both inclusive)${v.age_as_on ? `; age counted as on ${formatIsoDate(v.age_as_on)}` : ""}.`;
    case "age_relaxation": {
      const who = v.kind === "category" ? CAT[v.category] || v.category : v.label || v.kind?.replace(/_/g, " ");
      return `${who}: upper age limit relaxed by ${v.years} year${v.years === 1 ? "" : "s"}${v.max_years ? ` (at most ${v.max_years} in total)` : ""}${v.requires_reserved_posts ? ", only for reserved posts" : ""}.`;
    }
    case "education_min_level": return `At least ${LEVEL[t] || t}.`;
    case "min_percentage": return `At least ${n}% in the qualifying degree.`;
    case "marks_policy": return [
      v.basis === "aggregate_all_semesters" ? "Aggregate of all semesters/years." : null,
      v.rounding === "truncate" ? "Percentages are truncated, never rounded up." : null,
      v.university_formula_first ? "CGPA is converted with your university's own formula first." : null,
    ].filter(Boolean).join(" ") || "As stated in the notification.";
    case "qualification_as_on": return `The qualification must be held on ${formatIsoDate(v.date)}.`;
    case "result_awaited_policy": return v.allowed ? "Final-year candidates may apply, with proof later." : "Final-year candidates may not apply.";
    case "experience_min_years": return `At least ${n} years of experience.`;
    case "experience_requirement": return `${v.kind === "desirable" ? "Desirable" : "Required"}: ${v.min_years} years of relevant experience${v.post_qualification ? " after the qualification" : ""}.`;
    case "nationality": return t === "indian" ? "Indian citizens." : t || "";
    case "attempts_max":
      if (n == null && String(t || "").trim().toLowerCase() === "unlimited") return "No limit on the number of attempts.";
      return `At most ${n} attempt${n === 1 ? "" : "s"}.`;
    case "application_limit": return v.max_posts ? `Apply for at most ${v.max_posts} post(s).` : `Apply for at most ${v.max_streams} stream(s).`;
    default: return t || (n != null ? String(n) : "");
  }
}

/** "Notification 2026, p. 5–6" */
export function sourceLabel(source) {
  if (!source) return "";
  const pages = source.page_start
    ? source.page_end && source.page_end !== source.page_start ? `pp. ${source.page_start}–${source.page_end}` : `p. ${source.page_start}`
    : "";
  return [source.document_title, pages].filter(Boolean).join(", ");
}
