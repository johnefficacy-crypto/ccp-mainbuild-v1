/**
 * PLAN-PICK-1 — the topic picker's model: labels, filters, ranking, grouping.
 *
 * Pure functions over two payloads that already exist:
 *   - `/api/study/plan/candidates` — what can be placed, with the planner's own
 *     `comparable_priority` and the block length a placement would get;
 *   - `/api/study/progress/roadmap` — the syllabus roadmap's per-topic state,
 *     Weak / Revise flags, score and attempts.
 *
 * Nothing here scores or labels a topic. Order is the planner's value; state
 * and flags are the roadmap's, copied by topic id. That is the point: the
 * planner, the roadmap and this picker cannot disagree about a topic because
 * only the first two ever decide anything.
 */

export const FILTERS = [
  { key: "weak", label: "Weak" },
  { key: "revise", label: "Due revision" },
  { key: "high_yield", label: "High-yield" },
  { key: "not_started", label: "Not started" },
  { key: "this_subject", label: "This subject" },
];

const NOT_STARTED = "not_started";

export function subjectKey(item) {
  return String(item.subject_id || item.subject || "unassigned");
}

/** `{ topic_id: labels }` from a roadmap payload, or null when there is none. */
export function roadmapLabels(roadmap) {
  if (!roadmap || !Array.isArray(roadmap.subjects)) return null;
  const out = new Map();
  roadmap.subjects.forEach((group) => {
    (group.macros || []).forEach((macro) => {
      out.set(String(macro.topic_id), {
        state: macro.state,
        score: macro.score ?? null,
        attempts: macro.attempts ?? null,
        weak: Boolean(macro.weak),
        revise: Boolean(macro.revise),
        last_practiced: macro.last_practiced ?? null,
      });
      const stack = [...(macro.children || [])];
      while (stack.length) {
        const node = stack.pop();
        const id = String(node.topic_id);
        // A microtopic carries a state only — the roadmap shows it no score,
        // and neither does the picker.
        if (!out.has(id)) {
          out.set(id, {
            state: node.state,
            score: null,
            attempts: null,
            weak: false,
            revise: false,
            last_practiced: null,
          });
        }
        stack.push(...(node.children || []));
      }
    });
  });
  return out;
}

/**
 * Candidates with the roadmap's labels attached.
 *
 * With a roadmap, a topic it has nothing on reads `not_started` — the roadmap's
 * own word for a node with no evidence. Without one (the read failed or has
 * not landed), `state` is null and the row shows no chip: an unread topic is
 * not "Not started".
 */
export function withLabels(items, roadmap) {
  const labels = roadmapLabels(roadmap);
  return (items || [])
    .filter((item) => item && item.topic_id)
    .map((item) => {
      if (!labels) {
        return { ...item, state: null, weak: false, revise: false };
      }
      const found = labels.get(String(item.topic_id));
      return {
        ...item,
        score: null,
        attempts: null,
        last_practiced: null,
        weak: false,
        revise: false,
        ...(found || {}),
        state: (found && found.state) || NOT_STARTED,
      };
    });
}

export function matchesFilter(item, key, subjectId) {
  switch (key) {
    case "weak":
      return Boolean(item.weak);
    case "revise":
      return Boolean(item.revise);
    case "high_yield":
      return Boolean(item.is_high_yield);
    case "not_started":
      return item.state === NOT_STARTED;
    case "this_subject":
      return Boolean(subjectId) && subjectKey(item) === subjectId;
    default:
      return true;
  }
}

/** Chips combine: a row must satisfy every active one. */
export function applyFilters(items, active, subjectId) {
  const keys = [...(active || [])];
  if (keys.length === 0) return items || [];
  return (items || []).filter((item) =>
    keys.every((key) => matchesFilter(item, key, subjectId)),
  );
}

