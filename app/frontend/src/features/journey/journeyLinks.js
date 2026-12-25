// JOURNEY-1: the page is read-only — every action is a link to a screen that
// already exists. One place builds those links so they cannot drift.
export const JOURNEY_PATH = "/app/study/journey";
export const PROGRESS_PATH = "/app/study/progress";
export const PLAN_PATH = "/app/study/plan";
export const REVISION_PATH = "/app/study/revision";
export const MOCKS_PATH = "/app/study/mocks";
export const PRICING_PATH = "/app/pricing";

export function roadmapSubjectHref(groupKey) {
  return groupKey ? `${PROGRESS_PATH}?subject=${encodeURIComponent(groupKey)}` : PROGRESS_PATH;
}

export function arrangeSubjectHref(subjectId) {
  return subjectId ? `${PLAN_PATH}?tab=arrange&subject_id=${encodeURIComponent(subjectId)}` : null;
}

export function arrangeTopicHref(topicId) {
  return `${PLAN_PATH}?tab=arrange&topic_id=${encodeURIComponent(topicId)}`;
}

export function topicHref(topicId) {
  return `/app/study/topics/${encodeURIComponent(topicId)}`;
}

const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;

function neglectedLabel({ name, days, started }) {
  if (days) return `Pick up ${name} — untouched for ${plural(days, "day")}`;
  // Studied, but with no dated activity to count from.
  return started ? `Pick up ${name}` : `Start ${name} — not started`;
}

// One server action → { label, to }. Unknown kinds give null and are skipped.
export function actionLink(action) {
  switch (action?.kind) {
    case "due_revision":
      return { label: `Revise ${plural(action.count, "item")} due today`, to: REVISION_PATH };
    case "neglected_subject":
      return {
        label: neglectedLabel(action),
        to: roadmapSubjectHref(action.group_key),
      };
    case "weak_topics":
      return {
        label:
          action.count > 1
            ? `Work on ${action.name} and ${plural(action.count - 1, "other weak topic")}`
            : `Work on ${action.name}`,
        to: topicHref(action.topic_id),
      };
    case "next_topic":
      return { label: `Next in your plan: ${action.name}`, to: arrangeTopicHref(action.topic_id) };
    case "take_mock":
      return {
        label: action.days ? `Take a mock — your last was ${action.days} days ago` : "Take your first mock",
        to: MOCKS_PATH,
      };
    default:
      return null;
  }
}

export function daysAgo(n) {
  if (n == null) return "Not started";
  if (n <= 0) return "Today";
  return n === 1 ? "Yesterday" : `${n} days ago`;
}

export function formatDay(iso) {
  if (!iso) return "";
  const d = new Date(`${iso}T00:00:00`);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
}

export function formatMonth(iso) {
  if (!iso) return "";
  const d = new Date(`${iso}T00:00:00`);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString("en-IN", { month: "short", year: "numeric" });
}

// JOURNEY-2: where a target date came from. An estimate is good to the month
// only, so its day is never shown.
export const isEstimate = (t) => t?.date_source === "estimate";

export const estimateText = (iso) => `Expected around ${formatMonth(iso)} — based on past years (estimate)`;

export function rangeText(start, end, estimated) {
  const fmt = estimated ? formatMonth : formatDay;
  return fmt(start) === fmt(end) ? fmt(start) : `${fmt(start)} – ${fmt(end)}`;
}

export const pct = (v) => (typeof v === "number" ? `${Math.round(v)}%` : "—");
