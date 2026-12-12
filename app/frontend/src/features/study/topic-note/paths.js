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
