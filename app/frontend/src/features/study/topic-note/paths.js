// NOTES-3 (N4-a) — the topic page route. Not a sidebar destination: reached
// from the subject hub tree and the syllabus roadmap only.
export const TOPIC_PAGE_ROUTE = "topics/:topicId"; // under /app/study (StudyShell)

export function topicHref(topicId, sectionKey) {
  const base = `/app/study/topics/${encodeURIComponent(topicId)}`;
  return sectionKey ? `${base}#s-${sectionKey}` : base;
}

export function topicNoteApiPath(topicId) {
  return `/api/study/topics/${encodeURIComponent(topicId)}/note`;
}

// NOTES-3-FIX — section anchors. A page with one note keeps the N1 anchor
// `s-<key>`; a page with more than one note scopes it by card code so section
// keys (unique only within a note) never collide. Every link, index entry and
// scroll target goes through these helpers.
export function noteAnchor(cardCode) {
  return `n-${cardCode}`;
}

export function sectionAnchor(cardCode, key, multi) {
  return multi ? `${noteAnchor(cardCode)}--s-${key}` : `s-${key}`;
}

/**
 * Resolve a URL hash (with or without "#") to an element id on the page.
 * On a multi-note page a legacy `s-<key>` maps to the first note (server
 * order) that has that key. Returns null when nothing on the page matches.
 */
export function resolveHashTarget(hash, notes) {
  const raw = decodeURIComponent(String(hash || "").replace(/^#/, ""));
  if (!raw) return null;
  const list = Array.isArray(notes) ? notes : [];
  const multi = list.length > 1;
  const ids = new Set();
  list.forEach((n) => {
    ids.add(noteAnchor(n.card_code));
    (n.sections || []).forEach((s) => ids.add(sectionAnchor(n.card_code, s.key, multi)));
  });
  if (ids.has(raw)) return raw;
  if (multi && raw.startsWith("s-")) {
    const key = raw.slice(2);
    const hit = list.find((n) => (n.sections || []).some((s) => s.key === key));
    if (hit) return sectionAnchor(hit.card_code, key, true);
  }
  return null;
}

// NOTES-IMG-1 — signed URLs for one photo or map of a note on this topic page.
export function noteImageApiPath(topicId, cardCode, key) {
  return `${topicNoteApiPath(topicId)}/media/${encodeURIComponent(cardCode)}/${encodeURIComponent(key)}`;
}
