// PLANDAY-1 — pure helpers that turn today's ordered blocks into something
// that reads as a day. Nothing here re-orders, persists or invents data:
// sittings and subject groups are a visual grouping of the order the planner
// already produced.

export const MAX_SITTINGS = 3;
export const SITTING_LABELS = ["First sitting", "Second sitting", "Third sitting"];
export const NO_SUBJECT_LABEL = "Other";

// Minutes for one block, or null when the payload carries none. Null is not
// zero: callers omit the figure instead of printing "0 min".
export function taskMinutes(task) {
  const raw = task?.planned_minutes ?? task?.duration_mins ?? task?.duration;
  const n = Number(raw);
  return Number.isFinite(n) && n > 0 ? n : null;
}

export function totalMinutes(tasks) {
  return (tasks || []).reduce((sum, t) => sum + (taskMinutes(t) || 0), 0);
}

export function formatMinutes(total) {
  const mins = Math.round(Number(total) || 0);
  if (mins <= 0) return "";
  const h = Math.floor(mins / 60);
  const m = mins % 60;
  if (!h) return `${m}m`;
  return m ? `${h}h ${m}m` : `${h}h`;
}

function group(label, key, tasks) {
  return { key, label, tasks, count: tasks.length, minutes: totalMinutes(tasks) };
}

// How many sittings a day of this size reads best as. By minutes when every
// block has them (a sitting is roughly up to an hour and a half), by count
// otherwise.
function sittingCountByMinutes(total, n) {
  const k = total <= 90 ? 1 : total <= 210 ? 2 : MAX_SITTINGS;
  return Math.min(k, n, MAX_SITTINGS);
}

function sittingCountByBlocks(n) {
  const k = n <= 3 ? 1 : n <= 6 ? 2 : MAX_SITTINGS;
  return Math.min(k, n, MAX_SITTINGS);
}

// Split the ordered blocks into at most three consecutive sittings. Order is
// preserved exactly; every block lands in exactly one sitting. Uses cumulative
// minutes when every block has minutes, and falls back to an even split by
// count when any are missing.
export function splitIntoSittings(tasks) {
  const list = Array.isArray(tasks) ? tasks : [];
  const n = list.length;
  if (!n) return [];

  const minutes = list.map(taskMinutes);
  const byMinutes = minutes.every((m) => m !== null);
  const buckets = [];

  if (byMinutes) {
    const total = minutes.reduce((a, b) => a + b, 0);
    const k = sittingCountByMinutes(total, n);
    const span = total / k;
    let before = 0;
    list.forEach((task, i) => {
      // A block belongs to the sitting its midpoint falls in.
      const mid = before + minutes[i] / 2;
      const idx = Math.min(k - 1, Math.floor(mid / span));
      (buckets[idx] = buckets[idx] || []).push(task);
      before += minutes[i];
    });
  } else {
    const k = sittingCountByBlocks(n);
    const base = Math.floor(n / k);
    const extra = n % k;
    let at = 0;
    for (let i = 0; i < k; i += 1) {
      const size = base + (i < extra ? 1 : 0);
      buckets.push(list.slice(at, at + size));
      at += size;
    }
  }

  return buckets
    .filter((b) => b && b.length)
    .map((b, i) => group(SITTING_LABELS[i], `sitting-${i + 1}`, b));
}

// Group by subject, subjects ordered by first appearance in the sequence and
// blocks keeping their sequence order inside each subject — so this view and
// the sequence never disagree about what comes first.
export function groupBySubject(tasks) {
  const list = Array.isArray(tasks) ? tasks : [];
  const order = [];
  const bySubject = new Map();
  list.forEach((task) => {
    const label = (task?.subject || "").trim() || NO_SUBJECT_LABEL;
    if (!bySubject.has(label)) {
      bySubject.set(label, []);
      order.push(label);
    }
    bySubject.get(label).push(task);
  });
  return order.map((label, i) => group(label, `subject-${i + 1}`, bySubject.get(label)));
}

export const TODAY_VIEW_KEY = "ccp.plan.todayView";

// Stored view preference. Storage can be absent or throw (private mode,
// blocked cookies); either way the page falls back to the sequence.
export function readTodayView() {
  try {
    return window.localStorage.getItem(TODAY_VIEW_KEY) === "subject" ? "subject" : "sequence";
  } catch {
    return "sequence";
  }
}

export function writeTodayView(view) {
  try {
    window.localStorage.setItem(TODAY_VIEW_KEY, view === "subject" ? "subject" : "sequence");
  } catch {
    // Preference just isn't remembered.
  }
}
