/**
 * Wording for the personal eligibility page (ELIG-UI-1). Display only: every
 * number, date and verdict comes from the requirements endpoint; nothing here
 * decides or recomputes one.
 */
import { formatIsoDate } from "./ruleText";

export const STATUS_LABEL = {
  eligible: "You are eligible",
  conditional: "Eligible if one thing checks out",
  not_eligible: "Not eligible",
  unknown: "Can't tell yet",
};
export const STATUS_SHORT = {
  eligible: "Eligible", conditional: "Needs a check", not_eligible: "Not eligible", unknown: "Can't tell yet",
};
// ELIG-UI-2 (B4): while a newer notification is out and not yet checked, the
// answer comes from the previous one and is never stated as plain
// "eligible" / "not eligible".
export const PENDING_STATUS_LABEL = { ...STATUS_LABEL, eligible: "Likely eligible", not_eligible: "Likely not eligible" };
export const PENDING_STATUS_SHORT = { ...STATUS_SHORT, eligible: "Likely eligible", not_eligible: "Likely not eligible" };

export function pendingCycleText(pending, governingName) {
  const date = pending.notification_date ? ` (${formatIsoDate(pending.notification_date)})` : "";
  return `${pending.cycle_name || "A new"} notification is out${date}. We're checking it — until then, this answer is based on the ${governingName || "previous"} notification.`;
}

export const STATUS_TONE = { eligible: "sage", conditional: "amber", not_eligible: "outline", unknown: "outline" };

const LEVEL = {
  "10th": "Class 10", "12th": "Class 12", diploma: "Diploma", graduation: "Graduation",
  post_graduation: "Post-graduation", phd: "PhD",
};

export function levelLabel(level) {
  return LEVEL[level] || (level ? String(level).replace(/_/g, " ") : "Qualification");
}

function titleCase(text) {
  return String(text).replace(/\b[a-z]/g, (c) => c.toUpperCase());
}

/** "Graduation in Economics or Finance" */
export function pathTitle(path) {
  const subjects = (path.disciplines || []).map(titleCase);
  const certs = (path.certifications || []).map((c) => String(c).toUpperCase());
  let title = path.level ? levelLabel(path.level) : certs.length ? "" : "Qualification";
  if (subjects.length) title += ` in ${subjects.join(" or ")}`;
  if (certs.length) title += `${title ? " with " : ""}${certs.join(" or ")}`;
  return title;
}

/** "Para 4(a) · p. 3" */
export function sourceRef(source) {
  if (!source) return "";
  const pages = source.page_start
    ? source.page_end && source.page_end !== source.page_start ? `pp. ${source.page_start}–${source.page_end}` : `p. ${source.page_start}`
    : "";
  return [source.clause_ref, pages].filter(Boolean).join(" · ");
}

/** In-app viewer link for a rule's page and quote; null when the rule has no document. */
export function notificationHref(slug, source) {
  if (!slug || !source || !source.document_id) return null;
  const params = new URLSearchParams();
  if (source.page_start) params.set("page", String(source.page_start));
  if (source.quote) params.set("q", source.quote);
  const qs = params.toString();
  return `/app/exams/${encodeURIComponent(slug)}/notification/${encodeURIComponent(source.document_id)}${qs ? `?${qs}` : ""}`;
}

export function bornOnOrAfter(iso) {
  return iso ? `Born on or after ${formatIsoDate(iso)}` : "";
}

export function attemptsText(attempts) {
  if (!attempts) return "No limit stated";
  if (!attempts.known) return "Depends on your category";
  if (attempts.unlimited) return "No limit";
  return `${attempts.limit} attempt${attempts.limit === 1 ? "" : "s"}`;
}

export function yearsText(n) {
  return `${n} year${n === 1 ? "" : "s"}`;
}

const CATEGORY = { general: "General", ews: "EWS", obc: "OBC", sc: "SC", st: "ST" };
export function categoryLabel(key) {
  return CATEGORY[key] || key || "";
}