/** How many rows each chip would keep, over the rows the search left. */
export function filterCounts(items, subjectId) {
  const counts = {};
  FILTERS.forEach(({ key }) => {
    counts[key] = (items || []).filter((item) => matchesFilter(item, key, subjectId)).length;
  });
  return counts;
}

function priority(item) {
  const value = Number(item.comparable_priority);
  return Number.isFinite(value) ? value : Number.NEGATIVE_INFINITY;
}

/**
 * Ties keep the order the server sent — it ranked the list with the same
 * value, and its tie-break is the planner's, not ours to redo. (Compared, not
 * subtracted: two rows without a priority would subtract to NaN.)
 */
function byPriority(a, b) {
  const pa = priority(a);
  const pb = priority(b);
  if (pa === pb) return 0;
  return pa > pb ? -1 : 1;
}

/**
 * How well a row answers a query. Lower is better; null is no match.
 * Topic name first, the subject after — someone typing "polity" wants the
 * topics called that before every topic that merely sits in the subject.
 */
export function matchRank(item, query) {
  const q = String(query || "").trim().toLowerCase();
  if (!q) return 0;
  const topic = String(item.topic || "").toLowerCase();
  const subject = String(item.subject || "").toLowerCase();
  if (topic.startsWith(q)) return 0;
  if (topic.split(/[^a-z0-9]+/).some((word) => word.startsWith(q))) return 1;
  if (topic.includes(q)) return 2;
  if (subject.includes(q)) return 3;
  return null;
}

/**
 * The planner's own priority by default (D3). A search keeps only matches and
 * ranks by match first, then by that same priority — never by a second score.
 */
export function rankItems(items, query) {
  const q = String(query || "").trim();
  if (!q) return [...(items || [])].sort(byPriority);
  return (items || [])
    .map((item) => ({ item, rank: matchRank(item, q) }))
    .filter((entry) => entry.rank !== null)
    .sort((a, b) => a.rank - b.rank || byPriority(a.item, b.item))
    .map((entry) => entry.item);
}

/**
 * Subject → macro topic → microtopic, the tree the roadmap renders.
 *
 * Takes rows already ranked and keeps that order at every level: a subject
 * sits where its best row sits, a macro topic likewise. A macro topic that is
 * itself a candidate leads its own group. `rows` is the same rows flattened in
 * display order — the list the arrow keys walk.
 */
export function groupItems(ranked) {
  const subjects = [];
  const bySubject = new Map();
  const parents = new Set(
    (ranked || []).map((i) => i.parent_topic_id).filter(Boolean).map(String),
  );

  (ranked || []).forEach((item) => {
    const sid = subjectKey(item);
    if (!bySubject.has(sid)) {
      const subject = { id: sid, name: item.subject || "Unassigned", macros: [], byMacro: new Map() };
      bySubject.set(sid, subject);
      subjects.push(subject);
    }
    const subject = bySubject.get(sid);
    const own = String(item.topic_id);
    const isMacro = !item.parent_topic_id && parents.has(own);
    const mid = item.parent_topic_id ? String(item.parent_topic_id) : isMacro ? own : null;
    const key = mid || "__direct__";
    if (!subject.byMacro.has(key)) {
      const macro = { id: mid, name: null, head: null, rows: [] };
      subject.byMacro.set(key, macro);
      subject.macros.push(macro);
    }
    const macro = subject.byMacro.get(key);
    if (isMacro) {
      macro.head = item;
      macro.name = item.topic || macro.name;
    } else {
      macro.rows.push(item);
      if (mid && !macro.name) macro.name = item.parent_topic || null;
    }
  });

  const rows = [];
  const groups = subjects.map((subject) => ({
    id: subject.id,
    name: subject.name,
    macros: subject.macros.map((macro) => {
      const ordered = macro.head ? [macro.head, ...macro.rows] : macro.rows;
      rows.push(...ordered);
      return { id: macro.id, name: macro.name, head: macro.head, rows: ordered };
    }),
  }));
  return { groups, rows };
}
